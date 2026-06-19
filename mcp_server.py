#!/usr/bin/env python3
"""CDP 浏览器自动化 MCP Server。

基于 FastMCP 框架，通过 stdio 暴露 BrowserTools 的全部工具。
供 Claude Desktop、Codex 等 MCP 客户端调用。

Usage:
    uv run python mcp_server.py [--host HOST] [--port PORT]

MCP 客户端配置:
    {
        "mcpServers": {
            "cdp_driver": {
                "command": "uv",
                "args": ["run", "python", "/path/to/cdp_driver/mcp_server.py"]
            }
        }
    }
"""

import argparse
import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from mcp.server.fastmcp import FastMCP, Image
from tools import BrowserTools

mcp = FastMCP("cdp_driver")

_log = print


def _screenshot_wrapper(bt: BrowserTools):
    """创建截图工具的包装函数，返回 Image + 文本描述。"""

    async def screenshot(ref: str | None = None) -> list:
        """对当前页面或指定元素截图，返回 PNG 图片。

        Args:
            ref: 元素引用（如 @e1），不传则截全页
        """
        data = await bt.screenshot(ref)
        return [
            Image(data=base64.b64decode(data), format="png"),
            "截图完成",
        ]

    return screenshot


def main():
    parser = argparse.ArgumentParser(description="CDP 浏览器自动化 MCP Server")
    parser.add_argument("--host", default="127.0.0.1", help="Chrome DevTools 主机地址")
    parser.add_argument("--port", type=int, default=9222, help="Chrome DevTools 端口号")
    args = parser.parse_args()

    bt = BrowserTools()

    # 自动连接
    try:
        import asyncio

        asyncio.run(bt.connect(host=args.host, port=args.port))
    except Exception:
        _log(f"[cdp_driver] 自动连接失败，请先启动 Chrome 并确认 --remote-debugging-port={args.port}", file=sys.stderr)

    # 注册工具
    mcp.add_tool(bt.connect)
    mcp.add_tool(bt.close)
    mcp.add_tool(bt.open_page)
    mcp.add_tool(bt.active_page)
    mcp.add_tool(bt.navigate)
    mcp.add_tool(bt.title)
    mcp.add_tool(bt.url)
    mcp.add_tool(bt.evaluate)
    mcp.add_tool(bt.snapshot)
    mcp.add_tool(bt.get_html)
    mcp.add_tool(bt.get_text)
    mcp.add_tool(bt.get_content)
    mcp.add_tool(_screenshot_wrapper(bt))
    mcp.add_tool(bt.click)
    mcp.add_tool(bt.scroll)
    mcp.add_tool(bt.fill)

    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
