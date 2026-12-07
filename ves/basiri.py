"""Read the Basiri data: field readings (.DAT), WinResist models (.RST), paper Table 2."""
import os, re

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "basiri")


def readings(sid):
    rows = open(os.path.join(DATA, "ves", f"{sid}.DAT")).read().splitlines()[1:]
    return [tuple(map(float, r.split())) for r in rows if r.strip()]


def rst_model(mid):
    """Return (rho, thick, ab2_used) from a WinResist .RST file."""
    L = open(os.path.join(DATA, "ves", f"{mid}.RST")).read().splitlines()
    n = int(L[2])
    v = [float(L[4 + k].split()[0]) for k in range(2 * n - 1)]
    used = sorted({float(l.split()[0]) for l in L[4 + 2 * n:] if len(l.split()) == 5})
    return v[n - 1:], v[:n - 1], used


def rst_ids(sid):
    return [m for m in (sid, sid + "A") if os.path.exists(os.path.join(DATA, "ves", f"{m}.RST"))]


def _num(x):
    try:
        return float(x)
    except ValueError:
        return None


def paper_table2():
    """Table 2 of the paper: {station: {rho, thick, depth, label}}."""
    out = {}
    for line in open(os.path.join(DATA, "paper_tables.txt"), encoding="utf-8"):
        c = [x.strip() for x in line.split("|")]
        if not (re.fullmatch(r"VES \d+", c[0]) and len(c) > 10):
            continue
        rho, th, dep = [], [], []
        for k in range(3):
            r, t, d = c[1 + 3 * k: 4 + 3 * k]
            if _num(r) is not None:
                rho.append(_num(r))
                if _num(t) is not None:
                    th.append(_num(t)); dep.append(_num(d))
        if _num(c[10]) is not None:
            rho.append(_num(c[10]))
        out[c[0]] = dict(rho=rho, thick=th, depth=dep, label=c[-1])
    return out


def paper_table1():
    """Table 1: {station: (lon, lat, elevation)}."""
    rows = [l.split("|") for l in open(os.path.join(DATA, "paper_tables.txt"), encoding="utf-8")]
    out, i = {}, 0
    while i < len(rows):
        r = [x.strip() for x in rows[i]]
        if r[0] == "VES" and len(rows) > i + 3 and rows[i + 1][0].strip() == "Easting":
            e, n, z = ([x.strip() for x in rows[i + k]] for k in (1, 2, 3))
            for j, name in enumerate(r[1:], 1):
                out["VES " + name[3:]] = (float(e[j]), float(n[j]), float(z[j]))
            i += 4
        else:
            i += 1
    return out


def label(rho):
    out = ""
    for a, b, c in zip(rho, rho[1:], rho[2:]):
        out += "H" if a > b < c else "K" if a < b > c else "A" if a < b < c else "Q" if a > b > c else "?"
    return out
