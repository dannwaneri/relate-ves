// Every station where the printed model (paper) differs from the file it was printed from,
// with the misfit of each against the same field readings. worse_by compares the paper
// with the file rounded to 0.1, as the paper rounds, so rounding alone is not counted.
MATCH (s:Station)-[:HAS_MODEL]->(p:Model {source:'paper'})-[:PRINTED_FROM]->(f:Model)
WITH s, p, f, p.rms_percent - f.rms_if_rounded_like_paper AS worse_by
WHERE p.label <> f.label OR abs(worse_by) > 0.5 OR p.layers <> f.layers
RETURN s.id AS station, p.label AS paper_label, f.label AS file_label,
       p.layers AS paper_layers, f.layers AS file_layers,
       p.rms_percent AS paper_misfit, f.rms_percent AS file_misfit,
       CASE WHEN worse_by > 2 THEN 'paper does not fit the field data'
            WHEN worse_by > 0.5 THEN 'paper fits slightly worse'
            ELSE 'both fit: data cannot tell them apart' END AS verdict
ORDER BY worse_by DESC;
