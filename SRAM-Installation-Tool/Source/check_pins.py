"""Pins and the return spring through the stroke (15 Dec night, vertical handles). For strokes 0..1 prints, from the model itself:
- the slider pin in the lever's short slot (the pin moves straight along x, the lever turns),
- the drive pin's bearing in the slider's slanted slot (it must roll on one wall and clear the other) and the drive pin in the roof's opening,
- the return spring: its length and lean, its clearance to the two guide pins (frame and lever) and to the frame and the lever away from its seats.
python3 check_pins.py   (SRAM_VARIANT=limiter for version B). Writes nothing."""
import os, sys, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["x", "/tmp/xout_pins"]
os.environ.setdefault("SRAM_THREADS", "0")
with contextlib.redirect_stdout(io.StringIO()):
    import sram_tool as T
from build123d import Pos, Compound
from OCP.BRepExtrema import BRepExtrema_DistShapeShape


def d(a, b):
    x = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped); x.Perform(); return x.Value()


def get(pre): return next(p for p in T.PARTS if p["name"].startswith(pre))


fr, lv, sl, sp_, brg, dp = (get("Frame +"), get(T.LEVER_NAME), get("Slider (printed)"), get("Slider pin"),
                            get("Drive pin bearing"), get("Drive pin ("))
print(T.VARIANT, f"slot in the slider {T.G_W:.2f} wide for the {T.RB_OD:g} mm bearing; stroke {T.L:g} mm, slider travel {T.S_TRAV:g} mm")
worst = {}
def keep(k, v): worst[k] = min(worst.get(k, 9), v)
for s in (0, .25, .5, .75, 1.0):
    L_ = T.moved(lv, s); S_ = T.moved(sl, s); P_ = T.moved(sp_, s); B_ = T.moved(brg, s); D_ = T.moved(dp, s)
    rs = T.ret_spring(s, False); g = T.rs_geometry(s)
    # the spring's own pins: the frame's (lower) and the lever's (upper); its ends sit on the grip's top and under the arm (0 there by design),
    # so the clearance to the frame and the lever is taken without the 1 mm next to each seat
    rs_mid = rs.intersect(T.box(T.RS_X - 20, T.RS_X + 20, T.RS_YB + 1.0, g["T"][1] - 1.0, T.ZM - 20, T.ZM + 20))
    if not hasattr(rs_mid, "wrapped"):
        rs_mid = Compound(children=list(rs_mid))
    c = dict(pin_lever=d(P_, L_), brg_slot=d(B_, S_), dpin_frame=d(D_, fr["solid"]), brg_frame=d(B_, fr["solid"]),
             rs_frame=d(rs_mid, fr["solid"]), rs_lever=d(rs_mid, L_))
    for k, v in c.items():
        keep(k, v)
    print(f"s={s:4.2f} slider pin to lever {c['pin_lever']:.3f} | bearing to slider {c['brg_slot']:.3f} (nominal: 0.15 each side) | drive pin to frame {c['dpin_frame']:.3f}, "
          f"bearing to frame {c['brg_frame']:.3f} | return spring L {g['L']:.2f} lean {g['tilt']:.1f} deg, away from its seats: to frame {c['rs_frame']:.3f}, to lever {c['rs_lever']:.3f}")
print("smallest: " + ", ".join(f"{k} {v:.3f}" for k, v in worst.items()))
