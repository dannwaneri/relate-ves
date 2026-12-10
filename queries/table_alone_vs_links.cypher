// What can you find with the printed table alone, and what only by following the links?
// Table alone: the only check a reader can make with Table 2 by itself is whether each printed
// depth equals the sum of the printed thicknesses (the same rule as depth_arithmetic.cypher).
// Following the links: printed model -[:PRINTED_FROM]-> authors' file, and both models against
// the station's field readings (the same rule as paper_vs_file.cypher: worse than the file by > 2 points).
MATCH (s:Station)-[:HAS_MODEL]->(p:Model {source:'paper'})-[:PRINTED_FROM]->(f:Model)
OPTIONAL MATCH (p)-[:LAYER]->(l:Layer)
WITH s, p, f, l ORDER BY l.n
WITH s, p, f, [x IN collect(l) WHERE x.thickness IS NOT NULL | x.bottom_depth] AS computed
WITH s, p, f,
     any(k IN range(0, size(computed) - 1) WHERE abs(p.printed_depths[k] - computed[k]) > 0.15) AS table_alone,
     p.rms_percent - f.rms_if_rounded_like_paper > 2 AS links
WHERE table_alone OR links
RETURN s.id AS station,
       CASE WHEN table_alone THEN 'depths do not add up' ELSE '-' END AS table_alone,
       CASE WHEN links THEN 'paper does not fit the field data' ELSE '-' END AS following_the_links,
       p.rms_percent AS paper_misfit, f.rms_percent AS file_misfit
ORDER BY toInteger(substring(s.id, 4));
