import sys, asyncio, os
from playwright.async_api import async_playwright
steps=[int(a) for a in sys.argv[1].split(',')]; w=int(sys.argv[2]) if len(sys.argv)>2 else 1600; h=int(sys.argv[3]) if len(sys.argv)>3 else 900
scale=float(sys.argv[4]) if len(sys.argv)>4 else 1
extra=sys.argv[5] if len(sys.argv)>5 else ''
prefix=sys.argv[6] if len(sys.argv)>6 else 'shot'
page=sys.argv[7] if len(sys.argv)>7 else 'index.html'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg=await b.new_page(viewport={'width':w,'height':h},device_scale_factor=scale)
        pg.on('pageerror',lambda e:print('PAGEERR',e)); pg.on('console',lambda m:print('CONSOLE',m.text) if m.type=='error' else None)
        for s in steps:
            await pg.goto('file://'+os.path.abspath(page)+f'?shot={s}&w={w}&h={h}'+extra)
            await pg.wait_for_function('document.title.startsWith("ready")',timeout=120000)
            await pg.wait_for_timeout(400)
            await pg.screenshot(path=f'{prefix}_{s:02d}.png',clip={'x':0,'y':0,'width':w,'height':h}); print('ok',s)
        await b.close()
asyncio.run(main())
