# AGENTS.md — cdp_driver

基于 Chrome DevTools Protocol (CDP) 的轻量异步 Python 浏览器驱动库，通过 WebSocket 直连 Chrome/Chromium。

## 环境搭建

- 外部依赖：`websockets`、`mcp`（2.x）。安装方式：`uv pip install websockets "mcp>=2"`
- Python 3.11+（使用了 `asyncio` 及现代类型语法）。
- 可用 Python 环境：`D:\jaifiresong\bili2text\.venv\Scripts\python.exe`

## 架构

```
cdp_driver/
  core/
    client.py       → 浏览器层：CDPClient（连接/发现 targets、Page 池）、Driver（target 管理）
    connection.py   → 传输层：CDPConnection（WebSocket、请求响应匹配、事件分发）
    page.py         → 标签页层：Page（AX 树快照、点击、滚动、填充、evaluate）
    js_code_template/*.md → 通过 Runtime.callFunctionOn 注入的 JS 代码片段
  tools.py        → 工具层：BrowserTools（封装 CDP 操作为 Agent 可调用的工具集）
  mcp_server.py   → MCP 入口：MCPServer（mcp 2.x），通过 stdio 暴露工具给 AI 客户端
```

- 每个 `Page` 持有独立的 `CDPConnection` WebSocket，连接到对应 tab 的 devtools 端点。
- `page.snapshot()` 使用 `Accessibility.getFullAXTree`（CDP Accessibility domain）。可交互元素角色定义见 `cdp_driver/core/page.py:9` 的 `_INTERACTIVE_ROLES`。
- `cdp_driver/mcp_server.py` 启动时只注册工具，不自动连接浏览器。连接由 MCP 客户端通过调用 `connect` 工具按需触发。
- 页面接口抓取由 `Page.start_network_capture()` 启用 `Network.enable`，监听 `Network.requestWillBeSent`、`Network.responseReceived`、`Network.loadingFinished`、`Network.loadingFailed`，并在加载完成后尝试 `Network.getResponseBody`。

## 日志

- 日志配置集中在 `cdp_driver/mcp_server.py:40-95`，通过 `logging.config.dictConfig()` 统一管理。
- 控制台输出 INFO 级别（`StreamHandler`），日志文件使用 `RotatingFileHandler` 输出 DEBUG 级别。
- 默认日志文件路径：`logs/cdp_driver.log`，可通过 `--log-file` 参数覆盖。
- `cdp_driver/core/` 中的模块只通过 `logging.getLogger("cdp_driver")` 获取 logger，不配置 handler，保持库的独立性。
- Windows 控制台中文乱码问题：`cdp_driver/mcp_server.py:33` 在 MCPServer import 之前将 `sys.stderr` 包装为 UTF-8 编码。

## 反爬注意事项

`cdp_driver/core/client.py:1-9` 的模块 docstring 标记了有风险的 CDP 命令：
- `Accessibility.enable` 会修改 DOM 结构，JS 可检测（常见反爬检查点）。
- `Runtime.evaluate` 在 API 层面不留痕迹。
- 新增功能时如需保持隐蔽性，避免使用 `DOM.enable`、`Runtime.enable`、`Page.enable`。

## 常用命令

```bash
# 类型检查（已有 mypy 缓存，确认可用）
uv run mypy .
```

## 代码约定

- **导入方式**：
  - `cdp_driver/core/` 包内使用显式相对导入（`from .connection import CDPConnection`）。
  - 包外通过包名导入（`from cdp_driver.tools import BrowserTools`、`from cdp_driver.core.client import CDPClient`）。
- **JS 模板**：以 `.md` 文件形式存放在 `cdp_driver/core/js_code_template/` 目录。占位符使用 `___变量名___` 语法。`cdp_driver/core/page.py:24` 的 `_resolve_js_code()` 函数从 markdown 代码块中提取 JS 代码，并用 `json.dumps()` 替换占位符。
- **JS 模板注释**：编写 JS 模板中的代码时必须添加清晰的注释，说明核心逻辑。
- **已有注释**：禁止删除代码中的任何已有注释（包括 Python 和 JS），除非用户明确要求删除。
