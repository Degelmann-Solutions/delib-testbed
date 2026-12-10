# Technical Notes

**Status:** Draft, 2026-08-29; citations re-verified against the primary documents 2026-08-30.

**Scope note.** These notes specify a reference liability cash-flow projection model — model name
**`RLV_DE_S`**, **monthly** grid — for the standardized composite German *Risikolebensversicherung*
defined in `product-spec.md` (same directory). This is not any single insurer's product. [S#]/[R#]
tags refer to the source list in `sources.md` (numbering carried from
`_research/risikolebensversicherung.md`; frozen); [REG-R#] tags refer to the cross-product reference
library `references/regulatory-and-actuarial-references.md` (its own R-numbering). **[std]** marks
standardizations introduced for the reference implementation; [unverified] marks claims no search
corroborated. Parameter values are identical to those in `product-spec.md`. Cells names,
model-point columns and CSV headers are English `lower_snake_case`; German terms of art keep their
German form in prose.

**Retrieval conditions.** These notes were **drafted** with direct HTTP egress from the build
environment blocked and the session's `WebSearch` budget already exhausted, so nothing cited in them
had been opened and the text rested on the authoring model's own knowledge of German insurance law
and practice, with **inherited corroboration** from sibling delib research files as its only
second-hand evidence. **The citations have since been re-verified against the primary documents
(2026-08-30): 22 of the 40 entries in `sources.md` now read `Retrieved: yes` and 18 still read
`no`** — the statutes as canonical XML carrying each law's `Stand`, three AVB and two premium
specimens as PDFs, against a carrier sweep and a secondary literature that stayed shut. Where an
entry says `no`, **a delib citation is still a pointer, not a certificate**; and **every price,
charge, margin and behavioural level below is still [std]**, one direct writer's published model
case [S2] being a check on them and not an input.

**One vocabulary decision, made once and used throughout.** Three unrelated things are called
"netto" in this product, and confusing them is the classic implementation error [mechanic 4]:

| Term as used | Means | Name used here |
|---|---|---|
| *Nettoprämie* / *Nettobeitrag* (**actuarial**) | The risk premium from the mortality and interest bases, **before** expense loadings | `prem_net_level_pp`, symbol `Gn` |
| *Nettobeitrag* / *Zahlbeitrag* (**consumer**) | The premium billed = *Bruttobeitrag* less the *Beitragsverrechnung*. **The market's dominant usage** | `prem_paid_pp`, symbol `P` |
| *Nettotarif* / *Honorartarif* (**distribution**) | A commission-free tariff sold through fee-based advice | modelled as the `net_tariff` flag only: no acquisition loading, no *Zillmerung*, no commission (`is_net_tariff()`) |

**The bare word *Nettobeitrag* is never a parameter name in this library**, and `prem_net_pp` is on
the library's retired-names register.

---

## Model scope and conventions

- **Purpose.** Project **gross best-estimate liability cash flows, undiscounted** — the billed
  *Zahlbeitrag*, death claims, expenses and commission — for a single-policy model point on an
  expected (probability-weighted) basis. **Discounting, the *Deckungsrückstellung*, Solvency II
  technical provisions and the SCR are referenced, never specified** (see *Valuation and reserve
  pointers*). The one place a discount rate appears is inside the **pricing** equivalence that
  strikes the *Bruttobeitrag* and the *Beitragsverrechnungssatz*, and inside the first-order
  *Deckungskapital* published as a pricing diagnostic. **Neither discounts a published cash flow.**
- **Projection frequency.** **Monthly grid.** The *product* is annual — a level annual
  *Bruttobeitrag*, an annual *Überschussdeklaration*, an annual *Versicherungssumme* schedule
  [R5] [R6] — and every one of those stays on the anniversary; what the finer grid resolves is
  *timing*. It also removes the one approximation the annual grid had to declare: § 168 VVG makes
  the *Versicherungsperiode* follow the *Zahlweise*, so a monthly-paying contract is terminable
  monthly and its exits are **not** concentrated at anniversaries [R8] [REG-R28], and a fractionated
  *Zahlbeitrag* is collected in instalments rather than whole at the anniversary. Both are now
  expressed rather than booked at the anniversary and noted as a simplification.
- **The frame is 0-based, and `t` counts policy months from issue.** Month `t` runs from time `t` to
  time `t + 1`, and falls in the policy year at attained age `x(t) = issue_age + duration(t)`, where
  `duration_mth(t) = t` is the completed policy months and `duration(t) = t // 12` the completed
  policy years. **The first month is `t = 0`** and **the contractual policy year is
  `policy_year(t) = duration(t) + 1`** — the label the three schedule CSVs are keyed on, derived and
  never indexed by. A new-business model point opens at `t = 0`; **an in-force model point opens at
  `t = 12 · duration_init`**, `duration_init` being completed policy years, the model point's
  `duration_m_init // 12`, and therefore already a 0-based elapsed count, so that everything keyed to duration — the § 161 three-year window, the lapse
  table, the *Zillmerung* run-off — reads off one clock and needs no second. That is why the elapsed duration
  is a model-point column rather than a re-based issue age.
- **`proj_len()` is the number of projected policy months**, `12 · policy_term`, and it is the
  frame's **exclusive end**; `proj_len_y() = policy_term` is the *Versicherungsdauer* in whole years
  and is what every annual construction is written against. `result_cf()` is indexed by `t` from
  `12 · duration_init` to `proj_len() − 1` inclusive, contiguously, so the frame is
  `range(12·duration_init, proj_len())` and has `12·(policy_term − duration_init)` rows. This is lifelib's
  own convention, which delib adopts and asserts in `tests/test_model_conventions_de.py`.
  `result_cf_annual()` sums that frame into policy years and is the view the worked example below is
  stated on.
- **Two speeds, and which quantity runs at which.** `mort_rate(t)` and `lapse_rate(t)` are the
  **annual** rates of the policy year containing month `t` — the vectors this document tabulates —
  and `mort_rate_mth(t)` and `lapse_rate_mth(t)` are the monthly rates actually applied, each
  `1 − (1 − r)^(1/12)` **[std]**, so that twelve of them compound back to exactly the year's rate.
  That is what makes the in-force at every anniversary identical to the annual-step model's, and it
  is why the whole first-order equivalence — `G`, `Gn`, `v_d` and the *Deckungskapital* — is
  unchanged by the conversion.
- **Cover ends at attained age `issue_age + policy_term`**, and the last covered month is
  `t = proj_len() − 1`, the twelfth month of the policy year at attained age
  `issue_age + policy_term − 1`. The end age `term_end_age()` is **derived** from the term, so the
  two cannot disagree; the column `cover_end_age`, which a point may state, is read by no formula.
- **Timing conventions [std].** A *Zahlbeitrag* **instalment** on the *Zahlweise*'s own cycle at the
  **beginning** of month `t` — one month in twelve for an `annual` payer, every month for a
  `monthly` one; acquisition cost and initial commission at issue, i.e. in month `t = 0` of a
  new-business point and **never** on an in-force point, where they are sunk; a twelfth of the
  sum-related admin charge, the collection cost on the instalment actually collected, and the
  renewal commission on it, at the beginning of the month on the opening in-force; **death claims
  and the claim expense at the end** of the month of claim; lapses at the end of the month,
  **after** the death decrement; expiry at the end of the last month `t = proj_len() − 1`.
- **Age basis.** *Alter am Jahrestag* — the attained age at the policy anniversary. The age steps at
  `t = 12, 24, …` and **not** monthly: the monthly grid does not make the age basis finer, and every
  rate read at that age is flat across the policy year's twelve months. Germany has no counterpart
  to the French *différence de millésime*, where the rating age steps on 1 January irrespective of
  birth month; on a real-date implementation the offset here is at most a few months **[std]**.
- **No cash value in the model — and, in the market, a cash value that is nil or nominal.** § 169
  Abs. 1 VVG confines the surrender-value **duty on *Kündigung*** to a policy insuring a risk "bei dem
  der Eintritt der Verpflichtung des Versicherers gewiss ist", which a term assurance's is not, and
  that wording is now read rather than inferred [R2] [REG-R28]. **But it does not follow that no
  wording pays one, and the retrieved wordings show that two of three do**: the GDV model conditions
  and the Hannoversche AVB convert the contract into a *beitragsfreie Versicherung* on *Kündigung*
  and pay a *Rückkaufswert* under § 169, less a *Stornoabzug*, where the paid-up sum fails a minimum
  [S1] § 13 Abs. 8, [S4] § 13; Cosmos pays nothing [S3] § 15 Abs. 10. What is uniform is the size:
  the *Kostenverrechnung* leaves "keine oder nur geringe Mittel" [S1] § 14 Abs. 4, [S3] § 16 Abs. 4.
  The model therefore has **no account value, no `av_pp_at`, no surrender cells and no paid-up
  state**, and `claims(t, "LAPSE")` and `claims(t, "MATURITY")` are **0.00 at every `t`** — asserted
  by a published `check_no_cash_value()` rather than left to prose. **Read that check as pinning a
  best-estimate approximation of a nil-or-nominal amount, not as a statement that German term
  assurance cannot carry a surrender value.** The cash flow is right either way: a *Beitragsfreistellung*
  pays nothing at the time in any wording — it converts.
- **What is deliberately not modelled**, each stated so a reader does not go looking for it: the
  *Kriegsklausel* and the ABC clause, which are catastrophe-scenario provisions rather than
  best-estimate ones; the § 162 VVG forfeitures; the mental-illness exception to § 161; selective
  lapse and premium-shock lapse, which ship as switchable modules that are **off** in the base run;
  the *Summenzuwachs*, *verzinsliche Ansammlung* and *Todesfallbonus* surplus forms; every rider
  (UZV, BUZ, *Beitragsbefreiung*, *vorgezogene Todesfallleistung*, *Verlängerungs-* and
  *Umtauschoption*, *vorläufiger Versicherungsschutz*); and all taxation, which is documented in
  `product-spec.md` and computed nowhere.
- **Currency, sign and rounding.** EUR throughout. `net_cf(t)` is **income-positive** (premiums +,
  claims and expenses −), with the outgo-positive orientation published as
  `liability_cf(t) = −net_cf(t)`. Intermediate values at full precision; displayed cash flows to
  euro cents and `pols_if` to six decimals **[std]**. Totals are summed **at full precision and then
  rounded**, never summed from rounded cells.

### External inputs

Inputs are **external CSVs in the model folder's parent** — the `annuallife/TradLife_A` layout, not
`basiclife/BasicTerm_S`'s embedded IOSpec — read by an unparameterized `Data` Space so each file is
read **once per model** rather than once per model point. **Every file but the model point table
carries a per-row `provenance` column**, which is delib's second ruling and is machine-checked.

| File | Index columns | Value columns | Provenance |
|---|---|---|---|
| `model_point_table.csv` | `point_id` | the 220 other columns of the table below: the tariff's 20 other model-point attributes, the common columns of the schema and the 18 columns of the class the schema build added | **exempt** — a model point is a configuration, not an assumption |
| `param_tariff_type.csv` | `item` | `value`, `basis` (the scalar assumptions, among them the names of the two death tables) | per row |
| `benefit_schedule.csv` | `schedule_id`, `policy_year` | `benefit_factor` | per row |
| `nvg_schedule.csv` | `nvg_id`, `policy_year` | `sum_uplift` (cumulative multiplier on the sum insured) | per row |
| `lapse_table.csv` | `policy_year` | `lapse_rate` | per row |
| `prem_freq_table.csv` | `prem_freq` | `instalments`, `prem_freq_load` | per row |
| `generation_table.csv` | `tariff_generation` | `first_issue_year`, `last_issue_year`, `rechnungszins`: the tariff generations with the window of issue years and the *Rechnungszins* of each (decision of the owner, 2026-11-27; "The tariff generations"), read by no cell and not among the six | per row |

Six files, no orphans: the conventions suite asserts that every CSV beside the model backs a
filename Reference in `Data` and that the set read by a full sweep is exactly the set registered in
`tests/de_registry.py`. Scalar assumptions are **rows of `param_tariff_type.csv`**, read by `param`,
not References on `Projection` as in `TradLife_A`; their values and tags are the assumption tables below. The exception is
`rechnungszins`, a model-point column since phase 3. **No file of the product holds a death rate**: see *Mortality*.

---

## Model point attributes

| Attribute | Type | Meaning | Exercised by |
|---|---|---|---|
| `point_id` | int | Row key; `Projection` is parameterized by it | all |
| `policy_id` | str | Human-readable policy reference | all |
| `issue_age` | int | *Eintrittsalter* of the first *versicherte Person* | all |
| `sex` | enum {M, F} | Sex of the first life. **Decrement only — must never enter pricing** [R13] [REG-R34] | 1 vs 2 |
| `smoker` | enum {N, R} | *Nichtraucher* / *Raucher* of the first life; selects its death table; the largest rating split after age | 1 vs 3 |
| `sum_assured` | float EUR | Initial *Versicherungssumme*, `S0` | all |
| `policy_term_m` | int | *Versicherungsdauer* in **months**. The model counts the term in whole years, `policy_term = policy_term_m // 12`, which equals `proj_len_y()`, and `proj_len() = 12 × it`; a value that is no multiple of 12 is accepted and computed as its whole years | all |
| `prem_term_m` | int | *Beitragszahlungsdauer* in **months**, `≤ policy_term_m`. The model counts the term in whole years, `prem_term = prem_term_m // 12`, at least 1 and at most `policy_term`; a value that is no multiple of 12 is accepted and computed as its whole years | 6 (144 < 240) |
| `prem_form` | enum {regular, single} | Level *Bruttobeitrag* over `prem_term`, or a single *Einmalbeitrag* at issue | 7 |
| `prem_freq` | enum {annual, half_yearly, quarterly, monthly} | *Zahlweise*; drives the *Ratenzahlungszuschlag* | 4, 5, 6, 10 |
| `benefit_schedule_id` | str | Key into `benefit_schedule.csv`: `konstant`, `linear_fallend`, `annuitaet_fallend_3pct`. `linear_fallend` is computed from the term, `(n − policy_year + 1)/n`, and its rows are not read; the other two are read from their rows | 4, 5 |
| `nvg_schedule_id` | str | Key into `nvg_schedule.csv`: `keine`, `nvg_zwei_erhoehungen` | 9 |
| `surplus_use` | enum {beitragsverrechnung, none, todesfallbonus} | Participating with *Beitragsverrechnung*, the § 153-excluded non-participating tariff [R5], or participating with a *Todesfallbonus* (see "The Todesfallbonus") | 12 |
| `lives` | int {1, 2} | Single life, or *verbundene Leben* paying on the **first** death | 10 |
| `issue_age2` | int | *Eintrittsalter* of the second life; `0` where `lives = 1` | 10 |
| `smoker2` | enum {N, R, -} | Smoker status of the second life; `-` where `lives = 1` | 10 |
| `rating_factor` | float | *Risikozuschlag*: a multiplier on the **mortality basis**, both orders. 1.00 standard | 11 |
| `duration_m_init` | int | Completed policy **months** at the valuation date; `0` for new business. The model counts the elapsed duration in whole years, `duration_init = duration_m_init // 12`; a value that is no multiple of 12 is accepted and computed as its completed years | 8 |
| `rechnungszins` | float | *Rechnungszins* of the contract, fixed at conclusion for the whole term (DeckRV § 2 Abs. 2); 1,00 % on every shipped point, the DeckRV *Höchstzinssatz* adopted as the rate; a retrieved carrier prices its term tariff at 0,25 % instead [R10] [REG-R14] [REG-R15] [S3]; used only in the premium equivalence and the first-order reserve | all |
| `pols_if_init` | float | Policy count the model point stands for, the opening value of `pols_if`; 1.0 on every shipped point, a per-policy projection. A model-point column since phase 3, where the count was the literal 1.0 | all |
| `issue_date` | date | Reporting only; the model runs on integer durations | none |
| `tariff_id` | enum {risiko_konstant, risiko_linear, risiko_tilgungsplan, risiko_jaehrlich, risiko_brg, restschuld} | The tariff within the product class. Neutral value `risiko_konstant` on every point | none |
| `tariff_generation` | enum {1942, 1967, 1987, 1994, 2000, 2002, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2012, 2013, 2014, 2015, 2017, 2018, 2022, 2025} | The tariff generation, a feature of its own and not derived from the year of issue by the model; no formula reads it except the keyed access of the death tables for the generations `1987` to `2007` (`param_table_keys.csv`, see *Mortality*). Neutral value `2025` of the schema. On the shipped points it is the generation of `generation_table.csv` whose window of issue years holds the point's `issue_year` (decision of the owner, 2026-11-27, "The tariff generations" below): `2025` on every other point, `2013` on points 8 and 22 (issue 2014); a schema point carries it from the point it descends from | none |
| `tariff_tier` | enum {einzel, kollektiv} | Individual or group tariff. Neutral value `einzel` on every point | none |
| `tariff_line` | enum {standard, basis, komfort, premium} | The line of the tariff, from basic to premium cover. Neutral value `standard` on every point | none |
| `layer` | enum {private, basis, riester, direct, reinsured} | The layer of old-age provision the contract belongs to. Neutral value `private` on every point | none |
| `pension_commitment` | enum {none, bolz, bzml} | The form of the occupational pension commitment behind a direct insurance. Neutral value `none` on every point | none |
| `net_tariff` | int, 0 to 1 | 1 for a tariff without acquisition commission, 0 otherwise. Neutral value `0` on every point. Read by `is_net_tariff()`; a net tariff has no acquisition loading, no *Zillmerung* and no commission of either kind, whatever its sales channel (section "Expenses and commission") | none |
| `sales_channel` | enum {standard, makler, direkt} | The sales channel. Neutral value `standard` on every point | none |
| `collective_id` | enum {none, rahmen_a, rahmen_b} | Key of the group agreement the contract stands under. Neutral value `none` on every point | none |
| `surplus_group` | enum {standard, gruppe_a, gruppe_b} | Key of the surplus group of the contract. Neutral value `standard` on every point | none |
| `special_terms_id` | enum {none, sonder_a, sonder_b} | Key of special terms agreed for the contract. Neutral value `none` on every point | none |
| `benefit_exclusion_id` | enum {none, ausschluss_a, ausschluss_b} | Key of an agreed exclusion of benefits. Neutral value `none` on every point | none |
| `contract_id` | str | The contract the slice belongs to; the policy reference where the contract has one slice. Here the point's `policy_id` | all, derived |
| `slice_no` | int ≥ 1 | Number of the slice within the contract, from 1. Neutral value `1` on every point | none |
| `slice_kind` | enum {stamm, dynamik, zuzahlung, nachversicherung, beitragserhoehung, uebertragung, versorgungsausgleich, zulage, verlaengerung, verrentung, entnahme_ausgleich, auffuellung, bonus} | What gave rise to the slice. Neutral value `stamm` on every point | none |
| `increment_basis` | enum {inception, current} | Whether an increase is priced on the basis at inception or on the current one. Neutral value `inception` on every point | none |
| `host_policy_id` | str, or `-` for empty | The policy a rider contract is attached to. Neutral value `-` on every point | none |
| `coinsurance_share` | number, above 0 to 1 | The share of the contract this carrier holds in a coinsurance. Neutral value `1.0` on every point | none |
| `issue_year` | int ≥ 0 | Calendar year of issue. Here the year of the point's `issue_date` | all, derived |
| `issue_month` | int, 1 to 12 | Calendar month of issue. Neutral value `1` on every point | none |
| `birth_year` | int ≥ 0 | Calendar year of birth of the insured life. Here `issue_year − issue_age` | all, derived |
| `birth_month` | int, 1 to 12 | Calendar month of birth of the insured life. Neutral value `1` on every point | none |
| `main_due_month` | int, 1 to 12 | Calendar month of the main premium due date. Neutral value `1` on every point | none |
| `contract_date_offset_m` | int | Months between the technical start and the contract date. Neutral value `0` on every point | none |
| `tax_start_year` | int ≥ 0 | Calendar year the contract counts from for tax purposes. Here the point's `issue_year` | all, derived |
| `birth_year2` | int ≥ 0 | Calendar year of birth of the second life. Neutral value `0` on every point | none |
| `birth_month2` | int, 1 to 12 | Calendar month of birth of the second life. Neutral value `1` on every point | none |
| `sex2` | enum {M, F} | Sex of the second life. Here the point's `sex` | all, derived |
| `joint_form` | enum {first, last, survivor} | How two lives are joined: benefit on the first death, on the last death or to the survivor. Neutral value `first` on every point | none |
| `life2_alive_init` | int, 0 to 1 | 1 while the second life is alive at the valuation date, 0 otherwise. Neutral value `1` on every point | none |
| `occupation_class` | enum {standard, BG1, BG2, BG3, BG4, BG5} | Key of the occupation class. Neutral value `standard` on every point | none |
| `prem_gross_level_pp` | number ≥ 0 | The agreed level premium of a year per policy. `0.0` on every point: the *Bruttobeitrag* follows from the benefit by the equivalence. A point that states a premium is computed on it, `prem_gross_level_pp()` returning it | none |
| `prem_current_pp` | number ≥ 0 | The premium of a year as currently paid; 0 for the premium the model derives. Neutral value `0.0` on every point | none |
| `prem_employer_share` | number, 0 to 1 | The share of the premiums the employer has financed. Neutral value `0.0` on every point | none |
| `premium_pattern_id` | enum {level, steigend_a, fallend_a} | Key of the premium pattern over the term. Neutral value `level` on every point | none |
| `int_step_id` | enum {none, treppe_a, treppe_b} | Key of a stepped technical interest rate. Neutral value `none` on every point | none |
| `payout_plan_id` | enum {none, plan_a, plan_b} | Key of a plan of part payments by date and share. Neutral value `none` on every point | none |
| `benefit_scale_id` | enum {none, all_or_nothing, delib_std, bahr} | Key of the scale that gives the share of the benefit by degree. Neutral value `none` on every point | none |
| `death_benefit_form` | enum {sum, premium_refund} | The form of the death benefit before the annuity starts. Neutral value `sum` on every point | none |
| `risk_rider_sum` | number ≥ 0 | The sum insured of a term rider. Neutral value `0.0` on every point | none |
| `rating_add_permille` | number ≥ 0 | Additive extra mortality of the first life, in per mille a year, added after `rating_factor` and capped at 1 in both orders (`mort_rate_tariff(t)` and `mort_rate(t)`, see *The two-order split*). The second life is untouched. Neutral value `0.0` on every point, where nothing changes and no error is raised | none |
| `rating_age_shift` | int | Age shift in years for a substandard risk: the first life's mortality tables are read at `x(t) + rating_age_shift` in both orders, held within the table's ages (see *The age shift of a substandard risk*). The contract's own age, term and end age do not move, and the second life is untouched. Neutral value `0` on every point, where nothing changes and no error is raised | none |
| `rating_end_m` | int ≥ 0 | Last policy month of the first life's temporary rating; 0 for never ending. From the next month the factor `rating_factor` is 1, `rating_add_permille` and `rating_age_shift` are 0, in the second-order projection and in the first-order reserve; the premium and the declared-surplus basis keep the rating (see *The temporary rating*). Neutral value `0` on every point, where nothing changes and no error is raised | 11 |
| `rating_kind` | enum {none, medical, occupation, both, unknown} | The reason for the rating. Neutral value `none` on every point | none |
| `accident_rider_sum` | number ≥ 0 | The sum insured of an accidental death rider. Neutral value `0.0` on every point | none |
| `di_waiver` | int, 0 to 1 | 1 where a waiver of premium on disability is insured, 0 otherwise. Neutral value `0` on every point | none |
| `di_rider_annuity` | number ≥ 0 | The annual annuity of a disability rider. Neutral value `0.0` on every point | none |
| `ci_share` | number, 0 to 1 | The share of the sum paid early on a critical illness. Neutral value `0.0` on every point | none |
| `care_rider_annuity` | number ≥ 0 | The annual annuity of a long-term care rider. Neutral value `0.0` on every point | none |
| `survivor_rider_annuity` | number ≥ 0 | The annual annuity of a survivors' rider. Neutral value `0.0` on every point | none |
| `surplus_use_next` | enum {beitragsverrechnung, none, todesfallbonus, bonus, ansammlung}, or `-` for empty | The use of surplus from the switch month on. Neutral value `-` on every point | none |
| `surplus_switch_m` | int ≥ 0 | Policy month from which the use of surplus changes; 0 for never. Neutral value `0` on every point | none |
| `surplus_use_payout` | enum {none} | How the surplus is used while a benefit is paid. Neutral value `none` on every point | none |
| `av_sur_pp_init` | number ≥ 0 | The accumulated surplus balance per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_si_init` | number ≥ 0 | The bonus sum already allotted at the valuation date. Neutral value `0.0` on every point | none |
| `term_bonus_pp_init` | number ≥ 0 | The terminal bonus entitlement per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_res_pp_init` | number ≥ 0 | The reserve of the bonus per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_annuity_pp_init` | number ≥ 0 | The annual bonus annuity already allotted to a deferred annuity. Neutral value `0.0` on every point | none |
| `risk_bonus_pct` | number ≥ 0 | The bonus on the risk benefit. Read where `surplus_use = todesfallbonus`, as a **share of the sum insured, not a percentage**: 0.5 is 50 % (decision of the owner, 2026-12-08, although the catalogue says "in per cent"). Neutral value `0.0` on every point | none |
| `bwr_key_init` | number ≥ 0 | The key by which valuation reserves are allotted, at the valuation date. Neutral value `0.0` on every point | none |
| `sockel_pp_init` | number ≥ 0 | The base amount of the participation in the valuation reserves per policy at the valuation date, set against the allotment. Neutral value `0.0` on every point | none |
| `prem_status` | enum {paying, complete, paid_up, deferred, paused, arrears, waiver} | The premium side of the contract's status, read by the core's `prem_status_mth`, the state of a month, which `prem_due` asks through `prem_flows` (`docs/core.md`, "The status and the phases"). Here `paying`, and `complete` on the point with `prem_form = single` | all, derived |
| `claim_status` | enum {none} | The benefit side of the contract's status, the phases included. Neutral value `none` on every point | none |
| `av_pp_init` | number ≥ 0 | The account value or reserve per policy at the valuation date. Neutral value `0.0` on every point | none |
| `res_tariff_pp_init` | number | The reserve on the tariff basis per policy at the valuation date; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `res_claim_pp_init` | number ≥ 0 | The reserve of a benefit in payment per policy; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `prem_cum_pp_init` | number ≥ 0 | The premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `topup_cum_pp_init` | number ≥ 0 | The top-ups paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `prem_rider_cum_pp_init` | number ≥ 0 | The rider premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `wd_cum_pp_init` | number ≥ 0 | The withdrawals taken per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_si_init` | number ≥ 0 | The paid-up sum insured per policy at the valuation date. Where `prem_status` is `paid_up` at the valuation date and this is above 0, it is the paid-up sum `pup_sum_pp()` of the contract (see "The paid-up contract"). Neutral value `0.0` on every point; the shipped point 20 is `paying`, so it is read by no formula there | none |
| `paid_up_annuity_pp_init` | number ≥ 0 | The paid-up annual annuity at the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_m_init` | int ≥ 0 | Months since the contract was made paid-up. Neutral value `0` on every point | none |
| `reinstate_count_init` | int ≥ 0 | Number of reinstatements up to the valuation date. Neutral value `0` on every point | none |
| `arrears_pp_init` | number ≥ 0 | The premium arrears per policy at the valuation date. Neutral value `0.0` on every point | none |
| `deferred_prem_pp_init` | number ≥ 0 | The deferred premiums per policy still owed at the valuation date. Neutral value `0.0` on every point | none |
| `deferral_m_left` | int ≥ 0 | Months the premium deferral still runs. Neutral value `0` on every point | none |
| `deferral_interest` | int, 0 to 1 | 1 where deferred premiums bear interest, 0 otherwise. Neutral value `0` on every point | none |
| `deferral_instalments_left` | int ≥ 0 | Months of repayment of deferred premiums still to come. Neutral value `0` on every point | none |
| `pause_m_left` | int ≥ 0 | Months the premium pause still runs. Neutral value `0` on every point | none |
| `pause_m_used_init` | int ≥ 0 | Months of premium pause already used. Neutral value `0` on every point | none |
| `pause_effect` | enum {benefit, term, reserve, fund, premium, guarantee_new_basis, guarantee_unchanged} | What a premium pause reduces or changes. Neutral value `benefit` on every point | `benefit` and `reserve` in a pause: `pause_effect()`, see "The premium pause that lowers the benefit"; `premium` in a pause: the instalments are repaid after it, see "The premium pause that is repaid" |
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
| `manual_adj_pp_init` | number | A manual adjustment of the opening value per policy. Neutral value `0.0` on every point | none |
| `pup_m` | int ≥ 0 | The first paid-up policy month, counted from 1; 0 for never. Neutral value `0` on every point | none |
| `bfz_share` | number, 0 to 1 | The share of the contract made paid-up. Neutral value `1.0` on every point | none |
| `reinstate_m` | int ≥ 0 | Policy month of the reinstatement; 0 for never. Neutral value `0` on every point | none |
| `dyn_rate` | number ≥ 0 | The annual rate of the agreed indexation of the premium. Neutral value `0.0` on every point | none |
| `dyn_end_m` | int ≥ 0 | Last policy month with indexation; 0 for never ending. Neutral value `0` on every point | none |
| `dyn_form` | enum {premium, benefit} | Whether the indexation is set on the premium or on the benefit. Neutral value `premium` on every point | none |
| `dyn_step_form` | enum {annual, triennial} | The rhythm of the indexation steps. Neutral value `annual` on every point | none |
| `topup_m` | int ≥ 0 | Policy month of the top-up, counted from 1; 0 for never. Neutral value `0` on every point | none |
| `topup_amount` | number ≥ 0 | The amount of the top-up. Neutral value `0.0` on every point | none |
| `topup_effect` | enum {term, benefit, fund, new_slice, prem_buyout, guarantee_new_basis, guarantee_unchanged} | What the top-up raises or changes. Neutral value `benefit` on every point | none |
| `nv_m` | int ≥ 0 | Policy month of the guaranteed insurability increase; 0 for never. Neutral value `0` on every point | the guaranteed insurability increase, see *The guaranteed insurability increase* |
| `nv_sum` | number ≥ 0 | The sum or annual annuity of the increase. Neutral value `0.0` on every point | the guaranteed insurability increase, see *The guaranteed insurability increase* |
| `nv_end_age` | int ≥ 0 | Age at which the guaranteed insurability ends. Neutral value `0` on every point | none |
| `wd_m` | int ≥ 0 | Policy month of the withdrawal, counted from 1; 0 for never. Neutral value `0` on every point | none |
| `wd_amount` | number ≥ 0 | The amount of the withdrawal. Neutral value `0.0` on every point | none |
| `call_from_m` | int ≥ 0 | Policy month from which the benefit may be called; 0 for never. Neutral value `0` on every point | none |
| `extend_term_m` | int ≥ 0 | Months by which the term is extended. Neutral value `0` on every point | none |
| `extend_m` | int ≥ 0 | Policy month from which the extension holds; 0 for never. Neutral value `0` on every point | none |
| `annuitize_share` | number, 0 to 1 | The share of the capital taken as an annuity. Neutral value `0.0` on every point | none |
| `change_m` | int ≥ 0 | Policy month of an agreed change of the contract; 0 for never. Neutral value `0` on every point | the change of the premium frequency, see *The change of the premium frequency* |
| `prem_freq_next` | enum {annual, half_yearly, quarterly, monthly}, or `-` for empty | The premium payment frequency from the change month on. Neutral value `-` on every point | the change of the premium frequency, see *The change of the premium frequency* |
| `prem_adj_m` | int ≥ 0 | Policy month of a premium adjustment; 0 for never. Neutral value `0` on every point | the premium adjustment, see *The premium adjustment* |
| `prem_adj_factor` | number > 0 | The factor of the premium adjustment. Neutral value `1.0` on every point | the premium adjustment, see *The premium adjustment* |
| `transfer_in_m` | int ≥ 0 | Policy month of a transfer in from another provider; 0 for never. Neutral value `0` on every point | none |
| `transfer_in_amount` | number ≥ 0 | The amount transferred in. Neutral value `0.0` on every point | none |
| `transfer_out_m` | int ≥ 0 | Policy month of a transfer out to another provider; 0 for never. Neutral value `0` on every point | none |
| `transfer_allowed` | int, 0 to 1 | 1 where a transfer to another provider is allowed, 0 otherwise. Neutral value `1` on every point | none |
| `va_m` | int ≥ 0 | Policy month of a pension-rights split on divorce; 0 for never. Neutral value `0` on every point | none |
| `va_share` | number, 0 to 1 | The share split off. Neutral value `0.0` on every point | none |
| `va_origin` | int, 0 to 1 | 1 where the contract arose from a pension-rights split, 0 otherwise. Neutral value `0` on every point | none |
| `collective_exit_m` | int ≥ 0 | Policy month in which the contract leaves its group agreement; 0 for never. Neutral value `0` on every point | none |
| `ret_age` | int ≥ 0 | The age at which the annuity starts, in years; 0 where the class has none. Neutral value `0` on every point | none |
| `deferment_period_m` | int ≥ 0 | The agreed deferment period in months; 0 for none or not used. Neutral value `0` on every point | none |
| `ret_month` | int, 1 to 12 | Calendar month in which the annuity starts. Neutral value `1` on every point | none |
| `ret_age_earliest` | int ≥ 0 | The earliest age at which the annuity may start; 0 for the agreed age. Neutral value `0` on every point | none |
| `ret_age_latest` | int ≥ 0 | The latest age at which the annuity may start; 0 for the agreed age. Neutral value `0` on every point | none |
| `ret_shift_m` | int | Whole months by which the start of the annuity is moved; negative for earlier. Neutral value `0` on every point | none |
| `rf_guar_pp` | number ≥ 0 | The guaranteed annuity factor, euros of monthly annuity per 10,000 euros of capital; 0 for the factor of the tariff or table. Neutral value `0.0` on every point | none |
| `rf_guar_share` | number, 0 to 1 | The share of the annuity factor that is guaranteed. Neutral value `1.0` on every point | none |
| `rf_form` | enum {guar_max, guar_only, current_min_annuity, current_only, at_start_min, share_of_current} | How the guaranteed and the current annuity factor combine. Neutral value `guar_max` on every point | none |
| `rf_int` | number ≥ 0 | The interest rate of the annuity factor; 0 for the technical interest rate. Neutral value `0.0` on every point | none |
| `rf_clause` | enum {fixed, trustee} | Whether the annuity factor is fixed or may be changed with a trustee. Neutral value `fixed` on every point | none |
| `rf_reduced` | int, 0 to 1 | 1 where the annuity factor has been reduced, 0 otherwise. Neutral value `0` on every point | none |
| `annuity_guar_pp` | number ≥ 0 | The guaranteed annual annuity at the agreed start; 0 for the annuity from the factor. Neutral value `0.0` on every point | none |
| `guarantee_period_m` | int ≥ 0 | The guarantee period of the annuity in months. Neutral value `0` on every point | none |
| `guarantee_period_m_next` | int ≥ 0 | The guarantee period after an agreed change; 0 for unchanged. Neutral value `0` on every point | none |
| `annuity_death_form` | enum {none, guarantee_period, premium_refund_less_annuity, capital_less_annuity, partial, lump_sum, multiple, fund_linked_db} | The form of the benefit on death while the annuity is paid. Neutral value `none` on every point | none |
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
| `cover_end_age` | int ≥ 0 | The age at which the cover ends; 0 for lifelong or not used. Neutral value `0` on every point; read by no formula, the cover ends with `policy_term_m`, and the cell of the derived end age is `term_end_age()` | none |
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
| `sum_current_init` | number ≥ 0 | The sum insured at the valuation date; 0 for the sum from the initial sum and the schedule. Neutral value `0.0` on every point | none |
| `loan_rate_agreed` | number ≥ 0 | The agreed interest rate of the loan the sum insured follows. Neutral value `0.0` on every point | none |
| `loan_repay_rate` | number ≥ 0 | The agreed rate of repayment of that loan. Above 0 the sum follows the loan's repayment plan, `loan_plan_factor`, in place of the table (see *The sum on its plan*). Neutral value `0.0` on every point | none |
| `repay_free_m` | int, 0 to 60 | Months without repayment at the start of the loan. Neutral value `0` on every point | none |
| `schedule_change_m` | int ≥ 0 | Policy month of a change of the repayment plan the sum follows; 0 for never. Neutral value `0` on every point | none |
| `smoker_next` | enum {-, N, R, N10, NN}, or `-` for empty | Smoker status from the change month on; `-` for no change. Neutral value `-` on every point | none |
| `smoker_change_m` | int ≥ 0 | Policy month of the change of the smoker status; 0 for never. Neutral value `0` on every point | none |
| `occupation_next` | enum {standard, BG1, BG2, BG3, BG4, BG5}, or `-` for empty | Key of the occupation class after a change; `-` for no change. Neutral value `-` on every point | none |
| `convert_m` | int ≥ 0 | Policy month of the exchange into a capital-forming insurance; 0 for never. Neutral value `0` on every point | the exchange, see *The exchange into a capital-forming insurance* |
| `suicide_clock_start_m` | int ≥ 0 | Policy month from which the waiting period for suicide counts; 0 for the start of the contract. Neutral value `0` on every point | none |
| `adv_benefit_count_init` | int ≥ 0 | The number of advance benefits paid up to the valuation date. Neutral value `0` on every point | none |
| `adv_benefit_paid_init` | number ≥ 0 | The amount of advance benefits paid up to the valuation date. Neutral value `0.0` on every point | none |
| `terminal_adv` | int, 0 to 1 | 1 where the sum is advanced on a terminal illness, 0 otherwise. Neutral value `0` on every point | none |
| `temp_uplift_share` | number, 0 to 1 | A temporary uplift of the sum insured as a share of the sum. Neutral value `0.0` on every point | none |
| `temp_uplift_m_left` | int ≥ 0 | Months the temporary uplift still runs; 0 for none. Neutral value `0` on every point | none |
| `care_bonus_share` | number, 0 to 1 | A one-off payment on long-term care as a share of the sum. Neutral value `0.0` on every point | none |
| `survivor_option` | int, 0 to 1 | 1 where the surviving life has the right to a follow-up insurance, 0 otherwise. Neutral value `0` on every point | none |
| `mort_table_id` | enum {tafel_a, tafel_b}, or `-` for empty | Key of the mortality table; `-` for the table of the tariff generation. Neutral value `-` on every point | none |

The rows after the tariff's own columns are the common columns of the schema of the model points (`docs/vorbau.md`; `docs/core.md`, "The schema of the model points"): each of the ten model point tables carries them, the core checks every value against the schema when the table is read, and no formula reads them yet. A row gives the allowed range and the neutral value every shipped point carries, or how the value is derived for the point. The tariff's own columns above them are described in the same form in `schema_columns.csv` of this folder, and the table carries exactly the columns the two descriptions name. The last eighteen rows are the columns of the class that the schema build added beside the tariff's own: each stands at the end of `model_point_table.csv` with its neutral value on every point, is described in `schema_columns.csv` of this folder, is checked on reading and is read by no formula yet. `duration_init`, `policy_term` and `prem_term`, where these notes name them, are no columns: they are the cells that give the columns `duration_m_init`, `policy_term_m` and `prem_term_m` in the whole years the formulas count in (their rows above).

Four of these are worth a sentence each. **`sex` is carried and must not be priced on**: art. 5(2)
of the Gender Directive was struck down with effect from 21 December 2012 [R13] [REG-R34], while the
underlying DAV 2008 T tables remain sex-distinct [R12] [REG-R48]. The model resolves the tension the
only way § 138 VAG allows — **the tariff blends the two tables 65/35 (60 % men plus five points of safety margin) and the projection uses the
policy's own sex** [R11] [REG-R8] — so the unisex cross-subsidy appears in the cash flows rather
than in the price. For the generations `1987` to `2012`, concluded before the switch, the
first-order tariff rate is the table of the life's own sex as well (`mort_tariff_unisex` = 0, a
row of `param_keyed.csv` per generation, decision of the owner, 2026-11-30). **`rating_factor` scales the mortality basis, not the price**: an impaired life
pays more *and* is expected to claim more, so the *Zahl/Brutto* ratio is nearly invariant to it; the
alternative reading, in which the loading is pure price and falls through to surplus, is pitfall 17.
**`duration_init` is the only thing that moves where the frame starts**, and it is what makes the § 161
window, the lapse table and the acquisition-cost switch all read off one clock.
**`smoker` and `smoker2` select a death table**, each life its own, and are no factor on one.

### Model points shipped

Fourteen of the tariff, and the ten schema points behind them; the fourteen cover both premium forms, all four payment frequencies, all three benefit schedules, an
in-force point, three options and three boundary cases. **Model point 1 is the worked example's
anchor cell.**

| # | Configuration | What it exercises |
|---|---|---|
| 1 | 35 M N, 300 000 € `konstant`, 25/25 y, `regular`, `annual`, participating | **The anchor.** The representative composite |
| 2 | As 1 but `sex = F` | The unisex cross-subsidy: identical tariff, different projected claims |
| 3 | As 1 but `smoker = R` | The smoker split; the derived premium ratio against point 1 |
| 4 | 40 M N, 250 000 € `linear_fallend`, 20/20 y, `monthly` | Falling sum; the 5 % *Ratenzahlungszuschlag* |
| 5 | 33 F N, 400 000 € `annuitaet_fallend_3pct`, 30/30 y, `quarterly` | *Darlehensabsicherung* schedule; the 3 % loading |
| 6 | 45 M N, 200 000 € `konstant`, 20/**12** y, `half_yearly` | *Abgekürzte Beitragszahlungsdauer*; the largest *Deckungskapital*; the 2 % loading |
| 7 | 50 M N, 100 000 € `konstant`, 10/**1** y, `single`, `annual` | The second premium form; the equivalence at its boundary |
| 8 | 30 F N, 150 000 € `konstant`, 30/30 y, `duration_m_init = 144` | **In force.** The frame opens at `t = 144`; past the § 161 window and the elevated lapse durations |
| 9 | 32 M N, 200 000 € `konstant`, 28/28 y, `nvg_zwei_erhoehungen` | *Nachversicherungsgarantie*; the § 161 clock restarting per increment |
| 10 | 38 M N + 36 F N, 300 000 € `konstant`, 22/22 y, `monthly`, `lives = 2` | *Verbundene Leben*; the first-death rate |
| 11 | 42 M R, 250 000 € `konstant`, 18/18 y, `rating_factor = 1.75` | *Risikozuschlag* on an impaired smoker |
| 12 | 36 F N, 300 000 € `konstant`, 25/25 y, `surplus_use = none` | The § 153-excluded tariff: `prem_rebate_inst_pp ≡ 0`, billed = guaranteed |
| 13 | 60 M N, 50 000 € `konstant`, 5/5 y | **Boundary.** Oldest entry, shortest term; the § 161 window covers three of five years |
| 14 | 18 M N, 100 000 € `konstant`, 40/40 y | **Boundary.** Youngest entry, longest term; cumulative lapse at its largest |
| 15 | as 1 with `policy_id` = `RLV-000015`, `tariff_id` = `risiko_linear`, `tariff_tier` = `kollektiv`, `tariff_line` = `komfort`, `layer` = `direct`, `pension_commitment` = `bolz`, `net_tariff` = `1`, `sales_channel` = `makler`, `collective_id` = `rahmen_a`, `surplus_group` = `gruppe_a`, `special_terms_id` = `sonder_a`, `benefit_exclusion_id` = `ausschluss_a` | **Schema point: keys.** Its `tariff_generation` is the generation of its *Beginnjahr*, as on the point it descends from (it carried `2017` until 2026-11-27). Descends from point 1 and is still computed as point 1: no formula reads the columns it sets |
| 16 | as 2 with `policy_id` = `RLV-000016`, `contract_id` = `RLV-000002`, `slice_no` = `2`, `slice_kind` = `dynamik`, `increment_basis` = `current`, `host_policy_id` = `RLV-000002`, `coinsurance_share` = `0.5` | **Schema point: contract and slices.** Descends from point 2 and is still computed as point 2: no formula reads the columns it sets |
| 17 | as 3 with `policy_id` = `RLV-000017`, `issue_month` = `7`, `birth_year` = `1990`, `birth_month` = `9`, `main_due_month` = `7`, `contract_date_offset_m` = `6`, `tax_start_year` = `2025`, `birth_year2` = `1985`, `birth_month2` = `3`, `sex2` = `F`, `joint_form` = `last`, `life2_alive_init` = `0`, `occupation_class` = `BG2` | **Schema point: persons, ages and dates.** Descends from point 3 and is still computed as point 3: no formula reads the columns it sets |
| 18 | as 4 with `policy_id` = `RLV-000018`, `prem_current_pp` = `1260.0`, `prem_employer_share` = `0.5`, `premium_pattern_id` = `steigend_a`, `int_step_id` = `treppe_a`, `payout_plan_id` = `plan_a`, `benefit_scale_id` = `delib_std`, `death_benefit_form` = `premium_refund`, `risk_rider_sum` = `10000.0`, `rating_add_permille` = `2.5`, `rating_age_shift` = `3`, `rating_end_m` = `60`, `rating_kind` = `medical`, `accident_rider_sum` = `20000.0`, `di_waiver` = `1`, `di_rider_annuity` = `6000.0`, `ci_share` = `0.5`, `care_rider_annuity` = `3000.0`, `survivor_rider_annuity` = `2400.0` | **Schema point: benefit and premium.** Descends from point 4 and is still computed as point 4: no formula reads the columns it sets |
| 19 | as 5 with `policy_id` = `RLV-000019`, `surplus_use_next` = `beitragsverrechnung`, `surplus_switch_m` = `61`, `av_sur_pp_init` = `350.0`, `bonus_si_init` = `800.0`, `term_bonus_pp_init` = `120.0`, `bonus_res_pp_init` = `400.0`, `bonus_annuity_pp_init` = `60.0`, `risk_bonus_pct` = `0.25`, `bwr_key_init` = `150.0`, `sockel_pp_init` = `200.0` | **Schema point: surplus.** Descends from point 5 and is still computed as point 5: no formula reads the columns it sets |
| 20 | as 6 with `policy_id` = `RLV-000020`, `av_pp_init` = `5000.0`, `res_tariff_pp_init` = `4200.0`, `res_claim_pp_init` = `900.0`, `prem_cum_pp_init` = `6000.0`, `topup_cum_pp_init` = `1000.0`, `prem_rider_cum_pp_init` = `300.0`, `wd_cum_pp_init` = `500.0`, `paid_up_si_init` = `15000.0`, `paid_up_annuity_pp_init` = `480.0`, `paid_up_m_init` = `12`, `reinstate_count_init` = `1`, `arrears_pp_init` = `100.0`, `deferred_prem_pp_init` = `200.0`, `deferral_m_left` = `6`, `deferral_interest` = `1`, `deferral_instalments_left` = `12`, `pause_m_left` = `3`, `pause_m_used_init` = `6`, `pause_effect` = `term`, `loan_pp_init` = `2000.0`, `loan_rate` = `0.04`, `prem_deposit_pp_init` = `1500.0`, `admin_res_pp_init` = `75.0`, `res_topup_pp_init` = `950.0`, `acq_open_pp_init` = `400.0`, `acq_m_left_init` = `36`, `dyn_objections_init` = `2`, `nv_count_init` = `1`, `nv_sum_used_init` = `10000.0`, `claims_count_init` = `1`, `transfer_in_pp_init` = `8000.0`, `transfer_in_guar_pp_init` = `7000.0`, `other_annuity_pp` = `1200.0`, `manual_adj_pp_init` = `-50.0` | **Schema point: status and in-force values.** Descends from point 6; the formulas of the deferral read `deferred_prem_pp_init`, `deferral_interest` and `deferral_instalments_left` (the 200.0 of the stock is repaid in 12 months from the valuation date); no other formula reads the columns it sets |
| 21 | as 7 with `policy_id` = `RLV-000021`, `pup_m` = `121`, `bfz_share` = `0.5`, `reinstate_m` = `133`, `dyn_rate` = `0.03`, `dyn_end_m` = `240`, `dyn_form` = `benefit`, `dyn_step_form` = `triennial`, `topup_m` = `61`, `topup_amount` = `5000.0`, `topup_effect` = `fund`, `nv_m` = `73`, `nv_sum` = `10000.0`, `nv_end_age` = `50`, `wd_m` = `85`, `wd_amount` = `2000.0`, `call_from_m` = `241`, `extend_term_m` = `60`, `extend_m` = `229`, `annuitize_share` = `0.5`, `change_m` = `49`, `prem_freq_next` = `quarterly`, `prem_adj_m` = `37`, `prem_adj_factor` = `0.9`, `transfer_in_m` = `25`, `transfer_in_amount` = `8000.0`, `transfer_out_m` = `145`, `transfer_allowed` = `0`, `va_m` = `97`, `va_share` = `0.5`, `va_origin` = `1`, `collective_exit_m` = `109` | **Schema point: agreed future events.** Descends from point 7 and is still computed as point 7: no formula reads the columns it sets |
| 22 | as 8 with `policy_id` = `RLV-000022`, `ret_age` = `67`, `deferment_period_m` = `120`, `ret_month` = `7`, `ret_age_earliest` = `62`, `ret_age_latest` = `72`, `ret_shift_m` = `-12`, `rf_guar_pp` = `27.5`, `rf_guar_share` = `0.5`, `rf_form` = `guar_only`, `rf_int` = `0.0125`, `rf_clause` = `trustee`, `rf_reduced` = `1`, `annuity_guar_pp` = `1800.0`, `guarantee_period_m` = `60`, `guarantee_period_m_next` = `180`, `annuity_death_form` = `capital_less_annuity`, `annuity_term_m` = `240`, `annuity_freq` = `quarterly`, `annuity_freq_next` = `annual`, `annuity_timing` = `arrears`, `annuity_esc_rate` = `0.01`, `survivor_share` = `0.6`, `annuity_pp_init` = `2400.0`, `annuity_sur_pp_init` = `120.0`, `annuity_sur_guar_pp_init` = `60.0`, `annuity_duration_m_init` = `24`, `guarantee_m_left_init` = `36`, `annuity_paid_cum_pp_init` = `4800.0`, `capital_conv_pp_init` = `60000.0`, `payout_arrears_pp_init` = `200.0`, `overpaid_pp_init` = `100.0`, `cover_end_age` = `65`, `prem_end_age` = `60`, `karenz_m` = `6`, `karenz_m_left_init` = `3`, `claim_duration_m_init` = `18`, `claim_pending_m_init` = `4` | **Schema point: annuity and benefit phase.** Descends from point 8 and is still computed as point 8: no formula reads the columns it sets |
| 23 | as 9 with `policy_id` = `RLV-000023`, `fund_units_init` = `50.0`, `unit_price_init` = `105.0`, `surplus_units_init` = `5.0`, `fund_id` = `fonds_a`, `fund_alloc_id` = `mix_a`, `fund_alloc_next_id` = `mix_b`, `fund_switch_m` = `61`, `rebalancing` = `1`, `glide_rule_id` = `standard`, `units_guard_init` = `20.0`, `unit_price_guard_init` = `102.0`, `guar_level` = `0.8`, `guarantee_base` = `savings`, `guarantee_scope` = `surrender`, `guar_capital_pp` = `30000.0`, `lockin_pp_init` = `1000.0`, `lockin_rule` = `annual` | **Schema point: funds and guarantee.** Descends from point 9 and is still computed as point 9: no formula reads the columns it sets |
| 24 | as 10 with `policy_id` = `RLV-000024`, `sum_current_init` = `80000.0`, `loan_rate_agreed` = `0.035`, `loan_repay_rate` = `0.02`, `repay_free_m` = `24`, `schedule_change_m` = `61`, `smoker_next` = `R`, `smoker_change_m` = `37`, `occupation_next` = `BG2`, `convert_m` = `97`, `suicide_clock_start_m` = `25`, `adv_benefit_count_init` = `1`, `adv_benefit_paid_init` = `5000.0`, `terminal_adv` = `1`, `temp_uplift_share` = `0.5`, `temp_uplift_m_left` = `18`, `care_bonus_share` = `0.25`, `survivor_option` = `1`, `mort_table_id` = `tafel_a` | **Schema point: the tariff's own new columns.** Descends from point 10 and is still computed as point 10: no formula reads the columns it sets |

**The points of the schema build.** Points 15 to 24 were added by the schema build (`docs/vorbau.md`, stage A5). Each descends from one of the points 1 to 10: it carries that point's value in every column a formula reads, a `policy_id` of its own, and values that are not neutral in the new columns of one group of the schema of the model points (`docs/core.md`, "The schema of the model points"), columns the core checks and no formula reads. Its computation is therefore still that of the point it descends from; the computation behind the columns is not built. The values are settings of the build, each chosen within its column's range alone: they need not fit one another or the tariff, and the commit that first computes a column has to set the point right.

---

## State variables

| Variable | Description | Updated |
|---|---|---|
| `proj_len_y` | `policy_term`; the number of policy years, what every annual construction is written against | once per model point |
| `proj_len` | `12 × proj_len_y`; the number of projected months, the frame's exclusive end | once per model point |
| `duration_mth(t)`, `duration(t)`, `policy_year(t)` | completed months (`= t`), completed years (`= t // 12`), the contractual 1-based label | derived |
| `age(t)` | Attained age of the first life = `issue_age + duration(t)`; steps on the **anniversary** | anniversary |
| `age2(t)` | Attained age of the second life = `issue_age2 + duration(t)`; unused where `lives = 1` | anniversary |
| `pols_if(t)` | In-force count at the **start** of month `t`; `pols_if(12·duration_init) = pols_if_init() = 1` | monthly recursion |
| `benefit_pp(t)` | *Versicherungssumme* in force = `sum_assured × benefit_factor(t) × sum_uplift(t) × temp_uplift_factor(t)`; flat across a policy year, the temporary uplift aside | schedule lookup |
| `temp_uplift_factor(t)` | `1 + temp_uplift_share` in month `t` while `t − t_start() < temp_uplift_m_left`, else 1; 1 on the neutral point | monthly |
| `benefit_paid_pp(t)` | The benefit actually payable on a death in month `t`, after the § 161 switch and with the temporary uplift in a month with premium | anniversary |
| `mort_rate(t)` | **Second-order (best-estimate) annual** death rate of the policy year: `mort_be_factor` × the own-sex rate of the life's smoker table, rated, first-death where `lives = 2` | lookup |
| `mort_rate_mth(t)` | The monthly rate applied, `1 − (1 − mort_rate(t))^(1/12)` **[std]** | monthly |
| `mort_rate_tariff(t)` | **First-order annual** tariff rate: the unisex 65/35 blend (`unisex_mix_male` = 0.65) of the first-order table of the life's smoker status for the generations from 2013 on, the life's own sex's table for the generations 1987 to 2012 (`mort_tariff_unisex` = 0, `param_keyed.csv`), `× rating_factor` and no further loading; for `lives = 2` the two lives' blends combined by the first-death rule `q_a + q_b − q_a·q_b` before the rating factor | lookup |
| `lapse_rate(t)` | **Annual** lapse rate of the policy year; **0** through the whole final policy year | lookup |
| `lapse_rate_mth(t)` | The monthly rate applied after the death decrement, `1 − (1 − lapse_rate(t))^(1/12)` **[std]** | monthly |
| `suicide_factor(t)` | § 161 benefit switch, `< 1` inside three years of issue and of each increment | anniversary |
| `prem_pp(t)` | **Annual** *Bruttobeitrag* per in-force policy, loaded for frequency; **0** in a policy year whose main due month lies outside the paying term, is no instalment month, or is in a state that stops the premium without being a deferral or a pause (the test reads the state of that due month, not the amount of the year, so a year whose due month falls in a *Stundung* or a *Beitragspause* keeps its amount and its instalments of the months that run on are paid in full) | anniversary |
| `prem_rebate_pp(t)` | **Annual** *Beitragsverrechnung* per in-force policy, under the same test as `prem_pp(t)` | anniversary |
| `prem_paid_pp(t)` | **Annual** *Zahlbeitrag* per in-force policy = `prem_pp − prem_rebate_pp` | anniversary |
| `instalments()`, `prem_cycle()`, `prem_due(t)` | Instalments a year (1/2/4/12), months between them, whether one falls due this month, which also ends the *Beitragszahlungsdauer*: false for `duration(t) ≥ prem_term` | *Zahlweise* |
| `prem_charged_inst_pp(t)`, `prem_rebate_inst_pp(t)`, `prem_inst_pp(t)` | The three annual amounts divided into instalments, zero in a month none is due | monthly |
| `res_pp_at(y, timing)` | First-order **net** *Deckungskapital* per policy at **policy year** `y` — a **pricing diagnostic**, not a balance-sheet provision | prospective, annual |
| `res_zill_pp_at(y, timing)` | The same reserve less the unamortised Zillmer balance; **negative for much of the term** | prospective, annual |
| `pols_death(t)` | Expected deaths in month `t` = `pols_if(t) × mort_rate_mth(t)` | monthly |
| `pols_lapse(t)` | Expected lapses in month `t`, on survivors of the death decrement | monthly |
| `pols_maturity(t)` | Expiring survivors; **0** except at `t = proj_len() − 1` | monthly |
| `premiums(t)` | `prem_inst_pp(t) × pols_if(t)` — the billed stream, the one inside `net_cf` | monthly |
| `prem_charged_inst_pp(t) × pols_if(t)` | the **guaranteed** stream, no column of the frame: the instalment due before the *Beitragsverrechnung*, on the in-force | monthly |
| `claims(t, kind)` | `kind ∈ {DEATH, LAPSE, MATURITY}`; the last two are structurally zero | monthly |
| `expenses(t)` | Acquisition + maintenance + collection + claim expense | monthly |
| `commissions(t)` | Initial *Abschlussprovision* + *Bestandspflegeprovision* | monthly |
| `net_cf(t)` | Net liability cash flow, income-positive | monthly |

There is **no** account-value state variable, **no** surrender-value state variable and **no**
paid-up state. That is a statutory fact about the product, not a modelling simplification
[R2] [R3] [R8] [REG-R28].

---

## Assumption inputs

### The tariff generations

`generation_table.csv` lists the generations of the tariff, each a value of the shared list
`tariff_generation`, with the window of issue years it was sold in (`first_issue_year` to
`last_issue_year`) and its *Rechnungszins* (`rechnungszins`), every row with the provenance
`decision of the owner, 2026-11-27`. The windows follow one another without a gap or an overlap,
and a generation's rate is at or below the *Höchstrechnungszins* of every issue year of its window;
the generations start with the market start of the class, and a tariff runs on until a falling
*Höchstrechnungszins*, a change of law or a change of table forces a new one. The death tables of the generations are those of the class: Sterbetafel 1986 for `1987`, DAV 1994 T from `1994`, DAV 2008 T with smoker and non-smoker rates from `2009` and the unisex blend from `2013`; the tables stay with the later rules that give the generations their meaning. The rows of `param_table_keys.csv` carry the death tables of `1987` to `2007` (see *Mortality*).

| Generation | Issue years | *Rechnungszins* |
|---|---|---|
| `1987` | 1987–1993 | 3,50 % |
| `1994` | 1994–1999 | 4,00 % |
| `2000` | 2000–2003 | 3,25 % |
| `2004` | 2004–2006 | 2,75 % |
| `2007` | 2007–2008 | 2,25 % |
| `2009` | 2009–2011 | 2,25 % |
| `2012` | 2012 | 1,75 % |
| `2013` | 2013–2014 | 1,75 % |
| `2015` | 2015–2016 | 1,25 % |
| `2017` | 2017–2021 | 0,90 % |
| `2022` | 2022–2024 | 0,25 % |
| `2025` | 2025–2027 | 1,00 % |

Every shipped point carries the generation whose window holds its `issue_year`, and its own
`rechnungszins` is at or below the rate of that generation. The point's rate stays a column of its
own, which need not follow from the year of issue. No cell reads the window or the *Rechnungszins*
of a generation; the column `tariff_generation` is read only by the keyed access of the death
tables, for the generations `1987` to `2007` (*Mortality*).

### (a) Contractual / guaranteed elements (cited)

| Input | Value | Basis |
|---|---|---|
| Death benefit | `benefit_pp(t)`, from any cause, subject only to the § 161 window | [R1] [R2] [S5] [S15] |
| Survival benefit | **None.** Nothing is paid at expiry | [R1] [R2] [S5] [S15] |
| Surrender / paid-up value | **Nil or nominal, and modelled as nil.** No § 169 Abs. 1 duty attaches on *Kündigung* (the *gewiss* test, now read verbatim); § 165 carries no such limitation and its paid-up right is live on a constant sum insured — [S3] ends the contract only below a 300 € paid-up sum, [S4] below 2 500 €, and on a falling sum insured no *Deckungskapital* is built at all. Where a wording pays, it pays the *Deckungskapital* less a *Stornoabzug* — 60 % at [S4] | [R2] [R3] [R8] [S1] [S3] [S4] [REG-R28] |
| Premium form | A **level *Bruttobeitrag*** over the *Beitragszahlungsdauer*, guaranteed for the term as the maximum the policyholder can ever be required to pay | [R6] [R10] [REG-R27] |
| What is billed | The *Zahlbeitrag* = *Bruttobeitrag* less the declared *Beitragsverrechnung*. **Not guaranteed**; § 153 confers an entitlement to participate, not to a level | [R5] [R6] [R9] [S5] [REG-R24] |
| Minimum surplus allocation | **90 % of the *Risikoergebnis***, **MindZV § 7** — the section number the file previously refused to guess, now read (gap 4 closed). § 8 gives 50 % of the *übriges Ergebnis* and § 6 Abs. 1 gives 90 % of the *anzurechnende Kapitalerträge* "abzüglich der rechnungsmäßigen Zinsen"; each is floored at zero. Both carrier wordings state the same three [S3] § 3 Abs. 1 a, [S4] § 20 | [R9] [REG-R18] [S3] [S4] |
| Equal treatment | VAG § 138 Abs. 2, verbatim: "Bei gleichen Voraussetzungen dürfen Prämien und Leistungen nur nach gleichen Grundsätzen bemessen werden." The unit of "gleiche Voraussetzungen" is the ***Bestandsgruppe*** and, inside it, the ***Gewinnverband*** — [S1] § 2 Abs. 2–3, with [S3] naming *Bestandsgruppe 112* for its term book. One declared rate per *Gewinnverband*, and [S2] shows it holding across two product variants to three decimal places | [R11] [REG-R8] [S1] [S2] [S3] |
| *Selbsttötung* | Insurer *leistungsfrei* where the *versicherte Person* intentionally takes her own life "vor Ablauf von drei Jahren nach Abschluss des Versicherungsvertrags", unless in a state excluding free determination of the will; extendable by *Einzelvereinbarung* (Abs. 2); the substitute payment is the *Rückkaufswert* nach § 169 (Abs. 3), which here is nil or nominal. **The clock restarts for an increased or reinstated part** — not from § 161, which is silent, but from all three retrieved wordings | [R1] [REG-R26] [S1] [S3] [S4] |
| Premium cessation | On death, and at the end of the *Beitragszahlungsdauer* | mechanics 4, 17 |
| *Rechnungszins* | **1,00 %** — but that is the DeckRV ***Höchstzinssatz***, the ceiling, read at the amending regulation itself (Art. 1 V v. 19.7.2024). **A carrier need not price at it and one does not**: [S3]'s AVB states its *Rechnungsgrundlagen* as "einem Rechnungszins in Höhe von **0,25 Prozent**". The model uses the ceiling; see the pitfalls | [R10] [REG-R14] [REG-R15] [S3] |
| *Höchstzillmersatz* | **25 ‰**, DeckRV § 4 Abs. 1: "Der Zillmersatz darf 25 Promille der Summe aller Prämien nicht überschreiten"; cut from 40 ‰ with effect from 1 January 2015, and the rate at conclusion applies for the whole term (Abs. 4). **It caps the *zillmerbare* part only** — both wordings spread the remaining acquisition cost over the premium-paying period [S1] § 14 Abs. 3, [S3] § 16 Abs. 3 — and the GDV model carries the clause only "bei der Verwendung des Zillmerverfahrens", so it is optional on this line | [R10] [REG-R16] [REG-R20] [S1] [S3] |
| Unisex | Sex may not enter the premium for contracts concluded from 21 December 2012 | [R13] [REG-R34] |
| Mortality table family | DAV 2008 T, with *R* and *NR* variants, **suitable for premium calculation** but not without a *Gesundheitsprüfung*; **values proprietary, not redistributed** | [R12] [REG-R48]; inherited corroboration |
| Premium tax | **None** — VersStG 2021 § 4 Abs. 1 Nr. 5 Buchst. a exempts a contract creating claims "im Fall des Todes", so there is no premium-tax line | [R16] |

### (b) Insurer-discretionary current elements

Thin, but decisive — on this product the discretion **is** the customer's bill.

| Input | Snapshot value | Basis |
|---|---|---|
| Declaration scaling `decl_scale` | **1.00**, a row of `param_tariff_type.csv`, i.e. the insurer declares exactly the MindZV minimum | **[std]** (1) |
| Surplus share `surplus_share` | **0.90** of the tariff mortality margin, a row of `param_tariff_type.csv` | [R9] [REG-R18]; choice of the minimum **[std]** (1) |
| Resulting `v_decl` (*Beitragsverrechnungssatz*) | **Derived, not assumed** — see the recursion section. Lands at about 0.18 on the anchor, so `Zahl / Brutto ≈ 0.82` | derived; inputs **[std]** |
| Cap on the declared rate `v_max` | **0.95**, a row of `param_tariff_type.csv` — a rebate may not exceed the premium | **[std]** (2) |
| *Kostenüberschuss* | **Not returned.** The tariff's β is 5,0 % and the modelled collection cost 3,0 %, so a cost result emerges in `net_cf` and stays there | **[std]** (3) |
| *Summenzuwachs*, *verzinsliche Ansammlung*, *Todesfallbonus* | **Off.** Only *Beitragsverrechnung* is implemented | mechanic 6; **[std]** |
| § 163 premium adjustment | **Off.** The *Bruttobeitrag* is fixed for the term — [S3]: "bleibt Ihre Absicherung sowie der vereinbarte Bruttobeitrag über die gesamte Versicherungsdauer unverändert" | [R6] [REG-R27] [S3]; non-use in practice still [unverified] |

1. **Modelling the statutory minimum is the conservative choice for the *Zahlbeitrag***, and it is
   the only level any instrument fixes: no German carrier publishes a declaration for this product,
   and none was located (research gap 1). `decl_scale` is the stress lever — setting it to **0**
   raises the billed premium to the guaranteed one with no change to any claim, which is precisely
   the move § 163 does not govern [R6], and it is the model's representation of the product's single
   largest policyholder risk.
2. `v_max` binds nowhere in the shipped model points; it exists so that an extreme margin share cannot drive
   the billed premium negative, and so that `check_prem_split()` has a stated domain.
3. **The tariff loading and the modelled cost are deliberately different numbers, and the gap is the
   *Kostenüberschuss*.** Returning it would require splitting the *übriges Ergebnis* limb of the
   MindZV, whose minimum share is different and for which the research file gives no basis [R9]
   [REG-R18]. Not returning it is a **stated simplification** and pitfall 15, not an oversight.

### (c) Behavioural / experience assumptions (the modeller's view)

**Every input in this class is [std].** No German insurer publishes a mortality table, a
*Sicherheitszuschlag*, a best-estimate factor, a commission scale or a lapse rate for this product,
and none was retrieved [S3]–[S13] [R12]. Expense loadings are the one exception, and only per
contract: § 2 VVG-InfoV makes the insurer give the applicant its acquisition and administration
costs in euro [R17], and one carrier's published specimen prints them [S2] — a model case, not a
rate card, and not adopted here.

**Mortality.** The regulatory basis is **DAV 2008 T** with its *R* and *NR* variants [R12]
[REG-R48], which is **cited by name and never shipped** — the tables are the property of the
Deutsche Aktuarvereinigung, are not public, and are not redistributed here. The death rates come
from the model-wide **table factory** (`core/Core/Tables`, here the space `CoreTables`, read through
the Reference `tables`; `docs/core.md`, section "The table factory"), not from a file of the product:
two **[std] first-order** proxies, period tables on the law `makeham`, items of `param_tables.csv`:

    q(sex, x) = min(1, a(sex) + b(sex) × 1.1^x),   ages 0–120,   q = 1 at age 120 (end age 121)

    dav2008t_nr_proxy  a(M) = 0.000176   b(M) = 2.30561459064e-05  a(F) = 0.000128   b(F) = 1.73224236712e-05
    dav2008t_r_proxy   a(M) = 0.0003872  b(M) = 5.07235209941e-05  a(F) = 0.0002816  b(F) = 3.81093320766e-05

**The smoker status of a life selects its table and is no factor on one** (`mort_table_smoker`):
`N` reads the table of the row `mort_nr_table`, the proxy of DAV 2008 T NR, `R` that of
`mort_r_table`, the proxy of DAV 2008 T R, and the two lives of a `lives = 2` contract each read
their own.

**The generation of a life can choose its table too** (`param_table_keys.csv`, one row per generation and table choice). For the generations `1987` to `2007` the smoker status is no factor there either: `1987` reads the proxy of the Sterbetafel 1986, `st1986_proxy`, and `1994`, `2000`, `2004` and `2007` the proxy of DAV 1994 T, `dav1994t_proxy`, as one pooled table of the generation for **both** smoker statuses, each life on its own sex. The first-order rate and the best estimate (`mort_be_factor`) read that same table. Every row has the sex and the smoker status `-`, age shift `0` and factor `1.0`, and the two rows of a generation are the choices `mort_nr_table` and `mort_r_table`, ten rows in all. From the generation `2009` on the tables by smoker status stay as above. Both pooled tables are [std] proxies of the factory, Setzungen of `param_tables.csv`, not the tables of the Deutsche Aktuarvereinigung. Every value is a Setzung. The non-smoker table is **0.8 times** the aggregate proxy
`dav2008t_proxy` in every `a` and `b` and the smoker table **1.76 times** it, so the smoker rate is
**2.2 times** the non-smoker rate at every age below the cap — the mid-point of the two-to-three
range reported for insured-lives smoker mortality at working ages [unverified] — and the
*Zahlbeitrag* of model point 3 is **2.006** times that of model point 1. Women stand at a
**three-year setback** of men, `b(F) = b(M) × 1.1^−3`. The 10 % per year of age in the age term has
**no German source**, and on a 40-year run (model point 14) it is the single most exposed number in
the file. **Population tables are the wrong starting point for a replacement**: an RLV model built
on a Destatis table without a selection adjustment overstates claims by a wide margin at issue ages 25–45 [REG-R48] [REG-R52].

**The two-order split.** The tables are first order themselves, so the tariff rate carries no
*Sicherheitszuschlag* of its own, and the best estimate is a step down from the table:

    mort_rate_tariff(t) = min( 1, rating_factor × [ ω·q_tab(M, x(t)) + (1 − ω)·q_tab(F, x(t)) ] + a·(1 − q_B1(t)) )
    mort_rate(t)        = min( 1, mort_be_factor × rating_factor × q_tab(own sex, x(t)) + a·(1 − q_B2(t)) )

with `q_tab` the table of the life's smoker status, the unisex mix `ω = unisex_mix_male = 0.65` **[std]** and `mort_be_factor = 0.75` **[std]**, both rows of `param_tariff_type.csv`. The mix enters the first-order tariff rate only for the generations from 2013 on (`mort_tariff_unisex` = 1); for the generations `1987`, `1994`, `2000`, `2004`, `2007`, `2009` and `2012` the first-order tariff rate is the table of the life's own sex, and the best estimate is unchanged. So `q₂ = 0.75 × q₁` **for the tariff's own unisex life**, and for a real policy the ratio `q₁/q₂` is `unisex blend / (0.75 × own-sex rate)`, which moves with age: on the non-smoker table **1.164 at age 35 and 1.167 at 59 for a male, 1.560 and 1.555 for a female** (stated at the former mix of 0.50; not re-measured since the change to 0.65 of 2026-11-30).

**The additive extra mortality** (`rating_add_permille`, a model-point column). With `a = rating_add_permille / 1000` a year, the first life's rate rises by `a` after its factor, and the cap at 1 applies to the result. For a single life the term is `a`. For `lives = 2` the first-death rate of two independent lives, `q_A + q_B − q_A·q_B`, rises by exactly `a·(1 − q_B)` when `q_A` rises by `a`; `q_B1` and `q_B2` are the second life's loaded first-order rate and its second-order rate `mort_rate2(t)`. The second life is not loaded additively, and the neutral value `a = 0` returns the two formulas above unchanged. **[std]**, and no German or French scale of additive loadings is public.

**The age shift of a substandard risk** (`rating_age_shift`, a model-point column in whole years). The first life's table is read at the shifted age instead of at her attained age, in both orders: `q_tab(s, x(t))` becomes `q_tab(s, x(t) + rating_age_shift)` in `mort_rate_tariff(t)` and in `mort_rate(t)`, so the premium, the first-order reserve and the projection all see the older life. The contract's own age `x(t)`, its term and its end age are unchanged, and the shift does not enter `policy_term`, the benefit schedule or the lapse table. Where the shifted age passes the table's last age, the rate of that last age applies, which is 1 under the closure of the table; below its first age, the rate of that first age applies. The table is never read outside its ages. The second life is not shifted. The neutral value `0` returns both formulas unchanged. **[std]**: the age shift is the form the notes give a substandard risk, and no German scale of age shifts is public.
That asymmetry is the unisex cross-subsidy, and it is a product fact, not a modelling artefact. The margin share `1 − mort_be_factor` = 0.25 is what sets the *Brutto*/*Zahlbeitrag* spread. **The level of a carrier's *Sicherheitszuschläge* is not
public** — the DAV *Richtlinie* regulates the **procedure** for setting them, not the level [R12] — and the research file's argued range of **1.0 to 1.5** for a loading `m` on a second-order base
(research gap 6) belongs to a parameter this model does not carry.

**The temporary rating** (`rating_end_m`, a model-point column in policy months; 0 for a rating that never ends). The rating of the first life holds up to and including policy month `rating_end_m`, that is up to the frame month `rating_end_m − 1`, and from the next month on it falls away: the factor `rating_factor` is 1, the additive extra mortality `rating_add_permille` is 0 and the age shift `rating_age_shift` is 0. The factor is the contract's multiplier on the combined first-death rate, so for `lives = 2` the second life's loading ends with it; the additive term and the age shift are the first life's alone. A rating that ends at or before the valuation date gives no rated month of the frame. **[std]**: no German scale of temporary ratings is public.

- *Projection.* `mort_rate(t)` and `mort_rate2(t)` read `rating_in_force(t)` month by month, so the switch is monthly. A mid-year end therefore takes the monthly rate of `mort_rate_mth(t)` out of the flat annual rate of that policy year; at an end that is a multiple of 12 the anniversary identity holds.
- *First-order reserve* (`res`). The rate of month `t` is read unrated from `rating_end_m` on (`rating_on(t, "res")`), the reserve's annual points at `12y` taking the rate of the policy year's first month. A reserve at an end that is no multiple of 12 therefore takes the ending at the following anniversary. The reserve's net premium `Gn` is struck on the same basis, so it follows the end too; `check_res_roll_fwd` holds because the equivalence and the recursion both read the one basis.
- *Premium and declaration.* The premium (`prem`) and the declared-surplus basis (`bonus`) keep the rating over the whole term. The *Bruttobeitrag* `G` and the declaration `v_d` struck at issue do not move.
- **Open point.** The risk surplus, `surplus_risk_base_pp`, reads the reserve basis `res`: its sum at risk and its rate after the end follow the unrated reserve, so the declared *Beitragsverrechnung* of those policy years changes, while `G` does not. Whether the declaration should instead stay on the rated basis is for the owner to decide; the core's surplus rule is not changed here.

The neutral value `0` returns every formula above unchanged, and no error is raised.

**Lapse.** No *Risikoversicherung*-specific rate exists anywhere in the research file (gap 13). The
inherited whole-market *Stornoquote* — 2,72 % (2024) and 2,56 % (2023) on the main GDV measure, with
a second irreconcilable measure at 1,2 % (2024) [R18] — is a book average dominated by long-dated
savings contracts and is **deliberately not used**. The shipped table is argued from three structural
features instead: **there is nothing to lose by lapsing**, no surrender value and no accumulated
bonus, so the financial friction that suppresses savings-contract lapse is absent; **the contract is
terminable at the end of each *Versicherungsperiode***, monthly for a monthly payer [R8], so exit is
frictionless in time as well as in money; and **the need that motivated the purchase amortises**.

| Policy year (`t + 1`) | 1 | 2–3 | 4+ | `n` |
|---|---|---|---|---|
| `t` | 0 | 1–2 | 3+ | `n − 1` |
| `lapse_rate(t)` **[std]** | 6 % | 4 % | 3 % | **0** |

**In the final period the lapse rate is zero.** Lapses fall at the end of the period, and
the end of period `t = n − 1` is the moment cover expires — a lapse and an expiry are then the same
event paying the same nothing, so the whole surviving cohort is booked as `pols_maturity(n − 1)`.
**No cash flow moves either way**, but the convention decides the split between `Σ pols_lapse` and
`pols_maturity(n − 1)` and is load-bearing for the closure identity. The argued plausible range in the
early durations is **2 % to 8 %**, and **no German figure supports any of it**. Note the shape
argument the shipped table does *not* follow: because the need amortises, term-life lapse arguably
should **rise** in later durations rather than flatten, the opposite of a savings product's shape.
The research file ships the flat 3 % tail; that tension is recorded here and is a listed sensitivity
rather than a silent choice.

**Suicide share.** § 161 makes the insurer *leistungsfrei* for an intentional self-inflicted death
inside three years, substituting a *Rückkaufswert* that is nil here [R1] [R2]. The model applies

    suicide_factor(t) = 1 − suicide_share   for the first three periods of a cover tranche
                      = 1                   thereafter,           suicide_share = 0.03  **[std]**, a row of `param_tariff_type.csv`

to **death claims only**. No German cause-of-death share was retrieved, and none is asserted; 0,03
stands for "about three per cent of deaths at these ages are suicides", with an argued range of
**0,01 to 0,05** [unverified]. It carries **three times the weight of the French one-year factor**
[`frlib` R1] simply because the window is three times as long, which is why the parameter is stated
rather than buried.

**Expenses and commission (all levels [std]; the structures are cited where they exist).**

| Input | Value | Basis |
|---|---|---|
| Acquisition cost, total | `load_acq_bsum_once × prem_term × G` = **25 ‰ of the *Beitragssumme***, at issue, `load_acq_bsum_once` a row of `param_tariff_type.csv`; **40 ‰** for the generations 1987 to 2013 (issue years up to 2014), a row of `param_keyed.csv` | ceiling [R10] [REG-R16]; level **[std]** (4) |
| — of which initial commission `comm_acq_bsum_once` | **20 ‰ of the *Beitragssumme***, a row of `param_tariff_type.csv`; **32 ‰** for the same generations, a row of `param_keyed.csv` | **[std]** (4) |
| — of which other acquisition cost | **5 ‰ of the *Beitragssumme***, struck on the standard commission whatever the sales channel | **[std]** (4) |
| Initial commission of a makler contract `comm_acq_bsum_makler` | **40 ‰ of the *Beitragssumme*** in every generation, for `sales_channel` `makler` outside a net tariff, a row of `param_tariff_type.csv`, in place of `comm_acq_bsum_once`; paid on top of the 5 ‰ other acquisition cost, which does not change. On a net tariff (`net_tariff` 1) the rule does not apply, and there is no commission at all (see the net-tariff row) | **[std]** |
| Direkt route (`sales_channel` `direkt` outside a net tariff) | **No one-off loading**: `z` is 0 in the equivalence and in the *Zillmerung*, so the reserve is not zillmered. **No commission at all**: `comm_std` and `comm_pp` are 0, and so is the renewal commission `c_r`. The one-off cost is `acq_cost_bsum_direkt` = **5 ‰** of the *Beitragssumme* at issue, without commission, an actual cost and not priced. The premium loading rises by `acq_run_prem_direkt` = **2,5 points**, to **7,5 %** of each *Bruttobeitrag*, and the running collection cost is `expense_collect_prem_direkt` = **2,5 %** of each *Zahlbeitrag* in place of 3,0 % (rows of `param_tariff_type.csv`); the rule reads `sales_channel()` and `is_net_tariff()`, and a net tariff takes the net-tariff row below instead | **[std]**, the direkt rule; no German figure is public |
| Net tariff (`net_tariff` 1), every `sales_channel` | **No one-off loading**: `z` is 0 in the equivalence and in the *Zillmerung*, so the reserve is not zillmered. **No commission at all**: `comm_std`, `comm_pp` and the renewal commission `c_r` are 0. The one-off cost is `acq_cost_bsum_direkt` = **5 ‰** of the *Beitragssumme* at issue, the non-commission part, the same row the direkt route uses and not a new one. The premium loading (5,0 %) and the collection cost (3,0 %) stay as on the standard route, and so do the administration and the claim expense. The rule reads `is_net_tariff()` through the core and no `model_point()` | **[std]**, the net-tariff rule; no German figure is public |
| Tariff premium loading `load_admin_prem_inst` | **5,0 %** of each *Bruttobeitrag*, a row of `param_tariff_type.csv`, inside the equivalence; **7,5 %** on the direkt route (`load_admin_prem_eff`) | **[std]** (4) |
| Modelled collection cost `expense_collect_prem_inst` | **3,0 %** of each *Zahlbeitrag*, a row of `param_tariff_type.csv`; **2,5 %** on the direkt route (`expense_collect_prem_direkt`) | **[std]** (4) |
| Renewal commission `comm_renew_prem_inst` | **1,0 %** of each *Zahlbeitrag* from policy year 2, a row of `param_tariff_type.csv` | **[std]** (4) |
| Sum-related admin `load_admin_sum_ann` | **0,30 ‰** of `benefit_pp(t)` a year, a row of `param_tariff_type.csv` | **[std]** (4) |
| Expense inflation `expense_infl` | **2,0 %** a year, the house-wide rate, an item of the core file `param_core.csv`, on the sum-related admin only; the tariff's γ is level | **[std]** (5) |
| Claim expense `expense_claim_pp_once` | **250 €** per death claim, a row of `param_tariff_type.csv` | **[std]** (4) |
| Non-smoker death table `mort_nr_table` | `dav2008t_nr_proxy`, a table of the table factory, a row of `param_tariff_type.csv` | **[std]** |
| Smoker death table `mort_r_table` | `dav2008t_r_proxy`, a table of the table factory, a row of `param_tariff_type.csv` | **[std]** |
| Death tables of the generations `1987` to `2007` `mort_nr_table`, `mort_r_table` | `st1986_proxy` for `1987`, `dav1994t_proxy` for `1994`, `2000`, `2004`, `2007`, both smoker statuses, rows of `param_table_keys.csv` | **[std]** |
| Best-estimate mortality factor `mort_be_factor` | **0.75** of the first-order table rate, a row of `param_tariff_type.csv` | **[std]** (6) |
| *Ratenzahlungszuschlag* `prem_freq_load` | 1.000 annual · **1.02** half-yearly · **1.03** quarterly · **1.05** monthly | convention **[std]** (7) |

4. **German term-life charge levels are not published as a rate card — but they are disclosed**
   (research gap 8, corrected). There is no *Effektivkostenquote*, and § 2 Abs. 1 Nr. 9 VVG-InfoV
   gives the reason in terms, confining the duty to a contract "bei dem der Eintritt der Verpflichtung
   des Versicherers gewiss ist"; and no *Basisinformationsblatt*, the product not being a PRIIP [R17].
   **But § 2 Abs. 1 Nr. 1 with Abs. 2, and § 4 Abs. 2, require the acquisition and administration
   costs to be given to the applicant in euro**, and both retrieved wordings point him there [S1]
   § 14 Abs. 1, [S3] § 16 Abs. 1. One carrier's published specimen shows **α = 2,41 % of the
   *Tarifbeitragssumme***, other annual costs of 48,52 € of which 35,20 € administration [S2] — so the
   composite's assumption that a term tariff runs at the 25 ‰ ceiling is **close to right for that
   carrier**, though the ceiling is mis-typed: DeckRV § 4 caps only the *zillmerbare* part, the rest
   being spread over the premium term [S1] § 14 Abs. 3, [S3] § 16 Abs. 3. **The parameters are
   unchanged** — one model case is not a market [S3] [S12].
   This is the single [std] charge most likely to be overstated, and the notes say so rather than
   letting a reader discover it from a sensitivity.
5. Inflating the modelled γ while the tariff's γ is level means the cost result narrows over a long
   term and eventually reverses — a real feature of a 25-year contract, and the reason model point 14
   (40 years) is worth its place.
6. Set to 0.75 = 1/1.34: the 34 % first-order margin stated for DAV 2008 T, carried over to its *NR*
   and *R* tables (the row's provenance names the place). A user with experience data should move this
   rather than editing the tables; its complement, 0.25, is the margin share of the declaration.
7. **2 % / 3 % / 5 % is a market convention with no carrier attribution**, inherited from the sibling
   delib research (gap 21). Whether German carriers strike it on the *Bruttobeitrag* or the
   *Zahlbeitrag* was not established; the model loads the **billed** amount, so the split identity
   holds at every frequency (pitfall 10).

---

## Cash flow components and recursions

### Notation (defined once, used throughout)

| Symbol | Meaning |
|---|---|
| `t` | **month** index, **0-based**: `t = t0 … 12n − 1`, with `t0 = 12·duration_init` and `n = proj_len_y() = policy_term`, `proj_len() = 12n` |
| `y` | **policy year** index, 0-based: `y = duration(t) = t // 12`. The contractual policy year is `y + 1` |
| `x(t)`, `x₂(t)` | attained ages, `issue_age + duration(t)` and `issue_age2 + duration(t)`; both step on the anniversary |
| `k` | `prem_term`, the *Beitragszahlungsdauer* in years |
| `S0` | `sum_assured` |
| `f(t)` | `benefit_factor(t)`: the rows of `benefit_schedule.csv` read at `policy_year(t)` for `konstant` and `annuitaet_fallend_3pct`; for `linear_fallend` `(n − policy_year(t) + 1)/n` with `n = policy_term`; where `loan_repay_rate > 0`, the loan's balance `loan_plan_factor(policy_year(t))` |
| `u(y)` | `sum_uplift_y(y)` from `nvg_schedule.csv`, read at `policy_year = y + 1`; `u ≡ 1` for `nvg_schedule_id = keine`; defined on `y ≥ 0` only. `sum_uplift(t) = u(duration(t))` |
| `B(t)` | `benefit_pp(t) = S0 · f(t) · u(t)` |
| `q̃(x)` | `mort_rate_at_age(sex, smoker, x)` = `tables.q(mort_table_smoker(smoker), sex, x)`, the **first-order** rate of the life's smoker table |
| `ω` | `unisex_mix_male` = 0.65, the tariff's unisex mix **[std]**: 60 % men plus five points of safety margin, decision of the owner, 2026-11-30 |
| `κ` | `mort_be_factor` = 0.75 **[std]**, the step from the first-order tables to the best estimate; `1 − κ` = 0.25 is the tables' margin share |
| `rf` | `rating_factor` |
| `q₂(t)` | `mort_rate(t)`, the projected second-order **annual** rate of month `t`'s policy year |
| `q₂ᵐ(t)` | `mort_rate_mth(t) = 1 − (1 − q₂(t))^(1/12)` **[std]**, the rate actually applied |
| `q₁(t)` | `mort_rate_tariff(t)`, the first-order **annual** tariff rate |
| `w(t)` | `lapse_rate(t)`, read at `policy_year(t)`; `w ≡ 0` through the whole final policy year **[std]** |
| `wᵐ(t)` | `lapse_rate_mth(t) = 1 − (1 − w(t))^(1/12)` **[std]**, the rate actually applied |
| `σ(t)` | `suicide_factor(t)`, the § 161 benefit switch |
| `l(t)` | `pols_if(t)`, in force at the **start** of month `t`; `l(t0) = pols_if_init() = 1` |
| `p₁(y)` | tariff survivorship over **policy years**, mortality only: `p₁(0) = 1`, `p₁(y+1) = p₁(y)·(1 − q₁(12y))` |
| `i`, `v` | `rechnungszins` = 1,00 %; `v = 1/(1 + i)` |
| `G`, `Gn` | `prem_pp` before frequency loading; `prem_net_level_pp`, the actuarial *Nettoprämie* |
| `φ` | `prem_freq_load`, the *Ratenzahlungszuschlag* multiplier |
| `v_d` | `beitragsverrechnung_rate()`, the declared *Beitragsverrechnungssatz*, struck once at issue |
| `z`, `β`, `γ` | `load_acq_bsum_once` = 0.025 (0 on the direkt route and on a net tariff); `load_admin_prem_inst` = 0.05, plus `acq_run_prem_direkt` = 0.025 on the direkt route; `load_admin_sum_ann` = 0.00030 |
| `c₀`, `c_r` | `comm_acq_bsum_once` = 0.020 of the *Beitragssumme* (0 on the direkt route and on a net tariff); `comm_renew_prem_inst` = 0.010 of the *Zahlbeitrag* (0 on the direkt route and on a net tariff); for a makler contract outside a net tariff the initial commission is `comm_acq_bsum_makler` = 0.040 of the *Beitragssumme* (`c₀ᵐ`) |
| `a`, `π`, `ec` | `expense_collect_prem_inst` = 0.03 (`expense_collect_prem_direkt` = 0.025 on the direkt route); `expense_infl` = 0.02; `expense_claim_pp_once` = 250 |
| `acq_direkt` | `acq_cost_bsum_direkt` = 0.005 of the *Beitragssumme*, the one-off cost on the direkt route and on a net tariff, without commission |
| `r` | `instalments()` ∈ {1, 2, 4, 12}, the number of premium instalments a policy year |
| `P_inst(t)` | `prem_inst_pp(t)`, the *Zahlbeitrag* instalment collected in month `t`, or zero |

`q₁`, `q₂` and `w` are dimensionless **annual** probabilities and `q₂ᵐ`, `wᵐ` the monthly ones
derived from them; `S0`, `B`, `G`, `P` and every cash-flow component are EUR. `G`, `Gn` and `P` are
**annual** amounts; what is collected in a month is `P_inst`.

### The two mortality bases

    q₂(t) = min( 1, κ · rf · Q̃(t) ),           Q̃(t) = q̃(sex, smoker, x(t))                 lives = 1
    q₁(t) = rf · [ ω·q̃(M, smoker, x(t)) + (1 − ω)·q̃(F, smoker, x(t)) ]

Both are **annual** rates, read at an attained age that steps on the anniversary, and both are
therefore flat across a policy year's twelve months. Only `q₂` is converted to the month, at
`q₂ᵐ(t) = 1 − (1 − q₂(t))^(1/12)` **[std]**; `q₁` is a pricing rate and the equivalence it enters is
annual, so it is never converted.

For `lives = 2` the two lives, each on the table of its own smoker status, are combined **at table
level, before any loading**, on an independence assumption **[std]**:

    Q̃(t) = q̃_A(t) + q̃_B(t) − q̃_A(t)·q̃_B(t)

and the same combination is applied to the two unisex blends before `rf`. Combining after
loading instead inflates the cross term and is pitfall 14. The independence assumption **understates**
the true first-death rate for a couple sharing a household, a vehicle and a lifestyle, and no German
figure bounds the understatement (research gap 15).

### The *Bruttobeitrag*, by first-order equivalence

Struck once, at issue, on first-order bases and tariff survivorship — never on the projection's own
lapse or best-estimate mortality, and therefore acyclic with respect to everything behavioural.
A point that states `G` in its column `prem_gross_level_pp` keeps that `G`; for every other, write

    A  = Σ_{y=0..n−1} v^(y+1) · p₁(y) · q₁(12y) · B(12y)   APV of death benefits, paid at year end
    ä  = Σ_{y=0..k−1} v^y · p₁(y)                          premium annuity-due over the paying term
    Γ  = Σ_{y=0..n−1} v^y · p₁(y) · B(12y)                 sum-exposure annuity, for the γ loading

**Every sum here runs over policy years, not months, and that is a decision rather than an
inheritance.** A first-order equivalence is an annual construction: the *Höchstrechnungszins* is an
annual rate, the *Bruttobeitrag* it strikes is the annual amount the *Versicherungsschein* states,
and the end-of-year benefit timing inside `A` is the **tariff's** prudent convention and not the
projection's, which pays a death claim at the end of the month of death. Re-striking the equivalence
month by month would move `G`, `Gn`, `v_d` and every figure below while changing nothing about the
contract. On the monthly grid all four are **bit-identical** to the annual-step model's.

The equivalence, with the α loading a per-mille of the *Beitragssumme* `k·G` incurred at issue,

    G·ä  =  A  +  z·k·G  +  β·G·ä  +  γ·Γ

is linear in `G` and solves in closed form:

    G = ( A + γ·Γ ) / ( (1 − β)·ä − z·k )

For `prem_form = single`, `k = 1` and `ä = 1`, so the same expression returns the
*Einmalbeitrag* — the second premium form is the same engine at a boundary, not a second engine. The
actuarial *Nettoprämie* is `Gn = A / ä`, and it is what the reserve recursion below uses; it is
**not** a cash flow and never appears in `result_cf()`.

### The *Zahlbeitrag*, by the MindZV allocation

The tariff's own mortality margin in period `t`, per in-force policy, is the difference between
the first-order rate and the tariff's best estimate, which is `κ` times it:

    margin_pp(t) = ( q₁(t) − κ·q₁(t) ) · B(t) = (1 − κ) · q₁(t) · B(t)

so its actuarial value at issue is exactly `(1 − κ)·A`. The declared *Beitragsverrechnungssatz* is
struck once, at issue, to return `surplus_share` of it over the premium-paying term:

    v_d = min( v_max,  decl_scale · surplus_share · (1 − κ) · A / (G · ä) )

and is **0** where `surplus_use = none`. Then, at every `t < k`,

    prem_pp(t)  = G · φ
    prem_rebate_pp(t) = v_d · G · φ
    prem_paid_pp(t)   = (1 − v_d) · G · φ

and all three are **0** for `t ≥ k`. Substituting the equivalence into `v_d` gives the identity that
explains the whole German term-life spread in one line:

    v_d = decl_scale · surplus_share · (1 − κ) · [ 1 − β − ( γ·Γ + z·k·G ) / ( G·ä ) ]

— **the surplus share, times the margin share of the risk element, times the risk share of the
gross premium.** On the anchor the bracket is 0.8126, so `v_d = 1 × 0.90 × 0.25 × 0.8126 = 0.1828` and
`Zahl / Brutto = 0.8172`: derived from the margin share 0.25 and the MindZV's 90 %, not assumed. **`κ` moves
`v_d` and the projected claims and leaves `G` where it is; the level of the tables moves both premiums.**

### The § 161 benefit switch, and increments

The base cover's three-year window runs from issue, so it bites at `duration(t) < 3` — months 0 to
35, policy years 1 to 3. A *Nachversicherungsgarantie* increment granted at the anniversary opening
policy year `y_j` carries **its own** three-year window, `y_j ≤ duration(t) < y_j + 3` [R1] [S1] [S3] [S4] — **market practice, not a modelling choice** (research gap 9, closed): "Wenn unsere Leistungspflicht durch eine Änderung des Vertrages erweitert wird ..., beginnt die Dreijahresfrist bezüglich des geänderten ... Teils neu". With
`Δu(t) = u(t) − u(t − 1)` for `t > 0` and `Δu(0) = u(0)`, the effective benefit is

    benefit_paid_pp(t) = S0 · f(t) · Σ_{j : y_j ≤ duration(t)} Δu(y_j) · σ_j(t)
    σ_j(t) = 1 − suicide_share   if  duration(t) < y_j + 3,  else 1   (the base tranche has y_j = 0)

so `suicide_factor(t) = benefit_paid_pp(t) / benefit_pp(t)` is a **weighted average** across
tranches, strictly between `1 − suicide_share` and `1` in a policy year when one tranche is inside
its window and another is not. On an in-force model point with `duration_init ≥ 3` and no increments,
`σ ≡ 1` at every projected `t`. The switch **never** touches lapses or the expiry, both of which pay
nothing in any event.

Both clocks are annual and every boundary therefore falls on an anniversary, which is why the
monthly grid resolves the switch **exactly** rather than approximately: § 161's three years from
conclusion are months 0 to 35, and `duration(t) < 3` is the same statement as `t < 36`. The
comparison is written in years because that is the unit the statute and the *Bedingungen* use.

### The temporary sum uplift, without a premium

After an event (the birth of a child, the purchase of a property, a marriage) the sum insured may be
raised for a limited number of months, with no increase of the premium. Two model point columns
state it: `temp_uplift_share` (the share of the sum added) and `temp_uplift_m_left` (the months the
uplift still runs at the valuation date). Neither is read unless both are above 0. With
`temp_uplift_factor(t) = 1 + temp_uplift_share` while `t − t_start() < temp_uplift_m_left`, and 1 otherwise:

    benefit_paid_pp(t) = S0 · f(t) · Σ_j Δu(y_j) · σ_j(t) · temp_uplift_factor(t)   in a month with premium
    benefit_sum_pp(t)  = (benefit_paying_pp(t) − pause cut) · temp_uplift_factor(t) in a month with premium

The uplift multiplies the § 161 switch of the month, so `suicide_factor(t)` keeps its ratio. It does not
reach a month free of premium, where the paid-up sum takes no uplift. The tariff (`tariff_schedule`,
the reserve's death sum in `res_paying_values`) and the first-order *Deckungskapital* read
`benefit_paying_pp`, which is the sum without the uplift, so the *Bruttobeitrag* struck at issue and
the reserve do not carry it. Two readers take `benefit_pp` and so follow the uplift in its months:
the administration loading of the expenses (`expenses_maint`) and the risk and cost bases of the
declared surplus (`surplus_risk_base_pp`, `surplus_cost_base_pp`). Through the declared surplus the
billed premium of the year can therefore move in an uplift year, which is a stated consequence and
not the intent of the uplift; a later change may move those two readers onto `benefit_paying_pp`.

On the neutral point (`temp_uplift_share = 0.0` or `temp_uplift_m_left = 0`) the factor is 1.0 in every
month, nothing changes, and no error is raised. No `check_` cell is changed.

### Decrements and the in-force recursion

Two decrements, applied in the stated order at the end of the **month**, on the monthly rates:

    pols_death(t)    = l(t) · q₂ᵐ(t)
    pols_lapse(t)    = l(t) · (1 − q₂ᵐ(t)) · wᵐ(t)        with w ≡ 0 in the final policy year
    pols_maturity(t) = 0 for t < 12n−1;  l(12n−1)·(1 − q₂ᵐ(12n−1))  at t = 12n−1
    l(t+1)           = l(t) − pols_death(t) − pols_lapse(t) − pols_maturity(t),    l(t0) = 1

so `l(12n) = 0` exactly: **every exit lands inside the frame**, which is what lets `result_cf()` end
at `proj_len() − 1` with nothing left over. **Closure identity**, which a test asserts:

    Σ_{t=t0..12n−1} [ pols_death(t) + pols_lapse(t) + pols_maturity(t) ] = pols_if_init() = 1

**This recursion collapses to the annual one at every anniversary.** Because `q₂ᵐ` and `wᵐ` each
compound back to their policy year's annual rate, twelve months of it give
`l(t+12) = l(t)·(1 − q₂(t))·(1 − w(t))` — the annual-step recursion, term for term — so the in-force
at every policy anniversary is the annual-step model's own figure. What the finer grid adds is the
eleven months between them, and one genuine change: deaths and lapses now **interleave**, each
eroding the exposure the other works on, so the *split* of the closure identity moves even though
its total does not.

### Benefits, expenses and net cash flow

    claims(t, "DEATH")    = benefit_paid_pp(t) · pols_death(t)
    claims(t, "LAPSE")    = 0                                        [R2] [R3] [R8]
    claims(t, "MATURITY") = 0                                        a term contract pays nothing at expiry
    claims(t)             = Σ_kind claims(t, kind)

    acq_pp   = z·k·G                                                  incurred once, at issue
             = 0.005·k·G  if sales_channel = direkt and net_tariff = 0  [std] direkt rule
             = 0.005·k·G  if net_tariff = 1                             [std] net-tariff rule
    comm_std = c₀·k·G                                                 standard commission
             = 0  if sales_channel = direkt and net_tariff = 0
             = 0  if net_tariff = 1                                    [std] net-tariff rule
    comm_pp  = c₀ᵐ·k·G  if sales_channel = makler and net_tariff = 0  [std] makler rule
             = comm_std  otherwise
    maint(t) = γ · B(t) · (1 + π)^duration(t) / 12  +  a · P_inst(t),
               a = 0.025 on the direkt route, 0.03 otherwise

    expenses(t)    = (acq_pp − comm_std)·1{t = 0 and duration_init = 0}
                     + maint(t)·l(t) + ec·pols_death(t)
    commissions(t) = comm_pp·1{t = 0 and duration_init = 0}
                     + c_r·P_inst(t)·l(t)·1{duration(t) ≥ 1}

    prem_due(t)            = 1{ duration_mth(t) mod (12/r) = 0 and duration(t) < k }
    prem_charged_inst_pp(t)  = prem_pp(t)/r · prem_due(t)
    prem_rebate_inst_pp(t) = prem_rebate_pp(t)/r · prem_due(t)
    P_inst(t)              = prem_charged_inst_pp(t) − prem_rebate_inst_pp(t)

    premiums(t)    = P_inst(t)·l(t)        the money collected, the one premium column
                     prem_charged_inst_pp(t)·l(t) is the guaranteed stream and
                     prem_rebate_inst_pp(t)·l(t) the rebate, cells and no columns

    net_cf(t)      = premiums(t) − claims(t) − expenses(t) − commissions(t)
    liability_cf(t) = −net_cf(t)

**Acquisition cost is a month-0 outgo, not an annualised loading and not a twelfth of one.** The
tariff amortises it through the equivalence; the cash flow incurs it at issue, which is the economic
reason an early lapse hurts on a product with no surrender value to forfeit (mechanic 10). On an
**in-force** model point it is sunk and is not incurred at all — which is why the switch tests
`duration_init = 0` and not merely `t = 0`.

**The two halves of `maint` move differently on the monthly grid, and both moves are the point.**
The sum-related administration charge is an annual amount and accrues a twelfth a month, so a policy
that runs a full year carries the same charge as it did — but it is borne by the in-force of **each
month** rather than of the anniversary, which is what makes a decrementing block cost less. The
collection cost follows the *Zahlweise*: it is charged when a bill is actually collected, once a
year on an `annual` payer and twelve times on a `monthly` one, which is what a collection cost
is and what the *Ratenzahlungszuschlag* was pricing all along.

**The *Zahlweise* is now a cash-flow fact rather than a loading with nothing behind it.** On the
annual grid the `instalments` column of `prem_freq_table.csv` could not be used for anything: the
whole loaded annual premium was collected at the anniversary whatever the mode. Here it sets the
cycle, so a fractionated payer's later instalments are collected on a block that has already lost
lives, and § 168 VVG's *Versicherungsperiode* is expressed rather than approximated. The instalments
of a policy year sum to exactly that year's annual amount, `φ` having multiplied the annual figure
once: loading an instalment again after dividing charges the surcharge twice (pitfall 10).

### The first-order *Deckungskapital* — a pricing diagnostic

Published because mechanic 11's central claim is checkable and a naive implementation fails it, and
labelled a pricing quantity because it is one: it is **not** a *Deckungsrückstellung*, it is not
*gezillmert*, it enters no cash flow, and nothing in this library discounts a published cash flow.

**Its argument is a policy year `y`, not a month**, like the equivalence it belongs to: a
first-order *Deckungskapital* is struck on the tariff's annual bases against an annual
*Rechnungszins*, and a monthly reserve would be a different quantity built on a rate this contract
does not have. `result_pols()` publishes it against the policy year of each month, so it is flat
across that year's twelve rows.

    res_pp_at(y,"BEF_PREM") = Σ_{u=y..n−1} v^(u−y+1)·(p₁(u)/p₁(y))·q₁(12u)·B(12u)
                              − Gn · Σ_{u=y..k−1} v^(u−y)·(p₁(u)/p₁(y))

with `res_pp_at(0,"BEF_PREM") = 0` by the equivalence, `res_pp_at(n,"BEF_PREM") = 0` by exhaustion,
and a strictly positive interior. `res_pp_at(y,"AFT_PREM") = res_pp_at(y,"BEF_PREM") + Gn·1{y < k}`.
The Thiele recursion the check asserts is

    ( res_pp_at(y,"BEF_PREM") + Gn·1{y < k} ) · (1 + i)
        = q₁(12y)·B(12y) + (1 − q₁(12y))·res_pp_at(y+1,"BEF_PREM")

The *gezillmert* companion subtracts the unamortised Zillmer balance,

    res_zill_pp_at(y, timing) = res_pp_at(y, timing) − z·k·G · [ Σ_{u=y..k−1} v^(u−y)(p₁(u)/p₁(y)) ] / ä

which is **`−z·k·G` at `y = 0`** — negative from the first day, exactly as mechanic 10 describes, and
back to zero at expiry. Whether a negative individual reserve must be floored at zero for
balance-sheet purposes — the *Nullstellung* question — was **not established** [R21] [REG-R54]
(research gap 11), and because the model publishes no balance-sheet reserve, the question does not
reach its cash flows.

### What `result_cf()` publishes

Indexed by the 0-based **month** `t`, contiguous from `12·duration_init` to `proj_len() − 1`, in this
order:

    pols_if, premiums,
    claims_death, claims_lapse, claims_maturity,
    expenses, commissions, net_cf, liability_cf

The premium column is the amount **collected in the month**, so on an annual *Zahlweise*
eleven rows in twelve carry a zero in it. `result_cf_annual()` sums the frame into policy years,
indexed by the contractual 1-based `policy_year`, with `pols_if` the count at the **start** of the
year — a **regrouping of the same numbers and never a second projection**, which is what lets the
annual worked example below stay annual and still be asserted cell by cell.

`premiums` is the **billed** stream, the money collected, as in every product. The **guaranteed**
stream is the cell `prem_charged_inst_pp` on the in-force and no column: carrying both is required
by the product — a model that knows one premium cannot represent a German RLV [R6] — and
`check_prem_split()` closes the two, so the statement needs no column to skip.

`prem_rebate_inst_pp` is the *Beitragsverrechnung* between the two premiums, already netted off
`premiums`, and `commissions` is a column of its own here, where frlib's `TD_FR_S`
counts it inside the expense total. On the annual-*Zahlweise* model points the monthly and the annual
grid agree exactly on two columns of `result_cf_annual()` — `pols_if` and `premiums`
— because an annual instalment is collected on the anniversary and weighted by the
anniversary in-force under either grid. They do **not** agree on `claims_death` or `expenses`, which
fall where they happen rather than at the anniversary, and so not on `net_cf`; on a fractionated
point not even the premium column agrees.

`liability_cf` is the eleventh column (the eight result columns of the schema build stand behind it, below) and is `−net_cf(t)` exactly: `net_cf` is income-positive, the
library-wide sign, and the outgo-positive orientation a valuation layer wants is published beside it
rather than left to a reader to flip. It was added to the list at the model stage, because the
conventions suite reads the identity **off the frame** — a model that publishes a `liability_cf`
cells and omits the column fails `test_net_cf_is_income_positive`. `expenses` **excludes**
`commissions` here, which is its own column, and `net_cf` subtracts the two separately.

**The Todesfallbonus.** Where `surplus_use = todesfallbonus` the surplus is not netted against the premium: `beitragsverrechnung_rate()` is 0, as for `none`, so the customer pays the full *Bruttobeitrag* and `premiums` equals the column of the same point with `none`. A death pays the sum insured raised by the share `death_bonus_share()`, `max(0, risk_bonus_pct)`: `benefit_death_pp(t) = benefit_paid_pp(t) (1 + share)`, which reaches `net_cf` through `claims(t, "DEATH")`. The bonus is not guaranteed and in no reserve: `benefit_pp`, the tariff premium, the reserve and the paid-up sum are computed without it. The column `surplus_death_bonus(t)` is the bonus part of the month, `benefit_paid_pp(t) share pols_death(t)`, an of-which figure that `net_cf` does not deduct again. On `beitragsverrechnung` and `none` the share is 0 and nothing changes; at `risk_bonus_pct = 0` the use computes as `none`. The values `bonus` and `ansammlung` still raise `ValueError("invalid surplus_use")`.

**The result columns of the schema build.** Behind the columns above, `result_cf()` carries eight further columns, in this order: `res_tariff`, `zzr`, `claims_rider`, `prem_deferred_cf`, `claims_advance`, `claims_surrender`, `prem_guaranteed` and `surplus_death_bonus`. They are the result columns the schema of the result tables gives this product class (`docs/vorbau.md`), and **every one is zero in every month except `surplus_death_bonus` where `surplus_use = todesfallbonus`** (see "The Todesfallbonus"): no formula computes the others yet. None of them enters `claims`, `net_cf`, `liability_cf` or a `check_*` identity, and a sum over the frame's months adds zero for each. `res_tariff`, `zzr`, `claims_rider` and `prem_deferred_cf` are cells of the core, which holds the result quantities several product classes carry (`docs/core.md`, "The outputs and checks"); `claims_advance`, `claims_surrender`, `prem_guaranteed` and `surplus_death_bonus` are cells of this tariff alone, and the schema gives their names only; the description below is set right against the catalogue of the class the schema cites (`docs/vorbau.md`, "What stays open"). `res_tariff` and `zzr` are balances or counts and not flows; how an annual view takes them is settled by the commit that first computes one. One of the columns meets a statement of these notes: the guaranteed premium stream is the cell `prem_charged_inst_pp` and no column, as said above; `prem_guaranteed` is the schema's column for it and holds nothing of it while it is zero. The columns the frame had before keep their names and their order.

| Column | The quantity it is to hold; zero until a formula computes it |
|---|---|
| `res_tariff` | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | The *Zinszusatzreserve* at month t |
| `claims_rider` | The benefits of the riders (*Zusatzbausteine*) in month t |
| `prem_deferred_cf` | The deferred premiums (*Stundung*) of month t and their back payment |
| `claims_advance` | The death benefit paid in advance and the partial benefits of month t: on a terminal illness, a severe illness, a severe accident injury, long-term care |
| `claims_surrender` | The small surrender value paid in month t where the paid-up minimum sum is missed |
| `prem_guaranteed` | The guaranteed gross premium (*Bruttobeitrag*) of month t, beside the billed one in `premiums` |
| `surplus_death_bonus` | The *Todesfallbonus* paid from surplus in month t: the bonus part of `claims_death`, an of-which figure, 0 unless `surplus_use = todesfallbonus` |

### The published `check_*` identities

Five, each with a per-`t` residual companion `check_*_resid(t)`, each returning a `bool` over all
`t`, and all five called on **every** model point by the conventions suite.

| Check | Identity | Why it earns its place |
|---|---|---|
| `check_net_cf()` | On `result_cf()` row `t`: `net_cf = premiums − claims_death − claims_lapse − claims_maturity − expenses − commissions`, every term read from the published frame | delib's first ruling: the headline number is reconciled in code, not only in prose — and by a different route from `net_cf`'s own, which subtracts the kind-less `claims(t)` subtotal, so the check crosses both the cells-to-frame boundary and the `claims(t, kind)` dispatch |
| `check_pols_roll_fwd()` | `pols_if(t+1) = pols_if(t) − pols_death(t) − pols_lapse(t) − pols_maturity(t)`, and the three exits sum to `pols_if_init()` | The decrement roll-forward and its closure |
| `check_prem_split()` | On the instalments, `prem_charged_inst_pp(t) = prem_inst_pp(t) + prem_rebate_inst_pp(t)`, and on the annual amounts likewise, with `0 ≤ prem_rebate_inst_pp(t) < prem_charged_inst_pp(t)` in a month an instalment is due inside the paying term and all three zero in every other month | The product's signature identity, at every `t` and every *Zahlweise* — and, since the conversion, in every month rather than only at the anniversary |
| `check_res_roll_fwd()` | The Thiele recursion above, per **policy year**, plus `res_pp_at(0) = 0` and `res_pp_at(n) = 0` | The reserve mechanic 11 says a naive implementation gets wrong |
| `check_no_cash_value()` | `claims(t,"LAPSE") = 0` and `claims(t,"MATURITY") = 0` at every `t` | A statutory fact [R2] [R3] [R8], checked on every model point rather than asserted in prose |

Two further identities are **scalar rather than per-period** and are therefore asserted in
`tests/test_risikolebensversicherung_de.py` instead of published as `check_*` cells: the first-order
premium equivalence `G·ä = A + z·k·G + β·G·ä + γ·Γ`, and the surplus equivalence
`v_d·G·ä = decl_scale·surplus_share·(1 − κ)·A`. Forcing a scalar identity into a per-`t` residual
would mean inventing a per-period decomposition the product does not have, which is worse than
putting it in the test module and saying so.

---

## Monthly processing order

For `t = t0 … 12n − 1`, in exactly this order. Steps 1 to 3 change only at an anniversary; the rest
run every month.

1. Set `duration(t) = t // 12`, `policy_year(t) = duration(t) + 1` and
   `x(t) = issue_age + duration(t)` (and `x₂(t)` where `lives = 2`). If `t ≥ 12n`, stop.
2. Read the schedules at `policy_year(t)`: `f(t)` from `benefit_schedule.csv` (or, for `linear_fallend`, as `(n − policy_year(t) + 1)/n`, and, where `loan_repay_rate > 0`, as the loan's balance `loan_plan_factor(policy_year(t))`), `u(duration(t))` from
   `nvg_schedule.csv`; form `B(t) = S0·f(t)·u(duration(t))`. Both are flat across the policy year.
3. Read the table rates for each life at its own attained age; combine to a first-death rate where
   `lives = 2`, **before** any loading; form the **annual** `q₂(t)` on the policy's own sex and
   `q₁(t)` on the tariff's unisex blend, then the monthly `q₂ᵐ(t) = 1 − (1 − q₂(t))^(1/12)`.
4. **Beginning of month — premium instalment.** For `duration(t) < k`, set the annual
   `prem_pp(t) = G·φ`, `prem_rebate_pp(t) = v_d·G·φ` and `prem_paid_pp(t)` as their
   difference; else all three zero. Where `prem_due(t)`, divide each by `r` to get the instalment;
   else all three instalments are zero. Take `premiums(t) = P_inst(t)·l(t)`.
5. **Beginning of month — expenses on the opening in-force.** Collection `a·P_inst(t)·l(t)` and a
   twelfth of the sum-related admin, `γ·B(t)·(1+π)^duration(t)/12·l(t)`; at `t = 0` **and only where
   `duration_init = 0`**, the acquisition cost and the initial commission; for `duration(t) ≥ 1`, the
   renewal commission on the instalment collected.
6. Apply the § 161 switch tranche by tranche to get `benefit_paid_pp(t)`.
7. **End of month — death.** `pols_death(t) = l(t)·q₂ᵐ(t)`;
   `claims(t,"DEATH") = benefit_paid_pp(t)·pols_death(t)`; claim expense on the deaths. Claimants
   have already paid whatever instalment fell due at step 4 — that is what "premium payment ceases
   at death" means on a grid with premiums in advance **[std]**, and applying a second `(1 − q₂ᵐ)`
   factor to `premiums(t)` charges the rule twice (pitfall 11).
8. **End of month — lapse.** `pols_lapse(t) = l(t)·(1 − q₂ᵐ(t))·wᵐ(t)`; `claims(t,"LAPSE") = 0`.
   Through the whole **final policy year**, `duration(t) ≥ n − 1`, `w` and hence `wᵐ` are 0 **[std]**; elsewhere `w` is the table rate times the premium-shock multiplier `M_shock(t)`.
9. **End of month — expiry.** At `t = 12n − 1` only,
   `pols_maturity(12n − 1) = l(12n − 1)·(1 − q₂ᵐ(12n − 1))`; `claims(12n − 1,"MATURITY") = 0`.
10. Roll forward `l(t+1)` and form `net_cf(t)`.

At `t = 12n − 1` the projection ends with no maturity payment, no tail state and `l(12n) = 0`.

---

## Known modeling pitfalls

These are the specific ways an implementation of **this** product looks right and is wrong. **Each
one becomes a test** in `tests/test_risikolebensversicherung_de.py`.

1. **Confusing the three "netto"s.** *Nettoprämie* (actuarial), *Nettobeitrag*/*Zahlbeitrag*
   (consumer) and *Nettotarif* (distribution) are unrelated [mechanic 4]. Assert what the
   built model actually produces on the anchor —
   `prem_net_level_pp() < prem_pp(0)/φ` and `prem_paid_pp(0)/φ < prem_pp(0)/φ`, i.e. 671,89 € and
   675,70 € both below 826,88 € — and that no cells is named `prem_net_pp` or `nettobeitrag`. **Between
   the billed *Zahlbeitrag* and the actuarial *Nettoprämie* no order holds.** `Gn = A/ä` is struck on
   the first-order rate and the *Beitragsverrechnung* hands back 90 % of a quarter of the risk element:
   the *Zahlbeitrag* sits 3,81 € above `Gn` on the anchor and 105,36 € below it on the smoker point 3
   (1 355,68 € against 1 461,04 €). Asserting either order would be asserting an accident of the loadings.
2. **Carrying only one premium stream.** A model with a single premium cannot represent this product
   [R6]. Assert `prem_pp(t) > prem_paid_pp(t)` at every `t` on model point 1 and
   `prem_charged_inst_pp(t) > prem_inst_pp(t)` in every month an instalment is collected, and
   `prem_charged_inst_pp(t) == prem_inst_pp(t)` on model point 12, where `surplus_use = none`.
3. **Treating the *Zahlbeitrag* as guaranteed.** Only the *Bruttobeitrag* is [R6] [REG-R27]. Assert
   that setting `decl_scale = 0` raises `premiums` to the guaranteed stream at every `t` and changes **no**
   claim, no decrement and no expense other than the collection cost that scales with the billed
   premium.
4. **Inventing a *Rückkaufswert* — and the narrower point that replaced it.** This model pays none
   on lapse or maturity, and asserts so, the only surrender value being the paid-up one of `pup_min_sum`: `claims(t,"LAPSE") == 0.0` and `claims(t,"MATURITY") == 0.0` at every `t` and
   every model point, `check_no_cash_value()` is `True`, and no `av_pp_at`, `surr_value` or paid-up
   cells exist in `Projection`. **What that check does *not* license is the sentence "a German term
   assurance has no surrender value".** No § 169 Abs. 1 duty attaches on *Kündigung* — the *gewiss*
   test, read verbatim [R2] — but the GDV model wording and the Hannoversche AVB both convert to a
   *beitragsfreie Versicherung* and pay a *Rückkaufswert* under § 169, less a *Stornoabzug*, where
   the paid-up sum fails a minimum [S1] [S4]; only Cosmos pays nothing [S3]. The amount is nil or
   nominal in all of them, which is why the model's zero is defensible — as an approximation of a
   small number, not as an identity [R2] [R3] [R8] [S1] [S3] [S4].
5. **Concluding there is no *Deckungskapital*.** A level premium against a rising death rate builds
   one (mechanic 11). Assert `res_pp_at(0,"BEF_PREM") == 0` and `res_pp_at(n,"BEF_PREM") == 0` to
   1e-9, that `res_pp_at(t,"BEF_PREM") > 0` at some interior `t` on the anchor, that
   `res_zill_pp_at(0,"BEF_PREM") == −z·k·G` to 1e-9 (the two are formed by different summations,
   so the tolerance is headroom, even though they agree exactly on the anchor), and that
   `check_res_roll_fwd()` is `True`.
6. **Letting `sex` into the price.** Unlawful in Germany for contracts concluded from 21 December
   2012 — AGG § 33 Abs. 5 confines the derogation to *Versicherungsverhältnisse* "die vor dem
   21. Dezember 2012 begründet werden", and § 20 Abs. 2 leaves no actuarial justification open for
   sex at all [R13] [REG-R34].
   Model points 1 and 2 differ **only** in `sex`: assert their `prem_pp(t)`,
   `prem_paid_pp(t)` and `beitragsverrechnung_rate()` are identical to 1e-12, while their
   `claims_death` totals differ by about a third (8 742,22 € against 6 587,59 €).
7. **Projecting on the first-order table, or pricing on the best estimate.** `q₁` prices, `q₂`
   projects. Assert that `prem_charged_inst_pp` is invariant to `mort_be_factor` while `claims_death`
   is not, and that `mort_rate_tariff(t) / mort_rate(t)` equals `unisex blend / (0.75 × own-sex rate)`
   — 1.164 for a male and 1.560 for a female non-smoker at age 35 on the shipped tables, and moving
   with age — rather than `1/0.75` for both.
8. **Applying the § 161 switch beyond three years, or to the wrong things.** Assert
   `suicide_factor(t) == 1 − suicide_share` exactly for the **first thirty-six months** and `== 1`
   from month 36 on model point 1; that it is `1` at every projected `t` on the in-force point 8
   (`t0 = 144`); and that it touches neither `claims_lapse` nor `claims_maturity`, both of which are
   zero anyway. The window is thirty-six months and not three rows, and because the statute measures
   it in years its boundary falls on an anniversary either way.
9. **Forgetting that the clock restarts for a *Nachversicherungsgarantie* increment.** All three
   retrieved wordings restart it "bezüglich des geänderten oder wiederhergestellten Teils" [S1] [S3]
   [S4], so this is the market's rule and not a modelling convenience. On model
   point 9, in the policy year of and the two policy years after each increase, assert
   `1 − suicide_share < benefit_paid_pp(t)/benefit_pp(t) < 1` strictly — the base tranche out of its
   window and the increment inside it — and that each window opens and closes on an anniversary,
   months 60 to 95 for the first increment.
10. **Mishandling the *Ratenzahlungszuschlag*.** `φ` multiplies the **annual** billed amount, so
    both premium streams and the rebate carry it once, and the instalment is that loaded amount
    divided by `r`. Assert `check_prem_split()` on every model point; that `prem_pp(0)` on
    model point 4 (`monthly`) is exactly `1.05 ×` the same cell recomputed at `annual`; and
    that the twelve instalments of a policy year sum to exactly the year's annual amount — a single
    loading, not one applied to each stream separately and not one applied again to each instalment.
11. **Double-counting premium cessation at death.** Instalments are collected at the beginning of
    the month and claims fall at its end, so a claimant has already paid. Assert
    `premiums(t) == prem_inst_pp(t) * pols_if(t)` exactly, with no `(1 − q₂ᵐ)` factor anywhere. The
    finer grid narrows the error — 0,035 € in the first month against 0,42 € in the first year —
    without removing the trap: there are now twelve times as many chances to apply it.
12. **Running the premium past the *Beitragszahlungsdauer*.** On model point 6 (`k = 12` years,
    `n = 20`) assert `prem_pp(t) == premiums(t) == prem_rebate_pp(t) == 0` for
    `t = 144…239`, while `claims_death(t) > 0` there and `res_pp_at(y,"BEF_PREM")` is falling. The
    boundary is an anniversary, the *Beitragszahlungsdauer* being stated in whole years; the last
    instalment of this `half_yearly` cell falls in month 138.
13. **Hard-coding a constant sum insured.** Two of the three German shapes fall (mechanic 3). Assert
    `benefit_pp(t)` is flat on point 1; falls linearly to `S0/n` on point 4; and on point 5 falls
    **slowly then fast**, `benefit_pp(12) − benefit_pp(0) < benefit_pp(12(n−1)) − benefit_pp(12(n−2))`
    in absolute size — the property a linear schedule gets backwards. And assert that each shape
    steps on the **anniversary** and is flat across a policy year: a declining *Versicherungssumme*
    does not decline monthly because the grid does.
14. **Combining two lives after loading instead of before.** On model point 10 assert
    `Q̃ == q̃_A + q̃_B − q̃_A·q̃_B` exactly and `Q̃ < q̃_A + q̃_B` strictly, and that `q₁` is
    `rf` times the combined **blend**, not the combination of two separately loaded rates.
15. **Returning the *Kostenüberschuss* as well as the *Risikoüberschuss*.** The model returns only
    the mortality margin; the cost result emerges in `net_cf` and stays there. Assert that
    `prem_rebate_inst_pp` is invariant to `expense_collect_prem_inst` and `comm_renew_prem_inst`, while `net_cf` is not.
16. **Taking the whole-market *Stornoquote* as the term-life lapse rate.** Structurally wrong
    [R18] (research gap 13). Assert the **annual** `lapse_rate(t) == 0.06` through months 0–11,
    `== 0.04` through months 12–35 and `== 0.03` from month 36; that `lapse_rate(t) == 0` through
    the whole final policy year while the table's own row for policy year `n` still reads 0.03; and
    that twelve of `lapse_rate_mth` compound back to the year's rate exactly. Spreading the annual
    rate by dividing it by twelve instead would leave the in-force at every anniversary wrong.
17. **Letting `rating_factor` scale the benefit.** A *Risikozuschlag* is a mortality loading, not a
    benefit uplift (mechanic 9). On model point 11 assert `benefit_pp(t)` is invariant to
    `rating_factor` while `prem_pp` and `claims_death` both scale with it, and that the ratio
    `prem_paid_pp(0)/prem_pp(0)` moves by less than one percentage point when `rating_factor`
    goes from 1.00 to 1.75 — the invariance that follows from loading both bases.
18. **Treating the *Über-Kreuz-Versicherung* as a different product.** It is a contracting structure
    with identical cover and identical cash flows; only the *Erbschaftsteuer* outcome changes [R15]
    [REG-R46]. Assert that no model-point column, no cells and no CSV in this product refers to it,
    and that the notes say why.

---

## Policyholder behaviour modelling

All dynamic formulas are **[std]** reference constructions; **there is no German calibration
evidence for any of them** (research gap 13).

- **Base lapse [std].** The duration table above, 6 % / 4 % / 3 %, with `w(n − 1) = 0`. Its whole
  argument is structural: nothing is forfeited by lapsing, exit is frictionless in time as well as in
  money because the *Versicherungsperiode* follows the *Zahlweise* [R8], and the need amortises.
- **Premium-shock lapse [std] (optional module, off in the base run).** The product's distinctive
  behavioural risk is that the insurer can raise the bill without changing a guaranteed term, simply
  by cutting the declaration [R6]. The reference multiplier on `w(t)`:

      M_shock(t) = 1 + λ_s · max( 0, prem_paid_pp(t)/prem_paid_pp(t−12) − 1 )

  with `λ_s = 2.0` **[std]** and base run `λ_s = 0`, so `M_shock ≡ 1`. The ratio is between
  **consecutive renewals** and so reads the annual *Zahlbeitrag* twelve months back, not one: a
  comparison of consecutive instalments would fire on the *Zahlweise* rather than on the
  declaration, and on an annual payer it would divide by a zero bill in eleven months of twelve. It
  is 1 through the whole of policy year 1, which has no preceding bill. It is inert in the base run
  because `prem_paid_pp` is level there — it bites only when `decl_scale` is stressed, which is
  exactly when it should. **A model that raises the *Zahlbeitrag* toward the *Bruttobeitrag* in a
  stress and leaves the lapse assumption unchanged is understating the stress.**
- **Selective lapse [std] (optional module, off in the base run).** Healthy lives can re-underwrite
  into a cheaper contract; impaired lives cannot, so persisters' mortality drifts up:

      q₂_eff(t) = q₂(t) · [ 1 + λ · max(0, w_cum(t) − w_ref) ]

  with `w_ref = 0.25` and `λ = 0.30` **[std]**, base run `λ = 0`. **delib does not model selective
  lapse in the base run** — one basis for stayers and leavers — which is a known simplification and
  pitfall-adjacent rather than a pitfall: it is stated here so it is not discovered.
- **No dynamic surrender, no *Widerruf* decrement, no option take-up.** There is nothing to surrender
  [R2], so the whole of the exit machinery is lapse and a lapse pays nothing; the 30-day § 152
  *Widerrufsfrist* [R8] [REG-R23] sits inside the year-one lapse rate **[std]**; and
  *Nachversicherungsgarantie* and *Dynamik* take-up is **exogenous**, supplied as a schedule rather
  than modelled as a decision, because no event list, cap, window or age limit was established
  (research gap 7).

---

## Worked example

**Configuration.** Model point 1, the anchor cell, in full: `point_id = 1`,
`policy_id = RLV-000001`, `issue_age = 35`, `sex = M`, `smoker = N`,
`sum_assured = 300 000 €`, `policy_term_m = 300`, `prem_term_m = 300`,
`prem_form = regular`, `prem_freq = annual` (`prem_freq_load = 1.000`,
`instalments = 1`), `benefit_schedule_id = konstant` (`benefit_factor = 1.0` at every `t`),
`nvg_schedule_id = keine` (`sum_uplift = 1.0` at every `t`),
`surplus_use = beitragsverrechnung`, `lives = 1`, `issue_age2 = 0`, `smoker2 = -`,
`rating_factor = 1.00`, `duration_m_init = 0`,
`issue_date = 2026-01-01`. Hence `t0 = 0`, `proj_len_y() = 25` and `proj_len() = 300` so the frame
is `t = 0 … 299` **months**, cover to attained age 60, and the annual table below — the monthly
frame summed into policy years by `result_cf_annual()` — is the **entire** projection.

**Assumptions, each tagged.** *Mortality*: the [std] first-order proxy `dav2008t_nr_proxy` of the
table factory, the row `mort_nr_table` **[std]**, at attained ages 35 to 59, and
`mort_be_factor = 0.75` **[std]** of its male rate as the best estimate, so
`mort_rate(0) = 0.75 × 0,000823934 = 0,000617950` and `mort_rate(288) = 0.75 × 0,006557976 = 0,004918482`. *Tariff mortality*: the unisex blend
of the same table's male and female rates with no further loading, `mort_rate_tariff(0) = 0,000719368`
**[std]** (stated at the former mix of 0.50, not re-measured since the change to 0.65 of 2026-11-30), and `unisex_mix_male = 0.65` **[std]** [R13] [REG-R34]. *Interest*:
`rechnungszins = 1,00 %`, a model-point column fixed at conclusion for the whole term (DeckRV § 2 Abs. 2), 1,00 % on every shipped point — the DeckRV ***Höchstzinssatz***, a **ceiling the model adopts as the
rate**; a retrieved carrier prices its term tariff at 0,25 % instead **[R10] [REG-R14] [REG-R15]
[S3]** — used only in the premium equivalence and the first-order reserve and **never** to discount
a published cash flow. *Loadings*: `load_acq_bsum_once = 0.025` of the *Beitragssumme* at the
*Höchstzillmersatz* ceiling **[R10] [REG-R16]**, which bounds the *zillmerbare* part rather than the
whole acquisition cost **[S1] [S3]**, level **[std]**; `comm_acq_bsum_once = 0.020` of the *Beitragssumme* **[std]**;
`load_admin_prem_inst = 0.05` of each *Bruttobeitrag* **[std]**; `load_admin_sum_ann = 0.00030` of the
*Versicherungssumme* a year **[std]**. *Surplus*: `surplus_share = 0.90`, the MindZV minimum
allocation from the *Risikoergebnis* **[R9] [REG-R18]** with the choice of the minimum **[std]**;
`decl_scale = 1.00` **[std]**; `v_max = 0.95` **[std]**; so `v_d` is derived, not assumed.
*Modelled expenses*: `expense_collect_prem_inst = 0.03` of each *Zahlbeitrag* **[std]**;
`comm_renew_prem_inst = 0.010` of each *Zahlbeitrag* instalment from policy year 2 **[std]**;
`expense_infl = 0.02` on the sum-related admin only **[std]**; `expense_claim_pp_once = 250 €` per death
claim **[std]**. *Behaviour*: lapse 6 % in policy year 1, 4 % in policy years 2 and 3, 3 % from
policy year 4, with `lapse_rate ≡ 0` through the whole of policy year 25 because that year ends at
expiry **[std]**, and each annual rate spread to the month at `1 − (1 − w)^(1/12)` **[std]**;
`suicide_share = 0.03` applied to death claims in months 0 to 35, policy years 1 to 3, only **[std]** [R1]
[REG-R26]. *Modules*: premium-shock lapse `λ_s = 0` and selective lapse `λ = 0`, both **off**
**[std]**. No *Nachversicherungsgarantie*, no *Dynamik*, no rider, no premium tax [R16], no
discounting of any published cash flow.

`expenses` below is the total of acquisition, sum-related admin, collection and claim expense;
`commissions` is the initial *Abschlussprovision* plus the *Bestandspflegeprovision*. All amounts in
euros; `pols_if` to six decimals; cash flows to the cent. The **Total** row is summed at full
precision and then rounded, which can differ in the last cent from adding the displayed cells.

**The annual view**, `result_cf_annual()`, indexed by the contractual 1-based policy year, with
`pols_if` the count at the **start** of the year:

| policy year | age | pols_if | premiums | claims_death | expenses | commissions | net_cf |
|---|---|---|---|---|---|---|---|
| 1 | 35 | 1.000000 | 675.70 | 174.82 | 211.25 | 413.44 | −123.82 |
| 2 | 36 | 0.939419 | 634.77 | 178.85 | 103.82 | 6.35 | 345.75 |
| 3 | 37 | 0.901241 | 608.97 | 185.34 | 101.23 | 6.09 | 316.31 |
| 4 | 38 | 0.864569 | 584.19 | 199.21 | 99.09 | 5.84 | 280.05 |
| 5 | 39 | 0.837978 | 566.22 | 209.11 | 97.64 | 5.66 | 253.81 |
| 6 | 40 | 0.812154 | 548.77 | 219.77 | 96.20 | 5.49 | 227.32 |
| 7 | 41 | 0.787068 | 531.82 | 231.20 | 94.78 | 5.32 | 200.52 |
| 8 | 42 | 0.762698 | 515.36 | 243.47 | 93.38 | 5.15 | 173.35 |
| 9 | 43 | 0.739019 | 499.36 | 256.61 | 92.01 | 4.99 | 145.74 |
| 10 | 44 | 0.716007 | 483.81 | 270.69 | 90.64 | 4.84 | 117.63 |
| 11 | 45 | 0.693639 | 468.69 | 285.75 | 89.30 | 4.69 | 88.96 |
| 12 | 46 | 0.671893 | 454.00 | 301.85 | 87.97 | 4.54 | 59.65 |
| 13 | 47 | 0.650747 | 439.71 | 319.04 | 86.65 | 4.40 | 29.62 |
| 14 | 48 | 0.630179 | 425.81 | 337.39 | 85.35 | 4.26 | −1.19 |
| 15 | 49 | 0.610167 | 412.29 | 356.96 | 84.06 | 4.12 | −32.85 |
| 16 | 50 | 0.590692 | 399.13 | 377.82 | 82.78 | 3.99 | −65.46 |
| 17 | 51 | 0.571732 | 386.32 | 400.03 | 81.51 | 3.86 | −99.08 |
| 18 | 52 | 0.553269 | 373.84 | 423.66 | 80.25 | 3.74 | −133.80 |
| 19 | 53 | 0.535282 | 361.69 | 448.78 | 78.99 | 3.62 | −169.70 |
| 20 | 54 | 0.517752 | 349.84 | 475.47 | 77.74 | 3.50 | −206.87 |
| 21 | 55 | 0.500660 | 338.30 | 503.80 | 76.50 | 3.38 | −245.38 |
| 22 | 56 | 0.483989 | 327.03 | 533.84 | 75.25 | 3.27 | −285.33 |
| 23 | 57 | 0.467719 | 316.04 | 565.65 | 74.01 | 3.16 | −326.79 |
| 24 | 58 | 0.451833 | 305.30 | 599.32 | 72.77 | 3.05 | −369.84 |
| 25 | 59 | 0.436313 | 294.82 | 643.80 | 72.40 | 2.95 | −424.33 |
| **Total** | | | **11,301.77** | **8,742.22** | **2,285.57** | **519.70** | **−245.72** |

`claims_lapse(t)` and `claims_maturity(t)` are 0.00 at every `t` and are omitted for width; both are
required columns of `result_cf()` and `check_no_cash_value()` asserts them. `liability_cf(t) =
−net_cf(t)` is omitted for the same reason — it is the last column with its sign turned over.

**The monthly view**, the twelve months of policy year 1 on `result_cf()` — the shape the annual
grid could not show. Month 0 collects the whole year's *Zahlbeitrag*, this cell being an `annual`
payer, and bears the acquisition cost and the initial commission; the other eleven collect nothing
and carry a death claim and a twelfth of the sum-related admin charge:

| t | pols_if | premiums | claims_death | expenses | commissions | net_cf |
|---|---|---|---|---|---|---|
| 0 | 1.000000 | 675.70 | 14.99 | 131.14 | 413.44 | 116.13 |
| 1 | 0.994806 | 0.00 | 14.91 | 7.47 | 0.00 | −22.39 |
| 2 | 0.989638 | 0.00 | 14.83 | 7.44 | 0.00 | −22.27 |
| 3 | 0.984498 | 0.00 | 14.76 | 7.40 | 0.00 | −22.15 |
| 4 | 0.979384 | 0.00 | 14.68 | 7.36 | 0.00 | −22.04 |
| 5 | 0.974297 | 0.00 | 14.60 | 7.32 | 0.00 | −21.92 |
| 6 | 0.969236 | 0.00 | 14.53 | 7.28 | 0.00 | −21.81 |
| 7 | 0.964202 | 0.00 | 14.45 | 7.24 | 0.00 | −21.70 |
| 8 | 0.959194 | 0.00 | 14.38 | 7.21 | 0.00 | −21.58 |
| 9 | 0.954211 | 0.00 | 14.30 | 7.17 | 0.00 | −21.47 |
| 10 | 0.949255 | 0.00 | 14.23 | 7.13 | 0.00 | −21.36 |
| 11 | 0.944324 | 0.00 | 14.15 | 7.09 | 0.00 | −21.25 |
| **Year 1** | 1.000000 | **675.70** | **174.82** | **211.25** | **413.44** | **−123.82** |

The **Total** row is summed **at full precision, then rounded**, which is not the same as adding the
twenty-five displayed annual cells: `premiums`
11 301,77 € against 11 301,78 €, `claims_death` 8 742,22 € against 8 742,23 €, `net_cf`
−245,72 € against −245,73 €. Only `expenses` and `commissions` agree.
**Assert the full-precision totals**; a test that adds the rounded rows tests the rounding.

### What the monthly grid moved, and what it did not

The annual-step figures, the annual recursion run on the model's own annual rates, are kept here as the cross-check.
**Unmoved**, because they are annual constructions the conversion never touched: `ä = 21,8620690`,
`A = 14 688,968504 €`, `Γ = 6 558 620,69 €`, `G = 826,875656 €`, `Gn = 671,892881 €`,
`v_d = 0,18282785`, the *Zahlbeitrag* 675,699758 €, the whole *Deckungskapital* including its
4 557,39 € peak, and `pols_if` at **every policy anniversary** — the column above is the annual
recursion's to the last displayed digit, and to 4e-15 across all fourteen model points.

**Moved**, and that is the reason for the finer grid:

| | annual grid | monthly grid |
|---|---|---|
| `claims_death` total | 8 860,00 € | **8 742,22 €** |
| `expenses` total | 2 314,24 € | **2 285,57 €** |
| `net_cf` total | −392,18 € | **−245,72 €** |
| policy year 1 `net_cf` | −131,35 € | **−123,82 €** |
| crossover to negative | policy year 14 | policy year 14 |
| deaths / lapses over the run | 0,02959013 / 0,53624315 | **0,02919630 / 0,53663698** |
| expiries | 0,43416672 | 0,43416672 |
| model point 4 (`monthly`) `premiums` | 4 103,62 € | **4 038,47 €** |

Death claims fall because a claim now falls in the month of death rather than at the year end, so
it is borne by a block that has decremented for part of the year — except in the final policy year,
where lapse is zero under both grids and the year's deaths are therefore identical. Expense falls
because a twelfth of the admin charge accrues each month on that month's in-force. The premium
columns are unchanged on the ten annual-*Zahlweise* points and lower on the four fractionated ones,
where instalments after the first are collected on a block that has already lost lives: 0,94 % less
on the `half_yearly` point 6, 1,65 % less on the `monthly` point 10. And the closure identity's
**total** is unchanged at 1,00000000 while its **split** moves, deaths and lapses now interleaving
month by month instead of the whole year's lapses being taken after the whole year's mortality.

### Independent checks

Three cells rebuilt a different way, and three closure identities. Every figure below is arithmetic a
reader can follow with a calculator from the tagged assumptions above; none of it reads a cell of the
model.

***1. The premium engine, from the equivalence rather than the closed form.*** The equivalence is
`G·ä = A + z·k·G + β·G·ä + γ·Γ`, and at `G = 826,875656 €` its two sides are

    G·ä    = 826,875656 × 21,8620690   = 18 077,212628
    A                                  = 14 688,968504
    z·k·G  = 0,025 × 25 × 826,875656   =    516,797285
    β·G·ä  = 0,05 × 18 077,212628      =    903,860631
    γ·Γ    = 0,00030 × 6 558 620,69    =  1 967,586208   sum = 18 077,212628

The *Beitragsverrechnungssatz* then follows from the *Zahlbeitrag* section's one-line identity
**without forming `G` at all**: the risk share of the gross premium is
`1 − 0,05 − 2 484,383493/18 077,212628 = 0,81256822`, so
`v_d = 0,90 × (1 − 0,75) × 0,81256822 = 0,225 × 0,81256822 = 0,18282785`, the model's
`beitragsverrechnung_rate()` to eight decimals, and
`prem_paid_pp(0) = 0,81717215 × 826,875656 = 675,699758 €`. Two things follow. The surplus share
and the margin share multiply to 0,225, so the *Zahlbeitrag* is
"the *Bruttobeitrag* less 22,5 % of its risk element". And the derivation runs on `κ`, `β`, `γ`, `z` and
`k` and never touches the mortality **level** — which is why moving the level moves both premiums
together and leaves the ratio nearly still.

***2. The first month `t = 0`, rebuilt from the table rate up.*** At attained age 35 the male
non-smoker table rate is `0,000176 + 2,30561459064e-05 × 1,1³⁵ = 0,000176 + 0,000647933884 = 0,000823933884`, the **annual**
rate is `q₂(0) = 0,75 × 0,000823933884 = 0,000617950413`, and the **monthly** rate
applied is `q₂ᵐ(0) = 1 − (1 − 0,000617950413)^(1/12) = 0,000051510459` — twelve of which compound
back to exactly `q₂(0)`, which is the whole reason the conversion leaves the in-force at every
anniversary alone. Policy year 1 is inside the § 161 window, so a claim pays `0,97 × 300 000 = 291 000 €`, giving
`claims_death(0) = 291 000 × 1,000000 × 0,000051510459 = 14,989543` (table: 14.99). The expense
line is four numbers and only one of them is large:

    acquisition net of commission  (0,025 − 0,020) × 25 × 826,875656   = 103,359457
    sum-related admin, one twelfth 0,00030 × 300 000 × 1,02⁰ / 12      =   7,500000
    collection, on the instalment  0,03 × 675,699758                   =  20,270993
    claim expense                  250 × 0,000051510459                =   0,012878   = 131,143327

with `commissions(0) = 0,020 × 25 × 826,875656 = 413,437828 €` on its own line, and
`675,699758 − 14,989543 − 131,143327 − 413,437828 = +116,129059 €`. **The first month's largest
outgo is the initial commission**: alone it is 61 % of the premium collected that month, and the eleven months that follow collect nothing, which is why an
early lapse hurts on a contract that pays nothing on lapse. Summed over policy year 1 the twelve
months give `−123,815288 €`, the annual table's first row.

***3. The third policy year, rebuilt through two decrement steps***, reading nothing from the
recursion. Twelve months of `(1 − q₂ᵐ)(1 − wᵐ)` collapse to the annual `(1 − q₂)(1 − w)`, so
`l(12) = [(1 − 0,000051510459)(1 − 0,005143)]¹² = 1 × (1 − 0,000617950413) × (1 − 0,06) =
0,93941913`; with `q₂(12) = 0,75 × 0,000888727273 = 0,000666545455` and `w = 0,04`,
`l(24) = 0,93941913 × (1 − 0,000666545455) × (1 − 0,04) = 0,90124124` — both the figures the
annual-step recursion gives. With `q₂(24) = 0,75 × 0,000960000000 = 0,000720000000` spread over policy year
3's twelve months, the deaths of that year total `0,000636911178` and
`claims_death = 291 000 × 0,000636911178 = 185,341153` (table: 185.34). Using the contractual
300 000 € here gives 191,07 € — a 3 % overstatement that runs for three years and then disappears,
the kind of error a totals-only test misses.

***Closure 1 — the decrements account for the whole policy.*** Over the three hundred months:
deaths **0,02919630**, lapses **0,53663698**, expiries **0,43416672**, total **1,00000000** =
`pols_if_init()`, and `pols_if(300) = 0` exactly, which is what lets `result_cf()` stop at
`proj_len() − 1 = 299`. The expiring cohort is the annual-step recursion's own figure to the last digit,
lapse being zero through the final policy year under either grid. The split between deaths and
lapses is **not** — 0,02959013 and 0,53624315 on the annual grid — because the two decrements now
interleave month by month, each eroding the exposure the other works on. Keeping the table's own 3 %
in the final policy year instead would give 0,54969 and 0,42114, and **no cash flow moves either
way**.

***Closure 2 — the § 161 wedge is the only thing between claim events and claim amounts.*** Expected
claim events at the contractual sum are `300 000 × 0,02919630 = 8 758,890523 €` against claims paid
of `8 742,219979 €`. The difference is **16,670544 €**, which is exactly
`0,03 × 300 000 × 0,00185228264 = 9 000 × 0,00185228264 = 16,670544 €`, the deaths of the **first
thirty-six months** — policy years 1 to 3. So the *Selbsttötung* switch is the **only** thing
standing between events and amounts on this cell — no lapse pays, no expiry pays, the schedule is
flat. An implementation applying the switch to every month, or to a lapse, or over the wrong window
breaks this while leaving every total plausible.

***Closure 3 — the cash flow statement, which is `check_net_cf()`.*** At full precision,
`11 301,766358 − 8 742,219979 − 2 285,569201 − 519,698494 = −245,721316 €`. Note which columns are
**not** in it: the guaranteed stream, `prem_charged_inst_pp` on the in-force, does not enter, and the
rebate `prem_rebate_inst_pp` is already netted off `premiums` and must not be subtracted again. That
ambiguity is why delib requires `check_net_cf()` of every model.

***And the reserve mechanic 11 says a naive implementation gets wrong.*** On **policy-year**
arguments, the *Deckungskapital* being an annual construction:
`res_pp_at(0,"BEF_PREM") = 0` exactly, `res_pp_at(25,"BEF_PREM") = 0` exactly, and the interior peaks
at **4 557,39 €** in policy year 15 — **1,52 % of the sum insured**. The Thiele step at the peak:
`(4 557,392907 + 671,892881) × 1,01 = 5 281,578646` against
`0,00252203736 × 300 000 + (1 − 0,00252203736) × 4 536,408429 = 5 281,578646`. The *gezillmerte*
companion opens at `−516,797285 € = −z·k·G`: negative from the first day.

***What the sign of the total means, and what it does not.*** `net_cf` sums to **−245,72 €** here
and to **+1 938,76 €** on model point 2, the same cell with `sex = F`. Neither is a profit measure —
the stream is undiscounted, the tariff was struck at 1,00 % on no-lapse survivorship, and no reserve
is held against the later years — but the *difference* is the unisex cross-subsidy the law requires:
the tariff prices a 65/35 blend (the totals of this section were stated at 0.50 and are not re-measured since the change of 2026-11-30), the declaration returns 90 % of the margin measured against that
blend, and a male life then claims about 14 % more than the tariff's own best estimate while
paying, to the cent, the same premium as a female one. The book average is positive; the anchor
alone is not, and the model is meant to show that rather than hide it.

### Variant — the declaration withdrawn (`decl_scale = 0`)

The product's largest policyholder risk, and the one § 163 VVG does **not** govern. Selected rows of
model point 1 on the annual view, with the **Total** row covering all twenty-five years:

| policy year | age | pols_if | premiums | claims_death | expenses | commissions | net_cf |
|---|---|---|---|---|---|---|---|
| 1 | 35 | 1.000000 | 826.88 | 174.82 | 215.79 | 413.44 | 22.83 |
| 2 | 36 | 0.939419 | 776.78 | 178.85 | 108.08 | 7.77 | 482.09 |
| 3 | 37 | 0.901241 | 745.21 | 185.34 | 105.32 | 7.45 | 447.10 |
| 13 | 47 | 0.650747 | 538.09 | 319.04 | 89.60 | 5.38 | 124.06 |
| 24 | 58 | 0.451833 | 373.61 | 599.32 | 74.82 | 3.74 | −304.26 |
| 25 | 59 | 0.436313 | 360.78 | 643.80 | 74.38 | 3.61 | −361.01 |
| **Total** | | | **13,830.34** | **8,742.22** | **2,361.43** | **543.47** | **2,183.22** |

`pols_if`, `claims_death` and the guaranteed stream are **identical to the last bit** at every `t`. What moves
is `premiums`, 11 301,77 € → 13 830,34 €, a **22,4 % increase in the customer's bill for no change
whatever in cover**, and with it the two flows that scale with the billed premium: `expenses`
+75,86 € (collection at 3 %) and `commissions` +23,77 € (renewal at 1 %). `net_cf` goes from
−245,72 € to +2 183,22 €. **No § 163 procedure, no *Treuhänder*, no right of objection**, because no
guaranteed term has moved — and it is a one-row change in `param_tariff_type.csv`. The stress runs with the
premium-shock lapse module **off**, so the table shows the mechanical effect alone; switching
`shock_lapse_lambda` on is what a stress of this shape should carry, and its omission is why the
base run's `λ_s = 0` is stated rather than assumed.

### Variant — the second premium form (`single`, model point 7)

The same engine at `k = 1`: 50 M N, 100 000 € `konstant`, ten years' cover, a single
*Einmalbeitrag*, annual mode, participating. With `ä = 1` exactly the equivalence collapses to
`G = (A + γ·Γ)/(1 − β − z) = (3 630,903608 + 282,871783)/0,925 = 4 231,108531 €`, and
`Gn = A/ä = A = 3 630,903608 €`; `v_d = 0,19308257`, so the customer pays 3 414,16 € once, in month
0 and nowhere else:

| policy year | age | pols_if | premiums | claims_death | expenses | commissions | net_cf |
|---|---|---|---|---|---|---|---|
| 1 | 50 | 1.000000 | 3,414.16 | 203.88 | 153.24 | 84.62 | 2,972.41 |
| 2 | 51 | 0.937968 | 0.00 | 211.20 | 28.69 | 0.00 | −239.88 |
| 3 | 52 | 0.898320 | 0.00 | 221.37 | 28.06 | 0.00 | −249.43 |
| 4 | 53 | 0.860155 | 0.00 | 240.39 | 27.57 | 0.00 | −267.96 |
| 5 | 54 | 0.831986 | 0.00 | 254.68 | 27.24 | 0.00 | −281.92 |
| 6 | 55 | 0.804521 | 0.00 | 269.86 | 26.91 | 0.00 | −296.77 |
| 7 | 56 | 0.777731 | 0.00 | 285.94 | 26.58 | 0.00 | −312.53 |
| 8 | 57 | 0.751587 | 0.00 | 302.99 | 26.25 | 0.00 | −329.24 |
| 9 | 58 | 0.726059 | 0.00 | 321.02 | 25.92 | 0.00 | −346.94 |
| 10 | 59 | 0.701120 | 0.00 | 344.84 | 25.94 | 0.00 | −370.79 |
| **Total** | | | **3,414.16** | **2,656.16** | **396.41** | **84.62** | **276.96** |

`claims_death`, `expenses` and `net_cf` each drift against their rounded cells by one cent (2 656,16 € against 2 656,17 €, 396,41 € against 396,40 €, 276,96 € against 276,95 €). Three things
this form shows that the level form does not. **The shape inverts** — one large inflow then nine
years of pure outgo, against a level-premium cell that is thin and positive early and thin and
negative late. **The renewal commission and the collection cost stop with the premium**, so
`commissions(t) = 0` from month 12 while `claims_death(t)` runs to expiry — the arrangement
`check_prem_split()` also guards on model point 6, where an *abgekürzte Beitragszahlungsdauer* pays
its last instalment in month 138 against twenty years of cover. **And `v_d` is higher, 0,19308257 against
0,18282785**, because with one premium instead of twenty-five the Zillmer charge is 25 ‰ of a much
smaller *Beitragssumme*, so the risk share of the gross premium is larger.

The form is a **[std]** construction and no German standalone RLV in the corpus is written on it (the
out-of-scope *Restschuldversicherung* is, and it is a different product sold a different way). It is
here because it exercises the premium engine at `k = 1`, **not** as evidence of a market form.

### What the conversion to a monthly step changed in these notes

The model was moved from an annual grid to a monthly one after these notes were written, and the
sentences that stopped being true were restated rather than left standing. What changed here:

1. **The frame.** `t` counts policy months, `proj_len() = 12 · policy_term`, and the worked example
   is now **two tables** — the twelve months of policy year 1 on `result_cf()`, and the whole run
   summed into policy years by `result_cf_annual()`, which is the view every figure the notes quote
   is stated on. The annual grid's own totals are kept beside them as the cross-check.
2. **The two speeds.** `mort_rate` and `lapse_rate` stay the **annual** rates this document
   tabulates; `mort_rate_mth` and `lapse_rate_mth` are what the recursion applies, each
   `1 − (1 − r)^(1/12)` **[std]**. That geometric form, rather than dividing by twelve, is what
   makes the in-force at every anniversary identical to the annual-step model's.
3. **Nothing annual moved.** The first-order equivalence and the *Deckungskapital* take policy-year
   arguments and are bit-identical; so do the *Versicherungssumme* schedule, the *Nachversicherungs-*
   *garantie* steps, the § 161 windows, the *Beitragszahlungsdauer* and the expense inflation, all of
   which step on the anniversary.
4. **The *Zahlweise* became real.** A modal *Zahlbeitrag* is collected in instalments on its own
   cycle instead of whole at the anniversary, so the four fractionated model points collect
   0,94 %–1,65 % less over the run. That is the premium-cessation rule biting where an annual grid
   could not express it, and § 168 VVG's *Versicherungsperiode* being modelled rather than
   approximated — the one approximation the annual grid had to declare, now gone.
5. **The totals the timing moved.** Death claims 8 860,00 € → 8 742,22 €, expenses 2 314,24 € →
   2 285,57 €, `net_cf` −392,18 € → −245,72 € on the anchor, and +1 821,75 € → +1 938,76 € on model
   point 2. The crossover to a negative policy year stays at policy year 14.
6. **The closure identity's split.** Deaths and lapses now interleave month by month, so the anchor
   reads 0,02919630 deaths and 0,53663698 lapses against 0,02959013 and 0,53624315; the expiring
   cohort 0,43416672 and the total 1,00000000 are unchanged.
7. **The premium-shock module reads twelve months back**, `prem_paid_pp(t)/prem_paid_pp(t−12)`,
   because the comparison is between consecutive renewals and not between consecutive instalments.

### What the model stage changed in these notes

Six corrections, each made because the built model disagreed with a sentence written before it
existed, and in each case the model was right. Nothing in the model was changed to fit a sentence.
**The figures of this list are those of the model stage**, whose mortality basis was a second-order
proxy file of the product, loaded by a *Sicherheitszuschlag* `m = 1,25` for the tariff; the list
after it says what the table factory put in their place.

1. **Pitfall 1's ordering was inverted.** It asked for `prem_net_level_pp() < prem_paid_pp(0)/φ`; the
   model gives 1 084,80 € against 733,01 €, the other way round, because `Gn` is struck on the
   **loaded** first-order rate and 90 % of that loading comes back as *Beitragsverrechnung*.
2. **`mort_rate_tariff / mort_rate` is 1,6875 for a male and 3,375 for a female**, not 1,5 and 3,0: the
   unisex blend of a proxy whose female rate is half the male one is `0,75 × q̃(M)`. Corrected in
   *The two-order split* and in pitfall 7.
3. **`result_cf()` publishes eleven columns**, `liability_cf` added (and, since the schema build, eight result columns behind them): the conventions suite reads
   `net_cf(t) = −liability_cf(t)` off the frame, so publishing the cells without the column fails.
4. **The `decl_scale = 0` uplift is 74,0 %**, not "roughly 75 %"; it is a ratio of premiums and the
   monthly grid leaves it where it was.
5. **The smoker premium ratio is 2,007** on the built model against the research file's 2,04, and the
   *Bruttobeitrag* 1 275,41 € against that scale's 1 316 € — both because the research construction
   used a zero *Rechnungszins* and the model uses the real 1,00 %. Both figures stand.
6. **Pitfall 5's `res_zill_pp_at(0,"BEF_PREM") == −z·k·G` is asserted to 1e-9**, as headroom: on
   the shipped calibration the two summations agree exactly.

The sensitivity the notes predicted before the model existed came out of it unaltered: moving `m`
from 1,0 to 1,5 moves the *Bruttobeitrag* 1 146,33 € → 1 404,05 €, **+22,5 %**, and the
*Zahlbeitrag* 711,63 € → 754,34 €, **+6,0 %** — mechanic 5's 23 % and 6 %, reproduced from the
mechanic rather than assumed.

### What the switch to the table factory changed in these notes

The death rates were moved from a file of the product to the model-wide table factory, with the
values decided in the values package of epic-table-factory on 2026-11-18. What changed here:

1. **The mortality basis.** Two **first-order** proxy tables by smoker status, `dav2008t_nr_proxy`
   and `dav2008t_r_proxy`, named by the rows `mort_nr_table` and `mort_r_table`, stand where the
   second-order file, the model-point column `mort_table_id` and the row `mort_load_first` stood.
   Six input CSVs are left and none holds a death rate; `param_table_keys.csv` names only tables of the factory and holds no rate; the model-point column `mort_table_id` the schema build added later is read by no formula.
2. **No *Sicherheitszuschlag* parameter.** The tariff rate is the unisex blend times the rating
   factor; the best estimate is `mort_be_factor = 0,75` of the own-sex table rate. So
   `mort_rate_tariff / mort_rate` is 1,164 for a male and 1,560 for a female at age 35 and moves with
   age, where the model stage had 1,6875 and 3,375 at every age.
3. **The margin share of the declaration is `1 − mort_be_factor` = 0,25**, where the model stage had
   `m/(1+m)` = 0,5556. On the anchor `v_d` is 0,18282785 and `Zahl / Brutto` 0,817172, against
   0,42527476 and 0,574725: the ratio follows from the margin share and the MindZV's 90 % and is not
   calibrated to a target. That it stands above 0,57 is decided, not a defect.
4. **Pitfall 1 asserts no order between the *Zahlbeitrag* and the *Nettoprämie*.** On the anchor
   `Gn` 671,89 € < *Zahlbeitrag* 675,70 € < `G` 826,88 €, on the smoker point 3 the *Zahlbeitrag* is
   the lower of the two; correction 1 of the model stage, which had 733,01 € < 1 084,80 € <
   1 275,41 €, describes that stage.
5. **Every figure of the worked example and its variants was recomputed from the model**: the anchor's
   `net_cf` −245,72 € against −644,78 €, model point 2's +1 938,76 € against +4 252,82 €, the
   `decl_scale = 0` uplift 22,4 % against 74,0 %, the first month's `net_cf` +116,13 € against
   −108,90 €, the *Deckungskapital* peak 4 557,39 € against 7 553,29 €.
6. **Sensitivity 1 is stated on `mort_be_factor`**, the model's own margin parameter; the range of
   `m` the research file argues stays what it was, a statement about the market.

---

## The sum on its plan

The sum of a month is one cell, `plan_sum_pp(t)`: the level `sum_level_mth(t)` times the factor of the plan of the month, `benefit_factor(t)`; `benefit_pp(t)` adds the *Nachversicherungsgarantie*, `benefit_paid_pp(t)` the § 161 tranches. The plan is the point's `benefit_schedule_id`, which leads over `tariff_id`, and from the agreed change `schedule_change_m` on the plan of the hook `benefit_schedule_next()`, the point's own plan until a rule names another. The level is `sum_assured` (with the core's changes) where `sum_current_init` is 0; above 0 it is the level that gives the stated sum at the valuation date. A policy year without a row of its plan refuses the point with a `ValueError` naming `benefit_schedule_id`, the plan and the year. **The loan.** Where the model point's `loan_repay_rate` is above 0, the sum follows the repayment plan of an annuity loan instead of the table: `benefit_schedule_factor(schedule, year)` returns `loan_plan_factor(year)` as its first step, and reads no row of `benefit_schedule.csv`, so the point's `benefit_schedule_id` is not looked up and raises no refusal. With `i = loan_rate_agreed()` the agreed interest rate, `τ = loan_repay_rate()` the agreed rate of repayment, and `j = year − 1 − repay_free_m() // 12` the years of repayment completed before policy year `year`, the balance at the start of the year, as a share of the loan sum, is

    j ≤ 0:  1
    i = 0:  1 − τ j
    i > 0:  g − (i + τ)(g − 1)/i,  g = (1 + i)^j

floored at 0 (`max(·, 0.0)`). The annual instalment `(i + τ)` times the loan sum stays the same every year; in the repayment-free years the balance stands, and afterwards it falls each year by the instalment less the interest on the balance. Once the loan is repaid the sum is 0 and the contract runs on to its end at that sum. The factor is flat across the policy year, as every plan's is. Where `loan_repay_rate` is 0, which is every shipped point, the plan is read as before. The plan's factor enters `benefit_factor(t)` and so the benefit, the premium, the equivalence, the reserve and the paid-up sum, which read `benefit_schedule_factor` alike (`docs/core.md`, "The sum on a plan and the paid-up term assurance").

## The paid-up contract

A contract `paid_up` at the valuation date, or from the agreed `pup_m` (`pup_start_mth() = pup_m() - 1`), pays no premium from the month of the *Beitragsfreistellung* `pup_start_t()` on and insures the paid-up sum `pup_sum_pp()` on the course of its plan, `pup_sum_pp() x benefit_factor(t)`, without further *Nachversicherungsgarantie*. The paid-up sum is the first-order reserve of the paying contract at the start of that month, less the deduction `pup_deduction_pp()`, over the first-order value there of the death benefit per 1 EUR of sum on the plan's factors. The deduction is the euro amount `pup_deduction_pp` of the tariff type plus the share `charge_surr_av_once` of that reserve, 40 % in `param_tariff_type.csv` (a *Setzung*, the tariff's choice: 40 % of the *Deckungskapital* at the month of the *Beitragsfreistellung* is deducted and the other 60 % buy the paid-up sum), plus the arrears set off at the conversion, `arrears_setoff_pp()` (see the arrears below). The deduction is no payment and enters no payment flow; it lowers the reserve that a later surrender value reads. The item is named after the cost-parameter convention of `docs/core.md`, "Parameter names" (category `charge`, kind `surr`, base `av`, period `once`); the tariff and `res_pp_at` stay those of the paying contract, and the reserve on the month grid (`res_tariff`) values the paid-up contract from that month on. A paid-up sum below the minimum `pup_min_sum` ends the contract in that month with the reserve less the deduction as its surrender value, the further exit `pup_surrender` paid into `claims_surrender`. `pup_min_sum` is 2 500 EUR in `param_tariff_type.csv` (a *Setzung*, decision of 2026-11-30, the minimum below which the paid-up contract ends with its reserve less the deduction; § 165 Abs. 1 VVG). `pup_deduction_pp` is 0.0 there as a euro amount, and the share `charge_surr_av_once` applies only where a *Beitragsfreistellung* is in the frame. The shipped points 8 and 22, with `pup_m` 144, become paid-up in the frame; where their `pup_sum_pp()` is below 2 500 EUR they end in that month with the surrender value, which is intended. `check_no_cash_value()` still asks for no surrender value on a point without a *Beitragsfreistellung*, and on a point with one it asks only for lapse and maturity at zero, so it is unchanged. The earlier statement that § 165 and § 166 collapse into nil is the tariff's choice of the minimum, which the rule now sets.

The paid-up sum of a contract that is already `paid_up` at the valuation date is a Bestandswert. Where the model point states `paid_up_si_init` above 0, that column is the paid-up sum `pup_sum_pp()` of the contract, the sum the Bestandsführung holds, and it is not derivable from the conclusion data; the reserve of the paying contract at the valuation month is not used for it. This follows the Kapitallebensversicherung (`paid_up_si_init()`, decision of 2026-11-26). The rule applies only where `prem_status` is `paid_up` at the valuation date and `pup_start_t()` is the valuation month `t_start()`. On a point with `paid_up_si_init` 0 and on a point not `paid_up` at the valuation date the derived sum stands, so the neutral point changes nothing. The reserve of the paid-up contract is computed on that sum, so in the valuation month it is no longer equal to the reserve of the paying contract; that is intended. `pup_sum_pp()` still feeds `pup_surrendered()` against `pup_min_sum`, and the surrender value `pup_surrender_pp(t)` stays the reserve less the deduction.

A contract in `arrears` at the valuation date pays no premium and becomes `paid_up` after `arrears_m_to_paid_up` months (2 in `param_tariff_type.csv`, a *Setzung*, the value of the Kapitallebensversicherung; the insurer terminates after the *Mahnung*, §§ 166 and 165 VVG): `arrears_paid_up_m()` overrides the core's hook -1 and reads the item, so `prem_status_mth` is `arrears` in the first two months from `duration_m_init()` and `paid_up` from the third, and `prem_free_start_mth()` is `duration_m_init() + 2`; `pup_start_t()` reads it and the paid-up sum comes from the reserve of that month, less the deduction, as for an agreed *Beitragsfreistellung*. The reserve of that month is that of the paying contract, and the arrears are set off against the paid-up sum (§ 165 Abs. 3 VVG; as in the Kapitallebensversicherung): the deduction `pup_deduction_pp()` includes `arrears_setoff_pp()`, the core's sum of the arrears set off at the conversion, in full before the *Beitragsverrechnung*. That sum is the arrears of the valuation date, `arrears_stock_init_pp()` = `arrears_pp_init`, plus, where the contract is `arrears`, the instalments `arrears_due_inst_pp(t)` that fall due in the months up to the conversion and are not paid. Each of those is the gross instalment `prem_gross_level_pp_mth(start) prem_freq_load_mth(start) / instalments_mth(t)` of the policy year, in a month of the premium term with an instalment due and the state `arrears`; `prem_pp(t)` is not read, since it is 0 in the arrears. The set-off lowers the paid-up sum, `pup_sum_pp()`, and the surrender value of a paid-up contract that misses the minimum, both floored at 0; the reserve, `res_pp_at`, of the paying contract is unchanged to first order. On a point not `arrears` with `arrears_pp_init` 0 the set-off is 0.0. Simplest solution chosen: the period counts from the valuation month of the point, not from the due date of the first missed instalment. On a point that is not `arrears` nothing changes.

The reserve before the month of an agreed *Beitragsfreistellung* is the reserve of the paying contract. The deduction is no flow of the reserve, so the recursion of the core would carry the reduced value of the month `pup_start_t()` back into every month before it; the product therefore overrides the core's hook `res_survival_pp(t)`: in the month `pup_start_t() - 1`, and only there, it returns `pup_reserve_pp() - pup_sum_pp() pup_unit_value()`, the reserve the paid-up contract lacks against the paying one in its first month (the deduction; where the paid-up sum is 0.0, the whole reserve of the paying contract, negative or not). The core sets that amount at the end of the month for the policies that stay in force, so `res_tariff_pp(t)` is the reserve of the paying contract in every month before `pup_start_t()` and falls to `pup_sum_pp() pup_unit_value()` in that month, as it does at once on a point that is `paid_up` at the valuation date (decision of the owner of 2026-12-08: an agreed future event does not change the reserve before it). The amount is no payment: it stands in `res_flow_terms` and so in `res_tariff` and `zzr` alone, in no other column and in no check. The cell is 0.0 where `pup_start_t()` is not after `t_start()` or not before `proj_len()`, so on a point without a *Beitragsfreistellung* and on a point `paid_up` at the valuation date nothing changes; `res_prem_pp`, `res_death_pp`, `pup_sum_pp`, `res_paying_values` and the cells of the reinstatement are as before, they read `res_paying_values()` and `pup_sum_pp()`, not `res_tariff_pp`.

## The deferral with back payment

A contract `deferred` at the valuation date, or with an opening stock `deferred_prem_pp_init` above 0, runs a stock of deferred premiums (`docs/core.md`, "The status and the phases"). The product overrides the core's two hooks: `deferral_stock_init_pp()` is the column `deferred_prem_pp_init`, and `deferral_due_inst_pp(t)` is the *Zahlbeitrag* instalment `(prem_pp(t) - prem_rebate_pp(t)) / instalments_mth(t)` in a month of the premium term in which an instalment is due and the state is `deferred`, else 0.0. The stock is accrued monthly at `(1 + int_rate("res")) ** (1/12)` where `deferral_interest` is 1, else not; from the end of the deferral it is repaid in `deferral_instalments_left` equal monthly amounts (0: one amount in the first month), the last one clearing it, and the back payment `prem_deferred_cf(t)` is the repayment per policy times `pols_prem(t)`, which `net_cf` adds as income. Simplest choice: the repayment is collected in every month of its window, whatever the *Zahlweise*. A point not deferred and without opening stock repays nothing. The shipped point 20 (`paying`, stock 200, 12 instalments) repays its stock in the 12 months from the valuation date, not in one amount, since `deferral_instalments_left` is 12; with interest, the sum is higher by the interest. A pause settled as a deferral is the hook `deferral_from_pause()`, true where `pause_effect` is `premium` and `False` elsewhere; see "The premium pause that is repaid".

## The premium pause that lowers the benefit

A contract `paused` at the valuation date with `pause_m_left() > 0` and `pause_effect` `benefit` (the neutral value of the column, which acts only in the pause) or `reserve` pays no premium in the pause (`prem_flows`) and keeps the full sum in it. In this product `reserve` is the same calculation as `benefit` (decision of the owner, 2026-11-30): the missed instalments are missing from the reserve and the benefit follows it. Nothing is paid back and the premium `prem_gross_level_pp()` stays as it was; from the end of the pause, `pause_benefit_end_mth() = duration_m_init() + pause_m_left()` (-1 where the rule does not hold), the sum falls so that premium and benefit are equivalent again: the new sum is the old one less `pause_missed_pp()`, the *Zahlbeitrag* instalments `(prem_pp(t) - prem_rebate_pp(t)) / instalments_mth(t)` of the pause months from the valuation date without interest, over `pause_unit_value()`, the first-order value per 1 EUR of sum at the end of the pause (the loop of `pup_unit_value()` from that month, `res_mort_mth`, `benefit_factor(12 duration(t))`, discount at `int_rate("res")`). `pause_sum_cut_pp() = pause_missed_pp() / pause_unit_value()` is the cut in euros of sum on the course of the plan, 0.0 where the value is not above 0. `benefit_sum_pp(t)` and `res_death_pp(t)` of the paying contract subtract `pause_sum_cut_pp()` times the factor of the plan from the end of the pause on, not below 0; the paid-up branch of both and `res_paying_values()` stay, so a later *Beitragsfreistellung* computes on the sum without the cut. `pause_effect()` reads the column; any other value (`term`, `fund`, …) and every point that is not `paused` change nothing and raise no error. Simplest choices: the state is read at the valuation date (`is_prem_paused(t_start())`), and the rule counts on `prem_pp(t)` giving the annual premium in a year whose main due date lies in the pause. The column `pause_m_used_init` is not read.

## The premium pause that is repaid

A contract `paused` at the valuation date with `pause_m_left() > 0` and `pause_effect` `premium` pays no premium in the pause (`prem_flows` is false there) and keeps the full sum and the reserve of the paying contract (no sum cut, no change of `benefit_sum_pp` or `res_death_pp`). The instalments that fall due in the pause are not lost: they are a stock of deferred premiums, paid back after the pause without interest in equal monthly amounts over the rest of the premium term (decision of 2026-11-30). The product overrides the core's hooks as follows, each with its reason in the docstring:

- `deferral_from_pause()` is true where `pause_effect()` is `premium`, else `False`. The pause then runs through the core's deferral stock, and the other values of `pause_effect` change nothing.
- `deferral_due_inst_pp(t)` also returns the instalment `(prem_pp(t) - prem_rebate_pp(t)) / instalments_mth(t)` in a month of the premium term with an instalment due in the state `paused`, where `deferral_from_pause()` holds.
- `deferral_pause_repay_months()` is `prem_term_m() - duration_m_init() - pause_m_left()`, the months from the end of the pause to the end of the *Beitragszahlungsdauer*, at least 1. The repayment window thus ends with the premium term.

The back payment is `prem_deferred_cf(t)`, the repayment per policy times `pols_prem(t)`, which `net_cf` adds as income; it does not enter `premiums`. Simplest choice: the stock accrues without interest during the pause (`deferral_growth_mth()` is 1.0 there) and the repayment is collected in every month of its window, whatever the *Zahlweise*. The pause effect `premium` does not touch the sum; a point not `paused`, or paused with another `pause_effect`, changes nothing and raises no error. The column `pause_m_used_init` is not read.

## The increases and their waiting period

The tranches of the *Nachversicherungsgarantie* are increases of the core's form: `sum_increases()` gives the steps of `nvg_schedule.csv` as pairs `(12 s + 1, u(s) - u(s - 1))`, and `sum_uplift(t)` adds the shares of the increases held in month t to the share `u(0)` of the base cover, the core's `sum_increase_factor`. The § 161 switch of `benefit_paid_pp(t)` runs tranche by tranche, each on its clock in months: the base cover from `suicide_clock_base_mth()`, the month of `suicide_clock_start_m` or, for 0, the contract date `contract_date_offset_m`, and each increase from the month it is insured, `increase_tranches(t)`; inside the period of a tranche its share is paid at `1 - suicide_share`. A further increase is a pair added to the hook (`docs/core.md`, "The increases and the waiting period").

## The guaranteed insurability increase

From the policy month `nv_m` on, where `nv_m` is above 0, `nv_sum` is above 0.0 and the sum insured `sum_assured` is above 0.0, the sum rises by the increase `nv_sum` as a share of the sum of the base cover at issue, `nv_sum / sum_assured`. The product's hook `sum_increases()` gives this as one further pair `(nv_m, nv_sum / sum_assured)` behind the steps of the plan, so the increase is a tranche of its own:

- The sum of the month, `benefit_pp(t)` and `benefit_paying_pp(t)`, carries the increase from `nv_m` on, and follows the course of the plan (`benefit_factor`): where the plan's sum falls, the increase falls with it.
- The tranche has its own § 161 VVG window of three years from its month on its own clock in months (`increase_tranches(t)`); `benefit_paid_pp(t)` switches it at `1 - suicide_share` inside that window, and the base cover and the steps of the plan keep their own windows.
- The tariff `prem_gross_level_pp()` reads the sums of all policy years, so the *Bruttobeitrag* is struck again over the whole term with the increase. This is intended and follows the steps of the plan; the reserve, the net premium, the acquisition cost and the *Beitragssumme* stay as they were struck at conclusion, as for the other sums of the plan.
- An increase of a month before the valuation date is held as well, with its own window (`increase_held`).
- In a month free of premium the paid-up sum is not increased by it (the paid-up contract takes no further increase).

The increase is not priced by a separate charge and is not re-struck by a risk loading. The column `nv_end_age` is read by no formula; the event's end age, the cap and the number of occasions are not modelled. Where `nv_m` or `nv_sum` is 0, or `sum_assured` is 0.0, no pair is added and nothing is raised. Its basis is `docs/core.md`, "The increases and the waiting period", rule 1.

Open point: `nv_m` and `nv_sum` are now read by a formula of this product, and the product's entry in the list of carried columns of the test helpers is not yet extended by them; that list is not part of this change.

## The advance benefits

An advance or partial benefit falls at the core's rate `adv_benefit_rate_mth(t)`, 0.0, among the policies in force and ends no contract; it pays the death benefit still open, `adv_benefit_pp(t)`, into `claims_advance`, which `net_cf` subtracts. Under the effect `reduce`, the neutral value of `adv_benefit_effect()`, the sum `benefit_pp(t)` is lessened by what was paid; under `credit` the sum stays; in both the death pays `benefit_paid_pp(t)` less the advances paid, not below 0. The counter `adv_benefit_count(t)` starts at `adv_benefit_count_init` (`docs/core.md`, "The advance benefits").

## The change of the smoker status

From `smoker_change_m` on, `smoker_next` and `occupation_next` hold: the hooks `smoker_changes()` and `occupation_class_changes()` give the core's `smoker_mth(t)` and `occupation_class_mth(t)`, and the second-order rate `mort_rate_base(t)` reads the table of the status of the month through the keyed access. The tariff, the premium and the reserve keep the status at conclusion; how the premium changes is a later rule (`docs/core.md`, "The change of the smoker status and the occupation class").

## The change of the premium frequency

From the policy month `change_m` on, the *Zahlweise* is `prem_freq_next` (a key of `prem_freq_table.csv`), where `change_m` is 0 for never and `prem_freq_next` is `-` for no change. The product's hook `prem_freq_changes()` returns the pair `(change_m, prem_freq_next)` on that condition and `()` otherwise, and it returns `()` on a single premium, which has no frequency to change. The hook does not test whether the month lies before the valuation date; the core's `event_value` leaves a past change without effect. The core's cells of the month, `prem_freq_mth(t)`, `instalments_mth(t)`, `prem_cycle_mth(t)` and `prem_freq_load_mth(t)`, then hold the new frequency.

The change has the following effects, and nothing else moves:

- The annual *Bruttobeitrag* `prem_pp(t)` and the annual *Beitragsverrechnung* `prem_rebate_pp(t)` carry the *Ratenzahlungszuschlag* of the new frequency from the policy year in whose first month the change is in effect, `prem_year_start_mth(t)`. A change inside a policy year takes effect with the next policy year.
- The instalments `prem_charged_inst_pp(t)` and `prem_rebate_inst_pp(t)` divide the annual amount by the instalments of the new frequency, and `prem_due(t)` follows the rhythm of the new frequency (`is_instalment_due(t)`, every `prem_cycle_mth(t)` months from the main due date) from the month of the change on.
- The reserve, the net premium, the acquisition cost and the sum insured stay as they were struck at conclusion; the premium is not re-struck and no fee is charged.

On the neutral values (`change_m` 0 or `prem_freq_next` `-`) nothing changes, and no error is raised. A single premium is not affected: the rule is not in force there, and its loading stays 1.0. `prem_freq_mth(t)` raises `ValueError` only where a change is agreed with a frequency the table has no row for. Its basis is `docs/core.md`, "The agreed events", rule 4.

## The premium adjustment

From the policy month `prem_adj_m` on, the level annual *Bruttobeitrag* is the premium of the conclusion, `prem_gross_level_pp()`, times `prem_adj_factor`; the *Versicherungssumme* stays. This is a *Neufestsetzung* of the premium under § 163 VVG or an agreed change of the contract. `prem_adj_m` counts policy months from 1, 0 is never, and `prem_adj_factor` is 1.0 on every point where nothing is agreed. The product's hook `prem_gross_level_pp_changes()` returns the pair `(prem_adj_m, prem_adj_factor * prem_gross_level_pp())` where `prem_adj_m` is above 0, and `()` otherwise; the core's cell `prem_gross_level_pp_mth(t)` then holds the adjusted premium from the month of the adjustment on.

The effects follow the premium of the month:

- The annual *Bruttobeitrag* `prem_pp(t)` and the annual *Beitragsverrechnung* `prem_rebate_pp(t)` read `prem_gross_level_pp_mth` at the first month of their policy year, `prem_year_start_mth(t)`. The adjusted premium therefore applies from the policy year in whose first month the adjustment is in effect; an adjustment inside a policy year takes effect with the next one. The instalments `prem_charged_inst_pp(t)` and the *Zahlbeitrag* follow from this annual amount.
- The reserve, the net premium `prem_net_level_pp`, the acquisition cost and the *Beitragssumme* read `prem_gross_level_pp()`, the premium of the conclusion, and stay as they were struck at conclusion.
- The *Beitragsverrechnungssatz* `beitragsverrechnung_rate()` is struck at issue on the same constant and does not move.

The hook does not test whether the month lies before the valuation date; the core's `event_value` leaves a past adjustment without effect. On the neutral values (`prem_adj_m` 0) nothing changes, and no error is raised. Its basis is `docs/core.md`, "The agreed events", rule 4.

## The exchange into a capital-forming insurance

From the policy month `convert_m` on, the contract may be exchanged into a capital-forming insurance of another product class. `convert_m` counts policy months from 1; 0 is never. The exchange is an exit of the contract that is no lapse and no storno. It is a further exit of the product's `exit_other_columns()`, the entry `("convert", convert_rate, convert_pp, "")`, which is present only where `convert_m` is above 0 and falls on or after the valuation date (`event_acts(convert_m())`).

- In the exchange month, `convert_rate(t)` is 1.0 and `convert_pp(t)` is 0.0. The survivors of that month, after its deaths and lapses (`pols_exit_other`), leave at the end of the month, so `pols_if` is zero from the month after on. Until then the premium and the cover run as before; from then on the exchanged policies carry no count, no premium, no benefit and no expense.
- Nothing is paid. The Risikolebensversicherung has no *Rückkaufswert* (see *No cash value, anywhere* in the product's module documentation), and the exchange transfers no capital, so the entry names no result column (`""`). It is recorded as a departure from the stock without a benefit, not as a storno and not as a claim.
- The reserve, the net premium, the acquisition cost and the *Bruttobeitrag* stay as they were struck at conclusion; the exchange does not re-strike the premium.
- On the neutral value (`convert_m` 0) and for an exchange month before the valuation date, no term is added, no cell changes and no error is raised. `convert_m` is read by no other cell of the product.
- The check cells `check_pols_roll_fwd_resid` and `check_pols_roll_fwd` count the exit like any other further exit, so the closure of the three exits and the exchanged survivors still sums to `pols_if_init()`. No check cell is changed.

Its basis is `docs/core.md`, "The account movements and the further exits", rule 2.

## The reinstatement

From the policy month `reinstate_m` on, a contract that is free of premium before that month, `paid_up` at the valuation date or by the agreed `pup_m`, or by the arrears after `arrears_paid_up_m()` months (decision of the owner, 2026-12-02: the reinstatement holds after the arrears too), pays premium again and insures the full sum again. `reinstate_m` counts policy months from 1; 0 is never. Periods, health examination and the number of earlier reinstatements (`paid_up_m_init`, `reinstate_count_init`) are not tested: the event of the model point is agreed and admissible.

- The state. The core's hook `reinstate_start_mth()` (-1, never) is overridden: `duration_mth(reinstate_t())` where `reinstate_t()` is 0 or more, else -1. `reinstate_t()` is -1 where `pup_start_t()` is below 0 or `event_acts(reinstate_m())` is false, else `event_t(reinstate_m())` where that month is later than `pup_start_t()` and before `proj_len()`, else -1. The core's `prem_status_mth` returns `paying` from that month on. `is_pup_mth(t)` holds from `pup_start_t()` to before `reinstate_t()`; it asks the hook, so with the hook at -1 the contract stays paid-up in every cell.
- The benefit. From the reinstatement `benefit_sum_pp`, `benefit_paid_pp` and `res_death_pp` give the sum of the paying contract again (after a pause with an effect on the benefit, the sum cut by `pause_sum_cut_pp()`). After arrears the paid-up sum `pup_sum_pp()` is already cut by `arrears_setoff_pp()`, so the extra premium makes that good.
- The extra premium. `reinstate_unit_value()` is the first-order value of the death benefit per 1 EUR of sum from `reinstate_t()` (the loop of `pup_unit_value()`); `reinstate_prem_annuity()` is the first-order value there of 1 EUR of net premium in each month from `reinstate_t()` with `res_prem_paying_pp(t)` not 0.0, taken backwards from the end of the frame. `reinstate_prem_add_pp() = max(0, res_paying_values()[reinstate_t() - t_start()] - pup_sum_pp() reinstate_unit_value()) / reinstate_prem_annuity()`, per year and policy, 0.0 where `reinstate_t()` is below 0 or the annuity is not above 0.0; it is a net premium and carries no loading. `res_prem_pp(t)` is `res_prem_paying_pp(t)` plus it in a month from `reinstate_t()` that is not paid-up and has a net premium, so the reserve of the core in the month of the reinstatement is `pup_sum_pp() reinstate_unit_value()`, continuous with the paid-up reserve. Where the stub year applies (see "The premium"), `reinstate_prem_annuity()` adds `reinstate_stub_share()`, the premium of the stub year counting as paid in the month `reinstate_t()` like the annual net premium of the tariff; `reinstate_prem_add_pp()` deducts `reinstate_stub_share() prem_net_level_pp("res")` from the gap; and `res_prem_pp(t)` in the month `reinstate_t()` is `reinstate_stub_share() (prem_net_level_pp("res") + reinstate_prem_add_pp())`, so the reserve of the core in that month is still `pup_sum_pp() reinstate_unit_value()`.
- The premium. `prem_gross_level_pp_changes()` adds, where `reinstate_t()` is 0 or more, the pair `(reinstate_m(), prem_gross_level_pp() + reinstate_prem_add_pp())` behind the pair of the premium adjustment where there is one; the extra premium is added to the premium of the conclusion and so replaces an adjustment from that month on (simplest choice). The premium flows from the first policy year whose main due date is `paying` again, with the higher *Bruttobeitrag*; the instalment loading and the *Beitragsverrechnung* are struck on it.
  The stub year: where the month `reinstate_t()` is not the first month of its policy year (`reinstate_t()` differs from `prem_year_start_mth(reinstate_t())`), the contract pays from that month the instalments of the new *Bruttobeitrag* at the remaining due dates of the policy year, not from the next main due date. The new cell `reinstate_stub_share()` is the share of an annual premium due in that stub year: the months `t` from `reinstate_t()` to before `min(prem_year_start_mth(reinstate_t()) + 12, proj_len())` with `is_instalment_due(t)` and `in_prem_term(t)`, over `instalments_mth(reinstate_t())`; 0.0 where `reinstate_t()` is below 0, is the first month of its policy year or is outside the premium term. From `reinstate_t()` to the end of that policy year `prem_pp(t)` and `prem_rebate_pp(t)` read the premium and the loading of the month `reinstate_t()` (`prem_gross_level_pp_mth(reinstate_t()) prem_freq_load_mth(reinstate_t())`, the rebate also with `beitragsverrechnung_rate()` and the surplus of the year) and do not ask the state of the main due date; so in that year the annual premium is not the same over the whole year, and `prem_due`, `prem_charged_inst_pp` and the other instalment cells give the instalment of the new premium at each remaining due date (decision of the owner, 2026-12-04, as in the annuity products that already pay pro rata in the current year). An annual payer has no due date left in the stub year: the share is 0.0 and the premium flows from the next main due date as before. Nothing changes without a reinstatement, with one in the first month of a policy year, or with an annual *Zahlweise*, and no error is raised.
- Unchanged. The tariff reserve per policy year `res_pp_at` is that of the paying contract throughout; the § 161 VVG period does not restart; a contract that misses the minimum sum and leaves with its surrender value (`pup_surrendered()`) has left before the reinstatement. On `reinstate_m` 0, on a point that is not free of premium before the month, and with the core's hook at -1 nothing changes and no error is raised.

Its basis is `docs/core.md`, "The status and the phases", "How a rule uses the form", rule 2.

## The generation of an increase on the basis at inception

An increase of the contract (*Dynamik*, *Nachversicherung*, *Zuzahlung*) that is a row of its own, a slice that is not the *Stammscheibe* (`slice_kind` not `stamm`), with `increment_basis` = `inception` is priced on the basis agreed at conclusion: the core's `tariff_generation()` gives it the generation of the *Stammscheibe*, `contract_slice_value(contract_stamm_slice(), "tariff_generation")`, whatever generation its own row names, so every item and table keyed by generation (`param`, `table_generation`, the table reads) is that of the contract as concluded. With `increment_basis` = `current` it reads its own row's generation. RLV's module is not changed; the rule is the core's and RLV is where it is tested.

- Unchanged. The *Stammscheibe*, every point of a contract of one slice and every shipped point (the schema points that are a second slice state `current`) read their own generation, and no error is raised; `contract_stamm_slice()` raises `ValueError` where a contract has no *Stammscheibe* or more than one, and with it `tariff_generation()` of an increase on `inception` there.
- Simplest choice. The columns of the row other than the generation, `rechnungszins` among them, are read as the row states them; the row of an increase on `inception` states the rate of the contract as concluded itself, the model does not copy it from the *Stammscheibe*.

Its basis is `docs/core.md`, "The contract and its slices", "How a rule uses the form", rule 4.

## Valuation and reserve pointers

This library projects **gross best-estimate-style liability cash flows, undiscounted**, on a declared
grid. The valuation layers consume them and are **cited, never reproduced**.

- **The German statutory *Deckungsrückstellung*.** HGB § 341f requires it to be computed
  prospectively — HGB § 341f Abs. 1 requires the *Deckungsrückstellung* "in Höhe ihres
  versicherungsmathematisch errechneten Wertes ... und nach Abzug des versicherungsmathematisch
  ermittelten Barwerts der künftigen Beiträge (prospektive Methode)", and Abs. 2 adds the
  interest-guarantee test. **The rest of what this paragraph used to attribute to § 341f is not in
  it**: the requirement to use the premium bases with a prudent margin is DeckRV § 5 Abs. 1, whose
  terms are worth having — "Die Ableitung von Rechnungsgrundlagen auf der Basis eines besten
  Schätzwertes genügt nicht" — and the provision for future administration costs where the
  premium-paying period is shorter than the cover period, which is exactly model point 6's situation,
  belongs to the RechVersV, which was **not retrieved** and stays `[unverified]` [R21] [R10]
  [REG-R54]. [S4] gives the carrier-side chain: the reserve is computed "nach § 88 VAG und § 341e und
  § 341f HGB sowie den dazu erlassenen Rechtsverordnungen". The DeckRV caps the *Rechnungszins* at
  the ***Höchstzinssatz*** in force at conclusion (**1,00 %** from 1 January 2025) — a ceiling, not a
  rate: [S3] prices its term tariff at **0,25 %** — and the *Zillmersatz* at **25 ‰ of the *Summe
  aller Prämien***, the rate at conclusion applying for the whole term [R10] [REG-R14] [REG-R15]
  [REG-R16] [S3]. The model's
  `res_pp_at` is the **net, ungezillmert, first-order** reserve and is a **pricing diagnostic**: it is
  not floored, not *gezillmert* and not a statutory provision. The *Nullstellung* question — whether
  a negative individual reserve must be floored at zero — was **not established** (research gap 11),
  and because no reserve of any kind enters `result_cf()`, it does not reach these cash flows.
- **The *Zinszusatzreserve*.** DeckRV § 5 Abs. 3's *Referenzzins* and *Korridormethode* [REG-R17]
  reach this product only nominally: the reserve is small and short-lived, so a reader expecting the
  *Zinszusatzreserve* discussion that dominates `products/kapitallebensversicherung/` and
  `products/klassische_rentenversicherung/` will not find one here, and that is a product fact.
- **The *Überschuss* layer.** The MindZV's minimum allocation binds on the **HGB** accounts and is a
  transfer to the RfB, not a payout [R9] [REG-R18] [REG-R19]; § 139 VAG's *Bewertungsreserven*
  participation and its *Sicherungsbedarf* test are **economically empty** here, the attributable
  amount scaling with a *Deckungsrückstellung* that is nil or nominal [R11] [REG-R9] [unverified].
  The model's `prem_rebate_inst_pp` is the **contract-level** consequence of the allocation, not the
  allocation itself; a reader wanting the RfB mechanics should read
  `products/kapitallebensversicherung/technical-notes.md`.
- **Solvency II best estimate.** Probability-weighted future cash flows discounted at the relevant
  risk-free term structure, plus a risk margin [REG-R1] [REG-R2] [REG-R6], reaching German business
  **through the VAG** rather than directly. `BEL = Σ_t v(t) · liability_cf(t)` over the recursion
  above. **No cost-of-capital rate, contract-boundary rule or standard-formula shock in this library
  was read from a retrieved instrument**, so every such figure would be **[std]**, and none appears
  [R22]. Directive (EU) 2025/2 takes effect 30 January 2027 and nothing here implements a 2027 basis
  [REG-R3].
- **Contract boundary — and here the German product is easier than the French one.** The
  *Bruttobeitrag* is guaranteed for the whole term and the insurer's only unilateral lever is the
  declaration, which is not a repricing of a guaranteed term [R6] [REG-R27]. So there is none of the
  ambiguity `frlib`'s annually revisable *temporaire décès* faces, where the boundary may end at the
  next renewal. The model's posture is the same either way: project to expiry and publish the full
  stream; a boundary-truncated view is a truncation of `result_cf()`, never something baked into the
  projection.
- **IFRS 17.** Fulfilment cash flows plus a contractual service margin, applying to IFRS reporters
  from 1 January 2023 with no German carve-out [REG-R55]. The same expected-cash-flow engine feeds
  it; grouping, CSM and risk adjustment are out of scope. Professional standards sit with the DAV's
  *Fachgrundsätze* and its annual *Höchstrechnungszins* recommendation [REG-R56].

---

## Key sensitivities and model risks

In rough order of leverage for a German term-life block.

1. **The first-order margin, and the reason it is not a lever on the *Bruttobeitrag*.** The level of
   a carrier's *Sicherheitszuschläge* is **not public** — the DAV *Richtlinie* regulates
   the procedure, not the level [R12] (research gap 6), and the research file argues a range of 1.0 to
   1.5 for a loading `m` on a second-order base. This model carries no such loading: its first-order tables set the
   *Bruttobeitrag*, and the margin enters once, as the share `1 − mort_be_factor` = 0.25 the declaration is struck on. Moving `mort_be_factor` from 0.70 to 0.80 leaves the anchor's
   *Bruttobeitrag* at 826,88 € and moves its *Zahlbeitrag* from 645,46 € to 705,93 € (`v_d` 0,2194 → 0,1463) and its death claims from 8 170,96 € to 9 311,86 €:
   the billed premium follows the claims it has to cover, which is the
   reason the *Zahlbeitrag* is derived rather than assumed.
2. **`decl_scale` — the declaration, and the product's largest policyholder risk.** Setting it to 0
   raises `premiums` to the guaranteed stream at every `t`, with **no § 163 procedure, no *Treuhänder* and no
   policyholder remedy** [R6] [REG-R27]. On the anchor that is a **22,4 % increase in the billed
   premium** — 13 830,34 € collected over the term against 11 301,77 € — with no change to any
   benefit and no change to any decrement. Nothing in the corpus bounds how far or how often
   a German carrier has actually moved a declaration on this product (research gap 1), and the
   premium-shock lapse module exists precisely because a stress that ignores the behavioural response
   understates itself.
3. **Mortality level and slope.** Both are **[std]** and unsourced. The level rests on the Setzungen
   of the two proxy tables and on `mort_be_factor`; the slope, 10 % per year of age in the tables' age term, compounds — over model point
   14's 40 years it is worth a factor of about 18 between the first and last year's death rate, so a
   one-point error in the slope is worth far more than a one-point error in the level. The **DAV 2008
   T tables are the intended replacement and are not redistributable** [R12] [REG-R48]; a Destatis
   population table is **not** a substitute without a selection adjustment [REG-R52].
4. **The unisex mix `ω`.** It moves the tariff a great deal — female mortality at these ages is
   roughly half male [unverified] — and **no German carrier discloses its own mix**, which makes it
   one of the largest single sources of unexplained rate spread between carriers [R13] [REG-R34].
   Because the mix enters the tariff and not the projection, it is also the parameter that decides
   how large the cross-subsidy between model points 1 and 2 is.
5. **Lapse.** Nothing in the corpus supports any rate, and the whole-market *Stornoquote* is
   deliberately not used [R18] (gap 13). Cumulative lapse over the anchor's 25 years is large enough
   that the assumption governs how much of the profitable later term is ever reached — and note the
   direction: on a level-premium product the **early** years are the strained ones, so early lapse
   hurts, which inverts the intuition a reader arriving from the French annually-revisable product
   brings with him.
6. **Acquisition cost at the Zillmer ceiling.** The composite assumes a term tariff runs at 25 ‰ of
   the *Beitragssumme*, and a slim direct-channel cost would sit far below it [S3] [S12]. It is the
   single largest year-one cash flow after the premium, it is entirely **[std]**, and it decides
   whether small model points such as point 13 (50 000 €, five years) are viable at all.
7. **The suicide share, and the § 161 window's length.** Worth little in the totals and much in
   correctness: the German window is **three years** against France's one [R1] [`frlib` R1], so the
   parameter carries three times the weight, and an implementation that applies the switch to every
   year, or to a lapse, or that omits the restart on a *Nachversicherungsgarantie* increment, is
   wrong in a way the totals will not reveal.
8. **What the model deliberately cannot represent.** The *Kriegsklausel* is a catastrophe-scenario
   clause and is documented, not modelled; the § 161 mental-illness exception is the ground on which
   German suicide claims are actually litigated [R23] and cannot be a best-estimate switch; selective
   lapse is real and is off by default; and the *Kostenüberschuss* emerges in `net_cf` and is not
   returned, because the MindZV's *übriges Ergebnis* limb carries a different minimum share and the
   research file gives no basis on which to split a German term tariff's expense result [R9]
   [REG-R18]. Each is a stated choice, and each is stated here rather than left to be discovered from
   a number that looks wrong.

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-risikolebensversicherung-r1
[R10]: #delib-risikolebensversicherung-r10
[R11]: #delib-risikolebensversicherung-r11
[R12]: #delib-risikolebensversicherung-r12
[R13]: #delib-risikolebensversicherung-r13
[R15]: #delib-risikolebensversicherung-r15
[R16]: #delib-risikolebensversicherung-r16
[R17]: #delib-risikolebensversicherung-r17
[R18]: #delib-risikolebensversicherung-r18
[R2]: #delib-risikolebensversicherung-r2
[R21]: #delib-risikolebensversicherung-r21
[R22]: #delib-risikolebensversicherung-r22
[R23]: #delib-risikolebensversicherung-r23
[R3]: #delib-risikolebensversicherung-r3
[R5]: #delib-risikolebensversicherung-r5
[R6]: #delib-risikolebensversicherung-r6
[R8]: #delib-risikolebensversicherung-r8
[R9]: #delib-risikolebensversicherung-r9
[REG-R1]: #delib-reg-r1
[REG-R14]: #delib-reg-r14
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R17]: #delib-reg-r17
[REG-R18]: #delib-reg-r18
[REG-R19]: #delib-reg-r19
[REG-R2]: #delib-reg-r2
[REG-R20]: #delib-reg-r20
[REG-R23]: #delib-reg-r23
[REG-R24]: #delib-reg-r24
[REG-R26]: #delib-reg-r26
[REG-R27]: #delib-reg-r27
[REG-R28]: #delib-reg-r28
[REG-R3]: #delib-reg-r3
[REG-R34]: #delib-reg-r34
[REG-R46]: #delib-reg-r46
[REG-R48]: #delib-reg-r48
[REG-R52]: #delib-reg-r52
[REG-R54]: #delib-reg-r54
[REG-R55]: #delib-reg-r55
[REG-R56]: #delib-reg-r56
[REG-R6]: #delib-reg-r6
[REG-R8]: #delib-reg-r8
[REG-R9]: #delib-reg-r9
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->
