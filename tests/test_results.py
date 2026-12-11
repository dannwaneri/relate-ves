"""The headline results, checked against the committed graph with the relate CLI.

These run the same queries/*.cypher files as the README, the demo page and the MCP server.
Skipped when the relate CLI is not on PATH.
"""
import json, os, shutil, subprocess
import pytest

from ves.basiri import readings, rst_model, rst_ids
from ves.forward import curve, rms_log_percent

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "graph", "basiri.rl")
pytestmark = pytest.mark.skipif(shutil.which("relate") is None, reason="relate CLI not on PATH")


def run(query=None, file=None):
    text = open(os.path.join(ROOT, "queries", file), encoding="utf-8").read() if file else query
    out = subprocess.run(["relate", "query", "--database", DB, "--read-only", "--mode", "json"],
                         input=text, capture_output=True, text=True, check=True).stdout
    return json.loads(out.strip().splitlines()[-1])["data"]


def test_graph_shape():
    rows = run("MATCH (s:Station) WITH count(s) AS stations "
               "MATCH (r:Reading) WITH stations, count(r) AS readings "
               "MATCH (m:Model) RETURN stations, readings, count(m) AS models;")
    assert rows == [{"stations": 30, "readings": 588, "models": 61}]


def test_seven_differ_four_do_not_fit():
    rows = run(file="paper_vs_file.cypher")
    assert len(rows) == 7
    bad = sorted(r["station"] for r in rows if r["verdict"] == "paper does not fit the field data")
    assert bad == ["VES 10", "VES 20", "VES 29", "VES 3"]
    undecided = sorted(r["station"] for r in rows if r["verdict"].startswith("both fit"))
    assert undecided == ["VES 4", "VES 6"]


def test_ves20_decimal_point():
    rows = run("MATCH (:Station {id:'VES 20'})-[:HAS_MODEL]->(m:Model)-[:LAYER]->(l:Layer {n:4}) "
               "RETURN m.source AS source, l.rho AS rho, m.rms_percent AS misfit ORDER BY source;")
    got = [(r["source"], round(r["rho"], 2), r["misfit"]) for r in rows]
    assert got == [("file", 36.44, 6.22), ("paper", 364.4, 70.55)]  # file stores 36.437


def test_table_alone_finds_one_of_four_links_find_four():
    rows = run(file="table_alone_vs_links.cypher")
    links = {r["station"] for r in rows if r["following_the_links"] != "-"}
    table = {r["station"] for r in rows if r["table_alone"] != "-"}
    assert links == {"VES 3", "VES 10", "VES 20", "VES 29"}
    assert table == {"VES 10", "VES 24", "VES 25", "VES 28"}
    assert links & table == {"VES 10"}


def test_depth_arithmetic():
    rows = run(file="depth_arithmetic.cypher")
    assert sorted((r["station"], r["layer"]) for r in rows) == [
        ("VES 10", 2), ("VES 24", 3), ("VES 25", 3), ("VES 28", 2), ("VES 28", 3)]


def test_cypher_misfit_matches_python():
    # misfit computed in Relate from the graph's own readings and curves, against a fresh Python run
    all_rows = run(file="misfit_from_readings.cypher")
    assert len(all_rows) == 61
    assert all(abs(r["misfit_from_graph"] - r["misfit_from_python"]) <= 0.011 for r in all_rows)  # curves stored to 2 decimals
    rows = {r["model"]: r["misfit_from_graph"] for r in all_rows}
    for sid in ["VES 3", "VES 20", "VES 29"]:
        obs = readings(sid)
        used = rst_model(rst_ids(sid)[0])[2]
        S = [s for s, _ in obs if s in used]
        R = [r for s, r in obs if s in used]
        rho, th, _ = rst_model(rst_ids(sid)[0])
        py = rms_log_percent(R, curve(S, rho, th))
        assert abs(rows[rst_ids(sid)[0] + " (file)"] - py) < 0.01
