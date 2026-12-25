"""all slides of a deck as pictures at 2560 x 1440 and as one PDF: pdfdeck.py C out.pdf"""
import sys, asyncio, time, io
from playwright.async_api import async_playwright
V, OUT = sys.argv[1:3]; ONLY = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
T = {1: .5, 2: 5, 3: 3.4, 4: 5, 6: 15, 7: 9.5, 8: 5, 9: 1, 10: 12, 11: 12, 12: 13.2, 14: 2, 15: 5, 17: 36, 19: 5}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
        c = await b.new_page(viewport=dict(width=1280, height=720), device_scale_factor=2); er = []
        c.on("pageerror", lambda e: er.append(str(e)[:300]))
        await c.goto(f"file:///home/claude/kit/dist/tool_{V}_presentation.html?still&keep"); await c.wait_for_function("window.ready===true", timeout=120000)
        n = await c.evaluate("document.querySelectorAll('section').length"); print("slides", n, flush=True)
        await c.add_style_tag(content="#nav,.ctl{display:none!important}")
        for i in ONLY or range(1, n + 1):
            t0 = time.time(); t = T.get(i, 5)
            await c.evaluate(f"deck.still({i-1},{t})"); await c.wait_for_timeout(500)
            if i == 10: await c.evaluate("api.E.A.loadCrate()"); await c.wait_for_timeout(1500); await c.evaluate(f"deck.still({i-1},{t})"); await c.wait_for_timeout(1500); await c.evaluate(f"deck.still({i-1},{t})")
            await c.screenshot(path=f"out/p{V}{i:02d}.jpg", type="jpeg", quality=92, timeout=300000); print(i, round(time.time() - t0, 1), flush=True)
        print("errors", er); await b.close()
asyncio.run(main())
import glob
from PIL import Image
if not ONLY:
    f = sorted(glob.glob(f"out/p{V}[0-9][0-9].jpg"))
    try:
        import img2pdf
        lay = img2pdf.get_layout_fun((img2pdf.in_to_pt(13.333), img2pdf.in_to_pt(7.5))); open(OUT, "wb").write(img2pdf.convert(f, layout_fun=lay, title="SRAM installation tool, version C", author="Robbie Sinesi"))
    except ImportError: im = [Image.open(x) for x in f]; im[0].save(OUT, save_all=True, append_images=im[1:], resolution=192)
