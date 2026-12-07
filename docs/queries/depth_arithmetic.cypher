// Printed bottom depths that do not equal the sum of the printed thicknesses.
MATCH (s:Station)-[:HAS_MODEL]->(p:Model {source:'paper'})-[:LAYER]->(l:Layer)
WHERE l.thickness IS NOT NULL
WITH s, p, l ORDER BY l.n
WITH s, p, collect(l.bottom_depth) AS computed
UNWIND range(0, size(computed) - 1) AS k
WITH s, k, p.printed_depths[k] AS printed, computed[k] AS computed
WHERE abs(printed - computed) > 0.15
RETURN s.id AS station, k + 1 AS layer, printed AS printed_depth_m, computed AS sum_of_thicknesses_m;
