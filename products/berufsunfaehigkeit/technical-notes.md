# Technical Notes

**Status:** Draft, 2026-08-29 (access date for every citation: 2026-08-29).

**Scope note.** These notes specify a reference liability cash-flow projection model — model name
**`BU_DE_S`**, **monthly** grid — for the standardized composite German *selbständige
Berufsunfähigkeitsversicherung* defined in `product-spec.md` (same directory). This is not any
single insurer's product. [S#] / [R#] tags refer to the source list in `sources.md` (numbering
carried from `_research/berufsunfaehigkeit.md`; frozen); [REG-R#] tags refer to the cross-product
reference library `references/regulatory-and-actuarial-references.md` (its own R-numbering).
**[std]** marks a standardization introduced for the reference implementation; [unverified] marks a
claim no retrieved document corroborates. Parameter values are identical to those in `product-spec.md`. Cells
names, model-point columns and CSV headers are English `lower_snake_case`; German terms of art keep
their German form in prose.

**Retrieval conditions.** These notes were **drafted with nothing retrieved** — direct HTTP egress
was blocked by an organisation network policy and the session's `WebSearch` budget was exhausted
before this product was reached — and their citations have **since been re-verified against the
primary documents**: the statutes and statutory instruments as canonical XML with each law's *Stand*
recorded, the GDV *Musterbedingungen* and five carrier document sets as PDFs. Of the 43 entries in
`sources.md`, **26 now say `Retrieved: yes` and 17 still say `no`**; where an entry says yes the
document was opened and the passage the entry rests on was read, and where it says no the citation
is still a **pointer, not a certificate** and the number resting on it keeps its [unverified] or
**[std]** tag. The practical consequence for these notes is unusual and is stated once, here:
**every biometric level in this model is [std]**, because the DAV 1997 family and DAV 2008 T are the
property of the Deutsche Aktuarvereinigung, are not public and are not redistributed by delib
[R16] [R17] [REG-R50] [REG-R48]; **every charge level is [std]**, because no
*Produktinformationsblatt* was obtained — not because the disclosure does not exist, which is what
the first draft said and got wrong: VVG-InfoV § 2 requires a German BU insurer to state its
acquisition and administration costs in euro, and it is only the *Effektivkosten* figure that a pure
risk contract does not carry [R12] [S14]; and **the premium itself is [std]**, because no German BU
rate card of any kind was obtained. The *mechanics* below are not [std]. They are the established
German ones, and each now carries a document that was read.

---

## Model scope and conventions

- **Purpose.** Project **gross best-estimate liability cash flows, undiscounted**, for a
  single-policy model point on an expected (probability-weighted) basis: *Bruttobeitrag* income,
  the *Beitragsverrechnung* credited back out of it, *BU-Rente* outgo, the *Wiedereingliederungshilfe*,
  administration expense and *Leistungsbearbeitungskosten*. **Out of scope**, and cited rather than
  computed: discounting; the *Deckungsrückstellung* for active lives and the *Leistungsrückstellung*
  for claims in payment; Solvency II technical provisions and SCR; IFRS 17; and every tax
  [REG-R47] [REG-R1] [REG-R55]. There is **no surrender or paid-up cash flow** — see *No cash value
  is modelled* below.
- **Model structure.** A **four-ledger multi-state chain**: *aktiv* (paying premium, exposed to
  inception, active-lives mortality and lapse) → *leistungspflichtig* (receiving the *BU-Rente*,
  premium-free, exposed to reactivation and to disabled-lives mortality) → a **three-month § 174
  run-off** (still receiving the *BU-Rente*, still premium-free, no longer *berufsunfähig*) → back
  to *aktiv*. Death and lapse are the only absorbing exits. **The return arc is what makes this a
  genuine multi-state model rather than a decrement model**, and it is the structural difference
  from delib's `risikolebensversicherung` [R3] [R16] [REG-R50].
- **Projection frequency.** **Monthly**, matching the *BU-Rente* paid monthly in advance and the
  retail monthly premium [S1]. `t` is the **policy month**, `t = 0, 1, …, proj_len() − 1`,
  **0-based**: `t = 0` is the first projected month — the month of inception for a new-business
  point, the valuation month for an in-force one — and the contractual, 1-based *policy year* is
  derived from it, `policy_year(t) = duration_mth(t) // 12 + 1`, never indexed by. A claim cohort's onset month `t − z` may precede inception; there `policy_year` is floored at 1 and `age` at zero elapsed months.
- **Projection horizon.** `proj_len() = 12 × (cover_end_age − issue_age) − duration_m_init`,
  the **number of projected months** and so the **exclusive end** of the frame: `result_cf()` is
  indexed `t = 0 … proj_len() − 1` and `result_cf().index[-1] == proj_len() − 1`. On the anchor
  cell that is `12 × (67 − 30) = 444` monthly rows, the last of them `t = 443`. Cover ceases at
  attained age `cover_end_age`; the last projected month is the last month of attained age
  `cover_end_age − 1`.
- **Timing conventions [std].** *Bruttobeitrag* and the *Beitragsverrechnung* credit at the
  **start** of the month, and only from the premium-paying population; administration expense at
  the start of the month; the *BU-Rente* and the claim-maintenance cost at the **start** of the
  month, in advance [S1]; all state transitions and the claim-assessment cost at the **end** of the
  month; the *Wiedereingliederungshilfe* at the end of the month in which the run-off completes.
- **Age basis.** *Eintrittsalter*, age last birthday, advancing at the policy anniversary:
  `age(t) = issue_age + duration_mth(t) // 12` **[std]** (product spec, footnote 5).
- **Claim duration.** `z` is **months since the onset of the BU**, `z ≥ 1`; a life whose BU incepts
  at end of month `t` is in duration cohort `z = 1` at the start of month `t + 1`, which is when its
  first *BU-Rente* is due if `karenz_m = 0`. The *Karenzzeit* clock and the *Leistungsdynamik*
  clock both run on `z`.
- **No cash value is modelled.** § 169 VVG through § 176 gives this contract a real *Rückkaufswert*
  and § 165 a real *beitragsfreie BU-Rente* [R8] [R9] [R5] [REG-R28], but both are the release of a
  reserve this model deliberately does not compute. **A lapse removes the policy and pays nothing**:
  there is no `av_pp_at`, no surrender cells, no paid-up state, and `claims(t, "LAPSE")` is
  structurally zero at every `t`. That zero is a scope statement, published rather than implied.
- **No death benefit.** An SBU pays nothing on death, before or during a claim [S1], so there is no
  `claims_death` — `pols_death(t)` is a decrement, not a cash flow. A reader coming from a term-life
  model will look for the column and must not find one.
- **Unisex.** `sex` is a model-point attribute for **decrement and reporting** purposes only. It
  **must not** enter the premium: sex-differentiated pricing has been unlawful in Germany for new
  contracts since 21 December 2012 [R15] [REG-R34]. The first-order basis therefore reads both
  mortality tables as the unisex blend of their two sexes, with the male share `unisex_mix_male`
  0,50, and the inception, reactivation and lapse tables are unisex; the exception is the tariff
  of the generations `1994`, `2000`, `2004`, `2007`, `2008` and `2012`, whose first-order rates
  (active lives and lives in claim) read the insured's own sex, the item `mort_tariff_unisex` 0 in
  `param_keyed.csv` (decision of the owner, 2026-11-30; section "Generations of the own sex"); the
  generations `2013`, `2015`, `2017`, `2022` and `2025` keep the blend at `unisex_mix_male`. The best estimate reads the
  two mortality tables on the model point's own sex. So `sex` moves the projected decrements and
  cash flows and never the *Bruttobeitrag*, and that invariance of the premium is a test.
- **Currency, sign and rounding.** EUR throughout. `net_cf(t)` is **income-positive** (the premium collected +,
  claims and expenses −), with the outgo-positive orientation published as
  `liability_cf(t) = −net_cf(t)`. Intermediates at full double precision; displayed state
  probabilities to six decimals and cash flows to the cent **[std]**. Rounded monthly rows do not
  re-add to displayed totals; totals are sums of unrounded values.

---

## Model point attributes

| Attribute | Type | Meaning | Exercised by |
|---|---|---|---|
| `point_id` | int | Index of `model_point_table.csv`; `Projection.parameters == ("point_id",)` | all |
| `claim_status` | enum {`none`, `claim`, `claim_limited`, `runoff`, `claim_pending`, `au_claim`} | State at `t = 0`: `none` an active life, `claim` a claim in payment, `claim_limited` a claim on a limited acknowledgement, `runoff` the § 174 run-off of a claim that ended ("The opening states and the durations"), `claim_pending` a claim reported and not yet decided, `au_claim` an AU benefit in payment ("The pending claim and the AU benefit") | 7 (`claim`) |
| `issue_age` | int | *Eintrittsalter*, age last birthday at inception | all; 25 – 50 across the table |
| `sex` | enum {M, F} | Decrement and reporting only — **never prices** [REG-R34] | 1 / 2 (the unisex twin) |
| `occupation_class` | str | Key into `occupation_table.csv`; BG1 … BG5 | 1 / 3 (BG1 vs BG4), 5, 8, 9, 11 |
| `bu_rente_mth` | EUR/month | The agreed *BU-Rente* at inception | all; 1 000 – 2 500 |
| `cover_end_age` | int | *Endalter* — the *Versicherungsdauer* ends at this attained age | 8 (60); 67 elsewhere |
| `benefit_end_age` | int | *Leistungsendalter* — the *Leistungsdauer* ends here | 9 (63 against a cover end of 67) |
| `karenz_m` | int | *Karenzzeit*, months of deferment of payment | 5 (6), 8 (3), 13 (12) |
| `annuity_esc_rate` | float p.a. | *Leistungsdynamik*, escalation of the *BU-Rente* **in payment**, on each anniversary of onset | all at 0,02; 12 at 0,00 |
| `benefit_index_type` | enum {`fixed`, `index`} | Whether the *Leistungsdynamik* is the rate of the column or follows an index; on `index` the cell `annuity_esc_rate()` is `param("benefit_index_rate")`, 0,02. Any other value raises `ValueError` naming the column | all `fixed` |
| `premium_form` | enum {`level`, `dynamik`} | Level *Bruttobeitrag*, or *Beitragsdynamik* | 4 (`dynamik`) |
| `dyn_rate` | float p.a. | Effective *Beitragsdynamik*, net of declined increases; read as 0 on the `level` form (the cell `beitragsdyn_rate`) | 4 (0,03) |
| `prem_freq` | enum {`monthly`,`quarterly`,`half_yearly`,`annual`} | Payment frequency; keys `prem_freq_table.csv` | 1 (monthly), 4 (annual), 5 (quarterly), 6 (half-yearly) |
| `prem_current_pp` | EUR p.a. | *Bruttobeitrag* override; **0 = derive by equivalence** | 13 (2 400,00) |
| `beitragsverrechnung` | float | *Zahlbeitrag* / *Bruttobeitrag* | all at 0,70; 13 at 0,55 |
| `rating_factor` | float | *Risikozuschlag* — a multiplier on the *Bruttobeitrag* **only** | 11 (1,50) |
| `au_klausel` | bool | *AU-Klausel* switch | 10 (true) |
| `au_uplift` | float | Inception uplift when the clause is on. **Shipped at 1,00 everywhere** — no source quantifies it (gap 12) | 10, inertly |
| `wiedereingliederung_m` | int | *Wiedereingliederungshilfe*, in monthly *Renten*; 0 = off | all at 6; 12 at 0 |
| `duration_m_init` | int | Elapsed policy months at `t = 0`; 0 for new business | 6 (180), 7 (200) |
| `claim_duration_m_init` | int | Months since onset at `t = 0`, for a `claim` point | 7 (8) |
| `rechnungszins` | float p.a. | *Rechnungszins*, the *Höchstrechnungszins* of 1,00 %: DeckRV § 2 Abs. 1 fixes it at 1 Prozent and § 2 Abs. 2 makes the rate used at conclusion apply for the whole term; the 1 January 2025 commencement is [unverified] [R13] [REG-R14] [REG-R15]; used only in the equivalence | all at 0,01 |
| `policy_id` | str | The carrier's reference of the policy, for reporting. Here the text `BU-` and the `point_id` in six digits | all, derived |
| `tariff_id` | enum {sbu, buz_rente, buz_beitragsbefreiung, staffel, eu, grundfaehigkeit, du, starter, risikobeitrag, schueler, kapital, einmalbeitrag} | The tariff within the product class. Neutral value `sbu` on every point | none |
| `tariff_generation` | enum {1942, 1967, 1987, 1994, 2000, 2002, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2012, 2013, 2014, 2015, 2017, 2018, 2022, 2025} | The tariff generation, a feature of its own and not derived from the year of issue by the model; no formula reads it. Neutral value `2025` of the schema. On the shipped points it is the generation of `generation_table.csv` whose window of issue years holds the point's `issue_year` (decision of the owner, 2026-11-27, "The tariff generations" below): `2025` on every other point, `2012` on points 6 and 19 (issue 2012), `2008` on points 7 and 20 (issue 2011); a schema point carries it from the point it descends from | 6 (2012), 7 (2008), 19 (2012), 20 (2008), through the rows of `param_keyed.csv` for `load_acq_bsum_once` (generations `1994`, `2000`, `2004`, `2007`, `2008`, `2012`, `2013` at 0,040) and for `mort_tariff_unisex` (generations `1994`, `2000`, `2004`, `2007`, `2008`, `2012` at 0) |
| `tariff_tier` | enum {einzel, kollektiv} | Individual or group tariff. Neutral value `einzel` on every point | none |
| `tariff_line` | enum {standard, basis, komfort, premium} | The line of the tariff, from basic to premium cover. Neutral value `standard` on every point | none |
| `layer` | enum {private, basis, riester, direct, reinsured} | The layer of old-age provision the contract belongs to. Neutral value `private` on every point | none |
| `pension_commitment` | enum {none, bolz, bzml} | The form of the occupational pension commitment behind a direct insurance. Neutral value `none` on every point | none |
| `net_tariff` | int, 0 to 1 | 1 for a tariff without acquisition commission, 0 otherwise. Read through `is_net_tariff()`: on `1` the acquisition rate is 5 ‰ of the *Beitragssumme* in every generation and on every sales channel (`acq_bsum_rate()`, `load_acq_net_bsum_once`). Neutral value `0` on every point | none |
| `sales_channel` | enum {standard, makler, direkt} | The sales channel. Read through `sales_channel()`: on `makler` (not a net tariff) the acquisition rate is 40 ‰ of the *Beitragssumme* in every generation (`acq_bsum_rate()`); on `direkt` (not a net tariff) it is 5 ‰ in every generation, and the premium-related cost rises by 2,5 percentage points over the premium term (`acq_run_prem_rate()`, `load_admin_prem_eff()`). `standard` keeps the standard rate. Neutral value `standard` on every point | none |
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
| `issue_year` | int ≥ 0 | Calendar year of issue. Here the valuation year less the completed policy years, `2027 − duration_m_init // 12` | all, derived |
| `issue_month` | int, 1 to 12 | Calendar month of issue. Neutral value `1` on every point | none |
| `birth_year` | int ≥ 0 | Calendar year of birth of the insured life. Here `issue_year − issue_age` | all, derived |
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
| `sum_assured` | number ≥ 0 | The sum insured at issue. Neutral value `0.0` on every point | none |
| `policy_term_m` | int ≥ 0 | The policy term in months; 0 where the class has none. Neutral value `0` on every point | none |
| `prem_term_m` | int ≥ 0 | The premium payment term in months. Neutral value `0` on every point | none |
| `prem_form` | enum {regular, single, combined} | The premium form: regular, single or both combined. Neutral value `regular` on every point | none |
| `prem_gross_level_pp` | number ≥ 0 | The agreed level premium of a year per policy. `0.0` on every point: the premium follows from `prem_current_pp` or from the benefit by the equivalence. A point that states a premium is computed on it, `prem_gross_level_pp()` returning it as it stands, the *Risikozuschlag* in it | none |
| `prem_employer_share` | number, 0 to 1 | The share of the premiums the employer has financed. Neutral value `0.0` on every point | none |
| `premium_pattern_id` | enum {level, steigend_a, fallend_a} | Key of the premium pattern over the term. Neutral value `level` on every point | none |
| `int_step_id` | enum {none, treppe_a, treppe_b} | Key of a stepped technical interest rate. Neutral value `none` on every point | none |
| `payout_plan_id` | enum {none, plan_a, plan_b} | Key of a plan of part payments by date and share. Neutral value `none` on every point | none |
| `benefit_schedule_id` | enum {konstant, linear_fallend, annuitaet_fallend_3pct} | Key of the schedule of the sum insured over the term. Neutral value `konstant` on every point | none |
| `benefit_scale_id` | enum {none, all_or_nothing, delib_std, bahr} | Key of the scale that gives the share of the benefit by degree. Neutral value `all_or_nothing` on every point | none |
| `death_benefit_form` | enum {none} | The form of the death benefit before the annuity starts. Neutral value `none` on every point | none |
| `risk_rider_sum` | number ≥ 0 | The sum insured of a term rider. Neutral value `0.0` on every point | none |
| `rating_add_permille` | number ≥ 0 | Additive rise of the annual *Invalidisierungswahrscheinlichkeit* in per mille: `inc_rate(t)` and `inc_rate_first(s)` rise by this / 1000 after all their factors, capped at 1 (`rating_add_rate()`, `inc_rate_rated()`); the monthly rate follows. Neutral value `0.0` on every point | none |
| `rating_age_shift` | int | Age shift in years for a substandard risk. Neutral value `0` on every point | none |
| `rating_end_m` | int ≥ 0 | Last policy month with the rating; 0 for never ending. Neutral value `0` on every point | none |
| `rating_kind` | enum {none, medical, occupation, both, unknown} | The reason for the rating. Neutral value `none` on every point; read by `rating_kind()`, and on any other value the one-off risk-check cost `rating_acq_pp_once()` applies (150 €, "Charges") | 17 (`medical`, 150 € at conclusion) |
| `accident_rider_sum` | number ≥ 0 | The sum insured of an accidental death rider. Neutral value `0.0` on every point | none |
| `di_waiver` | int, 0 to 1 | 1 where a waiver of premium on disability is insured, 0 otherwise. Neutral value `0` on every point | none |
| `di_rider_annuity` | number ≥ 0 | The annual annuity of a disability rider. Neutral value `0.0` on every point | none |
| `ci_share` | number, 0 to 1 | The share of the sum paid early on a critical illness. Neutral value `0.0` on every point | none |
| `care_rider_annuity` | number ≥ 0 | The annual annuity of a long-term care rider. Neutral value `0.0` on every point | none |
| `survivor_rider_annuity` | number ≥ 0 | The annual annuity of a survivors' rider. Neutral value `0.0` on every point | none |
| `surplus_use` | enum {beitragsverrechnung, bonusrente, ansammlung, fonds, schlussueberschuss, bar} | How the surplus is used before a benefit phase; every use but `beitragsverrechnung` receives the surplus streams in `surplus_credit_pp` ("The surplus on the reserve"), read only where there is a surplus. Neutral value `beitragsverrechnung` on every point | none |
| `surplus_use_next` | enum {beitragsverrechnung, bonusrente, ansammlung, fonds, schlussueberschuss, bar}, or `-` for empty | The use of surplus from the switch month on. Neutral value `-` on every point | none |
| `surplus_switch_m` | int ≥ 0 | Policy month from which the use of surplus changes; 0 for never. Neutral value `0` on every point | none |
| `surplus_use_payout` | enum {none, bonusrente, ansammlung, bar} | How the surplus is used while a benefit is paid. Neutral value `none` on every point | none |
| `av_sur_pp_init` | number ≥ 0 | The accumulated surplus balance per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_si_init` | number ≥ 0 | The bonus sum already allotted at the valuation date. Neutral value `0.0` on every point | none |
| `term_bonus_pp_init` | number ≥ 0 | The terminal bonus entitlement per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_res_pp_init` | number ≥ 0 | The reserve of the bonus per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_annuity_pp_init` | number ≥ 0 | The annual bonus annuity already allotted to a deferred annuity. Neutral value `0.0` on every point | none |
| `risk_bonus_pct` | number ≥ 0 | The bonus on the risk benefit in per cent. Neutral value `0.0` on every point | none |
| `bwr_key_init` | number ≥ 0 | The key by which valuation reserves are allotted, at the valuation date. Neutral value `0.0` on every point | none |
| `sockel_pp_init` | number ≥ 0 | The base amount of the participation in the valuation reserves per policy at the valuation date, set against the allotment. Neutral value `0.0` on every point | none |
| `prem_status` | enum {paying, complete, paid_up, deferred, paused, arrears, waiver, dormant} | The premium side of the contract's status, read by the core's `prem_status_mth`, the state of a month, which `prem_due` asks through `prem_flows`; the state `waiver` lets the premium of the lives not in claim flow, the *Beitragsbefreiung* being the count `pols_prem` (`docs/core.md`, "The status and the phases"). `paid_up` and `dormant` are computed as the paid-up contract ("The paid-up contract"). Here `paying`, and `waiver` on the point in claim; `arrears` converts to the paid-up contract after `arrears_m_to_paid_up` months (2), see "The paid-up contract" | all, derived |
| `av_pp_init` | number ≥ 0 | The account value or reserve per policy at the valuation date. Neutral value `0.0` on every point | none |
| `res_tariff_pp_init` | number | The reserve on the tariff basis per policy at the valuation date; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `res_claim_pp_init` | number ≥ 0 | The reserve of a benefit in payment per policy; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `prem_cum_pp_init` | number ≥ 0 | The premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `topup_cum_pp_init` | number ≥ 0 | The top-ups paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `prem_rider_cum_pp_init` | number ≥ 0 | The rider premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `wd_cum_pp_init` | number ≥ 0 | The withdrawals taken per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_si_init` | number ≥ 0 | The paid-up sum insured at the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_annuity_pp_init` | number ≥ 0 | The paid-up annual annuity at the valuation date. Read by `pup_rente_mth()` where the contract is free of premium at the valuation date (`paid_up` or `dormant`) and the value is above 0: then the paid-up *BU-Rente* is this value divided by twelve ("The paid-up contract"). Neutral value `0.0` on every point | `pup_rente_mth` on a point paid-up or dormant at the valuation date |
| `paid_up_m_init` | int ≥ 0 | Months since the contract was made paid-up. Neutral value `0` on every point | none |
| `reinstate_count_init` | int ≥ 0 | Number of reinstatements up to the valuation date. Neutral value `0` on every point | none |
| `arrears_pp_init` | number ≥ 0 | The premium arrears per policy at the valuation date, read by `arrears_stock_init_pp()` and set off at the conversion into the paid-up contract, `arrears_setoff_pp()` ("The paid-up contract"). Neutral value `0.0` on every point | `pup_rente_mth` on a point paid-up after arrears |
| `deferred_prem_pp_init` | number ≥ 0 | The deferred premiums per policy still owed at the valuation date. Neutral value `0.0` on every point | none |
| `deferral_m_left` | int ≥ 0 | Months the premium deferral still runs. Neutral value `0` on every point | none |
| `deferral_interest` | int, 0 to 1 | 1 where deferred premiums bear interest, 0 otherwise. Neutral value `0` on every point | none |
| `deferral_instalments_left` | int ≥ 0 | Months of repayment of deferred premiums still to come. Neutral value `0` on every point | none |
| `pause_m_left` | int ≥ 0 | Months the premium pause still runs. Neutral value `0` on every point | none |
| `pause_m_used_init` | int ≥ 0 | Months of premium pause already used. Neutral value `0` on every point | none |
| `pause_effect` | enum {benefit, term, reserve, fund, premium, guarantee_new_basis, guarantee_unchanged} | What a premium pause reduces or changes: `benefit` and `reserve` lower the *BU-Rente* after the pause, `premium` repays the pause's premiums without interest after it (section "The premium pause"), every other value changes nothing. Neutral value `benefit` on every point | none |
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
| `pup_m` | int ≥ 0 | The first paid-up policy month, counted from 1; 0 for never: the agreed *Beitragsfreistellung*, read by `pup_start_mth` ("The paid-up contract"). Neutral value `0` on every point | none |
| `bfz_share` | number, 0 to 1 | The share of the contract made paid-up. Neutral value `1.0` on every point | none |
| `reinstate_m` | int ≥ 0 | Policy month of the reinstatement; 0 for never. Neutral value `0` on every point | none |
| `dyn_end_m` | int ≥ 0 | Last policy month with indexation, counted from 1; 0 for never ending. Read with `dyn_rate > 0` (the cell `dyn_steps`): the increases stop after this month, the premium and the insured *BU-Rente* keep the last level. An end, not an event month. Neutral value `0` on every point | none |
| `dyn_form` | enum {premium, benefit} | Whether the indexation is set on the premium or on the benefit. Neutral value `premium` on every point | none |
| `dyn_step_form` | enum {annual, triennial} | The rhythm of the indexation steps. Neutral value `annual` on every point | none |
| `topup_m` | int ≥ 0 | Policy month of the top-up, counted from 1; 0 for never. Neutral value `0` on every point | none |
| `topup_amount` | number ≥ 0 | The amount of the top-up. Neutral value `0.0` on every point | none |
| `topup_effect` | enum {term, benefit, fund, new_slice, prem_buyout, guarantee_new_basis, guarantee_unchanged} | What the top-up raises or changes. Neutral value `benefit` on every point | none |
| `nv_m` | int ≥ 0 | Policy month of the guaranteed insurability increase; 0 for never. Neutral value `0` on every point | none |
| `nv_sum` | number ≥ 0 | The sum or annual annuity of the increase. Neutral value `0.0` on every point | none |
| `nv_end_age` | int ≥ 0 | Age at which the guaranteed insurability ends. Neutral value `0` on every point | none |
| `wd_m` | int ≥ 0 | Policy month of the withdrawal, counted from 1; 0 for never. Neutral value `0` on every point | none |
| `wd_amount` | number ≥ 0 | The amount of the withdrawal. Neutral value `0.0` on every point | none |
| `call_from_m` | int ≥ 0 | Policy month from which the benefit may be called; 0 for never. Neutral value `0` on every point | none |
| `extend_term_m` | int ≥ 0 | Months by which the term is extended. Neutral value `0` on every point | none |
| `extend_m` | int ≥ 0 | Policy month from which the extension holds; 0 for never. Neutral value `0` on every point | none |
| `annuitize_share` | number, 0 to 1 | The share of the capital taken as an annuity. Neutral value `0.0` on every point | none |
| `change_m` | int ≥ 0 | Policy month of an agreed change of the contract; 0 for never. Neutral value `0` on every point | `prem_freq_changes()`, with `prem_freq_next` ("The payment frequency of the month") |
| `prem_freq_next` | enum {annual, half_yearly, quarterly, monthly}, or `-` for empty | The premium payment frequency from the change month on. Neutral value `-` on every point | `prem_freq_changes()` ("The payment frequency of the month") |
| `prem_adj_m` | int ≥ 0 | Policy month of a premium adjustment, counted from 1; 0 for never. Neutral value `0` on every point | `prem_gross_level_pp_changes()`, with `prem_adj_factor` ("The premium adjustment of the month") |
| `prem_adj_factor` | number > 0 | The factor of the premium adjustment. Neutral value `1.0` on every point | `prem_gross_level_pp_changes()` ("The premium adjustment of the month") |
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
| `prem_end_age` | int ≥ 0 | The age at which the premium payment ends; 0 where not used. Here the point's `cover_end_age` | all, derived |
| `karenz_m_left_init` | int ≥ 0 | Months of that waiting time still to run at the valuation date. Neutral value `0` on every point. Read through the core's `karenz_m_left_init()` by `seed_karenz_m_left()` on a `claim` point; carried | none |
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
| `benefit_form` | enum {annuity, waiver_only, lump_sum, annuity_plus_lump} | The form of the benefit: an annuity, the waiver of the premium alone, a lump sum, or an annuity with a lump sum. Neutral value `annuity` on every point | none |
| `host_prem_waived_pp` | number ≥ 0 | The premium of the host contract that is waived in a claim, per policy and year. Neutral value `0.0` on every point | none |
| `disability_degree_init` | number, 0 to 100 | The degree of disability at the valuation date in per cent. Neutral value `0.0` on every point | none |
| `benefit_term_max_m` | int ≥ 0 | The longest benefit term in months; 0 for the payment up to the benefit end age. Neutral value `0` on every point. Read by `benefit_term_max_m()`; carried | none |
| `cover_end_month` | int, 0 to 12 | Calendar month in which the cover ends; 0 for the policy anniversary. Neutral value `0` on every point. Read by `cover_end_month()`; carried | none |
| `benefit_end_month` | int, 0 to 12 | Calendar month in which the benefit ends; 0 for the policy anniversary. Neutral value `0` on every point. Read by `benefit_end_month()`; carried | none |
| `abstract_referral` | int, 0 to 1 | 1 where the insured may be referred to another occupation in the abstract, 0 otherwise. Read by `abstract_referral()`. Where it is 1, `inc_terms_factor()` (both orders) multiplies by `inc_factor_abstract_referral` = 0.95 and `recov_terms_factor()` (best estimate) by `recov_factor_abstract_referral` = 1.10, both items of `param_tariff_type.csv`, Setzung, decision of the owner, 2026-12-08; where it is 0 both cells stay at their value and read no item. Neutral value `0` on every point, where nothing changes and no error is raised | none |
| `concrete_referral_waiver` | int, 0 to 1 | 1 where the concrete referral is waived, 0 otherwise. Neutral value `0` on every point | none |
| `prognosis_m` | enum {0, 6, 36} | The prognosis period in months; 0 for a lasting disability, 36 for three years, 6 today. Read by `prognosis_m()`, which raises `ValueError` naming the column on any other value. Where it is 36, `inc_terms_factor()` (both orders) multiplies by `inc_factor_prognosis_36` = 0.90; where it is 0, by `inc_factor_prognosis_lasting` = 0.80; both items of `param_tariff_type.csv`, Setzung, decision of the owner, 2026-12-08; where it is 6 the cell stays at its value and reads no item. Neutral value `6` on every point, where nothing changes and no error is raised | none |
| `occ_scheme_id` | enum {bg3, bg4, bg5, bg12, scoring} | Key of the scheme of the occupation classes. Neutral value `bg5` on every point | none |
| `occ_code_raw` | str, or `-` for empty | The occupation code as recorded; `-` for none. Neutral value `-` on every point | none |
| `occ_recheck_m` | int ≥ 0 | Policy month of the review of the occupation class; 0 for never. Neutral value `0` on every point | none |
| `trigger_set_id` | enum {standard, ausloeser_a, ausloeser_b} | Key of the list of the benefit triggers. Neutral value `standard` on every point | none |
| `care_benefit_scale_id` | enum {none, pflege_a, pflege_b} | Key of the scale of the share of the annuity per care level; none for none. Neutral value `none` on every point | none |
| `au_m_max` | enum {0, 24, 36} | The longest payment on incapacity for work in months; 0 for none. Neutral value `0` on every point | none |
| `au_m_used_init` | int, 0 to 36 | Months of the payment on incapacity for work used up to the valuation date. Neutral value `0` on every point | none |
| `ci_benefit_m` | int, 0 to 18 | The number of monthly annuities paid on a critical illness; 0 for none. Neutral value `0` on every point | none |
| `benefit_index_type` | enum {fixed, index} | Whether the annuity in payment rises by a fixed rate or with an index. Neutral value `fixed` on every point | none |
| `rating_inc_factor` | number ≥ 1 | The factor of a substandard risk on the incidence; 1 at standard rates. Read by `rating_inc_factor()` (a value below 1 raises `ValueError` naming the column); it multiplies the best-estimate `inc_rate(t)` through `inc_contract_factor()` and acts in the second order only, `inc_rate_first(s)` and the premium untouched (the premium carries `rating_factor`). Neutral value `1.0` on every point, where nothing changes and no error is raised | none |
| `job_change_option` | int, 0 to 1 | 1 where the occupation class may be reviewed on a change of occupation, 0 otherwise. Neutral value `0` on every point | none |
| `extension_option` | int, 0 to 1 | 1 where the cover may be extended, 0 otherwise. Neutral value `0` on every point | none |
| `claim_ack_m_left` | int ≥ 0 | Months a limited acknowledgement of the claim still runs; 0 for none. Neutral value `0` on every point. Read by `seed_ack_m_left()` on a `claim_limited` point alone | none |
| `runoff_m_init` | int, 0 to 3 | Months of the payment after the end of the claim already paid at the valuation date. Neutral value `0` on every point. Read by `seed_runoff_slot()` on a `runoff` point alone | none |
| `recovery_m_init` | int ≥ 0 | Months since the reactivation at the valuation date; 0 for none. Neutral value `0` on every point | none |
| `assist_count_init` | int ≥ 0 | The number of assistance benefits paid up to the valuation date. Neutral value `0` on every point | none |
| `assist_paid_pp_init` | number ≥ 0 | The amount of assistance benefits paid up to the valuation date, per policy. Neutral value `0.0` on every point | none |
| `claim_cause` | enum {unknown, psyche, bewegungsapparat, krebs, herz_kreislauf, unfall, sonstige} | The cause of the claim; unknown where it is not recorded. Read by `claim_cause()`. Where it is not `unknown`, `recov_terms_factor()` (best estimate, reactivation) multiplies by `recov_factor_<cause>`: psyche 0.80, bewegungsapparat 1.20, krebs 0.60, herz_kreislauf 0.90, unfall 1.30, sonstige 1.00, all items of `param_tariff_type.csv`, Setzung, decision of the owner, 2026-12-08; where it is `unknown` the cell keeps its value and reads no item. Neutral value `unknown` on every point, where nothing changes and no error is raised | none |

The rows after the tariff's own columns are the common columns of the schema of the model points (`docs/vorbau.md`; `docs/core.md`, "The schema of the model points"): each of the ten model point tables carries them, the core checks every value against the schema when the table is read, and no formula reads them yet. A row gives the allowed range and the neutral value every shipped point carries, or how the value is derived for the point. The tariff's own columns above them are described in the same form in `schema_columns.csv` of this folder, and the table carries exactly the columns the two descriptions name. The last twenty-seven rows are the columns of the class that the schema build added beside the tariff's own: each stands at the end of `model_point_table.csv` with its neutral value on every point, is described in `schema_columns.csv` of this folder, is checked on reading and is read by no formula yet. `beitragsdyn_rate`, where these notes name it, is no column: it is the cell that gives the column `dyn_rate` as the effective rate, 0 on the `level` form (its row above).

`pols_if_init` is the model-point column read by `pols_if_init()`, **1.0 on every model point**: the
model is a per-policy probability projection, one model point at a time, so `pols_if(0) == 1.0` exactly
and `result_cf()`'s first `pols_if` value is that. A column since phase 3, where it was the literal 1.0.

**The shipped model point table.** Thirteen points of the tariff and the ten schema points behind them, `bu_rente_mth` in EUR per month, `LD` the
*Leistungsdynamik* and `WE` the *Wiedereingliederungshilfe* in monthly *Renten*. Every column not
shown takes its base value (`annuity_esc_rate` 0,02, `premium_form` `level`, `dyn_rate`
0,00, `prem_current_pp` 0, `beitragsverrechnung` 0,70, `rating_factor` 1,00, `au_klausel` false,
`au_uplift` 1,00, `WE` 6, `duration_m_init` 0, `claim_duration_m_init` 0).

| # | claim_status | entry | sex | BG | *BU-Rente* | cover/benefit end | K | what it exercises |
|---|---|---|---|---|---|---|---|---|
| **1** | none | 30 | F | BG1 | 1 500 | 67 / 67 | 0 | **the anchor cell**, monthly mode |
| 2 | none | 30 | M | BG1 | 1 500 | 67 / 67 | 0 | the anchor's **unisex twin** — differs in `sex` and nothing else |
| 3 | none | 30 | F | BG4 | 1 500 | 67 / 67 | 0 | the **occupational factor** — differs from the anchor in `occupation_class` alone |
| 4 | none | 25 | F | BG2 | 1 200 | 67 / 67 | 0 | the second **premium form**, `dynamik` at 3 %, **annual** mode |
| 5 | none | 40 | M | BG3 | 2 000 | 67 / 67 | 6 | *Karenzzeit* 6, **quarterly** mode |
| 6 | none | 30 | F | BG1 | 1 500 | 67 / 67 | 0 | **in-force active**, `duration_m_init` 180, **half-yearly** mode |
| 7 | claim | 35 | M | BG3 | 1 800 | 67 / 67 | 0 | **in-force in claim**, `duration_m_init` 200, `claim_duration_m_init` 8 |
| 8 | none | 50 | M | BG5 | 1 000 | 60 / 60 | 3 | **boundary** — short term, heaviest class, *Endalter* 60 |
| 9 | none | 45 | F | BG2 | 1 500 | 67 / **63** | 0 | **boundary** — *Leistungsendalter* below the *Versicherungsdauer* |
| 10 | none | 33 | M | BG1 | 1 500 | 67 / 67 | 0 | *AU-Klausel* **on** with `au_uplift` 1,00 — an invariance test |
| 11 | none | 38 | F | BG2 | 1 500 | 67 / 67 | 0 | *Risikozuschlag* `rating_factor` 1,50 |
| 12 | none | 30 | M | BG1 | 1 500 | 67 / 67 | 0 | **options off** — `annuity_esc_rate` 0,00, `WE` 0 |
| 13 | none | 50 | F | BG1 | 2 500 | 67 / 67 | 12 | premium **override** 2 400,00 € p.a., `beitragsverrechnung` 0,55, longest *Karenzzeit* |
| 14 | none | 30 | F | BG1 | 1 500 | 67 / 67 | 0 | **Schema point: keys.** Its `tariff_generation` is the generation of its *Beginnjahr*, as on the point it descends from (it carried `2017` until 2026-11-27). Descends from point 1 and is still computed as point 1: no formula reads the columns it sets; as 1 with `policy_id` = `BU-000014`, `tariff_id` = `buz_rente`, `tariff_tier` = `kollektiv`, `tariff_line` = `komfort`, `layer` = `direct`, `pension_commitment` = `bolz`, `net_tariff` = `1`, `sales_channel` = `makler`, `collective_id` = `rahmen_a`, `surplus_group` = `gruppe_a`, `special_terms_id` = `sonder_a`, `benefit_exclusion_id` = `ausschluss_a` |
| 15 | none | 30 | M | BG1 | 1 500 | 67 / 67 | 0 | **Schema point: contract and slices.** Descends from point 2 and is computed as point 2, except that its `slice_kind` `dynamik` is not `stamm`, so `stamm_factor()` is 0 and its `expenses(t)` carries no flat administration (`load_admin_pp_ann`); no other formula reads the columns it sets; as 2 with `policy_id` = `BU-000015`, `contract_id` = `BU-000002`, `slice_no` = `2`, `slice_kind` = `dynamik`, `increment_basis` = `current`, `host_policy_id` = `BU-000002`, `coinsurance_share` = `0.5` |
| 16 | none | 30 | F | BG4 | 1 500 | 67 / 67 | 0 | **Schema point: persons, ages and dates.** Descends from point 3 and is still computed as point 3: no formula reads the columns it sets; as 3 with `policy_id` = `BU-000016`, `issue_month` = `7`, `birth_year` = `1996`, `birth_month` = `9`, `main_due_month` = `7`, `contract_date_offset_m` = `6`, `tax_start_year` = `2026`, `smoker` = `N`, `lives` = `2`, `issue_age2` = `40`, `birth_year2` = `1985`, `birth_month2` = `3`, `sex2` = `M`, `smoker2` = `N`, `joint_form` = `last`, `life2_alive_init` = `0` |
| 17 | none | 25 | F | BG2 | 1 200 | 67 / 67 | 0 | **Schema point: benefit and premium.** Descends from point 4 and is still computed as point 4: no formula reads the columns it sets; as 4 with `policy_id` = `BU-000017`, `sum_assured` = `25000.0`, `policy_term_m` = `240`, `prem_term_m` = `120`, `prem_employer_share` = `0.5`, `premium_pattern_id` = `steigend_a`, `int_step_id` = `treppe_a`, `payout_plan_id` = `plan_a`, `benefit_schedule_id` = `linear_fallend`, `benefit_scale_id` = `delib_std`, `risk_rider_sum` = `10000.0`, `rating_add_permille` = `2.5`, `rating_age_shift` = `3`, `rating_end_m` = `60`, `rating_kind` = `medical`, `accident_rider_sum` = `20000.0`, `di_waiver` = `1`, `di_rider_annuity` = `6000.0`, `ci_share` = `0.5`, `care_rider_annuity` = `3000.0`, `survivor_rider_annuity` = `2400.0` |
| 18 | none | 40 | M | BG3 | 2 000 | 67 / 67 | 6 | **Schema point: surplus.** Descends from point 5 and is still computed as point 5: no formula reads the columns it sets; as 5 with `policy_id` = `BU-000018`, `surplus_use` = `bonusrente`, `surplus_use_next` = `beitragsverrechnung`, `surplus_switch_m` = `61`, `surplus_use_payout` = `bonusrente`, `av_sur_pp_init` = `350.0`, `bonus_si_init` = `800.0`, `term_bonus_pp_init` = `120.0`, `bonus_res_pp_init` = `400.0`, `bonus_annuity_pp_init` = `60.0`, `risk_bonus_pct` = `0.25`, `bwr_key_init` = `150.0`, `sockel_pp_init` = `200.0` |
| 19 | none | 30 | F | BG1 | 1 500 | 67 / 67 | 0 | **Schema point: status and in-force values.** Descends from point 6 and is still computed as point 6: no formula reads the columns it sets; as 6 with `policy_id` = `BU-000019`, `av_pp_init` = `5000.0`, `res_tariff_pp_init` = `4200.0`, `res_claim_pp_init` = `900.0`, `prem_cum_pp_init` = `6000.0`, `topup_cum_pp_init` = `1000.0`, `prem_rider_cum_pp_init` = `300.0`, `wd_cum_pp_init` = `500.0`, `paid_up_si_init` = `15000.0`, `paid_up_annuity_pp_init` = `480.0`, `paid_up_m_init` = `12`, `reinstate_count_init` = `1`, `arrears_pp_init` = `100.0`, `deferred_prem_pp_init` = `200.0`, `deferral_m_left` = `6`, `deferral_interest` = `1`, `deferral_instalments_left` = `12`, `pause_m_left` = `3`, `pause_m_used_init` = `6`, `pause_effect` = `term`, `loan_pp_init` = `2000.0`, `loan_rate` = `0.04`, `prem_deposit_pp_init` = `1500.0`, `admin_res_pp_init` = `75.0`, `res_topup_pp_init` = `950.0`, `acq_open_pp_init` = `400.0`, `acq_m_left_init` = `36`, `dyn_objections_init` = `2`, `nv_count_init` = `1`, `nv_sum_used_init` = `10000.0`, `claims_count_init` = `1`, `transfer_in_pp_init` = `8000.0`, `transfer_in_guar_pp_init` = `7000.0`, `other_annuity_pp` = `1200.0`, `manual_adj_pp_init` = `-50.0` |
| 20 | claim | 35 | M | BG3 | 1 800 | 67 / 67 | 0 | **Schema point: agreed future events.** Descends from point 7 and is still computed as point 7: no formula reads the columns it sets; as 7 with `policy_id` = `BU-000020`, `pup_m` = `0` as point 7, since `pup_start_mth` reads the column, `bfz_share` = `0.5`, `reinstate_m` = `133`, `dyn_end_m` = `240`, `dyn_form` = `benefit`, `dyn_step_form` = `triennial`, `topup_m` = `61`, `topup_amount` = `5000.0`, `topup_effect` = `fund`, `nv_m` = `73`, `nv_sum` = `10000.0`, `nv_end_age` = `50`, `wd_m` = `85`, `wd_amount` = `2000.0`, `call_from_m` = `241`, `extend_term_m` = `60`, `extend_m` = `229`, `annuitize_share` = `0.5`, `change_m` = `49`, `prem_freq_next` = `quarterly`, `prem_adj_m` = `37`, `prem_adj_factor` = `0.9`, `transfer_in_m` = `25`, `transfer_in_amount` = `8000.0`, `transfer_out_m` = `145`, `transfer_allowed` = `0`, `va_m` = `97`, `va_share` = `0.5`, `va_origin` = `1`, `collective_exit_m` = `109` |
| 21 | none | 50 | M | BG5 | 1 000 | 60 / 60 | 3 | **Schema point: annuity and benefit phase.** Descends from point 8 and is still computed as point 8: no formula reads the columns it sets; as 8 with `policy_id` = `BU-000021`, `ret_age` = `67`, `deferment_period_m` = `120`, `ret_month` = `7`, `ret_age_earliest` = `62`, `ret_age_latest` = `72`, `ret_shift_m` = `-12`, `rf_guar_pp` = `27.5`, `rf_guar_share` = `0.5`, `rf_form` = `guar_only`, `rf_int` = `0.0125`, `rf_clause` = `trustee`, `rf_reduced` = `1`, `annuity_guar_pp` = `1800.0`, `guarantee_period_m` = `60`, `guarantee_period_m_next` = `180`, `annuity_death_form` = `capital_less_annuity`, `annuity_term_m` = `240`, `annuity_freq` = `quarterly`, `annuity_freq_next` = `annual`, `annuity_timing` = `arrears`, `survivor_share` = `0.6`, `annuity_pp_init` = `2400.0`, `annuity_sur_pp_init` = `120.0`, `annuity_sur_guar_pp_init` = `60.0`, `annuity_duration_m_init` = `24`, `guarantee_m_left_init` = `36`, `annuity_paid_cum_pp_init` = `4800.0`, `capital_conv_pp_init` = `60000.0`, `payout_arrears_pp_init` = `200.0`, `overpaid_pp_init` = `100.0`, `prem_end_age` = `55`, `claim_pending_m_init` = `4`; `karenz_m_left_init` = `0`, the value of point 8, since `seed_karenz_m_left()` reads it |
| 22 | none | 45 | F | BG2 | 1 500 | 67 / 63 | 0 | **Schema point: funds and guarantee.** Descends from point 9 and is still computed as point 9: no formula reads the columns it sets; as 9 with `policy_id` = `BU-000022`, `fund_units_init` = `50.0`, `unit_price_init` = `105.0`, `surplus_units_init` = `5.0`, `fund_id` = `fonds_a`, `fund_alloc_id` = `mix_a`, `fund_alloc_next_id` = `mix_b`, `fund_switch_m` = `61`, `rebalancing` = `1`, `glide_rule_id` = `standard`, `units_guard_init` = `20.0`, `unit_price_guard_init` = `102.0`, `guar_level` = `0.8`, `guarantee_base` = `savings`, `guarantee_scope` = `surrender`, `guar_capital_pp` = `30000.0`, `lockin_pp_init` = `1000.0`, `lockin_rule` = `annual` |
| 23 | none | 33 | M | BG1 | 1 500 | 67 / 67 | 0 | **Schema point: the tariff's own new columns.** Descends from point 10 and is still computed as point 10: no formula reads the columns it sets; as 10 with `policy_id` = `BU-000023`, `benefit_form` = `annuity_plus_lump`, `host_prem_waived_pp` = `1800.0`, `disability_degree_init` = `60.0`, `abstract_referral` = `1`, `concrete_referral_waiver` = `1`, `prognosis_m` = `36`, `occ_scheme_id` = `bg12`, `occ_code_raw` = `B-25102`, `occ_recheck_m` = `61`, `trigger_set_id` = `ausloeser_a`, `care_benefit_scale_id` = `pflege_a`, `au_m_max` = `24`, `au_m_used_init` = `12`, `ci_benefit_m` = `12`, `benefit_index_type` = `index`, `rating_inc_factor` = `1.2`, `job_change_option` = `1`, `extension_option` = `1`, `claim_ack_m_left` = `9`, `runoff_m_init` = `2`, `recovery_m_init` = `4`, `assist_count_init` = `2`, `assist_paid_pp_init` = `750.0`, `claim_cause` = `psyche`; `benefit_term_max_m`, `cover_end_month` and `benefit_end_month` = `0`, the values of point 10, since the product reads them |

**The points of the schema build.** Points 14 to 23 were added by the schema build (`docs/vorbau.md`, stage A5). Each descends from one of the points 1 to 10: it carries that point's value in every column a formula reads, a `policy_id` of its own, and values that are not neutral in the new columns of one group of the schema of the model points (`docs/core.md`, "The schema of the model points"), columns the core checks and no formula reads. Its computation is therefore still that of the point it descends from; the computation behind the columns is not built. The values are settings of the build, each chosen within its column's range alone: they need not fit one another or the tariff, and the commit that first computes a column has to set the point right.

Model point 1 is the worked example's anchor cell, as the house style requires. Points 2 and 3 are
deliberately one-attribute neighbours of it, so that the unisex premium and the occupational
loading can each be measured against the anchor rather than inferred.

**Three columns a reader is most likely to get wrong.** `occupation_class` loads **the inception rate**,
and so reaches the premium only through the equivalence, while `rating_factor` loads **the premium
alone** and leaves every claim untouched — they are not two spellings of the same thing.
`benefit_end_age` is a separate contractual term from `cover_end_age`, not a synonym.
And `annuity_esc_rate` escalates the *BU-Rente* **in payment on the anniversary of onset**, while
`dyn_rate` escalates the **insured** *BU-Rente* and the premium together on the policy
anniversary, before any claim, and stops after `dyn_end_m` if that is set: different quantities,
different clocks.

---

## State variables

| Variable | Description | Updated |
|---|---|---|
| `pols_actv(t)` | Probability *aktiv* — in force, premium-paying, exposed to inception — at the **start** of month `t` | monthly |
| `pols_dis_dur(t, z)` | Probability *leistungspflichtig* at the start of month `t`, `z` months since onset | monthly, two-dimensional |
| `pols_dis(t)` | `Σ_z pols_dis_dur(t, z)` | derived |
| `pols_runoff_slot(t, k)`, `k = 1,2,3` | Probability in the § 174 three-month run-off, `k` months into it | monthly |
| `runoff_val(t, k)` | The same population **times the monthly *BU-Rente* it is being paid** — a value ledger, because the run-off carries amounts frozen at the *Nachprüfung* date | monthly |
| `pols_runoff(t)` | `Σ_k pols_runoff_slot(t, k)` | derived |
| `pols_if(t)` | `pols_actv(t) + pols_dis(t) + pols_runoff(t)` — the count at the **start** of month `t` and the weight on that same `result_cf()` row | derived |
| `pols_prem(t)` | The **premium-paying** count: `pols_actv(t)` plus disabled cohorts still inside the *Karenzzeit*, `Σ_{z ≤ karenz_m} pols_dis_dur(t, z)` | derived |
| `pols_inception(t)` | Transitions *aktiv* → *leistungspflichtig* at end of month `t` | monthly |
| `pols_recovery(t)` | Claim terminations other than death at end of month `t` — recovery **and** *konkrete Verweisung*, which this model does not separate — entering run-off slot 1 | monthly |
| `pols_reactivation(t)` | Run-off completions returning to *aktiv* at end of month `t` | monthly |
| `pols_death_actv(t)`, `pols_death_dis(t)`, `pols_death_runoff(t)` | Deaths out of each ledger at end of month `t` | monthly |
| `pols_death(t)` | Their sum — a decrement, **never a cash flow**, because an SBU pays nothing on death | derived |
| `pols_if_at(t, timing)` | `pols_if(t)` for `timing = "BEF_DECR"`, the end-of-month count for `"AFT_DECR"` — the only route to end-of-period state | derived |
| `inc_rate_base(t)` | The **table** inception rate at `age(t)`, before `occ_factor`, `accept_factor` and `au_uplift`; `inc_rate(t)` is the composed rate | lookup |
| `pols_lapse(t)` | Lapses, from `pols_actv` only | monthly |
| `bu_rente_pp(t)` | The **insured** monthly *BU-Rente* at time `t`, after any *Beitragsdynamik* | at anniversaries |
| `rente_pay_pp(t, z)` | The monthly *BU-Rente* **in payment** for the duration-`z` cohort | at claim anniversaries |
| `prem_gross_level_pp()` | The level annual *Bruttobeitrag* — derived by equivalence or overridden, by `prem_current_pp` before the *Risikozuschlag* or by the column of its own name after it | once per model point |
| `prem_charged_inst_pp(t)`, `prem_inst_pp(t)` | The *Bruttobeitrag* and *Zahlbeitrag* **instalments due** at month `t`, `prem_rebate_inst_pp(t)` the *Beitragsverrechnung* between them; all zero in a month that is not a payment month | monthly |
| **First-order shadow** | `pols_actv_first(s)`, `pols_dis_dur_first(s, z)`, `pols_runoff_first(s)`, `pols_prem_first(s)` — the same chain on *Rechnungsgrundlagen erster Ordnung* **without lapse**, indexed by `s` **from inception**, `s = 0 … first_len() − 1`, used only to fix `prem_gross_level_pp()` | monthly |

**Four absences are product facts, not gaps.** There is **no account value and no surrender value**
[R9] [R5], so no `av_pp_at` exists and a lapse carries no cash flow. There is **no death benefit**
[S1], so no `claims_death` exists. There is **no maturity benefit** — survival to the *Endalter*
pays nothing. And there is **no "acknowledged" state**: § 173's once-only *befristetes Anerkenntnis*
would justify one [R2] [REG-R29], but this model pays from onset and does not model the decision
delay, so acknowledgement is a timing event with no cash-flow consequence here (pitfall 7).

`pols_runoff` is the ledger a naive model omits, and omitting it is a first-order error in exactly
the way `pols_red` is on frlib's `dependance`: a recovery does not release the liability in the
month it happens, it releases it three months later [R3].

---

## Assumption inputs

### The tariff generations

`generation_table.csv` lists the generations of the tariff, each a value of the shared list
`tariff_generation`, with the window of issue years it was sold in (`first_issue_year` to
`last_issue_year`) and its *Rechnungszins* (`rechnungszins`), every row with the provenance
`decision of the owner, 2026-11-27`. The windows follow one another without a gap or an overlap,
and a generation's rate is at or below the *Höchstrechnungszins* of every issue year of its window;
the generations start with the market start of the class, and a tariff runs on until a falling
*Höchstrechnungszins*, a change of law or a change of table forces a new one. The selbständige BU is taken from 1995, so the first generation, `1994`, holds no issue year before 1995; the VVG of 2008 opens generation `2008`.

| Generation | Issue years | *Rechnungszins* |
|---|---|---|
| `1994` | 1995–1999 | 4,00 % |
| `2000` | 2000–2003 | 3,25 % |
| `2004` | 2004–2006 | 2,75 % |
| `2007` | 2007 | 2,25 % |
| `2008` | 2008–2011 | 2,25 % |
| `2012` | 2012 | 1,75 % |
| `2013` | 2013–2014 | 1,75 % |
| `2015` | 2015–2016 | 1,25 % |
| `2017` | 2017–2021 | 0,90 % |
| `2022` | 2022–2024 | 0,25 % |
| `2025` | 2025–2027 | 1,00 % |

Every shipped point carries the generation whose window holds its `issue_year`, and its own
`rechnungszins` is at or below the rate of that generation. The point's rate stays a column of its
own, which need not follow from the year of issue. No cell reads the table or the column
`tariff_generation` yet.

### (a) Contractual / guaranteed elements (cited)

| Input | Value | Basis |
|---|---|---|
| Benefit | The agreed monthly *BU-Rente*, paid **monthly in advance** while *berufsunfähig*, to the *Leistungsendalter* | [S1] [R1] |
| Trigger | Inability to exercise the last occupation as arranged, **to at least 50 %**, expected to last for the contractual *Prognosezeitraum* — both AVB conventions, **not statute**, and both left blank in the GDV model conditions. The statute says only "ganz oder teilweise voraussichtlich auf Dauer"; the *Prognosezeitraum* is set per carrier and reaches three years in one retrieved wording | [S1] [S12] [REG-R37]; statutory limbs [R1] |
| Degree | **All-or-nothing at 50 %.** The modelled object is the incidence of a ≥ 50 % incapacity, not a severity distribution. Confirmed at carrier level: "Bei einem geringeren Grad der Berufsunfähigkeit besteht kein Anspruch auf eine Leistung" | [S1] [S12] [REG-R37] |
| *Sechs-Monats-Fiktion* | A **second and distinct route** to the same benefit: six months of actual continuous inability to that degree, after which "gilt die Fortdauer dieses Zustandes als Berufsunfähigkeit" with no prognosis. The six months belongs here and **not** to the *Prognosezeitraum* | [S1] [S12] |
| *Beitragsbefreiung* | Full waiver of the premium while the *BU-Rente* is in payment, including through the run-off | [S1] [S2] |
| End of benefit | At `benefit_end_age`; on death; or on a *Nachprüfung* termination followed by the **three-month run-off** of § 174 — the insurer remains liable to the end of the third month after the notice reaches the policyholder | [S1] [R3] [REG-R29] |
| *Reaktivierung* | The cover revives: the *Beitragsbefreiung* stops, the premium resumes **at the same *Zahlbeitrag***, and a fresh BU may be claimed later | [S1] |
| *Karenzzeit* | An agreed deferment of **payment** on a BU already established — **not** the prognosis period and not the *Fiktion* period. It defers the pension only: "Die Karenzzeit gilt nur für die Rente", the *Beitragsbefreiung* running from the month after onset regardless | [S1] [S4] [S9] |
| *Bruttobeitrag* | The contractually **guaranteed maximum** premium, computed on first-order bases; level for the term on the `level` form | [R10] [S13] [S16] |
| *Zahlbeitrag* | *Bruttobeitrag* less the *Beitragsverrechnung* — the anticipated surplus credited against the premium in advance under § 153 VVG through § 176, with the MindZV risk-result minimum behind it | [R10] [R14] [R5] [REG-R24] [REG-R18] |
| Death benefit, maturity value, surrender value | **All none** as modelled cash flows. None appears in the GDV model conditions either; one retrieved carrier grants a surplus-financed *Schlusszahlung* at expiry where no BU arose, which is a surplus application and not a guarantee | [S1]; carrier variant [S12]; scope **[std]** |
| Unisex | Sex may not enter premiums or benefits for contracts written from 21 December 2012. The rule is in the AGG, not the VAG: § 33 Abs. 5 AGG permits sex-differentiated premiums only "Bei Versicherungsverhältnissen, die vor dem 21. Dezember 2012 begründet werden" | [REG-R34]; [R15] for the *Gleichbehandlung* principle |
| Premium tax | None — § 4 Abs. 1 Nr. 5 Buchst. b VersStG exempts the premium where the benefit serves the insured's or her relatives' provision | [R31] |

### (b) Insurer-discretionary current elements

Thin, and on this product the discretion bites in exactly one place — but that one place is worth
43 % of premium income.

| Input | Snapshot value | Basis |
|---|---|---|
| *Beitragsverrechnung* ratio | **0,70**, held **constant for the whole projection** **[std]** (1) | recalled range 0,50 – 0,80, most commonly 0,60 – 0,75 `[unverified]` — no retrieved document gives a ratio; the **mechanic** is now quoted from two carrier AVB, one of them in the exact terms *Tarifbeitrag (Bruttobeitrag)* against *ermäßigter Nettobeitrag* [S6] [S12], with [R10] [R14] behind it |
| *Zahlbeitrag* re-rating | **None in the base run** — the ratio does not drift **[std]** (1) | the insurer may reduce the *Beitragsverrechnung* up to the *Bruttobeitrag* and no further [S13] [S16], and the conditions say so themselves — the surplus "kann auch Null Euro betragen" and the rates are redeclared annually by the board on the *Verantwortlicher Aktuar*'s proposal [S1] [S12]; frequency and size **not established** [R23] |
| Alternative *Überschussverwendungen* | ***Bonusrente* modelled** (the use `bonusrente`, section "The bonus rente" below); **not modelled**: no *verzinsliche Ansammlung*, no *Überschussrente im Leistungsfall* | `[unverified]` market shares; *Beitragsverrechnung* is dominant |
| Surplus account, RfB, declaration mechanic | **None.** Correct for BU, because the surplus is applied immediately rather than accumulated — which is what both retrieved carrier wordings do. *Bewertungsreserven* are near-inert here for a stated reason: before a claim "keine oder allenfalls geringfügige Beträge zur Verfügung stehen, um Kapital zu bilden" [S1] | [R10] [R14] [S1] [S6] [S12] |
| *Nachprüfung* intensity | Folded into the reactivation assumption rather than modelled as a review cycle | [R3] `[unverified]` frequency |
| *Anerkennungsquote* | **0,75**, as an acceptance factor on the inception rate (2) | set against the German BU claim acceptance in bib `DAV-Fortbildung/Tagungen/2022_11_Herbsttagung/HTG22_Tag1_LEBEN_Kurz-Schiergens.pdf` p. 30 [R21] [R20]; was 0,80, recalled at 75 – 80 % and unverified, until the acceptance of 2026-11-09 |

1. **Holding the ratio constant is the model's single largest discretionary assumption, and it is
   the one the product's own consumer literature warns about.** Setting it to 0,70 and freezing it
   makes the base run reproducible from a stated construction; a user modelling the *Zahlbeitrag*
   risk lowers `prem_rebate_inst_pp` toward zero over time, which raises collected premium toward the
   *Bruttobeitrag* — the whole cash-flow effect of the risk, and it moves nothing else.
2. The acceptance factor multiplies the **inception rate**, not the benefit: a declined claim
   produces no annuity at all rather than a smaller one. **It belongs on top of a gross incidence
   basis and nowhere else.** The shipped inception proxy is gross of declinature by construction;
   a user substituting a table already net of declinature must set the factor to 1,00, or the
   effect is counted twice [REG-R53]. That double-count is pitfall 10.

### (c) Behavioural / experience assumptions (the modeller's view)

**Every input in this class is [std].** The DAV 1997 family and DAV 2008 T are DAV property, are
not public and are not shipped [R16] [R17] [REG-R50] [REG-R48]; no German insurer publishes a BU
lapse rate, expense loading or acquisition cost [R12] [S14]. What the shipped proxies must
reproduce, and what a replacement built from the real tables must preserve, is stated with each.

**Inception — *Invalidisierungswahrscheinlichkeit* i(x).** A two-slope Gompertz form, unisex, gross
of declinature, for the reference occupational class BG1, ages 18 – 66:

    i(x) = 0.00110 x 1.06^(min(x,45) - 30) x 1.13^(max(x,45) - 45)     **[std]**

giving 0,000822 at 25, **0,001100 at 30**, 0,001970 at 40, 0,002636 at 45, 0,004857 at 50,
0,008949 at 55, 0,016488 at 60 and 0,034326 at 66. The **shape** is what the research establishes
and the proxy reproduces it: low and nearly flat to 30, moderate through the forties, and a sharp
acceleration from the mid-forties that makes the last decade before the *Endalter* dominate the
liability — which is why the *Endalter* is the single most effective premium lever in the product
[R16] [R20]. The **level** is a construction, **anchored at `i(30) = 0.001100`** so the worked
example reproduces exactly. A replacement built on DAV 1997 I must preserve the age shape and must
declare whether it is gross or net of declinature.

**Generation `1994`: Verbandstafel 1990 instead of DAV 1997 I.** The rows of `inception_table.csv`
with `tariff_generation` `1994`, decision of the owner, 2026-11-30, replace the rows of every
generation (`-`) for the points of that generation, age by age from 18 to 66. The generation's rates
are the shipped rates times the ratio of Verbandstafel 1990 to DAV 1997 I (unisex): 0,73 at age 20,
0,75 at 30, 0,90 at 40, 1,05 at 50, 1,24 at 60 and 1,12 at 64, linear in age between, 0,73 below 20 and
1,12 above 64. The generation's rows are therefore a multiple of the rates of every generation, and
`i(30)` of the generation is 0,000825. `inc_rate_at_age(x)` reads them for the best estimate and for
the first order alike, and every other generation keeps the rates above. The Verbandstafel 1990 itself
is not shipped; its rows are the proxy the file holds, with the provenance `decision of the owner, 2026-11-30`.

**Generations `2022` and `2025`: DAV 2021 I instead of DAV 1997 I.** The rows of `inception_table.csv`
with `tariff_generation` `2022` and `2025`, decision of the owner, 2026-11-30, replace the rows of every
generation (`-`) for the points of those generations, age by age from 18 to 66, and both generations carry
the same values. The rates are the shipped rates times the ratio of DAV 2021 I to DAV 1997 I (unisex): 1,58 at
age 20, 1,30 at 30, 1,12 at 40, 0,84 at 50, 0,56 at 60 and 0,58 at 64, linear in age between, 1,58 below 20 and
0,58 above 64. `i(30)` of these generations is therefore 0,001430. `inc_rate_at_age(x)` reads them for the best
estimate and for the first order alike; the generations `1994` and every other generation are unchanged. The
DAV 2021 I itself is not shipped; its rows are the proxy the file holds, with the provenance `decision of the owner, 2026-11-30`.

**Occupational loading.** Multiplicative on `i(x)`, from `occupation_table.csv`: **BG1 1,00**,
BG2 1,40, BG3 2,10, **BG4 3,00**, BG5 4,50 **[std]**. One base table with occupational loadings is
how German BU pricing works [S6]; the anchors 1,00 (office) and 3,00 (reference manual) sit inside
the recalled 2× – 4× band and the rest are interpolated (product spec, footnote 12).

**Reactivation — *Reaktivierungswahrscheinlichkeit* r(z).** Annual, by **claim duration year only**,
from `claim_duration_table.csv` **[std]**:

| Claim year | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11+ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `recov_rate` | 0,250 | 0,130 | 0,070 | 0,040 | 0,025 | 0,018 | 0,014 | 0,011 | 0,009 | 0,008 | 0,006 |

The **front-loading is the point**: reactivation is concentrated in the first one to two years of a
claim and is close to zero after about five, so a claim surviving its first two years is very likely
to run to the *Leistungsendalter* [R16] [REG-R50]. **A flat reactivation rate is a modelling error,
not a simplification**, and it is pitfall 4. Two things this proxy does **not** do, both named
rather than hidden: it carries **no age-at-disablement dimension**, which DAV 1997 RI does [R16],
and it does **not** separate recovery from *konkrete Verweisung*, because no public data separates
them and both end the benefit through the same *Nachprüfung* with the same run-off [R3] [R29].

**Reactivation by cause of the claim.** Where the model point's `claim_cause` is not `unknown`, the best
estimate of r(z) is multiplied by one factor of the cause, `recov_factor_<cause>`, in `recov_terms_factor()`:
psyche 0.80, bewegungsapparat 1.20, krebs 0.60, herz_kreislauf 0.90, unfall 1.30 and sonstige 1.00. Musculoskeletal
disorders and accidents recover more often; cancer and mental illness less often, so they return to the
occupation less often. The factor is a Setzung, decision of the owner, 2026-12-08, one item of
`param_tariff_type.csv` per cause. It applies to every claim of the contract, the later claim after a
reactivation included, since the claim's cause is a column of the contract. It acts on the best estimate
only: the first order, `recov_rate_first(z)`, and the premium do not carry it. With `claim_cause` `unknown`,
the neutral value, the rate is the table's rate and no cause item is read; no error is raised.

**Leistungsdynamik by index.** The escalation of the *BU-Rente* in payment is `annuity_esc_rate()`, and every
formula of the product reads it there: `leistungsdyn_factor(z)`, `cohort_anniv_step()` and the first-order run
alike. `benefit_index_type()` reads the column `benefit_index_type` (`fixed` or `index`; any other value raises
`ValueError` naming the column). Where it is `index`, the annuity in payment rises each year by the change of an
index, the consumer price index or the adjustment of the statutory pensions, and `annuity_esc_rate()` is
`param("benefit_index_rate")`, 0,02, the annual change of the index: a Setzung, decision of the owner,
2026-12-08. The tariff prices the same rate in the first order, since the first-order run reads the same cell.
Where `benefit_index_type` is `fixed`, the neutral value, `annuity_esc_rate()` keeps the model point's own rate,
reads no index item and raises no error.

**Generation `1994`: Verbandstafel 1990 instead of DAV 1997 RI.** The rows of `claim_duration_table.csv`
with `tariff_generation` `1994`, decision of the owner, 2026-11-30, replace the rows of every generation
(`-`) for the points of that generation, claim year by claim year. The generation's rates are the shipped
rates times the ratio of Verbandstafel 1990 to DAV 1997 RI at the reference age 45: 1,25 in claim year 1,
1,15 in year 2, 1,0 in years 3 and 4, 0,9 in year 5 and 1,1 from year 6 on. The generation's rates are
therefore 0,3125, 0,1495, 0,070, 0,040, 0,0225, 0,0198, 0,0154, 0,0121, 0,0099, 0,0088 and 0,0066 for claim
years 1 to 11 (row 11 the ultimate). `recov_rates()` reads them for the best estimate and for the first order
alike, and every other generation keeps the rates above. The Verbandstafel 1990 itself is not shipped; its
rows are the proxy the file holds.

**Generations `2022` and `2025`: DAV 2021 I instead of DAV 1997 RI.** The rows of `claim_duration_table.csv`
with `tariff_generation` `2022` and `2025`, decision of the owner, 2026-11-30, replace the rows of every
generation (`-`) for the points of those generations, claim year by claim year, and both generations carry
the same values. The rates are the shipped rates times the ratio of DAV 2021 I to DAV 1997 RI at the reference
age 45: 1,98 in claim year 1, 2,74 in year 2, 1,15 in year 3, 0,98 in year 4, 0,90 in year 5, 1,39 in year 6,
1,08 in year 7, 0,87 in year 8, 0,72 in year 9 and 0,41 from year 10 on. The generations' rates are therefore
0,4950, 0,3562, 0,0805, 0,0392, 0,0225, 0,02502, 0,01512, 0,00957, 0,00648, 0,00328 and 0,00246 for claim years 1
to 11 (row 11 the ultimate). `recov_rates()` reads them for the best estimate and for the first order alike; the
generations `1994` and every other generation are unchanged. The DAV 2021 I itself is not shipped; its rows are
the proxy the file holds, with the provenance `decision of the owner, 2026-11-30`.

**Mortality.** The product ships no mortality file. Its two tables are tables of the core's table
factory (`docs/core.md`, "The table factory"), which the tariff chooses in `param_tariff_type.csv`
and the model reads through the one lookup `tables.q`; both are **[std]** proxies on the law of
Makeham and distinct by sex:

    mort_table     = dav2008t_proxy     active lives and the § 174 run-off, DAV 2008 T shape [R17]
        q(M, x)    = 0.00022 + 2.8820182383e-05 x 1.10^x          first order
        q(F, x)    = 0.00016 + 2.1653029589e-05 x 1.10^x
    mort_dis_table = dav1997ti_proxy    lives in claim, DAV 1997 TI shape [R16]
        q(M, x, d) = 1.2 x 0.00140 x 1.095^(x - 30) x sel(d)      best-estimate level
        q(F, x, d) = 0.8 x 0.00140 x 1.095^(x - 30) x sel(d)
        sel(d)     = 3.0 / 2.0 / 1.6 / 1.4 / 1.3 / 1.2 from claim year 6
    (generations 2022 and 2025 read dav2021ti_proxy in this row, see below; generation 1994 vt1990ti_proxy)

**Generation `1994`: Verbandstafel 1990 instead of DAV 1997 TI for the lives in claim.** The lives in
claim of generation `1994` read `vt1990ti_proxy`, decision of the owner, 2026-11-30, a table of the
factory built like `dav1997ti_proxy`: the same law of Makeham, the same six select factors on the claim
year and the ages 18 to 120. Its level and slope are a **[std]** Setzung read off the ratio of DAV 1997
TI to Verbandstafel 1990 at the ages 30, 40, 50 and 60: men 0,67 / 0,87 / 0,97 / 1,0 and women 0,73 /
0,90 / 1,18 / 1,27. The shipped parameters, `vt1990ti_proxy_*` in `core/Core/Data/param_tables.csv`, give
about 0,71 and 1,06 for men and about 0,75 and 1,33 for women at the ages 30 and 60, so they are the
owner's values and not an exact fit to the read ratios. The row is `mort_dis_table`, `1994`, `-`, `-`,
`vt1990ti_proxy`, age shift 0, factor 1,0 in `param_table_keys.csv`. Every other generation keeps
`dav1997ti_proxy`, and the Verbandstafel 1990 itself is not shipped.

**Generations `2022` and `2025`: DAV 2021 I instead of DAV 1997 TI for the lives in claim.** The lives in
claim of generations `2022` and `2025` read `dav2021ti_proxy`, decision of the owner, 2026-11-30, a table of
the factory built like `dav1997ti_proxy`: the same law of Makeham, the same six select factors on the claim
year and the ages 18 to 120, with the slope 1,095 of `dav1997ti_proxy` for both sexes. Its level is a
**[std]** Setzung at 0,41 (men) and 0,53 (women) of the level of `dav1997ti_proxy`, and its select factors
are 3,3 / 3,4 / 2,4 / 1,8 / 1,5 / 1,2 for claim years 1 to 6, the last holding for every later claim year.
The shipped parameters, `dav2021ti_proxy_*` in `core/Core/Data/param_tables.csv`, are the owner's values, the
rows are `mort_dis_table`, `2022` and `2025`, `-`, `-`, `dav2021ti_proxy`, age shift 0, factor 1,0 in
`param_table_keys.csv`. The points of these generations change, as intended; every other generation keeps
the table it read before, and the DAV 2021 I table itself is not shipped.

**Generations `1994`, `2000`, `2004` and `2007`: the older death tables for the active lives.** The
active lives of these generations read their table through the keyed access of `mort_table`, decision
of the owner, 2026-11-30, in four rows of `param_table_keys.csv` (`mort_table`, the generation, `-`, `-`,
the table, age shift 0, factor 1,0). Generation `1994` (issue 1995 to 1999) reads `st1986_proxy`, the
Sterbetafel 1986 with which the Verbandstafeln 1990 were calculated; generations `2000`, `2004` and `2007`
(issue 2000 to 2007) read `dav1994t_proxy`, DAV 1994 T, the basis of DAV 1997 I. Generation `2008` and
every later one keep `dav2008t_proxy`, so no point of generation 2008 or later changes. Both tables are
**[std]** proxies of the table factory, built like `dav2008t_proxy` on the law of Makeham, and the first
order (`mort_actv_load_first`) and the best estimate (`mort_be_factor`) read the same table. The
table of the lives in claim is not affected by these rows.

**Generations of the own sex: the first-order rates before unisex.** The tariffs of the generations
`1994`, `2000`, `2004`, `2007`, `2008` and `2012`, concluded before the unisex date of 21 December 2012,
read their first-order mortality on the model point's own sex rather than on the unisex blend.
Decision of the owner, 2026-11-30. The item `mort_tariff_unisex` is `1` in `param_tariff_type.csv`, the
neutral value, and `0` for each of these six generations in `param_keyed.csv`, one row per generation with
`tariff_id` `-`. The core's cell `mort_tariff_unisex()` is overridden in the product's `Projection`, which
returns `int(param("mort_tariff_unisex"))`. The first-order active-lives rate `mort_rate_first_at_age(x)`
reads the rate of the own sex through `mort_rate_tariff_at_age`, and the first-order disabled-lives rate
`mort_rate_dis_first_at_age(x)` reads it too, so the premium equivalence moves with the sex of the life for
these generations. The best estimate already reads the own sex and does not change. The inception,
reactivation and lapse tables are unisex and do not change. The generations `2013`, `2015`, `2017`, `2022`
and `2025` keep the blend at `unisex_mix_male` 0,50 and see no change and no error. The model points of
generations `2008` and `2012` (points 7, 20, 6 and 19 as shipped) change their results; the change is intended.

The table of the active lives is a first-order death table, ages 0 to 120. The best estimate is
`mort_be_factor` **0,75** times its rate on the model point's own sex — the first-order margin of
DAV 2008 T is 34 %, `1 / 1,34 = 0,75` (bib
`DAV-Fortbildung/DAV vor Ort/Niedersachsen-Bremen/NBr-2022-11-08_Keil_Klimwandel-und-LV.pdf` p. 4)
— so `q^a(30)` is 0,000403 for a woman and 0,000542 for a man. The table of the lives in claim,
ages 18 to 120, stands at the best-estimate level and is read on the own sex **without** a factor,
with the claim year as its select duration `d`: 0,003360 for a woman of 30 in the first claim year
and 0,001344 from the sixth, 0,005040 and 0,002016 for a man. Men stand at 1,2 and women at 0,8 of
one unisex level, so a blend of half men gives that level. Disabled-lives mortality in the first
claim year is therefore **8,3× active-lives mortality** for a woman of 30, falling to 3,3×
ultimate (9,3× and 3,7× for a man), and the ratio moves with age, since the two tables have
different laws. **Using one rate for both states is a numbered pitfall** and the reference library
names it as such [REG-R50]. The active table is an insured-lives *Todesfall*-character shape, not
a population table; a replacement must preserve the excess of disabled over active mortality and
the first-year selection. No age is clamped: a table raises outside its ages.

**The direction of prudence, and why it forks.** On the **first-order** basis used to fix the
*Bruttobeitrag*, prudence for a disability product means **higher incidence, lower reactivation and
lower disabled-lives mortality** — a claim that starts more often, ends less often and lasts longer
[REG-R47]. It also means **lower active-lives mortality and no lapse**, because on this contract an
active death and a lapse both release a liability: they are favourable to the insurer, so a prudent
basis does not anticipate them. The loads are **[std]**:

| First-order load | Value | Applied to |
|---|---|---|
| `inc_load_first` | **1,30** | `i(x)` — higher incidence |
| `recov_load_first` | **0,70** | `r(z)` — lower reactivation |
| `mort_dis_load_first` | **0,70** | disabled-lives mortality, on the unisex blend of `dav1997ti_proxy` at the claim year — longer claims; −30 %, the first-order loading of DAV 1997 TI (bib `DAV-Fortbildung/Tagungen/2021_04_Jahrestagung/e-JTG21_LEBEN_Präsentation_Boekenheide+Kurz.pdf` p. 31; acceptance of 2026-11-09, was 0,80) |
| `mort_actv_load_first` | **0,60** | active-lives mortality, on the unisex blend of the generation's table (`dav2008t_proxy` from generation 2008; `st1986_proxy` for 1994, `dav1994t_proxy` for 2000, 2004 and 2007) — fewer premium-paying lives lost; `0,80 × 0,75`, so that the first order stays 20 % below the best estimate of the blend: the load stands on a first-order death table, and 0,80 on it would lie above the best estimate (acceptance of the table factory's values, 2026-11-18; was 0,80 on a best-estimate column) |
| `unisex_mix_male` | **0,50** | the male share of the unisex blend of both mortality tables, 50/50 absent a portfolio |
| `mort_tariff_unisex` | **1** | the first-order rate on the unisex blend (1) or on the insured's own sex (0); the generations `1994`, `2000`, `2004`, `2007`, `2008` and `2012` carry 0 in `param_keyed.csv` (decision of the owner, 2026-11-30; "Generations of the own sex") |
| lapse | **0** | no lapse in the first-order basis |
| `rechnungszins` | **1,00 % p.a.** | the *Höchstrechnungszins*: DeckRV § 2 Abs. 1 fixes it "auf 1 Prozent" and § 2 Abs. 2 makes the rate used at conclusion apply for the whole term [R13]. **The figure is sourced; the 1 January 2025 commencement is not** — the consolidated text carries no commencement date for it, so that date stays `[unverified]` [REG-R14] [REG-R15] |

**Lapse — *Stornoquote*.** Annual, by policy year, from `lapse_table.csv` **[std]**:

| Policy year | 1 | 2 | 3 | 4 | 5 | 6+ |
|---|---|---|---|---|---|---|
| `lapse_rate` | 0,040 | 0,040 | 0,035 | 0,030 | 0,025 | 0,020 |

German BU lapse is **low** — the cover is hard to replace once health has changed, which is a
powerful anti-lapse force — and the shape follows the research's own construction of about 4 % in
the first two years falling to 2 % **[std]**. The 30-day *Widerruf* [REG-R23] sits inside the first
year's rate. **Lapse selection is not modelled and that is a stated model risk**: BU lapse is
strongly selective, because the healthy leave and the impaired cannot, so a non-selective rate
understates the average inception rate of the surviving book. Correcting it needs an assumption no
source supplies.

**Charges [std], with the one statutory ceiling marked.**

| Input | Value | Basis |
|---|---|---|
| `load_acq_bsum_once` — *Abschluss- und Vertriebskosten* | **2,5 % of the *Beitragssumme***, charged once at issue; **4,0 %** for the tariff generations `1994`, `2000`, `2004`, `2007`, `2008`, `2012` and `2013` (issue up to 2014), a row each in `param_keyed.csv` (tariff `-`) | at the § 4 DeckRV *Höchstzillmersatz* of 25 ‰ [R13] [REG-R16] for the generations from 2015 on; 40 ‰, the cap before the LVRG cut [REG-R16] [REG-R20], for the earlier ones; level **[std]** |
| `load_acq_makler_bsum_once` — *Abschluss- und Vertriebskosten* of the *Maklerweg* | **4,0 % of the *Beitragssumme***, charged once at issue, **in every generation**, the commission inside it; read by `acq_bsum_rate()` where `sales_channel` is `makler` and `net_tariff` is 0 (the net tariff goes first), in the equivalence of `prem_gross_level_pp()` and in `expenses(t)`; the reserve reads no cost | an instruction of the owner, 2026-11-30, above the 25 ‰ cap [R13] [REG-R16] that the standard rows of the generations from 2015 on sit at; **to be confirmed by the owner** — a higher cap for the channel would need a statutory reading the notes do not carry |
| `load_acq_direkt_bsum_once` — *Abschluss- und Vertriebskosten* of the *Vertriebsweg* direkt | **0,5 % of the *Beitragssumme* (5 ‰)**, charged once at issue, **in every generation**, with no *Vertriebsvergütung* in it (policy issue and risk check only); read by `acq_bsum_rate()` where `sales_channel` is `direkt` and `net_tariff` is 0, in the equivalence and in `expenses(t)`; the reserve reads no cost | an instruction of the owner, 2026-11-30, below the 25 ‰ cap [R13] [REG-R16]; **[std]**; to be confirmed by the owner |
| `load_acq_pp_once` — one-off *Risikoprüfung* cost, *Abschluss* | **150,00 € per policy**, charged once at conclusion where `rating_kind` is not `none` (the contract was checked with a finding), in every generation and on every sales channel; read by `rating_acq_pp_once()` through `param()`, in the equivalence (`pv_rating_acq_first()`, a cost in the acquisition month) and in `expenses(t)` at `t = 0` of a new-business point; an in-force point carries it in the premium only; the reserve reads no cost | an instruction of 2026-11-30, a level **[std]**; to be confirmed by the owner |
| `load_acq_net_bsum_once` — *Abschluss- und Vertriebskosten* of a *Nettotarif* | **0,5 % of the *Beitragssumme* (5 ‰)**, charged once at issue, **in every generation and on every sales channel**; read by `acq_bsum_rate()` where `net_tariff` is 1, before the channel is asked, in the equivalence and in `expenses(t)`; the reserve reads no cost | an instruction of the owner, 2026-11-30, below the 25 ‰ cap [R13] [REG-R16]; **[std]**; to be confirmed by the owner |
| `acq_run_prem_direkt` — running *Abschlusskosten* of the direkt channel | **+ 2,5 percentage points** on the *Bruttobeitrag*, over the whole premium term, so the proportional *Verwaltungskosten* of the direkt channel are **11,5 %** instead of 9 %; read by `acq_run_prem_rate()` through `load_admin_prem_eff()` where `sales_channel` is `direkt` and `net_tariff` is 0, in the equivalence and in the proportional part of `expenses(t)`; the reserve reads no cost | an instruction of the owner, 2026-11-30; **[std]**; to be confirmed by the owner |
| `load_admin_prem_inst` — proportional *Verwaltungskosten* | **9 % of the *Bruttobeitrag***, every month a premium is due, plus the channel uplift above on the direkt channel | **[std]** |
| `load_admin_pp_ann` — flat *Verwaltungskosten* | **18,00 € per policy per year**, charged 1/12 monthly, **level in euro**; in `expenses(t)` on the *Stammscheibe* of the contract only (`stamm_factor()`), once per contract | **[std]** |
| `load_claim_assess_pp_once` — *Leistungsbearbeitung*, assessment | **800,00 € per claim inception** | **[std]** |
| `load_claim_admin_pp_mth` — *Leistungsbearbeitung*, maintenance | **12,00 € per month a claim is in payment** | **[std]** |
| Expense inflation | **None.** A German *Verwaltungskostenzuschlag* is fixed in the tariff at conclusion | **[std]** |
| Commission | Not a separate line — it sits inside the acquisition rate `acq_bsum_rate()`, which is `load_acq_net_bsum_once` on a *Nettotarif*, `load_acq_bsum_once` on the standard channel, `load_acq_makler_bsum_once` on the *Maklerweg* and `load_acq_direkt_bsum_once` on the direkt channel (no commission in it), the German taxonomy | **[std]** |
| `prem_freq_load` — *Ratenzahlungszuschlag* | annual **1,00**; half-yearly **1,02**; quarterly **1,03**; monthly **1,05** | German market convention `[unverified]`; **[std]** |

**Input files.** Seven CSVs (the three files of the schema of the model points, `schema_columns.csv`, `schema_values.csv` and `schema_neutral.csv`, lie beside them, the first two read by the core), `param_tariff_type.csv` with `accept_factor`, the first-order loads and the charges among them, sit beside `run.py`, read once per model by the unparameterized `Data`
Space (the `annuallife/TradLife_A` layout). Every one but `model_point_table.csv` carries a
**`provenance` column**, one tag per row, as delib's second ruling requires.

| File | Index | Value columns |
|---|---|---|
| `model_point_table.csv` | `point_id` | the 234 further columns of the table above: the tariff's 22 model-point attributes, the common columns of the schema and the 27 columns of the class the schema build added (no `provenance` — a model point is a configuration, not an assumption) |
| `inception_table.csv` | `age` (18 – 66) | `tariff_generation`, `inc_rate`, `provenance`: the rows of every generation (`-`), the rows of generation `1994` (Verbandstafel 1990, "Generation `1994`") and the rows of generations `2022` and `2025` (DAV 2021 I, "Generations `2022` and `2025`") |
| `claim_duration_table.csv` | `dur_year` (1 – 11, the last being ultimate) | `tariff_generation`, `recov_rate`, `provenance`: the rows of every generation (`-`), the rows of generation `1994` (Verbandstafel 1990, "Generation `1994`, reactivation") and the rows of generations `2022` and `2025` (DAV 2021 I, "Generations `2022` and `2025`, reactivation") |
| `occupation_table.csv` | `occupation_class` (BG1 – BG5) | `occ_factor`, `label`, `provenance` |
| `lapse_table.csv` | `policy_year` (1 – 6, the last being ultimate) | `lapse_rate`, `provenance` |
| `prem_freq_table.csv` | `prem_freq` | `instalments`, `prem_freq_load`, `provenance` |
| `param_tariff_type.csv` | `item` | `value`, `basis`, `provenance`: the tariff-type parameters, the two table choices `mort_table` and `mort_dis_table` among them, whose tables' parameters are rows of `core/Core/Data/param_tables.csv`; the house-wide, technical and statutory items, `runoff_months` and `check_tol`, the tolerance of the `check_*` identities, among them, are in the core file `core/Core/Data/param_core.csv`; `uv run python tools/params.py berufsunfaehigkeit` lists every item the tariff reads with its value, layer, basis and provenance |
| `generation_table.csv` | `tariff_generation` | `first_issue_year`, `last_issue_year`, `rechnungszins`, `provenance`: the tariff generations with the window of issue years and the *Rechnungszins* of each (decision of the owner, 2026-11-27; "The tariff generations"), read by no cell |

---

## Cash flow components and recursions

### Notation (defined once, used throughout)

| Symbol | Meaning |
|---|---|
| `t` | policy month, 0-based, `t = 0 … n − 1`, `n = proj_len()` (the number of projected months) |
| `u(t)` | `duration_mth(t) = duration_m_init + t`, elapsed policy months at the start of `t` |
| `x(t)` | `age(t) = issue_age + u(t) // 12` |
| `y(t)` | `policy_year(t) = u(t) // 12 + 1` |
| `z` | claim duration in months since onset, `z ≥ 1` |
| `k` | run-off slot, `k = 1, 2, 3` |
| `R` | `bu_rente_mth`, the agreed monthly *BU-Rente* |
| `R(t)` | `bu_rente_pp(t)` — the **insured** monthly *BU-Rente*, `= R × (1 + g_B)^n(t)`, `n(t) = dyn_steps(y(t) − 1)` |
| `R_p(t, z)` | `rente_pay_pp(t, z)` — the monthly *BU-Rente* **in payment** for cohort `z` |
| `K` | `karenz_m`; `g_L` = `annuity_esc_rate`; `g_B` = `beitragsdyn_rate` |
| `θ` | `beitragsverrechnung`; `ρ` = `rating_factor`; `φ` = `prem_freq_load`; `M` = `prem_cycle` |
| `κ` | `occ_factor` for the model point's `occupation_class`; `α` = `accept_factor` = 0,75; `υ` = `au_uplift` |
| `P` | `prem_gross_level_pp()`, the **level annual** *Bruttobeitrag* |
| `P_b(t)` | `prem_charged_inst_pp(t)` — the *Bruttobeitrag* instalment due at `t`; `P_z(t)` the *Zahlbeitrag* instalment |
| `i(x)`, `i_m(t)` | inception, annual and monthly |
| `r(z)`, `r_m(z)` | reactivation, annual and monthly |
| `q^a(x)`, `q^a_m(t)` | active-lives mortality, annual and monthly |
| `q^i(x, z)`, `q^i_m(t, z)` | disabled-lives mortality at the claim year of duration `z`, annual and monthly |
| `w(y)`, `w_m(t)` | lapse, annual and monthly |
| `l_a(t)`, `l_d(t, z)`, `l_r(t, k)` | `pols_actv`, `pols_dis_dur`, `pols_runoff_slot` |
| `V_r(t, k)` | `runoff_val(t, k)` — the run-off population times the *BU-Rente* it is being paid |
| `L(t)`, `L_p(t)` | `pols_if(t)`, `pols_prem(t)` |
| `v` | `(1 + rechnungszins)^(−1/12)`, used **only** in the equivalence, never to discount a published cash flow |
| `λ_i, λ_r, λ_d, λ_a` | the four first-order safety loads: 1,30 / 0,70 / 0,70 / 0,60, the two on mortality each on the unisex blend `u(·)` of its table |
| `A`, `β`, `γ` | `load_acq_bsum_once` 0,025; `load_admin_prem_inst` 0,09; `load_admin_pp_ann` 18,00 |
| `c_a`, `c_m` | `load_claim_assess_pp_once` 800,00; `load_claim_admin_pp_mth` 12,00 |

**Annual rates convert to monthly by** `p_m = 1 − (1 − p)^(1/12)`, applied to `i`, `r`, `q^a`, `q^i`
and `w` alike **[std]**. The library's convention is that `mort_rate` and `lapse_rate` are the
**annual** rates and `mort_rate_mth` / `lapse_rate_mth` the monthly ones, and the monthly rate is
strictly below the annual one wherever the annual one is positive.

### The decrement rates as composed

    i_m(t)      = 1 - (1 - i(x(t)) x κ x α x υ)^(1/12)
    r_m(z)      = 1 - (1 - r(z))^(1/12)
    q^a_m(t)    = 1 - (1 - 0.75 x q(mort_table, sex, x(t)))^(1/12)
    q^i_m(t,z)  = 1 - (1 - q(mort_dis_table, sex, x(t), claim year of z))^(1/12)
    w_m(t)      = 1 - (1 - w(y(t)))^(1/12)

`κ`, `α` and `υ` are the **only** three multipliers on the inception rate, and their composition is
the model's published definition of `inc_rate(t)`. `ρ` (`rating_factor`) is **not** among them: it
loads the premium and nothing else. The additive rise of the rating, `rating_add_permille / 1000`
(`ε`), comes **after** these multipliers and the core's contract factor, on the annual rate, capped
at 1: `inc_rate(t) = min(1, i(x(t)) κ α υ × inc_contract_factor() + ε)`
(`inc_contract_factor()` is `rating_inc_factor() × inc_terms_factor()`: the medical factor `rating_inc_factor` multiplies the second order only, by this Setzung, so that the first order and the premium do not carry it; `inc_terms_factor()`, 1.0, is the cell where a rule multiplies in a factor of the terms of the contract, in both orders: `inc_contract_factor_first()` returns it. `recov_terms_factor()`, 1.0 on the neutral point, is the same place for the reactivation in the best estimate, `recov_contract_factor()` returns it, and it carries the abstract-referral factor and the factor of the claim cause; `recov_contract_factor_first()` stays the core's hook), and the monthly rate
`i_m(t)` follows from it as above. On the neutral point `ε = 0` and the composition is unchanged.
The first order `inc_rate_first(s)` takes the same `ε` after its own loads.

### The premium — and the equivalence that fixes it

**No German BU rate card exists in this corpus**, so the *Bruttobeitrag* is an **output of a stated
first-order basis**, not an input. Run the same four-ledger chain on *Rechnungsgrundlagen erster
Ordnung* — `i × λ_i`, `r × λ_r`, `u(q^i) × λ_d`, `u(q^a) × λ_a` with `u` the unisex blend of a
table's two sexes (the rate of the insured's own sex for the generations of `mort_tariff_unisex` 0, see "Generations of the own sex") and `q^a` here the table rate before `mort_be_factor`, **no lapse** — write the
resulting ledgers `l_a^1`, `l_d^1`, `l_r^1`, `L_p^1`, `L^1`, and form, with `d(t) = v^t`:

    PV_prem  = Σ_t d(t) x (1 + g_B)^n(t) x L_p^1(t) / 12             per 1 EUR p.a. of Bruttobeitrag
    PV_rente = Σ_t d(t) x [ Σ_{z>K} R_p(t,z) l_d^1(t,z) + Σ_k V_r^1(t,k) ]   , 0 once x(t) >= benefit_end_age
    PV_wgh   = Σ_t d(t) x wiedereingliederung_m x V_r^1(t,3) x (1 - q^a_m(t))
    PV_cost  = Σ_t d(t) x [ c_a x n_inc^1(t) + c_m x (paying count) ]
    PV_admin = Σ_t d(t) x γ x L^1(t) / 12
    PV_rating = d(0) x K_r                                          the one-off risk-check cost, K_r = 150 € or 0
    BS_unit  = Σ_{y=1..Y} (1 + g_B)^dyn_steps(y-1)                  Beitragssumme per 1 EUR p.a.

and solve the equivalence, which is linear in `P` because both the acquisition and the proportional
administration loadings are proportional to it:

    P x PV_prem = PV_rente + PV_wgh + PV_cost + PV_admin + PV_rating
                + A x P x BS_unit + β x P x PV_prem

    =>  P = (PV_rente + PV_wgh + PV_cost + PV_admin + PV_rating) / ( PV_prem x (1 - β) - A x BS_unit )

`PV_rating` is a cost of conclusion that does not depend on `P`, so it is struck on an in-force point
too (the premium of its contract), and it is 0 on the neutral `rating_kind` `none`.

Then `prem_gross_level_pp() = ρ × P`, or `ρ × prem_current_pp` where the model point overrides it, or the column `prem_gross_level_pp` itself where a point states one (none shipped).
**The equivalence is struck before `ρ` and without lapse**, which is deliberate on both counts: a
*Risikozuschlag* prices an individually assessed impairment the base table does not carry, and the
model does not carry it either, so the loaded contract is priced above its own modelled cost — the
direction is stated and is pitfall 11; and German pricing does not anticipate lapse. **The
recursion is acyclic**: no decrement in this model depends on the premium, so nothing in `PV_*`
depends on `P`.

**The instalments actually billed.** With `M` months between payments,

    prem_due(t)      = ( u(t) mod M = 0 )
    P_b(t)           = prem_gross_level_pp() x (1 + g_B)^n(t) x φ x M / 12   where prem_due(t), else 0
    P_z(t)           = θ x P_b(t)                 prem_inst_pp(t), the Zahlbeitrag instalment
    prem_rebate_inst_pp(t) = (1 - θ) x P_b(t)

The *Ratenzahlungszuschlag* `φ` loads the tariff premium, so it scales the *Bruttobeitrag* and the
*Beitragsverrechnung* together and `θ` stays exactly the ratio the tariff quotes. On the anchor cell
`M = 1` and a premium falls in every month; on model point 4 (`annual`) it falls in months
0, 12, 24, … and is twelve times as large, which is the whole reason the grid is monthly and the
frequency is a parameter rather than a smoothing.

### Benefit amounts

    R(t)       = R x (1 + g_B)^n(t), n(t) = dyn_steps(y(t) - 1)   insured BU-Rente, escalating pre-claim
    R_p(t, z)  = R(t - z) x (1 + g_L)^((z - 1) // 12)          BU-Rente in payment for cohort z

`R(t − z)` is the insured *BU-Rente* at the moment of onset, which for a cohort at duration `z` in
month `t` is month `t − z`; on the `level` form it is simply `R`. The *Leistungsdynamik* steps on
each **anniversary of onset**: cohorts `z = 1 … 12` are paid `R(t−z)`, `z = 13 … 24` are paid
`1,02 × R(t−z)`, and so on. **A model that escalates the *BU-Rente* on the policy anniversary rather
than the claim anniversary has the wrong clock** (pitfall 9).

The run-off carries **amounts, not just counts**, because a cohort entering the run-off keeps the
*BU-Rente* it was on at the *Nachprüfung* date and receives **no further *Leistungsdynamik***
**[std]** — three months is inside one anniversary in every realistic case, so the simplification
costs nothing and removes a second duration dimension.

### The four-ledger chain

At end of month `t`, from the active ledger, in the order **mortality, then lapse, then incidence
among the survivors of both** **[std]**:

    surv(t)            = l_a(t) x (1 - q^a_m(t))
    pols_lapse(t)      = surv(t) x w_m(t)
    base(t)            = surv(t) - pols_lapse(t)
    pols_inception(t)  = base(t) x i_m(t)
    l_a(t+1)          <- base(t) - pols_inception(t)                 (before the run-off feed)

From each disabled cohort `z`, deaths first and terminations on the survivors:

    dsurv(t, z)        = l_d(t, z) x (1 - q^i_m(t, z))
    rec(t, z)          = dsurv(t, z) x r_m(z)
    l_d(t+1, z+1)      = dsurv(t, z) - rec(t, z)
    l_d(t+1, 1)        = pols_inception(t)
    pols_recovery(t)   = Σ_z rec(t, z)

From the run-off slots, at **active-lives** mortality — these lives have recovered:

    l_r(t+1, 1)        = pols_recovery(t)
    V_r(t+1, 1)        = Σ_z rec(t, z) x R_p(t, z)
    l_r(t+1, k+1)      = l_r(t, k) x (1 - q^a_m(t))          k = 1, 2
    V_r(t+1, k+1)      = V_r(t, k) x (1 - q^a_m(t))          k = 1, 2
    pols_reactivation(t) = l_r(t, 3) x (1 - q^a_m(t))
    l_a(t+1)          += pols_reactivation(t)

with `pols_death(t)` the sum of the three ledgers' deaths. **`pols_recovery` feeds the run-off, not
the active ledger**: a life that recovers in month `t` is still paid in months `t+1`, `t+2` and
`t+3`, and only then rejoins `l_a` [R3] [REG-R29].

**Closure.** Death and lapse are the only exits, so at every `t`

    L(t+1) = L(t) - pols_death(t) - pols_lapse(t)

and over the whole projection `Σ_t [pols_death(t) + pols_lapse(t)] + pols_if_at(n − 1, "AFT_DECR") = 1`.
Inception, recovery and reactivation are **internal transfers** and must not appear in that
identity — putting them there is how a multi-state model silently loses mass.

**At the *Leistungsendalter*** the benefit stops but **the mass is held, not deleted**: once
`x(t) ≥ benefit_end_age` every payment and every claim-maintenance cost is zero while the ledgers
keep rolling, so `check_states` and `check_pols_roll_fwd` still close. Those lives do **not** resume
paying premium **[std]** — they are still *berufsunfähig*, and the *Beitragsbefreiung* clause is
read here as keyed to the state rather than to the payment. The alternative reading is defensible;
it is named so that a user who takes it knows what to change. On eleven of the thirteen model points of the tariff
`benefit_end_age = cover_end_age` and the question does not arise.

### Cash flows and net_cf

    premiums(t)         = P_z(t) x L_p(t)
                          the Zahlbeitrag; the rebate (1 - θ) x P_b(t) is a cell and no flow
    claims(t,"BU_RENTE")      = [ Σ_{z>K} R_p(t,z) l_d(t,z) + Σ_k V_r(t,k) ]  x 1{x(t) < benefit_end_age}
    claims(t,"REINTEGRATION") = wiedereingliederung_m x V_r(t,3) x (1 - q^a_m(t))
    claims(t,"LAPSE")         = 0                                              [R9] [R5]
    stamm(t)            = 1 on the Stammscheibe of the contract (is_stamm_slice()), 0 on every other slice
    expenses(t)         = (A x prem_gross_level_pp() x BS_unit + K_r) x 1{t = 0 and duration_m_init = 0}
                        + β x P_b(t) x L_p(t)
                        + stamm(t) x γ / 12 x L(t)
    claim_expenses(t)   = c_a x pols_inception(t)
                        + c_m x [ Σ_{z>K} l_d(t,z) + Σ_k l_r(t,k) ] x 1{x(t) < benefit_end_age}
    net_cf(t)           = premiums(t)
                        - claims(t,"BU_RENTE") - claims(t,"REINTEGRATION") - claims(t,"LAPSE")
                        - expenses(t) - claim_expenses(t)
    liability_cf(t)     = - net_cf(t)

`premiums` is the *Zahlbeitrag*, the money collected, as in every product: the *Bruttobeitrag*
instalment less the *Beitragsverrechnung*, which is the cell `prem_rebate_inst_pp` and no column;
`check_prem_split` closes the two against the instalment due. **The acquisition charge is levied
once, at `t = 0`, and only on a new-business point**: an in-force point has already incurred it, and
charging it again at the valuation date is pitfall 14. The one-off risk-check cost `K_r`
(`rating_acq_pp_once()`, 150 € where `rating_kind` is not `none`, 0 otherwise) is part of that same
acquisition expense, so it follows the same rule.

**The flat administration falls once per contract, on the *Stammscheibe*.** The flat *Verwaltungskosten*
`γ / 12 x L(t)` is a cost the insurer has per policy and not per euro of premium or benefit, so a slice
that is not the *Stammscheibe* of its contract (a *Dynamik*, a *Zuzahlung*, a *Nachversicherung* or any
other slice, `slice_kind` other than `stamm`) bears none of it: the `stamm_factor()` of that slice is 0, and
the cell multiplies the flat charge by it (`admin_flat` in `expenses(t)`). On a point with `slice_kind` =
`stamm`, which is every contract of one slice, the factor is 1 and nothing changes. The acquisition charge
and the risk-check cost stay on every slice, as they do on a new-business point only, and the
*Leistungsbearbeitungskosten* scale with claims and stay on every slice; the premium's own flat loading
(`pv_admin_first()`, the *Stückkostenzuschlag* in the equivalence of `prem_gross_level_pp()`) stays per slice
as well, so a non-*Stammscheibe* slice still prices the flat loading into its premium while its cash flow
does not carry it. The shipped schema point of the second slice (`dynamik`) therefore carries no flat
administration, and its `expenses(t)` falls by that charge; that is the rule and not a change of the
premium.

`result_cf()` publishes, indexed by `t` with `df.index.name == "t"`, in this order:

    pols_if, pols_actv, pols_dis, pols_runoff, pols_prem, premiums,
    claims_bu_rente, claims_reintegration, claims_lapse, expenses, claim_expenses,
    liability_cf, net_cf

**The deferral (*Stundung*).** A contract in the state `deferred` (`prem_status`, with `deferral_m_left` months still to run) pays no premium while the deferral runs, and the instalments that fall due in those months are not lost: they form a stock per policy that is repaid later. The stock opens at `deferred_prem_pp_init` (the hook `deferral_stock_init_pp()`). Each month in the premium term that has an instalment due and is in the state `deferred` adds the instalment that would have been collected, `deferral_due_inst_pp(t)` = `beitragsverrechnung() x prem_gross_pp(t) x prem_freq_load() x prem_cycle_mth(t) / 12`, which is the *Zahlbeitrag* that `prem_inst_pp` would have carried. The stock accrues at the *Rechnungszins* where `deferral_interest` is 1 and not otherwise (`deferral_growth_mth()`). Its repayment starts with the month the deferral has run out, and it is repaid in `deferral_instalments_left` equal monthly amounts, or in one amount in the first month where that is 0 (the core's `deferral_repaid_pp(t)`). The back payment `prem_deferred_cf(t)` is that repayment per policy times `pols_prem(t)`; it enters `net_cf` as income and the rebuilt side of `check_net_cf_resid`. A contract in the state `paying` with an opening stock repays it from the valuation month on. Benefit and reserve are those of the paying contract; the first-order bases are not touched. On the neutral values (`deferred_prem_pp_init` 0, no state `deferred`) the back payment is 0 in every month.

**The result columns of the schema build.** Behind the columns above, `result_cf()` carries fourteen further columns, in this order: `res_tariff`, `zzr`, `claims_annuity_bonus`, `prem_deferred_cf`, `claims_lump_sum`, `res_claim`, `pols_paid_up`, `claims_au`, `claims_ci`, `claims_care`, `claims_assist`, `surplus_payout`, `prem_refund` and `pols_pending`. They are the result columns the schema of the result tables gives this product class (`docs/vorbau.md`). Apart from `prem_deferred_cf`, which the deferral computes ("The deferral (*Stundung*)" above), **every one is zero in every month** but `surplus_payout`, which the use `bar` computes ("The surplus paid out under `bar`" below): no formula computes the others yet. None of the others enters `claims`, `net_cf`, `liability_cf` or a `check_*` identity, and a sum over the frame's months adds zero for each. `res_tariff`, `zzr`, `claims_annuity_bonus`, `prem_deferred_cf`, `claims_lump_sum`, `res_claim` and `pols_paid_up` are cells of the core, which holds the result quantities several product classes carry (`docs/core.md`, "The outputs and checks"); `claims_au`, `claims_ci`, `claims_care`, `claims_assist`, `surplus_payout`, `prem_refund` and `pols_pending` are cells of this tariff alone, and the schema gives their names only; the description below is set right against the catalogue of the class the schema cites (`docs/vorbau.md`, "What stays open"); `surplus_payout`, which the catalogue names without a word on it, is still read off the name. `res_tariff`, `zzr`, `res_claim`, `pols_paid_up` and `pols_pending` are balances or counts and not flows; how an annual view takes them is settled by the commit that first computes one. The columns the frame had before keep their names and their order.

Since the reserve was built (`docs/vorbau.md`, block 36) `res_tariff`, `zzr` and `res_claim` hold the reserve of "The reserve" below, and since block 35 `claims_lump_sum`, `claims_assist` and `prem_refund` the one-off payments of the core's hooks, 0.0 where they pay nothing; the others are still zero.

| Column | The quantity it is to hold; zero until a formula computes it |
|---|---|
| `res_tariff` | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | The *Zinszusatzreserve* at month t |
| `claims_annuity_bonus` | The bonus annuity paid from surplus while a benefit is paid, in month t |
| `prem_deferred_cf` | The deferred premiums (*Stundung*) of month t and their back payment |
| `claims_lump_sum` | The one-off benefits of month t: a capital benefit, an immediate aid |
| `res_claim` | The *Deckungsrückstellung* of the benefits in payment at month t |
| `pols_paid_up` | The count of paid-up contracts at month t |
| `claims_au` | The benefits of month t on an *Arbeitsunfähigkeit* |
| `claims_ci` | The benefits of month t on a critical illness |
| `claims_care` | The care benefits of month t |
| `claims_assist` | The one-off aids of month t for a reorganisation of the business and for rehabilitation, beside the reintegration aid of `claims_reintegration` |
| `surplus_payout` | The surplus paid out in month t; 0 except under the use `bar` |
| `prem_refund` | The premiums paid during the assessment of a claim and refunded in month t after its acknowledgement |
| `pols_pending` | The count of lives at month t whose claim is reported and not yet decided |

`result_states()` publishes beside it `pols_inception`, `pols_recovery`, `pols_reactivation`,
`pols_death`, `pols_lapse`, `inc_rate`, `recov_rate`, `mort_rate`, `lapse_rate`, `bu_rente_pp`,
`prem_charged_inst_pp` and `prem_inst_pp`.

### The published identities

Seven `check_*()` cells, each returning a single `bool` over all `t` with a per-`t`
`check_*_resid(t)` companion:

| Check | Identity |
|---|---|
| **`check_net_cf`** (delib ruling 1) | `net_cf(t) = premiums(t) − Σ_kind claims(t, kind) − expenses(t) − claim_expenses(t)`; to `roll_fwd_tol()` times the larger of 1 and the month's `abs(bu_rente_pp(t))` |
| `check_states` | `pols_if(t) = pols_actv(t) + pols_dis(t) + pols_runoff(t)` |
| `check_pols_roll_fwd` | `pols_if(t+1) = pols_if(t) − pols_death(t) − pols_lapse(t)` — inception, recovery and reactivation are internal transfers |
| `check_dis_roll_fwd` | `pols_dis(t+1) = pols_dis(t) − pols_death_dis(t) − pols_recovery(t) + pols_inception(t)` |
| `check_runoff_roll_fwd` | `pols_runoff(t+1) = pols_runoff(t) − pols_death_runoff(t) − pols_reactivation(t) + pols_recovery(t)` |
| `check_prem_split` | `prem_charged_inst_pp(t) = prem_inst_pp(t) + prem_rebate_inst_pp(t)` — the *Zahlbeitrag* and the *Beitragsverrechnung* add up to the *Bruttobeitrag* instalment due |
| `check_cover_end` | `claims(t, "BU_RENTE") = 0` wherever `age(t) ≥ benefit_end_age`, and `premiums(t) = 0` wherever `age(t) ≥ cover_end_age` |

### Monthly processing order

For `t = 0, 1, …, proj_len() − 1`, in this order:

1. **Anniversary (start of month, `u(t) mod 12 = 0` and `u(t) > 0`).** Advance `y(t)` and `x(t)`.
   On the `dynamik` form, escalate the insured *BU-Rente* and the annual *Bruttobeitrag* by
   `(1 + g_B)`, while the step is still due: the step at the start of policy year `j` falls in
   policy month `12 j + 1`, and it is taken only if that month does not lie after `dyn_end_m`
   (`dyn_steps(y)` in the model, `y` where `dyn_end_m` is 0). After it the level stays put. Escalate each disabled cohort whose own claim anniversary falls in this month, i.e.
   `z mod 12 = 1`; the run-off values are **not** escalated **[std]**.
2. **Premium (start of month).** `prem_due(t)`; then `premiums(t) = P_z(t) × L_p(t)`, the
   *Zahlbeitrag* `P_z(t) = θ × P_b(t)` collected. `L_p(t)` is `pols_actv(t)` **plus** disabled
   cohorts `z ≤ K` — a life inside the *Karenzzeit* is *berufsunfähig* but is not yet being paid, so
   the *Beitragsbefreiung* has not started **[std]**.
3. **Administration expense (start of month).** `β × P_b(t) × L_p(t) + γ/12 × L(t)`, plus, at
   `t = 0` on a new-business point only, `A × prem_gross_level_pp() × BS_unit`.
4. **Benefit (start of month).** `claims(t, "BU_RENTE")` on disabled cohorts past the *Karenzzeit*
   and on all three run-off slots — zero once `x(t) ≥ benefit_end_age`.
5. **Claim-maintenance cost (start of month)** on the same paying population.
6. **Look up the rates** at `x(t)`, `y(t)` and each `z`: `i_m`, `q^a_m`, `w_m`, `q^i_m(·, z)`,
   `r_m(z)`.
7. **End of month — active ledger:** deaths, then lapses on the survivors, then inceptions on the
   survivors of both. Charge `c_a` on the inceptions.
8. **End of month — disabled cohorts:** deaths at `q^i_m(t, z)`, then terminations at `r_m(z)` on
   the survivors; the terminations enter run-off slot 1 carrying their *BU-Rente* as a value.
9. **End of month — run-off:** deaths at active-lives mortality; slot 1 → 2, slot 2 → 3; slot-3
   survivors return to the active ledger and are paid the *Wiedereingliederungshilfe*.
10. **Roll every ledger to `t + 1`.** At `t = proj_len() − 1` the projection ends: no maturity payment,
    no residual value, and any claim still in payment simply stops [S1].

### Known modeling pitfalls

These are the specific ways an implementation of *this* product looks right and is wrong. Each one
is a test.

1. **Weighting the premium by `pols_if` instead of `pols_prem`.** This is the classic German BU
   error: it charges premium to lives in claim and so silently deletes the *Beitragsbefreiung*,
   which is not an option but part of the core cover [S1]. Assert
   `premiums(t) = prem_inst_pp(t) × pols_prem(t)` at every `t`, and that
   `pols_prem(t) < pols_if(t)` wherever `pols_dis(t) + pols_runoff(t) > 0`.
2. **Losing one of the two premiums.** A model that knows only the *Zahlbeitrag* silently
   assumes the *Beitragsverrechnung* is permanent; one booking the *Bruttobeitrag* as premium
   overstates collected premium by `1/θ − 1 = 42,86 %` [R10] [S13] [S16]. Assert `check_prem_split`
   and `Σ prem_charged_inst_pp × pols_prem / Σ premiums = 1 / 0,70` to fifteen figures.
3. **One mortality rate for both states.** Disabled-lives mortality is materially heavier than
   active-lives mortality and is itself select on duration [R16] [REG-R50]. Assert
   `mort_rate_dis(t, 1) / mort_rate_dis(t, 61) = 3,0 / 1,2 = 2,5` at every `t`, the select shape
   of the table of the lives in claim, and `mort_rate_dis(t, z) > mort_rate(t)` at every `t` and
   `z`: the ratio is 8,3 at `z = 1` and 3,3 ultimately on the anchor at 30, and never 1.
4. **A flat reactivation rate.** Reactivation is front-loaded and near zero after about five years
   [R16] [REG-R50]. Assert `recov_rate(1) = 0,250`, `recov_rate(13) = 0,130`, `recov_rate(49) =
   0,025` and strict decrease across the first five claim years. A flat rate at the year-1 level
   roughly halves the projected benefit; at the ultimate level it roughly doubles it.
5. **Forgetting the § 174 three-month run-off.** A recovery does not stop the annuity in the month
   it happens; three further monthly payments follow the notice [R3] [REG-R29]. Assert
   `pols_runoff(t) > 0` wherever `pols_recovery(t−1) + pols_recovery(t−2) + pols_recovery(t−3) > 0`,
   and that suppressing the run-off strictly reduces `Σ claims_bu_rente`.
6. **Treating recovery and *konkrete Verweisung* as two decrements.** They end the benefit the same
   way, through the same *Nachprüfung*, with the same run-off, and no public data separates them
   [R3] [R29]. Assert the model publishes exactly one claim-termination-other-than-death rate.
7. **Confusing the *Karenzzeit* with the prognosis period or with the *Sechs-Monats-Fiktion*.**
   Three different things, and the retrieved wordings keep them in three different clauses: the
   *Prognosezeitraum* and the *Fiktion* are both part of the **definition** of BU (§ 2 Abs. 1 and
   Abs. 2 of the conditions), while the *Karenzzeit* defers **payment** on a BU already established
   and defers the pension only — "Die Karenzzeit gilt nur für die Rente" [S1] [S4] [S12]. On the
   anchor (`K = 0`) the first *BU-Rente* falls in the month **after** an onset, not six months
   after: assert `claims(t, "BU_RENTE") > 0` at the first `t` with `pols_dis(t) > 0`.
8. **Waiving the premium during the *Karenzzeit*.** The *Beitragsbefreiung* runs with the benefit,
   so a life inside the *Karenzzeit* still pays [S1] **[std]**. On model point 5 (`K = 6`) assert
   `pols_prem(t) = pols_actv(t) + Σ_{z ≤ 6} pols_dis_dur(t, z)` and that this exceeds `pols_actv(t)`
   at some `t`; on the anchor assert the two are equal at every `t`.
9. **Escalating the *BU-Rente* on the wrong clock.** *Leistungsdynamik* steps on the anniversary of
   **onset**, *Beitragsdynamik* on the **policy** anniversary before any claim. With
   `dyn_rate = 0` assert `bu_rente_pp(t)` is constant at 1 500,00 € while
   `rente_pay_pp(t, 13) = 1,02 × rente_pay_pp(t, 12)` and `rente_pay_pp(t, 12) = rente_pay_pp(t, 1)`.
10. **Double-counting the *Anerkennungsquote*.** The shipped inception table is **gross** of
    declinature and `accept_factor = 0,75` sits on top of it [REG-R53]. Assert the published
    composition `inc_rate(t) = inc_rate_base(t) × occ_factor × accept_factor × au_uplift` exactly
    (with `rating_add_permille = 0`; a positive value adds its per mille on top, capped at 1), so that a substitution which is already net is visible rather than silent.
11. **Confusing the two rating multipliers.** `occ_factor` loads the **inception rate** and reaches
    the premium only through the equivalence; `rating_factor` loads the **premium alone**. On model
    point 11 (`ρ = 1,50`) assert every claim and every decrement is identical to the unloaded twin
    while `premiums` scales by exactly 1,50; on model point 3 (BG4 against the anchor's BG1) assert
    `inc_rate` scales by exactly 3,00 while the premium ratio is slightly **below** 3,00, because
    the flat administration and assessment costs do not scale with the risk.
12. **Letting `sex` price.** Unlawful in Germany since 21 December 2012 [R15] [REG-R34]. Model
    points 1 and 2 differ **only** in `sex`: assert their `prem_gross_level_pp()` and every
    `*_first` cell of the pricing run are identical, while their `result_cf()` frames differ —
    the best estimate reads both mortality tables on the own sex, the first order their unisex
    blend.
13. **Running benefit past the *Leistungsendalter* or premium past the *Versicherungsdauer*.** On
    model point 9 (`benefit_end_age = 63`, `cover_end_age = 67`) assert
    `claims(t, "BU_RENTE") = 0` and `claim_expenses(t)` carries no maintenance component for every
    `t` with `age(t) ≥ 63`, while `premiums(t) > 0` continues to 67.
14. **Charging acquisition cost to an in-force model point.** On points 6 and 7
    (`duration_m_init > 0`) assert `expenses(0)` contains no acquisition component and equals
    `β × P_b(0) × L_p(0) + γ/12 × L(0)` exactly.
15. **Deleting the disabled mass at the *Leistungsendalter* instead of holding it.** Deleting breaks
    both state identities. On model point 9 assert `check_states()` and `check_pols_roll_fwd()` are
    `True` and that `pols_if(t)` is continuous across `age(t) = 63`.
16. **Paying the *Wiedereingliederungshilfe* on every recovery.** It is paid on the **completion of
    the run-off**, so a life that dies inside the run-off never returns to work and is paid nothing
    [S1] **[std]**. Assert
    `Σ claims_reintegration < wiedereingliederung_m × Σ (pols_recovery(t) × their Rente)`
    strictly, and that it equals `wiedereingliederung_m × Σ_t V_r(t,3) × (1 − q^a_m(t))`.
17. **Inventing a surrender or paid-up cash flow.** § 169 and § 165 VVG through § 176 give this
    contract both, and the model prices neither [R8] [R9] [R5]. Assert `claims(t, "LAPSE") = 0,0` at
    every `t` and that no `av_pp_at`, `cv_pp` or surrender cells exist.
18. **Assuming the *Beitragsdynamik* buys proportional cover.** The German mechanic prices each
    increment at the attained age, so a given premium increase buys **less** than proportional cover
    and less of it with age `[unverified]`. This model instead escalates premium and *BU-Rente* by
    the same `g_B` and prices the whole escalating stream by one equivalence at inception — which is
    internally consistent but is *not* the market's annual-repricing practice, and understates the
    premium the market would charge for the cover projected. On model point 4 assert both
    `bu_rente_pp` and `prem_gross_pp` grow by exactly `1,03` a year and record the direction.

---

## Policyholder behaviour modeling

All dynamic formulas are **[std]** reference constructions; there is no German calibration evidence
for any of them, and the two that would matter most are the two no source supplies.

- **Base lapse [std].** The duration table above, 4 % falling to 2 %. It is low by the standards of
  every other product in delib, and that is a real product fact rather than a modelling choice: once
  health has changed the cover cannot be replaced, so an insured with a claimable impairment cannot
  rationally lapse [S16].
- **Lapse selection [std], not modelled, direction known.** BU lapse is strongly selective — the
  healthy leave, the impaired stay — so a non-selective rate **understates** the average inception
  rate of the surviving book, and the understatement grows with duration. The reference construction
  a user should apply is `i_eff(t) = i(t) × [1 + λ × max(0, w_cum(t) − w_ref)]` with `w_ref = 0,20`
  and `λ = 0,30` **[std]**; the base run sets `λ = 0`, because stacking a selection loading on an
  already-[std] inception proxy compounds two unsourced choices. It is named in the model risks.
- **Premium-shock lapse [std], off.** On the `dynamik` form the policyholder receives a rising bill
  each year, and declining two or three consecutive increases extinguishes the option permanently
  `[unverified]`. The composite folds take-up into the **effective** `beitragsdyn_rate` — a
  policyholder accepting two increases in three is represented by a lower effective rate — rather
  than modelling a decision. That is the honest treatment of an option whose decline behaviour no
  source quantifies, and it keeps the equivalence acyclic: a shock-lapse module would make the lapse
  rate depend on the premium, which depends on the projection, which depends on the lapse rate.
- **Option take-up.** The *Nachversicherungsgarantie* is **not modelled at all** — it needs a
  take-up assumption **and** an anti-selection loading on the incremental cover, and neither is
  sourceable [S1] [S4] [S5]. The *Verlängerungsoption* is expressed as the model-point *Endalter*.
  The *AU-Klausel* is present as machinery with its uplift shipped at 1,00, so it is demonstrably
  inert until a user supplies a number (gap 12).
- **No dynamic reactivation behaviour.** Reactivation depends on claim duration alone here. In
  reality it depends on the insured's incentive to return to work, which depends on the ratio of the
  *BU-Rente* to her former income — the reason insurers cap the insurable *BU-Rente* at an
  *Angemessenheitsgrenze* on income. One retrieved AVB fixes that ceiling: total BU, EU and
  *Grundfähigkeit* entitlement, other private and occupational entitlements included, may not exceed
  "60 % des regelmäßigen jährlichen Bruttoeinkommens", and 25 % for *Beamte* [S9]. Modelling that feedback
  would need a replacement-ratio elasticity no source supplies.

---

## Worked example

**Configuration.** Model point 1, the anchor cell, in full: `claim_status = none`, `issue_age = 30`,
`sex = F`, `occupation_class = BG1` (*Bürotätigkeit*, `occ_factor` 1,00), `bu_rente_mth = 1 500,00 €`,
`cover_end_age = 67`, `benefit_end_age = 67`, `karenz_m = 0`, `annuity_esc_rate = 0,02`,
`premium_form = level`, `dyn_rate = 0,00`, `prem_freq = monthly` (`prem_cycle = 1`,
`prem_freq_load = 1,05`), `prem_current_pp = 0` so the *Bruttobeitrag* is **derived by equivalence**,
`beitragsverrechnung = 0,70`, `rating_factor = 1,00`, `au_klausel = false`, `au_uplift = 1,00`,
`wiedereingliederung_m = 6`, `duration_m_init = 0`, `claim_duration_m_init = 0`. Hence
`pols_if_init() = 1,0`, `proj_len() = 12 × (67 − 30) = 444`, and the projection runs over
attained ages 30 to 66 inclusive — 444 monthly rows, `t = 0 … 443`, of which the table below shows
a selection and the totals cover all of them.

**Assumptions, each tagged.** Inception `i(x) = 0,00110 × 1,06^(min(x,45) − 30) ×
1,13^(max(x,45) − 45)` **[std]**, unisex, gross of declinature, anchored at `i(30) = 0,001100`;
occupational factor `κ = 1,00` for BG1 **[std]**; acceptance factor `α = 0,75` [R21] [R20], sourced
(bib `DAV-Fortbildung/Tagungen/2022_11_Herbsttagung/HTG22_Tag1_LEBEN_Kurz-Schiergens.pdf` p. 30); *AU-Klausel* uplift `υ = 1,00` **[std]** (gap 12), so
`inc_rate(t) = i(x(t)) × 1,00 × 0,75 × 1,00`. Reactivation `r(z)` by claim year
0,250 / 0,130 / 0,070 / 0,040 / 0,025 / 0,018 / 0,014 / 0,011 / 0,009 / 0,008 / 0,006 **[std]**
[R16]. Active-lives mortality `q^a(x) = 0,75 × (0,00016 + 2,1653029589e−05 × 1,10^x)`, 0,75 of the
table factory's `dav2008t_proxy` for a woman **[std]** [R17], so `q^a(30) = 0,000403`;
disabled-lives mortality `q^i(x) = 0,8 × 0,00140 × 1,095^(x − 30)`, the table `dav1997ti_proxy`
for a woman **[std]** [R16], with its select factors 3,0 / 2,0 / 1,6 / 1,4 / 1,3 / 1,2 from
claim year 6 **[std]**. **Stale:** point 1 is of generation `2025`, which reads `dav2021ti_proxy` for the
lives in claim since the decision of 2026-11-30 (Mortality section), not `dav1997ti_proxy`; the disabled-lives
figures of this example, and the totals that rest on them, are those of `dav1997ti_proxy` and are not
re-derived here. Lapse 4,0 % / 4,0 % / 3,5 % / 3,0 % / 2,5 % / 2,0 % from policy year 6
**[std]**, with **no selection loading** (`λ = 0`). All annual rates converted by
`p_m = 1 − (1 − p)^(1/12)` **[std]**. First-order loads for the equivalence: inception × **1,30**,
reactivation × **0,70**, disabled-lives mortality × **0,70** and active-lives mortality × **0,60**,
each on the 50/50 unisex blend of its table (the latter a first-order death table, so 0,80 of the
best estimate of the blend), **no lapse**, `rechnungszins` **1,00 % p.a.** **[std]** [R13] [REG-R14] [REG-R15]. Charges
**[std]**: `load_acq_bsum_once` **2,5 % of the *Beitragssumme*** at issue, at the § 4 DeckRV cap [REG-R16], **4,0 %** for the generations of issue up to 2014 named in `param_keyed.csv` (the anchor, generation 2025, stays at 2,5 %); on the *Maklerweg*, `load_acq_makler_bsum_once` **4,0 %** in every generation, in premium and expenses alike; on the direkt channel, `load_acq_direkt_bsum_once` **0,5 %** in every generation, and the running `acq_run_prem_direkt` **+ 2,5 percentage points** on the premium over the whole premium term; all of it not on a net tariff;
`load_admin_prem_inst` **9 % of the *Bruttobeitrag***; `load_admin_pp_ann` **18,00 €** per policy per year
charged 1/12 monthly with **no inflation**; `load_claim_assess_pp_once` **800,00 €** per inception;
`load_claim_admin_pp_mth` **12,00 €** per month in payment. *Beitragsverrechnung* **0,70**, held
constant **[std]**. *Ratenzahlungszuschlag* **1,05** for the monthly mode **[std]**.
*Wiedereingliederungshilfe* **6 monthly *Renten*** on each completed run-off **[std]**.
*Leistungsdynamik* **2 % a year** on each anniversary of onset **[std]**. No *Beitragsdynamik*, no
*Risikozuschlag*, no premium-shock lapse, no lapse selection, no *Nachversicherungsgarantie*.

**The *Bruttobeitrag* the equivalence produces.** No rate card exists, so the premium is an
output. The first-order shadow ledgers — inception × 1,30, reactivation × 0,70, disabled-lives
mortality × 0,70 and active-lives mortality × 0,60 on the unisex blends, no lapse, discounted at
1,00 % — give, per 1 EUR p.a. of *Bruttobeitrag* and per policy at inception:

    PV_prem  =     29.0814446085      PV_rente = 23,276.6704838629
    PV_wgh   =    501.5816580277      PV_cost  =    317.1647699960
    PV_admin =    543.6526329150      BS_unit  =         37.0000000000

    P = (23,276.6704838629 + 501.5816580277 + 317.1647699960 + 543.6526329150)
        / (29.0814446085 x 0.91 - 0.025 x 37)
      = 24,639.0695448016 / 25.5391145937
      =   964.7581733650 EUR p.a.

so the annual *Bruttobeitrag* is **964,76 €**, the monthly instalment
`P x 1.05 / 12 = 84.4163401694` → **84,42 €**, and the *Zahlbeitrag* actually billed
`0.70 x 84.4163401694 = 59.0914381186` → **59,09 €**. The *Beitragssumme* is
`P x 37 = 35 696,05 €` and the acquisition charge 2,5 % of it. The figures are carried
**unrounded** through the projection; every displayed row below is stable at two decimals under
either treatment.

That instalment sits inside the 55 – 90 € monthly band the research recalls for an office
occupation at these terms `[unverified]` [S15], which is a plausibility check on the whole
construction and not a calibration: every input to it is **[std]**.

**The projection.** `pols_actv(t) = pols_if(t) − pols_dis(t) − pols_runoff(t)` and, because the
anchor cell has `karenz_m = 0`, `pols_prem(t) = pols_actv(t)` at every `t`; both are columns
of `result_cf()` and are omitted here for width. `claims_lapse(t) = 0.00` at every `t` — there is
no surrender or paid-up cash flow in this model — and is likewise a required column of
`result_cf()` omitted for width. `liability_cf(t) = −net_cf(t)` exactly. Amounts in euros,
`pols_*` to six decimals, cash flows to the cent. The table shows 18 of the 444 monthly rows;
the **Total** row covers all of them.

| t | age | pols_if | pols_dis | pols_runoff | premiums | claims_bu_rente | claims_reintegration | expenses | claim_expenses | net_cf |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 30 | 1.000000 | 0.000000 | 0.000000 | 59.09 | 0.00 | 0.00 | 901.50 | 0.05 | −842.46 |
| 1 | 30 | 0.996570 | 0.000069 | 0.000000 | 58.88 | 0.10 | 0.00 | 9.07 | 0.06 | 49.66 |
| 2 | 30 | 0.993153 | 0.000135 | 0.000002 | 58.68 | 0.21 | 0.00 | 9.03 | 0.06 | 49.38 |
| 3 | 30 | 0.989747 | 0.000200 | 0.000005 | 58.47 | 0.31 | 0.00 | 9.00 | 0.06 | 49.11 |
| 4 | 30 | 0.986353 | 0.000263 | 0.000010 | 58.27 | 0.41 | 0.01 | 8.97 | 0.06 | 48.82 |
| 5 | 30 | 0.982972 | 0.000324 | 0.000014 | 58.07 | 0.51 | 0.03 | 8.94 | 0.06 | 48.53 |
| 6 | 30 | 0.979601 | 0.000384 | 0.000019 | 57.86 | 0.60 | 0.04 | 8.91 | 0.06 | 48.25 |
| 11 | 30 | 0.962927 | 0.000658 | 0.000039 | 56.86 | 1.05 | 0.11 | 8.75 | 0.06 | 46.89 |
| 12 | 31 | 0.959626 | 0.000708 | 0.000043 | 56.66 | 1.13 | 0.12 | 8.72 | 0.06 | 46.63 |
| 59 | 34 | 0.841157 | 0.002798 | 0.000092 | 49.53 | 4.48 | 0.28 | 7.63 | 0.09 | 37.05 |
| 119 | 39 | 0.757807 | 0.005532 | 0.000116 | 44.45 | 9.14 | 0.35 | 6.85 | 0.14 | 27.97 |
| 179 | 44 | 0.682082 | 0.008640 | 0.000142 | 39.79 | 14.79 | 0.44 | 6.14 | 0.19 | 18.23 |
| 239 | 49 | 0.612461 | 0.012862 | 0.000205 | 35.42 | 22.68 | 0.63 | 5.47 | 0.29 | 6.35 |
| 299 | 54 | 0.547653 | 0.019603 | 0.000329 | 31.18 | 35.13 | 1.01 | 4.83 | 0.45 | −10.24 |
| 359 | 59 | 0.485958 | 0.029704 | 0.000517 | 26.93 | 53.63 | 1.58 | 4.19 | 0.70 | −33.17 |
| 419 | 64 | 0.424754 | 0.043679 | 0.000783 | 22.47 | 79.06 | 2.40 | 3.53 | 1.05 | −63.56 |
| 442 | 66 | 0.400569 | 0.049940 | 0.000905 | 20.67 | 90.41 | 2.77 | 3.26 | 1.22 | −76.99 |
| 443 | 66 | 0.399517 | 0.050189 | 0.000910 | 20.59 | 90.86 | 2.79 | 3.25 | 1.22 | −77.52 |
| **Total** | | **287.340493** | **7.152992** | **0.127806** | **16,549.13** | **12,739.97** | **390.68** | **3,451.16** | **174.35** | **−207.04** |

**The Total row is summed at full precision and then rounded**, which is not the same as adding
the rounded cells, and on a 444-row frame the difference is visible rather than notional. Adding
the 444 already-rounded cells instead gives premiums 16 549,11 €,
*BU-Rente* 12 739,91 €, *Wiedereingliederungshilfe* 390,64 €, expenses 3 451,15 €,
claim expense 174,47 € and `net_cf` −207,00 € — a discrepancy of up to 12 cents on a single column,
and of 4 cents on `net_cf`, which at that magnitude is 0,02 % of the number itself. The same holds
for the state columns: `pols_dis` sums to 7.152992 at full precision and to 7.152991 from the
rounded cells. **Assert the full-precision totals.**

Three features of the shape are worth naming. **Month 0 carries the whole acquisition charge** —
901,50 € of expense against a 59,09 € *Zahlbeitrag* — so `net_cf(0)` is −842,46 € and nothing else
in the projection is remotely like it. **The margin decays and then inverts**: `net_cf` runs from
+49,66 € in month 1 down through zero between months 264 and 265 (attained age 52) to
−77,52 € in the last month, which is the level *Bruttobeitrag* meeting an inception rate
that rises 13 % per year of age after 45. That crossing is the *Deckungsrückstellung* this model does not compute being
built and then run down, and it is why a level-premium BU contract has a real reserve where a
term-life contract of the same length has a small one [R9] [REG-R28]. And **the projection very
nearly breaks even undiscounted**: total cash collected — the premiums, net of the
*Beitragsverrechnung* — is 16 549,13 € against 16 756,17 € of claims and expense, a shortfall of
207,04 €, 1,3 % of it. That is not an identity and must not be read as one: the equivalence is struck
**discounted at 1 %** on **first-order** bases with **no lapse**, and this total is
**undiscounted** on best-estimate bases **with** lapse. The near-cancellation of those three
differences against the 30 % *Beitragsverrechnung* is a property of the shipped [std] parameters,
and moving any of them moves it. The sex of the life moves it too: the premium is struck on the
unisex blends, while the anchor, a woman, dies in claim at 0,8 of the unisex level and so draws
her *BU-Rente* longer; her twin of the other sex, model point 2, pays the same premium, draws
11 898,90 € of *BU-Rente* against her 12 739,97 € and ends at +562,61 €.

**Checks.**

*Month 0, rebuilt with a calculator.* The instalment is `964.7581733650 × 1.05 / 12 =
84.4163401694`. The *Zahlbeitrag* is `0.70 ×` that `= 59.0914381186` and the
*Beitragsverrechnung* the remaining `0.30 ×` that `= 25.3249020508`; the two add back to the
instalment, which is the `check_prem_split` identity in one line. Expense is
`0.025 × 964.7581733650 × 37 = 892.4013103626` of acquisition, plus
`0.09 × 84.4163401694 = 7.5974706152` of proportional administration, plus `18 / 12 = 1.50` of
flat administration — **901.4987809779**, the table's 901,50 €. Claim expense is
`800 × 0.000068540138 = 0.0548321107`. So
`59.0914381186 − 0 − 901.4987809779 − 0.0548321107 = −842.4621749700`, the
table's −842,46 €. Every term of `net_cf(0)` is accounted for and none of it is the model's own
`net_cf` formula restated.

*The first inception and the first *BU-Rente*, from the annual rates.* The composed inception
rate at age 30 is `0.001100 × 1.00 × 0.75 × 1.00 = 0.000825` — table rate, *Berufsgruppe*,
*Anerkennungsquote*, *AU-Klausel*, and nothing else. The active-lives mortality of a woman of 30
is `0.75 × (0.00016 + 2.1653029589e-05 × 1.10^30) = 0.000403374318`. Converting the three annual
rates to monthly:

    i_m   = 1 − (1 − 0.000825)^(1/12)       = 0.000068776010
    q^a_m = 1 − (1 − 0.000403374318)^(1/12) = 0.000033620743
    w_m   = 1 − (1 − 0.040000)^(1/12)       = 0.003396053199

and taking them in the model's order — mortality, then lapse on the survivors, then incidence on
the survivors of both:

    pols_inception(0) = (1 − 0.000033620743)(1 − 0.003396053199) × 0.000068776010
                      = 0.000068540138

which is `pols_dis(1)` in the table (0.000069), so `claims_bu_rente(1) = 1,500 × 0.000068540138 =
0.1028102076` → 0,10 €, and `claim_expenses(0) = 800 × 0.000068540138 = 0.0548321107`. The order
matters and is testable: taking incidence first would give 0.000068776010, a 0,34 % difference in
month 1 that compounds over 444 months. Note also what does **not** appear — the *Karenzzeit* is
zero, so the first *BU-Rente* falls in the month **after** an onset and not six months after it;
the prognosis period and the *Sechs-Monats-Fiktion* are both part of the definition of
*Berufsunfähigkeit* [S1] [S12] and neither defers a payment.

*The § 174 run-off, three months wide.* The month-1 disabled cohort sits at duration `z = 1`, so
its disabled-lives mortality, a woman's `0.8 × 0.00140 = 0.00112` at 30, carries the first claim
year's select factor and its reactivation the first claim year's rate:

    q^i_m(1,1) = 1 − (1 − 0.00112 × 3.0)^(1/12) = 0.000280432128
    r_m(1)     = 1 − (1 − 0.250)^(1/12)         = 0.023688424223
    pols_recovery(1) = 0.000068540138 × (1 − 0.000280432128) × 0.023688424223
                     = 0.00000162315256

and that is exactly `pols_runoff(2)` in the table (0.000002 displayed), because a claim that ends
at the end of month 1 enters run-off slot 1 at the start of month 2 rather than returning to
`pols_actv`. It is still paid: `claims_bu_rente(2) = 1,500 × (pols_dis(2) + pols_runoff(2)) =
1,500 × (0.000135198143 + 0.000001623153) = 0.2052319434` → 0,21 €. Three months later the
survivors complete the run-off and are paid the *Wiedereingliederungshilfe*:
`claims_reintegration(4) = 6 × 1,500 × pols_runoff_slot(4,3) × (1 − q^a_m) = 0.0146068997` →
0,01 €, the first non-zero cell in that column. A model that returned a recovery straight to the
active ledger would show a zero column there and three missing monthly *Renten* per recovery.

*Closure: the decrements sum to one.* Death and lapse are the only exits, so summing the two over
all 444 months and adding the survivors must return the policy:

    deaths    0.063803397317
    lapses    0.537728523269
    survivors 0.398468079414   ( = pols_if_at(443, "AFT_DECR") )
    ----------------------------
    total     1.000000000000

Inception, recovery and reactivation are **absent from that identity**, and that is the point:
they are transfers between the three ledgers, not exits, and a model that lists them there has
already lost mass. Over the whole projection 6,38 % of the cohort dies, 53,77 % lapses and
39,85 % survives to the *Endalter* with nothing payable — the lapse figure being large because
2 % a year compounds over 37 years, not because German BU lapse is high.

*The *Brutto* / *Zahl* ratio survives aggregation.* `Σ prem_charged_inst_pp × pols_prem / Σ premiums
= 23,641.6144544239 / 16,549.1301180968 = 1.428571428571429`, which is `1 / 0.70` to fifteen
figures. It has to be, because `prem_freq_load` scales the *Bruttobeitrag* and the
*Beitragsverrechnung* together and `beitragsverrechnung` is constant — and a model that knew
only one of the two premiums would have no way to show it.

**The *Beitragsdynamik* variant.** Model point 4 is the second premium form: `issue_age = 25`,
`occupation_class = BG2` (`occ_factor` 1,40), `bu_rente_mth = 1 200,00 €`, `premium_form = dynamik`
with `dyn_rate = 0,03`, and **annual** payment (`prem_cycle = 12`,
`prem_freq_load = 1,00`). Everything else is the anchor's. Hence `proj_len() = 12 × (67 − 25) = 504`,
so the frame is `t = 0 … 503`; `BS_unit = Σ_{y=1..42} 1,03^(y−1) = 82.0231964511`, and the
equivalence gives
`P = 1 105,92 €` — the *Bruttobeitrag* of the **first** year, not of the contract.

Two things this table shows that the anchor's cannot. **The premium falls in months 0, 12, 24, …
and nowhere else**, the whole policy year's *Bruttobeitrag* in one instalment and with no
*Ratenzahlungszuschlag* on it: in the eleven months between, `premiums` is
exactly zero while claims and the flat administration charge run on. That is why the grid is
monthly and the frequency a parameter rather than a smoothing. And **the insured *BU-Rente* and
the annual *Bruttobeitrag* escalate by exactly 1,03 on each policy anniversary and on nothing
else**: `1,236.00 / 1,200.00 = 1.03` and `1,139.095736 / 1,105.918190 = 1.03` to fourteen
figures, and both are flat within a policy year.

| t | age | prem_gross_pp | bu_rente_pp | pols_if | premiums | claims_bu_rente | claims_reintegration | expenses | claim_expenses | net_cf |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 25 | 1,105.92 | 1,200.00 | 1.000000 | 774.14 | 0.00 | 0.00 | 2,368.81 | 0.06 | −1,594.72 |
| 1 | 25 | 1,105.92 | 1,200.00 | 0.996579 | 0.00 | 0.09 | 0.00 | 1.49 | 0.06 | −1.64 |
| 11 | 25 | 1,105.92 | 1,200.00 | 0.963022 | 0.00 | 0.88 | 0.09 | 1.44 | 0.06 | −2.47 |
| 12 | 26 | 1,139.10 | 1,236.00 | 0.959730 | 764.63 | 0.94 | 0.10 | 99.75 | 0.07 | 663.77 |
| 13 | 26 | 1,139.10 | 1,236.00 | 0.956449 | 0.00 | 1.02 | 0.11 | 1.43 | 0.07 | −2.63 |
| 24 | 27 | 1,173.27 | 1,273.08 | 0.921094 | 755.32 | 1.74 | 0.17 | 98.49 | 0.08 | 654.84 |
| 60 | 30 | 1,282.06 | 1,391.13 | 0.839921 | 751.02 | 4.08 | 0.26 | 97.82 | 0.10 | 648.76 |
| 120 | 35 | 1,486.26 | 1,612.70 | 0.757846 | 782.21 | 9.05 | 0.38 | 101.71 | 0.15 | 670.93 |
| 240 | 45 | 1,997.41 | 2,167.33 | 0.615414 | 842.02 | 25.83 | 0.75 | 109.18 | 0.27 | 705.99 |
| 360 | 55 | 2,684.35 | 2,912.71 | 0.494775 | 879.11 | 69.99 | 2.29 | 113.77 | 0.62 | 692.44 |
| 480 | 65 | 3,607.55 | 3,914.45 | 0.383315 | 825.07 | 198.48 | 7.13 | 106.66 | 1.38 | 511.42 |
| 503 | 66 | 3,715.77 | 4,031.88 | 0.360914 | 0.00 | 238.07 | 8.65 | 0.54 | 1.49 | −248.75 |
| **Total** | | | | **313.005292** | **34,637.21** | **27,829.82** | **957.19** | **7,190.64** | **231.26** | **−1,571.70** |

Again the **Total** row is the full-precision sum rounded; adding the 504 rounded cells gives
premiums 34 637,18 €, *BU-Rente* 27 829,80 € and `net_cf` −1 571,81 €, and the largest
single-column discrepancy is 14 cents. The month-0 acquisition charge is
`0.025 × 1,105.9181901353 × 82.0231964511 = 2 267,77 €`, which is the whole of the 2 368,81 € in
that row bar the 9 % proportional loading on the year's *Bruttobeitrag* and a month's flat charge:
a 42-year escalating *Beitragssumme* is 82 times the first year's premium, not 42 times it, so
the *Zillmerung* base grows with the escalation rate as well as with the term [R13] [REG-R16].

**What the two options cost.** Model point 12 is the anchor with both escalations off —
`annuity_esc_rate = 0,00` and `wiedereingliederung_m = 0`, everything else identical — and
its equivalence gives `P = 824,13 €` against the anchor's 964,76 €. The *Leistungsdynamik* and
the *Wiedereingliederungshilfe* together are therefore worth **140,63 € p.a.**, 14,6 % of the
anchor's *Bruttobeitrag*, and the split between them is not additive because both are paid out of
the same claim population.

**The ratio of disabled to active mortality is not one number.** The two tables have different
laws and both are distinct by sex, so `mort_rate_dis(t, z) / mort_rate(t)` depends on age and sex:
on the anchor it is 8,3 at claim duration 1 and 3,3 ultimately at 30, and 9,9 and 4,0 at 66.
Pitfall 3 therefore asserts the select shape of the table of the lives in claim, which holds at
every age, and the excess over active mortality as an inequality.

---

## Valuation and reserve pointers

This library projects gross best-estimate-style liability cash flows, undiscounted, on a declared
grid. The valuation layers consume them and are cited, not reproduced.

- **The two German statutory reserves.** A BU book carries a *Deckungsrückstellung* for **active**
  lives — the prospective difference between future benefits and future premiums on
  *Rechnungsgrundlagen erster Ordnung*, at the *Rechnungszins* capped by the DeckRV — and a
  *Leistungsrückstellung*, the *Deckungsrückstellung für laufende Renten*, for **claims in
  payment**, which is the present value of the remaining annuity on disabled-lives bases and is much
  the larger per life [R9] [R21] [REG-R14]. This model computes both on the first-order bases of the
  pricing run, without costs and without a floor, in `res_tariff` (the active lives and the lives in
  claim) and `res_claim` (the lives in claim), with the *Zinszusatzreserve* in `zzr` ("The reserve"
  below); the cash-flow frame stays undiscounted.
- **Why the active reserve is real here.** A level *Bruttobeitrag* charged against an inception rate
  that rises about 13 % per year of age after 45 overcharges heavily in the early years, and the
  excess accumulates. That is the *provision pour risques croissants* problem in German dress, and
  it is what makes this product a better mechanics demonstration than a term-life contract
  [R9] [REG-R28].
- ***Zillmerung* and the surrender value.** § 4 DeckRV caps the *Zillmersatz* at 25 ‰ of the
  *Beitragssumme*, cut from 40 ‰ on 1 January 2015, with the rate in use at conclusion applying for
  the whole term [R13] [REG-R16] [REG-R20]; § 169 VVG independently requires acquisition costs to be
  spread over at least five years for the *Mindestrückkaufswert* [R9] [REG-R28]. **The two rules
  bind separately and the tighter one governs**: the DeckRV says what may be reserved, § 169 what
  must be paid.
- **Solvency II.** Best estimate plus risk margin under Directive 2009/138/EG and Delegated
  Regulation (EU) 2015/35, with EIOPA publishing the curves monthly [REG-R1] [REG-R2] [REG-R4];
  `BEL = Σ_t v(t) × liability_cf(t)` over the recursion above. **No cost-of-capital rate,
  contract-boundary rule or standard-formula shock in this library was read from a retrieved
  instrument**, so every such figure is **[std]** [REG-R2].
- **The contract boundary is not an open question here, and that is worth saying.** Unlike a French
  annually revisable *temporaire décès*, a German BU contract guarantees the *Bruttobeitrag* for the
  whole term; the insurer's only lever is the *Beitragsverrechnung*, which can move the *Zahlbeitrag*
  **up** to a contractually fixed ceiling and not beyond [S13] [S16]. The obligation therefore runs
  to the *Endalter* and the projection does too.
- **Statutory accounts and IFRS 17.** §§ 341–341o HGB with the RechVersV and BerVersV on the German
  side [REG-R54]; fulfilment cash flows plus a contractual service margin under IFRS 17 for IFRS
  reporters [REG-R55]. The same expected-cash-flow engine feeds both; grouping, CSM and the risk
  adjustment are out of scope.
- **Professional standards.** The *Verantwortlicher Aktuar* certifies that the
  *Deckungsrückstellung* is properly calculated and the premiums sufficient, under §§ 141–143 VAG
  [R15] [REG-R11], against the DAV's *Fachgrundsätze* [REG-R56].

---

## Key sensitivities and model risks

In rough order of leverage for a German BU block:

1. **The inception basis — level and slope.** Both are **[std]**, and the slope is the more
   dangerous on a 444-month run because it compounds: the proxy rises 6 % per year of age to 45 and
   13 % after, and the last decade before the *Endalter* carries most of the liability. Nothing in
   the corpus constrains either number. The *Endalter* is the same sensitivity seen from the other
   side, and it is the market's own dominant premium lever: cutting it from 67 to 60 removes the
   seven most expensive years of cover.
2. **The reactivation shape.** Front-loaded against flat is worth roughly a factor of two on
   projected benefit in either direction, and no public German source gives the duration profile
   [R16] [REG-R50]. It also interacts with the run-off: the more reactivation, the more three-month
   tails, and the tails are pure additional outgo.
3. **The *Beitragsverrechnung* ratio.** At 0,70 the model returns 30 % of every *Bruttobeitrag* as
   *Überschussbeteiligung*. Across the recalled 0,50 – 0,80 range, collected premium moves by ±43 %
   relative to the base — **the single largest parameter uncertainty in the model, and the one gap
   the corpus most conspicuously leaves open** (product spec, footnote 7). It is also the
   policyholder's principal risk, and its empirical history is not established [R23].
4. **The *Leistungsdynamik*.** Compounding 2 % over a claim that can run thirty years raises the
   final payment to about 1,70× the first and the total benefit by roughly a third against a level
   annuity. Turning it off with the *Wiedereingliederungshilfe* is model point 12, and the premium
   difference against the anchor is the clean measure of what the two options cost.
5. **The occupational factor.** BG1 to BG5 spans 4,5× on the inception rate, and the classification
   itself is not comparable between carriers [S6]. A model point misclassified by one *Berufsgruppe*
   is wrong by 40 % or more in claim cost — a larger error than any assumption on this list can
   produce on its own.
6. **Lapse level and, more importantly, lapse selection.** The level is low, so the level matters
   less here than in any other delib product; the **selection** matters more, and it is not
   modelled. The direction is known and one-sided: the surviving book is sicker than the shipped
   inception rate assumes, so projected claims are understated, increasingly so with duration.
7. **The acceptance factor.** 0,75 scales every claim linearly and interacts with whether the
   inception basis is gross or net of declinature [REG-R53]. Getting the interaction wrong is a 25 %
   error in one direction or the other, and it is invisible in the totals.
8. **The three-month run-off, and the timing simplifications around it.** The run-off is small in
   aggregate but structural, and it is the one place where a German statutory rule reaches directly
   into a monthly cash flow [R3]. Beside it sit two deliberate timing simplifications, both stated
   rather than discovered: **the claims-decision delay is not modelled**, so the model pays from
   onset instead of paying a catch-up lump some months later — right in amount, early in timing; and
   the two-week *qualifizierte Mahnung* period is not modelled, so lapse falls about a month early
   [REG-R30].
9. **The charge basis.** Every level is **[std]** and the only sourced number in it is a ceiling
   [R13] [REG-R16] — DeckRV § 4 Abs. 1: "Der Zillmersatz darf 25 Promille der Summe aller Prämien
   nicht überschreiten", with the base settled as the sum of all premiums, and both retrieved AVB
   restating it as 2,5 % of the premiums payable over the term [S1] [S6]. Acquisition cost at the cap on a 37-year *Beitragssumme* is the largest single
   expense item and is charged entirely in month 0, so it dominates the first-year `net_cf` and
   nothing else in the projection.
10. **The *Rechnungszins*.** It touches nothing in the published cash flows — they are undiscounted —
    and everything in the premium that generates them. At 1,00 % over a 37-year contract it is a
    material lever on `prem_gross_level_pp()`. The **rate** is now read from DeckRV § 2 Abs. 1 — "auf
    1 Prozent festgesetzt" — and its `[unverified]` is removed; the **effective date** is not in the
    consolidated text and keeps its tag [R13] [REG-R15].

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-berufsunfaehigkeit-r1
[R10]: #delib-berufsunfaehigkeit-r10
[R12]: #delib-berufsunfaehigkeit-r12
[R13]: #delib-berufsunfaehigkeit-r13
[R14]: #delib-berufsunfaehigkeit-r14
[R15]: #delib-berufsunfaehigkeit-r15
[R16]: #delib-berufsunfaehigkeit-r16
[R17]: #delib-berufsunfaehigkeit-r17
[R2]: #delib-berufsunfaehigkeit-r2
[R20]: #delib-berufsunfaehigkeit-r20
[R21]: #delib-berufsunfaehigkeit-r21
[R23]: #delib-berufsunfaehigkeit-r23
[R29]: #delib-berufsunfaehigkeit-r29
[R3]: #delib-berufsunfaehigkeit-r3
[R31]: #delib-berufsunfaehigkeit-r31
[R5]: #delib-berufsunfaehigkeit-r5
[R8]: #delib-berufsunfaehigkeit-r8
[R9]: #delib-berufsunfaehigkeit-r9
[REG-R1]: #delib-reg-r1
[REG-R11]: #delib-reg-r11
[REG-R14]: #delib-reg-r14
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R18]: #delib-reg-r18
[REG-R2]: #delib-reg-r2
[REG-R20]: #delib-reg-r20
[REG-R23]: #delib-reg-r23
[REG-R24]: #delib-reg-r24
[REG-R28]: #delib-reg-r28
[REG-R29]: #delib-reg-r29
[REG-R30]: #delib-reg-r30
[REG-R34]: #delib-reg-r34
[REG-R37]: #delib-reg-r37
[REG-R4]: #delib-reg-r4
[REG-R47]: #delib-reg-r47
[REG-R48]: #delib-reg-r48
[REG-R50]: #delib-reg-r50
[REG-R53]: #delib-reg-r53
[REG-R54]: #delib-reg-r54
[REG-R55]: #delib-reg-r55
[REG-R56]: #delib-reg-r56
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->

## The opening states and the durations

Phase B, block 23 (`docs/vorbau.md`). The state of the valuation date seeds the ledger it names; on the shipped points, `none` and `claim`, every ledger opens as before.

- **`claim_limited`**, a limited acknowledgement (*befristetes Anerkenntnis*), is seeded as `claim`, at cohort `seed_claim_dur()`. For the months `t < seed_ack_m_left()`, the column `claim_ack_m_left` read by the cell `claim_ack_m_left()`, the seeded cohort reactivates at no rate: `dis_exits(t)` sets its reactivation to 0 and `dis_cohorts(t + 1)` rolls it at `1 - q` alone. From month `seed_ack_m_left()` on it is an unlimited claim at the reactivation rate of its claim duration.
- **`runoff`**, the § 174 payment after the end of a claim, is seeded into the run-off at slot `seed_runoff_slot()`, `runoff_m_init() + 1`: the months already paid move it on, and it is paid its remaining months, returns with the *Wiedereingliederungshilfe* after the last slot and pays premium from then on as every run-off does. Its value is `runoff_seed_rente_pp()`, the *BU-Rente* a point in claim of the same `claim_duration_m_init` would be paid at `t = 0`, frozen. A run-off whose months are all paid, `runoff_m_init` of `runoff_months` or more, raises `ValueError`.
- `claim_pending` and `au_claim` are states of their own ("The pending claim and the AU benefit").
- **`claim` with `karenz_m_left_init` above 0** is a claim that has occurred whose *Karenzzeit* still runs `seed_karenz_m_left()` months, the core's `karenz_m_left_init()` on a `claim` point and 0 elsewhere. In the months `t < seed_karenz_m_left()` the seeded cohort, element `seed_claim_dur() - 1 + t`, stands inside the *Karenzzeit* of `dis_in_karenz(t)`: it is not paid (`dis_in_payment(t)`, read by `claims_other` and `claim_expenses`) and pays premium (`pols_prem`); from month `seed_karenz_m_left()` on it is paid and waived, whatever its duration. The ledgers do not change: the *Karenzzeit* defers the payment, not the claim. With 0, the neutral value, the seeded cohort keeps the *Karenzzeit* by duration, `karenz_m()`, and the cells slice the arrays as before.

- **The longest benefit term** `benefit_term_max_m()`, the class column of that name, 0 to the *Leistungsendalter*: a cohort is paid from the end of its *Karenzzeit* for at most these months, the cohort indices `karenz_m()` below `paid_dur_end()`; a seeded claim with `seed_karenz_m_left()` above 0 counts them from the end of that *Karenzzeit* (`dis_past_max(t)`). Past its term a cohort stays in the disabled ledger, waived and unpaid as at the *Leistungsendalter*, its value set to 0 in `dis_cohorts` and `dis_cohorts_first`, so that a reactivation after the end of the benefit carries no *BU-Rente* into the run-off. The first-order run reads the same term, so the *Bruttobeitrag* of the equivalence is struck on it.
- **The calendar months of the ends** `cover_end_month()` and `benefit_end_month()`, 0 on the anniversary: an end in calendar month c falls at the start of the first month c on or after the anniversary of the age, `end_month_offset(c)` = `(c - issue_month()) % 12` months after it. The cover's end moves the frame and the pricing run, `horizon_rest_mth()` and `first_len()`, and with them the premium term `in_prem_term`; the benefit's end is `benefit_end_mth()`, read through `benefit_ended(t)` by `claims_other`, `claim_expenses` and `check_cover_end_resid`, and in the first-order run by `pv_rente_first` and `pv_claim_cost_first`. On 0 the tests are those of the ages as before.

**How a rule uses it.** A rule of the end of a limited acknowledgement (a re-assessment, a decision after the months) reads `seed_ack_m_left()` and acts in `dis_exits` and `dis_cohorts` at the seeded cohort `seed_claim_dur() - 1 + t`; a rate it needs is an item of `param_tariff_type.csv`. A rule of the run-off (another length, a payment of the months at once) reads `seed_runoff_slot()` and the item `runoff_months`. A rule of the *Karenzzeit* of a claim begun (a premium refunded after it, a payment backdated to the onset) reads `seed_karenz_m_left()` and the masks `dis_in_karenz(t)` and `dis_in_payment(t)`, never the column. A rule of a duration (a lump sum at the end of the longest term, a reduced benefit after it) reads `paid_dur_end()`, `dis_past_max(t)`, `benefit_ended(t)` and `first_len()`, never the columns; the *Beitragssumme* `beitragssumme_unit()` still counts whole years to the *Endalter*, and a rule that takes the months past it into the acquisition charge changes it there.

## The amounts, the rates and the premium as cells

Phase B, block 35 (`docs/vorbau.md`; `docs/core.md`, "The amounts, the rates and the premium of a claim"). The value of a claim cohort, its rates and the premium are built from cells whose members a rule sets; every member stands at its neutral value, under which the model computes as before.

- **The amount at the onset** `rente_inception_pp(t)`, `bu_rente_pp(t) x benefit_share()`, the *BU-Rente* a claim that begins at the end of month t comes into payment on, in cohort 1 of `dis_cohorts(t + 1)`; `rente_inception_pp_first(s)` in `dis_cohorts_first(s + 1)`. The claim of the valuation date is paid `rente_pay_pp(t, z) = rente_inception_pp(t - z) x leistungsdyn_factor(z)`, the amount at its onset escalated since. The share `benefit_share()` is the core's hook, 1.0. Under `surplus_use` = `bonusrente` the amount is raised by `1 + bonus_rente_share()` (see "The bonus rente" above); `rente_inception_pp_first` never is.
- **The agreed annuity of the month** `bu_rente_mth_at(t)`, `bu_rente_mth()` changed by the hook `bu_rente_changes()` through the core's `event_value`, read by `bu_rente_pp(t)`; `()`, no change. The first-order run reads `bu_rente_mth()`.
- **The factors of the contract** of the core, each 1.0: `inc_contract_factor()` on `inc_rate(t)` and `inc_contract_factor_first()` on `inc_rate_first(s)`, after the multipliers of the tariff and the first-order load; `recov_contract_factor()` on `recov_rate(z)` and `recov_rate_mth_year()`, `recov_contract_factor_first()` on `recov_rate_first(z)` and `recov_rate_first_mth_year()` after the load `recov_load_first`, the first order on the rates of the table. The product fills the two terms cells from the tariff: `inc_terms_factor()` is `inc_factor_abstract_referral` (0.95, both orders) times, where `prognosis_m()` is 36 or 0, `inc_factor_prognosis_36` (0.90) or `inc_factor_prognosis_lasting` (0.80), both orders; and `recov_terms_factor()` is `recov_factor_abstract_referral` (1.10, best estimate only), each where `abstract_referral()` is 1 and 1.0 elsewhere; the items are a Setzung, decision of the owner, 2026-12-08, and the neutral values leave them unread.
- **The premium pattern** of the core, `prem_pattern(y)`, 1.0, on the premium of each policy year: `prem_gross_pp(t)` at `policy_year(t)`, the equivalence's `pv_prem_unit_first()` at `policy_year_first(s)` and the *Beitragssumme* `beitragssumme_unit()` year by year.
- **The one-off payments** of the core's hooks `inception_lump_pp`, `benefit_end_lump_pp` and `reactivation_lump_pp`, each 0.0, booked by `lump_payment(t, column)` on `pols_inception(t)`, `pols_benefit_end(t)` and `pols_reactivation(t)` in `claims_lump_sum`, `claims_assist` and `prem_refund`, the claim kinds `LUMP_SUM`, `ASSIST` and `PREM_REFUND` of `claims`, beside the *Wiedereingliederungshilfe*; `check_net_cf_resid` rebuilds them kind by kind.
- **The premium of the month** `prem_gross_pp(t)` on the core's `prem_gross_level_pp_mth(t)`, and the instalment `prem_charged_inst_pp(t)` on the months between instalments in force, `prem_cycle_mth(t)`.
- **The payment frequency of the month** `prem_freq_changes()`, the product's override of the core's hook, returns `((change_m(), prem_freq_next()),)` where `prem_freq_next()` is not `-` and `change_m()` is not 0, else `()`; `prem_freq_mth(t)`, `instalments_mth(t)` and `prem_cycle_mth(t)` read it through the core's `event_value`. From the policy month `change_m` on, the instalments fall at the rhythm of `prem_freq_next` and carry its *Ratenzahlungszuschlag* `prem_freq_load_mth(t)` from `prem_freq_table.csv`, in `prem_charged_inst_pp(t)`, `arrears_due_inst_pp(t)`, `deferral_due_inst_pp(t)` and `pause_missed_pp()`, the loading of the constant frequency `prem_freq_load()` where no change is agreed. The *Bruttobeitrag* `prem_gross_pp(t)`, the sum insured, the *BU-Rente*, the reserve and the acquisition cost stay as they are, and no fee falls due. The hook does not test whether the month lies before the valuation date; a past change acts in no month.
- **The premium adjustment of the month** `prem_gross_level_pp_changes()`, the product's override of the core's hook of the level premium, returns `((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)` where `prem_adj_m()` is not 0, else `()`; `prem_gross_level_pp_mth(t)` reads it through the core's `event_value`. From the policy month `prem_adj_m` on, the *Bruttobeitrag* `prem_gross_pp(t)` is the agreed factor times the conclusion's premium, with the *Beitragsdynamik* `dyn_factor(t)` and the premium pattern of the policy year on it, and the instalments `prem_charged_inst_pp(t)`, `prem_rebate_inst_pp(t)` and the *Zahlbeitrag* follow it; the *Beitragsdynamik* rises on the adjusted premium. The reserve, the net premium `res_prem_net_pp()`, the acquisition cost and the *Beitragssumme* read `prem_gross_level_pp()` of the conclusion and stay, and the *BU-Rente* stays. A life in the *Leistungsbezug* pays no premium as before (`pols_prem`). The hook does not test whether the month lies before the valuation date; a past adjustment acts in no month.

**How a rule uses it.** A rule of the share a claim is paid (a degree, a *Staffel*, a waiver alone on `host_prem_waived_pp`) overrides `benefit_share()`; a rule of a loading of the contract on a rate overrides the factor of its order, `inc_contract_factor()`, `inc_contract_factor_first()`, `recov_contract_factor()` or `recov_contract_factor_first()`; a rule of a premium that steps by policy year overrides `prem_pattern(y)`; a rule of a one-off payment at the onset, the end of the benefit or the reactivation overrides the core's hook of its event for its column; a rule of a change of the agreed *BU-Rente* returns its pair in `bu_rente_changes()`, a change of the premium or the frequency the pair of the core's `prem_gross_level_pp_changes()` or `prem_freq_changes()`; a value the tariff fixes is an item of `param_tariff_type.csv`, read through `param("<item>")`.

## The reserve

The *Deckungskapital* is computed on the first-order bases of the pricing run (`docs/core.md`, "The reserve of a product with claim cohorts"; `docs/vorbau.md`, block 36). `res_sweep` rolls the values per life back from the *Endalter* over the three ledgers of the first-order run: an active life, a life in claim per claim duration and per 1 of the *BU-Rente* its cohort carries, and a life in each run-off slot and per 1 of its *BU-Rente*. The rates are those of the shadow ledgers (inception x 1.30, reactivation x 0.70, disabled-lives mortality x 0.70, active-lives mortality 0.60 of the first-order table, no lapse); the interest is that of the purpose `res`, the point's `rechnungszins`. The benefits are the *BU-Rente* after the *Karenzzeit*, to the longest benefit term and the *Leistungsendalter*, with the *Leistungsdynamik* from the onset, the § 174 run-off and the *Wiedereingliederungshilfe* on its completion, and the one-off payments of the core's hooks; a reactivated life returns to the active lives and is valued there again. The reserve premium `res_prem_net_pp()` is the net premium of the equivalence without costs, unzillmered, struck at inception: the reserve of an active life at conclusion is 0, and the value of its benefits and of its premium there are `pv_rente_first() + pv_wiedereingl_first()` and `pv_prem_unit_first()`.

| Column | What it holds at the start of month t |
|---|---|
| `res_tariff` | the reserve of an active life, `res_tariff_pp(t)`, times `pols_actv(t)`, plus `res_claim(t)` |
| `res_claim` | the reserve of the claim cohorts of `dis_cohorts(t)` and of the run-off, each cohort by its lives and its *BU-Rente* |
| `zzr` | the *Zinszusatzreserve* (§ 5 Abs. 4 DeckRV): the same values at the *Referenzzins* for 180 months and the interest of the reserve after them, less the reserve, for the active lives (`zzr_pp`) and the lives in claim (`zzr_claim`); 0 where the *Rechnungszins* is not above the *Referenzzins*, as on every shipped point |

The reserve has no floor: near the *Endalter*, and where the *Leistungsendalter* lies before it (model point 9), the level premium exceeds the value of the remaining cover and the reserve of an active life is negative. It enters no cash flow and no check.

## The paid-up contract

A contract free of premium, the core's `is_prem_free(t)`, `paid_up` at the valuation date, `dormant` (computed as paid-up; the way back to the premium is a later rule), or paid-up from the agreed policy month `pup_m` (`pup_start_mth() = pup_m() - 1`), pays no premium: the core's `prem_flows` stops it (`docs/core.md`, "The status and the phases"; `docs/vorbau.md`, block 38). Its benefit is the paid-up *BU-Rente* `pup_rente_mth()`: the reserve of an active life of the paying contract at the start of the month of the *Beitragsfreistellung*, the core's `prem_free_start_mth()` (the valuation month for a point paid-up or dormant at the valuation date), divided by `pup_unit_value(s)`, the first-order value there of the benefits per 1 EUR of monthly *BU-Rente* without premium, on the rates and the interest of the reserve. A claim that begins from that month on comes into payment on it (`bu_rente_pp`), without the *Beitragsdynamik* or an agreed change after it; a claim in payment keeps its *BU-Rente*. Below the minimum `pup_min_rente_mth` of `param_tariff_type.csv`, 0.0, the paid-up *BU-Rente* is 0.0.

The reserve of the paid-up contract, `res_pup_state_values(s)`, is the paid-up *BU-Rente* times the values of `res_sweep_on("paid_up", ...)`, whose terms `res_pup_term_matrices()` hold no premium, the share of the benefit at the onset and no one-off payments; `res_life_values(s)` takes it from the month of the *Beitragsfreistellung* on, so that the reserve of an active life is continuous there, and the *Zinszusatzreserve* stands on the same values. Before an agreed *Beitragsfreistellung* the reserve is that of the paying contract.

**The stated paid-up annuity (Bestandswert).** Where the contract is free of premium at the valuation date (`is_prem_free(t_start())`, `paid_up` or `dormant`) and the model point states `paid_up_annuity_pp_init` above 0, the paid-up *BU-Rente* is the stated annuity of the Bestandsführung, a year's amount per policy, divided by twelve: `pup_rente_mth()` returns `paid_up_annuity_pp_init() / 12` and does not derive it from the reserve of the paying contract. The minimum `pup_min_rente_mth` applies to the monthly amount as before (0.0 where it lies below). The stated value takes precedence over the derivation, the reserve of that contract being the Bestandswert's own, so `pup_unit_value`, `arrears_setoff_pp()` and `prem_free_start_mth()` do not enter it. On every other point, in particular where `paid_up_annuity_pp_init` is 0.0 or the valuation-date state is neither `paid_up` nor `dormant` (including model point 19), the derivation above stands. No check cell is changed. The reserve of an active life in the month of an agreed *Beitragsfreistellung* is then that of the stated *BU-Rente*, not that of the paying contract; this is intended.

**Arrears (`prem_status` = `arrears`).** A contract in the premium state `arrears` (*Verzug*) turns paid-up two months after the valuation date. The period is the item `arrears_m_to_paid_up` (2) of `param_tariff_type.csv`, read through the override of the core's hook `arrears_paid_up_m()`: after the reminder the insurer terminates the contract and it is converted into the paid-up one (§§ 166 and 165 VVG), with the period of the life-insurance products. In the two months of arrears the full *BU-Rente* stays insured, no instalment flows, and a claim that begins in them keeps it; from `prem_free_start_mth()` on the paid-up *BU-Rente* `pup_rente_mth()` applies, on the reserve of that month. The arrears set off at the conversion (`arrears_setoff_pp()`, § 165 Abs. 3 VVG, as in the Kapitallebensversicherung) reduce the paid-up *BU-Rente*: the override of the core's hooks reads the arrears of the valuation date, the column `arrears_pp_init` (`arrears_stock_init_pp()`), and the instalments that fall due in the months of arrears and are not paid, before the *Beitragsverrechnung*, `arrears_due_inst_pp(t)` = `prem_gross_pp(t) x prem_freq_load_mth(t) x prem_cycle_mth(t) / 12` where the month lies in the premium term, an instalment falls due and the state is `arrears` (these months run up the arrears). `pup_rente_mth()` takes the reserve of that month less `arrears_setoff_pp()`, floored at 0, before it divides by `pup_unit_value(s)`; the minimum `pup_min_rente_mth` is then tested as before. The reserve of the paid-up contract, `res_pup_state_values(s)`, rests on the smaller rente. A contract with no arrears at the valuation date that is not in `arrears`, and every other state, has `arrears_setoff_pp()` 0.0 and computes as before. A contract with arrears that never becomes paid-up reads no `pup_rente_mth()`, and nothing changes there.

## The premium pause

**Pause with effect on the benefit (`prem_status` = `paused`, `pause_m_left` > 0, `pause_effect` = `benefit` or `reserve`).** Today no instalment flows in the pause (`prem_flows`), and afterwards the contract pays on and the *BU-Rente* stays whole. With the effect on the benefit nothing is repaid, the premium stays as it was, and the *BU-Rente* falls from the end of the pause so that premium and benefit are equivalent again. `reserve` is the same calculation in this product (the missed instalments are missing in the reserve and the benefit follows it; decision of the owner, 2026-11-30); every other value of `pause_effect` and every point that is not `paused` changes nothing and raises no error (`premium` is the next paragraph). `pause_m_used_init` is not read.

**Pause with effect on the premium (`prem_status` = `paused`, `pause_m_left` > 0, `pause_effect` = `premium`).** Today no instalment flows in the pause, and afterwards the contract pays the old premium on. The benefit stays whole, in the pause and after it: the pause months are given free of charge, and nothing lowers the *BU-Rente* or the reserve of the active lives. The instalments that fall due in the pause are not lost but repaid after it, without interest, in equal monthly amounts over the remaining premium term (decision of the owner, 2026-11-30). The pause is settled as an interest-free deferral: the core's `deferral_from_pause()` is overridden to `pause_effect() == "premium"`, and `deferral_pause_repay_months()` to `first_len() - duration_m_init() - pause_m_left()`, the months from the end of the pause to the end of the premium term, at least 1. `deferral_due_inst_pp(t)` returns the instalment `beitragsverrechnung() x prem_gross_pp(t) x prem_freq_load_mth(t) x prem_cycle_mth(t) / 12` also in the months in which `is_prem_paused(t)` and `deferral_from_pause()` hold, in the premium term and where an instalment falls due, so that the core's stock (`deferral_stock_pp`), its repayment (`deferral_repaid_pp`) and `prem_deferred_cf(t)` carry it; the repayment enters `net_cf` and the cash-flow residual check, not `premiums`. The core's growth and window use the valuation-date state, so the stock bears no interest on any value of `deferral_interest`. Every other value of `pause_effect`, and every point that is not `paused`, changes nothing. No check cell is changed. The *Zahlbeitrag* of the repaid instalments is the paying contract's, as in the other pause paragraph; the premium of the pause months is not counted as collected income.

The cells (module `Projection`): `pause_effect()` reads the column; `pause_benefit_end_mth()` is `duration_m_init() + pause_m_left()` where the trigger holds (state read at the valuation date, `is_prem_paused(t_start())`), else -1; `pause_missed_pp()` is the sum, over the months 0 to `pause_m_left() - 1` in which `in_prem_term` and `is_instalment_due` hold, of the *Zahlbeitrag* instalment `beitragsverrechnung() x prem_gross_pp(t) x prem_freq_load_mth(t) x prem_cycle_mth(t) / 12`, without interest; `pause_rente_cut_mth()` is `pause_missed_pp() / pup_unit_value(pause_benefit_end_mth())`, the cut of the monthly *BU-Rente* in euros (0.0 without the trigger, where the month is not before `first_len()` or where the value is not above 0). `bu_rente_pp(t)` in the paying contract is `max(0, bu_rente_mth_at(t) x dyn_factor(t) - cut)` from `duration_mth(t) >= pause_benefit_end_mth()`; the cut is a fixed amount and does not grow with the dynamics. The paid-up branch is unchanged. Claims incepted before the end of the pause keep their *BU-Rente*, later ones come into payment on the lowered one.

The reserve of the active lives rests on the *BU-Rente* before the cut (`res_month_terms` reads `rente_inception_pp_first`), so `res_life_values(s)` of the paying contract subtracts `pause_rente_cut_mth() x pup_unit_value(s)` from the first value from `s >= pause_benefit_end_mth()` on; in the month of the end the reserve of the active lives falls by exactly `pause_missed_pp()`. The other values of the tuple stay. No check cell is changed. Simplification: the premium of the pause months is taken as the paying contract's *Zahlbeitrag* of the month, also where the state would otherwise have had a different premium.

## The surplus on the reserve

BU gives the core's three surplus streams their bases by projection month (`docs/core.md`, "The surplus streams"): the interest surplus on the *Deckungskapital*, `res_tariff(t)` per policy in force; the risk surplus on the first-order risk premium of the active lives, `res_risk_prem_pp(t)` (the month's reserve premium less its savings part, the sum at risk of the onset times its probability less the reserve times the probability of death) times `pols_actv(t)` per policy; the cost surplus on the *Bruttobeitrag* instalment of the lives that pay, per policy. The rates are the core's, 0. The *Beitragsverrechnung* stays as it was, the share `beitragsverrechnung` of the premium, and receives no stream; every other use receives the total in `surplus_credit_pp(t)`, which no cash flow and no check reads: what a use buys is a later rule, except `bar` and `bonusrente`, which the next two sections settle.

### The surplus paid out under `bar`

The *Beitragsverrechnung* is one of several uses of the same surplus share. Where `surplus_use` is `bar` (the tuple `("bar", "bonusrente")` in `beitragsverrechnung()`), `beitragsverrechnung()` returns 1.0: the customer pays the full *Bruttobeitrag*, and `prem_inst_pp`, `prem_rebate_inst_pp` (zero), `pause_missed_pp` and `deferral_due_inst_pp` read the cell and calculate with it; `check_prem_split_resid` stays zero. The share that would have been netted off, `(1 - theta) x prem_charged_inst_pp(t)` with theta the column as stated on the point, is the cell `surplus_share_inst_pp(t)` (0.0 under `beitragsverrechnung`). `surplus_payout(t)` is that share times `pols_prem(t)` under `bar` and 0.0 under every other use; `net_cf(t)` subtracts it where it is not 0.0, and `check_net_cf_resid(t)` rebuilds `net_cf` with it. The values `ansammlung`, `fonds` and `schlussueberschuss` still calculate like the *Beitragsverrechnung*; `bonusrente` is the next section; on `beitragsverrechnung` nothing changes. No share arises in a premium-free month, because the instalment is 0.0 there. `surplus_credit_pp` and the streams of the core stay as they are. Simplest reading taken: the payout is the share of the contractual column, not the surplus streams of the core, and a mid-term change of use (`surplus_use_next`) is not read.

### The bonus rente (`bonusrente`)

Under `surplus_use` = `bonusrente` the customer pays the full *Bruttobeitrag*, as under `bar`: `beitragsverrechnung()` returns 1.0 there, so `prem_inst_pp` bills the whole instalment, `prem_rebate_inst_pp` is zero and `check_prem_split_resid` stays zero. The surplus that the *Beitragsverrechnung* would have netted off is not paid out in cash and is not a premium rebate; it raises the insured *BU-Rente* of a claim that begins. The cell `bonus_rente_share()` is 0.0 unless `surplus_use()` is `bonusrente`; then, with theta the column `beitragsverrechnung` as stated on the point, it is `(1 - theta) / theta`, and 0.0 where theta is not strictly between 0 and 1. `rente_inception_pp(t)` is `bu_rente_pp(t) x benefit_share() x (1 + bonus_rente_share())` under `bonusrente`, and the unchanged `bu_rente_pp(t) x benefit_share()` under every other use. The cohorts of `dis_cohorts`, `rente_pay_pp` and the seeded claim read it, so a claim that begins carries the bonus from its onset on. With theta 0,70 the bonus is 0,4286, so such a claim is paid 1,4286 times the insured *BU-Rente* of the policy; the bonus is not guaranteed before the onset. The first-order run (`rente_inception_pp_first`, `bu_rente_pp_first`), the *Bruttobeitrag* equivalence and the reserve of the active lives never read the bonus, so the premium and the reserve stay as they are; the bonus is not part of the *Deckungsrueckstellung* of the expectancy. `surplus_payout(t)` stays 0.0 under `bonusrente` (it is read under `bar` only), and `surplus_credit_pp` stays as the stream of the surplus, which no cash flow reads. Simplest reading taken: the bonus applies to the *BU-Rente* at the onset whatever its cause, including a claim seeded at the valuation date, and the bonus is not escalated separately from the *Leistungsdynamik*.

## The pending claim and the AU benefit

Phase B, block 47 (`docs/vorbau.md`; `docs/core.md`, "The status and the phases", "The reserve of a product with claim cohorts"). Two ledgers beside the active, the disabled and the run-off ledger; on every shipped point neither is read (`pending_len()` and `au_len()` 0), and every cell computes as before.

- **The pending claim.** With the *Prüfdauer* `claim_decision_m()` above 0, the item `claim_decision_m` (0) through the override of the core's hook, a claim that begins at the end of month t enters slot 1 of `pending_cohorts(t + 1)`, not the disabled ledger; its lives pay premium (`pols_prem`), are paid nothing and die at the disabled lives' rate of their duration (`pending_q`). At the end of the month in slot `claim_decision_m()` the survivors are decided (`pending_exits`): the *Annahmequote* `claim_accept_share()`, the item `claim_accept_share` (1.0), enters the disabled ledger at the next duration with its *BU-Rente* (`pending_accepted`), the rest returns to the active lives (`pending_declined`). In the next month the accepted are paid the *BU-Renten* of the months of the assessment past the *Karenzzeit* (`pending_paid`), in `claims_bu_rente` (`pending_back_pay`), and refunded the premiums paid in them, in `prem_refund` (`pending_refund`). A `claim_pending` point is seeded at slot `pending_seed_slot()`, `claim_pending_m_init() + 1`, its onset taken at its report, its back pay counting the months before the valuation date at their amounts and its refund the premiums from the valuation date on; it is decided at the end of the month in which its slot reaches the *Prüfdauer*, at the end of the valuation month where that is 0. `pols_pending` counts the ledger; `check_states` and `check_dis_roll_fwd` (`pols_dis_in`) count it.
- **The AU benefit.** A life in the AU state, `au_cohorts(t)` with `au_len()` = `au_m_max()` slots, is paid the insured *BU-Rente* at the onset of the *Arbeitsunfähigkeit*, frozen, in advance in every month (`claims_au`, the claim kind `AU`), at most `au_m_max()` months; it pays no premium and dies at the active lives' rate. At the end of a month (`au_exits`) its survivors go into the disabled ledger at the rate of the item `au_bu_rate`, at the duration of their months in the AU state, so that these months count on the *Karenzzeit* (`au_to_bu`); the rest recover at `au_recov_rate`, and those that stay after the last month return to the active lives (`au_returns`). Active lives enter it at `au_inc_rate`; the three items are 0.0. An `au_claim` point is seeded at slot `au_seed_slot()`, `au_m_used_init() + 1`; one without an AU benefit or with every month used raises.
- **The reserve.** `res_claim(t)` adds `res_pending_value(t)` and `res_au_value(t)`: the value of the state the lives go into, in the month of the transition, on the first-order death rates and the interest of the reserve (`docs/core.md`).

**How a rule uses it.** A *Prüfdauer*, a quota or a rate of the AU state is a value of its item in `param_tariff_type.csv`, one per tariff or generation a row of `param_keyed.csv`; a quota by duration or cause acts in `pending_exits(t)`, a back pay of another measure in `pending_paid(t)`, another AU amount in `au_cohorts(t)` at its onset.

**What stays open.** Neither state enters the first-order run, so the *Bruttobeitrag* and the reserve of an active life know neither; the *Zinszusatzreserve* of the lives in claim does not hold them; a claim that becomes disabled out of the AU state is not assessed again; a death in the assessment pays no back pay; the premiums of a seeded pending claim before the valuation date are not refunded; `au_m_used_init` acts on an `au_claim` point alone, not on a later AU benefit of an active point; no claims-handling cost falls on the two states beside the assessment at the onset.
