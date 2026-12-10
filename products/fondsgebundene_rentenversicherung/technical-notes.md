# Technical Notes

**Status:** Draft, 2026-08-29; citations re-verified against the primary documents 2026-08-30.

**Scope note.** These notes specify a reference liability cash-flow projection model — model name
**`FRV_DE_S`**, **monthly** grid — for the standardized composite German *fondsgebundene
Rentenversicherung* defined in `product-spec.md` (same directory). This is not any single
insurer's product. [S#]/[R#] tags refer to the source list in `sources.md` (numbering carried
from `_research/fondsgebundene_rentenversicherung.md`; frozen); [REG-R#] tags refer to the
cross-product reference library `references/regulatory-and-actuarial-references.md` (its own
R-numbering). **[std]** marks a standardization introduced for the reference implementation;
[unverified] marks a claim no retrieved document or search result confirmed. Parameter values are
identical to those in `product-spec.md`. Cells names, model-point columns and CSV headers are
English `lower_snake_case`; German terms of art keep their German form in prose, and three of
them — *Rentenfaktor*, *Beitragssumme*, *Stornoabzug* — keep it in the cells names too, because
each names a quantity with a statutory definition and no English equivalent that would not
mislead.

**The retrieval condition, once, because it governs every number below.** delib was **drafted**
with all HTTP egress blocked and this product's search budget already spent, so nothing cited here
was retrieved and the first draft rested on the authoring model's own knowledge of German practice,
disciplined by [std] and [unverified]. The citations have since been **re-verified against the
primary documents**: **eighteen of the forty-four entries in `sources.md` now say `Retrieved: yes`**
— one carrier's complete *Bedingungswerk* and its *Basisinformationsblätter* [S2] [S15] and the
statutory core in canonical text among them — two say `partly`, and twenty-four still say `no`,
most of those because no address for the document was ever established. Treat a claim as sound
where its entry says `Retrieved: yes`, and as a pointer rather than a certificate — an instrument
named, not one anybody checked — where it does not. The **mechanics** are common ground in German
practice and several are now read in a real wording. The **levels** are almost entirely **[std]**:
no lapse rate was established anywhere, and outside the one carrier that could be read not one
charge rate and not one *Rentenfaktor* was established at any carrier.

---

## Model scope and conventions

- **Purpose.** Project **gross best-estimate liability cash flows, undiscounted**, on a monthly
  grid, for a single-policy model point on an expected (probability-weighted) basis. Discounting,
  the *Deckungsrückstellung*, Solvency II technical provisions and capital are out of scope and
  are referenced, never computed (see *Valuation and reserve pointers*).
- **`net_cf` is the non-unit stream, and that is the single most important convention here.**
  Every benefit this contract pays before *Rentenbeginn* — the death benefit up to the fund, the
  *Rückkaufswert*, the *Teilentnahme*, the capital released at *Rentenbeginn* — is funded by
  cancelling the policyholder's own units, so a gross presentation would count the same money
  twice. `net_cf(t)` is therefore **charges collected, plus the fund companies' refunds, less
  insurer expenses, less commission, less the death strain**. `expenses` **excludes** commission, which is published as its own
  `commissions` cells and column — the delib convention, stated the same way on `KLV_DE_S`,
  `Basis_DE_S`, `Riester_DE_S` and `RLV_DE_S`, and the opposite of the frlib chassis. The
  gross flows are still published — `premiums`, `prem_to_av`, `claims_death`,
  `claims_lapse`, `claims_maturity`, `withdrawals` and `av_releases` are all `result_cf()`
  columns — and `check_benefit_funding()` asserts that they net exactly. This is the same
  decomposition `frlib/products/assurance_vie_uc` uses for a French *unités de compte* contract;
  what is German about it is that the *Anlagestock* rule makes the unit assets and the unit
  liability move together by law [R15] [REG-R7], so the model has **no investment-mismatch term**.
- **Projection frequency.** Monthly. Sourced in substance rather than chosen: the dominant premium
  frequency is monthly, the *Risikobeitrag* and the *kapitalbezogenen Verwaltungskosten* are
  levied monthly by unit cancellation, and the *Abschluss- und Vertriebskosten* instalment runs
  for exactly **60 months** [R1] [REG-R28]. An annual grid cannot place the month-60 cliff.
- **Projection horizon.** The ***Aufschubzeit* only.** `proj_len() = 12 × (ret_age −
  issue_age)` is the **number of policy months** from inception and so the frame's **exclusive
  end**; the last projected month is `t = proj_len() − 1`, the month in which *Rentenbeginn*
  falls. At the end of it the units are cancelled, the *Fondsguthaben* is converted at the
  *Rentenfaktor* and the contract leaves this model. The payout phase — the *Überschussrente*, the
  *Rentengarantiezeit*, the *Rentenbezugskosten* — belongs to `products/sofortrente/`, except the
  annual rise of the annuity under `surplus_use_payout` `rentenzuwachs` ("The surplus of the annuity
  in payment").
- **The frame is 0-based in policy months counted from inception, and an in-force model point
  opens partway through it.** `t` is the policy month index from the contract's own inception with
  **`t = 0` the inception month**, so `t = 60` means the same thing on every model point: the
  first month after the acquisition-charge instalment ends. Period `t` runs from time `t` to time
  `t + 1`. The frame is `range(t_start(), proj_len())` — `t = t_start() … proj_len() − 1` —
  with `t_start() = duration_m_init`, which is `0` for new business and `96` for the in-force
  cell; `duration_m_init` is an elapsed count and is already 0-based, so it **is** the first
  projected index. That is what lets a single `charge_acq_pp(t)` rule serve both without a
  duration offset, and it is why the library's conventions suite asserts frame **contiguity** and
  the last index rather than the first. **The contractual policy year is the 1-based label
  `policy_year(t) = t // 12 + 1`**, derived from `t` and never indexed by; it is what the annual
  input tables are keyed on.
- **Timing conventions [std].** Premium in advance at the start of the month; units bought at the
  *Anteilspreis* at the start of the month; the month's investment return then accrues; the
  fund-based charges, the *Stückkosten*, any *Teilentnahme* and the *Risikobeitrag* are taken at
  the end of the month at the closing *Anteilspreis*; decrements act at the end of the month,
  deaths before lapses. The *Bewertungsstichtag* lag a real contract carries — how many dealing
  days after receipt units are bought — disappears on a monthly grid and is not modelled.
- **The net amount at risk is observed once a month, before the risk charge that prices it.** The
  death benefit is therefore the floor **as observed before that month's *Risikobeitrag***, so the
  insurer's non-unit cost per death is **exactly the *riskiertes Kapital*** and nothing else. That
  half-month discretization is **[std]** and is the same one `UC_FR_S` makes for the French
  *garantie plancher*.
- **Age basis.** Age last birthday at inception, stepping at each policy anniversary:
  `policy_year(t) = t // 12 + 1`, `age(t) = issue_age + policy_year(t) − 1 = issue_age + t // 12`.
  **At `t = proj_len() − 1` the attained age is `ret_age − 1`**, because the annuity begins at
  the **end** of that month. The *Rentenfaktor* is read at `ret_age`, not at
  `age(proj_len() − 1)`, and getting that wrong is a listed pitfall.
- **One fund.** The composite carries a single composite fund; with a deterministic return a
  multi-fund split is arithmetically identical to one fund at the weighted return. *Fondswechsel*
  and *Ablaufmanagement* are therefore represented as changes to the assumed return, not as
  reallocations, and the model cannot show dispersion between funds. The two funds `fonds_a` and
  `fonds_b` of `fund_table.csv` carry their own return and TER; a contract holds one of them
  alone or, under the allocations `mix_a` (70 % `fonds_a`, 30 % `fonds_b`) and `mix_b`
  (30 % / 70 %), both.
- **Currency and precision.** EUR throughout. Unit counts are carried at full precision and
  reported to six decimals, money to the cent **[std]**. `pols_if` to six decimals.
- **Out of scope, and said so rather than left to be discovered.** No *Überschussbeteiligung*
  credit (the omission understates the projected *Fondsguthaben*); no hybrid or guarantee
  mechanism of any kind; no *Widerruf* window; no stochastic asset model, so nothing here may be
  compared with a PRIIPs performance scenario [R8] [R9] [REG-R32]; no tax computation — the tax
  rules enter only through the lapse shape; and no payout-phase machinery beyond the annuity the
  *Rentenfaktor* buys.

---

## Model point attributes

Columns of `model_point_table.csv`, indexed by `point_id`. The last column names the model points
that exercise the attribute non-trivially, so a reader can find the row that tests it.

| Attribute | Type | Meaning | Exercised by |
|---|---|---|---|
| `point_id` | int | index; **model point 1 is the worked example's anchor cell** | all |
| `policy_id` | str | label, e.g. `DE-FRV-0001` | all |
| `sex` | enum {M, F} | **the best-estimate death rate only.** German tariffs are unisex for contracts from 21 December 2012 [REG-R34], so this must not enter pricing: the *Risikobeitrag* is priced on the unisex blend of the death table, and only the projection's own decrement reads the table on the policy's sex | 1, 4, 9 |
| `issue_age` | int (ALB) | age at inception | all |
| `duration_m_init` | int | policy months already elapsed at the valuation date; 0 for new business. An **elapsed count**, already 0-based, so it is `t_start()` itself | 6 |
| `pols_if_init` | float | policies the model point represents | all |
| `ret_age` | int | age at *Rentenbeginn*; fixes `proj_len()` and the *Rentenfaktor* row | 13 (70), all others 67 |
| `prem_form` | enum {`regular`, `single`} | recurring or single premium | 2 (`single`) |
| `prem_charged_inst_level_pp` | EUR | the **instalment the policy states**, or the *Einmalbeitrag*. Already contains whatever *Ratenzahlungszuschlag* the tariff applied | all |
| `prem_freq` | enum {annual, half_yearly, quarterly, monthly}, a key of `prem_freq_table.csv` | payment frequency; `prem_cycle = 12 // instalments` months between premiums | 3 (quarterly), 4 (half_yearly), 5 (annual) |
| `prem_term_m` | int | premium payment term in **months**; 0 for `single`. The model counts it in whole years, `prem_term_y = prem_term_m // 12`; a term that is no whole number of years is rounded down | 12 (24, 2 years against a 12-year deferment) |
| `dyn_rate` | float | *Beitragsdynamik*, annual premium increase at each anniversary; 0 = off | 10 (3 %) |
| `pup_m` | int | first policy month in which the contract is *beitragsfrei*, counted **from 1**; 0 = never. The model counts on the 0-based frame through the core's `event_t`, `t = pup_m − 1`; policy month 1 is paid-up from inception | 7 (121, `t = 120`) |
| `death_benefit_form` | enum {`account`, `premium_refund`, `pct_account`, `sum`} | *Todesfallleistung* shape: the *Fondsguthaben* itself, the *Beitragsrückgewähr*, a multiple of the *Fondsguthaben*, a fixed sum | 2, 13 (`account`); 4, 12 (`pct_account`); 7 (`sum`); rest `premium_refund` |
| `db_pct` | float | multiple of the fund used by `pct_account` | 4, 12 (1.10) |
| `sum_assured` | EUR | *garantierte Mindesttodesfallleistung* used by the form `sum` | 7 (40,000) |
| `cost_group` | str | key into `charge_table.csv` | 5 (`std_high`), 11 (`std_netto`), 13 (`std_low`) |
| `scenario_id` | str | key into `fund_scenario_table.csv` | 7 (`zero`), 11 (`etf`), 12 (`stress`) |
| `rentenfaktor_id` | str | key into `rentenfaktor_table.csv` | 13 (`rich_current`) |
| `unit_price_init` | EUR | *Anteilspreis* at the projection's opening, i.e. `unit_price_open(t_start())` | 6 (118.40); 100.00 elsewhere |
| `fund_units_init` | float | units held at the projection's opening | 6 (190.0); 0 elsewhere |
| `prem_cum_pp_init` | EUR | premiums paid before the valuation date — the *Beitragsrückgewähr* base | 6 (24,000.00) |
| `topup_m` | int | policy month of a *Zuzahlung*, counted **from 1**; 0 = none. The model counts on the 0-based frame through the core's `event_t`, `t = topup_m − 1`; policy month 1 falls in the first month of new business | 9 (121, `t = 120`) |
| `topup_amount` | EUR | the *Zuzahlung* | 9 (20,000.00) |
| `wd_m` | int | policy month of a *Teilentnahme*, counted **from 1**; 0 = none. The model counts on the 0-based frame through the core's `event_t`, `t = wd_m − 1`; policy month 1 falls in the first month of new business | 9 (241, `t = 240`) |
| `wd_amount` | EUR | the *Teilentnahme* | 9 (15,000.00) |
| `glide_rule_id` | str | key into `glide_rule_table.csv`, the rule of the *Ablaufmanagement*: `none`, or `standard` for the return glide the model computes | 8 (`standard`) |
| `kapitalwahl` | bool | *Kapitalwahlrecht* elected at *Rentenbeginn* — a **reporting** split, since both routes release the same *Fondsguthaben* from this model | 13 |
| `tariff_id` | enum {fonds_rein, hybrid_statisch, hybrid_dynamisch, hybrid_2topf, garantiefonds, variable_annuity, index, tranche, fonds_kapital} | The tariff within the product class. Neutral value `fonds_rein` on every point | none |
| `tariff_generation` | enum {1942, 1967, 1987, 1994, 2000, 2002, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2012, 2013, 2014, 2015, 2017, 2018, 2022, 2025} | The tariff generation, a feature of its own and not derived from the year of issue by the model; no formula reads it. Neutral value `2025` of the schema. On the shipped points it is the generation of `generation_table.csv` whose window of issue years holds the point's `issue_year` (decision of the owner, 2026-11-27, "The tariff generations" below): `2025` on every other point, `2015` on points 6 and 19 (issue 2019); a schema point carries it from the point it descends from | none |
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
| `slice_kind` | enum {stamm, dynamik, zuzahlung, nachversicherung, beitragserhoehung, uebertragung, versorgungsausgleich, zulage, verlaengerung, verrentung, entnahme_ausgleich, auffuellung, bonus} | What gave rise to the slice. Neutral value `stamm` on every point | `stamm_factor()`, through `is_stamm_slice()` (the issue and the maintenance expense, section "Expenses and commission") |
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
| `occupation_class` | enum {standard, BG1, BG2, BG3, BG4, BG5} | Key of the occupation class. Neutral value `standard` on every point | none |
| `policy_term_m` | int ≥ 0 | The policy term in months; 0 where the class has none. Neutral value `0` on every point | none |
| `prem_gross_level_pp` | number ≥ 0 | The agreed level premium of a year per policy. Neutral value `0.0` on every point | none |
| `prem_current_pp` | number ≥ 0 | The premium of a year as currently paid; 0 for the premium the model derives. Neutral value `0.0` on every point | none |
| `prem_employer_share` | number, 0 to 1 | The share of the premiums the employer has financed. Neutral value `0.0` on every point | none |
| `premium_pattern_id` | enum {level, steigend_a, fallend_a} | Key of the premium pattern over the term. Neutral value `level` on every point | none |
| `rechnungszins` | number ≥ 0 | The technical interest rate of the contract. Neutral value `0.0` on every point | none |
| `int_step_id` | enum {none, treppe_a, treppe_b} | Key of a stepped technical interest rate. Neutral value `none` on every point | none |
| `payout_plan_id` | enum {none, plan_a, plan_b} | Key of a plan of part payments by date and share. Neutral value `none` on every point | none |
| `benefit_schedule_id` | enum {konstant, linear_fallend, annuitaet_fallend_3pct} | Key of the schedule of the sum insured over the term. Neutral value `konstant` on every point | none |
| `benefit_scale_id` | enum {none, all_or_nothing, delib_std, bahr} | Key of the scale that gives the share of the benefit by degree. Neutral value `none` on every point | none |
| `risk_rider_sum` | number ≥ 0 | The sum insured of a term rider. Neutral value `0.0` on every point | none |
| `rating_factor` | number ≥ 0 | Multiplier of the risk premium for a substandard risk; 1 at standard rates. Neutral value `1.0` on every point | none |
| `rating_add_permille` | number ≥ 0 | Additive extra mortality in per mille of the sum: added to the annual death rate of both bases after every other factor, capped at 1, in the *Aufschubzeit* only (`rating_add_pp()`, the section "The additive rating"). Neutral value `0.0` on every point | 17 (2.5) |
| `rating_age_shift` | int | Age shift in years for a substandard risk. Neutral value `0` on every point | none |
| `rating_end_m` | int ≥ 0 | Last policy month with the rating; 0 for never ending. Neutral value `0` on every point | none |
| `rating_kind` | enum {none, medical, occupation, both, unknown} | The reason for the rating. Neutral value `none` on every point | none |
| `accident_rider_sum` | number ≥ 0 | The sum insured of an accidental death rider. Neutral value `0.0` on every point | none |
| `di_waiver` | int, 0 to 1 | 1 where a waiver of premium on disability is insured, 0 otherwise. Neutral value `0` on every point | none |
| `di_rider_annuity` | number ≥ 0 | The annual annuity of a disability rider. Neutral value `0.0` on every point | none |
| `ci_share` | number, 0 to 1 | The share of the sum paid early on a critical illness. Neutral value `0.0` on every point | none |
| `care_rider_annuity` | number ≥ 0 | The annual annuity of a long-term care rider. Neutral value `0.0` on every point | none |
| `survivor_rider_annuity` | number ≥ 0 | The annual annuity of a survivors' rider. Neutral value `0.0` on every point | none |
| `surplus_use` | enum {fonds, beitragsverrechnung, kostenminderung, schlussueberschuss} | How the surplus is used before a benefit phase. Neutral value `fonds` on every point | none |
| `surplus_use_next` | enum {fonds, beitragsverrechnung, kostenminderung, schlussueberschuss}, or `-` for empty | The use of surplus from the switch month on. Neutral value `-` on every point | none |
| `surplus_switch_m` | int ≥ 0 | Policy month from which the use of surplus changes; 0 for never. Neutral value `0` on every point | none |
| `surplus_use_payout` | enum {none, rentenzuwachs, bonusrente, bonusrente_steigend} | How the surplus is used while a benefit is paid. Neutral value `none` on every point | none |
| `av_sur_pp_init` | number ≥ 0 | The accumulated surplus balance per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_si_init` | number ≥ 0 | The bonus sum already allotted at the valuation date. Neutral value `0.0` on every point | none |
| `term_bonus_pp_init` | number ≥ 0 | The terminal bonus entitlement per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_res_pp_init` | number ≥ 0 | The reserve of the bonus per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_annuity_pp_init` | number ≥ 0 | The annual bonus annuity already allotted to a deferred annuity. Neutral value `0.0` on every point | none |
| `risk_bonus_pct` | number ≥ 0 | The bonus on the risk benefit in per cent. Neutral value `0.0` on every point | none |
| `bwr_key_init` | number ≥ 0 | The key by which valuation reserves are allotted, at the valuation date. Neutral value `0.0` on every point | none |
| `sockel_pp_init` | number ≥ 0 | The base amount of the participation in the valuation reserves per policy at the valuation date, set against the allotment. Neutral value `0.0` on every point | none |
| `prem_status` | enum {paying, complete, paid_up, deferred, paused, arrears, waiver} | The premium side of the contract's status, read by the core's `prem_status_mth`, the state of a month, which `prem_charged_inst_pp` asks (`docs/core.md`, "The status and the phases"). Here `paying`, and `complete` on the point with `prem_form = single` | all, derived |
| `claim_status` | enum {none, call_phase, glide, annuity} | The benefit side of the contract's status, the phases included. Neutral value `none` on every point | none |
| `av_pp_init` | number ≥ 0 | The account value or reserve per policy at the valuation date. Neutral value `0.0` on every point | none |
| `res_tariff_pp_init` | number | The reserve on the tariff basis per policy at the valuation date; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `res_claim_pp_init` | number ≥ 0 | The reserve of a benefit in payment per policy; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `topup_cum_pp_init` | number ≥ 0 | The top-ups paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `prem_rider_cum_pp_init` | number ≥ 0 | The rider premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `wd_cum_pp_init` | number ≥ 0 | The withdrawals taken per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_si_init` | number ≥ 0 | The paid-up sum insured at the valuation date. Neutral value `0.0` on every point | none |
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
| `manual_adj_pp_init` | number | A manual adjustment of the opening value per policy. Neutral value `0.0` on every point | none |
| `bfz_share` | number, 0 to 1 | The share of the contract made paid-up. Neutral value `1.0` on every point | none |
| `reinstate_m` | int ≥ 0 | Policy month of the reinstatement; 0 for never. Neutral value `0` on every point | none |
| `dyn_end_m` | int ≥ 0 | Last policy month with indexation, counted from 1; 0 for never ending. Read by `dyn_steps(y)`: the last increase is the one of policy year `(dyn_end_m − 1) div 12`, the section "The *Beitragsverrechnung*". Neutral value `0` on every point | none |
| `dyn_form` | enum {premium, benefit} | Whether the indexation is set on the premium or on the benefit. Neutral value `premium` on every point | none |
| `dyn_step_form` | enum {annual, triennial} | The rhythm of the indexation steps. Neutral value `annual` on every point | none |
| `topup_effect` | enum {term, benefit, fund, new_slice, prem_buyout, guarantee_new_basis, guarantee_unchanged} | What the top-up raises or changes. Neutral value `benefit` on every point | none |
| `nv_m` | int ≥ 0 | Policy month of the guaranteed insurability increase; 0 for never. Neutral value `0` on every point | none |
| `nv_sum` | number ≥ 0 | The sum or annual annuity of the increase. Neutral value `0.0` on every point | none |
| `nv_end_age` | int ≥ 0 | Age at which the guaranteed insurability ends. Neutral value `0` on every point | none |
| `call_from_m` | int ≥ 0 | Policy month from which the benefit may be called; 0 for never. Neutral value `0` on every point | none |
| `extend_term_m` | int ≥ 0 | Months by which the deferment, and so *Rentenbeginn*, is extended; the premium stays at `prem_term_m`. Neutral value `0` on every point | 20 (60 months) |
| `extend_m` | int ≥ 0 | Policy month from which the extension holds; 0 for never. The extension acts where it lies before the agreed *Rentenbeginn* (`payout_start_mth()`, the section "The agreed extension of the deferment"). Neutral value `0` on every point | 20 |
| `annuitize_share` | number, 0 to 1 | The share of the capital taken as an annuity. Here 0 where `kapitalwahl` is set, 1 otherwise | all, derived |
| `change_m` | int ≥ 0 | Policy month of an agreed change of the contract; 0 for never. Neutral value `0` on every point | none |
| `prem_freq_next` | enum {annual, half_yearly, quarterly, monthly}, or `-` for empty | The premium payment frequency from the change month on. Neutral value `-` on every point | none |
| `prem_adj_m` | int ≥ 0 | Policy month of a premium adjustment; 0 for never. Neutral value `0` on every point | none |
| `prem_adj_factor` | number > 0 | The factor of the premium adjustment. Neutral value `1.0` on every point | none |
| `transfer_in_m` | int ≥ 0 | Policy month of a transfer in from another provider; 0 for never. Neutral value `0` on every point | none |
| `transfer_in_amount` | number ≥ 0 | The amount transferred in. Neutral value `0.0` on every point | none |
| `transfer_out_m` | int ≥ 0 | Policy month of a transfer out to another provider; 0 for never. Neutral value `0` on every point | none |
| `transfer_allowed` | int, 0 to 1 | 1 where a transfer to another provider is allowed, 0 otherwise. Neutral value `1` on every point | none |
| `va_m` | int ≥ 0 | Policy month of a pension-rights split on divorce; 0 for never. Neutral value `0` on every point | none |
| `va_share` | number, 0 to 1 | The share split off. Neutral value `0.0` on every point | none |
| `va_origin` | int, 0 to 1 | 1 where the contract arose from a pension-rights split, 0 otherwise. Neutral value `0` on every point | none |
| `collective_exit_m` | int ≥ 0 | Policy month in which the contract leaves its group agreement; 0 for never. Neutral value `0` on every point | none |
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
| `annuity_guar_pp` | number ≥ 0 | The guaranteed annual annuity at the agreed start; 0 for the annuity from the factor. Neutral value `0.0` on every point; read by no formula, and not the result column of the same label, whose cell is `annuity_rf_guar_pp(t)` | none |
| `guarantee_period_m` | int ≥ 0 | The guarantee period of the annuity in months. Neutral value `120` on every point | none |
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
| `surplus_units_init` | number ≥ 0 | The part of the fund units that stems from surplus. Neutral value `0.0` on every point | none |
| `fund_id` | enum {composite, fonds_a, fonds_b} | Key of the fund. Neutral value `composite` on every point | none |
| `fund_alloc_id` | enum {single, mix_a, mix_b} | Key of the allocation of the premium to funds. Neutral value `single` on every point | none |
| `fund_alloc_next_id` | enum {single, mix_a, mix_b}, or `-` for empty | The allocation from the switch month on. Neutral value `-` on every point | `fund_alloc_next_id()`, with `fund_switch_m` and `fund_switch_scope` the trigger of the fund switch |
| `fund_switch_m` | int ≥ 0 | Policy month of the fund switch; 0 for never. Neutral value `0` on every point | `fund_switch_m()` |
| `rebalancing` | int, 0 to 1 | 1 where the funds are rebalanced to the allocation on every policy anniversary, 0 otherwise. Neutral value `0` on every point | `rebalancing()`, read by `is_rebalance_mth(t)` with more than one fund |
| `units_guard_init` | number ≥ 0 | The units of the guarantee fund per policy at the valuation date. Neutral value `0.0` on every point | none |
| `unit_price_guard_init` | number > 0 | The price of a unit of the guarantee fund at the valuation date. Neutral value `100.0` on every point | none |
| `guar_level` | number, 0 to 1 | The guaranteed share of the premiums. Neutral value `0.0` on every point | none |
| `guarantee_base` | enum {gross, savings} | Whether the guarantee refers to the gross premiums or to the savings part. Neutral value `gross` on every point | none |
| `guarantee_scope` | enum {maturity, surrender, call_phase} | When the guarantee holds. Neutral value `maturity` on every point | none |
| `guar_capital_pp` | number ≥ 0 | The guaranteed capital per policy; 0 for the capital from the guarantee level. Neutral value `0.0` on every point | none |
| `lockin_pp_init` | number ≥ 0 | The gains locked in per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `lockin_rule` | enum {none, annual, monthly, plan} | The rule by which gains are locked in. Neutral value `none` on every point | none |
| `fund_switches_used_init` | int ≥ 0 | The number of free fund switches used in the running year at the valuation date. Neutral value `0` on every point | none |
| `guarantee_fee_ann` | number ≥ 0 | The fee of the guarantee as a rate of the account value of a year. A twelfth of it is taken from the *Fondsguthaben* each month of the *Aufschubzeit*, with the fund-based administration charge (`guarantee_fee_pp`). Neutral value `0.0` on every point | none |
| `annuity_phase_form` | enum {conventional, fund_linked} | Whether the annuity phase is conventional or fund-linked. Neutral value `conventional` on every point | none |
| `subsidy_pp_ann` | number ≥ 0 | The allowance of a year paid into a contract of the Riester layer, per policy. Neutral value `0.0` on every point | none |
| `index_choice` | enum {none, index, interest} | The choice between the participation in an index and the secure interest; none for a tariff without an index. Neutral value `none` on every point | none |
| `index_cap` | number ≥ 0 | The cap of the index participation; 0 for not used. Neutral value `0.0` on every point | none |
| `fund_switch_scope` | enum {premium, capital, both} | What the agreed fund switch at `fund_switch_m` acts on: `premium`, the allocation of future premiums changes to `fund_alloc_next_id`; `capital`, the existing *Fondsguthaben* is reallocated to it; `both`, the two at the same date. Of meaning only with `fund_switch_m` above 0 and `fund_alloc_next_id` not empty. Read by the cell `fund_switch_scope()`, which `fund_share_mth(t, fund)` reads (see "Fund switch"). Neutral value `premium` on every point (decision of the owner, 2026-12-08) | none |

The rows after the tariff's own columns are the common columns of the schema of the model points (`docs/vorbau.md`; `docs/core.md`, "The schema of the model points"): each of the ten model point tables carries them, the core checks every value against the schema when the table is read, and no formula reads them yet. A row gives the allowed range and the neutral value every shipped point carries, or how the value is derived for the point. The tariff's own columns above them are described in the same form in `schema_columns.csv` of this folder, and the table carries exactly the columns the two descriptions name. The six rows before the last are the columns of the class that the schema build added beside the tariff's own: each stands at the end of `model_point_table.csv` with its neutral value on every point, is described in `schema_columns.csv` of this folder, is checked on reading and is read by no formula yet. The last row, `fund_switch_scope`, is a column of the class added in phase B (decision of the owner, 2026-12-08) in the same form, at the very end of the table; its read cell `fund_switch_scope()` gives it as text and refuses a value outside its list, and no formula reads the cell yet. `prem_term_y`, where these notes name it, is no column: it is the cell that gives the column `prem_term_m` in the whole years the formulas count in; `pup_month`, where these notes name it, is the month of the frame of `pup_m`, the core's `event_t(pup_m)` (their rows above).

Two columns are assumptions in disguise and are tagged where they are used rather than in the
file, because `model_point_table.csv` is the library's one provenance-exempt input: `sum_assured`
and `db_pct` are **[std]** levels chosen to exercise the two death-benefit shapes with a positive
net amount at risk, and `dyn_rate` is **[std]** at 3 % because no carrier's dynamic step was
established.

**The thirteen model points of the tariff.** 1 anchor (new business, monthly, *Beitragsrückgewähr*); 2 single
premium with a fund-only death benefit, so `charge_risk` is structurally zero; 3 quarterly;
4 half-yearly with a 110 % death benefit; 5 annual on the top-of-range charge tariff, which is
also the only point with a non-zero *Stornoabzug*; 6 in-force at duration 96, past the
acquisition window; 7 *beitragsfrei* from `t = 120` with a fixed *Mindesttodesfallleistung* on a
zero-return fund — the decay case; 8 *Ablaufmanagement*; 9 *Zuzahlung* and *Teilentnahme*;
10 *Beitragsdynamik*; 11 *Nettotarif* on an ETF fund; 12 a two-year premium term inside a
twelve-year deferment on the stress path, which is the acquisition-spread boundary; 13 a
*Rentenbeginn* at 70 with a current *Rentenfaktor* above the guaranteed one, so the `max()` bites.

**The points of the schema build.** Points 14 to 23 were added by the schema build (`docs/vorbau.md`, stage A5). Each descends from one of the points 1 to 10: it carries that point's value in every column a formula reads, a `policy_id` of its own, and values that are not neutral in the new columns of one group of the schema of the model points (`docs/core.md`, "The schema of the model points"), columns the core checks and no formula reads. Its computation is therefore still that of the point it descends from; the computation behind the columns is not built, with one exception: point 23 carries `guarantee_fee_ann` = `0.005` (0.50 % a year), and the *Garantiegebühr* of the fund section is taken on it, so its fund and its cash flow differ from point 10's. The values are settings of the build, each chosen within its column's range alone: they need not fit one another or the tariff, and the commit that first computes a column has to set the point right. The table names, per point, the point it descends from, the group and the columns set.

| # | Descends from | Group of the schema | Columns set, each with a value that is not neutral |
|---|---|---|---|
| 14 | 1 | keys (`tariff_generation` is `2025`, the generation of its *Beginnjahr* 2027 as on point 1; it carried `2017` until 2026-11-27) | `policy_id` = `DE-FRV-0014`, `tariff_id` = `hybrid_statisch`, `tariff_tier` = `kollektiv`, `tariff_line` = `komfort`, `layer` = `direct`, `pension_commitment` = `bolz`, `net_tariff` = `1`, `sales_channel` = `makler`, `collective_id` = `rahmen_a`, `surplus_group` = `gruppe_a`, `special_terms_id` = `sonder_a`, `benefit_exclusion_id` = `ausschluss_a` |
| 15 | 2 | contract and slices | `policy_id` = `DE-FRV-0015`, `contract_id` = `DE-FRV-0002`, `slice_no` = `2`, `slice_kind` = `dynamik`, `increment_basis` = `current`, `host_policy_id` = `DE-FRV-0002`, `coinsurance_share` = `0.5` |
| 16 | 3 | persons, ages and dates | `policy_id` = `DE-FRV-0016`, `issue_month` = `7`, `birth_year` = `1996`, `birth_month` = `9`, `main_due_month` = `7`, `contract_date_offset_m` = `6`, `tax_start_year` = `2026`, `smoker` = `N`, `lives` = `2`, `issue_age2` = `40`, `birth_year2` = `1985`, `birth_month2` = `3`, `sex2` = `F`, `smoker2` = `N`, `joint_form` = `last`, `life2_alive_init` = `0`, `occupation_class` = `BG2` |
| 17 | 4 | benefit and premium | `policy_id` = `DE-FRV-0017`, `policy_term_m` = `240`, `prem_gross_level_pp` = `1200.0`, `prem_current_pp` = `1260.0`, `prem_employer_share` = `0.5`, `premium_pattern_id` = `steigend_a`, `rechnungszins` = `0.0100` (the rate of its generation `2025`; `0.0125` until 2026-11-27, above that rate, decision of the owner), `int_step_id` = `treppe_a`, `payout_plan_id` = `plan_a`, `benefit_schedule_id` = `linear_fallend`, `benefit_scale_id` = `delib_std`, `risk_rider_sum` = `10000.0`, `rating_factor` = `1.25`, `rating_add_permille` = `2.5`, `rating_age_shift` = `3`, `rating_end_m` = `60`, `rating_kind` = `medical`, `accident_rider_sum` = `20000.0`, `di_waiver` = `1`, `di_rider_annuity` = `6000.0`, `ci_share` = `0.5`, `care_rider_annuity` = `3000.0`, `survivor_rider_annuity` = `2400.0` |
| 18 | 5 | surplus | `policy_id` = `DE-FRV-0018`, `surplus_use` = `beitragsverrechnung`, `surplus_use_next` = `fonds`, `surplus_switch_m` = `61`, `surplus_use_payout` = `rentenzuwachs`, `av_sur_pp_init` = `350.0`, `bonus_si_init` = `800.0`, `term_bonus_pp_init` = `120.0`, `bonus_res_pp_init` = `400.0`, `bonus_annuity_pp_init` = `60.0`, `risk_bonus_pct` = `0.25`, `bwr_key_init` = `150.0`, `sockel_pp_init` = `200.0` |
| 19 | 6 | status and in-force values | `policy_id` = `DE-FRV-0019`, `claim_status` = `call_phase`, `av_pp_init` = `5000.0`, `res_tariff_pp_init` = `4200.0`, `res_claim_pp_init` = `900.0`, `topup_cum_pp_init` = `1000.0`, `prem_rider_cum_pp_init` = `300.0`, `wd_cum_pp_init` = `500.0`, `paid_up_si_init` = `15000.0`, `paid_up_annuity_pp_init` = `480.0`, `paid_up_m_init` = `12`, `reinstate_count_init` = `1`, `arrears_pp_init` = `100.0`, `deferred_prem_pp_init` = `200.0`, `deferral_m_left` = `6`, `deferral_interest` = `1`, `deferral_instalments_left` = `12`, `pause_m_left` = `3`, `pause_m_used_init` = `6`, `pause_effect` = `term`, `loan_pp_init` = `2000.0`, `loan_rate` = `0.04`, `prem_deposit_pp_init` = `1500.0`, `admin_res_pp_init` = `75.0`, `res_topup_pp_init` = `950.0`, `acq_open_pp_init` = `400.0`, `acq_m_left_init` = `36`, `dyn_objections_init` = `2`, `nv_count_init` = `1`, `nv_sum_used_init` = `10000.0`, `claims_count_init` = `1`, `transfer_in_pp_init` = `8000.0`, `transfer_in_guar_pp_init` = `7000.0`, `other_annuity_pp` = `1200.0`, `manual_adj_pp_init` = `-50.0` |
| 20 | 7 | agreed future events | `policy_id` = `DE-FRV-0020`, `bfz_share` = `0.5`, `reinstate_m` = `133`, `dyn_end_m` = `240`, `dyn_form` = `benefit`, `dyn_step_form` = `triennial`, `topup_effect` = `fund`, `nv_m` = `73`, `nv_sum` = `10000.0`, `nv_end_age` = `50`, `call_from_m` = `241`, `extend_term_m` = `60`, `extend_m` = `229`, `annuitize_share` = `0.5`, `change_m` = `49`, `prem_freq_next` = `quarterly`, `prem_adj_m` = `37`, `prem_adj_factor` = `0.9`, `transfer_in_m` = `25`, `transfer_in_amount` = `8000.0`, `transfer_out_m` = `145`, `transfer_allowed` = `0`, `va_m` = `97`, `va_share` = `0.5`, `va_origin` = `1`, `collective_exit_m` = `109` |
| 21 | 8 | annuity and benefit phase | `policy_id` = `DE-FRV-0021`, `deferment_period_m` = `120`, `ret_month` = `7`, `ret_age_earliest` = `62`, `ret_age_latest` = `72`, `ret_shift_m` = `-12`, `rf_guar_pp` = `27.5`, `rf_guar_share` = `0.5`, `rf_form` = `guar_only`, `rf_int` = `0.0125`, `rf_clause` = `trustee`, `rf_reduced` = `1`, `annuity_guar_pp` = `1800.0`, `guarantee_period_m` = `60`, `guarantee_period_m_next` = `180`, `annuity_death_form` = `capital_less_annuity`, `annuity_term_m` = `240`, `annuity_freq` = `quarterly`, `annuity_freq_next` = `annual`, `annuity_timing` = `arrears`, `annuity_esc_rate` = `0.01`, `survivor_share` = `0.6`, `annuity_pp_init` = `2400.0`, `annuity_sur_pp_init` = `120.0`, `annuity_sur_guar_pp_init` = `60.0`, `annuity_duration_m_init` = `24`, `guarantee_m_left_init` = `36`, `annuity_paid_cum_pp_init` = `4800.0`, `capital_conv_pp_init` = `60000.0`, `payout_arrears_pp_init` = `200.0`, `overpaid_pp_init` = `100.0`, `cover_end_age` = `65`, `prem_end_age` = `60`, `karenz_m` = `6`, `karenz_m_left_init` = `3`, `claim_duration_m_init` = `18`, `claim_pending_m_init` = `4` |
| 22 | 9 | funds and guarantee | `policy_id` = `DE-FRV-0022`, `surplus_units_init` = `5.0`, `rebalancing` = `1`, `units_guard_init` = `20.0`, `unit_price_guard_init` = `102.0`, `guar_level` = `0.8`, `guarantee_base` = `savings`, `guarantee_scope` = `surrender`, `guar_capital_pp` = `30000.0`, `lockin_pp_init` = `1000.0`, `lockin_rule` = `annual` |
| 23 | 10 | the tariff's own new columns | `policy_id` = `DE-FRV-0023`, `fund_switches_used_init` = `2`, `guarantee_fee_ann` = `0.005`, `annuity_phase_form` = `fund_linked`, `subsidy_pp_ann` = `175.0`, `index_choice` = `index`, `index_cap` = `0.04` |

---

## State variables

| Variable | Description | Updated |
|---|---|---|
| `t_start()` | first projected month, `duration_m_init` (0-based) | once |
| `proj_len()` | projected months from inception, `12 × (ret_age − issue_age)`; the frame's **exclusive** end, so the last month is `proj_len() − 1` | once |
| `beitragssumme()` | sum of premiums **payable** over the premium term at the initial level — the acquisition-charge base [R12] [REG-R16] | once |
| `unit_price(t)` | *Anteilspreis* at the **end** of month `t`, `= unit_price_open(t) × (1 + i(t))` | monthly |
| `unit_price_open(t)` | *Anteilspreis* at the **start** of month `t`; `unit_price_init` at `t = t_start()` and `unit_price(t − 1)` after it. A cells of its own because a 0-based frame has no `t = −1` to read | monthly |
| `units_pp(t)` | *Anteileinheiten* per policy at the **start** of month `t` | monthly recursion |
| `av_pp(t)` | *Fondsguthaben* per policy at the start of month `t`, `= units_pp(t) × unit_price_open(t)` | derived |
| `av_pp_at(t, timing)` | the within-month balances: `"BEF_CHARGE"`, `"AFT_CHARGE"`, `"AFT_WD"`, `"BEF_DECR"` | within month |
| `av_at(t, timing)` | `av_pp_at(t, timing) × pols_if(t)` — the in-force fund at that point | derived |
| `prem_cum_end_pp(t)` | cumulative **gross** premiums paid to and including month `t`, seeded at `prem_cum_pp_init` | monthly |
| `cum_charge_acq_pp(t)` | cumulative acquisition charge withheld — the ledger `check_acq_charge()` closes | monthly |
| `db_floor_pp(t)` | guaranteed minimum death benefit under `death_benefit_form` | monthly |
| `nar_pp(t)` | *riskiertes Kapital*, `max(db_floor_pp(t) − av_pp_at(t, "AFT_WD"), 0)` | monthly |
| `pols_if(t)` | policies in force at the **start** of month `t`; `pols_if(t_start()) = pols_if_init()` | monthly decrements |
| `pols_if_at(t, timing)` | `"BEF_DECR"`, `"AFT_DEATH"`, `"AFT_DECR"`; `"AFT_DECR"` is the end-of-month count | within month |
| `pols_death(t)`, `pols_lapse(t)`, `pols_maturity(t)` | the three exits; `pols_maturity` is non-zero only at `t = proj_len() − 1` | monthly |

There is **no** *Deckungskapital*, **no** guaranteed-value state and **no** paid-up-benefit
state. That is a statutory fact about the product, not a simplification: § 169 VVG sends a
fondsgebundene contract to the *Zeitwert* [R1] [REG-R28], and § 165 VVG's conversion to a
*prämienfreie Versicherung* recomputes nothing on this chassis [R3].

---

## Assumption inputs

### The tariff generations

`generation_table.csv` lists the generations of the tariff, each a value of the shared list
`tariff_generation`, with the window of issue years it was sold in (`first_issue_year` to
`last_issue_year`) and its *Rechnungszins* (`rechnungszins`), every row with the provenance
`decision of the owner, 2026-11-27`. The windows follow one another without a gap or an overlap,
and a generation's rate is at or below the *Höchstrechnungszins* of every issue year of its window;
the generations start with the market start of the class, and a tariff runs on until a falling
*Höchstrechnungszins*, a change of law or a change of table forces a new one. The class is taken to be sold from 2000; the rate of a generation is the rate of its guaranteed *Rentenfaktor*, not of the fund investment, and generation `2015` set 0,90 % for the factor from the start and holds it to 2021.

| Generation | Issue years | *Rechnungszins* |
|---|---|---|
| `2000` | 2000–2004 | 3,25 % |
| `2005` | 2005–2006 | 2,75 % |
| `2007` | 2007 | 2,25 % |
| `2008` | 2008–2011 | 2,25 % |
| `2012` | 2012 | 1,75 % |
| `2013` | 2013–2014 | 1,75 % |
| `2015` | 2015–2021 | 0,90 % |
| `2022` | 2022–2024 | 0,25 % |
| `2025` | 2025–2027 | 1,00 % |

Every shipped point carries the generation whose window holds its `issue_year`, and its own
`rechnungszins` is at or below the rate of that generation. The point's rate stays a column of its
own, which need not follow from the year of issue. No cell reads the table or the column
`tariff_generation` yet.

### (a) Contractual / guaranteed elements (cited)

| Input | Value | Basis |
|---|---|---|
| What is guaranteed | The **number** of *Anteileinheiten*, never their value | [S1]; *Anlagestock* [R15] [REG-R7] |
| *Beitragsverrechnung* order | gross *Beitrag* → less the acquisition instalment → less the premium-based admin charge → the remainder is the *Anlagebeitrag* and buys units | [S1] |
| Acquisition-charge cap | **2.50 %** of the *Beitragssumme* — the *Höchstzillmersatz* of 25 ‰ | [R12] [R13] [REG-R16] [REG-R20] |
| Acquisition-charge spreading | Evenly over the first **five contract years**, i.e. `min(60, 12 × prem_term_y)` months | [R1] [REG-R28] |
| Death benefit (base) | `max(Fondsguthaben, Summe der gezahlten Beiträge)` — *Beitragsrückgewähr* | [S2] |
| *Risikobeitrag* base | `max(Todesfallleistung − Fondsguthaben, 0)`, recomputed monthly | [S1] |
| *Risikobeitrag* mortality basis | A **death** table — DAV 2008 T, first order (DAV 1994 T for the generations 2000, 2005 and 2007, decision of the owner, 2026-12-01) — not the annuity table | [R17] [REG-R48] |
| *Rentenfaktor* rule | `max(garantierter, aktueller)` at *Rentenbeginn* | [S4] [R22] |
| *Rentenfaktor* conversion basis | DAV 2004 R, generational, at an underlying rate of currently 0 % p.a. | [S10] (classic tariff, transfer is an inference); [R16] [REG-R49] |
| *Rückkaufswert* | The ***Zeitwert***, which on a pure unit-linked contract **is the *Fondsguthaben*** | [R1] [REG-R28] |
| *Stornoabzug* | Only if *vereinbart*, *beziffert* and *angemessen*; never for untilgte acquisition costs | [R1] [REG-R28] [REG-R36] |
| *Kündigung* | At any time for the end of the current *Versicherungsperiode* | [R2] [REG-R28] |
| *Beitragsfreistellung* | Premium-based charges stop; fund-based charges, the *Stückkosten* and the *Risikobeitrag* continue by unit cancellation | [R3] [REG-R28] |
| Unisex | Sex may not enter the premium or the benefit | [REG-R34] |
| *Überschussbeteiligung* | Risk and cost results only; **not projected** | [R5] [R14] [REG-R9] [REG-R18] |

### (b) Insurer-discretionary current elements

Thin, and thinner than on the sibling general-account products, because the discretion on this
contract bites through the **charge scale** and the **current *Rentenfaktor***, not through a
declared rate.

| Input | Snapshot value | Basis |
|---|---|---|
| Charge scale (`charge_table.csv`) | `std_gross`: α 2.50 %, spread 5 years, β 4.00 %, γ 0.30 % p.a., *Stückkosten* 3.00 EUR/month, *Zuzahlungskosten* 2.50 %, *Stornoabzug* 0.00 % | levels **[std]** (1) |
| Charge variants | `std_netto` (α 0, β 1.00 %, γ 0.20 %, fee 2.00); `std_high` (β 10.00 %, γ 1.20 %, fee 5.00, *Stornoabzug* 2.00 %); `std_low` (α 1.00 %, β 2.00 %, γ 0.10 %, fee 0.00) | **[std]** (1) |
| *Kickback* credited back | **0.00 % p.a.** on the composite, whose fund is passive and pays no trail; **0.30 % p.a.** of the *Fondsguthaben* on the funds `fonds_a` and `fonds_b` (`kickback_ann`), kept by the insurer and not credited to the policyholder | **[std]** (2); the 0.30 % a **Setzung**, decision of the owner, 2026-12-08 |
| Current *Rentenfaktor* | `std_2026`: equal to the guaranteed factor, so the `max()` is exercised without injecting an unsourced uplift. `rich_current`: 12 % above it | **[std]** (3) |
| *Ablaufmanagement* | A linear glide of the **gross** return from the scenario's rate to `mmkt_return_ann` = 1.50 % p.a. over the last 60 months; off unless the policy's `glide_rule_id` names a rule that glides, `standard` | **[std]** (4) |
| *Überschuss* credit | **None.** Omitting it biases the projected *Fondsguthaben* **downward** | [R5] [R14]; omission **[std]** |

1. **Every level here is still [std], and it can now be calibrated against one real tariff and
   one market distribution.** The anchor is the 25 ‰ *Höchstzillmersatz* — *"Der Zillmersatz darf
   25 Promille der Summe aller Prämien nicht überschreiten"*, § 4 Abs. 1 Satz 2 DeckRV [R12]
   [REG-R16] — and the composite takes **the cap**. The observed comparators, from DEVK's
   *Basisinformationsblätter* for a 1 000 € annual premium [S15]: acquisition **2,50 % der
   kumulierten Anlage** (equal to `std_gross`'s α), *Verwaltungskosten* **6,90 % der jeweils
   eingezahlten Anlage** (against β = 4,00 %), **0,42 % des Werts Ihrer Anlage pro Jahr** (against
   γ = 0,30 %), and **18 EUR pro Jahr** (against a 3,00 €/month fee, i.e. 36 €/yr). **`std_gross`
   is therefore a cheap tariff, not an average one** — its implied reduction in yield of roughly
   1 % p.a. sits below the market's lower quartile of 1,30 % at exactly this model point, where
   the weighted mean is **1,90 %** and insurers above 4 % exist at every age-and-term combination
   [R11], and where the DEVK sheet reports **1,4 %–3,4 %** over 30 years [S15]. Every observed
   level falls inside the argued range that `std_high` and `std_low` bracket. Nine of the ten
   other named carriers still supply no level [S3]–[S14] [S16] [S18] [R23] [R24]. `std_netto` is
   the commission-free tariff [S18], and the difference between its reduction in yield and
   `std_gross`'s **is** the acquisition load; note that a *real* net tariff's published
   *Effektivkosten* excludes the client's separate adviser fee [R10], so the delib gap is cleaner
   than a market comparison would be.
2. **Both questions this footnote called unresolved now have answers, and the zero is a choice
   rather than an evasion.** BaFin establishes that insurers receive *Rückvergütungen* out of the
   fund's *Verwaltungsvergütung*, must test them for *Fehlanreize*, and must consider passing them
   back through reduced calculated costs, an RfB allocation above the MindZV minimum, a
   *Kostenüberschussanteil* or a dedicated *Überschussanteil* [R10] [R15] [REG-R33]; one carrier's
   AVB uses them *"zur Deckung etwaiger Verwaltungskostenverluste"* and puts the remainder into
   the RfB [S2]; and the market levels are known — rebates on about a third of new business at a
   weighted mean just over **0,30 % p.a. of the *Fondsguthaben***, up to over **1,20 %**, of which
   about 52 % is returned on average, with a further 19 % of business carrying rebates paid
   directly to the intermediary at about 0,50 % [R11]. So `0.00 %` models the cheap end of a real
   and material flow, and the composite's argued 0 %–0,50 % range understates the observed one.
   The funds `fonds_a` and `fonds_b` carry a refund of 0,30 % p.a. of their *Fondsguthaben*,
   set by decision of the owner, 2026-12-08, which the insurer keeps whole: it is the insurer's
   income in `net_cf`, and no share is passed on to the policyholder, which would be a rule of
   the *Überschussbeteiligung* this model does not have.
   How a credited rebate enters the PRIIPs cost calculation is the one limb still open [R7] [R8]
   [REG-R32].
3. Setting the current factor equal to the guaranteed one keeps the base run reproducible from
   the derivation alone while still exercising the `max()`. The 12 % uplift on `rich_current` is a
   round figure chosen so the `max()` visibly bites; **it is not a market observation** — and the
   consumer literature suggests a much wider real spread, guaranteed factors of 50–70 % of the
   current one being described as common `[unverified]` [R22], so `std_2026` is the conservative
   end and `rich_current` is nowhere near the generous one.
4. **The *Ablaufmanagement* parameters are established at two carriers, and they disagree** —
   which is why the module is switchable. DEVK runs it as an **opt-out default**, over the **last
   five years**, in **monthly** tranches on an explicit 1/60, 1/59, 1/58 … schedule, into a
   low-risk target fund, free of charge and with fund switching suspended while it runs [S2];
   Allianz offers it as an **option** over the **last three years** [S3]. The composite's 60-month
   linear glide matches the observed default at one carrier in span and destination; the tranche
   schedule differs, since 1/60 of a shrinking balance is not a linear glide of the return.

### (c) Behavioral / experience assumptions (modeler's view)

**Every input in this class is [std].** No German unit-linked lapse rate, paid-up rate,
*Kapitalwahlrecht* take-up or expense loading was established anywhere in this corpus.

**Mortality — two bases, and the wedge between them is the product.** The tariff prices the
*Risikobeitrag* on a **first-order death table**; the projection decrements on the
**second-order** best estimate [REG-R47]. **That two-basis structure is confirmed in a real
tariff** — DEVK uses *"Sterbetafel DAV 2004 R"* for the annuity and a separate order for the
*Risikobeiträge* [S2] — **but the table this library names for the risk charge is not the one
that tariff uses.** DEVK prices the monthly *Risikobeiträge* on *"einer mit 65 Prozent gewichteten
geschlechtsunabhängigen Ausscheideordnung auf Basis der Sterbetafel DAV 1994 T"*, and keeps
DAV 2008 T [R17] [REG-R48] for its underwritten *Risiko-Zusatzversicherung*. On an unwritten
*Beitragsrückgewähr* cover, a first-order basis can be an old heavy table scaled **down** as
easily as a modern table loaded **up**; the proxy stands for either. Both orders are
**unisex** from the generation 2013 on, which is [REG-R34] showing in a real *Rechnungsgrundlage*
(for the generations 2000 to 2012 the first order reads the own sex, see the paragraph below). DAV tables are the property
of the Deutsche Aktuarvereinigung, are not public and are **not redistributed by this library**.
The product ships no mortality file: the first-order table is `dav2008t_proxy` of the core's
table factory (`docs/core.md`, "The table factory"), which the tariff chooses in the row
`mort_table` of `param_tariff_type.csv`, except for the generations 2000, 2005 and 2007, which
read `dav1994t_proxy` through `param_table_keys.csv` (paragraph below), a **[std] Makeham-form proxy** by sex for ages 0 to 120:

    q(M, x) = 0.00022 + b_M × 1.10^x,   b_M from the anchor q(M, 37) = 0.0012
    q(F, x) = 0.00016 + b_M × 1.10^(x − 3)

    mort_rate_tariff_at_age(x) = 0.5 × q(M, x) + 0.5 × q(F, x)

The tariff rate is the **unisex blend** of the two at `unisex_mix_male = 0.5` **[std]**, the same
whatever the policy's sex, for the generations from 2013 (and the neutral 2025): `0.5 × 0.001200000 + 0.5 × 0.000896289 = 0.001048144` at 37, the number
the worked example rests on. For the generations 2000, 2005, 2007, 2008 and 2012 it is the table of
the policy's own sex instead (the paragraph below). The 10 % per year of age is an insured-lives death gradient, not a
population one — a German term insurer's book is **selected**, and a proxy built on population
mortality overstates claims at the working ages this product lives at [REG-R48] [REG-R52]. The
best estimate is a flat factor on the table rate of the policy's **own sex**:

    mort_be_factor = 0.75     mort_rate(t) = 0.75 × q(sex, age(t))

A flat factor is crude and is stated as such. It makes the best estimate 0.75 of the first-order
rate of the same sex, and **no fixed share of the tariff rate**, which is the blend: at 40 the
best estimate is 0.858 of the tariff rate for a man and 0.642 for a woman, so the *Risikoergebnis*
is about 14 % of the *Risikobeitrag* collected on a man and about 36 % on a woman, and two
policies that differ in sex alone pay the same *Risikobeitrag* rate and die at different rates.
Until the switch to the table factory the tariff's own unisex file was the base of both rates and
the *Risikoergebnis* was exactly 25 % of the *Risikobeitrag*; that identity is gone. What a
replacement must preserve: a first-order margin **above** the best estimate for a death cover,
which is the opposite direction from the annuity table [REG-R47].

**The tariff of the own sex for the generations 2000 to 2012, decision of the owner, 2026-11-30.**
The first-order rate of a contract of the generations 2000, 2005, 2007, 2008 and 2012 reads the
table of the insured's own sex instead of the blend: `mort_tariff_unisex` is 0 for them, a row of
`param_keyed.csv` (`-,<generation>,mort_tariff_unisex,0`), and 1 in `param_tariff_type.csv` for
every other generation, the generations from 2013 on and the neutral 2025 included. The choice is
read by the core's `mort_tariff_unisex()`, overridden in the product's `Projection` with its reason,
and reached through `mort_rate_tariff_at_age`, which the *Risikobeitrag* reads, and through the
annuity role's rate, which the *Rentenfaktor* and the reserve read. So a man of the generation 2008
at 37 is charged `q(M, 37) = 0.001200000` on the first order, a woman of the same generation
`q(F, 37) = 0.000896289`, and a contract of the generation 2013 is charged the blend `0.001048144`
whatever its sex. The best estimate `mort_rate` stays on the own sex in every generation, so the
*Risikoergebnis* of a contract of the generations 2000 to 2012 is the difference between the table
of its own sex at the first order and `mort_be_factor` times that same table. The generations
2013, 2015, 2022 and 2025 keep the blend at `unisex_mix_male = 0.5`; nothing changes for them.

**The annuitants' table (Rententafel), decision of the owner, 2026-12-01.** The annuitants in payment
do **not** stand on the death table. The tariff leads the optional item `annuity_mort_table` of
`param_tariff_type.csv`, with the value `dav2004r_proxy`, the core's generational proxy of DAV 2004 R
(`docs/core.md`, "The annuity role and the age shift by year of birth"), so the annuity role of the core
(`annuity_role_led()`) reads that table, not `mort_table`. Its rate is read at the attained age and at the
year of birth `birth_year`, which the core's generational reader takes; it is the table of the annuitants,
and no shift by cohort is written (no row of `param_age_shift.csv`). What the table decides:

- `payout_mort_rate_mth(t)`, the death rate of an annuitant in payment, from `payout_t()` on, on the
  annuitant's own sex, with `annuity_mort_be_factor` = 1.0 as the best estimate on top of it;
- `rf_curr()`, the current *Rentenfaktor* at *Rentenbeginn*, through `annuity_mort_access_gen`, at the
  interest of the generation (`rf_curr_rate()`); the applied factor stays `max(rf_guar(), rf_curr())`;
- `res_mort_mth(t)`, the death rate of the reserve in payment, through `annuity_mort_access_basis`;
- `annuity_omega_age()`, the end age of the table, 121 for `dav2004r_proxy` as for `dav2008t_proxy`, so the
  frame `proj_len()` keeps its length.

Where `mort_tariff_unisex()` is 1, the factor and the reserve take the unisex blend of the annuity table
at `unisex_mix_male = 0.5` (the core's `annuity_mort_rate_of`); the payout's own survival,
`payout_mort_rate_mth(t)`, reads the annuitant's own sex as the core has it, so the two read the sexes
differently in that case. That difference is open and not modelled away here.

The accumulation phase does not change for the generations from 2008 on. The *Risikobeitrag*
(`mort_rate_tariff_mth(t)`) and the deaths before *Rentenbeginn* (`mort_rate_mth(t)`) still stand on
`dav2008t_proxy` of the row `mort_table`, the death table, and the best estimate is the same as before.

**The death table before *Rentenbeginn* for the generations 2000, 2005 and 2007, decision of the owner,
2026-12-01.** The contracts of these generations, concluded when DAV 1994 T was the table in force, carry
their death table in the accumulation phase too. The product's `param_table_keys.csv` holds one row per
generation, `mort_table,<generation>,-,-,dav1994t_proxy,0,1.0`, so the core's `mort_table_access`
returns `dav1994t_proxy` at age shift 0 and factor 1 for these lives. The first order
(`mort_rate_tariff_mth(t)`, through `mort_rate_tariff_at_age`) and the best estimate (`mort_rate_mth(t)`,
`mort_be_factor` = 0.75 times the table of the own sex) both read that table; the *Risikoergebnis* keeps its
meaning. The row is written for the generation alone: no other generation, and no life of the annuity role,
changes. The annuitants in payment keep the item `annuity_mort_table`, which the core reads through its own
access, so a contract of these generations that annuitises changes nothing from *Rentenbeginn* on. The
generations 2000, 2005 and 2007 are not in use by any shipped model point (the shipped points carry the
generations 2015 and 2025), so the shipped results stay as they are. The guaranteed *Rentenfaktor* of
`rentenfaktor_table.csv` is unchanged. On a contract with the full capital choice (`annuitize_share` 0)
no payment stream changes and no error is raised; on a contract that annuitises, the annuitants die on
the table above from *Rentenbeginn*, which is the intended effect of the row.

**The additive rating [std], task of 2026-11-30.** A rated risk carries an extra mortality of
`rating_add_permille` per mille of the sum, a yearly rate `a = rating_add_permille / 1000`, added
**after** every other factor and capped at 1:

    qᴵ(t) = min(1, q_tariff(t) + a)        q(t) = min(1, mort_be_factor × q(sex, age(t)) + a)

The first-order rate prices the *Risikobeitrag*, `qᴵ(t)/12 × riskiertes Kapital`, and the
second-order rate drives the decrement, so the *Risikoergebnis* stays the difference of the two as
before. The rating acts only in the *Aufschubzeit* (`t < payout_t()`); the payout runs on the table
of the annuity role unchanged. The *Risikobeitrag* stays limited to the *Fondsguthaben*. On the
neutral value 0 both rates are those of the tables, unchanged. The rule has **no end month**: the
column's `rating_end_m`, `rating_factor` and `rating_age_shift` are not read by it, so model point 17,
which carries `rating_add_permille` = 2.5 (0.0025 a year) and `rating_end_m` = 60, is loaded for its
whole *Aufschubzeit*. That is not what its `rating_end_m` states and is an open point: the end month
is a decision of the owner, not of this rule.

**Monthly conversion, and the asymmetry between mortality and lapse [std].** Mortality is split
**linearly**, `mort_rate_mth(t) = mort_rate(t)/12`, because the tariff's own *Risikobeitrag* is
`q(x)/12 × riskiertes Kapital` and the charge and the decrement must rest on the same split or the
model manufactures a risk result out of a rounding convention. Lapse is split **geometrically**,
`lapse_rate_mth(t) = 1 − (1 − lapse_rate(t))^(1/12)`, because nothing is priced off it and the
annual rate is the observable that must be reproduced over twelve months. Both conventions are
stated, and mixing them across the two mortality bases is a listed pitfall.

**Lapse — and the tax threshold that shapes it.** No German unit-linked *Stornoquote* was
established (gap 18 of the research file). What is structurally true is that unit-linked lapse is
**front-loaded**, because the acquisition charge is being taken and the value is furthest below
premiums paid, and that the exit is near-frictionless: § 168 VVG permits termination for the end
of the current *Versicherungsperiode* and § 169 pays the fund [R1] [R2] [REG-R28]. On top of that
sits the German tax threshold, which the reference library names as **the strongest single driver
of German surrender behaviour** [REG-R45]: under § 20 Abs. 1 Nr. 6 EStG only half the
*Unterschiedsbetrag* is taxable where the contract has run **at least twelve years** and payment
falls after completion of the **62nd** year of life, so surrenders are suppressed as the threshold
approaches and spike when both limbs are met [R20] [REG-R45].

| Policy year | 1–5 | 6–10 | 11 | 12 | 13+ |
|---|---|---|---|---|---|
| `lapse_rate_base` **[std]** | 6.0 % | 3.0 % | 2.0 % | 2.0 % | 3.0 % |

    lapse_tax_step(t)  = 2.5  in the twelve months of the policy year in which
                              BOTH duration 12 is complete AND attained age 62 is reached;
                              1.0 otherwise                                        [std]
    # the 12/62 threshold itself is statutory: EStG § 20 Abs. 1 Nr. 6 Satz 2 with
    # § 52 Abs. 28 (62 for contracts concluded after 31 December 2011; 60 before).
    # Its magnitude, 2.5, is [std]. 13 and 62 are core items, 2.5 a tariff-type row.
    lapse_rate(t)      = min( lapse_cap, lapse_rate_base(t) × lapse_tax_step(t) + lapse_dyn_add(t) )
    lapse_rate_mth(t)  = 1 − (1 − lapse_rate(t))^(1/12)
    lapse_rate_mth(proj_len() − 1) = 0                                             [std]

with `lapse_cap = 40 %` **[std]**. The step year is `max(13, 62 − issue_age + 1)` in policy years
— on the anchor cell that is policy year **26**, `t = 300 … 311`, where the base 3.0 % becomes
7.5 % and the monthly rate 0.253505 % becomes 0.647574 %. **Keying the spike on duration alone is
wrong** and is a listed pitfall: the anchor cell passes duration 12 at age 48, fourteen years
before the tax benefit exists. On model point 12 the step never fires at all, because the
projection ends at `t = 143` and the step year begins at `t = 144`.

**In the final month the lapse rate is zero.** The end of month `proj_len() − 1` is
*Rentenbeginn*, so a surrender and an annuitisation are the same event releasing the same
*Fondsguthaben*; the whole surviving cohort is booked as `pols_maturity`. No cash flow moves
either way, but the convention decides the split between `Σ pols_lapse` and
`pols_maturity(proj_len() − 1)` and it is what the closure identity below reproduces. It is
frlib's convention on `TD_FR_S` and delib adopts it.

**Fund return.** No document in this corpus supplies one, and PRIIPs deliberately does not: its
scenarios are derived from the underlying's own return history under the RTS, not chosen by the
insurer [R8] [R9] [REG-R32]. `fund_scenario_table.csv` therefore carries **[std]** paths by
`(scenario_id, policy_year)`:

The table's `policy_year` key is the contractual 1-based label, reached through
`policy_year(t) = t // 12 + 1`, so it is unaffected by the 0-based frame.

| `scenario_id` | Gross return p.a. | TER p.a. | Purpose |
|---|---|---|---|
| `base` | 5.00 % level | 0.45 % | the base run **[std]** |
| `etf` | 5.00 % level | 0.15 % | the low-cost fund, for the *Nettotarif* cell |
| `zero` | 0.00 % level | 0.45 % | isolates the charge stack: every movement is a charge |
| `stress` | −20.00 % in year 1, then 5.00 % | 0.45 % | a fall that puts the fund far below premiums paid |

    fund_return_net_ann(t) = gross_return_ann(t) − ter_ann(t)                      [std]
    fund_return_net_mth(t) = (1 + fund_return_net_ann(t))^(1/12) − 1
    unit_price(t)          = unit_price_open(t) × (1 + fund_return_net_mth(t))
    unit_price_open(t)     = unit_price_init            at t = t₀
                           = unit_price(t − 1)          for t > t₀

On the base path that is 4.55 % p.a. net of fund costs and **0.371482 % per month**. **The TER is
netted off the return and is never a policy charge**: it lives inside the unit price and never
appears in the ledger, so charging it explicitly double-counts and ignoring it overstates the
policyholder's return. The **return** is compounded geometrically because it is an effective
annual rate; the **charges** are divided by twelve because a German tariff quotes a nominal
monthly rate — an asymmetry that is deliberate and is a listed pitfall. This is a scenario, not a
forecast, and **nothing in delib produces a distribution, so nothing in delib may be compared
with a PRIIPs performance scenario**.

**Two funds with their own return and running costs.** `fund_table.csv` now holds rows for two
funds, one per `policy_year` 1 to 50, each with its own gross return and TER, set by decision of
the owner, 2026-12-08 (**[std]**, not forecasts): `fonds_a`, an actively managed equity fund at
7.0 % gross and 1.5 % TER p.a., and `fonds_b`, a defensive bond fund at 3.0 % gross and 0.6 % TER
p.a. A contract on one of them reads its row of the table, `fund_table_value(t, fund, column)`,
and **no longer follows `scenario_id`**: the scenario still drives the neutral fund `composite`,
which has no rows and computes as before, without error. The *Ablaufmanagement* ramp still acts on
the gross return of the fund, as before. Only the data rows were added; no formula changed.

**Expenses and commission (all levels [std]; no German commission scale was established).**

| Input | Value | Basis |
|---|---|---|
| Acquisition commission `comm_acq_bsum_once` | **2.50 % of the *Beitragssumme***, a row of `param_tariff_type.csv`, paid at `t = 0`; **4.00 %** for the generations 2000, 2005, 2007, 2008, 2012 and 2013 (rows of `param_keyed.csv`) | **[std]** (5) |
| Makler acquisition commission `comm_acq_bsum_makler` | **4.00 % of the *Beitragssumme*** at `t = 0` in every generation, a row of `param_tariff_type.csv`, for a point with `sales_channel` `makler` that is not a *Nettotarif* (`is_makler_commission()`); in place of `comm_acq_bsum_once`, the generation rows included | **[std]** |
| Issue expense `expense_acq_pp_once` | 200.00 EUR at `t = 0`, a row of `param_tariff_type.csv`, once per contract: on the *Stammscheibe* only (`stamm_factor()`, 1 where `is_stamm_slice()` holds, else 0) | **[std]** (5) |
| Maintenance expense `expense_admin_pp_mth` | 4.00 EUR per policy per month, a row of `param_tariff_type.csv`, inflating at `expense_infl`, once per contract: on the *Stammscheibe* only (`stamm_factor()`) | **[std]** (5) |
| Expense inflation `expense_infl` | 2.0 % p.a., the house-wide rate, an item of the core file `param_core.csv`, applied as `1.02^(t/12)` | **[std]** |
| Renewal commission `comm_renew_prem_inst` | 1.5 % of each gross premium, a row of `param_tariff_type.csv` | **[std]** (5) |
| Makler renewal commission `comm_renew_makler` | **1.0 %** of each gross premium on the same makler point, a row of `param_tariff_type.csv`, in place of 1.5 % | **[std]** |
| Direkt acquisition rate `acq_bsum_direkt` | **0** on the *Beitragssumme* (no zillmered acquisition charge, no instalment) on a direkt point that is not a *Nettotarif* (`is_direkt_channel()`), a row of `param_tariff_type.csv`, in every cost group | **[std]**, task of 2026-11-30 |
| Direkt running charge `acq_run_prem_direkt` | **+2.5 percentage points** on the premium-based charge `charge_admin_prem_inst` of the cost group (4.00 % to 6.5 % on the composite) while premiums flow, withheld in the same way, on the same direkt point; a row of `param_tariff_type.csv` | **[std]**, task of 2026-11-30 |
| Direkt commissions `comm_acq_bsum_direkt`, `comm_renew_direkt` | **0** on the initial and on the renewal commission of the same direkt point, rows of `param_tariff_type.csv`, in place of the generation rows and of `comm_renew_prem_inst` | **[std]**, task of 2026-11-30 |
| *Nettotarif* (`net_tariff` = 1) | **0** on the acquisition rate of the *Beitragssumme* (`alpha_rate()`), on the *Zuzahlungskosten* (`charge_acq_sp_once()`), and on both commissions (`comm_acq_pp()`, `comm_renew()`), on every channel, in every cost group and generation; the rest of the cost group and the expenses unchanged | **[std]**, task of 2026-11-30 |
| Cost group `std_netto` (`is_netto_cost_group()`, reading `cost_group()`) | **0** on both commissions, `comm_acq_pp()` and `comm_renew()`, on every channel and generation (the adviser is paid by the client outside the contract); the charges of the cost group, its acquisition rate, the fund and the expenses unchanged; the other cost groups unchanged | **[std]**, task of 2026-11-30 |

The makler rule reads the channel through the core's `sales_channel()` and the net tariff through `is_net_tariff()`. Where `net_tariff` is 1 the rule does not apply, and the net tariff pays no commission at all (see the *Nettotarif* row below): the *Nettotarif* takes precedence. Point 14 is such a point (`sales_channel` `makler`, `net_tariff` 1), so its commission is 0 and the makler rate does not reach it; no other shipped point carries `makler`. The direkt rule works the same way: a point with `sales_channel` `direkt` that is not a *Nettotarif* (`is_direkt_channel()`, reading `sales_channel()` and `is_net_tariff()`) pays no acquisition charge on the *Beitragssumme* and no instalment, so `alpha_rate()` returns `acq_bsum_direkt` = 0 in every cost group; it pays no initial and no renewal commission (`comm_acq_bsum_direkt`, `comm_renew_direkt`, both 0); and its premium-based charge rises by `acq_run_prem_direkt` = 2.5 percentage points while premiums flow. The *Zuzahlungskosten* of `charge_acq_sp_once` stay on a *Zuzahlung* of a direkt point, and the insurer's own expenses are unchanged. The `standard` channel keeps the tariff's own commission and charges in every generation.

**The Nettotarif** (`is_net_tariff()`, `net_tariff` = 1). On every channel, in every cost group and every generation, the acquisition rate `alpha_rate()` is 0 on the *Beitragssumme*, so the zillmer amount, its instalments and `check_acq_charge()`'s expectation are 0; the rate `charge_acq_sp_once()` on a *Zuzahlung* (and on a single premium) is 0; the initial commission `comm_acq_pp()` and the renewal commission `comm_renew()` are 0. The rest of the cost group and the insurer's expenses are unchanged. With `net_tariff` = 0 nothing changes.
| Claim expense `expense_claim_pp_once` | 150.00 EUR per death claim, a row of `param_tariff_type.csv` | **[std]** |
| Surrender expense `expense_surr_pp_once` | 50.00 EUR per surrender, a row of `param_tariff_type.csv` | **[std]** |
| Annuitisation expense `expense_conv_pp_once` | 100.00 EUR per policy converting at *Rentenbeginn*, a row of `param_tariff_type.csv` | **[std]** |
| Dynamic-lapse coefficient `lapse_dyn_beta` | **0** in the base run, a row of `param_tariff_type.csv`; 0.15 as the reference value | **[std]** (6) |

5. **The acquisition commission is set equal to the acquisition charge deliberately.** The insurer
   pays 2.50 % of the *Beitragssumme* at inception and recovers exactly that, undiscounted, over
   the following sixty months — so the model demonstrates in one number the financing problem the
   *Höchstzillmersatz* and the five-year spread exist to regulate, and `t = 0` of the worked
   example is a large negative `net_cf`. No German commission scale was established, so any other
   level would be an unsourced number pretending to be an observation.
6. The dynamic module is off in the base run and is specified under *Policyholder behavior
   modeling* below.

---

## Cash flow components and recursions

### Notation (defined once, used throughout)

| Symbol | Cells | Meaning |
|---|---|---|
| `t` | — | **0-based** policy month index from inception, `t = 0` at inception; `t = t₀ … n − 1` |
| `t₀`, `n` | `t_start()`, `proj_len()` | `duration_m_init`; `12 × (ret_age − issue_age)`, the month **count** and so the frame's exclusive end |
| `y(t)`, `x(t)` | `policy_year(t)`, `age(t)` | `t // 12 + 1` (the contractual 1-based label); `issue_age + y(t) − 1` |
| `p(t)`, `p_open(t)` | `unit_price(t)`, `unit_price_open(t)` | *Anteilspreis* at the **end** and at the **start** of month `t`; `p_open(t₀) = unit_price_init`, `p_open(t) = p(t−1)` for `t > t₀` |
| `i(t)` | `fund_return_net_mth(t)` | monthly return net of the fund's TER |
| `u(t)` | `units_pp(t)` | units per policy at the **start** of month `t` |
| `F(t)`, `F_τ(t)` | `av_pp(t)`, `av_pp_at(t, τ)` | *Fondsguthaben* per policy, `F(t) = u(t)·p_open(t)` |
| `B(t)`, `Z(t)` | `prem_charged_inst_pp(t)`, `topup_pp(t)` | gross *Beitrag* due; *Zuzahlung* |
| `A(t)` | `prem_to_av_pp(t)` | *Anlagebeitrag* — what actually buys units |
| `α(t)` | `charge_acq_pp(t)` | acquisition instalment, plus *Zuzahlungskosten* on any `Z(t)` |
| `β`, `γₘ`, `SK` | `charge_admin_prem_inst`, `gamma_rate_mth`, `charge_admin_pp_mth` | premium-based rate; `charge_admin_av_ann/12`; *Stückkosten* |
| `g`, `G(t)` | `guarantee_fee_ann`, `guarantee_fee_pp(t)` | *Garantiegebühr* as a yearly rate of the *Fondsguthaben* (column `guarantee_fee_ann`, read by the cell of its name); its monthly part `G(t)` |
| `S` | `beitragssumme()` | sum of premiums payable at the initial level |
| `C(t)` | `prem_cum_end_pp(t)` | cumulative **gross** premiums paid to and including month `t` |
| `D(t)`, `K(t)` | `db_floor_pp(t)`, `nar_pp(t)` | guaranteed minimum death benefit; *riskiertes Kapital* |
| `qᴵ(t)`, `q(t)` | `mort_rate_tariff_mth(t)`, `mort_rate_mth(t)` | first-order (the price) and second-order (the decrement) monthly death rates |
| `f` | `mort_be_factor` | 0.75; `q(t)` is a twelfth of `f` times the table rate of the policy's own sex, `qᴵ(t)` a twelfth of the unisex blend of the table |
| `w(t)` | `lapse_rate_mth(t)` | monthly lapse rate; `w(n − 1) = 0` |
| `l(t)` | `pols_if(t)` | policies in force at the **start** of month `t` |
| `W(t)` | `withdrawals_pp(t)` | *Teilentnahme* |
| `σ` | `stornoabzug_rate` | *Stornoabzug* rate on the *Fondsguthaben* |
| `R_g`, `R_c`, `R` | `rentenfaktor_guar()`, `rentenfaktor_curr()`, `rentenfaktor_applied()` | euro of monthly annuity per 10 000 € |

### The *Beitragsverrechnung*

    B(t) = prem_charged_inst_level_pp · d(t)   if prem_due(t): t < 12·prem_term_y, (t − t₀) mod prem_cycle = 0; and (pup_m > 0 ⇒ t < event_t(pup_m))
         = 0                     otherwise
    d(t) = (1 + dyn_rate)^n(y(t) − 1)                           Beitragsdynamik, 1.0 when off
    n(y) = y                       if dyn_end_m = 0
         = min(y, (dyn_end_m − 1) div 12)   otherwise           increases taken up to year y

    S    = prem_charged_inst_level_pp × instalments × prem_term_y                  regular
         = prem_charged_inst_level_pp                                              single

    N_α  = min(60, 12 × prem_term_y) / prem_cycle                acquisition instalments
    α(t) = charge_acq_bsum_once · S / N_α        on the first N_α premium dates      regular
         = zuzahlung_rate · B(t₀)      at t = t₀, once                     single
         + zuzahlung_rate · Z(t)       whenever a Zuzahlung falls

    A(t) = B(t) + Z(t) − α(t) − β · B(t)

`S` is the sum of premiums **payable**, at the **initial** level. It does not shrink when a
contract lapses or goes *beitragsfrei*, and it does not grow with a *Beitragsdynamik* increment,
because a real tariff re-zillmers each accepted increment over its own sixty months and an
increment cannot be assumed at inception [R12] [REG-R16]. The bias — the acquisition charge on a
dynamic contract is understated — is stated rather than hidden. `β` is charged on the regular
*Beitrag* only; a *Zuzahlung* pays its own charge and no second one.

**Agreed end of the *Beitragsdynamik*** (`dyn_end_m`; neutral `0`, never ending). The increase at
the start of policy year `j`, from `j = 1` on, falls in policy month `12 j + 1`, and it is taken
where that month does not lie after `dyn_end_m`. The number of increases up to year `y` is
therefore `n(y)` in the formula above, the cell `dyn_steps(y)`: `y` where `dyn_end_m` is 0, and
otherwise `min(y, (dyn_end_m − 1) div 12)`. After the end the premium stays at the level of the last
increase, `d(t)` is constant, and `B(t)`, `A(t)`, the units bought and the fund follow it. The cell
does not read `event_acts` nor the valuation date: `dyn_end_m` is an end and not an event month, so
an end before the valuation date gives the same count. Where `dyn_rate` is 0 the factor is 1 whatever
`dyn_end_m` says. The columns `dyn_step_form` and `dyn_form` are not read; the product steps once a
year. `S`, the acquisition charge and the *Beitragssumme* stay on the initial level, as before.
The end is the agreed term of the indexation; the rule above is the composite's and carries no
carrier's clause **[std]**.

`pup_m`, `topup_m` and `wd_m` carry **0 as never / none**; the core's `event_t` translates a
month from 1 into the month of the frame, `t = m − 1`, and `event_falls` and `event_in_effect`
say whether it acts, so policy month 1 is `t = 0`, an event month like any other.

**Agreed premium adjustment** (`prem_adj_m`, `prem_adj_factor`; neutral `0` and `1.0`). From the
policy month `prem_adj_m` on, the level premium of a year becomes `prem_adj_factor` times
`prem_gross_level_pp()`. The product's hook `prem_gross_level_pp_changes()` returns the pair
`(prem_adj_m, prem_adj_factor · prem_gross_level_pp())`, or `()` where `prem_adj_m` is 0 and on the
`single` form; `prem_charged_inst_level_pp_mth(t)` reads it per instalment through
`instalments_mth(t)`, and `prem_charged_inst_pp(t)` reads that, so every instalment from the
adjustment's month on is the adjusted one. The charges withheld from the premium, the units bought
from it, the fund and `prem_cum_end_pp(t)` follow the premiums actually paid, and the
*Beitragsdynamik* factor applies on top. `beitragssumme()` and the acquisition charge `charge_acq_pp(t)`
stay on the premium of the conclusion, as for a *Zuzahlung* and a *Beitragsdynamik* increment. A
`prem_adj_m` of a month before the valuation date acts in no month of the frame. No shipped point
carries an adjustment, so the base run is unchanged.

### The unit fund

    Δu(t) = A(t) / p_open(t)                                   units bought, at the opening price
    p(t)  = p_open(t) · (1 + i(t))
    F_BEF_CHARGE(t) = ( u(t) + Δu(t) ) · p(t)

    G(t)  = max( 0, min( g/12 · F_BEF_CHARGE(t),  F_BEF_CHARGE(t) − γₘ · F_BEF_CHARGE(t) ) )   Garantiegebühr, 0 when g = 0
    charge_admin_fund_pp(t) = γₘ · F_BEF_CHARGE(t) + G(t)
    charge_policy_fee_pp(t) = min( SK, F_BEF_CHARGE(t) − charge_admin_fund_pp(t) )
    F_AFT_CHARGE(t) = F_BEF_CHARGE(t) − charge_admin_fund_pp(t) − charge_policy_fee_pp(t)

    W(t)  = min( wd_amount, F_AFT_CHARGE(t) )   if event_falls(wd_m, t), t = wd_m − 1, else 0
    F_AFT_WD(t) = F_AFT_CHARGE(t) − W(t)

    K(t)  = max( D(t) − F_AFT_WD(t), 0 )
    charge_risk_pp(t) = min( qᴵ(t) · K(t), F_AFT_WD(t) )
    F_BEF_DECR(t) = F_AFT_WD(t) − charge_risk_pp(t)

    u(t + 1) = F_BEF_DECR(t) / p(t)

The `min(·, remaining)` floors are **[std] safeguards**, not tariff terms: they keep the
*Fondsguthaben* non-negative on a contract whose fixed charges outrun a decayed fund. **None of
the shipped model points triggers one**, and a model point that did would in practice
have its cover terminated; the safeguard exists so that a user's own model point cannot produce a
negative fund silently.

The death-benefit floor is the model point's `death_benefit_form`:

    account         D(t) = 0                                   → K(t) ≡ 0, no Risikobeitrag
    premium_refund  D(t) = C(t)                                 Beitragsrückgewähr        [S2]
    pct_account     D(t) = db_pct × F_AFT_WD(t)
    sum             D(t) = sum_assured

`premium_refund` is the composite. The net amount at risk is then `max(C(t) − F_AFT_WD(t), 0)`,
positive early and after a market fall and vanishing once the fund overtakes the premiums paid,
which is why **`prem_cum_end_pp` is a state variable of this product** and why the charge has to be
recomputed every month. It is the premiums **paid**, gross — not the premiums invested.

### Decrements and the in-force recursion

    pols_death(t)    = l(t) · q(t)
    pols_lapse(t)    = l(t) · (1 − q(t)) · w(t)
    pols_maturity(t) = l(t) · (1 − q(t))                 at t = n − 1, where w(n − 1) = 0
                     = 0                                 for t < n − 1
    l(t + 1) = l(t) · (1 − q(t)) · (1 − w(t)),   l(t₀) = pols_if_init(),   l(n) = 0

Deaths act before lapses **[std]**. `pols_if_at(t, ·)` exposes `"BEF_DECR"` (= `l(t)`),
`"AFT_DEATH"` and `"AFT_DECR"` (= `l(t+1)` before the maturity sweep), so the ordering is
inspectable rather than buried in one expression. **Closure identity**, which
`check_pols_roll_fwd()` asserts every month and a test asserts in total:

    Σ_{t=t₀..n−1} [ pols_death(t) + pols_lapse(t) + pols_maturity(t) ] = pols_if_init()

### Benefits, funding and the non-unit cash flow

    claims(t, "DEATH")    = pols_death(t)    · ( F_BEF_DECR(t) + K(t) )
    claims(t, "LAPSE")    = pols_lapse(t)    · F_BEF_DECR(t) · (1 − σ)
    claims(t, "MATURITY") = pols_maturity(t) · F_BEF_DECR(t)
    stornoabzug(t)        = pols_lapse(t)    · F_BEF_DECR(t) · σ
    withdrawals(t)        = l(t) · W(t)
    death_strain(t)       = pols_death(t) · K(t)
    av_releases(t)        = ( pols_death(t) + pols_lapse(t) + pols_maturity(t) ) · F_BEF_DECR(t)
                            + l(t) · W(t)

The death benefit is the floor **as observed before that month's *Risikobeitrag***, so the
insurer's non-unit cost per death is **exactly `K(t)`**. The *Rückkaufswert* is the
*Fondsguthaben* less a *Stornoabzug* if one is validly agreed [R1] [REG-R28]; with `σ = 0` on the
composite it is the *Fondsguthaben* exactly, and `claims_lapse` is then the whole release.

    premiums(t)  = ( B(t) + Z(t) ) · l(t)
    prem_to_av(t)= A(t) · l(t)
    charge_*(t)  = charge_*_pp(t) · l(t)                       for the four unit-side charges
    expenses(t)  = expense_acq_pp_once · stamm_factor · l(t) · 1{t = 0}
                   + expense_maint_pp(t) · l(t)
                   + expense_claim_pp_once · pols_death(t)
                   + expense_surr_pp_once  · pols_lapse(t)
                   + expense_conv_pp_once · pols_maturity(t)
    expense_maint_pp(t) = expense_admin_pp_mth · (1 + expense_infl)^(t/12) · stamm_factor
    stamm_factor = 1 where slice_kind = stamm (is_stamm_slice()), else 0: the issue and the
                   maintenance expense are costs of the contract, borne once per contract on its
                   Stammscheibe; the per-event expenses (death, surrender, annuitisation) stay on
                   every slice, as each event falls on the slice it concerns
    commissions(t) = comm_acq · S · l(t) · 1{t = 0}
                   + comm_renew · B(t) · l(t)
    comm_acq   = comm_acq_bsum_makler   if is_makler_commission(), else comm_acq_bsum_once
    comm_renew = comm_renew_makler      if is_makler_commission(), else comm_renew_prem_inst
    (both 0 on a Nettotarif, is_net_tariff(), on every channel; both 0 in the cost group std_netto,
    is_netto_cost_group(); the direkt rates apply where is_direkt_channel())

    net_cf(t) = charge_acq(t) + charge_admin_prem(t) + charge_admin_fund(t)
                + charge_policy_fee(t) + charge_risk(t) + stornoabzug(t) + kickback_cf(t)
                − expenses(t) − commissions(t) − death_strain(t)

    liability_cf(t) = − net_cf(t)

`net_cf` is **income-positive**, as it is in every model in this library. `expenses` and
`commissions` are two lines and not one, each subtracted once, which is what `expenses` means on
every delib model that has a commission to publish. The acquisition commission and the issue
expense fall at `t = 0`, the inception month, and **only** there, so an in-force model point
whose frame opens at `t = 96` never incurs either — which is correct, and which is the same
reason its `charge_acq(t)` is zero at every projected month.

**The per-contract expenses fall once per contract.** The issue expense and the maintenance expense
are costs of the contract and not of the slice (docs/core.md, "The contract and its slices", rule 2):
each is multiplied by `stamm_factor()`, which is 1.0 where `is_stamm_slice()` holds and 0.0 on every
other slice (a *Dynamik* increase, a *Zuzahlung*, a *Nachversicherung*). A slice that is not the
*Stammscheibe* therefore carries neither, and the contract's expenses are those of its *Stammscheibe*
alone. The per-event expenses, the *Stückkosten* that the tariff takes from the *Fondsguthaben*
(`charge_policy_fee_pp(t)`), the charges and the commissions stay on each slice as before. On a point
of the slice `stamm`, and on a contract of one slice, nothing changes; no error is raised.

**Three amounts that move on this contract are not insurer cash flow.** The *Anlagebeitrag* and
every account-value benefit are the policyholder's money passing through the unit fund; the fund's
**TER** never leaves the unit price and accrues to the fund manager; and any *Überschuss* credit
would be a policyholder credit, which this model does not project. Publishing `premiums`,
`prem_to_av`, `claims_*` and `av_releases` as columns while excluding them from `net_cf` makes
that exclusion visible rather than merely asserted.

### *Rentenbeginn*

    R_g = rentenfaktor_guar(ret_age)      read at ret_age, not at age(n − 1)
    R_c = rentenfaktor_curr(ret_age)
    R   = max( R_g, R_c )
    av_maturity_pp() = F_BEF_DECR(n − 1)
    annuity_mth_pp() = av_maturity_pp() / rf_unit × R      rf_unit = 10 000, a row of param_tariff_type.csv

`R_c` in the block above is the core's `rf_curr()` (`rentenfaktor_applied()` takes `rf_applied()` by
`rf_form`, `guar_max` the greater of `rf_guar()` and `rf_curr()`), struck at the generation's interest on the
annuity role's table `dav2004r_proxy` (the row `annuity_mort_table`, see "The annuitants' table" above). The
column `rentenfaktor_curr` of `rentenfaktor_table.csv` is a diagnostic that no formula reads. The figures of
the worked example below that rest on the column (a current factor equal to the guaranteed one) are therefore
not the applied factor of the present model; they stand only where `rf_curr()` gives no more than
`rf_guar()`, and they are to be re-read from a run of the model.

The shipped `rentenfaktor_table.csv` is **[std] and derived, not observed**. The 0 %
*Rechnungszins* it rests on is no longer an inference from a classic tariff: a fondsgebundene AVB
states it — *"bei der Kalkulation der zu Vertragsbeginn garantierten Rentenfaktoren … einen
Zinssatz von 0,0 Prozent"*, on DAV 2004 R [S2] [S10] [R16] [REG-R49]. At 0 % a monthly annuity of
`R` per 10 000 € for an expected `T` years has present value `12·T·R`, so `R = 10 000 / (12·T)`;
the table sets

    T_eff(x) = 33.3333 − 0.75 · (x − 67),     ages 60–75,
    rentenfaktor_guar(x) = 10 000 / (12 · T_eff(x))

which gives exactly **25.00** at age 67, 22.47 at 62 and 26.81 at 70.

**Observed values are now available, and the table does not reproduce them.** At the same
*Rentenbeginn* age of 67 and the same 0 % rate, one carrier's guaranteed factors are **25,22 /
24,12 / 22,91 / 21,83 €** for deferments of 12 / 20 / 30 / 40 years [S15]. Two consequences:

- **Level.** At delib's anchor cell — a 37-year-old with a 30-year deferment — the observed
  factor is **22,91** against the table's **25.00**, so the shipped table is about **9 %
  generous** there. It is close at short deferments (25,22 at twelve years) and generous at long
  ones.
- **Shape.** The observed factor **falls with the deferment at a fixed *Rentenbeginn* age**, which
  is the generational DAV 2004 R showing through: a later birth cohort lives longer at 67. The
  shipped table is a function of `annuity_age` **alone** and is flat in the deferment, so it
  cannot reproduce that gradient at all — the entry-age-60 and long-deferment model points are
  priced on the same factor when a real tariff would separate them.

**Neither is changed here.** `rentenfaktor_table.csv` feeds `annuity_mth_pp()`, the worked example
and the golden tests, and moving it moves all three; that is a deliberate decision, not a
provenance fix. Read the other way, 25.00 at a 0 % *Rechnungszins* prices the guarantee as though
the insurer holds the capital for 33⅓ years and earns nothing on it; the market's own answer at
the anchor cell is 36⅜ years — the *Sicherheitsabschlag* made concrete, and slightly deeper in
reality than in the model [R16] [R22] [REG-R49]. `rentenfaktor_curr` equals `rentenfaktor_guar` on
`std_2026` and is 12 % higher on `rich_current`; consumer sources describe real guaranteed factors
at 50–70 % of the current one `[unverified]` [R22], so both settings are conservative.
**This model stops here**: the annuity is published, not projected.

### The agreed extension of the deferment

The contract may agree that from policy month `extend_m` its *Rentenbeginn* is `extend_term_m`
months later. The core's `deferment_extension_m(start_m)` gives those months where the extension
acts (`event_acts`, set and not past) and lies before the end of the deferment,
`extend_m − 1 < start_m`, and 0 otherwise; where `extend_term_m` is 0 it does not read the event.
The product's override `payout_start_mth()` is therefore

    payout_start_mth() = 12 × (ret_age − issue_age) + deferment_extension_m(12 × (ret_age − issue_age))

-1 where `ret_age` is 0, as the core has it. Everything that counts from *Rentenbeginn* follows
the later start, because it reads the core's `ret_start_mth()`:

- the *Aufschubzeit* has `extend_term_m` months more; the fund, the unit cancellations for the
  charges and the *Risikobeitrag* run on through it, and `payout_t()` is the extended start;
- the premium stays on the agreed term `prem_term_m` (`in_prem_term(t)`), so the extension is
  premium-free and the *Beitragsfreistellung* and the premium term are unchanged;
- the *Ablaufmanagement* (`glide_start_mth()`) begins that much later, measured from the extended
  *Rentenbeginn*;
- the annuity is struck at the *Rentenfaktor* of the later age, `rf_age()`; behind the last age
  of `rentenfaktor_table.csv` for the point's `rentenfaktor_id` it is the factor of that last age,
  `rf_table_age()`.

A start behind `ret_age_latest` still raises the core's `ValueError` with the name of the column.
On every point with `extend_term_m` = 0, with `extend_m` = 0, with `extend_m` before the valuation
month (`event_acts` false) or with `extend_m` not before the agreed start, the deferment
extension is 0 and no cell changes; no error is raised there. Point 20 carries an extension of 60
months from policy month 229, against an agreed start at policy month 324 (age 67, issue age 40),
so its start moves to policy month 384 (age 72), and its results change by design.

### The call of the annuity in the call phase

The *Abrufphase* runs from the valuation date, where `claim_status` is `call_phase`, or from the
policy month `call_from_m` (the agreed event, where it acts, `event_acts`), up to *Rentenbeginn*.
In it the policyholder may call the annuity before the agreed start. The product's override
`payout_call_mth()` gives the policy month of the call; the core's `ret_start_mth()` takes it
where it lies in the phase and before the agreed (and moved) start. The call falls on the first
policy anniversary `12k` that lies in the phase and after the valuation date, and it is not taken
before the anniversary at which the insured reaches the minimum age of the call `call_min_age`
(62 years, a row of `param_tariff_type.csv`, decision of the owner, 2026-12-01) and, where
`ret_age_earliest` is above 0, not before the anniversary at that age:

    first = duration_m_init + 1                          if claim_status = call_phase
          = max(call_from_m − 1, duration_m_init + 1)    otherwise (event acts)
    call  = 12 ⌈first / 12⌉
    call  = max( call, 12 (call_min_age − issue_age) )
    call  = max( call, 12 (ret_age_earliest − issue_age) )      where ret_age_earliest > 0

Where that anniversary does not lie before the agreed *Rentenbeginn*, the agreed start stays. The
cell returns -1 on a point with no call phase (`call_from_m` 0 and `claim_status` not
`call_phase`), or where `call_from_m` lies past (`event_acts` false); no error is raised there, and
nothing changes. The cell reads neither `ret_start_mth()` nor `payout_start_mth()`, and `ret_start_mth()`
still checks `ret_age_earliest` and `ret_age_latest`.

The payout is then struck from the capital at the call month, without a charge or discount for the
early call: the fund runs to the call month, `payout_t()` is the call, `av_annuitised(t)` converts
the share `annuitize_share` there, and the *Rentenfaktor* is read at the attained age of the call
(`rf_table_age()`, which follows `rf_start_mth()`, the core's `annuity_start_mth()`). The guaranteed
factor therefore follows the actual start, and the current factor `rentenfaktor_curr()` and the
present value of the core, `rf_curr()`, are struck at the call month. The *Rentengarantiezeit* stays
the agreed one. The *Beitragssumme* still counts the years to the agreed *Rentenbeginn*, and the
premium, the *Zuzahlung* and the account stop at the call month, because the core's phase of the
month, `claim_status_mth()`, turns `annuity` there.

**Setzung [std]:** the call is taken at the first anniversary in the phase, not before the minimum
age of 62 years and not before `ret_age_earliest` where that is stated; no charge or discount for
an early call is applied. Point 19 is in the phase (`claim_status` `call_phase`) at age 30, issue
age, so its call moves from the agreed start at policy month 444 to policy month 384 (age 62), and
its results change by design.

### The surplus of the annuity in payment

The conventional annuity struck at *Rentenbeginn* is entitled to surplus in payment. Under
`surplus_use_payout` `rentenzuwachs`, on a contract that annuitises all or part of its account
(`annuitize_share` above 0, no full capital choice), the surplus raises the annuity each year on
the anniversary of *Rentenbeginn*: the core's `payout_sur_pp_mth(t)`, which the product overrides,
is `payout_guar_pp() x ((1 + sur_ann_growth) ** j - 1)`, `j = annuity_months(t) // 12` the completed
years of payment, so there is no extra annuity in the first year of payment. The rate
`sur_ann_growth` is 0.015, a row of `param_tariff_type.csv` (decision of the owner, 2026-12-08).
The extra annuity is not guaranteed: it is the core's `claims_annuity_bonus(t)`, and
`annuity_payments(t)`, the result column `claims_annuity`, adds it to the guaranteed instalment and
the guarantee's run-off, so `payout_outgo(t)`, `net_cf(t)`, `check_net_cf_resid(t)` and
`check_benefit_funding_resid(t)` carry it. The reserve still values the guaranteed annuity alone.

Under `surplus_use_payout` `bonusrente` the surplus is the partly dynamic form (teildynamische
Form): a share `theta` = `sur_ann_theta` (0.5, a row of `param_tariff_type.csv`) of the expected
surplus raises the annuity at once as a non-guaranteed bonus annuity, and the same share times
`sur_ann_growth` sets the yearly rise. With
`sur_ann_rate` = 0.12 of the guaranteed annuity struck at *Rentenbeginn* (`payout_guar_pp()`), the core's
`payout_sur_pp_mth(t)` in a month of payment is `payout_guar_pp() x ( theta x sur_ann_rate + ((1 + theta x
sur_ann_growth) ** j - 1) )` with `j = annuity_months(t) // 12`, so the immediate bonus annuity is
`theta x sur_ann_rate x payout_guar_pp()` from the first year of payment on, and the yearly rise is
`payout_guar_pp() x ((1 + theta x sur_ann_growth) ** j - 1)`, with no rise in the first year. Like the
rise above, the bonus annuity is not guaranteed: it stands in `claims_annuity` through `claims_annuity_bonus(t)`
and the other outgo and cash-flow identities, and the reserve rates the guaranteed annuity alone. The
sur_ann_rate, the theta and the growth are decisions of the owner (2026-12-08), not established
market values.

Under `surplus_use_payout` `bonusrente_steigend` the surplus is a rising bonus annuity, not
guaranteed, paid at once from *Rentenbeginn*: the core's `payout_sur_pp_mth(t)` in a month of
payment is `payout_guar_pp() x ( sur_ann_rate x (1 + sur_ann_growth) ** j )` added to the core's
amount, with `j = annuity_months(t) // 12` the completed years of payment, so the bonus annuity is
`sur_ann_rate` (0.12) of the guaranteed annuity in the first year of payment, and it rises each year
on the anniversary of *Rentenbeginn* by `sur_ann_growth` (0.015) of itself. The guaranteed annuity
stays the same. Like the bonus annuity above, it stands in `claims_annuity` through
`claims_annuity_bonus(t)` and the other outgo and cash-flow identities, and the reserve rates the
guaranteed annuity alone.

On `none`, the neutral value, nothing changes and nothing is raised. A contract with a full capital choice has a
guaranteed annuity of 0.0 and so no rise. Where the extra annuity is 0.0 the column
`claims_annuity` is the sum it was before. Simplest choice: the rise is on the guaranteed annuity
struck at *Rentenbeginn* and does not follow the escalation `annuity_esc_rate`.

### The final surplus allotment at Rentenbeginn

The revocable final surplus (*Schlussueberschuss*, from cost surplus for example) is not in the
*Fondsguthaben*. Where the point states an entitlement, `term_bonus_pp_init` above 0, the cell
`ret_alloc_pp()` is that amount, else 0.0; it is the allotment per policy at *Rentenbeginn*, paid
from the insurer's own means. It raises the capital that is annuitised or paid: `payout_guar_pp()`,
`payout_capital_pp()` and `annuity_mth_pp()` take `(av_maturity_pp() + ret_alloc_pp())` in place of
`av_maturity_pp()`, only where `ret_alloc_pp()` is not 0.0 (so the annuity rises in the ratio
`(av_maturity_pp() + allotment) / av_maturity_pp()`, and a surplus annuity that is a share of
`payout_guar_pp()` follows). The part not annuitised is paid as capital:
`ret_alloc_strain(t) = pols_maturity(t) x ret_alloc_pp() x (1 - annuitised_share())` (with the bonus
capital of an allotted bonus annuity added to `ret_alloc_pp()` where that is not 0, see "The allotted
bonus annuity at Rentenbeginn" below), added to
`claims(t, "MATURITY")`, subtracted beside `death_strain(t)` in `net_cf(t)` and
`check_net_cf_resid(t)`, and added to `funded` in `check_benefit_funding_resid(t)` (the payment is
already in `paid` through `claims`). The annuitised part has no stream of its own: it raises the
annuity the insurer pays, `payout_outgo(t)`, and not `payout_premium(t)`. On a death or a surrender
before *Rentenbeginn* the entitlement is paid pro rata, see "The final surplus entitlement on death
and surrender" below. It is not carried forward and not credited with interest. On `term_bonus_pp_init` 0 (the neutral value) every cell keeps its old
expression. Simplest choice: the allotment is the stated amount as it stands, with no discounting
and no survival or lapse weighting beyond `pols_maturity(t)`.

### The final surplus entitlement on death and surrender

Where `term_bonus_pp_init` is above 0 (the trigger), a contract that ends before *Rentenbeginn* by
death or surrender is paid the entitlement pro rata. `ret_alloc_exit_pp(t)` is, for an exit in month
t, `ret_alloc_pp() x min(1, (duration_mth(t) + 1) / ret_start_mth())`; 0.0 where `ret_alloc_pp()` is
0.0, from `payout_t()` on, and where `ret_start_mth()` is not above 0. `ret_alloc_exit_strain(t) =
(pols_death(t) + pols_lapse(t)) x ret_alloc_exit_pp(t)`, 0.0 where that amount is 0.0. The payment is
not from the fund and is the insurer's cost: `claims(t, "DEATH")` adds `pols_death(t) x
ret_alloc_exit_pp(t)` before *Rentenbeginn* and `claims(t, "LAPSE")` adds `pols_lapse(t) x
ret_alloc_exit_pp(t)` (no *Stornoabzug* on it), each only where the amount is not 0.0.
`ret_alloc_exit_strain(t)`, where not 0.0, is subtracted in `net_cf(t)` and `check_net_cf_resid(t)`
beside `death_strain(t)` and added to `funded` in `check_benefit_funding_resid(t)` (the payment is in
`paid` through `claims`). `ret_alloc_strain(t)` is unchanged and stays the capital paid at
*Rentenbeginn*. On `term_bonus_pp_init` 0 every cell keeps its old expression. Simplest choice: the
stated amount, no discounting, no interest, the full amount paid in the last month of the deferment.

### The bonus reserve on death and surrender

Where `bonus_annuity_pp_init` is above 0 (the trigger), the bonus reserve is the customer's cover
outside the fund and a contract that ends before *Rentenbeginn* by death or surrender pays it in
full. `bonus_capital_exit_pp(t)` is 0.0 from `payout_t()` on, else `bonus_capital_ret_pp()` (the
stated `bonus_res_pp_init`, unaccumulated, or the value of the bonus annuity at the applied
*Rentenfaktor* where that is 0). `bonus_capital_exit_strain(t) = (pols_death(t) + pols_lapse(t)) x
bonus_capital_exit_pp(t)`, 0.0 where that amount is 0.0. `claims(t, "DEATH")` adds `pols_death(t) x
bonus_capital_exit_pp(t)` and `claims(t, "LAPSE")` adds `pols_lapse(t) x bonus_capital_exit_pp(t)`
(no *Stornoabzug*), each only where the amount is not 0.0, beside the final surplus entitlement.
`bonus_capital_exit_strain(t)`, where not 0.0, is subtracted in `net_cf(t)` and
`check_net_cf_resid(t)` beside `death_strain(t)` and added to `funded` in
`check_benefit_funding_resid(t)`. On `bonus_annuity_pp_init` 0 every cell keeps its old expression.
Simplest choice: the stated amount, no interest and no pro rata.

### The allotted bonus annuity at Rentenbeginn

A bonus annuity already allotted from surplus while the contract is still deferred is guaranteed
from its allotment and is not part of the *Fondsguthaben*. The point states it as
`bonus_annuity_pp_init`, a yearly amount in euros per policy; the neutral value is 0.0, and the
rule acts only where that column is above 0 (the trigger). Where it is 0.0 every cell below returns
its old value and no error is raised.

- **Annuity part.** `payout_sur_pp()` is `max(0, bonus_annuity_pp_init) / 12` a month where the share
  annuitised (`annuitised_share()`) is not 0, and 0.0 otherwise. The core's `payout_sur_inst_pp(t)`
  takes the share, the escalation and the rhythm of the annuity, so the bonus annuity is paid in the
  same way as the annuity from the *Fondsguthaben*, and only for the annuitised part. It stands in
  the column `claims_annuity` through `annuity_payments(t)`, through `claims_annuity_bonus(t)`, and
  in `payout_outgo(t)`, `net_cf(t)` and the two check cells, and not in the reserve, which rates the
  guaranteed annuity alone.
- **Capital part.** `bonus_capital_ret_pp()` is the bonus reserve per policy at *Rentenbeginn*,
  unaccumulated: the stated `bonus_res_pp_init` where that is above 0; otherwise the value of the bonus
  annuity at the applied factor, `bonus_annuity_pp_init / 12 x rf_unit / rentenfaktor_applied()`, and 0.0
  where the factor is not above 0. The capital is paid to the part not annuitised, `1 -
  annuitised_share()`, by the insurer: `ret_alloc_strain(t)` takes the sum of `ret_alloc_pp()` and
  `bonus_capital_ret_pp()` where the latter is not 0.0, and `claims(t, "MATURITY")`, `net_cf(t)`,
  `check_net_cf_resid(t)` and `check_benefit_funding_resid(t)` carry it through that cell. Where the
  whole share is annuitised the capital part is 0 and nothing is paid as capital.
- **Not annuitised with the fund.** `ret_alloc_pp()` and the annuity it buys (`payout_guar_pp()`,
  `payout_capital_pp()`, `annuity_mth_pp()`) are unchanged: the bonus reserve is not converted at the
  *Rentenfaktor* and not annuitised with the *Fondsguthaben*, because the bonus annuity is already paid.

Simplest choice: the bonus annuity is paid as the stated amount, escalated and weighted by survival
only as the core's instalments do it, with no discounting and no rise of its own; the bonus reserve is taken at
its stated value or at the factor of the point, with no interest. The annuity and the capital
rates are decisions of the model, not established market values.

### Reduction in yield

The product's defining metric, and the reason the library publishes it: on a contract with no
*Rechnungszins*, the charge stack **is** the economics. `reduction_in_yield()` is a scalar:

    gross_return_ref() = ( Π_{t=t₀..n−1} (1 + fund_return_gross_ann(t))^(1/12) )^(12 / (n − t₀)) − 1

    irr_ann() solves, by bisection on k:
       Σ_t (B(t) + Z(t)) · (1 + k)^((n − t)/12)
       − Σ_t W(t) · (1 + k)^((n − 1 − t)/12)
       + F(t₀) · (1 + k)^((n − t₀)/12)                    =  av_maturity_pp()

with both sums over `t = t₀ … n − 1`.  A premium falls at the **start** of its month and is
accumulated to the end of month `n − 1`, which is `n − t` months; a *Teilentnahme* falls at that
month's **end**, one month later, hence `n − 1 − t`.

    reduction_in_yield() = gross_return_ref() − irr_ann()

on a **single persisting contract** — no survivorship, no lapse — because a reduction in yield is
a statement about one policy's own money. The `F(t₀)` term is the *Fondsguthaben* the projection
opens with: it is zero on every new-business cell and matters only on the in-force one, where
without it the measure would credit the charge stack with money the projection never received as
premium. **It is a delib-defined measure and it is not the
statutory *Effektivkostenquote***: the German figure is aligned to the total-cost-indicator method
of Annex VI to Delegated Regulation (EU) 2017/653 over a specified recommended holding period,
and this model implements neither [R7] [REG-R31] [REG-R32]. Any level it produces is arithmetic on
delib's own [std] stack and **must never be quoted as a market figure** [R10] [R23] [R24].

### `result_cf()` and the published identities

`result_cf()` returns a DataFrame indexed by `t` (`index.name == "t"`), contiguous over
`range(t_start(), proj_len())` — so `index[-1] == proj_len() − 1` — with these columns in this
order:

    pols_if, premiums, prem_to_av, charge_acq, charge_admin_prem, charge_admin_fund,
    charge_policy_fee, charge_risk, stornoabzug, withdrawals, claims_death, claims_lapse,
    claims_maturity, av_releases, death_strain, expenses, commissions, net_cf, liability_cf

`pols_if` is first and `pols_if(t_start()) == pols_if_init()` exactly. Every flow on row `t` is
weighted by that row's `pols_if`, so dividing a flow by it recovers the per-policy amount; the
end-of-month count is `pols_if_at(t, "AFT_DECR")`, and the closing fund of the surviving cohort is
`av_pp(t+1) × pols_if(t+1)`, not `av_at(t, ·)`.

**The result columns of the schema build.** Behind the columns above, `result_cf()` carries fourteen further columns, in this order: `res_tariff`, `zzr`, `claims_rider`, `claims_annuity`, `fees_event`, `av_conv`, `av_guard`, `guar_value`, `guar_shortfall`, `surplus_credit`, `kickback_cf`, `guarantee_fee`, `annuity_guar_pp` and `annuity_curr_pp`. They are the result columns the schema of the result tables gives this product class (`docs/vorbau.md`), and **every one but `guarantee_fee` is zero in every month**: no formula computes them yet. `guarantee_fee` is the *Garantiegebühr* of the month on the in-force book, `G(t) · pols_if(t)`, zero where `guarantee_fee_ann` is 0. It is already taken inside `charge_admin_fund`, which enters `net_cf` and the checks, so it is **not** added to any sum. None of the others enters `claims`, `net_cf`, `liability_cf` or a `check_*` identity, and a sum over the frame's months adds zero for each. `res_tariff`, `zzr`, `claims_rider`, `claims_annuity` and `fees_event` are cells of the core, which holds the result quantities several product classes carry (`docs/core.md`, "The outputs and checks"); `av_conv`, `av_guard`, `guar_value`, `guar_shortfall`, `surplus_credit`, `kickback_cf`, `guarantee_fee`, `annuity_guar_pp` and `annuity_curr_pp` are cells of this tariff alone, and the schema gives their names only; the description below is set right against the catalogue of the class the schema cites (`docs/vorbau.md`, "What stays open"). `res_tariff`, `zzr`, `av_conv`, `av_guard`, `guar_value`, `guar_shortfall`, `annuity_guar_pp` and `annuity_curr_pp` are balances or counts and not flows; how an annual view takes them is settled by the commit that first computes one. The cell behind the column `annuity_guar_pp` is `annuity_rf_guar_pp(t)`, since `annuity_guar_pp` is the name of a model point column too; every other of the fourteen cells has the name of its column. The columns the frame had before keep their names and their order.

| Column | The quantity it is to hold; zero until a formula computes it |
|---|---|
| `res_tariff` | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | The *Zinszusatzreserve* at month t |
| `claims_rider` | The benefits of the riders (*Zusatzbausteine*) in month t |
| `claims_annuity` | The annuity payments of month t |
| `fees_event` | The fees charged per event in month t |
| `av_conv` | The conventional pot of the account at month t |
| `av_guard` | The pot of the account in the *Wertsicherungsfonds*, the protected fund of the dynamic hybrid, at month t |
| `guar_value` | The level of the guarantee (*Garantiestand*) at month t |
| `guar_shortfall` | The amount by which the account lies below the present value of the guarantee at month t |
| `surplus_credit` | The surplus credited to the account in month t |
| `kickback_cf` | The refunds of the fund companies (*Rückvergütung*) of month t: `kickback_pp(t) · pols_if(t)`, with `kickback_pp(t) = kickback_ann / 12 · B(t)`, `B(t)` the *Fondsguthaben* at `BEF_CHARGE` of the funds with rows in `fund_table.csv`; 0 on the neutral `composite`. It is income of `net_cf` and is kept whole by the insurer |
| `guarantee_fee` | The guarantee fee charged in month t on the in-force book, `G(t) · pols_if(t)`; part of `charge_admin_fund`, not a sum term |
| `annuity_guar_pp` | The annuity per policy by the guaranteed annuity factor at month t, a state of the conversion |
| `annuity_curr_pp` | The annuity per policy by the current annuity factor at month t, a state of the conversion |

Seven `check_*()` cells are published, each a `bool` over all `t` with a per-`t`
`check_*_resid(t)` companion:

| Check | Identity |
|---|---|
| `check_net_cf()` | **delib ruling 1.** `net_cf = charge_acq + charge_admin_prem + charge_admin_fund + charge_policy_fee + charge_risk + stornoabzug + kickback_cf − expenses − commissions − death_strain`, to `check_tol` times the larger of 1 and the month's `abs(net_cf(t))` |
| `check_prem_split()` | `premiums = prem_to_av + charge_acq + charge_admin_prem` — the *Beitragsverrechnung* closes |
| `check_units_roll_fwd()` | `units_pp(t+1) = units_pp(t) + units_bought_pp(t) − units_cancelled_pp(t)` — no price term |
| `check_av_roll_fwd()` | `F_BEF_DECR(t) = (F(t) + A(t))·(1 + i(t)) − charges − W(t)` — the price term, once |
| `check_benefit_funding()` | `claims_death + claims_lapse + claims_maturity + withdrawals + stornoabzug = av_releases + death_strain` |
| `check_pols_roll_fwd()` | `pols_if(t) = pols_death + pols_lapse + pols_maturity + pols_if(t+1)` |
| `check_acq_charge()` | `cum_charge_acq_pp(t)` equals the instalments elapsed × the instalment, and the total equals `charge_acq_bsum_once × beitragssumme()` exactly |

`check_units_roll_fwd()` and `check_av_roll_fwd()` look redundant and are not: the unit identity
has **no price term at all**, so it fails if a charge is taken in euro without cancelling the
matching units, while the account identity carries the return and fails if the price is applied
at the wrong point in the month. An implementation can pass either alone.

### Monthly processing order

For `t = t₀ … n − 1`, in this order:

1. Advance `y(t)`, `x(t)`; read the charge row, the scenario row, `qᴵ(t)`, `q(t)` and `w(t)`.
2. Open the month: `u(t)` units, `F(t) = u(t)·p_open(t)`.
3. **Premium in advance.** `B(t)` if a premium is due (not after `prem_term_y`, not from
   `pup_month`), plus any `Z(t)`. Update `C(t) = C(t−1) + B(t) + Z(t)`, seeded inside the
   frame's own first month as `C(t₀) = prem_cum_pp_init + B(t₀) + Z(t₀)` — there is no `t₀ − 1`
   to read on a new-business cell, where `t₀ = 0`. `cum_charge_acq_pp` is seeded the same way.
4. **Withhold**, in order: the acquisition instalment `α(t)`, then `β·B(t)`. The remainder is
   `A(t)`.
5. **Buy units** at the opening price: `Δu(t) = A(t)/p_open(t)`.
6. **Investment return.** `p(t) = p_open(t)·(1 + i(t))`; unit count unchanged; strike
   `F_BEF_CHARGE(t)`.
7. **Cancel units for the fund-based admin charge** `γₘ · F_BEF_CHARGE(t)`, and for the
   *Garantiegebühr* `G(t)` where `g > 0`, at the same moment and on the same base: both are
   the one `charge_admin_fund_pp(t)`.
8. **Cancel units for the *Stückkosten*** `SK`, floored at the remaining balance.
9. **Settle any *Teilentnahme*** `W(t)`, floored at the remaining balance.
10. **Observe** `D(t)` and `K(t) = max(D(t) − F_AFT_WD(t), 0)`.
11. **Cancel units for the *Risikobeitrag*** `qᴵ(t)·K(t)`, floored at the remaining balance.
12. **Decrements at the end of the month**, deaths before lapses; at `t = n − 1`,
    `w(n − 1) = 0` and the survivors are booked as `pols_maturity(n − 1)`.
13. **Book the benefits** at `F_BEF_DECR(t)` plus `K(t)` on a death, less `σ` on a lapse.
14. **Roll forward** `u(t+1)` and `l(t+1)`.
15. **Extract the non-unit row** and accumulate `net_cf(t)`.

At `t = n − 1` the units are cancelled, `av_maturity_pp()` is struck and `annuity_mth_pp()` is
published. There is no `t = n` row.

---

## Known modeling pitfalls

These are the specific ways an implementation of *this* product looks right and is wrong. Each
one becomes a test.

1. **Netting the fund-based charge out of the premium instead of cancelling units.** A model that
   deducts `γ` from the *Beitrag* gives the right answer while premiums are paid and the wrong
   answer the moment they stop. Assert that on model point 7 `charge_admin_fund(t) > 0` and
   `charge_policy_fee(t) > 0` at every `t ≥ 120`, where `premiums(t) = 0`.
2. **Charging the fund's TER as a policy charge.** It is inside the unit price [R7] [REG-R32]:
   charging it explicitly double-counts, ignoring it overstates the return. Assert
   `unit_price(t)/unit_price_open(t) = (1 + gross − ter)^(1/12)` exactly on `base`, and that no
   `charge_*` column contains a TER term.
3. **Pricing the *Risikobeitrag* on the annuity table.** The death charge is priced on a **death**
   table, DAV 2008 T [R17] [REG-R48] (DAV 1994 T for the generations 2000, 2005 and 2007); the
   conversion guarantee rests on DAV 2004 R [R16]
   [REG-R49]. Assert that `mort_rate_tariff_at_age` reads the death table `dav2008t_proxy` of
   the table factory (`dav1994t_proxy` for the generations 2000, 2005 and 2007, through `mort_table_access`)
   and `rentenfaktor_guar` reads `rentenfaktor_table.csv`, and that no cells
   reads both. The annuity role reads `dav2004r_proxy` (the row `annuity_mort_table`), not the death
   table, from *Rentenbeginn* on; a cell that read the annuity table in the accumulation phase is the error.
4. **Using one mortality basis for the charge and for the decrement.** That makes the
   *Risikoergebnis* identically zero and deletes the mechanic. Assert that `mort_rate(t)` lies
   below `mort_rate_tariff(t)` in every month and that `Σ charge_risk − Σ death_strain` is
   strictly positive on the anchor. It is no fixed share of the charge: the tariff rate is the
   unisex blend and the best estimate 0.75 of the own sex's rate, so the anchor, a man, keeps
   14.19 % of its *Risikobeitrag* and a woman about 36 %.
5. **Mixing the monthly conversions.** `qᴵ` and `q` must use the same split, or the model
   manufactures a risk result out of a rounding convention: at `q = 0.001048`, `q/12 = 0.00008735`
   against `1 − (1−q)^(1/12) = 0.00008739`, a 0.05 % difference that lands entirely in the risk
   result and grows with `q`. Assert `mort_rate_mth(t) = mort_rate(t)/12` and
   `lapse_rate_mth(t) = 1 − (1 − lapse_rate(t))^(1/12)`, and that `lapse_rate_mth < lapse_rate`
   wherever the annual rate is positive.
6. **Forgetting to floor the net amount at risk at zero.** `max(D − F, 0)`, not `D − F`. Without
   the floor the contract pays the insurer a negative charge in every month the fund is above the
   floor, and the death strain turns negative — the model silently books the fund's growth as
   insurance profit. Assert `nar_pp(t) ≥ 0` at every `t`, and that on model points 2 and 13
   (`death_benefit_form = account`) `charge_risk(t) = 0.00` at every `t`.
7. **Running the acquisition instalment past its window, or spreading it over sixty months when
   the premium term is shorter.** Assert that the **instalment** is zero for `t ≥ 60` on every
   model point, and that on model point 12 the instalment count is **24**, not 60. Two
   exceptions have to be stated rather than asserted away, and both follow from the `α(t)`
   definition above: `charge_acq(120)` is non-zero on model point 9, where the *Zuzahlung*
   pays 2.50 % *Zuzahlungskosten* — 500.00 per policy — which this model books in
   `charge_acq`; and `Σ charge_acq_pp = charge_acq_bsum_once × beitragssumme()` holds on eleven points of the tariff
   but not on point 6, where the in-force frame opens past the window (0.00 against 2,775.00,
   which is pitfall 8), nor on point 9, where the *Zuzahlungskosten* make it 3,380.00 against
   2,880.00.
8. **Charging an in-force model point again for acquisition.** Model point 6 opens at `t = 96`.
   Assert `charge_acq(t) = 0` at every projected `t` **and** that `commissions(96)` contains no
   *Abschlussprovision* and `expenses(96)` no issue expense — the whole of the difference
   between it and a new-business cell.
9. **Letting the *Beitragssumme* follow the premiums actually paid.** `S` is the sum of premiums
   **payable**, at the **initial** level; it does not shrink on lapse or *Beitragsfreistellung*
   and does not grow with a *Beitragsdynamik* increment [R12] [REG-R16]. Assert `beitragssumme()`
   is invariant to `pup_month`, to `lapse_rate` and to `dyn_rate`.
10. **Conflating *Storno* with *Beitragsfreistellung*.** They are two different things: one is an
    exit paying the *Rückkaufswert*, the other a change of state paying nothing [R2] [R3]
    [REG-R28]. Assert that on model point 7 `pols_if` is continuous across `t = 120` while
    `premiums` steps to zero and the unit-side charges continue.
11. **Inventing a *Rückkaufswert* formula.** The *Zeitwert* of a pure unit-linked contract **is**
    the *Fondsguthaben*: no discounting, no *Rechnungszins*, no mortality basis, no *Zillmerung*
    residue, no second-basis *Mindestrückkaufswert* [R1] [REG-R28]. Assert
    `claims_lapse(t) = pols_lapse(t) × av_pp_at(t, "BEF_DECR")` exactly wherever `σ = 0`.
12. **Building the *Stornoabzug* out of unamortised acquisition costs.** § 169 Abs. 5 VVG makes
    exactly that deduction ineffective and puts the burden of proof on the insurer [R1] [REG-R28]
    [REG-R36]. Assert `stornoabzug(t) = σ × pols_lapse(t) × av_pp_at(t, "BEF_DECR")` and that it
    is **not** a function of `zillmer_amount() − cum_charge_acq_pp(t)`.
13. **Booking the whole *Fondsguthaben* as an insurer outgo.** `net_cf` is the non-unit stream;
    the fund is the policyholder's money passing through. Assert `check_benefit_funding()` and
    `check_net_cf()`, and that no account-value benefit appears inside `net_cf`.
14. **Getting the age at *Rentenbeginn* off by one.** `age(proj_len() − 1) = ret_age − 1`,
    because the annuity begins at the **end** of that month. Assert exactly that, and that
    `rentenfaktor_guar()` is read at `ret_age`: on the anchor 25.00 at 67, not 24.45 at 66.
15. **Applying only the guaranteed *Rentenfaktor*.** The rule is `max(guaranteed, current)`
    [S4] [R22]. Assert equality on the anchor and, on model point 13,
    `rentenfaktor_applied() = rentenfaktor_curr() = 1.12 × rentenfaktor_guar()`.
16. **Re-applying a *Ratenzahlungszuschlag*.** `prem_charged_inst_level_pp` is the instalment the policy states and
    already contains whatever loading the tariff applied. Assert `premiums(t) = prem_charged_inst_level_pp ×
    pols_if(t)` exactly in a premium month on model points 3, 4 and 5, and `0.00` in the
    intervening months.
17. **Letting the *Beitragsrückgewähr* base be the premiums invested rather than the premiums
    paid.** Assert `prem_cum_end_pp(59) = 12,000.00` on the anchor — 60 × 200.00 — against
    `Σ_{t<60} prem_to_av_pp(t)`, which is 9,720.00, a 19 % understatement of the death benefit.
18. **Letting a fixed charge drive the fund negative.** The *Stückkosten* and the *Risikobeitrag*
    are floored at the remaining balance **[std]**. Assert `av_pp_at(t, τ) ≥ 0` at every `t` and
    every timing on every model point, and that no shipped point actually triggers a floor.

---

## Policyholder behavior modeling

All formulas are **[std]** reference constructions. There is no German calibration evidence for
any of them, and the research file's gaps register records that as gaps 18 and 19.

- **Base lapse [std].** The duration table above: 6 % p.a. in years 1–5, 3 % thereafter, dipping
  to 2 % in years 11–12. The front-loading is a structural inference from the exit terms — the
  acquisition charge is being taken, the value is furthest below premiums paid, and § 168 VVG
  makes the exit near-frictionless [R1] [R2] [REG-R28] — not an observation.
- **The tax-threshold step [std].** A ×2.5 multiplier for twelve months from the later of duration
  12 and attained age 62 [R20] [REG-R45]. This is the one behavioural feature the cross-product
  reference library actively requires of every German Schicht-3 model, and the reason is that a
  lapse assumption flat in duration ignores the strongest single driver of German surrender
  behaviour. Keying it on duration alone is pitfall 5's twin: on the anchor cell duration 12
  arrives fourteen years before the tax benefit does.
- **Dynamic lapse [std], off in the base run.** Unit-linked lapse is market-sensitive, because
  the exit is at fund value on short notice. The reference module raises the rate when the
  contract is under water against the premiums paid:

      lapse_dyn_add(t) = lapse_dyn_beta × max( 0, 1 − av_pp(t) / prem_cum_end_pp(t) )

  with `lapse_dyn_beta = 0` in the base run and **0.15** as the reference value. Switched on, it
  bites hardest on model point 12, whose stress path leaves the fund far below premiums paid for
  years, and it introduces a feedback the deterministic run only samples once: a falling fund
  raises lapse, which removes the policies whose charges would have recovered the acquisition
  cost.
- ***Beitragsfreistellung* is a model-point election, not a cohort decrement, and that is a
  deliberate limitation.** A paid-up policy's fund and its *Beitragsrückgewähr* base both depend
  on the month it went paid-up, so a cohort-level paid-up rate would need one sub-cohort per
  month — a two-dimensional recursion over 360 months for a second-order effect. The model
  therefore carries `pup_m` on the model point and reproduces the mechanic exactly on one
  cell (point 7) rather than approximately on all of them. A **[std]** paid-up rate of **1 % p.a.**
  is what a cohort implementation would use; it is recorded and **not implemented**, and omitting
  it biases the projected charge income **upward**, because a paid-up contract stops paying the
  premium-based charges.
- **What the model deliberately does not do.** No *Kapitalwahlrecht* take-up rate: the base run
  annuitises, which is a modelling choice made so that the *Rentenfaktor* is the thing the worked
  example demonstrates, and **not** an estimate of behaviour — no take-up rate was established
  anywhere [R20]. The *Abrufphase* is modelled as a call at the first anniversary in the phase, not
  before the minimum age of the call (section "The call of the annuity in the call phase"); no
  early-call charge or discount is applied, which is a **[std]** setting. No *Widerruf* decrement: the 30-day window sits inside
  the year-1 lapse rate [R6] [REG-R23]. No *Fondswechsel* behaviour beyond the
  *Ablaufmanagement* glide.

---

## Worked example

**Configuration.** Model point 1, the anchor cell of `model_point_table.csv`:
`policy_id = DE-FRV-0001`; `sex = M` (the best-estimate death rate is a man's; the tariff is
unisex [REG-R34], so the *Risikobeitrag* does not read it);
`issue_age = 37`; `duration_m_init = 0`, so `t_start() = 0`; `pols_if_init = 1.0`;
`ret_age = 67`, so `proj_len() = 12 × (67 − 37) = 360` months and the frame is
`t = 0 … 359`;
`prem_form = regular`; `prem_charged_inst_level_pp = 200.00 EUR`; `prem_freq = monthly`; `prem_term_m = 360`, 30 years;
`dyn_rate = 0.00`; `pup_m = 0`; `death_benefit_form = premium_refund`, so `db_pct` and `sum_assured` are
unused; `cost_group = std_gross`; `scenario_id = base`; `rentenfaktor_id = std_2026`;
`unit_price_init = 100.00 EUR`; `fund_units_init = 0.0`; `prem_cum_pp_init = 0.00 EUR`;
`topup_m = 0`, `topup_amount = 0.00`; `wd_m = 0`, `wd_amount = 0.00`;
`glide_rule_id = none`; `kapitalwahl = False`. Hence `beitragssumme() = 200.00 × 12 × 30 =
72 000,00 €`, the acquisition charge at the cap is `0.025 × 72 000 = 1 800,00 €`, and the
instalment is `1 800,00 / 60 = 30,00 € per month` — **15 % of each of the first 60 premiums,
`t = 0 … 59`, and nothing from `t = 60`**.

**Assumptions, each tagged.** *Charges*, from row `std_gross` of `charge_table.csv`, every level
**[std]** except where noted: acquisition rate `charge_acq_bsum_once = 2.50 %` of the *Beitragssumme*, which
is the *Höchstzillmersatz* [R12] [REG-R16] and, as it happens, the rate one real tariff charges
[S15] (for the generations 2000, 2005, 2007, 2008, 2012 and 2013 on `std_gross` and `std_high` the rate is 4.00 % of the *Beitragssumme*, the rows of `charge_table.csv` carrying their generation; this exceeds the 25 ‰ *Höchstzillmersatz* that the rate is said to sit at, and the rule sets it regardless), spread over the tariff's `acq_spread_years = 5`, a row of `param_tariff_type.csv`, set equal to the § 169 Abs. 3 VVG floor `surr_spread_years`
[R1] [REG-R28], which a real tariff applies to only *part* of its acquisition cost, taking the
rest as a percentage of every premium for the whole term [S2]; premium-based admin
`charge_admin_prem_inst = 4.00 %` of each gross *Beitrag*, against 6,90 % observed [S15]; fund-based admin
`charge_admin_av_ann = 0.30 % p.a.`, taken monthly as `gamma_rate_mth = 0.30 %/12 = 0.025 %` of the
*Fondsguthaben*; *Stückkosten* `charge_admin_pp_mth = 3.00 €` per month, taken by cancelling units;
*Zuzahlungskosten* `charge_acq_sp_once = 2.50 %` (not exercised on this cell);
*Stornoabzug* `stornoabzug_rate = 0.00 %` [R1] [REG-R28]. *Fund*, from row `base` of
`fund_scenario_table.csv`: gross return `5.00 % p.a.` **[std]**, fund `TER = 0.45 % p.a.`
**[std]**, so `fund_return_net_ann = 4.55 % p.a.` and `fund_return_net_mth = (1.0455)^(1/12) − 1
= 0.371482 % per month`; *Kickback* credited back `0.00 %` **[std]**; no *Ablaufmanagement* glide.
*Mortality*: the tariff basis is the **[std]** first-order death proxy `dav2008t_proxy` of the
table factory, the row `mort_table`, blended 50/50 over the sexes (`unisex_mix_male = 0.5`):
`mort_rate_tariff_at_age(x) = 0.5 × q(M, x) + 0.5 × q(F, x)`, with `q(M, 37) = 0.001200000` and
`q(F, 37) = 0.000896289`. It stands for whichever first-order death
table a carrier uses — DAV 2008 T is the modern one [R17] [REG-R48]; the one fondsgebundene tariff
whose bases could be read prices its *Risikobeiträge* on 65 % of DAV 1994 T [S2] — so
`mort_rate_tariff(0) = 0.001048144` and `mort_rate_tariff_mth(0) = 0.001048144/12 = 0.00008735`; the
best-estimate decrement is `mort_be_factor = 0.75` **[std]** times the man's table rate, so
`mort_rate(0) = 0.75 × 0.0012 = 0.00090` and `mort_rate_mth(0) = 0.000075`. *Lapse*, all **[std]**: `lapse_rate_base` 6.0 % p.a. in policy
years 1–5, 3.0 % in 6–10, 2.0 % in 11–12 and 3.0 % from 13, converted as
`lapse_rate_mth = 1 − (1 − lapse_rate)^(1/12)` — 0.514301 % monthly at 6 % and 0.253505 % at 3 %;
the tax step `lapse_tax_step = 2.5` applies in policy year 26 (`t = 300 … 311`), the year in which
attained age 62 is reached and duration 12 is long past [R20] [REG-R45], giving 7.5 % p.a. and
0.647574 % monthly there; `lapse_cap = 40 %`; `lapse_dyn_beta = 0` (module off);
`lapse_rate_mth(359) = 0`, because the end of month `t = 359` is *Rentenbeginn*. *Expenses*, all
**[std]**: acquisition commission `comm_acq_bsum_once = 2.50 %` of the *Beitragssumme* = 1 800,00 €
plus `expense_acq_pp_once = 200,00 €`, both at `t = 0`; maintenance `expense_admin_pp_mth = 4,00 €` per
month inflating at `expense_infl = 2.0 % p.a.` as `4.00 × 1.02^(t/12)`; renewal commission
`comm_renew_prem_inst = 1.5 %` of each gross premium; `expense_claim_pp_once = 150,00 €` per death;
`expense_surr_pp_once = 50,00 €` per surrender; `expense_conv_pp_once = 100,00 €` at *Rentenbeginn*.
*Conversion*: `rentenfaktor_guar(67) = 25.00` and `rentenfaktor_curr(67) = 25.00` from row
`std_2026`, both **[std]** and derived from `T_eff(67) = 33.3333` at a 0 % *Rechnungszins*
[S10] [R16] [R22] [REG-R49], so `rentenfaktor_applied() = 25.00`. No *Überschussbeteiligung*, no
*Zuzahlung*, no *Teilentnahme*, no *Beitragsdynamik*, no behaviour modules.

360 months is far too long to print in full, so the table below shows a representative set
of months — the first six, `t = 0 … 5`, which are the *Beitragsverrechnung* in detail;
`t = 11`, `23` and `58–60`, which straddle the acquisition-charge cliff; `t = 119` and `239`;
`t = 299–300`, which straddle the tax-threshold lapse step; and `t = 358–359`, the last two —
together with the full-precision totals over all 360 months. Totals are summed at full precision and then rounded, not summed from
the rounded cells. Money is shown to the cent, `pols_if` and unit counts to six decimals.

### The table

Three panels of the same projection. **Every figure is the model's own output**, rounded
for printing only; the `Total` row is the sum over all 360 months **at full precision, then
rounded**. Panel A carries the full month list; Panels B and C carry a subset of it, the
intermediate months adding nothing to either.

**Panel A — the non-unit ledger.** `stornoabzug` and `withdrawals` are 0.00 in every month
of this cell — the composite tariff has no *Stornoabzug* and this model point takes no
*Teilentnahme* — and are omitted here, though still published as columns, because a zero
column states a product fact where a missing one would hide it.

| t | pols_if | premiums | prem_to_av | charge_acq | charge_admin_prem | charge_admin_fund | charge_policy_fee | charge_risk | expenses | commissions | net_cf |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1.000000 | 200.00 | 162.00 | 30.00 | 8.00 | 0.04 | 3.00 | 0.00 | 204.27 | 1,803.00 | -1,966.23 |
| 1 | 0.994782 | 198.96 | 161.15 | 29.84 | 7.96 | 0.08 | 2.98 | 0.01 | 4.25 | 2.98 | 33.63 |
| 2 | 0.989592 | 197.92 | 160.31 | 29.69 | 7.92 | 0.12 | 2.97 | 0.01 | 4.24 | 2.97 | 33.49 |
| 3 | 0.984429 | 196.89 | 159.48 | 29.53 | 7.88 | 0.16 | 2.95 | 0.01 | 4.22 | 2.95 | 33.35 |
| 4 | 0.979292 | 195.86 | 158.65 | 29.38 | 7.83 | 0.20 | 2.94 | 0.02 | 4.21 | 2.94 | 33.21 |
| 5 | 0.974183 | 194.84 | 157.82 | 29.23 | 7.79 | 0.24 | 2.92 | 0.02 | 4.19 | 2.92 | 33.07 |
| 11 | 0.944080 | 188.82 | 152.94 | 28.32 | 7.55 | 0.46 | 2.83 | 0.04 | 4.10 | 2.83 | 32.24 |
| 23 | 0.886577 | 177.32 | 143.63 | 26.60 | 7.09 | 0.88 | 2.66 | 0.07 | 3.92 | 2.66 | 30.66 |
| 58 | 0.737735 | 147.55 | 119.51 | 22.13 | 5.90 | 1.92 | 2.21 | 0.12 | 3.45 | 2.21 | 26.53 |
| 59 | 0.733865 | 146.77 | 118.89 | 22.02 | 5.87 | 1.95 | 2.20 | 0.12 | 3.44 | 2.20 | 26.42 |
| 60 | 0.730016 | 146.00 | 140.16 | 0.00 | 5.84 | 1.98 | 2.19 | 0.13 | 3.33 | 2.19 | 4.51 |
| 119 | 0.623541 | 124.71 | 119.72 | 0.00 | 4.99 | 4.00 | 1.87 | 0.00 | 3.13 | 1.87 | 5.86 |
| 239 | 0.454650 | 90.93 | 87.29 | 0.00 | 3.64 | 7.62 | 1.36 | 0.00 | 2.78 | 1.36 | 8.48 |
| 299 | 0.378584 | 75.72 | 72.69 | 0.00 | 3.03 | 9.01 | 1.14 | 0.00 | 2.56 | 1.14 | 9.47 |
| 300 | 0.377392 | 75.48 | 72.46 | 0.00 | 3.02 | 9.03 | 1.13 | 0.00 | 2.64 | 1.13 | 9.41 |
| 358 | 0.296210 | 59.24 | 56.87 | 0.00 | 2.37 | 9.56 | 0.89 | 0.00 | 2.22 | 0.89 | 9.71 |
| 359 | 0.295168 | 59.03 | 56.67 | 0.00 | 2.36 | 9.57 | 0.89 | 0.00 | 31.67 | 0.89 | -19.73 |
| **Total** | **201.566577** | **40,313.32** | **37,152.18** | **1,548.61** | **1,612.53** | **2,007.97** | **604.70** | **7.26** | **1,312.54** | **2,404.70** | **2,057.60** |

**Panel B — the benefits, and what funds them.** All of these are paid by cancelling the
policyholder's own units, so none enters `net_cf`; only `death_strain` — the *riskiertes
Kapital* the insurer funds — crosses the unit / non-unit boundary. `liability_cf` is
`net_cf` outgo-positive.

| t | claims_death | claims_lapse | claims_maturity | av_releases | death_strain | liability_cf |
|---|---|---|---|---|---|---|
| 0 | 0.01 | 0.82 | 0.00 | 0.83 | 0.00 | 1,966.23 |
| 1 | 0.03 | 1.64 | 0.00 | 1.66 | 0.01 | -33.63 |
| 5 | 0.09 | 4.84 | 0.00 | 4.91 | 0.02 | -33.07 |
| 11 | 0.17 | 9.47 | 0.00 | 9.61 | 0.03 | -32.24 |
| 23 | 0.35 | 18.17 | 0.00 | 18.46 | 0.06 | -30.66 |
| 59 | 0.91 | 40.06 | 0.00 | 40.86 | 0.11 | -26.42 |
| 60 | 1.00 | 20.06 | 0.00 | 20.95 | 0.11 | -4.51 |
| 119 | 2.53 | 40.59 | 0.00 | 43.12 | 0.00 | -5.86 |
| 239 | 11.84 | 77.25 | 0.00 | 89.09 | 0.00 | -8.48 |
| 300 | 24.45 | 233.61 | 0.00 | 258.06 | 0.00 | -9.41 |
| 358 | 37.67 | 96.82 | 0.00 | 134.48 | 0.00 | -9.71 |
| 359 | 37.72 | 0.00 | 38,244.00 | 38,281.72 | 0.00 | 19.73 |
| **Total** | **3,783.48** | **22,237.54** | **38,244.00** | **64,258.79** | **6.23** | **-2,057.60** |

**Panel C — the *Fondsguthaben*, per policy.** The unit side, which Panel A weights by
`pols_if`. `av_pp_at(t, "AFT_WD")` equals `av_pp_at(t, "AFT_CHARGE")` throughout, there
being no *Teilentnahme*, and is omitted. `t = 93` and `94` are added to the list because
they straddle the month the fund overtakes the premiums paid and the *Risikobeitrag* falls
to zero for the rest of the contract. Balances have no total, being balances.

| t | unit_price | units_pp | av_pp | av BEF_CHARGE | av AFT_CHARGE | av BEF_DECR | prem_cum_end_pp | nar_pp | lapse_rate_mth | mort_rate_mth |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 100.371482 | 0.000000 | 0.00 | 162.60 | 159.56 | 159.56 | 200.00 | 40.44 | 0.00514301 | 0.00007500 |
| 1 | 100.744344 | 1.589671 | 159.56 | 322.75 | 319.67 | 319.66 | 400.00 | 80.33 | 0.00514301 | 0.00007500 |
| 5 | 102.249694 | 7.885440 | 803.30 | 968.89 | 965.64 | 965.62 | 1,200.00 | 234.36 | 0.00514301 | 0.00007500 |
| 59 | 124.916609 | 83.718765 | 10,419.16 | 10,620.47 | 10,614.81 | 10,614.64 | 12,000.00 | 1,385.19 | 0.00514301 | 0.00010343 |
| 60 | 125.380652 | 84.973840 | 10,614.64 | 10,846.79 | 10,841.08 | 10,840.90 | 12,200.00 | 1,358.92 | 0.00253505 | 0.00011239 |
| 93 | 141.700579 | 131.130007 | 18,512.43 | 18,773.91 | 18,766.22 | 18,766.21 | 18,800.00 | 33.78 | 0.00253505 | 0.00013311 |
| 94 | 142.226971 | 132.435679 | 18,766.21 | 19,028.64 | 19,020.88 | 19,020.88 | 19,000.00 | 0.00 | 0.00253505 | 0.00013311 |
| 239 | 243.489783 | 274.663780 | 66,630.30 | 67,070.54 | 67,050.77 | 67,050.77 | 48,000.00 | 0.00 | 0.00253505 | 0.00038835 |
| 358 | 378.539129 | 340.520764 | 128,423.36 | 129,093.15 | 129,057.87 | 129,057.87 | 71,800.00 | 0.00 | 0.00253505 | 0.00098536 |
| 359 | 379.945333 | 340.936679 | 129,057.87 | 129,730.01 | 129,694.58 | 129,694.58 | 72,000.00 | 0.00 | 0.00000000 | 0.00098536 |

**Where the totals differ from summing the rounded cells.** Rounding each of the 360 cells
to the cent and then adding changes sixteen of the nineteen column totals, by one to eleven
cents: `charge_admin_fund` 2,007.86 against 2,007.97, `premiums` 40,313.27 against
40,313.32, `charge_risk` 7.21 against 7.26, `net_cf` 2,057.64 against 2,057.60, `pols_if`
201.566572 against 201.566577. Against the size of the total the gap is worst where the cells
are smallest — `charge_risk` and `death_strain` are a few cents a month while there is a
*riskiertes Kapital* and nothing afterwards — which is why the rule is to sum first and round
afterwards.

### Independent checks

Three rebuilds of cells in the table **a different way**, from the parameters rather than
from the recursion, and then the identities that close.

**1. The inception month `t = 0`, from the tariff alone.** *Beitragssumme* 200.00 x 12 x 30 = 72,000.00;
acquisition charge 2.50 % of it = 1,800.00; over 60 instalments = **30.00 a month**, which
is 15 % of each premium. Premium admin 4.00 % x 200.00 = **8.00**. The *Anlagebeitrag* is
200.00 - 30.00 - 8.00 = **162.00** and at the opening *Anteilspreis* of 100.00 buys
**1.620000 units**. The month's return is (1.0455)^(1/12) - 1 = 0.0037148195588312, so the
price closes at 100.371481956 and the fund at 1.62 x 100.371481956 = **162.601800769**.
*Gammakosten* 0.0030/12 x 162.601800769 = **0.040650450**; *Stückkosten* **3.000000000**;
fund **159.561150318**. The *Beitragsrückgewähr* floor is the premium paid, 200.00, so the
*riskiertes Kapital* is **40.438849682**. The tariff rate at 37 is the blend
0.5 x 0.001200000000 + 0.5 x 0.000896288505 = 0.001048144252, so the *Risikobeitrag* is
0.001048144252/12 x 40.438849682 =
**0.003532146**. The month closes at **159.557618173** — Panel C's `av BEF_DECR` at t = 0,
159.56 — and 159.557618173 / 100.371481956 = **1.589671 units**, Panel C's `units_pp` at
t = 1. Nine decimals are carried here because six do not close the chain: the *Gammakosten*
at 0.040650 would leave 159.561151.

**2. `t = 60` — the cliff, and the risk charge at a second age.** The acquisition instalment
has stopped, so the *Anlagebeitrag* is 200.00 - 8.00 = **192.00**, up from 162.00, and
`charge_acq` is 0.00. Opening fund 10,614.643990 plus 192.00, times 1.0037148195588312, is
**10,846.788722828**; less 0.00025 x that = 2.711697181 and 3.00 gives **10,841.077025647**.
The attained age is 37 + 5 = **42**, so the tariff rate is the blend
0.5 x 0.001798299800 + 0.5 x 0.001345800000 =
**0.001572050** and its twelfth 0.000131004158. Premiums paid are 61 x 200.00 = 12,200.00,
so the *riskiertes Kapital* is **1,358.922974353** and the *Risikobeitrag* **0.178024560**;
weighted by `pols_if(60) = 0.73001551` that is **0.12996069**, Panel A's 0.13. The same row
carries a second step: `claims_lapse` halves from 40.06 to 20.06, because `t = 60` opens
policy year 6 and the lapse rate drops from 6.0 % to 3.0 %, the monthly rate from
0.514301 % to 0.253505 %.

**3. The reduction in yield, as a savings account.** Accumulate 200.00 a month for 360
months at the model's own IRR of **3.6590232 % p.a.**, monthly factor
(1.036590232)^(1/12) - 1, and the balance at the end of `t = 359` is **129,694.5809** — `av_maturity_pp()`
to the cent. Do it at the scenario's **gross** 5.00 % and the balance is **163,739.57**. The
**34,044.99** between them is what the charge stack and the fund's own TER cost this
policyholder over thirty years, and 5.0000 % - 3.6590 % = **1.3410 % per annum** is that cost
as a yield. It is a delib measure on delib's own **[std]** stack and **is not** the statutory
*Effektivkostenquote*.

**The identities that close.** Four, each exact, and the risk result beside them:

    decrements     deaths 0.05572788 + lapses 0.64939473 + maturity 0.29487739 = 1.00000000
    acquisition    60 x 30.00 = 1,800.00 = 2.50 % x 72,000.00 = cum_charge_acq_pp(359)
    net_cf         charges 5,781.069961 - expenses 1,312.539632
                   - commissions 2,404.699731 - strain 6.232046    = 2,057.598552
    benefit funding  3,783.479733 + 22,237.538022 + 38,244.000113 = 64,265.017869
                     av_releases 64,258.785823 + strain 6.232046 = 64,265.017869
    risk result    charge_risk 7.262424 - death_strain 6.232046 = 1.030378 = 14.19 % of 7.262424

The decrement line is the closure the `lapse_rate_mth(359) = 0` convention produces: the last
month's survivors are `pols_maturity`, not lapses, and no cash flow depends on which. The
acquisition line closes on the *Höchstzillmersatz*, and the `charge_acq` **column**
totals 1,548.61 rather than 1,800.00 because it is weighted by `pols_if` — the sixty
instalments are collected on an average of 0.860337 of a policy, so roughly one in seven of
them is never collected at all, which is the insurer's acquisition-cost problem in one number:
it pays 1,800.00 at inception and collects 1,548.61. The shortfall is an average over the
sixty months and not the attrition at the end of them: by `t = 59` `pols_if` is 0.733865, so
about one policy in four has already gone. The benefit-funding line is the one that matters most:
**64,265.02 of benefits against 40,313.32 of premiums, and only 6.23 of it an insurer cost** —
the rest is the policyholder's own units coming back. The risk-result line is a difference and
no identity: the charge is struck on the unisex blend of the death table and the deaths occur
at 0.75 of a man's rate, 0.858 to 0.859 of the blend at the anchor's ages 37 to 44, so the
anchor keeps 14.19 % of its *Risikobeitrag*, where a woman keeps about 36 %; the quarter of the
charge it was exactly while both rates stood on one unisex file is gone. A model decrementing
on the tariff basis would print zero there and look healthy doing it.

**The annuity the contract exists for.** The *Fondsguthaben* at *Rentenbeginn* is
**129,694.58 EUR**. The *Rentenfaktor* is read at `ret_age = 67`, not at `age(359) = 66`;
guaranteed and current are both 25.00 in the table's diagnostic column, so `rentenfaktor_applied() = 25.00` *if* the core's `rf_curr()` on `dav2004r_proxy` is no higher, which this paragraph does not verify; the monthly
annuity is 129,694.58 / 10,000 x 25.00 = **324.24 EUR**. The off-by-one would fetch 24.45 and
understate the pension by 2.2 %.

### The variant: the single-premium form

Model point 2 is the *Einmalbeitrag* the notes promise beside the recurring form: 50,000.00
EUR at age 50, *Rentenbeginn* at 67 so `proj_len() = 204` months and the frame is
`t = 0 … 203`, an `account` death benefit — the
*Fondsguthaben* itself, so there is no net amount at risk and `charge_risk` is **0.00 at
every month** — and the same `std_gross` scale and `base` fund otherwise. There is no
*Beitragssumme* to zillmer against and no five-year spreading to obey, so the acquisition
charge is the *Zuzahlungskosten* levied **once on receipt**, 2.50 % x 50,000.00 =
**1,250.00**, beside a premium admin charge of 4.00 % x 50,000.00 = **2,000.00**, also once.

| t | pols_if | premiums | prem_to_av | charge_acq | charge_admin_prem | charge_admin_fund | charge_policy_fee | expenses | commissions | net_cf | av BEF_DECR |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1.000000 | 50,000.00 | 46,750.00 | 1,250.00 | 2,000.00 | 11.73 | 3.00 | 204.28 | 2,000.00 | 1,060.45 | 46,908.94 |
| 1 | 0.994689 | 0.00 | 0.00 | 0.00 | 0.00 | 11.71 | 2.98 | 4.27 | 0.00 | 10.43 | 47,068.42 |
| 2 | 0.989406 | 0.00 | 0.00 | 0.00 | 0.00 | 11.69 | 2.97 | 4.25 | 0.00 | 10.40 | 47,228.46 |
| 11 | 0.943106 | 0.00 | 0.00 | 0.00 | 0.00 | 11.48 | 2.83 | 4.11 | 0.00 | 10.21 | 48,694.00 |
| 59 | 0.728900 | 0.00 | 0.00 | 0.00 | 0.00 | 10.45 | 2.19 | 3.43 | 0.00 | 9.21 | 57,329.28 |
| 119 | 0.612420 | 0.00 | 0.00 | 0.00 | 0.00 | 10.77 | 1.84 | 3.09 | 0.00 | 9.52 | 70,347.78 |
| 203 | 0.459346 | 0.00 | 0.00 | 0.00 | 0.00 | 10.77 | 1.38 | 48.52 | 0.00 | -36.37 | 93,766.43 |
| **Total** | **136.334639** | **50,000.00** | **46,750.00** | **1,250.00** | **2,000.00** | **2,209.33** | **409.00** | **912.30** | **2,000.00** | **2,956.03** | — |

Read against the anchor, that is the whole of what the *Beitragsverrechnung* does. The
charges are taken **once, at the front**, so `t = 0` carries a `net_cf` of **+1,060.45**
where the anchor's is -1,966.23: the 3,250.00 withheld at inception more than covers the
2,204.28 of acquisition cost — 2,000.00 of `commissions` and 204.28 of `expenses`, and there is no sixty-month recovery to wait for. From `t = 1`
the ledger is nothing but the two fund-based charges running down a fund growing faster than
they take. The *Fondsguthaben* reaches **93,766.43 EUR** and buys **234.42 EUR** a month at
the same 25.00 *Rentenfaktor*; the reduction in yield is **1.2320 % p.a.**, a little below
the anchor's 1.3410 %, a single premium paying the acquisition charge once and on a smaller
base relative to the money invested.

**And the second variant the notes promise, the charge scale.** The reduction in yield is the
one number that puts four tariffs on one scale. All four levels are **[std]**:

| Model point | Tariff | Fund | Gross | Reduction in yield | *Fondsguthaben* at *Rentenbeginn* |
|---|---|---|---|---|---|
| 11 | `std_netto` | `etf` | 5.0000 % | **0.4484 % p.a.** | 255,658.29 EUR |
| 13 | `std_low` | `base` | 5.0000 % | **0.7799 % p.a.** | 158,606.04 EUR |
| 1 | `std_gross` (anchor) | `base` | 5.0000 % | **1.3410 % p.a.** | 129,694.58 EUR |
| 5 | `std_high` | `base` | 5.0000 % | **2.4077 % p.a.** | 229,103.60 EUR |

The four cells differ in premium and term as well as in tariff, so this is not a controlled
experiment and must not be read as one. What it shows is that the charge scale moves the
reduction in yield by **a factor of five** across the argued range — a spread the supervisor has
since quantified rather than merely called considerable: *"Die Effektivkosten der verschiedenen
Anbieter und Produkte unterscheiden sich erheblich"*, with a weighted mean of 1,90 % p.a. at
entry age 37 over 30 years, quartiles at 1,30 / 1,64 / 2,35 %, and insurers above 4 % at every
age-and-term combination [R10] [R11]. **The delib figures below are still delib's own**, computed
on delib's `[std]` stack and not on Annex VI, and must not be quoted as market figures; the point
of setting them beside the survey is to show that `std_gross` sits below the market's lower
quartile. Model point 11 is the *Nettotarif* and 1 the commission tariff; **the gap between their
reduction in yield is the acquisition load**, the parameter this library most needs and cannot
source at a carrier [S18] — and note that a real net tariff's published *Effektivkosten* excludes
the adviser fee the client pays separately [R10], so the delib gap is the cleaner comparison.

### What the model stage changed in these notes

Three places where the notes as drafted disagreed with the model that implements them, and
in each the model was right:

1. **`result_cf()` publishes `liability_cf` as a nineteenth column**, after `net_cf`. The
   column list above named seventeen while the recursion defined `liability_cf(t) =
   -net_cf(t)` beside them, and the cross-model naming review then split `commissions` out of
   `expenses` as an eighteenth; the conventions suite asserts that identity **on the frame**, so
   the cells has to be a column or the sign convention is unverifiable.
2. **Pitfall 7's two assertions were too broad.** `charge_acq(t) = 0` for `t ≥ 60` fails on
   model point 9, whose *Zuzahlung* at `t = 120` pays 500.00 of *Zuzahlungskosten* that the
   notes' own `alpha(t)` books there; and `sum charge_acq_pp = charge_acq_bsum_once x beitragssumme()`
   fails on point 6 (0.00 against 2,775.00, the in-force frame opening past the window) and
   on point 9 (3,380.00 against 2,880.00). The pitfall now asserts the **instalment** and
   names both exceptions.
3. **The reduction-in-yield equation gained the opening *Fondsguthaben*.** Without it the
   measure credits the charge stack with money an in-force cell never received as premium.
   The term is zero on every new-business cell, so nothing above moves.

---

## The pots, the Garantiestand and the Ablaufmanagement

Beside the *Fondsguthaben* `av` stand two pots, `av_conv`, the conventional pot, and `av_guard`, the pot in the *Wertsicherungsfonds* of the dynamic hybrid (`docs/core.md`, "The pots of an account, the Garantiestand and the Ablaufmanagement"). Both are monthly ledgers per policy, `pot_pp(t, account)` at the start of month t and `pot_close_pp(t, account)` at its end: they open empty (but for the holding below), take the core's account movements at `start` before the month's growth and at `end` after it, and are released at *Rentenbeginn*. The conventional pot grows by `conv_growth_mth() = (1 + int_rate("res"))^(1/12)`, the guard pot by the scenario's net return of the month, `guard_return_mth(t)`. The core's static allocation `conv_alloc_share()`, 0.0, moves its share of the *Anlagebeitrag* `prem_to_av_pp(t)` out of the units into `av_conv`; its reallocations `pot_shift_columns()` and, in the phase `glide`, `glide_shift_columns()` move their amounts between two pots at the end of the month. Each movement is an entry of the core's `account_move_columns()` without a payment, so `check_units_roll_fwd` and `check_av_roll_fwd` count it. Where an entry moves a pot, every exit releases the contract's closing balance `av_release_pp(t)`, the fund and both pots, and the floor of the death benefit is measured against `av_risk_pp(t)`; the *Risikobeitrag* is still taken from the units. The *Garantiestand* `guar_value` is the core's ledger `guar_value_pp(t)`, which follows the conventional pot at its growth. The result columns `av_conv`, `av_guard` and `guar_value` publish the pots and the ledger in force at the start of the month, 0.0 from `payout_t()` on and 0.0 in every month on the neutral values. The *Ablaufmanagement* is the core's phase `glide`: `glide_start_mth()` is `payout_t() - glide_months` where `glide_rule_id` glides, and `fund_return_gross_ann(t)` ramps the gross return in the months of the phase, the neutral way; a movement into a target fund is a rule's entry of `glide_shift_columns()`.

**The holding in the *Wertsicherungsfonds* at the valuation date.** A contract in force may hold units of the *Wertsicherungsfonds* beside its fund units. Where `units_guard_init()` (the column of the model point) is above 0, `pot_open_pp("av_guard")` is `units_guard_init() x unit_price_guard_init()` and `pot_pp(t, "av_guard")` opens with it in the first month of the frame (`t <= t_start()`); the price is not read otherwise, and every other account opens at 0.0. The setting of this rule: the value stands **in addition to** the *Fondsguthaben* of `fund_units_init` and `unit_price_init`, it is not part of it. It grows by `guard_return_mth(t)` and is released with the fund on a death, a surrender and at *Rentenbeginn* (`pot_accounts_used()` is true where `pot_open_pp("av_guard")` is above 0, so `av_release_pp`, `av_risk_pp`, `av_releases`, `av_maturity_pp` and `check_benefit_funding_resid` count it); the capital converted at *Rentenbeginn* includes it. The *Garantiestand* `guar_value_pp` is unchanged and follows the conventional pot alone. With `units_guard_init` 0.0 nothing is read and nothing changes. On the shipped points, point 22 holds 20 units at 102.0.

## The funds of the Fondsguthaben

The core's `fund_alloc_shares()` gives the funds of the account and their shares of the new money, `((fund_id, 1.0),)` for the allocation `single` (phase B, block 44; `docs/core.md`, "The assets of an account: funds and indices"). A fund that `fund_table.csv` names earns the gross return and the TER of its rows, `(fund_id, policy_year)`, every other fund those of the scenario, `fund_table_value(t, fund, column)`. The table now holds `fonds_a` (7.0 % gross, 1.5 % TER p.a.) and `fonds_b` (3.0 % gross, 0.6 % TER p.a.), one row per policy year 1 to 50, so these two funds no longer follow `scenario_id`; the neutral `composite` has no rows and earns the scenario's values of today. The one shipped point on a table fund, point 22 (`fonds_a`), therefore earns the table's return and TER rather than the scenario's. Where the allocation names more than one fund (`fund_multi()`), each fund `f` holds its units `u_f(t)` at its price `p_f(t)`, which opens at `unit_price_init` and grows by the fund's net return; the new money buys `s_f A(t) / p_f,open(t)` units of it; the *Fondsguthaben* is the sum of the funds, `F(t) = sum_f u_f(t) p_f,open(t)`, and after the month's return the charges, the *Teilentnahme*, the *Risikobeitrag* and the surplus credit fall on the funds by their share of the balance. `check_av_roll_fwd` rolls the account with the return of each fund, `check_units_roll_fwd` the units of each fund. On one fund nothing of this is read.

**Annual rebalancing.** Where the model point's `rebalancing` is 1 and the account holds more than one fund, `is_rebalance_mth(t)` is true in every month t with `t_start() < t < payout_t()` and `duration_mth(t) % 12 == 0`, the first month of a *Versicherungsjahr* on the scale of `duration_mth`. In such a month the whole *Fondsguthaben* of the month before is divided again over the funds by the share of the new money in force, `fund_share_mth(t, fund)`: `u_f(t) = F(t-1) · s_f(t) / p_f(t-1)`, with `F(t-1) = av_pp_at(t-1, "BEF_DECR")`. The total of the account does not change, so no charge and no cash flow arise, and `check_av_roll_fwd` holds unchanged. The unit identity at the end of the month before the rebalancing is pinned to the target share, `units_roll_fwd_resid_of(t-1, fund)` being the difference between the units the rebalancing sets and the target; the check therefore holds the target in that month and cannot detect an error in the rebalancing itself. With the switch at 0, or on one fund, `is_rebalance_mth(t)` is false in every month and nothing changes.

**Shift of the existing *Fondsguthaben* at the fund switch.** Where `fund_shift_acts()` holds (`fund_switch_acts()` with `fund_switch_scope()` equal to `capital` or `both`) and the account holds more than one fund, `is_shift_mth(t)` is true in the one month `t == event_t(fund_switch_m())` with `t < payout_t()`. At the start of that month the whole *Fondsguthaben* of the month before is divided over the funds by the target allocation, `fund_next_share(fund)`: `u_f(t) = F(t-1) · s_f / p_f(t-1)`, with `F(t-1) = av_pp_at(t-1, "BEF_DECR")`; where the switch lies in the first month of the frame, every fund opens at the price of the point and the units are `fund_units_init() · s_f`. The shift is set by this order: it happens at the start of the month, at the closing prices of the month before, before the month's premium, and without a fee. The total does not change, so `av_pp(t)` equals the closing value of the month before and `check_av_roll_fwd` holds unchanged; `fund_value_pp`, `av_pp` and `av_pp_at` read the units. The unit check in the month before the shift, `units_roll_fwd_resid_of(t-1, fund)`, is held to the target share, so it cannot detect an error in the shift itself. With `capital` the allocation of the new money stays the old one (`fund_share_mth`), with `both` it changes at the same date. `fund_target_share_mth(t, fund)` is the allocation the account is held to in month t: `fund_next_share` where `fund_shift_acts()` and the switch is in effect (`event_in_effect`), else `fund_share_mth`; the annual rebalancing divides the account by it, so after a shift it keeps the allocation last shifted to, also with `capital`, where the new money flows by the old one. A shift month that is also a rebalancing month is a shift. With `premium`, `fund_switch_m` 0 or `fund_alloc_next_id` `-`, `is_shift_mth(t)` is false in every month, `fund_target_share_mth` equals `fund_share_mth` and nothing changes. The column `fund_switches_used_init` stays unread.

## Valuation and reserve pointers

This library projects gross best-estimate-style liability cash flows, undiscounted, on a declared
grid. The valuation layers consume them and are cited, not reproduced.

- **The German statutory *Deckungsrückstellung*.** For a fondsgebundene contract the reserve is
  in two parts that must not be confused: the **unit liability**, which is the *Fondsguthaben*
  itself, backed one-for-one by the *Anlagestock* [R15] [REG-R7], and a **non-unit reserve** for
  the future administration and risk cash flows the charges are supposed to cover. This model
  produces the second stream and does not discount it. The *Höchstrechnungszins* of the DeckRV
  does **not** bind the accumulation phase — § 2 Abs. 1 applies only *"[b]ei Versicherungsverträgen
  **mit Zinsgarantie**"*, and a pure unit-linked contract has none [R12] [REG-R14] [REG-R15]; the
  *Höchstzillmersatz* does, and it is a parameter of the model rather than of the valuation [R12]
  [REG-R16]. The *Zinszusatzreserve* has nothing to attach to on the unit side [REG-R17].
- **§ 169 VVG is a payment floor, not a reserve — and on this contract the floor is Abs. 4's
  *Zeitwert*, not Abs. 3's five-year rule.** Abs. 3 carries the five-year spreading as a minimum
  on the *Deckungskapital* branch and reaches a unit-linked contract only *"im Übrigen"*, that is
  to the extent a benefit is guaranteed; § 4 DeckRV governs what the insurer may **reserve** [R1] [R12]
  [REG-R16] [REG-R28]. On this design the two do not conflict, because the tariff takes the
  acquisition charge in exactly the sixty instalments the payment floor implies, so the
  *Rückkaufswert* is the *Fondsguthaben* at every duration and no `max()` against a floor is
  needed. **The statute now answers the question this bullet left open**: on a contract with no
  guaranteed benefit there is no Abs. 3 floor to reach, and the protection operates through the
  tariff's *Kostenverrechnung* clause instead — which is what a real wording does [S2] § 18
  Abs. 2. Both readings still give the same numbers here.
- **Solvency II.** Technical provisions are a best estimate — the probability-weighted average of
  future cash flows discounted at the relevant risk-free term structure — plus a risk margin
  [REG-R1] [REG-R2] [REG-R6], with EIOPA publishing the curves monthly [REG-R4].
  `BEL_non_unit = Σ_t v(t) × liability_cf(t)` over the recursion above, with the unit liability
  added at market value. **The contract boundary is an open question on this product and this
  library does not resolve it**: the *Beitragsdynamik* is optional at each anniversary and the
  insurer's charge scale is revisable in some tariffs, both of which bear on where the boundary
  falls, and **no boundary rule in this library rests on an article anybody read**: the Delegated
  Regulation was retrieved for the re-verification pass, but only Artt. 37–39, the risk-margin
  articles, were read from it, and the contract-boundary articles were not [REG-R2].
- **The *Rentenfaktor* is an option and this model does not value it.** A guaranteed conversion
  rate applied thirty years forward to an unknown capital is a written option on longevity and on
  interest rates, and a deterministic projection prices none of it. The `max(guaranteed, current)`
  rule makes it explicitly one-sided, and that rule is now read in a wording rather than inferred:
  *"Der tatsächliche Rentenfaktor ist der höhere Wert aus dem zu Rentenbeginn aktuellen
  Rentenfaktor und dem zu Vertragsbeginn garantierten Rentenfaktor"* [S2] [S4] [R22]. A stochastic
  run — the same recursion with a scenario-dependent unit price and a scenario-dependent current
  factor — is what a time-value-of-options-and-guarantees calculation consumes. The supervisor
  treats the conversion terms as a *Kundennutzen* parameter in their own right, the reference
  point being *"das Verhältnis zwischen dem am Ende der Ansparphase zur Verfügung stehenden
  Kapital und den vom Kunden voraussichtlich bezogenen Rentenleistungen"* [R10], so a valuation
  layer is not the only reason to care what the factor is.
- **IFRS 17 and professional standards.** A fondsgebundene contract is the archetypal
  direct-participating contract and would be measured under the **variable fee approach**; the VFA
  mechanics were not read and are `[unverified]` [REG-R55]. German statutory reporting runs under
  HGB §§ 341–341o and the *RechVersV*, which report unit-linked business separately [REG-R54].
  The DAV's *Fachgrundsätze* and the responsible actuary's certifications under §§ 141–143 VAG
  frame the professional obligations [REG-R11] [REG-R56].

---

## Key sensitivities and model risks

In rough order of leverage for a German unit-linked block:

1. **The assumed fund return.** It is the single largest number in the model and it has **no
   source at all** — PRIIPs deliberately supplies none, deriving its scenarios from the
   underlying's own history [R8] [R9] [REG-R32]. It drives the *Fondsguthaben*, the fund-based
   charge income, the net amount at risk (and so the risk charge), and the annuity the
   *Rentenfaktor* buys. The `zero` scenario is shipped precisely so a reader can see the charge
   stack with the return switched off, and the four scenarios together bracket what the assumption
   is worth.
2. **The charge stack, and the acquisition charge above all.** Every level is **[std]** and the
   whole first-order economics of the product is *return minus charges*. The `std_netto` variant
   on the same chassis isolates the acquisition load. **The stack can now be located in the
   market, and it sits low**: BaFin's survey puts the *Effektivkosten* of the most-sold
   fondsgebundene products at a weighted mean of **1,90 % p.a.** at entry age 37 over 30 years —
   this model's anchor cell — with quartiles at **1,30 / 1,64 / 2,35 %** and insurers above 4 % at
   every age-and-term combination [R11] [REG-R35], and one real tariff reports **1,4 %–3,4 %** over
   the same term [S15]. `std_gross`'s implied ~1 % p.a. is **below the observed lower quartile**.
   Any statement that starts "a German unit-linked contract costs…" and ends in a delib number is
   therefore describing a cheap tariff, not a typical one.
3. **The guaranteed *Rentenfaktor* — and this is the largest known error in the model.** 25.00 at
   age 67 is **derived arithmetic**, and at the anchor cell the observed value is **22,91**
   [S15], so the shipped table is about **9 % generous** there. It is linear in the annuity, so
   that is a 9 % overstatement of the pension the model reports. Worse, the shipped table is flat
   in the deferment where a real one falls with it — 25,22 / 24,12 / 22,91 / 21,83 at 12 / 20 /
   30 / 40 years to the same age 67 — so the error grows with the term and the model prices short
   and long deferments alike. **The table is not changed in this pass**, because
   `rentenfaktor_table.csv`, the worked example and the golden tests move together. A reader who
   needs a market level should take the observed values above rather than the shipped ones, or go
   to a current *Basisinformationsblatt* [S15] [R23].
4. **The lapse shape.** No German unit-linked *Stornoquote* was established. On this product the
   direction of the exposure is the opposite of a protection block's: lapses in the first five
   years remove policies **before** the insurer has recovered the commission it paid at inception,
   so early lapse destroys value while late lapse merely shortens a profitable tail. The
   tax-threshold step is the least arbitrary part of the table, because the threshold itself is
   statutory [R20] [REG-R45]; its magnitude is not.
5. **`mort_be_factor`, and the two mortality bases.** A flat 0.75 on the first-order rate of the
   own sex is biologically crude; the real wedge varies by age. Against the unisex tariff rate it
   leaves a *Risikoergebnis* of about 14 % of the *Risikobeitrag* on a man and about 36 % on a
   woman, no longer the flat 25 % of the time both rates stood on one unisex file. Because the
   *Beitragsrückgewähr* net amount at risk vanishes once
   the fund overtakes the premiums paid, the whole of this exposure sits in the first decade of
   the anchor cell, and it is far larger on model point 7, where a fixed *Mindesttodesfallleistung*
   on a decaying fund makes the risk charge grow without limit.
6. **The one-fund simplification.** *Fondswechsel*, multi-fund splits and *Ablaufmanagement* all
   collapse into a single return path per fund, so the model cannot show dispersion between funds in one account and
   cannot represent a *Wertsicherungsfonds* at all. That is also why the hybrid designs are named
   and not implemented: their whole content is what they do on paths this projection does not
   generate.
7. **The unmodelled *Überschussbeteiligung*.** A unit-linked contract's surplus arises from the
   risk and cost results only, because MindZV § 3 Abs. 1 computes the creditable investment income
   *"ohne die der Lebensversicherung für Rechnung und Risiko der Versicherungsnehmer zuzuordnenden
   Erträge und Aufwendungen"*, and § 3 Abs. 5 of a real AVB confirms that *"[v]or Rentenbeginn …
   keine Bewertungsreserven"* arise [R5] [R14] [S2] [REG-R9] [REG-R18]. The statutory minima are
   **90 %** of the *Risikoergebnis* and **50 %** of the *übriges Ergebnis*. The model computes the
   risk result and credits none of it back, so the projected *Fondsguthaben* is biased
   **downward** — the honest direction for a charge demonstration, and the direction to keep in
   mind when comparing the reduction in yield with a published *Effektivkosten* figure. Two facts
   limit the size of the omission: a real pre-*Rentenbeginn* credit is a premium-based
   *Grundüberschussanteil* that a paid-up or single-premium contract does not receive at all [S2],
   and BaFin found in 2025 that more than half of German life insurers declare no
   *Risikoüberschussbeteiligung* even on adequately priced new products [R11].
8. **Provenance, restated after the pass of 2026-08-30.** The mechanics of this model are no
   longer uncited. Read verbatim in a German fondsgebundene AVB [S2]: the *Beitragsverrechnung*
   split, the *Beitragsrückgewähr* death benefit, the `max(guaranteed, current)` factor rule, the
   *Zeitwert* *Rückkaufswert*, the *Stückkosten* taken by unit cancellation, the decay of a
   paid-up contract, the *Rücknahmepreis* and waived *Ausgabeaufschlag*, and the 0 %
   *Rechnungszins* on DAV 2004 R behind the *Rentenfaktor*. Read in the canonical statutes: the
   25 ‰ cap (DeckRV § 4 Abs. 1), the *Zeitwert* branch (VVG § 169 Abs. 4), the *Stornoabzug*
   conditions (Abs. 5), the termination right (§ 168), the paid-up right (§ 165), the 12/62 rule
   and the 15 % *Teilfreistellung* (EStG § 20 Abs. 1 Nr. 6 with § 52 Abs. 28), and the MindZV
   percentages. **The levels remain [std]**, and two are now known to be wrong against the one
   tariff that could be read: the guaranteed *Rentenfaktor* (item 3) and the death table behind
   `q_tariff` [R17]. A calibration pass against a real *Produktinformationsblatt* — the document
   that carries a carrier's charge rates, and the one limb of [S16] still missing — remains
   required before any quantitative use of this model.

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-fondsgebundene_rentenversicherung-r1
[R10]: #delib-fondsgebundene_rentenversicherung-r10
[R11]: #delib-fondsgebundene_rentenversicherung-r11
[R12]: #delib-fondsgebundene_rentenversicherung-r12
[R13]: #delib-fondsgebundene_rentenversicherung-r13
[R14]: #delib-fondsgebundene_rentenversicherung-r14
[R15]: #delib-fondsgebundene_rentenversicherung-r15
[R16]: #delib-fondsgebundene_rentenversicherung-r16
[R17]: #delib-fondsgebundene_rentenversicherung-r17
[R2]: #delib-fondsgebundene_rentenversicherung-r2
[R20]: #delib-fondsgebundene_rentenversicherung-r20
[R22]: #delib-fondsgebundene_rentenversicherung-r22
[R23]: #delib-fondsgebundene_rentenversicherung-r23
[R24]: #delib-fondsgebundene_rentenversicherung-r24
[R3]: #delib-fondsgebundene_rentenversicherung-r3
[R5]: #delib-fondsgebundene_rentenversicherung-r5
[R6]: #delib-fondsgebundene_rentenversicherung-r6
[R7]: #delib-fondsgebundene_rentenversicherung-r7
[R8]: #delib-fondsgebundene_rentenversicherung-r8
[R9]: #delib-fondsgebundene_rentenversicherung-r9
[REG-R1]: #delib-reg-r1
[REG-R11]: #delib-reg-r11
[REG-R14]: #delib-reg-r14
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R17]: #delib-reg-r17
[REG-R18]: #delib-reg-r18
[REG-R2]: #delib-reg-r2
[REG-R20]: #delib-reg-r20
[REG-R23]: #delib-reg-r23
[REG-R28]: #delib-reg-r28
[REG-R31]: #delib-reg-r31
[REG-R32]: #delib-reg-r32
[REG-R33]: #delib-reg-r33
[REG-R34]: #delib-reg-r34
[REG-R35]: #delib-reg-r35
[REG-R36]: #delib-reg-r36
[REG-R4]: #delib-reg-r4
[REG-R45]: #delib-reg-r45
[REG-R47]: #delib-reg-r47
[REG-R48]: #delib-reg-r48
[REG-R49]: #delib-reg-r49
[REG-R52]: #delib-reg-r52
[REG-R54]: #delib-reg-r54
[REG-R55]: #delib-reg-r55
[REG-R56]: #delib-reg-r56
[REG-R6]: #delib-reg-r6
[REG-R7]: #delib-reg-r7
[REG-R9]: #delib-reg-r9
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->

**Allocation over two funds.** The cell `fund_alloc_pairs(alloc)` gives the funds and shares of an allocation: `single` the point's one fund with 1.0, `mix_a` and `mix_b` the pairs `(fonds_a, a)` and `(fonds_b, 1 - a)` with `a` the tariff item `fund_alloc_mix_a_share_a` (0.7) or `fund_alloc_mix_b_share_a` (0.3) of `param_tariff_type.csv` (**Setzung**, decision of the owner, 2026-12-08); any other key raises `ValueError` ("names no funds"). The hook `fund_alloc_shares()` is overridden to return `fund_alloc_pairs(fund_alloc_id())`, so on `single` it gives the core's pair and nothing changes. With two pairs `fund_multi()` holds, each fund keeps its own units, price and return, the units at the reference date, `fund_units_init`, split by the shares, every fund starting at `unit_price_init`; the new money of a month splits 70 to 30 under `mix_a` and 30 to 70 under `mix_b`. No other cell and no check is changed. The shipped point 22 (`mix_a`) now runs on two funds instead of stopping.

**Fund switch for future premiums.** The three columns `fund_alloc_next_id`, `fund_switch_m` and `fund_switch_scope` act together, and only when `fund_alloc_next_id` is not `-`, `fund_switch_m` is above 0 and not past (`event_acts`): the cell `fund_switch_acts()`. Then, whatever the scope, the overridden hook `fund_alloc_shares()` gives the pairs of `fund_alloc_pairs(fund_alloc_id())` in their order and behind them `(fund, 0.0)` for each fund of `fund_alloc_pairs(fund_alloc_next_id())` not yet among them: every fund the contract ever holds, so the *Fondsguthaben* is kept per fund from the start. `fund_share(fund)` stays the share of the first allocation and splits the units at the valuation date (`units_of_pp`). The share of the new money of month t is `fund_share_mth(t, fund)`: `fund_next_share(fund)`, the share in `fund_alloc_next_id`, where the scope is `premium` or `both` and `event_in_effect(fund_switch_m(), t)`, else `fund_share(fund)`; `fund_new_money_pp` and the zero-balance branch of `fund_weight` read it. From the switch month on the premiums and the *Zuzahlungen* buy units by the new allocation; **the units held stay in their funds**. **Not part of this rule:** the reallocation of the existing *Fondsguthaben* to the new allocation, the *Umschichtung* (scope `capital`, and the capital half of `both`), which is a separate operation and is not computed: scope `capital` changes nothing, and `both` acts as `premium`. Where `fund_switch_m` is 0 or `fund_alloc_next_id` is `-`, nothing changes and nothing raises. Schema point 22 no longer states `fund_alloc_next_id` and `fund_switch_m`, nor point 23 `fund_switch_scope`: the three columns are carried from the point the schema point descends from (`CARRIED_COLUMNS` of the tests).
