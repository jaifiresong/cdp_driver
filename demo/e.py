import asyncio
import base64
import json

from cdp_driver.core.client import CDPClient


async def main():
    async with CDPClient() as client:
        page = await client.active_page()

        await asyncio.sleep(1)
        print('title:', await page.title())
        print('url:', await page.url())

        tree = await page.extract_ax_tree()

        with open('ax.json', 'w',encoding='utf-8') as f:
            json.dump(tree, f,ensure_ascii=False)


asyncio.run(main())
