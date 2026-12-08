"""Import a Freerouting .ses (wires + vias) into the KiCad board, refill zones. Usage: python3 route_import.py [board] [ses]"""
import sys, pcbnew
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from sexp import parse, unq

brd = sys.argv[1] if len(sys.argv) > 1 else "dynacam.kicad_pcb"
ses = sys.argv[2] if len(sys.argv) > 2 else "dynacam.ses"
b = pcbnew.LoadBoard(brd)
for t in list(b.GetTracks()):
    b.Remove(t)
tree = parse(open(ses).read())
routes = next(e for e in tree if isinstance(e, list) and e[0] == "routes")
res = next(e for e in routes if isinstance(e, list) and e[0] == "resolution")
scale = {"um": 1000, "mm": 1e6, "mil": 25400}[res[1]] / float(res[2])  # nm per unit
nm = lambda v: int(round(float(v) * scale))
layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu}
nw = next(e for e in routes if isinstance(e, list) and e[0] == "network_out")
nt = nv = 0
for net in nw[1:]:
    ni = b.FindNet(unq(net[1]))
    for e in net[2:]:
        if e[0] == "wire":
            path = next(x for x in e if isinstance(x, list) and x[0] == "path")
            L, w, pts = layers[unq(path[1])], nm(path[2]), path[3:]
            xy = [(nm(pts[i]), -nm(pts[i + 1])) for i in range(0, len(pts) - 1, 2)]
            for a, c in zip(xy, xy[1:]):
                t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(*a)); t.SetEnd(pcbnew.VECTOR2I(*c))
                t.SetWidth(w); t.SetLayer(L); t.SetNet(ni); b.Add(t); nt += 1
        elif e[0] == "via":
            name = unq(e[1]); d, dr = [int(v) for v in name.split("_")[1].split(":")]
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(nm(e[2]), -nm(e[3])))
            v.SetWidth(pcbnew.FromMM(d / 1000)); v.SetDrill(pcbnew.FromMM(dr / 1000))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(ni); b.Add(v); nv += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(brd)
print("tracks", nt, "vias", nv)
