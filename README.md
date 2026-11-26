# delib-testbed

delib-testbed is a multi-product life model built from the `delib` library of [lifelib](https://github.com/lifelib-dev/lifelib), with a real, growing commit history. It starts as upstream's standard products side by side, gets a faster runner, then a common core, and then new tariffs, tariff generations and products.

This is a test bed under active development, not a product: there are no releases, and results, layout and history rules may change between phases.

The repository serves two purposes:

1. **Test object.** A test-set builder, kept in a separate repository, mutates this model and measures the quality of its test sets against the real history recorded here.
2. **Data source.** Commits that change results, including those made by agents during the refactor, are realistic changes and are kept as material.

## What this repository is not

- It holds no test-set selection, no mutation tooling and no quality metric. Those live in the separate test-set repository.
- It is not the oracle of [DeltaRecon](https://github.com/Degelmann-Solutions/deltarecon). [delib-history](https://github.com/Degelmann-Solutions/delib-history) stays that oracle, with its pinned hashes.
- It is not a basis for a client-side calculator.

## Phases

| # | Phase | Done when |
|---|---|---|
| 1 | Import upstream `delib` at a pinned commit: all standard products side by side, unchanged. | Every product runs on its own model points and its results are stored as the per-product baseline. |
| 2 | Performance at runner level only: process parallelism, per-contract cleanup as a switch, and the like. Model-level fixes wait for phase 3. | The shipped model points of every product run with unchanged output values as fast as is possible at runner level (export engine, per-contract cleanup, process parallelism), measured with the measuring tool at several worker counts. The forecast `N_mutants × N_pool × t_marginal(W)` against one night (about 10 h) is documented per product with its remaining gap; closing that gap is not a condition of this phase. |
| 3 | Build the common core for all ten products together, largely agent-driven: one commit unifies one quantity in every product. Then close the night-run gap phase 2 left. Layout and commit conventions: [docs/core.md](docs/core.md). | **Common core: delivered on `main`.** Every product inherits the core and reproduces its phase-2 baseline under DeltaRecon's comparison rules (`decimals`, per-quantity bounds); no baseline deviates from the tag `phase-2-baseline`. Every built-in check is true, the core never branches on product identity (grep test), every product override carries a reason, and every product's core quota is at least 20 % (BU: at least its own bound, its measured quota). **Night run: delivered on `main`.** All ten products together fit one night (10 h) at the new M = 5,305 mutants (186 in the core, 5,119 in the products, counted at `790706b`; [docs/roadmap.md](docs/roadmap.md), "The new M") and P = 10,000 contracts in total, 1,000 per product, at W = 24 with the fixed cost per mutant included. The target is Σ t_marginal ≈ 25.0 ms (a speed-up of about 5.51 over 2026-10-28); remeasured on 2026-11-02 on the final code, Σ t_marginal is 14.8 ms, Σ fixed 9.83 s, and the forecast is 5.1 h, 5.0 to 5.1 h over three runs (1-minute load 3 to 9.5) ([docs/performance.md](docs/performance.md), "Phase 3: night forecast remeasured"). |
| 4 | Add new tariffs, tariff generations and products: public product plans first, own products later. | Open-ended. This is the history the test-set builder measures against. |

[docs/roadmap.md](docs/roadmap.md) holds the measurement method for phase 2, the known facts to start from, where phases 2 and 3 stand, and the open questions.

## Rules for the history

- **One change per commit.** The history is the measurement material.
- **No stored results, and no remark on results.** From the branch `vorbau/schema` on the repository holds no baseline files and no pinned hashes or result values, and a commit message describes what was changed, not whether results change: no `Result-Change` or `Performance` trailer, no "byte-identical". That a commit leaves the results as they are is shown by comparing the working tree with the parent commit, before and after the commit, with `tools/compare_parent.py`; hashes and outcomes are written nowhere in the repository ([docs/core.md](docs/core.md), "Commit trailers"; [docs/vorbau.md](docs/vorbau.md)). The earlier history keeps its trailers and its claims.
- **Which tests run before a commit** follows from what the commit touches; the full suite does not run before every commit, but at the end of every build stage and session and after twenty commits without it at the latest ([docs/vorbau.md](docs/vorbau.md), "Departures from the rules of the repository", departure 5).
- A commit that changes results unintended is not reverted: it stays in the history, and the commit that repairs it names it with `Fixes: <full SHA>`.
- Refactor commits of phase 3 stay in the history, including those that break something unnoticed.
- The interpreter is pinned to its patch version, Python 3.12.13 (`.python-version`).
- Fund products run on one fixed scenario, without stochastics, at first.
- No names of our own vendors or clients appear anywhere in the repository; source citations that files copied byte for byte from upstream bring along, such as insurers and rating agencies, are exempt and stay unchanged.
- The model stays traceable: the trace per contract is not optimised away. The runner's `--engine modelx` keeps the traced path; the default export engine is for speed.

## Layout

- `products/<product>/`: the ten products of upstream `delib`, each a separate model folder (`Basis_DE_S`, `BU_DE_S`, …) with its input tables, `run.py` and upstream's Markdown documents, copied byte for byte. `UPSTREAM.md` records the provenance and the SHA-256 of every copied file, and under `## Changed in phase 3` every file phase 3 changed and the symlinks to the core; `LICENSE-lifelib.txt` is lifelib's licence notice.
- `core/Core/`: the common core of phase 3, a modelx model with the spaces `Data`, `Projection` and `Tables`. Each product's model folder links them as `CoreData`, `CoreProjection` and `CoreTables` and names the first two as bases of its own `Data` and `Projection`; `CoreTables`, the table factory, is inherited by none and read through the Reference `tables` of the product's `Projection` ([docs/core.md](docs/core.md)). Beside the loaders lie the core parameter files and the schema of the model points, `schema_columns.csv` and `schema_values.csv`: the description of the columns the ten model point tables share, against which the core checks every value when a table is read; a product's folder holds the description of its own columns and the value lists of its class in files of the same names, and `schema_neutral.csv`, the neutral values of the class ([docs/core.md](docs/core.md), "The schema of the model points").
- `tools/run_baseline.py`: the runner. It projects every shipped model point of one product, evaluates the product's built-in checks and prints one SHA-256 over all `result_cf` frames; with `--write --out DIR` it writes them to `DIR/result_cf.csv`, columns `point_id,t,<result_cf columns>`, every value written so that it reads back exactly, and `--write` without `--out` is a usage error: the repository holds no result files ([docs/vorbau.md](docs/vorbau.md)). By default it runs on the model exported by `mx.export_model` into a temporary package (`--engine export`, untraced); `--engine modelx` runs on the traced modelx model, as in phases 2a and 2b. By default it deletes each point's ItemSpace once its results and checks are read (per-contract cleanup); `--no-cleanup` keeps them all, as in phase 2a. `--workers W` runs the points in `W` worker processes forked after a single export (export engine with cleanup only); the parent takes the workers' results in point order. With `W` > 1 that export transforms the top-level spaces in up to `W` forked processes, a large space in pieces between its functions, giving the same exported code. `--transform-cache DIR` (with `W` > 1) reuses transformed pieces from `DIR` and stores new ones there, so a mutant's export transforms only the pieces with the mutated cell (two for a core cell); the exported code is the same. Its first three output lines, `engine: export` or `engine: modelx`, `cleanup: on` or `cleanup: off`, and `workers: W`, name the modes; hash and written bytes are the same in all of them, and the failure lines are the same for every W and cleanup mode (under `--engine modelx` a raising formula reads `FormulaError: …`). It collects the CSV lines only with `--write`.
- `tools/compare_parent.py`: the comparison tool. It unpacks a commit (`--against`, default `HEAD`) with `git archive` into a temporary folder outside the repository, runs the runner of that commit there and the runner of the working tree here, every product on both sides, and prints one line per product: `hash equal`, the two runs print the same SHA-256; `values equal`, the hashes differ but every point, row and result column of the commit stands in the working tree with the same value, bit for bit, and the line names what the working tree has beyond that (new columns, new points); or `DIFFERENT`, with the number of differing values, their points and columns, and the point, column, `t` and both values of the largest relative deviation, `|new − old| / max(|old|, |new|)`. `FAILED` stands for a product that could not be compared (no hash, no product folder on one side, or differing hashes and no written file because a point raised or a check is false). It exits 0 when every product is `hash equal` or `values equal`, 1 otherwise, 2 on a usage error. It writes nothing into the repository and removes its temporary folder (`--keep` keeps it and prints its path); hashes and values go to standard output only. Since the repository holds no stored results ([docs/vorbau.md](docs/vorbau.md)), this comparison, run before a commit against `HEAD` and after it against `HEAD~1`, is what shows that a change leaves the results as they are.
- `tools/measure_marginal.py`: the measuring tool of phase 2. It runs the runner in the chosen modes (export engine by default, the traced modelx model under `--engine modelx`; per-contract cleanup by default, without it under `--no-cleanup`) at each worker count of `--workers` (default `1,4,8,12,16,24`) on each product at two sizes, the shipped points and a replicated multiple (default K = 32) in scratch copies, in fresh processes, and derives the fixed cost and the marginal time per contract across all workers, `t_marginal(W)`; it checks that replicated points equal their originals, and prints the night-run forecast per worker count with its assumptions, then one combined forecast per worker count for the measured products together with the formula of the new M ([docs/roadmap.md](docs/roadmap.md), "The new M": a core mutant runs every measured product, a product mutant only its own), at M = 5,505 by default, P = 1,000 per product (`--pool` divided by the ten products), fixed cost included. `--transform-cache mutant` (every `W` > 1) measures each run with the runner's transform cache warmed on the product and the pieces of the worst-placed mutant dropped (a core cell's two pieces), the fixed cost of a mutant at its worst, used for product mutants too; the default `off` measures without the cache. Reproducing the 2a measurement needs `--factor 2 --engine modelx --no-cleanup --mutants 500`, the 2b measurement `--factor 2 --engine modelx --mutants 500`, the 2c measurement `--factor 2 --workers 1 --mutants 500`.
- `tools/core_quota.py`: the core quota per product, the share of executed formulas under `--engine modelx` that derive from the core; it exits 1 for a product below its lower bound, 20 % (BU: its own bound at its measured quota, 28 of 148).
- `docs/core.md`: the layout of the core, what it holds, the core quota and the commit conventions of phase 3.
- `docs/vorbau.md`: the build report of the branch `vorbau/schema`, which widens the input and output of all ten products to one schema: its purpose, the rules of this repository it departs from, the stand of each build stage and, as the closing report of phase A, one row per column of the model points with its range, its neutral value and its conditions to other columns, one row per result column, the departures from the schema, the decisions of the build and what is open.
- `docs/performance.md`: the phase-2a reference measurement of all products with the measuring tool and, next to it, the phase-2b measurement with per-contract cleanup, the phase-2c measurement with the export engine and the phase-2d measurement with process parallelism at several worker counts, each with date, machine, commit and command.
- `tests/`: provenance against the recorded hashes, the runner on scratch copies, every product's run on its shipped points with the written file read back, the core's conventions (grep test, override reasons), the schema of the model points and the refusal of a point outside it, the schema points (the ten points per product that carry values in the new columns, [docs/vorbau.md](docs/vorbau.md), stage A5: that they stand behind the points a table had, cover every new column and group, and run; that the check refuses a value outside its range in every column of every product with its message and accepts every value of every value list; that a second run of a product on a scratch copy, with the new columns of the schema points set to neutral or with the values of a schema point on the points a table had, writes the file the run as shipped writes; that a column joined with the cell of its name acts, a scratch copy with another value in it giving another frame for that point alone, `tests/test_schema_columns_read.py`), the core quota, the comparison tool, the measuring tool, and the tables of the closing build report against the schema files and against the columns each product writes (`tests/test_vorbau_report.py`).

## Quick start

```sh
uv sync
uv run pytest -q                                          # the full suite in one process, about 11 min
uv run --with pytest-xdist pytest -q -n 6 --dist loadfile  # the full suite in six processes, one test file each
# the slim set: every test but those of the tools and the tables, in twelve processes, test by test
uv run --with pytest-xdist pytest -q -n 12 --dist load \
  --ignore-glob='tests/test_runner*.py' --ignore=tests/test_tables.py \
  --ignore=tests/test_table_probe.py --ignore=tests/test_check_tol_probe.py \
  --ignore=tests/test_measure_marginal.py --ignore=tests/test_compare_parent.py \
  --ignore=tests/test_core_quota.py --ignore=tests/test_params.py \
  --ignore=tests/test_schema_second_run.py --ignore=tests/test_baseline.py \
  --ignore=tests/test_schema_columns_read.py \
  --deselect "tests/test_schema_points.py::test_every_shipped_point_runs_with_neutral_values_and_with_others" \
  --deselect "tests/test_vorbau_report.py::test_the_rows_of_the_result_columns_are_the_columns_a_product_writes"
uv run python tools/run_baseline.py basisrente            # one product: hash and checks
uv run python tools/run_baseline.py basisrente --write --out /tmp/basisrente  # write /tmp/basisrente/result_cf.csv
uv run python tools/run_baseline.py basisrente --no-cleanup  # without per-contract cleanup
uv run python tools/run_baseline.py basisrente --engine modelx  # on the traced modelx model
uv run python tools/run_baseline.py basisrente --workers 8   # in eight worker processes
uv run python tools/compare_parent.py                     # working tree against HEAD, every product
uv run python tools/compare_parent.py --against HEAD~1 basisrente  # one product against the commit before the last
uv run python tools/measure_marginal.py basisrente         # fixed cost, marginal time per contract, forecast, per W
uv run python tools/measure_marginal.py basisrente --workers 1,8  # at two worker counts only
uv run python tools/core_quota.py --all                   # core quota of every product
```

The runner exits 0 when every check of every point is true, 1 when a point raises or a check is false, and 2 on a usage error. A path instead of a product name runs a copy of a product folder.

## Licence

MIT, see [LICENSE](LICENSE). Files copied from lifelib keep lifelib's licence notice, which is stored next to them.

## Status

Phases 1 to 3 are done; phase 4 is under way, and its first initiative, *parameter tables*, is built: each tariff's parameters in layered files read through one loader, then a mortality table factory.

- **Phase 1.** The ten products are imported unchanged from lifelib at commit `fb1d195ab5423031cfd6d2548fe25a86b76cd0a1` (2026-09-26); the `delib` tree is identical at `b706d8bbab530cc9ef94e06600e9c9d1468d8cb1` (v0.17.2, 2026-10-10). Every product runs on its own shipped model points with all built-in checks true; its results were stored as its baseline until the branch `vorbau/schema` removed the stored results ([docs/vorbau.md](docs/vorbau.md)).
- **Phases 2 and 3.** The runner, the common core and the night run are delivered on `main` (table above).
- **Phase 4.** The initiative *parameter tables* is built, both of its epics: the parameters of all ten products are in layered files, read through `param()` ([docs/core.md](docs/core.md), "The parameter files"); every death rate of the ten products comes through `q(...)` from the mortality table factory, eleven shared parametric tables that each tariff chooses by name ([docs/core.md](docs/core.md), "The table factory"); and the cost tables of KLV, Basis, RV and FRV have one shape, each cost item on one level ([docs/core.md](docs/core.md), "Contract data and charges"). M = 5,341 (M_core = 266, Σ M_p = 5,075; [docs/roadmap.md](docs/roadmap.md), "Where the parameter tables stand"); the night forecast is 5.4 h at `7533922` (2026-11-19, [docs/performance.md](docs/performance.md), "Mortality table factory: night forecast after the last switch").
- **The schema build (branch `vorbau/schema`).** Phase A is built: the model point tables of all ten products carry one schema, 201 common columns and the columns of each class, 376 in all, read and checked row by row in the core; the result tables carry 97 further columns, all zero; every table holds ten schema points behind the points it had. No computation was built behind a new column, the points a table had compute as before, and the repository holds no stored results ([docs/vorbau.md](docs/vorbau.md), the closing report with one row per column). The mutant counts, forecasts and wall times named in this file were taken before the branch point and were not measured again.

The wall time of one runner process per product, then and now, is in [docs/performance.md](docs/performance.md), "Runner wall time per product".
