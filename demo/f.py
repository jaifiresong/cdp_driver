import asyncio
from cdp_driver.core.client import CDPClient


async def main():
    async with CDPClient() as client:
        page = await client.active_page()

        await page.start_network_capture()
        await page.navigate("https://www.douyin.com/user/MS4wLjABAAAAxaSHyjKQyfWHKjIS1mYbpxxEQZpT8ogl_eyks2M_Twc")

        await asyncio.sleep(3)

        requests = page.get_network_requests()
        print(requests)


asyncio.run(main())
