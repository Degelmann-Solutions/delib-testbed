# Implementation Notes

**Status:** Draft, 2026-08-29. Built from
[`products/basisrente/technical-notes.md`](technical-notes.md); the product it implements is
specified in [`product-spec.md`](product-spec.md), and the sources are in
[`sources.md`](sources.md).

> **This is a mechanics demonstration, not a pricing or reserving result.** What is sourced
> here is the *shape* of the product and almost none of its levels. The contractual mechanics
> are cited — the five prohibitions and the absence of any *Rückkaufswert* at any duration
> [R1] [R14] [REG-R39] [REG-R28]; the confinement of survivor cover to a spouse, registered
> partner or *Kindergeld*-eligible child, and the rule that everything paid to a survivor is
> paid as an annuity [R1]; the *Beitragsfreistellung* right of § 165 VVG [R14]; the
> *Höchstzillmersatz* of 25 ‰ of the *Beitragssumme* [R16] [REG-R16]; the
> *Höchstrechnungszins* ladder that fixes each cohort's `rechnungszins` [R16] [REG-R14] [REG-R15];
> the statutory *Überschussbeteiligung* [R15] [REG-R24]; and the `max(garantiert, aktuell)`
> conversion rule [R17] [S1] — and **every level here is still a standardization.** Carrier
> documents have since been reached — two carriers' Basisrente *Bedingungswerke*, the GDV's model
> conditions, and two *Muster-Produktinformationsblätter* with a full charge schedule, a guaranteed
> *Rentenfaktor* and an *Effektivkosten* figure [S1] [S4] [S12] [S13] — but **no level in this model
> was re-calibrated against them in this pass**, because a change to a level moves the worked example
> and its golden tests with it. Where a retrieved figure and a shipped level diverge it is recorded
> at the end of *Standardizations used*. **No carrier's declared-rate history was reached.**
> The DAV tables (DAV 2004 R here) are the property
> of the Deutsche Aktuarvereinigung, are not public, and are cited by name and never
> redistributed [R17] [REG-R47] [REG-R49]. Replace the decrement, charge and surplus tables
> with company data before drawing any conclusion from the numbers. **On provenance:** delib was
> drafted under a policy that blocked all egress, on the authoring model's own knowledge
> disciplined by [std] and [unverified] tags, and its citations have **since been re-verified
> against the primary documents**; `sources.md` records per entry what was opened and what was
> not, twenty of its forty entries carrying `Retrieved: yes` and thirteen still `Retrieved: no`.

## Run it

```bash
python products/basisrente/run.py         # the anchor cell
python products/basisrente/run.py 5       # the Einmalbeitrag variant
python products/basisrente/run.py 13      # the cell where the guaranteed Rentenfaktor binds
```

Three lines to the same thing:
```python
import modelx as mx
model = mx.read_model("products/basisrente/Basis_DE_S")
model.Projection[1].result_cf()
```
`Projection` takes a `point_id`; `Projection[1]` is the worked-example anchor cell.
`result_cf()` returns a tidy `DataFrame` indexed by projection **month** `t` with one column
per cash flow line; `result_cf_annual()` is the same stream summed into projection years, which
is the view the technical notes print; and `result_pols()` is the **annual state** — the two
ledgers, the decrement and crediting rates, the per-policy amounts and the *Deckungskapital* —
which is what a reader needs to follow the worked example's independent checks.

**The frame is monthly and 0-based, and the model runs on two clocks.** `t = 0` is the first
projected month — the month that opens at the valuation date — and `proj_len()` is the
**number** of projected months, the frame's exclusive end: `result_cf()` runs
`t = 0 … proj_len() − 1`, `len(result_cf()) == proj_len()`, and `result_cf().index[0] == 0` on
every model point, in force or new business. `k = proj_year(t) = t // 12` is the projection
**year** and `proj_len() = 12 × proj_len_y()`. The contractual **policy year** is the 1-based
label `duration(t) + 1`, and `duration_y(k) = duration_init + k` stays the count of *completed*
policy years, 0 in a new-business point's first projected year. On the anchor cell
`proj_len_y() = 76` (attained ages 45 to 120), `proj_len() = 912`, `k_conv() = 22`,
`t_conv() = 264` and the last row is `t = 911`. The model and both
its Spaces carry docstrings — `model.Projection.doc` holds the full mapping between the
technical notes' symbols and the cells names, and `model.Data.doc` says what each input file
is and, for the mortality, that no table is read there: the death rates come from the core's
table factory.

## Which clock a cells is on, and what the monthly grid buys

The argument says which. **`t` is a month** on everything that happens on a date: the in force
and the decrements, the claims, the expenses, the commission and the *Rente* instalments.
**`k` is a projection year** on everything the contract states per *Versicherungsjahr*: the
*Beitrag* and the *Zuzahlung*, the four account charges, the declared rate, both blocks of the
*Deckungskapital* and their interest credit, the *Rentenfaktor* conversion and the
*Überschussrente*. Nothing is on both, and `proj_year(t)` is the only place the two meet.

Both clocks start at the **valuation date, 1 January 2027**, on which every model point opens
(`issue_year + duration_init = 2027`; decision of 2026-11-11). Three assumptions are read on the
projection year rather than on the contract's own clock — the declared rate `decl_rate(k)`, the
*Überschussrente* uplift `ann_bonus_rate(k)` and the expense inflation, `inflation_years(t) =
proj_year(t)` — so they restart at the valuation date, and moving the date one year moved the
in-force points by that restart and by nothing else: rolled forward by the model to 1 January 2027,
points 6 and 14 (one 2009 contract, split into its paying and its premium-free cohort), 7 and 8
reproduce the projection of a year before from its month 12 within 1,2e-13 € once those three cells
are read one year on, and without that their run moves by at most 0,40 € a month — 34,41 € less
`net_cf` outgo on points 6 and 14, 96,01 € more on point 7, 21,22 € less on point 8. The shift is
accepted and kept; the technical notes, *Model point attributes*, give the roll-forward. The
opening state of the four in-force points (`pols_if_init`, `av_pp_init`, `annuity_pp_init`) was rolled
forward on the mortality of the model before its switch to the table factory and is kept as
contract data; the figures of this paragraph are those of that roll-forward.

`mort_rate(t)` is the **annual** rate of the year the month falls in and
`mort_rate_mth(t) = 1 − (1 − mort_rate(t))^(1/12)` is what the recursion applies, so twelve
months compound back to the annual rate **exactly** and `pols_if(12k)` is the annual-step
model's `pols_if(k)` to the last bit. The consequence is that the whole *Aufschubphase* is
unchanged: the premium, the *Zuzahlung*, the commission, the four charges, both account blocks,
the fund at *Rentenbeginn* and the annuity struck on it are bit-identical on all fourteen model
points.

What the finer grid buys is the *Rente*. A *Rentenfaktor* is quoted in euro a **month** and a
*Leibrente* is paid monthly; the annual-step model booked twelve instalments together at the
start of each payout year on the opening in-force count, named that as its own twelfth pitfall
and as a stated approximation, and was generous to the year of death by up to a full year's
annuity. `ann_mth_pp(t) = ann_pp(k) / 12` is now paid to whoever is alive at the start of each
month, which takes **4 457,98 €** — 2,0 % — off the anchor's annuity outgo, and 11 692,22 € off
model point 9's. Two smaller things follow: a *Rentengarantiezeit* is `12m` guaranteed
**instalments** beginning in the month after the death that triggered them rather than in the
following year, worth +51,42 € on model point 4 and +434,25 € on model point 12; and a policy
that dies in the third month of a year bears three twelfths of that year's maintenance expense
rather than the whole of it, worth −44,25 € on the anchor.

What the grid deliberately does **not** change is the contribution. The *Ratenzahlungszuschlag*
is how a German tariff prices a fractionated mode — it loads the **amount**, not the
*Versicherungsperiode* — so the model puts the whole year's *Beitrag* and *Zuzahlung* in the
first month of the projection year whatever `prem_freq` says, and the account they are credited
to is a *Deckungskapital* struck per *Versicherungsjahr*. Splitting the cash into instalments
while crediting the account annually would make the fund's cash and the account's credit
disagree inside the year for no gain in fidelity.

## The product is a list of prohibitions, and the model is too

This is the one thing a reader arriving from `KLV_DE_S` or `RV_DE_S` will get wrong, and it is a
set of **absences** rather than a parameter, so nothing in the output points at it. The
entitlement is *nicht vererblich*, *nicht übertragbar*, *nicht beleihbar*, *nicht veräußerbar*
and *nicht kapitalisierbar* [R1] [REG-R39] — arithmetically:

| Limb | What the model does **not** have |
|---|---|
| *nicht kapitalisierbar* | No `cv_pp`, no `surr_value_pp`, no `claims_lapse` column, no *Kapitalwahlrecht* switch, no *Teilkapitalauszahlung*. The *Kleinbetragsrenten-Abfindung* is **not** on this list: § 10 Abs. 1 Nr. 2 Satz 3 EStG permits it in Schicht 1 [REG-R42] and the model leaves it out by choice — see *Modules that are off in the base run* |
| *nicht veräußerbar* | No surrender decrement and no `surr_rate`; § 169 VVG and its *Stornoabzug* are inoperative [R14] [REG-R28] |
| *nicht beleihbar* | No `loan_pp`, no `loan_bal` — a name delib's retired-name register bars in any case |
| *nicht übertragbar* | No assignment decrement. **Two transfers are permitted.** The *Versorgungsausgleich* is not modelled. A direct transfer of the accumulated capital to another certified Basisrente-Alter contract at the same or another provider, which BMF Rz. 29 permits as a contract term and § 3 Nr. 55d EStG makes tax-free [R18], is modelled as the agreed exit `transfer_out_m` (`technical-notes.md`, "An agreed transfer out of the contract"); its tax conditions are not asserted. One retrieved carrier grants it free of charge on three months' notice [S1]; two others exclude it on their PIBs [S13] |
| *nicht vererblich* | No death benefit at all in the base run, and no lump sum to anyone at any date |

`check_no_capital()` asserts the consequence at every `t`: the total of `claims(t)` is
**exactly** the sum of its three permitted kinds, and `claims(t, "DEATH")` is zero wherever the
survivor rider is off or `t ≥ t_conv()`. The absences themselves cannot be asserted from inside
the model — a missing cells has no formula — so `tests/test_basisrente_de.py` asserts the name
list instead. The mirror error is subtler: computing a *Rückkaufswert* internally "for
reference" and flooring the *Deckungskapital* at it. `prem_to_av_pp(t)` is **negative** in the
first years of a heavily zillmerised contract and is **not** floored, because there is no
*Rückkaufswert* for a floor to protect — which is why a German *Deckungskapital* starts near
zero.

**Premium arrears reduce the opening account once.** The *Beitragsrückstand* of a contract
(`arrears_pp_init`, neutral 0,0 on every point but point 20, which carries 100 EUR) is owed
and not paid at the valuation date. The benefits are formed from one account per contract,
so the arrears are set off against the opening *Deckungskapital* at `t_start()`, not per
month and not per premium state. The same account takes the **manual correction**
(`manual_adj_pp_init`, neutral 0,0 on every point but point 20, which carries −50,00 EUR; a hand-booked *Altlast der Bestandsführung*
that may be negative), credited at the valuation date as the Kapitallebensversicherung
credits its *Deckungskapital*: `av_open_pp() = max(0, av_pp_init − arrears_pp_init() +
manual_adj_pp_init())`. The premium-paying cohort opens with `av_open_pp()` in `av_pp(0)`, and the
premium-free block opens with `av_open_pp() × pols_if_init` in `av_pu_at(0, "BEF_PREM")`. The
death benefit, the *Rentenbeginn* conversion and the annuity all follow that account, so the
arrears and the correction reduce or raise each of them through it; no other cell reads the
columns.

## A *Beitragsfreistellung* is not a lapse

§ 165 VVG survives intact on this contract and is its **only** behavioural exit [R14], but it
removes the *premium*, not the *policy*: the contract stays certified, stays protected, keeps
being credited and still converts at *Rentenbeginn*. So the model carries **two ledgers** and
`pols_if(t + 1) = pols_if(t) × (1 − mort_rate_mth(t))` with `bf_rate` **absent from the
identity**. The freeze itself stays **annual**: § 165 VVG takes effect "für den Schluss der
laufenden Versicherungsperiode" and § 12 Abs. 1 VVG makes that period the *Versicherungsjahr*,
so `pols_freeze(t)` is non-zero only where `is_anniv(t)` — which is also what keeps the paying
ledger bit-identical to the annual-step model's at every anniversary.
On the anchor the two series come apart completely: by `k = 22` the in-force count has fallen
only to 0,963360 while the premium-paying count has fallen to 0,529318, and the 0,434042
difference is a cohort still in force, still credited and still converting.
`check_pols_roll_fwd()` asserts both limbs — that the ledgers sum to `pols_if` and that
`pols_if` decrements on mortality alone. The two ledgers carry **different account values**, and that asymmetry is the whole economic
content of the freeze: `av_pp_at` is **per premium-paying policy**, `av_pu_at` is the
premium-free block **at fund level**, and a premium-free policy keeps paying the *Stückkosten*
and the reserve charge γ out of its own reserve while it stops paying β and the *Zillmerung*
instalment α. They must not be averaged into one per-policy figure — a policy that froze at
duration 5 and one that froze at duration 15 hold different reserves — and on the anchor
`av_pp(9)` is 82 926,93 € against 39 541,62 € for the premium-free block's average policy. Only
the fund-level total rolls forward on mortality alone,
`av_at(k + 1, "BEF_PREM") = av_at(k, "AFT_INT") × (1 − mort_rate(12k))` at the year's **annual**
rate — which is exactly what its twelve monthly rates compound to — and that is
`check_av_roll_fwd()`. It closes **across a freeze**, because a freeze moves reserve
between the blocks without removing any, and it closes **whether or not the survivor rider is
on**, because the reserve of a policy terminated by death leaves the fund either way: as a
claim where an eligible survivor exists, as a mortality profit where none does. That single
identity is the arithmetic content of *nicht vererblich*. A model point opens **entirely**
premium-paying or **entirely** premium-free (`paidup_at_init`, model point 7); a part-paid-up
book is two model points. And **no *Wiederinkraftsetzung* is modelled** — premiums can in
practice be resumed within a window [R14], but none was established, so the premium-free block
is absorbing: conservative on premium income, and a standardization rather than a contract
fact.

## The declared rate is the *total* credited rate

`cred_rate(k) = max(rechnungszins, decl_rate(k))` — a **maximum**, not a sum. A German *laufende
Verzinsung* is quoted as the total rate credited to the *Deckungskapital*, already including the
contract's *Rechnungszins* [R15] [R16] [REG-R24]; adding one to the other is the notes' sixth
pitfall and over a twenty-two-year deferment it is worth a great deal.
The guarantee is a **cohort fact fixed at conclusion** and carried on the model point, so a
book spanning the 2,75 % vintage of 2006 and the 1,00 % vintage of 2025 has both branches of
the `max` live at once [REG-R14] [REG-R15]. The shipped model points carry four distinct
vintages — 1,00 %, 1,75 %, 2,25 % and 2,75 % — and both branches are exercised: on the anchor
the declared path (2,60 % / 2,40 % / 2,20 %) binds in every year, while on model point 8 the
2,75 % guarantee stands above the whole declared path and binds in every year. The reserve
charge γ is netted **inside** the same crediting step, `(1 + cred_rate(k) − charge_admin_av_ann)`, and
the *Stückkosten* are taken before it.

## Charges are insurer income; expenses are insurer outgo

Four amounts are struck against the policyholder's *Deckungskapital* — the *Zillmerung*
instalment α, the premium charge β, the reserve charge γ and the *Stückkosten* u — and all four
are **insurer income**. All four are annual and take `k`. The insurer's own **outgo** is a
different list and is monthly: the acquisition expense, the commission, and a twelfth of the
annual maintenance expense or annuity administration in each month. Booking a
charge as both is the notes' fourth pitfall, and it is why `expenses(t)` is invariant to
`charge_admin_prem_inst`, `charge_admin_av_ann` and `charge_acq_bsum_once`: raising all three moves not one euro of `expenses` or
`commissions`, and moves `net_cf` **only** through the smaller annuity that a smaller fund buys
at *Rentenbeginn* — 206 772,17 € of annuity claims against 223 432,33 € with β, γ and the
*Zillmerung* at the tops of their bands, 10 %, 0,6 % and 40 ‰.

**The contract's fixed insurer costs fall once per contract.** The acquisition expense and the two
per-policy maintenance expenses are multiplied by `stamm_factor()`, which is 1.0 on the *Stammscheibe*
(`slice_kind` = `stamm`, `is_stamm_slice()`) and 0.0 on every other slice, such as a *Dynamik* increase,
a *Zuzahlung* or a *Nachversicherung*. Such a slice carries none of these expenses. The *Stückkosten*
stay per slice, since they are an account deduction on each slice's own policies. On a `stamm` point
nothing changes. The rule is the second of the rules of `docs/core.md`, "How a rule uses the form".

The *Zillmerung* is **spread over five years and capped at 25 ‰ of the *Beitragssumme***
[R16] [REG-R16]. `alpha_amort_pp(k)` is equal at `k = 0 … 4`, zero from `k = 5`, and the five
instalments sum to `charge_acq_bsum_once × beitragssumme()` exactly. The window is a window of the
**contract**, not of the projection, so model point 6 — in force at `duration_m_init = 216`, `duration_init() = 18` —
sees `alpha_amort_pp(k) = 0` in every year; on a single-premium contract the five instalments
still run and the debit outlives the one premium that paid for it. One arithmetic coincidence
in the worked example is not a coincidence: `commissions(0) = 0.025 × S = 4 094,85 €` is the
same number as `zillmer_amount()`, because the initial commission rate and the
*Höchstzillmersatz* are both 2,5 %. That is the German design — what the insurer pays out at
inception is sized to what it may write into the reserve — and it is why moving
`comm_acq_bsum_once` without moving `charge_acq_bsum_once` opens a first-year hole that nothing closes.

**Offene Abschlusskosten.** A contract in force may still owe part of its acquisition cost at the valuation
date. Where the model point's `acq_open_pp_init` = `A₀` is above 0, that amount per policy replaces the
instalments the duration would derive; it is repaid out of the account in equal monthly parts
`A₀ / acq_m_left_init` from the valuation month, and a projection year carries the parts of its months.
The repayment ends with *Rentenbeginn*, where the rest falls away, and with the *Beitragsfreistellung*, as
the instalments do. Above 0 with `acq_m_left_init` = 0 the model rejects the point with an error naming both
columns. Where `acq_open_pp_init` is 0, every shipped point, nothing changes (technical-notes, "The open
acquisition cost").

**Nettotarif.** On a point with `net_tariff` = 1 the tariff charges no acquisition cost and pays no
commission, whatever its sales channel: no Abschlusskostensatz of 0 on the *Beitragssumme* in place of the
cost group's rate (so no *Zillmerung* and no instalment α), no acquisition charge on a *Zuzahlung*, no
laufende Abschlusskosten, no Abschlussprovision and no Folgeprovision. The tariff's administrative costs
(the premium charge, the *Stückkosten*) and the insurer's own expenses are unchanged. On a point with
`net_tariff` = 0 this rule changes nothing.

**Vertriebsweg makler.** On a point with `sales_channel` = `makler` that is not a *Nettotarif*, the
Abschlusskostensatz is the tariff's `charge_acq_makler_bsum_once`, 40 ‰ of the *Beitragssumme* in every
cost group, in place of the cost group's `charge_acq_bsum_once`. It is zillmered and spread over the same
five years and ends with the *Beitragsfreistellung* as before. The *Zuzahlung* charge is unchanged.
The commissions follow the channel too: on the same point the Abschlussprovision is 40 ‰ of the
*Beitragssumme* in place of 25 ‰, and the Folgeprovision is 1,0 % of the premiums and *Zuzahlungen*
from the second policy year in place of 1,5 %; the costs of the tariff and the account are unchanged.
The 40 ‰ lies above the 25 ‰ *Höchstzillmersatz* of § 4 DeckRV, which the Projection does
not apply to this rate; the statutory reading stays open (technical-notes, "Charges and the premium
credited to the account").

**Vertriebsweg direkt.** On a point with `sales_channel` = `direkt` that is not a *Nettotarif*, there is
no one-off Abschlusskostensatz on the *Beitragssumme* and so no *Zillmerung* and no instalment α. Instead
the contract carries laufende Abschlusskosten of `acq_run_prem_direkt` = 2,5 % of each laufender Beitrag
over the whole premium term, taken from the account as β is: insurer income, struck on the *Beitrag* and
not on the *Zuzahlung*, zero once the premiums stop. The commissions are zero too: no Abschlussprovision and
no Folgeprovision. The insurer's own acquisition expense is unchanged. On a *Nettotarif* none of this applies,
and the "Nettotarif" paragraph above governs instead.

## The premium is a stream, not a level amount

A Basisrente model that offers only a level regular premium models the wrong product
[REG-R39]. The contribution has three components and only the first two are contract facts:

```
prem_gross_pp(k) = prem_gross_level_pp x (1 + dyn_rate)^dyn_steps(duration_y(k))  # contractual
prem_pp(k)       = prem_gross_pp(k) x prem_freq_load() x prem_flow_share_y(k)  if prem_due(12 k) else 0
                   + prem_back_paid_pp(k)                                      # contractual
zuz_pp(k)        = zuzahlung_pp x zuz_take_up(duration_y(k) + 1)     # behavioural
premiums(t)      = (prem_pp(k) + zuz_pp(k)) x pols_paying(t)  if t % 12 == 0 else 0,  k = proj_year(t)
```

All three are annual amounts and take `k`; only the fund-level column is monthly, and it is
non-zero in the first month of a projection year alone.
The *Beitragsdynamik* compounds on the base premium from **inception**, so it is keyed to
`duration_y(k)` and not to `k` — which is what makes an in-force model point work: model point 6
opens at `3 600,00 × 1,02^18 = 5 141,69 €`, not at 3 600,00 €. An agreed end of the indexation,
`dyn_end_m` above 0 on a point with `dyn_rate` above 0, stops the increases: the exponent is
`dyn_steps(y)`, which is `y` where `dyn_end_m` is 0 and else `min(y, (dyn_end_m − 1) // 12)`, so the premium
keeps the level of the last increase whose policy month `12 j + 1` does not lie after the end. The end is an
end of the contract, not an event (no `event_acts` test, no valuation date), and the *Zuzahlung* carries no
indexation and is unchanged. The *Beitragssumme* takes the same limited exponent. The *Ratenzahlungszuschlag*
`prem_freq_load()` multiplies the *laufender Beitrag* and **nothing else**: not the *Zuzahlung*,
which is a single payment, and not an *Einmalbeitrag*, for which it is 1,000. Both streams stop
at `k_conv()`, and the *Zuzahlung* stops again once `duration_y(k) ≥ zuzahlung_end_dur`.

**An agreed change of the payment frequency.** The columns `change_m` (policy month from 1, 0 = never) and
`prem_freq_next` (`-` = no change) state a change from a month on. The product's `prem_freq_changes()`
returns `((change_m(), prem_freq_next()),)` where both are set and `()` otherwise, so `prem_freq_load_mth(12 k)`
in `prem_pp(k)` takes the *Ratenzahlungszuschlag* of the new frequency from the projection year whose first
month is in effect. The premium stays one payment a year at the start of the year, the *Zuzahlung* carries no
loading, and the tariff premium and the benefits are unchanged. Neutral values change nothing; a change
agreed before the valuation date has no effect. No fee falls on the change.

**An agreed premium adjustment.** The columns `prem_adj_m` (policy month from 1, 0 = never) and `prem_adj_factor`
(neutral `1.0`) state a change of the premium from a month on. The product's `prem_gross_level_pp_changes()`
returns `((prem_adj_m(), prem_adj_factor_agreed() × prem_gross_level_pp()),)` where `prem_adj_m` is set, and `()`
otherwise, also on a single premium and on a paid-up contract. `prem_gross_pp(k)` reads the level premium of the
first month of the year, so the year whose first month is in effect takes the adjusted premium, and the
*Beitragsdynamik* compounds on it. The *Beitragssumme* takes it from the policy year it acts in, so the
*Abschlusskosten* and the commission on the *Beitragssumme* follow it. The benefits follow the account the adjusted
premium flows into, and the *Zuzahlung* is unchanged. Neutral values change nothing; a change agreed before the valuation date has no effect.
`zuz_take_up` is published as a cells of its own rather than hidden inside `zuz_pp`, because it
is a **utilisation rate and not a contract term** — the top-up is paid out of a profit not
known until the year end — and a model that treats the *Zuzahlung* as contractual has quietly
set it to 1.0. `prem_total_pp(k) = (prem_pp(k) + zuz_pp(k)) / (1 − buz_prem_share)` reconstructs
what the policyholder actually pays and is a **reporting cells that enters no cash flow**: the
BUZ premium buys a cover this model does not project, and `buz_prem_share < 0.50` is the
statutory invariant [R1], with model point 11 at 0.49, the boundary.

**The state of the months in the year grid.** The *laufender Beitrag* is charged once a year, but the core keeps the premium state month by month (`prem_status_mth`). `prem_pp(k)` reads it through the core's `prem_flow_share_y(k)`: the agreed premium of the year, `prem_gross_pp(k)` with its *Ratenzahlungszuschlag*, times the share of the year's instalments, by the frequency, that fall due in a month in which the premium flows, plus the back payment of the year `prem_back_paid_pp(k)`, 0.0 until a rule pays deferred instalments back. A deferral or a pause of three months leaves nine twelfths of a monthly payer's year and takes the year of an annual payer where it holds in its first month; a paid-up state gives 0 as before. The year begun at the valuation date keeps the state of its first month, its premium standing in the opening account. The account (`prem_to_av_pp`), the running acquisition charge `acq_run_pp`, `prem_inst_pp` and with it `premiums` and the renewal commission read `prem_pp`; the *Beitragssumme* and `prem_gross_pp` are the agreed premium. The *Zuzahlung* is one payment in the first month of the year, no instalment, and asks the state of that month alone: it falls out whole where the premium does not flow there. The cohorts `pols_paying` and `pols_paidup` and the *Zillmerung* `alpha_amort_pp` do not follow the share (`docs/core.md`, "The status and the phases").

## The conversion at *Rentenbeginn*

One date in the contract's life, and nothing happens at it that the policyholder chooses:

```
fund_at_conv()         = av_at(k_conv(), "BEF_PREM") x (1 + terminal_bonus_rate)
                         where term_bonus_pp_init is 0; with a stated entitlement above 0 (a contract
                         before Rentenbeginn), F + max(terminal_bonus_rate x F, term_bonus_pp_init x pols_if(t_conv()))
                         with F = av_at(k_conv(), "BEF_PREM"): the terminal bonus at Rentenbeginn is at least the
                         entitlement the contract had at the valuation date, even where the rate gives less;
                         plus bwr_at_conv() on a contract before Rentenbeginn: the participation in the
                         valuation reserves, allotted by half at the end of the accumulation phase (§ 153 VVG),
                         bwr_at_conv() = max(bwr_rate x av_at(k_conv(), "BEF_PREM"), sockel_pp_init x pols_if(t_conv()))
                         with the second term only where sockel_pp_init is above 0 (the stated minimum base
                         amount); converted with the fund; 0 on a point in payment
rentenfaktor_applied() = max(rf_guar_pp, rentenfaktor_curr()) x rf_option_factor()
ann_pp(k_conv())        = fund_at_conv() / pols_if(t_conv()) / rf_unit
                         x rentenfaktor_applied() x ann_freq + bonus_annuity_pp_init
ann_pp(k_conv()) on teildynamisch = ann_conv_pp() x (1 + sur_ann_theta x sur_ann_rate)
                         the mixed form: the first payout year carries a non-guaranteed extra annuity of
                         sur_ann_theta x sur_ann_rate (0.5 x 0.12 = 6 %) of the guaranteed annuity
ann_mth_pp(t)          = ann_pp(proj_year(t)) / ann_freq
```

with `rf_unit = 10000` and `ann_freq = 12`. The last term is the *Bonusrente* already allotted from surplus, a
euro amount a year per policy (`bonus_annuity_pp_init`, `0.0` on every point but those that carry one). It is
guaranteed from its allotment on and is itself entitled to surplus, so it is part of the guaranteed annuity and
is paid from *Rentenbeginn* with the rest. The conversion of the fund does not strike it, so the check of the
conversion takes it out before it sets the guaranteed instalment against the fund. A point in payment does not
read the column, since its stated annuity already holds the bonus. `ann_pp` is an **annual** amount and is nobody's
payment: the factor is quoted in euro a month, and `ann_mth_pp` — 629,96 € on the anchor against
the 7 559,51 € a year it sums to — is the instalment actually paid, monthly in advance from
`t = t_conv() = 264`. The annual figure stays as the cells the conversion and the
*Überschussrente* are stated on, because both are annual terms, so the twelve instalments of a
payout year are equal and the thirteenth is `(1 + b)` times the twelfth. There is no lump sum, no election switch, no take-up
assumption and no notice period — three simplifications that follow from the ban on
capitalisation rather than from a modelling choice [R1]. The *Schlussüberschussanteil* is
allocated at this single date and at no other, which is a **contract fact**: with no surrender
there is no earlier exit for a terminal bonus to attach to [R15]. The `max` is a genuine
discontinuity, so the projection is sensitive to whichever factor is
higher and **completely insensitive to the other**. Both branches ship: the anchor converts at
the current 31,50 € against a guaranteed 28,00 € (which would have given 6 719,57 € instead of
7 559,51 €), while model point 13 converts at its guaranteed 34,00 € against a `low`-scenario
current 27,72 €, the guarantee there being worth 824,22 € a year against the current factor's
3 638,12 €. Model point 6, a 2009 tariff converting at 60, is the second such cell.

**The conversion basis is not the projection basis, and that is deliberate.**
`rf_guar_pp` was struck at inception on **first-order** DAV 2004 R [R17] [S1]; the
projection runs on the best estimate, `mort_rate(t) = mort_be_factor × mort_rate_base(t)`, 1,15
times the rate of the table factory's `dav2004r_proxy` on the insured's own sex. The first-order tariff
rate, which the reserve reads, is the same table on the unisex blend from the generation 2013 and on the
own sex for the generations 2005, 2007 and 2012 (decision of the owner, 2026-11-30); no cell forms the
conversion from either rate: the guaranteed factor is a model-point fact and the current one a row of
`rentenfaktor_table.csv`. The
wedge between them is the payout phase's *Risikoüberschuss*, and `ann_bonus_rate` — a
*teildynamische Rente* — is what gives it back, so `ann_pp(k_conv())` is **exactly invariant** to
`mort_be_factor` while `claims_annuity` is not: dropping the factor from 1.15 to 1.00 leaves the
annuity at 7 559,5116 €, moved by float rounding of the order of 1e-11 € and no more, and lifts
the annuity claims from 223 432,33 € to 234 330,97 €. A model that converted on its own best-estimate mortality would abolish the wedge,
and with it the whole German payout-phase surplus mechanic. `check_conversion()` inverts the
identity at `k_conv()` and is zero at every other `k`, so it catches a factor applied per policy
instead of per fund, an `ann_freq` of 1, an `rf_unit` of 1 000 — and a second conversion, of
which there can be none.

## An agreed extension of the deferment

Where `extend_m` (the policy month from which the extension holds, 0 for never) and `extend_term_m`
(its months) are both above 0, and the extension acts before the agreed *Rentenbeginn*, the hook
`payout_start_mth()` adds the core's `deferment_extension_m()` to the months `12 · (ret_age −
issue_age)`. The phase `in_deferment()` runs to the later start, so the premium and the *Zuzahlung*
run to it, the account is credited longer, and `k_conv()`, `t_conv()` and the *Rentenfaktor* convert at
the age the later start reaches. The *Beitragssumme* still counts to the agreed `ret_age`. On the
neutral values, or where the extension is past or not before the start, `deferment_extension_m()` is 0
and nothing changes. Model point 21 carries a 60-month extension. The full rule is in
`technical-notes.md`, "An agreed extension of the deferment".

**An agreed transfer in of capital.** The columns `transfer_in_m` (policy month from 1, 0 = never) and
`transfer_in_amount` (neutral `0.0`) state a single payment of capital from another certified contract of the
same person. The product's `account_move_columns()` adds the entry `transfer_in` to the account `av` at the timing
`start`, column `transfer_in`, behind the core's pot entries, where the event acts and the amount is above 0.0.
`transfer_in_year()` names the projection year it is booked in, the year that begins in the event's month or
else the next, and `transfer_in_pp(k)` gives the amount per policy in that year. The amount enters the
*Deckungskapital* of both stocks and bears that year's interest, pays into `transfer_in` on `pols_if(12 k)` and
enters `net_cf`; no charge falls on it, and no check changes. On the neutral values, and for a past event, nothing
changes and no error is raised. The full rule is in `technical-notes.md`, "An agreed transfer in of capital".

**An agreed Zuzahlung.** The columns `topup_m` (policy month from 1, 0 = never) and `topup_amount` (neutral `0.0`)
state one further payment into the *Deckungskapital*, beside the annual *Zuzahlung* and in any contribution state.
The product's `account_move_columns()` adds two entries to the account `av` at the timing `start`, behind the others,
where the event acts and the amount is above 0.0: the amount `topup_pp`, in the column `premiums`, and its
acquisition charge `topup_cost_pp`, `charge_acq_sp_once` of the amount, in no column and zero on a *Nettotarif*.
`topup_year()` names the projection year it is booked in, the year that begins in the event's month or else the
next, and `topup_pp(k)` gives the amount per policy in that year. The amount bears that year's interest, pays into
`premiums` on `pols_if(12 k)` and so carries the renewal commission and enters `net_cf`; the charge is no payment.
From the conversion year on nothing is booked. On the neutral values, and for a past event, nothing changes and no
error is raised. The full rule is in `technical-notes.md`, "An agreed Zuzahlung (`topup_m`, `topup_amount`)".

**An agreed transfer out of the contract.** The columns `transfer_out_m` (policy month from 1, 0 = never) and
`transfer_allowed` (1 where a transfer is allowed, neutral `1`) state a transfer of the whole contract to another
certified Basisrente of the same person. Where both are set and the event acts, the product's `exit_other_columns()`
adds the exit `transfer_out`: in the month of the event the survivors of both ledgers leave at its end, and the
*Deckungskapital* of the year per policy in force at its start, `transfer_out_pp`, is paid into the column
`transfer_out` as an outgo. No charge falls on it and no *Beitragsfreistellung* follows it. From *Rentenbeginn*
there is no transfer. On the neutral values, where `transfer_allowed` is 0, and for a past event, nothing changes and
no error is raised. The full rule is in `technical-notes.md`, "An agreed transfer out of the contract".

## A shifted start and the guaranteed factor

Where `ret_shift_m` moves the annuity's start (or a call in the *Abrufphase* takes its place), the
core's `ret_start_mth()` differs from the agreed `payout_start_mth()`. The product's `rf_guar_pp()`
then converts the stated guaranteed factor from the agreed start to the actual one:
`rf_guar_pp · annuity_pv(agreed, "annuity") / annuity_pv(actual, "annuity")`. The current factor
`rf_curr()` is unchanged. On the neutral values, in payment, or with no start, the column's value
stands. See `technical-notes.md`, "The guaranteed factor at a shifted *Rentenbeginn*".

The call in the *Abrufphase* is the product's `payout_call_mth()`: in the call phase (`call_from_m` where it acts, or
`claim_status` `call_phase`) the annuity is called at the first policy anniversary after the valuation date that is
not before the age of `call_min_age` (62) nor before `ret_age_earliest` where it is stated, and -1 where there is no
call phase. The cell reads neither `ret_start_mth()` nor `payout_start_mth()`. See `technical-notes.md`,
"The call of the annuity in the call phase".

## Death, the survivor channel and the *Rentengarantiezeit*

With the survivor rider off — `survivor_share = 0`, the base design and the anchor's setting
— a death in the *Aufschubphase* pays **nothing**, and `claims_death` is a column of zeros,
published rather than dropped, because a column of zeros states the product fact where a missing
column would only hide it. With the rider on,
`claims(t, "DEATH") = elig_surv_prob × mort_rate_mth(t) × av_at(proj_year(t), "AFT_INT")` —
the released reserve, weighted by the probability that an eligible survivor exists at the moment
of death [R1], with `av_at(k, "AFT_INT")` the **annual** reserve and `mort_rate_mth(t)` the
month's share of the deaths, so the month decides when the reserve is released and not how much.
It is **not a lump sum to a beneficiary**: everything paid to a survivor must be
paid as an annuity, so what is booked is the reserve leaving this contract as the **single
premium of a survivor's annuity**, itself a new liability — an immediate annuity, `Sofort_DE_S` —
that this model does not project. The cover is paid for through `rf_option_factor()`, a
reduction in the *Rentenfaktor*, rather than by scaling the death benefit, which is how a German
tariff prices it: model point 3 converts at `31.50 × 0.930 = 29,295 €`.

A *Rentengarantiezeit* runs `guarantee_period_y` years **from *Rentenbeginn***, not from each
death, so every continuation ends on the same date and `pols_gtd` is a one-line recursion
closing at `gtd_end_t()` — `t = 299` on model point 4, the 120th instalment of a ten-year
guarantee that opens at `t_conv() = 180`, with `pols_gtd(300) = 0` however late the death that
started it. On the monthly grid the window is what the contract says it is, `12m` guaranteed
**instalments**, and a continuation begins in the month after the death that triggered it rather
than in the following year — which is why turning the grid up moves 51,42 € **onto** model
point 4 while it takes money off every other column. Each death contributes `elig_surv_prob` of
a continuation, and where none exists the payments simply cease. They are **never commutable**:
`claims(t, "SURVIVOR") = ann_mth_pp(t) × pols_gtd(t)` is a stream, and nothing in this model
discounts a continuation into a capital sum.

## Mortality is generational, by sex, and the table closes itself

The death rates come from the core's table factory: the tariff chooses `dav2004r_proxy` in the row
`mort_table` of `param_tariff_type.csv`, a **[std]** proxy of DAV 2004 R with the structure of the
real table and none of its values, whose parameters are rows of `core/Core/Data/param_tables.csv`.
Its base rate for the base year 2005 is `0.008 × 1.11^(x − 65)` for a man and 0.6 of it for a
woman, and its improvement is 2,5 % a year up to age 75, linear to 1,25 % at 90 and to zero at
120. DAV 2004 R is a *Generationentafel*: the improvement lives **inside** the basis rather than
being applied on top of it [R17] [REG-R49]. So the table is read at the insured's year of birth,
`birth_year()`, the point's column, and its rate at attained age `x` is that of the calendar year
`birth_year() + x`, `calendar_year(t)` at `x = age(t)` on every shipped point; two points that reach the
same attained age in different calendar years see different rates — model points 6 and 9, both
men, reach age 60 in 2029 and 2037, at 0.00297361 and 0.00242840. Treating the basis as a period
table is the notes' fifteenth pitfall. The best estimate is read on the insured's **own sex**
(values package of the table factory, open point 10), so a woman's rate is 0.6 of a man's of the
same age and birth year; the conversion is not, and their annuity per annuitant is the same.

The table closes at its last age: `q = 1` at 120, the end age 121 is `omega_age()`, and the
projection runs to it. A table rate of 1 is a certainty and passes through the core's
`mort_rate(t)` as 1, whatever `mort_be_factor` says, so the product holds no rule of its own for
the terminal age; with it `pols_if(proj_len()) = 0` exactly, the decrements sum to 1,000000, and
there is no tail state and nothing left to pay. On the shipped cohorts, born 1958 to 1997, the
table's cap binds from 114 for a man and 118 for a woman, and 1,15 times the table rate reaches 1
a year earlier, so the last rows of a frame carry no survivor.

`mort_rate_mth(t) = 1 − (1 − mort_rate(t))^(1/12)` is the **geometric** twelfth and never
`mort_rate(t) / 12`: twelve geometric twelfths compound back to the annual rate exactly, which
is what keeps `pols_if(12k)` equal to the annual-step model's `pols_if(k)` to the last bit,
while twelve arithmetic ones leave a residue that grows with the rate and is largest exactly
where this product's cash flows are — in the tail of a lifelong annuity. A rate of **1 is a
certainty and is not twelfth-rooted**: at the terminal age the whole cohort dies in that year's
last month, so the *Rente* is paid for the whole terminal year and `pols_if(proj_len())` is
still zero.

## Inputs are external files

The nine input CSVs live **in this directory**, beside `run.py`, and beside them the three files of the schema of the model points, `schema_columns.csv`, `schema_values.csv` and `schema_neutral.csv`, the first two read by the core by their fixed names, the third read by no cell (`docs/core.md`, "The schema of the model points"); `Basis_DE_S/` holds only
formulas:

```
products/basisrente/
  model_point_table.csv  surplus_table.csv  rentenfaktor_table.csv    <- inputs live here
  charge_table.csv  behaviour_table.csv  option_table.csv
  prem_freq_table.csv  param_tariff_type.csv  generation_table.csv
  run.py  model.md  product-spec.md  technical-notes.md  sources.md
  Basis_DE_S/  <- formulas only: __init__.py  _system.json  Data/  Projection/
```

This follows lifelib's `annuallife/TradLife_A`, which keeps its input file beside the model and
reads it at run time, and is the opposite of `basiclife/BasicTerm_S`, which stores its inputs
*inside* the model through modelx's IOSpec machinery — hence no `_data/` and no embedded values.

### Read once, in `Data`

`Projection` is parameterized by `point_id`, so every `Projection[N]` is a separate ItemSpace
with its own cells cache, and readers placed there would re-read every file for every policy.
They live instead in an unparameterized **`Data`** Space, which `Projection` references as `data`
— so each file is read once per model however many policies are projected, and the conventions
suite counts the reads and asserts the file set.

| Reference | Cells | File |
|---|---|---|
| `model_point_file` | `model_point_table()` | `model_point_table.csv` |
| `surplus_file` | `surplus_table()` | `surplus_table.csv` |
| `rentenfaktor_file` | `rentenfaktor_table()` | `rentenfaktor_table.csv` |
| `charge_file` | `charge_table()` | `charge_table.csv` |
| `behaviour_file` | `behaviour_table()` | `behaviour_table.csv` |
| `option_file` | `option_table()` | `option_table.csv` |
| `prem_freq_file` | `prem_freq_table()` | `prem_freq_table.csv` |
| `param_file` | `param()` | `param_tariff_type.csv` |
`Data.input_dir()` resolves the location from `_model.path.parent` when the model is read, so it
works wherever the repository is checked out. **The trade-off:** the model is not portable on its
own — copy `Basis_DE_S/` without the CSVs and it reads fine, then fails on first evaluation —
and what you gain is that a diff shows logic changes only and an input can be swapped in place.
**Every file but `model_point_table.csv` carries a final `provenance` column**, one tag per row —
delib's second ruling, asserted by the conventions suite; a model point is a *configuration*
rather than an assumption, and that is the only exemption.

**Two of the nine carry a time-like key, and they are keyed differently.** `surplus_table.csv`
is keyed on `t` itself — the model's projection index, read as the projection **year** `k`, the
grid the declared rate is quoted on — so it is **0-based** like the frame and its first row is
`t = 0`; `behaviour_table.csv` is keyed on `dur`, the contractual **policy year**
`duration(t) + 1`, which is 1-based, so its first row stays `dur = 1` and its values were
not moved. Neither file was re-keyed when the grid went monthly: both are annual tables of an
annual contract, and both are read through the annual clock. `rentenfaktor_table.csv` is keyed on the
conversion `age`, which is no time index. On `model_point_table.csv`, `duration_m_init` is the
**elapsed count of policy months**, read as its completed years `duration_init() = duration_m_init // 12`,
and `zuzahlung_end_m` the **last policy month** with a *Zuzahlung*, read as the elapsed
policy-year count `zuzahlung_end_dur() = zuzahlung_end_m // 12`; both counts of years are already
0-based by nature, so neither shifts; `issue_year` is a calendar year, and `issue_age` and `ret_age` are ages.

| File | Contents | Provenance |
|---|---|---|
| `model_point_table.csv` | Twenty-four model points, the fourteen of the tariff and behind them the ten schema points of the schema build, each computed as the point it descends from (`technical-notes.md`); the tariff's 25 attributes, the common columns of the schema build and the eight columns of the class the build added each, every one opening at the valuation date 1 January 2027 (`issue_year + duration_m_init / 12 = 2027`). **Point 1 is the worked-example anchor cell** (M45 → 67, concluded 2027, 6 000 € annual + 4 000 € *Zuzahlung*, 2 % *Dynamik*, `rechnungszins` 1,00 %, no riders). Points 2–14 exercise the *Einmalbeitrag*, all four payment frequencies, all three in-force shapes, a part-paid-up book as two points (6 and 14), the survivor's annuity and the *Rentengarantiezeit* separately and together, both age-floor cohorts, four guarantee vintages, and four boundary cases | anchor cell **[std]**, the technical notes' worked example |
| `surplus_table.csv` | `decl_rate` and `ann_bonus_rate` by scenario and `t`. **Its `t` is the model's own projection *year* `k` and is 0-based**, running 0…94: the 2,60 % band is `t = 0…9`, the 2,40 % band `t = 10…19`, 2,20 % thereafter | **[std]** — 2,60 % / 2,40 % / 2,20 % declared, 1,0 % *Überschussrente*. A scenario, not a forecast: **no declared rate specific to a Basisrente was established anywhere in the delib corpus**, and the sibling files' rates are Schicht-3 and endowment figures that must not be relabelled |
| `rentenfaktor_table.csv` | `rf_curr` by scenario and conversion age 60–75 | **[std]** — 31,50 € at 67, graded 3,5 % per year of age; the `low` scenario is 0.88 of it, and exists so model point 13 exercises the other branch of the `max`. **No *Rentenfaktor* level, range or time series exists anywhere in the delib corpus**, for this or any product (gap 4) |
| `charge_table.csv` | One row per cost group, keyed by `cost_group`, with the one cost item the groups differ in, `charge_acq_bsum_once`; the other account charges, the *Schlussüberschussanteil* and the insurer's own expense and commission scale are equal in both groups and are rows of `param_tariff_type.csv` | `charge_acq_bsum_once` 25 ‰ (and 40 ‰ pre-LVRG) is [R16] [REG-R16] [REG-R20]; **every other cost item is [std]**. Two cost groups ship, `de_basis_std` and `de_basis_zill40`, so the in-force cohorts carry their own cap |
| `behaviour_table.csv` | `bf_rate` and `zuz_take_up` by `dur`, the **policy year** `policy_year(t)`. `dur` is a contractual 1-based label and **not** the frame's `t`, so the file starts at `dur = 1` and is unaffected by the 0-based index | **[std]**, and **no observed range exists**: no German insurer publishes a *Beitragsfreistellung* rate or a *Zuzahlung* take-up for this product (gap 3). The shape is argued from the product's structure; the levels are invented |
| `prem_freq_table.csv` | The instalments a year and the *Ratenzahlungszuschlag* by payment frequency: 1,000 / 1,020 / 1,030 / 1,050 | **[std]** — the *Ratenzahlungszuschlag* on the *laufender Beitrag* alone; German market convention, no tariff sheet was reached |
| `option_table.csv` | One multiplicative factor per option key | **[std]** — the *Rentenfaktor* reductions for a *Rentengarantiezeit* and a survivor's annuity, anchored on a Schicht-3 illustration that is [unverified] and expressly not transferable |
| `param_tariff_type.csv` | The tariff-type parameters by `item`, each with its `value`, `basis` and `provenance`; the house-wide and technical items, the check tolerance `check_tol` among them, are in the core file `core/Core/Data/param_core.csv`; `uv run python tools/params.py basisrente` lists every item the tariff reads with its value, layer, basis and provenance | `mort_table` `dav2004r_proxy`: the table choice, the proxy of DAV 2004 R of the core's table factory, read at the model point's sex and birth year, its parameters rows of `core/Core/Data/param_tables.csv`; `mort_be_factor` 1.15: a Setzung, the step from the first-order annuitant table up to a best estimate, as RV's [R17] [REG-R47]; every other row with its basis tags in its provenance |
| `generation_table.csv` | The tariff generations of the class by `tariff_generation`, `2005` to `2025`, each with its window of issue years, `first_issue_year` to `last_issue_year`, and its *Rechnungszins*; read by `Data.generation_table()`, the rate of the point's generation by `generation_rechnungszins()`, which no formula reads | Decision of the owner, 2026-11-27, on every row |

## The published checks

Six identities, each a `bool` over the whole projection with a per-period residual companion,
compared against `roll_fwd_tol()` = 1e-8 (`check_tol`, an item of the core file `param_core.csv`) scaled by the run's own magnitude so the tolerance means
the same thing on a 300 € contribution and on a 30 826 € one.

**The residual's argument follows its cells' clock.** Three take a **month** — the cash flow
statement, the two policy ledgers and the *nicht kapitalisierbar* limb are statements about
payments and payments are monthly — and three take a projection **year**, because the
*Deckungskapital*, the conversion and the *Überschussrente* move once a *Versicherungsjahr* and
have nothing to say about a month. Calling one with the other's index is a category error rather
than a rounding question, which is why the two families are named in the table below.

**delib ruling 1 — the `check_net_cf()` identity, in one line:** `net_cf(t) = premiums
− claims_death − claims_annuity − claims_survivor − expenses − commissions`, read
from `result_cf()`'s **own published columns** rather than from the cells that produced them, so
a column added to the frame but not to `net_cf`, a mis-signed column, or one whose cells and
frame entry have drifted apart all leave a residual; `pols_if`, `pols_paying` and `av` are two
counts and a balance and are excluded by construction. The headline number of a cash flow model
must not be the one quantity nothing checks.

| Check | Clock | The identity it closes |
|---|---|---|
| `check_net_cf()` | month | the line above, at every `t` |
| `check_pols_roll_fwd()` | month | `pols_paying + pols_paidup = pols_if`, and `pols_if(t+1) = pols_if(t) × (1 − mort_rate_mth(t))` — `bf_rate` absent |
| `check_no_capital()` | month | no payment other than a monthly annuity instalment, a guarantee continuation or a survivor's single premium; `claims_death = 0` where the rider is off or `t ≥ t_conv()` |
| `check_av_roll_fwd()` | year | `av_at(k+1, "BEF_PREM") = av_at(k, "AFT_INT") × (1 − mort_rate(12k))` before `k_conv()`; the account emptied at `k_conv()`; `av(k) = 0` after it |
| `check_conversion()` | year | the whole fund converts **exactly once**, at `k_conv()`, at `rentenfaktor_applied()`; residual zero at every other `k` |
| `check_annuity_roll_fwd()` | year | `ann_pp(k) = ann_pp(k−1) × (1 + ann_bonus_rate(k−1))` in payment (on `surplus_use_payout` = `volldynamisch`: `ann_pp(k) = ann_guar_pp() + ann_sur_pp(k)`, the whole annuity rising by `sur_ann_growth` a year), `12 × ann_mth_pp(t) = ann_pp(k)` across the year's months, nothing in payment before `t_conv()`, and `pols_gtd = 0` past `gtd_end_t()` |

`check_no_capital()` is **structural rather than arithmetic** — trivially zero on the anchor by
construction, and published anyway, because what it guards against is not a slip but an edit.

## Modules that are off in the base run

Three constructions are implemented and inert on the anchor, so the base run reproduces the
worked example while the machinery stays visible and testable.

| Module | Switch | Off | What it does |
|---|---|---|---|
| Survivor's annuity | `survivor_share` (model point) | `0.00` | Turns on `claims_death` at `elig_surv_prob × mort_rate_mth(t) × av_at(proj_year(t), "AFT_INT")` and reduces the *Rentenfaktor* through `rf_option_factor()`. Model points 3 and 12 set it to 0.60 |
| *Rentengarantiezeit* | `guarantee_period_m` (model point, in months) | `0` | Turns on the `pols_gtd` ledger and `claims_survivor`, and reduces the *Rentenfaktor*. Model points 4 and 12 set it to 120 and 240, 10 and 20 years; the model counts in whole years, `guarantee_period_y() = guarantee_period_m // 12` |
| BUZ | `buz_prem_share` (model point) | `0.00` | Read by `prem_total_pp` alone, which enters no cash flow. Model point 11 sits at 0.49, the statutory boundary [R1] |

`elig_surv_prob = 0.55` is a row of `param_tariff_type.csv` and is **inert on the anchor**, carried so
that model points 3, 4 and 12 can exercise it: on model point 3, setting it to zero removes the
whole of `claims_death` and moves no other column, the annuity staying reduced by the option
factor because a German tariff pays for the cover out of the annuity whether or not a survivor
is ever found. Three further constructions are **not** implemented and each absence is a
decision: the *Wiederinkraftsetzung* (no window was established), a provider transfer (gap 13)
and the *Versorgungsausgleich* (gap 14).

**A fourth is not implemented and is the one that is easy to misread as a prohibition: the
*Kleinbetragsrenten-Abfindung*.** German law permits it in Schicht 1 — § 10 Abs. 1 Nr. 2 Satz 3
EStG carries an express de-minimis exception to the *Kapitalisierungsverbot*, on the
§ 93 Abs. 3 **Satz 2 oder 4** EStG mechanics [R1] [R23] [REG-R42] — so its absence here is a
**[std]** decision and not a consequence of *nicht kapitalisierbar*. **Two of the three reasons it
was given have since been answered.** The threshold is no longer contested: § 93 Abs. 3 Satz 2 Nr. 1
puts it at **1,5 % of the monthly *Bezugsgröße* of § 18 SGB IV** [R23]. Whether a Basisrente AVB
offers the *Abfindung*, and on whose election, is no longer unknown: one retrieved wording offers it
[S1], and the GDV model conditions draft it as the **insurer's** right and not the policyholder's
[S12] — which is itself a reason a projection cannot assume take-up. The reason that stands is the
third: `Riester_DE_S` already carries the mechanic, computing the test rather than assuming it. So every model point here annuitises
its whole capital, model point 10 — 300,00 € a year — included. **`check_no_capital()` is
therefore a statement about this implementation and not about German law**, and a user who needs
the branch should copy `Riester_DE_S`'s `is_kleinbetrag()` / `commutation_pp()` pair. This is a
named model risk.

## Sign convention

`net_cf` is **income positive** — *laufende Beiträge* and *Zuzahlungen* in, death benefits,
annuity instalments, survivor continuations, expenses and commission out — which is the
library-wide sign. `liability_cf` publishes the same stream outgo-positive,
`liability_cf(t) = −net_cf(t)` exactly, and both are columns of `result_cf()` so the identity is
verifiable in the frame rather than only in prose. A Solvency II best estimate is
`Σ v(t) × liability_cf(t)` over the relevant risk-free term structure, plus a risk margin
[REG-R1] [REG-R2] [REG-R6]; nothing here discounts, and no *Deckungsrückstellung*,
*Zinszusatzreserve* or SCR is computed [REG-R14] [REG-R17]. Unlike `TD_FR_S`, `expenses` does
**not** include the commission: the notes' cash flow statement carries them as two lines and
`net_cf` subtracts each once.

The shape to expect on the **monthly** frame is a saw-tooth: the whole *Versicherungsjahr*'s
*Beitrag* and *Zuzahlung* land in the first month of each projection year and nothing else does,
so that month is strongly positive and the other eleven — a twelfth of the maintenance expense
and the month's deaths — are slightly negative, at −5,00 € on the anchor's first year against
+4 450,15 € in its first month. `result_cf_annual()` gives back the familiar annual shape: a
first-year strain that is **all commission** — the *Zillmerung* instalment of 818,97 € is an
account deduction and costs the insurer nothing — then twenty-one years of positive
accumulation-phase margin, then a long negative payout tail from `k = 22`, now paid one
instalment at a time.

**Result columns of the schema build.** Behind the columns of its statement `result_cf()` carries eight more, `res_tariff`, `zzr`, `claims_rider`, `claims_commutation`, `transfer_in`, `transfer_out`, `fees_event` and `premiums_topup`, the result columns the schema of the result tables gives this product class (`docs/vorbau.md`). All are **zero in every month** and stand outside `net_cf`, `liability_cf` and every check: the model computes none of them yet. The technical notes list them with the quantity each is to hold.

## Naming

Cells follow lifelib's `basiclife/BasicTerm_S` wherever that model has an analogue and
`savings/CashValue_SE` for the account-value vocabulary: `pols_*` for policy counts, plural
nouns for cash flows, `*_rate` for rates, `*_pp` for per-policy amounts, `claims(t, kind)` with
an uppercase `kind` string, `pols_if_at(t, timing)` and `av_pp_at(t, timing)` for the within-year
reads, and `check_*()` as a bool over all `t` with `check_*_resid(t)` beside it. The notes use
compact actuarial symbols; the mapping lives in the `Projection` docstring, and four cases
needed care:

| Notes | Cells | Why |
|---|---|---|
| `A^p(t, ·)` vs `A^f(t, ·)` | `av_pp_at` / `av_pu_at` / `av_at` | Per **paying policy**, the premium-free block at **fund** level, and the fund-level total. Not three spellings of one quantity: only the third rolls forward on mortality alone, and collapsing the first two is the third pitfall |
| `f(t)` | `bf_rate` | Emphatically **not** `lapse_rate`. There is no lapse decrement on this product and no cells of that name anywhere in the model; a freeze is a transfer between ledgers, not an exit |
| `P(t)`, `Z(t)` | `prem_pp` / `zuz_pp` / `prem_total_pp` | Three different amounts: the *laufender Beitrag* with its frequency loading, the behavioural *Zuzahlung* with its take-up, and the total contribution including a BUZ premium that enters no cash flow |
| `q^t(x)`, `q(t)` | `mort_rate_at_age` / `mort_rate_base` / `mort_rate` / `mort_rate_mth` | The generational table rate at an age, read at `birth_year()` on the own sex, that rate in the year month `t` falls in, the best estimate after `mort_be_factor`, and the geometric twelfth the recursion applies; all four are the core's. The first three are **annual**; only the last is a monthly rate. The guaranteed *Rentenfaktor* stands on first-order DAV 2004 R, which the table proxies, and the projection runs on the last |

**The chassis, and who else in delib is on it.** The mechanics here are those of an ordinary
German deferred annuity: `RV_DE_S` (`klassische_rentenversicherung`) is the same chassis
without the Schicht-1 constraints — full *Kapitalwahlrecht*, a *Rückkaufswert*, free
beneficiary designation — and `KLV_DE_S` carries the *Überschussbeteiligung* machinery both
inherit. The survivor's single premium this model books and does not project is an immediate
annuity, `Sofort_DE_S`; the BUZ it carries only as a premium share is `BU_DE_S`; the asset
forms it does not model are `FRV_DE_S` and `Index_DE_S`. `Riester_DE_S` is the other certified
layer and the useful contrast: a statutory *Beitragserhaltungsgarantie* and a permitted 30 %
*Teilkapitalauszahlung*, neither of which this product has, and a *Kleinbetragsrenten*
commutation, which it **does** have in law [REG-R42] and does not have in this model.
The model point's `policy_id` drives no formula and is exposed rather than dropped, because a
silently missing column is worse than an inert one. `sex` enters the best-estimate mortality, the table
read on the insured's own sex (values package of the table factory, open point 10), and the first-order
tariff rate of the generations 2005, 2007 and 2012 only, which keep the own sex; from the generation 2013
the first-order rate is the unisex blend and `sex` enters no tariff rate, as unisex is mandatory for
contracts concluded from 21 December 2012 [REG-R34]. The *Rentenfaktoren* are unisex in every
generation, and a man and a woman with the same fund convert to the same annuity.

## Standardizations used

Every row is **[std]** — a parameter or convention chosen where the sources are silent,
proprietary or unreachable. Nothing here is a market observation.

| Standardization | Value | Rationale |
|---|---|---|
| Mortality table | `dav2004r_proxy` of the core's table factory: `0.008 × 1.11^(x − 65)` for a man in the base year 2005, a woman at 0.6 of it, ages 0–120 | DAV 2004 R is the DAV's property and is cited, never shipped [R17]. The proxy is shared with RV and redrawn with round parameters at the acceptance of the table factory's values package (Moritz, 2026-11-18); read at the own sex and the birth year |
| Improvement trend, and the terminal age | The table's: 2,5 % p.a. to age 75, linear to 1,25 % at 90 and to 0 at 120, from its base year 2005; `q = 1` at 120 (`omega_age() = 121`, the table's end age) | The trend keeps the basis generational, which is what a replacement must preserve; it is a piecewise-linear simplification of DAV 2004 R's own trend functions and a stated model risk. The table's closure at 120 is what makes the decrements sum to one |
| Best-estimate factor | `mort_be_factor = 1.15` | The step from the first-order annuitant table, whose margin is mortality below expectation, up to a best estimate, on the insured's own sex; the same step as RV's on the same table; the single largest unanchored number in the payout phase |
| First-order male share `unisex_mix_male` | 0,45, on the unisex blend of the first-order tariff rate of the generations 2013, 2015, 2017, 2022 and 2025 (the neutral value included); the generations 2005, 2007 and 2012 keep the own sex | **[std]**: 50 % men in the portfolio plus five percentage points of safety margin in favour of women; decision of the owner, 2026-11-30 |
| Declared *laufende Verzinsung* | 2,60 % (t 1–10), 2,40 % (11–20), 2,20 % after | A scenario set above the 1,00 % *Höchstrechnungszins* by a plausible surplus margin and graded down, so the guarantee does not bind on the anchor. **No Basisrente declared rate exists anywhere in the corpus** |
| *Schlussüberschussanteil* and *Überschussrente* | 4,0 % of the fund at *Rentenbeginn*; `ann_bonus_rate = 1,0 %` p.a. compounding | The single-date allocation is a contract fact [R15] and the 4,0 % has nothing behind it. The uplift makes a *teildynamische Rente*; the form *volldynamisch* is built (`sur_ann_growth = 1,5 %` a year on the whole annuity, no extra annuity at *Rentenbeginn*), and it would consume the whole first-order margin and *konstant* none, and 1,0 % is deliberately in between; the form *konstant* is built too (`sur_ann_rate = 12 %` of the guaranteed annuity from *Rentenbeginn* on, flat, a point in payment keeps its stated *Überschussrente*) |
| *Aktueller Rentenfaktor* | 31,50 € at 67, graded 3,5 % per year; `low` = 0.88 × base | Set **above** the guaranteed 28,00 € so `max(gtd, curr)` is visibly operative, and the `low` scenario below model point 13's 34,00 € so the other branch ships |
| Guaranteed *Rentenfaktoren* | 26,00 € to 34,00 € across the model points | Inside the argued 24 € – 34 € band for a *klassisch* tariff converting at 67. **One market level now exists and it sits at the bottom of that band**: a guaranteed 24,94 € per 10 000 € at 67 on a 2025 fund-linked contract [S13]. The shipped values were **not** re-calibrated in this pass — a change would move the worked example and its golden tests — so the anchor's 28,00 € should be read as above the one observed level (gap 4) |
| Account charges β, γ, u | 7,5 % of each *Beitrag* and *Zuzahlung*; 0,35 % p.a. of the *Deckungskapital*; 36,00 € p.a. per policy, inflating | Mid-points of the argued 5 % – 10 % and 0,2 % – 0,6 % bands, and a placeholder *Stückkosten* charged to **both** ledgers, which is the economic content of a freeze |
| *Zuzahlung* acquisition charge | 2,5 % of each *Zuzahlung* | A top-up carries its own single charge instead of a share of the *Zillmerung*; whether *Zuzahlungen* enter the *Beitragssumme* at all was not established (gap 8) |
| *Zillmerung* spread, and the *Beitragssumme* it runs on | `acq_spread_years = 5` years of the **contract**; `S` = the escalating premiums to `ret_age`, **excluding** *Zuzahlungen* | **The five years are no longer [std].** The AltZertG's own rule does not reach a Basisrente, but VVG § 165 Abs. 2 with § 169 Abs. 3 does, and two retrieved wordings state it [R10] [R14] [S1] [S12] — with the qualification, from the GDV conditions, that a premium term shorter than five years shortens the spread, which this model does not implement. **Whether *Zuzahlungen* enter `S`** is still not established (gap 8); excluding them is the conservative reading, and `S` is the base of both the 25 ‰ cap and the initial commission |
| The option factors | *Ratenzahlungszuschlag* 1,000 / 1,020 / 1,030 / 1,050; `guarantee_period` 1,000 / 0,995 / 0,974; `survivor` 1,000 / 0,930 | The frequency ladder is a German market convention carried from the sibling delib corpus, with no tariff sheet behind it. The two *Rentenfaktor* reductions are anchored on a Schicht-3 illustration that is [unverified] and expressly not transferable, and the survivor factor has no anchor at all |
| Insurer expense scale | Acquisition 250,00 € at inception; maintenance 60,00 € and annuity administration 36,00 € p.a., inflating at 2,0 % | Round-number placeholders; the payout phase is administratively cheaper than the accumulation phase |
| Commission scale | 2,5 % of `beitragssumme()` at inception, 1,5 % of premiums plus *Zuzahlungen* from the second policy year | The initial rate is sized to the *Zillmerung* cap, which is the German design — and a carrier's published *Abschluss- und Vertriebskosten* of "*2,50 % der vereinbarten Beiträge*" now sits exactly on it [S13]. [S2]'s 1 575 € specimen stays [unverified]; **no renewal level was established**, and the one retrieved schedule has no renewal line at all |
| *Beitragsfreistellung* rate | 4,0 % (years 1–5), 3,0 % (6–10), 2,0 % (11+) | Shape argued from the product's structure — penalty-free and reversible early, nothing realisable to leave for late. **The levels are invented** (gap 3) |
| *Zuzahlung* take-up | 0.70 (1–5), 0.85 (6–15), 0.90 (16+) | A utilisation rate, not a contract term. Rising because the contract and the habit bed in |
| Eligible-survivor probability | `elig_surv_prob = 0.55` | In substance a marriage-survival probability. **One of the most consequential [std] numbers in the whole delib library** |
| Annuity timing | One instalment a month, **in advance**, on `pols_if(t)` | The **compression** onto an annual grid is gone: the monthly step pays the instalment to whoever is alive at the start of each month, which is what the contract promises and is worth 4 457,98 € of the anchor's payout phase. What stays **[std]** is *vorschüssig* against *nachschüssig* — no German convention was established (gap 21) — and paying in arrears instead would move the annuity by about one month's interest |
| Processing order and age basis | The contribution in the year's first month, interest at year end, death at the end of each month, the freeze after the last month's deaths; age last birthday at conclusion, stepping on the anniversary | The order is declared once and asserted, because every roll-forward identity depends on it. No German age convention was established, and mortality here drives the annuity's duration rather than a benefit amount, so a half-year offset is second order |
| The fourteen model points of the tariff | — | Configurations, not observations: no carrier's entry ages, premium minima, permitted *Rentenbeginn* range or option terms were established (gap 1, gap 8) |
| The *Kleinbetragsrenten-Abfindung* left unimplemented | — | Schicht 1 permits the commutation at 1,5 % of the monthly *Bezugsgröße* [R23] [REG-R42]; the model omits it because `Riester_DE_S` carries the mechanic, and because the retrieved wordings make it the **insurer's** election rather than the policyholder's [S12], so there is no take-up assumption to make. The only absence in this model that German law does not compel |

The only quantities that are **not** standardizations are the 25 ‰ and 40 ‰ *Höchstzillmersätze*
[R16] [REG-R16] [REG-R20], the `rechnungszins` ladder of *Höchstrechnungszins* vintages [R16]
[REG-R14] [REG-R15], **the five-year *Zillmerung* spread** [R14] [S1] [S12], and the structural
rules — the five prohibitions and the absences they impose, the *Beitragsfreistellung* right, the
closed list of permitted survivors, the annuity-only payout **as this model implements it**, the
`max` conversion, the single-date terminal bonus and the 50 % BUZ ceiling. The annuity-only payout
is the one item on that list that law only *mostly* compels: the *Kleinbetragsrenten-Abfindung* is
the exception, and leaving it out is the **[std]** row above. The single-date terminal bonus has
since acquired a statutory address as well as a structural one: VVG § 153 Abs. 4 makes the end of
the accumulation phase the allocation date for an annuity contract [R15].

**Two levels a retrieved document does not agree with, left unchanged in this pass.** A carrier's
published *Muster*-PIB gives a **guaranteed *Rentenfaktor* of 24,94 €** per 10 000 € at 67 on a 2025
contract, below the 28,00 € the anchor guarantees and well below model point 13's 34,00 € [S13]; and
the same sheet's *Verwaltungskosten* are **7,00 % of premiums paid** and up to **3,80 % p.a. of the
fund**, against this model's β of 7,5 % and γ of 0,35 %, with **1,50 % of the annuity** in the payout
phase against a flat 36,00 € here. The comparison is not like for like — that carrier's product is
fund-linked and its fund percentage includes fund charges — but the direction is clear and it is
recorded rather than acted on, because moving a level moves the worked example and its golden tests.

## Tests

`tests/test_basisrente_de.py` asserts the eighteen printed rows of the notes' worked example to
the cent and `pols_if` to six decimals — its golden dictionaries are keyed by the 0-based `t`,
so the anchor's rows run 0 to 75 — the totals over all seventy-six years at full
precision (and that the sum of the rounded cells really does differ, in three of the six money
columns), the *Einmalbeitrag* variant's ten printed rows and its own totals, the model point 13
conversion table with both branches of the `max`, the notes' three independent checks rebuilt
from the charge scale up, the two closure identities — decrements summing to 1,000000 and the
Total row reconciling — and all six `check_*` identities with their residuals. Beyond the worked
example it asserts **one test per listed modeling pitfall**: no surrender value at any duration
and none of the names that would carry one; the *Beitragsfreistellung* absent from the in-force
roll-forward; the two account blocks not averaged; the account charges invariant in `expenses`;
the *Zillmerung* spread over five contract years and capped; the declared rate as a `max` and
not a sum; the premium stream keyed to the policy duration and stopping at *Rentenbeginn*; the
*Ratenzahlungszuschlag* on the *laufender Beitrag* alone; no death benefit with the rider off;
the death benefit conditional on an eligible survivor and never a lump sum; the conversion
invariant to `mort_be_factor`; the annuity booked in advance on the opening count; both branches
of `max(garantiert, aktuell)`; the *Rentengarantiezeit* running from *Rentenbeginn* and never
commuted; the generational table; the guarantee vintage attaching at conclusion; and the BUZ
carried as a premium share that reaches no cash flow.

```bash
python -m pytest lifelib/libraries/delib/tests/test_basisrente_de.py -q
python -m pytest lifelib/libraries/delib/tests/test_model_conventions_de.py -q -k Basis_DE_S
```

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-basisrente-r1
[R10]: #delib-basisrente-r10
[R14]: #delib-basisrente-r14
[R15]: #delib-basisrente-r15
[R16]: #delib-basisrente-r16
[R17]: #delib-basisrente-r17
[R18]: #delib-basisrente-r18
[R23]: #delib-basisrente-r23
[REG-R1]: #delib-reg-r1
[REG-R14]: #delib-reg-r14
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R17]: #delib-reg-r17
[REG-R2]: #delib-reg-r2
[REG-R20]: #delib-reg-r20
[REG-R24]: #delib-reg-r24
[REG-R28]: #delib-reg-r28
[REG-R34]: #delib-reg-r34
[REG-R39]: #delib-reg-r39
[REG-R42]: #delib-reg-r42
[REG-R47]: #delib-reg-r47
[REG-R49]: #delib-reg-r49
[REG-R6]: #delib-reg-r6
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->
