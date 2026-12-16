#!/usr/bin/env python3
"""3D-printing prototype kit for the SRAM installation tool: every part of versions A and B in PETG, to check sizes and fit
before any metal is bought or cut.

Run from the work folder (about 3-4 minutes for everything):
    SRAM_THREADS=0 python3 proto/make_proto.py          both versions, the gap gauge, the overview pictures and the guide
    SRAM_THREADS=0 python3 proto/make_proto.py A        one version only (A or B; or SRAM_VARIANT=limiter for B), then the guide again
    SRAM_THREADS=0 python3 proto/make_proto.py guide    only the guide (from the summaries already written)

Reads the model (sram_tool.py, imported with its output folder pointed at a temporary folder, so out/ is not touched), the item
numbers of the build guide (docs/bg/items.json) and the parts lists (bom/). Writes only under proto/:
    proto/A, proto/B   stl/<item>_<name>[_STANDIN].stl (oriented for printing, on z = 0), plate_<n>_*.3mf / .stl / .png,
                       plates_overview.png, summary.json, check.txt
    proto/gauge        gap gauge: 11 single-step blades (18.00 ... 20.50 mm), their plate (3mf, stl, png)
    proto/parts_A.csv, proto/parts_B.csv, proto/prototype_print_guide.tex / .pdf
Needs trimesh, manifold3d, shapely (pip install --break-system-packages trimesh manifold3d shapely), playwright with chromium
(pictures; three.js from figs/three.min.js) and pdflatex.
"""
import os, sys, json, csv, math, shutil, subprocess, tempfile, base64, asyncio, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BED = 220.0                 # square bed the plates are laid out for (fits Prusa MK4 250 x 210, Bambu 256 x 256, Ender-3 class 220 x 220)
MARGIN = 5.0                # parts stay this far inside the bed edge
GAP = 8.0                   # between parts on a plate
RHO = 1.27                  # PETG g/cm3
# filament and time estimate (no slicer here): see est() and the guide
T_WALL, T_TOPBOT, INFILL = 1.7, 0.8, 0.40      # 4 perimeters x ~0.42 mm; 4 top/bottom layers x 0.2 mm; 40 % infill
Q_MM3S = 4.0                # average extrusion rate of a stock 0.2 mm PETG profile on a MK3S / Ender-class printer (MK4 / Bambu: about 1.5-2x faster)
T_LAYER = 4.0               # s per layer change, per plate
T_PLATE = 8 * 60            # heat-up, probing, purge line
SUP_DENS = 0.15             # support volume fraction under an overhang

# ======================================================================================================== small helpers
def log(*a):
    print("[proto]", *a, flush=True)


def fix_mesh(m):
    """OCC tessellations sometimes leave doubled points at corners: merge, drop degenerate faces, make normals consistent."""
    import trimesh
    m = trimesh.Trimesh(m.vertices, m.faces, process=False)
    m.merge_vertices(digits_vertex=4)
    m.update_faces(m.nondegenerate_faces(height=1e-6))
    m.update_faces(m.unique_faces())
    m.remove_unreferenced_vertices()
    trimesh.repair.fix_normals(m)
    return m


def rot_down(d):
    """4x4 rotation that turns model direction d to -z (onto the bed)."""
    import trimesh
    d = np.array(d, float); d /= np.linalg.norm(d); t = np.array([0, 0, -1.0])
    if np.allclose(d, t):
        return np.eye(4)
    if np.allclose(d, -t):
        return trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0])
    ax = np.cross(d, t)
    return trimesh.transformations.rotation_matrix(math.acos(np.clip(d @ t, -1, 1)), ax)


AX = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}


def to_bed(m):
    """centre in x, y and put the lowest point on z = 0"""
    b = m.bounds
    m.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
    return m


def _below(P, T):
    """for each point P[i]: is there a triangle of T straight below it (x-y projection contains the point, lower z)?"""
    hit = np.zeros(len(P), bool)
    a, b, cc = T[:, 0, :2], T[:, 1, :2], T[:, 2, :2]
    v0, v1 = cc - a, b - a
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    den = d00 * d11 - d01 * d01
    ok = np.abs(den) > 1e-12
    for i0 in range(0, len(P), 64):
        Q = P[i0:i0 + 64]
        v2 = Q[:, None, :2] - a[None]
        d02, d12 = (v2 * v0[None]).sum(2), (v2 * v1[None]).sum(2)
        with np.errstate(divide="ignore", invalid="ignore"):
            u = (d11 * d02 - d01 * d12) / den
            w = (d00 * d12 - d01 * d02) / den
        inside = ok[None] & (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1 + 1e-9)
        with np.errstate(invalid="ignore"):
            zt = T[:, 0, 2][None] * (1 - u - w) + T[:, 2, 2][None] * u + T[:, 1, 2][None] * w
        hit[i0:i0 + 64] = (inside & (zt < Q[:, None, 2] - 1e-3)).any(1)
    return hit


def supports(m):
    """Overhangs that need support from the bed: faces pointing down more than 45 deg from vertical, above the first layer, with nothing of the
    part below them (a ray straight down hits nothing). Returns area mm2 and an estimate of the support volume mm3."""
    n = m.face_normals; c = m.triangles_center
    sel = np.where((n[:, 2] < -0.7071) & (c[:, 2] > 0.3))[0]
    if len(sel) == 0:
        return 0.0, 0.0
    up = m.face_normals[:, 2] > 1e-6                    # only faces whose top side a ray from above meets
    hit = _below(c[sel], m.triangles[up])
    free = sel[~hit]
    free = free[c[free, 2] > 1.0]                      # the first five layers: slicers print these slopes (bend radius of the foot rail) without support
    if len(free) == 0:
        return 0.0, 0.0
    # group into connected patches; a patch narrower than 10 mm in one direction is bridged (top of a blind hole, an arch over a hole): no support
    import trimesh
    fs = set(free.tolist())
    adj = [(i, j) for i, j in m.face_adjacency if i in fs and j in fs]
    comps = trimesh.graph.connected_components(adj, nodes=free, min_len=1) if adj else [[f] for f in free]
    tot_a, tot_v = 0.0, 0.0
    for comp in comps:
        comp = np.asarray(list(comp))
        pts = m.triangles[comp].reshape(-1, 3)
        span = np.ptp(pts[:, :2], axis=0)
        a = m.area_faces[comp]
        if a.sum() < 20.0 or min(span) <= 4.0:         # small, or a ledge sticking out 4 mm or less: prints without support (a little droop)
            continue
        if min(span) <= 10.0:                           # narrow: a bridge if there is part below on both sides of it (hole top), else a cantilever ledge
            k = int(np.argmin(span)); mid = pts.mean(0); zt = pts[:, 2].max()
            lo, hi = pts[:, k].min(), pts[:, k].max()
            probes = []
            for t_ in np.linspace(0.2, 0.8, 4):
                q = mid.copy(); q[1 - k] = pts[:, 1 - k].min() + t_ * span[1 - k]
                for edge in (lo - 1.0, hi + 1.0):
                    qq = q.copy(); qq[k] = edge; qq[2] = zt; probes.append(qq)
            if _below(np.array(probes), m.triangles).all():
                continue
        tot_a += float(a.sum()); tot_v += float((a * c[comp, 2]).sum() * SUP_DENS)
    return tot_a, tot_v


def est(m):
    """filament (extruded) volume mm3 of one part: shell (perimeters on side faces, top/bottom layers on flat faces), capped at the solid volume,
    plus 40 % of the rest, plus supports from the bed; time in s if printed alone."""
    V = float(m.volume)
    nz = np.abs(m.face_normals[:, 2]); A = m.area_faces
    shell = min(V, float(A[nz > 0.7].sum()) * T_TOPBOT / 2 + float(A[nz <= 0.7].sum()) * T_WALL)   # flat faces: half are top, half bottom of a skin pair
    ext = shell + INFILL * (V - shell)
    sa, sv = supports(m)
    H = float(m.bounds[1][2] - m.bounds[0][2])
    t = (ext + sv) / Q_MM3S + H / 0.2 * T_LAYER
    return dict(vol=V, ext=ext, sup_area=sa, sup_vol=sv, frac=ext / V, H=H, t=t)


# ======================================================================================================== pictures (three.js in headless chromium)
TPL = r"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>html,body{margin:0;padding:0;background:#fff;overflow:hidden}#wrap{position:relative}canvas{display:block}#ov{position:absolute;left:0;top:0}</style>
<script src="__THREE__"></script><script src="__DATA__"></script></head><body><div id="wrap"><canvas id="gl"></canvas><canvas id="ov"></canvas></div>
<script>
function b64f(s){const b=atob(s);const a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);return new Float32Array(a.buffer);}
const D=JOB, W=D.w, H=D.h, gl=document.getElementById('gl'), ov=document.getElementById('ov');
ov.width=W; ov.height=H; ov.style.width=W+'px'; ov.style.height=H+'px';
const R=new THREE.WebGLRenderer({canvas:gl,antialias:true,preserveDrawingBuffer:true}); R.setPixelRatio(1); R.setSize(W,H); R.setClearColor(0xffffff,1);
const S=new THREE.Scene();
S.add(new THREE.HemisphereLight(0xffffff,0x8a8a8a,0.62));
const dl=new THREE.DirectionalLight(0xffffff,0.55); dl.position.set(-0.45,-0.75,1.0); S.add(dl);
const dl2=new THREE.DirectionalLight(0xffffff,0.22); dl2.position.set(0.8,0.4,0.6); S.add(dl2);
const all=[];
for(const m of D.meshes){
  const g=new THREE.BufferGeometry(); const p=b64f(m.pos); g.setAttribute('position',new THREE.BufferAttribute(p,3)); g.computeVertexNormals();
  const c=new THREE.Color(m.color);
  S.add(new THREE.Mesh(g,new THREE.MeshLambertMaterial({color:c,flatShading:true,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1,side:THREE.DoubleSide})));
  S.add(new THREE.LineSegments(new THREE.EdgesGeometry(g,28),new THREE.LineBasicMaterial({color:c.clone().multiplyScalar(0.42)})));
  for(let i=0;i<p.length;i+=9) all.push(p[i],p[i+1],p[i+2]);
}
for(const b of (D.beds||[])){
  const [x0,y0,x1,y1]=b.r;
  const pl=new THREE.Mesh(new THREE.PlaneGeometry(x1-x0,y1-y0),new THREE.MeshBasicMaterial({color:0xf0f2f4})); pl.position.set((x0+x1)/2,(y0+y1)/2,-0.3); S.add(pl);
  const pts=[]; for(let x=x0+b.grid;x<x1-0.01;x+=b.grid){pts.push(new THREE.Vector3(x,y0,-0.2),new THREE.Vector3(x,y1,-0.2));}
  for(let y=y0+b.grid;y<y1-0.01;y+=b.grid){pts.push(new THREE.Vector3(x0,y,-0.2),new THREE.Vector3(x1,y,-0.2));}
  S.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts),new THREE.LineBasicMaterial({color:0xd8dce0})));
  const ol=[[x0,y0],[x1,y0],[x1,y1],[x0,y1],[x0,y0]].map(q=>new THREE.Vector3(q[0],q[1],-0.15));
  S.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(ol),new THREE.LineBasicMaterial({color:0x7d858e})));
  all.push(x0,y0,0,x1,y0,0,x1,y1,0,x0,y1,0);
}
for(const q of (D.fit||[])) all.push(q[0],q[1],q[2]);
const az=D.az*Math.PI/180, el=D.el*Math.PI/180;
const dir=new THREE.Vector3(Math.cos(el)*Math.cos(az),Math.cos(el)*Math.sin(az),Math.sin(el));
const cam=new THREE.OrthographicCamera(-1,1,1,-1,-5000,5000); cam.up.set(0,0,1); cam.position.copy(dir.clone().multiplyScalar(1500)); cam.lookAt(0,0,0); cam.updateMatrixWorld();
const inv=cam.matrixWorldInverse; let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9; const v=new THREE.Vector3();
for(let i=0;i<all.length;i+=3){v.set(all[i],all[i+1],all[i+2]).applyMatrix4(inv); x0=Math.min(x0,v.x);x1=Math.max(x1,v.x);y0=Math.min(y0,v.y);y1=Math.max(y1,v.y);}
const ml=D.ml, mr=D.mr, mt=D.mt, mb=D.mb;
const s=Math.max((x1-x0)/(W*(1-ml-mr)),(y1-y0)/(H*(1-mt-mb)));
const cx=(x0+x1)/2+(mr-ml)*W*s/2, cy=(y0+y1)/2-(mb-mt)*H*s/2;
cam.left=cx-W*s/2; cam.right=cx+W*s/2; cam.top=cy+H*s/2; cam.bottom=cy-H*s/2; cam.updateProjectionMatrix();
R.render(S,cam);
const c2=ov.getContext('2d');
function scr(p){const q=new THREE.Vector3(p[0],p[1],p[2]).project(cam); return [(q.x+1)/2*W,(1-q.y)/2*H];}
const r=D.ball_r, bl=[];
for(const L of (D.labels||[])){const a=scr(L.at); bl.push({a:a,p:[a[0]+L.off[0]*r,a[1]+L.off[1]*r],t:L.t});}
for(let it=0;it<400;it++){for(let i=0;i<bl.length;i++)for(let j=i+1;j<bl.length;j++){const dx=bl[j].p[0]-bl[i].p[0],dy=bl[j].p[1]-bl[i].p[1];const d=Math.hypot(dx,dy)||0.01;const need=2.3*r;
  if(d<need){const f=(need-d)/2;bl[i].p[0]-=dx/d*f;bl[i].p[1]-=dy/d*f;bl[j].p[0]+=dx/d*f;bl[j].p[1]+=dy/d*f;}}}
c2.lineCap='round';
for(const b of bl){c2.strokeStyle='#22272d';c2.lineWidth=Math.max(1.5,r*0.085);c2.beginPath();c2.moveTo(b.a[0],b.a[1]);c2.lineTo(b.p[0],b.p[1]);c2.stroke();
  c2.fillStyle='#22272d';c2.beginPath();c2.arc(b.a[0],b.a[1],r*0.15,0,7);c2.fill();}
for(const b of bl){c2.fillStyle='#ffffff';c2.strokeStyle='#22272d';c2.lineWidth=Math.max(2,r*0.1);c2.beginPath();c2.arc(b.p[0],b.p[1],r,0,7);c2.fill();c2.stroke();
  c2.fillStyle='#14181d';c2.font='bold '+Math.round(r*(b.t.length>3?0.5:b.t.length>2?0.7:0.95))+'px "DejaVu Sans", Arial, sans-serif';c2.textAlign='center';c2.textBaseline='middle';c2.fillText(b.t,b.p[0],b.p[1]+r*0.05);}
let bottom=0;
for(const T of (D.texts||[])){
  let p=T.at3?scr(T.at3):[T.at[0]*W,T.at[1]*H]; p=[p[0]+(T.dx||0)*W,p[1]+(T.dy||0)*H];
  if(T.below!==undefined){p=[T.at[0]*W, Math.max(bottom, D.bot_min*H) + T.below*H];} else if(T.at3){bottom=Math.max(bottom,p[1]+0.6*T.size*H);}
  c2.fillStyle=T.color||'#14181d'; c2.font=(T.bold?'bold ':'')+Math.round(T.size*H)+'px "DejaVu Sans", Arial, sans-serif'; c2.textAlign=T.align||'center'; c2.textBaseline='middle'; c2.fillText(T.t,p[0],p[1]);
}
document.title='ready';
</script></body></html>"""


def mesh_b64(m):
    return base64.b64encode(np.asarray(m.triangles, dtype="<f4").reshape(-1).tobytes()).decode()


def render(jobs):
    """jobs: [(job dict, png path)]; one headless chromium for all of them"""
    from playwright.async_api import async_playwright
    tmp = tempfile.mkdtemp(prefix="proto_render_")
    three = os.path.join(ROOT, "figs", "three.min.js")
    files = []
    for i, (job, out) in enumerate(jobs):
        job = dict(dict(ml=0.04, mr=0.04, mt=0.1, mb=0.04, az=-62, el=50, ball_r=28), **job)
        dj = os.path.join(tmp, f"job{i}.js")
        open(dj, "w").write("const JOB=" + json.dumps(job) + ";")
        fh = os.path.join(tmp, f"job{i}.html")
        open(fh, "w").write(TPL.replace("__THREE__", "file://" + three).replace("__DATA__", "file://" + dj))
        files.append((fh, job, out))

    async def run():
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-first-run'])
            for fh, job, out in files:
                pg = await b.new_page(viewport={'width': job['w'], 'height': job['h']})
                pg.on('pageerror', lambda e: print('PAGEERR', e))
                await pg.goto('file://' + fh)
                await pg.wait_for_function('document.title=="ready"', timeout=600000)
                await pg.screenshot(path=out, clip={'x': 0, 'y': 0, 'width': job['w'], 'height': job['h']})
                await pg.close()
                log("picture", os.path.relpath(out, ROOT))
            await b.close()
    asyncio.run(run())
    shutil.rmtree(tmp, ignore_errors=True)


# ======================================================================================================== plates
def pack(parts, bed=BED):
    """Shelf packing of the parts' footprints (bounding rectangles, long side along x; turned 90 deg if that fits better).
    parts: list of dicts with 'mesh' (on the bed, centred). Sets part['xy'] (centre on the bed) and part['spin'] (deg). Raises if it does not fit."""
    use = bed - 2 * MARGIN
    items = []
    for p in parts:
        e = p["mesh"].extents
        w, h = float(e[0]), float(e[1])
        spin = 0
        if h > w and h <= use:
            w, h, spin = h, w, 90
        if w > use:
            raise RuntimeError(f"{p['label']} is {w:.1f} mm long: does not fit a {bed:g} mm bed")
        items.append([p, w, h, spin])
    items.sort(key=lambda t: (-t[2], -t[1]))
    rows, cur, x, rh = [], [], 0.0, 0.0
    for it in items:
        if cur and x + it[1] > use + 1e-9:
            rows.append((cur, rh)); cur, x, rh = [], 0.0, 0.0
        cur.append((it, x)); x += it[1] + GAP; rh = max(rh, it[2])
    if cur:
        rows.append((cur, rh))
    tot_h = sum(r[1] for r in rows) + GAP * (len(rows) - 1)
    if tot_h > use + 1e-9:
        raise RuntimeError(f"plate overfull: {tot_h:.1f} mm of rows on a {use:g} mm bed")
    y = (bed + tot_h) / 2                               # first row (the tallest parts) at the back, so the pictures (seen from the front) show every part
    for row, rh in rows:
        rw = row[-1][1] + row[-1][0][1]
        x0 = (bed - rw) / 2
        for (p, w, h, spin), x in row:
            p["xy"] = (x0 + x + w / 2, y - rh / 2)
            p["spin"] = spin
        y -= rh + GAP
    return parts


def placed(p):
    import trimesh
    m = p["mesh"].copy()
    if p["spin"]:
        m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(p["spin"]), [0, 0, 1]))
        to_bed(m)
    m.apply_translation([p["xy"][0], p["xy"][1], 0])
    return m


def write_plate(plate, folder, stem):
    """plate: dict(title, parts=[...]); writes <stem>.3mf (one named object per part, positions on a 220 x 220 bed) and <stem>.stl"""
    import trimesh
    sc = trimesh.Scene()
    ms = []
    for p in plate["parts"]:
        m = placed(p); p["placed"] = m
        sc.add_geometry(m, node_name=p["file_stem"], geom_name=p["file_stem"])
        ms.append(m)
    sc.export(os.path.join(folder, stem + ".3mf"))
    trimesh.util.concatenate(ms).export(os.path.join(folder, stem + ".stl"))
    # read back the 3MF and check
    back = trimesh.load(os.path.join(folder, stem + ".3mf"))
    assert len(back.geometry) == len(plate["parts"]), "3MF object count"
    return ms


def anchor(m):
    """a point on the part's top near the middle of its footprint (balloon leader end)"""
    b = m.bounds; c = np.array([(b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2, b[1][2]])
    v = m.vertices
    d = np.linalg.norm((v - c) * np.array([1, 1, 0.6]), axis=1)
    return v[np.argmin(d)].tolist()


def plate_job(plates, w, h, title, sub=None, legend=None, leg_gap=0.03, ball_r=30, bed_gap=55.0, el=58, az=-78, mb=0.05):
    """one picture of one or more plates side by side (bed squares, parts in model colours, item balloons, plate titles under each bed)"""
    meshes, labels, beds, texts, fit = [], [], [], [], []
    for k, pl in enumerate(plates):
        ox = k * (BED + bed_gap)
        beds.append(dict(r=[ox, 0, ox + BED, BED], grid=20))
        for p in pl["parts"]:
            m = p["placed"].copy(); m.apply_translation([ox, 0, 0])
            meshes.append(dict(pos=mesh_b64(m), color=p["color"]))
            labels.append(dict(at=anchor(m), off=[0.0, -2.2], t=p["balloon"]))
        if len(plates) > 1:
            texts.append(dict(t=f"Plate {pl['key']}", at3=[ox + BED / 2, -14, 0], size=0.026, bold=True))
            texts.append(dict(t=pl["title"], at3=[ox + BED / 2, -14, 0], dy=0.031, size=0.021, color="#14181d"))
            texts.append(dict(t=pl["stats"], at3=[ox + BED / 2, -14, 0], dy=0.059, size=0.019, color="#3a4048"))
            fit.append([ox + BED / 2, -75, 0])
    texts.append(dict(t=title, at=[0.5, 0.035], size=0.034 if len(plates) > 1 else 0.027, bold=True))
    if sub:
        texts.append(dict(t=sub, at=[0.5, 0.078], size=0.022, color="#3a4048"))
    for i, ln in enumerate(legend or []):
        if len(plates) > 1:
            texts.append(dict(t=ln, at=[0.04, 0], below=leg_gap + i * 0.031, size=0.021, align="left", color="#22272d"))
        else:
            texts.append(dict(t=ln, at=[0.04, 1 - mb + leg_gap + i * 0.03], size=0.021, align="left", color="#22272d"))
    return dict(w=w, h=h, meshes=meshes, labels=labels, beds=beds, texts=texts, fit=fit, bot_min=0.0, ball_r=ball_r, el=el, az=az, mt=(0.13 if len(plates) > 1 else 0.15) if sub else 0.1, mb=mb, ml=0.025, mr=0.025)


# ======================================================================================================== gap gauge
GAUGE_STEPS = [round(18.0 + 0.25 * i, 2) for i in range(11)]
G_DEPTH, G_TALL, G_WALL = 30.0, 12.0, 3.0            # tooth: reaches 30 mm between the boards, 12 mm tall along the board edge, 3 mm walls
G_HANDLE = (9.0, 55.0, 4.0)                         # handle width, length, thickness
G_HOLE = 5.0


def text_mesh(s, height, depth):
    """raised text (DejaVu Sans Bold), cap height ~ height mm, in the x-y plane, z 0..depth, centred on the origin"""
    import trimesh
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    from shapely.geometry import Polygon
    tp = TextPath((0, 0), s, size=10.0, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    polys = [Polygon(p) for p in tp.to_polygons() if len(p) > 2]
    polys = [p.buffer(0) for p in polys]
    polys.sort(key=lambda p: -p.area)
    out = []
    for i, p in enumerate(polys):                       # even-odd: a ring inside an odd number of others is a hole
        depth_in = sum(1 for q in polys[:i] if q.contains(p.representative_point()))
        if depth_in % 2 == 0:
            out.append([p, []])
        else:
            for o in out[::-1]:
                if o[0].contains(p.representative_point()):
                    o[1].append(p); break
    ms = []
    for outer, holes in out:
        g = outer
        for hh in holes:
            g = g.difference(hh)
        for gg in (g.geoms if hasattr(g, "geoms") else [g]):
            ms.append(trimesh.creation.extrude_polygon(gg, depth))
    m = trimesh.util.concatenate(ms)
    sc = height / 7.29                                   # DejaVu cap height 0.729 em
    m.apply_scale([sc, sc, 1])
    b = m.bounds
    m.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, 0])
    return m


def gauge_blade(t):
    """one blade: tooth t (x, across the gap) x 30 (y, into the crate) x 12 (z, along the board edge), with a 3 mm wall window, lead-in chamfers at the tip,
    0.4 mm relief at the bottom edges of the two measuring faces (no elephant foot on them), handle with the value raised on top and a 5 mm hole"""
    import trimesh
    from shapely.geometry import Polygon
    ch = 1.2
    tooth = trimesh.creation.extrude_polygon(Polygon([(-t / 2, 0), (t / 2, 0), (t / 2, G_DEPTH - ch), (t / 2 - ch, G_DEPTH), (-t / 2 + ch, G_DEPTH), (-t / 2, G_DEPTH - ch)]), G_TALL)
    win = trimesh.creation.box([t - 2 * G_WALL, G_DEPTH - 2 * G_WALL - 2.0, G_TALL + 2], trimesh.transformations.translation_matrix([0, G_DEPTH / 2 + 1.0, G_TALL / 2]))
    relief = [trimesh.creation.box([0.8, G_DEPTH + 2, 0.8], trimesh.transformations.translation_matrix([sx * t / 2, G_DEPTH / 2, 0])) for sx in (-1, 1)]
    hw, hl, ht = G_HANDLE
    handle = trimesh.creation.box([hw, hl + 2, ht], trimesh.transformations.translation_matrix([0, -hl / 2 + 1, ht / 2]))
    hole = trimesh.creation.cylinder(G_HOLE / 2, ht + 2, sections=48, transform=trimesh.transformations.translation_matrix([0, -hl + 6.0, ht / 2]))
    txt = text_mesh(f"{t:.2f}", 5.2, 0.8)
    txt.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 0, 1]))
    txt.apply_translation([0, -hl / 2 + 1.5, ht - 0.01])
    eng = "manifold"
    body = trimesh.boolean.union([tooth, handle], engine=eng)
    body = trimesh.boolean.difference([body, win, hole] + relief, engine=eng)
    body = trimesh.boolean.union([body, txt], engine=eng)
    return fix_mesh(body)


def build_gauge():
    import trimesh
    G = os.path.join(HERE, "gauge"); shutil.rmtree(G, ignore_errors=True); os.makedirs(os.path.join(G, "stl"))
    parts = []
    for t in GAUGE_STEPS:
        m = to_bed(gauge_blade(t))
        assert m.is_watertight, f"gauge {t} not watertight"
        fn = f"gap_gauge_{t:.2f}.stl"
        m.export(os.path.join(G, "stl", fn))
        e = est(m)
        parts.append(dict(mesh=m, label=f"gauge {t:.2f}", file_stem=f"gap_gauge_{t:.2f}", color="#2f8f6f", balloon=f"{t:.2f}", est=e, item="G", qty=1))
    # two rows of blades facing each other (teeth outwards), so the plate is compact
    use = BED - 2 * MARGIN
    L = G_DEPTH + G_HANDLE[1]
    row = [parts[:6], parts[6:]]
    for r, ps in enumerate(row):
        wsum = sum(float(p["mesh"].extents[0]) for p in ps) + 6.0 * (len(ps) - 1)
        x = (BED - wsum) / 2
        for p in ps:
            w = float(p["mesh"].extents[0])
            p["spin"] = 0 if r == 0 else 180
            p["xy"] = (x + w / 2, BED / 2 + (1 if r == 0 else -1) * (L / 2 + 4.0))
            x += w + 6.0
    pl = dict(title="Gap gauge", parts=parts)
    ms = write_plate(pl, G, "plate_G_gap_gauge")
    tot = trimesh.util.concatenate(ms)
    assert tot.bounds[0][0] >= 0 and tot.bounds[1][0] <= BED and tot.bounds[0][1] >= 0 and tot.bounds[1][1] <= BED, "gauge off the bed"
    ext = sum(p["est"]["ext"] for p in parts)
    H = max(p["est"]["H"] for p in parts)
    t = ext / Q_MM3S + H / 0.2 * (T_LAYER + 1.0 * len(parts)) + T_PLATE
    pl.update(file="gauge/plate_G_gap_gauge.3mf", grams=ext / 1000 * RHO, hours=t / 3600, supports=False, items=["G"])
    for p in parts:
        p["balloon"] = f"{p['label'].split()[1]}"
    job = plate_job([pl], 2400, 1700, "Plate G: gap gauge, 11 blades 18.00 to 20.50 mm (print once, for both versions)",
                    sub=f"PETG, about {pl['grams']:.0f} g, about {pl['hours']:.1f} h, no supports. Thread the blades on a key ring or an M4 screw.", ball_r=0)
    job["labels"] = []
    render([(job, os.path.join(G, "plate_G_gap_gauge.png"))])
    summ = dict(file=pl["file"], grams=pl["grams"], hours=pl["hours"], steps=GAUGE_STEPS, blade=dict(depth=G_DEPTH, tall=G_TALL, wall=G_WALL, handle=G_HANDLE),
                png="gauge/plate_G_gap_gauge.png", per_blade_g=[p["est"]["ext"] / 1000 * RHO for p in parts])
    json.dump(summ, open(os.path.join(G, "summary.json"), "w"), indent=1)
    log("gauge:", f"{pl['grams']:.0f} g, {pl['hours']:.1f} h")
    return summ


# ======================================================================================================== one version
# prototype decision for every item of the parts lists (keyed by the start of the item name in docs/bg/items.json)
#   kind: print = printed tool part; standin = printed PETG copy of a metal or bought part; buy = get the real thing; sub = substitute; skip = leave out
PLAN = [
    ("Linear rail MGN9", "standin", "Printed dummy rail (plus dummy carriage, item 18): the jaw stack can be assembled and slid without the real rail. The real MGN9 rail and MGN9H carriage cost little and run far better: use them if they have arrived."),
    ("Rail carriage MGN9H", "standin", "Printed dummy carriage that slides on the dummy rail (0.3 mm play in the model). The four M3 x 18 screws cut their own thread in its 2.5 mm holes (3 mm deep): tighten gently."),
    ("Latch spring", "skip", "Leave out for the first fit check: the latch slide then does not spring back by itself (push it back by hand)."),
    ("Return spring (opens the clamp)", "skip", "Leave out for the first fit check: the grips then do not open by themselves (open them by hand)."),
    ("Limiter spring", "skip", "Leave out: the moving grip then rests on its guide pin at the full-give end and the lever moves as one rigid part. The force limit itself cannot be checked."),
    ("Set screw M3 x 10 (limiter preload)", "standin", "Printed plain pin (plate 4)."),
    ("Heat-set insert M3 x 5.7 (limiter set screw)", "standin", "Printed sleeve (plate 4) pushed into the insert hole."),
    ("Washer M3 (grip-stop landing)", "standin", "Printed, 0.5 mm (plate 4)."),
    ("Lever pivot pin", "standin", "Printed stand-in (D-flat, lying); a real dowel pin or a 5 mm drill-bit shank also does."),
    ("Slider pin", "standin", "Printed stand-in; a real 4 mm dowel or drill-bit shank also does."),
    ("Drive pin", "standin", "Printed stand-in (5 mm); a real 5 mm dowel or drill-bit shank also does."),
    ("Ball bearing MR105ZZ", "standin", "Printed ring 10 x 4 mm with a 5.2 mm bore (plate 3): it slides instead of rolling, which is enough to check the fit. The real bearing costs a few dollars: use it if it has arrived."),
    ("Washer M5, DIN 433", "standin", "Printed, 1 mm (plate 4)."),
    ("Grip guide pin", "standin", "Printed stand-in; a real 4 mm dowel or drill-bit shank also does."),
    ("Latch rod", "sub", "A 71 mm piece of the 1.75 mm PETG filament instead of the 2 mm steel rod (fits the 2.1 mm holes; a drop of super glue or just friction)."),
    ("Heat-set insert M3", "standin", "Printed sleeves (plate 4) pushed into the insert holes instead of brass inserts."),
    ("Heat-set insert M4 x 8.1 (grip stop)", "standin", "Printed sleeve (plate 4)."),
    ("Heat-set insert M4 x 8.1 (jaw)", "standin", "Printed sleeves (plate 4)."),
    ("Cap screw M3 x 8", "standin", "Printed pins with heads (plate 4): rail to tower."),
    ("Button-head screw M3 x 8", "standin", "Printed pins (plate 4): foot rail tab into the PETG back jaw's 2.8 mm holes."),
    ("Washer M3 (foot rail tab spacer)", "standin", "Printed, 0.5 mm (plate 4)."),
    ("Cap screw M3 x 18", "standin", "Printed pins (plate 4): carriage block to the dummy carriage's 2.8 mm holes."),
    ("Countersunk screw M4 x 12", "standin", "Printed pins (plate 4): front jaw to the carriage block's insert sleeves."),
    ("Countersunk screw M4 x 18", "standin", "Printed pins (plate 4): frame clamp, into the printed nuts."),
    ("Countersunk screw M4 x 30", "standin", "Printed pin (plate 4): long frame clamp screw, into the nut in the tower slot."),
    ("Set screw M4 x 16", "standin", "A only: printed plain pin (plate 4)."),
    ("Hex nut M4", "standin", "Printed nuts (plate 4), 3.8 mm bore: the screw pins press in."),
    ("Consumable: epoxy", "skip", "Do NOT glue for the fit check: hold pads, latch guide and knob with double-sided tape or a small drop of super glue, so they can come off again."),
    ("Consumable: thread locker", "skip", "Not for the prototype."),
]
# print orientation: model direction that goes down onto the bed, and the note for the parts list
ORIENT = {
    1: ("-z", "flat, the -z face down: the tool bends in the x-y plane, so the layers run along the load; the pivot-pin holes are vertical and round. Supports from the bed (5.4 mm tall) under the grips and the loops: the base under the tower is what lies on the bed; inside, the ears and the channel roof print as short bridges or on low supports."),
    2: ("-z", "flat, the -z face down: layers along the bending load, the pivot and slider-pin holes vertical and round. Supports from the bed under the lever plate and its short arm."),
    4: ("+z", "upside down, the top of the block on the bed: the jaw face (with the M4 insert holes) on top, the drive pin's hole in the riser horizontal (prints as an arch; open it with a 4.9 mm drill by hand). Little support."),
    5: ("+z", "top face down, ear post up."),
    6: ("+z", "glue face down (the top that goes against the jaw): the strap and the glue flanges print flat, layers along the strap."),
    7: ("+z", "web down, three pads up."),
    8: ("-z", "jaw face down."),
    9: ("-z", "jaw face down."),
    10: ("-x", "rod hole up."),
    11: ("-z", "flat, the -z face down: layers along the bending load, pin holes vertical and round. Supports under the lever plate and its short arm."),
    12: ("-z", "flat, one hinge plate on the bed: hinge and guide-pin slots vertical, layers along the load. Supports from the bed under the grip body (2.1 mm) and the other parts above the plate."),
    50: ("-z", "flat, glue face up (1 mm: print it at 0.1 mm layers)."),
    46: ("-z", "flat: its slanted slot and the fork's pin hole vertical. No supports."),
    13: ("+z", "flat, countersinks up."),
    43: ("+z", "flat."),
    14: ("+z", "flat, countersinks up; the far hook (brazed on the real part) is printed as one piece with the jaw, standing up at its tip."),
    15: ("+y", "lying on the wall's outer face: wall and tab flat on the bed, the flange standing up (12.4 mm). No supports."),
    17: ("-x", "base down, counterbores up."),
    18: ("+x", "mounting face down, rail channel up."),
    21: ("+x", "lying, with a 0.3 mm flat on the bed side."), 47: ("+y", "lying, with a 0.3 mm flat on the bed side."),
    23: ("+x", "lying, with a 0.3 mm flat on the bed side."), 26: ("+x", "lying, with a 0.3 mm flat on the bed side."),
    27: ("+x", "lying, with a 0.3 mm flat on the bed side."),
}
STANDIN_COLOR = None        # keep the model colours


def build_version(V):
    import trimesh
    LIM = V == "B"
    os.environ["SRAM_VARIANT"] = "limiter" if LIM else "plain"
    os.environ.setdefault("SRAM_THREADS", "0")
    tmp_out = tempfile.mkdtemp(prefix=f"proto_model_{V}_")
    sys.path.insert(0, ROOT)
    cwd = os.getcwd(); os.chdir(ROOT)
    argv = sys.argv; sys.argv = ["sram_tool", tmp_out]
    import sram_tool as ST
    sys.argv = argv; os.chdir(cwd)
    from build123d import export_stl
    assert ST.LIM == LIM, "variant switch"
    OUT = os.path.join(HERE, V); shutil.rmtree(OUT, ignore_errors=True); os.makedirs(os.path.join(OUT, "stl"))
    ITEMS = json.load(open(os.path.join(ROOT, "docs", "bg", "items.json")))
    q = "q" + V
    mine = [r for r in ITEMS if r[q]]
    NUM = {r["n"]: r for r in ITEMS}

    def item_of(prefix):
        hits = [r for r in mine if r["part"].startswith(prefix)]
        assert len(hits) == 1, (prefix, [h["part"] for h in hits])
        return hits[0]

    D2 = [p for p in ST.PARTS if p["group"] == "d2"]

    def mp(prefix):
        hits = [p for p in D2 if p["name"].startswith(prefix)]
        assert len(hits) == 1, (prefix, [h["name"] for h in hits])
        return hits[0]

    def mesh_of(solid):
        fn = os.path.join(tmp_out, "m.stl")
        export_stl(solid, fn, tolerance=0.02)
        return fix_mesh(trimesh.load(fn))

    def safe(s):
        s = "".join(ch if ch.isalnum() else "_" for ch in s)
        while "__" in s:
            s = s.replace("__", "_")
        return s.strip("_")

    entries = []

    def add(n, solid=None, mesh=None, kind="print", color="#999999", plate=None, name=None, extra=""):
        r = NUM[n] if isinstance(n, int) else None
        nm = name or r["part"]
        m = mesh if mesh is not None else mesh_of(solid)
        assert m.is_watertight, f"{nm}: not watertight"
        key = n if isinstance(n, int) else int(str(n).split("+")[0])
        down, note = ORIENT.get(key, ("-z", "head or flat face on the bed, axis vertical."))
        m.apply_transform(rot_down(AX[down]))
        if key in (21, 23, 26, 27, 47):                 # pins: 0.3 mm flat on the bed side
            to_bed(m)
            m = fix_mesh(m.slice_plane([0, 0, 0.3], [0, 0, 1], cap=True))
        to_bed(m)
        e = est(m)
        stem = f"{str(n).replace('+', '-') if not isinstance(n, int) else f'{n:02d}'}_{safe(nm)}" + ("_STANDIN" if kind == "standin" else "")
        entries.append(dict(item=n, name=nm, kind=kind, mesh=m, color=color, plate=plate, file_stem=stem, orient=note, est=e, extra=extra, qty=1,
                            balloon=str(n), label=f"{n} {nm}"))

    # ---- printed tool parts
    deep = mp("Deep stop")["solid"]
    fr = mp("Frame + fixed grip")
    add(1, (fr["solid"] + deep).clean(), color=fr["color"], plate=1, extra="Deep stop fingers included (as in the model's STL export).")
    if not LIM:
        p = mp("Lever + moving grip"); add(2, p["solid"], color=p["color"], plate=1)
    else:
        p = mp("Lever ("); add(11, p["solid"], color=p["color"], plate=1)
        p = mp("Moving grip"); add(12, p["solid"], color=p["color"], plate=2)
        p = mp("Spring seat, limiter"); add(43, p["solid"], color=p["color"], plate=2, extra="Tiny (9.2 x 2 mm): print it with the real parts; it is only needed once the limiter spring goes in.")
    for pre, n in (("Slider (", 46), ("Foot rail shoe", 50), ("Carriage block", 4), ("Latch slide", 5), ("Latch guide", 6), ("Push pads", 7), ("Latch pull knob", 10)):
        p = mp(pre); add(n, p["solid"], color=p["color"], plate=2)
    an = mp("Anvil pad")
    sols = sorted(an["solid"].solids(), key=lambda s: -s.volume)
    assert len(sols) == 2
    add(8, sols[0], color=an["color"], plate=2); add(9, sols[1], color=an["color"], plate=2)
    # ---- stand-ins for the metal parts
    from build123d import Cylinder as _C0, Pos as _P0, Rot as _R0
    _bj = mp("Back jaw")["solid"]
    for tx, tz in ST.TAB_SCREWS:                 # the tapped side holes: 2.8 in the stand-in, so the printed 2.9 pins press in
        _bj = _bj - _P0(tx, ST.YB1 - 3.25, tz) * _R0(90, 0, 0) * _C0(1.4, 6.6)
    p = mp("Back jaw"); add(13, _bj, kind="standin", color=p["color"], plate=3)
    fj, fh = mp("Front jaw"), mp("Far hook")
    jh = (fj["solid"] + fh["solid"]).clean()
    njh = len(jh.solids())
    add("14+16", jh, kind="standin", color=fj["color"], plate=3, name="Front jaw with far hook",
        extra=f"Front jaw (14) and far hook (16) printed as one piece (on the real tool the hook is brazed to the jaw tip). Model union: {njh} solid(s).")
    p = mp("Foot rail,"); add(15, p["solid"], kind="standin", color=p["color"], plate=3)
    # ---- stand-ins for bought parts
    p = mp("Linear rail"); add(17, p["solid"], kind="standin", color=p["color"], plate=3)
    _cs = mp("M3 x 18 cap screws, carriage")["solid"]
    _car = mp("Rail carriage")["solid"]
    for sc_ in _cs.solids():                     # the carriage's tapped holes: 2.8 in the stand-in (printed 2.9 pins press in)
        bb_ = sc_.bounding_box(); ext_ = [bb_.size.X, bb_.size.Y, bb_.size.Z]; k_ = int(np.argmax(ext_))
        c_ = bb_.center()
        cyl_ = _C0(1.4, 200)
        cyl_ = (_R0(0, 90, 0) * cyl_) if k_ == 0 else (_R0(90, 0, 0) * cyl_) if k_ == 1 else cyl_
        _car = _car - _P0(c_.X, c_.Y, c_.Z) * cyl_
    p = mp("Rail carriage"); add(18, _car, kind="standin", color=p["color"], plate=3)
    pv = mp("Lever pivot pin"); add(27 if LIM else 21, pv["solid"], kind="standin", color=pv["color"], plate=3)
    p = mp("Slider pin"); add(23, p["solid"], kind="standin", color=p["color"], plate=3)
    p = mp("Drive pin ("); add(47, p["solid"], kind="standin", color=p["color"], plate=3)
    p = mp("Drive pin bearing"); add(48, _P0(0, 0, ST.RB_W / 2) * (_C0(ST.RB_OD / 2, ST.RB_W) - _C0(2.6, ST.RB_W + 1)), kind="standin", color=p["color"], plate=3,
                                     extra="Printed ring with a 5.2 mm bore: slides on the pin instead of rolling (fit check only).")
    if LIM:
        p = mp("Grip guide pin"); add(26, p["solid"], kind="standin", color=p["color"], plate=3)

    # ---- 15 Dec (Robbie): screws, nuts, washers, inserts and set screws printed too, as fit stand-ins (no threads: a 0.4 mm nozzle cannot print
    # M3/M4 threads). Each screw is a plain pin with its head, printed head down; its shank (d - 0.1) presses into the insert stand-in (a sleeve,
    # bore d - 0.25, outside = the insert's hole + 0.1), into a printed nut (bore d - 0.2) or into a 2.8 mm hole in the PETG back jaw / dummy carriage,
    # so the prototype holds together by friction. They carry no load. Several of one kind are printed side by side as one file.
    from build123d import Cylinder as _Cyl, Cone as _Cone, Pos as _Pos, Box as _Box, Compound as _Cmp
    HEAD = {("cap", 3): (5.5, 3.0), ("cap", 4): (7.0, 4.0), ("btn", 3): (5.7, 1.65), ("btn", 4): (7.6, 2.2), ("csk", 3): (6.72, 1.86), ("csk", 4): (8.96, 2.48)}
    def screw_si(kind, d, L):
        dk, k = HEAD[(kind, d)]
        if kind == "cap":
            head = _Pos(0, 0, k / 2) * _Cyl(dk / 2, k)
        elif kind == "btn":                       # dome printed as a cone frustum: 0.6 dk on the bed, dk at the bearing face (35 deg overhang), then a 0.4 mm rim (no knife edge)
            head = _Pos(0, 0, (k - 0.4) / 2) * _Cone(0.3 * dk, dk / 2, k - 0.4) + _Pos(0, 0, k - 0.2) * _Cyl(dk / 2, 0.4)
        else:                                     # countersunk: top face on the bed with a 0.4 mm rim (no knife edge), then the 90 deg cone up to the shank
            kc = (dk - d) / 2
            head = _Pos(0, 0, 0.2) * _Cyl(dk / 2, 0.4) + _Pos(0, 0, 0.4 + kc / 2 - 0.01) * _Cone(dk / 2, d / 2, kc)
            k = 0.4 + kc
        sh0 = k
        shank_len = (L - k) if kind == "csk" else L    # ISO length: a countersunk screw's includes its head
        return head + _Pos(0, 0, sh0 + shank_len / 2 - 0.01) * _Cyl((d - 0.1) / 2, shank_len + 0.02)
    def nut_si(d, af, m):
        from build123d import RegularPolygon, extrude, Plane
        hx = extrude(RegularPolygon(af / math.sqrt(3), 6), m)
        return hx - _Pos(0, 0, m / 2) * _Cyl((d - 0.2) / 2, m + 1)
    def ring_si(od, idd, t):
        return _Pos(0, 0, t / 2) * (_Cyl(od / 2, t) - _Cyl(idd / 2, t + 1))
    def row_of(solid, n, pitch):
        return _Cmp(children=[_Pos(i * pitch, 0, 0) * solid for i in range(n)]) if n > 1 else solid
    def hw(item_prefix, solid, n, pitch, note):
        r = item_of(item_prefix)
        n = int(r[q])                    # the parts list's quantity (15 Dec night: no longer typed here)
        add(r["n"], row_of(solid, n, pitch), kind="standin", color="#8a96a3", plate=4, extra=note + (f" {n} printed side by side in this file." if n > 1 else ""))
    IH = ST.INS_HOLE_D
    hw("Cap screw M3 x 8", screw_si("cap", 3, 8), 2, 7.5, "Rail screws: plain 2.9 mm pin with the cap head, printed head down.")
    hw("Button-head screw M3 x 8", screw_si("btn", 3, 8), 2, 7.7, "Foot rail tab screws: plain pin, button head printed as a cone (head down).")
    hw("Cap screw M3 x 18", screw_si("cap", 3, 18), 4, 7.5, "Carriage screws: plain 2.9 mm pins, standing on the head.")
    hw("Washer M5, DIN 433", ring_si(9.0, 5.3, 1.0), 1, 11.0, "1 mm thick, under the bearing.")
    hw("Countersunk screw M4 x 12", screw_si("csk", 4, 12), 3, 11.0, "Jaw screws: head (top face) down.")
    hw("Countersunk screw M4 x 18", screw_si("csk", 4, 18), 2, 11.0, "Frame clamp screws: head down.")
    hw("Countersunk screw M4 x 30", screw_si("csk", 4, 30), 1, 11.0, "Long frame clamp screw: head down.")
    hw("Hex nut M4", nut_si(4, 7.0, 3.2), 3, 10.0, "Bore 3.8 mm: the 3.9 mm screw pins press in.")
    hw("Heat-set insert M3 x 5.7 (rail)", ring_si(IH[3] + 0.1, 3 - 0.25, 5.7), 2, 6.5, f"Sleeve {IH[3] + 0.1:.1f} x 2.75 mm, 5.7 long: pushed into the insert hole instead of a brass insert (thin wall: print slowly).")
    hw("Heat-set insert M4 x 8.1 (jaw)", ring_si(IH[4] + 0.1, 4 - 0.25, 8.1), 3, 8.0, f"Sleeve {IH[4] + 0.1:.1f} x 3.75 mm, 8.1 long, instead of a brass insert.")
    hw("Washer M3 (foot rail tab spacer)", ring_si(7.0, 3.2, 0.5), 2, 9.0, "0.5 mm thick (2 to 3 layers).")
    if not LIM:
        hw("Heat-set insert M4 x 8.1 (grip stop)", ring_si(IH[4] + 0.1, 4 - 0.25, 8.1), 1, 8.0, "Sleeve instead of a brass insert.")
        hw("Set screw M4 x 16 (grip stop)", _Pos(0, 0, 8) * _Cyl(3.9 / 2, 16), 1, 6.0, "Plain 3.9 mm pin.")
        hw("Washer M3 (grip-stop landing)", ring_si(7.0, 3.2, 0.5), 1, 9.0, "0.5 mm thick.")
    else:
        hw("Heat-set insert M3 x 5.7 (limiter set screw)", ring_si(IH[3] + 0.1, 3 - 0.25, 5.7), 1, 6.5, "Sleeve instead of a brass insert.")
        hw("Set screw M3 x 10 (limiter preload)", _Pos(0, 0, 5) * _Cyl(2.9 / 2, 10), 1, 5.0, "Plain 2.9 mm pin.")

    # ---- checks: watertight, on z = 0, fits the bed; items against the parts list
    chk = []
    longest = max(entries, key=lambda e: max(e["mesh"].extents[:2]))
    for e in entries:
        m = e["mesh"]
        ok_w = m.is_watertight and m.is_winding_consistent and m.volume > 0
        zmin = float(m.bounds[0][2])
        fits = max(m.extents[:2]) <= BED - 2 * MARGIN
        chk.append(f"{e['file_stem']:58s} watertight={ok_w} zmin={zmin:+.4f} size={m.extents[0]:.1f} x {m.extents[1]:.1f} x {m.extents[2]:.1f} fits_220={fits} "
                   f"supports_area={e['est']['sup_area']:.0f}mm2")
        assert ok_w and abs(zmin) < 1e-6 and fits, chk[-1]
        m.export(os.path.join(OUT, "stl", e["file_stem"] + ".stl"))
        back = trimesh.load(os.path.join(OUT, "stl", e["file_stem"] + ".stl"))
        assert back.is_watertight and abs(back.bounds[0][2]) < 1e-4, "STL read-back " + e["file_stem"]
    # parts list (bom) of this version: names and quantities equal to items.json; every printed / metal row has an STL
    bom = list(csv.DictReader(open(os.path.join(ROOT, "bom", f"tool_{V}_parts_list.csv"))))
    bnames = {r["part"]: r for r in bom}
    inames = {r["part"]: r for r in mine}
    assert set(bnames) == set(inames), ("bom vs items", set(bnames) ^ set(inames))
    for k, r in bnames.items():
        assert str(r["qty_per_tool"]) == str(inames[k][q]), (k, r["qty_per_tool"], inames[k][q])
    covered = set()
    for e in entries:
        for n in str(e["item"]).split("+"):
            covered.add(int(n))
    need = {r["n"] for r in mine if r["kind"] != "Bought"}
    assert need <= covered, ("printed/metal items without an STL", need - covered)
    plan = {}
    for r in mine:
        if r["kind"] == "Bought":
            hit = [p for p in PLAN if r["part"].startswith(p[0])]
            hit = [p for p in hit if len(p[0]) == max(len(q[0]) for q in hit)]      # the most specific plan row wins
            assert len(hit) == 1, ("no prototype plan for", r["part"])
            plan[r["n"]] = hit[0]
    printed_bom = {r["part"]: r for r in bom if r["kind"] == "Printed"}
    for e in entries:
        if e["kind"] == "print":
            b = printed_bom[e["name"]]
            dv = abs(float(b["print_volume_cm3"]) - e["est"]["vol"] / 1000)
            chk.append(f"  volume check {e['item']:>3}: model {e['est']['vol'] / 1000:.2f} cm3, parts list {b['print_volume_cm3']} cm3")
            assert dv < 0.1 * float(b["print_volume_cm3"]) + 0.05, chk[-1]
    chk.append(f"items of version {V}: {len(mine)}; with an STL: {sorted(covered)}; bought items with a prototype decision: {sorted(plan)}")
    chk.append(f"longest part: {longest['file_stem']} {max(longest['mesh'].extents[:2]):.1f} mm")
    # model parts of the tool all accounted for
    used = {"Frame + fixed grip", "Deep stop", "Anvil pad", "Back jaw", "Foot rail", "Front jaw", "Far hook", "Carriage block", "Push pads", "Latch slide", "Latch pull knob",
            "Latch guide", "Lever", "Moving grip", "Slider", "Drive pin", "Linear rail", "Rail carriage", "Lever pivot pin", "Grip guide pin"}
    rest = [p["name"] for p in D2 if not any(p["name"].startswith(u) for u in used)]
    chk.append("model parts not printed (bought, springs, fasteners): " + "; ".join(rest))

    # ---- plates
    titles = {1: ("Frame and lever" if not LIM else "Frame and lever", "frame_lever"),
              2: ("Carriage block and small parts" if not LIM else "Moving grip, carriage block, small parts", "small_parts" if not LIM else "grip_small_parts"),
              3: ("Stand-ins for metal and bought parts", "standins"),
              4: ("Screws, nuts, washers and inserts (fit stand-ins)", "hardware")}
    plates = []
    for k in (1, 2, 3, 4):
        ps = [e for e in entries if e["plate"] == k]
        pack(ps)
        stem = f"plate_{V}{k}_{titles[k][1]}"
        pl = dict(n=k, key=f"{V}{k}", title=titles[k][0], parts=ps, stem=stem)
        ms = write_plate(pl, OUT, stem)
        tot = trimesh.util.concatenate(ms)
        b = tot.bounds
        assert b[0][0] >= MARGIN - 1e-6 and b[0][1] >= MARGIN - 1e-6 and b[1][0] <= BED - MARGIN + 1e-6 and b[1][1] <= BED - MARGIN + 1e-6, f"plate {k} off the bed {b}"
        ext = sum(e["est"]["ext"] + e["est"]["sup_vol"] for e in ps)
        H = float(b[1][2])
        t = ext / Q_MM3S + H / 0.2 * (T_LAYER + 1.0 * len(ps)) + T_PLATE
        pl.update(grams=ext / 1000 * RHO, hours=t / 3600, supports=any(e["est"]["sup_area"] > 15 for e in ps), H=H,
                  footprint=[float(b[1][0] - b[0][0]), float(b[1][1] - b[0][1])])
        pl["title_short"] = f"Plate {V}{k}: {pl['title']}"
        pl["stats"] = f"{pl['grams']:.0f} g, about {pl['hours']:.1f} h, " + ("supports from the bed" if pl["supports"] else "no supports")
        plates.append(pl)
        chk.append(f"plate {V}{k}: {len(ps)} parts, footprint {pl['footprint'][0]:.0f} x {pl['footprint'][1]:.0f} mm, height {H:.1f} mm, {pl['grams']:.0f} g, {pl['hours']:.1f} h")

    # ---- pictures: one per plate, and all plates side by side (deck)
    jobs = []
    names = {e["balloon"]: e["name"] for e in entries}
    for pl in plates:
        legend = ["   ".join(f"{e['balloon']} {e['name']}{' (stand-in)' if e['kind'] == 'standin' else ''}" for e in pl["parts"][i:i + 3]) for i in range(0, len(pl["parts"]), 3)]
        j = plate_job([pl], 2400, 1700, f"Version {V}, {pl['title_short']}",
                      sub=f"PETG, {pl['stats']}; bed {BED:g} x {BED:g} mm, grid 20 mm", legend=legend, ball_r=30, mb=0.06 + 0.03 * len(legend))
        jobs.append((j, os.path.join(OUT, pl["stem"] + ".png")))
    allp = [e for e in entries]
    leg = sorted({(e["item"] if isinstance(e["item"], int) else 14, e["balloon"], e["name"] + (" (stand-in)" if e["kind"] == "standin" else "")) for e in allp})
    cells = [f"{b} {nm}" for _, b, nm in leg]
    legend, cur = [], ""
    for c_ in cells:                                     # wrap at about 125 characters
        if cur and len(cur) + 5 + len(c_) > 150:
            legend.append(cur); cur = ""
        cur = (cur + "     " + c_) if cur else c_
    legend.append(cur)
    jo = plate_job(plates, 3600, 2025, f"SRAM installation tool, version {V}: everything printed for the fit prototype (PETG)",
                   sub=f"Three plates for a {BED:g} x {BED:g} mm bed; numbers = items of the parts list and build guide. Total about {sum(p['grams'] for p in plates):.0f} g of PETG, "
                       f"{sum(p['hours'] for p in plates):.0f} h of printing.", legend=legend, leg_gap=0.03, ball_r=32, mb=0.28, el=58, az=-90)
    jobs.append((jo, os.path.join(OUT, "plates_overview.png")))
    render(jobs)

    # ---- parts list of the prototype
    rows = []
    for e in sorted(entries, key=lambda e: int(str(e["item"]).split("+")[0])):
        es = e["est"]
        mat = "PETG"
        if e["item"] in (7, 8, 9):
            mat = "PETG (ESD-PETG on the real tool; ordinary PETG is fine for the fit prototype)"
        rows.append(dict(item=e["item"], name=e["name"], qty=e["qty"], type="printed" if e["kind"] == "print" else "standin (PETG, fit only)",
                         file=f"{V}/stl/{e['file_stem']}.stl", plate=f"{V}{e['plate']}", material=mat, orientation=e["orient"],
                         supports=("yes, from the bed (%.0f mm2)" % es["sup_area"]) if es["sup_area"] > 15 else "no",
                         volume_cm3=f"{es['vol'] / 1000:.2f}", filament_cm3=f"{(es['ext'] + es['sup_vol']) / 1000:.2f}",
                         mass_g=f"{(es['ext'] + es['sup_vol']) / 1000 * RHO:.1f}", solid_fraction=f"{es['frac']:.2f}",
                         print_time_min_alone=f"{es['t'] / 60:.0f}", note=e["extra"] + (" Printed pins: optional." if e["item"] in (21, 22, 23, 26, 27) else "")))
    for n, (pre, kind, note) in sorted(plan.items()):
        r = NUM[n]
        if any(str(e["item"]).split("+")[0] == str(n) for e in entries):
            continue
        typ = {"buy": "bought-for-prototype", "skip": "leave out for the fit check", "sub": "substitute", "standin": "standin"}[kind]
        rows.append(dict(item=n, name=r["part"], qty=r[q], type=typ, file="", plate="", material="", orientation="", supports="", volume_cm3="", filament_cm3="",
                         mass_g="", solid_fraction="", print_time_min_alone="", note=note))
    for n, (pre, kind, note) in plan.items():           # stand-ins of bought parts also carry the advice (real part better)
        for rr in rows:
            if str(rr["item"]) == str(n) and kind == "standin":
                rr["note"] = (rr["note"] + " " + note).strip()
    rows.sort(key=lambda r: (int(str(r["item"]).split("+")[0]), str(r["item"])))
    gs = json.load(open(os.path.join(HERE, "gauge", "summary.json"))) if os.path.exists(os.path.join(HERE, "gauge", "summary.json")) else None
    if gs:
        rows.append(dict(item="G", name="Gap gauge, 11 blades 18.00-20.50 mm (shared by A and B: print once)", qty=1, type="printed", file="gauge/stl/gap_gauge_*.stl",
                         plate="G", material="PETG", orientation="flat, value on top", supports="no", volume_cm3="", filament_cm3=f"{gs['grams'] / RHO:.2f}",
                         mass_g=f"{gs['grams']:.1f}", solid_fraction="", print_time_min_alone=f"{gs['hours'] * 60:.0f}", note="Optional: measures the free space between two motherboards over the whole jaw length (the model uses your caliper reading, 19.7 mm)."))
    cols = ["item", "name", "qty", "type", "file", "plate", "material", "orientation", "supports", "volume_cm3", "filament_cm3", "mass_g", "solid_fraction", "print_time_min_alone", "note"]
    with open(os.path.join(HERE, f"parts_{V}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
        for r in rows:
            w.writerow(r)
    open(os.path.join(OUT, "check.txt"), "w").write("\n".join(chk) + "\n")
    summ = dict(version=V, plates=[dict(key=p["key"], title=p["title"], file=f"{V}/{p['stem']}.3mf", stl=f"{V}/{p['stem']}.stl", png=f"{V}/{p['stem']}.png",
                                        items=[e["balloon"] for e in p["parts"]], grams=p["grams"], hours=p["hours"], supports=p["supports"], H=p["H"], footprint=p["footprint"])
                                   for p in plates],
                longest=dict(file=longest["file_stem"], mm=float(max(longest["mesh"].extents[:2]))),
                rows=rows, overview=f"{V}/plates_overview.png", model=dict(stroke=ST.P["stroke"], gap=ST.P["gap"], pcb_t=ST.P["pcb_t"], bar_w=ST.P["bar_w"]),
                buy=[dict(item=n, name=NUM[n]["part"], qty=NUM[n][q], kind=v[1], note=v[2]) for n, v in sorted(plan.items())])
    json.dump(summ, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
    shutil.rmtree(tmp_out, ignore_errors=True)
    log(f"version {V}: {len(entries)} STL, plates " + ", ".join(f"{p['key']} {p['grams']:.0f} g {p['hours']:.1f} h" for p in plates))


# ======================================================================================================== guide
def tex(x):
    x = str(x)
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"), ("$", r"\$"), ("~", r"\textasciitilde{}")):
        x = x.replace(a, b)
    return x


def make_guide():
    """proto/prototype_print_guide.tex -> .pdf, from proto/A|B/summary.json and proto/gauge/summary.json"""
    S = {}
    for v in "AB":
        f = os.path.join(HERE, v, "summary.json")
        if not os.path.exists(f):
            log("guide: no summary for", v, "- run that version first"); return
        S[v] = json.load(open(f))
    G = json.load(open(os.path.join(HERE, "gauge", "summary.json")))
    mdl = S["A"]["model"]
    def plate_rows(v):
        out = []
        for p in S[v]["plates"]:
            out.append(rf"{p['key']} & {tex(p['title'])} & {', '.join(p['items'])} & {p['grams']:.0f} & {p['hours']:.1f} & {'yes, from the bed' if p['supports'] else 'no'}\\")
        out.append(rf"\multicolumn{{3}}{{r}}{{\textit{{version {v} total}}}} & \textit{{{sum(p['grams'] for p in S[v]['plates']):.0f}}} & \textit{{{sum(p['hours'] for p in S[v]['plates']):.1f}}} & \\")
        return "\n".join(out)
    # buy / borrow table, A and B side by side
    buy = {}
    for v in "AB":
        for b in S[v]["buy"]:
            buy.setdefault(b["item"], dict(name=b["name"], A="", B="", kind=b["kind"], note=b["note"]))[v] = b["qty"]
    KIND = {"buy": "get", "skip": "leave out", "sub": "substitute", "standin": "print/real"}
    brows = "\n".join(rf"{n} & {tex(b['name'])} & {b['A'] or '--'} & {b['B'] or '--'} & {KIND[b['kind']]} & {tex(b['note'])}\\" for n, b in sorted(buy.items()))
    longest = max((S[v]["longest"] for v in "AB"), key=lambda d: d["mm"])
    from PIL import Image, ImageChops
    os.makedirs(os.path.join(HERE, "guide_img"), exist_ok=True)

    def crop(v):                                          # the pictures without their white margins, for the guide
        src = os.path.join(HERE, v, "plates_overview.png") if v != "gauge" else os.path.join(HERE, "gauge", "plate_G_gap_gauge.png")
        im = Image.open(src).convert("RGB")
        if v == "gauge":                                  # leave out the title lines (said in the text)
            im = im.crop((0, int(im.size[1] * 0.1), im.size[0], im.size[1]))
        bb = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
        im = im.crop((max(0, bb[0] - 20), max(0, bb[1] - 20), min(im.size[0], bb[2] + 20), min(im.size[1], bb[3] + 20)))
        out = os.path.join("guide_img", f"{v}.png"); im.save(os.path.join(HERE, out))
        return out
    gauge_h = G["hours"]; gauge_g = G["grams"]
    T = r"""\documentclass[10pt,a4paper]{article}
\usepackage[a4paper,margin=15mm,top=13mm,bottom=15mm]{geometry}
\usepackage[T1]{fontenc}\usepackage{helvet}\renewcommand{\familydefault}{\sfdefault}
\usepackage{graphicx,booktabs,tabularx,array,xcolor,enumitem,microtype,longtable}
\usepackage{titlesec}
\titleformat{\section}{\large\bfseries\color[HTML]{1f5f46}}{\thesection}{0.6em}{}
\titlespacing*{\section}{0pt}{7pt}{3pt}
\setlist{nosep,leftmargin=1.3em}
\setlength{\parindent}{0pt}\setlength{\parskip}{3pt}
\newcolumntype{L}{>{\raggedright\arraybackslash}X}
\newcommand{\Bonly}{\textbf{\color[HTML]{b03a2e}[B only]}}
\newcommand{\Aonly}{\textbf{\color[HTML]{1f4f8f}[A only]}}
\pagestyle{plain}
\begin{document}
{\LARGE\bfseries SRAM installation tool: PETG fit prototype}\\[2pt]
{\small What to print, how, and what to check before any metal is bought or cut. Both versions (A = plain, B = force limiter in the grip).
Made by \texttt{proto/make\_proto.py} from the 3D model on """ + time.strftime("%d %b %Y") + r""".}

\textbf{The idea.} Print every part of the tool in PETG once, everything except the springs: the printed tool parts are the real parts (same material), and every metal or bought part,
screws, nuts, washers and inserts included, gets a PETG \emph{stand-in} of the same size (files ending in \texttt{\_STANDIN}). Screws are plain pins with their heads (no threads: a 0.4\,mm nozzle
cannot print M3/M4 threads); their shanks press into the printed insert sleeves and nuts, so the prototype holds together by friction. \textbf{Stand-ins only check sizes and fit: never squeeze the clamp hard with them
and never push a card on or pull one off with PETG jaws} (they bend, the far hook breaks).

\section{What to print}
\small
\begin{tabularx}{\textwidth}{@{}lp{5.6cm}Lrrl@{}}
\toprule
plate & parts & items & g PETG & hours & supports\\
\midrule
G & gap gauge, 11 blades """ + f"{G['steps'][0]:.2f}--{G['steps'][-1]:.2f}" + r""" mm (optional, print once) & G & """ + f"{gauge_g:.0f} & {gauge_h:.1f}" + r""" & no\\
\midrule
""" + plate_rows("A") + r"""
\midrule
""" + plate_rows("B") + r"""
\bottomrule
\end{tabularx}

\normalsize
\begin{itemize}
\item \textbf{Order:} G first (it is a good first print and the gap reading is wanted anyway), then plate 4 (screws and small hardware: slow, thin parts), plate 3 (flat, quick), plate 2, and plate 1 last (longest).
\item Files: \texttt{proto/gauge/plate\_G\_gap\_gauge.3mf}, \texttt{proto/A/plate\_A1\_frame\_lever.3mf} and so on (one \texttt{.3mf} per plate, with a picture \texttt{.png} of the same name).
Each \texttt{.3mf} holds the parts already turned for printing and laid out on a 220 x 220 mm bed (Prusa MK4 250 x 210, Bambu 256 x 256 and Ender-3 class beds all take it;
longest part: the frame, """ + f"{longest['mm']:.1f}" + r""" mm). Open it in PrusaSlicer, Bambu Studio or OrcaSlicer; if the parts land off-centre, press \emph{Arrange} (A).
Single parts: \texttt{stl/} folder of each version; \texttt{plate\_*.stl} = the whole plate as one file. Parts list with orientation and mass per part: \texttt{proto/parts\_A.csv}, \texttt{parts\_B.csv}.
\item Every part is needed once per tool; on plate 4 each file holds all the copies of one kind (for example the 4 carriage screws). The ESD pads (items 7, 8, 9) are ESD-PETG on the real tool; \textbf{ordinary PETG is fine for the prototype}.
\item \textbf{Grams and hours are estimates} (no slicer here): solid volume from the model; 4 perimeters (1.7 mm) on side faces and 4 top/bottom layers (0.8 mm) on flat faces, 40\,\% infill inside
(so a part is 50--100\,\% solid); supports 15\,\% of the space under overhangs; """ + f"{Q_MM3S:g}" + r""" mm$^3$/s average extrusion (a stock PETG profile on a MK3S/Ender-class printer; MK4 or Bambu are about 1.5--2x faster),
4 s per layer change, 8 min warm-up. Expect $\pm$40\,\%: the slicer's numbers win.
\end{itemize}

\section{Printer settings for PETG (typical values: the label on your filament wins)}
\small
\begin{tabularx}{\textwidth}{@{}lL@{}}
\toprule
nozzle / layer & 0.4 mm nozzle, 0.2 mm layers (the slicer's ``0.20 mm'' PETG profile)\\
thin parts & \textbf{0.10 mm layers} for the push pads (plate 3: set it for that one object) and for all of plate 4. The pads' web and the washers are 0.5 mm: at 0.2 mm layers the slicer rounds them to 0.4 or 0.6 mm; at 0.1 mm they come out right, and the small screws and sleeves look rounder. In the slicer's preview the web must show 5 layers\\
walls / infill & 4 perimeters, 5 top and 4 bottom layers, 40\,\% gyroid infill\\
temperatures & nozzle 230--250\,$^\circ$C (240 typical), bed 70--85\,$^\circ$C (80 typical); part fan 30--50\,\%, off for the first layers\\
supports & plates A1, B1, B2: \emph{supports on build plate only} (they sit under the frame's grip arm and ears, the lever's plate and short arm, and the B moving grip's body). Plates 3, 4 and G: none. Plate 4: slow down (outer wall 20\,mm/s, minimum layer time 10\,s) so the thin pins and sleeves can cool; a 3\,mm brim helps the 18\,mm pins stand. Small holes and short ledges print without\\
brim & 3 mm brim on plate 4 (the M3 x 18 screws and the set screws stand on small heads). Nothing else needs one\\
bed & smooth PEI: PETG can stick too well and tear the sheet: wipe on glue stick as a release layer. Textured PEI: clean with alcohol, no glue. Let the bed cool before taking parts off\\
accuracy & keep the slicer's elephant-foot compensation (0.2 mm). Dry filament prints cleaner (PETG that crackles or strings a lot is wet)\\
orientation & already done in the files: frame, lever, B grip and slider lie flat, the $-z$ face down (the tool bends in that plane, so the layers run along the load; pin holes vertical and round); the carriage block upside down; flat parts lie flat. Do not rotate them\\
\bottomrule
\end{tabularx}
\normalsize

\section{The printed parts}
\includegraphics[width=\textwidth]{""" + crop("A") + r"""}\\[2pt]
\includegraphics[width=\textwidth]{""" + crop("B") + r"""}

\section{Bought parts: what happens to each in the fit prototype}
\footnotesize
\begin{longtable}{@{}p{0.45cm}p{3.9cm}p{0.3cm}p{0.3cm}p{1.35cm}p{10.2cm}@{}}
\toprule
item & part & A & B & prototype & note\\
\midrule\endhead
""" + brows + r"""
\bottomrule
\end{longtable}
\vspace{-4pt}
\textbf{Tools:} calipers; soldering iron (for the inserts); 4.0 and 5.0 mm drill bits turned by hand (open the press-fit pin holes, see below); flush cutters or pliers (supports); double-sided tape and super glue (instead of epoxy); a key ring for the gap gauge blades. No springs: leave them out.
\normalsize

\section{Printed screws, nuts and insert sleeves}
Push each printed insert sleeve into its insert hole (2 x M3 in the front face of the tower, 2 x M4 in the underside of the carriage block, \Aonly{} 1 x M4 in the top of the stop boss on the fixed grip,
\Bonly{} 1 x M3 in the top of the moving grip behind the thumb loop) until flush; a drop of super glue if it is loose. Then press the screw pins in by hand where the build guide puts the screws: into the sleeves,
the printed nuts, and the 2.8\,mm holes of the PETG back jaw (foot rail tab) and of the dummy carriage. They hold the parts for the fit check and come out again with pliers.
If a pin is too tight, twist the matching drill (2.8 or 3.0\,mm, 3.8 or 4.0\,mm) through the hole by hand; if it is loose, wrap it with one turn of tape.
The real tool gets brass heat-set inserts (soldering iron, about 230\,$^\circ$C) and steel screws: the build guide has the steps.

\textbf{Before assembling:} pull off the supports; twist a 4.0 mm drill by hand through the 3.9 mm press-fit pin holes and a 5.0 mm drill through the 4.9 mm ones \emph{on this prototype only},
so pins go in and out again (on the real tool they stay a press fit). Latch rod: a 71 mm piece of the 1.75 mm filament. Do not glue anything with epoxy: tape or one drop of super glue.
Assemble in the order of the build guide (\texttt{docs/build\_guide.pdf}); the item numbers are the same.

\section{Fit-check list}
\footnotesize
\begin{longtable}{@{}p{0.3cm}p{3.3cm}p{10.0cm}p{3.6cm}@{}}
\toprule
\# & check & how & OK when\\
\midrule\endhead
1 & gap between two motherboards & In the crate, push the gauge blades one at a time between two neighbouring motherboards, 30 mm deep, where the jaw stack goes (the 31 mm window at the SRAM connector);
move each blade up and down over the 25 mm band of the jaws. Pairs 8/9, 12/13, 16/17, 19/20. Measure every blade you use with calipers too (print error). & thickest blade that slides in without force = the free gap. The model uses """ + f"{mdl['gap']:g}" + r""" mm (your calipers)\\
2 & printed sizes & Calipers on a few parts: frame 187.5 mm long, jaw stand-ins 25.4 wide and 4.76 thick, slider 63.1 x 23.2 mm, gauge blades. & within $\pm$0.2 mm\\
3 & card in the front jaw & Lay a real SRAM card (or a spare 1.6 mm board) under the front jaw stand-in: it drops between push pads and far hook; the far hook reaches under the far end. & card seats flat, no forcing\\
4 & latch & Pull the knob: the latch slide moves """ + f"{mdl['stroke']:g}" + r""" mm in its guide and frees the card; push it back by hand (no spring). Let go: the slide holds the card. & no rubbing, full 5 mm travel\\
5 & jaw stack between boards & Assembled front jaw + carriage block + rail (dummy or real) between two boards in the crate, or two boards held at 20.32 mm pitch on the bench. & slides in without touching the neighbour\\
6 & jaw stroke & Carriage (dummy or real) on the rail: the front jaw opens and closes the full """ + f"{mdl['stroke']:g}" + r""" mm. & no binding, no rocking\\
7 & lever, slider and grips & Slider in its channel, drive pin with the bearing ring and washer in the slider's slot, pivot pin and slider pin in: squeeze and open the grips through the full stroke. Watch the jaw move 5 mm as the slider moves 8 mm, the lever against the frame ears, the finger and thumb loops. & nothing rubs; loops fit your hand\\
8 & return spring & If the spring has arrived, stand it on the guide pin on top of the fixed grip, under the lever's short pin, and close and open the grips. & spring sits on both pins, leans without rubbing\\
9 & \Bonly{} grip hinge & Moving grip's hinge plates on the 5 x 32 pivot pin outside the frame ears; guide pin through the lever bar in the grip's arc slot. Without the limiter spring the grip rests on the guide pin at the full-give end. & grip turns freely end to end of the slot; spring pockets line up\\
10 & \Aonly{} grip stop & Set screw in the grip-stop insert: the moving grip lands on its tip at the end of the stroke. & lands square on the tip\\
11 & screws and nuts & Frame clamp screws reach through back jaw, frame and foot rail; heads sit in the countersinks; the nut slides into the tower slot; rail hold-down screws bite in the back jaw. & everything goes together in the build-guide order\\
12 & on a real motherboard (testbench, unpowered, wrist strap: these pads are not ESD-safe) & Hang the tool on the board edge: the latch tooth on the board edge, foot rail flat on the board beside the connector, push pads over the card's connector, anvil pads behind the connector on the back, back jaw clear of the parts on the back. Close the grips gently until the pads touch, no more. & flat contact everywhere, nothing touches the SCROD or the RHIC connector\\
13 & handling & Hold the tool as in use; reach into the crate window. & comfortable, no sharp edges\\
\bottomrule
\end{longtable}
\normalsize
Checks that need the springs, and so cannot be done without them: grips opening by themselves (return spring), latch snapping back (latch spring), \Bonly{} the grip giving at the force limit (limiter spring).
The force on the card is never checked with the prototype.

\section{Write down}
\small
\begin{tabularx}{\textwidth}{@{}p{5.2cm}L@{}}
\toprule
gap gauge, per board pair & 8/9: \hrulefill\quad 12/13: \hrulefill\quad 16/17: \hrulefill\quad 19/20: \hrulefill\\[4pt]
gauge blades as measured (calipers) & \hrulefill\\[4pt]
card fit in the front jaw & loose / good / tight; where: \hrulefill\\[4pt]
latch travel; jaw stroke & \hrulefill\\[4pt]
anything that rubs or collides & which two parts, where, how much: \hrulefill\\[4pt]
holes that needed drilling or filing & \hrulefill\\[4pt]
on the motherboard (\#12) & \hrulefill\\[4pt]
printer, slicer grams and hours & \hrulefill\\
\bottomrule
\end{tabularx}
\normalsize

\vspace{4pt}
\begin{minipage}{0.36\textwidth}
\includegraphics[width=\textwidth]{""" + crop("gauge") + r"""}
\end{minipage}\hfill
\begin{minipage}{0.61\textwidth}\small
\textbf{The gap gauge.} A comb with all steps on one spine cannot measure one gap in a full crate: the steps are about 19 mm thick at a 20.32 mm slot pitch, so the
neighbouring teeth would hit the neighbouring boards. So each step is its own blade: tooth """ + f"{G['blade']['depth']:g} mm deep, {G['blade']['tall']:g} mm tall" + r""" (along the board edge), the size raised on the handle,
a 5 mm hole to keep them together on a key ring or an M4 screw (fan them out like a feeler gauge). The two measuring faces have a small relief at the bed so the first layer does not make them thicker.
\end{minipage}
\end{document}
"""
    fn = os.path.join(HERE, "prototype_print_guide.tex")
    open(fn, "w").write(T)
    for _ in range(2):
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "prototype_print_guide.tex"], cwd=HERE, capture_output=True, text=True)
        if r.returncode:
            print(r.stdout[-3000:]); raise RuntimeError("pdflatex failed")
    for ext in (".aux", ".log", ".out"):
        try:
            os.remove(os.path.join(HERE, "prototype_print_guide" + ext))
        except FileNotFoundError:
            pass
    pages = subprocess.run(["pdfinfo", fn[:-4] + ".pdf"], capture_output=True, text=True).stdout
    log("guide:", os.path.relpath(fn[:-4] + ".pdf", ROOT), [l for l in pages.splitlines() if l.startswith("Pages")])


def main():
    a = [x for x in sys.argv[1:]]
    if os.environ.get("PROTO_CHILD"):
        build_version(os.environ["PROTO_CHILD"])
        return
    if a and a[0] == "guide":
        make_guide(); return
    if a and a[0] in ("A", "B"):
        vs = [a[0]]
    elif "SRAM_VARIANT" in os.environ:
        vs = ["B" if os.environ["SRAM_VARIANT"] == "limiter" else "A"]
    else:
        vs = ["A", "B"]
    t0 = time.time()
    if not os.path.exists(os.path.join(HERE, "gauge", "summary.json")) or len(vs) == 2:
        build_gauge()
    for v in vs:
        env = dict(os.environ, PROTO_CHILD=v, SRAM_VARIANT="limiter" if v == "B" else "plain", SRAM_THREADS=os.environ.get("SRAM_THREADS", "0"))
        subprocess.run([sys.executable, os.path.abspath(__file__)], env=env, check=True)
    make_guide()
    log(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
