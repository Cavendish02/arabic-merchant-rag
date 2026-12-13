"""Agent tools for the mock store. Plain functions, shared by the API and the MCP server.

- search_policies: hybrid/BM25 retrieval with citations
- get_article: full text of one article by citation id
- order_status: mock order lookup; needs the last 4 phone digits, so the tool
  never reveals an order to someone who only guessed its number
- check_invoice_fields: basic field checks for a Saudi VAT invoice. These are
  simple sanity checks, NOT a ZATCA compliance validator.
"""

from __future__ import annotations

import json
import os
import re
from datetime import date
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORDERS = Path(os.getenv("ORDERS_FILE", ROOT / "data" / "store_api" / "orders.json"))
VAT_RATE = 0.15
_VAT_NO = re.compile(r"^3\d{13}3$")


@lru_cache(maxsize=1)
def _orders() -> dict[str, dict]:
    return {o["order_id"].upper(): o for o in json.loads(ORDERS.read_text(encoding="utf-8"))}


def _retriever():
    from app.main import retriever  # reuse the API's configured retriever (bm25 or hybrid)
    return retriever()


def search_policies(query: str, k: int = 5) -> list[dict]:
    hits = _retriever().search(query, max(1, min(k, 10)))
    return [{"citation": h.chunk.id, "title": h.chunk.title, "text": h.chunk.text, "score": round(h.score, 4)}
            for h in hits]


def get_article(citation: str) -> dict:
    for c in _all_chunks():
        if c.id == citation:
            return {"citation": c.id, "doc_title": c.doc_title, "title": c.title, "text": c.text}
    return {"error": f"لا توجد مادة بالمعرف {citation}"}


def _all_chunks():
    from app.corpus import load_dir
    from app.main import DATA_DIR
    return load_dir(DATA_DIR)


def order_status(order_id: str, phone_last4: str) -> dict:
    o = _orders().get(order_id.strip().upper())
    if not o or o["phone_last4"] != phone_last4.strip():
        return {"error": "لم نجد طلبًا بهذا الرقم وآخر 4 أرقام من الجوال. تأكد من البيانات."}
    return {k: v for k, v in o.items() if k != "phone_last4"} | {"policy": "store/orders#4"}


def check_invoice_fields(invoice: dict) -> dict:
    """Return {"ok": bool, "errors": [...], "warnings": [...]}.

    Expected keys: invoice_number, issue_date (YYYY-MM-DD), seller_name, seller_vat_number,
    total_excl_vat, vat_amount, total_incl_vat; for a business buyer (buyer_vat_number
    present) also buyer_name.
    """
    errors, warnings = [], []
    for f in ("invoice_number", "issue_date", "seller_name", "seller_vat_number",
              "total_excl_vat", "vat_amount", "total_incl_vat"):
        if invoice.get(f) in (None, ""):
            errors.append(f"الحقل مفقود: {f}")

    for f in ("seller_vat_number", "buyer_vat_number"):
        v = str(invoice.get(f) or "")
        if v and not _VAT_NO.match(v):
            errors.append(f"{f}: الرقم الضريبي يجب أن يكون 15 رقمًا يبدأ وينتهي بالرقم 3")

    if invoice.get("buyer_vat_number") and not invoice.get("buyer_name"):
        errors.append("فاتورة منشأة: اسم المشتري مطلوب مع رقمه الضريبي (store/orders#2)")

    if invoice.get("issue_date"):
        try:
            if date.fromisoformat(str(invoice["issue_date"])) > date.today():
                errors.append("تاريخ الفاتورة في المستقبل")
        except ValueError:
            errors.append("issue_date: الصيغة المطلوبة YYYY-MM-DD")

    try:
        net, vat, gross = (float(invoice[k]) for k in ("total_excl_vat", "vat_amount", "total_incl_vat"))
        if abs(net * VAT_RATE - vat) > 0.01:
            errors.append(f"مبلغ الضريبة {vat} لا يساوي 15% من {net} ({round(net * VAT_RATE, 2)})")
        if abs(net + vat - gross) > 0.01:
            errors.append("الإجمالي شامل الضريبة لا يساوي الصافي + الضريبة")
    except (KeyError, TypeError, ValueError):
        if not errors:
            errors.append("المبالغ يجب أن تكون أرقامًا")

    if not invoice.get("buyer_vat_number"):
        warnings.append("فاتورة مبسطة (بدون رقم ضريبي للمشتري)")
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "note": "فحص أساسي للحقول وليس تحققًا رسميًا من متطلبات هيئة الزكاة والضريبة والجمارك"}
