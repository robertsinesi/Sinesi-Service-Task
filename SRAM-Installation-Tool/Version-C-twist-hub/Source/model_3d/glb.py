"""small glTF 2.0 writer"""
import json, struct, numpy as np, cv2, os
class GLB:
    def __init__(s): s.b = bytearray(); s.j = dict(asset=dict(version="2.0", generator="SRAM tool asset builder"), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[], buffers=[], images=[], textures=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)]); s.im = {}; s.ma = {}; s.ext = set()
    def view(s, d, target=None):
        while len(s.b) % 4: s.b.append(0)
        v = dict(buffer=0, byteOffset=len(s.b), byteLength=len(d)); s.b += d
        if target: v["target"] = target
        s.j["bufferViews"].append(v); return len(s.j["bufferViews"]) - 1
    def acc(s, a, typ, target=None, mm=False):
        a = np.ascontiguousarray(a); ct = {np.dtype("f4"): 5126, np.dtype("u4"): 5125, np.dtype("u2"): 5123}[a.dtype]; o = dict(bufferView=s.view(a.tobytes(), target), componentType=ct, count=len(a), type=typ)
        if mm: o["min"] = a.min(0).tolist(); o["max"] = a.max(0).tolist()
        s.j["accessors"].append(o); return len(s.j["accessors"]) - 1
    def image(s, fn, webp=0, size=None):
        k = (fn, webp, size)
        if k in s.im: return s.im[k]
        d = open(fn, "rb").read(); mime = "image/png" if fn.endswith("png") else "image/jpeg"
        if webp or size:
            a = cv2.imread(fn, cv2.IMREAD_UNCHANGED)
            if size and max(a.shape[:2]) > size: f = size / max(a.shape[:2]); a = cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
            if webp: d = cv2.imencode(".webp", a, [cv2.IMWRITE_WEBP_QUALITY, webp])[1].tobytes(); mime = "image/webp"
            else: d = cv2.imencode(".png" if mime.endswith("png") else ".jpg", a, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()
        s.j["images"].append(dict(bufferView=s.view(d), mimeType=mime, name=os.path.basename(fn)[:-4])); i = len(s.j["images"]) - 1
        if mime == "image/webp": s.ext.add("EXT_texture_webp"); s.j["textures"].append(dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=i)), name=os.path.basename(fn)[:-4]))
        else: s.j["textures"].append(dict(sampler=0, source=i, name=os.path.basename(fn)[:-4]))
        s.im[k] = len(s.j["textures"]) - 1; return s.im[k]
    def material(s, name, m): s.j["materials"].append(dict(name=name, **m)); s.ma[name] = len(s.j["materials"]) - 1
    def prim(s, v, n, uv, i, mat, mode=None, uv2=None):
        A = dict(POSITION=s.acc(v.astype("f4"), "VEC3", 34962, True))
        if n is not None: A["NORMAL"] = s.acc(n.astype("f4"), "VEC3", 34962)
        if uv is not None: A["TEXCOORD_0"] = s.acc(uv.astype("f4"), "VEC2", 34962)
        if uv2 is not None: A["TEXCOORD_1"] = s.acc(uv2.astype("f4"), "VEC2", 34962)
        o = dict(attributes=A)
        if i is not None: i = np.asarray(i).reshape(-1); o["indices"] = s.acc(i.astype("u2") if len(v) < 65535 else i.astype("u4"), "SCALAR", 34963)
        if mat is not None: o["material"] = s.ma[mat]
        if mode is not None: o["mode"] = mode
        return o
    def mesh(s, name, prims): s.j["meshes"].append(dict(name=name, primitives=prims)); return len(s.j["meshes"]) - 1
    def node(s, name, parent=None, **kw):
        s.j["nodes"].append(dict(name=name, **kw)); i = len(s.j["nodes"]) - 1
        if parent is None: s.j["scenes"][0]["nodes"].append(i)
        else: s.j["nodes"][parent].setdefault("children", []).append(i)
        return i
    def write(s, fn):
        j = dict(s.j); j["buffers"] = [dict(byteLength=len(s.b))]; e = set(s.ext) | {k for m in j["materials"] for k in m.get("extensions", {})}
        if e: j["extensionsUsed"] = sorted(e)
        if "EXT_texture_webp" in e: j["extensionsRequired"] = ["EXT_texture_webp"]
        for k in ("images", "textures", "materials"):
            if not j[k]: j.pop(k)
        t = json.dumps(j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4); b = bytes(s.b) + b"\0" * (-len(s.b) % 4); open(fn, "wb").write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(t) + 8 + len(b)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(b), b"BIN\0") + b); print(fn, os.path.getsize(fn) / 1e6, "MB")
