# The schema build (Vorbau, phase A): build report

This file is the running report of the branch `vorbau/schema`. It says what the build is for, which rules of the repository it departs from, and where each build stage stands. It is written forward at the end of every session.

## Purpose

Phase A widens the **input and the output** of the model for all ten products without changing how anything is computed:

- existing columns of the model point tables move to common names and units;
- every table gets the common columns of one schema, each product its class-specific ones, every row with the neutral value;
- every result table gets new result columns, all zero;
- a check of the input, in the core, refuses values outside a column's type, range or value list.

At the end every shipped model point computes as before, and every product accepts every model point of the widened value range. The computation behind the new columns is built later, one rule per commit; phase A builds none of it, not in part either.

The schema itself (names, neutral values, ranges, value lists, the renaming table) is a document handed to the build, not a file of this repository. What the build has made of it stands here and, from stage A2 on, in the schema tables beside the core and the products.

## Departures from the rules of the repository

The rules of `README.md` and `docs/core.md` hold on this branch, with four departures decided by the owner (2026-11-24):

1. **Core.** What may concern several product classes belongs in the core, also when at first no product or only one uses it. For phase A: reading and checking the common columns stands in the core. (`docs/core.md`, "What enters the core", asks for two products that compute a quantity by the same procedure; stage A2, which builds the check, records the departure there.)
2. **No stored results.** From this branch on the repository holds no pinned result values: no baseline files, no pinned hashes or lists of results in tests. A commit message does not say whether, or for which products, results change (no `Result-Change`, no "byte-identical", no `Performance` trailer); it describes what was changed. The same holds for every file of the repository, this report included.
3. **Run time.** The night criterion and every run-time measurement do not apply on this branch. Nothing is measured and nothing is optimised.
4. **Equality without lists.** That a commit leaves the results as they are is shown by comparing the working tree with the parent commit, with the comparison tool of stage A0, before every commit. Hashes and outcomes of comparisons are written nowhere in the repository.

With departure 4 goes a rule without exception (owner, 2026-11-24): where a change of unit cannot be undone bit for bit, so that the comparison shows a difference for any point, the change is not built. The column keeps its unit and its name and is named in this report (column, product, what the conversion fails on, no result values); the common column it was meant to become is added in A2 with the neutral value, for this product as for the others.

## Determinations of the owner beside the schema

A fifth determination stands beside the four departures (owner, 2026-11-24); it decides the open point of the schema on the deferment period against the recommendation given there:

5. **The deferment period is a term in months.** There is one more common column, `deferment_period_m`: the agreed deferment period in months, 0 for no deferment or not used, in the group of the annuity and benefit phase. In A1 the deferment columns of RV (`aufschub_y`) and of Sofort (`defer_years`) become `deferment_period_m`, new = 12 × old, read back as new // 12. `ret_age` stays a common column, an age in years, as in the schema: in A2 these two products get it with the derived value `issue_age` plus the deferment years, and the other eight tables get `deferment_period_m` = 0. The schema thus has 201 common columns instead of 200 and 376 columns in all instead of 375, one more per table.

   The column name `deferment_period_m` is a setting of the principal of the build session of 2026-11-24, not of the schema and not a name the owner chose.

## Stand per build stage

| Stage | Content | Stand |
|---|---|---|
| A0 | Remove the stored results; comparison tool | built |
| A1 | Rename columns and unify time | begun: KLV, Basis, Riester and RV built, with the core columns they carry in every product that has them; six products open (FRV, Index, Sofort, RLV, BU, Pflege) |
| A2 | Common columns, read and checked in the core | not begun |
| A3 | Class-specific columns | not begun |
| A4 | Result columns | not begun |
| A5 | New shipped points and tests | not begun |
| A6 | Documentation and the closing report | not begun |

### A0

Built; what stays open stands at the end of this section.

**What is built**

- **The stored results are gone.** The folder `baseline/` with the ten `result_cf.csv` files is removed. `tests/test_baseline.py` holds no table of hashes, point counts and check lists any more: it runs every product, expects every check true and as many points as the model point table has rows, and reads the file the run wrote back to the hash the same run printed. `tests/test_table_probe.py` compares each probe with a run of the products as shipped in the same session. `tests/test_runner.py` compares the files its modes write with each other, and for every product the file of the modelx engine with that of the export engine. `tests/test_tables.py` lost the row counts it read from the baseline files, the comparison of two baselines of KLV at two commits, and the keys of Pflege's former baseline.
- **`tools/baseline_deviations.py` and its tests are removed.**
- **The runner writes only where it is told to.** `tools/run_baseline.py --write` without `--out` is a usage error, for a product name as for a path. Its output lines are unchanged, the line `sha256:` included.
- **The measuring tool** `tools/measure_marginal.py` lost the comparison of the shipped points with the stored file, and nothing else: it still compares replicas with their originals.
- **The comparison tool** is `tools/compare_parent.py` (described in `README.md`, "Layout", and in its docstring). `uv run python tools/compare_parent.py` compares the working tree with `HEAD`, `--against HEAD~1` with the parent after a commit; product names restrict it. Per product it prints `hash equal`, `values equal` (the hashes differ, every value of the commit stands unchanged in the working tree, which has new columns or points) or `DIFFERENT` (with point, column, `t` and the largest relative deviation), and `FAILED` where no comparison could be made. `tests/test_compare_parent.py` covers the three outcomes.
- **The rules.** `docs/core.md`, "Commit trailers", and `README.md`, "Rules for the history", describe departures 2 and 4; `Fixes:` stays.

**Decisions of the build** (taken without asking, the simplest that keeps the instruction whole)

1. *Order of the commits.* The tests were freed from the stored results first, then the tool that read them was removed, then the files; so the tests pass at every commit.
2. *What counts as a stored result.* Removed: every hash of a result, every comparison with a baseline file, the point counts and check lists pinned per product in `tests/test_baseline.py`, the row counts of the baseline files. Kept, as properties of the shipped input or of a table and not results of a projection: the number of points of the one product `tests/test_runner.py` and `tests/test_measure_marginal.py` run (`N_POINTS`), the frame lengths per point of Sofort in `tests/test_tables.py` (`SOFORT_PROJ_LEN`), the rates of the mortality tables that `tests/test_tables.py` holds against the tables' values package, the mutant counts and the core quotas. Kept as provenance: the hashes of the copied upstream files in each `UPSTREAM.md` and the licence hash in `tests/test_provenance.py`. Stage A5 adds points and has to adapt the first two.
3. *Names.* The runner keeps its name `run_baseline.py` and `tests/test_baseline.py` its file name, though there is no baseline any more: the comparison script handed to the build calls the runner by that name, and a rename is no part of this stage.
4. *The comparison tool takes the commit as an option,* `--against COMMIT`, and products as arguments. It runs the commit's own runner in the unpacked commit and the working tree's runner in the working tree, each with `--write --out` into the temporary folder, and compares the written texts: the runner writes a value so that it reads back exactly, so equal text is the same float, and `0.0` against `-0.0` counts as a difference. Both sides run under one interpreter while their `uv.lock` files are equal; otherwise the unpacked commit gets its own environment.
5. *The tool's tests run it on scratch trees,* not on the repository against one of its commits: a test that expected an outcome for the repository would itself be a remark on results. One tree repeats a shipped point under a new id, one changes the expense inflation in its copy of the core file; both project only shipped points' data, as the table probe does.
6. *The measuring tool's child still collects the CSV lines of the shipped points,* which nothing compares any more; changing what a measured run does is left alone.

**Open**

- **Older remarks on results stand in the documents.** `docs/core.md` outside "Commit trailers", `docs/roadmap.md`, `docs/performance.md`, the phase table and the status of `README.md`, and some docstrings of the tests say of commits before the branch point that they were byte-identical or changed results, and name the baseline files, the removed tool, the pinned hashes and the old trailers. They are records of that history and were left as they are; whether the rule "no remark on results in any file" reaches back to them is for the owner, at the latest for the review of stage A6.
- **Result values in documents were not searched for.** No document was read for worked examples that quote a result of a shipped point; the product documents copied from upstream were not touched.
- **Departure 1 is not yet recorded in `docs/core.md`;** stage A2, which builds the check in the core, records it.
- **`docs/core.md`, "Measuring rules", and the measuring tool stand unchanged,** though departure 3 suspends them on this branch.
- **The comparison tool is tried on what this stage has:** the ten products with equal results, and scratch trees for `values equal` and `DIFFERENT`. It has not yet met a commit that adds result columns (A4) or points (A5), nor one that changes `uv.lock`.

### A1

Begun. Built are the first four products of the renaming table: the Kapitallebensversicherung, the Basisrente, the Riester-Rente and the klassische Rentenversicherung, each with the columns of other products that a core column of its own carries along. What is missing stands under "Open" at the end of this section.

**What is built**

| Column, was | Column, now | Products | Values | Read | Cell the formulas keep |
|---|---|---|---|---|---|
| `duration_init`, completed policy years | `duration_m_init`, completed policy months | KLV, Basis, Riester, RV, Index, RLV | 12 × old | core `duration_m_init()` | core `duration_init() = duration_m_init() // 12` |
| `policy_term`, years | `policy_term_m`, months | KLV, RLV | 12 × old | core `policy_term_m()` | core `policy_term() = policy_term_m() // 12` |
| `prem_term`, years | `prem_term_m`, months | KLV, RLV | 12 × old | core `prem_term_m()` | core `prem_term() = prem_term_m() // 12`, with its check `1 <= prem_term <= policy_term` |
| `prem_term_y`, years | `prem_term_m`, months | RV, FRV, Index | 12 × old; 0 stays 0 (FRV's single premium) | core `prem_term_m()` | core `prem_term_y() = prem_term_m() // 12`, without a check |
| `bfz_year`, policy year at whose end the election falls, 0 = never | `pup_m`, first paid-up policy month from 1, 0 = never | KLV | 12 × old + 1, 0 stays 0 | core `pup_m()` | KLV `bfz_year() = (pup_m() - 1) // 12`, 0 for 0 |
| `bfs_year`, index of the projection year from the valuation date, from 0, −1 = never | `pup_m` | Riester | 12 × (`duration_m_init` // 12 + old) + 1, −1 becomes 0 | core `pup_m()` | Riester `bfs_year() = max(0, (pup_m() - 1 - duration_m_init()) // 12)`, −1 for 0 |
| `pup_year`, policy year from 1 from whose start the contract is paid up, 0 = never | `pup_m` | RV | 12 × (old − 1) + 1, 0 stays 0 | core `pup_m()` | RV `pup_year() = (pup_m() - 1) // 12 + 1`, 0 for 0 |
| `aufschub_y`, deferment in years | `deferment_period_m`, deferment period in months | RV | 12 × old | core `deferment_period_m()` | RV `aufschub_y() = deferment_period_m() // 12` |
| `guarantee_period_y` (Basis), `rentengarantie_years` (Riester), `rgz_years` (RV), *Rentengarantiezeit* in years | `guarantee_period_m`, in months | Basis, Riester, RV | 12 × old | core `guarantee_period_m()` | the product's cell of the old name, `guarantee_period_m() // 12` |
| `zuzahlung_end_dur`, policy duration in years up to which the *Zuzahlung* is paid | `zuzahlung_end_m`, last policy month with a *Zuzahlung*, 0 = none (class-specific) | Basis | 12 × old | Basis `zuzahlung_end_m()` | Basis `zuzahlung_end_dur() = zuzahlung_end_m() // 12` |
| `rentenfaktor_gtd` (Basis), `rentenfaktor_guar` (Riester), `annuity_rate_guar` (RV) | `rf_guar_pp` | Basis, Riester, RV | kept | core `rf_guar_pp()` for Riester and RV, whose read cells of the old names went; in the formula for Basis | none |
| `dk_pp_init` | `av_pp_init` | Riester | kept | core `av_pp_init()`, for Riester and for Index, whose own cell of that name went | none |
| `surplus_pp_init` | `av_sur_pp_init` | Riester | kept | core `av_sur_pp_init()`, for Riester and for KLV, whose own cell of that name went | none |
| `prem_dyn_rate` (Basis), `dynamik_rate` (RV) | `dyn_rate` | Basis, RV | kept | in the formulas | none |
| `ann_pp_init` | `annuity_pp_init` | Basis | kept | in the formula | none |
| `surv_annuity_rate` | `survivor_share` | Basis | kept | in the formulas | none |
| `payout_system` | `surplus_use_payout` | RV | kept (`konstant`, `teildynamisch`, `volldynamisch`) | in the formula | none |
| `smoker`, value `S` | `smoker`, value `R` | KLV (point 14) | `S` → `R` | core `smoker()`, unchanged | core `smoker_codes()` gives `N`, `R` |
| `death_benefit_form`, values `prem_refund`, `deckungskapital` | `death_benefit_form`, values `premium_refund`, `reserve` | RV | `prem_refund` → `premium_refund`, `deckungskapital` → `reserve` (points 2, 12), `max` kept | in the formulas `db_base_pp`, `db_pp`, which compare the new values | none |

The model point tables of KLV, Basis, Riester and RV carry no old name of the renaming table any more. No column of these four products stayed in its unit under the rule without exception.

**The pattern of a renaming with a change of unit**

1. *Table.* The header and every value of the column, in every product that carries it; the other columns keep their text byte for byte.
2. *Read cell.* A cell named like the new column reads `model_point()["<new column>"]` and nothing else. It stands in the core where a core cell read the old column or where the column is a common one (`pup_m`, `guarantee_period_m`, `deferment_period_m`), in the product where the column is class-specific (`zuzahlung_end_m`).
3. *Derived cell.* The cell of the old name stays, where it stood, and converts back: the read cell divided by 12 as an integer. Every formula, every other cell and every `run.py` that called the old cell is untouched. A check the old read cell held stays in the derived cell (`prem_term`). Where the formulas read the old column themselves and no cell of its name stood (`zuzahlung_end_dur`, `guarantee_period_y` of Basis, `aufschub_y`, `rgz_years` and `pup_year` of RV), the derived cell is new under the old column's name, and the formulas call it where they read the column; nothing else of a formula changes.
4. *`CORE_CELLS`.* A new core cell gets an entry with `"derived"` for the products that carry the column; a product not named inherits it unused. The entry of the old cell stays as it is.
5. *Tests.* A test that reads or writes the column by name takes the new name and the new unit (`points["duration_m_init"] > 0`, `edit_point(..., duration_m_init="300")`, `points.loc[5, "zuzahlung_end_m"] = 36`); a test that calls the old cell is untouched, and one that read the old column from the model point calls the derived cell (`aufschub_y()`).
6. *Counts that follow the code.* A new cell is one executed formula more in every product that evaluates it and, where it computes, mutants more: the pairs of executed and core formulas pinned per product in `tests/test_core_quota.py`, `M_CORE` and `M_PRODUCT` in `tools/measure_marginal.py` with the figures `tests/test_measure_marginal.py` derives from them, and the default M the `README.md` names for the measuring tool. They are recounted with the roadmap's counting command and the quota tool in the commit that adds the cell, and `docs/core.md`, "The core quota", records the step.
7. *Documents.* The row of the column in "Model point attributes" of `technical-notes.md` takes the new name, the unit and the rule of rounding; the table of the points and the configuration of the worked example give the new name and value; `model.md` where it speaks of the column; the rows of `UPSTREAM.md` for every changed file, as end state against upstream; `docs/core.md` for the core cells. Where a document speaks of the quantity the formulas count in ("`t_start() = 12 × duration_init`", "`duration_init = 0`" in a formula, "`k < prem_term`", "`k = pup_year − 1`", "`t < 12 × aufschub_y`"), the old name stays: it is the name of the derived cell, which exists and means what it meant.

**The pattern of a renaming without a change of unit**

1. *Formulas that read the column.* Where the formulas read the column from the model point themselves (`dyn_rate`, `annuity_pp_init`, `survivor_share`, `surplus_use_payout`, `rf_guar_pp` of Basis), the name in the read changes and nothing else; no cell is added. An error text that names the column takes the new name (`"invalid surplus_use_payout"`).
2. *A read cell of the old name.* Where a product read the column in a cell of the old name (`dk_pp_init`, `surplus_pp_init`, `rentenfaktor_guar` of Riester, `annuity_rate_guar` of RV), the cell goes, the read of the common column stands once in the core under the new name, and the formulas and `run.py` that called the old cell call the core's. A product that already read the same column in a cell of the core's name with the same formula loses that cell in the same commit and derives the core's (Index `av_pp_init`, KLV `av_sur_pp_init`): `tests/test_core.py` asks every product that is no override to derive a core cell.
3. *Documents.* The new name replaces the old one everywhere in the product's documents; `UPSTREAM.md` states the rename.

**Rounding per column** (a value the conversion does not produce is accepted and computed as follows)

| Column | Rule | Effect |
|---|---|---|
| `duration_m_init` | `// 12` | the months of the policy year begun at the valuation date are dropped; the frame opens at the last anniversary |
| `policy_term_m` | `// 12` | the months beyond the last whole year of the term are dropped |
| `prem_term_m` | `// 12` | the months beyond the last whole year are dropped; in KLV and RLV a value below 12 gives 0 years and fails the check `1 <= prem_term`, as 0 years did; in RV, FRV and Index it gives 0 years without a check, as 0 did |
| `pup_m` (KLV) | `(pup_m - 1) // 12`, 0 for 0 | a month inside a policy year is computed as the election at the end of the year before; the months 1 to 12 give 0, never: KLV's formulas know no election before the end of policy year 1 |
| `pup_m` (Riester) | `max(0, (pup_m - 1 - duration_m_init) // 12)`, −1 for 0 | a month inside a projection year is computed as paid-up from the start of that year; a month at or before the valuation date gives 0, paid-up from the outset |
| `pup_m` (RV) | `(pup_m - 1) // 12 + 1`, 0 for 0 | a month inside a policy year is computed as paid-up from the start of that year; the months 1 to 12 give year 1 |
| `deferment_period_m` (RV) | `// 12` | the months beyond the last whole year of the deferment are dropped; the *Rentenbeginn* falls at the end of the last whole year |
| `guarantee_period_m` (Basis, Riester, RV) | `// 12` | the months beyond the last whole year of the *Rentengarantiezeit* are dropped; a period below 12 months is none |
| `zuzahlung_end_m` (Basis) | `// 12` | a last month that does not close a policy year is computed as the end of the year before; the *Zuzahlung* of the policy year begun is not paid |

**Decisions of the build** (taken without asking)

1. *One commit per column, and the two duration columns are two commits.* `duration_init` (years, six products) and `duration_mth_init` (months, four products) both become `duration_m_init`, but they are two columns with two core cells today. The commit of this stage converts the six tables in years. The four tables in months stay for a commit of their own: it renames their header, has their product cells (`t_start` of FRV, Pflege and Sofort, `clock_offset_mth` and the others of BU) call `duration_m_init()` in place of `duration_mth_init()`, removes the core cell `duration_mth_init` with its entry in `CORE_CELLS` and adds the four products to the entry of `duration_m_init`. Until then the core carries both read cells, and `tests/test_core.py` reads the elapsed duration from whichever of the two columns a table has.
2. *The premium term is one column and two derived cells.* `prem_term` (KLV, RLV) and `prem_term_y` (RV, FRV, Index) are both `prem_term_m`, read in the one core cell `prem_term_m()`. `prem_term()` and `prem_term_y()` are both `prem_term_m() // 12` and differ in the check only `prem_term()` holds.
3. *The read of a common column stands once, in the core.* The renaming table names the product's cell as the read cell. A common column that several products get is read in a core cell of its name (departure 1), and each product keeps the cell of its old name as the conversion: `pup_m` (KLV, Riester, RV; FRV follows), `guarantee_period_m` (Basis, Riester, RV; Sofort follows), `deferment_period_m` (RV; Sofort follows), `prem_term_m`. The same holds where no unit changes and a product read the column in a cell: `av_pp_init`, `av_sur_pp_init`, `rf_guar_pp`.
4. *Formulas that read a column themselves keep doing so.* Basis and RV read most of their columns in the formulas, without a read cell. A pure rename changes the name there and adds no cell, so `rf_guar_pp`, `av_pp_init` and `av_sur_pp_init` are read through the core's cell in one product and in the formula in another. Stage A2, which builds the checked read of the common columns in the core, has to decide whether every read goes through it.
5. *Cells of Index and KLV went with Riester's renames.* Index' `av_pp_init` and KLV's `av_sur_pp_init` had the core's name and formula once the core cell stood, and a product cell of a core cell's name is an override that needs a reason; both products derive the core's cell. KLV's docstring of the cell, which gave point 10's opening balance and the reason the balance is no part of the *Deckungsrückstellung*, went with it.
6. *`option_table.csv` of Basis keeps its key in years.* The table's rows `guarantee_period` are keyed by the years of the *Rentengarantiezeit* (0, 10, 20), and `rf_option_factor()` forms the key from `guarantee_period_y()`. The renaming table asks for the rows of a table keyed by a converted column to be converted too; the key was left in years, because with a key in months every period that is no multiple of 12 would find no row, where it is now rounded down like everywhere else.
7. *RV's deferment is a period in months, not an age* (the fifth determination): `aufschub_y` became `deferment_period_m`, not `ret_age`. The core's `ret_age()`, which reads a column RV does not have, stays unused in RV until A2 gives RV the column.
8. *The values of RV's `death_benefit_form`* are compared as text in `db_base_pp` and `db_pp` and nowhere else in the repository; no test and no other table names them. The switch `db_incl_surplus` stays.
9. *RLV's override of `smoker_codes` is removed.* With `R` as the core's code of a smoker the override returned what the core returns, and its reason no longer held. RLV derives the cell.
10. *The old names in the prose.* See point 7 of the first pattern. The review of stage A6 has to decide whether a document may go on naming the derived cells `duration_init`, `policy_term`, `prem_term`, `prem_term_y`, `bfz_year`, `bfs_year`, `pup_year`, `aufschub_y`, `rgz_years`, `rentengarantie_years`, `guarantee_period_y` and `zuzahlung_end_dur`, which are no column names any more.
11. *The `run.py` of a product* that printed a converted column from the model point prints the derived cell (RV: `duration_init()`, `prem_term_y()`, `aufschub_y()`, `rgz_years()`; Basis: `zuzahlung_end_dur()`, `guarantee_period_y()`), so its output reads as before.
12. *Local names that a changed read left unused* were removed with it: `mp = model_point()` in RV's `beitragssumme`, `expenses_maint`, `pols_annuity`, `check_annuity_guarantee_resid`, `spread_diff_pp` and `lapse_rate`.

**Where the schema and the code lie apart**

- The renaming table could be built as written for KLV, Basis, Riester and RV, the conversions and the rules to convert back included, with the fifth determination in place of RV's point 3.
- `smoker`: the schema counts it among the columns a core cell reads and names "the place that maps the code to the table". KLV has no such place: its `smoker` is read by `run.py` only and feeds no formula. The place is RLV's `mort_table_smoker`, which maps `R` already.
- Riester's `bfs_year`: the build follows the reading of the renaming table. The docstring called the value a period index `t`; the formulas compare it with the projection year `k` from the valuation date, so the first paid-up contract month is twelve times the completed contract years plus the index, plus one. An objection to the rule to convert back, built as the table states it: with a `duration_m_init` that is no multiple of 12 the frame opens at the last anniversary, and `(pup_m - 1 - duration_m_init) // 12` then counts from the valuation date and not from the frame's start, so that it can give the projection year before the one the month lies in; `(pup_m - 1) // 12 - duration_init()` would count from the frame's start. The two agree on every multiple of 12, the shipped points included.
- `zuzahlung_end_m`: the rounding down, which the instruction sets for every column, drops a *Zuzahlung* the column covers: a last month inside a policy year lies after the first month of that year, in which the year's *Zuzahlung* is paid. Rounding up would pay it. Built as instructed.
- The "places concerned" of the renaming table are a word search and list every cell whose text holds the old name, docstrings included. What had to change beyond the list were the pinned counts (point 6 of the first pattern), which the list does not know, the tests `tests/test_runner.py` (`duration_init`), `tests/test_core.py` (the test of the valuation date), `tests/test_core_frequencies.py` (`zuzahlung_end_dur`), `tests/test_tables.py` (`aufschub_y`, `rentenfaktor_guar`), and the product cells of Index and KLV of decision 5. `tests/test_core_literals.py` names `rentenfaktor_guar` as a parameter of Index, which is no column and stays.

**Open in A1**

- **Six products:** FRV 8 of 9 renamings (all but `prem_term_y`), `duration_mth_init` among them with the core column below, Index 2 of 4 (`duration_init` and `prem_term_y` are built), Sofort 11 and the unit of `annuity_pp_init`, RLV 1 of 4 (`surplus_form`), BU 9, Pflege 6; with the fifth determination, `defer_years` of Sofort becomes `deferment_period_m`.
- **The core columns still to convert:** `duration_mth_init` (FRV, Sofort, BU, Pflege; decision 1), `karenz_months` (BU, Pflege).
- **Core cells that wait for their products.** `pup_m()` for FRV (`pup_month`, month from 0), `guarantee_period_m()` and `deferment_period_m()` for Sofort (`guar_years`, `defer_years`): each product is added to the entry in `CORE_CELLS` and keeps or gets the cell of its old name as the conversion. FRV reads `dynamik_rate` and Sofort `annuity_pp_init` in a product cell: by decision 3 the read of `dyn_rate` and of `annuity_pp_init` then stands in the core, and Basis and RV go on reading the two columns in their formulas (decision 4).
- **BU and the frame start.** BU's docstrings, `docs/core.md` ("The outputs and checks") and a comment in `tests/test_check_tol_probe.py` give as the reason for BU's own frames that its model point carries no column of the elapsed years, so that the core's `t_start()` is not defined there. Once BU's column is `duration_m_init`, the core's `duration_init()` and `t_start()` evaluate on BU. The commit that renames the column has to restate the reason (BU counts `t` from the valuation month, the core's `t_start()` is the month from issue) and must not let BU's frames derive.
- **Pinned counts.** Every commit that adds or removes a cell moves the pairs in `tests/test_core_quota.py` (every product but Index is pinned there as a pair), the constants of `tools/measure_marginal.py`, the figures `tests/test_measure_marginal.py` derives from them (the product counts of Basis and RLV among them) and the default M in `README.md`.
