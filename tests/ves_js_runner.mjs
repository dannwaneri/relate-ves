// Reads [{ab2, rho, thick, obs}] as JSON on stdin; prints [{curve, rms}] using docs/ves.js.
import { curve, rmsLogPercent } from "../docs/ves.js";
let s = ""; process.stdin.on("data", d => s += d).on("end", () => {
  const out = JSON.parse(s).map(c => { const p = curve(c.ab2, c.rho, c.thick); return { curve: p, rms: c.obs ? rmsLogPercent(c.obs, p) : null }; });
  process.stdout.write(JSON.stringify(out));
});
