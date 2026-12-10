# Technical Notes

**Status:** Draft, 2026-08-29 (sources assembled); citations re-verified against the primary
documents 2026-08-30.

**Scope note.** These notes specify a reference liability cash-flow projection model — model name
**`Index_DE_S`**, **monthly** grid — for the standardized composite German *Indexpolice* defined in
`product-spec.md` (same directory). This is not any single insurer's contract. [S#]/[R#] tags refer to
the source list in `sources.md` (numbering carried from `_research/indexpolice.md`; frozen); [REG-R#]
tags refer to the cross-product reference library `references/regulatory-and-actuarial-references.md`
(its own frozen numbering). **[std]** marks standardizations introduced for the reference
implementation; [unverified] marks claims that no retrieved document corroborates. Parameter values are
identical to those in `product-spec.md`. Cells names, model-point columns and CSV headers are English
`lower_snake_case`; German terms of art keep their German form in prose.

**The retrieval conditions govern these notes as they govern the specification.** They were drafted
with direct HTTP egress blocked and the session's search budget exhausted, from the authoring model's
own knowledge of German practice; the citations have since been re-verified against the primary
documents, and **32 of the 38 entries in `sources.md` now read `Retrieved: yes`**. Cap and quota
levels, charge levels and parts of the commercial envelope are now established **for individual
carriers but not for the market**, and no shipped level has been changed on the strength of one, so
class (b) and class (c) below remain **[std] throughout** — three of them now known to sit off the
retrieved evidence, as `model.md` records — while class (a) is cited to statutes read as canonical
XML and, for the index clauses, to two AVB read in full [S2] [S7]. What the model reproduces exactly
is the **mechanics**, and the two constructed *Indexjahre* of the research file are wired into the
shipped index path so that the mechanics are asserted against them cell by cell.

---

## Model scope and conventions

- **Purpose.** Project **gross best-estimate liability cash flows, undiscounted** — premiums in; death,
  surrender and *Rentenbeginn* benefits out; insurer expenses — for a single-policy model point on an
  expected (probability-weighted) basis, together with the two state variables that make this product
  what it is: the *Deckungskapital* and the *Höchststandsicherung* ledger of locked-in credits.
- **Out of scope, and said so.** Discounting; the *Deckungsrückstellung* and the *Zinszusatzreserve*
  [REG-R14] [REG-R17]; Solvency II technical provisions, risk margin and SCR [REG-R1] [REG-R2]; the RfB
  and the MindZV minimum-allocation arithmetic itself [REG-R18] (the model consumes a **declared** rate,
  it does not derive one); the *Schlussüberschussanteil* beyond the terminal bonus entitlement of
  `term_bonus_pp_init` (section "The terminal bonus entitlement"), and the further accrual of the *Bewertungsreserven*
  share at `bwr_rate`, which is allotted once at *Rentenbeginn* against the base amount `sockel_pp_init` (section
  "The participation in the valuation reserves at Rentenbeginn") [REG-R9] [REG-R24]; the *Rentenphase*, which is `products/sofortrente/`; *Beitragsfreistellung* as a decrement;
  *Dynamik*; and tax of any kind.
- **The accumulation phase only.** The projection runs from inception (or from the valuation date for an
  in-force point) to *Rentenbeginn*, where the capital falls due as a single terminal amount. Whether it
  is taken as a *Kapitalabfindung* or converted at the *Rentenfaktor* changes **what is reported**, not
  the terminal cash flow: either way the capital leaves the accumulation contract at the end of the
  last policy year, `k = proj_len_y() − 1`, in the frame's last month.
- **Projection frequency: monthly, over a contract whose own clock is annual.** The *Indexjahr* is
  twelve months, the surplus is declared once a year, the *Wahlrecht* is exercised once a year and the
  credit is struck once a year — so **every one of those constructions keeps the policy year as its
  argument**, and the model runs on two clocks. What the monthly step is *for* is the *Indexjahr*
  itself: its twelve monthly observations were always the mechanic, and on the annual grid they lived
  inside a single cells, read from a wide external table and invisible from the frame.
  `index_year_month(t)`, `index_return_mth(t)` and `index_return_capped_mth(t)` now put them on the frame,
  one row each, so *capped above and not floored below* can be read month by month. The grid also
  dates the forfeiture — a surrender in month 7 of an *Indexjahr* loses that year's credit — where the
  annual grid silently gave every exit the favourable year-end date. What it does **not** change is
  the settlement: the credit is struck at the year end and nowhere inside it, because that is the
  contract. (`FRV_DE_S` is monthly for a different reason again: a unit account genuinely *is* priced
  monthly, and its charge cliff falls at month 61.)
- **The frame is 0-based and `t` counts policy months from issue.** `duration(t) = t // 12` is the
  **0-based policy year** `k`, and every annual construction in this file takes it; the contractual
  **policy year is the 1-based label `k + 1`** and is derived, never indexed by. The attained age
  steps on the **anniversary**, `age(t) = issue_age + duration(t)`, and `is_anniv(t)` is
  `t % 12 == 11`, the month the annual machinery acts in. A **new-business** point starts at `t = 0`;
  an **in-force** point starts at `t_start() = 12 × duration_init`, `duration_init` being a 0-based count of
  completed policy **years**, the model point's `duration_m_init // 12`; `k_start() = duration_init` is the same instant on the annual clock. `result_cf()` is indexed
  `t_start() … proj_len() − 1`, contiguous, and its first `pols_if` value is `pols_if_init()`.
- **`proj_len()` is the exclusive end of the frame in months**, `proj_len() = 12 × proj_len_y()` with
  `proj_len_y() = ret_age − issue_age` the number of policy years, so
  `result_cf().index[-1] == proj_len() − 1` — the library's reading of `proj_len()` and lifelib's own
  `for t in range(proj_len())`, asserted in the conventions suite. It is **not** the row count of an
  in-force point: one at `duration_init() = 8` publishes `324 − 96 = 228` rows and still reports
  `proj_len_y() = 27`.
- **Two speeds on each decrement.** `mort_rate(t)` and `lapse_rate(t)` return the **annual** rate of
  the policy year `t` falls in — the vectors tabulated below, flat across the year's twelve months —
  and `mort_rate_mth(t)` and `lapse_rate_mth(t)`, each `1 − (1 − r)^(1/12)`, are what the recursion
  applies. The twelfth is **geometric and never `r / 12`**, so twelve compound back to the year's rate
  exactly and `pols_if` at every anniversary is what the annual grid gave — and with it the account,
  every *Indexgutschrift*, the *Höchststandsicherung* ledger and the guaranteed capital.
- **The *Indexjahr* is aligned with the policy year [std].** The contractual *Indexstichtag* need not
  fall on the policy anniversary, and no carrier's convention was established. The model has no other
  defensible alignment, and the misalignment would change the calibration of the Cap rather than the
  mechanic. `index_year_month(t) = t % 12 + 1` is the alignment stated as arithmetic.
- **Timing conventions [std].** The premium at the **start of the policy year** — annual in advance,
  which is what § 12 Abs. 1 VVG makes the *Versicherungsperiode* for this tariff, so `prem_due(t)` is
  true in the first month of each paying policy year and nowhere else; the charges deducted as the
  premium is credited; the reserve charge and the guaranteed interest struck on the post-premium
  balance, once a year; the insurer's acquisition expense in the frame's first month and a twelfth of
  the year's maintenance each month, on the opening in-force of that month; decrements and benefits at
  the **end of each month**; the *Indexjahr* credit at the **end of the policy year**, to the
  **survivors of all twelve months only**.
- **What a mid-year exit is paid.** The policy year's own amount: a death in any month of policy year
  `k` is paid `db_pp(k)` and a surrender `cv_pp(k)`, both struck on `av_pp_at(k, "AFT_GUAR")` — the
  account **before** that year's credits, because the payoff exists only at the *Indexjahr* end. The
  account of this tariff is defined at anniversaries and nowhere between them, so the monthly grid
  moves **when** the claim falls and **how many policies are exposed** to it, not what it is worth.
- **Age basis** age last birthday **[std]**, the basis the delib registry fixes for the whole library.
  **Currency** EUR. **Sign**: `net_cf(t)` is **income-positive** (premiums +, benefits and expenses −),
  with the outgo-positive orientation published as `liability_cf(t) = −net_cf(t)`. **Rounding**: full
  precision internally, displayed money to the cent and `pols_if` to six decimals **[std]**.
- **Unisex pricing, sex-distinct best-estimate mortality.** Sex may not be a rating factor [REG-R34], and
  it is not: no premium, charge or benefit in this model depends on `sex`. It selects the sex the
  death table is read at for the best estimate and, in the generations 2007 and 2012, for the first-order rate of the reserve (`mort_tariff_unisex`, below), and mortality here is a **timing** assumption — the death benefit is
  the account value with a floor, not a sum insured — so the choice moves the result very little.

### Model inputs — the external CSVs

Inputs are **external files in the model folder's parent**, read once per model in the unparameterized
`Data` Space (the `annuallife/TradLife_A` layout). **Every file but `model_point_table.csv` carries a
final `provenance` column**, one tag per row — delib's second ruling, asserted by the conventions suite.

| File | Index columns | Value columns |
|---|---|---|
| `model_point_table.csv` | `point_id` | the 220 further columns of the table below: the model-point attributes of the tariff, the common columns of the schema and the fourteen columns of the class the schema build added (exempt from `provenance`) |
| `index_return_table.csv` | `index_id`, `t` | `m01` … `m12` — the twelve monthly index returns of *Indexjahr* `t`, as decimals; `provenance` |
| `index_param_table.csv` | `index_id`, `t` | `cap` (monthly Cap `C`), `quote` (*Partizipationsquote* `q`); `provenance` |
| `surplus_rate_table.csv` | `t` | `surplus_rate` (the declared *Überschussanteilsatz* `b`, = the option budget); `provenance` |
| `election_table.csv` | `elect_id`, `t` | `w` — the fraction of the year's surplus directed to the index arm; `provenance` |
| `lapse_table.csv` | `t` | `lapse_rate` (the base rate before the terminal-year override); `provenance` |
| `prem_freq_table.csv` | `prem_freq` | `instalments` (a year, not read); `prem_freq_load` (the *Ratenzahlungszuschlag* multiplier); `provenance` |
| `generation_table.csv` | `tariff_generation` | `first_issue_year`, `last_issue_year`, `rechnungszins` — the tariff generations with the window of issue years and the *Rechnungszins* of each (decision of the owner, 2026-11-27; "The tariff generations"), read by no cell; `provenance` |

Three index paths are shipped, all **[std]**, and their construction is stated so that a reader can
rebuild them exactly rather than take them on trust:

- **`eqidx_vol17`** — the broad **equity price index** case. Monthly returns drawn from
  `numpy.random.default_rng(20260829).normal(0.0060, 0.0500, size=(40, 12))`, rounded to four decimal
  places: monthly mean 0,60 % and monthly standard deviation 5,00 %, i.e. an arithmetic 7,2 % a year at
  an annualised 17,3 % — the research file's own volatility assumption and a plausible level for a broad
  European equity index. The **17,3 %** figure stays [unverified] — no index rulebook or realised-
  volatility series was retrieved for the EURO STOXX 50 or any other underlying — but the index itself
  is now a named one at a retrieved carrier [S2]. **Rows `k = 8` and `k = 9` — policy years 9 and 10 —
  are then overwritten** with the research file's constructed Example A and Example B (below), so that
  the two examples the whole mechanic turns on are reproduced by the model rather than restated in
  prose.
- **`houseidx_vol5`** — the **volatility-targeted house multi-asset index** case, from
  `numpy.random.default_rng(20260830).normal(0.0025, 0.0144, size=(40, 12))`, rounded to four decimal
  places: 0,25 % a month at an annualised 5,0 %, the volatility target the research file records for
  this design generation. The **5 % target stays [unverified], and now for a stated reason**: two German
  house multi-asset indices are named in retrieved carrier documents — R+V's *Solactive Multi Anlage
  Stabil Index* (SOMAS) and the *Stuttgarter M-A-X Multi-Asset Index* [S7] [S8] — and **neither
  publishes a volatility target or an index-level fee** on the pages that describe it. The path carries
  a 6,00 % monthly Cap and a 100 % *Partizipationsquote*, because a low-volatility underlying is cheap
  to buy options on and that is the design's selling point; note that the one **published** house-index
  quota is Stuttgarter's **70 %** [S8], so 100 % is generous against the single observation available.
- **`zero_path`** — every monthly return exactly zero, for every year. It is not a scenario; it is an
  **instrument**: it isolates the guaranteed accumulation, makes every *Indexjahr* credit exactly
  0,00 €, and lets the *Beitragsgarantie* floor at *Rentenbeginn* be tested where it actually binds.

**Example A (`k = 8`, policy year 9)**, monthly returns in per cent:
1,80 / −2,40 / 4,60 / 0,90 / −3,70 / 2,20 / 3,40 / −1,10 / 0,40 / 5,20 / −0,80 / 2,60.
**Example B (`k = 9`, policy year 10)**:
6,50 / −2,10 / 5,80 / −1,90 / −2,40 / 4,20 / −3,10 / 0,60 / −2,80 / 5,10 / −1,70 / −1,20.

---

## Model point attributes

Twenty-two columns of the tariff, after them the common columns of the schema and, at the end, the fourteen columns of the class the schema build added. The last column of the table says which model points exercise the attribute away
from its base value, so that no column is carried without being tested.

| Attribute | Type | Meaning | Exercised by |
|---|---|---|---|
| `point_id` | int | key; **model point 1 is the worked example's anchor cell** | all |
| `policy_id` | str | label, `DE-IDX-nnnn`; reporting only | all |
| `sex` | enum {M, F} | selects the sex the death table is read at; **never a rating factor** [REG-R34] | 3, 5, 7, 10, 12 |
| `issue_age` | int | age last birthday at inception; `age(t) = issue_age + t` | 3–13 |
| `duration_m_init` | int | completed policy **months** at the valuation date; 0 = new business; the model counts the elapsed duration in whole years, `duration_init = duration_m_init // 12`, and the frame starts at `t_start() = 12 × duration_init`; a value that is no multiple of 12 is accepted and computed as its completed years | 8, 13 |
| `pols_if_init` | float | policies represented at `t_start()` | — (1.0 everywhere) |
| `ret_age` | int | attained age at *Rentenbeginn*; `proj_len() = ret_age − issue_age` | 6 |
| `prem_form` | enum {regular, single} | *laufender Beitrag* or *Einmalbeitrag* | 7 |
| `prem_gross_level_pp` | EUR | the **annual-mode** premium (the *Jahresbeitrag*), or the single premium | 5, 6, 7, 8, 12, 13 |
| `prem_freq` | enum {annual, half_yearly, quarterly, monthly} | payment frequency; drives `prem_freq_load()` | 4, 5, 6 |
| `prem_term_m` | int | *Beitragszahlungsdauer* in **months**. The model counts it in whole policy years, `prem_term_y = prem_term_m // 12`, ≤ `proj_len()`; a term that is no whole number of years is rounded down | 6 (180), 7 (12), 9 (144), 13 (144) |
| `av_pp_init` | EUR | *Deckungskapital* per policy at the valuation date; 0 for new business | 8, 13 |
| `lockin_pp_init` | EUR | the *Höchststandsicherung* ledger already accumulated — credits made before the valuation date | 8, 13 |
| `prem_cum_pp_init` | EUR | premiums already paid, on the annual-mode basis, before the *Ratenzahlungszuschlag*; the base of the *Beitragsgarantie* so far | 8, 13 |
| `guar_level` | float | *Garantieniveau*: the *Beitragsgarantie* as a fraction of the *Beitragssumme* | 6, 9, 12 |
| `rechnungszins` | float | the contract's *Rechnungszins*; a **cohort** fact, not today's rate [REG-R15] | 8, 13 |
| `payoff_form` | enum {cap, quote, cap_quote, quote_mth_pos, quote_min_return} | Cap design or *Partizipationsquote*; `cap_quote` the *Partizipationsquote* of the capped sum (paragraph "The `cap_quote` form"); `quote_mth_pos` the *Partizipationsquote* on the positive monthly returns (paragraph "The `quote_mth_pos` form"); `quote_min_return` the *Partizipationsquote* with a minimum return (paragraph "The `quote_min_return` form") | 2, 3 |
| `index_id` | str | key into `index_return_table.csv` **and** `index_param_table.csv` | 3, 9 |
| `elect_id` | str | key into `election_table.csv`: the *Wahlrecht* path `w(t)` | 10, 11, 12 |
| `death_min_rate` | float | *Mindesttodesfallschutz* floor on the death benefit, as a fraction of the *Beitragssumme* [REG-R45] | 13 |
| `ann_option` | enum {annuity, cash} | whether the terminal capital is reported as an annuity or as a *Kapitalabfindung* | 7 |
| `surr_charge_on` | int {0, 1} | whether the contractual *Stornoabzug* applies | 13 |
| `tariff_id` | enum {index_select, index_tranche, index_turbo, index_garantiewerte} | The tariff within the product class. Neutral value `index_select` on every point | none |
| `tariff_generation` | enum {1942, 1967, 1987, 1994, 2000, 2002, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2012, 2013, 2014, 2015, 2017, 2018, 2022, 2025} | The tariff generation, a feature of its own and not derived from the year of issue by the model; no formula reads it. Neutral value `2025` of the schema. On the shipped points it is the generation of `generation_table.csv` whose window of issue years holds the point's `issue_year` (decision of the owner, 2026-11-27, "The tariff generations" below): `2025` on every other point, `2017` on points 8 and 21 (issue 2019), `2022` on point 13 (issue 2023); a schema point carries it from the point it descends from | none |
| `tariff_tier` | enum {einzel, kollektiv} | Individual or group tariff. Neutral value `einzel` on every point | none |
| `tariff_line` | enum {standard, basis, komfort, premium} | The line of the tariff, from basic to premium cover. Neutral value `standard` on every point | none |
| `layer` | enum {private, basis, riester, direct, reinsured} | The layer of old-age provision the contract belongs to. Neutral value `private` on every point | none |
| `pension_commitment` | enum {none, bolz, bzml} | The form of the occupational pension commitment behind a direct insurance. Neutral value `none` on every point | none |
| `net_tariff` | int, 0 to 1 | 1 for a tariff without acquisition commission, 0 otherwise. Neutral value `0` on every point. Read by `is_net_tariff()`; a *Nettotarif* carries no acquisition charge (no *Abschlusskosten* in the account or the shadow account, no *Amortisationszuschlag*, no running charge), its insurer's acquisition expense is 5 ‰ in every generation, no makler expense surcharge applies, and the direct-sales rule does not apply to it (paragraphs "The net tariff" and "The sales channel `makler`" and "The sales channel `direkt`", under the expenses and charges) | none |
| `sales_channel` | enum {standard, makler, direkt} | The sales channel. Neutral value `standard` on every point. Read by `sales_channel()`; `makler` carries the *Amortisationszuschlag* of 15 ‰ (paragraph "The sales channel `makler`"), `direkt` no acquisition charge, 2,5 Prozentpunkte more *Verwaltungskosten* and 5 ‰ acquisition expense (paragraph "The sales channel `direkt`"), both under the expenses and charges | none |
| `collective_id` | enum {none, rahmen_a, rahmen_b} | Key of the group agreement the contract stands under. Neutral value `none` on every point | none |
| `surplus_group` | enum {standard, gruppe_a, gruppe_b} | Key of the surplus group of the contract. Neutral value `standard` on every point | none |
| `special_terms_id` | enum {none, sonder_a, sonder_b} | Key of special terms agreed for the contract. Neutral value `none` on every point | none |
| `benefit_exclusion_id` | enum {none, ausschluss_a, ausschluss_b} | Key of an agreed exclusion of benefits. Neutral value `none` on every point | none |
| `contract_id` | str | The contract the slice belongs to; the policy reference where the contract has one slice. Here the point's `policy_id` | all, derived |
| `slice_no` | int ≥ 1 | Number of the slice within the contract, from 1. Neutral value `1` on every point | none |
| `slice_kind` | enum {stamm, dynamik, zuzahlung, nachversicherung, beitragserhoehung, uebertragung, versorgungsausgleich, zulage, verlaengerung, verrentung, entnahme_ausgleich, auffuellung, bonus} | What gave rise to the slice. Neutral value `stamm` on every point. Read by `is_stamm_slice()` through `stamm_factor()`: the maintenance expense of the contract falls on the *Stammscheibe* only (paragraph "Expenses and the cash flow statement") | none |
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
| `prem_current_pp` | number ≥ 0 | The premium of a year as currently paid; 0 for the premium the model derives. Neutral value `0.0` on every point | none |
| `prem_employer_share` | number, 0 to 1 | The share of the premiums the employer has financed. Neutral value `0.0` on every point | none |
| `premium_pattern_id` | enum {level, steigend_a, fallend_a} | Key of the premium pattern over the term. Neutral value `level` on every point | none |
| `int_step_id` | enum {none, treppe_a, treppe_b} | Key of a stepped technical interest rate. Neutral value `none` on every point | none |
| `payout_plan_id` | enum {none, plan_a, plan_b} | Key of a plan of part payments by date and share. Neutral value `none` on every point | none |
| `benefit_schedule_id` | enum {konstant, linear_fallend, annuitaet_fallend_3pct} | Key of the schedule of the sum insured over the term. Neutral value `konstant` on every point | none |
| `benefit_scale_id` | enum {none, all_or_nothing, delib_std, bahr} | Key of the scale that gives the share of the benefit by degree. Neutral value `none` on every point | none |
| `death_benefit_form` | enum {account_min_share, none, premium_refund, account_min_premiums} | The form of the death benefit before the annuity starts. Neutral value `account_min_share` on every point | none |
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
| `surplus_use` | enum {index_wahl} | How the surplus is used before a benefit phase. Neutral value `index_wahl` on every point | none |
| `surplus_use_next` | enum {index_wahl}, or `-` for empty | The use of surplus from the switch month on. Neutral value `-` on every point | none |
| `surplus_switch_m` | int ≥ 0 | Policy month from which the use of surplus changes; 0 for never. Neutral value `0` on every point | none |
| `surplus_use_payout` | enum {volldynamisch, teildynamisch, konstant, bonusrente, bar} | How the surplus is used while a benefit is paid. Neutral value `volldynamisch` on every point | none |
| `av_sur_pp_init` | number ≥ 0 | The accumulated surplus balance per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_si_init` | number ≥ 0 | The bonus sum already allotted at the valuation date. Neutral value `0.0` on every point | none |
| `term_bonus_pp_init` | number ≥ 0 | The terminal bonus entitlement per policy at the valuation date. Neutral value `0.0` on every point. Read by `mat_pp()` where above 0: the entitlement is added to the account at *Rentenbeginn*, before the guarantee floor (section "The terminal bonus entitlement"). Read by `term_bonus_exit_pp()` where above 0: a death or a surrender before *Rentenbeginn* pays the share of it by the years elapsed (section "The pro-rata terminal bonus entitlement on an exit") | `mat_pp(k)`, `term_bonus_exit_pp(k)` |
| `bonus_res_pp_init` | number ≥ 0 | The reserve of the bonus per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_annuity_pp_init` | number ≥ 0 | The annual bonus annuity already allotted to a deferred annuity. Neutral value `0.0` on every point | none |
| `risk_bonus_pct` | number ≥ 0 | The bonus on the risk benefit in per cent. Neutral value `0.0` on every point | none |
| `bwr_key_init` | number ≥ 0 | The key by which valuation reserves are allotted, at the valuation date. Neutral value `0.0` on every point | none |
| `sockel_pp_init` | number ≥ 0 | The base amount of the participation in the valuation reserves per policy at the valuation date, set against the allotment. Neutral value `0.0` on every point. Read by `bwr_ret_pp()`: where above 0 the base amount is compared with the share `bwr_rate` of the account and the larger of the two is added to the account at *Rentenbeginn*, before the guarantee floor; at 0 the share alone is added (section "The participation in the valuation reserves at Rentenbeginn") | `bwr_ret_pp()`, `mat_pp(k)` |
| `prem_status` | enum {paying, complete, paid_up, deferred, paused, arrears, waiver} | The premium side of the contract's status, read by the core's `prem_status_mth`, the state of a month, which `prem_due` and `prem_pp` ask through the core's `prem_flow_share_y(k)`, the share of the year's instalments due in a month in which the premium flows, and the reserve charge through `is_prem_paid_up` (`docs/core.md`, "The status and the phases"). Here `paying`, and `complete` on the point with `prem_form = single` | all, derived |
| `claim_status` | enum {none, call_phase, annuity} | The benefit side of the contract's status, the phases included. Neutral value `none` on every point | none |
| `res_tariff_pp_init` | number | The reserve on the tariff basis per policy at the valuation date; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `res_claim_pp_init` | number ≥ 0 | The reserve of a benefit in payment per policy; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `topup_cum_pp_init` | number ≥ 0 | The top-ups paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `prem_rider_cum_pp_init` | number ≥ 0 | The rider premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `wd_cum_pp_init` | number ≥ 0 | The withdrawals taken per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_si_init` | number ≥ 0 | The paid-up sum insured at the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_annuity_pp_init` | number ≥ 0 | The paid-up annual annuity at the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_m_init` | int ≥ 0 | Months since the contract was made paid-up. Neutral value `0` on every point | none |
| `reinstate_count_init` | int ≥ 0 | Number of reinstatements up to the valuation date. Neutral value `0` on every point | none |
| `arrears_pp_init` | number ≥ 0 | The premium arrears per policy at the valuation date. Neutral value `0.0` on every point. Read by `av_open_pp()` alone, which sets it off the opening account once, not below 0 | none |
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
| `manual_adj_pp_init` | number, may be negative | A manual correction of the contract value per policy, a booked Berichtigung of the Bestandsführung (old stock), added to the opening account at the valuation date. Read by `av_open_pp()` alone, which adds it to `av_pp_init` and `arrears_pp_init` before the floor at 0. Neutral value `0.0` on every point; point 19 carries a correction | `av_open_pp()` |
| `pup_m` | int ≥ 0 | The first paid-up policy month, counted from 1; 0 for never. The model counts on the frame through the core's `event_t`, `t = pup_m − 1`, in `pup_start_mth`: the core's state of a month is `paid_up` from that month on, and `prem_due` and `prem_pp` ask through the core's `prem_flow_share_y`, so no instalment flows from the month of the election on: a policy year that starts at or after it pays no premium, and the policy year it falls in pays, at its start, the share of its instalments due before it (the whole year for an annual payer). `0` on every point | all, derived |
| `bfz_share` | number, 0 to 1 | The share of the contract made paid-up. Neutral value `1.0` on every point | none |
| `reinstate_m` | int ≥ 0 | Policy month of the reinstatement, counted from 1; 0 for never. The premium is paid again from that month, `reinstate_start_mth = reinstate_m − 1`, section "The agreed Wiederinkraftsetzung". Neutral value `0` on every point | `reinstate_start_mth` (section "The agreed Wiederinkraftsetzung") |
| `dyn_rate` | number ≥ 0 | The annual rate of the agreed indexation of the premium. Neutral value `0.0` on every point | none |
| `dyn_end_m` | int ≥ 0 | Last policy month with indexation; 0 for never ending. Neutral value `0` on every point | none |
| `dyn_form` | enum {premium, benefit} | Whether the indexation is set on the premium or on the benefit. Neutral value `premium` on every point | none |
| `dyn_step_form` | enum {annual, triennial} | The rhythm of the indexation steps. Neutral value `annual` on every point | none |
| `topup_m` | int ≥ 0 | Policy month of the top-up, counted from 1; 0 for never. Neutral value `0` on every point | 20 (read by `topup_year()`, section "The agreed Zuzahlung") |
| `topup_amount` | number ≥ 0 | The amount of the top-up. Neutral value `0.0` on every point | 20 (read by `topup_pp()`, section "The agreed Zuzahlung") |
| `topup_effect` | enum {term, benefit, fund, new_slice, prem_buyout, guarantee_new_basis, guarantee_unchanged} | What the top-up raises or changes. Neutral value `benefit` on every point | none |
| `nv_m` | int ≥ 0 | Policy month of the guaranteed insurability increase; 0 for never. Neutral value `0` on every point | none |
| `nv_sum` | number ≥ 0 | The sum or annual annuity of the increase. Neutral value `0.0` on every point | none |
| `nv_end_age` | int ≥ 0 | Age at which the guaranteed insurability ends. Neutral value `0` on every point | none |
| `wd_m` | int ≥ 0 | Policy month of the withdrawal, counted from 1; 0 for never. Neutral value `0` on every point | 20 (read by `wd_year()`, section "The agreed Teilentnahme") |
| `wd_amount` | number ≥ 0 | The amount of the withdrawal. Neutral value `0.0` on every point | 20 (read by `wd_pp()`, section "The agreed Teilentnahme") |
| `call_from_m` | int ≥ 0 | Policy month from which the benefit may be called; 0 for never. Neutral value `0` on every point | none |
| `extend_term_m` | int ≥ 0 | Months by which the *Rentenbeginn* is moved later from the agreed extension of the deferment; 0 for none. Read by `payout_start_mth()` through the core's `deferment_extension_m()`. Neutral value `0` on every point | `payout_start_mth()` |
| `extend_m` | int ≥ 0 | Policy month from which the extension holds; 0 for never. The extension acts only if this month is not past and lies before the agreed *Rentenbeginn*. Read by `deferment_extension_m()`. Neutral value `0` on every point | `payout_start_mth()` |
| `annuitize_share` | number, 0 to 1 | The share of the capital annuitised at *Rentenbeginn*, read on `ann_option = annuity` only: above 0 and below 1 a partial capital (*Teilkapital*), the rest paid as *Kapitalabfindung*; 0 (not set) or 1 the whole capital. On `cash` the share is 0 whatever the column states. Neutral value `0` | `annuitised_share()`, section "The partial capital at *Rentenbeginn*" |
| `change_m` | int ≥ 0 | Policy month of an agreed change of the contract; 0 for never. Neutral value `0` on every point | `prem_freq_changes()` |
| `prem_freq_next` | enum {annual, half_yearly, quarterly, monthly}, or `-` for empty | The premium payment frequency from the change month on. Neutral value `-` on every point | `prem_freq_changes()` |
| `prem_adj_m` | int ≥ 0 | Policy month of a premium adjustment; 0 for never. Neutral value `0` on every point | `prem_gross_level_pp_changes()` |
| `prem_adj_factor` | number > 0 | The factor of the premium adjustment. Neutral value `1.0` on every point | `prem_gross_level_pp_changes()` |
| `transfer_in_m` | int ≥ 0 | Policy month of a transfer in from another provider; 0 for never. Neutral value `0` on every point | none (read by `transfer_in_year()`, section "The agreed Übertragung") |
| `transfer_in_amount` | number ≥ 0 | The amount transferred in. Neutral value `0.0` on every point | none (read by `transfer_in_pp()`, section "The agreed Übertragung") |
| `transfer_out_m` | int ≥ 0 | Policy month of a transfer out to another provider; 0 for never. Neutral value `0` on every point | `transfer_out_rate()`, `exit_other_columns()` (section "The agreed Übertragung out") |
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
| `rf_guar_pp` | number ≥ 0 | The guaranteed annuity factor of the contract, euros of monthly annuity per 10,000 euros of capital; where above 0 it takes precedence over the tariff item `rentenfaktor_guar`, 0 for the factor of the tariff (section "The contract's own guaranteed factor"). Neutral value `0.0` on every point | `rf_guar_pp()` (section "The contract's own guaranteed factor") |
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
| `guarantee_base` | enum {gross, savings} | Whether the guarantee refers to the gross premiums or to the savings part. Neutral value `gross` on every point Read by the core's `guarantee_base()`, by `guar_floor_pp(k)` alone, which on `savings` takes the savings parts `prem_sav_cum_pp(k)` (section "The Beitragsgarantie on the savings parts"). | none |
| `guarantee_scope` | enum {maturity, surrender, call_phase} | When the guarantee holds. Neutral value `maturity` on every point Read by the core's `guarantee_scope()`, which `guar_surr_floor_pp(k)` reads: the guaranteed capital is the floor of the surrender value on `surrender`, and in the call phase on `call_phase` (section "The guarantee before maturity on a surrender"). | none |
| `guar_capital_pp` | number ≥ 0 | The guaranteed capital per policy; 0 for the capital from the guarantee level. Neutral value `0.0` on every point Read by the core's `guar_capital_pp()`: where above 0 the guaranteed capital at the valuation date, `guar_cap_stated_pp` (phase B, block 43). | none |
| `lockin_rule` | enum {none, annual, monthly, plan} | The rule by which gains are locked in. Neutral value `none` on every point Read by the core's `lockin_rule()`, by no formula of the tariff, whose credits are locked in yearly whatever it states. | none |
| `index_month` | int, 1 to 12 | Month in which the index year begins; 1 for an index year that runs with the policy year. Neutral value `1` on every point Read by `index_month()`: a calendar month; with `issue_month` it gives `index_year_offset_m`, the months from the anniversary to the index date (phase B, block 43), at which the account splits each policy year where it is above 0 ("The Indexjahr and the year begun"). | none |
| `index_m_elapsed_init` | int, 0 to 11 | Months of the running index year elapsed at the valuation date. Neutral value `0` on every point Read by `index_m_elapsed_init()`, which raises where it disagrees with the clock; above 0 the *Indexjahr* begun at the valuation date (phase B, block 43). | none |
| `index_ytd_return_init` | number | The index return of the running index year up to the valuation date. Neutral value `0.0` on every point Read by `index_sum` and `index_return_year` in the *Indexjahr* begun (phase B, block 43). | none |
| `elect_w_init` | number, 0 to 1 | The share of the account value that participates in the index in the running index year. Neutral value `1.0` on every point | none |
| `elect_step` | enum {0.0, 0.25, 1.0} | The step in which the share between index and secure interest is elected; 0 for any share. Neutral value `0.0` on every point | none |
| `index_id2` | enum {zero_path, houseidx_vol5, eqidx_vol17}, or `-` for empty | Key of a second index; `-` for none. Neutral value `-` on every point | none |
| `index_share2` | number, 0 to 1 | The share of the account in the index that follows the second index. Neutral value `0.0` on every point | none |
| `index_id_next` | enum {zero_path, houseidx_vol5, eqidx_vol17}, or `-` for empty | Key of the index from the switch month on; `-` for no switch. Neutral value `-` on every point | none |
| `index_switch_m` | int ≥ 0 | Policy month of the switch of the index; 0 for never. Neutral value `0` on every point | none |
| `fx_factor_on` | int, 0 to 1 | 1 where a currency factor applies to the index return, 0 otherwise. Neutral value `0` on every point Read by `fx_factor_on()`, which `fx_adjusted()` reads before it converts the rate and the bound of the index credit with `fx_factor_ann` (`param_tariff_type.csv`; "The currency factor on the index return") | none |
| `guar_sv_table_id` | enum {none, tabelle_a, tabelle_b} | Key of the table of guaranteed surrender values; none for none. Neutral value `none` on every point | none |
| `av_prem_ytd_pp_init` | number ≥ 0 | The premiums and top-ups paid in since the last index date at the valuation date, per policy; they do not take part in the running index year. Neutral value `0.0` on every point Read by `index_base_pp` in the *Indexjahr* begun, which leaves it out of the base (phase B, block 43). | none |
| `av_min_pp_init` | number ≥ 0 | The shadow account of the minimum surrender value at the valuation date, per policy; 0 for the derived one. Neutral value `0.0` on every point Read by `av_min_pp`, which opens at it where it is above 0 (phase B, block 43). | none |
| `sockel_cum_pp_init` | number ≥ 0 | The base amounts of the participation in the valuation reserves credited up to the valuation date, with interest, per policy. Neutral value `0.0` on every point | none |

The rows after the tariff's own columns are the common columns of the schema of the model points (`docs/vorbau.md`; `docs/core.md`, "The schema of the model points"): each of the ten model point tables carries them, the core checks every value against the schema when the table is read, and no formula reads them yet. A row gives the allowed range and the neutral value every shipped point carries, or how the value is derived for the point. The tariff's own columns above them are described in the same form in `schema_columns.csv` of this folder, and the table carries exactly the columns the two descriptions name. The last fourteen rows are the columns of the class that the schema build added beside the tariff's own: each stands at the end of `model_point_table.csv` with its neutral value on every point, is described in `schema_columns.csv` of this folder, is checked on reading and is read by no formula yet. `duration_init` and `prem_term_y`, where these notes name them, are no columns: they are the cells that give the columns `duration_m_init` and `prem_term_m` in the whole years the formulas count in (their rows above).

**The thirteen model points of the tariff.** Between them they cover both premium forms, all four payment
frequencies, both payoff designs, all three index paths, all four election paths, both
*Kapitalwahlrecht* elections, both death-benefit forms, both *Stornoabzug* settings, two in-force
points, four *Rechnungszins* cohorts and four *Garantieniveaus*.

| # | Configuration, in one line |
|---|---|
| 1 | **Anchor.** M 40 → 67, 2 400,00 € a year annually for 27 years, Cap on `eqidx_vol17`, index arm every year, 90 % guarantee at 1,00 % |
| 2 | Anchor with `payoff_form = quote` — the *Partizipationsquote* on the **identical** index path, so the two designs are directly comparable |
| 3 | F 40 → 67, `houseidx_vol5` with `payoff_form = quote` — the volatility-targeted house-index case at a 100 % participation rate |
| 4 | M 35 → 67, **monthly** premiums (32 years) — the *Ratenzahlungszuschlag* at 5 % |
| 5 | F 45 → 67, **quarterly** premiums of 3 600,00 € a year (22 years) |
| 6 | M 50 → **65**, **half-yearly** premiums of 6 000,00 € a year, 80 % guarantee (15 years) |
| 7 | F 55 → 67, ***Einmalbeitrag*** of 50 000,00 €, `ann_option = cash` — a 12-year term, which is also the § 20 Abs. 1 Nr. 6 EStG boundary [REG-R45] |
| 8 | **In-force.** M 40 → 67 at `duration_m_init = 96`, `av_pp_init = 50 000,00 €`, 6 000,00 € a year, 0,90 % cohort rate — **its frame opens at `t = 96`, policy year `k = 8`, and that is its first projected *Indexjahr*, so it reproduces the research file's Examples A and B to the euro** |
| 9 | **Boundary — the guarantee binds.** M 55 → 67, 100 % *Beitragsgarantie*, `zero_path`: every credit is 0,00 € and the terminal capital falls **below** the guarantee |
| 10 | F 40 → 67, `elect_id = switch_at_15` — index arm to policy year 15 (`t ≤ 14`), safe arm thereafter |
| 11 | M 40 → 67, `elect_id = always_safe` — the *sichere Verzinsung* comparator, which reduces the contract to a *klassische Rentenversicherung* |
| 12 | F 30 → 67 (**37 years**, the longest), 1 800,00 € a year, 60 % guarantee, `elect_id = half_half` — a partial election |
| 13 | **In-force, boundary.** M 45 → 67 at `duration_m_init = 48`, `prem_term_m = 144` so premiums stop after policy year 12 (`k = 11`), `rechnungszins = 0,25 %` **equal to the reserve charge**, `death_min_rate = 0`, `surr_charge_on = 0` |
| 14 | **Schema point: keys.** Its `tariff_generation` is the generation of its *Beginnjahr*, as on the point it descends from (it carried `2017` until 2026-11-27). Descends from point 1 and is still computed as point 1: no formula reads the columns it sets; as 1 with `policy_id` = `DE-IDX-0014`, `tariff_id` = `index_tranche`, `tariff_tier` = `kollektiv`, `tariff_line` = `komfort`, `layer` = `direct`, `pension_commitment` = `bolz`, `net_tariff` = `1`, `sales_channel` = `makler`, `collective_id` = `rahmen_a`, `surplus_group` = `gruppe_a`, `special_terms_id` = `sonder_a`, `benefit_exclusion_id` = `ausschluss_a` |
| 15 | **Schema point: contract and slices.** Descends from point 2 and is still computed as point 2: the maintenance expense is the one formula that reads `slice_kind`, through `stamm_factor()`, so on this point it is 0 (the slice is not the *Stammscheibe*) and the other formulas are as for point 2; as 2 with `policy_id` = `DE-IDX-0015`, `contract_id` = `DE-IDX-0002`, `slice_no` = `2`, `slice_kind` = `dynamik`, `increment_basis` = `current`, `host_policy_id` = `DE-IDX-0002`, `coinsurance_share` = `0.5` |
| 16 | **Schema point: persons, ages and dates.** Descends from point 3 and is still computed as point 3: no formula reads the columns it sets; as 3 with `policy_id` = `DE-IDX-0016`, `birth_year` = `1986`, `birth_month` = `9`, `contract_date_offset_m` = `6`, `tax_start_year` = `2026`, `smoker` = `N`, `lives` = `2`, `issue_age2` = `40`, `birth_year2` = `1985`, `birth_month2` = `3`, `sex2` = `M`, `smoker2` = `N`, `joint_form` = `last`, `life2_alive_init` = `0`, `occupation_class` = `BG2`; it states `issue_month` and `main_due_month` = `1`, the values of point 3, since the *Indexjahr* reads the month of issue (phase B, block 43) |
| 17 | **Schema point: benefit and premium.** Descends from point 4 and is still computed as point 4: no formula reads the columns it sets; as 4 with `policy_id` = `DE-IDX-0017`, `sum_assured` = `25000.0`, `policy_term_m` = `240`, `prem_current_pp` = `1260.0`, `prem_employer_share` = `0.5`, `premium_pattern_id` = `steigend_a`, `int_step_id` = `treppe_a`, `payout_plan_id` = `plan_a`, `benefit_schedule_id` = `linear_fallend`, `benefit_scale_id` = `delib_std`, `death_benefit_form` = `none`, `risk_rider_sum` = `10000.0`, `rating_factor` = `1.25`, `rating_add_permille` = `2.5`, `rating_age_shift` = `3`, `rating_end_m` = `60`, `rating_kind` = `medical`, `accident_rider_sum` = `20000.0`, `di_waiver` = `1`, `di_rider_annuity` = `6000.0`, `ci_share` = `0.5`, `care_rider_annuity` = `3000.0`, `survivor_rider_annuity` = `2400.0` |
| 18 | **Schema point: surplus.** Descends from point 5 and is computed as point 5, except that the surplus columns it sets which a formula reads take effect: `term_bonus_pp_init` = `120.0` raises the maturity by the terminal bonus entitlement (`mat_pp`, "The terminal bonus entitlement"), and `bonus_annuity_pp_init` and `bonus_res_pp_init` the allotted bonus annuity; as 5 with `policy_id` = `DE-IDX-0018`, `surplus_use_next` = `index_wahl`, `surplus_switch_m` = `61`, `surplus_use_payout` = `teildynamisch`, `av_sur_pp_init` = `350.0`, `bonus_si_init` = `800.0`, `term_bonus_pp_init` = `120.0`, `bonus_res_pp_init` = `400.0`, `bonus_annuity_pp_init` = `60.0`, `risk_bonus_pct` = `0.25`, `bwr_key_init` = `150.0`, `sockel_pp_init` = `200.0` |
| 19 | **Schema point: status and in-force values.** Descends from point 6 and is still computed as point 6: no formula reads the columns it sets; as 6 with `policy_id` = `DE-IDX-0019`, `claim_status` = `call_phase`, `res_tariff_pp_init` = `4200.0`, `res_claim_pp_init` = `900.0`, `topup_cum_pp_init` = `1000.0`, `prem_rider_cum_pp_init` = `300.0`, `wd_cum_pp_init` = `500.0`, `paid_up_si_init` = `15000.0`, `paid_up_annuity_pp_init` = `480.0`, `paid_up_m_init` = `12`, `reinstate_count_init` = `1`, `arrears_pp_init` = `100.0`, `deferred_prem_pp_init` = `200.0`, `deferral_m_left` = `6`, `deferral_interest` = `1`, `deferral_instalments_left` = `12`, `pause_m_left` = `3`, `pause_m_used_init` = `6`, `pause_effect` = `term`, `loan_pp_init` = `2000.0`, `loan_rate` = `0.04`, `prem_deposit_pp_init` = `1500.0`, `admin_res_pp_init` = `75.0`, `res_topup_pp_init` = `950.0`, `acq_open_pp_init` = `400.0`, `acq_m_left_init` = `36`, `dyn_objections_init` = `2`, `nv_count_init` = `1`, `nv_sum_used_init` = `10000.0`, `claims_count_init` = `1`, `transfer_in_pp_init` = `8000.0`, `transfer_in_guar_pp_init` = `7000.0`, `other_annuity_pp` = `1200.0`, `manual_adj_pp_init` = `-50.0` |
| 20 | **Schema point: agreed future events.** Descends from point 7 and is still computed as point 7: no formula reads the columns it sets; as 7 with `policy_id` = `DE-IDX-0020`, `bfz_share` = `0.5`, `reinstate_m` = `133`, `dyn_rate` = `0.03`, `dyn_end_m` = `240`, `dyn_form` = `benefit`, `dyn_step_form` = `triennial`, `topup_m` = `61`, `topup_amount` = `5000.0`, `topup_effect` = `fund`, `nv_m` = `73`, `nv_sum` = `10000.0`, `nv_end_age` = `50`, `wd_m` = `85`, `wd_amount` = `2000.0`, `call_from_m` = `241`, `extend_term_m` = `60`, `extend_m` = `229`, `annuitize_share` = `0.5`, `change_m` = `49`, `prem_freq_next` = `quarterly`, `prem_adj_m` = `37`, `prem_adj_factor` = `0.9`, `transfer_in_m` = `25`, `transfer_in_amount` = `8000.0`, `transfer_out_m` = `145`, `transfer_allowed` = `0`, `va_m` = `97`, `va_share` = `0.5`, `va_origin` = `1`, `collective_exit_m` = `109`; `pup_m` is that of point 7, `0`, since `pup_start_mth` reads the column |
| 21 | **Schema point: annuity and benefit phase.** Descends from point 8 and is still computed as point 8: no formula reads the columns it sets; as 8 with `policy_id` = `DE-IDX-0021`, `deferment_period_m` = `120`, `ret_month` = `7`, `ret_age_earliest` = `62`, `ret_age_latest` = `72`, `ret_shift_m` = `-12`, `rf_guar_pp` = `27.5`, `rf_guar_share` = `0.5`, `rf_form` = `guar_only`, `rf_int` = `0.0125`, `rf_clause` = `trustee`, `rf_reduced` = `1`, `annuity_guar_pp` = `1800.0`, `guarantee_period_m` = `60`, `guarantee_period_m_next` = `180`, `annuity_death_form` = `capital_less_annuity`, `annuity_term_m` = `240`, `annuity_freq` = `quarterly`, `annuity_freq_next` = `annual`, `annuity_timing` = `arrears`, `annuity_esc_rate` = `0.01`, `survivor_share` = `0.6`, `annuity_pp_init` = `2400.0`, `annuity_sur_pp_init` = `120.0`, `annuity_sur_guar_pp_init` = `60.0`, `annuity_duration_m_init` = `24`, `guarantee_m_left_init` = `36`, `annuity_paid_cum_pp_init` = `4800.0`, `capital_conv_pp_init` = `60000.0`, `payout_arrears_pp_init` = `200.0`, `overpaid_pp_init` = `100.0`, `cover_end_age` = `65`, `prem_end_age` = `60`, `karenz_m` = `6`, `karenz_m_left_init` = `3`, `claim_duration_m_init` = `18`, `claim_pending_m_init` = `4` |
| 22 | **Schema point: funds and guarantee.** Descends from point 9 and is still computed as point 9: no formula reads the columns it sets; as 9 with `policy_id` = `DE-IDX-0022`, `fund_units_init` = `50.0`, `unit_price_init` = `105.0`, `surplus_units_init` = `5.0`, `fund_id` = `fonds_a`, `fund_alloc_id` = `mix_a`, `fund_alloc_next_id` = `mix_b`, `fund_switch_m` = `61`, `rebalancing` = `1`, `glide_rule_id` = `standard`, `units_guard_init` = `20.0`, `unit_price_guard_init` = `102.0`, `guarantee_base` = `savings`, `guarantee_scope` = `surrender`, `lockin_rule` = `annual`; it states `guar_capital_pp` = `0.0`, the value of point 9, since the guaranteed capital reads it (phase B, block 43) |
| 23 | **Schema point: the tariff's own new columns.** Descends from point 10 and is computed as point 10, except that `fx_factor_on` = `1` takes effect: its index return is converted by `fx_factor_ann` in every *Indexjahr* (section "The currency factor on the index return"); as 10 with `policy_id` = `DE-IDX-0023`, `elect_w_init` = `0.5`, `elect_step` = `0.25`, `index_id2` = `houseidx_vol5`, `index_share2` = `0.4`, `index_id_next` = `eqidx_vol17`, `index_switch_m` = `49`, `guar_sv_table_id` = `tabelle_a`, `sockel_cum_pp_init` = `350.0`; it states `index_month` = `1`, `index_m_elapsed_init` = `0`, `index_ytd_return_init`, `av_prem_ytd_pp_init` and `av_min_pp_init` = `0.0`, the values of point 10, since the *Indexjahr* and the shadow account read them (phase B, block 43) |

**The points of the schema build.** Points 14 to 23 were added by the schema build (`docs/vorbau.md`, stage A5). Each descends from one of the points 1 to 10: it carries that point's value in every column a formula reads, a `policy_id` of its own, and values that are not neutral in the new columns of one group of the schema of the model points (`docs/core.md`, "The schema of the model points"), columns the core checks and no formula reads. Its computation is therefore still that of the point it descends from; the computation behind the columns is not built. The values are settings of the build, each chosen within its column's range alone: they need not fit one another or the tariff, and the commit that first computes a column has to set the point right.

---

## State variables

| Variable | Description | Updated |
|---|---|---|
| `proj_len_y()`, `proj_len()` | the number of projected policy years; `12 ×` that, the frame's exclusive end in months | once per model point |
| `k_start()`, `t_start()` | the first projected policy year, `duration_init`; the first projected month, `12 × duration_init` | once per model point |
| `duration(t)`, `policy_year(t)`, `is_anniv(t)`, `index_year_month(t)` | the bridge between the clocks: the 0-based policy year of month `t`, its 1-based label, whether `t` is the year's last month, and which month of the *Indexjahr* it is | derived |
| `age(t)` | attained age in month `t` = `issue_age + duration(t)`; **steps on the anniversary** | annual step |
| `pols_if(t)` | policies in force at time `t`, the **start of month** `t`; `pols_if(t_start()) = pols_if_init()` | monthly recursion |
| `pols_if_at(t, timing)` | the within-month points of the same count: `"BEF_DECR"`, `"AFT_DEATH"`, `"AFT_LAPSE"`; `"AFT_DEATH"` subtracts the month's deaths, and `"AFT_LAPSE"` is the cohort after both decrements and before the maturity, read by `pols_surv_year_end` | within month `t` |
| `pols_surv_year_end(k)` | the survivors of all twelve months of policy year `k` — the population the *Indexjahr* credit is given to | once a policy year |
| `av_pp(k)` | *Deckungskapital* per policy at time `k`, the **start** of policy year `k`; `av_pp(k_start()) = av_open_pp() = max(0, av_pp_init − arrears_pp_init + manual_adj_pp_init)` | annual recursion |
| `av_pp_at(k, timing)` | `"BEF_PREM"`, `"AFT_PREM"`, `"AFT_CHARGE"`, `"AFT_GUAR"`, `"AFT_CREDIT"` | within policy year `k` |
| `av_at(k, timing)`, `av(k)` | the same balances at fund level, `× pols_if(12k)` | within policy year `k` |
| `prem_gross_cum_pp(k)` | cumulative annual-mode premiums paid to time `k`, including `prem_cum_pp_init`; each year adds `prem_gross_paid_pp(k)`, the annual-mode premium times the share of its instalments that flow plus the back payment | annual, non-decreasing |
| `credit_cum_pp(k)` | the ***Höchststandsicherung*** ledger: every index and safe-arm credit made, cumulated | annual, non-decreasing |
| `prem_sav_cum_pp(k)` | cumulative savings parts of the premiums to time `k`: `prem_cum_pp_init` for `k ≤ k_start()`, then each year adds `prem_to_av_pp(k − 1)`, the premium credited to the account after the acquisition and administration charges; read by `guar_floor_pp` only on `guarantee_base` `savings` | annual, non-decreasing where `prem_to_av_pp` is not negative |
| `guar_floor_pp(k)` | the *Beitragsgarantie*, `guar_level × prem_gross_cum_pp(k)`; on `guarantee_base` `savings`, `guar_level × prem_sav_cum_pp(k)` | annual, non-decreasing |
| `guar_cap_pp(k)` | the guaranteed capital, `guar_floor_pp(k) + credit_cum_pp(k)` | annual, non-decreasing |
| `av_min_pp(k)`, `av_min_pp_at(k, timing)` | the shadow *Deckungskapital* on a **five-year** acquisition-cost spread, with the same within-year timings — the § 169 Abs. 3 floor [REG-R28] | annual recursion |
| `index_base_pp(k)` | `G(k)`, the participating capital of the *Indexjahr* of policy year `k` = `av_pp(k)`, **before** that year's premium | annual |

There is **no unit account, no unit price and no fund value** anywhere in this model, and that is a
product fact rather than a simplification: the capital is in the *Sicherungsvermögen* [REG-R7] and the
policyholder's claim is measured in euros. There is likewise **no paid-up sub-population**: German lapse
is a three-way decrement [REG-R28] and the reference implementation models surrender only (below).

---

## Assumption inputs

Three classes are distinguished. **(a)** is contractual or statutory and is cited; **(b)** is the
insurer's current discretionary scale, redetermined annually; **(c)** is the modeller's view of
experience. On this product classes (b) and (c) carry almost the whole result, and **every entry in
both is [std]** — not because retrieval established nothing, but because no shipped level was
changed on the strength of what it established; `model.md` records each comparison.

### The tariff generations

`generation_table.csv` lists the generations of the tariff, each a value of the shared list
`tariff_generation`, with the window of issue years it was sold in (`first_issue_year` to
`last_issue_year`) and its *Rechnungszins* (`rechnungszins`), every row with the provenance
`decision of the owner, 2026-11-27`. The windows follow one another without a gap or an overlap,
and a generation's rate is at or below the *Höchstrechnungszins* of every issue year of its window;
the generations start with the market start of the class, and a tariff runs on until a falling
*Höchstrechnungszins*, a change of law or a change of table forces a new one. The class is sold from about 2007, so its first generation is `2007`.

| Generation | Issue years | *Rechnungszins* |
|---|---|---|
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

### (a) Contractual / guaranteed elements (cited)

| Input | Value / rule | Basis |
|---|---|---|
| Guaranteed rate `i_g` | `rechnungszins`, a model-point column; **1,00 %** for a contract written in 2025–2026, 0,90 % for a 2017–2021 cohort, 0,25 % for 2022–2024 | [R7] [R18] [REG-R14] [REG-R15] |
| Payoff, Cap form | `max( Σ_{m=1..12} min(r(t,m), C(t)), 0 )` — capped above, **not floored below**, summed **not compounded**, the floor on the year | mechanic firm [S2] [S5]; levels **[std]** |
| Payoff, *Quote* form | `max( q(t) × (Π_m (1 + r(t,m)) − 1), 0 )` | mechanic firm; level **[std]** |
| Base of the participation | `G(t) = av_pp(k)`, the capital at the start of the *Indexjahr*, **before** that year's premium | **confirmed by clause** — [S2] Ziffer 3.3 Absatz 2 e), [S7] § 3 Ziffer 2; spec footnote 14 |
| *Höchststandsicherung* | a credit, once made, is permanently added to the guaranteed capital and enters `G` of every later year | mechanic firm |
| Guarantee at *Rentenbeginn* | `max( av_pp(n), guar_level × prem_sum_paid + credit_cum_pp(n) )`, the time-`n` values; **not** an annual guaranteed rate on the reserve | [R11] [R12]; composition **[std]** |
| Death benefit | `max( av_pp_at(k,"AFT_GUAR"), death_min_rate × beitragssumme() )` — the account **excluding the running *Indexjahr***, floored at 50 % of the *Beitragssumme* | shape [S7] § 1 Ziffer 5 (*Policenwert*, min. 90 % of premiums), **not** [S9], whose default is no death benefit at all; floor **[std]** [R14] [REG-R45] |
| Surrender value | `max( av_pp_at(k,"AFT_GUAR"), av_min_pp(k) ) × (1 − stornoabzug_rate × surr_charge_on)` | [R2] [REG-R28]; level **[std]** |
| § 169 Abs. 3 floor | the *Deckungskapital* with acquisition costs spread evenly over the **first five contract years** | [R2] [REG-R28] |
| *Höchstzillmersatz* | acquisition charge capped at **25 ‰** — "Der Zillmersatz darf 25 Promille der Summe aller Prämien nicht überschreiten", DeckRV § 4 Abs. 1 — for the generations 2007, 2012 and 2013 (issue 2007 to 2014) at **40 ‰**, the level before the cut of 1 January 2015, through the tariff's own cap `charge_acq_cap_bsum_once` (`param_keyed.csv`) | [R7] [REG-R16] [REG-R20] |
| No credit in the year of exit | death, surrender and (for the year's decrements) the terminal year forfeit the running *Indexjahr* | **confirmed by clause** — [S2] Ziffer 3.3 and 9.2, [S7] § 3 Ziffer 5; spec footnote 18 |
| *Ratenzahlungszuschlag* | annual 1,000; half-yearly 1,020; quarterly 1,030; monthly 1,050 | **[std]** |
| *Rentenfaktor* | `max(rentenfaktor_guar, rentenfaktor_curr)`, **25,00 €** per 10 000 € per month | chassis fact; level **[std]** |
| *Selbsttötung* | three-year exclusion; **not modeled** — the death benefit is a return of capital, so it is close to inoperative | [R6] [REG-R26] |

### (b) Insurer-discretionary current elements (snapshot; redetermined annually)

| Input | Value | Basis |
|---|---|---|
| Declared surplus rate `b` = the option budget | **2,50 %** a year of `G`, level over the projection | **[std]** (1) |
| Monthly Cap `C` | **3,00 %** on `eqidx_vol17` and `zero_path`; **6,00 %** on `houseidx_vol5` | **[std]** (2) |
| *Partizipationsquote* `q` | **60 %** on `eqidx_vol17` and `zero_path`; **100 %** on `houseidx_vol5` | **[std]** (2) |
| *Mindest-Cap*, minimum budget | **none** — neither appears in either retrieved AVB, and both instead exclude the participation for a year in which the guarantee binds | [S2] Ziffer 3.5, [S7] § 2 Ziffer 1; spec footnote 17 |
| Current *Rentenfaktor* | **25,00 €**, equal to the guaranteed factor in the base run | **[std]** (3) |
| *Stornoabzug* | **2 %** of the base surrender value | **[std]**, spec footnote 27 |
| Cap announced before the election deadline | **yes** — parameters notified at least 3 weeks before the *Indexstichtag*, election due 7 days before | [S2] Ziffer 3.1; spec footnote 16 |

1. The declared rate **is** the option budget [R8] [REG-R18]. **It sits below the 2026 evidence**:
   Assekurata's survey puts the index-segment average at **3,07 %** and classic private annuities at
   2,62 % [R20] [REG-R53], and Stuttgarter publishes 2,16 % for its own safe arm [S8]. The value is a
   shipped input and is not changed in a provenance pass; the effect is a proportional understatement
   of every index credit. The retrieved AVB also define the budget more widely than the model does —
   the declared surplus **plus** the year's minimum share of the *Bewertungsreserven*, and at Allianz
   net of *Verwaltungskosten* ([S2] Ziffer 3.3 Absatz 1, [S7] § 3 Ziffer 9) — so `opt_budget_pp` is a
   lower bound on the contractual budget in two independent ways. **Holding it
   level is the strongest simplification in this file.** In reality the rate moves with the investment
   result and with the *Zinszusatzreserve* releases behind it [REG-R17]; and the feedback from the
   *Garantieniveau* through the asset mix to the declared rate — the whole design logic of *Neue
   Klassik* — is **not modeled at all**, so model point 9's 100 % guarantee credits the same declared
   rate as the anchor's 90 %, which a real insurer would not do.
2. **One carrier-published cap level is now on record — Allianz's illustrative 3,2 % [S5] — but no
   market panel is** [R21]. The Cap and the budget are **not independent parameters**, and the AVB says
   so: it is set annually on quotes from several financial institutions, given the surplus, the
   *Bewertungsreserven* *Sockelbetrag*, volatility and the index's dividend yield [S2] Ziffer 3.3
   Absatz 2 b). Concretely: the Cap is the level at which the option strip costs the budget. The
   research file's own arithmetic, at monthly `μ = 0,60 %` and `σ = 5,00 %`, gives an expected annual
   credit of about **2,97 %** against a 2,50 % budget with a **65 %** probability of a zero year; under
   a risk-neutral drift on a price index it prices the same strip at about **1,7 % of `G`**, *below*
   the 2,50 % budget — so the shipped pair (3,00 %, 2,50 %) is **not mutually consistent**, and at that
   volatility a 2,50 % budget would buy a cap somewhat **above** 3,00 %. The model therefore publishes a
   diagnostic, `index_budget_ratio()` = total index credits ÷ total option budget over the projection,
   and the worked example reports it. **A value far from 1 means the pair is off**, and the sensitivity
   section says which way.
3. Setting the two factors equal keeps the max-of-two rule exercised by a test rather than by the base
   path, so a reader can see that the rule is implemented without the base run depending on it.

### (c) Behavioural / experience assumptions (the modeller's view)

**Every input in this class is [std].** No German insurer publishes a mortality basis, a lapse rate, an
expense loading or an election distribution for this product, and no index-specific *Stornoquote* exists
at all.

**Mortality.** The market-standard bases are proprietary: **DAV 2008 T** for death cover and **DAV
2004 R**, a *Generationentafel* in attained age **and calendar year**, for every annuity promise
[REG-R48] [REG-R49]. They are the Deutsche Aktuarvereinigung's property, **are not public and are not
redistributed here**. The product ships no mortality table: its death rates come from the core's table
factory (`docs/core.md`, "The table factory"). The death rates **before *Rentenbeginn*** (the
accumulation) are those of the table `dav2008t_proxy`, the tariff's choice in the row `mort_table` of
`param_tariff_type.csv`: a **[std] first-order proxy of DAV 2008 T** on the law of Makeham, distinct by
sex, whose parameters are rows of `core/Core/Data/param_tables.csv`:

    q(M, x) = 0.00022 + 2.8820182383e-05 × 1.10^x,    q(F, x) = 0.00016 + 2.1653029589e-05 × 1.10^x,
    ages 0 … 120, capped at 1, q = 1 at 120

The generation `2007` (issued 2007 to 2011) is the exception: the table of its accumulation deaths is
`dav1994t_proxy`, the **[std] first-order proxy of DAV 1994 T**, the table in force when its contracts were
concluded, chosen by the row `mort_table,2007,-,-,dav1994t_proxy,0,1.0` of `param_table_keys.csv`
(`docs/core.md`, "The keyed table access"); its parameters are the rows `dav1994t_proxy_*` of
`core/Core/Data/param_tables.csv`. The first order and the best estimate read the same table, so
`mort_be_factor` applies to it as well. The generations 2012 on keep `dav2008t_proxy`, and the annuitants
in payment are not affected (below).

The best estimate is `mort_be_factor = 0,75` times the table rate on the model point's own sex, the
step from the first-order table to the second order (the first-order margin of DAV 2008 T is 34 %,
`1 / 1,34 = 0,75`), also a row of `param_tariff_type.csv`:

    mort_rate(t) = 0.75 × q(sex, x(t))        mort_rate(0) = 0.75 × 0.00152438 = 0.00114328 for a man of 40

The table is anchored at `q(M, 37) = 0.0012`, a Setzung of the proxy; the worked example below is
computed on it and is recomputed if the table or the factor changes. The death table is a **period**
table with no selection effect, and it governs deaths before *Rentenbeginn* only. Neither property
matters much there, because **mortality in this model is a timing assumption, not an amount assumption**
— the death benefit is the account value with a floor.

**The annuitants in payment.** From *Rentenbeginn* (`payout_t()`) the annuitants do not die on the death
table. They die on the **Rententafel**, the row `annuity_mort_table` = `dav2004r_proxy` of
`param_tariff_type.csv`: a **[std] first-order proxy of DAV 2004 R**, a *Generationentafel* read at the
attained age and at the year of birth (`birth_year`), so that the mortality trend by year of birth is in
the table; the table is the core's, the rows of its proxy are in `core/Core/Data/param_tables.csv`
(`dav2004r_proxy_*`), and it ends at the same age as the death table, 121, so the frame is as long as
before. The best estimate in payment is the Rententafel times `annuity_mort_be_factor = 1,0`, the
neutral value, so the proxy is the best estimate and no further factor steps it. Where
`mort_tariff_unisex` is 1 the rate is the unisex blend of both sexes, the male share
`unisex_mix_male = 0,5`, as in the paragraph below. The current *Rentenfaktor* (`rf_curr()`), the reserve
in payment and the end of the frame read this table. The proxy is not the table itself, so the
*Rentenfaktor* stays a **[std]** input rather than a computed one: DAV 2004 R is the Deutsche
Aktuarvereinigung's property, not public and not redistributed here [REG-R49].

**The first-order rate, unisex or own sex.** The reserve's tariff rate (`res_mort_tariff_mth`) and the annuity role's rate in the current *Rentenfaktor* and in the reserve in payment (`annuity_mort_rate_of`) are read by the choice `mort_tariff_unisex()`. It is the unisex blend of the two sexes, with the male share `unisex_mix_male = 0,5`, for the generations 2013, 2015, 2017, 2022 and 2025 and for the neutral value. For the generations 2007 and 2012, issued before the unisex date of 21 December 2012, it is the table of the insured's own sex. The item is `mort_tariff_unisex` = `1` in `param_tariff_type.csv` and the rows `-,2007,mort_tariff_unisex,0` and `-,2012,mort_tariff_unisex,0` in `param_keyed.csv` (decision of the owner, 2026-11-30). The best estimate `mort_rate(t)` and the payout's best-estimate rate read the own sex in every generation, as before; the generations 2013 and later keep the unisex blend.

**The second life of the survivor's annuity.** Where the contract pays a *Hinterbliebenenrente* (`survivor_share` above 0, `lives` = 2 and `life2_alive_init` = 1, `has_survivor()`), the second life is a *Leibrente* on its own life and stands on the **annuitant role**, the Rententafel of the tariff's `annuity_mort_table` = `dav2004r_proxy`, as the insured does once in payment. It is not on the death table's second decrement order `mort_rate_mth2`. Its monthly rate `survivor_mort_rate_mth2(t)` is the geometric twelfth of the Rententafel's annual rate on the second life's own sex, its year of birth (`birth_year2`) and its attained age (`age2(t)`), times `survivor_be_factor()`, which the Indexpolice overrides with its item `annuity_mort_be_factor` = `1,0`, the same neutral step as the annuitants' in payment. `prob_alive2_annuity(t)` is the probability that the second life is alive at the start of month t on that rate, read off `survivor_alive_values()`, and the survivor's instalments take it. A contract without a survivor's annuity reads none of these values, and nothing in its figures changes.

**Lapse.** The GDV publishes one market-wide *Stornoquote* by count for all *Hauptversicherungen*
together — **2,56 % in 2023, 2,51 % in 2022** — with **no product split, no duration split and no index
line at all** [R19], so the two irreconcilable market-wide figures this note previously weighed against
each other are not the published series; the published series is a single number that cannot be
disaggregated. **No index-specific rate exists**, and none is derivable: the tag stays because the only
retrievable statistic is aggregated past the level the model needs. BaFin adds a supervisory
observation but no figure — some products stand out with "sehr hohen Stornoquoten … speziell in den
ersten Jahren nach Vertragsabschluss", which is a comment on the shape delib models rather than a
calibration of it [R17]. The research file's own **[std]** is a level 3 % a year. delib refines that
to a duration shape, because a shape flat in duration ignores the strongest single driver of German
surrender behaviour — the **duration-12 and age-62 double threshold** of § 20 Abs. 1 Nr. 6 EStG, at
which only half the *Unterschiedsbetrag* becomes taxable and at the personal rate rather than by final
withholding [R14] [REG-R45]:

| Policy year (`t + 1`) | 1–2 | 3–11 | **12** | 13 … n−1 | **n** |
|---|---|---|---|---|---|
| Index `t` | 0–1 | 2–10 | **11** | 12 … n−2 | **n−1** |
| `lapse_rate_base(t)` **[std]** | 5 % | 3 % | **6 %** | 2 % | 2 % |
| `lapse_rate(t)` applied | 5 % | 3 % | 6 % | 2 % | **0 %** |

`lapse_table.csv` is keyed on the model's own 0-based **policy year**, read through `duration(t)`, so its
first row is `k = 0` and the tax step sits at `k = 11`. The mean over the anchor's 27 years is about **2,6 %**, so the level stays inside the
research file's **[std]** while the shape carries the tax threshold. **In the final period the applied
rate is zero [std]**: the end of period `n − 1` is *Rentenbeginn*, so a lapse and a maturity are the
same event at the same instant, and the whole surviving cohort is booked as a maturity. Unlike frlib's term
product, where the two paid the same nothing, **here they pay different amounts** — the surrender value
carries the *Stornoabzug* and forfeits the running *Indexjahr*, the maturity value carries neither and
takes the guarantee floor — so this convention moves real money and is not merely a bookkeeping split.

**A behavioural incentive the annual grid quietly assumed away, and the monthly grid does not.** With
no credit in the year of exit, the product rewards surrendering just **after** an *Indexjahr* end and
penalises surrendering just before one. An annual grid put every exit at a year end and so implicitly
gave each the favourable date; here a surrender in month 7 of an *Indexjahr* is a row of the frame and
the eleven unfavourable months are as real in the projection as the twelfth. What is still **not**
modelled is a behavioural response to the incentive — the surrender rate is unconditional — and that
remains a stated model risk. The premise is a clause rather than an assumption: both retrieved AVB credit the participation only at the start of the following *Indexjahr*
and neither refunds the unspent budget on a mid-year exit ([S2] Ziffer 3.3 and 9.2, [S7] § 3 Ziffer 5).
Allianz's AVB also has an incentive of its own that delib does not model: the *Stornoabzug* falls away
in the last year of the *Aufschubdauer* and in the last seven where the insured is at least 55 and the
contract at least ten years old, which pushes surrender towards the end of the term rather than towards
an *Indexjahr* boundary.

**The *Wahlrecht* election path is the behavioural assumption unique to this product.** It is a
policyholder election, so it belongs in class (c) and not in class (b). Real policyholders in this
family are widely believed to be inert — to elect once and never revisit — which if true makes the
annual right far less valuable than its description suggests; **no election distribution is
established** [unverified], and none is published: the AVB prescribe the mechanism, not the take-up.
What the AVB do settle is the **default on inertia**, and it is not neutral. R+V's contract "nimmt
grundsätzlich an der Indexpartizipation teil" [S7] § 2 Ziffer 1, so silence keeps the policyholder in
the index arm. Allianz's default is a two-branch rule: the previous split rolls over if index
participation was at least 50 %, but a contract at 25 % or 0 % — or one for which the participation was
excluded — is moved **to 50 % index participation** on silence, with the split across indices taken from
what other IndexSelect policyholders with the same *Indexstichtag* most often chose [S2] Ziffer 3.2.
**delib's `w` paths are exogenous and model neither default**, which for a book-level projection is a
real simplification: an inert population does not stay where it was put. Four **[std]** paths are
shipped: `always_index` (`w = 1`, the base run, because a base run in the safe
arm would reduce the product to `RV_DE_S`), `always_safe` (`w = 0`), `half_half` (`w = 0,5`) and
`switch_at_15` (`w = 1` through policy year 15, i.e. `t ≤ 14`, then 0).

**Expenses (insurer outgo) and contractual charges (deductions from the account).** These are two
different things and the model keeps them apart: a charge reduces the policyholder's *Deckungskapital*,
an expense is the insurer's cash outgo in `net_cf`. All levels **[std]**.

| Input | Value | Note |
|---|---|---|
| Acquisition charge `charge_acq_bsum_once` | 2,5 % of the *Beitragssumme*, spread over `acq_spread_years = 5` premium-paying years, a row of `param_tariff_type.csv`; 4,0 % for the generations 2007, 2012 and 2013 (`param_keyed.csv`) | at the *Höchstzillmersatz* [REG-R16] |
| Cap of the acquisition charge `charge_acq_cap_bsum_once` | `0.0` in `param_tariff_type.csv`, no own cap, so the core's `zillmer_cap_bsum` (25 ‰) holds; 4,0 % for the generations 2007, 2012 and 2013 (`param_keyed.csv`) | read by `acq_charge_cap_bsum()`, which both acquisition charge profiles use |
| Acquisition expense `expense_acq_bsum_once` | 2,5 % of the *Beitragssumme*, a row of `param_tariff_type.csv`, incurred **in full at inception**; 4,0 % for the generations 2007, 2012 and 2013 (`param_keyed.csv`); 0,5 % (`expense_acq_direkt_bsum_once`, read by `expense_acq_base_bsum()`) on `sales_channel` = `direkt` that is not a *Nettotarif*; 0,5 % (`expense_acq_net_bsum_once`, read by `expense_acq_base_bsum()`) on a *Nettotarif* in every generation and channel | the *Zillmer* strain: paid out at once, recovered over five years |
| Acquisition charge on a *Nettotarif* | 0 (`charge_acq_base_bsum()`) in every generation and on every sales channel, the keyed cap of the generations included, so no *Abschlusskosten*, no makler surcharge and no running acquisition charge | task Nettotarif; [std] |
| Acquisition charge on `direkt` | 0 (`charge_acq_base_bsum()`) on `sales_channel` = `direkt` that is not a *Nettotarif*; the charge is `min(charge_acq_bsum_once, acq_charge_cap_bsum())` elsewhere | task Vertriebsweg direkt; [std] |
| Verwaltungskosten-Aufschlag `acq_run_prem_direkt` | 2,5 Prozentpunkte, a row of `param_tariff_type.csv`, added to `β` on `sales_channel` = `direkt` that is not a *Nettotarif* (`charge_admin_prem_rate()`), so `β` = 5,5 % there | task Vertriebsweg direkt; [std] |
| Acquisition charge on an agreed *Zuzahlung* `charge_acq_sp_once` | 2,5 % of the amount paid in, a row of `param_tariff_type.csv`, read by `topup_cost_pp()`; 0 on a *Nettotarif* | taken from the account at the start of the year of the payment, paid to no column; a charge, not an expense; decision of the owner, 2026-12-01 |
| *Amortisationszuschlag* `charge_acq_makler_bsum_once` | 1,5 % of the *Beitragssumme* on `sales_channel` = `makler` that is not a *Nettotarif*, else 0; a row of `param_tariff_type.csv`, read by `charge_acq_makler_bsum()` | added to the acquisition charge **outside** `acq_charge_cap_bsum()`, on the same years (at once on a single premium), in the account and in the § 169 shadow account alike [std] (task Vertriebsweg makler) |
| Aufschlag auf die Abschlusskosten `expense_acq_makler_bsum_once` | 1,5 % of the *Beitragssumme* on the same points, else 0; a row of `param_tariff_type.csv`, read by `expense_acq_makler_bsum()` | added to `expense_acq_bsum_once` at inception, so the insurer's acquisition outgo rises by the amount the charges recover [std] (task Vertriebsweg makler) |
| Premium charge `β` (`charge_admin_prem_inst`) | 3 % of each gross premium collected, a row of `param_tariff_type.csv`; 5,5 % on `sales_channel` = `direkt` that is not a *Nettotarif* (`acq_run_prem_direkt` added, `charge_admin_prem_rate()`) | *Verwaltungskosten* |
| Reserve charge `γ` (`charge_admin_av_ann`) | 0,25 % a year of the post-premium balance, a row of `param_tariff_type.csv`; **0,35 %** (`charge_admin_pup_av_ann`, a row of `param_tariff_type.csv`) in a policy year in which the contract is premium-free (`is_prem_paid_up(12 k)`, read by `charge_admin_av_rate(k)`), in the account and in the § 169 shadow account alike | *Verwaltungskosten* |
| Maintenance expense | 36,00 € per policy a year (`expense_admin_pp_ann`, a row of `param_tariff_type.csv`), inflating at `expense_infl` = 2,0 %, an item of the core file `param_core.csv`; borne once per contract, on the *Stammscheibe* only (`stamm_factor()`, 1 where `is_stamm_slice()` holds, else 0) | *Stückkosten* |
| Claim expense | **none** — not modeled | no source, and immaterial beside the benefit |

The charge income (`β` plus `γ` plus the amortised acquisition charge) and the expense outgo are
deliberately of the same order, so the *Kostenüberschuss* is small. **The model does not close the
MindZV loop**: it does not compute a cost result, take 50 % of it and add it to the declared rate
[REG-R18]. The declared rate is exogenous, and a user who changes the expense assumptions changes
`net_cf` without changing the surplus the policyholder receives. That is a stated limitation, not an
oversight.

**The net tariff (task Nettotarif).** On a point with `net_tariff` = 1, `is_net_tariff()` is true and the
tariff levies **no** acquisition charge in any generation and on any sales channel: `charge_acq_base_bsum()`
is 0, and so are the *Amortisationszuschlag* and its expense surcharge, in the account and in the § 169
shadow account alike. The insurer's actual acquisition expense is 5 ‰ of the *Beitragssumme* at inception,
`expense_acq_net_bsum_once`, in every generation, in place of `expense_acq_bsum_once` and its keyed rows.
The *Verwaltungskosten* stay as they are: `β` is 3 % (no direct-sales rise, which does not apply to a net
tariff), `γ` and the *Stückkosten* are unchanged, and the *Stornoabzug* is unchanged. The expense is not
recovered by any charge, the same as on `direkt`; that is the rule, not an error. The rate is a row of
`param_tariff_type.csv`, read through `param()` by `expense_acq_base_bsum()`, which reads `is_net_tariff()`
and never the model point column. No check cell is changed. On `net_tariff` = 0, every point of the shipped
product, nothing changes and no error is raised.

**The sales channel `makler` (task Vertriebsweg makler).** On a point with `sales_channel` = `makler`
that is not a *Nettotarif* (`net_tariff` = 1 switches the rule off, and the net tariff goes first), the
tariff levies an *Amortisationszuschlag* of 15 ‰ of the *Beitragssumme* on top of its acquisition charge,
in the same premium-paying years as that charge and at once on a single premium. The insurer's own
acquisition expense rises by the same 15 ‰ at inception. Both rates are rows of `param_tariff_type.csv`
and are read through `param()` by the two cells `charge_acq_makler_bsum()` and `expense_acq_makler_bsum()`,
which read `sales_channel()` and `is_net_tariff()`, never the model point column. The surcharge is outside
the *Höchstzillmersatz* cap, so the makler charge can exceed 25 ‰ on the tariff's own charge line; the
statutory reading of that is not settled here. It enters the account and the § 169 shadow account by
the same amount, so the account roll-forward and the surrender floor move together. On `standard` and
`direkt` points, and on every shipped point, nothing changes and no error is raised.

**The sales channel `direkt` (task Vertriebsweg direkt).** On a point with `sales_channel` = `direkt` that is
not a *Nettotarif* (`net_tariff` = 1 switches the rule off, and the net tariff goes first), the tariff levies
**no** acquisition charge: `charge_acq_base_bsum()` is 0, in the account and in the § 169 shadow account alike.
Instead the rate of the premium-based *Verwaltungskosten* `β` rises by `acq_run_prem_direkt` = 2,5 Prozentpunkte,
from 3 % to 5,5 %, over the whole premium-paying term (on a single premium, on that premium). The insurer's
actual acquisition expense is 5 ‰ of the *Beitragssumme* at inception, `expense_acq_direkt_bsum_once`, in every
generation, in place of the 2,5 % (and the keyed 4,0 %) of `expense_acq_bsum_once`, because the sale carries no
commission. The rates are rows of `param_tariff_type.csv`, read through `param()` by the cells
`charge_acq_base_bsum()`, `expense_acq_base_bsum()` and `charge_admin_prem_rate()`, which read `sales_channel()`
and `is_net_tariff()`, never the model point column. The Zillmer strain is therefore not recovered by any charge
on a `direkt` point; that is the rule, not an error. No check cell is changed. On `standard` and `makler`
points, and on every shipped point, nothing changes and no error is raised.

---

## Cash flow components and recursions

### Notation (defined once, used throughout)

| Symbol | Cells | Meaning |
|---|---|---|
| `t` | — | the 0-based **month** index, `t = t₀ … 12n−1`; `t₀ = t_start() = 12·duration_init` |
| `k` | `duration(t)` | the 0-based **policy year**, `t // 12`; `k₀ = k_start() = duration_init`, `n = proj_len_y() = ret_age − issue_age`; the contractual policy year is `k + 1`. Every annual construction below takes `k` |
| `m(t)` | `index_year_month(t)` | which month of its *Indexjahr* `t` is, 1-based: `t % 12 + 1` |
| `x(t)` | `age(t)` | attained age in month `t` = `issue_age + duration(t)`, stepping on the anniversary |
| `l(t)` | `pols_if(t)` | policies in force at time `t`, the start of **month** `t`; `l(t₀) = pols_if_init()` |
| `φ` | `prem_freq_load_mth(12 k)` | the *Ratenzahlungszuschlag* multiplier of the frequency in force in the first month of policy year `k` (`prem_freq_load()` where no change of the frequency is agreed) |
| `P_b(k)`, `P(k)` | `prem_gross_pp(k)`, `prem_pp(k)` | the annual-mode premium due in policy year `k`; the amount actually paid, `P_b(k)·φ·s(k) + N(k)`, in the first month of that year, `s(k)` the core's `prem_flow_share_y(k)`, the share of the year's instalments due in a month in which the premium flows, and `N(k)` the back payment `prem_back_paid_pp(k)`, 0.0 |
| `BS` | `beitragssumme()` | *Beitragssumme* = `Σ_k P_b(k)` over the whole contract, **on the annual-mode premium**: the core's `beitragssumme_prem()` × `beitragssumme_years()`, on the core's cell `prem_gross_level_pp()`, the read of the column, 1 year for an *Einmalbeitrag* |
| `α(k)`, `α₅(k)` | `prem_charge_acq_pp(k)`, `prem_charge_acq_min_pp(k)` | the acquisition charge on the tariff spread and on the five-year spread |
| `β·P(k)` | `prem_charge_adm_pp(k)` | the premium-based administration charge |
| `P⁺(k)` | `prem_to_av_pp(k)` | the premium credited to the account, `P(k) − α(k) − β·P(k)` |
| `A(k)` | `av_pp(k)` | *Deckungskapital* per policy at time `k`, the start of policy year `k` |
| `γ`, `F(k)` | `charge_admin_av_ann`, `charge_admin_pup_av_ann` while premium-free, `charge_admin_av_rate(k)`, `av_charge_pp(k)` | the reserve charge rate; the amount charged, `γ·(A(k) + P⁺(k))` |
| `i_g`, `I(k)` | `rechnungszins`, `guar_int_pp(k)` | the guaranteed rate; the guaranteed interest, `i_g·av_pp_at(k,"AFT_CHARGE")` |
| `G(k)` | `index_base_pp(k)` | the participating capital of the *Indexjahr* of policy year `k` = `A(k)` |
| `b(k)`, `w(k)` | `surplus_rate(k)`, `elect_index(k)` | the declared surplus rate; the fraction of it directed to the index arm |
| `r(k,m)`, `C(k)`, `q(k)` | `index_return(k, m)`, `index_cap(k)`, `index_quote(k)` | the month's index return; the monthly Cap; the *Partizipationsquote* |
| `r(t)` | `index_return_mth(t)` | the same return read on the monthly frame, `r(duration(t), index_year_month(t))` |
| `min(r, C)` | `index_return_capped_mth(t)` | the month's capped return, on the frame |
| `S(k)` | `index_sum(k)` | `Σ_{m=1..12} min(r(k,m), C(k))` |
| `Y(k)` | `index_return_year(k)` | `Π_{m=1..12}(1 + r(k,m)) − 1`, the compounded raw year return |
| `ρ(k)` | `index_credit_rate(k)` | the *Indexrendite*: `max(S(k), 0)` in the Cap form, `max(q(k)·Y(k), 0)` in the *Quote* form, `max(f·q(k)·Y(k), r_min)` in the `quote_min_return` form, converted by `fx_adjusted` where `fx_factor_on` = 1 |
| `X(k)`, `U(k)` | `index_credit_pp(k)`, `surplus_credit_pp(k)` | the *Indexgutschrift* `ρ(k)·w(k)·G(k)`; the safe-arm credit `(1−w(k))·b(k)·G(k)` |
| `B(k)` | `opt_budget_pp(k)` | the option budget, `w(k)·b(k)·G(k)` |
| `K(k)` | `credit_cum_pp(k)` | the *Höchststandsicherung* ledger, `Σ_{u<k} (X(u) + U(u))` |
| `Π(k)`, `Γ(k)` | `prem_gross_cum_pp(k)`, `guar_cap_pp(k)` | cumulative annual-mode premiums paid; the guaranteed capital, `guar_level·Π(k) + K(k)` |
| `q_d(t)`, `w_l(t)` | `mort_rate(t)`, `lapse_rate(t)` | the **annual** death and surrender rates of the policy year `t` falls in |
| `q^m_d(t)`, `w^m_l(t)` | `mort_rate_mth(t)`, `lapse_rate_mth(t)` | the **monthly** rates the recursion applies, each `1 − (1 − r)^(1/12)` |
| `D(k)`, `V(k)`, `M(k)` | `db_pp(k)`, `cv_pp(k)`, `mat_pp(k)` | the death benefit, the surrender value, the benefit at *Rentenbeginn* (non-zero only at `k = n−1`) |

`q_d` and `w_l` are dimensionless annual probabilities and `q^m_d`, `w^m_l` their geometric twelfths;
every other quantity above is EUR per policy, and the aggregate of any per-policy amount is that
amount times the count it is struck on.

### The premium

    P_b(k) = prem_gross_level_pp_mth(12 k)  the contractual amount of the year's first month: prem_gross_level_pp
             in every policy year, unless an agreed premium adjustment holds from that month (below)
    due(k) = k < prem_term_y      (level form: policy years 1 … prem_term_y);  k = k₀ only  (single form)
    P(k)   = P_b(k) · φ(k) · s(k) + N(k)   where due(k), N(k) otherwise; φ(k) = prem_freq_load_mth(12 k), s(k) = prem_flow_share_y(k), N(k) = prem_back_paid_pp(k) = 0.0
           due(k) holds only where s(k) > 0: a year whose instalments all fall in months without premium makes none payable
    α(k)   = ( charge_acq_base_bsum() + charge_acq_makler_bsum() ) · BS / min(acq_spread_years, prem_term_y)   for
             k < min(acq_spread_years, prem_term_y), i.e. the first that many premium-paying
             years, 0 afterwards; charge_acq_base_bsum() is 0 where net_tariff = 1 in any
             generation and channel, and charge_acq_makler_bsum() is 0 unless sales_channel = makler
             and net_tariff = 0, and sits outside the cap
    α₅(k)  = the same with acq_spread_years replaced by 5, unconditionally
    P⁺(k)  = P(k) − α(k) − charge_admin_prem_rate() · P(k)      charge_admin_prem_rate() = charge_admin_prem_inst (+ acq_run_prem_direkt on direkt)
    Π(k+1) = Π(k) + P_b(k) · s(k) + N(k), P_b(k) · s(k) only where due(k),      Π(k₀) = prem_cum_pp_init

    prem_due(t) = ( t mod 12 == 0 ) and due(duration(t))     the first month of a paying policy year, and no other
    premiums(t) = P(duration(t)) · l(t) where prem_due(t), else 0

`φ` multiplies the premium **collected**; it does **not** enter `BS`, and therefore does not enter the
acquisition charge or the *Mindesttodesfallschutz* floor. That is the [std] reading argued in the
specification, and getting it wrong is a numbered pitfall. On a single premium the acquisition charge
is taken in full at `k₀`, there being only one premium to take it from.

**The premium is collected annually in advance on the monthly grid too**, because § 12 Abs. 1 VVG makes
the *Versicherungsperiode* the year where premiums are not measured in shorter periods, and the
*Indexjahr* this product turns on is struck on the balance standing at the anniversary: splitting the
premium without splitting the *Indexjahr* would credit a policy with a year it did not pay for. The
*Ratenzahlungszuschlag* remains the whole of what the *Zahlweise* does here, and premium income is
identical to the annual-step model's.

**A change of the payment frequency (`change_m`, `prem_freq_next`).** On a point with `change_m` above 0 and
`prem_freq_next` not `-`, the core's hook `prem_freq_changes()` returns `((change_m(), prem_freq_next()),)`, and
the frequency from policy month `change_m` on is `prem_freq_next`, read by the core's `prem_freq_mth(t)`. On
every other point the hook is empty (`()`), and `prem_freq_load_mth(12 k)` is `prem_freq_load()`: nothing
changes and no error is raised. The premium stays annual in advance, paid once at the first month of the policy
year, as above; what the change alters is its loading `φ(k) = prem_freq_load_mth(12 k)`, read at that first
month. So the premium of the first policy year whose first month `12 k + 1` lies at or after `change_m` carries
the *Ratenzahlungszuschlag* of the new frequency, and every earlier year keeps the old one; a change in the middle
of a year therefore takes effect from the next policy year. A change whose month lies before the valuation date
has no effect (`event_value`), since the model point states what was agreed. No fee falls due. The premium
before loading, `P_b(k)`, the *Beitragssumme* `BS` and the *Beitragsgarantie* on the annual-mode basis,
`prem_gross_cum_pp(k)`, are unchanged, so the guaranteed capital and the acquisition charge do not move; the
paid premium `P(k)` of the years from the change on is what the account, the administration charge and the
§ 169 shadow account read. A single premium takes no loading (`prem_freq_load_mth` is 1.0), so the rule does
not act there.

**An agreed premium adjustment (`prem_adj_m`, `prem_adj_factor`).** On a point with `prem_adj_m` above 0 and
`prem_adj_factor` not 1, the core's hook `prem_gross_level_pp_changes()`, overridden in the product, returns
`((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)`: from policy month `prem_adj_m` on, the
annual premium is the agreed factor times the premium at conclusion. The product reads it through
`prem_gross_level_pp_mth(12 k)`, the first month of the policy year, so the premium of the first policy year whose
first month `12 k + 1` lies at or after `prem_adj_m` is the adjusted one, and every earlier year keeps the premium
of conclusion. A month before the valuation date has no effect (`event_value`). On `prem_adj_m` = 0 the hook is empty
and `prem_gross_level_pp_mth(12 k)` is `prem_gross_level_pp()`: nothing changes and no error is raised. On a single
premium the hook is empty as well, the premium being paid once. The adjusted premium `P_b(k)` is what the paid
premium `P(k)`, the account, the administration charge, the § 169 shadow account and the *Beitragsgarantie*
`prem_gross_cum_pp(k)` read, from the year of the adjustment on. The *Beitragssumme* `BS` stays on
`prem_gross_level_pp()`, the premium at conclusion, and with it the acquisition charge and the acquisition expense,
so none of them moves. No check cell is changed.

**The premium and the arrears.** A contract in arrears (`prem_status` = `arrears`) pays no premium: every
state but `paying` stops the premium (`prem_flows`). After the reminder (*Mahnung*) and the termination by the
insurer the contract turns premium-free (*Beitragsfreistellung*, sections 166 and 165 VVG), and the period is two
months from the valuation date, as in the Kapitallebensversicherung. The period is the item
`arrears_m_to_paid_up` = 2 of `param_tariff_type.csv`, and the core's hook `arrears_paid_up_m()` is overridden to
read it. `prem_status_mth` then turns the state `paid_up` from `duration_m_init() + 2` on, and the reserve charge
`γ` is the paid-up rate `charge_admin_pup_av_ann` from the first policy year whose anniversary lies two months or
more after the valuation date, since the year reads the state of its anniversary (`is_prem_paid_up(12 k)`). The
arrears accruing in the frame are not set off anywhere: the instalments not paid in the arrears were never credited to the account, and
the core's arrears hooks for the accruing arrears are not overridden. On every state other than `arrears` the hook
is not read, and nothing changes.

**The arrears at the valuation date.** The premium arrears the point states, `arrears_pp_init`, are set off once against
the opening account, in every premium state and whether or not the contract is in arrears: `av_open_pp()` =
`max(0, av_pp_init() − arrears_pp_init() + manual_adj_pp_init())`, the balance `av_pp(k_start())` and `av_min_pp(k_start())` open at where
`av_min_pp_init` is not above 0 (§ 165 Abs. 3 VVG and the conditions). The account, and with it the reserve, the death
benefit and the maturity benefit, follows that opening balance. The guaranteed capital (`prem_cum_pp_init`,
`guar_floor_pp(k)`, `guar_cap_pp(k)`) and the minimum death benefit `beitragssumme()` are not reduced or raised by it.
Where `arrears_pp_init` and `manual_adj_pp_init` are 0.0, `av_open_pp()` is `av_pp_init` and nothing changes. Point 19
states arrears of 100 EUR and a manual correction, and its result changes by design.

**The manual correction.** `manual_adj_pp_init`, the model point's column, is a booked Berichtigung of the contract
value from the Bestandsführung (an old-stock correction, positive or negative). It is credited to the opening account
at the valuation date, per policy, in the same cell as the arrears, `av_open_pp()`, before the floor at 0; the core's
`manual_adj_pp_init()` is read there and nowhere else. No error is raised on 0.0, and no check cell is changed.

### The account, and the *Indexjahr* inside it

    av_pp_at(k, "BEF_PREM")   = A(k)
    av_pp_at(k, "AFT_PREM")   = A(k) + P⁺(k)
    γ(k)                      = γ_paying, or γ_pup = 0,35 % where is_prem_paid_up(12 k)
    F(k)                      = γ(k) · av_pp_at(k, "AFT_PREM")
    av_pp_at(k, "AFT_CHARGE") = av_pp_at(k, "AFT_PREM") − F(k)
    I(k)                      = i_g · av_pp_at(k, "AFT_CHARGE")
    av_pp_at(k, "AFT_GUAR")   = av_pp_at(k, "AFT_CHARGE") + I(k)
    av_pp_at(k, "AFT_CREDIT") = av_pp_at(k, "AFT_GUAR") + X(k) + U(k)
    A(k+1)                    = av_pp_at(k, "AFT_CREDIT")

**All of it takes a policy year**, and that is the one thing the monthly grid deliberately does not
refine: this tariff defines no monthly *Deckungskapital*, credits the guaranteed interest per
*Versicherungsjahr*, and settles the *Indexjahr* only at its end. A model that interpolated any of
those would be inventing a rule no wording states.

with the *Indexjahr* struck on the **opening** balance:

    G(k) = A(k)                                            ← before this year's premium
    B(k) = w(k) · b(k) · G(k)                              the option budget, spent
    U(k) = (1 − w(k)) · b(k) · G(k)                        the safe arm, credited
    S(k) = Σ_{m=1..12} min( r(k,m), C(k) )                 capped above, not floored below, SUMMED
    Y(k) = Π_{m=1..12} ( 1 + r(k,m) ) − 1
    ρ(k) = max( S(k), 0 )              if payoff_form == "cap"
         = max( q(k) · Y(k), 0 )       if payoff_form == "quote"
         = max( q(k) · S(k), 0 )       if payoff_form == "cap_quote"
         = max( S⁺(k), 0 )             if payoff_form == "quote_mth_pos"
         = max( f · q(k) · Y(k), r_min )  if payoff_form == "quote_min_return"
    X(k) = ρ(k) · w(k) · G(k)

**The `cap_quote` form** takes the same monthly capped sum `S(k)` as the Cap design, and the contract
credits the *Partizipationsquote* `q(k)` of that sum alone, never below zero. Its cap and quote are the
columns `cap` and `quote` of the index's row in `index_param_table.csv`; the form adds no parameter and no
item. Its bound, the one `check_index_credit_resid(k)` holds the rate to, is `0 ≤ ρ(k) ≤ q(k) · 12 C(k)`
on the policy year, the Cap sum being twelve Caps (`index_credit_upper_of`): `q(k) · (y + Σ C)` in the
*Indexjahr* begun at the valuation date, with `y` the return so far and one Cap for each open month, and
off the policy year a Cap for each month of `index_months_open(k)`, as in the Cap design. The rate is
`max(q(k) · index_sum_of(key, k), 0)` and the bound `max(q(k) · cap_sum, 0)`, both converted by
`fx_adjusted`.

**The `quote_mth_pos` form** (`payoff_form = "quote_mth_pos"`) weights each positive monthly return of the
*Indexjahr* with the *Partizipationsquote* and counts each negative one in full; the sum of the twelve so
weighted is the *Indexrendite*, never below zero:

    S⁺(k) = Σ_{m ∈ index_months_open(k)} ( q(k) · r(k,m)  if r(k,m) > 0,  r(k,m)  otherwise )
    ρ(k)  = max( S⁺(k), 0 )

The rate is `max(index_sum_pos_of(key, k), 0)` (`index_sum_pos_of`). In the *Indexjahr* begun at the valuation
date the return so far, `index_ytd_return_init()`, is added to the sum as it stands, being already in this
measure. The bound, which `check_index_credit_resid(k)` holds the rate to, is `0 ≤ ρ(k) ≤ q(k) · Σ max(r(k,m), 0)`
over the months of `index_months_open(k)` (`index_credit_upper_of`), and in the *Indexjahr* begun at the
valuation date `max(index_ytd_return_init(), 0)` is added to it unweighted, so that the bound holds the rate
whatever the sign of the return so far. The quote is the column `quote` of the index's row in
`index_param_table.csv`; the form adds no parameter and no item, and both the rate and the bound are converted
by `fx_adjusted`.

**The `quote_min_return` form** (`payoff_form = "quote_min_return"`) gives the policyholder in every *Indexjahr* at
least a fixed minimum return, and for it only a reduced *Partizipationsquote* of the year's compounded return; the
larger of the two is credited:

    ρ(k) = max( f · q(k) · Y(k), r_min )

The minimum return `r_min` is the row `quote_min_return_rate` (0,005) and the factor `f` the row
`quote_min_return_factor` (0,5) of `param_tariff_type.csv`, both a *Setzung* of the owner (decision of 2026-12-08);
`q(k)` is the column `quote` of the index's row in `index_param_table.csv`, so the quote the contract credits is
half the index's quote. The rate is `max(param("quote_min_return_factor") · index_quote_of(key, k) ·
index_return_year_of(key, k), param("quote_min_return_rate"))` (`index_credit_rate_of`). The bound, which
`check_index_credit_resid(k)` holds the rate to, is the same with the year's return floored at zero,
`max( f · q(k) · max(Y(k), 0), r_min )` (`index_credit_upper_of`). Both are wrapped in `fx_adjusted`, as the other
forms are: where `fx_factor_on` = 1 the minimum return too is converted into euro, so on such a point the
converted minimum is `max( (1 + r_min) · fx_factor_ann − 1, 0 )`, not `r_min`; at `fx_factor_ann` = 0,98 that is 0,
so the minimum does not hold on a point with `fx_factor_on` = 1 (an open point for the owner, not decided here).
The two parameters are read in this
form alone; `cap` and `quote` read neither and raise nothing.

**The twelve months of that sum are now rows of the frame.** `index_year_month(t) = t mod 12 + 1` names
which month of the *Indexjahr* month `t` is, `index_return_mth(t) = r(duration(t), index_year_month(t))` is
its return and `index_return_capped_mth(t)` its capped return, so

    S(k) = Σ_{t = 12k .. 12k+11} index_return_capped_mth(t)

holds by construction and is asserted in the test module. On the annual grid the same arithmetic lived
inside a single cells and could not be read off the projection at all; here *capped above and not
floored below* is visible month by month, which is the one feature of this product most often
misdescribed.

### The currency factor on the index return

Where the index is quoted in a foreign currency the *Indexrendite* of the year is converted into euro, once
the floor has been taken on the index's own return. The switch is the model point's `fx_factor_on` (1 where
the factor applies, 0 otherwise), and the factor is the row `fx_factor_ann` of `param_tariff_type.csv`:

    ρ(k) = fx_adjusted( max( S(k), 0 ) )              the Cap form
    ρ(k) = fx_adjusted( max( q(k) · Y(k), 0 ) )       the Quote form
    ρ(k) = fx_adjusted( max( f · q(k) · Y(k), r_min ) )  the quote_min_return form
    fx_adjusted(r) = max( (1 + r) · fx_factor_ann − 1, 0 )   where fx_factor_on = 1, else r

`fx_factor_ann` = 0,98 is the ratio of the euro exchange rates at the end and at the start of the *Indexjahr*,
a **[std]** *Setzung* of the owner (decision of 2026-12-08): the foreign currency loses 2 % a year against the
euro, the same for every year and every index. The floor at zero holds after the conversion, and the upper
bound that `check_index_credit_resid(k)` holds the rate to is converted with the same function, so the check
measures the converted rate against the converted bound. The option budget `B(k)` and the safe-arm credit
`U(k)` are not converted, so on such a point `index_budget_ratio()` sits below the value it would have without
the factor. Where `fx_factor_on` = 0 `fx_adjusted` returns its input unchanged, reads no parameter and raises
nothing; that is every point but the schema point 23.

**The allocation identity, and it is the product's whole economics in one line:**

    B(k) + U(k) = b(k) · G(k)      for every policy year k

— the year's declared surplus is either spent on options or credited as interest, never both and never
neither. `check_surplus_alloc()` asserts it.

**The lock-in ledger and the guarantee:**

    K(k+1) = K(k) + X(k) + U(k),          K(k₀) = lockin_pp_init
    Γ(k)   = guar_level · Π(k) + K(k)

`Γ` is monotone non-decreasing by construction, because both terms are; `check_lock_in()` asserts that,
together with `X(k) ≥ 0` and `U(k) ≥ 0`. **`A(k)` is not asserted monotone, and must not be**: with
`γ ≥ i_g` the account falls in a year that credits nothing, which is exactly model point 13's 0,25 %
cohort. The ratchet protects the credits, not the balance.

**The § 169 Abs. 3 shadow account** runs the identical recursion, and carries the identical within-year
timings, with `α₅` in place of `α` — the credits are the same, so only the acquisition profile differs:

    av_min_pp_at(k, "AFT_GUAR") = ( av_min_pp(k) + P(k) − α₅(k) − β·P(k) ) · (1 − γ(k)) · (1 + i_g)
    av_min_pp(k+1)              = av_min_pp_at(k, "AFT_GUAR") + X(k) + U(k)

`γ(k)` is the same rate as in the account, 0,25 % in a paying policy year and 0,35 % in a premium-free one
(`charge_admin_av_rate(k)`), so the two accounts move by the same charge and the floor stays a no-op on the
shipped points.

With `acq_spread_years = 5` the two accounts coincide exactly and the floor is a no-op, which is the point:
delib's charge profile is already at the statutory floor. Set `acq_spread_years = 1` and the floor bites.

### Decrements

    q_d(t)    = mort_be_factor × q(mort_table, sex, x(t))     the year's ANNUAL rate: 0.75 of the
                                                              table factory's rate of dav2008t_proxy (of
                                                              dav1994t_proxy in the generation 2007)
    q^m_d(t)  = 1 − ( 1 − q_d(t) )^(1/12)                     the monthly rate applied
    w_l(t)    = 0                          if duration(t) == n − 1
              = lapse_table[duration(t)]   otherwise           the year's ANNUAL rate
    w^m_l(t)  = 1 − ( 1 − w_l(t) )^(1/12)                     the monthly rate applied
    pols_if_at(t, "BEF_DECR")  = l(t)
    pols_death(t)              = l(t) · q^m_d(t)
    pols_if_at(t, "AFT_DEATH") = l(t) − pols_death(t)
    pols_lapse(t)              = pols_if_at(t, "AFT_DEATH") · w^m_l(t)
    pols_if_at(t, "AFT_LAPSE") = pols_if_at(t, "AFT_DEATH") − pols_lapse(t)
    pols_maturity(t)           = pols_if_at(t, "AFT_LAPSE")   if t == 12n − 1, else 0
    l(t+1)                     = 0                            if t == 12n − 1
                               = pols_if_at(t, "AFT_LAPSE")   otherwise

    pols_surv_year_end(k)      = pols_if_at(12k + 11, "AFT_LAPSE")

Death and surrender are **sequential**, not competing: the month's deaths are taken first and the lapse
rate is applied to the survivors of death — the annual grid's own order, a twelfth at a time. Because
`(1 − q^m_d)^12 (1 − w^m_l)^12 = (1 − q_d)(1 − w_l)` exactly, `l(12k)` at every anniversary is the
annual grid's `l(k)` to the last bit, and `pols_surv_year_end(k)` — the population the *Indexjahr*
credit is given to — is unchanged. What the finer grid changes is the **split** of a year's exits
between the two decrements, not their total.

The surrender rate is zero **through the whole final policy year**, which is the library's convention
and is shared with `KLV_DE_S` and `RLV_DE_S`: that year ends at *Rentenbeginn* and the whole surviving
cohort is booked as a maturity. A within-final-year surrender is now expressible and is deliberately
not modelled, no source establishing one.

**Closure**, asserted by `check_pols_roll_fwd()`:

    Σ_{t=t₀..12n−1} [ pols_death(t) + pols_lapse(t) + pols_maturity(t) ] = pols_if_init()

### Benefits

    D(k) = max( av_pp_at(k, "AFT_GUAR"), death_min_rate · BS )
    V(k) = max( av_pp_at(k, "AFT_GUAR"), av_min_pp_at(k, "AFT_GUAR") ) · (1 − stornoabzug_rate · surr_charge_on)
           floored at Γ(k) where guarantee_scope asks for it (section "The guarantee before maturity on a surrender")
    M(n−1) = max( A(n) + X + B, Γ(n) )     X = term_bonus_pp_init if above 0, else 0 (section "The terminal bonus entitlement")
                                           B = bwr_ret_pp() = max( bwr_rate · A(n), sockel_pp_init ) where sockel_pp_init > 0, else bwr_rate · A(n) (section "The participation in the valuation reserves at Rentenbeginn")

    claims(t, "DEATH")    = D(duration(t)) · pols_death(t)
    claims(t, "LAPSE")    = V(duration(t)) · pols_lapse(t)
    claims(t, "MATURITY") = M(duration(t)) · pols_maturity(t)

**The counts are monthly and the amounts are annual.** A claim is recognised in the month it happens
and is paid the policy year's own amount, because the account it is paid out of is defined at
anniversaries.

**Read the asymmetry, because it is the point.** Death and surrender are struck on
`av_pp_at(k, "AFT_GUAR")` — the account **before** the year's index and safe-arm credits — because a
mid-year exit forfeits the running *Indexjahr* [std]. The maturity is struck on `A(n)`, the balance at
*Rentenbeginn*, **including** that year's credits, because the contract ran the *Indexjahr* to its end.
Two exits at the same instant therefore take different amounts, and a model that pays them the same has
lost the product's own rule. The monthly grid **dates** that forfeiture: the annual grid put every exit
at a year end and so silently gave each the favourable date, while here a surrender in month 7 of an
*Indexjahr* is a row of the projection. The payoff is still not pro-rated — no carrier convention for
that was established — so the forfeiture remains all-or-nothing [std] and the grid says when it bites.

Two reported quantities that are not cash flows:

    rentenfaktor()   = max( rentenfaktor_guar, rentenfaktor_curr )
    ann_monthly_pp() = M(n−1) / rf_unit × rentenfaktor() × s   with s = annuitised_share()   (rf_unit = 10 000, a row of param_tariff_type.csv)

where s is 0 on `cash`, the share `annuitize_share` of a partial capital between 0 and 1, and 1 otherwise (section "The partial capital at *Rentenbeginn*"); the monthly annuity is thus the annuitised part of the capital times the factor, and 0.0 on `cash`.

### Expenses and the cash flow statement

    exp_acq_pp(t)   = ( expense_acq_base_bsum() + expense_acq_makler_bsum() ) · BS      at t = t₀ and only if duration_init == 0
                      expense_acq_base_bsum() = expense_acq_net_bsum_once (5 ‰) on net_tariff = 1, else as above
    exp_maint_pp(k) = expense_admin_pp_ann · (1 + expense_infl)^k · stamm_factor()      the YEAR's amount
    expenses(t)     = ( exp_acq_pp(t) + exp_maint_pp(duration(t)) / 12 ) · l(t)

    net_cf(t)          = premiums(t) − claims(t,"DEATH") − claims(t,"LAPSE") − claims(t,"MATURITY")
                         − expenses(t)
    liability_cf(t)    = − net_cf(t)

The maintenance level is a **twelfth of the year's amount** rather than a monthly amount of its own, so
a year of it on a closed cohort is exactly the annual grid's charge; the inflation factor steps on the
**anniversary**, because it compounds in policy years and a twelfth-rooted inflation would be a
different assumption wearing the same number. What the finer grid buys is that a policy leaving
mid-year bears administration only for the months it was there.

**The maintenance expense falls once per contract (the Stammscheibe).** The *Stückkosten* are a cost
the insurer has per contract and not per euro of premium or benefit, so they are borne once per
contract. `exp_maint_pp(k)` is multiplied by `stamm_factor()`, which is 1.0 where `is_stamm_slice()`
holds (`slice_kind` = `stamm`) and 0.0 on every other slice, such as a *Dynamik* increase, a
*Zuzahlung*, a *Nachversicherung* or any other slice; that slice bears none of the maintenance
expense. On every point of the slice `stamm`, and so on every contract of one slice, the factor is 1.0
and nothing changes; no error is raised on any point. The acquisition expense (`exp_acq_pp`), the
acquisition charge and the premium-based and reserve charges are **not** multiplied: they stay per
slice, as before.

**`result_cf()` publishes, indexed by the month `t` and in this order:**

`pols_if`, `premiums`, `claims_death`, `claims_lapse`, `claims_maturity`, `expenses`, `liability_cf`,
`net_cf`.

The first column is `pols_if` and the frame contains `net_cf`, as the house style requires.
`result_cf_annual()` sums it into policy years, indexed by the 1-based `policy_year`, which is the view
the worked example below is stated on.

**The result columns of the schema build.** Behind the columns above, `result_cf()` carries nine further columns, in this order: `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `loan_cf`, `claims_annuity`, `claims_guarantee`, `bwr_alloc` and `res_guar`. They are the result columns the schema of the result tables gives this product class (`docs/vorbau.md`), and **every one is zero in every month**: no formula computes them yet. None of them enters `claims`, `net_cf`, `liability_cf` or a `check_*` identity, and a sum over the frame's months adds zero for each. `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `loan_cf`, `claims_annuity`, `claims_guarantee` and `bwr_alloc` are cells of the core, which holds the result quantities several product classes carry (`docs/core.md`, "The outputs and checks"); `res_guar` is a cell of this tariff alone, and the schema gives its name only; the description below is set right against the catalogue of the class the schema cites (`docs/vorbau.md`, "What stays open"). `res_tariff`, `zzr` and `res_guar` are balances or counts and not flows; how an annual view takes them is settled by the commit that first computes one. The columns the frame had before keep their names and their order.

| Column | The quantity it is to hold; zero until a formula computes it |
|---|---|
| `res_tariff` | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | The *Zinszusatzreserve* at month t |
| `claims_partial` | The partial payouts of month t (*Teilauszahlung*, withdrawal, call of capital) |
| `claims_rider` | The benefits of the riders (*Zusatzbausteine*) in month t |
| `loan_cf` | The cash flow of the policy loan (*Policendarlehen*) in month t |
| `claims_annuity` | The annuity payments of month t |
| `claims_guarantee` | The payments after a death in the annuity phase in month t: those of the guarantee period or the rest of the capital |
| `bwr_alloc` | The *Bewertungsreserven* allocated in month t beyond the base amounts (*Sockelbeträge*) |
| `res_guar` | The prospective value of the guarantee at maturity at month t, the reference of the *Zinszusatzreserve* |

**The annuity in payment.** Since the frame runs over the payout, `claims_annuity` and `claims_guarantee` are computed: the core's `claims_annuity(t) = payout_guar_inst_pp(t) * pols_payout(t)`, the guaranteed instalment on the annuitants alive, and `claims_guarantee(t) = payout_guar_inst_pp(t) * pols_guar_runoff(t)`, the instalment paid on after a death inside the guarantee period (`docs/core.md`, "The Indexpolice on the payout of the core"). Between `claims_guarantee` and `bwr_alloc` the frame carries two further columns of phase B, the core's cells as they are: `claims_annuity_bonus(t) = payout_sur_inst_pp(t) * pols_payout(t)`, the *Überschussrente* on the annuitants alive, and `claims_survivor(t)`, the *Hinterbliebenenrente* the second life receives after the annuitant's death in payment. `annuity_outgo(t)`, which `net_cf` subtracts, is the sum of the four, so each payment of the annuity stands in a column of the frame. The annuity from surplus is the core's hook `payout_sur_pp()`, 0, and no shipped point pays a survivor's annuity, so `claims_survivor` is 0.0 in every month of every shipped point; a rule of a surplus in payment overrides `payout_sur_pp()`, `payout_sur_pp_changes()` or `payout_sur_pp_mth(t)` and its payment stands in `claims_annuity_bonus`.

*The surplus in payment, `volldynamisch`.* The conventional annuity is entitled to surplus. Under `surplus_use_payout` `volldynamisch` (the neutral value of the column, so every contract that annuitises) the surplus raises the annuity each year on the anniversary of *Rentenbeginn*, none in the first year of payment. The Indexpolice overrides the core's `payout_sur_pp_mth(t)`: the core's amount plus `payout_guar_pp() x ((1 + sur_ann_growth) ** j - 1)`, `j = annuity_months(t) // 12`, with `sur_ann_growth` 0.015, an item of `param_tariff_type.csv` (decision of the owner, 2026-12-08). The core pays it through `payout_sur_inst_pp(t)` times the annuitised share, and it stands in `claims_annuity_bonus`, in `net_cf` through `annuity_outgo(t)` and in `payout_annuity_cum_values()` as annuity paid. The reserve rates the guaranteed annuity alone. The core's amount stands before *Rentenbeginn*, where `payout_guar_pp()` is 0.0 (`ann_option` `cash`, so nothing changes on a full capital payment), and under `teildynamisch`, `konstant`, `bonusrente` and `bar`, which pay no surplus annuity on this product.

| Column | The quantity |
|---|---|
| `claims_annuity_bonus` | The annuity paid from surplus (*Überschussrente*) to the annuitants alive in month t, outgo positive |
| `claims_survivor` | The survivor's annuity (*Hinterbliebenenrente*) paid in month t, outgo positive |

**The columns of a change of provider (phase B).** Behind these, `result_cf()` carries `transfer_in` and `transfer_out`, the core's cells of the capital received from another provider and paid out to one (`docs/core.md`, "The account movements and the further exits"). Each is 0.0 in every month but where an entry pays into it, a movement of `account_move_columns()` into `transfer_in` or a further exit of `exit_other_columns()` into `transfer_out`, and there it is `column_payment(t, column)`, the payment of the entries times their count; `net_cf` and the product's own `check_net_cf_resid` take the payment through `payment_cf`. No shipped point names such an entry.

| Column | The quantity |
|---|---|
| `transfer_in` | The capital received in month t from another provider (*Anbieterwechsel*) or by a *Versorgungsausgleich*, income positive |
| `transfer_out` | The capital paid out in month t on a transfer to another provider or by a *Versorgungsausgleich*, outgo positive |

**The account movements live in `result_index()`**, the annual state table: `guar_int`,
`surplus_credit`, `index_credit` and `av` beside the *Indexjahr* itself. They are **state movements,
not cash flows** — credits to the policyholder's account that reach the insurer's cash flow only later,
through a benefit — they move once a policy year, and summing them into `net_cf` is a numbered pitfall.

The aggregates are struck on the count each amount actually attaches to.
`prem_to_av(k) = P⁺(k)·l(12k)`, `av_charge(k) = F(k)·l(12k)` and `guar_int(k) = I(k)·l(12k)` are on the
year's opening in-force, because the decrementing lives paid the premium and earned the guaranteed
interest before they left; but `surplus_credit(k) = U(k) · pols_surv_year_end(k)` and
`index_credit(k) = X(k) · pols_surv_year_end(k)` — **credits go to survivors**, because the
decrementing lives left before the *Indexjahr* closed. `av_released(k)` is the account those exits take
out of the account, and it is a cells in its own right for exactly that reason.

### The published identities

Six `check_*()` cells, each taking no argument and returning a `bool` over the whole frame, each with a
residual companion beside it. **The residual's argument follows its cells' clock**: `check_net_cf()`
and `check_pols_roll_fwd()` carry `check_*_resid(t)` per month, and the four annual identities carry
`check_*_resid(k)`, one per policy year. `check_net_cf()` is mandatory in this library.

| Check | Clock | Identity |
|---|---|---|
| `check_net_cf()` | month | `net_cf(t) = premiums(t) − claims_death(t) − claims_lapse(t) − claims_maturity(t) − expenses(t)`; to `roll_fwd_tol()` times the largest of the month's `abs(premiums)`, `abs(claims)`, `abs(expenses)` and 1 |
| `check_av_roll_fwd()` | **year** | `av(k+1) = av(k) + prem_to_av(k) − av_charge(k) + guar_int(k) + surplus_credit(k) + index_credit(k) − av_released(k)`, where `av_released(k) = av_pp_at(k,"AFT_GUAR")·(deaths + surrenders of policy year k) + A(k+1)·maturities`; at `k = n−1` the `A(k+1)` term is `A(n)` |
| `check_pols_roll_fwd()` | month | `pols_if(t+1) = pols_if(t) − pols_death(t) − pols_lapse(t) − pols_maturity(t)`, and the three exits plus nothing sum to `pols_if_init()` |
| `check_surplus_alloc()` | **year** | `opt_budget_pp(k) + surplus_credit_pp(k) = surplus_rate(k) · index_base_pp(k)` |
| `check_lock_in()` | **year** | `guar_cap_pp(k+1) ≥ guar_cap_pp(k)`, `index_credit_pp(k) ≥ 0` and `surplus_credit_pp(k) ≥ 0` |
| `check_index_credit()` | **year** | `0 ≤ index_credit_rate(k) ≤ 12·index_cap(k)` in the Cap form, `≤ index_quote(k)·max(Y(k), 0)` in the *Quote* form and `≤ max( quote_min_return_factor·index_quote(k)·max(Y(k), 0), quote_min_return_rate )` in the `quote_min_return` form; all bounds converted by `fx_adjusted` where `fx_factor_on` = 1 |

A monthly residual for the account roll-forward would first have had to invent a monthly account, and
one for the *Indexjahr* a monthly settlement; neither exists in this contract, and the two-clock split
is what makes writing one impossible.

`av_released(k)` is the account the exits take **out of the account**, which is not the same as the
amounts they are **paid**: the death floor pays more than the account releases, the *Stornoabzug* pays
less, and the *Beitragsgarantie* pays more. Those three differences are insurer money, and keeping them
outside the account roll-forward is what makes `check_av_roll_fwd()` exact rather than approximate.

### Processing order, on two clocks

**The annual block runs once per policy year `k`, and is steps A1 to A8. The monthly block runs in
every month `t` of that year, and is steps M1 to M4.**

The annual block, for `k = k₀ … n−1`:

A1. **Open the year.** `A(k)`, `x(k) = issue_age + k`; the population is `l(12k)`. If `k ≥ n`, stop.
A2. **Strike the participating base**, `G(k) = A(k)` — before this year's premium. This is what the
    *Indexjahr* is measured on, and it is the reason a new-business point credits nothing at `k = 0`
    however well the index does.
A3. **Read the election and the declaration**: `w(k)` from `election_table.csv`, `b(k)` from
    `surplus_rate_table.csv`. Split the surplus: option budget `B(k) = w(k)·b(k)·G(k)`, safe-arm credit
    `U(k) = (1−w(k))·b(k)·G(k)`.
A4. **Take the premium in advance and decompose it**: `P(k) = P_b(k)·φ`, less the acquisition charge
    `α(k)` and the administration charge `β·P(k)`; credit the remainder to the account.
A5. **Deduct the reserve charge** `γ` on the post-premium balance, then **credit the guaranteed
    interest** `i_g` on the post-charge balance. The account now stands at `av_pp_at(k, "AFT_GUAR")`,
    and **this is the balance every exit of the year is measured on.**
A6. **Strike the year's benefit amounts**, `D(k)` and `V(k)`, on that balance — with **no index or
    safe-arm credit in the year of exit**.
A7. **Run the *Indexjahr*.** Cap each of the twelve monthly returns above at `C(k)` with **no floor on
    the month**; **sum** the twelve; floor the sum at zero — or, in the *Quote* form, apply `q(k)` to
    the compounded year return and floor that. The credit is `X(k) = ρ(k)·w(k)·G(k)`.
A8. **End of the year — credit and lock in.** Add `X(k)` and `U(k)` to the account of the
    **survivors of all twelve months**, `pols_surv_year_end(k)`; roll the ledger
    `K(k+1) = K(k) + X(k) + U(k)`, the guaranteed capital `Γ(k+1) = guar_level·Π(k+1) + K(k+1)`, the
    account `A(k+1)`, the premiums paid `Π(k+1)` and the shadow account `av_min_pp(k+1)`.

The monthly block, for `t = t₀ … 12n−1`:

M1. **Open the month.** `duration(t) = t // 12` selects the year's state; the population is `l(t)`;
    `index_year_month(t)` says which month of the *Indexjahr* this is, and `index_return_mth(t)` and
    `index_return_capped_mth(t)` publish its raw and capped returns.
M2. **Collect the premium where one is due**, `prem_due(t)` in the first month of the policy year:
    `premiums(t) = P(duration(t))·l(t)`.
M3. **Incur the insurer's expenses** on the month's opening in-force: the acquisition expense at `t₀`
    for new business, and a twelfth of the year's maintenance every month, on the *Stammscheibe* of the
    contract only (`stamm_factor()`).
M4. **End of the month — decrements and benefits.** Deaths at `q^m_d(t)`; then surrenders at `w^m_l(t)`
    on the survivors of death. Deaths take `D(duration(t))`, surrenders `V(duration(t))`. Through the
    final policy year the surrender rate is zero, and at `t = 12n−1` the survivors of death are
    maturities taking `M(n−1) = max(A(n), Γ(n))`; report the annuity that buys at
    `max(rentenfaktor_guar, rentenfaktor_curr)`, or nothing if the *Kapitalwahlrecht* is exercised.
    Then roll `l(t+1)` and publish `net_cf(t)`.

Steps A2 and A8 are the pair that defines the product: the base is struck **before** the premium and
the credit lands **after** every one of the year's decrements.

---

### The Indexjahr and the year begun

The *Indexjahr* begins in the calendar month `index_month` (phase B, block 43; `docs/core.md`, "The Indexjahr and the year begun of the Indexpolice"). `index_year_offset_m() = (index_month - issue_month) mod 12` is the months from the anniversary to the index date, and `index_year_month(t) = (duration_mth(t) - offset) mod 12 + 1` the month of the *Indexjahr* of month `t`. On every shipped point `index_month` and `issue_month` are 1, the offset is 0 and the *Indexjahr* runs with the policy year.

*Indexjahr* `k` is the one whose index date `d(k) = 12 k + o`, `o` the offset, lies in policy year `k` (`index_date_mth`); it reads the rows `k` of the tables by policy year. Where `o > 0` the account splits each policy year at `d(k)`, with `s = o / 12` (`index_split_share`) and `A+(k) = A(k) + P+(k)` the balance after the anniversary's premium:

- before the index date: `F_b(k) = gamma s A+(k)`, `I_b(k) = i_g s (A+(k) - F_b(k))`, and at the end of month `d(k) - 1` the credit of *Indexjahr* `k - 1`, `X(k - 1) + U(k - 1)`; the balance at the index date `A_d(k) = A+(k) - F_b(k) + I_b(k) + X(k - 1) + U(k - 1)` (`av_pp_at(k, "AT_INDEX")`, `index_credit_before_pp`);
- from the index date: `F_f(k) = gamma (1 - s) A_d(k)`, `I_f(k) = i_g (1 - s) (A_d(k) - F_f(k))`, so `AFT_GUAR` is `A_d(k) - F_f(k) + I_f(k)`, and `A(k + 1)` is it, in the last year of the accumulation plus the credit of *Indexjahr* `n - 1` (`index_credit_end_pp`);
- `G(k) = A_d(k)`: the premium of the anniversary before the index date takes part from that index date on, a premium paid after it from the next;
- the credit of *Indexjahr* `k` falls at the end of month `d(k) + 11 = d(k + 1) - 1` (`index_credit_mth`), on its survivors; the *Indexjahr* that *Rentenbeginn* cuts short, `n - 1`, is credited at the end of month `12 n - 1` on the returns of its first `12 - o` months, with its safe-arm credit whole;
- the shadow account splits alike, the ledger `K` takes the credits in the policy year they fall in, the exits up to the month of the credit of *Indexjahr* `k - 1` release `AFT_GUAR` without it, and `check_av_roll_fwd`, `check_lock_in`, `check_index_credit` and `check_surplus_alloc` count the credits in the months they fall in.

A point valued before the index date of its policy year is inside *Indexjahr* `k0 - 1` (`index_year_first`), and one valued before the first index date of the contract inside none, `index_m_elapsed_init = 0`. The death benefit, the surrender value and the transfer out of a month are still struck on the policy year's `AFT_GUAR`, the credit of *Indexjahr* `k - 1` in it in the months before it falls too, and the reserve reads the balance at the anniversary; a rule changes them (`docs/core.md`, "What stays open").

A point in force inside a policy year, `duration_m_init = 12 k0 + e` with `0 < e < 12`, states `index_m_elapsed_init = e` (another number raises `ValueError`), the return of the `e` elapsed months `index_ytd_return_init = y` and the premiums credited since the index date `av_prem_ytd_pp_init = P_y`. Its frame, its account and its checks open in the valuation month `t0 = 12 k0 + e`:

- `A(k0) = av_open_pp()`, the balance at the valuation date (`av_pp_init`) less the premium arrears (`arrears_pp_init`) plus the manual correction (`manual_adj_pp_init`), not below 0, with the year's premium in it; no premium falls before the next anniversary (`prem_due` is false before `t0`), and `Pi(k0 + 1) = prem_cum_pp_init`. The year's charge, guaranteed interest and credits are struck on `A(k0)` at the year's end, as on a balance after the premium; the shadow account opens the same way.
- `G(k0) = A(k0) - P_y`: the premiums since the index date take part from the following year.
- Cap design: `S(k0) = y + sum_{m = e+1}^{12} min(r(k0, m), C(k0))`, with `y` the sum of the capped returns of the elapsed months, and the bound of `check_index_credit` is `y + (12 - e) C(k0)`. *Partizipationsquote* design: `Y(k0) = (1 + y) prod_{m = e+1}^{12} (1 + r(k0, m)) - 1`, with `y` the compounded raw return of the elapsed months.
- The fund-level quantities of year `k0` are weighted at the count of the valuation month, `pols_year_open(k0) = l(t0)`, in place of `l(12 k0)`, which lies before the frame; so `check_av_roll_fwd` closes from `t0`.

On a point at the anniversary (`e = 0`), as on every shipped point, none of this acts.

### The guaranteed capital and the shadow account at the valuation date

Where the contract states its guaranteed capital as an amount, the core's `guar_capital_pp() = Gamma_0 > 0`, it is the guaranteed capital at the valuation date in place of the *Beitragsgarantie* and the ledger before it: `Gamma(k) = Gamma_0 + guar_level (Pi(k) - Pi(k0)) + (K(k) - K(k0))`, plus the cumulated movements that move the guarantee where the core's account movements name an entry; a withdrawal moving it, a negative amount, lowers `Gamma` by its amount from the following year, and `check_lock_in` takes it from the step. The guarantee at maturity of the reserve is `Gamma_0 + guar_level (Pi(n) - Pi(k0))`. The shadow account of the § 169 Abs. 3 floor opens at `av_min_pp_init` where it is above 0, else at `av_pp_init`. `guarantee_scope` and `lockin_rule` are read by no formula: the tariff locks its credits in yearly whatever they state. `guarantee_base` is read by `guar_floor_pp(k)` alone, the base of the *Beitragsgarantie* (section "The Beitragsgarantie on the savings parts"); the neutral `gross` keeps the gross premiums (phase B, block 43; `docs/core.md`, "The guaranteed capital at the valuation date").

### The Beitragsgarantie on the savings parts

Where the contract refers the guarantee to the savings parts of the premiums, the core's `guarantee_base() = "savings"`, the *Beitragsgarantie* is `guar_floor_pp(k) = guar_level × Pi_s(k)` in place of `guar_level × Pi(k)`. The savings part of the premiums is what the account is credited with, after the acquisition and administration charges: `Pi_s(k) = prem_cum_pp_init` for `k ≤ k0`, and `Pi_s(k) = Pi_s(k − 1) + P+(k − 1)` from there on, with `P+(k)` = `prem_to_av_pp(k)`. Before the valuation date the contract's data carry no stock of the savings parts, so the premiums paid so far, `prem_cum_pp_init`, stand for it, and the savings part of each premium enters from the valuation date on. Because `P+(k)` is the premium less `alpha(k)` and `beta P(k)`, the floor on `savings` is below the one on `gross` by the charges taken, and it binds less often. `guar_cap_pp`, `guar_cap_stated_pp`, `guar_maturity_pp()` and `mat_pp(k)` read `guar_floor_pp` and move with it; no other cell changes, and no check cell is changed. On `gross` `prem_sav_cum_pp` is not read and nothing moves. The sum is non-decreasing where `P+(k)` is not negative, which holds on every shipped point, so `check_lock_in` keeps its meaning.

### The guarantee before maturity on a surrender (`guarantee_scope`)

The guarantee is owed at *Rentenbeginn* (section "The guaranteed capital and the shadow account at the valuation date"), and by the neutral `guarantee_scope` = `maturity` it stays there. Where the contract agrees that the guarantee holds earlier, the core's `guarantee_scope()` says when, and the floor of the surrender value `guar_surr_floor_pp(k)` gives the amount:

    guar_surr_floor_pp(k) = Γ(k)     where guarantee_scope = surrender
    guar_surr_floor_pp(k) = Γ(k)     where guarantee_scope = call_phase and claim_status_mth(period_open_mth(k)) = call_phase
    guar_surr_floor_pp(k) = 0.0      otherwise, in particular on maturity, where Γ(k) is not read

`Γ(k)` is `guar_cap_pp(k)`, the guaranteed capital the premiums and the credits give up to the period's start. `surrender` means the guarantee holds on a surrender in every year, so a surrender pays at least the guaranteed capital reached by then; `call_phase` means the guarantee holds only in the years that open in the call phase, the phase `claim_status_mth` reads from the agreed call phase `call_from_m`, so that a surrender before it stays on the reserve alone.

The surrender value becomes

    V(k) = max( out(k), guar_surr_floor_pp(k) )      where guar_surr_floor_pp(k) > 0
    V(k) = out(k)                                    otherwise

with `out(k)` the value of the section above, the account or the § 169 Abs. 3 floor less the *Stornoabzug*. The *Stornoabzug* does not reduce the guarantee: it is taken from `out(k)` before the floor is applied, so where the floor binds a surrender pays `Γ(k)` in full. `surr_charge_pp(k)` and `min_surr_pp(k)` are unchanged, and `benefit_lapse_pp(t)` reads `cv_pp(duration(t))` as before, with the terminal bonus and the bonus capital added as above. The excess of the floor over `out(k)` is paid out of the insurer's own money beside the account, as the pro-rata terminal bonus share is: `av_released(k)` still takes `av_pp_at(k, "AFT_GUAR")` of each exit, so the account roll-forward is unchanged.

On the neutral value `maturity` the floor is 0.0, `guar_cap_pp` is not read by it, and `V(k)` is the value of the section above; no error is raised. The shipped points carry `maturity`, so every shipped surrender value is unchanged.

**What is not changed.** The reserve `res_surr_pp(t)` stays on the guaranteed surrender value without this floor, so where the floor binds the reserve on a surrender can be below the amount paid. This is an open point: the reserve is not yet set on the same floor, and it is left to the owner whether the valuation reserve should follow the paid amount. The death benefit, the maturity benefit, the guaranteed capital, the account and every check cell are not changed.

### Two indices, the switch of the index and the election

The account of *Indexjahr* `k` follows the indices of `index_parts(k)` (phase B, block 44; `docs/core.md`, "The assets of an account: funds and indices"): the first index `index_id_year(k)`, which is `index_id` or, from the index date of an agreed switch `index_switch_m` on, `index_id_next`, and where `index_id2` names a second index with `index_share2 = s > 0`, that index with share `s` and the first with `1 - s`. Each part is its share of the base, `G_i(k) = s_i G(k)`, and is credited at the rate of its own index, `X_i(k) = rho_i(k) w(k) G_i(k)`, with its own Cap or *Partizipationsquote* and its own floor; the credit is `X(k) = X_1(k) + X_2(k)`, and the account rolls forward with it as with one index. The shares split the account anew at every index date. A switch inside an *Indexjahr* and two indices in an *Indexjahr* begun raise `ValueError`.

The election `w(k)` of the first projected year of a point in force is `elect_w_init`, the share of the running *Indexjahr*; the path `elect_id` gives the other years. Where `elect_step` is above 0 a share that is no multiple of it raises `ValueError`. The list `payoff_form` holds `cap_quote`, `quote_mth_pos` and `quote_min_return` beside `cap` and `quote`; `payoff_form()` raises `ValueError` naming the value `quote_min_return`, which no formula computes, and reads the other four. On every shipped point the account follows one index with the whole account, switches nothing and elects its path.

### An agreed extension of the deferment (`extend_m`, `extend_term_m`)

From the policy month `extend_m` (counted from 1, 0 = never) the *Rentenbeginn* is moved `extend_term_m` months later, provided the extension acts (set, and not past) and its month lies before the agreed start, `extend_m − 1 < 12 (ret_age − issue_age)`. The product's hook reads

```
payout_start_mth() = 12 · (ret_age − issue_age) + deferment_extension_m(12 · (ret_age − issue_age))
```

with `deferment_extension_m(start)` the core's rule: `extend_term_m`, or 0 where `extend_term_m` or `extend_m` is 0, the extension is past, or its month is not before `start`. Where `ret_age` is 0 the hook is −1, as the core has it. The later start is read by the core's `ret_start_mth()`, `payout_t()`, `acc_len_y()` and the phase `claim_status_mth()`, and the annuity is struck at the *Rentenfaktor* of the age `issue_age + payout_t() // 12`, so it converts at the factor of the later age. The account, the *Indexjahren*, the charges and the expenses run that much longer, and the guaranteed capital `guar_cap_pp` falls due at the new start, where the maturity benefit is formed and annuitised. The premium stops after `prem_term_y()` policy years as agreed, so the extension is premium-free beyond it. The *Beitragssumme* still counts the years to the agreed `ret_age`.

`payout_t()` raises `ValueError` where the new start lies inside a policy year, as it does for any start off the anniversary, and the core's `ret_start_mth()` raises `ValueError` naming `ret_age_latest` where the extended start lies beyond it. On the neutral values, `extend_term_m` = 0 or `extend_m` = 0, or where the extension is past or not before the agreed start, `deferment_extension_m()` is 0 and nothing changes, with no error. The shipped model point 20 carries both columns, but its `extend_m` lies after its agreed *Rentenbeginn*, so its start does not move. No check cell is changed.

### The agreed Zuzahlung (`topup_m`, `topup_amount`)

From the policy month `topup_m` (counted from 1, 0 = never) the contract pays an agreed *Zuzahlung* of `topup_amount` per policy, one Einmalbetrag into the *Deckungskapital*. The rule acts only where `event_acts(topup_m())` holds and `topup_amount() > 0`; on every other point the account movements are the core's own, unchanged, and no error is raised. `topup_effect` is not read, and no minimum or maximum amount is tested. The account is annual with two timings, so the payment is a **`start` movement** (`account_move_columns()`, product override) booked in one account year:

    k_Z = topup_year() = (event_t(topup_m) + 11) // 12

A month that opens a policy year (`topup_m − 1` a multiple of 12) books at that year's start, every other month at the start of the next one. `topup_pp(k)` is `topup_amount` at `k = k_Z` and 0.0 in every other period. The three entries of the rule, each per policy and paid in period `k_Z` only:

| Entry | Amount | Column | Effect |
|---|---|---|---|
| `topup_guar` | `topup_guar_pp(k)` = `guar_level` × `topup_pp(k)` | `premiums` | into the account at `AFT_PREM`, and it raises the guaranteed capital `guar_cap_pp` by its whole amount from year `k_Z + 1` on (`moves_guarantee` = `True`) |
| `topup_rest` | `topup_rest_pp(k)` = `topup_pp(k)` − `topup_guar_pp(k)` | `premiums` | into the account at `AFT_PREM`; it does not raise the guaranteed capital |
| `topup_cost` | `topup_cost_pp(k)` = −`charge_acq_sp_once` × `topup_pp(k)`, 2,5 % of the amount; 0 on a *Nettotarif* (`is_net_tariff()`) | `""` | taken from the account at `AFT_PREM`, before the reserve charge and the guaranteed interest; paid to no column |

The split is needed because a movement with `moves_guarantee` raises the guarantee by its whole amount, so the guaranteed part of the payment is booked as its own entry. `guar_moved_pp` cumulates it from the year after the payment, so `check_lock_in_resid` takes it from the step of `guar_cap_pp` as before. The shadow account `av_min_pp` takes the same movements, so the acquisition charge also reduces the § 169 Abs. 3 floor base by the same amount.

What follows from the frame:

- **The premium.** The two paid entries are the whole amount, so `premiums` at month `12 k_Z` carries `topup_amount` times the in-force count of that month, `pols_if(12 k_Z)` (`account_move_pols`). The acquisition charge is no payment.
- **The index.** The year `k_Z` is struck on the opening balance `A(k_Z)`, before the payment, so the top-up does not participate in its own *Indexjahr*. From year `k_Z + 1` on it is in the base `G(k)`, which is the carriers' reading of the *Bezugsgröße* (section "Premium and the *Beitragssumme*" in product-spec.md).
- **The reserve charge and the guaranteed interest** of year `k_Z` are struck on the balance after the payment, as for a premium.
- **Exits.** A death or a surrender in year `k_Z` reads `av_pp_at(k_Z, "AFT_GUAR")`, which includes the payment and the cost, since the payment is at the start of that year.
- **Rentenbeginn.** A payment whose year `k_Z` lies at or after `acc_len_y()` has no effect: `topup_pp` returns 0.0 there, because the accumulation has ended. The account-year rule has a consequence the owner should know: with `n = acc_len_y()`, every `topup_m` from `12 n − 10` on books at the start of year `n`, that is at *Rentenbeginn*, and so has no effect; `topup_m` up to `12 n − 11` still books in the accumulation, at the start of year `n − 1` or earlier.

On the shipped point 20 (`topup_m` = 61, `topup_amount` = 5 000,00 €, so `k_Z` = 5, the event month starting year 5) the payment changes its result, as intended. No check cell is changed.

### The agreed Teilentnahme (`wd_m`, `wd_amount`)

From the policy month `wd_m` (counted from 1, 0 = never) the contract pays out an agreed *Teilentnahme* of `wd_amount` per policy, from the *Deckungskapital* before *Rentenbeginn*. The rule acts only where `event_acts(wd_m())` holds and `wd_amount() > 0`; on every other point the account movements are the core's own, unchanged, and no error is raised. The account is annual with two timings, so the withdrawal is an **`end` movement** (`account_move_columns()`, product override), booked in the account year that holds its month, after the interest of that year:

    k_W = wd_year() = (event_t(wd_m) - account_move_origin_mth()) // 12

The entry is one, `withdrawal`, with `wd_pp(k)` as its amount:

| Entry | Amount | Column | Effect |
|---|---|---|---|
| `withdrawal` | `wd_pp(k)` = −min(`wd_amount`, max(0, `av_pp_at(k, "AFT_CHARGE")` + `guar_int_pp(k)`)) in `k = k_W`, 0.0 in every other period | `claims_partial` | out of the account at `AFT_GUAR`, after the guaranteed interest and before the year's credits are read; it moves the guaranteed capital by its whole amount (`moves_guarantee` = `True`), so `guar_cap_pp` falls from year `k_W + 1` on |

The amount is limited to the balance the year holds before its end movements. The limit reads `AFT_CHARGE` and not `AFT_GUAR`, because `AFT_GUAR` contains the withdrawal, which would make the cell circular; where that balance is below 0 nothing is taken. No acquisition charge, fee or other deduction falls on the withdrawal: a withdrawal is paid out in full and the insurer keeps nothing of it. The core's expenses and the surrender deduction are not taken on it.

What follows from the frame:

- **The payment.** `claims_partial` at month `12 k_W + 11`, the last month of the account year, carries the amount times the in-force count of that month's year, `pols_if(12 k_W)` (`account_move_pols`), with the sign of an outgo. `net_cf` reads it as an outgo of the same month.
- **The account.** The balance `av_pp(k)` and the shadow account `av_min_pp(k)` from year `k_W + 1` on are lower by the amount. Within year `k_W`, `av_pp_at(k_W, "AFT_GUAR")` and the exits read the account after the withdrawal, and the balance at the year's end, `av_pp_at(k_W, "AFT_CREDIT")`, is lower by it; the year's credits themselves are struck on the opening balance and do not change.
- **The index.** The *Indexjahr* `k_W` is struck on the opening balance `A(k_W)`, before the withdrawal, so the year's credit is not reduced by it. From year `k_W + 1` on the base `G(k)` is the balance after the withdrawal.
- **The guarantee.** `guar_moved_pp` cumulates the amount from the year after the withdrawal, so `guar_cap_pp` is lower by the whole amount from then on, and `check_lock_in_resid` takes the movement out of the step of `guar_cap_pp` as before. No check cell is changed.
- **Rentenbeginn.** A withdrawal whose year `k_W` lies at or after `acc_len_y()` has no effect: `wd_pp` returns 0.0 there, so nothing is paid and the account is not moved. An event month from `payout_t() + 1` on, that is after *Rentenbeginn*, is therefore without effect.

On the neutral values, `wd_m` = 0 or `wd_amount` = 0.0, `wd_year()` is −1 or the entry is absent, and nothing changes. The shipped model point 20 carries a withdrawal (`wd_m` = 85, `wd_amount` = 2 000,00 € per policy, so `k_W` = 7, the event month lying in year 7, well before *Rentenbeginn* at `payout_t()` = 144), so its result changes by design. No check cell is changed.

### The agreed Übertragung (`transfer_in_m`, `transfer_in_amount`)

From the policy month `transfer_in_m` (counted from 1, 0 = never) the contract receives an agreed transfer in from another provider (*Anbieterwechsel*) of `transfer_in_amount` per policy, one Einmalbetrag into the *Deckungskapital*. The rule acts only where `event_acts(transfer_in_m())` holds and `transfer_in_amount() > 0`; on every other point the account movements are the core's own, unchanged, and no error is raised. The account is annual with two timings, so the transfer is a **`start` movement** (`account_move_columns()`, product override) booked in one account year:

    k_U = transfer_in_year() = (event_t(transfer_in_m) - account_move_origin_mth() + 11) // 12

the account year that begins in the event's month, or else the next one. `transfer_in_pp(k)` is `transfer_in_amount` at `k = k_U` and 0.0 in every other period, and 0.0 from *Rentenbeginn* on (`k >= acc_len_y()`). The two paid entries, each per policy and in period `k_U` only:

| Entry | Amount | Column | Effect |
|---|---|---|---|
| `transfer_in_guar` | `transfer_in_guar_pp(k)` = `guar_level` × `transfer_in_pp(k)` | `transfer_in` | into the account at `AFT_PREM`, and it raises the guaranteed capital `guar_cap_pp` by its whole amount from year `k_U + 1` on (`moves_guarantee` = `True`) |
| `transfer_in_rest` | `transfer_in_rest_pp(k)` = `transfer_in_pp(k)` − `transfer_in_guar_pp(k)` | `transfer_in` | into the account at `AFT_PREM`; it does not raise the guaranteed capital |

No acquisition charge, fee or other deduction falls on the transfer in: the whole amount reaches the account. The split is needed for the same reason as in the Zuzahlung: a movement with `moves_guarantee` raises the guarantee by its whole amount, so the guaranteed part is booked as its own entry, and `guar_moved_pp` cumulates it from the year after the transfer. The shadow account `av_min_pp` takes the same movements.

What follows from the frame:

- **The payment.** The two entries are income of the column `transfer_in`, which the frame publishes at month `12 k_U`, the first month of the account year, as `column_payment`, the amount times the in-force count `pols_if(12 k_U)` (`account_move_pols`). `net_cf` takes it as income of that month.
- **The index.** The year `k_U` is struck on the opening balance `A(k_U)`, before the transfer, so the transfer does not participate in its own *Indexjahr*. From year `k_U + 1` on it is in the base `G(k)`, as a premium paid at the same time would be.
- **The reserve charge and the guaranteed interest** of year `k_U` are struck on the balance after the transfer, as for a premium.
- **Exits.** A death or a surrender in year `k_U` reads `av_pp_at(k_U, "AFT_GUAR")`, which includes the transfer, since it is at the start of that year.
- **Rentenbeginn.** A transfer whose year `k_U` lies at or after `acc_len_y()` has no effect: `transfer_in_pp` returns 0.0 there. The account-year rule applies as for the Zuzahlung: with `n = acc_len_y()`, every `transfer_in_m` from `12 n − 10` on books at the start of year `n`, that is at *Rentenbeginn*, and so has no effect.

On the neutral values, `transfer_in_m` = 0 or `transfer_in_amount` = 0.0, `transfer_in_year()` is −1 or the entries are absent, and nothing changes. The shipped model point 20 carries a transfer in, so its result changes by design. No check cell is changed.

### The agreed Übertragung out (`transfer_out_m`, `transfer_allowed`)

From the policy month `transfer_out_m` (counted from 1, 0 = never) the whole contract leaves to another provider (*Anbieterwechsel*). The transfer is a further exit of the core's list (`exit_other_columns()`), so it is not a movement of the account: the product overrides the core's list with one entry, and the rule acts only where `transfer_allowed()` is 1 and `event_acts(transfer_out_m())` holds. Where `transfer_allowed` is 0 the transfer is not made, and on every other point the list is the core's `()`, unchanged, with no error raised.

    transfer_out_rate(t) = 1.0   where transfer_allowed() == 1, event_falls(transfer_out_m(), t) and t < payout_t(), else 0.0
    transfer_out_pp(t)   = av_pp_at(duration(t), "AFT_GUAR")   where transfer_out_rate(t) == 1.0, else 0.0

| Entry | Rate | Payment per exit | Column |
|---|---|---|---|
| `transfer_out` | `transfer_out_rate(t)` | `transfer_out_pp(t)` | `transfer_out` |

What follows from the frame:

- **The leavers.** The survivors of the transfer's month, after its deaths and surrenders (`pols_exit_other(t)`), leave at the end of that month; the whole remaining cohort goes, so the in-force count is 0 afterwards. Deaths and surrenders in the month are paid as before.
- **The payment.** The balance of the year at `AFT_GUAR`, the *Deckungskapital* before the year's *Indexjahr* and safe-arm credits, per policy, outgo positive in the column `transfer_out`; `net_cf` takes it as outgo of that month through `payment_cf`. No *Stornoabzug* and no expense per claim falls on it, so the payment is the balance the leaver carries out of the fund.
- **The guarantee.** The guaranteed capital `guar_cap_pp`, owed only at *Rentenbeginn*, is not paid and lapses with the contract; no entry moves it, and the leavers take no credit of the year of exit (the running *Indexjahr* is forfeited, as for a surrender).
- **The account.** `av_released(k)` takes the further exits of policy year k at the same balance `AFT_GUAR` as a surrender (`pols_exit_other_year(k)`), and `pols_surv_year_end(k)` subtracts the exits of the year's last month, so `check_av_roll_fwd_resid` and `check_pols_roll_fwd_resid` count them; after the transfer the account and all payment streams of the contract are 0.
- **Rentenbeginn.** No transfer is made from *Rentenbeginn* on (`t < payout_t()`): a `transfer_out_m` at or after it has no effect.

On the neutral values, `transfer_out_m` = 0 or `transfer_allowed` = 0, `transfer_out_rate` is 0.0 in every month, `exit_other_columns()` is `()` or the rate is 0 throughout, and nothing changes; a past event lies before the frame and acts in no month. No check cell is changed.

### The agreed Wiederinkraftsetzung (`reinstate_m`)

From the policy month `reinstate_m` (counted from 1, 0 = never) a contract that is premium-free (*beitragsfrei*) pays the agreed premium again. The condition is that the contract is premium-free before that month: at the valuation date `prem_status` = `paid_up`, from the policy month `pup_m` of an agreed *Beitragsfreistellung*, or from the arrears after `arrears_paid_up_m()` months (the owner's decision of 2 December 2026: the reinstatement holds also after the arrears). The rule is one hook of the core and no core cell changes:

    reinstate_start_mth() = reinstate_m − 1   where event_acts(reinstate_m()), else −1

The core's `prem_status_mth` turns a `paid_up` or `dormant` state into `paying` from `reinstate_start_mth()` on, where that lies after `prem_free_start_mth()` and not before the valuation month. Before that month the contract stays premium-free, as before.

What follows from the frame:

- **The premium.** `prem_due(t)` asks `prem_flow_share_y(k) > 0`, and `prem_pp(k)` multiplies the premium by that share. From the first policy year whose first month lies at or after `reinstate_m`, the agreed premium flows again, as long as the premium term runs.
- **The part-year.** If `reinstate_m − 1` is not a policy anniversary, the year that contains it pays already the share `prem_flow_share_y(k)` of its premium, the instalments from `reinstate_m` on. The cells that read the state of the first month of the year (`is_prem_paid_up(12 k)`, the anniversary) still see the premium-free contract for that year. This is intended: the owner decided the year is a part-year.
- **The reserve charge.** `charge_admin_av_rate(k)` reads `is_prem_paid_up(12 k)`: from the first policy year whose first month lies at or after `reinstate_m`, it is the rate of the paying contract `charge_admin_av_ann`, not `charge_admin_pup_av_ann`. In the part-year the rate stays at the paid-up value.
- **The guarantee and the account.** The *Beitragsgarantie* `prem_gross_cum_pp` grows again with the premiums paid. The premiums of the premium-free period are not paid back and are missing from the guarantee and from the account. No payment is made for the premium-free period, and no arrears are set off.
- **Not checked.** The periods and the number of earlier reinstatements (`paid_up_m_init`, `reinstate_count_init`) are not tested. The event is taken as agreed and admissible.
- **The past and the state before.** An event month at or before the valuation month (`event_acts` false) gives the hook −1 and has no effect. A reinstatement month at or before the start of the premium-free state (`prem_free_start_mth()`) has no effect either: the core's `prem_status_mth` keeps the state as it was, since the month does not lie after that start.

On the neutral value `reinstate_m` = 0 the hook is −1, and nothing changes; no error is raised on any point. No check cell is changed.

### The guaranteed factor at a moved *Rentenbeginn*

The guaranteed *Rentenfaktor* `rentenfaktor_guar` (25,00 € per 10 000 €) is promised for the agreed *Rentenbeginn*, `payout_start_mth()`. Where the core's `ret_start_mth()` is another month on a contract before *Rentenbeginn* (`ret_shift_m` not 0, a call in the call phase), the model's `rf_guar_pp()` restates it on the bases of the contract:

    f_g(actual) = f_g(agreed) × ä(agreed) / ä(actual)

with `ä(m) = annuity_pv(m, "annuity")`, the *Rentenbarwert* of 1 € a year from `m` on, with the contract's payment frequency, guarantee period, term and escalation, on the contract's *Rechnungszins* and the annuity table of the tariff (`docs/core.md`, "The present value of an annuity and the *Rentenfaktor*"). An earlier start lowers the factor, a later one raises it. The core's `rf_guar()` reads the restated value, and through it `rf_applied()`, `payout_guar_pp()`, the annuity at *Rentenbeginn* and the guaranteed reserve in payment `res_guar_pp_mth(t)`. The applied factor `rentenfaktor()` is the greater of this guaranteed factor and the current one under `rf_form` `guar_max`, as before.

Where the item is 0 or less, the contract is in payment at the valuation date, it has no *Rentenbeginn*, or the start is the agreed one or lies before inception, the factor is the item's value. The checks of the *Rentenbeginn* in `payout_t()` (no start inside a policy year, no start at or before the valuation month, no point in payment) are unchanged. No check cell is changed.

### The contract's own guaranteed factor

A policy may state its own guaranteed factor in the model point's column `rf_guar_pp`, which can differ from the tariff's: a different conclusion date, a factor reduced or raised against a premium. The column takes precedence over the tariff item. `rf_guar_pp()` therefore reads it first:

    stated = rf_guar_pp column          (where above 0)
    stated = rentenfaktor_guar          (where the column is 0, the tariff)

The first step is the contract's value where it is above 0, the second the tariff item where it is 0 or less. The rest of the cell is unchanged: where the stated factor is 0 or less, or the contract is in payment at the valuation date, has no *Rentenbeginn* or starts at the agreed date, the stated factor is returned; otherwise it is restated at the moved *Rentenbeginn* by the rule of the section above, `stated x ä(agreed) / ä(actual)`. So a contract's own factor follows the same shift as the tariff's.

The column is the precedence, not a second factor: on a point with `rf_guar_pp` = 0, which is every shipped point, the tariff item stands and nothing changes; no error is raised. The core's `rf_guar()`, `rf_applied()`, `payout_guar_pp()` and the reserve in payment `res_guar_pp_mth(t)` follow the restated value without change, as does the applied factor `rentenfaktor()`, the greater of the guaranteed and the current factor under `rf_form` `guar_max`. No check cell is changed.

### The partial capital at *Rentenbeginn*

The capital at *Rentenbeginn*, `M(n−1)`, may be split: a share `s` of it buys the annuity and the rest, `1 − s`, is paid as a *Kapitalabfindung*. The split is the Teilkapital of the contract, `annuitize_share` in the model point, read with `ann_option = annuity`; the model reads it in one cell, `annuitised_share()`:

    s = 0                       if ann_option = cash
    s = annuitize_share         if ann_option = annuity and 0 < annuitize_share < 1   (partial capital)
    s = 1                       otherwise (annuitize_share 0, not set, or 1)

On the neutral value 0 and on 1 the whole capital is annuitised, as before; no error is raised for a value between them. The share acts where the whole annuitisation did, with `s` in place of 1:

- **The maturity.** `claims(t, "MATURITY") = M(n−1) · (1 − s) · pols_maturity(t)` at `t = 12n − 1`: the rest of the capital is paid to every contract that reaches *Rentenbeginn*.
- **The annuity.** The annuity the capital buys is `ann_monthly_pp() = M(n−1) · rentenfaktor() / rf_unit · s`; the instalments of the payout take `s` once, in `payout_guar_inst_pp`.
- **The population.** `pols_payout_start()` is every contract that reaches *Rentenbeginn* as soon as `s > 0`: all policies enter payment, the annuity and the Kapitalabfindung being paid on the same count, so the partial capital does not split the contracts.
- **The refund.** `capital_less_annuity` is struck on `payout_capital_pp() = M(n−1) · s`, the annuitised share; the premium refund is unchanged.
- **The reserve.** The guaranteed annuity the reserve stands on is the guaranteed capital times the guaranteed factor, its instalments times `s`; at *Rentenbeginn* the reserve adds the capital not annuitised, `(1 − s)` of the guaranteed capital, to the cash paid (`res_survival_pp`).

The account, the *Indexjahr* and the charges are unchanged: the partial capital acts at *Rentenbeginn* only, on the capital the account and the guarantee already give. No check cell is changed.

### The fixed surplus annuity in payment (`surplus_use_payout` konstant)

Under `surplus_use_payout` = `konstant` on a contract that is annuitised (`ann_option` = `annuity`), the expected future surplus is paid out in advance as a fixed extra annuity beside the guaranteed one. From *Rentenbeginn* on, every month of payment carries

    payout_sur_pp_mth(t) = payout_sur_pp(t) + sur_ann_rate x payout_guar_pp()

with `sur_ann_rate` = 0.12 (a row of `param_tariff_type.csv`, decision of the owner of 8 December 2026): the guaranteed monthly annuity times 0.12, the same height in every month of payment, from the first. It is not guaranteed; it stands in `claims_annuity_bonus` and the reserve rates the guaranteed annuity alone, as for the rise of `volldynamisch`. The rise of `volldynamisch` (`sur_ann_growth`) is the other form of the surplus annuity and is not changed.

On `volldynamisch`, the neutral value, and on `bar`, the rule changes nothing, and no error is raised. A contract without an annuity (`ann_option` `cash`, guaranteed annuity 0) is not changed either. No check cell is changed.

### The mixed surplus annuity in payment (`surplus_use_payout` teildynamisch and bonusrente)

Under `surplus_use_payout` = `teildynamisch` or `bonusrente` on a contract that is annuitised (`ann_option` = `annuity`), the expected future surplus is split in two. A share `θ` of it raises the annuity at once, and the rest finances a yearly rise of the annuity. From *Rentenbeginn* on, the cell `payout_sur_pp_mth(t)` carries, with `j` the completed years of payment,

    payout_sur_pp_mth(t) = payout_sur_pp(t) + θ x sur_ann_rate x payout_guar_pp()
                           + payout_guar_pp() x ((1 + θ x sur_ann_growth)^j - 1)

with `θ` = `sur_ann_theta` = 0.5 (a row of `param_tariff_type.csv`, decision of the owner of 8 December 2026). The first term is a fixed extra annuity of `θ` times 12 % of the guaranteed monthly annuity, paid in every month of payment from the first; the second is the rise, at each anniversary of *Rentenbeginn*, of the guaranteed annuity by `θ` times the rate `sur_ann_growth`, compounded, so 0 in the first year of payment. With `θ` = 1 the first term is the konstant form's and the rise is the rate `sur_ann_growth`; with `θ` = 0 the rule is the guaranteed annuity alone. Both terms are not guaranteed; they stand in `claims_annuity_bonus`, and the reserve rates the guaranteed annuity alone, as for the other forms.

On `volldynamisch`, `konstant` and `bar`, and on a contract without an annuity, the rule changes nothing, and no error is raised. No check cell is changed.

### The allotted bonus annuity (`bonus_annuity_pp_init`)

A bonus annuity already allotted from surplus before the valuation date is a promised amount, in euros a year per policy, on a deferred contract. It is paid from *Rentenbeginn* on, and the trigger is `bonus_annuity_pp_init` > 0; on the neutral value 0 every cell below returns its value as before, and no error is raised on any point. The column is read only by `payout_sur_pp()` and `bonus_capital_ret_pp()` (and through them `benefit_maturity_pp(t)`, and before *Rentenbeginn* through `bonus_capital_exit_pp(k)`, section "The bonus capital on an exit before Rentenbeginn").

- **The annuity.** The core's hook `payout_sur_pp()` carries the monthly bonus annuity, `bonus_annuity_pp_init` / 12, where `annuitised_share()` is not 0; on `ann_option` `cash` it is 0.0. The instalment is the core's `payout_sur_inst_pp(t)`: in the rhythm of the guaranteed annuity, with the share annuitised taken once, so the bonus annuity is paid beside the guaranteed annuity in the same way. It stands in `claims_annuity_bonus`, not guaranteed, and the reserve rates the guaranteed annuity alone. The surplus forms of `payout_sur_pp_mth(t)` (`volldynamisch`, `konstant`, `teildynamisch`, `bonusrente`) stand on top of this amount, as before, and are not changed.
- **The bonus capital.** `bonus_capital_ret_pp()` is the *Bonusdeckungskapital* per policy at *Rentenbeginn*, with `b` = `bonus_annuity_pp_init` / 12 the monthly bonus annuity:

      B = 0                          if b <= 0
      B = bonus_res_pp_init          if bonus_res_pp_init > 0   (the reserve of the bonus, unaccrued)
      B = b x rf_unit / f            otherwise, f = rentenfaktor() the applied factor, 0 where f <= 0

  The second line takes the column as it stands, without interest; the third is the value of the bonus annuity at the applied *Rentenfaktor*, the inverse of `payout_guar_pp()`.
- **The maturity.** `benefit_maturity_pp(t)` pays the bonus capital for the share not annuitised, in the last policy year of the accumulation only (`duration(t) = acc_len_y() − 1`), so `claims(12n − 1, "MATURITY")` is `(M(n−1) + B) · (1 − s) · pols_maturity(t)`. Where `s` = 1 the value is 0, and where `B` = 0 it is the capital alone, as before. The capital is paid in the frame's last month of the accumulation, as the maturity is.
- **What is not changed.** `mat_pp(k)`, the guarantee `guar_cap_pp(k)`, the reserve and the refund of the account are not changed: the bonus capital does not enter the account, the guarantee or the reserve. The maturity rule is one of the payout; the one place it acts before *Rentenbeginn* is the exit rule of the next section.

No check cell is changed.

### The bonus capital on an exit before Rentenbeginn (`bonus_capital_exit_pp`)

The bonus capital of an allotted bonus annuity belongs to the policyholder as its reserve. A death or a surrender before *Rentenbeginn* therefore pays it in full. The trigger is `bonus_annuity_pp_init` > 0; on the neutral value 0 the rule changes nothing, and no error is raised on any point.

- **The amount.** Let n = `acc_len_y()` and B = `bonus_capital_ret_pp()` as in section "The allotted bonus annuity". An exit in policy year k (0-based, `k = duration(t)` of the month of the exit) carries the amount

      bonus_capital_exit(k) = B      where k < n
      bonus_capital_exit(k) = 0.0    where k >= n

  B is `bonus_res_pp_init` where that is above 0, otherwise `b` x `rf_unit` / f. It is not accrued and not credited with interest, and no *Stornoabzug* is taken from it.
- **The death benefit.** `benefit_death_pp(t)` before *Rentenbeginn* is `db_pp(duration(t)) + term_bonus_exit(duration(t)) + bonus_capital_exit(duration(t))`. The bonus capital is added on top of the death floored account and is not part of `db_pp`, which is not changed. On the neutral value the last term is 0.0 and the benefit is the one before, as before.
- **The surrender benefit.** `benefit_lapse_pp(t)` before *Rentenbeginn* is `cv_pp(duration(t)) + term_bonus_exit(duration(t)) + bonus_capital_exit(duration(t))`. The bonus capital is added without a *Stornoabzug*, as the pro-rata terminal bonus share is.
- **The payment.** The amount is paid in the month of the exit, through `claims(t, "DEATH")` and `claims(t, "LAPSE")` and so through `net_cf(t)`. In the payout, from `payout_t()` on, the rule does not act: the death benefit there is the refund of the core, and the surrender benefit is 0.0.
- **No double payment.** The maturity pays the bonus capital only for the share not annuitised, to the survivors `pols_maturity(t)` in the last month of the accumulation (section "The allotted bonus annuity"). A policy that leaves before that month receives the bonus capital once, on its exit; a survivor receives it once, at the maturity.
- **What is not changed.** `av_pp(k)`, `db_pp(k)`, `cv_pp(k)`, `mat_pp(k)`, the guarantee, the reserve, the *Hoechststandsicherung* ledger, `av_released(k)` and the account roll-forward are not changed, and so is every check cell. The paid amount is insurer money beside the account, as the pro-rata terminal bonus share is.

### The terminal bonus entitlement (`term_bonus_pp_init`)

A terminal bonus entitlement already earned from surplus at the valuation date is a promised amount, in euros per policy, that falls due at *Rentenbeginn* together with the account. The trigger is `term_bonus_pp_init` > 0; on the neutral value 0 the rule changes nothing, and no error is raised on any point. The column is read by `mat_pp(k)` at *Rentenbeginn* and, for an exit before it, by `term_bonus_exit_pp(k)` (section "The pro-rata terminal bonus entitlement on an exit").

- **The amount.** Let X = `term_bonus_pp_init` and n = `acc_len_y()`. In the last policy year of the accumulation the benefit at *Rentenbeginn* is

      M(n-1) = max( av_pp(n) + X, guar_cap_pp(n) )        where X > 0
      M(n-1) = max( av_pp(n), guar_cap_pp(n) )            where X = 0, as before

  Every other policy year carries 0.0, as before.
- **The guarantee.** The entitlement counts towards the *Beitragsgarantie*: the floor `guar_cap_pp(n)` binds only where the account plus the entitlement lies below it.
- **Not accrued.** The entitlement is fixed at the valuation date. It is not accrued further and not credited with interest, and it is not part of the account `av_pp(k)`, the *Hoechststandsicherung* ledger or the reserve of the accumulation.
- **Exits before Rentenbeginn.** A death or a surrender before *Rentenbeginn* does not pay the whole entitlement; it pays the pro-rata share of it described in the next section ("The pro-rata terminal bonus entitlement on an exit"). `db_pp` and `cv_pp` themselves are not changed.
- **The payment.** The entitlement is paid as part of `mat_pp`, and so it flows through `benefit_maturity_pp(t)` for the share not annuitised, through `capital_ret_pp()` for the share annuitised, which buys the annuity through `payout_guar_pp()`, and through `claims(12n-1, "MATURITY")`. The capital of the allotted bonus annuity, `bonus_capital_ret_pp()`, is added on top, as before.
- **What is not changed.** `av_pp(k)`, `guar_cap_pp(k)`, `db_pp(k)` and `cv_pp(k)` and every check cell are not changed.

### The pro-rata terminal bonus entitlement on an exit (`term_bonus_exit_pp`)

A policy that dies or surrenders before *Rentenbeginn* receives the share of the terminal bonus entitlement that its policy years have earned. The trigger is again `term_bonus_pp_init` > 0; on the neutral value 0 the rule changes nothing, and no error is raised on any point.

- **The share.** Let X = `term_bonus_pp_init` and n = `acc_len_y()`. An exit in policy year k (0-based, `k = duration(t)` of the month of the exit) carries the amount

      term_bonus_exit(k) = X x min( 1, (k + 1) / n )        where X > 0 and k < n
      term_bonus_exit(k) = 0.0                              where X = 0, or k >= n

  Year k counts as k + 1 completed years of the n years of the accumulation, and the share is capped at the whole entitlement. From the policy year n on the accumulation is over and the whole entitlement is paid by `mat_pp`, so the share is 0.0 there.
- **The death benefit.** `benefit_death_pp(t)` before *Rentenbeginn* is `db_pp(duration(t)) + term_bonus_exit(duration(t))`, where the second term is zero on the neutral value, so the benefit is `db_pp(duration(t))`, as before. The share is added to the death floored account; the *Mindesttodesfallschutz* floor applies to `db_pp` alone.
- **The surrender benefit.** `benefit_lapse_pp(t)` before *Rentenbeginn* is `cv_pp(duration(t)) + term_bonus_exit(duration(t))`. No *Stornoabzug* is taken from the share.
- **The payment.** The share is paid in the month of the exit, through `claims(t, "DEATH")` and `claims(t, "LAPSE")` and so through `net_cf(t)`. It is not part of the account: `av_released(k)` takes the account of the exits as before, so the account roll-forward is unchanged, and the difference between the paid share and the released account is insurer money, as with the death floor.
- **What is not changed.** `av_pp(k)`, `db_pp(k)`, `cv_pp(k)`, the reserve, the *Hoechststandsicherung* ledger and every check cell are not changed. The entitlement at *Rentenbeginn* of `mat_pp` and the rule of the valuation reserves are not changed.

### The participation in the valuation reserves at Rentenbeginn (`bwr_rate`, `sockel_pp_init`)

The participation in the valuation reserves (*Bewertungsreserven*) is allotted once, at the end of the accumulation, and raises the capital at *Rentenbeginn*. Its amount per policy is the larger of two amounts. The first is the statutory half share of the valuation reserves under the Versicherungsvertragsgesetz, modelled as the share `bwr_rate` = 0.01 (1 %, a row of `param_tariff_type.csv`, decision of the owner, 8 December 2026) of the account at the end of the accumulation. The second is the base amount (*Sockelbetrag*) `sockel_pp_init`, a declared minimum in euros per policy, read from the model point's column where it is above 0. The contract receives the larger of the two; they are not added. The amount counts towards the guarantee as the final surplus does.

The rule is a tariff rule. It has no trigger in the model point: every contract that reaches *Rentenbeginn* receives the share, including a contract whose model point columns all carry their neutral values, so its benefit at *Rentenbeginn* changes. Before *Rentenbeginn* no cash flow moves, and no error is raised on any point. The cell `bwr_ret_pp()` computes the amount, and only `mat_pp(k)` reads it.

- **The amount.** Let A(n) = `av_pp(n)` be the account at the end of the accumulation, which includes the final *Indexjahr*, and let B = `bwr_ret_pp()` = `bwr_rate` x A(n), or max( `bwr_rate` x A(n), `sockel_pp_init` ) where `sockel_pp_init` > 0. With X = `term_bonus_pp_init` as above and n = `acc_len_y()`, the benefit at *Rentenbeginn* is

      M(n-1) = max( A(n) + X + B, G(n) )

  Here G(n) is `guar_cap_pp(n)`, the guaranteed capital. Every other policy year carries 0.0, as before.
- **The guarantee.** The participation counts towards the *Beitragsgarantie*: the floor `guar_cap_pp(n)` binds only where the account plus the entitlements lies below it.
- **Not carried forward.** The amount is struck once at *Rentenbeginn*. It is not carried forward further and not credited with interest, and it is not part of the account `av_pp(k)`, the *Hoechststandsicherung* ledger or the reserve of the accumulation.
- **Exits before Rentenbeginn.** A death or a surrender before *Rentenbeginn* does not pay it: `db_pp` and `cv_pp` are not changed.
- **The payment.** It is paid as part of `mat_pp`, so it flows through `benefit_maturity_pp(t)`, `capital_ret_pp()` and `claims(12n-1, "MATURITY")` in the same way as the terminal bonus entitlement.
- **What is not changed.** `av_pp(k)`, `guar_cap_pp(k)`, the death and surrender benefits and every check cell are not changed.

## Known modeling pitfalls

These are the specific ways an implementation of *this* product looks right and is wrong. **Each one is
a test** in `tests/test_indexpolice_de.py`.

**Pitfalls 2, 3 and 4 now have an external check.** Allianz publishes two worked *Indexjahre* on the
EURO STOXX 50 at an exemplary Cap of 3,2 % and *Partizipationssatz* of 75,00 % [S2] [S5], and the
arithmetic is delib's. In **2020/2021** the twelve monthly movements were +18,06 %, +2,26 %, −2,52 %,
+4,45 %, +7,78 %, +1,42 %, +1,63 %, +0,61 %, +0,62 %, +2,62 %, −3,53 %, +5,00 %; four of them capped to
3,20 %, the three negative months passing through **in full**, the twelve **summed** to **15,90 %**, and
75 % of that credited as an *Indexpartizipation* of **11,92 %** — against a point-to-point index gain of
43,69 %. In **2021/2022** the same arithmetic summed to **−26,96 %** and the *maßgebliche Jahresrendite*
was **0 %**. The carrier's own footnote is pitfall 3 stated by the insurer: "Die Wertentwicklung des
EURO STOXX 50® ergibt sich aus der Differenz der Kurse zu Beginn und zum Ende des Betrachtungszeitraumes,
**nicht aus der Summe der monatlichen Wertentwicklungen**." Re-running that table through this model's
`index_sum` and `index_credit_rate` at `cap = 0.032` reproduces 15,90 % and 0 % and would be a
worthwhile addition to the test file; **it is not in the shipped tests**, whose anchors are the
research file's constructed Examples A and B.

**One structural gap the same document exposes.** Allianz applies a monthly Cap **and** a
*Partizipationssatz* to the capped sum; delib's `cap` payoff form has no participation factor (`w` is
the election share) and its `quote` form has no cap, so `X(t) = q · max(S(t), 0) · G(t)` — the actual
Allianz payoff — is not expressible by those two forms. The form `cap_quote` (paragraph "The `cap_quote`
form") expresses it on the capped sum: the rate is `max(q · S(k), 0)`, and the two shipped forms keep their
values, so the worked example does not move.

1. **Treating the contract as unit-linked.** There is no *Anlagestock*, no unit price and no fund value:
   the capital is in the *Sicherungsvermögen* and the surrender value is a reserve [R15] [REG-R7]
   [REG-R28]. Assert that no `unit_price` / `fund_value` cells exists, that `cv_pp(k)` derives from
   `av_pp`, and that a negative index year never reduces the account:
   `av_pp_at(k,"AFT_CREDIT") ≥ av_pp_at(k,"AFT_GUAR")` in every policy year.
2. **Flooring each month at zero.** `x(m) = min(r, C)` has **no lower bound**. On the anchor's `k = 9`
   (research Example B, policy year 10) the correct sum is **−2,60 %** and the credit is **0,00 €**; an
   implementation that floors each capped month gets `S = +12,60 %` and credits something. Assert
   `index_sum(9) < 0` and `index_credit_pp(9) == 0.0`.
3. **Compounding the capped returns instead of summing them.** The contractual formula is a **sum**. On
   `k = 8` (Example A, policy year 9) assert `index_sum(8) == 0.0890` exactly, and that the twelve
   `index_return_capped_mth(t)` of months 96 to 107 sum to it; compounding the same
   twelve capped returns gives **8,9599 %**, an error of 0,0599 points — small enough to look like
   rounding and large enough to be wrong at every duration.
4. **Applying the floor to the compounded raw return.** On `k = 9` the raw year return is
   `Y(9) = +6,4402 %` — **the index rose and the credit is zero**. An implementation that computes
   `max(Y, 0)` credits 6,44 %, and one that computes `max(q·Y, 0)` on the Cap model point credits
   3,86 %. Assert `index_return_year(9) > 0` while `index_credit_rate(9) == 0.0` on model point 1.
5. **Striking the participation on the wrong base.** `G(t) = av_pp(k)`, **before** the year's premium
   and before the year's charges — no longer **[std]** but the rule in both retrieved AVB, which
   exclude the year's premiums and *Zuzahlungen* from the *Bezugsgröße* ([S2] Ziffer 3.3, [S7] § 3
   Ziffer 2). Assert `index_base_pp(k) == av_pp(k)` in every policy year, and that on
   the anchor `index_credit_pp(0) == 0.0` even though `index_credit_rate(0) > 0` — the base is zero at
   inception. A model striking the base after the premium credits a first-year amount that does not
   exist.
6. **Crediting the index *and* the declared surplus.** They are alternative applications of **one**
   budget [R1] [R8]. Assert `check_surplus_alloc()`; assert `surplus_credit_pp(k) == 0.0` in every policy
   year on model point 1 (`w = 1`) and `index_credit_pp(k) == 0.0` in every policy year on model point 11
   (`w = 0`);
   and assert model point 12 (`w = 0,5`) splits the budget exactly in half.
7. **Adding the declared rate on top of the guaranteed rate.** The market's *laufende Verzinsung*
   **is** the guarantee plus the surplus, not a further credit above it [REG-R53]. In the index arm the
   surplus is not credited at all. Assert that on model point 9 (`zero_path`, `w = 1`) the account grows
   at exactly `(1 − γ)(1 + i_g)` on the post-premium balance every year, and that on model point 11
   (`w = 0`) it grows by exactly `i_g` plus `b·G(t)` and by nothing more.
8. **Crediting the *Indexjahr* to the lives that left during it.** Credits go to
   `pols_surv_year_end(k)`, not to `pols_if(12k)`. Assert `check_av_roll_fwd()` in every policy year, and
   assert `index_credit(t) == index_credit_pp(k) * pols_if_at(t, "AFT_LAPSE")`.
9. **Paying a pro-rata index credit on a mid-year exit.** No credit in the year of exit — the rule in
   both retrieved AVB, which credit the participation only at the start of the following *Indexjahr*
   ([S2] Ziffer 3.3, [S7] § 3 Ziffer 5) and add nothing pro rata for the running one. Assert
   `db_pp(k) == max(av_pp_at(k,"AFT_GUAR"), death_min_rate * beitragssumme())` exactly, with no index term,
   and that `av_pp_at(k,"AFT_GUAR") < av_pp(k+1)` in every year the index credited something — the
   benefit is struck on the balance **before** the year's credits. Assert it on that balance and not
   on `db_pp` itself: the *Mindesttodesfallschutz* floor of 32 400,00 € exceeds the anchor's account
   until `k = 12` (policy year 13), so the death benefit before then is larger than the account at any
   timing, which is what a floor is for.
10. **Testing the lock-in as "the account never falls".** It is the **credits** that ratchet, not the
    balance. On model point 13 (`rechnungszins = 0,25 % = γ`) the account is flat or falling once premiums
    stop, while `guar_cap_pp` is still monotone. Assert `check_lock_in()` on every point **and** that
    `av_pp(k+1) < av_pp(k)` for at least one `t` on model point 13 — the invariant that would fail if
    the ratchet had been written on the wrong quantity.
11. **Running the guarantee as an annual guaranteed rate on the reserve.** *Neue Klassik*: the
    *Beitragsgarantie* is owed **at *Rentenbeginn* only** — the retrieved Perspektive KID puts it
    exactly so, "Dieser Schutz vor künftigen Marktentwicklungen gilt jedoch nicht, wenn Sie vor dem
    vereinbarten Rentenbeginn einlösen" [S6], and R+V's AVB § 1 Ziffer 2 owes 90 % of premiums "zum
    vereinbarten Rentenbeginn" [S7]. Assert that `guar_cap_pp(k)` never
    enters a benefit before `t = n−1`, that `av_pp(k) < guar_cap_pp(k)` is permitted at intermediate
    `t`, and that `claims_maturity(n−1) == max(av_pp(n), guar_cap_pp(n)) * pols_maturity(n−1)`.
12. **Forgetting the *Beitragsgarantie* floor at *Rentenbeginn*.** Assert that on model point 9 the
    floor **binds**: `mat_pp(n−1) == guar_cap_pp(n) > av_pp(n)`, and that it does **not** bind on the
    anchor. A model with no floor and a model with a floor that never binds look identical on twelve of
    the thirteen points of the tariff.
13. **Confusing the § 169 Abs. 3 floor with the *Höchstzillmersatz*.** Two different rules with two
    different functions: the DeckRV governs what may be **reserved**, § 169 VVG what must be **paid**
    [REG-R16] [REG-R28]. Assert that with `acq_spread_years = 5` the shadow account equals the tariff account
    in every policy year (the floor is a no-op) while the 2 % *Stornoabzug* still bites, and that
    `cv_pp(k) < av_pp_at(k,"AFT_GUAR")` on every point with `surr_charge_on = 1`.
14. **Double-charging or mis-basing the *Ratenzahlungszuschlag*.** `φ` multiplies the premium
    **collected** and does **not** enter the *Beitragssumme*. On model point 4 (monthly) assert
    `prem_pp(k) == 2 400,00 × 1,05 == 2 520,00` while `beitragssumme() == 2 400,00 × 32 == 76 800,00`,
    so the acquisition charge and the 50 % death floor are unchanged by the payment frequency.
15. **Letting the Cap and the option budget be independent parameters.** They are not: the Cap is the
    level at which the option strip costs the budget. Assert `index_budget_ratio()` — total index credits
    over total option budget — and report it beside the worked example. At the shipped pair it is
    **not** 1, and the notes say which way and why (assumption class (b), footnote 2).
16. **Assuming the *Wahlrecht* is exercised optimally, or that its path is known.** It is a
    **behavioural** assumption, not a contractual one. Assert that model point 11 (`always_safe`)
    reproduces a *klassische Rentenversicherung* exactly — every index cells evaluates, none of them
    reaches the account — and that model point 10 (`switch_at_15`) has `index_credit_pp(k) == 0.0` for
    every `t ≥ 15` and `surplus_credit_pp(k) == 0.0` for every `t ≤ 14`.
17. **A lapse assumption flat in duration.** The duration-12 tax threshold is the strongest single
    driver of German surrender behaviour [R14] [REG-R45]. Assert `lapse_rate(11) > lapse_rate(10)` —
    policy year 12 against policy year 11 — and `lapse_rate(proj_len() − 1) == 0.0` while
    `lapse_rate_base(proj_len() − 1)` is still the table's 2 %.
18. **Reporting the credits inside `net_cf`.** `guar_int`, `surplus_credit` and `index_credit` are state
    movements; they reach the insurer's cash flow only through a benefit. Assert `check_net_cf()`, and
    assert that `net_cf` is unchanged when the three columns are dropped from the frame.

---

## Policyholder behaviour modelling

All formulas are **[std]** reference constructions; there is no German calibration evidence for any of
them, and none for this product specifically.

- **Base surrender.** The duration table above, with its year-12 step at the tax threshold and its zero
  in the final policy year. Cumulative surrender over the anchor's 27 years is a material fraction of
  the cohort, so the assumption governs how much of the ratcheted late-duration capital is ever carried
  to *Rentenbeginn*.
- **The *Wahlrecht* election.** Four shipped paths, base run `w = 1`. **The base run is a modelling
  choice, not a claim about behaviour**: the product exists to demonstrate the index mechanic, and a
  base run in the safe arm would reduce it to `RV_DE_S`. The alternative belief — that policyholders are
  inert and never revisit an election made at inception — is equally unevidenced and is the reason
  `switch_at_15` and `half_half` are shipped rather than described.
- **Dynamic surrender is not modeled, and the reason is specific to this product.** On a
  *fondsgebundene* contract a falling account value drives surrender; here the account cannot fall from
  the index, so the natural dynamic driver is absent. The candidate driver that *is* present — a run of
  zero *Indexjahre*, which at the research file's parameters is expected about two years in three — is
  a **disappointment** effect with no published calibration, and inventing one would put a large
  unevidenced number at the centre of the result. A reference multiplier for a user who wants one:
  `M(t) = 1 + λ · (number of consecutive zero credits ending at t − 1)`, with `λ = 0` in the base run.
- **The mid-year-exit incentive is not modeled either.** With no credit in the year of exit, a rational
  policyholder surrenders just after an *Indexjahr* ends. The monthly grid can now represent the
  alternative — an exit falls in the month it happens and the eleven unfavourable months are rows of
  the frame — so what is missing is no longer the grid but the **behaviour**: the surrender rate is
  unconditional and no published calibration of a timing response exists.
- **What the model deliberately does not do.** No *Beitragsfreistellung* decrement (the paid-up
  account diverges from the premium-paying one at the moment of conversion and tracking it needs a
  conversion-cohort ledger [REG-R28]); no *Dynamik* take-up; no *Zuzahlungen* beyond the one agreed payment of `topup_m` (section "The agreed Zuzahlung"); no *Kapitalwahlrecht*
  election **rate** — `ann_option` is a model-point configuration, and treating it as a take-up rate
  would stand in for a tax comparison the model does not perform [R14] [REG-R45].

---

## Worked example

**Configuration.** Model point 1, the anchor cell, in full: `point_id = 1`;
`policy_id = "DE-IDX-0001"`; `sex = M`; `issue_age = 40`; `duration_m_init = 0`, so `t_start() = 0` and the
table below is the **entire** projection; `pols_if_init = 1.0`; `ret_age = 67`, hence
`proj_len_y() = 67 − 40 = 27` policy years and `proj_len() = 324` months, `t = 0 … 323`;
`prem_form = regular`; `prem_gross_level_pp = 2 400,00 €` (the annual-mode
*Jahresbeitrag*, i.e. the research file's 200,00 € a month taken annually); `prem_freq = annual`, so
`prem_freq_load() = 1,000` and the premium collected equals the premium due; `prem_term_m = 324`, 27 years, premiums
payable throughout, so `beitragssumme() = 27 × 2 400,00 = 64 800,00 €`; `av_pp_init = 0,00 €`;
`lockin_pp_init = 0,00 €`; `prem_cum_pp_init = 0,00 €`; `guar_level = 0,90`, a *Beitragsgarantie* of
`0,90 × 64 800,00 = 58 320,00 €` at *Rentenbeginn* plus every locked-in credit; `rechnungszins = 0,0100`,
the *Höchstrechnungszins* for 2025–2026 [R7] [R18] [REG-R15]; `payoff_form = "cap"`;
`index_id = "eqidx_vol17"`, so the Cap is 3,00 % a month and the *Indexjahre* at `k = 8` and `k = 9`
are the research file's Examples A and B; `elect_id = "always_index"`, so `w(k) = 1,00` in every one of
the 27 years and the safe arm is never used; `death_min_rate = 0,50`, a *Mindesttodesfallschutz* floor
of `0,50 × 64 800,00 = 32 400,00 €`; `ann_option = "annuity"`; `surr_charge_on = 1`.

**Assumptions, each tagged.** Guaranteed rate `i_g = 1,00 %` a year, credited on the post-charge balance
— the contract's *Rechnungszins*, at the *Höchstrechnungszins* for 2025–2026 [R7] [R18] [REG-R15].
Declared surplus rate `b(k) = 2,50 %` a year of `G(k)`, level over all 27 years **[std]** — the option
budget, consistent with the 2026 market averages [R20] [REG-R53]. Election `w(k) = 1,00` for every `k`
**[std]**, so `opt_budget_pp(k) = 2,50 % × G(k)` and `surplus_credit_pp(k) = 0,00 €` throughout.
Monthly Cap `C(k) = 3,00 %` for every `k` **[std]**, the midpoint of a 1,5–5,0 % band that no carrier
document could confirm. *Partizipationsquote* `q(k) = 60 %` **[std]**, carried but unused on this point.
Monthly index returns from `eqidx_vol17` **[std]**: 40 years × 12 months from
`numpy.random.default_rng(20260829).normal(0.0060, 0.0500, size=(40, 12))` rounded to four decimal
places — a monthly mean of 0,60 % and standard deviation of 5,00 %, an annualised 17,3 % — with row
`k = 8` replaced by Example A (1,80 / −2,40 / 4,60 / 0,90 / −3,70 / 2,20 / 3,40 / −1,10 / 0,40 / 5,20 /
−0,80 / 2,60 per cent) and row `k = 9` by Example B (6,50 / −2,10 / 5,80 / −1,90 / −2,40 / 4,20 /
−3,10 / 0,60 / −2,80 / 5,10 / −1,70 / −1,20 per cent). Mortality `mort_be_factor = 0,75` times the table factory's `dav2008t_proxy`,
`q(M, x) = 0,00022 + 2,8820182383e-05 × 1,10^x` **[std]**, so
`mort_rate(0) = 0,75 × 0,00152438 = 0,00114328` at attained age 40; DAV 2008 T
and DAV 2004 R are cited by name and never shipped [REG-R48] [REG-R49]. Surrender
`lapse_rate_base` = 5 % in policy years 1–2 (`k = 0, 1`), 3 % in policy years 3–11, 6 % in policy year
12 (`k = 11`), 2 % from policy year 13 **[std]**, with `lapse_rate` zero through the whole final policy
year `k = 26` because its end is *Rentenbeginn*. Acquisition charge
`charge_acq_bsum_once = 2,5 %` of the *Beitragssumme* **[std]** — `0,025 × 64 800,00 = 1 620,00 €` — spread
over `acq_spread_years = 5` premium-paying years at `324,00 €` a year, inside the DeckRV § 4
*Höchstzillmersatz* of 25 ‰ [REG-R16] (40 ‰ and 4,0 % for the generations 2007, 2012 and 2013, whose cap is `charge_acq_cap_bsum_once`). Premium charge `β = 3 %` of each gross premium **[std]**, i.e.
`72,00 €` a year. Reserve charge `γ = 0,25 %` a year of the post-premium balance **[std]**. Acquisition
expense `expense_acq_bsum_once = 2,5 %` of the *Beitragssumme* **[std]**, `1 620,00 €` incurred in full at
inception. Maintenance expense `36,00 €` a year inflating at `expense_infl = 2,0 %`, the house-wide rate (acceptance of 2026-11-09). *Stornoabzug*
`stornoabzug_rate = 2 %` of the base surrender value **[std]**. *Rentenfaktor* `25,00 €` per 10 000 € per
month, guaranteed and current equal **[std]**. No claim expense, no *Dynamik*, no *Beitragsfreistellung*,
no dynamic behaviour module, no discounting.

All amounts in euros; `pols_if` to six decimals, cash flows and balances to the cent. The **Total** row
is summed **at full precision and then rounded**, not summed from the rounded cells.

**The projection.** The cash flow columns are `Projection[1].result_cf_annual()`, the monthly frame
summed into policy years; `guar_int`, `index_credit` and `av` are `result_index()`, the annual state.
The key is the 0-based policy year `k = policy_year − 1`, so row `k` covers months `12k … 12k + 11`.
`surplus_credit` is **0,00 € in every year** — the anchor elects the index arm in all 27 — and
`liability_cf` is exactly `−net_cf`; both are omitted here for width. `av` is a **balance**, so its
column is deliberately not totalled: adding twenty-seven opening balances is not a quantity.

| k | x(k) | pols_if | premiums | claims_death | claims_lapse | claims_maturity | expenses | guar_int | index_credit | av | net_cf |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 40 | 1.000000 | 2,400.00 | 36.19 | 98.87 | 0.00 | 1,655.15 | 19.99 | 0.00 | 0.00 | 609.80 |
| 1 | 41 | 0.948914 | 2,277.39 | 37.28 | 188.33 | 0.00 | 34.02 | 38.08 | 81.80 | 1,915.84 | 2,017.77 |
| 2 | 42 | 0.900349 | 2,160.84 | 38.80 | 163.83 | 0.00 | 33.24 | 55.21 | 186.85 | 3,730.96 | 1,924.97 |
| 3 | 43 | 0.872161 | 2,093.19 | 40.88 | 217.14 | 0.00 | 32.84 | 73.18 | 1,204.45 | 5,588.90 | 1,802.33 |
| 4 | 44 | 0.844755 | 2,027.41 | 43.11 | 297.62 | 0.00 | 32.44 | 100.31 | 0.00 | 8,363.74 | 1,654.24 |
| 5 | 45 | 0.818103 | 1,963.45 | 45.50 | 346.72 | 0.00 | 32.04 | 116.87 | 41.81 | 9,812.15 | 1,539.19 |
| 6 | 46 | 0.792179 | 1,901.23 | 48.04 | 394.02 | 0.00 | 31.64 | 132.83 | 0.00 | 11,472.02 | 1,427.52 |
| 7 | 47 | 0.766955 | 1,840.69 | 50.76 | 437.12 | 0.00 | 31.25 | 147.37 | 0.00 | 12,988.58 | 1,321.57 |
| 8 | 48 | 0.742406 | 1,781.77 | 53.66 | 477.37 | 0.00 | 30.85 | 160.96 | 1,241.03 | 14,408.05 | 1,219.89 |
| 9 | 49 | 0.718504 | 1,724.41 | 56.75 | 551.59 | 0.00 | 30.45 | 186.01 | 0.00 | 16,974.64 | 1,085.62 |
| 10 | 50 | 0.695227 | 1,668.54 | 60.03 | 585.51 | 0.00 | 30.05 | 197.47 | 0.00 | 18,178.06 | 992.95 |
| 11 | 51 | 0.672547 | 1,614.11 | 62.63 | 1,233.75 | 0.00 | 29.23 | 208.07 | 0.00 | 19,293.91 | 288.51 |
| 12 | 52 | 0.630326 | 1,512.78 | 68.35 | 417.18 | 0.00 | 28.47 | 211.11 | 825.39 | 19,696.20 | 998.79 |
| 13 | 53 | 0.615721 | 1,477.73 | 81.63 | 455.01 | 0.00 | 28.36 | 230.29 | 0.00 | 21,653.15 | 912.73 |
| 14 | 54 | 0.601269 | 1,443.05 | 93.39 | 475.15 | 0.00 | 28.25 | 240.53 | 0.00 | 22,713.19 | 846.26 |
| 15 | 55 | 0.586957 | 1,408.70 | 106.44 | 494.13 | 0.00 | 28.12 | 250.19 | 0.00 | 23,714.95 | 780.00 |
| 16 | 56 | 0.572772 | 1,374.65 | 120.91 | 511.95 | 0.00 | 27.99 | 259.27 | 0.00 | 24,658.21 | 713.81 |
| 17 | 57 | 0.558701 | 1,340.88 | 136.92 | 528.60 | 0.00 | 27.84 | 267.76 | 0.00 | 25,542.60 | 647.53 |
| 18 | 58 | 0.544729 | 1,307.35 | 154.60 | 544.06 | 0.00 | 27.68 | 275.67 | 0.00 | 26,367.61 | 581.02 |
| 19 | 59 | 0.530843 | 1,274.02 | 174.10 | 558.31 | 0.00 | 27.51 | 282.97 | 0.00 | 27,132.56 | 514.10 |
| 20 | 60 | 0.517028 | 1,240.87 | 195.57 | 571.35 | 0.00 | 27.32 | 289.68 | 0.00 | 27,836.61 | 446.63 |
| 21 | 61 | 0.503269 | 1,207.85 | 219.16 | 583.15 | 0.00 | 27.12 | 295.76 | 0.00 | 28,478.74 | 378.43 |
| 22 | 62 | 0.489552 | 1,174.92 | 245.02 | 593.67 | 0.00 | 26.90 | 301.22 | 0.00 | 29,057.78 | 309.33 |
| 23 | 63 | 0.475861 | 1,142.07 | 273.33 | 602.90 | 0.00 | 26.66 | 306.03 | 0.00 | 29,572.37 | 239.18 |
| 24 | 64 | 0.462182 | 1,109.24 | 304.23 | 610.80 | 0.00 | 26.40 | 310.19 | 0.00 | 30,020.98 | 167.80 |
| 25 | 65 | 0.448499 | 1,076.40 | 337.90 | 617.33 | 0.00 | 26.12 | 313.67 | 0.00 | 30,401.88 | 95.05 |
| 26 | 66 | 0.434798 | 1,043.51 | 377.94 | 0.00 | 31,584.64 | 26.05 | 316.46 | 0.00 | 30,713.22 | −30,945.11 |
| **Total** | — | — | **42,587.06** | **3,463.12** | **12,555.47** | **31,584.64** | **2,413.96** | **5,587.17** | **3,581.33** | — | **−7,430.12** |

The **Total** row is the sum **at full precision, then rounded**, over all 324 months. Five of the
eight totals differ from the sum of the twenty-seven already-rounded annual cells, each by one to
three cents: `premiums` 42 587,06 € against 42 587,05 €, `claims_lapse` 12 555,47 € against
12 555,46 €, `expenses` 2 413,96 € against 2 413,99 €, `guar_int` 5 587,17 € against 5 587,15 €, and
`net_cf` −7 430,12 € against −7 430,09 €. **Assert the full-precision totals**; a test written against
the rounded column will fail on five of them and look like a modelling error.

The shape is the one a *Zillmer*-financed savings contract has and no other: a **first year that is
almost the whole story of the strain** — 1 620,00 € of acquisition expense against 2 400,00 € of
premium, so the first policy year nets 609,80 € rather than the 2 000 € the premium suggests, and
within it the first **month** nets +765,47 € while the other eleven are each mildly negative — then
twenty-five thin positive years while the account builds, then one very large negative year when the
whole surviving cohort's capital falls due at once. The surrender spike in policy year 12 (`k = 11`,
1 233,75 € against 585,51 € the year before) is the § 20 Abs. 1 Nr. 6 EStG threshold in the lapse
table and nothing else.

**What the monthly grid moved, against the annual-step model this replaced.** Premiums, the maturity
and the whole annual layer are **identical**: the account, every *Indexgutschrift*, the
*Höchststandsicherung* ledger, the guaranteed capital and the surrender value are bit-identical on all
thirteen model points. Two columns moved:

| Column | Annual grid | Monthly grid | Why |
|---|---|---|---|
| `claims_death` / `claims_lapse` | 3 496,07 € / 12 527,43 € | **3 463,12 € / 12 555,47 €** | Deaths and surrenders compete month by month rather than once a year. The total exits at every anniversary are unchanged; the split is not |
| `expenses` | 2 425,59 € | **2 413,96 €** | A policy leaving mid-year bears administration for the months it was there |

### Independent checks

Six checks. Four rebuild a number in the table by a route the model does not take, and two are
closure identities — the decrements, and the cash flow statement itself.

**1. The first policy year `k = 0` — contractual policy year 1 — rebuilt end to end with a calculator.**
The acquisition charge is `0,025 × 64 800,00 = 1 620,00 €` over five years, `324,00 €` a year; the
administration charge is `0,03 × 2 400,00 = 72,00 €`; so `P⁺(0) = 2 400,00 − 324,00 − 72,00 =
2 004,00 €`. The account opens at zero, so `av_pp_at(0,"AFT_PREM") = 2 004,00`, the reserve charge is
`0,0025 × 2 004,00 = 5,01 €`, `av_pp_at(0,"AFT_CHARGE") = 1 998,99` and the guaranteed interest is
`0,01 × 1 998,99 = 19,9899 €` — the table's `guar_int` of **19,99**, on `pols_if(0) = 1`. That leaves
`av_pp_at(0,"AFT_GUAR") = 2 018,9799 €`, and the year's two benefit amounts follow from it: the
*Mindesttodesfallschutz* floor `0,50 × 64 800,00 = 32 400,00 €` dominates the account, so
`D(0) = 32 400,00 €`, and the surrender value is `V(0) = 2 018,9799 × 0,98 = 1 978,6003 €`. **Every
line so far is annual and is unchanged by the move to a monthly grid.**

The **decrements** are where the month enters. The year's rates are
`q_d = 0,75 × 0,00152438 = 0,00114328` at attained age 40 — `mort_be_factor` times the rate of
`dav2008t_proxy` for a man of 40, `0,00022 + 2,8820182383e-05 × 1,10^40` — and `w_l = 0,05`; their
geometric twelfths are `q^m_d = 1 − (1 − 0,00114328)^(1/12) = 0,00009532` and
`w^m_l = 1 − (1 − 0,05)^(1/12) = 0,00426532`, and twelve months of each compound back to the year
exactly, so `pols_if(12) = 0,948914` — the table's second row to six decimals, and the annual grid's
own number. Summed over the twelve months the year produces **0,001117** deaths and **0,049969**
surrenders, against the annual grid's 0,001143 and 0,049943: the competing-decrement shift, total
exits unchanged. Hence `claims_death = 32 400,00 × 0,001117 = 36,19 €` and
`claims_lapse = 1 978,6003 × 0,049969 = 98,87 €`. Expenses are `1 620,00` in the first month plus
twelve twelfths of `36,00` on a falling in-force, `1 655,15 €` in all. The year nets
`2 400,00 − 36,1859 − 98,8692 − 0 − 1 655,1491 = 609,7958 €`, the table's 609,80 €, of which
**+765,47 €** falls in the first month — the whole *Beitrag* against the whole acquisition expense —
and the other eleven lie between −14,46 € and −13,85 €. Every figure in the first row is reproduced
without the model.

**2. The *Indexjahr* of `k = 8` — policy year 9 — rebuilt on its own terms.** The twelve capped
monthly returns of research Example A sum to `S(8) = +8,90 %` (table below), which is positive, so
`ρ(8) = 8,90 %`. On the monthly grid those twelve are rows 96 to 107 of the frame and are readable one
by one as `index_return_capped_mth(t)`; their sum is `index_sum(8)` by construction, which the test
module asserts. The base is the **opening** balance `G(8) = av_pp(8) = 19 407,2450 €`, giving
`X(8) = 0,0890 × 19 407,2450 = 1 727,2448 €` per policy; the credit goes to the survivors of all twelve
months, `pols_surv_year_end(8) = 0,718504`, so
`index_credit(8) = 1 727,2448 × 0,718504 = 1 241,0331 €` — the table's **1 241,03**, and the annual
grid's figure to the cent. Two contrasts a reader can check on the same twelve numbers: **compounding**
the capped returns instead of summing them gives 8,9599 %, and the **raw** year return is
`Y(8) = +13,4548 %` against a raw sum of +13,10 %.

**3. The decrement closure.** Summed over all 324 **months**, deaths **0,068114**, surrenders
**0,502230** and maturities **0,429656** add to **1,000000** exactly — the whole opening cohort, with
nothing left in force at `t = 324`. This is `check_pols_roll_fwd()`'s second condition, and it is built
by direct summation over the exit cells with no reference to the recursion that produced `pols_if`. The
maturity count is the annual grid's to fourteen decimals; deaths and surrenders have traded 0,000718 of
a policy between them, which is the competing-decrement shift over the whole projection.

**4. The account roll-forward in policy year `k = 8`, at fund level.**

    av(8)              14,408.0474      = av_pp(8) x pols_if(96)
    + prem_to_av(8)     1,728.3202      = 2,328.00 x 0.742406
    − av_charge(8)         40.3409      = 54.3381 x 0.742406
    + guar_int(8)         160.9603
    + surplus_credit(8)     0.0000      w(8) = 1, so the safe arm is empty
    + index_credit(8)   1,241.0331      to pols_surv_year_end(8), not to pols_if(96)
    − av_released(8)      523.3804      = 21,897.7159 x (0.0016561 + 0.0222450)
    -------------------------------
    = av(9)            16,974.6398      the table's next row

Every term is struck on a **different population**, which is the whole difficulty of this product: the
premium, the charge and the guaranteed interest on the year's opening in-force `pols_if(12k)`, the
credit on the survivors of all twelve months, and `av_released` on the year's two exits at the balance
they left with. This is `check_av_roll_fwd()`, and it is stated **per policy year**: the account is
defined at anniversaries and the *Indexjahr* settles only at the year end, so there is no monthly
residual to write. The exits are summed over the year — 0,0016561 deaths and 0,0222450 surrenders
against the annual grid's 0,0016794 and 0,0222218 — and their total, which is what the balance
release depends on, is unchanged.

**5. The cash flow statement closes on the Total row.** `42 587,06 − 3 463,12 − 12 555,47 −
31 900,46 − 2 413,96 = −7 745,95 €`, which is the `net_cf` total of −7 745,97 € to the cent of the
rounded terms, and at full precision
`42 587,057716 − 47 919,067742 − 2 413,961019 = −7 745,971045`, where `47 919,067742` is the claims of
the 3 463,12 € and 12 555,47 € exits and the maturity of 31 900,46 €, the last of them raised by the
participation of 315,85 € at *Rentenbeginn*. Note what is **not** in it: the
guaranteed interest of 5 587,17 € and the index credits of 3 581,33 € are movements of the
policyholder's account, live in `result_index()` rather than in the cash flow statement, and adding
them would move `net_cf` by 9 168,50 €. This is `check_net_cf()`, and it is asserted in every one of
the 324 months.

**6. The guarantee at *Rentenbeginn*.** The ledger closes at
`credit_cum_pp(27) = 4 851,4383 €` — its value at policy year `n = 27`, the sum of the per-policy index
credits over the 27 years, the safe arm being empty — and the *Beitragsgarantie* at
`0,90 × 64 800,00 = 58 320,00 €`, so the guaranteed capital is `guar_cap_pp(27) = 63 171,4383 €`. The
account stands at `av_pp(27) = 73 511,3936 €`, above it. The participation in the valuation reserves at
*Rentenbeginn* adds `bwr_ret_pp() = 0,01 × 73 511,3936 = 735,1139 €` (`bwr_rate` = 0,01, and no base amount
on the anchor), so `mat_pp(26) = 74 246,5075 €`, which is still above the guarantee, and the floor
**does not bind** on the anchor. The maturity cash flow
is `74 246,5075 × 0,429656 = 31 900,46 €`, the table's last row. Reported beside it, and **not a cash
flow of this model**: `ann_monthly_pp() = 73 511,3936 / 10 000 × 25,00 = 183,78 €` a month.

### The budget diagnostic

`index_budget_ratio()` on the anchor is **0,2082** — total index credits 4 851,44 € against a total
option budget of 23 298,38 €. That is a long way from 1 and it needs reading carefully, because two
different things are in it.

- **On rates**, the twenty-seven *Indexjahre* credited an average of **2,1330 %** against a budget of
  2,50 %, a ratio of **0,853**. That is the like-for-like comparison, and it is consistent with the
  research file's expectation of about 2,97 % a year at these parameters, one realised path being a
  sample of size 27 from a distribution with a 65 % chance of zero in any year.
- **On amounts** the ratio collapses to 0,2082, and the reason is **timing, not pricing**: the path
  credits at a positive rate in policy years `k = 0, 1, 2, 3, 5, 8` and `12`, and in none after `k = 12` —
  and the rate of 12,04 % at `k = 0` lands on a base of zero — so the six years that actually credit all
  fall while the account is small and the twenty-one that do not fall while it is large. `G(t)` runs
  from 0,00 € at `k = 0` to 70 637,97 € at `k = 26`, and a rate ratio weighted by `G(k)` is dominated
  by the late years.

Both numbers are worth having and neither should be quoted alone. What the pair says about the shipped
parameters is that **the Cap and the option budget are not badly mismatched on this path** — 0,853 on
rates — while the amount ratio is a warning that a single deterministic index path cannot calibrate
anything. The research file's own risk-neutral arithmetic points the other way, pricing the strip at
about 1,7 % of `G` against a 2,50 % budget, i.e. a 2,50 % budget would buy a cap somewhat **above**
3,00 %. **A calibrated model would solve for the Cap; this one is given both and reports the
discrepancy**, which is the honest treatment when neither number could be established for any carrier.

### The two *Indexjahre* the mechanic turns on

`k = 8` and `k = 9` of `eqidx_vol17` — policy years 9 and 10 — are the research file's constructed
Example A and Example B, wired into the shipped path so that the model reproduces them rather than
restating them. Monthly returns in per cent, Cap `C = 3,00 %`:

| Month `m` | A: `r(8,m)` | A: `min(r, C)` | B: `r(9,m)` | B: `min(r, C)` |
|---|---|---|---|---|
| 1 | +1.80 | +1.80 | +6.50 | +3.00 |
| 2 | −2.40 | −2.40 | −2.10 | −2.10 |
| 3 | +4.60 | +3.00 | +5.80 | +3.00 |
| 4 | +0.90 | +0.90 | −1.90 | −1.90 |
| 5 | −3.70 | −3.70 | −2.40 | −2.40 |
| 6 | +2.20 | +2.20 | +4.20 | +3.00 |
| 7 | +3.40 | +3.00 | −3.10 | −3.10 |
| 8 | −1.10 | −1.10 | +0.60 | +0.60 |
| 9 | +0.40 | +0.40 | −2.80 | −2.80 |
| 10 | +5.20 | +3.00 | +5.10 | +3.00 |
| 11 | −0.80 | −0.80 | −1.70 | −1.70 |
| 12 | +2.60 | +2.60 | −1.20 | −1.20 |
| **Sum** | **+13.10** | **+8.90** | **+7.00** | **−2.60** |
| **Compounded `Y`** | **+13.4548** | | **+6.4402** | |

**Example A** is the strong year. The cap bound in three months and cost `13,10 − 8,90 = 4,20` points;
`S(8) = +8,90 %` and `ρ(8) = 8,90 %`.

**Example B is the case the product is criticised for**: the cap bound in four months and cost
`7,00 − (−2,60) = 9,60` points, `S(9) = −2,60 %`, and so `ρ(9) = max(−2,60 %, 0) = 0`. **The index
rose 6,4402 % over the year and the credit was nothing.** The capital was untouched, and the year's
option budget bought options that expired worthless. An implementation that floors each *month* at zero
gets `S = +12,60 %` here; one that applies the floor to the compounded raw return credits 6,44 %; one
that applies the *Partizipationsquote* to it credits 3,86 %. All three are wrong, and all three look
entirely plausible in a printout.

**Model point 8 reproduces both to the euro.** It is the in-force cell, `duration_init() = 8` and
`av_pp_init = 50 000,00 €`, so its frame opens at month 96 — policy year `k = 8`, its first projected
*Indexjahr* — and its
base is exactly the research file's `G = 50 000,00 €`:

- `index_credit_pp(8) = 0,0890 × 50 000,00 = 4 450,00 €`, against a *sichere Verzinsung* arm that would
  have credited `0,0250 × 50 000,00 = 1 250,00 €` — the index arm paying **3,56 times** the safe arm;
- `index_credit_pp(9) = 0,00 €` on a base of 60 631,57 €, the safe arm having offered 1 515,79 €.

### The *Partizipationsquote* variant, on the identical index path

Model point 2 is the anchor with `payoff_form = "quote"` and nothing else changed, so the two payoff
designs run against the **same** twelve monthly returns in every year. Selected rows; the **Total** row
covers all 27 years, not only the six displayed:

| t | x(t) | pols_if | premiums | claims_death | claims_lapse | claims_maturity | expenses | guar_int | index_credit | av | net_cf |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 40 | 1.000000 | 2,400.00 | 36.19 | 98.87 | 0.00 | 1,655.15 | 19.99 | 0.00 | 0.00 | 609.80 |
| 3 | 43 | 0.872161 | 2,093.19 | 40.88 | 226.88 | 0.00 | 32.84 | 76.47 | 2,036.94 | 5,917.89 | 1,792.59 |
| 8 | 48 | 0.742406 | 1,781.77 | 53.66 | 512.26 | 0.00 | 30.85 | 172.72 | 1,217.85 | 15,587.47 | 1,185.00 |
| 9 | 49 | 0.718504 | 1,724.41 | 56.75 | 584.92 | 0.00 | 30.45 | 197.25 | 676.80 | 18,101.44 | 1,052.29 |
| 12 | 52 | 0.630326 | 1,512.78 | 76.48 | 466.82 | 0.00 | 28.47 | 236.23 | 834.60 | 22,214.42 | 941.01 |
| 26 | 66 | 0.434798 | 1,043.51 | 506.59 | 0.00 | 42,336.08 | 26.05 | 424.18 | 0.00 | 41,512.58 | −41,825.20 |
| **Total** | | | **42,587.06** | **4,250.06** | **14,820.59** | **42,336.08** | **2,413.96** | **6,743.87** | **16,585.83** | — | **−21,233.63** |

Summed at full precision and then rounded, as above; here **seven** of the eight totals differ from
the sum of the twenty-seven rounded annual cells, each by one to three cents: `premiums`
(42 587,06 € against 42 587,05 €), `claims_death` (4 250,06 € against 4 250,05 €), `claims_lapse`
(14 820,59 € against 14 820,60 €), `expenses` (2 413,96 € against 2 413,99 €), `guar_int`
(6 743,87 € against 6 743,86 €), `index_credit` (16 585,83 € against 16 585,82 €) and `net_cf`
(−21 233,63 € against −21 233,64 €). `index_credit` agrees at the cent on the Cap design and does
not here.

Every *Indexjahr* figure in this table is the annual-step model's: the `index_credit` column, the
budget ratio and the two rows the designs are compared on are bit-identical, because the *Indexjahr*
is an annual construction and the conversion did not touch it. Only `claims_death`, `claims_lapse` and
`expenses` moved, for the reasons given under the anchor.

The single most instructive row is `k = 9`. On the Cap design that year credits **nothing**; on the
*Quote* design the same twelve returns credit `max(0,60 × 6,4402 %, 0) = 3,8641 %` of `G(9)`, which is
**676,80 €** at fund level. At `k = 8` the ranking reverses — the Cap design credits 8,90 % against the
*Quote*'s `0,60 × 13,4548 % = 8,0729 %` — because Example A's give-up was concentrated in three months
while the *Quote* gives away 40 % of the year in every state. **The two designs are not
interchangeable and they fail differently**, which is why a product specification may not describe one
and price the other. Over the whole projection the *Quote* design credits 16 585,83 € against the Cap
design's 3 581,33 €, and its `index_budget_ratio()` is **0,9782** against **0,2082** — on this path, at
these levels, `q = 60 %` on a 17 %-volatility price index is close to a fair spend of the budget and
`C = 3,00 %` a month is not.

### The four designs at *Rentenbeginn*

All four are the same 40-year-old paying 2 400,00 € a year to 67 under a 90 % *Beitragsgarantie* at
`i_g = 1,00 %`, differing only in what the declared surplus buys. Every column below is **per policy**
at policy year `k = n = 27`, *Rentenbeginn*, so the credit columns are the ledger `credit_cum_pp(27)` and are
larger than the frame's fund-level totals, which carry the decrements: the anchor's 4 851,44 € of per-policy index
credits is the 3 581,33 € of the `index_credit` column above, before survivorship.

| Model point | Design | Index path | Index credits | Safe-arm credits | Account | Guaranteed capital | Benefit | Monthly *Rente* | `index_budget_ratio()` |
|---|---|---|---|---|---|---|---|---|---|
| 1 (anchor) | Cap 3,00 %/month | eqidx_vol17 | 4,851.44 | 0.00 | 73,511.39 | 63,171.44 | 73,511.39 | 183.78 | 0.2082 |
| 2 | Quote 60 % | eqidx_vol17 | 28,216.23 | 0.00 | 98,534.74 | 86,536.23 | 98,534.74 | 246.34 | 0.9782 |
| 3 | Quote 100 % | houseidx_vol5 | 46,118.84 | 0.00 | 116,178.75 | 104,438.84 | 116,178.75 | 290.45 | 1.6482 |
| 11 | *Sichere Verzinsung* | eqidx_vol17 | 0.00 | 25,967.50 | 95,425.52 | 84,287.50 | 95,425.52 | 238.56 | — |

Read the last row first: **the safe arm beats the anchor's Cap design by 21 914,13 € of terminal
capital on this path.** That is not an argument against the product — it is one realisation of a payoff
whose expected value the research file puts slightly *above* the safe arm, with a two-in-three chance
of a zero year — but it is exactly why the *Wahlrecht* comparison belongs in a specification and why
`always_index` is a modelling choice rather than a recommendation. Model point 3 shows the other end:
a volatility-targeted house index at a 100 % participation rate credits 46 118,84 €, and its
`index_budget_ratio()` of 1,65 says that at 5 % volatility the shipped Cap and *Quote* are, if anything,
*too generous* for the budget — which is the same calibration failure as the anchor's, pointing the
other way. **All four columns are the same 2,50 % of surplus, spent differently.**

### Two corrections made to these notes at the model stage

The model was built to the specification above and reproduces it; two numbers in the *Known modeling
pitfalls* list did not survive contact with it, and the notes rather than the model were corrected.

1. **Pitfall 2** said that an implementation flooring each month at zero would get `S = +9,60 %` on
   `k = 9` (Example B). 9,60 points is what the cap *gave away* that year, `7,00 − (−2,60)`; flooring
   each capped month at zero gives `3,00 + 3,00 + 3,00 + 0,60 + 3,00 = +12,60 %`. The pitfall's point is unchanged
   and the corrected figure is now in it.
2. **Pitfall 9** asked for `db_pp(k) < av_pp(k+1)` in every year the index credited something. That is
   false at early durations for a reason the product intends: the *Mindesttodesfallschutz* floor of
   32 400,00 € exceeds the account until `k = 12`, so the death benefit is larger than the account at
   *any* timing there. The assertion that carries the pitfall's meaning — that the death benefit is
   struck on the balance **before** the year's credits — is
   `av_pp_at(k,"AFT_GUAR") < av_pp(k+1)` in every year that credited, and that is what the pitfall now
   asks for.

---

## Valuation and reserve pointers

This library projects gross best-estimate-style liability cash flows, undiscounted, on a declared grid.
The valuation layers consume them and are cited, never reproduced.

- **The German statutory *Deckungsrückstellung*.** § 341f HGB requires a provision at the
  *versicherungsmathematisch berechneter Wert* of the obligations, **including profit shares already
  allocated** and after deducting the present value of future premiums — the prospective method, with a
  retrospective fallback [REG-R54]. For this product the phrase "profit shares already allocated" is the
  operative one: **every locked-in index credit is an allocated profit share** and is inside the reserve
  from the moment it is credited, which is exactly what `credit_cum_pp` tracks. The discount rate is
  capped by the DeckRV [REG-R14] and is topped up by the *Zinszusatzreserve* where the reference rate
  falls below the tariff rate [REG-R17]. **delib computes none of this.**
- **The guarantee is an option and this model prices none of it.** The *Beitragsgarantie* at
  *Rentenbeginn*, plus a ratchet that makes every credit permanent, is a written put whose cost **rises
  with every good year** — unlike a plain maturity guarantee, under which a bad year can be recovered by
  a good one. A deterministic path values it at zero except where it happens to bind (model point 9). A
  time-value-of-options-and-guarantees calculation re-runs this recursion, the election path and the
  index path per scenario, and that is what the model is shaped to feed.
- **Solvency II.** Technical provisions are a best estimate — probability-weighted future cash flows
  discounted at the relevant risk-free term structure — plus a risk margin [REG-R1] [REG-R2] [REG-R4].
  `BEL = Σ_t v(t) · liability_cf(t)` over the recursion above. An Indexpolice sits in *insurance with
  profit participation*, **not** in *index-linked and unit-linked insurance* [R15], and its **future
  discretionary benefits** — the declared rate, and therefore the option budget — are the substance of
  its best estimate. **No Solvency II treatment of future discretionary benefits, management actions or
  contract boundaries in this library was read from a retrieved instrument** [REG-R2], so every such
  figure would be [unverified].
- **The declared rate is a management action, and treating it as a fixed assumption is the model's
  largest valuation-side simplification.** A market-consistent valuation would make `b(t)` a function of
  the projected investment result under the MindZV floor [REG-R18]; here it is an input.
- **IFRS 17.** The archetypal direct-participating contract, measured under the variable fee approach;
  the fulfilment-cash-flow engine is this same projection, and grouping, CSM and risk adjustment are out
  of scope. The VFA mechanics were not read and are [unverified] [REG-R55].

---

## Key sensitivities and model risks

In rough order of leverage for this product.

1. **The Cap, and its calibration against the option budget.** The single largest lever, and the one
   parameter that **cannot be chosen freely** — a point both retrieved AVB make in their own words, the
   Cap being set annually "auf der Grundlage von Angeboten mehrerer Finanzinstitute" on the surplus, the
   *Bewertungsreserven* *Sockelbetrag* and market volatility and dividend yield [S2] Ziffer 3.3
   Absatz 2 b). At the shipped pair the research file's own arithmetic gives an expected annual credit
   of about 2,97 % against a 2,50 % budget, with a **65 % chance of a zero year**; risk-neutrally the
   same strip prices at about 1,7 %, *below* the budget. Moving the Cap from 2,5 % to 4,0 % — inside the
   plausible band and with no other change — moves the expected credit by more than the whole of the
   guaranteed interest. The shipped 3,00 % now has one external reference point: Allianz's own worked
   illustration runs at **3,2 %** [S5]. **Any expected return quoted for this product without its
   volatility assumption is meaningless.**
2. **The index path's volatility.** Volatility enters twice and in opposite directions: it makes the cap
   bind more often, lowering the expectation, and it makes the annual floor worth more, raising it. At
   the 5 % annualised volatility of `houseidx_vol5` the cap almost never binds and the payoff approaches
   the index return; at 25 % the expected credit is dominated by the floor. Model points 1 and 3 exist
   to be compared for exactly this reason.
3. **The base `G` of the participation — settled, and the model's reading is the carriers'.** Both
   retrieved AVB strike the participation on the whole *Policenwert* at the start of the *Indexjahr*,
   excluding that year's premiums and *Zuzahlungen*: "Bezugsgröße für die →Indexpartizipation ist der
   →Policenwert zu Beginn des →Indexjahres" [S2] Ziffer 3.3 Absatz 2 e), and [S7] § 3 Ziffer 2 to the
   same effect. `index_base_pp` is that quantity. This was the largest unquantified uncertainty in the
   file; it is no longer one, and the sub-account and *Überschussguthaben* readings are withdrawn.
   What remains a modelling choice is a **narrower** point the AVB expose: R+V takes the value present
   "das gesamte Versicherungsjahr", so a mid-year *Kapitalentnahme* reduces the base pro rata, and
   Allianz excludes the daily surplus attaching to in-year premiums. delib models neither partial
   withdrawals nor in-year surplus — the whole *Beitrag* falls in the first month of the
   *Versicherungsjahr* and the base is struck there — so neither refinement bites here.
4. **The declared surplus rate, held level and held exogenous — and, on the retrieved evidence, held
   low.** It is the option budget, so it scales the whole index result linearly. Assekurata's 2026
   survey puts the average declared *laufender Überschusszins* on *Indexpolicen* at **3,07 %** against
   delib's shipped 2,50 %, and even classic private annuities at 2,62 % [R20]; Stuttgarter's own
   published *sichere Verzinsung* is 2,16 % [S8]. **The shipped rate is about half a point below the
   index-segment average**, which understates every index credit by the same proportion; it is a
   shipped input and is not changed here. Both retrieved AVB also define the budget more widely than
   the model does — the year's **minimum share of the *Bewertungsreserven*** is part of it alongside
   the declared surplus, and at Allianz the surplus enters net of *Verwaltungskosten* ([S2] Ziffer 3.3,
   [S7] § 3 Ziffer 9) — so `opt_budget_pp` is a lower bound on the contractual budget as well. And
   because the feedback from the *Garantieniveau* to the asset mix to the declared rate is not modeled,
   the *Garantieniveau* sensitivity the model reports is **only the maturity-floor effect** and omits
   the budget effect entirely. A user comparing model point 9's 100 % guarantee with the anchor's 90 %
   is seeing half the real difference.
5. **The election path.** Switching model point 1 to `always_safe` turns the contract into a
   *klassische Rentenversicherung* and changes the terminal capital by the whole difference between a
   certain 2,50 % a year and a lottery with a two-in-three chance of nothing. The path is a **[std]**
   assumption with no evidence behind it in either direction.
6. **The mid-year-exit convention — settled, and the model's convention is the carriers'.** Both AVB
   credit the participation only at the start of the following *Indexjahr* and add nothing pro rata for
   the running one; on surrender Allianz adds only a pro-rata *Schlussüberschussanteil* and
   *Bewertungsreserven* *Sockelbetrag*, neither of which is an index credit [S2] Ziffer 9.2, [S7] § 3
   Ziffer 5 [R2]. It remains a real cash-flow difference against the *alternative* convention — a few
   per cent of the cohort leaves each year and each forfeits a credit a pro-rating contract would pay —
   but delib is no longer choosing between two unevidenced readings. It still interacts with the
   surrender-timing incentive — which the **annual** grid resolved in the policyholder's favour by
   construction, and which the monthly grid instead makes visible: the eleven unfavourable months of
   each *Indexjahr* now carry exits, and only a behavioural response to the incentive is missing.
7. **Lapse.** No index-specific rate exists and the GDV publishes one undifferentiated market-wide
   *Stornoquote* (2,56 % in 2023) that cannot be split by product or duration [R19], so the duration
   shape is **[std]**. On a ratcheting contract the late years carry the largest
   capital, so the assumption governs how much of the accumulated guarantee is ever paid at
   *Rentenbeginn* rather than surrendered at a discount.
8. **The *Rentenfaktor*, and the mortality behind it.** The reported annuity is a **[std]** 25,00 € per
   10 000 € against the **[std]** proxy `dav2004r_proxy` of DAV 2004 R, the Rententafel of the payout, and
   the two are **not mutually calibrated**. The real basis is DAV 2004 R, a generational table in age and
   calendar year [REG-R49]; the proxy is generational too, so the period-table objection no longer
   reaches the annuitants, but it is still not the table, and the margin of the proxy against the table
   is not established. The model therefore
   **reports** the annuity and does not compute one, and the specification says which of the two numbers
   is authoritative: neither.
9. **Charges, and the un-modeled MindZV loop.** Every charge level is **[std]**; the sector
   *Verwaltungskostenquote* runs from under 2 % to over 4 % [REG-R53], and BaFin polices the level
   [R16] [REG-R35]. Because the model does not return 50 % of the cost result to the policyholder
   [REG-R18], changing an expense assumption changes `net_cf` without changing what the policyholder
   receives — the one place where the model's economics are knowingly incomplete.
10. **The three index-specific give-ups that appear nowhere.** The option dealing spread is inside the
    Cap, the house-index level fee and volatility-target drag are inside the index, and the dividend
    yield of a price index is forgone entirely. The model represents all three **only** through the
    level of the Cap or the *Quote* it is given, so a user who raises the Cap without asking what the
    insurer could actually buy has silently removed them.

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-indexpolice-r1
[R11]: #delib-indexpolice-r11
[R12]: #delib-indexpolice-r12
[R14]: #delib-indexpolice-r14
[R15]: #delib-indexpolice-r15
[R16]: #delib-indexpolice-r16
[R17]: #delib-indexpolice-r17
[R18]: #delib-indexpolice-r18
[R19]: #delib-indexpolice-r19
[R2]: #delib-indexpolice-r2
[R20]: #delib-indexpolice-r20
[R21]: #delib-indexpolice-r21
[R6]: #delib-indexpolice-r6
[R7]: #delib-indexpolice-r7
[R8]: #delib-indexpolice-r8
[REG-R1]: #delib-reg-r1
[REG-R14]: #delib-reg-r14
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R17]: #delib-reg-r17
[REG-R18]: #delib-reg-r18
[REG-R2]: #delib-reg-r2
[REG-R24]: #delib-reg-r24
[REG-R26]: #delib-reg-r26
[REG-R28]: #delib-reg-r28
[REG-R34]: #delib-reg-r34
[REG-R35]: #delib-reg-r35
[REG-R4]: #delib-reg-r4
[REG-R45]: #delib-reg-r45
[REG-R48]: #delib-reg-r48
[REG-R49]: #delib-reg-r49
[REG-R53]: #delib-reg-r53
[REG-R54]: #delib-reg-r54
[REG-R55]: #delib-reg-r55
[REG-R7]: #delib-reg-r7
[REG-R9]: #delib-reg-r9
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->
