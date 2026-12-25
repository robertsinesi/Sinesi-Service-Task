"""pictures of the assembly steps from the 3D page: stills.py C|D outdir [bare]"""
import sys, asyncio, os
from playwright.async_api import async_playwright
V, OUT, BARE = sys.argv[1], sys.argv[2], len(sys.argv) > 3; os.makedirs(OUT, exist_ok=True)
L = [("0_all_parts", 0, .3), ("1_body", 1, 2.7), ("2a_lever", 2, 2.35), ("2b_springs", 2, 8), ("3_front_bar", 3, 2.1), ("3b_front_bar_screws", 3, 4.0), ("4_thread", 4, 1.9), ("5_hinge", 5, 1.2), ("6_foot_rail", 6, 2.4), ("6b_anvils", 6, 4.0), ("7_finished", 0, 5.4)]
CSS = "#top,#right,#nav,#hint,#read{display:none!important}" + ("#card{display:none!important}#labs div{font-size:25px!important;padding:5px 11px!important}" if BARE else "")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"]); c = await b.new_page(viewport=dict(width=1600, height=950), device_scale_factor=1.6); er = []
        c.on("pageerror", lambda e: er.append(str(e)[:300])); await c.goto(f"file:///home/claude/kit/dist/tool_{V}_assembly.html?still&keep&debug"); await c.wait_for_function("window.ready===true", timeout=90000); await c.add_style_tag(content=CSS)
        for n, i, t in L: await c.evaluate(f"api.shot({i},{t},14)"); await c.screenshot(path=f"{OUT}/{n}.png", timeout=200000)
        print("ok", er[:3]); await b.close()
asyncio.run(main())
