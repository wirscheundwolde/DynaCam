"""Build dynacam.kicad_pcb from design.py: footprints, nets, placement, outline, zones. Routing done by Freerouting."""
import pcbnew, os, sys, json, math
import design

MM = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
STD = "/usr/share/kicad/footprints"
BW, BH = design.BOARD

b = pcbnew.BOARD()
LAYERS = getattr(design, "LAYERS", 2)
b.SetCopperLayerCount(LAYERS)
if LAYERS == 4:
    b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
ds = b.GetDesignSettings()
ds.m_TrackMinWidth = MM(0.15); ds.m_MinClearance = MM(0.15); ds.m_ViasMinSize = MM(0.5)
ds.m_MinThroughDrill = MM(0.3); ds.m_CopperEdgeClearance = MM(0.3)

nets = {}
for p in design.P:
    for n in p["pins"].values():
        if n not in nets:
            ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni


def load(fpid):
    lib, name = fpid.split(":")
    path = "lib/dyn.pretty" if lib == "dyn" else f"{STD}/{lib}.pretty"
    fp = pcbnew.FootprintLoad(path, name)
    assert fp, fpid
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def rect_of(fp):
    bb = fp.GetBoundingBox(False)
    for pad in fp.Pads():
        bb.Merge(pad.GetBoundingBox())
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        c = fp.GetCourtyard(layer)
        if c.OutlineCount():
            bb.Merge(c.BBox())
    bb.Inflate(MM(0.2))
    return [pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())]


def overlap(a, c, m=0.25):
    return not (a[2] + m <= c[0] or c[2] + m <= a[0] or a[3] + m <= c[1] or c[3] + m <= a[1])


obst = {"F": [], "B": []}
# antenna keepout (ESP32 module antenna sits at board top edge, x 82..100, y 0..7.6)
HOLES = getattr(design, "HOLES", [(3.5, 46.5), (51, 46.5)])
ANT = [BW - 19.5, 0, BW, 7.6]
for x, y in HOLES:
    obst["F"].append([x - 3.2, y - 3.2, x + 3.2, y + 3.2]); obst["B"].append([x - 3.2, y - 3.2, x + 3.2, y + 3.2])
obst["F"].append(ANT)

placed = []
fixed = [p for p in design.P if p["at"]]
def _area(p):
    f = load(p["fp"]); bb = f.GetBoundingBox(False)
    for pad in f.Pads(): bb.Merge(pad.GetBoundingBox())
    return bb.GetWidth() * bb.GetHeight()
loose = sorted([p for p in design.P if not p["at"]], key=lambda p: -_area(p))
for p in fixed + loose:
    fp = load(p["fp"])
    fp.SetReference(p["ref"]); fp.SetValue(p["val"])
    b.Add(fp)
    fp.SetOrientationDegrees(p["rot"])
    if p["side"] == "B":
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM if hasattr(pcbnew, "FLIP_DIRECTION_TOP_BOTTOM") else False)
    for pad in fp.Pads():
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and pad.GetNumber() == "" and \
                pad.GetDrillSize().x >= pad.GetSize(pcbnew.F_Cu).x - MM(0.01):
            pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); pad.SetLayerSet(pad.UnplatedHoleMask())
        n = p["pins"].get(pad.GetNumber())
        if n:
            pad.SetNet(nets[n])
    if p["at"]:
        fp.SetPosition(V(*p["at"]))
    else:
        tx, ty = p["near"]
        fp.SetPosition(V(tx, ty))
        r0 = rect_of(fp)
        w, h = r0[2] - r0[0], r0[3] - r0[1]
        ox, oy = tx - r0[0], ty - r0[1]  # origin offset inside rect
        cands = sorted(((tx + dx * 0.25, ty + dy * 0.25) for dx in range(-160, 161) for dy in range(-160, 161)),
                       key=lambda c: (c[0] - tx) ** 2 + (c[1] - ty) ** 2)
        for cx, cy in cands:
            r = [cx - ox, cy - oy, cx - ox + w, cy - oy + h]
            if r[0] < 0.6 or r[1] < 0.6 or r[2] > BW - 0.6 or r[3] > BH - 0.6:
                continue
            if any(overlap(r, o) for o in obst[p["side"]]):
                continue
            fp.SetPosition(V(cx, cy)); break
        else:
            sys.exit("no room for " + p["ref"])
    r = rect_of(fp)
    obst[p["side"]].append(r)
    # through-hole pads block both sides
    for pad in fp.Pads():
        if pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            c = pad.GetPosition(); s = max(pcbnew.ToMM(pad.GetSize(pcbnew.F_Cu).x), pcbnew.ToMM(pad.GetSize(pcbnew.F_Cu).y)) / 2 + 0.4
            x, y = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
            other = "F" if p["side"] == "B" else "B"
            obst[other].append([x - s, y - s, x + s, y + s])
    # report overlaps between fixed parts
    for q2, r2, s2 in placed:
        if s2 == p["side"] and overlap(r, r2, 0):
            print("WARN overlap", p["ref"], q2)
    placed.append((p["ref"], r, p["side"]))
    fp.Reference().SetTextSize(V(0.8, 0.8)); fp.Reference().SetTextThickness(MM(0.12))

# outline with 2 mm corner radius
pts = [(0, 0), (BW, 0), (BW, BH), (0, BH)]
for i in range(4):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(V(*pts[i])); s.SetEnd(V(*pts[(i + 1) % 4])); s.SetWidth(MM(0.1)); b.Add(s)
# M3 mounting holes
for x, y in HOLES:
    fp = load("MountingHole:MountingHole_3.2mm_M3"); fp.SetPosition(V(x, y)); fp.SetReference("H%d" % (len(placed)))
    b.Add(fp); placed.append(("H", rect_of(fp), "F"))


def zone(layer, net, poly, keepout=False):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    if keepout:
        z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    else:
        z.SetNet(nets[net]); z.SetLocalClearance(MM(0.3)); z.SetMinThickness(MM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(MM(0.3))
        z.SetThermalReliefSpokeWidth(MM(0.4))
    ol = z.Outline(); ol.NewOutline()
    for x, y in poly:
        ol.Append(MM(x), MM(y))
    b.Add(z)
    return z


full = [(0.3, 0.3), (BW - 0.3, 0.3), (BW - 0.3, BH - 0.3), (0.3, BH - 0.3)]
zone(pcbnew.F_Cu, "GND", full); zone(pcbnew.B_Cu, "GND", full)
if LAYERS == 4:
    zone(pcbnew.In1_Cu, "GND", full)
for L in ((pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu) if LAYERS == 4 else (pcbnew.F_Cu, pcbnew.B_Cu)):
    zone(L, None, [(ANT[0], 0), (BW, 0), (BW, ANT[3]), (ANT[0], ANT[3])], keepout=True)

# silkscreen labels
for txt, x, y, sz in getattr(design, "SILK", [("DynaCam v0.1", 22, 47.5, 1.2), ("DYNAMO", 5.5, 13.5, 0.9), ("18650 on back", 30, 47.5, 0.8)]):
    t = pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetPosition(V(x, y)); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(V(sz, sz)); t.SetTextThickness(MM(sz * 0.15)); b.Add(t)

b.Save("dynacam.kicad_pcb")
print("placed", len(placed), "footprints")
