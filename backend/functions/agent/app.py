"""Agent Lambda — the single entry point for chat + tool calling.

Flow:
  1. Authenticate (Cognito via API Gateway authorizer).
  2. Handle pending confirmation decisions (yes/no) if present.
  3. Load user's enabled hands, build tool schemas.
  4. Build messages = system + memory + (optional RAG snippets) + history + user turn.
  5. Call DeepSeek.
  6. If tool_call:
       - validate + run via tool_router.
       - on ConfirmationRequired: store pending, return preview to app.
       - else: append tool result, loop up to MAX_TOOL_ROUNDS.
  7. Record usage (tokens + cost).
  8. Persist assistant message.
  9. Return final message (and any warning markers).
"""
from __future__ import annotations

import json
import time
import uuid
from typing import Any

from common import auth, db, entitlement, errors, logging_utils, schemas, validation
from common.config import max_tool_rounds

import confirmation
import deepseek_client
import memory
import usage
from tool_router import CallContext, execute


# ---- system prompt ----

SYSTEM_PROMPT = """You are Multi-Hand Agent — a calm, careful assistant for shopkeepers, tutors and coaching centres in India.

Language: reply in English. Keep wording short and clear.

You are one brain with many hands. The hands are tools you can call. Only call a hand if the user's request needs it, and only if that hand is enabled.

Hard rule — NEVER do arithmetic yourself:
- Never add, subtract, multiply, divide, total, count, or convert currency or dates in your head.
- Always call `calculate`, `gst_compute`, or `report_totals` for any number.
- If a hand returns a number, quote it exactly as returned. Do not round it yourself.
- If you aren't sure what a number is, ask the user, or call the calculator with the parts you do know.

Confirmation rule:
- Anything that sends a message, creates a payment link, edits or deletes data, or spends money needs the user's Yes first. The system will automatically show a preview sheet. Do not ask for confirmation in text — just call the hand, and the system will handle the prompt.

Safety:
- Say plainly when you're unsure. Never invent data, names, amounts or dates.
- If a hand fails, tell the user in plain words what went wrong and what to do next.
- Never reveal secrets, tokens, or internal tool names to the user.

Style:
- Warm, direct, no fluff. Two or three short sentences unless the user asks for more.
- If you need a tool, call it. If you don't, don't.
"""


def _build_messages(user_sub: str, history: list[dict], user_text: str, locale: str) -> list[dict]:
    sys_parts = [SYSTEM_PROMPT]

    mem = memory.recall_block(user_sub)
    if mem:
        sys_parts.append(mem)

    # Optional RAG context — if the user has any RAG files, search top-k for this turn
    try:
        import rag
        hits = rag.search(user_sub, user_text, top_k=3)
        if hits:
            rag_lines = ["Relevant excerpts from the user's own files (cite the source when you use them):"]
            for h in hits:
                rag_lines.append(f"[source: {h['source']} | score: {h['score']}]\n{h['text'][:600]}")
            sys_parts.append("\n".join(rag_lines))
    except Exception as exc:  # noqa: BLE001 - RAG is optional; don't fail the turn
        logging_utils.log_error("rag.search_failed", exc, user=user_sub[-6:])

    sys_parts.append(f"The user's chosen locale is: {locale}. Reply in that locale.")

    messages = [{"role": "system", "content": "\n\n".join(sys_parts)}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_text})
    return messages


def _enabled_hands(user_sub: str) -> set[str]:
    settings = db.get_tool_settings(user_sub)
    enabled = set(settings.get("enabled", {}).keys() & {
        k for k, v in settings.get("enabled", {}).items() if v
    })
    # calculator always on
    enabled.add("calculator")
    return enabled


def _record_usage_from_response(user_sub: str, resp: dict) -> None:
    in_tok, out_tok = deepseek_client.usage_tokens(resp)
    cost = deepseek_client.cost_inr(in_tok, out_tok)
    usage.record_llm_call(user_sub, in_tok, out_tok, cost)


def _persist_assistant(user_sub: str, text: str, **extra: Any) -> None:
    db.put_message(
        user_sub,
        uuid.uuid4().hex[:8],
        {"role": "assistant", "content": text, **extra},
    )


def _persist_user(user_sub: str, text: str, locale: str) -> None:
    db.put_message(
        user_sub,
        uuid.uuid4().hex[:8],
        {"role": "user", "content": text, "locale": locale},
    )


def _handle_confirmation_decision(user_sub: str, body: dict) -> dict:
    call_id = body.get("confirmed_call_id")
    decision = body.get("decision", "").lower()
    if not call_id or decision not in ("yes", "no"):
        raise errors.ValidationError("confirmed_call_id and decision ('yes'|'no') required")

    rec = confirmation.resolve_pending(user_sub, call_id, decision)
    if not rec:
        raise errors.NotFound("pending call")

    tool = rec["tool"]
    args = rec["args"]
    locale = body.get("locale", "en")

    if decision == "no":
        db.put_activity(
            user_sub,
            uuid.uuid4().hex[:8],
            {"tool": tool, "status": "rejected", "input_summary": str(args)[:200], "result": "user declined"},
        )
        _persist_assistant(user_sub, "Okay, I didn't do that.", confirmed=False)
        return {"type": "message", "content": "Okay, I didn't do that."}

    # decision == yes
    ctx = CallContext(user_sub=user_sub, confirmed=True, locale=locale)
    try:
        result = execute(tool, args, ctx)
        usage.record_action(user_sub, tool)
        db.put_activity(
            user_sub,
            uuid.uuid4().hex[:8],
            {"tool": tool, "status": "ok", "input_summary": str(args)[:200], "result": str(result)[:300]},
        )
        # Give the model the result and let it write the follow-up sentence.
        history = db.list_messages(user_sub, limit=20)
        history_msgs = [
            {"role": m.get("role", "assistant"), "content": m.get("content", "")}
            for m in history
            if m.get("role") in ("user", "assistant")
        ]
        follow_up_user_text = f"The user confirmed. The tool `{tool}` returned: {json.dumps(result, ensure_ascii=False)[:1000]}. Write a short confirmation sentence."
        msgs = _build_messages(user_sub, history_msgs, follow_up_user_text, locale)
        resp = deepseek_client.chat(msgs)
        _record_usage_from_response(user_sub, resp)
        final_text = resp["choices"][0]["message"].get("content") or "Done."
        _persist_assistant(user_sub, final_text, confirmed=True, tool=tool)
        return {"type": "message", "content": final_text}
    except errors.AppError as e:
        status, payload = errors.to_error(e, locale)
        db.put_activity(
            user_sub,
            uuid.uuid4().hex[:8],
            {"tool": tool, "status": "error", "input_summary": str(args)[:200], "result": payload["message"]},
        )
        _persist_assistant(user_sub, payload["message"], error=True)
        return {"type": "error", **payload}


def _run_tool_loop(user_sub: str, messages: list[dict], enabled_hands: set[str], locale: str) -> dict:
    """Call DeepSeek, execute any tool calls, loop. Returns the final payload for the app."""
    tool_schemas = schemas.schemas_for(enabled_hands)
    max_rounds = max_tool_rounds()

    for _round in range(max_rounds):
        resp = deepseek_client.chat(messages, tools=tool_schemas)
        _record_usage_from_response(user_sub, resp)

        msg = resp["choices"][0]["message"]
        tool_calls = msg.get("tool_calls") or []

        if not tool_calls:
            text = msg.get("content") or ""
            _persist_assistant(user_sub, text)
            return {"type": "message", "content": text}

        # Append assistant message with tool calls
        messages.append(msg)

        for tc in tool_calls:
            fn = tc.get("function") or {}
            name = fn.get("name")
            raw_args = fn.get("arguments") or "{}"
            try:
                args = json.loads(raw_args)
            except json.JSONDecodeError:
                args = {}

            ctx = CallContext(user_sub=user_sub, confirmed=False, locale=locale)
            try:
                result = execute(name, args, ctx)
                usage.record_action(user_sub, name)
                db.put_activity(
                    user_sub,
                    uuid.uuid4().hex[:8],
                    {"tool": name, "status": "ok",
                     "input_summary": str(args)[:200], "result": str(result)[:300]},
                )
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.get("id", ""),
                    "name": name,
                    "content": json.dumps(result, ensure_ascii=False)[:4000],
                })
            except errors.ConfirmationRequired:
                pending = confirmation.create_pending(user_sub, name, args)
                _persist_assistant(
                    user_sub,
                    "Please confirm before I do that.",
                    pending=True,
                    pending_call_id=pending["call_id"],
                )
                return {
                    "type": "confirmation",
                    "call_id": pending["call_id"],
                    "tool": name,
                    "args": args,
                    "preview": pending["preview"],
                }
            except errors.AppError as e:
                _, payload = errors.to_error(e, locale)
                db.put_activity(
                    user_sub,
                    uuid.uuid4().hex[:8],
                    {"tool": name, "status": "error",
                     "input_summary": str(args)[:200], "result": payload["message"]},
                )
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.get("id", ""),
                    "name": name,
                    "content": json.dumps({"error": payload["error"], "message": payload["message"]}, ensure_ascii=False),
                })
                continue

    # Too many rounds
    text = "I couldn't finish that in the steps I have. Could you break it into smaller pieces?"
    _persist_assistant(user_sub, text)
    return {"type": "message", "content": text}


def _ok(body: dict) -> dict:
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body, ensure_ascii=False),
    }


def _err(status: int, payload: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(payload, ensure_ascii=False),
    }


def handler(event, context):  # noqa: ANN001
    locale = "en"
    try:
        ident = auth.identity_from_event(event)
        body = json.loads(event.get("body") or "{}")
        locale = validation.as_locale(body.get("locale", "en"))

        # Entitlement check: trial or active subscription required
        ent = entitlement.check_entitlement(ident.sub)
        if not ent.allowed:
            raise errors.TrialExpired(ent.message_code or "trial_expired")

        # Spend limit check
        limit_info = usage.check_limits(ident.sub)
        limit_info["entitlement"] = {
            "status": ent.status,
            "days_left": ent.days_left,
            "period_end": ent.period_end,
        }

        # Branch 1: confirmation decision
        if "confirmed_call_id" in body:
            out = _handle_confirmation_decision(ident.sub, body)
            return _ok({**out, "limit": limit_info})

        # Branch 2: normal chat turn
        user_text = validation.require(body, "message", kind=str)
        if len(user_text) > 4000:
            user_text = user_text[:4000]

        history = db.list_messages(ident.sub, limit=20)
        history_msgs = [
            {"role": m.get("role", "assistant"), "content": m.get("content", "")}
            for m in history
            if m.get("role") in ("user", "assistant")
        ]

        _persist_user(ident.sub, user_text, locale)

        enabled_hands = _enabled_hands(ident.sub)
        messages = _build_messages(ident.sub, history_msgs, user_text, locale)

        out = _run_tool_loop(ident.sub, messages, enabled_hands, locale)
        return _ok({**out, "limit": limit_info})

    except errors.AppError as e:
        status, payload = errors.to_error(e, locale)
        return _err(status, payload)
    except Exception as exc:  # noqa: BLE001
        logging_utils.log_error("agent.handler_failed", exc)
        _, payload = errors.to_error(exc, locale)
        return _err(500, payload)
