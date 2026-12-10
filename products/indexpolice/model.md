# Implementation Notes

**Status:** Draft, 2026-08-29. Built from
[`products/indexpolice/technical-notes.md`](technical-notes.md); the product it implements
is specified in [`product-spec.md`](product-spec.md).

> **This is a mechanics demonstration, not a pricing or reserving result**, and for this
> product the gap between those two things is wider than for any other model in the library.
> The *mechanics* are firm and are cited to the instruments that govern them: the index
> participation is a form of *Überschussverwendung* under § 153 VVG with **no independent
> statutory footing** [R1]; the capital sits in the *Sicherungsvermögen* and the contract is a
> conventional profit-participating one, **not** an *indexgebundene Lebensversicherung* in the
> balance-sheet sense [R15]; the guarantee falls due at *Rentenbeginn* in the *Neue Klassik*
> architecture [S6] [R12]; the option budget is the declared surplus and is bounded by the same
> MindZV minimum that bounds a classic contract's declared rate [R8]; the *Rückkaufswert* is a
> reserve floored by the five-year acquisition-cost spread of § 169 VVG [R2]; and the annual
> *Cap-Festlegung* is a unilateral determination reviewable under § 315 BGB [R22], not an
> adjustment of the contract under § 163 VVG [R4]. **Every number here was chosen as a [std] with
> a stated rationale, and none was fitted to a market observation.** The library was drafted under
> a blocked-egress policy with an exhausted `WebSearch` budget; that policy has since been lifted
> and the citations re-verified against the primary documents, and **32 of this product's 38 source
> entries now read `Retrieved: yes`**. Retrieval produced carrier levels the shipped parameters can
> be judged against but were not built from — Allianz's illustrative Cap of 3,2 % with a 75,00 %
> *Partizipationssatz* [S2] [S5], Stuttgarter's published *Partizipationsquote* of 70 % and
> *sichere Verzinsung* of 2,16 % [S8], Assekurata's 2026 index-segment declared average of 3,07 %
> [R20], and two carriers' cost disclosures [S4] [S11] — and **nothing here has been changed on the
> strength of them**: the standardization table below records, row by row, what each retrieved
> figure does to each value. What retrieval did not supply is a market panel of cap levels [R21] or
> any published entry-age band or minimum premium [S3] [S15]; and the DAV tables (DAV 2008 T, DAV
> 2004 R) are proprietary, are cited by name and are never shipped [REG-R48] [REG-R49]. Replace
> the decrement, charge and index tables with company data before drawing any conclusion from the
> output.

## Run it

```bash
python products/indexpolice/run.py
python products/indexpolice/run.py 8      # the in-force cell that reproduces Examples A and B
python products/indexpolice/run.py 11     # the same contract in the sichere Verzinsung arm
```

Three lines to the same thing:

```python
import modelx as mx
model = mx.read_model("products/indexpolice/Index_DE_S")
model.Projection[1].result_cf()
```

`Projection` takes a `point_id`; `Projection[1]` is the worked-example anchor cell.
`result_cf()` returns a `DataFrame` indexed by the policy **month** `t` with the five-line
cash flow statement and `net_cf` in both orientations; `result_cf_annual()` sums it into
policy years, which is the view the technical notes' worked example is stated on; and
`result_index()` is the **annual state** behind both — the *Indexjahr* and its Cap, the
option budget, the three credits, the account, the *Höchststandsicherung* ledger, the
guaranteed capital and the two amounts an exit is paid. The frames are separate on purpose:
a cash flow statement whose columns do not all sum to its bottom line is one a reader has to
know which columns to skip, and a state table that moves once a year should not be printed
twelve times over.

The model and both its Spaces carry docstrings — `model.doc` describes the product and what
makes it *not* unit-linked, `model.Projection.doc` holds the full mapping between the
technical notes' symbols and the cells names, and `model.Data.doc` says what each input file
is, how each index path was built and which rows a replacement must preserve.

## Two clocks: a monthly frame over an annual *Indexjahr*

`t` is the **policy month index, 0-based and counted from issue**, and
`proj_len() = 12 × proj_len_y()` is the frame's **exclusive** end, with
`proj_len_y() = ret_age − issue_age` the number of policy years. The anchor publishes
**324 rows, `t` = 0 to 323**, twenty-seven policy years; an in-force point opens at
`t_start() = 12 × duration_init`, so model point 8 (`duration_m_init = 96`, `duration_init() = 8`) runs `t = 96 … 323`, 228
rows, and still reports `proj_len_y() = 27`.

**Almost nothing on this product is monthly, and the argument of a cells says so.** Cells
that state an **annual** construction take a 0-based policy year `k`: the premium and all
three of its charges, the *Deckungskapital* and its § 169 Abs. 3 shadow, the whole
*Indexjahr*, the option budget and the safe-arm credit, the ledger, the guaranteed capital,
the death benefit, the surrender value and the maturity benefit. Cells that state a **month**
take `t`: the in force, the two decrements, the claims, the expenses and every `result_cf()`
column. `duration(t) = t // 12` is the bridge, `policy_year(t) = duration(t) + 1` is the
contractual 1-based label, `age(t)` steps on the **anniversary**, and
`is_anniv(t) = (t % 12 == 11)` marks the month the annual machinery acts in. The balances at
*Rentenbeginn* — `av_pp(n)`, `guar_cap_pp(n)`, `credit_cum_pp(n)` — are read at the policy
year `n = proj_len_y()`, one past the last, and the maturity benefit `mat_pp(n − 1)` is the
flow of the frame's last **month**.

**What the finer grid buys, and it is the *Indexjahr* itself.** Its twelve monthly returns
were always the mechanic, but they lived inside a single cells and were invisible from the
frame. `index_year_month(t)`, `index_return_mth(t)` and `index_return_capped_mth(t)` put them on
the frame, one row each, so *capped above and not floored below* can be read month by month
rather than inferred from a year's sum — and the run script prints them. What the grid
cannot change is the **settlement**: `index_credit_pp(k)` is struck at the end of the
*Indexjahr* and nowhere inside it, because that is the contract. Where the *Indexjahr* begins
in another calendar month than the policy year (`index_month`, `index_year_offset_m()`), the
account splits each policy year at its index date, `index_date_mth(k)`: the charge and the
guaranteed interest pro rata before and from it, the base struck on the balance there,
`av_pp_at(k, "AT_INDEX")`, and the credit in the month before the next index date,
`index_credit_mth(k)` (`technical-notes.md`, "The Indexjahr and the year begun").

It also **dates the forfeiture**. A surrender in month 7 of an *Indexjahr* loses that year's
credit, and the incentive the product carries — to surrender just after a year closes rather
than just before — is now a feature of the projection rather than only of the prose. The
grid still does not pro-rate the payoff: no carrier convention for that was established, so
the forfeiture stays an all-or-nothing **[std]** and the monthly grid says exactly when it
bites.

The decrement rates take `t` and return the **year's annual** rate — the vectors the notes
tabulate — while `mort_rate_mth(t)` and `lapse_rate_mth(t)` are what the recursion applies,
each `1 − (1 − r)^(1/12)`, so twelve of each compound back to the year. That leaves the whole
annual layer **bit-identical** to the annual-step model this replaced, on all thirteen model
points: the account, every *Indexgutschrift*, the ledger, the guaranteed capital, the
surrender value and premium income are unchanged, and `result_index()` is row for row the
table it was.

**What moved.** Two columns, and a third thing that did not:

| | Annual grid | Monthly grid | Why |
|---|---|---|---|
| `claims_death` / `claims_lapse` | 3 496,07 € / 12 527,43 € | **3 463,12 € / 12 555,47 €** | Deaths and surrenders compete month by month rather than once a year. The total exits at every anniversary are unchanged; the split is not |
| `expenses` | 2 425,59 € | **2 413,96 €** | A policy leaving mid-year bears administration for the months it was there |
| `premiums` | 42 587,06 € | **unchanged** | The *Beitrag* is payable in advance for the *Versicherungsperiode*, which § 12 Abs. 1 VVG makes the year; `prem_due(t)` is true in the first month of each policy year of the premium term in which some of the premium flows, and nowhere else |
| `claims_maturity` | 31 584,64 € | **31 900,46 €** | The participation in the valuation reserves at *Rentenbeginn* (`bwr_rate` = 1 % of the account, 315,85 € on the anchor, `bwr_ret_pp()`) is added to the maturity; the annual column is the figure before that rule |

**Time-like inputs.** No CSV value changed. `lapse_table.csv` is keyed on the 0-based policy
year and is read through `duration(t)`; `index_return_table.csv` keeps one row per policy
year and twelve return columns `m01 … m12`, which `index_year_month(t)` now selects directly;
`election_table.csv` and `surplus_rate_table.csv` are keyed on the same 0-based policy year;
the death rate of the table factory is read at the attained age, `age(t)`. On the model point
table, `duration_m_init` is an elapsed count of policy **months**; its completed years,
`duration_init() = duration_m_init // 12`, are `k_start()`, with `t_start()` twelve times that.

## The capital is in the *Sicherungsvermögen*, not an *Anlagestock*

This is the one thing a reader arriving from `FRV_DE_S`, `CashValue_SE` or `FIA_US_S` will get
wrong, and it is a fact about the product rather than a modelling choice. There is **no unit
account, no unit price and no fund value anywhere in this model**. The policyholder holds a
claim on the insurer measured in euros; `av_pp(k)` is a *Deckungskapital* that rolls forward by
a recursion; and `cv_pp(k)` is that reserve, floored by § 169 Abs. 3 VVG and less the
*Stornoabzug* — not a *Zeitwert* of units [R2] [R15]. Three consequences follow, and a
unit-linked reading gets each of them wrong:

- **The account cannot fall because of the index.** A bad *Indexjahr* credits zero; it never
  takes anything away. `av_pp_at(k, "AFT_CREDIT") ≥ av_pp_at(k, "AFT_GUAR")` in every policy year on
  every model point, the two differing by two non-negative credits.
- **There is no unit-pricing timing.** Values are struck once a year at the *Indexjahr*
  boundary, and they still are on a monthly grid: `av_pp(k)` and every credit take a policy
  year, and the months carry the population and the claims rather than a second valuation.
  `FRV_DE_S` is monthly for the opposite reason — a unit account genuinely *is* priced
  monthly, and its charge cliff falls at month 61.
- **The policyholder's downside is the opportunity cost of one year's surplus** and nothing
  more — the antidote to both usual misreadings, that the product can lose capital and that it
  is a cheap way to be long equities.

What the model deliberately does not carry: no *Anlagestock*, no unit fund, no bid-offer
spread, no *Zeitwert*, no market value reduction, no asset share.

## The payoff is a sum of capped monthly returns, floored once at the year

The contractual formula, implemented literally against an external table of monthly index
returns rather than approximated by an assumed credit rate:

```
x(t, m) = min( r(t, m), C(t) )          no floor on the month
S(t)    = sum over m = 1..12 of x(t, m) summed, not compounded
rho(t)  = max( S(t), 0 )                the floor is on the year
X(t)    = rho(t) . w(t) . G(t)          struck on the opening balance
```

Each of those four lines is a place an implementation goes wrong while still printing a
plausible number, and each is a numbered pitfall with its own test. The shipped equity path
`eqidx_vol17` carries the research file's two constructed *Indexjahre* at `k = 8` and
`k = 9` — policy years 9 and 10 — for exactly that reason, so the model **reproduces** them
rather than restating them:

| | `k = 8` (Example A) | `k = 9` (Example B) |
|---|---|---|
| raw monthly sum | +13.10 % | +7.00 % |
| `index_sum` (capped, summed) | **+8.90 %** | **−2.60 %** |
| `index_return_year` (compounded raw) | +13.4548 % | **+6.4402 %** |
| `index_credit_rate` | 8.90 % | **0.00 %** |

**Example B is the product's whole reputation in one row.** The index rose 6,4402 % over
the year and the credit was nothing. An implementation that floors each *month* at zero
gets `S = +12,60 %` here; one that compounds the capped returns gets 8,9599 % at `k = 8`
instead of 8,90 %; one that applies the floor to the compounded raw return credits 6,44 %;
one that applies the *Partizipationsquote* to it credits 3,86 %. All four are wrong and all
four look entirely plausible in a printout.

The *Partizipationsquote* design is not a variant of the Cap design but a different payoff that
fails differently, and both ship: `payoff_form = "quote"` computes `max(q(t) . Y(t), 0)` on the
compounded year return. Model points 1 and 2 run the two against the **identical** twelve
monthly returns in every year, so the difference is visible rather than argued — at `k = 9` the
Cap design credits nothing and the *Quote* design credits 3,8641 % of `G`, and at `k = 8` the
ranking reverses. `check_index_credit()` guards the arithmetic from the outside:
`0 ≤ rho(t) ≤ 12 . C(t)` in the Cap form, `0 ≤ rho(t) ≤ q(t) . max(Y(t), 0)` in the *Quote* form.

**The `cap_quote` form (`payoff_form = "cap_quote"`).** A Cap and a *Partizipationsquote* together: the
monthly returns are capped above and summed as in the Cap design, and the contract credits the
participation rate of that sum alone, never below zero:

```
rho(t) = max( q(t) . S(t), 0 )          the rate; S as above, from index_sum_of
bound  = max( q(t) . 12 . C(t), 0 )     index_credit_upper_of, the Cap sum of the year
```

`C` and `q` are the columns `cap` and `quote` of the index's row in `index_param_table.csv`; the form adds
no parameter and no item. `check_index_credit()` holds `rho` to the bound, which is the arithmetic guard
on the form, in the *Indexjahr* begun at the valuation date and off the policy year as the Cap design.

**The `quote_mth_pos` form (`payoff_form = "quote_mth_pos"`).** A *Partizipationsquote* on the positive monthly
returns: each month of the *Indexjahr* with a positive return counts with the participation rate, each month
with a negative return in full, and the sum of the twelve is the *Indexrendite*, never below zero:

```
S+(t) = sum over the months m of index_months_open of ( q . r(m) if r(m) > 0, else r(m) )
rho   = max( S+, 0 )                     the rate, index_sum_pos_of, then index_credit_rate_of
bound = q . sum of max(r(m), 0)           index_credit_upper_of; in the Indexjahr begun at the valuation date
                                          max(index_ytd_return_init(), 0) is added unweighted
```

The return so far of the year begun, `index_ytd_return_init()`, enters `S+` as it stands, being already in this
measure. `q` is the column `quote` of the index's row in `index_param_table.csv`; the form adds no parameter and
no item. The rate and the bound are both converted by `fx_adjusted`, and `check_index_credit()` holds `rho` to the
bound.

**The `quote_min_return` form (`payoff_form = "quote_min_return"`).** A *Partizipationsquote* with a minimum return:
in every *Indexjahr* the contract credits the larger of a fixed minimum return and a reduced participation rate on the
compounded year return:

```
rho(t) = max( f . q(t) . Y(t), r_min )     the rate; index_credit_rate_of
bound  = max( f . q(t) . max(Y(t), 0), r_min )   index_credit_upper_of
```

`r_min` = 0,5 % is the row `quote_min_return_rate` and `f` = 0,5 the row `quote_min_return_factor` of
`param_tariff_type.csv`, both a *Setzung* of the owner (decision of 2026-12-08); `q` is the column `quote` of the
index's row in `index_param_table.csv`, so the contract credits half the index's quote. Both are converted by
`fx_adjusted`, as the other forms are; on a point with `fx_factor_on` = 1 the minimum return is converted too, which at
`fx_factor_ann` = 0,98 leaves 0. The two parameters are read in this form alone.

**The currency factor on the index return (`fx_factor_on`, `fx_factor_ann`).** Where the index is quoted in a
foreign currency, the *Indexrendite* of the year is converted into euro after its floor:

```
rho(k) = max( (1 + rho_index(k)) . fx_factor_ann − 1, 0 )    where fx_factor_on = 1, else rho_index(k)
```

`rho_index(k)` is the rate above, before the factor. `fx_factor_ann` = 0.98, a *Setzung* of the owner
(decision of 2026-12-08): the foreign currency loses 2 % a year against the euro, for every year and every index.
The switch is the model point's `fx_factor_on`, 0 on every point but the schema point 23. The bound of
`check_index_credit()` is converted by the same function, so the check holds the converted rate to the converted
bound. The option budget and the safe-arm credit are not converted, so `index_budget_ratio()` is lower on such a
point than it would be without the factor. With `fx_factor_on` = 0 the rate is the one above and nothing changes.

## One budget, two arms, and the *Wahlrecht* between them

The declared *Überschussanteilsatz* `b(t)` **is** the option budget. For a contract in the
index arm the same amount a classic contract would receive as interest is **spent** on the
option package instead of credited [R1] [R8]. It is therefore allocated exactly once, and
`check_surplus_alloc()` is the line that says so:

```
opt_budget_pp(k) + surplus_credit_pp(k) = surplus_rate(k) . index_base_pp(k)
```

An implementation that credits the declared rate *and* runs the index participation has spent
one budget twice; the result looks entirely plausible until this residual is taken, and the
residual is exactly the surplus that was double-counted. The same rule is why `guar_int_pp(k)`
credits the *Rechnungszins* and nothing more: in the index arm the contract credits the
guarantee and the index payoff, never the declared rate as well.

`elect_index(k)` — the notes' `w(t)` — is the *Wahlrecht*, a fraction in [0, 1] rather than a
flag, because some tariffs permit a partial election and all-or-nothing is then the special
case. It is a **behavioural** assumption and not a contractual one, and its path is read from
an external table: `always_index` (the base run), `always_safe`, `half_half`, `switch_at_15`.
The base run's `w = 1` is a **modelling choice made so that the model demonstrates the index
mechanic**, not a claim about behaviour: a base run in the safe arm would reduce this model to
`RV_DE_S`, and model point 11 is exactly that comparison. The model deliberately carries no
optimal-election rule, no inertia model, no distribution over paths and no within-year
switching: none is established for this product family, and a switching rule would put an
unevidenced behavioural assumption at the centre of the result.

## The lock-in ratchets the ledger, not the balance

*Höchststandsicherung*: a credit, once made, is permanently part of the guaranteed capital,
enters the base of every later *Indexjahr* and can never be lost. What the model ratchets is
`credit_cum_pp(k)` — the ledger of every credit, index and safe-arm alike — and hence
`guar_cap_pp(k) = guar_floor_pp(k) + credit_cum_pp(k)`.

**It is not the account balance that ratchets, and asserting that it does is a numbered
pitfall.** With the reserve charge `γ` at or above the guaranteed rate `i_g` the balance
*falls* in a year that credits nothing: model point 13 is a 0,25 % *Rechnungszins* cohort
whose premiums stop after policy year 12 (`k = 11`), and its `av_pp(k)` declines at every
`k` from 13 to 21 while `guar_cap_pp(k)` is still monotone. `check_lock_in()` is therefore written on
`guar_cap_pp` and on the sign of the two credits, and says nothing about `av_pp`. Written on
the balance instead it would fail a correct implementation and pass a wrong one — one that
let a bad *Indexjahr* claw back a credit.

## The guarantee falls due at *Rentenbeginn*, and at no earlier date

That is what *Neue Klassik* means [S6], and it is the reason the insurer can hold a riskier
asset mix behind the guarantee and generate the surplus that becomes the option budget. In
the model:

- `guar_cap_pp(k)` enters **one** benefit, `mat_pp(n − 1) = max(av_pp(n) + bwr_ret_pp(), guar_cap_pp(n))`
  (with the terminal bonus entitlement added beside `bwr_ret_pp()` where it is set), and no other. A death
  benefit and a surrender value are struck on the account; where `term_bonus_pp_init` is set, each adds the
  pro-rata share of the terminal bonus entitlement of the policy years elapsed, `term_bonus_exit_pp(k)`, and
  no *Stornoabzug* is taken from it. Where a bonus annuity is allotted (`bonus_annuity_pp_init` above 0), each
  adds the bonus capital `bonus_capital_exit_pp(k)` in full, without a *Stornoabzug*, as the policy's own
  reserve; it is not in the account, the guarantee or the reserve.
- Where the contract agrees that the guarantee holds before maturity (`guarantee_scope` `surrender`, or `call_phase` in the call phase), the surrender value is floored at the guaranteed capital: `cv_pp(k) = max(out(k), guar_surr_floor_pp(k))` where that floor is above 0, with `guar_surr_floor_pp(k) = guar_cap_pp(k)` on `surrender` and in every year that opens in the call phase, else 0.0. The *Stornoabzug* is taken before the floor and does not reduce it. On the neutral `maturity` the floor is 0.0 and nothing changes. The reserve `res_surr_pp(t)` is not yet floored the same way: an open point (`technical-notes.md`, "The guarantee before maturity on a surrender").
- The participation in the valuation reserves is a **tariff rule** at *Rentenbeginn*: `bwr_ret_pp()` is the
  larger of `bwr_rate` (1 %, `param_tariff_type.csv`) times `av_pp(n)` and the base amount `sockel_pp_init`
  where that is above 0. It is allotted to every contract that reaches *Rentenbeginn*, with no model point
  trigger, and it enters the maturity only; no cash flow before *Rentenbeginn* moves.
- `av_pp(k) < guar_cap_pp(k)` at intermediate `k` is permitted and ordinary — on the anchor
  it holds at `k = 1 … 6`, while the *Zillmer* charge is still being recovered.
- The base of the floor is the gross premiums, `prem_gross_cum_pp(k)`, on the neutral `guarantee_base` `gross`. On `savings` it is the savings parts of the premiums, `prem_sav_cum_pp(k)`: the premiums credited to the account after the acquisition and administration charges, and before the valuation date the premiums paid so far (`prem_cum_pp_init`). `guar_floor_pp(k)` reads the choice alone, and every cell that reads the floor moves with it (`technical-notes.md`, "The Beitragsgarantie on the savings parts").
- The floor **binds nowhere on the anchor**: at `k = 27` the account stands at 73 511,39 €
  against a guaranteed capital of 63 171,44 €. Model point 9 exists so that it does bind — a
  100 % *Beitragsgarantie* against `zero_path` — because a model with no floor and one with a
  floor that never binds look identical on twelve of the thirteen points of the tariff.

## Two exits at the same instant take different amounts

This is the product's own rule and a model that pays them alike has lost it. The credit
lands **after** the decrements and goes to the survivors, so:

| Exit | Struck on | Includes the year's *Indexjahr*? |
|---|---|---|
| death | `av_pp_at(k, "AFT_GUAR")`, floored at `death_min_rate . BS` | no |
| surrender | `max(av_pp_at(k, "AFT_GUAR"), min_surr_pp(k))` less the *Stornoabzug* | no |
| maturity | `av_pp(n)`, floored at `guar_cap_pp(n)` | **yes** |

A mid-year exit forfeits the running *Indexjahr*, and that is the rule in both retrieved AVB
rather than a standardization: the participation is credited only "zu Beginn des folgenden
→Indexjahres" ([S2] Ziffer 3.3, [S7] § 3 Ziffer 5), no unspent budget is refunded, and on
surrender Allianz adds only a pro-rata *Schlussüberschussanteil* and *Sockelbetrag* [S2]
Ziffer 9.2 Absatz 4 [R2]. The annual grid also silently gave every exit the *favourable*
date — the product rewards surrendering just after an *Indexjahr* ends — and the monthly
grid removes that: an exit now falls in the month it happens, so the eleven unfavourable
months are as real in the projection as the twelfth. What the model still does not carry is
a behavioural response to that incentive, which remains a stated model risk. `av_released(k)` is the account the exits carry **out of the
fund**, deliberately not what they are *paid*: the death floor pays more than the account
releases, the *Stornoabzug* pays less, the *Beitragsgarantie* pays more. Those three differences
are insurer money and belong in `net_cf`, not in the roll-forward — which is what makes
`check_av_roll_fwd()` an exact identity rather than an approximate one.

## Charges are not expenses

A **charge** is a deduction from the policyholder's *Deckungskapital* (`prem_charge_acq_pp`,
`prem_charge_adm_pp`, `av_charge_pp`); an **expense** is the insurer's own cash outgo and is
the only one of the two that reaches `net_cf` (`exp_acq_pp`, `exp_maint_pp`). They are of the
same order here by construction, so the *Kostenüberschuss* is small. The maintenance expense
`exp_maint_pp` is a cost of the contract and not of the slice: it is multiplied by `stamm_factor()`,
which is 1.0 on the *Stammscheibe* (`is_stamm_slice()`) and 0.0 on every other slice, so it falls once
per contract, while the acquisition expense and the charges stay per slice. The model does **not**
close the MindZV loop — it does not compute a cost result, return half of it to the
policyholder and raise the declared rate [R8] — so changing an expense assumption changes
`net_cf` without changing what the policyholder receives. That is a stated limitation and the
one place where the model's economics are knowingly incomplete.

On the sales channel `makler` (`sales_channel()`, outside a *Nettotarif*, `is_net_tariff()`), the
tariff adds an *Amortisationszuschlag* of 15 ‰ of the *Beitragssumme* to its acquisition charge, outside
the *Höchstzillmersatz* cap and in the same years, and the insurer's acquisition expense rises by the
same 15 ‰ at inception. Both rates are rows of `param_tariff_type.csv`. Neither figure comes from a
carrier document; the rule is the task's and is **[std]**.

On the sales channel `direkt` (`sales_channel()`, outside a *Nettotarif*), the tariff takes **no**
acquisition charge: `charge_acq_base_bsum()` is 0 in the account and in the shadow account. The
premium-based *Verwaltungskosten* rate `β` rises by `acq_run_prem_direkt` (2,5 percentage points, 3 % to
5,5 %) over the premium-paying term, read by `charge_admin_prem_rate()`, and the insurer's actual
acquisition expense is 5 ‰ of the *Beitragssumme* at inception (`expense_acq_direkt_bsum_once`). These
are the task's **[std]** levels, rows of `param_tariff_type.csv`. The standard channel, and every shipped
point, are unchanged.

On a **net tariff** (`net_tariff` = 1, `is_net_tariff()`), the tariff takes **no** acquisition charge in
any generation and on any sales channel: `charge_acq_base_bsum()` is 0, in the account and in the shadow
account, and the makler surcharge is off as well. The insurer's actual acquisition expense is 5 ‰ of the
*Beitragssumme* at inception (`expense_acq_net_bsum_once`), in place of the generation's expense. The
*Verwaltungskosten*, the reserve charge and the *Stornoabzug* are unchanged. The rate is a row of
`param_tariff_type.csv`, a **[std]** level set by the task. On `net_tariff` = 0, every shipped point, nothing
changes.

In a policy year in which the contract is premium-free, `is_prem_paid_up(12 k)`, the reserve charge is
`charge_admin_pup_av_ann`, 0,35 % a year instead of `charge_admin_av_ann`, 0,25 %, on the same base, in the
account (`av_charge_pp(k)`) and in the shadow account (`av_min_pp_at(k, "AFT_CHARGE")`) alike; both read the
rate through `charge_admin_av_rate(k)`. The state is the core's question of the month, not a column. On a
paying point (`prem_status` = `paying`, `pup_m` = 0) the rate is 0,25 % throughout and nothing changes; no
check cell is changed.

A contract in arrears (`prem_status` = `arrears`) turns premium-free two months after the valuation date. The
core's hook `arrears_paid_up_m()` is overridden to read the item `arrears_m_to_paid_up` (2) of
`param_tariff_type.csv`, so `prem_status_mth(t)` turns `paid_up` from `duration_m_init() + 2` on, and
`is_prem_paid_up(12 k)` holds from the first anniversary at least two months after the valuation date. From
then the reserve charge is `charge_admin_pup_av_ann`, 0,35 %. No premium flows in the arrears, and the arrears
stock and its instalments stay the core's hooks, which this rule does not override. On every other state the
hook is not read and nothing changes.

An agreed change of the payment frequency (`change_m` above 0 with `prem_freq_next` not `-`) is the core's hook
`prem_freq_changes()`, overridden to return the pair of the change. From the policy month `change_m` on, the
premium of a policy year carries the *Ratenzahlungszuschlag* of the new frequency, read by `prem_freq_load_mth(12 k)`
at the first month of the year: the first policy year whose first month `12 k + 1` lies at or after `change_m`.
The premium stays payable once a year, in advance. No fee falls due, and the *Beitragssumme* and the
*Beitragsgarantie* (`prem_gross_cum_pp`) stay on the premium before the loading; the account and the charges follow
the paid premium. Where `change_m` is 0 or `prem_freq_next` is `-`, the loading is `prem_freq_load()` as before, and a
single premium takes none. The rule is the task's **[std]** reading; no check cell is changed.

An agreed premium adjustment (`prem_adj_m` above 0 with `prem_adj_factor` not 1) is the core's hook
`prem_gross_level_pp_changes()`, overridden to return the pair of the adjustment: from the policy month `prem_adj_m`
on, the annual premium is the agreed factor times the premium at conclusion. The product reads it through
`prem_gross_level_pp_mth(12 k)` at the first month of the policy year, so the first policy year whose first month
`12 k + 1` lies at or after `prem_adj_m` carries the adjusted premium. The paid premium, the charges that follow it,
the account and the *Beitragsgarantie* (`prem_gross_cum_pp`) follow the adjusted premium; the *Beitragssumme* and the
acquisition charge and expense stay on the premium at conclusion. Where `prem_adj_m` is 0 nothing changes, and a
single premium takes none. No check cell is changed.

The premium arrears the point states at the valuation date, `arrears_pp_init`, reduce the opening account once,
whatever its premium state, and the manual correction `manual_adj_pp_init`, a booked Berichtigung of the Bestandsführung,
adds to it: `av_open_pp()` = `max(0, av_pp_init − arrears_pp_init + manual_adj_pp_init)` is the balance the account opens
at (`av_pp(k_start())`, and `av_min_pp(k_start())` where `av_min_pp_init` is not above 0). Reserve, death benefit
and maturity benefit follow it; the guaranteed capital and the minimum death benefit do not. Where the columns are 0.0
nothing changes; point 19, with 100 EUR of arrears and a correction, changes by design.

`av_min_pp(k)` is a **shadow** account carrying the same recursion with the acquisition
charge on the statutory five-year spread of § 169 Abs. 3 VVG, and it exists only to produce
`min_surr_pp(k)`. It is not the reserve, it is not published in the cash flow statement, and
it never touches a death or a maturity benefit. With `acq_spread_years = 5` the two accounts
coincide exactly and the floor is a no-op — which is the point, delib's charge profile
already sitting at the statutory floor. The DeckRV *Höchstzillmersatz* and the § 169 VVG
spread are two different rules with two different functions — what may be **reserved**
against what must be **paid** — and conflating them is a numbered pitfall [R2] [R7].

## An agreed extension of the deferment

An agreed extension (`extend_m` above 0 with `extend_term_m` above 0) moves *Rentenbeginn* later by `extend_term_m`
months, provided it acts (set, and not past) and its month `extend_m` lies before the agreed start. The product's
hook `payout_start_mth()` adds the core's `deferment_extension_m()` to the months `12 · (ret_age − issue_age)`, so
the core's `ret_start_mth()` and `payout_t()` place the start at the extended month, and the account, the *Indexjahren*
and the charges run that much longer. The premium stops after `prem_term_y()` years as agreed, the rest of the
extension is premium-free, and the guaranteed capital falls due at the new start, where the annuity is struck at the
*Rentenfaktor* of the later age. The *Beitragssumme* still counts the years to the agreed `ret_age`. A start that lies
inside a policy year raises `ValueError` from `payout_t()`, and one beyond `ret_age_latest` raises it from the core's
`ret_start_mth()`. Where `extend_term_m` or `extend_m` is 0, or the extension is past or not before the agreed start,
nothing changes and no error is raised. Model point 20 carries both columns, but its `extend_m` lies after its agreed
*Rentenbeginn*, so its start does not move. No check cell is changed.

## An agreed Zuzahlung

An agreed *Zuzahlung* (`topup_m` above 0 with `topup_amount` above 0.0) is one payment of `topup_amount` per policy into the
*Deckungskapital*, at the start of the policy year `topup_year()` = `(event_t(topup_m) + 11) // 12`: the year that begins in the
event's month, or else the next one. The product overrides the core's `account_move_columns()` with two entries that split the
payment against the guarantee, `topup_guar` (`guar_level()` times the amount, moving the guaranteed capital from the following
year) and `topup_rest` (the rest, not moving it), both paid into `premiums`, and a third, `topup_cost`, the acquisition charge of
2,5 % (`charge_acq_sp_once`) taken from the account, paid to no column and 0 on a *Nettotarif*. The payment enters the index base
from the year after it, not in its own *Indexjahr*, and a payment at or after *Rentenbeginn* has no effect. The rule is defined in
`technical-notes.md`, section "The agreed Zuzahlung". Where `topup_m` is 0 or `topup_amount` is 0.0 nothing changes and no error
is raised; `topup_effect` is not read and no amount limit is tested. Model point 20 carries a payment, so its result changes by
design. No check cell is changed.

## An agreed Teilentnahme

An agreed partial withdrawal (`wd_m` above 0 with `wd_amount` above 0.0) takes `wd_amount` per policy out of the *Deckungskapital*
before *Rentenbeginn*, at the end of the policy year `wd_year()` = `(event_t(wd_m) - account_move_origin_mth()) // 12` that holds its
month, after the year's interest. The product overrides the core's `account_move_columns()` with one entry, `withdrawal`, a negative
amount `wd_pp(k)` paid into `claims_partial` and moving the guaranteed capital by its whole amount from the following year. The amount
is limited to the balance the year holds before its end movements, and no acquisition charge, fee or other deduction is taken on it.
A withdrawal at or after *Rentenbeginn* has no effect. The rule is defined in `technical-notes.md`, section "The agreed Teilentnahme".
Where `wd_m` is 0 or `wd_amount` is 0.0 nothing changes and no error is raised. Model point 20 carries a withdrawal (`wd_m` = 85,
`wd_amount` = 2 000,00 €), so its result changes by design. No check cell is changed.

## An agreed Übertragung

An agreed transfer in from another provider (`transfer_in_m` above 0 with `transfer_in_amount` above 0.0) is one payment of `transfer_in_amount` per policy into the *Deckungskapital*, at the start of the policy year `transfer_in_year()` = `(event_t(transfer_in_m) - account_move_origin_mth() + 11) // 12`: the year that begins in the event's month, or else the next one. The product overrides the core's `account_move_columns()` with two entries that split the amount against the guarantee, `transfer_in_guar` (`guar_level()` times the amount, moving the guaranteed capital from the following year) and `transfer_in_rest` (the rest, not moving it), both paid into the column `transfer_in`. No charge is taken on the transfer. The amount takes part in the index base from the year after it, not in its own *Indexjahr*, and a transfer at or after *Rentenbeginn* has no effect. The rule is defined in `technical-notes.md`, section "The agreed Übertragung". Where `transfer_in_m` is 0 or `transfer_in_amount` is 0.0 nothing changes and no error is raised. Model point 20 carries a transfer in, so its result changes by design. No check cell is changed.

## An agreed Übertragung out

An agreed transfer out to another provider (`transfer_out_m` above 0 with `transfer_allowed` = 1) takes the whole contract out of the portfolio in the policy month `transfer_out_m`, at the end of that month and after its deaths and surrenders. The product overrides the core's `exit_other_columns()` with one entry, `transfer_out`: a rate `transfer_out_rate(t)` of 1.0 in that month and before *Rentenbeginn*, and a payment `transfer_out_pp(t)`, the *Deckungskapital* of the policy year at `AFT_GUAR`, before the year's *Indexjahr* credits, paid into the column `transfer_out` as outgo. No *Stornoabzug* and no expense per claim falls on it, the guaranteed capital is not paid, and the running *Indexjahr* is forfeited, as for a surrender. The rule is defined in `technical-notes.md`, section "The agreed Übertragung out". Where `transfer_allowed` is 0, `transfer_out_m` is 0 or the event lies before the valuation date nothing changes and no error is raised. A transfer at or after *Rentenbeginn* has no effect. Points that carry a transfer out change by design. No check cell is changed.

## An agreed Wiederinkraftsetzung

An agreed reinstatement (`reinstate_m` above 0) ends a premium-free period: from the policy month `reinstate_m`, counted from 1, the contract pays its agreed premium again, provided it is premium-free before that month (at the valuation date *beitragsfrei*, from an agreed *Beitragsfreistellung* by `pup_m`, or from the arrears after `arrears_paid_up_m()` months). The product overrides the core's hook `reinstate_start_mth()` with `reinstate_m() - 1` where the event acts (set and not past), else -1; the core's `prem_status_mth` then turns the state `paid_up` back into `paying` from that month on. The premium flows again from the first policy year whose first month lies at or after `reinstate_m`; a year that contains the month without starting on it pays the share of its instalments from that month on, while its reserve charge still reads the paid-up state of its first month (a part-year, as the owner decided). Nothing is paid for the premium-free period, and the guaranteed capital and the account grow again only with the premiums paid. The periods and the earlier reinstatements are not checked. The rule is defined in `technical-notes.md`, section "The agreed Wiederinkraftsetzung". Where `reinstate_m` is 0, or the event is past or lies before the premium-free state, nothing changes and no error is raised. A point that carries a reinstatement changes by design. No check cell is changed.

## Inputs are external files

The eight input CSVs, the tariff-type file `param_tariff_type.csv` among them (the house-wide, technical and statutory items, the DeckRV § 4 cap `zillmer_cap_bsum` among them, are in the core file `core/Core/Data/param_core.csv`; `uv run python tools/params.py indexpolice` lists every item the tariff reads with its value, layer, basis and provenance), live **in this directory**, beside `run.py`, with the three files of the schema of the model points, `schema_columns.csv`, `schema_values.csv` and `schema_neutral.csv`, the first two read by the core by their fixed names, the third read by no cell (`docs/core.md`, "The schema of the model points") — not inside the model
folder. `Index_DE_S/` holds nothing but formulas:

```
products/indexpolice/
  model_point_table.csv        <- inputs live here
  index_return_table.csv
  index_param_table.csv
  surplus_rate_table.csv
  election_table.csv
  lapse_table.csv
  prem_freq_table.csv
  param_tariff_type.csv
  run.py
  model.md
  product-spec.md              <- the documents this model implements
  technical-notes.md
  sources.md
  Index_DE_S/                  <- formulas only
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

`Projection` is parameterized by `point_id`, so every `Projection[N]` is a separate ItemSpace
with its own cells cache. Readers placed there would re-read every file for every policy. They
live instead in an unparameterized **`Data`** Space, which `Projection` references as `data` —
so each file is read once per model no matter how many policies are projected, and the
conventions suite counts the reads and asserts the file set. `Data.input_dir()` resolves the
location from `_model.path.parent` when the model is read, so it works wherever the repository
is checked out.

| Reference | Cells | File |
|---|---|---|
| `model_point_file` | `model_point_table()` | `model_point_table.csv` |
| `index_return_file` | `index_return_table()` | `index_return_table.csv` |
| `index_param_file` | `index_param_table()` | `index_param_table.csv` |
| `surplus_rate_file` | `surplus_rate_table()` | `surplus_rate_table.csv` |
| `election_file` | `election_table()` | `election_table.csv` |
| `lapse_file` | `lapse_table()` | `lapse_table.csv` |
| `prem_freq_file` | `prem_freq_table()` | `prem_freq_table.csv` |
| `param_file` | `param()` | `param_tariff_type.csv` |

**The trade-off:** the model is not portable on its own. Copy `Index_DE_S/` without the CSVs
and it will read fine, then fail on first evaluation. What you gain is that a diff of the
model shows logic changes only, and an input can be swapped in place — point
`Data.index_return_file` at another same-schema file and the whole *Indexjahr* mechanic
follows, with no formula change. That is the honest way to represent a fact established
qualitatively and not quantitatively, and it is how the volatility sensitivity of the
technical notes is run.

**Every file but `model_point_table.csv` carries a populated `provenance` column** — delib's
second ruling, machine-checked. A model point is a *configuration* rather than an
assumption, and that exemption is the library's only one.

**The key columns are the model's own 0-based policy year `k`.** Five files are keyed on it —
`index_return_table.csv` and `index_param_table.csv` on `(index_id, t)`,
`election_table.csv` on `(elect_id, t)`, `surplus_rate_table.csv` and `lapse_table.csv` on
the policy year alone — and every one of them runs `k = 0 … 39`, read by the projection
through `duration(t)` with no offset, so the twelve months of a policy year all read the same
row. Their contractual reading is `policy year = k + 1`: the lapse table's
*Einkommensteuergesetz* step at policy year 12 is the row `k = 11`, the `switch_at_15`
election path holds `w = 1` through `k = 14`, and the two constructed *Indexjahre* of
`eqidx_vol17` are the rows `k = 8` (Example A) and `k = 9` (Example B).
`prem_freq_table.csv` is keyed on `prem_freq`, no time axis, and the death rates are no file
of this folder: the table factory gives them by sex and attained age. In `model_point_table.csv` nothing shifts: `duration_m_init` is an elapsed count
of completed policy months and is 0-based by nature — its completed years times twelve *are* `t_start()` — while
`prem_term_m` is a term length in months, read as its whole years `prem_term_y()`, `issue_age` and `ret_age` are ages, and none of them
is a point on the frame's axis.

| File | Contents | Provenance |
|---|---|---|
| `model_point_table.csv` | Twenty-three model points, the thirteen of the tariff and behind them the ten schema points of the schema build, each computed as the point it descends from (`technical-notes.md`). **Point 1 is the worked-example anchor cell** (M40 → 67, 2 400,00 € a year for 27 years, Cap design, `eqidx_vol17`, `always_index`, 90 % *Beitragsgarantie* at `i_g = 1,00 %`). Points 2–13 exercise the *Quote* design, the house index, all four payment frequencies, a single premium, two in-force cells, the flat path where the guarantee binds, all four election paths, both *Kapitalwahlrecht* elections, both *Stornoabzug* settings and four *Rechnungszins* cohorts | anchor cell **[std]**, the technical notes' worked example |
| `index_return_table.csv` | Twelve monthly returns per `(index_id, k)`, 40 policy years (`k = 0 … 39`), three paths. The monthly grid reads a single cell of it per row, through `index_year_month(t)` | **[std]**. `eqidx_vol17` from `default_rng(20260829).normal(0.0060, 0.0500, size=(40, 12))` rounded to 4 dp, **with `k = 8` and `k = 9` overwritten by the research file's Examples A and B**; `houseidx_vol5` from `default_rng(20260830).normal(0.0025, 0.0144, …)`; `zero_path` all zeros. The anchors a substitute must preserve are the two example rows: `k = 8` must sum, capped at 3 %, to **+8,90 %** and `k = 9` to **−2,60 %** on a compounded raw return of **+6,4402 %** |
| `index_param_table.csv` | `cap` and `quote` by `(index_id, t)` | **[std]**, 3,00 % monthly and 60 % on the equity path, 6,00 % and 100 % on the house path; 3,00 % is the midpoint of an argued 1,5–5,0 % band. **Two carrier figures are now on record and neither is a market panel** [R21]: Allianz's worked illustration runs at a Cap of **3,2 %** with a *Partizipationssatz* of 75,00 % [S2] [S5], and Stuttgarter **publishes** a *Partizipationsquote* of **70 %** on its house multi-asset index for 1.2.2026–31.1.2027 [S8] — below the 100 % this file ships on the house path. Per year because the insurer redetermines them each *Indexjahr*; level here only because nothing else could be established |
| `surplus_rate_table.csv` | The declared *Überschussanteilsatz* by policy year (`k = 0 … 39`) | **[std]** 2,50 % level — **below the 2026 evidence**, Assekurata's survey giving *Indexpolicen* an average declared 3,07 % and classic private annuities 2,62 % [R20], and Stuttgarter publishing 2,16 % for its own safe arm [S8]. **This rate is the option budget**; the model consumes a declared rate and does not derive one from an investment result under the MindZV minimum [R8] |
| `election_table.csv` | `w` by `(elect_id, k)` (`k = 0 … 39`), four paths | **[std]** and **behavioural**. No election distribution for this product family is established, in either direction |
| `mort_table`, `mort_be_factor` in `param_tariff_type.csv`, and `param_table_keys.csv` | The death rates: the table `dav2008t_proxy` of the core's table factory (`docs/core.md`, "The table factory"), by sex and attained age 0–120, its parameters rows of `core/Core/Data/param_tables.csv`, and the factor 0,75 from the table to the best estimate; the generation 2007 reads `dav1994t_proxy` (DAV 1994 T, the table in force at its conclusion) through its row of `param_table_keys.csv`, with the same factor | **[std]** first-order proxy of DAV 2008 T on the law of Makeham, `q(M, x) = 0.00022 + 2.8820182383e-05 × 1.10^x`, women with `0.00016` and `2.1653029589e-05`; the best estimate is `0,75 ×` the table, the first-order margin of DAV 2008 T being 34 %. **Not** DAV 2008 T or DAV 2004 R: those are proprietary, are cited by name and are never shipped [REG-R48] [REG-R49]. The table is shared with the other tariffs that choose it, so a tariff changes its mortality by its factor or its choice, not by the table's rows. It is a period table with no selection effect and governs the deaths before *Rentenbeginn* only; here mortality is a *timing* assumption rather than an amount one, and the *Rentenfaktor* is an input and not a computed quantity, see the next row |
| (no file) `annuity_mort_table` in `param_tariff_type.csv` | The annuitants' death rates from *Rentenbeginn* on: the Rententafel `dav2004r_proxy` of the core's table factory, a first-order proxy of DAV 2004 R, a *Generationentafel* read at the attained age and at the year of birth, ending at the same age 121 as the death table; the best estimate is that table times `annuity_mort_be_factor` 1,0 | **[std]** proxy, not the table itself; DAV 2004 R is proprietary, cited by name and never shipped [REG-R49]. It stands behind the current *Rentenfaktor*, the reserve in payment and the end of the frame, and the accumulation's deaths stay on `mort_table` |
| (no file) `mort_tariff_unisex` in `param_tariff_type.csv` and `param_keyed.csv` | The sex the first-order rate of the reserve and of the annuity role (the *Rentenfaktor* in force, the reserve in payment) is read on: the unisex blend of both sexes with male share `unisex_mix_male` 0,5 for the generations 2013, 2015, 2017, 2022 and 2025 and the neutral value, the insured's own sex for the generations 2007 and 2012 | **Setzung**, decision of the owner, 2026-11-30. The generations 2007 and 2012 were issued before the unisex date of 21 December 2012. The best estimate stays on the own sex in every generation |
| `lapse_table.csv` | Base surrender by year, keyed on the 0-based policy year: 5 % at `k = 0–1` (policy years 1–2), 3 % at `k = 2–10`, **6 % at `k = 11`, policy year 12**, 2 % from `k = 12` | **[std]**. The policy-year-12 step is the § 20 Abs. 1 Nr. 6 EStG threshold [R14] and is the shape's whole point; **no index-specific *Stornoquote* exists**, and the two market-wide GDV measures are irreconcilable [R19] |
| `prem_freq_table.csv` | The *Ratenzahlungszuschlag* multiplier by frequency: 1,000 / 1,020 / 1,030 / 1,050 | **[std]** market convention; no carrier tariff established |

## The published identities

Six `check_*()` cells travel with the model. Each takes no argument and returns a `bool`
over the whole frame, and each has a residual companion beside it. **The residual's argument
follows its cells' clock:** `check_net_cf_resid(t)` and `check_pols_roll_fwd_resid(t)` are
per **month**, and the four that state an annual construction — the account roll-forward, the
surplus allocation, the lock-in and the payoff bound — carry `check_*_resid(k)`, one per
policy **year**. A monthly residual for the account roll-forward would first have had to
invent a monthly account, and a monthly residual for the *Indexjahr* a monthly settlement;
neither exists in this contract, and the two-clock split is what makes writing one
impossible.

**delib ruling 1 — `check_net_cf()` is mandatory, and this is its identity in one line:**

```
net_cf(t) = premiums(t) - claims(t, "DEATH") - claims(t, "LAPSE") - claims(t, "MATURITY") - expenses(t)
```

`net_cf` names the three kinds one by one while `check_net_cf_resid` takes the kind-less
total `claims(t)`, so the two agree only if the `claims(t, kind)` dispatch and the cash flow
statement carry the same list of kinds. Read against `result_cf()` it catches the pitfall
this product invites above all: adding `guar_int`, `surplus_credit` or `index_credit` into
`net_cf`. Those are movements of the policyholder's account and reach the insurer's cash
flow only later, through a benefit; any of them entering here would leave a residual the
size of the credit — 9 168,50 € over the anchor's projection.

| Check | What it asserts |
|---|---|
| `check_net_cf()` | the identity above, at every `t` |
| `check_av_roll_fwd()` | `av(k+1) = av(k) + prem_to_av(k) − av_charge(k) + guar_int(k) + surplus_credit(k) + index_credit(k) − av_released(k)`, every term on its own population: the premium, the charge and the guaranteed interest on the year's opening in-force `pols_if(12k)`, the two credits on `pols_surv_year_end(k)` |
| `check_pols_roll_fwd()` | `pols_if(t+1) = pols_if(t) − pols_death(t) − pols_lapse(t) − pols_maturity(t)` month by month, **and** the three exits summed equal `pols_if_init()` |
| `check_surplus_alloc()` | `opt_budget_pp(k) + surplus_credit_pp(k) = surplus_rate(k) · index_base_pp(k)` |
| `check_lock_in()` | `guar_cap_pp` monotone, `index_credit_pp ≥ 0`, `surplus_credit_pp ≥ 0` |
| `check_index_credit()` | `0 ≤ index_credit_rate(k) ≤ 12 · index_cap(k)`, or `≤ index_quote(k) · max(Y(k), 0)`, or `≤ max(quote_min_return_factor · index_quote(k) · max(Y(k), 0), quote_min_return_rate)` in the `quote_min_return` form; all bounds converted by `fx_adjusted()` where `fx_factor_on` = 1 |

Tolerance is `roll_fwd_tol()` = 1e-8, `check_tol` of the core file `param_core.csv`, relative to the balance being checked.

**The state of the months in the year grid.** The *Beitrag* is paid once a year, in advance for the *Indexjahr*, but the core keeps the premium state month by month (`prem_status_mth`). The Indexpolice reads it through the core's `prem_flow_share_y(k)`, the share of the year's instalments, by the frequency, that fall due in a month in which the premium flows: `prem_due(t)` is true in the first month of a policy year of the premium term whose share is above 0, and `prem_pp(k)` is the agreed premium of the year, `prem_gross_pp(k)` with its *Ratenzahlungszuschlag*, times the share, plus the back payment of the year `prem_back_paid_pp(k)`, 0.0 until a rule pays deferred instalments back. A deferral or a pause of three months leaves nine twelfths of a monthly payer's year and takes the year of an annual payer where it holds in its first month; a state that holds over the year gives 0 as before. The premium is still paid whole at the start of the year; only its amount follows the share. The year begun at the valuation date is not projected, its premium standing in the opening account. The account (`prem_to_av_pp`), the administration charge `prem_charge_adm_pp`, the shadow account `av_min_pp_at`, `prem_inst_pp` and with it `premiums` read `prem_pp`; the *Beitragsgarantie* `prem_gross_cum_pp` adds the paid premium on the annual-mode basis, `prem_gross_paid_pp(k)`, and with it `guar_cap_pp` and `check_lock_in` follow. The acquisition charges are struck on the *Beitragssumme* and read `prem_due` alone, whole in a year with a share above 0; the *Beitragssumme* and `prem_gross_pp` are the agreed premium (`docs/core.md`, "The status and the phases").

## Modules that are off in the base run

Four constructions are implemented and switched off, so the base run reproduces the worked
example while the machinery stays visible and testable.

| Module | Switch | Off value | What it does |
|---|---|---|---|
| The *Partizipationsquote* payoff | `payoff_form` (model point column) | `"cap"` | Credits `max(q(t)·Y(t), 0)` on the compounded year return instead of the capped monthly sum. Model points 2 and 3 switch it on; the two designs fail differently and a specification may not describe one and price the other |
| The *sichere Verzinsung* arm | `elect_id` → `elect_index(k)` | `1.0` (full index) | Directs `1 − w(t)` of the declared surplus to `surplus_credit_pp`, guaranteed from the moment it is credited. At `w = 0` (model point 11) the contract *is* a `RV_DE_S` |
| The *Stornoabzug* | `surr_charge_on` (model point column) | `1` on every point but point 13, `0` there | 2 % of the floored base **[std]**. A tariff without the clause is a real configuration, not a special case: a deduction is effective only if agreed, appropriate and **quantified in the contract** [R2] |
| The max-of-two *Rentenfaktor* | `rentenfaktor_curr` | `25.0`, equal to `rentenfaktor_guar` | `max(guaranteed, current)` — a guarantee with upside. The two are set equal in the base run **[std]** so the rule is exercised by a test rather than by the base path |

Three further constructions are described in the technical notes and are **not** implemented,
each for a stated reason. **Dynamic surrender**: the account cannot fall from the index, so the
usual driver is absent, and the driver that *is* present — a run of zero *Indexjahre* — has no
published calibration. **A pro-rata credit on a mid-year exit**: unestablished at clause level
[R2], and a real cash-flow difference rather than a rounding. **The MindZV feedback loop**: the
model consumes a declared rate and does not derive one, so the *Garantieniveau* sensitivity it
reports is only the maturity-floor effect [R8] [R12].

## Sign convention

`net_cf` is **income positive** — premiums in, benefits and expenses out — which is the
notes' own orientation and the library-wide sign. `liability_cf` publishes the same stream
outgo-positive, `liability_cf(t) = −net_cf(t)` exactly, and both are columns of `result_cf()`
so the identity is verifiable in the frame rather than only in prose. A Solvency II best
estimate is `Σ v(t) × liability_cf(t)` over the relevant risk-free term structure, plus a
risk margin [REG-R1] [REG-R2] [REG-R4]; nothing in this library discounts.

The shape to expect is the one a *Zillmer*-financed savings contract has and no other: a first
year that is almost the whole story of the strain — 1 620,00 € of acquisition expense against
2 400,00 € of premium, so `net_cf(0) = 606,31 €` — then twenty-five thin positive years while
the account builds, then one very large negative year when the whole surviving cohort's capital
falls due at once. `guar_int`, `surplus_credit`, `index_credit` and `av` are published beside
the statement because a reader cannot follow this product without them, and are **not** summed
into `net_cf`; `av` is a balance and its column is deliberately not totalled, twenty-seven
opening balances added together not being a quantity.

**Result columns of the schema build.** Behind the columns of its statement `result_cf()` carries nine more, `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `loan_cf`, `claims_annuity`, `claims_guarantee`, `bwr_alloc` and `res_guar`, the result columns the schema of the result tables gives this product class (`docs/vorbau.md`). All are **zero in every month** and stand outside `net_cf`, `liability_cf` and every check: the model computes none of them yet. The technical notes list them with the quantity each is to hold. Of these, `claims_annuity` and `claims_guarantee` are computed since the frame runs over the payout: the guaranteed instalment on the annuitants alive and the instalment paid on after a death inside the guarantee period. Between `claims_guarantee` and `bwr_alloc` stand `claims_annuity_bonus` and `claims_survivor` (phase B), the core's cells of the *Überschussrente* on the annuitants alive and of the *Hinterbliebenenrente*, which `annuity_outgo` pays beside the other two: `claims_survivor` is 0.0 in every month of every shipped point, none paying a survivor's annuity, and `claims_annuity_bonus` is the annual rise of the annuity under `surplus_use_payout` `volldynamisch`: 0 in the first year of payment, then the guaranteed annuity times `(1.015 ** j - 1)` for the `j` completed years of payment (the item `sur_ann_growth`), 0.0 on a contract with a full capital payment and under `bar`. Under `konstant` it is the fixed extra annuity of 12 % of the guaranteed annuity from the first month of payment, and under `teildynamisch` and `bonusrente` the mixed form of the fixed extra annuity of `sur_ann_theta` times 12 % and the rise at `sur_ann_theta` times `sur_ann_growth` (`technical-notes.md`, "The fixed surplus annuity in payment" and "The mixed surplus annuity in payment"; `docs/core.md`, "The Indexpolice on the payout of the core"). Behind them stand `transfer_in` and `transfer_out`, the core's cells of a change of provider: 0.0 in every month but where an entry of the account movements or the further exits pays into one of them (`docs/core.md`, "The account movements and the further exits").

## Naming

Cells follow lifelib's `basiclife/BasicTerm_S` first and `savings/CashValue_SE` second
wherever those models have an analogue: `pols_*` for policy counts, `av_pp` and
`av_pp_at(k, timing)` for the account value and its within-year reads, `prem_to_av_pp` for
the premium credited to one, plural nouns for cash flows, `*_rate` for rates, `*_pp` for
per-policy amounts, and `claims(t, kind)` with an uppercase `kind` string whose
`result_cf()` column is `claims_<lowercase kind>`. The technical notes use compact actuarial
symbols; the full mapping lives in the `Projection` Space docstring. Six cases needed care:

| Notes | Cells | Why |
|---|---|---|
| `P_b(t)`, `P(t)`, `BS` | `prem_gross_pp` / `prem_pp` / `beitragssumme` | Three different amounts; `prem_pp` is the premium paid, the agreed `P_b(t)·φ` times the share of the year's instalments that flow, `prem_flow_share_y`, plus the back payment `prem_back_paid_pp`. The *Ratenzahlungszuschlag* multiplies what is **collected** and does not enter the *Beitragssumme*, so it may not inflate the acquisition charge or the *Mindesttodesfallschutz* floor: on model point 4 the premium collected is 2 520,00 € a year while `beitragssumme()` is 76 800,00 € |
| `G(t)` | `index_base_pp` | The participating capital is the **opening** balance, before the year's premium — a separate cells rather than an inline `av_pp(k)`, because it is the quantity the whole payoff is struck on and the [std] reading that a different source would rescale |
| `B(t)`, `U(t)`, `X(t)` | `opt_budget_pp` / `surplus_credit_pp` / `index_credit_pp` | One budget, two destinations, one payoff. Named separately so `check_surplus_alloc()` can be written on the parts |
| `S(t)`, `Y(t)`, `rho(t)` | `index_sum` / `index_return_year` / `index_credit_rate` | The capped **sum**, the compounded **raw** year return and the rate actually credited are three different numbers, and confusing any two of them is a numbered pitfall |
| `K(t)`, `Γ(t)` | `credit_cum_pp` / `guar_cap_pp` | The ledger of credits and the guaranteed capital. `av_pp` is neither, and the lock-in check is written on `guar_cap_pp` |
| `w_l(t)`, `w^m_l(t)` | `lapse_rate` / `lapse_rate_base` / `lapse_rate_mth` | Three things, not one. `lapse_rate_base` is the table rate; `lapse_rate` is the **annual** rate applied, which differs from it through the whole final policy year `k = n − 1`, where a surrender and a maturity would be the same event at the same instant — and here, unlike on a term product, they pay different amounts; `lapse_rate_mth` is the geometric twelfth the recursion applies. Nothing in this model applies an unsuffixed decrement rate, and nothing divides one by twelve |

**The chassis this model shares.** Inside delib, `RV_DE_S` (*klassische aufgeschobene
Rentenversicherung*) is the same accumulation chassis with the surplus credited as interest,
and `KLV_DE_S` is the *Überschussbeteiligung* chassis both inherit; model point 11 is the
`RV_DE_S` comparison run inside this model. `FRV_DE_S` is the contrast rather than the
sibling — it is genuinely unit-linked, and treating this product as that one is pitfall 1.
Across the repository the nearest relatives are `uslib`'s `FIA_US_S` and `RILA_US_S`, which
share the cap/participation-rate vocabulary and the annual reset but not the German
financing identity: an FIA's index budget is the insurer's option budget on a fixed-annuity
chassis, while here it is the **declared *Überschuss*** and is bounded by the MindZV [R8].

## Standardizations used

Every quantity below was introduced as a **[std]** — a standardization for the reference
implementation, chosen when no German carrier document could be reached. Carrier documents can
now be reached, and the Rationale column records for each row what the retrieved evidence does
to it: **two rows are no longer standardizations at all** (the base `G` of the participation
and the mid-year exit treatment, both of which turn out to be the rule in the two retrieved
AVB), **three are confirmed at their shipped value** (the acquisition charge, the
*Garantieniveau* and the *Rentenfaktor*), and **three are now known to sit off the evidence**
(the declared surplus rate, low; the equity *Partizipationsquote*, low; the house-index
*Partizipationsquote*, high). **No value in this table has been changed** — every one is a
shipped input backing a worked example and a golden test, and moving one is a decision to take
deliberately, not a side effect of a provenance pass. The list is complete.

| Standardization | Value | Rationale |
|---|---|---|
| Monthly Cap | 3,00 % on `eqidx_vol17`, 6,00 % on `houseidx_vol5` | Midpoint of an argued 1,5–5,0 % market band, and now beside one carrier figure: Allianz's own worked illustration runs at **3,2 %** [S2] [S5]. **No market panel of cap levels was found** [R21]. The house-index cap is higher because a low-volatility underlying is cheap to buy options on |
| *Partizipationsquote* | 60 % equity, 100 % house index | Midpoints of argued 50–80 % and 80–120 % bands. The retrieved figures sit differently: Allianz illustrates **75,00 %** on the EURO STOXX 50 [S2], and Stuttgarter **publishes 70 %** on its house multi-asset index for 1.2.2026–31.1.2027 [S8] — so the shipped equity rate is low and the shipped house rate is high against the one published house figure |
| Declared surplus rate `b` | 2,50 % a year, level | **Below the 2026 evidence**, which now reports the index segment separately: Assekurata gives *Indexpolicen* an average declared 3,07 % against 2,62 % for classic private annuities [R20], and Stuttgarter publishes 2,16 % for its own safe arm [S8]. Reported, not changed — see *What a retrieved document would change* below. Held level and exogenous, the model's largest single simplification |
| Guaranteed rate `i_g` | 1,00 % (0,90 % and 0,25 % on the in-force points) | The *Höchstrechnungszins* for 2025–2026 and two earlier cohorts [R7] [R18] |
| *Garantieniveau* | 90 % of *Beitragssumme* (60 %, 80 %, 100 % on other points) | **90 % is the modal retrieved level**: Allianz IndexSelect 90 % and IndexSelect Plus 80 % [S4], R+V 90 % [S7] § 1 Ziffer 2, Stuttgarter *BasisRente index-safe* 85 % [S11]. 100 % is statutory only for *Riester* [R12]; 60 % is unretrieved recollection |
| Index paths | three, constructed and reproducible from their seeds | Still constructed. **Two documented *Indexjahre* were located** — Allianz's published 2020/2021 and 2021/2022 tables at Cap 3,2 % [S2] — and they confirm the mechanic the two wired-in example rows assert, but they are not shipped: the golden tests are anchored on the research file's Examples A and B |
| Base `G` of the participation | the whole *Deckungskapital* at the year start | **No longer a standardization — it is the rule in both retrieved AVB.** "Bezugsgröße für die →Indexpartizipation ist der →Policenwert zu Beginn des →Indexjahres" [S2] Ziffer 3.3 Absatz 2 e), and [S7] § 3 Ziffer 2 likewise, both excluding that year's premiums. The sub-account and *Überschussguthaben* readings are withdrawn |
| *Indexjahr* alignment | aligned with the policy year | R+V's rule exactly ([S7] § 3 Ziffer 3), and a simplification against the other two: Allianz contemplates an *Indexjahr* that does not start with a *Versicherungsjahr* [S2] Ziffer 3.5, and Stuttgarter runs a common 1.2.–31.1. window for all contracts [S8]. An annual-grid model has no other defensible alignment |
| Mid-year exit treatment | no credit in the year of exit | **No longer a standardization.** Both retrieved AVB credit the participation only at the start of the following *Indexjahr* and refund no unspent budget; on surrender Allianz adds a pro-rata *Schlussüberschussanteil* and *Sockelbetrag* only [S2] Ziffer 3.3 and 9.2, [S7] § 3 Ziffer 5 [R2] |
| Election path | `w = 1` in the base run | A modelling choice so the model demonstrates the index arm, not a claim about behaviour |
| Mortality | `0,75 ×` the table factory's `dav2008t_proxy` before *Rentenbeginn* (`dav1994t_proxy` in the generation 2007, a row of `param_table_keys.csv`), a first-order Makeham proxy of DAV 2008 T anchored at `q(M, 37) = 0.0012`; from *Rentenbeginn* the annuitants die on the Rententafel `dav2004r_proxy`, a generational proxy of DAV 2004 R, times 1,0 | DAV 2008 T and DAV 2004 R are proprietary and are never shipped [REG-R48] [REG-R49]; the factor steps from the first order to the best estimate before *Rentenbeginn*, and the annuitants' table is the best estimate in payment |
| Surrender | 5 / 5 / 3 … 6 (year 12) / 2 %, zero in the final year | No index-specific rate exists; the year-12 step is the EStG threshold [R14], and the terminal zero is a convention that moves real money here |
| Decrement order | death, then surrender on the survivors of death | Sequential rather than competing rates; declared rather than assumed |
| *Abschlusskosten* | 2,5 % of `BS`, zillmerised over 5 years; 4,0 % of `BS` for the generations 2007, 2012 and 2013 (issue 2007 to 2014), with the same ceiling of 40 ‰ in place of 25 ‰ | At the DeckRV § 4 Abs. 1 ceiling ("25 Promille der Summe aller Prämien") [R7] — **and equal to both retrieved carrier disclosures**: Allianz's *Einstiegskosten* of "2,5% der kumulierten Anlagen" [S4] and Stuttgarter's *Abschluss- und Vertriebskosten* of 2,50 % of premiums [S11]. The 40 ‰ generations are the level before the cut of 1 January 2015 [REG-R16] [REG-R20]; their values are rows of `param_keyed.csv`, the core's 25 ‰ stays for every other generation |
| *Verwaltungskosten* | `β = 3 %` of premium, `γ = 0,25 %` of the account a year, `0,35 %` a year in a premium-free policy year (`charge_admin_pup_av_ann`) | Inherited from delib products 1 and 2, and **below both retrieved comparators**: Allianz charges 3,5 % of the annual payment plus 1,0 % of value a year plus 0,1 % transaction costs, and a second entry charge of 1,5 % of the payment from year 6 [S4]; Stuttgarter 9,00 % of premiums plus 0,04 % of capital monthly [S11]. Total disclosed cost is 1,6 % a year and 1,80 points respectively |
| Acquisition expense | 2,5 % of `BS` at inception | Set equal to the charge, so the *Zillmer* strain is visible in `net_cf` rather than assumed away |
| Maintenance expense | 36,00 € a year inflating at 2,0 %, the house-wide `expense_infl`; once per contract, on the *Stammscheibe* only (`stamm_factor()`) | *Stückkosten*, inflated from **issue** so an in-force point carries its accumulated inflation |
| *Stornoabzug* | 2 % of the floored base | Deliberately mild inside an observed 0–20 % band [R2] |
| *Ratenzahlungszuschlag* | 1,000 / 1,020 / 1,030 / 1,050 | Market convention; no carrier tariff established |
| *Mindesttodesfallschutz* | 50 % of `BS` | The EStG condition applies to contracts concluded after 31 March 2009 (§ 52 Abs. 28 Satz 8) — **but § 20 Abs. 1 Nr. 6 Satz 6 Buchst. a states it for a *Kapitallebensversicherungsvertrag***, so reading its 50 % across to a *Rentenversicherung mit Kapitalwahlrecht* is an inference, not the statute [R14]. R+V's own floor is 90 % of premiums [S7] § 1 Ziffer 5 |
| *Rentenfaktor* | 25,00 € per 10 000 € per month, guaranteed = current | Inherited from delib product 2, and **within 3 % of a published index-tariff figure**: Stuttgarter discloses a guaranteed 25,74 € per 10.000 € on a 30-year age-37-to-67 case [S11]. Still **not** mutually calibrated with the mortality proxy, which is why the annuity is reported and not computed. R+V prices its guaranteed factor at a *Rechnungszins* of 0,1 % p. a. on a company table derived from DAV 2004 R [S7] § 1 Ziffer 3 |
| The thirteen model points of the tariff | — | Pure construction: no *Produktinformationsblatt* was located, so no commercial envelope was established at all [S3] [S11] |

The only things in this model that are **not** standardizations are the structural rules —
the payoff formula and its three separable features, the annual floor and the lock-in, the
one-budget allocation, the guarantee falling due at *Rentenbeginn*, the § 169 Abs. 3
five-year spread under the surrender value, the *Stornoabzug*'s quantification requirement,
and the election being a right of the policyholder exercisable each year without the
insurer's consent — to which the retrieved AVB add the base of the participation and the
mid-year exit treatment.

### What a retrieved document would change, and has not

Three findings from the retrieved carrier documents bear on **modelled** facts. They are
recorded and **not acted on**, because each would move the worked example and the golden tests
with it.

1. **The declared surplus rate is low.** `surplus_rate = 2,50 %` against an Assekurata 2026
   index-segment average of **3,07 %** [R20]. Because the rate *is* the option budget, every
   index credit in the model scales with it.
2. **The option budget is defined more widely in both AVB than in the model.** It is the
   declared surplus **plus** the year's minimum share of the *Bewertungsreserven*, and at
   Allianz net of *Verwaltungskosten* ([S2] Ziffer 3.3 Absatz 1, [S7] § 3 Ziffer 9).
   `check_surplus_alloc()` asserts `opt_budget_pp(k) + surplus_credit_pp(k) = surplus_rate(k) ·
   index_base_pp(k)`, which is the model's own identity and stays true; it is the *mapping* to
   the contractual budget that is incomplete.
3. **The two shipped forms cannot express the Allianz tariff.** Allianz applies a monthly Cap **and** a
   *Partizipationssatz* to the capped sum — `X = q · max(S, 0) · G` [S2] Ziffer 3.3 Absatz 2 —
   while `payoff_form = "cap"` has no `q` (its `w` is the election share) and
   `payoff_form = "quote"` has no cap. The form `payoff_form = "cap_quote"` (section "The payoff is a
   sum of capped monthly returns") carries that shape; the two shipped forms and their printed rows are
   unchanged.

None of these is a defect in the arithmetic the tests assert; each is a statement about what
the shipped parameters and the shipped payoff form represent.

## Tests

`tests/test_indexpolice_de.py` asserts every one of the twenty-seven rows of the notes'
worked example — keyed on the 0-based policy year `k = 0 … 26` and read off
`result_cf_annual()` — to the cent and `pols_if` to six decimals, the totals at full
precision (three of which differ by a cent from the sum of the rounded cells), the twelve
months of Example A's *Indexjahr* on the monthly frame, the notes' six independent checks —
the first policy year rebuilt end to end, the *Indexjahr* at `k = 8` rebuilt on its own
terms, the decrement closure, the account roll-forward at `k = 8`, the cash flow statement on
the Total row, and the guarantee at *Rentenbeginn* — the *Partizipationsquote* variant's
printed rows and totals, the four designs at *Rentenbeginn*, the product's own invariants and
each `check_*()` identity with its residual, and **one test per listed modeling pitfall**,
named for the pitfall. The frame's shape is pinned there too —
`list(df.index) == list(range(324))`, opening at `t_start() = 0` and ending at
`proj_len() − 1 = 323`, with the in-force point 8 opening at `t = 96` for 228 rows — and the
whole-model-point sweep belongs to the conventions suite and is not repeated here.

The conversion added its own assertions: that the annual layer is **unchanged** — the
account, every *Indexgutschrift*, the ledger, the guaranteed capital, the surrender value and
premium income equal to the annual-step model's — that `result_cf_annual()` regroups the
monthly frame rather than reprojecting it, that both decrement rates **compound** back to the
year rather than dividing by twelve, and that the twelve `index_return_capped_mth(t)` of a
policy year sum to `index_sum(k)` exactly, which is the contract's own formula read off the
frame.

```bash
python -m pytest lifelib/libraries/delib/tests/test_indexpolice_de.py -q
python -m pytest lifelib/libraries/delib/tests/test_model_conventions_de.py -q -k Index_DE_S
```

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-indexpolice-r1
[R12]: #delib-indexpolice-r12
[R14]: #delib-indexpolice-r14
[R15]: #delib-indexpolice-r15
[R18]: #delib-indexpolice-r18
[R19]: #delib-indexpolice-r19
[R2]: #delib-indexpolice-r2
[R20]: #delib-indexpolice-r20
[R21]: #delib-indexpolice-r21
[R22]: #delib-indexpolice-r22
[R4]: #delib-indexpolice-r4
[R7]: #delib-indexpolice-r7
[R8]: #delib-indexpolice-r8
[REG-R1]: #delib-reg-r1
[REG-R2]: #delib-reg-r2
[REG-R4]: #delib-reg-r4
[REG-R48]: #delib-reg-r48
[REG-R49]: #delib-reg-r49
[std]: #delib-std
<!-- END generated citation links -->
