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
| A1 | Rename columns and unify time | built: all ten products; one column stayed in its unit under the rule without exception, `premium_mth` of Pflege |
| A2 | Common columns, read and checked in the core | built: all nine groups in all ten tables, 201 common columns; the check per row and the exact set of columns in the core; "empty" is the text `-` |
| A3 | Class-specific columns | built: 118 new columns in nine products, described in each product's `schema_columns.csv`, the neutral value in every row; KLV has none |
| A4 | Result columns | built: 97 new result columns in the ten result tables, each zero in every month; the 18 quantities several classes carry are cells of the core, the 31 of one class cells of its product |
| A5 | New shipped points and tests | built: ten schema points behind the points of every table, 100 in all, each with values that are not neutral in the new columns of one group; tests of acceptance, of refusal and of equality over a second run |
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
- **Departure 1 is not yet recorded in `docs/core.md`;** stage A2, which builds the check in the core, records it. (Recorded with stage A2, in "What enters the core".)
- **`docs/core.md`, "Measuring rules", and the measuring tool stand unchanged,** though departure 3 suspends them on this branch.
- **The comparison tool is tried on what this stage has:** the ten products with equal results, and scratch trees for `values equal` and `DIFFERENT`. It has not yet met a commit that adds result columns (A4) or points (A5), nor one that changes `uv.lock`.

### A1

Built, for all ten products of the renaming table, in its order: the Kapitallebensversicherung, the Basisrente, the Riester-Rente, the klassische Rentenversicherung, the fondsgebundene Rentenversicherung, the Indexpolice, the Sofortrente, the Risikolebensversicherung, the Berufsunfähigkeit and the Pflegerente, one commit per renaming and one per core column for every product that carries it. What stays open, and what stage A2 has to know, stands at the end of this section.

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
| `surplus_form`, values `beitragsverrechnung`, `keine` | `surplus_use`, values `beitragsverrechnung`, `none` | RLV | `keine` → `none` (point 12); `nvg_schedule_id` keeps its key `keine` | RLV `surplus_use()`, which accepts the two values; was `surplus_form()` | none; `beitragsverrechnung_rate` compares `none` |
| `status`, values `aktiv`, `leistung` | `claim_status`, values `none`, `claim` | BU | every row, by the two pairs (point 7: `claim`) | BU `claim_status()`, which accepts the two values; was `status()` | none; `seed_claim_dur` and `pols_actv` compare the new values |
| `berufsgruppe` | `occupation_class` | BU | kept (`BG1` to `BG5`); the key column of `occupation_table.csv` renamed with it | core `occupation_class()`, new; BU's read cell `berufsgruppe` went | none |
| `karenz_months`, *Karenzzeit* in months | `karenz_m` | BU, Pflege | kept | core `karenz_m()`; was the core's `karenz_months()` | none: both count in months and call the read cell |
| `leistungsdyn_rate` (BU), `leistungsdynamik` (Pflege) | `annuity_esc_rate` | BU, Pflege | kept | core `annuity_esc_rate()`, new with BU's commit and used by Pflege's; the read cells `leistungsdyn_rate` and `leistungsdynamik` went | none |
| `beitragsdyn_rate` | `dyn_rate` | BU | kept | core `dyn_rate()` | BU `beitragsdyn_rate()`, the effective rate: 0 on the `level` form, else `dyn_rate()`; it stood before and read the column itself |
| `prem_gross_level_std_pp` | `prem_current_pp` | BU | kept (point 13: 2400.0; 0 = from the equivalence) | in the formula `prem_gross_level_pp` | none |
| `wiedereingliederung_months` | `wiedereingliederung_m` (class-specific) | BU | kept | BU `wiedereingliederung_m()`; was `wiedereingliederung_months()` | none |
| `claim_duration_init`, months since the onset | `claim_duration_m_init` | BU | kept (point 7: 8) | core `claim_duration_m_init()`, new; BU's read cell `claim_duration_init` went | none |
| `status`, values `aktiv`, `pg1` to `pg5` | `claim_status`, values `none`, `pg1` to `pg5` | Pflege | `aktiv` → `none`; `pg3` of point 12 kept | Pflege `claim_status()`, which accepts `none` and `pg1` to the top grade of `care_table.csv`; was `status_init()` | none; `pols_ledger` compares `none` |
| `staffel_id` | `benefit_scale_id` | Pflege | kept (`delib_std`, `bahr`); the key column of `benefit_scale_table.csv` renamed with it | core `benefit_scale_id()`, new; Pflege's read cell `staffel_id` went | none |
| `wartezeit_months` | `wartezeit_m` (class-specific) | Pflege | kept | Pflege `wartezeit_m()`; was `wartezeit_months()` | none |

No model point table carries an old name of the renaming table any more; the ten headers were checked against it, with `deferment_period_m` in place of `ret_age` for RV and Sofort (the fifth determination).

**Columns that stayed in their unit** (the rule without exception)

| Column | Product | Unit and name, as before | What the conversion fails on |
|---|---|---|---|
| `premium_mth` | Pflege | the stated premium in euros a month, class-specific, read by Pflege's `premium_mth()` | the common column `prem_current_pp` holds euros a year. Twelve times the monthly amount of point 11, divided by 12 again, is not the float the column holds today, and no annual amount in the table divides back to it; the schema names the case and leaves the column out of the renaming table. The conversion was therefore not built and not run. In A2 Pflege gets `prem_current_pp` with the neutral value 0, read by no formula |

No other column stayed. The monthly amounts `bu_rente_mth` (BU) and `rente_mth` (Pflege) keep their names and units by the schema, which lists them among the columns that are not converted; they were never meant to move.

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
| `karenz_m` (BU, Pflege) | none | the column was in months and the formulas count the *Karenzzeit* in months; every value is computed as it stands |
| `claim_duration_m_init` (BU) | none | months since the onset, as before; every value is computed as it stands |
| `wiedereingliederung_m` (BU) | none | a number of monthly *Renten*, as before |
| `wartezeit_m` (Pflege) | none | months from inception, as before; the gate is `duration_mth(t) < wartezeit_m()` |
| `surplus_use` (RLV), `claim_status`, `occupation_class`, `annuity_esc_rate`, `dyn_rate`, `prem_current_pp` (BU), `claim_status`, `benefit_scale_id`, `annuity_esc_rate` (Pflege) | none | no time and no change of unit: a key, a state, a rate or an amount, read as it stands |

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
21. *The reads of RLV, BU and Pflege.* Decision 13 is applied: `occupation_class` and `claim_duration_m_init` (BU), `benefit_scale_id` (Pflege) and `annuity_esc_rate` (BU, Pflege) are new core cells, each listed in `CORE_CELLS` for the products that execute it, and the product read cells of the old names went. `benefit_scale_id()` returns `str(...)` of the column, as Pflege's cell did. Checks on the product's own values stay product cells under the new name: `surplus_use` (RLV), `claim_status` (BU), `claim_status` (Pflege, against the grades of its care table). The class-specific `wiedereingliederung_m` (BU) and `wartezeit_m` (Pflege) are product read cells under the new name.
22. *BU's `beitragsdyn_rate` stays, as a derived cell.* It was no plain read: it gives 0 on the `level` form and the column otherwise. It keeps name, gate and callers and reads the core's `dyn_rate()` where it read the column, so `dyn_rate()` is executed only on a point of the `dynamik` form. BU's documents name the column `dyn_rate` and keep `beitragsdyn_rate` where they speak of the effective rate.
23. *Pflege's read cell takes the column's name.* `status_init()` is `claim_status()`: the read cell is named like the column, as in BU. The local name `status` in `pols_ledger` stays.
24. *Name and values in one commit* for `surplus_form` of RLV and for `status` of BU and of Pflege, as in decision 18.
25. *`prem_current_pp` is read in the formula,* as `prem_gross_level_std_pp` was (decision 4): `prem_gross_level_pp()` of BU reads the column and no cell was added.
26. *One commit for `karenz_m`,* the core column of BU and Pflege: table headers, the core's read cell, its entry in `CORE_CELLS`, every calling cell of both products, both `run.py`, the test that calls the cell. The open question of `docs/roadmap.md` on BU's branches at K = 0 names the cell as it is now called.
27. *A document of one product that names a column of another* follows in the commit that renames the column: Pflege's `model.md` compares its columns with BU's and names `karenz_m` and `annuity_esc_rate` there.
28. *The descriptions of a point in Pflege's documents* that gave the state as the word `aktiv` (the table of the points, the inputs table of `model.md`) say active and name the value `none`. The drawings of the state chain and the prose keep *aktiv* as the name of the state of the model, which is no value of a column.
29. *Every document edit of this session keeps the number of lines* of `model.md` and `technical-notes.md`, so no line reference of an override reason moved; the two `UPSTREAM.md` got one row each for the renamed key column of a table.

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
- The renaming table could be built as written for RLV, BU and Pflege as well.
- BU's `prem_current_pp`: the column holds the level annual premium before the *Ratenzahlungszuschlag* and before the *Risikozuschlag*, which `prem_gross_level_pp()` multiplies by `rating_factor()`; the old name said so with `gross`, `level` and `std`. The common name says none of it, and the renaming table calls the rename pure. Built as stated; `docs/core.md`, "The premium amounts", keeps the description.
- `annuity_esc_rate` is one column on two clocks: BU steps the annuity in payment by `1 + rate` on each anniversary of the onset, Pflege compounds `(1 + rate)^(1/12)` every month. The core's cell reads the rate; when the annuity steps stays the product's. A point carried from one table to the other means a different schedule.
- Pflege's `claim_status`: the renaming table suspected a further table keyed by the state. There is none: `care_table.csv` is keyed by the number of the *Pflegegrad*, and the read cell builds the values `pg1` to `pg<n>` from the number of its rows.
- The value lists of the schema are wider than what the read cells accept: `claim_status()` of BU accepts `none` and `claim`, of Pflege `none` and the grades of its care table, `surplus_use()` of RLV `beitragsverrechnung` and `none`. A further value of the schema's list raises in the read cell today.
- `occupation_class` and `benefit_scale_id`: the schema's neutral values for the other tables (`standard`, `none`, `all_or_nothing` for BU's scale) are keys of no shipped table. They belong to stage A2.
- The "places concerned" of the renaming table are a word search and list every cell whose text holds the old name, docstrings included. What had to change beyond the list were the pinned counts (point 6 of the first pattern), which the list does not know, the tests `tests/test_runner.py` (`duration_init`), `tests/test_core.py` (the test of the valuation date), `tests/test_core_frequencies.py` (`zuzahlung_end_dur`), `tests/test_tables.py` (`aufschub_y`, `rentenfaktor_guar`), and the product cells of Index and KLV of decision 5. `tests/test_core_literals.py` names `rentenfaktor_guar` as a parameter of Index, which is no column and stays. For FRV, Index and Sofort: `tests/test_core_lookups.py` (the products' dict cells, with the two tables), `tests/test_core_frequencies.py` (Sofort's frequency keys and the probe of a frequency outside the table), `tests/test_core_projection.py` and `tests/test_tables.py` (`surv_pct`, `surv_age`), `tests/test_provenance.py` through the row of the new file in FRV's `UPSTREAM.md`, which has to begin with `added:`, and `tests/test_check_tol_probe.py` (BU). The row `ann_freq` that `tests/test_core_literals.py` names is the parameter of Basis and Riester and stays. For RLV, BU and Pflege: `tests/test_tables.py` (`surplus_use()` and `none`), `tests/test_core_bu.py` (`claim_status` and its values, `annuity_esc_rate()`), `tests/test_core_frequencies.py` (`prem_current_pp`), `tests/test_core_pflege.py` (`claim_status()` with its values and its error text, `karenz_m()`, `wartezeit_m()`), `CORE_CELLS`, the pinned pairs of BU and Pflege in `tests/test_core_quota.py`, and `tests/test_provenance.py` through the rows of the two renamed key columns in `UPSTREAM.md`. `tests/test_runner.py` needed no change: it names RLV's `benefit_schedule_id`, which keeps its name. No mutant count moved: M stays 5,398, M_core 274.

**Open in A1**

Nothing of the renaming table is open. What the stage leaves for later stages:

- **The old names in the prose** (decision 10): the documents go on naming the derived cells, now also BU's `beitragsdyn_rate`. For the review of stage A6.
- **Reads in formulas** (decisions 4 and 25): Basis, RV and BU's `prem_gross_level_pp` read common columns in their formulas, without a core cell.
- **`premium_mth` of Pflege** stays in euros a month (above); A2 adds `prem_current_pp` to Pflege with the neutral value.

**What stage A2 finds**

- **How the table is read.** `Data.model_point_table()` of the core is `pd.read_csv(input_dir() / model_point_file, index_col="point_id")`, with no `dtype`, no `keep_default_na` and no list of columns; no product overrides it. `model_point_table_dict()` is its `to_dict("index")`, and `Projection.model_point()` the selected row, read-only. So the types are what pandas infers per column (a column of whole numbers is `int`, `True`/`False` is `bool`), an empty field and the texts of pandas' default list (`NA`, `N/A`, `NaN`, `nan`, `null`, `NULL`, `None`, `n/a`, `<NA>` and others) are read as NaN, a missing column fails only when a cell reads it, and an unknown column is not noticed. One read has a silent default: the core's `prem_form()` is `model_point().get("prem_form", "regular")`, for the products whose table has no such column (KLV, Riester, BU). The value `none` in lower case, which five tables now carry (`claim_status`, `surplus_use`, `surplus_use_payout`, `annuity_death_form`, `glide_rule_id`), is not in that list and is read as text. A representation of "empty" has to be told apart from all of these.
- **Read cells of the core**, each `model_point()["<column>"]` under the column's name, most with `int`, `float` or `str` around it: `policy_id`, `sum_assured`, `rating_factor`, `scenario_id`, `karenz_m`, `pols_if_init`, `issue_age`, `policy_term_m`, `prem_term_m`, `pup_m`, `guarantee_period_m`, `av_pp_init`, `av_sur_pp_init`, `rf_guar_pp`, `dyn_rate`, `fund_units_init`, `topup_m`, `wd_m`, `lockin_pp_init`, `prem_cum_pp_init`, `survivor_share`, `annuity_pp_init`, `annuity_esc_rate`, `claim_duration_m_init`, `occupation_class`, `benefit_scale_id`, `deferment_period_m`, `issue_year`, `duration_m_init`, `ret_age`, `rechnungszins`. With a check in the core: `prem_freq` (against the keys of the product's `prem_freq_table`), `sex` (`M`, `F`), `smoker` (against `smoker_codes()`), and `prem_form` (`regular`, `single`), and the derived `prem_term` (`1 <= prem_term <= policy_term`).
- **Read cells with a check in a product,** the value list a literal of the formula unless a table is named: KLV `surplus_use`, `unterjaehrig_form`; RLV `surplus_use`, `prem_form` (its override), `lives`, `smoker2`; BU `claim_status`, `premium_form`; Pflege `claim_status` (grades of `care_table.csv`); FRV `death_benefit_form`, `glide_rule_id` (keys of `glide_rule_table.csv`); Index `payoff_form`, `ann_option`; Riester `contrib_form`; Sofort `annuity_death_form`, `annuity_freq` (keys of `ann_freq_table.csv`), `annuity_timing`, `surplus_use_payout`, and its overrides `issue_age`, `birth_year` and `sex`, which read the second life's columns at `life = 2`. A key read without a check fails in the lookup of its table (`occupation_class`, `benefit_scale_id`, `benefit_schedule_id`, `nvg_schedule_id`, `scenario_id`, `cost_group` and the like).
- **Plain read cells of common columns that still stand in a product,** because stage A1 moved a read only with a renaming: RLV `benefit_schedule_id`, `issue_age2`; BU `cover_end_age`; Pflege `prem_end_age`; KLV `bonus_si_init`, `term_bonus_pp_init`; FRV `unit_price_init`, `topup_amount`, `wd_amount`; Index `guar_level`, `prem_gross_level_pp`; Sofort `prem_gross_level_pp`. Whether they go to the core with the checked read is for A2 (decision 13).
- **Tables keyed by a model point column:** `prem_freq_table.csv` (nine products), `occupation_table.csv` (BU, `occupation_class`), `benefit_scale_table.csv` (Pflege, `benefit_scale_id` with `pflegegrad`), `benefit_schedule.csv` and `nvg_schedule.csv` (RLV), `glide_rule_table.csv` (FRV), `ann_freq_table.csv` and `surplus_scale_table.csv` (Sofort, `annuity_freq` and `surplus_use_payout`), beside the cost, scenario and factor tables keyed by the class-specific run keys.
- **Pinned counts.** A cell added or removed moves the pairs in `tests/test_core_quota.py` (every product but Index is pinned as a pair), and where it computes `M_CORE` and `M_PRODUCT` in `tools/measure_marginal.py`, the figures `tests/test_measure_marginal.py` derives from them and the default M in `README.md`; `docs/core.md`, "The core quota", records each step. BU's own bound stays 28 of 148.
- **`tests/test_core.py`** asks every product that is no override to derive a core cell: a core cell named like a product cell needs the product cell gone or its reason in the same commit.
- **Line references.** A row or a line added to a product's `model.md` or `technical-notes.md` moves the lines the override reasons cite (decision 20); stage A2 adds rows to "Model point attributes" of every `technical-notes.md` and has to carry the references along.
- **Value lists as data.** The values the product cells accept are literals in their formulas, as they were. Stage A2 moves the value lists into tables.

### A2

Built, for all nine groups of the schema and all ten tables. Each table carries the 201 common columns, the core reads them checked, and no read cell was added for a new column. What stays open, and what stage A3 has to know, stands at the end of this section.

**What is built**

- **The schema as data.** `core/Core/Data/schema_columns.csv` describes the 201 common columns, one row each: `column`, `group`, `kind` (`key`, `contract`, `state`, `event`, `status`), `type`, the bounds `min`, `above` (a bound the value must exceed) and `max`, `values` (the name of the value list), `empty` (1 where the column may be empty), `neutral`, `meaning`, `provenance`. `core/Core/Data/schema_values.csv` holds the value lists every class shares, `list`, `value`, `provenance`; the keys of a key column are such a list. A product folder holds three files: `schema_values.csv`, the lists the schema gives per class and the lists of the product's own columns; `schema_neutral.csv`, the neutral values of the class; and `schema_columns.csv`, the description of the product's own columns in the form of the core's file. `docs/core.md`, "The schema of the model points", describes files, types and cells.
- **The types** are `int`, `number`, `text`, `list` (a shared list) and `class_list` (a list of the product's class). The technical limits of a column stand in `schema_columns.csv` and in no parameter file.
- **The check per row** stands in the core's `Data`: `schema_paths`, `schema_rows`, `schema_values`, `schema_columns`, `schema_allowed(column)`, `schema_accepts(column, text)` and `model_point_refused()`, all in `CORE_CELLS`. `model_point_refused()` reads the table once more as text and holds every field against its column; the typed read `model_point_table()` stands as it was. A refused point raises in `model_point()` with the message

      model point 2 is refused: column 'issue_age' has the value 'abc', allowed is a whole number >= 0

  with one such clause per refused field, joined by `; `, and `has no value` for a field without one. The runner prints the point as `FAILED point 2: result_cf raised ValueError: model point 2 is refused: …`, exits 1 and runs the other points; the runner itself was not changed. `model_point_table_dict()` leaves refused lines out by reading the table without them, so a text in a number column of a refused line does not change the types of the points that run.
- **The table carries exactly the columns of the schema.** A column of the schema the table lacks, a column neither description names, a column standing twice, an empty line and a `point_id` that is no whole number or stands twice raise for every point of the table.
- **The representation of "empty" is the text `-`.** A column that may be empty (`empty` = 1: `host_policy_id`, `surplus_use_next`, `prem_freq_next`, `annuity_freq_next`, `fund_alloc_next_id`) carries `-` on every shipped point. A field without text, and every text pandas reads as missing (`NA`, `N/A`, `null`, `None`, `nan` and the like), is a missing entry and is refused in every column. `-` was already the value of `smoker2` for "no second life"; in `smoker` and `smoker2` it is a value of the list and not the empty marker.
- **The columns in the tables.** A group's commit appended its columns to every table that lacked them, in the order of the schema, behind what the table had; a column a table carried keeps its place and its values. The tables have 201 common columns and their own: KLV 205 columns, Basis 209, Riester 214, RV 207, FRV 207, Index 207, Sofort 201, RLV 203, BU 208, Pflege 206.
- **The silent default is gone.** The core's `prem_form()` reads `model_point()["prem_form"]`; KLV, Riester and BU carry `regular` on every point.
- **Departure 1** is recorded in `docs/core.md`, "What enters the core".

**The groups**

| Group | Columns | `group` in the file | Lists added |
|---|---|---|---|
| 1.1 keys | 14 | `keys` | shared: `tariff_generation`, `tariff_tier`, `tariff_line`, `layer`, `pension_commitment`, `sales_channel`, the keys of `collective_id`, `surplus_group`, `special_terms_id`, `benefit_exclusion_id`; per class: `tariff_id` |
| 1.2 contract and slices | 6 | `contract` | shared: `slice_kind`, `increment_basis` |
| 1.3 persons, ages and dates | 20 | `persons` | shared: `sex`, `smoker`, `joint_form`, the keys of `occupation_class` |
| 1.4 benefit and premium | 27 | `benefit_premium` | shared: `prem_form`, `frequency`, `rating_kind`, the keys of `premium_pattern_id`, `int_step_id`, `payout_plan_id`, `benefit_schedule_id`, `benefit_scale_id`; per class: `death_benefit_form` |
| 1.5 surplus | 12 | `surplus` | per class: `surplus_use`, `surplus_use_payout` |
| 1.6 status and in-force values | 37 | `status_state` | shared: `pause_effect`; per class: `prem_status`, `claim_status` |
| 1.7 agreed future events | 31 | `events` | shared: `dyn_form`, `dyn_step_form`, `topup_effect` |
| 1.8 annuity and benefit phase | 37 | `annuity_phase` | shared: `rf_form`, `rf_clause`, `annuity_death_form`, `annuity_timing` |
| 1.9 funds and guarantee | 17 | `fund_guarantee` | shared: the keys of `fund_id`, `fund_alloc_id`, `glide_rule_id`, and `guarantee_base`, `guarantee_scope`, `lockin_rule` |

**Values that are derived for the point** (where a table did not carry the column)

| Column | Tables | Value |
|---|---|---|
| `policy_id` | BU, Riester | the text `BU-` or `RIE-` and the `point_id` in six digits |
| `contract_id` | all | the point's `policy_id` |
| `issue_year` | FRV, Index, BU, Pflege | `2027 − duration_m_init // 12`, the valuation year less the completed policy years |
| `issue_year` | RLV | the year of the point's `issue_date` (2026 for new business, 2014 for the in-force point) |
| `birth_year` | all but Sofort | `issue_year − issue_age` |
| `tax_start_year` | all | the point's `issue_year` |
| `sex2` | all but Sofort | the point's `sex` |
| `lives` | Sofort | 2 on the points with a second life (`issue_age2 > 0`, points 4 and 5), 1 otherwise |
| `prem_status` | all | `paying`; `complete` on a point with `prem_form = single` and on every point of Sofort; `paid_up` on Basis' points with `paidup_at_init = 1` (7, 14); `waiver` on the point in claim of BU (7) and of Pflege (12) |
| `claim_status` | the eight tables without the column | `none`; `annuity` on Sofort's points without a deferment (all but 6) and on Basis' point in payment (8) |
| `annuitize_share` | all | 0 in KLV, RLV, BU and Pflege; 1 in Basis and Sofort; `1 − teilkapital_share` in Riester; `1 − kapitalwahl_rate` in RV; 0 where `kapitalwahl` is set and 1 otherwise in FRV; 1 on `ann_option = annuity` and 0 on `cash` in Index |
| `ret_age` | RV, Sofort | `issue_age + deferment_period_m // 12` (the fifth determination) |
| `prem_end_age` | BU | the point's `cover_end_age` |

**Neutral values of a class** (`schema_neutral.csv`; a column the class carried before is not named, its rows keep their values)

| Column | Value by class |
|---|---|
| `tariff_id` | the first value of the class's list: KLV `gemischt`, Basis `basis_klassisch`, Riester `konto_rentenfaktor`, RV `rente_aufgeschoben`, FRV `fonds_rein`, Index `index_select`, Sofort `sofort`, RLV `risiko_konstant`, BU `sbu`, Pflege `staffel` |
| `tariff_generation` | Riester `2022`; `2025` otherwise, from the core's file |
| `death_benefit_form` | KLV, RLV `sum`; Riester `account`; Index `account_min_share`; Basis, Sofort, BU, Pflege `none` |
| `benefit_scale_id` | BU `all_or_nothing`; `none` otherwise |
| `surplus_use` | Basis, Riester, RV `ansammlung`; FRV `fonds`; Index `index_wahl`; BU `beitragsverrechnung`; Sofort, Pflege `none` |
| `surplus_use_payout` | Basis `teildynamisch`; Index `volldynamisch`; KLV, Riester, FRV, RLV, BU, Pflege `none` |
| `prem_status` | Sofort `complete`; `paying` otherwise |
| `claim_status` | Sofort `annuity`; `none` otherwise |
| `topup_effect` | KLV `term`; `benefit` otherwise |
| `guarantee_period_m` | FRV `120`; 0 otherwise |
| `annuity_death_form` | RV, Riester, FRV `guarantee_period`; `none` otherwise |

**Decisions of the build** (taken without asking)

30. *The order of the commits.* One commit built the schema table and the check for the five columns that stood in all ten tables, `point_id`, `sex`, `issue_age`, `duration_m_init` and `pols_if_init`. Nine commits followed, one per group and none split. A last commit closed the check: a table carries exactly the described columns. It stands last because the check for an unknown column can only hold once every column of every table is described, and that needed the description of the products' own columns as well (decision 45).
31. *The check judges the text.* pandas infers the type of a column from all its rows, so one text in a number column turns every value of the column into text. The check therefore reads the table a second time as text and judges each field as it is written; the typed read, with the types every formula has relied on, is not changed. `12.0` is no whole number, `1_000` no number, a field padded with whitespace is refused.
32. *Where the check stands.* The cells stand in the core's `Data`, which the counting command of the mutants and the core quota do not count, and `model_point()` raises for a refused point. No cell was added to a `Projection`, so M stays 5,398, M_core 274, and the pinned pairs of `tests/test_core_quota.py` stand.
33. *A refused point reaches the runner as any point that raises.* The runner was not changed. It takes the points from `model_point_table()`, which keeps every line; the refused point fails in its first read of a column.
34. *Types and bounds* follow the schema's words: an age, a calendar year, a count, a policy month and a number of months are whole numbers from 0; a calendar month is 1 to 12; an amount "≥ 0" is a number from 0; a share is 0 to 1; "greater than 0" is the bound `above`. Without a bound, as the schema says "any" or gives no sign: `point_id`, `contract_date_offset_m`, `rating_age_shift`, `ret_shift_m`, `res_tariff_pp_init`, `manual_adj_pp_init`. `guarantee_m_left_init` is a whole number from −1. No upper bound was set that the schema does not name.
35. *Which lists lie where.* Per class, in the product folder: `tariff_id`, `death_benefit_form`, `surplus_use` (also the list of `surplus_use_next`), `surplus_use_payout`, `prem_status`, `claim_status`. Shared, in the core: every other list, also those for which the schema names the values some classes use (`slice_kind`, `joint_form`, `layer`, `smoker`, `pause_effect`, `topup_effect`), `tariff_generation` as one list, `annuity_death_form`, and one list `frequency` for `prem_freq`, `prem_freq_next`, `annuity_freq` and `annuity_freq_next`. The lists of `death_benefit_form` per class are read off the column "classes" of the schema's table of the forms.
36. *Key tables are value lists.* A key column is checked against a list of `schema_values.csv` like any other; the list is the key's table, with the neutral key and further keys. Where a shipped table of a product holds keys of the column, the list holds those: `occupation_class` (`standard`, `BG1` to `BG5`), `benefit_schedule_id` (`konstant`, `linear_fallend`, `annuitaet_fallend_3pct`), `benefit_scale_id` (`none`, `all_or_nothing`, `delib_std`, `bahr`), `glide_rule_id` (`none`, `standard`). Elsewhere the build set two placeholder keys beside the neutral one, marked as a setting in the `provenance`: `collective_id` (`rahmen_a`, `rahmen_b`), `surplus_group` (`gruppe_a`, `gruppe_b`), `special_terms_id` (`sonder_a`, `sonder_b`), `benefit_exclusion_id` (`ausschluss_a`, `ausschluss_b`), `premium_pattern_id` (`steigend_a`, `fallend_a`), `int_step_id` (`treppe_a`, `treppe_b`), `payout_plan_id` (`plan_a`, `plan_b`), `fund_id` (`fonds_a`, `fonds_b`), `fund_alloc_id` (`mix_a`, `mix_b`). No formula reads a key list, and no table with further columns was made for a key.
37. *The neutral value as data.* The core's file gives the neutral value that holds for every class and leaves it empty where every row states its own. A class that differs says so in its `schema_neutral.csv`, because no file under `core/` may name a product. No cell reads a neutral value; a test holds that each is a value its column accepts.
38. *Numbers are written as the column's type.* A neutral number is `0.0`, `1.0`, `100.0`, a neutral whole number `0`, `1`, `-1`.
39. *`policy_id` of BU and Riester* is a text with a prefix, as in the other tables, so that pandas reads a text and not a number.
40. *`issue_year`.* Derived as the schema says for FRV, Index, BU and Pflege. RLV's points carry an `issue_date` of their own, 1 January 2026 for new business, so their `issue_year` is the year of that date, not 2027 less the duration. The test of the valuation date takes all tables but RLV's and keeps the policy anniversary for the five products whose formulas read a calendar year; BU's point 7, 200 months in force, gets `2027 − 16`.
41. *`surplus_use_payout` where the schema disagrees with itself.* The table of the group gives `none` as the neutral value outside RV and Sofort; the value lists per class name the neutral value first and hold no `none` for Basis and Index. The build follows the lists: `teildynamisch` for Basis, `volldynamisch` for Index.
42. *`joint_form` is `first` everywhere,* as the schema's table says, also on Sofort's two points with a second life, which the model computes as a survivor's annuity; the schema's own remark names `survivor` as Sofort's present behaviour. `sex2` is the first life's sex where the table had none, also in RLV, whose point 10 has two lives.
43. *`annuitize_share`.* The schema gives 0 for KLV and RLV and one less the existing capital-option column for the annuity classes. Basis and Sofort have no such column and get 1; BU and Pflege are neither and get 0. FRV's `kapitalwahl` is a switch and Index' `ann_option` a word; the build read them as 0 or 1.
44. *`deferment_period_m` stands behind `ret_age`* in the group of the annuity and benefit phase. `ret_age` of RV and Sofort is written into the rows; the core's `ret_age()` is still called by no cell of the two.
45. *The products' own columns are described in A2.* "Exactly the columns of the schema" needs every column of a table described. Each product folder therefore got `schema_columns.csv` with the columns its table carried before the stage and that are not common: KLV 4, Basis 8, Riester 13, RV 6, FRV 6, Index 6, Sofort none (the header alone), RLV 2, BU 7, Pflege 5, 57 in all. Their types are the least that holds on the shipped points: an amount or rate a number from 0, a count of months a whole number from 0, a share 0 to 1 where the name says so, a switch written 0 and 1 a whole number 0 to 1, a switch written `True` and `False` the shared list `truth`, a word the list its read cell accepts (`unterjaehrig_form`, `contrib_form`, `payoff_form`, `ann_option`, `premium_form`), and a key of a product's own table (`scenario_id`, `cost_group`, `rf_scenario_id`, `beh_table_id`, `income_id`, `zulage_id`, `rentenfaktor_id`, `index_id`, `elect_id`, `nvg_schedule_id`) and `issue_date` a `text`. Stage A3 adds its rows to these files.
46. *The existing read cells and their checks stand.* No product cell was changed. The schema's check comes first, so a cell's own check is reached only by a value of the schema's list that the cell does not compute (table below).
47. *Plain read cells of common columns stay where they are* (the open question of A1): RLV `benefit_schedule_id`, `issue_age2`; BU `cover_end_age`; Pflege `prem_end_age`; KLV `bonus_si_init`, `term_bonus_pp_init`; FRV `unit_price_init`, `topup_amount`, `wd_amount`; Index `guar_level`, `prem_gross_level_pp`; Sofort `prem_gross_level_pp`; and Basis, RV and BU's `prem_gross_level_pp` read common columns in formulas. Moving them is no part of the stage and would move the pinned counts.
48. *Tests that probed a cell's check* with a value outside the schema's list take a value of the list the cell refuses, or a table without the row: RLV's smoker `N10`, Index' `prem_form` `combined`, a `prem_freq` whose row the scratch table lacks, a frequency the scratch schema admits, Pflege's `pg5` beyond a care table of four grades. The runner's raising points name an unknown `nvg_schedule_id`, a `text` column, where they named an unknown `benefit_schedule_id`. The test that held the cost-table products free of a column `tariff_id`, upstream's name of `cost_group`, lets the common column stand. `tests/test_core_model_points.py` is new and covers the schema, the check and the refusal on scratch copies; the tests of acceptance and refusal per column are stage A5.
49. *The documents.* Every `technical-notes.md` lists the new columns at the end of "Model point attributes", one row each with range, meaning and the value on the shipped points, and a paragraph behind the table says what they are. The rows moved the lines behind the table; of the 193 references `products/<product>/technical-notes.md:<line>` in the products' docstrings and in `docs/core.md`, the 166 that cite a line behind the table were moved with it in each commit, each checked to cite the line it cited before. `UPSTREAM.md` names the groups with their number of columns, not every column. The docstrings of the products' `__init__.py` that count the input CSVs of their `Data` were left: the schema files are read by the core's cells by fixed name and have no filename Reference.
50. *No row of `model.md` was added.* Two sentences that counted the columns of a table (Basis, Riester) and two in the technical notes (RV, Index) say that the common columns stand beside the tariff's own.

**Where the schema's lists and the read cells lie apart**

The check accepts every value of the schema's list. A read cell that guards a formula accepts what the formulas compute; a value in the list and outside the cell's set passes the check and raises in the cell when it is read.

| Column | Read cell | The cell accepts | The schema's list holds beside it |
|---|---|---|---|
| `smoker` | core `smoker()` | `N`, `R` | `-`, `N10`, `NN` |
| `smoker2` | RLV | `N`, `R`, `-` | `N10`, `NN` |
| `prem_form` | core `prem_form()`, RLV's override | `regular`, `single` | `combined` |
| `prem_freq` | core `prem_freq()` | the keys of the product's `prem_freq_table.csv`, all four in the nine tables | nothing; Sofort has no such table and carries `annual` |
| `surplus_use` | KLV | `ansammlung`, `bonus`, `beitragsverrechnung` | `bar`, `todesfallbonus`, `dauerabkuerzung`, `fonds`, `erlebensbonus` |
| `surplus_use` | RLV | `beitragsverrechnung`, `none` | `todesfallbonus`, `bonus`, `ansammlung` |
| `claim_status` | BU | `none`, `claim` | `claim_pending`, `claim_limited`, `runoff`, `au_claim` |
| `claim_status` | Pflege | `none`, `pg1` to the top grade of `care_table.csv` | `ps1` to `ps3`, `claim_pending` |
| `death_benefit_form` | FRV | `account`, `premium_refund`, `pct_account`, `sum` | `min_invest`, `survivor_rank` |
| `death_benefit_form` | RV, in the formulas | `premium_refund`, `reserve`, `max` | `none`, `premium_refund_plus_surplus` |
| `surplus_use_payout` | RV, in the formula | `konstant`, `teildynamisch`, `volldynamisch` | `fallend`, `zusatzdynamik` |
| `surplus_use_payout` | Sofort | `none`, `konstant`, `teildynamisch`, `volldynamisch` | `fallend`, `gewinnrente_dynamik`, `rentenerhoehung`, `bar` |
| `annuity_death_form` | Sofort | `none`, `premium_refund_less_annuity` | the six further forms |
| `occupation_class` | BU, the lookup in `occupation_table.csv` | `BG1` to `BG5` | `standard` |
| `benefit_scale_id` | Pflege, the lookup in `benefit_scale_table.csv` | `delib_std`, `bahr` | `none`, `all_or_nothing` |

The lists agree with the cells for `sex`, `lives` (1, 2), `annuity_freq` and `annuity_timing` of Sofort, `glide_rule_id` of FRV, `benefit_schedule_id` of RLV and the lists of the products' own columns. In the eight tables that got `claim_status`, `prem_status` and the other status and form columns new, no cell reads them. Conditions between columns stay unchecked: the core's `prem_term()` still holds `1 <= prem_term <= policy_term`, RLV's `smoker2` its rule for two lives, and nothing holds `lives`, `issue_age2` and `joint_form` together.

**Open in A2**

- **Nothing of the 201 columns is open.** Every group is in every table.
- **The products' own descriptions are a first form** (decision 45): the bounds are generous, and a key of a product's own table is a `text` that only the lookup refuses. Stage A3 or the review of A6 may tighten them.
- **`schema_neutral.csv` is read by no cell.** Stage A5, which sets columns to neutral in a second run, is its first reader.
- **Objections kept with the columns** (the instruction asks for the column and the objection): the neutral values of decisions 41 to 43; `tariff_id` is upstream's name of the cost key in Basis, RV and FRV, now `cost_group`, and returns with another meaning; `ret_age` and `deferment_period_m` state one fact twice in RV and Sofort, and nothing holds them together; `prem_end_age` of BU repeats `cover_end_age`; `birth_year` of Sofort is a column its overrides read, in the nine other tables a derived value no cell reads, while Basis, RV and Riester compute the birth year in a cell.
- **A text field with a comma or a quote** in a model point table was not tried; the tables hold none.
- **Line numbers of a refusal.** `model_point_refused()` counts the lines of the file as pandas reads them; a quoted field with a line break would shift them. No table holds one.

**What stage A3 finds**

- **Where a class-specific description goes.** `products/<product>/schema_columns.csv` exists in every product folder, with the twelve columns of the core's file (`column,group,kind,type,min,above,max,values,empty,neutral,meaning,provenance`) and one row per column of the product's own; Sofort's holds the header alone, KLV's needs no new row. A new column gets a row there (`group` is `class`), its neutral value in `neutral`, and the column goes to the end of the product's `model_point_table.csv` with that value in every row. The core's check reads the file already; no code is needed for a new column, and a column in the table without a row, or a row without the column, fails every point of the product.
- **Value lists of a class-specific column** are rows of the product's `schema_values.csv` (`list,value,provenance`), named in the column's `values`, with the type `class_list`; a list every class shares is a row group of the core's `schema_values.csv` with the type `list` (`truth` holds `True` and `False`). A column that may be empty has `empty` = 1 and carries `-`.
- **A name can stand in one description only.** A class-specific column named like a common one raises when the files are read.
- **Tests.** `OWN_COLUMNS` in `tests/test_core_model_points.py` pins the number of own columns per product and moves with each product's commit. `tests/test_provenance.py` needs no new row in `UPSTREAM.md` for the three schema files, which are listed; the rows of `schema_columns.csv` and `model_point_table.csv` there name the columns and have to follow.
- **The documents.** New rows of "Model point attributes" go to the end of the table, before the paragraph on the common columns or behind the tariff's own rows; every row added moves the cited lines behind it, and the references `products/<product>/technical-notes.md:<line>` have to follow in the same commit.
- **The typed read.** A new column must not change how pandas types an existing one; appended columns do not. A column of whole numbers is read as `int`, one written `True`/`False` as `bool`, and `-` makes a column text.

### A3

Built, for the nine products with new columns of their class; the *Kapitallebensversicherung* has none. One commit per product, in the order of the schema, and one commit that repaired a line range in four of them. What stays open, and what stage A4 has to know, stands at the end of this section.

**What is built**

- **The columns.** Each product's `model_point_table.csv` carries the new columns of its class at its end, in the order of the schema, every row with the neutral value; `schema_columns.csv` of the product describes them behind the columns the table carried before, `group` being `class`, with type, bounds, list, neutral value and meaning; `schema_values.csv` of the product holds their lists. No code was added: the core's check read the product's file already. No read cell was added and no formula reads a new column.
- **The documents.** Every `technical-notes.md` lists the new columns as the last rows of "Model point attributes", with range, meaning and neutral value, and the paragraph behind the table names them; the references `products/<product>/technical-notes.md:<line>` behind the rows moved with them. `UPSTREAM.md` names the columns in the rows of `model_point_table.csv`, `schema_columns.csv`, `schema_values.csv` and `technical-notes.md`. `model.md` of Basis and Riester and the opening sentence of the attributes of RV and Index, which count columns, name the new ones. `docs/core.md` says what the products' files hold.
- **The test** `OWN_COLUMNS` in `tests/test_core_model_points.py` holds the number of own columns per product.

**The counts**

| Product | New columns of the class | Own columns | Columns of the table | Schema, section 6, plus `deferment_period_m` |
|---|---|---|---|---|
| KLV | 0 | 4 | 205 | 205 |
| Basis | 8 | 16 | 217 | 217 |
| Riester | 11 | 24 | 225 | 225 |
| RV | 3 | 9 | 210 | 210 |
| FRV | 6 | 12 | 213 | 213 |
| Index | 14 | 20 | 221 | 221 |
| Sofort | 7 | 7 | 208 | 208 |
| RLV | 18 | 20 | 221 | 221 |
| BU | 27 | 34 | 235 | 235 |
| Pflege | 24 | 29 | 230 | 230 |
| All | 118 | 175 | 2185 | 2185 |

No count departs from the schema: each table has the columns of section 6 and one more, the common column of the fifth determination.

**The columns per product** (type and bounds as in `schema_columns.csv`; the neutral value in brackets where it is not 0)

| Product | Columns |
|---|---|
| Basis | `certified` (0 or 1; 1), `marital_status` (list; `unknown`), `child_birth_year`, `di_claim_end_age`, `di_lifelong` (0 or 1), `guarantee_form` (list; `continue`), `pols_gtd_init`, `surv_ann_pp_init` |
| Riester | `zulage_cum_pp_init`, `pool_gefoerdert_pp_init`, `pool_ungefoerdert_pp_init`, `guar_carve_out_cum_pp_init`, `guar_reduction_pp_init`, `wd_kind` (list; `none`), `wd_repay_m`, `wd_repay_amount`, `zulage_delay_extra_m` (0 to 24), `commute_defer` (0 or 1), `successor_switch_m` |
| RV | `refund_base_pp_init`, `av_spread_diff_pp_init`, `transition_annuity_m` |
| FRV | `fund_switches_used_init`, `guarantee_fee_ann`, `annuity_phase_form` (list; `conventional`), `subsidy_pp_ann`, `index_choice` (list; `none`), `index_cap` |
| Index | `index_month` (1 to 12; 1), `index_m_elapsed_init` (0 to 11), `index_ytd_return_init` (any number), `elect_w_init` (0 to 1; 1.0), `elect_step` (list of numbers), `index_id2` (key, may be empty; `-`), `index_share2` (0 to 1), `index_id_next` (key, may be empty; `-`), `index_switch_m`, `fx_factor_on` (0 or 1), `guar_sv_table_id` (key; `none`), `av_prem_ytd_pp_init`, `av_min_pp_init`, `sockel_cum_pp_init` |
| Sofort | `refund_pct` (0 to 1; 1.0), `surrender_in_deferral` (0 or 1), `annuity_start_offset_m`, `commute_guar_share` (0 to 1), `no_realisation` (0 or 1), `care_uplift_pct`, `foreign_payee` (0 or 1) |
| RLV | `sum_current_init`, `loan_rate_agreed`, `loan_repay_rate`, `repay_free_m` (0 to 60), `schedule_change_m`, `smoker_next` (shared list `smoker`, may be empty; `-`), `smoker_change_m`, `occupation_next` (shared list `occupation_class`, may be empty; `-`), `convert_m`, `suicide_clock_start_m`, `adv_benefit_count_init`, `adv_benefit_paid_init`, `terminal_adv` (0 or 1), `temp_uplift_share` (0 to 1), `temp_uplift_m_left`, `care_bonus_share` (0 to 1), `survivor_option` (0 or 1), `mort_table_id` (key, may be empty; `-`) |
| BU | `benefit_form` (list; `annuity`), `host_prem_waived_pp`, `disability_degree_init` (0 to 100), `benefit_term_max_m`, `cover_end_month` (0 to 12), `benefit_end_month` (0 to 12), `abstract_referral` (0 or 1), `concrete_referral_waiver` (0 or 1), `prognosis_m` (list of numbers; 6), `occ_scheme_id` (key; `bg5`), `occ_code_raw` (text, may be empty; `-`), `occ_recheck_m`, `trigger_set_id` (key; `standard`), `care_benefit_scale_id` (key; `none`), `au_m_max` (list of numbers), `au_m_used_init` (0 to 36), `ci_benefit_m` (0 to 18), `benefit_index_type` (list; `fixed`), `rating_inc_factor` (from 1; 1.0), `job_change_option` (0 or 1), `extension_option` (0 or 1), `claim_ack_m_left`, `runoff_m_init` (0 to 3), `recovery_m_init`, `assist_count_init`, `assist_paid_pp_init`, `claim_cause` (list; `unknown`) |
| Pflege | `trigger_def` (list; `sgb_pg`), `trigger_law_version` (text; `2017-01-01`), `dementia_trigger` (0 or 1), `dementia_rider_annuity`, `benefit_pct_pg1` to `benefit_pct_pg5` (−1 to 1; −1.0), `waiver_from_grade` (0 to 5), `home_care_pct` (0 to 1; 1.0), `single_premium`, `lump_sum_m` (0 to 12), `lump_sum_paid_init` (0 or 1), `death_benefit_pct` (0 to 1), `annuity_guarantee_m`, `grade_duration_m_init`, `annuity_esc_factor_init` (from 1; 1.0), `esc_max_m`, `waiver_permanent_init` (0 or 1), `annuity_locked_init` (0 or 1), `sv_at_paid_up_init`, `res_death_pp_init`, `death_topup_pp_init` |

**Decisions of the build** (taken without asking)

51. *Types and bounds* follow decision 34: an amount, a rate or a fee "≥ 0" is a number from 0, a share a number 0 to 1, a count, a policy month and a number of months a whole number from 0, a switch a whole number 0 to 1, with the upper bound where the schema names one. `disability_degree_init` is a number 0 to 100, `index_ytd_return_init` a number without a bound, `rating_inc_factor` and `annuity_esc_factor_init` numbers from 1. A neutral number is written `0.0`, `1.0`, `-1.0`, a neutral whole number `0`, `1`, `6`.
52. *A set of numbers is a list of their texts.* The schema gives `elect_step` (0, 0.25, 1), `prognosis_m` (0, 6, 36) and `au_m_max` (0, 24, 36) as single values. The core's bounds cannot say that, so each is a `class_list` of the values as they are written: `0.0`, `0.25`, `1.0`, and `0`, `6`, `36`, and `0`, `24`, `36`. Another notation of the same number (`1` for `1.0`, `06`) is refused.
53. *"−1 or 0 to 1"* (`benefit_pct_pg1` to `benefit_pct_pg5` of Pflege) is a number from −1 to 1. The check thus accepts the values between −1 and 0, which the schema does not allow; the core's description has no union of a value and a range, and no type was added for it.
54. *A date is a text.* `trigger_law_version` of Pflege has the type `text`, as `issue_date` of RLV; the check does not hold the form of the date.
55. *Columns the schema calls empty* carry `-` and have `empty` = 1: `index_id2`, `index_id_next`, `smoker_next`, `occupation_next`, `mort_table_id`, `occ_code_raw`. `smoker_next` and `occupation_next` take the shared lists `smoker` and `occupation_class` of the core; in `smoker_next` the text `-` is the empty value before it is a value of the list.
56. *Keys.* `index_id2` and `index_id_next` take a list `index_id` of the product with the keys of the shipped index tables (`zero_path`, `houseidx_vol5`, `eqidx_vol17`); the existing column `index_id` stays a `text`, as decision 45 left it. `occ_scheme_id` takes the five keys of the schema. Where no shipped table holds keys, the list has the neutral key and two keys set by the build, marked in the `provenance`: `guar_sv_table_id` (`none`, `tabelle_a`, `tabelle_b`), `trigger_set_id` (`standard`, `ausloeser_a`, `ausloeser_b`), `care_benefit_scale_id` (`none`, `pflege_a`, `pflege_b`), and `mort_table_id`, whose neutral value is empty (`tafel_a`, `tafel_b`). No formula reads a key list.
57. *The `kind` of a column:* `state` for a column ending in `_init` or `_left` and for `marital_status`, `child_birth_year` and `claim_cause`; `event` for a policy month in which something happens (`wd_repay_m`, `successor_switch_m`, `index_switch_m`, `schedule_change_m`, `smoker_change_m`, `convert_m`, `suicide_clock_start_m`, `occ_recheck_m`); `key` for a key; `contract` otherwise.
58. *The meanings are the build's reading.* The catalogues the schema cites were not handed to the build. The `meaning` of a new column is read off its name, its values and the remark of the schema, and is short where these say little: `av_spread_diff_pp_init`, `transition_annuity_m`, `subsidy_pp_ann`, `elect_step`, `av_prem_ytd_pp_init`, `sockel_cum_pp_init`, `no_realisation`, `commute_defer`, `successor_switch_m`, `death_benefit_pct`, `annuity_locked_init`, `guarantee_form`, `pols_gtd_init` above all. The commit that first uses a column has to set its meaning right.
59. *No name met a common one.* None of the 118 names stands in the core's description or among the product's earlier columns; no departure of a name was needed.
60. *The rows of the notes stand at the end of the table,* behind the common columns, as the columns stand in the model point table.
61. *RLV's test of the mortality columns.* `tests/test_tables.py` holds that no input file of RLV has a column with `mort` in its name: the tariff takes its tables from the table factory, and upstream's column `mort_table_id` was removed in phase 3. The schema brings a column of that name back as a column of the class, which no cell reads. The test lets it stand in `model_point_table.csv` alone and still holds that no cell is called so and no source line of the product names it.
62. *A repair.* The commits of Basis, Riester, RV and FRV moved the first line of a cited line range (`technical-notes.md:894-903` and the like, one per product) and left the last one. A commit of its own, with `Fixes:` for the four, set the ends right; from Index on the range moves whole. At the end of the stage each of the 193 references cites the lines it cited before the stage.

**Open in A3**

- **Nothing of the 118 columns is open.**
- **The check is wider than the schema** in the two places of decisions 53 and 54, and a `text` column accepts any text (`occ_code_raw`).
- **Objections kept with the columns:** `mort_table_id` of RLV returns under upstream's name (decision 61); `index_choice` and `index_cap` of FRV and the index columns of Index describe one mechanism in two classes, which the schema leaves class-specific (its open point 1); `single_premium` of Pflege stands beside the common `prem_form` and `prem_gross_level_pp`, `sum_current_init` of RLV beside `sum_assured`, `refund_base_pp_init` of RV beside `prem_cum_pp_init`, `rating_inc_factor` of BU beside the common `rating_factor`, `annuity_guarantee_m` of Pflege beside `guarantee_period_m`; nothing holds any pair together.
- **Sentences that count the columns of a table** in older words were left where A2 left them (`the 25 attributes below` in Basis' notes, `thirty columns` in RV's `model.md`, `the 21 attributes above` in Sofort's notes).
- **`schema_neutral.csv` does not name the new columns:** their neutral value stands in the product's `schema_columns.csv`, as the common ones' stands in the core's.

**What stage A4 finds**

- **Where the result table is made.** The runner writes `result_cf()` of each point. The core's `result_cf()` builds the frame from `result_cf_columns()`, a tuple of `(label, cell)` pairs, each cell a function of `t`; the core's default is `pols_if`, `premiums`, one `claims_<kind>` per kind of `claim_kinds()`, `expenses`, `commissions`, `net_cf`, `liability_cf`.
- **Who overrides it.** Basis, Riester, RV, FRV, Index, Sofort, BU and Pflege define `result_cf_columns()` themselves; KLV and RLV take the core's. BU overrides `result_cf()` as well. A new column is a further pair at the end of the tuple; in KLV and RLV that needs an override, or a hook of the core that appends pairs, entered in `CORE_CELLS` with its reason.
- **What reads the frame beside the runner:** `result_cf_dict()` and through it `check_net_cf_resid`, `result_cf_counts()` (the columns taken at a year's start, not summed) and `result_cf_annual()`, which Basis and Riester override, and RV's `result_cf_counts()`. A zero column is summed like any flow; it must not enter the residual check as a flow of `net_cf`, which is a matter of how the check picks its columns and was not read in this stage.
- **The runner compares the columns of the points of a product** (`result_cf has other columns than point …`), so a new column stands for every point.
- **A zero cell of `t` counts as a formula cell** of a `Projection`, unlike the schema cells in `Data`: the mutant counts M and M_core and the pinned pairs of `tests/test_core_quota.py` will move with it, or a column is given as a lambda of `t` in the tuple, which adds no cell. Which of the two holds was not tried.
- **The comparison tool** has to report `values equal` there; that outcome has so far been met on scratch trees only.

### A4

Built, for all ten products: one commit per product, in the order of the schema, behind two commits that prepared the core and one that repaired the first of them. What stays open, and what stage A5 has to know, stands at the end of this section.

**What is built**

- **The columns.** Every `result_cf()` carries the new result columns of its class from the schema behind the columns it had, in the order of the schema's table of the classes: the common ones first, then the class's own. Each is `0.0` in every month of every point. The columns a frame had keep their names, their order and their cells.
- **The quantities several classes carry are cells of the core.** The core's `Projection` holds one cell of `t` per common result column of the schema, eighteen in all: `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `loan_cf`, `claims_commutation`, `claims_annuity`, `claims_annuity_bonus`, `claims_guarantee`, `claims_survivor`, `transfer_in`, `transfer_out`, `fees_event`, `bwr_alloc`, `prem_deferred_cf`, `claims_lump_sum`, `res_claim` and `pols_paid_up`. Each returns `0.0`, calls nothing and is called by nothing; a product that carries the column names the pair `("<name>", <name>)` at the end of its columns. `CORE_CELLS` lists each cell with the products that publish it; `docs/core.md`, "The outputs and checks", describes them.
- **The quantities of one class are cells of its product,** thirty-one in all, of the same form: a cell of `t` under the column's name that returns `0.0`.
- **How a product appends.** The eight products with a statement of their own (Basis, Riester, RV, FRV, Index, Sofort, BU, Pflege) name the new pairs at the end of the tuple of their `result_cf_columns()`. KLV and RLV take the core's statement; for them the core's `result_cf_columns()` ends with the pairs of a new term, `result_cf_added_columns()`, the empty tuple by default, which the two override with their new columns, each with its reason.
- **No computation.** No new cell reads a model point column, a parameter or another cell, and no existing cell reads a new one: not `claims`, `claim_kinds`, `net_cf`, `liability_cf`, the columns of the residual check, `result_cf_counts` or any `check_*`.
- **The documents.** Every `technical-notes.md` has a paragraph and a table of the new columns behind its description of the frame, with the quantity each column is to hold; every `model.md` names them at the end of "Sign convention"; `UPSTREAM.md` names them in the rows of the three files. The references `products/<product>/<document>.md:<line>` behind the new lines moved with them.

**The counts** (columns of the written `result_cf.csv`, `point_id` and `t` included, as the schema counts them)

| Product | Before | Common, new | Own, new | Now | Schema, section 5 |
|---|---|---|---|---|---|
| KLV | 11 | 5: `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `loan_cf` | 0 | 16 | 16 |
| Basis | 12 | 7: `res_tariff`, `zzr`, `claims_rider`, `claims_commutation`, `transfer_in`, `transfer_out`, `fees_event` | 1: `premiums_topup` | 20 | 20 |
| Riester | 16 | 7: `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `claims_annuity_bonus`, `claims_survivor`, `transfer_in` | 4: `claims_va`, `zulagen_reclaimed`, `subsidy_withheld`, `garantieluecke_cf` | 27 | 27 |
| RV | 12 | 9: `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `loan_cf`, `claims_annuity_bonus`, `claims_guarantee`, `claims_survivor`, `bwr_alloc` | 1: `annuity_guar` | 22 | 22 |
| FRV | 21 | 5: `res_tariff`, `zzr`, `claims_rider`, `claims_annuity`, `fees_event` | 9: `av_conv`, `av_guard`, `guar_value`, `guar_shortfall`, `surplus_credit`, `kickback_cf`, `guarantee_fee`, `annuity_guar_pp`, `annuity_curr_pp` | 35 | 35 |
| Index | 10 | 8: `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `loan_cf`, `claims_annuity`, `claims_guarantee`, `bwr_alloc` | 1: `res_guar` | 19 | 19 |
| Sofort | 10 | 6: `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `claims_commutation`, `claims_survivor` | 2: `payments_suspended`, `recoveries` | 18 | 18 |
| RLV | 11 | 4: `res_tariff`, `zzr`, `claims_rider`, `prem_deferred_cf` | 4: `claims_advance`, `claims_surrender`, `prem_guaranteed`, `surplus_death_bonus` | 19 | 19 |
| BU | 15 | 7: `res_tariff`, `zzr`, `claims_annuity_bonus`, `prem_deferred_cf`, `claims_lump_sum`, `res_claim`, `pols_paid_up` | 7: `claims_au`, `claims_ci`, `claims_care`, `claims_assist`, `surplus_payout`, `prem_refund`, `pols_pending` | 29 | 29 |
| Pflege | 14 | 8: `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `claims_annuity_bonus`, `claims_lump_sum`, `res_claim`, `pols_paid_up` | 2: `prem_waived`, `res_active` | 24 | 24 |
| All | 132 | 66 | 31 | 229 | 229 |

No count and no name departs from the schema: 97 new columns, 18 common names and 31 of one class.

**Decisions of the build** (taken without asking)

63. *A column is a named cell, not a lambda.* The columns the frames had are cells of `t` (`premiums`, `expenses`) or a claim kind read through a lambda. A new column is a cell of its own name that returns `0.0`, as the core's neutral terms are (`income_other`, `annuity_outgo`, `comm_renew`): the cell is the place where the commit that builds the quantity writes its formula, in the core for a procedure several products share, as an override with its reason where a product goes its own way. A new claim column was not made a kind of `claim_kinds()`, though the existing claim columns are: a kind enters `claims(t)`, `net_cf` and the residual check, which is a computation behind the column.
64. *What the cells cost in the counts.* The roadmap's counting command leaves the literal `0.0` out, so a zero cell is no mutant: M stays 5,398, M_core 274, and no figure of `tools/measure_marginal.py`, `tests/test_measure_marginal.py` or `README.md` moved. Each published cell is one executed formula more, so the pairs of executed and core formulas moved with every product's commit (`tests/test_core_quota.py`; `docs/core.md`, "The core quota", records each step): KLV 104 / 193, Basis 71 / 139, Riester 83 / 188, RV 90 / 192, FRV 69 / 177, Index 79 / 158, Sofort 45 / 119, RLV 88 / 147, BU 59 / 180, Pflege 63 / 156. The quota of every product rose or held with cells that compute nothing; whoever reads the quota as a measure of shared computation has to know that.
65. *The term for KLV and RLV* is appended in the core's tuple by unpacking, `*result_cf_added_columns()`, not by a further `+`: an addition would be one mutant more in the core's row, on a tuple, where it can only raise. The two overrides count as product formulas, where the two products derived the term for the three commits before theirs.
66. *The term's name was repaired.* It was first named `result_cf_columns_added`. The runner's `release_item` clears the cached cells of a point whose names end in `_columns`, since their pairs refer back to the point; under the first name the tuple of KLV would have kept every deleted point alive until a garbage collection, which `tests/test_runner.py` holds against. A commit of its own, with `Fixes:`, renamed the term to `result_cf_added_columns` before the first product used it.
67. *The order of the commits:* the term, the eighteen cells, the repair of the term's name, then the ten products. In the two preparatory commits the term is empty and no product names a new cell.
68. *The order of the columns* is the order of the schema's table of the classes, the common names first and the class's own behind them.
69. *The meanings of the class-specific columns are the build's reading,* as in decision 58: the schema gives these 31 columns by name alone, and the catalogues it cites were not handed to the build. The table in each product's technical notes says so. Read off the name with the least to go on: `claims_va` (Riester, read as payouts under a *Versorgungsausgleich*), `garantieluecke_cf`, `subsidy_withheld`, `av_guard` (FRV, read as the pot in a guarantee fund), `guar_value`, `kickback_cf`, `recoveries`, `payments_suspended`, `prem_guaranteed`, `claims_assist`, `surplus_payout`, `pols_pending`, `res_active`. The commit that first computes a column has to set its meaning right. Neither sign nor timing of a new column is stated anywhere: a docstring says "in month t" or "at month t" and no more.
70. *Existing columns keep their names* also where the schema's common name differs (`annuity_payments` of RV and Sofort, `withdrawals` of FRV, `claims_transfer` of Riester), and a product that already publishes a common name from a claim kind of its own keeps that column: `claims_commutation` (RV, Riester), `claims_annuity` (Basis, Riester, Pflege), `claims_guarantee` (Sofort), `claims_survivor` (Basis). These products do not read the core's cell of the same name, which they inherit unused; the core's docstrings say so.
71. *Where the documents describe the columns:* in `technical-notes.md` behind the list or table of the frame's columns, before the next subsection or the paragraph on the next frame; in `model.md` as the last paragraph of "Sign convention". Sentences and docstrings that count the columns of a frame in older words (`a ninth column`, `the eleventh column`, `eleven cash-flow and exposure columns`) were left; they speak of the statement, which is unchanged. The module docstrings of the products and `run.py` were not touched.
72. *Line references.* Each product's commit moved the references behind its new lines, between one and five per product, and each of the references of the repository was held against the line it cited before the commit. The reasons of the two new overrides cite the new paragraph and table of their technical notes.
73. *The annual frames were left.* The core's `result_cf_annual()` sums every column that is no count, the new ones included, each to zero; the overrides of Basis and Riester name their flow columns and do not carry the new ones. `result_cf_counts()` was not widened by `pols_paid_up` or `pols_pending`, and no balance (`res_tariff`, `zzr`, `res_claim`, `res_guar`, `res_active`, `av_conv`, `av_guard`, `guar_value`, the two annuities per policy of FRV) was taken out of the sum: either would be a rule for a column no formula computes.
74. *The test of KLV's frame* (`tests/test_core_projection.py`) lists the columns of the frame and names the five new ones. No other test pins the columns of a frame.

**Where the schema and the code lie apart**

- **A result column and a model point column of one name.** `annuity_guar_pp` is a common model point column of the schema and a result column of FRV, and Sofort has a cell of that name since before the build. The read of a common column stands in a core cell of the column's name (decision 3); a core cell `annuity_guar_pp()` would meet FRV's result cell `annuity_guar_pp(t)` and Sofort's cell, which would then be overrides with another argument. Built as the schema names it; the commit that first reads the column has to decide.
- **Balances and counts in a cash flow frame.** The schema places reserves, account values and counts in `result_cf`. The notes of Basis keep the *Deckungskapital* out of that frame on purpose and say that the *Zuzahlung* has no column of its own; those of RLV say that the guaranteed premium is a cell and no column; `docs/core.md` says that BU and Pflege compute no *Deckungsrückstellung*. The columns `res_tariff`, `premiums_topup`, `prem_guaranteed`, `res_claim` and `res_active` now stand in these frames, zero. The notes of Basis and RLV name the meeting; the texts were not rewritten.
- **`claims_survivor` of Basis** is to change its meaning (the schema's remark 2); that is a change of the computation and was not touched.
- **BU has no `claims_rider`** (the schema's remark 1) and is the one product without it.
- **`surplus_credit`** is a result column of FRV, a cell of `t`, and Index has an annual cell `surplus_credit(k)` of its own account; the two do not meet, each being a cell of its product.

**The comparison tool**

`tools/compare_parent.py` met commits that add result columns for the first time. No defect was found in it and it was not changed. Its line names at most eight new columns and counts the rest (`and 3 more`); the build read the full header of the written files beside it.

**Open in A4**

- **Nothing of the 97 columns is open.**
- **The objections above** stay with the columns: the double name `annuity_guar_pp`, the balances in the cash flow frame, the meanings read off the names.
- **Sign and timing** of the new columns are not set.
- **The core quota** counts the zero cells (decision 64).

**What stage A5 finds**

- **The result tables are wider:** 16 columns for KLV, 20 Basis, 27 Riester, 22 RV, 35 FRV, 19 Index, 18 Sofort, 19 RLV, 29 BU, 24 Pflege, `point_id` and `t` included. A new point gets the same columns, as the runner demands, and its new columns are zero like those of every other point: no cell reads a model point column.
- **Nothing of A4 reads the input.** Setting a new model point column to a value that is not neutral changes no new result column; the comparison of two runs in A5 can take the whole frame.
- **Pinned by tests:** the columns of KLV's frame (`tests/test_core_projection.py`), the pairs of executed and core formulas of nine products (`tests/test_core_quota.py`; Index has none), and, as before, the number of points of the product `tests/test_runner.py` and `tests/test_measure_marginal.py` run and the frame lengths per point of Sofort in `tests/test_tables.py`. New points do not move the pairs unless they execute a cell no shipped point executes today.
- **The comparison tool** names new points like new columns, at most eight by id.
- **Line references:** a row added to the table of the points in a `technical-notes.md` moves the cited lines behind it, now also the two ranges the overrides of KLV and RLV cite.

### A5

Built, for all ten products: one commit per product with ten new model points, in the order of the schema, then three commits of tests, one per kind. What stays open, and what stage A6 has to know, stands at the end of this section.

**What is built**

- **The points.** Every model point table holds ten points behind the points it had, the *schema points*: 15 to 24 in KLV, Basis, RV, Sofort, RLV and Pflege, 14 to 23 in Riester, FRV, Index and BU. The points a table had stand unchanged, byte for byte, under the ids 1 to n.
- **A schema point descends from one of the first ten points,** point n + i from point i. It takes that point's value in every column a formula of the product reads (the *carried* columns, below), has a `policy_id` of its own in the pattern of the table, and carries values that are not neutral in new columns. The first nine schema points take the nine groups of the schema in its order, each setting the new columns of its group and no other; the tenth sets the new columns of the product's own. KLV has none, and its tenth point sets the new columns of all nine groups at once.
- **Neutral, on a schema point,** is the value of the point it descends from: the neutral value of the schema or the value that was derived for that point in A2. For `contract_id` it is the point's own `policy_id`, as on every other point; the schema point of the group contract and slices carries the `contract_id` of the point it descends from, as a second slice of that contract.
- **The values are settings of the build,** each chosen within its column's type, bounds and list alone. They do not fit one another and need not fit the tariff: a point says `lives` = 2 beside the neutral `joint_form`, a `pup_m` beside `prem_status` = `paying`, a `deferment_period_m` on a term insurance. No condition between columns was looked at; the commit that first computes a column has to set the points right.
- **No computation.** No formula, no cell and no file of a model was changed. The commits of the points change the model point tables, the documents, line references in docstrings and counts in tests.
- **The documents.** Every `technical-notes.md` lists the schema points: as rows of the table of the model points where the notes have one (in BU and Sofort with the cells of the point of descent in the table's own columns), in a table of their own behind the paragraph on the points in FRV and RV. A row names the point of descent, the group and every column set with its value, and says that the point is still computed as the point it descends from; a paragraph behind the table says what the schema points are. `UPSTREAM.md` names the points in the rows of `model_point_table.csv` and `technical-notes.md`. The references `products/<product>/technical-notes.md:<line>` behind the new lines moved with them, in the products' docstrings and in `docs/core.md`, each held against the line it cited before.
- **The tests** are three files, one per kind, on data they share in `tests/helpers.py` (below).

**The counts**

| Product | Points before | Schema points | Columns of the table | Carried | New | Set on a schema point | Not set |
|---|---|---|---|---|---|---|---|
| KLV | 14 | 15 to 24 | 205 | 22 | 181 | 180 | `surplus_use_payout` |
| Basis | 14 | 15 to 24 | 217 | 24 | 191 | 191 | none |
| Riester | 13 | 14 to 23 | 225 | 27 | 196 | 196 | none |
| RV | 14 | 15 to 24 | 210 | 27 | 181 | 181 | none |
| FRV | 13 | 14 to 23 | 213 | 27 | 184 | 184 | none |
| Index | 13 | 14 to 23 | 221 | 21 | 198 | 197 | `surplus_use` |
| Sofort | 14 | 15 to 24 | 208 | 21 | 185 | 183 | `death_benefit_form`, `surplus_use` |
| RLV | 14 | 15 to 24 | 221 | 20 | 199 | 197 | `surplus_use_payout`, `claim_status` |
| BU | 13 | 14 to 23 | 235 | 24 | 209 | 208 | `death_benefit_form` |
| Pflege | 14 | 15 to 24 | 230 | 19 | 209 | 208 | `surplus_use_payout` |

The columns of a table are its two keys of the point, `point_id` and `policy_id`, the carried columns and the new ones. A column that is not set has a list of its class with one value, the neutral one; the schema gives the column no other value in that class.

**Which columns are new** (the owner's rule: a column is new for a product when no formula of the product reads it)

- **Carried** are the columns the product's table had before stage A2, without `policy_id`, and behind them columns of the build that a schema point also takes from its point of descent:

| Column | Products | Why it is carried |
|---|---|---|
| `prem_form` | Riester, BU | a formula reads it: the column came in A2 with `regular` on every point, in place of the silent default of the core's `prem_form()`, and formulas of both products call that cell |
| `prem_form` | KLV | no formula of KLV calls the core's `prem_form()`, but the cell reads and checks the column for every product, and the test of the premium forms calls it on every point and holds a single premium to the annual frequency; KLV states its *Einmalbeitrag* as `prem_term_m` = 12 |
| `issue_year` | FRV, Index, BU, Pflege | the value derived in A2, the valuation year less the completed policy years; the test of the valuation date holds every shipped point to it |
| `issue_year` | RLV | the year of the point's `issue_date`, to which a test holds it |
| `prem_freq` | Sofort | every point of Sofort is a single premium, and the test of the single premiums holds the column at `annual` on every point of the product |

- **`policy_id` is a key of the point** and neither carried nor new: every point has its own. A schema point is computed as its point of descent under another `policy_id`, in the eight tables that had the column before A2 as in the two that got it there.
- **Everything else is new:** the common columns of A2 a table did not have, among them `deferment_period_m` in the eight products other than RV and Sofort, and the class-specific columns of A3. Columns a table had before A2 and that no formula reads, such as `smoker` of KLV, stand among the carried ones; they carry values that are not neutral already.
- **How it was found.** For every product the runner ran the product with the schema points, and the frame of every schema point was held against the frame of its point of descent, line by line, outside the repository; then, per schema point, a copy in which every point the table had carries that schema point's values was held against a run of the table as it was. The first comparison leaves a column undetected whose formula does not reach the one point of descent; the second found one such case.

**Findings**

1. **`prem_form` of Riester.** A schema point that set `prem_form` to `single` was not computed as its point of descent. The column is read (table above). The schema points carry it; no formula was changed.
2. **`prem_form` of BU.** The schema point that set it was computed as its point of descent, point 4. With the value on every point the table had, other points were computed differently: the column is read, and the point of descent alone did not show it. Carried, as in Riester.
3. **Cells named like a new column.** Several products compute a cell under the name of a column the schema added: `birth_year` (eight products: all but Sofort, whose overrides read the column, and RLV), `prem_gross_level_pp` (KLV, BU, RLV), `annuity_guar_pp` (the result cell of FRV, a cell of Sofort). These cells do not read the column: a value in the column moves nothing. A schema point therefore states one value in the column and the model computes another under the same name; the objection of A4 to the double name `annuity_guar_pp` holds for the three.
4. **No other schema point departed from its point of descent,** in any product, and no value had to be replaced by another for that reason.

**The tests**

- **`tests/helpers.py`** holds what the tests share: `OLD_POINTS`, the number of points a table had; `SCHEMA_POINTS`, the point of descent per schema point; `CARRIED_COLUMNS`, the carried columns per product; and readers of a table as text with the neutral value of a new column on a schema point and the values a schema point sets. The session fixture `runs`, the run of every product as shipped with its written file, moved from `tests/test_baseline.py` to `tests/conftest.py`, where the new tests share it.
- **Acceptance, `tests/test_schema_points.py`.** The points a table had stand first and the schema points behind them; a schema point equals its point of descent in every carried column; every new column has a value that is not neutral on a schema point unless its list holds one value; every group has its schema point; the schema refuses no point and accepts every value set and every neutral one; no value of a schema point changes the type the typed read gives a column; and the run as shipped raises on no point and writes rows for every point, with neutral values and with others.
- **Refusal, `tests/test_schema_refusal.py`.** The tests call the check and no projection. Per product one scratch copy has three points rewritten: point 1 carries a value of the wrong kind in every column but `point_id` (a text no list holds, a broken number, a number that is not whole, no value in a column that accepts any text), point 2 a value below the lower bound of every column that has one, point 3 a value above every upper bound. `model_point_refused()` refuses exactly the three, each with the message of A2, one clause per column in the order of the table with column, value and allowed range. Beside it: the bounds of every number column are accepted at the bound and refused beyond it, and every value of the list of every list column is accepted, `-` where the column may be empty.
- **Equality over a second run, `tests/test_schema_second_run.py`.** Per product two scratch copies of the product folder are run by the runner beside the run as shipped, twenty runs in parallel, and the written files are compared byte for byte, run against run. In the copy `neutral` every schema point has its new columns set to neutral; in the copy `set` the j-th point the table had carries the values of the j-th schema point in that point's new columns, the eleventh and later ones those of the first again. One test holds that the copies change new columns only; a further one, within the run as shipped, that a schema point gives the frame of its point of descent. No test holds a number of a result.

**Decisions of the build** (taken without asking)

75. *Ten points per product, point n + i from point i.* One schema point per group and one for the class; the points of descent are the first ten points of each table, so that the schema points lie on different shipped configurations and the rule can be stated in one line. No point of descent was chosen to suit its group: the point of the annuity phase descends from point 8 whatever point 8 is.
76. *A `policy_id` of its own.* The instruction has a new point take every other column from an existing point. A second point under the `policy_id` of the first would say that the two rows are one policy, as Basis' points 6 and 14 are, the two parts of one book; the schema points continue the table's pattern (`DE-KLV-0015`, `BU-000014`), each under an id no other point has, and `contract_id` follows as the neutral value.
77. *What "new" means* is the table above; the list of the carried columns stands in `tests/helpers.py` as data, because the tests of the second run need it and because the commit that first computes a column has to move the column there.
78. *The columns that stay.* `issue_year`, KLV's `prem_form` and Sofort's `prem_freq` could carry another value the check accepts, and no formula would read it. They stay because tests of the shipped points hold them to another column, and those tests state conventions of the repository (every point opens at the valuation date; a single premium is annual). The other reading, to free the schema points from these tests, was not taken.
79. *The notation of a value* is that of its column: a whole number where the column holds whole numbers, a number with a decimal point where it holds such, so that the typed read gives every column the type it had. A test holds it.
80. *Values of a list:* the value the build chose where it is another than the neutral one, else the next value of the list. For a class list this is mostly the second value of the class.
81. *Counts that follow the points* were set to the new number of points in the commit of the product that moved them: `N_POINTS` of `tests/test_runner.py` and `tests/test_measure_marginal.py` (RLV, 24), the number of distinct point digests there (the schema points repeat the digest of their point of descent), the single-premium points `tests/test_core_frequencies.py` counts (12, were 6), the participating points of RLV and the points of Sofort without a survivor's annuity in `tests/test_tables.py`, and Sofort's frame lengths, which a schema point takes from its point of descent. These are properties of the shipped input. Nothing measured was touched: the mutant counts M and M_core, the figures of `tools/measure_marginal.py`, the core quotas and the forecasts of the documents stand, and nothing was measured anew, though every run now has more points.
82. *The rows in the notes.* The instruction asks for the points in the table of the points. Where the table has columns of the tariff (BU, Sofort) a row repeats the cells of the point of descent and says the rest in the last cell; FRV and RV, which describe their points in a paragraph, got a table. The headings and sentences that count the points in words (`The fourteen model points`, `Between them the fourteen exercise`) were left: they speak of the points the table had.
83. *The second run takes one schema point per shipped point,* as the instruction words it, by turns, so that every schema point lands on at least one point. The copy `set` leaves the `policy_id` of a point alone and sets `contract_id` where a schema point set it.
84. *The fixture `runs` moved to `tests/conftest.py`* instead of a second run of the products as shipped for the new tests.
85. *The refusal test covers `point_id` by `schema_accepts` alone:* a `point_id` that is no whole number is a fault of the table and raises for every point, which `tests/test_core_model_points.py` holds.
86. *A comparison within the run* (a schema point against its point of descent) was added to the tests of the second run, beyond the three kinds the instruction names: it is the sentence of the technical notes, that the computation is still that of the point of descent, as a test.

**Where the schema and the code lie apart**

- **A list of one value** leaves a column without a second value in its class (table of the counts): the schema's lists of `surplus_use_payout` for KLV, RLV and Pflege, of `claim_status` for RLV, of `death_benefit_form` for BU and Sofort and of `surplus_use` for Index and Sofort hold the neutral value alone.
- **Values of the schema's lists that a read cell refuses** (the table of A2) concern carried columns only; no schema point sets one.
- **A schema point can state what the model would round:** the events and terms in months of a schema point are no multiples the rounding rules of A1 were written for, and nothing reads them yet.

**The comparison tool**

`tools/compare_parent.py` met commits that add points for the first time. No defect was found and it was not changed. Its line names at most eight new points and counts the rest.

**Open in A5**

- **Nothing of the points and of the three kinds of tests is open.**
- **Eight columns, over six products, have no value that is not neutral** on any schema point, for the reason of the list (table of the counts), and `issue_year` in five products, `prem_form` in KLV and `prem_freq` in Sofort stay at the value of the point of descent (decision 78).
- **The values are not a consistent contract** (above); a reader must not take a schema point for a tariff example.
- **The sentences that count points** in the notes and elsewhere were not reviewed (decision 82).
- **`README.md`, "Quick start",** still gives `uv run pytest -q` about two minutes; the suite is larger by now. No run time was measured for the repository.

**What stage A6 finds**

- **`CARRIED_COLUMNS` in `tests/helpers.py`** is, per product, the list of the columns a formula reads today, with the exceptions named above; every other column of the schema is unread. It is a starting point for the conditions between columns the closing report has to state.
- **The schema points are documented in the technical notes only;** `model.md`, the worked examples and the documents under `docs/` other than this report and `docs/core.md` do not name them.
- **A commit of phase B that first computes a column** has to move the column to `CARRIED_COLUMNS`, give the schema points that set it a value that fits the point or the neutral one, rewrite their rows in the notes, and expect `tests/test_schema_second_run.py` to fail until it has.
