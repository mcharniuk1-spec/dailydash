import asyncio, subprocess, sys, time
from playwright.async_api import async_playwright
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8765", "-d", "/home/claude/dash/site"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
TABS = sys.argv[1].split(",")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for t in TABS:
            await pg.goto(f"http://localhost:8765/index.html#{t}")
            await pg.wait_for_timeout(1500)
            await pg.screenshot(path=f"/home/claude/dash/s_{t}.png", full_page=False)
            h = await pg.evaluate(f"document.getElementById('{t}').scrollHeight")
            print(t, "scrollHeight", h)
        print("errors:", errs[:10])
        await b.close()
asyncio.run(main())
srv.terminate()
