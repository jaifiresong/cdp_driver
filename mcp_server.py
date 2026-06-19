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
import functools
import inspect
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from mcp.server.fastmcp import FastMCP, Image
from tools import BrowserTools

mcp = FastMCP("cdp_driver")

_log = print


def _setup_logging(log_file: str) -> logging.Logger:
    """配置文件日志，返回 cdp_driver logger。"""
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("cdp_driver")
    logger.setLevel(logging.DEBUG)
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    logger.addHandler(fh)
    return logger


def _wrap_tool(fn, logger: logging.Logger):
    """包装工具函数，自动记录调用参数、结果和异常，同时保留签名供 FastMCP 使用。"""
    sig = inspect.signature(fn)

    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        name = fn.__name__
        logger.info("→ %s %s", name, json.dumps(kwargs, default=str, ensure_ascii=False)[:2000])
        try:
            result = await fn(*args, **kwargs)
            logger.info("← %s: %s", name, str(result)[:2000])
            return result
        except Exception as e:
            logger.error("✗ %s: %s", name, e, exc_info=True)
            raise

    wrapper.__signature__ = sig  # type: ignore[attr-defined]
    for attr in ("_is_tool", "_tool_schema"):
        if hasattr(fn, attr):
            setattr(wrapper, attr, getattr(fn, attr))
    return wrapper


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
    parser.add_argument("--log-file", default=str(Path(__file__).parent / "tmp" / "cdp_driver.log"),
                        help="日志文件路径")
    args = parser.parse_args()

    logger = _setup_logging(args.log_file)
    logger.info("cdp_driver MCP Server 启动 (host=%s, port=%s, log=%s)",
                 args.host, args.port, args.log_file)

    bt = BrowserTools()

    # 自动连接
    try:
        import asyncio

        asyncio.run(bt.connect(host=args.host, port=args.port))
    except Exception as e:
        logger.warning("自动连接失败: %s (host=%s, port=%s)", e, args.host, args.port)
        _log(f"[cdp_driver] 自动连接失败，请先启动 Chrome 并确认 --remote-debugging-port={args.port}", file=sys.stderr)

    # 注册工具（包装后自动记录调用日志）
    _wrap = lambda fn: _wrap_tool(fn, logger)
    mcp.add_tool(_wrap(bt.connect))
    mcp.add_tool(_wrap(bt.close))
    mcp.add_tool(_wrap(bt.open_page))
    mcp.add_tool(_wrap(bt.active_page))
    mcp.add_tool(_wrap(bt.navigate))
    mcp.add_tool(_wrap(bt.title))
    mcp.add_tool(_wrap(bt.url))
    mcp.add_tool(_wrap(bt.evaluate))
    mcp.add_tool(_wrap(bt.snapshot))
    mcp.add_tool(_wrap(bt.get_html))
    mcp.add_tool(_wrap(bt.get_text))
    mcp.add_tool(_wrap(bt.get_content))
    mcp.add_tool(_wrap(_screenshot_wrapper(bt)))
    mcp.add_tool(_wrap(bt.click))
    mcp.add_tool(_wrap(bt.scroll))
    mcp.add_tool(_wrap(bt.fill))

    try:
        mcp.run(transport="stdio")
    finally:
        logger.info("cdp_driver MCP Server 退出")


if __name__ == "__main__":
    main()
