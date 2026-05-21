#!/usr/bin/env python3
"""
Generic MCP service for WY-Agent.

This module intentionally avoids project-specific business logic. It provides
small, safe tools that demonstrate how to expose reusable capabilities through
MCP and can be extended by downstream users.
"""

import ast
import operator
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastmcp.server import FastMCP

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from settings import McpSettings as Config


VERSION = "1.0.0"

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 10:
            raise ValueError("Exponent is too large")
        return _OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Only numeric arithmetic is allowed")


def _calculate(expression: str) -> float:
    parsed = ast.parse(expression, mode="eval")
    return _safe_eval(parsed)


def create_server() -> FastMCP:
    config = Config.get_mcp_server_config()
    mcp = FastMCP(
        name=config["name"],
        instructions=(
            "Generic MCP service for WY-Agent. Provides reusable utility tools "
            "for service introspection, time lookup, text statistics, echo, and "
            "safe arithmetic."
        ),
    )

    @mcp.tool()
    async def get_server_info() -> Dict[str, Any]:
        """Return basic metadata about this MCP service."""
        return {
            "success": True,
            "name": config["name"],
            "version": VERSION,
            "tools": [
                "get_server_info",
                "echo",
                "get_current_time",
                "summarize_text",
                "calculate",
            ],
            "workspace_dir": config["workspace_dir"],
        }

    @mcp.tool()
    async def echo(message: str) -> Dict[str, Any]:
        """Return the input message unchanged."""
        return {
            "success": True,
            "message": message,
            "length": len(message),
        }

    @mcp.tool()
    async def get_current_time(timezone: Optional[str] = "UTC") -> Dict[str, Any]:
        """
        Return the current time for an IANA timezone.

        Args:
            timezone: IANA timezone name, for example "UTC" or "Asia/Shanghai".
        """
        try:
            tz = ZoneInfo(timezone or "UTC")
        except ZoneInfoNotFoundError:
            return {
                "success": False,
                "error": f"Unknown timezone: {timezone}",
            }

        now = datetime.now(tz)
        return {
            "success": True,
            "timezone": timezone or "UTC",
            "iso": now.isoformat(),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
        }

    @mcp.tool()
    async def summarize_text(text: str) -> Dict[str, Any]:
        """Return simple statistics for a text string."""
        lines = text.splitlines()
        words = text.split()
        chars = len(text)
        non_space_chars = len("".join(text.split()))
        return {
            "success": True,
            "characters": chars,
            "non_space_characters": non_space_chars,
            "words": len(words),
            "lines": len(lines),
            "preview": text[:200],
        }

    @mcp.tool()
    async def calculate(expression: str) -> Dict[str, Any]:
        """
        Evaluate a simple arithmetic expression.

        Supports numbers, parentheses, +, -, *, /, //, %, and **. Names,
        function calls, attributes, and imports are rejected.
        """
        try:
            result = _calculate(expression)
        except Exception as exc:
            return {
                "success": False,
                "error": str(exc),
            }
        return {
            "success": True,
            "expression": expression,
            "result": result,
        }

    return mcp


if __name__ == "__main__":
    server_config = Config.get_mcp_server_config()
    print(f"Starting MCP server: {server_config}")
    create_server().run(
        transport="http",
        host=server_config["host"],
        port=server_config["port"],
    )
