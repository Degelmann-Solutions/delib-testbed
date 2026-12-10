# Implementation Notes

**Status:** Draft, 2026-08-29. Built from
[`products/riester_rente/technical-notes.md`](technical-notes.md); the product it
implements is specified in [`product-spec.md`](product-spec.md); the sources both rest on
are listed in [`sources.md`](sources.md).

> **This is a mechanics demonstration, not a pricing or reserving result.** What is sourced is
> the *statute*: who is *zulageberechtigt* [R7]; the *Grundzulage*, *Kinderzulage* and
> *Berufseinsteiger-Bonus* structure [R9]; the § 86 *Mindesteigenbeitrag* with its 4 % rate,
> 2 100 € ceiling, 60 € *Sockelbeitrag* floor and **proportional** Kürzung [R10]; the ZfA
> payment lag [R11]; the *Beitragserhaltungszusage*, the 30 % *Teilkapitalauszahlung* cap, the
> five-year floor under acquisition-cost spreading and the *Wechselrecht* [R1]; the
> *Kleinbetragsrenten-Abfindung* [R15]; and the consequences of a *Kündigung* [R14]. What is
> **not** sourced is what a carrier chooses. Every statutory citation above was read in the
> canonical XML in the 2026-08-30 provenance pass — this library was drafted with no retrieval
> available at all and re-verified against the primary documents afterwards — but on the carrier
> side that pass found wordings, not levels: **no declared rate, no *Rentenfaktor* level, no charge
> scale representative of the market and no *Stornoquote* was established at any house for any
> year** [S5] [S7] [S8] [S16]. Two *Rechnungszinsen* and one full numbered charge basis are now in
> hand from single tariffs [S4] [S6], and the *Standardizations used* table below says at each row
> where the composite differs from them; one tariff is not a market, so every carrier level here
> stays a **[std]** standardization. The DAV tables the decrements stand in for (DAV 2008 T,
> DAV 2004 R) are the property of the Deutsche Aktuarvereinigung, are not public, and are cited by
> name rather than shipped [REG-R47] [REG-R48] [REG-R49]. Replace the charge, surplus and decrement
> tables with company data before drawing any conclusion from the numbers.

## Run it

```bash
python products/riester_rente/run.py
python products/riester_rente/run.py 11     # the cell on which the guarantee binds
python products/riester_rente/run.py 5      # the cell that commutes rather than annuitising
```
Three lines to the same thing:
```python
import modelx as mx
model = mx.read_model("products/riester_rente/Riester_DE_S")
model.Projection[1].result_cf()
```

`Projection` takes a `point_id`; `Projection[1]` is the worked-example anchor cell — a female
life aged 50 at the 1 January 2027 valuation date, three contract years in force, *Rentenbeginn*
at 67, one child born in 2010. `result_cf()` returns a `DataFrame` indexed by the 0-based
projection **month** `t`, `0 … 851` — `proj_len() = 852` rows — with the fourteen columns of its statement and, behind them, the eleven result columns of the schema build;
`result_cf_annual()` sums it into projection years, which is the view the technical notes
print and the one directly comparable to the annual-step model this replaced; and
`result_acct()` is the **annual state**, where the account, the guarantee accumulator, the
interest credit and the subsidy chain live. `model.doc` describes the product and its two
phases, `model.Projection.doc` maps the notes' symbols to the cells names, and
`model.Data.doc` says what each input file is and what a replacement must preserve.

## Which clock a cells is on, and what the monthly grid buys

The argument says which. **`t` is a projection month** on everything that happens on a date:
the in force and the three decrements, the claims, the expenses, the commission and the
*Rente* instalments. **`k = proj_year(t) = t // 12` is a projection year** on everything the
contract and the AltZertG state per year: the *Eigenbeitrag*, the Zulage and its ZfA lag, the
two charges, the declared rate, both account balances, the *Beitragsgarantie* accumulator and
the conversion. `proj_year(t)` is the only place the two meet.

`mort_rate(t)`, `lapse_rate(t)` and `transfer_rate(t)` are the **annual** rates of the year
the month falls in, and `mort_rate_mth`, `lapse_rate_mth` and `transfer_rate_mth` are the
geometric twelfths the recursion applies, so twelve months compound back to each annual rate
exactly and `pols_if(12k)` is the annual-step model's `pols_if(k)` to the last bit. The whole
accumulation is therefore unchanged: every contribution, both balances, the guarantee
accumulator, the capital at *Rentenbeginn*, the *Garantielücke* and the *Kleinbetragsrente*
verdict are bit-identical on all thirteen model points.

What the finer grid buys is two things. **The *Rente*.** The AltZertG requires a lifelong
**monthly** benefit and the *Rentenfaktor* is quoted in euro a month; the annual-step model
booked twelve instalments together at the start of each payout year on that year's opening
count, which paid a life that died in the first month of a year for the whole of it.
`annuity_month_pp()` is now paid to whoever is alive that month — 92,89 € a month on the
anchor — which takes **375,82 €** off its annuity outgo and 556,84 € off model point 12's,
whose *Rentengarantiezeit* is zero and whose count therefore falls from the first instalment.
The guarantee window itself becomes `12m` instalments. **And the split of the exits.** In the
annual model the three accumulation decrements ran in sequence at one year end — mortality
first on the whole cohort, then surrender on its survivors, then transfer on what two
decrements had already thinned. Month by month they **compete**, which moves 5,62 € off the
anchor's death outgo and 2,64 € off its surrender outgo and puts 8,30 € onto its transfers (at
the former `mort_be_factor` 0.80, on the mortality files read before the switch to the table
factory), while the survivorship at every anniversary is unchanged.
Expenses fall 11,72 € (at the same former basis) for the
related reason that a policy exiting in the fourth month of a contract year now bears four
twelfths of that year's maintenance rather than all of it.

The per-policy expenses are **once per contract**, so they fall on the *Stammscheibe* only: the
fixed acquisition expense `expense_acq_pp_once` and the two maintenance expenses
`expense_admin_pp_ann` and `expense_annuity_pp_ann` are each multiplied by `stamm_factor()`, which
is 1.0 where `is_stamm_slice()` holds and 0.0 on every other slice (a *Dynamik*, a *Zuzahlung*, a
*Nachversicherung* or another). The part of the acquisition expense on the *Beitragssumme*, the
settlement expense `expense_claim_pp_once` and the administration charge `charge_admin_pp_ann` stay
on every slice. On every contract of one slice the factor is 1, so the anchor and the other
single-slice points are unchanged; the shipped second-slice schema point (`dynamik`) loses its
per-policy expenses, and that is the rule.

What the grid deliberately does **not** change is the contribution. The *Ratenzuschlag* is
how a German tariff prices a fractionated payment mode — it loads the **amount**, not the
contribution year — so `prem_due(t)` puts the whole year's *Eigenbeitrag* in the first month
of a projection year whatever `prem_freq` says. The Zulage is not fractionated at all: the
ZfA pays the provider once a year, and it lands in the same month.

**The state of the months in the year grid.** The contribution is credited once a year, but the core keeps the premium state month by month (`prem_status_mth`). `eigenbeitrag_pp(k)` reads it through the core's `prem_flow_share_y(k)`: the agreed own contribution `eigenbeitrag_sched_pp(k)` times the share of the year's instalments, by the frequency, that fall due in a month in which the contribution flows, plus the back payment of the year `prem_back_paid_pp(k)`, an amount of *Eigenbeitrag* before the *Ratenzuschlag*, 0.0 until a rule pays deferred instalments back; the unsubsidised contribution paid, `contrib_extra_paid_pp(k)`, is `contrib_extra_pp` times the same share. A *Stundung* or a *Beitragspause* of three months leaves nine twelfths of a monthly payer's year and takes the year of an annual payer where it holds in the first month; a *Beitragsfreistellung* or another state that holds over the year gives 0, as the first month did before. The paid amounts still fall whole in the first month of the year, and everything that hangs on the paid contribution reads them: the *Sparbeitrag* and the charges on the contribution, the *Beitragsgarantie* and the two pools, `premiums`, the renewal commission, and the § 86 Kürzung, which cuts the Zulage of the year in the proportion the paid contribution falls below the *Mindesteigenbeitrag*. The *Mindesteigenbeitrag* `mindesteigenbeitrag_pp(k)` and the *Beitragssumme* are agreed amounts and read no state (`docs/core.md`, "The status and the phases", "How a rule uses the form", rule 4).

## The Zulage is a contribution, and it arrives a year late

The *Zulage* is paid by the *Zentrale Zulagenstelle für Altersvermögen* to the **provider**,
credited to the contract, counted in the *Beitragsgarantie*, invested, and taxed at the end
like any other contribution [R8] [R11]; it never reaches the saver's bank account. So `zulagen`
is a positive income column of `result_cf()`, published **beside** `premiums` and never folded
into it: on model point 5 the state pays 1 906,96 € against the saver's 604,42 € over the whole
projection — 76 % of the contribution — and a statement that netted the two could not say so.

Three cells carry the subsidy and they are three different amounts, 175,00 €, 175,00 € and
475,00 € on the anchor at `k = 2`: `zulage_entitlement_pp(k)`, the full § 84/85 entitlement of
contribution year `k` [R9]; `zulage_granted_pp(k)`, the same after the § 86 **proportional**
Kürzung [R10]; and `zulage_pp(k)`, the cash **credited** in `k`, which is
`zulage_granted_pp(k − 1)` because the ZfA pays in arrear [R11]. All three are annual, and the
monthly grid gives the payment a **month** rather than a different lag.

**There are two lags and they are different lags.** `income_ref(k)` looks back one *calendar*
year, because § 86 strikes the minimum on the previous year's earnings; `zulage_pp(k)` looks
back one *projection* year, because the ZfA pays in arrear. One offset applied twice
reproduces neither. The consequence is in the anchor's frame: between `k = 2` and `k = 3`
`zulagen` falls from 454,35 € to 164,49 € while `premiums` **rises** from 1 504,48 € to
1 511,25 €, because the § 86 minimum is 4 % of income *less the entitlement* — a Zulage that
stops is a contribution the saver must make good.

`zulage_pp(k_conv())` is **not** zero: contributions stop at `k_conv() − 1` and the Zulage they
earned lands in the conversion year — 130,25 € on the anchor at `k = 17`, in month 204 — where it is
credited, guaranteed and converted before the guarantee is tested. `check_zulage_lag()` pins
all three cases. The § 10a *Sonderausgabenabzug* and the *Günstigerprüfung* top-up have **no
cells and no column** [R6]: only the Zulage reaches the policy, the § 10a advantage being a
personal tax refund, and modelling it here would credit the contract with money that never
arrives.

## The 100 % Beitragsgarantie, and the one moment it is tested

`guar_pp(k)` accumulates **contributions** — the *Eigenbeitrag*, the Zulagen credited, and any
unsubsidised contribution — less the biometric carve-out, and never accrues interest, the
*Beitragserhaltungszusage* being nominal [R1]. It is annual, like the contributions it counts:

```
G(k+1) = G(k) + E(k) + Z(k) + contrib_extra_pp − κ(k)
κ(k)   = min(rider_prem_pp, 0.20 · (E + Z + extra + rider))
```

It counts Zulagen **credited**, in the year they are credited, not entitlements in the year
they are earned; it counts **unsubsidised** contributions, because the undertaking is on the
*Altersvorsorgebeiträge* paid in and does not distinguish the tax pools [R1] — on model
point 8 it steps by 3 000,00 € a year against an entitlement stuck at 175,00 €; and the
carve-out is **capped**, so model point 9's 400,00 € rider premium on a 1 200,00 €
contribution carves out `0.20 × 1 200,00 = 240,00 €` and no more [REG-R43].

**The guarantee is tested exactly once, at `k_conv()`**, where `capital_conv_pp()` is
`max(account_conv_pp(), guar_pp(k_conv() + 1))`. On model point 11 — a seven-year deferral on
the `low` declared-rate path — the account reaches 20 481,72 € against a 21 000,00 € guarantee,
so **`garantieluecke_conv_pp() = 518,28 €`**, 2,5 % of the capital, funded out of the insurer's
own resources: the product's signature output, and a Riester model on which it is never
positive has demonstrated nothing.

`garantieluecke_pp(k)` is published at every `k` and is a **diagnostic**: the anchor opens
358,94 € under water, peaks at 567,69 € and closes at `k = 6`, the normal state of a charged
contract. `db_pp`, `cv_pp` and `transfer_value_pp` are deliberately **not** floored at it —
the guarantee is a promise about *Rentenbeginn*, not about a policy that leaves before it.
Whether the *Schlussüberschussanteil* and *Bewertungsreserven* share may close a shortfall is
still unsettled (gap 9) — AltZertG § 1 Abs. 5 puts all three inside the *gebildetes Kapital*
for a **transfer**, and the guarantee clause of § 1 Abs. 1 Satz 1 Nr. 3 names no components at
all, so the retrieved documents are silent rather than contrary. Counting them, as
`account_conv_pp()` does, is the provider-favourable reading, and on the anchor's own deferral at the `low` rate that choice is the difference
between a *Garantielücke* of zero and one of 506,56 €.

## The account is two balances and one credited rate

`dk_pp` is the *Deckungskapital*, `surplus_acct_pp` the *Überschussguthaben*, `av_total_pp` their
sum. All three are annual — one contribution, two charges and one interest credit a year — and
the split is **guarantee accounting, not two investment strategies**: the whole account
grows at the declared `j(k)` and `D` is carved out of it as the part `i` guarantees.

```
int_guar_pp(k)     = i · (D(k) + S(k))
int_surplus_pp(k)  = (j(k) − i) · (D(k) + S(k)) + j(k) · U(k)
int_credited_pp(k) = j(k) · (D(k) + S(k) + U(k))      exactly
```

**`j` already includes `i`** [REG-R53]. Adding the declared rate to the guaranteed one is the
German arithmetic error this arrangement makes impossible; setting `j = i` collapses the
*Deckungskapital* leg of `int_surplus_pp` to zero, which is the check that they are not being
added. `int_credited` is **reported, not summed into `net_cf`**:
it moves money inside the account, not across the insurer's boundary, and on the anchor it
totals 7 436,12 € — adding it would report the cell's undiscounted deficit as 5 768,57 € instead
of 13 204,69 €. On the monthly grid it is not a `result_cf()` column at all: it moves once a
year, like the two balances it moves between, so it sits in `result_acct()` with them.

**Premium arrears** (*Beitragsrückstand*). The model point's `arrears_pp_init` is the premium owed per
policy at the valuation date. It is set off once against the opening *Deckungskapital*:
`av_open_pp()` = `max(0, av_pp_init − arrears_pp_init() + manual_adj_pp_init())`, and `dk_pp(0)` returns it, in any
premium state [§ 165 Abs. 3 VVG]. The *Überschussguthaben*, the guarantee accumulator `guar_pp_init` and the Zulagen
are not reduced, so a reduced account can end below the guarantee, which the *Garantielücke* then shows. Neutral
value `0.0` changes nothing; point 19 carries 100 EUR and its result changes by design. No `check_` cell
changes.

**Manual correction** (*Altlast der Bestandsführung*). The model point's `manual_adj_pp_init` is a hand-booked
correction of the contract value per policy, positive or negative. It is credited to the account per contract
at the valuation date, in the same `av_open_pp()` as the arrears, so it enters `dk_pp(0)` and every benefit
follows the account, as the *Deckungskapital* of the Kapitallebensversicherung takes its correction. Neutral
value `0.0` changes nothing and raises no error; point 19 carries a positive correction and its result changes
by design. No `check_` cell changes.

## Charges, and a *Sparbeitrag* that can go negative

The AltZertG requires acquisition costs to be spread over **at least five years** [R1] — a
tighter cap on *Zillmerung* than anything the VVG imposes on a Schicht-3 contract. So
`acq_charge_pp(k)` is one fifth of `charge_acq_bsum_once × beitragssumme` in contract years 1 to 5
and zero after. `charge_acq_bsum_once` is read per generation through `param_keyed.csv`: 0,040 for
the generations 2002, 2004, 2005, 2006, 2007 and 2012, which lies above the 25 ‰ *Höchstzillmersatz*
by the owner's decision of 2026-11-30, and 0,025 (the tariff type's value) for 2015, 2017 and 2022.
On a point with `sales_channel` = `makler` that is not a *Nettotarif*, the rate is instead
`charge_acq_makler_bsum_once` = 0,040 in every generation, a row of `param_tariff_type.csv` read
through `param` by `alpha_rate()`, the generation's rows of `param_keyed.csv` not applying to it.
On a point with `sales_channel` = `direkt` that is not a *Nettotarif*, the rate is **0**: no
acquisition charge at all, read through `alpha_rate()` (see the administration charge below).
On a *Nettotarif* (`is_net_tariff()`) the rate is **0** on every sales channel and in every
generation: no acquisition charge, no *Zillmerung*, no instalment. On the anchor, which is generation 2022, 168,00 € at
`k = 0` and `k = 1` and nothing from `k = 2`.
The same channel sets the commissions, a task of the Vertriebsweg makler [std]: on a `makler` point that is
not a *Nettotarif* the initial commission is `comm_acq_bsum_makler` = 0,040 of the *Beitragssumme* in every
generation, read by `comm_init_rate()`, and the renewal commission is `comm_renew_makler` = 0,010 of the
contributions credited, Zulagen included, in place of `comm_renew_prem_inst` = 0,015, read by `comm_renew()`.
Both are rows of `param_tariff_type.csv`. On a *Nettotarif* neither the initial nor the renewal commission is
paid on any channel or generation (both 0, `comm_init_rate()` and `comm_renew()`). On a `direkt` point that
is not a *Nettotarif*, neither the initial nor the renewal commission is paid either (both 0); the `standard`
channel is unchanged. The account's acquisition charge above is not touched by it.
It never appears in `result_cf()`, being a deduction *before* the account, but 168,00 € of the
488,90 € rise in the *Sparbeitrag* between `k = 1` and `k = 2` is the charge ending rather
than the contribution rising.

**An open acquisition cost of the in-force book.** A model point may carry an acquisition cost still
open at the valuation date: `acq_open_pp_init` (per policy) and `acq_m_left_init` (months). Where the
open amount is above 0 it replaces the duration-derived instalments still to come. From 1 January 2027 it
is amortised in equal monthly parts over the months, and `acq_charge_pp(k)` returns in each projection
year the sum of the parts that fall in it (`acq_open_charge_pp(k)`), stopping at *Rentenbeginn*; what is
still open then lapses. The instalment is taken from the account in years without a contribution too.
Where the open amount is above 0 and the months are 0 the model refuses the point with an error naming
both columns. On the neutral value 0 nothing changes and no error is raised.

The charge runs **whether or not contributions are paid**: on model point 10, *beitragsfrei*
from `k = 3`, `prem_to_av_pp(3) = 175,00 − 168,00 − 19,00 = −12,00 €` and the
*Deckungskapital* falls — the cost-spreading rule, not a modelling artefact, and the reason
`prem_to_av_pp` is documented as possibly negative rather than clamped at zero.

The *Ratenzuschlag* is a **charge and never a credit**: the saver pays `E(k) × φ`, only `E(k)`
reaches the *Sparbeitrag* base and the guarantee, `contrib_total_pp` is the cash **received**
and so carries the loading, and `admin_charge_pp` deducts it straight back out while striking
its percentage on the **unloaded** `E + Z + extra`. Deducting it in both places — which the
notes' drafted `S = C − K_a − K_v` with an unloaded `C` did — makes the *Sparbeitrag* fall with
the payment frequency, the opposite of the product fact.

On a point with `sales_channel` = `direkt` that is not a *Nettotarif*, the percentage rate of
`admin_charge_pp` is `charge_admin_prem_inst` + `acq_run_prem_direkt` = 4,0 % + 2,5 points = 6,5 %
on the same base (`E + Z + extra`, Zulagen included), read through `param`. The fixed charge
`charge_admin_pp_ann` and the *Ratenzuschlag* are unchanged. The `direkt` channel carries no acquisition
charge and pays no commission; its cost sits in the administration rate instead. A *Nettotarif*
keeps the 4,0 %.

It is also why the contribution keeps the **annual** grid on a monthly frame. φ prices a
fractionated mode by loading the amount rather than by moving the contribution year, so
`prem_due(t)` puts the whole year's *Eigenbeitrag* in the first month of a projection year
whatever `prem_freq` says; splitting the cash into instalments *and* keeping φ would charge
for the deferral twice. The Zulage is not fractionated at all — the ZfA pays the provider once
a year — so it lands in the same month.

**An agreed change of the payment frequency** (`change_m`, `prem_freq_next`) is read by the product's
hook `prem_freq_changes()`, which returns `((change_m(), prem_freq_next()),)` where a change is agreed
and `()` where it is not, and the core's `event_value` applies it from the change's month on. The
loading of year `k` is `prem_freq_load_mth(12 k)`, the loading of the frequency in the first month of
the year, so `eigenbeitrag_paid_pp(k) = eigenbeitrag_pp(k) · prem_freq_load_mth(12 k)` and the
administration charge deducts `eigenbeitrag_pp(k) · (prem_freq_load_mth(12 k) − 1)`. The two cells read
the same month, so the loading is a charge taken once: `premiums` rises by the new `E(k)(φ − 1)` and
`prem_to_av_pp`, the guarantee and the benefits do not move. Where no change is agreed both cells equal
the constant `prem_freq_load()`, and a change whose month lies before the valuation date acts in no
month.

**An agreed premium adjustment** (`prem_adj_m`, `prem_adj_factor`) is read by the product's cell
`prem_adj_factor_k(k)`, which is `prem_adj_factor_agreed()` where `event_in_effect(prem_adj_m(), 12 k)`
holds and 1.0 otherwise. It multiplies the agreed own contribution `eigenbeitrag_sched_pp(k)` on both
forms (`contrib_fixed_pp()` and `contrib_ratio() · mindesteigenbeitrag_pp(k)`), so `eigenbeitrag_pp(k)`,
and with it the paid contribution, the Zulage's § 86 Kürzung, the *Sparbeitrag*, the charges and the
*Beitragsgarantie*, follows the adjusted amount from the first contribution year whose first month lies
on or after `prem_adj_m`. The minimum `mindesteigenbeitrag_pp(k)` and the unsubsidised contribution are
not adjusted; the minimum and the *Förderhöchstbetrag* are not checked. On `prem_adj_m` 0, or an event
month before the valuation date, the factor is 1.0 and nothing changes.

A Zulage that reaches the contract later than the ZfA lag, because it is applied for late, is the model point's column `zulage_delay_extra_m`, whole months. Only `zulage_lag_mth()` reads it: the lag becomes `zulage_lag_mth() = zulage_lag_m + zulage_delay_extra_m`, and `zulage_lag_y()`, `zulage_lag_mth_in_year()`, `zulage_pp(k)`, `zulagen(t)` and `check_zulage_lag_resid(k)` follow it. The Zulage owed at the valuation date (`zulage_init_pp`) is credited one projection year later for each whole year of delay, and a Zulage that would land after the conversion year is dropped, as a lag of two years or more already drops the last contribution year's (`docs/core.md`, "The Zulage of the Riester-Rente", rule 1). The annual account still credits the Zulage at the start of its projection year, so the months of delay carry no interest of their own. The neutral value `0` changes nothing and raises no error; a negative value raises `ValueError` naming the column. Schema point 23 states 12 and therefore carries the longer lag. No check cell is changed.

## Conversion: the *Rentenfaktor*, the lump sum and the *Kleinbetragsrente*

```
ä    = Σ_{k ≥ 0} v^k · k p(x(T)) − 11/24        first-order basis: unisex blend (own sex for 2002, 2004, 2005), factor 1.00
R_c  = (1 − rentenfaktor_margin) · 10 000 / (12 · ä)
R    = max(R_g, R_c)
```

On the anchor `ä = 24,78315099` at age 67 in calendar **2044** — the basis is generational, read
at the birth year 1977, so the conversion happens on its own conversion year's mortality, and
unisex, `k p` running on `0.45 · q_M + 0.55 · q_F` of the table factory's `dav2004r_proxy` to its
closing age 120 — and `R_c = 23,537497`, **below** the guaranteed `R_g = 29,00`, so the guaranteed
factor applies, on every model point. The two are
independent, one a contract term struck at inception and the other a function of the annuitant
table, and the model states which is authoritative rather than leaving it to be inferred. The
whole payout loading sits in `rentenfaktor_margin` (30 % **[std]**) rather than being split
between the factor and each instalment, which would double-count; payout administration is an
explicit `expense_annuity_pp_ann` flow instead. `check_conversion()` asserts
`rentenfaktor_curr() · 12 · ann_factor() = (1 − rentenfaktor_margin) · 10 000` on every model
point, whether or not the current factor applies. `teilkapital_pp()` is the elected share
clamped at the statutory 30 % [R1]: 13 726,91 € on the anchor, leaving 32 029,47 € to annuitise
at 92,885458 € a month.

**The *Kleinbetragsrente* commutation is computed, not assumed.** `is_kleinbetrag()` tests
the annuity the model has actually produced, so the commutation rate on a book is an
**output** — which, given how much of the German book runs at the *Sockelbeitrag*, is the
right way round. **Two of the three standardizations inside it were contradicted by documents
read on 2026-08-30.** The threshold is **1,5 %** of the monthly *Bezugsgröße*, § 93 Abs. 3 Satz 2
Nr. 1 EStG [R15] — **59,33 €** on the 2026 *Bezugsgröße* of 3 955,00 € (SVBezGrV 2026 § 1); the
model implemented 39,55 € until the acceptance of 2026-11-09 and implements 59,33 € since, which
makes model points 7, 9 and 11 commute beside 4, 5, 10 and 13. And the test is applied to the
annuity payable **after** the elected lump sum, where the GDV model wording says "Eine Abfindung
erfolgt nicht, wenn die Leistung nur aufgrund einer Teilkapitalauszahlung … auf eine
Kleinbetragsrente sinkt" [S2], so it belongs **before** it (gap 7). That error is left as it is:
it makes the model commute **more** than the wording allows — model point 11 commutes on the
42,63 € its capital buys after the lump sum, where the whole capital would buy 60,90 € — and
correcting it moves the worked example and the golden tests. The third
standardization stands: the threshold is held **flat in nominal terms** while the *Bezugsgröße*
is reset annually, which on a long deferral **understates** the commutation rate further. What
the documents **confirm** is that commutation is the **provider's option**, which is how the
model exercises it [S2] [S4]. Model points 4, 5, 7, 9, 10, 11 and 13
commute. A commuted contract pays `claims_commutation` and **no** `claims_lumpsum` and **no**
`claims_annuity` — an *Abfindung* is the whole capital in one payment — and `pols_if` is zero
from `t_conv() + 1` because it discharges the contract outright. The verdict is unchanged by
the monthly grid on every one of the thirteen points, the capital it tests being an annual
quantity struck at *Rentenbeginn*.

## The payout phase, and the *Rentengarantiezeit*

The projection does not stop at *Rentenbeginn*: the account is extinguished there and the
lifelong *Leibrente* runs to age 120, `omega_age() − 1`, on the **second-order** generational annuitant
basis of the insured's own sex, because a model that stopped at conversion would not have modelled the benefit the
AltZertG requires [R1]. **The *Rente* is paid one instalment a month**, which is what the
AltZertG requires and what the *Rentenfaktor* quotes: `annuity_month_pp() = 92,885458 €` on the
anchor, paid in advance from `t = t_conv() = 204` to whoever `pols_annuity_pay(t)` says is
paid. `annuity_pp(k)` is the annual reporting figure the twelve sum to and is nobody's payment.

The *Rentengarantiezeit* changes **who is paid**, never **how much**: `pols_annuity_pay(t)` is
`pols_conv()` while `t − t_conv() < 12 · rentengarantie_years()` — **120 instalments** on the
anchor, `t = 204 … 323` — and `pols_if(t)` afterwards, and `annuity_pp(k)` does not read
`rentengarantie_years()` at all.

| k | 17 | 18 | … | 26 | 27 | 28 |
|---|---|---|---|---|---|---|
| `pols_if` | 0.744292 | 0.742406 | … | 0.720853 | 0.716977 | 0.712623 |
| `pols_annuity_pay` | 0.744292 | 0.744292 | … | 0.744292 | 0.716977 | 0.712623 |
| `claims_annuity` | 829,61 | 829,61 | … | 829,61 | 796,93 | 791,80 |

`claims_annuity` is **exactly 829,61 € in each of those ten years** although 3 % of the
annuitants have died — and those ten years are the annual-step model's **to the cent**, because
inside the guarantee window the count is fixed and twelve monthly instalments on a fixed count
are one annual payment on it. It is the years **after** the window that the finer grid moves:
796,93 € against 799,16 € at `k = 27`, because the instalment now stops with the month of death
rather than being paid for the whole year of it. Over the anchor's payout phase that is
**375,82 €**; on model point 12, which carries no guarantee period at all and so has a falling
count from the first instalment, it is 556,84 €. The approximation the annual grid needed —
twelve instalments in one amount at the start of the payout year, overstating by roughly
`½ · q(x) · 12R` for a life dying during the year — is gone, and the *level* was always right,
the factor carrying the Woolhouse `−11/24` correction.

### An agreed extension of the deferment

Where `extend_m` (the policy month from which the extension holds, 0 for never) and `extend_term_m`
(its months) are both above 0, and the extension acts before the agreed *Rentenbeginn*, the hook
`payout_start_mth()` adds the core's `deferment_extension_m()` to the months `12 · (ret_age −
issue_age)`. `k_conv()`, `t_conv()`, the phases `is_accum` and `is_payout`, the conversion and the
*Rentenfaktor* all follow the later start. On the neutral values, or where the extension is past or
not before the start, `deferment_extension_m()` is 0 and nothing changes. Model point 20 carries a
60-month extension, so its conversion moves from projection year 43 to 48. The full rule and its
pitfalls are in `technical-notes.md`, "Conversion at *Rentenbeginn*".

### A shifted start and the guaranteed factor

Where `ret_shift_m` moves the annuity's start (or a call in the *Abrufphase* takes its place), the
core's `ret_start_mth()` differs from the agreed `payout_start_mth()`. The product's `rf_guar_pp()`
then converts the stated guaranteed factor from the agreed start to the actual one:
`rf_guar_pp · annuity_pv(agreed, "annuity") / annuity_pv(actual, "annuity")`. The current factor
`rf_curr()` is unchanged. On the neutral values, or in payment, or with no start, the column's value
stands. The override is listed in `technical-notes.md`, "The guaranteed factor at a shifted
*Rentenbeginn*".

### An agreed transfer in

Where `transfer_in_m` (the policy month of the transfer, counted from 1, 0 for never) acts, `event_acts(transfer_in_m())`, and `transfer_in_amount` (the capital per policy) is above 0.0, the product's `account_move_columns()` appends two entries behind the core's pot and subsidy entries: the capital goes into the *Deckungskapital* `dk` at the start of the projection year `transfer_in_year()`, in which the event month falls or, inside a year, the next one, paid into the column `transfer_in` and moving the *Beitragsgarantie*; and it is recorded in the subsidised pool `pool_gefoerdert` without column or guarantee effect. `transfer_in_pp(k)` carries the amount in that year. No charge, no contribution and no Zulage follows from it; an event at or after *Rentenbeginn* acts in no month and raises no error. On the neutral values nothing changes. The full rule is in `technical-notes.md`, "The agreed transfer in".

### An agreed withdrawal of capital

Where `wd_m` (the policy month of the withdrawal, counted from 1, 0 for never) acts, `event_acts(wd_m())`, and `wd_amount` (the amount per policy) is above 0.0, the product's `account_move_columns()` appends two entries behind the transfer in: the amount leaves the *Deckungskapital* `dk` at the end of the projection year that contains the event month, after that year's interest, limited to the account at that point, and it moves the *Beitragsgarantie* from the following year on; it is paid into the column `wd_column()`, which is `claims_va` for the kind `wd_kind` `versorgungsausgleich` and `claims_partial` for `eigenheim` and `none`. The subsidised pool `pool_gefoerdert` is reduced by the same amount without column or guarantee effect. No Zulage is reclaimed and no charge falls on the amount. A withdrawal at or after *Rentenbeginn* has no effect. On the neutral values nothing changes. The full rule is in `technical-notes.md`, "The agreed withdrawal of capital".

### An agreed repayment of withdrawn capital

Where `wd_repay_m` (the policy month in which capital withdrawn for the home is paid back, counted from 1, 0 for never) acts, `event_acts(wd_repay_m())`, and `wd_repay_amount` (the amount per policy) is above 0.0, the product's `account_move_columns()` appends two entries behind the withdrawal: the amount enters the *Deckungskapital* `dk` at the start of the projection year that contains the event month, or, inside a year, the next one, paid into the column `premiums` as a payment in and moving the *Beitragsgarantie* from the following year on; it is recorded in the subsidised pool `pool_gefoerdert` without column or guarantee effect. `wd_repay_pp(k)` carries the amount in that year. It is not a contribution: no Zulage, no charge and no *Mindesteigenbeitrag* follows from it, and a repayment at or after *Rentenbeginn* acts in no month and raises no error. On the neutral values nothing changes. The full rule is in `technical-notes.md`, "The agreed repayment of withdrawn capital".

### An agreed Zuzahlung

Where `topup_m` (the policy month of the additional payment, counted from 1, 0 for never) acts, `event_acts(topup_m())`, and `topup_amount` (the amount per policy) is above 0.0, the product's `account_move_columns()` appends three entries behind the repayment: the amount enters the *Deckungskapital* `dk` at the start of the projection year `topup_year()` that contains the event month, or, inside a year, the next one, paid into the column `premiums` as a payment in and moving the *Beitragsgarantie* from the following year on; it is recorded in the unsubsidised pool `pool_ungefoerdert` without column or guarantee effect; and the administration charge `charge_admin_prem_inst` of the amount is taken out of `dk` in the same month, without column or guarantee effect. No acquisition charge applies, and no contribution, Zulage or *Mindesteigenbeitrag* follows from it. A *Zuzahlung* at or after *Rentenbeginn* acts in no month and raises no error. On the neutral values nothing changes. The full rule is in `technical-notes.md`, "The agreed Zuzahlung".

### An agreed transfer out

Where `transfer_out_m` (the policy month of the transfer out, counted from 1, 0 for never) acts, `event_acts(transfer_out_m())`, and `transfer_allowed` is 1, the product's `exit_other_columns()` holds one further exit: in the month `transfer_out_m` falls in, `transfer_out_rate(t)` is 1.0 and the whole in-force cohort of the model point leaves at the end of that month, beside its deaths and lapses. Each exit is paid its transfer value `transfer_out_pp(t)`, the account of the year less the flat charge, with no *Stornoabzug*, into the column `transfer_out`; `claims_transfer` stays the product's own *Anbieterwechsel* decrement. Where `transfer_allowed` is 0 the transfer is not made, and an event before the valuation date or at 0 acts in no month. On the neutral values nothing changes. The rule has an open point, that the same month's `pols_transfer` is not taken out of the count, so the count after the event month is below 0 by it; `technical-notes.md`, "The agreed transfer out", states it and the one change that closes it.

## Four exits, and why a transfer is not a surrender

| Cells | Decrement | Benefit | Charge retained |
|---|---|---|---|
| `pols_death(t)` | `q_mth(t)` | `db_pp(k) = A(k + 1)`, gross, plus the pro-rata terminal bonus `term_bonus_exit_pp(k)` where `term_bonus_pp_init` is above 0, plus the bonus reserve `bonus_capital_exit_pp(k)` where `bonus_annuity_pp_init` is above 0 | none |
| `pols_lapse(t)` | `w_mth(t)` on the survivors of the month's mortality | `cv_pp(k) = 0.98 · A(k + 1)`, plus the pro-rata terminal bonus `term_bonus_exit_pp(k)` where `term_bonus_pp_init` is above 0, plus the bonus reserve `bonus_capital_exit_pp(k)` where `bonus_annuity_pp_init` is above 0, both of which take no *Stornoabzug* | the 2 % *Stornoabzug* on `cv_pp` only |
| `pols_transfer(t)` | `θ_mth(t)` on the survivors of both | `max(0, A(k + 1) − 50,00 €)` | the flat 50,00 € |
| the commuted cohort at `t_conv()` | — | `commutation_pp()`, the whole capital | none |

The decrement takes a **month** and the benefit an annual **year**: every exit of contract year
`k` releases the same end-of-year account value, which is where the account is struck, so the
month decides when a benefit is paid and not how much — and a contract year's exits release
exactly what the annual-step model released. The three rates now **compete** month by month,
where the annual model ran them in sequence at one year end, which moves 5,62 € off the
anchor's death outgo and 2,64 € off its surrender outgo onto 8,30 € of transfers (at the former
`mort_be_factor` 0.80, on the mortality files read before the switch to the table factory).

A *Kündigung* and an *Anbieterwechsel* are **separate decrements, not two spellings of one**. The
transfer pays the full account less a flat charge with no *Stornoabzug* and carries none of the
*schädliche Verwendung* consequences a surrender does [R1] [R14], so `transfer_rate` sits
**above** `lapse_rate` at every duration: over the anchor's projection 11,38 % of the cohort
transfers out against 7,58 % that surrenders. Collapsing the two would apply a percentage charge
where a flat one belongs and would attribute a repayment of every Zulage and every § 10a relief
to an exit that has none. `exit_charge_pp(t)` is the residue that makes the account roll forward
exactly — 0,12 € in the anchor's first month and 1,48 € over its first contract year, because
the account an exiting policy releases either
leaves as a benefit or stays with the insurer; dropping it leaves exactly that residual in
`check_av_roll_fwd_resid(0)`, the usual way the identity fails.

*Beitragsfreistellung* is **not** a decrement. It is the book's dominant exit [R25] and a
**state change**: `pols_if` is continuous across it, the account keeps rolling, the guarantee
accumulator freezes once the last Zulage has landed, the Zulage stream stops. It is a
per-model-point switch (`pup_m`, read as `bfs_year()`) rather than a rate, because a paid-up policy and a
premium-paying one have different account values and different guarantee accumulators from the
moment they diverge, and a scalar projection cannot carry two of each without doubling every
recursion. Model point 10 shows the mechanic on one policy; a book projection needs the cohort
split, and the notes say so under *Key sensitivities*.

An agreed reinstatement (`reinstate_m`, read by the core as `reinstate_m()`) ends the premium-free state again: the product's override of the core's hook `reinstate_start_mth()` returns the month of the agreed reinstatement, the core's `prem_status_mth` turns the contract `paying` from it, and the contributions, the Zulage and the guarantee resume from the first projection year that begins in or after that month, with no amount paid back for the premium-free years. Where no reinstatement is agreed, or the event lies in the past or behind the frame, nothing changes (`technical-notes.md`, "The agreed reinstatement").

## Inputs are external files

The seven input CSVs live **in this directory**, beside `run.py` — not inside the model
folder; beside them lie the three files of the schema of the model points, `schema_columns.csv`, `schema_values.csv` and `schema_neutral.csv`, the first two read by the core by their fixed names, the third read by no cell (`docs/core.md`, "The schema of the model points"). `Riester_DE_S/` holds nothing but formulas, and no mortality file is among the inputs: the
death rates come from the core's table factory (below):

```
products/riester_rente/
  model_point_table.csv  lapse_table.csv                <- inputs live here
  zulage_schedule.csv  income_schedule.csv
  surplus_scenario.csv  prem_freq_table.csv  param_tariff_type.csv
  run.py  model.md  product-spec.md  technical-notes.md  sources.md
  Riester_DE_S/                <- formulas only
    __init__.py  _system.json
    Data/__init__.py            (reads the CSVs, once per model)
    Projection/__init__.py      (the by-policy projection)
```

This follows lifelib's `annuallife/TradLife_A`, which keeps its inputs beside the model and
reads them at run time — the opposite of `basiclife/BasicTerm_S`, which stores them *inside*
the model through modelx's IOSpec machinery, hence no `_data/` directory and no embedded
values here at all.

### Read once, in `Data`

`Projection` is parameterized by `point_id`, so every `Projection[N]` is a separate ItemSpace
with its own cells cache; readers placed there would re-read every file for every policy. They
live instead in an unparameterized **`Data`** Space, reached through `Projection`'s `data`
Reference, so each file is read once per model however many policies are projected — the
conventions suite counts the reads. `Data.input_dir()` resolves the location from
`_model.path.parent` at run time, so the model works wherever the repository sits.

Each file has one string Reference and one reader cells on `Data`, named alike:
`model_point_file` → `model_point_table()`, `lapse_file` → `lapse_table()`, `zulage_file` →
`zulage_schedule()`, `income_file` → `income_schedule()`, `surplus_file` →
`surplus_table()`, `prem_freq_file` → `prem_freq_table()`; `param_file` is read
by the core's loader `param()`.

**The trade-off:** the model is not portable on its own — copy `Riester_DE_S/` without the CSVs
and it reads fine, then fails on first evaluation. What you gain is a diff that shows logic
changes only, and an input that can be swapped in place: point `Data.prem_freq_file` at
another same-schema file and the projection follows with no formula change, which is how the
frequency-loading invariance is tested.

| File | Contents | Provenance |
|---|---|---|
| `model_point_table.csv` | Twenty-three model points, the thirteen of the tariff and behind them the ten schema points of the schema build, each computed as the point it descends from (`technical-notes.md`); twenty-seven columns of the tariff, the common columns of the schema build and the eleven columns of the class the build added. **Point 1 is the worked-example anchor**; 2–13 exercise the at-inception reconciliation, both *Kinderzulage* rates at once, the *Sockelbeitrag* floor, the `fixed` form, the *Berufseinsteiger-Bonus*, the § 86 Kürzung, a second contribution pool, the 20 % carve-out cap, a *Beitragsfreistellung*, a binding *Garantielücke*, a pure lifelong annuity and the statutory earliest *Rentenbeginn* | configuration, and the **one file exempt** from the provenance rule |
| `lapse_table.csv` | `lapse_rate` and `transfer_rate` by contract duration 1–60 | **[std]**, and **no observed range exists** (gap 16). Transfer above surrender at every duration, and that ordering is itself the assertion |
| `zulage_schedule.csv` | `unmittelbar`, `n_kinder_pre2008`, `n_kinder_post2008`, `bonus`, `eligibility` (`none`, `unmittelbar`, `mittelbar`) by schedule id and `t`, 0–59. The path `mittelbar` (indirectly eligible spouse, 60 € *Sockelbeitrag* as the minimum, § 79 Satz 2 EStG, decision of the owner, 2026-12-08) is a row of its own. The path `foerderende` (the end of the *Förderberechtigung* during the accumulation: the *Grundzulage* alone for `t` 0 to 9, `eligibility` `none` from `t` 10 on, decision of the owner, 2026-12-08) is a row of its own too; in a year without eligibility the *Mindesteigenbeitrag* is struck as for an eligible year and the contribution stays in the subsidised pool | [R9] [REG-R42]. Exogenous because *Kindergeld* is a household fact the contract does not observe — the most awkward feature of this product for a per-policy model |
| `income_schedule.csv` | Contribution-liable earnings by schedule id and `t`, 0–59 | **[std]** 2 % nominal growth paths plus a `zero` path for the *mittelbar* eligible spouse. It decides when the 2 100 € ceiling binds |
| `surplus_scenario.csv` | `decl_rate` by scenario id and `t`, 0–89: `base` 2,30 %, `low` 0,50 % | **[std]**, the **largest single lever in the model** and the least supported (gap 12). The rate **includes** the *Rechnungszins* [REG-R53] |
| `prem_freq_table.csv` | The *Ratenzuschlag* multiplier by payment frequency | **[std]** 1.0000 / 1.0100 / 1.0200 / 1.0300, a charge and never a credit |
| `param_tariff_type.csv` | The tariff-type parameters by `item`, the two table choices `mort_table` and `annuity_mort_table` among them, each with its `value`, `basis` and `provenance`; the house-wide and statutory items, `valuation_year`, the *Zulagen*, *Sonderausgaben* and certification terms, `kleinbetrag_threshold_mth` 59.33, the check tolerance `check_tol` and the expense inflation `expense_infl` among them, are in the core file `core/Core/Data/param_core.csv`; `uv run python tools/params.py riester_rente` lists every item the tariff reads with its value, layer, basis and provenance | `mort_be_factor` **[std]**, the step from the first-order death table to the best estimate, below it because a death table carries its margin above [REG-R47]. Every row carries its own basis tags in its provenance, statutory or **[std]**, as in `technical-notes.md` "Assumption inputs" |

**Mortality comes from the core's table factory**, not from a file of this folder
(`docs/core.md`, "The table factory"). The tariff chooses two tables in `param_tariff_type.csv`:
`mort_table` = `dav2008t_proxy`, the **[std]** proxy of **DAV 2008 T** [REG-R48], a period table
by sex for the deaths before *Rentenbeginn*, read through the core's hooks without a birth year
(the core's `mort_rate_table` hands one to a generational table alone), and `annuity_mort_table` =
`dav2004r_proxy`, the **[std]** **generational** proxy of **DAV 2004 R** [REG-R49], read by the
product's hook `annuity_mort_rate(sex, x)` at the birth year, the point's `birth_year`. Both close
with `q = 1` at 120, so `omega_age()` is 121, the end age of the annuitant table. The tables'
parameters are rows of `core/Core/Data/param_tables.csv`, and `uv run python tools/params.py
riester_rente` lists them beside the tariff's items. What a replacement must preserve is that the
annuitant table stays generational.

**The keyed annuitant table of the generations 2002 and 2004** (decision of the owner, 2026-11-30).
The rows of `param_table_keys.csv` give the access of `annuity_mort_table` for the generations
`2002` and `2004`: the base proxy `dav1994r_proxy` (DAV 1994 R, a period table without trend,
closed at 121) at age shift 0 and factor 1.00. The rows of `param_age_shift.csv` add an age shift by
year of birth to that access for the two generations: 6 years for birth years 1800 to 1900, 5 for
1901 to 1910, 4 for 1911 to 1920, 3 for 1921 to 1930, 2 for 1931 to 1940, 1 for 1941 to 1950, 0 for
1951 to 1960 (reference cohort 1955), -1 for 1961 to 1970, -2 for 1971 to 1980, -3 for 1981 to 1990,
-4 for 1991 to 2000, -5 for 2001 to 2010 and -6 for 2011 to 2100. The hook `annuity_mort_rate`
reads the access and the shift through the core's `table_access` and `age_shift_at` and returns
`mort_rate_table_of` there. Every other generation, and every point without a row, reads
`dav2004r_proxy` as above. The first-order annuity factor `ann_factor()` reads the same access
through the core's annuity role, so the *Rentenfaktor* of these generations is struck on the shifted
base table too; the accumulation table `dav2008t_proxy` is not touched. Nothing in the model point
table changes, and the shifts are settings rather than statements about DAV 1994 R's own
cohort structure, which this library does not hold. The opening state of the in-force points (`pols_if_init`,
`av_pp_init`, `av_sur_pp_init`, `guar_pp_init`) was rolled forward on the mortality files the model
read before its switch to the table factory and is kept as contract data.

**The keyed accumulation table of the generations 2002 to 2007** (decision of the owner, 2026-12-01).
The rows of `param_table_keys.csv` for `mort_table` give the death table before *Rentenbeginn* of the
generations `2002`, `2004`, `2005`, `2006` and `2007` the base proxy `dav1994t_proxy` (DAV 1994 T) at
age shift 0 and factor 1.00, in place of `dav2008t_proxy`. The first-order rate and the best estimate
(with `mort_be_factor` 0.75) read the same table. The generations 2012 to 2022 and every point without
a row keep `dav2008t_proxy`. The annuitant table is not touched by these rows.

### How the time-like input columns are keyed

The model's own time index is **0-based**, so each time-like column in the inputs had to be
placed on one side or the other of that line, and this is where it landed. All four of them
sit on the **annual** clock — they are annual quantities of an annual contract, and the move
to a monthly grid re-keyed none of them: each is read through `k` rather than `t`.

| File | Column | Decision | Why |
|---|---|---|---|
| `zulage_schedule.csv` | `t` | The model's own **annual** index `k`; values run **0 … 59** | `zulage_entitlement_pp(k)` reads the row at `k` directly, so the key *is* the frame's `t` |
| `income_schedule.csv` | `t` | The model's own **annual** index `k`; values run **0 … 59** | `income_ref(k)` reads the row at `k − 1`, the previous year, and `income_init` supplies `t = 0`; the key is still the frame's `t`, offset by the calendar lag inside the formula |
| `surplus_scenario.csv` | `t` | The model's own **annual** index `k`; values run **0 … 89** | `decl_rate(k)` reads the row at `k` directly |
| `lapse_table.csv` | `policy_year` | **Values unchanged, 1 … 60; header renamed `duration` → `policy_year` in phase 3** | It is a contractual **contract-year band**, not the frame's `t` and not its `k` either. The projection maps into it with `policy_year(t) = duration(t) + 1 = duration_init() + t // 12 + 1`, which is 4 on the anchor's first period exactly as before; the cells `duration(t)` is itself the 0-based count of completed contract years, as in `Basis_DE_S` and `KLV_DE_S` |
| `prem_freq_table.csv` | `prem_freq` | Unchanged | Not a time index |
| `model_point_table.csv` | `duration_m_init` | **In months** since the schema build, twelve times the former `duration_init` | An elapsed count of completed contract months, 0-based by nature; the model reads its completed years, `duration_init() = duration_m_init // 12` |
| `model_point_table.csv` | `pup_m` | **A contract month** since the schema build: the first paid-up month, counted from 1 from inception, `0` for never; point 10 carries `49`. It was `bfs_year`, shifted with the frame, point 10 from `4` to `3` and the "never" sentinel from `0` to **`-1`** | The model reads it back to the point on the frame's own **annual** axis, `bfs_year() = (pup_m − 1 − duration_m_init) // 12` and `-1` for `0`, compared as `k >= bfs_year()`. On that axis the sentinel `0` would collide with the first projected period |

## The identities the model checks

`check_net_cf()` — **delib's first ruling** — is the cash flow statement's own reconciliation,
in one line, on `result_cf()` row `t`:

```
net_cf = premiums + zulagen − claims_death − claims_lapse − claims_transfer
         − claims_lumpsum − claims_commutation − claims_annuity − expenses − commissions
```

Every term is read **from the published frame**, not from the cells behind it, which is what
makes it a reconciliation of what the model publishes rather than a restatement of `net_cf`'s
own expression: a column that is in the frame and not in the total, or in the total twice, or
that has drifted from the kind behind it, leaves a residual here. `int_credited` is
deliberately outside the identity — it moves money inside the account, not across the
insurer's boundary — and on the monthly grid it is not even a column of the frame, which
removes the tempting error of adding it. Five more checks sit beside it, and the conventions
suite calls all six on every model point.

**The residual's argument follows its cells' clock.** Two take a **month**, because they are
statements about payments and about the policy ledger, and four take a projection **year**,
because the account, the guarantee accumulator, the conversion and the ZfA lag move once a
year and have nothing to say about a month. Calling one with the other's index is a category
error rather than a rounding question.

| Check | Clock | What it catches |
|---|---|---|
| `check_net_cf()` | month | The line above: a column in the frame and not in the total, or in it twice |
| `check_pols_roll_fwd()` | month | A misindexed decrement recursion — including the **annual** rate applied where the monthly one belongs, which would project twelve years of decrement in one — and, through a closure identity built by direct summation over the exit cells, a commuted cohort that leaves uncounted |
| `check_av_roll_fwd()` | year | The account an exit releases not being counted — a *Stornoabzug* looks like income rather than like account released. It closes **whatever the split** of a year's exits between the three decrements, because all three release the same annual end-of-year account value |
| `check_guar_roll_fwd()` | year | The entitlement added instead of the credit; interest added to a nominal guarantee; the unsubsidised limb dropped; the 20 % carve-out cap not binding |
| `check_conversion()` | year | The guarantee not applied; the capital not fully disposed of between lump sum, annuity capital and *Abfindung*; a *Rentenfaktor* inconsistent with the annuity basis; and an annual annuity amount reaching a monthly frame, since `12 · annuity_month_pp() = annuity_pp(k)` is one of its limbs |
| `check_zulage_lag()` | year | The two lags collapsed into one, or the final contribution year's Zulage dropped |

## Modules that are off in the base run

Everything the product carries is implemented; the anchor is the plain cell, so the worked
example reproduces while the machinery stays visible and testable.

| Module | Switch | Off value on the anchor | On at |
|---|---|---|---|
| Unsubsidised second contribution pool — enters the account **and** the guarantee while drawing no Zulage [R12] | `contrib_extra_pp` | `0.00` | point 8, 900,00 € |
| Biometric-rider carve-out — capped at 20 % of total contributions [REG-R43]; never a cash flow here | `rider_prem_pp` | `0.00` | point 9, 400,00 € |
| *Beitragsfreistellung* — contribution and Zulage stop, the account rolls on, the acquisition charge keeps biting | `pup_m` | `0` (never) | point 10, at 49, `bfs_year() = 3`, `k = 3` |
| Agreed reinstatement after a *Beitragsfreistellung* — the contribution, the Zulage and the guarantee resume from the month of `reinstate_m` | `reinstate_m` | `0` (never) | none shipped |
| § 86 proportional Kürzung — halves the contribution and, in proportion, the subsidy [R10] | `contrib_ratio` | `1.00` | point 7, 0.50 |
| *Ratenzuschlag* — raises `premiums` by `E(k)(φ − 1)` and nothing else | `prem_freq` | `annual`, `φ = 1.0000` | points 3, 4, 6, 7, 10, 13 |
| *Berufseinsteiger-Bonus* — the once-in-a-lifetime addition to the *Grundzulage* [R9] | the `bonus` column of `zulage_schedule.csv`, and `zulage_init_pp` | `0` | point 6, 200,00 € inside a 375,00 € opening credit |
| The low declared-rate stress — the only lever deciding whether the guarantee costs anything | `scenario_id` | `base`, 2,30 % | point 11, `low` at 0,50 % |
| *Teilkapitalauszahlung* election, and the *Rentengarantiezeit* that pays on `pols_conv()` rather than `pols_if(t)` — both **on** by default | `teilkapital_share`, `guarantee_period_m` | `0.30`, `120` (ten years, `rentengarantie_years()`) | point 12, at 0.00 and 0 |

Two parameters are worth naming because a user will want to move them: the core item `zulage_lag_m = 12` (months) of `param_core.csv`,
which is the statutory timing rather than a convention — §§ 88 to 90 EStG put the credit in the
following year and AltvPIBV § 9 Abs. 3 dates it to **15 May** of that year [R5] [R11], closing
gap 6, so what `zulage_lag_m` standardizes is only the annual-grid compression; and
`mort_be_factor = 0.75` (in `param_tariff_type.csv`) beside `annuity_mort_be_factor = 1.15` (a row there too), which run in **opposite**
directions because the direction of prudence forks by product — a first-order death table
assumes mortality higher than expected, a first-order annuity table lower [REG-R47].

Three constructions in the sources are **not** implemented rather than implemented and switched
off. The *Auszahlungsplan mit Restverrentung* [R1] belongs to the fund and bank chassis;
Wohn-Riester is absent in both limbs — no *Eigenheimbetrag* decrement, no certified *Darlehen*,
no *Wohnförderkonto*, the last because it is a notional tax-bookkeeping account carrying no
cash flow at all [R13]; and there is no surplus in payment, the wedge between the first- and
second-order annuity bases being a *Risikoüberschuss* this model does not distribute.

## Sign convention

`net_cf` is **income positive** — contributions and Zulagen in, the six kinds of benefit,
expenses and commission out — the notes' own orientation and the library-wide sign.
`liability_cf` publishes the same stream outgo-positive, `liability_cf(t) = −net_cf(t)`
exactly, and both are columns of `result_cf()` so the identity is verifiable in the frame. A
Solvency II best estimate is `Σ v(t) × liability_cf(t)` over the relevant risk-free term
structure plus a risk margin [REG-R5] [REG-R6]; nothing in this library discounts.

`expenses` and `commissions` are **separate** columns and `net_cf` subtracts each exactly once —
frlib's reading, where `expenses` was the total and contained the commission, is not the reading
here, because the notes' worked example prints both as parts; `int_credited` is a state movement
and is in neither. The shape to expect is a modest positive `net_cf` every
accumulation year — 1 501,11 € in the first — then −10 934,20 € in the conversion year as the
*Teilkapitalauszahlung* leaves in one payment, then a long thin annuity tail, for an
undiscounted total of −13 204,69 €.

**Result columns of the schema build.** Behind the columns of its statement `result_cf()` carries eleven more, `res_tariff`, `zzr`, `claims_partial`, `claims_rider`, `claims_annuity_bonus`, `claims_survivor`, `transfer_in`, `claims_va`, `zulagen_reclaimed`, `subsidy_withheld` and `garantieluecke_cf`, the result columns the schema of the result tables gives this product class (`docs/vorbau.md`). All are **zero in every month** and stand outside `net_cf`, `liability_cf` and every check: the model computes none of them yet. The technical notes list them with the quantity each is to hold. Behind them stands `transfer_out`, the core's cell of a transfer out: 0.0 in every month but where a further exit or an account movement pays into it (`docs/core.md`, "The account movements and the further exits").

## Naming

Cells follow lifelib's `basiclife/BasicTerm_S` where that model has an analogue and
`savings/CashValue_SE` for the account-value chassis: `pols_*` for policy counts, plural nouns
for cash flows, `*_rate` for rates, `*_pp` for per-policy amounts, `claims(t, kind)` with an
uppercase `kind`, `pols_if_at(t, timing)` and `av_total_pp_at(t, timing)` for the within-year
reads, `prem_to_av_pp` for the contribution credited to the account. The full symbol map lives
in the `Projection` docstring. Seven cases needed care:

| Notes | Cells | Why |
|---|---|---|
| `Z*(t)`, `Ẑ(t)`, `Z(t)`; `C(t)` | `zulage_entitlement_pp` / `zulage_granted_pp` / `zulage_pp`; `contrib_total_pp` | Three subsidy amounts and the product turns on the difference between them; and the notes' `C` is the contribution *credited* while the cells is the cash **received**, so it carries the *Ratenzuschlag* that `admin_charge_pp` takes back out |
| `S(t)` | `prem_to_av_pp` | The lifelib name for the premium credited to an account value. **May be negative**, which is the point of model point 10 |
| `D`, `U` | `dk_pp` / `surplus_acct_pp` | Guarantee accounting, not two strategies. Kept apart because `check_av_roll_fwd` needs both and because `j ≥ i` is only visible when they are |
| `A(t) = D(t) + U(t)` | `av_total_pp`, `av_total_pp_at`, `av_total_at` | **Not `av_pp`.** Library-wide `av_pp` is the *principal* balance on its own — `RV_DE_S`'s and `Basis_DE_S`'s *Deckungskapital*, `FRV_DE_S`'s *Fondsguthaben* — with the *verzinsliche Ansammlung* beside it as `av_sur_pp`. What this product's death, surrender and transfer benefits are struck on is the **sum** of the two, a third quantity, so it is named apart rather than reusing the column name `RV_DE_S` gives to one half of it |
| `G(t)`, `Λ` | `guar_pp` / `garantieluecke_conv_pp` | An accumulator tested once, and the shortfall it produces. `garantieluecke_pp(k)` is the *running* gap, a diagnostic no benefit reads |
| `l(t)` in payout | `pols_if` / `pols_annuity_pay` | Inside the *Rentengarantiezeit* the instalment is paid on a count that is not the in-force |

Three sister models share a chassis and the names mean the same thing on all of them.
`RV_DE_S`, the *klassische aufgeschobene private Rentenversicherung*, is the same
general-account accumulation and the same conversion at a guaranteed *Rentenfaktor* with none
of the Schicht-2 apparatus, and is the primary home for the `dk_pp` / `surplus_acct_pp`
recursion and for § 169 VVG. `Basis_DE_S` is the Schicht-1 sibling — same *nachgelagerte
Besteuerung*, same annuitisation constraint, no Zulagen, no *Beitragsgarantie*, no lump sum.
`Sofort_DE_S` is the payout contract this model's second phase now runs on the same monthly grid as.
Two model point columns are worth a word. `sex` enters no tariff quantity, because AltZertG § 1
Abs. 1 Satz 1 Nr. 2 requires an "unabhängig vom Geschlecht berechnete" benefit and every retrieved
wording says so [R23] [S2] [S4] [S6], the 2006 vintage date itself being `[unverified]`: the
annuity factor and the *Rentenfaktor* stand on the unisex blend of the annuitant table, so a man
and a woman of equal age and birth year convert at the same factor, for the generations from 2006
on. The generations 2002, 2004 and 2005, concluded before the unisex switch, convert on the rate of
their own sex (`mort_tariff_unisex` 0 in `param_keyed.csv`, decision of the owner, 2026-11-30). It enters the **best-estimate**
decrements, which the table factory reads on the insured's own sex in both phases. And
`issue_age` enters through `age(0) = issue_age + duration_init` and through the birth year
`issue_year − issue_age` the generational annuitant table is read at.

## Standardizations used

Everything in this list is **[std]**. The statutory half of this product is not a composite at
all; the carrier half still is one, because the re-verification pass established carrier
*structure* and almost no carrier *level* — the rows below say, one by one, which of them a
retrieved document has since confirmed, contradicted or left untouched.

| Standardization | Value | Rationale |
|---|---|---|
| Both mortality tables, the two best-estimate factors and the unisex mix | the table factory's `dav2008t_proxy` (Makeham by sex, read without a birth year) at `mort_be_factor = 0.75` on the own sex; its `dav2004r_proxy` (Gompertz by sex, women at 0.6 of men, trend 2,5 % to 75 grading to 0 at 120, base year 2005, read at the birth year) at `annuity_mort_be_factor = 1.15` on the own sex, and at factor 1 on the blend of `unisex_mix_male = 0.45` in `ann_factor()`; the choices, the factors and the mix rows of `param_tariff_type.csv` | DAV 2008 T and DAV 2004 R are proprietary and not redistributed [REG-R47] [REG-R48] [REG-R49]. The tables are round proxies of the core's values package, accepted 2026-11-18; the generational structure of the second is **not** optional. The anchor's `ann_factor()` is 24,78315099, which keeps `rentenfaktor_curr()` below the guaranteed 29,00 |
| *Rechnungszins*; *laufende Verzinsung* | 0,25 % on the anchor and 0,90 % on point 3; `base` 2,30 % and `low` 0,50 %, level | The *Höchstzinssatz* caps the rate the *Deckungsrückstellung* is computed at, not what a policy may guarantee, and DeckRV § 2 Abs. 2 fixes the rate used at conclusion for the contract's whole term [R22] [REG-R14]. **Two real carrier choices now exist** — 1,25 % on a 01.15 tariff [S4] and 0,9 % on a 01.01.2025 tariff, below the 1,00 % cap of its vintage [S6] — which is direct evidence for the "may guarantee less" limb. No carrier **declaration** was established (gap 12); `low` is a stress, not a forecast |
| *Risikoüberschuss* and *Kostenüberschuss*; *Schlussüberschussanteil*; *Bewertungsreserven* share, and counting the last two toward the guarantee | zero; 2,0 % of contributions credited; 1,0 % of the account | The accumulation risk result is nil by construction — the death benefit is the account value, so there is no sum at risk — and no cost result was established; the two terminal levels are unestablished and **whether either may close a shortfall is unsettled** (gap 9), so counting them is the provider-favourable reading |
| Acquisition charge; administration charge **and its base** | 2,5 % of `beitragssumme` over five contract years; 4,0 % of each contribution credited, Zulagen **included**, plus 12,00 € a year | The five-year floor is statutory, and the statute's own qualifier — the spreading applies only "soweit sie nicht als Prozentsatz von den Altersvorsorgebeiträgen abgezogen werden" — is why every retrieved wording takes the charge on a Zulage once at inflow [R1] [S2] [S4] [S6]. **Gap 14 is closed: German tariffs do charge the Zulagen.** The **base** is therefore no longer a standardization; only the **rates** are, and the one tariff in hand charges 1,0 % acquisition on *Eigenbeiträge* and 2,1 % / **6,0 %** administration on contributions / Zulagen [S4] — the composite's single 4,0 % is contradicted, and unchanged here |
| Frequency loading, as a charge; *Stornoabzug*; transfer charge | 1.0000 / 1.0100 / 1.0200 / 1.0300; 2,0 % of the account; 50,00 € flat | **Gap 8 closes: the statutory cap is 150,00 €**, AltZertG § 1 Abs. 1 Satz 3 [R1], so the 50,00 € sits inside it — and is exactly what one fund provider charges [S9] while one insurer charges nothing [S4]. One *Ratenzuschlag* scale is now observed and has a different mechanic: +1,0 / +2,0 / +3,0 percentage points on the administration rate [S4]. One *Stornoabzug* is now observed and likewise: an interest-linked 0/5/10/15 % market-value adjustment running off over the last ten years of deferral [S6]. § 169 Abs. 5 VVG requires any deduction to be "vereinbart, beziffert und angemessen" [REG-R28] |
| *Rentenfaktor* margin; annuitisation interest; the guaranteed factor; and `max(R_g, R_c)` | 30 %; 1,00 %; 29,00 € per 10 000 € per month | **The construction is now established in a Riester wording and the level is not.** Debeka defines a guaranteed factor "je 10.000 Euro Guthaben" monthly, on a 0,1 % *Rechnungszins* and its own unisex table, compared with the current factor, "Die höhere Rente wird ausgezahlt (Günstigerprüfung)" [S6] — the model's construction exactly. But the design is **not universal**: neither the GDV model wording nor the CosmosDirekt wording has a *Rentenfaktor* at all, agreeing the annuity at inception instead [S2] [S4]. No **level** at any carrier was established (gap 9) |
| *Kleinbetragsrente* threshold and the basis of the test; the one-year Zulage cash lag; 2,0 % p.a. nominal income growth | 59,33 € a month, flat in nominal terms, applied **after** the lump sum | **The threshold is no longer a standardization**: 1,5 % of the monthly *Bezugsgröße*, § 93 Abs. 3 Satz 2 Nr. 1 EStG — **59,33 €** on the 2026 figure [R15], since the acceptance of 2026-11-09 (it was 39,55 €, a known error). **The basis of the test is a known error, recorded and not fixed**: the test belongs **before** the lump sum [S2], and testing after it makes the model commute more than the wording allows (gap 7). **Gap 6 closes**: AltvPIBV § 9 Abs. 3 has the Zulage credited on **15 May after the contribution year** [R5], so only the annual-grid compression is standardized. The growth rate is a round real-plus-inflation number that decides when the 2 100 € ceiling binds |
| Surrender and transfer rates, 0,8 / 0,6 / 0,4 % and 1,2 / 0,9 / 0,6 % by duration band; expenses and commission; the 30 % *Teilkapitalauszahlung* take-up | 30,00 € maintenance inflating at 2,0 %; 24,00 € per annuitant; 80,00 € per claim; 150,00 € + 2,0 % of `beitragssumme` at issue; 2,5 % initial and 1,5 % renewal commission | **No German Riester behavioural rate was established** (gap 16), and the transfer-above-surrender ordering is an argument from the statutory consequences rather than from data. No German insurer publishes a unit cost. The maintenance figure carries the Zulage administration — *Dauerzulageantrag*, annual ZfA exchange, *Leistungsmitteilung* — a real product-specific cost. German commentary reports the lump sum as the usual election, and **gap 10 records that this rests on nothing** |
| Timing, processing and decrement order | Contribution and Zulage in the year's first month, interest at its end, decrements at the end of each month, conversion at `t_conv()`; mortality, then surrender, then transfer, within each month; the *Rente* one instalment a month in advance | No source fixes the ordering inside a period, so it is stated to be compared line by line. The annuity's *level* is right because the factor carries the Woolhouse correction, and the monthly grid now gets its *timing* right too; what stays **[std]** is *vorschüssig* against *nachschüssig* |
| last age 120 (`omega_age() = 121`, the end age of the annuitant table) with `q = 1` there; the opening balances and the model points themselves | — | The table's closure makes the decrement closure exact rather than approximate; the seeds are **[std]**, and the notes record that `guar_pp_init` and the account seeds were struck on different income paths, a 195,08 € discrepancy kept rather than papered over |

The quantities that are **not** standardizations are the statutory ones, and after the
2026-08-30 provenance pass every one of them has been read verbatim in the canonical statutory
XML rather than taken on general knowledge: the 175,00 € / 185,00 € / 300,00 € Zulagen and the
200,00 € bonus, §§ 84 and 85 EStG [R9]; the 4 % / 2 100,00 € / 60,00 € *Mindesteigenbeitrag*
arithmetic and the proportional Kürzung, § 86 Abs. 1 Sätze 2, 4, 5 and 6 with § 10a Abs. 1
Satz 1 [R6] [R10]; the ZfA arrear, §§ 88 to 90 EStG with the **15 May** crediting convention of
AltvPIBV § 9 Abs. 3 [R5] [R11]; the *Beitragserhaltungszusage* and the 20 % biometric carve-out,
AltZertG § 1 Abs. 1 Satz 1 Nr. 3 [R1] [REG-R43]; the 30 % *Teilkapitalauszahlung* cap, the
five-year cost-spreading floor, the earliest *Rentenbeginn* of 62 (with the 60 in § 14 Abs. 2,
not § 1) and the *Wechselrecht* with its **150 €** charge ceiling [R1]; and the structural
rules — the Zulage credited to the contract by the provider (§ 90 Abs. 2), the guarantee tested
once, benefits gross of the *Rückzahlungsbetrag* the provider merely withholds and remits
(§ 94 Abs. 1), and unisex pricing (§ 1 Abs. 1 Satz 1 Nr. 2) [R23].

Two things in that list are statutory in the model and **contractual** in the world, and the
distinction is worth keeping. That the **Zulagen count toward the guarantee** is not in the
AltZertG, which speaks of *Altersvorsorgebeiträge* — what the saver pays, EStG § 82 [R8]; it is
in the wordings, all of which promise "die gezahlten Beiträge **und die uns zugeflossenen
staatlichen Zulagen**" [S2] [S4] [S6]. And the **death benefit equal to the account** is a
[std] in this table that the GDV model wording makes its own title — "mit Auszahlung des
Deckungskapitals bei Tod" [S2] — so it is standardized here only in the sense that a different
carrier could write something else.

## Tests

`tests/test_riester_rente_de.py` asserts every row of the notes' worked-example table to the cent
and `pols_if` to six decimals, the payout phase's selected rows, the full-precision totals over
all seventy-one periods against the four-cent difference a sum of rounded cells gives, the notes'
four independent rebuilds — the first period `t = 0` from the statute up, the conversion year, the
aggregate account roll-forward with its exit charge, and the four-way decrement closure to
1.00000000 — and the two variants, model point 11's binding *Garantielücke* and model point 5's
commuting *Sockelbeitrag* cell.

Beyond that it asserts **one test per numbered modeling pitfall**: the two subsidy lags kept
apart; the final contribution year's Zulage credited at `t_conv()`; the § 86 Kürzung
proportional; the Zulage as a separate positive income column; no *Günstigerprüfung* cells;
both *Kinderzulage* rates at once; the guarantee tested only at *Rentenbeginn* and no benefit
floored at it; the 20 % carve-out cap binding; unsubsidised contributions inside the guarantee;
the declared rate including and not added to the *Rechnungszins*; the frequency loading charged
and never credited; the acquisition charge spread over five contract years and continuing
through a *Beitragsfreistellung*; transfer separated from surrender; *Beitragsfreistellung* as
a state change; two mortality bases in opposite directions with a generational annuity table;
the *Kleinbetragsrente* tested on the post-lump-sum annuity against a flat threshold; the
*Rentengarantiezeit* changing the count and never the amount; and every benefit gross of the
*Rückzahlungsbetrag*. The whole-model-point-table sweep belongs to
`tests/test_model_conventions_de.py`, which owns the library's single sweep.

```bash
python -m pytest lifelib/libraries/delib/tests/test_riester_rente_de.py -q
```

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-riester_rente-r1
[R10]: #delib-riester_rente-r10
[R11]: #delib-riester_rente-r11
[R12]: #delib-riester_rente-r12
[R13]: #delib-riester_rente-r13
[R14]: #delib-riester_rente-r14
[R15]: #delib-riester_rente-r15
[R22]: #delib-riester_rente-r22
[R23]: #delib-riester_rente-r23
[R25]: #delib-riester_rente-r25
[R5]: #delib-riester_rente-r5
[R6]: #delib-riester_rente-r6
[R7]: #delib-riester_rente-r7
[R8]: #delib-riester_rente-r8
[R9]: #delib-riester_rente-r9
[REG-R14]: #delib-reg-r14
[REG-R28]: #delib-reg-r28
[REG-R42]: #delib-reg-r42
[REG-R43]: #delib-reg-r43
[REG-R47]: #delib-reg-r47
[REG-R48]: #delib-reg-r48
[REG-R49]: #delib-reg-r49
[REG-R5]: #delib-reg-r5
[REG-R53]: #delib-reg-r53
[REG-R6]: #delib-reg-r6
[std]: #delib-std
<!-- END generated citation links -->
