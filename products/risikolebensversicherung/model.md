# Implementation Notes

**Status:** Draft, 2026-08-29; citations re-verified against the primary documents
2026-08-30. Built from
[`products/risikolebensversicherung/technical-notes.md`](technical-notes.md); the product
it implements is specified in [`product-spec.md`](product-spec.md).

> **This is a mechanics demonstration, not a pricing or reserving result.** The
> *mechanics* are sourced — at drafting only through corroboration inherited from a sibling
> delib research file, and since the 2026-08-30 re-verification from the instruments and
> wordings themselves: the *Bruttobeitrag* is guaranteed for the term and the *Zahlbeitrag*
> is not [R5] [R6] [REG-R24] [REG-R27]; the MindZV obliges an insurer to allocate at least
> **90 % of the *Risikoergebnis***, which on a term product is essentially the whole
> technical result [R9] [REG-R18]; § 161 VVG makes the insurer *leistungsfrei* for an
> intentional self-inflicted death inside **three years**, substituting a *Rückkaufswert*
> that here is nil or nominal [R1] [REG-R26]; § 169 Abs. 1 VVG confines the surrender-value
> **duty on *Kündigung*** to a contract whose insured event is *gewiss*, and a term
> assurance's is not, so **the model carries no cash value at any duration — though two of
> the three retrieved wordings do provide for one, at a nil-or-nominal amount** [R2] [R3]
> [R8] [S1] [S3] [S4] [REG-R28]; sex may not enter the premium for contracts concluded from
> 21 December 2012 [R13] [REG-R34]; and the DeckRV ***Höchstzinssatz*** of **1,00 %** and
> *Höchstzillmersatz* of **25 ‰ of the *Summe aller Prämien*** bound the tariff — both are
> **ceilings the composite adopts as rates**, and a retrieved carrier prices at 0,25 %
> [R10] [REG-R14] [REG-R16] [S3].
>
> **Almost no level is sourced, and none is adopted.** This model was drafted with direct
> HTTP egress blocked and the session's `WebSearch` budget exhausted **before** this product
> was researched, so every level rested on the authoring model's own knowledge. The
> citations have since been re-verified against the primary documents — **22 of the 40
> entries in `sources.md` now read `Retrieved: yes` and 18 still read `no`**. On *levels* it
> reached exactly one carrier: [S2]'s published model case gives a *Tarifbeitrag*, a
> *Zahlbeitrag*, an α of **2,41 %** and a **0,25 %** *Rechnungszins*, which the
> standardization table below records **as checks and not as inputs**. The cost-disclosure
> duty is owed to the applicant and not to the public [R17], so there is still no rate card,
> and no spread ratio, smoker ratio, commission scale or lapse rate was established for any
> German carrier [S3]–[S13] [S14] [S16] [R18]. Every price, charge, margin and behavioural
> level here is therefore still **[std]** with a stated rationale, and the DAV tables —
> **DAV 2008 T**, with its *NR* and *R* variants — are the property of the Deutsche
> Aktuarvereinigung, are cited by name and are **never shipped** [R12] [REG-R48]. Replace
> the decrement and charge tables with company data before drawing any conclusion from the
> output.

## Run it

```bash
python products/risikolebensversicherung/run.py
python products/risikolebensversicherung/run.py 7     # the Einmalbeitrag form
python products/risikolebensversicherung/run.py 8     # the in-force cell, opening at t = 144
```

```python
import modelx as mx
model = mx.read_model("products/risikolebensversicherung/RLV_DE_S")
model.Projection[1].result_cf()
```

`Projection` takes a `point_id`; `Projection[1]` is the worked-example anchor cell — entry
age 35, male, non-smoker, 300 000 € *konstante Versicherungssumme*, 25 years' cover and 25
years' premium, annual mode, participating. `result_cf()` returns a `DataFrame` indexed by
the **0-based** policy month `t` with the eleven columns of its statement and, behind them, the eight result columns of the schema build; `result_cf_annual()` sums it into
policy years, which is the view the technical notes' worked example is stated on; and
`result_pols()` publishes the decrement, rate, benefit, premium and reserve side beside the
monthly frame.

**The time index.** `t` counts policy **months** from issue and starts at **0**: month `t`
runs from time `t` to time `t + 1`. `proj_len()` is the number of projected months,
`12 × policy_term`, and it is the frame's **exclusive end**: `result_cf()` runs over
`range(t_start(), proj_len())`, so its last index is `proj_len() − 1` and it has
`12 × (policy_term − duration_init)` rows — three hundred rows `t = 0 … 299` on the anchor,
216 rows `t = 144 … 359` on the in-force point 8. `t_start()` is `12 × duration_init`,
`duration_init` being the completed policy years, the model point's `duration_m_init // 12`.

**The product is annual and stays annual.** `duration_mth(t) = t`, `duration(t) = t // 12`
and `policy_year(t) = duration(t) + 1` are derived and never indexed by, and everything the
contract puts on the anniversary stays there: `age(t) = issue_age + duration(t)`, the
*Versicherungssumme* schedule, the *Nachversicherungsgarantie* steps, the § 161 three-year
windows, the *Beitragszahlungsdauer*, the expense inflation, and the whole first-order
equivalence — whose `G`, `Gn`, `v_d` and *Deckungskapital* are **bit-identical** to the
annual-step model this replaced. What the finer grid resolves is timing: `mort_rate` and
`lapse_rate` are the policy year's **annual** rates and `mort_rate_mth` and `lapse_rate_mth`
the monthly rates derived from them at `1 − (1 − r)^(1/12)`, so twelve of each compound back
to the year's rate and `pols_if` at every anniversary is the annual model's own figure.

**What the CSVs are keyed on.** `benefit_schedule.csv`, `nvg_schedule.csv` and
`lapse_table.csv` are keyed on `policy_year`, the contractual **1-based** label, and their
values are unchanged by the monthly frame: the readers map through `policy_year(t)`. In
`model_point_table.csv`, `duration_m_init` is an elapsed count of **months**, read as its completed years `duration_init`, and `policy_term_m` and `prem_term_m` are counts of months, read as their whole years `policy_term` and
`prem_term`; no column there is a point on the frame's time axis, so no
model-point value moves either. The death tables of the table factory are keyed on attained age, which is not a
time index, and their rates stay **annual**. **No CSV value changed** in the move to the
monthly grid, and none changed in the earlier move to the 0-based frame. Phase 3 appended the model-point column `pols_if_init`, the policy count a point stands for and the opening value of `pols_if`, 1.0 on every point.

The model and both its Spaces carry
docstrings: `model.Projection.doc` holds the full mapping between the notes' actuarial
symbols and the cells names, and `model.Data.doc` says what each input file is. The death
rates are no input file: they are two tables of the core's table factory, named in `param_tariff_type.csv`.

## The customer is not billed the premium the contract guarantees

This is the German delta, visible in the frame rather than buried in a parameter. A German
*Risikolebensversicherung* carries **two** premiums, and a model carrying one cannot
represent it [R6]. The ***Bruttobeitrag*** `G` is struck once, at issue, by first-order
equivalence on tariff survivorship — mortality only, no lapse — so it is acyclic with
respect to everything behavioural, and it is what the contract guarantees: the maximum the
policyholder can ever be required to pay, unchanged for the term [R6] [REG-R27]. The
***Zahlbeitrag*** then follows from the surplus mechanic rather than from an assumption —
the margin of the first-order tables over the best estimate has actuarial value `(1 − f)·A` at issue, `f` being `mort_be_factor` = 0.75, and the
declared *Beitragsverrechnungssatz* returns `surplus_share` of it over the paying term:

```
G   = ( A + γ·Γ ) / ( (1 − β)·ä − z·k )
    = ( 14 688,968504 + 0,00030 × 6 558 620,69 ) / ( 0,95 × 21,8620690 − 0,025 × 25 )
    = 826,875656 €

v_d = min( v_max, decl_scale · surplus_share · (1 − f) · A / (G·ä) )
    = decl_scale · surplus_share · (1 − f) · [ 1 − β − (γ·Γ + z·k·G)/(G·ä) ]
    = 1,00 × 0,90 × 0,25 × 0,81256822 = 0,18282785
```

— the surplus share, times the margin share `1 − f` of the risk element, times the risk share
of the gross premium. So `Zahlbeitrag / Bruttobeitrag = 0,817172` on the anchor,
derived **from the mechanic rather than set by assumption**: from the margin share 0.25 and
the MindZV 90 %, not from the research file's **[std]** 0.57. The model publishes `premiums`, the billed premium inside `net_cf`; the guaranteed
instalment `prem_charged_inst_pp` and the rebate `prem_rebate_inst_pp` between them are cells.

**What the model deliberately does not do here.** It does not treat `v` as a free input,
`v` being an output of the surplus mechanic in the real product; it does not return the
*Kostenüberschuss* alongside the *Risikoüberschuss*, the MindZV's *übriges Ergebnis* limb
carrying a different minimum share and no basis for splitting a German term tariff's
expense result having been established [R9] — the cost result emerges in `net_cf` and
stays there; and it does not implement § 163 VVG's *Treuhänder* adjustment, essentially
never used on this product [R6] [unverified]. The lever that matters is `decl_scale`:
setting it to **0** raises `premiums` to the guaranteed stream at every `t` — 13 830,34 € against
11 301,77 €, a **22,4 %** increase in the bill with no change to any benefit, decrement or
guaranteed term, and so with no § 163 procedure, no *Treuhänder* and no remedy. That is
the largest policyholder risk here, and it is a one-row change in `param_tariff_type.csv`. `surplus_use =
none` is the § 153-excluded non-participating tariff [R5]: `v_d` is zero and the billed
premium *is* the guaranteed one — model point 12, shipped so the zero branch is exercised
rather than merely reachable.

## The tariff is unisex and the projection is not

Sex may not enter a German premium for contracts concluded from 21 December 2012 [R13]
[REG-R34], while the DAV 2008 T tables the tariff is built on remain **sex-distinct**
[R12] [REG-R48]. Every German term tariff is therefore a blend at a mixing ratio the
carrier chooses from its own expected new-business mix — proprietary, unpublished, and one
of the largest single sources of unexplained rate spread between German carriers.

`mort_rate_tariff` prices on a 65/35 blend **[std]**, 60 % men plus five points of safety margin on the male share, for the generations `2013`, `2015`, `2017`,
`2022` and `2025`, and on the life's own sex for the generations `1987`, `1994`, `2000`, `2004`,
`2007`, `2009` and `2012`, concluded before the unisex switch. The choice is the item
`mort_tariff_unisex` (1 in `param_tariff_type.csv`, 0 for those generations in
`param_keyed.csv`, decision of the owner, 2026-11-30); the best estimate `mort_rate` reads the own
sex in every generation, as before. No shipped point carries one of the seven generations
`1987` to `2012`, so the anchor's figures do not move. `mort_rate` projects on the policy's own sex, so the cross-subsidy appears in the cash flows instead of in the price. Model
points 1 and 2 differ **only** in `sex`: they pay the same premium to the last bit,
`beitragsverrechnung_rate()` is identical, and their `claims_death` totals stand at
8 742,22 € against 6 587,59 €. The ratio `mort_rate_tariff / mort_rate` is **no constant**:
it is `unisex blend / (0.75 × own-sex rate)`, which over the anchor's ages 35 to 59 rises **from 1.164 to 1.167 for a
male and falls from 1.560 to 1.555 for a female**, the best estimate being 0.75 of the own-sex table rate. These figures and the claims totals were stated at the former mix of 0.50 and are not re-measured since the change to 0.65 of 2026-11-30; the blend of the generations from 2013 on moves with the male share. **What the model does not
do** is price on `sex`, or carry a carrier-specific mixing ratio, none being public;
`unisex_mix_male` is a row of `param_tariff_type.csv` so a user with a real new-business mix can move it in one
place, and moving it changes every premium and no claim.

## No cash value in the model — and yet a *Deckungskapital*

§ 169 Abs. 1 VVG confines the surrender-value **duty on *Kündigung*** to a policy insuring
"ein Risiko ..., bei dem der Eintritt der Verpflichtung des Versicherers **gewiss** ist",
which a term assurance's is not — read verbatim from the canonical XML [R2] [REG-R28]. So
this model carries **no account value, no `av_pp_at`, no surrender cells and no paid-up
state**, and a lapse is a pure decrement. `claims(t, "LAPSE")` and `claims(t, "MATURITY")`
are published as zero columns rather than dropped — a non-zero lapse row is what a reader
arriving from a US model with cash surrender values will import — and
`check_no_cash_value()` asserts them everywhere. A paid-up contract (`technical-notes.md`,
"The paid-up contract") insures the sum its reserve buys and pays a surrender value in
`claims_surrender` only where that sum misses the minimum of the tariff, 2 500 EUR as shipped (`pup_min_sum` in `param_tariff_type.csv`, decision of 2026-11-30). At the *Beitragsfreistellung* the tariff deducts 40 % of the *Deckungskapital* (`charge_surr_av_once` 0.40 in `param_tariff_type.csv`) before the other 60 % buy the paid-up sum; the deduction is no payment and lowers the reserve a later surrender value reads. The arrears of the contract, the premium owed and not paid at the valuation date and the instalments of the months in *Verzug* before the conversion, are set off in full at the conversion as well (§ 165 Abs. 3 VVG), so they lower the paid-up sum before the *Beitragsverrechnung*. On a point without a *Beitragsfreistellung* it is 0.0.

**Read that zero as an approximation of a small number, not as a rule of German law.** An
earlier draft said § 165's *Beitragsfreistellung* right and the insurer-side paid-up
conversion "both collapse into the same nil through the minimum-benefit test". The retrieved
wordings do not bear that out. § 165 carries no *gewiss* limitation, and on a constant sum
insured the paid-up right produces a real, small cover: the contract ends only below a
paid-up sum of 300 € at Cosmos or 2 500 € at Hannoversche [S3] § 15, [S4] § 13. On
*Kündigung*, the GDV model wording and Hannoversche **convert** the contract and pay a
*Rückkaufswert* under § 169 — less a *Stornoabzug*, 60 % of the *Deckungskapital* at
Hannoversche — where that minimum fails; only Cosmos pays nothing at all [S1] § 13 Abs. 8,
[S3] § 15 Abs. 10, [S4] § 13. What **is** uniform is the size, and both wordings say why in
the same words: the *Kostenverrechnung* leaves "keine oder nur geringe Mittel" [S1] § 14
Abs. 4, [S3] § 16 Abs. 4. The cash flow is unaffected either way — a *Beitragsfreistellung*
pays nothing at the time; it converts — so `claims_lapse = 0` stands, and **changing it
would move the worked example and the golden tests, which is a decision for a later pass,
not a provenance one**.

What is **not** true is that nothing accumulates, and this is the modelling error the
product invites. A level premium charged against a rising death rate overcharges early and
undercharges late, and the difference is a *Deckungskapital* that peaks near the middle of
the term and runs off to exactly zero at expiry — **4 557,39 €**, 1,52 % of the sum
insured, in **policy year 15**. The reserve takes a policy-year argument and stays an annual
construction on the monthly grid, so every figure here is unmoved by the conversion.
`check_res_roll_fwd()` asserts the Thiele recursion with
`res_pp_at(0) = 0` by the equivalence and `res_pp_at(n) = 0` by exhaustion; building on
"no *Sparanteil*, therefore no reserve" fails it.

Before an agreed *Beitragsfreistellung* (`pup_m` in the future, or `arrears`) the reserve on the month grid, `res_tariff_pp(t)`, is that of the paying contract; the deduction of the tariff acts from the month of the *Beitragsfreistellung* on (`technical-notes.md`, "The paid-up contract").

**What the reserve is not.** It is a **pricing diagnostic**: net, not *gezillmert*, not
floored, entering no cash flow, and not a *Deckungsrückstellung* under HGB § 341f — which
requires the prospective method and says nothing about prudent margins, those being DeckRV
§ 5 Abs. 1's "Die Ableitung von Rechnungsgrundlagen auf der Basis eines besten Schätzwertes
genügt nicht" [R21] [R10]
[REG-R54]. `res_zill_pp_at` subtracts the unamortised Zillmer balance and opens at
`−z·k·G = −516,797285 €` — negative from the first day, which is what *Zillmerung* on a
contract with almost no reserve looks like [R10]. The *Nullstellung* question — whether a
negative individual reserve must be floored for balance-sheet purposes — was not
established, and no reserve of any kind enters `result_cf()`.

## The § 161 window is three years, and each increment carries its own

§ 161 VVG makes the insurer *leistungsfrei* where the *versicherte Person* intentionally
takes her own life "vor Ablauf von drei Jahren nach Abschluss des Versicherungsvertrags",
substituting the *Rückkaufswert* nach § 169 — which on this product is nil or nominal, so
the German three-year rule is **an exclusion in all but name** [R1] [R2] [REG-R26]. **The
per-increment restart is no longer a modelling choice**: all three retrieved wordings say
"Wenn unsere Leistungspflicht durch eine Änderung des Vertrages erweitert wird oder der
Vertrag wiederhergestellt wird, beginnt die Dreijahresfrist bezüglich des geänderten oder
wiederhergestellten Teils neu" [S1] § 5 Abs. 3, [S3] § 2 Abs. 4, [S4] § 19 Abs. 3. The model
applies it as a **benefit switch on death claims only**, tranche by tranche:

```
benefit_paid_pp(t) = S0 · f(t) · Σ_j Δu(y_j) · σ_j(t),
σ_j = 1 − suicide_share  if  duration(t) < y_j + 3
```

so `suicide_factor(t) = benefit_paid_pp(t)/benefit_pp(t)` is **0,97 through the first
thirty-six months and 1 thereafter** on the anchor, and a **weighted average strictly
between 0,97 and 1** where one tranche is inside its window and another is not — 0,995
through policy years 6 to 8 and 0,9957142857 through policy years 12 to 14 on model point 9,
whose *Nachversicherungsgarantie* steps the sum to 1.2 at policy year 6 (month 60) and 1.4
at policy year 12 (month 132). On the in-force point 8 it is 1 at every projected `t`.

Both clocks are annual and every window boundary therefore falls on an anniversary, so the
monthly grid resolves the switch **exactly** rather than approximately: `duration(t) < 3` is
the same statement as `t < 36`.

## A temporary sum uplift, without a premium

After an event the sum insured may be raised for a limited number of months with no increase of
the premium: the model point's `temp_uplift_share` and `temp_uplift_m_left`, read only where both are
above 0. In month `t` the factor is `temp_uplift_factor(t) = 1 + temp_uplift_share` while
`t − t_start() < temp_uplift_m_left`, else 1. It multiplies the death benefit of a month with premium
(`benefit_paid_pp`) and the contractual sum (`benefit_sum_pp`). The tariff, the *Bruttobeitrag* and the
reserve stay on `benefit_paying_pp`, which does not carry it. On the neutral point the factor is 1.0 in
every month and no error is raised. The technical notes, "The temporary sum uplift, without a premium",
state the readers that follow it.

**What the model does not do.** It does not model the mental-illness exception, the ground
on which German *Selbsttötung* claims are actually litigated [R23] and not something a
best-estimate switch can carry; it does not apply the switch to a lapse or an expiry, both
of which pay nothing anyway; and it does not model *Nachversicherungsgarantie* take-up as
a decision — **take-up is exogenous**, a schedule in `nvg_schedule.csv`, `keine` in the base
run. The event list, window and caps that were previously unestablished now are: a carrier
wording gives nine events, a twelve-month window, 20 % of the original sum insured or
50 000 € per event, five occasions in all and an end above age 50 [S3] § 13. What the model
*does* do with an increment is not exogenous: the clock restarts for it — **which all three
retrieved wordings provide expressly** [S1] [S3] [S4], as does the French statute [R1].

An agreed *Nachversicherung* of the point, the columns `nv_m` and `nv_sum`, is a further tranche of that kind: from policy month `nv_m` on, where `nv_sum` is above 0 and the sum insured is above 0, the sum rises by `nv_sum` / `sum_assured` of the base cover, without a risk loading, and its own § 161 window runs from that month. The schedule, the premium and the reserve follow it as they follow the steps of the plan; the premium is re-struck over the whole term, as it is for the steps. Where `nv_m` is 0 or `nv_sum` is 0 nothing changes.

## Three *Versicherungssumme* shapes, one mechanic

German tariffs offer *konstant*, *linear fallend* and *annuitätisch fallend* on the same
underwriting and *Rechnungsgrundlagen*. All three are one mechanic — a schedule `f(t)` on
the initial sum — carried as a first-class external input, because **a model that
hard-codes a constant sum insured cannot represent two of the three shapes the German
market sells**. The falling shapes price lower *mechanically*: the equivalence integrates `B(t)`, and
nothing is applied as a "discount". `benefit_schedule.csv` is term-specific by
construction — an amortisation shape is agreed at issue for a stated term. The linear shape
is no longer read from its twenty rows: its factor is `(n − policy_year + 1)/n` on the agreed
term `n`, so it falls by `1/n` a year and reaches `1/n` in the last year for any term, and the
annuity shape falls **slowly then fast**: on point 5 the first year's fall is 8 407,70 €
against 19 236,22 € in the last, the property a linear schedule gets backwards. The
nominal rate is a schedule parameter fixed at issue and does not follow a borrower's loan;
no German rate was established, so 3,00 % is **[std]** (gap 15). *Dynamik* — a rising
shape — is a different mechanic and is **not modelled**.

Where the model point's `loan_repay_rate` is above 0, the sum follows the repayment plan of
the loan it secures instead of the table: the annual instalment is the agreed interest rate
plus the initial rate of repayment, times the loan sum, and it stays the same every year. In
the repayment-free months the balance stands; afterwards it falls each year by the instalment
less the interest on the balance, and at zero it is repaid, the sum is 0, and the contract
runs on to its end. The plan is computed from the loan's columns, `loan_rate_agreed`,
`loan_repay_rate` and `repay_free_m`, and not read from `benefit_schedule.csv`; on the neutral
rate of 0 nothing changes. The formula is in *The sum on its plan* of the technical notes.

## Two lives, one benefit, combined before loading

The *verbundene Leben* form is one contract on two lives paying **once**, on the first
death — a `lives = 2` variant on the same chassis, not a second engine, and **off in the
base run** (model point 10 exercises it). The two lives are combined at **table level,
before any loading**, on an independence assumption **[std]**:
`Q̃ = q̃_A + q̃_B − q̃_A·q̃_B`, and the same combination is applied to the two unisex blends
before the rating factor `rf`. Combining *after* loading inflates the cross term; on point 10 the
combined rate is 0,0019262044 against a naive sum of 0,0019271273. The assumption
**understates** the true first-death rate for a couple sharing a household, a vehicle and
a lifestyle, and no German figure bounds the understatement.

The ***Über-Kreuz-Versicherung*** is **not** in this model, and its absence is deliberate:
it is a *contracting structure* with identical cover, premiums and cash flows, and only the
*Erbschaftsteuer* outcome changes [R15] [REG-R46]. No column, cells or CSV refers to it,
and taxation is documented in `product-spec.md` and computed nowhere.

## The last policy year has no lapse

Lapses fall at the **end** of the month, after the death decrement, and the end of the last
month `t = proj_len() − 1` is the moment cover expires. A lapse and an expiry are then the
same event paying the same nothing, so `lapse_rate` is **0 through the whole of the final
policy year** — `duration(t) ≥ proj_len_y() − 1`, months 288 to 299 on the anchor — and the
surviving cohort leaves through `pols_maturity`. The zero covers the year rather than merely
its last month, because that is what the annual-step model this replaced said of it. The
table's own row for policy year `n` still reads 3 %: the zero is a property of the last
policy year, not of the assumption.

No cash flow moves either way, but the closure identity is load-bearing: on the anchor it
divides **0,02919630** deaths, **0,53663698** lapses and **0,43416672** expiries, summing
to `pols_if_init() = 1` exactly with `pols_if(300) = 0` — which is what lets `result_cf()`
stop at `proj_len() − 1 = 299` with nothing left over. The expiring cohort is the annual-step
model's own figure to the last digit; the split between deaths and lapses moved by 0,00039,
which is the one thing interleaving the two decrements monthly genuinely changes.

## The exchange is an exit, not a lapse and not a storno

From the policy month `convert_m` on, the contract may leave the Risikolebensversicherung by an agreed exchange into a capital-forming insurance of another class. The exchange is a further exit of the product (`exit_other_columns()`, entry `convert`): the survivors of the month leave at its end, pay nothing into any result column and carry no surrender value, since the product has none. It is not a lapse, so it does not sit in `pols_lapse`, and it is not a storno, so it is no claim. The rate is `convert_rate(t)`, 1.0 in the exchange month and 0.0 otherwise; the payment per exit, `convert_pp(t)`, is 0.0. On the neutral value `convert_m` 0 nothing is added and no error is raised; an exchange month before the valuation date is past and has no effect. The full statement is in `technical-notes.md`, "The exchange into a capital-forming insurance".

From the policy month `reinstate_m` on, a contract that was made free of premium (by `pup_m`, as `paid_up` at the valuation date or through arrears) pays premium again and insures the full sum again. The core's hook `reinstate_start_mth()` brings the state back to `paying`; the extra premium `reinstate_prem_add_pp()`, a net premium, makes good the reserve the paid-up contract lacks against the paying one and is added to the *Bruttobeitrag* from that month on. Where `reinstate_m` falls inside a policy year and the premium is paid more than annually, the contract pays the remaining instalments of that policy year at the new *Bruttobeitrag* (`reinstate_stub_share()`, the share of an annual premium due in that stub year; the extra premium counts it, and `prem_pp` and `prem_rebate_pp` read the premium of the month `reinstate_t()` for the rest of that year); an annual payer, or a reinstatement on an anniversary, has no stub year and nothing changes. Conditions of the reinstatement are not tested. On `reinstate_m` 0 nothing changes. The full statement is in `technical-notes.md`, "The reinstatement".

## The generation of an increase on the basis at inception

A slice of the contract that is not its *Stammscheibe* (an increase by *Dynamik*, *Nachversicherung* or *Zuzahlung*) with `increment_basis` = `inception` calculates on the generation of the *Stammscheibe*, the core's `tariff_generation()` giving it, so that the items and tables of the generation are those of the contract as concluded; with `current` it calculates on the generation its own row names. The *Stammscheibe* and every shipped point are unchanged. The `rechnungszins` of the row is read as stated. See `technical-notes.md`, "The generation of an increase on the basis at inception".

## Inputs are external files

The six input CSVs, the tariff-type file `param_tariff_type.csv` among them (the house-wide, technical and statutory items, `suicide_years`, the check tolerance `check_tol` and the expense inflation `expense_infl` among them, are in the core file `core/Core/Data/param_core.csv`; `uv run python tools/params.py risikolebensversicherung` lists every item the tariff reads with its value, layer, basis and provenance), live **in this directory**, beside `run.py`, with the three files of the schema of the model points, `schema_columns.csv`, `schema_values.csv` and `schema_neutral.csv`, the first two read by the core by their fixed names, the third read by no cell (`docs/core.md`, "The schema of the model points") — not inside the model
folder. `RLV_DE_S/` holds nothing but formulas:

```
products/risikolebensversicherung/
  model_point_table.csv  benefit_schedule.csv  nvg_schedule.csv   <- inputs live here
  lapse_table.csv        prem_freq_table.csv   param_tariff_type.csv
  run.py  model.md  product-spec.md  technical-notes.md  sources.md
  RLV_DE_S/                    <- formulas only
    __init__.py  _system.json  Data/__init__.py  Projection/__init__.py
```

This follows lifelib's `annuallife/TradLife_A`, which keeps its input file beside the
model and reads it at run time. It is the opposite of `basiclife/BasicTerm_S`, which
stores its inputs *inside* the model through modelx's IOSpec machinery — hence no `_data/`
directory and no embedded values here at all.

### Read once, in `Data`

`Projection` is parameterized by `point_id`, so every `Projection[N]` is a separate
ItemSpace with its own cells cache, and readers placed there would re-read every file for
every policy. They live instead in an unparameterized **`Data`** Space, which `Projection`
references as `data`, so each file is read once per model however many policies are
projected. The conventions suite counts the reads and asserts the *set* against
`tests/de_registry.py`.

| Reference | Cells | File |
|---|---|---|
| `model_point_file` | `model_point_table()` | `model_point_table.csv` |
| (no file) | (`Projection.mort_table_smoker()`, reading the table factory through the Reference `tables`) | `mort_nr_table`, `mort_r_table` in `param_tariff_type.csv` |
| (optional) | (`Projection.mort_table_access_smoker()`, the keyed access `table_access_of`, read by the core's `Data.param_table_keys()`) | `param_table_keys.csv`: the death tables of the generations `1987` to `2007`, one row per generation and choice |
| `benefit_schedule_file` | `benefit_schedule()` | `benefit_schedule.csv` |
| `nvg_schedule_file` | `nvg_schedule()` | `nvg_schedule.csv` |
| `lapse_file` | `lapse_table()` | `lapse_table.csv` |
| `prem_freq_file` | `prem_freq_table()` | `prem_freq_table.csv` |
| `param_file` | `param()` | `param_tariff_type.csv` |

**The trade-off:** the model is not portable on its own — copy `RLV_DE_S/` without the
CSVs and it reads fine, then fails on first evaluation. What you gain is that a diff shows
logic changes only, and an input can be swapped in place: point `Data.lapse_file` at
another same-schema file and the projection follows, with no formula change. Tests cover
both halves of that bargain. **Every file but the model point table carries a per-row
`provenance` column** — this library's second ruling, machine-checked, in the same `[S#]` /
`[R#]` / `[REG-R#]` / `[std]` vocabulary the documents use. `model_point_table.csv` is the
single exemption, a model point being a *configuration* rather than an assumption.

| File | Contents | Provenance |
|---|---|---|
| `model_point_table.csv` | Twenty-four model points, the fourteen of the tariff and behind them the ten schema points of the schema build, each computed as the point it descends from (`technical-notes.md`). **Point 1 is the worked-example anchor cell.** The rest cover both premium forms, all four *Zahlweisen*, all three sum shapes, an in-force point opening at `t = 144`, a *Nachversicherungsgarantie* with two increments, *verbundene Leben*, a *Risikozuschlag* on an impaired smoker, the § 153-excluded tariff, an *abgekürzte Beitragszahlungsdauer*, and two boundary cells | **[std]**; exempt from the provenance rule |
| (no file) the death tables | **First-order** annual death rates by sex and attained age 0–120, one table by smoker status: `dav2008t_nr_proxy` (non-smokers) and `dav2008t_r_proxy` (smokers) of the core's table factory (`docs/core.md`, "The table factory"), the tariff's choice in the rows `mort_nr_table` and `mort_r_table` of `param_tariff_type.csv`, their parameters rows of `core/Core/Data/param_tables.csv` | **[std]** Makeham proxies `q(sex, x) = a + b × 1.1^x`, capped at 1, with `q = 1` at age 120. Non-smokers: `a = 0.000176`, `b = 2.30561459064e-05` (M) and `a = 0.000128`, `b = 1.73224236712e-05` (F), every `a` and `b` 0.8 times the aggregate `dav2008t_proxy`; the women's `b` is the men's at a three-year setback, `b(F) = b(M) × 1.1^−3`. Smokers: 1.76 times the aggregate, that is **2.2 times the non-smoker table** at every age below the cap. Every value is a Setzung. **DAV 2008 T / T NR / T R are cited by name and never shipped** [R12] [REG-R48]. The tables belong to the model-wide factory, so the tariff changes its mortality by its choice of table or by `mort_be_factor`, not by a table's rows |
| `benefit_schedule.csv` | `benefit_factor` by schedule id and **1-based** `policy_year`, read at `t + 1`: `konstant` and `annuitaet_fallend_3pct`. The `linear_fallend` rows (`(21 − policy_year)/20`, the twenty-year shape) are **not read**: that plan's factor is `(n − policy_year + 1)/n` from the agreed term `n = policy_term()`, i.e. `(n − duration(t))/n`, which gives the same twenty rows at `n = 20` (`benefit_schedule_factor`) | **[std]** — the three German shapes are structural [S15]; **no schedule parameter was established** (gap 15) |
| `nvg_schedule.csv` | Cumulative `sum_uplift`: `keine` ≡ 1.0, `nvg_zwei_erhoehungen` stepping to 1.2 at year 6 and 1.4 at year 12 | **[std]** — the schedule is a mechanics demonstration and take-up is exogenous. **Gap 7 is now closed**: [S3] § 13 gives a nine-item event list, a **twelve-month** exercise window, a per-event cap of **20 % of the original sum insured, at most 50 000 €**, at most **five** occasions in all, and an end above **age 50**. Two 20 % increments are inside those caps; that both are taken is a model assumption no document supports. **The CSV is unchanged** [S3] [S11] [S17] |
| `lapse_table.csv` | **Annual** lapse by **1-based** `policy_year`, read at `policy_year(t)`, 6 / 4 / 4 / 3 %; spread to the month by `lapse_rate_mth` | **[std]**, argued from structure, not data: nothing is forfeited by lapsing, exit is frictionless because the *Versicherungsperiode* follows the *Zahlweise* [R8], and the need amortises. The GDV whole-market *Stornoquote* [R18] is **deliberately not used** (gap 13) |
| `prem_freq_table.csv` | *Ratenzahlungszuschlag* and instalment count by *Zahlweise*: 1.000 / 1.02 / 1.03 / 1.05 | **[std]** — a German market convention with **no carrier attribution** (gap 21). Whether carriers strike it on the *Bruttobeitrag* or the *Zahlbeitrag* was not established; this model loads the **billed** amount |

## The published identities

Five `check_*` cells, each a `bool` over all `t` with a per-`t` residual companion
`check_*_resid(t)`, and all five called on **every** model point by the conventions suite.
The first is delib's own ruling and is stated here in one line:

**`check_net_cf()`:  `result_cf()` row `t` satisfies `net_cf = premiums − claims_death − claims_lapse − claims_maturity − expenses − commissions`.**

It is rebuilt **from the frame's own published columns**, and by a different route from
`net_cf`'s own, which subtracts the kind-less `claims(t)` subtotal. So it crosses the
cells-to-frame boundary — a column dropped, renamed or mis-signed on the way into
`result_cf()` fails here — and the `claims(t, kind)` dispatch, where a benefit kind can
exist in the model and not in the subtotal. Which columns are *not* in it is the other
half of publishing it: the guaranteed stream is the
cell `prem_charged_inst_pp` and does not enter, and the rebate `prem_rebate_inst_pp` is already
netted off `premiums` and must not be subtracted again. `expenses` here **excludes**
`commissions` — the opposite convention from `frlib.TD_FR_S`, whose notes fold commission
into the expense total. The two libraries' columns look alike and do not mean the same
thing; this identity settles the reading.

| Check | Identity |
|---|---|
| `check_net_cf()` | On `result_cf()` row `t`: `net_cf = premiums − claims_death − claims_lapse − claims_maturity − expenses − commissions` |
| `check_pols_roll_fwd()` | `pols_if(t+1) = pols_if(t) − pols_death(t) − pols_lapse(t) − pols_maturity(t)`, and the three exits sum to `pols_if_init()` |
| `check_prem_split()` | `prem_pp(t) = prem_paid_pp(t) + prem_rebate_pp(t)`, with `0 ≤ prem_rebate_pp < prem_pp` where a premium is due and all three zero where none is |
| `check_res_roll_fwd()` | The Thiele step `(res + Gn·1{t<k})(1+i) = q₁·B + (1−q₁)·res(t+1)`, plus `res_pp_at(0) = 0` and `res_pp_at(n) = 0` |
| `check_no_cash_value()` | `claims(t,"LAPSE") = 0` and `claims(t,"MATURITY") = 0` at every `t`, and `claims_surrender(t) = 0` on a point without a *Beitragsfreistellung* |

Two further identities are **scalar rather than per-period** — the first-order equivalence
`G·ä = A + z·k·G + β·G·ä + γ·Γ` and the surplus equivalence
`v_d·G·ä = decl_scale·surplus_share·(1 − mort_be_factor)·A` — and are asserted in the product's test
module instead. Forcing a scalar identity into a per-`t` residual would mean inventing a
per-period decomposition the product does not have.

## Modules that are off in the base run

Two behavioural constructions are implemented and switched off, so the base run reproduces
the worked example while the machinery stays visible and testable.

| Module | Switch | Off value | What it does |
|---|---|---|---|
| Premium-shock lapse | `shock_lapse_lambda`, a row of `param_tariff_type.csv` | `0.0` | `M_shock(t) = 1 + λ_s·max(0, prem_paid_pp(t)/prem_paid_pp(t−12) − 1)`, reference `λ_s = 2.0` **[std]**. The ratio is between **consecutive renewals**, so it reads the annual *Zahlbeitrag* twelve months back and not the instalment one month back. Inert in the base run because the billed premium is level there; it bites exactly when `decl_scale` is stressed, which is when it should. A stress that raises the *Zahlbeitrag* toward the *Bruttobeitrag* and leaves lapse unchanged is understating itself |
| Selective lapse | `sel_lapse_lambda`, a row of `param_tariff_type.csv` | `0.0`, with `sel_lapse_ref = 0.25` (a row there too) | `q₂_eff = q₂·(1 + λ·max(0, w_cum − w_ref))`, reference `λ = 0.30` **[std]**. Healthy lives can re-underwrite into a cheaper contract and impaired lives cannot, so persisters' mortality drifts up. delib does not model it in the base run — one basis for stayers and leavers — a **stated simplification**, not an oversight |

Both are driven off the premium and the lapse table alone, never off `pols_if`, so the
projection stays acyclic: a pricing quantity struck by equivalence must not depend on a
behavioural assumption that depends on the path that depends on the premium. Three further
things are described in the sources and **not** implemented, each because modelling it
would add an assumption with no source rather than a mechanic: the *Summenzuwachs*,
*verzinsliche Ansammlung* and *Todesfallbonus* surplus forms; the *Dynamik* and every rider
— UZV, BUZ, *Beitragsbefreiung*, *vorgezogene Todesfallleistung*, *Verlängerungs-* and
*Umtauschoption*, *vorläufiger Versicherungsschutz*; and the *Kriegsklausel* with its ABC
companion, a catastrophe-scenario provision rather than a best-estimate one.

## Sign convention

`net_cf` is **income positive** — billed premiums in, claims, expenses and commission out
— the notes' own orientation and the library-wide sign. `liability_cf` publishes the same
stream outgo-positive, `liability_cf(t) = −net_cf(t)` exactly, and both are columns of
`result_cf()`, so the identity is verifiable in the frame. A Solvency II best estimate is
`Σ v(t)·liability_cf(t)` plus a risk margin [REG-R1] [REG-R2] [REG-R6]; **nothing here
discounts a published cash flow** — the one place a discount rate appears is the pricing
equivalence and the first-order reserve, neither of which is a cash flow.

The shape to expect on the anchor, read on `result_cf_annual()`, is a first-year strain of
**−123,82 €** — acquisition cost and initial commission take 544,58 € of the first year's billed premium
of 675,70 €, and the year's claims and running expenses more than the rest — thin positive years while the level premium runs ahead of the natural risk
premium, and a crossover in **policy year 14**. Within policy year 1 the monthly frame shows
what the annual grid could not: **+116,13 €** in month 0, where the whole year's premium is
collected against 544,58 € of acquisition cost and commission, then eleven months of about
−22 € each. The total is **−245,72 €** on model point 1 and **+1 938,76 €** on
model point 2, the same cell with `sex = F`. Neither is a profit measure: the stream is
undiscounted, the tariff was struck at 1,00 % on no-lapse survivorship, and no reserve is
held against the later years. The *difference* is the unisex cross-subsidy the law
requires, and the model is meant to show that rather than hide it.

**Result columns of the schema build.** Behind the columns of its statement `result_cf()` carries eight more, `res_tariff`, `zzr`, `claims_rider`, `prem_deferred_cf`, `claims_advance`, `claims_surrender`, `prem_guaranteed` and `surplus_death_bonus`, the result columns the schema of the result tables gives this product class (`docs/vorbau.md`). All are **zero in every month**, `surplus_death_bonus` excepted where `surplus_use = todesfallbonus` (the bonus part of `claims_death`, an of-which figure), and stand outside `net_cf`, `liability_cf` and every check: the model computes none of them yet. The technical notes list them with the quantity each is to hold.

## Naming

Cells follow lifelib's `basiclife/BasicTerm_S` wherever that model has an analogue —
`model_point`, `proj_len`, `age`, `sum_assured`, `policy_term`, `pols_if`, `pols_death`,
`pols_lapse`, `pols_maturity`, `mort_rate`, `lapse_rate`, `premiums`, `claims`,
`expenses`, `commissions`, `inflation_factor`, `net_cf`, `result_cf` — with `*_pp` for
per-policy amounts, `claims(t, kind)` with an uppercase `kind`, and `pols_if_at(t, timing)`
for the within-year reads, which is `savings/CashValue_SE`'s form. The external-CSV layout
and `Data.input_dir()` come from `annuallife/TradLife_A`. The full symbol mapping lives in
the `Projection` Space docstring. Four cases needed care:

| Notes | Cells | Why |
|---|---|---|
| `Gn`, `P(t)` | `prem_net_level_pp` / `prem_paid_pp` | The three "netto"s. `prem_net_level_pp` is the **actuarial** *Nettoprämie* `A/ä`, a pricing quantity that never becomes a cash flow; `prem_paid_pp` is the **consumer** *Zahlbeitrag*. The *Nettotarif* is a third, unrelated sense, modelled only as the `net_tariff` flag (no acquisition loading, no *Zillmerung*, no commission). The bare word *Nettobeitrag* is never a name here, and `prem_net_pp` is on the library's retired-names register |
| `q₁(t)`, `q₂(t)` | `mort_rate_tariff` / `mort_rate` | `q₁` **prices** and enters the premium and the reserve and nothing else; `q₂` **projects** and drives every decrement and claim. Their ratio at rating factor 1 is `blend / (0.75 × own-sex rate)`, no constant loading |
| `B(t)` | `benefit_pp` / `benefit_paid_pp` | `benefit_pp` is the contractual *Versicherungssumme*; what a death claim actually pays differs inside a § 161 window, tranche by tranche, and `suicide_factor` is the ratio of the two |
| `w(t)` vs `w_cum(t)` | `lapse_rate` / `lapse_cum` | `lapse_cum` is a proportion of the original cohort, not a running total of `lapse_rate`, and the loading it feeds moves *claims* |

**The sister model that shares this chassis is `frlib`'s `TD_FR_S`** — the French
*temporaire décès*, the same product in another market — and the shared vocabulary is
deliberate: `pols_if_at`, `lapse_cum`, `suicide_factor`, `benefit_pp`, `mort_rate_base`,
`prem_freq_load`, `check_no_cash_value` and `liability_cf` mean the same thing on both.
Three differences are named so a reader does not carry one across: the French cotisation
is **revisable at attained age** and the German *Bruttobeitrag* is **level**; the French
product carries a **PTIA acceleration** and the German one has no living benefit at all;
and `expenses` **includes** commission there and **excludes** it here. Within delib,
`KLV_DE_S` shares the *Überschussbeteiligung* chassis in a different *Überschussverwendung*
form — surplus credited to a *Deckungskapital* rather than netted against the premium —
and the biometric siblings `BU_DE_S` and `Pflege_DE_S` are monthly multi-state models
sharing no recursion with this one. `issue_date`, `instalments` and `policy_id` are
carried and drive no formula: the notes' attribute table lists all three, and a silently
missing column is worse than an inert one.

## Standardizations used

Everything in this table is **[std]**. Where an instrument fixes a *bound* rather than a
level — the DeckRV *Höchstzinssatz*, the *Höchstzillmersatz*, the MindZV minimum — the bound
is cited and the choice to sit at it is the standardization. **Where a retrieved document now
gives an observed value for a [std] parameter, the row records it — and the parameter is
unchanged.** One direct writer's published model case is not a market, and recalibrating the
composite to it would move the worked example and its golden tests. The observations are
checks, not inputs.

| Parameter | Value | Rationale |
|---|---|---|
| `mort_nr_table`, `mort_r_table` (rows of `param_tariff_type.csv`) | `dav2008t_nr_proxy`, `dav2008t_r_proxy` | DAV 2008 T NR and T R are proprietary and are cited, never shipped [R12]. The two proxies are first-order period tables of the core's table factory on the law `q(sex, x) = a + b × 1.1^x`, capped at 1, ages 0 to 120. The slope 1.1 is the aggregate `dav2008t_proxy`'s, a Setzung with **no German source**; model point 14's forty-year run is the one most exposed to it |
| Level of the two tables | non-smokers 0.8 times, smokers 1.76 times the aggregate `dav2008t_proxy` in every `a` and `b`; the women's `b` the men's at a three-year setback | Setzungen in the rows of `core/Core/Data/param_tables.csv`; no source gives the factor 0.8. A woman's non-smoker rate stands at about 0.75 of a man's over the anchor's ages 35 to 59 |
| Death tables of the generations `1987` to `2007` (rows of `param_table_keys.csv`) | `st1986_proxy` for `1987`; `dav1994t_proxy` for `1994`, `2000`, `2004` and `2007`; one pooled table per generation for both smoker statuses, each life on its own sex, the first order and the best estimate alike | Sterbetafel 1986 and DAV 1994 T are not shipped; the proxies are Setzungen of the factory [std]. The tables of the generations from `2009` stay by smoker status |
| Smoker ratio | 2.20 at every age below the cap | A Setzung: the mid-point of the two-to-three range reported for insured-lives smoker mortality at working ages [unverified]; reproduces a *premium* ratio of **2.006** between points 3 and 1 |
| Tariff mortality load `mort_load_tariff` | `rating_factor` alone, 1.00 at standard rates | The tables are first order themselves, so the model carries no *Sicherheitszuschlag* on top of them. The DAV *Richtlinie* regulates the **procedure** for setting the *Sicherheitszuschläge*, not the level [R12] (gap 6); DeckRV § 5 Abs. 1 requires that a margin exist — "Die Ableitung von Rechnungsgrundlagen auf der Basis eines besten Schätzwertes genügt nicht" [R10]. The derived `Zahl/Brutto` is 0.82 on the anchor. **Observed check**: a published model case gives `Zahl/Brutto = 0.450` [S2] — i.e. a wider spread than this composite produces |
| `unisex_mix_male` (a row of `param_tariff_type.csv`) | 0.65 | The mechanism is required by law [R13]; **no carrier discloses its own mix**. 60 % men plus a Sicherheitszuschlag of five percentage points on the male share, as in the Kapitallebensversicherung: a death benefit tariff is on the safe side with the higher male share, decision of the owner, 2026-11-30. Read only where `mort_tariff_unisex` is 1 |
| `mort_tariff_unisex` (a row of `param_tariff_type.csv`, 1; rows of `param_keyed.csv`, 0) | 1 for the generations `2013`, `2015`, `2017`, `2022`, `2025`; 0 for `1987`, `1994`, `2000`, `2004`, `2007`, `2009`, `2012` | The first-order tariff rate on the unisex blend from the switch on, on the own sex for the contracts concluded before it; a choice of the product per generation, decision of the owner, 2026-11-30 |
| `mort_be_factor` (a row of `param_tariff_type.csv`) | 0.75 | The step from the first-order tables to the best estimate, a Setzung: the 34 % first-order margin stated for DAV 2008 T, `1/1.34 = 0.75`, carried over to its NR and R tables (the row's provenance names the source). Its complement, the margin share **0.25**, is what `beitragsverrechnung_rate()` strikes the declaration on |
| `surplus_share` (a row of `param_tariff_type.csv`) | 0.90 | The MindZV **minimum** allocation from the *Risikoergebnis* is 90 % [R9] [REG-R18]; modelling the minimum is the conservative choice for the *Zahlbeitrag*, and it is the only level any instrument fixes |
| `decl_scale` (a row of `param_tariff_type.csv`) | 1.00 | The insurer declares exactly the minimum. No German declaration for this product was located (gap 1); this is the stress lever |
| `v_max` (a row of `param_tariff_type.csv`) | 0.95 | A rebate may not exceed the premium. Binds nowhere in the shipped points; it exists so `check_prem_split()` has a stated domain |
| `load_acq_bsum_once` (a row of `param_tariff_type.csv`; rows of `param_keyed.csv` for the generations 1987, 1994, 2000, 2004, 2007, 2009, 2012 and 2013) | 0.025; 0.040 for those generations (issue years up to 2014) | The *Höchstzillmersatz* **ceiling** [R10] [REG-R16]; the composite assumes a term tariff runs at the cap. **Two corrections from retrieved documents.** (i) The assumption is close to right for one direct writer: its published model case shows acquisition cost at **2,41 % of the *Tarifbeitragssumme*** [S2]. (ii) But the ceiling is **mis-typed as the whole α**: DeckRV § 4 caps only the part recovered through *Zillmerung*, and both the GDV model wording and the carrier AVB spread "die restlichen Abschluss- und Vertriebskosten ... über die gesamte Beitragszahlungsdauer" [S1] § 14 Abs. 3, [S3] § 16 Abs. 3. *Zillmerung* is also optional on this line [S1] fn. 28 (gap 8) |
| `comm_acq_bsum_once` (a row of `param_tariff_type.csv`; rows of `param_keyed.csv` for the same eight generations) | 0.020 of the *Beitragssumme*; 0.032 for those generations | Splits the α of the ceiling into commission and other acquisition cost. No German commission scale is public. The generations 1987 to 2013 (issue years up to 2014) carry 40 per mille and 32 per mille, a Setzung written as data in `param_keyed.csv` (`tariff_id` `-`); the generation 2025 and every other point keep the tariff type's 25 and 20 per mille |
| `comm_acq_bsum_makler` (a row of `param_tariff_type.csv`) | 0.040 of the *Beitragssumme*, every generation | The initial commission of a contract with `sales_channel` `makler` outside a net tariff, in place of `comm_acq_bsum_once`. The other acquisition cost stays at 5 per mille on the standard commission (`comm_std_pp()`), so the premium, the reserve and the expenses at issue are unchanged; the commission column alone rises. A net tariff (`net_tariff` 1) keeps the standard commission. **[std]** |
| `load_admin_prem_inst`, `load_admin_sum_ann` (rows of `param_tariff_type.csv`) | 0.05 of each *Bruttobeitrag*; 0.00030 of `benefit_pp` a year | **Correction:** German term-life charge levels are *not* "structurally undisclosed". § 2 Abs. 1 Nr. 1 VVG-InfoV requires the *Abschlusskosten* as one total and the other costs as a share of the annual premium, § 2 Abs. 2 requires them **in Euro**, and § 4 Abs. 2 puts them on the *Informationsblatt*; both wordings point the customer there [S1] § 14 Abs. 1, [S3] § 16 Abs. 1 [R17]. What is missing is a **published rate card**. There is no *Effektivkostenquote* — § 2 Abs. 1 Nr. 9 confines that duty to a *gewiss* risk — and no *Basisinformationsblatt*, the product not being a PRIIP. **Observed check**: one specimen gives other annual costs of 48,52 € on a 218,52 € annual *Tarifbeitrag*, i.e. **22,2 %**, of which 35,20 € (**16,1 %**) administration [S2] — far above this composite's 5 % β, because the specimen's figure is a euro amount over a small premium, not a percentage loading. **Not recalibrated** (gap 8) |
| `expense_collect_prem_inst`, `comm_renew_prem_inst` (rows of `param_tariff_type.csv`) | 0.03 and 0.010 of each *Zahlbeitrag* | Deliberately different from `load_admin_prem_inst`: the gap is the *Kostenüberschuss*, which is **not returned** and emerges in `net_cf` |
| Direkt route (`sales_channel` `direkt` outside a net tariff; rows `acq_run_prem_direkt` 0.025, `acq_cost_bsum_direkt` 0.005, `expense_collect_prem_direkt` 0.025 of `param_tariff_type.csv`) | Premium loading 7.5 % instead of 5 %; one-off cost 5 per mille of the *Beitragssumme* without commission; running collection cost 2.5 % of each *Zahlbeitrag* instead of 3 %; no one-off loading, no *Zillmerung*, no commission | **[std]**. The rule reads `sales_channel()` and `is_net_tariff()` through the core, and a net tariff goes first. On `standard` and `makler` every cell returns what it returned before. The one-off 5 per mille is fixed at 5 per mille on every generation, where the standard route's non-commission part is 8 per mille for the generations 1987 to 2013. No German figure is public |
| Net tariff (`net_tariff` = 1, every `sales_channel`; the row `acq_cost_bsum_direkt` 0.005 of `param_tariff_type.csv`) | One-off cost 5 per mille of the *Beitragssumme* without commission; no one-off loading, so no *Zillmerung*; no commission of either kind, initial or renewal. The premium loading (5 %) and the collection cost (3 %) are unchanged | **[std]**. The rule reads `is_net_tariff()` through the core, never `model_point()`. On `net_tariff` = 0 every cell returns what it returned before. No German figure is public |
| `expense_infl` (an item of the core file `param_core.csv`) | 0.02, on sum-related admin only | The tariff's γ is level while the modelled one inflates, so the cost result narrows over a long term and eventually reverses — a real feature of a 25-year contract |
| `expense_claim_pp_once` (a row of `param_tariff_type.csv`) | 250 € per death claim | No German figure is public; worth 0,15 € in the anchor's first year |
| `suicide_share` (a row of `param_tariff_type.csv`) | 0.03 | No German cause-of-death share was retrieved; stands for "about three per cent of deaths at these ages are suicides", argued range 0,01–0,05 [unverified]. The **three-year window itself is sourced** [R1] |
| `suicide_years` (an item of the core file `param_core.csv`) | 3 | The statutory minimum, extendable by *Einzelvereinbarung* [R1] [REG-R26]. One value for every tariff; an extended window is not modelled. **All three retrieved wordings adopt the statutory three and none extends it** [S1] [S3] [S4] |
| Lapse table | 6 % / 4 % / 4 % / 3 % **a year**, zero through the final policy year | Argued from three structural features (mechanic 17); **no German figure supports any of it**, argued range 2–8 % in the early durations (gap 13). The final-year zero is a property of the last policy year and lives in the formula, not the table. The annual rate is spread to the month at `1 − (1 − w)^(1/12)` **[std]**: no German instrument states a conversion convention for any decrement, and what is not optional is that twelve of the monthly rates compound back to the year's |
| `prem_freq_load` | 1.000 / 1.02 / 1.03 / 1.05 | A market convention with no carrier attribution (gap 21), applied to the **billed** amount so the split identity holds at every frequency |
| Benefit schedules | `linear_fallend`: `(n − policy_year + 1)/n`, i.e. `(n − duration(t))/n` for the term `n` in years, stepping on the anniversary, and `ValueError` beyond the term; a 3,00 % thirty-year annuity balance | The three shapes are structural; **no schedule parameter was established** (gap 15) |
| NVG schedule | 1.2 at year 6, 1.4 at year 12 | Take-up is exogenous. **Gap 7 is closed and the schedule is not consistent with the one wording that fills it**: [S3] § 13 caps each event at **20 % of the original sum insured, at most 50 000 €**, allows at most **five** occasions and ends the right above age 50, all within a twelve-month window of a listed event. Two increases of +20 % each is within that; but a cumulative 1.4 by year 12 assumes two qualifying events and full take-up, which no document supports. **The schedule is unchanged** — it is a mechanics demonstration, off in the base run — and the carrier's caps are now on the record beside it |
| `lives = 2` combination | `q_A + q_B − q_A·q_B`, each life's table rate read on its own sex and smoker status, combined before loading | An independence assumption that **understates** the true first-death rate for a couple; no German figure bounds it (gap 15) |
| `rating_factor` | 1.00 standard, 1.75 on point 11 | A *Risikozuschlag* is a **mortality** loading on both orders, not a price loading, and the second-order rate also carries the selective-lapse loading `sel_lapse_factor` (off in the base run) — which is why the `Zahl/Brutto` ratio moves by less than half a point across it. **No German or French *Risikozuschlag* scale is public** |
| `rating_add_permille` (model-point column) | 0.0 on every point | An **additive** extra mortality of the first *versicherte Person*, `rating_add_permille / 1000` a year, added to her rate **after** `rating_factor` and capped at 1: `q2 = min(1, mort_be_factor × rating_factor × Q × sel_lapse_factor + a)` in the second order, `q1 = min(1, rating_factor × blend + a)` in the first order, with `a = rating_add_permille / 1000`. The second life is untouched. For `lives = 2` the increase of the first-death rate is `a (1 − q_B)`, the exact first-death effect of raising the first life's rate by `a` under the independence assumption of the `lives = 2` row, `q_B` being the second life's rate on the same basis. The neutral value changes nothing and raises nothing. **[std]**: no German or French additive loading scale is public |
| `rating_age_shift` (model-point column) | 0 on every point | The age shift of a substandard risk: the first life's tables are read at her attained age plus the shift, in the first and the second order alike, held within the table's ages, so that above the last age the closing rate and below the first age the rate of that age apply. The contract's age, term and end age stay, and the second life is untouched. The neutral value changes nothing and raises nothing. **[std]**, and no German scale of age shifts is public |
| `rating_end_m` (model-point column) | 0 on every point | The last policy month of a temporary rating; 0 for never. From the next month the factor is 1 and the additive and age-shift terms of the first life are 0 in the second-order projection (`mort_rate`, `mort_rate2`) and in the first-order reserve (`res`), month by month; the premium (`prem`) and the declared-surplus basis (`bonus`) keep the rating over the whole term, so `G` and `v_d` do not move. The risk surplus reads the reserve basis, so the declared *Beitragsverrechnung* of the later years does move (technical notes, *The temporary rating*, open point). The neutral value changes nothing and raises nothing. **[std]**: no German scale of temporary ratings is public |
| `prem_form = single` | Model point 7 | A **[std]** construction exercising the premium engine at `k = 1`. **No German standalone RLV in the corpus is written on it**; the out-of-scope *Restschuldversicherung* is, and it is a different product sold a different way |
| Timing conventions | A premium instalment on the *Zahlweise*'s own cycle and the month's expenses at the beginning of the month, claims and lapses at the end, acquisition cost at issue only where `duration_init = 0` | **The approximation this row used to record is gone.** On the annual grid the model booked exits at anniversaries and said so, and the note recorded that the approximation was larger than first assumed: § 168 Abs. 1 with § 12 VVG gives termination at the end of the *Versicherungsperiode*, but both retrieved carriers allow it "jederzeit zum Ende des laufenden Monats" whatever the *Zahlweise* [S3] § 15 Abs. 9, [S4] § 13 Abs. 1. The monthly grid expresses exactly that. What remains **[std]** is the conversion of the annual rates to the month and the placing of claims at the end of the month |
| `shock_lapse_lambda`, `sel_lapse_lambda` (rows of `param_tariff_type.csv`) | 0.0 (references 2.0 and 0.30) | Both modules off, so the base run reproduces the worked example |
| `check_tol` (an item of the core file `param_core.csv`; `val_tol` merged into it) | 1e-8 | The tolerance, scaled by `pols_if_init()` in the core's checks and by `sum_assured()` in `check_net_cf`, `check_prem_split` and `check_res_roll_fwd` |
| The fourteen model points of the tariff | — | The anchor is the research file's representative composite; the rest are chosen to exercise the mechanics, not to describe a market |

The only quantities **not** standardizations are the structural rules: the guaranteed
*Bruttobeitrag* and non-guaranteed *Zahlbeitrag* [R6] [S3] [S5], the MindZV's 90 % minimum
from the *Risikoergebnis*, now citable as **§ 7 MindZV** [R9], the three-year § 161 window
[R1] and its restart for each increment [S1] [S3] [S4], the unisex rule [R13], the DeckRV
ceilings of 1,00 % and 25 ‰ [R10], and the absence of a premium-tax line, VersStG 2021 § 4
Abs. 1 Nr. 5 Buchst. a [R16].

**One item has moved off that list.** "The absence of any surrender, paid-up or maturity
value" was carried here as a structural rule. It is not one. No § 169 Abs. 1 **duty**
attaches on *Kündigung* — that much is verified [R2] — but § 165's paid-up right is live on
a constant sum insured, and two of the three retrieved wordings pay a *Rückkaufswert* where
the paid-up sum fails a contractual minimum [S1] [S4]. The amount is nil or nominal in every
one of them, so `claims_lapse = 0` and `claims_maturity = 0` remain right as **best-estimate
approximations** — but they belong in the table above, as standardizations, not here.

## Tests

`tests/test_risikolebensversicherung_de.py` asserts all twenty-five rows of the notes'
annual worked example — off `result_cf_annual()`, keyed on the 1-based `policy_year` — to
the cent and `pols_if` to six decimals, the twelve months of policy year 1 on the monthly
frame beside them, that the annual view **regroups** the monthly frame rather than
reprojecting it, the frame's own shape (`list(result_cf().index) == list(range(300))` on
the anchor and `range(144, 360)` on the in-force point 8), the totals at full precision, the
*Bruttobeitrag* 826,875656 € and the *Beitragsverrechnungssatz* 0,18282785 reached two
independent ways, the notes' three rebuilds and three closure identities, the
`decl_scale = 0` and *Einmalbeitrag* variant tables, the five `check_*` identities with
their residuals, and **one test per listed modeling pitfall** — the three "netto"s told
apart, with no order between two of them, two premium streams rather than one, the *Zahlbeitrag* not
guaranteed, no *Rückkaufswert*, a *Deckungskapital* that exists, `sex` never reaching the
price, the first-order table never reaching the projection, the § 161 switch confined
to three years and to death claims, the clock restarting per increment, the
*Ratenzahlungszuschlag* applied once, premium cessation not double-counted, the premium
stopping at the *Beitragszahlungsdauer*, the three sum shapes, two lives combined before
loading, the *Kostenüberschuss* not returned, the *Stornoquote* not used, `rating_factor`
never scaling the benefit, and the *Über-Kreuz-Versicherung* not a product.

The house style — two Spaces, the external-CSV layout, the read-once `Data`, the shared
vocabulary, the retired names, the 0-based frame ending at `proj_len() − 1`, the round trip
and both of delib's own rulings — is asserted for every model by
`tests/test_model_conventions_de.py`, which also owns the library's single model-point
sweep.

```bash
python -m pytest tests -q
```

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-risikolebensversicherung-r1
[R10]: #delib-risikolebensversicherung-r10
[R12]: #delib-risikolebensversicherung-r12
[R13]: #delib-risikolebensversicherung-r13
[R15]: #delib-risikolebensversicherung-r15
[R16]: #delib-risikolebensversicherung-r16
[R17]: #delib-risikolebensversicherung-r17
[R18]: #delib-risikolebensversicherung-r18
[R2]: #delib-risikolebensversicherung-r2
[R21]: #delib-risikolebensversicherung-r21
[R23]: #delib-risikolebensversicherung-r23
[R3]: #delib-risikolebensversicherung-r3
[R5]: #delib-risikolebensversicherung-r5
[R6]: #delib-risikolebensversicherung-r6
[R8]: #delib-risikolebensversicherung-r8
[R9]: #delib-risikolebensversicherung-r9
[REG-R1]: #delib-reg-r1
[REG-R14]: #delib-reg-r14
[REG-R16]: #delib-reg-r16
[REG-R18]: #delib-reg-r18
[REG-R2]: #delib-reg-r2
[REG-R24]: #delib-reg-r24
[REG-R26]: #delib-reg-r26
[REG-R27]: #delib-reg-r27
[REG-R28]: #delib-reg-r28
[REG-R34]: #delib-reg-r34
[REG-R46]: #delib-reg-r46
[REG-R48]: #delib-reg-r48
[REG-R54]: #delib-reg-r54
[REG-R6]: #delib-reg-r6
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->
