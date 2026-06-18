import asyncio
import json
import urllib.request

from connection import CDPConnection
from page import Page

"""
API 反爬安全评估
- Runtime.evaluate --- API 层面不留痕迹，但要注意注入的 JS 代码本身别太可疑

以后加新功能时有风险的命令
- Accessibility.enable — 会修改 DOM 结构，JS 可检测（常见反爬检查点）
- Runtime.enable / Page.enable — 启用 domain 监听后某些行为会变
- DOM.enable — 开启 DOM 代理追踪
"""


class Driver:
    """浏览器层连接：管理 targets"""

    def __init__(self, conn: CDPConnection):
        self._conn = conn

    async def open_tab(self, url: str | None = None) -> str:
        if not url:
            url = 'about:blank'
        result = await self._conn.send('Target.createTarget', {'url': url})
        return result['targetId']

    async def enable_discovery(self) -> None:
        await self._conn.send('Target.setDiscoverTargets', {'discover': True})

    def on(self, method: str, callback):
        """按方法名注册 CDP 事件回调 callback(params: dict)"""

        def _wrap(event_method: str, params: dict):
            if event_method == method:
                return callback(params)
            return None

        self._conn.on_event(_wrap)

    async def close(self):
        await self._conn.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()


class CDPClient:
    """会话入口：创建 Driver、管理 Page 池"""

    def __init__(self, host: str = '127.0.0.1', port: int = 9222):
        self._host = host
        self._port = port
        self._driver: Driver | None = None
        self._pages: dict[str, Page] = {}
        self._new_page_callback = None

    def _fetch_browser_ws_url(self) -> str:
        resp = urllib.request.urlopen(
            f'http://{self._host}:{self._port}/json/version', timeout=5)
        return json.loads(resp.read())['webSocketDebuggerUrl']

    async def connect(self) -> None:
        if self._driver is not None:
            await self.close()
        ws_url = await asyncio.to_thread(self._fetch_browser_ws_url)
        conn = CDPConnection()
        await conn.connect(ws_url)
        self._driver = Driver(conn)
        await self._driver.enable_discovery()
        self._driver.on('Target.targetCreated', self._on_target_created)

    async def _on_target_created(self, params: dict) -> None:
        info = params.get('targetInfo', {})
        if info.get('type') != 'page':
            return
        target_id = info['targetId']
        if target_id in self._pages:
            return
        ws_url = f'ws://{self._host}:{self._port}/devtools/page/{target_id}'
        conn = CDPConnection()
        await conn.connect(ws_url)
        page = Page(conn, target_id)
        self._pages[target_id] = page
        cb = self._new_page_callback
        if cb:
            result = cb(page)
            if asyncio.iscoroutine(result):
                await result

    def on_new_page(self, callback):
        """注册回调 callback(page: Page)，每当浏览器自动创建新 tab 时触发"""
        self._new_page_callback = callback

    async def open_page(self, url: str | None = None) -> Page:
        target_id = await self._driver.open_tab(url)
        existing = self._pages.get(target_id)
        if existing is not None:
            return existing
        self._pages[target_id] = None
        try:
            ws_url = f'ws://{self._host}:{self._port}/devtools/page/{target_id}'
            conn = CDPConnection()
            await conn.connect(ws_url)
            page = Page(conn, target_id)
            self._pages[target_id] = page
            return page
        except BaseException:
            self._pages.pop(target_id, None)
            raise

    async def close(self) -> None:
        for page in list(self._pages.values()):
            if page is not None:
                await page.close()
        self._pages.clear()
        if self._driver:
            await self._driver.close()

    async def __aenter__(self):
        try:
            await self.connect()
        except BaseException:
            await self.close()
            raise
        return self

    async def __aexit__(self, *args):
        await self.close()


if __name__ == '__main__':
    async def main():
        async with CDPClient() as client:
            # page = await client.open_page('https://example.com/')
            page = await client.open_page('https://www.zhipin.com/web/geek/jobs')

            await asyncio.sleep(1)

            print('title:', await page.title())
            print('title:', await page.url())
            print(await page.snapshot())
            # await page.snapshot()
            # print(await page.extract_ax_tree())

            # await page.fill('@e34','日历')
            await page.click('@e4')
            await asyncio.sleep(3)
            await page.scroll(distance=9000)

            # await asyncio.sleep(3)
            #
            # await page.click('@e1')
            # await asyncio.sleep(1)
            # print('=============')
            # print(await page.snapshot())
            #
            # print('title:', await page.title())
            # print('title:', await page.url())


    asyncio.run(main())
