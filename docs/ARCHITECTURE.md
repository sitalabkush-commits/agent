# Architecture

## Big picture

```

┌──────────────────────┐        ┌───────────────────────────────┐
│  Flutter Android app │◄──────►│  API Gateway (REST)           │
│  Cognito hosted UI   │        │  Cognito authorizer           │
└──────────────────────┘        └──────────────┬────────────────┘
│
┌──────────────────────┼──────────────────────┐
▼                      ▼                      ▼
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│ agent Lambda │      │ tools Lambda │      │ voice Lambda │
│ (tool-call   │      │ (hand router)│      │ Whisper +    │
│  loop + LLM) │      └──────┬───────┘      │ Google TTS   │
└──────┬───────┘             │              └──────┬───────┘
│                     │                     │
▼                     ▼                     ▼
┌────────────────────────────────────────────────────────────┐
│  DynamoDB single table  (PK=USER#<sub>  SK=<type>#<id>)    │
│  messages, memory, activity, confirmations, usage, tools   │
│  subscriptions, rag_chunks (PK=USER#<sub>#RAG#<doc>)      │
└────────────────────────────────────────────────────────────┘
│
▼
S3 users/<sub>/...  (RAG files, generated PDFs, uploads)

```

## Request flow — chat + tools

1. App POSTs `/agent` with `{messages, locale, voiceMode}`.
2. `agent` Lambda:
   - Loads per-user enabled hands from DynamoDB.
   - Builds tool schema list from `tool_router.schemas_for(enabled_hands)`.
   - Calls DeepSeek with `tools=...`.
   - If DeepSeek returns a `tool_call`:
     - `tool_router.execute(name, args, user, confirmed=False)`.
     - If the hand needs confirmation → return `{type: "confirmation", preview, call_id}` to app. **Do not execute yet.** Store a `pending` record keyed by `call_id`.
     - If not → execute, log to activity, loop back to DeepSeek with tool result.
   - Loop up to `MAX_TOOL_ROUNDS=6`.
   - Log tokens + cost to usage row (`USER#<sub>`, `USAGE#<yyyy-mm-dd>`).
   - Return final assistant message.
3. App shows message. If it got `type: "confirmation"`, it opens the sheet. On **Yes**, it POSTs `/agent` with `{confirmed_call_id, decision: "yes"}`. Lambda loads the pending call, executes, loops back to DeepSeek for the follow-up text. On **No**, Lambda drops it, logs `rejected`, returns a short acknowledgement.

## The "no arithmetic" rule

`hands/calculator.py`, `hands/gst.py`, `hands/reports.py`, `common/money.py`, `common/dates.py` are the **only** places that compute. The DeepSeek system prompt says:

> You never add, subtract, total, count, or convert currencies or dates yourself. Always call the calculator / gst / reports / dates tools. If a number must be shown, get it from a tool.

Tool schemas return ready strings *and* raw values so the model can echo them verbatim.

## Usage & limits

Every DeepSeek call writes to `USER#<sub> / USAGE#<yyyy-mm-dd>` with `{input_tokens, output_tokens, cost_inr, calls}`. Before a call, `usage.check_limits(sub)` loads today + this month and:

- If `month_cost >= limit_inr * 1.00` → refuse, return `{error: "limit_reached", message_localized}`.
- If `month_cost >= limit_inr * 0.80` → add `{warning: "approaching_limit"}` header so the app can toast once per day.

Cost uses `config/pricing.json` — one place to change rates.

## Voice

- Default: on-device speech (Android `SpeechRecognizer`), ML Kit for OCR.
- Fallback: `/voice/transcribe` (uploads audio bytes → Whisper → returns text) and `/voice/speak` (Google Cloud TTS → returns mp3 bytes).
- Cloud usage is logged with the same usage mechanism (separate cost rows, same limit).

## Proactive mode

EventBridge `cron(0 2 * * ? *)` UTC = 07:30 IST → `scheduled` Lambda iterates subscribed users → loads due reminders + today's calendar + unpaid sheet rows → asks DeepSeek to compose a single suggestion message (no tool calls, no writes) → writes to `USER#<sub> / MSG#<ts>` as `role=assistant, proactive=true`. App polls `/messages?since=` or receives push (FCM optional, scaffolded).

## RAG box

- Upload: `/files` → S3 `users/<sub>/rag/<sha>` → `rag.chunk_and_embed`.
- Embeddings: DeepSeek does not expose embeddings; use **Amazon Titan Embeddings** via Bedrock (`amazon.titan-embed-text-v2:0`) — same AWS account, no extra secret. Chunks stored in DynamoDB under `USER#<sub>#RAG#<doc_id>` with `SK=CHUNK#<n>`, vector + text + source_ref.
- Query: agent calls `rag_search(query)` tool → top-k cosine → returns snippets with `source` field → model must cite `source`.

## Confirmations

Stored as `USER#<sub> / PENDING#<call_id>` with TTL 15 min. Fields: `{hand, args, preview_en, preview_localized, created_at}`. On decision, the Lambda deletes the row (single-use) and either executes or drops.
