import sys, asyncio
from playwright.async_api import async_playwright
async def main(out, items, w=1600, h=900):
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"]); c = await b.new_page(viewport=dict(width=w, height=h)); errs = []
        c.on("pageerror", lambda e: errs.append("PAGE " + str(e))); c.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") else None)
        await c.goto("file:///home/claude/web/deck/tool_D_presentation.html"); await c.wait_for_timeout(2500)
        print("slides", await c.evaluate("document.querySelectorAll('.s').length"), await c.evaluate("document.fonts.check('20px LMS')"))
        for i, t in items:
            await c.evaluate(f"window.deck.still({i-1},{t})"); await c.wait_for_timeout(500); await c.screenshot(path=f"{out}_{i:02d}.jpg", type="jpeg", quality=85)
        print(errs[:6]); await b.close()
its = [(int(q.split(":")[0]), float(q.split(":")[1])) for q in sys.argv[2].split(",")]; asyncio.run(main(sys.argv[1], its))
