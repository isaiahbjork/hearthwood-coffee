import asyncio, sys, os
from playwright.async_api import async_playwright
HERE=os.path.dirname(os.path.abspath(__file__))
async def main(keys, scale):
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={"width":1100,"height":1515}, device_scale_factor=scale)
        for k in keys:
            await pg.goto(f"file://{HERE}/label.html?c={k}"); await pg.wait_for_timeout(400)
            await pg.locator("#L").screenshot(path=f"{HERE}/label-{k}.png", omit_background=True)
        await b.close()
asyncio.run(main(sys.argv[1].split(","), float(sys.argv[2]) if len(sys.argv)>2 else 1.5))
