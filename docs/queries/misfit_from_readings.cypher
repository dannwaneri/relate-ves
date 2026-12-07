// Recompute every model's misfit inside the graph: walk Station -> Reading (field data)
// and Station -> Model (its predicted curve), pair them up, and take the RMS on log10.
// Python's forward model gives the curve; the misfit itself is computed here.
MATCH (s:Station)-[:MEASURED]->(r:Reading)
WHERE r.used_by_file_models
WITH s, r ORDER BY r.i
WITH s, collect(r.rho_a) AS obs
MATCH (s)-[:HAS_MODEL]->(m:Model)
WITH s, m, obs, m.predicted_rho_a AS pred
WITH s, m, size(obs) AS n,
     reduce(acc = 0.0, k IN range(0, size(obs) - 1) | acc + (log10(obs[k]) - log10(pred[k]))^2) AS ss
RETURN s.id AS station, m.id AS model, n AS readings,
       round(sqrt(ss / n) * 100 * 2.302585093, 2) AS misfit_from_graph,
       m.rms_percent AS misfit_from_python
ORDER BY misfit_from_graph DESC;
