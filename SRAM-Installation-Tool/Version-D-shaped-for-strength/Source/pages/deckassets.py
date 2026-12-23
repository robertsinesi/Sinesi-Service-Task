import json, base64, subprocess, io
from PIL import Image
CH = "U+0020-007E,U+00A0-00FF,U+2013,U+2014,U+2018-201D,U+2026,U+2192,U+2212,U+2265,U+2264,U+0101,U+02BB,U+215B-215E"
def font(p): subprocess.run(["pyftsubset", p, "--output-file=/tmp/f.woff2", "--flavor=woff2", "--unicodes=" + CH, "--layout-features=*"], check=True); return base64.b64encode(open("/tmp/f.woff2", "rb").read()).decode()
FD = "/usr/share/texmf/fonts/opentype/public/lm/"; css = open("/home/claude/web/deck/style.css").read().replace("@@FREG@@", font(FD + "lmsans10-regular.otf")).replace("@@FBOLD@@", font(FD + "lmsans10-bold.otf"))
css = css.replace("background:linear-gradient(#f8fafb,#dfe5ea)", "background:#eef1f3") + "\n.gl{border-radius:8px}.ctl #vsk{min-width:0;background:#fff;color:var(--g);box-shadow:inset 0 0 0 2px var(--g)}.ctl #vsk[aria-pressed=true]{background:#0d2340;color:#dcecff;box-shadow:inset 0 0 0 2px #8fc4ff}.dm{font-size:23px;fill:#1f2d3d;paint-order:stroke;stroke:#fff;stroke-width:6px;stroke-linejoin:round}#load{position:fixed;inset:0;display:grid;place-items:center;background:#15191d;color:#dfe5ea;font:500 20px Inter,system-ui,sans-serif;z-index:9;text-align:center;padding:30px}\n"
open("assets/deck.css", "w").write(css)
def im(path, w=None, mime="png"):
    q = Image.open(path).convert("RGBA")
    if w: q = q.resize((w, int(w * q.size[1] / q.size[0])), Image.LANCZOS)
    b = io.BytesIO(); q.save(b, "PNG", optimize=True); return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
G = "/home/claude/deck/Graphs/"
for v, d in (("C", "/home/claude/docs_taper_backup/fig/"), ("D", "/home/claude/docs/fig/")): json.dump(dict(wordmark=im(G + "UH_Manoa_Logo_hd.png", 660), seal=im(G + "uh_logo.png", 160), clear_front=im(d + "clear_front.png")), open(f"assets/img{v}.json", "w"))
