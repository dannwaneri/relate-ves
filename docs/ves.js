// 1D layered-earth forward model for a Schlumberger sounding (MN -> 0), in the browser.
// A port of ves/forward.py:
//   rho_a(s) = rho1 + s^2 * integral_0^inf (T(lam) - rho1) * J1(lam*s) * lam d lam
// T is the resistivity transform (Pekeris recurrence). The integral is summed between
// zeros of J1 with Gauss-Legendre rules. No AI, no fitting: layers in, apparent resistivity out.
// tests/test_ves_js.py checks this file against the Python model on all 61 Basiri models.

// J1(x): rational approximations (Numerical Recipes, bessj1), |error| ~ 1e-8.
export function j1(x) {
  const ax = Math.abs(x);
  if (ax < 8.0) {
    const y = x * x;
    const a = x * (72362614232.0 + y * (-7895059235.0 + y * (242396853.1 + y * (-2972611.439 + y * (15704.48260 + y * (-30.16036606))))));
    const b = 144725228442.0 + y * (2300535178.0 + y * (18583304.74 + y * (99447.43394 + y * (376.9991397 + y * 1.0))));
    return a / b;
  }
  const z = 8.0 / ax, y = z * z, xx = ax - 2.356194491;
  const a = 1.0 + y * (0.183105e-2 + y * (-0.3516396496e-4 + y * (0.2457520174e-5 + y * (-0.240337019e-6))));
  const b = 0.04687499995 + y * (-0.2002690873e-3 + y * (0.8449199096e-5 + y * (-0.88228987e-6 + y * 0.105787412e-6)));
  const r = Math.sqrt(0.636619772 / ax) * (Math.cos(xx) * a - z * Math.sin(xx) * b);
  return x < 0 ? -r : r;
}

// Positive zeros of J1: McMahon's first guess, then Newton steps (J1' = J0 - J1/x).
function j0(x) {
  const ax = Math.abs(x);
  if (ax < 8.0) {
    const y = x * x;
    const a = 57568490574.0 + y * (-13362590354.0 + y * (651619640.7 + y * (-11214424.18 + y * (77392.33017 + y * (-184.9052456)))));
    const b = 57568490411.0 + y * (1029532985.0 + y * (9494680.718 + y * (59272.64853 + y * (267.8532712 + y * 1.0))));
    return a / b;
  }
  const z = 8.0 / ax, y = z * z, xx = ax - 0.785398164;
  const a = 1.0 + y * (-0.1098628627e-2 + y * (0.2734510407e-4 + y * (-0.2073370639e-5 + y * 0.2093887211e-6)));
  const b = -0.1562499995e-1 + y * (0.1430488765e-3 + y * (-0.6911147651e-5 + y * (0.7621095161e-6 - y * 0.934935152e-7)));
  return Math.sqrt(0.636619772 / ax) * (Math.cos(xx) * a - z * Math.sin(xx) * b);
}
const ZEROS = (() => {
  const z = [];
  for (let k = 1; k <= 4000; k++) {
    const beta = (k + 0.25) * Math.PI;
    let x = beta - 3 / (8 * beta);
    for (let i = 0; i < 6; i++) x -= j1(x) / (j0(x) - j1(x) / x);
    z.push(x);
  }
  return z;
})();

// 20-point Gauss-Legendre nodes and weights on [-1, 1].
const GL = (() => {
  const n = 20, xs = [], ws = [];
  for (let i = 1; i <= n; i++) {
    let x = Math.cos(Math.PI * (i - 0.25) / (n + 0.5)), dp = 0;
    for (let it = 0; it < 50; it++) {
      let p0 = 1, p1 = x;
      for (let k = 2; k <= n; k++) { const p2 = ((2 * k - 1) * x * p1 - (k - 1) * p0) / k; p0 = p1; p1 = p2; }
      dp = n * (x * p1 - p0) / (x * x - 1);
      const dx = p1 / dp; x -= dx;
      if (Math.abs(dx) < 1e-15) break;
    }
    xs.push(x); ws.push(2 / ((1 - x * x) * dp * dp));
  }
  return { xs, ws };
})();

export function transform(lam, rho, thick) {
  let t = rho[rho.length - 1];
  for (let i = rho.length - 2; i >= 0; i--) {
    const th = Math.tanh(lam * thick[i]);
    t = (t + rho[i] * th) / (1.0 + t * th / rho[i]);
  }
  return t;
}

function gauss(f, a, b) {
  const m = (a + b) / 2, h = (b - a) / 2;
  let s = 0;
  for (let i = 0; i < GL.xs.length; i++) s += GL.ws[i] * f(m + h * GL.xs[i]);
  return s * h;
}

export function apparentResistivity(ab2, rho, thick) {
  rho = rho.map(Number); thick = thick.map(Number);
  if (thick.length !== rho.length - 1) throw new Error("need one thickness fewer than resistivities");
  if (rho.some(r => !(r > 0)) || thick.some(h => !(h > 0))) throw new Error("resistivity and thickness must be > 0");
  if (rho.length === 1) return rho[0];
  const s = Number(ab2), r1 = rho[0];
  const f = lam => (transform(lam, rho, thick) - r1) * j1(lam * s) * lam;
  const lamMax = 40.0 / thick[0];
  const edges = [0];
  for (const z of ZEROS) { if (z / s < lamMax) edges.push(z / s); else break; }
  edges.push(lamMax);
  const step = Math.PI / s;  // past the last listed zero, keep pieces about half a period long
  let total = 0;
  for (let i = 0; i < edges.length - 1; i++) {
    const a = edges[i], b = edges[i + 1], n = Math.max(1, Math.ceil((b - a) / step));
    for (let k = 0; k < n; k++) total += gauss(f, a + (b - a) * k / n, a + (b - a) * (k + 1) / n);
  }
  return r1 + s * s * total;
}

export const curve = (ab2List, rho, thick) => ab2List.map(s => apparentResistivity(s, rho, thick));

export function rmsLogPercent(observed, predicted) {
  let ss = 0;
  for (let i = 0; i < observed.length; i++) ss += (Math.log10(observed[i]) - Math.log10(predicted[i])) ** 2;
  return Math.sqrt(ss / observed.length) * 100 * Math.LN10;
}
