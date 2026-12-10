# Technical Notes

**Status:** Draft, 2026-08-29 (research access date 2026-08-29).

**Scope note.** These notes specify a reference liability cash-flow projection model — model name
**`Pflege_DE_S`**, **monthly** grid — for the standardized composite German
*Pflegerentenversicherung* defined in `product-spec.md` (same directory). This is not any single
insurer's product, and it was **drafted with no product document of any kind retrieved for it**:
direct HTTP egress from the build environment was blocked and the session's `WebSearch` budget was
exhausted before work on this product began. The citations have since been re-verified against the
primary documents, so that **27 of the 36 source entries in `sources.md` read `Retrieved: yes`, five
read `no` and four are partial** — a tag below is a record of a document read where its entry says
`yes`, and a pointer to be checked where it does not. [S#] / [R#] tags refer to the source list in
`sources.md` (numbering carried from `_research/pflegerentenversicherung.md`; frozen); [REG-R#] tags
refer to the cross-product reference library
`references/regulatory-and-actuarial-references.md` (its own R-numbering).
**[std]** marks standardizations introduced for the reference implementation; [unverified] marks
claims no source could corroborate. On this product **every biometric rate, every charge, every
lapse rate and the premium itself is [std]** — a fact stated here once and repeated at each
assumption table rather than left to be inferred. Parameter values are identical to those in
`product-spec.md`. Cells names, model-point columns and CSV headers are English `lower_snake_case`;
German terms of art keep their German form in prose.

---

## Model scope and conventions

- **Purpose.** Project **gross best-estimate liability cash flows, undiscounted** — *Beiträge*,
  *Pflegerente* payments, surrender payments, any *Todesfallleistung*, and expenses — for a
  single-policy model point, on an expected (probability-weighted) basis. The model publishes what
  a valuation layer consumes; it does **not** discount the projected stream and does not compute
  capital. Those layers are referenced under *Valuation and reserve pointers*, never reproduced. The
  *Deckungskapital* on the first-order bases and its *Zinszusatzreserve* are computed since phase B,
  block 37 ("The reserve" below).
- **The one place a discount rate appears.** The *Beitrag* is a **priced** quantity, struck by
  equivalence at the *Rechnungszins* on the first-order (*erster Ordnung*) bases [REG-R8] [REG-R47],
  so the model carries a second, self-contained actuarial-value engine — the `tar_*` cells and
  `mort_rate_tariff(t)` — whose only output is `premium_mth_pp()`. **That engine discounts; the projection does not.**
- **Projection frequency.** **Monthly grid.** The *Pflegerente* is a monthly annuity, the *Beitrag* a
  monthly instalment, and the *Pflegegrad* can change in any month, so the monthly grid is the
  contract's own rather than a refinement of an annual one. The `_S` suffix follows lifelib.
- **What `t` counts, and the frame.** `t` is the **policy month index, 0-based**: `t = 0` is the
  month of issue, and `t` counts complete months elapsed since issue. `age(t) = issue_age + t //
  12`, so the attained age steps at the policy anniversary. The frame **starts** at
  `t = duration_m_init()`, which is `0` for new business and the elapsed duration for an in-force
  model point, and **ends** at `proj_len() - 1`, so the frame is
  `range(duration_m_init(), proj_len())` and the policy year is the 1-based label
  `y(t) = t // 12 + 1`. Where the frame starts is a product fact and is not asserted by the
  conventions suite; contiguity is.
- **`proj_len()` is the number of projected periods**, the **exclusive end** of the frame counted
  from `t = 0` — the library-wide reading, and lifelib's own `range(proj_len())`. Here

      proj_len() = 12 * (omega_age() - issue_age())

  which depends only on the entry age and the terminal age, **not** on `duration_m_init()`. The
  anchor cell (entry age 45, `omega_age = 110`) therefore has `proj_len() = 780` and runs to
  `t = 779`, 780 monthly rows, attained ages 45 to 109. A point opening at `duration_m_init() = d0`
  publishes `proj_len() - d0` rows and still ends at its own `proj_len() - 1`:
  `duration_m_init` shortens the frame at the front, never at the back.
- **Terminal age.** `omega_age = 110` **[std]**, the end age of `pflege_aktive_proxy`, every death
  table closing with a rate of 1.0 at 109 so the model is a closed system rather than a truncated one
  and the decrement closure holds exactly. It is a modelling choice, not a table fact — the DAV tables run higher [R15] [REG-R51] —
  and it costs nothing material: an active life aged 45 survives to 110 with probability of the
  order of 1e-4 on the shipped basis.
- **Timing conventions [std].** Within month `t`: the *Beitrag* is collected **at the start** of the
  month, in advance, from the lives then in the premium-paying states; the *Pflegerente* is paid
  **at the start** of the month, in advance, to the lives then in a paying *Pflegegrad*; per-policy
  and premium-related expenses are charged at the start of the month; transitions act **over** the
  month; and death and surrender benefits fall **at the end** of the month. `pols_if(t)` is the
  count at the **start** of month `t` and is the weight on that same `result_cf()` row's cash flows,
  as the house style requires; end-of-period state is reached through `pols_if_at(t, "AFT_DECR")`.
- **Why the annuity is in advance.** German *Renten* are conventionally *monatlich vorschüssig*, and
  paying in advance puts the annuity on the same weight as the premium it replaces, which is what
  lets `check_waiver()` reconcile the two streams against one ledger.
- **Currency, sign and rounding.** EUR throughout. `net_cf(t)` is **income-positive** (premiums +,
  annuity, surrender, death benefit and expenses −), with the outgo-positive orientation published
  as `liability_cf(t) = -net_cf(t)`. Intermediate values at full precision; displayed cash flows to
  euro cents and `pols_if` to six decimals **[std]**.
- **Out of scope, deliberately, each in one line.** No *Überschussbeteiligung* — the surplus chassis
  belongs to `products/kapitallebensversicherung/`. No *Beitragsdynamik*: the acceptance rate on each
  offer is a behavioural assumption this corpus cannot support. No § 38
  VVG premium-default conversion: every lapse is a surrender (phase B computes an agreed or stated
  *Beitragsfreistellung*, "The paid-up contract"), and the direction of the bias
  is stated in the product specification. No taxation of premium or benefit, the benefit's treatment
  being an open question [R23] [REG-R41]. No select mortality after onset of care — the shipped
  in-care mortality is an aggregate, and the consequence is pitfall 9 and model risk 9. No
  *Pflege-Bahr* *Zulage*, statutorily unavailable [R8]. And no three-month *Nachprüfung* notice tail:
  whether § 174 VVG reaches a *Pflegerente* through § 177 was not established [REG-R29] [unverified];
  § 176 VVG extends §§ 150–170 *entsprechend* to the *Berufsunfähigkeitsversicherung* only, which is
  a point against the extension but not a decision on it.
## Model point attributes

`model_point_table.csv` is indexed by `point_id` and is the **only** input file without a
`provenance` column, a model point being a configuration rather than an assumption (delib ruling 2).
"Exercised by" names the points that make the attribute do work.

| Attribute | Type | Meaning | Exercised by |
|---|---|---|---|
| `point_id` | int | Index; `Projection` is parameterized by it | all |
| `policy_id` | str | Human-readable identifier, `PFL-0000NN` | all |
| `sex` | enum {M, F} | The **projection** basis. Pricing is unisex [REG-R34], so this must not reach `premium_mth_pp()` | 1 (F) vs 2 (M), identical otherwise |
| `issue_age` | int | Age last birthday at issue; drives `proj_len()` and every rate lookup | 14 (18, the youngest permitted), 13 (65, the oldest) |
| `duration_m_init` | int | Complete months elapsed at the projection start; `0` for new business. The frame opens at this `t` | 11 (240), 12 (336) |
| `claim_status` | enum {none, pg1…pg5, ps1…ps3, claim_pending} | State at the projection start: `none` an active life, `pg<g>` a life in claim at *Pflegegrad* g, `ps<s>` a *Pflegestufe* of an old contract read as `pg<s+1>`, `claim_pending` a claim reported and not decided, active with premium | 12 (`pg3`, in claim) |
| `rente_mth` | float | The *vereinbarte Pflegerente* at *Pflegegrad* 5, EUR per month — the scaling constant of the whole benefit | 13 (1 500), 14 (500) |
| `benefit_scale_id` | str | Key into `benefit_scale_table.csv`: `delib_std` or `bahr` | 5 (`bahr`) |
| `prem_end_age` | int | Attained age at which the *Beitrag* ceases; `110` (= `omega_age`) means lifelong | 4 and 9 (65, *abgekürzte Beitragszahlungsdauer*) |
| `prem_form`, `prem_freq` | enum {regular, single}; enum {monthly, quarterly, half_yearly, annual}, the keys of `prem_freq_table.csv` | Premium form, `single` the *Einmalbeitrag*; the instalment frequency of a `regular` premium, not read for `single` (shipped as `annual` there) | 1, 3, 4, 5, 6 |
| `premium_mth` | float | The contractual monthly *Beitrag*. **`0.0` means "derive by equivalence"** | 10 (75.00 supplied), 11 and 12 (in-force premiums) |
| `rating_factor` | float | *Risikozuschlag* multiplier on the gross premium; `1.00` at standard rates | 13 (1.50) |
| `wartezeit_m` | int | *Wartezeit* from inception, in months | 7 (36) |
| `karenz_m` | int | *Karenzzeit* from onset, in months | 7 (6) |
| `annuity_esc_rate` | float | Annual escalation of the annuity in payment; `0.0` = off | 8 (0.02) |
| `beitragsrueckgewaehr` | bool | *Beitragsrückgewähr* death benefit on/off | 9 (True) |
| `stornoabzug_rate` | float | Deduction from the *Rückkaufswert*, as a fraction; `0.0` = off | 10 (0.05) |
| `pols_if_init` | float | Policy count at the frame's first `t`; `1.0` everywhere here | all |
| `rechnungszins` | float | *Rechnungszins* of the contract: DeckRV § 2 Hoechstrechnungszins of 1,00 % for new business from 1 January 2025, which stays with the contract for its whole term [unverified as to the date] [REG-R14] [REG-R15] | all at 0.01 |
| `tariff_id` | enum {staffel, schwelle, adl, adl_oder_sgb, pflegestufen_alt, pflegeort_alt, konto_einmalbeitrag, zusatz} | The tariff within the product class. Neutral value `staffel` on every point | none |
| `tariff_generation` | enum {1942, 1967, 1987, 1994, 2000, 2002, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2012, 2013, 2014, 2015, 2017, 2018, 2022, 2025} | The tariff generation, a feature of its own and not derived from the year of issue by the model; of the formulas only `benefit_pct(g)` reads it, through the rows of `benefit_scale_table.csv` that the generation has of its own (1994, 2004, 2007, 2009, 2012, 2013 and 2015 for `delib_std`). Neutral value `2025` of the schema. On the shipped points it is the generation of `generation_table.csv` whose window of issue years holds the point's `issue_year` (decision of the owner, 2026-11-27, "The tariff generations" below): `2025` on every other point, `2007` on point 11 (issue 2007), `1994` on point 12 (issue 1999); a schema point carries it from the point it descends from | 11 (2007), 12 (1994) for the *Leistungsstaffel* |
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
| `occupation_class` | enum {standard, BG1, BG2, BG3, BG4, BG5} | Key of the occupation class. Neutral value `standard` on every point | none |
| `sum_assured` | number ≥ 0 | The sum insured at issue. Neutral value `0.0` on every point | none |
| `policy_term_m` | int ≥ 0 | The policy term in months; 0 where the class has none. Neutral value `0` on every point | none |
| `prem_term_m` | int ≥ 0 | The premium payment term in months. Neutral value `0` on every point | none |
| `prem_gross_level_pp` | number ≥ 0 | The agreed level premium of a year per policy. Neutral value `0.0` on every point | none |
| `prem_current_pp` | number ≥ 0 | The premium of a year as currently paid; 0 for the premium the model derives. Neutral value `0.0` on every point | none |
| `prem_employer_share` | number, 0 to 1 | The share of the premiums the employer has financed. Neutral value `0.0` on every point | none |
| `premium_pattern_id` | enum {level, steigend_a, fallend_a} | Key of the premium pattern over the term. Neutral value `level` on every point | none |
| `int_step_id` | enum {none, treppe_a, treppe_b} | Key of a stepped technical interest rate. Neutral value `none` on every point | none |
| `payout_plan_id` | enum {none, plan_a, plan_b} | Key of a plan of part payments by date and share. Neutral value `none` on every point | none |
| `benefit_schedule_id` | enum {konstant, linear_fallend, annuitaet_fallend_3pct} | Key of the schedule of the sum insured over the term. Neutral value `konstant` on every point | none |
| `death_benefit_form` | enum {none, sum, premium_refund, premium_refund_net, reserve, guarantee_months} | The form of the death benefit before the annuity starts. Neutral value `none` on every point | none |
| `risk_rider_sum` | number ≥ 0 | The sum insured of a term rider. Neutral value `0.0` on every point | none |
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
| `surplus_use` | enum {none, bonusrente, risikobonus, beitragsverrechnung, ansammlung, konto} | How the surplus is used before a benefit phase; the surplus streams reach `surplus_credit_pp`, which no use books yet ("The surplus on the reserve"). The uses a cell reads are `beitragsverrechnung`, which bills the *Zahlbeitrag* in `prem_inst_pp` ("The surplus rebate"), and `risikobonus`, which raises the *Pflegerente* by `risk_bonus_factor()` ("The risk bonus"); no other value is read. Neutral value `none` on every point | none |
| `surplus_use_next` | enum {none, bonusrente, risikobonus, beitragsverrechnung, ansammlung, konto}, or `-` for empty | The use of surplus from the switch month on. Neutral value `-` on every point | none |
| `surplus_switch_m` | int ≥ 0 | Policy month from which the use of surplus changes; 0 for never. Neutral value `0` on every point | none |
| `surplus_use_payout` | enum {none} | How the surplus is used while a benefit is paid. Neutral value `none` on every point | none |
| `av_sur_pp_init` | number ≥ 0 | The accumulated surplus balance per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_si_init` | number ≥ 0 | The bonus sum already allotted at the valuation date. Neutral value `0.0` on every point | none |
| `term_bonus_pp_init` | number ≥ 0 | The terminal bonus entitlement per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_res_pp_init` | number ≥ 0 | The reserve of the bonus per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_annuity_pp_init` | number ≥ 0 | The annual bonus annuity already allotted to a deferred annuity. Neutral value `0.0` on every point | none |
| `risk_bonus_pct` | number ≥ 0 | The bonus on the risk benefit as a **share** of the insured *Pflegerente*, read under `surplus_use` = `risikobonus` ("The risk bonus"): 0.25 is 25 % (decision of the owner, 2026-12-08, although the catalogue says "in per cent"). Where it is 0.0 the tariff's `risikobonus_pct` applies. Neutral value `0.0` on every point | none |
| `bwr_key_init` | number ≥ 0 | The key by which valuation reserves are allotted, at the valuation date. Neutral value `0.0` on every point | none |
| `sockel_pp_init` | number ≥ 0 | The base amount of the participation in the valuation reserves per policy at the valuation date, set against the allotment. Neutral value `0.0` on every point | none |
| `prem_status` | enum {paying, complete, paid_up, deferred, paused, arrears, waiver, dormant} | The premium side of the contract's status, read by the core's `prem_status_mth`, the state of a month, which `prem_due` asks through `prem_flows`; the state `waiver` lets the premium of the units not waived flow, the *Beitragsbefreiung* being the count `pols_prem` (`docs/core.md`, "The status and the phases"). `paid_up` and `dormant` are computed as the paid-up contract ("The paid-up contract"). Here `paying`, `complete` on the point with `prem_form = single` and `waiver` on the point in claim | all, derived |
| `av_pp_init` | number ≥ 0 | The account value or reserve per policy at the valuation date. Neutral value `0.0` on every point | none |
| `res_tariff_pp_init` | number | The reserve on the tariff basis per policy at the valuation date; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `res_claim_pp_init` | number ≥ 0 | The reserve of a benefit in payment per policy; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `prem_cum_pp_init` | number ≥ 0 | The premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `topup_cum_pp_init` | number ≥ 0 | The top-ups paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `prem_rider_cum_pp_init` | number ≥ 0 | The rider premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `wd_cum_pp_init` | number ≥ 0 | The withdrawals taken per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_si_init` | number ≥ 0 | The paid-up sum insured at the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_annuity_pp_init` | number ≥ 0 | The paid-up annual annuity per policy at the valuation date, the Bestand value of a contract already free of premium (`paid_up` or `dormant` at the valuation date). Read by `pup_rente_mth()` ("The paid-up contract"), which returns it over 12 where it is above 0. Neutral value `0.0` on every point | `pup_rente_mth` on a point free of premium at the valuation date with a value above 0 |
| `paid_up_m_init` | int ≥ 0 | Months since the contract was made paid-up. Neutral value `0` on every point | none |
| `reinstate_count_init` | int ≥ 0 | Number of reinstatements up to the valuation date. Neutral value `0` on every point | none |
| `arrears_pp_init` | number ≥ 0 | The premium arrears per policy at the valuation date, read by `arrears_stock_init_pp()` and set off at the conversion into the paid-up contract, `arrears_setoff_pp()` ("The paid-up contract"). Neutral value `0.0` on every point | `pup_rente_mth` on a point paid-up after arrears |
| `deferred_prem_pp_init` | number ≥ 0 | The deferred premiums per policy still owed at the valuation date. Neutral value `0.0` on every point | opening stock of the deferral, "The deferred premium" |
| `deferral_m_left` | int ≥ 0 | Months the premium deferral still runs. Neutral value `0` on every point | the repayment window, "The deferred premium" |
| `deferral_interest` | int, 0 to 1 | 1 where deferred premiums bear interest, 0 otherwise. Neutral value `0` on every point | the accrual of the stock, "The deferred premium" |
| `deferral_instalments_left` | int ≥ 0 | Months of repayment of deferred premiums still to come. Neutral value `0` on every point | the repayment window, "The deferred premium" |
| `pause_m_left` | int ≥ 0 | Months the premium pause still runs. Neutral value `0` on every point | none |
| `pause_m_used_init` | int ≥ 0 | Months of premium pause already used. Neutral value `0` on every point | none |
| `pause_effect` | enum {benefit, term, reserve, fund, premium, guarantee_new_basis, guarantee_unchanged} | What a premium pause reduces or changes. Neutral value `benefit` on every point | `benefit` and `reserve` on a `paused` point with `pause_m_left` above 0 ("The premium pause"); `premium` on the same point makes the pause a deferral, repaid after it |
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
| `dyn_rate` | number ≥ 0 | The annual rate of the agreed indexation of the premium. Neutral value `0.0` on every point | none |
| `dyn_end_m` | int ≥ 0 | Last policy month with indexation; 0 for never ending. Neutral value `0` on every point | none |
| `dyn_form` | enum {premium, benefit} | Whether the indexation is set on the premium or on the benefit. Neutral value `premium` on every point | none |
| `dyn_step_form` | enum {annual, triennial} | The rhythm of the indexation steps. Neutral value `annual` on every point | none |
| `topup_m` | int ≥ 0 | Policy month of the top-up, counted from 1; 0 for never. Neutral value `0` on every point | none |
| `topup_amount` | number ≥ 0 | The amount of the top-up. Neutral value `0.0` on every point | none |
| `topup_effect` | enum {term, benefit, fund, new_slice, prem_buyout, guarantee_new_basis, guarantee_unchanged} | What the top-up raises or changes. Neutral value `benefit` on every point | none |
| `nv_m` | int ≥ 0 | Policy month of the guaranteed insurability increase; 0 for never. Neutral value `0`; model point 21 carries 73 | `nv_acts()`, `nv_eff_m()` ("The agreed Nachversicherung") |
| `nv_sum` | number ≥ 0 | The sum or annual annuity of the increase, the annual *Pflegerente* at *Pflegegrad* 5 it adds. Neutral value `0.0`; model point 21 carries 10 000 | `nv_acts()`, `rente_mth_changes()`, `prem_gross_level_pp_changes()` ("The agreed Nachversicherung") |
| `nv_end_age` | int ≥ 0 | Age at which the guaranteed insurability ends. Neutral value `0` on every point | none |
| `wd_m` | int ≥ 0 | Policy month of the withdrawal, counted from 1; 0 for never. Neutral value `0` on every point | none |
| `wd_amount` | number ≥ 0 | The amount of the withdrawal. Neutral value `0.0` on every point | none |
| `call_from_m` | int ≥ 0 | Policy month from which the benefit may be called; 0 for never. Neutral value `0` on every point | none |
| `extend_term_m` | int ≥ 0 | Months by which the term is extended. Neutral value `0` on every point | none |
| `extend_m` | int ≥ 0 | Policy month from which the extension holds; 0 for never. Neutral value `0` on every point | none |
| `annuitize_share` | number, 0 to 1 | The share of the capital taken as an annuity. Neutral value `0.0` on every point | none |
| `change_m` | int ≥ 0 | Policy month of an agreed change of the contract; 0 for never. Neutral value `0` on every point | none |
| `prem_freq_next` | enum {annual, half_yearly, quarterly, monthly}, or `-` for empty | The premium payment frequency from the change month on. Neutral value `-` on every point | none |
| `prem_adj_m` | int ≥ 0 | Policy month of a premium adjustment; 0 for never. Neutral value `0` on every point | read by `prem_gross_level_pp_changes` ("The premium adjustment") |
| `prem_adj_factor` | number > 0 | The factor of the premium adjustment. Neutral value `1.0` on every point | read by `prem_gross_level_pp_changes` ("The premium adjustment") |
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
| `cover_end_age` | int ≥ 0 | The age at which the cover ends; 0 for lifelong or not used. Neutral value `0` on every point | none |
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
| `trigger_def` | enum {sgb_pg, sgb_ps, adl, adl_or_sgb} | The definition of the care case: the care grades (`sgb_pg`) or the care levels (`sgb_ps`) of the social code, the activities of daily living (adl), or the activities or the code (`adl_or_sgb`). Neutral value `sgb_pg` on every point | `trigger_def()`, through `inc_trigger_factor()` |
| `trigger_law_version` | str | The date of the version of the law the definition refers to, as year-month-day. Neutral value `2017-01-01` on every point | none |
| `dementia_trigger` | int, 0 to 1 | 1 where dementia triggers the benefit by itself, 0 otherwise. Neutral value `0` on every point | `dementia_trigger()`, through `inc_trigger_factor()` |
| `dementia_rider_annuity` | number ≥ 0 | The insured annuity of the dementia rider, paid until the care annuity begins; 0 for none. Neutral value `0.0` on every point | none |
| `benefit_pct_pg1` | number, -1 to 1 | The share of the annuity paid in care grade 1, 0 to 1; -1 for the share of `benefit_scale_id`. Neutral value `-1.0` on every point; a value from 0 goes before the schedule of `benefit_scale_id` for this grade ("The Leistungsstaffel agreed in the contract") | `benefit_pct(g)` |
| `benefit_pct_pg2` | number, -1 to 1 | The share of the annuity paid in care grade 2, 0 to 1; -1 for the share of `benefit_scale_id`. Neutral value `-1.0` on every point; a value from 0 goes before the schedule of `benefit_scale_id` for this grade ("The Leistungsstaffel agreed in the contract") | `benefit_pct(g)` |
| `benefit_pct_pg3` | number, -1 to 1 | The share of the annuity paid in care grade 3, 0 to 1; -1 for the share of `benefit_scale_id`. Neutral value `-1.0` on every point; a value from 0 goes before the schedule of `benefit_scale_id` for this grade ("The Leistungsstaffel agreed in the contract") | `benefit_pct(g)` |
| `benefit_pct_pg4` | number, -1 to 1 | The share of the annuity paid in care grade 4, 0 to 1; -1 for the share of `benefit_scale_id`. Neutral value `-1.0` on every point; a value from 0 goes before the schedule of `benefit_scale_id` for this grade ("The Leistungsstaffel agreed in the contract") | `benefit_pct(g)` |
| `benefit_pct_pg5` | number, -1 to 1 | The share of the annuity paid in care grade 5, 0 to 1; -1 for the share of `benefit_scale_id`. Neutral value `-1.0` on every point; a value from 0 goes before the schedule of `benefit_scale_id` for this grade ("The Leistungsstaffel agreed in the contract") | `benefit_pct(g)` |
| `waiver_from_grade` | int, 0 to 5 | The care grade from which the premium is waived; 0 for the first grade that pays. Neutral value `0` on every point | none |
| `home_care_pct` | number, 0 to 1 | The share of the annuity paid for care at home. Neutral value `1.0` on every point | none |
| `single_premium` | number ≥ 0 | The single premium of the contract; 0 for none. Neutral value `0.0` on every point | none |
| `lump_sum_m` | int, 0 to 12 | The lump sum on the first care case as a number of monthly annuities; 0 for none. Neutral value `0` on every point | none |
| `lump_sum_paid_init` | int, 0 to 1 | 1 where that lump sum has been paid at the valuation date, 0 otherwise. Neutral value `0` on every point | none |
| `death_benefit_pct` | number, 0 to 1 | The share of the premiums paid that is refunded on death; 0 for not used. Neutral value `0.0` on every point | none |
| `annuity_guarantee_m` | int ≥ 0 | The guaranteed number of monthly annuities, of which the rest is paid at once on death; 0 for none. Neutral value `0` on every point | none |
| `grade_duration_m_init` | int ≥ 0 | Months in the present care grade at the valuation date. Neutral value `0` on every point | none |
| `annuity_esc_factor_init` | number ≥ 1 | The factor by which the annuity has risen up to the valuation date; 1 for none. Neutral value `1.0` on every point | none |
| `esc_max_m` | int ≥ 0 | The longest time in months over which the annuity rises; 0 for no limit. Neutral value `0` on every point | none |
| `waiver_permanent_init` | int, 0 to 1 | 1 where the waiver of the premium is permanent at the valuation date, 0 otherwise. Neutral value `0` on every point | none |
| `annuity_locked_init` | int, 0 to 1 | 1 where the annuity is fixed for life at the valuation date, whatever the later grade, 0 otherwise. Neutral value `0` on every point | none |
| `sv_at_paid_up_init` | number ≥ 0 | The surrender value at the time the contract became paid-up, the base of the death benefit from then on. Neutral value `0.0` on every point | none |
| `res_death_pp_init` | number ≥ 0 | The reserve of the death benefit of the account tariff at the valuation date, per policy. Neutral value `0.0` on every point | none |
| `death_topup_pp_init` | number ≥ 0 | The melting additional amount of the death benefit of the account tariff at the valuation date, per policy. Neutral value `0.0` on every point | none |

The rows after the tariff's own columns are the common columns of the schema of the model points (`docs/vorbau.md`; `docs/core.md`, "The schema of the model points"): each of the ten model point tables carries them, the core checks every value against the schema when the table is read, and no formula reads them yet. A row gives the allowed range and the neutral value every shipped point carries, or how the value is derived for the point. The tariff's own columns above them are described in the same form in `schema_columns.csv` of this folder, and the table carries exactly the columns the two descriptions name. The last twenty-four rows are the columns of the class that the schema build added beside the tariff's own: each stands at the end of `model_point_table.csv` with its neutral value on every point, is described in `schema_columns.csv` of this folder, is checked on reading and is read by no formula yet.

**The three attributes most easily got wrong**, each a numbered pitfall: `sex` is a *projection*
input and must not touch the price [REG-R34]; `premium_mth = 0.0` is a sentinel, not a free contract;
and `duration_m_init` shifts where the frame **starts** without changing `proj_len()`.

### The model points

| # | Configuration | What it exercises |
|---|---|---|
| 1 | **Anchor.** F, entry 45, active (`none`), 1 000 €/mth, `delib_std`, lifelong, monthly, premium derived | The worked example |
| 2 | M, entry 45, otherwise identical to 1 | Unisex pricing against a sex-specific projection: same `premium_mth_pp()`, different claims |
| 3 | F, entry 55, quarterly, lifelong, `delib_std` | The upper half of the purchase cluster; quarterly instalments |
| 4 | M, entry 40, premiums to age 65, half-yearly | *Abgekürzte Beitragszahlungsdauer*; half-yearly instalments; the paid-up tail |
| 5 | F, entry 50, annual mode, `benefit_scale_id = bahr` | The statutory 10/20/30/40/100 grid, where *Pflegegrad* 1 **is** insured and waived |
| 6 | F, entry 60, `prem_form = single` | The *Einmalbeitrag*: one payment at `t = 0`, no premium-paying ledger thereafter |
| 7 | M, entry 50, `wartezeit_m = 36`, `karenz_m = 6`, monthly | Both waiting devices, and the *Karenz* ledger |
| 8 | F, entry 45, `annuity_esc_rate = 0.02`, monthly | The escalation ledger; `esc_pg` diverges from `pols_pg` |
| 9 | M, entry 45, `beitragsrueckgewaehr = True`, premiums to age 65, monthly | The death-benefit stream, `claims_death` non-zero |
| 10 | F, entry 48, `premium_mth = 75.00`, `stornoabzug_rate = 0.05` | A supplied premium instead of a derived one; a non-zero *Stornoabzug* |
| 11 | M, entry 42, `duration_m_init = 240`, active (`none`), monthly | An in-force point opening at `t = 240` with 20 years run |
| 12 | F, entry 55, `duration_m_init = 336`, `claim_status = pg3` | An in-force point **in claim**: waived premium and a paying state at the frame's first row |
| 13 | **Boundary.** M, entry 65 (top of the observed band), 1 500 €/mth, `rating_factor = 1.50` | Shortest pre-claim period, highest premium, a *Risikozuschlag* |
| 14 | **Boundary.** F, entry 18 (bottom of the band), 500 €/mth, monthly | Longest projection (`proj_len() = 1104`, `t = 0 … 1103`), smallest benefit, expense-dominated |
| 15 | as 1 with `policy_id` = `PFL-000015`, `tariff_id` = `schwelle`, `tariff_tier` = `kollektiv`, `tariff_line` = `komfort`, `layer` = `direct`, `pension_commitment` = `bolz`, `net_tariff` = `1`, `sales_channel` = `makler`, `collective_id` = `rahmen_a`, `surplus_group` = `gruppe_a`, `special_terms_id` = `sonder_a`, `benefit_exclusion_id` = `ausschluss_a` | **Schema point: keys.** Its `tariff_generation` is the generation of its *Beginnjahr*, as on the point it descends from (it carried `2017` until 2026-11-27). Descends from point 1 and is still computed as point 1: no formula reads the columns it sets |
| 16 | as 2 with `policy_id` = `PFL-000016`, `contract_id` = `PFL-000002`, `slice_no` = `2`, `slice_kind` = `dynamik`, `increment_basis` = `current`, `host_policy_id` = `PFL-000002`, `coinsurance_share` = `0.5` | **Schema point: contract and slices.** Descends from point 2 and is still computed as point 2: no formula reads the columns it sets |
| 17 | as 3 with `policy_id` = `PFL-000017`, `issue_month` = `7`, `birth_year` = `1971`, `birth_month` = `9`, `main_due_month` = `7`, `contract_date_offset_m` = `6`, `tax_start_year` = `2026`, `smoker` = `N`, `lives` = `2`, `issue_age2` = `40`, `birth_year2` = `1985`, `birth_month2` = `3`, `sex2` = `M`, `smoker2` = `N`, `joint_form` = `last`, `life2_alive_init` = `0`, `occupation_class` = `BG2` | **Schema point: persons, ages and dates.** Descends from point 3 and is still computed as point 3: no formula reads the columns it sets |
| 18 | as 4 with `policy_id` = `PFL-000018`, `sum_assured` = `25000.0`, `policy_term_m` = `240`, `prem_term_m` = `120`, `prem_gross_level_pp` = `1200.0`, `prem_current_pp` = `1260.0`, `prem_employer_share` = `0.5`, `premium_pattern_id` = `steigend_a`, `int_step_id` = `treppe_a`, `payout_plan_id` = `plan_a`, `benefit_schedule_id` = `linear_fallend`, `death_benefit_form` = `sum`, `risk_rider_sum` = `10000.0`, `rating_add_permille` = `2.5`, `rating_age_shift` = `3`, `rating_end_m` = `60`, `rating_kind` = `medical`, `accident_rider_sum` = `20000.0`, `di_waiver` = `1`, `di_rider_annuity` = `6000.0`, `ci_share` = `0.5`, `care_rider_annuity` = `3000.0`, `survivor_rider_annuity` = `2400.0` | **Schema point: benefit and premium.** Descends from point 4 and is still computed as point 4: no formula reads the columns it sets |
| 19 | as 5 with `policy_id` = `PFL-000019`, `surplus_use` = `bonusrente`, `surplus_use_next` = `none`, `surplus_switch_m` = `61`, `av_sur_pp_init` = `350.0`, `bonus_si_init` = `800.0`, `term_bonus_pp_init` = `120.0`, `bonus_res_pp_init` = `400.0`, `bonus_annuity_pp_init` = `60.0`, `risk_bonus_pct` = `0.25`, `bwr_key_init` = `150.0`, `sockel_pp_init` = `200.0` | **Schema point: surplus.** Descends from point 5 and is still computed as point 5: no formula reads the columns it sets |
| 20 | as 6 with `policy_id` = `PFL-000020`, `av_pp_init` = `5000.0`, `res_tariff_pp_init` = `4200.0`, `res_claim_pp_init` = `900.0`, `prem_cum_pp_init` = `6000.0`, `topup_cum_pp_init` = `1000.0`, `prem_rider_cum_pp_init` = `300.0`, `wd_cum_pp_init` = `500.0`, `paid_up_si_init` = `15000.0`, `paid_up_annuity_pp_init` = `480.0`, `paid_up_m_init` = `12`, `reinstate_count_init` = `1`, `arrears_pp_init` = `100.0`, `deferred_prem_pp_init` = `200.0`, `deferral_m_left` = `6`, `deferral_interest` = `1`, `deferral_instalments_left` = `12`, `pause_m_left` = `3`, `pause_m_used_init` = `6`, `pause_effect` = `term`, `loan_pp_init` = `2000.0`, `loan_rate` = `0.04`, `prem_deposit_pp_init` = `1500.0`, `admin_res_pp_init` = `75.0`, `res_topup_pp_init` = `950.0`, `acq_open_pp_init` = `400.0`, `acq_m_left_init` = `36`, `dyn_objections_init` = `2`, `nv_count_init` = `1`, `nv_sum_used_init` = `10000.0`, `claims_count_init` = `1`, `transfer_in_pp_init` = `8000.0`, `transfer_in_guar_pp_init` = `7000.0`, `other_annuity_pp` = `1200.0`, `manual_adj_pp_init` = `-50.0` | **Schema point: status and in-force values.** Descends from point 6 and is still computed as point 6: no formula reads the columns it sets |
| 21 | as 7 with `policy_id` = `PFL-000021`, `pup_m` = `0` as point 7, since `pup_start_mth` reads the column, `bfz_share` = `0.5`, `reinstate_m` = `133`, `dyn_rate` = `0.03`, `dyn_end_m` = `240`, `dyn_form` = `benefit`, `dyn_step_form` = `triennial`, `topup_m` = `61`, `topup_amount` = `5000.0`, `topup_effect` = `fund`, `nv_m` = `73`, `nv_sum` = `10000.0`, `nv_end_age` = `50`, `wd_m` = `85`, `wd_amount` = `2000.0`, `call_from_m` = `241`, `extend_term_m` = `60`, `extend_m` = `229`, `annuitize_share` = `0.5`, `change_m` = `49`, `prem_freq_next` = `quarterly`, `prem_adj_m` = `37`, `prem_adj_factor` = `0.9`, `transfer_in_m` = `25`, `transfer_in_amount` = `8000.0`, `transfer_out_m` = `145`, `transfer_allowed` = `0`, `va_m` = `97`, `va_share` = `0.5`, `va_origin` = `1`, `collective_exit_m` = `109` | **Schema point: agreed future events.** Descends from point 7 and is still computed as point 7: no formula reads the columns it sets |
| 22 | as 8 with `policy_id` = `PFL-000022`, `ret_age` = `67`, `deferment_period_m` = `120`, `ret_month` = `7`, `ret_age_earliest` = `62`, `ret_age_latest` = `72`, `ret_shift_m` = `-12`, `rf_guar_pp` = `27.5`, `rf_guar_share` = `0.5`, `rf_form` = `guar_only`, `rf_int` = `0.0125`, `rf_clause` = `trustee`, `rf_reduced` = `1`, `annuity_guar_pp` = `1800.0`, `guarantee_period_m` = `60`, `guarantee_period_m_next` = `180`, `annuity_death_form` = `capital_less_annuity`, `annuity_term_m` = `240`, `annuity_freq` = `quarterly`, `annuity_freq_next` = `annual`, `annuity_timing` = `arrears`, `survivor_share` = `0.6`, `annuity_pp_init` = `2400.0`, `annuity_sur_pp_init` = `120.0`, `annuity_sur_guar_pp_init` = `60.0`, `annuity_duration_m_init` = `24`, `guarantee_m_left_init` = `36`, `annuity_paid_cum_pp_init` = `4800.0`, `capital_conv_pp_init` = `60000.0`, `payout_arrears_pp_init` = `200.0`, `overpaid_pp_init` = `100.0`, `cover_end_age` = `65`, `karenz_m_left_init` = `3`, `claim_duration_m_init` = `18`, `claim_pending_m_init` = `4` | **Schema point: annuity and benefit phase.** Descends from point 8 and is still computed as point 8: no formula reads the columns it sets |
| 23 | as 9 with `policy_id` = `PFL-000023`, `fund_units_init` = `50.0`, `unit_price_init` = `105.0`, `surplus_units_init` = `5.0`, `fund_id` = `fonds_a`, `fund_alloc_id` = `mix_a`, `fund_alloc_next_id` = `mix_b`, `fund_switch_m` = `61`, `rebalancing` = `1`, `glide_rule_id` = `standard`, `units_guard_init` = `20.0`, `unit_price_guard_init` = `102.0`, `guar_level` = `0.8`, `guarantee_base` = `savings`, `guarantee_scope` = `surrender`, `guar_capital_pp` = `30000.0`, `lockin_pp_init` = `1000.0`, `lockin_rule` = `annual` | **Schema point: funds and guarantee.** Descends from point 9 and is still computed as point 9: no formula reads the columns it sets |
| 24 | as 10 with `policy_id` = `PFL-000024`, `trigger_def` = `adl_or_sgb`, `trigger_law_version` = `2013-01-01`, `dementia_trigger` = `1`, `dementia_rider_annuity` = `3000.0`, `benefit_pct_pg1` = `0.1`, `benefit_pct_pg2` = `0.3`, `benefit_pct_pg3` = `0.6`, `benefit_pct_pg4` = `0.9`, `benefit_pct_pg5` = `1.0`, `waiver_from_grade` = `3`, `home_care_pct` = `0.5`, `single_premium` = `20000.0`, `lump_sum_m` = `6`, `lump_sum_paid_init` = `1`, `death_benefit_pct` = `0.5`, `annuity_guarantee_m` = `36`, `grade_duration_m_init` = `14`, `annuity_esc_factor_init` = `1.05`, `esc_max_m` = `120`, `waiver_permanent_init` = `1`, `annuity_locked_init` = `1`, `sv_at_paid_up_init` = `2500.0`, `res_death_pp_init` = `700.0`, `death_topup_pp_init` = `300.0` | **Schema point: the tariff's own new columns.** Descends from point 10 and is computed as point 10 except for the five columns `benefit_pct_pg1` to `benefit_pct_pg5`, which `benefit_pct(g)` reads; no other formula reads the columns it sets |

**The points of the schema build.** Points 15 to 24 were added by the schema build (`docs/vorbau.md`, stage A5). Each descends from one of the points 1 to 10: it carries that point's value in every column a formula reads, a `policy_id` of its own, and values that are not neutral in the new columns of one group of the schema of the model points (`docs/core.md`, "The schema of the model points"), columns the core checks and no formula reads. Its computation is therefore still that of the point it descends from, except for the columns that a formula has since come to read (point 24: `benefit_pct_pg1` to `benefit_pct_pg5`, "The Leistungsstaffel agreed in the contract"); the computation behind the other columns is not built. The values are settings of the build, each chosen within its column's range alone: they need not fit one another or the tariff, and the commit that first computes a column has to set the point right.

Between them the fourteen points of the tariff exercise both premium forms, all four instalment frequencies, both
*Leistungsstaffeln*, every switchable option, two in-force points and both ends of the age band.

**Why model point 9 does not pay for life.** The *Beitragsrückgewähr* is the one option whose cost is
not a modest loading, and at a *Rechnungszins* of 1,00 % it is close to the whole premium: returning
nominal premiums on a death that is on average forty years away is worth about 0.67 of what was paid,
against a premium stream whose own present value is discounted *and* thinned by survival. Written
with a lifelong *Beitragszahlungsdauer* the equivalence's denominator, `U (1 − β) − D1 − a1`, falls to
7.0 of 313.5 units and the model point becomes a knife-edge: the premium is 2,702.18 € a month and a
small change in any basis would send the denominator to 0 or below, where the model raises. Point 9 therefore pays to 65, which is how the
German market writes a *Beitragsrückgewähr* tariff, and its premium is 628.11 € a month — still **9,7
times** the anchor's, which is the honest measure of what a gross return of premiums costs on this
basis rather than the "roughly doubles" the research file reasons to at a higher technical rate.

---

## Input files

Every file is a plain UTF-8 CSV in the model folder's **parent**, read once per model by a reader
cells in the `Data` Space (the `annuallife/TradLife_A` layout). Every file **except**
`model_point_table.csv` carries a final `provenance` column, one tag per row — delib ruling 2.

| File | Index columns | Value columns | Content |
|---|---|---|---|
| `model_point_table.csv` | `point_id` | the 229 further columns of the table above: the tariff's nineteen attributes, the common columns of the schema and the 24 columns of the class the schema build added | The model points, the fourteen of the tariff and the ten schema points behind them. **Exempt** from `provenance` |
| `benefit_scale_table.csv` | `benefit_scale_id`, `pflegegrad` | `benefit_pct`, `provenance` | The *Leistungsstaffel*: 0/30/50/75/100 % for `delib_std`, 0/40/70/100/100 % for `delib_std` in generations 1994, 2004, 2007, 2009, 2012, 2013 and 2015 (decision of the owner, 2026-11-30; the rows carry the generation in `tariff_generation`, `-` elsewhere), 10/20/30/40/100 % for `bahr` [R8] |
| (table factory) | `sex`, `age` | `pflege_aktive_proxy`, `pflege_aktive_1992_proxy`, `pflege_pg1_proxy` … `pflege_pg5_proxy`, `pflege_pg1_1992_proxy` … `pflege_pg5_1992_proxy` | No file: the annual death rates of the active state and of each *Pflegegrad*, ages 18–109, both sexes, from the core's table factory, chosen by `mort_table` and `mort_pg1_table` … `mort_pg5_table` of `param_tariff_type.csv`, and for the generations 1994, 2004 and 2007 the active table `pflege_aktive_1992_proxy` by the rows `mort_table` of `param_table_keys.csv` and the grade tables `pflege_pg<g>_1992_proxy` by the rows `mort_pg<g>_table` of the same file |
| `incidence_table.csv` | `sex`, `age` | `inc_rate`, `provenance` | Annual rate of entering **any** *Pflegegrad* from the active state, ages 18–109, both sexes; read times the generation's `inc_table_factor` of `param_keyed.csv` (0.80 in generations 1994, 2004, 2007; 0.90 in 2009, 2012, 2013, 2015; 1 elsewhere) |
| `care_table.csv` | `pflegegrad` | `entry_share`, `det_rate`, `rec_rate`, `provenance` | The in-care transitions in five rows: the distribution of the grade first entered, the annual deterioration rate to the next grade and the annual recovery rate to the previous grade or to active; the mortality of a grade is its table |
| `lapse_table.csv` | `policy_year` | `lapse_rate`, `provenance` | Annual lapse from the **active** state, policy years 1–40; year 40's rate applies to every later year |
| `surrender_table.csv` | `policy_year` | `rkw_prem_ratio`, `provenance` | The guaranteed *Rückkaufswert* as a fraction of premiums paid to date, policy years 1–40, clamped as for lapse at its last policy year `Y` (40), which `surrender_table_last_year()` reads from the table |
| `generation_table.csv` | `tariff_generation` | `first_issue_year`, `last_issue_year`, `rechnungszins`, `provenance` | The tariff generations with the window of issue years and the *Rechnungszins* of each (decision of the owner, 2026-11-27; "The tariff generations"), read by no cell |
| `param_tariff_type.csv` | `item` | `value`, `basis`, `provenance` | The tariff-type parameters, the first-order margins and the expense loadings, each expense row's unit at the end of its provenance; upstream's `basis_table.csv` and `expense_table.csv`; the house-wide and technical items, `check_tol` and `expense_infl` among them, are in the core file `core/Core/Data/param_core.csv`; `uv run python tools/params.py pflegerentenversicherung` lists every item the tariff reads with its value, layer, basis and provenance |

Eight files, each read by a reader cells in `Data`; the suite asserts there are no orphans.

---

## State variables

The contract is a **multi-state** risk. The state space is the one § 15 SGB XI defines [R2]
[REG-R51], plus the two absorbing exits a life-assurance contract adds:

```
   aktiv ──►  PG1  ⇄  PG2  ⇄  PG3  ⇄  PG4  ⇄  PG5
     │  ▲      │        │        │        │        │
     │  └──────┘ Reaktivierung / Herabstufung      │
     │         │        │        │        │        │
     ▼         ▼        ▼        ▼        ▼        ▼
   storno                    tot  (absorbing)
```

Forward moves are deterioration, backward moves are *Herabstufung* and, out of PG1,
*Reaktivierung*; death is reachable from every state. **Lapse is reachable only from `aktiv`**
[std]: a claimant whose premium is waived has nothing to lapse from and everything to lose. Pitfall
12 tests it.

| Variable | Description | Updated |
|---|---|---|
| `proj_len` | Number of projected months, `12 * (omega_age - issue_age)`; the frame's exclusive end | once per point |
| `duration_mth(t)`, `policy_year(t)`, `age(t)` | Months since issue (equal to `t`), the *Versicherungsjahr* `t // 12 + 1`, and the attained age `issue_age + t // 12` | monthly |
| `pols_act(t)`, `pols_karenz(t, g, z)` | Lives active at the start of month `t`; lives in *Pflegegrad* `g` whose *Karenzzeit* clock stands at `z`, `1 ≤ z ≤ karenz_m`, the ledger being empty when `karenz_m = 0` | monthly recursion |
| `pols_pg(t, g)` | Lives in *Pflegegrad* `g` at the start of month `t` whose *Karenzzeit* has been served — the ledger the annuity is paid on | monthly recursion |
| `esc_pg(t, g)` | The **escalation-weighted** counterpart of `pols_pg(t, g)`: the sum over those lives of `(1 + annuity_esc_rate)^(months since the annuity began / 12)`. Equal to `pols_pg` exactly when the dynamic is off | monthly recursion |
| `pols_care(t)`, `pols_if(t)` | Everyone in care, waiting or paid, `Σ_z Σ_g pols_karenz + Σ_g pols_pg`; and `pols_act + pols_care`, the in-force count at the **start** of month `t` | monthly |
| `pols_if_at(t, timing)` | `"BEF_DECR"` = `pols_if(t)`; `"AFT_DECR"` = `pols_if(t + 1)`. End-of-period state goes through here and never through `pols_if` | monthly |
| `pols_in_term(t)`, `pols_waived(t)`, `pols_prem(t)` | In-force units inside the premium term (`age(t) < prem_end_age`); of those, the units in a *Pflegegrad* whose `benefit_pct` is positive — the *Beitragsbefreiung* population; and the difference, the units that actually pay | monthly |
| `pols_entry(t, g)`, `pols_grad(t, g)` | Lives entering *Pflegegrad* `g` from the active state during month `t`, and lives graduating out of the *Karenz* ledger into `pols_pg(·, g)` | monthly |
| `pols_death(t)`, `pols_lapse(t)` | Deaths during month `t` from every state; lapses from the active state only, after the insured decrements | monthly |
| `pols_dead_cum(t)`, `pols_lapse_cum(t)` | Cumulative absorbing counts at the start of month `t`; `prem_cum_max_pp(t)` is premiums payable to date on an uninterrupted path, the base of both the *Rückkaufswert* and the *Beitragsrückgewähr* | monthly |
| `tar_pols_act(t)`, `tar_pols_pg(t, g)`, `tar_pols_prem(t)` | The same ledgers on the **first-order** basis, without lapse — the pricing engine's state | monthly |

There is **no account value** and **no paid-up state**, and the *Deckungskapital* — a real object of
this contract — is deliberately **not** a state variable: the library publishes undiscounted cash
flows and leaves the reserve to the layer that consumes them, with the guaranteed *Rückkaufswert*
entering as data (product spec, footnote 21).

---

## Assumption inputs

### The tariff generations

`generation_table.csv` lists the generations of the tariff, each a value of the shared list
`tariff_generation`, with the window of issue years it was sold in (`first_issue_year` to
`last_issue_year`) and its *Rechnungszins* (`rechnungszins`), every row with the provenance
`decision of the owner, 2026-11-27`. The windows follow one another without a gap or an overlap,
and a generation's rate is at or below the *Höchstrechnungszins* of every issue year of its window;
the generations start with the market start of the class, and a tariff runs on until a falling
*Höchstrechnungszins*, a change of law or a change of table forces a new one. The class is taken from 1995, so the first generation, `1994`, holds no issue year before 1995 and keeps its 3,25 % until 2003; DAV 2008 P opens generation `2009`, and the *Pflegegrade* open generation `2017`, the generations before it being of the *Pflegestufen*; the tables and the grades stay with the later rules that give the generations their meaning.

| Generation | Issue years | *Rechnungszins* |
|---|---|---|
| `1994` | 1995–2003 | 3,25 % |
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
own, which need not follow from the year of issue. No cell reads the table or the column
`tariff_generation` yet.

### (a) Contractual / guaranteed elements (cited)

| Input | Value | Basis |
|---|---|---|
| Benefit | A monthly *Pflegerente*, paid in advance, equal to `benefit_pct(g) × rente_mth` for the insured's current *Pflegegrad* `g` | [S4] |
| *Leistungsstaffel* `delib_std` | 0 / 30 / 50 / 75 / 100 % across grades 1 to 5; in generations 1994, 2004, 2007, 2009, 2012, 2013 and 2015, 0 / 40 / 70 / 100 / 100 % (the *Pflegestufen* of 1992 carried over to the grades) | **[std]**, product spec footnote 12; the generation rows: decision of the owner, 2026-11-30 |
| *Leistungsstaffel* `bahr` | 10 / 20 / 30 / 40 / 100 % — the *Pflege-Bahr* grid **as the market writes it, not as the statute fixes it**. § 127 Abs. 2 Nr. 4 SGB XI requires only a *Geldleistung* at every *Pflegegrad*, at least 600 € at grade 5, capped at the SGB XI benefit level; the percentage schedule belongs to the PKV-Verband's *brancheneinheitliche Vertragsmuster* under Abs. 2 Satz 2, which this library has not retrieved | shape **[std]**; [R8] for what the statute fixes |
| Trigger | The statutory *Pflegegrad* of §§ 14, 15 SGB XI, determined by the *Medizinischer Dienst* or by an independent assessor under § 18 Abs. 1, not by the insurer. Wordings commonly **pin** the statutory text to an edition date or copy it into the conditions rather than tracking the live statute | [R2] [R6]; [S1] [S2] [S4]; [REG-R51] |
| Care setting | Irrelevant to the benefit; the same annuity is payable at home and in a *Pflegeheim* | **[std]**, product spec footnote 1 |
| *Beitragsbefreiung* | **Full**, from the first month in which any annuity is payable; revived on exit from the paying grades. The one retrieved wording waives on the same trigger but makes the waiver **permanent** after twelve months' continuous annuity at grade 4 or 5 | [S4]; detail **[std]** |
| Premium form | Level monthly *Beitrag*, guaranteed for the life of the contract, adjustable only on the § 163 VVG route | [R11]; [REG-R27] |
| Premium cessation | On death; on the start of an insured annuity; at `prem_end_age` | [S4] |
| Equivalence principle | The gross premium is struck so that, on the first-order bases at the *Rechnungszins*, the expected present value of premiums equals that of benefits plus expenses | [REG-R8] [REG-R47] |
| *Rechnungszins* | **1,00 %** p.a. — § 2 Abs. 1 DeckRV for new business from 1 January 2025; Abs. 2 keeps the rate used at conclusion for the contract's whole term, so it is a model-point column; every shipped point carries 1,00 % | [R13]; [REG-R14] [REG-R15] |
| *Höchstzillmersatz* | **25 ‰ of the *Summe aller Prämien***, § 4 Abs. 1 DeckRV, cut from 40 ‰ by the LVRG from 1 January 2015; the retrieved wording applies exactly this, at *"2,5 % der … zu zahlenden Beiträge"* | [R13]; [S4]; [REG-R16] [REG-R20] |
| *Rückkaufswert* | The *Deckungskapital* on the premium bases, floored by the value that results from spreading acquisition and distribution costs evenly over the first **five** contract years | [REG-R28] |
| *Stornoabzug* | Admissible only if agreed, quantified and appropriate (§ 169 Abs. 5 VVG); a deduction for unamortised acquisition costs is expressly ineffective. **The one retrieved *Pflegerenten* wording agrees 25 %**, rising to 50 % after a partial withdrawal — see the model-risk note at the end of this file | [R11] [REG-R28]; [S4] |
| Unisex | Sex may not enter the premium for contracts concluded from 21 December 2012 | [REG-R34] |
| *Wartezeit* / *Karenzzeit* | Contractual, both **0** in the base run, and the one retrieved underwritten tariff also has *Wartezeit* **keine**; § 127 Abs. 2 Nr. 6 SGB XI caps a *Pflege-Bahr Wartezeit* at *"höchstens fünf Jahre"* | [R8]; [S5]; base **[std]** |

**What is *not* in this table.** There is still **no cited premium**, no cited charge, no cited
transition rate and no cited *Rückkaufswert* level for this product, so this class is unusually thin
beside `frlib/products/temporaire_deces`, which could tabulate a published rate card. Everything
numeric that is missing here appears in class (c) as **[std]**, and that displacement is the single
most important thing to know about this model. **What changed in the provenance pass of 2026-08-30**
is that three of those gaps now have published comparators rather than nothing at all — the DAV's
first-order bases and prudence loadings for *Pflegegrade*, the GDV's in-force average premium, and
one carrier's *Stornoabzug* — and every one of them is recorded in `sources.md` and **not**
implemented. See "What the retrieved documents say about the shipped model" there.

### (b) Insurer-discretionary current elements

Thinner than on any savings product in delib, and for a structural reason: **a *Pflegerente* is a
life contract, so the insurer's discretion over price is confined to § 163 VVG and to the surplus
rebate** [REG-R27]. There is no bonus rate, no crediting rate and no charge scale to declare.

| Input | Snapshot value | Basis |
|---|---|---|
| *Überschussbeteiligung* in any application form | **None** beyond the rebate of the next row and the risk bonus ("The risk bonus") — no *verzinsliche Ansammlung*, no *Bonus* uplift of the *vereinbarte Rente* other than the risk bonus | mechanic [R11] [R12] [REG-R24]; omission **[std]** (1) |
| The *Bruttobeitrag* / *Zahlbeitrag* spread | **Zero** on every use but `beitragsverrechnung`; under that use the rebate `surplus_rebate_rate` = 0.20 of the *Bruttobeitrag* opens it ("The surplus rebate") | [REG-R27] [REG-R53]; **[std]** (1); owner's decision, 2026-12-08 |
| § 163 VVG re-rating / tariff drift | **Never invoked**; the premium is struck once, at issue, on the bases shipped | [REG-R27]; **[std]** (2) |
| *Nachprüfung* intensity | **Not modelled** as a separate decrement: recovery and downgrade are biometric transitions, not claims-management outcomes | [R6] [S4]; **[std]** (3) |

1. delib publishes gross undiscounted cash flows and demonstrates the *Überschussbeteiligung*
   chassis in `products/kapitallebensversicherung/`; a discretionary *Beitragsverrechnung* would need
   a declared-rate assumption this corpus cannot supply (gap 18), and would make the projected premium
   a discretionary quantity — precisely what the product's proposition says it is not. The
   *Zahlbeitrag* is nevertheless what a customer pays, so a reader comparing this model's premium with
   a market quotation is comparing a *Bruttobeitrag* with a *Zahlbeitrag* and should expect the model
   to sit **above** the quotation. Where the use is `beitragsverrechnung`, the cash flows bill the
   *Zahlbeitrag* by the rule of "The surplus rebate"; the tariff premium stays the *Bruttobeitrag*.
2. § 163 is a management action conditional on emerging experience, not a projected assumption; a
   model that built one in would be asserting that the guarantee it demonstrates does not hold.
3. On a *Berufsunfähigkeitsrente* the insurer runs its own *Nachprüfung* and claims-management
   intensity is a real assumption [REG-R29]. Here the evidence is the statutory determination [R6],
   so re-verification is a documentation exercise and every exit from a paying grade is biometric.
   That is the sharpest modelling difference between `Pflege_DE_S` and `BU_DE_S`.
### (c) Behavioural / experience assumptions (the modeller's view)

**Every input in this class is [std].** No German source publishes an expense loading, a commission
scale, a lapse rate or a surrender-value table for **this product** (research gaps 2, 3, 19, 20).
The proxies below reproduce the *mechanics* the research file establishes; they are **not**
calibrations, and none is a proxy for DAV 2008 P.

**Two statements this section used to make about DAV 2008 P are wrong and are corrected here.** The
table is **not** unpublished: the DAV issues the derivation as a free *Ergebnisbericht* with the
bases in Anhänge 1 to 3, and a companion report that re-derives them **for the *Pflegegrade***
[R15]. And a *Pflegegrad*-shaped basis therefore does exist — the profession built one rather than
mapping the scales, which is what the BGH has since held cannot be done [REG-R36] [REG-R51]. **delib
still redistributes none of it and reproduces no value from it**; that is this library's own choice.
Three things about the published bases matter to anyone replacing the tables below: they are a
***Stufenmodell*** (*"mindestens Pflegegrad g ist erreicht"*), **not** a five-state per-grade chain;
they are transitions from *Pflegestufen* experience rather than *Pflegegrad* observations, the DAV
saying so in terms; and they come with published prudence loadings, which the margins at the end of
this section do not match. **A replacement must preserve four
properties**: (a) incidence by attained age, sex and *grade of entry*, because a stroke or a fracture
enters directly at grade 3 or 4; (b) deterioration dominating recovery above age 75; (c) mortality in
care as a grade-increasing multiple of active mortality; and (d) transition probabilities out of each
state summing, with the stay probability, to one.

**Active-life mortality [std]** — `pflege_aktive_proxy` of the table factory, a Gompertz proxy on the
force (law `gompertz_force`), sex-specific, **not** DAV 2008 T or DAV 2008 P [R16] [REG-R48] [REG-R52]:

    q(pflege_aktive_proxy, sex, x) = 1 - exp(-b_sex * c_sex ** x)    ages 18 to omega_age - 2
    q(pflege_aktive_proxy, sex, omega_age - 1) = 1.0                 the table's closing age

`b_M = 1.47884e-05`, `c_M = 1.11068`, `b_F = 4.7629e-06`, `c_F = 1.119962`, fixed by two anchors
per sex — `q(65) = 1.35 %` and `q(85) = 10.5 %` male, `0.75 %` and `7.0 %` female **[std]**; the best
estimate is the table rate, without a factor. The anchors are what a substitute table must reproduce
for the worked example to close, and the `Data` docstring states them.

**Active-life mortality of the generations on the 1992 bases [std]** — the generations `1994`, `2004`
and `2007` (`tariff_generation`) read `pflege_aktive_1992_proxy` instead of `pflege_aktive_proxy`, in the
best estimate and in the first order alike, through the row `mort_table` of `param_table_keys.csv` for
each generation (`-` for sex and smoker status, age shift 0, factor 1.0; decision of the owner,
2026-11-30). It is the same Gompertz law on the force with the same slopes `c_M` and `c_F` and the same
ages 18 to 109, and its level is raised by the factor of the sex: `b_M = 1.9520688e-05`, that is
1.32 times `b_M` of `pflege_aktive_proxy`, and `b_F = 5.382077e-06`, that is 1.13 times `b_F`, the active
lives of that time being held to the older pension table. The other generations, `2025` included, read
`pflege_aktive_proxy` as before. The table has no anchor of its own: its levels are the factors above.

**In-care mortality of the generations on the 1992 bases [std]** — the same generations read, in each
of the five grades `g`, the table `pflege_pg<g>_1992_proxy` instead of `pflege_pg<g>_proxy`, through the
rows `mort_pg<g>_table` of `param_table_keys.csv` (`-` for sex and smoker status, age shift 0, factor
1.0; decision of the owner, 2026-11-30), in the best estimate and in the first order alike. Each is the
law and the slopes of its grade's table, `q = 1 - exp(-b_sex * c_sex ** x)` with `c_M = 1.11068`,
`c_F = 1.119962`, ages 18 to 109, and `b` at 1.20 times that of `pflege_pg<g>_proxy` for both sexes:
the older basis of 1992 reckoned a shorter duration in care. The values are the grade's `b_M` and `b_F`
times 1.20, as in `core/Core/Data/param_tables.csv`; the table has no anchor of its own. The other
generations, `2025` included, read `pflege_pg<g>_proxy` as before.

**Incidence into care [std]** — the rate at which an active life enters **any** *Pflegegrad*:

    inc_rate(sex, x) = min(I0_sex * exp(g_sex * (x - 65)), inc_cap)

`I0_F = 0.0110`, `g_F = 0.1400`, `I0_M = 0.0085`, `g_M = 0.1380`, `inc_cap = 0.50`. The slope is
anchored to **prevalence roughly doubling every five years of age above 75**, a growth rate of
`ln 2 / 5 = 0.1386`, and the level so that the model's own probability of reaching an insured grade
before death, from the anchor cell's entry age, is of the order of the **45 %** the research file
argues, with a mean age at first insured grade in the low eighties [unverified]. **The anchor is now
measurable and it is softer than 0.1386.** The observed *Pflegequoten* for 2023 rise by factors of
1,80 · 1,88 · 1,74 · 1,49 · 1,18 across the five-year bands from 70–75 to 95+ [R18] — about
`ln 1.8 / 5 = 0.117` over the range where this model earns its claims, and flattening sharply above
90 where the `inc_cap` of 0.50 does not yet bind. **The shipped slope is left where it is** and the
divergence is reported: changing it moves the worked example and the golden tests. The female parameters are the higher pair, which is
the sex differential the whole unisex tension turns on. The cap is a shape device: without it the
exponential exceeds one before age 100.

**The generation factor on the incidence table [std].** `inc_table_factor` multiplies the table rate of
every age and sex: in the best estimate, `inc_rate(t) = inc_table_factor × table rate`, and in the first
order inside `tar_inc_rate(x)`, before the margin `inc_load_first` and the cap `inc_cap`. It is `1.0` in
the tariff type and in every generation without a row of its own, so generations 2017, 2022 and 2025
carry no change. Generations 1994, 2004 and 2007, on the *Rechnungsgrundlagen* of 1992, carry `0.80`;
generations 2009, 2012, 2013 and 2015, on DAV 2008 P by *Pflegestufe*, carry `0.90`. The rows are in
`param_keyed.csv` (`inc_table_factor`, decision of the owner, 2026-11-30). The factor is on the table and
not on the margin, so in those generations the first-order rate is `inc_load_first × inc_table_factor`
times the unisex blend, below the cap.

**The care case and the incidence [std].** The model point's `trigger_def` names the definition of the
care case. The neutral `sgb_pg`, and `sgb_ps`, the care grades and levels of the social code, give the
trigger factor `inc_trigger_factor() = 1.0` and read no item. A care case defined by the activities of
daily living alone (`adl`) multiplies the incidence by `inc_factor_adl` = `0.90`; one where the activities
and the social code both apply, the higher grade counting (`adl_or_sgb`), by `inc_factor_adl_or_sgb` =
`1.10`. Both items are in `param_tariff_type.csv` (decision of the owner, 2026-12-08). The factor is
multiplied into `inc_table_factor()`, so it acts in the best estimate `inc_rate(t)` and in the first order
`tar_inc_rate(x)` alike, before the margin and the cap. An ADL definition recognises other cases than the
social code does, and the Setzung puts its claims below the social code's; the combined definition has
more claims than either procedure alone, the Setzung puts it above 1.0. Any
other value of `trigger_def` is rejected with a `ValueError` that names the column.

**Dementia as its own trigger [std].** Where the model point's `dementia_trigger` is `1`, a physician-certified dementia triggers the benefit by itself, without a care grade, so cases the grade alone does not yet recognise enter the claims. `inc_trigger_factor()` multiplies the factor of the care case by `inc_factor_dementia` = `1.10` (`param_tariff_type.csv`, decision of the owner, 2026-12-08). The factor enters `inc_table_factor()` and so acts in the best estimate `inc_rate(t)` and in the first order `tar_inc_rate(x)` alike; the distribution of the entries over the grades (`inc_share(g)`) stays unchanged. Where `dementia_trigger` is `0`, the neutral value, the item is not read and the factor is unchanged. The dementia rider annuity `dementia_rider_annuity` is not part of this factor.

**The sex of the first-order basis by generation [std].** `mort_tariff_unisex` is the tariff's choice
of its first-order rates, an item of `param_tariff_type.csv` read through `mort_tariff_unisex()`, `1`
in the tariff type. The generations 2013, 2015, 2017, 2022 and 2025 keep `1`: their first-order active
and in-care mortality and their first-order incidence read the unisex blend at `unisex_mix_male = 0.5`.
The generations 1994, 2004, 2007, 2009 and 2012, concluded before the unisex date of 21 December 2012,
carry `0` in `param_keyed.csv` (decision of the owner, 2026-11-30): there the first-order rates read
the table of the insured's own sex, `tar_mort_rate_blend(x, g)` at `sex()` and `tar_inc_rate(x)` at
`sex()`, the margin `mort_actv_load_first`, `mort_care_load_first` and `inc_load_first` and the
`inc_table_factor` with its cap standing as before. The best estimate reads the own sex in every
generation and is unchanged.

**The in-care basis [std]**, five rows of `care_table.csv`, and the most consequential table here:

| *Pflegegrad* | `entry_share` | `det_rate` (to `g+1`, annual) | `rec_rate` (to `g-1`/aktiv, annual) | force multiple of its table |
|---|---|---|---|---|
| 1 | 0.20 | 0.28 | 0.10 | 1.5 |
| 2 | 0.38 | 0.24 | 0.06 | 2.5 |
| 3 | 0.24 | 0.20 | 0.04 | 3.5 |
| 4 | 0.13 | 0.16 | 0.02 | 6.0 |
| 5 | 0.05 | 0.00 | 0.01 | 9.0 |

`entry_share` sums to 1.00 and is deliberately **not** the stock distribution, which the Destatis
table for end-2023 puts at **13,8 / 40,4 / 29,6 / 11,8 / 4,3 %** [R18] — not the 9 / 44 / 27 / 14 /
6 % this file previously quoted. Entrants skew lower than the stock because deterioration moves
people up over a spell, and using the stock as the entry mix is pitfall 17; the corrected stock,
with 54,2 % rather than 53 % in the two lowest grades, does not disturb that argument. **What no
source supplies is the entry mix itself, or the time spent at each grade** — Assekurata states in
terms that no information exists on how long people remain in each *Pflegegrad*, the grades dating
only from 2017 [S14] — so `entry_share` stays **[std]**. A grade's table `pflege_pg<g>_proxy` is the
active table with `b` times the multiple, so it is a multiple on the **force** — the research file's most
load-bearing biometric statement — the mortality of a *Pflegebedürftiger* is **of the order of two to
three times an active life's at grade 2 and five to ten times at grade 5** [unverified]. Recovery is
further damped with age, `rec_rate(g, x) = rec_rate_g * exp(-recov_age_decay * max(0, x - recov_age_ref))`
with `recov_age_ref = 75` and `recov_age_decay = 0.10` **[std]**, which is what makes deterioration
dominate recovery above 75 — property (b) of a replacement table.

Three consequences follow, all three pitfalls. **The annuity in payment is short**, of the order of
three to five years, not the fifteen to twenty of a healthy-life pension at the same age — and this
is now checkable: the *BARMER-Pflegereport 2024*, via [S14], puts mean duration of
*Pflegebedürftigkeit* at about **five years** where care begins after 60, **4,0 for men and 5,7 for
women**, against about **25 months** mean stay in a *Pflegeheim*. The model's implied spell sits at
the low end of that for women — so pricing
it on DAV 2004 R would be prudent in exactly the wrong direction [R16] [REG-R49]. **Grade and
mortality are correlated**, so the highest-paying state is the shortest-lived. And **a deferred
period bites harder than its length suggests**, because a material share of new claimants die inside
it.

**Lapse [std]**, from the **active** state only, and zero once the premium term has ended:

| Policy year | 1 | 2 | 3 | 4 | 5 | 6–10 | 11–20 | 21–40 |
|---|---|---|---|---|---|---|---|---|
| `lapse_rate` | 6.0 % | 5.0 % | 4.0 % | 3.5 % | 3.0 % | 2.5 % | 2.0 % | 1.5 % |

Year 40's rate applies to every later year. **No lapse rate for this product at any duration was
established** (gap 20); the shape is a modeller's construction, argued from *Zillmerung* — the
*Rückkaufswert* is near zero for the first years, so an early lapse is expensive to the policyholder
and the profile is flatter than a savings product's, and a paid-up contract has no premium-driven
exit at all. The monthly rate is `1 - (1 - lapse_rate(t)) ** (1/12)`.

**The guaranteed *Rückkaufswert* [std]**, as a fraction of premiums paid to date by
*Versicherungsjahr* `y(t) = t // 12 + 1` — the scale-free form, and the form a German contract
states [REG-R28]:

| Policy year | 1 | 2 | 3 | 4 | 5 | 10 | 15 | 20 | 25 | 30 | 40 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `rkw_prem_ratio` | 0.00 | 0.00 | 0.05 | 0.12 | 0.20 | 0.42 | 0.50 | 0.56 | 0.60 | 0.64 | 0.70 |

with intermediate years interpolated in the shipped file and year 40's ratio applying thereafter.
Year `k`'s ratio applies **throughout** policy year `k`, `t = 12(k − 1) … 12k − 1`: it is the
current *Versicherungsjahr*, not the completed one, so a surrender at `t = 24` — two completed
years — already takes year 3's 0.05.
The shape encodes two cited facts: the 25 ‰ *Zillmerung* allowance [REG-R16], which is why the first
two years are zero, and the § 169 Abs. 3 five-year spread **floor** [REG-R28], which is why it turns
positive in year three. It never approaches 1.00, the contract having consumed risk premium
throughout.

**Expenses [std]**, all five levels placeholders, the structure cited:

| Item | Value | Unit | Rationale |
|---|---|---|---|
| `load_acq_bsum_once` | 0.025 | fraction of *Beitragssumme* (25 ‰), at `t = 0` | Set **exactly at** the § 4 DeckRV *Höchstzillmersatz* [REG-R16], so the ceiling binds visibly. The generations 1994, 2004, 2007, 2009, 2012 and 2013 (conclusions up to 2014) carry 0.040 (40 ‰, the ceiling before 1 January 2015) in `param_keyed.csv`, read through `param_basis` in the equivalence and the expenses; the reserve stays without costs |
| `acq_single_prem_rate` | 0.030 | fraction of the *Einmalbeitrag*, `t = 0`, `prem_form = single` only | The one-off *Abschlusskosten* of a single premium, 3,0 % of the *Einmalbeitrag*, in every generation; read by `alpha_rate()` in place of `load_acq_bsum_once` where `prem_form` is `single`, in the premium equivalence and the acquisition expense; the reserve stays without costs. **[std]**, a Setzung; no charge level for a single premium was established |
| `load_admin_prem_inst` | 0.030 | fraction of each premium collected | Placeholder; absorbs the *Ratenzahlungszuschlag* the model does not charge separately |
| `load_admin_pp_mth` | 2.00 | EUR per policy in force per month, `t = 0` prices | Placeholder, a plausible fraction of a mass-market monthly premium |
| `load_claim_pp_inst` | 1.50 | EUR per annuity payment made | Set **low** — the trigger is determined by a third party [R6], so claims cost is well below a *Berufsunfähigkeitsrente*'s [REG-R29] |
| `expense_infl` | 0.02 | annual | The house-wide cost inflation, an item of the core file `param_core.csv` (acceptance of 2026-11-09; was 0.015); over a 65-year projection it is a factor of about 3.6 on the per-policy line |

The *Beitragssumme* the acquisition charge is struck on is
`premium_mth_pp() * 12 * (min(prem_end_age, beitragssumme_cap_age) - issue_age)` with
`beitragssumme_cap_age = 85` **[std]**, and for the single-premium form the *Einmalbeitrag* itself. A
lifelong-premium contract has no finite *Beitragssumme* without a convention; the cap is that
convention, and it is a parameter, not a citation.

For the single-premium form the rate is not `load_acq_bsum_once` but `acq_single_prem_rate`
(3,0 %), so the acquisition charge is `0.030 × P_single` at `t = 0`, in the expenses and in the
premium equivalence alike (`alpha_rate("prem")` is read by `premium_mth_pp()` and by
`check_prem_equiv_resid(t)`). The reserve stays without costs in both forms.

**The first-order margins [std].** German practice runs two parallel bases over one contract:
*erster Ordnung* — prudent, statutorily required [REG-R8], fixing the *Bruttobeitrag* — and *zweiter
Ordnung*, the best estimate the projection runs on, with the *Sicherheitszuschlag* the wedge whose
**direction forks by risk** [REG-R47]. For care, prudence means higher incidence, faster
deterioration, slower recovery, longer duration in care and lower active mortality, because a life
that survives is a life that can claim:

| Margin | Value | Applied to | Direction |
|---|---|---|---|
| `inc_load_first` | 1.25 | `inc_rate` | more claims |
| `det_load_first` | 1.15 | `det_rate` | faster progression to the higher-paying grades |
| `recov_load_first` | 0.80 | `rec_rate` | fewer recoveries, so longer spells |
| `mort_care_load_first` | 0.85 | in-care mortality | longer annuities |
| `mort_actv_load_first` | 0.90 | active mortality | more lives survive to claim |

All five are **[std]** and the responsible actuary's judgment sets them in practice [REG-R11]
[REG-R56]. **This file used to add that no German source gives a *Sicherheitszuschlag* level for a
*Pflegetafel*. The DAV does** [R15] [REG-R8], by minimum *Pflegegrad*: a *Gesamtzuschlag* on
incidence of **24,5 / 21,4 / 20,5 / 24,0 / 31,2 %**, a *Gesamtabschlag* on *Invalidensterblichkeit*
of **28,5 / 24,2 / 24,2 / 24,3 / 25,7 %**, and **13,6 %** on *Aktivensterblichkeit*. Against those,
`inc_load_first` 1.25 sits inside the published range and `mort_actv_load_first` 0.90 is close to 0.864; but
`mort_care_load_first` 0.85 is **materially less prudent** than the published 0.715–0.758, and
`det_load_first` and `recov_load_first` have no published counterpart because the *Stufenmodell* has no
per-grade transitions. **Nothing here was changed**: these are pricing bases, and moving one moves
the worked example and the golden tests. The **first-order basis carries no lapse at all**, which is both
German practice and what keeps the model acyclic. Pricing blends the sexes at
`unisex_mix_male = 0.50` **[std]** while the projection uses the point's own sex; "pricing unisex on
a 50 / 50 mix while writing 60 / 40" is model risk 7 [REG-R34]. The generations 1994, 2004, 2007, 2009
and 2012, concluded before the unisex date, price on the insured's own sex (`mort_tariff_unisex` 0).

## Cash flow components and recursions

### Notation (defined once, used throughout)

| Symbol | Meaning |
|---|---|
| `t`, `x(t)`, `y(t)`, `g` | policy month, 0-based, `t = d0 … n − 1` with `d0 = duration_m_init` and `n = proj_len` the number of projected months; attained age `issue_age + t // 12`; policy year `t // 12 + 1`; *Pflegegrad* `1 … 5` |
| `π_g` | `benefit_pct(g)`, the *Leistungsstaffel* percentage |
| `R` | `rente_mth`, the *vereinbarte Pflegerente* at *Pflegegrad* 5 |
| `P` | `premium_mth_pp()`, the level monthly gross *Beitrag* per policy |
| `m` | `prem_cycle()` — 1, 3, 6, 12, `12 // instalments()` from `prem_freq_table.csv`; the *Einmalbeitrag* is `prem_form = single` |
| `μ_A(t)`, `μ_g(t)`, `ι(t)` | force of active-life mortality at `x(t)`; force of mortality in *Pflegegrad* `g`, `−ln(1 − q_g)` of the grade's table, the grade's multiple × `μ_A(t)` below the closing age; force of incidence into care, **0** while `t < wartezeit_m` |
| `s_g` | `entry_share(g)`, the distribution of the grade first entered |
| `δ_g(t)`, `ρ_g(t)`, `w(t)` | forces of deterioration `g → g+1` and recovery `g → g-1` (from PG1, to active); and the monthly lapse probability from the active state, `lapse_rate_mth`, **0** outside the premium term |
| `ℓ_A(t)`, `W_{g,z}(t)`, `ℓ_g(t)` | `pols_act(t)`, `pols_karenz(t, g, z)`, `pols_pg(t, g)` |
| `E_g(t)` | `esc_pg(t, g)`, the escalation-weighted counterpart of `ℓ_g` |
| `d`, `K` | `annuity_esc_rate`, the annual escalation of the annuity in payment; `karenz_m` |
| `i` | `rechnungszins`; `v = (1 + i) ** (-1/12)`, used **only** in the pricing engine |
| `α`, `β`, `γ`, `c`, `f` | `load_acq_bsum_once`, `load_admin_prem_inst`, `load_admin_pp_mth`, `load_claim_pp_inst`, `expense_infl` |

Forces are per annum; `R`, `P` and every cash-flow component are EUR.

### Rates, forces and the monthly step

Every shipped rate is **annual**, and every transition inside a month is computed from **forces held
constant over the month**, the competing transitions sharing one survival probability in proportion
to their forces. Writing `q` for an annual rate, the force is `μ = -ln(1 - q)`; with forces
`μ_1 … μ_k` out of a state,

    p_stay = exp(-(μ_1 + … + μ_k) / 12)        p_j = (μ_j / Σ_k μ_k) * (1 - p_stay)

so `p_stay + Σ_j p_j = 1` exactly, by construction. This is the standard constant-force,
proportional-allocation convention, and **declaring it is not optional**: adding monthly rates
instead, or applying `q/12`, gives different answers wherever the forces are large — which on this
product is exactly where the money is. Pitfalls 7 and 8 test it. From the active state, with `μ_A`
and `ι`, and from *Pflegegrad* `g`, with `μ_g`, `δ_g`, `ρ_g` (`δ_5 = 0`; `ρ_1` leads to the active
state):

    p_act_stay(t)  = exp(-(μ_A + ι) / 12)      p_pg_stay(t, g)   = exp(-(μ_g + δ_g + ρ_g) / 12)
    p_act_death(t) = (μ_A / (μ_A + ι)) * (1 - p_act_stay(t))
    p_act_care(t)  = (ι   / (μ_A + ι)) * (1 - p_act_stay(t))
    p_pg_death(t, g)  = (μ_g / S) * (1 - p_pg_stay(t, g))
    p_pg_worse(t, g)  = (δ_g / S) * (1 - p_pg_stay(t, g))
    p_pg_better(t, g) = (ρ_g / S) * (1 - p_pg_stay(t, g)),        S = μ_g + δ_g + ρ_g

Both sets are published as cells, and `check_states()` rests on their summation to one.
### The in-force recursions

**Active state.** Entrants leave, deaths leave, reactivations arrive, and the survivors of all three
are exposed to lapse — **lapse acting after the insured decrements**, the same ordering frlib's term
model uses and stated because the alternatives give different answers:

    pols_entry(t, g) = ℓ_A(t) * p_act_care(t) * s_g
    pols_reactiv(t)  = [ ℓ_1(t) + Σ_z W_{1,z}(t) ] * p_pg_better(t, 1)
    pols_lapse(t)    = [ ℓ_A(t) * p_act_stay(t) + pols_reactiv(t) ] * w(t)
    ℓ_A(t+1)         = [ ℓ_A(t) * p_act_stay(t) + pols_reactiv(t) ] * (1 - w(t))

**The *Karenz* ledger**, present only when `K > 0`. Entrants join at `z = 1` and advance one month at
a time, subject to the same transitions as a served life; the clock is **discarded** on reactivation,
because the *Karenzzeit* runs from onset and a recovered life who later relapses starts a new onset:

    W_{g,1}(t+1)    = pols_entry(t, g)
    W_{g,z+1}(t+1)  = Σ_h W_{h,z}(t) * p_karenz(t, h → g),      1 ≤ z < K
    pols_grad(t, g) = Σ_h W_{h,K}(t) * p_karenz(t, h → g)

where `p_karenz(t, h → g)` is `p_pg_stay` for `h = g`, `p_pg_worse` for `g = h + 1`, `p_pg_better`
for `g = h - 1`, and zero otherwise. When `K = 0` the ledger is empty and
`pols_grad(t, g) = pols_entry(t, g)` — the degenerate case the base run runs in.

**The paying ledger**, with the `g = 1` recovery term flowing to the active state instead and the
`g = 5` deterioration term absent:

    ℓ_g(t+1) = ℓ_g(t) * p_pg_stay(t, g) + ℓ_{g-1}(t) * p_pg_worse(t, g-1)
             + ℓ_{g+1}(t) * p_pg_better(t, g+1) + pols_grad(t, g)

**The escalation ledger** is the same population weighted by each life's own escalation factor since
its annuity began: the identical recursion with one extra factor, entrants joining at weight 1.

    E_g(t+1) = (1 + d) ** (1/12) * [ E_g(t) * p_pg_stay(t, g) + E_{g-1}(t) * p_pg_worse(t, g-1)
                                   + E_{g+1}(t) * p_pg_better(t, g+1) ] + pols_grad(t, g)

When `d = 0` this is the `ℓ_g` recursion exactly, so `E_g ≡ ℓ_g` in the base run — an invariant
`check_esc_ledger()` asserts. Carrying escalation as a **value ledger** rather than a
duration-since-onset cohort dimension is what keeps the model O(n) instead of O(n²); the price is
that it reports only the aggregate escalation, which is all the cash flow needs.

**Deaths, and the closure.**

    pols_death(t)       = ℓ_A(t) * p_act_death(t)
                        + Σ_g [ ℓ_g(t) + Σ_z W_{g,z}(t) ] * p_pg_death(t, g)
    pols_dead_cum(t+1)  = pols_dead_cum(t) + pols_death(t)
    pols_lapse_cum(t+1) = pols_lapse_cum(t) + pols_lapse(t)

    pols_if(t) + pols_dead_cum(t) + pols_lapse_cum(t) = pols_if_init()     for every t

The last line is `check_states()`. Because every death table is 1 in the final year of age, the
identity closes at `t = n` — one past the last projected month — with `pols_if = 0`, so the
decrements sum to `pols_if_init()` exactly
— a closure a reader can check with a calculator on the worked example.
### Premium, waiver and the premium-paying population

    pols_in_term(t) = pols_if(t)                      if x(t) < prem_end_age else 0
    pols_waived(t)  = Σ_{g : waiver_flag(g)} ℓ_g(t)  restricted to the in-term population
    pols_prem(t)    = pols_in_term(t) - pols_waived(t)

    waiver_flag(g)  = (g >= waiver_from_grade)       if waiver_from_grade > 0
                    = (π_g > 0)                      if waiver_from_grade = 0 (neutral)

The model point's column `waiver_from_grade` (int, 0 to 5) sets the grade from which the premium is
waived when that grade is agreed apart from the *Leistungsstaffel*: a contract may pay its annuity from
grade 2 and waive the premium only from grade 3. Neutral `0` keeps the one trigger of the annuity, as
above; any other value is read by `waiver_flag(g)` alone, and the value outside 0 to 5 raises a
`ValueError` naming the column. Nothing else changes with it: `check_waiver` and `pols_prem` read the
same `waiver_flag`, and the reserve's paying grades read it too, so the split still closes.

Three consequences follow directly from the *Leistungsstaffel*, and each is a test. A life in a
*Karenz* ledger **pays**, because no annuity is yet payable and the waiver runs with the annuity. A
life at *Pflegegrad* 1 on the `delib_std` grid **pays**, because `π_1 = 0`; on the `bahr` grid,
where `π_1 = 0.10`, the same life is **waived**. And a life that is downgraded out of the paying
grades **starts paying again**, so `pols_prem` is not monotone.

The instalment is charged only on due months:

    prem_due(t)             = (m > 0) and (t % m == 0) and (x(t) < prem_end_age)
    prem_charged_inst_pp(t) = P * m           if prem_due(t) else 0
    prem_inst_pp(t)         = prem_charged_inst_pp(t) * (1 − surplus_rebate_rate)
                              if surplus_use = beitragsverrechnung, else prem_charged_inst_pp(t)
    premiums(t)             = prem_inst_pp(t) * pols_prem(t)

The rebate is the one place the paid instalment differs from the charged one; see "The surplus rebate".

For the *Einmalbeitrag* (`m = 0`), `prem_charged_inst_pp(0) = P_single` and zero thereafter. A waiver that
begins between two due dates therefore takes effect **at the next due date**, which is the German
convention for a *Beitragsbefreiung* on a fractionated contract and is stated because the
alternative — refunding the unearned instalment — is a different and equally arguable rule the model
does not implement.

`prem_cum_max_pp(t)` is the premium payable to date on an uninterrupted path, `P` times the number
of premium-months elapsed inside the term (for the single-premium form, `P_single` from `t = 0`).
It is a **deterministic** quantity, not a ledger, and it is what both the *Rückkaufswert* and the
*Beitragsrückgewähr* are struck on.

### Benefits

    claims(t, "ANNUITY") = R * Σ_g π_g * E_g(t)
    claims(t, "LAPSE")   = rkw_pp(t) * pols_lapse(t)
    claims(t, "DEATH")   = brg_pp(t) * pols_death(t)
    claims(t)            = claims(t, "ANNUITY") + claims(t, "LAPSE") + claims(t, "DEATH")

with

    rkw_pp(t) = rkw_prem_ratio(min(y(t), Y)) * prem_cum_max_pp(t) * (1 - stornoabzug_rate)
    brg_pp(t) = prem_cum_max_pp(t)   if beitragsrueckgewaehr else 0.0

Note what `claims(t, "ANNUITY")` is weighted on: `E_g(t)`, the escalation ledger, **not** `ℓ_g(t)` —
identical in the base run, not identical with the dynamic on, and using `ℓ_g` would silently drop the
escalation. Note also that the *Karenz* ledger contributes nothing: a life inside its deferred period
is in care, counted in `pols_if`, pays its premium and receives no annuity.

**The *Beitragsrückgewähr* implemented here is the gross form** — return of premiums payable to date,
with **no** offset for annuity already paid. The market's more common form nets the annuity off
[S4]; the model does not, because the netting is floored at zero **per life** and the
ledgers are aggregates, so netting at the aggregate level would let a life that received a large
annuity subsidise one that received none. The consequence — the option overstates the death benefit
relative to the market-standard form — is stated rather than hidden, and pitfall 11 asserts it.

### Expenses and net cash flow

    inflation_factor(t)    = (1 + f) ** (t / 12)
    zillmer_amount()       = α * beitragssumme()
    stamm(t)               = 1 on the Stammscheibe of the contract (is_stamm_slice()), 0 on every other slice
    expenses(t)            = zillmer_amount() * 1{t = 0}
                           + γ * inflation_factor(t) * pols_if(t) * stamm(t)
                           + β * premiums(t)
    claim_expenses(t)      = c * inflation_factor(t) * Σ_{g : π_g > 0} ℓ_g(t)
    net_cf(t)              = premiums(t) + prem_deferred_cf(t) - claims(t) - expenses(t) - claim_expenses(t)
    liability_cf(t)        = -net_cf(t)

`prem_deferred_cf(t)`, the back payment of a deferral, is zero on every shipped point; "The deferred premium" gives it.

The acquisition charge falls at `t = 0` only, so **an in-force model point never incurs it** — its
frame opens at `t = duration_m_init > 0`. That is correct (the cost was incurred before the
valuation date) and it is worth knowing before comparing an in-force point's first row with a
new-business point's.

`claim_expenses` is per **annuity payment made**, so it is weighted on the paying grades only (`π_g > 0`,
not `waiver_flag(g)`) and a *Pflegegrad* 1 life on the `delib_std` grid generates none. This holds
whatever `waiver_from_grade` says: a grade that is waived but pays nothing carries no annuity payment
and no claims cost, and a grade that pays and is not yet waived carries the cost of its payment. It is published as its own `result_cf()`
column because it is a per-event cost rather than a per-policy one.

**The per-policy administration expense falls once per contract, on the *Stammscheibe*.** The
`γ` term is a cost the insurer incurs per contract and not per euro of premium, so a slice that is
not the *Stammscheibe* of its contract (`slice_kind` other than `stamm`: a *Dynamik*, a *Zuzahlung*,
a *Nachversicherung* or any other slice) bears none of it: the `stamm_factor()` of that slice is 0,
and the cell multiplies the term by it. On a point with `slice_kind` = `stamm`, which is every contract
of one slice, the factor is 1 and nothing changes. The `β` term (premium-related administration), the
zillmered acquisition charge and `claim_expenses` stay on every slice. The per-policy administration
charge inside the tariff premium (`epv_admin()`) and the check of the premium equivalence stay per slice. The shipped schema point of the second slice
(`dynamik`) therefore carries no per-policy administration expense, and its `expenses` fall
accordingly; that is the rule and not a change of the point.

### The pricing engine — `premium_mth_pp()`

Where `premium_mth > 0` on the model point, that is the premium and the engine is not consulted.
Where it is `0.0`, `P` is struck by equivalence on the **first-order** bases: every rate multiplied
by its margin, blended 50 / 50 across the sexes where `mort_tariff_unisex` is 1 (the generations from 2013),
and read on the insured's own sex where it is 0 (the generations 1994 to 2012), **no lapse**, discounted at `v = (1+i)^(-1/12)`.
The `tar_*` ledgers obey exactly the recursions above with `w ≡ 0` and the margined forces. Define,
over `t = 0 … n − 1` on the tariff ledgers:

    A  = Σ_t v**t * R * Σ_g π_g * tar_esc_pg(t, g)                  EPV of the annuity
    U  = Σ_{t : prem_due(t)} v**t * m * tar_pols_prem(t)         EPV of premium in units of P
    G  = Σ_t v**t * γ * inflation_factor(t) * tar_pols_if(t)        EPV of per-policy admin
    C  = Σ_t v**t * c * inflation_factor(t) * Σ_{g:π_g>0} tar_pols_pg(t, g)
    D1 = Σ_t v**t * (premium-months elapsed at t) * tar_pols_death(t)    (0 unless BRG)
    a1 = α * 12 * (min(prem_end_age, beitragssumme_cap_age) - issue_age)

Everything on the benefit side that scales with `P` — the *Beitragsrückgewähr* and the *Zillmerung*
allowance — is linear in `P`, so `P * U = A + P * D1 + P * a1 + β * P * U + G + C` solves in closed
form:

    P = (A + G + C) / [ U * (1 - β) - D1 - a1 ]
    premium_mth_pp()    = rating_factor * P
    prem_net_level_pp() = A / U            the net level premium, benefits only

The denominator must be above 0: where `U * (1 - β) - D1 - a1` is 0 or negative no premium closes
the equivalence, a negative premium is not a premium, and the cell raises a `ValueError` beginning
`no equivalence premium` (reachable only with a *Beitragsrückgewähr*, a long *Beitragszahlungsdauer*
and a low *Rechnungszins*, or with the *Einmalbeitrag* at a low one). No threshold is set for a
denominator just above 0.

For the *Einmalbeitrag*, `U = 1` and the same expression gives the *Einmalbeitrag* directly. The
*Risikozuschlag* multiplies the **gross** premium, never the benefit.

`check_prem_equiv_resid(t)` publishes the per-month discounted imbalance
`v**t * [premium_pp_tar(t) * tar_pols_prem(t) - benefit_tar(t) - expense_tar(t)]`, whose sum over `t`
is zero when the equivalence holds; `check_prem_equiv()` is that sum against a tolerance scaled by
`P * U`. It is not a tautology: both sides are assembled from the ledgers rather than from the
closed form, so substituting a best-estimate rate into one leg, or dropping the *Zillmerung* term,
makes it fail.
### `result_cf()`

`result_cf()` returns a `DataFrame` indexed by `t` (`df.index.name == "t"`), contiguous from
`duration_m_init()` to `proj_len() - 1`, in this column order — eleven cash-flow and exposure columns
and then `liability_cf`:

| # | Column | Meaning |
|---|---|---|
| 1 | `pols_if` | In force at the **start** of month `t`; first value equals `pols_if_init()` exactly |
| 2 | `pols_act` | Of which active |
| 3 | `pols_care` | Of which in care — the *Karenz* and paying ledgers together |
| 4 | `pols_prem` | Of which actually paying a *Beitrag* |
| 5 | `premiums` | *Beitrag* income, in advance |
| 6 | `claims_annuity` | *Pflegerente* paid, in advance |
| 7 | `claims_lapse` | *Rückkaufswert* paid on surrender, at month end |
| 8 | `claims_death` | *Beitragsrückgewähr* paid on death, at month end; structurally 0 in the base run |
| 9 | `expenses` | Acquisition, per-policy administration and premium-related administration |
| 10 | `claim_expenses` | Per-annuity-payment claims cost |
| 11 | `net_cf` | `premiums + prem_deferred_cf - claims_annuity - claims_lapse - claims_death - expenses - claim_expenses` |
| 12 | `liability_cf` | The same stream outgo-positive, `-net_cf(t)` exactly. Published as a column because the conventions suite verifies the sign convention in the frame rather than in prose |

**The result columns of the schema build.** Behind the columns above, `result_cf()` carries eleven further columns, in this order: `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `claims_annuity_bonus`, `claims_lump_sum`, `res_claim`, `pols_paid_up`, `prem_waived`, `res_active` and `prem_deferred_cf`, the last of them the back payment of a deferral ("The deferred premium"). They are the result columns the schema of the result tables gives this product class (`docs/vorbau.md`); `res_tariff`, `zzr`, `res_claim` and `res_active` hold the reserve ("The reserve" below), and **every other one is zero in every month**: no formula computes them yet. None of them enters `claims`, `net_cf`, `liability_cf` or a `check_*` identity, and a sum over the frame's months adds zero for each. `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `claims_annuity_bonus`, `claims_lump_sum`, `res_claim` and `pols_paid_up` are cells of the core, which holds the result quantities several product classes carry (`docs/core.md`, "The outputs and checks"); `prem_waived` and `res_active` are cells of this tariff alone, and the schema gives their names only; the description below is set right against the catalogue of the class the schema cites (`docs/vorbau.md`, "What stays open"). `res_tariff`, `zzr`, `res_claim`, `pols_paid_up` and `res_active` are balances or counts and not flows; how an annual view takes them is settled by the commit that first computes one. The columns the frame had before keep their names and their order.

| Column | The quantity it is to hold; zero until a formula computes it |
|---|---|
| `res_tariff` | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | The *Zinszusatzreserve* at month t |
| `claims_partial` | The withdrawals of month t |
| `claims_rider` | The benefits of the riders (*Zusatzbausteine*) in month t |
| `claims_annuity_bonus` | The annuity or benefit paid from surplus in month t |
| `claims_lump_sum` | The one-off benefits of month t: a capital benefit, an immediate aid |
| `res_claim` | The *Deckungsrückstellung* of the benefits in payment at month t |
| `pols_paid_up` | The count of paid-up contracts at month t |
| `prem_waived` | The premiums waived in month t, a memo item |
| `res_active` | The reserve of the active lives at month t, with `res_claim` the split of `res_tariff` |
| `prem_deferred_cf` | The back payment of the deferred premiums collected in month t, `deferral_repaid_pp(t) × pols_prem(t)`; zero where no deferral stands ("The deferred premium"), income in `net_cf` |

A second frame, `result_states()`, publishes the ledgers and rates a reader needs to follow the
projection: `pols_pg1` … `pols_pg5`, `pols_karenz`, `pols_entry`, `pols_grad`, `pols_reactiv`,
`pols_death`, `pols_lapse`, `mort_rate`, `mort_rate_care_pg5`, `inc_rate`, `lapse_rate` and
`prem_charged_inst_pp`. It is not part of the house contract and carries no `check_*`.

### The published identities

`check_*()` takes no argument and returns a **`bool`** over all `t`; the per-`t` residual is
`check_*_resid(t)`. Six identities are published, and the conventions suite calls every one of them
on every model point.

| Check | Identity |
|---|---|
| **`check_net_cf`** (delib ruling 1) | `net_cf(t) = premiums(t) + prem_deferred_cf(t) - claims(t, "ANNUITY") - claims(t, "LAPSE") - claims(t, "DEATH") - expenses(t) - claim_expenses(t)` — `net_cf` rebuilt from the statement's own published parts, so the headline number is reconciled in code and not only in prose; to `roll_fwd_tol()` times `max(pols_if_init() × max(rente_mth(), 1), 1)` |
| `check_pols_roll_fwd` | `pols_if(t+1) = pols_if(t) - pols_death(t) - pols_lapse(t)`: lives leave the in-force population only by death or surrender, and every *Pflegegrad* transition is internal |
| `check_states` | `pols_act(t) + Σ_{g,z} pols_karenz(t,g,z) + Σ_g pols_pg(t,g) + pols_dead_cum(t) + pols_lapse_cum(t) = pols_if_init()`: the ledgers plus the absorbed partition the initial cohort at every `t` |
| `check_waiver` | `pols_prem(t) + pols_waived(t) = pols_in_term(t)`: the *Beitragsbefreiung* splits the in-term population and neither loses nor creates a policy |
| `check_esc_ledger` | `esc_pg(t,g) ≥ pols_pg(t,g)` for every `t, g` when `annuity_esc_rate ≥ 0`, with **equality** when it is zero |
| `check_prem_equiv` | `Σ_t check_prem_equiv_resid(t) ≈ 0`: the gross premium closes the first-order equivalence, assembled from the tariff ledgers rather than from the closed form |

`check_net_cf` is mandatory across the library; the other five are this product's own. All six use
`check_tol` from the core file `param_core.csv`.

---

## Processing order

Inside month `t`, in this order. Nothing here is optional: several of the pitfalls below are simply
this list executed in a different sequence.

1. **Set the clocks.** `x(t) = issue_age + t // 12`; `y(t) = t // 12 + 1`. At
   `t = duration_m_init()` seed the ledgers from `claim_status` and `pols_if_init()` instead of rolling
   them in — an active point seeds `pols_act`, a point in claim seeds `pols_pg(·, g)` at its grade
   with the *Karenz* already served.
2. **Classify the in-force.** `pols_in_term(t)`, then `pols_waived(t)` from the paying grades, then
   `pols_prem(t)` as the difference. The *Karenz* ledger is in-term and unwaived.
3. **Collect the *Beitrag*, in advance.** If `prem_due(t)`, `premiums(t) = P × m × pols_prem(t)`;
   otherwise zero. Accumulate `prem_cum_max_pp(t)`.
4. **Pay the *Pflegerente*, in advance**, on the **escalation** ledger:
   `claims(t, "ANNUITY") = R × Σ_g π_g × esc_pg(t, g)`. The *Karenz* ledger receives nothing.
5. **Charge start-of-month expenses.** `zillmer_amount()` at `t = 0` only; per-policy administration
   on `pols_if(t)`, inflated; premium-related administration on the premium just collected; and
   `claim_expenses(t)` on the annuity payments just made.
6. **Look up the month's forces at `x(t)`.** `μ_A`, and `ι` — **zero while `t < wartezeit_m`**;
   `μ_g`, the force of the grade's table; `δ_g`; `ρ_g`, damped above `recov_age_ref`. Then `w(t)`, zero outside
   the premium term.
7. **Apply the transitions over the month**, constant forces, proportional allocation. From the
   active state: death, entry into care split by `entry_share`, or stay. From each grade, in both
   the *Karenz* and the paying ledger: death, deterioration, recovery, or stay.
8. **Advance the *Karenz* clock** by one month and graduate the `z = K` cohort into `pols_pg`.
9. **Apply lapse**, to the survivors of the active state **after** the insured decrements and after
   the reactivation inflow. `pols_lapse(t)` is the result; nothing in care lapses.
10. **Pay the end-of-month benefits.** `claims(t, "LAPSE") = rkw_pp(t) × pols_lapse(t)`, and
    `claims(t, "DEATH") = brg_pp(t) × pols_death(t)` where the option is on.
11. **Roll the escalation ledger**: escalate the surviving weights by `(1 + d)^(1/12)`, then add the
    graduating entrants at weight 1.
12. **Post the ledgers to `t + 1`** and form
    `net_cf(t) = premiums + prem_deferred_cf - claims_annuity - claims_lapse - claims_death - expenses - claim_expenses`.

The projection ends at `t = proj_len() - 1`. There is **no maturity, no survival benefit and no tail
state**: the contract runs for life, and the closure identity is carried by the decrements.
## Known modeling pitfalls

The specific ways an implementation of *this* product looks right and is wrong. Each is a test in
`tests/test_pflegerentenversicherung_de.py`.

1. **Applying an average benefit percentage to an average survival curve.** Grade and mortality are
   correlated: *Pflegegrad* 5 pays most and is lived in shortest. Assert `claims(t, "ANNUITY")`
   equals `R × Σ_g π_g × esc_pg(t, g)`, and that replacing it by `π̄ × R × pols_care(t)`, with `π̄`
   the **entry-mix** mean percentage 0.3815, understates the projected annuity total by 30 % on the
   anchor cell — 9,248.24 € against 13,200.11 €. The trap is that the substitution is *exact* at
   `t = 1`, where the stock is still the entry mix; the error opens as deterioration moves the stock
   up the schedule to a stock-weighted mean of 0.544519. Substituting the **stock**-weighted mean
   instead reproduces the total by construction and tests nothing.
2. **Pricing the annuity in payment on an annuity table.** DAV 2004 R is prudent about people living
   *longer* [REG-R49]; this annuity is paid to a heavily impaired population. Assert
   `mort_rate_care(t, g) ≥ mort_rate(t)` for every `g` and `t`, strictly increasing in `g`, and that
   the **force** multiple `mort_force_care(t, g) / mort_force(t)` is the grade's, 9.0 at grade 5, to a
   relative 1e-5 (the tables' items) at every age below the limiting one. On forces, not on rates: the *rate*
   ratio at grade 5 falls from 8.97 at age 45 to 6.85 at 85, 4.31 at 95 and 1.00 at the limiting age,
   because a rate saturates and a force does not. That compression is the scale, not the basis.
3. **Treating "in claim" as one state exited only by death.** There are three exits. Assert
   `Σ_t pols_reactiv(t) > 0`, that recovery moves lives down the grades, and that suppressing
   recovery and downgrade raises the projected annuity total.
4. **Insuring *Pflegegrad* 1 by accident.** On `delib_std`, `π_1 = 0`. Assert `claims(t, "ANNUITY")`
   is invariant to `pols_pg(t, 1)` and that a grade-1 life is counted in `pols_prem`, not
   `pols_waived`.
5. **Waiving the premium at the wrong grade.** Assert `pols_waived` excludes grade 1 on `delib_std`
   (point 1) and includes it on `bahr` (point 5), with `check_waiver()` closing on both.
6. **Forgetting that the premium revives on a *Herabstufung*.** Assert the *flow* rather than the
   stock: `Σ_t pols_pg(t,2) × p_pg_better(t,2) > 0` on `delib_std`, lives leaving the insured grades
   and starting to pay again; `pols_prem(t) ≥ pols_act(t)` at every `t`, strictly wherever
   `pols_pg(t,1) > 0`, because an uninsured-grade life and a *Karenz* life both pay; and
   `check_waiver()` closing throughout. The **stock** `pols_prem(t)` is nevertheless monotone
   decreasing on every shipped model point — attrition dominates the revival flow by three orders of
   magnitude — so a test asserting non-monotonicity would be asserting a coincidence, not the
   mechanic.
7. **Adding monthly transition probabilities instead of allocating one survival.** Assert
   `p_pg_stay + p_pg_death + p_pg_worse + p_pg_better == 1` to 1e-12 for every `t` and `g`, and the
   same for the three active-state probabilities.
8. **Dividing an annual rate by twelve.** Assert, on the published diagnostic `mort_rate_mth` of the force-based step (the plain twelfth at every age, the limiting one included), `mort_rate_mth(t) == 1 - (1 - mort_rate(t))**(1/12)`
   and the same form for lapse; that the monthly rate is strictly **below** the annual one wherever
   that is positive, which is the house convention; and that `q/12` is strictly below
   `1 - (1 - q)^(1/12)`, so **dividing by twelve understates the monthly decrement**. The direction
   is worth stating because it is the opposite of the intuition: twelve monthly rates *added*
   overshoot the annual rate (`12 x 0.00006499 = 0.00077984` against `q_A(45) = 0.00077956`), while
   twelve of them *compounded* reproduce it exactly. An earlier draft of these notes asserted the
   overshoot the wrong way round; the model contradicted it and the model is right.
9. **Treating the *Karenzzeit* as a benefit gate on the aggregate.** It is a deferral clock per
   onset. On point 7 assert `Σ_t Σ_g pols_grad(t,g) < Σ_t Σ_g pols_entry(t,g)` strictly, the
   shortfall equalling deaths and recoveries recorded inside the *Karenz* ledger.
10. **Escalating the annuity at general-population duration.** With `d = 0.02` on point 8 the
    projected annuity total rises from 13,200.11 € to 15,101.44 €, **+14,4 %**, and the equivalence
    premium by **+12,2 %**. Assert both, and `esc_pg == pols_pg` exactly on point 1. An earlier draft
    of these notes predicted "less than 5 %" from a four-year spell; the model contradicts it and the
    model is right on the shipped basis, because the escalation compounds over elapsed time in
    **care** — *Pflegegrad* 1 months included, where nothing is paid — and because deterioration puts
    the largest benefit percentages at the end of a spell, where the escalation factor is largest.
    `ln(1.144) / ln(1.02) = 6,8` years of payment-weighted elapsed duration against a mean spell in an
    insured grade of 5,5 years. The comparison that survives is the weaker one: 14,4 % is below the
    18 % the same escalation buys on a healthy-life annuity of seventeen-year duration, but not far
    below it, and a *Leistungsdynamik* on this basis is not cheap.
11. **Netting the annuity off a *Beitragsrückgewähr* at the aggregate level.** The floor at zero is
    per life; the model pays the **gross** form. Assert
    `claims(t, "DEATH") == prem_cum_max_pp(t) × pols_death(t)` on point 9 and `== 0.0` on point 1.
12. **Paying a surrender value out of the paying state.** Assert `pols_lapse(t) ≤ pols_act(t)`,
    `claims(t, "LAPSE") == 0` wherever `pols_act(t) == 0`, and `lapse_rate(t) == 0` once
    `x(t) ≥ prem_end_age` (point 4).
13. **Charging the *Zillmerung* on the wrong base.** The 25 ‰ ceiling is a per-mille of the
    *Beitragssumme*, not of the annual premium [REG-R16]. Assert
    `zillmer_amount() == 0.025 × premium_mth_pp() × 12 × (min(prem_end_age, 85) - issue_age)`,
    charged at `t = 0` only, so an in-force point never incurs it.
14. **Striking the equivalence premium on the projection basis.** Assert `check_prem_equiv()` is
    `True`, that `premium_mth_pp()` is invariant to every value in `lapse_table.csv`, and that
    `tar_inc_rate(x)` exceeds the **unisex-blended** best-estimate incidence
    `0.5 i_M(x) + 0.5 i_F(x)` by exactly `inc_load_first × inc_table_factor` at every age below the `inc_cap`
    in a generation whose `mort_tariff_unisex` is 1 (the factor is 1 in a generation without a row of its own);
    in a generation whose `mort_tariff_unisex` is 0 it exceeds the best-estimate incidence of the insured's own sex
    by the same factor. Against the
    anchor cell's own *female* incidence the ratio is 1.128 at age 45 and 1.089 at 85, not 1.25:
    the blend and the margin are two separate operations and only the second is prudence.
15. **Pricing on the model point's own sex.** Assert points 1 and 2 — female and male, identical
    otherwise — have **equal** `premium_mth_pp()` and **unequal** projected annuity totals, the
    female point's being larger [REG-R34].
16. **Collecting a premium in a month that is not a due date.** Assert `premiums(t) == 0` at every
    non-due `t` on points 3, 4 and 5, and `prem_charged_inst_pp(t) == premium_mth_pp() × prem_cycle()` at
    every due `t`.
17. **Using the *Pflegegrad* stock distribution as the entry mix.** The stock is
    13,8 / 40,4 / 29,6 / 11,8 / 4,3 % at end-2023 [R18]; entrants are not. Assert `Σ_g entry_share(g) == 1.0` and that the
    model's own stock share at grades 4 and 5 over the whole projection **exceeds** `entry_share`.

Two further errors are worth naming because they are the ones a *user* will make. **Reading a
payment-frequency difference as a price difference**: the model folds the *Ratenzahlungszuschlag*
into the administration assumption, so annual mode prices slightly *below* monthly, the opposite
sign to a real tariff. And **treating `proj_len()` as the last projected index**: it is the number
of projected months, the frame's exclusive end, so the last index is `proj_len() - 1`; and because
the frame starts at `duration_m_init()`, an in-force point publishes `proj_len() - duration_m_init()`
rows, not `proj_len()`.

---

## Policyholder behaviour modelling

Every dynamic formula here is a **[std]** reference construction; **no German calibration evidence
for any of them exists in this corpus** (research gap 20).

- **Base lapse [std].** The duration table in class (c), from the active state only, zero after the
  premium term ends. The argument for the shape, not its level, is *Zillmerung*: the *Rückkaufswert*
  is near zero for the first years [REG-R16] [REG-R28], so an early lapse is expensive to the
  policyholder and the profile is flatter than a savings product's.
- **No lapse from a paying grade [std].** A claimant with a waived premium has no premium to default
  on and a live annuity to forfeit. A *Pflegegrad* 1 life on `delib_std` does still pay and could in
  principle lapse; the population is small and the model does not model it.
- **Premium-shock lapse [std], optional, off.** The *Beitrag* is level and guaranteed, so the
  affordability shock frlib's `temporaire_deces` models has no counterpart here. What could replace
  it is a *Zahlbeitrag* shock — a withdrawal of the surplus rebate raises the amount actually called
  without invoking § 163 [REG-R27] [REG-R53] — and the model carries a rebate only under the use
  `beitragsverrechnung` ("The surplus rebate"), on which the module is still not built, so the module is
  empty and is named only so that a user who adds a further rebate knows what to add with it.
- **Selective lapsation [std], optional, off.** Lapsers are healthier, so persisters' incidence
  should be loaded: `inc_rate_eff(t) = inc_rate(t) × [1 + λ × max(0, w_cum(t) - w_ref)]` with
  `w_ref = 0.30`, `λ = 0.25` and base run `λ = 0`. The effect is **smaller** here than on a term
  cover, because cumulative lapse is largely complete decades before the risk period.
- **Not modelled at all, each for a stated reason.** *Beitragsfreistellung* take-up — no split
  between the three German exits exists in the corpus [REG-R28]. *Beitragsdynamik* acceptance — a
  behaviourally driven second premium path with no evidence behind it. *Höherstufung* application
  behaviour — the insured applies and the state re-assesses [R6], so grade change is biometric here
  rather than elective. And anti-selection at purchase, which underwriting removes [S4] and which
  decays long before the claims arrive.

---

## Worked example

**Configuration.** Model point 1, the anchor cell, in full: `point_id = 1`;
`policy_id = "PFL-000001"`; `sex = F`; `issue_age = 45`; `duration_m_init = 0`;
`claim_status = none`; `rente_mth = 1,000.00` EUR per month, the *vereinbarte Pflegerente* at
*Pflegegrad* 5; `benefit_scale_id = delib_std`, so the *Leistungsstaffel* is
0 / 30 / 50 / 75 / 100 % across grades 1 to 5; `prem_end_age = 110`, equal to `omega_age`, so the
*Beitrag* is payable for life; `prem_freq = monthly`, so `prem_cycle = 1` and a *Beitrag* is
due in every month of the term; `premium_mth = 0.00`, the sentinel that makes the model strike the
*Beitrag* by equivalence; `rating_factor = 1.00`, standard rates; `wartezeit_m = 0`;
`karenz_m = 0`; `annuity_esc_rate = 0.00`; `beitragsrueckgewaehr = False`;
`stornoabzug_rate = 0.00`; `pols_if_init = 1.0`. Hence `proj_len() = 12 × (110 − 45) = 780`, the
frame runs from `t = 0` to `t = proj_len() − 1 = 779`, and the projection covers attained ages 45 to 109 — 780
monthly rows, of which the table below shows a representative selection together with the
full-precision totals.

**Assumptions, each tagged.** *Rechnungszins* `i = 1.00 %` p.a., used **only** in the pricing
engine [REG-R14] [REG-R15]. Active-life mortality, `pflege_aktive_proxy`,
`q(F, x) = 1 − exp(−4.7629e−06 × 1.119962^x)` **[std]**, anchored at
`q(65) = 0.75 %` and `q(85) = 7.0 %`, with `q(F, 109) = 1.0` at the table's closing age
**[std]**. Incidence `inc_rate(F, x) = min(0.0110 × exp(0.1400 × (x − 65)), 0.50)` **[std]**, times the generation's `inc_table_factor` (1, 0.80 or 0.90),
anchored on prevalence doubling every five years of age above 75 — an anchor the retrieved
*Pflegequoten* put nearer a factor of 1,8 over 70–90 [R18], reported and not changed. Entry mix
0.20 / 0.38 / 0.24 / 0.13 / 0.05 across grades 1 to 5 **[std]**. Deterioration
0.28 / 0.24 / 0.20 / 0.16 / 0.00 and recovery 0.10 / 0.06 / 0.04 / 0.02 / 0.01 a year **[std]**, the
recovery rates damped by `exp(−0.10 × max(0, x − 75))` **[std]**. In-care mortality the tables
`pflege_pg1_proxy` … `pflege_pg5_proxy`, 1.5 / 2.5 / 3.5 / 6.0 / 9.0 times the active force **[std]**; for the generations 1994, 2004 and 2007 the grade tables `pflege_pg<g>_1992_proxy`, the same force with `b` at 1.20 times **[std]**, decision of the owner, 2026-11-30. Lapse from the active state
6.0 / 5.0 / 4.0 / 3.5 / 3.0 % in policy years 1 to 5, 2.5 % in years 6–10, 2.0 % in 11–20 and 1.5 %
from year 21 **[std]**, converted by `1 − (1 − q)^(1/12)`. *Rückkaufswert*
0.00 / 0.00 / 0.05 / 0.12 / 0.20 of premiums paid in policy years 1 to 5, rising to 0.42 by year 10
and 0.70 by year 40 **[std]**, with `stornoabzug_rate = 0`. Expenses **[std]**: acquisition
`25 ‰ × Beitragssumme` at `t = 0`, the *Beitragssumme* being `P × 12 × (85 − 45) = 480 P`;
administration 3.0 % of each *Beitrag* collected plus 2.00 € per policy in force per month;
claim expense 1.50 € per annuity payment; expense inflation 2.0 % a year. First-order margins
**[std]**: incidence × 1.25 (and × the generation's `inc_table_factor`, 1 where it has no row), deterioration × 1.15, recovery × 0.80, in-care mortality × 0.85 on the
blend of the grade's table, active mortality × 0.90, and **no lapse** in the tariff basis. Pricing blended 50 / 50 male / female
**[std]** [REG-R34] in the generations from 2013 (the generations 1994 to 2012 price on their own sex); the projection runs on the female basis. No *Wartezeit*, no *Karenzzeit*, no
*Leistungsdynamik*, no *Beitragsrückgewähr*, no *Überschussbeteiligung* and no behaviour modules.

The band the research file argues for this configuration is **about 50,00 € to 100,00 € a month**
**[std]** (product spec, footnote 9). It is derived arithmetic, not a market observation: a model
premium well outside it indicates an error in the bases, and one inside it is not thereby
validated. The table below prints the model's own equivalence premium; the text under it says which
end of the band it lands at and why.

### The model's own output

Every figure is transcribed from `Projection[1].result_cf()`, money to the cent and policy counts to
six decimals. The frame has **780 rows**, `t = 0 … 779`; fourteen are shown. `claims_death` is a
column of the frame, is **structurally zero at every `t`** here (`beitragsrueckgewaehr = False`), and
is omitted rather than printed as 780 zeros. The equivalence premium is
**`premium_mth_pp() = 64.766836` € a month**.

| `t` | `x(t)` | `pols_if` | `pols_care` | `pols_prem` | `premiums` | `claims_annuity` | `claims_lapse` | `expenses` | `claim_expenses` | `net_cf` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 45 | 1.000000 | 0.000000 | 1.000000 | 64.77 | 0.00 | 0.00 | 781.15 | 0.00 | -716.38 |
| 1 | 45 | 0.994793 | 0.000056 | 0.994748 | 64.43 | 0.02 | 0.00 | 3.93 | 0.00 | 60.48 |
| 2 | 45 | 0.989613 | 0.000111 | 0.989523 | 64.09 | 0.04 | 0.00 | 3.91 | 0.00 | 60.14 |
| 12 | 46 | 0.939288 | 0.000644 | 0.938758 | 60.80 | 0.26 | 0.00 | 3.74 | 0.00 | 56.80 |
| 60 | 50 | 0.798781 | 0.003771 | 0.795452 | 51.52 | 1.86 | 1.61 | 3.31 | 0.01 | 44.73 |
| 120 | 55 | 0.698284 | 0.009864 | 0.689306 | 44.64 | 5.52 | 3.96 | 3.04 | 0.02 | 32.11 |
| 240 | 65 | 0.547048 | 0.035456 | 0.514343 | 33.31 | 21.39 | 5.70 | 2.63 | 0.07 | 3.52 |
| 360 | 75 | 0.391509 | 0.080375 | 0.318167 | 20.61 | 45.97 | 5.88 | 2.04 | 0.20 | -33.48 |
| 420 | 80 | 0.276904 | 0.092056 | 0.193720 | 12.55 | 49.35 | 4.24 | 1.48 | 0.25 | -42.78 |
| 480 | 85 | 0.143383 | 0.073044 | 0.078218 | 5.07 | 36.02 | 1.89 | 0.79 | 0.22 | -33.84 |
| 540 | 90 | 0.039295 | 0.028934 | 0.013981 | 0.91 | 12.90 | 0.30 | 0.22 | 0.09 | -12.61 |
| 600 | 95 | 0.003283 | 0.003060 | 0.000696 | 0.05 | 1.20 | 0.01 | 0.02 | 0.01 | -1.20 |
| 660 | 100 | 0.000055 | 0.000053 | 0.000015 | 0.00 | 0.02 | 0.00 | 0.00 | 0.00 | -0.02 |
| 779 | 109 | 0.000000 | 0.000000 | 0.000000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Total** | | **268.956131** | **24.241784** | **247.014740** | **15,998.36** | **13,200.11** | **2,211.12** | **2,018.45** | **61.74** | **-1,493.07** |

**The Total row is summed over all 780 rows at full precision and then rounded**, not summed from the
rounded cells, and here the two visibly differ: summing the rounded cells gives premiums 15,998.38,
`claims_annuity` 13,200.02, `claims_lapse` 2,211.06, expenses 2,018.42, `claim_expenses` 61.65 and
`net_cf` -1,493.10 — the last of these 0,03 € away. The gap is not noise that cancels. **107 of the
780 `claims_annuity` cells are positive amounts below half a cent**, and every one of them rounds
down to 0.00, so the error accumulates in one direction; `claim_expenses` does the same, its 1,50 €
per payment falling on a paying population of the order of 1e-5 for the first two decades.

### Three independent checks

**Check 1 — the equivalence premium, from the four actuarial values.** The premium is not read off a
rate card; it is the solution of the first-order equivalence, and the values that determine it are
published as cells: `tariff_benefit_pv() = A = 17,855.667691`, `tariff_annuity() = U = 313.500495`,
`epv_admin() = G = 980.954843`, `epv_claim_expense() = C = 81.477536`, with `β = load_admin_prem_inst =
0.030` and the *Zillmerung* allowance `a1 = 0.025 × 12 × (85 − 45) = 12.000000` in units of `P`:

    P = (17,855.667691 + 980.954843 + 81.477536) / (313.500495 x 0.970 - 12.000000)
      = 18,918.100069 / 292.095480  =  64.766836

which is `premium_mth_pp()` to the sixth decimal. Two by-products are worth reading. `U` is
**26,13 years'** worth of discounted premium, against the "of the order of 27 years' worth" the
research file argues from the other direction. And `prem_net_level_pp() = A / U = 56.955788`, so the
whole expense loading is `64.766836 / 56.955788 = 1.137142` — **13,71 %** over the net level premium,
of which the *Zillmerung* allowance alone is 2,56 € a month: strike `a1` out of the denominator and
the premium falls to `18,918.100069 / 304.095480 = 62.211`.

**Check 2 — the first month's decrements, from the annual rates.** Nothing here needs the model. Read
two annual rates at age 45 female, the table's and the incidence CSV's, convert them to forces, allocate one month's exits
between them in proportion, and apply the lapse rate afterwards:

    q_A(45) = 0.00077956    mu_A = -ln(1 - q_A) = 0.00077986
    i(45)   = 0.00066891    iota = -ln(1 - i)   = 0.00066913      mu_A + iota = 0.00144900

    p_act_stay(0)  = exp(-0.00144900 / 12)                        = 0.99987926
    p_act_death(0) = (0.00077986 / 0.00144900) x (1 - 0.99987926) = 0.00006498
    p_act_care(0)  = (0.00066913 / 0.00144900) x (1 - 0.99987926) = 0.00005576
                                                            sum   = 1.00000000 exactly

    w(0) = 1 - (1 - 0.06)^(1/12) = 0.00514301
    pols_act(1)   = 0.99987926 x (1 - 0.00514301) = 0.99473687
    pols_lapse(0) = 0.99987926 x 0.00514301       = 0.00514239
    pols_death(0) = 0.00006498     pols_care(1) = 0.00005576   (entrants, no Karenzzeit to serve)
    pols_if(1)    = 0.99473687 + 0.00005576       = 0.99479262

against the table's `pols_if(1) = 0.994793`, and the roll-forward closes on the same three numbers:
`1.00000000 - 0.00006498 - 0.00514239 = 0.99479262`. Note where the lapse falls — on the survivors of
**both** insured decrements, not on the opening cohort. Applying it to the opening cohort instead
would put `pols_lapse(0)` at 0.00514301, 6,2e-7 of a policy adrift in the first month and materially
more once the decrements are large. Both orderings are internally consistent and both close
`check_pols_roll_fwd()`, which is exactly why the processing order has to be **declared** rather than
inferred from a check.

**Check 3 — the first annuity payment, grade by grade.** The month-0 entrants split across the grades
by `inc_share`, and with `karenz_m = 0` they graduate in the same month, so
`pols_pg(1, g) = esc_pg(1, g) = pols_entry(0, g)`:

| `g` | `inc_share(g)` | `pols_pg(1, g)` | `benefit_pct(g)` | contribution |
|---:|---:|---:|---:|---:|
| 1 | 0.20 | 0.0000111516 | 0.00 | 0.00000000 |
| 2 | 0.38 | 0.0000211880 | 0.30 | 0.00635640 |
| 3 | 0.24 | 0.0000133819 | 0.50 | 0.00669095 |
| 4 | 0.13 | 0.0000072485 | 0.75 | 0.00543638 |
| 5 | 0.05 | 0.0000027879 | 1.00 | 0.00278789 |
| | 1.00 | 0.0000557578 | | **0.02127162** |

`1,000.00 × 0.00002127162 = 0.0212716` €, the table's `claims_annuity(1) = 0.02`. This is also the
arithmetic of pitfall 1. The entry-mix mean percentage is `0.38 × 0.30 + 0.24 × 0.50 + 0.13 × 0.75 +
0.05 × 1.00 = 0.3815`, and applying it to `pols_care(1)` reproduces the annuity **exactly**, because
at `t = 1` the stock *is* the entry mix. It does not stay that way: over the projection the stock
share by grade is 9.49 / 24.25 / 27.64 / 21.04 / 17.57 % against an entry share of
20 / 38 / 24 / 13 / 5 %, and the stock-weighted mean percentage is 0.544519. Applying the entry-mix
mean to `Σ_t pols_care(t) = 24.241784` gives 9,248.24 € against 13,200.11 € — a **30 % understatement
of the whole benefit**, produced by an error no total in the frame would reveal.

**The closure identity.** Read one month past the last projected row, at `t = proj_len() = 780`:
`pols_dead_cum(780) = 0.493968059987` and
`pols_lapse_cum(780) = 0.506031940013` sum to **1.000000000000** with `pols_if(780) = 2.0e-22`: the
decrements account for the entire policy, exactly, because every death table is 1.0 at age 109.
The cash flow statement closes the same way at every `t` — at `t = 0`,
`64.766836 − 781.145038 = −716.378202`, with `expenses(0) = 777.202033 + 2.000000 + 1.943005`, the
allowance `0.025 × 31,088.081301`, the month's per-policy administration and 3,0 % of the *Beitrag*
just collected. The largest `check_net_cf_resid(t)` anywhere in the frame is 1.4e-14, and
`check_prem_equiv()` closes to 5.2e-11.

### Reading the result

**The premium lands at 64,77 € a month, in the lower half of the argued 50,00–100,00 € band** [std].
Three things put it there. The entry mix is weighted to the two lowest grades, which pay 0 % and
30 %, so the stock-weighted average benefit is 54,5 % of the *vereinbarte Rente*. The model's own
mean spell in an **insured** grade is 5,5 years, at the top of the three-to-five the research file
argues. And the expense loading is 13,71 %, modest because the claims cost is per payment and low.

**The sign pattern is the product's whole economic story.** Month 0 is -716,38 €, almost all of it the
25 ‰ *Zillmerung* allowance charged in one go. From `t = 1` the contract runs positive — the level
*Beitrag* is far above the risk premium — and the monthly margin decays from 60,48 € to 3,52 € by age
65. **`net_cf` turns negative for good at `t = 253`, attained age 66**, where the incidence curve
overtakes the level premium and, in the layer this model does not compute, where the *Deckungskapital*
peaks. Annuity outgo peaks at 49,82 € in month 407 (age 78) and the population in care at 0.092120 in
month 417 (age 79); the last three decades are run-off. Undiscounted the contract collects
15,998.36 € and pays 17,491.44 € of benefit and expense, for -1,493.07 € — not a loss but the
consequence of publishing an **undiscounted** stream whose income falls thirty years before its outgo.

### A second scenario: the male twin, model point 2

Model point 2 is model point 1 with `sex = M` and nothing else changed — the model's own statement of
the unisex tension: **the two cells are priced identically and project differently.**

| `t` | `x(t)` | `pols_if` | `pols_care` | `pols_prem` | `premiums` | `claims_annuity` | `claims_lapse` | `expenses` | `claim_expenses` | `net_cf` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 45 | 1.000000 | 0.000000 | 1.000000 | 64.77 | 0.00 | 0.00 | 781.15 | 0.00 | -716.38 |
| 1 | 45 | 0.994719 | 0.000045 | 0.994683 | 64.42 | 0.02 | 0.00 | 3.93 | 0.00 | 60.48 |
| 12 | 46 | 0.938452 | 0.000517 | 0.938027 | 60.75 | 0.21 | 0.00 | 3.74 | 0.00 | 56.81 |
| 120 | 55 | 0.688060 | 0.007570 | 0.681181 | 44.12 | 4.20 | 3.91 | 3.00 | 0.01 | 33.00 |
| 240 | 65 | 0.517213 | 0.024372 | 0.494872 | 32.05 | 14.23 | 5.49 | 2.50 | 0.05 | 9.78 |
| 360 | 75 | 0.332372 | 0.045899 | 0.291187 | 18.86 | 24.19 | 5.41 | 1.77 | 0.11 | -12.63 |
| 420 | 80 | 0.214158 | 0.047250 | 0.172470 | 11.17 | 22.80 | 3.83 | 1.19 | 0.13 | -16.78 |
| 480 | 85 | 0.098388 | 0.033682 | 0.069319 | 4.49 | 14.73 | 1.74 | 0.57 | 0.10 | -12.65 |
| 540 | 90 | 0.023361 | 0.012108 | 0.013274 | 0.86 | 4.73 | 0.33 | 0.14 | 0.04 | -4.38 |
| 600 | 95 | 0.001538 | 0.001188 | 0.000612 | 0.04 | 0.40 | 0.01 | 0.01 | 0.00 | -0.38 |
| **Total** | | **251.397804** | **13.561865** | **239.326567** | **15,500.42** | **6,936.34** | **2,104.76** | **1,939.22** | **32.92** | **4,487.18** |

`premium_mth_pp()` is **64.766836** on both cells, to every decimal, because the pricing engine reads
the unisex blend and never `sex()`. The projections are not close: the male cell's `claims_annuity`
total is **6,936.34 €, 52,5 % of the female cell's**, and its `net_cf` total is **+4,487.18 €** against
**-1,493.07 €**. That 5,980.25 € gap is the cross-subsidy the unisex rule requires, priced on a
50 / 50 mix; a book written 60 / 40 female against this price carries a tenth of it — about 598 € of
undiscounted net cash flow per policy — unfunded. Two drivers pull in opposite directions and
incidence wins: male active mortality is higher at every age (`q(M, 45) = 0.0016637` against
`q(F, 45) = 0.0007796`; `q(M, 85) = 0.1049833` against `0.0699052`), so fewer men survive to claim,
and male incidence is lower (`i(M, 85) = 0.1342987` against `i(F, 85) = 0.1808911`), so fewer of the
survivors claim.

### The switchable variants beside the anchor

All four cells run on the same tables and differ only in the model point. Totals over the whole frame,
summed at full precision and then rounded:

| | 1 — anchor | 2 — male twin | 5 — `bahr` grid | 8 — *Leistungsdynamik* |
|---|---:|---:|---:|---:|
| Configuration | F 45, `delib_std` | M 45, `delib_std` | F 50, `bahr`, annual | F 45, `d = 0.02` |
| `premium_mth_pp()` | 64.766836 | 64.766836 | 55.966495 | 72.652506 |
| `proj_len()` | 780 | 780 | 720 | 780 |
| `premiums` | 15,998.36 | 15,500.42 | 12,404.97 | 17,946.24 |
| `claims_annuity` | 13,200.11 | 6,936.34 | 10,110.36 | 15,101.44 |
| `claims_lapse` | 2,211.12 | 2,104.76 | 1,495.97 | 2,480.34 |
| `expenses` | 2,018.45 | 1,939.22 | 1,615.59 | 2,171.52 |
| `claim_expenses` | 61.74 | 32.92 | 66.20 | 61.74 |
| `net_cf` | -1,493.07 | 4,487.18 | -883.16 | -1,868.81 |

**The `bahr` grid is not simply a cheaper contract.** Point 5 enters five years later, so its premium
is not comparable with the anchor's; the *shape* is. On 10 / 20 / 30 / 40 / 100 % the middle steps are
roughly two thirds of `delib_std`'s while grade 1 is insured for the first time, and the second effect
surfaces where a reader would not look for it: `claim_expenses` is **higher** on point 5 (66.20 €)
than on the anchor (61.74 €) despite a frame sixty months shorter, because a grade-1 life now
generates an annuity payment and so a per-payment cost — about a tenth of the care-months that
`delib_std` charges nothing for — and because point 5 sits five years closer to the claim ages. The
same life is also **waived** on `bahr` and **pays** on `delib_std`.

**The *Leistungsdynamik* costs more than the draft of these notes predicted**, and pitfall 10 has been
rewritten to the model's number: +14,4 % on the annuity total and +12,2 % on the premium, not the
"less than 5 %" a four-year spell suggests. `esc_pg == pols_pg` exactly on the anchor at all 780 × 5
combinations — `check_esc_ledger()` asserts it — and diverges on point 8: at `t = 480`,
`esc_pg(480, 3) = 0.024913` against `pols_pg(480, 3) = 0.022576`, a factor of 1.1035 which is exactly
the average escalation the lives then in grade 3 have accrued.

**What the model and test stages changed in these notes.** Six things, listed so the diff is not
silent. The worked example above replaced a placeholder. Model point 9 acquired a premium-paying term
to age 65, for the reason given under *The model points*. Pitfalls 1, 2, 6, 10 and 14
carried numeric predictions the model contradicts and were rewritten to what the model actually
produces — respectively the entry-mix rather than the stock-weighted mean percentage, the force
rather than the rate multiple, the revival *flow* rather than a non-monotone stock, +14,4 % rather
than "less than 5 %", and the unisex-blended rather than the sex-specific incidence. **Pitfall 8
asserted an inequality in the wrong direction** — that twelve times the monthly rate is below the
annual rate — and was rewritten when the test module put it to the model: twelve monthly rates
*added* overshoot, and it is `q/12` that falls short. The count of sub-cent `claims_annuity` cells
above was 108 in the draft and is **107** in the frame. `liability_cf` was added to the
`result_cf()` column list as column 12, because the conventions suite verifies the sign convention in
the frame. And two paragraphs duplicated in the draft — the *Currency, sign and rounding* bullet and
steps 11 and 12 of the processing order — were reduced to one each. **Nothing in the shipped tables
was changed to make a prediction come true.**

---

## Valuation and reserve pointers

This library projects gross best-estimate-style liability cash flows, undiscounted, on a declared
grid. The valuation layers consume them and are cited, not reproduced.

- **The *Deckungsrückstellung*.** § 341f HGB requires it prospectively on the tariff bases
  [R12] [REG-R54]; the DeckRV fixes the *Höchstrechnungszins* those bases may use — 1,00 % for new
  business from 1 January 2025, and whatever rate the cohort was written on, for the whole term
  [REG-R14] [REG-R15] — and caps the *Zillmersatz* at 25 ‰ of the *Beitragssumme* [REG-R16]. Here
  the reserve rises for roughly thirty-five years, peaks where the incidence curve crosses the level
  premium, and runs off: an ageing reserve in economic function and a *Deckungsrückstellung* in law.
  The model computes it on the first-order bases without costs ("The reserve" below), and the
  *Rückkaufswert* enters as contractual data rather than as a derived reserve — which is what keeps `check_prem_equiv_resid(t)` a closure residual rather
  than a reserve in disguise.
- **The *Zinszusatzreserve*.** An HGB reserve with no counterpart elsewhere in this repository,
  driven by the ten-year *Referenzzins* of § 5 Abs. 3 DeckRV under the *Korridormethode* [REG-R17].
  A long-dated, interest-sensitive contract is exactly what attracts it. Computed on the core's single
  *Referenzzins* for fifteen years ("The reserve" below), not under the *Korridormethode*.
- **The § 169 VVG floor.** A model carrying a zillmerised reserve applies **two** rules separately —
  what the DeckRV lets the insurer reserve, and what § 169 makes it pay with acquisition costs spread
  over at least five years — the tighter binding [REG-R16] [REG-R28]. `surrender_table.csv` encodes
  the *result* of both. Whether a pure-risk *Pflegerente* is inside § 169 at all is open (gap 9).
- **Solvency II best estimate.** Probability-weighted future cash flows discounted at the relevant
  risk-free term structure, plus a risk margin [REG-R1] [REG-R2] [REG-R6], reaching German life
  business through the VAG rather than directly: `BEL = Σ_t v(t) × liability_cf(t)`. **No
  cost-of-capital rate, contract-boundary rule or standard-formula shock in this library was read
  from a retrieved instrument.**
- **The contract boundary, easier here than on a *Pflegetagegeld*.** The premium is level and
  guaranteed, adjustable only on the narrow § 163 route [REG-R27], so the insurer has no unilateral
  right to reprice the individual contract — the usual trigger for a boundary at the next repricing
  date. The whole projected stream is therefore inside the boundary on the natural reading; a
  *Pflegetagegeld* under § 203 VVG is the opposite case [R14] — MB/EPV § 8b recalculates every
  premium in an observation unit on a breach [S2]. The boundary point itself is still [unverified];
  no Solvency II instrument was retrieved for this product.
- **Surplus, IFRS 17 and professional standards.** The *Risikoergebnis* — the release of the
  first-order margins as experience emerges — is the dominant surplus source here [REG-R47],
  distributed under the MindZV and the RfBV [REG-R10] [REG-R18] [REG-R19]; the model produces the
  best-estimate leg and the `tar_*` engine the first-order leg, and neither becomes a declared rate.
  IFRS 17 fulfilment cash flows plus a CSM [REG-R55] are fed by the same engine, with grouping, CSM
  and risk adjustment out of scope. The DAV's *Fachgrundsätze* bind the responsible actuary who
  signs the bases [REG-R11] [REG-R56].

---

## Key sensitivities and model risks

In rough order of leverage for a German *Pflegerente* block.

1. **Duration in care — the in-care mortality multiples.** The direct multiplier on the liability and
   still the weakest-evidenced quantity in the model (gap 19); the research file's own arithmetic
   shows a mean spell moving from four years to five changing the premium by about a quarter. The
   shipped multiples are **[std]** order-of-magnitude reasoning, and they carry the product. **The
   overall spell is now sourced** — about five years where care begins after 60, 4,0 for men and 5,7
   for women [S14] — which puts the model's implied three-to-five years at the low end for women and
   makes this sensitivity, if anything, sharper. **The per-grade sojourn times are not sourced and
   apparently cannot be**, the *Pflegegrade* dating only from 2017.
2. **Incidence level and slope.** The slope is anchored to prevalence doubling every five years above
   75 and compounds over sixty-five years, so it is the more dangerous of the two: ±0.01 on `g` moves
   incidence at 90 by about a third. **The anchor is now measured and is softer than assumed**: the
   observed five-year prevalence ratios are 1,80 · 1,88 · 1,74 · 1,49 · 1,18 from 70–75 upward,
   about `ln 1.8 / 5 = 0.117` against the shipped 0.1386 [R18]. Shipped unchanged, reported here.
3. **The *Pflegegrad* definitional break.** DAV 2008 P was built on the *Pflegestufen*, the BGH has
   held that no inference runs from a *Pflegegrad* back to a *Pflegestufe* [REG-R36] [REG-R51], and
   the 2017 reform widened the insured population [R9]. **This is still the largest basis risk in the
   product**, it is not a parameter, and no sensitivity here captures it — but it is now a risk with
   a published response: the DAV's re-derivation of the bases for *Pflegegrade*, on a *Stufenmodell*
   rather than a per-grade chain, and from *Pflegestufen* data rather than observations [R15].
4. **The *Rechnungszins*.** Benefits fall on average some thirty-five years after issue, so this is
   the **most interest-sensitive product in delib**. It is also the one pricing assumption that is
   genuinely cited [REG-R14] [REG-R15].
5. **The middle steps of the *Leistungsstaffel*.** The time-weighted average benefit over a spell is
   about half the top step, so two tariffs with the same 100 % top step differ by more than the
   headline suggests. Compare model point 1 with model point 5.
6. **Lapse and the *Stornoabzug*.** Nothing supports any lapse level (gap 20). Here lapse is
   *profitable* — an early lapser paid for years and never reached the risk period — so the usual
   protection intuition is inverted, and the pricing basis deliberately excludes it. **The
   *Stornoabzug* is a separate and newly quantified risk**: the model ships 0 % with a 5 % model
   point, while the one *Pflegerenten* wording retrieved agrees **25 %**, rising to 50 % after a
   partial withdrawal, justified as compensating the change in the residual book's risk profile
   [S4] [REG-R28]. On a lapse-heavy block the difference between 0 % and 25 % is a first-order
   effect on surrender outgo, and it is **not** implemented here.
7. **The unisex mix.** Pricing blends 50 / 50 while the projection runs on the point's own sex; a
   book written 60 / 40 female against a 50 / 50 price is under-priced by the whole mismatch, and the
   mix is endogenous to the price [REG-R34].
8. **Expense levels and the *Zillmerung* base.** Every level is **[std]** (gap 2). At 500 € a month
   on point 14 the per-policy expense line, not the biometrics, decides whether the cell is viable.
9. **No select mortality after onset.** Mortality is highest immediately after onset, especially at
   grades 4 and 5 [unverified]; the model uses an aggregate. **The model therefore understates how
   much a *Karenzzeit* removes**, so point 7's reduction is a floor rather than an estimate.
10. **The terminal age and the payment convention.** `omega_age = 110` with `q = 1` in the tables'
    last year of age, and annuity and premium both in advance — declared conventions rather than
    facts. Moving the annuity to arrears would shift the benefit stream a month and break the
    waiver's alignment with it.

## The opening states and the durations

Phase B, block 24 (`docs/vorbau.md`). The state of the valuation date seeds the ledger it names; on the shipped points, `none` and `pg3`, every ledger opens as before.

- **The states read.** `claim_status_origin()` is the state as the model point states it; `claim_status()` reads a *Pflegestufe* of a contract from before 2017, `ps1` to `ps3`, as the grade one step up, `pg2` to `pg4` (the simple step of the transition), and accepts `claim_pending`, a claim reported and not decided, which seeds the active ledger and pays its *Beitrag* as `none` does. A grade above the top grade of `care_table.csv` raises `ValueError`. With `prem_status` = `waiver` a `claim_pending` point counts as a waiver from the claim (the core's `waiver_from_claim()`), so the premium of its active lives flows.

- **The duration counters.** `pols_dur(t)` counts the paying ledger `pols_pg(t, g)` of each grade by its completed months since the onset of the claim and by its completed months in the grade, the classes `0 .. dur_cap_m()`, 60, the top class collecting the longer durations; `pols_pg_onset(t, g, d)` and `pols_pg_ingrade(t, g, d)` read them. A point in claim seeds them at its grade in the classes `claim_duration_m_init()` and `grade_duration_m_init()`, the read cell of the class column; the lives move with the transitions of `p_pg_age`: a life that stays moves up a class in both, one that changes its grade moves up since onset and opens the grade counter at 0, a graduate of the *Karenz* ledger joins at `karenz_m()` months in both (the *Karenz* ledger keeps the clock of the onset and none of the grade), and a recovery out of grade 1 leaves. The counts of a grade sum to `pols_pg` of the grade. They change no rate and no payment: nothing of the projection reads them and the runner evaluates none of them. The recursion stands beside `pols_ledger`, one month per call, so its depth is that of the ledger.
- **A claim in its *Karenzzeit*.** On a point in claim, `seed_karenz_m_left()` is the core's `karenz_m_left_init()`, the months of the *Karenzzeit* still to run, 0 elsewhere; above 0 the point opens in the *Karenz* ledger of its grade at the clock `karenz_m() - seed_karenz_m_left() + 1` instead of the paying ledger, so it is paid nothing and pays its *Beitrag* in those months and graduates after them, as every life of the ledger does, into the paying ledger at `karenz_m()` months since onset. More months than `karenz_m()` raise `ValueError`. On 0, the neutral value, the point opens in the paying ledger as before.
- **The tariff's due dates.** `prem_due_tariff(t)` is the schedule of the contract, the core's `is_instalment_due(t)` up to the premium end age and the *Einmalbeitrag* at conclusion, without the state; `prem_due(t)` is it where `prem_flows(t)` lets the premium flow. The equivalence, `tariff_annuity` and `check_prem_equiv_resid`, reads `prem_due_tariff`: the *Beitrag* is struck at conclusion on the premiums the contract agrees, and a state of the valuation date that stops the premium stops what flows from the valuation month on, not the price.
- **The waiver.** `prem_flows(t)` asks the core's `waiver_from_claim()` (phase B, block 23): a waiver with a grade in claim is the waiver of the lives in a paying grade, which `pols_prem` takes out, and lets the premium of the other lives flow; a waiver with `claim_status` = `none` holds for the whole contract and stops every premium, its benefits running as before.
- **The caches by age.** `p_act_age(x, waiting)` and `p_pg_age(x, g)` keep one value per key, the age and the gate or the grade. A rate that depends on a duration is not put into them: it would stand at the duration of the month that first evaluated the age for every life of that age. A rate by duration is a cell keyed by the duration as well, applied per class of `pols_dur`, and the ledger of the grade then rolls by class and is the sum of its classes.

**How a rule uses it.** A rule by the duration of a state (a *Dauerhaftigkeit* of a grade after some months in it, a dynamic of the annuity in its first months or of the active lives alone, a recovery or mortality by the months in care) reads `pols_pg_onset(t, g, d)` or `pols_pg_ingrade(t, g, d)`, never the columns `claim_duration_m_init` and `grade_duration_m_init`; a threshold or a rate the tariff fixes is an item of `param_tariff_type.csv`, a value per tariff or generation a row of `param_keyed.csv`, read through `param("<item>")`. A rule that needs more than 60 months widens `dur_cap_m()`. A rule of the contracts of the old law (a *Besitzstand*, a re-assessment of a *Pflegestufe*) reads `claim_status_origin()`; a rule of a pending claim (a decision after some months, a waiver backdated to the report) reads `claim_status_origin()` or `claim_status_mth(t)` and the core's `claim_pending_m_init()`, and changes the state in the ledger's seed; a rate it needs is an item of `param_tariff_type.csv`. A rule of the *Karenzzeit* of a claim begun (a payment backdated to the onset, a premium refunded after it) reads `seed_karenz_m_left()` and the ledger `pols_karenz(t, g, z)`, never the column.

## The reserve

Phase B, block 37 (`docs/vorbau.md`; `docs/core.md`, "The reserve of a product with claim cohorts", "Pflege"). The *Deckungskapital* is computed prospectively on the first-order transitions of the tariff's ledgers, the bases of the pricing run, at the interest of the purpose `res`, without costs, without lapse and without the *Beitragsrückgewähr*. `res_sweep` rolls the reserve per life back from the end of the frame over the states the tariff's ledgers keep: an active life, a life in the *Karenz* ledger of each grade at each month of its clock, and a life in each paying grade, per life and per 1 of its escalation weight. The reserve premium is the net premium of the tariff, `res_prem_net_pp()`, the core's `prem_net_level_pp("res")`, on the tariff's schedule `prem_due_tariff(t)`, paid by the active lives, the *Karenz* ledger and the grades not waived; so the reserve of new business is 0 at conclusion.

| Column | What it holds at the start of month t |
|---|---|
| `res_active` | the reserve of an active life, `res_tariff_pp(t)`, times `pols_act(t)` |
| `res_claim` | the reserve of the lives in care: each life of the paying ledger and each escalation weight of `esc_pg` times its value, and each life of the *Karenz* ledger times the value of its grade and clock |
| `res_tariff` | `res_active` plus `res_claim` |
| `zzr` | the *Zinszusatzreserve* (§ 5 Abs. 4 DeckRV): the same values at the *Referenzzins* for 180 months and the interest of the reserve after them, less the reserve, for the active lives (`zzr_pp`) and the lives in care (`zzr_claim`); 0 where the *Rechnungszins* is not above the *Referenzzins*, as on every shipped point |

The reserve has no floor. It enters no cash flow and no check. **How a rule uses it:** `docs/core.md`, "The reserve of a product with claim cohorts", "How a rule uses Pflege's form": a load of the reserve is a row `res,...` of `param_basis.csv` that the first-order rate cells read on the purpose `res`; a benefit or a state is a term of `res_terms()` and a state of `res_sweep`; another reserve premium overrides `res_prem_net_pp()`; a reserve stated by the point overrides `res_tariff_pp` or `res_claim` at `t_start()`. The reserve reads the *Pflegerente* each state carries from the value ledger ("The value ledger").

## The value ledger

Phase B, block 39 (`docs/vorbau.md`; `docs/core.md`, "The reserve of a product with claim cohorts", "Pflege"). Like the escalation ledger `esc_pg`, the value ledger `rente_ledger(t)` carries an amount with the lives: each state of `pols_ledger` (the active lives, each paying grade, its escalation weight, the *Karenz* ledger by grade and clock) is weighted by the insured *Pflegerente* of its lives, in units of `rente_mth`. `rente_roll(t)` rolls it forward by the transitions of `pols_ledger`, in the same order: an entrant into care carries the weight of the active lives, a graduate of the *Karenz* ledger its own, a reactivated life its insured weight back to the active lives. A change of the agreed *Pflegerente* from an event month on, the hook `rente_mth_changes()` (pairs `(m, value)` of the core's form of the agreed events, `()` where no increase is agreed, and the pair of the *Nachversicherung* of "The agreed Nachversicherung" where one is), acts on the active lives alone, `rente_act_factor(t)`, the agreed *Pflegerente* of the month over that of the month before; a life in care keeps its own. Where no change and no *Beitragsfreistellung* is agreed, `rente_ledger_neutral()`, the ledger is the head count itself. `rente_state(t)` gives the *Pflegerente* of each state in euro, `rente_mth()` times the head count on the neutral values. The *Pflegerente* paid, `claims(t, "ANNUITY")`, reads the escalated weights; the reserve values the premium on the lives and the *Pflegerente* on the weights: `res_sweep_on("rente", ...)` values the *Pflegerente* alone per 1 of the weight (`res_rente_values`), and `res_active_value` and `res_claim_value` add the weights above the head count times those values. `check_esc_ledger_resid` holds the value ledger to the escalation check grade by grade and adds its balance over the states, `rente_balance_resid(t)`.

The premium of a month, `premium_mth_pp_mth(t)`, is the premium changed from an event month on by the core's hook `prem_gross_level_pp_changes()` (Pflege's `prem_gross_level_pp()` is the monthly premium times 12); it acts on every unit that pays. **How a rule uses it:** a *Beitragsdynamik* or an agreed increase overrides `rente_mth_changes()` and `prem_gross_level_pp_changes()` with the pairs of its months and values (a rate and an end of the dynamic are items of `param_tariff_type.csv`, one per tariff or generation a row of `param_keyed.csv`, read through `param("<item>")`); a rule of the amount per state reads `rente_state(t)`, never the column.

## The paid-up contract

A contract free of premium, the core's `is_prem_free(t)` (`paid_up` at the valuation date, `dormant`, computed as paid-up, or paid-up from the agreed policy month `pup_m`, `pup_start_mth() = pup_m() - 1`), pays no premium: the core's `prem_flows` stops it (`docs/core.md`, "The status and the phases"). In the month of the *Beitragsfreistellung*, `pup_start_t()`, the month of the core's `prem_free_start_mth()` and not before the valuation month, the active lives carry the paid-up *Pflegerente* `pup_rente_mth()`: the reserve of an active life of the paying contract there, less the premium arrears set off at the conversion, `arrears_setoff_pp()`, over `pup_unit_value()`, the first-order value of the *Pflegerente* per 1 EUR without premium; 0.0 where that reserve is not above 0.

**The Bestand value.** Where the contract is already free of premium at the valuation date, `is_prem_free(t_start())` (`paid_up` or `dormant`), and the model point states a paid-up annuity, `paid_up_annuity_pp_init` above 0.0, `pup_rente_mth()` returns that value over 12 instead, the monthly *Pflegerente* at *Pflegegrad* 5 of the stated annual annuity per policy. The annuity fixed in the contract is not derived again from the reserve of the active lives then; the reserve of the active lives is not used for it. On every other point, including every shipped point, which is neutral (`0.0`), the reserve rule above applies unchanged. The lives in care keep their *Pflegerente*; the active lives that fall into care later carry the paid-up one; a lapse is still a surrender. The reserve of a month free of premium values every state on its weights alone, `res_rente_values`, so the reserve of the active lives is continuous in the month of the *Beitragsfreistellung*; before an agreed one the reserve is that of the paying contract. **How a rule uses it:** a minimum paid-up *Pflegerente* is an item of `param_tariff_type.csv` at the neutral value 0.0 that `pup_rente_mth()` reads; a *Rückkaufswert* of the paid-up contract changes `rkw_pp`; the way back from `dormant` changes the core's `prem_status_mth`.

**Arrears.** A contract in the premium state `arrears` (*Verzug*) turns paid-up after `arrears_m_to_paid_up` months from the valuation date, the insurer terminating after the reminder under §§ 166 and 165 VVG, as in life insurance. The period is the item `arrears_m_to_paid_up` of `param_tariff_type.csv` (2, *Setzung*), read by the override of the core's hook `arrears_paid_up_m()`; the core's `prem_status_mth` and `prem_free_start_mth()` then give the month of the conversion, and `pup_rente_mth()` is the paid-up *Pflegerente* of the active lives from that month on, as above. Until then no premium flows and the state holds. The instalments that fall due in the arrears months are not paid, and they are set off against the reserve at the conversion, § 165 Abs. 3 VVG, as in life insurance: `arrears_setoff_pp()` is the sum of the premium arrears of the valuation date, `arrears_stock_init_pp()` (the column `arrears_pp_init`), and, where `prem_status` is `arrears` and `arrears_paid_up_m()` is above 0, the instalments `arrears_due_inst_pp(t)` of the months up to the conversion, that is `premium_mth_pp_mth(t) × prem_cycle()` where `prem_due_tariff(t)` has an instalment due and `is_prem_arrears(t)` holds. `pup_rente_mth()` buys the Pflegerente from the reserve net of this amount, so the paid-up Pflegerente falls by it, and the benefit of the lives in care and the premium are unchanged. A contract with no arrears at the valuation date, not in the state `arrears`, has `arrears_setoff_pp()` 0.0, and so has a contract that is never free of premium (`pup_start_t()` -1), where no paid-up Pflegerente is computed. As for every state of the valuation date, the contract is `paying` before the valuation month. Every state other than `arrears` is unchanged by the override, so the neutral value of `prem_status` gives the same cells as before.

## The premium pause

A premium pause (*Beitragspause*) is the premium state `paused` of the core, `prem_status` = `paused` with `pause_m_left` months to run. While it holds no *Beitrag* flows (`prem_flows`), and nothing is paid afterwards for the months it missed. With `pause_effect` = `benefit`, the neutral value of the column, or `reserve` (in this product the same calculation: the missed instalments are missing from the reserve and the benefit follows it; decision of the owner, 2026-11-30) the *Pflegerente* of the active lives falls at the end of the pause, the *Beitrag* stays as it was, so that premium and benefit are equivalent again. With `pause_effect` = `premium` the pause is a deferral (decision of 2026-11-30): the benefit and the reserve stay those of the paying contract, no *Beitrag* flows in the pause, and the instalments it holds back are repaid after it without interest, in equal monthly amounts over the rest of the premium term, as in "The deferred premium". Every other value of the column, and every contract that is not `paused` or has `pause_m_left` 0, is unchanged and raises no error; the column `pause_m_used_init` is not read.

- `pause_effect()` reads the column; `pause_benefit_end_t()` is the month of the frame at the end of the pause, `duration_m_init() + pause_m_left() - clock_offset_mth()`, -1 where the rule does not act.
- `pause_missed_pp()` is the sum of the instalments that fell due in the pause, from `t_start()` to the month before the end: `premium_mth_pp_mth(t) × prem_cycle()` where `prem_due_tariff(t)` has an instalment due, without interest.
- `pause_rente_factor()` is `max(0, 1 - pause_missed_pp() / res_rente_values(end, False)[0])`, the first-order value at the end of the pause of the *Pflegerente* `rente_mth()` of an active life, no premium: the missed instalments over the value per 1 EUR, taken on `rente_mth()`. It is 1.0 where the rule does not act, where the end is not before `proj_len()`, or where that value is not above 0.
- `rente_act_factor(t)` multiplies its result by that factor in the month `t == pause_benefit_end_t()` (except in a month free of premium), and `rente_ledger_neutral()` is false where `pause_benefit_end_t()` is 0 or more, so the value ledger carries the factor. Only the active lives at the end of the pause are cut; lives in care keep their *Pflegerente*, and a life that falls into care later gets the cut one. The reserve and the *Pflegerente* paid read the *Pflegerente* per state from the ledger and follow. No check cell is changed; `check_esc_ledger` balances the ledger with `rente_act_factor(t)`.

- `deferral_from_pause()` is `pause_effect() == "premium"`, the core's hook overridden; `deferral_due_inst_pp(t)` also returns the instalment `premium_mth_pp_mth(t) × prem_cycle()` in a month with an instalment due in the state `paused` where `deferral_from_pause()` holds, so the stock of the deferred premium takes the missed instalments.
- `deferral_pause_repay_months()` is `12 × (prem_end_age() − issue_age()) − duration_m_init() − pause_m_left()`, the months from the end of the pause to the age `prem_end_age()`, at least 1. The repayment window thus ends with the premium term, and the back payment `prem_deferred_cf(t)` enters `net_cf` as income.

Simplest solution taken: a pause that runs past the end of the frame, or whose end falls in a month with no value, leaves the benefit unchanged.

## The deferred premium

A deferral (*Stundung*) is the premium state `deferred` of the core, `prem_status` = `deferred` with `deferral_m_left` months to run. While it holds, no *Beitrag* flows: `prem_flows` stops it, as in every state but `paying`, and the instalments that fall due in it are held back. The core keeps the held-back premium in a stock per policy, `deferral_stock_pp(t)`, and repays it as `prem_deferred_cf(t)`, `deferral_repaid_pp(t) × pols_prem(t)`, the back payment of the lives that pay (`docs/core.md`, "The status and the phases", "The deferral stock and its back payment"). Pflege overrides the two hooks the stock needs and nothing else:

- `deferral_stock_init_pp()` opens the stock at the column `deferred_prem_pp_init`, the premiums per policy still owed at the valuation date.
- `deferral_due_inst_pp(t)` is the instalment held back in a month of the deferral: `premium_mth_pp_mth(t) × prem_cycle()` where the contract's schedule, `prem_due_tariff(t)`, has an instalment due and `is_prem_deferred(t)` holds, else 0. It is the rate without the state, so the stock takes the instalment the contract would have paid.

The stock accrues at `deferral_growth_mth()`, the rate `int_rate("res")` where the column `deferral_interest` is 1 and no interest where it is 0. It is repaid from `deferral_repay_from_mth()`, the valuation month plus `deferral_m_left` while the state is `deferred`, over `deferral_instalments_left` months, or in one amount in the first month where that column is 0. The last instalment clears the stock. The back payment enters `net_cf` as income, the result column `prem_deferred_cf` (in `result_cf()`), and `check_net_cf_resid` on the rebuilt side.

What the deferral does not change: the benefit, the reserve, the premium base of the surrender value and of the *Beitragsrückgewähr* (`prem_cum_max_pp(t)`), and the first-order equivalence, since `prem_due_tariff` reads the schedule of the contract without the state, so the *Beitrag* stays the one struck at conclusion. A deferral on a contract with `deferred_prem_pp_init` 0 and no state gives `prem_deferred_cf` 0 in every month, so the neutral values change nothing. The shipped point 20, a single premium in the state `complete` with `deferred_prem_pp_init` 200, repays its stock in its valuation month, as intended: the state is not deferred, so the window opens at once and the stock is cleared there.

## The premium adjustment

The event form of `docs/core.md`, "The agreed events", rule 4. The model point's event pair `prem_adj_m` (policy month counted from 1, 0 for never) and `prem_adj_factor` (neutral 1.0) states an agreed change of the *Beitrag*: a new fixing under § 163 VVG or a change agreed as an event. From the policy month `prem_adj_m` on, the level annual premium is the one of the conclusion times the factor, `prem_gross_level_pp_changes()` returning `((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)`, and `premium_mth_pp_mth(t)`, which `prem_charged_inst_pp(t)` reads, takes it from that month on through the core's `event_value`. Every unit that pays in a month pays the adjusted instalment from the event month on; the *Pflegerente* stays the agreed one.

What the adjustment does not change: the premium of the equivalence and of the tariff (`prem_due_tariff`, `check_prem_equiv`), the reserve premium `res_prem_net_pp()`, the acquisition charge, and the base of the *Rückkaufswert* and of the *Beitragsrückgewähr*, `prem_cum_max_pp(t)`, which stay those of the conclusion. A month before the valuation date is past: `event_value` takes it out of effect, so the model point's own premium is the one of the frame. The hook returns `()` on the neutral value `prem_adj_m` 0 and on the *Einmalbeitrag* (`prem_form` = `single`), which is not due after the conclusion, so a single premium is not adjusted. No check cell is changed.

**How a rule uses it:** a further premium change of the same contract is a further pair of the hook, and a change of the *Pflegerente* beside it is `rente_mth_changes()` ("The value ledger"); this adjustment is not a *Beitragsdynamik*, which is not modelled ("Out of scope" in `product-spec.md`).

## The agreed Nachversicherung

The guaranteed insurability increase (*Nachversicherung*) is an agreed event of the core's form ("The premium adjustment" above, `docs/core.md`, "The agreed events", rule 4). The model point's `nv_m` is the policy month counted from 1, 0 for never, and `nv_sum` the annual *Pflegerente* at *Pflegegrad* 5 that the increase adds, in euro. From the month `nv_m` on the *Pflegerente* rises by `nv_sum / 12` a month, without a health check, and the premium rises in the same ratio. `nv_end_age` is not read.

The trigger is `nv_acts()`: `nv_m()` above 0, `nv_sum()` above 0.0, `prem_form()` not `single`, and `rente_mth()` above 0.0. On the neutral values, and on an *Einmalbeitrag*, no change is returned and no error is raised. The cell does not test the valuation date: a past event is taken out of effect by `event_value`, and `nv_eff_m()` leaves a past month as it is.

- *The month.* `nv_eff_m()` is `nv_m()`, except where the event falls in a premium pause with a benefit effect: `pause_benefit_end_t()` is not -1 and the event month lies in the frame not after it, `event_t(nv_m()) <= pause_benefit_end_t()`. The increase then starts in the month after the end of the pause, `pause_benefit_end_t() + 1`, so the cut of the *Pflegerente* at the end of the pause (`pause_rente_factor()`) takes the value before the increase. This follows the owner's decision of 2026-12-02.
- *The Pflegerente.* `rente_mth_changes()` returns `((nv_eff_m(), rente_mth() + nv_sum() / 12),)` where `nv_acts()` holds, and `()` otherwise. `rente_mth_at(t)` reads it through `event_value`, and the value ledger changes the weight of the active lives alone (`rente_act_factor(t)`). A life in care keeps its *Pflegerente*; a life that falls into care after the increase carries the increased one.
- *The premium.* `prem_gross_level_pp_changes()` adds the pair `(nv_eff_m(), prem_gross_level_pp() × (1 + nv_sum() / 12 / rente_mth()))` behind the pair of the premium adjustment, where `nv_acts()` holds. The premium of the equivalence, the reserve premium and the base of the *Rückkaufswert* and of the *Beitragsrückgewähr* (`prem_cum_max_pp(t)`) stay those of the conclusion. The premium of a month, `premium_mth_pp_mth(t)`, takes the pair from `nv_eff_m()` on, and so does the instalment.
- *The pause before the increase.* The pair of the premium starts with the increase, so the instalments missed in the pause (`pause_missed_pp()`) are the instalments before it and are unchanged.
- *Not a Beitragsdynamik.* The increase happens once, at a named month, and is an agreed input of the model point. A *Beitragsdynamik* is still not modelled ("Out of scope" in `product-spec.md`).

**Stated consequences.** Model point 21, a regular monthly contract of an active life with its premium by equivalence, carries `nv_m` 73 and `nv_sum` 10 000 and so acts from the policy month 73 on: its *Pflegerente* rises from 1 000 € to about 1 833 € a month, and its premium by the same ratio. The same point carries a premium adjustment, `prem_adj_m` 37 with `prem_adj_factor` 0.9. The increase's premium pair is the premium of the conclusion times the ratio, as the rule states it, so from month 73 on it replaces the adjusted premium of month 37 instead of multiplying it: the two events of one contract are not combined. Whether the increase should multiply the premium in effect is open for the owner's decision; no other point is changed.

## The surplus on the reserve

Pflege gives the core's three surplus streams their bases by projection month (`docs/core.md`, "The surplus streams"): the interest surplus on the *Deckungskapital*, `res_tariff(t)` per policy in force; the risk surplus on the first-order risk premium of the active lives, `res_risk_prem_pp(t)` (the month's reserve premium plus the reserve less the discounted reserve of the next month, the sum at risk of the entry into care times its probability less the reserve times the probability of death), times `pols_act(t)` per policy; the cost surplus on the *Beitrag* instalment of the units that pay, per policy. The rates are the core's, 0. The use `surplus_credit_pp(t)` is `surplus_total_pp(t)` where it is not 0.0; no cash flow reads it. **How a rule uses it:** a rate is an override of `surplus_int_rate`, `surplus_risk_rate` or `surplus_cost_rate` reading `param("<item>")`, an item of `param_tariff_type.csv`, the rate of the month; a use (a *Bonusrente* into `rente_mth_changes`, a *Beitragsverrechnung*) reads `surplus_credit_pp(t)` and `surplus_use()`.

## The surplus rebate

**The rule.** Under the use `surplus_use` = `beitragsverrechnung` the declared surplus is set against the premium at once: the customer pays the *Zahlbeitrag*, the *Bruttobeitrag* instalment less the share `surplus_rebate_rate` of it. The share is an item of `param_tariff_type.csv`, 0.20 (*Setzung*, owner's decision of 2026-12-08), and is read only on that branch. Every other use, and the neutral `none`, leaves the instalment at the *Bruttobeitrag*; no value raises an error, and the rule does nothing on the neutral value of the column.

    prem_inst_pp(t) = prem_charged_inst_pp(t) × (1 − surplus_rebate_rate)   if surplus_use() = beitragsverrechnung
                    = prem_charged_inst_pp(t)                                otherwise

**What reads the paid instalment.** `premiums(t)` and the expense percentage of `expenses(t)` (`load_admin_prem_inst` on the premium collected) read `prem_inst_pp(t)`, so the cash flows and the expense on the premium are on the *Zahlbeitrag*.

**What stays on the gross instalment.** The tariff premium `P` of the equivalence, `check_prem_equiv()` included, the reserve, the base of the *Rückkaufswert* and of the *Beitragsrückgewähr* (`prem_cum_max_pp(t)`), and the bases of the three surplus streams (`prem_charged_inst_pp(t)` in `surplus_cost_base_pp`) are not changed by the rule.

**Where the rule has no effect.** A contract without a future instalment, a single premium paid at the valuation date or a contract past its premium term, has a charged instalment of 0, so the rebate is 0 on it too. The check `check_net_cf()` reconciles the statement with `premiums(t)`, which is built on `prem_inst_pp(t)`, so it stays closed.

**Stated consequence.** The rebate is a discretionary reduction of the premium the customer pays, a setting of the owner (`Setzung`) and not a sourced level; the *Bruttobeitrag* stays the premium of the tariff, so the first-order equivalence is not struck on the *Zahlbeitrag*.

## The risk bonus

**The rule.** Under the use `surplus_use` = `risikobonus` the contract pays a risk bonus: an additional *Pflegerente*, a share of the insured *Pflegerente*, paid only where the care case occurs. It is financed from the risk surplus, is not guaranteed before the onset of care and is not part of the reserve. The share is `pct` = `risk_bonus_pct` of the model point, read as a fraction (0.25 is 25 %; decision of the owner, 2026-12-08). Where the point gives 0.0, the share is the item `risikobonus_pct` of `param_tariff_type.csv`, 0.25 (*Setzung*, owner's decision of 2026-12-08). The factor is read only on that use.

    risk_bonus_factor() = 1 + pct   if surplus_use() = risikobonus and pct > 0 (pct = risk_bonus_pct, else risikobonus_pct)
                        = 1.0       otherwise

**Where it acts.** `claims(t, "ANNUITY")` is the *Pflegerente* `R sum_g pi_g E_g(t)` times `risk_bonus_factor()`. Every *Pflegerente* of the contract carries the bonus, including one already in payment at the valuation date, since the factor is one value per contract. `claims(t)`, `net_cf(t)` and the check `check_net_cf()` read the annuity through `claims(t, "ANNUITY")`, so they stay closed.

**What stays without the bonus.** The reserve (`res_rente_values` and the tariff ledgers), the tariff premium `P` of the equivalence and `check_prem_equiv()`, the *Rückkaufswert* `rkw_pp(t)` and the *Beitragsrückgewähr* `brg_pp(t)`. The rule does not touch any of them, so the bonus is a cash outgo the reserve does not yet provide for.

**Where the rule has no effect.** On the neutral value `none` and on every other use the factor is 1.0 and the annuity is unchanged; no value raises an error, and the rule does nothing on the neutral value of the column. No shipped point carries `risikobonus`.

**Stated consequence.** The bonus is a discretionary increase of the benefit, a setting of the owner (`Setzung`) and not a sourced level. Because the reserve does not carry it, a contract with the use `risikobonus` shows a larger outgo than its reserve funds, which the surplus of the risk business is meant to finance.

## The lump sum on the first care case

**The rule.** The columns `lump_sum_m` and `lump_sum_paid_init` of the model point (read by the cells `lump_sum_m()` and `lump_sum_paid_init()`) agree a one-off benefit: on the first care case from *Pflegegrad* 2 the insurer pays `lump_sum_m` monthly annuities of the highest grade, `rente_mth()`, once, even where the schedule pays little or nothing in the grade reached. The product overrides the core cell `claims_lump_sum(t)`:

    claims_lump_sum(t) = 0.0                                                      if lump_sum_m() = 0 or lump_sum_paid_init() = 1, the ledger is not read
                       = lump_sum_m() * rente_mth() * sum_{g=2..n} pols_entry(t, g)   otherwise

`net_cf(t)` subtracts the value where it is not 0.0, as it does `claims_rider(t)`, and `check_net_cf_resid(t)` subtracts it from `rebuilt` the same way. `claims(t)` and its three kinds are unchanged; the column `claims_lump_sum` of `result_cf()` is the cell.

**Settings of this rule.** The benefit is paid at every entry of an active life into a grade from 2 (the model does not track whether a reactivated life had it already, so the "once per contract" is met only up to that); a step up from grade 1 does not trigger it; a contract with `lump_sum_paid_init` = 1 at the valuation date does not get it again. **Premium and reserve do not carry it:** the premium from the equivalence does not price the lump sum, and the reserve cells do not hold it.

**Where the rule has no effect.** With `lump_sum_m` = 0, the neutral value, or `lump_sum_paid_init` = 1 the cell is 0.0 as in the core, nothing changes and no error is raised.

## The Leistungsstaffel agreed in the contract

**The rule.** The annuity per *Pflegegrad* can be agreed freely for one contract: the columns `benefit_pct_pg1` to `benefit_pct_pg5` of the model point hold the share of the annuity paid in grade 1 to 5, in steps, not falling with the grade, grade 1 may pay 10 or 20 %. A value from 0.0 to 1.0 is the agreed share and goes before the share of the tariff schedule, grade by grade; the neutral value -1.0 leaves the grade to the schedule `benefit_scale_id` of `benefit_scale_table.csv`.

    benefit_pct_stated(g) = float(model_point()["benefit_pct_pg<g>"])   (above 1.0: ValueError naming the column)
    benefit_pct(g)        = benefit_pct_stated(g)   if benefit_pct_stated(g) >= 0.0, the table is not read
                          = share of the schedule   otherwise

**Where it acts.** Every cell that reads `benefit_pct(g)` reads the agreed share: the annuity `claims(t, "ANNUITY")`, the waiver `waiver_flag(g)` (an agreed share above 0 in grade 1 waives grade 1), the equivalence (`tariff_benefit_pv`, `premium_mth_pp`, `check_prem_equiv_resid`) and the reserve. No other cell is changed, and no check is changed: they hold on the agreed schedule as on the table.

**Where the rule has no effect.** With -1.0 in a column the grade reads the table as before; with -1.0 in all five the contract is computed as without the columns, and no value from -1.0 to 1.0 raises an error.

**Choices.** The schema of the model points refuses a point with a share above 1.0 before the cell is reached, with a `ValueError` that names the column; the guard of `benefit_pct_stated(g)` is the second line behind it. The steps and the monotonicity are not checked, the model takes the shares as agreed (simplest solution). The grades are decided one by one, so a contract may agree grade 3 and leave the others to the schedule. Point 24, which sets the five columns, is therefore no longer computed as point 10.

## The home-care share of the annuity

**The rule.** Older tariffs pay the full annuity of a grade only where care is given in a *Pflegeheim*; at home they pay the agreed share. The model point's column `home_care_pct`, 0 to 1, is that share (neutral 1.0, read by the cell `home_care_pct()`, which rejects a value below 0.0 or above 1.0 with a `ValueError` naming the column). The model does not hold the place of care as a state, so the rule is a **mixing factor** on the percentage of every grade: with the share of care cases given at home, `home_care_share` = 0.70 **[Setzung]** of `param_tariff_type.csv`, decision of the owner, 2026-12-08,

    care_place_factor() = 1.0                                   if home_care_pct() = 1.0, the item is not read
                        = s x home_care_pct() + (1 - s)          otherwise, s = home_care_share

so that 70 % of the cases are paid at `home_care_pct()` and 30 % in full; at `home_care_pct()` = 0.5 the factor is 0.65. The percentage of grade `g` is then

    benefit_pct(g) = pct                       if care_place_factor() = 1.0
                   = pct x care_place_factor()  otherwise, pct the agreed or scheduled percentage of the grade

**Where it acts.** The cell `benefit_pct(g)` is the only place the factor enters, and every cell that reads it reads the mixed share: the annuity, the waiver `waiver_flag(g)` (a grade that pays stays a paying grade, since the factor is never below 0.30), the premium equivalence (`tariff_benefit_pv`, `premium_mth_pp`, `check_prem_equiv_resid`) and the reserve. The factor is the same in the best estimate and in the first order. A grade with a percentage of 0 stays at 0. No check cell is changed.

**Where the rule has no effect.** With `home_care_pct` 1.0, the neutral value, `benefit_pct(g)` returns the percentage it returned before, no item is read and no error is raised.

**Choices.** The 70 % is a setting of the owner and not an observation; the factor is linear in the share and treats the home share as paying `home_care_pct()` of the whole annuity in every grade, the grades carrying no separate home-care share. The model does not track the place of care through the states, so the mix is a fixed weight rather than a stock, and no per-grade home-care share is modelled.

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R11]: #delib-pflegerentenversicherung-r11
[R12]: #delib-pflegerentenversicherung-r12
[R13]: #delib-pflegerentenversicherung-r13
[R14]: #delib-pflegerentenversicherung-r14
[R15]: #delib-pflegerentenversicherung-r15
[R16]: #delib-pflegerentenversicherung-r16
[R18]: #delib-pflegerentenversicherung-r18
[R2]: #delib-pflegerentenversicherung-r2
[R23]: #delib-pflegerentenversicherung-r23
[R6]: #delib-pflegerentenversicherung-r6
[R8]: #delib-pflegerentenversicherung-r8
[R9]: #delib-pflegerentenversicherung-r9
[REG-R1]: #delib-reg-r1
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
[REG-R24]: #delib-reg-r24
[REG-R27]: #delib-reg-r27
[REG-R28]: #delib-reg-r28
[REG-R29]: #delib-reg-r29
[REG-R34]: #delib-reg-r34
[REG-R36]: #delib-reg-r36
[REG-R41]: #delib-reg-r41
[REG-R47]: #delib-reg-r47
[REG-R48]: #delib-reg-r48
[REG-R49]: #delib-reg-r49
[REG-R51]: #delib-reg-r51
[REG-R52]: #delib-reg-r52
[REG-R53]: #delib-reg-r53
[REG-R54]: #delib-reg-r54
[REG-R55]: #delib-reg-r55
[REG-R56]: #delib-reg-r56
[REG-R6]: #delib-reg-r6
[REG-R8]: #delib-reg-r8
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->
