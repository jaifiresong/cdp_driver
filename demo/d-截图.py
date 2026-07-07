import asyncio
import base64
from cdp_driver.core.client import CDPClient


def base64_to_image(base64_str: str, save_path: str):
    # 去除base64前缀 data:image/xxx;base64,
    if "," in base64_str:
        base64_str = base64_str.split(",")[1]

    # 解码
    img_data = base64.b64decode(base64_str)

    # 写入文件
    with open(save_path, "wb") as f:
        f.write(img_data)


async def main():
    async with CDPClient() as client:
        page = await client.open_page()
        await page.navigate('https://www.zhipin.com/web/geek/jobs')
        await asyncio.sleep(1)
        print('title:', await page.title())
        print('url:', await page.url())

        await asyncio.sleep(3)
        print(await page.get_content())
        await page.click('@e29')
        await asyncio.sleep(1)
        await page.scroll(distance=1440)

        d = await page.screenshot()
        base64_to_image(d, "snapshot.png")

        print(await page.snapshot())


asyncio.run(main())
