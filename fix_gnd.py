"""Greedy GND repair: try stubs+vias next to isolated GND pads/tracks and stitching vias; keep a candidate
only if DRC gets strictly better (fewer unconnected, no new copper violations). Usage: python3 fix_gnd.py [board]"""
import sys, json, subprocess, math, pcbnew

BRD = sys.argv[1] if len(sys.argv) > 1 else "dynacam.kicad_pcb"
BAD = {"clearance", "shorting_items", "tracks_crossing", "hole_clearance", "hole_to_hole", "copper_edge_clearance",
       "via_dangling", "track_dangling", "solder_mask_bridge", "courtyards_overlap"}
mm = pcbnew.FromMM


def drc():
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "-o", "/tmp/fixgnd.json", BRD], capture_output=True)
    r = json.load(open("/tmp/fixgnd.json"))
    bad = sum(1 for v in r["violations"] if v["type"] in BAD)
    return len(r["unconnected_items"]), bad, r["unconnected_items"]


def add_and_test(builder, score):
    b = pcbnew.LoadBoard(BRD)
    gnd = b.FindNet("GND")
    for it in builder(b, gnd):
        b.Add(it)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(BRD + ".try")
    import shutil
    shutil.copy(BRD, BRD + ".bak")
    shutil.copy(BRD + ".try", BRD)
    new = drc()
    if new[0] < score[0] and new[1] <= score[1]:
        return new
    shutil.copy(BRD + ".bak", BRD)
    return None


def via(b, gnd, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(gnd); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    return v


def track(b, gnd, a, c, layer):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); t.SetEnd(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
    t.SetWidth(mm(0.3)); t.SetLayer(layer); t.SetNet(gnd)
    return t


score = drc()
print("start: unconnected", score[0], "bad", score[1])
tried = set()
progress = True
while progress and score[0] > 0:
    progress = False
    for u in score[2]:
        anchors = [i for i in u["items"] if not i["description"].startswith("Zone")]
        for a in anchors:
            ax, ay = a["pos"]["x"], a["pos"]["y"]
            layer = pcbnew.B_Cu if "on B.Cu" in a["description"] else pcbnew.F_Cu
            cands = []
            for r in (0.9, 1.2, 1.6, 2.0, 2.5, 3.0):
                for k in range(16):
                    th = 2 * math.pi * k / 16
                    cands.append((round(ax + r * math.cos(th), 2), round(ay + r * math.sin(th), 2)))
            for (x, y) in cands:
                key = (round(ax, 1), round(ay, 1), x, y)
                if key in tried:
                    continue
                tried.add(key)
                res = add_and_test(lambda b, g: [via(b, g, x, y), track(b, g, (ax, ay), (x, y), layer)], score)
                if res:
                    score = res; progress = True
                    print("fixed near", ax, ay, "via", x, y, "-> unconnected", score[0])
                    break
            if progress:
                break
        if progress:
            break
    if not progress:
        # zone-only islands: try plain stitching vias on a grid
        bb = pcbnew.LoadBoard(BRD).GetBoardEdgesBoundingBox()
        W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
        y = 1.5
        while y < H - 1.2 and not progress:
            x = 1.5
            while x < W - 1.2:
                res = add_and_test(lambda b, g: [via(b, g, x, y)], score)
                if res:
                    score = res; progress = True
                    print("stitch via", x, y, "-> unconnected", score[0])
                    break
                x += 1.0
            y += 1.0
print("end: unconnected", score[0], "bad", score[1])
for u in score[2]:
    print("  ", [(i["description"][:50], round(i["pos"]["x"], 1), round(i["pos"]["y"], 1)) for i in u["items"]])
