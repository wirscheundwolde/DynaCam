"""Generate dynacam.kicad_sch from design.py (net-label style schematic)."""
import uuid, copy, os, math
from collections import OrderedDict
from sexp import parse, dump, q, unq, find_symbol, pins
import design

LIBS = {"dyn": "lib/dyn.kicad_sym", "Device": "/usr/share/kicad/symbols/Device.kicad_sym",
        "Jumper": "/usr/share/kicad/symbols/Jumper.kicad_sym",
        "Connector": "/usr/share/kicad/symbols/Connector.kicad_sym",
        "power": "/usr/share/kicad/symbols/power.kicad_sym"}
U = lambda: str(uuid.uuid4())
G = 2.54
snap = lambda v: round(v / G) * G
ROOT = U()

symcache = {}


def libsym(lib_id):
    if lib_id not in symcache:
        lib, name = lib_id.split(":")
        s = copy.deepcopy(find_symbol(LIBS[lib], name))
        assert not any(isinstance(e, list) and e[0] == "extends" for e in s), lib_id
        s[1] = q(lib_id)
        symcache[lib_id] = s
    return symcache[lib_id]


out = []  # schematic items
F = lambda s: ["effects", ["font", ["size", s, s]]]


def prop(name, val, x, y, hide=False):
    p = ["property", q(name), q(val), ["at", "%.2f" % x, "%.2f" % y, "0"], F("1.27")]
    if hide:
        p[-1].append(["hide", "yes"])
    return p


def place_symbol(ref, lib_id, x, y, value, fp, lcsc, pinmap, flag=False, dnp=False):
    s = libsym(lib_id)
    ps = pins(s)
    inst = ["symbol", ["lib_id", q(lib_id)], ["at", "%.2f" % x, "%.2f" % y, "0"], ["unit", "1"],
            ["exclude_from_sim", "no"], ["in_bom", "no" if flag else "yes"], ["on_board", "no" if flag else "yes"],
            ["dnp", "yes" if dnp else "no"], ["uuid", U()],
            prop("Reference", ref, x, y - 6), prop("Value", value, x, y + 6, hide=flag),
            prop("Footprint", fp, x, y, hide=True), prop("Datasheet", "", x, y, hide=True)]
    if lcsc:
        inst.append(prop("LCSC", lcsc, x, y, hide=True))
    for num, *_ in ps:
        inst.append(["pin", q(num), ["uuid", U()]])
    inst.append(["instances", ["project", q("dynacam"), ["path", q("/" + ROOT), ["reference", q(ref)], ["unit", "1"]]]])
    out.append(inst)
    used = set()
    for num, name, px, py, ang, ln, typ in ps:
        ax, ay = x + px, y - py
        if num in pinmap:
            net = pinmap[num]
            la = int((ang + 180) % 360)
            just = {0: "left", 180: "right", 90: "left", 270: "right"}[la]
            out.append(["label", q(net), ["at", "%.2f" % ax, "%.2f" % ay, str(la)],
                        ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", just, "bottom"]], ["uuid", U()]])
            used.add(num)
        elif (ax, ay) not in used:
            out.append(["no_connect", ["at", "%.2f" % ax, "%.2f" % ay], ["uuid", U()]])
    missing = set(pinmap) - {p[0] for p in ps}
    assert not missing, (ref, missing)


def bbox(lib_id, pinmap):
    ps = pins(libsym(lib_id))
    xs, ys = [], []
    for num, name, px, py, ang, ln, typ in ps:
        L = len(pinmap.get(num, "")) * 1.1 + 2
        dx, dy = {0: (-L, 0), 180: (L, 0), 90: (0, -L), 270: (0, L)}[int(ang) % 360]
        xs += [px, px + dx]; ys += [-py, -py - dy]
    return min(xs) - 2, max(xs) + 2, min(ys) - 8, max(ys) + 8


blocks = OrderedDict()
for p in design.P:
    blocks.setdefault(p["block"], []).append(p)

# lay blocks out in two columns of a large sheet
col_x = [20, 215]
col_y = [30, 30]
WIDTH = 185
for bname, parts in blocks.items():
    c = 0 if col_y[0] <= col_y[1] else 1
    x0, y0 = col_x[c], col_y[c]
    out.append(["text", q(bname), ["exclude_from_sim", "no"], ["at", "%.2f" % x0, "%.2f" % (y0 - 8), "0"],
                ["effects", ["font", ["size", "3", "3"], ["bold", "yes"]], ["justify", "left", "bottom"]],
                ["uuid", U()]])
    cx, cy, rowh = x0, y0, 0
    for p in sorted(parts, key=lambda p: -len(pins(libsym(p["sym"])))):
        x1, x2, y1, y2 = bbox(p["sym"], p["pins"])
        w, h = x2 - x1, y2 - y1
        if cx + w > x0 + WIDTH and cx > x0:
            cx, cy, rowh = x0, cy + rowh, 0
        sx, sy = snap(cx - x1), snap(cy - y1)
        place_symbol(p["ref"], p["sym"], sx, sy, p["val"], p["fp"], p["lcsc"], p["pins"], dnp=p.get("dnp", False))
        cx += w + 3
        rowh = max(rowh, h)
    col_y[c] = cy + rowh + 20

# PWR_FLAGs on externally supplied nets so ERC knows they are driven
nets_flagged = ["GND", "VIN", "VBAT", "VBUS", "3V3", "VSYS", "2V8", "1V2", "SD_VDD"]
fx, fy = col_x[0], max(col_y) + 5
for i, n in enumerate(nets_flagged):
    place_symbol("#FLG%02d" % (i + 1), "power:PWR_FLAG", snap(fx + i * 15), snap(fy), "PWR_FLAG", "", "", {"1": n},
                 flag=True)

page_h = max(max(col_y) + 30, 297)
sch = ["kicad_sch", ["version", "20250114"], ["generator", q("dynacam_gen")], ["generator_version", q("9.0")],
       ["uuid", ROOT], ["paper", q("User"), "%.0f" % 420, "%.0f" % page_h],
       ["title_block", ["title", q("DynaCam - dynamo powered bicycle dashcam")], ["rev", q("0.2")],
        ["comment", "1", q("Generated from design.py - edit there, not here")]],
       ["lib_symbols"] + list(symcache.values())] + out + [["sheet_instances", ["path", q("/"), ["page", q("1")]]]]
open("dynacam.kicad_sch", "w").write(dump(sch) + "\n")
print("symbols:", len([o for o in out if o[0] == "symbol"]), "page height", page_h)
