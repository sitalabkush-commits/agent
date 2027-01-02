"""Single-table DynamoDB helpers.

Key layout:
  pk = USER#<sub>
  sk = PROFILE#self | MEMORY#<id> | MSG#<ts>#<id> | ACTIVITY#<ts>#<id>
       | PENDING#<call_id> | USAGE#<yyyy-mm-dd> | USAGE#MONTH#<yyyy-mm>
       | TOOL#<name> | OAUTH#<provider> | MEM#<id>
       | RAG#<doc>#META | RAG#<doc>#CHUNK#<n>
       | SUB#self | RATE#<tool>#<minute>

  gsi1:
    gsi1pk = USER#<sub>#<type>       (optional secondary index)
    gsi1sk = <timestamp or name>

Also has helpers for global lookups (e.g. telegram_chat_id -> user).
"""
from __future__ import annotations

import time
from decimal import Decimal
from typing import Any, Iterable

import boto3
from boto3.dynamodb.conditions import Key

from . import config

_resource = None
_table = None


def _to_ddb(value):
    """DynamoDB rejects Python floats, so store them as Decimal."""
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: _to_ddb(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_ddb(v) for v in value]
    return value


def _from_ddb(value):
    """Turn Decimal back into int/float so results can go through json.dumps."""
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, dict):
        return {k: _from_ddb(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_from_ddb(v) for v in value]
    return value


class _Table:
    """boto3 Table wrapper that converts numbers on the way in and out."""

    def __init__(self, table):
        self._table = table

    def __getattr__(self, name):
        return getattr(self._table, name)

    def put_item(self, **kwargs):
        kwargs["Item"] = _to_ddb(kwargs["Item"])
        return self._table.put_item(**kwargs)

    def update_item(self, **kwargs):
        if "ExpressionAttributeValues" in kwargs:
            kwargs["ExpressionAttributeValues"] = _to_ddb(kwargs["ExpressionAttributeValues"])
        return self._table.update_item(**kwargs)

    def get_item(self, **kwargs):
        r = self._table.get_item(**kwargs)
        if "Item" in r:
            r["Item"] = _from_ddb(r["Item"])
        return r

    def query(self, **kwargs):
        r = self._table.query(**kwargs)
        r["Items"] = _from_ddb(r.get("Items", []))
        return r

    def scan(self, **kwargs):
        r = self._table.scan(**kwargs)
        r["Items"] = _from_ddb(r.get("Items", []))
        return r


def _tbl():
    global _resource, _table
    if _table is None:
        _resource = boto3.resource("dynamodb", region_name=config.region())
        _table = _Table(_resource.Table(config.table_name()))
    return _table


def pk(user_sub: str) -> str:
    return f"USER#{user_sub}"


# ---------- Profiles ----------

def get_profile(user_sub: str) -> dict | None:
    r = _tbl().get_item(Key={"pk": pk(user_sub), "sk": "PROFILE#self"})
    return r.get("Item")


def put_profile(user_sub: str, data: dict) -> None:
    item = {"pk": pk(user_sub), "sk": "PROFILE#self", **data}
    _tbl().put_item(Item=item)


def update_profile(user_sub: str, updates: dict) -> None:
    names = {f"#{k}": k for k in updates}
    values = {f":{k}": v for k, v in updates.items()}
    expr = "SET " + ", ".join(f"#{k} = :{k}" for k in updates)
    _tbl().update_item(
        Key={"pk": pk(user_sub), "sk": "PROFILE#self"},
        UpdateExpression=expr,
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
    )


# ---------- Messages ----------

def put_message(user_sub: str, msg_id: str, item: dict, ts: float | None = None) -> None:
    ts = ts or time.time()
    sk = f"MSG#{ts:.6f}#{msg_id}"
    _tbl().put_item(Item={"pk": pk(user_sub), "sk": sk, "ts": ts, **item})


def list_messages(user_sub: str, since: float | None = None, limit: int = 100) -> list[dict]:
    kwargs: dict[str, Any] = {
        "KeyConditionExpression": Key("pk").eq(pk(user_sub)) & Key("sk").begins_with("MSG#"),
        "ScanIndexForward": True,
        "Limit": limit,
    }
    if since:
        kwargs["ExclusiveStartKey"] = {"pk": pk(user_sub), "sk": f"MSG#{since:.6f}"}
    r = _tbl().query(**kwargs)
    return r.get("Items", [])


# ---------- Activity ----------

def put_activity(user_sub: str, activity_id: str, item: dict, ts: float | None = None) -> None:
    ts = ts or time.time()
    sk = f"ACTIVITY#{ts:.6f}#{activity_id}"
    _tbl().put_item(Item={"pk": pk(user_sub), "sk": sk, "ts": ts, **item})


def list_activity(user_sub: str, limit: int = 100) -> list[dict]:
    r = _tbl().query(
        KeyConditionExpression=Key("pk").eq(pk(user_sub)) & Key("sk").begins_with("ACTIVITY#"),
        ScanIndexForward=False,
        Limit=limit,
    )
    return r.get("Items", [])


# ---------- Pending confirmations ----------

def put_pending(user_sub: str, call_id: str, item: dict) -> None:
    _tbl().put_item(Item={"pk": pk(user_sub), "sk": f"PENDING#{call_id}", **item})


def get_pending(user_sub: str, call_id: str) -> dict | None:
    r = _tbl().get_item(Key={"pk": pk(user_sub), "sk": f"PENDING#{call_id}"})
    return r.get("Item")


def delete_pending(user_sub: str, call_id: str) -> None:
    _tbl().delete_item(Key={"pk": pk(user_sub), "sk": f"PENDING#{call_id}"})


# ---------- Usage ----------

def usage_day_key(day: str) -> str:        # yyyy-mm-dd
    return f"USAGE#{day}"


def usage_month_key(month: str) -> str:    # yyyy-mm
    return f"USAGE#MONTH#{month}"


def get_usage(user_sub: str, sk: str) -> dict | None:
    r = _tbl().get_item(Key={"pk": pk(user_sub), "sk": sk})
    return r.get("Item")


def add_usage(
    user_sub: str,
    day: str,
    month: str,
    *,
    input_tokens: int = 0,
    output_tokens: int = 0,
    calls: int = 0,
    cost_inr: float = 0.0,
    actions: int = 0,
    voice_chars: int = 0,
    transcribe_seconds: float = 0.0,
    tool_breakdown: dict[str, float] | None = None,
) -> None:
    """Atomically add to the day and month rows."""
    now = int(time.time())
    # DynamoDB rejects Python floats.
    cost_inr = Decimal(str(round(cost_inr, 6)))
    transcribe_seconds = Decimal(str(round(transcribe_seconds, 3)))
    for sk in (usage_day_key(day), usage_month_key(month)):
        names = {
            "#it": "input_tokens",
            "#ot": "output_tokens",
            "#calls": "calls",
            "#cost": "cost_inr",
            "#actions": "actions",
            "#vc": "voice_chars",
            "#ts": "transcribe_seconds",
            "#updated": "updated_at",
        }
        values: dict[str, Any] = {
            ":it": input_tokens,
            ":ot": output_tokens,
            ":calls": calls,
            ":cost": cost_inr,
            ":actions": actions,
            ":vc": voice_chars,
            ":ts": transcribe_seconds,
            ":updated": now,
        }
        expr = (
            "ADD #it :it, #ot :ot, #calls :calls, #cost :cost, #actions :actions, "
            "#vc :vc, #ts :ts SET #updated = :updated"
        )
        _tbl().update_item(
            Key={"pk": pk(user_sub), "sk": sk},
            UpdateExpression=expr,
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
        )
        if tool_breakdown:
            # ADD on a nested path fails unless the parent map exists.
            _tbl().update_item(
                Key={"pk": pk(user_sub), "sk": sk},
                UpdateExpression="SET #tb = if_not_exists(#tb, :empty)",
                ExpressionAttributeNames={"#tb": "tool_costs"},
                ExpressionAttributeValues={":empty": {}},
            )
            for tool, cost in tool_breakdown.items():
                _tbl().update_item(
                    Key={"pk": pk(user_sub), "sk": sk},
                    UpdateExpression="ADD #tb.#t :c",
                    ExpressionAttributeNames={"#tb": "tool_costs", "#t": tool},
                    ExpressionAttributeValues={":c": Decimal(str(round(cost, 6)))},
                )


# ---------- Per-user enabled hands (tools) ----------

def get_tool_settings(user_sub: str) -> dict:
    r = _tbl().get_item(Key={"pk": pk(user_sub), "sk": "TOOL#settings"})
    return r.get("Item", {"pk": pk(user_sub), "sk": "TOOL#settings", "enabled": {}})


def put_tool_settings(user_sub: str, enabled_map: dict[str, bool]) -> None:
    _tbl().put_item(
        Item={"pk": pk(user_sub), "sk": "TOOL#settings", "enabled": enabled_map}
    )


def set_tool_enabled(user_sub: str, tool: str, enabled: bool) -> None:
    _tbl().update_item(
        Key={"pk": pk(user_sub), "sk": "TOOL#settings"},
        UpdateExpression="SET #e.#t = :v",
        ExpressionAttributeNames={"#e": "enabled", "#t": tool},
        ExpressionAttributeValues={":v": enabled},
    )


# ---------- OAuth token store ----------

def put_oauth(user_sub: str, provider: str, encrypted_payload: str, scopes: list[str]) -> None:
    _tbl().put_item(
        Item={
            "pk": pk(user_sub),
            "sk": f"OAUTH#{provider}",
            "payload": encrypted_payload,      # encrypted via crypto.encrypt_json
            "scopes": scopes,
            "updated_at": int(time.time()),
        }
    )


def get_oauth(user_sub: str, provider: str) -> dict | None:
    r = _tbl().get_item(Key={"pk": pk(user_sub), "sk": f"OAUTH#{provider}"})
    return r.get("Item")


def delete_oauth(user_sub: str, provider: str) -> None:
    _tbl().delete_item(Key={"pk": pk(user_sub), "sk": f"OAUTH#{provider}"})


# ---------- Memory (agent's notes about the user) ----------

def put_memory(user_sub: str, memory_id: str, text: str, tags: Iterable[str] = ()) -> None:
    _tbl().put_item(
        Item={
            "pk": pk(user_sub),
            "sk": f"MEM#{memory_id}",
            "memory_id": memory_id,
            "text": text,
            "tags": list(tags),
            "created_at": int(time.time()),
        }
    )


def list_memory(user_sub: str) -> list[dict]:
    r = _tbl().query(
        KeyConditionExpression=Key("pk").eq(pk(user_sub)) & Key("sk").begins_with("MEM#"),
        Limit=500,
    )
    return r.get("Items", [])


def delete_memory(user_sub: str, memory_id: str) -> None:
    _tbl().delete_item(Key={"pk": pk(user_sub), "sk": f"MEM#{memory_id}"})


# ---------- RAG ----------

def put_rag_meta(user_sub: str, doc_id: str, meta: dict) -> None:
    _tbl().put_item(
        Item={"pk": pk(user_sub), "sk": f"RAG#{doc_id}#META", "doc_id": doc_id, **meta}
    )


def put_rag_chunk(user_sub: str, doc_id: str, idx: int, text: str, vector: list[float], source: str) -> None:
    _tbl().put_item(
        Item={
            "pk": pk(user_sub),
            "sk": f"RAG#{doc_id}#CHUNK#{idx:05d}",
            "doc_id": doc_id,
            "chunk_index": idx,
            "text": text,
            "vector": vector,
            "source": source,
        }
    )


def list_rag_chunks(user_sub: str, doc_id: str | None = None, limit: int = 500) -> list[dict]:
    prefix = "RAG#" if doc_id is None else f"RAG#{doc_id}#"
    kwargs: dict[str, Any] = {
        "KeyConditionExpression": Key("pk").eq(pk(user_sub)) & Key("sk").begins_with(prefix),
        "Limit": limit,
    }
    items: list[dict] = []
    while True:
        r = _tbl().query(**kwargs)
        items.extend(r.get("Items", []))
        if "LastEvaluatedKey" not in r or len(items) >= limit:
            break
        kwargs["ExclusiveStartKey"] = r["LastEvaluatedKey"]
    return [i for i in items if "#META" not in i["sk"]]


def list_rag_docs(user_sub: str) -> list[dict]:
    r = _tbl().query(
        KeyConditionExpression=Key("pk").eq(pk(user_sub)) & Key("sk").begins_with("RAG#"),
        Limit=500,
    )
    return [i for i in r.get("Items", []) if i["sk"].endswith("#META")]


def delete_rag_doc(user_sub: str, doc_id: str) -> int:
    """Delete all chunks + meta for a doc. Returns count deleted."""
    r = _tbl().query(
        KeyConditionExpression=Key("pk").eq(pk(user_sub)) & Key("sk").begins_with(f"RAG#{doc_id}#"),
    )
    n = 0
    with _tbl().batch_writer() as bw:
        for item in r.get("Items", []):
            bw.delete_item(Key={"pk": item["pk"], "sk": item["sk"]})
            n += 1
    return n


# ---------- Subscription ----------

def get_subscription(user_sub: str) -> dict | None:
    r = _tbl().get_item(Key={"pk": pk(user_sub), "sk": "SUB#self"})
    return r.get("Item")


def put_subscription(user_sub: str, item: dict) -> None:
    _tbl().put_item(Item={"pk": pk(user_sub), "sk": "SUB#self", **item})


# ---------- Rate limit ----------

def incr_rate(user_sub: str, tool: str, minute_bucket: str) -> int:
    """Atomically increment counter for (user, tool, minute). Returns new count."""
    r = _tbl().update_item(
        Key={"pk": pk(user_sub), "sk": f"RATE#{tool}#{minute_bucket}"},
        UpdateExpression="ADD #c :one SET #ttl = if_not_exists(#ttl, :ttl)",
        ExpressionAttributeNames={"#c": "count", "#ttl": "ttl"},
        ExpressionAttributeValues={":one": 1, ":ttl": int(time.time()) + 600},
        ReturnValues="UPDATED_NEW",
    )
    return int(r["Attributes"]["count"])


# ---------- Global indexes (for webhook routing) ----------

def put_global_link(kind: str, key: str, user_sub: str) -> None:
    """Store e.g. ('telegram', chat_id, sub) under pk=GLOBAL#<kind>."""
    _tbl().put_item(
        Item={"pk": f"GLOBAL#{kind}", "sk": f"KEY#{key}", "user_sub": user_sub}
    )


def get_global_link(kind: str, key: str) -> str | None:
    r = _tbl().get_item(Key={"pk": f"GLOBAL#{kind}", "sk": f"KEY#{key}"})
    item = r.get("Item")
    return item["user_sub"] if item else None


# ---------- Bulk delete for account deletion ----------

def delete_all_for_user(user_sub: str) -> int:
    """Delete every item under USER#<sub>. Returns count."""
    kwargs: dict[str, Any] = {
        "KeyConditionExpression": Key("pk").eq(pk(user_sub)),
        "ProjectionExpression": "pk, sk",
    }
    n = 0
    while True:
        r = _tbl().query(**kwargs)
        items = r.get("Items", [])
        with _tbl().batch_writer() as bw:
            for item in items:
                bw.delete_item(Key={"pk": item["pk"], "sk": item["sk"]})
                n += 1
        if "LastEvaluatedKey" not in r:
            break
        kwargs["ExclusiveStartKey"] = r["LastEvaluatedKey"]
    return n
