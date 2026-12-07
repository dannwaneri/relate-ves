"""1D layered-earth forward model for a Schlumberger sounding (MN -> 0).

rho_a(s) = rho1 + s^2 * integral_0^inf (T(lam) - rho1) * J1(lam*s) * lam d lam

T is the resistivity transform from the Pekeris recurrence. The integral is
summed between zeros of J1 with scipy.quad. No AI, no fitting: layers in,
apparent resistivity out.
"""
import numpy as np
from scipy import integrate, special


def transform(lam, rho, thick):
    """Resistivity transform T(lam) for layers rho (n) and thick (n-1)."""
    t = rho[-1]
    for r, h in zip(reversed(rho[:-1]), reversed(thick)):
        th = np.tanh(lam * h)
        t = (t + r * th) / (1.0 + t * th / r)
    return t


def apparent_resistivity(ab2, rho, thick, zeros=None):
    """Schlumberger apparent resistivity at half-spacing ab2 (m)."""
    rho = [float(x) for x in rho]
    thick = [float(x) for x in thick]
    if len(thick) != len(rho) - 1:
        raise ValueError("need len(thick) == len(rho) - 1")
    if any(r <= 0 for r in rho) or any(h <= 0 for h in thick):
        raise ValueError("resistivity and thickness must be > 0")
    if len(rho) == 1:
        return rho[0]
    s = float(ab2)
    r1 = rho[0]

    def f(lam):
        return (transform(lam, rho, thick) - r1) * special.j1(lam * s) * lam

    # The kernel decays like exp(-2*lam*h1); integrate until it is negligible.
    lam_max = 40.0 / thick[0]
    if zeros is None:
        zeros = special.jn_zeros(1, 4000)
    edges = [0.0] + [z / s for z in zeros if z / s < lam_max] + [lam_max]
    total = 0.0
    for a, b in zip(edges, edges[1:]):
        total += integrate.quad(f, a, b, limit=200, epsabs=1e-12, epsrel=1e-10)[0]
    return r1 + s * s * total


def curve(ab2_list, rho, thick):
    z = special.jn_zeros(1, 4000)
    return [apparent_resistivity(s, rho, thick, z) for s in ab2_list]


def two_layer_image(ab2, rho1, rho2, h, terms=5000):
    """Independent check: exact image-series solution for two layers."""
    k = (rho2 - rho1) / (rho2 + rho1)
    n = np.arange(1, terms + 1)
    s = float(ab2)
    return rho1 * (1 + 2 * np.sum(k ** n * s ** 3 / (s * s + (2 * n * h) ** 2) ** 1.5))


def rms_log_percent(observed, predicted):
    """RMS misfit in percent, on log10 values (common in VES software)."""
    o = np.log10(np.asarray(observed, float))
    p = np.log10(np.asarray(predicted, float))
    return float(np.sqrt(np.mean((o - p) ** 2)) * 100 * np.log(10))
