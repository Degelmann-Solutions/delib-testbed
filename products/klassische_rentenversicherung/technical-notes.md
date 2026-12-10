# Technical Notes

**Status:** Draft, 2026-08-29 (sources accessed 2026-08-29); citations re-verified against the
primary documents 2026-08-30.

**Scope note.** These notes specify a reference liability cash-flow projection model — model name
**`RV_DE_S`**, **monthly** grid — for the standardized composite German *klassische aufgeschobene
private Rentenversicherung* defined in `product-spec.md` (same directory). This is not any single
insurer's contract. [S#]/[R#] tags refer to the source list in `sources.md` (numbering carried from
`_research/klassische_rentenversicherung.md`; frozen); [REG-R#] tags refer to the cross-product
reference library `references/regulatory-and-actuarial-references.md` (its own frozen numbering).
**[std]** marks standardizations introduced for the reference implementation; [unverified] marks
claims no retrieved document confirms. Parameter values are identical to those in `product-spec.md`.
Cells names, model-point columns and CSV headers are English `lower_snake_case`; German terms of art
keep their German form in prose.

**Retrieval conditions.** These notes were drafted with direct HTTP egress from the build
environment blocked, on `WebSearch` result summaries alone and a budget exhausted after eighteen
queries on this product; that policy has since been lifted and the citations were re-verified
against the primary documents on 2026-08-30. **Thirty-six of the forty-three entries in
`sources.md` now read `Retrieved: yes`** — including every VVG, EStG and DeckRV section these notes
rest on, read as canonical XML with its amendment *Stand* recorded, and the carrier wordings whose
§ numbers appear below. Four entries were reached only in part and three not at all, and each says
which it is: treat a citation here as sound where its entry says `Retrieved: yes`, and as a pointer
to the instrument rather than a certificate where it does not. The consequence for these notes is
unchanged, and still specific and large: **the corpus establishes this product's mechanics
thoroughly and its levels barely at all.** No charge parameter and no behavioural rate was
established at any German carrier for any year, and the *Rentenfaktor* range [R19] [R24] and the
declared rate [S15] the pass did establish are not the levels this model ships, so **every number
in assumption classes (b) and (c) below, and most of class (a)'s levels, is [std]**. What the
citations do establish is the shape of each recursion, and that is what this file is for.

---

## Model scope and conventions

- **Purpose.** Project **gross best-estimate liability cash flows, undiscounted** — premiums in;
  death benefits, surrender values, the *Kapitalabfindung*, annuity instalments and insurer expenses
  out — for a single-policy model point on an expected (probability-weighted) basis, together with
  the two account balances that make the product what it is: the *Deckungskapital* and the
  *Ansammlungsguthaben*.
- **Out of scope, and said so rather than left to be discovered.** Discounting; the statutory
  *Deckungsrückstellung* [REG-R54]; the *Zinszusatzreserve* [REG-R17]; the RfB and the MindZV
  arithmetic [REG-R18] [REG-R19]; the *Sicherungsbedarf* test [REG-R20]; the Solvency II best
  estimate, risk margin, SCR and MCR [REG-R6]; IFRS 17 [REG-R55]; and **all taxation** — every cash
  flow is gross of *Kapitalertragsteuer*, *Solidaritätszuschlag* and *Kirchensteuer* [REG-R38]. Also
  not modeled, each for a stated reason: the allotment of new *Bonusrente* in the accumulation phase [R24]
  (an allotted one is modeled, "The Bonusrente of the deferment"); a *Zuzahlung* beyond the one
  the model point states, which no source names (gap 15; the agreed top-up is modelled, "The agreed top-up");
  the survivor's-annuity and BU riders [S10] [S4]; § 163 VVG adjustment of the
  guaranteed *Rentenfaktor* [R3] [R17] [REG-R27]; and § 169 Abs. 6 [R1].
- **Projection frequency.** **Monthly grid over an annual product**, so the model runs on **two
  clocks**. The contract's own natural period is the *Versicherungsjahr*: the *Rechnungszins* is
  credited annually, the *Überschussbeteiligung* is declared annually and the
  *Ansammlungsguthaben*'s interest is credited at each policy year end and on termination [S4]
  § 3 Abs. 6, [S15], the § 165 paid-up value is "stated in the contract for each insurance year"
  [R2], and *Kündigung* and *Beitragsfreistellung* both take effect "for the end of the current
  insurance period" [R1] [R2]. **Every one of those constructions therefore keeps the policy year as
  its argument.** What the monthly step is *for* is the other half of the product: the **monthly
  annuity** [S13] [R24], which the annual grid could only compress and which these notes listed as a
  pitfall for that reason; the *Rentengarantiezeit*, which guarantees `12m` instalments rather than
  `m` lumps; and the decrements, which now fall in the month they happen.
- **What `t` counts.** `t` indexes the **policy month**, counted from inception, and is **0-based**:
  `t = 0` is the first policy month. `duration(t) = t // 12` is the **0-based policy year** `k`, and
  every annual construction in this file takes that `k`; `policy_year(t) = duration(t) + 1` is the
  contractual 1-based label the input files are keyed on. The attained age and the calendar year
  both step on the **anniversary** — `age(t) = issue_age + duration(t)`,
  `calendar_year(t) = issue_year + duration(t)` — so one generational mortality surface and one
  declared-rate path serve a book of mixed vintages, every policy year carrying its own attained age
  and calendar year [REG-R14] [REG-R49]. A new-business model point opens at `t = 0`. An
  **in-force** model point that has already run `duration_init` complete policy years opens at
  `t_start() = 12 × duration_init`, carrying its opening balances on the model point;
  `k_start() = duration_init` is the same instant on the annual clock. `is_anniv(t)` is
  `t % 12 == 11`, the month the annual machinery acts in.
- **`proj_len()`** is the **exclusive** end of the frame in **months**, per the library-wide ruling
  (`tests/test_model_conventions_de.py`), so the frame is `t = t_start() … proj_len() − 1` and
  `result_cf().index[-1] == proj_len() − 1`:

      proj_len_y() = omega_age − issue_age          the number of policy years
      proj_len()   = 12 × proj_len_y()              the frame, in months

  with `omega_age() = 121` **[std]** the end age of the mortality table `dav2004r_proxy`, one above
  the age 120 at which its rate is 1. The projection therefore ends when the annuitant cannot survive further, not at a
  fixed horizon: a life annuity has no term, and truncating one at, say, 40 years silently drops the
  tail the *Rentenfaktor* was priced for. For the anchor cell, `proj_len_y() = 121 − 50 = 71`, so
  the frame is `t = 0 … 851` and the last policy year ends at attained age 121.
- **The *Rentenbeginn* is the end of the deferment period of `n = aufschub_y` years**, which is the
  end of month `12n − 1` and the same instant as the start of month `12n`. Accumulation-phase months
  are `t < 12n`; payout-phase months are `t ≥ 12n`. The *Kapitalabfindung* is paid in month
  `12n − 1`; the first annuity instalment falls in month `12n`.
- **Two speeds on each decrement.** `mort_rate(t)` and `lapse_rate(t)` return the **annual** rate of
  the policy year `t` falls in — the vectors tabulated below, flat across the year's twelve months —
  and `mort_rate_mth(t)` and `lapse_rate_mth(t)`, each `1 − (1 − r)^(1/12)`, are what the recursion
  applies. The twelfth is **geometric and never `r / 12`**, so twelve compound back to the year's
  rate exactly and `pols_if` at every anniversary is what the annual grid gave. Two rates of 1 are
  certainties rather than rates — the terminal `q = 1` of the proxy, its closure or its cap, and the § 165 cash-out — and
  both are placed in the anniversary month instead of being twelfth-rooted, since spreading a
  certainty geometrically empties the cohort eleven months early.
- **Timing conventions [std].** The premium at the **start of the policy year**, which is what
  § 12 Abs. 1 VVG makes the *Versicherungsperiode* for this tariff, so `prem_due(t)` is true in the
  first month of each paying policy year and nowhere else; charges deducted immediately after; the
  *Rechnungszins* credited on the post-premium, post-charge balance at the **end of the year**; the
  declared surplus credited to the *Ansammlungsguthaben* at the end of the year; death and surrender
  at the **end of each month**, deaths before surrenders; the *Rentenbeginn* events after the
  decrements of month `12n − 1`; and annuity instalments at the **start of each payout month**,
  monthly in advance, which is what a *Rente* is. **The ordering of premium credit, charge deduction
  and interest accrual is not established by any source in this corpus** [S11] and is the single most
  consequential [std] in this file (processing order, and pitfall 2).
- **What a mid-year exit is paid.** The value struck at the **end of the current
  *Versicherungsperiode*** — § 169 Abs. 3 VVG's *zum Schluss der laufenden Versicherungsperiode*,
  and not the cancellation date [R1] — so a policy leaving in any month of policy year `k` is paid
  `cv_pp(k)` or `db_pp(k)`, the same amount the annual grid paid. It is the consistent reading: the
  *Beitrag* was payable in advance for the whole period, so the period's value is what the contract
  earned. What the monthly grid changes is **when** the claim falls and **how many policies are
  exposed** to it, not what it is worth.
- **Currency, sign and rounding.** EUR throughout. `net_cf(t)` is **income-positive** (premiums +,
  benefits and expenses −), with the outgo-positive orientation published as
  `liability_cf(t) = −net_cf(t)`. Intermediate values at full precision; displayed cash flows to euro
  cents, `pols_if` to six decimals **[std]**.
- **Unisex pricing, by tariff generation.** A model point carries `sex` for the **decrement** — the
  underlying DAV tables are sex-specific raw material [REG-R47] [REG-R49]. For the generations from
  2013 on, `sex` must not enter the premium, the charge scale or the *Rentenfaktor*, sex-based
  differences being prohibited for contracts concluded from 21 December 2012 [REG-R34]: the risk
  charge is struck on the unisex blend of the table. For the generations 1987, 1994, 2000, 2004,
  2005, 2007 and 2012, the first-order rate (the tariff rate of the risk charge, of the premium
  equivalence, of the reserve and of the present value of the annuity) is the table of the
  insured's own sex, set by the row `mort_tariff_unisex` = 0 in `param_keyed.csv` (decision of the
  owner, 2026-11-30); the best estimate reads the own sex for every generation as before. The
  choice belongs to the generation, not to the model point.

---

## Model point attributes

The tariff's own columns, after them the common columns of the schema and, at the end, the three columns of the class the schema build added. `model_point_table.csv` is indexed by `point_id` and is the one input file exempt
from the `provenance` rule, because a model point is a *configuration* rather than an assumption.
The right-hand column names the points that exercise each attribute away from its base value.

| Attribute | Type | Meaning | Exercised by |
|---|---|---|---|
| `point_id` | int | Key; `Projection` is parameterized by it | all |
| `policy_id` | str | Label, `DE-RV-nnnn` | all |
| `sex` | enum {M, F} | Decrement; priced only in the first-order rate of the generations 1987 to 2012 named in `param_keyed.csv` (`mort_tariff_unisex` 0); **never** priced for the generations from 2013 on [REG-R34] | 2, 4, 7, 9, 11, 13 are F |
| `issue_age` | int | Age last birthday at inception | all |
| `issue_year` | int | Calendar year of inception; it is the year the declared rates and the guarantee vintage are read at [REG-R14] [REG-R49], and with `issue_age` it gives the birth year the column `birth_year` states on every shipped point, at which the generational mortality table is read. `issue_year` plus the completed policy years `duration_init` is 2027 on every point, so every point opens at the valuation date 1 January 2027 (decision of 2026-11-11) | 2027 on the twelve new-business points; 6 (2005), 14 (2017) |
| `duration_m_init` | int | Complete policy **months** already elapsed; 0 = new business. The model counts the elapsed duration in whole years, `duration_init = duration_m_init // 12`, already 0-based, so the frame opens at `t_start() = 12 × duration_init`; a value that is no multiple of 12 is accepted and computed as its completed years | 6 (264), 14 (120) |
| `pols_if_init` | float | Policies represented; `pols_if(t_start())` | 1.0 on the new-business points; 6 (0,931471), 14 (0,926181): one policy at durations 20 and 8, rolled forward two years by the model to 1 January 2027, before the mortality came from the table factory; the state is kept as the contract's state at the valuation date and is not rolled forward again on the new table (the model as it is would leave 0,932974 and 0,927442, and point 14 an account 5,72 € higher) |
| `prem_form` | enum {regular, single} | Recurring or single premium [S11] [REG-R53] | 2 (`single`) |
| `prem_gross_level_pp` | EUR p.a. | Annual *Bruttobeitrag* before the frequency loading; on `prem_form = single` the *Einmalbeitrag* | all; 2 (the *Einmalbeitrag*) |
| `prem_freq` | enum {annual, half_yearly, quarterly, monthly} | *Zahlweise*; keys `prem_freq_table.csv` for the *Ratenzahlungszuschlag*. The **collection** is annual in advance whatever the elected frequency, § 12 Abs. 1 VVG making the *Versicherungsperiode* the year for this tariff | 3 (monthly), 4 (quarterly), 5 (half-yearly) |
| `prem_term_m` | int | Premium payment term in **months** from inception. The model counts it in whole years, `prem_term_y = prem_term_m // 12`: premiums fall in policy years `k < prem_term_y`; a term that is no whole number of years is rounded down | 4 (240, 20 of 22 years), 5 (300, 25 of 27) |
| `deferment_period_m` | int | Deferment period in **months** from inception. The model counts it in whole years, `aufschub_y = deferment_period_m // 12`: *Rentenbeginn* at the end of month `t = 12 × aufschub_y − 1`; a period that is no whole number of years is rounded down | all |
| `rechnungszins` | rate | The contract's *Rechnungszins* — **a model-point attribute, not a global assumption** [R7] [REG-R14] [REG-R15] | 6 (2,75 %), 14 (0,90 %) |
| `cost_group` | str | Key into `charge_table.csv`; `zillmer_25` or the pre-2015 `zillmer_40` [REG-R16] | 6 (`zillmer_40`) |
| `rf_guar_pp` | EUR/month per 10 000 € | *garantierter Rentenfaktor*, fixed at inception [S8] [R24]; 0 = the factor is calculated from the bases of the contract (the core's `rf_guar()`), and the conversion check reads it that way | all (levels **[std]**) |
| `rf_scenario_id` | str | Key into `rentenfaktor_table.csv` for the *aktueller Rentenfaktor* | 5 (`high`), 13 (`low`) |
| `scenario_id` | str | Key into `decl_rate_table.csv` for the declared *laufende Verzinsung* | 14 (`low`) |
| `guar_capital_pp` | EUR | Minimum guaranteed contract value at *Rentenbeginn* [S9]; 0 = not stated | 13 (60 000) |
| `death_benefit_form` | enum {premium_refund, reserve, max} | The three documented designs [S1] [R24]; `max` **[std]** [S19] | 2, 12 (`reserve`); 5, 13 (`max`) |
| `db_incl_surplus` | int 0/1 | Whether the *Ansammlungsguthaben* is added to the death benefit [R24]; not added under `surplus_use` `erlebensbonus`, whatever this column says | 4, 12 |
| `guarantee_period_m` | int | *Rentengarantiezeit* in **months** [R24] [S9] [S13]; 0 = none. The model counts it in whole years, `rgz_years = guarantee_period_m // 12`, and pays `12 × rgz_years` guaranteed instalments; a period that is no whole number of years is rounded down | 9 (0), 11 (60), 3/14 (180), 5/10 (240), the rest 120 |
| `kapitalwahl_rate` | float | Fraction electing the *Kapitalwahlrecht* at *Rentenbeginn* [S12] [R6] [R21] | 9 (1.00), 2/10 (0.00), 5 (0.20) |
| `pup_m` | int | The **first paid-up policy month** of the *Beitragsfreistellung*, counted from 1; 0 = never [R2]. The model counts the election as the **contractual policy year**, 1-based, `pup_year = (pup_m − 1) // 12 + 1`, 0 for 0: the contract is paid up from policy year `k = pup_year − 1`; a month inside a policy year is rounded down to the start of that year | 7 (109, year 10), 8 (25, year 3, trips the minimum) |
| `dyn_rate` | rate | *Dynamik* annual premium increase [S4]; 0 = option off | 12 (5 %) |
| `surplus_use_payout` | enum {konstant, teildynamisch, volldynamisch, fallend, zusatzdynamik} | *Überschussverwendung* in payment [R19] [R20] [R24] | 4, 11 (`teildynamisch`); 5, 10 (`volldynamisch`) |
| `av_pp_init` | EUR | Opening *Deckungskapital* before the premium arrears are set off and the manual correction is added; the account opens at `av_open_pp()` = `av_pp_init` less `arrears_pp_init` plus `manual_adj_pp_init`, floored at 0 | 6, 14, 20 |
| `av_sur_pp_init` | EUR | Opening *Ansammlungsguthaben* | 6, 14 |
| `prem_cum_pp_init` | EUR | Premiums paid before the valuation date — the *Beitragsrückgewähr* base | 6, 14 |
| `alpha_amort_pp_init` | EUR | Acquisition charge already amortised before the valuation date. Read only where `acq_open_pp_init` is 0; above 0 the open cost replaces the zillmered balance it would derive (see "The open acquisition cost") | 6 (2 592), 14 (900) |
| `tariff_id` | enum {rente_aufgeschoben, rente_einmalbeitrag, rente_hinterbliebene, rente_ohne_kapitalwahl, rente_beziffert, rente_beitragsgarantie, rueckdeckung} | The tariff within the product class. Neutral value `rente_aufgeschoben` on every point | none |
| `tariff_generation` | enum {1942, 1967, 1987, 1994, 2000, 2002, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2012, 2013, 2014, 2015, 2017, 2018, 2022, 2025} | The tariff generation, a feature of its own and not derived from the year of issue by the model; it is read only by the choice of the first-order rate by generation, `mort_tariff_unisex` in `param_keyed.csv` (decision of the owner, 2026-11-30), and by no other formula. Neutral value `2025` of the schema. On the shipped points it is the generation of `generation_table.csv` whose window of issue years holds the point's `issue_year` (decision of the owner, 2026-11-27, "The tariff generations" below): `2025` on the points of issue 2027, `2005` on points 6 and 20 (issue 2005), `2017` on point 14 (issue 2017); a schema point carries it from the point it descends from | none |
| `tariff_tier` | enum {einzel, kollektiv} | Individual or group tariff. Neutral value `einzel` on every point | none |
| `tariff_line` | enum {standard, basis, komfort, premium} | The line of the tariff, from basic to premium cover. Neutral value `standard` on every point | none |
| `layer` | enum {private, basis, riester, direct, reinsured} | The layer of old-age provision the contract belongs to. Neutral value `private` on every point | none |
| `pension_commitment` | enum {none, bolz, bzml} | The form of the occupational pension commitment behind a direct insurance. Neutral value `none` on every point | none |
| `net_tariff` | int, 0 to 1 | 1 for a *Nettotarif*, a tariff without acquisition commission: no acquisition charge of any kind, no *Zillmerung*, no makler surcharge and no running acquisition charge, whatever the `sales_channel`; the administration charges and the insurer's own acquisition expense are unchanged (see "The net tariff"). Read by the Projection's `is_net_tariff()`. Neutral value `0` on every point | none |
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
| `issue_month` | int, 1 to 12 | Calendar month of issue. Neutral value `1` on every point | none |
| `birth_year` | int ≥ 0 | Calendar year of birth of the insured life, the cohort the generational table is read at, through the core's `birth_year()`. `issue_year − issue_age` on every point | all, derived |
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
| `prem_current_pp` | number ≥ 0 | The premium of a year as currently paid; 0 for the premium the model derives. Neutral value `0.0` on every point | none |
| `prem_employer_share` | number, 0 to 1 | The share of the premiums the employer has financed. Neutral value `0.0` on every point | none |
| `premium_pattern_id` | enum {level, steigend_a, fallend_a} | Key of the premium pattern over the term. Neutral value `level` on every point | none |
| `int_step_id` | enum {none, treppe_a, treppe_b} | Key of a stepped technical interest rate. Neutral value `none` on every point | none |
| `payout_plan_id` | enum {none, plan_a, plan_b} | Key of a plan of part payments by date and share. Neutral value `none` on every point | none |
| `benefit_schedule_id` | enum {konstant, linear_fallend, annuitaet_fallend_3pct} | Key of the schedule of the sum insured over the term. Neutral value `konstant` on every point | none |
| `benefit_scale_id` | enum {none, all_or_nothing, delib_std, bahr} | Key of the scale that gives the share of the benefit by degree. Neutral value `none` on every point | none |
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
| `surplus_use` | enum {ansammlung, bonusrente, beitragsverrechnung, bar, fonds, erlebensbonus} | How the surplus is used before a benefit phase. Neutral value `ansammlung` on every point. The product computes `ansammlung` and `erlebensbonus`: `surplus_use()` refuses every other value with a `ValueError` that names it, read in every period by `bonus_credited_pp`. Under `erlebensbonus` the surplus is accumulated and credited exactly as under `ansammlung`, but the *Ansammlungsguthaben* is not added to the death benefit `db_pp(k)` even where `db_incl_surplus` is 1; it raises the benefit at the *Rentenbeginn* only (the conversion capital, the *Kapitalabfindung* and the annuity) | none |
| `surplus_use_next` | enum {ansammlung, bonusrente, beitragsverrechnung, bar, fonds, erlebensbonus}, or `-` for empty | The use of surplus from the switch month on. Neutral value `-` on every point | none |
| `surplus_switch_m` | int ≥ 0 | Policy month from which the use of surplus changes; 0 for never. Neutral value `0` on every point | none |
| `bonus_si_init` | number ≥ 0 | The bonus sum already allotted at the valuation date. Neutral value `0.0` on every point | none |
| `term_bonus_pp_init` | number ≥ 0 | The terminal bonus entitlement per policy at the valuation date, carried at the declared rate to the Rentenbeginn and added to the conversion capital (`term_bonus_ret_pp`, `capital_conv_pp`); on death or surrender before the Rentenbeginn its pro rata share is paid (`term_bonus_exit_pp`). Neutral value `0.0` on every point | `term_bonus_ret_pp()`, `capital_conv_pp()`, `term_bonus_exit_pp()`, `benefit_death_pp()`, `benefit_lapse_pp()` |
| `bonus_res_pp_init` | number ≥ 0 | The reserve of the bonus per policy at the valuation date. Neutral value `0.0` on every point; paid in full on a death or surrender before the Rentenbeginn where `bonus_annuity_pp_init` is above 0 (`bonus_capital_exit_pp`) | `bonus_capital_ret_pp()`, `bonus_capital_exit_pp()`, `benefit_death_pp()`, `benefit_lapse_pp()` |
| `bonus_annuity_pp_init` | number ≥ 0 | The annual bonus annuity already allotted to a deferred annuity. Neutral value `0.0` on every point | none |
| `risk_bonus_pct` | number ≥ 0 | The bonus on the risk benefit in per cent. Neutral value `0.0` on every point | none |
| `bwr_key_init` | number ≥ 0 | The key by which valuation reserves are allotted, at the valuation date. Neutral value `0.0` on every point | none |
| `sockel_pp_init` | number ≥ 0 | The base amount of the participation in the valuation reserves per policy at the valuation date, set against the allotment. Neutral value `0.0` on every point | `val_reserve_pp()` (the Sockelbetrag as minimum of the reserve credited at the Rentenbeginn, "Sockelbeteiligung") |
| `prem_status` | enum {paying, complete, paid_up, deferred, paused, arrears, waiver} | The premium side of the contract's status, read by the core's `prem_status_mth`, the state of a month, which `paid_up` asks at the first month of a year and `prem_pp` through the core's `prem_flow_share_y(k)`, the share of the year's instalments due in a month in which the premium flows (`docs/core.md`, "The status and the phases"). Here `paying`, and `complete` on the point with `prem_form = single` | all, derived |
| `claim_status` | enum {none, call_phase, extension_phase, annuity, guarantee_runoff, survivor_annuity} | The benefit side of the contract's status, the phases included. Neutral value `none` on every point | none |
| `res_tariff_pp_init` | number | The reserve on the tariff basis per policy at the valuation date; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `res_claim_pp_init` | number ≥ 0 | The reserve of a benefit in payment per policy; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `topup_cum_pp_init` | number ≥ 0 | The top-ups paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `prem_rider_cum_pp_init` | number ≥ 0 | The rider premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `wd_cum_pp_init` | number ≥ 0 | The withdrawals taken per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_si_init` | number ≥ 0 | The paid-up sum insured at the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_annuity_pp_init` | number ≥ 0 | The paid-up annual annuity at the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_m_init` | int ≥ 0 | Months since the contract was made paid-up. Neutral value `0` on every point | none |
| `reinstate_count_init` | int ≥ 0 | Number of reinstatements up to the valuation date. Neutral value `0` on every point | none |
| `arrears_pp_init` | number ≥ 0 | The premium arrears per policy at the valuation date (*Beitragsrückstand*), set off once against the opening *Deckungskapital*, `av_open_pp()` ("Premium arrears set off against the account"). Neutral value `0.0` on every point; point 20 carries 100,00 € | `av_open_pp()` |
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
| `acq_open_pp_init` | number ≥ 0 | The acquisition cost per policy not yet amortised; 0 for the amount derived from the duration. Neutral value `0.0` on every point but 20 (400 EUR) | 20 |
| `acq_m_left_init` | int ≥ 0 | Months over which the open acquisition cost is still amortised. Neutral value `0` on every point but 20 (36 months) | 20 |
| `dyn_objections_init` | int ≥ 0 | Number of indexation steps declined up to the valuation date. Neutral value `0` on every point | none |
| `nv_count_init` | int ≥ 0 | Number of guaranteed insurability increases already taken. Neutral value `0` on every point | none |
| `nv_sum_used_init` | number ≥ 0 | The sum of guaranteed insurability increases already taken. Neutral value `0.0` on every point | none |
| `claims_count_init` | int ≥ 0 | Number of claims up to the valuation date. Neutral value `0` on every point | none |
| `transfer_in_pp_init` | number ≥ 0 | The capital transferred in from another provider per policy. Neutral value `0.0` on every point | none |
| `transfer_in_guar_pp_init` | number ≥ 0 | The guaranteed part of the capital transferred in per policy. Neutral value `0.0` on every point | none |
| `other_annuity_pp` | number ≥ 0 | The annual annuity from other contracts that counts towards a threshold. Neutral value `0.0` on every point | none |
| `manual_adj_pp_init` | number | A manual adjustment of the opening value per policy, a booked correction of the contract value (*Altlast der Bestandsführung*), positive or negative; added to the account at the valuation date in `av_open_pp()` ("Manual correction of the opening value"). Neutral value `0.0` on every point; point 20 carries −50,00 € | `av_open_pp()` |
| `bfz_share` | number, 0 to 1 | The share of the contract made paid-up. Neutral value `1.0` on every point | none |
| `reinstate_m` | int ≥ 0 | Policy month of the reinstatement; 0 for never. Neutral value `0` on every point | `reinstate_start_mth()` (the product's override), "The agreed reinstatement" |
| `dyn_end_m` | int ≥ 0 | Last policy month with indexation; 0 for never ending. Neutral value `0` on every point | `dyn_steps(k)` (the product's cell), "The agreed end of the Dynamik" |
| `dyn_form` | enum {premium, benefit} | Whether the indexation is set on the premium or on the benefit. Neutral value `premium` on every point | none |
| `dyn_step_form` | enum {annual, triennial} | The rhythm of the indexation steps. Neutral value `annual` on every point | none |
| `topup_m` | int ≥ 0 | Policy month of the top-up, counted from 1; 0 for never. Neutral value `0` on every point | `topup_year()`, `topup_pp()`, `account_move_columns()` (where with `topup_amount`) |
| `topup_amount` | number ≥ 0 | The amount of the top-up. Neutral value `0.0` on every point | `topup_pp()`, `topup_cost_pp()`, `account_move_columns()` (where with `topup_m`) |
| `topup_effect` | enum {term, benefit, fund, new_slice, prem_buyout, guarantee_new_basis, guarantee_unchanged} | What the top-up raises or changes. Neutral value `benefit` on every point | none |
| `nv_m` | int ≥ 0 | Policy month of the guaranteed insurability increase; 0 for never. Neutral value `0` on every point | none |
| `nv_sum` | number ≥ 0 | The sum or annual annuity of the increase. Neutral value `0.0` on every point | none |
| `nv_end_age` | int ≥ 0 | Age at which the guaranteed insurability ends. Neutral value `0` on every point | none |
| `wd_m` | int ≥ 0 | Policy month of the withdrawal, counted from 1; 0 for never. Neutral value `0` on every point | `wd_year()`, `account_move_columns()` (where with `wd_amount`) |
| `wd_amount` | number ≥ 0 | The amount of the withdrawal. Neutral value `0.0` on every point | `wd_pp()`, `account_move_columns()` (where with `wd_m`) |
| `call_from_m` | int ≥ 0 | Policy month from which the benefit may be called; 0 for never. Neutral value `0` on every point | `payout_call_mth()`, `claim_status_mth()` |
| `extend_term_m` | int ≥ 0 | Months by which the term is extended. Neutral value `0` on every point | none |
| `extend_m` | int ≥ 0 | Policy month from which the extension holds; 0 for never. Neutral value `0` on every point | none |
| `annuitize_share` | number, 0 to 1 | The share of the capital taken as an annuity. Here one less the point's `kapitalwahl_rate` | all, derived |
| `change_m` | int ≥ 0 | Policy month of an agreed change of the contract; 0 for never. Neutral value `0` on every point | `prem_freq_changes()`, with `prem_freq_next` |
| `prem_freq_next` | enum {annual, half_yearly, quarterly, monthly}, or `-` for empty | The premium payment frequency from the change month on. Neutral value `-` on every point | `prem_freq_changes()` |
| `prem_adj_m` | int ≥ 0 | Policy month of a premium adjustment; 0 for never. Neutral value `0` on every point | `prem_gross_level_pp_changes()`, with `prem_adj_factor` |
| `prem_adj_factor` | number > 0 | The factor of the premium adjustment. Neutral value `1.0` on every point | `prem_gross_level_pp_changes()`, with `prem_adj_m` |
| `transfer_in_m` | int ≥ 0 | Policy month of a transfer in from another provider; 0 for never. Neutral value `0` on every point | `transfer_in_year()`, `account_move_columns()` (where with `transfer_in_amount`) |
| `transfer_in_amount` | number ≥ 0 | The amount transferred in. Neutral value `0.0` on every point | `transfer_in_pp()`, `account_move_columns()` (where with `transfer_in_m`) |
| `transfer_out_m` | int ≥ 0 | Policy month of a transfer out to another provider; 0 for never. Neutral value `0` on every point | `transfer_out_rate()`, `transfer_out_pp()`, `exit_other_columns()` (where with `transfer_allowed`) |
| `transfer_allowed` | int, 0 to 1 | 1 where a transfer to another provider is allowed, 0 otherwise. Neutral value `1` on every point | `transfer_out_rate()`, `exit_other_columns()` (where with `transfer_out_m`) |
| `va_m` | int ≥ 0 | Policy month of a pension-rights split on divorce; 0 for never. Neutral value `0` on every point | none |
| `va_share` | number, 0 to 1 | The share split off. Neutral value `0.0` on every point | none |
| `va_origin` | int, 0 to 1 | 1 where the contract arose from a pension-rights split, 0 otherwise. Neutral value `0` on every point | none |
| `collective_exit_m` | int ≥ 0 | Policy month in which the contract leaves its group agreement; 0 for never. Neutral value `0` on every point | none |
| `ret_age` | int ≥ 0 | The age at which the annuity starts, in years; 0 where the class has none. Here `issue_age + deferment_period_m // 12` | all, derived |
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
| `lockin_pp_init` | number ≥ 0 | The gains locked in per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `lockin_rule` | enum {none, annual, monthly, plan} | The rule by which gains are locked in. Neutral value `none` on every point | none |
| `refund_base_pp_init` | number ≥ 0 | The base of the premium refund at the valuation date, per policy; 0 for the premiums paid, `prem_cum_pp_init`. Neutral value `0.0` on every point | none |
| `av_spread_diff_pp_init` | number ≥ 0 | The difference between the account with the acquisition charge spread over five years and the zillmerised account at the valuation date, per policy. Neutral value `0.0` on every point | none |
| `transition_annuity_m` | int ≥ 0 | The number of months a transition annuity is paid to the survivors after a death; 0 for none. Neutral value `0` on every point | none |

The rows after the tariff's own columns are the common columns of the schema of the model points (`docs/vorbau.md`; `docs/core.md`, "The schema of the model points"): each of the ten model point tables carries them, the core checks every value against the schema when the table is read, and no formula reads them yet. A row gives the allowed range and the neutral value every shipped point carries, or how the value is derived for the point. The tariff's own columns above them are described in the same form in `schema_columns.csv` of this folder, and the table carries exactly the columns the two descriptions name. The last three rows are the columns of the class that the schema build added beside the tariff's own: each stands at the end of `model_point_table.csv` with its neutral value on every point, is described in `schema_columns.csv` of this folder, is checked on reading and is read by no formula yet. `duration_init`, `prem_term_y`, `aufschub_y`, `rgz_years` and `pup_year`, where these notes name them, are no columns: they are the cells that give the columns `duration_m_init`, `prem_term_m`, `deferment_period_m`, `guarantee_period_m` and `pup_m` in the whole years and policy years the formulas count in (their rows above).

**The fourteen model points of the tariff.** Point 1 is the worked example's anchor cell. Point 2 states its
*Einmalbeitrag* in `prem_gross_level_pp`, the one premium column of every form. Between them the points
carry both premium forms, all four payment frequencies, two in-force cells on two legacy guarantee
vintages, both charge sets, all three death-benefit forms with and without surplus, all three payout
systems, five *Rentengarantiezeit* durations including zero, *Kapitalwahlrecht* take-ups of 0 %,
20 %, 30 % and 100 %, the *Dynamik*, both *Beitragsfreistellung* branches, and four boundary cases:
the paid-up conversion that fails the *Mindestversicherungsleistung* and is cashed out (8), full
commutation at *Rentenbeginn* (9), the guaranteed *Rentenfaktor* binding over a lower current one
together with a binding `guar_capital_pp` (13), and a *Rentengarantiezeit* of zero (9).

**The points of the schema build.** Points 15 to 24 were added by the schema build (`docs/vorbau.md`, stage A5). Each descends from one of the points 1 to 10: it carries that point's value in every column a formula reads, a `policy_id` of its own, and values that are not neutral in the new columns of one group of the schema of the model points (`docs/core.md`, "The schema of the model points"), columns the core checks and no formula reads. Its computation is therefore still that of the point it descends from, except where a rule already reads one of its new values (point 15, `net_tariff`, "The net tariff"; point 20, `acq_open_pp_init`, "The open acquisition cost"; point 19, `bonus_annuity_pp_init`, "The Bonusrente of the deferment", which the point's deferred annuity now pays, and `term_bonus_pp_init`, "Terminal bonus entitlement carried to the Rentenbeginn", which raises its conversion capital); the computation behind the other columns is not built. The values are settings of the build, each chosen within its column's range alone: they need not fit one another or the tariff, and the commit that first computes a column has to set the point right. The table names, per point, the point it descends from, the group and the columns set.

| # | Descends from | Group of the schema | Columns set, each with a value that is not neutral |
|---|---|---|---|
| 15 | 1 | keys (`tariff_generation` is `2025`, the generation of its *Beginnjahr* 2027 as on point 1; it carried `2017` until 2026-11-27) | `policy_id` = `DE-RV-0015`, `tariff_id` = `rente_einmalbeitrag`, `tariff_tier` = `kollektiv`, `tariff_line` = `komfort`, `layer` = `direct`, `pension_commitment` = `bolz`, `net_tariff` = `1`, `sales_channel` = `makler`, `collective_id` = `rahmen_a`, `surplus_group` = `gruppe_a`, `special_terms_id` = `sonder_a`, `benefit_exclusion_id` = `ausschluss_a` |
| 16 | 2 | contract and slices | `policy_id` = `DE-RV-0016`, `contract_id` = `DE-RV-0002`, `slice_no` = `2`, `slice_kind` = `dynamik`, `increment_basis` = `current`, `host_policy_id` = `DE-RV-0002`, `coinsurance_share` = `0.5` |
| 17 | 3 | persons, ages and dates | `policy_id` = `DE-RV-0017`, `issue_month` = `7`, `birth_month` = `9`, `main_due_month` = `7`, `contract_date_offset_m` = `6`, `tax_start_year` = `2026`, `smoker` = `N`, `lives` = `2`, `issue_age2` = `40`, `birth_year2` = `1985`, `birth_month2` = `3`, `sex2` = `F`, `smoker2` = `N`, `joint_form` = `last`, `life2_alive_init` = `0`, `occupation_class` = `BG2` |
| 18 | 4 | benefit and premium | `policy_id` = `DE-RV-0018`, `sum_assured` = `25000.0`, `policy_term_m` = `240`, `prem_current_pp` = `1260.0`, `prem_employer_share` = `0.5`, `premium_pattern_id` = `steigend_a`, `int_step_id` = `treppe_a`, `payout_plan_id` = `plan_a`, `benefit_schedule_id` = `linear_fallend`, `benefit_scale_id` = `delib_std`, `risk_rider_sum` = `10000.0`, `rating_factor` = `1.25`, `rating_add_permille` = `2.5`, `rating_age_shift` = `3`, `rating_end_m` = `60`, `rating_kind` = `medical`, `accident_rider_sum` = `20000.0`, `di_waiver` = `1`, `di_rider_annuity` = `6000.0`, `ci_share` = `0.5`, `care_rider_annuity` = `3000.0`, `survivor_rider_annuity` = `2400.0` |
| 19 | 5 | surplus (`surplus_use` is `ansammlung`, the value of point 5, since the product reads the column; it carried `bonusrente` until block 18 of phase B) | `policy_id` = `DE-RV-0019`, `surplus_use_next` = `ansammlung`, `surplus_switch_m` = `61`, `bonus_si_init` = `800.0`, `term_bonus_pp_init` = `120.0`, `bonus_res_pp_init` = `400.0`, `bonus_annuity_pp_init` = `60.0`, `risk_bonus_pct` = `0.25`, `bwr_key_init` = `150.0`, `sockel_pp_init` = `200.0` |
| 20 | 6 | status and in-force values | `policy_id` = `DE-RV-0020`, `claim_status` = `call_phase`, `res_tariff_pp_init` = `4200.0`, `res_claim_pp_init` = `900.0`, `topup_cum_pp_init` = `1000.0`, `prem_rider_cum_pp_init` = `300.0`, `wd_cum_pp_init` = `500.0`, `paid_up_si_init` = `15000.0`, `paid_up_annuity_pp_init` = `480.0`, `paid_up_m_init` = `12`, `reinstate_count_init` = `1`, `arrears_pp_init` = `100.0`, `deferred_prem_pp_init` = `200.0`, `deferral_m_left` = `6`, `deferral_interest` = `1`, `deferral_instalments_left` = `12`, `pause_m_left` = `3`, `pause_m_used_init` = `6`, `pause_effect` = `term`, `loan_pp_init` = `2000.0`, `loan_rate` = `0.04`, `prem_deposit_pp_init` = `1500.0`, `admin_res_pp_init` = `75.0`, `res_topup_pp_init` = `950.0`, `acq_open_pp_init` = `400.0`, `acq_m_left_init` = `36`, `dyn_objections_init` = `2`, `nv_count_init` = `1`, `nv_sum_used_init` = `10000.0`, `claims_count_init` = `1`, `transfer_in_pp_init` = `8000.0`, `transfer_in_guar_pp_init` = `7000.0`, `other_annuity_pp` = `1200.0`, `manual_adj_pp_init` = `-50.0` |
| 21 | 7 | agreed future events | `policy_id` = `DE-RV-0021`, `bfz_share` = `0.5`, `reinstate_m` = `133`, `dyn_end_m` = `240`, `dyn_form` = `benefit`, `dyn_step_form` = `triennial`, `topup_m` = `61`, `topup_amount` = `5000.0`, `topup_effect` = `fund`, `nv_m` = `73`, `nv_sum` = `10000.0`, `nv_end_age` = `50`, `wd_m` = `85`, `wd_amount` = `2000.0`, `call_from_m` = `241`, `extend_term_m` = `60`, `extend_m` = `229`, `annuitize_share` = `0.5`, `change_m` = `49`, `prem_freq_next` = `quarterly`, `prem_adj_m` = `37`, `prem_adj_factor` = `0.9`, `transfer_in_m` = `25`, `transfer_in_amount` = `8000.0`, `transfer_out_m` = `145`, `transfer_allowed` = `0`, `va_m` = `97`, `va_share` = `0.5`, `va_origin` = `1`, `collective_exit_m` = `109` |
| 22 | 8 | annuity and benefit phase | `policy_id` = `DE-RV-0022`, `ret_age` = `68`, `ret_month` = `7`, `ret_age_earliest` = `62`, `ret_age_latest` = `72`, `ret_shift_m` = `-12`, `rf_guar_share` = `0.5`, `rf_form` = `guar_only`, `rf_int` = `0.0125`, `rf_clause` = `trustee`, `rf_reduced` = `1`, `annuity_guar_pp` = `1800.0`, `guarantee_period_m_next` = `180`, `annuity_death_form` = `capital_less_annuity`, `annuity_term_m` = `240`, `annuity_freq` = `quarterly`, `annuity_freq_next` = `annual`, `annuity_timing` = `arrears`, `annuity_esc_rate` = `0.01`, `survivor_share` = `0.6`, `annuity_pp_init` = `2400.0`, `annuity_sur_pp_init` = `120.0`, `annuity_sur_guar_pp_init` = `60.0`, `annuity_duration_m_init` = `24`, `guarantee_m_left_init` = `36`, `annuity_paid_cum_pp_init` = `4800.0`, `capital_conv_pp_init` = `60000.0`, `payout_arrears_pp_init` = `200.0`, `overpaid_pp_init` = `100.0`, `cover_end_age` = `65`, `prem_end_age` = `60`, `karenz_m` = `6`, `karenz_m_left_init` = `3`, `claim_duration_m_init` = `18`, `claim_pending_m_init` = `4` |
| 23 | 9 | funds and guarantee | `policy_id` = `DE-RV-0023`, `fund_units_init` = `50.0`, `unit_price_init` = `105.0`, `surplus_units_init` = `5.0`, `fund_id` = `fonds_a`, `fund_alloc_id` = `mix_a`, `fund_alloc_next_id` = `mix_b`, `fund_switch_m` = `61`, `rebalancing` = `1`, `glide_rule_id` = `standard`, `units_guard_init` = `20.0`, `unit_price_guard_init` = `102.0`, `guar_level` = `0.8`, `guarantee_base` = `savings`, `guarantee_scope` = `surrender`, `lockin_pp_init` = `1000.0`, `lockin_rule` = `annual` |
| 24 | 10 | the tariff's own new columns | `policy_id` = `DE-RV-0024`, `refund_base_pp_init` = `6000.0`, `av_spread_diff_pp_init` = `45.0`, `transition_annuity_m` = `24` |

**One constraint the table must satisfy and the model asserts.** `av_spread_pp` (below) is seeded
equal to `av_pp_init` on an in-force point, which is exact only once the acquisition charge is
amortised under both treatments, so every in-force point has `duration_init ≥ surr_spread_years = 5`
**[std]**. Points 6 and 14 open at durations 22 and 10.

---

## State variables

| Variable | Description | Updated |
|---|---|---|
| `proj_len_y`, `proj_len` | `omega_age − issue_age` policy years, and `12 ×` that as the exclusive end of the frame in months | once per model point |
| `duration(t)`, `policy_year(t)`, `is_anniv(t)` | The bridge between the two clocks: the 0-based policy year of month `t`, its 1-based label, and whether `t` is the year's last month | derived |
| `age(t)` | Attained age in month `t` = `issue_age + duration(t)`; **steps on the anniversary** | annual step |
| `calendar_year(t)` | `issue_year + duration(t)`, also stepping on the anniversary; the year of the declared rate, and the year the generational mortality table's rate at `age(t)` refers to, `birth_year() + age(t)`, on every shipped point, whose column `birth_year` is `issue_year − issue_age` | annual step |
| `pols_if(t)` | Policies in force at the **start of month** `t`; `pols_if(t_start()) = pols_if_init()` | monthly recursion |
| `pols_annuity(t)` | The count the annuity instalment is **paid on** — the annuitised count inside the *Rentengarantiezeit*, survivors after it, zero before *Rentenbeginn* | monthly |
| `av_pp(k)` | *Deckungskapital* per policy at the start of policy year `k` | annual recursion |
| `av_pp_at(k, timing)` | `"BEF_PREM"`, `"AFT_PREM"`, `"AFT_INT"` | within policy year `k` |
| `av_sur_pp(k)`, `av_sur_pp_at(k, timing)` | *Ansammlungsguthaben* per policy, and its within-year points | annual recursion |
| `av_spread_pp(k)`, `av_spread_pp_at(k, timing)` | The parallel *Deckungskapital* in which the acquisition charge is spread evenly over the first five contract years — the § 169 Abs. 3 VVG floor [REG-R28] | annual recursion |
| `spread_diff_pp(k)` | `av_spread_pp(k) − av_pp(k)`; the only quantity by which the two accounts differ | annual recursion |
| `capital_conv_pp` | Conversion capital struck at *Rentenbeginn* | once |
| `annuity_rate_appl` | `max(rf_guar_pp, annuity_rate_curr)` [S4] | once |
| `annuity_guar_mth_pp` | *garantierte Rente*, monthly, struck at *Rentenbeginn* | once |
| `annuity_sur_mth_pp(k)` | *Überschussrente*, monthly, by payout system; steps on the anniversary | annual |
| `annuity_pp(t)` | The instalment actually paid in month `t`: `G + U(duration(t))` | monthly |
| `mort_rate_tariff(t)`, `mort_rate(t)` | First-order (tariff, the unisex blend) and second-order (best-estimate, the own sex) **annual** mortality, flat across a policy year | lookup |
| `mort_rate_mth(t)`, `lapse_rate_mth(t)` | The **monthly** rates the recursion applies, each `1 − (1 − r)^(1/12)` | derived |
| `lapse_rate(t)` | **Annual** surrender rate; **0** from *Rentenbeginn* | lookup |

There is **no** paid-up sub-population state: *Beitragsfreistellung* is a deterministic election at a
stated policy year rather than a continuous decrement, for the reason given under *Policyholder
behaviour modelling*. There is **no** *Bonusrente* ledger in the accumulation phase, and **no**
survivor's-annuity state.

---

## Assumption inputs

**The seven input files.** All inputs are **external CSVs beside `run.py`** (the three files of the schema of the model points, `schema_columns.csv`, `schema_values.csv` and `schema_neutral.csv`, lie beside them, the first two read by the core), read once per model by
the unparameterized `Data` Space (the `annuallife/TradLife_A` layout). Every file but the model point
table carries a per-row `provenance` column, this library's second ruling.

| File | Index columns | Value columns |
|---|---|---|
| `model_point_table.csv` | `point_id` | the 209 further columns of the table above: the model-point attributes of the tariff, the common columns of the schema and the three columns of the class the schema build added (**provenance-exempt**) |
| (no mortality file) | — | the death rates come from the table `dav2004r_proxy` of the core's table factory, chosen by the row `mort_table` of `param_tariff_type.csv`; its parameters are rows of `core/Core/Data/param_tables.csv` |
| `decl_rate_table.csv` | `scenario_id`, `calendar_year` | `decl_rate`, `provenance` |
| `rentenfaktor_table.csv` | `rf_scenario_id`, `age` | `annuity_rate_curr`, `provenance` |
| `charge_table.csv` | `cost_group` | `charge_acq_bsum_once`, `stornoabzug_rate`, `provenance` |
| `lapse_table.csv` | `policy_year` | `lapse_rate`, `provenance` |
| `prem_freq_table.csv` | `prem_freq` | `instalments` (**recorded, not applied**), `prem_freq_load`, `provenance` |
| `param_tariff_type.csv` | `item` | `value`, `basis`, `provenance` |
| `generation_table.csv` | `tariff_generation` | `first_issue_year`, `last_issue_year`, `rechnungszins`, `provenance`; beside the seven, read by no cell ("The tariff generations" below) |

`param_tariff_type.csv` holds every scalar [std] assumption that is neither a charge nor a rate table,
each with its `value`, `basis` and `provenance`; `uv run python tools/params.py klassische_rentenversicherung`
lists every item the tariff reads with its value and layer, the house-wide and technical items
(`check_tol` and `expense_infl` among them) in the core file `core/Core/Data/param_core.csv`. Keeping them in a file rather than in
`Projection` References is what gives each of them its own provenance tag.

### The tariff generations

`generation_table.csv` lists the generations of the tariff, each a value of the shared list
`tariff_generation`, with the window of issue years it was sold in (`first_issue_year` to
`last_issue_year`) and its *Rechnungszins* (`rechnungszins`), every row with the provenance
`decision of the owner, 2026-11-27`. The windows follow one another without a gap or an overlap,
and a generation's rate is at or below the *Höchstrechnungszins* of every issue year of its window;
the generations start with the market start of the class, and a tariff runs on until a falling
*Höchstrechnungszins*, a change of law or a change of table forces a new one. The classic deferred
annuity and the immediate annuity are one tariff family and share these generations.

| Generation | Issue years | *Rechnungszins* |
|---|---|---|
| `1987` | 1987–1994 | 3,50 % |
| `1994` | 1995–1999 | 4,00 % |
| `2000` | 2000–2003 | 3,25 % |
| `2004` | 2004 | 2,75 % |
| `2005` | 2005–2006 | 2,75 % |
| `2007` | 2007–2011 | 2,25 % |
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

### (a) Contractual and guaranteed elements (cited)

| Input | Value / rule | Basis |
|---|---|---|
| *Deckungskapital* recursion | The *Sparbeitrag* — the premium net of the tariff costs and the *Risikobeitrag* — accumulated at the *Rechnungszins*: *"indem wir die eingezahlten Beiträge abzüglich der tariflichen Kosten und Risikobeiträge mit dem tariflichen Garantiesatz von 0,90 Prozent p. a. verzinsen"* | [S8] § 1 Abs. 2; [S11] § 27 Abs. 1; ordering **[std]** |
| *Rechnungszins* | A model-point attribute; 1,00 % for the 2027 issues, 2,75 % and 0,90 % on the two legacy points of 2005 and 2017 | [R7] [R11] [REG-R14] [REG-R15] |
| *Höchstzillmersatz* | **25 ‰** of the *Beitragssumme* from 1 January 2015 — § 4 Abs. 1 Satz 2 DeckRV, *"Der Zillmersatz darf 25 Promille der Summe aller Prämien nicht überschreiten"* — **40 ‰** before, the rate at conclusion applying for the whole term (§ 4 Abs. 4) | [R7]; [REG-R16] [REG-R20]; restated by four carriers as "2,5 % der Beiträge" [S1] § 14, [S4] § 11, [S8] § 8, [S9] § 16 |
| § 169 Abs. 3 surrender floor | At least the *Deckungskapital* that results from spreading the charged acquisition and distribution costs **evenly over the first five contract years**, *"die aufsichtsrechtlichen Regelungen über Höchstzillmersätze bleiben unberührt"* | [R1] at article level; [REG-R28]; [S1] § 12 Abs. 3, [S4] § 10 Abs. 3, [S8] § 7 Abs. 3, [S9] § 16 Abs. 4, [S11] § 34 Abs. 2 |
| § 169 Abs. 5 *Stornoabzug* | Permitted only if **agreed, quantified and appropriate**; a deduction for unamortised acquisition costs is void | [R1] [REG-R28] |
| § 165 paid-up value | Computed on the premium calculation basis, **on the basis of the § 169 Abs. 3–5 surrender value**, and tabulated per insurance year | [R2] [REG-R28] |
| § 165 minimum benefit | Below the *Mindestversicherungsleistung* the contract is **cashed out at the surrender value including profit shares**, not made paid-up; from *Rentenbeginn* (`duration ≥ aufschub_y`) there is no surrender at all | [R2] |
| Death benefit before *Rentenbeginn* | *Beitragsrückgewähr* (premiums paid, *ohne Zinsen*), the accumulated *Deckungskapital*, or the larger of the two; optionally plus the attributable surplus; or **no benefit at all** where no extension is bought | [S8] § 1 Abs. 1; [S9] § 1 Abs. 3 for the `max` form; [S4] § 1 Abs. 2–3; [R24] |
| Conversion capital | Includes *Überschussbeteiligung* and *Bewertungsreserven*, subject to a minimum guaranteed contract value | [S9] |
| Conversion rule | `monthly annuity = capital / 10 000 × Rentenfaktor` — *"wie viel Rente wir Ihnen monatlich je 10.000 Euro … zahlen"* | [S11] § 52 Abs. 1; [S14] § 2 Abs. 5; [S18]; [R24] |
| *Rentenfaktor* applied | `max(garantierter, aktueller)` — the annuity on the bases current at *Rentenbeginn* against the *garantierte Mindestrente*, the higher paid, tested at NÜRNBERGER **at each monthly instalment** | [S9] § 1 Abs. 1; [S14] § 2 Abs. 3 and 6; [S18]; [R24] |
| *Bewertungsreserven* | *hälftige* participation under § 153 Abs. 3 Satz 2 VVG, **crystallised at the transition to annuity payment** — § 153 Abs. 4, *"Bei Rentenversicherungen ist die Beendigung der Ansparphase der nach Absatz 3 Satz 2 maßgebliche Zeitpunkt"* — and continuing in payment by contract | [R4] at article level; [S4] § 3 Abs. 2; [S15]; [REG-R24] |
| Annuity | Monthly **in advance**, for life, from *Rentenbeginn* — *"monatlich, jeweils zum Monatsersten"*; *garantierte Rente* plus *Überschussrente*, only the first guaranteed, the RfB-financed part promised *"jeweils nur für ein Versicherungsjahr"* | [S9] § 1 Abs. 1; [S4] § 3 Abs. 7; [R20] [R24] |
| *Rentengarantiezeit* | Payment continues until the agreed years expire, *"unabhängig davon, ob die versicherte Person diesen Termin erlebt"*; commutable to a present value at the payout-phase *Rechnungszins* | [S1] § 1 Abs. 4; [S4] § 1 Abs. 4 and § 10 Abs. 14; [S9] § 1 Abs. 5; [R17] [R24] |
| Surrender in payment | None | [REG-R28]; reading **[std]** |
| Mortality basis | **DAV 2004 R (Aggregattafel)**, a *Generationentafel*, first order carrying safety margins over second order; carriers derive their own tables from it (*NÜRNBERGER Tafel 2013R*, *Debeka 01/21 R*) | [S4] § 1 Abs. 6, [S5] [S6] [S7] [S16]; [S9] [S11] for the derived tables; [R12] [R13] [REG-R47] [REG-R49] |
| Unisex tariff | Sex may not enter premium or benefit for contracts from 21 December 2012; the generations 1987 to 2012 named in `param_keyed.csv` keep the own sex in the first-order rate (decision of the owner, 2026-11-30) | [REG-R34] |

### (b) Insurer-discretionary current elements (snapshot; revisable annually)

Everything in this class is a **declaration**, not a promise: the GDV model wording says so in terms —
*"Die Höhe der Überschussbeteiligung hängt von vielen Einflüssen ab, die nicht vorhersehbar und von
uns nur begrenzt beeinflussbar sind. … Die Höhe der künftigen Überschussbeteiligung kann also nicht
garantiert werden. Sie kann auch Null Euro betragen."* [S1] § 2 Abs. 7. **One carrier's rates are now
established** (gap 4 closed): Bayern-Versicherung's *Überschussverteilung 2026* declares the annuity
*Zinsüberschussanteil* for tariff generations 2015–2025 as **3 % less the *Rechnungszins*** before the
*Rentenbeginn* and 3,35 % less it during the *Rentenbezug*, against 2,25 % and 2,5 % for 2025 [S15] —
so the total interest credited is 3,00 % for 2026. **The values below are unchanged and remain
[std]**; they are a scenario path, not that declaration, and `model.md` records the divergence.

| Input | Value | Basis |
|---|---|---|
| Declared *laufende Verzinsung* `decl_rate` | **2,55 % p.a.** level on the `base` path; **1,50 %** on the `low` path | **[std]** (i) |
| Surplus rate `bonus_rate(t)` | `max(0, decl_rate(t) − rechnungszins)` — **1,55 %** on the 1,00 % vintage, **0 %** on the 2,75 % vintage | mechanic [R24] [REG-R53]; **[std]** level |
| Interest credited on the *Ansammlungsguthaben* | at `decl_rate(t)`, the full declared rate | mechanic [R24]; **[std]** (ii) |
| *Bewertungsreserven* rate at *Rentenbeginn* `bwr_rate` | **1,5 %** of the accumulated value | mechanic [S4] [R4]; level **[std]** (iii) |
| *aktueller Rentenfaktor* at *Rentenbeginn* | **32,00 €** per month per 10 000 € at age 67 on the `base` path; **25,50 €** `low`; **35,00 €** `high` | mechanic [S13] [R24]; level **[std]** (iv) |
| *Überschussrente* rate `sur_ann_rate` (`konstant`) | **12 %** of the *garantierte Rente*, level | mechanic [R20]; level **[std]** (v) |
| *Überschussrente* growth `sur_ann_growth` (`volldynamisch`) | **1,5 % p.a.** compound on the *garantierte Rente* | mechanic [R20] [R24]; level **[std]** (v) |
| `teildynamisch` split `sur_ann_theta` | **0,5** — half the constant increment plus half the growth rate | mechanic [R20] [R24]; **[std]** (v) |
| *Überschussrente* first-year share `sur_ann_fall_rate` (`fallend`) | **18 %** of the *garantierte Rente* in the first payout year | product rule, decision of the owner, 2026-12-08; level **[std]** (vi) |
| *Überschussrente* yearly decline `sur_ann_fall_decay` (`fallend`) | **4 %** less each payout year than the year before | product rule, decision of the owner, 2026-12-08; level **[std]** (vi) |
| Additional annuity at payment start `sur_ann_zd_rate` (`zusatzdynamik`) | **8 %** of the *garantierte Rente* in the first payout year | product rule, decision of the owner, 2026-12-08; level **[std]** (vii) |
| Yearly increase of the whole annuity `sur_ann_zd_growth` (`zusatzdynamik`) | **0,5 %** a year on the *garantierte Rente* and the *Überschussrente* together | product rule, decision of the owner, 2026-12-08; level **[std]** (vii) |

(i) Anchored on the only public *market averages* the library has: the average *laufende Verzinsung*
for 2025 was **2,53 % Klassik / 2,58 % Neue Klassik**, and for 2026 the sources give 2,6–2,7 %, 2,87 %
and 2,54 % — three incompatible averages [REG-R53]. 2,55 % sits inside the 2025 pair and is a market
average, not a carrier's declaration. **A carrier's declaration is now available and is not this
number**: Bayern-Versicherung's *Überschussverteilung 2026* credits a total of **3,00 %** before the
*Rentenbeginn* (2025: 2,25 %) and **3,35 %** during the payout phase (2025: 2,5 %) on tariff
generations 2015–2025 [S15]. The shipped path stays at 2,55 % because it is a market-average scenario
rather than one carrier's book, and because changing it moves the worked example and the golden
tests; the divergence is recorded rather than absorbed. **The declared rate is the *Garantieverzinsung* plus the
*laufende Zinsüberschussbeteiligung*, never a surplus on top of the guarantee** [REG-R53]; that is
what the `max(0, ·)` in `bonus_rate` implements, and it is why the 2,75 % legacy point receives no
interest surplus at all — a real and important German result, not a modelling artefact.
(ii) The *Ansammlungsguthaben* mechanic is established in a carrier's own definition — the surpluses
are credited to an *Überschussguthaben* and accumulated with interest, the interest credited at each
policy year end, on termination, and for an annuity also at the start of annuity payment or on
commutation [S15]; [S4] § 3 Abs. 6 says the same and adds that the balance is paid out on death,
surrender or commutation. **Neither states the rate.** Crediting the full declared rate rather than the *Rechnungszins* is [std]; the
alternative is a documented variant and moves the anchor cell's final *Ansammlungsguthaben*
materially.
(iii) The mechanic is now statutory rather than restated: § 153 Abs. 3 Satz 2 VVG allots the amount
determined at termination *"zur Hälfte"*, and § 153 Abs. 4 makes the *Beendigung der Ansparphase* the
relevant moment for an annuity [R4]; [S4] § 3 Abs. 2 and [S15] apply it. **No amount, ratio or
reserve level is established** anywhere.
1,5 % of the accumulated value is a placeholder sized to be visible without dominating.
(iv) See product spec footnote 9. Chosen so that the anchor cell's `max()` resolves **upward** (the
current factor wins) and point 13's resolves **downward** (the guarantee binds), because a rule with
one branch never exercised is a rule no test covers.
(v) The three systems are established and their *directions* are established — the constant form is
set from a whole-period projection and **falls if the insurer earns less**, the fully dynamic form
adjusts annually to actual surplus development, and the partial form is a stated combination of the
two [R20] [R24] — and two carriers now name them in their own AVB: *Garantie-PLUS-Rente* /
*Bonus-PLUS-Rente* / *Bonusrente* [S4] § 3 Abs. 7, and *dynamische Überschussrente* /
*teildynamische Bonusrente* [S9] § 2 Abs. 5 c). The fully dynamic form is confirmed to ratchet —
*"Die jeweils erreichte Rentenhöhe kann nicht mehr sinken"* [S9] — while the level form is confirmed
not to be guaranteed, the RfB-financed part being promised *"jeweils nur für ein Versicherungsjahr"*
[S4]. **No level, rate or split is established for any of them.**

(vi) The fourth system, `fallend`, is a rule of this product and not a carrier's form. It is set by the
owner's decision of 2026-12-08: the surplus annuity of the first payout year is `sur_ann_fall_rate` (18 %)
of the guaranteed annuity, and it falls by `sur_ann_fall_decay` (4 %) in each later payout year. Both
parameters are **[std]**; no source establishes their level.

(vii) The fifth system, `zusatzdynamik`, is likewise a rule of this product, set by the owner's decision of
2026-12-08. From the start of payment the whole annuity, guaranteed and surplus together, is raised at once
by `sur_ann_zd_rate` (8 %) of the guaranteed annuity, and it rises by `sur_ann_zd_growth` (0,5 %) in each
later payout year. Both parameters are **[std]**; no source establishes their level.

### (c) Behavioural and experience assumptions (the modeller's view)

**Every input in this class is [std] and none has any evidence behind it** (gap 20): no German lapse
rate, no *Beitragsfreistellung* rate, no *Kapitalwahlrecht* take-up rate and no market *Stornoquote*
was returned by any search for this product.

**Mortality.** The first-order basis is **DAV 2004 R**, a *Generationentafel* which is the property
of the Deutsche Aktuarvereinigung, is not public and is **not shipped** [S8] [R12] [R13] [REG-R49].
The tariff chooses `dav2004r_proxy` of the core's table factory (the row `mort_table`), a **[std]
proxy** with the structure the real table has and none of its values: a sex-distinct base rate
`q_base(sex, x)` for base year **2005** [R13] and an annual improvement rate `improve(x)`, read as

    q(sex, x, g) = q_base(sex, x) × (1 − improve(x))^( g + x − 2005 ),    g = birth_year()

which is the generational form the reference library requires of any annuity proxy, built the way it
recommends: a base table times a cumulative improvement factor, anchored to Destatis's own
*Generationensterbetafeln* as the free redistributable analogue [REG-R49] [REG-R52]. The base rate is
Gompertz, **`q_base(M, x) = 0,008 × 1,11^(x − 65)`**, women at 0,6 of men, closed with `q = 1` at
120; `improve(x)` is **2,5 % p.a. up to age 75, grading linearly to 1,25 % at 90 and to zero at 120**
**[std]** — round Setzungen of the table factory's values package (Moritz, 2026-11-18), a deliberate
simplification of the *Starttrend* / *Zieltrend* structure the German construction actually uses,
and documented as one rather than presented as a replication [REG-R49].

The tariff rate is the unisex blend of the table for the generations from 2013 on, and the table of the own sex for the generations 1987 to 2012 named in `param_keyed.csv` (`mort_tariff_unisex` = 0, decision of the owner, 2026-11-30); the second-order (best-estimate) basis is the own sex loaded:

    mort_rate_tariff(t) = 0,45 q(M, x(t), g) + 0,55 q(F, x(t), g),    mort_rate(t) = q(sex, x(t), g) × 1.15  [std]

**The factor is above one and that is the whole point.** For an annuity, prudence means assuming
mortality **lower** than expected, so the first-order table sits below best estimate, and the safety
margin runs in **two dimensions** — level and trend [REG-R47] [REG-R49]. The blend, 45 % men (the row `unisex_mix_male`), keeps `sex` out of the charge scale [REG-R34]. The same table is used for
the accumulation-phase death benefit, which is the German peculiarity worth naming: an annuity table
prices a death benefit, so that benefit is systematically **under**-charged relative to a
death-business basis such as DAV 2008 T [REG-R48], and the *Beitragsrückgewähr* design exists partly
because it makes the mismatch immaterial — the benefit is the premiums, not a sum insured.

**Lapse (*Storno*).** `lapse_table.csv`, keyed by the **contractual policy year** (`policy_year`,
1-based, so the lookup goes through `policy_year(t) = duration(t) + 1` and the twelve months of a
policy year all read the same row), and **zero from *Rentenbeginn***:

| Duration | 1 | 2 | 3 | 4–7 | 8–11 | **12** | 13+ | payout |
|---|---|---|---|---|---|---|---|---|
| `lapse_rate` **[std]** | 6,0 % | 5,0 % | 4,5 % | 4,0 % | 3,5 % | **6,0 %** | 3,0 % | 0 % |

The **duration-12 step is the only shaped feature and it is the one with a reason**: § 20 Abs. 1
Nr. 6 EStG makes half the gain taxable only where the contract has run **at least twelve years** and
payment falls after completion of the **62nd year of life**, so German Schicht-3 surrenders are
suppressed approaching duration 12 and spike at it [R6] [REG-R45]. That is the German analogue of the
eight-year threshold that drives French *assurance vie* behaviour, and delib models it the same way
frlib does — as a duration-dependent shape with the threshold named and the level [std]. The level of
every cell is unsourced.

**Election rates.** `kapitalwahl_rate` is a **model-point attribute**, base **30 %** [std]. It is not
a behavioural formula, and the notes say why: the annuitise-or-commute decision is a **tax
comparison** — 18 % of each instalment at the marginal rate against half the *Unterschiedsbetrag*
taxed once [R5] [R6] [REG-R41] [REG-R45] — and this model computes no tax, so the rate stands in for
a calculation it does not perform. `pup_year` is likewise a deterministic election rather than a
rate.

**Expenses (all levels [std]; no German carrier publishes any of them, gap 14).**

| Input | Value | Note |
|---|---|---|
| Acquisition `expense_acq_pp_once` | **400,00 €** per contract at issue, new business only, on the *Stammscheibe* only | **[std]** |
| Maintenance, accumulation `expense_admin_pp_ann` | **45,00 €** per contract p.a., inflating; a twelfth a month, on the *Stammscheibe* only | **[std]** |
| Administration, payout `expense_annuity_pp_ann` | **30,00 €** per contract p.a., inflating; a twelfth a month, on the *Stammscheibe* only | **[std]** |
| Settlement `expense_claim_pp_once` | **120,00 €** per death, surrender or commutation event | **[std]** |
| Inflation `expense_infl` | **2,0 % p.a.**, the house-wide rate of the core file `param_core.csv`, compounding in **policy years** and stepping on the anniversary | **[std]** |

**Charges — and the distinction from expenses is load-bearing.** A *charge* is a deduction the tariff
makes from the premium or the *Deckungskapital*; it moves money **inside** the contract and produces
**no cash flow**. An *expense* is the insurer's actual outgo and is a cash flow. Confusing them is
pitfall 6. `charge_table.csv` holds one row per cost group, keyed by `cost_group`, with the items the
groups differ in; the items equal in both are rows of `param_tariff_type.csv`, each with its `provenance`:

| Item | `zillmer_25` | `zillmer_40` | Basis |
|---|---|---|---|
| `charge_acq_bsum_once` | 0,025 of the *Beitragssumme* | 0,040 | cap [REG-R16]; use of the cap **[std]** |
| (not in the table: core item `surr_spread_years`, 5) | — | — | § 169 Abs. 3 [REG-R28] |
| `charge_admin_prem_inst` (`param_tariff_type.csv`) | 0,040 of each gross premium | 0,040 | **[std]** |
| `charge_admin_av_ann` (`param_tariff_type.csv`) | 0,0020 p.a. of the *Deckungskapital* | 0,0020 | **[std]** |
| `charge_admin_pup_av_ann` (`param_tariff_type.csv`) | 0,0030 p.a. while premium-free | 0,0030 | **[std]** |
| `charge_admin_sur_av_ann` (`param_tariff_type.csv`) | 0,0005 p.a. of the *Ansammlungsguthaben* at the end of each policy year of the *Aufschubzeit*, after the surplus credit; only where `av_sur_pp_init` is above 0 | 0,0005 | **[std]**; "The administration charge on the *Ansammlungsguthaben*" |
| `stornoabzug_rate` | 0,020 of the pre-deduction value | 0,000 | conditions [R1] [REG-R28]; level and flat, duration-free shape **[std]** — observed forms are none [S8] [S9], a flat 250 EUR [S4], or percentages tapering to nil over the last ten years [S11] |
| `min_annuity_mth` (`param_tariff_type.csv`) | 30,00 € a month | 30,00 € | § 165 threshold [R2]; level **[std]**, against 25,00 € a month at two carriers [S4] [S9] |
| (not in the table: no payout administration charge) | — | — | **not applied** — see pitfall 12 |
| `acq_total_bsum_makler` (`param_tariff_type.csv`) | 0,040 of the *Beitragssumme*, the total *Abschlusskosten* of a makler contract, of which 0,025 zillmered | 0,040, of which nothing zillmered | **[std]**; "The makler surcharge" below |
| `acq_surcharge_years` (`param_tariff_type.csv`) | 5 policy years (1 on a single premium) | 5 | **[std]**; "The makler surcharge" below |
| `acq_run_prem_direkt` (`param_tariff_type.csv`) | 0,0250 of each premium over the premium term, the direkt channel's running acquisition charge, zillmer rate 0 | 0,0250, zillmer rate 0 | **[std]** (task Vertriebsweg direkt); "The direkt running charge" below |
| `acq_open_pp_init` / `acq_m_left_init` (model point) | the open acquisition cost per policy at the valuation date and its repayment months; above 0 they replace the zillmered balance still open | the same | **[std]** (task offene Abschlusskosten); "The open acquisition cost" below |
| `charge_acq_sp_once` (`param_tariff_type.csv`) | 0,025 of the amount of an agreed top-up, taken from the *Deckungskapital* in the year of the top-up; 0 on a net tariff | 0,025 | decision of the owner, 2026-12-01; "The agreed top-up" below |
| `call_min_age` (`param_tariff_type.csv`) | 62 years, the minimum age of the insured at which the annuity may be called in the call phase | 62 | decision of the owner, 2026-12-01; "The call of the annuity in the call phase" |

**The makler surcharge (sales channel `makler`, [std]).** On `sales_channel = makler`
the total *Abschlusskosten* are `acq_total_bsum_makler` = 40 ‰ of the *Beitragssumme*. Only the cost
group's own rate is zillmered (`alpha_rate`, unchanged); the rest up to 40 ‰ is the surcharge
`σ(k)`, that is 15 ‰ on `zillmer_25` and nothing on `zillmer_40`. It is collected in
`acq_surcharge_years` = 5 equal instalments in policy years 1 to 5 (`k = 0 … 4`) out of the premium of
the year, as the other charges are, and it reduces the *Sparbeitrag* and the *Deckungskapital*. A
policy year without a premium (*beitragsfrei*, or after the end of the premium term) loses its
instalment; it is not carried forward. On a single premium the whole surcharge falls in the first
policy year. The surcharge does not enter `zillmer_amount`, `α̃(k)` or the § 169 Abs. 3 floor, which
stay on the zillmered part alone. On `net_tariff = 1` the rule does not apply, whatever the channel;
on `standard` and `direkt` it is zero. The instalment is a charge, so it is in `charge_due_pp`, and
`check_prem_split` reads it through that cell.

**The direkt running charge (sales channel `direkt`, [std]).** On `sales_channel = direkt` there is
no zillmered acquisition charge: the *Zillmersatz* is 0 whatever the cost group, so `zillmer_amount`
is 0, `α(k)` and `α̃(k)` are 0, and the § 169 Abs. 3 floor is struck on a zero *Zillmersatz*.
The insurer's actual acquisition expense per policy, `expense_acq_pp_once`, and `alpha_rate` stay as
they are. Instead the tariff takes `acq_run_prem_direkt` = 2,5 % of each premium `P(k)` over the whole
premium-paying term, `ξ(k)`. It is taken from the premium of the year and, where the premium does not
cover it, from the *Deckungskapital*, as the other charges are, and it is part of `charge_due_pp`. A
policy year without a premium carries none. A single premium carries none either, as on `KLV_DE_S`,
where the running cost is likewise not charged on an *Einmalbeitrag*. On `net_tariff = 1` the rule does
not apply, whatever the channel; on `standard` and `makler` it is zero.

**The open acquisition cost (`acq_open_pp_init` above 0, [std], task offene Abschlusskosten).** An
in-force contract may still owe part of its acquisition cost at the valuation date. Where the column
`acq_open_pp_init` = `A₀` is above 0, that amount per policy replaces the zillmered balance the model
would otherwise derive from `zillmer_amount − alpha_amort_pp_init`. It is repaid out of the premium in
equal monthly parts `A₀ / acq_m_left_init`, the first in month `t_start()`, so the rate of a policy year
`k` is the number of those months that fall into the twelve months of the year, times the part. The
rate is taken like the zillmered charge: from the premium of the year, at most the premium, and in a
year without a premium it falls away. What the premium does not reach is not carried forward and no
repayment is caught up later. The repayment is `α(k)` in `charge_acq_pp`, so it enters `charge_due_pp`,
the *Deckungskapital* and the difference recursion of the § 169 Abs. 3 floor exactly as the zillmered
charge does. The surrender value takes no further deduction for it: the floor carries it through the
difference, as it carries the zillmered charge, so neither `R̄(k)` nor `R̲(k)` is reduced by it beyond the
premium-funded account. Where `acq_open_pp_init` is 0, which is every shipped point but 20, nothing
changes. Above 0 with `acq_m_left_init` = 0 the model raises an error that names both columns. The
column is read through `acq_open_pp_init()` and `acq_m_left_init()`, never from the model point inside
a formula. On a net tariff the column is taken as stated: nothing was zillmered there, so an open balance
on a net tariff is a data question the rule does not check.

**The net tariff (`net_tariff = 1`, [std], task Nettotarif).** A *Nettotarif* carries no acquisition
charge of any kind, whatever the `sales_channel`. The *Zillmersatz* is 0 whatever the cost group, so
`zillmer_amount` is 0 and `α(k)`, `α̃(k)` are 0; the makler surcharge `σ(k)` and the direkt running
charge `ξ(k)` are 0; the § 169 Abs. 3 floor is struck on a zero *Zillmersatz*, and so is the
*Untergrenze* of the surrender value. The administration charges `β(k)`, `γ(k)`, `ρ(k)` and the
insurer's own acquisition expense, `expense_acq_pp_once`, are unchanged. The rule reads
`is_net_tariff()`, never the column. The *Stornoabzug* is not an acquisition charge of this rule and
stays at the rate of the cost group, `stornoabzug_rate`; whether a net tariff should carry it at all is
not settled by the decision. Point 15 carries `net_tariff` = 1, so its computation is the one of the
schema build that this rule changes.

`prem_freq_table.csv` carries the *Ratenzahlungszuschlag* **[std]** (gap 14): annual 1,000 (1
instalment), half-yearly 1,020 (2), quarterly 1,030 (4), monthly 1,050 (12). No retrieved wording
publishes one; every carrier refers the amounts to the *Kostenausweis nach § 2 VVG-InfoV* or the
*Persönlicher Vorschlag* [S1] § 14 Abs. 1, [S4] § 11 Abs. 1, [S9] § 16 Abs. 1, which is why this gap
is structural.

**The loading is the whole of what the *Zahlweise* does here, and the `instalments` column stays
documentation even on a monthly grid.** § 12 Abs. 1 VVG makes the *Versicherungsperiode* the year
where premiums are not measured in shorter periods, the *Deckungskapital* this model turns on is
defined at anniversaries, and § 169 Abs. 3 pays a mid-period exit the value struck at the **end** of
that period — so the consistent reading is a premium payable in advance for the whole year and a
value earned for the whole year, and `prem_due(t)` is true in the first month of a paying policy year
only. Modelling the instalments would require an unearned-premium convention on mid-year exits that
no source in this corpus establishes. `KLV_DE_S` is the contrast and the reason this is a decision
rather than an omission: there the *echt* / *unecht* distinction turns on whether the
*Versicherungsperiode* is genuinely monthly, two model points differ in nothing else, and the
instalment stream is therefore in the frame.

**The agreed change of the *Zahlweise* ([std], task Wechsel der Zahlweise).** Where the model point
states a change of the payment frequency, `change_m` above 0 with `prem_freq_next` other than `-`, the
premium from the policy month `change_m` on is paid at the frequency `prem_freq_next`. The product's
override of the core's hook `prem_freq_changes()` returns `((change_m(), prem_freq_next()),)` in that case
and `()` otherwise, so `prem_freq_mth(t)` and `prem_freq_load_mth(t)` read the new frequency from that
month on. The schedule `prem_pp_sched(k)` reads `prem_freq_load_mth` at the due month of its year, so the
first policy year whose premium falls due in or after the change month carries the *Ratenzahlungszuschlag*
of the new frequency from `prem_freq_table.csv`; the years before keep the loading of `prem_freq`. The
premium stays one annual amount payable in advance on the main due date, the frequency changes its loading
only, and no fee falls due on the change. The *Beitragssumme* is the sum of the schedule and follows the new
loading, and with it the zillmered acquisition charge `zillmer_amount`; this is intended. On a single premium
the rule has no effect. A change whose month lies before the valuation date acts in no month of the frame
(`event_value`). On every point with `change_m` 0 or `prem_freq_next` `-` nothing changes, and no error is
raised.

**The agreed premium adjustment ([std], task Beitragsanpassung).** Where the model point states a premium
adjustment, `prem_adj_m` above 0 with a `prem_adj_factor` other than 1, the annual premium from the policy
month `prem_adj_m` on is the conclusion premium times `prem_adj_factor`: the increase or decrease of the
premium the contract agreed. The product's override of the core's hook `prem_gross_level_pp_changes()`
returns `((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)` in that case and `()` where
`prem_adj_m` is 0 and on a single premium, which the rule does not reach. The hook does not test whether the
month lies before the valuation date; a past event acts in no month (`event_value`). `prem_pp_sched(k)` reads
`prem_gross_level_pp_mth` at the due month of its year, so the first policy year whose premium falls due at or
after the event month carries the adjusted premium; the years before keep the conclusion premium. The
*Sparbeitrag*, the charges on the premium, the account, the *Beitragsrückgewähr* base and the benefits follow the
premium paid; the *Beitragssumme* follows the schedule, and with it the zillmered acquisition charge
`zillmer_amount`, which is intended. The dynamic increase `dyn_rate` continues on the adjusted premium. No
check cell is changed, and on every point with `prem_adj_m` 0 nothing changes and no error is raised.

**The agreed end of the Dynamik ([std], task Ende der Beitragsdynamik).** Where the model point states an end of
the indexation, `dyn_end_m` above 0 on a point with `dyn_rate` above 0, the premium stops rising after that policy
month: the premium stays at the level of the last increase. The increase at the start of policy year `j` (`j` from
1) falls in policy month `12 j + 1` and holds where that month does not lie after `dyn_end_m`, so the last increase
is the one of policy year `(dyn_end_m − 1) // 12`. The product's cell `dyn_steps(y)` gives the number of increases
by policy year `y`, 0 in the first year: `y` where `dyn_end_m` is 0, else `min(y, (dyn_end_m − 1) // 12)`.
`prem_pp_sched(k)` takes the factor `(1 + dyn_rate)^dyn_steps(k)` in place of `(1 + dyn_rate)^k`. The end enters
the premium schedule and nothing else: the *Beitragssumme* of `beitragssumme()` and with it the zillmered charge
are struck on the limited schedule, and the account, the charges on the premium, the premiums paid and the
benefits follow the premium paid. `dyn_end_m` is an end of the contract, not an event: no `event_acts` test is made and the
valuation date is not read, so an end before the valuation date acts in the same way. The columns `dyn_form` and
`dyn_step_form` are not read; the product increases yearly. On `dyn_end_m` 0 `dyn_steps(y)` is `y`, and where
`dyn_rate` is 0 the factor is 1 whatever the count; nothing changes there and no error is raised. No check cell is
changed.

**The agreed reinstatement ([std], task Wiederinkraftsetzung).** Where the model point states a reinstatement,
`reinstate_m` above 0, a *beitragsfreie* contract pays the premium again from that policy month on. The product's
override of the core's hook `reinstate_start_mth()` returns `reinstate_m() - 1`, the completed policy months, where
`event_acts(reinstate_m())` holds, and -1 otherwise; the core's `prem_status_mth` turns the state `paid_up` into
`paying` from that month on, where it lies after `prem_free_start_mth()` and not before the valuation month, so a
contract that is paid up at the valuation date or by the election returns to the premium. The read cell `reinstate_m()` is the core's and
is not changed. Nothing is paid back for the premium-free time, and no fee falls due: the benefit follows the
account, which lacks the premiums of that time. The premium of a year is the schedule times `prem_flow_share_y(k)`;
a reinstatement on a policy anniversary makes the year's premium payable whole, and one between two anniversaries
pays in its own year the share of the instalments due from its month on. The cells that ask the state of the first
month of a year, `paid_up(k)` and therefore the premium-free charge of `charge_admin_pp(k)`, still count that year as
premium-free, which is intended: the year is a proportional one (decision of the owner, 2026-12-02). The
conversion of the election, `pup_converts()`, `pup_value_pp()` and `pup_cashout()`, is unchanged, so a contract that
fails the minimum and ends at the *Rückkaufswert* before the reinstatement has left the contract. The zillmered
acquisition charge continues in the years paying again as for a paying contract. On `reinstate_m` 0 and on a point
not premium-free before `reinstate_m`, nothing changes and no error is raised. The point with `pup_m` 109 and
`reinstate_m` 133 changes its result; that is intended. No check cell is changed.

**The agreed top-up ([std], task Zuzahlung als vereinbartes Ereignis).** Where the model point states a
top-up, `topup_m` above 0 with `topup_amount` above 0, a single payment per policy goes into the
*Deckungskapital* once, as a movement of the account `av` and no premium. It is an entry of
`account_move_columns()`, `topup`, at the timing `start`, column `premiums`, `moves_guarantee` True, with the
amount `topup_pp(k)` of the policy year `k = topup_year()`:

    topup_year()   = −1, where event_acts(topup_m()) is false (never, or a past event);
                     else (event_t(topup_m()) − account_move_origin_mth() + 11) // 12
    topup_pp(k)    = topup_amount()  where k = topup_year();  0.0 otherwise

The year is the one that begins in the top-up's month, where that month is the first of a policy year, and
otherwise the year that begins after it: the money is counted at the start of the year, before the year's
interest, as the *Sparbeitrag* is. The payment stands in the column `premiums` in the first month of that year,
on the count `pols_if(12k)` the annual account is weighted at, so the premium income of the year carries it. It
is no premium of the schedule: `prem_pp`, the *Beitragssumme* and the premium-side charges do not read it. The
amount is credited with the year's interest like the rest of the account, and it enters the guarantee base
`prem_cum_pp(k + 1)` in full, so the premiums paid back on death rise by the whole amount from the following
year.

The acquisition charge on the top-up is `topup_cost`, an entry of the same timing, `start`, column `""` and no
movement of the guarantee:

    topup_cost_pp(k) = − charge_acq_sp_once × topup_pp(k)     charge_acq_sp_once = 0,025, param_tariff_type.csv

It is 2,5 % of the amount paid in, taken from the *Deckungskapital* in the year of the top-up, a booking inside
the contract with no payment. On a net tariff (`is_net_tariff()`) it is 0.0. The *Ansammlungsguthaben* and the
zillmered charge `alpha` are not touched, and the *Beitragssumme* stays as written.

A top-up after the *Rentenbeginn* (`accounts_open(k)` false) acts in no month, as every movement of the account
does. The rule checks no minimum or maximum and does not read `topup_effect`. On every point with `topup_m` 0 or
`topup_amount` 0.0 the list is not extended, so the cells give what they gave before and no error is raised. The
point 21 of the base run carries a top-up, and its result changes by that rule; no check cell is changed.

**The agreed withdrawal ([std], task Entnahme vor Rentenbeginn).** Where the model point states a withdrawal,
`wd_m` above 0 with `wd_amount` above 0, the policy takes an amount out of the *Deckungskapital* before the
*Rentenbeginn*. It is an entry of `account_move_columns()`, `withdrawal`, at the timing `end`, column
`claims_partial`, `moves_guarantee` True, with the amount `wd_pp(k)` of the policy year `k = wd_year()`:

    wd_year()  = −1, where event_acts(wd_m()) is false (never, or a past event);
                 else (event_t(wd_m()) − account_move_origin_mth()) // 12
    wd_pp(k)   = −min(wd_amount(), max(0, av_pp_at(k, "AFT_PREM") + int_credited_pp(k)))  where k = wd_year();  0.0 otherwise

The year is the one that contains the withdrawal's month, and the account is closed at that year's end, after the
year's *Rechnungszins*: the amount is limited to the *Deckungskapital* of the year after interest and before the
movements at the year's end, and `av_pp_at(k, "AFT_INT")` is not read, since it contains the movement itself. The
payment stands in the column `claims_partial` in the year's last month, on the count `pols_if(12k)` the annual
account is weighted at. The *Deckungskapital* at the end of year `wd_year()` falls by the amount, and the premiums
paid back on death, `prem_cum_pp`, fall by the whole amount from the following year. The withdrawal carries no
*Stornoabzug* and no fee, and the *Ansammlungsguthaben*, the *Beitragssumme* and the premium are not touched. Since
the amount is a payment out and not a charge, it is not a term of `charge_due_pp`.

A withdrawal after the *Rentenbeginn* (`accounts_open(k)` false) acts in no month, as every movement of the account
does. On every point with `wd_m` 0 or `wd_amount` 0.0 the list is not extended, so the cells give what they gave
before and no error is raised. The base run's point 21 carries a withdrawal and its result changes by that rule; no
check cell is changed.

**The agreed transfer in ([std], task Übertragung von Kapital in den Vertrag).** Where the model point states a
transfer in, `transfer_in_m` above 0 with `transfer_in_amount` above 0, capital from another contract comes in
once as a single payment into the *Deckungskapital*. It is an entry of `account_move_columns()`, `transfer_in`,
at the timing `start`, column `transfer_in`, `moves_guarantee` True, with the amount `transfer_in_pp(k)` of the
policy year `k = transfer_in_year()`:

    transfer_in_year() = −1, where event_acts(transfer_in_m()) is false (never, or a past event);
                         else (event_t(transfer_in_m()) − account_move_origin_mth() + 11) // 12
    transfer_in_pp(k)  = transfer_in_amount()  where k = transfer_in_year();  0.0 otherwise

The year is the one that begins in the transfer's month, where that month is the first of a policy year, and
otherwise the year that begins after it, as the top-up's year is. The money is counted at the start of the year,
before the year's *Rechnungszins*, so it is credited with that year's interest like the rest of the account. The
payment stands in the column `transfer_in` in the year's first month, on the count `pols_if(12k)` the annual account
is weighted at, and the premiums paid back on death, `prem_cum_pp`, rise by the whole amount from the following year.
It is not a premium: `prem_pp`, the *Beitragssumme* and the premium-side charges do not read it, and no acquisition
cost or other charge falls on the transferred amount, so `charge_due_pp` and the *Ansammlungsguthaben* are not touched.

A transfer in after the *Rentenbeginn* (`accounts_open(k)` false) acts in no month, as every movement of the account
does. On every point with `transfer_in_m` 0 or `transfer_in_amount` 0.0 the list is not extended, so the cells give
what they gave before and no error is raised. The base run's point 21 carries a transfer in and its result changes by
that rule; no check cell is changed.

**The agreed transfer out ([std], task Übertragung des Vertrags auf einen anderen Anbieter).** Where the model point
states a transfer out, `transfer_out_m` above 0 with `transfer_allowed` = 1, the whole contract leaves the portfolio
to another provider in the month `transfer_out_m` (a policy month counted from 1). It is a further exit, an entry of
`exit_other_columns()`, `("transfer_out", transfer_out_rate, transfer_out_pp, "transfer_out")`, with:

    transfer_out_rate(t) = 1.0  where transfer_allowed() = 1, event_falls(transfer_out_m(), t) and duration(t) < aufschub_y();
                           0.0  otherwise
    transfer_out_pp(t)   = 0.0  where transfer_out_rate(t) = 0.0;
                           else av_pp_at(k, "AFT_INT") + av_sur_pp_at(k, "AFT_INT"), k = duration(t)

The entry is listed only where `transfer_allowed()` = 1 and `event_acts(transfer_out_m())`; otherwise
`exit_other_columns()` is `()`. The survivors of the month, after its deaths and lapses (`pols_exit_other`), leave at
its end and take both accounts with them as they stand at the end of the policy year: the *Deckungskapital* and the
*Ansammlungsguthaben* of that year. The leavers are counted by `pols_if` over the year, so `av_release` and
`av_sur_release` release exactly these balances and `check_av_roll_fwd` and `check_av_sur_roll_fwd` close; the payment
stands in the column `transfer_out` (outgo positive) and in `net_cf`. No *Stornoabzug* falls on the transferred
amount, and no expense per claim (`expenses_claim`) is taken on the exit. A transfer out after the *Rentenbeginn*
(`duration(t)` not below `aufschub_y()`) has rate 0 and acts in no month. On every point with `transfer_out_m` 0,
with `transfer_allowed` 0 or with a past event the list is empty or the rate is 0, so the cells give what they gave
before and no error is raised. No check cell is changed.

---

## Cash flow components and recursions

### Notation, defined once and used throughout

| Symbol | Cells | Meaning |
|---|---|---|
| `t`, `t0`, `N` | — | the 0-based policy-**month** index, `t = t0 … N − 1`; `t0 = t_start() = 12 × duration_init`; `N = proj_len() = 12 × proj_len_y()` |
| `k`, `k0`, `N_y` | `duration`, `k_start`, `proj_len_y` | the 0-based policy-**year** index, `k = t // 12`; `k0 = duration_init`; `N_y = omega_age − issue_age`. Every annual construction below takes `k` |
| `x(t)`, `τ(t)` | `age`, `calendar_year` | attained age `issue_age + k(t)`; calendar year `issue_year + k(t)`; both step on the **anniversary**. The contractual policy year is `k + 1` |
| `n`, `m`, `κ` | `aufschub_y`, `rgz_years`, `kapitalwahl_rate` | deferment years; guarantee period; commutation take-up. `n` and `m` are **counts of years**, so the last accumulation month is `t = 12n − 1` and the guarantee window is `12n ≤ t < 12n + 12m` |
| `l(t)` | `pols_if` | policies in force at the start of **month** `t`; `l(t0) = pols_if_init()` |
| `a(t)` | `pols_annuity` | the count the annuity instalment is paid on, monthly |
| `V(k)` | `av_pp` | *Deckungskapital* per policy at the start of policy year `k` |
| `A(k)` | `av_sur_pp` | *Ansammlungsguthaben* per policy at the start of policy year `k` |
| `Ṽ(k)`, `Δ(k)` | `av_spread_pp`, `spread_diff_pp` | the five-year-spread parallel account, and `Ṽ(k) − V(k)` |
| `P(k)` | `prem_pp` | gross premium per policy for policy year `k`, after the frequency loading, payable in advance: the schedule `prem_pp_sched(k)` times the share of the year's instalments that flow, `prem_flow_share_y(k)`, plus the back payment `prem_back_paid_pp(k)`, 0.0 |
| `α(k)`, `α̃(k)` | `charge_acq_pp`, `charge_acq_spread_pp` | zillmered and evenly-spread acquisition charge; `α(k)` is the open-cost repayment where `acq_open_pp_init` is above 0 |
| `β(k)`, `γ(k)`, `ρ(k)` | `charge_prem_pp`, `charge_admin_pp`, `charge_risk_pp` | premium, reserve-based and risk charges |
| `σ(k)` | `charge_surcharge_pp` | the makler's non-zillmered acquisition charge, instalment of the year; 0 off the makler channel and on a net tariff |
| `ξ(k)` | `charge_run_acq_pp` | the direkt contract's laufende Abschlusskosten, `acq_run_prem_direkt` × `P(k)`; 0 off the direkt channel, on a net tariff and on a single premium |
| `S(k)` | `prem_to_av_pp` | *Sparbeitrag* — the premium net of what the charges take from it |
| `C(k)` | `charge_from_av_pp` | the part of the charges the premium could not meet, taken from `V` |
| `i`, `d(k)`, `b(k)` | `rechnungszins`, `decl_rate`, `bonus_rate` | *Rechnungszins*; declared rate; `max(0, d(k) − i)` |
| `D(k)`, `Ď(k)` | `db_pp`, `db_base_pp` | death benefit paid on a death in policy year `k`; its start-of-year measure, used only for `ρ` |
| `R(k)`, `R̄(k)`, `R̲(k)` | `cv_pp`, `cv_tariff_pp`, `cv_floor_pp` | surrender value; the tariff value net of the *Stornoabzug*; the § 169 Abs. 3 floor |
| `q*(t)`, `q(t)`, `w(t)` | `mort_rate_tariff`, `mort_rate`, `lapse_rate` | first-order and best-estimate mortality, and the surrender rate — all three **annual**, flat across a policy year |
| `q^m(t)`, `w^m(t)` | `mort_rate_mth`, `lapse_rate_mth` | the **monthly** rates the recursion applies, each `1 − (1 − r)^(1/12)` |
| `K`, `f_g`, `f_c`, `f` | `capital_conv_pp`, `rf_guar_pp`, `annuity_rate_curr`, `annuity_rate_appl` | conversion capital; the two *Rentenfaktoren* and the applied one |
| `G`, `U(k)` | `annuity_guar_mth_pp`, `annuity_sur_mth_pp` | *garantierte Rente* and *Überschussrente*, monthly amounts stepping once a year |

Rates are per annum and dimensionless; `V`, `A`, `P`, `D`, `R`, `K` are EUR per policy; every cash
flow in `result_cf()` is EUR for the model point as a whole.

### The premium and the *Beitragssumme*

    P(k) = 0                                                 if not prem_due(12 k),
                                                             or (pup_year > 0 and k ≥ pup_year − 1)
         = prem_gross_level_pp                               if prem_form = single
         = prem_gross_level_pp × prem_freq_load × (1 + dyn_rate)^dyn_steps(k)   if prem_form = regular

    prem_due(t) = ( t mod 12 == 0 ) and k < n and k < prem_term_y, k = duration(t); single form: k = 0 only
    premiums(t) = P(duration(t)) × l(t)    where prem_due(t), else 0

    beitragssumme    = Σ_{u=0..min(prem_term_y, n)−1} P_sched(u)
    zillmer_amount   = charge_acq_bsum_once × beitragssumme      0 on net_tariff = 1 and on sales_channel = direkt

`P_sched` is the premium schedule **as written at inception**, ignoring any later
*Beitragsfreistellung*: § 4 DeckRV takes the *Zillmersatz* on the sum of all premiums payable under
the contract [REG-R16], and a later election does not retrospectively shrink that base. The
frequency loading is inside `P`, so it is inside the *Beitragssumme* too.

### The premium decomposition

    α(k)  = min( P(k), A₀ / acq_m_left_init × #{months of year k in t_start … t_start + acq_m_left_init − 1} )
                                                                        open cost, if acq_open_pp_init = A₀ > 0
          = min( P(k), max(0, zillmer_amount − alpha_cum_pp(k)) )        zillmered, otherwise
    α̃(k)  = zillmer_amount / surr_spread_years   for k < 5, else 0      § 169 Abs. 3 [REG-R28]
    β(k)  = charge_admin_prem_inst × P(k)
    γ(k)  = (paid_up(k) ? charge_admin_pup_av_ann : charge_admin_av_ann) × V(k)
    Ď(k)  = prem_cum_pp(k) + P(k)                     if death_benefit_form = premium_refund
          = V(k)                                      if death_benefit_form = reserve
          = max(of the two)                           if death_benefit_form = max
    ρ(k)  = q*(12k) × max(0, Ď(k) − V(k))             for k < n, else 0
    σ(k)  = [ sales_channel = makler and not net_tariff ] × max(0, acq_total_bsum_makler − zillmer_rate)
            × beitragssumme / surcharge_years              if 0 ≤ k < surcharge_years and P(k) > 0
          = 0                                              otherwise           makler surcharge, see below
    ξ(k)  = [ sales_channel = direkt and not net_tariff and not single ] × acq_run_prem_direkt × P(k)
                                                                        direkt running acquisition charge, see below
    charge_due_pp(k)      = α(k) + β(k) + γ(k) + ρ(k) + σ(k) + ξ(k)
    charge_from_prem_pp(k)= min( P(k), charge_due_pp(k) )
    C(k)                  = charge_due_pp(k) − charge_from_prem_pp(k)
    S(k)                  = P(k) − charge_from_prem_pp(k)

Two conventions are doing work here and both are [std]. First, **the risk charge is struck on
start-of-year quantities**, `Ď(k)` and `V(k)`, rather than on the post-premium balance — otherwise
`ρ` depends on `V` after `ρ`, and the recursion is circular. It reads the **annual** first-order rate
`q*(12k)`, the rate of the first month of policy year `k`, which is the year's rate: the
*Risikobeitrag* the tariff strikes is an annual charge and is not twelfth-rooted. Second, **charges
are met from the premium where there is one and from the *Deckungskapital* where there is not**:
[S11] describes premium-based deductions, but a premium-free contract still bears administration and
mortality cost, and `C(k)` is what makes *Beitragsfreistellung* cost something instead of being
free. Note that for
`death_benefit_form = reserve` the net amount at risk is identically zero, so `ρ ≡ 0` — which
is correct, and is a good invariance test.

### The *Deckungskapital* and the *Ansammlungsguthaben*

    av_pp_at(k,"BEF_PREM") = V(k)
    av_pp_at(k,"AFT_PREM") = V(k) + S(k) − C(k)
    int_credited_pp(k)     = i × av_pp_at(k,"AFT_PREM")
    av_pp_at(k,"AFT_INT")  = av_pp_at(k,"AFT_PREM") + int_credited_pp(k)

    bonus_credited_pp(k)      = b(k) × av_pp_at(k,"AFT_PREM") + d(k) × A(k)
    av_sur_pp_at(k,"AFT_INT") = A(k) + bonus_credited_pp(k)

The *Ansammlungsguthaben* is a **second, parallel account** with its own credited rate, settling at
year end and at exit [R24]. Its interest-surplus credit is `b(k) = max(0, d(k) − i)` applied to the
same base the guarantee is applied to, so the two together deliver the declared *laufende Verzinsung*
`d(k)` and never more — the arithmetic the reference library names as the commonest error in
describing a German contract [REG-R53].

### The administration charge on the *Ansammlungsguthaben* ([std], task Verwaltungskosten Ansammlung)

A contract whose model point carries an *Ansammlungsguthaben* at the valuation date
(`av_sur_pp_init` above 0) bears an administration charge on that side account, not on the
*Deckungskapital*. In every policy year `k` of the *Aufschubzeit*, at the **end** of the year and after
the surplus credit, the charge is taken on the balance before it:

    admin_av_sur_pp(k) = − charge_admin_sur_av_ann × ( A(k) + bonus_credited_pp(k) )
    charge_admin_sur_av_ann = 0,0005 p.a. (0,5 ‰), param_tariff_type.csv

It is an entry of `account_move_columns()`, `admin_av_sur`, on the account `av_sur` at the timing `end`,
column `""` (no payment: a booking inside the contract), `moves_guarantee` False. So
`av_sur_pp_at(k,"AFT_INT") = A(k) + bonus_credited_pp(k) + admin_av_sur_pp(k)` and `A(k+1)` falls by the
charge; `check_av_sur_roll_fwd` counts it through `av_moved`, and no check is changed. The balance read
is the opening balance plus the year's credit, not `av_sur_pp_at(k,"AFT_INT")`, which already holds the
charge. The *Deckungskapital* `V(k)` and the *Rentenbezug* are not touched, and the charge is no
premium-side charge: it does not enter `charge_due_pp` or `check_prem_split`.

On `av_sur_pp_init` = 0 the charge is 0.0 in every year, so the cells give what they gave before. From
`k = n` the entry is closed with the account (`accounts_open`), and no charge falls there.

### The § 169 Abs. 3 floor, as a difference recursion

The two accounts differ **only** in the acquisition charge, so the model carries the difference
rather than a second full recursion:

    Δ(k0) = 0
    spread_diff_pp_at(k,"AFT_INT") = ( Δ(k) + α(k) − α̃(k) ) × (1 + i)
    Δ(k+1) = spread_diff_pp_at(k,"AFT_INT")
    av_spread_pp_at(k,"AFT_INT") = av_pp_at(k,"AFT_INT") + spread_diff_pp_at(k,"AFT_INT")

with `γ` and `ρ` deliberately taken at the same euro amount in both accounts **[std]**, which is what
makes the difference exact. Two consequences are worth stating because they are not obvious. The
difference is **large in the first five years** — on the anchor cell the whole 25 ‰ is taken in the
first year against one fifth of it — and it **never returns to zero**, because the spread account earns the
*Rechnungszins* on the amounts not yet deducted. So on a zillmered tariff with a positive
*Rechnungszins* the § 169 Abs. 3 floor is above the tariff *Deckungskapital* at **every** duration,
not only in the first five years.

### Surrender, and the *Beitragsfreistellung* election

    surr_charge_pp(k) = stornoabzug_rate × ( av_pp_at(k,"AFT_INT") + av_sur_pp_at(k,"AFT_INT") )
                        if claim_status_mth(12k) ≠ call_phase,  else 0
    R̄(k) = av_pp_at(k,"AFT_INT") + av_sur_pp_at(k,"AFT_INT") − surr_charge_pp(k)
    R̲(k) = av_spread_pp_at(k,"AFT_INT")
    R(k) = max( R̄(k), R̲(k) )

A surrender in **any** month of policy year `k` is paid `R(k)`: § 169 Abs. 3 VVG strikes the value
*zum Schluss der laufenden Versicherungsperiode* and not at the cancellation date [R1], and the
*Beitrag* was payable in advance for that same period.

An election whose paid-up year does not begin before the *Rentenbeginn*, `pup_year() − 1 ≥ aufschub_y()`
(the cell `pup_before_payout()` is false), acts in no month, by decision of the owner of 2026-12-08: no
reset of the account to `pup_value_pp()`, no `pup_uplift`, no cash-out. The premium ends at the *Rentenbeginn*
anyway and the account is annuitised or commuted, so there is no account to reset and no § 165 VVG
cash-out; it follows the rule that an agreed future event changes nothing before its month, and the rule of
the top-up ("a top-up after the *Rentenbeginn* acts in no month"). `pup_converts()` and `pup_cashout()` are
false there, and on a point whose election begins before the *Rentenbeginn* or that has no `pup_m` nothing changes.

**The call phase takes no *Stornoabzug* [std].** A policy year that opens in the *Abrufphase*, its
first month `12k` at `claim_status_mth(12k) = call_phase` (the agreed `call_from_m`, or the state
stated at the valuation date), is paid the undeducted value `R̄(k) = av_pp_at + av_sur_pp_at`. The
surrender value is one figure per year, so the year's first month decides; a year that opens outside
the call phase keeps the *Stornoabzug* of its cost group as before. The same holds for the guaranteed
*Rückkaufswert* of the reserve, `cv_guar_pp(k)`. The floor is untouched: the undeducted value is never
below the deducted one, so `R(k) = max(R̄(k), R̲(k))` still holds and `check_cv_floor()` is unchanged.
On the neutral values (`claim_status` `none`, `call_from_m` 0) no year is in the call phase and nothing
changes.

The floor is the § 169 Abs. 3 *Deckungskapital* alone, because Abs. 3 speaks of the
*Deckungskapital*; profit shares sit **on top of** the statutory minimum rather than inside it, which
is the reading § 165 Abs. 2's "surrender value … including profit shares" [R2] supports. **The
alternative reading, in which the floor also carries the *Ansammlungsguthaben*, is not implemented
and would make the floor bind at every duration**; the chosen reading lets the floor bind early and
stop binding once the surplus account has outgrown the interest residual and the *Stornoabzug*, so
both branches of the `max()` are exercised on the anchor cell alone.

*Beitragsfreistellung* is a deterministic election in the **contractual policy year** `pup_year`,
which is policy year `k = pup_year − 1`, tested at the end of the preceding year:

    pup_value_pp = max( av_pp_at(pup_year−2,"AFT_INT"), av_spread_pp_at(pup_year−2,"AFT_INT") )
    pup_cashout  = ( pup_value_pp / 10 000 × f_g ) < min_annuity_mth

If `pup_cashout` is false the contract continues premium-free: `P(k) = 0` from `k = pup_year − 1`,
the *Deckungskapital* is **reset to `pup_value_pp`** — the § 165 rule that the paid-up benefit is
computed on the § 169 Abs. 3–5 value, on the premium basis [R2] [REG-R28] — the *Ansammlungsguthaben*
is untouched, `Δ` is set to zero because the two accounts have merged, and the reserve-based charge
switches to `charge_admin_pup_av_ann`. **The uplift is real money and it is published**, as
`pup_uplift(pup_year − 2) = ( pup_value_pp − av_pp_at(pup_year−2,"AFT_INT") ) × l(12(pup_year − 1))`,
so that the fund-level roll-forward still closes. It is booked in the **transition year**
`k = pup_year − 2`, because that is the year whose roll-forward needs it: the uplift is the step
between that year's zillmered end-of-year balance and the reset opening balance of policy year
`k = pup_year − 1`, and `check_av_roll_fwd()` closes in every policy year only if it is credited on
the earlier of the two. On the anchor cell it is identically zero; on point 7 it is 28,50 € at
`k = 8`.
If `pup_cashout` is true the contract is **cashed out instead**, the whole surviving cohort leaving
in the **last month** of policy year `k = pup_year − 2` through the surrender decrement at `R(k)`
[R2]. That is one of the two places `w(k)` is 1 rather than a rate, and `w^m` places the certainty
in the anniversary month rather than spreading it geometrically: § 165 makes the cash-out fall at
the end of the *Versicherungsperiode*, not a twelfth of the way into it. **No *Stornoabzug* is applied on the paid-up route [std]**: Abs. 5 is drafted for a payout on
*Kündigung*, and here the contract continues. The alternative is a documented variant.

### Premium arrears into the paid-up state

A contract in *Verzug* (`prem_status` = `arrears`) is, after the reminder and the termination by the
insurer, converted into a premium-free one (§ 166 VVG with § 165 VVG). The period is the item
`arrears_m_to_paid_up` of `param_tariff_type.csv`, **2 months** from the valuation date, as in the
*Kapitallebensversicherung* [std]; the core's hook `arrears_paid_up_m()` reads it, and `prem_status_mth`
turns the state `paid_up` from `duration_m_init()` plus that many months on. A contract `arrears` at the
valuation date therefore pays no premium from the valuation month on, and its *Guthaben* runs on
without premium at the premium-free administration rate `charge_admin_pup_av_ann`: `paid_up(k)` asks the
state of the first month of the policy year, so the rate applies from the first anniversary that lies two
months or more after the valuation date. No instalment is booked for the months in arrears; the premium
was never credited, so nothing is set off. The Wahljahr cells (`pup_year`, `pup_value_pp`, `pup_cashout`,
`pup_uplift`) read the election `pup_m` and are unchanged: the account is not reset to the § 169 value
and the minimum annuity `min_annuity_mth` is not tested. On every other state nothing changes.

### Premium arrears set off against the account

The column `arrears_pp_init` holds the instalments due and not paid at the valuation date. They are
set off once, at `t_start()`, against the opening *Deckungskapital*: `av_open_pp()` =
`max(0, av_pp_init − arrears_pp_init + manual_adj_pp_init)` per policy, and `av_pp(k)` for `k ≤ k_start()`
returns it. The
arrears reduce the amount from which the paid-up benefit is formed, and they are settled against due
benefits (§ 165 Abs. 3 VVG and the policy terms). The model keeps one account per contract from which every
benefit is formed, so the set-off is taken from that account, and not below 0. It applies in whatever
premium state the contract is in (`prem_status`). The *Ansammlungsguthaben* `av_sur_pp_init`, the premiums
paid to date `prem_cum_pp_init` and the Zillmer account are not reduced, and every later balance, the
surrender value, the death benefit, the conversion capital and the annuity follow the reduced account.
On a point with `arrears_pp_init` = 0 and `manual_adj_pp_init` = 0 the cell is the column `av_pp_init` itself. Point 20 carries
100,00 € and its result changes by design. The roll-forward checks read the account and are not changed.

### Manual correction of the opening value

The column `manual_adj_pp_init` holds a correction of the opening value per policy in euros, positive or negative.
It is a booked manual correction of the contract value (*Altlast der Bestandsführung*), not a premium or a benefit,
and it is credited to the account per contract at the valuation date, as the *Kapitallebensversicherung* credits its
opening *Deckungskapital*. `av_open_pp()` adds it to the column `av_pp_init` before the floor at 0 and after the
arrears set-off above: `max(0, av_pp_init − arrears_pp_init + manual_adj_pp_init)`. The cell reads the core's
`manual_adj_pp_init()`, which the product takes as it stands; no rule is attached to the correction beyond its
addition. It enters once, through `av_pp(k)` for `k ≤ k_start()`, and every later balance, benefit and annuity
follows that account, as for the arrears. The *Ansammlungsguthaben*, the premiums paid to date and the Zillmer account
are not corrected. On a point with `manual_adj_pp_init` = 0.0 the cell changes nothing and raises no error. Point 20
carries −50,00 €, which lowers its opening account together with its arrears (the floor at 0 still applies); its
result changes by design. No check cell is changed.

### Decrements and the in-force recursion

**Monthly**, with deaths before surrenders **[std]** inside each month, which is the annual grid's
own order taken a twelfth at a time. Accumulation phase, `t < 12n`:

    q^m(t) = 1 − (1 − q(t))^(1/12)            the year's annual rate, geometrically twelfthed
    w^m(t) = 1 − (1 − w(t))^(1/12)
    pols_death(t) = l(t) × q^m(t)
    pols_lapse(t) = ( l(t) − pols_death(t) ) × w^m(t)
    D(k)          = ( premium_refund ? prem_cum_pp(k) + P(k)
                    : reserve ? av_pp_at(k,"AFT_INT")
                    : max(of the two) )  + ( db_incl_surplus and surplus_use != erlebensbonus ? av_sur_pp_at(k,"AFT_INT") : 0 )
    claims(t,"DEATH") = D(duration(t)) × pols_death(t)
    claims(t,"LAPSE") = R(duration(t)) × pols_lapse(t)
    l(t+1)        = l(t) − pols_death(t) − pols_lapse(t) − pols_commutation(t)

Payout phase, `t ≥ 12n`: mortality only, no surrender, no premium, no death benefit.

    pols_death(t) = l(t) × q^m(t)
    pols_lapse(t) = 0
    l(t+1)        = l(t) − pols_death(t)

Because `(1 − q^m)^12 (1 − w^m)^12 = (1 − q)(1 − w)` exactly, `l(12k)` at every anniversary is the
annual grid's `l(k)` to the last bit. What the finer grid changes is the **split** of a year's exits
between the two decrements — competing monthly rather than in a fixed annual order — not their total,
and the shift is small: 11,98 € of claims from death to lapse over the anchor cell's whole run.

Note that `D(k)` uses **end-of-year** balances while `Ď(k)` in the risk charge uses start-of-year
ones; they are different quantities with deliberately similar names, and the model publishes both.
Both are **annual**: a death in any month of policy year `k` is paid `D(k)`.

### The base table of the generations 1994, 2000 and 2004 (task Rententafel DAV 1994 R, [std])

A contract of the generation `1994`, `2000` or `2004` (column `tariff_generation`, issue 1995 to
2004) takes its mortality, first order and best estimate, from the base table `dav1994r_proxy` of
the core's table factory instead of the generational `dav2004r_proxy`: a period table per sex, a
Makeham law without a trend, a **[std] proxy** of DAV 1994 R with none of its values (a Setzung of
the owner, 2026-11-30). It is read at the attained age plus an age shift by year of birth,
`q(sex, x) = q_base(sex, x + s(g))`, `g = birth_year()`, the shift `s` in whole years from
`param_age_shift.csv`: 6 for the born up to 1900, then one year less per ten years of birth, 0 for
1951 to 1960 (the reference cohort is 1955), -1 for 1961 to 1970, down to -6 from 2011; the same for
both sexes and for the three generations. `param_table_keys.csv` gives the three generations the
table, `param_age_shift.csv` the 39 bands. Every other generation, `2025` among them, keeps
`dav2004r_proxy` with its trend and no shift.

No cell of the product changes: the core's `mort_table_access(sex_code)` adds the row of the
generation and the shift of the year of birth, so the risk charge, the annuity present value, the
reserve and the best estimate (with `mort_be_factor`) all read the same shifted table, as intended.
The end of the table: where the shift is not 0 and the attained or the shifted age reaches 120, the
last age of the table, the core's table rate is 1 without a read of the table, so every cohort dies
at 120 at the latest and `check_decrement_closure` holds; at shift 0 nothing changes. `omega_age()`
and the end of the frame stay at the table of the tariff type, `dav2004r_proxy`. No shipped point
carries one of the three generations; the test gives one to a point in a scratch copy.

### The base table of the generation 1987 (task Sterbetafel 1987 R, [std])

A contract of the generation `1987` (column `tariff_generation`, issue 1987 to 1994) takes its
mortality, first order and best estimate, from the base table `st1987r_proxy` of the core's table
factory instead of the generational `dav2004r_proxy`: a period table per sex, a Makeham law
without a trend, a **[std] proxy** of the Sterbetafel 1987 R with none of its values (a Setzung of
the owner, 2026-11-30). Its rate is 1.2 times that of `dav1994r_proxy` (the factor `b` of both
sexes is 1.2 times that of the proxy of DAV 1994 R; `a` and `c` are the same); at age 65 it is
0.01097 for men and 0.00601 for women. It is read as the base table of 1994 is, at the attained age
plus the age shift by year of birth, `q(sex, x) = q_base(sex, x + s(g))`, `g = birth_year()`, with
the thirteen bands of `param_age_shift.csv` (6 for the born up to 1900, 0 for 1951 to 1960, -6 from
2011), the same for both sexes and for every generation that has them. `param_table_keys.csv`
gives the generation the table, `param_age_shift.csv` its 13 bands. Every other generation keeps
the table it had, and no error is thrown.

No cell changes; the end of the table is handled as in the section above (rate 1 at a shift other
than 0 from age 120 on, already in the core). The simplest choice where the order leaves it open:
the table is one table for first order and best estimate, as the base table of 1994. No shipped
point carries the generation `1987`; the test gives one to a point in a scratch copy.

### The *Rentenbeginn*

All of it happens at the end of the last accumulation **month** `t = 12n − 1` — which is the end of
policy year `k = n − 1` — on the survivors of that month's decrements:

    capital_gross_pp = av_pp_at(n−1,"AFT_INT") + av_sur_pp_at(n−1,"AFT_INT")
    val_reserve_pp   = max( bwr_rate x capital_gross_pp, sockel_pp_init )
                       (the Sockel applies only where sockel_pp_init > 0; else bwr_rate x capital_gross_pp)
    term_bonus_ret   = term_bonus_pp_init * product of (1 + decl_rate(k)) for k = k_start .. n-1
                       (0 where term_bonus_pp_init is 0, or where the contract is in payment)
    K                = max( guar_capital_pp, capital_gross_pp + val_reserve_pp + term_bonus_ret )
    f                = max( f_g, f_c )
    G                = K / rf_unit × f      rf_unit = 10 000, a row of param_tariff_type.csv

    pols_surv_rb              = l(12n−1) − pols_death(12n−1) − pols_lapse(12n−1)
    pols_commutation(12n−1)   = κ × pols_surv_rb
    pols_annuitization(12n−1) = (1 − κ) × pols_surv_rb
    claims(12n−1,"COMMUTATION") = K × pols_commutation(12n−1)
    l(12n)                    = pols_annuitization(12n−1)

`f_c` is read from `rentenfaktor_table.csv` at `(rf_scenario_id, issue_age + n)` — the annuitant's
attained age at *Rentenbeginn*. The commuting policyholders receive `K`, the same capital the
annuitants convert, *Bewertungsreserven* and the terminal bonus entitlement included [S9]: the corpus
gives no basis for paying them less, and inventing one would be a charge no source supports.

**Terminal bonus entitlement carried to the Rentenbeginn [std].** Rule: where the model point states
`term_bonus_pp_init` above 0 on a contract not yet in payment, the terminal bonus (Schlussueberschuss)
entitlement is an expectancy that falls due at the Rentenbeginn. It is carried forward from the
valuation date at the declared rate of each policy year, `value = value * (1 + decl_rate(k))` for
`k = k_start .. n-1`, and the result is added to the conversion capital `K` beside the
*Bewertungsreserven*. The *Bewertungsreserven* `val_reserve_pp` stay on `capital_gross_pp` without
the entitlement, so the reserve is unchanged. The entitlement raises the guaranteed annuity `G` and
the Kapitalabfindung alike. On a contract in payment at the valuation date, and on any point where the column is 0, the term is 0 and
`K` is the capital above without it. No check cell changes: `check_annuity_conv_resid` reads
`capital_conv_pp()`, which carries the term.

**Pro rata terminal bonus on death and surrender before the Rentenbeginn [std].** Rule: where
`term_bonus_pp_init` is above 0 on a contract not yet in payment, a death or a surrender in policy year
`k < n` before the Rentenbeginn also pays the pro rata share of the entitlement, `term_bonus_exit_pp(k)`:

    term_bonus_exit(k) = term_bonus_pp_init * product of (1 + decl_rate(j)) for j = k_start .. k
                         * min(1, (k + 1) / n)                 for k < n;  0 for k >= n

The accumulation runs to the end of policy year `k`, and the share is the fraction of the deferment the
policy has run through by then. The amount is added to the death benefit, `benefit_death_pp(t) =
db_pp(k) + term_bonus_exit_pp(k)`, and to the surrender value paid, `benefit_lapse_pp(t) = cv_pp(k) +
term_bonus_exit_pp(k)`, both in the month of the exit and both read by `claims(t, "DEATH")` and
`claims(t, "LAPSE")` in `net_cf`. No *Stornoabzug* is taken on it [std]. The death and surrender values
themselves, `db_pp(k)` and `cv_pp(k)`, stay without the term, and so do the surrender-value checks and
the reserve that `db_pp(k)` reads. Zero where the column is 0, and where the contract is in payment, so
nothing changes there and no error is raised. The entitlement at the Rentenbeginn is unchanged from the
rule above.

**Bonus reserve paid on death and surrender before the Rentenbeginn [std].** Rule: where
`bonus_annuity_pp_init` is above 0 on a contract not yet in payment, a death or a surrender in policy year
`k < n` before the Rentenbeginn pays the whole bonus reserve of the allotted bonus annuity, `bonus_capital_exit_pp(k)`,
not a pro rata share. It is the reserve at the end of policy year `k`:

    bonus_capital_exit(k) = bonus_res_pp_init * product of (1 + decl_rate(j)) for j = k_start .. k
                            where bonus_res_pp_init > 0
                          = bonus_capital_ret                              otherwise, for k < n
                          = 0                                              for k >= n, or where bonus_annuity_pp_init is 0

The reserve is `bonus_res_pp_init` carried at the declared rate through the end of policy year `k`, the same
accumulation as `term_bonus_exit_pp(k)` without its pro rata weight. Where the column is 0 it is the value of the
bonus annuity at the applied *Rentenfaktor*, the reserve `bonus_capital_ret_pp()` that the commuters receive. No
*Stornoabzug* is taken on it [std]. The amount is added to the death benefit, `benefit_death_pp(t) = db_pp(k) +
term_bonus_exit_pp(k) + bonus_capital_exit_pp(k)`, and to the surrender value paid, `benefit_lapse_pp(t) = cv_pp(k) +
term_bonus_exit_pp(k) + bonus_capital_exit_pp(k)`, in the month of the exit, through `claims(t, "DEATH")` and
`claims(t, "LAPSE")` in `net_cf`. The death and surrender values `db_pp(k)` and `cv_pp(k)`, the reserves, the conversion
capital `K` and the surrender-value and reserve checks stay without it, so no check cell is changed. With
`bonus_annuity_pp_init` at 0 the amount is 0 and nothing changes; no error is raised.

**Sockelbeteiligung (minimum participation in the Bewertungsreserven) [std].** Rule: where the model
point states `sockel_pp_init` above 0 on a contract not yet in payment, the participation in the
*Bewertungsreserven* carries a stated minimum amount, the Sockelbetrag, which is paid whatever the level
of the reserves. The reserve credited at the *Rentenbeginn* is therefore the larger of the two amounts,
`val_reserve_pp = max(bwr_rate x capital_gross_pp, sockel_pp_init)`, and it enters `K` exactly as before.
The Sockelbetrag is not a separate posting: no account and no cash flow is created for it, it is not
carried forward from the valuation date and not credited with interest, and it is not paid on death or
surrender before the *Rentenbeginn*. Where `sockel_pp_init` is 0, which is the neutral value on every
point, the rule does not act and `val_reserve_pp` is `bwr_rate x capital_gross_pp` as before; no error
is raised. The check cells are unchanged, since `check_annuity_conv_resid` and the other checks read
`capital_conv_pp()` and its inputs, which carry the rule.

### The guaranteed factor at a moved *Rentenbeginn*

The column `rf_guar_pp` is promised for the agreed *Rentenbeginn* `payout_start_mth()`. Where the
core's `ret_start_mth()` is another month on a contract before *Rentenbeginn* (`ret_shift_m` not 0, a
call in the call phase), the model's `rf_guar_pp()` restates it on the contract's bases:

    f_g(actual) = f_g(agreed) × ä(agreed) / ä(actual)

with `ä(m) = annuity_pv(m, "annuity")`, the present value of 1 € a year with the contract's payment
frequency, guarantee period, term and escalation, on the contract's *Rechnungszins* and the annuity
table of the tariff. An earlier start lowers the factor, a later one raises it. `rf_guar()`, and through
it `rf_applied()`, `annuity_rate_appl()`, `annuity_guar_mth_pp()`, `pup_annuity_mth_pp()`, the reserve
and `check_annuity_conv_resid` read the restated value. Where the column is 0 or less, the contract is
in payment at the valuation date, it has no *Rentenbeginn*, or the start is the agreed one or lies
before inception, the factor is the column's value.

### The call of the annuity in the call phase

The *Abrufphase* runs from the valuation date (`claim_status` `call_phase`) or from the policy month
`call_from_m` (the agreed event, where it acts), up to the *Rentenbeginn*. In it the policyholder may call
the annuity before the agreed start; the model's rule is that the call takes place at the first policy
anniversary `12k` that lies in the phase and after the valuation date, the earliest such anniversary that
is not before the insured reaches the minimum age for the call, and, where `ret_age_earliest` is above 0,
not before that age:

    first = duration_m_init + 1                 if claim_status = call_phase
          = max(call_from_m − 1, duration_m_init + 1)   otherwise (event acts)
    k_call = ⌈first / 12⌉
    call   = max( 12 k_call, 12 (call_min_age − issue_age), 12 (ret_age_earliest − issue_age) )

`call_min_age` = 62 is a row of `param_tariff_type.csv` [std], decision of the owner, 2026-12-01; the
last term applies only where `ret_age_earliest` is above 0. The hook `payout_call_mth()` returns `call`.
The core's `ret_start_mth()` takes it only where it lies before the agreed (and moved) start; otherwise the
start stays where it was. The call does not move the factor by a rule of its own: the guaranteed factor is
restated to the call month by `rf_guar_pp()` ("The guaranteed factor at a moved *Rentenbeginn*"), and the
current factor `annuity_rate_curr()` reads the attained age at the call, which the minimum age keeps within
the table of ages 60 to 75. Because `aufschub_y()` counts the years to the moved start, the whole deferment
moves to the call month: the account, the premium term, the commutation take-up `kapitalwahl_rate`, the
conversion capital and the annuity in payment all fall at the call. A call that moves the *Rentenbeginn* to
or before the month of a *Beitragsfreistellung* election leaves the election without effect
("Surrender, and the *Beitragsfreistellung* election").

**Setzung [std]:** the call is taken at the first anniversary in the phase, not before the minimum age of 62
years and not before `ret_age_earliest` where that is stated; no charge or discount for an early call is
applied. On a point with no call phase (`call_from_m` 0 and `claim_status` not `call_phase`) the hook is -1
and nothing changes.

### The annuity in payment

    U(k) = sur_ann_rate × G                                                  konstant
         = G × ( (1 + sur_ann_growth)^(k − n) − 1 )                          volldynamisch
         = θ·sur_ann_rate·G + G × ( (1 + θ·sur_ann_growth)^(k−n) − 1 )       teildynamisch, θ = 0.5
         = sur_ann_fall_rate x G x (1 - sur_ann_fall_decay)^(k - n)          fallend
         = (1 + sur_ann_zd_rate) x G x (1 + sur_ann_zd_growth)^(k - n) - G   zusatzdynamik

    annuity_pp(t)   = G + U(duration(t))         one instalment, paid in advance
    a(t)            = 0                            for t < 12n
                    = pols_annuitization(12n−1)    for 12n ≤ t < 12n + 12m   the Rentengarantiezeit
                    = l(t)                         for t ≥ 12n + 12m
    annuity_payments(t) = annuity_pp(t) × a(t)

**The instalment is the product's own unit and the model now pays it as one.** The timing is
established — *"Wir zahlen die Rente monatlich, jeweils zum Monatsersten"* [S9] § 1 Abs. 1 — and the
annual grid these notes were first written for could only compress twelve of them into one
start-of-year payment, a **[std]** that is now gone. `U` steps once a year, on the anniversary,
because an *Überschussrente* is redeclared annually.

The `fallend` system is the fourth payout system. Its first payout year carries `sur_ann_fall_rate`
times the guaranteed annuity and each later payout year carries the year before times
`1 - sur_ann_fall_decay`, so the surplus annuity starts highest and falls year by year, while the
guaranteed annuity G stays level. The rule is read by `annuity_sur_mth_pp(k)` only, and the two
parameters are read only on that branch; the payout cells take the result unchanged, so the
instalment and the claims run as for the other systems. The three existing systems are unchanged.

The `zusatzdynamik` system is the fifth payout system. Its surplus annuity is the amount by which the whole
annuity exceeds G, `(1 + sur_ann_zd_rate) x G x (1 + sur_ann_zd_growth)^(k - n) - G`: at the start of payment
the whole annuity is raised by `sur_ann_zd_rate` of G, and it rises by `sur_ann_zd_growth` in each later payout
year, guaranteed and surplus parts together. The two parameters are read only on that branch of
`annuity_sur_mth_pp(k)`; the payout cells take the result unchanged. The three existing systems and `fallend`
are unchanged. The rule applies only on a contract before the *Rentenbeginn* whose `surplus_use_payout` is
`zusatzdynamik`; on the other values of the column nothing changes and no error is raised.

**Surplus annuity of a pensioner at the valuation date (rule of the product, [std]).** For a contract in
payment at the valuation date (`claim_status` `annuity`, `guarantee_runoff`, `survivor_annuity` or
`payout_suspended`, that is `is_payout_init()`) the surplus annuity follows the use of the surplus for the
whole payout period. Let `u0 = annuity_sur_pp_init / 12` be the stated monthly surplus annuity, `g0` the
guaranteed monthly annuity `annuity_guar_mth_pp()`, and `s = max(0, k - duration_m_init() // 12)` the
completed policy years since the valuation date. The policy year of the valuation date pays exactly `u0`
(`s = 0`). Then:

    U(k) = (g0 + u0) x (1 + sur_ann_growth)^s - g0                  volldynamisch
         = u0 + g0 x ( (1 + sur_ann_theta x sur_ann_growth)^s - 1 ) teildynamisch
         = u0                                                       konstant, fallend, zusatzdynamik

The stated surplus annuity is the level reached at the valuation date and the dynamic forms rise from it;
the constant form stays on its level. The rule is read by `annuity_sur_mth_pp(k)` on its first branch only,
reads `surplus_use_payout()` and `annuity_guar_mth_pp()`, and changes no other cell. On a contract before the
*Rentenbeginn* nothing changes, and no error is raised for any value of the column. No check cell is changed.

**The Bonusrente of the deferment (rule of the product, [std]).** A bonus annuity already allotted from surplus to a
deferred annuity is promised from the allotment on. Let `B = bonus_annuity_pp_init / 12` be its monthly amount per
policy, read by `bonus_annuity_mth_pp()`; it is 0 on a point in payment at the valuation date, whose stated annuity
already contains it, and 0 on the neutral value of the column. Where `B > 0` on a contract before the *Rentenbeginn*:

    payout_sur_pp()          = U(n) + B                             the first payout year, before the share
    payout_sur_pp_mth(t)     = U(duration(t)) + B   for t >= 12n    the bonus level, not escalated
                             = U(duration(t))       for t < 12n    nothing before the Rentenbeginn

The bonus annuity is paid by the core's instalment `payout_sur_inst_pp(t)` in the pay months, beside the guaranteed
and the surplus annuity, on the policies in payment: `claims_annuity_bonus(t)`, the *Bonusrente* column of the
annuity. Like the guaranteed annuity it is paid on the annuitised count, so the total is `B x pols_if(t)` in every
payout month. Inside a *Rentengarantiezeit* it is paid on the living annuitants only, as `claims_annuity_bonus`
reads `pols_payout(t)` and not the run-off: the guaranteed instalments continue after a death and the bonus
annuity does not. That is a choice of the rule, stated here rather than left to be found.

The bonus reserve `BR` is the capital the *Kapitalabfindung* pays for it. Where `bonus_res_pp_init` is above 0,
`BR` is that reserve at the valuation date accumulated at the declared rate of each policy year up to the
*Rentenbeginn*: `BR = bonus_res_pp_init x (product of (1 + d(k)))` over `k = k_start() .. n - 1`. Otherwise `BR` is the
value of `B` at the applied *Rentenfaktor*, the inverse of the conversion, `BR = B x rf_unit / f`, and 0 where
`f <= 0`. The commutation claim of the policies taking the *Kapitalabfindung* in month `12n - 1` becomes

    claims_other(t, "COMMUTATION") = (K + BR) x pols_commutation(t)

so the bonus reserve is the column `claims_commutation`, and `net_cf` takes it through that column. The conversion
capital `K = capital_conv_pp()`, the reserve `av_pp`, `av_sur_pp` and the *Bewertungsreserven* do not change, and
no check cell is changed: `check_annuity_conv` reads `annuity_guar_mth_pp()` and `capital_conv_pp()`, which do not
carry the bonus. With `bonus_annuity_pp_init` at 0 every cell gives the value it gave before, and no error is raised.
Point 19 is the one shipped point that states a bonus annuity (60 EUR a year, with `bonus_res_pp_init` 400 EUR), so its payout and its commutation
differ from those of point 5 by that bonus, as recorded in the table of the schema build above.

`a(t)` is the mechanic the *Rentengarantiezeit* consists of: inside the guarantee window the
instalment is due whether or not the annuitant is alive, so it is weighted by the **annuitised**
count and not by survivors [R17] [R24], and the window is `12m` **instalments**. Because
`l(t) ≤ pols_annuitization(12n−1)` throughout the payout phase,
`a(t) = max(l(t), 1{12n ≤ t < 12n+12m} × pols_annuitization(12n−1))`, which is how
`check_annuity_guarantee()` states it. Inside the window the annual and monthly grids give the same
money to the cent, the count being fixed; they part company after it, where twelve monthly
measurements of a falling count are not one annual one, and that difference is the whole −388,36 €
the conversion moved on the anchor cell.

### The refund on death in payment

Instead of a *Rentengarantiezeit* the contract may state, in `annuity_death_form`, a refund on the
annuitant's death in payment: `premium_refund_less_annuity` (*Beitragsrückgewähr*) or
`capital_less_annuity` (*Kapitalrückgewähr*). With a refund form the guarantee does not run on
(`guarantee_runs_on_death()` of the core is false); the refund is paid once, at the end of the month of death.

    s                = annuitised_share() = 1 − kapitalwahl_rate         1 on a point in payment
    PC(t)            = s × prem_cum_pp_init                              for t < t_start()
                     = PC(t−1) + s × prem_inst_pp(t)                     otherwise      premiums paid, annuitised share
    K                = capital_conv_pp_init                              on a point in payment
                     = capital_conv_pp() × s                             otherwise      capital annuitised
    AC(t)            = annuity_paid_cum_pp_init                          for t < t_start()
                     = AC(t−1) + payout_guar_inst_pp(t)                  otherwise      guaranteed annuities paid
    refund(t)        = max(0, PC(t) − AC(t))     premium_refund_less_annuity
                     = max(0, K − AC(t))         capital_less_annuity
    benefit_death_pp(t) = refund(t) / s          in payment;  db_pp(duration(t)) in the deferment

The month's own instalment counts as paid. The refund refers to the **annuitised share** of the premiums or
of the capital, and the *Überschussrente* does not reduce it (`AC` adds the guaranteed instalment only). The
count in force in payment is the share of the policies that did not choose the capital, and the core pays the
refund per policy in payment (`pols_payout(t) = pols_if(t) / s`); the division by `s` makes
`claims(t, "DEATH")` in payment equal to the core's `payout_refund(t)`. The payment stands in the column of
the death claims, not in `annuity_payments(t)`, so `check_net_cf` holds through `claims_death`. The reserve in
payment follows through `res_payout_death_pp(t)`. Decision on the simplest reading: `benefit_death_pp(t)` reads
the refund only for the two refund forms; on `none` and `guarantee_period` it is 0.0 in payment and no other
form is read, so nothing changes where no refund is stated. A partial capital choice of the tariff is the
`kapitalwahl_rate` of the class; no further refund share exists. The rule is a **[std]**.

### Expenses and the cash flow statement

    base(t)      = l(t)  for t < 12n,   a(t)  for t ≥ 12n
    stamm(t)     = 1 on the Stammscheibe of the contract (is_stamm_slice()), 0 on every other slice
    expenses(t)  = stamm(t) × expense_acq_pp_once × 1{t = t_start() and duration_init = 0}
                 + stamm(t) × ( t < 12n ? expense_admin_pp_ann : expense_annuity_pp_ann ) / 12
                   × (1+expense_infl)^duration(t) × base(t)
                 + expense_claim_pp_once × ( pols_death(t) + pols_lapse(t) + pols_commutation(t) )

    net_cf(t)      = premiums(t) − claims_death(t) − claims_lapse(t) − claims_commutation(t)
                     − annuity_payments(t) − expenses(t)
    liability_cf(t) = − net_cf(t)

The administration expense is **a twelfth of the year's amount each month** rather than a monthly
level of its own, so a year of it on a closed cohort is exactly the annual grid's charge; the
inflation factor steps on the **anniversary**, because it compounds in policy years and a
twelfth-rooted inflation would be a different assumption wearing the same number. A policy leaving
mid-year now bears administration only for the months it was there, which is worth 23,04 € over the
anchor cell's run.

**The per-contract expenses fall once per contract, on the *Stammscheibe*.** The acquisition expense
and the two maintenance expenses are costs the insurer incurs per contract and not per euro of premium
or benefit, so a slice that is not the *Stammscheibe* of its contract (a *Dynamik*, a *Zuzahlung*, a
*Nachversicherung* or any other slice, `slice_kind` other than `stamm`) bears none of them: the
`stamm_factor()` of that slice is 0, and the cell multiplies each of the three by it. On a point with
`slice_kind` = `stamm`, which is every contract of one slice, the factor is 1 and nothing changes.
The settlement expense `expense_claim_pp_once` is per death, surrender or commutation and stays on every
slice, and the charges the tariff deducts from the account stay on every slice as well. The shipped
schema point of the second slice (`dynamik`) therefore carries no acquisition expense and no
maintenance expense, and its `expenses` fall accordingly; that is the rule and not a change of the
inputs.

`result_cf()` returns a `DataFrame` indexed by the 0-based **month** `t` (`index.name == "t"`),
contiguous from `t_start()` to `proj_len() − 1`, with these columns **in this order**:

    pols_if, pols_annuity, premiums, claims_death, claims_lapse, claims_commutation,
    annuity_payments, expenses, liability_cf, net_cf

`result_cf_annual()` sums it into policy years, indexed by the 1-based `policy_year`, which is the
view the worked example above is stated on. The account movements `av`, `av_sur`, `prem_to_av`,
`int_credited` and `bonus_credited` are **state, not cash flows**, they move once a policy year, and
they live in `result_pols()` with the rest of the annual state: the *Sparbeitrag* and the two credits
move money inside the contract and never cross the boundary, and a cash flow statement whose columns
do not all sum to its bottom line is one a reader has to know which columns to skip. The six that do
cross the boundary are `premiums`, the three `claims_*`, `annuity_payments` and `expenses`, and those
six are exactly what `check_net_cf()` reconciles.

**The result columns of the schema build.** Behind the columns above, `result_cf()` carries ten further columns, in this order: `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `loan_cf`, `claims_annuity_bonus`, `claims_guarantee`, `claims_survivor`, `bwr_alloc` and `annuity_guar`. They are the result columns the schema of the result tables gives this product class (`docs/vorbau.md`), and **every one is zero in every month**: no formula computes them yet. None of them enters `claims`, `net_cf`, `liability_cf` or a `check_*` identity, and a sum over the frame's months adds zero for each. `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `loan_cf`, `claims_annuity_bonus`, `claims_guarantee`, `claims_survivor` and `bwr_alloc` are cells of the core, which holds the result quantities several product classes carry (`docs/core.md`, "The outputs and checks"); `annuity_guar` is a cell of this tariff alone, and the schema gives its name only; the description below is set right against the catalogue of the class the schema cites (`docs/vorbau.md`, "What stays open"). `res_tariff` and `zzr` are balances or counts and not flows; how an annual view takes them is settled by the commit that first computes one. The columns the frame had before keep their names and their order.

| Column | The quantity it is to hold; zero until a formula computes it |
|---|---|
| `res_tariff` | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | The *Zinszusatzreserve* at month t |
| `claims_partial` | The partial payouts of month t (*Teilauszahlung*, withdrawal, call of capital) |
| `claims_rider` | The benefits of the riders (*Zusatzbausteine*) in month t |
| `loan_cf` | The cash flow of the policy loan (*Policendarlehen*) in month t |
| `claims_annuity_bonus` | The annuity or benefit paid from surplus in month t |
| `claims_guarantee` | The payments of the guarantee period after a death in month t, which stand inside `annuity_payments` today |
| `claims_survivor` | The survivors' benefits of month t |
| `bwr_alloc` | The *Bewertungsreserven* allocated in month t |
| `annuity_guar` | The guaranteed part of the annuity payments of month t; `claims_annuity_bonus` is to hold the part from surplus |

**The columns of a change of provider (phase B).** Behind these, `result_cf()` carries `transfer_in` and `transfer_out`, the core's cells of the capital received from another provider and paid out to one (`docs/core.md`, "The account movements and the further exits"). Each is 0.0 in every month but where an entry pays into it, a movement of `account_move_columns()` into `transfer_in` or a further exit of `exit_other_columns()` into `transfer_out`, and there it is `column_payment(t, column)`, the payment of the entries times their count; the core's `net_cf` takes the payment and its `check_net_cf_resid` rebuilds it from these columns. No shipped point names such an entry.

| Column | The quantity |
|---|---|
| `transfer_in` | The capital received in month t from another provider (*Anbieterwechsel*) or by a *Versorgungsausgleich*, income positive |
| `transfer_out` | The capital paid out in month t on a transfer to another provider or by a *Versorgungsausgleich*, outgo positive |

### The published identities

| Cells | Clock | Identity |
|---|---|---|
| `check_net_cf()` | month | `net_cf(t) = premiums − claims_death − claims_lapse − claims_commutation − annuity_payments − expenses`, and `liability_cf(t) = −net_cf(t)` |
| `check_pols_roll_fwd()` | month | `pols_if(t+1) = pols_if(t) − pols_death(t) − pols_lapse(t) − pols_commutation(t)`, and `pols_if(t) ≥ 0` |
| `check_decrement_closure()` | month | `Σ_t (pols_death + pols_lapse + pols_commutation) + pols_if(N) = pols_if_init()`, with `pols_if(N) = 0` — one past the last month — because `mort_rate` is 1 in the policy year at `omega_age − 1` |
| `check_av_roll_fwd()` | **year** | `av(k) + prem_to_av(k) − charge_from_av(k) + int_credited(k) + pup_uplift(k) − av_release(k) = av(k+1)` |
| `check_av_sur_roll_fwd()` | **year** | `av_sur(k) + bonus_credited(k) − av_sur_release(k) = av_sur(k+1)` |
| `check_prem_split()` | **year** | `prem_pp(k) = prem_to_av_pp(k) + charge_from_prem_pp(k)` and `charge_due_pp(k) = charge_from_prem_pp(k) + charge_from_av_pp(k)` |
| `check_cv_floor()` | **year** | `cv_pp(k) = max(cv_tariff_pp(k), cv_floor_pp(k))` and `cv_pp(k) ≥ cv_floor_pp(k)` [REG-R28] |
| `check_annuity_conv()` | scalar | `annuity_guar_mth_pp × 10 000 = capital_conv_pp × annuity_rate_appl()`, `annuity_rate_appl() = max(f_g, f_c) ≥ f_g`, and `capital_conv_pp ≥ guar_capital_pp` [S4] [S9]. The guaranteed factor `f_g` is the core's `rf_guar()`: the stated `rf_guar_pp` where it is above 0, else the factor rebuilt from the contract's bases, so a point without a stated factor is checked against the factor the annuity reads and not against the neutral 0 |
| `check_annuity_guarantee()` | month | `pols_annuity(t) = max(pols_if(t), 1{12n ≤ t < 12n+12m} × pols_annuitization(12n−1))` for `t ≥ 12n`, and `= 0` for `t < 12n` |

Each has a residual companion beside it, and **the residual's argument follows its cells' clock**:
`check_*_resid(t)` over months for the six monthly identities, `check_*_resid(k)` over policy years
for the four annual ones. A monthly residual for the *Deckungskapital* roll-forward would first have
had to invent a monthly reserve, which is the error the two-clock split exists to make impossible.
Each `check_*()` takes no argument and returns a `bool`. `check_net_cf()` is required of every delib
model by the library's first ruling and is asserted in `tests/test_model_conventions_de.py`.

---

## Processing order, on two clocks

**The annual block runs once per policy year `k`, at its start**, and is the whole of steps A1 to A6.
**The monthly block runs in every month `t` of that year**, and is steps M1 to M5. Steps A1 to A6 and
M3 run only in the accumulation phase; step A7 only at the boundary; step M4 only in the payout phase.

The annual block, for `k = k0 … N_y − 1`:

A1. **Open the year.** `age_y(k) = issue_age + k`, `calendar_year_y(k) = issue_year + k`. The opening
    state is `av_pp(k)`, `av_sur_pp(k)`, `spread_diff_pp(k)`, `alpha_cum_pp(k)` and `prem_cum_pp(k)`;
    the population is `pols_if(12k)`.
A2. **Test the phase and the elections.** Accumulation if `k < n`, payout if `k ≥ n`; `paid_up(k)` is
    true if `pup_year > 0 and k ≥ pup_year − 1`. If `k = pup_year − 1` and the contract is
    converting, `av_pp(k)` has already been reset to `pup_value_pp` by A1's recursion and
    `spread_diff_pp(k)` to zero; `pup_uplift(pup_year − 2)` — booked one year earlier, on the
    transition year — records the difference.
A3. **Premium in advance, decomposed.** `prem_pp(k)`, then `charge_acq_pp`, `charge_prem_pp`,
    `charge_admin_pp` and `charge_risk_pp` — the last two on **start-of-year** balances — then
    `charge_from_prem_pp`, `charge_from_av_pp` and the *Sparbeitrag* `prem_to_av_pp`.
A4. **Credit the *Deckungskapital* and accrue the guarantee.**
    `av_pp_at(k,"AFT_PREM") = av_pp(k) + prem_to_av_pp(k) − charge_from_av_pp(k)`, then
    `int_credited_pp(k) = rechnungszins × av_pp_at(k,"AFT_PREM")` and `av_pp_at(k,"AFT_INT")`.
    **This is the [std] ordering** — premium, then charges, then interest on what is left. The
    retrieved wordings fix the *decomposition* ([S8] § 1 Abs. 2, [S11] § 27 Abs. 1) but none of them
    fixes the **within-year sequence**, which stays a standardization.
A5. **Credit the surplus.** `decl_rate(k)` from the declared-rate path,
    `bonus_rate(k) = max(0, decl_rate(k) − rechnungszins)`, then `bonus_credited_pp(k)` to the
    *Ansammlungsguthaben*, at year end [R24].
A6. **Roll the spread account and strike the year's values.** `spread_diff_pp_at(k,"AFT_INT")`, hence
    `av_spread_pp_at(k,"AFT_INT")`, the surrender value `cv_pp(k)` and the death benefit `db_pp(k)`.
    These are what a claim in **any** month of the year is paid.
A7. **End of month `12n − 1` — the *Rentenbeginn*.** Strike `capital_gross_pp`, add `val_reserve_pp`,
    apply `max(guar_capital_pp, ·)` to get `K`; determine
    `f = max(rf_guar_pp, annuity_rate_curr)`; split the survivors between
    `pols_commutation(12n−1)` and `pols_annuitization(12n−1)`; pay `claims(12n−1,"COMMUTATION")`;
    strike `G`. Both account balances go to zero.

The monthly block, for `t = t_start() … N − 1`:

M1. **Open the month.** `duration(t) = t // 12` selects the year's state; the population is
    `pols_if(t)`.
M2. **Look up the year's rates and twelfth them.** The generational table at `(age(t), birth_year())`:
    `mort_rate_tariff(t)`, its unisex blend, and `mort_rate(t)`, its own-sex rate `× mort_be_factor`;
    `lapse_rate(t)` from the duration table at `policy_year(t)` (zero if `duration(t) ≥ n`), then
    `mort_rate_mth(t)` and `lapse_rate_mth(t)`, each `1 − (1 − r)^(1/12)`.
M3. **Premium, where one is due.** `prem_due(t)` in the first month of the policy year;
    `premiums(t) = prem_pp(duration(t)) × pols_if(t)`.
M4. **Payout phase, start of the month.** `annuity_pp(t) = G + U(duration(t))` paid on
    `pols_annuity(t)`, which is the annuitised count inside the *Rentengarantiezeit* and survivors
    after it.
M5. **End of the month — decrements, expenses, publish.** Death at `mort_rate_mth(t)` paying
    `db_pp(duration(t))`; then surrender on the survivors at `lapse_rate_mth(t)` paying
    `cv_pp(duration(t))`. Where `duration(t) = pup_year − 2`, `pup_cashout` is true and `is_anniv(t)`,
    the **whole surviving cohort** leaves through the surrender decrement. Expenses: acquisition at
    `t = t_start()` for new business; a twelfth of the year's maintenance or annuity administration
    per policy on `base(t)`, inflated by policy year; settlement expense on the month's deaths,
    surrenders and commutations. Then `pols_if(t+1)`, and
    `net_cf(t) = premiums − claims_death − claims_lapse − claims_commutation − annuity_payments −
    expenses`, with `liability_cf(t) = −net_cf(t)`.

---

## Known modeling pitfalls

These are the specific ways an implementation of *this* product looks right and is wrong. Each one
becomes a test in `tests/test_klassische_rentenversicherung_de.py`.

1. **Adding the declared rate on top of the guarantee.** The *laufende Verzinsung* **is** the
   *Garantieverzinsung* plus the *laufende Zinsüberschussbeteiligung* [REG-R53]. Assert
   `int_credited_pp(k) + bonus_rate(k)·av_pp_at(k,"AFT_PREM") = decl_rate(k)·av_pp_at(k,"AFT_PREM")`
   whenever `decl_rate(k) ≥ rechnungszins`, and that on model point 6 — a 2,75 % vintage against a
   2,55 % declaration — `bonus_rate(k) = 0` in every policy year while `int_credited_pp(k) > 0`. A model that
   credits 1,00 % **and** a further 2,55 % overstates the anchor cell's year-one
   crediting by 39 % (56,90 € against 40,87 €) and its accumulated value at *Rentenbeginn*
   by 8,5 % (63 882,72 € against 58 895,06 €), the whole of the error sitting in the
   *Ansammlungsguthaben* (12 718,53 € against 7 730,87 €).
2. **Getting the within-year order wrong.** Premium, then charges, then interest on the balance
   [std]. Crediting interest before the charges, or on the opening balance only, changes year-one
   interest by the whole of `i × (S(0) − C(0))`. Assert `int_credited_pp(k)` equals
   `rechnungszins × av_pp_at(k,"AFT_PREM")` exactly, and that
   `av_pp_at(k,"AFT_INT") ≠ (av_pp(k))·(1+i) + S(k)` on the anchor cell.
3. **Applying only the guaranteed *Rentenfaktor*.** The rule is `max(guaranteed, current)` [S4]
   [R24]. Assert `annuity_rate_appl() = 32.00` on the anchor (the current factor wins) and
   `= rf_guar_pp` on point 13 (the guarantee binds), and that
   `annuity_rate_appl() ≥ rf_guar_pp` on every point. A model taking the guaranteed factor
   alone understates the anchor's annuity by 12,5 %.
4. **Weighting the guaranteed annuity by survivors.** Inside the *Rentengarantiezeit* the instalment
   is due whether the annuitant lives or not [R17] [R24]. Assert
   `pols_annuity(t) = pols_annuitization(12n−1)` for `12n ≤ t < 12n + 12m` and `= pols_if(t)` after,
   and that the two differ at `t = 12n + 12m − 1` on the anchor. Assert also that point 9, with
   `rgz_years = 0`, has `pols_annuity(t) = pols_if(t)` at every payout month. The window is `12m`
   **instalments**, which is what a *Rentengarantiezeit* guarantees.
5. **Treating *Beitragsfreistellung* as a lapse.** They are separate decrements with different
   consequences: the paid-up contract keeps its guarantee vintage and its guaranteed *Rentenfaktor*
   and pays a reduced benefit; the surrendered one is gone for cash [R1] [R2]. Assert that on point 7
   `pols_if` is unbroken through the paid-up year `k = pup_year − 1`, `prem_pp(k) = 0` from it,
   `rechnungszins` is unchanged, and that the conversion itself moves **no** policy: `lapse_rate` in
   policy year `pup_year − 2` is the ordinary duration-9 table rate of 3,5 % and not 1, and
   `av_pp(pup_year − 1) = pup_value_pp > av_pp_at(pup_year − 2,"AFT_INT")`. What is **not** true is
   that surrender ceases: a *beitragsfrei* contract keeps its § 168 VVG *Kündigung* right, so
   `claims_lapse` stays positive from the paid-up year on — 767,92 € in policy year 10 on point 7 —
   and only the § 165 cash-out branch of point 8 empties the cohort, in the anniversary month of
   policy year `pup_year − 1`.
6. **Booking the *Kostenbeitrag* as an expense.** The charges are internal deductions that move money
   inside the contract; `expenses` is the insurer's best-estimate outgo. Assert
   `expenses(t) ≠ charge_due_pp(duration(t)) × pols_if(t)` and that `expenses(t)` is invariant to
   `charge_admin_prem_inst` and `charge_admin_av_ann`, while `av_pp(k+1)` is not. Double-counting them inflates outgo by
   the whole charge load and is the commonest way to make a German model look conservative.
7. **Computing the surrender value off the zillmered reserve.** § 169 Abs. 3 floors it at the reserve
   with acquisition costs spread evenly over the first five contract years [REG-R28]. Assert
   `cv_pp(k) = max(cv_tariff_pp(k), cv_floor_pp(k))`, that the floor **binds** in the anchor's early
   years and **stops binding** later, and that omitting it changes `claims_lapse` in the second
   policy year by the whole of `spread_diff_pp_at(1,"AFT_INT")`.
8. **Letting the *Stornoabzug* recover acquisition costs.** § 169 Abs. 5 permits a deduction only if
   agreed, quantified and appropriate, and voids one for unamortised acquisition costs [R1]
   [REG-R28]. Assert that `surr_charge_pp(k)` is a flat percentage of the pre-deduction value and
   carries **no** duration term outside the call phase, where it is 0 for a year that opens in
   `call_phase`, and that `cv_pp(k)` never falls below `cv_floor_pp(k)` however large
   `stornoabzug_rate` is set.
9. **Using one mortality basis where the product uses two.** The first-order basis fixes the risk
   charge and the guaranteed benefits; the second-order basis drives the projection [REG-R47].
   Assert `mort_rate(t) = mort_rate_base(t) × mort_be_factor` with `mort_be_factor > 1`, the table
   rate of the insured's own sex loaded, that `mort_rate_tariff(t)` is the unisex blend of the same
   table at the same age and birth year — 0,78 of a man's table rate and 1,30 of a woman's, so below
   a man's best estimate and above a woman's — that `charge_risk_pp` uses the **annual** `mort_rate_tariff` while `pols_death` uses the **monthly**
   `mort_rate_mth` derived from `mort_rate`, and that swapping them changes `net_cf`. Assert also
   that `1 − (1 − mort_rate_mth(t))^12 = mort_rate(t)`: the twelfth is geometric, and dividing the
   annual rate by twelve instead would leave `pols_if` above the annual grid's at every anniversary.
10. **Using a period mortality table.** DAV 2004 R is a *Generationentafel*; a period-table proxy
    priced at an annuitisation decades ahead understates the liability by a margin that dwarfs every
    other assumption [REG-R49]. Assert `mort_rate_tariff` depends on the birth year as well as
    `age(t)`: on the anchor, born 1977, `mort_rate_tariff` at attained age 67 in 2044 must be
    **strictly below** the same age's rate for a life born 1960, who reaches 67 in 2027.
11. **Charging the risk premium on a zero net amount at risk.** With
    `death_benefit_form = reserve` the death benefit **is** the reserve, so there is nothing
    at risk. Assert `charge_risk_pp(k) = 0` in every policy year on points 2 and 12, and that
    `charge_risk_pp(k) > 0` in every accumulation year on the anchor, where the benefit is the
    premiums paid. On that cell the net amount at risk **rises** to a peak of 4 570,46 € at `k = 5`
    and then declines, ending the deferment at 3 118,37 € rather than at zero: with the whole 25 ‰
    zillmered out of year 1, a 4 % premium charge and a 1,00 % *Rechnungszins*, the
    *Deckungskapital* never overtakes the premiums paid inside seventeen years, which is precisely
    why *Beitragsrückgewähr* is real risk cover on this design and not a formality. The risk charge
    itself rises from 2,24 € to 8,25 € at `k = 15` and holds there in the last year, because
    first-order mortality more than triples over the deferment while the amount at risk first rises
    by a half and then falls back to its opening level.
12. **Deducting the payout-phase administration charge from the annuity.** The *Rentenfaktor* is
    exogenous here and already carries the tariff's payout loading, so no such charge is
    held in `charge_table.csv` or `param_tariff_type.csv` or **applied**. Assert
    `annuity_payments(t) = (G + U(duration(t))) × pols_annuity(t)` exactly, with no charge term, and
    that the model's payout-phase `expenses` are a twelfth of the inflated per-policy
    `expense_annuity_pp_ann` on the exposed count plus the `expense_claim_pp_once` settlement cost of that
    month's deaths, and nothing else. The settlement line survives into the
    payout phase although the death pays no benefit, because stopping an annuity and running the
    *Rentengarantiezeit* succession is administration the insurer still performs.
13. **Paying a death benefit after *Rentenbeginn*.** The reference model pays none:
    `claims_death(t) = 0` for every `t ≥ 12n` on every model point, and the test asserts it. **This is
    now a modelling choice, not an absence of evidence.** [S4] § 1 Abs. 5 offers *Beitragsrückgewähr
    während der Rentenzahlungszeit* as an alternative to the *Rentengarantiezeit* — premiums paid
    less rider premiums less annuities already received at their inception-guaranteed level, the
    claim extinguishing once instalments exceed premiums — and § 3 Abs. 7 accumulates the surplus
    attributable to it with interest until it is paid or the claim lapses. Modelling it would add a
    second post-*Rentenbeginn* benefit path and move the worked example, so it is recorded here and
    **deliberately left out of this pass**. The other two documented mechanics are the
    *Rentengarantiezeit* [S1] [S4] [S9] and the survivor's-annuity rider, which begins only after any
    guarantee period expires [S10] § 1 Abs. 3.
14. **Letting the *Kapitalwahlrecht* leave the account behind.** Commuting policyholders receive
    `capital_conv_pp` — the same capital annuitants convert, *Bewertungsreserven* included [S9].
    Assert `claims_commutation(12n−1) = capital_conv_pp × kapitalwahl_rate × pols_surv_rb`, that
    both account balances are zero from `k = n`, and that on point 9 (`kapitalwahl_rate = 1.00`)
    `pols_if(t) = 0` and every cash flow is zero for `t ≥ 12n`.
15. **Forgetting that the guarantee vintage is a model-point attribute.** Existing contracts keep the
    *Rechnungszins* they were written on [R7] [REG-R14]. Assert that points 1, 6 and 14 credit
    1,00 %, 2,75 % and 0,90 % respectively, and that re-running point 6 on a single global 1,00 %
    rate moves its *Deckungskapital* at `Rentenbeginn` from 82 833,38 € to 78 800,71 €, −4,9 %,
    while its *Ansammlungsguthaben* goes the other way, 3 629,35 € to 7 201,32 €, +98 %. The
    conversion capital barely moves — 87 759,66 € against 87 292,06 €, −0,5 % — which is the point:
    a single global rate leaves the *total* looking almost right and puts the money in the wrong
    account, where it carries no guarantee.
16. **Letting `sex` reach the tariff.** Unisex has been compulsory since 21 December 2012
    [REG-R34] for the generations from 2013 on. Assert that two model points of such a generation
    identical but for `sex` produce identical `prem_pp`, identical `charge_*`, `charge_risk_pp`
    included — `mort_rate_tariff` is the unisex blend of the table there; for the generations of
    `param_keyed.csv` (`mort_tariff_unisex` = 0) the own-sex rate is the tariff rate by design, and
    the two points differ — and
    identical `annuity_rate_appl()`; only `mort_rate`, the decrement, differs.
17. **Amortising the acquisition charge against a shrunken *Beitragssumme*.** The § 4 DeckRV base is
    the sum of all premiums payable under the contract as written [REG-R16], not the premiums a later
    *Beitragsfreistellung* leaves behind. Assert `zillmer_amount` on point 7 is unchanged by
    `pup_year`, and that `alpha_cum_pp` never exceeds `zillmer_amount`.
18. **Truncating the payout phase.** A life annuity has no term; `proj_len() = omega_age −
    issue_age`. Assert `result_cf().index[-1] == proj_len() − 1`, that `pols_if(proj_len()) = 0` —
    one past the last row — and that the decrement closure sums to `pols_if_init()` exactly. A 40-year horizon on the anchor cell
    would drop a real, if small, tail of annuity payments beyond attained age 90.

---

## Policyholder behaviour modelling

Every formula here is **[std]**; nothing in the corpus calibrates any of it (gap 20).

- **Base surrender.** The duration table above, with the **duration-12 step** at the § 20 Abs. 1
  Nr. 6 EStG twelve-year threshold [R6] [REG-R45]. The shape is the assumption; the levels are
  placeholders. A German Schicht-3 projection with a lapse rate flat in duration has ignored the
  strongest single driver of German surrender behaviour.
- **No dynamic surrender.** The obvious German dynamic term would key the surrender rate on the gap
  between a market rate and the declared *laufende Verzinsung*, as frlib's euro-fund model keys it on
  the Livret A gap. It is **not implemented here**, for a reason worth stating: on this product the
  policyholder who surrenders forfeits a *guaranteed Rentenfaktor* struck on bases decades old, and
  the value of that forfeited option is exactly what a rate-gap formula does not capture. A model
  that adds a naive rate-gap term to a book of 4,00 % vintages will lapse precisely the contracts a
  real policyholder would never surrender.
- ***Beitragsfreistellung* as an election, not a rate.** A scalar per-policy account cannot carry two
  sub-populations with different *Deckungskapital*, and splitting the account would double the
  accumulation-phase state for a mechanic whose rate no source establishes. The model therefore
  carries `pup_m`, read as `pup_year()`, as a **deterministic election** on the model point, exercises both of its
  statutory branches (conversion, and cash-out below the *Mindestversicherungsleistung*) on points 7
  and 8, and says here that a portfolio model needs the sub-population split this one does not have.
- **The *Kapitalwahlrecht* as a take-up rate.** `kapitalwahl_rate` is a model-point attribute, base
  30 % [std]. The decision it stands for is a tax comparison — the *Ertragsanteil* at 18 % of each
  instalment against half the *Unterschiedsbetrag* once [R5] [R6] [REG-R41] [REG-R45] — and **this
  model computes no tax**, so the rate is a stand-in for a calculation it does not perform, not an
  estimate of one.
- **What is deliberately absent.** No *Widerruf* decrement (it sits inside the year-1 lapse rate,
  [REG-R23]); no premium-default path, although § 166 VVG makes German lapse a **three-way**
  decrement in reality [REG-R28] [REG-R30]; no *Wiederinkraftsetzung* [S11]; no selective-lapsation
  mortality loading; and no take-up modelling for the *Dynamik*, whose parameters are unestablished
  (gap 15).

---

## Worked example

**Configuration.** Model point 1, `point_id = 1`, `policy_id = DE-RV-0001`: `sex = M`;
`issue_age = 50`; `issue_year = 2027`; `duration_m_init = 0`, so the frame opens at `t = 0`, the
valuation date 1 January 2027;
`pols_if_init = 1.0`; `prem_form = regular`; `prem_gross_level_pp = 3 000,00 €`, the annual
premium; `prem_freq = annual`, hence `prem_freq_load = 1,000`; `prem_term_m = 204`, 17 years;
`deferment_period_m = 204`, so `aufschub_y = 17` and the *Rentenbeginn* falls at the end of month `t = 203` — the end of the
seventeenth policy year — at attained age 67;
`rechnungszins = 1,00 %`, the 2027 vintage [REG-R15]; `cost_group = zillmer_25`;
`rf_guar_pp = 28,00 €` per month per 10 000 €; `rf_scenario_id = base`;
`scenario_id = base`; `guar_capital_pp = 0,00 €`, so the guaranteed-contract-value floor is
inoperative on this cell; `death_benefit_form = premium_refund`; `db_incl_surplus = 0`;
`guarantee_period_m = 120`, ten years; `kapitalwahl_rate = 0,30`; `pup_m = 0`; `dyn_rate = 0,0000`;
`surplus_use_payout = konstant`; `av_pp_init = 0,00 €`; `av_sur_pp_init = 0,00 €`;
`prem_cum_pp_init = 0,00 €`; `alpha_amort_pp_init = 0,00 €`. Hence `proj_len_y() = 121 − 50 = 71`
and `proj_len() = 852`, so the frame is `t = 0 … 851`: the accumulation phase is `t = 0 … 203`, the
*Rentengarantiezeit* covers `t = 204 … 323` — a hundred and twenty guaranteed instalments — and the
survivor-weighted annuity runs from `t = 324` to `t = 851`.

**Assumptions, each tagged.** *Contractual and cited:* the *Rechnungszins* `i = 1,00 % p.a.`
[REG-R15]; the *Höchstzillmersatz* `charge_acq_bsum_once = 25 ‰` of the *Beitragssumme* [REG-R16], giving
`beitragssumme = 17 × 3 000,00 = 51 000,00 €` and `zillmer_amount = 1 275,00 €`, zillmered — taken
in full from the first year's premium and nil thereafter; the § 169 Abs. 3 five-year spread,
`surr_spread_years = 5`, giving `α̃(k) = 255,00 €` for `k = 0 … 4` [REG-R28]; the § 165
*Mindestversicherungsleistung* test, not triggered on this cell [R2]; the death benefit
*Beitragsrückgewähr*, the premiums paid to date, premiums only [S1] [R24]; the conversion rule
`monthly annuity = capital / 10 000 × Rentenfaktor` [R24]; and the applied factor
`max(garantiert, aktuell)` [S4] [R24]. *Insurer-discretionary current:* the declared *laufende
Verzinsung* `decl_rate = 2,55 % p.a.` level on the `base` path **[std]**, hence
`bonus_rate = max(0; 2,55 % − 1,00 %) = 1,55 % p.a.` **[std]**, with the *Ansammlungsguthaben*
itself credited at the full 2,55 % **[std]**; the *Bewertungsreserven* crystallisation
`bwr_rate = 1,5 %` of the accumulated value at *Rentenbeginn* **[std]** [S4] [R4]; the
*aktueller Rentenfaktor* at age 67 on the `base` path, `32,00 €` per month per 10 000 € **[std]**,
which exceeds the guaranteed `28,00 €` and therefore wins the `max()`; and the *Überschussrente*
under the `konstant` system, `sur_ann_rate = 12 %` of the *garantierte Rente*, level **[std]**.
*Charges (all levels [std]):* `charge_admin_prem_inst = 4,0 %` of each gross premium; `charge_admin_av_ann = 0,20 % p.a.`
of the *Deckungskapital*; the *Risikobeitrag* `ρ(k) = mort_rate_tariff(12k) × max(0, prem_cum_pp(k) +
prem_pp(k) − av_pp(k))`; `stornoabzug_rate = 2,0 %` of the pre-deduction value, subject to the
§ 169 Abs. 3 floor [R1] [REG-R28]; no payout-phase administration charge, **not applied**
(pitfall 12). *Behavioural and experience (all [std]):* mortality from the generational proxy
`dav2004r_proxy` at the birth year 1977, `q(sex, x) = q_base(sex, x) × (1 − improve(x))^(1977 + x − 2005)`,
annual and flat across a policy year, with `q_base(M, x) = 0,008 × 1,11^(x − 65)`, women at 0,6 of
men, and `improve(x) = 2,5 %` up to age 75 grading to 1,25 % at 90 and to zero at 120; first-order
mortality the unisex blend `mort_rate_tariff(t) = 0,45 q(M, x(t)) + 0,55 q(F, x(t))`; best-estimate
mortality `mort_rate(t) = q(M, x(t)) × 1,15`; surrender
6,0 % / 5,0 % / 4,5 % / 4,0 % (durations 4–7) / 3,5 % (8–11) / **6,0 % at duration 12** / 3,0 %
thereafter, and **zero from *Rentenbeginn***; the *Kapitalwahlrecht* take-up 30 %; and expenses of
400,00 € acquisition at issue, 45,00 € per policy p.a. in the accumulation phase and 30,00 € p.a. in
the payout phase, both inflating at 2,0 % p.a., plus 120,00 € per death, surrender or commutation
event. `omega_age() = 121`, the table's end age **[std]**. No *Dynamik*, no *Beitragsfreistellung*, no
*guar_capital_pp* floor, no behavioural modules.

**The frame.** The model projects **months**; the table below is
`RV_DE_S.Projection[1].result_cf_annual()`, the monthly frame summed into policy years, which is the
only view on which a year's worth of arithmetic can be read at once. Money to the cent and `pols_if`
to six decimals. The index is written as the 0-based policy year `k = policy_year − 1`, so row `k`
covers months `12k … 12k + 11`. Rows 0–16 are the whole accumulation phase; rows 17, 26, 27, 39, 54
and 70 sample the payout at the first annuity year, the last guaranteed year, the first
survivor-weighted year and three points down the tail. `av` and `av_sur` are the two balances at the
**start** of the row's year, for the model point as a whole, taken from `result_pols()`; they are
state rather than cash flow and they move once a year, which is why they are not columns of
`result_cf()`.

| k | pols_if | av | av_sur | premiums | claims_death | claims_lapse | claims_commutation | annuity_payments | expenses | net_cf |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 1.000000 | 0.00 | 0.00 | 3,000.00 | 3.21 | 158.85 | 0.00 | 0.00 | 451.05 | 2,386.89 |
| 1 | 0.938964 | 1,519.98 | 23.33 | 2,816.89 | 6.56 | 249.60 | 0.00 | 0.00 | 47.84 | 2,512.89 |
| 2 | 0.890953 | 4,042.19 | 84.73 | 2,672.86 | 10.13 | 320.97 | 0.00 | 0.00 | 45.76 | 2,295.99 |
| 3 | 0.849762 | 6,354.51 | 180.39 | 2,549.29 | 13.98 | 364.21 | 0.00 | 0.00 | 44.02 | 2,127.08 |
| 4 | 0.814632 | 8,506.50 | 307.89 | 2,443.90 | 18.13 | 447.45 | 0.00 | 0.00 | 42.97 | 1,935.35 |
| 5 | 0.780865 | 10,486.66 | 463.59 | 2,342.60 | 22.57 | 529.13 | 0.00 | 0.00 | 41.95 | 1,748.95 |
| 6 | 0.748404 | 12,304.06 | 644.47 | 2,245.21 | 27.31 | 605.44 | 0.00 | 0.00 | 40.94 | 1,571.52 |
| 7 | 0.717196 | 13,967.30 | 847.70 | 2,151.59 | 32.44 | 592.02 | 0.00 | 0.00 | 39.61 | 1,487.51 |
| 8 | 0.690769 | 15,565.18 | 1,076.15 | 2,072.31 | 38.04 | 653.35 | 0.00 | 0.00 | 38.87 | 1,342.04 |
| 9 | 0.665210 | 17,039.61 | 1,324.26 | 1,995.63 | 44.06 | 711.11 | 0.00 | 0.00 | 38.13 | 1,202.33 |
| 10 | 0.640487 | 18,395.98 | 1,589.87 | 1,921.46 | 50.50 | 765.42 | 0.00 | 0.00 | 37.40 | 1,068.14 |
| 11 | 0.616569 | 19,639.42 | 1,870.92 | 1,849.71 | 56.71 | 1,399.52 | 0.00 | 0.00 | 38.12 | 355.36 |
| 12 | 0.578052 | 20,236.59 | 2,109.34 | 1,734.15 | 63.24 | 721.45 | 0.00 | 0.00 | 34.76 | 914.70 |
| 13 | 0.559115 | 21,351.86 | 2,419.94 | 1,677.35 | 71.29 | 762.57 | 0.00 | 0.00 | 34.27 | 809.22 |
| 14 | 0.540672 | 22,380.68 | 2,743.25 | 1,622.02 | 79.93 | 801.50 | 0.00 | 0.00 | 33.77 | 706.81 |
| 15 | 0.522705 | 23,325.74 | 3,077.69 | 1,568.11 | 89.21 | 838.27 | 0.00 | 0.00 | 33.27 | 607.36 |
| 16 | 0.505196 | 24,189.60 | 3,421.67 | 1,515.59 | 99.15 | 872.91 | 8,753.86 | 0.00 | 50.34 | −8,260.68 |
| 17 | 0.341689 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 878.47 | 14.53 | −892.99 |
| 26 | 0.323923 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 878.47 | 17.50 | −895.97 |
| 27 | 0.321020 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 821.49 | 16.75 | −838.24 |
| 39 | 0.243306 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 611.16 | 16.89 | −628.05 |
| 54 | 0.025536 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 55.21 | 2.87 | −58.08 |
| 70 | 0.000000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Total** | — | — | — | **36,178.65** | **726.45** | **10,793.78** | **8,753.86** | **23,029.38** | **1,637.92** | **−8,762.75** |

The cohort is extinct before the frame ends. The table's rate for a man of this cohort reaches 1 at
attained age 114, and 1,15 times it reaches 1 a year earlier, so the last 1,78 × 10⁻⁶ of a policy
die at the end of policy year 64, at attained age 113, and the seven policy years after it are rows
of exact zeros. They are kept because `result_cf().index[-1] == proj_len() − 1` is a machine-checked
property of this library, and `pols_if(852)` — one past the last month — is the exact zero the
closure identity below needs.

**The Total row is summed over all 852 months at full precision and then rounded**, not summed from
the rounded cells, and the two differ: summing the 71 rounded annual rows gives `net_cf` =
−8 762,76 € against −8 762,75 €. The largest single-column gap is `premiums`, 36 178,67 €
against 36 178,65 €; `claims_death`, `claims_lapse` and `annuity_payments` each move a cent likewise. No rounded quantity
is re-used anywhere: every row is computed at full precision and rounded once, at the point of
display.

The shape is a long positive accumulation phase, a −8 260,68 € spike in policy year 17 where the
*Kapitalabfindung* falls on 30 % of the survivors, and a negative annuity tail running another
forty-seven years. Undiscounted, the cell collects 36 178,65 € and pays out 44 941,40 €.

**What the monthly grid moved, against the annual-step model this replaced.** Premiums are
**identical** — 36 178,65 € — and so is every account balance, every surrender value and the
conversion capital: the whole annual layer is bit-identical, on all fourteen model points. Three
columns moved, each for a reason:

| Column | Annual grid | Monthly grid | Why |
|---|---|---|---|
| `annuity_payments` | 23 417,74 € | **23 029,38 €** | Twelve instalments paid through the year on a cohort that loses lives, instead of twelve paid at the start of it. Inside the *Rentengarantiezeit* the two agree to the cent — 878,47 € a year — because the count is fixed there; the whole −388,36 € is in the survivor-weighted tail |
| `claims_death` | 738,43 € | **726,45 €** | Deaths and surrenders now compete month by month rather than once a year |
| `claims_lapse` | 10 781,25 € | **10 793,78 €** | The other side of the same shift: total exits are unchanged at every anniversary, the split is not |
| `expenses` | 1 660,96 € | **1 637,92 €** | A policy leaving mid-year bears administration for the months it was there |

### Independent checks

These rebuild table cells a **different way** — from the tariff parameters rather than from the
recursion — in arithmetic a reader can follow with a calculator.

**Check 1 — the first policy year, `k = 0`, from the tariff parameters alone.** The account
arithmetic is annual and nothing here reads the model:

    Beitragssumme = 17 x 3,000.00                         = 51,000.00
    alpha_total   = 0.025 x 51,000.00                     =  1,275.00  (P(0) covers it: all in year 1)
    beta(0)       = 0.040 x 3,000.00                      =    120.00
    gamma(0)      = 0.0020 x 0.00                         =      0.00  (the account is empty)
    q(M, 50)      = 0.008 x 1.11^-15 x (1 - 0.025)^(1977+50-2005)
                  = 0.00167203 x 0.57292998               = 0.00095796   (a woman: 0.6 of it)
    q*(0)         = (0.45 + 0.55 x 0.6) x 0.00095796      = 0.00074721   (the unisex blend)
    rho(0)        = 0.00074721 x (0.00 + 3,000.00 - 0.00) =      2.2416
    charges due   = 1,275.00 + 120.00 + 0.00 + 2.2416     =  1,397.2416  (all met from the premium)
    S(0)          = 3,000.00 - 1,397.2416                 =  1,602.7584
    int_credited  = 0.0100 x 1,602.7584                   =     16.0276
    V at year end = 1,602.7584 + 16.0276                  =  1,618.7860
    Delta after 0 = (0.00 + 1,275.00 - 255.00) x 1.01     =  1,030.2000
    cv_floor(0)   = 1,618.7860 + 1,030.2000               =  2,648.9860
    cv_tariff(0)  = (1,618.7860 + 24.8428) x 0.98         =  1,610.7561  (the floor wins)

Every line of that is unchanged from the annual-step model, which is the point of the two-clock
split. The **decrements** are where the month enters, and the year's totals are a sum of twelve:

    q(0)          = 0.00095796 x 1.15                     = 0.00110165   annual, on the own sex
    q^m(0)        = 1 - (1 - 0.00110165)^(1/12)           = 0.00009185   monthly
    w(0)          = table duration 1                      = 0.06         annual
    w^m(0)        = 1 - (1 - 0.06)^(1/12)                 = 0.00514301   monthly
    deaths, mth 0 = 1.000000 x 0.00009185                 = 0.00009185
    lapses, mth 0 = (1.000000 - 0.00009185) x 0.00514301  = 0.00514254
    deaths, yr 0  = sum over the twelve months            = 0.00107102
    lapses, yr 0  = sum over the twelve months            = 0.05996453
    claims_death  = 3,000.00 x 0.00107102                 =      3.2131
    claims_lapse  = 2,648.9860 x 0.05996453               =    158.8452
    expenses(0)   = 400.00 + sum of twelve x 45.00/12 x l
                    + 120.00 x 0.06103555                 =    451.0511
    net_cf, yr 0  = 3,000.00 - 3.2131 - 158.8452 - 451.0511 = 2,386.8906

which is the table's first row to the cent. Two things to read off it. The twelve monthly deaths sum
to 0,001071 against the annual grid's 0,001102 and the twelve monthly lapses to 0,059965 against
0,059934 — the **competing-decrement shift**, and the survivors at the anniversary are the same
0,938964 either way, because `(1 − q^m)^12 (1 − w^m)^12 = (1 − q)(1 − w)` exactly. And the surrender
value the leavers are paid is `cv_pp(0)` in every month of the year, § 169 Abs. 3 VVG striking it at
the **end** of the *Versicherungsperiode*.

The load-bearing line of the annual block is the seventh: the acquisition charge takes 42,5 % of the
year-one premium, leaving a *Sparbeitrag* of 1 602,76 €, and the § 169 Abs. 3 floor then stands
1 030,20 € **above** the tariff *Deckungskapital* at the end of the first year. That gap is the whole
of *Zillmerung* in one line, and it is why the floor binds through policy year 4 and stops binding in
policy year 5.

**Check 2 — the declared rate contains the guarantee.** The two credits are struck on the same base
and must together be the declared rate, never the declared rate on top of the guarantee:

    guarantee  0.0100 x 1,602.7584 = 16.0275837631
    surplus    0.0155 x 1,602.7584 = 24.8427548328
    sum                             = 40.8703385959
    declared   0.0255 x 1,602.7584 = 40.8703385959     identical to ten decimals

A model crediting 1,00 % **and** a further 2,55 % puts 56,90 € into the first year instead of
40,87 €, 39 %
too much; rolled forward on the same premium and charge schedule that reaches 63 882,72 € of
accumulated value at *Rentenbeginn* against the correct 58 895,06 €, an 8,5 % overstatement sitting
entirely in the *Ansammlungsguthaben* (12 718,53 € against 7 730,87 €). The mirror image is model
point 6 below.

**Check 3 — the *Rentenbeginn*, rebuilt from the two balances.** At the end of month `t = 203` — the
end of the seventeenth and last accumulation year — the *Deckungskapital* stands at 51 164,1935 € per
policy and the *Ansammlungsguthaben* at 7 730,8705 €:

    capital_gross  = 51,164.1935 + 7,730.8705           = 58,895.0641
    val_reserve    = 0.015 x 58,895.0641                =    883.4260
    K              = max(0.00, 58,895.0641 + 883.4260)  = 59,778.4900
    f              = max(28.00, 32.00)                  =     32.00    (the current factor wins)
    G              = 59,778.4900 / 10,000 x 32.00       =    191.2912  EUR a month
    U              = 0.12 x 191.2912                    =     22.9549  EUR a month
    annuity_pp     = 191.2912 + 22.9549                 =    214.2461  EUR a month, in advance
    pols_surv_rb   = 0.489528 - 0.000159 - 0.001241     =   0.488128
    commutations   = 0.30 x 0.488128                    =   0.146438
    claims_commut. = 59,778.4900 x 0.146438             =  8,753.8628
    annuitisations = 0.70 x 0.488128                    =   0.341689   = pols_if(204)
    annuity_pay    = 214.2461 x 0.341689                =     73.2056  EUR a month
                     x 12 months of the guarantee       =    878.4676  EUR in policy year 18

matching the table at policy years 17 and 18. The instalment is the product's own unit, and the
annual figure is now a **sum of twelve of them** rather than a year's annuity paid at once; inside
the *Rentengarantiezeit* the count is fixed, so the year's total is the same 878,47 € the annual grid
gave and the two models agree to the cent. They part company from policy year 28, where the count is
survivors and twelve monthly measurements of it are not one annual one. Applying the guaranteed
28,00 € instead would give G = 167,3798 €, 87,5 % of the right answer and 12,5 % of the whole payout
phase lost, the annuity scaling linearly in `f`.

**Closure, twice.** The decrements account for the whole policy — summed over all 852 months at full
precision, deaths 0,366140 + surrenders 0,487422 + commutations 0,146438 + survivors at
`t = 852` — one past the last month — 0,000000 = 1,000000 exactly, against
`pols_if_init() = 1,000000`. The survivor term is exactly zero because `mort_rate` is 1 no later than
the policy year at attained age 120 = `omega_age() − 1` — on this cell from attained age 113 — which is what makes `proj_len_y() = omega_age() −
issue_age` the right horizon: a 40-year run would strand 0,231225 of a policy at attained age 90 and
silently drop most of the tail of the payout phase. And the account rolls forward — in policy year 0,
at fund level, `0.00 + 1,602.7584 − 0.00 + 16.0276 − 98.8035 = 1,519.9825 = av(1)`, where 98,8035 €
is the end-of-year balance of 1 618,7860 € carried out by the 0,061036 of a policy that died or
surrendered **at any point in the year**. The same identity closes in every policy year, including
across the *Rentenbeginn*, where `av_release(16)` is the **whole** balance. That is
`check_av_roll_fwd()`, and it is stated per policy **year**: the *Deckungskapital* is defined at
anniversaries, so a monthly residual for it would first have had to invent a monthly reserve.

**One thing the table does not show, and it is the point of the *Rentengarantiezeit*.** In policy
year 27, the last guaranteed year, `pols_annuity` is 0,341689 — the count that annuitised — in every
one of its twelve months, while `pols_if` has fallen to 0,321261 by the last of them. The instalment
is due either way, so the year's outgo is 878,47 € and not the roughly 830 € a survivor weighting
would give. From policy year 28 the two coincide. `check_annuity_guarantee()` asserts it in every
month of every model point.

#### Variant A — the *Einmalbeitrag* form (model point 2)

A 55-year-old woman paying a single 50 000,00 € premium for a twelve-year deferment to the same
attained age 67, with `death_benefit_form = reserve` and `kapitalwahl_rate = 0.00`.

| k | pols_if | av | av_sur | premiums | claims_death | claims_lapse | annuity_payments | expenses | net_cf |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 1.000000 | 0.00 | 0.00 | 50,000.00 | 51.13 | 2,891.92 | 0.00 | 451.05 | 46,605.90 |
| 1 | 0.938953 | 44,335.01 | 680.39 | 0.00 | 52.62 | 2,269.01 | 0.00 | 47.84 | −2,369.47 |
| 11 | 0.616442 | 31,514.81 | 5,807.39 | 0.00 | 82.06 | 2,243.50 | 0.00 | 38.11 | −2,363.68 |
| 12 | 0.577916 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1,563.71 | 22.19 | −1,585.90 |
| 23 | 0.550128 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1,483.26 | 26.44 | −1,509.70 |
| 39 | 0.373831 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 984.05 | 26.25 | −1,010.29 |
| 65 | 0.000000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Total** | — | — | — | **50,000.00** | **778.54** | **21,457.85** | **45,978.75** | **1,873.31** | **−20,088.45** |

Totals again at full precision then rounded; the rounded-cell `net_cf` is −20 088,46 €. Three things
read off it. The *Beitragssumme* is the single premium, so `zillmer_amount` is 1 250,00 € and the
first year's *Sparbeitrag* is 46 750,00 € — 93,5 % of the premium against the anchor's 53,4 %, which is
the whole economic difference between the two forms. The net amount at risk is **identically zero**
in every policy year, the benefit being the *Deckungskapital* itself, so the *Risikobeitrag* disappears from
the decomposition. And the conversion capital is 62 913,28 € against the anchor's 59 778,49 €, a
*garantierte Rente* of 201,32 € a month, on a contract that paid 50 000,00 € once rather than
51 000,00 € over seventeen years.

#### Variant B — the 2,75 % legacy vintage (model point 6)

An in-force contract written in 2005 on a 2,75 % *Rechnungszins* and the 40 ‰ *Höchstzillmersatz*,
twenty-two policy years elapsed at the valuation date 1 January 2027, so the frame opens at
`t_start() = 264` — policy year 23 — and the *Rentenbeginn* falls at the end of month 299, the end
of policy year 25. Its opening state is the one this model's own recursion produced for the same
contract before the mortality came from the table factory, and it is kept as the contract's state at
the valuation date: one policy at duration 20, rolled forward two years by the model, leaves 0,931471 of it in
force with a *Deckungskapital* of 69 523,08 €, an *Ansammlungsguthaben* of 3 365,28 € and premiums
paid of 57 024,00 € per policy, so the cell is the continuation of a projectable contract rather
than a guess, and its rows are that run's from policy year 23 on.

| k | pols_if | av | av_sur | premiums | int_credited | bonus_credited | claims_death | claims_lapse | claims_commutation | annuity_payments | net_cf |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 | 0.931471 | 64,758.71 | 3,134.66 | 2,414.37 | 1,841.04 | 79.93 | 260.05 | 2,154.54 | 0.00 | 0.00 | −67.86 |
| 23 | 0.899236 | 66,407.54 | 3,103.35 | 2,330.82 | 1,884.09 | 79.14 | 283.51 | 2,201.25 | 0.00 | 0.00 | −220.49 |
| 24 | 0.867776 | 67,933.58 | 3,071.15 | 2,249.28 | 1,923.82 | 78.31 | 308.44 | 2,244.15 | 22,038.07 | 0.00 | −22,436.98 |
| 25 | 0.585943 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 2,349.79 | −2,379.05 |
| 49 | 0.328780 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1,271.62 | −1,299.74 |
| 78 | 0.000000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Total** | — | — | — | **6,994.47** | **5,648.95** | **237.38** | **852.00** | **6,599.94** | **22,038.07** | **57,787.31** | **−81,518.56** |

Two columns appear here that the anchor table omits, `int_credited` and `bonus_credited`, because
their **ratio** is the point. Over the three remaining accumulation years the contract is credited
5 648,95 € of guaranteed interest and 237,38 € of surplus — and every euro of that surplus is the
declared 2,55 % paid on the *Ansammlungsguthaben*'s **own** balance. Not one cent is interest surplus
on the *Deckungskapital*: `bonus_rate = max(0; 2,55 % − 2,75 %) = 0` in every policy year, because a contract
already guaranteed more than the insurer is declaring receives no interest surplus at all. A model
with one global *Rechnungszins* cannot produce that row; a model that adds the declared rate to the
guarantee produces its opposite. The same cell shows the other legacy asymmetry: a *garantierter
Rentenfaktor* of 34,00 € struck on 2005 bases **beats** the current 32,00 €, so the
`max(garantiert, aktuell)` resolves to the guarantee; and the 40 ‰ charge set carries no
*Stornoabzug*, so `cv_pp(22)` is the undeducted 77 299,94 € against a § 169 Abs. 3 floor of
73 848,84 €, inoperative twenty-two years in.

#### What changed in these notes, and why

Five statements written before the model existed did not survive contact with it, and were corrected
here rather than worked around in the model. (i) ***`pup_uplift` moved one row earlier***, to the
transition year `k = pup_year − 2`: the fund-level roll-forward needs it there, or
`check_av_roll_fwd()` fails by the whole uplift. The amount is unchanged. (ii) ***Pitfall 5 no
longer asserts that the surrender claim in the paid-up row is zero***: a *beitragsfrei* contract
keeps its § 168 VVG *Kündigung* right, so ordinary surrender continues after a
*Beitragsfreistellung* — 767,92 € in policy year 10 on point 7 — and what distinguishes the election from
a lapse is that the conversion itself moves no policy. (iii) ***Pitfall 1's and pitfall 11's magnitudes were wrong for this
parameterisation*** and now carry the model's own figures: the double-credit error is 8,5 % of the
accumulated value rather than "more than half" of the *Deckungskapital*, and the anchor's net amount
at risk **rises** to 4 570,46 € at `k = 5` and ends the deferment at 3 118,37 € rather than falling
towards zero. (iv) ***Pitfall 15's "more than a fifth" was wrong***, and wrong in an interesting
direction: re-running point 6 on a global 1,00 % rate moves its *Deckungskapital* at *Rentenbeginn*
by −4,9 % and its *Ansammlungsguthaben* by +98 %, while the conversion capital moves by −0,5 %.
The vintage error is a **misallocation between the two accounts**, not a hole in the total, which
is why it survives a reasonableness check on the headline figure. (v) ***Pitfall 12 overstated the
payout-phase expense***: `expenses(t)` there is the inflated `expense_annuity_pp_ann` on the exposed
count **plus** the `expense_claim_pp_once` settlement cost of that month's deaths, which is a small
percentage of the line in the first payout year and grows with mortality down the tail.

---

## Valuation and reserve pointers

This library publishes gross best-estimate-style liability cash flows, undiscounted, on a declared
grid. The valuation layers consume them and are cited, never reproduced.

- **The German statutory *Deckungsrückstellung*.** The HGB reserve of § 341f HGB, computed
  prospectively **on the *Rechnungsgrundlagen* of the premium calculation** [REG-R54] and discounted
  at no more than the § 2 DeckRV rate applicable when the contract was concluded [REG-R14]. It is
  **not** the Solvency II best estimate: an insurer carries two liability measures, and the
  *Überschussbeteiligung*, the *Zinszusatzreserve* and the § 139 VAG *Bewertungsreserven* test all
  run on the **HGB** side [REG-R14] [REG-R54]. `av_pp(t) × pols_if(t)` is this model's contribution
  to that line, not the line itself — a statutory *Deckungskapital* is a prospective reserve on
  first-order bases while `av_pp` is a retrospective account roll-forward, and the two coincide only
  under assumptions this model does not impose.
- **The *Zinszusatzreserve*.** Arises where the § 5 Abs. 3 DeckRV *Referenzzins* falls below a
  contract's tariff rate, and the § 12 MindZV *Sicherungsbedarf* test compares a Bundesbank month-end
  swap rate with **the highest *Rechnungszins* applicable to the contract over the next fifteen
  years** — a window that bites hardest on annuity business [REG-R17] [REG-R18]. Model points 6 and
  14, on 2,75 % and 0,90 % vintages, are exactly the cells that would carry one. **Not computed.**
- **The surplus layer.** The MindZV's 90 / 90 / 50 minima are a minimum **transfer to the RfB**, not
  a minimum payout [REG-R18] [REG-R10] [REG-R19]. This model represents the **credited outcome** —
  `decl_rate` and the *Ansammlungsguthaben* — not the three result sources that fund it; a model of
  the surplus chassis itself belongs in delib's `kapitallebensversicherung`.
- **Solvency II.** Best estimate plus risk margin [REG-R6], `BEL = Σ_t v(t) × liability_cf(t)` over
  the stream this model publishes, with the future discretionary benefits — the surplus credit and
  the *Bewertungsreserven* crystallisation — the substance of the calculation. **No risk-free curve,
  cost-of-capital rate or contract-boundary rule in this library was read from a retrieved
  instrument** [REG-R2] [REG-R4], so every such figure would be [std]. And **the guarantees are
  options**: the `max(guaranteed, current) Rentenfaktor` [S4] is a written option on the insurer's
  own future annuity tariff and the *Rechnungszins* floor a written interest guarantee, neither of
  which the deterministic path prices. A stochastic-on-deterministic run — this recursion, the
  crediting rule and the conversion rule re-evaluated per scenario — is what a
  time-value-of-options-and-guarantees calculation consumes.
- **IFRS 17 and professional standards.** A profit-participating deferred annuity would be measured
  under the variable fee approach [REG-R55], on this same fulfilment-cash-flow engine; actuarial work
  sits under the DAV *Fachgrundsätze* and the § 141 VAG *Verantwortlicher Aktuar*, distinct from the
  MaGo's *versicherungsmathematische Funktion* [REG-R56] [REG-R11] [REG-R21].

---

## Key sensitivities and model risks

In rough order of leverage on a German deferred-annuity block.

1. **The *Rentenfaktor*, and the fact that it is not calibrated to the shipped mortality table.**
   The annuity amount is `K / 10 000 × f`, so the whole payout phase scales linearly with `f`, and
   `f` is **[std]**. Market anchors now exist and the shipped values sit above them: 2025 averages of
   24,33–27,18 guaranteed and 27,27–30,40 current by deferment term [R24], and a current-factor
   average of 25,97 for 2022 [R19], against a shipped `base` current factor of 32,00 at age 67.
   **A user recalibrating to market would lower it**, and the payout phase scales linearly with the
   change. The reference library warns that a
   model publishing a [std] *Rentenfaktor* **and** a [std] annuity table must say whether the two are
   consistent and which is authoritative [REG-R49]. **They are not calibrated to each other, and the
   *Rentenfaktor* is authoritative**: it fixes the benefit amount, while the mortality proxy fixes
   only how long that amount is paid. The model publishes `annuity_due_factor()` — the annuity-due
   present value on the shipped proxy at the guarantee interest basis — purely as a diagnostic, so
   the gap is visible rather than hidden. Anyone substituting a real DAV 2004 R must re-strike the
   *Rentenfaktoren* with it or accept an inconsistency the model will not flag.
2. **The declared rate and the guarantee vintage together.** `bonus_rate = max(0, decl_rate −
   rechnungszins)` is a difference of two numbers of similar size, so a 25 bp move in `decl_rate`
   moves the *Ansammlungsguthaben*'s accrual by about 16 % on the 1,00 % vintage and by **all of it**
   on the 2,75 % vintage, where the rate is already clipped at zero. The declared path is a level
   [std] scenario, not a forecast; the market's own 2026 averages disagree with each other by 33 bp
   [REG-R53], and one carrier's actual 2026 declaration is 3,00 % [S15] — 45 bp above the shipped
   path, which on the 1,00 % vintage is a 29 % change in `bonus_rate`.
3. **Mortality, in two dimensions.** For a deferred annuity the improvement trend matters more than
   the level, because the conversion happens decades out: on the anchor cell the annuitant reaches 67
   in 2044, 39 improvement years after the proxy's 2005 base. Both the base rate and the improvement of `dav2004r_proxy` are [std],
   and the trend is the more dangerous of the two — the German construction uses a *Starttrend*
   converging to a weaker *Zieltrend* and the proxy uses a single age-graded rate, which is a
   documented simplification and not a replication [REG-R49].
4. **The surrender assumption, and the option it ignores.** Cumulative surrender over the anchor's
   seventeen accumulation years is material, and every surrendering policy forfeits a guaranteed
   *Rentenfaktor* struck on bases that will look generous by 2044. The model's lapse rates are
   unconditional; a policyholder who valued the forfeited option would surrender less. The
   direction of the error is therefore known and one-sided.
5. **The *Kapitalwahlrecht* take-up rate.** At 30 % it removes nearly a third of the annuity block at
   `t = 16` and replaces it with a single payment. It is a pure [std] with no evidence (gap 20), and
   it substitutes for a tax comparison the model does not perform [R6] [REG-R45].
6. **The charge set, and the § 169 Abs. 3 floor it collides with.** `charge_acq_bsum_once` at the statutory
   ceiling makes the year-one *Sparbeitrag* small and the early *Deckungskapital* correspondingly
   thin, but the floor then reverses most of that for surrender purposes [REG-R16] [REG-R28], so the
   two parameters must be moved together.
7. **The annuity's timing, now that the grid can carry it.** The model pays the instalment
   **monthly in advance**, which is what the *Rentenfaktor* quotes and what the wordings describe
   — *"Wir zahlen die Rente monatlich, jeweils im Voraus"*. Neither the exact payment date within
   the month nor the in-advance/in-arrears basis was established [S13] [R24] (gap 19), so the
   in-advance reading is still **[std]**; what is no longer a modelling artefact is the *frequency*.
   The annual grid this model ran on compressed the twelve instalments into one start-of-year
   payment, which was generous to the payout phase by roughly half a year's interest on one year's
   annuity and by a full year of survivorship on instalments a decedent did not live to collect:
   on the anchor cell that compression was worth 388,36 €, 1,7 % of the payout phase, and the
   whole of it sat outside the *Rentengarantiezeit*, where the count is fixed and the two grids
   agree to the cent.
8. **Everything the model does not do.** No *Bonusrente* allotment in the accumulation phase (an allotted one is read, "The Bonusrente of the deferment"), no *Zuzahlung* beyond the agreed top-up, no survivor's annuity, no
   § 163 VVG adjustment, no *Zinszusatzreserve*, no MindZV allocation, no *Sicherungsbedarf* test, no
   tax. Each is named where it belongs above; together they are the reason this is a mechanics
   demonstration and not a valuation.

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-klassische_rentenversicherung-r1
[R11]: #delib-klassische_rentenversicherung-r11
[R12]: #delib-klassische_rentenversicherung-r12
[R13]: #delib-klassische_rentenversicherung-r13
[R17]: #delib-klassische_rentenversicherung-r17
[R19]: #delib-klassische_rentenversicherung-r19
[R2]: #delib-klassische_rentenversicherung-r2
[R20]: #delib-klassische_rentenversicherung-r20
[R21]: #delib-klassische_rentenversicherung-r21
[R24]: #delib-klassische_rentenversicherung-r24
[R3]: #delib-klassische_rentenversicherung-r3
[R4]: #delib-klassische_rentenversicherung-r4
[R5]: #delib-klassische_rentenversicherung-r5
[R6]: #delib-klassische_rentenversicherung-r6
[R7]: #delib-klassische_rentenversicherung-r7
[REG-R10]: #delib-reg-r10
[REG-R11]: #delib-reg-r11
[REG-R14]: #delib-reg-r14
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R17]: #delib-reg-r17
[REG-R18]: #delib-reg-r18
[REG-R19]: #delib-reg-r19
[REG-R2]: #delib-reg-r2
[REG-R20]: #delib-reg-r20
[REG-R21]: #delib-reg-r21
[REG-R23]: #delib-reg-r23
[REG-R24]: #delib-reg-r24
[REG-R27]: #delib-reg-r27
[REG-R28]: #delib-reg-r28
[REG-R30]: #delib-reg-r30
[REG-R34]: #delib-reg-r34
[REG-R38]: #delib-reg-r38
[REG-R4]: #delib-reg-r4
[REG-R41]: #delib-reg-r41
[REG-R45]: #delib-reg-r45
[REG-R47]: #delib-reg-r47
[REG-R48]: #delib-reg-r48
[REG-R49]: #delib-reg-r49
[REG-R52]: #delib-reg-r52
[REG-R53]: #delib-reg-r53
[REG-R54]: #delib-reg-r54
[REG-R55]: #delib-reg-r55
[REG-R56]: #delib-reg-r56
[REG-R6]: #delib-reg-r6
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->
