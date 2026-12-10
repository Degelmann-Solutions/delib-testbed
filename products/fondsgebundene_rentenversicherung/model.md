# Implementation Notes

**Status:** Draft, 2026-08-29; citations re-verified against the primary documents 2026-08-30.
Built from [`products/fondsgebundene_rentenversicherung/technical-notes.md`](technical-notes.md);
the product it implements is specified in [`product-spec.md`](product-spec.md).

> **This is a mechanics demonstration, not a pricing, reserving or disclosure result.** The
> *mechanics* are common ground in German practice and several are cited: the
> *Beitragsverrechnung* order and the purchase of *Anteileinheiten* at the *Anteilspreis*
> [S1], the *Höchstzillmersatz* of 25 ‰ of the *Beitragssumme* [R12] [R13] [REG-R16] and the
> even spreading of the acquisition charge over the first five contract years [R1] [REG-R28],
> the *Beitragsrückgewähr* death benefit [S2], the *Zeitwert* *Rückkaufswert* and the
> conditions on a *Stornoabzug* [R1] [REG-R36], the survival of the fund-based charges into a
> *beitragsfrei* contract [R3], the `max(guaranteed, current)` *Rentenfaktor* rule [S4] [R22],
> and the unisex tariff [REG-R34]. delib was drafted with HTTP egress blocked and nothing
> retrieved; the citations have since been re-verified against the primary documents, and
> **eighteen of the forty-four entries in `sources.md` now record a document that was opened
> and read**, twenty-four record none. **That verifies mechanics of the kind cited above and
> none of the levels below.** The **levels** are almost entirely **[std]**: **no lapse rate
> and no expense or commission scale was established anywhere**, and outside the single
> carrier whose rates could be read [S2] [S15] **no charge rate and no *Rentenfaktor* was
> established at any carrier** — that one tariff is a comparator the *Standardizations* table
> below measures the shipped levels against, not their source. The DAV tables behind both
> mortality bases — DAV 2008 T for the *Risikobeitrag* [R17] [REG-R48], DAV 2004 R behind
> the *Rentenfaktor* [R16] [REG-R49] — are
> Deutsche Aktuarvereinigung property and are **cited by name, never shipped**. Replace the
> charge scale, the decrement tables and the fund path with a real tariff and company data
> before drawing any conclusion from a number. Nothing here is an *Effektivkostenquote* and
> nothing here may be compared with a PRIIPs performance scenario [R8] [R9] [REG-R32].

## Run it

```bash
python products/fondsgebundene_rentenversicherung/run.py
python products/fondsgebundene_rentenversicherung/run.py 7    # the beitragsfrei cell
```

Three lines to the same thing:

```python
import modelx as mx
model = mx.read_model("products/fondsgebundene_rentenversicherung/FRV_DE_S")
model.Projection[1].result_cf()
```

`Projection` takes a `point_id` and `Projection[1]` is the worked-example anchor cell.
`result_cf()` returns a tidy `DataFrame` indexed by policy month `t` with one column per cash
flow line, and `result_fund()` the per-policy unit side — the *Anteilspreis*, the unit count,
the four within-month *Fondsguthaben* balances, the *Beitragsrückgewähr* base, the net amount
at risk and the three decrement rates, which is roughly what a German *Standmitteilung*
reports [S17]. `model.doc` describes the product and the basis, `model.Projection.doc` maps
the notes' symbols onto the cells names, and `model.Data.doc` says what each input file is and
what a replacement must preserve.

## The time index and the frame

`t` is the **0-based** policy month counted from the contract's own inception: `t = 0` is
the inception month, period `t` runs from time `t` to time `t + 1`, and `t = 60` means the
same thing on every model point — the first month after the acquisition-charge instalment
ends. `proj_len() = 12 × (ret_age − issue_age)` is the **number** of policy months and
so the frame's **exclusive** end, so `result_cf()` covers `range(t_start(), proj_len())`
— the last row is `t = proj_len() − 1`, which is 359 on the anchor cell, and
`len(result_cf())` is `proj_len() − t_start()`. That is lifelib's own convention
(`basiclife/BasicTerm_S`, `savings/CashValue_SE`: `for t in range(proj_len())`), and it is
what the conventions suite asserts for every model point.

`t_start() = duration_m_init` — **0** for new business and **96** for the in-force cell.
`duration_m_init` is an elapsed count and is therefore already 0-based, so it is the first
projected index itself and needs no `+ 1`; an in-force model point simply opens partway
through a frame whose origin is still inception. `pols_if(t_start()) == pols_if_init()`
exactly, and `pols_if(proj_len()) = 0`, one past the last row.

The **contractual policy year is the 1-based label** `policy_year(t) = t // 12 + 1`, derived
from `t` and never indexed by, and `age(t) = issue_age + policy_year(t) − 1 = issue_age +
t // 12`. Because a 0-based frame has no `t = −1`, the opening *Anteilspreis* is its own cells,
`unit_price_open(t)` — `unit_price_init` at `t = t_start()` and `unit_price(t − 1)` after it
— which is what `av_pp` and `units_bought_pp` read; the ledgers `prem_cum_end_pp` and
`cum_charge_acq_pp` likewise seed inside the frame's first month rather than one before it.

### What the CSVs did and did not do

| File | Column | Decision |
|---|---|---|
| `model_point_table.csv` | `duration_m_init` | **Unchanged.** An elapsed count, 0-based by nature; 96 stays 96 and is now `t_start()` itself |
| `model_point_table.csv` | `pup_m` | **The policy month, counted from 1**, the common column of the schema build: model point 7 carries 121 and goes *beitragsfrei* at `t = 120`, which the core's `event_t(pup_m())` gives on the frame's time axis. `0` is "never"; policy month 1 is an event month like any other |
| `model_point_table.csv` | `topup_m` | **The policy month, counted from 1**, the common column of the schema build: model point 9 carries 121 and tops up at `t = 120`, the core's `event_t(topup_m())`. `0` is "none"; policy month 1 is an event month like any other |
| `model_point_table.csv` | `wd_m` | **The policy month, counted from 1**, the common column of the schema build: model point 9 carries 241 and withdraws at `t = 240`, the core's `event_t(wd_m())`. `0` is "none"; policy month 1 is an event month like any other |
| `model_point_table.csv` | `prem_adj_m`, `prem_adj_factor` | **The policy month, counted from 1, and the factor**, the common columns of the schema build; `0` is "never" and the factor `1.0` is none. The product reads them in its hook `prem_gross_level_pp_changes()`: from the month on, the premium of a year is the factor times `prem_gross_level_pp()`, and the instalments follow it through `prem_charged_inst_level_pp_mth(t)`. No shipped point sets them |
| `model_point_table.csv` | `issue_age`, `ret_age`, `prem_term_m`, `prem_freq` | **Unchanged** but for the unit of the term, months since the schema build, read as its whole years `prem_term_y()`. Ages, a term and a payment frequency (a key of `prem_freq_table.csv`, read by `prem_freq_table()` beside the files below, the months between premiums `12 // instalments`) — none is a point on the frame |
| `lapse_table.csv` | `policy_year` | **Unchanged.** The contractual 1-based label; `lapse_rate_base(t)` maps through `policy_year(t) = t // 12 + 1` |
| `fund_scenario_table.csv` | `policy_year` | **Unchanged**, for the same reason |
| `param_tariff_type.csv` | `acq_spread_years` | **Unchanged** by the shift, not an index; renamed from `alpha_spread_months` and changed from 60 months to 5 years later in phase 3, a column of `charge_table.csv` until it became a row of `param_tariff_type.csv`, 5 on every cost group |
| (no file) the death rates of the table factory | attained age | **Unchanged.** An attained age |
| `rentenfaktor_table.csv` | `annuity_age` | **Unchanged.** An age at *Rentenbeginn* |

No `provenance` column was touched, and no row order changed.

## The insurer guarantees the number of units, not their value

Everything else follows from that sentence, and it is what makes this a unit-linked model
rather than a translation of the general-account ones beside it. There is no *Rechnungszins*
in the accumulation phase, no *Deckungskapital*, no *Zinsüberschuss* — and, because § 125 VAG
makes the covering assets a segregated *Anlagestock* held in the very units the liability is
denominated in [R15] [REG-R7], **no investment-mismatch term anywhere in the model**. The
state variable is therefore the unit count, and euro are derived from it:

```
units_pp(t + 1) = units_pp(t) + units_bought_pp(t) − units_cancelled_pp(t)
av_pp(t)        = units_pp(t) × unit_price_open(t)
```

`check_units_roll_fwd()` asserts the first line and `check_av_roll_fwd()` the account identity
that carries the price. They look redundant and are not, which is why both ship: **the unit
identity has no price term in it at all**, so it fails when a charge is taken in euro without
the matching units being cancelled while every euro total still looks plausible; the account
identity fails when the return is applied at the wrong point in the order. An implementation
can pass either one alone. The fund's **TER** is a third category and is deliberately given no `charge_*` cells: borne
inside the *Anteilspreis*, it never appears in a policy ledger, so
`fund_return_net_ann(t) = gross − ter` nets it off the assumed return instead. Charging it
explicitly double-counts; ignoring it overstates the policyholder's return.

With more than one fund the units of each fund are a state variable of their own, and the
funds can drift apart with their returns. Where the model point's `rebalancing` is 1, the
account is brought back to the agreed split on every policy anniversary, `is_rebalance_mth(t)`
(`duration_mth(t) % 12 == 0`, strictly inside the *Aufschubzeit*): the whole *Fondsguthaben* of
the month before is divided over the funds by `fund_share_mth(t, fund)`, the units of each fund
are set to `av_pp_at(t - 1, "BEF_DECR") x share / unit_price_of(t - 1, fund)`, and the total
does not change, since no charge is taken. The rebalancing is the target the unit identity is
held to in the month before it, `units_roll_fwd_resid_of`. With `rebalancing` 0, or on one
fund, nothing changes.

Where the model point's `fund_switch_scope` is `capital` or `both`, the agreed fund switch also
reallocates the existing account: in the month of the switch, `is_shift_mth(t)`, the whole
*Fondsguthaben* of the month before is divided over the funds by the target allocation
`fund_next_share(fund)`, at the closing prices of the month before, before the month's premium and
without a fee; the total does not change. With `capital` the new money keeps the old allocation,
with `both` it changes at the same date. The annual rebalancing then divides by
`fund_target_share_mth(t, fund)`, the allocation last shifted to, instead of by the allocation of
the new money. With `premium` nothing is shifted.

## `net_cf` is the non-unit stream

Every benefit paid before *Rentenbeginn* — the death benefit up to the fund, the
*Rückkaufswert*, the *Teilentnahme*, the capital released at *Rentenbeginn* — is funded by
cancelling the policyholder's **own** units, so a gross presentation counts the same money
twice. **delib's first ruling** requires every model to publish `check_net_cf()`; the identity
here is one line:

```
net_cf = charge_acq + charge_admin_prem + charge_admin_fund + charge_policy_fee
         + charge_risk + stornoabzug + kickback_cf − expenses − commissions − death_strain
```

Charges and the fund companies' refunds in, the insurer's own expenses, its commission and the
death strain out, and nothing else. The refund, `kickback_cf`, is the *Rückvergütung* of the
fund companies, a yearly rate of the *Fondsguthaben* of each fund that has rows in
`fund_table.csv`; the insurer keeps it whole, and no units are cancelled for it. `expenses` **excludes** commission and `commissions` is its own cells and its own
`result_cf()` column — the delib convention, stated the same way on `KLV_DE_S`, `Basis_DE_S`,
`Riester_DE_S` and `RLV_DE_S`, and the opposite of the frlib chassis, where commission sits
inside the expense total. Taking both conventions at once double-counts the commission.
`check_net_cf_resid(t)` does not restate that formula: it rebuilds the first two terms **by a
different route**, as `premiums − prem_to_av`, which is what the *Beitragsverrechnung* leaves
behind — so the check crosses the unit / non-unit boundary rather than asserting the code
against itself. The gross flows are published beside it rather than dropped. `premiums`, `prem_to_av`,
`claims_death`, `claims_lapse`, `claims_maturity`, `withdrawals` and `av_releases` are
`result_cf()` columns, all **excluded** from `net_cf`, and `check_benefit_funding()` asserts
that they net exactly:

```
claims_death + claims_lapse + claims_maturity + withdrawals + stornoabzug
    = av_releases + death_strain
```

Booking the whole *Fondsguthaben* as an insurer outgo is this product's first-order failure
mode — every column still looks reasonable and the liability is overstated by the entire fund
— and publishing the excluded columns is what lets a reader see what was excluded. The scale
of it on the anchor: 64 265,02 € of benefits against 40 313,32 € of premiums, of which
**6,23 € is an insurer cost**. Seven `check_*()` cells travel with the model, each a `bool`
over all `t` with a `check_*_resid(t)` companion — `check_net_cf`, `check_prem_split`,
`check_units_roll_fwd`, `check_av_roll_fwd`, `check_benefit_funding`, `check_pols_roll_fwd`,
`check_acq_charge` — and all seven are `True` on every shipped model point.

## Withheld from the premium, or cancelled out of the fund

This is the distinction the product turns on and the model's most easily-hidden error. The
*Beitragsverrechnung* withholds the acquisition instalment and the premium-based
administration charge **before** any unit exists:

```
prem_to_av_pp(t) = B(t) + Z(t) − charge_acq_pp(t) − charge_admin_prem_inst × B(t)
units_bought_pp(t) = prem_to_av_pp(t) / unit_price_open(t)
```

while the *kapitalbezogene Verwaltungskosten* (with the *Garantiegebühr* where one is agreed),
the *Stückkosten* and the *Risikobeitrag* are levied **after** the month's return, by cancelling
units that already exist.
`check_prem_split()` asserts that the premium splits exactly three ways, so a model that also
netted the *Stückkosten* or the fund-based charge out of the *Beitrag* fails there. What the
model avoids is the shortcut that looks identical while premiums are paid: netting
`gamma` out of the *Beitrag* is right until the premium stops and wrong from then on. Model
point 7 goes *beitragsfrei* at `t = 120` on a zero-return fund, and from there `premiums(t)`
is zero while `charge_admin_fund(t)`, `charge_policy_fee(t)` and `charge_risk(t)` continue
and the fund decays — the product fact § 165 VVG makes possible [R3] [REG-R28], not a
modelling artefact. A *Zuzahlung* pays its own *Zuzahlungskosten* and **no**
*beitragsbezogene* charge, being no regular *Beitrag*; it is booked in `charge_acq`, which is
why `charge_acq(120)` is non-zero on model point 9.

## The acquisition charge, its window, and the in-force cell

`zillmer_amount() = charge_acq_bsum_once × beitragssumme()` — **2,50 % of the sum of premiums
payable, the *Höchstzillmersatz* itself** [R12] [REG-R16] — spread in equal instalments over
`acq_window_months() = 12 × min(acq_spread_years, prem_term_y)` months at the policy's own
premium frequency [R1] [REG-R28]. The composite takes the cap rather than a guessed interior
point, so the reference implementation demonstrates the binding constraint. On the anchor
cell that is 1 800,00 € over 60 instalments of **30,00 €** — 15 % of each of the first sixty
premiums, `t = 0 … 59`, and **nothing from `t = 60`**, where the *Anlagebeitrag* steps from
162,00 € to 192,00 €. That cliff is the characteristic shape of a German unit-linked
contract's early values and it is why this model runs monthly: an annual grid cannot place
the sixtieth month.

**By generation.** For the generations `2000`, `2005`, `2007`, `2008`, `2012` and `2013` (conclusions
up to 2014) the rate `charge_acq_bsum_once` of the cost groups `std_gross` and `std_high` is
0.040 instead of 0.025, read from the rows of `charge_table.csv` that carry the generation in
`tariff_generation`; the initial commission `comm_acq_bsum_once` is 0.040 for those generations,
read through `param()` from `param_keyed.csv`. The window of 60 months is unchanged. `std_netto`
and `std_low` keep their rates. Neutral generation `2025` keeps 0.025 throughout.

**The Makler channel.** A model point with `sales_channel` `makler` that is not a *Nettotarif*
(`is_makler_commission()`, reading `sales_channel()` and `is_net_tariff()`) pays the initial
commission `comm_acq_bsum_makler` of 0.040 of the *Beitragssumme* in every generation, read
through `param()` from `param_tariff_type.csv`, in place of `comm_acq_bsum_once` and of the
generation rows of `param_keyed.csv`; its renewal commission is `comm_renew_makler` of 0.010 of
each gross premium instead of 0.015. The acquisition charge, the instalments and the expenses are
unchanged. A net tariff pays no commission at all (see the next paragraph), so the rule does not
reach it; point 14 is a makler point that is a net tariff, and so pays none.

**The net tariff.** A model point with `net_tariff` = 1 (`is_net_tariff()`) charges no acquisition
cost and pays no commission, on every sales channel, in every cost group and in every generation.
`alpha_rate()` and `charge_acq_sp_once()` are 0, so the zillmer amount, its instalments and the
*Zuzahlungskosten* of a *Zuzahlung* are all 0; `comm_acq_pp()` and `comm_renew()` are 0, so there is
neither an *Abschlussprovision* nor a *Folgeprovision*. The rest of the cost group
(`charge_admin_prem_inst`, `charge_admin_av_ann`, `charge_admin_pp_mth`, the stornoabzug) and the
insurer's own expenses (`expense_acq_pp_once`, the maintenance, the per-event expenses) are
unchanged. The instalment count and `check_acq_charge()` stay as they are: the ledger closes on 0.
With `net_tariff` = 0 the rule changes nothing.

**The direct channel.** A model point with `sales_channel` `direkt` that is not a *Nettotarif*
(`is_direkt_channel()`, reading `sales_channel()` and `is_net_tariff()`) has no acquisition charge
on the *Beitragssumme*: `alpha_rate()` returns `acq_bsum_direkt` = 0, so the zillmer amount and its
instalments are zero, in every cost group and on a single premium. The *Zuzahlungskosten* stay. It
pays no commission: `comm_acq_bsum_direkt` = 0 in place of the initial commission and
`comm_renew_direkt` = 0 in place of the renewal commission. Its premium-based charge
`charge_admin_prem_inst()` rises by `acq_run_prem_direkt` = 0.025 (4.0 % to 6.5 %) while premiums
flow. The rule is read from `param_tariff_type.csv`; no shipped point carries `direkt`.

**The cost group `std_netto`.** A model point whose `cost_group` is `std_netto` (`is_netto_cost_group()`, reading the product's `cost_group()`) pays no commission: `comm_acq_pp()` and `comm_renew()` are 0, so there is neither an *Abschlussprovision* nor a *Folgeprovision*, whatever its `sales_channel` and whether or not it is a *Nettotarif*. The adviser is paid by the client outside the contract. The charges of the cost group (`charge_admin_prem_inst`, `charge_admin_av_ann`, `charge_admin_pp_mth`, the stornoabzug), its acquisition rate, the fund and the insurer's own expenses are unchanged, and no check cell is changed. On the shipped points this reaches model point 11, whose cost group is `std_netto` and whose `net_tariff` is 0. Every other cost group keeps its commission, and no error is raised.

The instalment **count** is the window divided by the frequency — 60 monthly, 20 quarterly, 10
half-yearly, 5 annual, and **24** on model point 12, whose premium term is two years; a
shortened term still spread over sixty months would understate every instalment.
`check_acq_charge()` closes the ledger against an expectation **counted rather than
accumulated** — instalment dates elapsed times the instalment, plus the *Zuzahlungskosten* on
any *Zuzahlung* received — so a window running one month too long fails there.

`beitragssumme()` is the sum of premiums **payable at the initial level** and is invariant:
it does not shrink on lapse or *Beitragsfreistellung* and does not grow with a
*Beitragsdynamik* increment or a *Zuzahlung*. A real tariff re-zillmers each accepted
increment over its own sixty months, and an increment cannot be assumed at inception; the
bias that leaves is stated rather than hidden. Letting `S` follow the premiums actually paid
would make the acquisition charge a function of the lapse assumption — wrong, and circular.
An **in-force** model point opens after the window has closed: model point 6 starts at
`t = 96`, so `charge_acq(t)` is zero at every projected month **and** `commissions(96)`
carries no *Abschlussprovision*, `comm_acq_pp` and `expense_acq_pp` both falling at `t = 0`
and only there. That is the whole of the difference between an in-force cell and a
new-business one on this chassis.

## The *Beitragsrückgewähr*, and two mortality bases at once

The composite death benefit is `max(Fondsguthaben, Summe der gezahlten Beiträge)` [S2], so
the net amount at risk is `max(prem_cum_end_pp(t) − F, 0)` — positive early, vanishing once the
fund overtakes the premiums paid (`t = 94` on the anchor cell), returning after a market
fall. That makes `prem_cum_end_pp` a genuine **state variable** rather than a reporting
convenience, and the risk charge a quantity recomputed every month. It is the premiums
**paid**, gross: `prem_cum_end_pp(59) = 12 000,00 €` against 9 720,00 € actually invested, so
reading the floor off the invested amount would understate the death benefit by 19 %.

The floor at zero in `nar_pp()` is load-bearing. Without it the contract would pay the
insurer a negative charge in every month the fund is above the floor and `death_strain` would
turn negative, silently booking the fund's growth as insurance profit. And
`db_pp(t) = av_pp_at(t, "BEF_DECR") + nar_pp(t)` rather than `max(floor, fund)`: writing it as
a sum keeps the two sides apart, the first term being the policyholder's money and the second
the insurer's.

**The *Risikobeitrag* is priced on a death table and the conversion guarantee on an annuity
table.** The core's `mort_rate_tariff_at_age` reads `dav2008t_proxy` of the core's table factory
(`docs/core.md`, "The table factory"), the tariff's choice in the row `mort_table` of
`param_tariff_type.csv`: a **[std]** first-order DAV 2008 T proxy [R17] [REG-R48], blended over
the two sexes at `unisex_mix_male = 0.5`, so the *Risikobeitrag* rate is the same whatever the
policy's sex [REG-R34] for the generations from 2013. For the generations 2000, 2005, 2007, 2008
and 2012 the item `mort_tariff_unisex` is 0 (`param_keyed.csv`, decision of the owner, 2026-11-30):
the first-order rate is the table of the policy's own sex, so the *Risikobeitrag* follows the sex
there, and the rate of the annuity role reads the own sex the same way. For the generations 2000,
2005 and 2007 the death table before *Rentenbeginn* is DAV 1994 T, `dav1994t_proxy`, the table of
their conclusion, not DAV 2008 T: the rows of `param_table_keys.csv` (decision of the owner,
2026-12-01) give the first order and the best estimate of these generations the older table at
age shift 0 and factor 1, and the annuitants are not touched. `rentenfaktor_guar` reads `rentenfaktor_table.csv`, standing in for
DAV 2004 R [R16] [REG-R49]. **No cells reads both** — the arithmetic form of the
statement that a German fondsgebundene contract carries two mortality bases at once; a model
pricing the death charge on an annuitant table understates it. The projection then decrements
on a **third** rate, the second-order best estimate, `mort_be_factor = 0.75` times the table's
rate on the policy's **own sex** [REG-R47]. The wedge is the *Risikoergebnis*, and it is **no
fixed share** of the *Risikobeitrag*: at 40 the best estimate is 0.858 of the tariff rate for a
man and 0.642 for a woman, so a man's contract keeps about 14 % of its *Risikobeitrag* and a
woman's about 36 % — 7,262424 less 6,232046 = 1,030378 € on the anchor, 14,19 %. It was exactly
25 % while both rates stood on the tariff's own unisex file, until the switch to the table
factory. One basis for both makes the risk result identically zero.

**The annuitants in payment stand on the annuity table, not on the death table.** The item
`annuity_mort_table` of `param_tariff_type.csv`, `dav2004r_proxy` (decision of the owner, 2026-12-01),
makes the core's annuity role read the generational proxy of DAV 2004 R, read at the year of birth, for
the annuitants: `payout_mort_rate_mth(t)` from *Rentenbeginn* on, `rf_curr()`, and the reserve in payment.
The death table `dav2008t_proxy` stays the table of the *Risikobeitrag* and of the deaths before
*Rentenbeginn*, except for the generations 2000, 2005 and 2007, whose death table is `dav1994t_proxy`
(`param_table_keys.csv`). No cell changes; the frame's end age is the same, 121 on both tables. Where
`mort_tariff_unisex` is 1 the factor and the reserve take the unisex blend of the annuity table, while the
payout's own survival reads the annuitant's own sex, as the core has it (`technical-notes.md`, "The
annuitants' table").

The two monthly conversions are deliberately different. Mortality is split **linearly**,
`mort_rate_mth = mort_rate / 12`, because the tariff's *Risikobeitrag* is `q(x)/12` times the
*riskiertes Kapital* and charge and decrement must share the split, or the model manufactures a
risk result out of a rounding convention. Lapse is split **geometrically**,
`1 − (1 − lapse_rate)^(1/12)`, because nothing is priced off it and the annual rate is the
observable to reproduce; the fund return compounds geometrically for the same reason, while
`gamma_rate_mth()` is `charge_admin_av_ann() / 12` because a German tariff quotes charge rates
nominally.

## The *Rückkaufswert* is the *Fondsguthaben*

§ 169 VVG sends a fondsgebundene contract to the *Zeitwert*, and on a pure unit-linked
contract with no insurer-given guarantee the *Zeitwert* **is** the fund [R1] [REG-R28]. There
is no discounting, no *Rechnungszins*, no mortality basis, no *Zillmerung* residue and no
second-basis *Mindestrückkaufswert* anywhere in this model — the cleanest surrender rule of
the ten delib products. The protection sits earlier, in the sixty-month spreading, which is
why the surrender value is positive from the first month. A *Stornoabzug* is permissible only if *vereinbart*, *beziffert* and *angemessen*, and
**never for unamortised acquisition costs** [R1] [REG-R36]. `stornoabzug_pp(t)` is therefore
a flat rate on the *Fondsguthaben* and deliberately **not** a function of
`zillmer_amount() − cum_charge_acq_pp(t)`: that prohibition is what stops an insurer
recovering through the deduction what the five-year spreading denies it. Only `std_high`
carries a rate and only model point 5 uses it.

*Beitragsfreistellung* is a **model point election**, `pup_m`, not a cohort decrement —
the one place the model reproduces a mechanic exactly on one cell rather than approximately on
all of them. A paid-up policy's fund and its *Beitragsrückgewähr* base both depend on the
month it went paid-up, so a cohort rate would need one sub-cohort per month: a
two-dimensional recursion over 360 months for a second-order effect. The **[std]** 1 % p.a.
rate is recorded and not implemented, and the omission biases charge income **upward**.
*Storno* and *Beitragsfreistellung* stay two different things: one an exit paying the
*Rückkaufswert*, the other a change of state paying nothing [R2] [R3].

## The last month, the age at *Rentenbeginn*, and the reduction in yield

`lapse_rate_mth(proj_len() − 1) = 0` **[std]**. The end of the last projected month is
*Rentenbeginn*, so a
surrender and an annuitisation are the same event releasing the same *Fondsguthaben*, and the
whole surviving cohort is booked as `pols_maturity`. No cash flow moves either way; the
convention decides only the split between the lapse total and the maturity count, and it is
what the closure identity reproduces — deaths 0,05572788 plus lapses 0,64939473 plus maturity
0,29487739 = 1,00000000. It is frlib's convention on `TD_FR_S` and delib adopts it.

`age(proj_len() − 1) = ret_age − 1`, because the annuity begins at the **end** of that month,
and the *Rentenfaktor* is read at `ret_age`: **25,00 at 67 on the anchor, not the 24,45 an
off-by-one fetches at 66**, a 2,2 % understatement of the pension. The rule applied is
`max(rentenfaktor_guar(), rentenfaktor_curr())` [S4] [R22] — a guarantee **with upside**, so a
model applying only the guaranteed factor understates the benefit whenever the current tariff
is richer. On `std_2026` the two are equal, so the `max()` is exercised without an unsourced
uplift; model point 13 carries `rich_current`, 12 % higher, where it visibly bites. Only the
**conversion terms** are guaranteed; the capital they multiply is the market's, so a
guaranteed *Rentenfaktor* is not a guaranteed pension.

**An agreed extension of the deferment moves the start, and the frame follows it.** Where a point
states `extend_term_m` above 0 and an `extend_m` that acts and lies before the agreed start, the
product's `payout_start_mth()` is the start plus `deferment_extension_m()` of the core, so
`payout_t()`, `glide_start_mth()` and the *Rentenfaktor* of `rf_age()` all count from the later
start, and the premium still ends at `prem_term_m`. Point 20 is the shipped case: 60 months from
policy month 229, the start moving from month 324 (age 67) to month 384 (age 72). Elsewhere the
extension is 0 and nothing changes.

`reduction_in_yield()` is the product's defining metric, because on a contract with no
*Rechnungszins* the charge stack **is** the economics. It is `gross_return_ref() − irr_ann()`,
computed on a **single persisting contract** — no survivorship, no lapse — because a reduction
in yield is a statement about one policy. On the anchor 5,0000 % less 3,6590 % =
**1,3410 % p.a.**, and across the four shipped charge scales it moves by a factor of five.
**It is a delib-defined measure and not the statutory *Effektivkostenquote***, which is aligned
to the total-cost-indicator method of the PRIIPs RTS over a specified recommended holding
period [R7] [R9] [REG-R31] [REG-R32]; this model implements neither.

## Inputs are external files

The eight input CSVs live **in this directory**, beside `run.py` — not inside the model folder; beside them lie the three files of the schema of the model points, `schema_columns.csv`, `schema_values.csv` and `schema_neutral.csv`, the first two read by the core by their fixed names, the third read by no cell (`docs/core.md`, "The schema of the model points").
`FRV_DE_S/` holds nothing but formulas:

```
products/fondsgebundene_rentenversicherung/
  model_point_table.csv  lapse_table.csv  prem_freq_table.csv  charge_table.csv  <- inputs live here
  fund_scenario_table.csv  rentenfaktor_table.csv  glide_rule_table.csv  param_tariff_type.csv
  run.py
  product-spec.md  technical-notes.md  model.md  sources.md  <- the documents
  FRV_DE_S/                                                  <- formulas only
    __init__.py  _system.json                                   (model docstring)
    Data/__init__.py                (reads the CSVs, once per model)
    Projection/__init__.py          (the by-policy projection)
```

This follows lifelib's `annuallife/TradLife_A`, which keeps its inputs beside the model and
reads them at run time. It is the opposite of `basiclife/BasicTerm_S`, which stores its
inputs *inside* the model through modelx's IOSpec machinery — hence no `_data/` directory and
no embedded values here at all.

### Read once, in `Data`

`Projection` is parameterized by `point_id`, so every `Projection[N]` is a separate ItemSpace
with its own cells cache; readers placed there would re-read every file for every policy. They
live instead in an unparameterized **`Data`** Space, which `Projection` references as `data` —
so each file is read once per model however many policies are projected. The conventions suite
counts the reads over a full sweep and asserts the file set, not merely the count.
`Data.input_dir()` resolves the location from `_model.path.parent` at read time, so it works
wherever the repository is checked out.

| Reference | Cells | File |
|---|---|---|
| `model_point_file` | `model_point_table()` | `model_point_table.csv` |
| `param_table_keys.csv` (read by the core's `Data`, no reference of the product) | (the core's `mort_table_access`, read by `mort_rate_at_age`, `mort_rate_tariff_at_age`) | `mort_table` in `param_tariff_type.csv`, with the generation rows 2000, 2005 and 2007 (`dav1994t_proxy`) |
| (no file) | (the core's `mort_rate_at_age`, `mort_rate_tariff_at_age`) | `mort_table` in `param_tariff_type.csv` |
| (no file) | (the core's annuity role, `annuity_mort_rate_table`, `payout_mort_rate_mth`) | `annuity_mort_table` in `param_tariff_type.csv`, `dav2004r_proxy` |
| `lapse_file` | `lapse_table()` | `lapse_table.csv` |
| `charge_file` | `charge_table()` | `charge_table.csv` |
| `fund_scenario_file` | `fund_scenario_table()` | `fund_scenario_table.csv` |
| `rentenfaktor_file` | `rentenfaktor_table()` | `rentenfaktor_table.csv` |
| `glide_rule_file` | `glide_rule_table()` | `glide_rule_table.csv` |
| `param_file` | `param()` | `param_tariff_type.csv` |

**The trade-off:** the model is not portable on its own — copy `FRV_DE_S/` without the CSVs and
it reads fine, then fails on first evaluation — but a diff of the model shows logic changes
only, and an input can be swapped in place. **Every file but
`model_point_table.csv` carries a `provenance` column**, one tag per row, asserted by the
conventions suite: delib's second ruling, the citation discipline reaching the data files
rather than stopping at the prose. The model point table is the one exemption, a model point
being a *configuration* and not an assumption.

| File | Contents | Provenance |
|---|---|---|
| `model_point_table.csv` | Twenty-three model points, the thirteen of the tariff and behind them the ten schema points of the schema build, each computed as the point it descends from (`technical-notes.md`). **Point 1 is the anchor cell** (M37 / monthly 200,00 € / 30 years / *Rentenbeginn* at 67 / *Beitragsrückgewähr* / `std_gross` / `base`). Points 2–13 exercise the *Einmalbeitrag*, all four frequencies, a `pct_account` and a `sum` death benefit, an in-force cell opening at duration 96, a *beitragsfrei* cell on a zero-return fund, a *Zuzahlung* and a *Teilentnahme*, a *Beitragsdynamik*, a *Nettotarif* on an ETF, a two-year premium term on a stress path, a non-zero *Stornoabzug*, and a *Rentenbeginn* at 70 where the `max()` bites | anchor cell **[std]**, the notes' worked example |
| (no file) the row `mort_table` of `param_tariff_type.csv` | First-order annual death rates by sex, ages 0–120: the table `dav2008t_proxy` of the core's table factory (`docs/core.md`, "The table factory"), its parameters rows of `core/Core/Data/param_tables.csv` | **[std]** Makeham proxy `q(M, x) = 0.00022 + 2.8820182383e-05 × 1.10^x` for men and a three-year setback for women, `0.00016 + 2.1653029589e-05 × 1.10^x`, **anchored at `q(M, 37) = 0.0012`**; the tariff rate is their 50/50 blend, 0,001048 at 37, the value the worked example rests on. *Not* a DAV table; those are cited and never shipped [R17] [REG-R48]. It stands for whichever first-order death basis a tariff uses, which at the one carrier that could be read is 65 % of DAV 1994 T rather than DAV 2008 T [S2]. The table is shared with the other tariffs that choose it, so a tariff changes its mortality by its choice or its factor, not by the table's rows; a replacement must preserve an insured-lives gradient and a first-order margin **above** best estimate |
| `lapse_table.csv` | Annual lapse: 6 % in years 1–5, 3 % in 6–10, 2 % in 11–12, 3 % from 13 | **[std]** — **no German unit-linked *Stornoquote* was established anywhere**. The front-loading is inferred from the exit terms [R1] [R2] [REG-R45]; the ×2.5 tax step is not here but rows of `param_tariff_type.csv` applied in `Projection`, depending on age as well as duration |
| `charge_table.csv` | Four cost groups, keyed by `cost_group`: `std_gross`, `std_netto`, `std_high`, `std_low`, with the charges they differ in; the five-year spread `acq_spread_years`, equal in all four, is a row of `param_tariff_type.csv` | **[std]** but for `charge_acq_bsum_once` on `std_gross`, the 25 ‰ cap [R12] [R13] [REG-R16], and the five-year spread [R1] [REG-R28]. **One carrier's levels are now known** — 2,50 % acquisition, 6,90 % of premium, 0,42 % p.a. of fund, 18 €/yr [S15] — and `std_gross` is lighter than that on every line but the policy fee; nine other named carriers still supply none. The `std_gross`-to-`std_netto` gap is the acquisition load [S18] |
| `fund_scenario_table.csv` | Gross return and TER by `(scenario_id, policy_year)`: `base`, `etf`, `zero`, `stress` | **[std]** deterministic paths. Not forecasts and **not PRIIPs scenarios** [R8] [R9] [REG-R32] — and note that on the profession's own standard a German Schicht-3 unit-linked annuity is a **PRIIP Kategorie 4** product whose scenarios come from a stochastic capital-market model, not from an underlying's own return history [R18] |
| `fund_table.csv` | Gross return and TER by `(fund_id, policy_year)`, `policy_year` 1 to 50, for `fonds_a` (7.0 % gross, 1.5 % TER p.a., actively managed equity fund) and `fonds_b` (3.0 % gross, 0.6 % TER p.a., defensive bond fund); a fund with rows no longer follows `scenario_id`, the neutral `composite` has none and follows the scenario | **[std]**, set by decision of the owner, 2026-12-08; round assumptions, not forecasts and not PRIIPs scenarios |
| `param_tariff_type.csv`, items `fund_alloc_mix_a_share_a` (0.7) and `fund_alloc_mix_b_share_a` (0.3) | Share of `fonds_a` in the allocation `mix_a` and `mix_b` of the premium to two funds, the rest is `fonds_b`; read by `fund_alloc_pairs(alloc)`, which the overridden hook `fund_alloc_shares()` returns for the point's `fund_alloc_id` | **Setzung**, decision of the owner, 2026-12-08 |
| `param_tariff_type.csv`, item `kickback_ann` (0.003) | Yearly refund of the fund companies to the insurer, 0.30 % p.a. of the *Fondsguthaben* at `BEF_CHARGE` of each fund with rows in `fund_table.csv`, paid monthly as a twelfth; read by `kickback_pp(t)`, summed over the funds of `fund_alloc_shares()` where `fund_multi()`. The neutral `composite` has no rows and gets no refund. The insurer keeps the refund whole; no units are cancelled for it, and it is income of `net_cf` outside the unit fund | **Setzung**, decision of the owner, 2026-12-08 |
| Model point columns `fund_alloc_next_id`, `fund_switch_m`, `fund_switch_scope` | The fund switch for future premiums: from policy month `fund_switch_m`, with scope `premium` or `both`, the new money (premiums, *Zuzahlungen*) is allocated by `fund_alloc_next_id` (`fund_share_mth`); the units held stay in their funds. The reallocation of the existing *Fondsguthaben* (*Umschichtung*, scope `capital`) is not computed. Neutral on `-` or 0 | this product, `fund_switch_acts()`, `fund_alloc_shares()` |
| `rentenfaktor_table.csv` | Guaranteed and current factors by `(factor_id, annuity_age)`, ages 60–75 | **[std] and derived, not observed**: `10 000 / (12 · T_eff(x))` with `T_eff(x) = 100/3 − 0.75 (x − 67)` at a 0 % *Rechnungszins* — confirmed for a fondsgebundene tariff on DAV 2004 R [S2] [S10] [R16] [R22] [REG-R49] — giving exactly **25,00 at 67**. **Observed guaranteed factors at *Rentenbeginn* 67 are 25,22 / 24,12 / 22,91 / 21,83 € at deferments of 12 / 20 / 30 / 40 years** [S15], so the shipped table is about 9 % generous at the anchor cell and, being flat in the deferment, cannot reproduce the generational gradient. `std_2026` sets the current factor equal to the guaranteed one; `rich_current` 12 % higher |
| `glide_rule_table.csv` | The rules of the *Ablaufmanagement* by `glide_rule_id`: `none`, and `standard`, the linear glide of the gross return; `glide` says whether a rule glides | **[std]**: no ramp length, destination or opt-in rule was established; length and target of the glide are `glide_months` and `mmkt_return_ann` of the parameter files |
| `param_tariff_type.csv` | The tariff-type parameters by `item`, each with its `value`, `basis` and `provenance`; the house-wide, technical and statutory items, the money-market rate `mmkt_return_ann`, the tax step's `tax_step_min_year` and `tax_step_age` and the check tolerance `check_tol` among them, are in the core file `core/Core/Data/param_core.csv`; `uv run python tools/params.py fondsgebundene_rentenversicherung` lists every item the tariff reads with its value, layer, basis and provenance | `mort_be_factor` 0.75 **[std]**, the flat step from the first-order death table to the best estimate [REG-R47]; every other row with its basis tags in its provenance |

## Modules that are off in the base run

| Module | Switch | Off value | What it does |
|---|---|---|---|
| Dynamic lapse | `lapse_dyn_beta` | `0.0` | `lapse_dyn_add(t) = β · max(0, 1 − av_pp(t)/prem_cum_end_pp(t))` raises the lapse rate while the contract is under water against the premiums paid — unit-linked lapse is market-sensitive precisely because the exit is at fund value on short notice [R1] [R2]. 0.15 is the reference value; **no German calibration for a coefficient of any size exists in this corpus.** Switched on it bites hardest on model point 12, whose stress path leaves the fund far below premiums paid for years |
| *Ablaufmanagement* | `glide_rule_id` (model point) | `none` on twelve of thirteen | A linear ramp of the **gross** return from the scenario's rate to `mmkt_return_ann = 1.50 %` over the last `glide_months = 60` months. With one fund and a deterministic return a reallocation and a change of assumed return are the same thing, so this is the honest representation of what is known — and **nothing about a real *Ablaufmanagement* was established**: not whether it is opt-in, not the ramp length, not the destination. Model point 8 switches it on |
| *Überschussbeteiligung* | — | not implemented | A unit-linked contract's surplus arises from the risk and cost results only [R5] [R14] [REG-R9] [REG-R18]; the model computes the risk result and credits none of it back. The omission biases the projected *Fondsguthaben* **downward**, the honest direction for a charge demonstration |

Hybrid and guarantee designs — *statisches* and *dynamisches Hybrid*, *Zwei-* and
*Drei-Topf-Hybride*, i-CPPI, *Wertsicherungsfonds* — are described in the product
specification and **deliberately not implemented**: each is a rule for reallocating between a
guaranteed pot and a risky pot along a path, and a deterministic projection has one smooth
path, so the rule either never triggers or triggers on a hand-chosen shock. What would have to
be added is named instead — a multi-scenario asset model, a monthly reallocation rule, a
guaranteed pot accreting at a *Rechnungszins*, a *Wertsicherungsfonds* return model — and that
is a different model. `kapitalwahl` is a fourth switch and changes no cash flow by design:
both routes release the same *Fondsguthaben*, the annuity being published rather than
projected. It is carried because the two tax regimes genuinely differ [R19] [R20] [REG-R41]
[REG-R45] and because take-up is the largest behavioural unknown here; **no take-up rate was
established**, so the base run annuitises.

## Sign convention

`net_cf` is **income positive** — charges in, expenses, commission and the death strain
out — the notes' own orientation and the library-wide sign. `liability_cf` publishes the
same stream outgo-positive, `liability_cf(t) = −net_cf(t)` exactly, and both are
`result_cf()` columns so the identity is verifiable in the frame rather than only in prose.
A Solvency II best estimate of the non-unit liability is `Σ v(t) × liability_cf(t)` over the
relevant risk-free term structure, with the unit liability — the *Fondsguthaben* itself,
backed one-for-one by the *Anlagestock* — added at market value [R15] [REG-R6] [REG-R7].
Nothing here discounts.

`expenses` **excludes commission**: it is the issue expense at `t = 0`, the inflating monthly
maintenance expense, and the per-event expenses of a death, a surrender and an annuitisation.
The *Abschluss-* and *Bestandsprovision* are `commissions`, their own column, and `net_cf`
subtracts each once — the delib convention, and the opposite of the frlib chassis, where
commission sits inside the expense total; taking both at once charges the commission twice.

The issue expense and the maintenance expense are a cost of the contract and not of the slice: each
is multiplied by `stamm_factor()`, 1.0 on the *Stammscheibe* (`slice_kind` = `stamm`) and 0.0 on every
other slice, so they fall once per contract. The per-event expenses and the *Stückkosten* on the fund
stay on each slice. On a contract of one slice, and on every shipped point of the slice `stamm`, the
figures above are unchanged.
The worked example fixes the reading:
`expenses(0) = 200,00 + 4,00 + 0,0113 + 0,2571 = 204,27 €` and
`commissions(0) = 1 800,00 + 3,00 = 1 803,00 €`, together the 2 007,27 € of acquisition and
first-month cash. Expect on a new-business cell a large negative `net_cf` in the inception
month `t = 0` — −1 966,23 € on the anchor, commission and issue expense falling there while
the charge that funds them arrives over sixty months —
then a thin positive margin growing with the fund. On the *Einmalbeitrag* cell the sign
reverses: `t = 0` is **+1 060,45 €**, the 3 250,00 € withheld at inception more than covering
the acquisition cost with no recovery to wait for.

**Result columns of the schema build.** Behind the columns of its statement `result_cf()` carries fourteen more, `res_tariff`, `zzr`, `claims_rider`, `claims_annuity`, `fees_event`, `av_conv`, `av_guard`, `guar_value`, `guar_shortfall`, `surplus_credit`, `kickback_cf`, `guarantee_fee`, `annuity_guar_pp` and `annuity_curr_pp`, the result columns the schema of the result tables gives this product class (`docs/vorbau.md`). All are **zero in every month** and stand outside `net_cf`, `liability_cf` and every check: the model computes none of them yet. The technical notes list them with the quantity each is to hold. One of them is no longer zero everywhere: where a model point states `units_guard_init` above 0, the contract holds that many units of the *Wertsicherungsfonds* at the valuation date, their value `units_guard_init` x `unit_price_guard_init` stands in addition to the *Fondsguthaben* of `fund_units_init` x `unit_price_init`, opens `av_guard`, grows with the fund's net return and is released with the fund on a death, a surrender and at *Rentenbeginn*; the *Garantiestand* still follows the conventional pot alone.

## Naming

Cells follow lifelib's `basiclife/BasicTerm_S` where it has an analogue and
`savings/CashValue_SE` for the account-value vocabulary: `pols_*` for policy counts, `av_*` for
the account value, `*_pp` for per-policy amounts, `*_rate` for rates, `claims(t, kind)` with an
uppercase `kind` string, and `av_pp_at(t, timing)` / `pols_if_at(t, timing)` for the
within-month reads. The technical notes use compact actuarial symbols; the full mapping is in
the `Projection` Space docstring. The chassis is shared with
`frlib/products/assurance_vie_uc/UC_FR_S`, the French *unités de compte* contract, and the
*On `UC_FR_S`* column says where a shared name means the same thing there and where it does
not:

| Notes | Cells | On `UC_FR_S` | Why |
|---|---|---|---|
| `F(t)`, `F_τ(t)` | `av_pp` / `av_pp_at` / `av_at` | names shared, readings differ: there `av_pp(t)` is the **end**-of-month fund (`av_pp_at(t, "BEF_DECR")`), `av_pp_at` names **five** timings, and `av_at` weights by the after-decrement count | The fund at the **start** of the month, at four named points inside it, and weighted by `pols_if`. The timings are the processing order made addressable |
| `u(t)`, `Δu(t)` | `units_pp` / `units_bought_pp` / `units_cancelled_pp` | `units` / `fee_units` / `wd_units` | The state variable and its two movements; delib puts every cancellation in one cells because the identity checking them has no price term |
| `K(t)`, — | `nar_pp` / `death_strain` | `nar` / `plancher_strain` | The *riskiertes Kapital* / the French *garantie plancher* amount at risk, floored at zero in both, and the only part of a death benefit the insurer funds |
| `W(t)`, `A(t)` | `av_releases` / `withdrawals` / `prem_to_av_pp` | same | The unit-side total the benefit-funding identity reconciles against; an owner election, never `claims_wd`, a *Teilentnahme* being no claim; and the *Anlagebeitrag* that buys units |

Three German terms of art keep their German form in the cells names, each naming a quantity
with a statutory definition and no English equivalent that would not mislead:
`beitragssumme()`, the base of the *Höchstzillmersatz* and not "total premiums";
`stornoabzug(t)`, a deduction whose validity conditions are statutory and not a "surrender
charge" — the euro amount retained, with the fraction it is struck at as `stornoabzug_rate()`,
which is the spelling `RV_DE_S` and `Riester_DE_S` use for that rate too; and the three
`rentenfaktor_*()`, euro per 10 000 € and not an annuity factor. Five further cases needed
care:

| Notes | Cells | Why |
|---|---|---|
| `qᴵ(t)`, `q(t)` | `mort_rate_tariff` / `mort_rate`, and their `_mth` forms | Two rates: the unisex blend of the first-order table prices the *Risikobeitrag*, the second-order rate on the policy's own sex produces the claims, and their difference is the *Risikoergebnis*. `mort_rate` is the projection's own decrement, per the library's shared vocabulary |
| `w(t)` | `lapse_rate_base` / `lapse_tax_step` / `lapse_dyn_add` / `lapse_rate` / `lapse_rate_mth` | The library requires an annual `lapse_rate` beside the monthly one; the table rate, the tax multiplier and the dynamic addition are separate cells so each is testable alone |
| `α(t)` | `charge_acq_pp` / `cum_charge_acq_pp` / `zillmer_amount` | The instalment, the ledger and the total the ledger must reach — `check_acq_charge` needs all three |
| `D(t)` | `db_floor_pp` / `db_pp` | The guaranteed floor and what a death actually pays; keeping them apart makes `death_strain` exactly the net amount at risk |
| (expense / commission) | `expense_acq_pp` / `comm_acq_pp`, `expenses` / `commissions` | Two lines, not one. `expenses` is the insurer's own outgo **excluding** commission and `commissions` is the *Abschluss-* and *Bestandsprovision*, which is what those two names mean on every delib model that has a commission to publish |

`sex` drives the price only for the generations 2000, 2005, 2007, 2008 and 2012, whose first-order
rate reads the table of the policy's own sex (`mort_tariff_unisex` 0, decision of the owner,
2026-11-30); from the generation 2013 the tariff is unisex [REG-R34], and the best-estimate death
rate reads the table on the policy's sex in every generation — and `kapitalwahl` drives no
formula, the capital option being a reporting split; but both are exposed as documented
cells rather than dropped, because the notes' model point attribute table lists them.

## Standardizations used

Every entry is **[std]**, and the rationale is what makes it honest.

| Standardization | Value | Rationale |
|---|---|---|
| Acquisition rate, composite, and the *Zuzahlungskosten* | 2.50 % of the *Beitragssumme*; 2.50 % of a *Zuzahlung* | The rate is the *Höchstzillmersatz* — *"Der Zillmersatz darf 25 Promille der Summe aller Prämien nicht überschreiten"*, § 4 Abs. 1 Satz 2 DeckRV [R12] [REG-R16] — and taking **the cap** demonstrates the binding constraint instead of inventing a level. It turns out to be the level one real tariff charges: **2,50 % der kumulierten Anlage** [S15]. The *Zuzahlungskosten* is set equal to it, and on a single premium it is the whole acquisition charge, which is what a real wording does — *"Bei Verträgen gegen Einmalbeitrag und bei Zuzahlungen entnehmen wir alle Abschluss- und Vertriebskosten sofort"* [S2] |
| Premium-based admin `charge_admin_prem_inst` | 4.00 % | Middle of an argued 2 %–10 % range. **6,90 % of each premium observed at one carrier** [S15]; no other carrier level was established |
| Fund-based admin `charge_admin_av_ann` | 0.30 % p.a., taken as `/12` | Middle of an argued 0.10 %–1.20 % range. **0,42 % p.a. of the fund observed at one carrier** [S15]. Divided, not compounded, because a German tariff quotes a nominal monthly charge |
| *Stückkosten* `charge_admin_pp_mth` | 3.00 € per month | Middle of an argued 0–5 € range; **18 € per year — 1,50 €/month — observed at one carrier** [S15], so the composite is the dearer of the two. A euro amount, which is why it consumes a small paid-up fund — and why BaFin warns that a large absolute *Stückkosten* charge makes the *Effektivkosten* vary sharply with premium size [R10] |
| *Stornoabzug*, composite | 0.00 % | § 169 Abs. 5 VVG permits one only where it is *vereinbart*, *beziffert* and *angemessen* and voids any deduction for unamortised acquisition cost [R1] [REG-R36]; zero avoids an unsourced number on a contested clause. **A real one exists and is a flat 150 €, not a percentage** [S2], so both the level and the shape are standardizations. 2.00 % on `std_high` exercises the machinery |
| The three charge variants | `std_netto`, `std_high`, `std_low` | The ends of the argued range plus the commission-free tariff [S18]; the gap to `std_gross` **is** the acquisition load |
| Mortality proxy | the table factory's `dav2008t_proxy`, `a + b × 1.10^x` by sex, ages 0–120, blended 50/50 for the tariff rate | DAV tables are not redistributed [R17] [REG-R48]. Anchored at `q(M, 37) = 0.0012`; the blend at 37, 0,001048, is what the worked example rests on; the 10 % gradient is insured-lives. It stands for **whichever first-order death table the tariff uses** — DAV 2008 T is the modern one, and the one fondsgebundene tariff whose bases could be read prices its *Risikobeiträge* on a unisex order at **65 % of DAV 1994 T** instead [S2] |
| `mort_be_factor` | 0.75, flat, on the table rate of the own sex | Crude, and said to be. Against the unisex tariff rate it leaves a *Risikoergebnis* of about 14 % of the *Risikobeitrag* on a man and about 36 % on a woman, no fixed share [REG-R47] |
| Monthly conversions | mortality `/12`; lapse and return geometric | Charge and decrement must share a split; the lapse and return annual rates are the observables to reproduce |
| Additive mortality loading | `rating_add_permille / 1000` a year, added after every other factor, capped at 1, both bases, *Aufschubzeit* only | The size of a *Risikozuschlag* is an underwriting decision and no level was established; the loading is added to the annual rate before the twelfth so that charge and decrement share the split. Its end month `rating_end_m` is not read by the rule, so point 17 is rated for its whole *Aufschubzeit* — an open point |
| Lapse table, the 40 % cap and the zero final month | 6 / 3 / 2 / 3 % by duration band; `lapse_cap = 40 %`; `lapse_rate_mth(n − 1) = 0` | **No German unit-linked *Stornoquote* exists in this corpus**; the front-loading is inferred from the exit terms [R1] [R2]. The cap stops a dynamic module producing an absurd rate; the zero final month is because a surrender and an annuitisation are then one event |
| Tax-threshold lapse step | ×2.5 for twelve months from `max(13, 62 − issue_age + 1)` | The 12/62 rule is statutory — EStG § 20 Abs. 1 Nr. 6 Satz 2, which names the 60th year of life, raised to the **62nd** by § 52 Abs. 28 *"für Vertragsabschlüsse nach dem 31. Dezember 2011"*, and applying on surrender as well as at maturity [R20] [REG-R45]. It is the strongest single driver of German surrender behaviour; keying it on duration alone fires fourteen years early on the anchor. The ×2.5 magnitude is **[std]**. The 13 and the 62 are the items `tax_step_min_year` and `tax_step_age` of the core file `param_core.csv`, the ×2.5 the row `tax_step_factor` of `param_tariff_type.csv` |
| Fund paths and TER | 5.00 % gross, 0.45 % TER on `base`; `etf`, `zero`, `stress` | Round, clearly-labelled assumptions. **Not forecasts, not PRIIPs scenarios** [R8] [R9] [REG-R32] |
| *Kickback* credited back, and the *Ausgabeaufschlag* | 0.00 % p.a.; fully waived | A passive fund pays no trail. **The two questions this once sidestepped are answered**: insurers do receive rebates out of the fund's *Verwaltungsvergütung* and must test them for *Fehlanreize* and consider passing them back [R10] [R15], and the market pays a weighted mean just over **0,30 % p.a. of the fund**, up to over **1,20 %**, on about a third of new business [R11] — so 0 % models the cheap end of a real flow. Only the PRIIPs treatment of a credited rebate is still open [R7] [R8]. **The *Ausgabeaufschlag* waiver is confirmed**: *"Ausgabeaufschläge und Depotkosten fallen nicht an"*, and units are bought at the *Rücknahmepreis* [S2] |
| Guaranteed *Rentenfaktor* | 25,00 € per 10 000 € at 67, from `10 000/(12 T_eff)` | **Derived arithmetic, not a market observation** — and now measurable against one. The 0 % *Rechnungszins* on DAV 2004 R is confirmed for a fondsgebundene tariff [S2] [S10] [R16]. **The level is not**: at this model's own anchor cell the observed guaranteed factor is **22,91 €** against the shipped 25,00 €, and the observed factor *falls with the deferment* — 25,22 / 24,12 / 22,91 / 21,83 € at 12 / 20 / 30 / 40 years to age 67 — where the shipped table is flat in it [S15]. **Not changed in this pass**: the table, the worked example and the golden tests move together |
| Current *Rentenfaktor* | equal to guaranteed (`std_2026`); +12 % (`rich_current`) | Exercises the `max()` without an unsourced uplift, and makes it visibly bite on one cell. Consumer sources describe real guaranteed factors at 50–70 % of the current one `[unverified]` [R22], so both settings are conservative |
| Expenses and commission (`expenses` excludes commission; `commissions` is its own column) | acquisition commission 2.50 % of `S` + 200,00 € issue; 4,00 €/month at 2 % inflation; renewal 1.5 %; 150 / 50 / 100 € per event | **No German commission scale was established.** The acquisition commission equals the acquisition charge, so the model shows the financing problem the *Höchstzillmersatz* and the five-year spread exist to regulate. `comm_acq_bsum_once` is a flat scalar, so on `std_netto` and `std_low` the assumed commission exceeds the tariff's own charge and those cells carry a projected loss — the flat assumption showing, not a product fact |
| Timing, processing order and the negative-fund safeguards | premium in advance, return, fund charges, *Teilentnahme*, *Risikobeitrag*, deaths before lapses; `min(.., remaining)` on the *Stückkosten* and the *Risikobeitrag* | The *Bewertungsstichtag* lag disappears on a monthly grid; observing the amount at risk before the charge that prices it makes `death_strain` exactly the *riskiertes Kapital*. The floors are safeguards, not tariff terms, and **no shipped model point triggers one** |
| *Beitragsfreistellung* as an election | `pup_m`, no cohort paid-up rate | A cohort rate needs one sub-cohort per paid-up month for a second-order effect; the **[std]** 1 % p.a. is recorded, not implemented, and the omission biases charge income upward |
| Modules off in the base run | `lapse_dyn_beta = 0`, `glide_rule_id = none`, no *Überschuss* credit | Base-run values, so the worked example reproduces with the machinery still there |
| The thirteen model points of the tariff | see the input table above | Configurations, not assumptions — which is why they are the one provenance-exempt file |

The quantities that are **not** standardizations are the acquisition-charge cap, § 4 Abs. 1
Satz 2 DeckRV [R12] [REG-R16], and the five-year spreading, § 169 Abs. 3 VVG — which reaches this
contract through Abs. 4's *"im Übrigen gilt Absatz 3"* and through tariff practice rather than
directly [R1] [R13] [REG-R28]; the *Beitragsverrechnung* order, read verbatim at [S2] § 14
Abs. 1 as well as [S1]; the *Beitragsrückgewähr* shape [S2] § 2 Abs. 7; the
`max(guaranteed, current)` factor rule [S2] § 2 Abs. 2, [S4] [R22]; the *Zeitwert*
*Rückkaufswert*, § 169 Abs. 4, and the conditions on a *Stornoabzug*, Abs. 5 [R1] [REG-R36]; the
survival of the fund-based charges into a *beitragsfrei* contract [R3] [S2] § 14 Abs. 2; the
unisex tariff [REG-R34], now visible in a real *Rechnungsgrundlage* [S2]; and the rule that the
insurer guarantees units and not their value, which VAG § 124 Abs. 2 Satz 2 Nr. 1 and § 125
Abs. 5 make structural [S1] [R15] [REG-R7].

**Three shapes this model implements differently from the one tariff that could be read**, none
of them changed in this pass and all of them recorded so a calibration pass knows where to look:
the acquisition charge falls to zero at `t = 60`, where a real tariff continues a slice of it for
the whole premium term as a percentage [S2] § 18 Abs. 2; the *Stornoabzug* is a percentage of the
fund, where a real one is a flat euro amount [S2] § 17 Abs. 4; and a *Teilentnahme* reduces the
fund but not the *Beitragsrückgewähr* floor, where a real clause reduces both [S2] § 2 Abs. 7.

## Tests

`tests/test_fondsgebundene_rentenversicherung_de.py` asserts the notes' worked example — all
seventeen printed rows of Panel A to the cent and `pols_if` to six decimals, its
`expenses` and `commissions` columns among them, Panel B's benefit
columns, Panel C's per-policy unit side, and every column total at full precision — the notes'
three independent rebuilds (`t = 0` from the tariff alone, `t = 60` at the cliff, the
reduction in yield as a savings account), the four closure identities, the *Einmalbeitrag*
variant's printed table, the four-tariff reduction-in-yield comparison, the seven `check_*()`
identities with their residuals, and **one test per listed modeling pitfall** — eighteen of
them, named for the pitfall they guard. The library-wide house style — layout, docstrings,
naming, the retired-name register, the `check_net_cf` ruling, the `provenance` ruling, the
model point sweep and the round trip — is asserted separately, once, in
`tests/test_model_conventions_de.py`, which owns the only whole-table sweep in the library.

```bash
python -m pytest lifelib/libraries/delib/tests -q
```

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
[R18]: #delib-fondsgebundene_rentenversicherung-r18
[R19]: #delib-fondsgebundene_rentenversicherung-r19
[R2]: #delib-fondsgebundene_rentenversicherung-r2
[R20]: #delib-fondsgebundene_rentenversicherung-r20
[R22]: #delib-fondsgebundene_rentenversicherung-r22
[R3]: #delib-fondsgebundene_rentenversicherung-r3
[R5]: #delib-fondsgebundene_rentenversicherung-r5
[R7]: #delib-fondsgebundene_rentenversicherung-r7
[R8]: #delib-fondsgebundene_rentenversicherung-r8
[R9]: #delib-fondsgebundene_rentenversicherung-r9
[REG-R16]: #delib-reg-r16
[REG-R18]: #delib-reg-r18
[REG-R28]: #delib-reg-r28
[REG-R31]: #delib-reg-r31
[REG-R32]: #delib-reg-r32
[REG-R34]: #delib-reg-r34
[REG-R36]: #delib-reg-r36
[REG-R41]: #delib-reg-r41
[REG-R45]: #delib-reg-r45
[REG-R47]: #delib-reg-r47
[REG-R48]: #delib-reg-r48
[REG-R49]: #delib-reg-r49
[REG-R6]: #delib-reg-r6
[REG-R7]: #delib-reg-r7
[REG-R9]: #delib-reg-r9
[std]: #delib-std
<!-- END generated citation links -->

**The surplus of the annuity in payment.** Under `surplus_use_payout` `rentenzuwachs` the conventional annuity of a contract that annuitises is raised each year on the anniversary of *Rentenbeginn* by `sur_ann_growth` (0.015, `param_tariff_type.csv`) of the guaranteed annuity, compounded: `payout_sur_pp_mth(t) = payout_guar_pp() x ((1 + sur_ann_growth) ** j - 1)`, `j` the completed years of payment, 0 in the first year. The extra annuity is not guaranteed and stands in the column `claims_annuity` beside the guaranteed instalment; the reserve rates the guaranteed annuity alone. Under `bonusrente` the surplus raises the annuity at once by `theta` x `sur_ann_rate` of the guaranteed annuity (`theta` = `sur_ann_theta`, 0.5; `sur_ann_rate`, 0.12), and each year by the growth `(1 + theta x sur_ann_growth)`; this extra annuity is likewise not guaranteed. On `none` and on the use `bonusrente_steigend` no surplus annuity is paid.

**The allotted bonus annuity at Rentenbeginn.** A bonus annuity already allotted from surplus (`bonus_annuity_pp_init`, a yearly amount per policy, 0.0 on every point but those that carry one) is guaranteed and paid from *Rentenbeginn* beside the annuity: `payout_sur_pp() = bonus_annuity_pp_init / 12` a month where the share annuitised is not 0, and the core's instalments take the share. Its capital, the bonus reserve `bonus_capital_ret_pp()` (`bonus_res_pp_init` where that is above 0, else the bonus annuity at the applied *Rentenfaktor*, unaccumulated), is paid as capital to the part not annuitised, through `ret_alloc_strain(t)` beside the capital of the final surplus allotment. The bonus annuity stands in `claims_annuity` and not in the reserve. On `bonus_annuity_pp_init` 0 nothing changes.
