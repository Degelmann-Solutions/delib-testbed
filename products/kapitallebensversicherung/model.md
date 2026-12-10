# Implementation Notes

**Status:** Draft, 2026-08-29. Built from
[`products/kapitallebensversicherung/technical-notes.md`](technical-notes.md);
the product it implements is specified in
[`product-spec.md`](product-spec.md).

> **This is a mechanics demonstration, not a pricing or reserving result.** The
> contractual mechanics are sourced — the surplus declared as a percentage of the
> *Deckungskapital*, in four carrier wordings that agree on the base and differ on the
> timing and the waiting period [S7] [S18] [S9] [S3], booked into the *Deckungskapital* at
> the *Bilanztermin* [S9], the declared level being revisable annually and capable of being
> zero [S1] [S9]; the *Rückkaufswert* as the *Deckungskapital* on the *Rechnungsgrundlagen
> der Prämienkalkulation* struck at the end of the current *Versicherungsperiode* and
> floored by the five-year spreading [R2], restated verbatim in the model wording [S1] and
> in three carrier wordings [S7] [S18] [S3]; the *Stornoabzug* as *vereinbart*, *beziffert*
> and *angemessen* [R2] [R22], quantified on three different bases by three carriers
> [S3] [S9] [S18] [R30]; the § 165 VVG *Mindestversicherungsleistung* test and the paid-up
> sum bought with the § 169 value [R3] [S1] [S7]; the § 161 VVG substitution of the
> *Rückkaufswert* for the sum insured on a suicide inside three years [R4] [S1]; the ending
> of the contract, and so of the premium, with the death payment [S7]; and both DeckRV
> ceilings, read by the tariff generation of the contract and fixed at conclusion for the whole term [R7] [REG-R15] [REG-R16].
> **Every behavioural and experience assumption is a [std] standardization.** No German
> insurer publishes a mortality basis, an expense loading, a commission scale, a
> terminal-bonus rate or a lapse rate for this product — the six carrier documents read for
> this library contain none of them [S3] [S4] [S5] [S7] [S9] [S18] [S11] [S12] [S13] — and
> the DAV tables — **DAV 2008 T** here — are the property of the Deutsche
> Aktuarvereinigung, are not public and are cited by name rather than redistributed [R14]
> [REG-R47] [REG-R48]. delib was drafted with HTTP egress blocked and nothing
> retrieved; the citations have since been re-verified, and forty-five of the forty-seven
> entries in `sources.md` now record a document that was opened and read. **That verifies
> the mechanics cited above and none of the levels below**, which no retrieved document
> supplies. Replace the decrement, surplus and expense tables with company data before
> using any number here.

## Run it

```bash
python products/kapitallebensversicherung/run.py
python products/kapitallebensversicherung/run.py 8      # the Bonussystem variant
```

Three lines to the same thing:

```python
import modelx as mx
model = mx.read_model("products/kapitallebensversicherung/KLV_DE_S")
model.Projection[1].result_cf()
```

`Projection` takes a `point_id`; `Projection[1]` is the worked-example anchor cell.
`result_cf()` returns a `DataFrame` indexed by the policy **month** `t` with one column per
cash flow line; `result_cf_annual()` sums it into policy years, which is the view the technical
notes' worked example is stated on; and `result_surplus()` is the **annual** state behind both —
the reserve, the declared rate, the surplus base and credit, the *Überschussguthaben*, the accrued
terminal share and the *Rückkaufswert* at each anniversary. The frames are separate on purpose: a
cash flow statement whose columns do not all sum to its bottom line is one a reader has to know
which columns to skip, and a state table that moves once a year should not be printed twelve times
over.

The model and both its Spaces carry docstrings — `model.doc` describes the product and the
projection basis, `model.Projection.doc` holds the full mapping between the technical notes'
symbols and the cells names, and `model.Data.doc` says what each input file is and, for the
mortality table, what it is *not*.

## Two clocks: a monthly frame over an annual product

`t` is the **policy month index, 0-based and counted from issue**, and
`proj_len() = 12 × policy_term` is the frame's **exclusive** end. The frame is
`t = t_start() … proj_len() - 1`, contiguous, with `t_start() = 12 × duration_init()` —
`duration_init()` being the completed policy **years**, the model point's `duration_m_init // 12`.
The anchor cell publishes **300 rows, `t` = 0 to 299**, and the in-force point 10
(`duration_m_init` = 180) **180 rows, `t` = 180 to 359**. There is no `t = proj_len()` row;
`pols_if(proj_len())` is defined for the closure identities and weights no cash flow.

**Almost nothing on this product is monthly, and the argument of a cells says so.** Cells that
state an **annual account** take a 0-based policy year `k` — the whole pricing block, all three
reserves, the § 169 value, the paid-up purchase, every part of the *Überschussbeteiligung*, the
*Stornoabzug* band and the expense inflation. Cells that state a **month** take `t` — the in
force, the claims, the premium instalments and every `result_cf()` column. `duration(t) = t // 12`
is the bridge, `age(t) = age_y(duration(t))` steps on the anniversary,
`policy_year(t) = duration(t) + 1` is the contractual 1-based label, and
`is_anniv(t) = (t % 12 == 11)` marks the month the annual machinery acts in.

The decrement rates take `t` and return the **year's annual** rate — the vectors the notes tabulate
— while `mort_rate_mth(t)` and `lapse_rate_mth(t)` are what the recursion applies, each
`1 - (1 - r)^(1/12)`, so twelve of each compound back to the year's rate. That is what leaves the
whole annual layer **bit-identical** to the annual-step model this replaced: `pols_if` at every
anniversary is unchanged, and with it every reserve, every declared credit and every ledger
balance. `result_surplus()` is row for row the table it always was.

**What a mid-year exit is paid.** A claim in a non-anniversary month is paid the balances standing
at the **last** anniversary — `av_sur_close_pp`, `bonus_si_close_pp`, `term_bonus_close_pp` and
`res_guar_close_pp` — because the *Überschussdeklaration* has not happened yet. On a *gezillmert*
contract that makes the guaranteed leg of a surrender exactly **zero through the whole first policy
year**, which is the consumer fact this product is best known for and one the annual grid could not
express: it had to pay a month-0 surrender the value the coming anniversary would close at.
The one exception is the guaranteed leg of a surrender of a **monthly payer** (task decision of 2026-11-27, footnote 116
of `product-spec.md`): `surr_guar_close_pp` interpolates it linearly between the two anniversaries, in the months run,
and reaches the closing value at the anniversary; a switch of `param_tariff_type.csv` turns that off. The balances stay
on the step.
On top of those balances, a leaver is paid the pro rata share of the year's declared surplus for the
months of the year that have run, `surplus_prorata_pp` (task decision of 2026-11-27, footnote 113); the
balances themselves are not accrued pro rata.

**What that meant for the input files.** No CSV value changed, in this conversion or in the earlier
move to a 0-based frame. Every time-like key column keeps its own scale:

| File | Column | Decision | Why |
|---|---|---|---|
| `lapse_table.csv` | `policy_year` (1–40) | **unchanged**; read as `policy_year(t) = duration(t) + 1` | A contractual, 1-based policy-year label, not the frame's `t`. The 6,0 % spike belongs to *policy year* 12, which the model reads across months 132 to 143 |
| `surplus_rate_table.csv` | `policy_year` (1–40 per scenario) | **unchanged**; read as `k + 1` | The same label, on the same scale, for `decl_rate` and `term_rate`, both annual; the column `ans_rate` is no longer read (footnote 110) |
| `model_point_table.csv` | `duration_m_init` | **in months** since the schema build, twelve times the former `duration_init` | An **elapsed count** of completed policy **months**; the model reads its completed years, `duration_init() = duration_m_init // 12`, which *is* `k_start()`, and `t_start()` is twelve times that |
| `model_point_table.csv` | `pup_m` | the **first paid-up policy month**, 1-based, since the schema build; was `bfz_year`, the 1-based policy year at whose end the election falls | 0 means "never" and has to stay free. The model maps it to that policy year, `bfz_year() = (pup_m - 1) // 12`: the election falls at the end of the 0-based policy year `bfz_year - 1` — month `12(bfz_year - 1) + 11` — and `is_paid_up(k)` is `k >= bfz_year()` |
| `model_point_table.csv` | `issue_year` | **unchanged** | A calendar year and a cohort key, not a point on the frame |
| `deckrv_table.csv` | `generation` (was `issue_year`) | **changed**, decision of 2026-11-26 | The ceilings are read by the tariff generation `tariff_generation()`, not by the year of issue; `tariff_generation` is the key of the point, and the file's rows are its generations |
| (no file) the death rates of the table factory | attained age | **unchanged** | An attained age, reached through `age(t)`, and the rates stay **annual** |

`prem_freq_table.csv` carries no time-like column at all — but its `instalments` column,
which the annual grid could not use for anything, now sets the premium collection cycle.

## The declared rate is a total, not an add-on — the German delta

This is the one thing about the product a reader arriving from a US or UK participating
model will get wrong, and it is a subtraction rather than an addition. The *laufende
Verzinsung* **is** the *Garantieverzinsung* plus the *laufende Zinsüberschussbeteiligung*
[REG-R53], so on the anchor cell a declared 2,70 % — Allianz's 2025 rate for its combined
classic life-and-annuity book, as reported by the trade press [R26] — against a 1,00 %
guarantee [R7] [R15] is a **1,70 pp** credit and never 2,70 pp on top of 1,00 pp:

```
zins_ueberschuss_rate(k) = max(0, decl_rate(k) - rechnungszins())
```

The interest-surplus rate is **derived and never an input**, and both halves of that line
are load-bearing. The outer `max` is what keeps the `nil` scenario honest: the declared
rate is then below the guarantee, which the reserve roll-forward still meets in full, so
the surplus is zero rather than negative. Model point 14 runs that path.

The base it multiplies is the ***Deckungskapital*** — "in Prozent des maßgeblichen
Deckungskapitals" [S7], the reserve "um ein Jahr mit dem Rechnungszins abgezinst" [S18] —
`surplus_base_pp(k) = max(res_pp_at(k, "AFT_INT"), 0)` — the **closing** guaranteed
reserve of the year, not the sum insured and not the premium. The inner `max` guards the
other end: a *gezillmerte Deckungskapital* is negative at issue, and a positive rate on a
negative base credits a negative surplus. **On the shipped 25 ‰ basis that guard is
inert**, because the base is the closing reserve and it is already +570,75 € in the first
policy year (`k` = 0) against an opening −1 252,53 €; it is not inert at the pre-2015 40 ‰
ceiling [R7] [REG-R16], where that closing reserve is −190,22 € and the credit is nil. The test
suite exercises both, the second on a 2014-cohort copy of the anchor cell rather than by
asserting a behaviour the base run does not show.

## A stepped Rechnungszins for the single premium

A single premium (`prem_term_m` = 12) over a term of at most `int_step_max_term` = 8 years, with
`int_step_id` = `treppe_a` or `treppe_b`, is priced and reserved on a stepped *Rechnungszins*: the
contract's `rechnungszins` less `int_step_drop` = 0,005, in the first `int_step_a_years` = 3 policy years for
`treppe_a` and in every year of the term for `treppe_b`. Every other point keeps its rate in every year.

The discount is a product of the years' own factors. `disc_factor(y)` is `v(0, y)`, the core's first-order
annuities and benefits read it, and `pv_benefit_fut(k)` and `ann_due_prem_fut(k)` discount from `k` with
`v(k, ·)`; the Fackler roll-forward `res_pp_at(k, "AFT_INT")` runs at the year's rate `int_rate_yr(k, "res")`.
So the equivalence, the three reserves and `check_res_roll_fwd` close on the stepped basis as on the flat one.

The interest surplus stays the declared total less the year's guarantee, `max(0, decl_rate(k) −
int_rate_yr(k, "bonus"))`: in a stepped year the guarantee is 0,5 pp lower, so the surplus is 0,5 pp higher
and the declared total is unchanged. The step is a **[std]** decision of 2026-11-26, the corpus holds no
stepped rate. It is inert on every shipped point, since `treppe_a` appears on points 18 and 24 only, on level
premiums of 25 and 30 years. The monthly tariff reserve and *Zinszusatzreserve* columns, `res_tariff` and
`zzr`, still read the flat rate through the core's `res_values` and are outside every check.

## Three reserves, and the one the customer gets

The product has three constructions and needs all three. They are the **premium-paying**
constructions throughout, computed on the full `sum_assured` over the whole remaining
term; only `res_pp` switches to the paid-up basis.

All four take the **policy year `k`**, not the month: the *Deckungskapital* of this tariff is
defined at anniversaries and the monthly frame does not interpolate it.

| Cells | What it is | On the anchor cell at `k` = 0 |
|---|---|---|
| `res_net_pp(k)` | The net prospective reserve, no acquisition cost at all | 0,00 € — the equivalence principle stated as a reserve |
| `res_zill_pp(k)` | The *gezillmerte Deckungskapital* the insurer holds | **−1 252,53 €**, exactly `-zillmer_amount()` |
| `res_min_pp(k)` | The § 169 Abs. 3 VVG floor: the same net reserve with the acquisition cost spread **evenly over the first five contract years** [R2] | −1 252,53 €, equal at duration 0 |
| `res_guar_pp(k)` | `max(res_zill_pp(k+1), res_min_pp(k+1), 0)` — the § 169 value at the **end** of year `k` | 776,70 €, the floor already binding |

`res_guar_pp` reads the reserves at `k + 1` because § 169 Abs. 3 strikes the value *zum
Schluss der laufenden Versicherungsperiode* and not at the cancellation date [R2], and it
takes the maximum because the *Mindestrückkaufswert* is a floor on the **value**. On a
long *gezillmert* contract the floor **normally binds**: `ann_due_prem_fut(k) /
tariff_annuity()` falls roughly linearly over `m` years while `max(0, 1 − k/5)` reaches
zero after five, so the two coincide only at durations 0 and `m`. `res_guar_pp(11)` — the
value struck at the end of the twelfth policy year, so the reserves read at `k` = 12 — is the
floor's 22 413,46 € against a Zillmer reserve of 21 722,40 €: 691,06 € the customer would lose to
a model that published the Zillmer reserve alone as the surrender value.

Model point 13 (`zillmer_on = 0`) makes all three coincide at every duration and the floor
slack, which is the invariance test; model point 2 (`prem_term_m = 12`, `prem_term() = 1`) reverses the ordering
from the first anniversary, a single premium leaving almost nothing to amortise. Both are
the right answer rather than degenerate cases. Note that the acquisition cost is charged
in the **premium** either way: `zillmer_on` enters `zillmer_amount`, a *reserving* quantity,
and not the pricing equation. `zillmer_on = 0` is a **[std]** switch, not an observed
market option: § 4 DeckRV sets a ceiling rather than a mandate [R7], and every carrier
wording read here applies the *Verrechnungsverfahren* [S7] [S9] [S18].

## Beitragsfreistellung is not a lapse, and it can fail

§ 165 VVG converts the contract to a reduced *beitragsfreie Versicherungssumme* bought
with the § 169 value, `bfz_si_pp() = res_guar_pp(e) / pu_single_prem(e + 1)` with
`e = bfz_year() - 1` [R3]. `bfz_year` is the **contractual, 1-based** policy year at whose end
the election falls — the column keeps that scale because 0 has to stay free to mean "never" —
so the election year is period `e` and the contract is paid-up from period `bfz_year` onwards. The policy **stays in `pols_if`** — only a *Kündigung* removes it — with that
reduced sum in place of `sum_assured()`, no further premium and a reserve
`bfz_si_pp() * pu_single_prem(k)`. On model point 11 the election at the end of policy year 10
(`k` = 9, so the last premium month is `t` = 119) leaves `pols_if` bit-identical to the anchor's
while the paid-up sum falls to 21 403,08 € and the maturity benefit from 65 227,99 € to
31 621,11 €.

**A contract already paid-up at the valuation date** (decision of 2026-11-26) does not re-derive its sum
from an election. Where `prem_status` is `paid_up`, or the paid-up state is reached through a `pup_m` before the
valuation date, and the model point's `paid_up_si_init` is above 0, `bfz_si_pp()` is `paid_up_si_init()`,
the Bestandswert, and `is_paid_up(k)` holds without the minimum test, which the sum met when it was bought.
Otherwise the election rule above applies. No shipped model point is paid-up at the valuation date. See
`technical-notes.md`, "The paid-up sum of a contract paid-up at the valuation date", and footnote 42 of
`product-spec.md`.

**A partial Beitragsfreistellung** (decision of 2026-11-26) takes the model point's `bfz_share` below 1. The
election at `pup_m` then makes the share `bfz_share()` of the contract paid-up, `pu_share(k) = bfz_share()` for
`k >= bfz_year()` where the paid-up sum `bfz_share() · bfz_si_pp()` reaches `bfz_min_sum`, and the core's state stays
`paying` (`pup_start_mth()` is -1). The rest of the contract pays on, with its premium and its sum insured in
proportion. Every share-dependent cell blends the two parts through `pu_share(k)`: `sum_insured_pp(k)` for the sum,
`res_pp` and `res_guar_pp` for the reserve and the guaranteed value, `prem_pp` for the premium, `res_paid_up_pp` for the
paid-up administration. `bfz_fails()` is true only where the partial sum falls short. See `technical-notes.md`,
"The partial Beitragsfreistellung", and footnote 43 of `product-spec.md`. No shipped point carries a share below 1 with
an election.

**Premium arrears** (decision of 2026-11-26). The model point's `arrears_pp_init` is the premium owed per policy at the
valuation date. It is set off against the benefit of each exit, floored at zero: the *Rückkaufswert* in `surr_value_pp`
(after the open acquisition cost), the death benefit in `benefit_death_pp` (on the suicide share through the net
surrender value) and the *Ablauf* in `benefit_maturity_pp`. A *Beitragsfreistellung* is settled at the exit of the
paid-up contract, not at the election: `bfz_si_pp()` is unchanged, because the § 169 purchase closes on it in
`check_res_roll_fwd`. The reserves and `res_surr_pp` are not net of the arrears. Point 20 carries 100,0 (and point 24,
which descends from it); the others 0,0. See `technical-notes.md`, "The premium arrears (*Beitragsrückstand*)", and
footnote 44 of `product-spec.md`.

**Premium default** (decision of 2026-11-26). A contract with `prem_status` `arrears` pays no premium for
`arrears_m_to_paid_up` months (2, `param_tariff_type.csv`; 3 for a point of layer `direct`, item `arrears_m_to_paid_up_direct`, decision of 2026-11-27) from the valuation date; the instalments falling due in them
accrue as arrears (`prem_owed_inst_pp`, `arrears_accrued_pp`) on top of `arrears_pp_init`, and `arrears_bal_pp(t)` is
what each exit sets off. From then the contract is `paid_up`, and its paid-up sum is read as the election at the end of
the policy year those months fall in (`arrears_paid_up_year`, through `bfz_year`). No shipped point is in arrears. See
`technical-notes.md`, "Zahlungsverzug", and footnote 45 of `product-spec.md`.

**Reinstatement** (decision of 2026-11-26). The model point's `reinstate_m` (counted from 1, as `pup_m`) makes a
*beitragsfreie* contract premium-paying again from the first anniversary at or after that month, insured again for the
original sum insured. The reserve it holds at that anniversary is kept, and the new net premium is struck to carry it over
the remaining *Beitragszahlungsdauer* (`reinst_prem_net_pp`); the cash premium is that net premium loaded by the original
loading factor (`prem_level_pp`). No acquisition cost is charged again, so the reinstated reserve is not zillmered. Point 21
carries 133 with no election, so the rule is inert in the base run. See `technical-notes.md`, "The reinstatement", and
footnote 46 of `product-spec.md`.

**Premium deposit** (*Beitragsdepot*, decision of 2026-11-26). A contract may carry a deposit of `prem_deposit_pp_init` per policy
at the valuation date. While it reaches, each premium instalment is drawn from it (`deposit_draw_pp(t)`) and `premiums(t)` collects
the rest; it earns `deposit_rate` = 1,0 % a year, compounded monthly (`deposit_bal_pp(t)`). At an exit the balance standing then is paid
with the benefit, and the set-off of arrears, deferred premiums and loan applies to the total, floored at zero. The deposit is outside
the surrender gate and the *Stornoabzug*. Point 20 carries 1500 and the other points 0. See `technical-notes.md`, "The premium deposit
(*Beitragsdepot*)", and footnote 52 of `product-spec.md`.

**Aufgelaufene Beitragssumme** (premiums paid to date, decision of 2026-11-27). The premiums paid per policy start at the
model point's column `prem_cum_pp_init` and are carried through the frame: `prem_cum_pp(t)` stands at `prem_cum_pp_init`
before `t_start()`, then adds `prem_settled_pp(t)` each month, the instalment `prem_inst_pp(t)` plus the deferred repayment
`deferral_repay_pp(t)`. An instalment drawn from the deposit counts whole, as it settles a premium; arrears and deferred
instalments do not count. The sum is per policy, not weighted by `pols_if(t)`, and no benefit or set-off reads it. See
`technical-notes.md`, "The aufgelaufene Beitragssumme", and footnote 54 of `product-spec.md`.

**Sondervereinbarung `sonder_a`** (no *Stornoabzug* on a surrender, decision of 2026-11-27). The model point's `special_terms_id`
is read by `special_terms_key()`, which refuses any value but `none` and `sonder_a`; `stornoabzug_waived()` is true for `sonder_a`,
and `res_guar_leg_pp(t)` then returns `res_guar_close_pp(t)` with no deduction, in place of the percentage, the euro amounts of
generations 1994 to 2007 and 1942, 1967 and 1987, and the fixed 50 euro of `sterbegeld`. The gate, the open acquisition cost, the
arrears, the deferred premiums, the loan and the premium deposit act as before. Points 15 and 24 carry `sonder_a`. See
`technical-notes.md`, "The special terms (Sondervereinbarung `sonder_a`)", and footnote 55 of `product-spec.md`.

**No *Stornoabzug* in the *Abrufphase* and in the last five policy years** (decision of 2026-11-27). `stornoabzug_free(t)` is true in
every month of the call phase (`event_in_effect` of `call_from_m`) and in every month with `duration(t) >= proj_len_y() - 5`, the period
being the item `stornoabzug_free_years` of `param_tariff_type.csv`. `res_guar_leg_pp(t)` returns `res_guar_close_pp(t)` where it holds,
as under the `sonder_a` waiver, and the surrender value, the reserve's surrender leg and the suicide leg follow. The call pays no
*Stornoabzug* in any case, so only the surrender at the table rate moves in the call phase. See `technical-notes.md`, "The Stornoabzug in
the Abrufphase and in the last five years", and footnote 107 of `product-spec.md`.

**Sondervereinbarung `sonder_b`** (*Kulanzgutschrift* at the *Ablauf*, decision of 2026-11-27). `special_terms_key()` accepts `sonder_b` as well. `kulanz_pp(t)` is `special_terms_kulanz_rate` (0.0100, a row of `param_tariff_type.csv`) times the sum insured `sum_insured_pp(duration(t))` where `kulanz_active()` holds, and `benefit_maturity_pp(t)` adds it to the gross before the set-off. It is paid with the *Ablauf* only. No shipped point carries `sonder_b`. See `technical-notes.md`, "The special terms (Sondervereinbarung `sonder_b`)", and footnote 56 of `product-spec.md`.

**Manuelle Korrektur des Deckungskapitals** (`manual_adj_pp_init`, decision of 2026-11-27). The model point's column, in euros per policy and possibly negative, is added to the *Deckungskapital* at the valuation date and carried in it on the *Rechnungszins* and the first-order mortality: `manual_adj_res_pp(k)` is the recursion `A(k+1) = A(k) (1 + int_rate_yr(k, "res")) / (1 - q(k))` from `A(k_start) = manual_adj_pp_init()`, and `res_pp(k, "res")` adds it. The purpose `surr` and the § 169 value do not carry it. On the month grid `res_prem_pp(t_start)` carries it as a negative reserve premium. It reaches the surplus through `surplus_base_pp`, which reads `res_pp_at(k, "AFT_INT")`, and the *Stornoabzug* on the risk capital; it is paid at no exit. A non-zero value needs the valuation on an anniversary, else `manual_adj_pp_init()` raises a `ValueError`. The shipped table carries `-50.0` on points 20 and 24, both valued on an anniversary, so it is live on them. `check_res_roll_fwd` is unchanged and closes with the amount in the reserve. See `technical-notes.md`, "The manual correction of the opening reserve", and footnote 57 of `product-spec.md`.

**Stückkosten einmal je Vertrag** (decision of 2026-11-27). `expenses_pp(t)`, the 300 EUR acquisition expense at issue and the 45 EUR maintenance expense per policy, is zero where `slice_no()` is not 1: a contract of several slices carries these *Stückkosten* on its slice 1 only. The per-slice administration (paid-up, bonus, Ansammlungsguthaben) and the 120 EUR claim expense are unchanged. Every shipped point is slice 1 except the schema points 16 and 24, which now carry no *Stückkosten* and so no longer compute as the points they descend from; this is open, since it needs `slice_no` in `CARRIED_COLUMNS` and the schema-point change. See `technical-notes.md`, "The per-contract Stückkosten", and footnote 58 of `product-spec.md`.

**Grundlagen der Erhöhung** (`increment_basis`, task of 2026-11-27). `increase_generation()` gives the generation an increase is priced on: `tariff_generation()` on the *Stammscheibe*; for an increase with `increment_basis` `current`, generation `2025`; for `inception`, the generation the *Stammscheibe* states. No formula of the product reads it yet, since the product has no increase, so no value moves. `increment_basis` is not in `CARRIED_COLUMNS` of `tests/helpers.py`; that is open. See `technical-notes.md`, "The basis of an increase", and footnote 59 of `product-spec.md`.

**Zuzahlung löst Beitrag ab** (`topup_effect` `prem_buyout`, task of 2026-11-27). The model point's *Zuzahlung* `topup_amount`, paid in month `topup_m` (which must open a policy year), reduces the *Bruttobeitrag* from that policy year to the end of the premium term by the amount of the same present value on the premium basis (`buyout_prem_cut_pp()`, `prem_level_pp(k)`); the sum insured and the term stay. The reserve premium is reduced on `res` and `surr` by the same construction (`buyout_res_cut_pp`, `buyout_res_pp`, `buyout_credit_cut_pp`), so the reserve rises by exactly the top-up at its year, `buyout_close_pp` closes the reserve of the year before, and the core's reserve on the month grid carries the top-up as a flow of `res_survival_pp` at the end of the month before (`topup_res_month_pp(t + 1)`), so it follows `res_pp(k, "res")` in every policy year and `res_prem_pp` does not count the top-up. The cash is `topup_pp(t)`, in `premiums(t)` and `prem_settled_pp(t)`, and bears no renewal commission. Other `topup_effect` values are not paid, as before. It is built for a premium-paying contract without election, reinstatement or pause; each other case, and a top-up after the premium term or on a non-anniversary, raises `ValueError`. No shipped point carries `prem_buyout`; no check cell is changed. See `technical-notes.md`, "The top-up that buys out premium", and footnote 60 of `product-spec.md`.

**Zuzahlung erhöht die Leistung** (`topup_effect` `benefit`, task of 2026-11-27). Where `topup_m` > 0 and `topup_amount` > 0 with `topup_effect` `benefit`, the *Zuzahlung* of `topup_amount` per policy, paid in month `topup_m` (which must open a policy year and lie in the term), buys an additional sum insured `S` by the equivalence principle at the age reached, over the remaining term: `topup_amount (1 - c) = S (unit_pv + gamma term_ann)` on the premium basis, with the single premium's cost `c` (`topup_cost_rate()`, 3 %). `topup_sum_pp(k)` adds `S` to `sum_insured_pp(k)` from that year on, so the death, maturity, surrender, reinsurance and risk-surplus cells read it. The reserve of the sum is `topup_res_pp` on `res` and `surr`, the closing reserve of the year before carries it (`topup_close_pp`), and the core's reserve on the month grid carries it as a flow of `res_survival_pp` at the end of the month before (`topup_res_month_pp(t + 1)`), not in `res_prem_pp`; the cash `topup_pp(t)` is collected with the premium, and the one-off cost is an expense of the month (`expenses_pp`). The premium and the riders' sums do not change. The neutral `term` and an amount of 0 change nothing; a top-up on a non-anniversary, after the term, or beside a *Beitragsfreistellung* or reinstatement raises `ValueError`. No shipped point carries `benefit` with a top-up; no check cell is changed. See `technical-notes.md`, "The top-up that raises the benefit", and footnote 121 of `product-spec.md`.

**Premium deferral** (*Stundung*, decision of 2026-11-26). A contract with `prem_status` `deferred` pays no premium for
`deferral_m_left` months from the valuation date, as the core already reads it; the instalments falling due in those months
are carried to a deferred stock, `deferred_prem_bal_pp(t)`, which starts at `deferred_prem_pp_init` and accrues monthly at the
*Rechnungszins* when `deferral_interest` is 1. The stock is repaid in `deferral_instalments_left` monthly instalments on top of
the premium (`deferral_repay_pp(t)`, collected by `premiums(t)`), starting after the deferral; 0 repays it in one amount. A
stock still standing at an exit is set off against the benefit with the premium arrears (`setoff_pp(t)`). No shipped point is
deferred. Point 20 carries an opening stock and a repayment count with a `paying` state, so its repayment is live in the
base run. See `technical-notes.md`, "The premium deferral (*Stundung*)", and footnote 47 of `product-spec.md`.

**Waiver of premium of the disability rider** (*Beitragsbefreiung*, task of 2026-11-27, `di_waiver` = 1). The rider costs 3 %
of the instalment on the premium-paying policies while it stands (`rider_prem_inst_pp`, `di_waiver_prem_share`), and 0,3 % a
year of them become disabled (`pols_waiver`, `di_waiver_incidence`); for a disabled policy the rider pays the premium to the end
of the premium term. The waived policies stay in `pols_if` and leave `pols_prem`; `premiums` carries the rider's premium and the
premium paid for the waived policies, and `claims_rider` carries that premium as the rider's benefit (cash-neutral). The rider ends
with the premium payment (`rider_end_mth`, `prem_term_m`) and with a *Beitragsfreistellung*. No shipped point insures it. See
`technical-notes.md`, "The Beitragsbefreiung (waiver of premium of the disability rider, `di_waiver`)", and footnote 89 of `product-spec.md`.

**Waiver already granted** (`prem_status` `waiver`, task of 2026-11-27, needs `di_waiver` = 1, else a `ValueError`). The premium is
waived from the valuation date: the rider pays the premium of the whole premium-paying cohort (`pols_waiver` = `pols_prem_base`),
so `pols_prem` and the customer's premium are zero, and the rider's premium is not charged. The state runs as `paying`
(`prem_status_raw`), so the rider stands to the end of the premium term and the contract is as premium-paying otherwise. No shipped
point carries it. See `technical-notes.md`, "The waiver already granted (`prem_status` = `waiver`)", and footnote 90 of `product-spec.md`.

**Berufsunfähigkeitsrente** (disability annuity of the rider, task of 2026-11-27, `di_rider_annuity` above 0). The rider pays that
annual annuity, a twelfth a month, on each policy in claim to the end of the policy. Each year 0,3 % of the policies in force
become disabled while the rider stands in the premium term (`pols_dis_annuity`, `di_annuity_incidence`); the claimed ones leave
with the decrements. The rider's premium is 4 % of the annual annuity a year (`rider_prem_inst_pp`, `di_annuity_prem_share`),
collected with the instalments of a regular premium and beside the contract's premium in `premiums`. `claims_rider` carries the
annuity, and `net_cf` subtracts it (footnote 91 of `product-spec.md`); this also makes the waiver's premium cash-neutral in `net_cf`,
which the waiver paragraph above already describes. Not in the reserves or the premium equivalence. No shipped point insures it.
See `technical-notes.md`, "The Berufsunfähigkeitsrente (`di_rider_annuity`)".

**Unfalltod** (accidental death rider, task of 2026-11-27, `accident_rider_sum` above 0). On an accidental death the rider pays
its sum, 5 % of the deaths (`accident_death_share`), in addition to the contract's benefit; the sum times 5 % of the deaths
(`rider_benefit_pp`, `claims_rider`). Its premium is 0,8 per mille of the sum a year (`accident_prem_rate`, `rider_prem_inst_pp`),
collected with the instalments of a regular premium beside the contract's premium in `premiums`. The rider stands only while the
premium runs (`rider_end_mth` = the premium term; a single premium carries none). The sum is an outgo of `net_cf` through
`claims_rider` (footnote 92 of `product-spec.md`). Not in the reserves or the premium equivalence. No shipped point insures it.
See `technical-notes.md`, "The Unfalltod (`accident_rider_sum`)".

**Risikozusatz** (term rider, task of 2026-11-27, `risk_rider_sum` above 0). On every death the rider pays its sum in addition
to the contract's benefit, the sum times the death rate of the in-force (`rider_benefit_pp`, `claims_rider`). Its premium is the
risk premium on the tariff's death table, the first-order rate of the premium basis times the sum a year (`mort_rate_tariff`
with purpose `prem`, `rider_prem_inst_pp`), collected with the instalments of a regular premium beside the contract's premium in
`premiums`. The rider stands only while the premium runs (`rider_end_mth` = the premium term; a single premium carries none). The
sum is an outgo of `net_cf` through `claims_rider` (footnote 93 of `product-spec.md`). Not in the reserves or the premium
equivalence. No shipped point insures it. See `technical-notes.md`, "The Risikozusatz (`risk_rider_sum`)".

**Schwere Krankheit** (advance on a critical illness, task of 2026-11-27, `ci_share` above 0). The contract pays that share of the
sum early on a critical illness, and the sum falls by the amount paid. The incidence is 1,5 times the annual death probability
(`ci_incidence_factor`, `ci_inc_m`); each policy takes the advance once (`pols_ci`, a ledger of the claimed policies that leave
with the decrements). The advance is an outgo of `net_cf` through `claims_rider` (`ci_benefit_pp`), and the claimed policies'
death and maturity sums are reduced by the same share in the same rider column. No premium. The reserves and the surrender
values still read the full sum (cash-flow correction only). Not in the premium equivalence. No shipped point carries it. See
`technical-notes.md`, "The Schwere Krankheit (`ci_share`)", and footnote 94 of `product-spec.md`.

**Pflege-Zusatz** (long-term care rider, task of 2026-11-27, `care_rider_annuity` above 0). The contract pays that annual annuity
on a care-dependency to the end of the policy. Each year 0,2 % of the policies in force become care-dependent, from the attained
age of 60 on (`care_annuity_incidence`, `care_annuity_min_age`, `care_annuity_inc_m`); the claimed policies are a ledger of their
own (`pols_care_annuity`) that leaves with the decrements, as the disability annuity's does. The annuity is an outgo of `net_cf`
through `claims_rider` (`rider_benefit_pp`). The premium is 2 % of the annual annuity a year (`care_annuity_prem_share`,
`rider_prem_inst_pp`), in the instalments of a regular premium while the premium runs, collected beside the contract's premium
(`premiums`). Not in the reserves or the premium equivalence. No shipped point insures it. See `technical-notes.md`,
"The Pflege-Zusatz (`care_rider_annuity`)", and footnote 95 of `product-spec.md`.

**Hinterbliebenenzusatz** (survivors' rider, task of 2026-11-27, `survivor_rider_annuity` above 0). After the death of the insured the
contract pays that annual annuity to the end of the policy. Each death of the in-force (`pols_death`) while the rider stands opens a
claim of its own (`pols_survivor_annuity`), which has no decrement. The annuity is an outgo of `net_cf` through `claims_rider`
(`rider_benefit_pp`). The rider stands in every premium state, as the critical illness advance does. It carries no premium, since the
task sets none, so it is unpriced. Under termfix no death is paid, so no claim arises. See `technical-notes.md`, "The
Hinterbliebenenzusatz (`survivor_rider_annuity`)", and footnote 96 of `product-spec.md`.

**Überschuss der Bausteine** (surplus of the riders, task of 2026-11-27, `rider_surplus_share` above 0). The riders' premium income of
a policy year, `rider_premiums` over its twelve months, times `rider_surplus_share` (an item of `param_tariff_type.csv`, 0 in the
shipped table) is declared as surplus of the main contract, per policy, in `rider_surplus_pp`. It enters `surplus_credit_pp` beside the
contract's own surplus and so follows the contract's `surplus_use`: under `ansammlung` it accrues to the *Überschussguthaben* of the
main contract. The surplus ledger check reads `surplus_credit_pp` and is not changed. See `technical-notes.md`, "The surplus of the
riders (`rider_surplus_share`)", and footnote 97 of `product-spec.md`.

**Premium pause with a reduced benefit** (*Beitragspause*, decision of 2026-11-26). A contract with `prem_status` `paused` and
`pause_effect` `benefit` pays no premium for `pause_m_left` months from the valuation date, as the core already reads it; nothing
is repaid, and the contract stays premium-paying. The sum insured is multiplied by `pause_si_factor()`, the premium annuity that
remains after the pause over the whole one (`ann_due_prem_pause(k)` less the lost instalments, `pause_lost_ann(k)`), so that
premium and benefit are equivalent again afterwards. The reserves read the reduced sum and credit no premium for a pause year
(`prem_credit_pp(k)`). Other `pause_effect` values (except `term`, below) raise an error where a pause runs. No shipped point is paused. See
`technical-notes.md`, "The premium pause (*Beitragspause*)", and footnote 48 of `product-spec.md`.

**Premium pause with a longer term** (`pause_effect` `term`, decision of 2026-11-26). The same pause of `pause_m_run()` months without premium,
but the sum insured stays and nothing is repaid. The policy term and the premium term are each longer by `pause_term_ext_m()`, which is
`pause_m_run()` where `pause_term_active()`: `policy_term_m()` and `prem_term_m()` read it, so the frame `proj_len()` and the *Ablauf* move
back by the months. The lost instalments (`pause_lost_by_year()`) cut the premium annuity and the credit of the reserve, and `prem_due(t)` reads the
extended premium term in months where the extension is above 0. A stated premium is kept; a derived one is struck on the extended term. See
`technical-notes.md`, "The premium pause with a longer term (`pause_effect` `term`)", and footnote 48a of `product-spec.md`.

**Zuzahlung that shortens the term** (`topup_effect` `term` with `topup_m` above 0 and `topup_amount` above 0, decision of 2026-11-27). The top-up is paid at the start of its policy year `topup_term_year()` and raises the *Deckungskapital* by its amount (`topup_pp(t)`, `topup_term_res_pp(k, p)`, `topup_close_pp(k)`); the sum and the premium stay. The policy term and the premium term are each shorter by `topup_term_cut_m()`, the whole years the amount holds in full stated annual premiums (`prem_stated_pp()`), capped so that neither end falls before one year after the top-up; `policy_term_m()` and `prem_term_m()` read it, so the frame `proj_len()` runs to the shortened *Ablauf*. The count reads the stated premium only, since a derived one would move with the cut (`ValueError` on a point that states none). The shortening reads the issued terms (`policy_term_m_issued()`, `prem_term_m_issued()`), which keeps the count free of a cycle. Neutral values change nothing. See `technical-notes.md`, "The top-up that shortens the term (`topup_effect` `term`)", and footnote 122 of `product-spec.md`.

**Dynamik of the premium and of the sum** (`dyn_rate` above 0 with `dyn_form` `premium` or `benefit`, task of 2026-11-27). The timing and the rate are the cells `dyn_increase_year(k)` and `dyn_rate_year(k)`: at every anniversary after the valuation date, inside the premium term, up to the policy month `dyn_end_m` (0 for never) and with at least `dyn_min_prem_m` (60, `param_tariff_type.csv`) months of premium payment left, the increase is `dyn_rate` against the year before (`dyn_end_m()`, `prem_term_m()`, `dyn_min_prem_m()`). Under `dyn_step_form` `triennial` the rises fall only at every third anniversary (months 36, 72, ...), each by `(1 + dyn_rate)^3 - 1` (`dyn_step_form()`, `dyn_rate_year(k)`); `annual` is the neutral rhythm. The increase rests at an anniversary on which the contract is deferred, paused, waived or paid up (`is_prem_deferred(12 k)`, `is_prem_paused(12 k)`, `is_prem_waived(12 k)`, `is_prem_paid_up(12 k)`), and ends from `dyn_objections_init` 3 on (`dyn_objections_init()`); both gates sit in `dyn_increase_year(k)`. Under `premium` the *Bruttobeitrag* rises by it (`dyn_prem_factor(k)`, read by `prem_level_pp(k)`) and each rise buys an additional sum by the equivalence principle on the bases of the contract at the age reached, the remaining term and the remaining premium term (`dyn_sum_add_pp(j)`). Under `benefit` the sum rises by it, `sum_assured_pause() dyn_growth(j - 1) dyn_rate_year(j)` (`dyn_sum_add_pp(j)`), and the premium that buys that sum by the same equivalence is added to `prem_level_pp(k)` (`dyn_prem_add_pp(j)`, `dyn_prem_extra_pp(k)`). Either way the sum insured of a year, `sum_insured_pp(k)`, is the sum of issue plus all the additional sums (`dyn_sum_pp(k)`). The reserve carries each additional sum on its own net premium from zero (`dyn_credit_pp`, `dyn_res_pp`), so `check_res_roll_fwd` closes. `dyn_rate` 0 changes nothing and raises nothing; a *Beitragsfreistellung*, reinstatement, buy-out, premium pattern or a `prem_status` other than `paying` or `complete` raises `ValueError` where the dynamic acts. The shipped points 21 and 24 carry the rate with the form `benefit`. See `technical-notes.md`, "The dynamic of the premium and of the sum", and footnote 119 of `product-spec.md`. The riders follow the sum in the same ratio: `rider_sum_factor(k)` stands the riders' amounts (`risk_rider_sum`, `accident_rider_sum`, `di_rider_annuity`, `care_rider_annuity`, `survivor_rider_annuity`) at the sum insured over the contractual sum, `rider_benefit_pp` reads them so, and each increase of a rider's amount carries a premium by the equivalence principle at the age reached, `rider_inc_prem_pp(rider, j)`, collected through `rider_prem_inst_pp` (`rider_inc_prem_annual_pp`); see `technical-notes.md`, "The Bausteine of the dynamic", and footnote 120 of `product-spec.md`.

**Premium pause carried by the reserve** (`pause_effect` `reserve`, decision of 2026-11-26). The same pause of `pause_m_left` months
without premium, but the sum insured and the term stay and the net premium stays credited to the reserve. The loadings of the instalments
not collected (`pause_loading_inst_pp(t)`, the annual charge above the net premium) are drawn from the *Deckungskapital* and accrued at the
monthly reserve rate to the end (`pause_deficit_end()`). That deficit is set off against the *Ablauf* (`benefit_maturity_pp`) and carried by
the reserves as its present value (`pause_deficit_pv(k)` in `res_net_pp`). Death benefits are not reduced by it. See `technical-notes.md`,
"The premium pause carried by the *Deckungskapital*", and footnote 49 of `product-spec.md`.

**Cap on the premium pause** (*Grenze der Pause*, decision of 2026-11-26). A contract uses at most `pause_max_m` (24, `param_tariff_type.csv`)
months of premium pause in all, counting `pause_m_used_init`. The pause the frame runs is `pause_m_run()`, the requested `pause_m_left`
up to what the cap leaves. The months beyond the cap, `pause_m_excess()`, are a *Beitragsfreistellung* from the cap on: the state is
`paid_up`, the annual election is `pause_paid_up_year()` (read by `bfz_year()` where `pup_m` is 0), and the paid-up sum is the one of
the § 165 election, subject to `bfz_min_sum`. `check_pause_cap()` asserts the split. No shipped point is paused. See `technical-notes.md`,
"The cap on the premium pause (`pause_max_m`)", and footnote 50 of `product-spec.md`.

**Cap on the guaranteed insurability increases** (*Grenze der Nachversicherung*, decision of 2026-11-27). All increases of a contract
together reach at most the original sum insured `sum_assured()`, counting `nv_sum_used_init`. The part of a requested increase
`nv_sum` that the cap leaves is `nv_sum_run()`, the rest `nv_sum_excess()`, which is not granted. `check_nv_sum_cap()` asserts the
split. The granted part is what the increase adds: at the anniversary `nv_m` (a policy year's start, `nv_year()`) the sum insured rises
by `nv_sum_run()`, and the premium rises by the premium that buys it by the equivalence principle on the contract's `prem` basis at the
age reached, over the remaining premium term, unless the attained age exceeds `nv_end_age`. No shipped point carries an increase.
See `technical-notes.md`, "The cap on the guaranteed insurability increases" and "The guaranteed insurability increase (*Nachversicherung*)",
and footnotes 61 and 124 of `product-spec.md`.

**Call phase** (*Abrufphase*, decision of 2026-11-27). From the policy month `call_from_m` of the model point (0 = never), or from the
Stichtag (the valuation date) where the model point's `claim_status` is `call_phase`, one fifth of the contracts still in force,
`call_rate()` = 0,20 (`call_rate_pa`), is called each policy year, the final policy year excepted. The call is part
of the lapse decrement, not a decrement of its own: `lapse_rate(t)` becomes `1 - (1 - w)(1 - c)` in a call-active month, so `pols_lapse`,
`pols_if` and `claims(t, "LAPSE")` carry it. Its outgo is the blend `benefit_lapse_pp(t)` of the surrender value and `call_value_pp(t)`, the
call's value being the *Rückkaufswert* without the *Stornoabzug* and with the *Schlussüberschussanteil* accrued so far, by `call_share(t)`.
No check cell is changed; the in-force and decrement checks close on the combined rate. See `technical-notes.md`, "The call phase
(*Abrufphase*)", and footnote 62 of `product-spec.md`.

**Widerruf** (decision of 2026-11-27). In the first month of a contract (`duration_mth(t)` = 0) a share `widerruf_rate()` = 0,01
(`widerruf_rate`) of the contracts in force is revoked at the end of the month. It is part of the lapse decrement, as the call is:
`lapse_rate(t)` becomes `1 - (1 - w)(1 - b)^12` in that month, whose geometric twelfth is the monthly `1 - (1 - m)(1 - b)`, so `pols_lapse`,
`pols_if` and `res_lapse_mth` carry it. Its outgo is the blend `benefit_lapse_pp(t)` of the surrender benefit and `widerruf_refund_pp(t)`,
the premiums paid to date `prem_cum_pp(t)`, by `widerruf_share(t)`; the Stornohaftung and the Provisionsprüfung follow the exit. The
premium, the pricing equivalence and the reserves are unchanged; no check cell is changed. See `technical-notes.md`, "The Widerruf in the
first month", and footnote 117 of `product-spec.md`.

**Verrentung bei Ablauf** (decision of 2026-11-27). The model point's `annuitize_share`, a number from 0 to 1 and 0 on every shipped point,
is the share of the *Ablaufleistung* handed over as *Verrentungskapital* instead of being paid. `annuity_capital_pp(t)` is that share of
`maturity_total_pp(t)`, the *Ablaufleistung* after the set-off; `benefit_maturity_pp(t)` is the rest, the cash part that `claims(t, "MATURITY")`
carries. The annuity itself is not projected and no *Rentenfaktor* is applied, so its payments and reserve lie beyond the projection. No check
cell is changed. See `technical-notes.md`, "The annuitisation at the Ablauf (*Verrentung*)", and footnote 63 of `product-spec.md`.

**Wechsel der Zahlweise** (decision of 2026-11-27). From the policy month `change_m` of the model point the contract is paid in `prem_freq_next`, with its own *Ratenzahlungszuschlag*. The change takes effect at the first policy-year start at or after `change_m`, because a policy year's premium is one annual amount charged in instalments from its start; a `change_m` of 1 or 13 is exact. The loading of a year is `prem_freq_load_mth(12 k)`; the instalment cycle and count follow the frequency in force in the month (`prem_cycle_mth(t)`, `instalments_mth(t)`). `prem_freq_load()` and `instalments()` keep the model point's own frequency, and the surrender gate still counts `instalments()`. No check cell is changed. See `technical-notes.md`, "The change of the Zahlweise (*Wechsel der Zahlweise*)", and footnote 64 of `product-spec.md`.

**Unless the resulting sum falls below the agreed *Mindestversicherungsleistung*.** Then
the statute obliges the insurer to pay the § 169 value instead and the election **becomes
a surrender** [R3]: `lapse_rate` returns 1.0 in that year, the whole cohort leaves as
`claims(t, "LAPSE")` and every later row is zero. Model point 12 takes that branch — a
897,49 € paid-up sum against `bfz_min_sum` = 5 000 € **[std]** (task decision of 2026-11-27, in place of 2 500 €) — and terminates at the end of
policy year 3, month `t` = 35.

That year is the one place a rate of 1.0 must **not** be spread over twelve months.
`lapse_rate_mth` is `1 - (1 - lapse_rate(t))^(1/12)` everywhere except here, where twelve-th
rooting a certainty would empty the cohort in the year's *first* month and pay the *Kündigung*
eleven months early; `bfz_fails()` detects the branch and `lapse_rate_mth` places the whole
decrement in the anniversary month instead. The election is a dated contractual act, not an
experience rate.

Because the § 169 floor generally exceeds the Zillmer reserve, the paid-up sum bought is
worth more than the Zillmer reserve released. `bfz_uplift_pp` is that difference,
discounted to the start of the election year, and it enters `res_pp_at` so
`check_res_roll_fwd()` **still closes in the election year** rather than being switched
off there — and what it then asserts is a real identity: that the paid-up purchase was
made at exactly the § 169 value.

The reserve before the election is that of the paying contract: the core's reserve carries the uplift as a flow of the month
before the first paid-up month, `bfz_res_month_pp`, which `res_survival_pp` subtracts, so `res_tariff` does not rise in the years
before an agreed *Beitragsfreistellung*.

## What a surrender pays, and what § 161 substitutes

```
surr_value_pp(t) = 1{surr_gate_open(t)} * max(0, [ res_guar_leg_pp(t)
                   + av_sur_close_pp(t)
                   + term_surr_share * term_bonus_paid_pp(t) ]
                   - acq_open_bal_pp(t))

res_guar_leg_pp(t) = max(0, surr_guar_close_pp(t) - stornoabzug_fix_pp)              tariff sterbegeld, every generation
                   = max(0, surr_guar_close_pp(t) - stornoabzug_risk_pp(t))          generations 1994 to 2007
                   = max(0, surr_guar_close_pp(t) - stornoabzug_prem_pp(t))          generations 1942, 1967, 1987
                   = surr_guar_close_pp(t) * (1 - stornoabzug_rate(duration(t)))     for most generations
surr_guar_close_pp(t) = G(k-1) + (G(k) - G(k-1)) * m/12, k = duration(t), m = duration_mth(t) % 12 + 1,
                       for a monthly payer (instalments_mth 12) with surr_month_interp = 1; res_guar_close_pp(t) otherwise
                       (decision of 2026-11-27, footnote 116)
stornoabzug_fix_pp = 50 per policy, euros, flat                                     (decision of 2026-11-26)
stornoabzug_risk_pp(t) = stornoabzug_risk_rate * max(0, SI - res_pp(k, "res"))      (decision of 2026-11-26)
stornoabzug_prem_pp(t) = stornoabzug_prem_rate * sum over s > t of prem_charged_inst_pp(s)   (decision of 2026-11-26)
```

For the tariff `sterbegeld` the deduction is a fixed 50 euro per policy, in every generation of that tariff and
taken first, before the two generation rules below: the item `stornoabzug_fix_pp` is 50.0 in `param_keyed.csv` on the
row of the tariff, and 0.0 in `param_tariff_type.csv` for every other tariff. It is flat, not inflated and not a band
of the policy year. Product spec footnote 41 and technical notes section "The fixed Stornoabzug of the tariff
sterbegeld" give the rule.

For generations 1994 to 2007 the deduction is 10 ‰ of the *riskierte Kapital* (the sum insured less the
*Deckungskapital* at the date of the surrender), not a percentage of the *Deckungskapital*; the item
`stornoabzug_risk_rate` is 0.0100 in `param_keyed.csv` for them. Product spec footnote 39 and technical notes section
"The Stornoabzug on the risk capital" give the rule.

For generations 1942, 1967 and 1987 the deduction is 2 % of the *noch ausstehende Beiträge*, the premium instalments
still to fall due after the month of surrender, in euros per policy; the item `stornoabzug_prem_rate` is 0.0200 in
`param_keyed.csv` for them. Product spec footnote 40 and technical notes section "The Stornoabzug on the outstanding
premiums" give the rule.

The indicator is the **surrender gate** of generations 1942, 1967 and 1987 (decision of 2026-11-26,
`surr_gate_prem_years` = 3): zero until three annual premiums have been collected, counted from month 0
over the instalments that fall due while premiums flow. It is 1 for every other generation.

The open-cost term `acq_open_bal_pp(t)` is the acquisition cost of an in-force point not yet amortised at the
end of month `t` (decision of 2026-11-26). It is zero on every point but 20 and 24, repaid out of the premium over
`acq_m_left_init` months with no cash-flow effect, and deducted here only. The product spec records a
conflicting reading of the *Stornoabzug* rule on this deduction; see `product-spec.md`, footnote 32.

The three `*_close_pp` cells are the bridge between the monthly frame and the annual ledger: each
returns the balance standing at the **last anniversary passed**, stepping up in the month
`is_anniv(t)` is true. A surrender in March is paid the December figures, because the
*Überschussdeklaration* that would move them has not happened.

The ***Stornoabzug* bites on the guaranteed value alone**: two of the three published
deductions are struck on the *Deckungskapital* or on the gap between the sum insured and it
[S3] [S18] [R30], and none of the three reaches the accumulated *Überschussguthaben*, which
§ 169 Abs. 7 VVG in any case makes payable in addition to the § 169 Abs. 3 to 6 amount
[R2]. So the *Überschussguthaben* passes through undeducted. `term_surr_share = 1` (decision of 2026-11-27, product-spec.md
footnote 111) — the accrued *Schlussüberschussanteil* is paid on surrender as on death, in the share `term_bonus_pay_share(t)`,
which is zero until a third of the term has run (at most ten years) and then pro rata to the term; the
parameter is exposed rather than hard-coded because it is what would move surrender values
most.

For generations 1942, 1967 and 1987 the death benefit is first floored: while a *laufender Beitrag* is paid,
`benefit_full_pp(t)` is the larger of 120 % of the sum insured and the guaranteed sum plus the surplus balances
(`death_floor_ratio` = 1,2 in `param_keyed.csv`, `death_floor_active`), so the surplus is credited against the
120 % and does not add to it. The floor is a claim rule only: `sum_death`, the tariff's and the reserve's death
sum, is not raised, so the premium and the reserve are not priced on it (technical-notes, "The death floor").

For generations from 2012 on (`death_min_from_gen` = 2012 in `param_tariff_type.csv`) the death benefit is floored
once more, by the *Mindesttodesfallschutz* (product-spec.md footnote 100): while a *laufender Beitrag* is paid,
`benefit_full_pp(t)` is at least the smaller of half the *Beitragssumme* and 110 % of the *Deckungskapital*
(`death_min_floor_pp`, `death_min_active`, `death_min_bsum_share`, `death_min_res_margin`). It is also a claim rule only,
with the flat time profile of the task, and it is credited against the surplus balances in the same way.

The derived annual *Bruttobeitrag* is rounded (decision of 2026-11-27, product-spec.md footnote 101): to the nearest
ten cents for the generations before 2000 (`prem_round_to_gen` = 1999, step `prem_round_early` = 0,10), to the nearest
cent for the later ones (`prem_round_late` = 0,01), halves upwards. `prem_gross_level_pp` returns the rounded value
(`prem_round_step`, `prem_round_pp`), after the reduction of a woman of generation 1967; a stated premium is not rounded.
The equivalence `prem_equiv_gross_pp` stays unrounded, and `check_equivalence` tests the rounded premium with a band of
half a step times the slope of the residual (`equiv_resid_slope`) in addition to its tolerance. No shipped figure is recomputed here.

The *Summenrabatt* (decision of 2026-11-27, product-spec.md footnote 103): on a `sum_assured()` at or above `sum_rebate_from`
= 100 000 EUR, both administration loadings of the premium are reduced by `sum_rebate_admin_share` = 5 %, the collection loading
`load_admin_prem_eff` (beta) and the sum-based loading `load_admin_sum_eff` (gamma), via `sum_rebate_rate`. The equivalence
`prem_equiv_gross_pp` and `check_equivalence_resid` (through `equiv_resid_at`) read these reduced loadings, so the check stays
closed on the rebated premium. The acquisition loadings and the cash-flow *Stückkosten* are not reduced; a stated premium is not rebated.

The *Stornohaftung* (decision of 2026-11-27, product-spec.md footnote 104): on a surrender at the end of month `t` in the first
five policy years the intermediary repays `comm_clawback_frac(t)` = `(60 - (t + 1)) / 60` of the initial commission,
`comm_init_rate() x beitragssumme()`, times the surrenders of the month (`pols_lapse`), via `comm_clawback(t)`. It is a
cash-flow line only: `commissions(t)` is overridden to `comm_init(t) + comm_renew(t) - comm_clawback(t)`, so `net_cf` gains
it as an income, and the surrender value, the reserves, the premium and `check_equivalence` are unchanged. A `Dauerabkürzung`
exit is not a *Rückkauf* and carries none. The period is `comm_clawback_years` = 5 in `param_tariff_type.csv`.

The *Provisionsprüfung* (decision of 2026-11-27, product-spec.md footnote 105): the *Abschlussprovision* still held after the
Stornohaftung, `comm_init_rate() x beitragssumme() x (1 - comm_clawback_frac(t))`, is cut by the part that, with the
*Rückkaufswert* `surr_value_pp(t)`, would exceed the premiums paid `prem_cum_pp(t)`. The cut per policy is
`comm_cap_cut_pp(t)` = retained commission less `max(0, prem_cum_pp(t) - surr_value_pp(t))`, floored at zero; `comm_cap_cut(t)`
= `comm_cap_cut_pp(t) x pols_lapse(t)`. `commissions(t)` now also subtracts `comm_cap_cut(t)`. Same exclusions as the
Stornohaftung (rate 0, `Dauerabkürzung`); cash-flow line only, no parameter, no `check_` cell changed.

The fees of the events (decision of 2026-11-27, product-spec.md footnote 106): 15 EUR per policy in force for a *Stundung*
(in the valuation month, where the contract is `deferred` with a deferral running), for a *Zuzahlung* (in `topup_m`, where
`topup_amount` is above zero, whatever its `topup_effect`) and for a change of the *Zahlweise* (in `change_m`, where it names
another frequency), the items `fee_deferral`, `fee_topup` and `fee_payment_change` of `param_tariff_type.csv`. `fees_pp(t)` is
their sum and `fees_cf(t)` = `fees_pp(t)` × `pols_if(t)` is an income column of the statement: `net_cf` adds it beside `loan_cf`,
`net_cf_income_columns()` names it, and `check_net_cf` reconciles it. No premium, reserve or *Rückkaufswert* changes, and the
core's `fees_event` is not overridden. Point 21 earns one fee (its *Zuzahlung* in month 61); point 24's events are past.

The reinsurance of the sum above 250 000 EUR (decision of 2026-11-27, product-spec.md footnote 108). The guaranteed death sum
`sum_insured_pp(duration(t)) x death_ratio()` above `reins_retention` (250000) is ceded; `reins_sum_pp(t)` is that excess per policy.
The reinsurer pays on a death its part of the death leg, `reins_recovery_pp(t)`, which is the column `reins_recovery` of the statement,
an income that `net_cf` adds beside the fees. The reinsurance premium `reins_prem(t)` = `reins_loading` (1.10) × `pols_death(t)` ×
`reins_sum_pp(t)` is the column `reins_prem`, an outgo that `net_cf` subtracts after the commission and that `net_cf_outgo_columns()`
names last. The items `reins_retention` and `reins_loading` are rows of `param_tariff_type.csv`. The gross claims `claims(t, "DEATH")`,
the premium and the reserves do not change, and no `check_` cell is changed. No shipped point has a sum above 250 000 EUR (the largest
is 50 000 EUR), so the reinsurance is inert on them. See `technical-notes.md`, "The reinsurance of the sum above 250 000 EUR".

The same amount is what a suicide inside three years is paid. § 161 VVG makes the insurer
*leistungsfrei* **and** obliges it to pay the *Rückkaufswert* including *Überschussanteile*
under § 169 [R4], so the German rule is a benefit **substitution** and not a forfeiture —
materially unlike art. L. 132-7 of the French code, where the cover is of no effect in the
first year and there is no surrender value to fall back on. `benefit_death_pp(t)` is
`0.98 * benefit_full_pp(t) + 0.02 * surr_value_pp(t)` for `duration(t) < 3` — policy years 1 to
3, which are the months `t` = 0 to 35 — and `benefit_full_pp(t)`
thereafter, on `suicide_share = 0.02` **[std]**. Under the tariff `sterbegeld` the non-suicide share in the same window is
the premiums paid to date rather than the benefit, except on an accidental death (footnote 80; `death_leg_pp`). The three-year window is a term of the
contract and so ends on the third anniversary, not at a month the monthly grid happens to
make convenient; what the monthly grid adds is that a death inside it is now paid the
*Rückkaufswert* of the anniversary it follows, which through the whole first policy year is
**nil** on the guaranteed leg. Paying **nil** on the excluded share would
be the error; setting the share to zero is a defensible variant.

**Kriegsklausel** (decision of 2026-11-27, product-spec.md footnote 115). A share `war_death_share` = 0,001 of the deaths
of every month, in every policy year and under every tariff but `termfix`, pays the *Rückkaufswert* `surr_value_pp(t)`
in place of the death benefit: `benefit_death_pp(t)` is `(1 - war_death_share) × base(t) + war_death_share × surr_value_pp(t)`,
where `base(t)` is the suicide-substituted benefit above (or `death_leg_pp(t)` from year 4). The value is the capped one of
footnote 114, so it never exceeds the death claim. The count of deaths is unchanged; the reinsurer's recovery
`reins_recovery_pp` is reduced by the factor `1 - war_death_share`. See `technical-notes.md`, "The Kriegsklausel
(`war_death_share`)".

**Leistungsausschluss** (decision of 2026-11-27, product-spec.md footnote 118). The model point's `benefit_exclusion_id`
selects an agreed exclusion: `none` (neutral), `ausschluss_a` (10 % of the deaths) or `ausschluss_b` (25 %). The share
`benefit_exclusion_share()` is the column `death_surr_share` of `benefit_exclusion_table.csv` at that key; in every policy
year the share pays `surr_value_pp(t)` in place of the death benefit, `base(t)` becoming `(1 - benefit_exclusion_share) × base(t)
+ benefit_exclusion_share × surr_value_pp(t)` before the Kriegsklausel is applied. `reins_recovery_pp` is reduced by the factor
`1 - benefit_exclusion_share`. See `technical-notes.md`, "The agreed exclusion of benefits (`benefit_exclusion_id`)".

Unlike a *Risikolebensversicherung*, a lapse here is a real and often large outflow —
9 112,99 € over the anchor projection against 33 365,26 € of premium — and in the final
policy year the difference between a surrender and a maturity decides a payment rather than
only a label. That total is 992,00 € below the annual-step model's, and the gap is the whole
point of the conversion: a surrender in a non-anniversary month is now paid the value
standing at the anniversary behind it rather than the one ahead of it.

## The three Überschussverwendung systems

One `surplus_credit_pp(k)` and three destinations, exactly one live per model point. The credit is
the interest surplus plus the *Risikoüberschuss*, 75 % of the *Risikoergebnis* of the year for generations up to 2013
and 90 % for later ones, from the third policy year while a premium is paid (`surplus_risk_rate` and
`surplus_risk_base_pp` = `risk_result_pp`, decision of 2026-11-27; zero without a premium), and a flat *Grundüberschuss* of 1 ‰ of the *Versicherungssumme* from the third
policy year while a premium is paid (`base_surplus_pp`, the same decision and gate; zero elsewhere). All three ledgers are **annual**, and all three take `k`:

| `surplus_use` | Ledger | Maturity benefit | Death benefit at `t` = 59 |
|---|---|---:|---:|
| `ansammlung` (point 1) | `av_sur_pp(k+1) = av_sur_pp(k) (1 + a(k)) + C(k)` | **65 227,99 €** | 50 460,89 € |
| `bonus` (point 8) | `bonus_si_pp(k+1) = bonus_si_pp(k) + C(k) / pu_single_prem(k+1)` | 63 562,77 € | **50 532,10 €** |
| `beitragsverrechnung` (point 9) | `prem_rebate_pp(k) = min(prem_pp(k), C(k−1))` | 52 428,98 € | 50 085,64 € |
| `bar` (no shipped point) | no ledger: `av_sur_pp` stays 0; `claims_partial(t) = C(k)·l(t)` at the anniversary `t = 12k+11`, paid out in cash (footnote 65) | guaranteed sum plus the terminal share, no year's surplus | the same |
| `todesfallbonus` (no shipped point) | `D(k+1) = D(k) + G(k)`, `G(k) = risk_bonus_pct/100 · Versicherungssumme` while `C(k) > 0`; no balance (footnote 66) | guaranteed sum plus the terminal share, no death bonus | the guaranteed sum plus `D(k)` at the anniversary close |
| `dauerabkuerzung` (no shipped point) | as `ansammlung`: `av_sur_pp(k+1) = av_sur_pp(k) (1 + a(k)) + C(k)`; the cohort falls due at the first anniversary `t = 12k+11` with `Versicherungssumme − (max(0, V(k+1)) + av_sur_pp(k+1)) ≤ 0` (footnote 67) | the *Ablauf* amount of that anniversary, paid on the lapse decrement (`claims(t, "LAPSE")`); the scheduled maturity is unchanged | the same as `ansammlung` until the trigger |
| `fonds` (no shipped point) | as `ansammlung` with the fund's growth: `av_sur_pp(k+1) = av_sur_pp(k) (1 + g) + C(k)`, `g` = `fund_growth_rate` = 0,04; `av_sur_pp(k) = U(k) · P(k)` with `U(k+1) = U(k) + C(k)/P(k+1)`, `P(k) = unit_price_init (1+g)^(k−k_start)`, `av_sur_pp(k_start) = surplus_units_init · unit_price_init` (footnote 68) | the *Überschussguthaben* with the benefit, as `ansammlung` | the same as `ansammlung` |

| `erlebensbonus` (no shipped point) | as `ansammlung`: `av_sur_pp(k+1) = av_sur_pp(k) (1 + a(k)) + C(k)`, `a(k)` = `ans_rate` (footnote 69) | the guaranteed sum plus the balance, the bonus sum and the terminal share, as `ansammlung` | the guaranteed sum only: no balance, bonus sum or terminal share is paid on death (footnote 69) |

Every row above allocates `C(k)`, the declared surplus **less** the *Direktgutschrift* `D(k)` (`surplus_direct_pp`): a quarter of the
interest surplus, `direct_credit_share` = 0,25 of `param_tariff_type.csv`, paid out in cash at the anniversary `t = 12k+11` under every
use, as `claims_partial(t)` (task decision of 2026-11-27, product-spec.md footnote 112). It is held in no balance and enters no later
benefit, so the ledgers above carry the allocated part only; `check_surplus_roll_fwd` has the leg `direct_paid_pp(12k+11) − D(k)`.

On an exit in a non-anniversary month `t` (death, surrender or call) the claim also carries `surplus_prorata_pp(t)` (task decision of
2026-11-27, product-spec.md footnote 113): `(C(k) + D(k)) · (duration_mth(t) % 12 + 1) / 12` with `k = duration(t)`, the months of the
policy year run over twelve, and zero in the anniversary month, where the year's declared surplus is already in the balances or paid. It is
a payment to the leaver, not a balance: the death benefit does not take it under `erlebensbonus`, the surrender and the call take it under every
use, and no ledger of the continuing contracts reads it.

**Cap of the surrender value at the death claim** (decision of 2026-11-27, product-spec.md footnote 114). Where the *Rückkaufswert*
of a surrender or a call exceeds the death claim of the month, `death_leg_pp(t)`, only that death claim is paid in cash:
`surr_value_pp(t) = min(surr_value_uncapped_pp(t), death_leg_pp(t))` and `call_value_pp(t)` likewise, both under `surr_cap_active()`
(the item `surr_death_cap` of `param_tariff_type.csv` is 1, and the contract is not `termfix`). The excess, `surr_excess_pp(t)`, is
continued *beitragsfrei* and is reported, not paid and not projected. The suicide share of `benefit_death_pp` takes the capped value.
No check cell is changed, the reserves are not read by the cap, and `death_leg_pp` reads no surrender value, so no cycle arises. See
`technical-notes.md`, "The cap of the surrender value at the death claim (`surr_death_cap`)".

**Bonus mit eigenen Grundlagen (footnote 70, every system).** The bonus sum `Z(k)` under `bonus` is bought at `bonus_pu_single_prem(k)` on the basis of generation 2025: interest `i_B` = 1,00 % from `deckrv_table.csv`, the 2025 unisex smoker table, the *Risikozuschlag* on the death leg. Its own reserve is `BR(k_start) = bonus_res_pp_init`, `BR(k+1) = BR(k)(1 + i_B)`, and the surplus base is `surplus_base_pp(k) = max(res_pp_at(k, "AFT_INT"), 0) + BR(k+1)`, so `zins_ueberschuss_rate(k)` and `term_rate(k)` run on the bonus reserve too. Shipped points are unchanged except schema point 19 (`bonus_res_pp_init` 400 EUR, not zero).

**Wechsel der Überschussverwendung (footnote 71).** From the policy month `surplus_switch_m` (acting only if after `duration_m_init`) the declaration of policy year k is under `surplus_use_next` where `12k + 11 ≥ surplus_switch_m − 1`, else under `surplus_use`. The balance is two pools: the old pool keeps the form of `surplus_use` and its rate (`ans_rate`, or `g` under `fonds`) and gets no credit after the switch; the new pool starts at zero and takes the credits of the years under `surplus_use_next`; `av_sur_pp = old + new`. Death leaves out a pool of form `erlebensbonus`; the bonus sum and the terminal share are left out in an `erlebensbonus` year. Without a switch acting the model is the one above, bit for bit. The model point's `surplus_use_next` `ansammlung` and `surplus_switch_m` 61 on `DE-KLV-0010` and schema point 19 are the same use on both sides and should agree with the parent commit up to rounding; not run (no shell).

`t` = 59 is the twelfth month of the fifth policy year, and the column is quoted there because
that is where the monthly model reproduces the annual one exactly. Through months 48 to 58 the
same three benefits are 50 286,07 €, 50 334,46 € and 50 053,54 € — the year's declaration has not
been made, so `av_sur_close_pp` and `bonus_si_close_pp` still stand at the previous anniversary.
The step is a **plateau and a jump**, once a year, which is what a once-a-year declaration is.

That is exactly the asymmetry the sources record — "compared with the *Bonussystem*, the
*verzinsliche Ansammlung* leads to a higher payment at maturity, while the *Bonussystem*
produces higher death benefits" [R28] — and it is arithmetic rather than coincidence: the
*Ansammlung* compounds at `ans_rate` = 2,90 % on the base path (the *Gesamtverzinsung* of 3,10 % less 0,20 points, footnote 110) while bonus sum insured accumulates at
`rechnungszins` = 1,00 %, but the bonus is **paid-up insurance** whose whole face amount
falls due at once on death. A model that set the two rates equal would lose the
distinction, correctly. *Beitragsverrechnung* moves the surplus out of the benefit stream
entirely: premiums collected fall by 5 349,15 €.

Under *Beitragsverrechnung* the **renewal commission is charged on the tariff instalment
`prem_charged_inst_pp(t)`, not on the collected `prem_inst_pp(t)`**: the intermediary is paid on the tariff premium, the surplus offset
being a discretionary policyholder rebate the insurer may withdraw without invoking § 163
VVG at all [REG-R27].

## Two mortality bases over one sex-specific table

Three quantities, deliberately not two indexings of one:

- **`mort_rate_tariff_at_age(x)`** is the first-order **tariff** rate: it prices and it reserves,
  and for the generations from 2013 on it is a fixed unisex blend of the table,
  `0,65 q₁(M, x) + 0,35 q₁(F, x)` **[std]** (the male share `unisex_mix_male` = 0,65, decision of
  2026-11-26: 0,6 plus a Sicherheitszuschlag of 5 percentage points, in place of ½), because German new business has been unisex since
  21 December 2012 [REG-R34]. Points 1 and 7 differ only in `sex` and price identically; pricing off
  the policy's own row moved that premium by 9,15 € when the model was first written that way, and
  that stays true for the generations from 2013 on. The premium of 2 004,0420 € quoted in these notes
  was struck at ½ and is not recomputed at 0,6; the figure is stale until the model is run. For the
  generations before 2013 (1942 to 2012) `mort_tariff_unisex` is 0 (`param_keyed.csv`, decision
  of 2026-11-26) and the tariff rate is the table's rate of the policy's own sex, so the premium
  and the reserve of those generations differ by sex. For a woman of generation 1942 the rate of
  the tariff and of the best estimate is the **men's** rate of the table less `mort_female_discount`
  = 0,30 (70 %), `mort_female_rate` in `KLV_DE_S/Projection`, decision of 2026-11-26; the other
  generations carry 0 and keep the own table entry. A woman of generation 1967 takes the men's rate
  with no discount, the women's entries of `adst1960_proxy` being the men's numbers, and her derived
  *Bruttobeitrag* is reduced by `prem_female_reduction` = 0,015 (`prem_reduction_factor` and
  `prem_gross_level_pp` in `KLV_DE_S/Projection`); the equivalence `prem_equiv_gross_pp` and its check stay
  on the premium before the reduction (the check on its rounded value, see the rounding below), and the reserve stays on the net premium.
- **`mort_rate_base(t)`** is the table's rate on the policy's own sex (for a woman of generation 1942
  the discounted men's rate), and
  **`mort_rate(t) = mort_rate_base(t) × mort_be_factor`** with `mort_be_factor = 0.75`
  **[std]** is the best estimate that **projects**. The 33 % wedge is the
  *Sicherheitszuschlag*, whose systematic release **is** the *Risikoüberschuss* [REG-R47] —
  which this model does not compute, and which a model that reserved on the best estimate
  would have thrown away. `res_pp` is invariant to `mort_be_factor`; `pols_death` moves
  with it.
- **`rating_factor`** is a third thing again: the *Risikozuschlag* [R5]. It multiplies the
  first-order rate in the **death leg of the pricing and the prospective reserve only** —
  never the survivorship, never the benefit, never a best-estimate rate. The pricing (the premium) reads it for the whole
  term; the prospective reserve and the surrender value read it as `rating_factor_at(t, purpose)`, which is `1` after
  `rating_end_m` (decision of 2026-11-27, see the end of the rating below). On model point 14
  it raises the *Bruttobeitrag* from 2 530,90 € to 2 611,45 € and leaves `mort_rate` and
  the death benefit untouched.
- **`rating_add_permille`** is the additive *Risikozuschlag* of a substandard risk, in per mille of the sum a year
  [std, decision of 2026-11-26]. It raises the **second-order** death rate `mort_rate(t)` by `rating_add_permille / 1000`
  while the rating holds (`rating_end_m`, the last policy month, 0 for never), capped at 1, so the decrements and claims
  carry it; and it adds the same rate times the sum insured to the premium each premium-paying year, `rating_prem_pp(k)`,
  pro rata to the rated months of that year (so a rating ending mid-year is surcharged only until `rating_end_m`),
  unloaded by `phi`. It is not in the first-order equivalence and not in the reserves, which stay on the tariff's rates,
  so `check_equivalence` and `check_res_roll_fwd` are unchanged. It is `0.0` on every point. The technical notes give
  the mechanics ("The additive Risikozuschlag").
- **`rating_age_shift`** is the age shift of a substandard risk in years [std, decision of 2026-11-26]. The life's
  death rates are read at the attained age plus this shift: the first-order tariff rate `mort_rate_tariff_at_age`,
  which prices and reserves, and the best estimate `mort_rate(t)`, which drives the decrements and claims, both
  through the table's access (`mort_table_access`, which carries the shift). The premium follows by the equivalence,
  with no surcharge added; the reserves stay on the tariff's rates, so `check_equivalence` and `check_res_roll_fwd`
  are unchanged. In the premium it holds for the whole term; in the reserves and the best estimate it is read through
  `rating_shift_at(t, purpose)`, which is `0` after `rating_end_m` (decision of 2026-11-27, see below). It is `0` on every
  point but point 18, which carries 3 years. The technical notes give the mechanics ("The age shift of a substandard risk",
  "The end of the Risikozuschlaege").
- **End of the rating** (decision of 2026-11-27, task befristeter Risikozuschlag). Where `rating_end_m` is greater than 0,
  every Risikozuschlag of the contract ends after policy month `rating_end_m`: `rating_factor` reads `1`, `rating_age_shift`
  reads `0` and `rating_add_permille` reads `0` in the prospective reserve, the § 169 value, the surrender value and the best
  estimate. The premium is not recalculated: the level premium struck at issue on the rated factor and shift stays as it is,
  and the additive premium surcharge `rating_prem_pp(k)` ends at `rating_end_m` as before. The tariff rates of a year are read
  at its opening month (`rating_applies(12 k, purpose)`), so a year is rated or not as a whole for the annual reserve, and the
  monthly best estimate reads the test at its own month. `rating_end_m` of 0 changes nothing. The check cells are not changed:
  `check_equivalence` reads the premium's basis, `check_res_roll_fwd` reads the factor and the shift of each policy year on the
  same basis in its two sides.

The table itself is `dav2008t_proxy` of the core's table factory, the tariff's choice in the
row `mort_table` of `param_tariff_type.csv`: a **[std]** Makeham-form proxy anchored at
`q(M, 37) = 0.0012`, read through the core's cells, and **one table serves both legs**. From generation 2008 on the smoker status chooses the table in both legs: a smoker
is on `dav2008t_r_proxy` (1,76 times the constant and the factor of `dav2008t_proxy`) and a non-smoker on
`dav2008t_nr_proxy` (0,8 times them), both **[std]** Setzungen, chosen by the items `mort_r_table` and `mort_nr_table`
of `param_tariff_type.csv` and read in the Projection's `mort_table_access` (decision of
2026-11-26). For
generation 1942 the row `mort_table` of `param_keyed.csv` gives `adst1924_proxy` instead, the
proxy of the Allgemeine Deutsche Sterbetafel 1924/26 for men, a **[std]** Makeham law with the
Setzungen `m_a` = 0.00066, `m_b` = 8.646054715e-05, `m_c` = 1.1, the women's entries set equal
to the men's, ages 0 to 120 and end age 121 (decision of 2026-11-26); no shipped point carries
generation 1942. For generation 1967 the row gives `adst1960_proxy`, the proxy of the Allgemeine
Deutsche Sterbetafel 1960/62 for men, with `m_a` = `f_a` = 0.00044, `m_b` = `f_b` = 5.764036477e-05,
`m_c` = `f_c` = 1.1, ages 0 to 120 and end age 121, all Setzungen; no shipped point carries
generation 1967 either. For generation 1987 the row gives `st1986_proxy`, the proxy of the Sterbetafel
1986 for men and women, a **[std]** Makeham law with `m_a` = 0.000308, `m_b` = 4.034825534e-05,
`m_c` = 1.1, `f_a` = 0.0002156, `f_b` = 2.824377874e-05, `f_c` = 1.1 (the women's values at 0.7 of the
men's), ages 0 to 120 and end age 121, all Setzungen (decision of 2026-11-26); no shipped point carries
generation 1987. For generations 1994, 2000, 2004 and 2007 the row gives `dav1994t_proxy`, the proxy of
DAV 1994 T, a **[std]** Makeham law with `m_a` = 0.000264, `m_b` = 3.458421886e-05, `m_c` = 1.1, `f_a` =
0.0001848, `f_b` = 2.42089532e-05, `f_c` = 1.1 (the women's values at 0.7 of the men's), ages 0 to 120 and
end age 121, all Setzungen (decision of 2026-11-26); no shipped point carries these generations. The direction of prudence forks — a death benefit wants mortality assumed higher than
expected, a survival benefit lower [REG-R47] [REG-R48] — so no single first-order table is
prudent for both. German practice resolves that in the tariff rather than in the table and
the model follows, with the compromise named rather than papered over.

## The Ratenzahlungszuschlag applies to an unechte Zahlweise only

`prem_freq_load()` is the table value where `unterjaehrig_form` is `unecht` — 1,000 annual,
1,020 half-yearly, 1,030 quarterly, 1,050 monthly **[std]** — and **exactly 1,000 where it
is `echt`**, because a genuine sub-annual *Versicherungsperiode* is not an instalment of an
annual one and carries no loading [R28]. Model points 4 and 5 are the same monthly contract
under the two readings and differ by 1 642,40 € of projected premium.

**The other half of the *Zahlweise* is now real.** `instalments()` no longer merely justifies a
loading it does not otherwise touch: `prem_cycle() = 12 // instalments()` is the collection
period in months, `prem_due(t)` is true when `duration_mth(t) % prem_cycle() == 0` in the premium term, and
`prem_inst_pp(t) = prem_paid_pp(duration(t)) / instalments()` where one falls due is a single
instalment rather than a year's premium — formed from the annual amount so the
*Beitragsverrechnung* offset is spread over the year exactly as the charge is. An annual payer is charged in month 0 of each policy year and nothing in
the other eleven; a monthly payer is charged every month; a quarterly payer in months 0, 3, 6
and 9. The cohort that has already died or surrendered mid-year pays nothing further, which is
why the point 4 / point 5 gap moved from 1 668,26 € to 1 642,40 € — an annual grid had to
collect the whole year's premium from a cohort measured at the year's start.

## Inputs are external files

The six input CSVs live **in this directory**, beside `run.py` — not inside the model
folder; beside them lie the three files of the schema of the model points, `schema_columns.csv`, `schema_values.csv` and `schema_neutral.csv`, the first two read by the core by their fixed names, the third read by no cell (`docs/core.md`, "The schema of the model points"). `KLV_DE_S/` holds nothing but formulas:

```
products/kapitallebensversicherung/
  model_point_table.csv        <- inputs live here
  lapse_table.csv
  surplus_rate_table.csv
  prem_freq_table.csv
  deckrv_table.csv
  param_tariff_type.csv
  run.py
  model.md
  product-spec.md              <- the documents this model implements
  technical-notes.md
  sources.md
  KLV_DE_S/                    <- formulas only
    __init__.py                   (model docstring)
    _system.json
    Data/__init__.py              (reads the CSVs, once per model)
    Projection/__init__.py        (the by-policy projection)
```

This follows lifelib's `annuallife/TradLife_A`, which keeps its input file beside the model
and reads it at run time. It is the opposite of `basiclife/BasicTerm_S`, which stores its
inputs *inside* the model through modelx's IOSpec machinery — hence no `_data/` directory
and no embedded values here at all.

### Read once, in `Data`

`Projection` is parameterized by `point_id`, so every `Projection[N]` is a separate
ItemSpace with its own cells cache. Readers placed there would re-read every file for every
policy. They live instead in an unparameterized **`Data`** Space, which `Projection`
references as `data` — so each file is read once per model no matter how many policies are
projected. `test_model_conventions_de.py` counts the reads against the set registered in
`de_registry.INPUT_FILES`. `Data.input_dir()` resolves the location from
`_model.path.parent` when the model is read, so it works wherever the repository is checked
out.

**The trade-off:** the model is not portable on its own. Copy `KLV_DE_S/` without the CSVs
and it will read fine, then fail on first evaluation. What you gain is that a diff of the
model shows logic changes only, and an input can be swapped in place with no formula change.

| Reference | Cells | File | Contents and provenance |
|---|---|---|---|
| `model_point_file` | `model_point_table()` | `model_point_table.csv` | Twenty-four configurations, the fourteen of the tariff and behind them the ten schema points of the schema build, each computed as the point it descends from (`technical-notes.md`). **Point 1 is the worked-example anchor** (M 37, term 25, 50 000 €, ratio 1,00, annual, 1,00 %, zillmered, `ansammlung`, `base`). The **only file without a `provenance` column**: a model point is a configuration, not an assumption |
| (no file) | (the core's `mort_rate_at_age`, `mort_rate_tariff_at_age`) | `mort_table` in `param_tariff_type.csv` | First-order death rates by sex and age 0–120: the table `dav2008t_proxy` of the core's table factory (`docs/core.md`, "The table factory"), its parameters rows of `core/Core/Data/param_tables.csv`. **[std]** Makeham proxy `q(M, x) = 0.00022 + 2.8820182383e-05 × 1.10^x` for males and a three-year setback for females, `0.00016 + 2.1653029589e-05 × 1.10^x`, the male factor fixed by the anchor `q(M, 37) = 0.0012`. Stands in for **DAV 2008 T**, which is cited and never shipped [R14]. The table is shared with the other tariffs that choose it, so a tariff changes its mortality by its choice or its factor, not by the table's rows |
| `lapse_file` | `lapse_table()` | `lapse_table.csv` | Two different things by policy year: `lapse_rate`, the surrender **decrement**, and `stornoabzug_rate`, the **deduction**. Both **[std]** — the only German data are market aggregates that count conversions to *beitragsfrei* alongside surrenders [R20] |
| `surplus_rate_file` | `surplus_rate_table()` | `surplus_rate_table.csv` | `decl_rate`, `term_rate` by scenario and policy year (`ans_rate` is no longer read, footnote 110); `base`, `low`, `nil`. The 2,70 % declared rate is [S11]; held level, and the other two paths, **[std]** |
| `prem_freq_file` | `prem_freq_table()` | `prem_freq_table.csv` | `instalments` and the *Ratenzahlungszuschlag* by frequency. The 2 / 3 / 5 % market convention [R28]; the single values **[std]** |
| `deckrv_file` | `deckrv_table()` | `deckrv_table.csv` | Both DeckRV ceilings by `generation` (the tariff generation) — § 2's *Höchstrechnungszins* and § 4's *Höchstzillmersatz* — because both are fixed at conclusion for the **generation** of the contract and travel with it [REG-R14] [REG-R15] [REG-R16] |
| `benefit_exclusion_file` | `benefit_exclusion_table()` | `benefit_exclusion_table.csv` | The share of the deaths that pay the *Rückkaufswert* instead of the death benefit by `benefit_exclusion_id` (`none` 0, `ausschluss_a` 10 %, `ausschluss_b` 25 %), footnote 118 [std] |
| `param_file` | `param()` | `param_tariff_type.csv` | The tariff-type parameters by `item`, each with its `value`, `basis` and `provenance`: `mort_table`, the tariff's choice of its death table, `dav2008t_proxy`; `mort_be_factor` 0.75, the step from the first-order table to the best estimate, and `unisex_mix_male` 0.65, the male share of the unisex tariff blend (0.6 plus a 5-point Sicherheitszuschlag, by the task of 2026-11-26), are **[std]**; the first-order tariff loadings and the second-order expense basis, `load_*`, `expense_*` and `comm_*`, stand **on the same level** as rows of this file, because the difference between them *is* the *Kostenüberschuss*: the tariff has one cost row, so it has no cost table (ceilings cited [R7] [REG-R16] [R29]; every level **[std]**); the house-wide, technical and statutory items, the check tolerance `check_tol` (a float comparison tolerance, not an actuarial assumption), the § 169 Abs. 3 spread `surr_spread_years` and the § 161 window `suicide_years` among them, are in the core file `core/Core/Data/param_core.csv`, read by the same `param()`; `uv run python tools/params.py kapitallebensversicherung` lists every item the tariff reads with its value, layer, basis and provenance |

Every file but the model point table carries a per-row `provenance` column, which is this
library's second ruling and is machine-checked.

## The identities the model publishes

Nine `check_*()` cells, each taking no argument and returning a `bool` over the whole frame,
each carrying a per-period residual beside it. **The residual's argument follows its cells'
clock:** the six monthly identities carry `check_*_resid(t)` over policy months, and the three
that state an annual account — `check_res_roll_fwd_resid(k)`, `check_surplus_roll_fwd_resid(k)`
and `check_surr_floor_resid(k)` — carry a residual per policy **year**. A Fackler recursion has
nothing to say about a policy month on a tariff whose *Deckungskapital* is only defined at
anniversaries, and inventing a monthly residual for it would have invented a monthly reserve.

**`check_net_cf()` — this library's first ruling — is
`net_cf == premiums − claims_death − claims_maturity − claims_lapse − expenses −
commissions`, rebuilt from `result_cf()`'s own published columns.**

The other eight: `check_pols_roll_fwd()`, the in-force recursion and the final year's
maturity count; `check_decrement_closure()`, deaths plus surrenders plus maturities summing
to `pols_if_init()` by direct summation over the exit cells; `check_res_roll_fwd()`, the
Fackler recursion `(V + P^Z + uplift)(1 + i₁) = f q₁ SD + (1 − q₁) V(k+1)` computed
retrospectively on the left and prospectively on the right — the strongest single check in
the model, since it holds only if the premium, the first-order mortality, the
*Rechnungszins* and the prospective formula are mutually consistent;
`check_surplus_roll_fwd()`, whichever of the three surplus ledgers is live;
`check_surr_floor()`, § 169 Abs. 3 (its payable leg is asserted non-negative only, so the surrender gate of generations 1942, 1967 and 1987 does not trip it); `check_equivalence()`, the first-order pricing
equivalence; and `check_rechnungszins_cap()` and `check_zillmer_cap()`, the two DeckRV
generation ceilings. The last two are **parameter invariants** rather than roll-forward
identities, and they live in the model rather than in a build script because a German model
point's generation *is* an assumption: a 4,00 % guarantee on a 2025 generation is not a stress,
it is a data error.

`check_zillmer_cap()` and `check_surr_floor()` are separate on purpose. § 4 DeckRV caps
**how much** may be zillmered — a cap on the *charge* — while § 169 Abs. 3 VVG fixes **how**
the acquisition cost is spread for the surrender floor — a floor on the *value* [R2] [R7]
[REG-R16] [REG-R28]. One search summary in the corpus conflates them; delib does not.

## Modules that are off in the base run

One construction is implemented and switched off, and two lapse modules are specified and not
built, so the base run reproduces the worked example; the formulas below are their specification.

| Module | Switch | Off value | What it does |
|---|---|---|---|
| Premium-shock lapse, not built | `beta_shock`, an unread Reference, removed | `0.0` | `1 + β·max(0, prem_paid_pp(k)/prem_paid_pp(k−1) − 1 − 0.05)`. Inert on a level *Bruttobeitrag*, but live under *Beitragsverrechnung*, where a fall in the declared rate raises the *Zahlbeitrag* |
| Rate-gap lapse, not built | `lapse_gap_a`, an unread Reference, removed | `0.0` | `a·max(0, ref_rate − decl_rate(k) − 0.005)` on `ref_rate = 0.03` (unread too, removed), keyed on the gap between the declared rate and what is available elsewhere |
| *Beteiligung an den Bewertungsreserven* | `bwr_rate`, a row of `param_tariff_type.csv`, and `bwr_rechnungszins_cap` = 0.02, a second row of it | `0.0` | Adds `bwr_rate_eff × res_guar_pp(n − 1)` to the maturity benefit, where `bwr_rate_eff` is `bwr_rate` but zero for a contract whose *Rechnungszins* exceeds the cap (task decision of 2026-11-27, product-spec.md footnote 72). § 153 Abs. 3 VVG allocates half the reserves determined on termination [R1], but § 139 VAG permits participation only to the extent they exceed the *Sicherungsbedarf* [R8], and that need has routinely exhausted them |

`bwr_rate` enters and the two specified lapse modules would enter through **annual** quantities, and both would move `lapse_rate`, the
year's rate, rather than `lapse_rate_mth` — a shock to a decrement is a statement about the year
and the geometric split then carries it into the months on its own.

`term_surr_share`, a row of `param_tariff_type.csv` (1 since the decision of 2026-11-27, footnote 111), is a second switch of the same kind, with `bwr_rate`: it says whether the accrued
*Schlussüberschussanteil* is paid on surrender, and a user who reads a carrier's wording differently would set it first. **No German calibration of
any of these numbers exists in the corpus**, which is why both ship off while the two lapse modules are not built.

Also not implemented, and stated rather than left to be discovered: no premium-default path
(§§ 37 and 38 VVG were never researched, gap 20), the *Widerruf* of § 152 VVG (likewise
unresearched) is a task decision since 2026-11-27, 1 % of the contracts in their first month (product-spec.md footnote 117), its statutory measure of the refund open, so it is no longer absent; no dynamic *Beitragsfreistellung* take-up — the election is a deterministic model
point column because the corpus gives **no take-up rate at all** [R3] [R20] — no management
action on the declared rate, and no *Zusatzversicherung*, *Kapitalwahlrecht* or *Dynamik*.

## The lifelong sum: the tariff sterbegeld has its term fixed by age

Under `tariff_id` = `sterbegeld` (product-spec.md footnote 79, a task decision of 2026-11-27) the sum insured is paid on a
death at any age and, at the latest, at the attained age of 100 to the survivors; the premium is paid up to the attained
age of 85 or to a death. The model reads the term and the premium term from the age at issue: `policy_term_m()` is
`12 x (100 - issue_age)` months and `prem_term_m()` is `12 x (85 - issue_age)` months, the ages being the items
`sterbegeld_age_ablauf` and `sterbegeld_age_praemie` of `param_tariff_type.csv`, and the issue age must be 0 to 83, the item `sterbegeld_age_issue_max`. The
columns `policy_term_m` and `prem_term_m` are not read for this tariff, and the other tariffs read them as before. The
rest of the endowment stands: a death ends the contract and the premium, the survivors receive the sum at the *Ablauf*, and
the surrender deducts the fixed 50 euro. The check cells are not changed. No shipped point carries the tariff; the
technical notes give the mechanics ("The tariff sterbegeld").

Under the same tariff a *Wartezeit* of two policy years applies to the death benefit (product-spec.md footnote 80, a task
decision of 2026-11-27, amended to two years by the task "Selbsttötung: Wartezeit zwei statt drei Jahre im Tarif sterbegeld"):
in the first two years a death that is not an accident pays the premiums paid to date, `prem_cum_pp(t)`, and an accidental
death, 5 % of the deaths in the window, pays the full benefit. The § 161 VVG suicide window stays at three years. The two
items are keyed rows of `param_keyed.csv` (`sterbegeld_wait_years` = 2, `sterbegeld_accident_share` = 0.05). The premium and the
reserves stay on the full sum insured, so the refund is a claim rule on a full-sum tariff; the owner decides whether the
premium should follow it. The technical notes give the mechanics ("The Wartezeit of the tariff sterbegeld").

## The refund on death: the tariff erleben_brg pays only on survival

Under `tariff_id` = `erleben_brg` (product-spec.md footnote 81, a task decision of 2026-11-27) the endowment pays the
*Erlebensfallleistung* at the *Ablauf* to a survivor, and a death before it pays no sum but the premiums paid to date,
`prem_cum_pp(t)`, in every policy year. The gate is `Projection.erleben_brg()`; no keyed item is needed, and the term and
premium term are the model point's columns as on the endowment. In the first three years the § 161 VVG substitution of
the suicide share stands as before. The premium and the reserves stay on the full death sum, as for the Wartezeit, so
the refund is a claim rule on a full-sum tariff; the owner decides whether the premium should follow it. The technical
notes give the mechanics ("The tariff erleben_brg"). No shipped point carries the tariff, and the check cells are not
changed.

## The premium refund on death: every tariff pays the larger of the sum and the premiums paid

Under every tariff (product-spec.md footnote 82, a task decision of 2026-11-27) a death pays the larger of the
*Todesfallleistung* and the premiums paid to date, `prem_cum_pp(t)`: the premiums are refunded only where they exceed the
benefit. The switch is the item `premium_refund` = 1 in `param_tariff_type.csv`, read by `Projection.premium_refund()`,
so it is on for every tariff and off with 0. The tariff erleben_brg keeps its own refund (footnote 81), and the Wartezeit of
the tariff sterbegeld keeps its refund in the window. The premium and the reserves stay on the full death sum, so the refund
is a claim rule on a full-sum premium and the owner decides whether the premium should follow it. Unlike the tariffs of
footnotes 79 to 81, this rule is on in the shipped table, so shipped points move wherever the premiums paid exceed the
death benefit; the check cells are not changed, since `check_net_cf` reconciles the claims through the same leg. The
technical notes give the mechanics ("The premium refund on death").

## The floor of half the premiums: the tariff vl pays at least that share on surrender and on a paid-up sum

Under `tariff_id` = `vl` (product-spec.md footnote 83, a task decision of 2026-11-27) the *Rückkaufswert* payable is at
least `vl_prem_floor_share` (0,5, `param_tariff_type.csv`) of the premiums paid to date, `prem_cum_pp(t)`, from the start
of the contract, and the *beitragsfreie Versicherungssumme* bought on a *Beitragsfreistellung* is at least the same share of
the premiums paid to the election. The gate is `Projection.tariff_vl()`; the functions are `vl_prem_floor_pp(t)`, read by
`surr_value_pp`, and `vl_paid_up_floor_pp()`, read by `bfz_si_pp` and, through the purchase, by `bfz_uplift_pp`. The tariff
carries no *Zusatzbausteine*: no rider is modelled for any tariff of the product. The floor is not in the premium or the
reserves before the election, so the insurer carries the difference. No shipped point carries `tariff_id` = `vl`, and no
`check_` cell is changed: the uplift is struck on the larger purchase, which keeps `check_res_roll_fwd` closed where the floor
binds. The technical notes give the mechanics ("The tariff vl (`tariff_id` = `vl`)").

## The Wartezeit of the surplus: the tariff vl declares no surplus in its first two policy years

Under `tariff_id` = `vl` (product-spec.md footnote 109, a task decision of 2026-11-27) no surplus is declared in the policy years
up to `surplus_wait_years` = 2 (`param_keyed.csv`; 0 in `param_tariff_type.csv` for every other tariff). The gate is
`Projection.surplus_waiting(k)`, read in `surplus_credit_pp(k)`, which is then zero, and in `term_bonus_pp(k)`, where no
*Schlussüberschussanteil* accrues for the year; `surplus_wait_years()` reads the item and is 0 on a `tariff_tier` = `kollektiv`
point whatever its tariff. The surplus is credited from the third policy year, the year the risk and basic surplus already run.

**The Schlussüberschussanteil on death and on surrender** (task decision of 2026-11-27, product-spec.md footnote 111). The balance
`term_bonus_close_pp(t)` is unchanged, but a death and a surrender (and a call) pay only the share `term_bonus_paid_pp(t)` =
`term_bonus_close_pp(t)` × `term_bonus_pay_share(t)`. That share is zero until the completed policy years reach
`term_bonus_wait_years()`, the smaller of a third of the policy term (`term_bonus_wait_divisor` = 3) and ten years
(`term_bonus_wait_max_years` = 10), and from then on it is the completed years over the term, capped at one. The *Ablauf* pays the
balance whole. The surrender switch `term_surr_share` is 1, so `surr_value_pp(t)` reads the same share. Nothing is executed (no shell).
No `check_` cell is changed: the surplus ledger reads the same `surplus_credit_pp`, zero in the wait. No shipped point carries
`tariff_id` = `vl` or `tariff_tier` = `kollektiv`, so no shipped point moves. The technical notes give the mechanics ("The
Wartezeit der Überschussbeteiligung (`surplus_wait_years`)").

## The Ansammlungszins: 0,2 points under the Gesamtverzinsung, at least the Rechnungszins

Task decision of 2026-11-27 (product-spec.md footnote 110). `ans_rate(k)` is no longer a table cell: it is
`max(gesamt_rate(k) − ans_rate_margin, int_rate_yr(k, "bonus"))`, where `gesamt_rate(k)` = `decl_rate(k)` (the laufende
Verzinsung) plus `ans_terminal_rate(k)` (`term_rate(k)`, zero for generations 1942, 1967 and 1987, whose terminal share is no rate),
and `ans_rate_margin` = 0,002 of `param_tariff_type.csv`. On the `base` path the rate is 2,90 %; on the `nil` path the floor binds and
the rate equals the Rechnungszins. The column `ans_rate` of `surplus_rate_table.csv` is no longer read and is stale. The rule feeds
the accumulating uses through `pool_rate` and `accum_rate`: the *verzinsliche Ansammlung*, the *Dauerabkürzung* (footnote 67) and the
*Erlebensfallbonus* (footnote 69). The `check_` cells are not changed; the surplus ledger
reads `ans_rate` through `av_sur_pp`, so its identity holds at the new rate. No shipped figure has been recomputed (no shell).

## No mortality in the premium and the reserve: the tariff kapitalisierung pays its Guthaben on death

Under `tariff_id` = `kapitalisierung` (product-spec.md footnote 84, a task decision of 2026-11-27) the first-order death rate of
the premium, the reserve and the surrender value is zero: `mort_rate_tariff_at_age` returns 0 on the purposes `prem`, `res` and
`surr`, and the premium is that of a pure endowment. The bonus basis (`bonus`) keeps the table's rate. The best estimate of the
projection is unchanged, so deaths still occur at `mort_rate`, and on a death the claim is the *Guthaben* `kapital_guthaben_pp(t)`
(the guaranteed § 169 value with the surplus balances, the *Todesfallbonus* and the *Sockelbetrag*), plus the deposit and less the
set-off, in place of the sum. The gate is `Projection.kapitalisierung()`; the sum, the death floor, the premium refund and the
erleben_brg refund are not read on this tariff. The reserve roll-forward closes on the zero rate by the same algebra as before, and
no `check_` cell is changed. The rule is **[std]**: no German wording located states such a death benefit without mortality in the
premium. No shipped point carries the tariff. The technical notes give the mechanics ("The tariff kapitalisierung").

## The group tariff: half the acquisition cost, commission and Stückkosten

Under `tariff_tier` = `kollektiv` (product-spec.md footnote 85, a task decision of 2026-11-27) the model point carries one
half of the acquisition cost, of the initial commission and of the per-policy *Stückkosten*. The factor is `tier_cost_share()`,
the item `kollektiv_cost_share` = 0,5000 of `param_tariff_type.csv` for `kollektiv` and 1.0 for `einzel`, which every shipped
point carries. It multiplies the one-off and makler acquisition loading `alpha_rate`, which the premium equivalence reads, so the
premium is struck on the halved loading and the Zillmer reserve follows; the Versicherungssumme and single-premium and running
rates; the initial commission `comm_init_rate`; and the 300 EUR at issue and the 45 EUR maintenance expense of `expenses_pp`. The
renewal commission, the collection loading, the sum-proportional administration and the claim expense are not scaled. The gate is
`Projection.is_kollektiv()`, which raises on any value but the two of the column. No check cell is changed, and no shipped point
moves. The rule is **[std]**: no German wording located states the cost of a group tariff of an endowment. The technical notes
give the mechanics ("The Kollektivtarif (`tariff_tier` = `kollektiv`)").

## The exit from the group agreement: the individual Stückkosten and a re-struck premium

Under `tariff_tier` = `kollektiv` with `collective_exit_m` above 0 (product-spec.md footnote 128, a task decision of 2026-11-27)
the contract leaves its group agreement in that policy month. From that month the maintenance expense (the 45 EUR a year) is the
individual tariff's in full, `maint_cost_share(t)` in `expenses_pp`. From the policy year the month opens, the premium is re-struck
by the equivalence principle over the remaining terms, from the *Deckungskapital* of that year, the remaining sum and the remaining
term, with the individual *Stückkosten* and the direkt running cost at full rate; the factor on the premium of issue is
`collective_exit_factor()`, and the reserve follows it by the premium-adjustment machinery of footnote 125. The acquisition loading is
not struck again, as that cost was paid at issue. The sum insured stays. The gate is `collective_exit_year()`: a non-anniversary exit,
an exit at issue, an exit after the premium term, a makler contract and the paid-up or premium-pause states raise `ValueError`, where
the trigger is set. On an `einzel` point, or on the neutral value 0, nothing changes and no error is raised. Point 21 carries
`collective_exit_m` = 109 on an `einzel` tariff, so it is inert. The rule is **[std]**; the technical notes give the mechanics
("The exit from the group agreement (`collective_exit_m`)").

## The coinsurance: the carrier's share of every flow and balance

Under `coinsurance_share` below 1 (product-spec.md footnote 88, a task decision of 2026-11-27) the carrier holds that share of
the contract, and every cash flow and every balance of the contract enters at it. The mechanism is the opening count: the
gate `Projection.coinsurance_share()` reads the column, and `pols_if(t_start())` is that share times `pols_if_init()`. The
recursion of the in-force count, the exits, the premiums, the claims, the expenses, the commissions and the policy loan's
interest are all products of this count, so they carry the share without a cell of their own. The per-policy amounts (the
premium rate, the sum insured per policy, the reserves and the surplus balances per policy) are not scaled. The one check
cell that closes on the opening count, `check_decrement_closure`, reads the same share; its tolerance does not change. No
shipped point carries a share below 1 except schema point 16, which the table gives 0.5 and which therefore no longer
equals point 2 (open, the table is not changed). The rule is **[std]**: no German wording located states a coinsurance of an
endowment. The technical notes give the mechanics ("The Mitversicherung (`coinsurance_share`)").

## Two lives: the tariff verbunden is joint in every rate, and off in the base run

Under `tariff_id` = `verbunden` (product-spec.md footnotes 77 and 78, a task decision of 2026-11-27) the contract insures two lives
and pays on the first death of them (`joint_form` = `first`) or on the second, the last death (`joint_form` = `last`, footnote 78),
and at the *Ablauf* if the contract is then in force. Under `first` the one rate that carries it is the joint annual and monthly
death rate `q1 + q2 - q1 q2`, read by the first-order tariff (`mort_rate_tariff`), the best estimate of the in-force
(`joint_mort_rate_mth`) and the bonus basis (`bonus_q_year`). Under `last` the survivorship is `p1 + p2 - p1 p2` (at least one life
alive), its annual rate is the rate of the second death, `1 - p(y+1)/p(y)`, and the monthly rate is `prob_second_death(t) / prob_any_alive(t)`
of the core's state probabilities; the in-force is then the survivors of either life. In both forms the premium, the reserve and
the projection stand on the same survivorship of both lives. The second life's rates come from the core's second decrement order (`age2`, `mort_rate2`) with its own table access.
No shipped point carries the tariff, so every base-run number is unchanged. The checks are not changed; they read the joint
cells through the same functions. Nothing was run (no shell).

## Sign convention

`net_cf` is **income positive** — *Beiträge* in, claims, the *Barauszahlung* (`claims_partial`, zero unless `surplus_use` = `bar`) and the *Direktgutschrift* of the anniversary (footnote 112, every use), expenses and commission out —
which is the notes' own orientation and the library-wide sign. `liability_cf` publishes the
same stream outgo-positive, `liability_cf(t) = −net_cf(t)` exactly, and both are columns of
`result_cf()` so the identity is verifiable in the frame rather than only in prose. A
Solvency II best estimate is `Σ v(t) × liability_cf(t)` over the relevant risk-free term
structure, plus a risk margin [REG-R1] [REG-R2] [REG-R6]; nothing in this library discounts.

`expenses` **excludes** commission, which is the deliberate difference from the frlib
chassis, where the commission sits *inside* the expense column and is published beside it.
Here `commissions` is a separate line, so the six flow columns of `result_cf()` sum to
`net_cf` with no double count. Whichever convention a model takes, taking both at once is
the error, and `check_net_cf()` is what makes the choice checkable.

**Result columns of the schema build.** Behind the columns of its statement `result_cf()` carries five more, `res_tariff`, `zzr`, `claims_partial`, `claims_rider` and `loan_cf`, the result columns the schema of the result tables gives this product class (`docs/vorbau.md`). Four of them are **zero in every month** and stand outside `net_cf`, `liability_cf` and every check: the model computes none of them yet. `loan_cf` is computed: the interest of the policy loan, income, which enters `net_cf` through `income_other` and is reconciled by `check_net_cf` (technical notes, section "The policy loan"). The technical notes list them with the quantity each is to hold.

## Naming

Cells follow lifelib's `basiclife/BasicTerm_S` and `savings/CashValue_SE` wherever those
models have an analogue: `pols_*` for policy counts, plural nouns for cash flows, `*_rate`
for rates, `*_pp` for per-policy amounts, `claims(t, kind)` with an uppercase `kind` string,
and `*_at(t, timing)` — or `*_at(k, timing)` on the annual ledgers — for the within-period
reads. The technical notes use compact actuarial
symbols; the full mapping lives in the `Projection` Space docstring. Six cases needed care:

| Notes | Cells | Why |
|---|---|---|
| `q₁(x)`, `q(t)` | `mort_rate_tariff_at_age` / `mort_rate_base` / `mort_rate` | Three quantities: the unisex **tariff** rate that prices and reserves, the table's rate on the policy's own sex, and the best estimate that projects. `mort_ae_factor` is a retired name; `mort_rate_table` is the core's read of the table factory |
| `V(t)` | `res_pp` / `res_net_pp` / `res_zill_pp` / `res_min_pp` / `res_guar_pp` | One symbol, five amounts. `res_pp` is what the contract holds; the middle three are constructions; `res_guar_pp` is the § 169 value at the **end** of the year |
| `B`, `P^n`, `P^Z` | `prem_gross_level_pp` / `prem_net_level_pp` / `prem_zill_pp` | The *Bruttobeitrag*, from the equivalence or, where the point states one in the column `prem_gross_level_pp` or, where that is 0, in `prem_current_pp` (`prem_stated_pp`, footnote 53), the stated premium, and two **pricing quantities that never become cash flows**. `premium_net_pp` is a retired name; `prem_net_level_pp` is the one that won |
| (charged / paid) | `prem_pp(k)` / `prem_paid_pp(k)` | The **year's** *Zahlbeitrag* before and after the *Beitragsverrechnung* offset, with `prem_charged_inst_pp(t)` and `prem_inst_pp(t)` the instalments the *Zahlweise* makes due. The renewal commission reads the charged instalment |
| `U(t)` | `av_sur_pp`, `av_sur_pp_at`, `av_sur`, `av_sur_at` | The **surplus** half of the house account-value pair, on the *Überschussguthaben* — which receives surplus and **never premium**, so `prem_to_av_pp` has no counterpart here and is not published. Library-wide `av_pp` is the *principal* balance (`RV_DE_S`'s and `Basis_DE_S`'s *Deckungskapital*, `FRV_DE_S`'s *Fondsguthaben*) and `av_sur_pp` the *verzinsliche Ansammlung* beside it, which is `RV_DE_S`'s spelling on the one model carrying both; this product's principal balance is a **reserve**, `res_pp`, so there is no `av_pp` here. `withdrawals` is likewise absent: no located wording gives a classic endowment a partial-withdrawal right |
| `w(t)`, `σ(t)` | `lapse_rate` / `stornoabzug_rate` | A decrement and a deduction, in one CSV and easy to confuse. `lapse_rate(t)` returns the **annual** rate of the policy year `t` falls in, per the library convention, and `lapse_rate_mth(t)` is what the recursion applies; `stornoabzug_rate(k)` is a band read by policy **year** and never twelfth-rooted — a deduction is a percentage, not a decrement |

**The sister models that share this chassis.** `KLV_DE_S` is the *Überschussbeteiligung*
chassis the rest of delib's savings side reuses: `RV_DE_S` (*klassische Rentenversicherung*)
is the same machinery with an annuity rather than a lump sum at the *Ablauf*, `Basis_DE_S`
and `Riester_DE_S` add a tax wrapper and a state *Zulage* to it, and `Index_DE_S` spends the
declared surplus on an index participation instead of accumulating it. `FRV_DE_S` does
**not** share it: a unit-linked *Rückkaufswert* is a *Zeitwert* of fund units and not a
*Deckungskapital* [R2]. Across libraries the nearest relatives are lifelib's
`annuallife/TradLife_A`, whose external-input layout this model copies, and frlib's
`Euro_FR_S`, whose *participation aux bénéfices* is the same idea under a different statute
— with the difference that a French *fonds euros* credits a rate to an account balance while
a German endowment credits it to a **reserve**.

## Standardizations used

Everything in this table is **[std]**. The rule the library enforces is that every
quantitative parameter is either source-tagged or marked here.

| Standardization | Value | Rationale |
|---|---|---|
| Mortality proxy and its anchor | the table factory's `dav2008t_proxy`, `0.00022 + b·1.10^x`, `q(M, 37) = 0.0012` | DAV 2008 T is not public and is not redistributed [R14]. The anchor is what makes the worked example reproduce; the table is shared, so a tariff that wants another mortality chooses another table |
| Unisex blend `unisex_mix_male`, a row of `param_tariff_type.csv` | 0.65 | New business is unisex [REG-R34]; **no insurer publishes the portfolio mix behind its own tariff**; 0.65 male by the task of 2026-11-26, the male share 0.6 plus a Sicherheitszuschlag of 5 percentage points (upstream 0.5, the earlier file 0.5 then 0.6); not read by the generations before 2013 (`mort_tariff_unisex` = 0) |
| Unisex switch `mort_tariff_unisex`, a row of `param_tariff_type.csv` (1) and of `param_keyed.csv` per generation before 2013 (0) | 1 / 0 | Generation fact, decision of 2026-11-26: 0 for 1942 to 2012, where the tariff rate is the own sex's table rate; 1 from 2013 on |
| Female discount `mort_female_discount`, a row of `param_tariff_type.csv` (0) and of `param_keyed.csv` for generation 1942 (0,30) | 0 / 0,30 | Decision of 2026-11-26: a woman of generation 1942 takes 70 % of the men's death rate in the tariff rate and in the best estimate **[std]**; 0 for every other generation, so a woman of generation 1967 takes the men's rate through the table's own women's entries |
| Female premium reduction `prem_female_reduction`, a row of `param_tariff_type.csv` (0) and of `param_keyed.csv` for generation 1967 (0,015) | 0 / 0,015 | Decision of 2026-11-26: the derived *Bruttobeitrag* of a woman of generation 1967 is reduced by a flat 1,5 %; a price concession on the equivalence premium, which keeps the loadings and the reserve on the net premium **[std]**; read only for `sex` = F; 0 for every other generation |
| Surrender gate `surr_gate_prem_years`, a row of `param_tariff_type.csv` (0) and of `param_keyed.csv` for generations 1942, 1967 and 1987 (3) | 0 / 3 | Decision of 2026-11-26 **[std]**: no *Rückkaufswert* is paid until three annual premiums have been collected (`surr_gate_open(t)`); zero before, reserves unchanged; a *Einmalbeitrag* never opens a gate above 1 |
| Surrender floor of generations up to 2007, `surr_half_net_to_gen` (2007) and `surr_half_net_share` (0,5), rows of `param_tariff_type.csv` | 2007; 0,5 | Decision of 2026-11-27 **[std]**: the *Rückkaufswert* is at least half the *ungezillmerte Deckungskapital* (`res_unzill_pp`, `res_unzill_close_pp`) where the gate is open (`surr_half_net_floor_pp`); a floor on the payable value only, reserves and § 169 floor unchanged (product-spec footnote 99, technical-notes "The surrender floor of generations up to 2007") |
| Risk surplus shares `risk_surplus_share_early` (0,75), `risk_surplus_share_late` (0,90) and `risk_surplus_share_to_gen` (2013), rows of `param_tariff_type.csv`; first policy year `risk_surplus_from_year`, a row of `param_tariff_type.csv` (3) | 0,75 / 0,90; 2013; 3 | Decision of 2026-11-27 **[std]**: a *Risikoüberschuss* of 75 % of the *Risikoergebnis* (`risk_result_pp`: the tariff death rate less the best-estimate rate, times the net sum at risk, floored at zero) for generations up to 2013 and 90 % for later ones, added to the interest surplus of `surplus_credit_pp(k)` from the third policy year, on a *laufender Beitrag* while a premium is paid (`surplus_risk_rate`, `surplus_risk_base_pp`); zero otherwise |
| `mort_be_factor` | 0.75 | A 33 % first-order safety loading. The *Sicherheitszuschlag* level is not established for any German carrier |
| Age basis | Age last birthday at issue, stepping at the anniversary; for generations 1942, 1967 and 1987 the calendar-year difference `issue_year` − `birth_year` (`issue_age()` override) | **No located German endowment wording states one**; the calendar-year basis of the older generations is a task decision of 2026-11-27 **[std]** (product-spec footnote 98, technical-notes "The age at issue before 1994") |
| `load_acq_bsum_once` | 25 ‰ of the *Beitragssumme* from generation 2015; 40 ‰ for a generation before 2015 (`param_keyed.csv`) | The § 4 DeckRV **ceiling** is cited [R7] [REG-R16]; sitting at it is the choice, no carrier's actual acquisition cost being public (gap 7) |
| `load_admin_prem_inst`, `load_admin_sum_ann` | 3,0 % of premium; 1,5 ‰ of `sum_assured` p.a. | The *form* of the premium loading is established [R28]; the *form* of the sum-insured loading is **not** (gap 17). Neither level is |
| Paid-up administration `load_admin_paid_up_res`, a row of `param_tariff_type.csv` (0,0020) | 2 ‰ of the *Deckungskapital* p.a. for a *beitragsfreier* Vertrag, in place of the 1,5 ‰ of `sum_assured`; no cost on the premium | Decision of 2026-11-26 **[std]** (product-spec footnote 33, technical-notes "The paid-up administration cost"): `expenses_paid_up_pp(t)`, a twelfth a month on the paid-up reserve `res_pp(k, res)` while `is_paid_up(k)`, booked in `expenses_maint` on `pols_if`; not inflated; the premium-paying contract's 1,5 ‰ stays in the pricing equivalence and is not a cash-flow line |
| Administration reserve `admin_res_pp_init`, a model point column (0 on every point) | An *Verwaltungskostenrückstellung* per policy at the valuation date, drawn first for the paid-up administration cost until used up; the part beyond it is booked as expense | Decision of 2026-11-26 **[std]** (product-spec footnote 36, technical-notes "The paid-up administration cost"): `admin_res_left_pp(t)` runs off the paid-up cost `expenses_paid_up_pp` by recursion, `expenses_paid_up_draw_pp(t)` is the part met from it, and `expenses_maint` books the cost less that draw on `pols_if`; only the expense line moves, no premium or reserve |
| Bonus administration `load_admin_bonus_si`, a row of `param_tariff_type.csv` (0,0010) | 1 ‰ of the *Bonussumme* p.a., in addition to the other administration costs; on every contract holding a bonus sum, paid-up or not; no premium-based cost | Decision of 2026-11-26 **[std]** (product-spec footnote 34, technical-notes "The bonus administration cost"): `expenses_bonus_pp(t)`, a twelfth a month on `bonus_si_pp(k)`, booked in `expenses_maint` on `pols_if`; not inflated; not in the first-order premium equivalence, so `check_equivalence` is unchanged |
| Accumulated-surplus administration `load_admin_av_sur`, a row of `param_tariff_type.csv` (0,0005) | 0,5 ‰ of the *Überschussguthaben* p.a., in addition to the other administration costs; on every contract holding a balance, whatever the *Überschussverwendung*, paid-up or not; no premium-based cost | Decision of 2026-11-26 **[std]** (product-spec footnote 35, technical-notes "The accumulated-surplus administration cost"): `expenses_av_pp(t)`, a twelfth a month on `av_sur_pp(k)`, booked in `expenses_maint` on `pols_if`; not inflated; not in the first-order premium equivalence, so `check_equivalence` is unchanged |
| Expense basis | 300 € acquisition; 45 € maintenance at 2,0 % p.a., at most 3 % a year and flat from policy year 20 (`stueck_infl_factor`, product-spec.md footnote 102, decision of 2026-11-27 **[std]**); 120 € per claim | **No carrier charge level is established** (gap 7). The one product-level cost disclosure in the corpus is a PRIIP-BIB for a different product, showing a 5,3 % annual cost impact over twenty years on its own model case [S10]. Sized so the first-year acquisition outgo modestly exceeds what the *Zillmerung* recovers |
| Commission | 2,5 % of the *Beitragssumme* initial, 4,0 % for a generation before 2015; 1,5 % renewal; for a makler 4,0 % initial for every generation and 1,0 % renewal | Set at the 25 ‰ *zillmering* ceiling [R7] (40 ‰ before 2015), which is **not** a commission cap [R29]. **No carrier commission rate is established anywhere in the corpus**. The makler's rates (`comm_acq_bsum_makler`, `comm_renew_makler`, decision of 2026-11-26) are read by `comm_init_rate` and `comm_renew` for `sales_channel` = `makler` only |
| Makler acquisition cost, a row of `param_tariff_type.csv` (`acq_total_bsum_makler` 0,040, `zillmer_bsum_makler` 0,025, `acq_surcharge_years` 5) | 40 ‰ total; 25 ‰ zillmered; 15 ‰ surcharged | Decision of 2026-11-26 **[std]** (product-spec footnote 29): for `sales_channel` = `makler` only, the 15 ‰ not zillmered are a constant surcharge on the premium of the first five policy years (`surcharge_pp`), in the pricing equivalence (`prem_equiv_gross_pp`, `check_equivalence`) and not in any reserve; `standard` unchanged; the makler's commission is its own (40 ‰ initial, 1,0 % renewal, see the row above) |
| Direkt acquisition cost, a row of `param_tariff_type.csv` (`acq_run_prem_direkt` 0,0250) | No one-off acquisition cost (no alpha, no Zillmer, no 300 € expense, no initial commission); 2,5 % of each premium over the premium term instead | Decision of 2026-11-26 **[std]** (product-spec footnote 30): for `sales_channel` = `direkt` only, a loading of the first-order premium in the form of `load_admin_prem_inst` (`acq_run_prem_rate`, `prem_equiv_gross_pp`, `check_equivalence`); not a cash-flow line; the renewal commission stays at 1,5 % |
| Net tariff, the model point column `net_tariff` (1 on points 15 and 24, 0 elsewhere) | No acquisition cost and no commission of any kind: `alpha_rate`, `zillmer_rate`, `surcharge_frac`, `acq_run_prem_rate`, `expense_acq_pp_once`, `comm_init_rate` and `comm_renew` are 0; the administration loadings and expenses are unchanged | Decision of 2026-11-26 **[std]** (product-spec footnote 31, technical-notes "The net tariff"): `is_net_tariff()` takes precedence over `sales_channel`, so the makler costs of points 15 and 24 are not charged; the premium is struck without an acquisition load, the reserve is the net reserve |
| Termfix, the model point column `tariff_id` = `termfix` (points 15 and 24) | The sum insured is paid at the *Ablauf* whether or not the insured is alive; a death pays nothing before it and ends only the premium. The premium is collected from the premium-paying cohort (`pols_prem`), the in-force is reduced by surrender only (`pols_death` = 0, `pols_if_at` `"AFT_DEATH"` = `pols_if`), the pricing maturity carries no survivorship (`tariff_maturity_pv`), and the reserve's death leg is the deferred sum (`termfix_death_res`) | Decision of 2026-11-27 **[std]** (product-spec footnote 74, technical-notes "The Termfixversicherung (`tariff_id` = `termfix`)"): the corpus gives only the premium cessation on death and the fixed-date benefit ([S7] § 3 II); the reserve and the premium-paying cohort are the task's reading. Overrides `pols_if_at`, `pols_death`, `pols_prem` and `tariff_maturity_pv` are declared `derived` in `tests/test_core.py` and are not updated there |
| Teilauszahlung, the model point columns `tariff_id` = `teilauszahlung` and `payout_plan_id` = `plan_a` (no shipped point) | Two part payments of one quarter of the sum insured each, at the end of the first whole policy year at or after the half and at or after three quarters of the term (`Y1 = ceil(n/2)`, `Y2 = ceil(3n/4)`); the rest, a half, at the *Ablauf*; the death benefit stays the full sum | Decision of 2026-11-27 **[std]** (product-spec footnote 75, technical-notes "The Teilauszahlung (`tariff_id` = `teilauszahlung`, `payout_plan_id` = `plan_a`)"): the dates, the shares and the death benefit are the task's reading; the parts are paid to the policies in force at their date and priced in the premium equivalence; the reserve carries the parts still to come and the closing value is the one after the part (`teil_years`, `teil_part_at`, `teil_remaining_share`, `claims_partial`, `maturity_total_pp`, `tariff_maturity_pv`, `pv_benefit_fut`, `res_pp_at` `AFT_INT`, `res_survival_pp`); no claim expense for a part; nothing was run (no shell) |
| Teilauszahlung, `payout_plan_id` = `plan_b` (no shipped point) | One tenth of the sum insured every five years, at the end of policy years 5, 10, ... below the term; the rest at the *Ablauf* (0.6 on a term of 25 years); the death benefit stays the full sum | Decision of 2026-11-27 **[std]** (product-spec footnote 76, technical-notes "The Teilauszahlung (`tariff_id` = `teilauszahlung`, `payout_plan_id` = `plan_a` or `plan_b`)"): the five-year grid and the treatment of the year that closes the term are the task's reading; the same cells as `plan_a` read the plan (`teil_plan`, `teil_years`, `teil_part_share`); a term of five years or less raises |
| Single premium, a row of `param_tariff_type.csv` (`acq_single_prem_rate` 0,0300) and the switch `prem_term_m` = 12 (`is_single()`) | 3 % of the *Einmalbeitrag* as one-off *Abschlusskosten*, paid at issue; no Inkassokosten (`load_admin_prem_inst` = 0); no Zillmer, no makler surcharge, no running cost | Decision of 2026-11-26 **[std]** (product-spec "Charges", technical-notes "The single premium"): the rate is the `alpha_rate` loading of the premium equivalence and the cash cost `acq_single_pp()` at `t_start`, for every `sales_channel` except a net tariff, which keeps none of it; the single premium is read from the premium term, the model point column `prem_form` reads `regular` on every point and is not used |
| `decl_rate` held level | 2,70 % for the whole projection | The **level** is [R26]'s report of Allianz's **2025** declaration for a combined classic life-and-annuity book — no carrier publishes an endowment rate — and holding it level is a modelling choice, not a forecast. `low` and `nil` ship so the sensitivity is exercisable |
| `term_rate` | 0,40 % p.a. of the *Deckungskapital* | **No terminal-bonus rate of any kind was established, for any insurer, in any year** (gap 1). Not read for generations 1942, 1967 and 1987 (see the next row) |
| Terminal bonus accrual `term_bonus_ssum_rate`, a row of `param_tariff_type.csv` (0) and of `param_keyed.csv` for generations 1942, 1967 and 1987 (0,003) | 0 / 0,003 | Decision of 2026-11-26 **[std]**: the *Schlussüberschussanteil* accrues 3 ‰ of the *Versicherungssumme* per completed policy year, `term_bonus_pp(k+1) = term_bonus_pp(k) + 0,003 · sum_assured`, instead of `term_rate` on the reserve; paid at the *Ablauf* and on death as before. 0 for every other generation, which keeps `term_rate` |
| `ans_rate` | A rule, not a table cell (decision of 2026-11-27, footnote 110): `max(decl_rate + term_rate − 0,20 pp, rechnungszins)`, the terminal rate not counted for generations 1942, 1967 and 1987; 2,90 % on the base path | A market convention, struck below the *Gesamtverzinsung*. It matters because `ans_rate > rechnungszins` is what produces the maturity/death asymmetry between the two surplus systems [R28]; on the `nil` path the floor binds |
| `bwr_rate` (row of `param_tariff_type.csv`) | 0.0 | The *Sicherungsbedarf* has routinely exhausted the *Bewertungsreserven* [R1] [R8] |
| `term_surr_share` (row of `param_tariff_type.csv`) | 1.0 | The accrued *Schlussüberschussanteil* is paid on surrender as on death, from a third of the term on (at most ten years), pro rata (product-spec.md footnote 111, task decision of 2026-11-27); `term_bonus_wait_divisor` = 3 and `term_bonus_wait_max_years` = 10 |
| `direct_credit_share` (row of `param_tariff_type.csv`) | 0.25 | The *Direktgutschrift*: a quarter of the interest surplus of a year is paid out in cash at its closing anniversary, whatever the `surplus_use`, and held in no balance (product-spec.md footnote 112, task decision of 2026-11-27); 0 switches it off |
| `bwr_key_init` (model point column) and `bwr_key_rate`, `bwr_key_share` (rows of `param_tariff_type.csv`) | 0 (no key); 0.02; 0.5 | Decision of 2026-11-27 **[std]** (product-spec footnote 126): where the key is above 0 the *Ablauf* pays one half of 2 % of the key in addition, the key growing at each anniversary by the *Deckungskapital*; on a death, a surrender and a call the same participation is paid with the key of the month of exit (footnote 127); cells `bwr_key(t)` and `bwr_key_part_pp(t)`, the latter with the month of exit as its argument |
| `sockel_pp_init` (model point column) | per policy, 0 | Decision of 2026-11-27 **[std]** (product-spec footnote 73): the *Sockelbetrag* is paid on the *Ablauf*, on death and on surrender whatever `bwr_rate` gives, and is credited against the *Beteiligung an den Bewertungsreserven* (`bwr_participation_pp`: the larger of the entitlement and the base amount, never both). The size and the treatment on death and surrender are not sourced; the crediting rule is the task's reading of the catalogue entries U-9 and U-10, which are not in the repository |
| `stornoabzug_rate` schedule | 10 / 7,5 / 5 / 2,5 % by duration band | Against **three** carrier schedules on three incompatible bases — 0–20 % of the *Deckungskapital* decaying to nil over the last ten years, under collective action and a BGH remittal [S3] [R22] [R30]; 50 € + 0,15 % of premiums × years remaining [S9]; 100 € + 0,2 % of (sum insured − reserve) [S18]. Three figures on three bases are not a market range; a declining percentage of the reserve matches one of the three and is the only shape the model's state variables express |
| `lapse_rate` schedule | 5 / 3,5 / 2 / 6 / 2,5 %, and **0** in the final year | The **shape** follows the twelve-year tax threshold [R10] [REG-R45]; the **levels** are not sourced (gap 10). The final-year zero is what makes the survivors leave as a maturity |
| `suicide_share` (a row of `param_tariff_type.csv`) | 0.02 | § 161 VVG's rule is sourced [R4]; **no source gives a suicide share of deaths at any age** |
| `bfz_min_sum` (a row of `param_tariff_type.csv`) | 5 000 € (task decision of 2026-11-27, in place of 2 500 €) | § 165 VVG's test is sourced [R3]; no carrier's *Mindestversicherungsleistung* was located |
| `wd_min_sum` (a row of `param_tariff_type.csv`) | 2 500 € (task decision of 2026-11-27, *Entnahme*) | The sum that must stay after a partial withdrawal, below it the withdrawal is not made (footnote 123); a *Setzung*, no source |
| `dyn_min_prem_m` (a row of `param_tariff_type.csv`) | 60 months | Decision of the owner of 2026-12-08: the fewest months of premium payment that must remain after an anniversary for the dynamic to raise there (`dyn_min_prem_m()`, footnote 119); formerly a literal of `dyn_increase_year`; a *Setzung* |
| `pause_max_m` (a row of `param_tariff_type.csv`) | 24 months | Decision of 2026-11-26 **[std]**: the most months of premium pause a contract uses in all, `pause_m_used_init` counted in; the months beyond are a *Beitragsfreistellung* (`pause_m_excess()`, footnote 50) |
| *Zinstreppe* `int_step_drop` 0,005, `int_step_a_years` 3, `int_step_max_term` 8 (rows of `param_tariff_type.csv`); `int_step_id` `treppe_a` / `treppe_b` | 0,5 pp lower for a single premium of up to 8 years | **[std]**, decision of 2026-11-26; the corpus holds no stepped rate for any carrier |
| Steigender Beitrag `prem_pattern_share` 0,5, `prem_pattern_years` 5 (rows of `param_tariff_type.csv`); `premium_pattern_id` `steigend_a` (points 18 and 24) | half the level premium in policy years 0 to 4, then a constant factor `c` > 1 over the rest of the premium term, equal in present value to the level premium | **[std]**, decision of 2026-11-27 (product-spec.md footnote 86); the reserves stay on the level net premium |
| Fallender Beitrag `premium_pattern_id` `fallend_a` (no shipped point) | a constant factor `c` > 1 over the premium term up to its last five policy years, then half the level premium in those last five years, equal in present value to the level premium; `prem_pattern_share` 0,5, `prem_pattern_years` 5 as above | **[std]**, decision of 2026-11-27 (product-spec.md footnote 87); the reserves stay on the level net premium |
| Five-year spreading read as straight-line | `max(0, 1 − k/5)` | § 169 Abs. 3's *gleichmäßige Verteilung* [R2] admits a five-year *Zillmerung* reading too, which gives a slightly lower floor at durations 1–4 and the same value from 5 |
| *Bilanztermin* → policy-year end | — | Die Bayerische allocates at 31 December [S9]; on a policy-year grid that falls inside a policy year for every contract not written on 1 January. Gothaer instead allocates at the policy's own *Stammtag* [S7] and VPV at the start of the policy year [S18], so the policy-year convention is one of the observed ones. The effect against a calendar-year allocation is a timing shift of up to one year |
| `zillmer_on = 0` (model point 13) | switch | § 4 DeckRV sets a **ceiling**, not a mandate [R7], but every carrier wording read applies the *Verrechnungsverfahren* at 2,5 % or, pre-2015, 4 % [S7] [S9] [S18]. The un-zillmered point exercises the invariance, not an observed market option |
| Surplus *Wartezeit* = none | — | The wordings give three answers: none [S9], one year [S18], three years [S7] tariff group A and [S3]. The model takes the shortest |
| DeckRV ceilings by generation | Each generation of the list has its own rate (`1994` 4,00 %, `2000` 3,25 %, `2025` 1,00 %); a generation without a rate of its own takes the next older one's, and the Zillmer ceiling is 40 ‰ up to generation 2013, 25 ‰ from 2015 | The decision of 2026-11-26 sets the rates by generation; the ones the history gives by year are not read any more. A year-keyed history would split 1994 and 2000 mid-year, which a generation does not |
| `prem_freq_load` values | 1,000 / 1,020 / 1,030 / 1,050 | The 2 / 3 / 5 % market range is cited [R28]; **no carrier publishes its own scale** |
| Behaviour modules not built | `beta_shock = 0`, `lapse_gap_a = 0`, their specified off values; the unread References removed | No German calibration of either exists |
| The fourteen model points of the tariff | — | No entry age, premium level or sum-insured band was established (gap 21); the anchor is a construction from the term band plus the twelve-year tax minimum |

The quantities that are **not** standardizations are the two DeckRV ceilings [R7]
[REG-R15] [REG-R16], the 2,70 % declared rate itself [R26], and the structural rules — the
surplus base and timing, the § 169 calculation and floor, the *Stornoabzug* biting on the
guaranteed value, the § 165 test, the § 161 substitution, premium cessation on death, and
the *echte* / *unechte* distinction.

## Tests

`tests/test_kapitallebensversicherung_de.py` asserts all twenty-five rows — policy years 1 to
25 — of the notes' worked example to the cent off `result_cf_annual()` and `pols_if` to six
decimals, the twelve months of policy year 1 on the monthly frame beside them, the totals at full
precision, the ten printed rows of the state table, the notes' four independent rebuilds — the
*Bruttobeitrag* from the equivalence, the first anniversary's reserve by Fackler, the year-2
surplus credit and the year-12 surrender payment from its three parts — the closure
identity, the *Einmalbeitrag* and *Überschussverwendung* variants, every `check_*()` and its
residual, and **one test per numbered modeling pitfall**: the declared rate derived and not
added, the surplus base being the reserve, the negative-base guard shown on a 40 ‰ cohort,
three reserves rather than one, the § 4 cap and the § 169 floor asserted separately, the
*Stornoabzug* sparing the *Überschussguthaben*, § 161 substituting rather than forfeiting,
*Beitragsfreistellung* succeeding and failing, a paid-up policy staying in force, the lapse
table's [std] provenance, the premium-cessation rule applied once, the *Risikozuschlag*
reaching only the pricing death leg, one table serving both legs, the two mortality bases
kept apart, the surplus systems' asymmetry, the *Zahlbeitrag* not being guaranteed, `sex`
never reaching the premium, and the *Ablauf* year having no surrender.

The conversion added its own group: that the annual layer is **unchanged** — `pols_if` at every
anniversary, every reserve and every ledger balance equal to the annual-step model's — that the
two decrement rates compound rather than divide, that `result_cf_annual()` reproduces the annual
totals column by column, that a mid-year exit is paid the last anniversary's balances, that the
guaranteed leg of a first-year surrender is nil, that the *Beitragsfreistellung* failure lands in
the anniversary month rather than being spread over twelve, and that an annual payer is charged
in one month of each policy year and a monthly payer in all twelve.

```bash
python -m pytest tests/test_kapitallebensversicherung_de.py -q
```

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-kapitallebensversicherung-r1
[R10]: #delib-kapitallebensversicherung-r10
[R14]: #delib-kapitallebensversicherung-r14
[R15]: #delib-kapitallebensversicherung-r15
[R2]: #delib-kapitallebensversicherung-r2
[R20]: #delib-kapitallebensversicherung-r20
[R22]: #delib-kapitallebensversicherung-r22
[R26]: #delib-kapitallebensversicherung-r26
[R28]: #delib-kapitallebensversicherung-r28
[R29]: #delib-kapitallebensversicherung-r29
[R3]: #delib-kapitallebensversicherung-r3
[R30]: #delib-kapitallebensversicherung-r30
[R4]: #delib-kapitallebensversicherung-r4
[R5]: #delib-kapitallebensversicherung-r5
[R7]: #delib-kapitallebensversicherung-r7
[R8]: #delib-kapitallebensversicherung-r8
[REG-R1]: #delib-reg-r1
[REG-R14]: #delib-reg-r14
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R2]: #delib-reg-r2
[REG-R27]: #delib-reg-r27
[REG-R28]: #delib-reg-r28
[REG-R34]: #delib-reg-r34
[REG-R45]: #delib-reg-r45
[REG-R47]: #delib-reg-r47
[REG-R48]: #delib-reg-r48
[REG-R53]: #delib-reg-r53
[REG-R6]: #delib-reg-r6
[std]: #delib-std
<!-- END generated citation links -->
