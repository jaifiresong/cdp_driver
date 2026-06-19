"""MCP 服务测试脚本 — 使用 mcp.client.stdio 官方 SDK。
"""
import asyncio
import json
import sys
import time
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


def resolve_command(data: str):
    name = ''
    kwargs = {}
    data = data.strip()
    if not data:
        return name, kwargs

    parts = data.split()
    name = parts[0]
    for p in parts[1:]:
        if "===" not in p:
            continue
        k, v = p.split("===", 1)
        try:
            v = float(v) if "." in v else int(v)
        except ValueError:
            v = v.strip("\"'")
        kwargs[k] = v

    return name, kwargs


async def main():
    script_path = Path(__file__).parent.parent / "mcp_server.py"
    print(script_path)
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(script_path)],
        cwd=str(script_path.parent),
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("MCP 服务已启动，输入工具调用（格式：name key1===val1 key2===val2）")
            print('输入 "list" 查看所有工具，"quit" 或 Ctrl+C 退出\n')

            while True:
                data = await asyncio.to_thread(input, ">>> ")
                name, kwargs = resolve_command(data)

                if name in ("quit", "exit"):
                    break

                if name == "":
                    continue

                if name == "list":
                    tools = await session.list_tools()
                    for t in tools.tools:
                        print(f"{t.name} {t.inputSchema.get('properties')}")
                    continue

                t0 = time.monotonic()
                try:
                    result = await asyncio.wait_for(
                        session.call_tool(name, kwargs),
                        timeout=15.0,
                    )
                    elapsed = time.monotonic() - t0
                    text = "".join(
                        getattr(c, "text", "") for c in result.content
                    )
                    print(f"[{elapsed:.1f}s] {text}")
                except asyncio.TimeoutError:
                    print(f"[TIMEOUT] {name} 调用超时 (>15s)，服务端可能因页面阻塞或断连无响应")
                except Exception as e:
                    print(f"[ERROR] {name}: {e}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print()
