"""BOM + cost estimate (LCSC/JLCPCB prices via jlcsearch) for N boards; also writes JLCPCB BOM/CPL csv."""
import json, urllib.request, collections, csv, sys
import design, os
_bp = {}
_bpf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jlc_basic_preferred.csv")
if os.path.exists(_bpf):
    for r in csv.DictReader(open(_bpf)):
        _bp["C" + r["lcsc"]] = "basic" if r["basic"] == "1" else "preferred"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
groups = collections.OrderedDict()
hand = [p for p in design.P if p.get("hand") or p.get("dnp")]
for p in design.P:
    if p.get("hand") or p.get("dnp"):
        continue
    k = (p["lcsc"], p["val"], p["fp"])
    groups.setdefault(k, []).append(p["ref"])
cache = {}
def info(c):
    if c not in cache:
        u = "https://jlcsearch.tscircuit.com/components/list.json?search=" + c
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "curl/8"}), timeout=30))["components"]
            cache[c] = next((x for x in d if "C%d" % x["lcsc"] == c), None)
        except Exception as e:
            print("lookup failed", c, e); cache[c] = None
    return cache[c]
def price(pr, qty):
    best = None
    for tier in pr.split(","):
        rng, v = tier.split(":"); lo = int(rng.split("-")[0])
        if qty >= lo: best = float(v)
    return best or float(pr.split(",")[0].split(":")[1])
rows, total, ext = [], 0, set()
for (lc, val, fp), refs in groups.items():
    if not lc:
        rows.append((",".join(refs), val, fp, "", "-", 0, 0, "")); continue
    i = info(lc); qty = len(refs) * N
    if not i:
        rows.append((",".join(refs), val, fp, lc, "NOT FOUND", 0, 0, "")); continue
    # JLC minimums: basic parts billed in reels-of-ish min qty; approximate with max(qty, 20) for passives
    up = price(i["price"], qty); cost = up * qty
    basic = _bp.get(lc, "extended")
    if basic == "extended": ext.add(lc)
    total += cost
    rows.append((",".join(refs), val, fp.split(":")[1], lc, i["mfr"], up, cost, basic))
w = csv.writer(open("bom_jlc.csv", "w")); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
for r in rows:
    if r[3]: w.writerow([r[1], r[0], r[2], r[3]])
for r in sorted(rows, key=lambda r: -r[6]):
    print("%-28s %-22s %-10s %-24s $%7.4f  $%6.2f %s" % (r[0][:28], r[1][:22], r[3], str(r[4])[:24], r[5], r[6], r[7]))
for p in hand:
    print("not assembled by JLC: %-5s %s%s" % (p["ref"], p["val"], " (DNP)" if p.get("dnp") else ""))
pref = sum(1 for c in ext if cache.get(c) and cache[c].get("is_preferred"))
print("\nparts for %d boards: $%.2f  (= $%.2f/board); unique extended parts: %d" % (N, total, total / N, len(ext)))
