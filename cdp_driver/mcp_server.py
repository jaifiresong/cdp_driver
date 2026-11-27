#!/usr/bin/env python3
"""CDP 浏览器自动化 MCP Server。

基于 MCPServer 框架（mcp 2.x，旧名 FastMCP），通过 stdio 暴露 BrowserTools 的全部工具。
供 Claude Desktop、Codex 等 MCP 客户端调用。

Usage:
    uv run python -m cdp_driver.mcp_server [--host HOST] [--port PORT]

MCP 客户端配置:
    {
        "mcpServers": {
            "cdp_driver": {
                "command": "uv",
                "args": ["run", "python", "-m", "cdp_driver.mcp_server"]
            }
        }
    }
"""

import argparse
import base64
import copy
import functools
import inspect
import io
import json
import logging
import os
import sys
from logging.config import dictConfig
from pathlib import Path

# 确保 Windows 控制台输出使用 UTF-8，避免中文乱码
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')


from mcp.server.mcpserver import MCPServer, Image
from .tools import BrowserTools

_LOGGING_CONFIG = {
    'version': 1,  # 必须是 1，这是 logging 配置字典的版本号（Python logging 标准）

    'disable_existing_loggers': False,  # 非常重要！False 表示不自动禁用已存在的 logger
    # 如果设为 True，会关闭所有未在下面显式定义的 logger（包括 Django 内置的），容易导致日志全部消失

    # 定义日志格式（formatter），相当于模板
    # %(asctime)s     : 时间戳，例如 2026-01-28 15:30:45,123
    # %(levelname)s   : 日志级别，如 INFO、WARNING、ERROR
    # %(name)s        : logger 的名字，例如 asyncio、django.request、access
    # %(message)s     : 实际日志内容
    # %(module)s      : 模块
    # %(funcName)s    : 函数
    # %(lineno)d      : 行号
    # %(pathname)s    : 文件路径
    'formatters': {
        'verbose': {
            'format': '%(asctime)s [%(levelname)s] %(pathname)s@%(funcName)s:%(lineno)d %(message)s',
        },
        'simple': {
            'format': '%(asctime)s [%(levelname)s] %(pathname)s@%(funcName)s:%(lineno)d %(message)s',
        },
    },

    # 定义日志输出目的地（handler）
    'handlers': {
        'console': {  # 输出到控制台（stdout/stderr）
            'level': 'INFO',  # 只输出 INFO 及以上级别（INFO、WARNING、ERROR、CRITICAL）
            'class': 'logging.StreamHandler',  # 标准流输出 handler
            'formatter': 'simple',  # 使用上面定义的 simple 格式
        },

        'cdp_driver': {
            'level': 'DEBUG',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '',  # 在 main() 中根据 --log-file 参数设置
            'encoding': 'utf-8',
            'maxBytes': 10 * 1024 * 1024,
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },

    'loggers': {
        'root': {
            'handlers': ['console'],
            'level': 'INFO',  # 关键：设为 INFO
        },

        'cdp_driver': {
            'handlers': ['console', 'cdp_driver'],
            'level': 'DEBUG',
            'propagate': False,  # 隔离 MCP 框架的 root handler
        },
    },
}

_logger = logging.getLogger("cdp_driver")


def _wrap_tool(fn, logger: logging.Logger):
    """包装工具函数，自动记录调用参数、结果和异常，同时保留签名供 MCPServer 使用。"""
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


def _default_log_dir() -> Path:
    """返回跨平台的默认日志目录，避免污染用户当前工作目录。

    - Windows：`%LOCALAPPDATA%/cdp_driver/logs`
    - 其他平台：`$XDG_STATE_HOME/cdp_driver/logs`（未设置时回落到 `~/.local/state`）

    历史行为是 `Path.cwd()/logs`，但通过 uvx 或 MCP 客户端启动时，cwd 往往是
    用户家目录或客户端自己的目录，会在那里凭空建出 logs 文件夹。
    """
    if sys.platform == 'win32':
        base = os.environ.get('LOCALAPPDATA') or str(Path.home() / 'AppData' / 'Local')
    else:
        base = os.environ.get('XDG_STATE_HOME') or str(Path.home() / '.local' / 'state')
    return Path(base) / 'cdp_driver' / 'logs'


def main():
    parser = argparse.ArgumentParser(description="CDP 浏览器自动化 MCP Server")
    parser.add_argument("--host", default="127.0.0.1", help="Chrome DevTools 主机地址")
    parser.add_argument("--port", type=int, default=9222, help="Chrome DevTools 端口号")
    parser.add_argument("--log-file", default="", help="日志文件路径（默认写入平台日志目录，见 _default_log_dir）")
    args = parser.parse_args()

    log_file = args.log_file or str(_default_log_dir() / 'cdp_driver.log')
    log_config = copy.deepcopy(_LOGGING_CONFIG)
    try:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        # 日志目录不可写时降级为仅控制台输出，避免 MCP server 因为写不了日志而起不来
        log_config['handlers'].pop('cdp_driver', None)
        log_config['loggers']['cdp_driver']['handlers'] = ['console']
        sys.stderr.write(f'[cdp_driver] 无法创建日志目录，已降级为仅控制台输出: {exc}\n')
        log_file = '(仅控制台输出)'
    else:
        log_config['handlers']['cdp_driver']['filename'] = log_file
    dictConfig(log_config)

    _logger.info("cdp_driver MCP Server 启动 (host=%s, port=%s, log=%s)", args.host, args.port, log_file)

    bt = BrowserTools()

    # 自动连接
    # try:
    #     import asyncio
    #
    #     asyncio.run(bt.connect(host=args.host, port=args.port))
    # except Exception as e:
    #     _logger.warning("自动连接失败: %s (host=%s, port=%s)", e, args.host, args.port)
    #     print(f"[cdp_driver] 自动连接失败，请先启动 Chrome 并确认 --remote-debugging-port={args.port}", file=sys.stderr)

    mcp = MCPServer("cdp_driver")
    # 注册工具（包装后自动记录调用日志）
    _wrap = lambda fn: _wrap_tool(fn, _logger)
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
    mcp.add_tool(_wrap(bt.start_network_capture))
    mcp.add_tool(_wrap(bt.stop_network_capture))
    mcp.add_tool(_wrap(bt.clear_network_requests))
    mcp.add_tool(_wrap(bt.get_network_requests))
    mcp.add_tool(_wrap(bt.click))
    mcp.add_tool(_wrap(bt.scroll))
    mcp.add_tool(_wrap(bt.fill))
    mcp.add_tool(_wrap(bt.go_back))
    mcp.add_tool(_wrap(bt.close_page))

    try:
        mcp.run(transport="stdio")
    finally:
        _logger.info("cdp_driver MCP Server 退出")


if __name__ == "__main__":
    # uv run python -m cdp_driver.mcp_server
    main()
