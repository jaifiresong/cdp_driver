import asyncio

from cdp_driver.core.client import CDPClient


async def main():
    async with CDPClient() as client:
        page = await client.active_page()
        await asyncio.sleep(1)
        print('title:', await page.title())
        print('url:', await page.url())

        await asyncio.sleep(3)

        await page.scroll(distance=None)


asyncio.run(main())
