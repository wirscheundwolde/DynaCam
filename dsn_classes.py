"""Inject net classes (track widths) into the Specctra DSN, since KiCad's exporter put all nets in kicad_default."""
import re, json
width = {"HighCurrent": 0.8, "Power": 0.5, "Supply": 0.3}
assign = {n: "HighCurrent" for n in ["DYN_A", "DYN_B", "DYN_RET", "AC1", "CMID", "VRECT"]}
assign.update({n: "Power" for n in ["VIN", "SW", "CSP", "VBAT", "CELL_N", "FS_D", "VSYS", "VBUS"]})
assign.update({"3V3": "Supply", "GND": "Supply"})
s = open("dynacam.dsn").read()
# Drop the GND pour planes: otherwise Freerouting treats every GND pad as connected through the plane, and the
# pours later get cut into islands by signal tracks. Routing GND as real tracks guarantees connectivity; the
# KiCad pours are refilled afterwards and only add copper.
s = re.sub(r'\n\s*\(plane GND \(polygon[^)]*\)\)', '', s)
m = re.search(r'\(class kicad_default(.*?)\(circuit', s, re.S)
nets = m.group(1).split()
keep = [n for n in nets if n not in assign]
s = s[:m.start()] + "(class kicad_default " + " ".join(keep) + "\n      (circuit" + s[m.end():]
extra = ""
for cname in sorted(set(assign.values())):
    ns = [n for n in nets if assign.get(n) == cname]
    extra += ('(class %s %s\n      (circuit\n        (use_via "Via[0-1]_600:300_um")\n      )\n'
              '      (rule\n        (width %d)\n        (clearance 200)\n      )\n    )\n    ') % (cname, " ".join(ns), width[cname] * 1000)
i = s.index("(class kicad_default")
s = s[:i] + extra + s[i:]
# Freerouting control: 45-degree routing only, horizontal on top / vertical on bottom (cleaner, more regular look)
ctrl = """(snap_angle fortyfive_degree)
    (autoroute_settings
      (fanout off) (autoroute on) (postroute on) (vias on) (via_costs 60) (plane_via_costs 5)
      (start_ripup_costs 100) (start_pass_no 1)
      (layer_rule F.Cu (active on) (preferred_direction horizontal)
        (preferred_direction_trace_costs 1.0) (against_preferred_direction_trace_costs 2.4))
      (layer_rule B.Cu (active on) (preferred_direction vertical)
        (preferred_direction_trace_costs 1.0) (against_preferred_direction_trace_costs 2.4))
    )
    """
i = s.index("(boundary", s.index("(structure"))
s = s[:i] + ctrl + s[i:]   # after the layer definitions, which the layer rules refer to
open("dynacam.dsn", "w").write(s)
print({c: [n for n in nets if assign.get(n) == c] for c in sorted(set(assign.values()))})
