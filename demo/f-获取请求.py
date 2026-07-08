import asyncio
import json

from cdp_driver.core.client import CDPClient


async def main():
    async with CDPClient() as client:
        page = await client.active_page()

        await page.start_network_capture()
        await page.navigate("https://www.douyin.com/user/MS4wLjABAAAAxaSHyjKQyfWHKjIS1mYbpxxEQZpT8ogl_eyks2M_Twc")

        for i in range(3):
            await asyncio.sleep(5)

            r = page.get_network_requests()
            for i in r:
                if '/aweme/v1/web/aweme/post/' in i['url']:
                    print(i.keys())
                    with open(f'{i["requestId"]}.json', 'w', encoding='utf-8') as f:
                        # json.dump(i['body'], f, ensure_ascii=False)
                        f.write(i['body'])

            await page.scroll(distance=5000)


asyncio.run(main())
