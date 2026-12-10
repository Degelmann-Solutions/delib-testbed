# Technical Notes

**Status:** Draft, 2026-08-29 (access date for every citation below).

**Scope note.** These notes specify a reference liability cash-flow projection model — model name
**`Riester_DE_S`**, **monthly** grid over an annual contract — for the standardized composite German **klassische
Riester-Rentenversicherung** defined in `product-spec.md` (same directory). This is not any single
insurer's product; **no carrier level was established at any house for any year** — three retrieved
wordings now fix the *shapes* [S2] [S4] [S6], but one tariff is not a market — so every carrier
parameter below is **[std]** and every statutory one is cited. **These notes were drafted with no
retrieval and no search available and have since been re-verified against the primary documents**:
every statutory citation below was checked against the canonical XML, and twenty-six of the
forty-two entries in `sources.md` now record `Retrieved: yes`. [S#]/[R#] tags refer to that source
list (numbering carried from `_research/riester_rente.md`; frozen); [REG-R#] tags refer to the
cross-product reference library `references/regulatory-and-actuarial-references.md` (its own frozen
R1–R56 numbering). [unverified] now marks a claim this re-verification did **not** reach — a carrier
level, a market figure, a behavioural rate, a historic vintage. Parameter values are identical to
those in
`product-spec.md`. Cells names, model-point columns and CSV headers are English `lower_snake_case`;
German terms of art keep their German form in prose.

---

## Model scope and conventions

- **Purpose.** Project **gross best-estimate liability cash flows, undiscounted** — the saver's
  *Eigenbeitrag*, the state *Zulage*, death, surrender, transfer, lump-sum, commutation and annuity
  benefits, expenses and commission — for a single-policy model point on an expected
  (probability-weighted) basis, together with the two state variables that make the product what it
  is: the account (*Deckungskapital* plus *Überschussguthaben*) and the **Beitragsgarantie
  accumulator**. Discounting, the *Deckungsrückstellung*, the *Zinszusatzreserve*, Solvency II
  technical provisions, the risk margin and capital are **out of scope** and are referenced rather
  than specified (see *Valuation and reserve pointers*).
- **Projection grid: monthly, over a contract that is annual.** The model runs on **two clocks**
  and the argument of a cells says which. `t` counts **projection months** from the valuation date
  and is **0-based**: `t = 0 … proj_len() − 1` with `proj_len() = 12 × proj_len_y()`.
  `k = proj_year(t) = t // 12` counts **projection years** and is the annual-step model's own `t`.
  The contractual contract year is `duration_y(k) + 1 = duration_init + k + 1`, which is `k + 1`
  only on a point projected from its own inception (`duration_init = 0`). The
  valuation date is **1 January 2027** (`valuation_year`, an item of the core file `param_core.csv`) [std] — the first day on which the product is closed to new
  business [REG-R44] — every point carries its year of issue `issue_year = 2027 − duration_init`, so
  `calendar_year_y(k) = 2027 + k` and the calendar year steps on the anniversary. The contract is annual in every
  respect the annual clock carries: the Zulage is an annual entitlement determined on a calendar
  year and paid once by the ZfA [R9] [R10] [R11], the *Überschuss* is declared annually, the two
  charges and the interest credit fall once a year, and the *Beitragsgarantie* is tested once. The
  *Eigenbeitrag* keeps it too, because the *Ratenzuschlag* prices a fractionated payment mode by
  loading the **amount** rather than by moving the contribution year.
- **What the monthly clock is for.** The in force, the three decrements, the claims, the expenses,
  the commission and the *Rente* instalments. The decrements carry the library's two speeds —
  `mort_rate`, `lapse_rate` and `transfer_rate` are the **annual** rates of the year the month falls
  in, `mort_rate_mth`, `lapse_rate_mth` and `transfer_rate_mth` the geometric twelfths the
  recursion applies — so twelve months compound back to each annual rate exactly and `pols_if(12k)`
  is the annual-step model's `pols_if(k)` to the last bit. The whole accumulation is therefore
  unchanged, and what the grid buys is the **monthly** *Leibrente* the AltZertG requires, together
  with a dated split of the three accumulation exits; both are quantified below.
- **`proj_len()` is the number of projected periods**, the exclusive end of the frame, per the
  library ruling asserted in `tests/test_model_conventions_de.py`:
  `result_cf().index[-1] == proj_len() − 1` and `len(result_cf()) == proj_len()`.
  `proj_len_y() = omega_age() − age(0)`, with `age(0) = issue_age + duration_init` and
  `omega_age() = 121`, the limiting age, the end age of the annuitant table `dav2004r_proxy` of the core's table factory, whose rate is `q = 1` at 120 **[std]**. The frame is contiguous `0 … proj_len() − 1` on every model point,
  including a point that commutes at *Rentenbeginn* and therefore carries zeros to the end — a
  uniform frame is what lets two model points be read side by side, and truncating a commuted point
  is a numbered pitfall.
- **Two phases in one projection.** `k_conv()`, the core's *Rentenbeginn* on the valuation clock (`ret_age − age(0)` unshifted), is the **conversion
  year** and `t_conv() = 12 · k_conv()` the conversion month. `is_accum(t)`, the core's `in_deferment(t)`, holds for
  `t < t_conv()`, `is_payout(t)` for `t ≥ t_conv()`, with `is_accum_y(k)` and `is_payout_y(k)` the
  annual readings. The
  accumulation recursions stop at `k_conv()`; the annuity liability runs from `t_conv()` to
  `proj_len() − 1`. A model that stops at *Rentenbeginn* has not modelled a lifelong annuity, which
  is the benefit the AltZertG requires [R1] [REG-R43].
- **Timing conventions [std].** The *Eigenbeitrag* and any unsubsidised contribution are received
  in the **first month** of the projection year; the *Zulage* earned in year `k − 1` is credited in
  that same month of year `k`, alongside that year's own contribution; charges are deducted from the
  contribution there; interest is credited at the **end** of the year on the account plus the
  year's *Sparbeitrag*; decrements act at the **end of each month**, and death, surrender and
  transfer benefits are struck on `av_total_pp(k + 1)` — the **annual** end-of-year account value,
  which is where the account is struck, so an exiting policy still takes the full year's interest
  and a contract year's exits release exactly what the annual-step model released. Conversion
  happens at `t_conv()`, after the final
  Zulage has been credited and before any payout-phase mortality. Annuity instalments are paid
  **monthly in advance**.
- **The monthly *Leibrente*, which is why the grid is monthly.** The contract pays a monthly
  *Leibrente* in advance [R1] and the *Rentenfaktor* is quoted in euro a month. The annual-step
  model these notes were first written for paid **twelve instalments as one annual amount at the
  start of the payout year**, to those alive at the start: for a life dying during the year it paid
  a full year where the contract pays only the instalments falling due, an overstatement of roughly
  `½ · q(x) · 12R` a year, about 0,16 % of the annuity at attained age 70 on the anchor's cohort. That
  approximation is gone — `annuity_month_pp()` is paid to whoever `pols_annuity_pay(t)` says is paid
  that month — and it is worth 375,82 € of the anchor's payout phase and 556,84 € of model point
  12's, which carries no *Rentengarantiezeit*. Inside a guarantee window the two grids agree **to
  the cent**, the count being fixed there. The *level* of the annuity was always right, the
  conversion factor now the core's present value on the month grid, which needs no Woolhouse correction (docs/core.md, "The Riester-Rente on the payout of the core").
- **Age basis.** Age last birthday, `age_y(k) = issue_age + duration_init + k`, stepping on the
  anniversary so the twelve months of a projection year share one rate. Riester tariffs
  are **unisex** from a 2006 vintage [R23] [REG-R34], so `sex` enters no tariff quantity of the
  generations from 2006 on: the first-order rate of the tariff, which the annuity factor, the
  *Rentenfaktor* and the reserve read, stands on the unisex blend of the rates of both sexes, 45 %
  men (`unisex_mix_male`). The generations `2002`, `2004` and `2005`, concluded before that switch,
  read the first-order rate on the insured's own sex: the item `mort_tariff_unisex` is 1 in
  `param_tariff_type.csv` and 0 for those three generations in `param_keyed.csv` (decision of the
  owner, 2026-11-30; "The tariff generations", "The annuitant table of the generations 2002 and
  2004"). The **best-estimate** decrements are read on the insured's own sex in every generation
  (values package of the table factory, open point 10).
- **Currency, sign and rounding.** EUR throughout. `net_cf(t)` is **income-positive** — contributions
  and Zulagen positive, benefits and expenses negative — with the outgo-positive orientation
  published as `liability_cf(t) = −net_cf(t)`. Intermediate values at full precision; displayed cash
  flows to the cent, `pols_if` to six decimals **[std]**.
- **Out of scope, and said so rather than left to be discovered.** No unit-linked funds and no
  rebalancing algorithm (that chassis is `fondsgebundene_rentenversicherung`); no *Auszahlungsplan
  mit Restverrentung*; no Wohn-Riester in either limb — no *Eigenheimbetrag* withdrawal decrement,
  no certified *Darlehen*, no *Wohnförderkonto* [R13] [R19]; no *Berufsunfähigkeits-*
  *Zusatzversicherung* liability (only the guarantee carve-out its premium creates); no
  *Versorgungsausgleich*; no surplus in payment; no *Günstigerprüfung* and no policyholder tax of
  any kind; and no apportionment of investment return between the two contribution pools, which a
  real *Leistungsmitteilung* must perform [R12].

---

## Model inputs

Inputs are **external CSVs beside `run.py`**, in the `annuallife/TradLife_A` layout: the model folder
holds `__init__.py`, `_system.json` and the two Space directories and nothing else. `Data` holds
`input_dir()`, one reader cells per file and one `*_file` string Reference per file, takes no
parameters, and is therefore read **once per model** rather than once per model point; `Projection`
reaches it through a `data` Reference and holds no `*_file` Reference and no `input_dir`.

| File | Index columns | Value columns |
|---|---|---|
| `model_point_table.csv` | `point_id` | the 224 further columns tabulated below: the attributes of the tariff, the common columns of the schema and the eleven columns of the class the schema build added |
| `lapse_table.csv` | `policy_year` (1–60) | `lapse_rate`, `transfer_rate`, `provenance` |
| `zulage_schedule.csv` | `zulage_id`, `t` | `unmittelbar`, `n_kinder_pre2008`, `n_kinder_post2008`, `bonus`, `eligibility`, `provenance` |
| `income_schedule.csv` | `income_id`, `t` | `income`, `provenance` |
| `surplus_scenario.csv` | `scenario_id`, `t` | `decl_rate`, `provenance` |
| `prem_freq_table.csv` | `prem_freq` | `instalments` (a year, not read), `prem_freq_load`, `provenance` |
| `param_tariff_type.csv` | `item` | `value` (the table choices `mort_table` and `annuity_mort_table`, `mort_be_factor`, `unisex_mix_male`, `mort_tariff_unisex` and the tariff's scalars), `basis`, `provenance`; `expense_infl` is an item of the core file `param_core.csv` |
| `generation_table.csv` | `tariff_generation` | `first_issue_year`, `last_issue_year`, `rechnungszins`, `provenance`: the tariff generations with the window of issue years and the *Rechnungszins* of each (decision of the owner, 2026-11-27; "The tariff generations"); read by no cell |
| `param_table_keys.csv` | `item`, `tariff_generation`, `sex`, `smoker` | `value` (the table of the access, `dav1994r_proxy`), `age_shift`, `factor`, `basis`, `provenance`: the keyed access of the annuitant table `annuity_mort_table` for the generations 2002 and 2004 (decision of the owner, 2026-11-30; "The annuitant table of the generations 2002 and 2004") |
| `param_age_shift.csv` | `item`, `tariff_generation`, `sex`, `birth_year_from`, `birth_year_to` | `age_shift`, `basis`, `provenance`: the age shift by year of birth of `annuity_mort_table` for the generations 2002 and 2004, thirteen bands of birth years each (decision of the owner, 2026-11-30; "The annuitant table of the generations 2002 and 2004") |

**Every file except `model_point_table.csv` carries a per-row `provenance` column**, delib's second
ruling: a model point is a configuration, every other row is an assumption and says where its number
came from. No mortality file is read: the death rates come from the core's table factory, the
tables `dav2008t_proxy` and `dav2004r_proxy` the tariff chooses in `param_tariff_type.csv`, each a
**[std] proxy** for a proprietary DAV table that this library does not ship [REG-R47] [REG-R48]
[REG-R49], their parameters rows of `core/Core/Data/param_tables.csv`; what a replacement must
preserve is stated in assumption class (c) and in `sources.md`.

**The annuitant table of the generations 2002 and 2004 (decision of the owner, 2026-11-30).** For
the points whose `tariff_generation` is `2002` or `2004` (issue windows 2002 to 2003 and 2004 of
`generation_table.csv`), the annuitant table `annuity_mort_table` is not the generational
`dav2004r_proxy` but the period base proxy `dav1994r_proxy` (DAV 1994 R, base table, without trend,
closed at 121), read at the attained age plus an **age shift by year of birth** of
`param_age_shift.csv`: 6 years for birth years 1800 to 1900, 5 for 1901 to 1910, falling by one
year per decade to 0 for 1951 to 1960 (the reference cohort 1955), to -1 for 1961 to 1970, down to
-6 for 2011 to 2100. One year of shift means that the table is read at the attained age plus the
shift. The row of `param_table_keys.csv` is the access; the shift is added to its shift. Both the
first-order annuity factor `ann_factor()` and the best-estimate payout rate `annuity_mort_rate` read
this access, so the **Rentenbarwert, the current Rentenfaktor and the reserve in payment** of these
generations stand on the shifted base table, and the accumulation table `dav2008t_proxy` does not
change. A life of any other generation, including `2022` and every shipped point without a row,
reads `dav2004r_proxy` at age shift 0 and factor 1, as before. At the table's end, where the
attained or the shifted age reaches 120, the rate is 1. `omega_age()` stays 121 on both tables.
The first-order rate of the generations 2002 and 2004, which the same annuity factor and the
*Rentenfaktor* read, is that of the insured's own sex (`mort_tariff_unisex` 0 in `param_keyed.csv`,
see the generations above), so the shifted table is read on the own sex for these two generations.

**The accumulation table of the generations 2002 to 2007 (decision of the owner, 2026-12-01).** For
the points whose `tariff_generation` is `2002`, `2004`, `2005`, `2006` or `2007` (issue windows 2002
to 2003, 2004, 2005, 2006 and 2007 to 2011 of `generation_table.csv`), the death rates before
*Rentenbeginn* are those of DAV 1994 T, the base proxy `dav1994t_proxy` of the core's table factory,
in place of `dav2008t_proxy`. The rows of `param_table_keys.csv` for `mort_table`
give the access, at age shift 0 and factor 1 for both sexes, so the first-order rate and the best
estimate `q(t) = mort_rate_at_age(x(t)) · mort_be_factor` read the same table, with the factor 0.75
unchanged. The generations 2012 to 2022 and every shipped point without a row keep `dav2008t_proxy`.
The payout phase and its table `dav2004r_proxy`, or `dav1994r_proxy` for the generations 2002 and
2004 as above, are not touched.

### Cells vocabulary

`Data` publishes `input_dir`, `model_point_table`,
`lapse_table`, `zulage_schedule`, `income_schedule`, `surplus_table`, `prem_freq_table`
and the parameter loader `param`.

`Projection` publishes the library's shared names — **`model_point`, `proj_len`, `age`, `pols_if`,
`mort_rate`, `claims`, `expenses`, `net_cf`, `result_cf`** — plus, in the same lifelib spelling:
`pols_if_init`, `pols_if_at`, `pols_death`, `pols_lapse`, `pols_transfer`, `pols_conv`,
`pols_annuity_pay`; `mort_rate_at_age`, `annuity_mort_rate`, `birth_year`, `lapse_rate`, `transfer_rate`;
`duration`, `duration_y`, `duration_mth`, `policy_year`, `calendar_year`, `calendar_year_y`,
`proj_len_y`, `proj_year`, `is_anniv`, `prem_due`, `k_conv`, `t_conv`, `is_accum`, `is_accum_y`,
`is_payout`, `is_payout_y`; `mort_rate_mth`, `lapse_rate_mth`, `transfer_rate_mth`; `income_ref`,
`zulage_entitlement_pp`, `zulage_granted_pp`, `zulage_pp`, `zulage_cum_pp`,
`mindesteigenbeitrag_pp`, `eigenbeitrag_pp`, `eigenbeitrag_paid_pp`, `contrib_total_pp`;
`acq_charge_pp`, `admin_charge_pp`, `prem_to_av_pp`; `dk_pp`, `surplus_acct_pp`, `av_total_pp`,
`av_total_pp_at`, `av_total_at`, `int_guar_pp`, `int_surplus_pp`, `int_credited_pp`, `decl_rate`;
`guar_pp`, `guar_carve_out_pp`, `garantieluecke_pp`, `pool_gefoerdert_pp`, `pool_ungefoerdert_pp`;
`slueb_pp`, `bewres_pp`, `account_conv_pp`, `capital_conv_pp`, `garantieluecke_conv_pp`,
`ann_factor`, `rentenfaktor_curr`, `rentenfaktor_applied`, `annuity_month_pp`, `is_kleinbetrag`,
`teilkapital_pp`, `annuity_capital_pp`, `commutation_pp`, `annuity_pp`; `db_pp`, `cv_pp`,
`transfer_value_pp`, `exit_charge_pp`; `premiums`, `zulagen`, `int_credited`, `commissions`,
`liability_cf`, `result_cf_annual`; and the six `check_*` cells with their `check_*_resid`
companions — four of which take a projection **year**, because the account, the guarantee
accumulator, the conversion and the ZfA lag move once a year. `claims(t, kind)`
takes an uppercase `kind` in `{DEATH, LAPSE, TRANSFER, LUMPSUM, COMMUTATION, ANNUITY}` and produces
the `claims_<lowercase kind>` columns. **No retired name is used**: there is no `lapse_rate_ann`, no
`prem_net_pp`, no `mort_ae_factor`, no `check_pols_if`, no `claims_wd` and no bare `claims` column.

---

## Model point attributes

`model_point_table.csv` is indexed by `point_id` and carries the columns below. It is the one input
file exempt from the provenance rule, because a model point is a **configuration** rather than an
assumption. The right-hand column names the points that exercise each attribute away from its base
value; the points are described under *Worked example*.

| Attribute | Type | Meaning | Exercised by |
|---|---|---|---|
| `point_id` | int | Row key; `Projection` is parameterized by it | all |
| `sex` | enum {M, F} | Pricing and the conversion are **unisex** [R23]; the best-estimate death rates are read on the own sex | all |
| `issue_age` | int | Attained age at conclusion of the contract | all |
| `issue_year` | int | Calendar year of conclusion, `2027 − duration_init`, the completed contract years: every point opens at the 1 January 2027 valuation date, on its policy anniversary; the core's `issue_year()` reads it, and no formula calls that cell since `birth_year()` reads its own column | 2 (2027), 3 (2018) |
| `duration_m_init` | int | Completed contract **months** at the valuation date; 0 for a point projected from issue. The model counts the elapsed duration in whole years, `duration_init = duration_m_init // 12`; a value that is no multiple of 12 is accepted and computed as its completed years | 2, 6, 13 at 0 or 12 |
| `pols_if_init` | float | Policies represented; `result_cf()`'s first `pols_if` equals it exactly | all |
| `ret_age` | int | Attained age at which the payout phase starts; bounded below by 62 for a contract concluded from 2012 [R1] | 13 (at the statutory floor, 62) |
| `rechnungszins` | float | The tariff's guaranteed rate, at or below the *Höchstrechnungszins* of the vintage [R22] [REG-R15] | 3 (0,90 %), others 0,25 % |
| `beitragssumme` | EUR | The *Beitragssumme* fixed at conclusion; the acquisition-charge and initial-commission base | all |
| `contrib_form` | enum {mindest, fixed} | `mindest` recomputes the § 86 amount every year; `fixed` is a level contractual contribution | 5, 8 |
| `contrib_fixed_pp` | EUR p.a. | The level contribution under `fixed`; 0 under `mindest` | 5 (60,00), 8 |
| `contrib_ratio` | float | Fraction of the *Mindesteigenbeitrag* actually paid; drives the proportional Kürzung [R10] | 7 (0.50) |
| `contrib_extra_pp` | EUR p.a. | Unsubsidised contribution above the § 10a ceiling; enters the account **and** the guarantee, draws no Zulage [R12] | 8 (900,00) |
| `rider_prem_pp` | EUR p.a. | Contribution applied to a biometric rider. **Not a cash flow of this model**; it appears only in the guarantee carve-out, capped at 20 % of total contributions [REG-R43] | 9 (400,00) |
| `income_id` | str | Key into `income_schedule.csv` | all |
| `income_init` | EUR | Contribution-liable earnings in the calendar year **before** the projection starts; the reference income for `t = 0` | all |
| `zulage_id` | str | Key into `zulage_schedule.csv` | all |
| `zulage_init_pp` | EUR | The Zulage credited at `t = 0`, earned in the year before it | 6 (375,00, including the bonus) |
| `prem_freq` | enum {annual, half_yearly, quarterly, monthly} | Payment frequency; keys `prem_freq_table.csv` | 3, 4, 6, 7, 10, 13 |
| `pup_m` | int | The first paid-up contract **month** (*Beitragsfreistellung*), counted from 1 from inception; **0 = never**. The model counts the election as the 0-based period index from which contributions stop, `bfs_year = (pup_m − 1 − duration_m_init) // 12`, **−1** for never, because `0` is the first projected period; a month inside a projection year is rounded down to the start of that year, and a month before the valuation date gives 0 | 10 (49, `bfs_year = 3`) |
| `av_pp_init` | EUR | *Deckungskapital* at the valuation date, before the premium arrears are set off and the manual correction is added; the account opens at `av_open_pp()` = `av_pp_init` less `arrears_pp_init` plus `manual_adj_pp_init`, floored at 0 | all |
| `av_sur_pp_init` | EUR | *Überschussguthaben* at the valuation date | all |
| `guar_pp_init` | EUR | *Beitragsgarantie* accumulator at the valuation date | all |
| `teilkapital_share` | float | Elected *Teilkapitalauszahlung*, 0 to the statutory 0.30 [R1] | 12 (0.00) |
| `rf_guar_pp` | float | Guaranteed *Rentenfaktor*, € of monthly annuity per 10 000 € of capital, struck at inception | all |
| `guarantee_period_m` | int | *Rentengarantiezeit* in **months** from *Rentenbeginn*, over which payments continue to beneficiaries; 0 = none. The model counts it in months on the core's window `is_guarantee_running` | all at 120 but 12 (0) |
| `scenario_id` | str | Key into `surplus_scenario.csv`; names the `decl_rate` path | 11 (`low`) |
| `policy_id` | str | The carrier's reference of the policy, for reporting. Here the text `RIE-` and the `point_id` in six digits | all, derived |
| `tariff_id` | enum {konto_rentenfaktor, garantierente, garantierente_rentenfaktor, klassik_fonds, hybrid_statisch, hybrid_dynamisch, sofortrente, auszahlungsplan} | The tariff within the product class. Neutral value `konto_rentenfaktor` on every point | none |
| `tariff_generation` | enum {1942, 1967, 1987, 1994, 2000, 2002, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2012, 2013, 2014, 2015, 2017, 2018, 2022, 2025} | The tariff generation, a feature of its own and not derived from the year of issue by the model; no formula reads it. Neutral value `2022` of the schema. On the shipped points it is the generation of `generation_table.csv` whose window of issue years holds the point's `issue_year` (decision of the owner, 2026-11-27, "The tariff generations" below): `2022` on every other point, `2017` on points 3 and 16 (issue 2018), `2017` on points 5 and 18 (issue 2021); a schema point carries it from the point it descends from | none |
| `tariff_tier` | enum {einzel, kollektiv} | Individual or group tariff. Neutral value `einzel` on every point | none |
| `tariff_line` | enum {standard, basis, komfort, premium} | The line of the tariff, from basic to premium cover. Neutral value `standard` on every point | none |
| `layer` | enum {private, basis, riester, direct, reinsured} | The layer of old-age provision the contract belongs to. Neutral value `private` on every point | none |
| `pension_commitment` | enum {none, bolz, bzml} | The form of the occupational pension commitment behind a direct insurance. Neutral value `none` on every point | none |
| `net_tariff` | int, 0 to 1 | 1 for a tariff without acquisition commission, 0 otherwise. Neutral value `0` on every point | none |
| `sales_channel` | enum {standard, makler, direkt} | The sales channel. Neutral value `standard` on every point | none |
| `collective_id` | enum {none, rahmen_a, rahmen_b} | Key of the group agreement the contract stands under. Neutral value `none` on every point | none |
| `surplus_group` | enum {standard, gruppe_a, gruppe_b} | Key of the surplus group of the contract. Neutral value `standard` on every point | none |
| `special_terms_id` | enum {none, sonder_a, sonder_b} | Key of special terms agreed for the contract. Neutral value `none` on every point | none |
| `benefit_exclusion_id` | enum {none, ausschluss_a, ausschluss_b} | Key of an agreed exclusion of benefits. Neutral value `none` on every point | none |
| `contract_id` | str | The contract the slice belongs to; the policy reference where the contract has one slice. Here the point's `policy_id` | all, derived |
| `slice_no` | int ≥ 1 | Number of the slice within the contract, from 1. Neutral value `1` on every point | none |
| `slice_kind` | enum {stamm, dynamik, zuzahlung, nachversicherung, beitragserhoehung, uebertragung, versorgungsausgleich, zulage, verlaengerung, verrentung, entnahme_ausgleich, auffuellung, bonus} | What gave rise to the slice. Neutral value `stamm` on every point | `stamm_factor()`, through `is_stamm_slice()` (section "Expenses and the cash flow statement") |
| `increment_basis` | enum {inception, current} | Whether an increase is priced on the basis at inception or on the current one. Neutral value `inception` on every point | none |
| `host_policy_id` | str, or `-` for empty | The policy a rider contract is attached to. Neutral value `-` on every point | none |
| `coinsurance_share` | number, above 0 to 1 | The share of the contract this carrier holds in a coinsurance. Neutral value `1.0` on every point | none |
| `issue_month` | int, 1 to 12 | Calendar month of issue. Neutral value `1` on every point | none |
| `birth_year` | int ≥ 0 | Calendar year of birth of the insured life, the cohort the generational annuitant table is read at, through the core's `birth_year()`. `issue_year − issue_age` on every point | all, derived |
| `birth_month` | int, 1 to 12 | Calendar month of birth of the insured life. Neutral value `1` on every point | none |
| `main_due_month` | int, 1 to 12 | Calendar month of the main premium due date. Neutral value `1` on every point | none |
| `contract_date_offset_m` | int | Months between the technical start and the contract date. Neutral value `0` on every point | none |
| `tax_start_year` | int ≥ 0 | Calendar year the contract counts from for tax purposes. Here the point's `issue_year` | all, derived |
| `smoker` | enum {-, N, R, N10, NN} | Smoker status of the insured life; - where the tariff does not ask. Neutral value `-` on every point | none |
| `lives` | int, 1 to 2 | Number of insured lives. Neutral value `1` on every point | none |
| `issue_age2` | int ≥ 0 | Age of the second life at issue, in years. Neutral value `0` on every point | none |
| `birth_year2` | int ≥ 0 | Calendar year of birth of the second life. Neutral value `0` on every point | none |
| `birth_month2` | int, 1 to 12 | Calendar month of birth of the second life. Neutral value `1` on every point | none |
| `sex2` | enum {M, F} | Sex of the second life. Here the point's `sex` | all, derived |
| `smoker2` | enum {-, N, R, N10, NN} | Smoker status of the second life. Neutral value `-` on every point | none |
| `joint_form` | enum {first, last, survivor} | How two lives are joined: benefit on the first death, on the last death or to the survivor. Neutral value `first` on every point | none |
| `life2_alive_init` | int, 0 to 1 | 1 while the second life is alive at the valuation date, 0 otherwise. Neutral value `1` on every point | none |
| `occupation_class` | enum {standard, BG1, BG2, BG3, BG4, BG5} | Key of the occupation class. Neutral value `standard` on every point | none |
| `sum_assured` | number ≥ 0 | The sum insured at issue. Neutral value `0.0` on every point | none |
| `policy_term_m` | int ≥ 0 | The policy term in months; 0 where the class has none. Neutral value `0` on every point | none |
| `prem_term_m` | int ≥ 0 | The premium payment term in months. Neutral value `0` on every point | none |
| `prem_form` | enum {regular, single, combined} | The premium form: regular, single or both combined. Neutral value `regular` on every point | none |
| `prem_gross_level_pp` | number ≥ 0 | The agreed level premium of a year per policy. Neutral value `0.0` on every point | none |
| `prem_current_pp` | number ≥ 0 | The premium of a year as currently paid; 0 for the premium the model derives. Neutral value `0.0` on every point | none |
| `prem_employer_share` | number, 0 to 1 | The share of the premiums the employer has financed. Neutral value `0.0` on every point | none |
| `premium_pattern_id` | enum {level, steigend_a, fallend_a} | Key of the premium pattern over the term. Neutral value `level` on every point | none |
| `int_step_id` | enum {none, treppe_a, treppe_b} | Key of a stepped technical interest rate. Neutral value `none` on every point | none |
| `payout_plan_id` | enum {none, plan_a, plan_b} | Key of a plan of part payments by date and share. Neutral value `none` on every point | none |
| `benefit_schedule_id` | enum {konstant, linear_fallend, annuitaet_fallend_3pct} | Key of the schedule of the sum insured over the term. Neutral value `konstant` on every point | none |
| `benefit_scale_id` | enum {none, all_or_nothing, delib_std, bahr} | Key of the scale that gives the share of the benefit by degree. Neutral value `none` on every point | none |
| `death_benefit_form` | enum {account, none, premium_refund} | The form of the death benefit before the annuity starts. Neutral value `account` on every point | none |
| `risk_rider_sum` | number ≥ 0 | The sum insured of a term rider. Neutral value `0.0` on every point | none |
| `rating_factor` | number ≥ 0 | Multiplier of the risk premium for a substandard risk; 1 at standard rates. Neutral value `1.0` on every point | none |
| `rating_add_permille` | number ≥ 0 | Additive extra mortality in per mille of the sum. Neutral value `0.0` on every point | none |
| `rating_age_shift` | int | Age shift in years for a substandard risk. Neutral value `0` on every point | none |
| `rating_end_m` | int ≥ 0 | Last policy month with the rating; 0 for never ending. Neutral value `0` on every point | none |
| `rating_kind` | enum {none, medical, occupation, both, unknown} | The reason for the rating. Neutral value `none` on every point | none |
| `accident_rider_sum` | number ≥ 0 | The sum insured of an accidental death rider. Neutral value `0.0` on every point | none |
| `di_waiver` | int, 0 to 1 | 1 where a waiver of premium on disability is insured, 0 otherwise. Neutral value `0` on every point | none |
| `di_rider_annuity` | number ≥ 0 | The annual annuity of a disability rider. Neutral value `0.0` on every point | none |
| `ci_share` | number, 0 to 1 | The share of the sum paid early on a critical illness. Neutral value `0.0` on every point | none |
| `care_rider_annuity` | number ≥ 0 | The annual annuity of a long-term care rider. Neutral value `0.0` on every point | none |
| `survivor_rider_annuity` | number ≥ 0 | The annual annuity of a survivors' rider. Neutral value `0.0` on every point | none |
| `surplus_use` | enum {ansammlung, fonds} | How the surplus is used before a benefit phase. Neutral value `ansammlung` on every point | none |
| `surplus_use_next` | enum {ansammlung, fonds}, or `-` for empty | The use of surplus from the switch month on. Neutral value `-` on every point | none |
| `surplus_switch_m` | int ≥ 0 | Policy month from which the use of surplus changes; 0 for never. Neutral value `0` on every point | none |
| `surplus_use_payout` | enum {none, bonusrente, rentenzuwachs, konstant, bar} | How the surplus is used while a benefit is paid. Neutral value `none` on every point | none |
| `bonus_si_init` | number ≥ 0 | The bonus sum already allotted at the valuation date. Neutral value `0.0` on every point | none |
| `term_bonus_pp_init` | number ≥ 0 | The terminal bonus entitlement per policy at the valuation date. Neutral value `0.0` on every point | the stated entitlement of the *Schlussüberschussanteil* in `slueb_pp()` (section "Conversion at *Rentenbeginn*"), and the pro-rata share paid on a death or surrender before *Rentenbeginn* in `term_bonus_exit_pp()` (section "The pro-rata terminal bonus on an exit") |
| `bonus_res_pp_init` | number ≥ 0 | The reserve of the bonus per policy at the valuation date. Neutral value `0.0` on every point | 18 (section "The allotted bonus annuity") |
| `bonus_annuity_pp_init` | number ≥ 0 | The annual bonus annuity already allotted to a deferred annuity. Neutral value `0.0` on every point | 18 (section "The allotted bonus annuity"), and the bonus reserve paid on a death or surrender before *Rentenbeginn* in `bonus_capital_exit_pp()` (section "The bonus reserve on an exit") |
| `risk_bonus_pct` | number ≥ 0 | The bonus on the risk benefit in per cent. Neutral value `0.0` on every point | none |
| `bwr_key_init` | number ≥ 0 | The key by which valuation reserves are allotted, at the valuation date. Neutral value `0.0` on every point | none |
| `sockel_pp_init` | number ≥ 0 | The base amount of the participation in the valuation reserves per policy at the valuation date, set against the allotment. Neutral value `0.0` on every point | none |
| `prem_status` | enum {paying, complete, paid_up, arrears, waiver, deferred, paused} | The premium side of the contract's status, read by the core's `prem_status_mth`, the state of a month, which the contribution cells read through the core's `prem_flow_share_y(k)`, the share of the year's instalments due in a month in which the contribution flows, `prem_flows` (`docs/core.md`, "The status and the phases"). Here `paying` on every point | all, derived |
| `claim_status` | enum {none, call_phase, annuity, guarantee_runoff} | The benefit side of the contract's status, the phases included. Neutral value `none` on every point | none |
| `res_tariff_pp_init` | number | The reserve on the tariff basis per policy at the valuation date; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `res_claim_pp_init` | number ≥ 0 | The reserve of a benefit in payment per policy; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `prem_cum_pp_init` | number ≥ 0 | The premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `topup_cum_pp_init` | number ≥ 0 | The top-ups paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `prem_rider_cum_pp_init` | number ≥ 0 | The rider premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `wd_cum_pp_init` | number ≥ 0 | The withdrawals taken per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_si_init` | number ≥ 0 | The paid-up sum insured at the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_annuity_pp_init` | number ≥ 0 | The paid-up annual annuity at the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_m_init` | int ≥ 0 | Months since the contract was made paid-up. Neutral value `0` on every point | none |
| `reinstate_count_init` | int ≥ 0 | Number of reinstatements up to the valuation date. Neutral value `0` on every point | none |
| `arrears_pp_init` | number ≥ 0 | The premium arrears per policy at the valuation date (*Beitragsrückstand*), set off once against the opening *Deckungskapital*, `av_open_pp()` ("Premium arrears set off against the account"). Neutral value `0.0` on every point; point 19 carries 100,00 € | `av_open_pp()` |
| `deferred_prem_pp_init` | number ≥ 0 | The deferred premiums per policy still owed at the valuation date. Neutral value `0.0` on every point | none |
| `deferral_m_left` | int ≥ 0 | Months the premium deferral still runs. Neutral value `0` on every point | none |
| `deferral_interest` | int, 0 to 1 | 1 where deferred premiums bear interest, 0 otherwise. Neutral value `0` on every point | none |
| `deferral_instalments_left` | int ≥ 0 | Months of repayment of deferred premiums still to come. Neutral value `0` on every point | none |
| `pause_m_left` | int ≥ 0 | Months the premium pause still runs. Neutral value `0` on every point | none |
| `pause_m_used_init` | int ≥ 0 | Months of premium pause already used. Neutral value `0` on every point | none |
| `pause_effect` | enum {benefit, term, reserve, fund, premium, guarantee_new_basis, guarantee_unchanged} | What a premium pause reduces or changes. Neutral value `benefit` on every point | none |
| `loan_pp_init` | number ≥ 0 | The policy loan per policy at the valuation date. Neutral value `0.0` on every point | none |
| `loan_rate` | number ≥ 0 | The interest rate of the policy loan. Neutral value `0.0` on every point | none |
| `prem_deposit_pp_init` | number ≥ 0 | The premium deposit per policy at the valuation date. Neutral value `0.0` on every point | none |
| `admin_res_pp_init` | number ≥ 0 | The reserve for administration expenses per policy at the valuation date. Neutral value `0.0` on every point | none |
| `res_topup_pp_init` | number ≥ 0 | The strengthening of the reserve per policy at the valuation date. Neutral value `0.0` on every point | none |
| `acq_open_pp_init` | number ≥ 0 | The acquisition cost per policy not yet amortised; 0 for the amount derived from the duration. Neutral value `0.0` on every point | none |
| `acq_m_left_init` | int ≥ 0 | Months over which the open acquisition cost is still amortised. Neutral value `0` on every point | none |
| `dyn_objections_init` | int ≥ 0 | Number of indexation steps declined up to the valuation date. Neutral value `0` on every point | none |
| `nv_count_init` | int ≥ 0 | Number of guaranteed insurability increases already taken. Neutral value `0` on every point | none |
| `nv_sum_used_init` | number ≥ 0 | The sum of guaranteed insurability increases already taken. Neutral value `0.0` on every point | none |
| `claims_count_init` | int ≥ 0 | Number of claims up to the valuation date. Neutral value `0` on every point | none |
| `transfer_in_pp_init` | number ≥ 0 | The capital transferred in from another provider per policy. Neutral value `0.0` on every point | none |
| `transfer_in_guar_pp_init` | number ≥ 0 | The guaranteed part of the capital transferred in per policy. Neutral value `0.0` on every point | none |
| `other_annuity_pp` | number ≥ 0 | The annual annuity from other contracts that counts towards a threshold. Neutral value `0.0` on every point | none |
| `manual_adj_pp_init` | number, may be negative | A manual correction of the contract value per policy (*Altlast der Bestandsführung*), hand-booked, credited to the account at the valuation date, positive or negative, and added in `av_open_pp()` before the floor at 0 ("Manual correction added to the opening account"). Neutral value `0.0` on every point | `av_open_pp()` |
| `bfz_share` | number, 0 to 1 | The share of the contract made paid-up. Neutral value `1.0` on every point | none |
| `reinstate_m` | int ≥ 0 | Policy month of the reinstatement; 0 for never. Neutral value `0` on every point | none |
| `dyn_rate` | number ≥ 0 | The annual rate of the agreed indexation of the premium. Neutral value `0.0` on every point | none |
| `dyn_end_m` | int ≥ 0 | Last policy month with indexation; 0 for never ending. Neutral value `0` on every point | none |
| `dyn_form` | enum {premium, benefit} | Whether the indexation is set on the premium or on the benefit. Neutral value `premium` on every point | none |
| `dyn_step_form` | enum {annual, triennial} | The rhythm of the indexation steps. Neutral value `annual` on every point | none |
| `topup_m` | int ≥ 0 | Policy month of the top-up (*Zuzahlung*), counted from 1; 0 for never. Neutral value `0` on every point | `topup_year()`, `account_move_columns()` (section "The agreed Zuzahlung") |
| `topup_amount` | number ≥ 0 | The amount of the top-up per policy. Neutral value `0.0` on every point | `topup_pp()`, `account_move_columns()` (where with `topup_m`) |
| `topup_effect` | enum {term, benefit, fund, new_slice, prem_buyout, guarantee_new_basis, guarantee_unchanged} | What the top-up raises or changes. Neutral value `benefit` on every point; read by no formula of this product, since a *Zuzahlung* after *Rentenbeginn* has no effect and the rule does not ask the contribution state | none |
| `nv_m` | int ≥ 0 | Policy month of the guaranteed insurability increase; 0 for never. Neutral value `0` on every point | none |
| `nv_sum` | number ≥ 0 | The sum or annual annuity of the increase. Neutral value `0.0` on every point | none |
| `nv_end_age` | int ≥ 0 | Age at which the guaranteed insurability ends. Neutral value `0` on every point | none |
| `wd_m` | int ≥ 0 | Policy month of the withdrawal, counted from 1; 0 for never. Neutral value `0` on every point | `wd_year()`, `account_move_columns()` (section "The agreed withdrawal of capital") |
| `wd_amount` | number ≥ 0 | The amount of the withdrawal. Neutral value `0.0` on every point | `wd_pp()`, `account_move_columns()` (where with `wd_m`) |
| `call_from_m` | int ≥ 0 | Policy month from which the benefit may be called; 0 for never. Neutral value `0` on every point | none |
| `extend_term_m` | int ≥ 0 | Months by which the *Rentenbeginn* is moved later from the agreed extension, so the deferment and the savings phase run that much longer. Read by `payout_start_mth()` through the core's `deferment_extension_m()`; 0 for none. Neutral value `0` on every point | none |
| `extend_m` | int ≥ 0 | Policy month from which the extension holds; 0 for never. The extension acts only if this month is not past and lies before the agreed *Rentenbeginn*. Read by `deferment_extension_m()`. Neutral value `0` on every point | none |
| `annuitize_share` | number, 0 to 1 | The share of the capital taken as an annuity. Here one less the point's `teilkapital_share` | all, derived |
| `change_m` | int ≥ 0 | Policy month of an agreed change of the contract; 0 for never. Neutral value `0` on every point | none |
| `prem_freq_next` | enum {annual, half_yearly, quarterly, monthly}, or `-` for empty | The premium payment frequency from the change month on. Neutral value `-` on every point | none |
| `prem_adj_m` | int ≥ 0 | Policy month of a premium adjustment, counted from 1; 0 for never. Neutral value `0` on every point | `prem_adj_factor_k(k)` (section "The agreed premium adjustment") |
| `prem_adj_factor` | number > 0 | The factor of the premium adjustment. Neutral value `1.0` on every point | `prem_adj_factor_k(k)` (where with `prem_adj_m`) |
| `transfer_in_m` | int ≥ 0 | Policy month of a transfer in from another provider; 0 for never. Neutral value `0` on every point | none |
| `transfer_in_amount` | number ≥ 0 | The amount transferred in. Neutral value `0.0` on every point | none |
| `transfer_out_m` | int ≥ 0 | Policy month of a transfer out to another provider; 0 for never. Neutral value `0` on every point | `transfer_out_rate()`, `exit_other_columns()` (section "The agreed transfer out") |
| `transfer_allowed` | int, 0 to 1 | 1 where a transfer to another provider is allowed, 0 otherwise. Neutral value `1` on every point | `transfer_out_rate()`, `exit_other_columns()` (where with `transfer_out_m`) |
| `va_m` | int ≥ 0 | Policy month of a pension-rights split on divorce; 0 for never. Neutral value `0` on every point | none |
| `va_share` | number, 0 to 1 | The share split off. Neutral value `0.0` on every point | none |
| `va_origin` | int, 0 to 1 | 1 where the contract arose from a pension-rights split, 0 otherwise. Neutral value `0` on every point | none |
| `collective_exit_m` | int ≥ 0 | Policy month in which the contract leaves its group agreement; 0 for never. Neutral value `0` on every point | none |
| `deferment_period_m` | int ≥ 0 | The agreed deferment period in months; 0 for none or not used. Neutral value `0` on every point | none |
| `ret_month` | int, 1 to 12 | Calendar month in which the annuity starts. Neutral value `1` on every point | none |
| `ret_age_earliest` | int ≥ 0 | The earliest age at which the annuity may start; 0 for the agreed age. Neutral value `0` on every point | none |
| `ret_age_latest` | int ≥ 0 | The latest age at which the annuity may start; 0 for the agreed age. Neutral value `0` on every point | none |
| `ret_shift_m` | int | Whole months by which the start of the annuity is moved; negative for earlier. Neutral value `0` on every point | none |
| `rf_guar_share` | number, 0 to 1 | The share of the annuity factor that is guaranteed. Neutral value `1.0` on every point | none |
| `rf_form` | enum {guar_max, guar_only, current_min_annuity, current_only, at_start_min, share_of_current} | How the guaranteed and the current annuity factor combine. Neutral value `guar_max` on every point | none |
| `rf_int` | number ≥ 0 | The interest rate of the annuity factor; 0 for the technical interest rate. Neutral value `0.0` on every point | none |
| `rf_clause` | enum {fixed, trustee} | Whether the annuity factor is fixed or may be changed with a trustee. Neutral value `fixed` on every point | none |
| `rf_reduced` | int, 0 to 1 | 1 where the annuity factor has been reduced, 0 otherwise. Neutral value `0` on every point | none |
| `annuity_guar_pp` | number ≥ 0 | The guaranteed annual annuity at the agreed start; 0 for the annuity from the factor. Neutral value `0.0` on every point | none |
| `guarantee_period_m_next` | int ≥ 0 | The guarantee period after an agreed change; 0 for unchanged. Neutral value `0` on every point | none |
| `annuity_death_form` | enum {none, guarantee_period, premium_refund_less_annuity, capital_less_annuity, partial, lump_sum, multiple, fund_linked_db} | The form of the benefit on death while the annuity is paid. Neutral value `guarantee_period` on every point | none |
| `annuity_term_m` | int ≥ 0 | The term of a temporary annuity in months; 0 for lifelong. Neutral value `0` on every point | none |
| `annuity_freq` | enum {annual, half_yearly, quarterly, monthly} | The payment frequency of the annuity. Neutral value `monthly` on every point | none |
| `annuity_freq_next` | enum {annual, half_yearly, quarterly, monthly}, or `-` for empty | The payment frequency of the annuity from the change month on. Neutral value `-` on every point | none |
| `annuity_timing` | enum {advance, arrears} | Whether the annuity is paid in advance or in arrears. Neutral value `advance` on every point | none |
| `annuity_esc_rate` | number ≥ 0 | The annual rate at which a benefit in payment rises. Neutral value `0.0` on every point | none |
| `survivor_share` | number, 0 to 1 | The share of the annuity that passes to the survivor. Neutral value `0.0` on every point | none |
| `annuity_pp_init` | number ≥ 0 | The guaranteed annual annuity in payment at the valuation date. Neutral value `0.0` on every point | none |
| `annuity_sur_pp_init` | number ≥ 0 | The annual annuity from surplus in payment at the valuation date. Neutral value `0.0` on every point | none |
| `annuity_sur_guar_pp_init` | number ≥ 0 | The guaranteed part of the annuity from surplus. Neutral value `0.0` on every point | none |
| `annuity_duration_m_init` | int ≥ 0 | Months since the annuity started. Neutral value `0` on every point | none |
| `guarantee_m_left_init` | int ≥ -1 | Months of the guarantee period left; -1 for the months derived from the duration. Neutral value `-1` on every point | none |
| `annuity_paid_cum_pp_init` | number ≥ 0 | The annuities paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `capital_conv_pp_init` | number ≥ 0 | The capital per policy at the start of the annuity. Neutral value `0.0` on every point | none |
| `payout_arrears_pp_init` | number ≥ 0 | Annuity payments per policy that are owed and not yet paid. Neutral value `0.0` on every point | none |
| `overpaid_pp_init` | number ≥ 0 | Annuity payments per policy paid in excess and to be recovered. Neutral value `0.0` on every point | none |
| `cover_end_age` | int ≥ 0 | The age at which the cover ends; 0 for lifelong or not used. Neutral value `0` on every point | none |
| `prem_end_age` | int ≥ 0 | The age at which the premium payment ends; 0 where not used. Neutral value `0` on every point | none |
| `karenz_m` | int ≥ 0 | The waiting time between the onset of a claim and the first payment, in months. Neutral value `0` on every point | none |
| `karenz_m_left_init` | int ≥ 0 | Months of that waiting time still to run at the valuation date. Neutral value `0` on every point | none |
| `claim_duration_m_init` | int ≥ 0 | Months since the onset of the claim. Neutral value `0` on every point | none |
| `claim_pending_m_init` | int ≥ 0 | Months a reported claim has been pending. Neutral value `0` on every point | none |
| `fund_units_init` | number ≥ 0 | The fund units per policy at the valuation date. Neutral value `0.0` on every point | none |
| `unit_price_init` | number > 0 | The price of a fund unit at the valuation date. Neutral value `100.0` on every point | none |
| `surplus_units_init` | number ≥ 0 | The part of the fund units that stems from surplus. Neutral value `0.0` on every point | none |
| `fund_id` | enum {composite, fonds_a, fonds_b} | Key of the fund. Neutral value `composite` on every point | none |
| `fund_alloc_id` | enum {single, mix_a, mix_b} | Key of the allocation of the premium to funds. Neutral value `single` on every point | none |
| `fund_alloc_next_id` | enum {single, mix_a, mix_b}, or `-` for empty | The allocation from the switch month on. Neutral value `-` on every point | none |
| `fund_switch_m` | int ≥ 0 | Policy month of the fund switch; 0 for never. Neutral value `0` on every point | none |
| `rebalancing` | int, 0 to 1 | 1 where the funds are rebalanced to the allocation, 0 otherwise. Neutral value `0` on every point | none |
| `glide_rule_id` | enum {none, standard} | Key of the rule that moves the fund balance to safer assets before the end. Neutral value `none` on every point | none |
| `units_guard_init` | number ≥ 0 | The units of the guarantee fund per policy at the valuation date. Neutral value `0.0` on every point | none |
| `unit_price_guard_init` | number > 0 | The price of a unit of the guarantee fund at the valuation date. Neutral value `100.0` on every point | none |
| `guar_level` | number, 0 to 1 | The guaranteed share of the premiums. Neutral value `0.0` on every point | none |
| `guarantee_base` | enum {gross, savings} | Whether the guarantee refers to the gross premiums or to the savings part. Neutral value `gross` on every point | none |
| `guarantee_scope` | enum {maturity, surrender, call_phase} | When the guarantee holds. Neutral value `maturity` on every point | none |
| `guar_capital_pp` | number ≥ 0 | The guaranteed capital per policy; 0 for the capital from the guarantee level. Neutral value `0.0` on every point | none |
| `lockin_pp_init` | number ≥ 0 | The gains locked in per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `lockin_rule` | enum {none, annual, monthly, plan} | The rule by which gains are locked in. Neutral value `none` on every point | none |
| `zulage_cum_pp_init` | number ≥ 0 | The allowances credited up to the valuation date, per policy. Neutral value `0.0` on every point | none |
| `pool_gefoerdert_pp_init` | number ≥ 0 | The subsidised part of the capital at the valuation date, returns included, per policy. Neutral value `0.0` on every point | none |
| `pool_ungefoerdert_pp_init` | number ≥ 0 | The unsubsidised part of the capital at the valuation date, returns included, per policy. Neutral value `0.0` on every point | none |
| `guar_carve_out_cum_pp_init` | number ≥ 0 | The parts of the contributions for riders taken out of the premium guarantee up to the valuation date, per policy. Neutral value `0.0` on every point | none |
| `guar_reduction_pp_init` | number ≥ 0 | The reduction of the premium guarantee by withdrawals up to the valuation date, per policy. Neutral value `0.0` on every point | none |
| `wd_kind` | enum {none, eigenheim, versorgungsausgleich} | The kind of a withdrawal of capital: eigenheim for the home, versorgungsausgleich for the pension split on divorce; none for no withdrawal. Neutral value `none` on every point | `wd_kind()`, `wd_column()` (section "The agreed withdrawal of capital") |
| `wd_repay_m` | int ≥ 0 | Policy month of the repayment of the withdrawn capital; 0 for never. Neutral value `0` on every point | `wd_repay_year()`, `account_move_columns()` (section "The agreed repayment of withdrawn capital") |
| `wd_repay_amount` | number ≥ 0 | The amount repaid in that month. Neutral value `0.0` on every point | `wd_repay_pp()`, `account_move_columns()` (where with `wd_repay_m`) |
| `zulage_delay_extra_m` | int, 0 to 24 | Further months by which the allowance arrives late, beyond the ZfA lag of twelve months: the lag becomes `zulage_lag_m + zulage_delay_extra_m` (see "The Zulage is a contribution, and it arrives a year late"). Neutral value `0`; schema point 23 states `12` | `zulage_lag_mth()` |
| `commute_defer` | int, 0 to 1 | 1 where the commutation of a small annuity is moved to 1 January of the following year, without interest, 0 otherwise. Neutral value `0` on every point | none |
| `successor_switch_m` | int ≥ 0 | Policy month of the switch into the successor product, possible from 2027 on; 0 for never. Neutral value `0` on every point | none |

The rows after the tariff's own columns are the common columns of the schema of the model points (`docs/vorbau.md`; `docs/core.md`, "The schema of the model points"): each of the ten model point tables carries them, the core checks every value against the schema when the table is read, and no formula reads them yet. A row gives the allowed range and the neutral value every shipped point carries, or how the value is derived for the point. The tariff's own columns above them are described in the same form in `schema_columns.csv` of this folder, and the table carries exactly the columns the two descriptions name. The last eleven rows are the columns of the class that the schema build added beside the tariff's own: each stands at the end of `model_point_table.csv` with its neutral value on every point, is described in `schema_columns.csv` of this folder, is checked on reading and is read by no formula yet. `duration_init`, `bfs_year` and `rentengarantie_years`, where these notes name them, are no columns: they are the cells that give the columns `duration_m_init`, `pup_m` and `guarantee_period_m` in the whole years and projection years the formulas count in (their rows above).

Three of these are the ones a reader from another market is most likely to mis-set. `zulage_init_pp`
exists **only** because the Zulage arrives a year late [R11], so an in-force point opens owing one;
`rider_prem_pp` is a contribution the model deliberately does **not** see as cash; and
`contrib_ratio` is not a lapse or a premium holiday but the § 86 proportional Kürzung, which reduces
the **subsidy** and not only the contribution.

### The model points

Between them they exercise both contribution forms, all four payment frequencies, every option the
contract carries, an at-issue point beside the in-force ones, and four boundary cases.

| # | Cell | What it exercises |
|---|---|---|
| **1** | **Anchor** — F, issue age 47 in 2024, in force at duration 3, attained 50, *Rentenbeginn* 67, 0,25 %, one child born 2010, annual | The worked example. A live acquisition-charge window, a falling Zulage step, the 2 100 € ceiling binding from `t = 12`, a 30 % lump sum, a 10-year *Rentengarantiezeit*, and an account opening **below** the guarantee |
| **2** | The same contract, begun in **2026** with twelve completed contract months (`issue_year` 2026, `duration_m_init` 12, `birth_year` 1979, `tax_start_year` 2026, generation `2022`; decision of the owner, 2026-11-27, since the class takes no new business from 2027). Its account, surplus account, guarantee accumulator and opening Zulage stay 0: the model asks for no in-force value of a point with completed months | The acquisition charge from contract year 2; until 2026-11-27 the point began at the valuation date and reconciled point 1's opening balances (below) |
| **3** | Family with children born **2006 and 2010** — M, issue age 38 in 2018, 0,90 %, monthly | Both *Kinderzulage* rates running **simultaneously** (660,00 € entitlement); an older *Rechnungszins* vintage; the monthly frequency loading |
| **4** | **§ 86 case D** — income 20 000 €, two post-2008 children, quarterly | The *Sockelbeitrag* **floor** binding (boundary); a 12,92× subsidy multiple; and a *Kleinbetragsrente* **commutation** at *Rentenbeginn* |
| **5** | ***Mittelbar* eligible spouse** — `contrib_form = fixed`, 60,00 € a year, *Grundzulage* only | The `fixed` contribution form; the economically extreme corner of the book; a second commutation |
| **6** | **Berufseinsteiger** — M, issue age 23 in 2026, attained 24, monthly | The once-in-a-lifetime **200 € bonus** inside `zulage_init_pp`; the longest projection in the table |
| **7** | **Under-payer** — `contrib_ratio = 0.50`, half-yearly | The § 86 **proportional Kürzung**: half the contribution, half the Zulagen |
| **8** | **Two pools** — `contrib_form = fixed` at the ceiling plus `contrib_extra_pp = 900,00 €` | `pool_ungefoerdert_pp`; unsubsidised money entering the **guarantee** while drawing no Zulage |
| **9** | **Rider carve-out at the cap** — `rider_prem_pp = 400,00 €` on a 1 200,00 € contribution | The **20 % cap** on the biometric carve-out binding (boundary) |
| **10** | ***Beitragsfreistellung*** — `pup_m = 49`, so `bfs_year = 3`, monthly | The book's dominant exit as a state change: guarantee frozen, Zulagen stopped, account rolling, acquisition charge still biting |
| **11** | **Low declared rate on a short deferral** — F, issue age 57 in 2024, in force at duration 3, attained 60, *Rentenbeginn* 67, income 60 000 € so the 2 100 € ceiling binds, `scenario_id = low` (0,50 %) | A **positive *Garantielücke*** at *Rentenbeginn* — the product's signature output. The deferral is seven years rather than seventeen because on the anchor's own term 0,50 % still does not open a gap; that result is reported under *Worked example* as the sensitivity it is |
| **12** | **No lump sum, no guarantee period** — `teilkapital_share = 0`, `guarantee_period_m = 0` | The pure lifelong annuity, and the invariance of `annuity_pp` to the guarantee period |
| **13** | **Late entrant at the statutory floor** — issue age 60 in 2026, *Rentenbeginn* **62**, monthly | The earliest certifiable payout age for a post-2012 contract (boundary); the shortest accumulation and the least guarantee headroom |
| **14** | **Schema point: keys.** Its `tariff_generation` is the generation of its *Beginnjahr*, as on the point it descends from (it carried `2017` until 2026-11-27). Descends from point 1 and is still computed as point 1: no formula reads the columns it sets | as 1 with `policy_id` = `RIE-000014`, `tariff_id` = `garantierente`, `tariff_tier` = `kollektiv`, `tariff_line` = `komfort`, `layer` = `direct`, `pension_commitment` = `bolz`, `net_tariff` = `1`, `sales_channel` = `makler`, `collective_id` = `rahmen_a`, `surplus_group` = `gruppe_a`, `special_terms_id` = `sonder_a`, `benefit_exclusion_id` = `ausschluss_a` |
| **15** | **Schema point: contract and slices.** Descends from point 2 and is computed as point 2, except that its `slice_kind` = `dynamik` is read by `stamm_factor()`: it is not the *Stammscheibe*, so it bears no per-policy acquisition or maintenance expense (the rest of the cash flow is point 2's); the other columns it sets are read by no formula | as 2 with `policy_id` = `RIE-000015`, `contract_id` = `RIE-000002`, `slice_no` = `2`, `slice_kind` = `dynamik`, `increment_basis` = `current`, `host_policy_id` = `RIE-000002`, `coinsurance_share` = `0.5` |
| **16** | **Schema point: persons, ages and dates.** Descends from point 3 and is still computed as point 3: no formula reads the columns it sets | as 3 with `policy_id` = `RIE-000016`, `issue_month` = `7`, `birth_month` = `9`, `main_due_month` = `7`, `contract_date_offset_m` = `6`, `tax_start_year` = `2017`, `smoker` = `N`, `lives` = `2`, `issue_age2` = `40`, `birth_year2` = `1985`, `birth_month2` = `3`, `sex2` = `F`, `smoker2` = `N`, `joint_form` = `last`, `life2_alive_init` = `0`, `occupation_class` = `BG2` |
| **17** | **Schema point: benefit and premium.** Descends from point 4 and is still computed as point 4: no formula reads the columns it sets | as 4 with `policy_id` = `RIE-000017`, `sum_assured` = `25000.0`, `policy_term_m` = `240`, `prem_term_m` = `120`, `prem_gross_level_pp` = `1200.0`, `prem_current_pp` = `1260.0`, `prem_employer_share` = `0.5`, `premium_pattern_id` = `steigend_a`, `int_step_id` = `treppe_a`, `payout_plan_id` = `plan_a`, `benefit_schedule_id` = `linear_fallend`, `benefit_scale_id` = `delib_std`, `death_benefit_form` = `none`, `risk_rider_sum` = `10000.0`, `rating_factor` = `1.25`, `rating_add_permille` = `2.5`, `rating_age_shift` = `3`, `rating_end_m` = `60`, `rating_kind` = `medical`, `accident_rider_sum` = `20000.0`, `di_waiver` = `1`, `di_rider_annuity` = `6000.0`, `ci_share` = `0.5`, `care_rider_annuity` = `3000.0`, `survivor_rider_annuity` = `2400.0` |
| **18** | **Schema point: surplus.** Descends from point 5. `bonus_annuity_pp_init` and `bonus_res_pp_init` are read by the allotted bonus annuity (section "The allotted bonus annuity"), so the point carries an annuity from surplus and a bonus reserve at *Rentenbeginn*; the other columns it sets are read by no formula | as 5 with `policy_id` = `RIE-000018`, `surplus_use` = `fonds`, `surplus_use_next` = `ansammlung`, `surplus_switch_m` = `61`, `surplus_use_payout` = `bonusrente`, `bonus_si_init` = `800.0`, `term_bonus_pp_init` = `120.0`, `bonus_res_pp_init` = `400.0`, `bonus_annuity_pp_init` = `60.0`, `risk_bonus_pct` = `0.25`, `bwr_key_init` = `150.0`, `sockel_pp_init` = `200.0` |
| **19** | **Schema point: status and in-force values.** Descends from point 6 and is still computed as point 6: no formula reads the columns it sets | as 6 with `policy_id` = `RIE-000019`, `claim_status` = `call_phase`, `res_tariff_pp_init` = `4200.0`, `res_claim_pp_init` = `900.0`, `prem_cum_pp_init` = `6000.0`, `topup_cum_pp_init` = `1000.0`, `prem_rider_cum_pp_init` = `300.0`, `wd_cum_pp_init` = `500.0`, `paid_up_si_init` = `15000.0`, `paid_up_annuity_pp_init` = `480.0`, `paid_up_m_init` = `12`, `reinstate_count_init` = `1`, `arrears_pp_init` = `100.0`, `deferred_prem_pp_init` = `200.0`, `deferral_m_left` = `6`, `deferral_interest` = `1`, `deferral_instalments_left` = `12`, `pause_m_left` = `3`, `pause_m_used_init` = `6`, `pause_effect` = `term`, `loan_pp_init` = `2000.0`, `loan_rate` = `0.04`, `prem_deposit_pp_init` = `1500.0`, `admin_res_pp_init` = `75.0`, `res_topup_pp_init` = `950.0`, `acq_open_pp_init` = `400.0`, `acq_m_left_init` = `36`, `dyn_objections_init` = `2`, `nv_count_init` = `1`, `nv_sum_used_init` = `10000.0`, `claims_count_init` = `1`, `transfer_in_pp_init` = `8000.0`, `transfer_in_guar_pp_init` = `7000.0`, `other_annuity_pp` = `1200.0`, `manual_adj_pp_init` = `-50.0` |
| **20** | **Schema point: agreed future events.** Descends from point 7 and is still computed as point 7: no formula reads the columns it sets | as 7 with `policy_id` = `RIE-000020`, `bfz_share` = `0.5`, `reinstate_m` = `133`, `dyn_rate` = `0.03`, `dyn_end_m` = `240`, `dyn_form` = `benefit`, `dyn_step_form` = `triennial`, `topup_m` = `61`, `topup_amount` = `5000.0`, `topup_effect` = `fund`, `nv_m` = `73`, `nv_sum` = `10000.0`, `nv_end_age` = `50`, `wd_m` = `85`, `wd_amount` = `2000.0`, `call_from_m` = `241`, `extend_term_m` = `60`, `extend_m` = `229`, `annuitize_share` = `0.5`, `change_m` = `49`, `prem_freq_next` = `quarterly`, `prem_adj_m` = `37`, `prem_adj_factor` = `0.9`, `transfer_in_m` = `25`, `transfer_in_amount` = `8000.0`, `transfer_out_m` = `145`, `transfer_allowed` = `0`, `va_m` = `97`, `va_share` = `0.5`, `va_origin` = `1`, `collective_exit_m` = `109` |
| **21** | **Schema point: annuity and benefit phase.** Descends from point 8 and is still computed as point 8: no formula reads the columns it sets | as 8 with `policy_id` = `RIE-000021`, `deferment_period_m` = `120`, `ret_month` = `7`, `ret_age_earliest` = `62`, `ret_age_latest` = `72`, `ret_shift_m` = `-12`, `rf_guar_share` = `0.5`, `rf_form` = `guar_only`, `rf_int` = `0.0125`, `rf_clause` = `trustee`, `rf_reduced` = `1`, `annuity_guar_pp` = `1800.0`, `guarantee_period_m_next` = `180`, `annuity_death_form` = `capital_less_annuity`, `annuity_term_m` = `240`, `annuity_freq` = `quarterly`, `annuity_freq_next` = `annual`, `annuity_timing` = `arrears`, `annuity_esc_rate` = `0.01`, `survivor_share` = `0.6`, `annuity_pp_init` = `2400.0`, `annuity_sur_pp_init` = `120.0`, `annuity_sur_guar_pp_init` = `60.0`, `annuity_duration_m_init` = `24`, `guarantee_m_left_init` = `36`, `annuity_paid_cum_pp_init` = `4800.0`, `capital_conv_pp_init` = `60000.0`, `payout_arrears_pp_init` = `200.0`, `overpaid_pp_init` = `100.0`, `cover_end_age` = `65`, `prem_end_age` = `60`, `karenz_m` = `6`, `karenz_m_left_init` = `3`, `claim_duration_m_init` = `18`, `claim_pending_m_init` = `4` |
| **22** | **Schema point: funds and guarantee.** Descends from point 9 and is still computed as point 9: no formula reads the columns it sets | as 9 with `policy_id` = `RIE-000022`, `fund_units_init` = `50.0`, `unit_price_init` = `105.0`, `surplus_units_init` = `5.0`, `fund_id` = `fonds_a`, `fund_alloc_id` = `mix_a`, `fund_alloc_next_id` = `mix_b`, `fund_switch_m` = `61`, `rebalancing` = `1`, `glide_rule_id` = `standard`, `units_guard_init` = `20.0`, `unit_price_guard_init` = `102.0`, `guar_level` = `0.8`, `guarantee_base` = `savings`, `guarantee_scope` = `surrender`, `guar_capital_pp` = `30000.0`, `lockin_pp_init` = `1000.0`, `lockin_rule` = `annual` |
| **23** | **Schema point: the tariff's own new columns.** Descends from point 10 and is still computed as point 10: no formula reads the columns it sets | as 10 with `policy_id` = `RIE-000023`, `zulage_cum_pp_init` = `1750.0`, `pool_gefoerdert_pp_init` = `9000.0`, `pool_ungefoerdert_pp_init` = `1500.0`, `guar_carve_out_cum_pp_init` = `600.0`, `guar_reduction_pp_init` = `400.0`, `wd_kind` = `eigenheim`, `wd_repay_m` = `133`, `wd_repay_amount` = `1200.0`, `zulage_delay_extra_m` = `12`, `commute_defer` = `1`, `successor_switch_m` = `97` |

**The points of the schema build.** Points 14 to 23 were added by the schema build (`docs/vorbau.md`, stage A5). Each descends from one of the points 1 to 10: it carries that point's value in every column a formula reads, a `policy_id` of its own, and values that are not neutral in the new columns of one group of the schema of the model points (`docs/core.md`, "The schema of the model points"), columns the core checks and no formula reads. Its computation is therefore still that of the point it descends from; the computation behind the columns is not built. The values are settings of the build, each chosen within its column's range alone: they need not fit one another or the tariff, and the commit that first computes a column has to set the point right.

**Model point 1 is the worked example's anchor cell** and is `Projection[1]`. The opening state of the in-force points (`pols_if_init`, `av_pp_init`, `av_sur_pp_init`, `guar_pp_init`) was rolled forward on the mortality files the model read before its switch to the table factory and is kept as contract data.

---

## State variables

| Variable | Description | Updated |
|---|---|---|
| `proj_len_y()` | Number of projected **years**, `omega_age() − age(0)` | once per model point |
| `proj_len()` | Number of projected **months**, `12 × proj_len_y()`; the frame is `0 … proj_len() − 1` | once per model point |
| `proj_year(t)`, `is_anniv(t)`, `prem_due(t)` | The projection year of month `t`, `t // 12`; its last month; and the month the year's contribution falls due | within year |
| `k_conv()`, `t_conv()` | The conversion **year**, the core's *Rentenbeginn* on the valuation clock (`ret_age − age(0)` unshifted), and the conversion **month**, `12 · k_conv()` | once |
| `age_y(k)`, `duration_y(k)`, `calendar_year_y(k)` | Attained age, completed contract years at the **start** of projection year `k` (0-based; the contract-year band is the 1-based `duration_y(k) + 1`), and the calendar year of year `k`; `age(t)`, `duration(t)` and `calendar_year(t)` read the same three from a month | annual, stepping on the anniversary |
| `pols_if(t)` | Policies in force at the **start** of month `t`; `pols_if(0) = pols_if_init()` | monthly recursion |
| `pols_if_at(t, timing)` | `"BEF_DECR"` = `pols_if(t)`, `"AFT_DEATH"` = `pols_if(t) · (1 − q_mth(t))`, `"AFT_DECR"` = `pols_if(t+1)` | within month |
| `pols_death(t)`, `pols_lapse(t)`, `pols_transfer(t)` | Expected deaths, surrenders and *Anbieterwechsel* exits in **month** `t`, at the geometric twelfths `q_mth`, `w_mth` and `θ_mth` of the year's annual rates; in the annual model they ran in sequence at one year end, here they compete month by month | monthly |
| `pols_conv()`, `pols_annuity_pay(t)` | Policies reaching *Rentenbeginn*; policies on which an annuity instalment is actually paid, which during the *Rentengarantiezeit* is `pols_conv()` rather than `pols_if(t)` | annual |
| `income_ref(k)` | The **previous** calendar year's contribution-liable earnings driving year `t`'s entitlement | annual (lag 1) |
| `zulage_entitlement_pp(k)`, `zulage_granted_pp(k)`, `zulage_pp(k)` | Full § 84/85 entitlement; entitlement after the § 86 proportional Kürzung; the amount actually **credited** in year `t`, which is the previous year's grant | annual (lag 1) |
| `mindesteigenbeitrag_pp(k)`, `eigenbeitrag_sched_pp(k)`, `eigenbeitrag_pp(k)`, `eigenbeitrag_paid_pp(k)` | The § 86 minimum; the contribution agreed, without the state of the months; the contribution paid before the frequency loading, the agreed one times `prem_flow_share_y(k)` plus the back payment `prem_back_paid_pp(k)`, 0.0; the amount actually collected | annual |
| `prem_to_av_pp(k)` | The *Sparbeitrag* — the part of the contribution credited to the account, after charges. **May be negative** in a *beitragsfrei* year | annual |
| `dk_pp(k)`, `surplus_acct_pp(k)`, `av_total_pp(k)` | *Deckungskapital*, *Überschussguthaben*, and their sum at the start of year `t` | annual recursion |
| `av_total_pp_at(k, timing)`, `av_total_at(k, timing)` | `"BEF_PREM"`, `"AFT_PREM"`, `"AFT_INT"`; the second form is the first times `pols_if(12k)` | within year |
| `int_guar_pp(k)`, `int_surplus_pp(k)`, `int_credited_pp(k)` | Guaranteed interest at the *Rechnungszins*, declared surplus above it, and their sum | annual |
| `guar_pp(k)`, `guar_carve_out_pp(k)`, `garantieluecke_pp(k)` | The *Beitragsgarantie* accumulator; the biometric carve-out capped at 20 %; the running shortfall `max(0, guar_pp(t) − av_total_pp(t))`, a **diagnostic**, since the guarantee is tested only at *Rentenbeginn* | annual |
| `pool_gefoerdert_pp(k)`, `pool_ungefoerdert_pp(k)` | Cumulative subsidised and unsubsidised contributions credited. **Contributions only** — the model does not apportion investment return between the pools and says so | annual |
| `zulage_cum_pp(k)` | Cumulative Zulagen credited: the ZfA-reclaimable limb of the *Rückzahlungsbetrag*. A diagnostic, never netted from a benefit | annual |
| `capital_conv_pp()`, `garantieluecke_conv_pp()` | Conversion capital and the *Garantielücke* the insurer funds at *Rentenbeginn* — the product's signature output | once, at `t_conv()` |
| `ann_factor()`, `rentenfaktor_curr()`, `rentenfaktor_applied()` | `ä⁽¹²⁾` on the **first-order** annuity basis; the current factor derived from it; the higher of it and `rf_guar_pp` | once |
| `is_kleinbetrag()`, `teilkapital_pp()`, `annuity_capital_pp()`, `annuity_pp(k)`, `annuity_month_pp()` | The commutation test and its consequences | once |
| `db_pp(k)`, `cv_pp(k)`, `transfer_value_pp(k)`, `exit_charge_pp(t)` | Death benefit, *Rückkaufswert*, *Anbieterwechsel* transfer value, and the *Stornoabzug* plus transfer charge the insurer retains. The pro-rata terminal bonus `term_bonus_exit_pp(k)` is added to the death and surrender benefits, not to these | annual |

---

## Assumption inputs

Three classes, and the split is not cosmetic: class (a) is what the contract or the statute obliges,
class (b) is what the insurer decides afresh each year, class (c) is the modeller's view. On this
product class (a) is unusually large — most of the product is statute — and class (b) is unusually
consequential, because the declared rate is what decides whether the guarantee costs anything.

### The tariff generations

`generation_table.csv` lists the generations of the tariff, each a value of the shared list
`tariff_generation`, with the window of issue years it was sold in (`first_issue_year` to
`last_issue_year`) and its *Rechnungszins* (`rechnungszins`), every row with the provenance
`decision of the owner, 2026-11-27`. The windows follow one another without a gap or an overlap,
and a generation's rate is at or below the *Höchstrechnungszins* of every issue year of its window;
the generations start with the market start of the class, and a tariff runs on until a falling
*Höchstrechnungszins*, a change of law or a change of table forces a new one. The class is sold from 2002, unisex from 2006, and is closed to new business from 1 January 2027; generation `2022` runs to the end of new business at 0,25 % although the *Höchstrechnungszins* rose to 1,00 % in 2025.

| Generation | Issue years | *Rechnungszins* |
|---|---|---|
| `2002` | 2002–2003 | 3,25 % |
| `2004` | 2004 | 2,75 % |
| `2005` | 2005 | 2,75 % |
| `2006` | 2006 | 2,75 % |
| `2007` | 2007–2011 | 2,25 % |
| `2012` | 2012–2014 | 1,75 % |
| `2015` | 2015–2016 | 1,25 % |
| `2017` | 2017–2021 | 0,90 % |
| `2022` | 2022–2026 | 0,25 % |

Every shipped point carries the generation whose window holds its `issue_year`, and its own
`rechnungszins` is at or below the rate of that generation. The point's rate stays a column of its
own, which need not follow from the year of issue. No cell reads the table yet; the column
`tariff_generation` is read by `param` for the items of `param_keyed.csv`.

The acquisition cost differs by generation (decision of the owner, 2026-11-30), written as rows of
`param_keyed.csv`, the value per generation of the items `charge_acq_bsum_once` and
`comm_acq_bsum_once`. The generations `2002`, `2004`, `2005`, `2006`, `2007` and `2012` (issues up to
2014) carry **40 ‰** of the *Beitragssumme* for both the acquisition charge, spread over five years as
before, and the initial commission; the generations `2015`, `2017` and `2022` keep **25 ‰**, the value of
`param_tariff_type.csv`, which is the neutral value of the generation `2022`. The item `mort_tariff_unisex`
differs by generation as well (decision of the owner, 2026-11-30): the generations `2002`, `2004` and `2005`
carry **0**, the first-order rate on the insured's own sex, and every other generation keeps **1**, the unisex
blend of 45 % men, the value of `param_tariff_type.csv`; `2006` and the later generations are unisex. The
annuitant table of the generations `2002` and `2004` is a keyed access of its own (section "The annuitant table
of the generations 2002 and 2004"). No other item differs by generation.

The sales channel `makler` (a row of `param_tariff_type.csv`, `charge_acq_makler_bsum_once`) overrides
the generation's acquisition charge: on a point with `sales_channel` = `makler` that is not a
*Nettotarif* (`is_net_tariff()` false), the charge rate is **40 ‰** of the *Beitragssumme* in every
generation, spread as before over five years, read through `param` by `alpha_rate()`. The rule reads
the channel through `sales_channel()` and the net tariff through `is_net_tariff()`, never through
`model_point()`. On a *Nettotarif* (`is_net_tariff()` true) the charge rate is **0** on every sales channel
and in every generation, read through `alpha_rate()`: no *Abschlusskosten* on the *Beitragssumme*, no
*Zillmerung* and no instalment, the generation's rate not applying to it. A `standard` point keeps the
generation's rate, so the neutral value changes nothing. On a `direkt` point that is not a *Nettotarif* (`sales_channel()` and `is_net_tariff()`, as above)
the acquisition charge is **0**: no *Abschlusskosten* on the *Beitragssumme* and no *Zillmerung*, read
through `alpha_rate()`.

The same channel sets the commissions (task Vertriebsweg makler, Provision; [std]). On a point with
`sales_channel` = `makler` that is not a *Nettotarif*, the initial commission (*Abschlussprovision*) is
`comm_acq_bsum_makler` = **40 ‰** of the *Beitragssumme* in every generation, paid once at issue as before
(`comm_init_rate()`, read through `param`; the generation's `comm_acq_bsum_once` does not apply to it), and
the renewal commission (*Folgeprovision*) is `comm_renew_makler` = **1,0 %** of the contributions credited,
Zulagen included, instead of `comm_renew_prem_inst` = 1,5 % (`comm_renew()`). Both rows are rows of
`param_tariff_type.csv`, and the rule reads the channel through `sales_channel()` and the net tariff through
`is_net_tariff()`, never through `model_point()`. On a *Nettotarif* no commission is paid on any sales channel
and in any generation: no initial commission and no renewal commission, both rates 0 (`comm_init_rate()`,
`comm_renew()`), so no provision of either kind flows. The `standard` channel is otherwise unchanged. On a `direkt` point that is not a *Nettotarif* there is
no initial commission and no renewal commission: both rates are 0 (`comm_init_rate()`, `comm_renew()`). The
acquisition charge of the account above is not touched by this commission rule.

The `direkt` channel (task Vertriebsweg direkt) also changes the administration charge: on a point with
`sales_channel` = `direkt` that is not a *Nettotarif*, the percentage rate of `K_v` is raised by
`acq_run_prem_direkt` = **2,5 Prozentpunkte** (a row of `param_tariff_type.csv`), from 4,0 % to **6,5 %**, on
the same base `E + Z + extra`, Zulagen included, and for as long as contributions are paid. The fixed charge
`charge_admin_pp_ann` and the *Ratenzuschlag* are unchanged, and so are the insurer's actual acquisition
expenses (`expense_acq_pp_once`, `expense_acq_bsum_once`). A *Nettotarif* keeps 4,0 %.

### (a) Contractual and guaranteed elements (cited)

| Input | Value | Basis |
|---|---|---|
| *Grundzulage* | **175.00** per year (`grundzulage`, an item of the core file `param_core.csv`) — § 84 Satz 1 EStG, "ab dem Beitragsjahr 2018 jährlich 175 Euro" | [R9] [REG-R42] |
| *Kinderzulage* | **185.00** for a child born before 1 Jan 2008; **300.00** for one born on or after (`kinderzulage_pre2008`, `kinderzulage_post2008`, items of the core file `param_core.csv`) — § 85 Abs. 1 Sätze 1 and 2, keyed to *Kindergeld* being *festgesetzt* | [R9] [R19] [REG-R42] |
| *Berufseinsteiger-Bonus* | **200.00** (`berufseinsteiger_bonus`, an item of the core file `param_core.csv`), "einmalig", 25th year not completed at the start of the contribution year, first year a Zulage is claimed — § 84 Sätze 2 and 3 | [R9] [REG-R42] |
| *Mindesteigenbeitrag* rate, ceiling, floor | **4 %** of the previous year's contribution-liable earnings, capped at the § 10a Abs. 1 Satz 1 *Höchstbetrag* of **2 100.00**, less the entitlement, floored at the **60.00** *Sockelbeitrag* (`mindesteigenbeitrag_rate`, `foerder_ceiling`, `sockelbeitrag`, items of the core file `param_core.csv`) — § 86 Abs. 1 Sätze 2, 4 and 5 | [R10] [REG-R42] |
| *Mittelbar* zulageberechtigt (indirect eligibility) | The spouse of an *unmittelbar* eligible saver draws the *Grundzulage* alone (`zulage_schedule.csv`, path `mittelbar`, `unmittelbar` = 1, `eligibility` = `mittelbar`, rows `t` 0–59), and the *Mindesteigenbeitrag* of a year with `mittelbar` eligibility is **not** income-dependent: it is the **60.00** *Sockelbeitrag* alone (`sockelbeitrag`, a row of the core file `param_core.csv`), not struck on the earnings and not less the entitlement. The minimum contribution of 60 € a year is the condition of the Zulage (§ 79 Satz 2 EStG). Decision of the owner, 2026-12-08; the rule is that of `mindesteigenbeitrag_pp`, a branch taken only where `zulage_eligibility(k)` is `mittelbar` and `is_accum_y(k)` holds, so every `unmittelbar` or `none` year is struck as before | § 79 Satz 2 EStG; decision of the owner, 2026-12-08 |
| Proportional Kürzung | The Zulage is reduced in the ratio of the contribution paid to the *Mindesteigenbeitrag* — never lost outright | [R10] [REG-R42] |
| Zulage cash lag | Contribution year `t` is credited by the ZfA in `t + 1`; AltvPIBV § 9 Abs. 3 prescribes **15 May of `t + 1`** for every disclosure calculation; `zulage_lag_m = 12`, the same lag in months, an item of the core file `param_core.csv` | [R5] [R11] [REG-R42]; the annual-grid compression **[std]** (1) |
| *Beitragsgarantie* | At *Rentenbeginn*, at least "die bis dahin gezahlten Beiträge und die uns zugeflossenen staatlichen Zulagen" must be available for the agreed benefits — statutory as to the test, **contractual as to the Zulagen** | [R1] [REG-R43] for the test; [S2] § 1 Abs. 10, [S4] § 1 Abs. 2, [S6] for the Zulagen limb |
| Guarantee carve-out | Biometric-rider contributions excluded, "bis zu **20 Prozent** der Gesamtbeiträge" (`guar_carve_out_cap`, an item of the core file `param_core.csv`) — AltZertG § 1 Abs. 1 Satz 1 Nr. 3, drafted at [S2] § 1 Abs. 10 | [R1] [REG-R43] [S2] |
| Earliest *Rentenbeginn* | Completed **62nd** year — § 1 Abs. 1 Satz 1 Nr. 2. The **60th** for contracts concluded before 1 Jan 2012 is the transitional rule of **§ 14 Abs. 2**, not § 1 | [R1] [REG-R43] |
| *Teilkapitalauszahlung* cap | **30 %** (`teilkapital_cap`, an item of the core file `param_core.csv`) of "des zu Beginn der Auszahlungsphase zur Verfügung stehenden Kapitals" — § 1 Abs. 1 Satz 1 Nr. 4 Buchst. a | [R1] [REG-R43] |
| Acquisition-cost spreading | "gleichmäßig mindestens auf die ersten **fünf Vertragsjahre** …, soweit sie nicht als Prozentsatz von den Altersvorsorgebeiträgen abgezogen werden" — § 1 Abs. 1 Satz 1 Nr. 8 (`acq_spread_years = 5`, a row of `param_tariff_type.csv`). The qualifier is why the charge on a Zulage is taken once at inflow in every retrieved wording | [R1] [REG-R43] [S2] [S4] [S6]; *Höchstzillmersatz* 25 ‰, DeckRV § 4 Abs. 1 [REG-R16] |
| *Kleinbetragsrente* threshold | **The statutory rate is 1,5 %**: § 93 Abs. 3 Satz 2 Nr. 1 EStG, aggregated across the saver's contracts at that provider (Satz 3). On the 2026 monthly *Bezugsgröße* of 3 955,00 € (SVBezGrV 2026 § 1, checked 2026-11-09) that is 59,325 €, **59.33** rounded half up to the cent. `kleinbetrag_threshold_mth`, an item of the core file `param_core.csv`, is **59.33** since the acceptance of 2026-11-09; it was 39.55, the 1 % reading, too low | [R15] [REG-R42] [REG-R46]; see (2) |
| *Rückkaufswert* floor | "mindestens der Betrag des Deckungskapitals, das sich bei gleichmäßiger Verteilung der angesetzten Abschluss- und Vertriebskosten auf die ersten fünf Vertragsjahre ergibt" — § 169 Abs. 3 VVG; satisfied by construction here, and both retrieved wordings compute it that way | [REG-R28] [S2] [S4] |
| Annuity form | Lifelong, monthly (`ann_freq = 12`, a row of `param_tariff_type.csv`), "gleich bleiben oder steigen" over the whole payout phase; up to twelve monthly payments may be combined into one | [R1] [REG-R43] |
| Unisex | "eine lebenslange und **unabhängig vom Geschlecht berechnete** Altersversorgung" — § 1 Abs. 1 Satz 1 Nr. 2, and in the wordings at [S2] § 1 Abs. 1, [S4] § 1 Abs. 1 and a "geschlechtsunabhängige Sterbetafel" at [S6]. The **dates** — 1 Jan 2006 for Riester, 21 Dec 2012 for the general market — are `[unverified]` | [R1] [R23] [REG-R34] |

1. **Gap 6 is closed and this footnote's premise no longer holds.** § 90 Abs. 2 EStG has the ZfA pay
   the **provider**, who "hat die erhaltenen Zulagen unverzüglich den begünstigten Verträgen
   gutzuschreiben"; § 89 Abs. 1 and Abs. 3 put the application and the provider's data transmission
   in the year after the contribution year at the earliest; and **AltvPIBV § 9 Abs. 3 fixes the
   crediting date for every disclosure calculation at 15 May of that year** [R5]. Reversals are
   settled **quarterly** — § 90 Abs. 3, remittance "bis zum zehnten Tag des dem Kalendervierteljahr
   folgenden Monats" — within a two-year recognition window. What remains **[std]** is only the
   compression of a mid-May credit onto the first month of the projection year; the *frequency* of
   reversals is
   established, their *rate* is experience data and is not (gap 16).
2. **The statute settles it, and the model now follows it.** § 93 Abs. 3 Satz 2 Nr. 1 EStG defines a
   *Kleinbetragsrente* as one that "**1,5 Prozent** der monatlichen Bezugsgröße nach § 18 des Vierten
   Buches Sozialgesetzbuch nicht übersteigt" [R15]. On the 2026 monthly *Bezugsgröße* of 3 955,00 €
   (SVBezGrV 2026 § 1) the threshold is **59,33 €**, and `kleinbetrag_threshold_mth` is 59.33 since
   the acceptance of 2026-11-09; the 39.55 it replaced, a third of the way below, made too few
   contracts commute. Raising it made model points 7, 9 and 11 commute beside 4, 5, 10 and 13. The
   2027 figure follows as its own value change once the SVBezGrV 2027 is published. Two further
   points stand unchanged: the threshold is held
   **flat in nominal terms** while the *Bezugsgröße* is reset annually, which understates the
   commutation rate on a long deferral (sensitivity 7); and the test is applied **after** the elected
   lump sum, which the GDV model wording forbids [S2] — also a model change, also deferred. What is
   now settled in the model's favour is that commutation is the **provider's option** [S2] [S4].

### (b) Insurer-discretionary current elements (snapshot; revisable annually)

| Input | Value | Basis |
|---|---|---|
| *Rechnungszins* | **0,25 %** on the anchor, a 2024-vintage tariff; 0,90 % on one older point | cap [R22] [REG-R14] [REG-R15]. **Two carrier choices are now established** — 1,25 % on a 01.15 tariff [S4], **0,9 %** on a 01.01.2025 tariff [S6] — but neither is the anchor's vintage, so the level stays **[std]** (3) |
| *Laufende Verzinsung* `decl_rate(t)` | Scenario path in `surplus_scenario.csv`: `base` **2,30 %** level, `low` **0,50 %** level | **[std]** (4) |
| Surplus system in accumulation | *Verzinsliche Ansammlung*: declared surplus accrues in a **second account** beside the *Deckungskapital* and bears the declared rate | market practice; level **[std]** (4) |
| *Risikoüberschuss* and *Kostenüberschuss* | **Zero** in the base run | **[std]** (5) |
| *Schlussüberschussanteil* | **2,0 %** (`slueb_rate`, a row of `param_tariff_type.csv`) of contributions credited, declared at *Rentenbeginn*, and **counted toward the guarantee**; on a contract before *Rentenbeginn* with `term_bonus_pp_init` above 0 the entitlement already reached is taken as stated and the rate applies only to the contributions after the valuation date (section "Conversion at *Rentenbeginn*"); on a death or surrender before *Rentenbeginn* the stated entitlement is paid pro rata to the contract months elapsed (section "The pro-rata terminal bonus on an exit") | **[std]** (6), gap 9 |
| *Bewertungsreserven* share | **1,0 %** (`bwr_rate`, a row of `param_tariff_type.csv`) of the account at *Rentenbeginn*, the *hälftige* participation of § 153 Abs. 3 VVG; on a contract before *Rentenbeginn* with `sockel_pp_init` above 0 the share is not less than that base amount, the larger of the two being allotted (section "The base amount of the participation in the reserves") | [REG-R24]; level **[std]** (6) |
| Acquisition charge | **2,5 %** (`charge_acq_bsum_once`, a row of `param_tariff_type.csv`) of `beitragssumme` for the generations `2015`, `2017` and `2022`, and **4,0 %** (`charge_acq_bsum_once`, a row of `param_keyed.csv` per generation) for the generations `2002`, `2004`, `2005`, `2006`, `2007` and `2012`, in five equal instalments in contract years 1 to 5, **whether or not contributions are paid** | [R1] [REG-R16]; level **[std]** (7) — against **1,0 % of the *Eigenbeiträge*** at the one carrier now in hand [S4]. The 4,0 % of the older generations lies **above** the 2,5 % *Höchstzillmersatz* and is the owner's decision (2026-11-30), not a cap the model applies |
| Administration charge | **4,0 %** of each contribution credited, Zulagen **included**, plus a fixed **12,00** per year (`charge_admin_prem_inst`, `charge_admin_pp_ann`, rows of `param_tariff_type.csv`); on the *Vertriebsweg* **direkt** that is not a *Nettotarif*, **6,5 %** (the 4,0 % plus `acq_run_prem_direkt` = 2,5 points) | Charging the Zulagen is **confirmed** [S2] [S4] [S6] [S9], gap 14 closed; the **rate** is contradicted — 2,1 % on contributions against **6,0 % on Zulagen** at [S4] — and the levels stay **[std]** (7) |
| Frequency loading | 1.0000 / 1.0100 / 1.0200 / 1.0300 for annual / half-yearly / quarterly / monthly, treated as a **charge** and never credited to the account | **[std]** (7). One scale is now observed and has a different **mechanic**: +1,0 / +2,0 / +3,0 percentage points on the administration **rate** for half-yearly / quarterly / monthly [S4] |
| *Risikobeitrag* | **Zero** — the death benefit is the account value, so there is no sum at risk | design consequence **[std]** |
| *Stornoabzug*; transfer charge | **2,0 %** of the account on surrender; **50,00** flat on an *Anbieterwechsel*, with **no** *Stornoabzug* (`stornoabzug_rate`, `charge_transfer_pp_once`, rows of `param_tariff_type.csv`) | § 169 Abs. 5 VVG requires a deduction to be "vereinbart, **beziffert** und angemessen" [REG-R28]. **The transfer-charge ceiling is 150,00 and gap 8 closes** — AltZertG § 1 Abs. 1 Satz 3 [R1]; 50,00 is what one fund provider charges [S9] and one insurer charges nothing [S4]. Levels **[std]** (7) |
| *Rentenfaktor* margin | **30 %** (`rentenfaktor_margin`, a row of `param_tariff_type.csv`) off the actuarially fair factor, carrying the *Sicherheitsabschlag* and the whole payout-phase loading | **[std]** (8). The construction — per 10 000 €, monthly, higher of guaranteed and current — is now established in a Riester wording [S6]; the **margin** is not |
| Annuitisation interest basis | **1,00 %** (`annuity_rechnungszins`, a row of `param_tariff_type.csv`), the *Höchstrechnungszins* in force from 1 January 2025 | [REG-R15]; use of the cap **[std]** (8) |

3. The *Höchstzinssatz* caps the rate at which the **Deckungsrückstellung** is computed, not the rate
   a policy guarantees [R22] [REG-R14]; a tariff may guarantee less, and DeckRV § 2 Abs. 2 fixes
   whatever rate was used at conclusion "für die gesamte Laufzeit des Vertrages", which is why
   `rechnungszins` is a model point attribute. **A retrieved wording now proves the "may guarantee
   less" limb**: Debeka's 1 January 2025 Riester tariff uses **0,9 %** where the cap of that vintage
   is 1,00 % [S6]. Using the cap of the vintage remains the highest defensible value and so makes the
   guarantee **cheapest**; a lower tariff rate widens the *Garantielücke*.
4. **No declared rate was established for any Riester tariff at any carrier** (gap 12). 2,30 % is a
   round number in the region German life insurers declared in the mid-2020s [REG-R53]
   `[unverified]`, and 0,50 % is a stress, not a forecast. This is the single most consequential
   **[std]** in the file, because — as the product spec argues — **the guarantee's realised cost is
   a declared-rate question, not a *Rechnungszins* question**, and model point 11 exists to make
   that visible.
5. The accumulation-phase risk result is nil by construction here (no sum at risk), and no cost
   result was established. Setting both to zero keeps the surplus mechanic to the one component the
   corpus does establish, the *Zinsüberschuss*, and states the omission rather than burying it.
6. **Which surplus components may close a guarantee shortfall is still not established** (gap 9),
   and this pass can now say precisely why rather than merely that. AltZertG § 1 Abs. 5 does define
   the *gebildetes Kapital* for an insurance contract as the *Deckungskapital* "zuzüglich bereits
   zugeteilter Überschussanteile, des übertragungsfähigen Werts aus Schlussüberschussanteilen sowie
   der nach § 153 Abs. 1 und 3 des Versicherungsvertragsgesetzes zuzuteilenden Bewertungsreserven"
   [R1] — but that definition governs the **transfer** value, and the guarantee of § 1 Abs. 1 Satz 1
   Nr. 3 speaks only of what must "für die Leistungserbringung zur Verfügung stehen". The GDV model
   wording repeats the guarantee without naming components [S2] § 1 Abs. 10, and uses the § 1 Abs. 5
   list only for the transfer value at its own § 11 Abs. 2. So the retrieved documents are **silent
   on the point** rather than absent, which is a different and more useful kind of gap. The model
   counts all of them, the provider-favourable reading; counting only the vested *Deckungskapital*
   and *Überschussguthaben* raises the projected guarantee cost, and that variant is sensitivity 4.
7. **Charge figures now exist, and this footnote's premise is withdrawn.** One complete tariff basis
   is in hand — CosmosDirekt LA 1005 A § 11 [S4]: acquisition **1,0 % of the *Eigenbeiträge*** spread
   over at least five years; administration **2,1 %** of each *Eigenbeitrag*, **2,1 %** of capital
   transferred in and **6,0 % of each Zulage**; a sub-annual loading of +3,0 / +2,0 / +1,0 percentage
   points; **0,13 %** of the accumulated *Beitragssumme* taken monthly pro rata from the
   *Deckungskapital*, also when paid up; **1,5 %** of the annual annuity in payment; and **nil**
   *Stornoabzug* and **nil** transfer charge. Two disclosed totals are in hand too — *Effektivkosten*
   of **1,45** and **1,33 Prozentpunkte** at a fund house [S9]. Every level in this table nonetheless
   stays **[std]**, for a changed reason: **one tariff is not a range**, and the one observation
   differs from the composite in level, in base and in mechanic. It is recorded here so that the next
   calibration starts from a document rather than from a round number.
8. German market *Rentenfaktoren* sit materially below the actuarially fair factor — a proposition
   the 0,1 % interest basis behind Debeka's guaranteed factor makes concrete [S6]. Rather than deduct
   a percentage from each annuity payment **and** apply a conservative factor, which double-counts,
   the whole loading sits in the factor, and the insurer's real payout-phase administration is a
   per-policy expense cash flow — **which is not what the market does**: AltZertG § 2a Satz 1 Nr. 1
   Buchst. f permits a charge as a percentage of the benefit paid and one carrier levies 1,5 % of the
   annual annuity [S4]. The consequence to check is unchanged: `rentenfaktor_curr()` and the annuity
   table are **consistent by construction** while `rf_guar_pp` is an independent contract
   term, and the **higher** applies when they disagree. **That rule is no longer [std] by default** —
   Debeka drafts it in terms, "Die höhere Rente wird ausgezahlt (Günstigerprüfung)" [S6] — but the
   **level** of both factors is, and the design is not universal: neither the GDV model wording nor
   the CosmosDirekt wording uses a *Rentenfaktor* at all [S2] [S4] (gap 9).

### Model-relevant contradictions found in the 2026-08-30 provenance pass

**Three retrieved documents contradicted rules this model implemented. The first, the
*Kleinbetragsrente* threshold, was applied on the acceptance of 2026-11-09; the other two have not
been, because each is a model change: it moves the worked example below and the golden tests with
it.**
They are set out here so that a reader of the anchor's numbers knows which of them rest on a rule the
documents now show to be wrong.

| What the model does | What the retrieved document says | Direction of the error |
|---|---|---|
| `kleinbetrag_threshold_mth = 39.55` (an item of the core file `param_core.csv`), being **1 %** of the monthly *Bezugsgröße*; **corrected** to 59.33 on the acceptance of 2026-11-09 | § 93 Abs. 3 Satz 2 Nr. 1 EStG: "eine monatliche Rente …, die **1,5 Prozent** der monatlichen Bezugsgröße nach § 18 des Vierten Buches Sozialgesetzbuch nicht übersteigt" [R15]. On the 2026 *Bezugsgröße* of 3 955,00 €, **59,33 €** | The threshold was **a third too low**, so **too few** model points commuted. Model points 4, 5, 10 and 13 commuted at 39,55 €; at 59,33 € model points 7, 9 and 11 join them |
| `is_kleinbetrag()` tests the annuity payable **after** the elected *Teilkapitalauszahlung* | [S2] § 1 Abs. 3: "**Eine Abfindung erfolgt nicht, wenn die Leistung nur aufgrund einer Teilkapitalauszahlung gemäß Absatz 4 auf eine Kleinbetragsrente sinkt.**" The test belongs on the annuity the whole conversion capital would buy | The test trips **more often** than the wording allows: a point whose lump sum alone takes the annuity under the threshold commutes, as model point 11 does (60,90 € a month on its whole capital, 42,63 € after the lump sum) |
| Administration charge of **4,0 %** applied to the *Eigenbeitrag* and the Zulage **at the same rate** | [S4] § 11 Abs. 2: **2,1 %** of each *Eigenbeitrag* and **6,0 %** of each Zulage — the Zulagen charged at nearly three times the rate | The composite **undercharges** the Zulagen relative to the one tariff observed, which matters most on the low-income cells where the Zulagen are the majority of the contribution |

Two further differences are **not** contradictions but are worth recording beside them: the model's
frequency loading is a multiplicative factor on the contribution where the observed one is an
addition to a charge rate [S4]; and the model's flat 2,0 % *Stornoabzug* cannot express the
interest-linked market-value adjustment one carrier uses [S6]. Both are **[std]** choices whose
mechanic, not only whose level, now has an observed alternative.

### (c) Behavioural and experience assumptions (the modeller's view)

**Every input in this class is [std]. No behavioural rate was established for any German Riester
book, for any year** — no *Stornoquote*, no *Beitragsfreistellung* rate, no transfer-out rate, no
commutation take-up (gap 16). Each rationale below is an argument from the statutory consequences,
not from data.

| Input | Value | Rationale |
|---|---|---|
| Accumulation mortality `mort_table` = `dav2008t_proxy` | **[std]** proxy of the core's table factory standing in for **DAV 2008 T** [REG-R48], Makeham by sex over ages 0 to 120 and read without a birth year, applied on the own sex with `mort_be_factor = 0.75`, the step down from the first-order margin of DAV 2008 T (bib `DAV-Fortbildung/DAV vor Ort/Niedersachsen-Bremen/NBr-2022-11-08_Keil_Klimwandel-und-LV.pdf` p. 4), one view of the table with FRV and KLV (acceptance of 2026-11-09, was 0.80) | The DAV tables are proprietary and **not redistributed** [REG-R47]. A death-benefit basis carries **no** improvement projection, because for death cover improvement favours the insurer |
| Annuity mortality `annuity_mort_table` = `dav2004r_proxy` | **[std]** **generational** proxy of the core's table factory standing in for **DAV 2004 R** [REG-R49]: `q(x, g) = q_base(x) · (1 − trend(x))^(g + x − 2005)` at the birth year `g`, the model point's `birth_year`, issue year less issue age on every shipped point, the base year 2005 the table's own (`dav2004r_proxy_base_year`); applied on the own sex with `annuity_mort_be_factor = 1.15`, and at factor 1 on the unisex blend, `unisex_mix_male = 0.45`, in the annuity factor, all three rows of `param_tariff_type.csv` | The one structural property that is **not optional** is that the basis is generational, read at the cohort; a period-table proxy understates a twenty-year-deferred annuitisation by a margin that dwarfs every other assumption [REG-R49] |
| Why two factors, in opposite directions | 0.75 on the death basis, 1.15 on the annuity basis | The direction of prudence **forks by product** [REG-R47]: a first-order death table assumes mortality **higher** than expected, a first-order annuity table **lower**. The best estimate therefore sits below the one and above the other |
| Surrender `lapse_rate(t)` | **0,8 %** p.a. at contract durations 1–5, **0,6 %** at 6–10, **0,4 %** from 11 | Materially **below** a Schicht-3 rate, because a *Kündigung* repays all Zulagen and all § 10a relief (§ 93 Abs. 1 Satz 1) and taxes the growth (§ 22 Nr. 5 Satz 3) [R14] [REG-R42], and because EStG § 97 makes the subsidised capital non-transferable and ZPO § 851 Abs. 1 therefore unattachable [R16] [REG-R40] |
| Transfer out `transfer_rate(t)` | **1,2 %** p.a. at durations 1–5, **0,9 %** at 6–10, **0,6 %** from 11 | Set **above** surrender, because the *Wechselrecht* is free of subsidy consequences (§ 93 Abs. 2 Satz 1 EStG) [R1] [R14] and is therefore the rational exit; the ceding provider may charge at most 150,00 € for it and one retrieved insurer charges nothing [S4]. A model carrying only a lapse rate has mis-specified the book |
| *Beitragsfreistellung* | A **model-point switch** (`pup_m`, read as `bfs_year()`), not a decrement | (9) |
| Income growth | **2,0 %** p.a. on the anchor's `income_schedule` path | A round real-plus-inflation number; it decides when the 2 100 € ceiling binds and so the shape of the contribution stream |
| Commutation take-up | **Computed, not assumed** — the model tests the annuity against the threshold | The one behavioural quantity here that does not need a rate |
| *Teilkapitalauszahlung* take-up | **30 %** on the anchor, 0 % on model point 12 | German commentary reports the lump sum as usual `[unverified]`; **gap 10 records that this rests on nothing** |
| Expenses `expense_admin_pp_ann`, `expense_annuity_pp_ann`, `expense_claim_pp_once`, `expense_acq_pp_once`, `expense_acq_bsum_once`, rows of `param_tariff_type.csv` | **30.00** p.a. per in-force policy inflating at **2,0 %** (`expense_infl`, an item of the core file `param_core.csv`); **24.00** p.a. per annuitant; **80.00** per claim; **150.00 + 2,0 %** of `beitragssumme` at issue | No German insurer publishes a unit cost. The per-policy maintenance figure carries the Zulage administration — the *Dauerzulageantrag* (§ 89 Abs. 1a), the annual data transmission (§ 89 Abs. 3), the quarterly reclaim remittance (§ 90 Abs. 3), the *Leistungsmitteilung* (§ 22 Nr. 5 Satz 7, due on first receipt and on change rather than annually) and the separate annual information duty of AltZertG § 7a [R4] [R11] [R12] — which is a real and product-specific cost |
| Commission | **2,5 %** of `beitragssumme` at issue for the generations `2015`, `2017` and `2022`, **4,0 %** for the generations `2002`, `2004`, `2005`, `2006`, `2007` and `2012` (`comm_acq_bsum_once`, a row of `param_tariff_type.csv` and one of `param_keyed.csv` per older generation); **1,5 %** of contributions thereafter (`comm_renew_prem_inst`, a row of `param_tariff_type.csv`) | The initial rate of the newer generations is set at the *Höchstzillmersatz* [REG-R16] [REG-R20]; the 4,0 % of the older ones lies above it, by the owner's decision of 2026-11-30. **The cash leaves at issue while the charge is recovered over five years** [R1]; that gap is the new-business strain and it is carried by the insurer |

9. ***Beitragsfreistellung* is the German Riester book's dominant exit** [R25], and the model
   represents it as a **switch on the model point** rather than as a decrement. The reason is
   structural, not laziness: a paid-up policy and a premium-paying one have **different account
   values and different guarantee accumulators** from the moment they diverge, so a
   *Beitragsfreistellung* **rate** would require the projection to carry two account values and two
   guarantee accumulators per model point, and then four, and so on. A scalar single-model-point
   projection cannot do that without doubling every recursion. The honest representation is a
   dedicated model point (10) that goes paid-up at `t = 3`, plus this statement that a real book
   needs a paid-up cohort split. It is listed again under *Key sensitivities*.

---

## Cash flow components and recursions

### Notation, defined once and used throughout

| Symbol | Cells | Meaning |
|---|---|---|
| `t` | — | Projection **month**, **0-based**: `t = 0 … 12n − 1`, `12n = proj_len()` |
| `k`, `n` | `proj_year(t)`, `proj_len_y()` | Projection **year**, `t // 12`, **0-based**: `k = 0 … n − 1`; the contractual contract year is `d(k) + 1 = duration_init + k + 1`, which is `k + 1` only on a point projected from its own inception (`duration_init = 0`) |
| `T` | `k_conv()` | The conversion year; `12T = t_conv()` is the conversion month |
| `x(k)`, `τ(k)`, `d(k)` | `age_y`, `calendar_year_y`, `duration_y` | Attained age, calendar year, completed contract years at the **start** of projection year `k`, all stepping on the anniversary (so `d` is 0-based; the contract-year band is `d(k) + 1`). `age(t)`, `calendar_year(t)` and `duration(t)` read the same three from a month |
| `l(t)` | `pols_if(t)` | Policies in force at the **start** of month `t`; `l(0) = pols_if_init()` |
| `q(t)`, `w(t)`, `θ(t)` | `mort_rate`, `lapse_rate`, `transfer_rate` | **Annual** decrement rates of the year month `t` falls in |
| `q_mth`, `w_mth`, `θ_mth` | `mort_rate_mth`, `lapse_rate_mth`, `transfer_rate_mth` | Their geometric twelfths — **the rates the recursion applies** |
| `Y(k)`, `E(k)` | `income_ref(k)`, `eigenbeitrag_pp(k)` | Reference income; the *Eigenbeitrag* paid before the frequency loading, `E°(k)·s(k) + R(k)`: the agreed *Eigenbeitrag* `E°(k)`, `eigenbeitrag_sched_pp(k)`, times the core's share `s(k)`, `prem_flow_share_y(k)`, of the year's instalments that fall due in a month in which the contribution flows, plus the back payment of deferred instalments `R(k)`, `prem_back_paid_pp(k)`, 0.0; beside it the unsubsidised contribution paid `X(k)`, `contrib_extra_paid_pp(k)`, `contrib_extra_pp · s(k)` while in accumulation |
| `M(k)` | `mindesteigenbeitrag_pp(k)` | The § 86 minimum own contribution |
| `Z*(t)`, `Ẑ(t)`, `Z(t)` | `zulage_entitlement_pp`, `zulage_granted_pp`, `zulage_pp` | Full entitlement; entitlement after the Kürzung; the amount **credited** in year `t` |
| `φ` | `prem_freq_load_mth(12k)` | Frequency loading of the year's first month, a **charge** and not a credit; the constant `prem_freq_load()` where no change of the frequency is agreed |
| `C(k)` | `contrib_total_pp(k)` | `E(k)·φ + Z(k) + X(k)` while in accumulation |
| `K_a(k)`, `K_v(k)` | `acq_charge_pp`, `admin_charge_pp` | Acquisition and administration charges |
| `S(k)` | `prem_to_av_pp(k)` | The *Sparbeitrag*, `C(k) − K_a(k) − K_v(k)`; **may be negative** |
| `D(k)`, `U(k)`, `A(k)` | `dk_pp`, `surplus_acct_pp`, `av_total_pp` | *Deckungskapital*, *Überschussguthaben*, and `A = D + U` |
| `i`, `j(k)` | `rechnungszins`, `decl_rate(k)` | Guaranteed rate; declared *laufende Verzinsung*, with `j ≥ i` |
| `G(k)`, `κ(k)` | `guar_pp`, `guar_carve_out_pp` | The *Beitragsgarantie* accumulator; the biometric carve-out |
| `Λ` | `garantieluecke_conv_pp()` | The *Garantielücke* funded at *Rentenbeginn* |
| `V` | `capital_conv_pp()` | The conversion capital |
| `ä` | `ann_factor()` | `ä⁽¹²⁾(x(T))` on the **first-order** annuity basis, the unisex blend at the birth year (the own sex for the generations 2002, 2004 and 2005, `mort_tariff_unisex` 0), at `annuity_rechnungszins` |
| `R`, `R_g`, `R_c` | `rentenfaktor_applied`, `rf_guar_pp`, `rentenfaktor_curr` | Applied, guaranteed and current *Rentenfaktor* |
| `a(k)` | `annuity_pp(k)` | The **annual** annuity, a reporting figure: twelve monthly instalments |
| `a(k)/12` | `annuity_month_pp()` | The monthly instalment, which is what is paid |

### The subsidy chain

The whole chain is **annual** and takes `k`: the entitlement is determined per contribution year
and the ZfA pays the provider once, in the following one.

    Y(k)   = income_init                       for k = 0
           = income(k − 1) from income_schedule for k ≥ 1

    Z*(k)  = 175·unmittelbar(k) + 185·n_pre(k) + 300·n_post(k) + 200·bonus(k)
    M(k)   = max( 60 , min( 0.04 · Y(k) , 2 100 ) − Z*(k) )
    E(k)   = contrib_ratio · M(k)        (contrib_form = mindest)
           = contrib_fixed_pp            (contrib_form = fixed)
           = 0                           (k ≥ bfs_year ≥ 0, or k ≥ T)
    Ẑ(k)   = Z*(k) · min( 1 , E(k) / M(k) )
    Z(k)   = zulage_init_pp   for k = 0;   Ẑ(k − 1)   for 1 ≤ k ≤ T;   0 for k > T

On the monthly frame both the *Eigenbeitrag* and the Zulage fall in the **first month** of the
projection year — `prem_due(t)`, `t % 12 == 0` before `t_conv` — and in no other: the *Ratenzuschlag* prices a
fractionated payment mode by loading the amount rather than by moving the contribution year, and
the ZfA does not fractionate at all.

**Two lags, and they are different lags.** `Y(k)` looks back one calendar year because the statute
says the base is the previous year's earnings [R10]; `Z(k)` looks back one projection year because
the ZfA pays in arrear [R11]. Collapsing them into one is pitfall 1. Note also that `Z(T)` is
**non-zero** — the final contribution year's Zulage lands in the conversion year and must be
credited, guaranteed and converted before the guarantee is tested (pitfall 2).

### The Zulage on the month grid

Since phase B the projection lag of the Zulage is a number of months, the core item `zulage_lag_m`, 12: the Zulage of contribution year `j` reaches the contract in month `12 j + zulage_lag_mth()` of the frame. `Z(k)` above is `zulage_earned_pp(k - zulage_lag_y())`, the Zulage of the year whose month falls in year `k` (`zulage_init_pp` for the year before the frame), credited at the start of year `k`; `zulagen(t)` pays it in month `zulage_lag_mth_in_year()` of the year, the first on the item. `Ẑ(k)` is 0 in a year whose *Förderberechtigung*, the column `eligibility` of *zulage_schedule.csv* read by `zulage_eligibility(k)`, is `none` (`unmittelbar` and `mittelbar` draw it alike; the shipped paths are `unmittelbar`, `mittelbar` and `foerderende`, the last one `none` from the eleventh year on). A reclaim of Zulagen by the allowance office is an entry of the core's account movements, `subsidy_move_columns()`: where the hook `zulage_reclaim_on()` is True, `zulage_reclaim_pp(k)` leaves the *Deckungskapital* at the end of year `k`, lowers the *Beitragsgarantie* and the subsidised pool by the same amount and is paid in `zulagen_reclaimed` (`docs/core.md`, "The Zulage of the Riester-Rente").

A further delay of the Zulage is the model point's column `zulage_delay_extra_m`, whole months, and only `zulage_lag_mth()` reads it: `zulage_lag_mth() = zulage_lag_m + zulage_delay_extra_m`. The Zulage of contribution year `j` is credited in projection year `j + zulage_lag_mth() // 12` and its cash falls in month `12 j + zulage_lag_mth()`. The Zulage owed at the valuation date, `zulage_init_pp`, is credited one projection year later for each whole year of delay, and a Zulage that would arrive after the conversion year is dropped, as a lag of two years or more already drops the last contribution year's. The annual account still credits the Zulage at the start of the projection year its month falls in, so the months of delay carry no interest of their own (the open point of the Zulage). The neutral value `0` changes nothing and raises no error; a negative value raises `ValueError` naming the column. Schema point 23 states 12, so it carries the longer lag.

**The path `foerderende` (the end of the *Förderberechtigung* during the accumulation).** A saver whose eligibility ends after ten years, because they are no longer compulsorily insured, draws no Zulage from the eleventh contribution year on; the contributions run on as unsubsidised money in the subsidised pool. The row `zulage_id` = `foerderende` of `zulage_schedule.csv` carries `unmittelbar` 1 and `eligibility` `unmittelbar` for `t` 0 to 9, the Grundzulage alone, and `unmittelbar` 0 and `eligibility` `none` for `t` 10 to 59 (decision of the owner, 2026-12-08). From `t` 10 on `zulage_entitlement_pp(k)` and `zulage_granted_pp(k)` are 0.0, so `zulage_pp(k)` is 0.0 from projection year 11 on, the Zulage of contribution year 9 being the last one credited (in year 10). The *Mindesteigenbeitrag* `M(k)` of such a year is struck as for an eligible one, `max(60, min(0.04 · Y(k), 2 100))` with no Zulage to deduct, and the contribution of the year, `contrib_ratio · M(k)`, is paid into the subsidised pool `pool_gefoerdert`, which `pool_gefoerdert_pp(k)` fills from `eigenbeitrag_pp(k)` whatever the eligibility. The other paths are unchanged.

### The agreed change of the payment frequency

An agreed change of the *Zahlweise* is an event of the model point: `change_m`, the policy month from
which the new frequency holds, counted from 1 (0 for never), and `prem_freq_next`, the frequency from
that month on (`-` for no change). The core's hook `prem_freq_changes()` is empty; the product's
override returns `((change_m(), prem_freq_next()),)` where `prem_freq_next() ≠ -` and `change_m() > 0`,
and `()` otherwise, and `prem_freq_mth(t)` reads that pair through `event_value`. A change whose month
lies up to the valuation date acts in no month, which the core decides and the hook does not test.

The loading of contribution year `k` is the loading of its first month, `φ(k) = prem_freq_load_mth(12k)`,
the cell the year's contribution is struck in (`prem_due(t)` falls on the same month):

    E(k)   = E°(k) · s(k) + R(k)                         unchanged, unloaded
    paid   = E(k) · φ(k)                                 eigenbeitrag_paid_pp(k)
    K_v(k) = (charge_admin_prem_inst + …) · B(k) + charge_admin_pp_ann
           + E(k)·(φ(k) − 1)                             admin_charge_pp(k)

Both loading cells read the same month, so the loading is taken exactly once: `S(k)` and every quantity
downstream of it (the account, the *Beitragsgarantie*, the Zulage, the benefits) stay independent of the
frequency, and only `premiums(t)` rises, by `E(k)·(φ(k) − 1)`. There is no fee on the change. Where
`change_m` is 0 or `prem_freq_next` is `-`, `φ(k)` equals the constant `prem_freq_load()` of every year, and
no error is raised; a value of `prem_freq_next` the frequency table has no row for raises `ValueError`
only where the trigger is set. A change in the middle of a projection year takes effect from the next
year's contribution, since the loading is struck at the year's first month.

### The agreed premium adjustment (*Eigenbeitrag*)

An agreed change of the own contribution is an event of the model point: `prem_adj_m`, the policy month from which the adjustment holds, counted from 1 (0 for never), and `prem_adj_factor`, the factor on the agreed *Eigenbeitrag* (1.0 for none). The core reads both columns through `prem_adj_m()` and `prem_adj_factor_agreed()`; the product's cell `prem_adj_factor_k(k)` gives the factor of contribution year `k`:

    f(k) = prem_adj_factor_agreed()   where event_in_effect(prem_adj_m(), 12k) holds
    f(k) = 1.0                        otherwise

The test is made on the first month of the year, `12k`, so the year is adjusted from its own start on or after the event's month: a year that begins before `prem_adj_m` is not adjusted, and an event month inside a year takes effect from the next year's contribution, as the loading of the frequency does. On `prem_adj_m` 0 the factor is 1.0 everywhere, and an event month up to the valuation date is past and acts in no month; neither raises an error.

The factor acts on the agreed contribution, in both forms of it:

    E°(k) = ( contrib_ratio · M(k) ) · f(k)     mindest form, eigenbeitrag_sched_pp(k)
    E°(k) = contrib_fixed_pp · f(k)             fixed form,   eigenbeitrag_sched_pp(k)

Everything downstream reads `E(k) = eigenbeitrag_pp(k)` and therefore follows the adjusted amount: the saver's payment `E(k)·φ`, the Zulage's § 86 Kürzung `Z*(k) · min(1, E(k)/M(k))`, the *Sparbeitrag* base, the charges on the contribution and the *Beitragsgarantie*. The adjustment is not a re-run of the minimum: `M(k)` itself, the unsubsidised contribution `X(k)`, the Zulage entitlement `Z*(k)` and the *Mindesteigenbeitrag* floor are unchanged, and a factor below `contrib_ratio` lowers the paid contribution against the minimum exactly as an underpayment does. The minimum is not checked: a factor that takes `E(k)` below `M(k)` cuts the Zulage in the proportion of § 86 and raises no error, and the Förderhöchstbetrag is not tested. Where the factor is 1.0 in a year, the year is unchanged, and on the neutral values the rule changes no cell.

Consequences: the account, the *Beitragsgarantie* and the benefits follow the contribution actually paid, and no check cell is changed.

### Contributions, charges and the *Sparbeitrag*

All of it is **annual** and takes `k`: one contribution, two charges, one *Sparbeitrag* a year. The contributions are those paid: `E(k) = ( E°(k) · s(k) + R(k) ) · 1{is_accum_y(k)}` and `X(k) = contrib_extra_pp · s(k) · 1{is_accum_y(k)}`, with the agreed *Eigenbeitrag* `E°(k)`, the core's share `s(k)` of the year's instalments that flow and the back payment `R(k)`, 0.0 (variable table above).

    B(k)   = E(k) + Z(k) + X(k)                                     charge base, unloaded
    C(k)   = E(k)·φ + Z(k) + X(k)                                   cash actually received
    K_a(k) = Σ_{t ∈ [12k, 12k+11], t < min(m, 12T)} acq_open_pp_init / m
                                                           if acq_open_pp_init > 0 (open cost, below)
    K_a(k) = charge_acq_bsum_once · beitragssumme / 5      otherwise, if d(k) < 5 and k ≤ T, else 0
           (charge_acq_bsum_once of the point's generation: 0,040 for 2002–2012, else 0,025;
            charge_acq_makler_bsum_once = 0,040 on a makler point that is not a Nettotarif;
            0 on a direkt point that is not a Nettotarif; 0 on every Nettotarif)
    K_v(k) = (charge_admin_prem_inst + acq_run_prem_direkt · 1{direkt, not Nettotarif}) · B(k)
           + charge_admin_pp_ann + E(k)·(φ − 1)
    S(k)   = C(k) − K_a(k) − K_v(k)
           = B(k) − K_a(k) − charge_admin_prem_inst · B(k) − charge_admin_pp_ann

`E(k)·(φ − 1)` is the frequency loading: the saver pays `E(k)·φ` and only `E(k)` reaches the
*Sparbeitrag* base, so the loading is a charge and never enlarges the account or the guarantee
(pitfall 11). **`C(k)` is the cash received and therefore carries the loading, which `K_v(k)`
then takes straight back out; the administration charge's percentage base `B(k)` is the
unloaded contribution.** The second line above is the algebraic consequence: `S(k)` is
independent of `φ`, which is what pitfall 11 asserts — and it is why the contribution keeps the
annual grid on a monthly frame, φ pricing a fractionated mode by loading the amount rather than
by moving the contribution year. An earlier draft of these notes wrote
`S = C − K_a − K_v` with an **unloaded** `C` and a `K_v` that already carried `E(φ − 1)`, and so
deducted the loading twice; see *Changes the model stage made to these notes*. `K_a` continues for its five contract years **whether or not contributions are paid**,
so on a *beitragsfrei* contract `S(k)` is negative and the *Deckungskapital* falls — which is the
mechanic model point 10 exists to show. The administration charge falls on the **Zulagen as well as
the *Eigenbeitrag***, and **gap 14 is closed**: German tariffs do charge them. The GDV model wording
permits a charge on "jeder Zulage und Zuzahlung" and takes the acquisition-cost element "einmalig zum
Zeitpunkt des Zuflusses" [S2]; Debeka drafts the same [S6]; Union Investment discloses acquisition
cost as a percentage "der eingezahlten Beiträge (inkl. Zulagen)" [S9]; and CosmosDirekt puts a number
on it, **6,0 %** of each Zulage against **2,1 %** of each *Eigenbeitrag* [S4]. **The model charges
both at the same rate, which that one observation contradicts** — see *Model-relevant contradictions*
above. It is material for the reason the note always gave: in the low-income cases the Zulagen are
the majority of `C(k)`. The model's **[std]** is now a level, not a structural guess.

**The open acquisition cost of the in-force book.** The model point carries `acq_open_pp_init` (EUR per
policy, 0 by default: the amount derived from the duration) and `acq_m_left_init` (months, 0 by default).
Where `acq_open_pp_init > 0`, that amount replaces the duration-derived instalments still to come. It is
amortised from the valuation date in equal monthly parts over `acq_m_left_init` months: each month
carries `acq_open_pp_init / acq_m_left_init`, and the account reads the year's rate `K_a(k)` as the sum of
the parts that fall in projection year `k`, the months `12k … 12k + 11` before the end of the amortisation
and before the conversion month `12T`. Whatever is still open at *Rentenbeginn* lapses. The instalment is
taken from the account in every year, the years without a contribution included, exactly as `K_a` above;
`S(k)` and the *Deckungskapital* therefore fall in the same way. The cell is `acq_open_charge_pp(k)`, read
through `acq_charge_pp(k)`; the cells are `acq_open_pp_init()` and `acq_m_left_init()`, read through
`model_point()`. Where `acq_open_pp_init > 0` and `acq_m_left_init = 0` the model raises a `ValueError`
naming both columns. The neutral value `acq_open_pp_init = 0` changes nothing, whatever
`acq_m_left_init` holds, and no `check_` cell is changed by the rule: the account roll-forward closes on
`prem_to_av_pp(k)`, which carries it.

### Premium arrears set off against the account

The column `arrears_pp_init` holds the instalments due and not paid at the valuation date
(*Beitragsrückstand*). They are set off once, at `t_start()`, against the opening *Deckungskapital*:
`av_open_pp()` = `max(0, av_pp_init − arrears_pp_init + manual_adj_pp_init)` per policy, and `dk_pp(0)` returns it. The arrears
reduce the amount from which the paid-up benefit is formed, and they are settled against due benefits
(§ 165 Abs. 3 VVG and the policy terms). The model keeps one account per contract from which every benefit is
formed, so the set-off is taken from that account, and not below 0. It applies in whatever premium state the
contract is in (`prem_status`). The guarantee accumulator `guar_pp_init`, the *Überschussguthaben*
`av_sur_pp_init`, the premiums paid to date and the Zulagen are not reduced. The guarantee shortfall
`garantieluecke_conv_pp()` grows where the reduced account ends below the guarantee. The cell
`av_open_pp()` takes the set-off from the column in one step; `arrears_pp_init()` is read by no other
formula. On a point with `arrears_pp_init` = 0 the cell is the column `av_pp_init` itself, and nothing
changes and no error is raised. Point 19 carries 100,00 € and its result changes by design. No `check_` cell
is changed: the account roll-forward starts from `dk_pp(0)`, which carries the set-off.

### Manual correction added to the opening account

The column `manual_adj_pp_init` is a hand-booked correction of the contract value (*Altlast der
Bestandsführung*), in euros per policy, positive or negative. It is credited to the account once, at
`t_start()`, in the same cell as the arrears: `av_open_pp()` = `max(0, av_pp_init − arrears_pp_init +
manual_adj_pp_init)`, floored at 0, the way the *Deckungskapital* of the Kapitallebensversicherung takes its
manual correction. The guarantee accumulator `guar_pp_init`, the *Überschussguthaben* `av_sur_pp_init` and the
Zulagen are not changed; every benefit follows the account. On a point with `manual_adj_pp_init` = 0.0 nothing
changes and no error is raised. Point 19 carries a positive correction and its result changes by design. No
`check_` cell is changed.

### The account: two balances, one credited rate

Both balances are **annual**, credited once a *Versicherungsjahr*, and take `k`.

    D(0) = av_open_pp() = max(0, av_pp_init − arrears_pp_init),  U(0) = av_sur_pp_init,  A(k) = D(k) + U(k)

    int_guar_pp(k)    = i · ( D(k) + S(k) )
    int_surplus_pp(k) = ( j(k) − i ) · ( D(k) + S(k) )  +  j(k) · U(k)
    int_credited_pp(k)= int_guar_pp(k) + int_surplus_pp(k)

    D(k + 1) = ( D(k) + S(k) ) · ( 1 + i )
    U(k + 1) = U(k) + int_surplus_pp(k)
    A(k + 1) = A(k) + S(k) + int_credited_pp(k)

The split is **guarantee accounting, not two investment strategies**: the whole account grows at
`j(k)`, and `D` is carved out of it as the part the *Rechnungszins* guarantees. The German
arithmetic error this prevents is adding the declared *laufende Verzinsung* **to** the
*Rechnungszins*: `j` already **includes** `i`, and `j − i` is the *laufende
Zinsüberschussbeteiligung* [REG-R53] (pitfall 10). Within-year points are
`av_total_pp_at(k, "BEF_PREM") = A(k)`, `av_total_pp_at(k, "AFT_PREM") = A(k) + S(k)` and
`av_total_pp_at(k, "AFT_INT") = A(k + 1)`, with
`av_total_at(k, timing) = av_total_pp_at(k, timing) · l(12k)` — the count at the **start of the
year**, which is where the contribution is credited.

### The agreed transfer in (*Anbieterwechsel* herein)

An agreed transfer in is an event of the model point: `transfer_in_m`, the policy month in which the capital of another provider comes in, counted from 1 (0 for never), and `transfer_in_amount`, the capital per policy in euros (0.0 for none). The product reads both only through the core's `event_acts(transfer_in_m())` and `transfer_in_amount()`. On the neutral values, or where the event is past or lies behind the frame, no entry is added and no error is raised. The opening columns `transfer_in_pp_init` and `transfer_in_guar_pp_init` are read by no formula; the agreed event is the one route of the capital into the frame.

The capital is one payment into the account of one projection year:

    transfer_in_year()  = (event_t(transfer_in_m()) + 11) // 12      -1 where event_acts is false
    transfer_in_pp(k)   = transfer_in_amount()  for k = transfer_in_year(), else 0.0

The event month is booked at the start of the projection year that begins in it, and where it lies inside a year at the start of the next one, the same rule as the core's grid (`account_move_origin_mth()` is 0). Above the core's two lists, `account_move_columns()` appends, while the event acts and `transfer_in_amount()` is above 0.0, the two entries

    ("transfer_in",      transfer_in_pp, "dk",               "start", "transfer_in", True)
    ("transfer_in_pool", transfer_in_pp, "pool_gefoerdert",  "start", "",            False)

The first moves the *Deckungskapital* at the timing `start`, before the year's interest, so it earns the year's interest and every later year's; it pays into the column `transfer_in` in the first month of that year, as income in `net_cf`; and it moves the *Beitragsgarantie* by the full amount. The second records the same amount in the subsidised pool, the money whose benefit is taxed in full, with no column and without moving the guarantee. On the neutral values both lists are the core's, unchanged.

Consequences:

- **Account.** `dk_pp(k)` carries the amount from the year after `transfer_in_year()` on, and `av_total_pp` with it; the *Überschussguthaben* is not touched.
- **Beitragsgarantie.** `guar_pp(k)` rises by the full amount from the year after `transfer_in_year()`, the guarantee being nominal and not a share of the account, so the full amount is guaranteed.
- **Pool.** `pool_gefoerdert_pp(k)` includes the amount from `transfer_in_year()` on.
- **No charge.** No acquisition, administration or commission charge reads the amount. It is not a contribution: `eigenbeitrag_pp`, `contrib_total_pp`, `prem_to_av_pp` and the commission on the renewal do not change, and no fee falls due on the transferred amount. The cap of AltZertG § 1 Abs. 1 Satz 3 on the charge of the transferring provider is not an input of this rule.
- **No Zulage.** `zulage_entitlement_pp`, `zulage_granted_pp` and `mindesteigenbeitrag_pp` do not read the amount: a transfer in is not a contribution of the year and creates no entitlement.
- **Conversion.** The account and the guarantee at `k_conv()` contain the amount, so the *Beitragsgarantie* test and the conversion capital include it. An event at or after the conversion year, where `accounts_open(k)` is false, acts in no month: the capital is not booked, and no error is raised.
- **Checks.** The roll-forward checks count the movement through `account_moved_pp` and `account_move_guar_pp`; no check cell is changed.

### The agreed withdrawal of capital (*Entnahme*)

An agreed withdrawal is an event of the model point: `wd_m`, the policy month of the withdrawal, counted from 1 (0 for never), and `wd_amount`, the amount per policy in euros (0.0 for none), read by the core as `wd_m()` and `wd_amount()`; and `wd_kind`, the kind of the withdrawal, `none`, `eigenheim` (the *Altersvorsorge-Eigenheimbetrag*) or `versorgungsausgleich` (the pension split on divorce), read by `wd_kind()`. The rule acts only where `event_acts(wd_m())` holds and `wd_amount()` is above 0.0: on `wd_m` 0 or `wd_amount` 0.0, whatever `wd_kind` says, no entry is added and no error is raised. The repayment of the withdrawn capital (`wd_repay_m`, `wd_repay_amount`) is the next section, "The agreed repayment of withdrawn capital".

The withdrawal leaves the *Deckungskapital* of one projection year, the year that contains its month, closed at its end after the year's interest:

    wd_year()  = (event_t(wd_m()) - account_move_origin_mth()) // 12      -1 where event_acts is false
    wd_pp(k)   = -min( wd_amount(), max(0.0, (dk_pp(k) + prem_to_av_pp(k)) · (1 + i_res)) )   for k = wd_year(), else 0.0

The amount is limited to the account at the end of the year, so the withdrawal never takes more than the *Deckungskapital* holds; the Zulagen are not reclaimed and no charge falls on the amount. Above the core's lists, `account_move_columns()` appends, while the event acts and `wd_amount()` is above 0.0, the two entries

    ("withdrawal",      wd_pp, "dk",               "end", wd_column(), True)
    ("withdrawal_pool", wd_pp, "pool_gefoerdert",  "end", "",          False)

The column is `wd_column()`: `claims_va` for the kind `versorgungsausgleich`, `claims_partial` for `eigenheim` and for `none`. The first entry moves the *Deckungskapital* at the timing `end`, so it bears no interest of its year, pays the amount as an outgo of the statement in the column in the last month of that year, and moves the *Beitragsgarantie* by the same amount. The second takes the amount out of the subsidised pool, with no column and without moving the guarantee.

Consequences:

- **Account.** `dk_pp(k)` carries the withdrawal from the year after `wd_year()` on, and `av_total_pp` with it; the *Überschussguthaben* is not touched.
- **Beitragsgarantie.** `guar_pp(k)` falls by the full amount from the year after `wd_year()` on, the guarantee being nominal; the garantieluecke at the conversion is struck on the reduced level.
- **Benefit.** The annuity falls through the account it converts. A withdrawal at or after *Rentenbeginn* has no effect: no account is open from `k_conv()` on, so `account_move_pp` is zero there.
- **Zulage and charges.** No Zulage is reclaimed, no acquisition, administration or commission charge reads the amount, and no contribution changes.
- **Checks.** The roll-forward checks count the movement through `account_moved_pp` and `account_move_guar_pp`; no check cell is changed. The shipped point 20 carries a withdrawal without a named kind and its result changes, as intended.

The division of the capital into the other spouse's contract is not modelled: a *Versorgungsausgleich* is here one payment out of the account into `claims_va`. The repayment of withdrawn capital into the contract is the next section.

### The agreed repayment of withdrawn capital (*Rückzahlung* into the contract)

An agreed repayment is an event of the model point: `wd_repay_m`, the policy month in which capital withdrawn for the home is paid back into the contract, counted from 1 (0 for never), and `wd_repay_amount`, the amount per policy in euros (0.0 for none), read by the core as `event_acts(wd_repay_m())` and by the product as `wd_repay_m()` and `wd_repay_amount()`. The rule acts only where `event_acts(wd_repay_m())` holds and `wd_repay_amount()` is above 0.0: on `wd_repay_m` 0 or `wd_repay_amount` 0.0 no entry is added and no error is raised. The rule does not check whether a withdrawal took place before the repayment or how large it was; that is the schema's concern (`wd_repay_amount` at most `wd_amount` plus `wd_cum_pp_init`).

The repayment is one payment into the account of one projection year, booked as the transfer in is, at the start of the year that begins in the event month, or, where the event lies inside a year, at the start of the next one:

    wd_repay_year()  = (event_t(wd_repay_m()) - account_move_origin_mth() + 11) // 12      -1 where event_acts is false
    wd_repay_pp(k)   = wd_repay_amount()  for k = wd_repay_year(), else 0.0

The timing is the core's grid of the annual account (`account_move_origin_mth()` is 0): the movement falls in month `12 k`, before the year's interest. Above the core's lists, `account_move_columns()` appends, while the event acts and `wd_repay_amount()` is above 0.0, the two entries, behind those of the withdrawal

    ("wd_repay",      wd_repay_pp, "dk",               "start", "premiums", True)
    ("wd_repay_pool", wd_repay_pp, "pool_gefoerdert",  "start", "",         False)

The first moves the *Deckungskapital* at the timing `start`, so it earns the year's interest and every later year's, and it moves the *Beitragsgarantie* by the full amount. It pays into the column `premiums` in the first month of the year. The second records the same amount in the subsidised pool, with no column and without moving the guarantee. On the neutral values both lists are the core's, unchanged.

Consequences:

- **Not a contribution.** The repayment is a payment in without a new subsidy. `premiums(t)` carries it as the core's column of an account move, as a *Zuzahlung* is carried, but no formula that reads the contribution (`eigenbeitrag_pp`, `contrib_total_pp`, `prem_to_av_pp`, `mindesteigenbeitrag_pp`) reads it, so it does not count toward the *Mindesteigenbeitrag*.
- **No Zulage and no charge.** `zulage_entitlement_pp`, `zulage_granted_pp` and `zulage_pp` do not read the amount, so it creates no Zulage. No acquisition, administration or commission charge reads it, so neither the *Ratenzuschlag* nor the administration charge falls on it.
- **Account.** `dk_pp(k)` carries the amount from the year after `wd_repay_year()` on, and `av_total_pp` with it; the *Überschussguthaben* is not touched.
- **Beitragsgarantie.** `guar_pp(k)` rises by the full amount from the year after `wd_repay_year()` on, the guarantee being nominal.
- **Pool.** `pool_gefoerdert_pp(k)` includes the amount from `wd_repay_year()` on.
- **Benefit.** A repayment at or after *Rentenbeginn* has no effect: no account is open from `k_conv()` on, so `account_move_pp` is zero there, and no error is raised.
- **Checks.** The roll-forward checks count the movement through `account_moved_pp` and `account_move_guar_pp`, and the cash flow check reads the `premiums` column of the frame, which `premiums(t)` publishes with the repayment in it; no check cell is changed.

### The agreed Zuzahlung (a payment in beyond the contribution)

An agreed *Zuzahlung* is an event of the model point: `topup_m`, the policy month of the additional payment, counted from 1 (0 for never), and `topup_amount`, the amount per policy in euros (0.0 for none). The rule acts only where `event_acts(topup_m())` holds and `topup_amount()` is above 0.0: on `topup_m` 0 or `topup_amount` 0.0 no entry is added and no error is raised, and an event at or after *Rentenbeginn* acts in no month. The column `topup_effect` is read by no formula: a *Zuzahlung* after *Rentenbeginn* has no effect, and the rule does not ask the state of the contribution.

The payment is a single amount beyond the contribution, booked into the annual account of one projection year, as the transfer in and the repayment are:

    topup_year()  = (event_t(topup_m()) + 11) // 12      -1 where event_acts is false   (the core's account_move_origin_mth() is 0)
    topup_pp(k)   = topup_amount()  for k = topup_year(), else 0.0
    topup_cost_pp(k) = - charge_admin_prem_inst · topup_pp(k)

The event month is booked at the start of the projection year that begins in it, and where it lies inside a year at the start of the next one. Above the core's lists, `account_move_columns()` appends, while the event acts and `topup_amount()` is above 0.0, the three entries

    ("topup",      topup_pp,      "dk",                  "start", "premiums", True)
    ("topup_pool", topup_pp,      "pool_ungefoerdert",   "start", "",         False)
    ("topup_cost", topup_cost_pp, "dk",                  "start", "",         False)

The first moves the *Deckungskapital* at the timing `start`, before the year's interest, so it earns the year's interest and every later year's; it pays into the column `premiums` in the first month of that year, as a payment in, and it moves the *Beitragsgarantie* by the full amount. The second records the same amount in the unsubsidised pool, the money whose benefit falls under the ordinary private-annuity rules, with no column and without moving the guarantee. The third takes the administration charge of the tariff on the payment out of the *Deckungskapital*, with no column and without moving the guarantee. On the neutral values the list is the core's, unchanged.

Consequences:

- **Not a contribution.** The *Zuzahlung* is a payment beyond the contribution of the year and draws no subsidy. `eigenbeitrag_pp`, `contrib_extra_pp`, `contrib_total_pp`, `prem_to_av_pp` and `mindesteigenbeitrag_pp` do not read it, so it does not count toward the *Mindesteigenbeitrag*, and the *Ratenzuschlag* does not fall on it.
- **No Zulage.** `zulage_entitlement_pp`, `zulage_granted_pp` and `zulage_pp` do not read the amount: it creates no entitlement and no Zulage, and `pool_gefoerdert` does not include it.
- **Charges.** No acquisition charge falls on it. The administration charge is `charge_admin_prem_inst` of the amount, once, in the year of the event; the fixed administration charge `charge_admin_pp_ann` and the percentage charges on the contributions do not change.
- **Account.** `dk_pp(k)` carries the net amount, the payment less the administration charge, from the year after `topup_year()` on, and `av_total_pp` with it, and in its own year the net amount bears that year's interest. The *Überschussguthaben* is not touched.
- **Beitragsgarantie.** `guar_pp(k)` rises by the full amount, without the charge, from the year after `topup_year()` on, the guarantee being nominal.
- **Pool.** `pool_ungefoerdert_pp(k)` includes the amount from `topup_year()` on; `pool_gefoerdert_pp(k)` does not.
- **Benefit.** The account and the guarantee carry the amount into the conversion, so the annuity at *Rentenbeginn* rises with it. A *Zuzahlung* at or after *Rentenbeginn* has no effect: no account is open from `k_conv()` on, so `account_move_pp` is zero there.
- **Checks.** The roll-forward checks count the movements through `account_moved_pp` and `account_move_guar_pp`, and the cash flow check reads the `premiums` column of the frame; no check cell is changed.

### The agreed transfer out (*Anbieterwechsel* out)

An agreed transfer out is an event of the model point: `transfer_out_m`, the policy month in which the contract is transferred to another provider, counted from 1 (0 for never), read by the core as `transfer_out_m()`, and `transfer_allowed`, 1 where the transfer is allowed by the contract and 0 otherwise, read by the core as `transfer_allowed()`. The rule acts only where `transfer_allowed() == 1` and `event_acts(transfer_out_m())` hold: on `transfer_out_m` 0, on `transfer_allowed` 0, or where the event is past or lies behind the frame, no entry is added and no error is raised. It is a feature of the contract that is asked before the event, not an event of its own.

The transfer is a **further exit** of the core's list, the rule overriding `exit_other_columns()` with the single entry

    ("transfer_out", transfer_out_rate, transfer_out_pp, "transfer_out")

    transfer_out_rate(t) = 1.0   where transfer_allowed() == 1, event_falls(transfer_out_m(), t) and is_accum(t), else 0.0
    transfer_out_pp(t)   = transfer_value_pp(proj_year(t))   where transfer_out_rate(t) == 1.0, else 0.0

The rate is 1.0 in the one month of the event, so the whole in-force cohort of the model point leaves in that month, at its end, beside its deaths and lapses (the core's `pols_exit_other`). The payment per exit is the *Anbieterwechsel* transfer value of the year: the whole account of the year less the flat charge `charge_transfer_pp_once`, with no *Stornoabzug* and no Zulage reclaim, as the transfer of the product's own decrement `pols_transfer` pays it. The payment stands in the column `transfer_out`, outgo positive, through the core's `payment_cf` and `net_cf`; it is not booked in `claims_transfer`, which stays the product's own *Anbieterwechsel* on `pols_transfer`. The core's checks count the exit: `check_av_roll_fwd_resid` releases the year's account for each further exit, and `check_pols_roll_fwd_resid` counts it. No check cell is changed.

Consequences:

- **Count.** In the event month the survivors of its deaths and lapses leave in full, so the count is taken to 0 there, apart from the open point below.
- **Payments.** Afterwards no payment of any kind falls where the count is 0, since every decrement and claim is struck on the count.
- **Zulagen.** The Zulagen credited before the transfer are not reclaimed.
- **Neutral values.** On `transfer_out_m` 0, on `transfer_allowed` 0 and on points whose event lies before the valuation date, `exit_other_columns()` is the core's `()`, and no value changes.

Open point. The core's further exits are struck on the survivors of the month's deaths and lapses (`pols_exit_other`), beside the product's own transfer decrement `pols_transfer`, which takes its share of the same survivors in the same month (the three decrements compete, see `pols_transfer`). A further exit at the rate 1.0 therefore leaves the count after the event month below 0 by the month's `pols_transfer`, and not at 0 as the paragraph above states, and the later months then carry that negative count into their payments; the transfers of the event month are paid in `claims_transfer` on `pols_transfer` and in `transfer_out` on the whole survivors. This is the interaction `docs/core.md` records under "Riester's further exits" as open. Closing it needs the rate of the event month to be the survivors' share after `pols_transfer`, a change of the rate and not of the rule's form, and is not made here.

### The agreed reinstatement (*Wiederinkraftsetzung*)

An agreed reinstatement is an event of the model point: `reinstate_m`, the policy month, counted from 1, from which the premium is paid again after a *Beitragsfreistellung* (0 for never), read by the core as `reinstate_m()`. The rule acts only where `event_acts(reinstate_m())` holds: on `reinstate_m` 0, or where the event is past or lies behind the frame, the hook is -1 and no value changes, and no error is raised. On a point that is not premium-free before the month, the state is `paying` already and the hook changes nothing either.

The rule is the hook `reinstate_start_mth()` of the core, overridden in the product's `Projection` as `reinstate_m() - 1` where the event acts, else -1. The core's `prem_status_mth` reads the hook alone: a `paid_up` contract is `paying` again from `reinstate_start_mth()` on, where that lies after `prem_free_start_mth()` and not before the valuation month, so the state of every question of the month follows it. Nothing else of the product reads the state; the contribution cells read it through `prem_flow_share_y(k)`.

Consequences:

- **Contributions.** From the first projection year whose first month lies in or after the reinstatement month, the *Eigenbeitrag* `eigenbeitrag_pp(k)` and the unsubsidised contribution `contrib_extra_paid_pp(k)` flow again at their agreed amounts. A reinstatement that does not fall on a policy anniversary lets the share of the year's instalments due from its month on flow in its own year, through `prem_flow_share_y(k)`, which takes the instalments that fall due in the months of the year. The owner decided on 2026-12-02 that such a year is a proportional one. For an annual payer the single instalment falls in the first month of the year, so a reinstatement inside a year leaves that year without its contribution, and the first full contribution comes with the next year. This is the core's rule for the due month and is stated here as it stands.
- **Zulage.** `zulage_granted_pp(k)` sets the Zulage of the year against the *Mindesteigenbeitrag* through the paid *Eigenbeitrag*, so the Zulage of a reinstated year follows the contribution, and the cash follows it one projection year later through `zulage_pp`.
- **Guarantee.** `guar_pp` and `guar_carve_out_pp` count the paid contributions only. The *Beitragsgarantie* does not grow in the premium-free years and grows again with the contributions from the first reinstated year on.
- **Account.** The charges and the *Sparbeitrag* read the paid contributions. The *Deckungskapital* of the premium-free years is not made good: the account lacks the contributions of those years and the benefit follows it. No amount is paid back for the premium-free time.
- **Fixed charge.** The fixed administration charge `charge_admin_pp_ann` of the year stays a charge of every year up to `k_conv()`, as it is on a premium-free contract, and is not changed by the rule.
- **Neutral values.** On `reinstate_m` 0, on points that are not premium-free before the reinstatement month, and on points whose event lies before the valuation date, no cell changes and no error is raised. The rule adds no check cell and changes none.
- **Election and reinstatement.** The election `bfs_year()` and `pup_start_mth()` are unchanged. A reinstatement that lies at or before the election month has no effect: the contract is paid up from the election on, as the core's rule has it, because the reinstatement must lie after `prem_free_start_mth()`.

No amount is paid into or out of the contract by the rule, and the rule adds no entry to `exit_other_columns()`, `account_move_columns()` or `claims_*`.

### The *Beitragsgarantie* accumulator

Annual, like the contributions it counts, and never accruing: the guarantee is nominal.

    κ(k) = min( rider_prem_pp , 0.20 · ( E(k) + Z(k) + X(k) + rider_prem_pp ) )
    G(0) = guar_pp_init
    G(k + 1) = G(k) + E(k) + Z(k) + X(k) − κ(k)                                for k ≤ T
             = G(T + 1)                                                        for k > T

    garantieluecke_pp(k) = max( 0 , G(k) − A(k) )      diagnostic only

Three things this encodes and a test asserts. The accumulator counts **Zulagen credited**, in the
year they are credited, not entitlements in the year they are earned [R1]. It counts
**unsubsidised** contributions too, because the guarantee is on the *Altersvorsorgebeiträge* paid in
and does not distinguish the pools [R1] (pitfall 9). And the biometric carve-out is **capped at
20 % of total contributions** [REG-R43], so raising `rider_prem_pp` beyond the cap does **not**
shrink the guarantee further (pitfall 8). `garantieluecke_pp(k)` is published because it is
positive in the early durations of any charged contract and closes later — a fact about the product
that a reader should see — but it is a diagnostic: **the guarantee is tested once, at `T`**.

### Conversion at *Rentenbeginn*

    account_conv_pp() = D(T) + S(T) + U(T) + slueb_pp() + bewres_pp()
    slueb_pp()        = slueb_rate · G(T + 1)                                    where term_bonus_pp_init = 0
                      = term_bonus_pp_init + slueb_rate · ( G(T + 1) − G(0) )    where term_bonus_pp_init > 0, T ≥ 0

**The stated terminal bonus (`term_bonus_pp_init`).** The entitlement to the *Schlussüberschuss* that a
contract before *Rentenbeginn* has reached at the valuation date is a stock of the contract. Where
`term_bonus_pp_init` is above 0 and `T = k_conv() ≥ 0`, `slueb_pp()` takes it as stated and adds the rate
only on the contributions credited after the valuation date, `G(T + 1) − G(0)`, the sum of the contributions
and Zulagen credited in projection years `0` to `T`. The rate on the opening guarantee, `slueb_rate · G(0)`,
which covers the contributions before the valuation date, is replaced by the stated amount. On the
neutral value `0.0`, on a contract in payment at the valuation date and where `T < 0`, the line above applies
unchanged, so the rule raises no error on the other values of the column. The rule changes no other cell:
`account_conv_pp()` reads `slueb_pp()` as before, the entitlement counts toward the guarantee as before, and
no check cell changes. `term_bonus_pp_init` is a number ≥ 0 on the model point and is the only input of the rule.

**The base amount of the participation in the reserves (`sockel_pp_init`).** The *Bewertungsreserven* share
is the rate of the account at *Rentenbeginn*, but a contract before *Rentenbeginn* may carry an agreed minimum
share that is owed whatever the level of the reserves. Where `sockel_pp_init` is above 0 and `T = k_conv() ≥ 0`,
`bewres_pp()` takes the larger of the rate share and the base amount:
`max( bwr_rate · ( D(T) + S(T) + U(T) ) , sockel_pp_init )`. The base amount is credited against the
participation, so the contract receives the larger of the two amounts and no separate item is booked. On the
neutral value `0.0`, on a contract in payment at the valuation date and where `T < 0`, the rate share applies
unchanged, so the rule raises no error on the other values of the column. The rule changes no other cell:
`account_conv_pp()` reads `bewres_pp()` as before, the amount counts toward the guarantee as before, and no check
cell changes. `sockel_pp_init` is a number ≥ 0 on the model point and is the only input of the rule.

    bewres_pp()       = max( bwr_rate · ( D(T) + S(T) + U(T) ) , sockel_pp_init )   where sockel_pp_init > 0, T ≥ 0
                      = bwr_rate · ( D(T) + S(T) + U(T) )                          otherwise

    V                 = max( account_conv_pp() , G(T + 1) )
    Λ                 = max( 0 , G(T + 1) − account_conv_pp() )

    ä    = Σ_{k ≥ 0} v^k · k p( x(T) )  −  11/24,     v = 1 / (1 + annuity_rechnungszins)
    R_c  = ( 1 − rentenfaktor_margin ) · 10 000 / ( 12 · ä )
    R    = max( R_g , R_c )

    monthly test annuity  = ( 1 − teilkapital_share ) · V / 10 000 · R
    is_kleinbetrag()      = monthly test annuity ≤ kleinbetrag_threshold_mth

    if is_kleinbetrag():  teilkapital_pp() = 0 ; annuity_capital_pp() = 0 ; commutation_pp() = V
    else:                 teilkapital_pp() = teilkapital_share · V ;
                          annuity_capital_pp() = V − teilkapital_pp() ; commutation_pp() = 0

    annuity_month_pp() = annuity_capital_pp() / rf_unit · R      the instalment, paid monthly; rf_unit = 10 000, a row of param_tariff_type.csv
    a(k)               = 12 · annuity_month_pp()   for is_payout_y(k) and not commuted

`k p(x)` is survivorship on the **first-order** annuity basis — the same basis the market's
*Rentenfaktor* is struck on: the unisex blend `0.45 · q_M + 0.55 · q_F` of `dav2004r_proxy` at the
point's birth year, at factor 1, to the table's closing age 120 (for the generations 2002, 2004 and 2005 the
rate of the insured's own sex, `mort_tariff_unisex` 0, read through the generation's access of the annuitant
table), while the projection's own
survivorship uses the **second-order** basis of the own sex,
`annuity_mort_rate(sex, x) · annuity_mort_be_factor`. The wedge between them is the
*Risikoüberschuss* in payment [REG-R47], which this model does not distribute (assumption class (b),
footnote 5). The commutation test is applied to the annuity **actually payable after the elected
lump sum**. The statute does not settle the point, but **the GDV model wording does, and against this
reading**: "Eine Abfindung erfolgt nicht, wenn die Leistung nur aufgrund einer Teilkapitalauszahlung
gemäß Absatz 4 auf eine Kleinbetragsrente sinkt" [S2] § 1 Abs. 3. The alternative — testing the
annuity the whole capital would buy — is therefore the drafted rule rather than merely a variant, and
it remains sensitivity 6 because changing it is a model change (gap 7). If the contract commutes there is **no** *Teilkapitalauszahlung*: the whole capital is one
payment. `a(k)` is a reporting figure and nobody's payment: the *Rentenfaktor* is quoted in euro a
**month**, and what the contract pays — and the model books — is `annuity_month_pp()`, one
instalment at a time.

**Agreed extension of the deferment (`extend_m`, `extend_term_m`).** From the policy month
`extend_m` the *Rentenbeginn* is moved `extend_term_m` months later, provided the extension acts
(set, and not past) and its month lies before the agreed start. The hook reads
`payout_start_mth() = 12 · (ret_age − issue_age) + deferment_extension_m(months)`, and
`ret_start_mth()`, `k_conv()` and `t_conv()` follow it. The contract therefore accumulates
`extend_term_m` months longer: the contributions and the Zulagen run to the new start, the account is
credited longer, the guarantee `G` is tested once at the new `T`, and the *Teilkapital*, the
*Kleinbetrag* test and the annuity fall at the new start. A start that lies on no policy anniversary
makes `k_conv()` raise a `ValueError` with its month. A start beyond the agreed `ret_age_latest`
makes `ret_start_mth()` raise the core's `ValueError`, naming the column. The schedules
`zulage_schedule.csv` and `income_schedule.csv` run to projection year 59, which covers the
extended start of model point 20 (year 48, a 60-month extension of the start at age 67). Where
`extend_term_m` or `extend_m` is 0, or the extension is past or not before the agreed start,
`deferment_extension_m` is 0 and nothing changes, with no error.

**The guaranteed factor at a shifted *Rentenbeginn* (`ret_shift_m`, the *Abruf*).** The core moves the
start of the annuity by `ret_shift_m` months, and a call in the *Abrufphase* can take its place, so
`ret_start_mth()` may differ from the agreed `payout_start_mth()`. The guaranteed factor `R_g` is
promised for the agreed start, and where the start is moved it is converted to the actual one on the
contract's own annuity bases, the present values of a life annuity of 1 euro a year at the
*Verrentungszins* `annuity_rechnungszins` on the annuitant table of the tariff, with the rhythm,
the *Rentengarantiezeit* and the escalation of the contract:

    R_g(actual) = rf_guar_pp · ä(agreed) / ä(actual)      ä(s) = annuity_pv(s, "annuity")

An earlier start lowers the guaranteed factor and a later one raises it, and `R_c` is not touched: the
current factor already reads the *Rentenbarwert* at the actual start (`ann_factor()`). The conversion is
applied on the contract before its *Rentenbeginn* only. The rule does not apply where the column
`rf_guar_pp` is 0 or less (the factor is then the core's, struck on the bases of the contract), where
the contract is in payment at the valuation date (a *Rentner* keeps the stated annuity and reads no
factor), where the point has no *Rentenbeginn* on the grid, or where the actual start equals the agreed
one or lies before the frame. On the neutral values `ret_shift_m` 0 and no call, the actual start is
the agreed one and the cell returns the column's value unchanged, with no error. The cell is
`rf_guar_pp()`, which the core's `rf_guar()` reads; `rentenfaktor_applied()`, the annuity
`payout_guar_pp()`, `is_kleinbetrag()` and the reserve in payment `res_guar_pp_mth(t)` follow from it.

### Decrements

The ledger is **monthly** and the rates it applies are the geometric twelfths of the year's annual
ones, `q_mth = 1 − (1 − q)^(1/12)` and likewise for `w` and `θ`:

    Accumulation (t < 12T):
      pols_death(t)    = l(t) · q_mth(t)
      pols_lapse(t)    = l(t) · ( 1 − q_mth(t) ) · w_mth(t)
      pols_transfer(t) = l(t) · ( 1 − q_mth(t) ) · ( 1 − w_mth(t) ) · θ_mth(t)
      l(t + 1)         = l(t) − pols_death(t) − pols_lapse(t) − pols_transfer(t)

    Payout (t ≥ 12T):
      pols_death(t)    = l(t) · q_mth(t) ;  pols_lapse(t) = pols_transfer(t) = 0
      l(t + 1)         = l(t) − pols_death(t)          and 0 at t = 12T if commuted, where pols_death(12T) = 0: the Abfindung takes the whole cohort

    pols_conv()          = l(12T)
    pols_annuity_pay(t)  = pols_payout(t) + pols_guar_runoff(t) ≈ pols_conv()   if 0 ≤ t − 12T < guarantee_period_m
                         = l(t)          otherwise   (the core's count in payment and run-off)

with `q(t) = mort_rate_at_age(x(t)) · mort_be_factor` in accumulation, the own sex's rate of
`dav2008t_proxy` (for the generations 2002, 2004, 2005, 2006 and 2007 of `dav1994t_proxy`, see
"The accumulation table of the generations 2002 to 2007"), and `annuity_mort_rate(sex, x(t)) · annuity_mort_be_factor` in payout, the own
sex's rate of `dav2004r_proxy` at the birth year, each capped at 1; the table's rate is 1 at
`x = omega_age() − 1 = 120` and passes through the factor as 1, so the closure identity closes
exactly — the certainty falling in the terminal year's **last month**.
Twelve geometric twelfths compound back to each annual rate exactly, so `l(12k)` is the annual-step
model's `l(k)` to the last bit; `q(t)/12` would close nothing.

The lapse and transfer decrements are applied **in that
order to the survivors of mortality**, a stated **[std]** ordering — now within each **month**
rather than once at a year end. That is the one thing the finer grid changes about the exits: in the
annual model mortality took the whole cohort as its base and the transfer took what two decrements
had already thinned, while month by month the three **compete**. The survivorship at every
anniversary is unchanged and only the split moves — 5,62 € off the anchor's death outgo and 2,64 €
off its surrender outgo onto 8,30 € of transfers (at the former `mort_be_factor` 0.80, on the
mortality files read before the switch to the table factory).

`pols_annuity_pay` is the whole
of the *Rentengarantiezeit*, now measured in ``12m`` **instalments**: the guarantee period changes
**who is paid**, never **how much** (pitfall 17).

### Benefits, expenses and the cash flow statement

The per-policy benefit amounts are **annual**, struck at the end of the contract year where the
account is struck; the cash flows that pay them are **monthly**, with `k = proj_year(t)`.

    db_pp(k)            = A(k + 1)                                    death, gross
    cv_pp(k)            = A(k + 1) · ( 1 − stornoabzug_rate )         surrender, gross
    transfer_value_pp(k)= max( 0 , A(k + 1) − charge_transfer_pp_once )       Anbieterwechsel
    exit_charge_pp(t)   = stornoabzug_rate · A(k + 1) · pols_lapse(t)
                          + min( charge_transfer_pp_once, A(k + 1) ) · pols_transfer(t)

    claims(t, "DEATH")       = db_pp(k) · pols_death(t)
    claims(t, "LAPSE")       = cv_pp(k) · pols_lapse(t)
    claims(t, "TRANSFER")    = transfer_value_pp(k) · pols_transfer(t)
    claims(t, "LUMPSUM")     = teilkapital_pp() · pols_conv()        at t = 12T only
    claims(t, "COMMUTATION") = commutation_pp() · pols_conv()        at t = 12T only
    claims(t, "ANNUITY")     = annuity_month_pp() · pols_annuity_pay(t)

    premiums(t)   = ( E(k)·φ + X(k) ) · l(t)                                if prem_due(t), else 0
    zulagen(t)    = Z(k) · l(t)                                             if t mod 12 = 0, else 0
    stamm(t)      = 1 on the Stammscheibe of the contract (is_stamm_slice()), 0 on every other slice
    expenses(t)   = stamm(t) · expense_acq_pp_once · 1{t = 0 and duration_init = 0}
                    + stamm(t) · expense_admin_pp_ann / 12 · (1 + expense_infl)^d(t) · l(t) · 1{is_accum(t)}
                    + stamm(t) · expense_annuity_pp_ann / 12 · pols_annuity_pay(t)
                    + expense_claim_pp_once · ( pols_death(t) + pols_lapse(t) + pols_transfer(t) )
    commissions(t)= comm_acq_bsum_once · beitragssumme · l(0) · 1{t = 0 and duration_init = 0}
                    + comm_renew_prem_inst · ( E(k) + Z(k) ) · l(t)   in the month the contribution falls
                    with comm_acq_bsum_once = comm_acq_bsum_makler (40 ‰), comm_renew_prem_inst = comm_renew_makler
                    (1,0 %) on a makler point that is not a Nettotarif; the generation's rates otherwise;
                    both 0 on a direkt point that is not a Nettotarif; both 0 on every Nettotarif

    net_cf(t)     = premiums(t) + zulagen(t)
                    − claims_death(t) − claims_lapse(t) − claims_transfer(t)
                    − claims_lumpsum(t) − claims_commutation(t) − claims_annuity(t)
                    − expenses(t) − commissions(t)
    liability_cf(t) = − net_cf(t)

**The pro-rata terminal bonus on an exit (`term_bonus_pp_init`).** A death or a surrender before
*Rentenbeginn* also releases the share of the *Schlussüberschuss* the contract has reached by the end of
the year of the exit. With `s = term_bonus_pp_init`, `total = ret_start_mth()` the contract months from
issue to *Rentenbeginn* and `elapsed(k) = 12 · (duration_init + k + 1)` the contract months completed at
the end of projection year `k`:

    term_bonus_exit_pp(k) = s · min( 1 , elapsed(k) / total )     where s > 0, is_accum_y(k), total > 0
                          = 0                                      otherwise

    benefit_death_pp(t)   = db_pp(k) + term_bonus_exit_pp(k) + bonus_capital_exit_pp(k)    in accumulation, k = proj_year(t)
    benefit_lapse_pp(t)   = cv_pp(k) + term_bonus_exit_pp(k) + bonus_capital_exit_pp(k)    k = proj_year(t)

The share is not subject to the *Stornoabzug*. `db_pp`, `cv_pp`, `transfer_value_pp` and the account carry
no part of it, and an *Anbieterwechsel* does not pay it. Only the stated stock `term_bonus_pp_init` is
paid on an exit: the part of the entitlement that `slueb_rate` earns on the contributions credited after
the valuation date is not, because the rule of this section does not reach it. The rule is zero on the
neutral value `0.0`, on a contract in payment and where the start lies before the valuation date, so it
raises no error on the neutral values.
`check_av_roll_fwd_resid(k)` deducts the bonus paid on the year's deaths and surrenders from the releases,
because it is not released from the account. No other check cell changes.

**The bonus reserve on an exit (`bonus_annuity_pp_init`, `bonus_res_pp_init`).** The bonus reserve of an
allotted bonus annuity is the client's own cover, so a death or a surrender before *Rentenbeginn* also
pays it in full, not only the pro-rata terminal bonus. With `b = bonus_annuity_pp_init`, `k` the projection
year of the exit and `R = rentenfaktor_applied()`:

    bonus_capital_exit_pp(k) = bonus_res_pp_init · Π_{j=0}^{k} (1 + decl_rate(j))     where b > 0, bonus_res_pp_init > 0, is_accum_y(k)
                             = bonus_capital_ret_pp()                           where b > 0, bonus_res_pp_init = 0, is_accum_y(k)
                             = 0                                                otherwise

    benefit_death_pp(t)   = db_pp(k) + term_bonus_exit_pp(k) + bonus_capital_exit_pp(k)
    benefit_lapse_pp(t)   = cv_pp(k) + term_bonus_exit_pp(k) + bonus_capital_exit_pp(k)

The reserve is carried at the declared rate `decl_rate(j)` up to the end of the exit year, as the
stated reserve is carried to *Rentenbeginn*. Where the column is 0 the exit pays the value of the bonus
annuity at the applied factor, `bonus_capital_ret_pp()`, without any accrual to the exit year. As for the
terminal bonus, no *Stornoabzug* is taken on it, and `db_pp`, `cv_pp`, `transfer_value_pp` and the account
carry no part of it. An *Anbieterwechsel* does not pay it. The rule is zero where `b = 0`, on a contract in
payment and where the start lies before the valuation date, so it raises no error on the neutral values.
`check_av_roll_fwd_resid(k)` deducts it, together with the terminal bonus, from the year's releases,
because it too is paid from outside the account. No other check cell changes.

**Death and surrender benefits are published gross of the *Rückzahlungsbetrag***: the provider
withholds all Zulagen and all § 10a relief and remits them to the ZfA [R14], but that is a **tax
collection, not a reduction in the insurer's obligation**, and netting it would understate the outgo
(pitfall 18). `zulage_cum_pp(k)` publishes the reclaimable Zulage limb as a diagnostic; the § 10a
limb depends on the saver's marginal rate and cannot be computed from contract data at all.

A per-**event** cost such as `expense_claim_pp_once` falls whole in the month of the event; a per-**year**
cost is a twelfth in each month, so a policy exiting in the fourth month of a contract year bears
four twelfths of that year's maintenance rather than all of it.

**The per-contract expenses fall once per contract, on the *Stammscheibe*.** The fixed per-policy
acquisition expense `expense_acq_pp_once` and the two per-policy maintenance expenses
`expense_admin_pp_ann` and `expense_annuity_pp_ann` are costs the insurer incurs per contract and not per
euro of premium or benefit, so a slice that is not the *Stammscheibe* of its contract (a *Dynamik*, a
*Zuzahlung*, a *Nachversicherung* or any other slice, `slice_kind` other than `stamm`) bears none of them:
the `stamm_factor()` of that slice is 0, and the cell multiplies each of the three by it. The part of the
acquisition expense on the *Beitragssumme*, `expense_acq_bsum_once` · `beitragssumme()`, is not per policy
and stays on every slice, as does the settlement expense `expense_claim_pp_once`, which is per death,
surrender or transfer. The administration charge `charge_admin_pp_ann` deducted from the account is a
charge of the account and stays on every slice too. On a point with `slice_kind` = `stamm`, which is every
contract of one slice, the factor is 1 and nothing changes. The shipped schema point of the second slice
(`dynamik`) therefore carries no per-policy acquisition expense and no per-policy maintenance expense, and
its `expenses` fall accordingly.

**`result_cf()` returns a `DataFrame` indexed by the projection month `t`
(`df.index.name == "t"`), contiguous, `0 … proj_len() − 1`, so it carries `proj_len()` rows, with
these columns in this order:**

    pols_if, pols_annuity_pay, premiums, zulagen,
    claims_death, claims_lapse, claims_transfer, claims_lumpsum, claims_commutation,
    claims_annuity, expenses, commissions, net_cf, liability_cf

`int_credited` is a **state movement, reported and not summed into `net_cf`** — money moving inside
the account, not across the insurer's boundary — and on the monthly grid it is not a column of this
frame at all: it moves once a *Versicherungsjahr*, like the two balances it moves between, so it
lives in `result_acct()` with them. `result_cf_annual()` sums the frame into projection years and is
the view this worked example prints. The separation of `zulagen` from `premiums` is the
single most important reporting decision in this model: **the Zulage is a contribution with a
different payer** [R8], and a statement that folds it into `premiums` cannot answer the one question
the product is about.

**The result columns of the schema build.** Behind the columns above, `result_cf()` carries eleven further columns, in this order: `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `claims_annuity_bonus`, `claims_survivor`, `transfer_in`, `claims_va`, `zulagen_reclaimed`, `subsidy_withheld` and `garantieluecke_cf`. They are the result columns the schema of the result tables gives this product class (`docs/vorbau.md`), and **every one is zero in every month unless an entry pays into it**: `claims_partial` and `claims_va` take the agreed withdrawal of capital (section "The agreed withdrawal of capital"), and the rest are not computed yet. None of them enters `claims`, `net_cf`, `liability_cf` or a `check_*` identity, and a sum over the frame's months adds zero for each. `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `claims_annuity_bonus`, `claims_survivor` and `transfer_in` are cells of the core, which holds the result quantities several product classes carry (`docs/core.md`, "The outputs and checks"); `claims_va`, `zulagen_reclaimed`, `subsidy_withheld` and `garantieluecke_cf` are cells of this tariff alone, and the schema gives their names only; the description below is set right against the catalogue of the class the schema cites (`docs/vorbau.md`, "What stays open"). `res_tariff` and `zzr` are balances or counts and not flows; how an annual view takes them is settled by the commit that first computes one. The columns the frame had before keep their names and their order.

| Column | The quantity it is to hold; zero until a formula computes it |
|---|---|
| `res_tariff` | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | The *Zinszusatzreserve* at month t |
| `claims_partial` | The partial payouts of month t (*Teilauszahlung*, withdrawal, call of capital) |
| `claims_rider` | The benefits of the riders (*Zusatzbausteine*) in month t |
| `claims_annuity_bonus` | The annuity or benefit paid from surplus in month t |
| `claims_survivor` | The survivors' benefits of month t |
| `transfer_in` | The capital received from another provider (*Anbieterwechsel*) in month t |
| `claims_va` | The capital that leaves the contract in month t by a *Versorgungsausgleich*, a part exit by internal or external division |
| `zulagen_reclaimed` | The *Zulagen* the allowance office reclaims in month t, charged to the contract |
| `subsidy_withheld` | The *Zulagen* withheld from a payout of month t on a *schädliche Verwendung* and passed on to the allowance office, an item in transit |
| `garantieluecke_cf` | The filling-up the provider pays in month t, at the start of the annuity, where the capital lies below the *Beitragsgarantie* |

**The column of a transfer out (phase B).** Behind these, `result_cf()` carries `transfer_out`, the core's cell of the capital paid out to another provider (`docs/core.md`, "The account movements and the further exits"). Like `transfer_in`, also the core's cell, it is 0.0 in every month but where an entry pays into it, a movement of `account_move_columns()` into `transfer_in` or a further exit of `exit_other_columns()` into `transfer_out`, and there it is `column_payment(t, column)`, the payment of the entries times their count; `net_cf` takes the payment through `payment_cf` and the core's `check_net_cf_resid` rebuilds it from these columns. `claims_transfer` stays the product's own *Anbieterwechsel*, the decrement `pols_transfer` at `transfer_value_pp`; `transfer_out` is the column of the core's lists beside it. No shipped point names such an entry.

| Column | The quantity |
|---|---|
| `transfer_out` | The capital paid out in month t on an agreed transfer to another provider (section "The agreed transfer out", the further exit of the whole cohort at `transfer_out_m`) or by a *Versorgungsausgleich*, booked as a further exit of the core's list, outgo positive |

**The annual rise of the annuity from surplus (*Rentenzuwachs*).** On a contract before *Rentenbeginn* with `surplus_use_payout` `rentenzuwachs`, the cell `payout_sur_pp_mth(t)` (an override of the core's cell) adds to the core's amount the guaranteed annuity times `(1 + sur_ann_growth) ** j - 1`, where `j = annuity_months(t) // 12` is the number of completed years of payment and `sur_ann_growth` is 0.015, a row of `param_tariff_type.csv` (basis `Setzung`, decision of the owner, 2026-12-08). The surplus of the payout phase thus raises the annuity at each anniversary of *Rentenbeginn*: nothing in the first year, a level or rising benefit after it. The core pays the amount through `payout_sur_inst_pp(t)` times the annuitised share; it stands in `claims_annuity_bonus` and, via `annuity_outgo(t)`, in `net_cf`. The reserve still rates the guaranteed annuity alone, and no check cell changes. The rule acts only on `rentenzuwachs` before *Rentenbeginn*: on `none`, on a Rentner at the valuation date, on a contract without an annuity (`payout_guar_pp()` 0.0, a small amount commuted or a start before the valuation date) and on the value `bar` the cell returns the core's amount. Simplest solution chosen: the rate is one level for all contracts and years, not a declared rate.

**The constant annuity from surplus (*konstant*).** On a contract before *Rentenbeginn* with `surplus_use_payout` `konstant`, the cell `payout_sur_pp_mth(t)` adds to the core's amount, in every month from *Rentenbeginn* on, the guaranteed annuity times `sur_ann_rate`, a row of `param_tariff_type.csv` at 0.12 (basis `Setzung`, decision of the owner, 2026-12-08). The expected future surplus is thus converted in advance into a raised annuity that is not guaranteed and is paid in the same amount beside the guaranteed annuity, with no escalation. The core pays it through `payout_sur_inst_pp(t)` times the annuitised share, in `claims_annuity_bonus` and, via `annuity_outgo(t)`, in `net_cf`, as for the *Rentenzuwachs*. Before *Rentenbeginn* and on a contract without an annuity the cell returns the core's amount. The reserve still rates the guaranteed annuity alone, and no check cell changes.

**The mixed form (*bonusrente*).** On a contract before *Rentenbeginn* with `surplus_use_payout` `bonusrente`, the cell `payout_sur_pp_mth(t)` adds to the core's amount the guaranteed annuity times `theta * sur_ann_rate`, paid in every month from *Rentenbeginn* on, plus the guaranteed annuity times `((1 + theta * sur_ann_growth) ** j - 1)`, where `j = annuity_months(t) // 12` is the number of completed years of payment. `theta` is `sur_ann_theta`, 0.5, a row of `param_tariff_type.csv` (basis `Setzung`, decision of the owner, 2026-12-08). Half of the expected future surplus raises the annuity at once, at half the *konstant* rate; the other half finances the annual rise, at half the *Rentenzuwachs* rate. The benefit thus starts below the constant annuity and rises more slowly than the pure *Rentenzuwachs*. The core pays the amount through `payout_sur_inst_pp(t)` times the annuitised share, in `claims_annuity_bonus` and, via `annuity_outgo(t)`, in `net_cf`. Before *Rentenbeginn*, on a Rentner at the valuation date and on a contract without an annuity the cell returns the core's amount, so the rule raises no error on the other values of the column. The reserve still rates the guaranteed annuity alone, and no check cell changes.

**The allotted bonus annuity (`bonus_annuity_pp_init`, `bonus_res_pp_init`).** A bonus annuity allotted
from surplus is promised from the allotment on and stands on its own bonus reserve. Let
`b = bonus_annuity_pp_init / 12` be the monthly amount, per policy. On a contract before *Rentenbeginn*
the cell `payout_sur_pp()` is `b`, and the core pays it from `t_conv()` on, in every pay month of the
annuity, through `payout_sur_inst_pp(t)` times the annuitised share. It stands in `claims_annuity_bonus`
and, via `annuity_outgo(t)`, in `net_cf`; it is not part of the account, the reserve or the guarantee.
`payout_sur_pp()` is 0 where `k_conv() < 0` (a start before the valuation date) and where the contract is
commuted as a *Kleinbetragsrente*, `is_kleinbetrag()`, whose bonus is paid as reserve instead. A *Rentner*
at the valuation date keeps the stated `annuity_sur_pp_init`, and `b = 0` on the neutral value.

The bonus reserve at *Rentenbeginn*, `bonus_capital_ret_pp()`, is struck as follows, with `T = k_conv()`
and `R = rentenfaktor_applied()`:

    bonus_capital_ret_pp() = bonus_res_pp_init · Π_{k=0}^{T−1} (1 + j(k))     where bonus_res_pp_init > 0
                           = b · rf_unit / R                                  otherwise, 0 where R ≤ 0
                           = 0                                                where b = 0, on a Rentner, or where T < 0

`j(k) = decl_rate(k)` is the declared rate of the year, so the stated reserve is carried to *Rentenbeginn*
at the running interest; the second line values the annuity at the applied factor, as the factor quotes
euro a month per `rf_unit` of capital. The reserve is paid at the conversion month `t = t_conv()` on
`pols_conv()`, through `claims_other`:

    claims(t, "LUMPSUM")     = teilkapital_pp() · pols_conv()
                             + bonus_capital_ret_pp() · (1 − annuitised_share()) · pols_conv()
    claims(t, "COMMUTATION") = commutation_pp() · pols_conv()
                             + bonus_capital_ret_pp() · pols_conv()       where is_kleinbetrag()

The share `1 − annuitised_share()` of the reserve is the *Teilkapital* share of the bonus, so the lump sum
pays the capital that the annuity does not buy, and the annuity pays the rest; a commuted contract pays the
whole reserve beside its *Abfindung*. On the neutral value 0.0 of `bonus_annuity_pp_init` every cell returns
its earlier value and no error is raised. `capital_conv_pp()`, `teilkapital_pp()`, `commutation_pp()` and
`check_conversion_resid(k)` are unchanged, so the reserve stays outside the guarantee and the conversion
identities; no check cell changes.

### The check identities the model publishes

**The residual's argument follows its cells' clock.** Two take a **month** and four a projection
**year**, because the account, the guarantee accumulator, the conversion and the ZfA lag move once a
*Versicherungsjahr* and have nothing to say about a month.

| Check | Clock | Identity |
|---|---|---|
| **`check_net_cf()`** (delib ruling 1) | month | On `result_cf()` row `t`: `net_cf` equals `premiums + zulagen` less the six `claims_*` less `expenses` less `commissions`, every term read from the **published frame** rather than from the cells behind it, for every `t`; residual at `check_net_cf_resid(t)`. `int_credited` is outside the identity and is not even a column of the frame; to `roll_fwd_tol()` times the larger of 1 and the guaranteed annuity `guar_pp(k_conv() + 1)` |
| `check_pols_roll_fwd()` | month | The decrement recursion closes each **month**, at the monthly rates, and `Σ(pols_death + pols_lapse + pols_transfer) + pols_conv()·1{is_kleinbetrag()} + pols_if(proj_len()) = pols_if_init()`, the last term being the one index beyond the frame. The commuted cohort is a fourth exit: a *Kleinbetragsrenten-Abfindung* discharges the contract, so `pols_if(t_conv()+1) = 0` without any decrement having removed the population |
| `check_av_roll_fwd()` | year | `av_total_at(k+1, "BEF_PREM") = av_total_at(k, "BEF_PREM") + prem_to_av_pp(k)·l(12k) + int_credited(k) − Σ_months (claims_death + claims_lapse + claims_transfer + exit_charge)` for `k < k_conv()`, and `av_total_pp(k) = 0` for `k > k_conv()`. It closes **whatever the split** of the year's exits between the three decrements, all three releasing the same annual end-of-year account value |
| `check_guar_roll_fwd()` | year | `guar_pp(k+1) = guar_pp(k) + eigenbeitrag_pp(k) + zulage_pp(k) + contrib_extra_paid_pp(k) − guar_carve_out_pp(k)` while `k ≤ k_conv()`, frozen thereafter, and `guar_carve_out_pp(k) ≤ 0.20 ×` total contributions |
| `check_conversion()` | year | `capital_conv_pp() = max(account_conv_pp(), guar_pp(k_conv()+1))`; `capital_conv_pp() = teilkapital_pp() + annuity_capital_pp() + commutation_pp()`; `rentenfaktor_curr() · 12 · ann_factor() = (1 − rentenfaktor_margin) · 10 000`, the identity that ties the current factor to the annuity basis whether or not it is the factor applied; and `12 · annuity_month_pp() = annuity_pp(k)`, so an annual amount cannot reach a monthly frame by accident |
| `check_zulage_lag()` | year | `zulage_pp(k)` the Zulage earned in the contribution year whose month `12 j + zulage_lag_mth()` lies in year `k` (on the item `zulage_pp(0) = zulage_init_pp`, `zulage_pp(k) = zulage_granted_pp(k−1)` for `1 ≤ k ≤ k_conv()`), `zulagen` in that month that Zulage times the count, and `zulage_pp(k) = 0` after `k_conv()` |

Each returns a **`bool`** over the whole projection and has a `check_*_resid` companion, and the
conventions suite calls all six on **every** model point.

---

## Processing order

The order is stated per *Versicherungsjahr*, because that is the order the **contract** happens in;
the months sit inside it. For `k = 0 … proj_len_y() − 1`, and within each year for
`t = 12k … 12k + 11`, in this order. The order is a **[std]** decision — no source in this
corpus fixes the ordering of premium credit, charge deduction and interest accrual inside a period —
and it is stated here so that an implementation can be compared against it line by line.

1. Set `x(k)`, `d(k)`, `τ(k)`. Decide `is_accum_y(k)` / `is_payout_y(k)` from `k_conv()`, take the
   year's annual rates `q(12k)`, `w(12k)` and `θ(12k)`, and form their geometric twelfths.
2. **Accumulation only.** Read `Y(k)` — `income_init` at `k = 0`, otherwise the schedule's
   `income(k − 1)`. Compute the entitlement `Z*(k)` from the Zulage schedule and the statutory
   rates, then `M(k)`, then `E(k)` from the contribution form, `bfs_year` and `contrib_ratio`, then
   the granted entitlement `Ẑ(k)`.
3. **Credit the Zulage earned last year**: `Z(k) = zulage_init_pp` at `k = 0`, else `Ẑ(k − 1)`. This
   happens **before** anything else touches the account, and it happens in the conversion year too.
4. Form `C(k)`, deduct `K_a(k)` and `K_v(k)`, and credit the *Sparbeitrag* `S(k)` to the account:
   `av_total_pp_at(k, "AFT_PREM") = A(k) + S(k)`. Collect `premiums(t)` and `zulagen(t)` on `l(t)`
   in the year's **first month**, `t = 12k`, and in no other: a fractionated payment mode is priced
   by loading the amount, and the ZfA pays once a year.
5. Roll the guarantee accumulator: `G(k + 1) = G(k) + E(k) + Z(k) + contrib_extra_pp − κ(k)`, and
   the two contribution pools alongside it.
6. Charge the insurer's own expenses and commission: the acquisition expense and initial commission
   at `t = 0` on a point issued at the valuation date, the renewal commission in the month the
   contribution falls, and a **twelfth** of the annual per-policy maintenance in each month.
7. **If `k = k_conv()`**: strike `account_conv_pp()`, `V`, `Λ`; compute `ä`, `R_c`, `R`; apply the
   *Kleinbetragsrente* test; pay `claims_lumpsum` or `claims_commutation` on `pols_conv()` at
   `t = t_conv()`; and fix the instalment `annuity_month_pp()`. The account is extinguished —
   `av_total_pp(k) = 0` for `k > k_conv()`. **Nothing in steps 8 and 9 applies to the account after
   this point.**
8. **Accumulation only, end of year.** Credit interest: `int_guar_pp(k)` at `i` and
   `int_surplus_pp(k)` at `j(k) − i` on `D(k) + S(k)`, plus `j(k)` on `U(k)`;
   `av_total_pp_at(k, "AFT_INT") = A(k + 1)`. A policy that exited during the year has been credited
   the whole of it, which is the annual-step convention preserved.
9. **Accumulation, end of each month.** Apply the decrements to `l(t)`: mortality first, then
   surrender on the survivors, then transfer on the survivors of both, all three at the monthly
   rates. Strike `claims_death`, `claims_lapse` and `claims_transfer` on the **annual** `A(k + 1)`,
   and retain `exit_charge_pp(t)`.
10. **Payout, each month.** Pay `claims_annuity(t) = annuity_month_pp() · pols_annuity_pay(t)` in
    advance, charge a twelfth of `expense_annuity_pp_ann` on the same count, then apply annuitant mortality
    at the end of the month: `l(t + 1) = l(t) · (1 − q_mth(t))`; no surrender, a contract in payment cannot be surrendered.
11. Assemble `expenses(t)`, `commissions(t)`, `net_cf(t)` and `liability_cf(t)`, in every month.

At `t = proj_len() − 1` the projection ends: `q` is 1 in the terminal year and `q_mth` places that
certainty in its last month, so `l(proj_len()) = 0` — the one index beyond the frame — and the
closure identity is exact.

---

## Known modeling pitfalls

These are the specific ways an implementation of **this** product looks right and is wrong. Each one
becomes a test in `tests/test_riester_rente_de.py`.

1. **Collapsing the two subsidy lags into one.** The entitlement looks back one **calendar** year
   for income [R10]; the cash arrives one **projection** year late [R11]. Assert
   `income_ref(0) = income_init`, `income_ref(k) = income_schedule[k − 1]`, and
   `zulage_pp(k) = zulage_granted_pp(k − 1)` — two distinct offsets, not one applied twice. Both are
   **annual** and the monthly grid gives the payment a month, not a different lag.
2. **Dropping the final contribution year's Zulage.** Contributions stop at `k_conv() − 1`; the
   Zulage they earned is credited at `k_conv()`. Assert `zulage_pp(k_conv()) > 0` on the anchor,
   that it enters `guar_pp(k_conv() + 1)`, and that it is inside `account_conv_pp()`. Stopping the
   Zulage with the contribution silently removes a full year's subsidy from both.
3. **Treating the *Mindesteigenbeitrag* as a cliff.** § 86 reduces the Zulage **in proportion** to
   the shortfall [R10] [REG-R42]. Assert on model point 7 that `contrib_ratio = 0.50` gives exactly
   `0.50 × zulage_entitlement_pp(k)` — not zero, and not the full amount.
4. **Treating the Zulage as a benefit, or netting it against the contribution.** It is a
   **contribution paid by the ZfA to the provider** [R8] [R11]. Assert `zulagen(t) > 0` as a
   separate positive column, that it never appears with a negative sign, and that
   `premiums(t)` excludes it.
5. **Modelling the *Günstigerprüfung* top-up as a contract cash flow.** Only the Zulage reaches the
   policy; the § 10a advantage is a personal tax refund [R6] [REG-R42]. Assert that no cells and no
   column corresponds to it.
6. **Using a single *Kinderzulage* rate.** The 185 € / 300 € split is a permanent **birth-cohort**
   rule, not a transition [R9] [R19]. Assert on model point 3 that both rates run **simultaneously**
   at `k = 0` and `k = 1`, giving `zulage_entitlement_pp = 175 + 185 + 300 = 660,00 €`.
7. **Testing the *Beitragsgarantie* anywhere but at *Rentenbeginn*.** It is tested **once** [R1].
   Assert that `db_pp(k)`, `cv_pp(k)` and `transfer_value_pp(k)` are **not** floored at `guar_pp`,
   and that the anchor has `garantieluecke_pp(0) > 0` — an account below the contributions paid —
   without that affecting any benefit.
8. **Enlarging the guarantee with a rider premium, or forgetting the 20 % cap.** Assert on model
   point 9 that `guar_carve_out_pp(k) = 0.20 × (E + Z + extra + rider)` and is **strictly less
   than** `rider_prem_pp = 400,00 €`, and that raising `rider_prem_pp` further does not reduce
   `guar_pp` further.
9. **Excluding unsubsidised contributions from the guarantee.** The guarantee is on the
   *Altersvorsorgebeiträge* paid in and does not distinguish the pools [R1]. Assert on model
   point 8 that `guar_pp(t + 1) − guar_pp(t)` includes `contrib_extra_pp`, while
   `zulage_entitlement_pp(t)` is unaffected by it.
10. **Adding the declared rate to the guaranteed rate.** `decl_rate` **includes** the
    *Rechnungszins* [REG-R53]. Assert `int_credited_pp(k) = j(k) · (D(k) + S(k)) + j(k) · U(k)`
    exactly, and that setting `j = i` makes `int_surplus_pp(k)` zero on the *Deckungskapital* leg.
11. **Crediting the frequency loading to the account.** The *Ratenzuschlag* is a charge. Assert that
    on model point 3 (monthly) `premiums(t)` exceeds the annual-mode amount by exactly
    `E(k) · 0.03` while `prem_to_av_pp(k)`, `guar_pp(k)` and every benefit are **unchanged**. It is
    also why the **contribution keeps the annual grid** on a monthly frame: φ prices the mode by
    loading the amount, so `prem_due(t)` puts the whole year's contribution in one month and a model
    that also split the cash into instalments would charge for the deferral twice.
12. **Charging acquisition costs in one year, or stopping them on *Beitragsfreistellung*.** The
    AltZertG requires spreading over at least five years [R1]. Assert `acq_charge_pp(t)` is equal in
    contract years 1 to 5 and zero afterwards, and on model point 10 that it **continues** after
    `bfs_year`, driving `prem_to_av_pp(k)` negative.
13. **Collapsing *Anbieterwechsel* into surrender.** A transfer is a full-value exit with **no**
    *Stornoabzug* [R1]. Assert `transfer_value_pp(k) = A(k + 1) − 50,00 €` while
    `cv_pp(k) = 0.98 · A(k + 1)`, and that the two decrements are separate columns. Both are struck
    on the **annual** end-of-year account value, so the month of the exit decides when it is paid
    and not how much.
14. **Treating *Beitragsfreistellung* as a termination.** It is a state change [R14] [REG-R28].
    Assert on model point 10 that `pols_if(t)` is **continuous** across `bfs_year`, that `guar_pp`
    freezes, that `zulage_pp` goes to zero, and that `av_total_pp` keeps rolling.
15. **Using one mortality table for both phases, or a period table for the annuity.** The direction
    of prudence forks by product [REG-R47], and DAV 2004 R is generational [REG-R49]. Assert that
    `mort_rate(t)` switches basis at `t_conv()`, that `annuity_mort_rate(sex, x)` reads the table
    at the **birth year**, and that a later cohort has the lower rate at the same age. Assert too that
    `mort_rate_mth` is the **geometric** twelfth of the year's annual rate, so
    `(1 − q_mth)^12 = 1 − q` exactly and the annual survivorship is reproduced; `q/12` closes
    nothing.
16. **Testing the *Kleinbetragsrente* on the wrong annuity, or hiding the flat threshold.** The test
    is applied after the elected lump sum **[std]**, and the threshold is held flat in nominal terms
    **[std]**. Assert both explicitly, assert that model points 4 and 5 commute while the anchor does
    not, and that a commuted point pays `claims_commutation` and **no** `claims_lumpsum` and **no**
    `claims_annuity`.
17. **Applying the *Rentengarantiezeit* to the annuity amount, or paying a year of it at once.** The
    guarantee period changes the **payment count**, never the payment. Assert
    `pols_annuity_pay(t) = pols_conv()` for `t − t_conv() < guarantee_period_m` — the window
    is `12m` **instalments** — and `= pols_if(t)` afterwards, and that `annuity_month_pp()` is
    invariant to `guarantee_period_m`: model point 12, at zero, must pay the **same instalment**
    to a falling count. Assert also that the instalment is monthly —
    `claims_annuity(t) = annuity_month_pp() · pols_annuity_pay(t)` and
    `12 · annuity_month_pp() = annuity_pp(k)` — because booking a year at the start of the payout
    year on that year's opening count pays a life that dies in its first month for the whole of it.
18. **Netting the *Rückzahlungsbetrag* out of a benefit.** It is a tax collection the provider
    withholds and remits [R14]. Assert `claims_death(t) = A(k + 1) · pols_death(t)` gross, that
    `zulage_cum_pp(t)` is published and never subtracted from a claim, and that no cells attempts a
    § 10a repayment, which contract data cannot support.

---

## Policyholder behaviour modelling

Every formula here is **[std]**; there is no German Riester calibration evidence for any of them
(gap 16), and each rests on an argument from the statutory consequences.

- **Surrender is deliberately small and flat-ish.** 0,8 % / 0,6 % / 0,4 % by duration band. A
  *Kündigung* repays **all** Zulagen and **all** § 10a relief and taxes the accumulated growth on
  the subsidised part [R14] [REG-R42], against a surrender value that is already below the
  contributions paid in the early years. The German market's own description is that a Riester
  contract is effectively unsurrenderable in economic terms, and the assumption says so numerically.
- **Transfer out is set above surrender.** 1,2 % / 0,9 % / 0,6 %. The *Wechselrecht* is free of
  subsidy consequences [R1], so it dominates surrender for any saver who wants out but not out of
  the system. **A model carrying only a lapse rate has mis-specified this book**, and the ordering
  `transfer_rate > lapse_rate` at every duration is itself an assertion worth making.
- **No dynamic behaviour is modelled, and the omission is deliberate.** There is no rate-driven
  surrender function, because there is nothing to arbitrage into: the subsidy, not the credited
  rate, is what holds the contract. There is no *Teilkapitalauszahlung* take-up model, because the
  decision is a tax comparison the model does not perform — the lump sum is taxed **in full in its
  year with no *Fünftelregelung*** [R12] [R15] — and a fixed take-up rate standing in for a tax
  calculation should be labelled as such rather than dressed up.
- **What is computed rather than assumed.** The *Kleinbetragsrente* commutation. The model tests the
  annuity it has actually produced against the statutory threshold, so the commutation rate on a
  book is an **output**, not an input. Given how much of the German Riester book runs at the
  *Sockelbeitrag*, that is the right way round.
- **What a real book needs and this model does not have.** A *Beitragsfreistellung* **decrement**
  moving policies from a premium-paying to a paid-up cohort, each with its own account value and
  guarantee accumulator (assumption class (c), footnote 9). Model point 10 shows the mechanic on one
  policy; a book-level projection needs the split.

---

## Worked example

**Configuration.** Model point 1, the anchor: an in-force *klassische Riester-Rentenversicherung* at
the **1 January 2027** valuation date. `point_id = 1`; `sex = F` (the tariff and the
conversion are unisex [R23]; the best-estimate decrements are a woman's); `issue_age = 47`, the contract having been concluded on 1 January
**2024**; `duration_m_init = 36`, so `duration_init = 3`, `age(0) = 50`, `duration(0) = 3` — contract year 4 — and
`calendar_year(0) = 2027`;
`pols_if_init = 1.0`; `ret_age = 67`; `rechnungszins = 0.0025`, the *Höchstrechnungszins* of
the 2024 vintage [R22] [REG-R15]; `beitragssumme = 33,600.00`; `contrib_form = mindest` with
`contrib_fixed_pp = 0.00`; `contrib_ratio = 1.00`, the full *Mindesteigenbeitrag* paid;
`contrib_extra_pp = 0.00`, so the two contribution pools coincide; `rider_prem_pp = 0.00`, so the
guarantee carries no carve-out; `income_id = grow2` and `income_init = 42,000.00`;
`zulage_id = k1_2010`, a household with **one child born in 2010** drawing *Kindergeld* to 2028, so
the entitlement is 475,00 € in contribution years 2027 and 2028 and 175,00 € thereafter;
`zulage_init_pp = 475.00`, the Zulage earned in 2026 and credited at `t = 0`;
`prem_freq = annual`, so `prem_freq_load = 1.0000`; `pup_m = 0` (never, `bfs_year = −1`); `av_pp_init = 3,860.50`;
`av_sur_pp_init = 150.48`, so `av_total_pp(0) = 4,010.98`; `guar_pp_init = 4,369.92` — three
*Eigenbeiträge* on the same income path plus the two Zulagen of 475,00 € credited in 2025 and 2026 —
which is **above** the account, so the anchor opens with a positive `garantieluecke_pp(0)` of
358,94 €;
`teilkapital_share = 0.30`, the statutory maximum lump sum; `rf_guar_pp = 29.00`;
`guarantee_period_m = 120`, ten years; and `scenario_id = base`. Hence `t_conv() = 67 − 50 = 17`, so
accumulation runs `t = 0 … 16` (attained ages 50 to 66, calendar 2027 to 2043), conversion falls at
`t = 17` (age 67, calendar 2044), the payout phase runs `t = 17 … 70`, and
`proj_len() = 121 − 50 = 71` periods; the birth year is `2024 − 47 = 1977`. The opening balances are **[std]** seeds produced by the
same charge basis over contract years 2024 to 2026. **Model point 2 was this contract projected from
its own inception until 2026-11-27, when it was moved to a begin in 2026 with twelve completed months
(decision of the owner); what follows describes it as it stood then. It reconciled the two account seeds to the cent — `av_pp_init` to 3 860,499285 €
and `av_sur_pp_init` to 150,483132 € — and from its own `t = 3` onward reproduced every
per-policy quantity of the anchor's `t = 0` onward exactly; it did *not* reconcile
`guar_pp_init`, because the two seeds were struck on different income paths.** The discrepancy is
195,08 € and is set out in full under *Changes the model stage made to these notes*.

**Assumptions, each tagged.** *Grundzulage* **175,00 €**, *Kinderzulage* **300,00 €** for the child
born in 2010, no *Berufseinsteiger-Bonus* — all [R9] [REG-R42] `[unverified]`. *Mindesteigenbeitrag*
**4 %** of the previous calendar year's contribution-liable earnings, capped at **2 100,00 €**, less
the entitlement, floored at the **60,00 €** *Sockelbeitrag*, with the Kürzung proportional — [R10]
[REG-R42] `[unverified]`. Zulage cash lag **one year** [R11] [REG-R42], the one-year convention
**[std]**. Income path **2,0 %** p.a. from `income_init = 42 000,00 €` **[std]**, so the 2 100 €
ceiling first binds at `t = 12`. *Rechnungszins* **0,25 %** [R22] [REG-R15], the carrier's
own choice **[std]**. *Laufende Verzinsung* **2,30 %** level on the `base` scenario **[std]**, so
`int_surplus_pp` runs at **2,05 %** above the guaranteed leg. Acquisition charge **2,5 %** of the
33 600,00 € *Beitragssumme* — 840,00 €, in five equal instalments of **168,00 €** in contract years
1 to 5, so `t = 0` and `t = 1` carry it and `t = 2` onward do not — [R1] [REG-R16], level
**[std]**. Administration charge **4,0 %** of each contribution credited, Zulagen **included**
`[std]` — charging them is now established [S2] [S4] [S6] [S9] and only the rate is standardized —
plus a fixed **12,00 €** a year **[std]**. Frequency loading **1.0000** (annual)
**[std]**. *Risikobeitrag* **zero**, the death benefit being the account value. *Schlussüberschuss*
**2,0 %** of contributions credited and *Bewertungsreserven* share **1,0 %** of the account, both at
*Rentenbeginn*, both counted toward the guarantee — [REG-R24], levels and the counting convention
**[std]** (gap 9). Accumulation mortality: the table factory's **[std]** proxy for **DAV 2008 T**
[REG-R48], `dav2008t_proxy`, a woman's rate at `mort_be_factor = 0.75`. Annuity mortality: the
table factory's **[std]** **generational** proxy for **DAV 2004 R** [REG-R49], `dav2004r_proxy`,
`q(x, g) = q_base(x) · (1 − trend(x))^(g + x − 2005)` at the birth year 1977, at
`annuity_mort_be_factor = 1.15` on a woman's rate for the projection and at **1.00** on the unisex
blend of 45 % men — the first-order basis — inside `ann_factor()`. Annuitisation interest **1,00 %** [REG-R15] **[std]**, with the Woolhouse
`−11/24` correction **[std]**; *Rentenfaktor* margin **30 %** **[std]**; guaranteed *Rentenfaktor*
**29,00 €** per 10 000 € per month **[std]** (gap 9). *Kleinbetragsrente* threshold **59,33 €** per
month, 1,5 % of the 2026 monthly *Bezugsgröße* of 3 955,00 € [R15] [REG-R42] [REG-R46] (it was
39,55 € until the acceptance of 2026-11-09). Surrender
**0,8 % / 0,6 % / 0,4 %** and transfer out **1,2 % / 0,9 % / 0,6 %** by duration band, both
**[std]**; *Stornoabzug* **2,0 %** [REG-R28] **[std]**; transfer charge **50,00 €** **[std]**,
now known to sit inside a statutory ceiling of **150,00 €** [R1] and to be the figure one fund
provider actually charges [S9] (gap 8 closed). Expenses **[std]**: maintenance 30,00 € per in-force policy per year inflating at **2,0 %**,
annuity administration 24,00 € per annuitant per year, claim expense 80,00 € per death, surrender or
transfer; no acquisition expense and no initial commission, because `duration_init = 3` puts them in
the past. Renewal commission **1,5 %** of the contributions credited **[std]**. Last age 120,
the tables' closing age (`omega_age() = 121`), with `q = 1` at that age so the decrements close
exactly.

All amounts in euros; `pols_if` and `pols_annuity_pay` to six decimals, cash flows to the cent.
Totals are summed at **full precision and then rounded**, not summed from rounded cells.

### The cash flow statement — `Projection[1].result_cf()`, accumulation and conversion

Transcribed from the model's own output. `claims_commutation` is **0.00** at every `t` on this
cell — the anchor's annuity clears the *Kleinbetragsrente* threshold — and is omitted for space;
it is a required column of `result_cf()`. `liability_cf` is omitted for the same reason: it is
`−net_cf` exactly. `pols_annuity_pay` is zero throughout the accumulation and is carried in the
payout table below.

| k | pols_if | premiums | zulagen | int_credited | claims_death | claims_lapse | claims_transfer | claims_lumpsum | claims_annuity | expenses | commissions | net_cf |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1.000000 | 1,205.00 | 475.00 | 125.21 | 11.18 | 43.37 | 65.87 | 0.00 | 0.00 | 33.27 | 25.20 | 1,501.11 |
| 1 | 0.978110 | 1,211.49 | 464.60 | 158.24 | 15.46 | 54.81 | 83.41 | 0.00 | 0.00 | 33.17 | 25.14 | 1,464.10 |
| 2 | 0.956516 | 1,504.48 | 454.35 | 201.29 | 21.58 | 52.36 | 79.78 | 0.00 | 0.00 | 32.76 | 29.38 | 1,742.96 |
| 3 | 0.939934 | 1,511.25 | 164.49 | 239.09 | 28.07 | 62.18 | 94.84 | 0.00 | 0.00 | 32.82 | 25.14 | 1,432.69 |
| 4 | 0.923425 | 1,517.64 | 161.60 | 277.12 | 35.64 | 72.06 | 109.98 | 0.00 | 0.00 | 32.88 | 25.19 | 1,403.49 |
| 5 | 0.906975 | 1,523.59 | 158.72 | 315.34 | 44.44 | 81.99 | 125.20 | 0.00 | 0.00 | 32.93 | 25.23 | 1,372.52 |
| 6 | 0.890569 | 1,529.07 | 155.85 | 353.71 | 54.64 | 91.95 | 140.47 | 0.00 | 0.00 | 32.97 | 25.27 | 1,339.61 |
| 7 | 0.874191 | 1,534.02 | 152.98 | 392.20 | 66.59 | 68.05 | 103.96 | 0.00 | 0.00 | 32.73 | 25.31 | 1,390.36 |
| 8 | 0.862151 | 1,546.17 | 150.88 | 432.93 | 80.63 | 75.10 | 114.77 | 0.00 | 0.00 | 32.93 | 25.46 | 1,368.17 |
| 9 | 0.849960 | 1,557.77 | 148.74 | 474.07 | 96.87 | 82.22 | 125.67 | 0.00 | 0.00 | 33.11 | 25.60 | 1,343.04 |
| 10 | 0.837597 | 1,568.74 | 146.58 | 515.56 | 115.61 | 89.40 | 136.66 | 0.00 | 0.00 | 33.29 | 25.73 | 1,314.64 |
| 11 | 0.825041 | 1,579.02 | 144.38 | 557.34 | 137.18 | 96.62 | 147.72 | 0.00 | 0.00 | 33.45 | 25.85 | 1,282.59 |
| 12 | 0.812270 | 1,563.62 | 142.15 | 598.77 | 161.80 | 103.77 | 158.68 | 0.00 | 0.00 | 33.60 | 25.59 | 1,222.34 |
| 13 | 0.799259 | 1,538.57 | 139.87 | 639.57 | 189.76 | 110.80 | 169.46 | 0.00 | 0.00 | 33.73 | 25.18 | 1,149.52 |
| 14 | 0.785982 | 1,513.02 | 137.55 | 679.64 | 221.46 | 117.70 | 180.03 | 0.00 | 0.00 | 33.84 | 24.76 | 1,072.78 |
| 15 | 0.772415 | 1,486.90 | 135.17 | 718.87 | 257.28 | 124.45 | 190.36 | 0.00 | 0.00 | 33.93 | 24.33 | 991.72 |
| 16 | 0.758528 | 1,460.17 | 132.74 | 757.15 | 297.68 | 131.02 | 200.43 | 0.00 | 0.00 | 34.00 | 23.89 | 905.89 |
| 17 | 0.744292 | 0.00 | 130.25 | 0.00 | 0.00 | 0.00 | 0.00 | 10,216.83 | 829.61 | 18.01 | 0.00 | −10,934.20 |
| **Total, k = 0 … 70** | | **25,350.51** | **3,595.90** | **7,436.12** | **1,835.86** | **1,457.86** | **2,227.29** | **10,216.83** | **24,821.63** | **1,159.38** | **432.24** | **−13,204.69** |

The table is `result_cf_annual()` — the monthly frame summed into projection years — with
`int_credited` read from `result_acct()`, which is where the annual state lives. **Its accumulation
rows are the annual-step model's to the last bit** on the contribution, the Zulage, the commission
and both balances; what moved when the grid did is the split of the exits between the three
decrements, the annuity, and the expenses.

**The Total row covers all seventy-one years, not only the eighteen displayed**, and is summed
**at full precision and then rounded**. Seven of its eleven columns differ from the sum of the
already-rounded cells: `premiums` 25 350,51 € against 25 350,52 €, `int_credited` 7 436,12 €
against 7 436,10 €, `claims_death` 1 835,86 € against 1 835,87 €, `claims_lapse` 1 457,86 €
against 1 457,85 €, `expenses` 1 159,38 € against 1 159,39 €, `commissions` 432,24 € against
432,25 €, and `net_cf` −13 204,69 € against −13 204,68 €. The other four agree. **Assert the
full-precision totals.**

**What the monthly grid moved, against the annual-step model this replaced.** The contribution
(25 350,51 €), the Zulage (3 595,90 €), the interest credited (7 436,12 €), the commission
(432,24 €) and the lump sum (10 216,83 €) are unchanged, as are both balances, the guarantee
accumulator, the capital at *Rentenbeginn* and the *Kleinbetragsrente* verdict. The annuity falls,
because the instalment now stops with the month of death rather than being paid for the whole year
of it; the expenses fall, because a mid-year exit bears only the months it was there; and the exits
redistribute between death, surrender and transfer, because the three decrements now compete month
by month instead of running in sequence at a year end. (The annual-step model's own figures were
struck at the former `mort_be_factor` 0.80, on the mortality files read before the switch to the
table factory, and are not restated.)

Four things to read off before the checks. **`zulagen` steps down between `k = 2` and `k = 3`**,
454,35 € to 164,49 €, while `premiums` *rises*: *Kindergeld* for the child born in 2010 stops
after the 2028 contribution year, so the entitlement falls at `k = 2` and the credit follows one
year later at `k = 3`, while the *Eigenbeitrag* jumps at `k = 2` because the § 86 minimum is 4 %
of income **less the entitlement** — a Zulage that stops is a contribution the saver must make
good. Two lags, two offsets, one table: pitfall 1. **The acquisition charge stops after `k = 1`**,
contract year 5; it never appears in the frame, being a deduction before the account, but
168,00 € of the 488,90 € rise in the *Sparbeitrag* between `k = 1` and `k = 2` is the charge
ending rather than the contribution rising, and it is why `garantieluecke_pp(k)` peaks at
**567,69 €** at `k = 2` and reaches zero at `k = 6`. **`claims_transfer` exceeds `claims_lapse`
at every `k` by about half again**, because the *Anbieterwechsel* rate is set above the surrender
rate at every duration and a transfer pays the full account less a flat 50,00 € against a
surrender's 98 %; both fall at `k = 7`, where contract duration passes 10 and the bands step
down. And **`net_cf` is positive in every accumulation year** before −10 934,20 € in the
conversion year: an in-force Riester cell is a positive cash flow to the insurer for as long as
it accumulates, and the whole liability is the conversion year and the annuity tail.

On the **monthly** frame the same year is a saw-tooth: the whole year's contribution and Zulage land
in its first month and nothing else does, so month 0 nets +1 641,86 € while each of the other eleven
carries a twelfth of the maintenance expense and that month's exits and nets about −12,80 €.

### The payout phase — selected rows, `k = 17 … 70`

`premiums`, `int_credited`, `claims_death`, `claims_lapse` and `claims_transfer` are **0.00 at
every `k` from 17 onward**: the account is extinguished at conversion, so there is no interest to
credit and a death pays nothing outside the *Rentengarantiezeit*. `zulagen` is 130,25 € at
`k = 17` — the final contribution year's subsidy, landing in the conversion year — and zero
thereafter. The counts are read at the **start** of the year; the instalments inside it are paid
monthly.

| k | age | pols_if | pols_annuity_pay | claims_annuity | expenses | net_cf |
|---|---|---|---|---|---|---|
| 17 | 67 | 0.744292 | 0.744292 | 829.61 | 18.01 | −10,934.20 |
| 18 | 68 | 0.742406 | 0.744292 | 829.61 | 18.03 | −847.63 |
| 26 | 76 | 0.720853 | 0.744292 | 829.61 | 18.17 | −847.78 |
| 27 | 77 | 0.716977 | 0.716977 | 796.93 | 17.51 | −814.44 |
| 28 | 78 | 0.712623 | 0.712623 | 791.80 | 17.44 | −809.24 |
| 34 | 84 | 0.672240 | 0.672240 | 744.16 | 16.83 | −760.98 |
| 44 | 94 | 0.497690 | 0.497690 | 540.49 | 13.85 | −554.33 |
| 54 | 104 | 0.165935 | 0.165935 | 167.83 | 6.19 | −174.03 |
| 60 | 110 | 0.023237 | 0.023237 | 20.29 | 1.23 | −21.53 |
| 70 | 120 | 0.000000 | 0.000000 | 0.00 | 0.00 | 0.00 |
| **Subtotal, k = 18 … 70** | | **21.756437** | **21.861910** | **23,992.02** | **575.99** | **−24,568.01** |

The *Rentengarantiezeit* is the whole of the difference between the two count columns. From
`k = 17` to `k = 26` — **120 instalments** from *Rentenbeginn*, `t = 204 … 323` —
`pols_annuity_pay` is frozen at
`pols_conv() = 0.744292` while `pols_if` decays to 0.720853, so `claims_annuity` is **exactly
829,61 € in each of those ten years** although 3 % of the annuitants have died. Those ten years
are also the annual-step model's **to the cent**: inside a guarantee window the count is fixed, and
120 monthly instalments on a fixed count are ten annual payments on it,
`120 × 92,885458 × 0,744292 = 8 296,07 €`. From `k = 27`
the columns join and the outgo falls with the survivors — and there the two grids part, 796,93 €
against the annual model's 799,16 €, because the instalment now stops with the month of death
rather than being paid for the whole year of it. Over the payout phase that is 375,82 €.

What is paid is `annuity_month_pp() = 92,885458 €`, one instalment a month, level for life;
`annuity_pp(k) = 1 114,625493 €` is the annual figure the twelve sum to, and it is the same in
**every** payout year, guarantee period or not — the guarantee changes who is paid, never how much
(pitfall 17). The subtotals say the same in aggregate: 21.861910 instalment-years paid against
21.756437 policy-years in force.

### Independent checks

*The first projected **month**, `t = 0`, rebuilt from the statute up, in one pass.* The reference
income is the previous calendar year's, so `Y(0) = income_init = 42 000,00 €`. The entitlement is
the *Grundzulage* plus one post-2008 *Kinderzulage*, `Z*(0) = 175,00 + 300,00 = 475,00 €`. The § 86
minimum is `max(60, min(0,04 × 42 000, 2 100) − 475) = max(60, 1 680 − 475) = 1 205,00 €`, and
`contrib_ratio = 1.00` pays it in full, so `E(0) = 1 205,00 €`; the frequency is annual, so
`φ = 1` and — the contribution being an annual event that falls in the year's first month —
`premiums(0) = 1 205,00 €`. The Zulage **credited** in year 0 is the one earned in
2026, `zulage_init_pp = 475,00 €`, so `zulagen(0) = 475,00 €`. Charges:
`K_a = 0,025 × 33 600 / 5 = 168,00 €` (contract year 4, inside the five-year window),
`K_v = 0,04 × 1 680,00 + 12,00 = 79,20 €`, so `S(0) = 1 680,00 − 168,00 − 79,20 = 1 432,80 €`.
Interest at the declared 2,30 % on the *Deckungskapital* plus the *Sparbeitrag* plus the
*Überschussguthaben*: `0,023 × (3 860,50 + 1 432,80 + 150,48) = 0,023 × 5 443,78 = 125,206940 €`,
the table's 125,21 €, and `A(1) = 5 568,986940 €`. All of that is annual and falls on the year's
clock.

The decrements are monthly. At attained age 50, contract
year 4 (`d(0) = 3`, the band read at `d(0) + 1 = 4`), the **annual** rates are
`q = 0,75 × q(dav2008t_proxy, F, 50) = 0,75 × 0,002701868 = 0,002026401`, a woman's rate of the
period table, `w = 0,008` and `θ = 0,012`; their geometric twelfths are
`q_mth = 1 − (1 − 0,002026401)^(1/12) = 0,000169024`, `w_mth = 0,000669124` and
`θ_mth = 0,001005543`, applied in that order within the month, so
`pols_death(0) = 0,000169024`, `pols_lapse(0) = (1 − q_mth) × 0,000669124 = 0,000669011` and
`pols_transfer(0) = (1 − q_mth)(1 − w_mth) × 0,001005543 = 0,001004700`. Benefits struck on the
**annual** `A(1)`, the end-of-year account every exit of that contract year takes:
`claims_death(0) = 5 568,986940 × 0,000169024 = 0,941291 €`;
`claims_lapse(0) = 0,98 × 5 568,986940 × 0,000669011 = 3,651197 €`;
`claims_transfer(0) = (5 568,986940 − 50,00) × 0,001004700 = 5,544925 €`. Expenses: a **twelfth**
of `30,00 × 1,02³ = 31,836240 €` of maintenance, inflated on **contract** duration and not on
projection year, plus `80,00 × (0,000169024 + 0,000669011 + 0,001004700) = 0,147419 €` of claim
expense, which is a per-**event** cost and falls whole — 2,800439 €. Commission
`0,015 × (1 205,00 + 475,00) = 25,20 €`, in the month the contribution falls. And
`1 680,00 − 0,941291 − 3,651197 − 5,544925 − 2,800439 − 25,200000 = 1 641,862148 €`, the frame's
`net_cf(0) = 1 641,86 €`. The other eleven months of the year carry no contribution and net about
−12,80 € each; the year sums to the annual table's 1 501,11 €.

*And the year's exits are the annual rates, compounded.* Over the twelve months the cohort loses
`0,002007854` to death, `0,007947259` to surrender and `0,011934954` to transfer. The annual-step
model's sequential split at one year end is `0,002026`, `0,007984` and `0,011880`: the total is the
same to the last bit — `1 − (1 − q)(1 − w)(1 − θ)` either way, which is why `pols_if(12)` is
`0,9781099328` on both — and only the **split** moves, from the decrement applied first toward the
one applied last.

*The conversion year rebuilt a different way.* At `k = 17` the *Deckungskapital* is
36 172,815098 €, the *Überschussguthaben* 8 224,490372 €, and the *Sparbeitrag* is the last
Zulage net of its charge, `175,00 − (0,04 × 175,00 + 12,00) = 156,00 €` — the acquisition charge
is long over. The raw account is therefore **44 553,305470 €**. On top of it the
*Schlussüberschussanteil* is 2 % of the contributions credited over the life of the contract,
which is exactly the guarantee accumulator: `0,02 × 37 877,2308 = 757,544616 €`; and the
*Bewertungsreserven* share is 1 % of the raw account, 445,533055 €. So
`account_conv_pp() = 45 756,383140 €`. The guarantee itself can be rebuilt without the recursion:
`guar_pp_init + pool_gefoerdert_pp(17) = 4 369,92 + 33 507,3108 = 37 877,2308 €`, which is
**7 879,15 € below** the account, so `capital_conv_pp() = 45 756,383140 €` and the
*Garantielücke* is zero on the `base` scenario. **Every one of those figures is the annual-step
model's to the last bit**, the account being an annual construction. The annuity factor at age 67 in
calendar 2044 on the first-order generational basis, the unisex blend of 45 % men of
`dav2004r_proxy` at the birth year 1977 to the closing age 120, is `ä = 24,7831509910`, so the
current *Rentenfaktor* is
`0,70 × 10 000 / (12 × 24,7831509910) = 7 000 / 297,397812 = 23,537497`, **below** the
guaranteed 29,00, and the guaranteed factor applies. The lump sum is
`0,30 × 45 756,383140 = 13 726,914942 €`, leaving 32 029,468198 € to annuitise; the monthly
instalment is `32 029,468198 / 10 000 × 29,00 = 92,885458 €`, comfortably above the 59,33 €
*Kleinbetragsrente* threshold — and above the 39,55 € the model used until the acceptance of
2026-11-09, so this cell did not move with it — so the contract annuitises. That instalment is paid **monthly**,
in advance, from `t = t_conv() = 204`; `annuity_pp(17) = 12 × 92,885458 = 1 114,625493 €` is the
annual figure it sums to. Weighted on `pols_conv() = 0,7442920774`, that is
`claims_lumpsum(204) = 10 216,83 €` and, over the conversion year's twelve months — all inside the
guarantee window, so all on the same frozen count — `claims_annuity` of 829,61 €: the table's
row 17.

*The aggregate account rolls forward, and the charge the insurer keeps is what closes it.* The
account at the start of year 1 is `A(1) × l(12) = 5 568,986940 × 0,9781099328 = 5 447,081441 €`.
Rebuilt from year 0's own published parts: the opening account 4 010,98 €, plus the *Sparbeitrag*
1 432,80 €, plus the interest 125,206940 €, less the year's three exit benefits — 11,181714 €,
43,373020 € and 65,868854 €, each the sum of its twelve months — less the **exit charge the
insurer retains**, 1,481911 € of *Stornoabzug* and transfer charge over the same twelve months,
gives `5 568,986940 − 121,905499 = 5 447,081441 €`. The two agree to the last printed digit, **and
they agree whatever the split of the year's exits between the three decrements**, because all three
release the same annual end-of-year account value — which is what lets the monthly grid move the
split without touching the account. Dropping
the exit charge — which looks like income rather than like account released — leaves a residual
of 1,48 € at `k = 0`, and is the usual way this identity fails.

*Closure: the decrements sum to one.* Over the whole 852-month projection, expected deaths
in accumulation are **0,06616391**, deaths in payout **0,74429208**, surrenders **0,07578045**
and transfers out **0,11376356**. They sum to **1,00000000** exactly, and `pols_if(852) = 0`
because the table's rate is 1 at age 120, `omega_age() − 1`, `mort_rate` passes it through the
factor as 1, and `mort_rate_mth` places that certainty in the terminal year's last month. Nothing is
left in force and no exit is
counted twice. Note what the split says about the product: **25,57 % of the cohort leaves before
*Rentenbeginn*, and of those, 44,5 % leave by *Anbieterwechsel* against 29,6 % by *Kündigung*
and 25,9 % by death** — half again as many transfers as surrenders, at every duration and in
aggregate. A book modelled with a lapse rate alone would have mis-specified where the money goes
as well as how much of it goes.

*Closure: the statement reconciles.* On the Total row,
`25 350,51 + 3 595,90 − 40 559,47 − 1 159,38 − 432,24 = −13 204,68 €`, the Total's −13 204,69 € at
full precision, where 40 559,47 € is the sum of all six `claims_*` columns. `int_credited` of
7 436,12 € is **not** in that sum: it moves
money inside the account rather than across the insurer's boundary — and on the monthly grid it is
not a column of the cash flow frame at all — and adding it would report
the cell's undiscounted deficit as 5 768,57 € instead of 13 204,69 €. This is `check_net_cf()`,
delib's first ruling, evaluated on the totals rather than month by month.

### Variant 1 — the `low` scenario and a binding *Beitragsgarantie* (model point 11)

`scenario_id = low` declares 0,50 % a year instead of 2,30 %. Model point 11 is a **shorter
deferral** than the anchor and that is deliberate: on a seventeen-year accumulation even 0,50 %
does not open a *Garantielücke*, and the reason is worth stating rather than hiding. Model
point 11 is `F`, `issue_age = 57`, `duration_init() = 3`, so `age(0) = 60` and
`k_conv() = 7`; `income_id = grow2_60k` with `income_init = 60 000,00`, so the 2 100 € ceiling
binds from `k = 0` and `E(k) = 2 100 − Z*(k)`; `zulage_id = k1_2010` and
`zulage_init_pp = 475,00` as on the anchor; `beitragssumme = 17 500,00`; `prem_freq = annual`;
opening balances `av_pp_init = 4 900,00`, `av_sur_pp_init = 200,00`, `guar_pp_init = 5 825,00`,
so the cell opens 725,00 € under water; `teilkapital_share = 0.30`,
`rf_guar_pp = 29,00`, `guarantee_period_m = 120`; `proj_len_y() = 61` years and
`proj_len() = 732` months.

| k | pols_if | premiums | zulagen | int_credited | claims_death | claims_lapse | claims_transfer | claims_commutation | expenses | commissions | net_cf |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1.000000 | 1,625.00 | 475.00 | 35.08 | 35.39 | 54.83 | 83.43 | 0.00 | 33.46 | 31.50 | 1,861.40 |
| 1 | 0.975132 | 1,584.59 | 463.19 | 43.73 | 48.41 | 68.32 | 104.11 | 0.00 | 33.27 | 30.72 | 1,762.94 |
| 2 | 0.950410 | 1,829.54 | 451.44 | 53.72 | 65.45 | 63.02 | 96.12 | 0.00 | 32.77 | 34.21 | 1,989.41 |
| 3 | 0.930491 | 1,791.20 | 162.84 | 62.18 | 83.18 | 72.92 | 111.30 | 0.00 | 32.73 | 29.31 | 1,624.59 |
| 4 | 0.910442 | 1,752.60 | 159.33 | 70.27 | 103.23 | 82.38 | 125.79 | 0.00 | 32.67 | 28.68 | 1,539.17 |
| 5 | 0.890234 | 1,713.70 | 155.79 | 77.97 | 125.82 | 91.37 | 139.58 | 0.00 | 32.59 | 28.04 | 1,452.08 |
| 6 | 0.869840 | 1,674.44 | 152.22 | 85.28 | 151.17 | 99.90 | 152.65 | 0.00 | 32.49 | 27.40 | 1,363.05 |
| 7 | 0.849231 | 0.00 | 148.62 | 0.00 | 0.00 | 0.00 | 0.00 | 17,833.85 | 0.00 | 0.00 | −17,685.23 |
| 8 | 0.000000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Total, k = 0 … 60** | | **11,971.07** | **2,168.42** | **428.24** | **612.66** | **532.74** | **812.99** | **17,833.85** | **229.99** | **209.86** | **−6,092.60** |

Again the Total is summed at full precision and then rounded; the two differ on `zulagen`,
`int_credited`, `claims_death`, `claims_transfer`, `expenses` and `net_cf`. Every accumulation figure here is the annual-step
model's, and the exits redistribute the way the anchor's do. The cell pays no annuity: from `k = 8`
the frame carries zeros to `t = 731`.

**The guarantee binds, and this is the number the product exists to produce.** At `k = 7` the
raw account is 19 863,088636 €; the *Schlussüberschussanteil* adds 420,00 € and the
*Bewertungsreserven* share 198,630886 €, giving `account_conv_pp() = 20 481,719523 €`. The
guarantee accumulator is `guar_pp(8) = 21 000,000000 €` — the ceiling binds in every contribution
year, so the contributions credited are a round 2 100,00 € a year and the accumulator lands on a
round number. So `capital_conv_pp() = 21 000,000000 €` and
**`garantieluecke_conv_pp() = 518,280477 €`**: the insurer funds 518,28 € per policy out of its
own resources, 2,5 % of the capital, so that the saver receives at least what was paid in. **The
guaranteed capital is then commuted.** After the elected 30 % lump sum it would buy
`14 700 / 10 000 × 29,00 = 42,63 €` a month, below the 59,33 € *Kleinbetragsrente* threshold, so
`is_kleinbetrag()` holds and the whole capital is paid as an *Abfindung*,
`claims_commutation(t_conv()) = 21 000,00 × 0,8492307983 = 17 833,85 €`, with no
*Teilkapitalauszahlung* beside it. On the whole capital the annuity would be
`21 000 / 10 000 × 29,00 = 60,90 €`, above the threshold: the cell commutes only because the model
tests the annuity **after** the lump sum, which the GDV model wording excludes (*Model-relevant
contradictions*). At the former 39,55 € threshold this cell annuitised, paying a lump sum of
6 300,00 € per policy and 42,63 € a month.

Two sensitivities follow, both reproducible by flipping `scenario_id` in
`model_point_table.csv`. On `base` this same cell's account reaches 22 271,80 € against the same
21 000,00 € guarantee, so the *Garantielücke* is **zero**: 1,80 percentage points of declared
interest over seven years is the whole difference between a guarantee that costs nothing and one
that binds — sensitivity 1, made arithmetic. And on the **anchor's** seventeen-year deferral the
`low` scenario still does not bind, but only just: the raw account at conversion is 37 370,67 €
against a guarantee of 37 877,23 €, a **raw shortfall of 506,56 €** closed only by the
*Schlussüberschussanteil* of 757,54 € and the *Bewertungsreserven* share of 373,71 €. Counting
those two toward the *Beitragserhaltungszusage* is the provider-favourable reading of an
unsettled question (gap 9); on the conservative reading the anchor's own low-rate *Garantielücke*
is 506,56 € rather than zero. That is sensitivity 4, and on this cell it is the larger of the
two.

### Variant 2 — the `fixed` contribution form (model point 5, the *mittelbar* spouse)

The second contribution form, at the economically extreme corner of the book: `contrib_form =
fixed` with `contrib_fixed_pp = 60,00`, the *Sockelbeitrag*, and `income_id = zero` because a
*mittelbar zulageberechtigt* spouse has no contribution-liable earnings of their own — so
`M(k) = max(60, min(0, 2 100) − 175) = 60,00 €`, the floor binds by construction, `E(k) = M(k)`
and the full *Grundzulage* is granted. `F`, `issue_age = 50`, `duration_init() = 6`, so
`age(0) = 56` and `k_conv() = 11`; `beitragssumme = 1 020,00`; opening balances 1 150,00 €,
60,00 € and 1 400,00 €; `proj_len_y() = 65` years and `proj_len() = 780` months.
`claims_lumpsum` and `claims_annuity` are 0.00
throughout and `claims_commutation` replaces them.

| k | pols_if | premiums | zulagen | int_credited | claims_death | claims_lapse | claims_transfer | claims_commutation | expenses | commissions | net_cf |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1.000000 | 60.00 | 175.00 | 32.74 | 5.06 | 8.51 | 12.59 | 0.00 | 34.97 | 3.52 | 170.34 |
| 1 | 0.981609 | 58.90 | 171.78 | 37.70 | 6.39 | 9.80 | 14.57 | 0.00 | 35.01 | 3.46 | 161.45 |
| 10 | 0.838970 | 50.34 | 146.82 | 80.24 | 31.55 | 13.88 | 21.01 | 0.00 | 35.51 | 2.96 | 92.24 |
| 11 | 0.823225 | 0.00 | 144.06 | 0.00 | 0.00 | 0.00 | 0.00 | 3,735.15 | 0.00 | 0.00 | −3,591.09 |
| 12 | 0.000000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 64 | 0.000000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Total, k = 0 … 64** | | **604.42** | **1,906.96** | **624.90** | **172.99** | **122.14** | **183.49** | **3,735.15** | **386.33** | **35.51** | **−2,124.23** |

The saver pays 604,42 € over the whole projection and the state pays 1 906,96 € — **the Zulage
is 76 % of the contribution**, which is why a statement that folded `zulagen` into `premiums`
would be describing a different product. The contract never produces an annuity: at `k = 11` the
capital is 4 537,217342 €, and the annuity after the elected 30 % lump sum would be
`0,70 × 4 537,217342 / 10 000 × 29,00 = 9,21 €` a month against the 59,33 € threshold — and it
failed the former 39,55 € threshold too, so this cell did not move with it — so the
*Kleinbetragsrente* test commutes it and the whole capital is paid as an *Abfindung*,
`3 735,15 € = 4 537,217342 × 0,82322498`. There is **no** *Teilkapitalauszahlung* beside it,
`pols_if` is zero from `t_conv() + 1` because the *Abfindung* discharges the contract outright — an
exit `check_pols_roll_fwd()` counts as a commuted cohort rather than as a decrement — and the
frame carries zeros to `t = 779` rather than being truncated. Every figure of this cell's
accumulation, and the *Abfindung* itself, is the annual-step model's: a commuted contract pays no
annuity, so the one thing the monthly grid buys does not arise here, and only the split of the
exits and the expenses move.

### Changes the model stage made to these notes

Six, each because the model and the notes as drafted disagreed and the model was right.

1. **The frequency loading was deducted twice.** The drafted `S = C − K_a − K_v` had an
   *unloaded* `C` and a `K_v` already carrying `E(t)(φ − 1)`, so `prem_to_av_pp` **fell** with
   the payment frequency, contradicting pitfall 11. `C(t)` is now the cash **received** and the
   administration charge's percentage base is the unloaded `B(t)`; model point 3 (monthly) now
   has `premiums` larger by exactly `E(k) × 0,03` and an identical `prem_to_av_pp`, `guar_pp`
   and benefit set.
2. **`check_conversion()`'s third identity was inconsistent with the *Rentenfaktor* margin.**
   `12 · annuity_month_pp() · ann_factor() = annuity_capital_pp()` cannot hold when the factor
   carries a 30 % loading — it is short by exactly that margin. It is replaced by
   `rentenfaktor_curr() · 12 · ann_factor() = (1 − rentenfaktor_margin) · 10 000`, which says the
   same thing about the annuity basis, holds on every model point rather than only where the
   current factor applies, and still catches a Woolhouse correction applied twice.
3. **`check_pols_roll_fwd()` did not account for a commuted cohort.** An *Abfindung* discharges
   the contract, so `pols_if(t_conv() + 1) = 0` with no decrement having removed the population.
   The identity now carries `pols_conv()` as a fourth exit in the conversion **month** of a
   commuted contract; without it the check is false on model points 4, 5, 7, 9, 10, 11 and 13.
4. **The guarantee accumulator's unsubsidised limb is gated on `is_accum_y(k)`**, matching
   `premiums(t)`. As drafted it added `contrib_extra_pp` in the conversion year, in which no
   contribution is paid.
5. **Model point 11 is a shorter-deferral cell than first drafted**, and its row in the model
   point table has been rewritten. Specified as the anchor with `scenario_id = low`, it did not
   bind: on that cell seventeen years of 0,50 % interest plus the two terminal surplus
   components exceed the charges by 624,69 €. The anchor-at-`low` figures are reported in
   Variant 1 as the sensitivity they are, because the 506,56 € raw shortfall they show is the
   more interesting of the two results.
6. **Model point 2 reconciled the anchor's account seeds and not its guarantee seed,** as it stood
   until 2026-11-27, at its own inception; it now begins in 2026 with twelve completed months. Projected
   from its own inception on the contract-clock income path `grow2_pre`, it reproduces
   `av_pp_init` as 3 860,499285 € against 3 860,50 €, `av_sur_pp_init` as 150,483132 € against
   150,48 € and `av_total_pp(0)` as 4 010,982418 € against 4 010,98 €, and from its `k = 3` onward every
   per-policy quantity coincides with the anchor's from `k = 0`. Its guarantee accumulator at the
   same point is **4 565,00 €** against the seed's 4 369,92 €. The two seeds were struck on
   different income paths — the account seed on earnings level at 42 000 € over the three
   pre-valuation contribution years, which reproduces 3 860,50 € to the cent, and the guarantee
   seed on a 2 %-declining back-path, which reproduces 4 369,92 € to the cent — and they cannot
   both be right. The seeds are kept as specified, because they are **[std]** opening balances of
   an in-force cell rather than derived quantities and because `garantieluecke_pp(0) = 358,94 €`
   depends on the pair; the 195,08 € discrepancy is recorded rather than papered over, and a
   calibration pass should restrike both on one path.

A seventh was settled later, when the model moved from an annual step to a monthly one.

7. **The grid is monthly and the contract is not.** `t` counts months and `k = t // 12` projection
   years, and a cells' argument says which clock it is on. The whole subsidy chain, both charges,
   both account balances, the guarantee accumulator and the conversion stay annual — they are
   annual terms of the statute and the contract, and the *Ratenzuschlag* is how a fractionated
   payment mode is priced without moving the contribution year — so the accumulation is
   bit-identical to the annual-step model's on all thirteen model points, the *Garantielücke* and
   the *Kleinbetragsrente* verdict included. What the finer grid was adopted for is the **monthly**
   *Leibrente* the AltZertG requires: pitfall 17's compression is gone, the *Rentengarantiezeit* is
   `12m` instalments, and the anchor's payout phase falls 375,82 €. It also dates the three
   accumulation exits, which now compete month by month instead of running in sequence at a year
   end, moving outgo off the anchor's death and surrender claims onto its transfers (at the former
   `mort_be_factor` 0.80 and on the mortality files read before the switch to the table factory,
   5,62 € and 2,64 € onto 8,30 €).

---

## Valuation and reserve pointers

This library projects gross best-estimate-style liability cash flows, undiscounted, on a declared
grid. The valuation layers consume them and are **cited, never reproduced**.

- **The German statutory *Deckungsrückstellung*.** Prospective, computed on the
  *Rechnungsgrundlagen erster Ordnung* of the premium calculation — the tariff's own *Rechnungszins*
  and its first-order biometric basis — under § 341f HGB and the DeckRV [REG-R14] [REG-R54]. It is
  **not** the Solvency II best estimate, and the whole German picture depends on keeping the two
  apart: an insurer carries **two liability measures**, and the *Überschussbeteiligung*, the
  *Zinszusatzreserve* and the *Bewertungsreserven* test all run on the **HGB** side. `dk_pp(t) ×
  pols_if(t)` is this model's contribution to the first of them; the second-order path above is what
  feeds the Solvency II side.
- **The *Zinszusatzreserve*.** Where the § 5 Abs. 3 DeckRV *Referenzzins* falls below a contract's
  tariff rate, an additional HGB reserve arises [REG-R17]. On a **0,25 %** tariff it is small or nil;
  on the 1,75 % and 2,25 % vintages that dominate the older Riester book it is not, which is one
  reason a model of this product should carry `rechnungszins` as a **model-point** attribute rather
  than a library constant.
- **The guarantee is an option, and this projection prices none of it.** The *Beitragsgarantie* is a
  written put on the accumulation, struck at the contributions paid and exercisable once. The
  deterministic path above reports the *Garantielücke* on **one** declared-rate scenario;
  a time-value-of-options-and-guarantees calculation re-evaluates the crediting rule and the
  guarantee test per stochastic scenario, and the two scenarios shipped (`base`, `low`) are a
  sensitivity, not a distribution.
- **Solvabilität II.** Best estimate plus risk margin under the Directive as transposed by
  §§ 74–110 VAG [REG-R5] [REG-R6], with EIOPA publishing the curves. `BEL = Σ_t v(t) ·
  liability_cf(t)` over the recursion above. The **6 % cost-of-capital rate** is now read from the
  instrument — Art. 39 of the Delegierte Verordnung (EU) 2015/35, one sentence, retrieved and quoted
  in full in the cross-product reference library — but **no risk-free curve value, volatility
  adjustment or
  standard-formula shock in this library was read from a retrieved instrument**, so every such figure
  would still be **[std]**.
- **Contract boundary.** A Riester contract's future contributions are not unilaterally variable by
  the insurer, and the *Wechselrecht* is the policyholder's [R1] — but whether the Solvency II
  boundary extends to the whole future contribution stream **is still not determined** here. The
  Delegated Regulation itself was retrieved in the re-verification pass, but only its risk-margin
  articles were read; its contract-boundary articles were not, and no delib document states a figure
  from them. The model's posture is to project
  the full stream and publish it; a boundary-truncated view is obtained by truncating `result_cf()`.
- **The surplus regulations.** The MindZV puts an arithmetic floor under the transfer to the
  *Rückstellung für Beitragsrückerstattung* [REG-R18] [REG-R19] and § 153 VVG gives the individual
  entitlement and the *hälftige* participation in the *Bewertungsreserven* [REG-R24]. This model
  takes `decl_rate` as an **exogenous management action** and does not derive it from a
  distributable surplus; `frlib/products/assurance_vie_euro/` derives its credited rate from a
  statutory account, and the difference between the two treatments is a real difference between the
  two jurisdictions' surplus law, not a modelling shortcut.
- **IFRS 17.** A participating contract of this kind would be measured under the variable fee
  approach [REG-R55]; the same expected-cash-flow engine feeds it, and grouping, the CSM and the risk
  adjustment are out of scope.

---

## Key sensitivities and model risks

In rough order of leverage on a German Riester block.

1. **The declared *laufende Verzinsung*.** It is the largest single lever in the model and the least
   supported: it sets the account's growth, hence whether the *Garantielücke* is positive at all,
   hence the whole cost of the product's defining feature. Moving the `base` scenario from 2,30 % to
   the `low` scenario's 0,50 % is the difference between a guarantee that costs nothing and one that
   binds — model point 11 exists to show it. **No declared rate at any carrier was established**
   (gap 12).
2. **The charge basis, and the rate the Zulagen are charged at.** Every charge **level** is still
   **[std]**, but the question has narrowed. **Gap 14 is closed**: the Zulagen are charged, in the
   GDV model wording and at three carriers [S2] [S4] [S6] [S9]. What is now in doubt is the *rate*,
   and the one tariff in hand charges the Zulagen at **6,0 %** against **2,1 %** on the *Eigenbeitrag*
   [S4] where the model charges both at 4,0 %. On the low-income model points the Zulagen are the
   majority of the contribution, so the gap between 4,0 % and 6,0 % moves the account value on
   exactly the cells the product was designed for — and the gap between the composite's 2,5 %
   acquisition charge on a Zulagen-inclusive *Beitragssumme* and the observed 1,0 % on *Eigenbeiträge*
   alone moves it further. A calibration against [S4] is the highest-value next step in this file.
3. **The annuity basis and its generational structure.** A twenty-year deferral means the conversion
   happens on the mortality of 2044, the anchor's cohort of 1977 at 67. The trend of the annuitant
   table `dav2004r_proxy`, as much as its level, decides the annuity factor, and both are entirely
   **[std]** [REG-R49]: a round redraw of the table factory, not the DAV's values. The `rentenfaktor_margin` of
   30 % compounds the same uncertainty in the opposite direction.
4. **Which surplus components close the guarantee.** Counting the *Schlussüberschussanteil* and the
   *Bewertungsreserven* share toward the *Beitragsgarantie* is the provider-favourable reading and
   is unestablished (gap 9). Excluding them raises `garantieluecke_conv_pp()` by their whole amount
   on any cell where the guarantee binds.
5. **The absence of a *Beitragsfreistellung* decrement.** The dominant exit in the real book is
   represented as a per-model-point switch. A book projection built from these model points will
   therefore over-state future contributions and Zulagen unless the point weights carry the paid-up
   share — and **there is no official statistic for that share at all** (gap 2).
6. **The *Kleinbetragsrente* test — one known error left.** The threshold is **1,5 %** of the
   monthly *Bezugsgröße*, § 93 Abs. 3 Satz 2 Nr. 1 EStG [R15], 59,33 € since the acceptance of
   2026-11-09, where the model had used a 1 % figure. The test still belongs on the annuity
   **before** the elected lump sum, the GDV model wording excluding a commutation caused only by
   the *Teilkapitalauszahlung* [S2]; testing it after the lump sum makes the model commute **more**
   than the wording allows, as on model point 11, whose whole capital would buy 60,90 € a month.
   That error has not been changed here — see *Model-relevant contradictions* — and remains the
   largest single correction outstanding against the model.
7. **Holding the *Kleinbetragsrente* threshold flat in nominal terms.** The *Bezugsgröße* is reset
   annually; on a seventeen-year deferral a flat threshold **understates** the commutation rate, and
   the direction of the error is stated rather than hidden.
8. **This risk is retired: the *Leibrente* is paid monthly.** The annual grid paid a full year to a
   life that died in the payout year, overstating the annuity outgo by roughly `½ · q(x) · 12R` a
   year — small at 67 and growing with attained age. The monthly step pays one instalment at a time
   to whoever is alive that month, which removes it: 375,82 € of the anchor's payout phase and
   556,84 € of model point 12's. What remains **[std]** is *vorschüssig* against *nachschüssig*,
   worth about one month's interest on the annuity.
9. **This risk is retired. Gap 4 is closed.** Every statutory paragraph number in this file was
   checked against the canonical XML on 2026-08-30, with the instrument's *Stand* recorded at each
   entry in `sources.md`, and the two most consequential figures in the whole subsidy — the
   175 € / 185 € / 300 € Zulagen and the 4 % / 2 100 € / 60 € arithmetic — are read verbatim in
   §§ 84, 85, 86 and 10a EStG rather than corroborated at one remove [R6] [R9] [R10]. Three citations
   were **wrong** and are corrected: the 60th-year *Rentenbeginn* is AltZertG § 14 Abs. 2 and not
   § 1; the *Pfändungsschutz* is ZPO § 851 Abs. 1 and not EStG § 97; the *Effektivkosten* are
   AltvPIBV § 8 Nr. 3 and not the AltZertG, which never uses the word. What still requires a
   calibration pass before quantitative use is the **carrier** half: the charge levels, the declared
   rate and the *Rentenfaktor*, for which one tariff [S4] and one disclosed cost total [S9] now exist
   where none did.

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-riester_rente-r1
[R10]: #delib-riester_rente-r10
[R11]: #delib-riester_rente-r11
[R12]: #delib-riester_rente-r12
[R13]: #delib-riester_rente-r13
[R14]: #delib-riester_rente-r14
[R15]: #delib-riester_rente-r15
[R16]: #delib-riester_rente-r16
[R19]: #delib-riester_rente-r19
[R22]: #delib-riester_rente-r22
[R23]: #delib-riester_rente-r23
[R25]: #delib-riester_rente-r25
[R4]: #delib-riester_rente-r4
[R5]: #delib-riester_rente-r5
[R6]: #delib-riester_rente-r6
[R8]: #delib-riester_rente-r8
[R9]: #delib-riester_rente-r9
[REG-R14]: #delib-reg-r14
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R17]: #delib-reg-r17
[REG-R18]: #delib-reg-r18
[REG-R19]: #delib-reg-r19
[REG-R20]: #delib-reg-r20
[REG-R24]: #delib-reg-r24
[REG-R28]: #delib-reg-r28
[REG-R34]: #delib-reg-r34
[REG-R40]: #delib-reg-r40
[REG-R42]: #delib-reg-r42
[REG-R43]: #delib-reg-r43
[REG-R44]: #delib-reg-r44
[REG-R46]: #delib-reg-r46
[REG-R47]: #delib-reg-r47
[REG-R48]: #delib-reg-r48
[REG-R49]: #delib-reg-r49
[REG-R5]: #delib-reg-r5
[REG-R53]: #delib-reg-r53
[REG-R54]: #delib-reg-r54
[REG-R55]: #delib-reg-r55
[REG-R6]: #delib-reg-r6
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->
