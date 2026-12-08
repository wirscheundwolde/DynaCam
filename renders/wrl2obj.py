"""Minimal VRML97 -> OBJ/MTL converter for KiCad's `pcb export vrml` output (Transform/Group/Shape/IndexedFaceSet,
DEF/USE, Material). Usage: python3 wrl2obj.py board.wrl board.obj"""
import re, sys, numpy as np

src, dst = sys.argv[1], sys.argv[2]
tok = re.findall(r'"[^"]*"|[{}\[\]]|[^\s{}\[\],"]+', re.sub(r"#[^\n]*", "", open(src, errors="ignore").read()))
pos = 0
DEFS = {}


def peek():
    return tok[pos] if pos < len(tok) else None


def nxt():
    global pos
    pos += 1
    return tok[pos - 1]


def parse_node():
    t = nxt()
    if t == "DEF":
        name = nxt(); n = parse_node(); DEFS[name] = n; return n
    if t == "USE":
        return DEFS[nxt()]
    if t == "NULL":
        return None
    assert nxt() == "{", t
    node = {"_type": t}
    while peek() != "}":
        f = nxt()
        if f in ("ROUTE",):
            continue
        node[f] = parse_value()
    nxt()
    return node


def parse_value():
    p = peek()
    if p == "[":
        nxt(); items = []
        while peek() != "]":
            q = peek()
            if q in ("DEF", "USE") or (q and q[0].isalpha() and tok[pos + 1] == "{" and q not in ("TRUE", "FALSE")):
                items.append(parse_node())
            else:
                items.append(nxt())
        nxt()
        return items
    if p in ("DEF", "USE") or (p and p[0].isalpha() and pos + 1 < len(tok) and tok[pos + 1] == "{"):
        return parse_node()
    vals = []
    while peek() and re.match(r"^[-+.\deE]+$|^TRUE$|^FALSE$", peek()):
        vals.append(nxt())
        if peek() and not re.match(r"^[-+.\deE]+$", peek()):
            break
    return vals if len(vals) != 1 else vals[0]


roots = []
while peek():
    roots.append(parse_node())


def fl(v, n):
    v = v if isinstance(v, list) else [v]
    return np.array([float(x) for x in v[:n]])


def rot(axis_angle):
    x, y, z, a = axis_angle
    n = np.linalg.norm([x, y, z]) or 1
    x, y, z = x / n, y / n, z / n
    c, s, C = np.cos(a), np.sin(a), 1 - np.cos(a)
    R = np.eye(4)
    R[:3, :3] = [[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                 [z * x * C - y * s, z * y * C + x * s, c + z * z * C]]
    return R


def T(v):
    M = np.eye(4); M[:3, 3] = v; return M


def S(v):
    M = np.eye(4); M[0, 0], M[1, 1], M[2, 2] = v; return M


out_v, out_f, mats = [], [], {}
vcount = 0


def emit(shape, M):
    global vcount
    g = shape.get("geometry")
    if not g or g["_type"] != "IndexedFaceSet":
        return
    pts = np.array([float(x) for x in g["coord"]["point"]]).reshape(-1, 3)
    pts = (M @ np.c_[pts, np.ones(len(pts))].T).T[:, :3]
    m = (shape.get("appearance") or {}).get("material") or {}
    col = tuple(round(float(c), 3) for c in (m.get("diffuseColor") or ["0.6", "0.6", "0.6"])[:3])
    tr = round(float(m.get("transparency", 0) or 0), 2)
    if tr >= 0.99:   # easyeda2kicad writes transparency 1.0 for opaque parts (KiCad ignores it as well)
        tr = 0.0
    spec = tuple(round(float(c), 3) for c in (m.get("specularColor") or ["0.2", "0.2", "0.2"])[:3])
    key = "m_%d" % len(mats) if (col, tr, spec) not in mats else mats[(col, tr, spec)]
    mats.setdefault((col, tr, spec), key)
    name = mats[(col, tr, spec)]
    out_v.append(pts)
    idx = [int(i) for i in g["coordIndex"]]
    faces, cur = [], []
    for i in idx:
        if i < 0:
            if len(cur) >= 3:
                faces.append(cur)
            cur = []
        else:
            cur.append(i + 1 + vcount)
    if len(cur) >= 3:
        faces.append(cur)
    out_f.append((name, faces))
    vcount += len(pts)


def walk(n, M):
    if n is None or not isinstance(n, dict):
        return
    t = n["_type"]
    if t == "Transform":
        tr = fl(n.get("translation", [0, 0, 0]), 3); c = fl(n.get("center", [0, 0, 0]), 3)
        r = fl(n.get("rotation", [0, 0, 1, 0]), 4); s = fl(n.get("scale", [1, 1, 1]), 3)
        so = fl(n.get("scaleOrientation", [0, 0, 1, 0]), 4)
        L = T(tr) @ T(c) @ rot(r) @ rot(so) @ S(s) @ np.linalg.inv(rot(so)) @ T(-c)
        M = M @ L
    if t == "Shape":
        emit(n, M); return
    ch = n.get("children", [])
    for c in (ch if isinstance(ch, list) else [ch]):
        walk(c, M)


for r in roots:
    walk(r, np.eye(4))

mtl = dst[:-4] + ".mtl"
with open(mtl, "w") as f:
    for (col, tr, spec), name in mats.items():
        f.write("newmtl %s\nKd %g %g %g\nKs %g %g %g\nd %g\nNs 80\n\n" % ((name,) + col + spec + (1 - tr,)))
with open(dst, "w") as f:
    f.write("mtllib %s\n" % mtl.split("/")[-1])
    for P in out_v:
        for p in P:
            f.write("v %.5f %.5f %.5f\n" % tuple(p))
    for name, faces in out_f:
        f.write("o %s\nusemtl %s\n" % (name, name))
        for fc in faces:
            f.write("f " + " ".join(map(str, fc)) + "\n")
print("shapes", len(out_f), "verts", vcount, "materials", len(mats))
