"""MCP server exposing the store tools (stdio transport).

Run:   python -m app.mcp_server
Claude Desktop / any MCP client config:
  {"command": "python", "args": ["-m", "app.mcp_server"], "cwd": "<repo path>"}
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from app import tools

mcp = FastMCP("arabic-merchant-rag")


@mcp.tool()
def search_policies(query: str, k: int = 5) -> list[dict]:
    """Search the store policies (Arabic, any dialect). Returns articles with citation ids like store/returns#1."""
    return tools.search_policies(query, k)


@mcp.tool()
def get_article(citation: str) -> dict:
    """Get the full text of one policy article by its citation id, e.g. store/shipping#3."""
    return tools.get_article(citation)


@mcp.tool()
def order_status(order_id: str, phone_last4: str) -> dict:
    """Look up a (mock) order. Requires the order id (e.g. WA-1001) and the last 4 digits of the customer's phone."""
    return tools.order_status(order_id, phone_last4)


@mcp.tool()
def check_invoice_fields(invoice: dict) -> dict:
    """Basic field checks for a Saudi VAT invoice (VAT number format, 15% VAT math, required fields). Not an official ZATCA validator."""
    return tools.check_invoice_fields(invoice)


if __name__ == "__main__":
    mcp.run()
