// The full trail for one station: readings -> file model -> printed model.
MATCH (s:Station {id:$station})-[:HAS_MODEL]->(m:Model)-[:LAYER]->(l:Layer)
OPTIONAL MATCH (m)-[:PRINTED_FROM]->(f:Model)
WITH s, m, f, l ORDER BY l.n
RETURN m.id AS model, m.source AS source, m.label AS label, m.rms_percent AS misfit,
       f.id AS printed_from, collect(round(l.rho, 1)) AS rho, collect(l.thickness) AS thickness;
