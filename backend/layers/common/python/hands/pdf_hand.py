"""PDF maker — bills, receipts and reports from structured rows.

Pure Python using reportlab. Every number comes from rows/totals passed in by
the caller (never computed here — arithmetic lives in calculator/gst/reports).
"""
from __future__ import annotations

import io
import uuid
from decimal import Decimal

import boto3
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from common import config, errors, money

_style_cache = None


def _styles():
    global _style_cache
    if _style_cache is None:
        base = getSampleStyleSheet()
        _style_cache = {
            "title": ParagraphStyle("t", parent=base["Title"], fontSize=18, spaceAfter=12),
            "body": ParagraphStyle("b", parent=base["Normal"], fontSize=10, leading=14),
            "small": ParagraphStyle("s", parent=base["Normal"], fontSize=8, textColor=colors.grey),
        }
    return _style_cache


def _build_pdf(title: str, kind: str, rows: list[dict], totals: dict | None, notes: str) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title=title,
    )
    st = _styles()
    flow = [Paragraph(title, st["title"])]

    if kind:
        flow.append(Paragraph(f"<i>{kind.title()}</i>", st["small"]))
        flow.append(Spacer(1, 8))

    # Build table from rows. Rows may have {label, qty, rate, amount}.
    header = ["Item", "Qty", "Rate", "Amount"]
    table_data = [header]
    for r in rows or []:
        label = str(r.get("label", ""))
        qty = r.get("qty", "")
        rate = r.get("rate", "")
        amount = r.get("amount", "")
        # Format amounts as INR if numeric
        try:
            if amount not in ("", None):
                amount = money.format_inr(amount, with_symbol=False)
        except Exception:
            pass
        try:
            if rate not in ("", None):
                rate = money.format_inr(rate, with_symbol=False)
        except Exception:
            pass
        table_data.append([label, str(qty), str(rate), str(amount)])

    if len(table_data) > 1:
        tbl = Table(table_data, colWidths=[80 * mm, 22 * mm, 30 * mm, 34 * mm])
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        flow.append(tbl)
        flow.append(Spacer(1, 12))

    if totals:
        lines = []
        for k, v in totals.items():
            try:
                v_fmt = money.format_inr(v)
            except Exception:
                v_fmt = str(v)
            lines.append(f"<b>{k.replace('_', ' ').title()}:</b> {v_fmt}")
        flow.append(Paragraph("<br/>".join(lines), st["body"]))
        flow.append(Spacer(1, 8))

    if notes:
        flow.append(Paragraph(f"<i>{notes}</i>", st["small"]))

    doc.build(flow)
    return buf.getvalue()


def make(args: dict, ctx) -> dict:
    title = args["title"]
    kind = args["kind"]
    rows = args.get("rows", [])
    totals = args.get("totals")
    notes = args.get("notes", "")

    pdf_bytes = _build_pdf(title, kind, rows, totals, notes)

    doc_id = uuid.uuid4().hex[:12]
    key = f"users/{ctx.user_sub}/pdf/{doc_id}.pdf"
    boto3.client("s3", region_name=config.region()).put_object(
        Bucket=config.bucket_name(),
        Key=key,
        Body=pdf_bytes,
        ContentType="application/pdf",
        ServerSideEncryption="AES256",
    )
    return {
        "ok": True,
        "s3_key": key,
        "doc_id": doc_id,
        "size_bytes": len(pdf_bytes),
        "title": title,
    }


def preview(args: dict) -> dict:
    return {
        "en": f"Create PDF '{args.get('title', '')}' with {len(args.get('rows', []))} rows",
    }
