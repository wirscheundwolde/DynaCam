"""Assign netclasses (from dynacam.kicad_pro patterns) and export DSN for Freerouting."""
import pcbnew, json
b = pcbnew.LoadBoard("dynacam.kicad_pcb")
pro = json.load(open("dynacam.kicad_pro"))["net_settings"]
ns = b.GetDesignSettings().m_NetSettings
for c in pro["classes"]:
    nc = ns.GetDefaultNetclass() if c["name"] == "Default" else pcbnew.NETCLASS(c["name"])
    nc.SetTrackWidth(pcbnew.FromMM(c["track_width"])); nc.SetClearance(pcbnew.FromMM(c["clearance"]))
    nc.SetViaDiameter(pcbnew.FromMM(c["via_diameter"])); nc.SetViaDrill(pcbnew.FromMM(c["via_drill"]))
    if c["name"] != "Default":
        ns.SetNetclass(c["name"], nc)
for pa in pro["netclass_patterns"]:
    ns.SetNetclassPatternAssignment(pa["pattern"], pa["netclass"])
ns.ClearAllCaches(); ns.RecomputeEffectiveNetclasses()
b.SynchronizeNetsAndNetClasses(False)
for fp in b.GetFootprints():
    if fp.GetReference() == "J2":
        for p in fp.Pads(): p.SetLocalClearance(None)
b.Save("dynacam.kicad_pcb")
print(pcbnew.ExportSpecctraDSN(b, "dynacam.dsn"))
