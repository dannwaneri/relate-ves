# relate-ves

A published groundwater survey, checked against its own data with a
[Relate](https://relatedb.ai) graph.

**Live demo (no install): https://dannwaneri.github.io/relate-ves/** — the graph
runs in your browser with Relate compiled to WebAssembly.

**Video (2 min): https://youtu.be/-p2-tp-tCwI**

[![The top of the live demo: 4 of 30 printed models do not fit the field data. At VES 20 the paper prints 364.4 ohm-m where the authors' file has 36.44; misfit 70.55% against 6.22%.](docs/img/hero.png)](https://dannwaneri.github.io/relate-ves/)

A 2018 data paper published 30 vertical electrical soundings (VES) from Basiri,
Ado-Ekiti, Nigeria: the field readings, the authors' model files, and a printed
table of layer models (Table 2). The printed table should be a copy of the
files. The graph links each printed model to the file it came from and to the
field readings, and checks every link.

**Result: at 7 of 30 stations the printed model differs from the authors' own
file. At 4 of them the printed model does not fit the field readings.**

| Station | Printed curve type | File curve type | Misfit, printed | Misfit, file | Why |
|---|---|---|---|---|---|
| VES 20 | KH | KQ | 70.6% | 6.2% | last layer printed as 364.4 Ω·m; the file says 36.44 |
| VES 29 | QH | HKH | 75.2% | 14.0% | the paper prints 4 layers of a 5-layer file model |
| VES 3 | QH | HKH | 52.9% | 7.8% | the paper prints 4 layers of a 5-layer file model |
| VES 10 | H | H | 14.7% | 9.2% | layer 2 printed as 19.9 m thick; the file says 29.87 |

At VES 4, 5 and 6 the printed model differs from the file but fits the
readings about as well; the page says the data cannot decide between them.
Separately, 4 printed depths are not the sum of the printed thicknesses
(VES 10, 24, 25, 28). At VES 24 the printed depth to basement is 29.9 m; the
thicknesses add to 25.0 m and the file gives 24.94 m.

Misfit is the RMS difference between a model's predicted curve and the field
readings, on a log scale, in percent. The paper rounds to 0.1, so the file
models are rounded the same way before comparing; rounding alone is never
counted.

## For judges (about 3 minutes)

1. **Open the [live demo](https://dannwaneri.github.io/relate-ves/).** The headline
   is counted by the graph when the page loads. Section 2 opens on VES 20:
   field readings, both model curves, both layer tables, and the station's
   graph with the broken printed layer in red.
2. **Check a sounding of your own** on [check.html](https://dannwaneri.github.io/relate-ves/check.html).
   Paste field readings and a printed model (and, if you have it, the model
   file). The page builds a small Relate graph in the browser and runs the same
   three Cypher checks. Two Basiri examples are one click away.
3. **Run it from a clean clone** (Python 3, tested on 3.14; no Relate install
   needed for this step):

   ```
   git clone https://github.com/dannwaneri/relate-ves && cd relate-ves
   pip install -r requirements.txt
   python -m pytest -q tests
   python -m http.server 8765 --directory docs   # then open http://localhost:8765
   ```

   The 27 tests check the forward model against exact two-layer solutions and
   against a second program (IPI2Win, below), check that the browser model
   (`docs/ves.js`) gives the same curves as the Python one on all 61 models, and
   check every headline number against the committed graph (these last ones
   need the relate CLI and are skipped without it).
4. **Query the committed store** with the [Relate CLI](https://relatedb.ai/docs/get-started/install/):

   ```
   relate query --database graph/basiri.rl --read-only --mode table < queries/paper_vs_file.cypher
   ```

5. **Point an agent at it.** `.mcp.json` starts Relate's read-only MCP server
   on the same file. `python -m agent.ask "Can I trust the depth to basement at VES 24?"`
   runs our helper (needs an Anthropic API key).

### Judging criteria at a glance

| Criterion | Where to look |
|---|---|
| Relate and connected context (30) | [How it uses Relate](#how-it-uses-relate): what Relate does and what Python does, where Relate runs, the Relate features used, and [Could a table do this?](#could-a-table-do-this): the printed table alone finds 1 of the 4 bad models, following the links finds 4 of 4 |
| Functionality and completeness (25) | The [live demo](https://dannwaneri.github.io/relate-ves/); [For judges](#for-judges-about-3-minutes) steps 2–4; [Is the checker right?](#is-the-checker-right) |
| Usefulness (20) | [Use case](#use-case), and the [AI helper result](#result): with only the printed paper Claude scored 2/10, with the graph 10/10 |
| Documentation and reproducibility (15) | [For judges](#for-judges-about-3-minutes), [Run it](#run-it), [Data](#data). Each number in this README has a query, test or script behind it. |
| Creativity (10) | A graph used to audit a published scientific data table against the raw data behind it, link by link |

## Use case

Data papers such as this one exist so others can reuse the data. A reader who
takes the printed table, for a groundwater study, a map of depth to basement, or
a comparison with other surveys, has no easy way to see that a printed row no
longer matches the authors' own model or the readings it came from. At VES 20
the printed table gives a basement ten times more resistive than the file and a
different curve type; at VES 3 and 29 it drops a layer.

relate-ves is for that reader, and for reviewers and editors of data papers.
It keeps the chain *field readings → authors' model → printed model* as a graph,
so every printed number can be traced back and tested. Where the data cannot
decide (VES 4, 5, 6), it says so instead of picking a side.

It is not tied to this one survey. [check.html](https://dannwaneri.github.io/relate-ves/check.html)
takes any Schlumberger sounding: paste the readings, the printed model and,
if you have it, the model file. It builds the same graph shape for that one
station and runs the same three queries (misfit from the readings, printed vs
file, depth sums). It checks a model; it does not invert one.

## How it uses Relate

**Storage mode**

- **Single file**, `graph/basiri.rl` (about 400 KB, committed), for the CLI, the
  queries and the MCP server. Why: the graph is small and fixed once built, so
  one file in the repo lets a judge clone it and query it read-only at once,
  with no build step and no server.
- **In memory** in the browser demo. Why: Relate's WebAssembly build keeps the
  graph in the page. It is rebuilt from `docs/basiri.cypher` in under a second
  on each load (plus the first download of the engine), and the page never
  writes anything that must be kept. check.html works the same way: it builds a
  small in-memory graph from the data you paste, and keeps nothing.

**The graph**: 30 `Station`, 588 `Reading`, 61 `Model` (31 file, 30 printed),
233 `Layer`, 2 `Source` nodes.

```mermaid
flowchart LR
  S["Station"]
  R["Reading (AB/2, apparent resistivity)"]
  F["Model: file"]
  P["Model: printed"]
  L["Layer"]
  SRC["Source"]
  S -- MEASURED --> R
  S -- HAS_MODEL --> F
  S -- HAS_MODEL --> P
  P -- PRINTED_FROM --> F
  F -- LAYER --> L
  P -- LAYER --> L
  F -- FROM --> SRC
  P -- FROM --> SRC
```

One station's subgraph as the demo draws it (VES 20). Every node and edge is
returned by Relate; the printed layer that does not match the file is red.

![VES 20 subgraph: 19 readings, the station, the file model (misfit 6.22%) and the printed model (misfit 70.55%) linked by PRINTED_FROM, their layers, and the two sources. Printed layer 4, 364.4, is red.](docs/img/ves20-graph.png)

### What Relate does, what Python does

| Step | Done by |
|---|---|
| Read the paper's tables and the authors' files | Python (`ves/basiri.py`) |
| Turn each layer model into a predicted curve (the physics: Schlumberger forward model) | Python (`ves/forward.py`) |
| Store readings, models, layers, curves and sources, with `PRINTED_FROM` linking each printed model to its file | Relate (`build_graph.py` → `graph/basiri.rl`) |
| **Compute each model's misfit** from the readings and the curve | **Relate**: `queries/misfit_from_readings.cypher` walks Station → Reading and Station → Model and takes the RMS with `reduce`. It matches the Python value on all 61 models (largest difference 0.01, from rounding the stored curves). |
| **Decide the verdict** per station (does not fit / slightly worse / cannot tell / matches) | **Relate**: `queries/paper_vs_file.cypher` |
| Find printed depths that do not add up | **Relate**: `queries/depth_arithmetic.cypher` |
| Answer free questions | Claude, through Relate's MCP server only (no other data) |

### Could a table do this?

**The printed table alone finds 1 of the 4 bad models. Following the links
finds 4 of 4.** With only Table 2, the one check a reader can make is whether
each printed depth equals the sum of the printed thicknesses. That flags VES 10,
24, 25 and 28. Of the 4 printed models that do not fit the field readings, it
catches only VES 10: at VES 3, 20 and 29 the printed numbers add up, and nothing
in the table looks wrong. Following `PRINTED_FROM` to the authors' file and
`MEASURED` to the readings finds all 4. The page's **"Why it needs the graph"**
switch shows both (`queries/table_alone_vs_links.cypher`):

| Station | Printed table alone | Following the links | Printed misfit | File misfit |
|---|---|---|---|---|
| VES 3 | – | does not fit the field data | 52.89% | 7.84% |
| VES 10 | depths do not add up | does not fit the field data | 14.74% | 9.15% |
| VES 20 | – | does not fit the field data | 70.55% | 6.22% |
| VES 24 | depths do not add up | – | 6.48% | 6.48% |
| VES 25 | depths do not add up | – | 9.54% | 9.54% |
| VES 28 | depths do not add up | – | 12.39% | 12.19% |
| VES 29 | – | does not fit the field data | 75.23% | 14.03% |

Could a SQL database with joins hold the same data? Yes. The paths are short
(1 or 2 steps), and we say so. What the graph gives this project:

- **Provenance is a relationship, not a convention.** `PRINTED_FROM` says which
  file each printed model was copied from (VES 26 was printed from the file
  `26A`, not `26`). Every check is one pattern over that link.
- **One store, three ways in, same Cypher.** The same `queries/*.cypher` files
  run on the CLI, inside the browser page, and through the MCP server.
- **An agent needs the links.** Given only the printed tables, Claude scored
  2/10 and called VES 20 "ok". Given only the graph, 10/10
  ([Result](#result)).

### Where Relate runs

| Client | How | Code |
|---|---|---|
| CLI | `relate query --database graph/basiri.rl --mode table` loads the 1006-statement script; `--read-only` for all checks. Built and tested with Relate CLI 1.2.0. | [build_graph.py](build_graph.py) |
| Web page | `@relate/relate-wasm` 1.5.0 (vendored): `new RelateDb()`, `executeScript` for the build, `execute` with `$station` parameters for each view. | [docs/index.html](docs/index.html) |
| Check page | The same Relate WASM: builds a one-station graph from pasted data with parameterised `CREATE`s, then runs `queries/misfit_from_readings.cypher`, `paper_vs_file.cypher` and `depth_arithmetic.cypher` unchanged. Curves come from `docs/ves.js`. | [docs/check.html](docs/check.html) |
| AI agent | `relate serve --mcp stdio --read-only`: tools `read_cypher` and `get_schema`; writes are refused by the server. | [agent/relate_mcp.py](agent/relate_mcp.py), [.mcp.json](.mcp.json) |

### Relate features used

| Feature | Where | What it does here |
|---|---|---|
| Single-file store, `--read-only` | [graph/basiri.rl](graph/basiri.rl), [For judges](#for-judges-about-3-minutes) | The committed graph; every check opens it read-only |
| `CREATE INDEX … IF NOT EXISTS` | [build_graph.py](build_graph.py) | Indexes `Station.id` and `Model.id` for the build |
| `reduce`, `range`, `log10`, `collect` over a path | [queries/misfit_from_readings.cypher](queries/misfit_from_readings.cypher) | Computes the misfit inside the graph |
| Pattern comprehension `[(p)-[:LAYER]->(l) \| l]`, map projection `p {.id, …}` | [docs/index.html](docs/index.html) | Fetches a station's two models and their layers in one query |
| Parameters (`$station`) | [queries/station_trail.cypher](queries/station_trail.cypher), [docs/index.html](docs/index.html) | One query serves every station |
| `CALL dbms.components()` | [docs/index.html](docs/index.html) | The page asks the engine for its version |
| MCP server (`read_cypher`, `get_schema`) | [agent/relate_mcp.py](agent/relate_mcp.py) | The agent's only access to the data |
| WebAssembly build (`@relate/relate-wasm`) | [docs/vendor/relate-wasm/](docs/vendor/relate-wasm/) | The whole graph in the browser, no server |

## Is the checker right?

- **Exact cases.** The forward model matches the exact image-series solution for
  two-layer earths (4 cases, `tests/test_forward.py`). A deliberately broken
  transform fails 6 of 7 tests.
- **A second program.** The El Carrizal survey (Mexico) ships 6 models made with
  IPI2Win, and each file records IPI2Win's own misfit. Ours is within 0.4–1.3
  points of it on all 6 (ours is always a little higher, likely a slightly
  different misfit formula; not confirmed). A model 30% off fails the same check
  (`tests/test_ipi2win_crosscheck.py`).

| Sounding | IPI2Win misfit | Ours |
|---|---|---|
| SEV1 | 4.31% | 5.01% |
| SEV2 | 5.37% | 6.28% |
| SEV3 | 1.58% | 2.15% |
| SEV4 | 6.11% | 6.52% |
| SEV5 | 3.38% | 4.14% |
| SEV6 | 7.09% | 8.34% |

- **Same answer in the graph.** The misfit computed in Cypher matches the Python
  value on all 61 models (`tests/test_results.py`).
- **Same answer in the browser.** `docs/ves.js`, the forward model behind
  check.html, matches the Python model on all 61 models (largest curve
  difference about one part in a million) and the exact two-layer solution
  (`tests/test_ves_js.py`, needs Node).

## Ask the graph (AI helper)

`agent/ask.py` lets Claude (`claude-opus-5-5`) answer questions using only
Relate's read-only MCP tools on `graph/basiri.rl`. It must name the models and
values its answer rests on, say when the paper and the file disagree, and say
when the data cannot decide. It stops after 8 tool calls.

```
pip install -r requirements.txt
ant auth login        # or set ANTHROPIC_API_KEY
python -m agent.ask "Can I trust the depth to basement at VES 24?"
```

`eval/` holds 10 fixed questions and `eval/run_eval.py`, which asks each
question twice: once with only the paper's printed tables, once with only the
graph.

**Sealed before the run.** The questions, the expected answers and the pass
rule were committed in `a809a8b` (2026-12-07 13:19) before the first result,
committed in `414b34d` (13:35). Transcripts of all 20 answers are in
`eval/transcripts/`.

### Result

claude-opus-5-5, 2026-12-07, one run per question, no retries.

| | Paper only | With the graph |
|---|---|---|
| Strict score (right warning and right value) | 2 / 10 (6%–51%) | **10 / 10 (72%–100%)** |
| Warning score (right "ok / problem / uncertain") | 5 / 10 (24%–76%) | **10 / 10 (72%–100%)** |

Ranges are 95% Wilson intervals; the strict ranges do not overlap.

- With only the paper, Claude found the two depth sums that do not add up
  (VES 24, 25) and the thickness that conflicts with its depth (VES 10), but
  could not say which number is right.
- With only the paper, it called VES 20 (364.4 Ω·m, KH) and VES 3 (QH) "ok".
  Both printed models misfit the field readings (70.6% and 52.9%), which only
  the readings can show.
- With the graph, it used 1 to 3 queries per question and named the models and
  misfits behind each answer.

**Limits.** 10 questions, written by us; 6 aim at errors we had already found,
2 are "data cannot decide" cases and 2 are controls where the paper is right.
One run each. The eval ran before misfit was moved into Cypher, so the agent
read stored misfit values; it shows the agent finds and explains the verdict,
not that it computes it.

## Run it

```
pip install -r requirements.txt
python -m pytest -q tests          # forward model, exact cases, IPI2Win, browser model, headline numbers
python build_graph.py              # rebuilds graph/basiri.rl and docs/basiri.cypher (needs the relate CLI)
relate query --database graph/basiri.rl --read-only --mode table < queries/paper_vs_file.cypher
relate query --database graph/basiri.rl --read-only --mode table < queries/misfit_from_readings.cypher
relate query --database graph/basiri.rl --read-only --mode table < queries/table_alone_vs_links.cypher
relate query --database graph/basiri.rl --read-only --mode table < queries/depth_arithmetic.cypher
python -m http.server 8765 --directory docs   # the demo page
```

## Tried and dropped

Linking each station to its nearest neighbours, to test printed depths against
the stations around them. Stations are about 85 m apart (median), but the
basement depth already changes by a median of 6.1 m (up to 20 m) between
nearest stations, more than the 5 m gap at VES 24. Neighbours cannot say which
number is right, so the graph does not use them (`python scripts/neighbour_check.py`).

## Data

- `data/basiri/`: the paper's data. Aizebeokhai, A. P., Ogungbade, O., Oyeyemi,
  K. D. (2018), "Geoelectrical resistivity data set for characterising
  crystalline basement aquifers in Basiri, Ado-Ekiti, southwestern Nigeria",
  *Data in Brief* 19, 810–816, doi:10.1016/j.dib.2018.05.091, CC BY 4.0.
  See [data/basiri/README.md](data/basiri/README.md).
- `data/elcarrizal/`: 6 VES files from the El Carrizal dataset (Carciumaru,
  Ortega, Herrera, 2026, Zenodo, CC BY 4.0), used only for the cross-check.
  See [data/elcarrizal/README.md](data/elcarrizal/README.md).
- `docs/vendor/relate-wasm/`: `@relate/relate-wasm` 1.5.0, Apache-2.0, unchanged.

## AI use

Code in this repository is written with Claude (Anthropic) and reviewed by the
author. The AI helper and its eval call `claude-opus-5-5`.

## License

Code: MIT. Data: CC BY 4.0, from its authors. Relate WebAssembly build: Apache-2.0.
