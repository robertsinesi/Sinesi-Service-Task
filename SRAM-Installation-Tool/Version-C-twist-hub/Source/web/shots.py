import sys, asyncio
from playwright.async_api import async_playwright
async def main(pg, out, items, w, h, bare):
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"]); c = await b.new_page(viewport=dict(width=w, height=h)); errs = []
        c.on("pageerror", lambda e: errs.append(str(e))); c.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") else None)
        await c.goto(f"file:///home/claude/web/{pg}?shot" + ("&bare" if bare else "")); await c.wait_for_timeout(1500)
        for i, (s, t) in enumerate(items): await c.evaluate(f"window.shot({s},{t})"); await c.wait_for_timeout(250); await c.screenshot(path=f"{out}_{i}.png")
        print(errs[:4]); await b.close()
a = sys.argv; asyncio.run(main(a[1], a[2], [tuple(float(q) if k else int(q) for k, q in enumerate(x.split(":"))) for x in a[3].split(",")], int(a[4]) if len(a) > 4 else 1280, int(a[5]) if len(a) > 5 else 760, len(a) > 6))
