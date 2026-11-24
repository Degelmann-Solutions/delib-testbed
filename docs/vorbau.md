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
| A1 | Rename columns and unify time | begun: KLV, Basis, Riester, RV, FRV, Index and Sofort built, with the core columns they carry in every product that has them; three products open (RLV, BU, Pflege) |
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

Begun. Built are the first seven products of the renaming table: the Kapitallebensversicherung, the Basisrente, the Riester-Rente, the klassische Rentenversicherung, the fondsgebundene Rentenversicherung, the Indexpolice and the Sofortrente, each with the columns of other products that a core column of its own carries along. What is missing stands under "Open" at the end of this section.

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
| `guarantee_period_y` (Basis), `rentengarantie_years` (Riester), `rgz_years` (RV), `guar_years` (Sofort), *Rentengarantiezeit* in years | `guarantee_period_m`, in months | Basis, Riester, RV, Sofort | 12 × old | core `guarantee_period_m()` | the product's cell of the old name, `guarantee_period_m() // 12` |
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
| `duration_mth_init`, completed policy months | `duration_m_init` | FRV, Sofort, BU, Pflege | kept | core `duration_m_init()`; the core's read cell `duration_mth_init()` went | none: the four count in months and call the read cell (`t_start` of FRV, Pflege and Sofort, `clock_offset_mth` and `expenses` of BU) |
| `dynamik_rate` | `dyn_rate` | FRV | kept | core `dyn_rate()`, new; FRV's read cell `dynamik_rate` went | none |
| `pup_month`, policy month from 0 from which the contract is paid up, 0 = never | `pup_m` | FRV | old + 1, 0 stays 0 (point 7: 121) | core `pup_m()` | FRV `pup_month() = pup_m() - 1`, 0 for 0 |
| `db_form`, values `prem_return`, `fund`, `pct_fund`, `sum_assured` | `death_benefit_form`, values `premium_refund`, `account`, `pct_account`, `sum` | FRV | every row, by the four pairs | FRV `death_benefit_form()`, which accepts the four new values; was `db_form()` | none; `db_floor_pp` compares the new values |
| `units_init` | `fund_units_init` | FRV | kept | core `fund_units_init()`, new; FRV's read cell `units_init` went | none |
| `topup_month`, policy month from 0 of the *Zuzahlung*, 0 = none | `topup_m`, policy month from 1 | FRV | old + 1, 0 stays 0 (point 9: 121) | core `topup_m()`, new | FRV `topup_month() = topup_m() - 1`, 0 for 0 |
| `wd_month`, policy month from 0 of the *Teilentnahme*, 0 = none | `wd_m`, policy month from 1 | FRV | old + 1, 0 stays 0 (point 9: 241) | core `wd_m()`, new | FRV `wd_month() = wd_m() - 1`, 0 for 0 |
| `ablauf_flag`, truth value | `glide_rule_id`, key of `glide_rule_table.csv` | FRV | `False` → `none`, `True` → `standard` (point 8) | FRV `glide_rule_id()`, checked against the table's keys | FRV `ablauf_flag()`, the rule's column `glide` |
| `guar_locked_init` | `lockin_pp_init` | Index | kept | core `lockin_pp_init()`, new; Index' read cell `guar_locked_init` went | none |
| `prem_gross_cum_pp_init` | `prem_cum_pp_init` | Index | kept | core `prem_cum_pp_init()`, new, for Index and for FRV, whose own cell of that name went | none |
| `defer_years`, deferment in years | `deferment_period_m` | Sofort | 12 × old (point 6: 60) | core `deferment_period_m()` | Sofort `defer_mths() = 12 × (deferment_period_m() // 12)`, the months of the whole years, as before |
| `refund_form`, values `none`, `full` | `annuity_death_form`, values `none`, `premium_refund_less_annuity` | Sofort | `full` → `premium_refund_less_annuity` (points 3, 6) | Sofort `annuity_death_form()`, which accepts the two values; was `refund_form()` | none; the formulas compare `none` |
| `surv_pct` | `survivor_share` | Sofort | kept | core `survivor_share()`, new; Sofort's read cell `surv_pct` went | none |
| `surv_age`, `surv_birth_year`, `surv_sex` | `issue_age2`, `birth_year2`, `sex2` | Sofort | kept | in Sofort's overrides `issue_age`, `birth_year` and `sex`, at `life = 2` | none |
| `ann_freq`, instalments a year | `annuity_freq`, the frequency as a word | Sofort | 12 → `monthly`, 4 → `quarterly` (point 7), 2 → `half_yearly` (point 11), 1 → `annual` (point 8); `ann_freq_table.csv` is keyed by the word and carries `instalments` | Sofort `annuity_freq()`, checked against the table's keys | Sofort `ann_freq()`, the table's `instalments` at the frequency |
| `payment_timing` | `annuity_timing` | Sofort | kept (`advance`, `arrears`) | Sofort `annuity_timing()`; was `payment_timing()` | none |
| `surplus_form` | `surplus_use_payout` | Sofort | kept; the key column of `surplus_scale_table.csv` renamed with it | Sofort `surplus_use_payout()`; was `surplus_form()` | none |
| `annuity_pp_init`, guaranteed instalment | `annuity_pp_init`, guaranteed annuity of a year | Sofort (point 10) | old × instalments a year (5160.00, was 430.00) | core `annuity_pp_init()`, new | Sofort `annuity_inst_pp_init() = annuity_pp_init() / ann_freq()`, the instalment; was Sofort's `annuity_pp_init()` |

The model point tables of KLV, Basis, Riester, RV, FRV, Index and Sofort carry no old name of the renaming table any more. No column of these seven products stayed in its unit under the rule without exception.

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
| `duration_m_init` (KLV, Basis, Riester, RV, Index, RLV) | `// 12` | the months of the policy year begun at the valuation date are dropped; the frame opens at the last anniversary |
| `duration_m_init` (FRV, Sofort, BU, Pflege) | none | these four count the elapsed duration in months; every value is computed as it stands |
| `policy_term_m` | `// 12` | the months beyond the last whole year of the term are dropped |
| `prem_term_m` | `// 12` | the months beyond the last whole year are dropped; in KLV and RLV a value below 12 gives 0 years and fails the check `1 <= prem_term`, as 0 years did; in RV, FRV and Index it gives 0 years without a check, as 0 did |
| `pup_m` (KLV) | `(pup_m - 1) // 12`, 0 for 0 | a month inside a policy year is computed as the election at the end of the year before; the months 1 to 12 give 0, never: KLV's formulas know no election before the end of policy year 1 |
| `pup_m` (Riester) | `max(0, (pup_m - 1 - duration_m_init) // 12)`, −1 for 0 | a month inside a projection year is computed as paid-up from the start of that year; a month at or before the valuation date gives 0, paid-up from the outset |
| `pup_m` (RV) | `(pup_m - 1) // 12 + 1`, 0 for 0 | a month inside a policy year is computed as paid-up from the start of that year; the months 1 to 12 give year 1 |
| `pup_m` (FRV) | `pup_m - 1`, 0 for 0 | none for a month from 2 on; month 1, paid-up from inception, gives 0, never: FRV's formulas spend the frame month 0 as the sentinel |
| `topup_m`, `wd_m` (FRV) | `- 1`, 0 for 0 | none for a month from 2 on; month 1 gives 0, none, for the same reason |
| `deferment_period_m` (RV) | `// 12` | the months beyond the last whole year of the deferment are dropped; the *Rentenbeginn* falls at the end of the last whole year |
| `deferment_period_m` (Sofort) | `12 × (deferment_period_m // 12)` | the same: Sofort counts the deferment in months, but in the months of its whole years, as the column in years gave them; the first instalment falls at the end of the last whole year |
| `guarantee_period_m` (Basis, Riester, RV, Sofort) | `// 12` | the months beyond the last whole year of the *Rentengarantiezeit* are dropped; a period below 12 months is none |
| `zuzahlung_end_m` (Basis) | `// 12` | a last month that does not close a policy year is computed as the end of the year before; the *Zuzahlung* of the policy year begun is not paid |
| `annuity_pp_init` (Sofort) | `/ ann_freq()`, a division of floats | no rounding to a unit: the instalment is the float nearest to the annual amount over the instalments a year, so an annual amount that is no instalment times the instalments is computed with that quotient |

**Decisions of the build** (taken without asking)

1. *One commit per column, and the two duration columns are two commits.* `duration_init` (years, six products) and `duration_mth_init` (months, four products) both become `duration_m_init`, but they are two columns with two core cells today. One commit converted the six tables in years. A second renamed the header of the four tables in months, had their product cells (`t_start` of FRV, Pflege and Sofort, `clock_offset_mth` and `expenses` of BU) call `duration_m_init()` in place of `duration_mth_init()`, removed the core cell `duration_mth_init` with its entry in `CORE_CELLS` and listed `duration_m_init` for all ten products. Between the two the core carried both read cells.
2. *The premium term is one column and two derived cells.* `prem_term` (KLV, RLV) and `prem_term_y` (RV, FRV, Index) are both `prem_term_m`, read in the one core cell `prem_term_m()`. `prem_term()` and `prem_term_y()` are both `prem_term_m() // 12` and differ in the check only `prem_term()` holds.
3. *The read of a common column stands once, in the core.* The renaming table names the product's cell as the read cell. A common column that several products get is read in a core cell of its name (departure 1), and each product keeps the cell of its old name as the conversion: `pup_m` (KLV, Riester, RV, FRV), `guarantee_period_m` (Basis, Riester, RV, Sofort), `deferment_period_m` (RV, Sofort), `prem_term_m`. The same holds where no unit changes and a product read the column in a cell: `av_pp_init`, `av_sur_pp_init`, `rf_guar_pp`.
4. *Formulas that read a column themselves keep doing so.* Basis and RV read most of their columns in the formulas, without a read cell. A pure rename changes the name there and adds no cell, so `rf_guar_pp`, `av_pp_init` and `av_sur_pp_init` are read through the core's cell in one product and in the formula in another. Stage A2, which builds the checked read of the common columns in the core, has to decide whether every read goes through it.
5. *Cells of Index and KLV went with Riester's renames.* Index' `av_pp_init` and KLV's `av_sur_pp_init` had the core's name and formula once the core cell stood, and a product cell of a core cell's name is an override that needs a reason; both products derive the core's cell. KLV's docstring of the cell, which gave point 10's opening balance and the reason the balance is no part of the *Deckungsrückstellung*, went with it.
6. *`option_table.csv` of Basis keeps its key in years.* The table's rows `guarantee_period` are keyed by the years of the *Rentengarantiezeit* (0, 10, 20), and `rf_option_factor()` forms the key from `guarantee_period_y()`. The renaming table asks for the rows of a table keyed by a converted column to be converted too; the key was left in years, because with a key in months every period that is no multiple of 12 would find no row, where it is now rounded down like everywhere else.
7. *RV's deferment is a period in months, not an age* (the fifth determination): `aufschub_y` became `deferment_period_m`, not `ret_age`. The core's `ret_age()`, which reads a column RV does not have, stays unused in RV until A2 gives RV the column.
8. *The values of RV's `death_benefit_form`* are compared as text in `db_base_pp` and `db_pp` and nowhere else in the repository; no test and no other table names them. The switch `db_incl_surplus` stays.
9. *RLV's override of `smoker_codes` is removed.* With `R` as the core's code of a smoker the override returned what the core returns, and its reason no longer held. RLV derives the cell.
10. *The old names in the prose.* See point 7 of the first pattern. The review of stage A6 has to decide whether a document may go on naming the derived cells `duration_init`, `policy_term`, `prem_term`, `prem_term_y`, `bfz_year`, `bfs_year`, `pup_year`, `aufschub_y`, `rgz_years`, `rentengarantie_years`, `guarantee_period_y` and `zuzahlung_end_dur`, which are no column names any more.
11. *The `run.py` of a product* that printed a converted column from the model point prints the derived cell (RV: `duration_init()`, `prem_term_y()`, `aufschub_y()`, `rgz_years()`; Basis: `zuzahlung_end_dur()`, `guarantee_period_y()`), so its output reads as before.
12. *Local names that a changed read left unused* were removed with it: `mp = model_point()` in RV's `beitragssumme`, `expenses_maint`, `pols_annuity`, `check_annuity_guarantee_resid`, `spread_diff_pp` and `lapse_rate`.
13. *Which read goes to the core.* Decision 3 is applied to every read cell of a common column that only reads, also where one product alone reads the column through a cell today (departure 1): `dyn_rate`, `fund_units_init`, `topup_m`, `wd_m` (FRV), `lockin_pp_init` (Index), `prem_cum_pp_init` (Index, FRV), `survivor_share`, `annuity_pp_init` (Sofort) are new core cells, each listed in `CORE_CELLS` for the products that execute it. A read cell that checks the value against the product's own values or table stays a product cell under the new name: `death_benefit_form` (FRV), `glide_rule_id` (FRV), `annuity_death_form`, `annuity_freq`, `annuity_timing`, `surplus_use_payout` (Sofort). Their value lists are per class in the schema; stage A2, which builds the value lists as data and the check in the core, has to decide whether these checks go there. Sofort's `issue_age2`, `birth_year2` and `sex2` are read in the formulas of its overrides `issue_age`, `birth_year` and `sex`, as before; RLV has a product cell `issue_age2` of its own, so no core cell of that name was added.
14. *The docstring of a read cell that went.* What the docstring of a removed product read cell said of the product (a level, a shipped point, a reason) stands in the docstring of the cell that calls the core's read: FRV's `dynamik_factor`, `units_pp` and `prem_cum_end_pp`, Index' `credit_cum_pp` and `prem_gross_cum_pp`, Sofort's `payment_factor`.
15. *FRV's rule table of the Ablaufmanagement.* `glide_rule_table.csv` is a new input file of FRV with the two rows the renaming table names, `none` and `standard`, a column `glide` (0, 1) that says whether the rule glides, and a `provenance` per row. `Data` reads it (`glide_rule_table`, `glide_rule_table_dict`, the Reference `glide_rule_file`); `glide_rule_id()` refuses a key the table does not hold, and `ablauf_flag()`, the cell the formula calls, reads `glide`. Length and target of the glide stay the items `glide_months` and `mmkt_return_ann` of the parameter files: moving them into the rule table would change where a formula reads them, which is no part of a renaming. The key `standard` is the proposal of the renaming table.
16. *Sofort's frequency table.* `ann_freq_table.csv` is keyed by `annuity_freq`, the words of `prem_freq`, and got a column `instalments` (12, 4, 2, 1), without which the word gives no number; the file keeps its name. `Data.ann_freq_table_dict` took the place of `ann_freq_table_keys`. `ann_freq()` stays the instalments a year every formula counts in.
17. *Sofort's instalment cell has a new name.* The column `annuity_pp_init` keeps its name and changes its unit, so the core's read cell of the annual amount has the name Sofort's cell of the instalment had. Sofort's cell is `annuity_inst_pp_init()`, after the scheme of the premium amounts (`inst`, an instalment), and `annuity_guar_pp`, `check_equivalence_resid` and `check_equivalence` call it.
18. *Name and values in one commit.* `db_form`, `ablauf_flag`, `refund_form` and `ann_freq` were renamed and their values rewritten in one commit each; the instruction allows two.
19. *BU's frames keep their overrides.* With `duration_m_init` on BU's model point the core's `duration_init()` and `t_start()` evaluate there, `t_start()` to 0 for every point, because BU's `clock_offset_mth` is the elapsed months. The reason of BU's `result_cf`, `result_states` and `check_net_cf` is restated in their docstrings, in `docs/core.md` and in the comment of `tests/test_check_tol_probe.py`: BU counts `t` from the valuation month and opens its frames at `t = 0`. The three overrides now differ from the core's cells in the literal 0 where the core calls `t_start()`; whether they derive is a change of BU's cells and of its core quota and was left alone.
20. *Line references.* An override reason cites a line of a product document (`model.md:369`). The two rows of `glide_rule_table.csv` in FRV's `model.md` moved three cited lines; a commit of its own, with `Fixes:`, set the references right. Every other document edit of this session keeps the number of lines.

**Where the schema and the code lie apart**

- The renaming table could be built as written for KLV, Basis, Riester, RV, FRV, Index and Sofort, the conversions and the rules to convert back included, with the fifth determination in place of RV's point 3 and of Sofort's point 1.
- `smoker`: the schema counts it among the columns a core cell reads and names "the place that maps the code to the table". KLV has no such place: its `smoker` is read by `run.py` only and feeds no formula. The place is RLV's `mort_table_smoker`, which maps `R` already.
- Riester's `bfs_year`: the build follows the reading of the renaming table. The docstring called the value a period index `t`; the formulas compare it with the projection year `k` from the valuation date, so the first paid-up contract month is twelve times the completed contract years plus the index, plus one. An objection to the rule to convert back, built as the table states it: with a `duration_m_init` that is no multiple of 12 the frame opens at the last anniversary, and `(pup_m - 1 - duration_m_init) // 12` then counts from the valuation date and not from the frame's start, so that it can give the projection year before the one the month lies in; `(pup_m - 1) // 12 - duration_init()` would count from the frame's start. The two agree on every multiple of 12, the shipped points included.
- `zuzahlung_end_m`: the rounding down, which the instruction sets for every column, drops a *Zuzahlung* the column covers: a last month inside a policy year lies after the first month of that year, in which the year's *Zuzahlung* is paid. Rounding up would pay it. Built as instructed.
- FRV's months from 1: the convention of the schema makes an event at inception, policy month 1, a value the table can state. FRV's formulas spend the frame month 0 as the sentinel for never and none, so `pup_m`, `topup_m` and `wd_m` = 1 are accepted and computed as 0, never. Built as the table states it.
- Index' `prem_cum_pp_init`: the repository names a premium amount before the *Ratenzahlungszuschlag* with `gross` (`docs/core.md`, "The premium amounts"), and Index' column holds the premiums paid before it, the base of its *Beitragsgarantie*; FRV's and RV's column of the common name holds the premiums as paid. The renaming table calls the rename pure. Built as stated; the one column now has two meanings by product, which `docs/core.md` and the core cell's docstring say.
- Sofort's `annuity_death_form`: the formulas compare the value `none` only, so `premium_refund_less_annuity` stands in the check of the read cell and in no branch.
- Sofort's `annuity_freq`: the renaming table changes the key of `ann_freq_table.csv` and names no column for the number of instalments, which the key was (decision 16).
- Sofort's `lives` (2 on points 4 and 5) is a new column and belongs to stage A2.
- The "places concerned" of the renaming table are a word search and list every cell whose text holds the old name, docstrings included. What had to change beyond the list were the pinned counts (point 6 of the first pattern), which the list does not know, the tests `tests/test_runner.py` (`duration_init`), `tests/test_core.py` (the test of the valuation date), `tests/test_core_frequencies.py` (`zuzahlung_end_dur`), `tests/test_tables.py` (`aufschub_y`, `rentenfaktor_guar`), and the product cells of Index and KLV of decision 5. `tests/test_core_literals.py` names `rentenfaktor_guar` as a parameter of Index, which is no column and stays. For FRV, Index and Sofort: `tests/test_core_lookups.py` (the products' dict cells, with the two tables), `tests/test_core_frequencies.py` (Sofort's frequency keys and the probe of a frequency outside the table), `tests/test_core_projection.py` and `tests/test_tables.py` (`surv_pct`, `surv_age`), `tests/test_provenance.py` through the row of the new file in FRV's `UPSTREAM.md`, which has to begin with `added:`, and `tests/test_check_tol_probe.py` (BU). The row `ann_freq` that `tests/test_core_literals.py` names is the parameter of Basis and Riester and stays.

**Open in A1**

- **Three products:** RLV 1 of 4 renamings (`surplus_form` → `surplus_use`, with the value `keine` → `none`), BU 8 of 9 (all but `duration_mth_init`), Pflege 5 of 6 (all but `duration_mth_init`).
- **The core column still to convert:** `karenz_months` → `karenz_m` (BU, Pflege), one commit for both.
- **Core cells that wait for their products.** `dyn_rate()` for BU (`beitragsdyn_rate`, read in a product cell). BU's `leistungsdyn_rate` and Pflege's `leistungsdynamik` both become `annuity_esc_rate` and are both read in a product cell: by decision 13 the read stands once, in a new core cell, which the first of the two commits adds and the second uses. `prem_current_pp` (BU) and `claim_duration_m_init` (BU) are common columns too.
- **Checks on the product's values stay product cells** (decision 13): `claim_status` of BU and Pflege, whose values `aktiv` and `leistung` are compared as text in formulas and, by the name of a test, may key Pflege's care table.
- **Tests that name what is still to rename:** `tests/test_tables.py` compares RLV's `surplus_form()` with `keine`; `tests/test_core_frequencies.py` names BU's `prem_gross_level_std_pp`; `tests/test_core_bu.py` names `status` and `leistungsdyn_rate`, `tests/test_core_pflege.py` `status`, `karenz_months` and `wartezeit_months`, and `CORE_CELLS` in `tests/test_core.py` the cell `karenz_months`.
- **Key columns of further tables:** `occupation_table.csv` (BU, `berufsgruppe`) and `benefit_scale_table.csv` (Pflege, `staffel_id`) are renamed with their columns; a file that is still byte-identical to upstream then needs its row under "Changed in phase 3" of `UPSTREAM.md` (as Sofort's `surplus_scale_table.csv` got one).
- **Pinned counts.** Every commit that adds or removes a cell moves the pairs in `tests/test_core_quota.py` (every product but Index is pinned there as a pair), the constants of `tools/measure_marginal.py`, the figures `tests/test_measure_marginal.py` derives from them (the product counts of Basis and RLV among them) and the default M in `README.md`.
- **Line references.** A row or a line added to a product's `model.md` or `technical-notes.md` moves the lines the override reasons cite (decision 20); an edit that keeps the number of lines does not.
- **Value lists as data.** The values the product cells of decision 13 accept are literals in their formulas, as they were. Stage A2 moves the value lists into tables.
