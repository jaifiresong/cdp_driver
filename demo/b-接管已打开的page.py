import asyncio

from core.client import CDPClient


async def main():
    async with CDPClient() as client:
        page = await client.active_page()
        print('title:', await page.title())
        print('url:', await page.url())


asyncio.run(main())
