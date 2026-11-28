# The schema build (Vorbau, phase A): build report

This file is the report of the branch `vorbau/schema`, written forward at the end of every session and closed with stage A6. It says what the build is for and which rules of the repository it departs from; it lists every column of the model points with its range, its neutral value and its conditions to other columns, and every result column; it names every departure from the schema, every decision the build took by itself and what stays open; and it keeps, stage by stage, the record of what was built.

The report names no result value and does not say which commit changes results.

## Purpose

Phase A widens the **input and the output** of the model for all ten products without changing how anything is computed:

- existing columns of the model point tables move to common names and units;
- every table gets the common columns of one schema, each product its class-specific ones, every row with the neutral value;
- every result table gets new result columns, all zero;
- a check of the input, in the core, refuses values outside a column's type, range or value list.

At the end every shipped model point computes as before, and every product accepts every model point of the widened value range. The computation behind the new columns is built later, one rule per commit; phase A builds none of it, not in part either.

The schema itself (names, neutral values, ranges, value lists, the renaming table) is a document handed to the build, not a file of this repository. What the build has made of it stands here and, from stage A2 on, in the schema tables beside the core and the products.

## Departures from the rules of the repository

The rules of `README.md` and `docs/core.md` hold on this branch, with four departures decided by the owner (2026-11-24), a fifth for phase B (2026-11-25) and a sixth for the run cache of phase B (2026-11-27):

1. **Core.** What may concern several product classes belongs in the core, also when at first no product or only one uses it. For phase A: reading and checking the common columns stands in the core. (`docs/core.md`, "What enters the core", asks for two products that compute a quantity by the same procedure; stage A2, which builds the check, records the departure there.)
2. **No stored results.** From this branch on the repository holds no pinned result values: no baseline files, no pinned hashes or lists of results in tests. A commit message does not say whether, or for which products, results change (no `Result-Change`, no "byte-identical", no `Performance` trailer); it describes what was changed. The same holds for every file of the repository, this report included.
3. **Run time.** The night criterion and every run-time measurement do not apply on this branch. Nothing is measured and nothing is optimised.
4. **Equality without lists.** That a commit leaves the results as they are is shown by comparing the working tree with the parent commit, with the comparison tool of stage A0, before every commit. Hashes and outcomes of comparisons are written nowhere in the repository.
5. **Not the full suite before every commit** (phase B). Which tests run before a commit follows from what the commit touches. The sets are the comparison with the parent commit (`tools/compare_parent.py`, with the product's name when the commit touches one product folder only); the *slim set*, every test but those of the tools and the tables, in twelve processes, test by test (the command in `README.md`, "Quick start"); the *run set*, the tests that run whole products, file by file (`uv run --with pytest-xdist pytest -q -n 4 --dist loadfile tests/test_baseline.py tests/test_schema_points.py tests/test_schema_second_run.py tests/test_vorbau_report.py tests/test_schema_columns_read.py`); the *full suite* in six processes, one test file each (`uv run --with pytest-xdist pytest -q -n 6 --dist loadfile`); and the *core quota* (`uv run pytest -q tests/test_core_quota.py`). `pytest-xdist` is loaded for the call alone (`--with`); it is in neither `pyproject.toml` nor `uv.lock`, and two test runs never run side by side.

   | The commit touches | Before the commit |
   |---|---|
   | only files under `products/<product>/`, no table file | the comparison for this product, the slim set |
   | a table file of a product (mortality, lapse, tariff or key table) | in addition `tests/test_tables.py`, `tests/test_table_probe.py` and `tests/test_check_tol_probe.py` |
   | `core/` or several products | the comparison for all ten products, the slim set, the core quota; the table tests too when a table file is among the files; the run set as well |
   | `tools/`, `tests/` or `pyproject.toml` | the comparison for all ten products, the full suite |
   | documentation only | the slim set |

   The full suite runs, beyond that, at the end of every build stage and of every session, before the commit of the build report, and at the latest after twenty commits without a full run. When a full run is red: a failure in `tests/test_measure_marginal.py` alone is rerun with that file alone (`uv run pytest -q tests/test_measure_marginal.py`), and if it passes there the run counts as green and this report says that it happened; every other failure is repaired before the build goes on, in a commit of its own that names the commit that caused it with `Fixes: <full SHA>`, no revert and no change to an earlier commit; and this report names every such case, the test, the causing commit and the repair, and no result value. A test of a rule of phase B stands in a file of the slim set; a single test takes at most five seconds, and one that takes longer because it runs a product a second time or starts a subprocess goes into a file of its own, which the same commit adds to the `--ignore` list of the slim set in `README.md`.

6. **Runs cached outside the repository** (phase B, block 13). The runs of the runner that the fixtures `runs` and `second_runs` and both sides of `tools/compare_parent.py` start are kept, exit status, output and written file, as entries of the run cache `tools/run_cache.py`, under `$XDG_CACHE_HOME/delib-testbed/runs` (else `$HOME/.cache/delib-testbed/runs`) or the folder `DELIB_RUN_CACHE` names. The entries stay outside the repository: a place inside it is refused, and no result, hash or entry is ever written into the repository. Departures 2 and 4 hold as they stand: the cache stores runs to read them again, never results to compare with; a comparison compares two runs, each read from the cache only where its inputs are the same bytes. `DELIB_RUN_CACHE=off`, and `--no-cache` for the comparison, run every product.

With departure 4 goes a rule without exception (owner, 2026-11-24): where a change of unit cannot be undone bit for bit, so that the comparison shows a difference for any point, the change is not built. The column keeps its unit and its name and is named in this report (column, product, what the conversion fails on, no result values); the common column it was meant to become is added in A2 with the neutral value, for this product as for the others.

## Determinations of the owner beside the schema

A fifth determination stands beside the four departures (owner, 2026-11-24); it decides the open point of the schema on the deferment period against the recommendation given there:

5. **The deferment period is a term in months.** There is one more common column, `deferment_period_m`: the agreed deferment period in months, 0 for no deferment or not used, in the group of the annuity and benefit phase. In A1 the deferment columns of RV (`aufschub_y`) and of Sofort (`defer_years`) become `deferment_period_m`, new = 12 × old, read back as new // 12. `ret_age` stays a common column, an age in years, as in the schema: in A2 these two products get it with the derived value `issue_age` plus the deferment years, and the other eight tables get `deferment_period_m` = 0. The schema thus has 201 common columns instead of 200 and 376 columns in all instead of 375, one more per table.

   The decision that the deferment period is a term in months is the owner's. The column name `deferment_period_m`, the place of the column in group 1.8 and the choice to leave `ret_age` an age, with a derived value in RV and Sofort, were settings of the principal of the build sessions of 2026-11-24. The owner confirmed them on 2026-11-25: name and group of `deferment_period_m` stay as built, the period leads in RV and Sofort, and `ret_age` stays beside it as a derived column.

The owner read the closing report and decided on its questions on 2026-11-25 ("What stays open", "Questions to the owner"):

- **Question 1, the remarks on results that stand as a record:** they stay.
- **Question 2, `ret_age` and `deferment_period_m` in RV and Sofort:** `deferment_period_m` leads; its name and its group stay; `ret_age` stays beside it as the derived column it was built as.
- **Question 4, the meanings and conditions the build read off names:** to be researched against the catalogues of the classes. The review of 2026-11-25 did so; its outcome stands in the rows of the columns and in "What stays open", "The review against the catalogues".
- **Question 5, balances and counts in `result_cf()`, sign and timing of the new result columns:** accepted as built. Sign and timing of a new column are set by the commit that first computes it.
- **Question 6, a column and a cell of one name:** to be joined. Built after this review, column by column ("The stages", "The columns joined with the cells of their name"): two columns are read in the cell of their name, and for two the cell has another name.

## Stand per build stage

| Stage | Content | Stand |
|---|---|---|
| A0 | Remove the stored results; comparison tool | built |
| A1 | Rename columns and unify time | built: all ten products; one column stayed in its unit under the rule without exception, `premium_mth` of Pflege |
| A2 | Common columns, read and checked in the core | built: all nine groups in all ten tables, 201 common columns; the check per row and the exact set of columns in the core; "empty" is the text `-` |
| A3 | Class-specific columns | built: 118 new columns in nine products, described in each product's `schema_columns.csv`, the neutral value in every row; KLV has none |
| A4 | Result columns | built: 97 new result columns in the ten result tables, each zero in every month; the 18 quantities several classes carry are cells of the core, the 31 of one class cells of its product |
| A5 | New shipped points and tests | built: ten schema points behind the points of every table, 100 in all, each with values that are not neutral in the new columns of one group; tests of acceptance, of refusal and of equality over a second run |
| A6 | Documentation and the closing report | built: the documents reviewed for old column names and for sentences that count columns, points and files; this report closed with one row per column, 376 in all, one per result column, the departures from the schema, the decisions of all stages in one list and what stays open |
| after A6 | The columns joined with the cells of their name (the owner's answer to question 6) | built: `birth_year` and `prem_gross_level_pp` are read in the cell of their name; the cells named `cover_end_age` (RLV) and `annuity_guar_pp` (FRV, Sofort) have other names, and the columns are not read there |

The sections "The columns of the model points" to "What stays open" are the closing report; the sections A0 to A6 behind them are the record of the stages, each as it was written at the end of its session. The owner's decisions of 2026-11-25 and the review against the catalogues of the classes came after stage A6; they are written into the closing report, and the stage sections and the list of the decisions stay as they were.

## The columns of the model points

One row per column: the 201 common columns once, the 175 columns of a class under their product, **376 rows** in all. That is the 375 columns of the schema and `deferment_period_m`, the common column of the fifth determination. A table of a product carries the 201 common columns and the columns of its class: KLV 205, Basis 217, Riester 225, RV 210, FRV 213, Index 221, Sofort 208, RLV 221, BU 235, Pflege 230.

**Where the rows come from.** Name, kind, type, range, value list and neutral value are generated from the schema files of the repository: `core/Core/Data/schema_columns.csv` and `schema_values.csv` for the common columns, and each product's `schema_columns.csv`, `schema_values.csv` and `schema_neutral.csv`. `tests/test_vorbau_report.py` holds the tables below to these files, row by row and in their order, and holds the count of 376, so that the report and the data cannot drift apart. The reason and the conditions are written by the build and were reviewed against the catalogues of the classes on 2026-11-25; no file of the repository holds them and nothing checks them.

**How to read a row.**

- *Kind* is the `kind` of the schema file: a **key** (of the row, of a table or of a list), a **contract datum** (a fact agreed in the contract), an **in-force value** (a value at the valuation date; the model knows the past of a point by these alone), an **agreed event** (something agreed to happen in a stated policy month, or what holds from then on) or a **status**.
- *Type and range* is what the check of the core accepts for the column by itself: a whole number or a number with its bounds, a text, or a value of a list. A list every class shares is given with its values; a list of the class is named, and its values per product stand in the table of the lists behind the columns. "or `-` for empty" marks a column that may be empty.
- *Neutral value* is the value with which the model computes as before the column existed. "none: every row states its own value" stands for a column a table carried before the build, or whose value was derived for each point when the column was added (section A2, "Values that are derived for the point"). Where the classes differ, the value is given by class.
- *Reason* says in a sentence what the column serves, and for a common column which products carry it today.
- *Conditions to other columns* are **not checked**: the check limits each column for itself, by the owner's rule that in-force values are limited technically only. They describe which rows make sense, and the space of the model points is to be described from them later. One condition per entry, the entries of a row separated by a line break, every column name in code type. The entries use a small set of forms:
  - "of meaning only with …": the column says nothing unless the other column has the stated value;
  - "above 0 goes with …", "… goes with …": the two columns are expected together;
  - "at most …", "at least …", "a part of …", "a share of …", "equals …": a relation of size between the values;
  - "in the past when at or below `duration_m_init`": an event month that lies before the valuation date; the state of the point, not the event, then carries its effect;
  - "… means: …": a value that stands for "derived" or "not used";
  - "… takes over from …", "ends with …", "refines …": one column changes, ends or details another;
  - "says what … says", "stands beside …", "overlaps …": two columns state one fact, of which one is read today, or state neighbouring facts that nothing holds together;
  - a product's name in front limits an entry to that product.
- The conditions are the build's reading of the schema, of the `meaning` of the schema files and of the code that reads a column today. For the 118 new columns of a class and for the common columns no product reads, the catalogues the schema cites were not handed to the build. The review of 2026-11-25 held the rows against them: the row of each of the 118 new columns names the entries of the catalogue of its class it was held against ("catalogue of the class, entry …"), and so does the row of a common column the review rewrote. A row of a common column without such a remark is still what the name, the range and the remark of the schema allow, and the commit that first computes the column has to set it right ("What stays open").

### The common columns

The 201 columns every one of the ten tables carries, in the order of the schema and of `core/Core/Data/schema_columns.csv`. "Carried" names the products whose schema points take the column from their point of descent (`CARRIED_COLUMNS` in `tests/helpers.py`): there a formula reads the column today, or a test holds it to another column; in the other products no formula reads it.

**Group 1.1 keys** (14 columns)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `point_id` | key | whole number, any | none: every row states its own value | Names the row; the runner and every frame are keyed by it. Key of the point in all ten tables. | unique in the table |
| `policy_id` | key | text | none: every row states its own value | Carries the carrier's reference into the reports. Key of the point in all ten tables. | rows of one policy that is split into books share it (Basis, points 6 and 14)<br>`contract_id` equals it where the contract has one slice |
| `tariff_id` | key | list `tariff_id` of the class (table of the lists below) | by class: KLV `gemischt`; Basis `basis_klassisch`; Riester `konto_rentenfaktor`; RV `rente_aufgeschoben`; FRV `fonds_rein`; Index `index_select`; Sofort `sofort`; RLV `risiko_konstant`; BU `sbu`; Pflege `staffel` | Selects the tariff of the class whose rules a point is computed by. Carried: KLV. | decides which columns of the class have a meaning for the point<br>the value `rueckdeckung` (RV, Sofort) says what `layer` = `reinsured` says |
| `tariff_generation` | key | list `tariff_generation`: `1942`, `1967`, `1987`, `1994`, `2000`, `2002`, `2004`, `2005`, `2006`, `2007`, `2008`, `2009`, `2010`, `2012`, `2013`, `2014`, `2015`, `2017`, `2018`, `2022`, `2025` | `2025`; Riester `2022` | Selects the generation of the tariff basis: tables, interest steps, cost and surplus rules. Carried by KLV, whose DeckRV ceilings it keys (`deckrv_table.csv`); the shipped KLV points carry the youngest generation of that table at or before their `issue_year` (decision of the owner, 2026-11-27). Carried as well by RV, Sofort, Basis, Riester, FRV, Index, RLV, BU and Pflege, whose generations stand each in its `generation_table.csv` with the window of issue years and the *Rechnungszins* of each, read by no cell but Basis' `generation_rechnungszins()`, the rate of the point's generation, which no formula reads; its shipped points carry the generation whose window holds their `issue_year` (decision of the owner, 2026-11-27), Riester's points 2 and 15 begun in 2026 with twelve completed months, since the class takes no new business from 2027, and FRV's schema point 17 at the rate of its generation, 1,00 %. | not tied to `issue_year`: the generation is a feature of its own<br>today `rechnungszins` and the class column `cost_group` carry what it is to select |
| `tariff_tier` | key | list `tariff_tier`: `einzel`, `kollektiv` | `einzel` | Tells an individual tariff from a group tariff with its own cost and surplus terms. Carried: KLV. | `kollektiv` goes with a `collective_id` other than `none` |
| `tariff_line` | key | list `tariff_line`: `standard`, `basis`, `komfort`, `premium` | `standard` | Selects the cover line of a tariff sold in several lines. Carried by no product. | — |
| `layer` | key | list `layer`: `private`, `basis`, `riester`, `direct`, `reinsured` | `private` | Places the contract in its layer of old-age provision, for tax and subsidy rules. Carried: KLV. | `direct` gives `pension_commitment` and `prem_employer_share` their meaning<br>`reinsured` says what `tariff_id` = `rueckdeckung` says |
| `pension_commitment` | key | list `pension_commitment`: `none`, `bolz`, `bzml` | `none` | Selects the rules of the occupational pension commitment behind a direct insurance. Carried by no product. | of meaning only with `layer` = `direct` |
| `net_tariff` | key | 0 or 1 | `0` | Switches the acquisition commission and its loading off for a fee-based tariff. Carried: KLV. | overlaps the class column `cost_group`, which selects the cost set today (Basis, RV, FRV) |
| `sales_channel` | key | list `sales_channel`: `standard`, `makler`, `direkt` | `standard` | Selects commission and cost rates by sales channel. Carried: KLV. | overlaps the class column `cost_group` (Basis, RV, FRV) |
| `collective_id` | key | list `collective_id`: `none`, `rahmen_a`, `rahmen_b` | `none` | Selects the terms of the group agreement: discounts, simplified underwriting. Carried by no product. | other than `none` only with `tariff_tier` = `kollektiv`<br>gives `collective_exit_m` its meaning |
| `surplus_group` | key | list `surplus_group`: `standard`, `gruppe_a`, `gruppe_b` | `standard` | Selects the surplus rates of the contract's surplus group. Carried by no product. | — |
| `special_terms_id` | key | list `special_terms_id`: `none`, `sonder_a`, `sonder_b` | `none` | Selects individually agreed special terms. Carried: KLV. | — |
| `benefit_exclusion_id` | key | list `benefit_exclusion_id`: `none`, `ausschluss_a`, `ausschluss_b` | `none` | Selects an agreed exclusion that removes causes of claim from the benefit. Carried by no product. | — |

**Group 1.2 contract and slices** (6 columns)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `contract_id` | key | text | none: every row states its own value | Ties the slices of one contract together so that events of the contract reach every slice. Carried: KLV. | equals `policy_id` where the contract has one slice<br>rows that share it are slices of one contract and differ in `slice_no` |
| `slice_no` | contract datum | whole number ≥ 1 | `1` | Orders the slices of a contract. Carried: KLV. | unique among the rows of one `contract_id`<br>1 with `slice_kind` = `stamm` |
| `slice_kind` | contract datum | list `slice_kind`: `stamm`, `dynamik`, `zuzahlung`, `nachversicherung`, `beitragserhoehung`, `uebertragung`, `versorgungsausgleich`, `zulage`, `verlaengerung`, `verrentung`, `entnahme_ausgleich`, `auffuellung`, `bonus` | `stamm` | Says what gave rise to a slice, and with it the basis the slice is priced on. Carried: KLV. | `stamm` with `slice_no` = 1<br>`versorgungsausgleich` goes with `va_origin` = 1 |
| `increment_basis` | contract datum | list `increment_basis`: `inception`, `current` | `inception` | Chooses the tariff basis of an increase (an allowance, a top-up, a raised premium): that of inception or the one valid at the increase (catalogue of Riester, entries G11 and G12; of Index, entry G11). Carried: KLV. | of meaning only where the contract is increased: a slice with `slice_kind` other than `stamm`, a top-up by `topup_m`, an increase by `dyn_rate`, in Riester the allowances<br>`current` lets an increase carry another `tariff_generation` than the `stamm` |
| `host_policy_id` | key | text; or `-` for empty | `-` | Links a rider contract to the contract whose premium or benefit it follows. Carried by no product. | empty (`-`) unless the row is a rider contract<br>names a `policy_id`, of this table or of another |
| `coinsurance_share` | contract datum | number above 0 to 1 | `1.0` | Scales every flow to the carrier's own share of a coinsured contract. Carried: KLV. | — |

**Group 1.3 persons, ages and dates** (20 columns)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `sex` | contract datum | list `sex`: `M`, `F` | none: every row states its own value | Selects the mortality and morbidity rates of the best estimate, and the tariff rates of generations before unisex. Carried: all ten. | — |
| `issue_age` | contract datum | whole number ≥ 0 | none: every row states its own value | Sets the age the rates are read at and the ages at which terms end. Carried: all ten. | `issue_year` − `birth_year`, up to `issue_month` and `birth_month` |
| `issue_year` | contract datum | whole number ≥ 0 | none: every row states its own value | Sets the calendar year of every policy month, for generation tables, tax rules and the valuation date. Carried: all ten. | `issue_year` + `duration_m_init` // 12 is the valuation year on every shipped point<br>RLV: the year of the class column `issue_date`<br>Basis, Riester: read by no formula since the cohort is read from `birth_year` |
| `issue_month` | contract datum | whole number 1 to 12 | `1` | Places the policy anniversary in the calendar year. Carried: RV, RLV, BU and Pflege, whose `prem_due` reads the main due date (block 15). | with `issue_year` the date of issue<br>RLV: the month of the class column `issue_date`, which is read today |
| `birth_year` | contract datum | whole number ≥ 0 | none: every row states its own value | Selects the cohort of a generation mortality table. Carried: KLV, Basis, Riester, RV, Sofort. | `issue_year` − `issue_age`, up to `birth_month` and `issue_month`<br>read by the core's `birth_year()` where a generational table is read: Basis, Riester, RV, and Sofort in its override<br>KLV: read by its `issue_age()` for a generation before 1994, which counts the age at issue in calendar years<br>FRV, Index, RLV, BU, Pflege: read by no formula, their tables are period tables |
| `birth_month` | contract datum | whole number 1 to 12 | `1` | Allows the exact age in place of the age at the anniversary. Carried by no product. | with `birth_year` the date of birth |
| `main_due_month` | contract datum | whole number 1 to 12 | `1` | Places the main premium due date where it is not the policy anniversary. Carried: RV, RLV, BU and Pflege, whose `prem_due` reads the main due date (block 15). | — |
| `duration_m_init` | in-force value | whole number ≥ 0 | none: every row states its own value | Opens the projection at the valuation date: the months of the contract already elapsed. Carried: all ten. | an event column `<event>_m` with a value from 1 to `duration_m_init` lies in the past<br>0, new business, goes with every `…_init` column at its neutral value<br>at most `policy_term_m` where that is above 0 |
| `contract_date_offset_m` | contract datum | whole number, any | `0` | Shifts the contract date against the technical start. Carried: Pflege, whose *Wartezeit* counts from the contract date (block 15). | — |
| `tax_start_year` | contract datum | whole number ≥ 0 | none: every row states its own value | Sets the start of the tax periods where it is not the year of issue. Carried by no product. | equals `issue_year` unless the contract was changed in a way that restarts the periods |
| `smoker` | contract datum | list `smoker`: `-`, `N`, `R`, `N10`, `NN` | `-` | Selects the mortality table by smoker status. Carried: KLV, RLV. | `-` where the class does not ask<br>RLV: `smoker_next` takes over from `smoker_change_m` |
| `lives` | contract datum | whole number 1 to 2 | `1` | Says whether one life or two are insured. Carried: KLV, RLV. | 2 gives `issue_age2`, `birth_year2`, `birth_month2`, `sex2`, `smoker2`, `joint_form` and `life2_alive_init` their meaning |
| `issue_age2` | contract datum | whole number ≥ 0 | `0` | Age of the second life, for joint rates and survivor benefits. Carried: KLV, Sofort, RLV. | of meaning only with `lives` = 2 |
| `birth_year2` | contract datum | whole number ≥ 0 | `0` | Cohort of the second life in a generation table. Carried: Sofort. | of meaning only with `lives` = 2 |
| `birth_month2` | contract datum | whole number 1 to 12 | `1` | Exact age of the second life. Carried by no product. | of meaning only with `lives` = 2 |
| `sex2` | contract datum | list `sex`: `M`, `F` | none: every row states its own value | Rates of the second life. Carried: KLV, RLV, Sofort. | of meaning only with `lives` = 2 |
| `smoker2` | contract datum | list `smoker`: `-`, `N`, `R`, `N10`, `NN` | `-` | Mortality table of the second life. Carried: KLV, RLV. | of meaning only with `lives` = 2<br>RLV: `N` or `R` with `lives` = 2 (held by the read cell); `-` stands for no second life |
| `joint_form` | contract datum | list `joint_form`: `first`, `last`, `survivor` | `first` | Says on which death the benefit falls or to whom it passes. Carried: KLV. | of meaning only with `lives` = 2<br>`survivor` goes with `survivor_share` above 0 |
| `life2_alive_init` | in-force value | 0 or 1 | `1` | Says whether the second life is still alive at the valuation date. Carried: KLV. | of meaning only with `lives` = 2<br>0 excludes `claim_status` = `survivor_annuity` as a state still to come |
| `occupation_class` | key | list `occupation_class`: `standard`, `BG1`, `BG2`, `BG3`, `BG4`, `BG5` | `standard` | Selects the occupation loading on incidence or mortality. Carried: BU. | RLV: `occupation_next` takes over at a change<br>BU: the key is read within the scheme `occ_scheme_id` |

**Group 1.4 benefit and premium** (27 columns)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `sum_assured` | contract datum | number ≥ 0 | `0.0` | The benefit base of a capital cover. Carried: KLV, FRV, RLV. | `benefit_schedule_id` shapes it over `policy_term_m`<br>`paid_up_si_init` takes its place with `prem_status` = `paid_up`<br>RLV: `sum_current_init` above 0 states its present level |
| `policy_term_m` | contract datum | whole number ≥ 0 | `0` | The agreed term of the cover. Carried: KLV, RLV. | at least `prem_term_m`<br>at least `duration_m_init`<br>0 where the class counts its term by ages (`ret_age`, `cover_end_age`) |
| `prem_term_m` | contract datum | whole number ≥ 0 | `0` | The agreed premium payment term. Carried: KLV, RV, FRV, Index, RLV. | at most `policy_term_m` where that is above 0<br>KLV, RLV: 12 with a single premium; FRV: 0 with `prem_form` = `single`<br>`duration_m_init` at or beyond it goes with `prem_status` = `complete` |
| `prem_form` | contract datum | list `prem_form`: `regular`, `single`, `combined` | `regular` | Tells a regular premium from a single premium. Carried: all ten. | `single` goes with `prem_freq` = `annual` (held by a test) and with `prem_status` = `complete`<br>`combined` needs both `prem_gross_level_pp` and a single amount |
| `prem_freq` | contract datum | list `frequency`: `annual`, `half_yearly`, `quarterly`, `monthly` | `annual` | Sets the instalments of the premium within the year and their loading. Carried: all ten. | `prem_freq_next` takes over from `change_m`<br>of no meaning with `prem_form` = `single` |
| `prem_gross_level_pp` | contract datum | number ≥ 0 | `0.0` | The agreed premium of a year, where the premium is an input and the benefit follows from it. Carried: KLV, Basis, RV, Index, Sofort, RLV, BU. | an amount of a year whatever `prem_freq`<br>0 means: the premium follows from the benefit<br>KLV, RLV, BU: above 0 takes the place of the premium of the equivalence, and 0 stands on every shipped point<br>BU: above 0 it goes before `prem_current_pp` and is the premium after the *Risikozuschlag* of `rating_factor`<br>Riester, FRV, Pflege: read by no formula |
| `prem_current_pp` | in-force value | number ≥ 0 | `0.0` | The premium of a year as paid at the valuation date, after indexations and adjustments. Carried: KLV, BU. | 0 means: derived, from the equivalence or from `prem_gross_level_pp` and `dyn_rate`<br>Pflege: the stated premium stands in the class column `premium_mth`, in euros a month |
| `prem_employer_share` | contract datum | number 0 to 1 | `0.0` | The share of the premiums the employer has financed, which counts when the employee leaves and goes on with own premiums (catalogue of Index, entries B9 and V18). Carried by no product. | a share of `prem_cum_pp_init`; whether it also splits the running premium the catalogue does not say<br>of meaning only with `layer` = `direct` |
| `premium_pattern_id` | key | list `premium_pattern_id`: `level`, `steigend_a`, `fallend_a` | `level` | Selects a premium that rises or falls by plan over the term. Carried: KLV. | `level` leaves `prem_gross_level_pp` and `dyn_rate` as they are |
| `rechnungszins` | contract datum | number ≥ 0 | `0.0` | The technical interest rate of reserve, premium and guarantee. Carried: KLV, Basis, Riester, RV, Index, Sofort, RLV, BU, Pflege. | `int_step_id` other than `none` replaces it step by step<br>`rf_int` = 0 takes it for the annuity factor |
| `int_step_id` | key | list `int_step_id`: `none`, `treppe_a`, `treppe_b` | `none` | Selects an interest rate that changes in steps over the term. Carried: KLV. | refines `rechnungszins`<br>KLV: for a short single premium, `prem_form` = `single` |
| `payout_plan_id` | key | list `payout_plan_id`: `none`, `plan_a`, `plan_b` | `none` | Selects the dates and shares of agreed part payments: the benefits on survival at fixed dates of a KLV in stages, the instalments of a Riester payout plan before its life annuity (catalogue of KLV, entry T3; of Riester, entry T7). Carried: KLV. | of meaning only for a tariff with part payments (`tariff_id` = `teilauszahlung`, `auszahlungsplan`) |
| `benefit_schedule_id` | key | list `benefit_schedule_id`: `konstant`, `linear_fallend`, `annuitaet_fallend_3pct` | `konstant` | Selects how the sum insured runs over the term. Carried: RLV. | shapes `sum_assured` over `policy_term_m`<br>RLV: `schedule_change_m` changes it |
| `benefit_scale_id` | key | list `benefit_scale_id`: `none`, `all_or_nothing`, `delib_std`, `bahr` | `none`; BU `all_or_nothing` | Selects the share of the benefit paid by degree of disability or care grade. Carried: Pflege. | Pflege: a `benefit_pct_pg1` to `benefit_pct_pg5` from 0 on takes the place of its share for that grade<br>BU: read with `disability_degree_init` |
| `death_benefit_form` | contract datum | list `death_benefit_form` of the class (table of the lists below) | by class: KLV, RLV `sum`; Basis, Sofort, BU, Pflege `none`; Riester `account`; Index `account_min_share`; else every row states its own value | Selects the benefit on death before a benefit phase. Carried: RV, FRV. | `sum` reads `sum_assured`<br>`premium_refund` and its variants read `prem_cum_pp_init`<br>class columns state parts of the form today: `death_ratio` (KLV), `db_incl_surplus` (RV), `db_pct` (FRV), `death_min_rate` (Index), `beitragsrueckgewaehr` (Pflege) |
| `risk_rider_sum` | contract datum | number ≥ 0 | `0.0` | The sum of a term rider on a savings contract. Carried: KLV. | — |
| `rating_factor` | contract datum | number ≥ 0 | `1.0` | Loads the risk premium of a substandard risk. Carried: KLV, RLV, BU, Pflege. | ends with `rating_end_m`<br>other than 1 goes with a `rating_kind` other than `none`<br>BU: a factor on the gross premium only; RLV: a factor on the mortality rate |
| `rating_add_permille` | contract datum | number ≥ 0 | `0.0` | Adds a flat extra mortality for a substandard risk. Carried: KLV. | ends with `rating_end_m` |
| `rating_age_shift` | contract datum | whole number, any | `0` | Rates a substandard risk as an older life. Carried: KLV. | ends with `rating_end_m` |
| `rating_end_m` | agreed event | whole number ≥ 0 | `0` | Ends a temporary rating. Carried: KLV. | of meaning only with a rating: `rating_factor` other than 1, `rating_add_permille` above 0 or `rating_age_shift` other than 0<br>in the past when at or below `duration_m_init` |
| `rating_kind` | contract datum | list `rating_kind`: `none`, `medical`, `occupation`, `both`, `unknown` | `none` | Says why a rating was set, for the rules of its review. Carried by no product. | other than `none` only with a rating (`rating_factor`, `rating_add_permille`, `rating_age_shift`) |
| `accident_rider_sum` | contract datum | number ≥ 0 | `0.0` | The additional sum on accidental death. Carried: KLV. | of meaning only with `prem_status` = `paying`: the rider cannot be made paid-up |
| `di_waiver` | contract datum | 0 or 1 | `0` | Switches the waiver of premium on disability on. Carried: KLV. | 1 allows `prem_status` = `waiver` |
| `di_rider_annuity` | contract datum | number ≥ 0 | `0.0` | The annuity of a disability rider on the contract. Carried: KLV. | — |
| `ci_share` | contract datum | number 0 to 1 | `0.0` | The share of the sum advanced on a critical illness. Carried: KLV. | a share of `sum_assured` |
| `care_rider_annuity` | contract datum | number ≥ 0 | `0.0` | The annuity of a care rider on the contract. Carried: KLV. | — |
| `survivor_rider_annuity` | contract datum | number ≥ 0 | `0.0` | The annuity of a survivors' rider on the contract. Carried: KLV. | — |

**Group 1.5 surplus** (12 columns)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `surplus_use` | contract datum | list `surplus_use` of the class (table of the lists below) | by class: Basis, Riester, RV `ansammlung`; FRV `fonds`; Index `index_wahl`; Sofort, Pflege `none`; BU `beitragsverrechnung`; else every row states its own value | Selects how the surplus of the premium-paying phase is used. Carried: KLV, RLV, RV. | `surplus_use_next` takes over from `surplus_switch_m`<br>`ansammlung` builds `av_sur_pp_init`, `bonus` builds `bonus_si_init`, `bonusrente` builds `bonus_annuity_pp_init`, `fonds` builds `surplus_units_init`<br>BU: the class column `beitragsverrechnung` carries the rate of the netting today |
| `surplus_use_next` | agreed event | list `surplus_use` of the class (table of the lists below); or `-` for empty | `-` | The use of surplus after an agreed switch. Carried: KLV. | of meaning only with `surplus_switch_m` above 0<br>empty (`-`) for no switch |
| `surplus_switch_m` | agreed event | whole number ≥ 0 | `0` | The month of the agreed switch of the surplus use. Carried: KLV. | of meaning only with `surplus_use_next` not empty<br>in the past when at or below `duration_m_init` |
| `surplus_use_payout` | contract datum | list `surplus_use_payout` of the class (table of the lists below) | by class: KLV, Riester, FRV, RLV, BU, Pflege `none`; Basis `teildynamisch`; Index `volldynamisch`; else every row states its own value | Selects how the surplus is used while a benefit is paid. Carried: RV, Sofort. | of meaning from the benefit phase on: `claim_status` = `annuity`, `claim` and the like, or a `ret_age` still to come |
| `av_sur_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the surplus account. Carried: KLV, Riester, RV. | above 0 goes with `surplus_use` = `ansammlung`, now or before a switch<br>0 with `duration_m_init` = 0 |
| `bonus_si_init` | in-force value | number ≥ 0 | `0.0` | Opens the bonus sum. Carried: KLV. | above 0 goes with `surplus_use` = `bonus`, now or before a switch<br>0 with `duration_m_init` = 0 |
| `term_bonus_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the terminal bonus entitlement. Carried: KLV. | 0 with `duration_m_init` = 0 |
| `bonus_res_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the reserve behind the bonus. Carried: KLV. | the reserve of `bonus_si_init` or of `bonus_annuity_pp_init` |
| `bonus_annuity_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the bonus annuity of a deferred annuity. Carried by no product. | above 0 goes with `surplus_use` = `bonusrente`, now or before a switch |
| `risk_bonus_pct` | contract datum | number ≥ 0 | `0.0` | The bonus on the risk benefit paid from surplus. Carried: KLV. | of meaning with `surplus_use` = `todesfallbonus` (RLV) or `risikobonus` (Pflege) |
| `bwr_key_init` | in-force value | number ≥ 0 | `0.0` | Opens the key of the contract by which its share of the valuation reserves is measured, allotted by half at maturity, death and surrender (catalogue of KLV, entries U8 and B4). Carried by no product. | `sockel_pp_init` is set against what it allots |
| `sockel_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the base amount (*Sockelbetrag*) of the participation in the valuation reserves, declared yearly and set against the allotment (catalogue of KLV, entries U9 and B4). Carried: KLV. | set against what `bwr_key_init` allots<br>Index: the class column `sockel_cum_pp_init` holds the sum to date, with interest |

**Group 1.6 status and in-force values** (37 columns)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `prem_status` | status | list `prem_status` of the class (table of the lists below) | by class: KLV, Basis, Riester, RV, FRV, Index, RLV, BU, Pflege `paying`; Sofort `complete` | The premium side of the state the contract is in at the valuation date. Carried: KLV, Basis, Riester, RV, FRV, Index, RLV, BU, Pflege. | `complete` with `prem_form` = `single` or `duration_m_init` at or beyond `prem_term_m`<br>`paid_up` with `pup_m` from 1 to `duration_m_init` + 1 where `pup_m` is stated, and with `paid_up_si_init` or `paid_up_annuity_pp_init`<br>`deferred` with `deferral_m_left` above 0<br>`paused` with `pause_m_left` above 0<br>`arrears` with `arrears_pp_init` above 0<br>`waiver` with a `claim_status` in claim or with `di_waiver` = 1<br>Basis: the class column `paidup_at_init` = 1 states `paid_up` today |
| `claim_status` | status | list `claim_status` of the class (table of the lists below) | by class: KLV, Basis, Riester, RV, FRV, Index, RLV `none`; Sofort `annuity`; else every row states its own value | The benefit side of the state, the phases of the contract included. Carried: BU, Pflege. | `annuity`, `guarantee_runoff`, `survivor_annuity` and `payout_suspended` go with `annuity_duration_m_init` and `annuity_pp_init`<br>`guarantee_runoff` with `guarantee_m_left_init` other than 0<br>`survivor_annuity` with `lives` = 2 and `life2_alive_init` = 1<br>`payout_suspended` with `payout_arrears_pp_init`<br>`call_phase` with `call_from_m` in the past or an age from `ret_age_earliest` on<br>`extension_phase` with `extend_term_m` above 0<br>`glide` with a `glide_rule_id` other than `none`<br>`claim`, `au_claim`, `di_claim`, `pg1` to `pg5` and `ps1` to `ps3` go with `claim_duration_m_init` and `res_claim_pp_init`<br>`claim_pending` with `claim_pending_m_init`<br>BU: `claim_limited` with `claim_ack_m_left`, `runoff` with `runoff_m_init`<br>independent of `prem_status` |
| `pols_if_init` | in-force value | number > 0 | none: every row states its own value | The number of policies the point stands for. Carried: all ten. | — |
| `av_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the account value or the conventional reserve of a savings contract. Carried: Basis, Riester, RV, Index. | 0 with `duration_m_init` = 0 unless a single premium is already in<br>FRV: the fund balance is `fund_units_init` × `unit_price_init`, not this column |
| `res_tariff_pp_init` | in-force value | number, any | `0.0` | States the tariff reserve where it is not to be computed. Carried by no product. | 0 means: computed |
| `res_claim_pp_init` | in-force value | number ≥ 0 | `0.0` | States the reserve of a benefit in payment where it is not to be computed. Carried by no product. | of meaning only with a `claim_status` in claim or in payment<br>0 means: computed |
| `prem_cum_pp_init` | in-force value | number ≥ 0 | `0.0` | The premiums paid to date, base of a premium refund and of a premium guarantee. Carried: KLV, RV, FRV, Index. | 0 with `duration_m_init` = 0<br>RV: `refund_base_pp_init` above 0 takes its place as the base of the refund<br>Index: before the instalment loading; RV, FRV: as paid |
| `topup_cum_pp_init` | in-force value | number ≥ 0 | `0.0` | The top-ups paid to date, kept apart within the premiums paid (catalogues of Basis, entries B1 and K4; of Riester, entry B3; of FRV, entry B7). Carried by no product. | a part of `prem_cum_pp_init`: the catalogues break the premiums paid down by regular premiums and top-ups, and FRV's sum of the premiums paid counts a top-up<br>0 with `duration_m_init` = 0 |
| `prem_rider_cum_pp_init` | in-force value | number ≥ 0 | `0.0` | The rider premiums paid to date, to be kept out of a refund or guarantee base. Carried by no product. | a part of `prem_cum_pp_init`: the catalogues break the premiums paid down by main insurance, riders and top-ups, and a refund or guarantee base is the premiums paid less this part<br>RV: `refund_base_pp_init` states the base where it is not derived |
| `wd_cum_pp_init` | in-force value | number ≥ 0 | `0.0` | The withdrawals taken to date, which reduce a refund or guarantee base. Carried by no product. | 0 with `duration_m_init` = 0 |
| `paid_up_si_init` | in-force value | number ≥ 0 | `0.0` | The reduced sum of a paid-up capital cover. Carried: KLV. | of meaning only with `prem_status` = `paid_up`<br>at most `sum_assured` |
| `paid_up_annuity_pp_init` | in-force value | number ≥ 0 | `0.0` | The reduced annuity of a paid-up annuity or risk cover. Carried: RV. | of meaning only with `prem_status` = `paid_up` |
| `paid_up_m_init` | in-force value | whole number ≥ 0 | `0` | The time since the contract was made paid-up, for reinstatement limits. Carried by no product. | of meaning only with `prem_status` = `paid_up`<br>at most `duration_m_init` |
| `reinstate_count_init` | in-force value | whole number ≥ 0 | `0` | The reinstatements already used. Carried by no product. | — |
| `arrears_pp_init` | in-force value | number ≥ 0 | `0.0` | The premium owed and overdue. Carried: KLV. | above 0 goes with `prem_status` = `arrears` |
| `deferred_prem_pp_init` | in-force value | number ≥ 0 | `0.0` | The deferred premium still owed. Carried: KLV. | above 0 goes with `deferral_m_left` or `deferral_instalments_left` above 0 |
| `deferral_m_left` | in-force value | whole number ≥ 0 | `0` | The rest of a running premium deferral. Carried: KLV. | above 0 goes with `prem_status` = `deferred` |
| `deferral_interest` | contract datum | 0 or 1 | `0` | Says whether deferred premium bears interest. Carried: KLV. | of meaning only with `deferred_prem_pp_init` above 0 |
| `deferral_instalments_left` | in-force value | whole number ≥ 0 | `0` | The rest of the repayment of deferred premium. Carried: KLV. | of meaning only with `deferred_prem_pp_init` above 0 |
| `pause_m_left` | in-force value | whole number ≥ 0 | `0` | The rest of a running premium pause. Carried: KLV. | above 0 goes with `prem_status` = `paused` |
| `pause_m_used_init` | in-force value | whole number ≥ 0 | `0` | The pause already used, against the limit of the tariff. Carried: KLV. | at most `duration_m_init` |
| `pause_effect` | contract datum | list `pause_effect`: `benefit`, `term`, `reserve`, `fund`, `premium`, `guarantee_new_basis`, `guarantee_unchanged` | `benefit` | Says what a premium pause reduces: benefit, term, reserve, fund, premium or guarantee. Carried: KLV. | of meaning only with a pause: `pause_m_left` or `pause_m_used_init` above 0 |
| `loan_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the policy loan. Carried: KLV. | above 0 gives `loan_rate` its meaning |
| `loan_rate` | contract datum | number ≥ 0 | `0.0` | The interest on the policy loan. Carried: KLV. | of meaning only with `loan_pp_init` above 0 |
| `prem_deposit_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the premium deposit. Carried: KLV. | — |
| `admin_res_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the reserve for administration expenses of premium-free periods. Carried: KLV. | — |
| `res_topup_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens a strengthening of the reserve financed by the contract itself, such as the filling up to the minimum surrender value (catalogue of KLV, entry B8). Carried by no product. | — |
| `acq_open_pp_init` | in-force value | number ≥ 0 | `0.0` | The acquisition cost not yet amortised, where it is not derived from the duration. Carried: KLV. | 0 means: derived from `duration_m_init`<br>above 0 goes with `acq_m_left_init` above 0<br>RV: the class column `alpha_amort_pp_init` states the part already amortised, its complement |
| `acq_m_left_init` | in-force value | whole number ≥ 0 | `0` | The rest of the amortisation of the acquisition cost. Carried: KLV. | of meaning only with `acq_open_pp_init` above 0 |
| `dyn_objections_init` | in-force value | whole number ≥ 0 | `0` | The indexations declined, against the limit after which the right lapses. Carried by no product. | of meaning only with `dyn_rate` above 0 |
| `nv_count_init` | in-force value | whole number ≥ 0 | `0` | The guaranteed insurability increases already taken, by number. Carried by no product. | read with `nv_m` and `nv_sum`<br>RLV: the class column `nvg_schedule_id` carries the increases today |
| `nv_sum_used_init` | in-force value | number ≥ 0 | `0.0` | The guaranteed insurability increases already taken, by sum. Carried: KLV. | read with `nv_sum` and `nv_end_age` |
| `claims_count_init` | in-force value | whole number ≥ 0 | `0` | The earlier claims of the contract. Carried by no product. | — |
| `transfer_in_pp_init` | in-force value | number ≥ 0 | `0.0` | The capital brought in from another provider. Carried by no product. | at least `transfer_in_guar_pp_init`<br>the past of `transfer_in_m` and `transfer_in_amount` |
| `transfer_in_guar_pp_init` | in-force value | number ≥ 0 | `0.0` | The guaranteed part of the capital brought in. Carried by no product. | a part of `transfer_in_pp_init` |
| `other_annuity_pp` | in-force value | number ≥ 0 | `0.0` | The annuity from other contracts that counts towards a threshold of commutation. Carried by no product. | Riester: read with the class column `commute_defer` |
| `manual_adj_pp_init` | in-force value | number, any | `0.0` | A manual correction of the opening value. Carried: KLV. | goes with `special_terms_id`: a goodwill credit or a correction by hand of a contract with special terms<br>which opening value it corrects is not said |

**Group 1.7 agreed future events** (31 columns)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `pup_m` | agreed event | whole number ≥ 0 | `0` | The month of the agreed or already made conversion to a paid-up contract. Carried: KLV, Riester, RV, FRV. | in the past when from 1 to `duration_m_init`; `prem_status` = `paid_up` then says the same<br>at most `prem_term_m`<br>read with `bfz_share` |
| `bfz_share` | agreed event | number 0 to 1 | `1.0` | The share of the contract made paid-up. Carried: KLV. | of meaning only with `pup_m` above 0 |
| `reinstate_m` | agreed event | whole number ≥ 0 | `0` | The month of an agreed reinstatement. Carried: KLV. | of meaning only with `pup_m` above 0 or `prem_status` = `paid_up`<br>later than `pup_m` |
| `dyn_rate` | contract datum | number ≥ 0 | `0.0` | The agreed indexation of the premium. Carried: Basis, RV, FRV, BU. | ends with `dyn_end_m`<br>`dyn_form` and `dyn_step_form` say on what and how often<br>BU: effective only with the class column `premium_form` = `dynamik` |
| `dyn_end_m` | agreed event | whole number ≥ 0 | `0` | Ends the indexation. Carried by no product. | of meaning only with `dyn_rate` above 0 |
| `dyn_form` | contract datum | list `dyn_form`: `premium`, `benefit` | `premium` | Says whether the indexation is set on the premium or on the benefit. Carried by no product. | of meaning only with `dyn_rate` above 0 |
| `dyn_step_form` | contract datum | list `dyn_step_form`: `annual`, `triennial` | `annual` | The rhythm of the indexation. Carried by no product. | of meaning only with `dyn_rate` above 0 |
| `topup_m` | agreed event | whole number ≥ 0 | `0` | The month of an agreed top-up. Carried: KLV, FRV. | above 0 goes with `topup_amount` above 0<br>in the past when at or below `duration_m_init` |
| `topup_amount` | agreed event | number ≥ 0 | `0.0` | The amount of the top-up. Carried: KLV, FRV. | of meaning only with `topup_m` above 0 |
| `topup_effect` | agreed event | list `topup_effect`: `term`, `benefit`, `fund`, `new_slice`, `prem_buyout`, `guarantee_new_basis`, `guarantee_unchanged` | `benefit`; KLV `term` | Says what the top-up raises or changes. Carried: KLV. | of meaning only with `topup_m` above 0 |
| `nv_m` | agreed event | whole number ≥ 0 | `0` | The month of a guaranteed insurability increase. Carried by no product. | above 0 goes with `nv_sum` above 0<br>at an age below `nv_end_age` where that is above 0 |
| `nv_sum` | agreed event | number ≥ 0 | `0.0` | The sum or annuity of the increase. Carried: KLV. | of meaning only with `nv_m` above 0 |
| `nv_end_age` | contract datum | whole number ≥ 0 | `0` | The end of the right to increase. Carried by no product. | — |
| `wd_m` | agreed event | whole number ≥ 0 | `0` | The month of an agreed withdrawal. Carried: FRV. | above 0 goes with `wd_amount` above 0<br>in the past when at or below `duration_m_init` |
| `wd_amount` | agreed event | number ≥ 0 | `0.0` | The amount of the withdrawal. Carried: FRV. | of meaning only with `wd_m` above 0 |
| `call_from_m` | agreed event | whole number ≥ 0 | `0` | Opens the phase in which the benefit can be called early. Carried: KLV. | in the past goes with `claim_status` = `call_phase`<br>the annuity classes state the same window by `ret_age_earliest` |
| `extend_term_m` | agreed event | whole number ≥ 0 | `0` | The length of an agreed extension of the term. Carried by no product. | RLV: goes with `extend_m` above 0<br>the annuity classes state the same window by `ret_age_latest` |
| `extend_m` | agreed event | whole number ≥ 0 | `0` | The month from which the extension holds. Carried by no product. | of meaning only with `extend_term_m` above 0 |
| `annuitize_share` | agreed event | number 0 to 1 | `0.0` | The share of the capital that becomes an annuity at the end of the deferment. Carried: KLV. | the reverse of the class columns read today: `kapitalwahl_rate` (RV), `teilkapital_share` (Riester), `kapitalwahl` (FRV), `ann_option` (Index) |
| `change_m` | agreed event | whole number ≥ 0 | `0` | The month of an agreed change of the contract. Carried: KLV. | gives `prem_freq_next`, `annuity_freq_next` and `guarantee_period_m_next` their meaning<br>one month for all of them: two changes at different dates cannot be stated |
| `prem_freq_next` | agreed event | list `frequency`: `annual`, `half_yearly`, `quarterly`, `monthly`; or `-` for empty | `-` | The premium frequency after the change. Carried: KLV. | of meaning only with `change_m` above 0<br>empty (`-`) for no change |
| `prem_adj_m` | agreed event | whole number ≥ 0 | `0` | The month of an agreed adjustment of the premium. Carried by no product. | above 0 goes with a `prem_adj_factor` other than 1 |
| `prem_adj_factor` | agreed event | number > 0 | `1.0` | The factor of the adjustment. Carried by no product. | of meaning only with `prem_adj_m` above 0 |
| `transfer_in_m` | agreed event | whole number ≥ 0 | `0` | The month of a transfer in still to come. Carried by no product. | above 0 goes with `transfer_in_amount` above 0 |
| `transfer_in_amount` | agreed event | number ≥ 0 | `0.0` | The amount of that transfer. Carried by no product. | of meaning only with `transfer_in_m` above 0 |
| `transfer_out_m` | agreed event | whole number ≥ 0 | `0` | The month of a transfer out. Carried by no product. | above 0 only with `transfer_allowed` = 1 |
| `transfer_allowed` | contract datum | 0 or 1 | `1` | Says whether the contract may be transferred. Carried by no product. | — |
| `va_m` | agreed event | whole number ≥ 0 | `0` | The month of a pension-rights split. Carried by no product. | above 0 goes with `va_share` above 0 |
| `va_share` | agreed event | number 0 to 1 | `0.0` | The share split off. Carried by no product. | of meaning only with `va_m` above 0 |
| `va_origin` | contract datum | 0 or 1 | `0` | Marks a contract that arose from a split. Carried by no product. | 1 goes with `slice_kind` = `versorgungsausgleich` |
| `collective_exit_m` | agreed event | whole number ≥ 0 | `0` | The month the contract leaves its group agreement and loses its terms. Carried by no product. | of meaning only with a `collective_id` other than `none` |

**Group 1.8 annuity and benefit phase** (37 columns)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `ret_age` | contract datum | whole number ≥ 0 | `0` | The agreed start of the annuity, as an age. Carried: Basis, Riester, FRV, Index. | RV, Sofort: `issue_age` + `deferment_period_m` // 12; the two columns state one fact and `deferment_period_m` is the one read<br>between `ret_age_earliest` and `ret_age_latest` where those are above 0<br>0 where the class has no annuity start |
| `deferment_period_m` | contract datum | whole number ≥ 0 | `0` | The agreed deferment period, as a term in months. Carried: RV, Sofort. | RV, Sofort: 12 × (`ret_age` − `issue_age`) on the shipped points; nothing holds the two together<br>0 with an annuity that starts at once |
| `ret_month` | contract datum | whole number 1 to 12 | `1` | Places the start of the annuity in the calendar year. Carried by no product. | of meaning only with `ret_age` above 0 |
| `ret_age_earliest` | contract datum | whole number ≥ 0 | `0` | Opens the window of a flexible start. Carried by no product. | at most `ret_age`<br>0 means `ret_age` |
| `ret_age_latest` | contract datum | whole number ≥ 0 | `0` | Closes the window of a flexible start. Carried by no product. | at least `ret_age`<br>0 means `ret_age` |
| `ret_shift_m` | agreed event | whole number, any | `0` | Moves the start of the annuity by whole months. Carried by no product. | of meaning only with `ret_age` or `deferment_period_m` above 0 |
| `rf_guar_pp` | contract datum | number ≥ 0 | `0.0` | The guaranteed annuity factor. Carried: Basis, Riester, RV. | 0 means: from the tariff or a table; FRV: the class column `rentenfaktor_id` selects the table today<br>read with `rf_guar_share` and `rf_form` |
| `rf_guar_share` | contract datum | number 0 to 1 | `1.0` | The part of the factor that is guaranteed. Carried by no product. | of meaning only where an annuity factor applies (`rf_guar_pp` or a table) |
| `rf_form` | contract datum | list `rf_form`: `guar_max`, `guar_only`, `current_min_annuity`, `current_only`, `at_start_min`, `share_of_current` | `guar_max` | Says how guaranteed and current factor combine at the start of the annuity. Carried by no product. | of meaning only where an annuity factor applies |
| `rf_int` | contract datum | number ≥ 0 | `0.0` | The interest rate inside the annuity factor. Carried by no product. | 0 means `rechnungszins` |
| `rf_clause` | contract datum | list `rf_clause`: `fixed`, `trustee` | `fixed` | Says whether the factor may be reduced with a trustee. Carried by no product. | `trustee` gives `rf_reduced` its meaning |
| `rf_reduced` | in-force value | 0 or 1 | `0` | Marks a factor already reduced. Carried by no product. | 1 only with `rf_clause` = `trustee` |
| `annuity_guar_pp` | contract datum | number ≥ 0 | `0.0` | The guaranteed annuity in euros where the contract states it and not a factor. Carried by no product. | 0 means: from `rf_guar_pp`<br>read by no formula; no cell has the name: FRV's result cell is `annuity_rf_guar_pp(t)` and Sofort's cell of the guaranteed instalment `annuity_guar_inst_pp(t)`, each published as a column `annuity_guar_pp` of a result frame |
| `guarantee_period_m` | contract datum | whole number ≥ 0 | `0`; FRV `120` | The period over which the annuity is paid whether or not the insured lives. Carried: Basis, Riester, RV, Sofort. | at most `annuity_term_m` where that is above 0<br>Sofort: above 0 only with `annuity_death_form` = `none` (held by its check of the death options)<br>RV, Riester, FRV: `annuity_death_form` = `guarantee_period` names it as the death benefit |
| `guarantee_period_m_next` | agreed event | whole number ≥ 0 | `0` | The guarantee period after an agreed change. Carried by no product. | of meaning only with `change_m` above 0<br>0 means: unchanged |
| `annuity_death_form` | contract datum | list `annuity_death_form`: `none`, `guarantee_period`, `premium_refund_less_annuity`, `capital_less_annuity`, `partial`, `lump_sum`, `multiple`, `fund_linked_db` | `none`; Riester, RV, FRV `guarantee_period` | Selects the benefit on death while the annuity is paid. Carried: Sofort. | `guarantee_period` reads `guarantee_period_m`<br>`premium_refund_less_annuity` reads `prem_cum_pp_init` or the single premium and `annuity_paid_cum_pp_init`<br>`capital_less_annuity` reads `capital_conv_pp_init`<br>`partial` reads Sofort's class column `refund_pct`<br>Sofort: other than `none` only with `guarantee_period_m` = 0 and `survivor_share` = 0 |
| `annuity_term_m` | contract datum | whole number ≥ 0 | `0` | The term of a temporary annuity. Carried by no product. | 0 means: for life |
| `annuity_freq` | contract datum | list `frequency`: `annual`, `half_yearly`, `quarterly`, `monthly` | `monthly` | The instalments of the annuity within the year. Carried: Sofort. | `annuity_freq_next` takes over from `change_m`<br>Sofort: a key of `ann_freq_table.csv` |
| `annuity_freq_next` | agreed event | list `frequency`: `annual`, `half_yearly`, `quarterly`, `monthly`; or `-` for empty | `-` | The annuity frequency after the change. Carried by no product. | of meaning only with `change_m` above 0<br>empty (`-`) for no change |
| `annuity_timing` | contract datum | list `annuity_timing`: `advance`, `arrears` | `advance` | Says whether an instalment falls at the start or the end of its period. Carried: Sofort. | — |
| `annuity_esc_rate` | contract datum | number ≥ 0 | `0.0` | The agreed rise of a benefit in payment. Carried: BU, Pflege. | BU steps on the anniversary of the onset, Pflege compounds monthly: one column, two clocks<br>Pflege: `esc_max_m` limits it and `annuity_esc_factor_init` states the rise so far |
| `survivor_share` | contract datum | number 0 to 1 | `0.0` | The share of the annuity that passes to a survivor. Carried: Basis, Sofort. | Sofort: above 0 goes with `lives` = 2 and the columns of the second life<br>Basis: read with one life, as a collective survivor's cover<br>above 0 goes with `joint_form` = `survivor` |
| `annuity_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the guaranteed annuity of a contract in payment. Carried: Basis, Sofort. | 0 means: derived<br>above 0 goes with a `claim_status` in payment, or with a stated annuity of a point in force<br>Sofort: the instalment is this amount over the instalments of `annuity_freq` |
| `annuity_sur_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the annuity from surplus. Carried by no product. | of meaning only with a `claim_status` in payment<br>at least `annuity_sur_guar_pp_init` |
| `annuity_sur_guar_pp_init` | in-force value | number ≥ 0 | `0.0` | The part of the surplus annuity that is guaranteed. Carried by no product. | a part of `annuity_sur_pp_init` |
| `annuity_duration_m_init` | in-force value | whole number ≥ 0 | `0` | The time the annuity has been paid. Carried by no product. | of meaning only with a `claim_status` in payment<br>at most `duration_m_init` |
| `guarantee_m_left_init` | in-force value | whole number ≥ −1 | `-1` | The rest of the guarantee period. Carried by no product. | −1 means: `guarantee_period_m` less `annuity_duration_m_init`, not below 0<br>at most `guarantee_period_m` |
| `annuity_paid_cum_pp_init` | in-force value | number ≥ 0 | `0.0` | The annuities paid to date, which a refund on death is reduced by. Carried by no product. | of meaning only with a `claim_status` in payment |
| `capital_conv_pp_init` | in-force value | number ≥ 0 | `0.0` | The capital at the start of the annuity, base of a capital refund. Carried by no product. | of meaning only with a `claim_status` in payment |
| `payout_arrears_pp_init` | in-force value | number ≥ 0 | `0.0` | Annuity owed and not yet paid. Carried by no product. | above 0 goes with `claim_status` = `payout_suspended` |
| `overpaid_pp_init` | in-force value | number ≥ 0 | `0.0` | Annuity paid in excess and to be recovered. Carried by no product. | — |
| `cover_end_age` | contract datum | whole number ≥ 0 | `0` | The end of the cover of a risk product, as an age. Carried: BU. | above `issue_age`<br>BU: read with the class column `benefit_end_age`<br>RLV: read by no formula, its cover ends with `policy_term_m`; the end age derived from the term is the cell `term_end_age()` |
| `prem_end_age` | contract datum | whole number ≥ 0 | `0` | The end of the premium payment, as an age. Carried: Pflege. | at most `cover_end_age` where that is above 0<br>BU: equal to `cover_end_age` on every shipped point, and not read<br>Pflege: 110 stands for lifelong |
| `karenz_m` | contract datum | whole number ≥ 0 | `0` | The waiting time between the onset of a claim and the first payment. Carried: BU, Pflege. | — |
| `karenz_m_left_init` | in-force value | whole number ≥ 0 | `0` | The rest of that waiting time for a claim that has begun. Carried by no product. | at most `karenz_m`<br>of meaning only with a `claim_status` in claim |
| `claim_duration_m_init` | in-force value | whole number ≥ 0 | `0` | The time since the onset, at which recovery and death rates of the claim are read. Carried: BU. | of meaning only with a `claim_status` in claim<br>at most `duration_m_init` |
| `claim_pending_m_init` | in-force value | whole number ≥ 0 | `0` | The time a reported claim has been pending. Carried by no product. | of meaning only with `claim_status` = `claim_pending` |

**Group 1.9 funds and guarantee** (17 columns)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `fund_units_init` | in-force value | number ≥ 0 | `0.0` | Opens the fund holding. Carried: FRV. | times `unit_price_init` it is the fund balance<br>at least `surplus_units_init` |
| `unit_price_init` | in-force value | number > 0 | `100.0` | Values the fund holding at the valuation date. Carried: KLV, FRV. | of meaning only with `fund_units_init` above 0 |
| `surplus_units_init` | in-force value | number ≥ 0 | `0.0` | The fund units that stem from surplus. Carried: KLV. | a part of `fund_units_init` |
| `fund_id` | key | list `fund_id`: `composite`, `fonds_a`, `fonds_b` | `composite` | Selects the fund, with its return path and its charges. Carried by no product. | of meaning with `fund_alloc_id` = `single`; an allocation names its funds itself |
| `fund_alloc_id` | key | list `fund_alloc_id`: `single`, `mix_a`, `mix_b` | `single` | Selects the split of the premium over several funds. Carried by no product. | `single` goes with one `fund_id` |
| `fund_alloc_next_id` | agreed event | list `fund_alloc_id`: `single`, `mix_a`, `mix_b`; or `-` for empty | `-` | The allocation after an agreed switch. Carried by no product. | of meaning only with `fund_switch_m` above 0<br>empty (`-`) for no switch |
| `fund_switch_m` | agreed event | whole number ≥ 0 | `0` | The month of the agreed fund switch. Carried by no product. | of meaning only with `fund_alloc_next_id` not empty<br>FRV: `fund_switches_used_init` counts the switches made |
| `rebalancing` | contract datum | 0 or 1 | `0` | Says whether the funds are brought back to the allocation. Carried by no product. | of meaning only with a `fund_alloc_id` other than `single` |
| `glide_rule_id` | key | list `glide_rule_id`: `none`, `standard` | `none` | Selects the rule that moves the balance to safer assets before the end. Carried: FRV. | other than `none` allows `claim_status` = `glide`<br>FRV: a key of `glide_rule_table.csv` |
| `units_guard_init` | in-force value | number ≥ 0 | `0.0` | Opens the holding in the guarantee fund. Carried by no product. | times `unit_price_guard_init` it is the balance of the guarantee fund |
| `unit_price_guard_init` | in-force value | number > 0 | `100.0` | Values the holding in the guarantee fund. Carried by no product. | of meaning only with `units_guard_init` above 0 |
| `guar_level` | contract datum | number 0 to 1 | `0.0` | The share of the premiums guaranteed at the end. Carried: Index. | `guarantee_base` and `guarantee_scope` say of what and when<br>`guar_capital_pp` = 0 is derived from it |
| `guarantee_base` | contract datum | list `guarantee_base`: `gross`, `savings` | `gross` | Says whether gross premiums or the savings parts are guaranteed. Carried by no product. | of meaning only with `guar_level` or `guar_capital_pp` above 0 |
| `guarantee_scope` | contract datum | list `guarantee_scope`: `maturity`, `surrender`, `call_phase` | `maturity` | Says when the guarantee holds: at maturity, on surrender or in the call phase. Carried by no product. | of meaning only with `guar_level` or `guar_capital_pp` above 0 |
| `guar_capital_pp` | contract datum | number ≥ 0 | `0.0` | The guaranteed capital in euros where the contract states it. Carried: RV. | 0 means: from `guar_level`; RV: none stated<br>Riester: the class column `guar_pp_init` carries the accumulated guarantee today |
| `lockin_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the gains already locked in. Carried: Index. | above 0 goes with a `lockin_rule` other than `none`, or with Index' yearly lock-in |
| `lockin_rule` | contract datum | list `lockin_rule`: `none`, `annual`, `monthly`, `plan` | `none` | Selects the rule by which gains are locked in. Carried by no product. | — |

### The columns of a class

The 175 columns of one class each, per product in the order of its `schema_columns.csv`: first the columns the table carried before the build, which have no neutral value because every row states its own, then the columns the build added (stage A3). A column named in two products (`scenario_id`, `cost_group`, `rf_scenario_id`) is a column of each class and has a row in each.

**KLV** (`products/kapitallebensversicherung/schema_columns.csv`: 4 columns, 4 carried before the build, 0 added)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `death_ratio` | contract datum | number ≥ 0 | none: every row states its own value | The death benefit as a multiple of the sum insured (read today). | a multiple of `sum_assured`<br>states a part of what `death_benefit_form` is to select |
| `unterjaehrig_form` | contract datum | list `unterjaehrig_form` of the class: `unecht`, `echt` | none: every row states its own value | Selects how instalments within the year are charged (read today). | of meaning only with a `prem_freq` other than `annual` |
| `zillmer_on` | contract datum | 0 or 1 | none: every row states its own value | Switches the zillmering of the reserve (read today). | stands beside `net_tariff`: a tariff without acquisition commission has nothing to zillmer |
| `scenario_id` | key | text | none: every row states its own value | Selects the path of the surplus rates of the run (read today). | a key of `surplus_rate_table.csv`; a key of the run, not of the contract |

**Basis** (`products/basisrente/schema_columns.csv`: 16 columns, 8 carried before the build, 8 added)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `zuzahlung_pp` | contract datum | number ≥ 0 | none: every row states its own value | The nominal yearly recurring top-up, before the take-up the model assumes (read today). | paid through the policy year that `zuzahlung_end_m` closes<br>stands beside the single top-up of `topup_m` and `topup_amount` |
| `zuzahlung_end_m` | agreed event | whole number ≥ 0 | none: every row states its own value | The last policy month with a recurring top-up (read today). | of meaning only with `zuzahlung_pp` above 0<br>0 means: no top-up, unlike the other `…_end_m` columns, where 0 means never ending<br>in the past when at or below `duration_m_init` |
| `paidup_at_init` | in-force value | 0 or 1 | none: every row states its own value | Marks a contract paid-up at the valuation date (read today). | 1 says what `prem_status` = `paid_up` says; Basis' `prem_status()` reads the common column where it is 0 |
| `buz_prem_share` | contract datum | number 0 to 1 | none: every row states its own value | The share of the premium that buys the disability rider (read today). | a share of the whole contribution of a year, `prem_gross_level_pp` and `zuzahlung_pp`<br>below 0.50 by the rule for the rider; the check does not hold it<br>above 0 says what `di_waiver` and `di_rider_annuity` are to state |
| `cost_group` | key | text | none: every row states its own value | Selects the cost set of the tariff (read today). | a key of `charge_table.csv`<br>carries what `tariff_generation`, `net_tariff`, `tariff_tier` and `sales_channel` are to select |
| `beh_table_id` | key | text | none: every row states its own value | Selects the behaviour assumptions of the run (read today). | a key of `behaviour_table.csv`; a key of the run |
| `scenario_id` | key | text | none: every row states its own value | Selects the surplus scenario of the run (read today). | a key of `surplus_table.csv`; a key of the run |
| `rf_scenario_id` | key | text | none: every row states its own value | Selects the scenario of the current annuity factor (read today). | a key of `rentenfaktor_table.csv`; a key of the run |
| `certified` | contract datum | 0 or 1 | `1` | Marks a certified Basisrente; a contract of the first years was closed without a certification and may carry cost forms and fees that a certified tariff must not (catalogue of the class, entry G6). | 0 goes with a `tariff_generation` before the certification |
| `marital_status` | in-force value | list `marital_status` of the class: `unknown`, `single`, `partner` | `unknown` | Says whether a survivor entitled to an annuity exists, as a state of the contract where the model sets one flat probability for all today; the entitlement ends without a substitute on a divorce or the death of the partner (catalogue of the class, entries B10 and V19). | `unknown` means: the flat probability of today<br>`partner` gives `survivor_share` and the columns of the second life their meaning |
| `child_birth_year` | in-force value | whole number ≥ 0 | `0` | The birth year of the youngest child entitled to an orphan's annuity, which is paid to the end of the child benefit, to age 25 at the longest (catalogue of the class, entries B10 and Z7). | 0 for none |
| `di_claim_end_age` | contract datum | whole number ≥ 0 | `0` | The end of the benefit of the disability component, after which the old-age annuity begins (catalogue of the class, entries V17 and T9). | of meaning only with a disability component: `buz_prem_share`, `di_rider_annuity` or `claim_status` = `di_claim`<br>0 with `di_lifelong` = 1 |
| `di_lifelong` | contract datum | 0 or 1 | `0` | Says that the disability benefit is paid for life, as in the stand-alone contract on reduced earning capacity (catalogue of the class, entries V17 and T9). | 1 excludes a `di_claim_end_age` above 0<br>1 goes with `tariff_id` = `basis_em` |
| `guarantee_form` | contract datum | list `guarantee_form` of the class: `continue`, `annuitize_pv` | `continue` | Says how the guarantee period is served after a death: `continue` pays the instalments on to the survivors, as the model does today, `annuitize_pv` turns the present value of the outstanding instalments into an annuity (catalogue of the class, entry V16). | of meaning only with `guarantee_period_m` above 0 |
| `pols_gtd_init` | in-force value | number ≥ 0 | `0.0` | Opens the count of the payments that run on in the guarantee period after the death of the insured life (catalogue of the class, entry B8). | of meaning only with `guarantee_period_m` above 0 and a contract in payment<br>states for the cohort what `claim_status` = `guarantee_runoff` states for a contract |
| `surv_ann_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the survivor's or orphan's annuity in payment after the death of the insured life (catalogue of the class, entry B8). | of meaning only with `survivor_share` above 0<br>goes with `claim_status` = `survivor_annuity` |

**Riester** (`products/riester_rente/schema_columns.csv`: 24 columns, 13 carried before the build, 11 added)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `beitragssumme` | contract datum | number ≥ 0 | none: every row states its own value | The *Beitragssumme* fixed at conclusion, base of the acquisition charge and of the initial commission (read today). | — |
| `contrib_form` | contract datum | list `contrib_form` of the class: `mindest`, `fixed` | none: every row states its own value | Says how the own contribution is set: by the statutory minimum or as a fixed amount (read today). | selects which of `contrib_fixed_pp` and `contrib_ratio` is read |
| `contrib_fixed_pp` | contract datum | number ≥ 0 | none: every row states its own value | The fixed own contribution of a year (read today). | of meaning only with `contrib_form` = `fixed` |
| `contrib_ratio` | contract datum | number ≥ 0 | none: every row states its own value | The share of the minimum own contribution that is paid (read today). | of meaning only with `contrib_form` = `mindest` |
| `contrib_extra_pp` | contract datum | number ≥ 0 | none: every row states its own value | The contribution beyond the subsidised one, a second pool (read today). | stands beside the single top-up of `topup_m` and `topup_amount` |
| `rider_prem_pp` | contract datum | number ≥ 0 | none: every row states its own value | The premium of a rider, carved out of the guarantee (read today). | says in euros what `di_waiver`, `di_rider_annuity` and `survivor_rider_annuity` are to state |
| `income_id` | key | text | none: every row states its own value | Selects the income path of the insured (read today). | a key of `income_schedule.csv`; starts from `income_init` |
| `income_init` | in-force value | number ≥ 0 | none: every row states its own value | The income of the year before the valuation date (read today). | read with `income_id` |
| `zulage_id` | key | text | none: every row states its own value | Selects the path of the allowances (read today). | a key of `zulage_schedule.csv`; starts from `zulage_init_pp` |
| `zulage_init_pp` | in-force value | number ≥ 0 | none: every row states its own value | The allowance of the year before the valuation date (read today). | read with `zulage_id` |
| `guar_pp_init` | in-force value | number ≥ 0 | none: every row states its own value | Opens the accumulated premium guarantee (read today). | stands against `guar_capital_pp`; whether the two mean the same is not examined<br>0 with `duration_m_init` = 0 |
| `teilkapital_share` | contract datum | number 0 to 1 | none: every row states its own value | The share of the capital taken at the start of the annuity (read today). | 1 − `annuitize_share` on the shipped points; the common column is not read<br>at most 0.30 by the statute; the check does not hold it |
| `scenario_id` | key | text | none: every row states its own value | Selects the surplus scenario of the run (read today). | a key of `surplus_scenario.csv`; a key of the run |
| `zulage_cum_pp_init` | in-force value | number ≥ 0 | `0.0` | The allowances credited to date, the amount a reclaim by the allowance office or a harmful use takes back (catalogue of the class, entries B2, R9 and V3). | 0 with `duration_m_init` = 0 |
| `pool_gefoerdert_pp_init` | in-force value | number ≥ 0 | `0.0` | The subsidised part of the capital, its returns included (catalogue of the class, entries B1 and V8). | with `pool_ungefoerdert_pp_init` it makes up `av_pp_init` |
| `pool_ungefoerdert_pp_init` | in-force value | number ≥ 0 | `0.0` | The unsubsidised part of the capital, its returns included (catalogue of the class, entries B1 and V8). | with `pool_gefoerdert_pp_init` it makes up `av_pp_init` |
| `guar_carve_out_cum_pp_init` | in-force value | number ≥ 0 | `0.0` | The parts of the contributions paid for riders and taken out of the premium guarantee to date (catalogue of the class, entries B5 and Z3). | reduces the guarantee `guar_pp_init`<br>fed by `rider_prem_pp`<br>at most a fifth of the contributions paid in all |
| `guar_reduction_pp_init` | in-force value | number ≥ 0 | `0.0` | The reduction of the premium guarantee by a withdrawal for the home or a pension split to date (catalogue of the class, entries B7, V16 and V18). | above 0 goes with `wd_cum_pp_init` above 0 and a `wd_kind` other than `none` |
| `wd_kind` | contract datum | list `wd_kind` of the class: `none`, `eigenheim`, `versorgungsausgleich` | `none` | Says for what capital is withdrawn: the home or a pension split (catalogue of the class, entries V16 and V18). | other than `none` gives `wd_m`, `wd_amount`, `wd_repay_m` and `wd_repay_amount` their meaning<br>`versorgungsausgleich` goes with `va_m` |
| `wd_repay_m` | agreed event | whole number ≥ 0 | `0` | The month in which capital withdrawn for the home is paid back into the contract, without a new subsidy (catalogue of the class, entry V17). | of meaning only with `wd_kind` = `eigenheim`<br>later than `wd_m`<br>above 0 goes with `wd_repay_amount` above 0 |
| `wd_repay_amount` | contract datum | number ≥ 0 | `0.0` | The amount paid back (catalogue of the class, entry V17). | of meaning only with `wd_repay_m` above 0<br>at most `wd_amount` plus what `wd_cum_pp_init` holds |
| `zulage_delay_extra_m` | contract datum | whole number 0 to 24 | `0` | A further delay with which the allowance arrives, beyond the year the model assumes; it can be applied for to the end of the second year after the contribution (catalogue of the class, entries V4 and B12). | — |
| `commute_defer` | contract datum | 0 or 1 | `0` | Moves the commutation of a small annuity to 1 January of the year after the start of the annuity, without interest (catalogue of the class, entry V14). | of meaning only where the annuity, with `other_annuity_pp` counted in, falls below the threshold of a small annuity |
| `successor_switch_m` | agreed event | whole number ≥ 0 | `0` | The month of the switch into the successor product of the Riester contract, a new kind of exit; what the new contract forms hold is not evidenced (catalogue of the class, entry V23). | in the past when at or below `duration_m_init`<br>a month of the calendar year 2027 or later, by `issue_year` and `issue_month` |

**RV** (`products/klassische_rentenversicherung/schema_columns.csv`: 9 columns, 6 carried before the build, 3 added)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `cost_group` | key | text | none: every row states its own value | Selects the cost set of the tariff (read today). | a key of `charge_table.csv`<br>carries what `tariff_generation`, `net_tariff`, `tariff_tier` and `sales_channel` are to select |
| `rf_scenario_id` | key | text | none: every row states its own value | Selects the scenario of the current annuity factor (read today). | a key of `rentenfaktor_table.csv`; a key of the run |
| `scenario_id` | key | text | none: every row states its own value | Selects the scenario of the declared rates (read today). | a key of `decl_rate_table.csv`; a key of the run |
| `db_incl_surplus` | contract datum | 0 or 1 | none: every row states its own value | Says whether the death benefit includes the surplus (read today). | 1 with `death_benefit_form` = `premium_refund` says what the value `premium_refund_plus_surplus` says |
| `kapitalwahl_rate` | contract datum | number 0 to 1 | none: every row states its own value | The assumed share of contracts that take the capital (read today). | 1 − `annuitize_share` on the shipped points; a behaviour assumption, where the common column is a choice of the contract |
| `alpha_amort_pp_init` | in-force value | number ≥ 0 | none: every row states its own value | The acquisition charge already amortised before the valuation date, the seed of the running total of the charges taken (read today). | the whole acquisition charge less what `acq_open_pp_init` is to state<br>0 with `duration_m_init` = 0 |
| `refund_base_pp_init` | in-force value | number ≥ 0 | `0.0` | The base of the premium refund where it is not the premiums paid: without the premiums of riders and the per-policy costs, and reduced by part payouts (catalogue of the class, entry B8). | 0 means `prem_cum_pp_init`<br>of meaning only with a `death_benefit_form` that refunds premiums<br>at most `prem_cum_pp_init`: it leaves out what `prem_rider_cum_pp_init` states and is reduced by what `wd_cum_pp_init` states |
| `av_spread_diff_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the difference between the account with the acquisition charge spread over five years, which is the floor of the surrender value, and the zillmerised account; the model opens it at zero today, so its in-force points lie five years or more after issue (catalogue of the class, entry B11). | above 0 only with `duration_m_init` below 60<br>read with `alpha_amort_pp_init` |
| `transition_annuity_m` | contract datum | whole number ≥ 0 | `0` | The number of months a transition annuity is paid to the survivors after the death of the insured life, a temporary annuity; the catalogue names the benefit and no rule for it (catalogue of the class, entry Z3). | stands beside `guarantee_period_m` and `annuity_death_form`<br>0 for none |

**FRV** (`products/fondsgebundene_rentenversicherung/schema_columns.csv`: 12 columns, 6 carried before the build, 6 added)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `prem_charged_inst_level_pp` | contract datum | number ≥ 0 | none: every row states its own value | The level premium of an instalment, as charged (read today). | an amount per instalment of `prem_freq`, where `prem_gross_level_pp` is an amount of a year<br>grows with `dyn_rate` |
| `db_pct` | contract datum | number ≥ 0 | none: every row states its own value | The death benefit as a multiple of the fund balance (read today). | of meaning only with `death_benefit_form` = `pct_account` |
| `cost_group` | key | text | none: every row states its own value | Selects the cost set of the tariff (read today). | a key of `charge_table.csv`<br>carries what `tariff_generation`, `net_tariff`, `tariff_tier` and `sales_channel` are to select |
| `scenario_id` | key | text | none: every row states its own value | Selects the fund scenario of the run (read today). | a key of `fund_scenario_table.csv`; a key of the run<br>`fund_id` is to select the fund |
| `rentenfaktor_id` | key | text | none: every row states its own value | Selects the table of annuity factors (read today). | a key of `rentenfaktor_table.csv`<br>stands where `rf_guar_pp` above 0 is to state the factor itself |
| `kapitalwahl` | contract datum | list `truth`: `True`, `False` | none: every row states its own value | Says whether the capital option is taken at the start of the annuity; a split of the report, both ways release the same fund balance (read today). | `True` goes with `annuitize_share` = 0 on the shipped points; the common column is not read |
| `fund_switches_used_init` | in-force value | whole number ≥ 0 | `0` | The free fund switches used in the running year, against the free number of the tariff, beyond which a switch costs a fee (catalogue of the class, entries B11 and K9). | counts the switches of the running year, `fund_switch_m` in the past among them |
| `guarantee_fee_ann` | contract datum | number ≥ 0 | `0.0` | The fee for the guarantee as a yearly rate of the account value, in a variable annuity or in a guarantee fund (catalogue of the class, entries T6 and K7). | goes with `tariff_id` = `variable_annuity` or `garantiefonds` |
| `annuity_phase_form` | contract datum | list `annuity_phase_form` of the class: `conventional`, `fund_linked` | `conventional` | Says whether the annuity phase is conventional or fund-linked; fund-linked, the annuity is set anew every year from the account and falls no lower than the guaranteed annuity (catalogue of the class, entries T13 and U8). | `fund_linked` goes with `annuity_death_form` = `fund_linked_db` as a possible form |
| `subsidy_pp_ann` | contract datum | number ≥ 0 | `0.0` | The allowance (*Zulage*) of a year paid into a contract of the Riester layer, a second premium stream (catalogue of the class, entry T9). | of meaning only with `layer` = `riester` |
| `index_choice` | contract datum | list `index_choice` of the class: `none`, `index`, `interest` | `none` | The yearly choice of the contract between index participation and secure interest (catalogue of the class, entry T7). | other than `none` only with `tariff_id` = `index`<br>`index` gives `index_cap` its meaning |
| `index_cap` | contract datum | number ≥ 0 | `0.0` | The cap of the index participation of an index year (catalogue of the class, entry T7). | of meaning only with `index_choice` = `index` |

**Index** (`products/indexpolice/schema_columns.csv`: 20 columns, 6 carried before the build, 14 added)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `payoff_form` | contract datum | list `payoff_form` of the class: `cap`, `quote` | none: every row states its own value | Selects the form of the index participation, cap or rate (read today). | selects which column of `index_param_table.csv` is read |
| `index_id` | key | text | none: every row states its own value | Selects the index, with its return path (read today). | a key of `index_return_table.csv` and `index_param_table.csv`<br>`index_id2` and `index_id_next` name further ones |
| `elect_id` | key | text | none: every row states its own value | Selects the path of the yearly elections between index and secure interest (read today). | a key of `election_table.csv`<br>`elect_w_init` states the election of the running year |
| `death_min_rate` | contract datum | number ≥ 0 | none: every row states its own value | The minimum death benefit as a share of the sum of premiums (read today). | of meaning with `death_benefit_form` = `account_min_share` |
| `ann_option` | contract datum | list `ann_option` of the class: `annuity`, `cash` | none: every row states its own value | Says whether the benefit is taken as an annuity or in cash (read today). | `annuity` goes with `annuitize_share` = 1, `cash` with 0, on the shipped points; the common column is not read |
| `surr_charge_on` | contract datum | 0 or 1 | none: every row states its own value | Switches the surrender charge (read today). | — |
| `index_month` | contract datum | whole number 1 to 12 | `1` | The month in which the index year begins where it does not run with the policy year; the neutral 1 stands for the policy year (catalogue of the class, entries A1 and B3). | 1 means: the index year runs with the policy year, as the model computes today<br>with `issue_month` it gives `index_m_elapsed_init` at new business |
| `index_m_elapsed_init` | in-force value | whole number 0 to 11 | `0` | The months of the running index year already elapsed (catalogue of the class, entries B3 and V14). | follows from `index_month`, `issue_month` and `duration_m_init` where the index year is regular |
| `index_ytd_return_init` | in-force value | number, any | `0.0` | The monthly index returns of the running index year so far, as one return (catalogue of the class, entry B6). | of meaning only with `index_m_elapsed_init` above 0 |
| `elect_w_init` | in-force value | number 0 to 1 | `1.0` | The share of the account in the index in the running index year; the last election holds on where none is declared (catalogue of the class, entries V1 and B4). | the state of the path `elect_id`<br>a multiple of `elect_step` where that is above 0 |
| `elect_step` | contract datum | list `elect_step` of the class: `0.0`, `0.25`, `1.0` | `0.0` | The steps in which the share between index and secure interest can be elected: 0 for any share, 0.25 for quarters, 1 for all or nothing (catalogue of the class, entry T5). | 0 means: any share<br>`elect_w_init` is a multiple of it where it is above 0 |
| `index_id2` | key | list `index_id` of the class: `zero_path`, `houseidx_vol5`, `eqidx_vol17`; or `-` for empty | `-` | A second index (catalogue of the class, entries T4 and B4). | not empty gives `index_share2` its meaning<br>other than `index_id` |
| `index_share2` | contract datum | number 0 to 1 | `0.0` | The share of the account in the index that follows the second index (catalogue of the class, entries T4 and B4). | of meaning only with `index_id2` not empty |
| `index_id_next` | key | list `index_id` of the class: `zero_path`, `houseidx_vol5`, `eqidx_vol17`; or `-` for empty | `-` | The index after an agreed switch (catalogue of the class, entry V2). | of meaning only with `index_switch_m` above 0<br>empty (`-`) for no switch |
| `index_switch_m` | agreed event | whole number ≥ 0 | `0` | The month of the switch of the index (catalogue of the class, entry V2). | of meaning only with `index_id_next` not empty<br>in the past when at or below `duration_m_init` |
| `fx_factor_on` | contract datum | 0 or 1 | `0` | Applies a currency factor to the yearly return of an index in a foreign currency (catalogue of the class, entry T4). | — |
| `guar_sv_table_id` | key | list `guar_sv_table_id` of the class: `none`, `tabelle_a`, `tabelle_b` | `none` | Selects a table of surrender values guaranteed year by year (catalogue of the class, entry T7). | other than `none` only with `tariff_id` = `index_garantiewerte` |
| `av_prem_ytd_pp_init` | in-force value | number ≥ 0 | `0.0` | The part of the premiums and top-ups that has flowed in since the last index date, which does not take part in the running index year and bears a monthly interest of its own (catalogue of the class, entries B5 and U6). | of meaning only with `index_m_elapsed_init` above 0<br>the catalogue keeps it apart from the account at the last index date; whether `av_pp_init` holds it is not said |
| `av_min_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the shadow account of the minimum surrender value, with the acquisition charge spread over five years, where it is not derived (catalogue of the class, entry B7). | 0 means: derived<br>differs from `av_pp_init` only with `duration_m_init` below 60 |
| `sockel_cum_pp_init` | in-force value | number ≥ 0 | `0.0` | The sum, with interest, of the base amounts (*Sockelbeträge*) of the participation in the valuation reserves credited to date; at the end of the accumulation the entitlement is compared with it and only the excess is credited (catalogue of the class, entries B8 and U9). | the sum to date, with interest, of what `sockel_pp_init` states for a year<br>set against what `bwr_key_init` allots |

**Sofort** (`products/sofortrente/schema_columns.csv`: 7 columns, 0 carried before the build, 7 added)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `refund_pct` | contract datum | number 0 to 1 | `1.0` | The share of the single premium refunded on death, less the guaranteed annuities paid (catalogue of the class, entry T3). | of meaning only with `annuity_death_form` = `partial` |
| `surrender_in_deferral` | contract datum | 0 or 1 | `0` | Allows a surrender in the deferment period (catalogue of the class, entry R2). | of meaning only with `deferment_period_m` above 0 |
| `annuity_start_offset_m` | contract datum | whole number ≥ 0 | `0` | The months between the start of the insurance and the start of the annuity beyond the deferment years; the model lets both fall together today (catalogue of the class, entries B10 and A2). | adds to `deferment_period_m`, which the model counts in whole years |
| `commute_guar_share` | contract datum | number 0 to 1 | `0.0` | The share of the guaranteed annuities that is called as capital in life, in the month `wd_m`; the annuity is lower from then on (catalogue of the class, entry V2). | of meaning only with `guarantee_period_m` above 0<br>above 0 goes with `wd_m` above 0<br>`no_realisation` = 1 bars it |
| `no_realisation` | contract datum | 0 or 1 | `0` | Marks an agreed exclusion of realisation (*Verwertungsausschluss*, the protection from seizure), which bars the call of capital and the commutation (catalogue of the class, entry R6). | 1 excludes `commute_guar_share` above 0 and a call of capital by `wd_m` |
| `care_uplift_pct` | contract datum | number ≥ 0 | `0.0` | The uplift of the annuity while the insured needs long-term care; the catalogue names the option and no rule for it (catalogue of the class, entry Z3). | says as a share what `care_rider_annuity` is to state in euros |
| `foreign_payee` | contract datum | 0 or 1 | `0` | Marks an annuity paid to a country outside the European Economic Area, at the risk and cost of the payee (catalogue of the class, entry K12). | — |

**RLV** (`products/risikolebensversicherung/schema_columns.csv`: 20 columns, 2 carried before the build, 18 added)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `nvg_schedule_id` | key | text | none: every row states its own value | Selects the schedule of guaranteed insurability increases (read today). | a key of `nvg_schedule.csv`; `keine` for none<br>carries what `nv_m`, `nv_sum` and `nv_end_age` are to state |
| `issue_date` | contract datum | text | none: every row states its own value | The date of issue (read today, with `issue_year` held to it by a test). | says what `issue_year` and `issue_month` say |
| `sum_current_init` | in-force value | number ≥ 0 | `0.0` | The sum insured at the valuation date where it is not derived (catalogue of the class, entry B1). | 0 means: from `sum_assured` and `benefit_schedule_id` at `duration_m_init` |
| `loan_rate_agreed` | contract datum | number ≥ 0 | `0.0` | The interest rate of the loan a falling sum follows (catalogue of the class, entries T3 and B12). | of meaning only with a `benefit_schedule_id` that follows a loan, or `tariff_id` = `risiko_tilgungsplan`, `restschuld` |
| `loan_repay_rate` | contract datum | number ≥ 0 | `0.0` | The repayment rate of that loan (catalogue of the class, entries T3 and B12). | of meaning only with `loan_rate_agreed` above 0 |
| `repay_free_m` | contract datum | whole number 0 to 60 | `0` | The months without repayment at the start of the loan (catalogue of the class, entries T3 and B12). | of meaning only with `loan_rate_agreed` above 0 |
| `schedule_change_m` | agreed event | whole number ≥ 0 | `0` | The month of an agreed change of the repayment plan the sum follows: its interest, its repayment rate or its time without repayment (catalogue of the class, entry V9). | of meaning only with a sum that follows a repayment plan: `loan_rate_agreed` above 0<br>in the past when at or below `duration_m_init` |
| `smoker_next` | contract datum | list `smoker`: `-`, `N`, `R`, `N10`, `NN`; or `-` for empty | `-` | The smoker status after an agreed change (catalogue of the class, entries K10 and B10). | of meaning only with `smoker_change_m` above 0<br>empty (`-`) for no change; in this column `-` is the empty value, not the value `-` of the list |
| `smoker_change_m` | agreed event | whole number ≥ 0 | `0` | The month of the change of the smoker status (catalogue of the class, entries K10 and B10). | of meaning only with `smoker_next` not empty |
| `occupation_next` | key | list `occupation_class`: `standard`, `BG1`, `BG2`, `BG3`, `BG4`, `BG5`; or `-` for empty | `-` | The occupation class after a change of occupation, which is reviewed in the insured's favour only (catalogue of the class, entry T11). | takes over from `change_m`; no month of its own<br>empty (`-`) for no change |
| `convert_m` | agreed event | whole number ≥ 0 | `0` | The month of the exchange into a capital-forming insurance without a health check, an exit without benefit that is no lapse (catalogue of the class, entry V6). | at most `policy_term_m` |
| `suicide_clock_start_m` | agreed event | whole number ≥ 0 | `0` | The month from which the waiting period for suicide counts anew (catalogue of the class, entries R9 and A6). | 0 means the start of the contract<br>above 0 after a reinstatement (`reinstate_m`), for the part put in force again<br>stands beside `contract_date_offset_m`: the periods count from the conclusion of the contract |
| `adv_benefit_count_init` | in-force value | whole number ≥ 0 | `0` | The immediate and partial benefits already drawn, by number, against the highest number the terms allow (catalogue of the class, entries Z2 to Z4 and B11). | above 0 goes with `adv_benefit_paid_init` above 0 |
| `adv_benefit_paid_init` | in-force value | number ≥ 0 | `0.0` | The immediate and partial benefits already drawn, by amount, which is set against the sum on death where the terms say so (catalogue of the class, entries Z2 to Z4 and B11). | at most `sum_assured` |
| `terminal_adv` | contract datum | 0 or 1 | `0` | Advances the whole sum on a terminal illness; the contract ends with it (catalogue of the class, entry Z1). | — |
| `temp_uplift_share` | contract datum | number 0 to 1 | `0.0` | A temporary uplift of the sum without a premium after an event such as a birth, a purchase of a home or a marriage (catalogue of the class, entry Z6). | a share of `sum_assured`<br>above 0 goes with `temp_uplift_m_left` above 0 |
| `temp_uplift_m_left` | in-force value | whole number ≥ 0 | `0` | The rest of the temporary uplift (catalogue of the class, entry Z6). | of meaning only with `temp_uplift_share` above 0 |
| `care_bonus_share` | contract datum | number 0 to 1 | `0.0` | A one-off payment on long-term care, an advance on the death benefit where death follows within the period of the terms (catalogue of the class, entry Z4). | a share of `sum_assured`<br>once paid it counts in `adv_benefit_count_init` and `adv_benefit_paid_init` |
| `survivor_option` | contract datum | 0 or 1 | `0` | Gives the surviving life of a joint contract a follow-up insurance without a health check, at the tariff valid then (catalogue of the class, entry V11). | of meaning only with `lives` = 2 |
| `mort_table_id` | key | list `mort_table_id` of the class: `tafel_a`, `tafel_b`; or `-` for empty | `-` | Selects a mortality table other than that of the generation (catalogue of the class, entries G2 and G4). | empty (`-`) means: the table of `tariff_generation`<br>the model takes its tables from the table factory by parameter today |

**BU** (`products/berufsunfaehigkeit/schema_columns.csv`: 34 columns, 7 carried before the build, 27 added)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `bu_rente_mth` | contract datum | number ≥ 0 | none: every row states its own value | The insured annuity, in euros a month (read today). | a monthly amount, where annuities of common columns are amounts of a year |
| `benefit_end_age` | contract datum | whole number ≥ 0 | none: every row states its own value | The age to which the benefit is paid (read today). | read with `cover_end_age`; either may be the lower |
| `premium_form` | contract datum | list `premium_form` of the class: `level`, `dynamik` | none: every row states its own value | Tells a level premium from an indexed one (read today). | `level` sets the effective `dyn_rate` to 0; `dynamik` reads it |
| `beitragsverrechnung` | contract datum | number ≥ 0 | none: every row states its own value | The premium payable as a share of the gross premium, after the surplus is set against it (read today). | 1 less the share of the surplus set against the premium<br>goes with `surplus_use` = `beitragsverrechnung`<br>at most 1 by its meaning; the check does not hold it |
| `au_klausel` | contract datum | list `truth`: `True`, `False` | none: every row states its own value | Insures a benefit on incapacity for work (read today). | `True` gives `au_uplift`, `au_m_max` and `au_m_used_init` their meaning |
| `au_uplift` | contract datum | number ≥ 0 | none: every row states its own value | The factor on the incidence for that benefit (read today). | of meaning only with `au_klausel` = `True` |
| `wiedereingliederung_m` | contract datum | whole number ≥ 0 | none: every row states its own value | The number of monthly annuities paid as reintegration aid (read today). | a number of instalments of `bu_rente_mth` |
| `benefit_form` | contract datum | list `benefit_form` of the class: `annuity`, `waiver_only`, `lump_sum`, `annuity_plus_lump` | `annuity` | The form of the benefit: annuity, waiver alone, lump sum or both; with a lump sum alone the contract ends with the benefit (catalogue of the class, entries T2 and T13). | `waiver_only` goes with `host_policy_id` not empty and `host_prem_waived_pp` above 0<br>`lump_sum` leaves `bu_rente_mth` without meaning |
| `host_prem_waived_pp` | contract datum | number ≥ 0 | `0.0` | The premium of the host contract that is waived in a claim (catalogue of the class, entry T2). | of meaning only with `host_policy_id` not empty |
| `disability_degree_init` | in-force value | number 0 to 100 | `0.0` | The degree of disability of a claim in payment (catalogue of the class, entries T3 and B11). | of meaning only with a `claim_status` in claim<br>read against the scale of `benefit_scale_id` |
| `benefit_term_max_m` | contract datum | whole number ≥ 0 | `0` | The longest time a benefit is paid (catalogue of the class, entry T11). | 0 means: to `benefit_end_age` |
| `cover_end_month` | contract datum | whole number 0 to 12 | `0` | The calendar month in which the cover ends (catalogue of the class, entry A2). | refines `cover_end_age`<br>0 means the policy anniversary |
| `benefit_end_month` | contract datum | whole number 0 to 12 | `0` | The calendar month in which the benefit ends (catalogue of the class, entry A2). | refines `benefit_end_age`<br>0 means the policy anniversary |
| `abstract_referral` | contract datum | 0 or 1 | `0` | Marks an old tariff that allows referral to another occupation in the abstract, a factor on incidence and reactivation (catalogue of the class, entries T18 and G8). | — |
| `concrete_referral_waiver` | contract datum | 0 or 1 | `0` | Waives the concrete referral, which lowers the ends of a claim other than by death (catalogue of the class, entry Z8). | — |
| `prognosis_m` | contract datum | list `prognosis_m` of the class: `0`, `6`, `36` | `6` | The prognosis period of the definition of disability by generation of the terms: lasting, three years or six months (catalogue of the class, entry G8). | 0 means: a lasting disability |
| `occ_scheme_id` | key | list `occ_scheme_id` of the class: `bg3`, `bg4`, `bg5`, `bg12`, `scoring` | `bg5` | Selects the scheme the occupation classes belong to (catalogue of the class, entry G9). | gives `occupation_class` its range of keys |
| `occ_code_raw` | contract datum | text; or `-` for empty | `-` | The occupation as recorded, from which a class can be derived anew (catalogue of the class, entry B13). | empty (`-`) for none<br>`occupation_class` is its class within `occ_scheme_id` |
| `occ_recheck_m` | agreed event | whole number ≥ 0 | `0` | The month of a review of the occupation class (catalogue of the class, entry V11). | of meaning only with `job_change_option` = 1 |
| `trigger_set_id` | key | list `trigger_set_id` of the class: `standard`, `ausloeser_a`, `ausloeser_b` | `standard` | Selects the list of further benefit triggers: a ban on working under the law on infections, reduced earning capacity, part time, long-term care, unfitness for service (catalogue of the class, entries T6, Z4 and Z5). | — |
| `care_benefit_scale_id` | key | list `care_benefit_scale_id` of the class: `none`, `pflege_a`, `pflege_b` | `none` | Selects the scale of the share of the annuity per care level where long-term care triggers the benefit (catalogue of the class, entry Z4). | other than `none` gives a share of `bu_rente_mth` per care level<br>stands beside `care_rider_annuity`, the annuity of a rider in euros |
| `au_m_max` | contract datum | list `au_m_max` of the class: `0`, `24`, `36` | `0` | The longest payment on incapacity for work per contract (catalogue of the class, entry Z2). | above 0 only with `au_klausel` = `True` |
| `au_m_used_init` | in-force value | whole number 0 to 36 | `0` | The months of that payment already used (catalogue of the class, entries Z2 and B9). | at most `au_m_max` |
| `ci_benefit_m` | contract datum | whole number 0 to 18 | `0` | The number of monthly annuities paid on a critical illness, a temporary annuity on a simplified proof (catalogue of the class, entry Z3). | a number of instalments of `bu_rente_mth` |
| `benefit_index_type` | contract datum | list `benefit_index_type` of the class: `fixed`, `index` | `fixed` | Says whether the annuity in payment rises by a fixed rate or with an index (catalogue of the class, entry Z1). | `fixed` reads `annuity_esc_rate` |
| `rating_inc_factor` | contract datum | number ≥ 1 | `1.0` | The medical loading of a substandard risk as a factor on the incidence (catalogue of the class, entry K8). | stands beside `rating_factor`, which the model reads as the factor on the premium today |
| `job_change_option` | contract datum | 0 or 1 | `0` | Lets the occupation class be reviewed on a change of occupation (catalogue of the class, entry V11). | 1 gives `occ_recheck_m` its meaning |
| `extension_option` | contract datum | 0 or 1 | `0` | Lets the cover be extended (catalogue of the class, entry V4). | 1 gives `extend_term_m` its meaning |
| `claim_ack_m_left` | in-force value | whole number ≥ 0 | `0` | The rest of a limited acknowledgement (catalogue of the class, entries V7 and B5). | above 0 goes with `claim_status` = `claim_limited` |
| `runoff_m_init` | in-force value | whole number 0 to 3 | `0` | The months of the payment after the end of a claim already paid (catalogue of the class, entry B4). | above 0 goes with `claim_status` = `runoff` |
| `recovery_m_init` | in-force value | whole number ≥ 0 | `0` | The time since a reactivation, by which an earlier claim counts on a relapse: the waiting time served, the aid paid (catalogue of the class, entries V9 and B14). | of meaning only with `claims_count_init` above 0 and `claim_status` = `none` |
| `assist_count_init` | in-force value | whole number ≥ 0 | `0` | The aids already paid (reintegration, reorganisation, rehabilitation), by number, against the highest number of the terms (catalogue of the class, entries V8, Z6 and B9). | above 0 goes with `assist_paid_pp_init` above 0 |
| `assist_paid_pp_init` | in-force value | number ≥ 0 | `0.0` | The aids already paid, by amount, against the highest amount of the terms (catalogue of the class, entries V8, Z6 and B9). | of meaning only with `assist_count_init` above 0 |
| `claim_cause` | in-force value | list `claim_cause` of the class: `unknown`, `psyche`, `bewegungsapparat`, `krebs`, `herz_kreislauf`, `unfall`, `sonstige` | `unknown` | The cause of the claim, by which recovery and death of the claim differ (catalogue of the class, entry B11). | other than `unknown` only with a `claim_status` in claim |

**Pflege** (`products/pflegerentenversicherung/schema_columns.csv`: 29 columns, 5 carried before the build, 24 added)

| Column | Kind | Type and range | Neutral value | Reason | Conditions to other columns |
|---|---|---|---|---|---|
| `rente_mth` | contract datum | number ≥ 0 | none: every row states its own value | The insured annuity at the top grade, in euros a month (read today). | a monthly amount, where annuities of common columns are amounts of a year<br>the share of a grade comes from `benefit_scale_id` |
| `premium_mth` | contract datum | number ≥ 0 | none: every row states its own value | The stated premium, in euros a month (read today). | 0 means: from the equivalence<br>says in euros a month what `prem_current_pp` says in euros a year; it stayed in its unit because the conversion does not return bit for bit |
| `wartezeit_m` | contract datum | whole number ≥ 0 | none: every row states its own value | The waiting period from inception within which no benefit is due (read today). | in the past when at or below `duration_m_init` |
| `beitragsrueckgewaehr` | contract datum | list `truth`: `True`, `False` | none: every row states its own value | Insures a refund of premiums on death (read today). | `True` says what `death_benefit_form` = `premium_refund` says; the common column is not read |
| `stornoabzug_rate` | contract datum | number ≥ 0 | none: every row states its own value | The rate of the surrender charge (read today). | — |
| `trigger_def` | contract datum | list `trigger_def` of the class: `sgb_pg`, `sgb_ps`, `adl`, `adl_or_sgb` | `sgb_pg` | The definition of the care case (catalogue of the class, entries T4, T5 and G4). | `sgb_pg` goes with `claim_status` `pg1` to `pg5`, `sgb_ps` with `ps1` to `ps3`<br>`sgb_pg` and `sgb_ps` read `trigger_law_version` |
| `trigger_law_version` | contract datum | text | `2017-01-01` | The version of the law the definition is fixed to by the contract (catalogue of the class, entry G4). | of meaning only with a `trigger_def` that names the social code |
| `dementia_trigger` | contract datum | 0 or 1 | `0` | Lets dementia trigger the benefit by itself: the number of criteria met leads into a care grade (catalogue of the class, entry T6). | — |
| `dementia_rider_annuity` | contract datum | number ≥ 0 | `0.0` | The annuity of a dementia rider, which ends when the care annuity begins and during which the premiums go on (catalogue of the class, entry T6). | stands beside `dementia_trigger`: the catalogue names the trigger and the rider as two forms |
| `benefit_pct_pg1` | contract datum | number −1 to 1 | `-1.0` | The share of the annuity paid in care grade 1 (catalogue of the class, entry T3). | −1 means: the share of `benefit_scale_id`<br>a share of `rente_mth` |
| `benefit_pct_pg2` | contract datum | number −1 to 1 | `-1.0` | The share of the annuity paid in care grade 2 (catalogue of the class, entry T3). | −1 means: the share of `benefit_scale_id`<br>at least `benefit_pct_pg1` where both are stated |
| `benefit_pct_pg3` | contract datum | number −1 to 1 | `-1.0` | The share of the annuity paid in care grade 3 (catalogue of the class, entry T3). | −1 means: the share of `benefit_scale_id`<br>at least `benefit_pct_pg2` where both are stated |
| `benefit_pct_pg4` | contract datum | number −1 to 1 | `-1.0` | The share of the annuity paid in care grade 4 (catalogue of the class, entry T3). | −1 means: the share of `benefit_scale_id`<br>at least `benefit_pct_pg3` where both are stated |
| `benefit_pct_pg5` | contract datum | number −1 to 1 | `-1.0` | The share of the annuity paid in care grade 5 (catalogue of the class, entry T3). | −1 means: the share of `benefit_scale_id`<br>at least `benefit_pct_pg4` where both are stated |
| `waiver_from_grade` | contract datum | whole number 0 to 5 | `0` | The care grade from which the premium is waived (catalogue of the class, entry V4). | 0 means: the first grade with a share above 0 in `benefit_scale_id` or `benefit_pct_pg1` to `benefit_pct_pg5` |
| `home_care_pct` | contract datum | number 0 to 1 | `1.0` | The share of the annuity paid for care at home in an old tariff that pays the whole annuity only for care in a home (catalogue of the class, entry T13). | a share of the grade's annuity<br>below 1 goes with `tariff_id` = `pflegeort_alt` |
| `single_premium` | contract datum | number ≥ 0 | `0.0` | The single premium at the start of a contract that pays one beside a regular premium (catalogue of the class, entry T8). | above 0 goes with `prem_form` = `single` or `combined`<br>stands beside `prem_gross_level_pp` |
| `lump_sum_m` | contract datum | whole number 0 to 12 | `0` | The one-off benefit on the first care case, as a number of monthly annuities, paid once per contract (catalogue of the class, entry V7). | a number of instalments of `rente_mth` |
| `lump_sum_paid_init` | in-force value | 0 or 1 | `0` | Marks the lump sum as paid (catalogue of the class, entries V7 and B5). | 1 only with `lump_sum_m` above 0 and an earlier or a running care case: `claims_count_init` above 0 or a `claim_status` in claim |
| `death_benefit_pct` | contract datum | number 0 to 1 | `0.0` | The share of the premiums paid that is refunded on death, in place of the switch; after the care case began, less the annuities and the lump sum paid (catalogue of the class, entry Z1). | of meaning only with `death_benefit_form` = `premium_refund` or `premium_refund_net`, or `beitragsrueckgewaehr` = `True`<br>a share of `prem_cum_pp_init` |
| `annuity_guarantee_m` | contract datum | whole number ≥ 0 | `0` | The guaranteed number of monthly care annuities; on a death before they are paid the rest is paid at once (catalogue of the class, entry Z2). | goes with `death_benefit_form` = `guarantee_months`<br>stands beside `guarantee_period_m` |
| `grade_duration_m_init` | in-force value | whole number ≥ 0 | `0` | The time in the present care grade (catalogue of the class, entry B1). | of meaning only with a `claim_status` in claim<br>at most `claim_duration_m_init` |
| `annuity_esc_factor_init` | in-force value | number ≥ 1 | `1.0` | The rise of the annuity to date (catalogue of the class, entry B3). | 1 with `annuity_esc_rate` = 0 or `duration_m_init` = 0 |
| `esc_max_m` | contract datum | whole number ≥ 0 | `0` | The longest time of benefit over which the annuity rises (catalogue of the class, entry V8). | of meaning only with `annuity_esc_rate` above 0<br>0 means: no limit |
| `waiver_permanent_init` | in-force value | 0 or 1 | `0` | Marks the waiver of the premium as final, reached after a time of annuity in the high grades (catalogue of the class, entries V5 and B12). | 1 only with `prem_status` = `waiver` |
| `annuity_locked_init` | in-force value | 0 or 1 | `0` | Marks the annuity as fixed for life, reached after a time in the high grades; it then holds also after a downgrade or the end of the care need (catalogue of the class, entries V5 and B12). | 1 follows a time in a high grade, which `grade_duration_m_init` counts<br>1 holds whatever `claim_status` says later |
| `sv_at_paid_up_init` | in-force value | number ≥ 0 | `0.0` | The surrender value at the time the contract became paid-up, which takes the place of the premiums paid as the base of the death benefit (catalogue of the class, entry R10). | of meaning only with `prem_status` = `paid_up`<br>takes over from `prem_cum_pp_init` as the base of the premium refund |
| `res_death_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the reserve of the death benefit in the account tariff against a single premium, which keeps one reserve for the care annuity and one for the death benefit (catalogue of the class, entries T7 and B8). | of meaning only with `tariff_id` = `konto_einmalbeitrag` |
| `death_topup_pp_init` | in-force value | number ≥ 0 | `0.0` | Opens the additional amount of the death benefit in the account tariff, which melts down evenly to a high age and can fall away for lack of surplus (catalogue of the class, entries T7 and B8). | of meaning only with `tariff_id` = `konto_einmalbeitrag` |

### The value lists of a class

The lists the schema gives per class for a common column, from each product's `schema_values.csv`, the neutral value of the class first. The lists of a class's own columns stand in the rows above.

| List | Columns | KLV | Basis | Riester | RV | FRV | Index | Sofort | RLV | BU | Pflege |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `tariff_id` | `tariff_id` | `gemischt`, `termfix`, `teilauszahlung`, `verbunden`, `sterbegeld`, `erleben_brg`, `vl`, `kapitalisierung` | `basis_klassisch`, `basis_hinterbliebene`, `basis_sofort`, `basis_fonds`, `basis_hybrid`, `basis_fonds_mindestrente`, `basis_index`, `basis_em`, `basis_ohne_rf` | `konto_rentenfaktor`, `garantierente`, `garantierente_rentenfaktor`, `klassik_fonds`, `hybrid_statisch`, `hybrid_dynamisch`, `sofortrente`, `auszahlungsplan` | `rente_aufgeschoben`, `rente_einmalbeitrag`, `rente_hinterbliebene`, `rente_ohne_kapitalwahl`, `rente_beziffert`, `rente_beitragsgarantie`, `rueckdeckung` | `fonds_rein`, `hybrid_statisch`, `hybrid_dynamisch`, `hybrid_2topf`, `garantiefonds`, `variable_annuity`, `index`, `tranche`, `fonds_kapital` | `index_select`, `index_tranche`, `index_turbo`, `index_garantiewerte` | `sofort`, `aufgeschoben_eb`, `abgekuerzt`, `zeitrente`, `verbunden`, `vorzugsrente`, `rueckdeckung`, `verrentung` | `risiko_konstant`, `risiko_linear`, `risiko_tilgungsplan`, `risiko_jaehrlich`, `risiko_brg`, `restschuld` | `sbu`, `buz_rente`, `buz_beitragsbefreiung`, `staffel`, `eu`, `grundfaehigkeit`, `du`, `starter`, `risikobeitrag`, `schueler`, `kapital`, `einmalbeitrag` | `staffel`, `schwelle`, `adl`, `adl_oder_sgb`, `pflegestufen_alt`, `pflegeort_alt`, `konto_einmalbeitrag`, `zusatz` |
| `death_benefit_form` | `death_benefit_form` | `sum`, `premium_refund` | `none`, `reserve_annuitized`, `premium_refund_annuitized`, `capital_annuitized` | `account`, `none`, `premium_refund` | `none`, `premium_refund`, `premium_refund_plus_surplus`, `reserve`, `max` | `sum`, `premium_refund`, `account`, `pct_account`, `min_invest`, `survivor_rank` | `account_min_share`, `none`, `premium_refund`, `account_min_premiums` | `none` | `sum`, `premium_refund` | `none` | `none`, `sum`, `premium_refund`, `premium_refund_net`, `reserve`, `guarantee_months` |
| `surplus_use` | `surplus_use`, `surplus_use_next` | `ansammlung`, `bonus`, `beitragsverrechnung`, `bar`, `todesfallbonus`, `dauerabkuerzung`, `fonds`, `erlebensbonus` | `ansammlung`, `bonusrente`, `fonds` | `ansammlung`, `fonds` | `ansammlung`, `bonusrente`, `beitragsverrechnung`, `bar`, `fonds`, `erlebensbonus` | `fonds`, `beitragsverrechnung`, `kostenminderung`, `schlussueberschuss` | `index_wahl` | `none` | `beitragsverrechnung`, `none`, `todesfallbonus`, `bonus`, `ansammlung` | `beitragsverrechnung`, `bonusrente`, `ansammlung`, `fonds`, `schlussueberschuss`, `bar` | `none`, `bonusrente`, `risikobonus`, `beitragsverrechnung`, `ansammlung`, `konto` |
| `surplus_use_payout` | `surplus_use_payout` | `none` | `teildynamisch`, `volldynamisch`, `konstant`, `fallend` | `none`, `bonusrente`, `rentenzuwachs`, `konstant`, `bar` | `konstant`, `teildynamisch`, `volldynamisch`, `fallend`, `zusatzdynamik` | `none`, `rentenzuwachs`, `bonusrente`, `bonusrente_steigend` | `volldynamisch`, `teildynamisch`, `konstant`, `bonusrente`, `bar` | `none`, `konstant`, `teildynamisch`, `volldynamisch`, `fallend`, `gewinnrente_dynamik`, `rentenerhoehung`, `bar` | `none` | `none`, `bonusrente`, `ansammlung`, `bar` | `none` |
| `prem_status` | `prem_status` | `paying`, `complete`, `paid_up`, `deferred`, `paused`, `arrears`, `waiver` | `paying`, `complete`, `paid_up`, `deferred`, `paused`, `arrears`, `waiver` | `paying`, `complete`, `paid_up`, `arrears`, `waiver`, `deferred`, `paused` | `paying`, `complete`, `paid_up`, `deferred`, `paused`, `arrears`, `waiver` | `paying`, `complete`, `paid_up`, `deferred`, `paused`, `arrears`, `waiver` | `paying`, `complete`, `paid_up`, `deferred`, `paused`, `arrears`, `waiver` | `complete`, `paying` | `paying`, `complete`, `paid_up`, `deferred`, `paused`, `arrears`, `waiver` | `paying`, `complete`, `paid_up`, `deferred`, `paused`, `arrears`, `waiver`, `dormant` | `paying`, `complete`, `paid_up`, `deferred`, `paused`, `arrears`, `waiver`, `dormant` |
| `claim_status` | `claim_status` | `none`, `call_phase` | `none`, `call_phase`, `annuity`, `guarantee_runoff`, `survivor_annuity`, `di_claim` | `none`, `call_phase`, `annuity`, `guarantee_runoff` | `none`, `call_phase`, `extension_phase`, `annuity`, `guarantee_runoff`, `survivor_annuity` | `none`, `call_phase`, `glide`, `annuity` | `none`, `call_phase`, `annuity` | `annuity`, `none`, `guarantee_runoff`, `survivor_annuity`, `payout_suspended` | `none` | `none`, `claim`, `claim_pending`, `claim_limited`, `runoff`, `au_claim` | `none`, `pg1`, `pg2`, `pg3`, `pg4`, `pg5`, `ps1`, `ps2`, `ps3`, `claim_pending` |

## The result columns

One row per column of `result_cf()`, per product in the order of the frame: the columns a frame had before the build and, behind them, the columns stage A4 added. The written file `result_cf.csv` has `point_id` and `t` in front. The ten frames had 112 columns and have 209; with `point_id` and `t` the ten files had 132 columns and have 229, as the schema counts them: 97 new columns, 18 names several classes carry and 31 of one class. `tests/test_vorbau_report.py` holds the rows below to the header of the file each product writes.

A column a rule of phase B adds to a frame stands behind the columns of stage A4 with the stand "added in phase B" and the commit that added it; it is computed, and the report gives its quantity, its sign and no value (KLV: three columns, so its frame has 17 columns and its written file 19).

A new column is **zero in every month of every point**: its cell returns `0.0`, reads nothing and is read by nothing (section A4). The quantity named for it is what the column is to hold once a formula computes it; neither its sign nor its timing is set. For a new column of one class the schema gives the name alone; the quantity was the build's reading of the name and was held against the catalogue of the class on 2026-11-25 ("What stays open", "The review against the catalogues"). A column a frame had before the build keeps its name, its place and its cell, also where the schema has another common name for the quantity.

**KLV** (9 columns before the build, 5 added, 3 added in phase B, 17 now; with `point_id` and `t` the written file has 19)

| Column | Stand | The quantity |
|---|---|---|
| `pols_if` | before the build | The policies in force at the start of month t |
| `premiums` | before the build | The premiums collected in month t |
| `claims_death` | before the build | The death benefits of month t |
| `claims_maturity` | before the build | The maturity benefits of month t |
| `claims_lapse` | before the build | The surrender values paid in month t |
| `expenses` | before the build | The expenses of month t |
| `commissions` | before the build | The commissions of month t |
| `net_cf` | before the build | The net cash flow of month t, income positive |
| `liability_cf` | before the build | The same stream outgo positive, −`net_cf` |
| `res_tariff` | new, zero; a cell of the core | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | new, zero; a cell of the core | The *Zinszusatzreserve* at month t |
| `claims_partial` | new, zero; a cell of the core | The partial payouts of month t (*Teilauszahlung*, withdrawal, call of capital) |
| `claims_rider` | new, zero; a cell of the core | The benefits of the riders (*Zusatzbausteine*) in month t |
| `loan_cf` | new, zero; a cell of the core | The cash flow of the policy loan (*Policendarlehen*) in month t |
| `fees_cf` | added in phase B (`8d10cd0`); a cell of the product | The fees of the agreed events (*Stundung*, *Zuzahlung*, change of the *Zahlweise*) collected in month t, income positive, an income column of `net_cf` |
| `reins_recovery` | added in phase B (`c7830b9`); a cell of the product | The reinsurer's payment on the death claims of month t, the ceded part of the guaranteed death sum above the retention, income positive, an income column of `net_cf` |
| `reins_prem` | added in phase B (`c7830b9`); a cell of the product | The reinsurance premium of month t, the loaded risk premium of the ceded sum, outgo positive, an outgo column of `net_cf` |

**Basis** (10 columns before the build, 8 added, 18 now; with `point_id` and `t` the written file has 20)

| Column | Stand | The quantity |
|---|---|---|
| `pols_if` | before the build | The policies in force at the start of month t |
| `pols_paying` | before the build | The premium-paying part of `pols_if` |
| `premiums` | before the build | The regular premiums and the recurring top-ups collected in month t |
| `claims_death` | before the build | The death benefits of month t |
| `claims_annuity` | before the build | The annuity instalments of month t |
| `claims_survivor` | before the build | The payments continued in the guarantee period after a death (the schema is to give the column another meaning, see the departures) |
| `expenses` | before the build | The expenses of month t |
| `commissions` | before the build | The commissions of month t |
| `net_cf` | before the build | The net cash flow of month t, income positive |
| `liability_cf` | before the build | The same stream outgo positive, −`net_cf` |
| `res_tariff` | new, zero; a cell of the core | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | new, zero; a cell of the core | The *Zinszusatzreserve* at month t |
| `claims_rider` | new, zero; a cell of the core | The benefits of the riders (*Zusatzbausteine*) in month t |
| `claims_commutation` | new, zero; a cell of the core | The commutations (*Abfindung*) of month t, of a small annuity or after a death |
| `transfer_in` | new, zero; a cell of the core | The capital received in month t from another provider (*Anbieterwechsel*) or by a *Versorgungsausgleich* |
| `transfer_out` | new, zero; a cell of the core | The capital paid out in month t by a transfer to another provider or by a *Versorgungsausgleich* |
| `fees_event` | new, zero; a cell of the core | The fees charged per event in month t |
| `premiums_topup` | new, zero; a cell of the product | The *Zuzahlungen* collected in month t, apart from the *laufende Beiträge* |

**Riester** (14 columns before the build, 11 added, 25 now; with `point_id` and `t` the written file has 27)

| Column | Stand | The quantity |
|---|---|---|
| `pols_if` | before the build | The policies in force at the start of month t |
| `pols_annuity_pay` | before the build | The policies an annuity instalment is paid on in month t |
| `premiums` | before the build | The premiums collected in month t |
| `zulagen` | before the build | The allowances received in month t |
| `claims_death` | before the build | The death benefits of month t |
| `claims_lapse` | before the build | The surrender values paid in month t |
| `claims_transfer` | before the build | The capital paid out in month t on a change of provider; the schema's common name is `transfer_out` |
| `claims_lumpsum` | before the build | The part of the capital taken at the start of the annuity |
| `claims_commutation` | before the build | The commutations of month t; a claim kind of the product, not the core's cell of the name |
| `claims_annuity` | before the build | The annuity instalments of month t; a claim kind of the product, not the core's cell of the name |
| `expenses` | before the build | The expenses of month t |
| `commissions` | before the build | The commissions of month t |
| `net_cf` | before the build | The net cash flow of month t, income positive |
| `liability_cf` | before the build | The same stream outgo positive, −`net_cf` |
| `res_tariff` | new, zero; a cell of the core | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | new, zero; a cell of the core | The *Zinszusatzreserve* at month t |
| `claims_partial` | new, zero; a cell of the core | The partial payouts of month t (*Teilauszahlung*, withdrawal, call of capital) |
| `claims_rider` | new, zero; a cell of the core | The benefits of the riders (*Zusatzbausteine*) in month t |
| `claims_annuity_bonus` | new, zero; a cell of the core | The annuity or benefit paid from surplus in month t |
| `claims_survivor` | new, zero; a cell of the core | The survivors' benefits of month t |
| `transfer_in` | new, zero; a cell of the core | The capital received from another provider (*Anbieterwechsel*) in month t |
| `claims_va` | new, zero; a cell of the product | The capital that leaves the contract in month t by a *Versorgungsausgleich*, a part exit by internal or external division |
| `zulagen_reclaimed` | new, zero; a cell of the product | The *Zulagen* the allowance office reclaims in month t, charged to the contract |
| `subsidy_withheld` | new, zero; a cell of the product | The *Zulagen* withheld from a payout of month t on a *schädliche Verwendung* and passed on to the allowance office, an item in transit |
| `garantieluecke_cf` | new, zero; a cell of the product | The filling-up the provider pays in month t, at the start of the annuity, where the capital lies below the *Beitragsgarantie* |

**RV** (10 columns before the build, 10 added, 20 now; with `point_id` and `t` the written file has 22)

| Column | Stand | The quantity |
|---|---|---|
| `pols_if` | before the build | The policies in force at the start of month t |
| `pols_annuity` | before the build | The policies in the annuity phase at month t |
| `premiums` | before the build | The premiums collected in month t |
| `claims_death` | before the build | The death benefits of month t |
| `claims_lapse` | before the build | The surrender values paid in month t |
| `claims_commutation` | before the build | The capital taken under the capital option; a claim kind of the product, not the core's cell of the name |
| `annuity_payments` | before the build | The annuity instalments of month t; the schema's common name is `claims_annuity` |
| `expenses` | before the build | The expenses of month t |
| `liability_cf` | before the build | The same stream outgo positive, −`net_cf` |
| `net_cf` | before the build | The net cash flow of month t, income positive |
| `res_tariff` | new, zero; a cell of the core | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | new, zero; a cell of the core | The *Zinszusatzreserve* at month t |
| `claims_partial` | new, zero; a cell of the core | The partial payouts of month t (*Teilauszahlung*, withdrawal, call of capital) |
| `claims_rider` | new, zero; a cell of the core | The benefits of the riders (*Zusatzbausteine*) in month t |
| `loan_cf` | new, zero; a cell of the core | The cash flow of the policy loan (*Policendarlehen*) in month t |
| `claims_annuity_bonus` | new, zero; a cell of the core | The annuity or benefit paid from surplus in month t |
| `claims_guarantee` | new, zero; a cell of the core | The payments of the guarantee period after a death in month t, which stand inside `annuity_payments` today |
| `claims_survivor` | new, zero; a cell of the core | The survivors' benefits of month t |
| `bwr_alloc` | new, zero; a cell of the core | The *Bewertungsreserven* allocated in month t |
| `annuity_guar` | new, zero; a cell of the product | The guaranteed part of the annuity payments of month t; `claims_annuity_bonus` is to hold the part from surplus |

**FRV** (19 columns before the build, 14 added, 33 now; with `point_id` and `t` the written file has 35)

| Column | Stand | The quantity |
|---|---|---|
| `pols_if` | before the build | The policies in force at the start of month t |
| `premiums` | before the build | The premiums collected in month t |
| `prem_to_av` | before the build | The part of the premium invested in the fund in month t |
| `charge_acq` | before the build | The acquisition charge taken in month t |
| `charge_admin_prem` | before the build | The administration charge on the premium in month t |
| `charge_admin_fund` | before the build | The administration charge on the fund in month t |
| `charge_policy_fee` | before the build | The policy fee of month t |
| `charge_risk` | before the build | The risk charge of month t |
| `stornoabzug` | before the build | The surrender charge kept in month t |
| `withdrawals` | before the build | The partial withdrawals of month t; the schema's common name is `claims_partial` |
| `claims_death` | before the build | The death benefits of month t |
| `claims_lapse` | before the build | The surrender values paid in month t |
| `claims_maturity` | before the build | The maturity benefits of month t |
| `av_releases` | before the build | The fund balance released by the exits of month t |
| `death_strain` | before the build | The death benefit of month t beyond the fund balance |
| `expenses` | before the build | The expenses of month t |
| `commissions` | before the build | The commissions of month t |
| `net_cf` | before the build | The net cash flow of month t, income positive |
| `liability_cf` | before the build | The same stream outgo positive, −`net_cf` |
| `res_tariff` | new, zero; a cell of the core | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | new, zero; a cell of the core | The *Zinszusatzreserve* at month t |
| `claims_rider` | new, zero; a cell of the core | The benefits of the riders (*Zusatzbausteine*) in month t |
| `claims_annuity` | new, zero; a cell of the core | The annuity payments of month t |
| `fees_event` | new, zero; a cell of the core | The fees charged per event in month t |
| `av_conv` | new, zero; a cell of the product | The conventional pot of the account at month t |
| `av_guard` | new, zero; a cell of the product | The pot of the account in the *Wertsicherungsfonds*, the protected fund of the dynamic hybrid, at month t |
| `guar_value` | new, zero; a cell of the product | The level of the guarantee (*Garantiestand*) at month t |
| `guar_shortfall` | new, zero; a cell of the product | The amount by which the account lies below the present value of the guarantee at month t |
| `surplus_credit` | new, zero; a cell of the product | The surplus credited to the account in month t |
| `kickback_cf` | new, zero; a cell of the product | The refunds of the fund companies (*Rückvergütung*) of month t, a stream of its own of which a share per fund is passed on |
| `guarantee_fee` | new, zero; a cell of the product | The guarantee fee charged in month t |
| `annuity_guar_pp` | new, zero; a cell of the product, `annuity_rf_guar_pp(t)` | The annuity per policy by the guaranteed annuity factor at month t, a state of the conversion |
| `annuity_curr_pp` | new, zero; a cell of the product | The annuity per policy by the current annuity factor at month t, a state of the conversion |

**Index** (8 columns before the build, 9 added, 17 now; with `point_id` and `t` the written file has 19)

| Column | Stand | The quantity |
|---|---|---|
| `pols_if` | before the build | The policies in force at the start of month t |
| `premiums` | before the build | The premiums collected in month t |
| `claims_death` | before the build | The death benefits of month t |
| `claims_lapse` | before the build | The surrender values paid in month t |
| `claims_maturity` | before the build | The maturity benefits of month t |
| `expenses` | before the build | The expenses of month t |
| `liability_cf` | before the build | The same stream outgo positive, −`net_cf` |
| `net_cf` | before the build | The net cash flow of month t, income positive |
| `res_tariff` | new, zero; a cell of the core | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | new, zero; a cell of the core | The *Zinszusatzreserve* at month t |
| `claims_partial` | new, zero; a cell of the core | The partial payouts of month t (*Teilauszahlung*, withdrawal, call of capital) |
| `claims_rider` | new, zero; a cell of the core | The benefits of the riders (*Zusatzbausteine*) in month t |
| `loan_cf` | new, zero; a cell of the core | The cash flow of the policy loan (*Policendarlehen*) in month t |
| `claims_annuity` | new, zero; a cell of the core | The annuity payments of month t |
| `claims_guarantee` | new, zero; a cell of the core | The payments after a death in the annuity phase in month t: those of the guarantee period or the rest of the capital |
| `bwr_alloc` | new, zero; a cell of the core | The *Bewertungsreserven* allocated in month t beyond the base amounts (*Sockelbeträge*) |
| `res_guar` | new, zero; a cell of the product | The prospective value of the guarantee at maturity at month t, the reference of the *Zinszusatzreserve* |

**Sofort** (8 columns before the build, 8 added, 16 now; with `point_id` and `t` the written file has 18)

| Column | Stand | The quantity |
|---|---|---|
| `pols_if` | before the build | The policies in force at the start of month t |
| `premiums` | before the build | The premiums collected in month t |
| `annuity_payments` | before the build | The annuity instalments of month t; the schema's common name is `claims_annuity` |
| `claims_guarantee` | before the build | The payments continued in the guarantee period after a death; a claim kind of the product, not the core's cell of the name |
| `claims_refund` | before the build | The premium refund on death of month t |
| `expenses` | before the build | The expenses of month t |
| `liability_cf` | before the build | The same stream outgo positive, −`net_cf` |
| `net_cf` | before the build | The net cash flow of month t, income positive |
| `res_tariff` | new, zero; a cell of the core | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | new, zero; a cell of the core | The *Zinszusatzreserve* at month t |
| `claims_partial` | new, zero; a cell of the core | The capital called in month t (*Kapitalabruf*) |
| `claims_rider` | new, zero; a cell of the core | The benefits of the riders (*Zusatzbausteine*) in month t |
| `claims_commutation` | new, zero; a cell of the core | The commutations (*Abfindung*) of month t of the rest of the guarantee period after a death |
| `claims_survivor` | new, zero; a cell of the core | The survivors' benefits of month t |
| `payments_suspended` | new, zero; a cell of the product | The annuity payments withheld in month t for want of a proof of life, paid when it arrives |
| `recoveries` | new, zero; a cell of the product | The overpaid annuities claimed back in month t after a late notice of death |

**RLV** (9 columns before the build, 8 added, 17 now; with `point_id` and `t` the written file has 19)

| Column | Stand | The quantity |
|---|---|---|
| `pols_if` | before the build | The policies in force at the start of month t |
| `premiums` | before the build | The premiums collected in month t |
| `claims_death` | before the build | The death benefits of month t |
| `claims_lapse` | before the build | The surrender values paid in month t |
| `claims_maturity` | before the build | The maturity benefits of month t |
| `expenses` | before the build | The expenses of month t |
| `commissions` | before the build | The commissions of month t |
| `net_cf` | before the build | The net cash flow of month t, income positive |
| `liability_cf` | before the build | The same stream outgo positive, −`net_cf` |
| `res_tariff` | new, zero; a cell of the core | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | new, zero; a cell of the core | The *Zinszusatzreserve* at month t |
| `claims_rider` | new, zero; a cell of the core | The benefits of the riders (*Zusatzbausteine*) in month t |
| `prem_deferred_cf` | new, zero; a cell of the core | The deferred premiums (*Stundung*) of month t and their back payment |
| `claims_advance` | new, zero; a cell of the product | The death benefit paid in advance and the partial benefits of month t: on a terminal illness, a severe illness, a severe accident injury, long-term care |
| `claims_surrender` | new, zero; a cell of the product | The small surrender value paid in month t where the paid-up minimum sum is missed |
| `prem_guaranteed` | new, zero; a cell of the product | The guaranteed gross premium (*Bruttobeitrag*) of month t, beside the billed one in `premiums` |
| `surplus_death_bonus` | new, zero; a cell of the product | The *Todesfallbonus* paid from surplus in month t |

**BU** (13 columns before the build, 14 added, 27 now; with `point_id` and `t` the written file has 29)

| Column | Stand | The quantity |
|---|---|---|
| `pols_if` | before the build | The policies in force at the start of month t |
| `pols_actv` | before the build | The active lives at month t |
| `pols_dis` | before the build | The lives in claim at month t |
| `pols_runoff` | before the build | The lives in the payment after the end of a claim at month t |
| `pols_prem` | before the build | The lives a premium is collected on in month t |
| `premiums` | before the build | The premiums collected in month t |
| `claims_bu_rente` | before the build | The disability annuities of month t |
| `claims_reintegration` | before the build | The reintegration aid of month t |
| `claims_lapse` | before the build | The surrender values of month t, zero by construction: the product pays none |
| `expenses` | before the build | The expenses of month t |
| `claim_expenses` | before the build | The expenses of the claims of month t, apart from `expenses` |
| `liability_cf` | before the build | The same stream outgo positive, −`net_cf` |
| `net_cf` | before the build | The net cash flow of month t, income positive |
| `res_tariff` | new, zero; a cell of the core | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | new, zero; a cell of the core | The *Zinszusatzreserve* at month t |
| `claims_annuity_bonus` | new, zero; a cell of the core | The bonus annuity paid from surplus while a benefit is paid, in month t |
| `prem_deferred_cf` | new, zero; a cell of the core | The deferred premiums (*Stundung*) of month t and their back payment |
| `claims_lump_sum` | new, zero; a cell of the core | The one-off benefits of month t: a capital benefit, an immediate aid |
| `res_claim` | new, zero; a cell of the core | The *Deckungsrückstellung* of the benefits in payment at month t |
| `pols_paid_up` | new, zero; a cell of the core | The count of paid-up contracts at month t |
| `claims_au` | new, zero; a cell of the product | The benefits of month t on an *Arbeitsunfähigkeit* |
| `claims_ci` | new, zero; a cell of the product | The benefits of month t on a critical illness |
| `claims_care` | new, zero; a cell of the product | The care benefits of month t |
| `claims_assist` | new, zero; a cell of the product | The one-off aids of month t for a reorganisation of the business and for rehabilitation, beside the reintegration aid of `claims_reintegration` |
| `surplus_payout` | new, zero; a cell of the product | The surplus paid out in month t |
| `prem_refund` | new, zero; a cell of the product | The premiums paid during the assessment of a claim and refunded in month t after its acknowledgement |
| `pols_pending` | new, zero; a cell of the product | The count of lives at month t whose claim is reported and not yet decided |

**Pflege** (12 columns before the build, 10 added, 22 now; with `point_id` and `t` the written file has 24)

| Column | Stand | The quantity |
|---|---|---|
| `pols_if` | before the build | The policies in force at the start of month t |
| `pols_act` | before the build | The active lives at month t |
| `pols_care` | before the build | The lives in care at month t |
| `pols_prem` | before the build | The lives a premium is collected on in month t |
| `premiums` | before the build | The premiums collected in month t |
| `claims_annuity` | before the build | The care annuities of month t; a claim kind of the product, not the core's cell of the name |
| `claims_lapse` | before the build | The surrender values paid in month t |
| `claims_death` | before the build | The death benefits of month t |
| `expenses` | before the build | The expenses of month t |
| `claim_expenses` | before the build | The expenses of the claims of month t, apart from `expenses` |
| `net_cf` | before the build | The net cash flow of month t, income positive |
| `liability_cf` | before the build | The same stream outgo positive, −`net_cf` |
| `res_tariff` | new, zero; a cell of the core | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | new, zero; a cell of the core | The *Zinszusatzreserve* at month t |
| `claims_partial` | new, zero; a cell of the core | The withdrawals of month t |
| `claims_rider` | new, zero; a cell of the core | The benefits of the riders (*Zusatzbausteine*) in month t |
| `claims_annuity_bonus` | new, zero; a cell of the core | The annuity or benefit paid from surplus in month t |
| `claims_lump_sum` | new, zero; a cell of the core | The one-off benefits of month t: a capital benefit, an immediate aid |
| `res_claim` | new, zero; a cell of the core | The *Deckungsrückstellung* of the benefits in payment at month t |
| `pols_paid_up` | new, zero; a cell of the core | The count of paid-up contracts at month t |
| `prem_waived` | new, zero; a cell of the product | The premiums waived in month t, a memo item |
| `res_active` | new, zero; a cell of the product | The reserve of the active lives at month t, with `res_claim` the split of `res_tariff` |

## Departures from the schema

What the build made otherwise than the schema handed to it says, each with its reason. A row names the decision of the build that holds the detail ("Decisions of the build"). Findings where schema and code lie apart without a departure of the build (an objection kept with a column, a value list wider than a read cell) stand in the stage sections, under "Where the schema and the code lie apart", and are gathered in "What stays open".

**The fifth determination**

| Matter | The schema | Built | Reason |
|---|---|---|---|
| The deferment period of RV and Sofort | `aufschub_y` (RV) and `defer_years` (Sofort) become `ret_age`, an age in years, `issue_age` plus the deferment; converted back as `ret_age − issue_age`. 200 common columns, 375 columns | `aufschub_y` and `defer_years` became `deferment_period_m`, the agreed deferment period in months, new = 12 × old, read back as new // 12. `deferment_period_m` is a common column, in the group of the annuity and benefit phase behind `ret_age`, 0 in the eight other tables. 201 common columns, 376 columns, one more per table | The owner decided on 2026-11-24, against the recommendation of the schema's open point 7, that the deferment period is a term in months. That decision is the owner's. The name `deferment_period_m`, the place of the column in group 1.8 and the choice to leave `ret_age` a common column and an age, with the derived value `issue_age + deferment_period_m // 12` in RV and Sofort, were settings of the principal of the build sessions, which neither the owner nor the schema had set; the owner confirmed name, group and the derived `ret_age` on 2026-11-25 |

**Columns that stayed in their unit** (the rule without exception: a change of unit that does not return bit for bit is not built)

| Column | Product | Stayed as | The common column it was to become | What the conversion fails on |
|---|---|---|---|---|
| `premium_mth` | Pflege | the stated premium in euros a month, a column of the class, read by Pflege's `premium_mth()` | `prem_current_pp`, euros a year; Pflege carries it with the neutral value 0, read by no formula | Twelve times the monthly amount of a shipped point, divided by 12 again, is not the float the column holds today, and no annual amount in the table divides back to it. The schema names the case itself and leaves the column out of the renaming table; the conversion was not built and not run |

No other column stayed. `bu_rente_mth` (BU) and `rente_mth` (Pflege) keep name and unit by the schema, which lists them among the columns that are not converted.

**Further departures**

| Matter | The schema or the instruction | Built | Reason | Decision |
|---|---|---|---|---|
| Where a common column is read | the renaming table names the product's cell as the read cell | a common column a product reads through a cell is read once, in a core cell of the column's name; the product keeps the cell of the old name where a formula needs the old unit | departure 1 of the owner: what may concern several classes belongs in the core | 3, 13, 21 |
| The key of Basis' `option_table.csv` | a table keyed by a converted column is converted with it | the rows `guarantee_period` stay keyed by years; `rf_option_factor()` forms the key from `guarantee_period_y()` | with a key in months a period that is no multiple of 12 would find no row, where it is rounded down like everywhere else | 6 |
| Sofort's `ann_freq_table.csv` | the key becomes the word of the frequency; no column for the number of instalments | the table got a column `instalments` | the word gives no number, and every formula counts in instalments a year | 16 |
| Sofort's cell of the instalment | the read cell is named like the column | the core's `annuity_pp_init()` reads the annual amount; Sofort's cell of the instalment is `annuity_inst_pp_init()` | the column kept its name and changed its unit, so the old cell could not keep the name | 17 |
| The place that maps the smoker code | the core's place that maps the code to the table changes with `S` → `R` | no such place in KLV, whose `smoker` feeds no formula; RLV's `mort_table_smoker` mapped `R` already | the code has it so | 9 |
| `issue_year` of RLV | the valuation year less the elapsed duration | the year of the point's `issue_date` | RLV's points carry a date of issue of their own, to which a test holds the column | 40 |
| The neutral `surplus_use_payout` of Basis and Index | `none` in the table of the group; the lists per class hold no `none` for the two | `teildynamisch` for Basis, `volldynamisch` for Index, the first value of the class's list | the schema disagrees with itself; the lists per class were followed | 41 |
| `joint_form` of Sofort's points with a second life | `first` in the table; the remark names `survivor` as today's behaviour | `first` on every point | the table was followed; the column is not read | 42 |
| `annuitize_share` | 0 for KLV and RLV, one less the existing capital-option column for the annuity classes | Basis and Sofort 1, BU and Pflege 0, FRV 0 or 1 by its switch `kapitalwahl`, Index 1 or 0 by its word `ann_option` | four classes have no such column or none that is a share | 43 |
| Tables for keys | a table per key column with the neutral row and two or three further rows | the keys of a key column are a value list of `schema_values.csv`; no table with further columns was made | no formula reads a key, and the check needs the list only | 36 |
| Lists every class shares | per class the values its catalogue names for `slice_kind`, `joint_form`, `layer`, `smoker`, `pause_effect`, `topup_effect` | one list each, the whole list in every class; one list `frequency` for `prem_freq`, `prem_freq_next`, `annuity_freq` and `annuity_freq_next`; one list `tariff_generation` | the schema recommends the whole list; the check is to limit technically only | 35 |
| A column of single numbers | `elect_step` 0, 0.25, 1; `prognosis_m` 0, 6, 36; `au_m_max` 0, 24, 36 | a list of the class with the values as they are written; another notation of the same number is refused | the bounds of the description cannot state a set | 52 |
| "−1 or 0 to 1" | `benefit_pct_pg1` to `benefit_pct_pg5` of Pflege | a number from −1 to 1; the values between −1 and 0 are accepted | the description has no union of a value and a range | 53 |
| A date | `trigger_law_version` of Pflege | a text; the form of the date is not held | as `issue_date` of RLV | 54 |
| The products' own columns | described with the class in stage A3 | the 57 columns the tables carried were described in stage A2 already | "exactly the columns of the schema" needs every column of a table described | 45 |
| Name and values in one commit | two commits allowed | one commit for `db_form`, `ablauf_flag`, `refund_form`, `ann_freq`, `surplus_form` of RLV and `status` of BU and Pflege | the instruction allows either | 18, 24 |
| The `policy_id` of a new point | a new point takes every other column from an existing one | a schema point has a `policy_id` of its own, and `contract_id` follows | two rows under one `policy_id` are the parts of one policy | 76 |
| A value that is not neutral in every new column | every new column of a product carries one on a new point | eight columns over six products carry none, their list in the class holding one value; `issue_year` in five products, `prem_form` in KLV and `prem_freq` in Sofort stay at the value of the point of descent | the schema gives the class no second value; tests of the shipped points hold the three columns to another column | 78 |
| The points in the notes | in the table of the points | FRV and RV, which describe their points in a paragraph, got a table of the schema points | no table to add rows to | 82 |

No name, no neutral value, no range and no list of the schema was otherwise changed, no column and no value of a list was left out, and no count departs but by the one column of the fifth determination: 201 common columns, 175 of a class, 118 of them new, 97 new result columns.

## Decisions of the build

Every place where the build decided by itself, without asking: the simplest way that keeps the schema whole. The lists of the stage sections are gathered here unchanged, in the order of the stages. A section cites a decision by its number; the six decisions of stage A0 carry the numbers A0-1 to A0-6 (decision 94).

**Stage A0: the stored results and the comparison tool**

- **A0-1.** *Order of the commits.* The tests were freed from the stored results first, then the tool that read them was removed, then the files; so the tests pass at every commit.
- **A0-2.** *What counts as a stored result.* Removed: every hash of a result, every comparison with a baseline file, the point counts and check lists pinned per product in `tests/test_baseline.py`, the row counts of the baseline files. Kept, as properties of the shipped input or of a table and not results of a projection: the number of points of the one product `tests/test_runner.py` and `tests/test_measure_marginal.py` run (`N_POINTS`), the frame lengths per point of Sofort in `tests/test_tables.py` (`SOFORT_PROJ_LEN`), the rates of the mortality tables that `tests/test_tables.py` holds against the tables' values package, the mutant counts and the core quotas. Kept as provenance: the hashes of the copied upstream files in each `UPSTREAM.md` and the licence hash in `tests/test_provenance.py`. Stage A5 adds points and has to adapt the first two.
- **A0-3.** *Names.* The runner keeps its name `run_baseline.py` and `tests/test_baseline.py` its file name, though there is no baseline any more: the comparison script handed to the build calls the runner by that name, and a rename is no part of this stage.
- **A0-4.** *The comparison tool takes the commit as an option,* `--against COMMIT`, and products as arguments. It runs the commit's own runner in the unpacked commit and the working tree's runner in the working tree, each with `--write --out` into the temporary folder, and compares the written texts: the runner writes a value so that it reads back exactly, so equal text is the same float, and `0.0` against `-0.0` counts as a difference. Both sides run under one interpreter while their `uv.lock` files are equal; otherwise the unpacked commit gets its own environment.
- **A0-5.** *The tool's tests run it on scratch trees,* not on the repository against one of its commits: a test that expected an outcome for the repository would itself be a remark on results. One tree repeats a shipped point under a new id, one changes the expense inflation in its copy of the core file; both project only shipped points' data, as the table probe does.
- **A0-6.** *The measuring tool's child still collects the CSV lines of the shipped points,* which nothing compares any more; changing what a measured run does is left alone.

**Stage A1: renaming and time**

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

**Stage A2: the common columns**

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

**Stage A3: the columns of a class**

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

**Stage A4: the result columns**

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

**Stage A5: the schema points and their tests**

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

**Stage A6: the documents and the closing report**

87. *The old names in the prose* (the question of decision 10). A document may go on naming a derived cell by the name of the former column where it speaks of the quantity the formulas count in, in a formula, a symbol table, a pseudo-code line or a sentence on the frame. It must not give the name as a column of the table, as an input or as the value a point carries. The review took each of the hits of the old names in the documents by its context; a paragraph of every `technical-notes.md` says which names are cells, and the few places that gave a cell as a value of a point name the column, or write the cell with its brackets.
88. *Sentences that count points and columns.* A sentence on what a table holds now counts both kinds of points and all columns. A sentence on a property of the tariff's points ("on eleven of the thirteen", "between them the fourteen exercise") says "of the tariff"; it was not recounted over the schema points, which are computed as their points of descent. A sentence that tells an earlier change with the number of points of that time ("bit-identical on all fourteen model points" of the change to the monthly grid) is history and was left. The headings "The thirteen model points" of Riester and "The fourteen model points" of Pflege, whose tables list the schema points too, are "The model points".
89. *The input files.* The documents and docstrings count the input CSVs that have a filename Reference, as before, and name the three schema files beside them; the count was not raised by three, because the schema files are read by the core's cells by fixed name and are no input of the tariff.
90. *Reason and conditions of a column* are written by the build, from the schema's columns "replaces" and its remarks, the `meaning` of the schema files, the rounding table of stage A1 and the code that reads a column today. They are a reading, most of all for the columns no formula reads. The forms of a condition are few and fixed so that the entries can be read by a program; they are prose all the same, and no program reads them yet.
91. *The rows are generated.* Name, kind, type, range, list and neutral value of a row were written by a script from the schema files, outside the repository, and the reasons and conditions joined to them by column name. The script is no file of the repository; the test of decision 96 takes its place as the guard.
92. *"Carried" in the reason of a common column* is `CARRIED_COLUMNS` of `tests/helpers.py`, not a statement that a formula reads the column: five products carry `issue_year`, KLV `prem_form` and `smoker` and Sofort `prem_freq` without a formula reading them (section A5).
93. *The quantities of the result columns.* For a new column the table repeats the quantity the product's technical notes name; for a column a frame had before the build it gives a short wording of the build after the notes and the docstrings, which stay the description that counts.
94. *The decisions in one list.* The lists "Decisions of the build" of the stage sections were moved here unchanged. The six decisions of stage A0 were numbered 1 to 6 like the first six of stage A1; they are A0-1 to A0-6 now, and the numbers 1 to 86, by which the sections cite each other, stand.
95. *What is a record and what was removed* follows the setting of the principal ("What stays open"). The build changed the two sentences of `docs/roadmap.md` that gave the removed tool as a command, and nothing else under that rule.
96. *A test for the report.* The stage is one of documents, and the instruction asks that the report and the data do not drift apart and that the count of 376 be checked by machine. `tests/test_vorbau_report.py` does both on every run of the tests: it holds every row of the table of the columns to the schema files, by name, order, kind, type, range and neutral value, the count per product and in all, and the rows of the result columns to the header of the file each product writes. It reads no result value.
97. *`product-spec.md` and `sources.md`* were not reviewed: the instruction names `technical-notes.md`, `model.md` and `UPSTREAM.md`. A search found the old names there in a few sentences on a quantity or a cell.
98. *The run time of the tests in `README.md`* is given as "about 10 min", an approximate figure as before; no measurement was written into the repository.
99. *A repair.* The ten commits on the documents of the products wrote into every `model.md`, and into the notes of BU and RV, that the core reads the three schema files by their fixed names. It reads two; `schema_neutral.csv` is read by no cell. A commit of its own, with `Fixes:` for the ten, set the sentences right.

**After stage A6: the columns joined with the cells of their name**

100. *`birth_year`: the read stands in the core.* The core's `birth_year()` reads the column, which every row states, in place of the neutral 0 it returned; the overrides of Basis, Riester and RV, each `issue_year() - issue_age()`, are gone, and Sofort keeps its override, which reads the column for each of two lives. The cell and the column are one kind of quantity, a single fact of the contract, and every formula that needs the cohort takes it from the cell: the core's `mort_rate_table`, Riester's `annuity_mort_rate`, Sofort's cells per life. No formula forms the cohort from `issue_year` and `issue_age` beside it, so a point that states another birth year is computed on one cohort throughout.
101. *A period table is read without the birth year.* The core's cell used to say "no birth year" with 0, and `mort_rate_table` handed that on as `None`; with the column read, a product on a period table would hand a birth year to a table that refuses one. `mort_rate_table` therefore asks the factory whether the table of the main role is generational (`tables.definition`, the entry's trend) and evaluates `birth_year()` for such a table alone. This is the one formula the join changed beside the cell itself. In the six products on a period table (KLV, FRV, Index, RLV, BU, Pflege) no formula reads the column: it stays a new column there, their schema points keep the value they carry, and the cell of the name gives what the point states where a test calls it.
102. *Riester's override of `mort_rate_table` is gone.* Its reason was that the core's cell handed Riester's birth year to the period table of its main role; the core's cell no longer does, and the override would have repeated it.
103. *`issue_year` of Basis and Riester is read by no formula any more.* Their overrides of `birth_year()` were the one caller of the core's `issue_year()`; RV reads the issue year for its declared rates as before. The column stays carried, a test holds it to the valuation date, and it stays a contract datum of the table; "What stays open" names the three columns as one fact in several columns.
104. *The schema points set right:* Basis 17, RV 17 and Riester 16 stated a birth year one below that of the point they descend from, in the group persons, ages and dates; they carry that point's year now, the column stands in `CARRIED_COLUMNS` for the three products, and their rows in the technical notes no longer name it. No value of a point the tables had was changed: on each of them the column is the issue year less the issue age, which the overrides gave.
105. *A test that the column acts.* `tests/test_schema_columns_read.py`, in the pattern of the test of the second run: a scratch copy with another birth year on point 1 is run beside the product as shipped; the frame of point 1 differs, every other frame is the shipped one, every check is true, and the cell gives the year the point states.
106. *The counts:* the executed formulas pinned in `tests/test_core_quota.py` and M follow the code (`docs/core.md`, "The core quota"): M_core 273, Basis 624, RV 593, Riester 610, M = 5,394. Nothing was measured.
107. *`prem_gross_level_pp`: the read stands in the core, the formula in an override.* The core's `prem_gross_level_pp()` reads the column. Index and Sofort, whose cells of the name were plain reads, derive it. In KLV, RLV and BU the cell of the name is an override with its reason: it returns the premium the point states where the column is above 0 and its former formula where it is 0, the neutral value every shipped point of the three carries. The override reads the column itself, in its first lines, as BU's cell reads `prem_current_pp`; a term cell of the core for "the premium of the equivalence" would have renamed three cells that the documents of the three products name throughout.
108. *A stated premium and what else needs the premium.* In each of the three products every formula that needs the gross premium calls the cell: the instalments, the *Beitragssumme* and what is charged on it, the *Zillmer* amount, the commission, RLV's *Beitragsverrechnungssatz*. So a point with a stated premium is computed on that premium throughout; the net premium stands on the tariff's bases as before, and a reserve follows the stated premium only through the *Zillmer* amount on its *Beitragssumme*.
109. *KLV's equivalence check.* `check_equivalence()` asserts that the premium of the cell closes the equivalence; with a stated premium it would be false and the runner would report the point. `check_equivalence_resid(t)` is zero where the point states the premium, as Sofort's check of that name is on a point that states its annuity: there is nothing to assert. This is the one formula the join changed beside the cells of the name. RLV and BU have no such check.
110. *BU: which column goes first.* BU reads two stated premiums, `prem_current_pp`, before the *Risikozuschlag*, and now `prem_gross_level_pp`, which is returned as it stands, without `rating_factor()`: the cell is the *Bruttobeitrag* after the rating, and the column of its name states the cell. Where both are stated, `prem_gross_level_pp` goes first. No shipped point states it.
111. *The schema points set right:* KLV 18 and 24, RLV 18 and BU 17 stated a premium of 1200.0 in the column, in the group benefit and premium (KLV 24 in all groups); they carry 0.0 now, the value of the point they descend from, the column stands in `CARRIED_COLUMNS` for the three products, and their rows in the technical notes no longer name it. Riester 17, FRV 17 and Pflege 18 keep the value: no formula of these products reads the column, which their own premium columns stand beside. `tests/test_schema_columns_read.py` has a case per product: a premium stated on point 1 gives another frame for that point alone, with every check true.
112. *The counts:* Index and Sofort execute the core's read where they executed their own (`docs/core.md`, "The core quota"); BU 503, KLV 431, RLV 301, M = 5,406. Nothing was measured.
113. *`cover_end_age` of RLV: the cell has a new name.* RLV's `cover_end_age()` was `issue_age() + policy_term()`, derived "so the term and the end age cannot disagree", and called by `run.py` alone. Every formula of RLV runs on the term: the frame is the core's `horizon_age()` and `proj_len()`, the issue age plus the term, and the benefits, the final year of the lapse and the reserves stand on that frame. A cell that returned a stated end age would have said one age while the cover ended at another, and letting the stated age end the cover is a computation of its own, which this build does not add. So the cell is `term_end_age()`, and `cover_end_age` names the column alone. The column is still read by no formula of RLV, its schema point 22 keeps the value 65 it states, and it stays a new column there. The commit that lets a term insurance end at a stated age, `policy_term_m` being 0 where the class counts its term by ages, has to read it, in a read cell of the core, and to say which of the two leads.
114. *BU's read cell stays in BU.* BU's `cover_end_age()` is a plain read of the column and stands in the product since stage A1 (decision 47). No second product reads the column, so nothing was moved.
115. *`annuity_guar_pp`: both cells have new names.* The column is one fact of the contract, a guaranteed annuity of a year that the contract states in euros, 0 where the annuity follows from `rf_guar_pp`. The two cells of the name are quantities by month `t`: in FRV the zero cell of the result column of the schema, the annuity by the guaranteed annuity factor as a state of the conversion; in Sofort the guaranteed instalment in force in month `t`, an amount per instalment, which is the stated `annuity_pp_init` over the instalments of a year or the annuity derived from the premium. Neither is the kind of quantity the column is, so neither reads it: FRV's cell is `annuity_rf_guar_pp(t)`, `rf` for the *Rentenfaktor*, and Sofort's is `annuity_guar_inst_pp(t)`, `inst` as in every instalment amount of the products (`docs/core.md`, "The premium amounts").
116. *The labels of the result columns stay.* FRV's `result_cf()` and Sofort's `result_pols()` publish the cell under the label `annuity_guar_pp`, as the schema of the result tables names the one and upstream's frame the other; `run.py` of Sofort prints the label as before. A result column and a model point column therefore still share the name, which the objection of stage A4 named; no cell does.
117. *The column is read by no formula,* in any product, and stays a new column in all ten; the schema points that state 1800.0 in it keep the value. The commit that lets a contract state its guaranteed annuity has to read it, in a read cell of the core, `annuity_guar_pp()`, which is free now: in the annuity classes with a *Rentenfaktor* in place of the annuity from `rf_guar_pp`, in Sofort beside `annuity_pp_init`, the annuity in payment at the valuation date, of which it has to say which leads.

## What stays open

Gathered from all stages. The lists "Open in …" of the stage sections are the record of what each stage left; this section is the stand at the end of phase A. Nothing of the schema itself is open: every column, every list and every result column is built.

**Closed in stage A6** (they stood open in an earlier stage)

- *The old column names in the prose* (A1, decision 10): reviewed. A former column name that lives on as a derived cell stays where a document speaks of the quantity the formulas count in, and each `technical-notes.md` says which names these are (decision 87).
- *The sentences that count columns and points* (A3, A5; decisions 71 and 82): set right (decision 88).
- *The run time of the tests in `README.md`* (A5): the approximate figure is set right; nothing was measured for the repository.
- *"Measuring rules" in `docs/core.md`* (A0): marked as suspended on this branch.
- *The older remarks on results* (A0): decided by a setting of the principal, below, which the owner confirmed on 2026-11-25.

**Remarks on results that stand as a record** (a setting of the principal of the build sessions; the owner decided on 2026-11-25 that they stay)

The rule "no remark on results in any file" was applied as follows. What tells the history before the branch point stays as a record. Removed is only what stands today as a valid stored result (a hash of a result file, a number a result could be checked against) or describes as valid a rule or a tool that no longer exists. A worked example of a `technical-notes.md` describes the model and stays.

- *Searched:* `README.md`, the four documents under `docs/`, the documents of the products, the docstrings of tests, tools and models, for the baseline files, the removed tool, the old trailers, hashes of 64 hexadecimal digits and the words of a claim of equality.
- *Changed:* two sentences of `docs/roadmap.md` ("Where the common core stands", "Where the parameter tables stand") gave `tools/baseline_deviations.py` as a command to run; they now tell what the tool found and that it is gone. No hash of a result file and no list of results was found in any file.
- *Left as a record, by file and kind:*
  - `README.md`: the criteria "Done when" of phases 1 to 3 in the table of the phases (results stored as the baseline, the baseline of phase 2 reproduced, the forecast of the night run) and the sentence on phase 1 in "Status".
  - `docs/core.md`: the telling, section by section, of what the commits of phase 3 and of the parameter tables did to the results: that a step was byte-identical or within rounding, by how much a flow moved, and in "The switches" and "The premium amounts" the premium or flow of an anchor before and after a switch. The figures after a switch are amounts the model gives today and that the worked examples of the technical notes print too; they stand in a sentence on a past commit, not as a value to check against. Also the trailers of the earlier history, described as history in "Commit trailers", and the rule on `baseline_revision` in "Pull requests", a field of a plan.
  - `docs/roadmap.md`: the stand of phases 1 to 3 and of the parameter tables, with the tag `phase-2-baseline` and the commits marked `Result-Change`.
  - `docs/performance.md`: the dated measurements, each with the statement that the measured runs reproduced `baseline/` byte for byte, and the profiling script of one section, printed as it was run, which reads `baseline/<product>/result_cf.csv`.
  - `model.md`, `technical-notes.md` and the model docstrings of Basis, Riester, RV and Index, and single sentences of KLV and RLV: that the monthly grid left the annual layer bit-identical to the annual-step model it replaced, on all the points of that time.
  - `UPSTREAM.md` of every product: the end state against upstream, with single amounts of worked examples where a row says what a document now prints.
  - Docstrings and comments of tests and tools name the runner `run_baseline.py` and the test file `test_baseline.py`, which kept their names (decision A0-3); none holds a result.

**Conditions between columns**

- **They are not checked and not tested**, by the owner's rule; a point may state what no contract can.
- **They are the build's reading** (decision 90), reviewed against the catalogues on 2026-11-25 (next section). Settled there: `topup_cum_pp_init` and `prem_rider_cum_pp_init` are parts of `prem_cum_pp_init`; what `increment_basis`, `prem_employer_share`, `payout_plan_id`, `bwr_key_init`, `sockel_pp_init` and `manual_adj_pp_init` are tied to stands in their rows. Still a reading: the conditions of the common columns no product reads whose row names no catalogue entry.
- **The meanings read off a name** (decisions 58 and 69) are confirmed, set right or sharpened against the catalogue of the class, column by column (next section). One stays read off its name: the result column `surplus_payout` (BU).
- **One fact in two columns, held together by nothing.** A common column beside a column of the class that is read today: `prem_status` and `paidup_at_init` (Basis); `annuitize_share` and `kapitalwahl_rate` (RV), `teilkapital_share` (Riester), `kapitalwahl` (FRV), `ann_option` (Index); `death_benefit_form` and `db_incl_surplus` (RV), `beitragsrueckgewaehr` (Pflege); `prem_current_pp` and `premium_mth` (Pflege); `issue_year`, `issue_month` and `issue_date` (RLV); `acq_open_pp_init` and `alpha_amort_pp_init` (RV), of which the class column states the part already amortised and the common one the part still open; `guar_capital_pp` and `guar_pp_init` (Riester); `rf_guar_pp` and `rentenfaktor_id` (FRV); `topup_m`, `topup_amount` and the recurring `zuzahlung_pp`, `zuzahlung_end_m` (Basis), `contrib_extra_pp` (Riester); `nv_m`, `nv_sum` and `nvg_schedule_id` (RLV); `tariff_generation`, `net_tariff`, `tariff_tier`, `sales_channel` and `cost_group` (Basis, RV, FRV) with `rechnungszins`. Two common columns: `ret_age` and `deferment_period_m` (RV, Sofort); `prem_end_age` and `cover_end_age` (BU); `cover_end_age` and `policy_term_m` with `issue_age` (RLV, which computes on the term and reads no end age); `annuity_guar_pp` and `annuity_pp_init` (Sofort, which reads the annuity in payment and no guaranteed annuity of a year); `birth_year` and `issue_year`, `issue_age` (Basis, Riester, RV, Sofort, where the birth year is read: the three state one fact up to the months of birth and of issue, and a point may state a birth year that is not the issue year less the issue age); `call_from_m`, `extend_term_m` and `ret_age_earliest`, `ret_age_latest`; `layer` = `reinsured` and `tariff_id` = `rueckdeckung`. A new column of the class beside a common one: `single_premium` (Pflege) and `prem_form`, `prem_gross_level_pp`; `sum_current_init` (RLV) and `sum_assured`; `refund_base_pp_init` (RV) and `prem_cum_pp_init`; `rating_inc_factor` (BU) and `rating_factor`; `annuity_guarantee_m` (Pflege) and `guarantee_period_m`; `mort_table_id` (RLV) and `tariff_generation`; `index_choice`, `index_cap` (FRV) and the index columns of Index.
- **One column with two meanings by product:** `prem_cum_pp_init` (before the instalment loading in Index, as paid in RV and FRV); `annuity_esc_rate` (BU steps on the anniversary of the onset, Pflege compounds monthly); `prem_current_pp` (in BU the level premium before the instalment loading and before the rating); `rating_factor` (in BU a factor on the gross premium only, in RLV a factor on the mortality rate); `tariff_id` (upstream's name of the cost key of Basis, RV and FRV, now `cost_group`, returns with another meaning); `survivor_share` (with a second life in Sofort, without one in Basis).
- **A column and a cell of one name that do not meet:** `annuity_guar_pp` (a result cell of FRV, a cell of Sofort), `birth_year` (a cell of eight products), `prem_gross_level_pp` (a cell of KLV, BU and RLV), `cover_end_age` (a cell of RLV). A point states one value in the column and the model computes another under the name. Decided by the owner on 2026-11-25: to be joined. Closed for `birth_year`, which the core's cell reads, and for `prem_gross_level_pp`, which the core's cell reads and the cells of KLV, RLV and BU return where a point states a premium ("The columns joined with the cells of their name"). Closed for `cover_end_age` by a new name of RLV's cell, `term_end_age()`: the name means the column alone, which BU reads and no formula of RLV. Closed for `annuity_guar_pp` by new names of the two cells of `t`, `annuity_rf_guar_pp(t)` in FRV and `annuity_guar_inst_pp(t)` in Sofort: no cell has the name, and no formula reads the column. What is left of the four cases: a result column `annuity_guar_pp` of FRV's `result_cf()` and of Sofort's `result_pols()` keeps its label beside the model point column of that name, and the columns `cover_end_age` (RLV) and `annuity_guar_pp` (all ten) wait for the commit that computes on them.
- **Further objections kept with a column:** the neutral keys `standard` of `occupation_class` and `none` and `all_or_nothing` of `benefit_scale_id` are keys of no shipped table, so a product that reads the column through a lookup (BU, Pflege) refuses them there; `annuity_death_form` of Sofort is compared with `none` only, its second value stands in the check of the read cell and in no branch; `smoker` of KLV feeds no formula; the same key of `tariff_id` means different things in two classes (`staffel`, `verbunden`, `rueckdeckung`, `hybrid_statisch`, `hybrid_dynamisch`); `joint_form` is `first` on Sofort's two points with a second life, which the model computes as a survivor's annuity.

**The review against the catalogues** (2026-11-25; the owner's answer to question 4)

What was held against what. The schema cites, per column, the entries of the catalogue of specialities of a product class; the catalogues are documents beside the schema and no files of this repository. Each is a collection of material, one line per entry with its sources, drafted for the schema and not proofread; an entry its author marks as own knowledge is evidenced by nothing else. The review held

- the 118 columns of a class the build added against the entries the schema cites for them, every one; the row of each names the entries;
- the 57 columns of a class the tables carried before the build against the table of the attributes in the product's `technical-notes.md` and the cell that reads the column;
- the 31 result columns of one class, and the common result columns where a catalogue says what they hold in its class, against the section of the catalogue on new result columns;
- the common columns named uncertain below, 18 common columns of KLV's catalogue (KLV has no new column of its own), the 22 common columns RV or BU carry, against their technical notes, and six common columns of Sofort's catalogue.

A row was rewritten where the catalogue or the notes say more or say otherwise; `meaning` in the schema files and the rows of the technical notes follow. No type, bound, value list, neutral value or value of a model point was changed, and no code: the docstrings of the zero cells of the result columns keep the build's wording until a commit computes the column.

*The model point columns read off the name* (decision 58):

- `av_spread_diff_pp_init` (RV, entry B11): set right. It is the difference between the account with the acquisition charge spread over five years and the zillmerised account, not a difference "in the surrender value"; above 0 only in the first five years.
- `transition_annuity_m` (RV, entry Z3): confirmed as a temporary annuity to the survivors after a death. The catalogue names the benefit and gives no rule; amount and payee stay open.
- `subsidy_pp_ann` (FRV, entry T9): set right. It is the allowance of a Riester contract in fund-linked form; of meaning with `layer` = `riester` alone, not with `direct`.
- `elect_step` (Index, entry T5): set right. 0 means that any share can be elected, not "not used"; 0.25 is the election in quarters, 1 all or nothing.
- `av_prem_ytd_pp_init` (Index, entries B5 and U6): confirmed and sharpened: premiums and top-ups since the last index date, with an interest of their own. Whether `av_pp_init` holds the amount stays open.
- `sockel_cum_pp_init` (Index, entries B8 and U9): sharpened: the sum with interest of the base amounts of the participation in the valuation reserves, against which the entitlement is compared at the end of the accumulation.
- `no_realisation` (Sofort, entry R6): set right. It is the agreed exclusion of realisation that protects the contract from seizure; it bars the call of capital and the commutation. That it excludes `surrender_in_deferral` the catalogue does not say; the condition was taken out.
- `commute_defer` (Riester, entry V14): confirmed and sharpened: the commutation of a small annuity moves to 1 January of the following year, without interest.
- `successor_switch_m` (Riester, entry V23): confirmed: the switch into the successor product, from 2027 on. What the new contract forms hold is not evidenced.
- `death_benefit_pct` (Pflege, entry Z1): set right. It is the share of the premiums paid that is refunded on death, of meaning with a premium refund alone, not with every death benefit.
- `annuity_locked_init` (Pflege, entries V5 and B12): confirmed, the condition set right: the annuity fixed for life holds also after a downgrade or the end of the care need, so it is not tied to a `claim_status` in claim.
- `guarantee_form` (Basis, entry V16): confirmed.
- `pols_gtd_init` (Basis, entry B8): confirmed.

*The result columns read off the name* (decision 69):

- `claims_va` (Riester): confirmed: the exit of capital by a *Versorgungsausgleich*.
- `garantieluecke_cf` (Riester): confirmed and sharpened: the filling-up the provider pays at the start of the annuity.
- `subsidy_withheld` (Riester): confirmed and sharpened: allowances withheld from a harmful payout, an item in transit.
- `av_guard` (FRV): set right. It is the pot in the *Wertsicherungsfonds* of the dynamic hybrid, not a pot in a guarantee fund.
- `guar_value` (FRV): sharpened: the level of the guarantee.
- `kickback_cf` (FRV, entry K6): confirmed: the refunds of the fund companies.
- `recoveries` (Sofort, entry V12): confirmed: overpaid annuities claimed back after a late notice of death.
- `payments_suspended` (Sofort, entry V11): confirmed: payments withheld for want of a proof of life.
- `prem_guaranteed` (RLV): confirmed: the stream of the gross premiums.
- `claims_assist` (BU, entry Z6): sharpened: the aids for reorganisation and rehabilitation.
- `pols_pending` (BU, entry V7): confirmed: the lives whose claim is reported and not decided.
- `res_active` (Pflege): confirmed: with `res_claim` the split of `res_tariff`.
- `surplus_payout` (BU): **stays open.** The catalogue names the column without a word on it.

*The conditions named uncertain:*

- `topup_cum_pp_init` and `prem_rider_cum_pp_init` are **parts of** `prem_cum_pp_init`. The catalogues of Basis (entry B1), FRV (B7) and Index (B9) give the premiums paid broken down by regular premiums, riders and top-ups; FRV's sum of the premiums paid, which `prem_cum_pp_init` seeds, counts a top-up; RV's catalogue (B8) takes the premiums of riders out of the premiums paid to reach the base of the refund. No catalogue says it in one sentence; the commit that first reads one of the two has to hold it.
- `increment_basis` (Riester G11 and G12, Index G11) hangs on an increase of the contract: an allowance, a top-up, a raised premium, each a slice that may carry another tariff generation.
- `prem_employer_share` (Index B9 and V18) is a share of the premiums paid, of meaning with `layer` = `direct`. The build had read it as a split of the running premium; whether it is that too is not said.
- `payout_plan_id` (KLV T3, Riester T7) hangs on the tariff: `teilauszahlung` in KLV, `auszahlungsplan` in Riester. Confirmed.
- `bwr_key_init` and `sockel_pp_init` (KLV U8, U9 and B4) hang on each other: the base amount is set against what the key allots. In Index `sockel_cum_pp_init` holds the sum of the base amounts.
- `manual_adj_pp_init` (KLV B12) goes with `special_terms_id`. Which opening value it corrects **stays open**: the entry is its author's own knowledge and says no more.

*Set right beyond these lists* (found by the sample):

- `alpha_amort_pp_init` (RV, carried before the build): the build had it as the acquisition charge still to be amortised. The notes and the cell have it as the charge **already** amortised; the common `acq_open_pp_init` is its complement, not the same fact.
- `beitragsverrechnung` (BU, carried): the build had it as the share of the surplus set against the premium. It is the premium payable as a share of the gross premium, one less that share.
- `kapitalwahl` (FRV, carried): whether the capital option is taken, a split of the report; not whether it is "shown".
- `beitragssumme` (Riester, carried): the sum fixed at conclusion; "own contributions" was not in the notes.
- `fund_switches_used_init` (FRV, B11): the free switches used in the running year, not to date.
- `guarantee_fee_ann` (FRV, T6 and K7): a rate of the account value in a variable annuity or a guarantee fund; not tied to `guar_level`.
- `index_month` (Index, A1 and B3) and `av_min_pp_init` (Index, B7): see the findings below, and the shadow account of the minimum surrender value in place of "the minimum account value".
- `annuity_start_offset_m` and `commute_guar_share` (Sofort, B10 and V2): months beyond the deferment years; the share of the guaranteed annuities that is called in the month `wd_m`, not one that "can be" commuted.
- `prognosis_m` and `care_benefit_scale_id` (BU, G8 and Z4): 0 is the lasting disability; the scale gives a share of the insured annuity per care level and is no rider annuity in euros.
- `dementia_rider_annuity`, `sv_at_paid_up_init`, `res_death_pp_init` and `death_topup_pp_init` (Pflege, T6, R10, T7 and B8): the rider stands beside the trigger and does not need it; the surrender value at the conversion is the base of the death benefit from then on; the two last belong to the account tariff `konto_einmalbeitrag` alone.
- `schedule_change_m` and `convert_m` (RLV, V9 and V6): the change of the repayment plan; the exchange into a capital-forming insurance, an exit that is no lapse.
- `claims_advance` (RLV): the partial benefits on a severe illness, an accident injury and long-term care beside the advance on a terminal illness.
- `rating_factor` (common): a factor on the gross premium in BU, on the mortality rate in RLV; named under the columns with two meanings.

*The sample per product* (rows held against the source; rows whose reason, conditions or `meaning` were rewritten, sharpening included; of these wrong before):

| Product | Rows of the class held | Rewritten | Wrong before |
|---|---|---|---|
| KLV | 4, and 18 common rows of its catalogue | 7 common rows | none |
| Basis | 16 | 10 | none |
| Riester | 24 | 11 | `beitragssumme` |
| RV | 9, and its 14 carried common rows | 4 | `alpha_amort_pp_init`, `av_spread_diff_pp_init` |
| FRV | 12 | 7 | `kapitalwahl`, `fund_switches_used_init`, `subsidy_pp_ann` |
| Index | 20 | 10 | `elect_step`, `index_month`, `av_min_pp_init` |
| Sofort | 7, and 6 common rows of its catalogue | 6 | `no_realisation`, `commute_guar_share` |
| RLV | 20 | 10 | none |
| BU | 34, and its 10 carried common rows | 13 | `beitragsverrechnung`, `care_benefit_scale_id` |
| Pflege | 29 | 14 | `death_benefit_pct`, `annuity_locked_init`, `dementia_rider_annuity`, `res_death_pp_init`, `death_topup_pp_init` |

Fifteen common rows were rewritten in all, the seven of KLV's catalogue among them. Where the first rows of a product showed an error, every row of its class was held; in the end that was every product.

*Findings on bounds, lists and neutral values* (nothing was changed; the commit that first computes the column has to decide):

- `index_month` (Index): the catalogue gives the neutral value 1 as "the policy year". As a calendar month, 1 says that only for a contract issued in January; the row now reads 1 as "the index year runs with the policy year". Whether 2 to 12 count calendar months or months of the policy year the catalogue does not say.
- `death_benefit_pct` (Pflege): the neutral value is 0, and the model refunds the premiums in full where `beitragsrueckgewaehr` is `True`. So 0 has to mean "not used: the switch decides", not a refund of nothing.
- `beitragsverrechnung` (BU): a number from 0 without an upper bound; by its meaning it is at most 1.
- `teilkapital_share` (Riester) and `buz_prem_share` (Basis): numbers 0 to 1; the statute caps the first at 0.30, the rule for the rider keeps the second below 0.50.
- `benefit_pct_pg1` to `benefit_pct_pg5` (Pflege): the catalogue wants them not falling with the grade; the conditions say so, the check does not.
- `successor_switch_m` (Riester): the catalogue gives "from 2027 on"; a policy month has no such bound.
- `fund_switches_used_init` (FRV): a count within a year, where the other `…_init` counts run to date.
- `guarantee_form` and the other lists of a class's own columns: as the catalogues give them.

*Still open after the review:*

- `surplus_payout` (BU) and the rule of `transition_annuity_m` (RV), of `care_uplift_pct` (Sofort) and of `successor_switch_m` (Riester): the catalogue names them and no more.
- Whether `av_pp_init` holds `av_prem_ytd_pp_init` (Index); which opening value `manual_adj_pp_init` corrects; whether `prem_employer_share` also splits the running premium.
- The common columns no product reads and whose row names no catalogue entry: their reasons and conditions are still the build's reading.
- The docstrings of the zero cells of `subsidy_withheld`, `av_guard`, `claims_advance` and the other result columns set right here keep the older wording.

**The check**

- **Wider than the schema** in two places: the values between −1 and 0 of `benefit_pct_pg1` to `benefit_pct_pg5`, and any text for a date (`trigger_law_version`, `issue_date`); a `text` column accepts any text (`occ_code_raw`, the keys of a product's own tables, which only the lookup refuses).
- **The descriptions of the columns the tables carried before** (decision 45) are a first form with generous bounds.
- **Narrower than the schema where a cell reads:** a read cell that guards a formula accepts fewer values than the schema's list (section A2, "Where the schema's lists and the read cells lie apart"); a value of the list outside the cell's set passes the check and raises in the cell.
- **Not tried:** a text field with a comma, a quote or a line break in a model point table.
- **`schema_neutral.csv` is read by no cell**; the tests of the second run are its reader. It does not name the new columns of a class, whose neutral value stands in the product's `schema_columns.csv`.

**Rounding and conversion** (section A1)

- **A value that is no multiple of 12 is accepted and computed as its whole years**; the year begun gets its computation later. A schema point can state such a value.
- **Riester's `pup_m`:** the rule to convert back counts from the valuation date and, with a `duration_m_init` that is no multiple of 12, can give the projection year before the one the month lies in; `(pup_m - 1) // 12 - duration_init()` would count from the frame's start. Built as the schema states it.
- **`zuzahlung_end_m` of Basis:** rounding down drops a *Zuzahlung* the column covers; rounding up would pay it. Built as instructed.
- **Month 1 in FRV:** `pup_m`, `topup_m` and `wd_m` = 1 are computed as never, since FRV's formulas spend the frame month 0 as the sentinel.
- **`premium_mth` of Pflege** stays in euros a month for as long as the conversion has to return bit for bit.

**Reads and cells**

- **Reads in formulas:** Basis and RV read most columns in their formulas, BU's `prem_gross_level_pp()` reads `prem_current_pp`; these reads go through no core cell (decisions 4, 25, 47).
- **Plain read cells of common columns that still stand in a product** (decision 47).
- **BU's frames keep their overrides** (decision 19), which differ from the core's cells in a literal 0.
- **The core's `ret_age()`** is called by no cell of RV and Sofort, whose tables carry the column since stage A2.
- **The core quota counts the zero cells** of the new result columns (decision 64): it rose with cells that compute nothing.

**The result columns**

- **Sign and timing** of the 97 new columns are not set. Accepted by the owner (2026-11-25): the commit that first computes a column sets its sign and its timing.
- **Balances and counts in a cash flow frame:** `res_tariff`, `zzr`, `res_claim`, `res_guar`, `res_active`, `av_conv`, `av_guard`, `guar_value`, the two annuities per policy of FRV, `pols_paid_up` and `pols_pending` stand in `result_cf()`, where the notes of Basis keep the *Deckungskapital* out on purpose. The annual frames sum every new column as a flow, and `result_cf_counts()` does not know the two counts (decision 73). Accepted by the owner as built (2026-11-25).
- **`claims_survivor` of Basis** is to change its meaning by the schema; not touched.
- **Existing columns under another name than the schema's common one:** `annuity_payments` (RV, Sofort), `withdrawals` (FRV), `claims_transfer` (Riester), and the counts `pols_annuity`, `pols_annuity_pay`, `pols_actv`, `pols_act`.

**The schema points** (section A5)

- **They are no tariff examples:** the values fit neither one another nor the tariff.
- **Columns without a value that is not neutral on any schema point:** `surplus_use_payout` (KLV, RLV, Pflege), `surplus_use` (Index, Sofort), `death_benefit_form` (Sofort, BU), `claim_status` (RLV), each because the list of the class holds one value; and `issue_year` (FRV, Index, RLV, BU, Pflege), `prem_form` (KLV) and `prem_freq` (Sofort), which tests hold to another column (decision 78).
- **A commit that first computes a column** has to move it to `CARRIED_COLUMNS`, set the schema points that carry a value in it right, rewrite their rows in the notes, set the row of the column in this report right, and expect `tests/test_schema_second_run.py` to fail until it has.

**Documents and figures**

- **`product-spec.md` and `sources.md`** of the products were searched for the old column names and not reviewed beyond that; their hits speak of a quantity or a cell (`prem_term`, `policy_term`, `pup_year`, `guar_years × ann_freq`).
- **Sentences on an earlier change that count the points of that time** were left (decision 88).
- **The measured figures of the documents are those of before the branch point:** the mutant counts M and M_core (counted again where a cell was added, never measured), the forecasts, wall times and the core quotas as percentages in `README.md`, `docs/roadmap.md` and `docs/performance.md`. Every run now has ten points more per product and wider tables; nothing was measured (departure 3), and the measuring tool stands unchanged.
- **The runner and its test keep their names** `run_baseline.py` and `test_baseline.py` (decision A0-3).
- **The comparison tool** has not met a commit that changes `uv.lock`.

**Questions to the owner**

1. **Do the remarks on results that stand as a record stay?** The list above says what stands where. The alternative is to strike the telling of results from `docs/core.md`, `docs/roadmap.md`, `docs/performance.md` and the product documents as well. *Answered (owner, 2026-11-25): they stay.*
2. **`ret_age` and `deferment_period_m` in RV and Sofort.** Both stand in the tables and state one fact; the model reads the period. Which of the two leads, and does the other stay? The name `deferment_period_m` and its group are settings of the principal and await the owner's word. *Answered (owner, 2026-11-25): `deferment_period_m` leads in RV and Sofort; name and group stay; `ret_age` stays beside it as the derived column.*
3. **The open decisions of the schema** stand as the schema left them: whether the columns of the index participation become common (they are of the class in Index and FRV); whether the annuity phase is computed in every annuity class; `layer` in place of a flag of direct insurance; when the existing columns that double a common one are replaced, product by product; one list of generations for all classes; whether existing result columns take the common names.
4. **The meanings and conditions the build read off names** (lists above): who confirms them, and against which source? *Answered (owner, 2026-11-25): researched against the catalogues of the classes; the outcome stands in "The review against the catalogues".*
5. **Balances and counts in `result_cf()`**, and the sign and timing of the new result columns. *Answered (owner, 2026-11-25): accepted as built; sign and timing are set by the commit that first computes a column.*
6. **A column and a cell of one name** (`annuity_guar_pp`, `birth_year`, `prem_gross_level_pp`, `cover_end_age`): rename the cell, or read the column in it? *Answered (owner, 2026-11-25): to be joined. Built, column by column ("The columns joined with the cells of their name"): `birth_year` and `prem_gross_level_pp` are read in the cell of their name; the cells named `cover_end_age` and `annuity_guar_pp` were renamed.*
7. **Riester's `pup_m` and Basis' `zuzahlung_end_m`:** keep the rules to convert back as the schema states them, or take the variants named above?
8. **`premium_mth` of Pflege:** does it stay a column of the class in euros a month for good?
9. **One `change_m` for every agreed change** of a contract: two changes at different dates cannot be stated.
10. **Keys as lists:** is a value list enough for a key column until a formula reads it, or is a table with further columns wanted now?
11. **The measured figures:** when is measuring taken up again, and are the figures of the documents to be marked as stale until then?

## The stages

The record of each stage, as it was written at the end of its session: what was built, where the schema and the code lie apart, what was open then and what the next stage was told. The decisions stand in "Decisions of the build", the stand of the open points in "What stays open".

### A0

Built; what stays open stands at the end of this section.

**What is built**

- **The stored results are gone.** The folder `baseline/` with the ten `result_cf.csv` files is removed. `tests/test_baseline.py` holds no table of hashes, point counts and check lists any more: it runs every product, expects every check true and as many points as the model point table has rows, and reads the file the run wrote back to the hash the same run printed. `tests/test_table_probe.py` compares each probe with a run of the products as shipped in the same session. `tests/test_runner.py` compares the files its modes write with each other, and for every product the file of the modelx engine with that of the export engine. `tests/test_tables.py` lost the row counts it read from the baseline files, the comparison of two baselines of KLV at two commits, and the keys of Pflege's former baseline.
- **`tools/baseline_deviations.py` and its tests are removed.**
- **The runner writes only where it is told to.** `tools/run_baseline.py --write` without `--out` is a usage error, for a product name as for a path. Its output lines are unchanged, the line `sha256:` included.
- **The measuring tool** `tools/measure_marginal.py` lost the comparison of the shipped points with the stored file, and nothing else: it still compares replicas with their originals.
- **The comparison tool** is `tools/compare_parent.py` (described in `README.md`, "Layout", and in its docstring). `uv run python tools/compare_parent.py` compares the working tree with `HEAD`, `--against HEAD~1` with the parent after a commit; product names restrict it. Per product it prints `hash equal`, `values equal` (the hashes differ, every value of the commit stands unchanged in the working tree, which has new columns or points) or `DIFFERENT` (with point, column, `t` and the largest relative deviation), and `FAILED` where no comparison could be made. `tests/test_compare_parent.py` covers the three outcomes.
- **The rules.** `docs/core.md`, "Commit trailers", and `README.md`, "Rules for the history", describe departures 2 and 4; `Fixes:` stays.

**Decisions of the build:** numbers A0-1 to A0-6 in "Decisions of the build", the one list of all stages.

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

**Decisions of the build:** numbers 1 to 29 in "Decisions of the build", the one list of all stages.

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

**Decisions of the build:** numbers 30 to 50 in "Decisions of the build", the one list of all stages.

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

**Decisions of the build:** numbers 51 to 62 in "Decisions of the build", the one list of all stages.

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

**Decisions of the build:** numbers 63 to 74 in "Decisions of the build", the one list of all stages.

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

**Decisions of the build:** numbers 75 to 86 in "Decisions of the build", the one list of all stages.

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

### A6

Built: the review of the documents and this closing report. No formula, no cell, no table and no value of a model was changed; the stage changes documents, the docstrings of the models and one test file.

**What is built**

- **The review of the documents.** `README.md`, `docs/core.md`, `docs/roadmap.md` and, per product, `technical-notes.md`, `model.md` and `UPSTREAM.md` were searched for the 52 old column names of the renaming table and for sentences that count columns, points, input files or the columns of a frame. One commit per product and one per document under `docs/` and for `README.md`; one commit for the docstrings of the ten models.
- **Old column names.** No document gives an old name as a column of a table any more. Where a document named a derived cell as if it were the value of a point or an input (`bfz_year = 10` on a point, "carries `pup_year` on the model point", a switch `bfs_year`), it now names the column, or the column and the cell. Each `technical-notes.md` of a product with such cells says, in the paragraph behind "Model point attributes", which names are cells and which columns they are derived from: KLV `duration_init`, `policy_term`, `prem_term`, `bfz_year`; Basis `duration_init`, `zuzahlung_end_dur`, `guarantee_period_y`; Riester `duration_init`, `bfs_year`, `rentengarantie_years`; RV `duration_init`, `prem_term_y`, `aufschub_y`, `rgz_years`, `pup_year`; FRV `prem_term_y`, `pup_month`, `topup_month`, `wd_month`; Index `duration_init`, `prem_term_y`; Sofort `defer_mths`, `guar_years`, `ann_freq`, `annuity_inst_pp_init`; RLV `duration_init`, `policy_term`, `prem_term`; BU `beitragsdyn_rate`. Pflege has none. `docs/core.md` named them as cells already; its table of the renames of phase 3 says which of its new names the schema build renamed again. `UPSTREAM.md` of BU gave "the model point carrying no `duration_init`" as the reason of BU's frames from `t = 0`; it gives the reason of the docstrings now, the count from the valuation month.
- **Sentences that count.** The table of the input files and the table of the inputs name the columns a model point table has now and the points it holds, the tariff's and the schema points; a sentence on the points of the tariff says "of the tariff"; a sentence on the columns of `result_cf()` names the result columns of the schema build behind them; the sentence on the input CSVs names the three schema files beside them. `model.md` of Pflege counted nine input CSVs and the docstring of Basis' `Data` seven; both have eight.
- **The docstrings of the models** name the schema files beside the input CSVs they count.
- **`README.md`** gives the tests about ten minutes, names the closing report in "Layout" and has a paragraph on the schema build in "Status". **`docs/core.md`** marks "Measuring rules" as suspended on this branch and points from "The schema of the model points" to the table of the columns here.
- **This report:** the table of the columns, the table of the result columns, the departures from the schema, the decisions of all stages in one list and what stays open in one section. `tests/test_vorbau_report.py` holds the two tables to the schema files and to the files the products write.
- **Every document edit keeps the number of lines** of `technical-notes.md`, `model.md` and `docs/core.md`, so no line reference of an override reason moved.

**The counts of the closing report**

| | Rows |
|---|---|
| Common columns | 201 |
| Columns of a class | KLV 4, Basis 16, Riester 24, RV 9, FRV 12, Index 20, Sofort 7, RLV 20, BU 34, Pflege 29: 175 |
| Columns in all | 376 |
| Result columns | KLV 14, Basis 18, Riester 25, RV 20, FRV 33, Index 17, Sofort 16, RLV 17, BU 27, Pflege 22: 209, of them 97 new |

The decisions of this stage are numbers 87 to 99 in "Decisions of the build"; what the stage leaves open stands in "What stays open".

### After A6: the columns joined with the cells of their name

Built after the owner's answer to question 6 (2026-11-25): a column and a cell of one name are joined, one commit per column. The rule of the session's principal: as a rule the column acts, the cell of the name giving what the column states where that is not neutral and its former formula otherwise, the read of a common column in the core; where column and cell are not one kind of quantity, or a value in the column would contradict what other formulas compute from another column, the cell is renamed and the name means the column alone. The points the tables had, and every schema point that carries the neutral or the derived value in the column, are computed as before.

| Column | What was built | Read in | Not read in | Schema points set right |
|---|---|---|---|---|
| `birth_year` | the core's `birth_year()` reads the column; the overrides of Basis, Riester and RV are gone; `mort_rate_table` hands the year to a generational table alone, and Riester's override of it is gone | Basis, Riester, RV (derived), Sofort (its override, as before) | KLV, FRV, Index, RLV, BU, Pflege: period tables | Basis 17, RV 17, Riester 16: the birth year of the point of descent |
| `prem_gross_level_pp` | the core's `prem_gross_level_pp()` reads the column, and the read cells of Index and Sofort are gone; the cells of KLV, RLV and BU are overrides that return the premium a point states and, where the column is 0, their former formula; KLV's `check_equivalence_resid` is zero for a stated premium | Index, Sofort (derived), KLV, RLV, BU (their overrides), Basis, RV (in their formulas, as before) | Riester, FRV, Pflege: other premium columns | KLV 18 and 24, RLV 18, BU 17: 0.0, the value of the point of descent |
| `cover_end_age` | RLV's cell `cover_end_age()`, the issue age plus the term, is `term_end_age()`; the name means the column alone | BU (its read cell, as before) | RLV, and the eight others | none |
| `annuity_guar_pp` | FRV's zero result cell `annuity_guar_pp(t)` is `annuity_rf_guar_pp(t)`, Sofort's cell of the guaranteed instalment `annuity_guar_pp(t)` is `annuity_guar_inst_pp(t)`; the result columns keep the label `annuity_guar_pp`; the name of a cell no longer meets the column | no product | all ten | none |

The decisions are numbers 100 to 117 in "Decisions of the build".

**What the session leaves.** Two of the four columns act; two are still read by no formula of the product whose cell was renamed, and each waits for a computation that is not built: `cover_end_age` in RLV for a cover that ends at a stated age (decision 113), `annuity_guar_pp` for an annuity a contract states in euros in place of the *Rentenfaktor* (decision 117). In Basis and Riester `issue_year` is read by no formula (decision 103). In the six products on a period table `birth_year`, and in Riester, FRV and Pflege `prem_gross_level_pp`, are read by no formula either, and the inherited core cell of the name gives what the point states.

## Phase B

Phase B builds the rules on the schema of phase A, block by block, each block in one or more commits. Each block writes its section here: what is built, where it decided by itself, what stays open. The rules of the repository hold with the six departures above; departure 5, which tests run before a commit, and departure 6, the run cache outside the repository, are the ones phase B adds.

### B0: the checks of phase B

Built once at the start of phase B, one commit per item:

- **`README.md`, "Quick start",** gives the time of the full suite in one process, measured on the first run of this phase, and the lines of the full suite in six processes and of the slim set.
- **Departure 5** stands above; `README.md`, "Rules for the history", and `docs/core.md`, "Commit trailers", point to it. Neither of them asked for `pytest` after every commit in so many words; each gets one sentence beside its rule on the comparison with the parent commit.
- **A full run at the starting point** was green, in six processes, one test file each, and in one process. In a run in twelve processes, test by test, two tests of `tests/test_measure_marginal.py` failed (the tool called a measurement unreliable); the file alone passed, so the run counts as green (departure 5).

### Block 1: faster tests

Asked for (owner, 2026-11-25): split `tests/test_runner.py` so that no file decides the run when files are handed out one per process, and have the fixtures that run whole products, `runs` and `second_runs`, compute once per test session under `pytest-xdist` instead of once per worker. No test was changed, dropped or renamed; the ids that `pytest --collect-only -q` lists are the ones before, but for the file name. No model, no cell and no table was touched; the comparison with the parent commit was run before and after every commit, for all ten products.

**What is built**

- **The runner's tests in eight files** `tests/test_runner_<theme>.py`: `cli` (the command line: modes, output lines, exit statuses, usage errors, failures, the session fixture of the runner's runs on scratch copies of RLV), `cleanup` and `cleanup_products` (the per-contract cleanup on RLV and on every product), `export` and `export_products` (the parallel export on RLV and on every product), `cache` and `cache_products` (the transform cache on RLV and on every product), `engines` (the modelx engine against the export engine on every product). What several of them use stands in `tests/helpers.py`: the product they run on and its number of points (`RUNNER_PRODUCT`, `RUNNER_FOLDER`, `RUNNER_POINTS`, imported under their old names `PRODUCT`, `FOLDER`, `N_POINTS`), the run with the collector off (`run_without_garbage_collection`) and the two export helpers (`exported_sources`, `counting_export`). The runner's docstrings name the files that hold the checks they cite.
- **`helpers.once_per_session(tmp_path_factory, name, compute)`.** Without `pytest-xdist` it calls `compute` on a fresh folder `tmp_path_factory.mktemp(name)`, as the fixtures did. Under `pytest-xdist` (the environment names a worker in `PYTEST_XDIST_WORKER`) the workers share the folder that holds their own base folders: the first worker to take the lock `<name>.lock` there (`fcntl.flock`) computes in the folder `<name>` beside it and pickles the result to `<name>.pickle`; the others wait on the lock and read the pickle. A computation that raises leaves no pickle, and the next worker computes anew. `runs` (`tests/conftest.py`, name `written`) and `second_runs` (`tests/test_schema_second_run.py`, name `second`) compute through it; `tests/test_once_per_session.py` holds it to both modes, to a computation that raises and to four processes at the same time.
- **The slim set** is unchanged: its `--ignore-glob='tests/test_runner*.py'` covers the eight files, and `tests/test_once_per_session.py`, which runs no product, is part of it.

**How a later test uses it.** This block builds no form of the core, so `docs/core.md` gets no section. A test of a rule that needs the results of the products as shipped takes the session fixture `runs`, `{product: (exit status, output, stderr, written file)}`, and compares with it, never with a stored number. A new fixture that runs whole products computes through `once_per_session` under a name no other fixture uses, returns a result that pickles, with its paths inside the folder it is given, and stands in a file of its own that the same commit adds to the `--ignore` list of the slim set in `README.md`.

**Decisions**

1. *The files follow the fixtures.* The tests of the runner's session fixture of runs stay in one file, `cli`, and those of the fixture of the two engines in another, `engines`, so that the files handed out one per process compute each fixture once; the tests parametrized over the ten products have files of their own, so that no file holds two of the long loops.
2. *The constants keep their names in the tests.* Since no test may change, the constants moved to `tests/helpers.py` under names that say what they are for and are imported under the names the tests read.
3. *The two named fixtures alone.* The block names `runs` and `second_runs`; the other session or module fixtures that run products or tools (the runner's runs and the runs of the two engines in the runner's files, `changed_runs` of `tests/test_schema_columns_read.py`, `shipped` of `tests/test_table_probe.py`, the fixtures of `tests/test_measure_marginal.py` and `tests/test_compare_parent.py`) compute as before, once per worker that runs one of their tests.
4. *The shared folder and the lock.* The folder is the parent of a worker's base folder, the one `pytest-xdist` creates for the session; the lock is `fcntl.flock`, of the standard library and released by the system when its process ends, and the result is pickled. `fcntl` exists on POSIX systems only; the repository runs on Linux. No dependency was added; `pyproject.toml` and `uv.lock` are unchanged.
5. *`second_runs` keeps its module scope.* Without `pytest-xdist` it behaves as before; under it a worker that sets the fixture up again reads the pickle.
6. *The full suite ran at the end of the block,* in one process, in six processes one file each and in twelve processes test by test, before this report; before the commits of the split and of the shared computation the comparison with the parent commit and the test files they touch ran (the owner's decision, run the full suite once at the end).

**What stays open**

- The fixtures of decision 3 can compute through `once_per_session` as well; under `--dist load` a worker running one of their tests computes them again.
- In the run in twelve processes at the starting point, `tests/test_measure_marginal.py` failed twice and passed alone (B0); after the block it did not fail.

### Schema correction: the generations `1942` and `1967`

Asked for: the list `tariff_generation` of the core takes the values `1942` and `1967`, before `1987`, one commit per value, each with its documentation; no point carries them. Built: `1942`, then `1967`. No model, no cell, no parameter and no table was touched, and no point; the comparison with the parent commit was run before and after each commit, for all ten products.

**What is built**

- **`core/Core/Data/schema_values.csv`** has the rows `tariff_generation,1942` and `tariff_generation,1967` first in the list, in that order, before `1987`. The check accepts both values in every product (`tests/test_schema_refusal.py`, every value of every list); every point still carries the neutral value of its class, and no schema point changed.
- **The documentation:** the row of `tariff_generation` in "The common columns" above, which `tests/test_vorbau_report.py` holds to the file; the row of the column in the table of the model point attributes of each of the ten `technical-notes.md`; and in `docs/core.md`, "The schema of the model points", the paragraph "The list of the generations".
- **Tests** in `tests/test_core_model_points.py`, of the slim set: `1942` and `1967` are accepted, `1941`, `1966` and `1968` refused, and the list stands in ascending order from `1942`.

**How a later rule uses it.** `docs/core.md`, "The list of the generations": the column has no read cell yet, and the rule that first reads it adds the core cell `tariff_generation()` and moves the column into `CARRIED_COLUMNS`; no parameter file is keyed by the generation, and a rule that gives `1942` or `1967` its meaning writes its row in a table of its own.

**Decisions**

1. *The provenance of the rows.* The schema handed to the build names neither `1942` nor `1967`; each row names the correction of phase B as its source, in the words of the list's other rows.
2. *No meaning and no condition.* The task names no meaning of either value; the row of the report keeps its reason and its conditions, and no class is said to give `1942` or `1967` a meaning of its own.
3. *`UPSTREAM.md` stays.* The rows of the ten `technical-notes.md` there say that the attribute table lists each common column "with its range" and name no value of the list, so no row changed.
4. *The build report in the commit of the value.* One commit per value, with all of its documentation, this section included; the commit of `1967` wrote it forward.
5. *The checks.* Each commit touches `core/`, `tests/` and every product folder; the full suite ran once before it, in six processes, one test file each, which holds the slim set, the run set and the core quota (the owner's decision, run the full suite once at the end).
6. *The refused neighbours of `1967`.* The test of `1942` refuses the year below it, which lies outside the list; `1967` has a neighbour in the list on either side, so its test refuses the years on both sides, `1966` and `1968`, which lie in no generation.

**What stays open**

- What `1942` and `1967` select in a class. The schema lets a value without a meaning of its own in a class compute like the next older generation; `1942` has none older, so a rule that reads the column has to say what a class without a meaning computes at `1942`, and with it at `1967`, whose next older generation is `1942`.
- The schema calls the oldest generations inadmissible for Basis; the shared list accepts them there, `1942` and `1967` too, since the check limits a column for itself.

### Block 2: tariff and generation as keys of the parameters

Asked for: a scalar parameter can carry a value of its own per tariff (`tariff_id`) and per generation (`tariff_generation`), as a continuation of the layers of the parameter files, the value of the tariff type holding where none stands; `param("<name>")` stays the one read, with the name as a literal; read cells of the two keys in the core; the tables of a product keyed by the year of issue or the policy year can carry rows of their own per generation; the documentation says how a rule enters a value. Only the form is built: no product ships a value per tariff or generation or a row of a generation, no point and no parameter value changed, and the comparison with the parent commit was run before and after every commit, for every product the commit touched and for all ten after every commit of the core.

**What is built** (`docs/core.md`, "The parameter files", "Values per tariff and generation")

- **The read cells** `tariff_id()` and `tariff_generation()` in the core's `Projection`, each the model point's column as text.
- **The values per tariff and generation:** the optional file `param_keyed.csv` of a product, `tariff_id,tariff_generation,item,value,basis,provenance`, `-` for every tariff or every generation; read and checked in the core's `Data` by `param_keyed_path()`, `param_keyed_rows()` and `param_keyed()`, typed by `param_value()`, the typing `param_layers()` now shares; read for the point by the core's `Projection` cell `param(item)`: the row of the pair, of the tariff, of the generation, else `data.param(item)`.
- **Every `Projection` reads its parameters through `param("<item>")`:** the core's four parameter cells and every read of the ten products' `Projection` cells, where they read `data.param("<item>")`; `data.param` stays the read of `Data` and of the table factory, which take no point.
- **The usage scan** counts the new loader cells as such and reports an item of `param_keyed.csv` no reachable cell reads, a read of one without the point, and a keyed table choice naming no table of the factory; the tables a keyed choice names count as chosen.
- **The rows of a table per generation:** a table file may carry the column `tariff_generation`, `-` on a row of every generation; the core's `Data` reads it in `table_rows()`, checks it in `table_generations()` and builds a generation's table in `table_dict_of()`; the core's `Projection` picks a lookup's generation in `table_generation()`. Each listed table's loader reads the rows of every generation, and its `Data` gains `<table>_generations()` and `<table>_dict_of(generation)`; every lookup of it reads the latter at the point's generation: the core's lapse table and *Höchstrechnungszins* bands; KLV's `deckrv_table` and `surplus_rate_table`; FRV's `fund_scenario_table`; Pflege's `surrender_table`; RLV's `benefit_schedule` and `nvg_schedule`; Basis' `behaviour_table`; Index' `surplus_rate_table`, `election_table`, `index_return_table` and `index_param_table`; and the lapse table's other columns in KLV (`stornoabzug_rate`) and Riester (`transfer_rate`).
- **Tests** in `tests/test_core_keys.py` (the read cells, the keyed file on every product and broken on RLV, a row acting on a cell of RLV, the rows of a generation in RLV's lapse table and Sofort's bands, every lookup of a listed table) and `tests/test_core_param_usage.py` (the scan's new problems), both of the slim set; `CORE_CELLS` in `tests/test_core.py` lists the new core cells.

**How a later rule uses it.** `docs/core.md`, "Values per tariff and generation", "How a rule enters a value for a tariff or a generation": a scalar parameter is a row of `param_keyed.csv`, a table row a row of the generation in a listed table, no cell changes; the commit that writes the first such row of a product moves `tariff_id` and `tariff_generation` (for table rows `tariff_generation` alone) into `CARRIED_COLUMNS` of that product and sets the schema points right, and names a new or changed file in the product's `UPSTREAM.md`.

**Decisions**

1. *One file for both keys.* The values per tariff and generation stand in one file with two key columns and `-` for every tariff or generation, not in a file per key: a value of a tariff in one generation is a row of the pair.
2. *No order between a tariff and a generation.* The row of the pair holds before the row of the tariff and the row of the generation; an item with a row of a tariff and a row of a generation and none of their pair is refused, so that no point is left to an order between the two.
3. *A keyed value replaces a value.* An item of `param_keyed.csv` stands in the tariff-type or the tariff file; the core lock holds as for the tariff file, so an item of the core file or the table parameter file gets no row, and neither does an item of a cost table, which is no item of the layers.
4. *The `Projection` cell has the name `param`.* The read for the point is the cell `param` of the core's `Projection`, so that a rule's read is the literal `param("<item>")` the task names in every space; the Data cell of that name stays the read of the tariff type.
5. *The keys are read only where a row asks for them.* `param` reads `tariff_id()` and `tariff_generation()` only for an item with rows in `param_keyed.csv`, and a lookup reads `tariff_generation()` only for a table with rows of a generation of its own. No formula reads either column on a shipped point, so `CARRIED_COLUMNS` and the schema points stay as they were.
6. *The keys as text.* Both read cells give text, the generation turned from the number of the typed read, since the keys of the files and tables are texts.
7. *A generation's row replaces a row and adds no key.* A row of a generation replaces the row of every generation with its key; a key that only a generation has is refused. So every cell built from the rows of every generation, a table's last key, a scenario's range of years, the bands of a statute, holds for every generation without a variant per generation.
8. *Which tables.* The tables whose lookup reads the year of issue or the policy year: the listed ones, Index' tables keyed by its 0-based `t` among them, since Index counts `t` from issue and reads them at the policy year less one, and FRV's fund scenario and KLV's surplus rates, though they are scenario paths, since they are keyed by the policy year. Not listed: the tables keyed by the projection year from the valuation date (Basis' `surplus_table`, Riester's `surplus_scenario`, `income_schedule` and `zulage_schedule`), by the calendar year (RV's `decl_rate_table`), by the claim year (BU's `claim_duration_table`), by age, sex or an id.
9. *The column of the generation is optional.* No shipped table carries it; a rule adds it, `-` on every row a file has, with its first row of a generation.
10. *A table choice can be keyed.* An item `<role>_table` may have rows in `param_keyed.csv`, a table name as value; the scan counts the items of every table so named as read.
11. *The pinned counts.* `param()` and `table_generation()` are core cells every product executes (Basis `table_generation()` since its `behaviour_table`), so the executed and core counts `tests/test_core_quota.py` pins rose by one each, in the commits that added the cells; the new core cells hold no operator the counting command of the mutants counts, and the counts of `tools/measure_marginal.py` stay.
12. *Two tests look for the new read.* `tests/test_core_literals.py` (Pflege's guards) and `tests/test_tables.py` (RLV's role cell, BU's best estimate, Pflege's old items) look in a cell's source for `param("…")`, where they looked for `data.param("…")`.
13. *The checks* (the owner's decision, the full suite once at the end): before and after every commit the comparison with the parent commit; before a commit the test files it touches, and the core quota where a commit added a core cell a product executes; the full suite in six processes, one test file each, at the start of the block and at its end.

**A red full run and its repair**

- At the end of the block, `tests/test_measure_marginal.py::test_mutant_cache_of_bu_drops_the_two_entries_of_one_core_cell` failed, also with its file alone. Caused by `7ac8be413044099cfa034d7521d741dd0f8f2d5a` (the cell `param` of the core's `Projection`): `mutant_cache` of `tools/measure_marginal.py` found the pieces of a cell by its name alone, and the name `param` then stood in four pieces, two of them pieces of `Data`. Repaired by `a75893b331870909b0052e0643126826acfee5bf`, which tells the cells of one name apart by the code of their function in the piece.

**What stays open**

- `tools/params.py` lists the value of the tariff type of an item and not its values per tariff and generation.
- A cost table keyed by `cost_group` (Basis, FRV, RV) carries no rows per tariff or generation; its group is the key a point chooses.
- The rows of a table per tariff (`tariff_id`) are not built; the task asks for rows per generation.
- A table keyed by the projection year or the calendar year has no rows per generation (decision 8); a generation's key that no row of every generation has is refused (decision 7).
- What `1942`, `1967` and every other generation select in a class stays with the rule that gives it a meaning (above, "Schema correction"); the form gives it no value.

### Block 3: time in months

Asked for: the policy year begun. The core counted in `duration_m_init // 12` and `policy_term_m // 12`; a point whose elapsed months are no multiple of 12 opens its frame in the right month, and so do a policy term and a premium term that are no whole number of years, the main premium due date (`main_due_month`) and the distance between the technical start and the contract date (`contract_date_offset_m`) on the month grid; for multiples of 12 and the neutral values every number stays as it was; where a product has a clock of its own, what stays open is written down. Only the form is built: no rule, no tariff and no parameter value; no point, no table and no parameter file changed, and the comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The time axis", "The policy year begun")

- **The frame opens in the valuation month:** `t_start() = duration_m_init() - clock_offset_mth()`, where it was `12 k_start()`; FRV, Pflege and Sofort, whose override was `duration_m_init()`, derive it.
- **The frame ends in the month of the policy term:** `proj_len()` adds `horizon_rest_mth()`, `policy_term_m() % 12`; Basis, BU, FRV, Index, RV, Pflege and Riester, whose horizon is an age, override it with 0.
- **The premium term in months:** `prem_term()` is checked in months, `12 <= prem_term_m() <= policy_term_m()`, and `in_prem_term(t) = duration_mth(t) < prem_term_m()` is the term on the month grid.
- **The last month of a policy year** is `is_anniv(t) = duration_mth(t) % 12 == 11`, where it was `t % 12 == 11`.
- **New business** is `is_new_business() = duration_m_init() == 0`; the core's `comm_init` and the tests of new business of Basis (`prem_due`, `expenses_acq`), Index (`exp_acq_pp`), KLV (`expenses_pp`), Riester (`expenses_acq`, `comm_renew`) and RLV (`expenses_acq`, `comm_init`) read it, where they compared `duration_init()` with 0.
- **The dates of the contract:** `issue_month()`, `calendar_month(t)`, `main_due_month()`, `is_main_due(t)`, `contract_date_offset_m()` and `contract_duration_mth(t)`, which no formula reads yet.
- **Tests** in `tests/test_core_months.py`, of the slim set: every shipped point of every product opens at its valuation month, marks the last month of its policy years, is new business where no month has passed, has its main due date on the anniversary and its contract clock at its offset; scratch copies open a point of RLV and of Basis five months into a policy year, end a policy term and a premium term of RLV five months after an anniversary, refuse a premium term that runs past the policy term, leave Basis' frame where it was with a term of months, place the main due date of RLV in the month a point states, count RLV's contract clock from a contract date before the technical start, and pay no initial commission or acquisition expense on a point of KLV or Index five months in force. `CORE_CELLS` in `tests/test_core.py` lists the new cells and the overrides; the rows of the changed `Projection` files in the ten `UPSTREAM.md` name them.

**How a later rule uses it.** `docs/core.md`, "The policy year begun", "How a rule uses the form": a rule reads a cell of the form, `duration_mth(t) % 12` and `is_anniv(t)` for the month of a policy year, `is_new_business()` for what falls at conclusion, `proj_len()` and `horizon_rest_mth()` for the end of the policy term, `in_prem_term(t)` in a `prem_due`, `is_main_due(t)` for the main due date, `contract_duration_mth(t)` for a period from the conclusion; how a tariff treats a year begun is an item the rule writes into `param_tariff_type.csv`, or a row into `param_keyed.csv`, read through `param("<item>")`. The commit whose formula first evaluates `issue_month`, `main_due_month` or `contract_date_offset_m` in a product moves the column into `CARRIED_COLUMNS` and sets the schema points right.

**Decisions**

1. *One frame start for every clock.* `t_start()` is the elapsed months less the clock offset, the valuation month on any clock. Basis and Riester keep their offset of whole years, `12 duration_init`, so that their projection year stays the policy year; on a point in a year begun their frame then opens at `t_start()`, the months of the year begun, and their own year grid, which counts from `t = 0`, stays open. Moving their offset to `duration_m_init()`, as BU's, would make `t = 0` the valuation month and move their projection years off the policy years; that is a change of their annual machinery and was not built.
2. *The three overrides of `t_start` went.* They gave what the core's cell gives on the inception clock.
3. *The months of the policy term are a term with an override, not a switch.* `horizon_rest_mth()` defaults to the months of the policy term, which ends the horizon `horizon_age()` derives from; a product whose horizon is an age overrides it with 0, since a policy term stated on such a point (Basis' schema point 18 states 240 months) does not end its frame. Sofort's own `proj_len` reads neither.
4. *The whole years stay.* `duration_init()`, `policy_term()`, `prem_term()`, `prem_term_y()` and `proj_len_y()` stay the whole years, which the annual formulas count; the form changes no annual formula.
5. *The premium term keeps its lower bound of a year.* `prem_term()` is checked in months against the policy term in months, and a premium term below 12 months is refused as before, since the annual tariff of KLV and RLV counts at least one year; the message is the one `tests/test_core_projection.py` matches.
6. *No `prem_due` reads `in_prem_term`.* Which instalments a term begun collects, and what an annual payer pays for its months, is a rule.
7. *`is_anniv` on the policy months.* On BU's clock the month moved; BU's rates never reach 1, so its certainty branch, the one reader, never acts there.
8. *The calendar month from the month of issue.* `issue_month` places the policy anniversary in the calendar year (row of the column above), so `calendar_month(t)` counts from it and not from the valuation date; `is_main_due(t)` compares calendar months. Neither column is read by a formula, so `CARRIED_COLUMNS` and the schema points stay as they were.
9. *The sign of the contract date offset.* The schema says "months between the technical start and the contract date" and allows any whole number; the build counts from the technical start, so that above 0 the contract date follows it (a technical start set back) and `contract_duration_mth(t)` is the policy months less the offset.
10. *New business is a cell.* The task does not name it; it is built because a point a few months in force passed `duration_init() == 0` and would have paid the acquisition expense and the initial commission of KLV and Index a second time, and the core's own `comm_init` tested the same. The products' tests switched in one commit, also those that a test of `t == 0` already kept out of the frame (Basis, Riester, RLV), so that no test of new business on the completed years is left.
11. *`calendar_year(t)` stays.* It steps on the anniversary; counting it from `issue_month()` would make Basis, RV, Riester and Sofort read the column and move their schema points of the group persons, ages and dates, which state `issue_month` 7.
12. *The counts.* The pinned figures of `tests/test_core_quota.py` and the counts of the mutants in `tools/measure_marginal.py`, `tests/test_measure_marginal.py` and `README.md` follow the code in each commit that moved them (`docs/core.md`, "The core quota"); the figures come from `tools/core_quota.py` and the roadmap's counting command. Nothing was measured.
13. *The checks* (the owner's decision, the full suite once at the end): before and after every commit the comparison with the parent commit for all ten products; before a commit the test files it touches, with the core quota where executed cells moved and the tests of the counts where mutants moved; the full suite in six processes, one test file each, at the end of the block, before this report, green.

**What stays open** (`docs/core.md`, "The policy year begun", "What stays open where a product has its own clock")

- Basis and Riester: on a point in a year begun their year grid (`proj_year`, `prem_due`, the accounts, the annual frames) counts from `t = 0`, the anniversary before the frame; Basis' `check_net_cf` reads the frame from `t = 0`.
- Index, KLV and RV: their year-indexed balances and checks start at `12 k_start()`, before the frame of a point in a year begun.
- KLV and RLV: the tariff and the reserves count the policy term and the premium term in whole years, and the lapse closes from the last whole policy year on.
- Every `prem_due` drops the months of a premium term begun.
- `calendar_year(t)` steps on the anniversary where `issue_month` is not 1.
- `issue_month`, `main_due_month` and `contract_date_offset_m` are read by no formula; their rows above say "Carried by no product", and the commit of the first reader sets the row and the schema points right.
- `test_every_model_point_opens_at_the_valuation_date` holds the shipped points of five products to the anniversary.
- The product docstrings that give `is_anniv(t)` as `t % 12 == 11` (Basis, Index, KLV, RV, Riester) are true on their clocks and were left.

### Block 4: status and phases

Asked for: read cells in the core for `prem_status` and `claim_status`, and per month the questions a rule asks: does a premium flow in this month; is the contract paying, paid-up, deferred, paused, in arrears, waived; in which phase does it stand. With `paying`, `none` and the agreed way into the paid-up state of today, `pup_m`, every question gives what the formulas assume; the cells that decide the premium and the paid-up state today ask these questions afterwards. Only the form is built: no rule, no tariff and no parameter value; no parameter file and no tariff, rate or key table changed, and of the model point tables only the column `prem_status` of schema points, set to the value of the points they descend from where a product came to read the column. The comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The status and the phases")

- **The read cells** `prem_status()` and `claim_status()` in the core's `Projection`, each the column as text. BU and Pflege keep their `claim_status()`, the read checked against the states they compute, as an override; Basis overrides `prem_status()` with `paid_up` where its class column `paidup_at_init` is 1.
- **The premium state of a month,** `prem_status_mth(t)`: `paying` before the valuation month, the state of the valuation date from it on, a deferral and a pause running out after `deferral_m_left()` and `pause_m_left()` months, the read cells of the columns, and a paying contract turning paid-up from the hook `pup_start_mth()`, -1 in the core; KLV, RV, FRV and Riester override the hook with the month their conversion of `pup_m` counts from (`bfz_year`, `pup_year`, `pup_month`, `bfs_year`).
- **The questions:** `is_prem_paying`, `is_prem_paid_up`, `is_prem_deferred`, `is_prem_paused`, `is_prem_arrears`, `is_prem_waived` and `prem_flows`; BU and Pflege override `prem_flows`, their waiver acting on the lives in claim.
- **The phase of a month,** `claim_status_mth(t)`: the state of the valuation date, `none` turning `annuity` from the hook `payout_start_mth()`, the policy months at `ret_age`; RV and Sofort override the hook with their deferment period.
- **The cells that ask:** KLV's `is_paid_up` and `prem_pp`, RV's `paid_up` and `prem_pp`, FRV's `prem_charged_inst_pp`, Riester's eight contribution cells, Basis' cohorts, opening account, *Zillmerung*, premium and *Zuzahlung*, and the `prem_due` of Index, RLV, Sofort, BU and Pflege. `prem_status` moved into `CARRIED_COLUMNS` of every product but Sofort, and the schema points of the status group state the value of the point they descend from in it (Basis 20, BU 19, FRV 19, Index 19, KLV 20 and 24, RV 20, Pflege 20, Riester 19, RLV 20); the rows of `prem_status` in the nine `technical-notes.md` and in "The common columns" above say who reads it.
- **Tests** in `tests/test_core_phases.py`, of the slim set: the read cells on every shipped point; the questions answered by the state of the month on every shipped point; scratch states of RLV (a deferral and a pause that run out, arrears, a waiver and a paid-up state that hold, an agreed paid-up month in the hook, an in-force point that pays before its valuation month); the election of KLV, RV, FRV and Riester against their conversions; Basis' cohorts by the paid-up state; the premium that flows on every shipped point of Index, RLV, Sofort, BU and Pflege, the waived points in claim; scratch points of KLV and RLV deferred and of BU paid-up that pay no premium; the phase on every shipped point and its start where Basis, Riester, RV and Sofort start the annuity. `CORE_CELLS` in `tests/test_core.py` lists the new cells and the overrides; the rows of the changed files in the ten `UPSTREAM.md` name them.

**How a later rule uses it.** `docs/core.md`, "The status and the phases", "How a rule uses the form": a rule reads a question of the month, never the read cell or the column for the state of a month; the premium a state stops is stopped already, since every premium asks `prem_flows`; a rule that ends or starts a state changes `prem_status_mth`, the one cell the questions read; the month of an agreed election is the hook `pup_start_mth()`, what the paid-up contract insures is the rule's; a rate or share a transition needs is an item the rule writes into the product's `param_tariff_type.csv`, or a row into `param_keyed.csv`, read through `param("<item>")`; a phase is `claim_status_mth`. The commit whose formula first evaluates another column of the status in a product moves it into `CARRIED_COLUMNS` and sets the schema points right.

**Decisions**

1. *A question is one state.* The six questions are the six states the task names, `paying`, `paid_up`, `deferred`, `paused`, `arrears` and `waiver`, each the state of the month compared with one value; `complete` and `dormant` have no question of their own, a rule compares `prem_status_mth(t)` with them.
2. *Whether a premium flows is the state, not the due date.* `prem_flows(t)` is true in the state `paying` alone; when an instalment falls due (the frequency, the main due date, the premium term, the single premium at conclusion) stays the product's `prem_due`, and the premium term is no state, since five products carry no premium term in the column and the question would read it there.
3. *A single premium flows whatever the state.* The shipped points with a single premium state `complete`, the state after it; `prem_flows` does not stop a single premium, so that no product has to test the form before the question.
4. *The neutral hook computes no election.* The six products that do not read `pup_m` compute no *Beitragsfreistellung* today, so the core's `pup_start_mth()` is -1 and reads no column; the four that do override it with their own conversion, which rounds the month to a policy year (KLV, RV), a projection year (Riester) or keeps it (FRV), each as before.
5. *What runs out and what holds.* A deferral and a pause run out after the months their columns state, which is what the columns say; every other state holds over the frame, since its end (a reinstatement, the cure of arrears, the end of a waiver, the effect of a pause) is a rule.
6. *Before the valuation month the contract is as concluded.* A state of the valuation date has no start in the data; `prem_status_mth` gives `paying` before the valuation month, and only the agreed election turns it paid-up there, so that the tariffs struck at conclusion (BU's and Pflege's ledgers from inception, KLV's reserves) see the premiums they were struck on. The form held the state of the valuation date over every month at first; the commit that changed it came after Basis read the state, and Basis' opening cohorts ask the state of the valuation month, `t_start()`, since then.
7. *The waiver of BU and Pflege.* Their waiver acts on the lives in claim, in `pols_prem`, and ends with the claim; their points in claim state `waiver`. They override `prem_flows` so that the state lets the premium of the lives not waived flow; the core's question stops it in the state `waiver`.
8. *Where a product asks.* Where a product keeps the *Beitragsfreistellung* out of its `prem_due` (KLV, RV, Riester: "no end of the term"), the premium amount asks `prem_flows`; where `prem_due` is the one source of a zero for the premium (Index, RLV, Sofort, BU, Pflege), it asks there. KLV's `prem_pp` asks `prem_flows` where it asked `is_paid_up`: on an election that fails the minimum benefit the state is paid-up while KLV makes the election a surrender, and its whole cohort leaves in the election year, so no premium of a later year is collected either way.
9. *The phase from the age.* `payout_start_mth()` counts from `ret_age`, the common column of *Rentenbeginn*; RV and Sofort, which state a deferment period and read no `ret_age`, override it. Only `none` changes its phase; the task names the cells of the premium and the paid-up state as the readers, so no formula reads the phase.
10. *Basis keeps its class column.* `paidup_at_init` stays read, in Basis' `prem_status()`, which gives `paid_up` where it is 1 and the common column elsewhere; on every shipped point the two say the same.
11. *The counts.* The pinned figures of `tests/test_core_quota.py` and the counts of the mutants in `tools/measure_marginal.py`, `tests/test_measure_marginal.py` and `README.md` follow the code in each commit that moved them (`docs/core.md`, "The core quota"). Nothing was measured.
12. *The checks* (the owner's decision, the full suite once at the end): before and after every commit the comparison with the parent commit for all ten products; before a commit the test files it touches, with the run set and the core quota where a product came to read a column or executed cells moved, and the tests of the counts where mutants moved; the full suite in six processes, one test file each, at the end of the block, before this report, green. Twice the selection of `tests/test_measure_marginal.py` run right after the run set failed two of its tests and passed when run again alone (departure 5).

**What stays open** (`docs/core.md`, "The status and the phases", "What stays open")

- KLV and RV value a point paid-up at the valuation date without an election as a contract that pays no premium, not as a paid-up one: KLV's minimum benefit stands on `bfz_si_pp()`, 0 without an election, and RV's `pup_value_pp()` is 0; `paid_up_si_init` and `paid_up_annuity_pp_init` are read by no formula.
- A state of the valuation date has no past: `paid_up_m_init`, `pause_m_used_init` and the months a claim has run are not read by the state.
- FRV's `check_acq_charge_resid` counts the instalments to `pup_month()` alone, Basis' `bf_rate` runs in every state, and KLV's `lapse_rate` turns a failed election into a surrender by `bfz_year()`.
- `deferral_m_left`, `pause_m_left`, `pause_effect`, `reinstate_m`, `arrears_pp_init` and the other columns of the status group stay "Carried by no product": no shipped point is deferred, paused or in arrears, so no formula evaluates them.
- The products' own phases (`t_conv()`, `k_conv()`, `aufschub_y()`, Riester's `is_accum`) do not read `claim_status_mth`, and only `none` changes its phase in the form.
- Sofort does not read `prem_status`: its points are single premiums, whose question does not read the state.

### Block 5: calculation bases per purpose

Asked for: interest, mortality and costs can carry a set of their own for the premium, the reserve, the surrender value and the bonus; where none is set, the basis of today holds for all; the formulas read their bases through the purpose. Only the form is built: no rule, no tariff and no parameter value; no product ships a set, no point, no table and no parameter file changed. The comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The calculation bases per purpose")

- **The purposes and their sets:** `basis_purposes()` (`prem`, `res`, `surr`, `bonus`) and the optional file `param_basis.csv` of a product, `purpose,item,value,basis,provenance`, read and checked in the core's `Data` by `param_basis_path()`, `param_basis_rows()` and `param_basis_sets()`; an item is the interest `rechnungszins` or an item of the tariff-type or the tariff file.
- **The reads,** in the core's `Projection`: `basis_set(purpose)`, `param_basis(purpose, item)`, `int_rate(purpose)` and `mort_table_basis(purpose)`, each the set's value where it has one and the basis of today else.
- **The core's procedures take the purpose:** the discount factors, the first-order mortality on the purpose's table (`mort_rate_table_basis`, through `mort_rate_table_of`, which the best estimate's `mort_rate_table` reads too), the values of the equivalence and the zillmered charge with its hook `alpha_rate(purpose)`; the overrides of RLV, Sofort and Pflege and the `alpha_rate` of six products take it as well.
- **The formulas read their bases through the purpose:** every read of the contract's `rechnungszins()` and of a cost loading `load_*` or a first-order mortality load in a product's formula, and every call of a core procedure of a basis, names the purpose of the formula: the premium and its equivalence `prem`, the reserve and the account's guaranteed interest `res`, the surrender value and its floor `surr`, the surplus and what it buys `bonus`. KLV's constructions of the reserve take the purpose as an argument. The run.py of six products call the cells with the purpose.
- **The usage scan** counts a literal `param_basis("<purpose>", "<item>")` as a read and reports an item of a set no reachable cell reads and a table choice of a set the factory does not hold.
- **Tests** in `tests/test_core_bases.py`, of the slim set: the purposes; every purpose of every product without the file reads the basis of today on every shipped point; an unknown purpose raises; scratch copies give a purpose of RLV an interest, a table and a loading of its own, a table of the reserve and a *Zillmersatz* of the reserve to KLV, and an interest of the surrender value and of the bonus to KLV, each acting on its purpose alone; the loader refuses each broken file. `tests/test_core_param_usage.py` breaks the scan's new problems on a scratch copy of RLV. `CORE_CELLS` in `tests/test_core.py` lists the new cells; the tests that call the changed cells name a purpose; the rows of the changed files in the ten `UPSTREAM.md` name them.

**How a later rule uses it.** `docs/core.md`, "The calculation bases per purpose", "How a rule uses the form": a basis of its own for a purpose is a row of `products/<product>/param_basis.csv`, `purpose`, `item` (`rechnungszins`, a table choice `<role>_table`, a load `<decrement>_load_first`, a loading `load_*`), `value`, `basis`, `provenance`, and no cell changes; a formula reads its bases through its purpose, `int_rate("<purpose>")`, `param_basis("<purpose>", "<item>")` or a core procedure at its purpose, and a formula of several purposes takes the purpose as an argument. A new file `param_basis.csv` is a row `added:` in the product's `UPSTREAM.md`; no column of the model point is read, so `CARRIED_COLUMNS` and the schema points stay.

**Decisions**

1. *One file of sets, not columns or items per purpose.* The schema holds the bases of a tariff in no column ("without a column, because a tariff or run parameter"); a set is a row of a file of its own beside `param_keyed.csv`, and the read keeps the item's name as a literal, so that the usage scan finds it. Items named per purpose in the layer files would need computed names.
2. *The interest is the item `rechnungszins`.* Today's interest is the model point's column, not an item; a set gives the purpose a rate for every point of the product, and `int_rate` falls back to the column.
3. *No value per tariff or generation of a purpose.* A set's value holds for every tariff and generation; an item with rows in `param_keyed.csv` gets no row in `param_basis.csv`, so that no point is left to an order between a purpose and a tariff (as block 2, decision 2).
4. *The purposes as words.* `prem`, `res`, `surr` and `bonus`, the stems the names of the repository use; the purpose is the last argument of a core procedure, the first of `param_basis`.
5. *One formula, one purpose.* A construction read inside a formula of a purpose stands on that purpose's bases, the net premium of a reserve too (`res_net_pp(k, "res")` subtracts `prem_net_level_pp("res")`); whether a reserve keeps the net premium of the premium's bases is the rule's.
6. *Which purpose a formula is.* The premium and its equivalence, the first-order ledgers that price the premium alone, the *Risikobeitrag* of an account and the price of KLV's *beitragsfreie Versicherungssumme* (§ 165 Abs. 2 VVG: on the bases of the premium calculation) are `prem`; the reserve, the interest credited to an account, the charge on an account and the checks of the *Höchstrechnungszins* and the § 4 DeckRV cap, which the statute sets for the reserve, `res`; KLV's § 169 value, RV's and Index' accounts of the § 169 Abs. 3 floor `surr`; the interest surplus, the price of the bonus sum and RLV's *Beitragsverrechnung* `bonus`.
7. *An expense that pays out a loading reads the premium's set.* BU, Pflege and RLV project their expense as the loading the premium carries (`load_*`); those reads name `prem`, so that every read of a loading goes through a purpose. The expenses of the second order (`expense_*`) and the commissions read no purpose.
8. *The best estimate reads no purpose.* The second-order rates and the tables of a product's own roles that the best estimate reads too stay on the tariff type; the core's first-order rate reads its table through `mort_rate_table_basis`, a cell beside the best estimate's `mort_rate_table`.
9. *A charge of an account is no basis.* The `alpha_rate(purpose)` of Basis, RV, FRV and Riester reads the charge of the cost group for every purpose; the charges are terms of the contract.
10. *The counts.* The pinned figures of `tests/test_core_quota.py` and the counts of the mutants in `tools/measure_marginal.py`, `tests/test_measure_marginal.py` and `README.md` follow the code in each commit that moved them (`docs/core.md`, "The core quota"). Nothing was measured.
11. *The checks* (the owner's decision, the full suite once at the end): before and after every commit the comparison with the parent commit for all ten products; before a commit the test files it touches, with the table tests, the core quota and the tests of the counts where they moved, and the slim set once, before the commit of RLV; the full suite in six processes, one test file each, at the end of the block, before this report.

**What stays open** (`docs/core.md`, "The calculation bases per purpose", "What stays open")

- The tables of a product's own roles do not read a set: RLV's smoker tables, Sofort's generational surface, Pflege's tables of the active state and the care grades, BU's table of the disabled lives and Riester's annuitant table; their overrides of the core's first-order rate take the purpose and read the tariff type's tables for every purpose.
- The first-order loads of incidence, deterioration and recovery (BU, Pflege), the unisex weight and the *Risikozuschlag* are the same for every purpose.
- The charges of an account (`charge_*`, the cost tables by `cost_group`) carry no value per purpose.
- A value of a purpose holds for every tariff and generation of the product.
- KLV's `check_res_roll_fwd` in the year of a *Beitragsfreistellung* closes where the paid-up sum's price and the reserve stand on one basis.
- `tools/params.py` lists the value of the tariff type of an item and not its values per purpose.

### Block 6: keyed table access

Asked for: the choice of a table can depend on the generation, the sex and the smoker status, and the tariff can choose whether it reads the unisex blend or the table of the own sex, with an age shift and a factor as neutral terms (0 and 1); no new table, the rules bring them; and the documentation says what a rule does to add a table with an existing law to the factory and choose it for a generation, the usage test included. Only the form is built: no rule, no tariff, no table and no parameter value; no product ships a keyed access, no point, no table file and no parameter file changed. The comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The table factory", "The keyed table access")

- **The keyed accesses:** the optional file `param_table_keys.csv` of a product, `item,tariff_generation,sex,smoker,value,age_shift,factor,basis,provenance`, `-` for every generation, sex or smoker status; read and checked in the core's `Data` by `param_table_keys_path()`, `param_table_keys_rows()` and `param_table_keys()`, an item a table choice `<role>_table` of the tariff-type or the tariff file, its access `(table, age_shift, factor)`.
- **The read cells** in the core's `Projection`: `table_access_of(item, sex_code, smoker_code)`, the access of the row that holds for the life and names the most keys, `()` where none holds, the generation read only where a row names one; `table_access(item, sex_code)`, the same at the insured life's smoker status, `smoker_key()`, the model point's `smoker` as text, read only where a row names a status.
- **The main mortality role reads its access:** `mort_table_access(sex_code)`, the access of `mort_table`, else the table of `mort_table_name()` at age shift 0 and factor 1; `mort_rate_table_of(table, sex_code, x, age_shift, factor)` reads the table at the shifted age and multiplies the rate by the factor, capped at 1, a rate of 1 passing through; the best estimate's `mort_rate_table` and the first-order `mort_rate_table_basis` read the rate of the life's access, the latter the table of a purpose's set where it chooses one.
- **Unisex or the own sex:** the term `mort_tariff_unisex()`, 1 in the core; `mort_rate_tariff_at_age` reads the unisex blend where it is 1 and the rate of the own sex where it is 0.
- **The usage scan** counts a literal `table_access("<item>", ...)` or `table_access_of("<item>", ...)` as a keyed read, apart from the reads of the layers, the tables a row names as chosen and their items as read, and reports an item of the file no cell reads keyed, a table the factory does not hold and a keyed read by a computed name.
- **The table tests read a table chosen in a file of keys:** `helpers.keyed_table_choices(folder)` reads the tables that `param_keyed.csv`, `param_basis.csv` and `param_table_keys.csv` name; the scan test of the shipped products and the test of the unchosen tables in `tests/test_tables.py` count them, and the probe of `tests/test_table_probe.py` accepts a table whose only chooser keys its choice and lets that product keep or leave its hash.
- **Tests** in `tests/test_core_table_keys.py`, of the slim set: no keyed access on any shipped point of any product without the file, and the main role's table unshifted; scratch copies of KLV with rows of every kind, the keys of the point read only where a row names one, an access of the women's lives that acts on their best estimate and first-order rate alone, a tariff of the own sex; the loader refuses each broken file; the scan's reads and problems on scratch copies of RLV, KLV and Sofort. `CORE_CELLS` in `tests/test_core.py` lists the new cells; the pinned figures of `tests/test_core_quota.py` and the counts of the mutants follow the code.

**How a later rule uses it.** `docs/core.md`, "The keyed table access", "How a rule uses the form": a table, an age shift or a factor per generation, sex or smoker status of the main role is a row of `products/<product>/param_table_keys.csv`, and no cell changes; a choice for a generation alone may stand in `param_keyed.csv` instead, which moves `omega_age()` too; a role a product reads in a cell of its own reads `table_access("<item>", sex_code)` there; a tariff of the own sex overrides `mort_tariff_unisex()` with `param("mort_tariff_unisex")`, an item of its `param_tariff_type.csv` with a row per generation in `param_keyed.csv`. The commit of the first row that names a generation or a smoker status moves the column into `CARRIED_COLUMNS` and sets the schema points right, and names the new file in the product's `UPSTREAM.md`. "A table with an existing law, chosen for a generation" there lists the steps of a rule that brings a table: its entry in `definitions()`, its rows in `param_tables.csv`, the row of the generation, and the tests that pin the factory, the usage scan and the probe.

**Decisions**

1. *One file of keyed accesses beside the layers.* A choice that depends on a life's sex or smoker status takes the life as an argument (a unisex blend reads both sexes for one life, RLV has two lives), so it cannot be a value of `param(item)`, which reads the point; the accesses stand in a file of their own, as the values per tariff and generation (block 2) and the sets of a purpose (block 5) do.
2. *The age shift and the factor are columns of the access.* The task names them neutral terms; they are data of the row that chooses the table, read with it, so a rule writes a row and changes no cell, and without a row they are 0 and 1. No cell holds them as a term of its own.
3. *The keys of the access are generation, sex and smoker status,* `-` for every; no key of the tariff, which `param_keyed.csv` holds. A row of all three `-` is refused, since that choice is the tariff type's and stands in its file.
4. *No order between rows.* The row that names the most keys of a life holds; two rows that can hold for one life, neither naming every key of the other, need the row of both, the rule of `param_keyed.csv` for three keys.
5. *A choice stands in one file.* An item with rows in `param_keyed.csv` or a value of a purpose in `param_basis.csv` gets no keyed access, so that no life is left to an order between the files (as block 5, decision 3).
6. *The keys of the point are read only where a row asks for them,* the generation where a row names one, the smoker status where a row names one; no formula reads either on a shipped point, so `CARRIED_COLUMNS` and the schema points stay as they were.
7. *The smoker status as a key is the column's text.* The core's `smoker()` admits `N` and `R` alone, the codes of RLV's tables; the key reads any value of the list `smoker` in a cell of its own, `smoker_key()`, and `-` in a row stands for every status, so the status `-` itself cannot be named.
8. *The access is the main role's, for the best estimate and every purpose.* The core reads one role, `mort_table`; the keyed access acts where the best estimate and the first-order rate read its table, a purpose's table holding at age shift 0 and factor 1. The end age `omega_age()` and Sofort's hook read `mort_table_name()`, the choice of the tariff type.
9. *The shifted age is read on the table as it stands.* The birth year of a generational table stays the point's, so the calendar year moves with the shift; the factory clamps no age, and an age outside the table raises.
10. *The factor keeps the certainty.* A table rate of 1 passes through as 1 and the product is capped at 1, as in `mort_rate` and `mort_rate_tariff` (`docs/core.md`, "The derivation").
11. *Unisex or the own sex is a term of the core.* A tariff-type item cannot hold a word other than a table name, and an item every product holds would be read by no cell in six of them; so the choice is the term `mort_tariff_unisex()`, 1 in the core, which a product overrides with its item, as `mort_be_factor` is overridden. The four products whose first-order rate is the core's (BU, FRV, KLV, RV) read it; the products with a blend of their own are open.
12. *No access returns `None`.* A cell of the core may not return `None` under modelx, so a life without a row has the access `()`, and `mort_table_access` turns it into the choice of the tariff type.
13. *The scan keeps the keyed reads apart.* A literal `table_access("<item>", ...)` is a keyed read, not a read of the item of the tariff type, so that the readers of every shipped choice stay what `tests/test_tables.py` pins; the item itself is read by `mort_table_name()`.
14. *The table tests prepared for a table chosen by keys alone.* No test may run on a point that is not shipped, and no shipped point carries another generation than its class's neutral one, so a table chosen for a generation moves no shipped result; the probe and the scan tests accept such a chooser, so that a rule that brings a table adds its pins and nothing else of the tests.
15. *The counts.* The pinned figures of `tests/test_core_quota.py` and the counts of the mutants in `tools/measure_marginal.py`, `tests/test_measure_marginal.py` and `README.md` follow the code in each commit that moved them (`docs/core.md`, "The core quota"). Nothing was measured.
16. *The checks* (the owner's decision, the full suite once at the end): before and after every commit the comparison with the parent commit for all ten products, but the commit of `docs/core.md`, which was compared after the commit against its parent alone; before a commit the test files it touches, with the table tests, the core quota and the tests of the counts where they moved; the full suite in six processes, one test file each, at the end of the block, before this report.

**A red test and its repair**

- Before the commit of the unisex choice, `tests/test_core_literals.py::test_formula_literals_are_listed_as_structural` failed: the core's `table_access` read the smoker status of a row as `key[2]`, a literal that is no structural literal of the core. Caused by `e1e68b52cdbe32bbcccc157c8a3ffa57753e1330` (the keyed table access); repaired by `45511163eaf75aca9041ca5be1c41c1a0d88851f`, which unpacks the key of each row in `table_access` and `table_access_of`.

**What stays open** (`docs/core.md`, "The keyed table access", "What stays open")

- The roles of the products' own cells read no keyed access: BU's lives in claim, RLV's smoker tables, Riester's annuitant table, Pflege's care grades and Sofort's two lives.
- `omega_age()` and every other reader of `mort_table_name()` read the choice of the tariff type; only a row of `param_keyed.csv` moves the end age.
- An access reads the table at the life's own sex; a unisex table built from one sex by an age shift is not expressible.
- A table of a purpose holds for every life, an access for every purpose.
- The products whose unisex blend is a cell of their own do not ask `mort_tariff_unisex()`.
- The status `-` of the list `smoker` cannot be named by a row; a choice per tariff stands in `param_keyed.csv` alone.
- `tools/params.py` lists the choice of the tariff type and not the rows of `param_table_keys.csv`.
- A contract's own rating of the age, the column `rating_age_shift`, is read by no formula.

### Block 7: the contract from its slices

Asked for: several model points with one `contract_id` are one contract (`slice_no`, `slice_kind`); cells that form a quantity of the contract over its slices (the sum of the sums insured, of the premiums, the number of slices, the *Stammscheibe*) without a slice knowing the computation of another; a contract of one slice computes as today. Only the form is built: no rule, no tariff and no parameter value; no point, no table, no parameter file and no product file changed. The comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The contract and its slices")

- **The read cells of the slice** in the core's `Projection`: `contract_id()` and `slice_kind()`, the columns as text, `slice_no()`, the column as a whole number, and `is_stamm_slice()`, whether the point belongs to the slice of the kind `stamm`.
- **The lines of a contract** in the core's `Data`: `contract_points()`, for every line of the model point table the lines that state its `contract_id`, read as text, a line the schema refuses among them.
- **The cells of the contract** in the core's `Projection`: `contract_slices()`, `{slice_no: (point_id, ...)}`, the lines of one `slice_no` the books of one slice; `contract_slice_value(number, column)`, the value a slice states in a column; `contract_slice_count()`; `contract_stamm_slice()`, the `slice_no` of the slice of the kind `stamm`; `contract_sum(column)`, the sum over the slices, each once, in the order of `slice_no`; `contract_sum_assured()` and `contract_prem_gross_level_pp()`, the sums of the two columns. Each reads the rows of the table, never the `Projection` of another point; on a contract of one slice each gives the slice's own value.
- **Tests** in `tests/test_core_contracts.py`, of the slim set, on shipped points only: the read cells on every shipped point; the slices of every shipped point against the table read as text; every contract of one slice gives its own columns, the sum insured bit for bit `sum_assured()`; the shipped contracts of two slices (the schema point of the group contract and slices and its point of descent, in every product) count two slices, have the *Stammscheibe* 1 and add the two columns in every slice alike; Basis' points 6 and 14 are the books of one slice, counted once, and a column of their state has no value of the slice; and on a fresh model the cells of a contract create no `Projection` item of another slice. `CORE_CELLS` in `tests/test_core.py` lists the new cells; the counts of the mutants follow the code.

**How a later rule uses it.** `docs/core.md`, "The contract and its slices", "How a rule uses the form": a rule that tests or caps the contract as a whole reads `contract_sum_assured()`, `contract_prem_gross_level_pp()` or `contract_sum("<column>")`; a rule that falls once per contract tests `is_stamm_slice()`; a rule that spreads a quantity of the contract gives the slice its share of the sum; a rule that prices a slice on the basis of the *Stammscheibe* reads `contract_slice_value(contract_stamm_slice(), "<column>")`. Its limits, scales and rates are items the rule writes into the product's `param_tariff_type.csv`, a value per tariff or generation a row of `param_keyed.csv`, read through `param("<item>")`; the form adds no parameter file and no item. The commit whose formula first evaluates a cell of the slice or the contract in a product moves `contract_id`, `slice_no` and `slice_kind` into `CARRIED_COLUMNS` and sets the schema points right.

**Decisions**

1. *The quantity of a contract is read off the table.* A slice may not know what another computes, and the runner projects every point by itself, in any worker and with per-contract cleanup; so the cells of a contract read the values the slices state in the model point table, through `data.model_point_table_dict()`, and never an item of another point. A quantity a slice computes (KLV's, RLV's and BU's derived premium) is therefore not in the contract's sum.
2. *A slice in books.* Basis' points 6 and 14 state one `contract_id` and one `slice_no`, the paying and the premium-free cohort of one policy, where the schema has `slice_no` unique within a contract. The simplest reading that keeps every shipped point: the lines of one `slice_no` are the books of one slice; the slice counts once, and its value in a column is the value its books state, a `ValueError` where they differ.
3. *Per policy.* The sums add the values the slices state per policy, not weighted by `pols_if_init`: the slices of one contract are one policy, and a book's weight acts on its cash flows as before.
4. *What the cells check.* Only what their answer needs: one slice of the kind `stamm` for `contract_stamm_slice()`, one value of a slice in its books, no line of the contract refused by the schema. The conditions of the schema between the columns (`slice_no` 1 with `stamm`, `contract_id` = `policy_id` on a contract of one slice) stay unchecked, as the check of the schema checks nothing between columns.
5. *The Stammscheibe is the slice of the kind `stamm`,* by `slice_kind`, not by `slice_no` 1; `is_stamm_slice()` reads the point alone, so that a rule of one slice need not read the contract.
6. *A refused line stands in its contract.* `contract_points()` reads the table as text, so that a line the schema refuses keeps its place in its contract and the cells of that contract raise rather than compute without it; it reads `contract_id` as written, so that a key is grouped as the file writes it.
7. *A sum in the order of `slice_no`,* the Python `sum` of the values as `float`, so that every slice of a contract gives the same sum to the bit and a contract of one slice its slice's value.
8. *The premium is the column `prem_gross_level_pp`,* the agreed level premium of a year the schema names; the task names the sums of the sums insured and of the premiums, and `contract_sum(column)` serves every other number column.
9. *The tests read shipped points only.* Of the three branches that raise, only books that differ in a column are reached on a shipped point, Basis' books in `pols_if_init`; a refused line in a contract and a contract with no or two slices of the kind `stamm` stand on no shipped point and are not tested.
10. *The counts.* The pinned counts of the mutants in `tools/measure_marginal.py`, `tests/test_measure_marginal.py` and `README.md` follow the code in each commit that moved them (`docs/core.md`, "The core quota"); no quota moved. Nothing was measured.
11. *The checks* (the owner's decision, the full suite once at the end): before and after every commit the comparison with the parent commit for all ten products; before a commit the test files it touches and the tests of the counts; the full suite in six processes, one test file each, at the end of the block, before this report, green. A first full run, started in the background, was stopped unfinished with the session that started it; the run after it, in the foreground, is the one that counts.

**What stays open** (`docs/core.md`, "The contract and its slices", "What stays open")

- `contract_prem_gross_level_pp()` and every `contract_sum` read the column as stated: KLV, RLV and BU, whose premium follows from the benefit where the column is 0, have the contract's premium 0.
- The conditions of the schema between `contract_id`, `policy_id`, `slice_no` and `slice_kind` are not checked.
- A quantity of the contract over its policies in force, or at a month (the slices in force at `t`), is the rule's.
- Once a product carries the three columns, its schema point of the group contract and slices becomes a book of its point of descent, and the product ships no contract of two slices; a test of a rule on one needs a shipped second slice.
- `contract_id`, `slice_no`, `slice_kind`, `increment_basis` and `va_origin` stay "Carried by no product": no formula evaluates a cell of the slice or the contract.

### Block 8: agreed events

Asked for: a column of the group of the agreed future events names a policy month counted from 1, 0 for never; the one place in the core that translates an event month into the month of the frame and says whether it lies before the valuation date (past, without effect); and a form in which the sum insured, the premium, the payment frequency and the policy term can have another value from an event month on, each the constant of today where no event is agreed. Only the form is built: no rule, no tariff and no parameter value; no point, no table, no parameter file and no product file changed. The comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The agreed events")

- **The questions of an event month** in the core's `Projection`: `event_is_set(m)`, `m >= 1`, raising below 0; `event_t(m) = m - 1 - clock_offset_mth()`, the month of the frame whose completed policy months are `m - 1`, on every clock, raising for 0; `event_is_past(m)`, `1 <= m <= duration_m_init()`; `event_acts(m)`, set and not past; `event_in_effect(m, t)`, from the event's month on; `event_falls(m, t)`, in that month alone.
- **A value from an event month on,** `event_value(constant, changes, t)`: the value of the change `(m, value)` in effect in month t with the latest month, the later pair at a tie, else the constant.
- **The four quantities,** each a hook of its changes, `()` in the core, and a cell of the month: `sum_assured_changes()` and `sum_assured_mth(t)`; `prem_gross_level_pp_changes()` and `prem_gross_level_pp_mth(t)`; `prem_freq_changes()` and `prem_freq_mth(t)`, with `instalments_mth(t)` and `prem_cycle_mth(t)`; `policy_term_m_changes()` and `policy_term_m_mth(t)`.
- **Tests** in `tests/test_core_events.py`, of the slim set, on shipped points only: the event columns of every product read off the descriptions of the schema; on every shipped point of every product an event month at and around the valuation date and the end of the frame translated into its month, past or acting, in effect and falling where the convention says; a month below 0 and the month of never raising; the event columns every shipped point states, past, acting or never; FRV's own months of its *Beitragsfreistellung*, *Zuzahlung* and *Teilentnahme* equal to `event_t` where set; `event_value` on the shipped points of KLV, Basis and BU with past, never, tied and unordered changes; on every shipped point of every product the empty hooks and every quantity the constant of today; and on the shipped points of RLV, read into a model of its own whose four hooks agree a change, each quantity the constant before the event's month and the agreed value from it on, an unknown frequency raising. `CORE_CELLS` in `tests/test_core.py` lists the new cells; the counts of the mutants follow the code.

**How a later rule uses it.** `docs/core.md`, "The agreed events", "How a rule uses the form": a rule of an event column gives it a read cell of its name and asks `event_acts`; a payment in the event's month tests `event_falls(<column>(), t)` and books it in its result cell; a state from the event's month on tests `event_in_effect(<column>(), t)` and, for a premium state or a phase, changes `prem_status_mth` or `claim_status_mth`; a quantity that changes overrides its hook with the pair of its event, `(month, new value)`, in the core for a common column, in the product with its reason for a class's, and the formulas that use the quantity read its cell of the month. What the tariff fixes for an event is an item of the product's `param_tariff_type.csv`, a value per tariff or generation a row of `param_keyed.csv`, read through `param("<item>")`; the form adds no parameter file and no item. The commit whose formula first evaluates an event column or its value column moves them into `CARRIED_COLUMNS` and sets the schema points right.

**Decisions**

1. *Which columns are events.* The schema's convention holds for the columns of the kind `event` whose meaning ends in "0 for never": the group of the agreed future events, `surplus_switch_m` and `fund_switch_m` of the groups beside it, and seven columns of four classes. An end `_end_m`, a number of months and RLV's `suicide_clock_start_m`, whose 0 is the start of the contract, are not; the test reads the list off the descriptions and pins it.
2. *One cell translates, the others ask it.* `event_t` is the one place of `m - 1` and the clock offset; `event_is_past` and `event_acts` read `duration_m_init()`, and the cells of a month read `event_t`. An acting event lies at `t_start()` or later on every clock, which the tests hold.
3. *Never raises where a month is asked for.* A core cell may not return `None` under modelx (block 6, decision 12), and any whole number is a month of the frame, a past one negative on BU's clock of the valuation month; so `event_t(0)` raises and a rule asks `event_acts` first, while the questions answer `False` for 0.
4. *A past event is without effect, also in a month before the valuation date.* The task calls it so; the model point states the state and the values the event agreed, and before the valuation month the quantities are the constants.
5. *The quantities change through a hook of pairs.* The form reads no event column itself: which column changes which quantity, by how much and from which month, is a rule, as the agreed *Beitragsfreistellung* is the product's hook `pup_start_mth()` (block 4). A hook returns a tuple of pairs `(event month, value)`, the empty tuple in the core, so that a rule writes one cell and no cell of the month changes; a pair of month 0 acts in no month, so a hook built on a column needs no test of it.
6. *The latest change in effect holds.* Several pairs of one quantity stand for several events; in a month the change with the latest month in effect holds, the later pair where two name one month, so that the order of a hook's pairs does not matter but at a tie.
7. *The four quantities and their constants.* The sum insured `sum_assured()`, the premium `prem_gross_level_pp()`, the agreed level premium of a year the schema names, read on the column or, in KLV, RLV and BU, the product's premium, the frequency `prem_freq()` and the policy term `policy_term_m()`, the term the task names; the premium term is not among them. The frequency's cell refuses a frequency without a row of the table, as `prem_freq()` does, and `instalments_mth` and `prem_cycle_mth` read the table at it; the loading `prem_freq_load()`, which KLV overrides, has no cell of the month, so that no cell of the month differs from its constant where a product overrides the constant.
8. *No read cells of the other event columns.* `pup_m()`, `topup_m()` and `wd_m()` stand in the core; the other event columns and the value columns beside them get their read cell with the rule that first reads them, as a column of the status does (`docs/core.md`, "The status and the phases", rule 2). The products' own conversions of `pup_m`, `topup_m` and `wd_m` are unchanged.
9. *The frame keeps the constant term.* `proj_len()` and `horizon_rest_mth()` read `policy_term_m()`; how a changed term ends the frame and the reserves is the rule's.
10. *The tests read shipped points only.* A hook that agrees a change is set on a model of RLV read for the test alone and closed after it, the shipped points as they are; no file is written. The change falls 13 policy months after each point's valuation date, so that it acts on every point, whatever its event columns state.
11. *The counts.* The pinned counts of the mutants in `tools/measure_marginal.py`, `tests/test_measure_marginal.py` and `README.md` follow the code in each commit that moved them (`docs/core.md`, "The core quota"); no quota moved. Nothing was measured.
12. *The checks* (the owner's decision, the full suite once at the end): before and after every commit the comparison with the parent commit for all ten products; before each commit the slim set, before the commits of the core the test file of the block and the tests of the counts, and the core quota once, after the second; the full suite in six processes, one test file each, at the end of the block, before this report, green.

**What stays open** (`docs/core.md`, "The agreed events", "What stays open")

- KLV, RV, FRV and Riester convert `pup_m`, and FRV `topup_m` and `wd_m`, in cells of their own and do not read `event_t` or `event_is_past`; how they treat an event of a past month is their own.
- The ends (`dyn_end_m`, `rating_end_m`, `zuzahlung_end_m`) and the numbers of months (`extend_term_m`, `ret_shift_m`) have no cell of the form.
- The premium term has no hook; the loading of a changed frequency and the end of the frame read the constants.
- No formula reads a cell of the form, so every event column but those carried before stays "Carried by no product".

### Block 9: the surplus in streams

Asked for: the interest, the risk and the cost surplus as three separate streams, each with a base and a rate of its own, which together flow into the use (`surplus_use`); the risk and the cost surplus neutral, 0. Only the form is built: no rule, no tariff and no parameter value; no point, no table and no parameter file changed. Three products' cells of the use read the total of the streams where they multiplied the interest rate and its base themselves. The comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The surplus streams")

- **The read cells** in the core's `Projection`: `surplus_use()` and `surplus_group()`, the columns as text. KLV and RLV keep their `surplus_use` with the uses they compute, now an override with its reason.
- **The three streams,** per policy and period `k` of the product's allocation: `surplus_int_pp(k)`, `surplus_risk_pp(k)` and `surplus_cost_pp(k)`, each its rate times its base, `surplus_<stream>_rate(k)` times `surplus_<stream>_base_pp(k)`, every rate and base a term of 0 in the core.
- **The total,** `surplus_total_pp(k)`, the interest, the risk and the cost surplus in that order, the amount the use receives.
- **The use reads the total in KLV, RV and Riester:** each overrides the interest stream's rate and base with its own, the declared rate above the guarantee and the capital it applies to (KLV `zins_ueberschuss_rate` on `surplus_base_pp`, RV `bonus_rate` on `av_pp_at(k, "AFT_PREM")`, Riester `decl_rate(k) - int_rate("bonus")` on `dk_pp(k) + prem_to_av_pp(k)`), and its cell of the use reads `surplus_total_pp(k)`: KLV's `surplus_credit_pp`, RV's `bonus_credited_pp` and Riester's `int_surplus_pp`, the latter two beside the interest their surplus account earns.
- **Tests** in `tests/test_core_surplus.py`, of the slim set, on shipped points only: the read cells on every shipped point; the risk and the cost stream 0, rate and base, on every shipped point of every product, and the total the interest stream; no interest surplus in the seven products whose use reads no stream; in KLV, RV and Riester the interest stream bit for bit the product's own product of rate and base, and the cell of the use the total; and on the shipped points of the three, each read into a model of its own whose risk and cost streams have a rate and a base, each stream its rate times its base, the total their sum in their order, and the use receiving it, KLV's *verzinsliche Ansammlung* crediting it. `CORE_CELLS` in `tests/test_core.py` lists the new cells and the overrides; the pinned figures of `tests/test_core_quota.py` and the counts of the mutants follow the code.

**How a later rule uses it.** `docs/core.md`, "The surplus streams", "How a rule uses the form": a risk or a cost surplus in KLV, RV or Riester overrides the stream's rate and base in the product, each with its reason; the rate reads `param("surplus_risk_rate")` or `param("surplus_cost_rate")`, an item the rule writes into the product's `param_tariff_type.csv`, a value per tariff or generation a row of `param_keyed.csv`, a rate per year a column of the product's table of the declared rates (KLV `surplus_rate_table.csv`, RV `decl_rate_table.csv`, Riester `surplus_scenario.csv`); the base is the product's cell of the quantity, the risk premium of the period for the risk surplus (RV's `charge_risk_pp`), the premium, the reserve or the sum insured for the cost surplus. No cell of the use changes. In another product the rule first makes the cell of its use read `surplus_total_pp(k)`; a use reads `surplus_use()`; the switch of the use from `surplus_switch_m` is a quantity from an event month on (block 8); a rate per surplus group reads `surplus_group()` as a key of its table. The commit whose formula first evaluates a column of the group moves it into `CARRIED_COLUMNS` and sets the schema points right.

**Decisions**

1. *A stream is its rate times its base, two terms of the core.* The task names a base and a rate of each stream; both are cells of 0 in the core, which a product overrides, as `mort_tariff_unisex` (block 6, decision 11): an item of the tariff-type file that every product held would be read by no cell in the products whose use reads no stream, and the usage scan reports such an item. So the form adds no item and no file; the rule's rate is an item of the product that reads it.
2. *The interest surplus is a stream too,* 0 in the core like the others: the core knows no declared rate; the three products that allocate one override its rate and base. Its neutral value is the product's interest surplus as before, which the comparison with the parent commit shows on every shipped point.
3. *The period is the product's.* The streams take the period `k` the product's surplus cells count in and do not read it (KLV's and RV's policy year, Riester's projection year): the declarations and the three products allocate by year, and a grid of the core would have to translate between the clocks; no product allocates by month.
4. *The total in a fixed order,* interest, risk, cost: `x + 0.0` is exact, so the total is the interest surplus bit for bit on the neutral streams. It is not floored: a floor of a stream is its rate's or its base's, as KLV's `max(0, ·)`.
5. *Where the total flows.* The use receives the total, never a stream; what it does with it (an account at interest, a bonus sum, a premium offset) stays the product's. The interest a surplus account earns on its balance (KLV's `ans_rate`, RV's and Riester's declared rate on the account) is the use's, not a stream, and stays beside the total in RV's `bonus_credited_pp` and Riester's `int_surplus_pp`.
6. *Wired where the float order allows.* KLV, RV and Riester multiplied the rate and the base themselves, the rate first, so their cell of the use reads the total and computes as before. Index splits its declared rate by the election before it multiplies by the base, RLV and BU set the surplus against the premium in advance at a share of the premium, Basis credits the declared rate whole, and FRV and Pflege compute no surplus: their use reads no stream (what stays open).
7. *The read cells in the core.* `surplus_use` and `surplus_group` are common columns that may concern every class (departure 1); `surplus_use` was a cell of KLV and RLV, which keep it as an override with their list of uses, and `surplus_group` is read by no formula, so `CARRIED_COLUMNS` and the schema points stay.
8. *The switch of the use is not built.* `surplus_use_next` from `surplus_switch_m` is a quantity from an event month on, which the rule builds with the form of block 8; the block names the streams and the use, not its change.
9. *The tests read shipped points only.* A rate and a base of the risk and the cost stream are set on a model of each of the three products read for the test alone and closed after it; no file is written.
10. *A heading set right.* The commit of block 8 that wrote "The agreed events" into `docs/core.md`, `b2c95b6af998e645cf2a15aa886d9611c219f1df`, had taken the place of the heading "The contract and its slices"; a commit of its own of this block put it back.
11. *The counts.* The pinned figures of `tests/test_core_quota.py` and the counts of the mutants in `tools/measure_marginal.py`, `tests/test_measure_marginal.py` and `README.md` follow the code in each commit that moved them (`docs/core.md`, "The core quota"). Nothing was measured.
12. *The checks* (the owner's decision, the full suite once at the end): before and after every commit the comparison with the parent commit for all ten products; before each commit the slim set, before the commits of the core and the products the test file of the block and the tests of the counts, and the core quota before the commit that moved it; the full suite in six processes, one test file each, at the end of the block, before this report, green.

**What stays open** (`docs/core.md`, "The surplus streams", "What stays open")

- Index' use reads no stream: its option budget and its safe-arm credit split the declared rate by the election before the base.
- RLV's and BU's *Beitragsverrechnung*, Basis' crediting of the declared rate and the payout phase (`surplus_use_payout`: Basis, RV, Sofort) read no stream; FRV and Pflege compute no surplus.
- KLV's terminal bonus and the interest of the surplus accounts are no streams.
- The switch of the use is not built, and `surplus_group` is read by no rate; `surplus_use` stays carried in KLV and RLV alone, `surplus_group` "Carried by no product".

### Block 10: the second life

Asked for: a second decrement order from the columns ending in 2 and the joint probabilities, both alive, the first death and the second death, as cells of the core; with `lives` = 1 no formula reads them. Only the form is built: no rule, no tariff and no parameter value; no point, no table and no parameter file changed. RLV takes two of its cells from the core, and Sofort gives the core's second life its own rate of the second life. The comparison with the parent commit was run after every commit and before every commit but one, for all ten products (decision 12).

**What is built** (`docs/core.md`, "The second life")

- **The read cells** in the core's `Projection`: `lives()` and `joint_form()`; of the second life `issue_age2()`, `birth_year2()`, `sex2()`, `smoker_key2()`, the column `smoker2` as text, and `life2_alive_init()`. RLV derives `issue_age2`, whose formula its own cell had, and keeps `lives`, now an override with its reason, its check of the one or two lives it computes.
- **The second decrement order,** the first life's built on the columns of the second: `age2(t)`, which RLV derives too; the keyed access of the main mortality role at the second life's sex and smoker status, `mort_table_access2(sex_code)`; the factory's rate at the second life's birth year, `mort_rate_table_of2` and `mort_rate_table2`; `mort_rate_at_age2(x)` and `mort_rate_base2(t)`; the best estimate `mort_rate2(t)` with the tariff's `mort_be_factor()` and the neutral trend term `mort_be_trend2(t)`; the monthly rate `mort_rate_mth2(t)`. Sofort overrides the last two with its own rates of the second life, `mort_rate(t, 2)` and `mort_rate_mth(t, 2)`.
- **The probabilities of the lives** on the month grid of the frame, from the valuation date, the lives dying independently: `prob_alive1(t)` and `prob_alive2(t)`; the states `prob_both_alive(t)`, `prob_only1_alive(t)`, `prob_only2_alive(t)` and `prob_any_alive(t)`; the events `prob_first_death(t)` and `prob_second_death(t)`. For one life both alive and at least one alive are the first life alive, the first and the second death its death, and no cell of the second life is read.
- **Tests** in `tests/test_core_lives.py`, of the slim set, on shipped points only: the read cells on every shipped point; on every shipped point with a second life of an age, in every product whose main role the core reads, the second life's age, table rate, best estimate and monthly rate against the factory's table at its columns; in a scratch copy of KLV a keyed access for the sex and the smoker status of a second life, acting on that life alone; on a model of every product read for the test alone, the probabilities of every point with one life the first life's and no cell of the second life evaluated, and on a point whose second life died before the valuation date no rate of it read; the first life alive on its monthly death rate on every shipped point; on every point with two lives the states the products of the two lives' probabilities, the first death the step of both alive and the second death the step of at least one alive from one month to the next; and on Sofort's points the first and the second life alive bit for bit its own `lives_if`. `CORE_CELLS` in `tests/test_core.py` lists the new cells and the overrides; the pinned figures of `tests/test_core_quota.py` and the counts of the mutants follow the code.

**How a later rule uses it.** `docs/core.md`, "The second life", "How a rule uses the form": a rule of a contract on two lives asks `lives()` and `joint_form()` and reads the cells of the form, never a column ending in 2 and never a product of survivals of its own; a benefit on the first or the second death pays on `prob_first_death(t)` or `prob_second_death(t)` while `prob_both_alive(t)` or `prob_any_alive(t)` holds, and where the contract's count is to end on the event the rule overrides `pols_death(t)` and `pols_if_at(t, "AFT_DEATH")` with the event over its state, never `mort_rate_mth`; a survivor's benefit pays on `prob_only2_alive(t)`; a table of the second life is a row of `param_table_keys.csv` for its sex or smoker status, or a choice item `<role>_table` in the product's `param_tariff_type.csv` read in an override of `mort_table_access2`; what the tariff fixes for two lives is an item of the product's `param_tariff_type.csv`, a value per tariff or generation a row of `param_keyed.csv`, read through `param("<item>")`; the form adds no parameter file and no item. The commit whose formula first evaluates a cell of the form moves the columns it reads into `CARRIED_COLUMNS` and sets the schema points right.

**Decisions**

1. *The second life is the first life's order on its own columns.* The task names a second decrement order from the columns ending in 2; the simplest that fits every product whose main role the core reads is the first life's chain, cell for cell with the suffix 2, on the table of `mort_table`: the keyed access at the second life's keys, the factory at its birth year, the tariff's step to the best estimate, the geometric twelfth with the certainty in the last month of the policy year. A trend term of its own, `mort_be_trend2`, stands beside it, since a product's trend term of the first life reads the first life's age and cohort.
2. *A read of the factory for the second life.* `mort_rate_table_of` reads `birth_year()`; so the second life has its own `mort_rate_table_of2` at `birth_year2()`, the same five lines on the other cohort, rather than a changed signature of a cell every switched product executes.
3. *The second life's keyed access* reads `table_access_of("mort_table", sex_code, smoker_key2())`, as `docs/core.md` named it for a second life; unlike `table_access` it reads the smoker status also where no row names one, which the usage scan's rule against reading the rows outside the loader cells leaves as the simplest literal read. No product executes it.
4. *Which columns get a read cell.* Those the form reads: `lives`, `joint_form`, `issue_age2`, `birth_year2`, `sex2`, `smoker2` (as the key `smoker_key2`, beside which RLV's `smoker2` with its check stays a cell of RLV) and `life2_alive_init`. `birth_month2` gets none, as `birth_month` has none: the ages are whole years and step on the contract's anniversary.
5. *The probabilities are of the lives, not of the contract.* They run on mortality alone, from 1 for the first life and `life2_alive_init()` for the second at `t_start()`, conditional on the first life being alive at the valuation date, which no column says otherwise; a lapse ends the contract, and the count `pols_if` stays as it is. The task's three, both alive, the first and the second death, stand beside the two lives alive and the states with one life alive and at least one, which a survivor's benefit and a last-survivor cover read.
6. *Independence* of the two lives, as RLV's first-death rate has it: both alive is the product of the two lives alive, and the first and the second death of a month follow from the two monthly rates.
7. *One life reads no cell of the second.* Each cell of the probabilities asks `lives()` first and gives the first life's value for one life: both alive and at least one alive the first life alive, one life alive alone 0, the first and the second death its death. So with `lives` = 1 no cell of the form reads a cell or a column of the second life, and no formula of a product reads a cell of the form, which a model read for the test alone shows on every shipped point of every product.
8. *A rate is read only where its state is above 0.* A life that has died reads no further rate, so that no age past a table's end reaches the factory (the frame of a product that runs to the end age, Sofort's frame that runs to the younger life's), and a second life dead at the valuation date, as on the schema points of the group persons, ages and dates, reads none at all. 0 outside the frame, as `pols_if`.
9. *The first life's rate is `mort_rate_mth(t)`,* as the product applies it to its count: the first life's rate in nine products. RLV's is the first-death rate of its two lives already, and RLV has no item `mort_table` for the core's second order; the form does not hold for RLV's points with two lives (what stays open). RLV's `issue_age2` and `age2` had the core's formulas and are gone, the product deriving them; `lives` keeps its check as an override.
10. *Sofort's second life.* Sofort computes its two lives on rates per life, with a trend term per life and no certainty branch; its overrides of `mort_rate2` and `mort_rate_mth2` read them, so that the core's two lives alive are Sofort's `lives_if` bit for bit, which the test holds. No formula of Sofort reads the form.
11. *The counts.* The pinned figures of `tests/test_core_quota.py` and the counts of the mutants in `tools/measure_marginal.py`, `tests/test_measure_marginal.py` and `README.md` follow the code in each commit that moved them (`docs/core.md`, "The core quota"). Nothing was measured.
12. *The checks* (the owner's decision, the full suite once at the end): after every commit the comparison with the parent commit for all ten products, and before every commit but the one of `docs/core.md`, whose comparison ran after it on the same tree; before each commit the slim set, before the commits of the core and the products the test file of the block, the tests of the counts, the core quota and, for the two of the core, the run set; the full suite in six processes, one test file each, at the end of the block, before this report. Its first run was red in one test, `tests/test_tables.py::test_sofort_holds_no_mortality_file_item_reference_or_formula`, which pins the mortality cells Sofort defines itself: the commit `fbbd0699629fa8bdc1c2c8d8b95165eed29f9e46`, Sofort's overrides of the second life's rates, had added two. The commit `891153a087689e1b2501cd5defd3c2de3ac8e964` names them, with `Fixes:` on that commit; the second full run, on that repair before its commit, was green.

**What stays open** (`docs/core.md`, "The second life", "What stays open")

- RLV's points with two lives: its main role has no item `mort_table`, and its `mort_rate` is the first-death rate of its two lives; the core's second order raises there, and `mort_rate_mth` is not its first life's rate.
- Sofort computes its two lives in its own cells and reads no cell of the form; its second life is there by `survivor_share`, not by `lives`, and its schema point of the group persons, ages and dates states `lives` = 2 without a second life.
- Outside RLV and Sofort the shipped points with two lives are schema points whose second life died before the valuation date; once a product carries `lives` or `life2_alive_init` they state their point of descent's values, and a test of a rule on two lives alive needs a shipped point the schema build did not foresee.
- No first-order survivorship of two lives (the tariff of a joint contract), no dependence between the lives, no birth month.
- `joint_form`, `birth_month2` and `life2_alive_init` stay "Carried by no product", and `lives`, `issue_age2`, `birth_year2`, `sex2` and `smoker2` carried where they were: no formula of a product evaluates a cell of the form.

### Block 11: the riders

Asked for: a rider (*Zusatzversicherung*, *Baustein*) is a premium and a benefit stream of its own on the contract, with result columns of its own, which phase A built and which are zero today; the form, for each rider a premium, a benefit and a condition of when it stands, which ends with the *Beitragsfreistellung* and holds only while the premium runs; no rider has a premium on the neutral values. Only the form is built: no rule, no tariff and no parameter value; no point, no table, no parameter file and no product file changed. The core's `claims_rider`, the column nine products publish, is the total of the riders' benefits. The comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The riders")

- **The read cells** in the core's `Projection`: `risk_rider_sum()`, `accident_rider_sum()`, `di_rider_annuity()`, `care_rider_annuity()` and `survivor_rider_annuity()`, the columns as numbers, and `di_waiver()`, the column as a whole number.
- **The riders and where a contract insures them:** `riders()`, `risk`, `accident`, `di`, `care` and `survivor`; `rider_agreed(rider)`, the rider's column above 0, the disability rider also where `di_waiver` is 1; `rider_agreed_other(rider)`, the place of a rider of one class, raising `ValueError` in the core.
- **When a rider stands,** `rider_in_force(rider, t)`: agreed, not ended by the hook `rider_end_mth(rider)`, -1 for none, and the premium state of the month one of the hook `rider_prem_states(rider)`, `paying` alone.
- **The premium and the benefit,** the hooks `rider_prem_inst_pp(rider, t)`, per paying policy at the start of month t, and `rider_benefit_pp(rider, t)`, the expected benefit per policy in force, both 0; **the streams** `rider_premiums(t, rider)`, the premium times `pols_prem(t)`, and `rider_claims(t, rider)`, the benefit times `pols_if(t)`, each in the months the rider stands, and without a rider the total over the riders; **the result column** `claims_rider(t)` is `rider_claims(t)`.
- **Tests** in `tests/test_core_riders.py`, of the slim set, on shipped points only: the read cells on every shipped point; the riders agreed on every shipped point as its columns state them, every product shipping a point that insures all five, and a name outside them raising; a rider standing in every month of every shipped point exactly where it is agreed and the state of the month is `paying`, none on Sofort's single premium; on a model of RLV read for the test alone, an agreed *Beitragsfreistellung* ending every rider, a further state of the hook keeping one and the end hook ending another; no premium and no benefit of any rider in any month of every shipped point, the streams, their totals and `claims_rider` 0.0; on a model of every product read for the test alone, the streams and the column reading no column of a rider and not asking whether a rider stands; and on a model of RLV read for the test alone, whose hooks give the riders premiums and benefits, each stream its amount times its count in the months the rider stands, the totals and the column `claims_rider` of the frame their sum, and an agreed *Beitragsfreistellung* ending both streams. `CORE_CELLS` in `tests/test_core.py` lists the new cells; the pinned figures of `tests/test_core_quota.py` and the counts of the mutants follow the code.

**How a later rule uses it.** `docs/core.md`, "The riders", "How a rule uses the form": a rider's premium overrides `rider_prem_inst_pp(rider, t)` in the product with its amount where it falls due, 0.0 for every other rider, its rate an item the rule writes into the product's `param_tariff_type.csv`, a value per tariff or generation a row of `param_keyed.csv`, read through `param("<item>")`, and the rule says whether the premium the point states holds it or the product's `premiums(t)` adds `rider_premiums(t)`; a rider's benefit overrides `rider_benefit_pp(rider, t)` with the amount times the probability of the month, which `claims_rider` carries, and the commit that first computes the column sets its sign and timing and puts it into `net_cf` and the check where it is a cash flow of the statement; a rider that stands in a further state overrides `rider_prem_states`, one with an end of its own `rider_end_mth`; a rider of one class overrides `riders()` and `rider_agreed_other`. The form adds no parameter file and no item. The commit whose formula first evaluates a cell of the condition moves the rider columns it reads into `CARRIED_COLUMNS` and sets the schema points right.

**Decisions**

1. *Five riders, one per rider of the common columns.* The group benefit and premium states five riders by their sums and annuities, `risk_rider_sum`, `accident_rider_sum`, `di_rider_annuity`, `care_rider_annuity` and `survivor_rider_annuity`; each is a rider of the core, named for what it insures. `di_waiver`, the waiver of premium on disability, is the other part of the disability rider (*Berufsunfähigkeits-Zusatzversicherung*), which insures the waiver, the annuity or both, so the rider `di` is agreed where either column states it. A rider of one class (Pflege's `dementia_rider_annuity`) is not in the core: it concerns one class, and the rule that builds it adds it in the product.
2. *Agreed where a column states the rider.* A sum or an annuity above 0, the waiver 1; each column is read in a core cell of its name (departure 1), and `rider_agreed` dispatches by name as `claims` does by kind, with `rider_agreed_other` as the place of a further rider.
3. *The premium runs in the state `paying`.* The task says a rider ends with the *Beitragsfreistellung* and stands only while the premium runs; the core's premium state of a month (block 4) gives both: `paid_up` from the valuation date or the agreed election, and no running premium in `complete`, `deferred`, `paused`, `arrears` or `waiver`. So the condition reads `prem_status_mth(t)` against the hook `rider_prem_states(rider)`, `("paying",)`, rather than `prem_flows(t)`, which lets a single premium flow; a tariff whose rider stands in a further state names it in the hook. The end of the premium term is no state (block 4) and does not end a rider: five products (Basis, BU, Pflege, Riester, Sofort) do not read the column `prem_term_m`, and the points their tables had state 0 there. A rider's own end is the hook `rider_end_mth(rider)`, -1 as `pup_start_mth` is, on the scale of the completed policy months.
4. *A premium per paying policy, a benefit per policy in force.* The premium is weighted by `pols_prem(t)`, the count the contract's premium is collected from, so that BU's and Pflege's lives in claim, whose premium is waived, pay no rider premium either; the benefit by `pols_if(t)`, so that the hook gives the expected benefit of the month per policy in force, the amount times the probability of the event, for any event a rider insures. The two hooks are 0, so no rider has a premium or a benefit.
5. *A rider without an amount reads no column.* A stream reads its amount first and asks whether the rider stands only where the amount is not 0. So on every shipped point no formula evaluates a rider's column or its condition, though `claims_rider` reads the streams in nine products, and `CARRIED_COLUMNS` and the schema points stay as they were; the schema point of the group benefit and premium keeps its riders.
6. *The benefits flow into the column of the schema.* `claims_rider` is the result column the task names, built in phase A as a zero cell of the core; it is now the total of the riders' benefit streams, 0.0 on the neutral hooks, the sum of floats from 0.0. Like every result column of the schema it enters no other cell, not `claims`, not `net_cf`, no check: the sign and timing of a new column are set by the commit that first computes it (owner, 2026-11-25, question 5).
7. *The premium stream has no column and enters no cell.* The schema of the result tables has no column for the riders' premiums, and in the products that know a rider's premium the premium a point states holds it (Basis' `buz_prem_share`, Riester's `rider_prem_pp`); adding the stream to `premiums` would count it twice there. So the core gives the stream and books it nowhere; where it stands is the rule's.
8. *The hook of the premium is `rider_prem_inst_pp`.* Riester has a product cell `rider_prem_pp()`, the read of its class column; a core cell of that name would be overridden by it with another signature. The name follows `prem_inst_pp(t)`, the contract's premium per policy of a month.
9. *A rider contract of its own row is not built.* `host_policy_id` links a row that is a rider contract to its host; the task names the rider on the contract, so the form reads the contract's own columns, and a host's state or riders are not read by another point (block 7, decision 1).
10. *The tests read shipped points only.* A hook is set on a model of RLV read for the test alone and closed after it, an agreed *Beitragsfreistellung* 13 policy months after the valuation date so that it acts on every point; no file is written. That the streams read no column is shown on a model of every product read for the test alone, every month of the point that insures the riders and the first two and the last month of every other point, so that each test stays within five seconds.
11. *The counts.* The pinned figures of `tests/test_core_quota.py` and the counts of the mutants in `tools/measure_marginal.py`, `tests/test_measure_marginal.py` and `README.md` follow the code in each commit that moved them (`docs/core.md`, "The core quota"). Nothing was measured.
12. *The checks* (the owner's decision, the full suite once at the end): before and after every commit the comparison with the parent commit for all ten products; before each commit the slim set, before the two commits of the core the test file of the block, the tests of the counts, the core quota and the run set; the full suite in six processes, one test file each, at the end of the block, before this report. A run of the tests of the counts selected by name took in two tests of the measuring tool that run it, and the tool called its measurement unreliable there; they are no tests of the counts, and the full suite ran them.

**What stays open** (`docs/core.md`, "The riders", "What stays open")

- The premium stream has no result column and enters no cell; `claims_rider` enters neither `net_cf` nor a check.
- BU publishes no `claims_rider`, and the core's rider cells are unused there.
- A rider stands by the premium state of the contract: on BU's and Pflege's points in claim, `waiver`, it stands for none of the lives.
- A benefit that outlasts the rider, a claim in payment after the premium ends, is the rule's ledger.
- A rider contract of its own row (`host_policy_id`), `prem_rider_cum_pp_init` and the riders of one class are read by no cell.
- `risk_rider_sum`, `accident_rider_sum`, `di_waiver`, `di_rider_annuity`, `care_rider_annuity` and `survivor_rider_annuity` stay "Carried by no product": no formula of a product evaluates a cell of the condition.

### Block 12: the Zinszusatzreserve

Asked for: the result columns of the *Deckungskapital* and of the *Zinszusatzreserve* filled; the *Deckungskapital* the reserve of the tariff; the *Zinszusatzreserve* of § 5 DeckRV, with the *Referenzzins* for the next fifteen years where it lies below the *Rechnungszins* and with the *Rechnungszins* after them, the *Referenzzins* a parameter of the run, 1.57 %; lapse and capital election probabilities only where the product carries them; for the generations `1942`, `1967` and `1987` the surrender value and the reserve premium untouched. The exception to "hash equal": the two result columns change, every other number stays. The form is built in the core, with the two items of the run and of the statute; KLV and RLV give it the flows of their own reserves, the other eight keep its neutral hooks; no point, no table and no parameter file of a product changed. The comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The reserve and the Zinszusatzreserve")

- **The hooks** in the core's `Projection`, per policy in force at the start of month t and each 0.0: the reserve premium `res_prem_pp(t)` and a payment `res_payment_pp(t)` at the start of the month, the death benefit `res_death_pp(t)` and the survival benefit `res_survival_pp(t)` at its end, and with the options the surrender value `res_surr_pp(t)` and the capital `res_capital_pp(t)`; the probabilities `res_mort_mth(t)`, `res_lapse_mth(t)` and `res_capital_mth(t)`; `res_mort_tariff_mth(t)`, the annual tariff's rate on the bases of the reserve in the last month of the policy year.
- **The recursion,** one for both reserves: `res_flow_terms(options)`, the payments at the start and the end of each month of the frame and the probability of staying, death alone without the options and death, lapse and election with them; `res_has_flows(options)`; `res_values(rate, options)`, the values per policy from the end of the frame back at a monthly discount.
- **The *Deckungskapital*:** `res_tariff_pp(t)`, the value at `int_rate("res")` with death as the only decrement, `res_pols(t)`, the policies in force, and the result column `res_tariff(t)`, their product.
- **The *Zinszusatzreserve*:** the items `zzr_ref_rate` 0.0157 and `zzr_years` 15 of the core file, read in `zzr_ref_rate()` and `zzr_years()`; `zzr_window_mth()`; `zzr_int_rate()`, the minimum of the reserve's interest and the *Referenzzins*; `zzr_values()`, the value with the options at `zzr_int_rate()` for the 180 months from each month and at the reserve's interest after them; `zzr_pp(t)`, that value less the value with the options at the reserve's interest, where the *Referenzzins* lies below it; the result column `zzr(t)`, it times the policies in force.
- **KLV and RLV** override the hooks with the flows of their own reserves: KLV the *Zillmer* premium, the *Todesfallleistung* with the *Risikozuschlag* and the *Erlebensfallleistung*, on the paid-up sum once *beitragsfrei*, its lapse and the guaranteed leg of its *Rückkaufswert*; RLV the net premium, the scheduled sum of the policy year and its lapse, a lapse paying nothing; both the core's annual tariff rate. Each product's `UPSTREAM.md` names the overrides.
- **Tests** in `tests/test_core_reserve.py`, of the slim set, on shipped points only: in the eight products with the core's hooks every hook, the reserve, the *Zinszusatzreserve* and both columns 0.0 in every month, and on a model of each read for the test alone no probability, interest, count, *Referenzzins* or window read; the annual tariff's rate in the last month of the year; on a model of RLV read for the test alone whose hooks give every flow and probability, the values without and with the options at two rates the sums of the flows computed in the test month by month, discounted by a power of the rate and weighted by the probability of being in force, and, with a *Referenzzins* below RLV's interest, the *Zinszusatzreserve* the same sum at the *Referenzzins* for 180 months less the sum at the interest, and with the *Referenzzins* of the run 0.0 without reading the window; the two items in every product; in KLV and RLV the reserve at the start of each policy year their own `res_pp(k, "res")` and `res_pp_at(k, "BEF_PREM")`, and the reserve and the *Zinszusatzreserve* the sums of their flows computed in the test, the oracle the task names: the reserve of a shipped point computed a second time directly from the flows; and on a model of KLV and of RLV read for the test alone with another *Referenzzins* and a generation that raises where it is read, every other column, the reserve premium and the surrender values as shipped. `CORE_CELLS` in `tests/test_core.py` lists the new cells and the overrides, `CORE_ITEMS` in `tests/helpers.py` the two items; the pinned figures of `tests/test_core_quota.py` and of `tests/test_tables.py` and the counts of the mutants follow the code.

**How a later rule uses it.** `docs/core.md`, "The reserve and the Zinszusatzreserve", "How a rule uses the form": a tariff's reserve in another product overrides the hooks in the product with the flows its tariff guarantees, its first-order cells on the bases of `res`, each override with its reason and listed in `CORE_CELLS`; a reserve that is an account overrides `res_tariff_pp(t)` with it and gives the hooks the guaranteed flows; a lapse and a capital election are the product's rates in `res_lapse_mth` and `res_capital_mth`, a probability of the tariff an item of `param_tariff_type.csv`, a value per tariff or generation a row of `param_keyed.csv`, read through `param("<item>")`; another interest of the reserve is a row `res,rechnungszins,<value>` of `param_basis.csv`, another *Referenzzins* of the run the value of the core's row `zzr_ref_rate`; what a generation or a tariff does with the *Zinszusatzreserve* is an item of `param_tariff_type.csv` with the value under which it does not act and rows of `param_keyed.csv`, the generations `1942`, `1967` and `1987` keeping that value. The commit whose hooks first read a column moves it into `CARRIED_COLUMNS` and sets the schema points right, and the commit that first gives a product's hooks a flow sets the sign and timing of its columns.

**Decisions**

1. *One recursion for both reserves, on hooks.* The reserve of the tariff and the reserve of the *Zinszusatzreserve* differ in their interest and, by the task, in the lapse and the capital election; so the core has one prospective recursion of the flows of a month, run at a rate and with or without the options, and the flows are hooks of 0.0, as the riders' premiums and benefits (block 11). It is the simplest form the products' reserves fit: KLV's and RLV's annual reserves are its values at their anniversaries.
2. *Per policy in force at the start of the month, before its payments.* The value at month t is of the flows of month t and after, so that at the start of a policy year it is the reserve before the year's premium, as KLV's `res_pp` and RLV's `res_pp_at(k, "BEF_PREM")` are; the column is that value times `pols_if(t)`, the balance of the contract, positive where the tariff owes. This sets the sign and timing of `res_tariff` and `zzr` (owner, 2026-11-25, question 5).
3. *The annual tariff in the last month of the year.* KLV's and RLV's tariffs pay the year's deaths at its end and take the year's premium at its start; the core's `res_mort_tariff_mth` places the annual rate in the last month of the policy year, so that the reserve reproduces theirs on the month grid without a monthly mortality the tariffs do not have. The hook `res_mort_mth` itself is 0.0 and each product overrides it with that cell: a core default reading `mort_rate_tariff` would be reachable in products whose tariff-type file has no `unisex_mix_male`, which the usage scan reports.
4. *The* Deckungskapital *has death as its only decrement;* the lapse and the capital election enter the *Zinszusatzreserve* alone, on both sides of its difference, the window and the comparison: the reserve is the tariff's, and § 5 DeckRV lets the *Zinszusatzreserve* read the probabilities. So the difference is 0.0 where the *Referenzzins* is not below the interest; it is not the difference to `res_tariff`, which differs where the surrender value is not the reserve.
5. *The window starts at each month.* § 5 Abs. 4 DeckRV reads the next fifteen years at every valuation date; the column at month t is the *Zinszusatzreserve* at that month, so `zzr_values` discounts the 180 months from each month at the minimum of the interest and the *Referenzzins* and the rest at the interest, with the value at the window's end from the recursion at the interest. The *Referenzzins* is one rate over the projection, the value of the run.
6. *The* Referenzzins *and the fifteen years are items of the core file.* The *Referenzzins* is a parameter of the run, the same for every tariff, as the valuation year (`Setzung`, its value the run's 1.57 %); the fifteen years are the statute's, as the spread of § 169 VVG (`source`). No product file holds them (the core lock).
7. *The generations.* The task leaves the surrender value and the reserve premium of the generations `1942`, `1967` and `1987` untouched; the form lets the *Zinszusatzreserve* enter no other cell and read no generation, so that it touches them in no generation, and a rule that lets it act for a generation does so by a keyed value. No shipped point carries these generations; a model read for the test alone whose generation raises where it is read shows that no cell reads it.
8. *The surrender value of the comparison is the guaranteed one.* KLV's `res_surr_pp` is the guaranteed leg of its `surr_value_pp`, the § 169 value less the *Stornoabzug*: the surplus balances are not the reserve's. RLV's lapse pays nothing.
9. *KLV's agreed* Beitragsfreistellung *is valued as agreed.* Its hooks read the paid-up state of each month's policy year, as KLV's `res_pp` and benefits do; so the core's reserve in the years before an election that succeeds is the value of the paying years and the paid-up sum, while KLV's `res_pp` there is the reserve of the paying contract, and from the paid-up year on the two agree. The test leaves those years out of the comparison with `res_pp`.
10. *KLV and RLV, the other eight not.* KLV's and RLV's tariffs are annual prospective reserves on first-order bases, which the hooks give whole. The other products keep the core's hooks and publish 0.0: the reserves of Basis, Index, RV and Riester are accounts rolled forward retrospectively, whose *Zinszusatzreserve* stands on guaranteed benefits their cells do not state as flows; FRV has no conventional pot; BU's and Pflege's first-order ledgers are multi-state from issue; Sofort's annuity runs on a guarantee period and a second life. Each is a rule on the form (`docs/core.md`, rules 1 and 2).
11. *No floor.* Neither the reserve nor the *Zinszusatzreserve* is floored at zero; KLV's *gezillmerte* reserve is negative at the start, as its `res_pp` is.
12. *What is not read.* Where a product's hooks give the reserve no flow, the cells read no probability, no interest, no count, neither the *Referenzzins* nor the window; where the *Referenzzins* is not below the interest the window is not read. So the hooks read no new column, and `CARRIED_COLUMNS` and the schema points stay.
13. *The closing report stays.* The rows of `res_tariff` and `zzr` in "The result columns" say "new, zero", as phase A closed them; they are the record of phase A, which `tests/test_vorbau_report.py` holds to the frames' columns.
14. *The counts.* The pinned figures of `tests/test_core_quota.py` and of `tests/test_tables.py` and the counts of the mutants in `tools/measure_marginal.py`, `tests/test_measure_marginal.py` and `README.md` follow the code (`docs/core.md`, "The core quota"). Nothing was measured.
15. *The checks* (the owner's decision, the full suite once at the end): before and after every commit the comparison with the parent commit for all ten products; before each commit of the core and the products the slim set, the test file of the block, the tests of the counts, the core quota and the run set, before the commit of `docs/core.md` the slim set; the full suite in six processes, one test file each, at the end of the block, before this report. Its first run was red in four tests. `tests/test_tables.py::test_klv_holds_no_mortality_file_reference_or_formula` and `tests/test_tables.py::test_rlv_holds_no_mortality_file_column_item_reference_or_formula` pin the mortality cells KLV and RLV define themselves: the commits `ce6cdc4febe458064f5967ebf95af23717837c2a` and `5be0e27cfc5cfce61dd2e21a00550e8e8cb16fd2` had added the override `res_mort_mth` to each; the commits `3293f237f34b1641d1eb294ad01efcc96dd6b3ba` and `d9db4dbc74745b4740c94a4742740f587165a211` name it, each with `Fixes:` on its commit. `tests/test_measure_marginal.py::test_one_product_prints_a_row_per_worker_count_and_the_forecast` and `::test_json_holds_inputs_runs_medians_derived_and_forecast_per_worker_count` failed in the run of the file alone too: they pin RLV's count of mutants, which `5be0e27cfc5cfce61dd2e21a00550e8e8cb16fd2` had moved; `2d4fa52396c94d8391e867b59a965517c65e43ee` follows it, with `Fixes:` on that commit. In that run of the file alone a third test of the tool, `::test_no_cleanup_measures_and_verifies_without_cleanup`, failed once and passed in the next run of the file. The second full run, on the repairs, was green.

**What stays open** (`docs/core.md`, "The reserve and the Zinszusatzreserve", "What stays open")

- Basis, BU, FRV, Index, Pflege, RV, Riester and Sofort publish 0.0 in `res_tariff` and `zzr`, also where a shipped point's interest lies above the *Referenzzins* (Basis, RV, Sofort); RLV's points all state 1.00 %, not above the *Referenzzins*, so no shipped point of RLV reads the window.
- KLV's and RLV's reserves are annual tariffs on the month grid: no mortality inside the year, the year's premium at its start; no floor and no *Nullstellung*; one *Referenzzins* over the projection, no *Korridormethode*.
- KLV's reserve before an agreed *Beitragsfreistellung* that succeeds is not its `res_pp`; its lapse in a failed election's year enters the comparison as a lapse.
- `res_tariff_pp_init`, `res_claim_pp_init`, `res_claim`, `res_active` and `res_guar` are read or computed by no cell.
- The documents of KLV and RLV copied from upstream (`technical-notes.md`, `product-spec.md`, RLV's docstring of `res_pp_at`) still say that no *Zinszusatzreserve* is computed; the closing report's rows of `res_tariff` and `zzr` say "new, zero".

### Block 13: a cache of the product runs

Asked for: a cache of the runs of `tools/run_baseline.py` outside the repository, before everything else, for the tools and the tests, so that the fixtures that run whole products (`runs` in `tests/conftest.py`, `second_runs` in `tests/test_schema_second_run.py`) and both sides of `tools/compare_parent.py` run a product again only where something it reads has changed; the key one SHA-256 over everything that decides a run; only runs that ended stored; written atomically and shared by several processes; `--no-cache` for the comparison. No model, no cell, no table and no parameter file was touched; the comparison with the parent commit was run before and after every commit, for all ten products, and gave `hash equal` for every product each time.

**What is built**

- **`tools/run_cache.py`** (its docstring is the reference). `run(tree, product, out, command=..., cache=..., timeout=..., env=...)` starts the runner of `tree` in `tree`, as the fixtures and the comparison did, and returns its exit status, output and stderr; `cache_dir()` names the place; `run_key(...)` is the key; `read_entry` and `write_entry` the entries.
- **The key:** the format of the cache; whether the product was named by name or by path (with the folder's name); every file of the product folder without `__pycache__`, the core symlinks followed and their targets as text; every file of the tree's `core/` and `tools/` without `__pycache__`; the tree's `uv.lock`, `pyproject.toml` and `.python-version`; the command, the Python version, the interpreter and the modelx version it runs with; the runner's arguments with `--out` as a placeholder; the variables `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` and `PYTHONHASHSEED`.
- **The entry:** one file per key, `<cache>/<key[:2]>/<key>`, a header, the SHA-256 of the body and the body (exit status, output, stderr, the files left in `--out`, whether `--out` exists), the paths of the tree, the product folder and `--out` as placeholders, put back on a hit. A run ended by a signal or by the time-out is not stored; a run that ended is, with any exit status. An entry is written to a temporary file beside it and moved into place with `os.replace`; an entry that is missing, cut short, damaged or of another shape is a miss, and the run's entry replaces it.
- **The place:** `DELIB_RUN_CACHE` if set, `off` switching the cache off; else `$XDG_CACHE_HOME/delib-testbed/runs`, else `$HOME/.cache/delib-testbed/runs`; a place inside the repository raises `CacheLocationError`, which the comparison turns into exit 2.
- **`tools/compare_parent.py`** starts both sides through `run` and has `--no-cache`; its docstring, "What it does" and "What it leaves behind", names the cache, and `README.md` names it beside the tool.
- **The fixtures** `runs` and `second_runs` start the runner through `run`, in threads instead of their own processes, at the place `cache_dir()` names; what they return is unchanged.
- **Tests:** `tests/test_run_cache_rules.py`, of the slim set, runs no product: the place, the switch and the refusal; that a byte in the product folder, the core, the runner, a file beside it, `uv.lock` or `pyproject.toml` changes the key, that the arguments, the naming and the variables enter it, that `__pycache__` does not and that a copy with the same bytes elsewhere has the same key; an entry read back as written and every kind of damage a miss; on a stand-in for the runner, a run that ended stored with exit status 0, 1 and 2 and its paths put back, a signal and the time-out not stored, no cache running every call, a damaged entry run again and replaced. `tests/test_run_cache.py`, in the `--ignore` list of the slim set in `README.md`, is the oracle the task names, on a working copy of the runner, the core and the *Risikolebensversicherung* as `tests/test_table_probe.py` builds its copies, run against run and the runs counted by a stand-in that calls the real one: a second call on the same state does not run and gives the exit status, the stderr, the output but for the wall time and the written bytes of a run without the cache; a byte changed in the product folder, in the core or in the runner runs again and is then read as it ran; a damaged entry runs again and is replaced; the comparison of two copies, one with another expense inflation, and the tool's lines for one product against `HEAD` are the same without the cache, with an empty one and with a filled one, the filled one running nothing; a place inside the repository is refused by the tool.

**How a later test uses it.** A fixture that runs whole products starts the runner with `run_cache.run(ROOT, product_or_folder, out, timeout=...)` (the module loaded with `helpers.load_tool`) instead of `subprocess`, and takes `returncode`, `stdout`, `stderr` and the file in `out`; it changes nothing else. A test of the cache itself gives `run` a folder of its own (`cache=tmp_path / "cache"`) and counts runs by replacing `run_cache._execute`. A tool that runs the runner does the same and offers `--no-cache`. A new file the runner reads must lie in the product folder, in `core/` or in `tools/`, or the key must be widened in the same commit; anything that decides a run and is not in the key would let a stale entry stand.

**Decisions**

1. *More in the key, never less.* The runner reads no file of the repository beside itself; the key holds the whole of `tools/` all the same, and `pyproject.toml` and `.python-version` beside `uv.lock`, so a change to any tool runs every product again.
2. *Paths as placeholders.* The paths of the tree, the product folder and `--out` enter neither the key nor the entry, so the copies of `second_runs`, built anew in another temporary folder every session with the same bytes, hit; the folder's name and whether it was named by name or by path enter the key.
3. *The interpreter.* For the default command, this interpreter, the key holds `sys.version`, `sys.executable` and the modelx version of this process; for another command, `uv run --frozen` in an unpacked commit whose `uv.lock` differs, the versions the command reports, asked once per command and tree.
4. *The thread variables.* The runner sets them to 1 where they are unset; a run with other values enters the key with them.
5. *The entry is JSON, compressed,* with the files in base64 and a SHA-256 over the body, so a damaged entry is told from a whole one before it is read; no `pickle`.
6. *Two misses on one key both run;* the second write replaces the first with the same content. No lock.
7. *The time-out passes through* as `subprocess.TimeoutExpired`, as `communicate(timeout=900)` raised it before; nothing is stored.
8. *The two named fixtures and the comparison alone.* The other fixtures that run products (the runner's own tests, `changed_runs` of `tests/test_schema_columns_read.py`, `shipped` of `tests/test_table_probe.py`, the measuring tool) run as before; the runner's own tests test the runner, and the measuring tool measures runs.
9. *The fixtures use the cache's place.* A test session fills the cache of the user who runs it, and a later session, or the comparison, reads it; the tests of the cache itself use folders of their own.
10. *The checks:* before and after every commit the comparison with the parent commit for all ten products; before each commit, all three touching `tools/` or `tests/`, the full suite in six processes, one test file each; before this report the full suite again. Each full run was red in the eight tests that were red before the block and in no other.

**What stays open**

- The cache is never cleaned and grows by an entry per run whose inputs are new; removing the folder empties it.
- The key holds the modelx version and `uv.lock`, not the files of the installed environment: an environment that is not synced to `uv.lock` could give another run under the same key.
- A hit gives the output as it ran, the wall time of the stored run among it.
- The fixtures of decision 8 do not use the cache.

### Block 14: tables per generation and the read cells of the tariff features

Asked for: the tables of the tariff's basis in RV (`decl_rate_table`, `rentenfaktor_table`, `charge_table` with the *Zillmersatz* and the *Stornoabzug* per cost group), FRV (`charge_table`, `rentenfaktor_table`), BU (`inception_table`, `claim_duration_table`, `occupation_table`) and Pflege (`incidence_table`, `care_table`, `benefit_scale_table`) made tables with rows per generation after "Rows of a table per generation" (`docs/core.md`), one commit per product, no product given a row of a generation; then read cells in the core for the tariff features KLV reads in cells of its own (`sales_channel`, `is_net_tariff`, `is_kollektiv`, `rating_age_shift`, `manual_adj_pp_init`, `special_terms_key`, `coinsurance_share`), inherited by KLV where its cell computes the same. Only the form is built; no point, no table and no parameter file changed, and the comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "Values per tariff and generation", "Rows of a table per generation" and "The tables per generation of the tariff's basis, as a rule writes them")

- **The core's cost table and *Rentenfaktor* table** read the rows of every generation through `table_rows(..., "-")`; the core's `Data` has `charge_table_generations()`, `charge_table_dict_of(generation)`, `rentenfaktor_table_generations()` and `rentenfaktor_table_dict_of(generation)`, so every product with the file has them: RV and FRV, as asked, and Basis, whose `alpha_rate` and `rentenfaktor_curr` read them at the point's generation as RV's `alpha_rate`, `surr_charge_pp` and `annuity_rate_curr` and FRV's `rentenfaktor_guar` and `rentenfaktor_curr` do; FRV's `charge_row` reads `charge_table_rows_of(generation)`, the table of a generation by row. `charge_table()` checks the values of every row, a generation's own among them.
- **RV's declared rate:** `decl_rate_table` reads the rows of every generation, RV's `Data` has `decl_rate_table_generations()` and `decl_rate_table_dict_of(generation)`, and `decl_rate(k)` reads the latter at the point's generation; `decl_rate_years()` stays the range of the rows of every generation.
- **BU's tables:** `inception_table`, `claim_duration_table` and `occupation_table` read the rows of every generation, BU's `Data` has `<table>_generations()` and `<table>_dict_of(generation)` for each, and `inc_rate_at_age`, `recov_rates` and `occ_factor` read the latter at the point's generation; the age range and the last claim year stay those of the rows of every generation.
- **Pflege's tables:** `incidence_table`, `care_table` and `benefit_scale_table` read the rows of every generation, Pflege's `Data` has `<table>_generations()` and `<table>_dict_of(generation)` for each, and `inc_rate`, `tar_inc_rate`, `inc_share`, `det_rate`, `rec_rate` and `benefit_pct` read the latter at the point's generation; `pflegegrad_count()` stays the rows of every generation.
- **The read cells of the tariff features** (`docs/core.md`, "The tariff features") in the core's `Projection`: `sales_channel()`, `is_net_tariff()`, `is_kollektiv()`, `rating_age_shift()`, `manual_adj_pp_init()`, `special_terms_key()` and `coinsurance_share()`, each the read of its column with KLV's guard; KLV inherits all but `manual_adj_pp_init()`, which it overrides with its reason, and a comment in place of each inherited cell names what KLV does with the feature.
- **Tests:** `tests/test_generation_tables.py`, in the `--ignore` list of the slim set in `README.md`, is the oracle the task names: per table a scratch copy gives the generation of a shipped point a row of its own for every key, one value column changed, and runs beside the product as shipped; the cells the table feeds change on a point of the generation and on no point of another, and the frame of no point of another generation changes. `tests/test_core_keys.py` holds the tables in `GENERATION_TABLES`, `CORE_CELLS` in `tests/test_core.py` the new core cells. `tests/test_core_tariff_features.py`, of the slim set, holds each read cell to its column on every shipped point of every product, KLV's inheritance and override, and, on scratch copies of KLV and RLV with one shipped point stating another accepted value in the column, that the cell reads it.

**Decisions**

1. *The core's tables in one commit.* `charge_table` and `rentenfaktor_table` are cells of the core, read by Basis, FRV and RV. Their cells per generation stand in the core, where every product with the file finds them; `tests/test_core_keys.py` then asks every lookup of them in the three products to read the point's generation. So the commit of the core's two tables switches the lookups of all three products, Basis among them, which the task does not name, and FRV's tables of the task are built in it.
2. *Tables keyed by other keys.* Decision 8 of block 2 kept tables keyed by the calendar year (RV's `decl_rate_table`) and the claim year (BU's `claim_duration_table`) out; the task names them, so the form now reads every table of the tariff's basis the task names, whatever its key. A generation's row still replaces a row and adds no key (block 2, decision 7), so the calendar range of a scenario and the last claim year stay those of the rows of every generation.
3. *The oracle's generation.* A charge acts at issue and a *Rentenfaktor* at the conversion: the cases of the cost table and of Basis' *Rentenfaktor* give their rows to the generation `2025` of the points of new business, those of RV's and FRV's *Rentenfaktor* to an older generation of a point that converts in the frame. FRV's *Rentenfaktor* feeds `annuity_mth_pp`, which no result column publishes, so its case asks the cells to change and the frame to stay.
4. *The tables of the task, one by one.* The task asks for the rows of a generation in the tables it names and in no other; the other tables of the four products (RV's and FRV's lapse table, which the core's `lapse_table` already reads per generation, FRV's `glide_rule_table`, Pflege's `surrender_table`, already one) stay as they were, and so does every table of a product the task does not name, but Basis' two that the core's cells reach (decision 1).
5. *`GENERATION_TABLES` again.* Block 2 had a list of that name, which a later commit replaced by `generation_tables`, the tables found in each product's `Data` by their cells; the task names the list, so `tests/test_core_keys.py` has it again, as the tables of this block that must be among those found, beside the search, which still finds every such table.
6. *The read cells keep KLV's guards.* Each core cell raises for a value outside its list or range as KLV's cell did, so that KLV inherits the same formula; the schema check refuses such a value before. KLV's `manual_adj_pp_init()` computes more than the read, the guard of the anniversary, and stays KLV's, with the reason the override test asks for; what KLV does with each feature stays in its own cells, `is_makler()`, `is_direkt()`, `tier_cost_share()`, `rating_shift_at()`, `stornoabzug_waived()` and the others.
7. *A comment in place of an inherited cell.* KLV's docstrings of the six inherited cells said what the product does with the feature; that text stands as a comment where the cell stood, so that it stays beside the product's cells.
8. *The checks* (departure 5): before and after every commit the comparison with the parent commit for all ten products, each `hash equal`; every commit touched `tests/`, so before each the full suite in six processes, one test file each, red in the eight tests named red before the block and in no other; before each commit the runner under both engines on the products it touched, with the same hash and every check true.

**What stays open**

- No product ships a row of a generation in these tables, and no other product than KLV reads the seven read cells; a rule gives them their meaning (`docs/core.md`, "The tables per generation of the tariff's basis, as a rule writes them" and "The tariff features", "How a rule uses the form").
- The tables keyed by the projection year (Basis' `surplus_table`, Riester's schedules), the glide rules of FRV and the other tables the task does not name carry no rows per generation; the rows per tariff (`tariff_id`) are not built.
- FRV's *Rentenfaktor* feeds no result column: a generation's own factor changes `annuity_mth_pp` and no frame.

### Block 15: due dates on the month clock

Asked for: the premium due date, the end of the premium term, what falls at conclusion and the periods from the conclusion on the month clock, where five products decided with their own arithmetic on `t` or in whole years, one commit per product: RV, FRV, RLV, BU and Pflege, through the core's `in_prem_term`, `is_main_due`, `is_new_business`, `contract_duration_mth` and `duration_mth` (`docs/core.md`, "The policy year begun", rules 2, 4 and 5). Only the form is built; the comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The due dates on the month clock")

- **The rhythm from the main due date in the core:** `main_due_offset_m()`, the months from an anniversary to the main due date after it, and `is_instalment_due(t)`, the instalments of the elected frequency counted from the main due date, `is_main_due(t)` on an annual payer.
- **RV:** `prem_due` on `is_main_due(t)` and `in_prem_term(t)`, the single premium at conclusion; the schedule `prem_pp_sched(k)` reads it at the due month of its year, `prem_due_mth(k)`; the acquisition expense on `is_new_business()`. `issue_month` and `main_due_month` are carried, and the schema point 17 states the values of point 3, 1 and 1.
- **FRV:** `prem_due` in the rhythm of the policy months, `duration_mth(t) % prem_cycle() == 0`, inside `in_prem_term(t)`; the single premium, its acquisition charge, the issue expense and the *Abschlussprovision* on `is_new_business()` in the first projected month, so a single premium in force does not fall again at the valuation date; `check_acq_charge_resid` counts in the same rhythm.
- **RLV:** `prem_due` in the rhythm from the main due date, `is_instalment_due(t)` (`is_main_due(t)` for an annual payer), inside `in_prem_term(t)`; the annual amounts `prem_pp` and `prem_rebate_pp` ask it at the main due date of their year, `prem_year_due_mth(t)`. `issue_month` and `main_due_month` are carried, and the schema point 17 states the values of point 3, 1 and 1.
- **BU:** `prem_due` in the rhythm from the main due date, `is_instalment_due(t)`, inside `in_prem_term(t)`, which BU overrides with the months to the *Endalter* (`Override reason:`); the acquisition loading on `is_new_business()` in the first projected month. `issue_month` and `main_due_month` are carried, and the schema point 16 states the values of point 3, 1 and 1.
- **Pflege:** `prem_due` in the rhythm from the main due date, `is_instalment_due(t)`; the *Einmalbeitrag* due at conclusion, `duration_mth(t) == 0`, charged by `prem_charged_inst_pp` in the first projected month on `is_new_business()`, and the *Zillmerung* of `expenses` there; the *Wartezeit* `wartezeit_m` on `contract_duration_mth(t)` in the projection and the tariff. `issue_month`, `main_due_month` and `contract_date_offset_m` are carried, and the schema point 17 states the values of point 3, 1, 1 and 0; `tests/test_core_months.py` asks for a second contract date offset among the shipped points of a product only where the product does not carry the column.
- **Tests:** `tests/test_due_months.py`, in the `--ignore` list of the slim set in `README.md`, the oracle the task names: per case a scratch copy of the core and the product with one shipped point changed, run beside the product as shipped (the frame of no other point changes, the premium falls in the months the case expects) or read as a model (a cell acts in the month the case names). `CORE_CELLS` in `tests/test_core.py` lists the new core cells.

**Decisions**

1. *The rhythm is a core cell.* Four of the five products pay instalments of a frequency; counting them from the main due date is one procedure, so it stands in the core, `is_instalment_due(t)`, beside `is_main_due(t)`, and the months to the main due date, which the cells of a year read, as `main_due_offset_m()`.
2. *The first premium on the first main due date.* The months from conclusion to the first main due date pay nothing in the form; what a tariff charges for them is a rule (`docs/core.md`, "The policy year begun", rule 6).
3. *A year's amount at its due month.* Where a product's annual amount asked `prem_due` at the first month of its year (RV's `prem_pp_sched`, RLV's `prem_pp` and `prem_rebate_pp`), it asks at the due month of its year, `12 k + main_due_offset_m()`, so that a main due date off the anniversary keeps the year's premium.
4. *A check that counts the old rhythm follows the new one.* FRV's `check_acq_charge_resid` counted the instalment dates from the valuation month and the single charge in every frame; on a point a few months in force it failed against the new rhythm, so it counts as `prem_due` does. On a shipped point it counts what it counted.
5. *FRV's acquisition charge on a single premium.* The task names the single premium, the acquisition expense and the commission; the charge withheld from the single premium falls with it, on new business alone, since the premium it is withheld from does not fall on a point in force.
6. *BU's premium end is the core's cell.* BU has no premium term of its own, its premium runs to the *Endalter*; the end on the month clock is the core's `in_prem_term(t)`, overridden with the months to the *Endalter*, so that `prem_due` reads the same cell in every product that switched. The column `prem_term_m`, which the schema point 17 states, stays unread.
7. *BU's periods from the conclusion.* The task asks for the periods from the conclusion of the contract over `contract_duration_mth`; no formula of BU counts one (the *Karenzzeit* counts from the onset of a claim), so none switched, and BU does not carry `contract_date_offset_m`.
8. *Pflege's single premium in its schedule and in the frame.* The task moves the *Einmalbeitrag* to `is_new_business()` in the first projected month. Pflege's `prem_due` is also the schedule its tariff's equivalence reads from inception on, so it keeps the single premium at conclusion, `duration_mth(t) == 0`, and the charge in the frame, `prem_charged_inst_pp`, tests `is_new_business()` at `t_start()`; the equivalence of a single premium in force stays that of its conclusion. The acquisition leg of the equivalence at `t == 0` is the conclusion of the tariff run and stays.
9. *The carried columns.* A product whose formulas now read `issue_month`, `main_due_month` or `contract_date_offset_m` carries them (`tests/helpers.py`, `CARRIED_COLUMNS`), and its schema point of the group persons, ages and dates states the value of the point it descends from in them, as the rule of the schema points asks.

**What stays open**

- RV's annual accounts take the year's premium at the anniversary also where the cash flow falls on a later main due date (`docs/core.md`, "The due dates on the month clock", "What stays open").
- FRV's instalments keep the rhythm from issue: a main due date off the anniversary moves none of them.
- BU's pricing run counts the premium monthly from inception, whatever the main due date; a period from the conclusion that a BU rule adds reads `contract_duration_mth(t)`.
- Pflege's premiums paid to date (`prem_cum_max_pp`, `prem_units_at`) count the instalments from issue, also where the main due date moves them (`docs/core.md`, "The due dates on the month clock", "What stays open").
- RLV's annual tariff on a term that is no whole year: the tariff and the reserve count whole years and price neither the months of a premium term begun nor the months from conclusion to a main due date off the anniversary (`docs/core.md`, "The due dates on the month clock", "What stays open").

### Block 16: the table roles of the products on the keyed access

Asked for: the roles a product reads in cells of its own (`docs/core.md`, "The keyed table access", rules 3 and 4) connected to the keyed table access, one commit each: RLV's non-smoker and smoker tables through `table_access_of`, their unisex blend asking `mort_tariff_unisex()`, the table of a purpose reaching the role; RLV's second life on its own sex `sex2` and smoker status `smoker2` through the same access, with the *Risikozuschlag* and the selective-lapse factor of the first; Sofort's two lives and their blend through `table_access_of`, its tariff by sex through `mort_tariff_unisex()`, the table of a purpose down to the table cell of both lives; BU's table of the lives in claim through `table_access`, its blend asking `mort_tariff_unisex()`, the first-order loads on incidence and reactivation through `param_basis("prem", …)`; Pflege's tables of the care grades through `table_access`, the blends of the tariff and of the grades asking `mort_tariff_unisex()`. Only the form is built; no product ships a file of keys or a set of a purpose, and the comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The keyed table access", "The roles of the products' own cells")

- **RLV's smoker roles:** `mort_table_access_smoker(sex_code, smoker_code)`, the keyed access of `mort_nr_table` or `mort_r_table`, else the role's table at age shift 0 and factor 1; `mort_rate_at_age` reads the core's `mort_rate_table_of` there; `mort_table_access_smoker_basis` and `mort_rate_smoker_basis` give the first order the table a purpose's set chooses for the role; `mort_rate_tariff_smoker` blends the sexes where `mort_tariff_unisex()` is 1 and reads the own sex where it is 0; `mort_rate_blend(t, purpose)` and `mort_rate_tariff_base(t, purpose)` take the purpose.
- **RLV's second life:** RLV's `mort_table_access2(sex_code)` (`Override reason:`) is `mort_table_access_smoker(sex_code, smoker2())`, so the core's `mort_rate_at_age2` reads the table of the second life's status on its own sex `sex2()`, which `mort_rate_base` combines with the first life's rate, where it read that table on the first life's sex; `mort_rate_smoker_basis2` and `mort_rate_tariff_smoker2` are its first order and its blend; `mort_rate2(t)` (`Override reason:`) carries the *Risikozuschlag* and the selective-lapse factor on the second life's own rate. RLV carries `sex2`, and its schema point 17 states the value of point 3 there, `M`.
- **Sofort's two lives:** `mort_table_access_life(sex_code, life)`, the core's `mort_table_access` for the annuitant and `mort_table_access2` for the second life; `mort_table_access_basis` the table a purpose's set chooses, else the access; the table cell `mort_rate_gen_at`, the core's `mort_rate_table_of` or `mort_rate_table_of2` at the access, 1 from the end age of its table; `mort_rate_gen(x, table_sex, life)`, was `(x, table_sex, cohort)`, the best estimate's surface at the access and the unisex blend of the accesses of both sexes, and `mort_rate_gen_basis` the first order's; `mort_rate_tariff` reads it at `mort_tariff_sex(life)`, the blend where `mort_tariff_unisex()` is 1 and the own sex where it is 0; `mort_be_trend` the trend of the table at the access.
- **BU's lives in claim:** `mort_rate_dis_at_age` reads the select table at `table_access("mort_dis_table", sex_code)`, else the table of the item at age shift 0 and factor 1, each claim year's rate times the factor, capped at 1, a rate of 1 passing through; `mort_rate_dis_first_at_age` blends the two sexes where `mort_tariff_unisex()` is 1 and reads the own sex where it is 0; `inc_rate_first`, `recov_rate_first` and `recov_rate_first_mth_year` read their loads through `param_basis("prem", …)`, were `param(…)`.
- **Pflege's states:** `mort_table_access_grade(g, sex_code)`, the core's `mort_table_access` for the active state and `table_access("mort_pg<g>_table", sex_code)` for a grade, else the table of `mort_table_grade(g)` at age shift 0 and factor 1; `mort_rate_grade(g, sex_code, x)`, the core's `mort_rate_table_of` there, which `mort_rate_care` reads, was `tables.q(mort_table_grade(g), sex(), age(t))`, and `tar_mort_rate_blend`, the blend of the tariff's active state and of the grades, blends the two sexes where `mort_tariff_unisex()` is 1 and reads the own sex where it is 0, was the blend of `tables.q` of the tariff type's tables.
- **Tests:** `tests/test_table_roles.py`, in the `--ignore` list of the slim set in `README.md`, the oracle the task names: per role a scratch copy of the core and the product with one row in `param_table_keys.csv`, a factor or an age shift for the generation of a shipped point, run beside the product as shipped; the frames of the points of other generations stay, the point of the case moves, and the rates of the role change while those of the other roles stay. The pins of `tests/test_tables.py`, `tests/test_core_param_usage.py` and `tests/test_core_table_keys.py` name the cells that read the roles now.

**Decisions**

1. *The core's arithmetic.* A role reads its rate through the core's `mort_rate_table_of` (`mort_rate_table_of2` for a second life), not through `tables.q` in a cell of its own, so that the shifted age, the factor, the cap and a generational table read at the cohort are one procedure; at age shift 0 and factor 1 it gives the table's rate bit for bit.
2. *The status of a life is the key.* RLV's access passes the life's own smoker status to `table_access_of`, so a row that names a status holds for the life of that status, the second life's as the first's.
3. *A purpose's table at age shift 0 and factor 1,* as the core's `mort_rate_table_basis` reads the main role's; the access holds where the set chooses no table of the role.
4. *RLV's loads of the second life.* The task asks for the *Risikozuschlag* and the selective-lapse factor on the second life as on the first; the first-death rate `mort_rate` carries them on the combined rate as before, and the second life's own rate `mort_rate2`, which the core's probabilities of the lives read, carries them as `mort_rate` does. The contract's count stays on `mort_rate`.
5. *A test of the second life on a shipped point.* The oracle gives RLV's couple of two men, point 10, a woman as its second life in a scratch copy, as the task asks; the rates of the second life and the first-death rate move, the first life's rates and the unisex tariff stay.
6. *Sofort's trend term follows the access.* The task names the two lives, their blend, the tariff by sex and the table of a purpose; the best estimate's trend term reads the trend of the table at the life's access, at the shifted age, so that a shift moves the calendar year of the trend with that of the rate, and is 1 on a period table, which has no trend and where `tables.trend` raises. On every shipped point it is the term of before.
7. *Sofort's guard on the table read.* The guard that returns 1 without reading the table stops at the end age of the table the access reads, at the shifted age, where it stopped at `omega_age()`, the same on every shipped point; the horizon stays `omega_age()`.
8. *BU's select table in a cell of its own.* The core's `mort_rate_table_of` takes no claim year, so BU's `mort_rate_dis_at_age` keeps its `tables.q` with the duration and applies the access's shift, factor, cap and pass-through itself, the arithmetic of the core's cell; a keyed table of the lives in claim is a select table.
9. *The premium's loads, not a purpose of every formula.* BU's first-order incidence and reactivation rates price the premium alone (`docs/core.md`, "Who reads which purpose"), so their loads read the set `prem`, as its mortality loads read it; the best estimate reads no load. The table of the lives in claim reads no table of a purpose, which the task does not ask.
10. *Pflege's active state in the tariff blend.* The task names the tables of the care grades; the blend of the active state in `tar_mort_rate_blend(x, 0)` read the table of the tariff type, while its best estimate read the keyed access of `mort_table` through the core. It reads that access now too, so that a row of `mort_table` acts on the best estimate and the first order alike, as in the products whose first order is the core's.
11. *The blends of the task are those of mortality.* "The blends of the tariff and of the grades" are taken as the blends of the death rates in `tar_mort_rate_blend`, of the active state and of each grade; the unisex blend of the incidence rates in `tar_inc_rate` reads no table of the factory and stays a blend.
12. *The oracle reaches the points of a row.* A row for a generation reaches the points of that generation, a row for a sex (Sofort's women of 2025) the points of the generation, since the unisex tariff of every point blends the women's rates in; BU's loads of the premium's set reach every point. The frames of the other points stay as shipped, the point of the case moves.
13. *The checks* (departure 5): before and after every commit the comparison with the parent commit for all ten products, each `hash equal`; every commit touched `tests/`, so before each the full suite in six processes, one test file each, red in the eight tests named red before the block and in no other; before each commit the runner under both engines on the product it touched, with the same hash and every check true; the core quota (`tests/test_core_quota.py`) ran in each full suite.

**What stays open**

- Riester's annuitant table reads no keyed access, and its `ann_factor` does not ask `mort_tariff_unisex()`.
- BU's table of the lives in claim and Pflege's tables of the states read no table of a purpose; BU's first-order mortality of the active lives reads the core's, which does. Pflege's first-order loads of incidence, deterioration and recovery read the tariff type's (`docs/core.md`, "The calculation bases per purpose", "What stays open").
- Pflege's unisex blend of the incidence rates in `tar_inc_rate` does not ask `mort_tariff_unisex()`.
- RLV's `mort_rate_mth`, which the core's `prob_alive1` reads, is the first-death rate of its two lives, not the first life's (`docs/core.md`, "The second life", "What stays open").
- A keyed table of BU's lives in claim is a select table, and a keyed table of Sofort's role a table whose end age stops its table cell; Sofort's horizon stays `omega_age()`.

### Block 17: premium, sum and conversions on the form of the agreed events

Asked for: the products connected to the agreed events of block 8 (`docs/core.md`, "The agreed events"), where they read the premium, the sum insured and the payment frequency as constants or converted an event month in cells of their own: RV in two commits, its premium and frequency from the cells of the month, then a *Beitragsfreistellung* before the valuation date or `prem_status` = `paid_up` at it as a state that reads no account before the valuation date; Basis, its premium and *Beitragssumme* from `prem_gross_level_pp_mth` at the start of the policy year and its frequency from `prem_freq_mth`; FRV, its *Beitragsfreistellung*, *Zuzahlung* and *Teilentnahme* through `event_t` and `event_in_effect`, policy month 1 an event month like any other, and its own premium taking changes from an event month on from the form; RLV, its sum, premium and frequency through the cells of the month, the annual tariff reading them at the start of the year, and read cells of `schedule_change_m`, `smoker_change_m` and `convert_m`. Only the form is built; no shipped point has an event in policy month 1 or a *Beitragsfreistellung* before the valuation date, and the comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The agreed events", "Who reads the cells of the month")

- **The loading of the month in the core:** `prem_freq_load_mth(t)`, the *Ratenzahlungszuschlag* of `prem_freq_mth(t)`, 1.0 on the `single` form; KLV's cell of that name, which reads its `echt` form, overrides it with its reason.
- **RV's premium:** the schedule `prem_pp_sched(k)` reads `prem_gross_level_pp_mth` and `prem_freq_load_mth` at the due month of its year, `prem_due_mth(k)`, where it read the column and `prem_freq_load()`; the *Beitragssumme* sums the schedule.
- **Basis' premium:** `prem_gross_pp(k)` reads `prem_gross_level_pp_mth(12 k)` at the start of the policy year, `prem_pp(k)` the loading `prem_freq_load_mth(12 k)`, and the *Beitragssumme* the premium of the month at the start of every policy year from inception, `12 u - clock_offset_mth()`, the single premium at conclusion.
- **FRV's events and premium:** `pup_start_mth()` is `duration_mth(event_t(pup_m()))`, `topup_pp` and `withdrawals_pp` fall on `event_falls`, `check_acq_charge_resid` counts to `event_t(pup_m()) - 1` and the *Zuzahlung* on `event_in_effect`; `pup_month`, `topup_month` and `wd_month` are removed, and policy month 1 is an event month. FRV's `prem_gross_level_pp()` (`Override reason:`) is the premium of a year its instalments make, and the new `prem_charged_inst_level_pp_mth(t)`, which `prem_charged_inst_pp` reads, the stated instalment changed by the core's hook of the premium, a change's premium of a year over `instalments_mth(t)`.
- **RLV's sum, premium and frequency:** `benefit_pp(t)` and `benefit_paid_pp(t)` on `sum_assured_mth(t)`, so the annual tariff and the reserve read the sum at `12 y`; `prem_pp` and `prem_rebate_pp` on `prem_gross_level_pp_mth` and `prem_freq_load_mth` at the new `prem_year_start_mth(t)`, the start of the policy year; the instalments over `instalments_mth(t)`; the core's `is_instalment_due(t)` on `prem_cycle_mth(t)`. Read cells of the class's event columns: `schedule_change_m()`, `smoker_change_m()`, `convert_m()`.
- **RV's paid-up state at the valuation date:** `pup_at_valuation()`, the core's `is_prem_paid_up(t_start())`, a *Beitragsfreistellung* before the valuation date, in the first projected year or `prem_status` = `paid_up`; `pup_converts()`, an election that converts in the frame, which the reset of `av_pp` and `spread_diff_pp` and the uplift `pup_uplift` ask; `pup_value_pp()`, on the state the account of the valuation date; `pup_annuity_mth_pp()`, the *beitragsfreie Rente*, the core's new read cell `paid_up_annuity_pp_init()` over 12 where it is above 0, else the paid-up value at the guaranteed factor; `pup_cashout()` tests it and is false on the state. RV carries `paid_up_annuity_pp_init`, and its schema point 20 states the value of point 6 there, 0.0.
- **Tests:** `tests/test_event_form.py`, in the `--ignore` list of the slim set in `README.md`, the oracle the task names: per case a scratch copy of the core and the product with an event, a hook of the premium put into the product's `Projection` for one shipped point or a shipped point changed, run beside the product as shipped; the frame of no other point changes, the quantity of the case is the shipped one in every month before the event's and another one in it, and a copy whose hook agrees no change writes the shipped file. `CORE_CELLS` in `tests/test_core.py` lists the new core cells.

**Decisions**

1. *The loading of a changed frequency is a cell of the core.* RV, Basis and RLV load the year's premium for the frequency; read at the month the premium is struck in, the loading follows the frequency in force there, so it stands beside `instalments_mth` and `prem_cycle_mth` as `prem_freq_load_mth`, and KLV's cell of the name, built before by a rule, is its override.
2. *A year's premium at the month it is struck in.* RV reads the cells at the due month of the year, so a change acts from the first premium due at or after its event month; Basis reads them at the start of the policy year, as the task names it. The *Beitragssumme* of both, the sum of the premiums as written, takes the agreed changes from inception: it is struck on the contract's terms, and an agreed change is one of them; so before the event's month no premium changes, while the *Zillmerung* on the *Beitragssumme* may.
3. *The paid-up state of the valuation date has no past in the frame.* The task makes a *Beitragsfreistellung* up to the valuation date and `prem_status` = `paid_up` one state; an election in the first projected year, whose paid-up row is the first one, joins it, so that the paid-up value of each stands on the account of the valuation date. Its cash-out would fall at the end of the year before the paid-up one, before the frame, and the point states a contract in force, so none falls; a later election on a contract paid-up already acts in no month.
4. *The beitragsfreie Rente of RV.* RV has no paid-up annuity of its own beside the account; the annuity the paid-up value buys at the guaranteed factor, which the cash-out tested, is the cell `pup_annuity_mth_pp()`, monthly, and the column, an annual amount, enters it over 12. It feeds the cash-out test alone: how the paid-up annuity of the valuation date bounds the annuity at the *Rentenbeginn* is a rule.
5. *The rhythm of the frequency in force is the core's.* RLV's instalments follow a changed frequency only if `prem_due` does; its rhythm is the core's `is_instalment_due(t)`, which BU and Pflege read too, so the cell reads `prem_cycle_mth(t)`, the rhythm of the frequency in force, in all three; on the neutral values it is `prem_cycle()`.
6. *RLV's annual tariff at the start of the year.* The task names the start of the year; the premium and the loading of a year are read at its first month, `prem_year_start_mth(t)`, not at its main due date, and the sum of the tariff at `benefit_pp(12 y)`, which the tariff read already. That a changed sum re-strikes the equivalence premium from inception follows; the price of an increase is a rule.
7. *The read cells of RLV's events* stand in RLV's `Projection`, the columns being the class's; no formula reads them, so none is carried.
8. *FRV's premium of a year.* The core's hook of the premium holds premiums of a year; FRV states an instalment, so its `prem_gross_level_pp()` is the instalment times the instalments, and a change reaches the instalment over the instalments of its month. A rule that writes the hook in the core, a factor on `prem_gross_level_pp()`, so changes FRV's instalment by that factor; the stated instalment is kept to the bit where no change is in effect.
9. *An event of FRV before the valuation date.* A *Zuzahlung* or *Teilentnahme* of a past month falls in no month (the core's `event_falls`); the past *Beitragsfreistellung* holds from its month, also in the past, through the core's state of a month, as the hook of every product does.
10. *The checks* (departure 5): before and after every commit the comparison with the parent commit for all ten products, each `hash equal`; every commit touched `tests/`, so before each the full suite in six processes, one test file each, red in the eight tests named red before the block and in no other; before each commit the runner under both engines on the product it touched, with the same hash and every check true; at the end of the block the core quota (`tests/test_core_quota.py`), green. In the full run before the commit of Pflege tests of `tests/test_measure_marginal.py` failed beside the eight; the file alone passed, so the run counts as green (departure 5).

**What stays open**

- BU's and Pflege's `prem_due` follow the rhythm of a changed frequency through `is_instalment_due`, their instalment amounts the constant frequency (`docs/core.md`, "The agreed events", "What stays open").
- RLV's *Beitragssumme*, acquisition cost, *Zillmerung* and the reserve's net premium read the constant premium; a changed sum re-strikes the equivalence premium from inception.
- The read cells `schedule_change_m`, `smoker_change_m` and `convert_m` are read by no formula; the columns stay uncarried.
- FRV's rhythm of the instalments and its acquisition window read the constant frequency, `prem_cycle()` and `acq_instalments()`; a change of the frequency changes the instalment's amount only.
- Basis' *Zuzahlung* `zuz_pp` and its *Beitragsdynamik* read the column `dyn_rate` and the constant `zuzahlung_pp`; no hook changes them.
- RV's *beitragsfreie Rente* of the valuation date is read by no cash flow, and RV's other paid-up values (`paid_up_si_init`, `paid_up_m_init`) by no formula.
- The products of the classes not named (KLV beside its own rules, Riester, Index, BU, Pflege, Sofort) read the constants of the premium and the frequency.

### Block 18: the surplus streams in four products

Asked for: the products RV, Basis, FRV and RLV connected to the surplus in streams of block 9 (`docs/core.md`, "The surplus streams"), one commit each: RV's `surplus_use()` an override with the check of the uses it computes, `ansammlung`, every other value an error with its name, where it computed every value as `ansammlung`; Basis, the interest surplus as a stream beside the credit, at `max(0, decl_rate - rechnungszins)` on the account after the premium, the credit staying `max(rechnungszins, decl_rate)` and taking the risk and the cost stream only where one is not 0. All rates of the risk and the cost surplus stay 0 in the core; a summand 0 is not added where `0.0` against `-0.0` could change a bit. The comparison with the parent commit was run before and after every commit, for all ten products.

**What is built** (`docs/core.md`, "The surplus streams")

- **RV's use:** `surplus_use()` overrides the core's read cell, `ansammlung` the one use RV computes, every other value of the class's list a `ValueError` that names it; `bonus_credited_pp(k)`, the cell of the use, reads it in every period. RV carries `surplus_use`, and its schema point 19 states the value of point 5 there, `ansammlung`.
- **Basis' streams:** `surplus_int_rate(k)`, `max(0.0, decl_rate(k) - int_rate("res"))`, and `surplus_int_base_pp(k)`, `av_pp_at(k, "AFT_PREM")`, override the core's terms (`Override reason:`); `av_pp_at(k, "AFT_INT")` adds `surplus_risk_pp(k)` and `surplus_cost_pp(k)` to the credit at `cred_rate(k)`, each where it is not 0.
- **Tests:** `tests/test_surplus_flows.py`, in the `--ignore` list of the slim set in `README.md`, the oracle the task names: per case a scratch copy of the core and the product with a fixture, run beside the product as shipped: RV's point 1 stating `bonusrente` ends with the error that names it and every other point runs; a model whose point states `bonus` raises it in the cell of the use; on every shipped point RV computes the *Ansammlung*; a copy of Basis with a rate and a base of the risk surplus runs, every check true, and in a model with them the account of every paying point takes exactly the rate times the base on top of the credit. `tests/test_core_surplus.py` holds Basis' interest stream to its rate on its base and the credit to the credited rate on every shipped point. `CORE_CELLS` in `tests/test_core.py` lists the overrides.

**Decisions**

1. *Where RV's check is read.* The cell of the use, `bonus_credited_pp(k)`, reads `surplus_use()` before anything else, in every period, also after *Rentenbeginn*, where the credit is 0: every point reads it in its frame, so no point of another use is computed as an *Ansammlung*.
2. *A value outside the class's list.* `bonus` is no value of RV's list, and the check of the model points refuses a table that states it before any formula; the case of `bonus` is therefore a model whose `model_point()` states it, the case of a run the value `bonusrente` of the list.
3. *The schema point.* RV's schema point 19 stated `bonusrente`, which the check now refuses; it states `ansammlung`, the value of the point it descends from, as the commit that first reads a column sets the schema points right.
4. *Basis' risk and cost stream go to the paying account.* The streams are per policy, so they enter `av_pp_at`, the account per paying policy; the premium-free block `av_pu_at` is held at fund level and takes none. Basis has no base of its own for either stream, so a rule gives both rate and base; the base of the interest stream is the account the credited rate applies to.
