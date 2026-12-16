"""Interference of the real SRAM card (card3d/sram_card_tool_frame.step) with the tool, in the same poses as sram_tool's checks.
The card's boxes in sram_tool are swapped for the KiCad 3D parts (same motion), then check() and check_deep() run as usual."""
import os, sys, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SRAM_THREADS", "0")
sys.argv = [sys.argv[0], "/tmp/out_card3d"]
with contextlib.redirect_stdout(io.StringIO()):
    import sram_tool as st
from build123d import import_step
c = import_step(os.path.join(os.path.dirname(__file__), "sram_card_tool_frame.step"))
kids = list(c.children) if c.children else [c]
st.PARTS[:] = [p for p in st.PARTS if p["group"] != "card"]
for k in kids:
    st.PARTS.append(dict(name="KiCad " + (k.label or "part"), solid=k, chk=k, color="#5b3b8c", group="card", kind="ref",
                         motion=st.LIFT, note="", opacity=1.0, build=None))
print(len(kids), "card parts from KiCad")
for f in ("check", "check_deep") + (("check_overtravel",) if hasattr(st, "check_overtravel") and st.LIM else ()):
    r = getattr(st, f)() if f != "check" else st.check("d2")
    hits = [x for x in r if any(str(n).startswith("KiCad") for n in x)]
    print(f, "card hits:", len(hits)); [print("  ", x) for x in hits]
