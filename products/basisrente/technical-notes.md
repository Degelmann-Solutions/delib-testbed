# Technical Notes

**Status:** Draft, 2026-08-29 (access date for every citation: 2026-08-29).

**Retrieval conditions.** These notes were **drafted with nothing retrieved** — egress from the
build environment was blocked and the session's `WebSearch` budget was exhausted before this product
was reached — and their citations have **since been re-verified against the primary documents**: the
statutes are read as canonical XML with their *Stand* recorded, the carrier wordings and
*Produktinformationsblätter* as PDFs. Where an entry in `sources.md` says `Retrieved: yes` the
document was opened and the passage the entry rests on was read; where it says `Retrieved: no` —
thirteen of the forty entries — the citation is still a **pointer, not a certificate**, naming the
instrument a claim must be checked against rather than a document anyone read, and the number it
carries keeps its [unverified] or **[std]** tag. See `product-spec.md` for the full statement.

**Scope note.** These notes specify a reference liability cash-flow projection model — model name
**`Basis_DE_S`**, **monthly** grid over an annual contract — for the standardized composite German *Basisrente* defined in
`product-spec.md` (same directory). This is not any single insurer's product. [S#]/[R#] tags refer to
the source list in `sources.md` (numbering carried from `_research/basisrente.md`; frozen); [REG-R#]
tags refer to the cross-product reference library
`references/regulatory-and-actuarial-references.md` (its own frozen numbering). **[std]** marks a
standardization introduced for the reference implementation; [unverified] a claim no search result
confirmed. Parameter values are identical to those in `product-spec.md`. Cells names, model-point
columns and CSV headers are English `lower_snake_case`; German terms of art keep their German form in
prose, where they are the name of the thing.

---

## Model scope and conventions

- **Purpose.** Project **gross best-estimate liability cash flows, undiscounted** — *laufende
  Beiträge* and *Zuzahlungen* in; death benefits, annuity payments, survivor benefits, insurer expenses
  and commission out — for a single model point on an expected (probability-weighted) basis, with the
  state variables that make the product what it is: the ***Deckungskapital*** of the premium-paying and
  premium-free cohorts, and the annuity secured at *Rentenbeginn*.
- **Out of scope, and said so.** No discounting; no *Deckungsrückstellung*, *Zinszusatzreserve*
  [REG-R17], Solvency II technical provision, risk margin or SCR — all cited, none computed. **No
  tax**: the *Sonderausgabenabzug* [R2] [R7] and the *Besteuerungsanteil* [R4] [REG-R41] shape the
  product's economics, belong to `product-spec.md`, and are not cash flows of the contract. **No BUZ
  cash flows**: a BUZ written inside the contract is represented only by its **premium share**, its
  disability mechanics belonging to `BU_DE_S` (delib product 9). No *Versorgungsausgleich*; a transfer out
  to another provider only as the agreed exit of the section "An agreed transfer out of the contract", no
  *Wiederinkraftsetzung*, no unit-linked or hybrid asset form.
- **The absences are the product.** There is **no surrender-value cells, no `claims_lapse` column, no
  `cv_pp`, no `loan_pp`, no commutation and no lump sum anywhere in this model**, because the
  entitlement is *nicht kapitalisierbar*, *nicht veräußerbar* and *nicht beleihbar* [R1] [R14]
  [REG-R39] [REG-R40] — structural absences, not switched-off options, and `check_no_capital()`
  asserts them in code rather than in prose.
- **Projection grid: monthly, over a contract that is annual.** The model runs on **two clocks** and
  the argument of a cells says which. `t` counts **projection months from the valuation date** and the
  frame is **0-based**: `t = 0` is the first projected month and the frame runs
  `t = 0 … proj_len() − 1` with `proj_len() = 12 × proj_len_y()`. `k = proj_year(t) = t // 12` counts
  projection **years**. Policy duration at the start of projection year `k` is
  `duration_y(k) = duration_init + k` completed policy years, so the **policy year** — the
  contractual, 1-based label — is `policy_year(t) = duration(t) + 1`; attained age is
  `age_y(k) = issue_age + duration_init + k` and steps on the **anniversary**; calendar year is
  `calendar_year_y(k) = issue_year + duration_init + k` and steps with it. `duration_mth(t) =
  12 duration_init + t` is the completed policy months and `is_anniv(t)` — `t % 12 == 11` — the last
  month of a projection year. A new-business model point has `duration_init = 0`, so `k = 0` is its
  first policy year; an in-force point opens at whatever duration it has already run, and **the frame
  still starts at `t = 0`**.
- **Which clock, and why the contract keeps the annual one.** The in force, the decrements, the
  claims, the expenses, the commission and the *Rente* instalments take a **month**. Everything the
  contract states per *Versicherungsjahr* takes a **year**: the *Beitragsdynamik* step, the
  *Zuzahlung*, the four account charges, the annual declaration of *Überschussbeteiligung*, the
  *Deckungskapital* and its interest credit, the *Beitragsfreistellung* effective at the end of the
  current premium period [R14], and the conversion at *Rentenbeginn*. The decrements carry the
  library's two speeds — `mort_rate(t)` is the **annual** rate of the year and
  `mort_rate_mth(t) = 1 − (1 − mort_rate(t))^(1/12)` is what the recursion applies — so twelve months
  compound back to the annual rate exactly, `pols_if(12k)` is the annual-step model's `pols_if(k)` to
  the last bit, and the whole *Aufschubphase* is unchanged.
- **What the monthly grid buys, and it is the *Rente*.** The annuity is paid **monthly** [R1] and the
  *Rentenfaktor* is quoted in euro a month; the annual-step model these notes were first written for
  compressed the payment into twelve instalments booked at the start of the payout year on the
  opening in-force count, which was its pitfall 12 and a stated **[std]** convention generous to the
  year of death by up to a full year's annuity. `ann_mth_pp(t) = ann_pp(k) / 12` is now paid in
  advance to whoever is alive at the start of each month, which takes 4 457,98 € — 2,0 % — off the
  anchor's annuity outgo. The *Rentengarantiezeit* becomes `12m` guaranteed **instalments** beginning
  in the month after the death that triggered them (+51,42 € on model point 4, +434,25 € on model
  point 12), and a policy that dies in the third month of a year bears three twelfths of that year's
  maintenance expense rather than all of it (−44,25 € on the anchor).
- **Projection horizon.** The annuity is lifelong, so the projection runs to the end of the mortality
  table: `proj_len_y() = omega_age() − age(0)`, where `omega_age()` is the limiting age, the end age of
  the tariff's table `dav2004r_proxy` in the core's table factory, 121, the first age nobody reaches.
  **The closing age is the table's**: `q` is exactly 1 at 120 for every cohort, and a table rate of 1
  passes through `mort_rate` as 1 whatever `mort_be_factor` says (the core's rule, `docs/core.md`,
  "The table factory"), so `mort_rate_mth` puts that certainty in the terminal year's **last** month,
  `pols_if(proj_len()) = 0` exactly and the decrement closure identity holds to the last euro. The
  table's cap binds earlier — from 114 for a man and 118 for a woman of the shipped cohorts — and
  1.15 times the table rate reaches 1 a year before, at 113 and 117, so a cohort is extinct before
  120 and the last rows of a frame are zeros. The end age 121 **[std]** puts `q = 1` at 120, the
  age German annuity tables are conventionally closed at. For the anchor cell
  `proj_len_y() = 121 − 45 = 76` and `proj_len() = 912`, one year less than the 122 of the
  product's own mortality file before its switch to the table factory.
- **`proj_len()` is the number of projected periods**, the **exclusive end** of the frame:
  `len(result_cf()) == proj_len()` and `result_cf().index[-1] == proj_len() − 1`. This is the
  library-wide 0-based reading, and the conventions suite asserts it. Where the frame *starts* is a
  product fact and is not asserted; contiguity is.
- **Timing conventions [std].** The *laufender Beitrag* and the *Zuzahlung* are taken in the **first
  month** of the projection year (annual in advance; a fractionated mode changes the amount through
  the *Ratenzahlungszuschlag*, not the grid — which is why the monthly frame did not split them), and
  the charges on them are struck at the same moment. Interest is credited at the **end** of the year;
  deaths fall at the end of each **month**, so a dying policy carries the whole of its last year's
  interest and has paid the whole of that year's premium; the *Beitragsfreistellung* transition falls
  after the death decrement of the year's **last** month, § 165 VVG taking effect for the end of the
  current *Versicherungsperiode* [R14] and § 12 Abs. 1 VVG making that period the *Versicherungsjahr*.
  Annuity instalments are booked **monthly in advance** on the count in force at the start of the
  month. Acquisition expense and initial commission fall at inception; a twelfth of the annual
  maintenance expense or annuity administration falls in each month, and the renewal commission in
  the month the contribution it is a percentage of does.
- **Charges are not cash flows.** The *Zillmerung* amortisation, the premium charge β, the reserve
  charge γ and the *Stückkosten* are **deductions from the policyholder's *Deckungskapital***, hence
  insurer income; the insurer's own **outgo** is the acquisition expense, the commission, the
  maintenance expense and the annuity administration. A charge affects `net_cf` only through the
  benefit it shrinks; booking one as both is pitfall 4.
- **Two cohorts, one model point.** A *Beitragsfreistellung* does not remove a policy; it moves it to
  the premium-free cohort, where its *Deckungskapital* is still credited and still converts at
  *Rentenbeginn* [R14]. The two cohorts' account values diverge from the first freeze, so the model
  carries the paying cohort **per policy** and the premium-free cohort **at fund level** — exact,
  because every paying policy in one model point is identical.
- **Currency, sign and rounding.** EUR throughout. `net_cf(t)` is **income-positive** (premiums +,
  benefits and expenses −), with the outgo-positive orientation published as
  `liability_cf(t) = −net_cf(t)`. Intermediate values at full precision; displayed cash flows to euro
  cents and `pols_if` to six decimals **[std]**. Totals are summed at full precision and then rounded.
- **Age basis.** Age last birthday at conclusion (*Eintrittsalter*), stepping on the policy
  anniversary **[std]**: no German convention was established, and here mortality drives the annuity's
  duration rather than any benefit amount, so a half-year offset is second order. `mort_rate` is
  generational [R17] [REG-R49]: the table is read at the attained age and the birth year
  `birth_year()`, the point's column, `issue_year − issue_age` on every shipped point, where its
  rate is that of the calendar year `birth_year() + age(t) = calendar_year(t)`. Both step on the
  anniversary, so the twelve months of a projection year share one annual death rate and
  `mort_rate_mth` is its geometric twelfth.

### External input files

Inputs are **external CSVs in the model folder's parent**, read once per model by unparameterized
reader cells in the `Data` Space (the `annuallife/TradLife_A` layout). Every file but
`model_point_table.csv` carries a final **`provenance`** column, one tag per row — delib's second
ruling, asserted by the conventions suite.

| File | Index columns | Value columns | What it is |
|---|---|---|---|
| `model_point_table.csv` | `point_id` | the 216 further columns of the table below: the tariff's 25 attributes, the common columns of the schema and the eight columns of the class the schema build added | The policies. Exempt from the provenance rule: a model point is a configuration, not an assumption |
| `surplus_table.csv` | `scenario_id`, `t` | `decl_rate`, `ann_bonus_rate` | The declared *laufende Verzinsung* in the *Aufschubphase* and the *Überschussrente* uplift in the *Rentenphase*, by scenario and projection year |
| `rentenfaktor_table.csv` | `rf_scenario_id`, `age` | `rf_curr` | The insurer's *aktueller Rentenfaktor* at each conversion age, by scenario |
| `charge_table.csv` | `cost_group` | `charge_acq_bsum_once` | One row per cost group: the one cost item the groups differ in. The other charges, `terminal_bonus_rate` and the insurer's own expense and commission scale, equal in both groups, are rows of `param_tariff_type.csv` |
| `behaviour_table.csv` | `beh_table_id`, `dur` | `bf_rate`, `zuz_take_up` | The two behavioural assumptions that vary by policy duration: the *Beitragsfreistellung* rate and the *Zuzahlung* take-up. **`dur` is the policy year, `duration(t) + 1`**, so "durations 1–5" below reads off the file directly |
| `prem_freq_table.csv` | `prem_freq` | `instalments`, `prem_freq_load` | The premium payment frequencies: the instalments a year and the *Ratenzahlungszuschlag* on the *laufender Beitrag* |
| `option_table.csv` | `option_id`, `option_key` | `factor` | One multiplicative factor per contractual option: `guarantee_period` and `survivor` → the reduction in the *Rentenfaktor* |
| `param_tariff_type.csv` | `item` | `value`, `basis`, `provenance` | The tariff-type parameters, read by the common core's loader; the house-wide and technical items, `check_tol` among them, are in the core file `core/Core/Data/param_core.csv`; `uv run python tools/params.py basisrente` lists every item the tariff reads with its value, layer, basis and provenance |
| `generation_table.csv` | `tariff_generation` | `first_issue_year`, `last_issue_year`, `rechnungszins` | The tariff generations, each with its window of issue years and its *Rechnungszins* (decision of the owner, 2026-11-27; "The tariff generations" below); read by `Data.generation_table()`, and the rate of the point's generation by the cell `generation_rechnungszins()`, which no formula reads |

**No mortality file.** The death rates come from the core's table factory: the row `mort_table` of
`param_tariff_type.csv` chooses `dav2004r_proxy`, a **[std]** generational **first-order** proxy of
DAV 2004 R whose parameters are rows of `core/Core/Data/param_tables.csv`, read through `tables.q` at
the model point's own sex, the attained age and the birth year (*Assumption inputs* (c)).

Scalar assumptions that are single numbers rather than tables are rows of `param_tariff_type.csv`,
read by the common core's loader, and are tagged in *Assumption inputs* below; the house-wide and
technical items, `check_tol` among them, are in the core file `core/Core/Data/param_core.csv`.
`uv run python tools/params.py basisrente` lists every item the tariff reads with its value, layer,
basis and provenance.

---

## Model point attributes

| Attribute | Type | Meaning | Exercised by |
|---|---|---|---|
| `point_id` | int | Index into `model_point_table.csv`; `Projection`'s only parameter | all |
| `policy_id` | str | The carrier's own reference, carried for reporting | all |
| `sex` | enum {M, F} | The best-estimate decrements are read on the own sex (values package of the table factory, open point 10). It enters the first-order tariff rate of the reserve only on the generations 2005, 2007 and 2012, which keep the own sex (item `mort_tariff_unisex` in `param_keyed.csv`, decision of the owner, 2026-11-30); from the generation 2013 on the first-order rate is the unisex blend and `sex` enters no tariff rate, as unisex is mandatory for contracts concluded from 21 December 2012 [REG-R34]. The guaranteed *Rentenfaktor* stays a model-point fact | 1–14 |
| `issue_age` | int | Age last birthday at conclusion (*Eintrittsalter*) | all |
| `issue_year` | int | Calendar year the contract was concluded. Fixes the age-floor cohort (60 before 2012, 62 after) [R1] [R8], the guarantee vintage [REG-R15] and, with `issue_age`, the generational mortality cohort [R17] that the column `birth_year` states; no formula reads `issue_year` since `birth_year()` reads that column | 6, 14, 7, 8 (pre-2012 / pre-2015 / pre-2010) |
| `duration_m_init` | int | Completed policy **months** at the valuation date 1 January 2027; 0 = new business. The model counts the elapsed duration in whole years, `duration_init = duration_m_init // 12`, so `issue_year + duration_init = 2027`; a value that is no multiple of 12 is accepted and computed as its completed years | 6, 7, 8, 14 |
| `ret_age` | int | Attained age at *Rentenbeginn* | 6, 14 (60, the pre-2012 floor), 12 (70) |
| `pols_if_init` | float | Policies the model point represents at the valuation date | all; below 1 on the in-force points 6, 7, 8, 14 |
| `prem_form` | enum {regular, single} | *laufender Beitrag* against *Einmalbeitrag* | 5 (single) |
| `prem_gross_level_pp` | EUR p.a. | The contractual *laufender Beitrag* at inception, before the *Ratenzahlungszuschlag* and before any *Dynamik*; for `single`, the *Einmalbeitrag* | all but 7, 8 |
| `prem_freq` | enum {annual, half_yearly, quarterly, monthly} | Payment frequency; keys `prem_freq_table.csv` for the *Ratenzahlungszuschlag* | 1, 5, 7, 8, 9, 13 annual · 4 half-yearly · 3, 11 quarterly · 2, 6, 10, 12, 14 monthly |
| `dyn_rate` | rate p.a. | *Beitragsdynamik*, the contractual annual escalation | 1, 2, 3, 4, 6, 9, 11, 12, 14 |
| `zuzahlung_pp` | EUR p.a. | The nominal annual *Zuzahlung* before take-up | 1, 3, 11 |
| `zuzahlung_end_m` | int | The last policy **month** with a *Zuzahlung*, counted from 1; 0 = none. The model counts the end in policy years, `zuzahlung_end_dur = zuzahlung_end_m // 12`: the *Zuzahlung* is paid while `duration(t) < zuzahlung_end_dur`, i.e. through policy year `zuzahlung_end_dur`; a month that does not close a policy year is rounded down to the end of the year before | 1 (264), 3 (228), 11 (300) |
| `paidup_at_init` | bool | The model point is already *beitragsfrei* at the valuation date | 7, 14 |
| `av_pp_init` | EUR | *Deckungskapital* per policy at the valuation date | 6, 7, 14 |
| `annuity_pp_init` | EUR p.a. | Annual annuity already in payment, for a point that opens in the *Rentenphase* | 8 |
| `rechnungszins` | rate p.a. | The contract's *Rechnungszins*, the cohort's guarantee vintage [REG-R15] | 6, 14 (2,25 %), 7 (1,75 %), 8 (2,75 %), rest 1,00 % |
| `rf_guar_pp` | EUR per month per 10 000 € | *Garantierter Rentenfaktor*, fixed at inception [R17] [S1] | 6, 14, 13 (all set above the current-factor scenario at their conversion age, so the guarantee binds) |
| `guarantee_period_m` | int | *Rentengarantiezeit* in **months** from *Rentenbeginn*; 0 = none. The model counts it in whole years, `guarantee_period_y = guarantee_period_m // 12`, which also keys `option_table.csv`; a period that is no whole number of years is rounded down | 4 (120), 12 (240) |
| `survivor_share` | rate | Survivor's annuity as a fraction of the main annuity; 0 = **rider off**, which is the base design | 3 (0.60), 12 (0.60) |
| `buz_prem_share` | rate | Share of the **total** contribution attributable to a BUZ. Must satisfy `buz_prem_share < 0.50` [R1] | 11 (0.49, the boundary) |
| `cost_group` | str | Key into `charge_table.csv` | all |
| `beh_table_id` | str | Key into `behaviour_table.csv` | all |
| `scenario_id` | str | Key into `surplus_table.csv` | all |
| `rf_scenario_id` | str | Key into `rentenfaktor_table.csv` | 13 (`low`) |
| `tariff_id` | enum {basis_klassisch, basis_hinterbliebene, basis_sofort, basis_fonds, basis_hybrid, basis_fonds_mindestrente, basis_index, basis_em, basis_ohne_rf} | The tariff within the product class. Neutral value `basis_klassisch` on every point | none |
| `tariff_generation` | enum {1942, 1967, 1987, 1994, 2000, 2002, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2012, 2013, 2014, 2015, 2017, 2018, 2022, 2025} | The tariff generation, a feature of its own and not derived from the year of issue by the model; read by the cell `generation_rechnungszins()`, which no formula reads, and through the keyed item `mort_tariff_unisex` by the first-order rate of the reserve (section "The first-order rate by generation"). Neutral value `2025` of the schema. On the shipped points it is the generation of `generation_table.csv` whose window of issue years holds the point's `issue_year` (decision of the owner, 2026-11-27, "The tariff generations" below): `2025` on every other point, `2007` on points 6, 14 and 20 (issue 2009), `2013` on points 7 and 21 (issue 2014), `2005` on points 8 and 22 (issue 2006); a schema point carries it from the point it descends from | all, through the reserve's first-order rate |
| `tariff_tier` | enum {einzel, kollektiv} | Individual or group tariff. Neutral value `einzel` on every point | none |
| `tariff_line` | enum {standard, basis, komfort, premium} | The line of the tariff, from basic to premium cover. Neutral value `standard` on every point | none |
| `layer` | enum {private, basis, riester, direct, reinsured} | The layer of old-age provision the contract belongs to. Neutral value `private` on every point | none |
| `pension_commitment` | enum {none, bolz, bzml} | The form of the occupational pension commitment behind a direct insurance. Neutral value `none` on every point | none |
| `net_tariff` | int, 0 to 1 | 1 for a tariff without acquisition commission, 0 otherwise. Neutral value `0` on every point. Read by `is_net_tariff()`; a *Nettotarif* carries no acquisition cost and no commission on any channel (section "Charges and the premium credited to the account", "The net tariff") | none |
| `sales_channel` | enum {standard, makler, direkt} | The sales channel. Neutral value `standard` on every point. Read by `sales_channel()`; a `makler` point that is not a *Nettotarif* carries the Abschlusskostensatz `charge_acq_makler_bsum_once` of 40 ‰ of the *Beitragssumme* in every cost group (section "Charges and the premium credited to the account"), and the commission `comm_acq_bsum_makler` (40 ‰) and `comm_renew_makler` (1,0 %) in place of `comm_acq_bsum_once` and `comm_renew_prem_inst` (section "Commissions on the sales channel `makler`"); `direkt` keeps the cost group's rate and the tariff's commissions | none |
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
| `prem_term_m` | int ≥ 0 | The premium payment term in months. Neutral value `0` on every point | none |
| `prem_current_pp` | number ≥ 0 | The premium of a year as currently paid; 0 for the premium the model derives. Neutral value `0.0` on every point | none |
| `prem_employer_share` | number, 0 to 1 | The share of the premiums the employer has financed. Neutral value `0.0` on every point | none |
| `premium_pattern_id` | enum {level, steigend_a, fallend_a} | Key of the premium pattern over the term. Neutral value `level` on every point | none |
| `int_step_id` | enum {none, treppe_a, treppe_b} | Key of a stepped technical interest rate. Neutral value `none` on every point | none |
| `payout_plan_id` | enum {none, plan_a, plan_b} | Key of a plan of part payments by date and share. Neutral value `none` on every point | none |
| `benefit_schedule_id` | enum {konstant, linear_fallend, annuitaet_fallend_3pct} | Key of the schedule of the sum insured over the term. Neutral value `konstant` on every point | none |
| `benefit_scale_id` | enum {none, all_or_nothing, delib_std, bahr} | Key of the scale that gives the share of the benefit by degree. Neutral value `none` on every point | none |
| `death_benefit_form` | enum {none, reserve_annuitized, premium_refund_annuitized, capital_annuitized} | The form of the death benefit before the annuity starts. Neutral value `none` on every point | none |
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
| `surplus_use` | enum {ansammlung, bonusrente, fonds} | How the surplus is used before a benefit phase. Neutral value `ansammlung` on every point | none |
| `surplus_use_next` | enum {ansammlung, bonusrente, fonds}, or `-` for empty | The use of surplus from the switch month on. Neutral value `-` on every point | none |
| `surplus_switch_m` | int ≥ 0 | Policy month from which the use of surplus changes; 0 for never. Neutral value `0` on every point | none |
| `surplus_use_payout` | enum {teildynamisch, volldynamisch, konstant, fallend} | How the surplus is used while a benefit is paid. Neutral value `teildynamisch` on every point | none |
| `av_sur_pp_init` | number ≥ 0 | The accumulated surplus balance per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_si_init` | number ≥ 0 | The bonus sum already allotted at the valuation date. Neutral value `0.0` on every point | none |
| `term_bonus_pp_init` | number ≥ 0 | The terminal bonus entitlement per policy at the valuation date. Above 0 on a contract before *Rentenbeginn*, the terminal bonus at *Rentenbeginn* is at least this entitlement times the in-force count there, even where the rate on the fund gives less. Neutral value `0.0` on every point | `fund_at_conv()` |
| `bonus_res_pp_init` | number ≥ 0 | The reserve of the bonus per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_annuity_pp_init` | number ≥ 0 | The annual bonus annuity already allotted to a deferred annuity, in euro per policy. Guaranteed from the allotment on, paid from *Rentenbeginn* with the annuity and itself entitled to surplus; added in `ann_conv_pp()`, and it is not read on a point in payment. Neutral value `0.0` on every point | `ann_conv_pp()`, `check_conversion_resid()` |
| `risk_bonus_pct` | number ≥ 0 | The bonus on the risk benefit in per cent. Neutral value `0.0` on every point | none |
| `bwr_key_init` | number ≥ 0 | The key by which valuation reserves are allotted, at the valuation date. Neutral value `0.0` on every point | none |
| `sockel_pp_init` | number ≥ 0 | The base amount of the participation in the valuation reserves per policy at the valuation date, a stated minimum allotted at *Rentenbeginn* and converted into the annuity with the fund. Above 0 on a contract before *Rentenbeginn*, `bwr_at_conv()` takes at least `sockel_pp_init` times the in-force count there as the allotment. Neutral value `0.0` on every point | `bwr_at_conv()`, `fund_at_conv()` |
| `bwr_rate` (*param_tariff_type.csv*) | number ≥ 0 | The share of the fund at *Rentenbeginn* allotted from the valuation reserves to every contract before *Rentenbeginn*, 0.015 (1.5 %). Read by `bwr_at_conv()` | `bwr_at_conv()` |
| `prem_status` | enum {paying, complete, paid_up, deferred, paused, arrears, waiver} | The premium side of the contract's status, read by `prem_status`, `paid_up` where `paidup_at_init = 1`, and carried over the frame by the core's `prem_status_mth`, the state of a month, which the cohorts and the *Zillmerung* ask at the valuation month, the *Zuzahlung* at the first month of a year and the premium `prem_pp` through the core's `prem_flow_share_y(k)`, the share of the year's instalments due in a month in which the premium flows (`docs/core.md`, "The status and the phases"). Here `paying`, `complete` on the point with `prem_form = single` and `paid_up` on the points with `paidup_at_init = 1` | all, derived |
| `claim_status` | enum {none, call_phase, annuity, guarantee_runoff, survivor_annuity, di_claim} | The benefit side of the contract's status, the phases included. Here `none`, and `annuity` on the point in payment | all, derived |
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
| `arrears_pp_init` | number ≥ 0 | The premium arrears per policy at the valuation date. Neutral value `0.0` on every point; point 20 carries 100 EUR. Above 0 it is set off once against the opening account, `av_open_pp() = max(0, av_pp_init − arrears_pp_init() + manual_adj_pp_init())`, in whatever premium state the contract is | `av_open_pp()` |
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
| `acq_open_pp_init` | number ≥ 0 | The acquisition cost per policy not yet amortised; 0 for the amount derived from the duration. Neutral value `0.0` on every point | "The open acquisition cost" (α(k)) |
| `acq_m_left_init` | int ≥ 0 | Months over which the open acquisition cost is still amortised. Neutral value `0` on every point | "The open acquisition cost" (α(k)) |
| `dyn_objections_init` | int ≥ 0 | Number of indexation steps declined up to the valuation date. Neutral value `0` on every point | none |
| `nv_count_init` | int ≥ 0 | Number of guaranteed insurability increases already taken. Neutral value `0` on every point | none |
| `nv_sum_used_init` | number ≥ 0 | The sum of guaranteed insurability increases already taken. Neutral value `0.0` on every point | none |
| `claims_count_init` | int ≥ 0 | Number of claims up to the valuation date. Neutral value `0` on every point | none |
| `transfer_in_pp_init` | number ≥ 0 | The capital transferred in from another provider per policy. Neutral value `0.0` on every point | none |
| `transfer_in_guar_pp_init` | number ≥ 0 | The guaranteed part of the capital transferred in per policy. Neutral value `0.0` on every point | none |
| `other_annuity_pp` | number ≥ 0 | The annual annuity from other contracts that counts towards a threshold. Neutral value `0.0` on every point | none |
| `manual_adj_pp_init` | number | A manual correction of the contract value per policy (*Altlast der Bestandsführung*), hand-booked, positive or negative; added to the opening account at the valuation date in `av_open_pp()`, before the floor at 0, as the Kapitallebensversicherung credits its *Deckungskapital*. Neutral value `0.0` on every point but point 20, which carries −50,00 EUR | `av_open_pp()` |
| `pup_m` | int ≥ 0 | The first paid-up policy month, counted from 1; 0 for never. Neutral value `0` on every point | none |
| `bfz_share` | number, 0 to 1 | The share of the contract made paid-up. Neutral value `1.0` on every point | none |
| `reinstate_m` | int ≥ 0 | Policy month of the reinstatement; 0 for never. Neutral value `0` on every point | none |
| `dyn_end_m` | int ≥ 0 | Last policy month with indexation, counted from 1; 0 for never ending. Read with `dyn_rate > 0`: no increase at an anniversary `12 j + 1` after it, and the premium keeps the level of the last increase. An end, not an event month. Neutral value `0` on every point | `dyn_steps(y)`, "The agreed end of the Beitragsdynamik" |
| `dyn_form` | enum {premium, benefit} | Whether the indexation is set on the premium or on the benefit. Neutral value `premium` on every point | none |
| `dyn_step_form` | enum {annual, triennial} | The rhythm of the indexation steps. Neutral value `annual` on every point | none |
| `topup_m` | int ≥ 0 | Policy month of the agreed *Zuzahlung*, counted from 1; 0 for never. Neutral value `0` on every point | `topup_year()`, `account_move_columns()` |
| `topup_amount` | number ≥ 0 | The amount of the agreed *Zuzahlung*. Neutral value `0.0` on every point | `topup_pp(k)`, `topup_cost_pp(k)`, `account_move_columns()` |
| `topup_effect` | enum {term, benefit, fund, new_slice, prem_buyout, guarantee_new_basis, guarantee_unchanged} | What the top-up raises or changes. Neutral value `benefit` on every point | none |
| `nv_m` | int ≥ 0 | Policy month of the guaranteed insurability increase; 0 for never. Neutral value `0` on every point | none |
| `nv_sum` | number ≥ 0 | The sum or annual annuity of the increase. Neutral value `0.0` on every point | none |
| `nv_end_age` | int ≥ 0 | Age at which the guaranteed insurability ends. Neutral value `0` on every point | none |
| `wd_m` | int ≥ 0 | Policy month of the withdrawal, counted from 1; 0 for never. Neutral value `0` on every point | none |
| `wd_amount` | number ≥ 0 | The amount of the withdrawal. Neutral value `0.0` on every point | none |
| `call_from_m` | int ≥ 0 | Policy month from which the benefit may be called; 0 for never. Neutral value `0` on every point | `payout_call_mth()`, `claim_status_mth()` |
| `extend_term_m` | int ≥ 0 | Months by which the *Rentenbeginn* is moved later from the agreed extension of the deferment; 0 for none. Read by `payout_start_mth()` through the core's `deferment_extension_m()`. Neutral value `0` on every point | `payout_start_mth()` |
| `extend_m` | int ≥ 0 | Policy month from which the extension holds; 0 for never. The extension acts only if this month is not past and lies before the agreed *Rentenbeginn*. Read by `deferment_extension_m()`. Neutral value `0` on every point | `payout_start_mth()` |
| `annuitize_share` | number, 0 to 1 | The share of the capital taken as an annuity. Here 1 on every point, the class having no capital option | all, derived |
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
| `rf_guar_share` | number, 0 to 1 | The share of the annuity factor that is guaranteed. Neutral value `1.0` on every point | none |
| `rf_form` | enum {guar_max, guar_only, current_min_annuity, current_only, at_start_min, share_of_current} | How the guaranteed and the current annuity factor combine. Neutral value `guar_max` on every point | none |
| `rf_int` | number ≥ 0 | The interest rate of the annuity factor; 0 for the technical interest rate. Neutral value `0.0` on every point | none |
| `rf_clause` | enum {fixed, trustee} | Whether the annuity factor is fixed or may be changed with a trustee. Neutral value `fixed` on every point | none |
| `rf_reduced` | int, 0 to 1 | 1 where the annuity factor has been reduced, 0 otherwise. Neutral value `0` on every point | none |
| `annuity_guar_pp` | number ≥ 0 | The guaranteed annual annuity at the agreed start; 0 for the annuity from the factor. Neutral value `0.0` on every point | none |
| `guarantee_period_m_next` | int ≥ 0 | The guarantee period after an agreed change; 0 for unchanged. Neutral value `0` on every point | none |
| `annuity_death_form` | enum {none, guarantee_period, premium_refund_less_annuity, capital_less_annuity, partial, lump_sum, multiple, fund_linked_db} | The form of the benefit on death while the annuity is paid. Neutral value `none` on every point | none |
| `annuity_term_m` | int ≥ 0 | The term of a temporary annuity in months; 0 for lifelong. Neutral value `0` on every point | none |
| `annuity_freq` | enum {annual, half_yearly, quarterly, monthly} | The payment frequency of the annuity. Neutral value `monthly` on every point | none |
| `annuity_freq_next` | enum {annual, half_yearly, quarterly, monthly}, or `-` for empty | The payment frequency of the annuity from the change month on. Neutral value `-` on every point | none |
| `annuity_timing` | enum {advance, arrears} | Whether the annuity is paid in advance or in arrears. Neutral value `advance` on every point | none |
| `annuity_esc_rate` | number ≥ 0 | The annual rate at which a benefit in payment rises. Neutral value `0.0` on every point | none |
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
| `certified` | int, 0 to 1 | 1 where the contract is certified as a Basisrente, 0 for a contract of the first years, closed without a certification. Neutral value `1` on every point | none |
| `marital_status` | enum {unknown, single, partner} | The marital status of the insured life at the valuation date; unknown where it is not recorded, the flat probability of a survivor then holds. Neutral value `unknown` on every point | none |
| `child_birth_year` | int ≥ 0 | Birth year of the youngest child entitled to an orphan's annuity; 0 for none. Neutral value `0` on every point | none |
| `di_claim_end_age` | int ≥ 0 | The age at which the benefit of the disability component ends; 0 for not used. Neutral value `0` on every point | none |
| `di_lifelong` | int, 0 to 1 | 1 where the benefit of the disability component is paid for life, 0 otherwise. Neutral value `0` on every point | none |
| `guarantee_form` | enum {continue, annuitize_pv} | How the guarantee period is served after death: continue pays the annuity on, `annuitize_pv` turns the present value of the outstanding payments into an annuity of the survivors. Neutral value `continue` on every point | none |
| `pols_gtd_init` | number ≥ 0 | The policies in the guarantee period after death at the valuation date. Neutral value `0.0` on every point | none |
| `surv_ann_pp_init` | number ≥ 0 | The survivor's or orphan's annuity of a year in payment at the valuation date, per policy. Neutral value `0.0` on every point | none |

The rows after the tariff's own columns are the common columns of the schema of the model points (`docs/vorbau.md`; `docs/core.md`, "The schema of the model points"): each of the ten model point tables carries them, the core checks every value against the schema when the table is read, and no formula reads them yet. A row gives the allowed range and the neutral value every shipped point carries, or how the value is derived for the point. The tariff's own columns above them are described in the same form in `schema_columns.csv` of this folder, and the table carries exactly the columns the two descriptions name. The last eight rows are the columns of the class that the schema build added beside the tariff's own: each stands at the end of `model_point_table.csv` with its neutral value on every point, is described in `schema_columns.csv` of this folder, is checked on reading and is read by no formula yet. `duration_init`, `zuzahlung_end_dur` and `guarantee_period_y`, where these notes name them, are no columns: they are the cells that give the columns `duration_m_init`, `zuzahlung_end_m` and `guarantee_period_m` in the whole years the formulas count in (their rows above).

**There is no `surr_rate`, no `lapse_rate` and no `kapitalwahl` column**, and their absence is a
statutory fact rather than a modelling simplification [R1] [R14] [REG-R39]. `lapse_rate` is the name a
modeller reusing the endowment or Schicht-3 chassis reaches for first; the decrement it names does not
exist here, and `bf_rate` — which is **not** a lapse — takes its place.

**An in-force paid-up point is represented wholly, not partly.** A model point opens either entirely
premium-paying (`paidup_at_init = 0`) or entirely premium-free (`paidup_at_init = 1`, the whole of
`pols_if_init` opening in the premium-free cohort with
`av_pu_at(0, "BEF_PREM") = av_open_pp() × pols_if_init`). A part-paid-up book is **two model points**,
which is the honest arrangement: averaging the two cohorts' reserves is pitfall 3. Model points 6 and
14 are such a book: one 2009 contract whose cohort went partly *beitragsfrei* at the anniversary of
1 January 2027, 2 % of the survivors of its policy year 18, so the paying share opens as point 6 and
the premium-free share as point 14, with the same contract facts and `policy_id`.

**Every model point opens at the valuation date 1 January 2027** (decision of 2026-11-11), so
`issue_year + duration_init = 2027` on all fourteen points of the tariff, and on the schema points, which take both columns from their point of descent. The ten new-business points of the tariff are business of
2027. The in-force points keep their year of issue and every contract fact and carry their state at
that date, rolled forward one year by the model itself from the state they had at 1 January 2026:
`pols_if_init`, `av_pp_init` and `annuity_pp_init` are the model's own `pols_paying(12)` and `av_pp(1)`
(point 6), `pols_paidup(12)` and `av_pu_at(1, "BEF_PREM") / pols_paidup(12)` (point 14),
`pols_if(12)` and `av_pu_at(1, "BEF_PREM") / pols_if(12)` (point 7), and `pols_if(12)` and `ann_pp(1)`
(point 8), written at full precision. Point 14's policies all froze together at the end of policy
year 18, so its per-policy reserve is exact: it equals the paying cohort's `av_pp(1)`.

**What restarts at the valuation date is accepted, not removed.** `t` and `k` count from the
valuation date (*Model scope and conventions*), and three assumptions are read on that clock: the
declared rate `decl_rate(k)` and the *Überschussrente* uplift `ann_bonus_rate(k)` by projection year,
and the expense inflation, `inflation_years(t) = proj_year(t)`. Moving the valuation date one year on
restarts all three on the in-force points, so the rolled points do not reproduce the projection of
1 January 2026 from its month 12: the expenses and the *Stückkosten* inflate from the new date (one
year's 2 % less on every later expense), and the graded declared path starts again at its 2,60 % band
(point 7, deferring, credits it a year longer). Over the run from 1 January 2027 that is 36,21 € less
expense and 1,80 € more annuity on points 6 and 14 together (`net_cf` outgo −0,03 %), 55,57 € less
expense and 151,58 € more annuity on point 7 (`net_cf` outgo +0,14 %) and 21,22 € less expense on
point 8 (`net_cf` outgo −0,01 %); no row moves by more than 0,40 €. With those three cells shifted
by the elapsed year (`decl_rate(k)` read at `k + 1`, `ann_bonus_rate(k)` at `k + 1`,
`inflation_years(t) = proj_year(t) + 1`) the rolled points, 6 and 14 summed, reproduce the old
projection from its month 12 within 1,2e-13 € — the state carries everything else. The shift is the
model's reading of an assumption keyed to the valuation date, and a book valued at a later date
reads its assumptions from that date.

**The opening state predates the table factory and is kept.** The in-force points were rolled
forward on the product's own mortality file, before Basis' switch to the table factory, and the
figures of the paragraph above are on that mortality. The state is kept as contract data. Rolled
forward again on the switched model, from the same points of 1 January 2026, the counts would be
`pols_if_init` 0,977701 on point 6 (shipped 0,974919), 0,019953 on point 14 (0,019896), 0,999322 on
point 7 (0,997071) and 0,992606 on point 8 (0,987282); the per-policy balances, `av_pp_init` and
`annuity_pp_init`, would be the shipped ones to the last bit, a death releasing its reserve to the fund.

### The shipped model point table

| # | What it is for | Key settings |
|---|---|---|
| 1 | **Anchor** — the worked example. A self-employed buyer at the product's typical entry age | 45 → 67, 2027, 6 000 € annual + 4 000 € *Zuzahlung*, 2 % *Dynamik*, no riders |
| 2 | Monthly premium, long deferment | 35 → 67, 3 000 € p.a. monthly, 3 % *Dynamik*, no *Zuzahlung* |
| 3 | Quarterly premium with the **survivor's annuity** switched on | 48 → 67, quarterly, `survivor_share = 0.60` |
| 4 | Half-yearly premium with a **10-year *Rentengarantiezeit*** | 52 → 67, half-yearly, `guarantee_period_m = 120` |
| 5 | ***Einmalbeitrag*** — the late-career deferral of a high-income year | 58 → 67, `prem_form = single`, 60 000 € once |
| 6 | **In-force, pre-2012 cohort, at the 60 age floor** — the premium-paying cohort | concluded 2009, `duration_m_init = 216`, `ret_age = 60`, `rechnungszins = 2,25 %`, `pols_if_init = 0,974919` |
| 7 | **In-force and already *beitragsfrei*** | concluded 2014, `duration_m_init = 156`, `paidup_at_init = 1`, `rechnungszins = 1,75 %`, `av_pp_init = 42 908,19 €` |
| 8 | **In-force and already in payment** — opens in the *Rentenphase*, `t_conv() < 0` | concluded 2006, `issue_age = 48`, `duration_m_init = 252`, `ret_age = 65`, `annuity_pp_init = 7 272,00 €` |
| 9 | **Boundary — the whole *Höchstbetrag*** | 50 → 67, 30 826 € p.a. annual [R2] [R20] — 124 800 € × 24,7 %, rounded up under § 10 Abs. 3 Satz 1 EStG, the 2026 ceiling, kept as the contract's premium on a 2027 issue |
| 10 | **Boundary — a *Kleinbetragsrente* this model annuitises rather than commutes** | 30 → 67, 300 € p.a. monthly (25 €/month) |
| 11 | **Boundary — the 50 % rule** | 42 → 67, quarterly, `buz_prem_share = 0.49` |
| 12 | Deferral to 70 with **both options on** | 55 → 70, monthly, `survivor_share = 0.60`, `guarantee_period_m = 240` |
| 13 | **Boundary — the guaranteed *Rentenfaktor* binds** | 46 → 67, `rf_guar_pp = 34.00`, `rf_scenario_id = low` |
| 14 | **In-force and *beitragsfrei* since the valuation date** — point 6's premium-free cohort | as point 6, `paidup_at_init = 1`, `pols_if_init = 0,019896`, `av_pp_init = 81 656,79 €` |
| 15 | **Schema point: keys.** Its `tariff_generation` is the generation of its *Beginnjahr*, as on the point it descends from (it carried `2017` until 2026-11-27). Descends from point 1 and is still computed as point 1: no formula reads the columns it sets | as 1 with `policy_id` = `DE-BAS-0015`, `tariff_id` = `basis_hinterbliebene`, `tariff_tier` = `kollektiv`, `tariff_line` = `komfort`, `layer` = `direct`, `pension_commitment` = `bolz`, `net_tariff` = `1`, `sales_channel` = `makler`, `collective_id` = `rahmen_a`, `surplus_group` = `gruppe_a`, `special_terms_id` = `sonder_a`, `benefit_exclusion_id` = `ausschluss_a` |
| 16 | **Schema point: contract and slices.** Descends from point 2 and is still computed as point 2: no formula reads the columns it sets | as 2 with `policy_id` = `DE-BAS-0016`, `contract_id` = `DE-BAS-0002`, `slice_no` = `2`, `slice_kind` = `dynamik`, `increment_basis` = `current`, `host_policy_id` = `DE-BAS-0002`, `coinsurance_share` = `0.5` |
| 17 | **Schema point: persons, ages and dates.** Descends from point 3 and is still computed as point 3: no formula reads the columns it sets | as 3 with `policy_id` = `DE-BAS-0017`, `issue_month` = `7`, `birth_month` = `9`, `main_due_month` = `7`, `contract_date_offset_m` = `6`, `tax_start_year` = `2026`, `smoker` = `N`, `lives` = `2`, `issue_age2` = `40`, `birth_year2` = `1985`, `birth_month2` = `3`, `sex2` = `F`, `smoker2` = `N`, `joint_form` = `last`, `life2_alive_init` = `0`, `occupation_class` = `BG2` |
| 18 | **Schema point: benefit and premium.** Descends from point 4 and is still computed as point 4: no formula reads the columns it sets | as 4 with `policy_id` = `DE-BAS-0018`, `sum_assured` = `25000.0`, `policy_term_m` = `240`, `prem_term_m` = `120`, `prem_current_pp` = `1260.0`, `prem_employer_share` = `0.5`, `premium_pattern_id` = `steigend_a`, `int_step_id` = `treppe_a`, `payout_plan_id` = `plan_a`, `benefit_schedule_id` = `linear_fallend`, `benefit_scale_id` = `delib_std`, `death_benefit_form` = `reserve_annuitized`, `risk_rider_sum` = `10000.0`, `rating_factor` = `1.25`, `rating_add_permille` = `2.5`, `rating_age_shift` = `3`, `rating_end_m` = `60`, `rating_kind` = `medical`, `accident_rider_sum` = `20000.0`, `di_waiver` = `1`, `di_rider_annuity` = `6000.0`, `ci_share` = `0.5`, `care_rider_annuity` = `3000.0`, `survivor_rider_annuity` = `2400.0` |
| 19 | **Schema point: surplus.** Descends from point 5 and is still computed as point 5: no formula reads the columns it sets | as 5 with `policy_id` = `DE-BAS-0019`, `surplus_use` = `bonusrente`, `surplus_use_next` = `ansammlung`, `surplus_switch_m` = `61`, `surplus_use_payout` = `volldynamisch`, `av_sur_pp_init` = `350.0`, `bonus_si_init` = `800.0`, `term_bonus_pp_init` = `120.0`, `bonus_res_pp_init` = `400.0`, `bonus_annuity_pp_init` = `60.0`, `risk_bonus_pct` = `0.25`, `bwr_key_init` = `150.0`, `sockel_pp_init` = `200.0` |
| 20 | **Schema point: status and in-force values.** Descends from point 6 and is still computed as point 6: no formula reads the columns it sets | as 6 with `policy_id` = `DE-BAS-0020`, `claim_status` = `call_phase`, `res_tariff_pp_init` = `4200.0`, `res_claim_pp_init` = `900.0`, `prem_cum_pp_init` = `6000.0`, `topup_cum_pp_init` = `1000.0`, `prem_rider_cum_pp_init` = `300.0`, `wd_cum_pp_init` = `500.0`, `paid_up_si_init` = `15000.0`, `paid_up_annuity_pp_init` = `480.0`, `paid_up_m_init` = `12`, `reinstate_count_init` = `1`, `arrears_pp_init` = `100.0`, `deferred_prem_pp_init` = `200.0`, `deferral_m_left` = `6`, `deferral_interest` = `1`, `deferral_instalments_left` = `12`, `pause_m_left` = `3`, `pause_m_used_init` = `6`, `pause_effect` = `term`, `loan_pp_init` = `2000.0`, `loan_rate` = `0.04`, `prem_deposit_pp_init` = `1500.0`, `admin_res_pp_init` = `75.0`, `res_topup_pp_init` = `950.0`, `acq_open_pp_init` = `400.0`, `acq_m_left_init` = `36`, `dyn_objections_init` = `2`, `nv_count_init` = `1`, `nv_sum_used_init` = `10000.0`, `claims_count_init` = `1`, `transfer_in_pp_init` = `8000.0`, `transfer_in_guar_pp_init` = `7000.0`, `other_annuity_pp` = `1200.0`, `manual_adj_pp_init` = `-50.0` |
| 21 | **Schema point: agreed future events.** Descends from point 7 and is still computed as point 7: no formula reads the columns it sets | as 7 with `policy_id` = `DE-BAS-0021`, `pup_m` = `121`, `bfz_share` = `0.5`, `reinstate_m` = `133`, `dyn_end_m` = `240`, `dyn_form` = `benefit`, `dyn_step_form` = `triennial`, `topup_m` = `61`, `topup_amount` = `5000.0`, `topup_effect` = `fund`, `nv_m` = `73`, `nv_sum` = `10000.0`, `nv_end_age` = `50`, `wd_m` = `85`, `wd_amount` = `2000.0`, `call_from_m` = `241`, `extend_term_m` = `60`, `extend_m` = `229`, `annuitize_share` = `0.5`, `change_m` = `49`, `prem_freq_next` = `quarterly`, `prem_adj_m` = `37`, `prem_adj_factor` = `0.9`, `transfer_in_m` = `25`, `transfer_in_amount` = `8000.0`, `transfer_out_m` = `145`, `transfer_allowed` = `0`, `va_m` = `97`, `va_share` = `0.5`, `va_origin` = `1`, `collective_exit_m` = `109` |
| 22 | **Schema point: annuity and benefit phase.** Descends from point 8 and is still computed as point 8: no formula reads the columns it sets | as 8 with `policy_id` = `DE-BAS-0022`, `deferment_period_m` = `120`, `ret_month` = `7`, `ret_age_earliest` = `62`, `ret_age_latest` = `72`, `ret_shift_m` = `-12`, `rf_guar_share` = `0.5`, `rf_form` = `guar_only`, `rf_int` = `0.0125`, `rf_clause` = `trustee`, `rf_reduced` = `1`, `annuity_guar_pp` = `1800.0`, `guarantee_period_m_next` = `180`, `annuity_death_form` = `capital_less_annuity`, `annuity_term_m` = `240`, `annuity_freq` = `quarterly`, `annuity_freq_next` = `annual`, `annuity_timing` = `arrears`, `annuity_esc_rate` = `0.01`, `annuity_sur_pp_init` = `120.0`, `annuity_sur_guar_pp_init` = `60.0`, `annuity_duration_m_init` = `24`, `guarantee_m_left_init` = `36`, `annuity_paid_cum_pp_init` = `4800.0`, `capital_conv_pp_init` = `60000.0`, `payout_arrears_pp_init` = `200.0`, `overpaid_pp_init` = `100.0`, `cover_end_age` = `65`, `prem_end_age` = `60`, `karenz_m` = `6`, `karenz_m_left_init` = `3`, `claim_duration_m_init` = `18`, `claim_pending_m_init` = `4` |
| 23 | **Schema point: funds and guarantee.** Descends from point 9 and is still computed as point 9: no formula reads the columns it sets | as 9 with `policy_id` = `DE-BAS-0023`, `fund_units_init` = `50.0`, `unit_price_init` = `105.0`, `surplus_units_init` = `5.0`, `fund_id` = `fonds_a`, `fund_alloc_id` = `mix_a`, `fund_alloc_next_id` = `mix_b`, `fund_switch_m` = `61`, `rebalancing` = `1`, `glide_rule_id` = `standard`, `units_guard_init` = `20.0`, `unit_price_guard_init` = `102.0`, `guar_level` = `0.8`, `guarantee_base` = `savings`, `guarantee_scope` = `surrender`, `guar_capital_pp` = `30000.0`, `lockin_pp_init` = `1000.0`, `lockin_rule` = `annual` |
| 24 | **Schema point: the tariff's own new columns.** Descends from point 10 and is still computed as point 10: no formula reads the columns it sets | as 10 with `policy_id` = `DE-BAS-0024`, `certified` = `0`, `marital_status` = `partner`, `child_birth_year` = `2015`, `di_claim_end_age` = `67`, `di_lifelong` = `1`, `guarantee_form` = `annuitize_pv`, `pols_gtd_init` = `0.9`, `surv_ann_pp_init` = `1440.0` |

**The points of the schema build.** Points 15 to 24 were added by the schema build (`docs/vorbau.md`, stage A5). Each descends from one of the points 1 to 10: it carries that point's value in every column a formula reads, a `policy_id` of its own, and values that are not neutral in the new columns of one group of the schema of the model points (`docs/core.md`, "The schema of the model points"), columns the core checks and no formula reads. Its computation is therefore still that of the point it descends from; the computation behind the columns is not built. The values are settings of the build, each chosen within its column's range alone: they need not fit one another or the tariff, and the commit that first computes a column has to set the point right. Since the Basisrente reads the payout of the core (`docs/core.md`, "The Basisrente on the payout of the core"), points 19, 22 and 24 take from points 5, 8 and 10 the columns of the payout Basis reads (`surplus_use_payout`, the shift and the bounds of *Rentenbeginn*, `annuity_duration_m_init`, `rf_form`, `guarantee_m_left_init`, `annuity_sur_pp_init`, the rhythm, term and escalation of the annuity, `pols_gtd_init`); the values they stated are kept in `tests/helpers.py`, `BASIS_PAYOUT_POINTS`, and the rows above still name them. Points 8 and 22 state `prem_status` `complete`.

Between them the fourteen points of the tariff exercise both premium forms, all four payment frequencies, all three
in-force shapes (accumulating, paid-up, in payment) and a part-paid-up book as two points, both option
modules separately and together, both age-floor cohorts, four guarantee vintages and four boundary cases.

---

## State variables

| Variable | Description | Updated |
|---|---|---|
| `proj_len_y` | Number of projected **years**, `omega_age() − age(0)` | once per model point |
| `proj_len` | Number of projected **months**, `12 × proj_len_y()`; the frame's exclusive end | once per model point |
| `k_conv`, `t_conv` | The projection **year** in which *Rentenbeginn* falls, `ret_age − age(0)`, and the **month** of the first instalment, `12 × k_conv()`; **< 0 for a point that opens in payment** | once per model point |
| `age_y(k)`, `duration_y(k)`, `calendar_year_y(k)` | Attained age, completed policy years and calendar year in projection year `k`; `age(t)`, `duration(t)` and `calendar_year(t)` read the same quantities from a month | annual, stepping on the anniversary |
| `pols_if(t)` | Policies in force at the **start** of month `t`, paying and premium-free together; the weight on that same `result_cf()` row | monthly recursion |
| `pols_paying(t)` | The premium-paying subset at the start of month `t` | monthly recursion |
| `pols_paidup(t)` | The premium-free subset, `pols_if(t) − pols_paying(t)` | monthly |
| `pols_if_at(t, timing)` | End-of-period state: `"BEF_DECR"`, `"AFT_DEATH"`, `"AFT_FREEZE"`, the last after the *Beitragsfreistellung* has moved policies between the two cohorts | within month `t` |
| `pols_death(t)` | Expected deaths in month `t`, split as `pols_death_paying(t)` and `pols_death_paidup(t)` | monthly |
| `pols_freeze(t)` | Policies going premium-free at the end of month `t` (the *Beitragsfreistellung* transition); non-zero only where `is_anniv(t)` | annual, in the year's last month |
| `pols_gtd(t)` | *Rentengarantiezeit* continuations running at the start of month `t` | monthly recursion |
| `av_pp_at(k, timing)` | *Deckungskapital* **per premium-paying policy**: `"BEF_PREM"`, `"AFT_PREM"`, `"AFT_INT"` | within year `k` |
| `av_pp(k)` | `av_pp_at(k, "BEF_PREM")` | annual |
| `av_pu_at(k, timing)` | *Deckungskapital* of the **premium-free cohort, at fund level**, same three timings | within year `k` |
| `av_at(k, timing)` | The whole *Deckungskapital* at fund level, `av_pp_at(k, ·) × pols_paying(12k) + av_pu_at(k, ·)` | within year `k` |
| `av(k)` | `av_at(k, "BEF_PREM")`; **zero for every `k > k_conv()`** | annual |
| `cred_rate(k)` | The rate credited to the *Deckungskapital*, `max(rechnungszins, decl_rate(k))` | annual |
| `ann_pp(k)` | **Annual** annuity per surviving annuitant in year `k`, in the *Rentenphase* only | annual recursion |
| `ann_mth_pp(t)` | The monthly instalment actually paid, `ann_pp(proj_year(t)) / 12` | monthly |
| `beitragssumme` | The contract's *Beitragssumme* at inception, the base of the 25 ‰ *Zillmerung* cap | once per model point |

There is **no** account value in the *Rentenphase*: the whole fund converts at `k_conv()` into an
annuity obligation, and the reserve that stands behind that obligation is a
*Deckungsrückstellung*, which delib cites and does not compute.

---

## Assumption inputs

Three classes are distinguished and every entry is tagged. Class (a) is contractual, statutory or
tariff-fixed and is cited; class (b) is the insurer's current discretionary scale, revisable annually;
class (c) is the modeller's view of experience.

### The tariff generations

`generation_table.csv` lists the generations of the tariff, each a value of the shared list
`tariff_generation`, with the window of issue years it was sold in (`first_issue_year` to
`last_issue_year`) and its *Rechnungszins* (`rechnungszins`), every row with the provenance
`decision of the owner, 2026-11-27`. The windows follow one another without a gap or an overlap,
and a generation's rate is at or below the *Höchstrechnungszins* of every issue year of its window;
the generations start with the market start of the class, and a tariff runs on until a falling
*Höchstrechnungszins*, a change of law or a change of table forces a new one. The class is sold since 1 January 2005, so its first generation is `2005`.

| Generation | Issue years | *Rechnungszins* |
|---|---|---|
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
own, which need not follow from the year of issue. The cell `generation_rechnungszins()` reads
the rate of the point's generation from the table (`Data.generation_table_dict()`), the rate a
point of the generation is given and the ceiling of its own rate, kept for the later rules of the
generations; no formula reads it yet, so the results do not depend on the table.

### The first-order rate by generation

The first-order rate of the tariff, the rate the reserve (`res_mort_tariff_mth`) and the diagnostic
present value of the annuity (`annuity_pv_first`) read, is the table `dav2004r_proxy` on one of two
bases, chosen by the item `mort_tariff_unisex` for the point's generation (decision of the owner,
2026-11-30):

- **Unisex blend** (`mort_tariff_unisex` = 1, the tariff type and so the generations 2013, 2015,
  2017, 2022 and 2025, the neutral value included): `unisex_mix_male` 0.45 times the male rate plus
  0.55 times the female rate at the same attained age and birth year. The male share is 50 % men in
  the portfolio and five percentage points of safety margin in favour of women **[std]**.
- **Own sex** (`mort_tariff_unisex` = 0, the rows of `param_keyed.csv` for the generations 2005, 2007
  and 2012): the rate of the insured's own sex, as before the rule.

The best estimate `mort_rate(t)` stays on the own sex in every generation. The conversion at
*Rentenbeginn* reads neither the blend nor the own-sex tariff rate: it runs on `rf_guar_pp` and the
insurer's table. Hence the rule changes the reserve of the points of the generations from 2013 on, and
the neutral 2025 among them, and leaves the cash flows, the account and the annuity as they are. Two
notes for the owner: the generation 2012 window is the issue year 2012 as a whole, so it holds contracts
concluded after 21 December 2012, for which [REG-R34] forbids sex in pricing; and the core's rule for a new
`param_keyed.csv` asks for a row `added:` in the product's `UPSTREAM.md`, which this change does not write.

### (a) Contractual / guaranteed elements (cited)

| Input | Value | Basis |
|---|---|---|
| Annuity form | Monthly, lifelong, on the taxpayer's own life; **no lump sum of any kind at any date** | [R1] [REG-R39] |
| Earliest *Rentenbeginn* | Completion of the 62nd year for contracts concluded after 31 December 2011; the 60th for earlier ones | [R1] [R8] [REG-R39] — § 10 Abs. 1 Nr. 2 Buchst. b aa and § 10 Abs. 6 EStG, both read |
| Surrender value | **None at any duration.** § 169 VVG inoperative; no *Stornoabzug* | [R1] [R14] [REG-R28] |
| *Beitragsfreistellung* | Exercisable at any time for the end of the current premium period; converts to a premium-free entitlement to a reduced annuity | [R14] [REG-R28] |
| Death benefit, base design | **Nothing** before *Rentenbeginn*; the annuity simply ends after it | [R1] [REG-R39] |
| Death benefit, rider on | The *Deckungskapital*, payable **only where an eligible survivor exists**, and applied as the single premium of a survivor's annuity | [R1] |
| Permitted survivors | Spouse or registered partner; children while *Kindergeld* or the *Kinderfreibetrag* runs | [R1] [REG-R39] |
| *Rentengarantiezeit* | Remaining instalments to the end of the guaranteed period, **only to an eligible survivor**, **never commutable** | [R1] |
| BUZ premium share | Supplementary covers strictly **below 50 %** of the total contribution | **not [R1]** — the statute requires only that the cover be *ergänzend*. The 50 % test is BMF-Schreiben v. 24.05.2017 Rz. 38, measured on the actual total premium payable [R18], and is a contract term in the GDV BUZ model conditions § 9 Abs. 2 [S12] |
| Conversion rule | `ann_pp = fund / 10 000 × max(rf_guar_pp, rf_curr) × 12`, reduced by the option factors | [R17] [S1] |
| *Rechnungszins* (`rechnungszins`) | The cohort's *Höchstrechnungszins*: 1,00 % from 1 January 2025; 0,25 % 2022–2024; 0,90 % 2017–2021; 1,25 % 2015–2016; 1,75 % 2012–2014; 2,25 % 2007–2011; 2,75 % 2004–2006. **Fixed at conclusion for the whole term** | [R16] [REG-R14] [REG-R15] |
| *Höchstzillmersatz* (`charge_acq_bsum_once`) | **25 ‰ of the *Beitragssumme***, from 1 January 2015 (40 ‰ before) | [R16] [REG-R16] [REG-R20] |
| *Überschussbeteiligung* entitlement | Statutory, on the same terms as any German life contract; MindZV floor 90 % / 90 % / 50 % | [R15] [REG-R24] [REG-R18] |
| Mortality basis | **DAV 2004 R**, generational; first order for pricing and the guaranteed *Rentenfaktor*, second order for the best estimate. **Not public, not redistributed** | [R17] [REG-R47] [REG-R49] |
| Unisex | Mandatory from 21 December 2012; from the generation 2013 the first-order tariff rate is the unisex blend with male share 0,45 **[std]**, `sex` enters no tariff rate; the generations 2005, 2007 and 2012 keep the own sex (decision of the owner, 2026-11-30) | [REG-R34]; owner's decision |

### (b) Insurer-discretionary current elements (snapshot; revisable annually)

| Input | Base-run value | Basis |
|---|---|---|
| Declared *laufende Verzinsung* `decl_rate(t)` | **2,60 %** p.a. for `t = 0…9`, **2,40 %** for `t = 10…19`, **2,20 %** thereafter, in scenario `base` | **[std]** (i) |
| Credited rate | `cred_rate(t) = max(rechnungszins, decl_rate(t))` — the declared rate is the total credited rate, **not** a spread over the *Rechnungszins* | **[std]** (ii) |
| *Schlussüberschussanteil* `terminal_bonus_rate` | **4,0 %** of the fund, allocated **only at *Rentenbeginn*** | **[std]** (iii); single-date allocation [R15] |
| *Überschussrente* `ann_bonus_rate(t)` | **1,0 %** p.a., compounding — a *teildynamische Rente* | **[std]** (iv) |
| *Aktueller Rentenfaktor* `rf_curr(age)` | **31,50 €** at age 67 in scenario `base`; scenario `low` runs about 12 % below it | **[std]** (v) |
| *Verwaltungskosten* β on premium | **7,5 %** of each *laufender Beitrag* and *Zuzahlung* | **[std]**; band 5 %–10 %, product-spec |
| *Verwaltungskosten* γ on the reserve | **0,35 %** p.a. of the *Deckungskapital* | **[std]**; band 0,2 %–0,6 % |
| *Stückkosten* `charge_admin_pp_ann` | **36,00 €** per policy p.a., inflating at `expense_infl` | **[std]** |
| Acquisition charge on a *Zuzahlung* `charge_acq_sp_once` | **2,5 %** of each *Zuzahlung*, charged in the year it is paid | **[std]**; gap 8 |
| *Ratenzahlungszuschlag* | 1,000 annual · 1,020 half-yearly · 1,030 quarterly · 1,050 monthly, on the *laufender Beitrag* only | **[std]**; market convention |
| Option cost on the *Rentenfaktor* | `guarantee_period` 0 → 1,000; 10 → 0,995; 20 → 0,974. `survivor` 0,00 → 1,000; 0,60 → 0,930 | **[std]** (vi) |

(i) **No declared rate specific to a Basisrente was established anywhere in the delib corpus**, and
the market-average rates in sibling delib files are Schicht-3 and endowment figures that must not be
relabelled. The path is a scenario, not a forecast: it starts above the 1,00 % *Höchstrechnungszins*
by a plausible surplus margin and grades down, so the guarantee does not bind on the base run.
(ii) German declared rates are quoted as the **total** credited rate including the *Rechnungszins*, so
`cred_rate` is a `max`, not a sum. Adding the declared rate **on top of** the guarantee is pitfall 6.
(iii) The single-date allocation is a **contract fact** [R15] — no surrender means no early-exit
trigger — while the 4,0 % level is **[std]** with nothing behind it.
(iv) A *volldynamische Rente* would consume the whole first-order margin released in the payout phase
and a *konstante Rente* none; 1,0 % is deliberately in between, and it decides how much of the
conversion-basis wedge (see *Key sensitivities*) is given back.
(v) **One guaranteed *Rentenfaktor* level now exists in the corpus and no range or time series does**
(gap 4). NÜRNBERGER's *Muster*-PIB gives a guaranteed **24,94 €** per month per 10 000 € at 67 on a
2025 fund-linked contract [S13]; the shipped guaranteed factors are 28,00 € at the anchor and 34,00 €
at model point 13, i.e. above it, and were **not re-calibrated in this pass** — see `model.md`. The
base *current*-factor scenario is set **above** the guaranteed factor so `max(gtd, curr)` is visibly
operative, and the `low` scenario below it so model point 13 exercises the other branch.
(vi) Anchored on the sibling corpus's Schicht-3 illustration — a 10-year *Rentengarantiezeit* at about
0,5 % of the annuity, 20 years at 2,6 %, 30 years at 8,0 % — **[unverified] and explicitly not
transferable** to Schicht 1. The survivor factor has no anchor at all.

### (c) Behavioural / experience assumptions (the modeller's view)

**Every input in this class is [std] and none of it has a source.** No German insurer publishes a
*Beitragsfreistellung* rate, a *Zuzahlung* take-up, an eligible-survivor probability or a
best-estimate factor for a Basisrente, and the research file records the absence as gap 3.

| Input | Base-run value | Rationale |
|---|---|---|
| Mortality best-estimate factor `mort_be_factor` | **1.15** of the first-order table `dav2004r_proxy`, on the own sex | The first-order table carries the DAV's prudential margins [R17] [REG-R47]; on an annuitant table the margin is mortality below expectation, so the best estimate lies above it. 1.15 is the same round step as RV's, so the two annuity products share one second-order view of the same table (acceptance of 2026-11-09); the direction is sourced (bib `DAV-Fortbildung/DAV vor Ort/Koeln-Bonn-Duesseldorf/2026_08_04_qx-Club_Gottschalk_Kundennutzen.pdf` p. 15–16), the level is a Setzung and is the single largest unanchored number in the payout phase |
| Mortality table and its improvement | `dav2004r_proxy`: base rate `0.008 × 1.11^(x − 65)` for a man in the base year 2005, a woman at 0,6 of it; annual improvement **2,5 %** up to age 75, linear to **1,25 %** at 90 and to 0 at 120, the same for both sexes; `q = 1` at 120 | The table's, not the product's: its rows stand in `core/Core/Data/param_tables.csv` and every reader of the table shares them. Keeps the basis **generational**, which is what a replacement must preserve [REG-R49]; the tapering trend is a round simplification of DAV 2004 R's own *Starttrend* / *Zieltrend* structure, not a replication |
| *Beitragsfreistellung* rate `bf_rate(dur)` | **4,0 %** at durations 1–5, **3,0 %** at 6–10, **2,0 %** at 11+ | Higher than a Schicht-3 lapse rate early — the buyer's income is volatile by construction and going premium-free is free of penalty and reversible — and lower late, because there is no realisable value to tempt anyone out. That **shape** is argued in `product-spec.md`; the levels are invented |
| *Zuzahlung* take-up `zuz_take_up(dur)` | **0.70** at durations 1–5, **0.85** at 6–15, **0.90** at 16+ | The *Zuzahlung* is paid out of a profit not known until the year end, so it is behavioural, not contractual. Rising with duration because the contract and the habit bed in |
| Eligible-survivor probability `elig_surv_prob` | **0.55** | The probability that a spouse or registered partner, or a *Kindergeld*-eligible child, exists at the moment of death [R1]. On a contract taken at 45 and running to 67 the child channel has usually closed, so this is in substance a marriage-survival probability. **One of the most consequential [std] numbers in the whole delib library** |
| Acquisition expense `expense_acq_pp_once` | **250,00 €** at inception | Round-number placeholder |
| Initial commission `comm_acq_bsum_once` | **2,5 % of `beitragssumme`**, paid at inception | Sized to the *Zillmerung* cap [R16], the German design in which what the insurer pays out is what it may write into the reserve. **A carrier's published figure now matches it exactly**: NÜRNBERGER's *Muster*-PIB puts *Abschluss- und Vertriebskosten* at "*2,50 % der vereinbarten Beiträge*", 900,00 € on a 36 000 € *Beitragssumme* [S13] — that is the cost, not the commission, but on the German design they are the same lever. [S2]'s 1 575 € specimen *Abschlussprovision* stays [unverified] |
| Renewal commission `comm_renew_prem_inst` | **1,5 %** of premiums plus *Zuzahlungen* from policy year 2 | Market convention; no level established |
| Makler commissions `comm_acq_bsum_makler`, `comm_renew_makler` | **40 ‰** of `beitragssumme`, paid at inception; **1,0 %** of premiums plus *Zuzahlungen* from policy year 2; on a `makler` point that is not a *Nettotarif* only | Task Vertriebsweg makler, Provision; [std]; the Abschlussprovision lies above the 25 ‰ *Höchstzillmersatz*, as the makler charge does |
| Maintenance expense `expense_admin_pp_ann` | **60,00 €** per in-force policy p.a., inflating | Placeholder |
| Annuity administration `expense_annuity_pp_ann` | **36,00 €** per annuitant p.a., inflating | Placeholder; the payout phase is administratively cheaper than the accumulation phase |
| Expense inflation `expense_infl` | **2,0 %** p.a. | The house-wide rate, the item `expense_infl` of the core file `core/Core/Data/param_core.csv` |
| *Zillmerung* spread `acq_spread_years` | **5** years | **Cited, not [std] — gap 8 is closed.** The AltZertG's own five-year rule (§ 1 Abs. 1 Satz 1 Nr. 8) sits in the *Altersvorsorgevertrag* definition and § 5a does not import it [R10]; but **VVG § 165 Abs. 2** computes the premium-free benefit on the *Rückkaufswert* of § 169 Abs. 3, whose floor is the reserve "*bei gleichmäßiger Verteilung der angesetzten Abschluss- und Vertriebskosten auf die ersten fünf Vertragsjahre*" [R14] — and a *Beitragsfreistellung* is the only exit this product has. Two retrieved wordings state it directly: GDV model conditions § 10 Abs. 1 (with the shorter premium term as the alternative) and CosmosDirekt LA 1079 A § 8 Abs. 1 [S12] [S1] |

**No decrement other than death and the *Beitragsfreistellung* transition exists in this model.** No
surrender, no assignment, no provider transfer, no commutation. That is the product [R1] [REG-R39]
[REG-R40], and pitfall 1 is what happens when a modeller carries one across by habit.

---

## Cash flow components and recursions

### Notation (defined once, used throughout)

| Symbol | Cells | Meaning |
|---|---|---|
| `t` | — | projection **month**, **0-based**: `t = 0 … 12n − 1`, `12n = proj_len()` |
| `k` | `proj_year(t)` | projection **year**, `t // 12`, **0-based**: `k = 0 … n − 1`, `n = proj_len_y()`; the contractual policy year is `d(k) + 1` |
| `x(k)`, `d(k)`, `y(k)` | `age_y(k)`, `duration_y(k)`, `calendar_year_y(k)` | attained age, completed policy years, calendar year in year `k`; all three step on the anniversary |
| `T` | `k_conv()` | the projection year in which *Rentenbeginn* falls; `12T = t_conv()` is the month of the first instalment; `T < 0` for a point that opens in payment |
| `l(t)`, `lᵖ(t)`, `lᶠ(t)` | `pols_if(t)`, `pols_paying(t)`, `pols_paidup(t)` | in force, premium-paying and premium-free at the start of **month** `t`; `l = lᵖ + lᶠ` |
| `q(t)` | `mort_rate(t)` | best-estimate **annual** death rate of the year month `t` falls in, `mort_rate_base(t) × mort_be_factor` |
| `q_mth(t)` | `mort_rate_mth(t)` | its geometric twelfth, `1 − (1 − q(t))^(1/12)`; **the rate the recursion applies** |
| `qᵗ(x)` | `mort_rate_at_age(x)` | the first-order table rate at attained age `x`, own sex, birth year `g`: the rate of the calendar year `g + x` |
| `g` | `birth_year()` | the birth year the generational table is read at, the point's column `birth_year`, `issue_year − issue_age` on every shipped point |
| `f(t)` | `bf_rate(t)` | *Beitragsfreistellung* rate, **annual**, applied after the death decrement of the year's last month |
| `g(t)` | `pols_gtd(t)` | *Rentengarantiezeit* continuations running at the start of month `t` |
| `A(k)`, `Aᵖ(k)`, `Aᶠ(k)` | `av_at(k, ·)`, `av_pp_at(k, ·)`, `av_pu_at(k, ·)` | *Deckungskapital*: fund level, per paying policy, and premium-free block at fund level |
| `P(k)`, `Z(k)` | `prem_pp(k)`, `zuz_pp(k)` | the *laufender Beitrag* paid and the *Zuzahlung* paid, per paying policy, per year; `P(k)` is the agreed premium of the year times the share of its instalments that flow, `prem_flow_share_y(k)`, plus the back payment `prem_back_paid_pp(k)`, 0.0 |
| `P₀`, `δ`, `φ` | `prem_gross_level_pp`, `dyn_rate`, `prem_freq_load()` | base premium at inception, *Beitragsdynamik*, *Ratenzahlungszuschlag* |
| `S` | `beitragssumme()` | the *Beitragssumme* at inception |
| `α`, `α_z`, `β`, `γ`, `u(k)` | `alpha_amort_pp(k)`, `alpha_zuz_pp(k)`, `charge_admin_prem_inst`, `charge_admin_av_ann`, `unit_cost_pp(k)` | the four charges struck against the account, all annual |
| `a_run(k)` | `acq_run_pp(k)` | the running acquisition charge of a `direkt` point, 0 elsewhere; struck against the account like β |
| `N(k)` | `prem_to_av_pp(k)` | premium credited to the account after all four charges and the running acquisition charge |
| `i(k)` | `cred_rate(k)` | credited rate, `max(rechnungszins, decl_rate(k))` |
| `σ` | `terminal_bonus_rate` | *Schlussüberschussanteil* rate at *Rentenbeginn* |
| `F` | `fund_at_conv()` | the fund converted at *Rentenbeginn*, including the terminal bonus |
| `R` | `rentenfaktor_applied()` | `max(rf_guar_pp, rf_curr(ret_age)) × rf_option_factor()` |
| `a(k)` | `ann_pp(k)` | **annual** annuity per surviving annuitant in year `k` |
| `a(k)/12` | `ann_mth_pp(t)` | the monthly instalment actually paid, in advance, in month `t` |
| `b(k)` | `ann_bonus_rate(k)` | the *Überschussrente* uplift applied at the end of payout year `k` |
| `π` | `elig_surv_prob` | probability an eligible survivor exists at the moment of death |
| `s` | `survivor_share` | the survivor's annuity as a fraction of the main annuity; `0` = rider off |
| `G` | `guarantee_period_y()` | *Rentengarantiezeit* in years from *Rentenbeginn*, `guarantee_period_m // 12` |
| `E(t)`, `C(t)` | `expenses(t)`, `commissions(t)` | insurer expense and commission outgo, fund level, per month |

`q`, `f`, `i`, `b` are per-annum rates and `q_mth` is the only monthly one; `A`, `P`, `Z`, `F`, `a`,
`E`, `C` are EUR; `R` is euro of monthly annuity per 10 000 € of capital.

### Premiums

The *Beitragsdynamik* compounds on the base premium from inception, so it is keyed to the **policy
duration**, not the projection year — which is what makes an in-force point work:

```
prem_gross_pp(k) = prem_gross_level_pp × (1 + δ)^n(d(k))             for prem_form = "regular"
P(k)             = prem_gross_pp(k) × φ        if prem_due(12 k) and not paid-up
                 = 0                          otherwise
```

**The agreed end of the Beitragsdynamik.** The column `dyn_end_m` (policy month counted from 1, 0 = never)
ends the indexation. The cell `dyn_steps(y)` gives the number of increases by policy year `y`, 0 in the first
year: `y` where `dyn_end_m` is 0, else `min(y, (dyn_end_m − 1) // 12)`. The increase at the start of policy
year `j` falls in policy month `12 j + 1` and takes effect only where that month does not lie after
`dyn_end_m`, so the last increase is the one of policy year `(dyn_end_m − 1) // 12`; after it the premium
holds at that level. `n(d(k)) = dyn_steps(duration_y(k))` is the exponent of `prem_gross_pp(k)`, and the
exponent of the *Beitragssumme* is `dyn_steps(u)` in place of `u`, so the *Beitragssumme*, the initial
commission and the *Zillmerung* base follow the limited schedule. The end is a contract month and not an
event: no `event_acts` test is made and the valuation date is not read, so an end before the valuation
date holds in the same way. The *Zuzahlung* `zuz_pp(k)` carries no *Dynamik* and is unchanged; the account,
the charges and the *Rente* follow the premium paid. Neutral values change nothing: on `dyn_end_m` = 0
`dyn_steps(y)` is `y`, and on `dyn_rate` = 0 the factor is 1, with no error raised. The *Dynamik* end
is a rule of the product; the core's `dyn_end_m()` is only read.

with `φ = prem_freq_load` at `prem_freq` from `prem_freq_table.csv`. For `prem_form = "single"` the
*Einmalbeitrag* is paid once, in year `k = 0` and only when `duration_init = 0`, and `φ = 1` — a
single payment carries no *Ratenzahlungszuschlag* (pitfall 8).

**An agreed change of the payment frequency.** From the policy month `change_m` (counted from 1, 0 = never)
the contract is paid at `prem_freq_next` (`-` = no change), and the premium of the projection year whose
first month is in effect from that month takes the *Ratenzahlungszuschlag* of the new frequency:

```
φ(k) = prem_freq_load of prem_freq_next     if change_m > 0, prem_freq_next ≠ "-", and 12 k ≥ change_m − 1 − 12 duration_init
     = prem_freq_load of prem_freq          otherwise
```

The cells are `prem_freq_changes()` (the product's override, `((change_m(), prem_freq_next()),)`, or `()`
where `change_m()` is 0 or `prem_freq_next()` is `-`), `prem_freq_mth(t)`, `prem_freq_load_mth(t)`
and `instalments_mth(t)` of the core, read at `12 k` by `prem_pp(k)`. The premium stays one payment a
year at the first month of the projection year (`prem_due`), and the tariff premium before loading
(`prem_gross_pp(k)`) and the benefit are unchanged. No fee falls on the change. The *Zuzahlung* carries
no loading and is unchanged. The rule has no effect on a single premium, whose loading is 1.000, nor on
a paid-up contract, whose premium flow share is 0. Whether the change month lies before the valuation
date is decided by the core's `event_value`, not by this cell. Neutral value `change_m = 0` or
`prem_freq_next = -` changes nothing.

**An agreed premium adjustment.** From the policy month `prem_adj_m` (counted from 1, 0 = never) the
contract pays the agreed premium times `prem_adj_factor` (neutral `1.0`). The product's override
`prem_gross_level_pp_changes()` returns `((prem_adj_m(), prem_adj_factor_agreed() × prem_gross_level_pp()),)`,
or `()` where `prem_adj_m()` is 0, on a single premium and on a paid-up contract. The core's
`prem_gross_level_pp_mth(t)` reads it through `event_value`, and `prem_gross_pp(k)` reads it at `12 k`:

```
prem_gross_pp(k) = prem_adj_factor × prem_gross_level_pp × (1 + δ)^d(k)   if 12 k ≥ prem_adj_m − 1 − 12 duration_init
                 = prem_gross_level_pp × (1 + δ)^d(k)                    otherwise
```

The year that begins in or after the adjustment month takes the adjusted premium, and the dynamic
compounds on it from there. The *Beitragssumme* (`beitragssumme()`) reads the same premium at the start
of each policy year, so it takes the adjusted premium from the policy year it acts in; the initial
commission and the *Zillmerung* base, both struck on the *Beitragssumme*, follow it. The benefits follow
the account the adjusted premium flows into. The *Zuzahlung* is unchanged and carries no adjustment. A
change agreed before the valuation date has no effect, the core's `event_value` deciding that. Neutral
value `prem_adj_m = 0` or `prem_adj_factor = 1.0` changes nothing, and no error is raised.

The *Zuzahlung* is behavioural and carries no frequency loading:

```
Z(k) = zuzahlung_pp × zuz_take_up(d(k))      if k < T and d(k) < zuzahlung_end_dur and not paid-up
     = 0                                     otherwise
```

**The contribution keeps the annual grid, and the *Ratenzahlungszuschlag* is the reason.** A German
tariff prices a half-yearly, quarterly or monthly mode by loading the **amount** through `φ`, not by
moving the *Versicherungsperiode*, and the account the contribution is credited to is a
*Deckungskapital* struck per *Versicherungsjahr*. So the whole year's *Beitrag* and *Zuzahlung* fall
in the first month of the projection year — `prem_due(t)`, `t % 12 == 0` and `k < T` — whatever `prem_freq` says,
and splitting the cash into instalments while crediting the account annually would make the fund's
cash and the account's credit disagree inside the year for no gain in fidelity.

```
premiums(t)    = ( P(k) + Z(k) ) × lᵖ(t)   if t % 12 == 0, else 0,    k = proj_year(t)
                 the money collected: the laufender Beitrag and the Zuzahlung beside it
```

The weight is the count at the start of the projection year, which is the annual-step model's own
`lᵖ(k)`, so both columns sum over a year to that model's figure exactly. The
BUZ appears only through a reporting cells that reconstructs the **total** contribution the
policyholder pays:

```
prem_total_pp(k) = ( P(k) + Z(k) ) / ( 1 − buz_prem_share )
```

`prem_total_pp` **never enters `net_cf`** — the BUZ premium buys a cover this model does not project —
and `buz_prem_share < 0.50` is the statutory invariant [R1] the test module asserts (pitfall 17).

### Charges and the premium credited to the account

The *Beitragssumme* is struck once, at inception, on the contractual *laufender Beitrag* including its
*Dynamik* and **excluding** *Zuzahlungen*, which is the conservative reading of an unresolved question
(gap 8):

```
S = Σ_{u=0}^{m−1} prem_gross_level_pp × (1 + δ)^u          for prem_form = "regular", m = ret_age − issue_age
  = prem_gross_level_pp                                    for prem_form = "single"
```

The zillmerised acquisition charge is capped at `charge_acq_bsum_once × S` and amortised in `acq_spread_years`
equal instalments over the first premium-paying years of the **contract**, not of the projection —
so an in-force point that is past duration 5 sees none of it:

```
zillmer_amount = charge_acq_bsum_once × S
α(k)           = acq_open_amort_pp(k)                   if acq_open_pp_init = A₀ > 0 (task offene Abschlusskosten)
               = zillmer_amount / acq_spread_years     if d(k) < acq_spread_years and premiums are due
               = 0                                  otherwise
α_z(k)         = charge_acq_sp_once × Z(k)              if net_tariff = 0
               = 0                                      if net_tariff = 1
u(k)           = charge_admin_pp_ann × (1 + expense_infl)^k
N(k)           = ( P(k) + Z(k) ) × (1 − β) − α(k) − α_z(k) − u(k) − a_run(k)
```

All four charges are annual and fall once a *Versicherungsjahr*, with the contribution they are
struck on. The fifth term `a_run(k)`, the running acquisition charge of a `direkt` point, is zero on
every other point (see "The sales channel `direkt`" below).

**The net tariff (`net_tariff` = 1).** A *Nettotarif* carries no acquisition cost and no commission,
whatever its sales channel (`is_net_tariff()`, read by `alpha_rate()`, `alpha_zuz_pp()`,
`comm_init_rate()` and `comm_renew()`, never through `model_point()`):

```
zillmer_amount = 0                                   if net_tariff = 1  (no Satz on the Beitragssumme)
α_z(k)         = 0                                   if net_tariff = 1  (no cost on a Zuzahlung)
a_run(k)       = 0                                   if net_tariff = 1  (no laufende Abschlusskosten)
comm_init_rate = 0, comm_renew = 0                   if net_tariff = 1  (no Provision of either kind)
```

The tariff's administrative costs (`charge_admin_prem_inst`, `charge_admin_pp_ann`, the *Stückkosten*) and the
insurer's own expenses (`expense_acq_pp_once`, the maintenance and annuity administration) are unchanged.
On a `net_tariff` = 0 point none of this is changed by the rule, so every shipped point, all of which carry
`net_tariff` = 0, computes as before.

**The sales channel `makler` (task Vertriebsweg makler).** On a point with `sales_channel` = `makler`
that is not a *Nettotarif* (`net_tariff` = 0), the rate `charge_acq_bsum_once` is replaced by the tariff's
own `charge_acq_makler_bsum_once` = 40 ‰ in every cost group, read through `param()` by `alpha_rate()`:

```
zillmer_amount = charge_acq_makler_bsum_once × S     if sales_channel = makler and net_tariff = 0
               = charge_acq_bsum_once × S            otherwise
```

Everything else follows the same rate: the instalments α(k) spread the whole amount over
`acq_spread_years` as before, and the instalments end with the *Beitragsfreistellung* as before. The
*Zuzahlung* charge `charge_acq_sp_once` (α_z) is not changed. The `standard` channel keeps the cost
group's rate; the `direkt` channel has no one-off rate, see the next paragraph.

**The sales channel `direkt` (task Vertriebsweg direkt).** On a point with `sales_channel` = `direkt`
that is not a *Nettotarif* (`net_tariff` = 0), there is no one-off acquisition charge on the
*Beitragssumme*: the rate is 0, so `alpha_rate()` returns 0, the *Zillmerung* is zero and no instalment
α(k) is struck. In its place the contract carries **laufende Abschlusskosten** of
`acq_run_prem_direkt` = 0,0250 (2,5 %) of each laufender Beitrag `P(k)` over the whole premium term,
read through `param()` by `acq_run_pp(k)`:

```
a_run(k) = acq_run_prem_direkt × P(k)     if sales_channel = direkt and net_tariff = 0
         = 0                              otherwise
```

It is struck on the *Beitrag* alone, not on the *Zuzahlung* (which keeps α_z(k)), and it is taken from
the account in the same way as the premium charge β: a term of `prem_to_av_pp(k)` in the same year,
an insurer income and not an expense. It ends with the premium term and with the *Beitragsfreistellung*,
since `P(k)` is zero there. The insurer's own acquisition expense `expense_acq_pp_once` is not changed.
On a *Nettotarif* the rule does not apply, whatever the channel, and the term is zero, as the net tariff
rule above sets it. On `standard` and `makler` points the term is zero and no error is raised.

**Commissions on the sales channel `makler` (task Vertriebsweg makler, Provision).** On the same point
(`sales_channel` = `makler`, `net_tariff` = 0) the two commissions of the tariff are replaced by its own
rows, read through `param()` by `comm_init_rate()` and `comm_renew()`:

```
comm_init_rate  = 0                          on a Nettotarif (net_tariff = 1), whatever the channel
                = comm_acq_bsum_makler      = 40 ‰ of the Beitragssumme   (makler, net_tariff = 0)
                = comm_acq_bsum_once        = 25 ‰                        otherwise
comm_renew      = 0                          on a Nettotarif (net_tariff = 1), whatever the channel
                = comm_renew_makler         = 1,0 % of premiums and Zuzahlungen, from policy year 2
                                              (makler, net_tariff = 0)
                = comm_renew_prem_inst      = 1,5 %                       otherwise
```

On a `direkt` point that is not a *Nettotarif* no commission is paid at all: `comm_init_rate` is 0 and
`comm_renew` is 0 in every year, and the `direkt` channel adds no provision of either kind.

The initial commission is still paid only at inception on new business, the renewal commission from
policy year 2 as before. The Abschlussprovision of 40 ‰ equals the makler's zillmered rate, so on a
makler point the first-year commission and the *Zillmerung* are the same number, as on the standard
point at 25 ‰. The costs of the tariff (`expense_acq_pp_once`, the charges β, γ and the *Stückkosten*) and
the account are not changed by this rule.

**The open acquisition cost (`acq_open_pp_init` above 0, [std], task offene Abschlusskosten).** An
in-force contract may still owe part of its acquisition cost at the valuation date. Where the column
`acq_open_pp_init` = `A₀` is above 0, that amount per policy replaces the instalments the duration would
derive, `zillmer_amount / acq_spread_years` over the first five years of the contract. It is repaid out of
the account in equal monthly parts `A₀ / acq_m_left_init`, the first in month `t_start()`, the last in month
`t_start() + acq_m_left_init − 1`. The rate of a projection year `k` is the sum of the parts whose months fall
into the twelve months `12 k … 12 k + 11`, that is the count of those months times the part:

```
α(k) = A₀ / n × #{ months m of year k : t_start ≤ m ≤ t_start + n − 1 }    if acq_open_pp_init = A₀ > 0
                                                                            (n = acq_m_left_init)
```

The instalment is a term of `prem_to_av_pp(k)` like the derived instalments, an account deduction and an
insurer income, not an expense. It is not capped at the premium, as the derived instalments are not. It
ends in three ways, all through existing rules: at *Rentenbeginn* (`k ≥ k_conv()`), where the rest of the
balance falls away and is not repaid from the annuity; with the *Beitragsfreistellung*, because the
premium-free block `A^f` carries no instalment and a frozen policy leaves the paying ledger; and at the end
of the balance. Nothing not repaid in a year is carried forward. A point that opens *beitragsfrei* has no
instalment at all (`is_prem_paid_up(t_start())`), as before.

Where `acq_open_pp_init` is 0, which is every shipped point, nothing changes. Above 0 with
`acq_m_left_init` = 0 the model raises a `ValueError` that names both columns, whatever the projection year.
The columns are read through `acq_open_pp_init()` and `acq_m_left_init()`, never from the model point inside a
formula. The insurer's own acquisition expense `expense_acq_pp_once`, the commissions and the other charges
are not changed by this rule.

Open point: 40 ‰ lies above the *Höchstzillmersatz* of 25 ‰ of § 4 Abs. 1 DeckRV from 1 January 2015
(`zillmer_cap_bsum`). The Projection does not cap the makler rate at it, because the task sets the rate
at 40 ‰; the statutory reading of the makler rate stays open until it is settled. The same holds for the
commission of 40 ‰.

`N(k)` may be negative in the first years of a heavily zillmerised contract; that is correct and is
the reason a German *Deckungskapital* starts near zero. It is **not** floored, because there is no
*Rückkaufswert* for a floor to protect [R1] [R14].

### The Deckungskapital recursion

**The account is annual and takes `k`**: one contribution, one set of charges and one interest credit
per *Versicherungsjahr*, so it has nothing to say about a month. Per premium-paying policy, in the
*Aufschubphase* (`k < T`):

```
Aᵖ(k, "BEF_PREM") = av_pp(k)
Aᵖ(k, "AFT_PREM") = Aᵖ(k, "BEF_PREM") + N(k)
Aᵖ(k, "AFT_INT")  = Aᵖ(k, "AFT_PREM") × ( 1 + i(k) − γ )
av_pp(k + 1)      = Aᵖ(k, "AFT_INT")
```

The premium-free block is carried at **fund level**, because a policy that froze at duration 5 and one
that froze at duration 15 hold different reserves and only the aggregate is meaningful:

```
Aᶠ(k, "BEF_PREM") = av_pu_at(k, "BEF_PREM")
Aᶠ(k, "AFT_PREM") = Aᶠ(k, "BEF_PREM") − u(k) × lᶠ(12k)
Aᶠ(k, "AFT_INT")  = Aᶠ(k, "AFT_PREM") × ( 1 + i(k) − γ )
Aᶠ(k + 1)         = Aᶠ(k, "AFT_INT") × ( 1 − q(12k) ) + pols_freeze(12k + 11) × Aᵖ(k, "AFT_INT")
```

The freeze and the year's interest credit fall at the same instant — the end of the
*Versicherungsjahr* — which is why the transfer term reads the last month of year `k`.

A premium-free policy keeps paying the *Stückkosten* and the reserve charge and stops paying β and α,
which is the whole economic content of *Beitragsfreistellung*. The fund level closes:

```
A(k, timing) = Aᵖ(k, timing) × lᵖ(12k) + Aᶠ(k, timing)
A(k + 1)     = A(k, "AFT_INT") × ( 1 − q(12k) )
```

and that last line — at the year's **annual** death rate, which is exactly what its twelve monthly
rates compound to — is `check_av_roll_fwd()`. It holds **whether or not** the survivor rider is on,
because the reserve of a policy terminated by death leaves the fund either way: as a claim where an
eligible survivor exists, as a mortality profit where none does. That single identity is the
arithmetic content of *nicht vererblich* [R1].

For `k > T` the *Deckungskapital* is zero: the fund has become an annuity obligation.

### Decrements and the two policy ledgers

The ledgers are **monthly** and the rate they apply is the geometric twelfth. Death first, in every
month; then the *Beitragsfreistellung* on the survivors of the **year's last** month **[std]**,
because § 165 VVG takes effect for the end of the current *Versicherungsperiode* [R14] and § 12
Abs. 1 VVG makes that period the *Versicherungsjahr*:

```
q_mth(t)             = 1 − ( 1 − q(t) )^(1/12)
pols_death_paying(t) = lᵖ(t) × q_mth(t)
pols_death_paidup(t) = lᶠ(t) × q_mth(t)
pols_death(t)        = pols_death_paying(t) + pols_death_paidup(t)
pols_freeze(t)       = lᵖ(t) × ( 1 − q_mth(t) ) × f(t)      if is_anniv(t) and t < 12T, else 0
lᵖ(t + 1)            = lᵖ(t) × ( 1 − q_mth(t) ) − pols_freeze(t)
lᶠ(t + 1)            = lᶠ(t) × ( 1 − q_mth(t) ) + pols_freeze(t)
l(t + 1)             = l(t) × ( 1 − q_mth(t) )
```

Twelve geometric twelfths compound back to the annual rate exactly, so `l(12k)` is the annual-step
model's `l(k)` to the last bit and `lᵖ(12(k+1)) = lᵖ(12k) × (1 − q(12k)) × (1 − f(12k))` still holds
across the year. The arithmetic twelfth `q(t)/12` would not close: it leaves a residue that grows
with the rate and is largest exactly where this product's cash flows are, in the tail of a lifelong
annuity.

The last line is the one to stare at: **`f(t)` does not appear in it**. A *Beitragsfreistellung* is a
transfer between the two ledgers, not an exit [R14], and `check_pols_roll_fwd()` asserts both that
`lᵖ + lᶠ = l` and that `l` decrements on mortality alone. The closure identity is therefore simply

```
Σ_{t=0..12n−1} pols_death(t) + l(12n) = pols_if_init          with l(12n) = 0
```

because the table's rate at `omega_age() − 1 = 120` is 1 for every cohort, passes through
`mort_rate` as 1, and the certainty falls in the terminal year's last month; on the shipped cohorts
`mort_rate` reaches 1 earlier, where 1.15 times the table rate does.

### The conversion at Rentenbeginn

The conversion happens at the **start** of projection year `T` — the end of month `12T − 1` — on the
fund carried out of year `T − 1`, and it is the model's only single-date event:

```
fund_at_conv()          = av_at(T, "BEF_PREM") × ( 1 + σ )          where term_bonus_pp_init = 0
fund_at_conv()          = F + max( σ × F , term_bonus_pp_init × l(12T) )
                          with F = av_at(T, "BEF_PREM"), where term_bonus_pp_init > 0 on a contract before Rentenbeginn
rentenfaktor_applied()  = max( rf_guar_pp , rf_curr(ret_age) ) × rf_option_factor()
rf_option_factor()      = factor("guarantee_period", G) × factor("survivor", s)
ann_conv_pp()           = fund_at_conv() / l(12T) / rf_unit * rentenfaktor_applied() * ann_freq
                          + bonus_annuity_pp_init                        allotted bonus annuity, 0 on the neutral value
ann_pp(T)               = ann_conv_pp()                               on the uses other than teildynamisch
ann_pp(T)               = ann_conv_pp() × (1 + sur_ann_theta × sur_ann_rate)   teildynamisch, the mixed form
ann_mth_pp(t)           = ann_pp(k) / ann_freq                        the instalment actually paid
```

with `rf_unit = 10 000` and `ann_freq = 12`. `ann_pp(T)` is the **cohort-average** annual annuity per
annuitant, which is exact at fund level even though the paying and premium-free cohorts arrive with
different per-policy reserves; it is an annual figure and nobody's payment, because the
*Rentenfaktor* is quoted in euro a **month** and `ann_mth_pp` is what is paid.
The allotted bonus annuity `bonus_annuity_pp_init` (a euro amount a year per policy) is added to the conversion
from the allotment on: it is guaranteed from then on and is itself entitled to surplus. So it sits in the
guaranteed annuity `ann_guar_pp() = ann_conv_pp()`, and it rises with the annuity in the dynamic forms
(`teildynamisch` through `ann_bonus_rate`, `volldynamisch` through `sur_ann_growth`, `konstant` and `fallend`
through the surplus annuity that is a share of `G`). It is paid from *Rentenbeginn* together with the rest of
the annuity, and only on a contract before *Rentenbeginn*: on a point in payment the column is not read, since
its annuity already states the bonus (`annuity_pp_init`). On the neutral value `0.0` nothing changes and no error
is raised.

The stated terminal bonus `term_bonus_pp_init` (a euro amount per policy) is the entitlement to the
*Schlussüberschuss* that the contract has already earned at the valuation date. On a contract before
*Rentenbeginn* with `term_bonus_pp_init > 0`, the terminal bonus at *Rentenbeginn* is at least that
entitlement, even where the rate on the fund gives less. `fund_at_conv()` takes the larger of the rate
term and the stated term, the stated term being multiplied by the in-force count at *Rentenbeginn*, the
count `ann_pp` divides by:

```
F            = av_at(T, "BEF_PREM")
fund_at_conv = F + max( σ × F , term_bonus_pp_init × l(12T) )
```

No posting is made and no other cell changes: the annuity and `check_conversion_resid` read `fund_at_conv()`,
so the conversion identity still holds. On `term_bonus_pp_init = 0` the result is `F × (1 + σ)` as before,
and a point in payment does not read the column.

Participation in the valuation reserves. At the end of the accumulation phase every contract before
Rentenbeginn takes part in the valuation reserves (*Bewertungsreserven*) by half, the statutory half-share
of § 153 VVG. The allotment is a stated share of the fund carried out of the last accumulation year,
`bwr_rate` (1.5 %, a *Setzung* of the owner, decision of 2026-12-08), and it is converted into the annuity
with the fund:

```
share          = bwr_rate x av_at(T, "BEF_PREM")
bwr_at_conv()  = share                                            where sockel_pp_init = 0
bwr_at_conv()  = max( share , sockel_pp_init x l(12T) )           where sockel_pp_init > 0
                                                                  0 where k_conv() < 0
fund_at_conv() = (the terminal bonus rule above, on F) + bwr_at_conv()
```

The model point may state a base amount, `sockel_pp_init` (EUR per policy at the valuation date), which is a
minimum the contract states: where it is above 0 the allotment is at least the base amount times the
in-force count at Rentenbeginn, the count `ann_pp` divides the fund by, and the share is credited against it
through the `max`. The allotment is added on every branch of `fund_at_conv()`. It is not carried forward
through the account and is neither credited with interest nor increased after the allotment: it is a single
amount, converted with the fund. Because `ann_conv_pp` and `check_conversion_resid` both read `fund_at_conv()`,
the conversion identity still holds without any change to the check. A point in payment does not read the
column, and no error is raised.

`check_conversion()` inverts the identity on the guaranteed monthly amount, which includes the bonus, so the
bonus is first taken out of it before it is set against the fund (`bonus_mth`, zero on a point in payment):

```
check_conversion_resid(T) = (payout_guar_pp_mth(t_conv()) - bonus_mth) * pols_payout(t_conv()) * rf_unit
                            / rentenfaktor_applied() - fund_at_conv()
bonus_mth = max(0, bonus_annuity_pp_init) / ann_freq              before Rentenbeginn; 0 on a point in payment
```

The check is zero at every other `k`. For a model point that opens in payment (`T < 0`) the conversion never
occurs inside the projection, `ann_pp(0) = annuity_pp_init`, and the check is vacuously true.

**The conversion basis is not the projection basis, and that is deliberate.** `rf_guar_pp` was
struck at inception on **first-order** mortality with a prudential margin and a conservative interest
basis [R17] [S1]; the projection runs on the **second-order** best estimate. The wedge between them is
the *Risikoüberschuss* of the payout phase, and `ann_bonus_rate` is the mechanism that gives it back
to the annuitant. A model that converted on its own best-estimate mortality would abolish the wedge
and, with it, the whole German payout-phase surplus mechanic (pitfall 11).

**The guaranteed factor at a shifted *Rentenbeginn* (`ret_shift_m`, the *Abruf*).** The core moves the
start of the annuity by `ret_shift_m` months, and a call in the *Abrufphase* can take its place, so
`ret_start_mth()` may differ from the agreed `payout_start_mth()`. The guaranteed factor `R_g` is
promised for the agreed start, and where the start is moved it is converted to the actual one on the
contract's own annuity bases (a life annuity of 1 euro a year with the rhythm, the *Rentengarantiezeit*,
the term and the escalation of the contract, at the *Rechnungszins* of the contract and the annuity table
of the tariff):

    R_g(actual) = rf_guar_pp · ä(agreed) / ä(actual)      ä(s) = annuity_pv(s, "annuity")

An earlier start lowers the guaranteed factor and a later one raises it; the current factor `rf_curr()`
already reads the age at the actual start and is not touched. The conversion applies on a contract
before its *Rentenbeginn* only. It does not apply where `rf_guar_pp` is 0 or less, where the contract is
in payment at the valuation date (the *Rentner* keeps the stated annuity), where the point has no
*Rentenbeginn* on the grid, or where the actual start equals the agreed one or lies before the frame;
the cell then returns the column's value, with no error. On the neutral value `ret_shift_m` 0 with no
call this is every shipped point. The cell is `rf_guar_pp()`, which the core's `rf_guar()` reads;
`rentenfaktor_applied()`, the conversion annuity `ann_pp(k)` and the reserve `res_guar_pp_mth(t)` follow
from it. The conversion check is not changed. Simplest choice taken: the one ratio of present values,
no further adjustment for the options or the surplus.

**The call of the annuity in the call phase (`call_from_m`, `claim_status`, `call_min_age`).** The *Abrufphase*
runs from the valuation date (`claim_status` `call_phase`) or from the policy month `call_from_m` (the agreed
event, where it acts), up to the *Rentenbeginn*. In it the policyholder may call the annuity before the agreed
start. The model's rule is that the call takes place at the first policy anniversary `12k` that lies in the phase
and after the valuation date, not before the anniversary at which the insured reaches the minimum age for the call
and, where `ret_age_earliest` is above 0, not before the anniversary at that age:

    first = duration_m_init + 1                          if claim_status = call_phase
          = max(call_from_m − 1, duration_m_init + 1)    otherwise (event acts)
    call  = 12 ⌈first / 12⌉
    call  = max( call, 12 (call_min_age − issue_age) )
    call  = max( call, 12 (ret_age_earliest − issue_age) )      where ret_age_earliest > 0

`call_min_age` = 62 is a row of `param_tariff_type.csv`, decision of the owner, 2026-12-01. The hook
`payout_call_mth()` returns `call`, and `-1` on a point with no call phase (`call_from_m` 0 and
`claim_status` not `call_phase`), where nothing changes and no error is raised. The core's `ret_start_mth()`
takes the call only where it lies before the agreed (and moved) start; otherwise the agreed start stays. The
call is paid from the capital at that month, without a charge or discount for the early call: the
*Deckungskapital* is valued at the call month, `k_conv()` and `annuity_start_mth()` count the call as the start
of the annuity, and the *Rentengarantiezeit* stays the agreed one. The *Beitragssumme* still counts the years to the
agreed `ret_age`. The guaranteed factor is restated to the call month by `rf_guar_pp()` (see above), and the current
factor `rentenfaktor_curr()` reads the attained age at the call, which the minimum age keeps within the
table of ages 60 to 75. The premium, the *Zuzahlung* and the account stop at the call month, because
`in_deferment()` reads the phase of the month.

**Setzung [std]:** the call is taken at the first anniversary in the phase, not before the minimum age of 62 years and
not before `ret_age_earliest` where that is stated; no charge or discount for an early call is applied.

**An agreed extension of the deferment (`extend_m`, `extend_term_m`).** From the policy month `extend_m`
(counted from 1, 0 = never) the *Rentenbeginn* is moved `extend_term_m` months later, provided the
extension acts (set, and not past) and its month lies before the agreed start, `extend_m − 1 <
12 (ret_age − issue_age)`. The hook reads

```
payout_start_mth() = 12 · (ret_age − issue_age) + deferment_extension_m(12 · (ret_age − issue_age))
```

with `deferment_extension_m(start)` the core's rule: `extend_term_m`, or 0 where `extend_term_m` or
`extend_m` is 0, the extension is past, or its month is not before `start`. Where `ret_age` is 0 the
hook is −1, as the core has it. The later start is read by `ret_start_mth()`, `k_conv()`, `t_conv()`,
the phase `claim_status_mth()` and the *Rentenfaktor*, which is struck at the age
`issue_age + annuity_start_mth() // 12`, so the annuity converts at the factor of the later age. The
phase `in_deferment()` runs to the new start, so the *laufende Beitrag* (`prem_due()`) and the
*Zuzahlung* (`zuz_pp()`) is paid up to it, and the fund, the Stückkosten and the charges run that much
longer. The *Beitragssumme* still counts the years to the agreed `ret_age`. Model point 21 carries a 60-month extension, so its
*Rentenbeginn* moves from the agreed age by five years; the *Rentenfaktor* table reaches age 75 and
the core's `ret_start_mth()` raises its `ValueError` beyond `ret_age_latest` where that is set. Where
`extend_term_m` or `extend_m` is 0, or the extension is past or not before the agreed start,
`deferment_extension_m()` is 0 and nothing changes, with no error.

**An agreed transfer in of capital (`transfer_in_m`, `transfer_in_amount`).** Capital from another
certified *Basisrentenvertrag* of the same person enters the contract as one payment in the policy month
`transfer_in_m` (counted from 1, 0 = never) of the amount `transfer_in_amount` (neutral `0.0`). It is not a
premium: it carries no premium charge, no *Abschlusskosten*, no commission and no *Zillmerung*, and it moves
neither `premiums` nor `prem_pp`. It is the rule on the product's `account_move_columns()`, an entry of the
core's form (`docs/core.md`, "The account movements and the further exits", rule 7):

```
(name, amount, account, timing, column, moves_guarantee) = ("transfer_in", transfer_in_pp, "av", "start", "transfer_in", False)
```

The entry is added behind the core's pot and subsidy entries only where `event_acts(transfer_in_m())` holds
and `transfer_in_amount() > 0.0`. The year it is booked in is

```
transfer_in_year() = (event_t(transfer_in_m()) − account_move_origin_mth() + 11) // 12    if event_acts(transfer_in_m())
                   = −1                                                                   otherwise
```

that is the projection year beginning in the event's month, or the next one where the event falls later in
its year, the origin being 0 on this product. `transfer_in_pp(k)` is `transfer_in_amount()` where
`k = transfer_in_year()` and 0.0 in every other year. The amount is credited with the year's rate in both
stocks, the premium-paying one per policy in `av_pp_at(k, "AFT_PREM")` and the premium-free block at fund
level in `av_pu_at(k, "AFT_PREM")`, times `pols_paidup(12 k)` there, so it enters the *Deckungskapital* at
the start of its year and bears the interest of that year, and through the fund it enters the annuity struck
at `k_conv()`. The core pays it into the column `transfer_in` in the first month of its year, on
`pols_if(12 k)`, and `net_cf` takes it. No charge is taken on the amount; the charges of the fund act on the
account as they do on any balance. `check_av_roll_fwd_resid`, `check_net_cf_resid` and
`check_no_capital_resid` read the sums of the core and no check is changed. On the neutral values, where
`transfer_in_m` is 0 or `transfer_in_amount` is 0.0, and where the event is past (`event_is_past`), the list
is the core's and nothing changes, with no error. From *Rentenbeginn*, `accounts_open(k)` is false: a transfer whose
booking year is the conversion year `k_conv()` or later is booked nowhere, and no error is raised. Whether the transfer is tax-free is
not asserted here: the conditions of the transfer are the open point of the product's gap 13.

**An agreed Zuzahlung (`topup_m`, `topup_amount`).** A *Zuzahlung* agreed as one payment in the policy month
`topup_m` (counted from 1, 0 = never) of the amount `topup_amount` (neutral `0.0`) is paid into the
*Deckungskapital* beside the annual *Zuzahlung* `zuz_pp(k)` of the take-up, and in every contribution state: it
is no premium of the year and carries no *Ratenzahlungszuschlag*. It is two entries of the product's
`account_move_columns()`, behind the pot, subsidy and transfer-in entries, only where `event_acts(topup_m())`
holds and `topup_amount() > 0.0`:

```
("topup",      topup_pp,      "av", "start", "premiums", False)
("topup_cost", topup_cost_pp, "av", "start", "",         False)
```

The year it is booked in is

```
topup_year() = (event_t(topup_m()) − account_move_origin_mth() + 11) // 12    if event_acts(topup_m())
             = −1                                                              otherwise
```

the year that begins in the event's month, or the next where the event falls later in its year, the origin being 0
on this product. `topup_pp(k)` is `topup_amount()` where `k = topup_year()` and 0.0 in every other year.
`topup_cost_pp(k)` is the acquisition charge on it, `−charge_acq_sp_once × topup_pp(k)`, 0.0 on a *Nettotarif*
(`is_net_tariff()`): the same single charge as the *Zuzahlung* of `alpha_zuz_pp`, taken from the account at the
`start` of the year and paid to no column. The amount is credited with the year's rate in both stocks, the
premium-paying one in `av_pp_at(k, "AFT_PREM")` and the premium-free block in `av_pu_at(k, "AFT_PREM")`, so it
enters the *Deckungskapital* at the start of its year and bears that year's interest; the charge is deducted
there the same way. The core pays the amount into the column `premiums` in the first month of its year, on
`pols_if(12 k)`, so `premiums(t)`, the *Bestandsprovision* `comm_renew(t)` read from it, and `net_cf` take it;
the column `premiums_topup` stays 0. The amount is not part of `zuz_pp(k)`, `alpha_zuz_pp(k)` or the
*Beitragssumme*. `check_av_roll_fwd_resid`, `check_net_cf_resid` and
`check_no_capital_resid` read the sums of the core and no check is changed. On the neutral values, and where the
event is past (`event_is_past`), the list is the core's and nothing changes, with no error. From *Rentenbeginn*,
`accounts_open(k)` is false: a *Zuzahlung* whose booking year is `k_conv()` or later is booked nowhere, and no
error is raised. The *Zuzahlung* does not raise the benefit through `topup_effect`, which is not read.

**An agreed transfer out of the contract (`transfer_out_m`, `transfer_allowed`).** The contract may be
transferred out to another certified *Basisrentenvertrag* of the same person in the policy month
`transfer_out_m` (counted from 1, 0 = never), where the column `transfer_allowed` is 1 (neutral `1`). Where
it is 0 the transfer does not take place, with no error. The transfer is the only exit beside death: the whole
*Deckungskapital* leaves the contract and nothing of it stays in force. It is the rule on the product's
`exit_other_columns()`, the core's form of a further exit (`docs/core.md`, "The account movements and the further
exits", rule 7):

```
(name, rate, payment, column) = ("transfer_out", transfer_out_rate, transfer_out_pp, "transfer_out")
```

The entry is present only where `transfer_allowed() == 1` and `event_acts(transfer_out_m())` hold; otherwise the list is
the core's, empty, and no cell adds a term.

`transfer_out_rate(t)` is 1.0 in the month `event_t(transfer_out_m())`, where `in_deferment(t)` holds, and 0.0 in
every other month. The exit takes the survivors of both ledgers at the end of that month, after its deaths, through
`pols_exit_paying(t)` and `pols_exit_paidup(t)`. Both ledgers are zero from the following month, and no
*Beitragsfreistellung* is taken in that month, since the freeze acts on the survivors of the exit. The count
recursion, the account and the checks of the core and the product read the exit as they read any further exit; no check
is changed.

`transfer_out_pp(t)` in that month is the year's closing *Deckungskapital* per policy in force at the start of
the year:

```
transfer_out_pp(t) = av_at(k, "AFT_INT") / pols_if(12 k),   k = proj_year(t)    if transfer_out_rate(t) = 1 and pols_if(12 k) > 0
                   = 0                                                          otherwise
```

Both blocks leave at this balance, with no deduction and no surrender value, since none exists on this product. The core
pays the amount per exit into the column `transfer_out` (an outgo), so `net_cf` and the frame's `transfer_out` take
it. The payment is made on the survivors of the month, the count `pols_exit_other(t)`, so a policy that died earlier in
the year carries no payment. The year's balance leaves the fund in `check_av_roll_fwd_resid` through
`exit_other_surv_y(k)`, which is zero in the transfer year, and so `av_at(k + 1, "BEF_PREM")` is zero afterwards.

From *Rentenbeginn* there is no transfer: `in_deferment` is false and the rate is 0.0. A transfer whose event is past
(`event_is_past`), or where `transfer_out_m` is 0 or `transfer_allowed` is 0, changes nothing and raises no error. The
tax conditions of the transfer are not asserted here; they remain the open point of the product's gap 13.

### The annuity in payment, and the Rentengarantiezeit ledger

```
ann_pp(k)     = annuity_pp_init                             if k = 0 and T < 0
              = ann_conv_pp() × (1 + sur_ann_theta × sur_ann_rate)
                                                            if k = T >= 0 (incl. the allotted bonus annuity)
              = ann_pp(k − 1) × ( 1 + b(k − 1) )        if k > max(0, T)
              = 0                                       otherwise
ann_mth_pp(t) = ann_pp(proj_year(t)) / ann_freq         for t ≥ max(0, 12T), else 0
```

The rule above is the use `teildynamisch` of `surplus_use_payout`, the neutral value, and it is a **mixed form**.
In the year of the conversion part of the expected future surpluses is paid at once as a non-guaranteed extra
annuity: the item `sur_ann_theta` (`0.5`, a Setzung, decision of the owner, 2026-12-08) times `sur_ann_rate`
(`0.12`) of the guaranteed annuity, so the surplus part is `sur_ann_theta × sur_ann_rate × G`, 6 % of `G` on the
Setzungen, paid from *Rentenbeginn* on. The rest of the expected surplus finances the yearly rise of the
whole annuity by `b(k)` from the year after the conversion, and that rise lifts the extra annuity too. On a
contract in payment at the valuation date (`T < 0`) the first line is `annuity_pp_init`, the stated annuity, and
the rise by `b(k)` follows as before. On `volldynamisch`
there is no extra annuity at *Rentenbeginn* and the whole annuity rises by the item `sur_ann_growth`
(`0.015`, a Setzung, decision of the owner, 2026-12-08) a year. The guaranteed annuity is
`ann_guar_pp() = ann_conv_pp()`, the annuity the conversion strikes (0.0 outside the frame or with nobody
left to convert), and the *Überschussrente* of the year is `ann_sur_pp(k)`:

```
ann_sur_pp(k) = ann_pp(k) − ann_guar_pp()                              teildynamisch
              = (G + u0) × (1 + sur_ann_growth)^j − G                  volldynamisch
              = sur_ann_rate × G                                       konstant, contract before Rentenbeginn
              = u0                                                     konstant, point in payment
              = F × (1 − sur_ann_fall_decay)^j                         fallend, F = sur_ann_fall_rate × G before Rentenbeginn
              = u0 × (1 − sur_ann_fall_decay)^j                        fallend, point in payment
              = 0                                                      k < max(0, T) or k ≥ proj_len_y()
ann_pp(k)     = ann_conv_pp() + ann_sur_pp(k)   if k = T ≥ 0,    G + ann_sur_pp(k)   if k > max(0, T)
```

with `G = ann_guar_pp()`, `j = k − max(0, T)` and `u0 = annuity_sur_pp_init()` on a point in payment, else 0.
The bonus annuity of the model point is in `G` from its allotment on, so `ann_sur_pp(k)` is measured against the
guaranteed annuity including the bonus and the bonus is itself entitled to the surplus of the chosen use. On the
neutral value of `bonus_annuity_pp_init` every line above is unchanged.
The rule for `konstant` in words: the expected future surpluses are converted at once into a
non-guaranteed extra annuity, paid in the same amount every year from *Rentenbeginn* on, so the
annuity is `G × (1 + sur_ann_rate)` from the start and nothing grows. `sur_ann_rate` is `0.12`, a
Setzung, decision of the owner, 2026-12-08, read from `param_tariff_type.csv`. A point in payment
keeps its stated *Überschussrente* `u0` in every year. The rule for `fallend` in words: the surplus
annuity is a falling one, not a level one. It starts at `sur_ann_fall_rate` (`0.18`, a Setzung, decision
of the owner, 2026-12-08) of the guaranteed annuity before *Rentenbeginn*, or at the stated `u0` on a
point in payment, and falls by the share `sur_ann_fall_decay` (`0.04`, same provenance) of the year
before, so it is `F × (1 − sur_ann_fall_decay)^j` with `j` the years since *Rentenbeginn*, counted from
the valuation date on a point in payment. The guaranteed annuity `G` stays level, so the whole annuity
`G + ann_sur_pp(k)` can fall. `payout_sur_pp_mth(t)` is `ann_sur_pp(proj_year(t)) / ann_freq` on every
use except `teildynamisch`. Any unknown use still raises
`ValueError("surplus_use_payout … is not built in the Basisrente")`. `check_annuity_roll_fwd_resid(k)` checks
the fortschreibung only on `teildynamisch`; on every other use it checks `|ann_pp(k) − G − ann_sur_pp(k)|` from
`k = max(0, T)`, except in the year of the valuation date of a point in payment. Simplest choice taken: the
growth rate is one item for every point and does not vary by year or scenario.

The annuity is struck once and uplifted once a year, so the twelve instalments of a payout year are
equal and the thirteenth is `(1 + b)` times the twelfth; `check_annuity_roll_fwd()` asserts both the
compounding and `12 × ann_mth_pp(t) = ann_pp(k)` across each year's months.

The *Rentengarantiezeit* runs `G` years from *Rentenbeginn*, so every continuation ends on the same
date — on this grid the ``12G``-th **instalment**, `gtd_end_t() = max(0, 12T) + 12G − 1` — which
makes the ledger a one-line monthly recursion:

```
g(t + 1) = 0                                            if t + 1 > gtd_end_t()
         = g(t) + pols_death(t) × π                     if t ≥ max(0, 12T) and G > 0
         = 0                                            otherwise
```

A continuation therefore begins in the month after the death that triggered it rather than in the
following year, which is the one place the finer grid puts money **on** the liability.

`π` is what makes this a Schicht-1 guarantee rather than a Schicht-3 one: the instalments continue
**only to an eligible survivor** [R1], and where none exists the payments simply cease. They are also
**never commutable** — `g(t)` is a stream, never a discounted lump sum (pitfall 14).

### Benefits and cash flows

Every line here is **monthly**; the per-policy amounts they read are annual, `k = proj_year(t)`.

```
db_pp(k)             = Aᵖ(k, "AFT_INT")                            per dying paying policy
db_pu_pp(k)          = Aᶠ(k, "AFT_INT") / lᶠ(12k)                  per dying premium-free policy
claims(t, "DEATH")   = 1{s > 0} × 1{t < 12T} × π
                       × [ db_pp(k) × pols_death_paying(t) + db_pu_pp(k) × pols_death_paidup(t) ]
claims(t, "ANNUITY") = ann_mth_pp(t) × l(t)                        for t ≥ max(0, 12T), else 0
claims(t, "SURVIVOR")= ann_mth_pp(t) × g(t)                        the Rentengarantiezeit stream
expenses(t)          = expense_acq_pp_once × pols_if_init × 1{t = 0 and duration_init = 0} × stamm_factor
                       + expense_admin_pp_ann × stamm_factor / 12 × (1 + expense_infl)^k × l(t)     for t < 12T
                       + expense_annuity_pp_ann × stamm_factor / 12 × (1 + expense_infl)^k × ( l(t) + g(t) )  for t ≥ 12T
                         stamm_factor = 1 where slice_kind = stamm, else 0 (the contract's fixed costs, once per contract)
commissions(t)       = comm_init_rate × S × pols_if_init × 1{t = 0 and duration_init = 0}
                       + comm_renew_rate × premiums(t)                             for d(t) ≥ 1
                         comm_init_rate = comm_acq_bsum_makler (else comm_acq_bsum_once)
                         comm_renew_rate = comm_renew_makler (else comm_renew_prem_inst)
                         the makler rates on a sales_channel = makler point, net_tariff = 0;
                         both rates 0 on a sales_channel = direkt point, net_tariff = 0,
                         and both 0 on every point with net_tariff = 1
net_cf(t)            = premiums(t)
                       − claims(t, "DEATH") − claims(t, "ANNUITY") − claims(t, "SURVIVOR")
                       − expenses(t) − commissions(t)
liability_cf(t)      = − net_cf(t)
```

The **amount** released by a death is the annual `db_pp(k)`, struck at the end of the
*Versicherungsjahr* where the account is struck, so the month decides when the reserve is released
and not how much, and the year's total is the annual-step model's to the last bit. The expense
inflation factor steps on the anniversary, so the twelve months of a year carry the same monthly
amount and a policy that dies in the third month bears three twelfths of it. The renewal commission
is a percentage of a contribution and so falls in the month the contribution does; `d(t) ≥ 1`
excludes the premium of the first policy year, on which the initial commission is paid, and admits
every later one. On a new-business point that is the premium at `t = 0` alone and the commission falls
at `t = 12, 24, …`, the annual-step model's rule unchanged; an in-force point is past its first policy
year and pays it on its premium at `t = 0` too (decision of 2026-11-11: the earlier `t ≥ 1` read the
first projected premium as the first policy year's, which holds for new business only, and left model
point 6 without its *Bestandsprovision* of 79,39 € in its policy year 18).

**The fixed costs of the contract fall once per contract.** The acquisition expense
`expense_acq_pp_once` and the two per-policy maintenance expenses `expense_admin_pp_ann` and
`expense_annuity_pp_ann` are costs the insurer has per contract and not per euro of contribution or
benefit. Each is multiplied by `stamm_factor()`, which is 1.0 where `is_stamm_slice()` holds, that is
where `slice_kind` = `stamm`, and 0.0 on every other slice (a *Dynamik* increase, a *Zuzahlung*, a
*Nachversicherung* or another slice). A further slice of the contract therefore carries none of these
expenses; the Stammscheibe carries them once for the whole contract. The *Stückkosten* `unit_cost_pp(k)`
are an account deduction charged on each slice's own policies and are **not** multiplied by the
factor, so every slice keeps them. On a `stamm` point the factor is 1.0 and nothing changes, and no
error is raised on any slice. The rule follows `docs/core.md`, "The contract and its slices", rule 2.
The shipped schema point 16, the slice 2 `dynamik` of contract `DE-BAS-0002`, therefore shows no
acquisition or maintenance expense of its own and its result moves accordingly.

**The death benefit is booked as a single amount and is not a lump sum to a beneficiary.** [R1]
requires everything paid to a survivor to be paid **as an annuity**; what the model books at the
moment of death is the *Deckungskapital* leaving this contract as the **single premium of a survivor's
annuity**, which is itself a new liability — an immediate annuity, delib product 7 — that this model
does not project. That is stated here rather than left to be inferred, because a reader who takes
`claims_death` for a payable lump sum has misread the product (pitfall 10).

Where the rider is on, the survivor's annuity fraction `s` reduces the *Rentenfaktor* through
`rf_option_factor()` rather than scaling the death benefit: the cover is paid for out of the annuity,
which is how a German tariff prices it.

### The published frame

`result_cf()` returns a `DataFrame` indexed by the projection **month** `t`
(`df.index.name == "t"`), contiguous from `t = 0` to `proj_len() − 1`, with these columns **in this
order**:

| # | Column | Content |
|---|---|---|
| 1 | `pols_if` | policies in force at the start of the month — the weight on this row |
| 2 | `pols_paying` | the premium-paying subset; the weight on the premium column |
| 3 | `premiums` | *laufende Beiträge* and *Zuzahlungen*, the money collected, in the first month of a projection year and no other |
| 4 | `claims_death` | death benefits in the *Aufschubphase*; **structurally 0** where `survivor_share = 0` |
| 5 | `claims_annuity` | monthly annuity instalments in the *Rentenphase* |
| 6 | `claims_survivor` | *Rentengarantiezeit* continuations; **structurally 0** where `guarantee_period_y = 0` |
| 7 | `expenses` | acquisition, and a twelfth of the annual maintenance or annuity administration |
| 8 | `commissions` | *Abschluss-* and *Bestandsprovision* |
| 9 | `net_cf` | income-positive |
| 10 | `liability_cf` | `−net_cf`, the orientation these notes print |

Column 3 enters `net_cf` positively and 4 to 8 negatively; columns 1 and 2 are counts,
published because a reader cannot follow the projection without them, and named in
`check_net_cf()`'s docstring as excluded from the identity. The *Zuzahlung* has no column of its
own: it is the cell `zuz_pp(k)`, a distinct premium form on a distinct charge basis.

**The result columns of the schema build.** Behind the columns above, `result_cf()` carries eight further columns, in this order: `res_tariff`, `zzr`, `claims_rider`, `claims_commutation`, `transfer_in`, `transfer_out`, `fees_event` and `premiums_topup`. They are the result columns the schema of the result tables gives this product class (`docs/vorbau.md`), and **every one is zero in every month** but `transfer_in`, which carries the transfer in of "An agreed transfer in of capital" in its month of booking, and the rest of which no formula computes yet. `transfer_in` enters `net_cf` and `check_net_cf_resid` as a payment of the account; none of the others enters `claims`, `net_cf`, `liability_cf` or a `check_*` identity, and a sum over the frame's months adds zero for each. `res_tariff`, `zzr`, `claims_rider`, `claims_commutation`, `transfer_in`, `transfer_out` and `fees_event` are cells of the core, which holds the result quantities several product classes carry (`docs/core.md`, "The outputs and checks"); `premiums_topup` is a cell of this tariff alone, and the schema gives its name only; the description below is set right against the catalogue of the class the schema cites (`docs/vorbau.md`, "What stays open"). `res_tariff` and `zzr` are balances or counts and not flows; how an annual view takes them is settled by the commit that first computes one. Two of the columns meet a statement of these notes: the *Zuzahlung* has no column of its own in the table above and is collected in `premiums`, and the *Deckungskapital* is kept out of this frame, as the next paragraph says; `premiums_topup` and `res_tariff` are the schema's columns for the two and hold neither while they are zero. The columns the frame had before keep their names and their order.

| Column | The quantity it is to hold; zero until a formula computes it |
|---|---|
| `res_tariff` | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | The *Zinszusatzreserve* at month t |
| `claims_rider` | The benefits of the riders (*Zusatzbausteine*) in month t |
| `claims_commutation` | The commutations (*Abfindung*) of month t, of a small annuity or after a death |
| `transfer_in` | The capital received in month t from another provider (*Anbieterwechsel*) or by a *Versorgungsausgleich* |
| `transfer_out` | The capital paid out in month t by a transfer to another provider or by a *Versorgungsausgleich* |
| `fees_event` | The fees charged per event in month t |
| `premiums_topup` | The *Zuzahlungen* collected in month t, apart from the *laufende Beiträge* |

**The *Deckungskapital* is not a column of this frame.** It is a balance on the annual clock — one
contribution, one set of charges and one interest credit per *Versicherungsjahr* — so it lives in
`result_pols()`, the annual state, beside the two ledgers, the rates and the per-policy amounts that
move with it. Putting a balance in a monthly cash flow statement invites exactly the summation that
is a category error.

Two further frames travel with it. `result_cf_annual()` sums the cash flow columns over the twelve
months of each projection year and takes the two counts at the year's start, which is the view these
notes print and the one directly comparable to the annual-step model — its `t` is this model's `k`.
`result_pols()` is the annual state: the ledgers, `mort_rate` beside `mort_rate_mth`, `bf_rate`,
`cred_rate`, the per-policy contribution and charges, both account balances, and `ann_pp` beside the
`ann_mth_pp` it is paid in. Neither is a second projection: both are regroupings of cells the monthly
frame has already evaluated.

### The published checks

**The residual's argument follows its cells' clock.** Three of the six are statements about payments
and take a **month**; three are statements about the *Deckungskapital*, the conversion and the
*Überschussrente*, which move once a *Versicherungsjahr*, and take a projection **year**. Calling one
with the other's index is a category error rather than a rounding question.

| Check | Clock | The identity it closes |
|---|---|---|
| `check_net_cf()` | month | `net_cf(t) = premiums − claims_death − claims_annuity − claims_survivor − expenses − commissions` at every `t`. **delib ruling 1**, mandatory on every model in the library |
| `check_pols_roll_fwd()` | month | `pols_paying(t) + pols_paidup(t) = pols_if(t)`, and `pols_if(t+1) = pols_if(t) × (1 − mort_rate_mth(t))` — the **monthly** rate, and the *Beitragsfreistellung* rate does **not** appear |
| `check_no_capital()` | month | The *nicht kapitalisierbar* invariant: no payment to the policyholder at any `t` other than a monthly annuity instalment or a permitted survivor benefit; `claims_death = 0` wherever the rider is off and wherever `t ≥ t_conv()` |
| `check_av_roll_fwd()` | year | `av_at(k+1) = av_at(k, "AFT_INT") × (1 − mort_rate(12k))` for `k < k_conv()`; `av_at(k_conv(), "AFT_INT") = 0`, the conversion having emptied the account; and `av(k) = 0` for every `k > k_conv()`. **`av(k_conv())` is not zero** — it is the pre-conversion fund the annuity is struck on, and it is what `result_pols()` publishes in the conversion year |
| `check_conversion()` | year | The whole fund converts exactly once, at `k_conv()`, at `rentenfaktor_applied()`; residual zero at every other `k` |
| `check_annuity_roll_fwd()` | year | `ann_pp(k) = ann_pp(k−1) × (1 + ann_bonus_rate(k−1))` for `k > k_conv()`; `12 × ann_mth_pp(t) = ann_pp(k)` across the year's months, so the uplift steps on the anniversary and nowhere else; and `pols_gtd(t) = 0` for `t > gtd_end_t()` |

Each returns a `bool` over the whole projection and has a per-period residual companion
`check_*_resid`, compared against `roll_fwd_tol()` = 1e-8, `check_tol` of the core file `param_core.csv`.

---

## Processing order

The order is stated per *Versicherungsjahr*, because that is the order the **contract** happens in;
the months sit inside it. For `k = 0 … n − 1`, and within each year for `t = 12k … 12k + 11`, in
exactly this order:

1. **Open the year.** Compute `age_y(k)`, `duration_y(k)`, `calendar_year_y(k)`; determine the phase from
   `k < k_conv()` (*Aufschubphase*) or `k ≥ k_conv()` (*Rentenphase*); take the year's annual rates —
   `mort_rate`, `bf_rate`, `cred_rate` — and the monthly death rate `mort_rate_mth` from the first.
2. **Open the ledgers.** `pols_paying(12k)` and `pols_paidup(12k)` from the previous month's
   recursion; `pols_if(12k)` is their sum. Open the accounts at `"BEF_PREM"`:
   `av_pp_at(k, "BEF_PREM")` per paying policy and `av_pu_at(k, "BEF_PREM")` at fund level;
   `av_at(k, "BEF_PREM")` is the total.
3. **If `k = k_conv()`, convert.** Add the *Schlussüberschussanteil* to the fund carried out of year
   `k − 1`, strike `rentenfaktor_applied()`, set `ann_pp(k)` and with it the instalment
   `ann_mth_pp = ann_pp(k) / 12`, and **zero the account** — from here on there is no
   *Deckungskapital* in this model. There is no lump sum, no election and no notice period [R1].
4. ***Aufschubphase*, first month of the year — take the contribution, in advance.** `prem_pp(k)` with
   its *Ratenzahlungszuschlag* and `zuz_pp(k)` with its take-up, weighted by `pols_paying(12k)`. A
   fractionated mode changes the amount, not the month.
5. ***Aufschubphase* — strike the charges and credit the account.** β on premium and *Zuzahlung*, the
   *Zillmerung* instalment α, the *Zuzahlung* acquisition charge α_z, the *Stückkosten* u; the residue
   `prem_to_av_pp(k)` goes to `av_pp_at(k, "AFT_PREM")`. The premium-free block pays only u. All four
   are annual and fall here.
6. **Each month — charge the insurer's own expenses and commission.** Acquisition expense and initial
   commission at inception; a twelfth of the annual maintenance expense per in-force policy, or of the
   annuity administration per annuitant and per guarantee continuation in the payout phase; renewal
   commission in the month the contribution falls.
7. ***Rentenphase*, each month — pay the instalment.** `ann_mth_pp(t)` in advance on `pols_if(t)`,
   plus the *Rentengarantiezeit* stream on `pols_gtd(t)`.
8. **Each month — death.** `pols_death_paying(t)` and `pols_death_paidup(t)` at `mort_rate_mth(t)` on
   the counts opening that month. Where the survivor rider is on and `t < t_conv()`, book
   `claims(t, "DEATH")` as `elig_surv_prob ×` the released reserve — the **annual** `db_pp(k)`, struck
   at the end of the *Versicherungsjahr*; where it is off, the whole released reserve is a mortality
   profit and **nothing is paid**. Roll the two ledgers and, inside the guarantee window, `pols_gtd`.
9. **End of year — credit interest** (*Aufschubphase* only). `cred_rate(k) = max(rechnungszins,
   decl_rate(k))`, applied net of γ in one step to both blocks, giving `"AFT_INT"`. A policy that died
   during the year has been credited the whole of it, which is the annual-step convention preserved.
10. **End of year — *Beitragsfreistellung*.** `pols_freeze(12k + 11)` on the survivors of the last
    month's death decrement, carrying `av_pp_at(k, "AFT_INT")` per policy from the paying block into
    the premium-free block. § 165 VVG takes effect for the end of the current *Versicherungsperiode*
    [R14], so this falls here and in no other month. Zero in the *Rentenphase* and zero on a
    single-premium contract.
11. **Roll forward.** The two account blocks and, in the payout phase, the annuity:
    `ann_pp(k+1) = ann_pp(k) × (1 + ann_bonus_rate(k))`, so the next year's twelve instalments are
    each `(1 + b)` times this year's.
12. **Assemble.** `net_cf(t)` from the published parts, in every month; `liability_cf(t) = −net_cf(t)`.

At `t = 12n − 1` at the latest the last survivor dies — `mort_rate` is 1 in the terminal year and
the certainty falls in its last month — `pols_if(12n) = 0`, and there is no tail state, no maturity
payment and nothing left to pay. On the shipped cohorts it happens earlier, in the anniversary month
of the year in which 1.15 times the table rate reaches 1.

---

## Known modeling pitfalls

These are the specific ways an implementation of *this* product looks right and is wrong; each becomes
a test.

1. **Carrying a surrender value across from the endowment or Schicht-3 chassis.** There is none, at
   any duration [R1] [R14] [REG-R28] [REG-R39]. Assert that `result_cf()` has no `claims_lapse`
   column, that no `cv_pp`, `surr_value_pp`, `loan_pp` or `lapse_rate` cells exists, and that
   `check_no_capital()` is `True` on every model point. The mirror error is subtler: computing a
   *Rückkaufswert* internally "for reference" and then floor**ing** the *Deckungskapital* at it, which
   changes the account in the early years even though nothing is ever paid.
2. **Treating *Beitragsfreistellung* as a lapse.** It removes the premium, not the policy [R14].
   Assert `pols_if(t+1) = pols_if(t) × (1 − mort_rate_mth(t))` **exactly**, with `bf_rate` absent
   from the identity, and that a model point run with `bf_rate ≡ 0` has the same `pols_if` series as
   the base run while its `premiums` series is strictly larger from `t = 12`. The freeze itself is
   annual and falls in the year's last month, § 165 VVG taking effect for the end of the current
   *Versicherungsperiode*, so `pols_freeze(t) = 0` wherever `not is_anniv(t)`.
3. **Averaging the paying and premium-free account values into one per-policy figure.** They diverge
   from the first freeze, because one keeps receiving `prem_to_av_pp` and the other does not. Assert
   `av_pp(k) > av_pu_at(k, "BEF_PREM") / pols_paidup(12k)` for every `k` after the first freeze on
   the anchor, and that `check_av_roll_fwd()` fails if the two blocks are collapsed.
4. **Double-counting a charge as an expense.** β, γ, the *Stückkosten* and the *Zillmerung*
   amortisation are **account deductions**, i.e. insurer income; the insurer's outgo is the acquisition
   expense, the commission, the maintenance expense and the annuity administration. Assert that
   `expenses(t)` is invariant to `charge_admin_prem_inst`, `charge_admin_av_ann` and `charge_acq_bsum_once`, and that changing `charge_admin_av_ann`
   moves `net_cf` **only** through the annuity that the smaller fund buys at *Rentenbeginn*.
5. **Charging the whole *Zillmerung* in year one.** It is spread over `acq_spread_years = 5` premium-paying
   years **[std]** and capped at 25 ‰ of the *Beitragssumme* [R16] [REG-R16]. Assert
   `alpha_amort_pp(k)` is equal for `k = 0 … 4` and zero from `k = 5`, that
   `Σ_k alpha_amort_pp(k) = charge_acq_bsum_once × beitragssumme()` to 1e-9, and that an in-force point past
   duration 5 (model point 6) sees `alpha_amort_pp(k) = 0` in every year.
6. **Stacking the declared rate on top of the guarantee.** A German *laufende Verzinsung* is the
   **total** credited rate, so `cred_rate(k) = max(rechnungszins, decl_rate(k))`, not `rechnungszins +
   decl_rate(k)` [R15] [R16]. Assert that on model point 8 (`rechnungszins = 2,75 %`, above the whole
   declared path) `cred_rate(k) = rechnungszins` in every year, while on the anchor it equals
   `decl_rate(k)`.
7. **Letting premiums or *Zuzahlungen* run past *Rentenbeginn*, or the *Dynamik* run off the policy
   duration.** Assert `prem_pp(k) = 0` and `zuz_pp(k) = 0` for every `k ≥ k_conv()`, that
   `zuz_pp(k) = 0` once `duration_y(k) ≥ zuzahlung_end_dur`, and that on an in-force point the
   *Beitragsdynamik* is keyed to `duration_y(k)` and not to `k` — model point 6, at
   `duration_init = 18`, must open at `prem_gross_level_pp × 1.02^18`, not at `prem_gross_level_pp`. On the monthly
   frame the same rule says `premiums(t) = 0` for every `t ≥ t_conv()` and in eleven months of twelve
   before it.
8. **Applying the *Ratenzahlungszuschlag* twice, or to the wrong thing.** It multiplies the *laufender
   Beitrag* only. Assert `prem_pp(k) / (prem_gross_level_pp × (1+δ)^d(k)) = φ` exactly in every year, that
   `zuz_pp(k)` is invariant to `prem_freq`, and that a single-premium point carries `φ = 1`. **The
   monthly grid does not change this**: φ prices a fractionated mode by loading the amount, so
   `prem_due(t)` still puts the whole year's contribution in the first month of the year, and a model
   that both split the cash into instalments *and* kept φ would charge for the deferral twice.
9. **Paying a death benefit with the rider off.** Death before *Rentenbeginn* pays **nothing** in the
   base design; the reserve is released as a mortality profit [R1] [REG-R39]. Assert
   `claims_death(t) == 0.0` at every `t` on every model point with `survivor_share == 0`, including
   the anchor, and that `check_av_roll_fwd()` still closes in every year — the released reserve leaves the fund
   whether or not anything is paid.
10. **Paying the death benefit to the estate, or as a lump sum.** With the rider on it is payable only
    where an **eligible survivor** exists and must buy an **annuity** [R1]. Assert
    `claims_death(t) = elig_surv_prob × av_at(k, "AFT_INT") × mort_rate_mth(t)` on model point 3 —
    the **annual** reserve released, the month's share of the deaths — that the twelve months of a
    year sum to the annual-step model's figure, that setting `elig_surv_prob = 0` reproduces the
    rider-off run cash flow for cash flow, and that the model publishes no lump-sum column of any
    kind.
11. **Converting on the projection's own mortality.** The *Rentenfaktor* is a **contractual** rate
    struck on first-order bases [R17] [S1]; the projection runs on the best estimate. Assert
    `ann_pp(k_conv())` is invariant to `mort_be_factor` while `claims_annuity` is not, so that the
    wedge between the two bases shows up as payout-phase margin rather than being silently removed.
12. **Paying the year's annuity on the year's opening count.** The annuity is **monthly in advance**
    [R1], and this is the one thing the monthly grid was adopted for. The annual-step model these
    notes were first written for booked twelve instalments together at the start of the payout year
    on `pols_if(t)`, which paid a life that died in the first month of a year for the whole of it —
    a stated **[std]** approximation, generous by up to a full year's annuity and concentrated in the
    high-mortality tail. Assert
    `claims_annuity(t) = ann_mth_pp(t) × pols_if(t)` with `ann_mth_pp(t) = ann_pp(k) / 12` exactly,
    that the twelve instalments of a payout year are equal and the thirteenth `(1 + b)` times the
    twelfth, and that the whole payout phase is **below** the annual booking — 223 432,33 € against
    227 890,31 € on the anchor, 2,0 % of it.
13. **Taking the guaranteed *Rentenfaktor* when the current one is higher, or the reverse.** The rule
    is `max(garantiert, aktuell)` [R17] [S1]. Assert the anchor converts at `rf_curr(67)` and model
    point 13 at `rf_guar_pp`, and that `rentenfaktor_applied()` is monotone in both inputs.
14. **Getting the *Rentengarantiezeit* wrong in either of two ways.** It runs `G` years **from
    *Rentenbeginn***, not from each death, and it pays **only to an eligible survivor** and is **never
    commutable** [R1]. On the monthly grid the window is `12G` **instalments**, so assert
    `pols_gtd(t) = 0` for every `t > gtd_end_t() = t_conv() + 12 × guarantee_period_y − 1` — `t = 299`
    on model point 4 — that `pols_gtd` is monotone non-decreasing inside the window, that a
    continuation starts in the month **after** the death that triggered it, and that no cash flow
    anywhere discounts a continuation into a lump sum.
15. **Using a period table where the basis is generational.** DAV 2004 R is a *Generationentafel* and
    the improvement lives inside it [R17] [REG-R49]. Assert
    `tables.q("dav2004r_proxy", sex, x, g2) < tables.q("dav2004r_proxy", sex, x, g1)` for `g2 > g1`
    at every age below the cap and the closing age, that `birth_year() + age(t) = calendar_year(t)` on
    every point, and that two model points at the same attained age but different birth years — 6
    and 9 both reach age 60, born 1969 and 1977 — see different `mort_rate`. Assert too that `mort_rate_mth` is the **geometric** twelfth, so that
    `(1 − mort_rate_mth(t))^12 = 1 − mort_rate(t)` to 1e-14 and the annual layer is reproduced
    exactly; `mort_rate(t) / 12` closes neither.
16. **Applying today's *Höchstrechnungszins* to an in-force contract.** The rate attaches at
    conclusion and stays with the contract [REG-R14] [REG-R15]. Assert that the shipped model points
    carry four distinct `rechnungszins` values and that `cred_rate(k) ≥ rechnungszins` in every year on every
    point.
17. **Modelling the BUZ as premium income with no benefit.** `prem_gross_level_pp` is the **old-age**
    contribution; the BUZ premium and the *BU-Rente* belong to `BU_DE_S`. Assert `buz_prem_share < 0.50`
    for every model point [R1], that `prem_total_pp(k) > prem_pp(k) + zuz_pp(k)` exactly where
    `buz_prem_share > 0`, and that `prem_total_pp` appears in **no** `result_cf()` column and in
    `net_cf` at no `t`.

---

## Policyholder behaviour modelling

All formulas here are **[std]** reference constructions; there is no German calibration evidence for
any of them, and the research file records the absence as gap 3.

- **The exit.** This product has **one** behavioural exit and it pays nothing: the
  *Beitragsfreistellung* [R14]. `bf_rate(dur)` is a duration table — 4,0 % / 3,0 % / 2,0 % — whose
  **shape** is argued from the product's structure (an income-volatile buyer, a penalty-free and
  reversible option early; nothing realisable to leave for, late) and whose **levels** are invented.
  There is no dynamic component, because there is no competing product a Basisrente holder can move to
  and no cash to move.
- **What a *Beitragsfreistellung* does and does not do.** It stops the premium and moves the policy to
  the premium-free cohort. It does **not** end the contract, release any value, change the
  *Rentenbeginn* or release any of the § 10 constraints: a paid-up Basisrente is still certified,
  still protected, still payable only as an annuity [R1] [R9] [R14]. **No *Wiederinkraftsetzung*** is
  modelled — premiums can in practice be resumed within a window [R14], but none was established
  (gap 8), so the premium-free block is absorbing, which is conservative on premium income.
- **The *Zuzahlung* take-up** is the second behavioural assumption and the more distinctive one. The
  contribution the tax ceiling makes possible is paid out of a profit not known until the year end, so
  `zuz_take_up(dur)` is a **utilisation rate**, not a contract term: 0.70 early, 0.85 in mid-term,
  0.90 late. A model that treats the *Zuzahlung* as contractual has hard-coded an assumption.
- **Selection on the annuitant pool is not modelled, and the direction is known.** A Basisrente cannot
  be surrendered or commuted, so a policyholder in poor health has no exit and nobody leaves the pool —
  which argues for **lighter** mortality than a comparable Schicht-3 portfolio, where the
  *Kapitalwahlrecht* lets an impaired life leave [R17]. **No evidence for this was found**; it is a
  **[std]** view and a stated model risk, and `mort_be_factor` is the single lever that would carry it.
- **Almost no annuitisation behaviour, and what remains is not modelled**: no *Kapitalwahlrecht* and
  no *Teilkapitalauszahlung* at any duration [R1] [R23]. The one election Schicht 1 does admit is the
  *Kleinbetragsrenten-Abfindung* of § 10 Abs. 1 Nr. 2 Satz 3 EStG, which permits commutation of a
  *Kleinbetragsrente* "*im Sinne von § 93 Absatz 3 Satz 2 oder 4*" [R1] [R23] [REG-R42], and this
  model does not implement it **[std]**. **Two of the three reasons it gave have since fallen**: the
  threshold is settled at 1,5 % of the monthly *Bezugsgröße* [R23], and a carrier's AVB treatment is
  now known — one offers the *Abfindung* [S1] and the GDV model conditions make it the **insurer's**
  right, not the policyholder's [S12], which is itself a reason a projection cannot assume take-up.
  The remaining reason stands: `Riester_DE_S` already carries the machinery (`is_kleinbetrag()`,
  `commutation_pp()`) for a reader who wants it. Model point 10 is a small enough contract to reach
  it, and this model annuitises it. The Schicht-3 chassis needs a take-up assumption and a declaration
  window for a *Kapitalwahlrecht*; this product needs neither, which is the cleanest simplification the
  layer buys. Deferral of *Rentenbeginn* is
  likewise a model-point input rather than a behaviour: no carrier's permitted range was established
  (gap 8), and model point 12 exercises a deferral to 70 as a configuration.

---

## Worked example

**Configuration.** Model point 1, the anchor cell, exactly as shipped in `model_point_table.csv`:
`point_id = 1`; `policy_id = DE-BAS-0001`; `sex = M` (the best-estimate decrements are a man's; pricing is unisex [REG-R34]);
`issue_age = 45`; `issue_year = 2027`, so the cell is new business at the valuation date 1 January 2027; `duration_m_init = 0`; `ret_age = 67`;
`pols_if_init = 1.0`; `prem_form = regular`; `prem_gross_level_pp = 6,000.00 €` p.a.; `prem_freq = annual`,
so `prem_freq_load = 1.000`; `dyn_rate = 0.02`; `zuzahlung_pp = 4,000.00 €` p.a.;
`zuzahlung_end_m = 264`, policy year 22; `paidup_at_init = 0`; `av_pp_init = 0.00 €`; `annuity_pp_init = 0.00 €`;
`rechnungszins = 0.0100`; `rf_guar_pp = 28.00 €` per month per 10 000 €; `guarantee_period_m = 0`;
`survivor_share = 0.00`, so the survivor rider is **off** and `claims_death(t) = 0` at every `t`;
`buz_prem_share = 0.00`; `cost_group = de_basis_std`; `beh_table_id = base`;
`scenario_id = base`; `rf_scenario_id = base`. Hence `age(0) = 45`,
`k_conv() = 67 − 45 = 22` and `t_conv() = 264`, `birth_year() = 1982`, the column, `2027 − 45`,
`omega_age() = 121`, `proj_len_y() = 121 − 45 = 76` and `proj_len() = 912`: twenty-two
years of *Aufschubphase* at attained ages 45 to 66, then fifty-four years of *Rentenphase* at attained
ages 67 to 120. The annual table below therefore shows **selected rows** of
`result_cf_annual()` — every year of the first five, the years in which a lever changes, the
conversion year and its neighbours, a decade sample of the payout phase, its last years with
survivors and the terminal year — together with full-precision totals over all seventy-six; a second
table opens the first payout year month by month, which is the view only the finer grid can give.

**Assumptions, each tagged.** *Mortality*: the table factory's `dav2004r_proxy`, chosen by the row
`mort_table`, is a **[std]** generational **first-order** proxy of DAV 2004 R: base rate
`0.008 × 1.11^(x − 65)` for a man in the base year 2005 and 0,6 of it for a woman, an annual
improvement of 2,5 % up to age 75, linear to 1,25 % at 90 and to 0 at 120, and `q = 1` at 120, so
that `mort_rate_base(t) = q_base(M, age(t)) × (1 − trend(age(t)))^(1982 + age(t) − 2005)` on this
cell, the rate of the calendar year `calendar_year(t)`; the best-estimate factor is
`mort_be_factor = 1.15`, giving `mort_rate(t) = min(1, 1.15 × mort_rate_base(t))` as the year's
**annual** rate, and 1 where the table rate is 1, and `mort_rate_mth(t) = 1 − (1 − mort_rate(t))^(1/12)` as the monthly rate applied. The real basis is
**DAV 2004 R**, which is the property of the Deutsche Aktuarvereinigung and is **cited by name and
never shipped** [R17] [REG-R47] [REG-R49]; a replacement is a change of the table's rows and must
preserve the generational structure, the first-order margin and the closing `q = 1`. *Interest*: `rechnungszins = 1.00 %` p.a., the *Höchstrechnungszins* for new
business from 1 January 2025 [R16] [REG-R14] [REG-R15]; declared `decl_rate(t) = 2.60 %` for
`k = 0…9`, `2.40 %` for `k = 10…19`, `2.20 %` for `k ≥ 20` **[std]**, so
`cred_rate(k) = max(0.0100, decl_rate(k)) = decl_rate(k)` throughout and the guarantee never binds on
this cell. *Surplus at and after conversion*: `terminal_bonus_rate = 4.0 %` of the fund at
*Rentenbeginn* **[std]**, allocated at that single date because the contract has no earlier exit
trigger [R15]; `ann_bonus_rate(k) = 1.0 %` p.a. compounding **[std]**, a *teildynamische Rente*.
*Conversion*: `rf_curr(67) = 31.50 €` in scenario `base` **[std]** against the guaranteed 28,00 €
**[std]**, so `rentenfaktor_applied() = max(28.00, 31.50) × 1.000 = 31.50` — the **current** factor
binds on this cell, and model point 13 exercises the other branch [R17] [S1]. *Charges*:
`charge_acq_bsum_once = 25 ‰` of the *Beitragssumme* [R16] [REG-R16] [REG-R20], amortised over
`acq_spread_years = 5` years, now cited rather than **[std]** [R14] [S1] [S12]; `charge_acq_sp_once = 2.5 %` of each *Zuzahlung* **[std]**;
`charge_admin_prem_inst = 7.5 %` **[std]**; `charge_admin_av_ann = 0.35 %` p.a. **[std]**; `charge_admin_pp_ann = 36.00 €` p.a.
inflating at `expense_infl = 2.0 %` **[std]**. *Insurer expense and commission*, all **[std]**:
`expense_acq_pp_once = 250.00 €` at inception; `comm_acq_bsum_once = 2.5 %` of `beitragssumme()` at
inception; `comm_renew_prem_inst = 1.5 %` of premiums plus *Zuzahlungen* from the second policy year;
`expense_admin_pp_ann = 60.00 €` per in-force policy p.a. inflating; `expense_annuity_pp_ann = 36.00 €` per
annuitant p.a. inflating. *Behaviour*, all **[std]**: `bf_rate = 4.0 %` at durations 1–5, `3.0 %` at
6–10, `2.0 %` at 11+; `zuz_take_up = 0.70` at durations 1–5, `0.85` at 6–15, `0.90` at 16+;
`elig_surv_prob = 0.55`, which is **inert on this cell** because the survivor rider is off and is
carried only so that model points 3 and 12 can exercise it. No BUZ, no *Rentengarantiezeit*, no
survivor's annuity, no provider transfer, no *Wiederinkraftsetzung*.

All amounts in euros; `pols_if`, `pols_paying` and `av` to the precision shown; cash flows to the
cent. The **Total** row is summed at full precision and then rounded, which is not in general the same
as adding the rounded cells.

### The frame, by projection year

Selected rows of `Projection[1].result_cf_annual()` — the monthly frame summed into projection years
— with `av` read from `result_pols()`, the annual state. Transcribed from the model's own output. The
two columns not shown — `claims_death` and `claims_survivor` — are **structurally zero at every one of
the 912 months** on this cell, because the survivor rider is off and there is no
*Rentengarantiezeit*; they are published as zero columns rather than dropped, because a column of
zeros states the product fact where a missing column would only hide it. `liability_cf` is omitted
for the same reason it is trivial: it is `−net_cf` to the last bit.

`pols_if`, `pols_paying` and `av` are a count, a count and a balance, read at the **start** of the
year. They are **reported and not summed**, which is why the Total row carries an em dash for all
three.

| k | age | `pols_if` | `pols_paying` | `av` | `premiums` | `claims_annuity` | `expenses` | `commissions` | `net_cf` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 45 | 1.000000 | 1.000000 | 0.00 | 8,800.00 | 0.00 | 309.98 | 4,094.85 | 4,395.17 |
| 1 | 46 | 0.999346 | 0.959372 | 7,372.55 | 8,557.60 | 0.00 | 61.14 | 128.36 | 8,368.10 |
| 2 | 47 | 0.998639 | 0.920346 | 14,712.33 | 8,322.14 | 0.00 | 62.32 | 124.83 | 8,134.99 |
| 3 | 48 | 0.997874 | 0.882855 | 22,022.85 | 8,093.35 | 0.00 | 63.51 | 121.40 | 7,908.44 |
| 4 | 49 | 0.997047 | 0.846839 | 29,307.38 | 7,871.02 | 0.00 | 64.73 | 118.07 | 7,688.23 |
| 5 | 50 | 0.996153 | 0.812236 | 36,569.00 | 8,142.25 | 0.00 | 65.96 | 122.13 | 7,954.15 |
| 10 | 55 | 0.990468 | 0.693514 | 78,805.06 | 7,430.29 | 0.00 | 72.39 | 111.45 | 7,246.44 |
| 15 | 60 | 0.982085 | 0.621576 | 121,712.21 | 7,257.03 | 0.00 | 79.23 | 108.86 | 7,068.95 |
| 20 | 65 | 0.969764 | 0.554807 | 167,278.63 | 6,943.78 | 0.00 | 86.34 | 104.16 | 6,753.29 |
| 21 | 66 | 0.966683 | 0.541983 | 176,249.73 | 6,879.93 | 0.00 | 87.77 | 103.20 | 6,688.96 |
| **22** | **67** | 0.963360 | 0.529318 | **185,249.53** | 0.00 | **7,270.10** | 53.52 | 0.00 | −7,323.63 |
| 23 | 68 | 0.959775 | 0.527348 | 0.00 | 0.00 | 7,314.45 | 54.38 | 0.00 | −7,368.84 |
| 32 | 77 | 0.911814 | 0.500995 | 0.00 | 0.00 | 7,582.57 | 61.61 | 0.00 | −7,644.18 |
| 42 | 87 | 0.763725 | 0.419628 | 0.00 | 0.00 | 6,931.75 | 62.15 | 0.00 | −6,993.90 |
| 52 | 97 | 0.376084 | 0.206639 | 0.00 | 0.00 | 3,602.97 | 35.65 | 0.00 | −3,638.62 |
| 62 | 107 | 0.021614 | 0.011876 | 0.00 | 0.00 | 185.34 | 2.02 | 0.00 | −187.36 |
| 67 | 112 | 0.000123 | 0.000067 | 0.00 | 0.00 | 0.58 | 0.01 | 0.00 | −0.59 |
| 68 | 113 | 0.000010 | 0.000005 | 0.00 | 0.00 | 0.11 | 0.00 | 0.00 | −0.11 |
| 69 | 114 | 0.000000 | 0.000000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 75 | 120 | 0.000000 | 0.000000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Total** | | — | — | — | **166,945.97** | **223,432.33** | **3,780.70** | **6,467.04** | **−66,734.09** |

**The whole *Aufschubphase* of this table is the annual-step model's.** The premium with the
*Zuzahlung* in it, the commission, both counts and every account balance are unchanged at the cent,
because twelve geometric monthly death rates compound back to the annual rate exactly. What moved is
the payout phase — 223 432,33 € against 227 890,31 €, because the *Rente* is now paid one instalment
at a time — and the expenses, 3 780,70 € against 3 824,95 €, because a mid-year leaver bears only
the months it was there.

**The cohort is extinct at 113.** 1.15 times the table rate of a man born 1982 reaches 1 at
attained age 113, so `mort_rate(12 × 68) = 1`, the certainty falls in month 827 and from `k = 69`
the frame runs to the end age with nothing in force: seven years of zero rows, which the frame
publishes rather than truncates, because its length is the table's end age and not the cohort's.

**The Total row is summed over all 912 months at full precision and then rounded**, which
is not in general the same as adding the rounded cells. Here it differs in four of the five money
columns: adding the seventy-six rounded `premiums` cells gives 166 945,95 € against 166 945,97 €,
the rounded `claims_annuity` cells 223 432,28 € against 223 432,33 €, the rounded `expenses` cells
3 780,66 € against 3 780,70 € and the rounded `net_cf` cells −66 734,06 € against −66 734,09 €.
`commissions` happens to agree at the cent. The differences are two to five cents and they are not
errors; they are what rounding before adding costs, and a test that asserted the sum of the printed
cells would be asserting the wrong number.

### The same conversion year, month by month

The first twelve rows of the *Rentenphase*, straight off `result_cf()`. This is the view the annual
grid could not give, and the reason the model was moved onto a monthly one.

| t | `pols_if` | `claims_annuity` | `expenses` | `net_cf` |
|---:|---:|---:|---:|---:|
| 264 | 0.963360 | 606.88 | 4.47 | −611.35 |
| 265 | 0.963061 | 606.69 | 4.47 | −611.16 |
| 266 | 0.962761 | 606.50 | 4.47 | −610.97 |
| 267 | 0.962462 | 606.31 | 4.46 | −610.78 |
| 268 | 0.962163 | 606.12 | 4.46 | −610.59 |
| 269 | 0.961865 | 605.94 | 4.46 | −610.40 |
| 270 | 0.961566 | 605.75 | 4.46 | −610.21 |
| 271 | 0.961267 | 605.56 | 4.46 | −610.02 |
| 272 | 0.960969 | 605.37 | 4.46 | −609.83 |
| 273 | 0.960670 | 605.18 | 4.46 | −609.64 |
| 274 | 0.960372 | 605.00 | 4.45 | −609.45 |
| 275 | 0.960074 | 604.81 | 4.45 | −609.26 |
| **Year 22** | — | **7,270.10** | **53.52** | **−7,323.63** |

Every instalment is the same 629,96 € per annuitant — `ann_mth_pp = ann_pp(22) / 12` — and what falls
across the twelve rows is the **count**, from 0,963360 to 0,960074. The annual-step model paid
`12 × 629,96 × 0,963360 = 7 282,53 €`, the whole year on the opening count; the monthly grid pays
7 270,10 €, and the 12,43 € between them is the annuity the old convention paid to lives that died
during the year. Over the payout phase that is 4 457,98 €.

Four things in the frame are worth reading before the checks below.

- **The first year's strain is the commission, not the *Zillmerung*.** The 818,97 € instalment is a
  deduction from the policyholder's account and hence insurer income; it is absent from `expenses`
  and visible only in `av(1)` being 7 372,55 € rather than the 8 140,00 € that 8 800,00 € less the
  7,5 % premium charge would otherwise have bought. On the monthly frame the whole strain falls in
  month 0, which nets +4 450,15 € against the year's +4 395,17 €: the other eleven months carry a
  twelfth of the maintenance expense and nothing else, at −5,00 € each.
- **`pols_paying` falls far faster than `pols_if`.** By `k = 22` the in-force count has fallen only
  to 0,963360 while the premium-paying count has fallen to 0,529318: 0,446092 of the cohort has
  passed through a *Beitragsfreistellung* by then, and the 0,434042 of it that has not since died
  is sitting in the premium-free ledger, where it is still in force, still credited and still
  converts. Not one policy has left through a surrender, there being none to leave through.
- **The `av` column ends at `k = 22` and does not taper.** The whole fund converts in one step;
  from `k = 23` there is no *Deckungskapital* in this model, only an annuity obligation that a
  *Deckungsrückstellung* stands behind and that delib does not compute.
- **The annuity rises and the claim falls.** `ann_pp(k)` compounds at 1,0 % — 7 559,51 €,
  7 635,11 €, 7 711,46 €, paid as 629,96 €, 636,26 € and 642,62 € a month — while the year's
  `claims_annuity` peaks at `k = 33` and then falls away as
  mortality outruns the *Überschussrente*. Nothing is paid *after* `t = 827`: the last survivor dies
  in the anniversary month of age 113, where 1.15 times the table rate reaches 1, and there is no
  maturity value and no tail state.

### Three independent checks and a closure identity

Each of these rebuilds a cell of the table a different way, in arithmetic that can be followed with
a calculator. They are what makes this example a check rather than a printout.

**Check 1 — the first year's account, from the charge scale up.** The *Beitragssumme* is the sum of
twenty-two escalating premiums,

```
S = 6,000.00 x (1.02^22 - 1) / 0.02 = 6,000.00 x 27.2989835388 = 163,793.9012327640
```

so the zillmerised acquisition charge is `0.025 x S = 4,094.8475308191` and its annual instalment
`α(0) = 4,094.8475308191 / 5 = 818.9695061638`. The *Zuzahlung* actually paid is
`4,000.00 x 0.70 = 2,800.00` — the take-up at policy years 1 to 5 — and it carries its own 2,5 %
charge rather than a share of the *Zillmerung*. So

```
N(0) = (6,000.00 + 2,800.00) x (1 - 0.075) - 818.9695061638 - 0.025 x 2,800.00 - 36.00
     = 8,140.00 - 818.9695061638 - 70.00 - 36.00
     = 7,215.0304938362
```

and crediting it at the declared 2,60 % net of the 0,35 % reserve charge,

```
A^p(0, "AFT_INT") = 7,215.0304938362 x (1 + 0.026 - 0.0035) = 7,377.3686799475
```

The table's `av` at `k = 1` is 7 372,55 €, which is **not** that number: it is that number after the
year's death decrement, `7,377.3686799475 x (1 - 0.0006537772) = 7,372.5455242165` — at the
**annual** rate, because the account is an annual quantity and twelve monthly decrements compound to
exactly that. That is the fund-level roll-forward `check_av_roll_fwd()` closes, and the fact that it
closes with `bf_rate` at 4 % is the point — a *Beitragsfreistellung* moves reserve between the two
blocks and removes none.

**Check 2 — the first year's decrement split, and the rate behind it.** The table's base rate of a
man at 45 is `0.008 x 1.11^(45 - 65) = 0.0009922713`. The anchor, born 1982, is 45 in the calendar
year 2027, 22 years after the table's 2005 base, and the trend at 45 is the full 2,5 %, so the rate
is improved by `(1 - 0.025)^22 = 0.5729299760`, giving a first-order `0.0005685019`; the
best-estimate factor takes it to the **annual** `q(0) = 1.15 x 0.0005685019 = 0.0006537772`, and the
recursion applies its geometric twelfth

```
q_mth(0) = 1 - (1 - 0.0006537772)^(1/12) = 0.0000544978
```

in each of the year's twelve months. The freeze falls once, in the last of them, on the survivors of
that month's deaths:

```
sum_{t=0..11} pols_death(t) = 1.000000 x (1 - (1 - 0.0000544978)^12)  = 0.0006537772
pols_freeze(11)             = 1.000000 x (1 - 0.0006537772) x 0.04    = 0.0399738489
pols_paying(12)             = 1.000000 x (1 - 0.0006537772) x (1 - 0.04) = 0.9593723738
pols_paidup(12)             = 0.0000000000 + 0.0399738489             = 0.0399738489
pols_if(12)                 = 0.9593723738 + 0.0399738489             = 0.9993462228
```

Two things to read here. `(1 - 0.0000544978)^12 = 0.9993462228` is `1 - q(0)` to the last bit, which
is why every annual figure in the table above is the annual-step model's; the arithmetic twelfth
`0.0006537772 / 12 = 0.0000544814` is a smaller number and closes nothing. And
`0.9993462228 = 1.000000 - 0.0006537772` exactly: **the 4 % *Beitragsfreistellung* rate has
cancelled out of `pols_if` entirely**, which is what distinguishes this product's decrement
structure from a Schicht-3 annuity's and is what `check_pols_roll_fwd()` asserts at every `t`.

**Check 3 — the conversion, and the branch of the `max` that binds.** The fund at the start of
projection year `k = 22`, the end of month 263, is 185 249,5288579327 €; the *Schlussüberschussanteil* grosses it up once, at this single date,

```
F = 185,249.5288579327 x 1.04 = 192,659.5100122500
```

and it is shared over the 0,963360 policies still in force, giving 199 987,0782880721 € per
annuitant. The applied *Rentenfaktor* is `max(28.00, 31.50) x 1.000 = 31.50` — the **current**
factor binds on this cell — and 31,50 € a month per 10 000 € of capital is 378,00 € a year, so

```
ann_pp(22)     = 199,987.0782880721 / 10,000 x 378.00 = 7,559.5115592891
ann_mth_pp(264) = 7,559.5115592891 / 12                = 629.9592966074
```

and 629,96 € a month is what is actually paid. The annual table's `claims_annuity` at `k = 22` is
**not** that annuity times the opening count: it is the twelve instalments each weighted by the
count in force at the start of **its own** month,

```
sum_{t=264..275} 629.9592966074 x pols_if(t) = 7,270.1017206744
```

against the `12 x 629.9592966074 x 0.9633597913 = 7,282.5294784631` an annual booking on the opening
count would have paid — the 12,43 € difference being the annuity the old convention paid to lives
that died during the year. The annuity per annuitant is the one the product's own mortality file gave
before the switch to the table factory, to the last bit: the fund and the count it is shared over fall
by the same deaths, so the conversion does not see the mortality, which is pitfall 11's point. Had the guaranteed 28,00 € bound instead the annuity would have been
6 719,57 €, 11,1 % lower.

**Closure identity — the decrements sum to one, and the cash flow statement closes.** Over the
whole projection,

```
sum_{t=0..911} pols_death(t) + pols_if(912) = 1.0000000000 + 0.0000000000 = 1.0000000000
```

because a rate of 1 is a certainty, placed in its anniversary month. Not one policy leaves by any other route: there is no lapse
decrement, no surrender and no commutation on this product, and the 0,446092 of the cohort that
went *beitragsfrei* is inside that 1,000000 rather than beside it. And on the money side, the Total
row itself closes,

```
115,119.9064224102 + 51,826.0643458777 - 223,432.3250197447 - 3,780.6981658587 - 6,467.0370923434
    = -66,734.0895096589
```

which is `check_net_cf()` — delib's first ruling — evaluated over all 912 months at once
rather than one month at a time. A last arithmetic coincidence that is not a coincidence:
`commissions(0) = 0.025 x S = 4,094.8475308191` is **the same number** as
`zillmer_amount() = 0.025 x S`, because the initial commission rate and the *Höchstzillmersatz* are
both 2,5 %. That is the German design rather than an accident — what the insurer pays out at
inception is sized to what it may write into the reserve — and it is why moving `comm_acq_bsum_once`
without moving `charge_acq_bsum_once` opens a hole in the first year that nothing closes.

### The variant: the *Einmalbeitrag* (model point 5)

The notes' model point table promises a second premium form, and this is it: model point 5, a
58-year-old paying a single 60 000,00 € *Einmalbeitrag* and deferring to 67, on the same tariff,
behaviour and surplus scenario as the anchor. `prem_form = single`, so `prem_freq_load() = 1.000`
— a single payment carries no *Ratenzahlungszuschlag* — `bf_rate(t) = 0` at every `t`, there being
no premium left to stop, and `k_conv() = 9` (`t_conv() = 108`), `proj_len_y() = 63`,
`proj_len() = 756`. Rows of `result_cf_annual()`, with `av` from `result_pols()`:

| k | age | `pols_if` | `av` | `premiums` | `claims_annuity` | `expenses` | `commissions` | `net_cf` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 58 | 1.000000 | 0.00 | 60,000.00 | 0.00 | 309.93 | 1,500.00 | 58,190.07 |
| 1 | 59 | 0.997461 | 56,261.99 | 0.00 | 0.00 | 60.97 | 0.00 | −60.97 |
| 2 | 60 | 0.994721 | 57,027.34 | 0.00 | 0.00 | 62.01 | 0.00 | −62.01 |
| 4 | 62 | 0.988571 | 58,563.20 | 0.00 | 0.00 | 64.10 | 0.00 | −64.10 |
| 8 | 66 | 0.973096 | 62,528.08 | 0.00 | 0.00 | 68.26 | 0.00 | −68.26 |
| **9** | **67** | 0.968446 | **63,587.72** | 0.00 | **2,493.83** | 41.57 | 0.00 | −2,535.40 |
| 10 | 68 | 0.963439 | 0.00 | 0.00 | 2,505.25 | 42.17 | 0.00 | −2,547.42 |
| 19 | 77 | 0.897223 | 0.00 | 0.00 | 2,543.85 | 46.79 | 0.00 | −2,590.64 |
| 39 | 97 | 0.311832 | 0.00 | 0.00 | 1,011.16 | 22.65 | 0.00 | −1,033.81 |
| 55 | 113 | 0.000001 | 0.00 | 0.00 | 0.01 | 0.00 | 0.00 | −0.01 |
| 62 | 120 | 0.000000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Total** | | — | — | **60,000.00** | **71,787.01** | **2,211.86** | **1,500.00** | **−15,498.87** |

Again summed at full precision and then rounded; adding the sixty-three rounded `net_cf` cells gives
−15 498,90 € against −15 498,87 €, a three-cent difference. Every account balance in the column is
the annual-step model's to the last bit; the annuity is 1 505,31 € lower and the expenses 33,29 €
lower, for the two reasons the grid changed. The man, born 1969, is extinct at 113, as the anchor
is, and the last seven years of the frame are zeros.

Two features are the whole point of the variant. **The *Beitragssumme* of a single-premium contract
is the single premium**, so `S = 60,000.00`, the *Zillmerung* is `0.025 x 60,000.00 = 1,500.00` and
the initial commission is the same 1 500,00 € — an order of magnitude below the anchor's, because
the anchor's twenty-two escalating premiums sum to 163 793,90 €. And **the five *Zillmerung*
instalments still run**, 300,00 € a year at `k = 0 ... 4`, so from `k = 1` the account is debited by
an acquisition charge that the one premium has already come and gone without covering. That is
visible in the first year's account, which checks in one line:

```
N(0)      = 60,000.00 x (1 - 0.075) - 300.00 - 0.00 - 36.00 = 55,164.0000000000
av_pp(1)  = 55,164.0000000000 x (1 + 0.026 - 0.0035)        = 56,405.1900000000
av(1)     = 56,405.1900000000 x 0.9974611998                = 56,261.9884931788
```

the last line being the fund-level value the table publishes — `av_pp` is per **paying** policy and
`av` is at fund level, and on this cell the two differ only by the death decrement, because there
is no premium-free block at all.

### The other branch of the *Rentenfaktor* (model point 13)

Pitfall 13 promises a cell on which the guaranteed factor binds, and model point 13 is it: the same
6 000,00 € annual premium as the anchor, no *Dynamik*, no *Zuzahlung*, entry at 46 and
`rf_scenario_id = low`, so that `rentenfaktor_curr()` is 27,72 € against a guaranteed 34,00 €.

| Cell | `av(T)` | `fund_at_conv()` | per annuitant | `rf_guar_pp` | `rentenfaktor_curr()` | applied | `ann_pp(T)` | a month |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Anchor, `T = 22` | 185,249.53 | 192,659.51 | 199,987.08 | 28.00 | 31.50 | **31.50** | **7,559.51** | **629.96** |
| Point 13, `T = 21` | 101,282.25 | 105,333.54 | 109,371.20 | 34.00 | 27.72 | **34.00** | **4,462.34** | **371.86** |

On the anchor the guarantee is worth nothing and would have given 6 719,57 €; on model point 13 it
is worth 824,22 € a year, the current factor alone giving 3 638,12 €. The projection is sensitive to
whichever factor is higher and **completely insensitive to the other**, which is why a sensitivity
run on the guaranteed *Rentenfaktor* over a whole book returns zero until it crosses the current
one and then moves in a straight line.

### What changed in these notes when the model was built

The specification above was written before the model existed. Building it settled eight points the
prose had left ambiguous or got wrong; each was resolved in favour of the arithmetic that closes and
each is now written into the notes at its source rather than only here.

1. **The terminal age is absorbing.** The horizon bullet asserted `mort_rate_at_age(omega, ·) = 1`,
   but the generational trend carries the table's terminal rate below 1 in every calendar year after
   the base year and `mort_be_factor` would scale it away from 1 in any case. The rule now sits on
   `mort_rate(t)`, where it belongs.
2. **`av(k_conv())` is the pre-conversion fund, not zero.** `check_av_roll_fwd()` now asserts
   `av_at(k_conv(), "AFT_INT") = 0` — the conversion empties the account — and `av(k) = 0` for every
   `k > k_conv()`. The old wording would have hidden the one number the conversion is struck on.
3. **The acquisition expense is a fund-level amount**, `expense_acq_pp_once × pols_if_init × 1{…}`,
   matching the initial commission beside it. Nothing moves on the shipped points, all of which
   carry `pols_if_init = 1.0`.
4. **`omega_age_max` is not a Reference.** `omega_age()` is one above the last row of
   `mort_table.csv` and needs no separate cap, so the name is dropped from the scalar list.
5. **`zuz_take_up(k)` is published as a cells**, alongside `bf_rate(t)`: pitfall 7 turns on it, and
   hiding it inside `zuz_pp` would have made it untestable.
6. **`behaviour_table.csv` is keyed by the policy year**, `policy_year(t)`, so the notes'
   "durations 1–5" reads off the file directly. `duration(t)` itself stays **completed** policy
   years and is 0 in the first projected year of a new-business point.
7. **Model point 9 carries no *Zuzahlung*.** It exists to sit at the whole *Höchstbetrag*, and a
   top-up above a contribution that already consumes the ceiling would model relief the deduction
   could not absorb. `zuzahlung_pp` is exercised by points 1, 3 and 11.
8. **The guaranteed *Rentenfaktor* binds on two cells, not one.** Model point 6 is a 2009 tariff
   converting at 60, and an older tariff's guaranteed factor standing above today's current factor
   at that age is the realistic case rather than a contrivance.

A ninth was settled later, when the model moved from an annual step to a monthly one:

9. **The grid is monthly and the contract is not.** `t` counts months and `k = t // 12` projection
   years, and a cells' argument says which clock it is on. The contribution, the four charges, the
   declared rate, the *Deckungskapital*, the *Beitragsfreistellung* and the conversion stay annual —
   they are *Versicherungsjahr* terms, and the *Ratenzahlungszuschlag* is how a German tariff prices
   a fractionated mode without moving the *Versicherungsperiode* — so the whole *Aufschubphase* is
   bit-identical to the annual-step model's. What the finer grid was adopted for is the *Rente*,
   which is quoted and paid **monthly**: pitfall 12's compression is gone and the payout phase falls
   4 182,97 € because a life that dies in a payout year is no longer paid the whole of it. Gap 21 is
   **not** closed by it — whether the instalment is *vorschüssig* or *nachschüssig* was still not
   established, and the model pays in advance **[std]**.

### What the switch to the table factory changed in these notes

The mortality moved from the product's own `mort_table.csv` — one unisex first-order series
`0.014 × 1.085^(age − 67)` over ages 20 to 121, a flat 1,5 % improvement from the item
`mort_base_year` 2005 and a limiting age of 122 one above the file's last age — to the table
`dav2004r_proxy` of the core's table factory (values package accepted by Moritz on 2026-11-18,
open points 9, 10 and 12 (a)). Items 1, 4 and 9 above describe the model as it was built and keep
their wording; this is what stands now:

- **The table is the factory's and is read by sex.** `mort_rate_at_age(x)` is the core's cell,
  `tables.q` on the own sex at `birth_year()`, the point's column `birth_year`; Basis holds no mortality
  file, column, item or formula of its own and only `mort_be_factor` 1.15. The best estimate is a
  man's or a woman's, where it was unisex; the *Rentenfaktor* and with it the conversion are
  unchanged, since no cell of the model forms a tariff rate from the table at that switch. From the
  rule of the first-order rate by generation (Assumption inputs) on, the reserve's first-order rate
  reads the table; the conversion still does not.
- **The closing age is the table's (item 1).** The guard forcing `mort_rate` to 1 from
  `omega_age() − 1` went: the table's rate is exactly 1 at 120 for every cohort, and the core
  passes a table rate of 1 through the factor. `omega_age()` reads the table's end age, 121, one
  year less than the file gave (item 4), so every frame is twelve months shorter.
- **Every figure that depends on mortality was recomputed** on the table: the anchor's annual and
  monthly tables, the three checks and the closure identity, model points 5 and 13, the
  monthly-against-annual comparisons (the anchor's annuity 4 457,98 € where item 9 says
  4 182,97 €, its expenses 44,25 €, the continuations of points 4 and 12 51,42 € and 434,25 €) and
  the pitfalls' figures. The table lies far below the file up to the eighties and above it from the
  nineties, so the anchor's payout runs longer at first and ends sooner: 1.15 times the rate of a
  man born 1982 reaches 1 at 113.
- **The in-force points keep their opening state** as contract data (*Model point attributes*),
  rolled forward on the file before the switch.

Nothing in the shipped model contradicts a cited fact. Every figure in the tables above is the
model's own output, and every parameter behind them is **[std]** except the 25 ‰ *Höchstzillmersatz*
[R16] [REG-R16] and the 1,00 % *Rechnungszins* [R16] [REG-R15].

---

## Valuation and reserve pointers

This library projects **gross best-estimate-style liability cash flows, undiscounted**, on a declared
grid. The valuation layers consume them and are cited, not reproduced.

- **The German statutory *Deckungsrückstellung*.** An HGB reserve of § 341f HGB [REG-R54], computed on
  the *Rechnungsgrundlagen* the DeckRV fixes [REG-R14]: the contract's own *Rechnungszins* — capped at
  the *Höchstrechnungszins* in force at conclusion and fixed for the whole term [REG-R15] — and
  first-order DAV 2004 R [REG-R49], with acquisition costs entering through the *Zillmerung* of
  § 4 DeckRV [REG-R16]. The model's `av_at(k, ·)` and, after conversion, the monthly annuity
  obligation `ann_mth_pp(t) × pols_if(t)` are what a *Deckungsrückstellung* stands behind; **neither
  is a reserve and delib computes none**.
- **The *Zinszusatzreserve*.** The additional HGB reserve arising where the *Referenzzins* of
  § 5 Abs. 3 DeckRV falls below a contract's tariff rate [REG-R17]. It exists in no other jurisdiction
  in this repository and bites hardest on annuity business, because the § 12 MindZV test looks at the
  highest *Rechnungszins* applicable over the next fifteen years [REG-R18]. **A long-dated Basisrente
  is exactly the business it bites on**, and nothing here represents it.
- ***Überschussbeteiligung* and the MindZV floor.** The credited rate here is a **[std]** scenario, not
  a derivation: a real declaration runs through the four surplus sources, the MindZV 90 / 90 / 50 floor
  [REG-R18], the RfBV [REG-R19] and the § 139 VAG *Sicherungsbedarf* test [REG-R9]. Making the
  declaration endogenous would need the insurer's whole HGB result — a fund model, not a policy model.
- **Solvency II.** Technical provisions are a best estimate — the probability-weighted average of
  future cash flows discounted at the relevant risk-free term structure — plus a risk margin
  [REG-R1] [REG-R2] [REG-R6], with EIOPA publishing the curves monthly [REG-R4].
  `BEL = Σ_t v(t) × liability_cf(t)` over the recursions above. **No cost-of-capital rate,
  contract-boundary rule or standard-formula shock anywhere in this library was read from a retrieved
  instrument**, so every such figure would be **[std]** [REG-R2].
- **Contract boundary.** The premium is contractually variable — the *Beitragsdynamik* may be declined
  and the *Zuzahlung* is discretionary — which raises a boundary question this library does not
  resolve: whether the projected *Zuzahlungen* and *Dynamik* increments fall inside the contract
  boundary at all. The model projects the whole stream and publishes it; a boundary-truncated view is
  obtained by zeroing `zuzahlung_pp` and `dyn_rate` on the model point, not by editing formulas.
- **IFRS 17.** A profit-participating Basisrente is a direct-participating contract that would be
  measured under the variable fee approach [REG-R55]; the same expected-cash-flow engine feeds it, and
  grouping, CSM and risk adjustment are out of scope.
- **The guarantees are options and this model prices none of them.** The guaranteed *Rechnungszins* is
  a written floor on the credited rate; the guaranteed *Rentenfaktor* is a written option on the
  annuity conversion, and on **this** product it is worth materially more than on its Schicht-3 sibling
  because the policyholder has no *Kapitalwahlrecht* to fall back on [R1] [R17]. A deterministic path
  prices neither. A stochastic-on-deterministic run — the crediting rule and the `max(gtd, curr)`
  conversion re-evaluated per scenario — is what a time-value-of-options-and-guarantees calculation
  consumes.

---

## Key sensitivities and model risks

In rough order of leverage for a German Schicht-1 block:

1. **The *Rentenfaktor*.** It converts the entire accumulated fund into the entire payout-phase
   liability, so it is the single largest lever in the model — and **no *Rentenfaktor* level, range or
   time series exists anywhere in the delib corpus, for this or any product** (gap 4). Both the
   guaranteed 28,00 € and the current 31,50 € are **[std]**, and the `max` of the two means the
   projection is sensitive to whichever is higher and completely insensitive to the other. Model point
   13 exists to make that discontinuity visible.
2. **The conversion-basis wedge.** The fund is converted on a **first-order** *Rentenfaktor* and then
   run off on **second-order** mortality, so the payout phase carries a structural margin that
   `ann_bonus_rate` gives back. Both levers are **[std]** independently, so the payout phase's
   profitability here is an artefact of two unanchored numbers rather than a result — the most
   important thing to understand before quoting any figure from it.
3. **Mortality level and the generational trend.** A 2,5 % annual improvement compounded over a
   22-year deferment and tapering through a 40-year payout is worth far more than it looks, and the
   table's level, slope, sex ratio and trend are round Setzungen of a proxy, not DAV 2004 R's own
   [REG-R49] — the trend the more dangerous of the two on a long run. They are the table factory's
   rows, so a change moves every reader of `dav2004r_proxy`, not Basis alone.
4. **The *Beitragsfreistellung* rate.** It governs how much premium is ever collected and how large
   the premium-free block grows, and on this product it is the **only** behavioural exit. The base
   table takes about a third of the cohort out of premium payment before *Rentenbeginn*; nothing in
   the corpus supports any level (gap 3).
5. **The declared surplus path.** A 20 bp difference in `decl_rate` compounded over the anchor's
   22-year deferment moves the fund at conversion by several per cent, and the annuity with it. The
   path is a scenario and is labelled one; the guarantee at 1,00 % never binds on it, and a path that
   fell below the guarantee would make `cred_rate`'s `max` operative and change the shape.
6. **The charge levels, all of them [std].** The § 7 AltZertG *Produktinformationsblatt* exists
   precisely to publish this product's total charge burden as a single comparable *Effektivkosten*
   number, per quotation, and **not one was reached** (gap 2). The charge set lands inside the argued
   0,6 %–1,2 % band for a *klassisch* tariff, but that is a construction, not a calibration.
7. **The *Zuzahlung* take-up.** The product's signature premium form is entirely a modeller's view.
   Setting `zuz_take_up ≡ 0` removes about two fifths of the anchor's contribution stream and is a
   legitimate variant, not a bug — and a projection that treats the *Zuzahlung* as contractual has
   quietly made the opposite assumption.
8. **The eligible-survivor probability.** Inert on the anchor and decisive on model points 3, 4 and
   12: it scales the whole death benefit and the whole *Rentengarantiezeit* stream. 0.55 has nothing
   behind it.
9. **The instalment's timing within the month, and the living texts around it.** The compression
   that the annual grid forced — twelve instalments booked at the start of the payout year, generous
   to the year of death by up to a full year's annuity — is gone with the monthly step. What remains
   **[std]** is *vorschüssig* against *nachschüssig*: no German convention was established (gap 21),
   and the model pays in advance, which is worth about one month's interest on the annuity over the
   payout phase. Separately, the
   *Höchstbetrag* moves every year with the *Sozialversicherungsrechengrößen-Verordnung* [R20], the
   *Besteuerungsanteil* every year by construction [R4] [R6], and the *Höchstrechnungszins* moved in
   2025 for the first time in about thirty years [REG-R15]: none is a cash flow of this contract, and
   all three decide what a realistic model point looks like.
10. **Data provenance.** Two carrier artefacts stand behind this entire product, neither a
    *Bedingungswerk*, and **not one carrier's Basisrente contract terms were established** (gap 1).
    Every parameter that would normally be sourced to a carrier is **[std]**. A calibration pass
    against a real *Produktinformationsblatt*, a real *Bedingungswerk* and a real declared-rate history
    is required before any quantitative use of this model.

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-basisrente-r1
[R10]: #delib-basisrente-r10
[R14]: #delib-basisrente-r14
[R15]: #delib-basisrente-r15
[R16]: #delib-basisrente-r16
[R17]: #delib-basisrente-r17
[R18]: #delib-basisrente-r18
[R2]: #delib-basisrente-r2
[R20]: #delib-basisrente-r20
[R23]: #delib-basisrente-r23
[R4]: #delib-basisrente-r4
[R6]: #delib-basisrente-r6
[R7]: #delib-basisrente-r7
[R8]: #delib-basisrente-r8
[R9]: #delib-basisrente-r9
[REG-R1]: #delib-reg-r1
[REG-R14]: #delib-reg-r14
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R17]: #delib-reg-r17
[REG-R18]: #delib-reg-r18
[REG-R19]: #delib-reg-r19
[REG-R2]: #delib-reg-r2
[REG-R20]: #delib-reg-r20
[REG-R24]: #delib-reg-r24
[REG-R28]: #delib-reg-r28
[REG-R34]: #delib-reg-r34
[REG-R39]: #delib-reg-r39
[REG-R4]: #delib-reg-r4
[REG-R40]: #delib-reg-r40
[REG-R41]: #delib-reg-r41
[REG-R42]: #delib-reg-r42
[REG-R47]: #delib-reg-r47
[REG-R49]: #delib-reg-r49
[REG-R54]: #delib-reg-r54
[REG-R55]: #delib-reg-r55
[REG-R6]: #delib-reg-r6
[REG-R9]: #delib-reg-r9
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->
