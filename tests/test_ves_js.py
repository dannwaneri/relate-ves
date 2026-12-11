"""docs/ves.js (the browser forward model) must match ves/forward.py on every Basiri model.

Skipped when node is not on PATH.
"""
import json, os, shutil, subprocess
import numpy as np
import pytest

from ves.basiri import readings, rst_model, rst_ids, paper_table2
from ves.forward import curve, rms_log_percent, two_layer_image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.path.join(ROOT, "tests", "ves_js_runner.mjs")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not on PATH")


def js(cases):
    out = subprocess.run(["node", RUNNER], input=json.dumps(cases), capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def basiri_cases():
    T2 = paper_table2()
    cases = []
    for i in range(1, 31):
        sid = f"VES {i}"
        obs = readings(sid)
        used = rst_model(rst_ids(sid)[0])[2]
        S = [s for s, _ in obs if s in used]
        R = [r for s, r in obs if s in used]
        for mid in rst_ids(sid):
            rho, th, _ = rst_model(mid)
            cases.append({"id": mid + " (file)", "ab2": S, "obs": R, "rho": list(rho), "thick": list(th)})
        cases.append({"id": sid + " (paper)", "ab2": S, "obs": R, "rho": T2[sid]["rho"], "thick": T2[sid]["thick"]})
    return cases


def test_all_basiri_models_match_python():
    cases = basiri_cases()
    assert len(cases) == 61
    got = js(cases)
    worst_curve, worst_rms = 0.0, 0.0
    for c, g in zip(cases, got):
        py = curve(c["ab2"], c["rho"], c["thick"])
        worst_curve = max(worst_curve, float(np.max(np.abs(np.array(g["curve"]) / py - 1))))
        worst_rms = max(worst_rms, abs(g["rms"] - rms_log_percent(c["obs"], py)))
    print(f"worst curve difference {worst_curve:.2e}, worst misfit difference {worst_rms:.4f} points")
    assert worst_curve < 1e-4
    assert worst_rms < 0.01


def test_js_matches_two_layer_exact_solution():
    ab2 = [1, 1.8, 3.2, 5.5, 10, 18, 32, 55, 100, 130]
    for r1, r2, h in [(100, 10, 5), (20, 500, 3), (300, 30, 1.2), (10, 1000, 8)]:
        g = js([{"ab2": ab2, "rho": [r1, r2], "thick": [h]}])[0]["curve"]
        ref = [two_layer_image(s, r1, r2, h) for s in ab2]
        assert np.allclose(g, ref, rtol=1e-4)
