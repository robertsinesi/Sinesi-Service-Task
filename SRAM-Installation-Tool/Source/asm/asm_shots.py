import sys, asyncio, os
from playwright.async_api import async_playwright
steps = sys.argv[1].split(','); w = int(sys.argv[2]); h = int(sys.argv[3]); extra = sys.argv[4] if len(sys.argv) > 4 else ''; prefix = sys.argv[5] if len(sys.argv) > 5 else 'asm'; page = sys.argv[6] if len(sys.argv) > 6 else 'assembly_A.html'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
        pg.on('pageerror', lambda e: print('PAGEERR', e)); pg.on('console', lambda m: print('CONSOLE', m.text) if m.type == 'error' else None)
        for s in steps:
            await pg.goto('file://' + os.path.abspath(page) + f'?shot={s}&w={w}&h={h}' + extra)
            if s == 'bom':
                await pg.wait_for_timeout(500); el = await pg.query_selector('#bom table'); bb = await el.bounding_box()
                await pg.screenshot(path=f'{prefix}_bom.png', clip={'x': 0, 'y': 0, 'width': min(w, bb['x'] + bb['width'] + 30), 'height': bb['y'] + bb['height'] + 26}, full_page=True)
            else:
                await pg.wait_for_function('document.title.startsWith("ready")', timeout=120000); await pg.wait_for_timeout(300)
                await pg.screenshot(path=f'{prefix}_{int(s):02d}.png', clip={'x': 0, 'y': 0, 'width': w, 'height': h})
            print('ok', s)
        await b.close()
asyncio.run(main())
