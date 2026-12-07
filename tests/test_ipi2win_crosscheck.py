"""Cross-check our forward model against a second program.

El Carrizal (Mexico) models were made with IPI2Win, which writes its own misfit
into each .res file. If our calculator is right, putting the same model through
it should give nearly the same misfit. Data: Zenodo 20247980, CC BY 4.0.
"""
import os, pytest
from ves.forward import curve, rms_log_percent

D = os.path.join(os.path.dirname(__file__), "..", "data", "elcarrizal")


def load(k):
    obs = [tuple(map(float, l.split())) for l in open(os.path.join(D, f"SEV{k}.txt")) if l.strip()]
    L = open(os.path.join(D, f"SEV{k}.res")).read().splitlines()
    n, err = int(L[4].split()[0]), float(L[4].split()[1])
    rho = [float(x) for x in L[5].split()[:n]]
    thick = [float(x) for x in L[6].split()[:n - 1]]
    return [a for a, _ in obs], [r for _, r in obs], rho, thick, err


@pytest.mark.parametrize("k", range(1, 7))
def test_misfit_matches_ipi2win(k):
    ab2, obs, rho, thick, ipi2win = load(k)
    ours = rms_log_percent(obs, curve(ab2, rho, thick))
    # measured 2026-12-07: ours is 0.4-1.3 points above IPI2Win's own number
    assert abs(ours - ipi2win) <= 1.5, (ours, ipi2win)


@pytest.mark.parametrize("k", range(1, 7))
def test_wrong_model_does_not_match(k):
    # control: a model 30% off in every resistivity must not pass the same check
    ab2, obs, rho, thick, ipi2win = load(k)
    ours = rms_log_percent(obs, curve(ab2, [r * 1.3 for r in rho], thick))
    assert ours - ipi2win > 1.5, (ours, ipi2win)
