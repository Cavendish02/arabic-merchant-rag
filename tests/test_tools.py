from app.tools import check_invoice_fields, get_article, order_status, search_policies

GOOD = {
    "invoice_number": "INV-1", "issue_date": "2026-12-01", "seller_name": "متجر واحة",
    "seller_vat_number": "300000000000003", "total_excl_vat": 100, "vat_amount": 15, "total_incl_vat": 115,
}


def test_order_status_needs_matching_phone():
    assert order_status("wa-1001", "4821")["status"] == "تم الشحن"
    assert "phone_last4" not in order_status("WA-1001", "4821")
    assert "error" in order_status("WA-1001", "0000")
    assert "error" in order_status("WA-9999", "4821")


def test_valid_simplified_invoice():
    r = check_invoice_fields(GOOD)
    assert r["ok"] and r["warnings"]


def test_invoice_errors():
    bad = GOOD | {"seller_vat_number": "123", "vat_amount": 10, "buyer_vat_number": "300000000000003"}
    errs = check_invoice_fields(bad)["errors"]
    assert any("15 رقمًا" in e for e in errs)
    assert any("15%" in e for e in errs)
    assert any("اسم المشتري" in e for e in errs)


def test_invoice_missing_fields_and_future_date():
    r = check_invoice_fields({"issue_date": "2999-01-01"})
    assert not r["ok"]
    assert any("المستقبل" in e for e in r["errors"])
    assert any("seller_name" in e for e in r["errors"])


def test_search_and_get_article():
    hits = search_policies("رسوم الشحن", k=3)
    assert hits and hits[0]["citation"] == "store/shipping#3"
    assert get_article("store/shipping#3")["title"] == "رسوم الشحن"
    assert "error" in get_article("store/nope#1")
