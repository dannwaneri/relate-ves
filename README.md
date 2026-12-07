# relate-ves (working name)

Checks a published groundwater survey against its own data, with a
[Relate](https://relatedb.ai) graph. Work in progress for the Relate by Neo4j
Hackathon 2026. Started 2026-12-07.

**Live demo (no install): https://dannwaneri.github.io/relate-ves/** — the graph runs
in your browser with Relate compiled to WebAssembly.

## First result

A 2018 paper published 30 vertical electrical soundings (VES) from Basiri,
Ado-Ekiti, Nigeria: the field readings, the authors' WinResist model files,
and a printed table (Table 2) of layer models and curve types.

The printed table should be a copy of the model files. At **7 of 30 stations
it is not**, and at **4 of them the printed model does not fit the field
readings** that the file model fits:

| Station | Printed label | File label | Misfit, printed | Misfit, file | Why |
|---|---|---|---|---|---|
| VES 20 | KH | KQ | 70.6% | 6.2% | basement printed as 364.4 Ωm, file says 36.4 |
| VES 29 | QH | HKH | 75.2% | 14.0% | a layer of the 5-layer file is left out |
| VES 3 | QH | HKH | 52.9% | 7.8% | a layer of the 5-layer file is left out |
| VES 10 | H | H | 14.7% | 9.2% | thickness printed as 19.9 m, file says 29.9 |

At VES 4, 5 and 6 the printed model differs from the file but fits the
readings about as well: the readings cannot tell the two models apart, yet
they carry different curve-type labels.

Separately, 4 printed depths are not the sum of the printed thicknesses
(VES 10, 24, 25, 28); at VES 24 the printed depth to basement is 29.9 m,
the thicknesses add to 25.0 m.

Misfit is RMS on log apparent resistivity, from our own forward model, over
the readings the authors' models used. The paper's values are rounded to 0.1;
the comparison rounds the file models the same way, so rounding alone is not
counted.

Who computes what: Python's forward model turns each layer model into a curve
(the physics). The misfit is then computed **in the graph**:
`queries/misfit_from_readings.cypher` walks from each station to its field
readings and to each model's curve and takes the RMS. It matches the Python
number for all 61 models (largest difference 0.01, from rounding the stored
curves). The demo page uses this query.

Is our calculator right? We checked it against a second program. The El Carrizal
survey (Mexico) ships 6 models made with IPI2Win, and each file records IPI2Win's
own misfit. Our forward model gives nearly the same number for all 6
(ours 0.4–1.3 points higher, likely a slightly different misfit formula; not
confirmed). A model 30% off fails the same check. See
`tests/test_ipi2win_crosscheck.py`.

| Sounding | IPI2Win misfit | Ours |
|---|---|---|
| SEV1 | 4.31% | 5.01% |
| SEV2 | 5.37% | 6.28% |
| SEV3 | 1.58% | 2.15% |
| SEV4 | 6.11% | 6.52% |
| SEV5 | 3.38% | 4.14% |
| SEV6 | 7.09% | 8.34% |

## Run it

```
pip install -r requirements.txt
python -m pytest -q tests          # forward model checks + IPI2Win cross-check
python build_graph.py              # writes graph/basiri.rl (needs the relate CLI) and docs/basiri.cypher
relate query --database graph/basiri.rl --read-only --mode table < queries/paper_vs_file.cypher
relate query --database graph/basiri.rl --read-only --mode table < queries/misfit_from_readings.cypher
```

## Try it in the browser (no install)

`docs/index.html` runs the whole graph inside the page with Relate compiled to
WebAssembly (`@relate/relate-wasm`, vendored in `docs/vendor/`). On load it runs
`docs/basiri.cypher` (the same 1006 statements `build_graph.py` sends to the CLI)
into an in-memory Relate database, then runs the repo's own `queries/*.cypher`
files. It shows the stations where the printed table breaks, one station end to
end (field readings, file model curve, printed model curve, both layer tables),
the depth arithmetic, and a box for your own Cypher.

```
python -m http.server 8765 --directory docs
# open http://localhost:8765
```

## Ask the graph (AI helper)

`agent/ask.py` lets Claude answer questions using only Relate's read-only MCP
tools (`read_cypher`, `get_schema`) on `graph/basiri.rl`. Writes are refused by
the server. Claude must name the models and values its answer rests on, say when
the paper and the file disagree, and say when the data cannot decide. It stops
after 8 tool calls.

```
pip install -r requirements.txt
ant auth login        # or set ANTHROPIC_API_KEY
python -m agent.ask "Can I trust the depth to basement at VES 24?"
```

`.mcp.json` registers the same read-only server for Claude Code or any MCP host.

`eval/` holds 10 fixed questions with answers written down before any run, and
`eval/run_eval.py`, which asks each question twice: once with only the paper's
printed tables, once with only the graph.

### Result (claude-opus-5-5, 2026-12-07, one run per question, no retries)

| | Paper only | With the graph |
|---|---|---|
| Strict score (right warning and right value, rule written before the run) | 2 / 10 | **10 / 10** |
| Warning score (right "ok / problem / uncertain") | 5 / 10 | **10 / 10** |

- With only the paper, Claude found the two depth sums that do not add up
  (VES 24, 25) and the thickness that conflicts with its depth (VES 10), but
  could not say which number is right.
- With only the paper, it called VES 20 (364.4 Ωm, KH) and VES 3 (QH) "ok". Both
  printed models misfit the field readings (70.6% and 52.9%), which only the
  readings can show.
- With the graph, it used 1 to 3 queries per question and named the models and
  misfits behind each answer. Transcripts: `eval/transcripts/`.

Limits: 10 questions, written by us, 6 of them aimed at errors we had already
found, and 2 controls; one run each. The misfit values come from our own
forward model and are stored in the graph, so the graph condition reads
a verdict we computed; the test shows the agent finds and reports it
correctly, not that it computes it.

## Storage mode

- **Single file** (`graph/basiri.rl`, committed) for the CLI, the queries and the
  MCP server. Why: the graph is small (about 400 KB) and fixed once built, so one
  file in the repo lets a judge clone and query it read-only at once, with no
  build step and no server.
- **In memory** in the browser demo. Why: Relate's WebAssembly build keeps the
  graph in the page; it is rebuilt from `docs/basiri.cypher` in under a second
  on each load, and the page never writes anything that needs to be kept.

## What is in the graph

`Station` -[:MEASURED]-> `Reading`; `Station` -[:HAS_MODEL]-> `Model`
(source `file` or `paper`) -[:LAYER]-> `Layer`; a printed model
-[:PRINTED_FROM]-> the file model it copies. Each model carries its curve
type, its predicted curve (`predicted_rho_a`, at the readings the misfit
uses) and its misfit against the field readings. `Model` -[:FROM]-> `Source`
(the paper's Table 2, or the authors' .RST files). The demo page draws this
subgraph for each station.

Tried and dropped: linking each station to its nearest neighbours to test
printed depths against the stations around them. Stations are about 85 m apart
(median), but the basement depth already changes by a median of 6.1 m (up to
20 m) between nearest stations, more than the 5 m gap at VES 24. Neighbours
cannot say which number is right, so the graph does not use them.

## Data

`data/basiri/` holds the paper's data (Aizebeokhai et al., 2018, CC BY 4.0).
See [data/basiri/README.md](data/basiri/README.md).

`data/elcarrizal/` holds 6 VES files from the El Carrizal dataset (Carciumaru,
Ortega, Herrera, 2026, Zenodo, CC BY 4.0), used only for the cross-check above.
See [data/elcarrizal/README.md](data/elcarrizal/README.md).

## AI use

Code in this repository is written with Claude (Anthropic) and reviewed by
the author.

## License

Code: MIT. Data in `data/basiri/`: CC BY 4.0, from its authors.
