# cdp_driver

基于 Chrome DevTools Protocol (CDP) 的轻量异步 Python 浏览器自动化库，专为 AI Agent 设计。

通过 WebSocket 直连 Chrome/Chromium，不捆绑浏览器、不依赖 Node.js，依赖仅 `websockets` + `mcp`。

## 与 Playwright MCP 的差异

|                     | cdp_driver                          | Playwright MCP              |
|---------------------|-------------------------------------|-----------------------------|
| 运行时              | Python 纯异步                       | Node.js                     |
| 浏览器              | 复用系统已安装的 Chrome             | 捆绑 Chromium               |
| 安装体积            | ~50 KB + 2 个 pip 包                | ~400 MB                     |
| 内容提取            | 无障碍树 / DOM→Markdown / 完整 HTML | 无障碍树 + screenshot       |
| 反爬意识            | 内置 CDP 风险标记、拟人滚轮         | 无                          |
| 定位                | AI 网页信息提取                     | E2E 测试                    |

## 快速开始

### 1. 启动 Chrome 调试端口

```bash
# macOS
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222

# Windows
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222

# Linux
google-chrome --remote-debugging-port=9222
```

### 2. 安装

```bash
pip install cdp-driver
```

### 3. 编程式使用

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

### 4. 作为 MCP Server 使用

```bash
uv run python -m cdp_driver.mcp_server --host 127.0.0.1 --port 9222
```

Claude Desktop / Codex 配置：

```json
{
    "mcpServers": {
        "cdp_driver": {
            "command": "uv",
            "args": ["run", "python", "-m", "cdp_driver.mcp_server"]
        }
    }
}
```

## 工具列表（19 个）

### 生命周期
| 工具 | 说明 |
|------|------|
| `connect` | 连接 Chrome DevTools 端口 |
| `close` | 断开连接 |
| `open_page` | 打开新标签页 |
| `active_page` | 切换到当前激活的标签页 |

### 导航与信息
| 工具 | 说明 |
|------|------|
| `navigate` | 导航到指定 URL |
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
