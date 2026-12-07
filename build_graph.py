"""Build graph/basiri.rl: stations, field readings, file models, paper models, misfit.

Run: python build_graph.py   (needs the relate CLI on PATH)
"""
import json, os, subprocess, sys
from ves.basiri import readings, rst_model, rst_ids, paper_table2, paper_table1, label
from ves.forward import curve, rms_log_percent

OUT = os.path.join("graph", "basiri.rl")


def q(x):
    return json.dumps(x)


def model_stmt(sid, mid, source, rho, thick, rms, extra=""):
    depth, d = [], 0.0
    for h in thick:
        d += h; depth.append(round(d, 2))
    s = [f"MATCH (s:Station {{id:{q(sid)}}}) CREATE (s)-[:HAS_MODEL]->(:Model {{id:{q(mid)}, source:{q(source)}, "
         f"layers:{len(rho)}, label:{q(label(rho))}, rms_percent:{round(rms, 2)}{extra}}});"]
    for k, r in enumerate(rho):
        t = f", thickness:{thick[k]}, bottom_depth:{depth[k]}" if k < len(thick) else ", half_space:true"
        s.append(f"MATCH (m:Model {{id:{q(mid)}}}) CREATE (m)-[:LAYER]->(:Layer {{n:{k + 1}, rho:{r}{t}}});")
    return s


def main():
    T2, T1 = paper_table2(), paper_table1()
    st = ["CREATE INDEX station_id IF NOT EXISTS FOR (s:Station) ON (s.id);",
          "CREATE INDEX model_id IF NOT EXISTS FOR (m:Model) ON (m.id);",
          "CREATE (:Source {id:'paper', title:'Aizebeokhai et al. 2018, Data in Brief 19, Table 2', doi:'10.1016/j.dib.2018.05.091'}),"
          " (:Source {id:'file', title:'WinResist .RST files, supplementary mmc3.zip'});"]
    for i in range(1, 31):
        sid = f"VES {i}"
        lon, lat, z = T1[sid]
        st.append(f"CREATE (:Station {{id:{q(sid)}, lon:{lon}, lat:{lat}, elevation_m:{z}}});")
        obs = readings(sid)
        used = rst_model(rst_ids(sid)[0])[2]
        for k, (s, r) in enumerate(obs):
            st.append(f"MATCH (s:Station {{id:{q(sid)}}}) CREATE (s)-[:MEASURED]->(:Reading {{i:{k}, ab2:{s}, rho_a:{r}, used_by_file_models:{str(s in used).lower()}}});")
        S = [s for s, _ in obs if s in used]
        R = [r for s, r in obs if s in used]
        for mid in rst_ids(sid):
            rho, th, _ = rst_model(mid)
            rounded = rms_log_percent(R, curve(S, [round(x, 1) for x in rho], [round(x, 1) for x in th]))
            st += model_stmt(sid, mid + " (file)", "file", rho, th, rms_log_percent(R, curve(S, rho, th)),
                             f", rms_if_rounded_like_paper:{round(rounded, 2)}")
            st.append(f"MATCH (m:Model {{id:{q(mid + ' (file)')}}}), (src:Source {{id:'file'}}) CREATE (m)-[:FROM]->(src);")
        p = T2[sid]
        pid = sid + " (paper)"
        st += model_stmt(sid, pid, "paper", p["rho"], p["thick"], rms_log_percent(R, curve(S, p["rho"], p["thick"])),
                         f", printed_label:{q(p['label'])}, printed_depths:{p['depth']}")
        st.append(f"MATCH (m:Model {{id:{q(pid)}}}), (src:Source {{id:'paper'}}) CREATE (m)-[:FROM]->(src);")
        copied = "VES 26A (file)" if sid == "VES 26" else sid + " (file)"
        st.append(f"MATCH (p:Model {{id:{q(pid)}}}), (f:Model {{id:{q(copied)}}}) CREATE (p)-[:PRINTED_FROM]->(f);")
    os.makedirs("graph", exist_ok=True)
    if os.path.exists(OUT):
        os.remove(OUT)
    res = subprocess.run(["relate", "query", "--database", OUT, "--mode", "table"],
                         input="\n".join(st) + "\n", text=True, capture_output=True)
    if res.returncode:
        sys.exit(res.stderr[-2000:])
    print(f"wrote {OUT}: {len(st)} statements")


if __name__ == "__main__":
    main()
