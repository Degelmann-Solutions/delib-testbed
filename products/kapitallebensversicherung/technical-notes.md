# Technical Notes

**Status:** Draft, 2026-08-29; citations re-verified against the primary documents 2026-08-30.

**Scope note.** These notes specify a reference liability cash-flow projection model — model name
**`KLV_DE_S`**, **annual** grid — for the standardized composite German *kapitalbildende
Lebensversicherung* defined in `product-spec.md` (same directory). **This is not any single insurer's
product.** [S#] / [R#] tags refer to the source list in `sources.md` (numbering carried from
`_research/kapitallebensversicherung.md`; frozen); [REG-R#] tags refer to the cross-product library
`references/regulatory-and-actuarial-references.md` (its own frozen R1–R56 numbering). **[std]** marks
a standardization introduced for the reference implementation; [unverified] marks a claim no search
result corroborated. Parameter values are identical to those in `product-spec.md`. delib was
drafted with all HTTP egress blocked and no document retrieved; the citations have since been
re-verified against the primary documents, and **forty-five of the forty-seven entries in
`sources.md` now record a document that was opened and read**, the two exceptions being [S8] (404)
and [R24] (429). Treat a claim as sound where its entry says `Retrieved: yes`, and as a pointer
rather than a certificate — an instrument named, not one anybody checked — where it does not.
Cells names, model-point columns and CSV headers are English `lower_snake_case`; German terms of art
keep their German form in prose.

---

## Model scope and conventions

- **Purpose.** Project **gross best-estimate liability cash flows, undiscounted** — *Beiträge* in;
  *Todesfallleistungen*, *Erlebensfallleistungen* and *Rückkaufswerte* out; insurer expenses and
  commission — for a single-policy model point on an expected basis, with the three state variables that
  make the product what it is: the guaranteed *Deckungskapital*, the accumulated *Überschussguthaben*
  and the accrued *Schlussüberschussanteil*.
- **Out of scope, and said so.** No discounting. **No *Deckungsrückstellung***: the model projects the
  contract's *Deckungskapital* — the amount that should be held — not the balance-sheet quantity of
  § 341f HGB [REG-R54]. No *Zinszusatzreserve* [REG-R17], no RfB stock [REG-R10] [REG-R19], no MindZV
  allocation [R6] [REG-R18], no P&L, no Solvency II technical provision, risk margin, SCR or MCR
  [REG-R1] [REG-R2] [REG-R6]. No *Beteiligung an den Bewertungsreserven* in the base run — the parameter
  exists and is zero [R1] [R8]. No tax: delib publishes gross benefits and the tax rules enter only as
  design constraints. No premium-default path, §§ 37 and 38 VVG never having been researched (gap 20);
  no § 222 or § 314 VAG write-down [REG-R12]; no *Zusatzversicherungen*, *Kapitalwahlrecht*, *Dynamik*
  The *Beleihung* is in the model since footnote 51 of `product-spec.md`: the policy loan, section "The policy loan".
- **Projection frequency.** **Monthly grid, over an annual product.** Every contractual mechanic on
  this contract is annual and stays annual: the surplus is declared once a year and allocated at the
  *Bilanzstichtag* [S9], the *Rückkaufswert* is struck at the end of the current *Versicherungsperiode*
  [R2], the *beitragsfreie Versicherungssumme* is tabulated *für jedes Versicherungsjahr* [R3], the
  *Deckungskapital* rolls forward by Fackler from one anniversary to the next at an annual
  *Rechnungszins*, and the *Ablauf* falls on an anniversary [S7]. What the finer grid resolves is
  everything that is **not** contractually annual — the *Beitrag* the contract bills in instalments,
  the insurer's running expense, and the decrements, which now fall in the month they happen.
- **Two clocks, and which quantity runs on which.** Cells that state an **annual account** take a
  0-based policy year `k`: the whole pricing block, all three reserves, the § 169 value, the paid-up
  purchase, every part of the *Überschussbeteiligung*, the *Stornoabzug* band and the expense
  inflation. Cells that state a **month** take `t`: the in force, the claims, the premium instalments
  and every `result_cf()` column. The decrement rates take `t` and return the **year's annual** rate;
  `mort_rate_mth(t)` and `lapse_rate_mth(t)` are what the recursion applies, each
  `1 − (1 − r)^(1/12)` **[std]**, so twelve of each compound back to the year's rate exactly.
- **What `t` counts, and it is 0-based.** `t` is the **policy month index**, measured from **issue**:
  month `t` runs from time `t` to time `t + 1`. `duration(t) = t // 12` is the completed policy years
  at the start of month `t` — the **bridge between the two clocks** — and is what every duration-keyed
  schedule is indexed on: the *Stornoabzug*, the lapse table, the § 169 Abs. 3 five-year spreading, the
  *beitragsfreie Versicherungssumme*. `age(t) = issue_age + duration(t)` steps on the **anniversary**
  and not monthly, and `is_anniv(t) = (t % 12 == 11)` marks the month the annual machinery acts in. The
  **contractual** policy year is the 1-based label `policy_year(t) = duration(t) + 1`, and it is
  **derived, never indexed by**: it is the key into the tables whose own column is called
  `policy_year`.
- **Where the frame starts, and `proj_len()`.** `proj_len_y() = policy_term` is the number of policy
  years and what every annual construction is written against; `proj_len() = 12 · proj_len_y()` is the
  frame's **exclusive** end. The frame runs `t = t_start() … proj_len() − 1` contiguously with
  `t_start() = 12 · duration_init` — `duration_init` being the completed policy **years**, the model
  point's `duration_m_init // 12` — and `k_start() = duration_init` is its annual counterpart. Hence
  `result_cf().index[-1] == proj_len() − 1`, `len(result_cf()) == proj_len() − t_start()`,
  `result_cf().index[0] == t_start()` and `pols_if(t_start()) == coinsurance_share() · pols_if_init()` on every model point
  (the share is 1 on every shipped point, so `pols_if(t_start()) == pols_if_init()` there).
  This is lifelib's own `for t in range(proj_len())`. The *Ablauf* falls at the end of the last month;
  **there is no `t = proj_len()` row.** `result_cf_annual()` sums the frame into policy years and is
  the view the worked example below is stated on.
- **Timing conventions [std].** A *Beitrag* **instalment** on the *Zahlweise*'s own cycle at the
  **beginning** of the month — one month in twelve for an annual payer, every month for a monthly one;
  acquisition expense and initial commission in month `t_start()` at issue, as single amounts and not
  twelfths; **one twelfth** of the maintenance expense and the renewal commission on the instalment, at
  the beginning of the month on the in-force; the guaranteed *Deckungskapital* rolling forward over the
  **policy year** at the *Rechnungszins*; the surplus declared and credited **at the anniversary** on
  that year's closing reserve; death and maturity claims at the **end of the month**; surrender at the
  end of the month, **after** the mortality decrement.
- **What a mid-year exit is paid [std].** A death or surrender in a **non-anniversary** month is paid
  the balances **standing at the end of that month** — which are the ones struck at the **last**
  anniversary, the year's declaration not having happened yet. So `av_sur_close_pp`,
  `bonus_si_close_pp`, `term_bonus_close_pp` and `res_guar_close_pp` return the year's own closing
  figure in an anniversary month and the previous one otherwise. On a *gezillmert* contract the
  guaranteed leg of a surrender is therefore **exactly zero through the whole first policy year**,
  which is the consumer fact this product is best known for and one the annual grid could not express:
  it had to pay a month-0 surrender the value the coming anniversary would close at, a forward-looking
  payment at a date it is not yet due. The balance is not accrued pro rata: a *pro rata temporis* accrual of the
  balance is a **variant and not the base**, as no retrieved German wording describes one. What a
  leaver does receive in the year is the pro rata share of the year's declared surplus, paid on top of
  the balances (section "The pro rata share of the surplus on an exit in the year"); it is a payment to
  the leaver and not a balance, so the balances and the ledgers of the continuing contracts are unchanged.
- **What the § 169 value does *not* resolve.** § 169 Abs. 3 VVG strikes the *Rückkaufswert* "zum
  Schluss der laufenden Versicherungsperiode" and § 12 VVG makes that period follow the *Zahlweise*, so
  on a monthly-paying contract the statute would strike it monthly. **The model does not, and says so
  rather than interpolating**: a monthly § 169 value needs a monthly *Deckungskapital*, and the tariff
  defines the *Rechnungsgrundlagen der Prämienkalkulation* on an annual *Rechnungszins* and an annual
  first-order table. The value standing between two anniversaries is the one struck at the last for the *Deckungskapital* as a whole; for the guaranteed leg of a surrender of a **monthly payer** it is interpolated linearly between the anniversaries instead (section "The monthly Rückkaufswert of a monthly payer", footnote 116 of `product-spec.md`).
- **The Bilanzstichtag becomes the policy anniversary [std].** The sources put the allocation at the
  *Bilanzstichtag*, 31 December [S9]; on a policy-year grid that falls inside a policy year for every
  contract not written on 1 January, so the model allocates at the **policy-year end**. The effect is a
  timing shift of up to one year in the surplus credit, stated rather than hidden. The monthly grid
  does not narrow it: it is a mismatch between two annual clocks, not a resolution limit.
- **Age basis.** Age last birthday at issue, stepping at the policy anniversary **[std]** — no located
  German endowment wording states one (`product-spec.md`, footnote 6). The age steps at `t = 12, 24,
  …`, and the monthly grid does not make it finer. For the generations before 1994 the age at issue is
  the calendar-year difference, see "The age at issue before 1994".
- **Unisex pricing is a hard constraint from generation 2013 on.** `sex` is carried and drives the **decrement**
  lookup and, for the generations before 2013, the tariff rate (`mort_tariff_unisex` = 0, decision of 2026-11-26);
  for the generations from 2013 on it **must not enter the premium**: § 20 Abs. 2 Satz 1 AGG was repealed and
  new business has been unisex since 21 December 2012 [REG-R34]. The pricing basis is a fixed portfolio blend; letting `sex` leak
  into `prem_gross_level_pp` reproduces a tariff unlawful in Germany since 2012 (pitfall 17).
- **No account value in the unit-linked sense.** The house vocabulary's `prem_to_av_pp` has **no
  counterpart here** and is not published: a *Beitrag* funds the *Deckungskapital* through the tariff,
  not a policyholder account, and the only true account is the *Überschussguthaben*, which receives
  surplus and never premium. A partial withdrawal (*Entnahme*, `wd_m` and `wd_amount`) is built only as an agreed
  event that pays out of the *Deckungskapital* and lowers the sums and the premium proportionally (section "The Entnahme
  (`wd_m`, `wd_amount`)"); no located German wording gives a classic endowment a withdrawal right, so it is an agreed option **[std]**.
- **Currency, sign and rounding.** EUR throughout. `net_cf(t)` is **income-positive** (premiums +,
  claims, expenses and commission −), with the outgo-positive orientation published as
  `liability_cf(t) = −net_cf(t)`. Intermediate values at full precision; displayed cash flows to euro
  cents and `pols_if` to six decimals **[std]**.

---

## Model point attributes

Every column of the tariff in `model_point_table.csv` is published as a cells of the same name; the common columns of the schema, at the end of the table, have no cell yet. `duration_init`, `policy_term`, `prem_term` and `bfz_year`, where these notes name them, are no columns: they are the cells that give the columns `duration_m_init`, `policy_term_m`, `prem_term_m` and `pup_m` in the whole years the formulas count in (rows below).

| Attribute | Type | Meaning | Exercised by |
|---|---|---|---|
| `point_id` | int | Row key; `Projection`'s only parameter | all |
| `policy_id` | str | Human-readable identifier | all |
| `sex` | enum {M, F} | Decrement lookup; a pricing input only for the generations before 2013 (`mort_tariff_unisex` = 0), **never** for the generations from 2013 on [REG-R34] | 7 (F) |
| `smoker` | enum {N, R} | *Nichtraucher* / *Raucher*. Feeds `rating_factor`; from generation 2008 on also the death table (`dav2008t_nr_proxy` for N, `dav2008t_r_proxy` for R, see "Generations from 2008"); no published scale [R14] | 14 (R) |
| `issue_year` | int | Cohort identity: the tax cohort [R10]; the DeckRV ceilings are fixed by the generation, not by this year (decision of 2026-11-26) | 10 (2012) |
| `issue_age` | int | Age last birthday at issue; for generations before 1994 the cell `issue_age()` takes `issue_year` − `birth_year` instead (section "The age at issue before 1994") | all |
| `duration_m_init` | int | Completed policy **months** at the valuation date 1 January 2027; 0 = new business. The model counts the elapsed duration in whole years, `duration_init = duration_m_init // 12`, with `issue_year + duration_init = 2027`: an **elapsed count**, so already 0-based, it *is* `k_start()`, and `t_start() = 12 ×` it. A value that is no multiple of 12 is accepted and computed as its completed years | 10 (180) |
| `pols_if_init` | float | Policies represented at `t_start()` | all; 10 (0.971217) |
| `policy_term_m` | int | *Versicherungsdauer*, in **months**. The model counts the term in whole years, `policy_term = policy_term_m // 12`, which equals `proj_len_y()`, and `proj_len() = 12 ×` it; a value that is no multiple of 12 is accepted and computed as its whole years | all |
| `prem_term_m` | int | *Beitragszahlungsdauer*, in **months**, ≤ `policy_term_m`; **12 = *Einmalbeitrag***. The model counts the term in whole years, `prem_term = prem_term_m // 12`, at least 1 and at most `policy_term`; a value that is no multiple of 12 is accepted and computed as its whole years | 2 (12), 3 (180) |
| `sum_assured` | EUR | Guaranteed *Erlebensfallleistung* (*Versicherungssumme*) | all |
| `death_ratio` | float | *Todesfallleistung* ÷ *Erlebensfallleistung*; 1.00 = the endowment proper | 14 (0.60) |
| `prem_freq` | enum {annual, half_yearly, quarterly, monthly} | Payment frequency | 4–7 |
| `unterjaehrig_form` | enum {echt, unecht} | Whether the sub-annual premium is a genuine sub-annual *Versicherungsperiode* (**no** loading) or an instalment of an annual one (loaded) [R28] | 4 / 5 |
| `rechnungszins` | rate | The contract's own guaranteed technical rate, fixed at conclusion [REG-R14] | 10 (1.75%) |
| `zillmer_on` | 0/1 | Whether the *Deckungskapital* is *gezillmert*. **[std]** — § 4 DeckRV sets a ceiling, not a mandate [R7], and no retrieved carrier wording is un-zillmered | 13 (0) |
| `surplus_use` | enum {ansammlung, bonus, beitragsverrechnung, bar, todesfallbonus, dauerabkuerzung, fonds, erlebensbonus} | *Überschussverwendung* [R28]; `bar` is the *Barauszahlung* of footnote 65; `todesfallbonus` is the *Todesfallbonus* of footnote 66; `dauerabkuerzung` is the accumulating system with the early maturity of footnote 67; `fonds` is the *Anlage in Fondsanteilen* of footnote 68; `erlebensbonus` is the accumulating system whose balance raises the *Ablauf* only, of footnote 69 | 8, 9 |
| `scenario_id` | str | Key into `surplus_rate_table.csv`: the declared-rate path | 3 (low), 14 (nil) |
| `rating_factor` | float | *Risikozuschlag* multiplier on the risk premium; 1.00 at standard rates [R5] | 14 (1.50) |
| `av_sur_pp_init` | EUR | *Überschussguthaben* carried at the valuation date | 10 |
| `bonus_si_init` | EUR | Bonus sum insured already bought (*Bonussystem*, in force) | — |
| `term_bonus_pp_init` | EUR | Accrued *Schlussüberschussanteil* carried at the valuation date; `term_bonus_pp(k_start())` | 10 |
| `pup_m` | int | The **first paid-up policy month**, counted from 1; 0 = never. The model counts the election in policy years, `bfz_year = (pup_m − 1) // 12`, 0 for 0: the **contractual, 1-based policy year** at whose end *Beitragsfreistellung* is elected; ≤ `duration_init` = already paid-up. Not a frame index: the election falls at the end of the 0-based policy year `bfz_year − 1` — month `12(bfz_year − 1) + 11` — so the contract is paid-up from policy year `bfz_year` onwards, policy month `12 · bfz_year + 1`. A month inside a policy year is computed as the election at the end of the year before, and a month of the first policy year, 1 to 12, as never | 11 (121), 12 (37) |
| `tariff_id` | enum {gemischt, termfix, teilauszahlung, verbunden, sterbegeld, erleben_brg, vl, kapitalisierung} | The tariff within the product class. Neutral value `gemischt` on every point. `verbunden` is the tariff of two lives, first or last death (footnotes 77, 78; `joint_life()`). `sterbegeld` is the lifelong death benefit, the term running to age 100 and the premiums to age 85, both read from the age at issue (footnote 79; `sterbegeld()`, `policy_term_m()`, `prem_term_m()`) | `termfix()`, `teil_plan()`, `joint_life()`, `sterbegeld()` |
| `tariff_generation` | enum {1942, 1967, 1987, 1994, 2000, 2002, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2012, 2013, 2014, 2015, 2017, 2018, 2022, 2025} | The tariff generation, a feature of its own and not derived from the year of issue by the model; it keys the DeckRV ceilings of `deckrv_table.csv`. Neutral value `2025` of the schema. On the shipped points it is derived from the *Beginnjahr* (decision of the owner, 2026-11-27): each point carries the youngest generation of `deckrv_table.csv` whose year is at or before its `issue_year`, `2025` on the points of issue 2027 and `2012` on points 10 and 24 (issue 2012); a schema point carries it from the point it descends from | none |
| `tariff_tier` | enum {einzel, kollektiv} | Individual or group tariff. `kollektiv` halves the Abschlusskosten, the Abschlussprovision and the Stückkosten (`tier_cost_share()`, "The Kollektivtarif"). Neutral value `einzel` on every point | `is_kollektiv()`, `tier_cost_share()` |
| `tariff_line` | enum {standard, basis, komfort, premium} | The line of the tariff, from basic to premium cover. Neutral value `standard` on every point | none |
| `layer` | enum {private, basis, riester, direct, reinsured} | The layer of old-age provision the contract belongs to. Neutral value `private` on every point | none |
| `pension_commitment` | enum {none, bolz, bzml} | The form of the occupational pension commitment behind a direct insurance. Neutral value `none` on every point | none |
| `net_tariff` | int, 0 to 1 | 1 for a *Nettotarif*, a tariff without acquisition commission: no acquisition cost of any kind, no *Zillmerung*, no surcharge and no commission, whatever the `sales_channel`; the administration loadings and expenses are unchanged (see "The net tariff"). Read by the Projection's `is_net_tariff()`. `1` on points 15 and 24, `0` on every other point | 15, 24 |
| `sales_channel` | enum {standard, makler, direkt} | The sales channel. On a net tariff (`net_tariff` = 1) the channel's acquisition cost and commission are not read at all (see "The net tariff"). `makler` carries the acquisition-cost split of "The makler acquisition cost" (40 ‰ of the *Beitragssumme*, 25 ‰ zillmered, 15 ‰ surcharged) and its commission (40 ‰ initially, 1,0 % renewal); `direkt` carries no one-off acquisition cost, no Zillmerung and no initial commission, but a running acquisition cost of 2,5 % of each premium over the premium term and the tariff's renewal commission (see "The direkt acquisition cost"); `standard` keeps the tariff's own cost and commission. Neutral value `standard` on every point otherwise | 15, 24 (makler, both overridden by `net_tariff` = 1, see "The net tariff"); none (direkt) |
| `collective_id` | enum {none, rahmen_a, rahmen_b} | Key of the group agreement the contract stands under. Neutral value `none` on every point | none |
| `surplus_group` | enum {standard, gruppe_a, gruppe_b} | Key of the surplus group of the contract. Neutral value `standard` on every point | none |
| `special_terms_id` | enum {none, sonder_a, sonder_b} | Key of special terms agreed for the contract. `sonder_a` waives the Stornoabzug on a surrender (section "The special terms (Sondervereinbarung `sonder_a`)"); `sonder_b` grants the *Kulanzgutschrift* at the *Ablauf* (section "The special terms (Sondervereinbarung `sonder_b`)"); any other value is refused. Neutral value `none` on every point but 15 and 24 | none |
| `benefit_exclusion_id` | enum {none, ausschluss_a, ausschluss_b} | Key of an agreed exclusion of benefits: a share of the deaths pays the *Rückkaufswert* instead of the death benefit, 10 % and 25 % (section "The agreed exclusion of benefits", `benefit_exclusion_table.csv`); any other value is refused. Neutral value `none` on every point but 15 and 24 | none |
| `contract_id` | str | The contract the slice belongs to; the policy reference where the contract has one slice. Here the point's `policy_id` | all, derived |
| `slice_no` | int ≥ 1 | Number of the slice within the contract, from 1. Neutral value `1` on every point | none |
| `slice_kind` | enum {stamm, dynamik, zuzahlung, nachversicherung, beitragserhoehung, uebertragung, versorgungsausgleich, zulage, verlaengerung, verrentung, entnahme_ausgleich, auffuellung, bonus} | What gave rise to the slice. Neutral value `stamm` on every point | none |
| `increment_basis` | enum {inception, current} | Whether an increase is priced on the basis at inception or on the current one. Neutral value `inception` on every point | none |
| `host_policy_id` | str, or `-` for empty | The policy a rider contract is attached to. Neutral value `-` on every point | none |
| `coinsurance_share` | number, above 0 to 1 | The share of the contract this carrier holds in a coinsurance. Its cash flows and balances enter at that share (the opening count `pols_if(t_start())` is the share times `pols_if_init()`, "The Mitversicherung"). Neutral value `1.0` on every point | `coinsurance_share()`, `pols_if()`, `pols_prem()` (termfix), `check_decrement_closure()` |
| `issue_month` | int, 1 to 12 | Calendar month of issue. Neutral value `1` on every point | none |
| `birth_year` | int ≥ 0 | Calendar year of birth of the insured life. Here `issue_year − issue_age` | all, derived |
| `birth_month` | int, 1 to 12 | Calendar month of birth of the insured life. Neutral value `1` on every point | none |
| `main_due_month` | int, 1 to 12 | Calendar month of the main premium due date. Neutral value `1` on every point | none |
| `contract_date_offset_m` | int | Months between the technical start and the contract date. Neutral value `0` on every point | none |
| `tax_start_year` | int ≥ 0 | Calendar year the contract counts from for tax purposes. Here the point's `issue_year` | all, derived |
| `lives` | int, 1 to 2 | Number of insured lives. Neutral value `1` on every point | `joint_life()` under `verbunden` (footnote 77) |
| `issue_age2` | int ≥ 0 | Age of the second life at issue, in years. Neutral value `0` on every point | `age2` under `verbunden` (footnote 77) |
| `birth_year2` | int ≥ 0 | Calendar year of birth of the second life. Neutral value `0` on every point | `mort_rate_table_of2` under `verbunden` (footnote 77) |
| `birth_month2` | int, 1 to 12 | Calendar month of birth of the second life. Neutral value `1` on every point | none |
| `sex2` | enum {M, F} | Sex of the second life. Here the point's `sex` | all, derived |
| `smoker2` | enum {-, N, R, N10, NN} | Smoker status of the second life. Neutral value `-` on every point | `mort_table_access2` under `verbunden` (footnote 77) |
| `joint_form` | enum {first, last, survivor} | How two lives are joined: benefit on the first death, on the last death or to the survivor. Neutral value `first` on every point; `first` and `last` are built under `verbunden`, `survivor` is not | `joint_life()`, `joint_last()` under `verbunden` (footnotes 77, 78) |
| `life2_alive_init` | int, 0 to 1 | 1 while the second life is alive at the valuation date, 0 otherwise. Neutral value `1` on every point; under `verbunden` it must be 1 | `joint_life()` under `verbunden` (footnote 77) |
| `occupation_class` | enum {standard, BG1, BG2, BG3, BG4, BG5} | Key of the occupation class. Neutral value `standard` on every point | none |
| `prem_form` | enum {regular, single, combined} | The premium form: regular, single or both combined. Neutral value `regular` on every point | none |
| `prem_gross_level_pp` | number ≥ 0 | The agreed level premium of a year per policy. `0.0` on every point: the premium follows from the benefit by the equivalence. A point that states a premium is computed on it, `prem_gross_level_pp()` returning it, and `check_equivalence()` has nothing to assert there. Read first by `prem_stated_pp()` | none |
| `prem_current_pp` | number ≥ 0 | The premium of a year as currently paid; 0 for the premium the model derives. Neutral value `0.0` on every point. Where `prem_gross_level_pp` is 0 and this is above zero, it is the *Bruttobeitrag* as it stands, in place of the equivalence (`prem_stated_pp()`, "The stated premium") | `prem_stated_pp()` |
| `prem_employer_share` | number, 0 to 1 | The share of the premiums the employer has financed. Neutral value `0.0` on every point | none |
| `premium_pattern_id` | enum {level, steigend_a, fallend_a} | Key of the premium pattern over the term. Neutral value `level` on every point but 18 and 24; `steigend_a` is half the level premium in the first five policy years, then a constant higher factor, see "The rising premium"; `fallend_a` is the mirror, a constant higher factor first and half the level premium in the last five policy years of the premium term, see "The falling premium"; no shipped point carries it | `premium_pattern()` (points 18 and 24 carry `steigend_a`, the only points that move) |
| `int_step_id` | enum {none, treppe_a, treppe_b} | Key of a stepped technical interest rate: `treppe_a` 0,5 pp lower in the first three policy years, `treppe_b` over the whole term, on a single premium of up to eight years only, see "The stepped Rechnungszins". Neutral value `none` on every point | `int_step_active()` (points 18 and 24 carry `treppe_a` on a level premium, inert) |
| `payout_plan_id` | enum {none, plan_a, plan_b} | Key of a plan of part payments by date and share. Neutral value `none` on every point. Read by the product only under `tariff_id` = `teilauszahlung` (`plan_a` implemented, footnote 75; `plan_b` implemented, footnote 76; no shipped point carries `plan_b`) | none |
| `benefit_schedule_id` | enum {konstant, linear_fallend, annuitaet_fallend_3pct} | Key of the schedule of the sum insured over the term. Neutral value `konstant` on every point | none |
| `benefit_scale_id` | enum {none, all_or_nothing, delib_std, bahr} | Key of the scale that gives the share of the benefit by degree. Neutral value `none` on every point | none |
| `death_benefit_form` | enum {sum, premium_refund} | The form of the death benefit before the annuity starts. Neutral value `sum` on every point | none |
| `risk_rider_sum` | number ≥ 0 | The sum insured of a term rider, paid on every death, at the tariff's death table as premium while the premium runs. Neutral value `0.0` on every point | `rider_prem_inst_pp()`, `rider_benefit_pp()`, `rider_end_mth()`, `premiums()` ("The Risikozusatz") |
| `rating_add_permille` | number ≥ 0 | Additive extra mortality in per mille of the sum a year: added to the second-order death rate and charged as a premium surcharge, see "The additive Risikozuschlag". Neutral value `0.0` on every point | `rating_add_rate()`, `rating_add_active(t)`, `rating_prem_pp(k)`, `mort_rate(t)`, `prem_pp(k)` |
| `rating_age_shift` | int | Age shift in years for a substandard risk: the death rates of the life, tariff and best estimate alike, are read at the attained age plus this shift, see "The age shift of a substandard risk". Neutral value `0` on every point but 18 (3 years) | `rating_age_shift()`, `rating_shift_at(t, purpose)`, `mort_table_access(sex_code)` |
| `rating_end_m` | int ≥ 0 | Last policy month with the rating; 0 for never ending. Ends the additive rate, and, where greater than 0, the factor `rating_factor` and the age shift `rating_age_shift` on the reserve, the surrender value and the best estimate (the premium stays rated), see "The end of the Risikozuschlaege". Neutral value `0` on every point | `rating_add_active(t)`, `rating_applies(t, purpose)`, `rating_factor_at(t, purpose)`, `rating_shift_at(t, purpose)` |
| `rating_kind` | enum {none, medical, occupation, both, unknown} | The reason for the rating. Neutral value `none` on every point | none |
| `accident_rider_sum` | number ≥ 0 | The sum insured of an accidental death rider. Neutral value `0.0` on every point | none |
| `di_waiver` | int, 0 to 1 | 1 where a waiver of premium on disability is insured, 0 otherwise. Neutral value `0` on every point | `di_waiver()`, `pols_waiver()`, `rider_prem_inst_pp()`, `rider_benefit_pp()`, `rider_end_mth()` ("The Beitragsbefreiung") |
| `di_rider_annuity` | number ≥ 0 | The annual annuity of a disability rider, paid on a claim to the end of the policy at 4 % of the annual annuity a year as premium. Neutral value `0.0` on every point | `pols_dis_annuity()`, `rider_prem_inst_pp()`, `rider_benefit_pp()`, `rider_end_mth()`, `net_cf()` ("The Berufsunfähigkeitsrente") |
| `ci_share` | number, 0 to 1 | The share of the sum paid early on a critical illness. Neutral value `0.0` on every point | `ci_benefit_pp()`, `pols_ci()`, `rider_agreed_other()`, `rider_prem_states()`, `riders()` ("Schwere Krankheit") |
| `care_rider_annuity` | number ≥ 0 | The annual annuity of a long-term care rider, paid on a care-dependency from attained age 60 at 2 % of the annual annuity a year as premium. Neutral value `0.0` on every point | `pols_care_annuity()`, `care_annuity_inc_m()`, `rider_prem_inst_pp()`, `rider_benefit_pp()`, `premiums()` ("The Pflege-Zusatz") |
| `survivor_rider_annuity` | number ≥ 0 | The annual annuity of a survivors' rider, paid after the death of the insured to the end of the policy; no premium of its own. Neutral value `0.0` on every point | `pols_survivor_annuity()`, `rider_benefit_pp()`, `rider_prem_states()` ("The Hinterbliebenenzusatz") |
| `surplus_use_next` | enum {ansammlung, bonus, beitragsverrechnung, bar, todesfallbonus, dauerabkuerzung, fonds, erlebensbonus}, or `-` for empty | The use of surplus from the switch month on. Neutral value `-` on every point | none |
| `surplus_switch_m` | int ≥ 0 | Policy month from which the use of surplus changes; 0 for never. Neutral value `0` on every point | none |
| `surplus_use_payout` | enum {none} | How the surplus is used while a benefit is paid. Neutral value `none` on every point | none |
| `bonus_res_pp_init` | number ≥ 0 | The reserve of the bonus per policy at the valuation date. Neutral value `0.0` on every point | none |
| `bonus_annuity_pp_init` | number ≥ 0 | The annual bonus annuity already allotted to a deferred annuity. Neutral value `0.0` on every point | none |
| `risk_bonus_pct` | number ≥ 0 | The bonus on the risk benefit in per cent of the sum insured per policy year, granted under `surplus_use` = `todesfallbonus` (footnote 66). Neutral value `0.0` on every point | footnote 66 |
| `bwr_key_init` | number ≥ 0 | The key by which valuation reserves are allotted, at the valuation date. Neutral value `0.0` on every point | `bwr_key_init()`, `bwr_key(t)`, `bwr_key_part_pp(t)` (section "The Bewertungsreserven on a key") |
| `sockel_pp_init` | number ≥ 0 | The base amount of the participation in the valuation reserves per policy at the valuation date, set against the allotment. Neutral value `0.0` on every point | none |
| `prem_status` | enum {paying, complete, paid_up, deferred, paused, arrears, waiver} | The premium side of the contract's status, read by the core's `prem_status_mth`, the state of a month, which `is_paid_up` and `prem_pp` ask (`docs/core.md`, "The status and the phases"). Here `paying` on every point | all, derived |
| `claim_status` | enum {none, call_phase} | The benefit side of the contract's status, the phases included. Neutral value `none` on every point | `call_active(t)` (`claim_status_mth(t)` = `call_phase` from the Stichtag on) |
| `av_pp_init` | number ≥ 0 | The account value or reserve per policy at the valuation date. Neutral value `0.0` on every point | none |
| `res_tariff_pp_init` | number | The reserve on the tariff basis per policy at the valuation date; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `res_claim_pp_init` | number ≥ 0 | The reserve of a benefit in payment per policy; 0 for the reserve the model computes. Neutral value `0.0` on every point | none |
| `prem_cum_pp_init` | number ≥ 0 | The premiums paid per policy up to the valuation date, the seed of the *aufgelaufene Beitragssumme* (section "The aufgelaufene Beitragssumme"). Neutral value `0.0` on every point | `prem_cum_pp(t)` |
| `topup_cum_pp_init` | number ≥ 0 | The top-ups paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `prem_rider_cum_pp_init` | number ≥ 0 | The rider premiums paid per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `wd_cum_pp_init` | number ≥ 0 | The withdrawals taken per policy up to the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_si_init` | number ≥ 0 | The paid-up sum insured per policy at the valuation date. Where the contract is *beitragsfrei* at the valuation date and this is above 0, it is the *beitragsfreie Versicherungssumme* the contract holds (see "The paid-up sum of a contract paid-up at the valuation date"). Neutral value `0.0` on every point | none |
| `paid_up_annuity_pp_init` | number ≥ 0 | The paid-up annual annuity at the valuation date. Neutral value `0.0` on every point | none |
| `paid_up_m_init` | int ≥ 0 | Months since the contract was made paid-up. Neutral value `0` on every point | none |
| `reinstate_count_init` | int ≥ 0 | Number of reinstatements up to the valuation date. Neutral value `0` on every point | none |
| `arrears_pp_init` | number ≥ 0 | The premium arrears per policy at the valuation date, set off against the benefit of every exit, together with the arrears accrued in the frame (see "The premium arrears (*Beitragsrückstand*)" and "Zahlungsverzug"). Neutral value `0.0` on every point | 20 (100.0), 24 |
| `deferred_prem_pp_init` | number ≥ 0 | The deferred premiums per policy still owed at the valuation date, the opening stock of the deferred premiums (see "The premium deferral (*Stundung*)"). Neutral value `0.0` on every point | `deferred_prem_bal_pp(t)`, `deferral_any()` |
| `deferral_m_left` | int ≥ 0 | Months the premium deferral still runs, read by the core's `prem_status_mth` through the product's `prem_status_raw`. Neutral value `0` on every point | none |
| `deferral_interest` | int, 0 to 1 | 1 where deferred premiums bear interest at the *Rechnungszins*, 0 otherwise (`deferral_interest()`). Neutral value `0` on every point | `deferral_rate_mth()` |
| `deferral_instalments_left` | int ≥ 0 | Months of repayment of deferred premiums still to come, on top of the premium; 0 for repayment in one amount (see "The premium deferral (*Stundung*)"). Neutral value `0` on every point | `deferral_instalments_left()`, `deferral_repay_end_mth()`, `deferral_repay_pp(t)` |
| `pause_m_left` | int ≥ 0 | Months the premium pause still runs. Neutral value `0` on every point | `pause_benefit_active()`, `pause_lost_by_year()` (see "The premium pause (*Beitragspause*)") |
| `pause_m_used_init` | int ≥ 0 | Months of premium pause already used. Neutral value `0` on every point | `pause_m_run()`, `pause_m_excess()` (see "The cap on the premium pause") |
| `pause_effect` | enum {benefit, term, reserve, fund, premium, guarantee_new_basis, guarantee_unchanged} | What a premium pause reduces or changes. Neutral value `benefit` on every point; `benefit`, `reserve` and `term` are built | `pause_effect()`, `pause_benefit_active()`, `pause_reserve_active()`, `pause_term_active()` |
| `loan_pp_init` | number ≥ 0 | The policy loan per policy at the valuation date. Neutral value `0.0` on every point | section "The policy loan" |
| `loan_rate` | number ≥ 0 | The interest rate of the policy loan. Neutral value `0.0` on every point | section "The policy loan" |
| `prem_deposit_pp_init` | number ≥ 0 | The premium deposit per policy at the valuation date (section "The premium deposit (*Beitragsdepot*)"). Neutral value `0.0` on every point; point 20 carries 1500 | `deposit_bal_pp(t)`, `deposit_draw_pp(t)` |
| `admin_res_pp_init` | number ≥ 0 | The reserve for administration expenses per policy at the valuation date, drawn first for the paid-up administration cost until used up (see "The paid-up administration cost"). Neutral value `0.0` on every point | none |
| `res_topup_pp_init` | number ≥ 0 | The strengthening of the reserve per policy at the valuation date. Neutral value `0.0` on every point | none |
| `acq_open_pp_init` | number ≥ 0 | The acquisition cost per policy not yet amortised; 0 for the amount derived from the duration. Neutral value `0.0` on every point but 20 and 24 (400 EUR) | 20, 24 (the open balance of "The open acquisition cost") |
| `acq_m_left_init` | int ≥ 0 | Months over which the open acquisition cost is still amortised. Neutral value `0` on every point but 20 and 24 (36 months) | 20, 24 |
| `dyn_objections_init` | int ≥ 0 | Number of indexation steps declined up to the valuation date. From 3 on no rise is made at any anniversary. Neutral value `0` on every point | `dyn_objections_init()`, `dyn_increase_year(k)` (section "The dynamic of the premium and of the sum") |
| `nv_count_init` | int ≥ 0 | Number of guaranteed insurability increases already taken. Neutral value `0` on every point | none |
| `nv_sum_used_init` | number ≥ 0 | The sum of guaranteed insurability increases already taken. Neutral value `0.0` on every point | none |
| `claims_count_init` | int ≥ 0 | Number of claims up to the valuation date. Neutral value `0` on every point | none |
| `transfer_in_pp_init` | number ≥ 0 | The capital transferred in from another provider per policy. Neutral value `0.0` on every point | none |
| `transfer_in_guar_pp_init` | number ≥ 0 | The guaranteed part of the capital transferred in per policy. Neutral value `0.0` on every point | none |
| `other_annuity_pp` | number ≥ 0 | The annual annuity from other contracts that counts towards a threshold. Neutral value `0.0` on every point | none |
| `manual_adj_pp_init` | number | A manual correction of the opening value per policy, added to the *Deckungskapital* at the valuation date and carried in it on the *Rechnungszins* (section "The manual correction of the opening reserve"). May be negative. Neutral value `0.0`; the shipped table carries `-50.0` on points 20 and 24, which this change makes live (both valued on an anniversary, `duration_m_init` 0 and 180). A non-zero value needs the valuation on an anniversary, `t_start() % 12 == 0` | `manual_adj_pp_init()`, `manual_adj_res_pp(k)`, `res_prem_pp(t)` at `t_start()` |
| `bfz_share` | number, 0 to 1 | The share of the contract made paid-up by the election `pup_m`; below 1 a partial *Beitragsfreistellung*, see "The partial Beitragsfreistellung". Neutral value `1.0` on every point. Point 21 carries `0.5` with no election (`pup_m` 0), so it is inert there | `bfz_share()`, `pu_share(k)` |
| `reinstate_m` | int ≥ 0 | Policy month of the reinstatement, counted from 1; 0 for never. The contract is premium-paying again and insured for the original sum from the first anniversary at or after that month, where it is *beitragsfrei* by its raw state (see "The reinstatement") | 21 (133, inert: no election) |
| `dyn_rate` | number ≥ 0 | The annual rate of the agreed indexation of the premium. Neutral value `0.0` on every point | core `dyn_rate()`, `dyn_active()`, `dyn_rate_year(k)` (section "The dynamic of the premium and of the sum") |
| `dyn_end_m` | int ≥ 0 | Last policy month with indexation, counted from 1; 0 for never ending. No rise at an anniversary `12 k` not below it. Neutral value `0` on every point | `dyn_end_m()`, `dyn_increase_year(k)` (section "The dynamic of the premium and of the sum") |
| `dyn_form` | enum {premium, benefit} | Whether the indexation is set on the premium or on the benefit. Neutral value `premium` on every point; both are built: `premium` raises the premium and buys the sums, `benefit` raises the sum and buys the premium with it | `dyn_form()`, `dyn_active()` |
| `dyn_step_form` | enum {annual, triennial} | The rhythm of the indexation steps. Neutral value `annual` on every point; `triennial` raises only at every third anniversary (`12 k`, k a multiple of 3) by `(1 + dyn_rate)^3 - 1` | `dyn_step_form()`, `dyn_increase_year(k)`, `dyn_rate_year(k)` (section "The dynamic of the premium and of the sum") |
| `topup_m` | int ≥ 0 | Policy month of the top-up, counted from 1; 0 for never. Neutral value `0` on every point | none |
| `topup_amount` | number ≥ 0 | The amount of the top-up. Neutral value `0.0` on every point | none |
| `topup_effect` | enum {term, benefit, fund, new_slice, prem_buyout, guarantee_new_basis, guarantee_unchanged} | What the top-up raises or changes. Neutral value `term` on every point | none |
| `nv_m` | int ≥ 0 | Policy month of the guaranteed insurability increase, counted from 1; 0 for never. Must open a policy year (`nv_m` - 1 a multiple of 12, `ValueError` otherwise). Neutral value `0` on every point | `nv_year()`, `nv_sum_pp(k)`, `nv_prem_extra_pp(k)` (section "The guaranteed insurability increase (*Nachversicherung*)") |
| `nv_sum` | number ≥ 0 | The sum of the increase, granted up to `nv_sum_run()`. Neutral value `0.0` on every point | `nv_sum_add_pp()`, `nv_sum_run()` (section "The guaranteed insurability increase (*Nachversicherung*)") |
| `nv_end_age` | int ≥ 0 | Age at which the guaranteed insurability ends: no increase where the attained age at `nv_m` is above it. Neutral value `0` on every point | `nv_year()` (section "The guaranteed insurability increase (*Nachversicherung*)") |
| `wd_m` | int ≥ 0 | Policy month of the withdrawal, counted from 1; 0 for never. Must open a policy year (`wd_m` - 1 a multiple of 12, `ValueError` otherwise). Neutral value `0` on every point | `wd_year()`, `wd_pp(t)` (section "The Entnahme") |
| `wd_amount` | number ≥ 0 | The amount of the withdrawal per policy, paid out of the *Deckungskapital*. Neutral value `0.0` on every point; a withdrawal is omitted where the sum left would fall below `wd_min_sum` (2 500 EUR) | `wd_amount()`, `wd_pp(t)`, `wd_share()` (section "The Entnahme") |
| `call_from_m` | int ≥ 0 | Policy month from which the benefit may be called (the *Abrufphase*, section "The call phase (*Abrufphase*)"); 0 for never. Neutral value `0` on every point | `call_active(t)`, `call_share(t)`, `call_value_pp(t)`, `lapse_rate(t)` |
| `extend_term_m` | int ≥ 0 | Months by which the term is extended. Neutral value `0` on every point | none |
| `extend_m` | int ≥ 0 | Policy month from which the extension holds; 0 for never. Neutral value `0` on every point | none |
| `annuitize_share` | number, 0 to 1 | The share of the *Ablaufleistung* handed over as *Verrentungskapital* and not paid (section "The annuitisation at the Ablauf (*Verrentung*)"). Neutral value `0.0` on every point | `annuity_capital_pp(t)`, hence `benefit_maturity_pp(t)` |
| `change_m` | int ≥ 0 | Policy month of an agreed change of the contract; 0 for never. Neutral value `0` on every point | `prem_freq_changes()` (footnote 64) |
| `prem_freq_next` | enum {annual, half_yearly, quarterly, monthly}, or `-` for empty | The premium payment frequency from the change month on, at the next policy-year start. Neutral value `-` on every point | `prem_freq_changes()`, `prem_freq_load_mth(t)` (footnote 64) |
| `prem_adj_m` | int ≥ 0 | Policy month of a premium adjustment; 0 for never. Neutral value `0` on every point | `prem_adj_year()`, `prem_adj_res_month_pp(t)` (section "The premium adjustment") |
| `prem_adj_factor` | number > 0 | The factor of the premium adjustment. Neutral value `1.0` on every point | `prem_adj_factor()`, `prem_adj_factor_k(k)` (section "The premium adjustment") |
| `transfer_in_m` | int ≥ 0 | Policy month of a transfer in from another provider; 0 for never. Neutral value `0` on every point | none |
| `transfer_in_amount` | number ≥ 0 | The amount transferred in. Neutral value `0.0` on every point | none |
| `transfer_out_m` | int ≥ 0 | Policy month of a transfer out to another provider; 0 for never. Neutral value `0` on every point | none |
| `transfer_allowed` | int, 0 to 1 | 1 where a transfer to another provider is allowed, 0 otherwise. Neutral value `1` on every point | none |
| `va_m` | int ≥ 0 | Policy month of a pension-rights split on divorce; 0 for never. Neutral value `0` on every point | none |
| `va_share` | number, 0 to 1 | The share split off. Neutral value `0.0` on every point | none |
| `va_origin` | int, 0 to 1 | 1 where the contract arose from a pension-rights split, 0 otherwise. Neutral value `0` on every point | none |
| `collective_exit_m` | int ≥ 0 | Policy month in which the contract leaves its group agreement; 0 for never. Acts only on a `kollektiv` point, from the month on: the individual tariff's maintenance cost and a premium re-struck at the exit year (product-spec.md footnote 128). Neutral value `0` on every point; an `einzel` point with a value is inert | `collective_exit_year()`, `maint_cost_share(t)`, `premium_change_m()` (section "The exit from the group agreement") |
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

The rows after the tariff's own columns are the common columns of the schema of the model points (`docs/vorbau.md`; `docs/core.md`, "The schema of the model points"): each of the ten model point tables carries them, the core checks every value against the schema when the table is read, and no formula reads them yet, except `int_step_id`, read by the stepped *Rechnungszins* of a single premium, and `acq_open_pp_init` and `acq_m_left_init`, read by the surrender value of an in-force point with an open acquisition cost ("The open acquisition cost of an in-force contract"), and `rating_age_shift`, read by the death tables of the life ("The age shift of a substandard risk"), and `paid_up_si_init`, read by the paid-up sum of a contract paid-up at the valuation date ("The paid-up sum of a contract paid-up at the valuation date"), and `arrears_pp_init`, set off against the benefits of an exit ("The premium arrears (*Beitragsrückstand*)"), and `deferred_prem_pp_init`, `deferral_interest` and `deferral_instalments_left`, read by the premium deferral and its repayment ("The premium deferral (*Stundung*)"). A row gives the allowed range and the neutral value every shipped point carries, or how the value is derived for the point. The tariff's own columns above them are described in the same form in `schema_columns.csv` of this folder, and the table carries exactly the columns the two descriptions name.

`sum_assured` and `death_ratio` are the two halves of the *gemischte Versicherung*, and the
*Mindesttodesfallschutz* [R12] [REG-R45] requires the death sum to be at least 50 % of the
*Beitragssumme* — a **model-point design constraint**, checked when the table is built, not a model
formula. `rechnungszins` is a contract term, not a market rate: fixed at conclusion and carried for the
whole term [REG-R14], which is why the in-force point carries 1,75 % and new business 1,00 %.

**The fourteen model points of the tariff.** Point 1 is the worked example's anchor; points 2 to 14 each exercise
something it does not. Every one satisfies the *Mindesttodesfallschutz* [R12] [REG-R45] and carries a
`rechnungszins` at or below the ceiling of its generation [REG-R15] (decision of 2026-11-26).

| # | What it adds | Key columns |
|---|---|---|
| 1 | **Anchor.** New-business *gemischte Versicherung*, level annual premium over the full term | M 37, term 25, `prem_term_m` 300, SI 50,000, ratio 1.00, annual, 1.00%, zillmered, `ansammlung`, `base` |
| 2 | *Einmalbeitrag* — the other premium form; the 25 ‰ *Zillmersatz* then buys almost nothing | as 1 with `prem_term_m` = **12** |
| 3 | *Abgekürzte Beitragszahlungsdauer*: premiums stop at 15, cover runs to 25; on the `low` scenario | as 1 with `prem_term_m` = **180**, `scenario_id` = `low` |
| 4 | Monthly, ***unecht*** — the 5 % *Ratenzahlungszuschlag* applies | `prem_freq` monthly, `unterjaehrig_form` **unecht** |
| 5 | Monthly, ***echt*** — a genuine monthly *Versicherungsperiode*, so **no** loading [R28] | `prem_freq` monthly, `unterjaehrig_form` **echt** |
| 6 | Half-yearly (2 % loading) | `prem_freq` half_yearly, unecht |
| 7 | Quarterly (3 % loading), female — the unisex-pricing pair with 1 | `prem_freq` quarterly, `sex` **F** |
| 8 | ***Bonussystem*** — pairs with 1 for the [R28] maturity/death asymmetry | `surplus_use` **bonus** |
| 9 | ***Beitragsverrechnung*** — the surplus reduces the *Zahlbeitrag* instead of a benefit | `surplus_use` **beitragsverrechnung** |
| 10 | **In force**, a 2012 cohort on a 1,75 % guarantee, opening at `k_start()` = 15 (`t_start()` = 180) with an *Überschussguthaben* and an accrued *Schlussüberschussanteil* | issue 2012, M 40, term 30, `duration_m_init` 180, `pols_if_init` 0.971217, `rechnungszins` **1.75%**, `av_sur_pp_init` 6,363.97, `term_bonus_pp_init` 85.04; `tariff_generation` **2012**, the generation of its *Beginnjahr*, whose ceiling is 1,75 %, so the point keeps to its ceiling (decision of the owner, 2026-11-27; until then it carried the neutral 2025, whose ceiling of 1,00 % it exceeded) |
| 11 | ***Beitragsfreistellung*** succeeding: premiums cease at the end of policy year 10 (`k` = 9, month 119), the contract stays in force | as 1 with `pup_m` = **121** |
| 12 | **Boundary.** *Beitragsfreistellung* **failing** the *Mindestversicherungsleistung*, so the election becomes a surrender at the end of policy year 3 — `k` = 2, and the whole cohort leaves in **month 35** [R3] | M 45, term 20, SI **6,000**, `pup_m` = **37** |
| 13 | **Non-*gezillmert*** — the § 169 floor is then slack and the three reserves coincide. **[std]**: all four retrieved wordings that state a method apply § 4 DeckRV *Zillmerung* [S7] [S9] [S18], so this point exercises the ceiling being a maximum rather than a market option anyone was observed taking | as 1 with `zillmer_on` = **0** |
| 14 | **Boundary.** Unequal sums, old entry, a *Risikozuschlag*, and zero declared surplus | M 55 smoker, term 12, SI 30,000, ratio **0.60**, `rating_factor` **1.50**, `scenario_id` **nil** |
| 15 | **Schema point: keys.** Descends from point 1 and is still computed as point 1: the columns of the group that a formula of the product reads take its values (`CARRIED_COLUMNS` in `tests/helpers.py`), and no formula reads the columns it sets | as 1 with `policy_id` = `DE-KLV-0015`, `tariff_line` = `komfort`, `pension_commitment` = `bolz`, `collective_id` = `rahmen_a`, `surplus_group` = `gruppe_a`, `benefit_exclusion_id` = `ausschluss_a` |
| 16 | **Schema point: contract and slices.** Descends from point 2 and is still computed as point 2: the columns of the group that a formula of the product reads take its values (`CARRIED_COLUMNS` in `tests/helpers.py`), and no formula reads the columns it sets; it states the contract, the slice number 1 and the kind `stamm` of point 2, a book of point 2's slice | as 2 with `policy_id` = `DE-KLV-0016`, `host_policy_id` = `DE-KLV-0002` |
| 17 | **Schema point: persons, ages and dates.** Descends from point 3 and is still computed as point 3: the columns of the group that a formula of the product reads take its values (`CARRIED_COLUMNS` in `tests/helpers.py`), and no formula reads the columns it sets | as 3 with `policy_id` = `DE-KLV-0017`, `issue_month` = `7`, `birth_month` = `9`, `main_due_month` = `7`, `contract_date_offset_m` = `6`, `tax_start_year` = `2026`, `birth_year2` = `1985`, `birth_month2` = `3`, `occupation_class` = `BG2` |
| 18 | **Schema point: benefit and premium.** Descends from point 4 and is still computed as point 4: the columns of the group that a formula of the product reads take its values (`CARRIED_COLUMNS` in `tests/helpers.py`), and no formula reads the columns it sets | as 4 with `policy_id` = `DE-KLV-0018`, `prem_employer_share` = `0.5`, `benefit_schedule_id` = `linear_fallend`, `benefit_scale_id` = `delib_std`, `death_benefit_form` = `premium_refund`, `rating_kind` = `medical` |
| 19 | **Schema point: surplus.** Descends from point 5 and is still computed as point 5: the columns of the group that a formula of the product reads take its values (`CARRIED_COLUMNS` in `tests/helpers.py`), and no formula reads the columns it sets | as 5 with `policy_id` = `DE-KLV-0019`, `bonus_annuity_pp_init` = `60.0`, `bwr_key_init` = `150.0` |
| 20 | **Schema point: status and in-force values.** Descends from point 6 and is still computed as point 6: the columns of the group that a formula of the product reads take its values (`CARRIED_COLUMNS` in `tests/helpers.py`), and no formula reads the columns it sets | as 6 with `policy_id` = `DE-KLV-0020`, `claim_status` = `call_phase`, `av_pp_init` = `5000.0`, `res_tariff_pp_init` = `4200.0`, `res_claim_pp_init` = `900.0`, `topup_cum_pp_init` = `1000.0`, `prem_rider_cum_pp_init` = `300.0`, `wd_cum_pp_init` = `500.0`, `paid_up_annuity_pp_init` = `480.0`, `paid_up_m_init` = `12`, `reinstate_count_init` = `1`, `res_topup_pp_init` = `950.0`, `dyn_objections_init` = `2`, `nv_count_init` = `1`, `claims_count_init` = `1`, `transfer_in_pp_init` = `8000.0`, `transfer_in_guar_pp_init` = `7000.0`, `other_annuity_pp` = `1200.0` |
| 21 | **Schema point: agreed future events.** Descends from point 7 and is still computed as point 7: the columns of the group that a formula of the product reads take its values (`CARRIED_COLUMNS` in `tests/helpers.py`), and no formula reads the columns it sets | as 7 with `policy_id` = `DE-KLV-0021`, `dyn_rate` = `0.03`, `dyn_end_m` = `240`, `dyn_form` = `benefit`, `dyn_step_form` = `triennial`, `nv_m` = `73`, `nv_end_age` = `50`, `wd_m` = `85`, `wd_amount` = `2000.0`, `extend_term_m` = `60`, `extend_m` = `229`, `prem_adj_m` = `37`, `prem_adj_factor` = `0.9`, `transfer_in_m` = `25`, `transfer_in_amount` = `8000.0`, `transfer_out_m` = `145`, `transfer_allowed` = `0`, `va_m` = `97`, `va_share` = `0.5`, `va_origin` = `1`, `collective_exit_m` = `109` |
| 22 | **Schema point: annuity and benefit phase.** Descends from point 8 and is still computed as point 8: the columns of the group that a formula of the product reads take its values (`CARRIED_COLUMNS` in `tests/helpers.py`), and no formula reads the columns it sets | as 8 with `policy_id` = `DE-KLV-0022`, `ret_age` = `67`, `deferment_period_m` = `120`, `ret_month` = `7`, `ret_age_earliest` = `62`, `ret_age_latest` = `72`, `ret_shift_m` = `-12`, `rf_guar_pp` = `27.5`, `rf_guar_share` = `0.5`, `rf_form` = `guar_only`, `rf_int` = `0.0125`, `rf_clause` = `trustee`, `rf_reduced` = `1`, `annuity_guar_pp` = `1800.0`, `guarantee_period_m` = `60`, `guarantee_period_m_next` = `180`, `annuity_death_form` = `capital_less_annuity`, `annuity_term_m` = `240`, `annuity_freq` = `quarterly`, `annuity_freq_next` = `annual`, `annuity_timing` = `arrears`, `annuity_esc_rate` = `0.01`, `survivor_share` = `0.6`, `annuity_pp_init` = `2400.0`, `annuity_sur_pp_init` = `120.0`, `annuity_sur_guar_pp_init` = `60.0`, `annuity_duration_m_init` = `24`, `guarantee_m_left_init` = `36`, `annuity_paid_cum_pp_init` = `4800.0`, `capital_conv_pp_init` = `60000.0`, `payout_arrears_pp_init` = `200.0`, `overpaid_pp_init` = `100.0`, `cover_end_age` = `65`, `prem_end_age` = `60`, `karenz_m` = `6`, `karenz_m_left_init` = `3`, `claim_duration_m_init` = `18`, `claim_pending_m_init` = `4` |
| 23 | **Schema point: funds and guarantee.** Descends from point 9 and is still computed as point 9: the columns of the group that a formula of the product reads take its values (`CARRIED_COLUMNS` in `tests/helpers.py`), and no formula reads the columns it sets | as 9 with `policy_id` = `DE-KLV-0023`, `fund_units_init` = `50.0`, `fund_id` = `fonds_a`, `fund_alloc_id` = `mix_a`, `fund_alloc_next_id` = `mix_b`, `fund_switch_m` = `61`, `rebalancing` = `1`, `glide_rule_id` = `standard`, `units_guard_init` = `20.0`, `unit_price_guard_init` = `102.0`, `guar_level` = `0.8`, `guarantee_base` = `savings`, `guarantee_scope` = `surrender`, `guar_capital_pp` = `30000.0`, `lockin_pp_init` = `1000.0`, `lockin_rule` = `annual` |
| 24 | **Schema point: all nine groups together.** Descends from point 10 and is still computed as point 10: every column that a formula of the product reads takes its value (`CARRIED_COLUMNS` in `tests/helpers.py`), and no formula reads the columns it sets | as 10 with `policy_id` = `DE-KLV-0024` and every column that points 15 to 23 set, each with the value it has there, but `host_policy_id` = `DE-KLV-0010`, `tax_start_year` = `2011` |

**The points of the schema build.** Points 15 to 24 were added by the schema build (`docs/vorbau.md`, stage A5). Each descends from one of the points 1 to 10: it carries that point's value in every column a formula reads, a `policy_id` of its own, and values that are not neutral in the new columns of one group of the schema of the model points (`docs/core.md`, "The schema of the model points"), columns the core checks and no formula reads. Its computation is therefore still that of the point it descends from. The rules of phase B made formulas of this product read 67 of the new columns (the keys `tariff_id`, `sales_channel`, `net_tariff`, `special_terms_id` and others, the slice and the coinsurance share, the second life, the riders and the substandard terms, the surplus switch, the in-force stocks, the agreed events); on 2026-11-27 they were moved into `CARRIED_COLUMNS` (`tests/helpers.py`) and the schema points set right, so each schema point takes these columns from its point of descent and is computed as it again. Where a section below says that a schema point carries a value in one of these columns (points 15 and 24 the tariff termfix, the makler, the net tariff and `sonder_a`, point 16 the coinsurance share and slice 2, point 18 the riders and the age shift, point 19 the surplus switch, point 20 the in-force stocks, point 21 the agreed events), it describes the table before that day; the tests of these rules run them on scratch copies. The values left in the new columns are settings of the build, each chosen within its column's range alone: they need not fit one another or the tariff, and the commit that first computes a column has to set the point right.

---

## State variables

| Variable | Description | Updated |
|---|---|---|
| `pols_if(t)` | Policies in force at the **start** of **month** `t`; `pols_if(t_start()) = coinsurance_share() · pols_if_init()` (1 · `pols_if_init()` on every shipped point). `pols_if_at(t, timing)` gives `"BEF_DECR"` / `"AFT_DEATH"` / `"AFT_DECR"` | monthly decrements |
| `res_pp(k)` | Guaranteed *Deckungskapital* per policy at the **start** of **policy year** `k`, on the first-order basis. `res_pp_at(k, timing)` gives `"BEF_PREM"` / `"AFT_PREM"` / `"AFT_INT"` | annual, prospective, with a roll-forward check |
| `av_sur_pp(k)`, `bonus_si_pp(k)` | *Überschussguthaben* per policy at the start of **policy year** `k`, nil unless `surplus_use = ansammlung`, with `av_sur_pp_at(k, timing)` and `av_sur_at(k, timing)` per the house convention for a *verzinsliche Ansammlung* side account — library-wide `av_pp` is the **principal** balance, which in this product is the reserve `res_pp` and not an account; and the bonus sum insured bought out of surplus, nil unless `surplus_use = bonus` | annual recursion |
| `term_bonus_pp(k)` | Accrued *Schlussüberschussanteil* at the start of **policy year** `k`, payable at the *Ablauf* in full and on death and surrender in the share `term_bonus_pay_share` (a third of the term, at most ten years, then pro rata; footnote 111); `term_bonus_pp(k_start()) = term_bonus_pp_init()`; for generations 1942, 1967 and 1987 the accrual of each completed year is 3 ‰ of the *Versicherungssumme* (`term_bonus_ssum_rate`), not `term_rate` on the reserve | annual accrual |
| `*_close_pp(t)` | The four balances above — and the § 169 value — **standing at the end of month `t`**: the year's own closing figure in an anniversary month, and the one struck at the last anniversary otherwise. What a mid-year exit is actually paid | derived, monthly |
| `is_paid_up(k)` | Whether the contract is *beitragsfrei* at the start of **policy year** `k`; true from `k = bfz_year` onwards, the election falling at the end of policy year `bfz_year − 1` | set once, at the `bfz_year` election |
| `bfz_si_pp` | *Beitragsfreie Versicherungssumme* bought at the *Beitragsfreistellung*, or 0 where the *Mindestversicherungsleistung* test fails and the election became a surrender | once per model point |

There is **no** unit fund, **no** policyholder account fed by premium and **no** partial-withdrawal
ledger. The *Überschussguthaben* is a genuine account fed by declared surplus alone, and § 341f HGB
confirms the separation from the other direction: the *Deckungsrückstellung* is formed **excluding
*verzinslich angesammelte Überschussanteile*** [REG-R54].

---

## Assumption inputs

**The external CSVs.** Every input is a plain UTF-8 CSV in the model folder's **parent**, read once per
model by a reader cells in `Data` — the `annuallife/TradLife_A` layout, not `basiclife/BasicTerm_S`'s
embedded IOSpec. Every file but `model_point_table.csv` carries a final **`provenance`** column, one tag
per row: delib's second ruling, machine-checked.

| File | Index columns | Value columns |
|---|---|---|
| `model_point_table.csv` | `point_id` | the 204 further columns of the table above, the tariff's 22 attributes and the common columns of the schema (exempt from `provenance`) |
| (no file) the table `dav2008t_proxy` of the core's table factory, chosen by `mort_table` in `param_tariff_type.csv`, from generation 2008 on `dav2008t_r_proxy` for a smoker and `dav2008t_nr_proxy` for a non-smoker, chosen by `mort_r_table` and `mort_nr_table` in `param_tariff_type.csv` and read by the Projection's `mort_table_access`; the table `adst1924_proxy` for generation 1942, `adst1960_proxy` for generation 1967, `st1986_proxy` for generation 1987 and `dav1994t_proxy` for generations 1994, 2000, 2004 and 2007, chosen by `mort_table` in `param_keyed.csv` | `sex`, attained age | the first-order death rate, `tables.q`, read at the attained age plus the model point's `rating_age_shift` (0 but for point 18); the parameters and their `provenance` are rows of `core/Core/Data/param_tables.csv` |
| `lapse_table.csv` | `policy_year` (**1-based label**, read as `policy_year(t) = t + 1`) | `lapse_rate`, `stornoabzug_rate`, `provenance` |
| `surplus_rate_table.csv` | `scenario_id`, `policy_year` (**1-based label**, read as `t + 1`) | `decl_rate`, `term_rate`, `ans_rate`, `provenance` |
| `prem_freq_table.csv` | `prem_freq` | `instalments`, `prem_freq_load`, `provenance` |
| `deckrv_table.csv` | `generation` (the tariff generation) | `hoechstrechnungszins`, `hoechstzillmersatz`, `provenance` |
| `param_tariff_type.csv` | `item` | `value`, `basis`, `provenance` of the tariff-type parameters, the tariff loadings and the expense basis among them; the statutory items `surr_spread_years` and `suicide_years` are in the core file `core/Core/Data/param_core.csv`; `uv run python tools/params.py kapitallebensversicherung` lists every item the tariff reads with its value, layer, basis and provenance |

`param_tariff_type.csv` deliberately carries the **first-order tariff loadings and the second-order expense
assumptions on the same level**, because the difference between them *is* the *Kostenüberschuss*, and
`deckrv_table.csv` carries both DeckRV ceilings — § 2's *Höchstrechnungszins* and § 4's
*Höchstzillmersatz* — keyed by the tariff generation, both being fixed at conclusion for the generation
of the contract and travelling with it for its whole term [REG-R14] [REG-R15] [REG-R16]. The file has one row
per generation of the list; the generations without a rate of their own take the rate of the next older one. The scalars that are not tables are rows of `param_tariff_type.csv`, and the
statutory terms (`surr_spread_years`, `suicide_years`) items of the core file `core/Core/Data/param_core.csv`,
all read by the common core's loader; their values and tags are in this section (the two behaviour modules are not built, their unread switches removed);
`uv run python tools/params.py kapitallebensversicherung` lists every item the tariff reads with its value, layer, basis and provenance.

Three classes. Class (a) is contractual or statutory and is cited; class (b) is the insurer's current
discretionary declaration, revisable annually and capable of being zero [S3] [S9]; class (c) is the
modeller's view of experience. The split is the German ***Rechnungsgrundlagen erster und zweiter
Ordnung*** distinction wearing different clothes [REG-R47]: (a) is the first-order basis, which fixes
the *Bruttobeitrag* and the guaranteed benefits — the numbers the contract states — while (c) is the
second-order basis, which drives the projection, and (b) is the output of the insurer's policy for
distributing the wedge between them.

### (a) Contractual / guaranteed elements (cited)

| Input | Value | Basis |
|---|---|---|
| *Rechnungszins* `rechnungszins` | Model-point column; 1.00% for new business from 1 January 2025, the rate at conclusion otherwise; at most the ceiling of the point's generation | [R7] [R15] [REG-R14] [REG-R15] |
| *Zinstreppe* `int_step_id` | A single premium of up to 8 years (`int_step_max_term`) on `treppe_a`: the *Rechnungszins* 0,5 pp lower (`int_step_drop`) in the first 3 policy years (`int_step_a_years`); on `treppe_b`: 0,5 pp lower over the whole term; every other point at the contract's rate | **[std]**, decision of 2026-11-26 (task Zinstreppe); see "The stepped Rechnungszins" |
| *Höchstrechnungszins* ceiling by generation | `1942` and `1967` 3.00%; `1987` 3.50%; `1994` 4.00%; `2000` 3.25%; `2004` 2.75%; `2007` and `2008` 2.25%; `2012` and `2013` 1.75%; `2015` 1.25%; `2017` 0.90%; `2022` 0.25%; **`2025` 1.00%**; the generations between take the rate of the next older one | [REG-R15] as the basis of the rates; the generation basis and the rates **[std]**, decision of 2026-11-26 (1) |
| *Höchstzillmersatz* ceiling by generation | **40 ‰** of the *Beitragssumme* up to generation 2013, **25 ‰** from generation 2015 (generation 2014 takes 40 ‰ from 2013); **35 ‰ of the *Versicherungssumme*** for generations 1942, 1967 and 1987 (`zillmer_base_sum` = 1 in `deckrv_table.csv`, decision of 2026-11-26); the rate of the generation applies for the whole term | [R7] [S15] [REG-R16] [REG-R20] |
| *Zillmersatz* `load_acq_bsum_once` and `load_acq_ssum_zill` | 25 ‰ of the *Beitragssumme*, at the ceiling, for a generation from 2015; **40 ‰** for a generation before 2015 (1942 to 2014), at its ceiling, the value of `param_keyed.csv` (decision of 2026-11-26). For 1942, 1967 and 1987 the Zillmer amount is `load_acq_ssum_zill` = 35 ‰ of the *Versicherungssumme* instead; their premium acquisition load (`load_acq_bsum_once`, 40 ‰ of the *Beitragssumme*) and the initial commission are unchanged | ceiling [R7] [REG-R16]; the level **[std]**, `product-spec.md` (15) |
| Premium form and frequency | Level *Bruttobeitrag* over the *Beitragszahlungsdauer*, in advance, ceasing on death [S7], on *Beitragsfreistellung* [R3] and at the end of the *Beitragszahlungsdauer*; *Ratenzahlungszuschlag* 2% half-yearly, 3% quarterly, 5% monthly, applied **only** to `unterjaehrig_form = unecht` | [S3] [S7] [R3] [R28] [R28-family]; single loading values **[std]** |
| The two benefits | *Erlebensfallleistung* `sum_assured` at the *Ablauf* if the insured is then alive; *Todesfallleistung* `sum_assured × death_ratio` on death before it — each plus the accumulated surplus and the accrued *Schlussüberschussanteil* | [S7] [S11] [R1] [R18-family] |
| *Rückkaufswert* | The *Deckungskapital* on the *Rechnungsgrundlagen der Prämienkalkulation*, at the **end of the current *Versicherungsperiode***, floored on *Kündigung* by the five-year-spread *Mindestrückkaufswert*, less a *vereinbart*, *beziffert* and *angemessen* *Stornoabzug*, plus the *Überschussguthaben*; for generations 1942, 1967 and 1987 zero until three annual premiums are paid (decision of 2026-11-26, `surr_gate_prem_years`) | [R2] [R22] [R24] [REG-R28]; even-spread reading **[std]** (2); the gate **[std]** |
| *Beitragsfreistellung* | At the end of the current *Versicherungsperiode*, **if** the *Mindestversicherungsleistung* is reached; otherwise the insurer pays the § 169 value and the election **becomes a surrender**. The paid-up sum is computed on the § 169 value | [R3] [REG-R28] |
| *Selbsttötung* | Within three years of conclusion the insurer is *leistungsfrei* but **must pay the *Rückkaufswert* including *Überschussanteile*** — a benefit **substitution**, not a forfeiture | [R4] [REG-R26] |
| Surplus allocation base and timing | A percentage of the *Deckungskapital* — "in Prozent des maßgeblichen Deckungskapitals" [S7], the reserve "um ein Jahr mit dem Rechnungszins abgezinst" [S18], booked into the *Deckungskapital* at each *Bilanztermin*, 31 December [S9]. **Entitlement timing varies across carriers**: none at [S9], a one-year *Wartezeit* at [S18], three years at [S7] tariff group A and [S3]; the model takes the shortest, which is **[std]** | [S7] [S18] [S9] [S3] [R1] |
| *Beteiligung an den Bewertungsreserven* | Half of the amount determined on termination, but only to the extent it exceeds the *Sicherungsbedarf*. **Zero in the base run, and zero for a contract whose *Rechnungszins* is above 2,0 %** (footnote 72, "The Sicherungsbedarf cap") | [R1] [R8] [REG-R9] [REG-R24]; zero **[std]** |

1. The ceilings are keyed by the generation of the contract, not by its year of issue, so a contract
   of the generation `1994` carries 4,00 % whatever its year of issue and the mid-year split of 1994 and
   2000 in the published history [REG-R15] does not arise in the model. The rates by generation are the
   decision of 2026-11-26 **[std]**; the history of the years they were taken from is cited, not read.
2. § 169 Abs. 3 VVG's "gleichmäßige Verteilung … auf die ersten fünf Vertragsjahre" [R2] is implemented
   as a **straight-line** amortisation of `zillmer_amount` in five equal instalments; the alternative
   reading — a five-year *Zillmerung* — gives a slightly lower floor at durations 1 to 4 and the same
   value from duration 5, and is pitfall 5.

### (b) Insurer-discretionary current elements (snapshot; revisable annually, and may be zero)

| Input | Base value | Basis |
|---|---|---|
| Declared *laufende Verzinsung* `decl_rate` | **2.70% p.a., level**, whence the derived `zins_ueberschuss_rate = max(0, decl_rate − rechnungszins)` = 1.70% on the anchor cell — **never an input and never added on top of the guarantee** (pitfall 1) | Allianz's **2025** declaration for "die klassischen Lebens- und Rentenversicherungen", i.e. a combined book, reported by the trade press [R26] — **the three Allianz pages state no declared rate at all** [S11], and no carrier in this corpus publishes one for an endowment book; the retrieved named-carrier band is 2.25%–2.80% [R26]; level-forever **[std]** (3); derivation [REG-R53] |
| *Schlussüberschussanteilsatz* `term_rate` | **0.40% p.a.** of the *Deckungskapital*, accrued and paid at the *Ablauf* and on death; **not** read for generations 1942, 1967 and 1987, which accrue 3 ‰ of the *Versicherungssumme* per completed policy year (`term_bonus_ssum_rate`, decision of 2026-11-26) | **[std]** (4) — **no rate of any kind was established** (gap 1) |
| *Ansammlungszinssatz* `ans_rate` | **a rule, not a table cell** (decision of 2026-11-27): the *Gesamtverzinsung* (`decl_rate` plus the terminal `term_rate`, the latter not for generations 1942, 1967 and 1987) less `ans_rate_margin` = **0.20 pp**, and never below the *Rechnungszins* of the year; **2.90% on the base path** before the floor. The column `ans_rate` of `surplus_rate_table.csv` is no longer read (section "The Ansammlungszins (`ans_rate`)") | mechanism [R28]; the § 28 RechVersV disclosure names the rate as a published quantity [REG-R54]; the margin and the floor are the task's, the construction **[std]** (5) |
| Scenarios `low` / `nil` | `low`: `decl_rate` 1.20%, `term_rate` 0.10%. `nil`: all three **0.00%** | `nil` rests on the sourced statement that the surplus "may also be zero euros" [S9]; both scenarios **[std]** |
| *Stornoabzug* `stornoabzug_rate` (generations 1994 to 2007: `stornoabzug_risk_rate` = 10 ‰ of the *riskierte Kapital*, section "The Stornoabzug on the risk capital") | 10% of the guaranteed value in years 1–5, 7.5% in 6–10, 5% in 11–15, 2.5% from 16 | **three carrier schedules on three bases**: 0–20% of the *Deckungskapital*, decaying to nil over the last ten years, sub judice [S3] [R22] [R30]; 50 € + 0,15% of premiums × years remaining [S9]; 100 € + 0,2% of (sum insured − reserve) [S18]; schedule **[std]** |
| *Bewertungsreserven* rate `bwr_rate` | **0.00%**, a row of `param_tariff_type.csv`; `bwr_rate_eff` is zero above a *Rechnungszins* of `bwr_rechnungszins_cap` = **2.00%** (a second row of the same file) | [R1] [R8] [REG-R9]; zero **[std]**; the cap is a task decision of 2026-11-27 |

3. Level for the whole projection is a modelling choice, not a forecast: the corpus supports a
   **direction** — about one in three insurers raised the rate for 2026, Allianz did not, the caution
   attributed to remaining *stille Lasten* [R25] [R26] — and no path, so two alternative paths ship as
   scenarios and the sensitivity is exercisable rather than argued.
4. **Nothing in the corpus fixes a terminal-bonus level, for any insurer, in any year** (gap 1). 0.40 %
   p.a. on the *Deckungskapital* makes the terminal share a visible but clearly secondary part of the
   maturity benefit; it is paid at the *Ablauf* in full and, from a third of the term on (at most ten years) and pro rata,
   on death and surrender (`product-spec.md`, footnotes 12 and 111).
5. The Ansammlungszins is struck as the *Gesamtverzinsung* less 0.20 pp and never below the
   *Rechnungszins* (decision of 2026-11-27, `product-spec.md`, footnote 110), not as a sourced rate. On the base
   path it stays above the guarantee, so `ans_rate > rechnungszins` and **the *verzinsliche Ansammlung*
   out-accumulates the *Bonussystem* at maturity while the *Bonussystem* pays more on an early death** — the
   asymmetry [R28] records (pitfall 15). On the `nil` path the floor binds and the asymmetry is gone there.
   Setting `ans_rate = rechnungszins` everywhere would destroy it.

### (c) Behavioural / experience assumptions (the modeller's view)

**Every input in this class is [std].** No German insurer publishes a mortality basis, an expense
loading, a commission scale or a lapse rate for this product, and the DAV tables are not public.

**Mortality — two bases, one table.** The first-order basis is `dav2008t_proxy` (for the generations from 2008 on,
split by smoker status into `dav2008t_nr_proxy` and `dav2008t_r_proxy`, see "Generations from 2008 split by smoker
status"), a **[std] Makeham-form
proxy** of the core's table factory, sex-specific, ages 0 to 120, which the tariff chooses in the row
`mort_table` of `param_tariff_type.csv` (`docs/core.md`, "The table factory"); the product ships no
mortality file, and the table's parameters are rows of `core/Core/Data/param_tables.csv`:

```
q(M, x) = 0.00022 + b_M · 1.10^x          b_M = 2.8820182383e-05, fixed by the anchor below
q(F, x) = 0.00016 + b_F · 1.10^x          b_F = 2.1653029589e-05 = b_M · 1.10^(−3), a three-year setback
```

**The anchor is `q(M, 37) = 0.0012`**, which fixes `b_M` and makes the worked example reproduce; `b_M`
stands to eleven significant digits, so the table's rate at 37 is 0,0012 to 5e-15. Until the tariff's
switch to the table factory the rates were a file of this folder, the same law written to twelve
decimals; the table's rates differ from the file's by at most 6.1e-12, and the results moved within
rounding. The rate is capped at 1 from age 110 for a man and 113 for a woman and is 1 at the closing
age 120; where the table rate is 1 the best estimate is 1 too, not 0,75. No shipped point reaches 110.

**Generation 1942 has its own table.** Its contracts take `adst1924_proxy`, the **[std] Makeham-form
proxy** of the Allgemeine Deutsche Sterbetafel 1924/26 for men, from `param_keyed.csv` (decision of
2026-11-26), in place of `dav2008t_proxy`:

```
q(M, x) = 0.00066 + b_M · 1.1^x           b_M = 8.646054715e-05
q(F, x) = 0.00066 + b_F · 1.1^x           b_F = 8.646054715e-05
```

Its values are Setzungen; the women's entries are set equal to the men's, so both sexes stand on the
same law, ages 0 to 120, closed at 121.

**Women of generation 1942 are priced, reserved and projected at 70 % of the men's rate.** The item
`mort_female_discount` of `param_keyed.csv` is **0,30** for generation 1942 (decision of 2026-11-26): a woman's
death rate is taken as `(1 − 0,30) · q(M, x)`, the **men's** rate of the same table at the same age, not her
own table entry. It applies in both bases, so the discount reaches premium, reserve and projection alike:

```
q₁(F, x) = 0,70 · q₁(M, x)                     tariff rate, prices and reserves (generation 1942)
mort_rate_base(F, t) = 0,70 · mort_rate_table(M, age(t))    decrement base, projection
mort_rate(t) = mort_rate_base(t) × mort_be_factor            best estimate, factor 0,75 as for every table
```

Every other generation carries `mort_female_discount` = 0 (the default in `param_tariff_type.csv`), and the
women of those generations keep their own table entry. The discount is a Setzung **[std]**: no source fixes a
gender differential for the generation, and 30 % is the level the decision chose. Because the women's entries of
`adst1924_proxy` equal the men's, the discount is the only difference between the sexes of this generation.

**Generation 1967 has its own table too.** Its contracts take `adst1960_proxy`, the **[std] Makeham-form
proxy** of the Allgemeine Deutsche Sterbetafel 1960/62 for men, from `param_keyed.csv` (decision of
2026-11-26), in place of `dav2008t_proxy`:

```
q(M, x) = 0.00044 + b_M · 1.1^x           b_M = 5.764036477e-05
q(F, x) = 0.00044 + b_F · 1.1^x           b_F = 5.764036477e-05
```

Its values are Setzungen as well; the women's entries are set equal to the men's, ages 0 to 120, closed
at 121.

**Women of generation 1967 are priced, reserved and projected on the men's rate, and their premium is
reduced by a flat 1,5 %.** The women's entries of `adst1960_proxy` are the men's numbers, so a woman of
generation 1967 takes `q(M, x)` on the table with no further step; `mort_female_discount` therefore stays
**0** for this generation (the default of `param_tariff_type.csv`, no row in `param_keyed.csv`). The
premium is a different matter. The item `prem_female_reduction` of `param_keyed.csv` is **0,015** for generation
1967 (decision of 2026-11-26), and it is read only for a woman:

```
B_F = 0,985 · B_eq                  Bruttobeitrag of a woman of generation 1967 (charged)
B_eq = (tariff_benefit_pv + γ·SE·a_n) / ((1 − β − δ)·a_m − α·m)     the equivalence premium (for a makler contract the denominator carries the surcharge term of "The makler acquisition cost"; for a direkt contract δ = 2,5 % is the running acquisition cost of "The direkt acquisition cost", else δ = 0)
```

`B_eq` is the premium the first-order equivalence strikes; the equivalence and the loadings `α`, `β`, `γ` stay on
it, so the `alpha` charge in the equivalence is `α · B_eq · m`. The reduction is a **price concession** on top of
it: it lowers the charged premium, the `Beitragssumme` (`B · m`, the base of the commission) and the premium
cash flows, but it does **not** reach the reserve, which rolls forward on the net premium
`P^n = tariff_benefit_pv / tariff_annuity` and the Zillmer premium built on it. Men and women of the other
generations are untouched, and no shipped model point is of generation 1967. The 1,5 % is a **[std]** Setzung
without a source. Pitfall 17's sex rule is not affected: for a generation from 2013 on `sex` still does not enter
the premium at all.

**Generation 1987 has its own table too.** Its contracts take `st1986_proxy`, the **[std] Makeham-form
proxy** of the Sterbetafel 1986 for men and women, from `param_keyed.csv` (decision of 2026-11-26), in
place of `dav2008t_proxy`:

```
q(M, x) = 0.000308 + b_M · 1.1^x          b_M = 4.034825534e-05
q(F, x) = 0.0002156 + b_F · 1.1^x         b_F = 2.824377874e-05
```

Its values are Setzungen; the women's entries stand at 0,7 of the men's, the same ratio in the constant
and in the factor, ages 0 to 120, closed at 121.

**Generations 1994, 2000, 2004 and 2007 have their own table too.** Their contracts take `dav1994t_proxy`,
the **[std] Makeham-form proxy** of DAV 1994 T, from `param_keyed.csv` (decision of 2026-11-26), in place of
`dav2008t_proxy`:

```
q(M, x) = 0.000264 + b_M · 1.1^x          b_M = 3.458421886e-05
q(F, x) = 0.0001848 + b_F · 1.1^x         b_F = 2.42089532e-05
```

Its values are Setzungen; the women's values stand at 0,7 of the men's, the same ratio in the constant
and in the factor, ages 0 to 120, closed at 121. Every generation but 1942, 1967, 1987, 1994, 2000, 2004 and 2007
keeps `dav2008t_proxy`, and no shipped point carries generation 1942, 1967, 1987, 1994, 2000, 2004 or 2007. The rest of this section, the blend, the decrement and the factor 0,75,
applies to the table of the contract unchanged.

**Generations from 2008 split by smoker status.** From generation 2008 on the death table of a life depends on
its smoker status, in the tariff rate and in the best estimate alike (decision of 2026-11-26). A smoker (`R`) is
priced, reserved and projected on `dav2008t_r_proxy`, a non-smoker (`N`) on `dav2008t_nr_proxy`, chosen by the
items `mort_r_table` and `mort_nr_table` of `param_tariff_type.csv`, both tables of
the core's table factory, the parameters rows of `core/Core/Data/param_tables.csv`:

```
q_NR(M, x) = 0,8 · q(M, x)      q_NR(F, x) = 0,8 · q(F, x)        dav2008t_nr_proxy, 0.8 of dav2008t_proxy
q_R(M, x)  = 1,76 · q(M, x)     q_R(F, x)  = 1,76 · q(F, x)       dav2008t_r_proxy, 2,2 times the NR table
```

where `q(M, x)`, `q(F, x)` are the `dav2008t_proxy` rates above: the constant and the factor of each proxy are
0,8 and 1,76 times those of `dav2008t_proxy`, the slope `c` = 1,10 in all three. The factors 0,8 and 2,2 are
**[std]** Setzungen; no source gives a smoker ratio of DAV 2008 T. A life of `-` in the smoker status, and a
generation before 2008, keeps the table of the tariff or of the generation (`mort_table`). The choice is made
in the Projection's override `mort_table_access`, not in `param_keyed.csv`: that file has no smoker column,
and the factory's keyed rows of `param_table_keys.csv` are refused for an item `param_keyed.csv` already holds
(generations 1942 to 2007). The `rating_factor` of the model point is **not** linked to the smoker status: a
smoker's *Risikozuschlag* stays the point's own column, so a rating for smoking on top of the smoker table is a
choice the point makes, not one the table implies.

**The table is read twice, for two different purposes, and they must not be confused.** The
*tariff* rate `mort_rate_tariff_at_age(x)` — what prices and what reserves — is a **fixed unisex blend**
of the two sexes' rates, `0,65 · q₁(M, x) + 0,35 · q₁(F, x)` **[std]** (the male share `unisex_mix_male` = 0,65, by the task of 2026-11-26: the male share 0,6 plus a Sicherheitszuschlag of 5 percentage points, in place of 0,5), for every generation from 2013 on,
because German new business has been unisex since 21 December 2012 [REG-R34] and a tariff that priced
on `sex` would be unlawful; the blend itself is a portfolio mix no insurer publishes. For the
generations **before 2013** (1942 to 2012) the item `mort_tariff_unisex` of `param_keyed.csv` is 0 and the
tariff rate is the table's rate on the policy's own sex, `q₁(sex, x)`, so premium and reserve depend on
`sex` for those generations (decision of 2026-11-26; for a woman of generation 1942 that rate is the men's
discounted by `mort_female_discount`, as set out above; a generation-2012 contract concluded from
21 December 2012 would be unisex by law, which the model does not check). The *decrement* is the table's rate on the
policy's own sex, `mort_rate_base(t)`, and the best-estimate basis is that scaled:
`mort_rate(t) = mort_rate_base(t) × mort_be_factor` with **`mort_be_factor = 0.75` [std]**, so the
first-order table carries a 33 % safety loading. That wedge is the ***Sicherheitszuschlag*** and its
systematic release **is** the *Risikoüberschuss* [REG-R47] — the model does not compute the surplus
from it, but the two must not be confused, and using one basis where the other belongs is pitfall 14.

The table this proxy stands in for is **DAV 2008 T**, the market-standard first-order basis for German
death-benefit business, derived from insurers' own policy data over the observation years **2001 to
2004** — the derivation paper was read for this pass and says so; 2006–2008, recorded here before,
is when the DAV working group did the work — pooled from Gen Re, Münchener Rück, Swiss Re and the
Verband öffentlicher Versicherer across 47 undertakings and more than 100 million *Bestandsjahre*, the
cleansed insured data covering **60 % of the German market in the *Kapitallebensversicherung*
segment** [R14]. It is a single **Schlusstafel** built from data from the sixth policy year onwards to
strip out selection, and there is **no separate endowment table**: about 91 % of the observations
behind it are endowment data, and endowment mortality from the sixth year is 101 % of the all-tariff
level [R14]. **It is
the property of the Deutsche Aktuarvereinigung, is not public and is not redistributed here** [R14]
[REG-R47] [REG-R48]. A table in its place must have four things: an **insured-lives**, not population,
level, materially lighter than Destatis at the working ages [REG-R52]; **sex-specific** base tables,
the raw material even though a tariff may not price on sex [REG-R34]; **no projected improvement**,
because for a death cover improvement favours the insurer [REG-R48]; and an explicit
*Sicherheitszuschlag* directed *upward* for the death leg. **The proxy carries no selection factors**,
which DAV 2008 T is understood to have [REG-R48], so a book of newly underwritten lives shows more
early deaths here than a real one — stated rather than corrected by a second unsourced factor. And
the *Richtlinie* states the suitability limit in terms — "Die Sterbetafel DAV 2008 T ist grundsätzlich
auch für die Beitragskalkulation von Lebensversicherungen mit Todesfallcharakter, **ausgenommen Tarife
ohne Gesundheitsprüfung**, geeignet" [R14] — so the whole basis presupposes the underwriting the
composite specifies.

**One table for two legs — a compromise.** The death leg wants a prudent basis with mortality *higher*
than expected and the survival leg one *lower*, so the direction of prudence forks and a single
first-order table cannot be prudent for both [REG-R47] [REG-R48]. German practice resolves this in the
tariff rather than the table and the model follows: one first-order table for both legs, the compromise
named here and asserted as pitfall 13 rather than papered over.

**Lapse [std].** The decrement is **surrender only**. `lapse_table.csv`:

| Policy year (`t + 1`) | 1–2 | 3–8 | 9–11 | 12 | 13+ | final year |
|---|---|---|---|---|---|---|
| `lapse_rate` | 5.0% | 3.5% | 2.0% | 6.0% | 2.5% | **0** |

The file's key column is the **contractual, 1-based** `policy_year`, so the row for policy year 12 is
read at `t` = 11.

The **shape** is the one thing the evidence supports: the half-income tax rule needs twelve years and
age 60 or 62 [R10] [REG-R45], so surrenders are suppressed approaching duration 12 and spike at it,
exactly as the eight-year threshold drives French *assurance vie* [REG-R45]. **The levels are not
sourced.** The only German lapse datum is a market aggregate: "Die Stornoquote (Anzahl) stieg im Jahr
2023 leicht auf **2,56 %** (Vorjahr: 2,51 %)" [R20] — one **count** measure over all life business,
neither endowment-specific nor split by duration, so it cannot be a surrender decrement (pitfall 10).
The 2,72 % for 2024 and the second 1,2 % measure recorded here before this pass are not in the
retrieved GDV publication and are withdrawn. What the supervisor adds is directional rather than
numerical: some products show "sehr hohen Stornoquoten ... speziell in den ersten Jahren nach
Vertragsabschluss", which is the shape of the first two rows above [R18]. In the **final
policy year the rate is zero**: the end of year `t = n − 1` is the *Ablauf*, so the survivors leave as
a maturity. Unlike frlib's term product this is not a bookkeeping split — a final-year surrender would pay
the § 169 value while a maturity pays the sum insured plus surplus — so it decides a real payment, and
is stated as an assumption and asserted as pitfall 18.

**Expenses, commission and the tariff loadings, side by side.** `param_tariff_type.csv` carries both,
on one level, because the difference between them **is** the *Kostenüberschuss*:

| Input | Value | Class | Tag |
|---|---|---|---|
| `load_acq_bsum_once` | 25 ‰ of the *Beitragssumme*, zillmered; 40 ‰ for a generation before 2015 | first order | ceiling [R7] [REG-R16]; level **[std]**; the generation's value in `param_keyed.csv`; not read by a makler contract |
| `acq_total_bsum_makler` | 40 ‰ of the *Beitragssumme*, the total *Abschlusskosten* of a makler contract, every generation | first order (`alpha_rate`) | **[std]** decision of 2026-11-26; "The makler acquisition cost" |
| `zillmer_bsum_makler` | 25 ‰ of the *Beitragssumme*, the zillmered part of a makler's *Abschlusskosten* | reserve (`zillmer_rate`) | **[std]** decision of 2026-11-26; the rest, 15 ‰, is the surcharge |
| `acq_surcharge_years` | 5 policy years over which the makler's surcharge is collected, cut to the premium term | first order (`surcharge_years`) | **[std]** decision of 2026-11-26 |
| `comm_acq_bsum_makler` | 40 ‰ of the *Beitragssumme* at conclusion for a makler contract, every generation (the generation's `comm_acq_bsum_once` is not read) | second order (`comm_init_rate`) | **[std]** decision of 2026-11-26 (task Vertriebsweg makler Provision) |
| `comm_renew_makler` | 1.0% of the charged *Bruttobeitrag* instalment from year 2 for a makler contract (the 1.5% of `comm_renew_prem_inst` is not read) | second order (`comm_renew`) | **[std]** decision of 2026-11-26 (task Vertriebsweg makler Provision) |
| `acq_run_prem_direkt` | 2.5% of each premium, over the *Beitragszahlungsdauer*, for a direkt contract (0 for every other channel and for a net tariff) | first order (`acq_run_prem_rate`) | **[std]** decision of 2026-11-26; "The direkt acquisition cost" |
| `net_tariff` (switch, no rate) | 1 for a net tariff: `alpha_rate`, `zillmer_rate`, `surcharge_frac`, `acq_run_prem_rate`, `expense_acq_pp_once`, `comm_init_rate` and `comm_renew` are all 0; the administration items below are unchanged | first and second order | **[std]** decision of 2026-11-26 (task Nettotarif); "The net tariff" |
| `load_admin_prem_inst` | 3.0% of the *Bruttobeitrag*, over the *Beitragszahlungsdauer*; 0 on an *Einmalbeitrag* (`is_single`, decision of 2026-11-26) | first order | form [R28]; level **[std]** |
| `acq_single_prem_rate` | 3.0% of the *Einmalbeitrag*, the one-off *Abschlusskosten* of a single premium (`prem_term_m` = 12), for every channel but a net tariff; loaded as `alpha_rate`, booked at issue as `acq_single_pp` | first and second order | **[std]** decision of 2026-11-26 (task Einmalbeitrag); "The single premium" |
| `kollektiv_cost_share` | 0.5000, the share of the Abschlusskosten (`alpha_rate`, `zillmer_rate`, `acq_single_pp`, `acq_run_prem_rate`), of the Abschlussprovision (`comm_init_rate`) and of the Stückkosten (`expenses_pp`) of a `kollektiv` point; 1.0 for `einzel` | first and second order, and the per-contract expenses | **[std]** decision of 2026-11-27 (task Kollektivtarif); "The Kollektivtarif" |
| `load_admin_sum_ann` | 1.5 ‰ of the *Versicherungssumme* p.a., over the *Versicherungsdauer* | first order | form **not established**, gap 17; **[std]** |
| `load_admin_paid_up_res` | 2.0 ‰ of the *Deckungskapital* p.a. for a *beitragsfreier* Vertrag, a twelfth a month on the in-force, in place of the 1.5 ‰ of the *Versicherungssumme* for such a contract; no premium-based cost on it | second order (`expenses_paid_up_pp`) | **[std]** decision of 2026-11-26 (task Beitragsfreie Verträge); "The paid-up administration cost" |
| `load_admin_bonus_si` | 1.0 ‰ of the *Bonussumme* p.a., on top of the other administration costs, on every contract holding a bonus sum, paid-up or not; no premium-based cost | second order (`expenses_bonus_pp`), not in the first-order premium equivalence | **[std]** decision of 2026-11-26 (task Verwaltungskosten Bonus); "The bonus administration cost" |
| `load_admin_av_sur` | 0.5 ‰ of the *Überschussguthaben* p.a. (`av_sur_pp`), on top of the other administration costs, on every contract holding a balance, whatever the *Überschussverwendung*, paid-up or not; no premium-based cost | second order (`expenses_av_pp`), not in the first-order premium equivalence | **[std]** decision of 2026-11-26 (task Verwaltungskosten Ansammlungsguthaben); "The accumulated-surplus administration cost" |
| `expense_acq_pp_once` | 300 EUR per policy at issue, not on a direkt or a net contract, nor on an *Einmalbeitrag* (which carries `acq_single_pp` instead); once per contract, on slice 1 only | second order | **[std]** |
| `comm_acq_bsum_once` | 2.5% of the *Beitragssumme* at conclusion; 4.0% for a generation before 2015 (`param_keyed.csv`) | second order | set at the 25 ‰ *zillmering* ceiling [R7] (40 ‰ before 2015), which is **not** a commission cap — "Eine Deckelung der Provisionen ist gesetzlich nicht vorgesehen" [R29]; **no carrier commission rate is established**, so **[std]** with no observation behind it |
| `comm_renew_prem_inst` | 1.5% of the *Bruttobeitrag* from year 2 (*Bestandsprovision*) | second order | mechanism [R29]; level **[std]** |
| `expense_admin_pp_ann` | 45 EUR per in-force policy p.a.; once per contract, on slice 1 only | second order | **[std]** |
| `expense_infl` | 2.0% p.a., the core item of `core/Core/Data/param_core.csv` | second order | **[std]** |
| `stueck_infl_cap` | 3.0% p.a., the highest rate at which the *Stückkosten* (`expense_admin_pp_ann`) inflate; the core's 2.0% lies below it, so it does not bind on the shipped tariff | second order (`stueck_infl_factor`) | **[std]** decision of 2026-11-27 (task Stückkosten-Inflation); "The Stückkosten inflation" |
| `stueck_infl_last_year` | 20, the last policy year in which the *Stückkosten* rise: the factor is flat from policy year 20 on, with no rise in policy year 21 or later | second order (`stueck_infl_factor`) | **[std]** decision of 2026-11-27 (task Stückkosten-Inflation); "The Stückkosten inflation" |
| `sum_rebate_from` | 100 000 EUR, the *Versicherungssumme* from which the *Summenrabatt* applies, inclusive | first order (the premium equivalence, `sum_rebate_rate`) | **[std]** decision of 2026-11-27 (task Summenrabatt); "The Summenrabatt on the administration loadings" |
| `sum_rebate_admin_share` | 5 %, the rebate on the premium's administration loadings beta and gamma at or above `sum_rebate_from`; 0 = none | first order (`load_admin_prem_eff`, `load_admin_sum_eff`) | **[std]** decision of 2026-11-27 (task Summenrabatt); "The Summenrabatt on the administration loadings" |
| `comm_clawback_years` | 5, the Stornohaftung period in policy years: a surrender in its first 60 months repays `(60 - (t + 1)) / 60` of the Abschlussprovision, `t` the month from issue | second order (`comm_clawback`, the `commissions` line) | **[std]** decision of 2026-11-27 (task Stornohaftung); "The Stornohaftung (clawback of the initial commission)" |
| `fee_deferral` | 15, the fee in euros per policy in force for a *Stundung*, charged in the valuation month where the contract is deferred with a deferral running (`fees_pp`, `fees_cf`) | income, cash-flow line only (`fees_cf`) | **[std]** decision of 2026-11-27 (task Gebühren); "The fees of the events (*Gebühren*)" |
| `fee_topup` | 15, the fee in euros per policy in force for a *Zuzahlung*, charged in its month `topup_m` where `topup_amount` is above zero, whatever its `topup_effect` | income, cash-flow line only (`fees_cf`) | **[std]** decision of 2026-11-27 (task Gebühren); "The fees of the events (*Gebühren*)" |
| `fee_payment_change` | 15, the fee in euros per policy in force for a change of the *Zahlweise*, charged in the month `change_m` where the change names another frequency | income, cash-flow line only (`fees_cf`) | **[std]** decision of 2026-11-27 (task Gebühren); "The fees of the events (*Gebühren*)" |
| `expense_claim_pp_once` | 120 EUR per death, maturity or surrender claim | second order | **[std]** |

**No charge level of any kind was established for any German carrier** (gap 7). The levels are
placeholders sized so the first-year acquisition outgo — 300 EUR plus 2,5 % of the *Beitragssumme* —
modestly exceeds what the *Zillmerung* recovers, so the anchor carries the new-business strain a real
German endowment carries. **The *Effektivkosten* they produce is a validation target, not an input**:
reproducing one needs the PRIIPs Annex VI algorithm and a holding period, neither of which delib
implements [R9] [R19] [REG-R31] [REG-R32].

**Suicide share `suicide_share` = 0.02 [std]**, a row of `param_tariff_type.csv`. § 161 VVG substitutes the *Rückkaufswert* for the sum
insured on the suicide sub-cause of death in the first three policy years [R4] [REG-R26]. No source
gives a suicide share of deaths at any age, so 2 % is a placeholder standing for "about one death in
fifty in the window is an excluded suicide". Setting it to zero is a defensible variant; **paying nil
instead of the *Rückkaufswert* is not** (pitfall 7). The *Bewertungsreserven* share is zero for the
reason in `product-spec.md`, footnote 13, and there is no dynamic lapse formula in the base run — the
optional modules are under *Policyholder behaviour modelling*.

---

## Cash flow components and recursions

### Notation (defined once, used throughout)

| Symbol | Cells | Meaning |
|---|---|---|
| `t` | — | **month** index, **0-based** from issue, `t = t_start … 12n − 1` |
| `k` | `duration(t)` | completed policy **years** at the start of month `t`, `= t // 12`; the argument of every annual cells |
| `y(t)` | `policy_year(t)` | contractual, **1-based** policy year label, `= k + 1`; the key into the `policy_year` column of the input tables |
| (anniv) | `is_anniv(t)` | whether month `t` is the last of a policy year, `t % 12 == 11` |
| `n`, `m` | `policy_term()`, `prem_term()` | *Versicherungsdauer*; *Beitragszahlungsdauer*. `n` is also `proj_len_y()`, and `proj_len() = 12n` is the frame's exclusive end |
| `x(k)` | `age_y(k)`, `age(t)` | attained age at the start of policy year `k` = `issue_age + k`; `age(t) = age_y(duration(t))` |
| `SE`, `SD` | `sum_assured`, `sum_death` | guaranteed survival sum; guaranteed death sum `= SE × death_ratio` |
| `i₁`, `v₁` | `rechnungszins` | first-order interest rate; `v₁ = 1/(1 + i₁)` |
| `q₁(x)` | `mort_rate_tariff_at_age(x)` | first-order **tariff** mortality at attained age `x`: the unisex blend, which prices and reserves; for the generations before 2013 the rate of the policy's own sex (`mort_tariff_unisex` = 0) |
| `q(t)` | `mort_rate(t)` | best-estimate **annual** mortality of month `t`'s policy year, `= mort_rate_base(t) × mort_be_factor` |
| `qᵐ(t)` | `mort_rate_mth(t)` | the monthly rate applied, `= 1 − (1 − q(t))^(1/12)` **[std]** |
| (table) | `mort_rate_base(t)` | this policy's own **sex-specific** first-order annual rate |
| `w(t)`, `σ(k)` | `lapse_rate(t)`, `stornoabzug_rate(k)` | **annual** surrender rate of the policy year; *Stornoabzug* rate at duration `k` (not read by generations 1994 to 2007, whose deduction is `stornoabzug_risk_rate` on the risk capital, section "The Stornoabzug on the risk capital", nor by generations 1942, 1967 and 1987, whose deduction is `stornoabzug_prem_rate` on the outstanding premiums, section "The Stornoabzug on the outstanding premiums"; nor by the tariff `sterbegeld`, whose deduction is the fixed euro amount `stornoabzug_fix_pp`, section "The fixed Stornoabzug of the tariff sterbegeld") |
| `wᵐ(t)` | `lapse_rate_mth(t)` | the monthly rate applied, `= 1 − (1 − w(t))^(1/12)` **[std]** |
| `l(t)` | `pols_if(t)` | policies in force at the **start** of month `t` |
| `α`, `β`, `γ`, `φ` | `load_acq_bsum_once`, `load_admin_prem_inst`, `load_admin_sum_ann`, `prem_freq_load` | *Zillmersatz*; premium loading; sum-insured loading; *Ratenzahlungszuschlag*, 1.000 where `unterjaehrig_form = echt` |
| `B`, `BS`, `A` | `prem_gross_level_pp`, `beitragssumme`, `zillmer_amount` | annual *Bruttobeitrag* before `φ`; *Beitragssumme* `= B × m`; zillmered acquisition cost `= zillmer_on × α × BS`, a makler's `= zillmer_on × 25 ‰ × BS` (`zillmer_bsum_makler`), a direkt's and a net tariff's `= 0` |
| `P^n`, `P^Z` | `prem_net_level_pp`, `prem_zill_pp` | net level premium; Zillmer premium |
| `V(k)`, `V^n`, `V^Z`, `V^min` | `res_pp(k)`, `res_net_pp`, `res_zill_pp`, `res_min_pp` | *Deckungskapital* at the start of **policy year** `k`, and its three constructions |
| `G(k)` | `res_guar_pp(k)` | the § 169 guaranteed value at the **end** of policy year `k` |
| (closing) | `res_guar_close_pp(t)` | the same value **standing at the end of month `t`** — the one struck at the last anniversary |
| `RK(t)` | `surr_value_pp(t)` | *Rückkaufswert* actually payable on a surrender at the end of **month** `t` |
| `U(k)`, `Z(k)`, `S(k)` | `av_sur_pp(k)`, `bonus_si_pp(k)`, `term_bonus_pp(k)` | *Überschussguthaben*; bonus sum insured; accrued *Schlussüberschussanteil* |
| (closing) | `av_sur_close_pp(t)`, `bonus_si_close_pp(t)`, `term_bonus_close_pp(t)` | the same three standing at the end of month `t` |
| `d(k)`, `z(k)`, `a(k)`, `s(k)` | `decl_rate`, `zins_ueberschuss_rate`, `ans_rate`, `term_rate` | declared rate; interest-surplus rate; *Ansammlungszinssatz*; terminal rate |
| `C(k)` | `surplus_credit_pp(k)` | surplus allocated to the contract for policy year `k` |
| `r` | `instalments()` | premium instalments a policy year: 1 / 2 / 4 / 12, with `prem_cycle() = 12/r` and `prem_due(t)` |

`q₁`, `q`, `w`, `σ`, `d`, `z`, `a`, `s` are dimensionless annual rates; `SE`, `SD`, `B`, `V`, `U`,
`Z`, `S` are EUR per policy; every cash-flow component is EUR per policy year.

### The first-order basis and the pricing equivalence

First-order survival from issue and the two annuities-due, computed by summation on the model point's
own `sex` and `rechnungszins`:

```
pols_tariff(k)       = Π_{j=0}^{k-1} ( 1 − q₁(x_0 + j) ),  pols_tariff(0) = 1
tariff_death_pv      = SD · Σ_{k=0}^{n-1} v₁^(k+1) · pols_tariff(k) · q₁(x_0 + k)
tariff_maturity_pv   = SE · v₁^n · pols_tariff(n)
tariff_benefit_pv    = tariff_death_pv + tariff_maturity_pv
tariff_annuity       = Σ_{k=0}^{m-1} v₁^k · pols_tariff(k)
tariff_term_annuity  = Σ_{k=0}^{n-1} v₁^k · pols_tariff(k)
```

The *Bruttobeitrag* is struck by equivalence, which is linear in `B` because `BS = B · m`:

```
B · tariff_annuity = tariff_benefit_pv + α · B · m
                     + β · B · tariff_annuity + γ · SE · tariff_term_annuity

⇒  prem_equiv_gross_pp = ( tariff_benefit_pv + γ · SE · tariff_term_annuity ) / ( (1 − β − δ) · tariff_annuity − α · m )   (δ = 0,025 for direkt, else 0; α = δ = 0 for a net tariff, see "The net tariff")
```

The charged *Bruttobeitrag* is this equivalence premium times the **reduction factor**, which is 1 for every
point except a woman of generation 1967, for whom it is `1 − prem_female_reduction` = 0,985 (decision of
2026-11-26; see the generation 1967 paragraph above):

```
prem_gross_level_pp = round_step( prem_equiv_gross_pp · (1 − prem_female_reduction) )   derived premium, woman of generation 1967
prem_gross_level_pp = round_step( prem_equiv_gross_pp )                                  every other derived premium
```

`round_step` is `prem_round_pp` of "The rounding of the premium" below.

`check_equivalence()` asserts that identity closes, on every point that states no premium, as no shipped point does; a stated premium is the *Bruttobeitrag* as it stands, and the reduction does not apply to it again. The identity is asserted on the rounded premium `round_step(prem_equiv_gross_pp)`, with the tolerance of "The rounding of the premium" (the check is not run here).

**The rounding of the premium** (decision of 2026-11-27, product-spec.md footnote 101). The derived annual *Bruttobeitrag*, after the reduction, is rounded to the nearest multiple of a step, halves upwards:

```
prem_round_step()  = prem_round_early (0,10)   for tariff_generation <= prem_round_to_gen (1999)
                   = prem_round_late  (0,01)   for every later generation
prem_round_pp(x)   = round( floor(x / step + 0.5) · step, 2 )
```

The step is an item of `param_tariff_type.csv`, the generation limit `prem_round_to_gen` = 1999 the last generation before 2000. A stated premium (`prem_stated_pp() > 0`) is not rounded. The equivalence itself is struck on the unrounded `prem_equiv_gross_pp`, so the rounding moves `B` by at most `step / 2`, and the residual of the rounded premium, `check_equivalence_resid(t)` = `equiv_resid_at(round_step(prem_equiv_gross_pp))`, is the slope of the residual per euro (`equiv_resid_slope()`) times that move. `check_equivalence()` therefore accepts a residual up to `roll_fwd_tol · max(SA, 1) + |slope| · step / 2`. Not a loosening: the band is the largest residual a nearest-step rounding can cause, and a premium off by more than half a step, or formed on another base, still fails. Every premium cell (`prem_pp`, `prem_level_pp`, the surplus base, the reinstatement factor, the *Beitragssumme* through `prem_gross_level_pp`) reads the rounded premium, so the Zillmer base and the reserves move with it. The shipped points are not run, so the premiums of the shipped points before 2000 are not recomputed here.

**The stated premium** (decision of 2026-11-27). A point states its premium in one of two columns, read by the cell `prem_stated_pp()`. The column `prem_gross_level_pp` comes first: where it is above zero, that is the *Bruttobeitrag*. Otherwise the column `prem_current_pp`, the premium of a year as currently paid, is the *Bruttobeitrag* where it is above zero, taken as it stands: no *Risikozuschlag* is applied to it, no reduction of a woman of generation 1967, and it is not multiplied by the rating factor. Where neither column is above zero the premium is derived by the equivalence, as above. `prem_gross_level_pp()` returns the stated value, and `check_equivalence_resid()` is zero on any point that states a premium in either column, since there is no equivalence to assert. Both columns are 0 on every shipped point, so the shipped figures do not move. Where both are stated, `prem_gross_level_pp` wins (the same order as the Berufsunfähigkeit model, `docs/vorbau.md` decision 110). The identity is asserted on `prem_equiv_gross_pp`, before the reduction, with `α · B_eq · m` on the tariff's own *Beitragssumme*. **Note that the acquisition cost `α · BS` is in
the premium whether or not the contract is zillmered**: *Zillmerung* decides where the cost sits in the
**reserve**, not whether it is charged (`zillmer_on` enters `zillmer_amount`, not the pricing equation).
That is why `zillmer_on` moves the reserve profile and the surrender values without moving
`prem_gross_level_pp` at all. The risk element carries the *Risikozuschlag*: `rating_factor` multiplies `q₁` in the
**death** leg of `tariff_death_pv` only, never the survival leg, never the benefit, and never a
best-estimate rate (pitfall 12).

**The Summenrabatt on the administration loadings** (decision of 2026-11-27, product-spec.md footnote 103). Where the *Versicherungssumme* `sum_assured()` is at or above `sum_rebate_from` = 100 000 EUR, both administration loadings of the premium are reduced by `sum_rebate_admin_share` = 5 %: `ρ = sum_rebate_rate()` is 0,05 there and 0 below, and the loadings read by the equivalence are `β' = β (1 − ρ)` (`load_admin_prem_eff`) and `γ' = γ (1 − ρ)` (`load_admin_sum_eff`). In the two formulas above `β` and `γ` are these loadings; `prem_equiv_gross_pp` and `equiv_resid_at`, and so `check_equivalence_resid`, read the same values, so the identity still closes on the rebated premium. The acquisition loadings `α`, the Zillmer rates, the commission, the makler surcharge and the direkt running cost `δ` are not reduced, and neither are the *Stückkosten* of the cash flows. The rebate changes the premium only: the net premium `prem_net_level_pp` carries the benefit alone and does not move, while the zillmered reserve moves through the *Beitragssumme* of its Zillmer base, which is formed on the rebated premium, as for any premium rounding. A stated premium is not rebated (`prem_stated_pp() > 0`). Read at issue on the sum insured, so a later sum change under `sum_assured_changes()` does not reprice the premium.

Then the two reserving premiums, and the zillmered cost:

```
beitragssumme     = prem_gross_level_pp · m
zillmer_amount        = zillmer_on · load_acq_bsum_once · beitragssumme
prem_net_level_pp = tariff_benefit_pv / tariff_annuity
prem_zill_pp      = prem_net_level_pp + zillmer_amount / tariff_annuity
```

**Single premium.** `prem_term = 1` gives `tariff_annuity = 1` and `BS = B`, so the 25 ‰
*Zillmersatz* buys almost nothing and the § 169 floor is slack from the first anniversary. That is
the correct answer, not a degenerate case.

### The makler acquisition cost (*Vertriebsweg Makler*)

**[std], decision of 2026-11-26.** A contract with `sales_channel` = `makler` carries *Abschlusskosten* of
**40 ‰ of the *Beitragssumme*** for every generation (`acq_total_bsum_makler` = 0,040 in *param_tariff_type.csv*;
`alpha_rate` returns it for a makler). Of these, **25 ‰ are zillmered** (`zillmer_bsum_makler` = 0,025), struck on
the *Beitragssumme* for every generation, including 1942, 1967 and 1987, which zillmer otherwise on the
*Versicherungssumme*. The remaining **15 ‰** are not zillmered: they are recovered by a constant surcharge `Z` on the
premium of the first `acq_surcharge_years` = 5 policy years, or of the whole premium term where that is shorter:

```
θ      = alpha_rate − zillmer_rate         = 0,040 − 0,025 = 0,015         surcharge_frac
s      = min(5, prem_term)                                                 surcharge_years
Z      = θ · BS / s                                                        surcharge_pp, per policy year k < s
prem_pp(k) = B · φ + Z        for k < s, the same gate as the premium      (Z is not loaded by φ)
ä_s    = Σ_{y < s} v^y · p1(y)                                             ann_surcharge
```

The pricing equation takes the surcharge's present value into the level premium, so that the *Abschlusskosten* are
paid for in full on the first-order basis:

```
B = (tariff_benefit_pv + γ·SE·a_n) / ((1 − β)·a_m + θ·m·ä_s / s − α·m)
```

The undiscounted total of the surcharge over its years is exactly `θ · BS`, the 15 ‰; its present value is a little
less, `θ · BS · ä_s / s`, which is the term the denominator adds. `check_equivalence()` asserts the identity with the
surcharge's present value in it. `B` is the level premium of the equivalence; the surcharge is an addition to the
*Zahlbeitrag* of the first five years and is not part of `prem_gross_level_pp`, nor of the *Beitragssumme* `B · m`
on which `θ` and the Zillmer rate are struck.

- **Reserves.** The surcharge is not in any reserve. The Zillmer amount is `zillmer_on · 0,025 · BS` (`zillmer_rate`,
  `zillmer_base`), so `res_zill_pp`, `res_min_pp`, the § 169 floor and the paid-up sum run on 25 ‰; the net premium
  `prem_net_level_pp` carries no load, as before.
- **Commission.** A makler contract pays the initial commission at **40 ‰ of the *Beitragssumme*** for every
  generation (`comm_acq_bsum_makler` = 0,040, in place of `comm_acq_bsum_once`: 25 ‰ from 2015, 40 ‰ before), and the
  renewal commission at **1,0 %** (`comm_renew_makler` = 0,010, in place of `comm_renew_prem_inst` = 1,5 %) on the same
  instalment base as before. `comm_acq_bsum_once` and `comm_renew_prem_inst` are unchanged for `standard`; a `direkt`
  contract pays no initial commission at all (see "The direkt acquisition cost").
  The renewal commission is charged on `prem_charged_inst_pp`, which now includes the surcharge instalments (a
  consequence of the premium the commission reads, not a separate decision). Commission is not part of the pricing
  equivalence, so `check_equivalence()` is unaffected.
- **Other channels.** `standard` and `direkt` have `θ` = 0 and no surcharge: every formula returns the value it
  returned before this decision, to the cent. `direkt` is changed by its own decision (see "The direkt acquisition
  cost"), not by this one.
- **Generations 1942, 1967 and 1987.** A makler contract of these generations is zillmered at 25 ‰ of the
  *Beitragssumme* instead of 35 ‰ of the *Versicherungssumme*; `check_zillmer_cap()` tests the zillmered amount
  against the ceiling of the generation on its own base, `zillmer_cap_base()` (`zillmer_max · SA`), so a makler
  zillmer that breaks that ceiling in euros is reported.
- **Model points.** Points 15 (generation 2025) and 24 (the in-force point, generation 2012) carry `sales_channel`
  `makler`, but also `net_tariff` = 1. A net tariff carries no acquisition cost and no commission (see "The net
  tariff"), so this section's makler costs and commission are **not read** for them: their premium, reserve and
  commission are computed on "The net tariff". The makler's `alpha_rate`, `zillmer_rate`, surcharge and commission
  are the values of a makler contract that is not a net tariff.
  See the table of the fourteen model points and the paragraph on the schema build.

### The direkt acquisition cost (*Vertriebsweg direkt*)

**[std], decision of 2026-11-26.** A contract with `sales_channel` = `direkt` carries **no one-off acquisition
cost** of any kind. It has no *Abschlusskosten* on the *Beitragssumme* (`alpha_rate` returns 0), no *Zillmerung*
(`zillmer_rate` returns 0, so `zillmer_amount` is 0 for every generation, including 1942, 1967 and 1987, whose
zillmer otherwise runs on the *Versicherungssumme*), no initial commission (`comm_init_rate` returns 0), and no
300 EUR acquisition expense at issue (`expenses_pp` omits `expense_acq_pp_once`). In their place it carries
**laufende Abschlusskosten** of `acq_run_prem_direkt` = **0,0250** (2,5 %) of each premium over the whole
premium-paying term, `acq_run_prem_rate()`:

```
δ      = acq_run_prem_rate()                = 0,025 for direkt, else 0
B      = (tariff_benefit_pv + γ·SE·a_n) / ((1 − β − δ)·a_m + θ·m·ä_s / s − α·m)
```

`δ` is a loading of the first-order premium, of the same form as the collection loading `β` (a percentage of the
*Bruttobeitrag* over the premium term, `tariff_annuity`). As with `β` and as with the makler's `α`, it is carried by the
premium and not booked as an expense line, so `expenses(t)` does not show it. `check_equivalence()` asserts the
identity with `δ` in it; `check_equivalence_resid()` is zero where the point states its premium.

- **Reserves.** `zillmer_amount` is 0, so `res_zill_pp`, `res_min_pp`, the § 169 floor and the paid-up sum all coincide
  with the net reserve; the net premium `prem_net_level_pp` carries no load, as before.
- **Commission.** Initial commission 0. The renewal commission is unchanged at `comm_renew_prem_inst` = 1,5 % of the
  charged instalment from the second policy year, since the decision concerns the initial commission only.
- **Other channels.** `standard` has `δ` = 0 and keeps the tariff's own *Abschlusskosten*; `makler` has no `δ`.
- **Model points.** No shipped model point carries `sales_channel` `direkt`; the channel is exercised only by a point
  that states it.

### The single premium (*Einmalbeitrag*)

**[std], decision of 2026-11-26 (task Einmalbeitrag).** The single premium is identified by `prem_term_m` = 12
(`is_single()`), as `int_step_active` identifies it; the model has no `prem_form` value `single`, every point
carries `regular` in that column, and no column was added. On a single premium:

- **Abschlusskosten** = `acq_single_prem_rate` = **3 %** of the *Einmalbeitrag*, for every `sales_channel`, paid
  **at once** in month `t_start` (`acq_single_pp()` = 0,03 · `beitragssumme()`, which is the premium because `m` = 1).
  It replaces the 300 EUR expense at issue of `expenses(t)`.
- `alpha_rate` = 3 % in the pricing equivalence, so the premium funds the cash cost it is struck on.
- **No Zillmerung** (`zillmer_rate` = 0, so `zillmer_amount` = 0 and the reserve does not start negative), **no
  makler surcharge** (`surcharge_frac` = 0), **no running cost** (`acq_run_prem_rate` = 0, also for a direkt contract).
- **No Inkassokosten**: `load_admin_prem_inst` = 0, so the premium carries no collection loading (`β` = 0).
- The commission follows the channel as before (`comm_init_rate`, `comm_renew`), and the administration loadings
  `load_admin_sum_ann` and `expense_admin_pp_ann` are unchanged.
- A net tariff keeps none of it: `acq_single_pp` and `alpha_rate` are 0 there, as before.

The `check_equivalence` identity is unchanged in form: it closes on the premium with `β` = 0 and `α` = 3 %, and
`check_zillmer_cap` holds with a zero Zillmer.

### The net tariff (*Nettotarif*)

**[std], decision of 2026-11-26 (task Nettotarif).** A contract with `net_tariff` = 1 is a tariff without
acquisition commission. It carries **no acquisition cost of any kind and no commission**; its administration is
unchanged:

- no *Abschlusskosten* on the *Beitragssumme* (`alpha_rate` returns 0), so no *Zillmerung* (`zillmer_rate` returns 0
  and so `zillmer_amount` is 0 for every generation) and no makler surcharge (`surcharge_frac` returns 0, so
  `surcharge_pp` is 0);
- no running acquisition cost (`acq_run_prem_rate` returns 0, so δ = 0);
- no 300 EUR acquisition expense at issue (`expenses_pp` omits `expense_acq_pp_once`);
- no initial commission (`comm_init_rate` returns 0) and no renewal commission (`comm_renew` returns 0).

The administration items are read as before: the collection loading β (`load_admin_prem_inst`), the sum-insured loading
γ (`load_admin_sum_ann`), the maintenance expense `expense_admin_pp_ann` and the claim expense
`expense_claim_pp_once`.

```
α = 0,   δ = 0,   θ = 0,   zillmer_amount = 0,   comm_init = 0,   comm_renew = 0,   expense_acq_pp_once = 0
B = (tariff_benefit_pv + γ·SE·a_n) / ((1 − β)·a_m)         the equivalence premium of a net tariff
```

The reserve is therefore the net reserve, `res_zill_pp` = `res_min_pp` = `res_net_pp`, and `check_equivalence()` closes
with α, δ and θ at zero. `check_zillmer_cap()` holds trivially, the zillmered amount being 0.

### The bonus administration cost (*Verwaltungskosten* auf die Bonussumme)

**[std], decision of 2026-11-26 (task Verwaltungskosten Bonus).** A contract that holds a bonus sum insured carries
*Verwaltungskosten* on that sum, one twelfth of 1,0 ‰ a month, in addition to the other administration costs:

```
expenses_bonus_pp(t) = load_admin_bonus_si / 12 · max(bonus_si_pp(k), 0),   k = duration(t)
expenses_maint(t)    = (expenses_pp(t) + expenses_paid_up_pp(t) + expenses_bonus_pp(t)) · pols_if(t)
```

- The rate `load_admin_bonus_si` = **0,0010** (1 ‰) of the *Bonussumme* per policy year, `bonus_si_pp(k)` being the bonus sum
  insured per policy at the start of policy year `k`, a twelfth of it a month on `pols_if(t)`.
- The base is the bonus sum as held, whichever *Überschussverwendung* produced it. Under the *Bonussystem* it grows with the
  surplus; under the other two systems `bonus_si_pp` is frozen at `bonus_si_init`, so a contract holding a frozen bonus sum
  pays on that sum. Where no bonus sum is held the charge is zero.
- **Whether the contract pays premium or is paid up does not matter.** The bonus sum is paid-up insurance, and it stays in
  force after `Beitragsfreistellung` and after the premium term. The charge therefore runs through the premium term and
  through the paid-up years alike, which is why it is not a premium-based cost and needs no premium to fund it.
- Not inflated: the rate is a share of a balance, not a price. `expense_admin_pp_ann` (45 EUR) is unchanged.
- **Not in the pricing.** The first-order premium equivalence of `check_equivalence_resid` does not carry it, just as it does
  not carry the paid-up rate: the premium of a new contract is unchanged, and the charge on a bonus sum that arises later from
  surplus is borne from the cash flow and not priced into the premium. The reserves, the § 169 value, the bonus sum and the
  surplus credit are unchanged: the charge is a cash-flow line only and does not enter `res_pp`. `expenses(t)` carries it, so
  `check_net_cf` reconciles it without a change.

### The accumulated-surplus administration cost (*Verwaltungskosten* auf das Ansammlungsguthaben)

**[std], decision of 2026-11-26 (task Verwaltungskosten Ansammlungsguthaben).** A contract that holds an *Überschussguthaben*
carries *Verwaltungskosten* on that balance, one twelfth of 0,5 ‰ a month, in addition to the other administration costs:

```
expenses_av_pp(t) = load_admin_av_sur / 12 · max(av_sur_pp(k), 0),   k = duration(t)
expenses_maint(t) = (expenses_pp(t) + expenses_paid_up_pp(t) + expenses_bonus_pp(t) + expenses_av_pp(t)) · pols_if(t)
```

- The rate `load_admin_av_sur` = **0,0005** (0,5 ‰) of the *Überschussguthaben* per policy year, `av_sur_pp(k)` being the balance
  per policy at the start of policy year `k` (the *verzinsliche Ansammlung* balance, which receives declared surplus and never
  premium), a twelfth of it a month on `pols_if(t)`.
- The base is the balance as held, whichever *Überschussverwendung* the contract runs. Under `ansammlung` it grows with the
  credit; under `bonus` and `beitragsverrechnung` it is the balance the contract carried into the frame, and where the frame opens at issue
  it is zero and the charge is zero.
- **Whether the contract pays premium or is paid up does not matter.** The balance stays in force after `Beitragsfreistellung` and
  after the premium term, and so does the charge, which therefore needs no premium to fund it.
- Not inflated: the rate is a share of a balance, not a price. `expense_admin_pp_ann` (45 EUR) is unchanged.
- **Not in the pricing.** The first-order premium equivalence of `check_equivalence_resid` does not carry it, just as it does not
  carry the bonus or the paid-up rate. The reserves, the § 169 value, the balances and the surplus credit are unchanged: the charge
  is a cash-flow line only and does not enter `av_sur_pp` or `res_pp`. The balance is read at the start of the policy year, as the
  bonus charge reads its sum, so the charge of a year does not depend on the credit made in that year. `expenses(t)` carries it,
  so `check_net_cf` reconciles it without a change.

### The paid-up administration cost (*beitragsfreie Verträge*)

**[std], decision of 2026-11-26 (task Beitragsfreie Verträge).** A contract that is *beitragsfrei* (`is_paid_up(k)`,
see "Rückkaufswert, Beitragsfreistellung and the paid-up sum") carries its *Verwaltungskosten* on its reserve, not on
its sum insured:

```
expenses_paid_up_pp(t)        = load_admin_paid_up_res / 12 · max(res_pp(k, "res"), 0) · 1{is_paid_up(k)},   k = duration(t)
admin_res_left_pp(t_start)    = max(admin_res_pp_init, 0)
admin_res_left_pp(t)          = max(admin_res_left_pp(t-1) - expenses_paid_up_pp(t-1), 0)                        for t > t_start
expenses_paid_up_draw_pp(t)   = min(expenses_paid_up_pp(t), admin_res_left_pp(t))
expenses_maint(t)             = (expenses_pp(t) + expenses_paid_up_pp(t) - expenses_paid_up_draw_pp(t)) · pols_if(t)
                                + (expenses_bonus_pp(t) + expenses_av_pp(t)) · pols_if(t)
```

- **The administration reserve comes first** (decision of 2026-11-26). Where `admin_res_pp_init` (the model point column,
  per policy at `t_start()`) is above zero, the paid-up cost of each month is met from it, in the month it falls, until
  the reserve is used up; only the part beyond it is booked as expense. The reserve is drawn per policy and multiplied by
  `pols_if(t)` like the cost it funds. It is drawn only from the paid-up cost: the bonus and the surplus-balance charges
  are not met from it, and it is never drawn before the contract is paid-up, since `expenses_paid_up_pp` is zero until then.
  The recursion runs over the paid-up cost alone, so the reserve is drawn once and never twice.
- The draw changes **only the expense line**: the expense booked against the paid-up contract is lower by the part met
  from the reserve, so `net_cf` is less negative by that amount. It moves **no** premium, **no** reserve (`res_pp`, the
  § 169 value, the paid-up sum) and no surrender value. `admin_res_pp_init` is not priced into the premium and is not a
  surrender deduction.

- The rate `load_admin_paid_up_res` = **0,0020** (2 ‰) of the *Deckungskapital* per policy year, a twelfth of it a month
  on `pols_if(t)`. The *Deckungskapital* is the paid-up reserve at the start of the policy year,
  `res_pp(k, "res")` = `bfz_si_pp · pu_single_prem(k)`, so the charge follows the reserve of the paid-up sum.
- It replaces the 1,5 ‰ of the *Versicherungssumme* of `load_admin_sum_ann` **for a paid-up contract**. That item stays in
  the pricing equivalence of a premium-paying contract, where the premium funds it; it is not booked as an expense line,
  so for a paid-up contract the running cost is the 2 ‰ alone.
- Not inflated: the rate is a share of a balance, not a price. `expense_admin_pp_ann` (45 EUR) and
  `expense_claim_pp_once` (120 EUR) are unchanged for a paid-up contract.
- **No cost on the premium.** A paid-up contract pays no premium: `prem_pp(k)` is zero where `prem_flows(12k)` is false,
  and `prem_flows` is false in the state `paid_up`. So the collection loading `load_admin_prem_inst` (3,0 %), the makler
  surcharge, the running acquisition cost `acq_run_prem_rate` and the renewal commission (charged on
  `prem_charged_inst_pp`) fall away on their own; none of those cells needed a change.
- The reserves, the § 169 value, the paid-up sum and `check_equivalence()` are unchanged: the charge is a cash-flow line
  only and does not enter `res_pp`. `expenses(t)` carries it, so `check_net_cf` reconciles it without a change.
- The charge follows `is_paid_up(k)`, which needs an election that passes `bfz_min_sum`. A failed election is a surrender
  and leaves no in-force contract to charge.

The switch takes **precedence over `sales_channel`**: a net contract with `sales_channel` `makler` or `direkt` carries
none of that channel's acquisition cost, surcharge or commission.

- **Model points.** Points 15 and 24 carry `net_tariff` = 1 (with `sales_channel` `makler`); their values change
  with this decision, since their makler costs and commission are no longer read. Every other point has
  `net_tariff` = 0 and keeps its values to the cent.

### The Kollektivtarif (`tariff_tier` = `kollektiv`)

**[std], decision of 2026-11-27 (task Kollektivtarif).** A group tariff carries one half of the acquisition cost,
of the initial commission and of the per-policy *Stückkosten*. The switch is the model point's `tariff_tier`, read by
`is_kollektiv()` (`einzel` or `kollektiv`; any other value raises). The factor is `tier_cost_share()`: the item
`kollektiv_cost_share` = 0,5000 of `param_tariff_type.csv` for `kollektiv`, 1.0 for `einzel`. Every shipped point is
`einzel`, so the factor is 1.0 and no value moves.

- **First order (the premium).** `alpha_rate(purpose)` is multiplied by the factor in each of its branches: the
  generation's `load_acq_bsum_once`, the makler's `acq_total_bsum_makler` and the single premium's
  `acq_single_prem_rate`. The premium equivalence reads `alpha_rate("prem")`, so the premium of a group tariff is
  struck on the halved loading. The direkt contract's `acq_run_prem_rate` is multiplied too.
- **Zillmer.** `zillmer_rate(purpose)` is multiplied on its two own branches, the makler's `zillmer_bsum_makler` and
  the Versicherungssumme rate `load_acq_ssum_zill` of generations 1942, 1967 and 1987. Its other branch is
  `alpha_rate`, already halved. `zillmer_amount` and so the reserve `res_zill_pp` follow. The makler surcharge,
  `surcharge_frac` = `alpha_rate` − `zillmer_rate`, is halved with them and needs no own switch.
- **Cash flow.** `acq_single_pp()` is multiplied, so the *Einmalbeitrag*'s 3 % at issue is half. The
  `expense_acq_pp_once` of `expenses_pp` (300 EUR at issue) and the `expense_admin_pp_ann` of `expenses_pp` (45 EUR
  p.a., the twelfth in each month) are each multiplied: 150 EUR and 22,50 EUR a year.
- **Commission.** `comm_init_rate()` is multiplied on both of its values, `comm_acq_bsum_once` and
  `comm_acq_bsum_makler`. `comm_renew(t)`, the *Bestandsprovision*, is not an Abschlussprovision and is not scaled.
- **Not scaled.** The collection loading `load_admin_prem_inst`, the sum-proportional `load_admin_sum_ann`, the
  claim expense `expense_claim_pp_once`, the paid-up, bonus and Ansammlungsguthaben administration, and the surcharge
  years. None of them is an acquisition cost, a commission or a *Stückkosten* of this rule.
- **Checks.** No check cell is changed. The Zillmer cap (`check_zillmer_cap`) holds a smaller rate on the same base; the
  equivalence (`check_equivalence_resid`) and the reserve roll-forward (`check_res_roll_fwd`) read the same halved
  functions on both sides. The net tariff keeps its zero, the factor being multiplied into zero.
- **Not enforced.** `docs/vorbau.md` states that `kollektiv` goes with a `collective_id` other than `none`. The model
  reads `tariff_tier` alone and does not check that pairing, since the task names no such rule and no shipped point
  carries `kollektiv`; `collective_id` has no formula of its own here.
- **Shipped points.** None carries `kollektiv`, so no shipped point moves; the model point table is not changed. The
  rule is **[std]**: no German wording located states a group tariff's cost or commission for an endowment; the halving
  of each of the three items is the task's reading.

### The exit from the group agreement (`collective_exit_m`)

**[std], decision of 2026-11-27 (task Ausscheiden aus dem Kollektiv), footnote 128 of `product-spec.md`.** A group
contract (`tariff_tier` = `kollektiv`) that leaves its agreement at the policy month `collective_exit_m` (counted from 1,
0 for never) pays the individual tariff's cost from that month on, and its premium is re-struck at that month by the
equivalence principle from the *Deckungskapital* at the exit, the sum insured and the remaining term. The sum insured
stays. The rule acts only where `tariff_tier` is `kollektiv` and `collective_exit_m` is above 0 and in the future
(`event_acts`); on an `einzel` point, or on the neutral 0, nothing changes and no error is raised.

```
collective_exit_year()    = k_E = (collective_exit_m - 1) / 12   if kollektiv, collective_exit_m > 0, event_acts
                          = -1                                    otherwise
maint_cost_share(t)       = 1.0            from t = collective_exit_m - 1 on (event_in_effect), tier_cost_share() before
collective_exit_factor()  = f = B' / B                              the factor of the premium from k_E on
collective_exit_prem_pp() = B' = (pv_fut - DK + (gamma SE + sigma) a_term_rem) / ((1 - beta - delta) a_rem)
collective_exit_deckung_pp(k_E) = DK = pv_benefit_fut(k_E, res) - prem_zill_pp() ann_due_prem_fut(k_E, res)
```

- **Individual costs from the exit.** `maint_cost_share(t)` replaces `tier_cost_share()` in the maintenance expense of
  :func:`expenses_pp` (the 45 EUR a year, one twelfth a month, inflated as before), so the Stückkosten of the individual
  tariff are charged in full from the exit month on. The acquisition cost is paid at issue and is not re-charged; the
  renewal commission and the claim expense are not scaled, as under the group rule.
- **Premium, first order.** The new gross premium is struck on the remaining terms: the premium annuity over the
  remaining premium term (`ann_due_prem_fut(k_E, prem)`, `m_rem` = `prem_term() - k_E` years, not needed in the formula
  as the annuity already runs over it), the remaining benefits (`pv_benefit_fut(k_E, prem)`), the cover-term annuity of
  the sum loading and of the *Stückkosten* (`ann_due_term_fut`), the premium loading `load_admin_prem_eff` as at issue,
  the direkt running cost at full rate (`collective_exit_run_rate()`), and the *Stückkosten* of the individual tariff
  (`expense_admin_pp_ann` at full rate, a flat 45 EUR a year, not inflated: a first-order approximation of the cash
  line `expenses_pp`, which inflates it). The *Deckungskapital* at the exit, `DK`, is the contract's own gezillmerte
  reserve in closed form; it is not read from `res_pp`, which carries the premium adjustment this rule sets (no
  circularity). It is `- zillmer_amount` at issue and carries the unamortised acquisition cost in the early years.
  The acquisition loading `alpha` is **not** struck again at the exit: that cost was paid at issue and is carried in
  the gezillmerte fund, and re-charging it would count it twice. The individual tariff's acquisition cost therefore
  enters only through the reserve the contract carries; the individual costs that still fall after the exit (the
  *Stückkosten* and the direkt running cost) are the ones the premium re-prices. This is the [std] reading of the task.
- **Factor and reserve.** The exit reuses the premium-adjustment machinery of section "The premium adjustment": the factor
  `f` of `prem_adj_factor()` is `collective_exit_factor()` where the exit acts, `prem_adj_year()` is `k_E`, and
  `premium_change_m()` is `collective_exit_m` (the month of the reserve jump and of the cash position `prem_adj_cf`).
  The premium from `k_E` on is `f` times the premium of issue (`prem_annual_charge_pp`), the net reserve premium is scaled
  with it, and the change of the reserve at the exit is shown as its own cash-flow position. The roll-forward checks
  and the statement therefore close as they do for the premium adjustment; no check cell is changed.
- **Guards** (`ValueError`, raised only where the trigger is set): the exit must fall on an anniversary
  (`collective_exit_m - 1` a multiple of 12, so a mid-year exit is not built, the premium changing only there); not at
  issue (`k_E` at least 1); before the end of the premium term; not beside a *Beitragsfreistellung* election, a
  reinstatement, a paid-up state at the valuation or a premium pause; not for a makler contract, whose surcharge is not
  re-struck; and a premium of issue and a new premium that are positive. An exit that is not in the future is past and
  inert, as every event is.
- **Not followed.** The riders' premiums do not follow the factor, and the premium equivalence `check_equivalence` reads
  the tariff at issue and is not changed.
- **Shipped points.** No shipped point carries `kollektiv`; point 21 carries `collective_exit_m` = 109 on an `einzel`
  tariff, so it is inert and no shipped point moves. The rule is **[std]**: no German wording located states how a group
  contract is re-priced on leaving its agreement; the equivalence on the remaining terms and the anniversary timing are the
  task's reading. Nothing was executed, because there is no shell.

### The Mitversicherung (`coinsurance_share`)

**[std], decision of 2026-11-27 (task Mitversicherung).** Under a coinsurance the carrier holds a share of the contract,
`coinsurance_share`, above 0 to 1. Its cash flows and balances enter at that share, and nothing else of the contract
moves. The switch is the model point's column, read by `coinsurance_share()`, which raises on a value outside (0, 1].
Every shipped point carries 1.0, so the share is 1 and no value moves.

- **The count carries the share.** `pols_if(t_start())` is `coinsurance_share()` times `pols_if_init()`, the core's
  opening count of the contract times the share. The product's `pols_if(t)` is the recursion from there, a product of
  survival factors on that opening value, so every later `pols_if(t)`, `pols_death(t)`, `pols_lapse(t)` and
  `pols_maturity(t)` is the share times the contract's own. `pols_prem(t)` under termfix starts on the same value.
- **Flows and totals.** The cash flows are sums over the policies in force weighted by these counts: `premiums` (through
  `pols_prem`), `claims` by kind, `expenses`, `commissions`, `loan_cf`, `fees_cf`, the *Barauszahlung* `claims_partial`, the
  per-policy *Stückkosten* and the claim expense. The frame's `pols_if` column is the carrier's count. The frame
  totals of `result_cf` and `net_cf` are the share of the contract's.
- **Per-policy amounts.** The premium rate, the sum insured per policy, `res_pp`, `av_sur_pp`, the premium struck by the
  equivalence, the Zillmer amount and the other per-policy cells of `result_surplus()` are rates and are **not** scaled;
  they are the same for the carrier and the contract. The equivalence, the pricing and the reserves are unchanged.
- **Checks.** `check_decrement_closure_resid` closes on the carrier's opening count, `coinsurance_share()` times
  `pols_if_init()`, so it is changed; its tolerance is not. `check_pols_roll_fwd` and the other checks read the
  recursion, the per-policy amounts or tolerances that do not change, and close at any share.
- **Not modelled.** A share that differs between the premium and the benefits of one contract; a share that changes in
  the term; and any settlement between the co-insurers. The carrier's share is the same on every slice of the contract.
- **Schema point 16.** The table row 16 carries `coinsurance_share` = 0.5 on contract `DE-KLV-0002`, which point 2
  computes. With the share read, point 16 now computes at half of point 2's counts and flows, so it no longer equals
  point 2 (see "The points of the schema build"). The table is not changed here; the value of row 16 is the table's own
  and its consequence is open for the owner.
- **Shipped points.** None moves; the table is not changed. The rule is **[std]**: no German endowment wording located
  states a coinsurance of an endowment; the proportional reading is the task's.

### The Beitragsbefreiung (waiver of premium of the disability rider, `di_waiver`)

**[std], decision of 2026-11-27 (task Beitragsbefreiung).** Where the model point insures the waiver of premium on
disability (`di_waiver` = 1, the disability rider `di` of `rider_agreed`), the rider costs 3 % of the contract's
instalment, and each year 0,3 % of the premium-paying policies become disabled. For a disabled policy the rider pays
the premium to the end of the premium term. The rider ends with the *Beitragsfreistellung*, through the state of
the contract (`rider_prem_states` is `paying` only). Product-spec.md footnote 89.

- **Switch and items.** `di_waiver` is the model point's column, read by `di_waiver()`, 0 on every shipped point, so no
  shipped point moves. The two rates are items of `param_tariff_type.csv`: `di_waiver_prem_share` (0,03) read by
  `di_waiver_prem_share()`, and `di_waiver_incidence` (0,003 a year) read by `di_waiver_inc_m()`, which takes the
  geometric twelfth of the annual rate, as the lapse and the mortality do.
- **The waived ledger.** `pols_waiver(t)` is the count of waived policies at the start of month t, zero where the switch
  is 0, before `t_start()` and at it. Each month the rider stands for the contract (`rider_in_force("di", t - 1)`, that is
  paying and before the end of the premium term), a share `di_waiver_inc_m()` of the paying policies
  (`pols_prem_base(t - 1)` less `pols_waiver(t - 1)`) becomes waived; the waived ones and the new ones then leave with the
  decrements of the month, the joint mortality `joint_mort_rate_mth` (the termfix mortality `mort_rate_mth` under
  termfix) and the lapse `lapse_rate_mth`, exactly as the in-force count `pols_if` does. Recursion:
  `pols_waiver(t) = (pols_waiver(t-1) + new(t-1)) (1 - q(t-1)) (1 - w(t-1))`.
- **Premium count.** `pols_prem(t)` is `pols_prem_base(t)` less `pols_waiver(t)`. The former body of `pols_prem` (the
  core's `pols_if` for every tariff but termfix, the termfix premium-paying cohort under it) is `pols_prem_base`, so the
  waived policies are still in the in-force count `pols_if`, the decrements and the reserve, and only the premium count
  leaves them out. With the switch 0 the subtraction is of 0 and the count is unchanged bit for bit.
- **The premium of the rider.** `rider_prem_inst_pp("di", t)` is 3 % of `prem_inst_pp(t)`, the instalment collected in
  the month, which is zero where no instalment falls due or where the premium does not flow. `rider_premiums(t, "di")`
  is that per policy times `pols_prem(t)` where the rider stands. The product's `premiums(t)` adds it to the contract's
  premium income, so `premiums`, `net_cf` and `check_net_cf` carry it.
- **The premium paid for the waived policies.** `premiums(t)` adds `prem_inst_pp(t) x pols_waiver(t)`: the premium of the
  waived policies is paid by the rider and is income of the company, so the premium income of the contract is that of
  all the policies in force, the rider paying for the disabled ones. `rider_benefit_pp("di", t)` is that instalment per
  policy in force, `prem_inst_pp(t) pols_waiver(t) / pols_if(t)`, and so `claims_rider(t)` is the premium the rider pays
  on the waived policies. The column `claims_rider` enters neither `net_cf` nor a check (docs/core.md, rule 2), and the
  premium it pays is already in `premiums`; so the waiver is cash-neutral in the statement, and its cost to the company
  is the reserve held on policies that no longer pay (open, see below).
- **The end.** `rider_end_mth("di")` is `prem_term_m()` where `di_waiver` is 1 and `di_rider_annuity` is 0, so the rider stands
  only in the months of the premium term (with an annuity the rider has no end of its own, "The Berufsunfähigkeitsrente"); a premium state other than `paying` (the paid-up election, a pause, arrears, a deferral, a
  single premium) ends it as the core's rule does. A waived policy after the end of the premium term carries no premium
  and no rider premium, and the ledger still counts it, so that the in-force count and the ledger stay in step.
- **Checks.** `check_pols_roll_fwd`, `check_decrement_closure` and the equivalence read `pols_if`, the premium and the
  reserve per policy, none of which changes with the switch 0 or 1; no `check_` cell changes. `check_net_cf` rebuilds
  from `premiums`, which carries the new terms, and the rider's stream is not in `net_cf_outgo_columns`.
- **Open.** (1) `CARRIED_COLUMNS` of `tests/helpers.py` and `CORE_CELLS` of `tests/test_core.py` must list the new
  overrides and the column `di_waiver` for this product; the tests are not changed here (instructed), so the list is open
  for the owner. (2) The waiver premium is cash-neutral in the statement, so the cost of the waiver is the reserve, as no
  premium is lost; whether the rider's own reserve, its premium and the 3 % carry a cost of the waiver is the owner's
  question. (3) Termfix: the waived count reduces the premium-paying cohort of footnote 74 by the same ledger; not tested.
  (4) Nothing was run: the change is written without a shell.
- **Shipped points.** None moves; the model point table is not changed. The rule is **[std]**: no German wording located
  states the premium waiver of the disability rider of an endowment or its incidence of 0,3 %; the 3 % and the 0,3 % are
  the task's figures, and the expected cost of the waiver is not established.

### The Berufsunfähigkeitsrente (`di_rider_annuity`)

**[std], decision of 2026-11-27 (task Berufsunfähigkeitsrente).** Where `di_rider_annuity` is above 0, the disability rider
pays that annual annuity on a claim to the end of the policy, and its premium is 4 % of the annual annuity a year.
Product-spec.md footnote 91.

- **The claim ledger.** `pols_dis_annuity(t)` is the count of policies in claim at the start of month t: zero where
  `di_rider_annuity` is 0, before `t_start()` and at it. Each month `t - 1` of the premium term
  (`duration_mth(t - 1) < prem_term_m()`) on which the rider stands (`rider_in_force("di", t - 1)`), a share
  `di_annuity_inc_m()` of the policies in force not yet in claim (`pols_if(t - 1) - pols_dis_annuity(t - 1)`) becomes
  disabled. The claimed ones and the new ones leave with the decrements of the month, the joint mortality
  `joint_mort_rate_mth` (the termfix mortality `mort_rate_mth` under termfix) and the lapse `lapse_rate_mth`, as
  `pols_waiver` does. Recursion: `pols_dis_annuity(t) = (pols_dis_annuity(t-1) + new(t-1)) (1 - q(t-1)) (1 - w(t-1))`.
  The incidence is the item `di_annuity_incidence` (0,003 a year) of `param_tariff_type.csv`, the same rate as the
  waiver's; a separate item, so that the two can be set apart.
- **The benefit.** `rider_benefit_pp("di", t)` adds `di_rider_annuity() / 12 x pols_dis_annuity(t) / pols_if(t)` to the
  waiver's part, so `claims_rider(t)` is the twelfth of the annuity times the claimed policies, paid at the start of the
  month as the other benefits are. The rider stands in the state `paying`, and `rider_end_mth("di")` is -1 where there is
  no waiver, so the annuity runs to the frame's end (the *Ablauf*) and not only to the end of the premium term; a waiver
  without an annuity keeps its end at the premium term.
- **The premium.** `rider_prem_inst_pp("di", t)` adds `di_annuity_prem_share() x di_rider_annuity() / instalments_mth(t)`
  in the months a premium instalment falls due and flows (`prem_due(t)`, `prem_flows(t)`), on a `regular` premium only; a
  single premium carries no rider premium. `rider_premiums(t, "di")` is that per policy times `pols_prem(t)`, where the
  rider stands, and `premiums(t)` carries it beside the contract's premium. Since `prem_due` is false from the end of the
  premium term, the premium stops there.
- **The statement.** `claims_rider` is an outgo of the statement from now on: `net_cf(t)` subtracts it, and
  `net_cf_outgo_columns()` names it after `claims_partial`, so `check_net_cf_resid` rebuilds the statement from the frame with
  it, and `check_net_cf` closes without a change. The change also reaches the waiver: the premium the rider pays for the
  waived policies is in `premiums` and in `claims_rider`, so with the subtraction it is cash-neutral in `net_cf`, as footnote 89
  and `model.md` already describe it (before this change `net_cf` carried that premium as income without the outgo).
  On the shipped points `claims_rider` is 0, so `net_cf` is unchanged there.
- **Checks.** No `check_` cell is changed. `check_net_cf` and `check_net_cf_resid` read the frame with the new outgo
  column; `check_pols_roll_fwd` and `check_decrement_closure` read `pols_if`, which the claims do not change.
- **Not modelled.** The reserves and the first-order premium equivalence (see "The first-order basis and the pricing
  equivalence") do not include the annuity or its premium, so the expected cost of the rider and the 4 % are not checked
  against a price. A *Beitragsfreistellung* ends the rider's standing (`rider_prem_states` is `paying` only), so an annuity in
  payment ends with it; whether it should continue is open for the owner (footnote 91). The premium of the waived policies
  for the rider's annuity is charged on the premium-paying count `pols_prem`, so a waived policy pays no annuity premium;
  this too is the owner's question.
- **Open.** (1) `CARRIED_COLUMNS` of `tests/helpers.py` and `CORE_CELLS` of `tests/test_core.py` must list the new overrides
  (`pols_dis_annuity`, `rider_prem_inst_pp`, `rider_benefit_pp`, `rider_end_mth`, `net_cf`, `net_cf_outgo_columns`) and the
  column `di_rider_annuity` for this product; the tests are not changed here (instructed), so the list is open for the owner.
  (2) Nothing was run: the change is written without a shell.
- **Shipped points.** None moves; the model point table is not changed. The rule is **[std]**: no German wording located
  states the price or the incidence of a disability annuity of an endowment; the task's 4 % and 0,3 % are the figures.

### The Unfalltod (`accident_rider_sum`)

**[std], decision of 2026-11-27 (task Unfalltod).** Where `accident_rider_sum` is above 0 the contract insures the rider
`accident`: on an accidental death the rider pays that sum, 5 % of the deaths, and its premium is 0,8 per mille of the sum
a year, while the premium runs. Product-spec.md footnote 92.

- **The benefit.** `rider_benefit_pp("accident", t)` is `accident_rider_sum() x accident_death_share() x joint_mort_rate_mth(t)`,
  the sum times the accidental share (`accident_death_share`, 0,05, an item of `param_tariff_type.csv`) times the death rate
  the model uses for the contract's own deaths. `rider_claims` multiplies it by `pols_if(t)` and so `claims_rider(t)` is the
  sum times 5 % of `pols_death(t)`, paid at the start of the month as the other benefits are. Under termfix the benefit is 0,
  as `pols_death` is 0 there (no death is paid on death, footnote 74).
- **The end.** `rider_end_mth("accident")` is `prem_term_m()` on a `regular` premium and 0 on a single premium (the rider never
  stands). The rider stands in the state `paying` (`rider_prem_states`, the core's default), so it ends with the premium
  term, where the state of a contract with no *Beitragsfreistellung* would otherwise run on to the *Ablauf*, and it ends with
  a *Beitragsfreistellung* as `paid_up` does. A waiver of premium (`prem_status` `waiver`) runs as `paying`, so the rider
  stands in it to the end of the premium term.
- **The premium.** `rider_prem_inst_pp("accident", t)` is `accident_prem_rate() x accident_rider_sum() / instalments_mth(t)` in
  the months a premium instalment falls due and flows (`prem_due(t)`, `prem_flows(t)`), on a `regular` premium only.
  `rider_premiums(t, "accident")` is that per policy times `pols_prem(t)`, where the rider stands, and `premiums(t)` carries it
  beside the contract's premium and the other rider's premium. Since `prem_due` is false from the end of the premium term, the
  premium stops there too.
- **The statement.** `claims_rider` already is an outgo of `net_cf` (footnote 91), so the accidental sum is subtracted there and
  `check_net_cf` rebuilds it from the frame without a change. The premium is income of `premiums`, as the other riders' premiums
  are.
- **Checks.** No `check_` cell is changed. `check_pols_roll_fwd`, `check_decrement_closure` and the reserve checks read the
  contract's own counts, which the rider does not change.
- **Not modelled.** The sum is an additional payment beside the contract's death benefit, not a substitute for it, and it is
  paid on the deaths of the joint mortality whether or not the death falls in the *Wartezeit* of the tariff sterbegeld
  (footnote 80), which the rider does not have. The reserves and the premium equivalence do not include the rider or its
  premium.
- **Open.** (1) `CARRIED_COLUMNS` of `tests/helpers.py` and `CORE_CELLS` of `tests/test_core.py` must list the new overrides
  (`accident_death_share`, `accident_prem_rate`, `rider_prem_inst_pp`, `rider_benefit_pp`, `rider_end_mth`, `premiums`) and the
  column `accident_rider_sum` for this product; the tests are not changed here (instructed), so the list is open for the owner.
  (2) Nothing was run: the change is written without a shell.
- **Shipped points.** None moves; the model point table is not changed. The rule is **[std]**: no German wording located
  states the price or the accidental share of an accidental death rider of an endowment; the task's 0,8 per mille and 5 % are
  the figures.

### The Risikozusatz (`risk_rider_sum`)

**[std], decision of 2026-11-27 (task Risikozusatz).** Where `risk_rider_sum` is above 0 the contract insures the rider
`risk`: on every death the rider pays that sum in addition to the contract's death benefit, and its premium is the risk
premium on the tariff's death table, while the premium runs. Product-spec.md footnote 93.

- **The benefit.** `rider_benefit_pp("risk", t)` is `risk_rider_sum() x joint_mort_rate_mth(t)`, the sum times the death
  rate the model uses for the contract's own deaths. `rider_claims` multiplies it by `pols_if(t)`, so `claims_rider(t)` is
  the sum times `pols_death(t)`, paid at the start of the month as the other benefits are. Under termfix the benefit is 0,
  as `pols_death` is 0 there (footnote 74).
- **The premium.** `rider_prem_inst_pp("risk", t)` is `mort_rate_tariff(t, "prem") x risk_rider_sum() / instalments_mth(t)` in
  the months a premium instalment falls due and flows (`prem_due(t)`, `prem_flows(t)`), on a `regular` premium only. The
  rate is the first-order death rate of the premium basis at the attained age of month t, the tariff's own table as the
  premium equivalence reads it (`mort_rate_tariff_at_age`, the unisex blend of `mort_table`, `mort_be_factor` not applied, no
  `rating_add_permille`). Under the tariff kapitalisierung the rate of the premium basis is 0, so its rider premium is 0 too.
  `rider_premiums(t, "risk")` is that per policy times `pols_prem(t)`, where the rider stands, and `premiums(t)` carries it
  beside the contract's premium and the other riders' premiums. Since `prem_due` is false from the end of the premium term,
  the premium stops there too.
- **The end.** `rider_end_mth("risk")` is `prem_term_m()` on a `regular` premium and 0 on a single premium (the rider never
  stands), as for the accident rider. The rider stands in the state `paying` only, so it ends with the premium term and with
  a *Beitragsfreistellung*.
- **The statement.** `claims_rider` already is an outgo of `net_cf` (footnote 91) and `rider_claims` sums over `riders()`,
  which includes `risk` through the core, so the term sum is subtracted there and `check_net_cf` rebuilds it from the frame
  without a change. The premium is income of `premiums`.
- **Checks.** No `check_` cell is changed. `check_pols_roll_fwd`, `check_decrement_closure` and the reserve checks read the
  contract's own counts, which the rider does not change.
- **Not modelled.** The reserves and the premium equivalence do not include the rider or its premium, so the rider is priced
  on the tariff table alone, without the best estimate's safety step. A single premium carries no rider, as for the accident
  rider. The sum is an additional payment beside the death benefit.
- **Open.** (1) `CARRIED_COLUMNS` of `tests/helpers.py` and `CORE_CELLS` of `tests/test_core.py` must list the new overrides
  (`rider_prem_inst_pp`, `rider_benefit_pp`, `rider_end_mth`, `premiums`) and the column `risk_rider_sum` for this product;
  the tests are not changed here (instructed), so the list is open for the owner. (2) Nothing was run: the change is written
  without a shell.
- **Shipped points.** None moves; the model point table is not changed. The rule is **[std]**: no German wording located
  states the price of a term rider of an endowment; the tariff's table as the premium basis and the sum on every death are
  the task's reading.

### The Schwere Krankheit (`ci_share`)

**[std], decision of 2026-11-27 (task Schwere Krankheit).** Where `ci_share` is above 0 the contract takes the advance on a
critical illness: that share of the sum is paid early, and the sum falls by the amount paid. Product-spec.md footnote 94.

- **The incidence.** `ci_inc_m(t)` is the monthly rate of the advance: the annual death probability `q = 1 - (1 - m)^12` of the
  month's rate `m` (`ci_death_rate_mth`, the joint rate `joint_mort_rate_mth`, under termfix `mort_rate_mth`), times the
  factor `ci_incidence_factor()` of 1,5 (an item of `param_tariff_type.csv`), capped at 1, turned into a monthly rate as the
  geometric twelfth, `1 - (1 - q_ci)^(1/12)`.
- **The ledger.** `pols_ci(t)` counts the policies in force at the start of month `t` that have taken the advance. Each month a
  fraction `ci_inc_m` of the unclaimed in-force, `pols_if - pols_ci`, takes it, and the claimed ones leave with the
  decrements: `pols_ci(t+1) = (pols_ci(t) + new(t)) x surv(t) x (1 - lapse_rate_mth(t))`, with `surv` the joint survival
  (1 under termfix, where the in-force does not fall by death). The claimed share `f = pols_ci / pols_if` is therefore
  constant across the decrements, so a claimed share is exact on the in-force. Each policy takes the advance once.
- **The benefit.** `ci_benefit_pp(t)` per policy in force is `ci_share x [S new / n - f (SD q_d + S m)]`: `S` is the guaranteed
  sum `sum_insured_pp(duration(t))`, `SD = S x death_ratio()`, `n = pols_if(t)`, `new = (n - pols_ci) x ci_inc_m`, `q_d` the
  death rate of the claims (`joint_mort_rate_mth`, 0 under termfix as `pols_death` is), and `m = pols_maturity / n`. The first
  term is the advance paid to the new claimants; the second is the reduction of the death and maturity sums that the claimed
  policies no longer receive, since their sum falls by `ci_share x S`. `rider_claims` multiplies it by `n`, so the rider's
  column `claims_rider` is `ci_share x [S new - pols_ci x (SD q_d + S pols_maturity / n)]`, an outgo of `net_cf`: the advance
  is paid in the month it is taken, and the reduction is booked in the month of the claimed death or of the maturity.
- **The rider.** `"ci"` is added to the core's `riders()` in the product, and `rider_agreed_other("ci")` is `ci_share() > 0`.
  `rider_prem_states("ci")` holds the advance in every premium state (`paying`, `complete`, `paid_up`, `deferred`, `paused`,
  `arrears`, `waiver`, `dormant`), since the advance is a benefit of the policy and not of its premium; the other riders
  stand in `paying` only, as in the core. `rider_end_mth("ci")` is -1 (no end of its own) and `rider_prem_inst_pp("ci")` is 0,
  so the advance has no premium and `premiums` is unchanged.
- **The statement.** `claims_rider` is an outgo of `net_cf`, and `check_net_cf` rebuilds it from `net_cf_outgo_columns`
  without a change.
- **Not modelled.** The reserves (`res_pp`, `res_death_pp`), the surrender values and the premium equivalence still read the
  full sum, so the reduction of the sum is a cash-flow correction only; the lapse of a claimed policy is paid at the usual
  surrender value on the full sum. `check_res_roll_fwd` (the Fackler recursion) reads the reserves, not the claims, and is
  therefore not changed by the advance; it does not test the advance. The guaranteed sum is used for the reduction, not the
  surplus, so the bonus balances of a claimed policy are not reduced.
- **Shipped points.** None moves: every shipped point carries `ci_share` 0.0, so `pols_ci` is 0, `ci_benefit_pp` is 0, and the
  rider's premium and benefit add 0.0 to `premiums` and `claims_rider`.
- **Open.** (1) `CARRIED_COLUMNS` of `tests/helpers.py` and `CORE_CELLS` of `tests/test_core.py` must list the new overrides
  (`riders`, `rider_agreed_other`, `rider_prem_states`, `ci_benefit_pp`, `pols_ci`, `ci_inc_m`, `ci_death_rate_mth`) and the
  column `ci_share` for this product; the tests are not changed here (instructed), so the list is open for the owner. (2) The
  reserve of a claimed policy is not released by the advance and the reserves do not read the reduced sum (see "Not modelled").
  (3) Nothing was run: the change is written without a shell.

### The Pflege-Zusatz (`care_rider_annuity`)

**[std], decision of 2026-11-27 (task Pflege-Zusatz).** Where `care_rider_annuity` is above 0 the contract insures the rider
`care`: it pays that annual annuity on a care-dependency to the end of the policy, and its premium is 2 % of the annual
annuity a year, while the premium runs. The incidence is 0,2 % a year from the attained age of 60, and none before it.
Product-spec.md footnote 95.

- **The claim ledger.** `pols_care_annuity(t)` is the count of policies in claim at the start of month t: zero where
  `care_rider_annuity` is 0, before `t_start()` and at it. Each month `t - 1` of the premium term
  (`duration_mth(t - 1) < prem_term_m()`) on which the rider stands (`rider_in_force("care", t - 1)`), a share
  `care_annuity_inc_m(t - 1)` of the policies in force not yet in claim (`pols_if(t - 1) - pols_care_annuity(t - 1)`)
  becomes care-dependent. The claimed ones and the new ones leave with the decrements of the month, the joint mortality
  `joint_mort_rate_mth` (the termfix mortality `mort_rate_mth` under termfix) and the lapse `lapse_rate_mth`, as
  `pols_dis_annuity` does. Recursion: `pols_care_annuity(t) = (pols_care_annuity(t-1) + new(t-1)) (1 - q(t-1)) (1 - w(t-1))`.
- **The age gate.** `care_annuity_inc_m(t)` is 0 where the attained age `age(t)` is below `care_annuity_min_age` (60, an item
  of `param_tariff_type.csv`); from that age it is the geometric twelfth of `care_annuity_incidence` (0,002 a year). The gate
  reads the age of the month the incidence is struck in (`t - 1`), so a policy that reaches 60 in a month is exposed from
  the next month on. A claim made before the gate stays in claim after it.
- **The benefit.** `rider_benefit_pp("care", t)` is `care_rider_annuity() / 12 x pols_care_annuity(t) / pols_if(t)`, so
  `claims_rider(t)` is a twelfth of the annuity times the claimed policies, paid at the start of the month as the other
  benefits are. The rider stands in the state `paying` and `rider_end_mth("care")` is -1, so the annuity runs to the frame's
  end (the *Ablauf*) and not only to the end of the premium term, as the disability annuity does.
- **The premium.** `rider_prem_inst_pp("care", t)` is `care_annuity_prem_share() x care_rider_annuity() / instalments_mth(t)`
  in the months a premium instalment falls due and flows (`prem_due(t)`, `prem_flows(t)`), on a `regular` premium only; a
  single premium carries no rider premium. `rider_premiums(t, "care")` is that per policy times `pols_prem(t)`, where the
  rider stands, and `premiums(t)` carries it beside the contract's premium. Since `prem_due` is false from the end of the
  premium term, the premium stops there.
- **The statement.** `claims_rider` is an outgo of `net_cf` (`net_cf_outgo_columns()` names it), so `check_net_cf_resid`
  rebuilds the statement with the annuity and `check_net_cf` closes without a change.
- **Checks.** No `check_` cell is changed. `check_pols_roll_fwd` and `check_decrement_closure` read `pols_if`, which the
  claims do not change; `check_net_cf` reads the premium and the outgo through the frame.
- **Not modelled.** The reserves and the first-order premium equivalence do not include the annuity or its premium, so the
  expected cost of the rider and the 2 % are not checked against a price. A *Beitragsfreistellung* ends the rider's
  standing (`rider_prem_states` is `paying` only), so an annuity in payment ends with it; whether it should continue is
  open for the owner, as for the disability annuity (footnote 91).
- **Open.** (1) `CARRIED_COLUMNS` of `tests/helpers.py` and `CORE_CELLS` of `tests/test_core.py` must list the new overrides
  (`pols_care_annuity`, `care_annuity_inc_m`, `rider_prem_inst_pp`, `rider_benefit_pp`, `premiums`) and the column
  `care_rider_annuity` for this product; the tests are not changed here (instructed), so the list is open for the owner.
  (2) Nothing was run: the change is written without a shell.
- **Shipped points.** None moves; the model point table is not changed. The rule is **[std]**: no German wording located
  states the price, the incidence or the age limit of a long-term care rider of an endowment; the task's 2 %, 0,2 % and
  age 60 are the figures.

### The Hinterbliebenenzusatz (`survivor_rider_annuity`)

**[std], decision of 2026-11-27 (task Hinterbliebenenzusatz).** Where `survivor_rider_annuity` is above 0 the contract insures
the rider `survivor`: after the death of the insured it pays that annual annuity to the end of the policy. The task states no
premium, so the rider has none. Product-spec.md footnote 96.

- **The claim ledger.** `pols_survivor_annuity(t)` is the count of claims at the start of month t: zero where
  `survivor_rider_annuity` is 0, before `t_start()` and at it. Recursion: `pols_survivor_annuity(t) = pols_survivor_annuity(t-1)
  + new(t-1)`, where `new(t-1) = pols_death(t-1)` (`pols_if(t-1) joint_mort_rate_mth(t-1)`) if `rider_in_force("survivor", t-1)`,
  and 0 otherwise. The ledger has no decrement: a claim is a dead insured, and the survivors' own mortality is not modelled, so
  the annuity runs to the end of the policy.
- **The benefit.** `rider_benefit_pp("survivor", t)` is `survivor_rider_annuity() / 12 x pols_survivor_annuity(t) / pols_if(t)`,
  so `claims_rider(t)` is a twelfth of the annuity times the claims, paid at the start of the month as the other benefits are.
  The claims are a count of their own, not a share of the in-force; the division by `pols_if(t)` is undone by the core's
  `rider_claims`, which multiplies by `pols_if(t)`.
- **The premium states.** `rider_prem_states("survivor")` is the tuple of `ci` (all eight states), so the rider stands in every
  premium state and the claim is paid to the end of the policy whatever the premium state (`rider_end_mth` stays -1). A death
  after the end of the premium term is therefore covered as well. This is a reading of the task's "bis zum Ablauf", not a
  premium decision.
- **The premium.** None: `rider_prem_inst_pp("survivor", t)` stays 0.0, and `premiums` and `net_cf` carry no rider premium.
  The cover is unpriced; the owner's premium decision is open.
- **Termfix.** `pols_death` is 0 under termfix (footnote 74), so no claim arises there, as the term rider's sum is not paid on
  death there either.
- **The statement.** `claims_rider` is an outgo of `net_cf` (`net_cf_outgo_columns()` names it), so `check_net_cf_resid`
  rebuilds the statement with the annuity and `check_net_cf` closes without a change.
- **Checks.** No `check_` cell is changed. `pols_if` is not changed by the ledger, so `check_pols_roll_fwd` and
  `check_decrement_closure` read the same counts as before.
- **Open.** (1) The premium of the rider, see above. (2) `CARRIED_COLUMNS` of `tests/helpers.py` and `CORE_CELLS` of
  `tests/test_core.py` must list the new overrides (`pols_survivor_annuity`, `rider_benefit_pp`, `rider_prem_states`) and the
  column `survivor_rider_annuity` for this product; the tests are not changed here (instructed), so the list is open for the
  owner. (3) Nothing was run: the change is written without a shell.
- **Shipped points.** None moves; the model point table is not changed. No parameter item is added.

### The surplus of the riders (`rider_surplus_share`)

**[std], decision of 2026-11-27 (task Überschuss der Bausteine).** The surplus share of a rider flows into the surplus of the
main contract, after the riders' group of footnotes 89 to 96. Product-spec.md footnote 97.

- **The base.** `rider_premiums(t)` (the core's total over `riders()`) summed over the twelve months of policy year k, months
  `max(t_start(), 12k)` to `min(12k + 12, proj_len())`. The premium income of the riders is the base; the survivors' annuity and the
  advance carry none.
- **The rate.** `rider_surplus_share()` reads `rider_surplus_share` of `param_tariff_type.csv`. It is 0.0 in the shipped table, since
  the task sets no level and no German source gives one; the mechanism is off until a share is entered.
- **The amount per policy.** `rider_surplus_pp(k) = rider_surplus_share() x (sum of rider_premiums over the year) / pols_if(12k)`,
  zero where the share is 0, before `k_start()`, or where `pols_if(12k)` is 0. The division by `pols_if(12k)` matches the weight
  of `av_sur(k) = av_sur_pp(k) x pols_if(12k)`, so the year's aggregate balance is the share of the rider premium income.
- **The entry.** `surplus_credit_pp(k) = surplus_total_pp(k) + base_surplus_pp(k) + rider_surplus_pp(k)`. The rider part is therefore
  allocated by `surplus_use_of(k)` like the other streams: under `ansammlung` (and the accumulating uses) it goes to the pool
  `pool_credit_pp`, under `bonus`, `bar`, `todesfallbonus` and `beitragsverrechnung` it is applied as their surplus is. The task asks
  for the Guthaben; the base run's `ansammlung` gives exactly that, and the other uses are the contract's existing rules, not new ones.
- **Checks.** No `check_` cell is changed. `check_surplus_roll_fwd_resid` reads `surplus_credit_pp(k)` as its credit `C(k)` in every
  leg, so the ledger closes with the rider part in it. `check_net_cf` is unaffected: the surplus is not an outgo of `net_cf` in the
  projected statement (the balance is paid through the benefits, as before).
- **Circularity.** `rider_premiums` reads `pols_prem` and `rider_in_force`, which read the premium state and the decrements. Not
  verified by a run: a reader should confirm that none of them reaches `surplus_credit_pp`, which would make it a cycle.
- **Open.** (1) The level of `rider_surplus_share`. (2) Whether the rider surplus should be struck on the rider premium or on the
  rider's own expected margin; the task names the surplus share only. (3) Nothing was run: the change is written without a shell.
- **Shipped points.** None moves: the share is 0 and no rider is insured on a shipped point.

### The waiver already granted (`prem_status` = `waiver`)

**[std], decision of 2026-11-27 (task Schon befreit).** A model point with `prem_status` `waiver` has its premium waived
already: from the valuation date the disability rider pays the premium, and the customer pays nothing. The contract runs
as premium-paying (`paying`), product-spec.md footnote 90.

- **Switch.** The status needs `di_waiver` = 1 (the rider's waiver of premium insured, footnote 89), as `docs/vorbau.md`
  states; `pols_waiver` raises a `ValueError` otherwise, so the premium cannot be left without a payer.
- **The state.** `prem_status_raw` maps `waiver` to `paying` in every month, before any pause, deferral or arrears
  (none of which the model point can carry with it). The core's `is_prem_waived` is therefore `False` on this product;
  no rule reads that question. An agreed *Beitragsfreistellung* (`pup_m`) still turns the state `paid_up` as for a paying
  contract. Because the state is `paying`, `prem_flows`, the reserves and the benefits are those of a premium-paying
  contract, and `rider_in_force("di", t)` holds, so the rider stands to the end of the premium term.
- **The waived count.** `pols_waiver(t)` is `pols_prem_base(t)` for every `t` from `t_start()` to the frame's end, the whole
  premium-paying cohort waived at once. The incidence `di_waiver_inc_m` is not applied and the recursion of footnote 89
  is not read. Under termfix the cohort is the premium cohort (footnote 74), so the count is taken from it, not from
  `pols_if`, and `pols_prem` cannot go negative.
- **The premium.** `pols_prem(t)` is `pols_prem_base(t) - pols_waiver(t)`, zero, so the customer's premium
  (`prem_inst_pp(t) pols_prem(t)`) and the rider's 3 % (`rider_premiums`, on `pols_prem`) are zero. The premium of the
  waived policies, `prem_inst_pp(t) pols_waiver(t)`, is the rider's payment and income of the company in `premiums`, the
  same statement as footnote 89; `rider_benefit_pp("di", t)` is then the instalment per policy in force.
- **Shipped points.** None moves: every shipped point carries `paying`. The model point table is not changed.
- **Open.** (1) The status is the task's reading; whether the rider's 3 % should be charged on a waived contract, and
  whether the rider's own reserve carries a cost, is the owner's question, as in footnote 89. (2) `CARRIED_COLUMNS` and
  `CORE_CELLS` in `tests/` are not updated (tests may not be changed), so the overrides `pols_waiver` and
  `prem_status_raw` are open for the owner. (3) Nothing was run: the change is written without a shell. The checks are
  not changed: `check_net_cf` rebuilds from `premiums`, `check_pols_roll_fwd` and `check_decrement_closure` read `pols_if`,
  none of which the status changes in its form.

### The age at issue before 1994

Task decision of 2026-11-27 [std] (product-spec.md, footnote 98). For a model point of a generation before
1994, `tariff_generation()` below 1994 (1942, 1967, 1987), the age at issue is the difference of the calendar
years, `issue_age() = issue_year() - birth_year()`: the *Beginnjahr* less the *Geburtsjahr*. From generation
1994 on the cell keeps the model point's `issue_age` column, the age last birthday at issue (footnote 6). The
override is the cell `issue_age()` of `KLV_DE_S/Projection`, and every cell that reads `issue_age()` takes the
value of the generation: `age(t) = issue_age() + duration(t)`, the Ablauf and horizon ages, the premium term
`prem_term_m()`, and the sterbegeld ages `sterbegeld_issue_age()`. The columns `issue_year` and `birth_year` are
read as they are; the model point table and the column `issue_age` are not changed. Where the years differ from
the age last birthday, the calendar difference governs the older generations' contracts. No shipped point is of
a generation before 1994, so no shipped point moves, and the `check_` cells of this product do not read
`issue_age()` against the calendar years, so no check changes.

### The surrender floor of generations up to 2007

Task decision of 2026-11-27 [std] (product-spec.md, footnote 99). For a model point of a generation up to 2007,
`tariff_generation()` at most `surr_half_net_to_gen()` = 2007 (1942, 1967, 1987, 1994, 2000, 2002, 2004, 2005,
2006, 2007), the *Rückkaufswert* is at least `surr_half_net_share()` = 0,5 of the *ungezillmerte Deckungskapital*.
The test is `surr_half_net_active()`; a generation from 2008 on, or the value 0 of the item, switches the rule off.

The reserve is `res_unzill_pp(k)`: :func:`res_net_pp` on the surrender bases (`surr`), the premium-paying
construction with no acquisition cost, which is what `res_zill_pp` becomes where `zillmer_on` is 0. Once the
contract is *beitragsfrei* it is the paid-up endowment bought, `bfz_si_pp() * pu_single_prem(k, "surr")`, blended by
`pu_share` exactly as `res_pp` blends its own construction. The reserve is read at the date of the § 169 value it
floors, `res_unzill_close_pp(t)`: `res_unzill_pp(duration(t) + 1)` in an anniversary month and
`res_unzill_pp(duration(t))` in every other, the twin of `res_guar_close_pp`, so the floor is the reserve struck at
the last anniversary.

`surr_half_net_floor_pp(t)` is `surr_half_net_share() * res_unzill_close_pp(t)` where the rule is active **and**
`surr_gate_open(t)` holds; elsewhere it is 0. The gate comes first: generations 1942, 1967 and 1987 pay no
*Rückkaufswert* before three annual premiums (footnote 24), and a floor cannot make a closed gate payable.
`surr_value_pp(t)` returns `max(payable, vl_prem_floor_pp(t), surr_half_net_floor_pp(t))`, so the floor is the last
word: the *Stornoabzug*, the open acquisition cost, the premium deposit and the set-off are taken first, and the
payable value is then raised to the floor. A surrender value that the deductions had driven below half the
unzillmerte reserve is therefore lifted to it, which is the point of the rule.

The rule touches only `surr_value_pp`, and through it `benefit_lapse_pp`, the suicide benefit and the calls. It
does not read or change `res_guar_pp`, `res_zill_pp`, `res_min_pp` or `res_pp`, so the § 169 floor, the paid-up
sum `bfz_si_pp` and the reserves are as before. The `check_` cells stay valid without change: `check_surr_floor`
and `check_surr_nonneg` assert only that the payable value is non-negative, which a floor at a non-negative value
cannot break. `check_res_roll_fwd` reads the reserves `res_pp` only, which the floor does not touch. No shipped
point is of a generation up to 2007 (`model_point_table.csv`), so no shipped point moves.

### The Stückkosten inflation

**[std], decision of 2026-11-27 (task Stückkosten-Inflation).** The 45 EUR maintenance expense per policy p.a. of
`expense_admin_pp_ann` is the one *Stückkosten* that inflates; the 300 EUR acquisition expense is booked at issue, in the
first month of the projection, where the factor is 1, and it is not multiplied by it. The inflated amount is
`expenses_pp(t)` = `acq(t) + tier_cost_share() · expense_admin_pp_ann / 12 · stueck_infl_factor(t)`.

- **Factor.** `stueck_infl_factor(t)` = `(1 + min(expense_infl(), stueck_infl_cap())) ** min(duration(t), stueck_infl_last_year() − 1)`.
  `duration(t)` is the core's count of completed policy years, so the factor counts from issue and steps on the policy
  anniversary, flat across a policy year's twelve months, as the core's `inflation_factor` does. The rate is the core's
  2.0 %, capped at 3.0 %; the cap does not bind on the shipped tariff.
- **Freeze.** With `stueck_infl_last_year` = 20 the exponent is at most 19. The rise of policy year k takes effect at
  its start, the (k−1)-th anniversary, so the rises run in policy years 2 to 20 and none falls in policy year 21 or
  later: the factor is `1.02^19` from policy year 20 on. The composite reads "keine Erhöhung nach dem zwanzigsten
  Vertragsjahr" this way (product-spec.md footnote 102, the other reading is not taken).
- **Not overridden.** The core's `inflation_factor` and `inflation_years` stay as the core defines them, and `expense_infl`
  is not overridden; the new cells are the product's own, so the core's derived status of these cells is unchanged. The
  core's `inflation_factor` is no longer read by any cost of this product.
- **Byte identity.** For a policy year up to 20 the factor is the core's `(1 + 0.02) ** duration(t)`, the same subexpression;
  from policy year 21 the shipped points that run that far see a flat factor where the core's rose. No other cell reads
  the factor, so the premium, the reserves and the checks are unchanged: `check_equivalence` is unaffected because the
  *Stückkosten* are not in the first-order premium, and the check of the net cash flow rebuilds `expenses` from the same
  `expenses_pp`.

### The per-contract Stückkosten

**[std], decision of 2026-11-27 (task Stückkosten einmal je Vertrag).** The per-policy *Stückkosten* of
`expenses_pp` are the 300 EUR acquisition expense at issue (`expense_acq_pp_once`, or `acq_single_pp` on an
*Einmalbeitrag*) and the 45 EUR maintenance expense (`expense_admin_pp_ann`). They fall **once per contract**: a
contract of several slices (`contract_id`, `slice_no`, `slice_kind`) carries them on the slice with `slice_no` = 1
only. Every other slice carries `expenses_pp` = 0, so it pays neither the acquisition expense nor the maintenance
expense of that slice's policies.

- **Gate.** `expenses_pp(t)` returns 0 where `slice_no()` ≠ 1, before any of its other terms. The core's `slice_no()`
  reads the column `slice_no` of the point.
- **Not gated.** The per-slice administration stays on each slice's own balance: the paid-up cost
  (`expenses_paid_up_pp`, with its draw from `admin_res_pp_init`), the bonus cost (`expenses_bonus_pp`), the
  Ansammlungsguthaben cost (`expenses_av_pp`) and the claim expense (`expense_claim_pp_once`, per claim, not per
  policy). None of them is a *Stückkosten*.
- **Premium.** The Stückkosten are not in the first-order premium equivalence (see "The first-order basis and the
  pricing equivalence"), so no premium changes.
- **Shipped points.** Every shipped point is slice 1, except the schema points 16 and 24 (slice 2, `dynamik`, of
  `DE-KLV-0002` and `DE-KLV-0010`). Point 16 loses its 45 EUR maintenance expense and its 300 EUR acquisition expense
  at issue; point 24 loses its 45 EUR maintenance expense (it is in force, so it carries no acquisition expense at
  issue). Their values therefore no longer equal those of their points of descent (2 and 10). This is **open**: the
  schema points are meant to state slice 1 and `stamm` once a formula reads `slice_no` (`docs/core.md`, rule 6).
  That needs `contract_id`, `slice_no` and `slice_kind` in `CARRIED_COLUMNS` of `tests/helpers.py` and a change of the
  model point table, both outside this task. Until then the schema tests that hold points 16 and 24 to their points
  of descent are expected to fail; this was not run, there is no shell.
- **Rule used.** The gate reads the slice number, as the task states. `docs/core.md`, rule 2, and `docs/vorbau.md`,
  point 5, name `is_stamm_slice()` for a once-per-contract rule. The two coincide on every shipped point, since each
  contract's slice 1 is of kind `stamm`; they differ only on a contract whose slice 1 is not `stamm`.

### The basis of an increase

**[std], task Grundlagen der Erhöhung.** An increase of the contract (*Dynamik*, *Zuzahlung*, *Nachversicherung*, any slice
that is not `stamm`) is priced on the basis the column `increment_basis` names:

- `current`: the basis of **generation 2025**, whatever generation the contract was concluded under;
- `inception`: the basis of the contract as concluded, the generation the *Stammscheibe* states
  (`contract_slice_value(contract_stamm_slice(), "tariff_generation")`, `docs/core.md`, rule 4).

The Stammscheibe itself is priced on its own generation whatever its `increment_basis`. The cell
`increase_generation()` gives the generation of the point on this rule, and `increment_basis()` reads the column.

- **What is built.** The two cells above, nothing else. The core's `param` and `table_generation` read
  `tariff_generation()` of the point alone, so a read of an increase by a generation-keyed value
  (`hoechstrechnungszins`, the zillmer ceilings, a row of `param_keyed.csv`) needs its own read by the generation
  `increase_generation()` gives. That read is the increase's formula, which this product does not have.
- **No value moves.** The product has no formula of a *Dynamik*, *Zuzahlung* or *Nachversicherung*
  (technical-notes, "Model scope and conventions"; product-spec.md, "Out of scope, and said so"), so no cell reads `increase_generation()` and every shipped point keeps its values,
  including schema point 16 (slice 2, `increment_basis` `current`).
- **Not carried.** `increment_basis` is read by `increment_basis()`, which is reachable as a product cell.
  It is not in `CARRIED_COLUMNS` of `tests/helpers.py` for this product, and that file is outside this task.
  The schema tests that hold a column read by a formula to `CARRIED_COLUMNS` may therefore flag it; this was not run, there is no shell.
- **Rule used.** The Stammscheibe is found by `slice_kind` (core `is_stamm_slice()`), as in the Block 7 decisions of
  `docs/vorbau.md`; `2025` is the literal generation of the task, not a parameter.

### The additive Risikozuschlag (`rating_add_permille`)

**[std], decision of 2026-11-26 (task additiver Risikozuschlag).** A substandard risk may carry an additive extra mortality,
in per mille of the *Versicherungssumme* a year, on top of the multiplicative `rating_factor`. It loads two things and no others:

```
rating_add_rate()     = rating_add_permille / 1000
rating_add_active(t)  = rating_add_rate() > 0  and  (rating_end_m = 0  or  t < rating_end_m)
q2(t)                 = min(1, q2_core(t) + rating_add_rate())     if rating_add_active(t)
rating_prem_pp(k)     = rating_add_rate() · sum_assured() · m(k) / 12,  m(k) = min(12, max(0, rating_end_m − 12 k))
                        (m(k) = 12 when rating_end_m = 0);  0 when m(k) = 0
prem_pp(k)            = prem_gross_level_pp() · phi  [+ surcharge_pp()]  [+ rating_prem_pp(k)]     while the premium flows
```

- **Second order.** `mort_rate(t)` (`q2`) is the best-estimate annual death rate that drives every decrement and claim. While the
  rating holds it is raised by the additive rate, capped at 1; a table rate of 1 stays 1. The core's factor and trend are read
  as before, so with the rating at 0 the rate is bit-identical to the core's.
- **Premium.** `rating_prem_pp(k)` is charged once a year in the first month of each premium-paying policy year, pro rata to
  the months of that year in which the rating holds (`m(k)/12`, so a year the rating ends in part way pays for the rated
  months only), in `prem_pp(k)` alongside the makler surcharge and **unloaded by `phi`**, so it is not a *Ratenzahlungszuschlag* base. It is
  split over the instalments like the rest of the year's premium. It is therefore collected premium, renewal commission is
  charged on it as on the other parts of `prem_pp` (under `beitragsverrechnung` it is also a candidate for the offset), and the
  surplus base `prem_gross_level_pp()` does not carry it.
- **Not in the pricing.** The first-order premium equivalence of `check_equivalence_resid` does not carry it: `prem_gross_level_pp()`
  is the same with or without a rating, so the premium of a new contract is not raised by the model's equivalence. The
  surcharge is a premium line beside the equivalence. Unlike the makler surcharge, which the equivalence does carry, it is
  not struck on the premium's present value; it is the flat annual amount the rating's definition gives.
- **Not in the reserves.** The first-order tariff rate `mort_rate_tariff_at_age` of the premium and the reserves is not raised,
  so `res_pp`, `res_pp_at`, the § 169 value and `check_res_roll_fwd` are unchanged; the Fackler identity still holds with the
  rating at any value. The expected extra claims are a second-order effect that the reserve does not anticipate, which is what
  the best estimate is for.
- **Rating end.** `rating_end_m` is the last policy month with the rating, counted from 1 from issue, and 0 for never ending
  (`docs/core.md`, "The agreed events"). Month `t` is policy month `t + 1`, so the rating holds while `t < rating_end_m`; the
  same test gates the surcharge through `rating_prem_pp(k)`, which counts the rated months of policy year `k` (`m(k)`, above) and
  so ends the surcharge at `rating_end_m` as well, not a whole year late. The factor and the age shift end with the rating
  too, on the reserve and the best estimate, not on the premium: see "The end of the Risikozuschlaege".
- **Zero on every point.** `rating_add_permille` is `0.0` on every point, so the rule is inert in the base run. The columns
  `rating_add_permille` and `rating_end_m` are read here but are not listed in `CARRIED_COLUMNS` of `tests/helpers.py` for this
  product; `tests/` is not changed by this rule, so that entry is still open.

### The age shift of a substandard risk (`rating_age_shift`)

**[std], decision of 2026-11-26 (task Alterserhöhung).** A substandard risk may be priced, reserved and projected at an
older age: the death rates of the life are read at the attained age plus `rating_age_shift` years.

```
rating_age_shift()   = the model point's rating_age_shift, in whole years, 0 on every point but 18 (3 years)
q1(x)                = table rate at x + rating_age_shift()          tariff, by sex or unisex blend, prices and reserves
q2(t)                = mort_rate_base(t) · mort_be_factor            best estimate, with mort_rate_base at age(t) + rating_age_shift()
```

- **Where it acts.** The table access no longer carries the shift: `mort_table_access` gives 0 as the shift in each of its
  three accesses (the smoker tables from generation 2008 on and the table of `mort_table`). The shift is added to the
  attained age by the reads of the life, `rating_shift_at(t, purpose)` (see "The end of the Risikozuschlaege"): the
  first-order tariff rate `mort_rate_tariff_base(t, purpose)` and `tariff_q_year(k, purpose)`, which the premium and the
  reserves read, the female discount's men's rate included, and the best estimate `mort_rate_base(t)` and `mort_rate(t)`
  that drives every decrement and claim. The core's `mort_rate_table_of` reads `tables.q` at `x + age_shift` as before,
  with the shift now 0 in the access.
- **Premium.** The premium follows by the equivalence: `prem_gross_level_pp()` is the premium of the tariff's
  first-order bases, which carry the shift, so a rated contract's premium rises with it. No surcharge is added. This is
  the difference from the additive `rating_add_permille` of the section above, which is a flat surcharge outside the
  equivalence.
- **Reserves and checks.** The reserves are struck on the tariff rates, which carry the shift while the rating holds, so
  `check_equivalence` (the premium, on the rated basis for the whole term) and `check_res_roll_fwd` (the factor and the
  shift of each policy year read on the same basis on both of its sides) close as before. `check_pols_roll_fwd` and
  `check_decrement_closure` read the same monthly rates, so they close too. No check cell is changed.
- **Duration.** In the premium the shift holds for the whole term from issue. In the reserves, the surrender value and the
  best estimate it ends with the rating: `rating_end_m` ends it there, as "The end of the Risikozuschlaege" gives. The
  attained age `age(t)` steps on the anniversary, so the shifted age does too.
- **Combination.** The three loads stay distinct: the multiplicative `rating_factor` on the death leg of the pricing and
  the reserve only (product-spec footnote 14), the additive `rating_add_permille` on the best estimate and its surcharge
  (footnote 37), and this shift on the table. A substandard risk may carry all three.
- **Not recomputed.** Point 18 carries the shift, so its premium and projection move against the figures these notes
  quote for that point; those figures are not recomputed here. The table is read at the shifted age as the table factory
  gives it; no check here limits a shifted age to the table's range.

### The end of the Risikozuschlaege (`rating_end_m`)

**[std], decision of 2026-11-27 (task befristeter Risikozuschlag, all forms).** Where `rating_end_m` is greater than 0, every
Risikozuschlag of the contract ends after policy month `rating_end_m`: the factor, the age shift and the additive rate. The
premium is not recalculated. Where `rating_end_m` is 0 the rating never ends and nothing changes.

```
rating_applies(t, purpose)  = True                                   purpose prem, bonus (the premium and the bonus price stay rated)
                            = rating_end_m = 0  or  t < rating_end_m   purpose res, surr, be (reserve, surrender value, best estimate)
rating_factor_at(t, p)      = rating_factor()   if rating_applies(t, p),  else 1
rating_shift_at(t, p)       = rating_age_shift() if rating_applies(t, p), else 0
rating_add_active(t)        = rating_add_rate() > 0  and  (rating_end_m = 0  or  t < rating_end_m)     (unchanged)
```

- **Premium stays.** `tariff_death_load(y)` (the factor on the death leg of the equivalence `tariff_death_pv("prem")`),
  `mort_rate_tariff_base(t, "prem")` and `tariff_q_year(k, "prem")` (the age shift) read the rated values for the whole term,
  so `prem_gross_level_pp()` and `check_equivalence` do not move. The premium the contract was struck with is the premium it pays.
  The additive surcharge `rating_prem_pp(k)` keeps its own rule, the rated months of its year (see "The additive Risikozuschlag").
- **Reserve and surrender value.** `pv_benefit_fut(k, "res")` and `res_pp(k, "surr")` read `rating_factor_at(12 (k + j), purpose)`
  per policy year of the loop; `res_death_pp(t)` reads it at the year of `t`; `res_pp_at(k, "AFT_INT")` reads it at year `k`.
  The age shift enters through `tariff_q_year(k + j, purpose)`, which reads it at the opening month of the year. A year is
  rated or not as a whole on the annual reserve, and the prospective and the retrospective sides of `check_res_roll_fwd_resid`
  use the same factor and the same rate in each year, so the Fackler identity closes year by year with the end inside the term.
- **Best estimate.** `mort_rate_base(t)` reads the table at `age(t) + rating_shift_at(t, "be")`, monthly, so the best estimate
  drops the shift in the first month after `rating_end_m`. `mort_rate(t)` carries it through `mort_rate_base(t)`, and the
  additive rate of `mort_rate(t)` stops with `rating_add_active(t)` as before. `check_pols_roll_fwd` and `check_decrement_closure`
  read these monthly rates on both sides and close as before.
- **Bonus.** The bonus basis (`pv_bonus_basis`, `bonus_mort_rate_at_age`, `bonus_q_year`) keeps the rated factor and shift for the
  whole term, as a price at which a bonus sum is bought; this is a deliberate reading, not an omission.
- **Not changed.** No `check_` cell is changed, and `rating_age_shift()` and `rating_factor()` remain the column values. With
  `rating_end_m` 0 every `rating_applies` is true, so each read gives the value it gave before the rule; a point with a
  positive `rating_end_m` is the only one whose reserves, surrender values and best estimate move. Point 18 keeps its shift
  of 3 years, and nothing here is recomputed for it.

### The open acquisition cost of an in-force contract

Decision of 2026-11-26. An in-force point may carry acquisition cost not yet amortised at the valuation
date: `acq_open_pp_init` = `A₀` per policy, repaid over `acq_m_left_init` = `n` months from `t_start()`.
Points 20 and 24 carry `A₀` = 400 EUR and `n` = 36; every other point carries 0.

- **Balance.** `acq_open_bal_pp(t)` is the open cost standing at the **end** of month `t` (`t ≥ t_start()`),
  after that month's repayment: `B(t) = max(0, A₀ · (1 − (t − t_start() + 1) / n))`. It is zero before the
  frame and wherever `A₀` is 0; `A₀ > 0` with `n = 0` raises a `ValueError`.
- **Repayment out of the premium.** The balance runs off in equal monthly parts `A₀ / n`, the first in month
  `t_start()`, on the months and not on the premium instalments. The cost was paid before the frame, so the
  repayment is an allocation of premium already collected: it moves **no** cash flow. `premiums`,
  `expenses`, `commissions` and `net_cf` are unchanged by the repayment itself, and the premium is struck
  without it (no change to the equivalence). A contract that becomes *beitragsfrei* keeps the same schedule
  (**[std]**: the product spec states no rule for the open cost of a paid-up contract).
- **Surrender.** `surr_value_pp(t)` deducts `B(t)` from the *Rückkaufswert* of month `t` and floors the result
  at zero (the formula in "Premium, decrements, benefits and cash flows"). The lapse claim `claims(t, "LAPSE")` and the § 161 suicide substitution in
  `benefit_death_pp(t)` both read `surr_value_pp`, so both bear the deduction. Death and maturity pay no
  deduction. The floor is what keeps the value non-negative in the early months of a *gezillmert* contract,
  where the guaranteed leg is still zero.
- **Open point, not resolved here.** The product spec states that a deduction for *noch nicht getilgte
  Abschluss- und Vertriebskosten* is **void** (*unwirksam*) as a *Stornoabzug*, with the burden of proof on the
  insurer, citing a BGH judgment of 18 March 2026 (`product-spec.md`, "Termination and values", the
  *Stornoabzug* row, and the paragraph on the five-year spreading). The deduction above is the one the
  assignment asks for and is implemented as asked. It conflicts with that stated reading and needs the legal
  review the spec calls for before any shipped point relies on it. The spec's sentence is not changed here.

### The stepped Rechnungszins (*Zinstreppe*)

A **single premium** (`prem_term_m = 12`) over a term of at most `int_step_max_term` = 8 whole years, with
`int_step_id` = `treppe_a` or `treppe_b`, is priced, reserved and surrendered on a stepped *Rechnungszins*:
the contract's `rechnungszins` less `int_step_drop` = 0,005, in the first `int_step_a_years` = 3 policy years
for `treppe_a`, and in every year of the term for `treppe_b`. Every other point keeps the flat rate in every
year; `int_step_active()` is then false and the formulas below reduce term for term to the level-rate ones.

```
i_k          = rechnungszins − int_step_drop · [k < 3]     treppe_a      (i_k = rechnungszins for k ≥ 3)
i_k          = rechnungszins − int_step_drop               treppe_b      (every k of the term)
v_k          = 1 / (1 + i_k)
v(k, s)      = Π_{j=k}^{k+s−1} v_j       the discount from the start of year k to the start of year k + s
disc_factor(y, purpose) = v(0, y)         the first-order discount from issue, which the core's tariff cells read
```

Every formula that discounts from a year reads its own years. `pv_benefit_fut(k)` and `ann_due_prem_fut(k)`
discount from `k` with `v(k, ·)`; `disc_factor` is `v(0, ·)`, so `tariff_annuity`, `tariff_benefit_pv` and
`tariff_term_annuity` and with them the equivalence `prem_equiv_gross_pp` see the step. The Fackler
roll-forward of `res_pp_at(k, "AFT_INT")` and the discount of `bfz_uplift_pp` run at `i_k`. The rate of every
purpose (`prem`, `res`, `surr`, `bonus`) is the same stepped rate: the step is a lower *Garantie*, and the purpose
names only which bases read it. The Zillmer amortisation `ann_due_prem_fut(k) / tariff_annuity` stays the
prospective ratio it was, and the recursion `ä_k = 1 + v_k (1 − q_k) ä_{k+1}` that it needs holds with the
year's own `v_k`, so `check_res_roll_fwd` and `check_equivalence` close on the stepped basis as they do on the
flat one.

**The interest surplus is the declared total less the year's guarantee.** `zins_ueberschuss_rate(k) =
max(0, d(k) − i_k^bonus)`. The declared rate `d(k)` is a total, and in a stepped year the guarantee is 0,5 pp
lower, so the surplus of that year is 0,5 pp higher and the total does not move. This is the reading of the
declared rate as a total, applied to the step; no source states a *Zinstreppe* for this product.

**Effect.** For a single premium the lower discount raises the present value of the benefits, so the
*Einmalbeitrag* rises, and the reserve of the stepped years is higher than on the flat rate. The step is a
**[std]** product decision of 2026-11-26 (`int_step_drop`, `int_step_a_years`, `int_step_max_term` are rows of
`param_tariff_type.csv`); no German carrier's stepped rate was located.

**Not carried by the step.** The core's monthly tariff-reserve and *Zinszusatzreserve* cells, `res_tariff` and
`zzr`, read the flat `int_rate("res")` through the core's `res_values`; the step is not carried into them, and
they stand outside `net_cf` and every check. `check_rechnungszins_cap` reads the contract's `rechnungszins`,
which the step does not change; a stepped rate is below it, so the § 2 DeckRV ceiling holds on every year.

**Exercised by.** No shipped point. Points 18 and 24 carry `treppe_a`, but on a level premium over 25 and 30
years, so `int_step_active()` is false there, and every point of the table computes as before; the table has no
single premium of up to eight years, and it is not changed to add one.

### The rising premium (`premium_pattern_id` = `steigend_a`)

Footnote 86 of `product-spec.md` (task decision of 2026-11-27, `[std]`). The gate is the model point's column
`premium_pattern_id`, read by `Projection.premium_pattern()`: `level` (the neutral value) leaves every premium as it is,
`steigend_a` and `fallend_a` shape the premium (the latter in "The falling premium" below). The shape is applied in
`prem_level_pp(k)`, the annual *Bruttobeitrag* every cash-flow cell reads, as a factor on the level premium
`B = prem_gross_level_pp()` (stated, or derived by `prem_equiv_gross_pp()`):

```
f(k) = prem_pattern_share  = 0,5                      k < prem_pattern_years (= 5)
f(k) = c                                              k >= prem_pattern_years, up to the end of prem_term()
c    = (a_m - share a_N) / (a_m - a_N)
```

`a_m` is `tariff_annuity("prem")`, the premium annuity-due over the premium term on the `prem` basis (with survivorship and
the discount of the stepped rate, if any), and `a_N = prem_pattern_ann()` is the same sum over the half-premium phase, the first five years here.
The two phases together carry the present value of the level premium: `share a_N + c (a_m - a_N) = a_m`. Since
`share < 1`, `c > 1`; the second phase is a constant higher premium. The factor is applied to the premium only, so the
charges that are not premium-based stay as they are: the *Stückkosten*, the makler surcharge `surcharge_pp()` and the
*Risikozuschlag* `rating_prem_pp()` remain level and are added in `prem_annual_charge_pp(k)` after the factor.

**What does not move.** The derived premium `B`, its equivalence (`check_equivalence`, `prem_equiv_gross_pp`), the
*Zillmer* premium `prem_zill_pp()` and the reserves, which roll forward on the level net premium, as `check_res_roll_fwd`
requires; the loadings that are struck on `B` (the *Abschlusskosten* `alpha_rate` and the acquisition charge
`alpha * B * m` of the equivalence) stay on the level premium, so the equivalence closes unchanged. The
loadings that are proportional to the cash premium follow the pattern, and their present value is the same, since the
pattern has the present value of the level premium.

**Check.** `check_prem_pattern_resid(t)` is `sum v^y p1(y) f(y) - a_m` over the premium term on the `prem` basis, the
same value at every `t`; `check_prem_pattern()` is true when it is within `roll_fwd_tol()`. It is zero on `level`.

**Not built with the pattern.** A reinstatement of the contract (`reinstate_year()`) and a *prem_buyout* top-up
(`topup_buyout_year()`) raise `ValueError` on `steigend_a` and `fallend_a`, as the buyout cut is a level amount that the pattern
would misplace, and the reinstatement premium is struck on the level premium. A premium term not longer than
`prem_pattern_years` has no second phase and raises `ValueError` in every year of the premium term (2026-11-27: before, the
years of the half-premium phase were read without the second phase, so such a point paid half the level premium
throughout and `check_prem_pattern` was false, as on two points of a larger table).

**Exercised by.** Points 18 and 24 carry `premium_pattern_id` = `steigend_a`; they are the only shipped points that
move. Point 18 is a new contract (`duration_m_init` 0). Point 24 is in force from policy year 15 (`duration_m_init` 180)
and carries `prem_current_pp` = 1260 as its premium of the year as currently paid (`prem_stated_pp`). With the pattern this
number is read as the level premium `B`, so from its policy year 15 onwards the contract pays `c` times 1260 rather than
1260: a change of the premium that is in force at the valuation date. This is an **open point for the owner**: whether the
stated 1260 is the level premium or the second-phase premium already paid (in which case `B` would be 1260 / c). The
model follows the first reading, the one that the column name `prem_current_pp` does not settle.

### The falling premium (`premium_pattern_id` = `fallend_a`)

Footnote 87 of `product-spec.md` (task decision of 2026-11-27, `[std]`), the mirror of "The rising premium" with the same
items. `prem_pattern_in_share_phase(k)` is the test of the half-premium phase: under `fallend_a` it is `k >= prem_term() - prem_pattern_years()`,
the last five policy years of the premium term; under `steigend_a` it stays `k < prem_pattern_years()`.

```
f(k) = c                                              k < prem_term() - prem_pattern_years (= m - 5)
f(k) = prem_pattern_share = 0,5                       k >= m - 5, up to the end of prem_term() (m)
c    = (a_m - share a_N) / (a_m - a_N)
```

`a_N = prem_pattern_ann()` is now the premium annuity over the half-premium phase of the point's pattern, the last five
policy years under `fallend_a`, so `c` keeps the same form and is above one. The gate, the reserves, the equivalence,
the loadings and the check (`check_prem_pattern_resid`, which sums `prem_pattern_factor` over the premium term) are the
same as for `steigend_a`; the check cell needed no change. `fallend_a` raises `ValueError` with a reinstatement or a
*prem_buyout* top-up, and a premium term of five years or less has no first phase (`ValueError`).

**Exercised by.** No shipped point. Points 18 and 24 carry `steigend_a`, and no point carries `fallend_a`; the
table is not changed to add one, so every shipped point computes as before.

### The Deckungskapital

Prospectively, at the start of year `t` (duration `k = t`), on the first-order basis, over the
remaining term and the remaining premium period:

```
pv_benefit_fut(t)    = SD · Σ_{j=0}^{n-k-1} v₁^(j+1) · jp(x(t)) · q₁(x(t)+j)  +  SE · v₁^(n-k) · (n-k)p(x(t))
ann_due_prem_fut(t)  = Σ_{j=0}^{max(0, m-k)-1} v₁^j · jp(x(t))

res_net_pp(t)   = pv_benefit_fut(t) − prem_net_level_pp · ann_due_prem_fut(t)
res_zill_pp(t)  = res_net_pp(t) − zillmer_amount · ann_due_prem_fut(t) / tariff_annuity
res_min_pp(t)   = res_net_pp(t) − zillmer_amount · max(0, 1 − t / 5)
res_pp(t)       = res_zill_pp(t)                       while premium-paying
                = bfz_si_pp · pu_single_prem(t)        once paid-up
```

Three facts about those three lines. **`res_zill_pp(0) = −zillmer_amount`** exactly: the *gezillmerte
Deckungskapital* is **negative at issue**, which is the arithmetic of [R28] and the reason § 169
Abs. 3 needs a floor at all. **How long it stays negative is a parameter question, not a structural
one**, and on the shipped basis the answer is under a year: 25 ‰ of a twenty-five-year
*Beitragssumme* is 0,625 of one annual premium, so the first Zillmer premium more than repays it and
the reserve is positive from the first anniversary (−1 252,53 € opening, +570,75 € closing, on the
anchor cell). Under the pre-2015 40 ‰ ceiling [R7] [REG-R16], or on a long term with a short
*Beitragszahlungsdauer*, it is negative for longer. **`res_min_pp` is that floor**, on the
straight-line reading of the five-year spreading. And **the floor normally binds**:
`ann_due_prem_fut(t)/tariff_annuity` falls roughly linearly over `m` years while `max(0, 1 − k/5)`
reaches zero after five, so `res_min_pp(t) ≥ res_zill_pp(t)` at every duration on a long *gezillmert*
contract, with equality only at durations 0 and `m`. **A model publishing only the Zillmer reserve as
the surrender value understates it at essentially every duration; one publishing only the floor loses
the quantity the *Deckungsrückstellung* and the paid-up sum are built on** (pitfall 4). With
`zillmer_on = 0` all three coincide and the floor is slack — a useful invariance test.

### The manual correction of the opening reserve

Decision of 2026-11-27 [std], footnote 57 of `product-spec.md`. The model point's column `manual_adj_pp_init` is a correction
per policy in euros, read by `Projection.manual_adj_pp_init()`, which may be negative. It is added to the *Deckungskapital*
at the valuation date `t_start()`, and it is carried in the reserve from there on the reserve's own roll-forward. It is the
amount the reserve is raised by at the valuation; the column does not say which opening value it corrects beyond that, and
it is not tied to `special_terms_id`.

```
A(k_start)      = manual_adj_pp_init
A(k + 1)        = A(k) · (1 + i(k)) / (1 − q(k)),   k ≥ k_start
                  i(k) = int_rate_yr(k, "res"),  q(k) = mort_rate_tariff_at_age(age_y(k), "res")
res_pp(k, res)  = res_zill_pp(k, res) (or the paid-up value, as before) + A(k)        A(k) = 0 for k < k_start
```

`Projection.manual_adj_res_pp(k)` is the recursion, the amount per policy at the start of year `k`. It is added in
`res_pp(k, purpose)` **for the purpose `res` only**: the purpose `surr`, and with it the § 169 value `res_guar_pp`, the
`res_min_pp` floor and the paid-up sum `bfz_si_pp`, stay the tariff's. The recursion is the one `res_pp_at(k, "AFT_INT")`
reads, so `check_res_roll_fwd_resid(k)` closes with the amount in the reserve: the identity is linear and `A` satisfies
its own part of it. No check was changed.

On the month grid the core's reserve `res_tariff_pp(t)` is built from `res_flow_terms`, where the start flow of month `t` is
`res_payment_pp(t) − res_prem_pp(t)`. `res_prem_pp(t_start)` therefore carries `− manual_adj_pp_init`, so that
`res_tariff_pp(t_start) = res_pp(k_start, "res")`, as `test_core_reserve` requires of KLV. `res_payment_pp` is not overridden:
`tests/test_core.py` lists it as derived.

**Where the amount has an effect.** Through the reserve, and nowhere else in the cash flows:

- the surplus base, `surplus_base_pp(k)`, reads `res_pp_at(k, "AFT_INT")` and so earns the declared rate and the surplus. The
  correction is therefore paid out, in the surplus, to the extent the surplus rules pay out the *Deckungskapital*; this is the
  mechanism the spec gives for the reserve being the base of the declaration;
- the risk capital of the *Stornoabzug* on generations 1994 to 2007, `stornoabzug_risk_pp(t)`, reads `res_pp(k, "res")`, so
  a positive correction lowers that deduction;
- `zzr` reads `res_tariff`, which carries it; `zzr` enters no cash flow.

The paid-up administration cost is not affected: it reads `res_paid_up_pp(k)`, the paid-up part of the reserve, which is
the paid-up sum's own reserve and not `res_pp`.

**Where it does not.** The amount is not a cash flow. It is paid at no exit (the death, the maturity and the surrender benefits
are the tariff's and the surrender value is `res_guar_leg_pp`, which reads `res_guar_close_pp` and not the purpose `res`). The
amount carried at the end of the frame, `A(proj_len_y())`, is not paid either: the core's reserve is 0 at `proj_len()`, and
`res_pp(proj_len_y(), "res")` is the maturity sum plus that residue, so the residue is the one part of the reserve that no cash
flow settles. A correction is therefore a reserve item that works through the surplus, not a payment; leaving the residue
unpaid is a **[std]** choice and a known gap.

**Restriction.** The reserve is struck at the start of policy years. The annual recursion starts at `k_start()`, which is the
valuation year only where the valuation falls on an anniversary. For that reason `manual_adj_pp_init()` raises a `ValueError`
when the column is non-zero and `t_start() % 12 != 0`. A zero value is accepted on every point.

Shipped points: points 20 and 24 carry `manual_adj_pp_init` = `-50.0` in `model_point_table.csv`, with `duration_m_init` 0 and 180, so
both are valued on an anniversary and the guard passes. The earlier statement that the column is neutral on every point was wrong, and
this change makes the value live; the table was not changed here. The rule is **[std]** (footnote 57).

### The monthly Rückkaufswert of a monthly payer

Decision of 2026-11-27 [std], task Monatlicher Rückkaufswert bei monatlicher Zahlweise, footnote 116 of `product-spec.md`.
The switch is `surr_month_interp` = 1 in `param_tariff_type.csv`; the functions are `surr_month_interp_active(t)` and
`surr_guar_close_pp(t)`, the latter read by `res_guar_leg_pp(t)`, `call_value_pp(t)` and `res_surr_pp(t)`.

For a contract with `instalments_mth(t)` = 12 the guaranteed leg of a surrender at the end of month `t` is no longer the
value of the last anniversary alone. With `k = duration(t)` and `m = duration_mth(t) % 12 + 1` (the months of the policy
year run by the end of the month, 1 to 12), `G` the § 169 value of `res_guar_pp`:

```
surr_guar_close_pp(t) = G(k-1) + (G(k) - G(k-1)) · m / 12      monthly payer, switch on
                      = res_guar_close_pp(t)                    otherwise
```

In an anniversary month (`m` = 12) this is `G(k)`, the same as `res_guar_close_pp(t)`, so the value reaches the closing
figure at the anniversary without a jump. In the first month of a policy year it is `G(k-1)` plus one twelfth of the
year's accrual. Everything else is as before: the Stornoabzug is taken from this leg (`res_guar_leg_pp`), the call pays it
without the Stornoabzug, and `res_surr_pp` mixes it with the call by `call_share`. The balances (`av_sur_close_pp`,
`bonus_si_close_pp`, `term_bonus_close_pp`), the pro rata share of the surplus (`surplus_prorata_pp`), the gate, the § 169
floor of the surrender (`surr_half_net_floor_pp`), the reserves, the premium and the paid-up sum stay as they were.
The death and maturity benefits, the *Guthaben* of the tariff kapitalisierung and the reinsurance are not touched; they keep
reading `res_guar_close_pp` where they read it.

The consequence is stated, not hidden: on a *gezillmert* contract a monthly payer who surrenders in the first policy year
receives a part of that year's accrual of the guaranteed value, where the annual payer receives none through the whole
year (section "What a mid-year exit is paid"). The checks: `check_surr_floor` reads `surr_value_pp(12k + 11)`, an
anniversary month, where the interpolation equals the closing value, so it is unchanged; `check_surr_nonneg` asserts
only that the payable value is non-negative, which the floor of `surr_value_pp` still ensures. No check cell is changed,
and no shipped point has been run (no shell).

### The Widerruf in the first month (`widerruf_rate`)

Decision of 2026-11-27 [std], task Widerruf, footnote 117 of `product-spec.md`. The item is `widerruf_rate` = 0.0100 in
`param_tariff_type.csv`. The functions are `widerruf_rate()`, `widerruf_rate_mth(t)`, `widerruf_share(t)` and
`widerruf_refund_pp(t)`; `lapse_rate(t)` applies the revocation on top of `lapse_rate_contract(t)`, the contract's own
annual rate (the table rate, the overrides and the call phase, which were the body of `lapse_rate`); and
`benefit_lapse_pp(t)` and `comm_cap_cut_pp(t)` carry its cash.

The revocation share of month `t` is `b(t)` = `widerruf_rate` where `duration_mth(t) = 0`, the first month of the
contract, and 0 in every other month. For a new contract that is month `t = 0`; a point in force at the valuation date
has `duration_mth` of at least 1 throughout the frame, so it is never revoked.

The exit of the month is a lapse of the survivors of its deaths, as every lapse is, with the monthly rate
`1 - (1 - m)(1 - b)`, where `m` is the monthly rate of the contract's own decrement. `lapse_rate(t)` returns the annual
rate whose geometric twelfth is that monthly rate:

```
w'(t) = 1 - (1 - w(t)) (1 - b)^12           w(t) = lapse_rate_contract(t), b = widerruf_rate_mth(t) > 0
lapse_rate_mth(t) = 1 - (1 - w')^(1/12) = 1 - (1 - m)(1 - b)
```

A rate of 1 (a failed *Beitragsfreistellung* election, a *Dauerabkürzung* month) is returned unchanged, since the whole
cohort leaves there in any case. Because the revocation enters the one monthly rate, every cell that reads `lapse_rate_mth`
takes it: `pols_if`, `pols_lapse`, `pols_maturity`, `res_lapse_mth` (the reserve released), the rider decrements and
`claims_partial`. No cell is changed to make that so.

The cash is the one of a lapse with a different benefit. Of the month's exits, the revocations are the share
`f = b / lapse_rate_mth(t)` (`widerruf_share`): the revoked policies are `b` of the survivors, the surrenders are
`(1 - b) m` of them. `benefit_lapse_pp(t)` is then `(1 - f)` times the surrender or call benefit of the month, the
existing mix, plus `f` times `widerruf_refund_pp(t)` = `prem_cum_pp(t)`: the premiums paid to date, the premium of
the month included, since the revocation falls at the end of the month and the premium was paid at its start. No
*Stornoabzug*, no open-cost deduction, no set-off of the premium deposit, the arrears or the loan, and no *Rückkaufswert*
are taken from it.

The commission follows the exit. `comm_clawback` takes the Stornohaftung on `pols_lapse`, so the revocation repays the
initial commission pro rata as a surrender does. `comm_cap_cut_pp` gives the Provisionsprüfung the revocation's share of
the whole retained commission: the premiums paid leave no room for it, `prem_cum_pp - refund = 0`, and the surrender's
own cut on the other part. The claim expense of `claim_expenses` counts the revocation as a lapse claim.

Pricing is unchanged. The first-order equivalence reads the tariff's own survivorship and carries no lapse, so the premium
and `check_equivalence` are as before. The reserves, the § 169 value, the surplus and the death benefit are not touched.

The checks, none changed: `check_pols_roll_fwd` and `check_decrement_closure` close, because the revocation is in
`pols_lapse` and `pols_exits_cum` reads that cell; `check_res_roll_fwd` and `check_surplus_roll_fwd` are per policy and
do not see the exit; `check_surr_floor` and `check_surr_nonneg` read `surr_value_pp`, which is unchanged;
`check_net_cf` reconciles the statement from `claims(t, kind)`, which carries the blended benefit. No shipped point has
been run (no shell).

The consequence is stated, not hidden: the refund of the premiums paid exceeds the reserve released in the first month,
so each revocation costs the insurer the difference in the cash flow. The statutory measure of the refund is not
established here (product-spec.md footnote 117): the corpus records for another product that § 152 Abs. 2 VVG repays the
*Rückkaufswert* plus the unearned premium, and the full refund modelled here is the task's, open for legal review.

### Rückkaufswert, Beitragsfreistellung and the paid-up sum

`G(t)` is struck at the **end** of policy year `t` — on the reserve at the start of year `t + 1` —
because that is what "zum Schluss der laufenden Versicherungsperiode" requires [R2]:

```
res_guar_pp(t)     = max( res_zill_pp(t+1), res_min_pp(t+1), 0 )
surr_value_pp(t)   = res_guar_leg_pp(t) + av_sur_pp_at(t, "AFT_CREDIT")
                     + term_surr_share · term_bonus_paid_pp(t+1)      (term_bonus_paid_pp = term_bonus_pp x term_bonus_pay_share; footnote 111)
pu_single_prem(t)  = SD/SE · Σ_{j} v₁^(j+1) · jp(x(t)) · q₁(x(t)+j)  +  v₁^(n-k) · (n-k)p(x(t))
bfz_si_pp          = res_guar_pp(e) / pu_single_prem(e + 1),   e = bfz_year − 1
```

**The surrender gate (generations 1942, 1967 and 1987) [std].** Decision of 2026-11-26: a contract of
these three generations pays no *Rückkaufswert* before three annual premiums have been paid. The
item `surr_gate_prem_years` is 3 in `param_keyed.csv` for those generations and 0 in
`param_tariff_type.csv` for every other, and `surr_gate_open(t)` is true once the premium instalments
collected up to and including month `t` — counted from month 0, only where `prem_due(s)` and
`prem_flows(12·duration(s))` hold — amount to `surr_gate_prem_years · instalments()`. For an annual
payer that is the third premium, paid at the start of policy year 3 (month 24), so the first
surrender value is paid at the end of month 24; a monthly payer reaches it at the instalment of
month 35. The gate multiplies `surr_value_pp(t)` and so reaches the lapse claim, the suicide
substitution of § 161 VVG and the failed-election surrender of § 165 VVG alike; it does not touch the
reserves, the § 169 floor of `res_guar_pp`, the surplus ledgers or the paid-up sum. Consequences
stated rather than hidden: (i) for these generations the value below the gate is below the § 169 Abs. 3
floor the reserves set, so the product departs from the floor in those years by decision, not by
finding; (ii) a *Einmalbeitrag* falls in one premium year and never opens a gate above 1, so the
gate would hold its surrender value at zero for the whole term; (iii) a *Beitragsfreistellung* before
the third premium leaves the gate shut. None of the shipped model points carries these generations,
so the gate is exercised by no shipped point and by no test in this folder; `check_surr_floor()` still
passes, because it asserts the payable leg only non-negative (the check table further down). The gate's legal
footing is not established by any retrieved source, and the three-premium figure is a Setzung.

`e = bfz_year − 1` is the **0-based index of the election year**: `bfz_year` is the contractual,
1-based policy year at whose end the election falls, so that end is the end of period `e` and the
start of period `e + 1 = bfz_year`.

`pu_single_prem(t)` is the first-order single premium for **one unit** of paid-up endowment over the
remaining term, so `bfz_si_pp` is the *beitragsfreie Versicherungssumme* the § 169 value will buy —
exactly what § 165 prescribes, "auf der Grundlage des Rückkaufswertes nach § 169 Abs. 3 bis 5" [R3].
Three rules ride on those four lines:

- **The *Stornoabzug* bites on the guaranteed value only**, not on the *Überschussguthaben*: Debeka's
  published deduction is a percentage of the *Deckungskapital* [S3] [R30] (pitfall 6); for generations
  1994 to 2007 it is 10 ‰ of the *riskierte Kapital* taken from the same leg (section "The Stornoabzug on
  the risk capital"), for generations 1942, 1967 and 1987 2 % of the *noch ausstehende Beiträge*
  (section "The Stornoabzug on the outstanding premiums"), and for the tariff `sterbegeld` a fixed 50 euro
  per policy (section "The fixed Stornoabzug of the tariff sterbegeld").
- **`term_surr_share = 1` [std]** (decision of 2026-11-27), a row of `param_tariff_type.csv` — the accrued *Schlussüberschussanteil*
  is paid on surrender as on death, in the share `term_bonus_pay_share(t)` of section "The Schlussüberschussanteil on death and on
  surrender" (`product-spec.md`, footnote 111). The parameter stays a switch. It was 0 in the base run before that decision
  (`product-spec.md`, footnote 12).
- **The *Mindestversicherungsleistung* test**: if `bfz_si_pp < bfz_min_sum` (**5,000 EUR [std]**, task decision of 2026-11-27, in place of 2,500 EUR; a row of `param_tariff_type.csv`) the
  election is **not** a *Beitragsfreistellung* (lapse rate 1 in that year; 0 through the final policy year, whose end is the *Ablauf*) — § 165 VVG obliges the insurer to pay the § 169 value
  instead, so the model converts the point to a **surrender at the end of year `e = bfz_year − 1`**
  and the projection terminates there [R3] (pitfall 8). Model point 12 exercises that branch.

Where the election succeeds the contract stays in force with `bfz_si_pp` in place of `SE`, no further
premium and a reserve `bfz_si_pp · pu_single_prem(t)`. Because the § 169 floor generally exceeds the
Zillmer reserve, the paid-up sum bought is worth more than the Zillmer reserve released; that
difference is `bfz_uplift_pp`, which enters the roll-forward identity so `check_res_roll_fwd()` still
closes in the election year.

The core's reserve, the value of the hook flows, knows no jump, so the uplift is carried as a flow of the month before the
first paid-up month, as the withdrawal, the premium adjustment and the top-up are: `bfz_res_month_pp(t)` is, in the month `t`
with `duration_mth(t) = 12 · bfz_year()`, `bfz_uplift_pp(e) · (1 + i(e)) / (1 - q(e))` with `e = bfz_year() - 1` (the uplift of
the election year struck on its end; 0.0 in every other month, for `bfz_year() <= 0` and for `q(e) >= 1`), and `res_survival_pp(t)`
subtracts `bfz_res_month_pp(t + 1)`. So `res_tariff_pp` is the *Deckungskapital* `res_pp(k, "res")` of the paying contract in every
policy year before the election and an agreed *Beitragsfreistellung* does not change the reserve before it (decision of the
owner, 2026-12-08, the line of F-rlv-2). The flow is 0.0 on a point without an election, with a failed one (`bfz_fails()`) and
on a point paid-up at the valuation date, whose uplift is zero; no error is raised. The simplest solution is taken for an
election in the first month of the frame: the cell is not zero there, but no month before it reads it.

### The paid-up sum of a contract paid-up at the valuation date

Decision of 2026-11-26 [std]: a contract that is *beitragsfrei* at the valuation date and holds a paid-up sum
there carries that sum as its *beitragsfreie Versicherungssumme*. The test is

```
paid_up_at_valuation() = is_prem_paid_up(duration_m_init()) and paid_up_si_init() > 0
```

where `is_prem_paid_up` is the core's state of the valuation month (`prem_status_mth`), so the test holds whether
the contract was made paid-up before the valuation date by an election (`pup_m`) or opens paid-up on
`prem_status` = `paid_up`. The sum is the Bestandswert of the contract:

```
bfz_si_pp() = paid_up_si_init()   if paid_up_at_valuation()
            = res_guar_pp(e) / pu_single_prem(e + 1, "prem")   otherwise, e = bfz_year() - 1
```

The election branch is not consulted for such a contract: the sum is not re-derived from the *Freistellungstermin*,
which for a contract paid-up before the valuation date lies before the frame and carries no § 169 value of the
frame. The paid-up sum is then read everywhere `bfz_si_pp()` is, so the death sum, the maturity sum, the reserve
`res_pp = bfz_si_pp() · pu_single_prem(k, purpose)` and the Stornoabzug base of footnote 39 all use it.

The minimum test of `is_paid_up` is not re-run for such a contract: `is_paid_up(k)` is `is_prem_paid_up(12 k)`
alone where `paid_up_at_valuation()` holds, since the minimum was met when the sum was bought and no election in
the frame can fail. Without this, a paid-up sum below `bfz_min_sum` would be paid-up in the core's state and
paying in the product's, and would be charged a premium the core does not collect. `bfz_fails()` is then false,
and `bfz_uplift_pp` is zero, as there is no election in the frame. Because no shipped model point is paid-up at
the valuation date (`prem_status` is `paying` on every point), the rule is exercised by no shipped point.

Where the core's state is paid-up in a year before the agreed election, `k < bfz_year()` (a point paid-up, in arrears
or in a pause at the valuation date with its election still to come) and no paid-up sum stands at the valuation date,
`is_paid_up(k)` is false: the paid-up sum of the election is bought with the § 169 value of the election year
`bfz_year() - 1`, which `res_guar_pp` strikes on the answer of `is_paid_up` for that year, so the year is tested before
`bfz_si_pp()` is asked. On every shipped point the core's paid-up state starts at `pup_start_mth() = 12 bfz_year()`, so
the test changes nothing there.

### The partial Beitragsfreistellung

Decision of 2026-11-26 [std] (product-spec footnote 43). With `s = bfz_share()` and `pu_share(k)` the paid-up share at the
start of policy year `k`:

```
pu_share(k) = 1     if is_paid_up(k)                                          (the whole election, as before)
            = s     if bfz_year() > 0, k >= bfz_year(), 0 < s < 1,
                       and s · bfz_si_pp() >= bfz_min_sum
            = 0     otherwise (the election fails as a whole, see bfz_fails())
```

Under a partial election the core's state stays `paying`: `pup_start_mth()` is -1 where `bfz_share()` is below 1, so
`prem_flows` holds for the premium-paying part and `is_paid_up(k)` is false. The paid-up sum of the whole contract is
`bfz_si_pp()` as before, and the paid-up part buys `s · bfz_si_pp()`. Every share-dependent cell is then a blend:

```
sum_insured_pp(k)       = (1 - pu_share) · sum_assured() + pu_share · bfz_si_pp()
res_pp(k, p)            = (1 - pu_share) · res_zill_pp(k, p) + pu_share · bfz_si_pp() · pu_single_prem(k, p)
res_pp_at(k, AFT_PREM)  = res_pp(k) + (1 - pu_share(k)) · prem_zill_pp() [k < m] + bfz_uplift_pp(k)
res_pp_at(k, AFT_INT)   = the Fackler roll-forward of AFT_PREM at int_rate_yr(k), on sum_insured_pp(k)
res_guar_pp(k)          = (1 - pu_share) · max(res_zill_pp(k+1), res_min_pp(k+1), 0)
                          + pu_share · max(bfz_si_pp() · pu_single_prem(k+1, "surr"), 0)      (0 < s < 1)
bfz_uplift_pp(k)        = pu_share(k+1) · (res_guar_pp(k) - res_zill_pp(k+1)) · (1 - q1(k)) / (1 + i1),  k = bfz_year() - 1
prem_pp(k)              = (the premium of the year, as before) · (1 - pu_share(k))
res_paid_up_pp(k)       = pu_share(k) · bfz_si_pp() · pu_single_prem(k, "res")
expenses_paid_up_pp(t)  = admin_paid_up_rate · max(res_paid_up_pp(k), 0) / 12,  zero where pu_share(k) = 0
base_surplus_pp(k)      = ... · (1 - pu_share(k)) · sum_assured()
surplus_risk_base_pp(k) = risk_result_pp(k) · (1 - pu_share(k))      (the Risikoergebnis, the section "The risk surplus on the Risikoergebnis")
death floor             = death_floor_ratio() · sum_assured() · (1 - pu_share(t))
stornoabzug_risk_pp(t)  reads sum_insured_pp in place of the sum insured
bfz_fails()             = bfz_year() > 0 and bfz_share() > 0 and pu_share(bfz_year()) <= 0
```

Both parts are linear in the share. The premium-paying part is the contract with its premium and its sum in proportion
`1 - s`, so each of its reserves, premiums and claims is `1 - s` times the whole-contract figure. The paid-up part is a
whole-contract paid-up at the sum `s · bfz_si_pp()`. At the election the reserve jumps from `V(e)` to
`(1 - s) · Z(e+1) + s · G(e)`, and `bfz_uplift_pp` carries the factor `s` on the § 169 uplift, so `check_res_roll_fwd`
still closes in the election year on the blend. `check_surr_floor` makes its two reserve comparisons only where
`pu_share` is 0: the blended guaranteed value is not the floor of either part alone, and the floors hold part by part
by construction.

What a partial election does not split: the *Überschussguthaben*, the bonus sum, the accrued *Schlussüberschussanteil*
and the 45 € maintenance expense are balances and per-policy costs of the whole in-force, and stay whole-contract; the
terminal bonus of generations 1942, 1967 and 1987 keeps the contractual sum as its base, as after a whole election.
Surplus is credited on the blended reserve, so the paid-up part earns its share of the declared rate through
`surplus_base_pp`. A partial election at or before the valuation date is not supported, since its paid-up sum would have
to be read as `paid_up_si_init` of a part. No shipped model point carries a share below 1 with an election.

Note that the core's `docs/core.md` (the KLV paragraph) still describes the earlier behaviour, in which a contract
paid-up at the valuation date without an election was valued as paying; that paragraph belongs to the core and is
not changed here.

### The Stornohaftung (clawback of the initial commission)

Decision of 2026-11-27 (task Stornohaftung), product-spec.md footnote 104. On a surrender in the first five policy
years the intermediary repays part of the *Abschlussprovision* pro rata: one sixtieth of it for each month of the
five-year period still missing at the exit. The mechanics:

- The base is the commission paid at conclusion, `comm_init_rate() x beitragssumme()`. It is the same base the
  commission of `comm_init` uses, so the channel, the tariff tier and the net tariff act on it exactly as they act
  on the commission: a direkt or net contract has a rate of 0 and carries no clawback; a `kollektiv` point carries one
  half, as its commission does. The base is read on an in-force point too, whose commission was paid before the frame.
- The exit is at the end of month `t`, counted from issue, so the contract has run `t + 1` months. The missing months
  are `12 x comm_clawback_years - (t + 1)`, and the share repaid is that count over `12 x comm_clawback_years`:
  `comm_clawback_frac(t)` = `(60 - (t + 1)) / 60` for the shipped five years. A surrender in month 59 (the sixtieth
  month) repays nothing, a surrender in month 0 repays 59/60.
- The clawback is the base times that share times `pols_lapse(t)`, the policies that leave by surrender in the month
  (`comm_clawback(t)`). Only the exits that pay the *Rückkaufswert* carry it. A *Dauerabkürzung* exit pays the *Ablauf*
  amount and is not a *Rückkauf*, so it is excluded. The calls of the *Abrufphase* and a failed
  *Beitragsfreistellung* election are surrenders in the cash flow and are included.
- The clawback is a line of the cash flow, not of the contract. `commissions(t)` is overridden to
  `comm_init(t) + comm_renew(t) - comm_clawback(t)`, so the repayment reduces the commission outgo of the month and
  `net_cf(t)` gains it as an income. The `commissions` column of the statement is that same net line, so
  `check_net_cf` reconciles without a change.
- Nothing else moves. The surrender value, the reserves, the premium and the pricing equivalence are unchanged: the
  repayment is the intermediary's and not a deduction from the policyholder's *Rückkaufswert*, and the first-order
  equivalence has never carried the commission (`check_equivalence` reads the premium loadings alpha, beta, gamma and
  the surcharge only). No `check_` cell changes.
- The renewal commission (*Bestandsprovision*) is not clawed back, and a death or a maturity in the period does not
  trigger the clawback; only a surrender does.

The worked-example and test figures of the surrender cash flow in the first five years move, since their net cash flow
includes the commission line; they are not recomputed here (no shell), and the tests are not changed.

### The Provisionsprüfung (the commission cut above the premiums paid)

Decision of 2026-11-27 (task Provisionsprüfung), product-spec.md footnote 105. On a surrender the *Abschlussprovision*
and the *Rückkaufswert* together are at most the premiums paid; where they would exceed them, the commission is cut.
The mechanics:

- The commission still held after the Stornohaftung is `comm_init_rate() x beitragssumme() x (1 - comm_clawback_frac(t))`.
- The room under the premiums paid is `max(0, prem_cum_pp(t) - surr_value_pp(t))`, per policy at the end of month `t`.
- The cut per policy is `comm_cap_cut_pp(t)` = the retained commission less the room, floored at zero. The cut in the month
  is `comm_cap_cut(t)` = `comm_cap_cut_pp(t) x pols_lapse(t)`.
- Afterwards the commission kept plus the *Rückkaufswert* do not exceed the premiums paid, unless the *Rückkaufswert* alone
  does, when the commission kept is zero. The Stornohaftung and the cut together repay at most the commission paid at conclusion.
- The exclusions are those of the Stornohaftung: a rate of 0 (direkt, net) carries nothing, and a *Dauerabkürzung* exit
  (`dauerabk_month`) carries nothing. The renewal commission is not cut.
- `commissions(t)` is overridden to `comm_init(t) + comm_renew(t) - comm_clawback(t) - comm_cap_cut(t)`. The cut is a line of
  the cash flow, not of the contract: the surrender value, the reserves, the premium and the pricing equivalence are unchanged,
  and no `check_` cell changes. `check_net_cf` reconciles it through the same `commissions` column.
- The cut needs no parameter: the cap is the premiums paid and the period is `comm_clawback_years`.

The worked-example and test figures of the surrender cash flow move where the cut bites; they are not recomputed here
(no shell), and the tests are not changed.

### The fees of the events (*Gebühren*)

Decision of 2026-11-27 (task Gebühren), product-spec.md footnote 106. A *Stundung*, a *Zuzahlung* and a change of the
*Zahlweise* each cost the contract a fee of 15 EUR per policy in force, read from `fee_deferral`, `fee_topup` and
`fee_payment_change` in `param_tariff_type.csv`. The mechanics:

- `fee_deferral_pp(t)` is `fee_deferral()` in the month `t = duration_m_init()`, the valuation month, where `prem_status()` is
  `deferred` and `deferral_m_left() > 0`; zero otherwise. The *Stundung* is read as agreed at the valuation date (footnote 47),
  the month its deferral starts in the frame. A deferral granted before that date is not on the model point, so it cannot be
  told from a running one; this is open.
- `fee_topup_pp(t)` is `fee_topup()` where `topup_amount() > 0` and `event_falls(topup_m(), t)` (docs/core.md, rule 2), whatever the
  `topup_effect`: the fee belongs to the event, and the effect of the top-up is the product's own.
- `fee_payment_change_pp(t)` is `fee_payment_change()` where `prem_freq_changes()` names a frequency other than `prem_freq()`
  and `event_falls(change_m(), t)`. The change itself is as before (section "The change of the Zahlweise"): it takes effect at the
  next policy-year start, and only the fee falls in the month it is agreed. A change to the frequency the contract already has
  carries no fee.
- `fees_pp(t)` is the sum of the three; `fees_cf(t) = fees_pp(t) × pols_if(t)`, per in-force contract at the start of the month.
- The statement: `net_cf(t) = premiums(t) + loan_cf(t) + fees_cf(t) − claims − expenses − commissions`. The column `fees_cf` is
  added to `result_cf_added_columns()`, and `net_cf_income_columns()` is `("premiums", "loan_cf", "fees_cf")`, so
  `check_net_cf` reconciles it. The core's `fees_event` is not overridden: the test table lists it as derived for this product,
  and the fee column is the product's own cell `fees_cf`. No `check_` cell changes.
- The premium, the reserves, the *Rückkaufswert*, the surplus and the first-order equivalence are unchanged; the fees are income
  of the insurer only.
- Shipped points: no point is deferred. Point 21 carries a *Zuzahlung* of 5 000 EUR in month 61 (a `fund` top-up this product does
  not pay), so it earns the 15 EUR fee in month 61. Point 21 also carries a change of frequency in month 49 to `quarterly`, its own
  frequency, so no fee. Point 24 carries the same change (from `annual`) and the same top-up, but both fall before its valuation
  month 180 and are past, so neither acts and it carries no fee.

### The Stornoabzug on the risk capital (generations 1994 to 2007)

Decision of 2026-11-26 [std]: for the generations 1994, 2000, 2002, 2004, 2005, 2006 and 2007 the
*Stornoabzug* is not a percentage of the *Deckungskapital* but **10 ‰ of the *riskierte Kapital***, the
sum insured less the *Deckungskapital*. The item `stornoabzug_risk_rate` is 0,0100 in `param_keyed.csv`
for those generations and 0,0 in `param_tariff_type.csv` for every other, read by
`Projection.stornoabzug_risk_rate()`. With `stornoabzug_risk_rate() = 0` the guaranteed leg is the
percentage of the lapse table exactly as before; otherwise, with `k` the policy year that closes at the
month's date (`k = duration(t) + 1` in an anniversary month, `k = duration(t)` in the other eleven,
as for `res_guar_close_pp`):

```
stornoabzug_risk_pp(t) = stornoabzug_risk_rate · max( 0, SI(k) − res_pp(k, "res") )
res_guar_leg_pp(t)     = max( 0, res_guar_close_pp(t) − stornoabzug_risk_pp(t) )
SI(k)                  = bfz_si_pp  if paid-up at k, else sum_assured
```

`bfz_si_pp` is the *beitragsfreie Versicherungssumme* of the contract, which for a contract paid-up at the
valuation date is `paid_up_si_init` (see "The paid-up sum of a contract paid-up at the valuation date").

`res_pp(k, "res")` is the *Deckungskapital* of the tariff's own basis at that date, the same
reserve the premium equivalence and the reserve use; `SI` is the *Versicherungssumme*, or the
*beitragsfreie Versicherungssumme* of a paid-up contract as in `res_death_pp`. The deduction is a euro
amount per policy and is **not** a band of the policy year, so `stornoabzug_rate` is not read for these
generations and the lapse table's column stays as the other generations' rate. The leg is floored at zero
because the deduction on the risk capital can exceed the guaranteed value, and `surr_value_pp(t)` takes
`res_guar_leg_pp(t)` in place of the percentage leg, the rest of the line unchanged. `res_surr_pp(t)`, the
guaranteed leg a lapse reads in the reserve's and the core's options, is `res_guar_leg_pp(t)` too.

A surrender in the first policy years, where the Zillmer reserve is negative, has a risk capital above the
sum insured and a deduction above 10 ‰, but its guaranteed leg is zero there in any case. The
*Überschussguthaben* is still not deducted (pitfall 6). No shipped model point carries these generations,
so the rule is exercised by no shipped point; its product rule and the § 169 Abs. 5 VVG conditions are
those of footnote 39 in `product-spec.md`.

### The Stornoabzug on the outstanding premiums (generations 1942, 1967 and 1987)

Decision of 2026-11-26 [std]: for the generations 1942, 1967 and 1987 the *Stornoabzug* is not a
percentage of the *Deckungskapital* but **2 % of the *noch ausstehende Beiträge***, the premium
instalments still to fall due after the month of surrender. The item `stornoabzug_prem_rate` is 0,0200
in `param_keyed.csv` for those generations and 0,0 in `param_tariff_type.csv` for every other, read by
`Projection.stornoabzug_prem_rate()`. With `stornoabzug_prem_rate() = 0` the guaranteed leg is the
percentage of the lapse table exactly as before; otherwise, with `t` the month of exit:

```
premiums_outstanding_pp(t) = Σ over s = t+1 … proj_len()−1 of prem_charged_inst_pp(s)
stornoabzug_prem_pp(t)     = stornoabzug_prem_rate · premiums_outstanding_pp(t)
res_guar_leg_pp(t)         = max( 0, res_guar_close_pp(t) − stornoabzug_prem_pp(t) )
```

`prem_charged_inst_pp(s)` is the instalment charged in month `s` before any *Beitragsverrechnung* offset
(zero outside the premium term and in every month the premium does not flow), so a *beitragsfreie*
contract has nothing outstanding and no deduction, and a single premium's one instalment is at issue and
never outstanding after a surrender. The base is per policy and in euros, and it is **not** a band of
the policy year, so `stornoabzug_rate` and `stornoabzug_risk_rate` are not read for these generations.

### The fixed Stornoabzug of the tariff sterbegeld

Decision of 2026-11-26 [std]: for the tariff `sterbegeld` the *Stornoabzug* is a **fixed 50 euro per policy**,
in every generation of that tariff. The item `stornoabzug_fix_pp` is 50,0 in `param_keyed.csv` on the row of the
tariff (`tariff_generation` `-`) and 0,0 in `param_tariff_type.csv` for every other tariff, read by
`Projection.stornoabzug_fix_pp()`. With `stornoabzug_fix_pp() = 0` the rules below apply as before; otherwise,
with `t` the month of exit:

```
res_guar_leg_pp(t) = max( 0, res_guar_close_pp(t) − stornoabzug_fix_pp )
```

The branch is tested first in `res_guar_leg_pp`, so it replaces the generation rules of the two sections above
where a point of the tariff falls in one of those generations. The amount is per policy and in euros, it is not
inflated, and it is not a band of the policy year, so `stornoabzug_rate`, `stornoabzug_risk_rate` and
`stornoabzug_prem_rate` are not read for the tariff. The leg is floored at zero, `surr_value_pp(t)` takes it in
place of the percentage leg, and `res_surr_pp(t)` reads it too. The *Überschussguthaben* is still not deducted
(pitfall 6). The rule is that of footnote 41 in `product-spec.md`. No shipped model point carries the tariff
`sterbegeld` (every point states `gemischt`), so the rule is exercised by no shipped point. The schema lists
`sterbegeld` among the values of `tariff_id` (`schema_values.csv`); the introduction of `product-spec.md` excludes
the separate *Sterbegeldversicherung* from the library, and this decision does not change that exclusion.
The leg is floored at zero, and `surr_value_pp(t)` takes `res_guar_leg_pp(t)` in place of the percentage
leg, the rest of the line unchanged; `res_surr_pp(t)` reads it too. The *Überschussguthaben* is still
not deducted (pitfall 6). The rule is that of footnote 40 in `product-spec.md`. No shipped model point
carries these generations.

### The special terms (Sondervereinbarung `sonder_a`): no Stornoabzug on a surrender

Decision of 2026-11-27 [std], footnote 55 of `product-spec.md`. The model point's `special_terms_id` (`schema_columns.csv`,
the list in `schema_values.csv`) selects the individually agreed special terms of the contract. Read by
`Projection.special_terms_key()`, which takes the column of the point as text and refuses any value but `none` and `sonder_a`
(`sonder_b`, the *Kulanzgutschrift* at the *Ablauf*, is accepted since 2026-11-27, section "The special terms (Sondervereinbarung `sonder_b`)";
any other value raises `ValueError` rather than run as `none`). `Projection.stornoabzug_waived()` is true for `sonder_a` and nothing else.

The switch sits in `res_guar_leg_pp(t)`, the first line of its branch:

```
if stornoabzug_waived():
    res_guar_leg_pp(t) = res_guar_close_pp(t)                    no deduction of any kind
else:
    ... the three euro rules and the percentage of "The fixed Stornoabzug of the tariff sterbegeld" and the sections above
```

So the waiver removes every Stornoabzug the product carries: the percentage of `stornoabzug_rate`, the 10 per mille of the
*riskierte Kapital* (generations 1994 to 2007), the 2 % of the premiums outstanding (generations 1942, 1967 and 1987), and the fixed
50 euro (tariff `sterbegeld`). Nothing else in `surr_value_pp(t)` changes:

- the surrender gate of generations 1942, 1967 and 1987 (`surr_gate_open`) still applies, since it is no deduction;
- the open acquisition cost `acq_open_bal_pp(t)`, the premium arrears, the deferred premiums and the policy loan (`setoff_pp(t)`)
  are still deducted, as they are not a *Stornoabzug* in the model's terms (the open-cost deduction stays open for legal review,
  footnote 32);
- the premium deposit (`deposit_bal_pp(t)`) and the *Überschussguthaben* are as before, the floor at zero applies.

`res_surr_pp(t)` reads `res_guar_leg_pp(t)` and so takes the waiver too; the suicide leg of `benefit_death_pp` is the same
`surr_value_pp(t)` and takes it as well (§ 161 VVG substitution). No reserve, no premium and no § 169 floor moves: the reserves
`res_guar_pp`, `res_zill_pp` and `res_min_pp` never read the Stornoabzug, and `check_surr_floor`, `check_surr_nonneg` read
`surr_value_pp` only for its sign, which the waiver cannot break, since the surrender value rises. No check cell names the
Stornoabzug, so no check was changed.

Shipped points: 15 and 24 carry `sonder_a` (both are schema points; point 15 descends from point 1, point 24 from point 10; both
are *Nettotarife* with the makler channel, and the waiver is the only thing this rule changes on them). Every other point carries
`none` and is unchanged. Because a formula now reads `special_terms_id`, the column belongs in `CARRIED_COLUMNS` of
`tests/helpers.py` for this product, and the schema points 15 and 24 differ from their points of descent in it; that file is
outside this change and is not yet updated.

### The Stornoabzug in the Abrufphase and in the last five years

Decision of 2026-11-27 [std], footnote 107 of `product-spec.md`. A surrender at the end of month `t` takes no Stornoabzug where
`Projection.stornoabzug_free(t)` holds, whatever the generation and the tariff:

```
stornoabzug_free(t) = event_in_effect(call_from_m(), t)                 the Abrufphase, every month from call_from_m on
                      or  duration(t) >= proj_len_y() - stornoabzug_free_years()
stornoabzug_free_years() = int(param("stornoabzug_free_years")) = 5    param_tariff_type.csv; 0 = no such rule

res_guar_leg_pp(t):
    if stornoabzug_waived() or stornoabzug_free(t):
        return res_guar_close_pp(t)                                     no deduction of any kind
    else:
        ... the euro rules and the percentage of "The special terms (Sondervereinbarung sonder_a)" and the sections above
```

- **The two periods.** The *Abrufphase* is taken as the phase of `call_from_m` (`event_in_effect`, which is false for a past event,
  as `call_active` is), not as the months a call falls in; `call_rate_pa` plays no part in it. The last five policy years are the
  policy years whose 1-based number is `proj_len_y() - 4` to `proj_len_y()`, that is `duration(t)` from `proj_len_y() - 5` on, the
  final year included. The final year's surrender rate is zero (`lapse_rate`), so the final year's waiver changes nothing.
- **The reach.** The change is inside `res_guar_leg_pp`, the guaranteed leg of `surr_value_pp(t)`. It therefore reaches
  `res_surr_pp(t)` (the reserve's surrender leg) and the suicide leg of `benefit_death_pp`, which pays the same surrender value
  (§ 161 VVG). Nothing else in `surr_value_pp(t)` changes: the gate `surr_gate_open`, the surplus balances, the premium deposit,
  the premium arrears, the deferred premiums, the policy loan and the open acquisition cost `acq_open_bal_pp` are as before.
- **The call.** `call_value_pp(t)` already reads `res_guar_close_pp(t)` with no deduction, so the call is unchanged. In the
  *Abrufphase* only the surrender at the table rate `w` moves; the blend `res_surr_pp` of `call_share(t)` moves with it.
- **The reserves and the checks.** No reserve reads the Stornoabzug, and no premium or equivalence reads the surrender value. The
  checks `check_surr_floor` and `check_surr_nonneg` read `surr_value_pp` only for its sign, which the rule cannot break, since the
  surrender value rises. No check cell names the Stornoabzug or the leg, so no check was changed. Nothing was executed (no shell).

### The reinsurance of the sum above 250 000 EUR

Task decision of 2026-11-27 [std], footnote 108 of `product-spec.md`. The guaranteed death sum above the retention is ceded to a
reinsurer, which pays it on a death, and the reinsurer charges a premium of 110 % of the risk premium of the ceded part. The
items are `reins_retention` = 250000 and `reins_loading` = 1.10 of `param_tariff_type.csv`; the cells are `reins_retention()`,
`reins_loading()`, `reins_sum_pp(t)`, `reins_recovery_pp(t)`, `reins_recovery(t)` and `reins_prem(t)` of `KLV_DE_S.Projection`.

```
reins_sum_pp(t)      = 0 under termfix, else max(0, sum_insured_pp(k) x death_ratio() - reins_retention()),  k = duration(t)
reins_recovery_pp(t) = s_t x min(reins_sum_pp(t), death_leg_pp(t)),   s_t = 1 - suicide_share where duration(t) < suicide_years, else 1
reins_recovery(t)    = pols_death(t) x reins_recovery_pp(t)            income of the statement, column reins_recovery
reins_prem(t)        = reins_loading() x pols_death(t) x reins_sum_pp(t)   outgo of the statement, column reins_prem
```

- **The ceded sum.** `sum_insured_pp(k)` is the guaranteed sum of the policy year, so a paid-up contract cedes the part of its paid-up
  sum above the retention. Only the guaranteed sum is ceded: the surplus balances, the bonus sum and the terminal bonus that
  `benefit_full_pp` adds stay with the insurer, and the reinsurer's payment is capped at the death leg, which carries them. This is an
  excess-of-sum form, not a quota share: the ceded part is a euro amount per policy, not a fraction of every claim.
- **The recovery.** `pols_death(t)` is the count the claim `claims(t, "DEATH")` takes, so the recovery is on the same count. In the
  first three policy years the suicide share `suicide_share` of the death leg is paid the surrender value under § 161 VVG, and the
  reinsurer covers only the rest of the death leg (`s_t`). `claims(t, "DEATH")` and `benefit_death_pp(t)` are unchanged: the gross
  claim is what the policyholder is owed, and the recovery is a separate income line.
- **The premium.** The risk premium of the ceded part is the expected deaths of the month times the ceded sum, on the death rate
  the contract's exits use (`joint_mort_rate_mth`, i.e. `mort_rate_mth` for a single life), loaded to 110 %. It is charged on
  `pols_if` through `pols_death`, so it runs on the in-force whatever the premium status and stops only with the contract. It is
  not in `prem_gross_level_pp`, the first-order equivalence or any reserve: the policyholder's premium and reserves are those of the
  direct business, and the reinsurance is a cost of the insurer.
- **The statement.** `net_cf_income_columns()` gains `reins_recovery` and `net_cf_outgo_columns()` gains `reins_prem` (last),
  both added to the frame by `result_cf_added_columns()`. `net_cf(t)` adds `reins_recovery(t)` beside the fees and subtracts
  `reins_prem(t)` after the commission, so `check_net_cf` reconciles the two columns through the frame as it does the others. The
  checks `check_net_cf`, `check_equivalence`, the reserve and surplus roll-forwards read no reinsurance cell and were not changed.
- **Inert on the shipped points.** The largest sum insured of the model points is 50 000 EUR, so `reins_sum_pp` is zero on every
  shipped point, the zero terms add nothing, and the shipped figures keep their bits. Nothing was executed (no shell), so this is
  argued, not measured.
- **Not changed.** The Stornohaftung and the Provisionsprüfung of footnotes 104 and 105 are commission rules and are not
  Stornoabzug; the `stornoabzug_*` cells of the lapse table and the euro rules stay as they are for every other year.
- **Shipped points.** Not measured, since no point has been run. The points with a surrender after `proj_len_y() - 5` and points
  with a `call_from_m` that acts are the ones that move.

### The Wartezeit der Überschussbeteiligung (`surplus_wait_years`)

Task decision of 2026-11-27 [std], footnote 109 of `product-spec.md`. In the tariff `vl` no surplus is declared in the first two
policy years, and the surplus is credited from the third one; a `kollektiv` point has no Wartezeit whatever its tariff. The item is
`surplus_wait_years` of `param_tariff_type.csv` (0) and of `param_keyed.csv` (2 for `tariff_id` = `vl`). The cells are
`surplus_wait_years()`, `surplus_waiting(k)` (the same gate as the wait of the sterbegeld, `wait_years()`, but on the surplus) and the
two that read it, `surplus_credit_pp(k)` and `term_bonus_pp(k)` of `KLV_DE_S.Projection`.

```
surplus_wait_years()  = 0 on a kollektiv point, else sterbegeld-style item surplus_wait_years (2 for vl, 0 elsewhere)
surplus_waiting(k)    = policy_year_y(k) <= surplus_wait_years()          contractual policy year 1-based, so years 1 and 2 for vl
surplus_credit_pp(k)  = 0                                                  where surplus_waiting(k)   (else unchanged)
term_bonus_pp(k)      = term_bonus_pp(k-1)                                 where surplus_waiting(k-1) (accrual of year k-1 suppressed)
```

- **The declared surplus.** `surplus_credit_pp(k)` is the amount declared for the year, `C(k)`, and every reader takes it from there:
  the balances `av_sur_pp`, the bonus sum `bonus_si_pp`, the *Barauszahlung* `surplus_paid_pp`, the *Todesfallbonus* and the
  *Beitragsverrechnung* `prem_rebate_pp`. Zeroing it in the Wartezeit therefore zeroes the year's credit in every use at once. The
  interest surplus, the risk surplus, the basic surplus and the rider surplus are all inside it, so the wait covers all four.
- **The Schlussüberschussanteil.** `term_bonus_pp` accrues `term_rate(k-1) x surplus_base_pp(k-1)` (or the 3 ‰ of the
  *Versicherungssumme* of generations 1942, 1967 and 1987) on the reserve, not on the credit, so the accrual is suppressed explicitly
  for a year in the Wartezeit. The accrual is the terminal share's, which the declared surplus of the year would otherwise have led
  to; it is not a separate entitlement.
- **Not changed.** `surplus_base_pp(k)` itself is not gated: it is the base of the interest surplus and it feeds `bonus_res_pp`, which
  is a reserve of the bonus sum and not a credit. The guaranteed reserve `res_pp`, the premium and the first-order equivalence, the
  *Rückkaufswert* and the death and maturity benefits read no gated cell beyond these.
- **The checks.** `check_surplus_roll_fwd_resid` reads `surplus_credit_pp(k)` as its `C(k)` and `surplus_paid_pp`, both zero in the
  Wartezeit, so every leg closes as it did; no `check_` cell is changed. The wait is outside `check_res_roll_fwd`, which reads the
  guaranteed reserve only.
- **Shipped points.** No shipped point carries `tariff_id` = `vl` or `tariff_tier` = `kollektiv`, and the item is 0 on every other
  tariff, so the gate is inert on them and the shipped figures keep their bits. Nothing was executed (no shell), so this is argued, not
  measured.

### The Schlussüberschussanteil on death and on surrender (`term_bonus_wait_*`)

Task decision of 2026-11-27 [std], footnote 111 of `product-spec.md`. The accrued *Schlussüberschussanteil* is paid on a death and on a
surrender (and on the call of the *Abrufphase*) only once a third of the policy term has run, at most after ten years, and from then on
pro rata. At the *Ablauf* it is paid whole, as before. The items are `term_bonus_wait_divisor` = 3 and `term_bonus_wait_max_years` = 10
of `param_tariff_type.csv`, and `term_surr_share` = 1 (it was 0).

```
term_bonus_wait_years()  = min( policy_term_m() / 12 / term_bonus_wait_divisor ,  term_bonus_wait_max_years )
done(t)                  = duration(t) + 1 where is_anniv(t), else duration(t)      completed policy years at the end of month t
term_bonus_pay_share(t)  = 0                                 where done(t) < term_bonus_wait_years()
                         = min( 1 , done(t) / (policy_term_m() / 12) )              otherwise (pro rata, capped at one)
term_bonus_paid_pp(t)    = term_bonus_close_pp(t) x term_bonus_pay_share(t)
```

- **Where it is read.** `death_surplus_pp(t)` (so `benefit_full_pp` and the death benefit, and through `surr_value_pp` the § 161 VVG
  suicide share's surrender value), `surr_value_pp(t)` with the switch `term_surr_share` = 1, and `call_value_pp(t)`. The maturity
  `maturity_total_pp(t)` still reads `term_bonus_close_pp(t)` whole, so the *Ablauf* is unchanged. The balance `term_bonus_pp(k)` is
  not touched: no accrual, no compounding, and the ledgers `check_surplus_roll_fwd` reads do not move.
- **The term.** The term is `policy_term_m()` in months over twelve. The Wartezeit is the smaller of a third of the term and ten years,
  so a term of thirty years or more gives ten. The *Sterbegeld* term (`policy_term_m` under the tariff `sterbegeld`, to age 100) falls
  under the same rule.
- **The reading of *anteilig*.** The payable share is the completed policy years over the term: a contract that has run 12 of 30 years
  pays 40 % of its accrued share, and one at the end of its Wartezeit (10 of 30 years) pays a third. Before the Wartezeit ends nothing is
  paid on death or surrender. Other readings (pro rata counted from the end of the Wartezeit, or monthly pro rata) are not taken.
- **The checks.** No `check_` cell reads the death or the surrender amount against the balance. `check_surr_floor` and
  `check_surr_nonneg` test only that the payable value stays at or above the § 169 floors and is non-negative, which the share keeps,
  since the floors are taken after the deductions as before.
- **Shipped points and tests.** Nothing was executed (no shell), so the effect on the shipped points is argued, not measured.
  `tests/test_core_literals.py` holds `term_surr_share` at the former literal 0.0 (`KLV_MOVED_REFERENCES`); that test is not changed
  here, as tests are out of scope, and it will report the new value.

### The Ansammlungszins (`ans_rate`)

Task decision of 2026-11-27 [std], footnote 110 of `product-spec.md`. The *Ansammlungszinssatz* is no longer a table cell read from
`surplus_rate_table.csv`; it is a rule on the *Gesamtverzinsung* of the year, 0.20 pp below it and never below the *Rechnungszins*.
The cells are `ans_rate(k)`, `gesamt_rate(k)` and `ans_terminal_rate(k)` of `KLV_DE_S.Projection`, the margin is the item
`ans_rate_margin` (0.002) of `param_tariff_type.csv`, and the readers are `pool_rate(pool, k)` and therefore `accum_rate(k)`, the
rates of `av_sur_pp`, of the *Dauerabkürzung* and of the *Erlebensfallbonus*.

```
gesamt_rate(k)        = decl_rate(k) + ans_terminal_rate(k)
ans_terminal_rate(k)  = term_rate(k)   where term_bonus_ssum_rate() = 0 (every generation but 1942, 1967 and 1987)
                      = 0              for generations 1942, 1967 and 1987 (the terminal share is 3 ‰ of the Versicherungssumme)
ans_rate(k)           = max(gesamt_rate(k) - ans_rate_margin, int_rate_yr(k, "bonus"))
```

- **The floor.** `int_rate_yr(k, "bonus")` is the contract's *Rechnungszins* of the year, the same rate the interest surplus
  `zins_ueberschuss_rate` subtracts, so under a *Zinstreppe* the floor falls with the rate where the step runs.
- **Base path.** 2.70 % + 0.40 % − 0.20 % = 2.90 %, above any *Rechnungszins* the shipped points carry, so the asymmetry of pitfall 15
  (`ans_rate > rechnungszins`) still holds in the base run.
- **Nil path.** Both declared rates are zero, the margin takes the rate below zero, and the floor binds: `ans_rate` equals the
  *Rechnungszins*, so the *Ansammlung* and the *Bonussystem* accumulate at the same rate on that path.
- **The table column.** `ans_rate` of `surplus_rate_table.csv` is no longer read (the Data docstring says so). The column and its
  provenance text still carry the former 2.70 % and are **stale** until the owner removes them.
- **Open.** Generations 1942, 1967 and 1987 contribute no terminal component to the *Gesamtverzinsung*, since their terminal share is not
  a rate on the *Deckungskapital*. Reading `term_rate` for them as well would add 0.40 pp to their Ansammlungszins. Nothing was executed
  (no shell), so the figures are argued, not measured.

### The special terms (Sondervereinbarung `sonder_b`): a Kulanzgutschrift at the Ablauf

Decision of 2026-11-27 [std], footnote 56 of `product-spec.md`. The same column `special_terms_id` as for `sonder_a`
(section above), read by `Projection.special_terms_key()`, which now accepts `none`, `sonder_a` and `sonder_b` and refuses
any other value. `sonder_b` grants a goodwill credit paid with the *Ablauf*; `stornoabzug_waived()` is true for `sonder_a`
only, so `sonder_b` leaves the surrender value as it is.

The rate is the item `special_terms_kulanz_rate` of `param_tariff_type.csv`, 0.0100, read by `Projection.kulanz_rate()`
(negative raises). `Projection.kulanz_active()` is true for `sonder_b`; `kulanz_pp(t)` is `kulanz_rate() × sum_insured_pp(duration(t))`
where it holds and 0 otherwise. The base is the sum insured of the policy year, `sum_insured_pp(k)`, which for a paid-up
contract is the reduced sum, so such a contract credits the reduced sum.

```
maturity_total_pp(t), t = proj_len() − 1:   (benefit_maturity_pp before the Verrentung, "The annuitisation at the Ablauf")
    gross = sum_insured + av_sur_close + bonus_si_close + term_bonus_close
            + bwr_participation_pp(t) + kulanz_pp(t)     # = max(bwr_rate_eff × res_guar_close, sockel_pp)
    maturity_total_pp = max(0, gross + deposit_bal − setoff_pp − pause_deficit_end)
```

**The Sicherungsbedarf cap.** `bwr_rate_eff` (`Projection.bwr_rate_eff()`) is `bwr_rate`, a row of `param_tariff_type.csv`, zero in the base run, except
that it is **zero where the contract's `rechnungszins` exceeds `bwr_rechnungszins_cap` = 0.02** (the same file, read as
`param("bwr_rechnungszins_cap")`), whatever `bwr_rate` says; the comparison is strict. The reason is the *Sicherungsbedarf*
of footnote 72 of `product-spec.md` (task decision of 2026-11-27, `[std]`). No shipped model point has a *Rechnungszins* above 0.02.

The credit sits inside `gross`, before the set-off, so the arrears, the deferred stock and the loan are set off against it
together with the rest; the total is floored at zero. `kulanz_pp` is read by `benefit_maturity_pp` only: it reaches the claims
(`claims(t, MATURITY)`) and so `net_cf` and `check_net_cf`, which reconcile through the claims, without any change to those
checks. It is not read by `surr_value_pp`, `benefit_death_pp`, or the reserves and the premium, and `check_equivalence_resid` is
unchanged: the premium equivalence is struck on the tariff's loadings and guaranteed benefits, not on the credit. The reserve
roll-forward `check_res_roll_fwd` is struck on the guaranteed reserve and is unchanged.

Shipped points: none carries `sonder_b` (the model-point table is not changed). The rule is **[std]** (footnote 56).

### The Sockelbeteiligung (`sockel_pp_init`)

Footnote 73 of `product-spec.md` (task decision of 2026-11-27, `[std]`). The column `sockel_pp_init` is read by
`Projection.sockel_pp()` (`model_point()["sockel_pp_init"]`, negative raises), a constant per policy, not accumulated.
It is paid in every case on three exits:

- **Ablauf**: `Projection.bwr_participation_pp(t)` = `max(bwr_rate_eff() × res_guar_close_pp(t), sockel_pp())`, read by
  `maturity_total_pp` in place of the bare entitlement. The base amount is credited against the entitlement, so the two
  are never added: the entitlement is paid only above the base amount.
- **Tod**: `benefit_full_pp(t)` adds `sockel_pp()` to the sum of the guaranteed leg, the surplus balances and the
  *Todesfallbonus*, before the death floor of footnote 27, so the floor credits it. No entitlement to the participation is
  modelled on death, so the base amount is the participation there, paid whole. `benefit_death_pp` reads it through
  `benefit_full_pp`; the § 161 VVG suicide substitution reads it through `surr_value_pp`.
- **Rückkauf**: `surr_value_pp(t)` adds `sockel_pp()` to the gated `gross` (after `surr_gate_open`), not deducted by the
  *Stornoabzug*, before the premium deposit, the open acquisition cost and the set-off, floored at zero. The gate holds it
  back for generations 1942, 1967 and 1987 as it holds back the rest of the value.

`bwr_rate_eff()` is not consulted for the base amount, so the *Sicherungsbedarf* cap of footnote 72 does not reduce it
("immer gezahlt"). Premium, reserves and `check_equivalence_resid` are unchanged, since the base amount enters none of
them. The checks `check_surr_floor`, `check_surr_nonneg` and `check_res_roll_fwd` read the surrender value and the reserve
and stay valid with a larger surrender value; no check was added. Shipped points: `sockel_pp_init` is meant to stay at the neutral value 0.0 (schema
neutral value, row `sockel_pp_init` above); the table was not inspected row by row, so this is the intent, not a verified
fact, and the next run of the tests must confirm that no shipped number moves. Test points that carry a base amount (for example point 19 in
the schema tables of this file) are a test matter and were not run (no shell). The catalogue entries U-9 and U-10 that the
task names are not in this repository; the crediting rule is the task's reading of them.

### The Bewertungsreserven on a key (`bwr_key_init`)

Decision of 2026-11-27 [std], task Bewertungsreserven bei Ablauf, footnote 126 of `product-spec.md`. The rule acts only where the model
point's `bwr_key_init` is above 0 (`Projection.bwr_key_init()`, negative raises); at the neutral value 0 both cells below are 0.0 and
nothing is read beyond the column.

```
bwr_key(t)         = bwr_key_init + sum over k = duration(0)+1 .. duration(t) of max(0, res_pp(k, "res"))
bwr_key_part_pp(t) = bwr_key_share * bwr_key_rate * bwr_key(t)          # 0.5 * 0.02, rows of param_tariff_type.csv
maturity_total_pp  : gross += bwr_key_part_pp(t)                        # next to bwr_participation_pp(t)
```

- **The key** starts in the month of the Stichtag (`t = 0`) at `bwr_key_init` and grows at each anniversary after it, the start of
  policy year k, by the *Deckungskapital* `res_pp(k, "res")` of that anniversary. The anniversary of month t counts in the key of
  month t. The sum is a loop over the policy years, not a recursion over the months. The Deckungskapital is floored at 0 (choice,
  where the task is silent: the early *gezillmerte* values are negative and must not lower a key). The key is per policy.
- **The participation** `bwr_key_part_pp(t)` takes the month of exit as its argument and is the only place the two rows are read.
  `maturity_total_pp(t)` adds it to the gross *Ablauf*, before the set-off, so it reaches the claims, `net_cf` and `check_net_cf`
  like the rest. The same cell is read on death and on exit (section "The Bewertungsreserven on a key on death and surrender").
- **Choices where the task is silent.** It is paid in addition to `bwr_participation_pp` (the entitlement at `bwr_rate_eff` and the
  *Sockelbetrag*) and is not credited against the base amount; the *Sicherungsbedarf* cap of footnote 72 does not reduce it.
- **Shipped points.** Points 19 and 24 carry `bwr_key_init` = 150.0, so their *Ablauf* rises by 0.5 · 0.02 · key; all other shipped
  points are at 0.0 and unchanged. The reserve, the premium and every check cell are not changed.

### The Bewertungsreserven on a key on death and surrender

Decision of 2026-11-27 [std], task Bewertungsreserven bei Tod und Rückkauf, footnote 127 of `product-spec.md`. The same cell
`bwr_key_part_pp(t)` is read with the month of the exit `t`, so the key is the key of that month. Zero where `bwr_key_init` is 0.

```
benefit_full_pp(t)        : ... max(benefit, death_min_floor_pp) + bwr_key_part_pp(t)      # death, after the floors, not credited
kapital_guthaben_pp(t)    : ... + sockel_pp() + bwr_key_part_pp(t)                         # tariff kapitalisierung, death
surr_value_uncapped_pp(t) : gross (inside the gate) += bwr_key_part_pp(t)                  # next to sockel_pp, no Stornoabzug
call_value_pp(t)          : gross += bwr_key_part_pp(t)                                    # call, before the set-off
```

- **Where it flows.** `death_leg_pp` takes `benefit_full_pp` and so the Wartezeit's accidental share, the premium refund
  (`premium_refund`, the larger of the benefit and the premiums paid, which is unchanged where the premiums are larger) and the
  suicide share. `benefit_death_pp` substitutes `surr_value_pp`, so the § 161 suicide share, the exclusion of benefits and the
  Kriegsklausel pay the participation through the surrender value. `surr_death_cap_pp` caps the surrender value and the call at
  `death_leg_pp`, which now carries the participation, so the cap is taken on the same amount. The reinsurance recovery
  `reins_recovery_pp` is capped at `death_leg_pp` as well.
- **Not carried** under erleben_brg (the death pays the premiums paid to date alone, as it does not carry the *Sockelbetrag*, the
  surplus or the death floor). Under the Wartezeit the premium refund branch, `prem_cum_pp`, does not carry it.
- **Set-off and deposit.** As for the *Ablauf*, the participation enters the gross before the premium deposit and the set-off, so
  the arrears, deferred premiums, loan and pause deficit are set off against it where they are set off against the claim.
- **Choices where the task is silent.** The participation is not credited against the floors (120 %, Mindesttodesfallschutz) nor
  against the *Sockelbetrag*, the cap of footnote 72 does not reduce it, and the call carries it because a call is a surrender
  without the *Stornoabzug* (footnote 62). The *Stornoabzug* does not touch it (footnote 107 is unchanged).
- **Checks.** No check cell is changed. `check_surr_floor` and `check_surr_nonneg` assert only that the payable value is
  non-negative, which the rule preserves; `check_net_cf` reads the claims and reconciles them through the statement.
- **Shipped points.** Points 19 and 24 carry `bwr_key_init` = 150.0; their death and surrender claims rise by 0.5 · 0.02 · key.
  All other shipped points are at 0.0 and unchanged. Not run (no shell).

### The Termfixversicherung (`tariff_id` = `termfix`)

Footnote 74 of `product-spec.md` (task decision of 2026-11-27, `[std]`). The rule reads the model point's column `tariff_id`
through `Projection.termfix()` (`model_point()["tariff_id"] == "termfix"`); no other tariff value changes anything. Model
points 15 and 24 carry `termfix`; the model point table is not changed. The cells that branch on it:

- **Decrements**: `pols_if_at(t, "AFT_DEATH")` is `pols_if(t)` under termfix, and `pols_death(t)` is 0, so the in-force
  `pols_if` is reduced by surrender only. `pols_lapse` and `pols_maturity`, which the core derives from `pols_if_at`, follow
  without an override. The closure `pols_if(t) - pols_if(t+1) - pols_death(t) - pols_lapse(t) = 0` holds, and the last
  month's lapse is closed as before.
- **Premium**: `pols_prem(t)` under termfix is the premium-paying cohort, `pols_if_init()` at `t_start()`, then
  `pols_prem(t-1) (1 - mort_rate_mth(t-1)) (1 - lapse_rate_mth(t-1))`, zero outside the frame. The core's `premiums(t)`
  reads it through `prem_inst_pp(t) * pols_prem(t)`; the deaths end the premium, the surrenders end it too.
- **Benefits**: `benefit_death_pp(t)` returns 0 under termfix (the claim is 0 in any case, `pols_death` being 0). The
  *Ablauf*, `benefit_maturity_pp` and `maturity_total_pp`, is unchanged and reads `pols_maturity`, which counts the in-force
  survivors of the surrenders, the dead included.
- **Pricing**: `tariff_death_sum()` is 0 under termfix, so `tariff_death_pv` is 0. `tariff_maturity_pv(purpose)` is
  `SE disc_factor(n)` under termfix, without the core's survivorship `pols_tariff(n)`. `tariff_annuity` keeps the core's
  survivorship, so the premium is struck on the premium-paying cohort. `tariff_benefit_pv` is therefore the maturity value
  alone, and `check_equivalence_resid` closes on the same expressions as before.
- **Reserve**: `pv_benefit_fut(k, purpose)` under termfix is `SE disc_factor_fwd(k, n-k)`, the survival leg without the
  death leg, which is zero. The annual Fackler death term of `res_pp_at(k, "AFT_INT")` under termfix is
  `q termfix_death_res(k+1)`, with `termfix_death_res(k) = SI(k-1) disc_factor_fwd(k, n-k, "res")` on the sum of the year of
  the death, `sum_insured_pp(k-1)` (the paid-up sum once paid-up, which the dead policy keeps as the living one does),
  that sum itself at the term's end `k = n` (a death in the last policy year is paid at the *Ablauf* that closes it) and
  zero after it,
  in place of `rating_factor q SE death_ratio`. The roll-forward `check_res_roll_fwd_resid` reads it unchanged: with
  `V(k) = SE v^(n-k) - P ä_k` on the premium-paying cohort, `(V(k) + P)(1+i) = q D(k+1) + (1 - q) V(k+1)` holds exactly. The
  monthly `res_death_pp(t)` under termfix is `SI(duration(t)) (1+i)^(-(12 n - duration_mth(t))/12)`, zero from the term's end; the monthly
  grid is an approximation of the annual form, not checked against it.
- **Rating**: no *Risikozuschlag* applies to the termfix death leg, which is absent; the premium's `rating_factor` load on the
  death leg (`tariff_death_load`) therefore has no effect for termfix, and the reserve's death term has no `rating_factor`.

The check cells are not changed. `check_pols_roll_fwd`, `check_decrement_closure`, `check_res_roll_fwd` and
`check_equivalence` close on the algebra above for termfix and are read unchanged. Nothing was run (no shell). The annual roll
and the monthly reserve were derived on paper and are not confirmed by a run.

Overrides against `tests/test_core.py`: the cells `pols_if_at`, `pols_death`, `pols_prem` and `tariff_maturity_pv` are
overridden by this product, and the table of `tests/test_core.py` declares them `derived` for `kapitallebensversicherung`, so
`test_a_unified_cell_is_derived_or_overridden` will fail for them. The tests were not changed (they are off-limits for this
task); the table must be updated by the owner to `override` for these four, with the `Override reason:` line each already carries.
`pols_lapse` and `pols_maturity` stay `derived`, as the table declares.

### The Teilauszahlung (`tariff_id` = `teilauszahlung`, `payout_plan_id` = `plan_a` or `plan_b`)

Footnote 75 (`plan_a`) and footnote 76 (`plan_b`) of `product-spec.md` (task decisions of 2026-11-27, `[std]`). The rule reads two
model point columns through `Projection.teil_plan()`: `tariff_id` must be `teilauszahlung` and `payout_plan_id` must not be `none`;
`plan_a` and `plan_b` are the plans implemented, any other key raises a `ValueError`. Points 18 (`gemischt`) and 24 (`termfix`)
carry `plan_a` and do not read it; no point carries `plan_b`; the model point table is not changed. The cells that branch on it:

- **Dates and shares**: `teil_years()` gives under `plan_a` `(Y1, Y2) = ((n+1)//2, (3n+3)//4)` in whole policy years, `n = policy_term()`,
  raising unless `1 <= Y1 < Y2 < n`; under `plan_b` the tuple `range(5, n, 5)`, the years 5, 10, ... below the term, raising where it is
  empty (a term of five years or less). `teil_part_share()` is 0.25 under `plan_a` and 0.1 under `plan_b`. A part at time Y is the end of policy year Y-1: `teil_part_at(t)`
  is `teil_part_due(duration(t)+1)` in the anniversary month (`is_anniv`), so it falls in the month `duration(t) = Y-1`, as the
  *Barauszahlung* does in its month. `teil_remaining_share(T)` is `1 - sum(teil_part_share() for Y < T)`: 0.5 at the *Ablauf*
  under `plan_a`, 0.6 under `plan_b` on a term of 25 years (four parts of 0.1), and the full sum for an early maturity at an
  anniversary before the first part.
- **Cash flow**: `claims_partial(t)` adds `teil_part_at(t) * sum_insured_pp(duration(t)) * pols_if_at(t, "AFT_DEATH") *
  (1 - lapse_rate_mth(t))`, the survivors of both decrements as `pols_maturity` counts them. `maturity_total_pp(t)` multiplies
  its `sum_insured_pp` by `teil_remaining_share(duration(t)+1)`, so `benefit_maturity_pp` carries the rest only. The death
  claim is unchanged: `sum_insured_pp` times `death_ratio`, full, whatever has been paid.
- **Pricing**: `tariff_maturity_pv(purpose)` is `SE (0.25 v^Y1 p(Y1) + 0.25 v^Y2 p(Y2) + 0.5 v^n p(n))` under plan_a, and
  `SE (0.1 sum_y v^y p(y) + (1 - 0.1 #parts) v^n p(n))` over the years `y` of `teil_years()` under plan_b, with
  `p` the tariff survivorship `pols_tariff`; `tariff_death_pv` is unchanged. `tariff_benefit_pv`, `prem_net_level_pp` and
  `check_equivalence_resid` read it, so the derived premium rises with the parts and the equivalence closes as before.
- **Reserve**: `pv_benefit_fut(k, purpose)` at `rem = n - k > 0` is `SD * death + SE * (part + rest)`, where `part` sums
  `teil_part_share() v^(y-k) p(k -> y)` over the part years `y > k` and `rest` is `teil_remaining_share(n) v^(n-k) p(k -> n)`
  (0.5 under plan_a, the same form under plan_b); at `rem = 0` it is `teil_remaining_share(n) SE`, 0.5 SE under plan_a.
  The annual closing value `res_pp_at(k, "AFT_INT")` is the Fackler value less the part per policy at the year's end,
  `teil_part_due(k+1) * sum_insured_pp(k)`: the Fackler form `(V+P)(1+i) = q SD + (1-q)(V(k+1) + A(k))` holds before the
  part, so the closed value is `V(k+1)`, the reserve `res_pp(k+1)` reads. `check_res_roll_fwd_resid(k)` is therefore read
  unchanged. The monthly `res_survival_pp(t)` carries the part in its month and the rest at the last month, which the
  core's `res_flow_terms` roll back.
- **Surplus**: the closing guaranteed reserve `res_guar_pp`, the surrender value and the surplus base (`surplus_base_pp`) read
  `res_pp_at(k, "AFT_INT")` and so follow the post-part reserve. No surplus cell is changed.

Not modelled: a claim expense for a part payment (`claim_expenses` counts deaths, maturities and surrenders only); a contract that
has passed a part year at the valuation date is taken to have it still to come, since the model point states no paid part; and the
part payments are not split by surplus pool. The check cells are not changed. Nothing was run (no shell): the derivation of the
reserve identity and of the equivalence is on paper, and the per-policy survival of the monthly cash flow is the same
`pols_if_at` the maturity uses, not confirmed by a run.

### The tariff verbunden (`tariff_id` = `verbunden`)

Footnote 77 of `product-spec.md` (task decision of 2026-11-27, `[std]`), `joint_form` = `first`; footnote 78 gives `last`
(task decision of 2026-11-27, `[std]`, the mechanics below under "joint_form = last"). The gate is `Projection.joint_life()`: it is
False for every tariff but `verbunden`, and under `verbunden` it requires `lives` = 2, `joint_form` = `first` or `last`, and
`life2_alive_init` = 1, raising a `ValueError` otherwise (`survivor` included). `joint_last()` is the test of `last`. No shipped
point carries `verbunden`; the model point table is not changed. The second life's columns are read through the core's cells
`age2`, `sex2`, `smoker_key2`, `issue_age2`.

- **Second-life mortality**: `mort_table_access2(sex_code)` (smoker table `dav2008t_r_proxy` or `dav2008t_nr_proxy` from
  generation 2008 on, else `mort_table_name()`, age shift 0, factor 1), and `mort_rate_at_age2(x)` (the core's
  `mort_rate_table2`, with the female discount of generation 1942 as `mort_rate_at_age` has it). The core's
  `mort_rate2`, `mort_rate_mth2` and `age2` then give the best-estimate second life.
- **First-order tariff**: `mort_rate_tariff_at_age2(x, purpose)` (the unisex blend, or the own sex before 2013) through
  `mort_rate_sex_tariff2` and `mort_rate_table_basis2`. `mort_rate_tariff_life(t)` and `mort_rate_tariff_life2(t)` are the two
  lives' annual rates with the loading, and the overridden `mort_rate_tariff(t, purpose)` is `q1 + q2 - q1 q2` (capped at 1)
  under `verbunden`, the single rate otherwise. The core's `pols_tariff`, `tariff_death_pv`, `tariff_annuity`,
  `tariff_benefit_pv`, `tariff_term_annuity` and `res_mort_tariff_mth` read it, so the premium equivalence,
  `check_equivalence`, and the monthly reserve use the joint survivorship without a change to them. The KLV maturity
  `tariff_maturity_pv` multiplies `pols_tariff(n)`, the survivorship of both lives.
- **Year-indexed rate in the loops**: `tariff_q_year(k, purpose)` is the annual first-order rate of policy year k, the single
  life's `mort_rate_tariff_at_age(age_y(k))` as before, or the joint `mort_rate_tariff(12 k)`. The loops that read
  `mort_rate_tariff_at_age(x + j)` now read `tariff_q_year(k + j)`, where `x = age_y(k)` and the single life's value is the same
  integer age, so the single-life numbers are unchanged: `pause_deficit_pv`, `pause_lost_ann`, `pv_benefit_fut`,
  `ann_due_prem_fut`, `manual_adj_res_pp` (the Fackler release of the manual correction), `res_pp_at(k, "AFT_INT")` and
  `bfz_uplift_pp`.
- **Projection**: `joint_mort_rate_mth(t)` is `q1 + q2 - q1 q2` of `mort_rate_mth(t)` and `mort_rate_mth2(t)`, and
  `pols_death(t)` and `pols_if_at(t, "AFT_DEATH")` read it, so `pols_if` (the survivors of both lives), `pols_maturity`,
  `pols_lapse` and the claims follow. The first death ends the contract: `pols_if` and `pols_death` carry the joint rate, and
  the in-force of a month is the both-alive count, since no state with one life alive is in force under `first`. The monthly
  rates compound to the annual joint rate, `(1 - q_joint) = (1 - q1)(1 - q2)` in both.
- **Bonus basis**: `bonus_mort_rate_at_age2(x)` (smoker table of the second life, unisex blend, factor 1) and
  `bonus_q_year(y)` (joint with `age2(12 y)`) are read by `pv_bonus_basis(k)` in place of the first life's rate, so the
  paid-up and bonus purchases follow the two lives. The bonus sum is priced on the same survivorship as the guaranteed benefit.
- **Premium concession**: `prem_reduction_factor()` reads `sex()` of the first life. Not changed; see footnote 77.

**`joint_form` = `last` (footnote 78).** The contract is in force while either life is alive and its death is the second one.
- **First-order tariff**: `tariff_life_survival(y, purpose, life)` is the single-life survivorship at policy year `y` from the
  annual rates `mort_rate_tariff_life(12 j)` and `mort_rate_tariff_life2(12 j)`, and `joint_last_survival(y)` is `p1 + p2 - p1 p2`.
  `mort_rate_tariff(t)` under `last` is `1 - p(y+1)/p(y)` with `y = t // 12` (capped, and 1 where `p(y)` is 0), so the core's
  `pols_tariff` returns `p(y)` exactly, the survivors of either life, and `tariff_death_pv`, `tariff_annuity`, `tariff_q_year`
  and the reserve's `res_mort_tariff_mth` read the annual rate of the second death.
- **Projection**: `joint_mort_rate_mth(t)` is `prob_second_death(t) / prob_any_alive(t)` of the core's state probabilities
  (`prob_any_alive` = both alive plus exactly one alive, `prob_second_death` the death of the last life in month `t`), so
  `pols_if` is the survivors of either life, `pols_death` the second death, and `pols_maturity` the Ablauf on the contract still in force.
  The core's `prob_alive1`, `prob_alive2` recursions are read at every call, so the projection is O(T²) in the months; not optimised.
- **Bonus basis**: `bonus_survival_last(y)` builds the same `p1 + p2 - p1 p2` on `bonus_mort_rate_at_age` and
  `bonus_mort_rate_at_age2`, and `bonus_q_year(y)` is `1 - p(y+1)/p(y)` under `last`.
- **Reserve**: the reserve is the average over the states of the contract (both alive, or the survivor alone), conditional on
  being in force. With the exit rate of the second death the Fackler roll `(V + P)(1 + i) = q D + (1 - q) V(k+1)` holds for that
  cohort average, since every cash flow is linear in the cohort survivorship; the survivor's reserve is not split out.
- **Not modelled**: the suicide substitution is applied to the death that ends the contract without regard to which life; the
  two lives are independent; no survivor-only state at the valuation date (`life2_alive_init` = 1 is required). The checks are not
  changed: `check_pols_roll_fwd`, `check_decrement_closure`, `check_res_roll_fwd` and `check_equivalence` read the joint cells
  through the same functions. Nothing was run (no shell).

Not modelled: under `first` the core's `prob_*` cells (`prob_both_alive`, `prob_first_death`) are not read, since the projection carries the
joint rate directly; the two lives are independent; no dependence of the survivor's rate on the partner's death. The
checks are not changed: `check_pols_roll_fwd`, `check_decrement_closure`, `check_res_roll_fwd` and `check_equivalence` read
the joint cells through the same functions. The overrides `mort_rate_tariff`, `mort_table_access2`, `mort_rate_at_age2`
and the altered `pols_death` and `pols_if_at` are not listed as derived in `tests/test_core.py`, so the cell-table test may
need an entry for them; the tests were not changed. Nothing was run (no shell).

### The tariff sterbegeld (`tariff_id` = `sterbegeld`)

Footnote 79 of `product-spec.md` (task decision of 2026-11-27, `[std]`). The gate is `Projection.sterbegeld()`
(`model_point()["tariff_id"] == "sterbegeld"`). Under the tariff the contract is the endowment's, with the term fixed
by age: the term and the premium term are read from the age at issue rather than from the columns `policy_term_m`
and `prem_term_m`, which the tariff does not read. The two overrides are:

- `policy_term_m()` = `12 (sterbegeld_age_ablauf - x)` months, with `sterbegeld_age_ablauf` = 100 in
  `param_tariff_type.csv`; `prem_term_m()` = `12 (sterbegeld_age_praemie - x)` months, with
  `sterbegeld_age_praemie` = 85. `x` is `sterbegeld_issue_age()`, the age at issue, which must be 0 to 83 and raises
  otherwise: at 84 the premium term is one year, and `prem_term_m() == 12` is the test of an *Einmalbeitrag*
  (`is_single()`, `int_step_active()`, the surplus and the premium-pause cells). Every other tariff keeps the column,
  in the form the core reads it, `int(model_point()[...])`.
- The horizon follows: `horizon_age()` is `issue_age() + policy_term()` = 100, and `proj_len()` runs to the Ablauf
  at 100 with `horizon_rest_mth()` 0, since the term is a whole number of years.

Nothing else branches on the tariff. The death ends the contract and the premium, the claim is the sum insured with the
surplus balances (`benefit_death_pp`, `tariff_death_sum()` unchanged), the survivors at the *Ablauf* receive the sum
insured through `tariff_maturity_pv` and `maturity_total_pp` as on the endowment, and the surrender value is the
endowment's with the fixed 50 euro of footnote 41 (`stornoabzug_fix_pp`). The premium equivalence, the reserves and
`check_equivalence` read the two overridden terms through `policy_term()` and `prem_term()` and close as before. No
check cell is changed. No shipped model point carries `sterbegeld`, so no shipped point moves; the model point table is
not changed.

The overrides `policy_term_m` and `prem_term_m` are declared `derived` for this product in `tests/test_core.py`
(the table lists them so), so `test_a_unified_cell_is_derived_or_overridden` will fail for them until the owner
updates that table to `override`; the tests were not changed. Nothing was run (no shell): the consequences for the
frame and the premium are on paper, not confirmed by a run.

### The Wartezeit of the tariff sterbegeld (`sterbegeld_wait_years`, `sterbegeld_accident_share`)

Footnote 80 of `product-spec.md` (task decision of 2026-11-27, `[std]`). The rule is a claim rule and reads only
the death benefit. Two keyed items of `param_keyed.csv` carry it on the tariff `sterbegeld` (generation `-`):
`sterbegeld_wait_years` = 2 (amended from 3, task "Selbsttötung: Wartezeit zwei statt drei Jahre im Tarif sterbegeld") and `sterbegeld_accident_share` = 0.05; `param_tariff_type.csv` holds both at 0 for
every other tariff, so the window is empty there and nothing moves. The Projection reads them through
`wait_years()` and `wait_accident_share()`.

The non-suicide leg of a death is `death_leg_pp(t)`. With `A` the set-off of `setoff_pp(t)`, `D` the deposit
balance `deposit_bal_pp(t)`, `F` the full benefit `max(0, benefit_full_pp(t) + D − A)` and `R` the refund
`max(0, prem_cum_pp(t) + D − A)`, `a` the accident share and `w` the window in years:

```
death_leg_pp(t) = F                                   duration(t) >= w  (and every tariff but sterbegeld)
death_leg_pp(t) = a · F + (1 − a) · R                 duration(t) <  w  (sterbegeld)
```

`prem_cum_pp(t)` is the *aufgelaufene Beitragssumme* of section "The aufgelaufene Beitragssumme", the premiums paid per
policy to the end of month `t` (footnote 54), so the refund is the premium that has actually been settled, arrears and
deferred instalments excluded. `benefit_death_pp(t)` is then unchanged in form:

```
benefit_death_pp(t) = (1 − suicide_share) · death_leg_pp(t) + suicide_share · surr_value_pp(t)   duration(t) < 3
benefit_death_pp(t) = death_leg_pp(t)                                                             duration(t) >= 3
```

The § 161 VVG substitution keeps its own window of three years (`duration(t) < 3`), which the task does not change; the
Wartezeit of `wait_years()` is two years. Hence in policy year 3 a suicide still pays the *Rückkaufswert* while the
other deaths pay the full benefit, `death_leg_pp(t)` with `duration(t) >= w`. The suicide share pays the *Rückkaufswert* and the
rest pays the leg above. For every tariff but sterbegeld `death_leg_pp(t)` equals `max(0, benefit_full_pp(t) + D − A)`,
so the expression reduces to the one of the section "The premium arrears" and the baseline is unchanged.

Not changed, and an open point for the owner: `sum_death()`, `tariff_death_sum()`, the premium equivalence, the reserves
(`res_pp`, `res_death_pp`) and `check_equivalence` still read the full death sum in every year. The premium is therefore
struck as if the window paid the full sum, and the refund paid in the window is a saving against that basis. A *Wartezeit*
product would carry a premium on the refund basis; this is not modelled. No check cell is changed, since none reads the
death benefit against the tariff. Nothing under `tests/` was changed, and nothing was run (no shell): a test that asserts the § 161 formula of section
"The premium arrears" for the window, if one exists, is not checked here.

No shipped model point carries `tariff_id` = `sterbegeld`, so no shipped point moves; the model point table is not changed.

### The tariff erleben_brg (`tariff_id` = `erleben_brg`)

Footnote 81 of `product-spec.md` (task decision of 2026-11-27, `[std]`). The gate is `Projection.erleben_brg()`
(`model_point()["tariff_id"] == "erleben_brg"`). The tariff is the endowment with a Beitragsrückgewähr on death: the
*Erlebensfallleistung* `sum_assured` is paid at the *Ablauf* to a survivor, and a death before it pays the premiums
paid to date. The term and the premium term are the model point's `policy_term_m` and `prem_term_m`, as on the endowment;
no age rule of section "The tariff sterbegeld" applies.

The non-suicide leg of a death is `death_leg_pp(t)`, which under the gate is the refund in every policy year, with `A`,
`D` and `R` as in section "The Wartezeit of the tariff sterbegeld":

```
death_leg_pp(t) = R = max(0, prem_cum_pp(t) + D − A)      erleben_brg, every duration(t)
```

No sum, no `death_surplus_pp` and no `death_bonus_close_pp` enter the leg, and `death_floor_ratio` is not reached, since
`benefit_full_pp(t)` is not read on this tariff. The § 161 VVG substitution of `benefit_death_pp(t)` is unchanged and
applies in years 1 to 3 (`suicide_share` pays `surr_value_pp(t)`); from year 4 `benefit_death_pp(t) = death_leg_pp(t)`.

Not changed, and an open point for the owner: `sum_death()`, `tariff_death_sum()`, the premium equivalence, the
reserves (`res_pp`, `res_death_pp`) and `check_equivalence` still read the full death sum `sum_assured × death_ratio`.
The premium is struck as if the death paid the sum, so the refund is a saving against that basis and the reserve
is held against a larger death claim than the one paid; the matching premium is not modelled. The surplus balances of
a dead policy are not paid on the death. No check cell
is changed, since none reads the death benefit against the tariff. Nothing under `tests/` was changed, and nothing was
run (no shell).

The source the task names, [S15] (`sources.md`), does not state a refund rule; the rule is the task's reading and `[std]`.

No shipped model point carries `tariff_id` = `erleben_brg`, so no shipped point moves; the model point table is not changed.

### The premium refund on death (`premium_refund`)

Footnote 82 of `product-spec.md` (task decision of 2026-11-27, `[std]`). The gate is `Projection.premium_refund()`, which
reads the item `premium_refund` of `param_tariff_type.csv`: 1 for every tariff, 0 off, any other value a `ValueError`. The
item is a tariff-level row, not a keyed one, so it applies to every tariff; it is 1 in the shipped table.

With `B(t)` the death benefit of `benefit_full_pp(t)` (the guaranteed sum, the surplus balances, the *Todesfallbonus* and the
death floor, as before), `P(t)` the premiums paid to date `prem_cum_pp(t)`, `D` the deposit balance and `A` the set-off
(`setoff_pp(t)`), the full claim of a death outside the Wartezeit becomes:

```
claim_full(t) = max(0, max(B(t), P(t)) + D − A)      premium_refund = 1, every tariff not erleben_brg
claim_full(t) = max(0, B(t) + D − A)                 premium_refund = 0, or erleben_brg (its leg is R, below)
```

Hence the premiums are refunded only where they exceed the benefit; where `B(t) ≥ P(t)` nothing changes. The Wartezeit of
the tariff sterbegeld keeps its own leg (`death_leg_pp` mixes the accidental share of `claim_full(t)` with the refund
`R = max(0, P + D − A)`, the refund not being raised by the rule); under erleben_brg the gate returns `R` before the rule is
read. The § 161 VVG substitution of `benefit_death_pp(t)` stands on top, as in the other sections.

Not changed: `sum_death()`, `tariff_death_sum()`, the premium equivalence (`check_equivalence_resid`), the reserves
(`res_pp`, `res_death_pp`, `check_res_roll_fwd`) and the surplus ledger still read the full death sum. The refund is a claim
rule on a full-sum premium, so the reserve is held against the sum and not against the refund that can exceed it. The death
claim feeds `claims_death` and so `check_net_cf`, which reconciles it through `benefit_death_pp` without a change; no check
cell is changed. Nothing under `tests/` or `tools/` was changed, and nothing was run (no shell), so the effect on the shipped
points is not measured: on a `death_ratio` below 1 the refund bites in the later policy years, once the premiums paid exceed
the sum, and on a shipped point where the premiums exceed the benefit earlier.

### The tariff vl (`tariff_id` = `vl`): the floor of half the premiums

Footnote 83 of `product-spec.md` (task decision of 2026-11-27, `[std]`). The gate is `Projection.tariff_vl()`, the model point's
`tariff_id` = `vl`; the share is the item `vl_prem_floor_share` = 0,5 of `param_tariff_type.csv`, read by
`vl_prem_floor_pp(t)` and `vl_paid_up_floor_pp()`. No *Zusatzbausteine* are modelled, for this tariff or any other.

With `P(t) = prem_cum_pp(t)` the premiums paid to date per policy and `s` the share:

```
RK(t)  = max(payable(t), s P(t))                  surr_value_pp(t), every tariff; the floor is 0 off vl
BSS    = max(bfz_si_pp_old, s P(12 bfz_year − 1))   bfz_si_pp(), the paid-up sum; the floor is 0 off vl or without election
```

`payable(t)` is the value of `surr_value_pp` as before (the gate, the § 169 legs, the *Stornoabzug*, the deposit, the acquisition
balance and the set-off), floored at zero. The floor is taken after the set-off and the deposit, so it is the amount paid at a
surrender, and it is zero before the first premium, since `P(0) = 0`: the value is at least half the premiums from the start.

The paid-up floor is struck on the premiums paid up to the end of the election year, `prem_cum_pp(12 bfz_year − 1)`, the month
before the first paid-up month `pup_start_mth()`. The premium-paying months read there are before the election, so `pu_share`
and `is_paid_up` return before they reach `bfz_si_pp()` for them: no cycle is introduced, though it is an argument, not a proof,
and it was not run.

The reserve roll-forward has to close on the larger purchase. `bfz_uplift_pp(k)` used `res_guar_pp(k)` as the value bought in
the election year; it now uses `max(res_guar_pp(k), s P · pu_single_prem(k+1, "prem"))`, which is `res_guar_pp(k)` exactly
where the floor does not bind (and on every tariff but vl, where the floor term is 0). Where it binds, the uplift credits the
extra purchase, so `check_res_roll_fwd` still holds by construction. The former identity "`bfz_si_pp() × pu_single_prem = res_guar_pp`"
of the docstrings is now the statement "`= max(res_guar_pp, floor)`". No `check_` cell is changed: `check_surr_floor_resid` tests
the § 169 floor and the *Rückkaufswert* only for non-negativity, and the vl floor is above it, so it is not affected; the vl floor
holds by the `max` in `surr_value_pp` and `bfz_si_pp`, which makes a separate check tautological and it was not added.

Not changed: the premium, the first-order tariff, the reserves before the election and the pricing equivalence. The floor
is not in the premium, so the insurer funds it from its own margin where it binds. The rule was not run (no shell); nothing under
`tests/` or `tools/` was changed, and no shipped model point carries `tariff_id` = `vl`, so no shipped point moves. A partial
election (`bfz_share` below 1) takes the same floor on the paid-up part as bought, and an election year before the frame opened
reads the valuation-date `prem_cum_pp_init` as the premiums paid, an approximation that should be checked by the owner.

### The tariff kapitalisierung (`tariff_id` = `kapitalisierung`): no mortality in the premium and the reserve

Footnote 84 of `product-spec.md` (task decision of 2026-11-27, `[std]`). The gate is `Projection.kapitalisierung()`, the model
point's `tariff_id` = `kapitalisierung`; no keyed item and no row of `param_tariff_type.csv` is needed.

The first-order rate `mort_rate_tariff_at_age(x, purpose)` returns 0 under the gate for every purpose but `bonus`:

```
q1(x, prem) = q1(x, res) = q1(x, surr) = 0        kapitalisierung
q1(x, bonus) = the table's rate, as before        the bonus basis is neither the premium nor the reserve
```

Every first-order cell reads this rate through `tariff_q_year`, `pols_tariff` and `mort_rate_tariff`, so the premium annuity
(`ann_due_prem_fut`), the death leg of `pv_benefit_fut` (which is then 0), the pure endowment premium and the reserves
(`res_pp_at`, `res_net_pp`, `res_zill_pp`, the § 169 value) are the pure endowment's on the same zero. `check_equivalence_resid`
and `check_res_roll_fwd_resid` hold by the same algebra as before: the Fackler terms `f q1 SD` and `q1 si D` of
`res_pp_at(k, "AFT_INT")` vanish, so `(V + P)(1 + i) = V(k+1)`.

The best estimate is not changed: `mort_rate(t)` still drives the decrement `pols_death` and the death claim. On a death in
month `t` the non-suicide share is `death_leg_pp(t)`, which under the gate is

```
claim_death(t) = max(0, G(t) + D − A)          G(t) = kapital_guthaben_pp(t)
G(t) = res_guar_close_pp(t) + death_surplus_pp(t) + death_bonus_close_pp(t) + sockel_pp()
```

with `D` the deposit balance and `A` the set-off, as on every death. `res_guar_close_pp` is the guaranteed § 169 value at the
last anniversary, the pure endowment's `V` in the reserve; the surplus balances the death benefit already carries come on top.
No `Stornoabzug` and no open acquisition cost is deducted, since those are surrender deductions. The sum (`sum_death`,
`benefit_full_pp`), the death floor, the premium refund of `premium_refund` and the Risikozuschlag on the death leg are not
read, the gate returning before them. The § 161 VVG substitution of `benefit_death_pp(t)` stays on top in the first three
policy years: the suicide share pays `surr_value_pp(t)`, as before.

The aggregate reserve falls by about `V` per death through the decrement of `pols_if`, and the death pays `G`, which is `V`
plus the balances; so the reserve is released per death at the pure endowment's value, and the balances are carried by the
surplus ledger as on every tariff. The per-policy identity is not asserted by a check cell. No `check_` cell is changed:
`check_net_cf` reconciles the claim through `benefit_death_pp`, and `check_decrement_closure` and `check_pols_roll_fwd` run on
the best estimate, which is unchanged. Nothing under `tests/` or `tools/` was changed and nothing was run (no shell); no shipped
model point carries `tariff_id` = `kapitalisierung`, so no shipped point moves.

### The premium arrears (*Beitragsrückstand*)

Decision of 2026-11-26 [std], footnote 44 of `product-spec.md`: the premium owed per policy at the valuation
date, `arrears_pp_init` (`arrears_pp_init()` in `Projection`), is set off against the benefit of each exit,
in euros, floored at zero. With `A` the arrears and `t` the month of exit:

```
surr_value_pp(t)   = max( 0, gross(t) − acq_open_bal_pp(t) − A )          Rückkaufswert, surrender
benefit_death_pp(t) = max( 0, benefit_full_pp(t) − A )                   death, from policy year 4
benefit_death_pp(t) = (1 − suicide_share) · max( 0, benefit_full_pp(t) − A ) + suicide_share · surr_value_pp(t)
                                                                          death, first three years
benefit_maturity_pp(t) = max( 0, gross_maturity(t) − A )                 Ablauf, last month only
```

`gross(t)` is the sum of the legs of `surr_value_pp` (section "The fixed Stornoabzug of the tariff sterbegeld"
and the sections above). The surrender value is net of the arrears, so the suicide leg, which is a surrender
value by § 161 and § 169 VVG, is net of them too, and the arrears are not deducted twice inside a death claim.

The *Freistellung* carries no payment of its own: the election does not reduce `bfz_si_pp()`. That sum is the
§ 169 purchase, and `bfz_uplift_pp` and `check_res_roll_fwd` close on it (section "Rückkaufswert,
Beitragsfreistellung and the paid-up sum"); a deduction there would break that identity. The set-off against
the *beitragsfreie Leistung* is therefore made where the paid-up benefit is paid, at its exit, by the
death and maturity lines above and by `surr_value_pp`. Each policy has one exit, so it pays the arrears
once. `res_surr_pp(t)` and the reserves are not net of the arrears; they are the § 169 legs, not the payable value.

The valuation-date arrears are not accrued in the frame. The arrears of a contract in the state `arrears` are
accrued in the frame, see "Zahlungsverzug" below: the total set off at month t is `arrears_bal_pp(t)` =
`arrears_pp_init()` + `arrears_accrued_pp(t)`, and the three lines above read it in place of `arrears_pp_init()`.
Of the shipped points, 20 carries `arrears_pp_init` 100.0 (and 24, which descends from it, the same value);
the others carry 0.0, and no shipped point is in arrears, so `arrears_accrued_pp` is 0 on every point. The checks:
`check_surr_nonneg` and `check_surr_floor` read `surr_value_pp` and stay valid because it is floored at zero;
`check_res_roll_fwd` reads the reserves, which are unchanged. `check_net_cf` was not re-derived for this change:
its statement is built from the benefit lines above, and it has not been run.

### The policy loan (*Policendarlehen*)

Decision of 2026-11-26 [std], footnote 51 of `product-spec.md`. The model point carries the loan per policy at the
valuation date, `loan_pp_init` (euros), and its interest rate a year, `loan_rate`; both are columns of the model point
and neutral (0.0) on every shipped point. The loan is not repaid in the frame. Its cells are `loan_pp_init()`,
`loan_rate()`, `loan_int_pp(t)`, `loan_cf(t)`, `loan_bal_pp(t)` and `setoff_pp(t)`.

**Interest, paid in advance.** The interest falls due at the start of each policy year, in the month `t` with
`t % 12 == 0` and `t >= duration_m_init()`, and is charged whatever the premium state of the contract:

```
loan_int_pp(t) = loan_pp_init × loan_rate        at t % 12 == 0, t >= duration_m_init(); 0 otherwise
loan_cf(t)     = loan_int_pp(t) × pols_if(t)     income, per in-force contract at the start of the month
```

The interest is income of the insurer. The core's `net_cf` adds `income_other(t)` once, and the product sets
`income_other` to `loan_cf`; so `net_cf(t) = premiums(t) + loan_cf(t) − claims − expenses − commissions`, and
`check_net_cf` reconciles it through `net_cf_income_columns()` = `("premiums", "loan_cf")`, its only change. A
valuation in the middle of a policy year has no interest in its first months: the interest of that year fell
due before the valuation date, in advance, and is not refunded or collected again (**[std]**).

**Set-off at an exit.** The loan standing at the exit is set off against the benefit, like the premium arrears
and the unpaid deferred premiums (section "The premium arrears"). `loan_bal_pp(t) = loan_pp_init()` in every month,
since the loan is not repaid in the frame; `setoff_pp(t) = arrears_bal_pp(t) + deferred_prem_bal_pp(t) + loan_bal_pp(t)`,
and the three benefit lines read it:

```
surr_value_pp(t)       = max( 0, gross(t) − acq_open_bal_pp(t) − setoff_pp(t) )        Rückkaufswert, surrender
benefit_death_pp(t)    = max( 0, benefit_full_pp(t) − setoff_pp(t) )                   death, from policy year 4
benefit_maturity_pp(t) = max( 0, gross_maturity(t) − setoff_pp(t) − pause_deficit_end() )   Ablauf
```

The suicide share of the first three years takes `surr_value_pp(t)`, so it is net of the loan too. The loan is
therefore paid out of the benefit, and no cash flow of its own is booked for the repayment: the claims column
is smaller by the loan, and `loan_cf` holds the interest only.

**A loan above the benefit.** The deduction is floored at zero, as the arrears are. A loan larger than the benefit
at the exit is not paid out by the insurer, and the remainder is not recovered (**[std]**: no source states the rule,
and no maximum loan is set). The reserves, `res_guar_pp` and the § 169 value are not net of the loan: they are the
legs of the payable value, not the payable value itself (as for the arrears). The checks: `check_surr_nonneg` and
`check_surr_floor` read `surr_value_pp`, which stays floored at zero; `check_res_roll_fwd` reads the reserves, which
are unchanged; `check_net_cf` reconciles the statement with `loan_cf`. Neutral points carry 0, so the baseline is
unchanged. Untested: there is no shell.

### The premium deposit (*Beitragsdepot*)

Decision of 2026-11-26 [std], footnote 52 of `product-spec.md`. The model point carries the premium deposit per policy at
the valuation date, `prem_deposit_pp_init` (euros), a column of the model point, neutral (0.0) on every shipped point and
1500.0 on point 20. The deposit earns interest at `deposit_rate` a year, the item `deposit_rate` = 0.0100 of
`param_tariff_type.csv`, compounded monthly as the deferred stock is (`deposit_rate_mth()` = `(1 + deposit_rate)^(1/12)`).
Its cells are `prem_deposit_pp_init()`, `deposit_rate()`, `deposit_rate_mth()`, `deposit_bal_pp(t)`, `deposit_draw_pp(t)`
and `premiums(t)`.

**Draw.** While the deposit reaches, each premium instalment collected in a month is paid out of it, not received in cash:

```
pre(t)            = deposit_bal_pp(t − 1) × deposit_rate_mth()     accrued balance before the draw; from t_start()
deposit_draw_pp(t) = min( pre(t), prem_inst_pp(t) )                 drawn for the instalment; 0 before t_start()
deposit_bal_pp(t)  = pre(t) − deposit_draw_pp(t)                    standing at the end of t; prem_deposit_pp_init before t_start()
premiums(t)        = ( prem_inst_pp(t) + deferral_repay_pp(t) − deposit_draw_pp(t) ) × pols_if(t)
```

The instalment is the one the contract is due to pay in that month, so the deposit covers the premium and not the
deferred repayment, and an instalment is drawn only in a month the premium flows (`prem_inst_pp` is zero otherwise, in
arrears, deferral, pause and after the paid-up election). Where the deposit runs short the instalment is only partly covered:
the rest is collected in cash, the same month (**[std]**: the source states no rule for a deposit that runs short). The draw is an allocation, not an income: `premiums` falls by it, and the commission,
which reads `prem_charged_inst_pp`, is unchanged, as the policyholder is still charged the instalment.

**Interest, not paid in cash.** The interest is credited to the deposit balance each month and is not an income column
of its own. It is paid out at the exit with the remainder, so its cash effect falls at the exit and not as it accrues.

**Payment with the benefit.** At an exit in month `t` the remainder standing at the end of that month, `deposit_bal_pp(t)`,
is paid with the benefit, and the set-off of footnote 44, 47 and 51 applies to the total, floored at zero:

```
benefit_death_pp(t)    = max( 0, benefit_full_pp(t) + deposit_bal_pp(t) − setoff_pp(t) )            death, from policy year 4
                         (in years 1 to 3, the suicide share takes surr_value_pp(t), which holds the deposit)
surr_value_pp(t)       = max( 0, gate(t) × [res_guar_leg_pp(t) + av_sur_close_pp(t) + term_surr_share × term_bonus_paid_pp(t)]
                                  + deposit_bal_pp(t) − acq_open_bal_pp(t) − setoff_pp(t) )          Rückkaufswert
benefit_maturity_pp(t) = max( 0, gross(t) + deposit_bal_pp(t) − setoff_pp(t) − pause_deficit_end() )  Ablauf
```

The deposit stands outside the surrender gate of generations 1942, 1967 and 1987 and outside the *Stornoabzug*: the gate
and the *Stornoabzug* act on the guaranteed leg only, and the balance is the policyholder's own, so a surrender before the gate
opens pays the deposit less the set-off (**[std]**, the source states no rule for a deposit on a gated surrender).

**Statement and checks.** `net_cf` takes the premium net of the draw, and the remainder paid at an exit is in the claims
columns, so `check_net_cf` reconciles through `net_cf_income_columns()` unchanged. No check cell reads the deposit, and
none is changed. The reserves are not touched: the deposit is not a premium credit of the first-order basis, and the
reserve recursion, the § 169 value and the surplus ledgers do not read it. Neutral points carry 0, so the baseline is
unchanged. Untested: there is no shell.

### The aufgelaufene Beitragssumme (premiums paid to date)

Decision of 2026-11-27 [std], footnote 54 of `product-spec.md`. The premiums paid per policy, the *aufgelaufene
Beitragssumme*, start at the model point's column `prem_cum_pp_init` (euros, neutral 0.0 on every shipped point) and
are carried forward through the frame. Its cells are `prem_settled_pp(t)` and `prem_cum_pp(t)`.

```
prem_settled_pp(t) = prem_inst_pp(t) + deferral_repay_pp(t)      premium settled in month t, per policy
prem_cum_pp(t)     = prem_cum_pp_init                            t < t_start()
                   = prem_cum_pp(t − 1) + prem_settled_pp(t)     from t_start()
```

**What counts.** The instalment `prem_inst_pp(t)` counts whole, whether it is collected in cash or drawn from the premium
deposit (`deposit_draw_pp(t)`): a draw settles a premium that falls due in that month. Hence the deposit's own balance is
counted as it is drawn, and not at the valuation date, so `prem_cum_pp_init` should carry only the premiums already settled
to that date and not the undrawn deposit (**[std]**). The deferred repayment `deferral_repay_pp(t)` counts, since it is paid
*zusätzlich zum Beitrag*. Not counted: an instalment owed in arrears (`prem_owed_inst_pp`), an instalment deferred
(`deferral_inst_pp`), and the part of an instalment a pause or a paid-up election does not charge, since `prem_inst_pp`
is zero there. The *Beitragsverrechnung* offset is a policyholder rebate and is not a payment, so `prem_inst_pp`, net of it,
is what counts. The loading φ and the makler surcharge are in `prem_inst_pp`, so they count as paid, as the core's
premium base after φ does.

**Per policy.** The cumulative sum is a per-policy amount and is **not** weighted by `pols_if(t)`, as a *Beitragsrückgewähr*
base is not either. Nothing is set off against it: no benefit, surrender or set-off reads it, and it is a state
published beside the frame, not a cash flow. It is therefore non-decreasing in `t`, and at the end of the frame it equals
`prem_cum_pp_init` plus the sum of `prem_settled_pp(t)` over the frame.

**Statement and checks.** The cells are not in `result_cf()` and no check cell reads them; none is changed. Neutral points
carry `prem_cum_pp_init` = 0 and nothing else moves, so the baseline is unchanged. Untested: there is no shell.

### Zahlungsverzug (premium default within the frame)

Decision of 2026-11-26 [std], footnote 45 of `product-spec.md`. A contract whose `prem_status` is `arrears`
(`is_prem_arrears`) pays no premium while it is in arrears. The months of arrears run from the valuation month
`duration_m_init()` for `arrears_m_to_paid_up()` months (`param_tariff_type.csv`, 2; 3 for a model point of layer
`direct`, item `arrears_m_to_paid_up_direct`, decision of 2026-11-27), and from month
`duration_m_init() + arrears_m_to_paid_up()` the state is `paid_up` (`prem_status_mth`, overridden in `Projection`
for this one state; every other state reads as the core does).

- **No premium flows.** `prem_flows(t)` is false in the arrears months, and `prem_inst_pp(t)` and
  `prem_charged_inst_pp(t)` are gated on the month's state as well as on `prem_due(t)`, so a valuation in the middle
  of a policy year, where the year's state at its first month is `paying`, does not collect in the arrears months.
  `prem_pp(k)` is unchanged: zero in the year whose first month is in arrears.
- **Accrual.** The instalment `prem_annual_charge_pp(duration(t)) / instalments()` that `prem_due(t)` makes due in an
  arrears month is owed and not collected: `prem_owed_inst_pp(t)`, before the *Beitragsverrechnung* offset, which is a
  rebate on a premium actually paid and is not owed here. `arrears_accrued_pp(t)` is the running total from
  `t_start()`.
- **Set-off.** `arrears_bal_pp(t) = arrears_pp_init() + arrears_accrued_pp(t)` is set off at the exit in month `t`:
  `surr_value_pp(t)`, `benefit_death_pp(t)` and `benefit_maturity_pp(t)` (at the last month, the whole). An exit in
  an arrears month pays what had accrued by then. Each contract exits once and so pays the arrears once.
- **The paid-up sum.** The annual layer reads the state at the first month of each policy year. A contract in arrears
  therefore becomes `is_paid_up(k)` from `k = arrears_paid_up_year() = ceil((duration_m_init() + n) / 12)`, with `n = arrears_m_to_paid_up()` (2, or 3 for layer `direct`), and
  `bfz_year()` takes that label where `pup_m` is 0. The paid-up sum is then the existing election machinery:
  `bfz_si_pp() = res_guar_pp(e) / pu_single_prem(e + 1)` with `e = bfz_year() - 1`, the § 169 value at the end of the
  policy year the two months fall in, bought at the paid-up price. `pu_share`, `sum_insured_pp`, `res_pp`,
  `bfz_uplift_pp` and `bfz_fails` (a sum below `bfz_min_sum` makes the election a surrender in that year's last month)
  apply as they do to a *Beitragsfreistellung*. With a valuation at a policy-year start, `arrears_paid_up_year()` is 1
  and the paid-up sum is the § 169 value of the end of year 1.
  The `paid_up_at_valuation` route is not used: the contract is not paid up at the valuation date.
- **Known approximation.** In the year of the change the monthly state is `paid_up` from month 2, but the annual
  reserve still stands on the premium-paying construction for that year (`pu_share` is 0 until the first paid-up
  year), so the reserve credits the Zillmer premium of a year whose premium is not collected. The reserve identity
  `check_res_roll_fwd` is unaffected, since it is a policy-year identity on the reserves alone; the shortfall is in the
  cash flow only, through the lost instalments, which the set-off recovers at the exit. This is a **[std]** choice
  of the annual grid, not a finding.

No check cell is changed. `check_surr_floor` and `check_surr_nonneg` read `surr_value_pp`, which the floor keeps
non-negative; `check_res_roll_fwd`, `check_pols_roll_fwd` and `check_decrement_closure` do not read the premium
flows. Nothing was executed, because there is no shell.

### The reinstatement (*Wiederinkraftsetzung*)

Decision of 2026-11-26 [std], footnote 46 of `product-spec.md`. A *beitragsfreie* contract pays premium again from
the policy month `reinstate_m` (`param_tariff_type.csv` is not involved; the column is the model point's, counted
from 1 like `pup_m`) and is insured again for the original sum insured. Point 21 carries 133 on a contract with no
election, which is paying in the frame and is inert here; no shipped point reinstates.

- **Timing.** `reinstate_year()` is the 0-based policy year `kr = ceil((reinstate_m - 1) / 12)`, the first anniversary
  at or after the month, so the contract is premium-paying from `12 kr` and never before `reinstate_m - 1`.
  `prem_status_mth(t)` is `paying` from month `12 kr` on, and `reinstated(k)` is true for `k >= kr`.
- **Where it applies.** Only where it does something: `kr` lies in the frame (`kr >= duration_init()`), before the
  end of the *Beitragszahlungsdauer* (`kr < prem_term()`), after the paid-up start of an election (`kr > bfz_year()`
  where `bfz_year() > 0`), and the contract is paid up in year `kr` by its **raw** state (`prem_status_raw`, the state
  without any reinstatement); without an election the contract must also hold the paid-up sum it states,
  `paid_up_at_valuation()` (`paid_up_si_init` above 0), since `R0(p)` below is the reserve of that sum and a contract
  paid up by its state without a paid-up sum carries none (2026-11-27; a point of a larger table with `reinstate_m`
  and no paid-up sum broke `check_res_roll_fwd` in the reinstatement year). The test reads the state, the election
  year and the column `paid_up_si_init`, never a reserve or a computed paid-up sum, so it cannot recurse through
  `bfz_si_pp`. A reinstatement in the election year itself is no reinstatement.
- **Sum insured.** `pu_share(k)` is 0 for `reinstated(k)`, so `sum_insured_pp(k)` is `sum_assured()` again, and
  every death, maturity and surrender cell that reads `sum_insured_pp` or `pu_share` follows. `is_paid_up(k)` is false
  there, so the *beitragsfreie* administration (`expenses_paid_up_pp`) stops and the premium-based costs resume.
- **The new premium, from the reserve.** The reserve the contract holds at `kr` is the paid-up reserve
  `R0(p) = bfz_si_pp() x pu_single_prem(kr, p)`. The reinstated net premium on purpose `p`
  is `reinst_prem_net_pp(p) = (pv_benefit_fut(kr, p) - R0(p)) / ann_due_prem_fut(kr, p)`, so the reinstated reserve
  `res_net_pp(k, p) = pv_benefit_fut(k, p) - reinst_prem_net_pp(p) * ann_due_prem_fut(k, p)` equals `R0(p)` exactly at
  `kr`, for every purpose. The reserve is continuous by construction, and the paid-up reserve before it is unchanged.
- **Reserves without acquisition cost.** On a reinstated year `res_zill_pp` and `res_min_pp` return `res_net_pp`:
  no *Zillmerung* and no § 169 spreading of a new acquisition cost, since none is charged. The reserve credit of the
  roll-forward, `prem_credit_pp(k)`, is `reinst_prem_net_pp("res")` (in `res_pp_at` `AFT_PREM` and in `res_prem_pp(t)`),
  the Zillmer premium `prem_zill_pp()` otherwise. `res_guar_pp(k)` reads the reinstated constructions from `kr` on, so the
  surrender value of a reinstated contract is the net reserve floored at zero; the value of the year before `kr` stays the
  paid-up one, because `res_pp(kr, "surr")` is then the reinstated net reserve at `R0`.
- **Cash premium.** `prem_level_pp(k)` is `reinst_prem_gross_pp()` in a reinstated year: the reinstated net premium on the
  premium basis, `reinst_prem_net_pp("prem")`, times the loading factor of the original premium,
  `prem_gross_level_pp() / prem_net_level_pp("prem")`, floored at zero (1 where the net premium is not positive). It
  replaces `prem_gross_level_pp()` in `prem_annual_charge_pp` and in the risk surplus base (`surplus_risk_base_pp`). The
  makler surcharge is not charged in a reinstated year, since the reinstated premium is struck on the reserve alone; the
  *Risikozuschlag* premium `rating_prem_pp` is unchanged. The collection loading, the commission and the renewal
  commission follow `prem_pp` and so apply to the reinstated premium. The premium is not re-equivalenced against the
  acquisition cost, which is not charged again: this is the loading-factor reading of the original premium, **[std]**.
- **Checks.** `check_res_roll_fwd` closes in every year: the reserve at `kr` is `R0`, which the paid-up roll-forward
  of year `kr - 1` gives, and the reinstated years roll on the reinstated premium credit by the same Fackler identity
  as the premium-paying years. `check_surr_floor` is unaffected, since its premium-paying comparisons are made only where
  `pu_share` is 0 and `res_guar_pp` is the maximum of the constructions it compares. `check_equivalence` reads
  `prem_equiv_gross_pp` only, the original premium, and is unchanged. No check cell is changed. Nothing was executed,
  because there is no shell.

### The top-up that buys out premium (`topup_effect` `prem_buyout`)

Decision of 2026-11-27 [std], footnote 60 of `product-spec.md`. The model point's *Zuzahlung* is `topup_amount` per policy in
the month `topup_m` (policy month from 1, the core's `topup_m()`), and `topup_effect` says what it changes. Only `prem_buyout` is
built: the top-up reduces the premium from its policy year on, and the sum insured and the term stay. Every other value is the
core's list and is **not** paid by this product, as before; points 21 and 24 carry `fund`, and their top-up is not paid here.

- **Timing.** `topup_buyout_year()` is the 0-based policy year `k_B = (topup_m - 1) / 12`. `topup_m - 1` must be a multiple of
  12, since the reserve is struck at the start of a policy year (`ValueError` otherwise, as for `manual_adj_pp_init`). The top-up
  is paid at the start of `k_B` (`topup_pp(t)`, `event_falls(topup_m(), t)`), which is the close of year `k_B - 1`.
- **Guards.** `ValueError` where the top-up falls after the premium term (`k_B >= prem_term()`), where the contract carries a
  *Beitragsfreistellung* election (`bfz_year() > 0`), a reinstatement (`reinstate_m() > 0`), a paid-up start
  (`paid_up_at_valuation()`) or a premium pause (`pause_m_left() > 0`). A top-up before the valuation date is **not** an error:
  `event_acts` is false for it, the past state is the model point's, and nothing is changed. A top-up of 0 is no top-up.
- **Premium reduction.** For `k >= k_B` the gross premium is `prem_gross_level_pp() - buyout_prem_cut_pp()` in `prem_level_pp(k)`,
  so `prem_pp`, the instalments, the collection loading, the makler surcharge, the risk surplus base and the premium-based costs
  all follow it. The cut is

      Δ_B = topup_amount / ä_{k_B}(prem)           ä = ann_due_prem_pause, first-order premium basis

  and it is `ValueError` where `Δ_B` exceeds the premium. The *Beitragssumme* of the equivalence (`beitragssumme_prem()`), the
  *Zillmerung* and the acquisition cost stay those of the contract as issued, so `check_equivalence` is unchanged.
- **Reserve.** The reserve premium is reduced on the basis `res` by `Δ_R = topup_amount / ä_{k_B}(res)`
  (`buyout_res_cut_pp`), and `res_net_pp(k, p)` adds `Δ_R(p) · ä_k(p)` from `k_B` on, for the purposes `res` and `surr` only
  (`buyout_res_pp`); the premium basis is pricing and stays untouched. The prospective reserve then jumps by exactly the top-up
  at `k_B`, `Δ_R · ä_{k_B} = topup_amount`, and it satisfies the Fackler recursion
  `D(k+1) = (D(k) − Δ_R)(1 + i)/(1 − q)` with `D(k_B) = topup_amount`, so `D(k) = Δ_R · ä_k`. The Zillmer part is unchanged.
  `prem_credit_pp(k)` is the Zillmer premium less `Δ_R` from `k_B` on, the credit that `check_res_roll_fwd` reads through
  `res_pp_at`.
- **Closing reserve.** The top-up is in the closing reserve of year `k_B - 1`: `res_pp_at(k, "AFT_INT")` adds `topup_amount`
  at `k = k_B - 1` (`buyout_close_pp`), since `res_pp(k_B)` already holds it. So `check_res_roll_fwd_resid(k)` closes at the
  junction, and the surplus base of year `k_B - 1` (`surplus_base_pp`) includes the top-up, paid at the allocation date (**[std]**).
- **Month grid.** `res_prem_pp(t)` does not carry the top-up. The flows from its month on already stand on the reduced premium
  (`prem_credit_pp`), so their present value in that month is `res_pp(k_B, "res")`, which holds the top-up. The top-up itself is a
  flow of the month before: `res_survival_pp(t)` subtracts `topup_res_month_pp(t + 1)` (here `topup_amount`, an addition to the
  reserve at the end of the month, for the contracts that stay in force), so `res_tariff_pp` follows `res_pp(k, "res")` in every
  policy year and an agreed top-up does not change the reserve before it. A top-up in the valuation month has no month before and
  no flow; the reserve of that month already stands after it (decision of the owner, 2026-12-08, as for the withdrawal).
- **Cash.** `premiums(t)` adds `topup_pp(t)` to the instalment, the repayment of the deferred premiums and minus the deposit
  draw, times `pols_prem(t)`; `prem_settled_pp(t)` adds it, so the top-up counts in the *aufgelaufene Beitragssumme*
  (`prem_cum_pp`). It is not in `prem_inst_pp(t)`, since the premium deposit reads that. `comm_renew` reads
  `prem_charged_inst_pp`, so no renewal commission is due on the top-up. `check_net_cf` reads the `premiums` column and closes
  with it.
- **Shipped points.** None carries `prem_buyout`, the model point table is not changed, and no check cell is changed. The
  reasoning of the reserve and the closing reserve is the reading of the linear identity of `check_res_roll_fwd`; nothing was
  executed, because there is no shell.

### The top-up that raises the benefit (`topup_effect` `benefit`)

Decision of 2026-11-27 [std], footnote 121 of `product-spec.md`. The same *Zuzahlung* columns (`topup_m`, `topup_amount`), with
`topup_effect` `benefit`: the top-up buys an additional sum insured instead of a premium reduction. The neutral value of
`topup_effect` is `term`, so the rule is inert there; it acts only where `topup_m` > 0, `topup_amount` > 0 and the effect is `benefit`.

- **Timing and guards.** `topup_benefit_year()` is the 0-based policy year `k_T = (topup_m - 1) / 12`; `topup_m - 1` must be a
  multiple of 12 (`ValueError`), `k_T` must lie inside the policy term (`ValueError`), and the contract must carry no
  *Beitragsfreistellung* election (`bfz_year() > 0`) and no reinstatement (`reinstate_m() > 0`), both `ValueError`. A top-up before
  the valuation date (`event_acts` false) is no top-up.
- **The sum.** `topup_benefit_sum_pp()` is the additional sum `S` per policy, struck by the equivalence principle on the first-order
  basis `prem` at the age reached, over the remaining term:

      topup_amount (1 - c) = S (unit_pv(k_T) + gamma term_ann(k_T))

  with `c` = `topup_cost_rate()` = `tier_cost_share() * acq_single_prem_rate` (3 %, the single premium's cost as `alpha_rate` loads it;
  0 on a net tariff), `unit_pv` = `dyn_sum_unit_pv`, `gamma` = `load_admin_sum_eff("prem")`, `term_ann` = `dyn_term_ann_fut`. `ValueError`
  where the denominator is 0. No beta, no running cost and no makler surcharge, as for a single premium.
- **Sum insured.** `topup_sum_pp(k)` is `S` for `k >= k_T`, and `sum_insured_pp(k)` adds it in the non-paid-up branch. So the death
  benefit (`benefit_full_pp`, `res_death_pp`), the maturity (`maturity_total_pp`), the surrender and the *Dauerabkürzung* cells, the
  reinsurance (`reins_sum_pp`) and the risk surplus (`risk_result_pp`, through `topup_sum_pp(k) * death_ratio()`) read it.
  The riders do not follow it: `rider_sum_factor` reads the dynamic only, as the top-up is not a dynamic increase.
- **Reserve.** `topup_res_pp(k, p)` = `S * dyn_sum_unit_pv(k, p)` for `p` in `res` and `surr` and `k >= k_T`, added to `res_net_pp`.
  Its value at `k_T` is the prospective reserve of the sum, which is less than the cash by the cost and the administration loading.
  `topup_close_pp(k)` adds `topup_res_pp(k_T, "res")` to the closing reserve of year `k_T - 1` in `res_pp_at(k, "AFT_INT")`, as
  `buyout_close_pp` does for `prem_buyout`, so `check_res_roll_fwd` closes at the junction: the sum's reserve is the Fackler recursion
  of its own death and survival terms, the same identity the dynamic's sums satisfy.
- **Month grid.** `res_prem_pp(t)` does not carry the top-up. The flows from its month on already stand on the additional sum
  (`sum_insured_pp`, read by `res_death_pp` and `res_survival_pp`), so their present value in that month is `res_pp(k_T, "res")`.
  The reserve of the sum, `topup_res_month_pp(t)` (`topup_res_pp(k_T, "res")` in the top-up's month), is a flow of the month before:
  `res_survival_pp(t)` subtracts `topup_res_month_pp(t + 1)`, so `res_tariff_pp` follows `res_pp(k, "res")` in every policy year and an
  agreed top-up does not change the reserve before it. In the valuation month there is no flow (decision of the owner, 2026-12-08).
- **Cash.** `topup_pp(t)` is `topup_amount` in the month `event_falls(topup_m(), t)` for either effect, so `premiums(t)` and
  `prem_settled_pp(t)` collect it and it counts in the *aufgelaufene Beitragssumme*; it is not in `prem_inst_pp`, and
  `comm_renew` does not see it, so no renewal commission is due. No commission of the channel is struck on the top-up.
- **Expense.** `expenses_pp(t)` adds `topup_cost_rate() * topup_amount()` in the top-up's month, the one-off cost of the single premium.
- **Fees.** `fee_topup_pp` already charges the fee in `topup_m` whatever the effect, so nothing changes there.
- **Check cells.** None is changed. `check_net_cf` reads the `premiums` and `expenses` columns, which carry the top-up's cash and cost;
  `check_res_roll_fwd` and `check_surplus_roll_fwd` read the closing reserve and the surplus base, which carry the top-up as for
  `prem_buyout`. Nothing was executed, because there is no shell.
- **Shipped points.** None carries `benefit` with a top-up (points 21 and 24 carry `fund`), the model point table is not changed.

### The top-up that shortens the term (`topup_effect` `term`)

Decision of 2026-11-27 [std], footnote 122 of `product-spec.md`. The same *Zuzahlung* columns (`topup_m`, `topup_amount`), with
`topup_effect` `term`: the top-up raises the *Deckungskapital* by its amount, and the *Ablauf* and the end of the premium term move
forward by whole years. The sum insured and the premium stay. The neutral values (`topup_m` 0, `topup_amount` 0) are inert, and the
rule acts only where `topup_m` > 0, `topup_amount` > 0 and the effect is `term`.

- **Timing and guards.** `topup_term_year()` is the 0-based policy year `k_T = (topup_m - 1) / 12`. `topup_m - 1` must be a multiple
  of 12 (`ValueError`). `k_T` must lie inside the policy term and before the end of the premium term (`ValueError` both, read on the
  issued terms `policy_term_m_issued()` and `prem_term_m_issued()`). `topup_term_check()` is `ValueError` where the contract carries a
  *Beitragsfreistellung* election (`bfz_year() > 0`), a reinstatement (`reinstate_m() > 0`), a paid-up start (`paid_up_at_valuation()`)
  or a premium pause (`pause_m_left() > 0`); it is read where the top-up is paid, not in the term, since `bfz_year()` reads the term.
  Otherwise it returns `True`, so that the cell has a value where `topup_pp` reads it.
  A top-up before the valuation date is no top-up (`event_acts` false).
- **The shortening.** `topup_term_cut_m()` is `12 N` months, with `N` the full annual premiums the amount holds, rounded down,

      N = min( topup_amount // P,  n_pol - (k_T + 1),  n_prem - (k_T + 1) ),  floored at 0

  where `P` = `prem_stated_pp()`, the *Bruttobeitrag* the point states, and `n_pol`, `n_prem` the whole years of
  `policy_term_m_issued()` and `prem_term_m_issued()`. The cap keeps both ends at least one year after the month of the top-up.
  `ValueError` where the top-up is set and `P` is 0: a derived premium is struck by `prem_equiv_gross_pp()` on `prem_term()`, which
  would move with the cut and make the count circular, so the count reads only the stated premium (no shipped point states one).
- **Frame.** `policy_term_m()` is `policy_term_m_issued() + pause_term_ext_m() - topup_term_cut_m()`, and `prem_term_m()` is
  `prem_term_m_issued() + pause_term_ext_m() - topup_term_cut_m()`. The frame `proj_len()` runs to the shortened *Ablauf*, as it does
  for a term pause. The `_issued` cells read the model point (and the tariff `sterbegeld`), never the shortened terms, so the count
  has no cycle.
- **Premium.** The premium is unchanged: `prem_gross_level_pp()` returns the stated premium and does not call the equivalence, and
  `prem_due` stops the premium at the shortened `prem_term()`. The gross premium does not change; the first-order net premium
  and the Zillmer premium are struck on the shortened premium term, as they are for a term pause.
- **Sum insured.** Unchanged; `topup_sum_pp` is zero, since only `benefit` adds a sum.
- **Reserve.** `topup_term_res_pp(k, p)` = `topup_amount` at `k = k_T` and then `topup_amount * prod_{j=k_T}^{k-1} (1 + i_j) / (1 - q_j)`,
  on the purpose `res` and `surr` (`int_rate_yr`, `tariff_q_year`), added to `res_net_pp`. This is a fund per surviving policy that earns
  the *Rechnungszins* and is not paid on death, since the sum stays. It satisfies the Fackler recursion of the closing reserve and
  jumps by the top-up at `k_T`.
- **Closing reserve.** `topup_close_pp(k)` adds `topup_amount` at `k = k_T - 1`, so `res_pp_at(k, "AFT_INT")` closes at the junction,
  and `res_pp(k_T)` already holds it. `check_res_roll_fwd` closes as for `prem_buyout` and `benefit`.
- **Month grid.** `topup_res_month_pp(t)` is, for `term`, `topup_pp(t)`, the full amount in the top-up's month. The rule of the
  other two effects (`res_prem_pp` does not carry it, `res_survival_pp(t - 1)` does) acts on it by the same cell, and the run of a
  `term` top-up is computed. The core reserve `res_tariff_pp` and `res_pp` do not agree in any year on such a point, because the fund
  `topup_term_res_pp` is in no flow of the reserve; that agreement is open (F-klv-6) and not changed here.
- **Cash.** `topup_pp(t)` is `topup_amount` in the month `event_falls(topup_m(), t)`, collected with the premium and counted in the
  *aufgelaufene Beitragssumme*; no renewal commission, no acquisition cost on it.
- **Shipped points.** None carries a top-up with `topup_amount` above 0, the model point table is not changed, and no check cell is
  changed. The effect is computed (a point with a stated premium and a top-up runs); the agreement of the core reserve stays open.

### The Entnahme (`wd_m`, `wd_amount`)

Decision of 2026-11-27 [std], footnote 123 of `product-spec.md`. A partial withdrawal from the *Deckungskapital*. The neutral values
(`wd_m` 0, `wd_amount` 0) are inert, and the rule acts only where `wd_m` > 0 and `wd_amount` > 0.

- **Timing and guards.** `wd_year()` is the 0-based policy year `k_W = (wd_m - 1) / 12`. `wd_m - 1` must be a multiple of 12
  (`ValueError`), `k_W` must lie inside the policy term (`ValueError`), and the contract must carry no *Beitragsfreistellung*
  election (`bfz_year() > 0`) and no reinstatement (`reinstate_m() > 0`), both `ValueError`. A withdrawal before the valuation date
  (`event_acts` false) is no withdrawal. The payment falls at the start of year `k_W`, as the top-ups of footnotes 121 and 122 do.
- **The share.** `wd_share()` is `f = 1 - wd_amount() / V`, with `V` = `res_base_pp(k_W, "res")`, the *Deckungskapital* per policy at
  the start of `k_W` before the payment (the *gezillmerte* reserve with the manual correction, without any share of this rule). The
  payment is **omitted** (`f` = 1, no cash, no change) where `V` is not above 0 or not above `wd_amount()`, and where
  `f × SI < wd_min_sum`, with `SI` = `sum_insured_base_pp(k_W)` the sum before the payment and `wd_min_sum` = 2 500 EUR (a row of
  `param_tariff_type.csv`, separate from `bfz_min_sum`). `ValueError` where the contract is paid-up at `k_W` (`pu_share` above 0).
  `V` and `SI` are read before the factor, so the share has no cycle.
- **Factor.** `wd_factor(k)` is `f` for `k >= k_W` and 1 before. It multiplies:
  - the sum insured: `sum_insured_pp(k)` = `wd_factor(k)` × `sum_insured_base_pp(k)`; the death, maturity, surrender, reinsurance and
    risk-surplus cells read it, as they read the sum;
  - the premium: `prem_annual_charge_pp(k)` carries `wd_factor(k)` next to `1 − pu_share(k)`, so the *Zahlbeitrag*, the instalments
    and the commission read the reduced premium;
  - the reserve: `res_pp(k, p)` = `wd_factor(k)` × `res_base_pp(k, p)`, for both `res` and `surr`; the § 169 value and the surrender
    floor follow it.
  The reserve is linear in the sum and the premium, so the reduced contract keeps the Fackler form: the premium credit
  `prem_credit_pp(k)` in `res_pp_at(k, "AFT_PREM")` and in `res_prem_pp(t)` carries `wd_factor(k)` too.
- **Closing reserve.** The payment lowers the reserve of the start of `k_W` from `V` to `V − wd_amount()`, which is `f × V` by
  construction. `wd_close_pp(k)` is `wd_amount()` at `k = k_W − 1`; `res_pp_at(k, "AFT_INT")` subtracts it after the Fackler closing,
  as `topup_close_pp` adds a top-up, so the closing value of year `k_W − 1` is the reserve after the payment and `check_res_roll_fwd`
  closes at the junction. The surplus base reads `AFT_INT` and so follows the post-payment closing, as it does for a part payment.
- **Month grid.** `res_prem_pp(t)` does not carry the withdrawal. The flows from the payment month on already stand on
  `wd_factor(k)` (the reserve premium, `sum_insured_pp` in `res_death_pp` and `res_survival_pp`), so their present value in the month
  of the payment is `res_pp(k_W, "res")`, the reserve after it. The payment leaves the reserve at the end of the month before:
  `res_survival_pp(t)` adds `wd_pp(t + 1)`, a flow for the contracts that stay in force. The reserve of every earlier policy year
  then follows `res_pp(k, "res")`, and an agreed withdrawal changes nothing before its month (decision of the owner, 2026-12-08).
  A withdrawal in the valuation month has no month before and no flow; the reserve of that month stands after it.
- **Cash.** `wd_pp(t)` is `wd_amount()` in the month `event_falls(wd_m(), t)` where the payment is made (`wd_paid()`), and
  `claims_partial(t)` adds `wd_pp(t) × pols_if(t)`, the contracts in force at the start of the month, as the *Barauszahlung* does. It
  is a partial payout of the contract, so `net_cf` and `check_net_cf` carry it through `claims_partial`. No expense, no fee and no
  commission is struck on it, since footnote 123 states none.
- **Not followed.** The riders' amounts do not follow the withdrawal (`rider_sum_factor` reads the dynamic only, as for a top-up).
  The premium equivalence (`check_equivalence_resid`) reads the tariff at inception and
  is not changed, since the factor is 1 before `k_W`. The check cells are not changed.
- **Shipped points.** None carries a withdrawal, the model point table is not changed. Nothing was executed, because there is no shell.

### The cap on the guaranteed insurability increases (*Grenze der Nachversicherung*)

Decision of 2026-11-27 [std], task Grenze der Nachversicherung, footnote 61 of `product-spec.md`. All guaranteed insurability
increases of a contract together reach at most the original sum insured. The increases already taken are the model point's column
`nv_sum_used_init` (per policy, read by `Projection.nv_sum_used_init()`); the original sum insured is `sum_assured()`, the sum at
issue. No item of `param_tariff_type.csv` states the limit: it is the whole of the original sum, 100 %.

```
nv_sum_cap()      = max(0, sum_assured() − nv_sum_used_init())
nv_sum_run()      = max(0, min(nv_sum, nv_sum_cap()))          the part of the requested increase granted
nv_sum_excess()   = nv_sum − nv_sum_run()                       the part beyond the cap, not granted
```

- **Split.** `check_nv_sum_cap()` asserts the split: the part granted and the part refused add up to `nv_sum`, neither is
  negative, and `nv_sum_used_init()` plus the part granted stays within `sum_assured()` (to `roll_fwd_tol()` times
  `max(sum_assured(), 1)`). A used sum above the sum insured makes the check false, which flags a data error rather than
  granting anything.
- **The increase reads the granted part.** The increase of section "The guaranteed insurability increase (*Nachversicherung*)"
  adds `nv_sum_run()`, not `nv_sum`, so the cap binds the sum that is actually granted. The excess is not added anywhere.
- **Shipped points.** `nv_sum_used_init` and `nv_sum` are `0.0` on the shipped points, so `nv_sum_cap()` is `sum_assured()`,
  `nv_sum_run()` is 0 and the check holds on every point. The model point table is not changed; `tests/helpers.py` does not
  list the two columns in `CARRIED_COLUMNS`, which is open and outside this task.

### The guaranteed insurability increase (*Nachversicherung*)

Decision of 2026-11-27 [std], task Nachversicherung, footnote 124 of `product-spec.md`. In the policy month `nv_m` of the model
point (counted from 1, 0 for never) the sum insured rises by the granted part `nv_sum_run()`, without a *Risikozuschlag* of the
increase itself, and the premium rises by the premium that buys it on the contract's bases.

```
nv_year()        = k_N = (nv_m - 1) / 12   if nv_m > 0, nv_sum_run() > 0 and the increase is set and not past (event_acts)
                 = -1                      otherwise, and also where age(nv_m - 1) > nv_end_age
nv_sum_add_pp()  = nv_sum_run()            from k_N on
nv_prem_add_pp() = nv_sum_add_pp() · dyn_sum_unit_pv(k_N, prem) + gamma · dyn_term_ann_fut(k_N, prem)
                   ----------------------------------------------------------------------------------
                   (1 - beta - delta) · ann_due_prem_fut(k_N, prem)
nv_res_prem_pp(p)= nv_sum_add_pp() · dyn_sum_unit_pv(k_N, p) / ann_due_prem_fut(k_N, p)
nv_res_pp(k, p)  = nv_sum_add_pp() · dyn_sum_unit_pv(k, p) - nv_res_prem_pp(p) · ann_due_prem_fut(k, p)     for k >= k_N, p in {res, surr}
```

- **Timing.** The increase falls at the start of policy year k_N, the month `nv_m`, so `nv_m` - 1 must be a multiple of 12
  (`ValueError` otherwise, as for the other top-ups). It must lie inside the policy term and before the end of the premium term.
  Where it is set, the contract must be premium-paying as issued (`ValueError` otherwise): no *Beitragsfreistellung* election, no
  reinstatement, no paid-up state at the valuation, no premium pause, no `prem_buyout` top-up and a premium pattern `level`.
- **Age gate.** The attained age in month `nv_m` - 1 is `age(nv_m - 1)` (`issue_age()` plus the policy years run). No increase is
  granted where it is above `nv_end_age`. The rule is read as stated, literally: with `nv_end_age` 0, the neutral value, any
  set increase is above it and is not granted. Where `nv_end_age` is not stated, the increase therefore does not act.
- **Premium.** The premium is struck on the `prem` basis of the contract, as the premium of an increase of the sum under the
  dynamic (`dyn_prem_add_pp`, benefit form), so the contract's own rating and its age shift enter the `prem` basis as they enter
  the premium of issue. No additional *Risikozuschlag* is added for the increase, and no acquisition cost or channel surcharge
  is struck on it. The premium `nv_prem_extra_pp(k)` is added to `prem_level_pp(k)` from k_N on, every year of the premium term.
- **Sum and reserve.** `nv_sum_pp(k)` is added to `sum_insured_base_pp(k)` (the death, maturity and surrender benefits and the
  reserves that read `sum_insured_pp`) and to the at-risk sum of `risk_result_pp`. The reserve of the increase starts at zero at
  k_N (`nv_res_pp`, added to `res_net_pp`) and its net premium `nv_credit_pp(k)` is credited every year from k_N on, in
  `prem_credit_pp`, as the additional sums of the dynamic are, so the reserves roll forward as before.
- **Not followed.** The riders do not follow the increase (`rider_sum_factor` reads the dynamic only, as for a top-up), and the
  premium equivalence `check_equivalence_resid` reads the tariff at inception and is not changed. The check cells are not changed.
- **Shipped points.** `nv_m` and `nv_sum` are 0 on every shipped point, so `nv_year()` is -1 and every figure stays as it was.
  Nothing was executed, because there is no shell.

### The premium adjustment (*Beitragsanpassung*, `prem_adj_m`, `prem_adj_factor`)

Decision of 2026-11-27 [std], task Beitragsanpassung, footnote 125 of `product-spec.md`. From the policy month `prem_adj_m` of the
model point (counted from 1, 0 for never) the *Bruttobeitrag* is multiplied by `prem_adj_factor`; the *Versicherungssumme* stays.
The neutral values (`prem_adj_m` 0, `prem_adj_factor` 1.0) are inert, and the rule acts only where `prem_adj_m` > 0 and the
adjustment is set and not past (`event_acts`). The factor is not read, and no error is raised, where no adjustment is set.

```
prem_adj_year()     = k_P = (prem_adj_m - 1) / 12   if prem_adj_m > 0 and the adjustment is set and not past (event_acts)
                    = -1                             otherwise
prem_adj_factor_k(k)= prem_adj_factor()              for k >= k_P, 1 before and where none
prem_adj_cut_pp(p)  = (1 - prem_adj_factor()) prem_net_level_pp(p)
prem_adj_res_pp(k,p)= prem_adj_cut_pp(p) ann_due_prem_pause(k, p)      for k >= k_P, p in {res, surr}
prem_adj_jump_pp()  = prem_adj_res_pp(k_P, res)                          the change of the reserve at k_P
```

- **Timing and guards.** The adjustment falls at the start of policy year `k_P`, so `prem_adj_m - 1` must be a multiple of 12
  (`ValueError` otherwise, as for the other top-ups). It must lie before the end of the premium term (`ValueError`), and the contract
  must be premium-paying as issued: no *Beitragsfreistellung* election (`bfz_year() > 0`), no reinstatement, no paid-up state at the
  valuation and no premium pause, each `ValueError`. A factor not above 0 raises `ValueError`, read only where an adjustment is set.
- **Premium.** `prem_annual_charge_pp(k)` multiplies the whole annual *Zahlbeitrag* by `prem_adj_factor_k(k)`, beside
  `1 − pu_share(k)` and `wd_factor(k)`, so the instalments, the offset and the commission read the new premium. The sum insured
  (`sum_insured_base_pp`) is not changed.
- **Reserve, prospectively.** The net reserve premium is scaled with the gross one: from `k_P` on the reserve premium is
  `prem_adj_factor()` times `prem_net_level_pp(p)`. `res_net_pp(k, p)` adds `prem_adj_res_pp(k, p)`, which is the prospective
  reserve of the lower premium less the original one. `prem_credit_pp(k)` subtracts `prem_adj_credit_cut_pp(k)` from the Zillmer
  premium, so the premium credited in `res_pp_at(k, "AFT_PREM")` and in `res_prem_pp(t)` is the new one. The Zillmer amount and the
  Zillmer premium's amortisation are unchanged. The shape follows `prem_buyout` (section "The top-up that buys out premium").
- **Closing reserve.** The reserve of `k_P` stands on the new premium, so the closing of year `k_P − 1` must carry the change:
  `prem_adj_close_pp(k)` is `prem_adj_jump_pp()` at `k = k_P − 1`, added in `res_pp_at(k, "AFT_INT")`. `check_res_roll_fwd` then
  closes at the junction, as `buyout_close_pp` does.
- **Month grid.** `res_prem_pp(t)` does not carry the jump. The reserve premium from the adjustment's month on stands on the
  new premium (`prem_credit_pp`), so the present value of the flows in that month is already the reserve after the jump. The jump
  is a flow of the month before: `res_survival_pp(t)` subtracts `prem_adj_res_month_pp(t + 1)` (a lowered premium is a credit), so
  that `res_tariff_pp` follows `res_pp(k, "res")` in every policy year (decision of the owner, 2026-12-08). An adjustment in the
  valuation month has no month before and no flow.
- **Cash position.** The change of the reserve is no payment. `prem_adj_cf(t)` is `prem_adj_res_month_pp(t)` × `pols_if(t)` in the
  adjustment's month, and it is shown as its own column `prem_adj_cf` of `result_cf()`. It is an income of `net_cf`, beside the
  premiums, in `net_cf_income_columns()` (last), and `result_cf_added_columns()` adds the column, so `check_net_cf` reconciles it
  through the frame. The sign is that of a top-up's premium income: a lower premium raises the reserve, and the position is positive.
- **Not followed.** The riders' premiums and the riders' sums do not follow the factor. The premium equivalence
  (`check_equivalence_resid`) reads the tariff at inception and is not changed; the check cells are not changed.
- **Shipped points.** `prem_adj_m` is 0 on every shipped point, so `prem_adj_year()` is −1, every factor is 1, and every figure stays
  as it was. Nothing was executed, because there is no shell.

### The call phase (*Abrufphase*)

Decision of 2026-11-27 [std], task Abrufphase, footnote 62 of `product-spec.md`. From the policy month `call_from_m` of the model
point (counted from 1, 0 for never, an agreed event read through `event_in_effect`) one fifth of the contracts still in force is
called in each policy year. The rate is the item `call_rate_pa` = 0,20 of `param_tariff_type.csv`, read by `call_rate()`.

The phase has a second start. Where the model point's `claim_status` is `call_phase`, the phase holds from the Stichtag, the
valuation date, which is the start of the frame (`t_start()`): `claim_status_mth(t)` carries the state of the valuation date over
the month grid, so the phase holds in every month of the frame. The core ends a call phase at *Rentenbeginn* (`docs/core.md`, "The
payout phase"); this product has none, and its `payout_start_mth()` is -1, so the phase holds to the end of the frame whatever
`ret_age` a point states. `call_from_m()` is the core's read cell of the column. The call then runs by the same mechanic from that date, one fifth a
year, with no change to the amount. The two starts are alternatives (`call_from_m` 0 and `claim_status` `none` is the neutral case,
which changes nothing and raises no error).

```
call_active(t)      = (claim_status_mth(t) = call_phase  or  event_in_effect(call_from_m(), t))  and  duration(t) < proj_len_y() - 1
w                   = lapse_rate_base(t)                 the table's annual surrender rate, unchanged
c                   = call_rate()                        0,20 a year
lapse_rate(t)       = 1 - (1 - w) (1 - c)                in a call-active month; the table rate otherwise
call_share(t)       = (1 - w) c / (1 - (1 - w)(1 - c))   the calls' share of the year's exits; 0 where no call is active
call_value_pp(t)    = max(0, res_guar_close_pp(t) + av_sur_close_pp(t) + term_bonus_paid_pp(t)
                             + deposit_bal_pp(t) - acq_open_bal_pp(t) - setoff_pp(t))   0 while surr_gate_open is closed
benefit_lapse_pp(t) = (1 - call_share(t)) surr_value_pp(t) + call_share(t) call_value_pp(t)
res_surr_pp(t)      = (1 - call_share(t)) res_guar_leg_pp(t) + call_share(t) res_guar_close_pp(t)
```

- **One exit, two outgoes.** The call is not a new decrement. It is part of the annual exit rate of the lapse decrement, so
  `pols_lapse(t)`, `pols_maturity(t)`, `pols_if(t)`, `claims(t, "LAPSE")` and the claim expense (120 EUR per claim) carry it without
  a change. The sequential reading of the task: a policy surrenders at `w`, and the survivors of the surrender are called at `c`,
  so the year's exits are `1 - (1 - w)(1 - c)` of the in-force, the call part `(1 - w) c`. Monthly, the rate is the geometric
  twelfth of the annual rate, as for every decrement of this product; `call_share` is the same in each month of a policy year, so the
  calls of a year are exactly its share of the year's exits.
- **Why the call is not a separate claim kind.** `claim_kinds()` would have to gain a kind, and `claims_other` is a core cell that
  `tests/test_core.py` lists as derived for this product: an override would break that table, which is not changed. The outgo of a
  call is therefore carried inside `claims(t, "LAPSE")` at the blended `benefit_lapse_pp(t)`. The cash flow statement does not show
  calls apart from surrenders (open point 3).
- **The amount.** A call pays the *Rückkaufswert* without the *Stornoabzug*: no `res_guar_leg_pp` deduction, so neither the
  percentage of `stornoabzug_rate`, nor 2 % of the premiums outstanding, 10 ‰ of the riskierte Kapital or the 50 EUR of the
  sterbegeld. It pays the *Schlussüberschussanteil* accrued so far in the share a surrender pays, `term_bonus_paid_pp(t)` (zero
  before the Wartezeit of a third of the term, footnote 111). The surplus balances, the premium deposit and the setoff stand as at a surrender. The open
  acquisition cost `acq_open_bal_pp` is deducted as at a surrender: the call waives the *Stornoabzug* and nothing else, and that
  deduction is open for the legal review of footnote 32. The surrender gate `surr_gate_open` of generations 1942, 1967 and 1987
  applies to a call too.
- **The reserve.** `res_surr_pp` is the reserve's surrender leg, read by `res_flow_terms` with the exit `res_lapse_mth` =
  `lapse_rate_mth`. It takes the same blend, so the reserve's surrender flows see the calls as the cash flow does. The per-policy
  reserves `res_pp` do not read exits and do not move.
- **Checks.** `check_pols_roll_fwd`, `check_decrement_closure` and the surrender checks `check_surr_floor` and `check_surr_nonneg`
  are unchanged in their text. They read the exits and the surrender value, and the call is an exit of the lapse decrement, so the
  identities of the in-force hold by construction. Nothing was executed, because there is no shell.
- **Final year.** No call in the final policy year, as no surrender there (`lapse_rate` is 0): the survivors mature.
- **The election year.** The § 165 election that fails the minimum-sum test is a surrender of the whole cohort at 1.0 in
  `lapse_rate`; `call_share` is 0 there, so that exit is paid the surrender value alone.
- **Open.** (1) `call_from_m` is not in `CARRIED_COLUMNS` of `tests/helpers.py` for this product, and the product now reads it. The
  tests that hold a schema point's new columns to neutral (`tests/test_schema_second_run.py`) and the descent of the schema points
  (`tests/test_schema_points.py`) may therefore see a change; not verified here. (2) `claim_status` = `call_phase`, which points 20
  and 24 carry in the shipped table, now starts the call phase from the Stichtag (see above). The surrender's Stornoabzug waiver
  (`stornoabzug_free`) still reads `call_from_m` alone, so a `call_phase` contract takes its Stornoabzug on a surrender; that is
  open for decision. (3) The calls are not a claim kind of their own
  in the cash flow statement. (4) `call_rate_pa` and the sequential split are a product decision, not a finding.

### The annuitisation at the Ablauf (*Verrentung*)

Decision of 2026-11-27 [std], task Verrentung bei Ablauf, footnote 63 of `product-spec.md`. The model point's column
`annuitize_share`, a number from 0 to 1, is the share of the *Ablaufleistung* handed over as *Verrentungskapital* and not
paid. `Projection.annuitize_share()` reads it and raises a `ValueError` for any other value. It is 0 on every shipped point,
so the *Ablauf* is paid in full, as before.

```
maturity_total_pp(t)     = max(0, gross − setoff_pp(t) − pause_deficit_end())     t = proj_len() − 1, else 0
                           (the former benefit_maturity_pp; its parts are in "The special terms (Sondervereinbarung sonder_b)" and "The premium pause carried by the Deckungskapital")
annuity_capital_pp(t)    = annuitize_share · maturity_total_pp(t)                  the Verrentungskapital handed over
benefit_maturity_pp(t)   = maturity_total_pp(t) − annuity_capital_pp(t)            the cash part; claims(t, "MATURITY") = pols_maturity(t) · benefit_maturity_pp(t)
```

### The change of the Zahlweise (*Wechsel der Zahlweise*)

Decision of 2026-11-27 [std], task Wechsel der Zahlweise, footnote 64 of `product-spec.md`. From the policy month
`change_m` the contract is paid in the frequency `prem_freq_next`, with its own *Ratenzahlungszuschlag*. Both are
model-point columns: `change_m` is counted from 1 (0 = never), `prem_freq_next` is a key of `prem_freq_table.csv` or `-`.

```
prem_freq_changes()      = ((12 · ceil((change_m − 1) / 12) + 1, prem_freq_next),)   if change_m acts and not single
                         = ()                                                       otherwise; ValueError if
                                                                                    change_m acts and prem_freq_next is "-"
prem_freq_mth(t)         = the frequency of the latest change in effect (core event_value), else prem_freq()
prem_freq_load_mth(t)    = 1.000 where unterjaehrig_form is echt; else prem_freq_load_table[prem_freq_mth(t)]
instalments_mth(t)       = instalments[prem_freq_mth(t)]          prem_cycle_mth(t) = 12 // instalments_mth(t)
prem_due(t)              = duration_mth(t) mod prem_cycle_mth(t) = 0, inside the premium term
prem_annual_charge_pp(k) = prem_level_pp(k) · prem_freq_load_mth(12 k) + surcharge + rating, times 1 − pu_share(k)
prem_charged_inst_pp(t), prem_inst_pp(t), deferral_inst_pp(t), prem_owed_inst_pp(t), pause_loading_inst_pp(t),
pause_lost_by_year()     the instalment is the annual amount over instalments_mth(t) in the month it is due
```

The change takes effect at the first policy-year start at or after `change_m`, not in the month itself. The annual
charge of a policy year is one amount struck at its first month and charged in its instalments; a cadence or a loading
that changed inside the year would need a pro rata rule for the rest of it, and the sources give none. So `change_m` 1 or
13 is exact, and any other month moves **up** to the next year start, which never charges a premium before the agreed
month. The year-start rounding is the decision; the monthly form is the one a pro rata rule would later refine.

Not changed by the decision, and open: `surr_gate_open(t)` still counts `surr_gate_prem_years() · instalments()` with the
model point's frequency; the premium equivalence, the acquisition cost and the *Beitragssumme* stay those of the contract
as issued; `prem_freq_load()` keeps returning the loading of the model point's own frequency. The schema rows of
`change_m` and `prem_freq_next` read `prem_freq_changes()` from this point on.

- **The share is of the net payout.** It is taken of the total after the set-off, so the premium arrears, the deferred
  stock, the pause deficit and the policy loan are settled first, whatever the form of the payout. The premium deposit balance
  and the *Kulanzgutschrift* sit in the total, so the share is taken of them too, as of the rest.
- **Not a claim of the cash flow.** `annuity_capital_pp` is in no `claims(t, kind)`: `claim_kinds()` is not overridden, and
  `claims(t, "MATURITY")` carries the cash part alone. `net_cf`, `check_net_cf` and the statement therefore reconcile on the
  cash part. The capital is handed to an annuity, whose payments and reserve lie beyond the projection, which ends at the
  *Ablauf*; the liability the annuity creates is not in `net_cf`. That is the limit of the rule, stated rather than hidden.
- **No annuity and no Rentenfaktor.** No *Rentenfaktor* is applied, since none for an endowment was established, so the
  amount is the capital itself. No annuity payment, no `annuity_outgo` and no annuity reserve is built.
- **Reserves, premium and checks unchanged.** `benefit_maturity_pp` is read by `claims(t, "MATURITY")` alone, and
  `maturity_total_pp` by `benefit_maturity_pp` and `annuity_capital_pp` alone. The reserves are struck on the guaranteed
  *Erlebensfallleistung* (`tariff_maturity_sum`, `res_survival_pp`), not on the payout, and the premium equivalence on the
  tariff's benefit, so `check_equivalence`, `check_res_roll_fwd`, `check_surr_floor`, the in-force and decrement checks and
  `check_net_cf` are unchanged. No check cell is changed.
- **Neutral.** With `annuitize_share` 0.0, `annuity_capital_pp` is `0.0 × maturity_total_pp` and `benefit_maturity_pp` is
  `maturity_total_pp` less 0.0, the same float, so the shipped values do not move.
- **Open.** (1) `annuitize_share` is not in `CARRIED_COLUMNS` of `tests/helpers.py` for this product, and the product now reads
  it; a schema point does not take it from its point of descent. The shipped value is neutral on every point, so no shipped
  value moves; the tests that hold a schema point's new columns to neutral may still flag it, not verified here. (2) The annuity
  that the share buys is not projected. (3) The share is a per-point assumption, not a finding. (4) Nothing was executed,
  because there is no shell.

### The cash payout of surplus (*Barauszahlung*)

Decision of 2026-11-27 [std], task Barauszahlung, footnote 65 of `product-spec.md`. Under `surplus_use` = `bar` the
surplus declared for a policy year is paid out in cash at the anniversary that closes the year, and no balance is kept.
The payment is the core's partial payout `claims_partial` (docs/core.md, "The cash flows"), an outgo of `net_cf`.

```
surplus_paid_pp(t)   = surplus_credit_pp(duration(t))    if surplus_use = bar and is_anniv(t)
                     = 0                                  otherwise
claims_partial(t)    = surplus_paid_pp(t) * pols_if(t)
net_cf(t)            = premiums(t) + income_other(t) - sum of claims(t, kind)
                       - claims_partial(t) - annuity_outgo(t) - expenses(t) - commissions(t)
```

`surplus_credit_pp(k)` is the declared surplus of policy year k, `C(k)` of the surplus section, the same amount the
other systems credit. Under `bar` the balances stay at zero: `av_sur_pp` (the *Ansammlung* credit is added only under
`ansammlung`), `bonus_si_pp` and `prem_rebate_pp` each read their own system alone, so the payout is the only use of
the credit. The opening balance `av_sur_pp_init` is taken as it is; a nonzero value is not a *Barauszahlung* contract and
fails the roll-forward check below, since no balance can be carried out of the frame.

- The count is `pols_if(t)` at the start of the anniversary month, the convention the premium also uses; a death or
  a lapse in that month is still counted, as its premium is.
- Nothing of the year's surplus enters a death, maturity or surrender benefit: `av_sur_close_pp` and
  `bonus_si_close_pp` read the zero balances. A contract that leaves in the year before its anniversary does not
  receive that year's surplus, which is the same as the other systems' closing rule.
- The expense on the *Ansammlungsguthaben* (`expenses_av_pp`) and the bonus cost (`expenses_bonus_pp`) are zero, as there
  is no balance; the premium equivalence, the reserves and the *Stornoabzug* do not read the payout.
- Under `bar` the final year's payout falls in the last month of the frame, `t = 12 n - 1`, with the maturing contracts
  in force at its start.

The check is `check_surplus_roll_fwd_resid(k)`, for `bar`: `surplus_paid_pp(12k + 11) - surplus_credit_pp(k) +
av_sur_pp(k) + av_sur_pp(k + 1)`, zero in every policy year. It reads the payout against the declaration and rejects
any balance held under `bar`. `check_net_cf` reconciles the statement, since `claims_partial` is in its outgo columns
(`net_cf_outgo_columns`) for every system; the payout is zero on every `ansammlung`, `bonus` and `beitragsverrechnung`
point. The *Direktgutschrift* of the next section enters the same column under every system, the `bar` payout
being the part of it that the declaration of that system pays.

### The Direktgutschrift

Decision of 2026-11-27 [std], task Direktgutschrift, footnote 112 of `product-spec.md`. A quarter of the interest surplus
of a policy year is credited directly: it is paid out in cash at the anniversary that closes the year, under every
`surplus_use`, and the rest of the declared surplus is allocated by that use as before.

```
surplus_direct_pp(k) = direct_credit_share * surplus_int_pp(k)     if k >= k_start() and not surplus_waiting(k)
                     = 0                                            otherwise
surplus_int_pp(k)    = zins_ueberschuss_rate(k) * surplus_base_pp(k)          (the core's interest stream)
surplus_credit_pp(k) = surplus_total_pp(k) + base_surplus_pp(k) + rider_surplus_pp(k) - surplus_direct_pp(k)
direct_paid_pp(t)    = surplus_direct_pp(duration(t))            if is_anniv(t)
                     = 0                                          otherwise
claims_partial(t)    = (surplus_paid_pp(t) + direct_paid_pp(t)) * pols_if(t) + part payment of the plan
```

- `direct_credit_share` = 0,25 is an item of `param_tariff_type.csv`, the same for every generation; 0 switches the credit off.
- The base is the interest stream alone. `surplus_int_pp` is the core's `surplus_int_rate(k) * surplus_int_base_pp(k)`, which
  this product sets to `zins_ueberschuss_rate` and `surplus_base_pp`. The risk, basic and rider surplus are not in it, so they
  stay in `surplus_credit_pp` and are allocated as before.
- The gate is the *Wartezeit* of the surplus (`surplus_waiting`, footnote 109): in a waiting year the declared surplus is zero, and
  so is the direct credit. A *Beitragsfreistellung* does not stop it: the interest surplus runs on the reserve, as it does for the
  interest surplus of a paid-up contract.
- The amount is per policy and is weighted by `pols_if(t)` in the month, the same count as the *Barauszahlung*, so a death or a lapse
  in the anniversary month is still counted.
- Nothing of it is held: no balance enters `av_sur_pp`, `bonus_si_pp` or `prem_rebate_pp`, and `surplus_credit_pp` is only the
  allocated part, so the balances of the systems that accumulate are smaller by a quarter of the interest surplus. No death,
  maturity or surrender benefit reads it later. The *Schlussüberschussanteil* accrues on `surplus_base_pp` (footnote 111 for its payability)
  and is not changed by it.
- The premium, the reserves, the premium equivalence and the *Rückkaufswert* do not read it, as with the *Barauszahlung*.

The check is `check_surplus_roll_fwd_resid(k)`, which takes one more leg for every year: `direct_paid_pp(12k + 11) - surplus_direct_pp(k)`,
zero in every policy year. `check_net_cf` reconciles the statement, since `claims_partial` is in its outgo columns.

### The cap of the surrender value at the death claim (`surr_death_cap`)

Decision of 2026-11-27 (product-spec.md footnote 114). The value payable on a surrender, `surr_value_pp(t)`, and on a
call, `call_value_pp(t)`, is capped at the death claim of the same month:

```
surr_value_pp(t)  = min( surr_value_uncapped_pp(t), death_leg_pp(t) )     where surr_cap_active()
surr_excess_pp(t) = surr_value_uncapped_pp(t) - surr_value_pp(t)           the amount not paid in cash
surr_cap_active() = (surr_death_cap = 1) and not termfix()
```

`surr_value_uncapped_pp(t)` is the surrender value of the section "What a surrender pays" before the cap, every deduction
and floor included (the *Stornoabzug*, the open acquisition cost, the arrears, the deferred premiums, the loan, the
premium deposit, the floors of footnotes 83 and 99). `death_leg_pp(t)` is the claim a death pays in month t after the
same set-off and deposit: the *Todesfallleistung* of `benefit_full_pp(t)`, not less than the premiums paid to date where
`premium_refund` holds, and in the *Wartezeit* the premiums paid. Where the surrender value is above it, only the death
claim is paid in cash; the excess is what the rest of the contract is continued *beitragsfrei* with, and the projection
does not carry that continuation (as the annuity of footnote 63 is not carried). `call_value_pp` is capped the same way.
`benefit_death_pp` on the suicide share of the first three years pays `surr_value_pp`, so it stays within the death
claim. A `termfix` contract is not capped, since its death pays nothing.

No cycle is introduced: `death_leg_pp` reads `benefit_full_pp`, the set-off and the deposit, none of which reads a
surrender or call value. `res_surr_pp` (the guaranteed leg), the reserves, the § 169 value and the premium are not
changed; `check_surr_floor` and `check_surr_nonneg` still assert only non-negativity, which the cap preserves. The
commission cut `comm_cap_cut_pp` reads the capped value, as the room it measures is the cash the policyholder receives.
The new cells are `surr_cap_active`, `surr_death_cap_pp`, `surr_excess_pp` and `surr_value_uncapped_pp`; the item is
`surr_death_cap` of `param_tariff_type.csv`.

### The pro rata share of the surplus on an exit in the year (`surplus_prorata_pp`)

Decision of 2026-11-27 [std], task Abgang im Jahr, footnote 113 of `product-spec.md`. A death, a surrender or a call in a month
that is not the last month of its policy year pays, on top of the balances of the last anniversary, the share of the year's
declared surplus that the months run have earned. The balances and the ledgers of the continuing contracts do not change.

```
surplus_prorata_pp(t) = (surplus_credit_pp(k) + surplus_direct_pp(k)) * (duration_mth(t) % 12 + 1) / 12,  k = duration(t)
                                                                  if not is_anniv(t)
                      = 0                                          if is_anniv(t)
death_surplus_pp(t)   = av_sur_close + bonus_si_close + term_bonus_paid + surplus_prorata_pp(t)     (not under erlebensbonus)
surr_value_pp(t)      = max(0, gate * (res_guar_leg + av_sur_close + term_surr_share * term_bonus_paid + sockel
                                       + surplus_prorata_pp(t)) + deposit - acq_open - setoff), then the vl and half-net floors
call_value_pp(t)      = max(0, res_guar_close + av_sur_close + term_bonus_paid + surplus_prorata_pp(t)
                                       + deposit - acq_open - setoff)            (gate as surrender)
```

- The count `duration_mth(t) % 12 + 1` is the months of the policy year run by the end of month t; `is_anniv(t)` is the
  twelfth month, where the count would be 12. The share is therefore 1/12 at the first month and 11/12 at the eleventh, and the
  anniversary month itself is zero: the year's declared surplus is already in `av_sur_close_pp(t)` (the balance at `k + 1`) and in
  `bonus_si_close_pp(t)`, and it is paid at the anniversary by `claims_partial` (`surplus_paid_pp` under `bar`, `direct_paid_pp`).
  Counting it again at the anniversary would pay it twice, and the sum of the monthly shares reaches the whole without a jump.
- The declared surplus is the allocated surplus `surplus_credit_pp(k)` and the *Direktgutschrift* `surplus_direct_pp(k)` together, the
  year's one declaration (footnote 112). It is zero in a *Wartezeit* year (`surplus_waiting`), and before the frame.
- It is paid under every `surplus_use`, except that a death under `erlebensbonus` takes none (`death_surplus_pp` returns the balances
  alone there, footnote 69). A surrender takes it under `erlebensbonus` as it takes the accumulated balance of that pool.
- It is inside the gate of `surr_value_pp` and `call_value_pp`, so it is zero where the gate is closed (generations 1942, 1967 and 1987
  before three premiums). The *Stornoabzug* bites on `res_guar_leg_pp` alone and does not touch it, as it does not touch the balances.
- It enters `death_surplus_pp` before `benefit_full_pp` adds it to the death sum, so the 120 % floor and the Mindesttodesfallschutz are
  credited against it like the balances; `kapital_guthaben_pp` of the tariff `kapitalisierung` carries it too.
- It is not held and not a premium or reserve item. The premium equivalence, the reserves and the § 169 floor do not read it.
- The ledger `check_surplus_roll_fwd_resid(k)` is unchanged: a leaver leaves the in-force, so the pro rata share is no balance of a
  continuing contract. The surrender floor `check_surr_floor` and `check_surr_nonneg` read the surrender value at anniversary months
  (where the share is zero) and at the minimum, so they are unchanged. No check cell is changed.

### The Kriegsklausel (`war_death_share`)

Decision of 2026-11-27 [std], task Kriegsklausel, footnote 115 of `product-spec.md`. A share of the deaths, `war_death_share` = 0,001
of `param_tariff_type.csv`, pays the *Rückkaufswert* in place of the death benefit. It is the same substitution as the § 161 VVG
suicide share, but it applies in every policy year, and the share is a fixed fraction of the deaths of every month.

```
base(t)          = (1 - suicide_share) death_leg_pp(t) + suicide_share surr_value_pp(t)    duration(t) < suicide_years
                 = death_leg_pp(t)                                                          otherwise
benefit_death_pp(t) = (1 - war_death_share) base(t) + war_death_share surr_value_pp(t)     not termfix; 0 under termfix
reins_recovery_pp(t) = share(t) (1 - war_death_share) min(reins_sum_pp(t), death_leg_pp(t))
```

- `surr_value_pp(t)` is the capped value of footnote 114 (`min(surr_value_uncapped_pp(t), death_leg_pp(t))` where the cap is
  active), so the war death pays no more than the death claim, and it is zero where the gate of footnote 24 is closed. The
  *Stornoabzug*, the open acquisition cost, the arrears, the loan, the deposit and the floors of footnotes 83 and 99 are all in it.
- The count is not changed: `pols_death(t)` still counts every death, so the war share is a weighting of the claim per death
  and the decrements, the reserves, the premium and the first-order equivalence stay as they were. `claims_death` carries the
  weighted benefit into `net_cf`, so `check_net_cf` reconciles without a change. `surr_value_pp` does not read `benefit_death_pp`,
  so no cycle is introduced; the same holds for the suicide substitution, which is the existing precedent.
- The reinsurer's recovery is reduced by `1 - war_death_share`: the value paid on a war death is not the sum the reinsurer
  covers. The reinsurance premium `reins_prem` is not changed, as the premium is charged on the sum ceded whatever the claim.
- `war_death_share()` raises a `ValueError` outside the interval from 0 to 1. At 0 the benefit is the former one, bit for bit.
- No check cell is changed. `check_surr_floor` and `check_surr_nonneg` read the surrender value, not the death benefit. The
  closure of `check_net_cf` and of the ledgers on a war death is argued by analogy to the suicide substitution, which takes the
  same path; it is not run, since there is no shell, and it is not verified here. No shipped point has been run.

### The agreed exclusion of benefits (`benefit_exclusion_id`)

Decision of 2026-11-27 [std], task Leistungsausschluss, footnote 118 of `product-spec.md`. The model point's
`benefit_exclusion_id` (`schema_columns.csv`, the list `none`, `ausschluss_a`, `ausschluss_b`) selects an agreed exclusion of
benefits. A fixed share of the deaths of the contract pays the *Rückkaufswert* in place of the death benefit: 10 % for
`ausschluss_a`, 25 % for `ausschluss_b`, 0 for `none`.

The shares are the rows of `benefit_exclusion_table.csv` (`benefit_exclusion_id`, `death_surr_share`, `provenance`), one row per
key, `none` with 0. The table is read by `Data.benefit_exclusion_table()` (its reader, keyed by the key alone, no column
`tariff_generation`) and `Data.benefit_exclusion_table_dict()`. `Projection.benefit_exclusion_share()` reads the column at the
point's key; a key the table does not hold raises `ValueError`, and so does a share outside 0 to 1.

```
base(t)              = as above (suicide substitution, death_leg_pp), then
base(t)              = (1 - benefit_exclusion_share) base(t) + benefit_exclusion_share surr_value_pp(t)    all policy years
benefit_death_pp(t)  = (1 - war_death_share) base(t) + war_death_share surr_value_pp(t)                    as before
reins_recovery_pp(t) = share(t) (1 - war_death_share) (1 - benefit_exclusion_share) min(reins_sum_pp(t), death_leg_pp(t))
```

- The exclusion sits before the Kriegsklausel, so the two substitutions compose; both pay `surr_value_pp(t)`, capped at the death
  claim (footnote 114). Under `termfix` the death pays nothing, as before.
- The count of deaths is not changed (the weighting of the claim, as for the war share): the decrements, the reserves, the
  premium and the first-order equivalence stay on the full benefit, and `claims_death` carries the weighted benefit into
  `net_cf`, so `check_net_cf` reconciles without a change. No check cell is changed.
- The reinsurer does not cover the value paid on an excluded death, so its recovery is reduced by `1 - benefit_exclusion_share`,
  as for the war share. The reinsurance premium is unchanged.
- At `none` the share is 0 and the branch is not taken; the benefit is the former one.
- Shipped points: points 15 and 24 carry `ausschluss_a` (schema points, 15 descending from point 1, 24 from point 10); every
  other point carries `none` and is unchanged. Because a formula now reads `benefit_exclusion_id`, the column belongs in
  `CARRIED_COLUMNS` of `tests/helpers.py` for this product, as `special_terms_id` does (section "The special terms"); that file is
  outside this change and is not yet updated.

### The death bonus (*Todesfallbonus*)

Decision of 2026-11-27 [std], task Todesfallbonus, footnote 66 of `product-spec.md`. Under `surplus_use` = `todesfallbonus`
the surplus declared for a policy year is not credited to a balance. It grants a death benefit of `risk_bonus_pct` per cent
of the *Versicherungssumme*, once per policy year whose declared surplus is positive, and the grants accumulate.

```
death_bonus_rate()        = risk_bonus_pct / 100                       (a negative value raises ValueError)
G(k)  (grant at year k)   = death_bonus_rate() * sum_assured_pause()   if surplus_use = todesfallbonus and C(k) > 0
                          = 0                                          otherwise
D(k+1)                    = D(k) + G(k),   D(k) = 0 for k <= k_start()
death_bonus_close_pp(t)   = D(duration(t) + 1)  if is_anniv(t)
                          = D(duration(t))      otherwise
benefit_full_pp(t)        = sum_insured_pp * death_ratio + av_sur_close + bonus_si_close + term_bonus_paid
                            + death_bonus_close_pp(t), then the 120 % floor of footnote 27 where it is active
```

`C(k)` is `surplus_credit_pp(k)`, the declared surplus of the year. The grant is gated on it and on nothing else: its size
is the fixed share of the sum, as the model point states it, not the declared amount. Under `todesfallbonus` the balances
`av_sur_pp`, `bonus_si_pp` and `prem_rebate_pp` stay at zero, as each reads its own system alone, and `surplus_paid_pp` is
zero (it reads `bar` alone). The grant is not a reserve and enters neither `sum_death`, the tariff's death sum, nor the
premium equivalence; the reserve, the premium and the *Stornoabzug* therefore do not move. It is paid on death only:
`benefit_maturity_pp` and the surrender value do not read it, and the death benefit it raises is what `claims_death`
carries into `net_cf`.

- The death of a policy in the anniversary month is paid the grant of that year, as the bonus sum insured is under the
  *Bonussystem* (the closing rule of `bonus_si_close_pp`).
- The grant is zero on every shipped point, since `risk_bonus_pct` is 0.0 on every point and the gate needs the system.
- The opening `D(k_start)` is zero: the model point has no column for an opening value of the death bonus.

The check is `check_surplus_roll_fwd_resid(k)`, for `todesfallbonus`: `D(k+1) - [D(k) + G(k)] + av_sur_pp(k) +
av_sur_pp(k + 1)`, zero in every policy year. The first part closes the ledger; the balances must stay zero, as no
balance is held under this system. `check_net_cf` reconciles the statement through `claims_death`, which carries the
grant, so no change to the reconciliation is needed.

### The Anlage in Fondsanteilen (`surplus_use` = `fonds`)

Decision of 2026-11-27 [std], task Fondsanlage, footnote 68 of `product-spec.md`. Under `surplus_use` = `fonds` the declared
surplus is invested in fund units instead of being credited to a balance at a declared rate. The units are bought at the
unit price of the year, and the holding grows at a fixed rate a year, `fund_growth_rate` = 0,04 of `param_tariff_type.csv`.

```
P(k)            = unit_price_init * (1 + g) ** (k - k_start())        price at the start of policy year k
U(k_start)      = surplus_units_init                                   the Bestand, in units
U(k + 1)        = U(k) + C(k) / P(k + 1)                               the surplus of year k buys units at the next price
av_sur_pp(k)    = U(k) * P(k)                                          the holding per policy at the start of year k
av_sur_pp(k_start) = surplus_units_init * unit_price_init              the opening Bestand, in euros
```

The holding therefore grows as `av_sur_pp(k + 1) = av_sur_pp(k) (1 + g) + C(k)`: the growth applies to the holding at the
start of the year and the year's credit is added at its end, exactly as the *Ansammlungszins* works under `ansammlung`. In
the code `accum_rate(k)` returns `fund_growth_rate()` under `fonds` and `ans_rate(k)` otherwise, and
`av_sur_pp_at(k, "AFT_INT")` and `"AFT_CREDIT"` read it; `C(k)` is `surplus_credit_pp(k)`, and the credit is added under
`fonds` in `"AFT_CREDIT"` as under the two accumulating systems. The model point's `unit_price_init` is read through
`fund_unit_price`, and `surplus_units_init` through `fund_units_pp`; neither is read under any other system.

Consequences, all as under `ansammlung`. The holding is an *Überschussguthaben*: it is paid with the benefit on death, at the
*Ablauf* and on surrender, carries the *Verwaltungskosten auf das Ansammlungsguthaben* (`load_admin_av_sur`), and is not part
of the *Deckungsrückstellung* or the premium equivalence. No *Stornoabzug* or other charge reads the fund's price; the
growth is a rate of the holding, not a market return on units, so no volatility is modelled.

Opening balance. `av_sur_pp_init` must be zero under `fonds`, since the *Bestand* is the surplus units times their price;
`fund_units_pp(k_start)` raises a `ValueError` otherwise. A point carrying a non-zero `av_sur_pp_init` is not a fund point.

Checks. `check_surplus_roll_fwd_resid(k)` takes the accumulating branch under `fonds` with `accum_rate(k)`, so
`av_sur_pp(k + 1) - [av_sur_pp(k) (1 + g) + C(k)]` is checked, and since `av_sur_pp(k)` is the units times the price, the
check ties the unit recursion to the balance recursion. No check was added for the unit price itself.

Shipped points. `fonds` is accepted by `surplus_use()` and listed in `schema_values.csv`; no shipped model point carries it,
so no value of any shipped point moves. The model point table is not changed, and no test was run: there is no shell.

### The Dauerabkürzung (early maturity)

Decision of 2026-11-27 [std], task Dauerabkürzung, footnote 67 of `product-spec.md`. Under `surplus_use` =
`dauerabkuerzung` the surplus accumulates exactly as under `ansammlung` (`av_sur_pp` at `ans_rate`, the credit
`surplus_credit_pp(k)` added at the anniversary), and the contract falls due early once the *Deckungskapital* and the
accumulated surplus together reach the *Versicherungssumme*.

```
dauerabk_gap_pp(k)  = sum_insured_pp(k) - ( max(0, res_pp(k + 1, "res")) + av_sur_pp(k + 1) )
dauerabk_due(k)     = dauerabk_gap_pp(k) <= 0
                      and surplus_use = dauerabkuerzung
                      and k < proj_len_y() - 1                       (the final year's close is the Ablauf already)
                      and not (bfz_fails() and k = bfz_year() - 1)   (a failed Beitragsfreistellung election is a surrender)
dauerabk_month(t)   = is_anniv(t) and dauerabk_due(duration(t))
```

The test reads the closing balances of policy year k, that is the *Deckungskapital* at the start of year k + 1 and the
*Überschussguthaben* after the year's credit. Both move only at an anniversary, so `dauerabk_month` is true only in an
anniversary month, and the first such month ends the contract for the whole cohort. Where it is true:

- `lapse_rate(t)` returns 1.0 in that month. `lapse_rate_mth` (core) then gives 1 in an anniversary month for a rate of
  1, so `pols_lapse(t) = pols_if_at(t, "AFT_DEATH")`: the survivors of the month's deaths all leave, and `pols_if(t + 1)`
  is zero. No premium, expense or commission falls after it.
- `benefit_lapse_pp(t)` returns `benefit_maturity_pp(t)`, so `claims(t, "LAPSE")` carries the *Ablauf* amount, not the
  surrender value. The `MATURITY` claim stays `benefit_maturity_pp(t) * pols_maturity(t)`, which is zero before the frame's
  last month, since `pols_maturity` is the core's cell and is not overridden. The booking on the lapse decrement is the one
  the calls of the *Abrufphase* use (`benefit_lapse_pp`), and it is a presentation choice: a reader of the `MATURITY` column
  alone does not see an early maturity.
- `maturity_total_pp(t)` pays in that month as it does in the last one: the sum insured `sum_insured_pp(duration(t))`, the
  surplus balances, the accrued `term_bonus_close_pp`, the `bwr_rate` share, the *Kulanzgutschrift* and the deposit, less
  `setoff_pp(t)` and `pause_deficit_at(t)`, floored at zero. `pause_deficit_at(t)` accrues the reserve-carried pause's
  loadings to the month of exit; at the last month it equals `pause_deficit_end()`, so the *Ablauf* is unchanged.
- `annuity_capital_pp(t)` (footnote 63) takes its share of the same amount, so the *Verrentung* applies to an early
  maturity as it does to the *Ablauf*.

In that month the cohort leaves by two exits: the deaths, paid the death benefit as usual, and the survivors, paid the
*Ablauf* amount. No survivor is paid a surrender value. Before the trigger the contract is an *Ansammlung* contract, with
its surrenders at the table rate, its calls in the *Abrufphase* and its deaths as before.

Checks. `check_pols_roll_fwd_resid` and `check_decrement_closure` close unchanged, because the early exit is a lapse
decrement and `pols_if` already subtracts it. `check_surplus_roll_fwd_resid(k)` takes the `ansammlung` branch under
`dauerabkuerzung`, so `av_sur_pp(k + 1) - [av_sur_pp(k) (1 + a(k)) + C(k)]` is checked on this system too. No check
was added for the trigger itself: the early maturity is a cash-flow rule, and the reserves and the premium equivalence it
reads are policy-year quantities that do not move.

Shipped points. `dauerabkuerzung` is accepted by `surplus_use()` and listed in `schema_values.csv`, but no shipped model
point carries it, so no value of any shipped point moves. The model point table is not changed. A point can be run under
this rule only by setting its `surplus_use` to `dauerabkuerzung` in a copy of the table, which was not done here: there is
no shell, so nothing was run.

Not modelled. The gap is tested on the closing *Deckungskapital* of the year (`res_pp(k + 1, "res")`, floored at zero) and
the closing *Überschussguthaben* after the year's credit. The *Schlussüberschussanteil* is not part of the test, since the
product's surplus rules put it into the maturity amount only. A German wording that tests the gap at another date or on
another balance would move the trigger; none was located.

### The Erlebensfallbonus (`surplus_use` = `erlebensbonus`)

Decision of 2026-11-27 [std], task Erlebensfallbonus, footnote 69 of `product-spec.md`. Under `surplus_use` = `erlebensbonus`
the declared surplus accumulates exactly as under `ansammlung` (`av_sur_pp` at `ans_rate`, the credit added at the
anniversary), but the death benefit does not carry the surplus balances. They are paid at the *Ablauf* only.

```
av_sur_pp(k+1)  = av_sur_pp(k) (1 + ans_rate(k)) + C(k)       as under ansammlung, C(k) = surplus_credit_pp(k)
death_surplus_pp(t) = 0                                       if surplus_use = erlebensbonus
                    = av_sur_close_pp(t) + bonus_si_close_pp(t) + term_bonus_close_pp(t)   otherwise
benefit_full_pp(t)  = sum_insured_pp * death_ratio + death_surplus_pp(t) + death_bonus_close_pp(t),
                      then the 120 % floor of footnote 27 where it is active
maturity_total_pp(t) unchanged: sum insured + av_sur_close + bonus_si_close + term_bonus_close + ...
```

- `surplus_use()` accepts `erlebensbonus`, and `av_sur_pp_at(k, "AFT_CREDIT")` adds `C(k)` under it, so the balance is
  the accumulating one. `accum_rate(k)` is `ans_rate(k)`, the rate of the *Ansammlung*.
- The death benefit excludes all three surplus legs, `av_sur`, the bonus sum and the *Schlussüberschussanteil*, because
  the decision reads "the surplus raises the maturity benefit only". The *Schlussüberschussanteil* accrues under every
  system and is paid on death in the base run, so this is the one place where the rule departs from the base case. The
  death benefit is then the guaranteed leg, with the *Todesfallbonus* term (zero, since `death_bonus_grant_pp` is gated on
  `todesfallbonus` alone) and the 120 % floor of footnote 27, which now applies to the guaranteed leg alone.
- The maturity benefit `maturity_total_pp` reads the same balances as under `ansammlung`: the sum insured, the balance,
  the bonus sum, the accrued *Schlussüberschussanteil*, the *Beteiligung an den Bewertungsreserven* at `bwr_rate_eff` (zero in
  the base run, and zero above a *Rechnungszins* of 2,0 %) and the *Kulanzgutschrift*. Nothing there is gated on the system.
- **Surrender is unchanged.** `surr_value_pp` reads `av_sur_close_pp` and the `term_surr_share` leg exactly as under
  `ansammlung`, so the accumulated balance is paid on surrender. This is kept on purpose: the *Überschussguthaben* is part of
  the § 169 VVG surrender value, and a rule that drops it on surrender would be a legal question, not a model choice. A
  lapse therefore pays the balance, while a death does not. The gap is recorded in footnote 69.
- The *Verwaltungskosten auf das Ansammlungsguthaben* (`load_admin_av_sur`) read the balance as under `ansammlung`.
- The § 161 VVG substitution in the first three years (`benefit_death_pp`) pays `benefit_full_pp` on the non-suicide
  share, so it carries no balance there, and `surr_value_pp` on the suicide share, so it carries the balance as a
  surrender does. Both follow from the rules above.

The check is `check_surplus_roll_fwd_resid(k)`, which takes the accumulating branch under `erlebensbonus`:
`av_sur_pp(k+1) - [av_sur_pp(k)(1 + a(k)) + C(k)]`, zero in every policy year. No check was added for the death benefit
itself: the exclusion is a rule of `death_surplus_pp`, and `check_net_cf` reconciles the statement through `claims_death`,
which carries the benefit as it is computed.

Shipped points. `erlebensbonus` is accepted by `surplus_use()` and listed in `schema_values.csv`; no shipped model point
carries it, so no value of any shipped point moves. The model point table is not changed, and no test was run: there is
no shell.

### Bonus mit eigenen Grundlagen (the bonus sum on the 2025 basis, its own reserve, its surplus)

Decision of 2026-11-27 [std], task Bonus mit eigenen Grundlagen, footnote 70 of `product-spec.md`. Three things hold for the bonus
sum, and each is a cell of `Projection/__init__.py`:

- **Basis.** `bonus_pu_single_prem(k)` prices one unit of paid-up cover on the basis of generation `bonus_basis_generation()` = `2025`,
  whatever the contract's generation. `bonus_basis_rate()` is `deckrv_table.csv`'s *Höchstrechnungszins* of 2025, 1,00 %, not
  `rechnungszins()`. `bonus_mort_rate_at_age(x)` takes the smoker table of the generations from 2008 on (`dav2008t_r_proxy`,
  `dav2008t_nr_proxy`, else `mort_table`) at `rating_age_shift()`, unisex-blended with no female discount. `pv_bonus_basis(k)`
  is :func:`pv_benefit_fut` on those bases: the death leg carries `rating_factor()`, the maturity leg `sum_assured()`.
  The *Zinstreppe* is not applied to this basis. `bonus_si_pp(k+1) = bonus_si_pp(k) + C(k) / bonus_pu_single_prem(k+1)`
  under `bonus`, as before but on this price.
- **Own reserve.** `bonus_res_pp(k)`: `bonus_res_pp_init()` at `k_start()` (the column `bonus_res_pp_init`), then
  `bonus_res_pp(k+1) = bonus_res_pp(k) (1 + i_B)`. It is interest only: no premium, no decrement and no death benefit are
  charged to it, so it is a simplification [std] of a bonus reserve, not the full prospective reserve of the paid-up sum.
- **Surplus.** `surplus_base_pp(k) = max(res_pp_at(k, "AFT_INT"), 0) + bonus_res_pp(k+1)`, the closing own reserve of the year
  added to the closing guaranteed reserve. The interest surplus `zins_ueberschuss_rate(k) * surplus_base_pp(k)` and the
  terminal accrual `term_rate(k) * surplus_base_pp(k)` both run on it, so the bonus sum is entitled to the declared rate.
  The surplus declared is applied by the contract's `surplus_use` as before; the own reserve holds no balance of its own.

Checks. `check_surplus_roll_fwd_resid(k)` under `bonus` uses `bonus_pu_single_prem(k+1)`, the price of the ledger. No check of
the own reserve was added: its recurrence is the definition above, and a new `check_` cell was not introduced.

Shipped points. The own reserve is zero wherever `bonus_res_pp_init` is zero, so the surplus base is unchanged on every shipped
point except schema point 19, whose `bonus_res_pp_init` is 400 EUR. Point 19 is documented as computed as point 5, with no formula
reading the columns it sets; with this change it reads `bonus_res_pp_init` and its values differ from point 5. That divergence is
the change, and the schema test that holds point 19 to point 5 is expected to fail; this was not run, there is no shell. The
bonus pricing moves on every `bonus` point with a generation other than 2025 (no shipped `bonus` point has one other than 2025).

### The switch of the surplus use (`surplus_use_next`, `surplus_switch_m`)

Decision of 2026-11-27 [std], task Wechsel der Überschussverwendung, footnote 71 of `product-spec.md`. The two columns are read in `KLV_DE_S/Projection/__init__.py`: `surplus_switch_m()` (an agreed event, `event_acts` and `event_in_effect` of docs/core.md), `surplus_use_next()` (read only where the switch acts), `surplus_switch_acts()`, `surplus_switched(k)` and `surplus_use_of(k)`.

- **The year that declares.** `surplus_switched(k)` is `event_in_effect(surplus_switch_m(), 12 k + 11)`: the switch holds at the anniversary that closes policy year k (the month `12k + 11`, the one `surplus_paid_pp` and `av_sur_close_pp` use). So the year containing the switch month, and every later one, declares under `surplus_use_next`; the years before under `surplus_use`.
- **The gates.** Each use gate reads `surplus_use_of` at the year that declares the surplus it gates: `bonus_si_pp` (year k-1), `prem_rebate_pp` (year k-1), `surplus_paid_pp` (year of the month), `death_bonus_grant_pp` (year k), `dauerabk_due` (year k).
- **Two pools.** `pool_value_pp(pool, k)` holds the old pool (form `surplus_use`) and the new pool (form `surplus_use_next`, opening at zero). `pool_credit_pp(pool, k)` gives the year's credit to the pool in force for that year only, and only where its form accumulates. The old pool keeps its form: its rate is `pool_rate` (`ans_rate`, or `fund_growth_rate` under `fonds`), and under `fonds` its units `pool_units_pp` stay fixed after the switch. `av_sur_pp(k)` is the sum of the two; `av_sur_pp_at` sums the pools' timings; `accum_rate` and `fund_units_pp` now delegate to the old pool.
- **Death.** `death_surplus_pp(t)` leaves out a pool whose form is `erlebensbonus` and pays the others; the bonus sum and `term_bonus_close_pp` are left out where the use of the year is `erlebensbonus`. Surrender and the maturity read the sum of the pools.
- **Ledger.** `check_surplus_roll_fwd_resid(k)` returns the largest of the legs (balance, bonus sum, Barauszahlung, Todesfallbonus, Beitragsverrechnung), each read at the use of its year. Under `bar` and `todesfallbonus` the pool in force must hold no balance at either end; an old pool held over a switch is not that pool.
- **Neutral values.** No switch acts when `surplus_switch_m` is 0 or at or below `duration_m_init`; then `surplus_use_next` is not read, the new pool is zero, and every value is the one of the model point's `surplus_use` (bit for bit, since the new pool adds 0.0). Two shipped rows carry `ansammlung` to `ansammlung` at month 61 (`DE-KLV-0010` and schema point `DE-KLV-0019`), which are the same use on both sides; they should agree with the parent commit up to rounding. The comparison has not been run (no shell).
- **Open.** `surplus_use_next` and `surplus_switch_m` are read by formulas but are not in `CARRIED_COLUMNS` of `tests/helpers.py`, which is outside this task; the schema tests may flag them. The core's `docs/vorbau.md` (block 8, decision 8) still says the switch is not built; that is the core's note and was not changed here.

### The premium deferral (*Stundung*)

Decision of 2026-11-26 [std], footnote 47 of `product-spec.md`. A contract whose `prem_status` is `deferred` pays no
premium for `deferral_m_left` months from the valuation month `duration_m_init()`; the core's `prem_status_mth`
reads the state, and the product's `prem_status_raw` (section "Zahlungsverzug") ends it at
`duration_m_init() + deferral_m_left()`. No premium flows in those months: `prem_flows(t)` is false in the state
`deferred`, so `prem_inst_pp(t)`, `prem_charged_inst_pp(t)`, `premiums(t)` and the renewal commission are zero there.
This was already the core's behaviour and is not changed here.

- **Accrual.** The instalment `prem_annual_charge_pp(duration(t)) / instalments()` that `prem_due(t)` makes due in a
  deferred month is carried to the deferred stock: `deferral_inst_pp(t)`. It is the amount an instalment would charge,
  before the *Beitragsverrechnung* offset.
- **Stock and interest.** `deferred_prem_bal_pp(t)` is the stock standing at the end of month `t`:
  `deferred_prem_bal_pp(t) = deferred_prem_pre_pp(t) - deferral_repay_from_pp(t, deferred_prem_pre_pp(t))` from `t_start()`,
  where `deferred_prem_pre_pp(t) = deferred_prem_bal_pp(t - 1) x deferral_rate_mth() + deferral_inst_pp(t)`, and
  `deferred_prem_pp_init()` before `t_start()` (the column `deferred_prem_pp_init`, neutral 0.0). `deferral_rate_mth()` is
  `(1 + int_rate("res"))^(1/12)` where `deferral_interest()` is 1 and 1 otherwise, so twelve months compound to the
  *Rechnungszins* of the reserve basis. The opening stock bears interest in every month of the frame when the column is 1,
  whether or not the contract is still deferred. Where `deferral_any()` does not hold (no opening stock and no running
  deferral) the stock is zero and the recursion is not run.
- **Repayment (*Nachzahlung*).** The stock is repaid in `deferral_instalments_left()` monthly instalments, on top of the
  premium (decision of 2026-11-26, **[std]**). The window runs from `deferral_repay_start_mth()`, the valuation month
  `duration_m_init()` plus `deferral_m_left()` where `prem_status` is `deferred` and plus nothing otherwise, up to
  `deferral_repay_end_mth()` exclusive, the start plus `max(deferral_instalments_left(), 1)` months. A count of 0 is the
  lump sum: the whole stock falls due in the single month of the start. In a window month `t` the instalment is an equal share
  of what still stands after that month's accrual, `deferral_repay_from_pp(t, pre) = pre / (end - duration_mth(t))`, so
  the last instalment clears the stock. It is collected only where the premium flows (`prem_flows(t)`) and the
  *Beitragszahlungsdauer* has not run out (`duration(t) < prem_term()`); a month without it pays nothing, and what that
  month would have repaid stays on the stock. The repayment is `deferral_repay_pp(t)`, and `premiums(t)` (overridden)
  collects it beside `prem_inst_pp(t)`, both times `pols_prem(t)`. It carries no commission, no expense and no
  *Stornoabzug* base, and it does not count towards `surr_gate_open`, which counts the premium instalments only.
- **Exits.** The stock still standing at the end of an exit month is set off against the benefit, floored at zero, in the
  same way as the premium arrears: `setoff_pp(t) = arrears_bal_pp(t) + deferred_prem_bal_pp(t)` is what
  `surr_value_pp` (the *Rückkaufswert*), `benefit_death_pp` and `benefit_maturity_pp` (the *Ablauf*) deduct. A death or
  surrender in the deferral pays the benefit net of the unpaid deferred premiums.
- **Net cash flow.** The repayment is premium income, so `net_cf(t)` and the `premiums` column of `result_cf()` carry it, and
  `check_net_cf` (the statement identity, built from `premiums` and the outgo columns) reads it through that column. No
  check cell is changed.
- **Reserves.** The annual reserve `res_pp_at` still credits the Zillmer premium of a deferred policy year, since the
  premium is owed and only its collection is postponed. The reserve identity `check_res_roll_fwd` therefore does not
  change. The surrender gate `surr_gate_open` counts only the instalments collected, so a deferred instalment is not a
  premium paid for that gate.
- **Checks.** No check cell is changed. The premium flows of a deferred contract were already zero, and the repayment
  starts only after the deferral, so `premiums(0)` of a deferred point stays zero. Nothing was executed, because there
  is no shell.

### The premium pause (*Beitragspause*)

Decision of 2026-11-26 [std], footnote 48 of `product-spec.md`. A contract whose `prem_status` is `paused` and whose
`pause_effect` is `benefit` pays no premium for `pause_m_left` months from the valuation month `duration_m_init()`. The
core's `prem_status_mth` reads the state and `prem_flows(t)` is false in it, so `prem_inst_pp(t)`, `prem_charged_inst_pp(t)`,
`premiums(t)`, `prem_pp(k)` and the renewal commission are zero there, as before; the product's `prem_status_raw(t)` ends the
pause at `duration_m_init() + pause_m_left()`. Nothing is repaid and no stock is carried: the contract stays premium-paying,
and from the end of the pause the premium is the one it was. What changes is the sum insured.

- **Lost premium.** `pause_lost_by_year()` collects, per policy year `y = duration(t)`, the instalments that `prem_due(t)`
  makes due in a month `t` the state `prem_status_mth(t)` is `paused`, each counting `1 / instalments()` of the annual
  premium. `pause_lost_frac(k)` is that share of year `k`, 0 elsewhere.
- **Premium annuity.** `ann_due_prem_pause(k, p) = ann_due_prem_fut(k, p) - pause_lost_ann(k, p)`, where
  `pause_lost_ann(k, p) = sum_j disc_factor_fwd(k, j, p) x p_j x pause_lost_frac(k + j)`, with the survival `p_j` of
  `ann_due_prem_fut`. It satisfies the recursion `A(k) = (1 - pause_lost_frac(k)) + v (1 - q(k)) A(k + 1)`, which is what
  the Fackler roll-forward needs.
- **Sum factor.** `pause_si_factor() = 1 - pause_lost_ann(k0, "prem") / ann_due_prem_fut(k0, "prem")` at the valuation year
  `k0 = k_start()`: the premium annuity that remains after the pause over the whole one. Where the contract was equivalent
  before the pause (`P_net A_full = PV_benefit`), the reduced sum and the premium still paid are equivalent after it:
  `f PV = P_net (A_full - A_lost)`. `sum_assured_pause() = sum_assured() x pause_si_factor()` replaces `sum_assured()` in
  `sum_insured_pp(k)`, so the death, maturity and surrender benefits and the risk capital carry it; in `base_surplus_pp`,
  `term_bonus_pp` and the death floor of `benefit_full_pp` the flat rates of generations 1942, 1967 and 1987 are struck on
  it too. The paid-up sum `bfz_si_pp()` and the purchase price `pu_single_prem` are not scaled.
- **Reserves.** `res_net_pp(k, p) = pause_si_factor() x pv_benefit_fut(k, p) - prem_net_level_pp(p) x ann_due_prem_pause(k, p)`,
  and `res_zill_pp` amortises the Zillmer cost over `ann_due_prem_pause`. `prem_credit_pp(k)` is multiplied by
  `1 - pause_lost_frac(k)`, so the reserve credits no premium in a pause year. With `f PV(k0) = P_net A_pause(k0)` the net
  reserve is zero at the valuation year, and `check_res_roll_fwd` closes in every year: the Fackler identity is the one of
  the premium-paying years with the lost credit and the reduced sum, and the death leg `rating_factor x q x sum_insured_pp`
  reads the same `f SA`.
- **Not changed.** The premium `prem_gross_level_pp()`, the pricing equivalence (`prem_equiv_gross_pp`,
  `check_equivalence`), `pu_single_prem`, `bfz_si_pp()` and the § 169 floor `res_min_pp` (its Zillmer amount is a constant
  of the contract, not a function of the in-force premium). No check cell is changed.
- **Other effects.** `pause_effect` values other than `benefit`, `reserve` and `term` (`fund`, `premium`,
  `guarantee_new_basis`, `guarantee_unchanged`) are not built: `pause_benefit_active()` raises `ValueError` where such a
  pause runs. The months used before the valuation date are read by the cap of the next section, `pause_m_used_init`.
  The effect `term` is the next section.

### The premium pause with a longer term (`pause_effect` `term`)

Decision of 2026-11-26 [std], footnote 48a of `product-spec.md`. The pause runs as under `benefit` (`pause_running()`,
`prem_status_raw(t)` ends it at `duration_m_init() + pause_m_run()`), but the sum insured stays: `pause_si_factor()` is 1 and
`pause_benefit_active()` is False. The months are lengthened on the term instead.

- **Extension.** `pause_term_ext_m() = pause_m_run()` where `pause_term_active()` (a running pause with `pause_effect` `term`) and
  the model point's `prem_term_m` is not 12 (a single premium is not lengthened), else 0. `policy_term_m()` and `prem_term_m()` are
  the model point's values plus this extension (the sterbegeld formulas are kept as their base). Only the months the frame runs
  are added: the months beyond the cap of the section below are a *Beitragsfreistellung* and do not extend the term.
- **Frame and *Ablauf*.** `proj_len()` ends with `policy_term_m()`, so the frame runs to the extended *Ablauf*; `horizon_age()` and
  `horizon_rest_mth()` follow it, and the maturity, the survival and the discounting read the extended term.
- **Premium due.** `prem_due(t)` ends the premium at `duration_mth(t) < prem_term_m()` where the extension is above 0. Without it
  the whole-year reading `duration(t) < prem_term()` would drop the months of an extension that is no whole year. Elsewhere the
  reading is unchanged.
- **Lost premium.** `pause_lost_by_year()` counts the instalments due in the paused months also under `term`, so
  `pause_lost_ann(k)` cuts the premium annuity and `prem_credit_pp(k)` is multiplied by `1 - pause_lost_frac(k)`. The reserve
  therefore carries the premium still paid over the extended premium term; the Fackler recursion of the premium-paying years holds
  with the lost credit, as under `benefit`, and the sum factor is not needed.
- **Premium.** A premium the model point states (`prem_gross_level_pp`, `prem_current_pp`) is kept. A derived premium
  (`prem_equiv_gross_pp()`) is struck by the equivalence on the extended term, since `tariff_annuity` and `prem_term()` read it.
  This is the model's first-order derivation on the point's terms, not a premium recalculated at the pause; it is **[std]**.
- **Riders.** The riders that end with the premium term (`rider_end_mth`) and the surplus terms that read `policy_term_m()` follow
  the extended term.
- **Neutral.** `pause_m_left` 0 or `pause_effect` `benefit` leave `pause_term_ext_m()` at 0; no shipped point is paused.

### The dynamic of the premium and of the sum (`dyn_rate`, `dyn_form` `premium` or `benefit`)

Task decisions of 2026-11-27 [std], footnote 119 of `product-spec.md`. The two columns are read where the dynamic is asked, and
the table's columns `dyn_end_m` and `dyn_step_form` are read now (decision of 2026-11-27, the same task). On points 21 and 24, where
`dyn_step_form` is `triennial`, the rise is made only at every third anniversary, at the rate `(1 + dyn_rate)^3 - 1`. The rise stops after policy month
`dyn_end_m` (240 on points 21 and 24, so the last rise is at month 228, the anniversary of policy year 19). The columns are not in `CARRIED_COLUMNS` of
`tests/helpers.py`, and the model point table is left as it is. The shipped points 21 and 24 carry
the rate 0.03 with the form `benefit`; under the rule of this section they are built and their figures move, so they no longer
compute as the points they descend from (2 and 10 are unchanged). The schema tests that hold them to those points are expected
to fail; this was not run, there is no shell.

- **Trigger.** `dyn_active()` is `dyn_rate() > 0` and `dyn_form()` `premium` or `benefit` (`dyn_rate()` is the core's read cell,
  `dyn_form()` the product's). Anything else is False and no other cell of the dynamic is evaluated: the neutral rate 0 changes nothing
  and raises nothing. Where it holds, a *Beitragsfreistellung* (`bfz_year()`), a reinstatement, a *prem_buyout* top-up, a premium pattern other than `level` and a
  `prem_status` other than `paying` or `complete` raise `ValueError`, since the additional sums are not built beside them.
- **The two cells for the later rules.** `dyn_increase_year(k)` (bool): the premium is raised at the start of policy year `k`,
  where `dyn_active()`, `k > k_start()` (the anniversaries after the valuation date; the year of the valuation date is not raised, also
  where the valuation falls on its anniversary), `prem_due(12 k)` (inside the premium term), `12 k < dyn_end_m` where `dyn_end_m()` is not 0
  (the rise falls in policy month `12 k + 1`, which must not pass the last month `dyn_end_m`, counted from 1, the reading of `rating_end_m`)
  and `prem_term_m() - 12 k >= dyn_min_prem_m()` (at least `dyn_min_prem_m` = 60 months of premium payment remain from the anniversary on; decision of 2026-11-27, [std]),
  and under `dyn_step_form` `triennial` only where `k` is a multiple of 3 (the anniversaries of months 36, 72, ..., which begin the policy
  years 4, 7, ... counted from 1; `annual` changes nothing). The `dyn_min_prem_m` months have no column of their own and act wherever the dynamic acts; they are a row of `param_tariff_type.csv` (60, a *Setzung*, decision of the owner of 2026-12-08, read by `dyn_min_prem_m()`, which raises `ValueError` below 0), formerly a literal of the formula.
  Rest and end (decision of 2026-11-27, the same task, [std]): no rise at an anniversary `12 k` on which the contract is deferred, paused,
  waived or paid up, the states of the month from the core (`is_prem_deferred(12 k)`, `is_prem_paused(12 k)`, `is_prem_waived(12 k)`,
  `is_prem_paid_up(12 k)`), and no rise at all where `dyn_objections_init()` is 3 or more (`dyn_objections_init()`, the read cell of the
  column). The gates sit after `prem_due(12 k)` and change nothing where the state is `paying` and the count 0. Honest limit: `dyn_active()`
  already raises for a `prem_status` of `deferred`, `paused` or `waiver`, for a `bfz_year()` or a reinstatement, so the state gates
  are reached on no point the dynamic acts on, and they stay as the cells a later rule can rely on. The KLV override carries `waiver`
  as `paying` (footnote 90), so `is_prem_waived` is never true here.
  `dyn_rate_year(k)` (float): the rate of that year, 0.0 where `dyn_increase_year(k)` does not hold, otherwise `dyn_rate()`, and under
  `triennial` `(1 + dyn_rate())^3 - 1`. Everything else reads these two cells and never `dyn_rate()` itself, so a later rule (a pause) joins them. Under `benefit` the increase of the
  sum falls in the same years, and the premium that buys it must still fall due, so the premium term bounds it there too.
- **Growth.** `dyn_growth(k)`, the product of `1 + dyn_rate_year(j)` over the years up to `k` (1.0 where nothing acts), is the factor
  both forms raise a figure by.
- **Premium under `premium`.** `dyn_prem_factor(k)` is `dyn_growth(k)` under `premium` and 1.0 under `benefit`. It enters
  `prem_level_pp(k)`, the premium every cash-flow cell reads: the level premium of year `k` is `prem_gross_level_pp()` times the factor, a rise of `dyn_rate`
  against the year before. The *Ratenzahlungszuschlag* loads the raised premium as it loads any, the surcharge of a makler and the additive *Risikozuschlag*
  stay what they were. `dyn_prem_add_pp(j)` is the additional premium of year `j`, the premium of the year before times `dyn_rate_year(j)`.
- **Premium under `benefit`.** The sum is given (see below), and the premium is what buys it: `dyn_prem_add_pp(j)` strikes the
  equivalence on the basis `prem` at the age reached, the remaining term and the remaining premium term, solved for the premium:
  `dyn_prem_add_pp(j) (1 - beta - delta) ann_due_prem_fut(j) = dyn_sum_add_pp(j) (dyn_sum_unit_pv(j) + gamma dyn_term_ann_fut(j))`, with
  the loadings of the premium and of the sum as the premium of issue carries them. The level premium of year `k` is the premium of issue
  plus `dyn_prem_extra_pp(k)`, the sum of these over the increases up to `k`; the *Ratenzahlungszuschlag* and the other loads read it as they
  read the premium under `premium`. Under `premium` `dyn_prem_extra_pp(k)` is 0; the two forms give the same level premium algebra, since the
  increments of `dyn_growth` telescope.
- **Additional sum under `premium`.** `dyn_sum_add_pp(j)` strikes the equivalence on the bases `prem` at the age reached, the remaining term and the remaining premium term:
  `dyn_prem_add_pp(j) (1 - beta - delta) ann_due_prem_fut(j) = S (dyn_sum_unit_pv(j) + gamma dyn_term_ann_fut(j))`, with `dyn_sum_unit_pv(j) =
  pv_benefit_fut(j, "prem") / sum_assured()`, `beta = load_admin_prem_eff`, `delta = acq_run_prem_rate`, `gamma = load_admin_sum_eff`. No acquisition cost
  and no makler surcharge is struck on it (**[std]**: the simplest reading, an increase is not new business). `dyn_sum_pp(k)` is the sum of the additional
  sums up to `k`, and `sum_insured_pp(k)` is `sum_assured_pause()` plus it, the sum the benefits, the reserves and the monthly reserve read. The risk surplus's sum at risk adds it too.
  The *Terminbonus* and the bonus basis keep the sum of issue (**[std]**).
- **Additional sum under `benefit`.** `dyn_sum_add_pp(j)` is `sum_assured_pause() dyn_growth(j - 1) dyn_rate_year(j)`: the sum
  of the year before, `sum_assured_pause() dyn_growth(j - 1)`, raised by the rate of the year. The sum insured of year `k` is then
  `sum_assured_pause() dyn_growth(k)`, which `sum_insured_pp(k)` reads through `dyn_sum_pp(k)` as under `premium`. The premium that buys it
  is `dyn_prem_add_pp(j)` (above), so the premium-paying years carry it on the same bases, and the reserve slices of the sum are as under `premium`.
- **Reserve.** Each additional sum is a slice that starts at zero: `dyn_res_prem_pp(j, purpose)` is its net premium, `S unit_pv(j, purpose) / ann_due_prem_fut(j, purpose)`;
  `dyn_credit_pp(k)` adds these to `prem_credit_pp(k)`, and `dyn_res_pp(k, purpose)` adds the slices' prospective reserves
  to `res_net_pp(k, purpose)` for `res` and `surr`, so the Zillmer and the § 169 constructions carry them and `check_res_roll_fwd` closes.
  The Zillmer amount, which belongs to the sum of issue, is not changed.
- **Not changed.** The premium of issue, the pricing equivalence (`prem_equiv_gross_pp`, `check_equivalence`) and the Zillmer amount. No check cell is changed.
- **Neutral.** `dyn_rate` 0 gives `dyn_prem_factor(k)` 1.0, `dyn_prem_extra_pp(k)` 0.0, `dyn_sum_pp(k)` 0.0 and `dyn_res_pp(k, purpose)` 0.0, so no figure
  moves. The shipped points that move are 21 and 24, the only ones with a rate (the form `benefit`, see the head of this section).

### The Bausteine of the dynamic (the riders follow the sum, footnote 120)

**[std], task decision of 2026-11-27 (footnote 120).** Where the dynamic of the sum acts (`dyn_rate` above 0, `dyn_form` `premium` or `benefit`), the riders' contractual amounts rise in the ratio of the main sum. Only the amounts are the riders': `risk_rider_sum`, `accident_rider_sum`, `di_rider_annuity`, `care_rider_annuity` and `survivor_rider_annuity`. The advance `ci_share` is a share of the sum insured and already follows it.

- **Factor.** `rider_sum_factor(k)` is `(sum_assured_pause() + dyn_sum_pp(k)) / sum_assured_pause()`, 1.0 where no dynamic acts or the sum is 0. Each rider's amount in policy year `k` is its contractual amount times this factor.
- **Increase of a rider's amount.** `rider_sum_add_pp(rider, j)` is the contractual amount times `dyn_sum_add_pp(j) / sum_assured_pause()`. Its rise at each increase therefore equals the rise of the main sum, `sum_insured_pp(j)` over `sum_insured_pp(j - 1)`, under both forms.
- **Premium of the increase.** `rider_inc_prem_pp(rider, j)` is `rider_sum_add_pp(rider, j) rider_unit_pv(rider, j) / ann_due_prem_fut(j, prem)`: the equivalence principle at the age reached, over the remaining premium term, on the basis `prem` of the contract, with no loading. The unit present values are first-order: `risk` and the accident share on the deaths within the premium term at `tariff_q_year`; `di` and `care` on the claims within the premium term at their incidences (the care one from `care_annuity_min_age`), each claim paid to the end of the policy and decrementing at the death rate (`rider_ann_claim`); `survivor` on every death of the term, the annuity of the death running on undiminished. Under termfix the death-based riders carry nothing (footnote 74).
- **Collection.** `rider_prem_inst_pp(rider, t)` is the base premium `rider_base_prem_inst_pp` plus `rider_inc_prem_annual_pp(rider, duration(t))` over the instalments, in the months a regular premium falls due and flows. `premiums(t)` now takes `rider_premiums(t, "survivor")` beside the other riders, since the survivors' annuity has a premium only on its increases.
- **Benefits.** `rider_benefit_pp` reads each amount times `rider_sum_factor(duration(t))`. The disability waiver's premium is a share of the contract's instalment and already follows the dynamic, so it is unchanged.
- **Not changed.** The base premiums of the riders (struck on the contractual amounts), the reserves (the riders carry none), the premium of the contract and its equivalence (`check_equivalence`), and the check cells, which read the statement and the premium stream that now contain the increases.
- **Neutral.** `dyn_rate` 0 gives factor 1.0 and no increase premium, so no figure moves. No shipped point insures a rider with an amount, so the shipped figures do not change.

### The cap on the premium pause (`pause_max_m`)

Decision of 2026-11-26 [std], footnote 50 of `product-spec.md`. A contract may use at most `pause_max_m` = 24 months of premium
pause in all (`param_tariff_type.csv`), counting the months used before the valuation date, `pause_m_used_init`, and the months
requested, `pause_m_left`. The months the cap takes out are not a pause; they are carried as a *Beitragsfreistellung*.

- **Run.** `pause_m_run() = max(0, min(pause_m_left(), pause_m_cap() - pause_m_used_init()))` is the pause the frame runs, from
  `duration_m_init()`. `prem_status_raw(t)` ends the pause at `duration_m_init() + pause_m_run()`, and `pause_running()`,
  `pause_benefit_active()` and `pause_reserve_active()` read the run, so every pause cell above sees the capped length.
- **Excess.** `pause_m_excess() = pause_m_left() - pause_m_run()`: the requested months beyond the cap, which equals
  `pause_m_used_init() + pause_m_left() - pause_m_cap()` where that is positive and below `pause_m_left()`. Where the months used
  already reach the cap the whole request is excess.
- **Paid-up from the cap.** Where the excess is positive, `prem_status_raw(t)` returns `paid_up` from the month
  `duration_m_init() + pause_m_run()` on, instead of `paying`, as the arrears of footnote 45 do. The state holds for the rest of the
  term, since a *Beitragsfreistellung* does, unless `reinstate_m` reinstates the contract (`prem_status_mth`, footnote 46).
- **Annual label.** The annual cells read the election of the year the cap falls in: `pause_paid_up_year()` is
  `max(1, ceil((duration_m_init() + pause_m_run()) / 12))`, 0 where no excess runs. `bfz_year()` takes it where `pup_m` is 0
  and the contract is not in arrears, the same convention as `arrears_paid_up_year()`. Where the model point carries its own
  `pup_m` that election is read, and the monthly state still goes paid-up at the cap.
- **Sum.** The paid-up sum is the one the § 165 election buys, `bfz_si_pp()`, from the § 169 value at the election year, so the
  sum and the premium of the excess follow the existing election machinery, including `bfz_min_sum`.
- **Check.** `check_pause_cap()` asserts that run and excess add up to `pause_m_left()`, that neither is negative, and that where a
  pause runs the months used and the run stay within the cap.
- **Neutral.** `pause_m_used_init` 0 and `pause_m_left` at most 24 leave the run equal to the request and the excess 0; no shipped point is
  paused, so the base run is unchanged.

### The premium pause carried by the *Deckungskapital* (`pause_effect` `reserve`)

Decision of 2026-11-26 [std], footnote 49 of `product-spec.md`. The pause runs as under `benefit` (`pause_running()`,
`pause_m_left` months from `duration_m_init()`, `prem_status_mth(t)` paused, no premium flow), but the sum insured and the
term are unchanged: `pause_si_factor()` is 1 and `pause_lost_by_year()` is empty, so `prem_credit_pp(k)` keeps the full
Zillmer credit and `ann_due_prem_pause` is `ann_due_prem_fut`. The net premium stays credited to the reserve.

- **Draw.** `pause_loading_inst_pp(t)` is, per policy, `max(0, prem_annual_charge_pp(duration(t)) - prem_net_level_pp("prem")) / instalments()`
  in a month where `prem_due(t)` and the state is `paused`, 0 otherwise. It is the *Risiko- und Kostenanteil* of the instalment,
  the part of the charge above the net premium, drawn from the *Deckungskapital*.
- **Deficit.** `pause_deficit_end()` runs the monthly recursion `bal = bal x (1 + int_rate("res"))^(1/12) + pause_loading_inst_pp(t)`
  from `t_start()` to the last month, and is the *Fehlbetrag* at the end of the projection. `pause_deficit_pv(k, p)` is its present
  value at the start of year k: `pause_deficit_end() x disc_factor_fwd(k, n - k, p) x` the survival to the maturity, the maturity
  leg of `pv_benefit_fut`. It is 0 in a policy year before the valuation's, `k < k_start()`: the pause runs from the
  valuation date, so the reserve of an earlier year, such as the § 169 value that bought the paid-up sum of an election
  made before the pause (`bfz_si_pp`), does not carry it, and that purchase does not depend on the loadings of the pause,
  which read the paid-up share it decides.
- **Reserves.** `res_net_pp(k, p)` subtracts `pause_deficit_pv(k, p)`, so `res_zill_pp`, `res_min_pp`, `res_pp` and the
  surrender leg carry the reduced maturity. The closing reserve is `sum_assured() - pause_deficit_end()` and the Fackler
  identity of `check_res_roll_fwd` closes unchanged, as the deficit enters only the maturity leg.
- **Maturity.** `maturity_total_pp(t)` is `max(0, gross - setoff_pp(t) - pause_deficit_end())` at the last month, and `benefit_maturity_pp(t)` is that total less the share handed over as an annuity (section "The annuitisation at the Ablauf (*Verrentung*)").
- **Not changed.** The death benefit (`benefit_full_pp`, the death floor), `sum_insured_pp`, the premium, the pricing
  equivalence and `pu_single_prem`. The draws are not a cash flow: `net_cf` and the `premiums` column read no draw, so
  `check_net_cf` is unchanged. No check cell is changed.
- **Limits.** The deficit is computed on the monthly grid and entered on the annual reserve through its present value; the
  Rechnungszins is the reserve's `int_rate("res")`, not a stepped one. Nothing was executed, because there is no shell.
- **Limits.** The factor is set on the first-order premium basis at the valuation year and is applied to the reserve
  bases alike; the monthly lost instalments are placed at the start of their policy year's survival (the annual-grid
  convention of the reserves). Nothing was executed, because there is no shell.

### The Überschussbeteiligung

Declared annually, as a percentage of the *Deckungskapital*, allocated at the period end [S7] [S18]
[S9]:

```
zins_ueberschuss_rate(t) = max( 0, decl_rate(t) − rechnungszins )
surplus_base_pp(t)       = max( res_pp_at(t, "AFT_INT"), 0 )
surplus_credit_pp(t)     = zins_ueberschuss_rate(t) · surplus_base_pp(t)
term_bonus_pp(t+1)       = term_bonus_pp(t) + term_rate(t) · surplus_base_pp(t)
```

**Generations 1942, 1967 and 1987 [std] (task of 2026-11-26).** The *Schlussüberschussanteil* of
these generations is not accrued on the reserve but per completed policy year on the
*Versicherungssumme*, at `term_bonus_ssum_rate` = 0,003 (3 ‰), the item of `param_keyed.csv`; the
other generations keep the rule above, the item being 0 for them in `param_tariff_type.csv`:

```
term_bonus_pp(t+1)       = term_bonus_pp(t) + 0,003 · sum_assured      (generations 1942, 1967, 1987)
```

The `term_rate` row is then not read for these points. The base is the contractual
*Versicherungssumme*, which stays the base after a *Beitragsfreistellung* [std]; the accrual is
paid at the *Ablauf* in full and on death and surrender in the share of footnote 111, and it does not compound.

**The death floor of generations 1942, 1967 and 1987 [std] (task Todesfallmindestleistung, 2026-11-26).** While a
*laufender Beitrag* is paid, the *Todesfallleistung* of these generations is at least 120 % of the *Versicherungssumme*
(`death_floor_ratio` = 1,2, the item of `param_keyed.csv`; 0 for every other generation in `param_tariff_type.csv`).
The *Überschussbeteiligung* is credited **against** the floor: the surplus balances of the death benefit do not add to
the 120 %, they fill it. The rule, in `death_floor_active` (a *laufender Beitrag*: `prem_term_m` ≠ 12 and `prem_pp(k)` > 0,
so an *Einmalbeitrag* never qualifies and a *Beitragsfreistellung* or the years after the *Beitragszahlungsdauer* do not),
is applied in `benefit_full_pp`:

```
benefit_full_pp(t) = max( sum_death + surplus balances(t),  death_floor_ratio · sum_assured )   while death_floor_active
                   = sum_death + surplus balances(t)                                              otherwise
```

The floor is a rule of the **claim** only. `sum_death` (the tariff's and the reserve's death sum, `pv_benefit_fut`,
`res_death_pp`, the premium equivalence) is not raised, so the premium and the reserve are those of the unfloored
guaranteed sum. A floored claim above the guaranteed sum is therefore not priced and not reserved by this model; it is
open whether a guaranteed 120 % should enter the premium and the reserve, and the notes do not decide it. The
`suicide_share` of the first three years still pays the surrender value (the substitution of § 161 VVG) and the floor does not
touch it; the maturity benefit is not floored either.

**The Mindesttodesfallschutz of generations from 2012 on [std] (task Mindesttodesfallschutz ab 2012, 2026-11-27).** For
the generations from 2012 on (`death_min_from_gen` = 2012, the item of `param_tariff_type.csv`; 0 switches it off) the
death benefit of a *laufender Beitrag* is at least the smaller of two amounts, one for each limb of § 20 Abs. 1 Nr. 6
Satz 6 EStG (product-spec.md footnote 1 and footnote 100): half the *Beitragssumme* (`death_min_bsum_share` = 0,5 of
`beitragssumme()`), and the *Deckungskapital* `res_pp(k, "res")` raised by `death_min_res_margin` = 0,10. A benefit that meets
one limb meets the test, so the floor is the minimum of the two, not their maximum. The rule, in `death_min_active` (the
generation test, `prem_term_m` ≠ 12 and `prem_pp(k)` > 0, the premium test of `death_floor_active`) and `death_min_floor_pp`,
is applied in `benefit_full_pp`:

```
death_min_floor_pp(k) = min( 0,5 · beitragssumme(),  1,1 · res_pp(k, "res") )   while death_min_active(k)
                      = 0                                                       otherwise
benefit_full_pp(t)    = max( ..., death_min_floor_pp(duration(t)) )            after the 120 % floor
```

A negative *Deckungskapital* of the *gezillmerte* early years makes the second amount negative, so the floor is then inert,
which is what the statute gives since the second limb is met. The floor is a rule of the claim only, like the death floor of
generations 1942, 1967 and 1987: `sum_death`, the premium equivalence and the reserves (`res_pp`, `res_death_pp`) still read the
guaranteed sum `sum_assured × death_ratio`, so a floored claim is not priced and not reserved. The time profile is flat, as the
task states; the statute lets the second limb count only from the fifth policy year, with the margin falling to zero by the end
of the term, and that is not modelled. The suicide substitution of § 161 VVG (`suicide_share`) and the maturity benefit are not
floored. No check cell reads the floor; `check_net_cf` reconciles the claim through `benefit_death_pp` and is unchanged. Nothing
was run (no shell), so the effect on the shipped points is not measured.

**The risk surplus on the Risikoergebnis [std] (task Risikoüberschuss, 2026-11-27).** Every generation adds a
*Risikoüberschuss* to the interest surplus: a share of the *Risikoergebnis* of the policy year. The share is
75 % for the generations up to 2013 and 90 % for the later ones (`risk_surplus_share_early` = 0,75,
`risk_surplus_share_late` = 0,90 and `risk_surplus_share_to_gen` = 2013, the items of `param_tariff_type.csv`,
read by `risk_surplus_share()`). It replaces the flat 1,0 % of premium that generations 1942, 1967 and 1987
carried under the decision of 2026-11-26: the core has one risk stream, `surplus_risk_pp(k) = surplus_risk_rate(k)
· surplus_risk_base_pp(k)`, and the two cannot both stand. The credit starts in the third policy year
(`risk_surplus_from_year` = 3, unchanged) and is struck on the premium-paying years only.

```
RR(k)  = max(0, q_T(k) − q(k)) · max(0, SD − V^n(k))      the Risikoergebnis per policy, year k (risk_result_pp)
q_T(k) = tariff_q_year(k, "prem")                          the first-order death rate of the premium's bases
q(k)   = mort_rate(12 k)                                   the best-estimate death rate of the year, with the rating
SD     = sum_death()                                       the guaranteed Todesfallleistung
V^n(k) = res_net_pp(k, "res")                              the net reserve at the start of the year, no Zillmer

surplus_risk_pp(k) = share(gen) · RR(k) · (1 − pu_share(k))    for k ≥ 3 while a premium is paid
                     (share(gen) = 0,75 up to generation 2013, 0,90 after; 0 otherwise)
surplus_credit_pp(k) = zins_ueberschuss_rate(k) · surplus_base_pp(k) + surplus_risk_pp(k)
                       + the Grundüberschuss of the next subsection (0 otherwise)
```

The wedge `q_T − q` is the margin the first-order table carries over the best estimate (the *Sicherheitszuschlag*
of `mort_be_factor` = 0,75, on the tariff's own sex or the unisex blend), reduced where the best estimate's
*Risikozuschlag* of `rating_add_rate` is above it. The net sum at risk is taken with the unzillmerte reserve, since the
Zillmer part is an acquisition cost and not a risk of the death. The year is one value: the annual rates and the
reserve at the start of the year, not the monthly path. A negative wedge or a negative sum at risk gives no credit (the floor
is on the result, not on the share). A contract on two lives is not credited, since the result reads the first life's
rates only. The credit is a surplus like any other: it is applied by the contract's *Überschussverwendung* (accumulated
at `ans_rate` under *Ansammlung*, bought as paid-up sum insured under *Bonussystem*, set off under
*Beitragsverrechnung*) and it is included in `surplus_credit_pp` and so in the ledgers `check_surplus_roll_fwd`
reads. It does not enter `term_bonus_pp`, and it is not the MindZV's minimum allocation itself: the statute sets the
allocation from the provision, and the 75 % and 90 % are the model's choice of the level of the share.

**The basic surplus (Grundüberschuss) of generations 1942, 1967 and 1987 [std] (task Grundueberschuss, 2026-11-26).**
These generations add a flat *Grundüberschuss* of 1 ‰ of the *Versicherungssumme* per completed policy year
(`base_surplus_ssum_rate` = 0,001, the item of `param_keyed.csv`; 0 for every other generation in
`param_tariff_type.csv`), credited from the third policy year (`base_surplus_from_year` = 3, the contractual label):

```
base_surplus_pp(k) = base_surplus_ssum_rate · sum_assured      for policy years k ≥ 2 (third policy year on), while a premium
                                                               is paid and the contract is on a laufender Beitrag
                                                               (prem_term_m ≠ 12; an Einmalbeitrag never qualifies)
surplus_credit_pp(k) = surplus_total_pp(k) + base_surplus_pp(k)
```

The gate is the one of the risk surplus: nothing is credited in a *beitragsfreie* year nor after the
*Beitragszahlungsdauer*. The base is the *Versicherungssumme*, the contractual sum, which stays the base after a
*Beitragsfreistellung* [std] - the same reading the *Schlussüberschussanteil* of these generations takes. The credit is
a surplus like the others: it is applied by the contract's *Überschussverwendung* and it is included in `surplus_credit_pp`
and so in the ledgers `check_surplus_roll_fwd` reads. It does not enter `term_bonus_pp`, and it does not move the
guaranteed reserve, which is not touched by any surplus. The rate is a product decision, not a finding: no
source gives a *Grundüberschuss* level for an endowment.

`res_pp_at(t, "AFT_INT")` is the closing guaranteed reserve of policy year `t`, before this year's
surplus is applied. That is a **[std]** reading of a base the wordings state three ways: Gothaer's
"maßgebliches Deckungskapital" is undefined in the wording [S7]; VPV takes the reserve "um ein Jahr mit
dem Rechnungszins abgezinst", i.e. an opening rather than a closing balance [S18]; and die Bayerische
accrues monthly on "das am Anfang des Monats vorhandene DECKUNGSKAPITAL (inklusive eines ggf. fälligen
Beitrags, abzüglich der zum Monatsbeginn fälligen Kosten)" [S9]. On a one-year grid the closing
balance is the natural annual analogue of a monthly accrual over the year, and the difference against
VPV's opening balance is one year's interest on the base. **The `max(0, ·)`
on the base is load-bearing**: the *gezillmerte Deckungskapital* is negative in the early years, and a
positive rate on a negative base would credit a negative surplus (pitfall 3). It follows that a
*gezillmert* contract earns **no** interest surplus in its first years even though § 153 entitlement
runs from inception where the wording grants it from inception [S9] — economically right, because
there is no fund to earn on, and worth saying
because it looks like a bug. **The `max(0, ·)` on the rate** is the other half: in the `nil` scenario the
declared rate is below the guarantee, which the reserve roll-forward still meets in full, so the surplus
is zero and not negative (pitfall 1).

Then the three *Überschussverwendung* systems:

```
ansammlung:           av_sur_pp(k+1)    = av_sur_pp(k) · (1 + ans_rate(k)) + surplus_credit_pp(k)
bonus:                bonus_si_pp(k+1)  = bonus_si_pp(k) + surplus_credit_pp(k) / pu_single_prem(k+1)
beitragsverrechnung:  prem_rebate_pp(k) = min( prem_pp(k), surplus_credit_pp(k-1) )   for k > k_start
                                        = 0                                                  at k = k_start
```

All three are **policy-year** ledgers, and the monthly grid does not subdivide any of them: the
declaration is an annual act.

Under `ansammlung` the surplus compounds at `ans_rate` and raises the maturity benefit; under `bonus`
it buys paid-up insurance at first-order rates, raising the **death** benefit immediately by the full
bonus sum but accumulating only at `rechnungszins`; under `beitragsverrechnung` it reduces the
*Zahlbeitrag* and neither balance grows. Because `ans_rate > rechnungszins` the first gives a higher
maturity benefit and the second a higher death benefit — **exactly the asymmetry [R28] states**, and
the test that distinguishes them (pitfall 15).

### Premium, decrements, benefits and cash flows

The annual amounts, with `k = duration(t)`:

```
prem_pp(k) = prem_gross_level_pp · prem_freq_load        if prem_due(12 k) and not is_paid_up(k)
                   = 0                                      otherwise
prem_paid_pp(k)    = prem_pp(k) − prem_rebate_pp(k)
```

and what is actually collected in a month, on the *Zahlweise*'s own cycle with `r = instalments`:

```
prem_due(t)             = 1{ t mod (12/r) = 0 and duration(t) < prem_term }
prem_charged_inst_pp(t) = prem_pp(k)/r · prem_due(t)
prem_inst_pp(t)         = prem_paid_pp(k)/r    · prem_due(t)
premiums(t)             = prem_inst_pp(t) · pols_if(t)

pols_death(t)      = pols_if(t) · mort_rate_mth(t)
pols_lapse(t)      = pols_if(t) · (1 − mort_rate_mth(t)) · lapse_rate_mth(t)
pols_maturity(t)   = pols_if(t) · (1 − mort_rate_mth(t))    at t = 12n − 1, else 0
pols_if(t+1)       = pols_if(t) − pols_death(t) − pols_lapse(t)   formed as pols_if(t) · (1 − mort_rate_mth(t)) · (1 − lapse_rate_mth(t))

benefit_full_pp(t)     = sum_death + av_sur_close_pp(t) + bonus_si_close_pp(t)
                         + term_bonus_paid_pp(t), at least death_floor_ratio · sum_assured
                         while death_floor_active (generations 1942, 1967, 1987; see "The death floor")
benefit_death_pp(t)    = (1 − suicide_share) · benefit_full_pp(t) + suicide_share · surr_value_pp(t)
                                                            for duration(t) < 3 (months 0–35),
                                                            else benefit_full_pp(t)
benefit_maturity_pp(N) = sum_assured + av_sur_close_pp(N) + bonus_si_close_pp(N)
                         + term_bonus_close_pp(N) + bwr_rate_eff · res_guar_close_pp(N),   N = 12n − 1  (maturity: whole)
surr_value_pp(t)       = 1{surr_gate_open(t)} · max(0, [ res_guar_leg_pp(t)
                         + av_sur_close_pp(t) + term_surr_share · term_bonus_paid_pp(t) ]
                         − acq_open_bal_pp(t))
                         (the open-cost deduction is zero on every point but 20 and 24; the gate is closed, and the value zero, for generations 1942, 1967 and 1987
                         until three annual premiums are paid; see "The surrender gate")

claims(t, "DEATH")    = pols_death(t)    · benefit_death_pp(t)
claims(t, "MATURITY") = pols_maturity(t) · benefit_maturity_pp(t)     (benefit_maturity_pp = maturity_total_pp less the Verrentung, "The annuitisation at the Ablauf")
claims(t, "LAPSE")    = pols_lapse(t)    · surr_value_pp(t)

expenses(t)    = expense_acq_pp_once · 1{t = t_start and duration_init = 0 and sales_channel ≠ direkt and net_tariff = 0 and prem_term_m ≠ 12 and slice_no = 1}
                 + acq_single_prem_rate · beitragssumme · 1{t = t_start and duration_init = 0 and prem_term_m = 12 and net_tariff = 0 and slice_no = 1}
                 + expense_admin_pp_ann/12 · stueck_infl_factor(t) · pols_if(t) · 1{slice_no = 1}   (the Stückkosten, "The per-contract Stückkosten"; the factor, "The Stückkosten inflation")
                 + load_admin_paid_up_res/12 · max(res_pp(k, "res"), 0) · 1{is_paid_up(k)} · pols_if(t)   (k = duration(t); beitragsfreier Vertrag, "The paid-up administration cost")
                 - min(load_admin_paid_up_res/12 · max(res_pp(k, "res"), 0) · 1{is_paid_up(k)}, admin_res_left_pp(t)) · pols_if(t)   (the part met from admin_res_pp_init, decision of 2026-11-26)
                 + load_admin_bonus_si/12 · max(bonus_si_pp(k), 0) · pols_if(t)   (k = duration(t); the Bonussumme, "The bonus administration cost")
                 + load_admin_av_sur/12 · max(av_sur_pp(k), 0) · pols_if(t)   (k = duration(t); the Überschussguthaben, "The accumulated-surplus administration cost")
                 + expense_claim_pp_once · ( pols_death(t) + pols_lapse(t) + pols_maturity(t) )
commissions(t) = comm_init_rate · beitragssumme · 1{t = t_start and duration_init = 0}
                 + comm_renew · prem_charged_inst_pp(t) · pols_if(t)   for k ≥ 1
                 (comm_init_rate = comm_acq_bsum_makler, comm_renew = comm_renew_makler for a makler; 0 for a direkt; 0 for both for a net tariff; else comm_acq_bsum_once, comm_renew_prem_inst)
net_cf(t)      = premiums(t) + reins_recovery(t) + prem_adj_cf(t) − claims(t,"DEATH") − claims(t,"MATURITY") − claims(t,"LAPSE") − claims_partial(t)
                 − expenses(t) − commissions(t) − reins_prem(t) liability_cf(t)= − net_cf(t)   (reinsurance, "The reinsurance of the sum above 250 000 EUR")
```

Four orientations worth naming. **`sum_death` is `sum_assured × death_ratio` and the surplus is added
to it whole** — the *Überschussguthaben*, the bonus sum and the accrued terminal bonus are payable on
death as well as at maturity [S11] [S16], so the two benefits differ only in their guaranteed leg.
**The renewal commission is charged on the instalment of `prem_pp`, not of `prem_paid_pp`**:
under *Beitragsverrechnung* the intermediary is paid on the tariff premium, the surplus offset being a
policyholder rebate. **The renewal commission is paid from the second policy year from issue**,
`k ≥ 1`, the first year's being the initial commission's, so an in-force point pays it from its first
projected month (decision of 2026-11-11). And **every ``*_close_pp`` is the balance standing at the
end of the month of exit**, which is the year's own closing figure in an anniversary month and the previous anniversary's
in the other eleven — the rule stated under *Model scope and conventions*.

`result_cf()` is a `DataFrame` indexed by the **month** `t` (`df.index.name == "t"`), contiguous from
`t_start()` to `proj_len() − 1`, with columns **in this order**:

```
pols_if, premiums, claims_death, claims_maturity, claims_lapse, expenses, commissions, net_cf
```

A ninth column, `liability_cf`, is appended after `net_cf` (and behind it the five result columns of the schema build, below): the library's conventions suite reads it
from the frame to assert `net_cf(t) == −liability_cf(t)`, so a published `liability_cf` cells with no
column would fail there. Every column but `pols_if` is a euro flow and the **flow columns named
above** sum to `net_cf` exactly, which is what `check_net_cf()` asserts. Note the deliberate difference from frlib, where commission sits **inside**
`expenses` and is published beside it too: here `expenses` **excludes** commission, so summing the
columns gives `net_cf` rather than a double count. `result_cf_annual()` sums that frame into policy
years, indexed by the 1-based `policy_year`, with `pols_if` the count at the **start** of the year: a
regrouping of the same numbers and never a second projection, and the view the worked example below is
stated on. `result_surplus()` is a third frame reporting the surplus machinery — `decl_rate`,
`zins_ueberschuss_rate`, `surplus_base_pp`, `surplus_credit_pp`, `res_pp`, `av_sur_pp`,
`term_bonus_pp`, and `surr_value_pp` at that year's **anniversary** — which are state, not cash flow,
and are therefore kept out of `result_cf()`. It is **annual**, and deliberately so: what it publishes
moves once a year, and repeating each value twelve times would invite a reader to think a
*Deckungskapital* accrues through the year. What a mid-year surrender is paid is in `result_cf()`, and
is smaller.

`premiums` is the instalment **collected in the month**, so on an annual *Zahlweise* eleven rows in
twelve carry a zero there. In `result_cf_annual()`, `pols_if` and the annual layer beside it — the
three reserves, the § 169 value, the surplus ledgers, the paid-up purchase, the equivalence — are the
annual model's own numbers; the cash flow columns are not, and are not meant to be: claims fall in the
month of exit and are paid the balances standing at the **last** anniversary, maintenance accrues a
twelfth a month on that month's in-force, and a fractionated *Beitrag* is collected on a block that
has already lost lives.

**The result columns of the schema build.** Behind the columns above, `result_cf()` carries five further columns, in this order: `res_tariff`, `zzr`, `claims_partial`, `claims_rider` and `loan_cf`. They are the result columns the schema of the result tables gives this product class (`docs/vorbau.md`). Four of them are **zero in every month**: no formula computes them yet. The fifth, `loan_cf`, is the interest of the policy loan (section "The policy loan"); it is income and enters `net_cf` and `check_net_cf()` beside `premiums`, through `income_other`. None of the four zero columns enters `claims`, `net_cf`, `liability_cf` or a `check_*` identity, and a sum over the frame's months adds zero for each. `res_tariff`, `zzr`, `claims_partial`, `claims_rider` and `loan_cf` are cells of the core, which holds the result quantities several product classes carry (`docs/core.md`, "The outputs and checks"). `res_tariff` and `zzr` are balances or counts and not flows; how an annual view takes them is settled by the commit that first computes one. The columns the frame had before keep their names and their order.

| Column | The quantity it is to hold; zero until a formula computes it |
|---|---|
| `res_tariff` | The *Deckungskapital* on the tariff's own bases at month t |
| `zzr` | The *Zinszusatzreserve* at month t |
| `claims_partial` | The partial payouts of month t (*Teilauszahlung*, withdrawal, call of capital) |
| `claims_rider` | The benefits of the riders (*Zusatzbausteine*) in month t |
| `loan_cf` | The interest of the policy loan (*Policendarlehen*) collected in month t, income; computed (section "The policy loan") |
| `fees_cf` | The fees of the events (*Gebühren*: *Stundung*, *Zuzahlung*, change of the *Zahlweise*) collected in month t, income; `fees_pp(t)` times `pols_if(t)`, computed (section "The fees of the events (*Gebühren*)") |

### Published identities

Ten `check_*()` cells, each taking no argument, returning a `bool` and carrying a per-argument
residual at `check_*_resid`. **The residual's argument says which clock the identity lives on**: the
three that state an annual identity — the Fackler roll-forward, the surplus ledgers and the § 169
floor — take a policy year `k`; the other seven take a month `t`. The conventions suite calls every one
on every model point.

| Identity | What it asserts |
|---|---|
| `check_net_cf()` | **delib's first ruling.** `net_cf(t)` equals `premiums + loan_cf + fees_cf + prem_adj_cf − claims_death − claims_maturity − claims_lapse − claims_partial − expenses − commissions` (`claims_partial`, the *Barauszahlung* under `surplus_use` = `bar` and the *Direktgutschrift* at each anniversary, footnote 112), rebuilt from `result_cf()`'s own published columns, to `roll_fwd_tol()` times `max(sum_assured(), 1)` |
| `check_pols_roll_fwd()` | `pols_if(t+1) == pols_if(t) − pols_death(t) − pols_lapse(t)` in every **month**, and at `t = 12n − 1` the survivors of that month's mortality are exactly `pols_maturity(12n − 1)` |
| `check_decrement_closure()` | `Σ_t ( pols_death + pols_lapse + pols_maturity ) == pols_if_init()` |
| `check_res_roll_fwd()` | The Fackler recursion on the guaranteed *Deckungskapital*, per **policy year**: `( res_pp(k) + prem_zill_charged(k) ) · (1 + i₁) + bfz_uplift_pp(k) == f · q₁(x(k)) · sum_death + (1 − q₁(x(k))) · res_pp(k+1)`, where `q₁` is the unisex tariff rate and the *Risikozuschlag* `f` loads the death term only. This is the strongest single check in the model: it proves the premium, the first-order mortality, the interest and the prospective formula are mutually consistent |
| `check_surplus_roll_fwd()` | The active surplus vehicle's ledger closes, per **policy year**: `av_sur_pp(k+1) == av_sur_pp(k)·(1 + a(k)) + C(k)` under `ansammlung`, `dauerabkuerzung`, `fonds` and `erlebensbonus` (with `a(k)` the fund's growth under `fonds`), the bonus-purchase identity under `bonus`, and `prem_rebate_pp(k) == min(prem_pp(k), C(k−1))` under `beitragsverrechnung`, with `C(k−1)` read as zero at `k = k_start` |
| `check_surr_floor()` | § 169 Abs. 3, per **policy year**: `res_guar_pp(k) ≥ res_zill_pp(k+1)`, `≥ res_min_pp(k+1)` and `≥ 0`, and the *Rückkaufswert* at that year's anniversary `surr_value_pp(12k + 11) ≥ 0` |
| `check_surr_nonneg()` | The *Rückkaufswert* is non-negative in **every month**. Added with the monthly grid, which quotes one in the eleven months of each policy year the annual grid never priced — months paid on the **last** anniversary's § 169 value, which is a different and smaller number |
| `check_equivalence()` | The first-order pricing equivalence closes, on the derived premium before the generation 1967 women's reduction: `B_eq·(1 − β − δ)·tariff_annuity + Z·ä_s − α·B_eq·m == tariff_benefit_pv + γ·SE·tariff_term_annuity`, `B_eq` = `prem_equiv_gross_pp`, `δ` = `acq_run_prem_rate` (2,5 % for direkt, else 0), `Z·ä_s` the makler's surcharge (zero for every other channel); true without asserting anything where the point states its premium in `prem_gross_level_pp` |
| `check_rechnungszins_cap()`, `check_zillmer_cap()` | The two DeckRV ceilings of the point's generation: `rechnungszins ≤ hoechstrechnungszins()` under § 2 [REG-R14] [REG-R15], and the rate of the zillmer restated on the ceiling's base `≤ zillmer_max()` with `zillmer_amount ≤ zillmer_max · zillmer_cap_base()` under § 4 [R7] [REG-R16]; a makler's 25 ‰ of the *Beitragssumme* is tested against the 35 ‰ of the *Versicherungssumme* of generations 1942, 1967 and 1987 in euros |

The last two are parameter invariants rather than roll-forward identities, and they live here rather
than in a build script because a German model point's generation **is** an assumption: a 4,00 % guarantee
on a 2025 generation is not a stress, it is a data error. On the shipped points `check_rechnungszins_cap()`
is true: each carries the generation of its *Beginnjahr*, the youngest of `deckrv_table.csv` at or before its
`issue_year` (decision of the owner, 2026-11-27), and keeps to that generation's ceiling.

### Processing order

Two loops, one inside the other. The **annual** one runs over `k = k_start() … n − 1` and is exactly
the order the annual-step model ran in; the **monthly** one runs over the twelve months of each policy
year and is what the frame publishes.

**The annual layer**, for policy year `k`:

1. **Open the year.** `x(k) = issue_age + k`; carry in `res_pp(k)`, `av_sur_pp(k)`, `bonus_si_pp(k)`,
   `term_bonus_pp(k)`, `is_paid_up(k)`.
2. **Decide whether a premium is due**: `k < prem_term` **and** not `is_paid_up(k)` — the `m` annual
   premiums fall in `k = 0 … m − 1`. Apply `φ` only where `unterjaehrig_form = unecht`.
3. **Apply the *Beitragsverrechnung* offset**, where elected: last year's declared surplus reduces this
   year's *Zahlbeitrag*, floored at zero. That fixes the year's annual `prem_paid_pp(k)`.
4. **Roll the guaranteed *Deckungskapital* forward** one year on the first-order basis — interest at
   `rechnungszins`, mortality release at the unisex tariff rate `mort_rate_tariff_at_age(x(k))` — to
   `res_pp_at(k, "AFT_INT")`, the closing guaranteed reserve. This is the **allocation-date**
   *Deckungskapital*.
5. **Declare and credit the surplus at the anniversary**: `z(k) = max(0, d(k) − i₁)`, base
   `max(res_pp_at(k, "AFT_INT"), 0)`, credit `C(k)`, and accrue `term_rate(k)` on the same base
   (generations 1942, 1967 and 1987: accrue 3 ‰ of the `sum_assured` instead, see the surplus block).
6. **Apply the surplus** per `surplus_use` — accumulate it, buy bonus sum insured, or carry it forward
   as next year's premium offset.
7. **The *Beitragsfreistellung* election**, where `k = bfz_year − 1`: strike `res_guar_pp(k)`, buy
   `bfz_si_pp`, and test it against `bfz_min_sum` — **below the minimum the election becomes a
   surrender**, and it falls in that policy year's **last month**.
8. **Strike the § 169 value** `res_guar_pp(k)` at the year's end, and roll forward `res_pp(k+1)`,
   `av_sur_pp(k+1)`, `bonus_si_pp(k+1)`, `term_bonus_pp(k+1)`, `is_paid_up(k+1)`.

**The monthly layer**, for `t = t_start() … 12n − 1` with `k = duration(t)`:

1. **Open the month.** Carry in `pols_if(t)`; read the year's annual rates `q(t)` and `w(t)` and the
   monthly rates derived from them, `qᵐ(t)` and `wᵐ(t)`.
2. **Collect the premium instalment in advance**, where `prem_due(t)`:
   `premiums(t) = prem_inst_pp(t) × pols_if(t)`. A life that dies or surrenders later in the month
   **has already paid** that instalment; do not net it again (pitfall 11).
3. **Charge beginning-of-month expenses and commission** on the in-force: one twelfth of the
   maintenance expense, and the renewal commission on the instalment charged. The acquisition expense
   and the initial commission fall in month `t_start()`, and only for a new-business point — as single
   amounts, not twelfths.
4. **End of month, deaths** at the **best-estimate monthly** `qᵐ(t)`: the benefit is the guaranteed
   death sum plus the three surplus balances **standing at the end of that month**, with the § 161
   substitution of the *Rückkaufswert* on the suicide share for `duration(t) < 3` — the first
   thirty-six months.
5. **End of month, maturity or surrender.** At `t = 12n − 1` the survivors of that month's mortality
   mature and take the *Erlebensfallleistung*; the projection stops. Otherwise `wᵐ(t)` applies to the
   survivors of mortality and pays `surr_value_pp(t)`, on the § 169 value standing at the **last**
   anniversary.
6. **Roll forward** `pols_if(t+1)`.

The two layers meet at the anniversary, month `12k + 11`: the annual layer's step 5 credit and step 8
value are the balances the monthly layer's steps 4 and 5 pay in that month and in no other.

The annual layer's step order is the one thing a reader should check first. The surplus is declared on
the reserve **after** the year's interest, so a policy dying **at the anniversary** closing policy year
`k` receives that year's declared surplus — which follows the sources, the allocation being made at the
*Bilanzstichtag* to the contracts then in force [S9], and is the generous reading. A policy dying in
any of that year's other eleven months does **not**, and that is the conversion's own decision, stated
under *Model scope and conventions*: the declaration has not happened yet, so the balances standing are
the last anniversary's.

### Known modeling pitfalls

These are the specific ways an implementation of *this* product looks right and is wrong. Each one is
a test in `tests/test_kapitallebensversicherung_de.py`.

1. **Adding the declared rate on top of the guarantee.** The ***laufende Verzinsung*** **is** the
   *Garantieverzinsung* plus the *laufende Zinsüberschussbeteiligung* [REG-R53], so a declared 2,70 %
   on a 1,00 % guarantee is a **1,70 pp** surplus credit and not 2,70 pp on top of 1,00 pp. Assert
   `zins_ueberschuss_rate(k) == max(0, decl_rate(k) − rechnungszins)` in every policy year, and that on the
   `nil` scenario it is exactly 0 while the reserve still rolls forward at the full `rechnungszins`.
2. **Applying the surplus rate to the sum insured or to the premium.** The base is the
   ***Deckungskapital* at the allocation date** [S3]. Assert
   `surplus_credit_pp(k) == zins_ueberschuss_rate(k) · max(res_pp_at(k, "AFT_INT"), 0)` and that
   `surplus_credit_pp` is invariant to `sum_assured` **once the reserve is held fixed** — the quickest
   way to catch a `× sum_assured` where a `× res_pp` belongs.
3. **Crediting surplus on an un-floored negative reserve.** The *gezillmerte Deckungskapital* is
   negative at issue [R28]. Assert `surplus_base_pp(k) ≥ 0` in every policy year and that
   `surplus_credit_pp(k) - base_surplus_pp(k) == 0` wherever `res_pp_at(k, "AFT_INT") < 0` (the *Grundüberschuss*
   of generations 1942, 1967 and 1987 is on the sum insured, not on the reserve, and is exempt from the guard). **On the shipped 25 ‰ basis
   that set is empty**, because the base is the *closing* reserve and it is positive from policy year
   1 — so the assertion holds vacuously on every shipped model point, and it is stated here as what
   it is: a guard against a parameter this run does not use (the pre-2015 40 ‰ ceiling, or a long
   term with a short *Beitragszahlungsdauer*), not a behaviour the base run exhibits. The test should
   therefore also assert the guard directly, by evaluating the credit against a negative base.
   **Entitlement from inception [S9] does not mean a positive credit from inception.**
4. **Implementing one reserve where the product has three.** `res_zill_pp` is what the insurer
   reserves, `res_min_pp` is the § 169 Abs. 3 floor and **normally binds**, and `res_guar_pp` is their
   maximum and what the customer gets. Assert `res_guar_pp(k) ≥ res_zill_pp(k+1)` and `≥ res_min_pp(k+1)`
   in every policy year, that the floor is **strictly** binding at some duration on the anchor cell, and
   that on model point 13 (`zillmer_on = 0`) all three coincide.
5. **Conflating the § 169 five-year spreading with the § 4 DeckRV 25 ‰ cap.** § 169 Abs. 3 VVG fixes
   **how** the acquisition cost is spread for the surrender floor — a floor on the **value** — while
   § 4 DeckRV fixes **how much** may be zillmered at all — a cap on the **charge** [R2] [R7] [REG-R16]
   [REG-R28] (gap 5). Assert `check_zillmer_cap()` against the generation's ceiling **and**
   `check_surr_floor()` against the five-year schedule, separately.
6. **Deducting the *Stornoabzug* from the *Überschussguthaben*.** Debeka's published deduction is a
   percentage of the *Deckungskapital* [S3] [R30]. Assert
   `surr_value_pp(t) − av_sur_close_pp(t) == res_guar_close_pp(t) · (1 − stornoabzug_rate(duration(t)))` in
   **every month** of the base run, so the accumulated surplus passes through undeducted. For generations
   1994 to 2007 the left side equals `res_guar_leg_pp(t)` (the risk-capital deduction of section "The
   Stornoabzug on the risk capital", floored at zero) in place of the percentage on the right; the surplus
   passes through undeducted in both. For generations 1942, 1967 and 1987 it is `res_guar_leg_pp(t)` of section
   "The Stornoabzug on the outstanding premiums" (2 % of the instalments still outstanding, floored at zero).
   For the tariff `sterbegeld` the left side equals `res_guar_leg_pp(t)` of section "The fixed Stornoabzug of the
   tariff sterbegeld" (the guaranteed value less 50 euro, floored at zero) in place of the percentage on the right.
   On points 20 and 24,
   which carry an open acquisition cost, the identity holds only before the open-cost leg `− acq_open_bal_pp(t)`
   (floored at zero) is applied; that leg is not a *Stornoabzug* and must be asserted on its own, not folded
   into the Stornoabzug band. Note
   that the deduction band is a **policy-year** band and steps on the anniversary while the value it
   bites on is the one standing at the end of the month.
7. **Paying nil on a suicide inside the three-year window.** § 161 VVG makes the insurer
   *leistungsfrei* **and** obliges it to pay the *Rückkaufswert* including *Überschussanteile* under
   § 169 [R4] [REG-R26]: the German rule is a **benefit substitution**, not a forfeiture, unlike art.
   L. 132-7 of the French code. Assert
   `benefit_death_pp(t) == 0.98 · benefit_full_pp(t) + 0.02 · surr_value_pp(t)` for `duration(t) < 3`
   — policy years 1 to 3, the first **thirty-six months**, the window being measured in whole years so
   that its boundary falls on an anniversary — and `== benefit_full_pp(t)` from month 36, and that
   `benefit_death_pp(0) > 0` even where `surr_value_pp(0)` is nil, which on a *gezillmert* contract it
   is through the whole first policy year.
8. **Offering *Beitragsfreistellung* without the *Mindestversicherungsleistung* test.** § 165 VVG makes
   the election a **surrender** where the minimum is not reached [R3]. Assert that model point 11
   (`pup_m = 121`, `bfz_year() = 10`) continues in force to `proj_len() − 1` with `prem_paid_pp(k) == 0` from `k = 10`
   — the election falls at the end of policy year 10, `k` = 9, month 119 — and that model point 12
   (`pup_m = 37`, `bfz_year() = 3`, small sum) instead **terminates in month 35** with a `claims_lapse` payment and
   nothing thereafter. That month, and not the first month of the election year, is where
   `lapse_rate_mth` places the statutory 1.0: the election falls at the end of a *Versicherungsperiode*
   and spreading an annual 1.0 geometrically would empty the cohort eleven months early.
9. **Removing the paid-up policy from `pols_if`.** *Beitragsfreistellung* keeps the contract alive with
   a reduced sum insured [R3] [S7]; only a *Kündigung* removes it. Assert `pols_if(t)` is unaffected by
   `pup_m` on model point 11 relative to the anchor, while `prem_paid_pp` and
   `benefit_maturity_pp` both fall.
10. **Calibrating the surrender decrement to GDV's headline *Stornoquote*.** The GDV publishes one
    figure, "Die Stornoquote (Anzahl) stieg im Jahr 2023 leicht auf 2,56 % (Vorjahr: 2,51 %)" [R20]:
    a **count** measure over all German life business, not a surrender rate, not endowment-specific
    and not split by duration. It is the wrong quantity in three ways at once, and duration is the one
    that bites hardest — BaFin's finding is that lapse is concentrated "speziell in den ersten Jahren
    nach Vertragsabschluss" [R18], which no single annual average can express. Assert that
    `lapse_rate` comes from `lapse_table.csv`, that it is the **annual** rate of the policy year and is
    flat across its twelve months, that twelve of `lapse_rate_mth` compound back to it exactly, and
    that its provenance column says [std], not [R20].
11. **Double-counting the premium-cessation rule.** Premiums are in advance and decrements are at the
    period end, so a decedent has already paid the year's premium. The rule behind this is contract
    termination, not a special clause: in the ordinary endowment the death payment ends the contract
    ("Mit der Auszahlung endet der Vertrag") and no further premium can fall due [S7] § 3 I (5). The
    express stipulation "Bei Tod der versicherten Person vor dem Ablauftermin werden keine Beiträge
    mehr fällig" belongs to the *Termfixversicherung* [S7] § 3 II, where the benefit is payable at the
    fixed date irrespective of survival and the contract does **not** end on death — the one variant
    where premium cessation has to be said. Assert
    `premiums(t) == prem_inst_pp(t) · pols_if(t)` with **no** `(1 − qᵐ)` factor. The finer grid narrows
    the error — 0,15 € in month 0 against 1,80 € in the first policy year on the annual grid — without
    removing the trap: there are now twelve times as many chances to apply it.
12. **Letting the *Risikozuschlag* reach the wrong quantity.** `rating_factor` scales the first-order
    mortality in the **death** leg of the pricing only [R5]. Assert that `benefit_death_pp` is invariant
    to `rating_factor`, that `mort_rate(t)` (the best estimate) is invariant to it, and that
    `prem_gross_level_pp` rises with it.
13. **Using one mortality table as if it were prudent for both legs.** The direction of prudence forks:
    a death benefit wants mortality assumed **higher** than expected, a survival benefit **lower**
    [REG-R47] [REG-R48]. The model uses one first-order table for both and says so; assert that the
    single table is in fact used for both legs, so the compromise stays visible.
14. **Crossing the first- and second-order bases.** `mort_rate_tariff_at_age` prices and reserves, on the
    unisex blend; `mort_rate_base` is this policy's own sex-specific table rate and `mort_rate`
    projects. Assert `mort_rate(t) == mort_rate_base(t) · mort_be_factor` with
    `mort_be_factor = 0.75`, that `res_pp` is invariant to `mort_be_factor`, and that `pols_death`
    moves with it. A model that reserves on the best estimate has thrown away the *Sicherheitszuschlag*
    that is the source of the *Risikoüberschuss* [REG-R47].
15. **Expecting the two surplus systems to give the same benefits.** "Compared with the *Bonussystem*,
    the *verzinsliche Ansammlung* leads to a higher payment at maturity, while the *Bonussystem*
    produces higher death benefits" [R28]. Assert exactly that between model point 1 (`ansammlung`) and
    model point 8 (`bonus`). It holds because `ans_rate > rechnungszins`, and a model that sets them
    equal fails it — correctly.
16. **Treating the *Zahlbeitrag* as guaranteed.** Under *Beitragsverrechnung* the policyholder pays the
    *Bruttobeitrag* less a **discretionary** surplus offset, withdrawable without invoking § 163 VVG at
    all [REG-R27] [REG-R53]. Assert on model point 9 that `prem_paid_pp(t) < prem_pp(t)` while
    surplus is being declared, that `prem_pp(t)` is unchanged from the anchor, and that on the
    `nil` scenario the offset is zero and the two coincide.
17. **Letting `sex` into the premium.** Unisex since 21 December 2012 [REG-R34]; the rule applies to the
    generations from 2013 on, and a generation before 2013 is priced on the own sex by `mort_tariff_unisex` = 0
    (decision of 2026-11-26), so the test below holds for the generations from 2013 on only (a woman of generation 1967 also pays the flat 1,5 % reduction, which is no sex rule but a price concession on the derived premium). Assert that
    `prem_gross_level_pp` is identical for two otherwise-identical model points differing only in `sex`
    (points 1 and 7 both price at 2 004,0420 €), while `mort_rate` differs. This is why the pricing
    reads `mort_rate_tariff_at_age`, the fixed unisex portfolio blend — itself **[std]** — and not
    `mort_rate_base`, which is the table's rate on the policy's own sex; reading one where the other belongs is silent,
    and it moved the anchor's premium by 9,15 € when it was first written that way.
18. **Running past the *Ablauf*, or letting a final-year surrender collide with the maturity.**
    `proj_len() = 12 · policy_term` is the frame's **exclusive** end, so the last row is
    `t = proj_len() − 1` and there is no `t = proj_len()` row. `lapse_rate` is 0 through the whole last
    **policy year** **[std]**,
    so the survivors of that last month's mortality all leave as a maturity — and unlike a term product
    the two exits do **not** pay the same thing, a surrender paying the § 169 value and a maturity the
    sum insured plus surplus, so this is a real payment decision. Assert
    `lapse_rate(t) == 0` through months `12(n − 1) … 12n − 1`,
    `pols_maturity(12n − 1) == pols_if(12n − 1) · (1 − mort_rate_mth(12n − 1))`, and closure to 1e-12.

---

## Policyholder behaviour modelling

All formulas are **[std]**; no German calibration evidence exists for any of them.

- **Base surrender.** The duration table above: shape driven by the tax thresholds — twelve years and
  age 60 or 62 [R10] [REG-R45] — levels unsourced. The anchor cell's *Ablauf* at attained age 62 makes
  the two thresholds coincide, which is why a German buyer is sold that term and why the surrender rate
  collapses in the run-up to it.
- **The *Beitragsfreistellung* election is deterministic** — a model-point column, not a decrement.
  The corpus establishes the right in full [R3] and gives **no take-up rate at all**, and the one
  aggregate that would bear on it mixes the paid-up route in with surrenders and cannot be split [R20].
  Modelling it as a scheduled election keeps the unsourced number out of the base run; what that costs
  is stated — a real book converts a material, duration-dependent share to *beitragsfrei*, and this
  model shows that path only where a model point elects it.
- **Two dynamic modules, both [std], specified and not built.** *Premium-shock lapse* would be inert on
  the base contract, whose *Bruttobeitrag* is level, but live under *Beitragsverrechnung*, where a fall
  in the declared rate raises the *Zahlbeitrag*: `M_shock(k) = 1 + β_shock · max(0,
  prem_paid_pp(k)/prem_paid_pp(k−1) − 1 − g0)` on the **annual** *Zahlbeitrag* of consecutive policy
  years, `g0 = 0.05`, `β_shock = 1.5`, base run `β_shock = 0`.
  *Rate-gap lapse* keys on the gap between the declared rate and what is available elsewhere:
  `lapse_add(k) = a · max(0, ref_rate − decl_rate(k) − tol)`, `a = 3.0`, `tol = 0.5 pp`, `ref_rate = 0.03`,
  base run `a = 0`. Both compare **annual** declarations, which is what they are
  about; neither becomes a monthly comparison. **No German calibration of any of these numbers exists in the
  corpus**, which is why neither is built. **Selective lapsation is not modelled** either: surrenders on
  an endowment are wealth- and tax-driven rather than health-driven.
- **What the model deliberately does not do.** No premium-default path (§§ 37/38 VVG unresearched, gap
  20); no dynamic *Beitragsverrechnung* take-up; and the *Widerruf* of § 152 VVG is a task decision of 2026-11-27 (1 % in
  the first month, section "The Widerruf in the first month"), its statutory measure of the refund not researched; and
  no management action on the declared rate — the rate is a scenario, and the RfB and its
  *Schlussüberschussanteilfonds* [REG-R54] that would smooth it are outside this model.

---

## Worked example

**Status of the figures (2026-11-26).** The anchor is a non-smoker (`N`) of generation 2025, so from the smoker split
of the same date (see "Generations from 2008 split by smoker status") its death table is `dav2008t_nr_proxy`, not
`dav2008t_proxy`: `q_NR(M, 37) = 0,00096`, `q_NR(F, 37) = 0,000717030804`, the unisex tariff rate at 37
`0,65 · 0,00096 + 0,35 · 0,000717030804 = 0,000874960781` and the best estimate `mort_rate(0) = 0,00096 · 0,75 = 0,00072`.
Every figure of the worked example that depends on a mortality rate, the premium, the reserves, the surplus and the
annual table, was computed on `dav2008t_proxy` and is **not recomputed** on the NR table; they are stale until the
model is run again. The unisex blend of the
tariff rate has moved from a male share of ½ to 0,65 (`unisex_mix_male`, 0,6 plus a 5-point Sicherheitszuschlag). The blend's value at age 37 is
updated above, but **the numbers below that depend on the blend were computed at ½ and have not been
recomputed**: the equivalence premium (2 004,0420 €), the reserves and the Fackler check, the surplus and the
annual table. They stay as written until the model is run again, and they are not the model's output at 0,65.

**Configuration.** Model point 1, the anchor cell of `model_point_table.csv`: `policy_id`
`DE-KLV-0001`; `sex` **M**; `smoker` **N**; `issue_year` **2027**; `issue_age` **37**;
`duration_m_init` **0**, so `t_start() = 0` and the projection opens at issue; `pols_if_init` **1.0**;
`policy_term_m` **300**, so `proj_len_y() = 25` and `proj_len() = 300`, the frame is `t` = 0 … 299
**months** and the annual table below — the monthly frame summed into policy years — is the
**entire** projection, with the
*Ablauf* at attained age **62** — the age the half-income tax rule requires for a contract concluded
after 31 December 2011 [R10] [REG-R45]; `prem_term_m` **300**, the full term, so the contract is
premium-paying to the *Ablauf*; `sum_assured` **50,000.00 EUR**; `death_ratio` **1.00**, so the
guaranteed death sum equals the guaranteed survival sum and the contract is the *gemischte Versicherung
auf den Todes- und Erlebensfall* proper; `prem_freq` **annual** and `unterjaehrig_form` **unecht**, so
`prem_freq_load = 1.000` and the *Ratenzahlungszuschlag* is inert; `rechnungszins` **1.00%**, the
*Höchstrechnungszins* for new business written from 1 January 2025 [R7] [REG-R15]; `zillmer_on` **1**;
`surplus_use` **`ansammlung`**; `scenario_id` **`base`**; `rating_factor`
**1.00**; `av_sur_pp_init` **0.00**; `bonus_si_init` **0.00**; `term_bonus_pp_init` **0.00**;
`pup_m` **0**, so no *Beitragsfreistellung* is elected. The *Bruttobeitrag* is **not** a model point column: it is derived
by the equivalence principle above and reported in the table, because **no German endowment premium
rate table is public, for any carrier** (gap 16).

**Assumptions, each tagged.** *First order.* Interest `i₁ = 1.00%` [R7] [R15] [REG-R14] [REG-R15].
Mortality `q(M, x) = 0.00022 + b_M · 1.10^x`, the table `dav2008t_proxy` (for this non-smoker anchor from the smoker split the table `dav2008t_nr_proxy`, 0,8 of it, see the status above), `b_M` fixed by the anchor
`q(M, 37) = 0.0012` **[std]**, standing in for **DAV 2008 T**, which is not
public and is not shipped [R14] [REG-R47] [REG-R48]; the tariff prices and reserves on the **unisex
blend** `mort_rate_tariff_at_age(37) = 0.65 · 0.001200 + 0.35 · 0.000896288505 = 0.001093700977` (the `dav2008t_proxy` figure, before the smoker split; on the unrounded rates; it was 0.001078515402 at a male share of 0.6 and 0.001048144252 at a male share of ½) **[std]**
[REG-R34], and the anchor cell's own decrement is `mort_rate(0) = 0.001200 × 0.75 = 0.000900` (before the smoker split; `0.00072` on the NR table). *Zillmersatz* `load_acq_bsum_once = 25 ‰` of the
*Beitragssumme* — the § 4 DeckRV ceiling [R7] [REG-R16], the level **[std]**. Premium loading
`load_admin_prem_inst = 3.0%` of the *Bruttobeitrag* over the *Beitragszahlungsdauer* — the form is the one the
corpus establishes [R28], the level **[std]**. Sum loading `load_admin_sum_ann = 1.5 ‰` of the
*Versicherungssumme* p.a. over the *Versicherungsdauer* — **the form itself is not established** (gap
17) and both form and level are **[std]**. *Ratenzahlungszuschlag* `prem_freq_load = 1.000` on the
annual mode [R28].

*Insurer-discretionary.* Declared *laufende Verzinsung* `decl_rate = 2.70%` p.a. level — Allianz's
**2025** declaration for its combined classic life-and-annuity book as reported by the trade press
[R26], the nearest thing in the corpus to a manufacturer figure touching an endowment book, the
level-forever assumption **[std]**; hence `zins_ueberschuss_rate = max(0, 2.70% − 1.00%) = 1.70%`, **derived and
never added on top of the guarantee** [REG-R53]. *Schlussüberschussanteilsatz* `term_rate = 0.40%` p.a.
of the *Deckungskapital*, accrued and paid at the *Ablauf* in full and on death and surrender from a third of the term
on (at most ten years, then pro rata; `term_surr_share = 1`, footnote 111) — **[std]**, no rate of any kind having been established (gap 1).
*Ansammlungszinssatz* `ans_rate` = *Gesamtverzinsung* less 0.20 pp, never below the *Rechnungszins* (2.90 % on the base path, decision of 2026-11-27, section "The Ansammlungszins") — **[std]**. *Stornoabzug*
`stornoabzug_rate` 10% of the guaranteed value in policy years 1–5, 7.5% in 6–10, 5% in 11–15 and 2.5% from
16 — **[std]**, against three observed carrier schedules on three incompatible bases: 0–20 % of the
*Deckungskapital*, decaying to nil over the last ten years, at Debeka and under collective action
after a BGH remittal [S3] [R22] [R30]; 50 € + 0,15 % of premiums paid times the years remaining at die
Bayerische [S9]; and 100 € + 0,2 % of the gap between sum insured and *Rückkaufswert* at VPV [S18]. *Bewertungsreserven* `bwr_rate = 0.00%` —
**[std]** [R1] [R8] [REG-R9].

*Second order.* Mortality `mort_rate(t) = mort_rate_base(t) × 0.75` on the table's rate for this
policy's own sex, `mort_be_factor = 0.75` **[std]**
— a 33 % first-order safety loading, whose systematic release is the *Risikoüberschuss* [REG-R47].
Surrender `lapse_rate` 5.0% in policy years 1–2, 3.5% in 3–8, 2.0% in 9–11, **6.0% in policy year 12**
— the twelve-year tax threshold [R10] [REG-R45] — 2.5% from policy year 13, and **0 through the whole
of policy year 25**, the *Ablauf* year — all **[std]** and all **annual**, no endowment-specific or
duration-specific German lapse rate having been established (gap 10); the schedule is keyed by the
1-based `policy_year(t) = duration(t) + 1`, and each annual rate is spread to the month at
`1 − (1 − w)^(1/12)` **[std]**.
Suicide share `suicide_share = 0.02` for policy years 1 to 3, with the
*Rückkaufswert* substituted for the sum insured on that share [R4] [REG-R26] — the **first
thirty-six months** on the monthly frame, the window being measured in whole years so that its
boundary falls on an anniversary — the share **[std]**.
Expenses **[std]** throughout: `expense_acq_pp_once = 300.00 EUR` at issue, `comm_acq_bsum_once = 2.5%` of the
*Beitragssumme* at issue — set at the 25 ‰ *zillmering* ceiling [R7], which does not cap commission
[R29], and with **no carrier commission rate established anywhere in the corpus** — `expense_admin_pp_ann = 45.00 EUR` per in-force policy p.a. inflating at `expense_infl = 2.0%` p.a., capped at 3 % and flat from policy year 20 (footnote 102),
`comm_renew_prem_inst = 1.5%` of the *Bruttobeitrag* from year 2, and `expense_claim_pp_once = 120.00 EUR` per
death, maturity or surrender claim. No behaviour modules: `β_shock = 0`, `a = 0`.

All amounts in euros; `pols_if` to six decimals, cash flows and balances to the cent. Totals are summed
**at full precision and then rounded**, not summed from the rounded cells.

**The derived tariff.** The equivalence gives a *Bruttobeitrag* of **2 004,04 €** a year, a
*Beitragssumme* of **50 101,05 €**, `zillmer_amount` **1 252,53 €**, `prem_net_level_pp`
**1 811,15 €** and `prem_zill_pp` **1 868,92 €**, on `tariff_death_pv` = 3 611,698493 €,
`tariff_maturity_pv` = 35 655,282574 € and `tariff_annuity` = `tariff_term_annuity` = 21,680698 —
the two annuities coinciding because the *Beitragszahlungsdauer* is the whole
*Versicherungsdauer*.

### The projection, policy year by policy year

Transcribed from `KLV_DE_S.Projection[1].result_cf_annual()`, the monthly frame summed into policy
years. `pols_if` is the count at the **start** of the policy year — the number the annual-step model
carried on the same row, unchanged by the conversion; every other column is that year's euro flow.
`expenses` **excludes** commission, so the six flow columns sum to `net_cf` exactly. The table is the
whole contract, policy years 1 to 25.

| policy year | age | pols_if | premiums | claims_death | claims_maturity | claims_lapse | expenses | commissions | net_cf |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 37 | 1.000000 | 2,004.04 | 43.08 | 0.00 | 2.88 | 350.04 | 1,252.53 | 355.51 |
| 2 | 38 | 0.949145 | 1,902.13 | 44.26 | 0.00 | 40.88 | 48.34 | 28.53 | 1,740.12 |
| 3 | 39 | 0.900810 | 1,805.26 | 45.90 | 0.00 | 86.60 | 45.37 | 27.08 | 1,600.31 |
| 4 | 40 | 0.868365 | 1,740.24 | 49.00 | 0.00 | 142.18 | 44.54 | 26.10 | 1,478.42 |
| 5 | 41 | 0.837014 | 1,677.41 | 51.41 | 0.00 | 195.02 | 43.73 | 25.16 | 1,362.09 |
| 6 | 42 | 0.806716 | 1,616.69 | 54.04 | 0.00 | 251.21 | 42.92 | 24.25 | 1,244.28 |
| 7 | 43 | 0.777431 | 1,558.00 | 56.89 | 0.00 | 293.79 | 42.13 | 23.37 | 1,141.82 |
| 8 | 44 | 0.749121 | 1,501.27 | 60.00 | 0.00 | 334.28 | 41.35 | 22.52 | 1,043.11 |
| 9 | 45 | 0.721747 | 1,446.41 | 63.83 | 0.00 | 213.02 | 39.55 | 21.70 | 1,108.31 |
| 10 | 46 | 0.706081 | 1,415.02 | 68.58 | 0.00 | 237.51 | 39.44 | 21.23 | 1,048.26 |
| 11 | 47 | 0.690646 | 1,384.08 | 73.79 | 0.00 | 268.03 | 39.33 | 20.76 | 982.18 |
| 12 | 48 | 0.675431 | 1,353.59 | 78.01 | 0.00 | 876.44 | 41.74 | 20.30 | 337.10 |
| 13 | 49 | 0.633469 | 1,269.50 | 82.09 | 0.00 | 378.76 | 37.78 | 19.04 | 751.83 |
| 14 | 50 | 0.616105 | 1,234.70 | 88.23 | 0.00 | 404.57 | 37.45 | 18.52 | 685.93 |
| 15 | 51 | 0.599079 | 1,200.58 | 94.94 | 0.00 | 429.56 | 37.12 | 18.01 | 620.96 |
| 16 | 52 | 0.582376 | 1,167.11 | 102.28 | 0.00 | 464.10 | 36.78 | 17.51 | 546.44 |
| 17 | 53 | 0.565979 | 1,134.25 | 110.30 | 0.00 | 487.85 | 36.44 | 17.01 | 482.64 |
| 18 | 54 | 0.549875 | 1,101.97 | 119.08 | 0.00 | 510.74 | 36.09 | 16.53 | 419.54 |
| 19 | 55 | 0.534048 | 1,070.25 | 128.67 | 0.00 | 532.76 | 35.73 | 16.05 | 357.04 |
| 20 | 56 | 0.518483 | 1,039.06 | 139.15 | 0.00 | 553.89 | 35.37 | 15.59 | 295.07 |
| 21 | 57 | 0.503165 | 1,008.36 | 150.61 | 0.00 | 574.14 | 34.99 | 15.13 | 233.50 |
| 22 | 58 | 0.488079 | 978.13 | 163.12 | 0.00 | 593.48 | 34.61 | 14.67 | 172.25 |
| 23 | 59 | 0.473210 | 948.33 | 176.78 | 0.00 | 611.91 | 34.21 | 14.22 | 111.21 |
| 24 | 60 | 0.458543 | 918.94 | 191.69 | 0.00 | 629.39 | 33.80 | 13.78 | 50.28 |
| 25 | 61 | 0.444064 | 889.92 | 210.36 | 28,750.90 | 0.00 | 85.32 | 13.35 | -28,170.01 |
| **Total** | | **16.648981** | **33,365.26** | **2,446.09** | **28,750.90** | **9,112.99** | **1,334.17** | **1,722.94** | **-10,001.84** |

**The Total row is summed at full precision and then rounded, not summed from the rounded cells
above it**, and on this cell the two differ. Adding the printed column gives 33,365.24 for
`premiums` against 33,365.26 and −10,001.81 for `net_cf`
against −10,001.84 — the accumulation of twenty-five roundings of at most half a cent each.
`pols_if` behaves the same way: 16.648981 at full precision against 16.648982 from the printed
column. The other columns agree to the cent. Where a reader needs the totals to reconcile with
the printed cells rather than with the model, it is the printed cells that are the approximation.

### The first policy year, month by month

The view the annual grid could not show, from `result_cf()`. Month 0 collects the whole year's
*Beitrag* — this cell is an annual payer — and bears the acquisition expense and the initial
commission; the other eleven collect nothing, carry a death claim and a twelfth of the maintenance
expense, and **pay a surrender nothing guaranteed**: the § 169 value standing before the first
anniversary is the one struck at issue, which on a *gezillmert* contract is zero. Only month 11
carries a surrender claim at all.

| t | pols_if | premiums | claims_death | claims_lapse | expenses | commissions | net_cf |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1.000000 | 2,004.04 | 3.68 | 0.00 | 304.27 | 1,252.53 | 443.57 |
| 1 | 0.995660 | 0.00 | 3.66 | 0.00 | 4.25 | 0.00 | -7.91 |
| 2 | 0.991339 | 0.00 | 3.64 | 0.00 | 4.23 | 0.00 | -7.88 |
| 3 | 0.987036 | 0.00 | 3.63 | 0.00 | 4.22 | 0.00 | -7.84 |
| 4 | 0.982753 | 0.00 | 3.61 | 0.00 | 4.20 | 0.00 | -7.81 |
| 5 | 0.978487 | 0.00 | 3.60 | 0.00 | 4.18 | 0.00 | -7.78 |
| 6 | 0.974241 | 0.00 | 3.58 | 0.00 | 4.16 | 0.00 | -7.74 |
| 7 | 0.970012 | 0.00 | 3.57 | 0.00 | 4.14 | 0.00 | -7.71 |
| 8 | 0.965803 | 0.00 | 3.55 | 0.00 | 4.12 | 0.00 | -7.68 |
| 9 | 0.961611 | 0.00 | 3.54 | 0.00 | 4.11 | 0.00 | -7.64 |
| 10 | 0.957438 | 0.00 | 3.52 | 0.00 | 4.09 | 0.00 | -7.61 |
| 11 | 0.953282 | 0.00 | 3.51 | 2.88 | 4.07 | 0.00 | -10.46 |
| **Year 1** | 1.000000 | **2,004.04** | **43.08** | **2.88** | **350.04** | **1,252.53** | **355.51** |

The shape is worth naming. The first policy year very nearly washes — **+355,51 €** — the *Beitrag*
of 2 004,04 € almost exactly meeting the initial commission of 1 252,53 € plus the 300 €
acquisition expense, so **the new-business strain of a *gezillmert* German endowment is in the
reserve and not in the cash flow**: the *Deckungskapital* opens at −1 252,53 €. The margin then
runs near a thousand euros a year and decays with the cohort, dipping visibly in policy year 12 —
337,10 € against 982,18 € — where the surrender rate spikes to 6,0 % at the twelve-year tax
threshold. The last year is a single outflow of **−28 170,01 €**.

### The state behind it

The same projection's *Deckungskapital*, its surplus and what a surrender would pay, at ten
durations, from `result_surplus()`. `res_pp(t)` is the guaranteed reserve at the **start** of
year `t`; `surplus_base_pp(t)` is the same reserve at the **end** of that year, which is the
*Deckungskapital* at the allocation date; `surr_value_pp(t)` is what a surrender at the end of
year `t` receives.

| t | res_pp | surplus_base_pp | surplus_credit_pp | av_sur_pp | term_bonus_pp | surr_value_pp |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | -1,252.53 | 570.75 | 9.70 | 0.00 | 0.00 | 708.73 |
| 1 | 570.75 | 2,410.10 | 40.97 | 9.70 | 2.28 | 2,590.38 |
| 2 | 2,410.10 | 4,265.63 | 72.52 | 50.94 | 11.92 | 4,518.89 |
| 4 | 6,137.47 | 8,025.74 | 136.44 | 232.53 | 53.54 | 8,521.62 |
| 9 | 15,747.00 | 17,720.63 | 301.25 | 1,321.31 | 290.92 | 18,779.50 |
| 11 | 19,712.27 | 21,722.40 | 369.28 | 2,038.12 | 440.65 | 23,755.21 |
| 14 | 25,800.39 | 27,869.68 | 473.78 | 3,450.48 | 725.75 | 31,007.41 |
| 19 | 36,372.42 | 38,561.55 | 655.55 | 6,811.60 | 1,367.70 | 45,521.12 |
| 23 | 45,313.89 | 47,636.03 | 809.81 | 10,540.47 | 2,038.44 | 58,136.33 |
| 24 | 47,636.03 | 50,000.00 | 850.00 | 11,634.87 | 2,228.98 | 61,549.01 |

Two rows carry the product. At `t` = 0 the reserve is **−1 252,53 €** — exactly `−zillmer_amount`,
the whole *Zillmerung* unrecovered — while the *closing* reserve the surplus is declared on is
already **570,75 €**, so the credit is a small positive 9,70 € rather than the negative amount
an un-floored base would have produced from the opening figure. At `t` = 24 the closing reserve
is **50 000,00 €** exactly: the last year's *Deckungskapital* **is** the *Erlebensfallleistung*.

### Three independent checks, and a closure identity

Each rebuilds a cell of the tables above a **different way**, in arithmetic a reader can follow
on a calculator. None of them re-runs the model's own path to the number.

**1. The *Bruttobeitrag*, from the equivalence.** The premium is not an input; it is the
solution of `B (1 − β) ä_m − α B m = tariff_benefit_pv + γ SE ä_n`. Numerator:
`tariff_benefit_pv` = 3 611,698493 + 35 655,282574 = **39 266,981067**, plus
`γ SE ä_n` = 0,0015 × 50 000 × 21,680698 = **1 626,052368**, giving **40 893,033435**.
Denominator: 0,97 × 21,680698 = 21,030277, less 0,025 × 25 = 0,625, giving **20,405277**.
Then 40 893,033435 ÷ 20,405277 = **2 004,0420 €**, the table's *Bruttobeitrag*. The two
reserving premiums follow without touching the projection: `prem_net_level_pp` =
39 266,981067 ÷ 21,680698 = 1 811,1493 €, and `prem_zill_pp` = 1 811,1493 + 1 252,5263 ÷
21,680698 = 1 811,1493 + 57,7715 = **1 868,9208 €**.

**2. The reserve at the first anniversary, by Fackler.** The state table gives
`res_pp(1)` = 570,75 € *prospectively*, as a present value of what remains. Rebuild it
*retrospectively*, forwards from the opening reserve. The unisex first-order rate at age 37 is
0,65 × 0,001200000000 + 0,35 × 0,000896288505 = **0,001093700977** on the unrounded rates (at the male share 0,65, by the task of 2026-11-26; the figures below were computed at ½, with 0,001048144252, and are not recomputed). Then
(−1 252,5263 + 1 868,9208) × 1,01 = 616,3945 × 1,01 = **622,5584**; deduct the year's death
outgo 0,001048144252 × 50 000 = **52,4072**; divide the remaining 570,1512 by the survivors
1 − 0,001048144252 = 0,998951856, and the answer is **570,7495 €**. The two agree to eight
figures, which is what `check_res_roll_fwd()` asserts in every policy year — and it is the strongest
statement in the model, because it holds only if the premium, the first-order mortality, the
*Rechnungszins* and the prospective formula are mutually consistent.

**3. The surplus credited in policy year 2 (`k` = 1), and the *Überschussguthaben* it builds.** The declared
rate is 2,70 % and the guarantee 1,00 %, so `zins_ueberschuss_rate` = **1,70 pp** — derived by
subtraction, never added on top. The base is that year's *closing* reserve, 2 410,101960 €, so
the credit is 0,017 × 2 410,101960 = **40,9717 €**, the state table's figure. It then compounds:
`av_sur_pp(2)` = 9,702741 × 1,027 + 40,971733 = 9,964715 + 40,971733 = **50,9364 €**, and the
terminal share accrues on the same base, `term_bonus_pp(2)` = 2,282998 + 0,004 × 2 410,101960 =
2,282998 + 9,640408 = **11,9234 €**. Both match the table to the cent.

**4. The policy-year-12 surrender payment, from its three parts.** Policy year 12 is `k` = 11,
months 132 to 143, and `claims_lapse` over it is 876,44 € — the one year where the § 169 floor, the
*Stornoabzug* and the surrender spike all bite at once. Count: the 0,675431 in force at the start
of the year decrement month by month at the 6,0 % annual spike spread to
`1 − 0,94^(1/12)`, giving **0,04047664** surrenders over the twelve months, against 0,04043417 on
the annual grid — the difference being the monthly interleaving of the two decrements. Amount, at
the **anniversary**: the § 169 value at the end of that year is the **floor**, `res_min_pp(12)` =
22 413,4564 €, which exceeds the Zillmer reserve `res_zill_pp(12)` = 21 722,3990 € by **691,06 €**
— the floor is binding, and this is what a model publishing only the Zillmer reserve would lose.
Apply the 5 % *Stornoabzug* to that and nothing else: 22 413,4564 × 0,95 = 21 292,7836 €, then add
the *Überschussguthaben* **undeducted**, 2 462,4255 €, for a *Rückkaufswert* of **23 755,2091 €**.
The eleven other months are paid the value struck at the **previous** anniversary, 21 467,9479 €,
which is why the year's claim is 876,44 € and not 960,52 €.

**The closure identities.** Over the whole projection the cohort accounts for itself exactly:
deaths **0,04355790**, surrenders **0,51566656** and maturities **0,44077554** sum to
**1,000000000000** — `check_decrement_closure()`. The maturing cohort is the annual-step model's
own figure to the last digit, lapse being zero through the whole final policy year under either
grid; the split between the first two moved by 0,00054, which is what interleaving the two
decrements monthly genuinely changes. And the cash flow statement closes row by row; summed over
policy year 12, 1 353,591433 − 78,012539 − 0 − 876,440599 − 41,738473 − 20,303871 =
**337,095950 €** — `check_net_cf()`, this library's first ruling, asserted in every month from
`result_cf()`'s own published columns rather than from the cells behind them.

### The variant: the *Einmalbeitrag*

Model point 2 is the anchor cell with `prem_term_m` changed from 300 to 12 and nothing else, so it
isolates the second premium form. The single premium is **43 273,05 €**; the *Beitragssumme* is
that same amount, so the 25 ‰ *Zillmersatz* buys only 1 081,83 € of zillmered cost against
1 252,53 € on the level-premium form, and `tariff_annuity` collapses to exactly 1.

| policy year | pols_if | premiums | claims_death | claims_maturity | claims_lapse | expenses | commissions | net_cf |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1.000000 | 43,273.05 | 43.19 | 0.00 | 147.82 | 350.04 | 1,081.83 | 41,650.17 |
| 2 | 0.949145 | 0.00 | 45.68 | 0.00 | 1,728.58 | 48.34 | 0.00 | -1,822.60 |
| 3 | 0.900810 | 0.00 | 48.10 | 0.00 | 1,181.37 | 45.37 | 0.00 | -1,274.84 |
| 24 | 0.458543 | 0.00 | 236.84 | 0.00 | 813.28 | 33.80 | 0.00 | -1,083.93 |
| 25 | 0.444064 | 0.00 | 260.17 | 35,570.54 | 0.00 | 85.32 | 0.00 | -35,916.03 |
| **Total** | **16.648981** | **43,273.05** | **2,894.48** | **35,570.54** | **22,825.77** | **1,334.17** | **1,081.83** | **-20,433.73** |

Four consequences are visible in five rows. **The § 169 floor is slack from the first
anniversary** — `res_zill_pp(1)` = 39 648,80 € against `res_min_pp(1)` = 38 783,34 €, the reverse
of the level-premium ordering, a single premium leaving almost nothing to amortise. **The
surrender outflow is far larger throughout**, 22 825,77 € in total against 9 112,99 €, every
surrendering policy carrying a reserve built in the first year. **The monthly grid bites hardest
exactly here**: policy year 1's surrender claim falls from 1 816,26 € on the annual grid to
147,82 €, because the eleven months before the first anniversary are paid the § 169 value struck
at issue, which is zero — an *Einmalbeitrag* contract surrendered in its first months gets its
*Überschussguthaben* and nothing else, which is what the statute says and what the annual grid
could not express. And **the maturity benefit is much higher**, 80 699,89 € against 65 227,99 €.
The two forms' `net_cf` totals are *not* comparable: the equivalence holds in present value on
tariff survivorship, not in undiscounted totals over a lapsing cohort.

### The variant: the three *Überschussverwendung* systems

Model points 8 and 9 differ from the anchor in `surplus_use` alone. The same surplus is
credited in all three; what differs is where it lands.

| model point | `surplus_use` | maturity benefit per policy | death benefit per policy, month 59 | premiums collected | `net_cf` total |
|---|---|---:|---:|---:|---:|
| 1 | `ansammlung` | 65,227.99 | 50,460.89 | 33,365.26 | -10,001.84 |
| 8 | `bonus` | 63,562.77 | 50,532.10 | 33,365.26 | -8,109.94 |
| 9 | `beitragsverrechnung` | 52,428.98 | 50,085.64 | 28,016.10 | -8,338.13 |

The death benefit is read at **month 59**, the anniversary closing policy year 5 — the instant the
annual grid priced, and unchanged by the conversion. A death earlier in that policy year is paid
the balances standing at the previous anniversary and is strictly smaller on all three systems;
the asymmetry between them survives that, which is what makes it a property of the product rather
than of the grid.

That is exactly the asymmetry the sources describe, and it is arithmetic rather than
coincidence: the *verzinsliche Ansammlung* accumulates at `ans_rate` = 2,70 % and the
*Bonussystem* at `rechnungszins` = 1,00 %, so the first wins at the *Ablauf* by 1 665,22 €
(**stale**: these figures were struck at the former 2,70 %; since the decision of 2026-11-27, footnote 110, the base path
accumulates at 2,90 %, and the table above and the difference are not recomputed, there being no shell);
but the *Bonussystem* buys **paid-up insurance**, whose whole face amount is payable on death
at once, so the second wins on an early death by 71,21 €. A model that set the two rates equal
would lose the distinction, correctly. *Beitragsverrechnung* moves the surplus out of the
benefit stream entirely: premiums collected fall by 5 349,16 € and the maturity benefit falls to
the guaranteed sum plus the accrued terminal share alone.

### What the conversion to a monthly step changed in these notes

The model was moved from an annual grid to a monthly one after these notes were written, and the
sentences that stopped being true were restated rather than left standing.

1. **The frame.** `t` counts policy months, `proj_len() = 12 · policy_term`, and the worked example
   is now **two tables** — the whole run summed into policy years by `result_cf_annual()`, which is
   the view every figure quoted here is stated on, and the twelve months of policy year 1 beside it.
2. **Two clocks.** Annual cells take a policy year `k` and monthly cells a month `t`; the decrement
   rates take `t` and return the **year's annual** rate, with `mort_rate_mth` and `lapse_rate_mth`
   the monthly rates actually applied, each `1 − (1 − r)^(1/12)` **[std]**.
3. **Nothing annual moved.** The equivalence, all three reserves, the § 169 value, the paid-up
   purchase and every part of the *Überschussbeteiligung* are **bit-identical** to the annual-step
   model's at every duration, because the monthly rates compound back to the annual ones and leave
   `pols_if` at every anniversary where it was. `result_surplus()` is unchanged, row for row.
4. **What a mid-year exit is paid.** A claim in a non-anniversary month is now paid the balances
   standing at the **last** anniversary, which on a *gezillmert* contract makes the guaranteed leg of
   a surrender exactly zero through the whole first policy year. The annual grid had to pay a
   month-0 surrender the value the coming anniversary would close at.
5. **The *Zahlweise* became real.** A *Beitrag* is collected in instalments on its own cycle, so the
   four fractionated model points collect less than the annual grid charged them — and the
   `echt` / `unecht` distinction, which lived entirely in a multiplier, is now a difference in the
   frame as well.
6. **The totals the timing moved** on the anchor: death claims 2 506,85 → 2 446,09 €, surrender
   claims 10 104,99 → 9 112,99 €, expenses 1 348,20 → 1 334,17 €, `net_cf` −11 068,63 →
   −10 001,84 €, and policy year 1 +320,89 → +355,51 €. `premiums` and the *Ablauf* payment are
   unchanged.
7. **The closure identity's split.** Deaths and surrenders now interleave month by month, so the
   anchor reads 0,04355790 and 0,51566656 against 0,04409376 and 0,51513070; the maturing cohort
   0,44077554 and the total 1,00000000 are unchanged.
8. **A tenth published identity.** `check_surr_nonneg()` asserts the *Rückkaufswert* non-negative in
   every month, the monthly grid quoting one in eleven months of each year the annual grid never
   priced.
9. **The § 165 failure is a month-specific event.** `lapse_rate` is 1.0 for the election year and
   `lapse_rate_mth` places the whole of it in that year's **last month**, where the election falls.
   Spreading an annual 1.0 geometrically would have emptied the cohort eleven months early.

### What was corrected in these notes

The worked example is the model's own output, and building the model found five places where these
notes and the implementation disagreed. In each the model was right and the notes above have been
corrected, rather than the table being fitted to the prose.

1. **`q₁` named two different quantities and the notation table conflated them.** The tariff must be
   unisex, so what *prices and reserves* is a fixed portfolio blend of the two sexes' rates —
   `mort_rate_tariff_at_age(x)`, 0,65 / 0,35 **[std]** — while the *decrement* is the policy's own sex-specific
   rate `mort_rate_base(t)`, scaled by `mort_be_factor`. Pricing off the policy's own row made
   `prem_gross_level_pp` differ between model points 1 and 7, which is pitfall 17 exactly.
2. **`check_res_roll_fwd()`'s identity carries the *Risikozuschlag*.** Because `rating_factor` loads
   the death leg and not the survivorship, the Fackler recursion reads `f · q₁(x(t)) · SD` on the
   right and `(1 − q₁(x(t)))` on the left. As first written it was correct only at
   `rating_factor = 1.00`, which model point 14 is not.
3. **The *gezillmerte Deckungskapital* does not stay negative for several years at the 25 ‰ ceiling**
   — it is positive from the first anniversary. Pitfall 3's assertion is therefore vacuous on every
   shipped model point, and both places now say so rather than implying a behaviour the base run
   does not show.
4. **`result_cf()` publishes a ninth column, `liability_cf`** (the five result columns of the schema build stand behind it and came later)**.** The eight specified columns are
   unchanged and in the stated order and the six flow columns still sum to `net_cf`; the ninth is
   appended because the conventions suite reads it *from the frame* to assert
   `net_cf(t) == −liability_cf(t)`.
5. **`res_zill_pp`, `res_min_pp` and `res_net_pp` are the premium-paying constructions throughout**,
   on the full `sum_assured`; only `res_pp` switches to the paid-up basis. Writing all four as
   switching makes `bfz_si_pp` depend on itself, the § 169 value that buys the paid-up sum being
   struck on the contract as it still is. For the same reason `check_surr_floor()` compares
   `res_guar_pp` with the other two only while the contract is premium-paying.


---

## Valuation and reserve pointers

This library projects gross best-estimate-style liability cash flows, undiscounted, on a declared grid.
The valuation layers consume them and are **cited, never reproduced**.

- **The German statutory *Deckungsrückstellung*.** § 341f HGB requires it to be formed at the
  *versicherungsmathematisch berechneter Wert*, **including profit shares already allocated** but
  **excluding *verzinslich angesammelte Überschussanteile***, and after deducting the present value of
  future premiums, by the **prospective method** [REG-R54]. `res_pp(t) × pols_if(t)` is this model's
  contribution to that line and `av_sur_pp(t) × pols_if(t)` is explicitly **not** part of it. Three things
  the model does not do: it does not floor the reserve at zero as the balance sheet does, so the
  negative early *gezillmert* values stay visible; it does not apply the § 4 DeckRV ceiling as a
  reserving constraint separate from the tariff, the shipped `load_acq_bsum_once` already sitting at it; and it
  carries no *Verwaltungskostenrückstellung* for the period after the *Beitragszahlungsdauer*, where the
  `load_admin_sum_ann` cost runs on with no `load_admin_prem_inst` income — the pricing equation funds it, and the
  classical reserve convention here assumes the ongoing loadings meet the ongoing costs.
- **The *Zinszusatzreserve*.** An HGB reserve arising when the § 5 Abs. 3 DeckRV *Referenzzins* falls
  below a contract's tariff rate, financed out of the result and, under § 140 VAG's second escape hatch,
  out of the free RfB [REG-R10] [REG-R17]. It exists in no other jurisdiction in this repository and
  **this model does not compute it**, but it matters here: the ZZR is how a high-guarantee cohort
  consumes the surplus that would otherwise be declared, which is why a delib path is a scenario.
- **The RfB, the *Schlussüberschussanteilfonds* and the MindZV.** The surplus this model credits is the
  **output** of the insurer's declaration policy, not the MindZV minimum, which is a transfer to the RfB
  — 90 % of the *Kapitalanlageergebnis* after the *Rechnungszinsen*, 90 % of the *Risikoergebnis*, 50 %
  of the *übriges Ergebnis*, *Direktgutschrift* deducted, *Alt-* and *Neubestand* separate [R6]
  [REG-R18] — with the RfB [REG-R10], its collective part [REG-R19] and the
  *Schlussüberschussanteilfonds* of § 28 RechVersV [REG-R54] between it and the policy. **None of that
  is modelled.**
- **Solvabilität II.** Technical provisions are a best estimate — the probability-weighted average of
  future cash flows discounted at the relevant risk-free term structure — plus a risk margin [REG-R1]
  [REG-R2] [REG-R6], with EIOPA publishing the curves monthly and § 83 VAG making their use binding
  [REG-R4]. `BEL = Σ_t v(t) · liability_cf(t)` over the recursion above. The **future discretionary
  benefits** — the declared *Zinsüberschuss*, the *Schlussüberschussanteil* and the *Ansammlung* — are
  the substance of the best estimate here, and the crediting rule above is exactly the management
  action a market-consistent valuation must model. **No cost-of-capital rate, contract boundary rule or
  standard-formula shock in this library was read from a retrieved instrument**, so every such figure is
  **[std]** [REG-R2]. Under **IFRS 17** this is the archetypal direct-participating contract, measured
  under the variable fee approach on this same fulfilment-cash-flow engine; grouping, CSM and risk
  adjustment are out of scope [REG-R55].
- **The guarantee is an option.** A guaranteed sum insured plus a guaranteed *Rechnungszins* is a
  written put on the *Sicherungsvermögen*, and the deterministic path above prices none of it; a
  stochastic-on-deterministic run is what a time-value-of-options-and-guarantees calculation
  consumes. The outer boundary is the *Sicherungsfonds*: a fund-level 5 % haircut under § 222 VAG
  and an uncapped reduction under § 314 VAG, which also lets the supervisor **temporarily prohibit
  the *Rückkauf*** [REG-R12]. **A mass-surrender run here produces the values the contract owes, not
  the ones that would be paid if § 314 were in force.**

---

## Key sensitivities and model risks

In rough order of leverage on this product.

1. **The declared-rate path.** `decl_rate` sets `zins_ueberschuss_rate` one-for-one above the
   guarantee, and the credit compounds at `ans_rate` for up to twenty-five years, so it dominates
   the maturity benefit and every surrender value after the early durations. The base run is **one
   carrier's 2025 rate held level forever**, and that rate is trade-press reporting of a declaration
   covering "die klassischen Lebens- **und** Rentenversicherungen" jointly [R26]; the `low` and `nil`
   scenarios exist so the range is exercisable. **No endowment-specific declared rate exists in the
   corpus at all** — the market averages are stated by Assekurata to be for the *klassische private
   Rentenversicherung* [R25], and the base rate is for a mixed book, so that an endowment shares the
   annuity's declaration remains [unverified] (gap 2).
2. **The *Zillmerung* and the § 169 floor together.** `load_acq_bsum_once` at the 25 ‰ ceiling drives the
   negative early reserve, the whole early-duration surrender-value profile, the year-one strain and
   the duration at which the contract first earns any interest surplus at all. The ceiling is cited
   [R7] [REG-R16]; **the level is [std] and no German carrier's actual acquisition cost is public**
   (gap 7). Halving it moves the first five surrender values by more than any other single parameter.
3. **The mortality basis, in two directions at once.** The proxy's level and slope are both
   unsourced, and the same table serves a death leg and a survival leg whose directions of prudence
   are opposite [REG-R47] [REG-R48]. The survival leg dominates a twenty-five-year endowment's
   reserve, so a level error matters less than on a term cover — but `mort_be_factor` moves the
   *Risikoüberschuss*, which the model now computes as 75 % or 90 % of the *Risikoergebnis* (the wedge of the first-order table over the best estimate on the net sum at risk), so a change of the margin moves the surplus through that wedge, and the proxy carries **no selection**, which overstates early deaths on newly
   written business.
4. **The lapse shape.** Cumulative surrender over twenty-five years removes a large part of the
   cohort before the *Ablauf*, and on an endowment the late years are the profitable ones, so the
   assumption governs how much of the loaded tail is collected. The duration-12 spike is the one
   feature the evidence supports [R10] [REG-R45]; **the levels are unsourced**, the market
   aggregates are not surrender rates [R20], and a user with experience data should replace the table.
5. **The terminal bonus, and the *Überschussverwendung* choice.** `term_rate = 0.40%` has **no
   source at all** (gap 1), accrues on the reserve for the whole term (for generations 1942, 1967 and
   1987 the accrual is 3 ‰ of the *Versicherungssumme* a year instead, equally unsourced), and its payability on
   surrender — zero here — is a second unsourced choice that would move surrender values most. And
   switching `ansammlung` → `bonus` moves benefit **between** death and maturity without changing
   the surplus credited, while `→ beitragsverrechnung` moves it out of the benefit stream into the
   premium stream; the corpus does not establish which system the market uses [R28] (gap 4), so this
   is a structural rather than a parametric sensitivity.
6. **Two unmodelled paths: the *Beitragsfreistellung* take-up, and the balance-sheet levers.** The
   paid-up election is deterministic because no take-up rate exists in the corpus, yet a real German
   book converts a material share [R20] [REG-R28], and a projection showing none overstates future
   premium income and future benefits together. Alongside it, the *Bewertungsreserven* share is set
   to zero on the reasoning that the *Sicherungsbedarf* has routinely exhausted it [R8] [REG-R9],
   and the ZZR — how a high-guarantee cohort depresses the declared rate for everyone [REG-R17] — is
   not computed. All three would move the answer and none is a gross liability cash flow.
7. **Data provenance.** Every charge level, every behavioural rate, the terminal bonus, the
   *Ansammlungszinssatz*, the *Stornoabzug* schedule, the entry age, the sum insured and the
   mortality proxy are **[std]**; the corpus's only quantified carrier terms are Debeka's
   *Stornoabzug*, sub judice [S3] [R22] [R30], and Allianz's declared rate [S11]. **A calibration
   pass against a *Produktinformationsblatt*, a PRIIP-*Basisinformationsblatt* and a named insurer's
   § 28 RechVersV *Anhang* disclosure [REG-R54] is required before any quantitative use.**

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-kapitallebensversicherung-r1
[R10]: #delib-kapitallebensversicherung-r10
[R12]: #delib-kapitallebensversicherung-r12
[R14]: #delib-kapitallebensversicherung-r14
[R15]: #delib-kapitallebensversicherung-r15
[R18]: #delib-kapitallebensversicherung-r18
[R19]: #delib-kapitallebensversicherung-r19
[R2]: #delib-kapitallebensversicherung-r2
[R20]: #delib-kapitallebensversicherung-r20
[R22]: #delib-kapitallebensversicherung-r22
[R24]: #delib-kapitallebensversicherung-r24
[R25]: #delib-kapitallebensversicherung-r25
[R26]: #delib-kapitallebensversicherung-r26
[R28]: #delib-kapitallebensversicherung-r28
[R29]: #delib-kapitallebensversicherung-r29
[R3]: #delib-kapitallebensversicherung-r3
[R30]: #delib-kapitallebensversicherung-r30
[R4]: #delib-kapitallebensversicherung-r4
[R5]: #delib-kapitallebensversicherung-r5
[R6]: #delib-kapitallebensversicherung-r6
[R7]: #delib-kapitallebensversicherung-r7
[R8]: #delib-kapitallebensversicherung-r8
[R9]: #delib-kapitallebensversicherung-r9
[REG-R1]: #delib-reg-r1
[REG-R10]: #delib-reg-r10
[REG-R12]: #delib-reg-r12
[REG-R14]: #delib-reg-r14
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R17]: #delib-reg-r17
[REG-R18]: #delib-reg-r18
[REG-R19]: #delib-reg-r19
[REG-R2]: #delib-reg-r2
[REG-R20]: #delib-reg-r20
[REG-R24]: #delib-reg-r24
[REG-R26]: #delib-reg-r26
[REG-R27]: #delib-reg-r27
[REG-R28]: #delib-reg-r28
[REG-R31]: #delib-reg-r31
[REG-R32]: #delib-reg-r32
[REG-R34]: #delib-reg-r34
[REG-R4]: #delib-reg-r4
[REG-R45]: #delib-reg-r45
[REG-R47]: #delib-reg-r47
[REG-R48]: #delib-reg-r48
[REG-R52]: #delib-reg-r52
[REG-R53]: #delib-reg-r53
[REG-R54]: #delib-reg-r54
[REG-R55]: #delib-reg-r55
[REG-R6]: #delib-reg-r6
[REG-R9]: #delib-reg-r9
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->
