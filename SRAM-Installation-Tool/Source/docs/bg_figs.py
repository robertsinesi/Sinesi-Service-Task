"""Line-art figures of the build guide, from the 3D model: hidden-line views of each assembly step (parts already fitted in
grey, the step's new parts in black at the start of their path, with balloons carrying the parts-list item numbers), and an
exploded view of the whole tool.

python3 docs/bg_figs.py [limiter]   -> docs/bg/fig_<version>_*.pdf and docs/bg/items.json (item numbers, shared by both versions)"""
import os, sys, json, csv, math
LIM = len(sys.argv) > 1 and sys.argv[1] == "limiter"
os.environ["SRAM_VARIANT"] = "limiter" if LIM else "plain"
os.environ["SRAM_THREADS"] = "0"
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "asm")); os.chdir(ROOT)
_a = sys.argv; sys.argv = ["x", "/tmp/bg_model_" + ("B" if LIM else "A")]; os.makedirs(sys.argv[1], exist_ok=True)
import sram_tool as ST
sys.argv = _a
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from build123d import Pos
import lineart as LA
import asm_paths

V = "B" if LIM else "A"
OUT = os.path.join(HERE, "bg"); os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": "Liberation Sans", "pdf.fonttype": 42})
GREY, INK = "#b4bcc4", "#14181d"

# ------------------------------------------------------------------------------------------------ item numbers (one list for A and B)
# The item numbers are FIXED (proto/make_proto.py and the printed guide use them): 1-40 as issued on 14 Dec, new parts get new numbers
# after the highest one. A part renamed in the parts lists keeps its number (ALIAS); a part in the lists that is not here is appended with a warning.
FIXED = ["Frame + fixed grip (with finger loop)", "Lever + moving grip (with thumb loop)", "Return spring cap", "Carriage block", "Latch slide", "Latch guide",
         "Push pads (3 pads + web, one piece)", "Anvil pad, large (behind the connector)", "Anvil pad, small", "Latch pull knob", "Lever",
         "Moving grip with thumb loop", "Back jaw", "Front jaw", "Foot rail", "Far hook", "Linear rail MGN9, 46 mm", "Rail carriage MGN9H",
         "Latch spring", "Return spring (opens the clamp)", "Lever pivot pin, dowel 5 x 24", "Return spring cross pin, dowel 4 x 20", "Slider pin, dowel 4 x 20",
         "Latch rod, 2 mm 304 stainless", "Limiter spring", "Grip guide pin, dowel 4 x 24", "Lever pivot pin, dowel 5 x 32",
         "Heat-set insert M3 x 5.7 (rail)", "Heat-set insert M4 x 8.1 (grip stop)", "Heat-set insert M4 x 8.1 (jaw)", "Cap screw M3 x 8",
         "Button-head screw M3 x 8", "Cap screw M3 x 18", "Countersunk screw M4 x 12", "Countersunk screw M4 x 18", "Countersunk screw M4 x 30",
         "Set screw M4 x 16 (grip stop)", "Hex nut M4", "Consumable: epoxy adhesive", "Consumable: thread locker",
         # 14 Dec (night): new parts
         "Heat-set insert M3 x 5.7 (limiter set screw)", "Set screw M3 x 10 (limiter preload)", "Spring seat (limiter)",
         "Washer M3 (grip-stop landing)",
         # 15 Dec: the foot rail's tab spacers (the M3 x 12 hold-down screws became the M3 x 8 tab screws: same item 32)
         "Washer M3 (foot rail tab spacer)",
         # 15 Dec night, vertical handles: renamed in place above (1, 2, 12, 17, 20, 23 was the link pin, 33 was M3 x 30, 42 was M3 x 16); 3 and 22 retired; new:
         "Slider", "Drive pin, dowel 5 x 18", "Ball bearing MR105ZZ (5 x 10 x 4)", "Washer M5, DIN 433 (5.3 x 9 x 1)",
         "Foot rail shoe"]           # 50: since 15 Dec evening          # 43, 44: were M4 washers until the night of 14 Dec (their holes let the set screws through)
ALIAS = {"Button-head screw M3 x 10": "Button-head screw M3 x 8", "Button-head screw M3 x 12": "Button-head screw M3 x 8", "Countersunk screw M4 x 10": "Countersunk screw M4 x 12",
         "Countersunk screw M4 x 16": "Countersunk screw M4 x 18", "Countersunk screw M4 x 25": "Countersunk screw M4 x 30"}
# parts the model has but the parts lists do not (yet): filled in here so the guide is complete
MISSING = {}
FIX = {   # one wording for both versions (the two parts lists word this row per version)
    "Consumable: thread locker": dict(how="One drop on the grip stop set screw (A) or the limiter preload set screw (B) after setting"),
}


def items():
    rows = {}
    for v in "AB":
        for r in csv.DictReader(open(os.path.join(ROOT, "bom", f"tool_{v}_parts_list.csv"))):
            k = ALIAS.get(r["part"], r["part"])
            if k not in rows:
                rows[k] = dict(part=k, kind=r["kind"], material=r["material"], size=r["size"], std=r["standard_or_catalogue"], supplier=r["supplier_example"],
                               how=r["made_how"], qA="", qB="", url=r["url"])
            rows[k]["q" + v] = r["qty_per_tool"]
    for k, d in MISSING.items():
        if k not in rows:
            rows[k] = dict(part=k, **d)
    for k, d in FIX.items():
        if k in rows:
            rows[k].update(d)
    order = [k for k in FIXED if k in rows]
    for k in rows:
        if k not in FIXED:
            print("WARNING: new part in the parts lists, appended with a new item number:", k)
            order.append(k)
    for k in FIXED:
        if k not in rows:
            print("WARNING: item no longer in the parts lists:", FIXED.index(k) + 1, k)
    num_of = {k: i for i, k in enumerate(FIXED, 1)}
    nxt = len(FIXED) + 1
    for k in order:
        if k in num_of:
            rows[k]["n"] = num_of[k]
        else:
            rows[k]["n"] = nxt; nxt += 1
    return sorted((rows[k] for k in order), key=lambda r: r["n"])

ITEMS = items()
NUM = {r["part"]: r["n"] for r in ITEMS}
def num(prefix):
    return [r["n"] for r in ITEMS if r["part"].startswith(prefix)]

# model part name prefix -> parts-list part prefix(es)
MAP = [
    ("Anvil pad", ["Anvil pad, large", "Anvil pad, small"]), ("Frame +", ["Frame + fixed grip"]), ("Back jaw", ["Back jaw"]), ("Foot rail shoe", ["Foot rail shoe"]), ("Foot rail", ["Foot rail"]),
    ("Linear rail", ["Linear rail"]), ("M4 flat-head", ["Countersunk screw M4 x 18", "Countersunk screw M4 x 30"]), ("M4 nut", ["Hex nut M4"]),
    ("M3 threaded inserts, rail", ["Heat-set insert M3 x 5.7 (rail)"]), ("M3 button-head", ["Button-head screw M3"]), ("M3 x 8", ["Cap screw M3 x 8"]),
    ("M3 threaded insert, limiter", ["Heat-set insert M3 x 5.7 (limiter"]), ("Limiter preload", ["Set screw M3 x 10"]),
    ("Spring seat", ["Spring seat (limiter)"]), ("Stop washer", ["Washer M3 (grip-stop"]), ("M3 washers, foot rail", ["Washer M3 (foot rail tab"]),
    ("Rail carriage", ["Rail carriage"]), ("M3 x 18", ["Cap screw M3 x 18"]), ("M4 threaded inserts, jaw", ["Heat-set insert M4 x 8.1 (jaw)"]),
    ("Jaw screws", ["Countersunk screw M4 x 12"]), ("Front jaw", ["Front jaw"]), ("Carriage block", ["Carriage block"]), ("Slider pin", ["Slider pin, dowel 4 x 20"]), ("Slider (", ["Slider"]),
    ("Drive pin bearing", ["Ball bearing MR105ZZ"]), ("Drive pin washer", ["Washer M5"]), ("Drive pin (", ["Drive pin, dowel"]), ("Push pads", ["Push pads"]),
    ("Far hook", ["Far hook"]), ("Latch slide", ["Latch slide"]), ("Latch rod", ["Latch rod"]), ("Latch pull knob", ["Latch pull knob"]),
    ("Latch spring", ["Latch spring"]), ("Latch guide", ["Latch guide"]), ("Lever (", ["Lever"]), ("Lever +", ["Lever + moving grip"]),
    ("Moving grip", ["Moving grip"]), ("Lever pivot", ["Lever pivot pin, dowel 5 x 32" if LIM else "Lever pivot pin, dowel 5 x 24"]),
    ("Grip guide", ["Grip guide pin"]), ("Limiter spring", ["Limiter spring"]), ("Return spring,", ["Return spring (opens the clamp)"]),
    ("M4 threaded insert, stop", ["Heat-set insert M4 x 8.1 (grip stop)"]),
    ("Travel stop", ["Set screw M4 x 16"]), ("Deep stop", []),
]
def label(name):
    for pre, lst in MAP:
        if name.startswith(pre):
            ns = []
            for l in lst:
                if l in NUM:
                    ns += [NUM[l]]
                else:
                    ns += num(l)
            return "/".join(str(n) for n in sorted(set(ns))) if ns else None
    raise KeyError(name)

# ------------------------------------------------------------------------------------------------ parts and their paths
SP = asm_paths.spec(LIM); ASM = SP["P"]
D2 = [p for p in ST.PARTS if p["group"] == "d2"]
def key(p):
    return next(k for k in sorted(ASM, key=len, reverse=True) if p["name"].startswith(k))
INFO = {p["name"]: ASM[key(p)] for p in D2}
EXP = {}
import importlib.util
_src = open(os.path.join(ROOT, "asm", "asm_build.py")).read()
_e = _src[_src.index("EXP = {"):_src.index("}", _src.index("EXP = {")) + 1]
exec(_e, globals())                                       # EXP: exploded-overview offsets of the assembly page
if LIM:   # line art only: the limiter stack beside the grip's end instead of far below it (keeps the landscape drawing large)
    EXP.update({"Limiter spring": (-150, 0, -95), "Spring seat": (-150, 0, -112), "Limiter preload": (-150, 0, -138), "M3 threaded insert, limiter": (-150, 0, -158)})

def clamp(v, cap):
    v = np.array(v, float); n = np.linalg.norm(v)
    return v if n <= cap or n == 0 else v * cap / n

def moved(p, off):
    return Pos(*[float(c) for c in off]) * p["chk"] if np.linalg.norm(off) > 0 else p["chk"]

VIEWS = dict(Lp=dict(origin=(-330, 520, 330), look_at=(0, 0, 0), up=(0, 0, 1)), L=dict(origin=(-330, -520, 330), look_at=(0, 0, 0), up=(0, 0, 1)), R=dict(origin=(330, -520, 330), look_at=(0, 0, 0), up=(0, 0, 1)),
             RB=dict(origin=(330, -520, -220), look_at=(0, 0, 0), up=(0, 0, 1)), LB=dict(origin=(-330, -520, -200), look_at=(0, 0, 0), up=(0, 0, 1)))


def draw_scene(name, context, new, view, cap=46.0, paths=True, w_in=6.3, h_max=4.2, r_ball=3.2, extra_pad=4, quiet=()):
    """context: parts in their final place (grey); new: [(part, offset)] drawn black at the offset, ballooned with item numbers."""
    vw = LA.View(**VIEWS[view])
    shapes = [p["chk"] for p in context] + [moved(p, o) for p, o in new]
    if not shapes:
        return None
    vis, _ = LA.hlr(shapes, vw)
    items_ = [("c%d" % i, p["chk"]) for i, p in enumerate(context)] + [(p["name"] + "|%d" % i, moved(p, o)) for i, (p, o) in enumerate(new)]
    own = LA.owners(items_, vw, vis)
    newkeys = {k for k, _ in items_ if not k.startswith("c")}
    fig, ax = plt.subplots(figsize=(w_in, 3))
    LA.draw(ax, [pl for pl, o in zip(vis, own) if o not in newkeys], GREY, 0.45)
    LA.draw(ax, [pl for pl, o in zip(vis, own) if o in newkeys], INK, 0.8)
    if paths:
        for p, o in new:
            if np.linalg.norm(o) < 1:
                continue
            bb = p["chk"].bounding_box(); c = np.array([(bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2, (bb.min.Z + bb.max.Z) / 2])
            a, b = vw.p2(c + np.array(o)), vw.p2(c)
            ax.plot([a[0], b[0]], [a[1], b[1]], color="#5b6672", lw=0.45, ls=(0, (6, 2, 1, 2)), zorder=1)
    x0, x1, y0, y1 = LA.extent(vis, 2)
    # balloons: one per item label; anchor on the part's visible outline
    anchors = {}
    for k, sh in items_:
        if k not in newkeys:
            continue
        lab = label(k.split("|")[0])
        if k.split("|")[0] in quiet:
            continue
        if not lab or lab in anchors:
            continue
        a = LA.anchor_of(k, vis, own)
        if a is not None:
            anchors[lab] = tuple(a)
    span = max(x1 - x0, y1 - y0)
    r = r_ball * span / 160.0
    pos = LA.place_balloons(anchors, (x0, x1, y0, y1), r, gap=r * 0.35)
    for lab, c in pos.items():
        LA.balloon(ax, c, anchors[lab], lab, r, fs=6.3 if len(lab) < 3 else 5.2)
    allx = [x0, x1] + [c[0] - r for c in pos.values()] + [c[0] + r for c in pos.values()]
    ally = [y0, y1] + [c[1] - r for c in pos.values()] + [c[1] + r for c in pos.values()]
    X0, X1, Y0, Y1 = min(allx) - extra_pad, max(allx) + extra_pad, min(ally) - extra_pad, max(ally) + extra_pad
    ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.set_aspect("equal"); ax.axis("off")
    h = min(h_max, w_in * (Y1 - Y0) / (X1 - X0))
    fig.set_size_inches(w_in if h < h_max else h_max * (X1 - X0) / (Y1 - Y0), h)
    path = os.path.join(OUT, f"fig_{V}_{name}.pdf")
    fig.savefig(path, bbox_inches="tight", pad_inches=0.01); plt.close(fig)
    return path


CAP_OF = {9: 90.0} if LIM else {}                        # B step 9 (bench): insert, set screw and spring come from well above the grip
def step_scene(k):
    st = SP["steps"]
    cap = CAP_OF.get(k, 46)
    solo = k in SP["solo"]
    new, ctx, quiet = [], [], set()
    for p in D2:
        a = INFO[p["name"]]
        if p["name"].startswith("Deep stop"):
            continue
        if a["st"] == k:
            o = clamp(a["K"][0][1:], cap) if "split" not in a else clamp(a["split"][0][0][1:], cap)
            new.append((p, o))
        elif a.get("bs") == k:
            new.append((p, np.array(a["B"][0][1:], float)))
            if not p["name"].startswith(("Front jaw", "Lever (")):
                quiet.add(p["name"])           # a sub-assembly from an earlier step: only its main part gets a balloon
        elif not solo:
            fitted = a["st"] < k and (a.get("bs", 0) == 0 or a["bs"] < k)
            if fitted:
                ctx.append(p)
    return ctx, new, quiet


VIEW_OF = {1: "R", 2: "R", 3: "R", 4: "RB", 5: "R", 6: "Lp", 7: "R", 8: "Lp", 9: "Lp", 10: "Lp" if LIM else "L", 11: "L"}   # vertical handles: from +y where parts go in from above
if __name__ == "__main__":
    out = []
    last = SP["last"]
    for k in range(1, last + 1):
        ctx, new, quiet = step_scene(k)
        if not new:
            continue
        vw = VIEW_OF.get(k, "L")
        # for the steps on the handles, leave out far context to keep the drawing readable
        if k >= 7 and not (k in SP["solo"]):
            ctx = [p for p in ctx if not p["name"].startswith(("Push pads", "Far hook", "Anvil", "Latch guide", "Latch slide", "Latch spring"))]
        out.append(draw_scene(f"step{k:02d}", ctx, new, vw, quiet=quiet))
        print(out[-1], flush=True)
    # exploded view of the whole tool (assembly page's own offsets)
    allp = [(p, np.array(EXP[next(k for k in sorted(EXP, key=len, reverse=True) if p["name"].startswith(k))], float)) for p in D2 if not p["name"].startswith("Deep stop")]
    print(draw_scene("exploded", [], allp, "L", paths=False, w_in=9.2, h_max=6.0, r_ball=2.8), flush=True)
    print(draw_scene("finished", [p for p in D2], [], "L", paths=False, h_max=3.6), flush=True)
    json.dump(ITEMS, open(os.path.join(OUT, "items.json"), "w"), indent=1)
