# AGENTS.md — cdp_driver

基于 Chrome DevTools Protocol (CDP) 的轻量异步 Python 浏览器驱动库，通过 WebSocket 直连 Chrome/Chromium。

## 环境搭建

- 唯一外部依赖是 `websockets`。安装方式：`uv pip install websockets`
- Python 3.12+（使用了 `asyncio` 及现代类型语法）。

## 架构

```
client.py   → 浏览器层：CDPClient（连接/发现 targets、Page 池）、Driver（target 管理）
connection.py → 传输层：CDPConnection（WebSocket、请求响应匹配、事件分发）
page.py     → 标签页层：Page（AX 树快照、点击、滚动、填充、evaluate）
js_code_template/*.md → 通过 Runtime.callFunctionOn 注入的 JS 代码片段
```

- 每个 `Page` 持有独立的 `CDPConnection` WebSocket，连接到对应 tab 的 devtools 端点。
- `page.snapshot()` 使用 `Accessibility.getFullAXTree`（CDP Accessibility domain）。可交互元素角色定义见 `page.py:9` 的 `_INTERACTIVE_ROLES`。

## 反爬注意事项

`client.py:9-15` 的注释标记了有风险的 CDP 命令：
- `Accessibility.enable` 会修改 DOM 结构，JS 可检测（常见反爬检查点）。
- `Runtime.evaluate` 在 API 层面不留痕迹。
- 新增功能时如需保持隐蔽性，避免使用 `DOM.enable`、`Runtime.enable`、`Page.enable`。

## 常用命令

```bash
# 类型检查（已有 mypy 缓存，确认可用）
uv run mypy .
```

## 代码约定

- **导入方式**：使用隐式相对导入（`from connection import CDPConnection`），不带包前缀。
- **JS 模板**：以 `.md` 文件形式存放在 `js_code_template/` 目录。占位符使用 `___变量名___` 语法。`page.py:17` 的 `resolve_js_code()` 函数从 markdown 代码块中提取 JS 代码，并用 `json.dumps()` 替换占位符。
- **JS 模板注释**：编写 JS 模板中的代码时必须添加清晰的注释，说明核心逻辑。
- **已有注释**：禁止删除代码中的任何已有注释（包括 Python 和 JS），除非用户明确要求删除。
