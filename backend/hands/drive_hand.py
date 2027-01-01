"""Google Drive hand — find, upload, share."""
from __future__ import annotations

import boto3
import requests

from common import config, errors
from hands import gmail_hand

_BASE = "https://www.googleapis.com/drive/v3/files"
_UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"


def _headers(user_sub: str) -> dict:
    return {"Authorization": f"Bearer {gmail_hand._access_token(user_sub)}"}


def find(args: dict, ctx) -> dict:
    name = args["name_contains"].replace("'", "\\'")
    max_results = int(args.get("max_results", 5))
    q = f"name contains '{name}' and trashed = false"
    r = requests.get(
        _BASE,
        headers=_headers(ctx.user_sub),
        params={"q": q, "pageSize": max_results, "fields": "files(id,name,mimeType,webViewLink)"},
        timeout=20,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"drive find: {r.status_code}")
    files = r.json().get("files", [])
    return {"files": files, "count": len(files)}


def upload(args: dict, ctx) -> dict:
    s3 = boto3.client("s3", region_name=config.region())
    obj = s3.get_object(Bucket=config.bucket_name(), Key=args["s3_key"])
    data = obj["Body"].read()

    # Simple multipart upload (metadata + content) using the resumable-free endpoint
    # Step 1: create metadata
    meta = {"name": args["name"]}
    r1 = requests.post(
        _BASE,
        headers={**_headers(ctx.user_sub), "Content-Type": "application/json"},
        json=meta,
        timeout=15,
    )
    if r1.status_code not in (200, 201):
        raise errors.HandFailure(f"drive create: {r1.status_code}")
    file_id = r1.json()["id"]

    # Step 2: upload content to the file
    r2 = requests.patch(
        f"{_UPLOAD}/{file_id}",
        headers={**_headers(ctx.user_sub), "Content-Type": args["mime_type"]},
        params={"uploadType": "media"},
        data=data,
        timeout=60,
    )
    if r2.status_code not in (200, 201):
        raise errors.HandFailure(f"drive upload: {r2.status_code} {r2.text[:200]}")

    return {"ok": True, "file_id": file_id, "name": args["name"], "webViewLink": f"https://drive.google.com/file/d/{file_id}/view"}


def preview(args: dict) -> dict:
    return {
        "en": f"Upload '{args.get('name', '')}' to Google Drive",
    }
