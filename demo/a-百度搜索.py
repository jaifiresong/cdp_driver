import asyncio

from cdp_driver.core.client import CDPClient


async def main():
    async with CDPClient() as client:
        # page = await client.open_page('https://example.com/')
        page = await client.open_page('https://www.baidu.com/')
        await asyncio.sleep(1)
        print('title:', await page.title())
        print('title:', await page.url())
        print(await page.snapshot())
        await page.fill('@e81', '什么是cdp')
        await asyncio.sleep(1)
        await page.click('@e82')


asyncio.run(main())
