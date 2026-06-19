import asyncio

from client import CDPClient


async def main():
    async with CDPClient() as client:

        page = await client.active_page()

        await asyncio.sleep(1)

        print('title:', await page.title())
        print('title:', await page.url())

        # print(await page.get_text())
        print(await page.get_html())
        # print(await page.get_content())


asyncio.run(main())
