import asyncio

from client import CDPClient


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
        await asyncio.sleep(3)
        await page.click('@e4')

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
