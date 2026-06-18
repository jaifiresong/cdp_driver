from connection import CDPConnection


class Page:
    """页面层连接：操作单个 tab"""

    def __init__(self, conn: CDPConnection, target_id: str):
        self._conn = conn
        self._target_id = target_id

    @property
    def target_id(self) -> str:
        return self._target_id

    async def send(self, method: str, params: dict | None = None) -> dict:
        """透传底层 CDP 命令"""
        return await self._conn.send(method, params)

    async def close(self):
        await self._conn.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()

    async def navigate(self, url: str) -> dict:
        return await self._conn.send('Page.navigate', {'url': url})

    async def evaluate(self, js_code: str):
        result = await self._conn.send('Runtime.evaluate', {
            'expression': js_code,
            'returnByValue': True,
        })
        exc = result.get('exceptionDetails')
        if exc:
            raise RuntimeError(
                str(exc.get('exception', {}).get('description', exc.get('text', '')))
            )
        return result.get('result', {}).get('value')

    async def title(self) -> str:
        return (await self.evaluate('document.title')) or ''

    async def url(self) -> str:
        return (await self.evaluate('document.URL')) or ''
