"""assembly pictures: with labels (stills/tool_C_assembly_*.png) and bare (stills/bare_*.png), and the sheet of all steps"""
import asyncio, sys
from playwright.async_api import async_playwright
from PIL import Image
S = [("0_all_parts", 0, 0.0), ("1_body", 1, 2.3), ("2a_lever", 2, 2.3), ("2b_springs", 2, 7.4), ("3_front_bar", 3, 2.4), ("3b_front_bar_screws", 3, 4.0), ("4_thread", 4, 2.6), ("5_hinge", 5, 1.3), ("6_foot_rail", 6, 2.4), ("6b_anvils", 6, 3.6), ("7_finished", 0, 5.4)]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        for pre, q in (("tool_C_assembly_", "?shot&still"), ("bare_", "?shot&still&bare")):
            c = await b.new_page(viewport=dict(width=1600, height=950)); await c.goto("file:///home/claude/web/tool_C_assembly.html" + q); await c.wait_for_timeout(1500)
            for n, s, t in S: await c.evaluate(f"window.shot({s},{t})"); await c.wait_for_timeout(200); await c.screenshot(path=f"stills/{pre}{n}.png")
            await c.close()
        await b.close()
asyncio.run(main())
I = [Image.open(f"stills/tool_C_assembly_{n}.png").convert("RGB").resize((960, 570), Image.LANCZOS) for n, _, _ in S]; T = Image.new("RGB", (2880, 2280), "white")
for k, i in enumerate(I): T.paste(i, ((k % 3) * 960, (k // 3) * 570))
T.save("stills/tool_C_assembly_steps_sheet.png")
