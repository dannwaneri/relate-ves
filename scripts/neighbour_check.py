"""Why the graph has no neighbour links: how much does depth to basement change
between nearest stations? Run: python scripts/neighbour_check.py"""
import math, os, statistics as st, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from ves.basiri import paper_table1, paper_table2, rst_model, rst_ids
T1, T2 = paper_table1(), paper_table2()
def dist(a, b):
    (lo1, la1, _), (lo2, la2, _) = T1[a], T1[b]
    x = math.radians(lo2 - lo1) * math.cos(math.radians((la1 + la2) / 2)); y = math.radians(la2 - la1)
    return 6371000 * math.hypot(x, y)
ids = [f"VES {i}" for i in range(1, 31)]
nn = {a: sorted((dist(a, b), b) for b in ids if b != a) for a in ids}
print("nearest-neighbour distance m: min %.0f median %.0f max %.0f" % (min(v[0][0] for v in nn.values()), st.median(v[0][0] for v in nn.values()), max(v[0][0] for v in nn.values())))
fdep = {}
for a in ids:
    m = "VES 26A" if a == "VES 26" else a
    rho, th, _ = rst_model(m); fdep[a] = sum(th)
pdep = {a: (T2[a]["depth"][-1] if T2[a]["depth"] else None) for a in ids}
print("station  file_depth printed_depth  nbr(3)_median_file  nbr dists")
for a in ids:
    nb = [b for _, b in nn[a][:3]]; med = st.median(fdep[b] for b in nb)
    flag = ""
    if pdep[a] is not None and abs(pdep[a] - fdep[a]) > 0.5: flag = "<- printed != file"
    print(f"{a:7s} {fdep[a]:7.1f} {str(pdep[a]):>8s} {med:9.1f}   {[round(nn[a][k][0]) for k in range(3)]} {nb} {flag}")
diffs = [abs(fdep[a] - fdep[nn[a][0][1]]) for a in ids]
print("depth difference to nearest station (file models): median %.1f m, max %.1f m" % (st.median(diffs), max(diffs)))
