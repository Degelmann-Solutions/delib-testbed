# Implementation Notes

**Status:** Draft, 2026-08-29. Built from
[`technical-notes.md`](technical-notes.md); the product it implements is specified in
[`product-spec.md`](product-spec.md).

> **This is a mechanics demonstration, not a pricing or reserving result.** The *mechanics*
> are the established German ones and each carries the instrument it must be checked
> against — the *Berufsunfähigkeit* definition, its 50 % degree and its *Sechs-Monats-Fiktion*
> [S1] [S12] [R1], the *Anerkenntnis* and *Nachprüfung* frame with its three-month run-off
> [R2] [R3], the *Beitragsbefreiung* as core cover rather than an option [S1] [S2], the
> *Brutto* / *Zahlbeitrag* pair and the *Beitragsverrechnung* behind it [R10] [R14] [S6] [S12],
> the unisex rule [REG-R34], and the absence of any death, maturity or surrender cash flow
> [S1] [R8] [R9]. The six months is the *Fiktion*'s period, not the *Prognosezeitraum*'s: the
> latter is set by each carrier and the GDV model conditions leave it blank. **Every level is a standardization.** The DAV 1997 family and DAV 2008 T
> are the property of the Deutsche Aktuarvereinigung, are not public and are **not
> redistributed here** [R16] [R17] [REG-R50] [REG-R48]; no *Produktinformationsblatt* was
> obtained, so no carrier's BU charge structure is on the record here — the disclosure
> itself exists, VVG-InfoV § 2 requiring it in euro, and it is only the *Effektivkosten*
> figure that a pure risk contract does not carry [R12] [S14]; and **no German BU rate card
> of any kind was obtained**, so the *Bruttobeitrag* is an output of a stated first-order
> basis rather than a table lookup. Replace the decrement, charge and premium bases with
> company data before drawing any conclusion from the numbers. **On provenance:** delib was
> drafted under a policy that blocked all egress, on the authoring model's own knowledge
> disciplined by **[std]** and `[unverified]` tags, and its citations have **since been
> re-verified against the primary documents**; `sources.md` records per entry what was
> opened and what was not, 26 of this product's 43 entries carrying `Retrieved: yes` and 17
> still `Retrieved: no`.

## Run it

```bash
python products/berufsunfaehigkeit/run.py
python products/berufsunfaehigkeit/run.py 4      # the Beitragsdynamik variant
python products/berufsunfaehigkeit/run.py 7      # an in-force policy already in claim
```

```python
import modelx as mx
model = mx.read_model("products/berufsunfaehigkeit/BU_DE_S")
model.Projection[1].result_cf()
```

`Projection` takes a `point_id`; `Projection[1]` is the worked-example anchor cell.
`result_cf()` returns a tidy `DataFrame` indexed by **policy month** `t` carrying the three
state ledgers, the premium-paying count and one column per cash flow line, and
`result_states()` publishes the transitions, rates and per-policy amounts beside it.
`model.Projection.doc` holds the full mapping from the notes' symbols to the cells names, and
`model.Data.doc` says what a replacement for each biometric table must preserve.

The grid is **monthly** and `t` is **0-based**: `t = 0` is the first projected month — the
month of inception for a new-business point, the valuation month for an in-force one — and
`proj_len()` is the **number** of projected months, the **exclusive end** of the frame, so
the frame is `range(proj_len())`: `t = 0 … proj_len() − 1`, and `result_cf().index[-1] ==
proj_len() − 1`. On the anchor cell `proj_len() = 12 × (67 − 30) = 444`, i.e. 444 rows
(`t = 0 … 443`) in about a second. The contractual, 1-based *policy year* is derived, not
indexed by: `policy_year(t) = duration_mth(t) // 12 + 1`.

**Time-like CSV columns.** No input file is keyed by the projection month `t`, so no CSV
value moved with this frame change. `lapse_table.csv` is keyed by `policy_year` 1–5 with row
6 the ultimate — a contractual 1-based label read through `policy_year(t)`, so the file is
left alone. `claim_duration_table.csv` is keyed by `dur_year` 1–10 with row 11 the ultimate,
the **claim** year since onset, on the 1-based claim-duration clock `z` and independent of
`t`; by `tariff_generation` too: the generation `1994` reads its own rows, the Verbandstafel 1990
reactivation rates (decision of the owner, 2026-11-30), the generations `2022` and `2025` their own rows, the
DAV 2021 I reactivation rates (decision of the owner, 2026-11-30), and every other generation the rows of every
generation (`-`). `inception_table.csv` is keyed by attained `age`, reached through `age(t)`, and
by `tariff_generation`: the generation `1994` reads its own rows, the Verbandstafel 1990 rates
(decision of the owner, 2026-11-30), the generations `2022` and `2025` their own rows, the DAV 2021 I
rates (decision of the owner, 2026-11-30), and every other generation the rows of every generation (`-`). The mortality tables are the table factory's, read at `age(t)` too. In `model_point_table.csv`, `duration_m_init` and
`claim_duration_m_init` are **elapsed counts**, already 0-based by nature, and neither is a
point on the frame's axis — the frame always opens at `t = 0` and carries the elapsed
duration as an offset inside `duration_mth(t)` — so both are unchanged.

## Four ledgers, one return arc, and § 174 in arithmetic

This is what a reader arriving from `RLV_DE_S` or `BasicTerm_S` will get wrong, and it is why
the product is worth modelling. A BU contract is a **multi-state model with a return arc**,
not a decrement model:

```
aktiv  --inception-->  leistungspflichtig  --Nachprüfung-->  run-off (3 months)  --> aktiv
  |                          |                                    |
 death, lapse              death                                death
```

`pols_actv`, `pols_dis` and `pols_runoff` are the three ledgers and `pols_if` is their total.
**Death and lapse are the only exits**, so `pols_if(t+1) = pols_if(t) − pols_death(t) −
pols_lapse(t)`, and inception, recovery and reactivation are **internal transfers** that must
not appear in that identity — putting them there is how a multi-state model silently loses
mass, invisibly in the cash flows.

The run-off ledger is § 174 VVG in arithmetic [R3] [REG-R29]: where the insurer establishes that
its liability has ceased it remains obliged to pay **to the end of the third month after the
notice reaches the policyholder**, so a recovery does not stop the annuity in the month it
happens. `pols_recovery(t)` feeds run-off slot 1, the slots roll at **active-lives** mortality —
these lives have recovered and are no longer impaired — and only the slot-3 survivors rejoin
`pols_actv` as `pols_reactivation(t)`. On the anchor cell the tail is 196,90 € of the 12 739,97 €
of *BU-Rente*, **1,5 % of all benefit**: small in aggregate, structural in kind. A model
returning a recovery straight to the active ledger loses three monthly *Renten* per recovery and
fails `check_runoff_roll_fwd()` immediately.

The run-off carries **amounts as well as counts**: `runoff_val(t, k)` is the slot population
times the *BU-Rente* it is still being paid, because the cohorts terminating in one month came
in on different *Renten* and have crossed different numbers of onset anniversaries. A cohort
keeps the *BU-Rente* it was on at the *Nachprüfung* date and receives no further
*Leistungsdynamik* **[std]** — three months is inside one onset anniversary in every realistic
case — which removes a second duration dimension at no measurable cost. The disabled ledger
carries a value vector for the same reason: the month's benefit is one sum over a slice.

`dis_cohorts(t)` holds **numpy arrays** and `runoff_cohorts(t)` lists, a cost decision: a
two-argument recursion over `(t, z)` would be nearly two hundred thousand separate cells on the
anchor cell where this is one per month, rolling its arrays with vector operations, and the
notes' two-dimensional objects stay addressable as `pols_dis_dur(t, z)`, `pols_runoff_slot(t, k)`
and `runoff_val(t, k)`.

Two things this deliberately does **not** do. It does not separate recovery from *konkrete
Verweisung* — both end the benefit through the same *Nachprüfung* with the same run-off and no
public data separates them [R3] [R29], so `recov_rate(z)` is exactly one
claim-termination-other-than-death rate per claim year (in the best estimate multiplied by the factor of
the claim's cause, see the terms below) — and it carries **no age-at-disablement dimension** on
reactivation, which DAV 1997 RI does [R16].

## The premium is two numbers, and both are published

A German BU tariff is quoted as a pair, and no other product in this repository is [R10] [S13]
[S16]. The ***Bruttobeitrag*** is the contractually guaranteed **maximum**; the ***Zahlbeitrag***
actually billed is `beitragsverrechnung` times it — the anticipated *Überschuss* credited in
advance under § 153 VVG through § 176, with the MindZV risk-result minimum behind it [R14]
[REG-R18] [REG-R24].

`result_cf()` publishes the money collected, as every product's does: `premiums(t)` is the
*Zahlbeitrag*, and the credit netted off the *Bruttobeitrag* instalment is the cell
`prem_rebate_inst_pp(t)`, which `check_prem_split` closes against the instalment due. A
model that knows only the *Zahlbeitrag* silently assumes the credit is permanent; one booking
the *Bruttobeitrag* as premium overstates collected premium by `1/0,70 − 1 = 42,86 %`. Over the anchor
cell's 444 months `Σ prem_charged_inst_pp × pols_prem / Σ premiums = 23,641.6145 / 16,549.1301 =
1.428571428571429`, which is `1 / 0.70` to fifteen figures — necessarily so, because `prem_freq_load`
scales *Bruttobeitrag* and *Beitragsverrechnung* **together** and cancels out of the ratio.

There is **no surplus account, no RfB and no declaration mechanic**, which is correct for BU
rather than a simplification: *Beitragsverrechnung* applies the surplus immediately instead of
accumulating it. Holding the ratio constant is the model's largest discretionary assumption and
the one the product's own consumer literature warns about [S13] [S16].

Under the use `surplus_use` = `bonusrente` the customer pays the full *Bruttobeitrag* and the
same share raises the insured *BU-Rente* of a claim that begins, by `(1 - theta) / theta`
(`bonus_rente_share()`, `rente_inception_pp()`): with theta 0,70 a claim is paid 1,4286 times the
policy's *BU-Rente*. The bonus is not guaranteed before the claim, is not in the first-order
premium and does not enter the reserve of the active lives.

## The *Bruttobeitrag* is derived, not read

The `*_first` cells are a **second projection**, not a variant of the first: the same
four-ledger chain on *Rechnungsgrundlagen erster Ordnung* — inception × 1,30, reactivation
× 0,70, disabled-lives mortality × 0,70 and active-lives mortality × 0,60, each on the unisex
blend of its table, **no lapse** — run
over the contract's **original** term from `issue_age` and indexed by `s` rather than `t`.
The active load stands on a first-order death table, whose best estimate is 0,75 of it, so the
first-order active mortality is 0,80 of the best estimate of the blend.
Prudence for a disability product means a claim that starts more often, ends less often and
lasts longer; it also means fewer premium-paying lives lost, because here an active death and
a lapse both *release* a liability and a prudent basis does not anticipate a favourable event.

The equivalence is linear in `P`, because both the acquisition and the proportional
administration loadings are proportional to it, where `load_admin_prem_eff` is `load_admin_prem_inst` (9 %), plus 2,5 percentage points on the direkt channel (`acq_run_prem_rate()`, `acq_run_prem_direkt`):

```
P = (PV_rente + PV_wgh + PV_cost + PV_admin + PV_rating)
    / ( PV_prem x (1 - load_admin_prem_eff) - acq_bsum_rate() x BS_unit )

  = (23,276.6704838629 + 501.5816580277 + 317.1647699960 + 543.6526329150)
    / (29.0814446085 x 0.91 - 0.025 x 37)
  = 24,639.0695448016 / 25.5391145937  =    964.7581733650 EUR p.a.
```

so the monthly instalment is `P × 1,05 / 12 = 84,4163` € and the *Zahlbeitrag* `0,70 ×` that
`= 59,0914` €. **The recursion is acyclic**: no decrement depends on the premium, so nothing
in the `pv_*` cells depends on `P`. The equivalence is struck **before** the *Risikozuschlag*
and **without lapse**, deliberately on both counts, and `PV_prem` is struck on `P / 12` in
every month — so `prem_freq_load` is a genuine loading on the tariff premium rather than a
re-expression of it. Running the shadow from inception rather than from the valuation date is
what gives an in-force point the premium its contract was struck at: **model point 6 is model
point 1 fifteen years on, and the two price identically at 964,7582 € p.a.** Model point 13
supplies `prem_current_pp = 2 400,00 €` instead, so the override branch ships too.

## The *Beitragsbefreiung* is the absence of a premium, not a benefit

While the *BU-Rente* is in payment the premium is waived — core cover in every German BU
contract [S1] [S2] — and in a multi-state model that is not a cash flow at all but the
*absence* of one. It falls out only if the premium is weighted by the right count:

```
pols_prem(t) = pols_actv(t) + Σ_{z ≤ karenz_m} pols_dis_dur(t, z)
premiums(t)  = prem_inst_pp(t) x pols_prem(t)
```

Weighting by `pols_if(t)` instead charges premium to lives in claim and silently deletes the
waiver. It is the classic German BU implementation error, it leaves every total looking
plausible, and it is why `check_net_cf()` rebuilds the premium leg from
`prem_inst_pp(t) × pols_prem(t)` rather than reading `premiums(t)` off the frame.

A life inside the *Karenzzeit* is *berufsunfähig*, is **not** yet paid, and **still pays
premium** **[std]** — the waiver runs with the benefit. On the anchor `karenz_m = 0`, so
`pols_prem(t) == pols_actv(t)` everywhere; on model point 5 (`K = 6`) they differ at 323 of 324
months. The *Karenzzeit* is **not** the *Prognosezeitraum* and **not** the *Sechs-Monats-Fiktion*;
both of those are part of the *definition* of BU, and the *Karenzzeit* defers the pension alone —
"Die Karenzzeit gilt nur für die Rente" [S4]. With `K = 0` the first *BU-Rente* falls in the month
**after** an onset — `claims(1, "BU_RENTE") = 0,10 €`.

## Two escalations, two clocks

| | escalates | steps on | cells |
|---|---|---|---|
| *Beitragsdynamik* `g_B` | the **insured** *BU-Rente* **and** the annual *Bruttobeitrag*, before any claim, up to `dyn_end_m` | the **policy** anniversary | `dyn_factor(t)` → `bu_rente_pp(t)`, `prem_gross_pp(t)`; the step count is `dyn_steps(y)` |
| *Leistungsdynamik* `g_L` | the *BU-Rente* **in payment** | the anniversary of the **onset** | `leistungsdyn_factor(z)` → `rente_pay_pp(t, z)` |

`rente_pay_pp(t, z) = bu_rente_pp(t − z) × (1 + g_L)^((z − 1) // 12)`: the insured amount at
the moment of onset, which for a cohort at duration `z` in month `t` is month `t − z`,
escalated on each anniversary of that onset. Cohorts `z = 1 … 12` are paid what they came in
on and `z = 13` opens the first escalated year. Escalating the amount in payment on the
**policy** anniversary is the wrong clock and is a numbered pitfall.

The `dynamik` form is model point 4, and it carries a departure from market practice recorded
rather than corrected: German insurers price each increment at the attained age reached, so a
given increase buys **less** than proportional cover. This model escalates premium and insured
*BU-Rente* by the same `g_B` and prices the whole stream by **one** equivalence at inception —
internally consistent, acyclic, and understating what the market would charge.

## Two rating multipliers, and only one of them touches a claim

- **`occ_factor`** (κ) loads the **inception rate**: `inc_rate(t) = inc_rate_base(t) ×
  occ_factor() × accept_factor × au_uplift()`, and those are the **only three** multipliers on
  it. So it moves every claim and every decrement and reaches the premium only through the
  equivalence. Model point 3 is the anchor at BG4: `inc_rate` scales by exactly 3,00 while
  the premium scales by **2,932349**, slightly *below* it, because the flat administration
  and assessment charges do not scale with the risk.
- **`rating_add_permille`** is the one rating that **does** reach the claims, and it does so
  additively: `inc_rate(t)` and `inc_rate_first(s)` rise by `rating_add_permille / 1000` a
  year, after every factor above, capped at 1 (`inc_rate_rated`, `rating_add_rate()`). The
  monthly rate follows from the annual one as before. It moves the premium equivalence and
  the reserve through the first order and the projected claims through the second. Death,
  reactivation and the benefit are untouched. On the neutral point (0 on every shipped point)
  nothing changes and no error is raised.
- **`rating_inc_factor`** is the medical factor on the onset of a claim. Above 1.0 it multiplies the
  best-estimate `inc_rate(t)` (through `inc_contract_factor()`, which is `rating_inc_factor() x
  inc_terms_factor()`), so that the expected benefits rise; by the setting of this rule it acts in the
  second order only, `inc_rate_first(s)`, the premium equivalence and the reserve do not carry it, and
  the premium is loaded by `rating_factor` instead. A value below 1.0 raises `ValueError`; on 1.0 (every
  shipped point but schema point 23, which carries 1.2) nothing changes. `inc_terms_factor()` (both
  orders) and `recov_terms_factor()` (reactivation, best estimate) are the cells where rules multiply in
  factors of the terms of the contract. The abstract referral is the first such rule: where
  `abstract_referral` is 1, `inc_terms_factor()` is `inc_factor_abstract_referral` (0,95, fewer claims
  accepted, so the tariff is cheaper) and `recov_terms_factor()` is `recov_factor_abstract_referral`
  (1,10, benefits end more often on review), both items of `param_tariff_type.csv` and a Setzung, decision
  of the owner, 2026-12-08. Where `abstract_referral` is 0 both cells stay at 1.0 and read no item, so
  nothing changes and no error is raised. The prognosis period is the second such rule: `prognosis_m()`
  reads the column `prognosis_m` (0, 6 or 36; any other value raises `ValueError` naming the column). Where
  it is 36 `inc_terms_factor()` multiplies by `inc_factor_prognosis_36` (0,90, three years of prognosis), and
  where it is 0 by `inc_factor_prognosis_lasting` (0,80, a lasting disability), in both orders, the factors
  multiplying with the abstract-referral factor. Both items are a Setzung, decision of the owner, 2026-12-08.
  Where `prognosis_m` is 6, the neutral value, the cell keeps its value and reads neither item.
  The cause of the claim is the third such rule: `claim_cause()` reads the column `claim_cause`
  (`unknown`, `psyche`, `bewegungsapparat`, `krebs`, `herz_kreislauf`, `unfall`, `sonstige`). Where it is not
  `unknown`, `recov_terms_factor()` (reactivation, best estimate) multiplies by `recov_factor_<cause>`: psyche
  0,80, bewegungsapparat 1,20, krebs 0,60, herz_kreislauf 0,90, unfall 1,30, sonstige 1,00. Each is an item of
  `param_tariff_type.csv`, a Setzung, decision of the owner, 2026-12-08. The factor applies to every claim of the
  contract, a later one after a reactivation included; the first order and the premium do not carry it. Where
  `claim_cause` is `unknown`, the neutral value, the cell keeps its value and reads no cause item, so nothing
  changes and no error is raised.
- **Leistungsdynamik by index** (g_L). The escalation of the *BU-Rente* in payment is `annuity_esc_rate()`,
  and every formula of the product reads it there: `leistungsdyn_factor(z)`, `cohort_anniv_step()` and the
  first-order run alike. `benefit_index_type()` reads the column `benefit_index_type` (`fixed` or `index`; any
  other value raises `ValueError` naming the column). Where it is `index`, the annuity in payment rises each
  year by the change of an index, the consumer price index or the adjustment of the statutory pensions, and
  `annuity_esc_rate()` is `param("benefit_index_rate")`, 0,02, the annual change of the index: a Setzung,
  decision of the owner, 2026-12-08. The tariff prices the same rate in the first order, since the first-order
  run reads the same cell. Where `benefit_index_type` is `fixed`, the neutral value, `annuity_esc_rate()` keeps
  the model point's own rate, reads no index item and raises no error.
- **`rating_factor`** (ρ) loads the ***Bruttobeitrag* alone**. Model point 11 carries 1,50: its
  premium and surplus credit scale by exactly 1,50 while every decrement, claim and claim
  expense is bit-for-bit what it would be at 1,00. A *Risikozuschlag* prices an individually
  assessed impairment the base table does not carry and this model does not carry either, so
  a loaded contract is projected **above** its own modelled cost. The direction is stated,
  not corrected.

`accept_factor = 0,75` is the *Anerkennungsquote* and multiplies the **inception rate**, not
the benefit: a declined claim generates no annuity at all rather than a smaller one. The
shipped table is **gross of declinature**, so a user substituting one already net of it must
set the factor to 1,00 or the effect is counted twice [REG-R53].

`sex` **must not price**: sex-differentiated premiums and benefits have been unlawful in Germany
for contracts written from 21 December 2012 [R15] [REG-R34]. The first-order pricing run reads
both mortality tables as the unisex blend of their two sexes (`unisex_mix_male` 0,50), so model
points 1 and 2, which differ in `sex` alone, are struck at the same *Bruttobeitrag*. The exception
is the tariff of the generations `1994`, `2000`, `2004`, `2007`, `2008` and `2012`, concluded before
21 December 2012: its first-order rates read the insured's own sex (`mort_tariff_unisex` 0 in
`param_keyed.csv`, decision of the owner, 2026-11-30), so there the *Bruttobeitrag* depends on `sex`;
the generations `2013` to `2025` keep the blend. The best
estimate reads the two tables on the own sex, so their frames differ: the woman of model point 1
draws 12 739,97 € of *BU-Rente* over the projection, the man of model point 2 11 898,90 €.

## The *Leistungsendalter* stops the benefit and holds the mass

`cover_end_age` and `benefit_end_age` are separate contractual terms, not synonyms. Model point 9
carries cover to 67 and benefit to 63: from attained age 63 the *BU-Rente* and the
claim-maintenance cost are exactly zero while the premium runs on for four more years, collecting
a further 1 508,79 €.

What is easy to get wrong is the population. **The mass is held, not deleted**: the ledgers
keep rolling past `benefit_end_age`, so `check_states()` and `check_pols_roll_fwd()` still close
across the boundary and `pols_if(t)` is continuous through it, where deleting the disabled
cohorts breaks both identities at once. Those lives do **not** resume paying premium **[std]** —
they are still *berufsunfähig*, and the *Beitragsbefreiung* is read as keyed to the **state**
rather than to the payment. The alternative reading is defensible and is named.

## Four absences are product facts

- **No death benefit.** An SBU pays nothing on death, before or during a claim [S1], so
  `pols_death(t)` is a decrement and never a cash flow, and there is no `claims_death` column.
- **No maturity benefit.** Survival to the *Endalter* pays nothing; a claim still in payment at
  the horizon simply stops. That is true of the GDV model conditions and of the modelled product;
  it is **not** universal — one retrieved carrier's AVB grants a surplus-financed *Schlusszahlung*
  at expiry where no BU arose [S12]. That is a surplus application, not a guarantee, and this model
  carries no surplus account to fund one.
- **No cash value.** § 169 VVG through § 176 gives this contract a *Rückkaufswert* — the AVB pay it
  "entsprechend § 169 des Versicherungsvertragsgesetzes (VVG)" [S1] — and § 165 a *beitragsfreie
  BU-Rente* [R8] [R9] [R5] [REG-R28]; both are the release of a reserve this model deliberately does
  not compute, and both are **small**, the conditions themselves warning that the premium parts
  available to build it are "sehr gering" against premiums paid [S6]. `claims(t, "LAPSE")` therefore exists, returns zero
  at every `t` and is published as a zero column; there is no `av_pp_at`, no surrender cells and
  no paid-up state. The zero states the scope; a missing column would hide it.
- **No acknowledged state.** § 173's once-only *befristetes Anerkenntnis* would justify one
  [R2], but this model pays from **onset** and does not model the *Leistungsprüfung* delay, so
  acknowledgement is a timing event with no cash-flow consequence — right in amount, early.

## Inputs are external files

The seven input CSVs, `param_tariff_type.csv` among them, live **in this directory**, beside `run.py`, beside them the three files of the schema of the model points, `schema_columns.csv`, `schema_values.csv` and `schema_neutral.csv`, the first two read by the core by their fixed names, the third read by no cell (`docs/core.md`, "The schema of the model points"), and `BU_DE_S/` holds nothing
but formulas — `__init__.py`, `_system.json`, `Data/__init__.py` and `Projection/__init__.py`, no
`_data/`, no IOSpec, no embedded values. This follows lifelib's `annuallife/TradLife_A`, which
keeps its inputs beside the model; it is the opposite of `basiclife/BasicTerm_S`, which stores
its inputs inside the model.

### Read once, in `Data`

`Projection` is parameterized by `point_id`, so every `Projection[N]` is a separate ItemSpace
with its own cells cache; readers placed there would re-read every file for every policy. They
live instead in an unparameterized **`Data`** Space that `Projection` reaches through a `data`
Reference, so each file is read once per model however many policies are projected, and a test
counts the reads against a registered file set. `Data.input_dir()` resolves the location from
`_model.path.parent` when the model is read, so it works from any checkout.

**The trade-off:** the model is not portable on its own — copy `BU_DE_S/` without the CSVs and
it reads fine, then fails on first evaluation. What you gain is that a diff of the model shows
logic changes only, and an input can be swapped in place: point `Data.inception_file` at
another same-schema file and the projection follows, with no formula change.

**No mortality file is among them.** The death rates come from the core's table factory
(`docs/core.md`, "The table factory"): the tariff chooses `dav2008t_proxy` in the row `mort_table`
of `param_tariff_type.csv` for the active lives and the § 174 run-off and `dav1997ti_proxy` in
the row `mort_dis_table` for the lives in claim, and `Projection` reads both through the one
lookup `tables.q`, the first through the core's cells, the second in its cell
`mort_rate_dis_at_age` at each claim year as the table's select duration. Generation `1994` reads
`vt1990ti_proxy` for the lives in claim instead, a row of `param_table_keys.csv` (decision of the owner,
2026-11-30). The active lives of generation `1994` read `st1986_proxy`, and those of generations `2000`,
`2004` and `2007` read `dav1994t_proxy`, four rows of `param_table_keys.csv` (decision of the owner,
2026-11-30); generation `2008` and later keep `dav2008t_proxy`. Generations `2022` and `2025` read
`dav2021ti_proxy` for the lives in claim, a DAV 2021 I proxy built like `dav1997ti_proxy` at 0.41 (men) and 0.53
(women) of its level, through two rows of `param_table_keys.csv` (decision of the owner, 2026-11-30); the points of
these generations, the anchor cell among them, change, and the other generations keep `dav1997ti_proxy`. The tables' parameters are rows of
`core/Core/Data/param_tables.csv`.

| Reference | Cells | File | Contents and provenance |
|---|---|---|---|
| `model_point_file` | `model_point_table()` | `model_point_table.csv` | Twenty-three model points, the thirteen of the tariff and behind them the ten schema points of the schema build, each computed as the point it descends from (`technical-notes.md`). **Point 1 is the worked-example anchor cell** (aktiv / F30 / BG1 / 1 500 € a month / cover and benefit to 67 / no *Karenzzeit* / monthly). Points 2–13 exercise the unisex twin, the occupational factor, the `dynamik` form, a *Karenzzeit*, an in-force active policy, an in-force claim, an *Endalter* of 60, a *Leistungsendalter* below the *Versicherungsdauer*, the *AU-Klausel*, a *Risikozuschlag*, both escalations off, and a premium override. **The one file with no `provenance` column** — a model point is a configuration, not an assumption, and it is the only exemption from delib's second ruling |
| `inception_file` | `inception_table()` | `inception_table.csv` | Annual *Invalidisierungswahrscheinlichkeit* by attained age 18–66. **[std]** two-slope Gompertz proxy `0.00110 × 1.06^(min(x,45)−30) × 1.13^(max(x,45)−45)`, unisex and **gross of declinature**; DAV 1997 I is DAV property and is **not shipped** [R16]; generation `1994` reads the Verbandstafel 1990 rows of the file instead (decision of the owner, 2026-11-30). **The anchor a replacement must preserve is `inc_rate(30) = 0.001100`**, with the age shape and a declaration of whether it is gross or net of declinature |
| `claim_duration_file` | `claim_duration_table()` | `claim_duration_table.csv` | `recov_rate` by claim year 1–10, row 11 the ultimate. **[std]**; DAV 1997 RI is not shipped [R16]. **What must be preserved is the duration shape** — reactivation 0,250 in claim year 1 falling to 0,006 and near zero after about five years. A flat reactivation rate is worth roughly a factor of two on projected benefit. The select factors of disabled-lives mortality, on the same duration, are items of the table factory's `dav1997ti_proxy` |
| `occupation_file` | `occupation_table()` | `occupation_table.csv` | The five *Berufsgruppen* with loadings and labels: BG1 1,00, BG2 1,40, BG3 2,10, BG4 3,00, BG5 4,50. **[std]**, anchored at 1,00 for office and 3,00 for the reference manual class inside the recalled 2×–4× band [S6]. Carrier classifications are **not comparable with one another** |
| `lapse_file` | `lapse_table()` | `lapse_table.csv` | Annual *Stornoquote* by policy year 1–5, row 6 the ultimate: 4,0 / 4,0 / 3,5 / 3,0 / 2,5 / 2,0 %. **[std]**, and **low by the standards of every other delib product** — a product fact, not a modelling choice, because cover cannot be replaced once health has changed [S16]. The 30-day *Widerruf* sits inside year 1 [REG-R23] |
| `prem_freq_file` | `prem_freq_table()` | `prem_freq_table.csv` | `instalments` (1 / 2 / 4 / 12) and the *Ratenzahlungszuschlag* `prem_freq_load` (1,00 / 1,02 / 1,03 / 1,05). **[std]**: the ladder is the recalled German market convention and no retrieved document confirms it |
| `param_file` | `param()` | `param_tariff_type.csv` | The tariff-type parameters by `item`, each with its `value`, `basis` and `provenance`; the house-wide, technical and statutory items, the check tolerance `check_tol` 1e−8 (a float comparison tolerance, not an actuarial assumption) and the run-off `runoff_months` of § 174 Abs. 2 VVG among them, are in the core file `core/Core/Data/param_core.csv`, read by the same `param()`; `uv run python tools/params.py berufsunfaehigkeit` lists every item the tariff reads with its value, layer, basis and provenance |

Every file but the model point table carries a **`provenance` column**, one tag per row —
delib's second ruling, and it is machine-checked.

## The published identities

Seven `check_*()` cells, each a no-argument `bool` over all `t` with a per-`t` residual.

**`check_net_cf` — delib ruling 1, in one line:**
`net_cf(t) = prem_inst_pp(t) × pols_prem(t) + prem_deferred_cf(t) − claims(t,"BU_RENTE") − claims(t,"REINTEGRATION") − claims(t,"LAPSE") − expenses(t) − claim_expenses(t)`.

The premium leg is deliberately rebuilt from the *Zahlbeitrag* **actually billed** times the
premium-paying count rather than read from the frame's `premiums`, and the claims kind by kind
where `net_cf` subtracts their total, which makes it a reconciliation rather than a restatement
of `net_cf`'s own formula: it fails if `premiums` came to be weighted by `pols_if`, not `pols_prem`.

| Check | Identity |
|---|---|
| `check_states` | `pols_if(t) = pols_actv(t) + pols_dis(t) + pols_runoff(t)` |
| `check_pols_roll_fwd` | `pols_if(t+1) = pols_if(t) − pols_death(t) − pols_lapse(t)` |
| `check_dis_roll_fwd` | `pols_dis(t+1) = pols_dis(t) − pols_death_dis(t) − pols_recovery(t) + pols_inception(t)` |
| `check_runoff_roll_fwd` | `pols_runoff(t+1) = pols_runoff(t) − pols_death_runoff(t) − pols_reactivation(t) + pols_recovery(t)` |
| `check_prem_split` | `prem_charged_inst_pp(t) = prem_inst_pp(t) + prem_rebate_inst_pp(t)` |
| `check_cover_end` | `claims(t,"BU_RENTE") = 0` wherever `age(t) ≥ benefit_end_age()`, and `premiums(t) = 0` wherever `age(t) ≥ cover_end_age()` |

`check_pols_roll_fwd` is **trivially zero by construction** — `pols_if` is defined by exactly
that recursion — and is published because it is the notes' own identity. `check_states` is the
one that is **not** trivial: `pols_if` is built off the two exits rather than as the sum of the
three ledgers, so comparing it against them catches a life that leaves one ledger without
arriving in another, or arrives in two. The first fixes the definition, the second tests it.

## Modules that are off in the base run

| Module | Switch | Off value | What it does |
|---|---|---|---|
| *AU-Klausel* | `au_uplift`, gated by `au_klausel` | `1.00` | Multiplies the inception rate. Model point 10 has the clause **on** with the uplift at 1,00, so the switch is demonstrably inert. The **clause** is documented — six months of continuous certified *Arbeitsunfähigkeit*, or four plus a specialist prognosis; the AU pension equal to the *BU-Rente*; a cap of 24 months per contract at one carrier and up to 36 at another; set off against a later BU award [S4] [S6] [S8] [S12]. What no retrieved source quantifies is the **loading** it puts on incidence, so shipping a number would still be an invention |
| *Beitragsdynamik* | `dyn_rate`, gated by `premium_form`; end `dyn_end_m` | `0.00` on the `level` form; `dyn_end_m` `0` (never ending) | Escalates the insured *BU-Rente* and the annual *Bruttobeitrag* together on each policy anniversary; 3 % on model point 4. With `dyn_end_m` above 0 the increases stop after that policy month (the step of policy year `j` falls in month `12 j + 1` and is taken only if that month does not lie after `dyn_end_m`); the premium and the *BU-Rente* keep the last level. Not an event column: it neither reads `event_acts` nor the valuation date |
| *Wiedereingliederungshilfe* | `wiedereingliederung_m` | `6`, and `0` on model point 12 | Monthly *Renten* paid on each **completed** run-off |
| *Leistungsdynamik* | `annuity_esc_rate` | `0.02`, and `0.00` on model point 12 | In-claim escalation on each onset anniversary |
| *Leistungsdynamik* nach Index | `benefit_index_type` | `fixed` on every point | On `index` the escalation is `param("benefit_index_rate")`, `0.02`, the annual change of the index, in both orders; `fixed` reads the column unchanged, no error |
| *Risikozuschlag* | `rating_factor` | `1.00` | A multiplier on the *Bruttobeitrag* alone |
| Additiver Zuschlag auf die Invalidisierung | `rating_add_permille` | `0.0` | Raises the annual inception rate by `rating_add_permille / 1000` after all factors, capped at 1, in both orders; the monthly rate follows. Shipped at 0 on every point |
| Kosten der Risikoprüfung | `rating_kind` | `none` | On any other value, 150 € (`load_acq_pp_once`, `rating_acq_pp_once()`) once at conclusion: in the equivalence of the premium (`PV_rating`) and, on a new-business point, as the acquisition expense of the first month. The reserve reads no cost. Shipped at `none` on every point but model point 17, a new-business point with `rating_kind` `medical`, which carries the 150 € |
| Premium override | `prem_current_pp` | `0.0` = derive by equivalence | Model point 13 supplies 2 400,00 € p.a. instead; a premium stated in `prem_gross_level_pp`, 0 on every shipped point, would stand as the *Bruttobeitrag* after the *Risikozuschlag* |
| Beitragsanpassung (§ 163 VVG or agreed change) | `prem_adj_m`, with `prem_adj_factor` | `0` (never), factor `1.0` | From policy month `prem_adj_m` the *Bruttobeitrag* is the agreed factor times the premium of the conclusion, `prem_gross_level_pp_changes()`; the instalments, the *Zahlbeitrag* and the *Beitragsdynamik* follow it. The *BU-Rente*, the reserve, the net premium, the acquisition cost and the *Beitragssumme* stay on the premium of the conclusion. A past month acts in no month |

Model point 12 is the anchor with both escalations off: its equivalence gives 824,13 € against
the anchor's 964,76 €, so the *Leistungsdynamik* and the *Wiedereingliederungshilfe* together
are worth **140,63 € p.a.**, 14,6 % of the *Bruttobeitrag* — not additively, because both are
paid out of the same claim population.

Three constructions the notes describe are **not implemented**, each because doing so would
stack an unsourced assumption on an already-**[std]** basis: **lapse selection** (strongly
selective in BU, so a non-selective rate understates the surviving book's inception rate —
direction known, size not); **premium-shock lapse** (take-up of the *Beitragsdynamik* increases
is folded into the **effective** `beitragsdyn_rate` instead, which keeps the equivalence
acyclic); and the ***Nachversicherungsgarantie***, needing both a take-up assumption and an
anti-selection loading on the incremental cover.

## Sign convention

`net_cf` is **income positive** — the *Bruttobeitrag* in, the *Beitragsverrechnung* and the
back payment of deferred premiums (`prem_deferred_cf`) in, claims and expenses out — which is the notes' own orientation and the library-wide sign. `liability_cf`
publishes the same stream outgo-positive, `liability_cf(t) = −net_cf(t)` exactly, and both are
columns of `result_cf()` so the identity is verifiable in the frame rather than only in prose. A
Solvency II best estimate is `Σ v(t) × liability_cf(t)` over the relevant risk-free term
structure, plus a risk margin [REG-R1] [REG-R2] [REG-R4]; **nothing in this library discounts**,
and `rechnungszins` appears only inside the equivalence.

The shape to expect is a large first-month strain — the whole acquisition charge falls in month
0, 892,40 € of the 901,50 € of expense against an 84,42 € instalment, so `net_cf(0) = −842,46
€` — then thin positive margins that decay, cross zero between months 264 and 265 at attained
age 52, and reach −77,52 € in the last month. That crossing is the *Deckungsrückstellung* this
model does not compute being built and run down.

`expenses` carries the acquisition, the proportional loading and the flat charge, the flat charge only on the *Stammscheibe* of its contract (`stamm_factor()`, docs/core.md, "The contract and its slices", rule 2), so a *Dynamik* or other non-*Stammscheibe* slice carries no flat administration in its cash flow; the one-off risk-check cost `rating_acq_pp_once()` sits in its acquisition part, on the same first-month rule as the acquisition rate (zero except on model point 17, whose `rating_kind` is `medical`). The *Leistungsbearbeitungskosten* are `claim_expenses`, separate because they scale with
**claims** rather than policies; commission is not a line at all, sitting inside `acq_bsum_rate()`, which reads `load_acq_bsum_once` (2,5 % of the *Beitragssumme* at the cap, 4,0 % for the earlier generations) or, on the *Maklerweg* (`sales_channel` `makler`, not a `net_tariff`), `load_acq_makler_bsum_once` (4,0 % in every generation, commission inclusive), or, on the direkt channel (`sales_channel` `direkt`, not a `net_tariff`), `load_acq_direkt_bsum_once` (0,5 % in every generation, no commission in it), and the premium-related proportional cost rises by `acq_run_prem_direkt` (2,5 percentage points, 9 % to 11,5 %) over the whole premium term. The same rates price the premium in the equivalence; the reserve reads no cost.

**Result columns of the schema build.** Behind the columns of its statement `result_cf()` carries fourteen more, `res_tariff`, `zzr`, `claims_annuity_bonus`, `prem_deferred_cf`, `claims_lump_sum`, `res_claim`, `pols_paid_up`, `claims_au`, `claims_ci`, `claims_care`, `claims_assist`, `surplus_payout`, `prem_refund` and `pols_pending`, the result columns the schema of the result tables gives this product class (`docs/vorbau.md`). They stand outside `net_cf`, `liability_cf` and every check but the one-off payments `claims_lump_sum`, `claims_assist` and `prem_refund`, claim kinds of `claims`; `res_tariff`, `res_claim` and `zzr` hold the *Deckungskapital* of the first order and its *Zinszusatzreserve* (technical notes, "The reserve"); the others are zero in every month, except `surplus_payout`, which is the surplus share of the premium paid out under the use `bar` (technical notes, "The surplus paid out under `bar`"). The technical notes list them with the quantity each is to hold.

## Naming

Cells follow lifelib's `basiclife/BasicTerm_S` and `savings/CashValue_SE` wherever those models
have an analogue: `pols_*` for policy counts, plural nouns for cash flows, `*_rate` for **annual**
rates with `*_rate_mth` for their monthly equivalents, `*_pp` for per-policy amounts,
`claims(t, kind)` with an uppercase `kind` string, `pols_if_at(t, timing)` for the end-of-month
read, and `check_*()` / `check_*_resid(t)` for the identities. The full symbol mapping lives in
the `Projection` Space docstring.

The **monthly cohort-vector chassis** is shared with frlib's `Dep_FR_S` (*assurance
dépendance*): `dis_cohorts` ↔ `dep_cohorts`, `pols_dis_dur(t, z)` ↔ `pols_part_dur` /
`pols_tot_dur`, `seed_claim_dur` ↔ `seed_dur`, and `cohort_len`, `rente_pay_pp(t, z)`,
`pols_prem` and `pols_recovery` mean the same thing on both. `pols_runoff_slot` is this
model's counterpart of `Dep_FR_S`'s `pols_red` — a small holding ledger a naive
implementation omits, which is a first-order error in both. Inside this library,
`Pflege_DE_S` is the other monthly multi-state model and shares the **vocabulary** —
`pols_prem`, `pols_if_at`, `check_states`, `check_pols_roll_fwd` — but not the cohort
vectors: its ledgers (`pols_karenz(t, g, z)`, `pols_grad(t, g)`, `pols_pg(t, g)`,
`pols_reactiv`) are indexed by *Pflegegrad* rather than by claim duration.

Five names needed care:

| Notes | Cells | Why |
|---|---|---|
| `κ` vs `ρ` | `occ_factor` / `rating_factor` | One loads the inception rate and moves every claim; the other loads the *Bruttobeitrag* and moves nothing else |
| `R(t)` vs `R_p(t, z)` | `bu_rente_pp` / `rente_pay_pp` | The **insured** *BU-Rente* on the policy clock against the amount **in payment** on the onset clock |
| `L(t)` vs `L_p(t)` | `pols_if` / `pols_prem` | In force against premium-paying: the difference *is* the *Beitragsbefreiung* |
| `i(x)` vs the composed rate | `inc_rate_base` / `inc_rate` | The table rate and the rate after κ, α and υ, published separately so a substituted table already net of declinature is visible |
| `l_r(t,k)` vs `V_r(t,k)` | `pols_runoff_slot` / `runoff_val` | A count and a value: the run-off carries frozen *BU-Renten*, so both are needed |

`claim_status`, `au_klausel` and `claim_duration_m_init` drive little or nothing in the base
parameterization and are exposed as documented cells rather than dropped: a silently missing
column is worse than an inert one. `sex` selects the sex both mortality tables are read at for
the best estimate and never reaches the premium.

## Standardizations used

Everything in this table is **[std]**. The product is unusually **[std]**-heavy and that is the
correct outcome, not a defect: the *mechanics* are well established and cited above, and it is
only the *levels* that no retrievable document supplies.

| Standardization | Value | Rationale |
|---|---|---|
| Inception table | `0.00110 × 1.06^(min(x,45)−30) × 1.13^(max(x,45)−45)`, anchored at `i(30) = 0.001100` | DAV 1997 I is not public and is not shipped [R16]. The **shape** is what the research establishes — flat to 30, moderate through the forties, sharply accelerating after — and the level is anchored so the worked example reproduces exactly. Generation `1994` uses the Verbandstafel 1990 rates instead: the shipped rates times 0.73 at age 20, 0.75 at 30, 0.90 at 40, 1.05 at 50, 1.24 at 60 and 1.12 at 64, linear between, the ends held (decision of the owner, 2026-11-30) |
| Occupational loadings | BG1 1,00 … BG5 4,50 | One base table with occupational loadings is how German BU pricing works; the 1,00 / 3,00 anchors sit inside the recalled 2×–4× manual/office band, the rest interpolated geometrically. **No retrieved document supports the classification**: the NÜRNBERGER AVB was read in full for the 2026-08-30 pass and never uses the word *Berufsgruppe*, and no *Berufsgruppenverzeichnis* is published at a public address [S6] |
| Reactivation table | 0,250 → 0,006 by claim year | DAV 1997 RI is not shipped [R16]. Front-loading is the established shape; the levels are construction, and there is **no age-at-disablement dimension**, which the real table has |
| Active-lives mortality | **0,75 ×** the table factory's `dav2008t_proxy`, `0.00022 + 2.8820182383e-05 × 1.10^age` for a man and `0.00016 + 2.1653029589e-05 × 1.10^age` for a woman | DAV 2008 T is not shipped [R17]. A first-order Makeham proxy, an insured-lives *Todesfall*-character shape, not a population table; `mort_be_factor` 0,75 is the step to the best estimate, the first-order margin of DAV 2008 T being 34 % (bib `DAV-Fortbildung/DAV vor Ort/Niedersachsen-Bremen/NBr-2022-11-08_Keil_Klimwandel-und-LV.pdf` p. 4) |
| Disabled-lives mortality | the table factory's `dav1997ti_proxy`: `0.00140 × 1.095^(age−30)` times 1,2 for a man and 0,8 for a woman, times its select factors 3,0 / 2,0 / 1,6 / 1,4 / 1,3 / 1,2 by claim year | DAV 1997 TI is not shipped [R16]. The table stands at the best-estimate level and is read without a factor; the split by sex is set so that a blend of half men gives the unisex level. On the anchor at 30 it is 8,3 times active mortality at claim duration 1 and 3,3 times ultimately; the ratio moves with age and sex and is never 1 |
| `accept_factor` | **0,75** | The *Anerkennungsquote*, set against the German BU claim acceptance in bib `DAV-Fortbildung/Tagungen/2022_11_Herbsttagung/HTG22_Tag1_LEBEN_Kurz-Schiergens.pdf` p. 30 [R21] [R20] (acceptance of 2026-11-09; was 0,80, recalled at 75–80 % and unverified). Applied to the **inception rate**, on a table that is gross of declinature |
| `au_uplift` | **1,00** everywhere | No source quantifies the *AU-Klausel*'s effect on incidence. An inert switch is honest; an invented loading is not |
| Lapse table | 4,0 % falling to 2,0 % | No German insurer publishes a BU *Stornoquote*. The level is low, which is a product fact [S16]; **lapse selection is not modelled**, and the direction of that error is one-sided |
| Monthly conversion | `p_m = 1 − (1 − p)^(1/12)` on every annual rate | One convention applied uniformly to `i`, `r`, `q^a`, `q^i` and `w` |
| Processing order | mortality → lapse → inception; then disabled deaths → terminations; then the run-off | Taking incidence first gives `0.000068776010` against `0.000068540138` in month 0 — 0,34 %, compounding over 444 months |
| First-order loads | 1,30 / 0,70 / 0,70 / 0,60, **no lapse** | Prudence for a disability product forks: higher incidence, lower reactivation, lower disabled and active mortality, and no anticipation of a favourable decrement. The two mortality loads stand on the unisex blend of their tables, `unisex_mix_male` 0,50, or for the generations of the own sex (`mort_tariff_unisex` 0) on the rate of the insured's own sex; the active one on a first-order death table, 0,60 = 0,80 × 0,75, so the first order stays 20 % below the best estimate |
| `rechnungszins` | **1,00 % p.a.** | The *Höchstrechnungszins*. **The figure is sourced**: DeckRV § 2 Abs. 1 fixes it "auf 1 Prozent", and § 2 Abs. 2 makes the rate used at conclusion apply for the whole term [R13]. **The 1 January 2025 commencement is not in the consolidated text and stays `[unverified]`** [REG-R15]. Used only in the equivalence. A model-point column, fixed at conclusion for the whole term; every shipped point carries this rate |
| `pols_if_init` | **1,0** on every model point | The policy count a model point stands for, the opening value of `pols_if`: the model is a per-policy probability projection. A model-point column since phase 3, where it was the literal 1.0 |
| `load_acq_bsum_once` | **2,5 % of the *Beitragssumme***, once at issue; **4,0 %** for the generations `1994`, `2000`, `2004`, `2007`, `2008`, `2012` and `2013` (issue up to 2014) | Sits **at** the § 4 DeckRV *Höchstzillmersatz*: "Der Zillmersatz darf 25 Promille der Summe aller Prämien nicht überschreiten" [R13] [REG-R16], restated by both retrieved AVB as 2,5 % of the premiums payable over the term [S1] [S6]. The ceiling is the only sourced number in the charge structure, and the level is a choice to sit at it. For the seven generations above the rate is the earlier cap of 40 ‰, before the LVRG cut to 25 ‰ from 1 January 2015 [REG-R16] [REG-R20]; the rows are in `param_keyed.csv`, the premium and the costs read them through `param_basis("prem", ...)`, and the reserve reads no cost |
| `load_admin_prem_inst` | **9 % of the *Bruttobeitrag*** | A construction, and **not** because the disclosure does not exist: VVG-InfoV § 2 Abs. 1 Nr. 1 with Abs. 2 and Abs. 4 requires a German BU insurer to state the calculated acquisition costs and the administration costs in euro, and one AVB points the customer to the *Produktinformationsblatt* for them [R12] [S6]. **No PIB was obtained** [S13], so the level here is a choice. A pure risk contract does separately lack an *Effektivkosten* figure, § 2 Abs. 1 Nr. 9 confining that to contracts whose obligation is certain [S14] |
| `load_admin_pp_ann` | **18,00 € p.a.**, charged 1/12 monthly, **uninflated**, on the *Stammscheibe* of the contract only in the cash flow | A German *Verwaltungskostenzuschlag* is fixed in the tariff at conclusion; a per-contract cost |
| `load_claim_assess_pp_once` / `load_claim_admin_pp_mth` | **800,00 €** per inception / **12,00 €** per month in payment | The BU-specific charge a modeller from a term-life background forgets. Flat euro amounts, which is why a heavier class carries a premium below the ratio of its inception rates |
| `prem_freq_load` | 1,00 / 1,02 / 1,03 / 1,05 | The recalled German *Ratenzahlungszuschlag* ladder `[unverified]` — the retrieved AVB name the frequencies (single, monthly, quarterly, half-yearly, annual) but no loading [S1]; it scales *Brutto* and *Beitragsverrechnung* together |
| `beitragsverrechnung` | **0,70**, held constant | Midpoint of the recalled 0,60–0,75 common range inside a 0,50–0,80 band `[unverified]` — **no retrieved document gives a ratio**, though two now state the mechanic in their own words [S6] [S12]. **The largest single parameter uncertainty in the model**, and holding it constant its largest discretionary assumption |
| `annuity_esc_rate` | **2 % p.a.** | Midpoint of the recalled 1–3 % menu. A BU model without in-claim escalation misses the product's dominant long-duration sensitivity |
| `benefit_index_rate` | **2 % p.a.**, read on `benefit_index_type` `index` only | Setzung, decision of the owner, 2026-12-08: the annual change of the index (consumer prices or the statutory pensions) to which an index-linked *BU-Rente* in payment is bound. Read by `annuity_esc_rate()` alone |
| `wiedereingliederung_m` | **6**, paid on the **completed** run-off | Recalled range 3–12 monthly *Renten*. Paying it on every recovery instead overstates it by exactly the run-off's own mortality — 399,59 € against 390,68 € on the anchor cell |
| Run-off values not escalated | no *Leistungsdynamik* inside the three months | Three months is inside one onset anniversary in every realistic case, and it removes a second duration dimension |
| *Karenzzeit* premium | still payable inside it | The *Beitragsbefreiung* runs with the **benefit**, so a life not yet paid still pays |
| *Leistungsendalter* premium | **not** resumed after it | The waiver is read as keyed to the **state**. The alternative reading is defensible and is named |
| Age basis | age last birthday advancing at the **policy anniversary** | The model carries no dates; a date-based implementation carries a fractional offset of at most one year |
| `dynamik` pricing | one equivalence at inception on the whole escalating stream | Internally consistent, acyclic, and **not** the market's annual-repricing practice — recorded rather than corrected |
| The thirteen model points of the tariff | — | Configuration rather than observation: no rate card, no commercial envelope and no *Berufsgruppenverzeichnis* was obtained. One envelope datum did arrive: a retrieved AVB caps total BU, EU and *Grundfähigkeit* entitlement at 60 % of regular annual gross income [S9], which the anchor's 1 500 €/month is well inside |

The only quantities in the model that are **not** standardizations are the structural rules: the
three-month run-off [R3], the *Beitragsbefreiung* while the *BU-Rente* is in payment [S1] [S2],
the *Brutto* / *Zahlbeitrag* pair and its immediate credit [R10] [R14], the unisex rule [R15],
the zero lapse benefit and the absence of a death and a maturity benefit [S1] [R8] [R9], and the
§ 4 DeckRV ceiling the acquisition charge sits at [R13] [REG-R16]. Each of those is now backed by a
document that was read: the statutes as canonical XML, the contractual rules in the GDV model
conditions and four carrier AVB — see `sources.md`.

## Tests

`tests/test_berufsunfaehigkeit_de.py` asserts the frame itself — `list(result_cf().index) ==
list(range(proj_len()))`, so 444 rows `t = 0 … 443` on the anchor cell, ending at the last
index `proj_len() − 1` — then all eighteen printed rows of the notes' worked
example to the cent and the state ledgers to six decimals, the full-precision totals against
the sum-of-rounded-cells the notes also print, the derived *Bruttobeitrag* of 964,7582 € p.a.
reached two independent ways, month 0 rebuilt term by term with a calculator, the first
inception and the first *BU-Rente* from the annual rates, the § 174 run-off traced through one
cohort, the four-way decrement closure, the *Brutto* / *Zahl* ratio surviving aggregation, the
*Beitragsdynamik* variant's twelve printed rows and totals, the seven `check_*` identities with
their residuals, and **one test per numbered modeling pitfall** — eighteen of them. The
whole-model-point-table sweep is **not** here: `tests/test_model_conventions_de.py` owns the
library's single sweep, because a model point's first evaluation is the most expensive thing in
the run.

```bash
python -m pytest lifelib/libraries/delib/tests/test_berufsunfaehigkeit_de.py -q
python -m pytest lifelib/libraries/delib/tests/test_model_conventions_de.py -q -k BU_DE_S
```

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
[R29]: #delib-berufsunfaehigkeit-r29
[R3]: #delib-berufsunfaehigkeit-r3
[R5]: #delib-berufsunfaehigkeit-r5
[R8]: #delib-berufsunfaehigkeit-r8
[R9]: #delib-berufsunfaehigkeit-r9
[REG-R1]: #delib-reg-r1
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R18]: #delib-reg-r18
[REG-R2]: #delib-reg-r2
[REG-R23]: #delib-reg-r23
[REG-R24]: #delib-reg-r24
[REG-R28]: #delib-reg-r28
[REG-R29]: #delib-reg-r29
[REG-R34]: #delib-reg-r34
[REG-R4]: #delib-reg-r4
[REG-R48]: #delib-reg-r48
[REG-R50]: #delib-reg-r50
[REG-R53]: #delib-reg-r53
[std]: #delib-std
<!-- END generated citation links -->
