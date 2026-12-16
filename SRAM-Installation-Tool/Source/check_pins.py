"""Pins on arcs (13 Dec): for strokes 0..1 (and the limiter's give in version B) prints, from the model itself,
- the link pin's clearance in the lever's slot (the pin rises straight, the lever turns: its distance from the pivot changes),
- the return spring: lean, length, clearance to the cap's guide pin, to the lever's pocket and to the frame.
python3 check_pins.py   (SRAM_VARIANT=limiter for version B). Writes nothing."""
import os, sys, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x", "/tmp/xout_pins"]
with contextlib.redirect_stdout(io.StringIO()):
    import sram_tool as T
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
def d(a, b):
    x = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped); x.Perform(); return x.Value()
def get(pre): return next(p for p in T.PARTS if p["name"].startswith(pre))
fr, lv, cap, pin = get("Frame +"), get(T.LEVER_NAME), get("Return spring cap"), get("Link pin")
print(T.VARIANT, f"slot x {T.SLOT_X[0]:.3f}..{T.SLOT_X[1]:.3f} ({T.SLOT_X[1]-T.SLOT_X[0]:.3f} long + 2 x {T.SLOT_R}), z {T.SLOT_Z[0]:.3f}..{T.SLOT_Z[1]:.3f}")
worst = 9
for s in (0, .25, .5, .75, 1.0):
    lvs = T.moved(lv, s, key="chk"); pn = T.moved(pin, s, key="chk")
    sp = T.ret_spring(s, True); g = T.rs_geometry(s)
    lx, lz = T.link_in_lever(s)
    c = [d(pn, lvs), d(sp, cap["chk"]), d(sp, lvs), d(sp, fr["chk"])]
    worst = min(worst, c[0], c[3])          # spring to cap and to lever are 0 by design: its ends sit on them
    print(f"s={s:4.2f} link pin at x {lx:.3f} in lever: pin-lever {c[0]:.3f} | return spring L {g['L']:.2f} lean {g['tilt']:.2f} deg: to cap/guide pin {c[1]:.3f}, to lever {c[2]:.3f}, to frame {c[3]:.3f}")
print("smallest clearance (link pin in its slot, spring to frame; the spring's ends sit on the cap and the pocket floor, so those read 0)", round(worst, 3))
