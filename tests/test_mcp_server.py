import asyncio
import json

import pytest

pytest.importorskip("mcp")

from app.mcp_server import mcp  # noqa: E402


def _call(name, args):
    async def run():
        result = await mcp.call_tool(name, args)
        content = result[0] if isinstance(result, tuple) else result
        return json.loads(content[0].text)

    return asyncio.run(run())


def test_lists_four_tools():
    names = {t.name for t in asyncio.run(mcp.list_tools())}
    assert names == {"search_policies", "get_article", "order_status", "check_invoice_fields"}


def test_order_status_over_mcp():
    assert _call("order_status", {"order_id": "WA-1003", "phone_last4": "5502"})["status"] == "تم التوصيل"


def test_get_article_over_mcp():
    assert _call("get_article", {"citation": "store/returns#1"})["title"] == "مدة الإرجاع"
