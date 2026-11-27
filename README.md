# cdp_driver

基于 Chrome DevTools Protocol (CDP) 的轻量异步 Python 浏览器自动化库，专为 AI Agent 设计。

通过 WebSocket 直连 Chrome/Chromium，不捆绑浏览器、不依赖 Node.js，依赖仅 `websockets` + `mcp`。

## 快速开始

### 1. 启动带调试端口的 Chrome

cdp_driver 不捆绑也不启动浏览器，它连接一个**已经运行、且开着 DevTools 端口**的 Chrome。

```bash
# macOS
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --remote-debugging-port=9222 \
  --user-data-dir="$HOME/.cdp-profile"

# Windows (PowerShell)
& "C:\Program Files\Google\Chrome\Application\chrome.exe" `
  --remote-debugging-port=9222 `
  --user-data-dir="$env:TEMP\cdp-profile"

# Linux
google-chrome --remote-debugging-port=9222 --user-data-dir="$HOME/.cdp-profile"
```

**三个常见坑**

- **Chrome 136+ 必须指定 `--user-data-dir`**：从该版本起，只有非默认的用户数据目录才会开放远程调试端口，否则端口静默不监听。Edge / Brave 等 Chromium 内核浏览器同样适用（[Chrome 官方说明](https://developer.chrome.com/blog/remote-debugging-port)）。
- 已有 Chrome 在运行时，新参数不会附加到旧进程。请**完全退出 Chrome** 后再执行（Windows 可检查任务管理器里没有残留的 chrome.exe）。
- 自检：浏览器访问 http://127.0.0.1:9222/json/version 应返回一段 JSON；打不开就说明端口没起来。

### 2. 安装

```bash
# 推荐：装成常驻命令，启动最快
uv tool install cdp-driver
cdp-driver --help

# 或：不安装，临时运行（首次下载依赖，之后走缓存），uvx 默认从 PyPI（pypi.org）解析包
uvx cdp-driver

# 直接从仓库运行
uvx --from "git+https://github.com/jaifiresong/cdp_driver" cdp-driver
# 直接从仓库安装
uv tool install "cdp-driver @ git+https://github.com/jaifiresong/cdp_driver"
```

### 3. 接入 MCP 客户端

直接从仓库运行时，最小配置：

```json
{
  "mcpServers": {
    "cdp_driver": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/jaifiresong/cdp_driver", "cdp-driver"]
    }
  }
}
```

用 `uv tool install` 的话，最小配置：

```json
{
    "mcpServers": {
        "cdp_driver": {
            "command": "cdp-driver"
        }
    }
}
```

用 `uvx` 临时运行（建议钉版本，避免自动升级打乱长期挂着的服务）：

```json
{
    "mcpServers": {
        "cdp_driver": {
            "command": "uvx",
            "args": ["--from", "cdp-driver==0.1.0", "cdp-driver"]
        }
    }
}
```

Claude Code 用户也可以一行接入：

```bash
claude mcp add cdp_driver -- uvx cdp-driver
```

启动参数：`--host`（默认 `127.0.0.1`）、`--port`（默认 `9222`）、`--log-file`。

日志默认写入系统日志目录，不再污染当前工作目录：Windows 为 `%LOCALAPPDATA%\cdp_driver\logs\cdp_driver.log`，其他平台为 `$XDG_STATE_HOME/cdp_driver/logs/cdp_driver.log`（未设置时回落 `~/.local/state`）。

> **安全提示**：cdp_driver 连接的是你**已登录**的 Chrome，接入的 agent 因此能读取你当前有权限访问的所有页面内容（邮箱、后台、网银等）。请只通过 stdio 交给可信客户端，不要把它改成 HTTP/SSE 监听端口对外暴露。

### 4. 验证链路

在 agent 里发一句：

> 用 cdp_driver 连接浏览器，打开 https://example.com，返回页面标题。

返回 `Example Domain` 就说明整条链路通了。

| 现象 | 原因 |
|------|------|
| `connect` 超时 / 拒绝连接 | Chrome 没带 `--remote-debugging-port`，或 136+ 缺 `--user-data-dir` |
| 报"没有活跃页面，请先调用 open_page 或 active_page" | 还没选中标签页 |
| `Unknown ref @eN` | `@eN` 来自上一次快照，页面变化后需重新 `snapshot` |
| 找不到日志文件 | 见上一节默认路径，或用 `--log-file` 显式指定 |

### 5. 编程式使用（作为库）

```python
import asyncio
from cdp_driver.core.client import CDPClient

async def main():
    async with CDPClient() as client:
        page = await client.open_page("https://www.baidu.com/")
        await asyncio.sleep(1)

        print(await page.title())
        print(await page.snapshot())       # 可交互元素列表
        print(await page.get_content())    # 无障碍树结构化视图
        print(await page.get_text())       # DOM → Markdown

        await page.fill("@e1", "搜索内容")
        await page.click("@e2")

asyncio.run(main())
```

## 工具列表（22 个）

### 生命周期
| 工具 | 说明 |
|------|------|
| `connect` | 连接 Chrome DevTools 端口 |
| `close` | 断开连接 |
| `open_page` | 打开新标签页 |
| `active_page` | 切换到当前激活的标签页 |
| `close_page` | 关闭当前标签页（之后需 `open_page` / `active_page` 切换） |

### 导航与信息
| 工具 | 说明 |
|------|------|
| `navigate` | 导航到指定 URL |
| `go_back` | 返回上一页（等价浏览器后退按钮） |
| `title` | 获取页面标题 |
| `url` | 获取当前 URL |

### 内容提取
| 工具 | 说明 |
|------|------|
| `snapshot` | 可交互元素列表（带 @eN 引用） |
| `get_text` | DOM → Markdown 结构化文本 |
| `get_content` | 无障碍树结构化视图 |
| `get_html` | 完整 HTML 源代码 |
| `screenshot` | 全页或元素截图（PNG base64） |

### 网络监听
| 工具 | 说明 |
|------|------|
| `start_network_capture` | 开始监听当前页面的接口请求和响应 |
| `stop_network_capture` | 停止监听当前页面的 Network 请求 |
| `clear_network_requests` | 清空已记录的 Network 请求 |
| `get_network_requests` | 获取已记录的请求，默认返回 XHR / Fetch，并尽量包含响应体 |

### 交互
| 工具 | 说明 |
|------|------|
| `click` | 点击元素（@e1） |
| `fill` | 填充表单（支持 input / select） |
| `scroll` | 拟人滚轮滚动 |

### 其他
| 工具 | 说明 |
|------|------|
| `evaluate` | 执行任意 JavaScript |

## 内容提取对比

三种视图各有侧重：

- **`snapshot`**：仅返回可交互元素（按钮、输入框、链接等），带 `@eN` 编号供后续 click/fill 使用，最省 token
- **`get_content`**：基于无障碍树的完整页面结构，包含标题层级、文本、链接、表单状态，适合 AI 理解页面语义
- **`get_text`**：DOM → Markdown 转换，保留排版结构，适合提取文章/文档内容

## 反爬注意事项

以下 CDP 命令可被前端 JS 检测到，本项目已规避：

- `Accessibility.enable` — 会修改 DOM 结构，公开可检测。仅在 `snapshot`/`get_content` 时按需启用
- `DOM.enable` / `Runtime.enable` / `Page.enable` — 启用后某些浏览器行为会变化

交互操作（click/fill/scroll）均通过 `Runtime.callFunctionOn` 注入，不在 API 层面留痕。滚轮滚动加入了随机步长和延迟，模拟真人操作。

接口抓取使用 `Network.enable` 并监听 `Network.requestWillBeSent`、`Network.responseReceived`、`Network.loadingFinished`、`Network.loadingFailed`；响应体在 `loadingFinished` 后通过 `Network.getResponseBody` 获取。

## LangChain 集成

```python
from cdp_driver.tools import BrowserTools

bt = BrowserTools()
await bt.connect()
agent = create_react_agent(llm, bt.as_langchain_tools())
```

需要额外安装 `langchain-core` 和 `pydantic`。

## 架构

```
cdp_driver/
  core/
    connection.py    → WebSocket 传输层（请求响应匹配、事件分发）
    client.py        → 浏览器层（连接/发现 targets、Page 池）
    page.py          → 标签页层（AX 树快照、点击、滚动、填充、evaluate）
    js_code_template/ → JS 代码片段模板（markdown 格式，占位符替换）
  tools.py         → 工具层（@tool 装饰器 + BrowserTools 类）
  mcp_server.py    → MCP 入口（MCPServer，mcp 2.x，stdio 传输）
```

## License

MIT
