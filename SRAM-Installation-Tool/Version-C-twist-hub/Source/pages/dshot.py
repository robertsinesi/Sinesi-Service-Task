import sys, asyncio, os, time
from playwright.async_api import async_playwright
async def main():
    V=sys.argv[1]
    async with async_playwright() as p:
        b=await p.chromium.launch(args=["--use-gl=angle","--use-angle=swiftshader","--enable-webgl","--ignore-gpu-blocklist","--enable-unsafe-swiftshader"]); c=await b.new_page(viewport=dict(width=1280,height=720)); er=[]
        c.on("pageerror",lambda e:er.append("PAGE "+str(e)[:700])); c.on("console",lambda m:er.append(m.text[:900]) if m.type=="error" else None)
        await c.goto(f"file:///home/claude/kit/dist/tool_{V}_presentation.html?still&keep&debug")
        try: await c.wait_for_function("window.ready===true",timeout=60000)
        except Exception: print("not ready",er[:3]); await b.close(); return
        for a in sys.argv[2:]:
            i,t=a.split(":"); i=int(i)
            await c.evaluate(f"deck.still({i-1},{t})")
            if float(t)<0: pass
            await c.wait_for_timeout(400); 
            if os.environ.get("ROOM")==str(i): await c.evaluate("api.E.A.loadCrate()"); await c.wait_for_timeout(500); await c.evaluate(f"deck.still({i-1},{t})"); await c.wait_for_timeout(1500); await c.evaluate(f"deck.still({i-1},{t})")
            await c.screenshot(path=f"out/d{V}{i}.jpg",type="jpeg",quality=88,timeout=120000)
        print("ok",er[:4]); await b.close()
asyncio.run(main())
