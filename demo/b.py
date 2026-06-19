import asyncio
import base64
from client import CDPClient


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
        page = await client.active_page()

        await asyncio.sleep(1)

        print('title:', await page.title())
        print('title:', await page.url())
        print(await page.get_content())



        # print(await page.get_text())
        # print(await page.get_html())
        d = await page.screenshot('@e614')
        base64_to_image(d, "snapshot.png")
        print(d[0:100])



asyncio.run(main())
