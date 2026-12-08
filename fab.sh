#!/bin/sh
# Export JLCPCB fabrication + assembly files for the board in the current directory.
# Usage: (cd <variant dir> && DYNACAM_VARIANT=<full|compact> PYTHONPATH=.. sh ../fab.sh)
set -e
B=dynacam.kicad_pcb
rm -rf fab && mkdir -p fab/gerbers
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
  --subtract-soldermask --use-drill-file-origin -o fab/gerbers/ $B >/dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 \
  -o fab/gerbers/ $B >/dev/null
(cd fab/gerbers && zip -q ../gerbers.zip *)
kicad-cli pcb export pos --format csv --units mm --side both -o fab/pos.csv $B >/dev/null
# KiCad pos -> JLCPCB CPL columns
python3 - <<'EOF'
import csv
rows = list(csv.DictReader(open("fab/pos.csv")))
w = csv.writer(open("fab/cpl_jlc.csv", "w"))
w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
import design
skip = {p["ref"] for p in design.P if p.get("hand") or p.get("dnp") or not p["lcsc"]}
for r in rows:
    if r["Ref"].startswith("H") or r["Ref"] in skip:
        continue
    w.writerow([r["Ref"], r["PosX"] + "mm", r["PosY"] + "mm", "Top" if r["Side"] == "top" else "Bottom", r["Rot"]])
EOF
python3 ../bom.py 5 > fab/cost.txt 2>/dev/null || python3 bom.py 5 > fab/cost.txt
mv bom_jlc.csv fab/ 2>/dev/null || true
kicad-cli pcb render --side top --quality high -w 1600 -h 1000 -o fab/render_top.png $B >/dev/null 2>&1 || true
ls fab
