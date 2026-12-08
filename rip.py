"""Remove all tracks/vias of given nets, export DSN for a follow-up Freerouting pass. Usage: rip.py board net..."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); nets = set(sys.argv[2:])
for t in list(b.GetTracks()):
    if t.GetNetname() in nets: b.Remove(t)
b.Save(sys.argv[1]); print(pcbnew.ExportSpecctraDSN(b, sys.argv[1].replace(".kicad_pcb", ".dsn")))
