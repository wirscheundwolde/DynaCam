#!/bin/sh
# Rebuild all renders. Needs: kicad-cli, openscad, blender, python3 + numpy (for wrl2obj.py).
# Usage: sh renders/render.sh [samples]   (run from the repo root)
set -e
S=${1:-128}
PY=${PY:-python3}
cd "$(dirname "$0")"
mkdir -p blend
kicad-cli pcb export vrml --units mm -o blend/board.wrl ../tube/dynacam.kicad_pcb >/dev/null
$PY wrl2obj.py blend/board.wrl blend/board.obj && rm blend/board.wrl
for p in body cell tab_bracket; do openscad -q -D "part=\"$p\"" -o blend/$p.stl ../case/dynacam_tube.scad; done
openscad -q -D 'part="front_cap_inplace"' -o blend/front_cap.stl ../case/dynacam_tube.scad
for shot in board closed exploded; do
  blender -b -P render_blender.py -- $shot "$PWD/${shot}.png" $S 2000 2>&1 | grep -E "wrote|Error" || true
done
# flat top view for reviewing the layout
kicad-cli pcb render --side top --quality high -w 2400 -h 1500 --background opaque \
  --light-top 0.5 --light-camera 0.3 --light-side 0.4 -o board_top.png ../tube/dynacam.kicad_pcb >/dev/null
kicad-cli sch export pdf -o dynacam_schematic.pdf ../tube/dynacam.kicad_sch >/dev/null
