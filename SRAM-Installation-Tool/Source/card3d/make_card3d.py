#!/usr/bin/env python3
"""Build a STEP model of the SRAM card (INA226 variant) in the SRAM-install-tool frame (mm).
Fallback path (kicad-cli 7.0 cannot read this KiCad-10 board file): build123d from the .kicad_pcb.
  x_tool = x_kicad - 98.3417 ; y_tool = 114.2838 - y_kicad ; card underside z=5.0, top face z=6.6
Run:  python3 -I make_card3d.py   (reads inputs in place, writes next to this script)"""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sx import parse
from build123d import *

PCB = '/mnt/user-data/uploads/Belle_II/KLM/PCB/Sinesi-Service-Task/Finalized-Boards/KLM_aux_SRAM_INA226/SRAM_exp.kicad_pcb'
CADLIB = '/mnt/user-data/uploads/Belle_II/KLM/PCB/Sinesi-Service-Task/Finalized-Boards/kicad_lib/cad_lib/'
STD = os.path.join(HERE, 'models')      # kicad-packages3D files (fetched from github KiCad/kicad-packages3D)
X0, Y0, ZB, ZT = 98.3417, 114.2838, 5.0, 6.6
# J3, TP1/2/3/11 are bare plated holes for probing (owner confirmed): not fitted, holes stay drilled
NOT_FITTED = {'J3', 'TP1', 'TP2', 'TP3', 'TP11', 'TP9', 'TP10'}
# Models not attached in the .kicad_pcb but supplied in kicad_lib/cad_lib (assumed placement, see report)
# ref -> (file, offset xyz in footprint frame, model-axes remap)
OVERRIDE = {
  'U2': (CADLIB + 'LT1963AES8-3.3PBF.step', (0, 0, 0), 'yup_to_zup'),      # model is Y-up: (x,y,z)->(x,-z,y)
  'J2': (CADLIB + 'molex_conn_ra_4pos_022053041.stp', (0, 0, 0), 'j2_special'),  # special placement, see place_j2
}
SRC = {'J2': 'https://www.datasheets.com/molex/22-05-3041 (housing 6.35 h, 12.83 overall depth, 10.16 wide) ; https://www.molex.com/en-us/products/part-detail/22053041 (PC tail 3.58 mm, PCB 1.60 mm)',
       'U2': 'https://akizukidenshi.com/goodsaffix/lt1963a.pdf (LT1963A S8 package: height 0.053-0.069 in = 1.346-1.752 mm)'}
TRIM = 1.0     # leads protrude 1.0 mm beyond far side of board after trimming

def resolve(path):
    if path.startswith('${'):
        return os.path.join(STD, path.split('}/', 1)[1])
    if path.startswith('/home/cketter/kicad/cad_lib/'):
        return CADLIB + os.path.basename(path)
    return path

def find(n, key): return [c for c in n if isinstance(c, list) and c and c[0] == key]
def f(n, key): 
    r = find(n, key); return r[0] if r else None
def fl(x): return float(x)

brd = parse(open(PCB).read())
fps = [n for n in brd if isinstance(n, list) and n[0] == 'footprint']

# ---------- board outline (Edge.Cuts lines/arcs) -> face
def T(x, y): return (fl(x) - X0, Y0 - fl(y))
edges = []
for n in brd:
    if not isinstance(n, list): continue
    if f(n, 'layer') and f(n, 'layer')[1] == 'Edge.Cuts':
        if n[0] == 'gr_line':
            edges.append(Edge.make_line(T(*f(n,'start')[1:3]) , T(*f(n,'end')[1:3])))
        elif n[0] == 'gr_arc':
            edges.append(Edge.make_three_point_arc(T(*f(n,'start')[1:3]), T(*f(n,'mid')[1:3]), T(*f(n,'end')[1:3])))
        else:
            print('unhandled Edge.Cuts item', n[0])
wires = Wire.combine(edges)
assert len(wires) == 1, len(wires)
outline_face = Face(wires[0])
board = Solid.extrude(outline_face, (0, 0, 1.6)).moved(Location((0, 0, ZB)))
outline_pts = [(round(v.X, 3), round(v.Y, 3)) for v in wires[0].vertices()]

# ---------- drilled holes: pads + vias
def cyl(x, y, d, d2=None, ang=0):
    if d2 is None:
        return Pos(x, y, ZB - 1) * Cylinder(d / 2, 3.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
    sl = SlotOverall(max(d, d2), min(d, d2), rotation=(0 if d >= d2 else 90) + ang)
    return Pos(x, y, ZB - 1) * extrude(sl, 3.6)
cutters = []
nholes = 0
for fp in fps:
    at = f(fp, 'at'); fx, fy = fl(at[1]), fl(at[2]); th = fl(at[3]) if len(at) > 3 else 0
    for p in find(fp, 'pad'):
        d = f(p, 'drill')
        if not d: continue
        pa = f(p, 'at'); lx, ly = fl(pa[1]), fl(pa[2])
        c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
        ux, uy = lx * c - (-ly) * s, lx * s + (-ly) * c      # y-up local rotated CCW by th
        tx, ty = fx - X0 + ux, Y0 - fy + uy
        if d[1] == 'oval': cutters.append(cyl(tx, ty, fl(d[2]), fl(d[3]), th)); 
        else: cutters.append(cyl(tx, ty, fl(d[1])))
        nholes += 1
for v in find(brd, 'via'):
    a = f(v, 'at'); dr = f(v, 'drill')
    cutters.append(cyl(fl(a[1]) - X0, Y0 - fl(a[2]), fl(dr[1]))); nholes += 1
for c in cutters: board = board - c
board.label = 'PCB'; board.color = Color(0.08, 0.38, 0.18)

# ---------- components
def model_xf(shape, off, remap, bottom, th, fx, fy):
    s = shape
    if remap == 'yup_to_zup': s = s.rotate(Axis.X, 90)
    s = s.moved(Location(off))
    if bottom: s = s.rotate(Axis.X, 180)                    # (x,y,z)->(x,-y,-z)
    s = s.rotate(Axis.Z, th)
    return s.moved(Location((fx - X0, Y0 - fy, ZB if bottom else ZT)))

def place_j2(shape, fp):
    # model frame: pins along x (pitch 2.54), tail axis at y=-4.32 going +z, housing mounting face at z=+3.175
    # (housing z -3.175..3.175, front toward +y). Tool: housing against card underside (top face at z=ZB),
    # housing toward -x (fab outline), tails up through card.
    tx = []
    for p in find(fp, 'pad'):
        at = f(fp, 'at'); fx, fy = fl(at[1]), fl(at[2]); th = fl(at[3])
        pa = f(p, 'at'); lx, ly = fl(pa[1]), fl(pa[2])
        c, sn = math.cos(math.radians(th)), math.sin(math.radians(th))
        tx.append((fx - X0 + lx * c + ly * sn, Y0 - fy + lx * sn - ly * c))
    cx = sum(t[0] for t in tx) / len(tx); cy = sum(t[1] for t in tx) / len(tx)
    s = shape.moved(Location((0, 4.32, ZB - 3.175)))     # tail axis to origin, housing top face to z=ZB
    s = s.rotate(Axis.Z, 90)                              # housing (+y) -> -x
    s = s.moved(Location((cx, cy, 0)))
    zmax = ZT + TRIM                                      # trim tails: 1.0 mm above card top
    keep = Pos(0, 0, -10) * Box(200, 200, zmax + 10, align=(Align.CENTER, Align.CENTER, Align.MIN))
    s = Compound(children=list(s.intersect(keep).solids()))
    return s, tx

parts, missing, children, notes = [], [], [], []
for fp in fps:
    ref = [p[2] for p in find(fp, 'property') if p[1] == 'Reference'][0]
    if ref in NOT_FITTED: notes.append(f'{ref}: not fitted (excluded)'); continue
    at = f(fp, 'at'); fx, fy = fl(at[1]), fl(at[2]); th = fl(at[3]) if len(at) > 3 else 0
    bottom = f(fp, 'layer')[1] == 'B.Cu'
    mods = find(fp, 'model'); src = 'pcb'
    if ref in OVERRIDE:
        fn, off, remap = OVERRIDE[ref]; mods = [None]; src = 'override(cad_lib, not in pcb)'
    elif not mods:
        if ref.startswith(('REF', 'G**', 'H')) or ref == 'H2': continue
        missing.append(ref); continue
    for m in mods:
        if m is not None:
            fn = resolve(m[1]); o = f(m, 'offset')[1][1:4]; off = tuple(fl(v) for v in o)
            sc = [fl(v) for v in f(m, 'scale')[1][1:4]]; ro = [fl(v) for v in f(m, 'rotate')[1][1:4]]
            assert sc == [1, 1, 1] and ro == [0, 0, 0], (ref, sc, ro)
            remap = None
        if not os.path.exists(fn): missing.append(ref + ' (file ' + fn + ')'); continue
        shp = import_step(fn)
        if remap == 'j2_special':
            shp, jpads = place_j2(shp, fp); notes.append('J2 pad centres (tool): %s' % [(round(a,3),round(b,3)) for a,b in jpads])
        else:
            shp = model_xf(shp, off, remap, bottom, th, fx, fy)
        shp.label = ref
        bb = shp.bounding_box()
        children.append(shp)
        parts.append(dict(ref=ref, side='B' if bottom else 'F', model=os.path.basename(fn), source=src, kicad_xy=[fx, fy], rot=th,
            bbox_min=[round(bb.min.X,3), round(bb.min.Y,3), round(bb.min.Z,3)], bbox_max=[round(bb.max.X,3), round(bb.max.Y,3), round(bb.max.Z,3)],
            z_range=[round(bb.min.Z,3), round(bb.max.Z,3)], top_above_card_top=round(bb.max.Z - ZT, 3), source_url=SRC.get(ref)))
bb = board.bounding_box()
parts.insert(0, dict(ref='PCB', side='-', model='Edge.Cuts extrusion 1.6 mm, %d drilled holes' % nholes, source='pcb',
    bbox_min=[round(bb.min.X,3), round(bb.min.Y,3), round(bb.min.Z,3)], bbox_max=[round(bb.max.X,3), round(bb.max.Y,3), round(bb.max.Z,3)]))
card = Compound(children=[board] + children, label='SRAM_card')
export_step(card, os.path.join(HERE, 'sram_card_tool_frame.step'))
json.dump(dict(frame='tool: x=x_kicad-98.3417, y=114.2838-y_kicad, z: underside 5.0, top 6.6', not_fitted=sorted(NOT_FITTED),
    missing_models=missing, notes=notes, outline=outline_pts, parts=parts), open(os.path.join(HERE, 'sram_card_tool_frame_parts.json'), 'w'), indent=1)
print('missing:', missing); print(len(parts), 'parts')
