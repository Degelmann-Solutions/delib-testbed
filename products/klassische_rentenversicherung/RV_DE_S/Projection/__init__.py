# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The by-policy projection of the :mod:`~.RV_DE_S` model.

The Space is parameterized by ``point_id``, so ``Projection[1]`` is an ItemSpace
projecting model point 1::

    >>> Projection[1].result_cf()          # the worked example's anchor cell
    >>> Projection.point_id = 6            # or switch the default

.. rubric:: Two clocks: a monthly frame over a mostly annual product

``t`` counts **policy months** from inception and is **0-based**: ``t = 0`` is the first
policy month. ``proj_len() = 12 x proj_len_y()`` is the **exclusive** end of the frame, so
``result_cf().index[-1] == proj_len() - 1``, and ``proj_len_y() = omega_age() - issue_age``
is the number of policy **years** behind it. A life annuity has no term, so the projection
ends where the annuitant cannot survive further rather than at a fixed horizon: on the
anchor cell, ``t = 0 ... 851``, seventy-one policy years running to attained age 121. A
new-business model point opens at ``t = 0``; an in-force point that has run ``duration_init``
complete policy years opens at ``t = t_start() = 12 x duration_init``, carrying its opening
balances on the model point. That is what lets one generational mortality surface and one
declared-rate path serve a book of mixed vintages.

**Almost nothing on this product is monthly, and the argument of a cells says which it is.**
Cells that state an **annual account** take a 0-based policy year ``k`` — the premium and its
whole decomposition, the *Deckungskapital*, the *Ansammlungsguthaben*, the § 169 Abs. 3
spread account, the declared rate and the interest surplus, the surrender value, the death
benefit, the *Beitragsfreistellung* election and the *Überschussrente* step. Cells that
state a **month** take ``t`` — the in force, the three decrements, the claims, the annuity
instalment, the expenses and every ``result_cf()`` column. ``duration(t) = t // 12`` is the
bridge, ``policy_year(t) = duration(t) + 1`` is the contractual 1-based label,
``age(t) = age_y(duration(t))`` and ``calendar_year(t) = calendar_year_y(duration(t))`` both
step on the **anniversary**, and ``is_anniv(t) = (t % 12 == 11)`` marks the month the annual
machinery acts in.

The decrement rates keep the library's two speeds: ``mort_rate(t)`` and ``lapse_rate(t)``
return the **annual** rate of the policy year — the vectors the notes tabulate and
``result_pols()`` prints — while ``mort_rate_mth(t)`` and ``lapse_rate_mth(t)``, each
``1 - (1 - r)^(1/12)``, are what the recursion applies, so twelve of each compound back to
the year. That is what leaves the whole annual layer **bit-identical** to the annual-step
model this replaced, on all fourteen model points: ``pols_if`` at every anniversary, both
account balances, the § 169 floor, the surrender value, the conversion capital and the
*Rentenfaktor* are unchanged, and ``result_pols()`` is row for row the table it was.

Two rates of 1 are **certainties rather than rates** and are placed in the anniversary month
instead of being twelfth-rooted: the terminal ``q = 1`` of the mortality proxy, which is the
table's closure convention, and the § 165 cash-out, which is a dated contractual act.
Spreading either geometrically would empty the cohort eleven months early.

.. rubric:: What the monthly grid changed, and what it did not

It did not change the premium. § 12 Abs. 1 VVG makes the *Versicherungsperiode* the **year**
for this tariff, the *Beitrag* is payable in advance for it, and the *Deckungskapital* the
whole model turns on is defined at anniversaries and nowhere between them — so
``prem_due(t)`` is true in the first month of each paying year and nowhere else, and premium
income is identical to the annual-step model's. The *Ratenzahlungszuschlag* remains the whole
of what the *Zahlweise* does here. (``KLV_DE_S`` is the contrast: there the ``echt`` reading
makes the period genuinely monthly, two model points differ in nothing else, and the
instalment stream is in the frame.)

It did not change what a claim is **paid**. § 169 Abs. 3 VVG strikes the value *zum Schluss
der laufenden Versicherungsperiode* and not at the cancellation date, so a policy leaving in
any month of policy year ``k`` is paid ``cv_pp(k)`` or ``db_pp(k)`` — the year-end value it
paid the year's premium in advance for — plus, where a terminal bonus is stated before the
*Rentenbeginn*, its pro rata share ``term_bonus_exit_pp(k)``, and, where a bonus annuity is
allotted before the *Rentenbeginn*, its full bonus reserve ``bonus_capital_exit_pp(k)``. What moved is **when** the claim
falls and **how many policies are exposed** to it.

Three things did change, and they are the point of the conversion.

- **The annuity is monthly, and is now paid monthly.** ``annuity_pp(t)`` is one instalment,
  ``G + U(k)``, paid in advance at the beginning of the month on ``pols_annuity(t)``. The
  annual-step model paid ``12 (G + U)`` at the start of each payout year — a compression
  carried as a **[std]** that was generous to the payout phase by roughly half a year's
  interest on a year's annuity and by a full year of survivorship on instalments a decedent
  did not live to collect. On the anchor cell the annuity outgo falls from 23 417,74 € to
  23 029,38 €, and it falls on every one of the twelve model points that pay an annuity.
  The *Rentengarantiezeit* is now ``12m`` guaranteed **instalments** rather than ``m``
  annual lumps.
- **The decrements compete monthly.** Deaths and surrenders are taken in the same order as
  before — deaths first, surrenders on the survivors of them — but twelve times a year rather
  than once, so a life that the annual ordering would have counted as a death may surrender
  first. The **total** exits are unchanged at every anniversary; the split moves, by 11,98 €
  of claims from death to lapse on the anchor cell.
- **Expenses are borne for the months a policy was there.** ``expenses_pp(t)`` is a twelfth
  of the year's amount, inflated by ``(1 + expense_infl())^duration(t)``, so a policy leaving
  mid-year no longer bears a full year of administration. The anchor cell's expenses fall
  from 1 660,96 € to 1 637,92 €.

The *Rentenbeginn* falls at the **end of the deferment period** of ``n = aufschub_y`` years,
which is the end of month ``12n - 1`` and the same instant as the start of month ``12n``.
Accumulation months are ``t < 12n``; payout months are ``t >= 12n``. The *Kapitalabfindung*
is paid in month ``12n - 1``; the first annuity instalment falls in month ``12n``. On the
anchor cell ``n = 17``, the *Rentengarantiezeit* covers ``t = 204 ... 323`` and the
survivor-weighted annuity runs from ``t = 324`` to ``t = 851``.

.. rubric:: Two frames, and the third

:func:`result_cf` is the **monthly** cash flow statement and carries the six flows that cross
the contract boundary. :func:`result_cf_annual` sums it into policy years, which is the view
the technical notes' worked example is stated on. :func:`result_pols` is the **annual state**
behind both — the rates, the premium decomposition, the three account balances per policy and
at fund level, the year's credits, the surrender value and the death benefit — indexed by the
1-based ``policy_year``. The account movements ``av``, ``av_sur``, ``prem_to_av``,
``int_credited`` and ``bonus_credited`` live there and not in the cash flow statement: they
move once a year, and a cash flow statement whose columns do not all sum to its bottom line is
one a reader has to know which columns to skip.

.. rubric:: Input data

Inputs are **external files**: plain CSVs living in the model folder's parent directory,
``products/klassische_rentenversicherung/``, read at run time rather than stored inside the
model. The model folder therefore holds nothing but formulas — no ``_data/``, no IOSpec, no
embedded values — so a diff of the model shows logic changes only, and an input can be
edited or swapped without rewriting the model. This follows ``annuallife.TradLife_A``;
contrast ``basiclife.BasicTerm_S``, which keeps its inputs *inside* the model.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``RV_DE_S`` folder without its parent's CSVs produces a model that reads and then fails on
first evaluation.

Each table has a filename Reference and a reader Cells, both on :mod:`~.RV_DE_S.Data`,
reached here through the ``data`` Reference:

========================  =================================  ==========================
Reference                 Cells                              File
========================  =================================  ==========================
model_point_file          data.model_point_table()           model_point_table.csv
decl_rate_file            data.decl_rate_table()             decl_rate_table.csv
rentenfaktor_file         data.rentenfaktor_table()          rentenfaktor_table.csv
charge_file               data.charge_table()                charge_table.csv
lapse_file                data.lapse_table()                 lapse_table.csv
prem_freq_file            data.prem_freq_table()             prem_freq_table.csv
param_file                data.param()                       param_tariff_type.csv
========================  =================================  ==========================

.. rubric:: Naming

Cells names follow lifelib's ``basiclife.BasicTerm_S`` and ``savings.CashValue_SE``
wherever those models have an analogue — ``pols_*`` for policy counts, ``av_*`` for account
values, plural nouns for cash flows, ``*_rate`` for rates, ``*_pp`` for per-policy amounts,
``claims(t, kind)`` with an uppercase ``kind`` string, ``av_pp_at(t, timing)`` and
``pols_if_at(t, timing)`` for the within-year reads. The technical notes use compact
actuarial symbols instead. The mapping is:

==========================  ==============================  ==========================
Notes symbol                Cells                           Meaning
==========================  ==============================  ==========================
(none)                      model_point()                   The selected model point row
N = omega - issue_age       proj_len_y()                    Number of policy years
12 N                        proj_len()                      Exclusive end, in months
t0 = 12 duration_init       t_start()                       First projected month
k0 = duration_init          k_start()                       First projected policy year
(none)                      duration_mth(t)                 Elapsed policy months, = t
k(t)                        duration(t)                     0-based policy year of month t
t + 1 (contractual)         policy_year(t)                  1-based policy year label
(none)                      is_anniv(t)                     Last month of a policy year
x(k)                        age_y(k)                        Attained age in policy year k
x(t)                        age(t)                          The same, read at a month
tau(k)                      calendar_year_y(k)              Calendar year of policy year k
tau(t)                      calendar_year(t)                The same, read at a month
omega                       omega_age()                     End age of the table
n                           aufschub_y()                    Deferment years
m                           rgz_years()                     Rentengarantiezeit years
kappa                       (model point kapitalwahl_rate)  Commutation take-up
l(t)                        pols_if(t)                      In force at the start of month t
l(t) - D, l(t+1)            pols_if_at(t, timing)           BEF_DECR / AFT_DEATH / AFT_DECR
a(t)                        pols_annuity(t)                 Count the instalment is paid on
P(k)                        prem_pp(k)                      Gross premium in policy year k
P_sched(k)                  prem_pp_sched(k)                The premium as written at issue
(none)                      prem_inst_pp(t)                 P(k) in a due month, else 0
(none)                      prem_due(t)                     Whether P falls due in month t
phi                         prem_freq_load_mth(t)           Ratenzahlungszuschlag in month t
(none)                      prem_gross_level_pp_mth(t)      Annual premium in month t
(sum of P_sched)            beitragssumme()                 Zillmer base
alpha_total                 zillmer_amount(purpose)         Total acquisition charge
alpha(k)                    charge_acq_pp(k)                Zillmered acquisition charge (open cost repaid, if any)
alpha~(k)                   charge_acq_spread_pp(k)         Evenly spread acquisition charge
beta(k)                     charge_prem_pp(k)               Premium charge
gamma(k)                    charge_admin_pp(k)              Reserve-based charge
rho(k)                      charge_risk_pp(k)               Risikobeitrag
xi(k)                       charge_run_acq_pp(k)            Laufende Abschlusskosten (direkt)
(none)                      nar_pp(k)                       Net amount at risk
S(k)                        prem_to_av_pp(k)                Sparbeitrag
C(k)                        charge_from_av_pp(k)            Charge met from the account
V(k)                        av_pp(k)                        Deckungskapital per policy
V after prem / after int    av_pp_at(k, timing)             BEF_PREM / AFT_PREM / AFT_INT
A(k)                        av_sur_pp(k)                    Ansammlungsguthaben per policy
Vtilde(k)                   av_spread_pp(k)                 Sec. 169(3) parallel account
Delta(k)                    spread_diff_pp(k)               Vtilde(k) - V(k)
i                           int_rate(purpose)               Rechnungszins
d(k)                        decl_rate(k)                    Declared laufende Verzinsung
b(k)                        bonus_rate(k)                   max(0, d(k) - i)
q*(t)                       mort_rate_tariff(t, purpose)    First-order mortality, unisex (own sex before 2013)
(base)                      mort_rate_base(t)               Table rate, own sex, the base of q
q(t)                        mort_rate(t)                    Best-estimate mortality, annual
q^m(t)                      mort_rate_mth(t)                The monthly rate applied
(table)                     mort_rate_at_age(x)             Table rate at age x, own sex
g                           birth_year()                    Cohort the table is read at
w(t)                        lapse_rate(t)                   Surrender rate, annual
w^m(t)                      lapse_rate_mth(t)               The monthly rate applied
Dcheck(k)                   db_base_pp(k)                   Start-of-year death measure
D(k)                        db_pp(k)                        Death benefit of policy year k
Rbar(k)                     cv_tariff_pp(k)                 Tariff surrender value
Runder(k)                   cv_floor_pp(k)                  Sec. 169(3) floor
R(k)                        cv_pp(k)                        Surrender value paid
K                           capital_conv_pp()               Conversion capital
D(k)                        benefit_death_pp(t)             db_pp(duration(t)) + term_bonus_exit_pp(duration(t)) + bonus_capital_exit_pp(duration(t))
R(k)                        benefit_lapse_pp(t)             cv_pp(duration(t)) + term_bonus_exit_pp(duration(t)) + bonus_capital_exit_pp(duration(t))
(none)                      claim_kinds()                   DEATH / LAPSE / COMMUTATION
K x commuters               claims_other(t, kind)           COMMUTATION outgo
f_g                         rf_guar_pp()                    Garantierter Rentenfaktor
f_c                         annuity_rate_curr()             Aktueller Rentenfaktor
f                           annuity_rate_appl()             max(f_g, f_c)
G                           annuity_guar_mth_pp()           Garantierte Rente, monthly
U(k)                        annuity_sur_mth_pp(k)           Ueberschussrente, monthly
G + U(k)                    annuity_pp(t)                   The instalment paid in month t
(none)                      annuity_outgo(t)                annuity_payments(t), in net_cf
net_cf(t)                   net_cf(t)                       Net cash flow, income positive
liability_cf(t)             liability_cf(t)                 The same stream, outgo positive
==========================  ==============================  ==========================

Five namings needed care.

``db_base_pp`` and ``db_pp`` are two different quantities with deliberately similar names.
``db_base_pp(k)`` is the death benefit measured on **start-of-year** balances and exists
only to strike the *Risikobeitrag*, because a risk charge computed on the post-charge
balance would make the recursion circular. ``db_pp(k)`` is what a death claim actually pays,
on **end-of-year** balances. Both are published so the difference is visible rather than
buried, and **both take a policy year**: a death in any month of year ``k`` is paid
``db_pp(k)``.

``charge_*`` and ``expense_*`` are not synonyms. A **charge** is a deduction the tariff
makes from the premium or the *Deckungskapital*: it moves money inside the contract and
produces no cash flow. An **expense** is the insurer's own best-estimate outgo and is a cash
flow. ``expenses(t)`` is invariant to ``charge_admin_prem_inst`` and
``charge_admin_av_ann``; ``av_pp(k+1)`` is not. Booking the *Kostenbeitrag* as an expense
inflates outgo by the whole charge load and is the commonest way to make a German model
look conservative.

``av_pp`` and ``av_sur_pp`` are two accounts, not one balance split in two. The
*Deckungskapital* carries the guarantee and is credited at ``rechnungszins()``; the
*Ansammlungsguthaben* is the *verzinsliche Ansammlung* side account and is credited at
``decl_rate(k)`` on its own balance plus ``bonus_rate(k)`` on the *Deckungskapital*'s
post-premium base. Each has its own roll-forward check, and both checks are **annual**.

``pols_if`` and ``pols_annuity`` differ inside the *Rentengarantiezeit* and nowhere else.
``pols_if(t)`` is the start-of-month count and the weight on every cash flow of the same
``result_cf()`` row; ``pols_annuity(t)`` is the count the annuity instalment is *paid on*,
which inside the guarantee window is the annuitised count and not the survivors.

``mort_rate`` and ``mort_rate_mth`` — and ``lapse_rate`` and ``lapse_rate_mth`` beside them —
are the library's two speeds and not two spellings of one rate. The unsuffixed name is the
**annual** rate of the policy year, which is what the notes tabulate and what a reader
checking against a table wants; the ``_mth`` name is the geometric twelfth the recursion
applies. Nothing in this model applies an unsuffixed decrement rate, and nothing divides one
by twelve.

.. rubric:: The declared rate contains the guarantee

This is the first thing to get right about a German profit-participating contract and the
first listed modeling pitfall. The *laufende Verzinsung* is the *Garantieverzinsung* **plus**
the *laufende Zinsüberschussbeteiligung*, not a surplus on top of the guarantee, so::

    bonus_rate(k) = max(0, decl_rate(k) - int_rate("bonus"))

and the two credits together deliver ``decl_rate(k)`` on the post-premium *Deckungskapital*
and never more. On the anchor cell that is 1,00 % into ``int_credited_pp`` and 1,55 % into
``bonus_credited_pp`` against a 2,55 % declaration. On model point 6 — a 2,75 % legacy
vintage against the same declaration — ``bonus_rate(k)`` is **zero in every policy year**
while ``int_credited_pp(k)`` is the largest in the table. A model that credits 1,00 % *and* a further
2,55 % puts 56,90 € into the anchor cell's first year against 40,87 €, and reaches 63 882,72 €
of accumulated value at the *Rentenbeginn* against 58 895,06 € — 8,5 % too much, the whole of it
sitting in the *Ansammlungsguthaben*.

.. rubric:: The guarantee vintage is a model-point attribute

``rechnungszins()`` reads the model point, not a Reference. A German life book is a layered
stack of guarantee vintages: the *Höchstrechnungszins* applies to contracts concluded while
it is in force and existing contracts keep the rate they were written on. Points 1, 6 and 14
credit 1,00 %, 2,75 % and 0,90 % in the same run, from the same tables. Re-running point 6 from
its rolled-forward state of 1 January 2027 on a single global 1,00 % rate moves its
*Deckungskapital* at *Rentenbeginn* by −4,9 % and its *Ansammlungsguthaben* by +98 %, while the conversion capital moves by −0,5 %: the vintage error
is a **misallocation between the two accounts**, not a hole in the total, and it therefore
survives a reasonableness check on the headline figure.

.. rubric:: The within-year order, which no source fixes

Premium in advance, then the charges, then the *Rechnungszins* on what is left — all of it
once a **policy year**, on the anniversary::

    av_pp_at(k, "AFT_PREM") = av_pp(k) + prem_to_av_pp(k) - charge_from_av_pp(k)
    int_credited_pp(k)      = int_rate("res") * av_pp_at(k, "AFT_PREM")
    av_pp_at(k, "AFT_INT")  = av_pp_at(k, "AFT_PREM") + int_credited_pp(k)

**This ordering is a standardization.** No document in this product's corpus fixes the
sequence of premium credit, charge deduction and interest accrual, and it is the single most
consequential such choice in the model: crediting interest on the opening balance alone
changes year-one interest by the whole of ``i x (prem_to_av_pp(0) - charge_from_av_pp(0))``.

Two further conventions inside the decomposition are [std] and are worth naming.
``charge_risk_pp`` and ``charge_admin_pp`` are struck on **start-of-year** balances, or the
recursion is circular. And charges are met **from the premium where there is one and from
the *Deckungskapital* where there is not**: ``charge_from_av_pp(k)`` is what makes a
*Beitragsfreistellung* cost something instead of being free.

.. rubric:: The Sec. 169(3) floor, carried as a difference

The surrender value is floored at the *Deckungskapital* that results from spreading the
charged acquisition costs **evenly over the first five contract years**. The two accounts
differ only in that charge, so the model carries the difference rather than a second full
recursion::

    spread_diff_pp_at(k, "AFT_INT") = (Delta(k) + alpha(k) - alpha~(k)) * (1 + i)

with ``gamma`` and ``rho`` taken at the same euro amount in both accounts **[std]**, which
is what makes the difference exact. Two consequences are not obvious. The difference is
**large in the first five years** — on the anchor cell the whole 25 ‰ is taken in the first
year against one fifth of it — and it **never returns to zero**, because the spread account earns
the *Rechnungszins* on the amounts not yet deducted. So on a zillmered tariff with a positive
*Rechnungszins* the floor sits above the tariff *Deckungskapital* at every duration.

The floor is the § 169 Abs. 3 *Deckungskapital* **alone**: profit shares sit on top of the
statutory minimum rather than inside it. That reading lets the floor bind early and stop
binding once the *Ansammlungsguthaben* has outgrown the interest residual and the
*Stornoabzug*, so both branches of ``cv_pp(k) = max(cv_tariff_pp, cv_floor_pp)`` are
exercised on the anchor cell alone — it binds through policy year 4 (``k = 3``) and not
after. The
alternative reading, in which the floor also carries the *Ansammlungsguthaben*, is **not
implemented** and would make the floor bind at every duration.

.. rubric:: Beitragsfreistellung is an election, not a decrement

*Beitragsfreistellung* is a **deterministic election** in the contractual policy year
``pup_year`` — policy year ``k = pup_year - 1`` — rather than a rate: a scalar per-policy
account cannot carry two sub-populations with different *Deckungskapital*, and no source
establishes a rate. Both statutory branches are implemented and both are exercised:

- **Conversion** (model point 7). ``prem_pp(k) = 0`` from the paid-up year, the *Deckungskapital*
  is **reset to** ``pup_value_pp()`` — the § 165 rule that the paid-up benefit is computed on
  the § 169 Abs. 3–5 value — the *Ansammlungsguthaben* is untouched, ``spread_diff_pp`` is set
  to zero because the two accounts have merged, and ``charge_admin_pp`` switches to
  ``charge_admin_pup_av_ann``. No *Stornoabzug* is taken **[std]**: Abs. 5 is drafted for a
  payout on *Kündigung*, and here the contract continues. The reset is real money and is
  published as ``pup_uplift(k)``.
- **Cash-out** (model point 8). Where the paid-up annuity would fall below the
  *Mindestversicherungsleistung*, § 165 has the contract cashed out at the surrender value
  including profit shares instead of made paid-up. The whole surviving cohort then leaves in
  the **last month** of policy year ``k = pup_year - 2`` through the surrender decrement, at
  ``cv_pp(k)``. That is the one place ``lapse_rate`` returns 1, and ``lapse_rate_mth``
  places the certainty in the anniversary month rather than spreading it: § 165 makes the
  cash-out fall at the end of the *Versicherungsperiode*, not a twelfth of the way into it.

``pup_year`` is the **contractual policy year** of the election, so the contract is paid up
from ``k = pup_year - 1``. ``pup_uplift(k)`` is booked in the **transition year**
``k = pup_year - 2``, weighted by ``pols_if(12 (pup_year - 1))``, because that is the year
whose roll-forward needs it: the uplift is the step between
``av_pp_at(pup_year - 2, "AFT_INT")`` and the reset ``av_pp(pup_year - 1)``, and
``check_av_roll_fwd()`` closes in every policy year only if it is credited there. The
technical notes describe the same amount from the receiving year's point of view.

A *Beitragsfreistellung* is not a lapse. The paid-up contract keeps its guarantee vintage and
its guaranteed *Rentenfaktor* and pays a reduced benefit; the surrendered one is gone for
cash. On point 7 ``pols_if`` is unbroken through the paid-up year and the conversion itself
moves no policy: ``lapse_rate`` in policy year ``pup_year - 2`` is the ordinary duration-9
table rate of 3,5 % and not 1. What is **not** true is that surrender ceases: a *beitragsfrei*
contract keeps its § 168 VVG *Kündigung* right, so the surrender claims of policy year
``pup_year`` are positive on point 7 and stay positive from the paid-up year on.

.. rubric:: The Rentenbeginn

Everything happens at the end of the last accumulation month ``t = 12n - 1`` — which is the
end of policy year ``k = n - 1`` — on the survivors of that month's decrements::

    capital_gross_pp = av_pp_at(n - 1, "AFT_INT") + av_sur_pp_at(n - 1, "AFT_INT")
    capital_conv_pp  = max(guar_capital_pp, capital_gross_pp + val_reserve_pp + term_bonus_ret_pp)
    annuity_rate_appl = max(rf_guar_pp, annuity_rate_curr)
    annuity_guar_mth_pp = capital_conv_pp / 10 000 * annuity_rate_appl

The terminal bonus entitlement ``term_bonus_ret_pp`` is the stated ``term_bonus_pp_init`` of the
model point, accumulated at the declared rate of each policy year up to the *Rentenbeginn*
(``value x (1 + decl_rate(k))`` for ``k = k_start() .. n - 1``). It is an expectancy that falls
due at the *Rentenbeginn* and is added to the conversion capital, so it raises the annuity and the
*Kapitalabfindung* alike. It is zero where the column is 0 and where the contract is already in
payment. On death or surrender before the *Rentenbeginn* a pro rata share is paid instead,
``term_bonus_exit_pp(k)``: the same accumulation up to the end of policy year ``k``, times
``min(1, (k + 1) / n)``, added to ``db_pp(k)`` and to ``cv_pp(k)`` without a *Stornoabzug*, through
``benefit_death_pp`` and ``benefit_lapse_pp``. The *Bewertungsreserven* ``val_reserve_pp`` stay on
``capital_gross_pp`` without it.

``val_reserve_pp`` is the *Bewertungsreserven* crystallisation, which § 153 Abs. 3 VVG makes
*hälftig* and which the transition to annuity payment is a key point for; the **rate** is a
placeholder. The commuting policyholders receive ``capital_conv_pp`` — the same capital the
annuitants convert, *Bewertungsreserven* included: the corpus gives no basis for paying them
less, and inventing one would be a charge no source supports. Both account balances go to
zero from ``k = n``.

The applied factor is ``max(garantierter, aktueller)``, guaranteed for the whole payment
period, and it is a **written option on the insurer's own future annuity tariff**. Both
branches ship: the current factor wins on the anchor cell at 32,00 € against 28,00 €, and
the guarantee binds on point 13, whose ``guar_capital_pp`` floor binds at the same time.

.. rubric:: The Rentengarantiezeit is paid to the dead

Inside the guarantee window the instalment is due whether or not the annuitant is alive, so
it is weighted by the **annuitised** count and not by survivors::

    pols_annuity(t) = pols_annuitization(12n - 1)  for 12n <= t < 12n + 12m
                    = pols_if(t)                   for t >= 12n + 12m

Because ``pols_if(t) <= pols_annuitization(12n - 1)`` throughout the payout phase this is
``max(pols_if(t), 1{12n <= t < 12n + 12m} pols_annuitization(12n - 1))``, which is how
:func:`check_annuity_guarantee` states it — and stating it that way is what makes the check
independent of the definition it is checking. On the anchor cell the two differ at
``t = 204 ... 323`` and coincide from ``t = 324``.

**The window is 12m guaranteed instalments, not m annual lumps.** That is what a
*Rentengarantiezeit* is — a *Rente* is a monthly payment and the guarantee is a guarantee of
monthly payments — and it is a thing the annual grid could only approximate.

.. rubric:: Modules that are recorded and not applied

- A payout-phase administration charge on each instalment is **not applied**, and
  neither ``charge_table.csv`` nor ``param_tariff_type.csv`` holds one. The *Rentenfaktor* is exogenous here and already
  carries the tariff's payout loading, so deducting a further administration charge from
  the annuity would charge it twice. ``annuity_payments(t)`` is ``(G + U(k)) a(t)`` exactly.
- ``annuity_due_factor()`` is a **diagnostic and nothing else**. It is the annuity-due
  present value on the shipped mortality proxy at the guarantee interest basis, published so
  that the gap between the [std] *Rentenfaktor* and the [std] annuity table is visible rather
  than hidden. **They are not calibrated to each other, and the *Rentenfaktor* is
  authoritative**: it fixes the benefit amount, while the mortality proxy fixes only how long
  that amount is paid. No cash flow reads it.
- No *Bonusrente* ledger that allots new bonus annuities before the *Rentenbeginn*; an allotted
  one is read from ``bonus_annuity_pp_init`` and paid from the *Rentenbeginn* on, with its own
  reserve for the commuters (:func:`bonus_annuity_mth_pp`, :func:`bonus_capital_ret_pp`). No
  survivor's-annuity or BU rider, no § 163 VVG
  adjustment of the guaranteed *Rentenfaktor*, no dynamic surrender, no premium-default path
  and no tax. Each is named in the technical notes where it belongs.
- **No death benefit after the *Rentenbeginn***. *Beitragsrückgewähr in der Rentenbezugsphase*
  was not established by any source in this product's corpus and is not asserted:
  ``claims(t, "DEATH")`` is zero for every ``t >= 12n`` on every model point. What the corpus
  does establish for post-*Rentenbeginn* death is the *Rentengarantiezeit*, which is modelled.

.. rubric:: Sign convention

:func:`net_cf` is **income positive** — premiums in, benefits, annuity instalments and
expenses out — which is the notes' own orientation and the library-wide sign.
:func:`liability_cf` publishes the same stream outgo-positive, ``liability_cf(t) =
-net_cf(t)`` exactly, so a best estimate is ``sum v(t) liability_cf(t)`` over whatever
discount curve the valuation layer supplies. Both are columns of :func:`result_cf`, so the
identity is verifiable in the frame rather than only in prose.

``av``, ``av_sur``, ``prem_to_av``, ``int_credited`` and ``bonus_credited`` are **state
movements reported, not cash flows summed**: the *Sparbeitrag* and the two credits move money
inside the contract and never cross the boundary, and they move once a policy year, so they
are reported in :func:`result_pols`. The six that do cross it are ``premiums``, the three
``claims_*``, ``annuity_payments`` and ``expenses``, they are the whole of
:func:`result_cf`'s flow columns, and those six are exactly what :func:`check_net_cf`
reconciles.
"""

from modelx.serialize.jsonvalues import *

_formula = lambda point_id: None

_bases = [
    ".CoreProjection"
]

_allow_none = None

_spaces = []

# ---------------------------------------------------------------------------
# Cells
#
# The model point and the frame


def horizon_age():
    """The attained age at which the projection ends: ``omega_age()``.

    A life annuity has no term, so the horizon is the age at which the annuitant cannot
    survive further rather than a fixed number of years — truncating one at, say, 40 years
    silently drops the tail the *Rentenfaktor* was priced for.  ``proj_len_y() =
    omega_age() - issue_age()`` is **71** on the anchor cell, whose last policy year ends
    at attained age 121.

    Override reason: a life annuity has no term, so the projection ends at ``omega_age``,
    products/klassische_rentenversicherung/technical-notes.md:81
    """
    return omega_age()


def horizon_rest_mth():
    """The months of a policy year begun at which the frame ends: 0.

    Override reason: the horizon is an age, reached on a policy anniversary, not the policy
    term, so no months of a year begun follow it, docs/core.md
    """
    return 0

def mort_be_factor():
    """The loading from the first-order table to the best estimate, from *param_tariff_type.csv*.

    1.15 **[std]**, and **above one on purpose**.  For an annuity, prudence means assuming
    mortality *lower* than expected, so the first-order table sits below best estimate and
    the second-order rate is the table's rate on the insured's own sex loaded upward (the
    tariff rate of the risk charge is the table's unisex blend).  The safety margin
    of the real construction runs in two dimensions, level and trend; only the level is
    reproduced here.

    Override reason: for an annuity the best estimate sits above the first-order table, a
    factor of 1.15 and a tariff parameter in *param_tariff_type.csv*,
    products/klassische_rentenversicherung/model.md:516
    """
    return param("mort_be_factor")                                   # noqa: F821


def mort_tariff_unisex():
    """Whether the first-order rate reads the unisex blend of the two sexes (1) or the table
    of the insured's own sex (0), from *param_tariff_type.csv*, by generation from
    *param_keyed.csv*.

    1 for the generations from 2013 on: the blend of 45 % men and 55 % women,
    ``unisex_mix_male``.  0 for the generations 1987, 1994, 2000, 2004, 2005, 2007 and 2012,
    whose first-order rate is the table of the insured's own sex, the best estimate
    ``mort_be_factor`` times that rate as before.

    Override reason: the tariff generations before the unisex switch read the rate of their
    own sex, a choice of the product per generation (docs/core.md, "The keyed table access",
    rule 4)
    """
    return int(param("mort_tariff_unisex"))                          # noqa: F821


# ----------------------------------------
# The premium and the Beitragssumme


def prem_freq_changes():
    """The agreed changes of the premium payment frequency: pairs ``(m, frequency)``, the
    event month from which the premium is paid at ``frequency``, a key of
    *prem_freq_table.csv*; ``()``, none.

    The hook of :func:`prem_freq_mth`. ``()`` where ``prem_freq_next()`` is ``-`` or
    ``change_m()`` is 0, else ``((change_m(), prem_freq_next()),)``. The Ratenzahlungszuschlag
    of the new frequency is read at the due month of each policy year by :func:`prem_pp_sched`,
    so the first premium year that falls due at or after the change month carries it. The
    premium stays payable once a year in advance, and no fee falls due on the change. A past
    change acts in no month (``event_value``), which this cell does not test. On the ``single``
    form the frequency has no loading and the change has no effect.

    Override reason: the agreed change of the payment frequency from the policy month
    ``change_m`` on, column ``prem_freq_next``, docs/core.md, "The agreed events", rule 4, and
    products/klassische_rentenversicherung/technical-notes.md, "The agreed change of the Zahlweise"
    """
    if prem_freq_next() == "-" or change_m() == 0:                   # noqa: F821
        return ()
    return ((change_m(), prem_freq_next()),)                         # noqa: F821


def prem_gross_level_pp_changes():
    """The agreed changes of the level annual gross premium: pairs ``(m, value)``, the
    event month from which the premium of a year per policy is ``value``; ``()``, none.

    The hook of :func:`prem_gross_level_pp_mth`. ``()`` where ``prem_adj_m()`` is 0 and on
    the ``single`` form, else ``((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)``:
    the annual premium of the conclusion times the agreed factor, from the policy month on.
    :func:`prem_pp_sched` reads it at the due month of each policy year, so the first premium
    year that falls due at or after the event month carries it. The factor is applied to the
    conclusion premium, not to a changed one. A past event acts in no month (``event_value``),
    which this cell does not test. The account, the charges on the premium, the premiums paid
    and the benefits follow the premium paid; the *Beitragssumme* and the zillmered charge
    follow the schedule, as intended.

    Override reason: the agreed premium adjustment from the policy month ``prem_adj_m`` on,
    column ``prem_adj_factor``, docs/core.md, "The agreed events", rule 4, and
    products/klassische_rentenversicherung/technical-notes.md, "The agreed premium adjustment"
    """
    if prem_adj_m() == 0 or prem_form() == "single":                 # noqa: F821
        return ()
    return ((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)  # noqa: F821


def prem_pp_sched(k):
    """P_sched(k): the premium schedule **as written at inception**, per policy.

    Zero in a year in whose due month, :func:`prem_due_mth`, :func:`prem_due` makes no
    premium payable: after the *Rentenbeginn*, after the paying term and after a single
    premium's one payment; the *Einmalbeitrag*, the core's premium of the month
    ``prem_gross_level_pp_mth``, on the ``single`` form; otherwise that annual premium
    loaded for the payment frequency, ``prem_freq_load_mth``, and grown by the *Dynamik* over
    the increases of :func:`dyn_steps`, which stop at the agreed end ``dyn_end_m``.
    Both are read at the due month of the year, :func:`prem_due_mth`, so that a change of
    the premium or of the frequency agreed from an event month on (the core's hooks
    ``prem_gross_level_pp_changes`` and ``prem_freq_changes``) acts from the first year
    whose premium falls due at or after it; the column ``prem_gross_level_pp`` and the
    frequency ``prem_freq`` where none is agreed.

    It ignores any later *Beitragsfreistellung* on purpose.  The § 4 DeckRV zillmer base is
    the sum of all premiums payable under the contract **as written**, and a later election
    does not retrospectively shrink that base — which is why :func:`beitragssumme` sums
    this cells and not :func:`prem_pp`.
    """
    due = prem_due_mth(k)
    if not prem_due(due):
        return 0.0
    if prem_form() == "single":
        return prem_gross_level_pp_mth(due)                          # noqa: F821
    return (prem_gross_level_pp_mth(due) * prem_freq_load_mth(due)   # noqa: F821
            * (1.0 + float(model_point()["dyn_rate"])) ** dyn_steps(k))


def dyn_steps(y):
    """The number of *Dynamik* increases the premium has had by policy year ``y``: 0 in the
    first year, ``y`` where the indexation never ends.

    ``y`` where ``dyn_end_m()`` is 0, else ``min(y, (dyn_end_m() - 1) // 12)``. The increase at
    the start of policy year j (j from 1) falls in policy month ``12 j + 1`` and takes effect where
    that month does not lie after the agreed end ``dyn_end_m()``, so the last increase is the one
    of policy year ``(dyn_end_m() - 1) // 12``. The end is a policy month and not an event: no
    ``event_acts`` test and no valuation date is read, so an end before the valuation date holds
    in the same way. :func:`prem_pp_sched` takes the exponent of the *Dynamik* from this cell.
    On every point with ``dyn_end_m`` 0 the value is ``y``, and where ``dyn_rate`` is 0 the factor
    of the premium is 1 whatever the count, so nothing changes and no error is raised.

    Read by :func:`prem_pp_sched` and therefore by :func:`beitragssumme`, the premium paid and the
    account, in the terms of products/klassische_rentenversicherung/technical-notes.md,
    "The agreed end of the Dynamik".
    """
    end = dyn_end_m()                                                # noqa: F821
    if end == 0:
        return y
    return min(y, (end - 1) // 12)


def prem_pp(k):
    """P(k): the gross premium actually paid per policy in year k, at the **start** of it.

    The schedule times the core's ``prem_flow_share_y(k)``, the share of the year's
    instalments due in a month in which the premium flows, plus the back payment of the year,
    :func:`prem_back_paid_pp`.  The share is 0 from the paid-up row where the contract has
    been made premium free and in another state that holds over the year, 1 where the
    premium flows all year; a deferral or a pause takes the instalments of its months out of
    the year's premium (nine twelfths of a monthly payer's year for three months, the whole
    year of an annual payer where it holds in the due month).  The year begun at the
    valuation date keeps the state of its first month: its premium stands in the opening
    account.  Every cell that hangs on the paid premium (the account, the charges on the
    premium, :func:`prem_cum_pp`, the result column ``premiums``) reads this cell; the
    *Beitragssumme* reads the schedule.  Not further multiplied by a survival factor: deaths
    and surrenders fall at the end of the year, so a claimant has already paid the year's
    premium.
    """
    sched = prem_pp_sched(k)
    paid = sched * prem_flow_share_y(k) if sched != 0.0 else 0.0      # noqa: F821
    return paid + prem_back_paid_pp(k)


def prem_back_paid_pp(k):
    """The amount per policy paid in year k as premium beside the premium of the year: the
    deferred instalments paid back; 0.0.

    The place of a back payment of a *Stundung*: :func:`prem_pp` adds it to the paid premium
    of the year, so the account, the charges on the premium, the premiums paid to date and
    ``premiums`` take it, and it flows at the year's due month :func:`prem_due_mth`
    (:func:`prem_inst_pp`).  The form pays nothing back; what is paid back in which year,
    with which interest (``deferred_prem_pp_init``, ``deferral_interest``,
    ``deferral_instalments_left``) is a rule's, which overrides this cell.
    """
    return 0.0


def aufschub_y():
    """n: the policy years from inception to the *Rentenbeginn*, ``annuity_start_mth() // 12``.

    The years of the core's *Rentenbeginn* :func:`annuity_start_mth`: on a point ahead of its
    annuity the end of the deferment :func:`payout_start_mth` moved as the core moves it
    (``ret_shift_m``, a call in the call phase), so the *Rentenbeginn* falls at the end of
    month ``12 x aufschub_y() - 1``; on a point in payment at the valuation date the start
    it states, before the frame, so that no account of the deferment opens.  The annual
    accounts strike the capital at a policy anniversary: a start ahead that is no whole
    number of policy years raises ``ValueError`` with its month.
    """
    start = annuity_start_mth()                                      # noqa: F821
    if not is_payout_init() and start % 12 != 0:                     # noqa: F821
        raise ValueError(f"Rentenbeginn at policy month {start} is no policy anniversary; "
                         "the annual accounts strike the capital at one")
    return start // 12


def payout_start_mth():
    """The completed policy months at the end of the deferment, ``deferment_period_m()``
    lengthened by an agreed extension.

    The core's :func:`deferment_period_m`, the model point's deferment in months, plus the
    core's :func:`deferment_extension_m` of it, the months of an extension agreed from
    ``extend_m`` by ``extend_term_m``.  The core moves it by ``ret_shift_m`` and a call in
    the call phase into :func:`ret_start_mth`, from which the phase of a month,
    ``claim_status_mth``, turns ``annuity``.

    Override reason: the *Rentenbeginn* is the end of the deferment period, not the age
    ``ret_age``, products/klassische_rentenversicherung/technical-notes.md:85
    """
    months = deferment_period_m()                                    # noqa: F821
    return months + deferment_extension_m(months)                    # noqa: F821


def payout_call_mth():
    """The completed policy months at which the annuity is called in the *Abrufphase*; -1, none.

    The hook of the core's :func:`ret_start_mth`. In the call phase, stated at the valuation
    date (``claim_status`` ``call_phase``) or agreed from :func:`call_from_m` (an event that
    acts), the policyholder calls the annuity at the first policy anniversary that lies in the
    phase and after the valuation date. That anniversary is not taken before the one at which
    the insured reaches ``call_min_age`` (62 years, *param_tariff_type.csv*), nor, where
    :func:`ret_age_earliest` is above 0, before the one at that age. Where the anniversary does
    not lie before the agreed *Rentenbeginn*, the core keeps the agreed start. The cell reads
    neither :func:`ret_start_mth` nor :func:`payout_start_mth`.

    On a point with no call phase, ``call_from_m`` 0 and ``claim_status`` not ``call_phase``,
    the cell is -1 and nothing changes.

    Override reason: in the call phase the annuity is called before the agreed *Rentenbeginn*
    at the first policy anniversary after the valuation date, not before the minimum age of the
    call, products/klassische_rentenversicherung/technical-notes.md, "The call of the annuity"
    """
    if claim_status() == "call_phase":                               # noqa: F821
        first = duration_m_init() + 1                                # noqa: F821
    else:
        m = call_from_m()                                            # noqa: F821
        if not event_acts(m):                                        # noqa: F821
            return -1
        first = max(m - 1, duration_m_init() + 1)                    # noqa: F821
    call = 12 * ((first + 11) // 12)
    call = max(call, 12 * (int(param("call_min_age")) - issue_age()))  # noqa: F821
    if ret_age_earliest() > 0:                                       # noqa: F821
        call = max(call, 12 * (ret_age_earliest() - issue_age()))    # noqa: F821
    return call


def rf_guar_pp():
    """The guaranteed *Rentenfaktor*, euros of monthly annuity per 10 000 € of capital,
    converted to the *Rentenbeginn* the core uses.

    The column's ``rf_guar_pp`` is promised for the agreed *Rentenbeginn*,
    :func:`payout_start_mth`.  Where the core's :func:`ret_start_mth` differs from it (a
    shift ``ret_shift_m``, a call in the call phase) on a contract before *Rentenbeginn*,
    the factor is ``rf_guar_pp x annuity_pv(agreed) / annuity_pv(actual)`` with the
    *Rentenbarwert* ``annuity_pv(., "annuity")`` on the bases of the contract: an earlier
    start lowers it, a later one raises it.  Where the column is 0 or less, the contract is
    in payment at the valuation date, has no *Rentenbeginn* or the start is the agreed one
    or before inception, it is the column's value.

    Override reason: the guaranteed factor is promised for the agreed *Rentenbeginn* and
    is recomputed for another one on the contract's bases,
    products/klassische_rentenversicherung/technical-notes.md:1214
    """
    stated = float(model_point()["rf_guar_pp"])                      # noqa: F821
    if stated <= 0.0 or is_payout_init() or not has_ret_start():     # noqa: F821
        return stated
    agreed = payout_start_mth()                                      # noqa: F821
    actual = ret_start_mth()                                         # noqa: F821
    if actual == agreed or actual < 0:
        return stated
    return stated * annuity_pv(agreed, "annuity") / annuity_pv(actual, "annuity")  # noqa: F821


def beitragssumme():
    """The *Beitragssumme*: the sum of the premiums payable under the contract as written.

    ``sum of P_sched(u) for u = 0 .. min(prem_term_y, aufschub_y) - 1``, so the frequency loading
    is inside it.  51 000,00 € on the anchor cell.  This is the § 4 DeckRV base on which the
    acquisition charge is struck, and it is fixed at inception: a later
    *Beitragsfreistellung* does not shrink it.

    Override reason: the sum runs over the premium schedule up to the *Aufschubzeit*, the
    frequency loading inside it, products/klassische_rentenversicherung/technical-notes.md:660
    """
    last = min(prem_term_y(), aufschub_y())
    return sum(prem_pp_sched(u) for u in range(last))


def alpha_rate(purpose):
    """The *Zillmersatz* of the model point's cost group, from *charge_table.csv*.

    :func:`zillmer_amount`, the total acquisition charge, is ``charge_acq_bsum_once x
    beitragssumme()``.  The *Höchstzillmersatz* is 25 ‰ of the *Beitragssumme* for
    contracts concluded from 1 January 2015 and 40 ‰ before, the rate at conclusion
    applying for the whole term; the model uses the cap itself **[std]**, which is what
    makes the year-one *Sparbeitrag* small and the § 169 Abs. 3 floor bite.  1 275,00 € on
    the anchor cell.

    The charge is a term of the account, the same for every purpose: ``purpose`` names the
    set the core's :func:`zillmer_amount` reads, and no set of a purpose replaces a charge
    (``docs/core.md``, "The calculation bases per purpose").
    """
    table = data.charge_table_dict_of(                               # noqa: F821
        table_generation(data.charge_table_generations()))           # noqa: F821
    return float(table["charge_acq_bsum_once"][
        model_point()["cost_group"]])


def is_direkt():
    """Whether the model point is sold through the *Vertriebsweg* direkt, ``sales_channel`` ``direkt``.

    The switch of the zillmer rate of :func:`zillmer_amount` (0) and of the running acquisition
    charge :func:`charge_run_acq_pp`. The question cell of a tariff feature (``docs/core.md``,
    "The tariff features"), the core's read being :func:`sales_channel`.
    """
    return sales_channel() == "direkt"                               # noqa: F821


def zillmer_amount(purpose):
    """The zillmered acquisition charge, ``zillmer_on() x alpha_rate(purpose) x beitragssumme()``,
    with the *Zillmersatz* at 0 whatever its cost group on a net tariff and on a direkt contract.

    A net tariff (:func:`is_net_tariff`) carries no acquisition charge of any kind, so its rate is 0
    whatever the sales channel. A direkt contract (:func:`is_direkt`) carries no zillmered acquisition
    charge either: the rate is 0, so :func:`charge_acq_pp` takes nothing and the § 169 Abs. 3 floor,
    read through :func:`charge_acq_spread_pp`, is struck on a zero *Zillmersatz* as well. The
    Untergrenze of the surrender value is therefore struck at 0 on both. What the insurer actually
    spends on the contract, ``expense_acq_pp_once``, and :func:`alpha_rate` are unchanged.

    Override reason: a direkt contract's acquisition cost is a running charge on the premium and
    is not zillmered, and a net tariff has no acquisition charge to zillmer, products/klassische_rentenversicherung/technical-notes.md, "Charges"
    """
    if is_net_tariff() or is_direkt():                               # noqa: F821
        return 0.0
    return zillmer_on() * alpha_rate(purpose) * beitragssumme()     # noqa: F821


def alpha_cum_pp(k):
    """The acquisition charge already amortised at the **start** of period k.

    ``alpha_amort_pp_init`` at the frame's start, then a running total of
    :func:`charge_acq_pp`.  It never exceeds :func:`zillmer_amount`, which is what the
    ``max(0, .)`` in :func:`charge_acq_pp` guarantees.
    """
    if k <= k_start():
        return float(model_point()["alpha_amort_pp_init"])
    return alpha_cum_pp(k - 1) + charge_acq_pp(k - 1)


def prem_cum_pp(k):
    """The premiums paid per policy before the **start** of period k.

    ``prem_cum_pp_init`` at the frame's start, then a running total of :func:`prem_pp`.  The
    *Beitragsrückgewähr* base: on the ``premium_refund`` death-benefit form the benefit is
    ``prem_cum_pp(k) + prem_pp(k)``, the premiums paid including the year of death, because
    the year's premium fell due at the start of it.  The movements of the year before that
    move the guarantee, the core's ``account_move_guar_pp(k - 1)``, are added where
    ``account_move_columns()`` names one.
    """
    if k <= k_start():
        return float(model_point()["prem_cum_pp_init"])
    paid = prem_cum_pp(k - 1) + prem_pp(k - 1)
    if account_move_columns():                                       # noqa: F821
        return paid + account_move_guar_pp(k - 1)                    # noqa: F821
    return paid


def prem_due(t):
    """Whether the year's premium falls due at the **beginning** of month t.

    On the main due date, the core's ``is_main_due(t)`` — once a policy year, the first month
    of it where the main due date is the anniversary — in a policy year ``k = duration(t)``
    of the premium term: before the *Rentenbeginn*, ``k < aufschub_y``, inside the paying
    term, the core's ``in_prem_term(t)``; on the ``single`` form at conclusion alone, the
    first policy month, ``duration_mth(t) == 0``, whatever the main due date.  This cell is
    the only source of a zero for the end of the premium term: the schedule
    :func:`prem_pp_sched` reads it at :func:`prem_due_mth`, the due month of its year, and
    no premium cell tests the term itself.  A *Beitragsfreistellung* is no end of the term
    and stays in :func:`prem_pp`.

    The *Versicherungsperiode* of this tariff is the year (§ 12 Abs. 1 VVG) and the
    *Beitrag* is payable in advance for it, so a monthly grid moves **when the exposed
    count is measured** and not when the money arrives.  See :func:`prem_freq_load` for why
    the *Ratenzahlungszuschlag* is the whole of what the *Zahlweise* does here.
    """
    if prem_form() == "single":
        if duration_mth(t) != 0:
            return False
    elif not is_main_due(t):                                         # noqa: F821
        return False
    k = duration(t)
    if k < 0 or k >= aufschub_y() or not in_prem_term(t):            # noqa: F821
        return False
    return True


def prem_due_mth(k):
    """The policy month in which the premium of policy year k falls due.

    ``12 k + main_due_offset_m()``, the main due date in policy year k, the core's months
    from the anniversary to it, 0 where it is the anniversary; on the ``single`` form
    ``12 k``, the single premium falling at conclusion.
    """
    if prem_form() == "single":
        return 12 * k
    return 12 * k + main_due_offset_m()                              # noqa: F821


def prem_inst_pp(t):
    """P(k): the year's premium per policy in month t, ``prem_pp(duration(t))``, or zero.

    Non-zero only where :func:`prem_due` makes the year's premium payable, or in the due month
    of the year, :func:`prem_due_mth`, where a back payment :func:`prem_back_paid_pp` is
    paid in a year without a premium of its own.  The core's
    :func:`premiums` weights it by the in-force at the **start of the policy year**, which
    is ``pols_if(12k)`` — so the premium income of this model is **bit-identical** to the
    annual-step model it replaced.

    Override reason: the year's premium falls due whole in the month ``prem_due`` makes it
    payable, products/klassische_rentenversicherung/technical-notes.md:658
    """
    k = duration(t)
    if prem_due(t):
        return prem_pp(k)
    if k >= 0 and duration_mth(t) == prem_due_mth(k) and prem_back_paid_pp(k) != 0.0:  # noqa: F821
        return prem_pp(k)
    return 0.0


# ----------------------------------------
# The premium decomposition


def acq_open_pp_init():
    """The open acquisition cost per policy at the valuation date, in euros: the column
    ``acq_open_pp_init`` of the model point.

    Zero on every shipped point but the in-force point 20 (400 EUR, 36 months), which descends
    from point 6. Above 0 it replaces the zillmered charge still open at ``t_start()``, see
    :func:`charge_acq_pp`.
    """
    return float(model_point()["acq_open_pp_init"])


def acq_m_left_init():
    """The months over which :func:`acq_open_pp_init` is still repaid, counted from ``t_start()``,
    whole months from the column ``acq_m_left_init``.

    Zero where there is no open balance. A positive :func:`acq_open_pp_init` needs a positive
    number of months; :func:`acq_open_amort_pp` raises a ``ValueError`` naming both columns
    otherwise.
    """
    return int(model_point()["acq_m_left_init"])


def acq_open_amort_pp(k):
    """The open acquisition cost repaid in policy year k, per policy, before the premium cap.

    The balance is repaid in equal monthly parts ``acq_open_pp_init() / acq_m_left_init()``, the
    first in month ``t_start()`` and the last in month ``t_start() + acq_m_left_init() - 1``. The
    rate of policy year ``k`` is the sum of the parts whose months fall into the year's twelve
    months ``12 k … 12 k + 11``, so a year carries the count of its months times the part. Nothing
    not repaid in a year is carried forward. Zero where there is no open balance.

    Raises ``ValueError`` where the balance is above 0 and ``acq_m_left_init`` is 0.
    """
    open_pp = acq_open_pp_init()                                     # noqa: F821
    if open_pp <= 0.0:
        return 0.0
    n = acq_m_left_init()                                            # noqa: F821
    if n <= 0:
        raise ValueError("acq_open_pp_init above 0 needs acq_m_left_init above 0")
    first = max(12 * k, t_start())                                   # noqa: F821
    last = min(12 * k + 11, t_start() + n - 1)                       # noqa: F821
    return open_pp / n * max(0, last - first + 1)


def charge_open_acq_pp(k):
    """The open acquisition cost taken from the premium of period k: ``min(P(k), acq_open_amort_pp(k))``.

    Met from the premium of the year, capped at the premium and so at nothing in a year without
    one, as the zillmered charge is; the part of a year's repayment the premium does not reach is
    lost, not carried forward. It is not a surrender deduction: the surrender value and its
    § 169 Abs. 3 floor take it only through the premium-funded account, as they take the zillmered
    charge (see :func:`charge_acq_pp`).
    """
    return min(prem_pp(k), acq_open_amort_pp(k))


def charge_acq_pp(k):
    """alpha(k): the **zillmered** acquisition charge taken in period k.

    ``min(P(k), max(0, zillmer_amount() - alpha_cum_pp(k)))`` — as much of the outstanding
    acquisition charge as the year's premium can meet, and no more.  On the anchor cell the
    whole 1 275,00 € comes out of the first year's premium (``k = 0``) and nothing
    thereafter, which is what *Zillmerung* means and why that year's *Sparbeitrag* is thin.

    Where the model point carries an open acquisition cost (:func:`acq_open_pp_init` above 0) the
    open cost replaces the zillmered balance still standing at the valuation date, and the charge
    is :func:`charge_open_acq_pp` in every period. The charge is the one the difference recursion
    :func:`spread_diff_pp_at` reads, so the § 169 Abs. 3 floor carries the repayment exactly as it
    carries the zillmered charge: it does not deduct it a second time.
    """
    if acq_open_pp_init() > 0.0:                                     # noqa: F821
        return charge_open_acq_pp(k)
    return min(prem_pp(k), max(0.0, zillmer_amount("res") - alpha_cum_pp(k)))


def charge_acq_spread_pp(k):
    """alpha~(k): the same charge spread **evenly over the first five contract years**.

    ``zillmer_amount() / surr_spread_years`` for ``k = 0 .. 4``, zero after.  This is the
    § 169 Abs. 3 VVG treatment, and it enters no account of its own: it drives
    :func:`spread_diff_pp`, the difference between the tariff *Deckungskapital* and the
    statutory surrender floor.  255,00 € on the anchor cell.
    """
    years = param("surr_spread_years")                               # noqa: F821
    return zillmer_amount("res") / years if 0 <= k < years else 0.0


def surcharge_total_bsum_frac():
    """The non-zillmered rest of the *Abschlusskosten*, a share of the *Beitragssumme*.

    For a makler contract (``sales_channel() == "makler"``, the core's read cell) the total
    acquisition charge is ``acq_total_bsum_makler`` of *param_tariff_type.csv*, 40 ‰ of the
    *Beitragssumme*, of which only the cost group's own rate, :func:`alpha_rate`, is zillmered.
    The surcharge recovers the rest, ``max(0, acq_total_bsum_makler - alpha_rate("res"))``:
    15 ‰ on ``zillmer_25`` and nothing on ``zillmer_40``. It is 0 for every other channel and for
    a net tariff (``is_net_tariff()``), where the rule does not apply.

    Override reason: the makler's total acquisition charge is 40 ‰ of the *Beitragssumme* and only
    the zillmered rate is zillmered, products/klassische_rentenversicherung/product-spec.md, "Charges"
    """
    if is_net_tariff() or sales_channel() != "makler":              # noqa: F821
        return 0.0
    return max(0.0, float(param("acq_total_bsum_makler"))            # noqa: F821
               - alpha_rate("res"))


def surcharge_years():
    """The number of policy years the surcharge is collected over: ``acq_surcharge_years``, 5.

    A single premium (``prem_form() == "single"``) collects the whole surcharge in its first
    policy year, so it returns 1 there. The instalments run over policy years ``k = 0 ..
    surcharge_years() - 1``; a year without a premium loses its instalment (see
    :func:`charge_surcharge_pp`), the years are not cut to the premium term.

    Override reason: the surcharge runs over the first five policy years of the contract,
    products/klassische_rentenversicherung/product-spec.md, "Charges"
    """
    if prem_form() == "single":                                      # noqa: F821
        return 1
    return int(param("acq_surcharge_years"))                         # noqa: F821


def charge_surcharge_pp(k):
    """The surcharge instalment of period k: the non-zillmered rest of the makler's
    *Abschlusskosten*, ``surcharge_total_bsum_frac() x beitragssumme()``, in equal instalments
    over :func:`surcharge_years` policy years.

    Zero outside the years of the surcharge, and zero in a policy year without a premium
    (*beitragsfrei*, or after the end of the premium term): that instalment is lost, it is not
    carried forward. It is a charge, not a cost, and it is part of :func:`charge_due_pp`, so it
    is met from the premium of the year like the other charges and reduces the *Deckungskapital*.
    The zillmered charge, :func:`charge_acq_pp`, and the spread that the § 169 Abs. 3 floor reads
    are unchanged: the floor is struck on the zillmered part only.
    """
    years = surcharge_years()
    if not 0 <= k < years or prem_pp(k) <= 0.0:                      # noqa: F821
        return 0.0
    return surcharge_total_bsum_frac() * beitragssumme() / years


def charge_run_acq_pp(k):
    """xi(k): the *laufende Abschlusskosten* of period k, ``acq_run_prem_direkt x P(k)``.

    2,5 % of each premium of a direkt contract (:func:`is_direkt`), in place of the zillmered
    acquisition charge, which the direkt contract does not carry. It is taken over the whole
    premium-paying term, because :func:`prem_pp` is zero outside it, and in paid-up years too
    where the premium is zero; it is a charge, not a cost, and it is part of :func:`charge_due_pp`,
    so it is met from the premium of the year like the other charges. Zero on every other
    channel, on a net tariff (:func:`is_net_tariff`) and on a single premium, which carries no
    running cost (as the KLV's :func:`acq_run_prem_rate` does).

    Override reason: the direkt contract's acquisition cost is a running share of each premium,
    products/klassische_rentenversicherung/product-spec.md, "Charges"
    """
    if is_net_tariff() or not is_direkt() or prem_form() == "single":  # noqa: F821
        return 0.0
    return float(param("acq_run_prem_direkt")) * prem_pp(k)          # noqa: F821


def charge_prem_pp(k):
    """beta(k): the premium charge, ``charge_admin_prem_inst x P(k)`` **[std]**.

    4,0 % of each gross premium.  An internal deduction, not an expense: it reduces the
    *Sparbeitrag* and produces no cash flow.
    """
    return param("charge_admin_prem_inst") * prem_pp(k)              # noqa: F821


def charge_admin_pp(k):
    """gamma(k): the reserve-based administration charge on the **start-of-year** balance.

    ``charge_admin_av_ann x av_pp(k)`` while premiums are being paid and
    ``charge_admin_pup_av_ann x av_pp(k)`` while the contract is premium-free **[std]** — a
    paid-up contract still bears administration cost, and the higher premium-free rate is
    what makes *Beitragsfreistellung* cost something instead of being free.  Struck on the
    start-of-year balance so the recursion stays acyclic.
    """
    rate = (param("charge_admin_pup_av_ann") if paid_up(k)           # noqa: F821
            else param("charge_admin_av_ann"))                       # noqa: F821
    return rate * av_pp(k)


def nar_pp(k):
    """The net amount at risk at the start of period k: ``max(0, db_base_pp - av_pp)``.

    What the insurer would have to find out of its own funds if the policyholder died: the
    death benefit less the reserve already held against it.  On the ``reserve``
    death-benefit form it is **identically zero**, because the benefit *is* the reserve — a
    good invariance test, and the reason :func:`charge_risk_pp` vanishes on points 2 and 12.
    On the ``premium_refund`` form it falls towards zero as the *Deckungskapital* catches up
    with the premiums paid.
    """
    return max(0.0, db_base_pp(k) - av_pp(k))


def charge_risk_pp(k):
    """rho(k): the *Risikobeitrag*, ``mort_rate_tariff(k) x nar_pp(k)``, accumulation phase only.

    On the **first-order** basis, not the best estimate: the tariff's own mortality fixes the
    risk charge and the guaranteed benefits, while the second-order basis drives the
    projection's decrements.  Using one basis for both is a listed pitfall.  Zero after the
    *Rentenbeginn*, where no death benefit is payable.

    The rate is the core's ``mort_rate_tariff``, the **unisex blend** of the table's rates
    for a man and a woman of the attained age and the birth year, 45 % men (the row
    ``unisex_mix_male``), for the generations from 2013 on: sex does not enter their charge
    scale.  For the generations before the unisex switch (``mort_tariff_unisex()`` 0) it is
    the table's rate of the insured's own sex.  It is read at
    ``mort_rate_tariff(12 * k)`` — the first month of policy year ``k``, which is where the
    monthly clock and the annual one meet.  ``mort_rate_tariff`` returns the **year's** rate
    at every month of that year, so the argument selects the year and not a month, and the
    charge is the annual one the tariff strikes.
    """
    if k >= aufschub_y():
        return 0.0
    return mort_rate_tariff(12 * k, "prem") * nar_pp(k)


def charge_due_pp(k):
    """The total charge falling due in period k: ``alpha + beta + gamma + rho + surcharge + xi``.

    What the tariff deducts, before asking where it comes from.  :func:`charge_from_prem_pp`
    and :func:`charge_from_av_pp` split it between the premium and the *Deckungskapital*. The
    surcharge, :func:`charge_surcharge_pp`, is the makler's non-zillmered acquisition cost; it is
    0 on every other channel and on a net tariff. The running acquisition charge of a direkt
    contract, :func:`charge_run_acq_pp`, is the last term; it is 0 on every other channel.
    """
    return (charge_acq_pp(k) + charge_prem_pp(k)
            + charge_admin_pp(k) + charge_risk_pp(k)
            + charge_surcharge_pp(k) + charge_run_acq_pp(k))


def charge_from_prem_pp(k):
    """The part of the year's charge the premium meets: ``min(P(k), charge_due_pp(k))``."""
    return min(prem_pp(k), charge_due_pp(k))


def charge_from_av_pp(k):
    """C(k): the part of the year's charge the premium could not meet, taken from the account.

    Zero while a premium is being paid that covers the charges; the whole of
    :func:`charge_due_pp` once the contract is premium-free, which is how a paid-up contract
    pays for its own administration **[std]**.
    """
    return charge_due_pp(k) - charge_from_prem_pp(k)


def prem_to_av_pp(k):
    """S(k): the *Sparbeitrag*, the premium net of what the charges took from it.

    ``P(k) - charge_from_prem_pp(k)``.  This is the amount credited to the
    *Deckungskapital* — the premium "insofar as it is not required for risk and expense
    cover".  1 602,76 € of the anchor cell's 3 000,00 € first premium, the rest being the
    whole zillmered acquisition charge.
    """
    return prem_pp(k) - charge_from_prem_pp(k)


def prem_to_av(k):
    """The *Sparbeitrag* for the model point as a whole: ``prem_to_av_pp(k) x pols_if(12 k)``.

    Reported in :func:`result_pols` as a **state movement, not a cash flow**: it moves money
    from the premium into the account and never crosses the contract boundary.

    Weighted by the in-force at the **start of the policy year**, which is the population the
    year's premium was collected from — the same weight the annual-step model used, so this
    and the four movements beside it are unchanged by the conversion.
    """
    return prem_to_av_pp(k) * pols_if(12 * k)


# ----------------------------------------
# The Deckungskapital


def arrears_pp_init():
    """The premium arrears per policy at the valuation date, in euros: the column
    ``arrears_pp_init`` of the model point.

    The instalments due and not paid (*Beitragsrückstand*). Zero on every shipped point but
    point 20, which carries 100 EUR. Above 0 it is set off against the opening account once,
    see :func:`av_open_pp`, in whatever premium state the contract is.
    """
    return float(model_point()["arrears_pp_init"])                   # noqa: F821


def av_open_pp():
    """The *Deckungskapital* per policy the account opens with at the valuation date:
    ``max(0.0, av_pp_init - arrears_pp_init() + manual_adj_pp_init())``, the column
    ``av_pp_init`` less the arrears, plus the manual correction of the opening value.

    The arrears reduce the amount from which the paid-up benefit is formed, and they are
    settled against due benefits (§ 165 Abs. 3 VVG and the policy terms). The manual
    correction is a booked adjustment of the contract value (*Altlast der Bestandsführung*),
    positive or negative, credited to the account per contract at the valuation date. The model
    carries one account per contract from which every benefit is formed, so both are taken
    into its opening balance once, at ``t_start()``, and the balance is not taken below 0. The
    *Ansammlungsguthaben* (``av_sur_pp_init``), the premiums paid to date and the Zillmer
    account are not reduced.

    On a point without arrears and without a manual correction this is the column
    ``av_pp_init`` itself.
    """
    return max(0.0, float(model_point()["av_pp_init"])               # noqa: F821
               - arrears_pp_init() + manual_adj_pp_init())            # noqa: F821


def av_pp(k):
    """V(k): the *Deckungskapital* per policy at the **start** of period k.

    :func:`av_open_pp` at the frame's start, the column ``av_pp_init`` less the premium
    arrears, then :func:`av_pp_at` at ``"AFT_INT"`` of the
    previous year — with two exceptions.  In the paid-up row ``k = pup_year - 1`` on a
    contract converting in the frame, :func:`pup_converts`, the balance is **reset** to
    :func:`pup_value_pp`, the § 165 paid-up value computed on the § 169 Abs. 3–5 basis; a
    contract paid-up at the valuation date opens at :func:`av_open_pp`, its paid-up account.  And from ``k = n`` it is **zero**: at the
    *Rentenbeginn* the whole balance is converted into the annuity or paid out as the
    *Kapitalabfindung*.
    """
    if k >= aufschub_y():
        return 0.0
    if k <= k_start():
        return av_open_pp()
    if k == pup_year() - 1 and pup_converts():
        return pup_value_pp()
    return av_pp_at(k - 1, "AFT_INT")


def av_pp_at(k, timing):
    """The *Deckungskapital* per policy at a point inside period k.

    ``"BEF_PREM"``
        V(k), the opening balance; the same number as :func:`av_pp`.

    ``"AFT_PREM"``
        after the premium has been credited and the charges taken:
        ``av_pp(k) + prem_to_av_pp(k) - charge_from_av_pp(k)``.  This is the base the
        *Rechnungszins* and the interest surplus are both applied to.

    ``"AFT_INT"``
        the end-of-year balance, after the *Rechnungszins*.  It is the balance a death claim
        and a surrender are measured on, the balance that rolls into V(k+1), and — at
        ``k = n - 1`` — half of the conversion capital.

    The order premium, then charges, then interest on what is left is a **standardization**:
    no document in this product's corpus fixes it, and it is the most consequential such
    choice in the model.

    Where ``account_move_columns()`` names a movement of the account ``av``, the core's
    ``account_move_pp(k, "av", "start")`` is added at ``"AFT_PREM"``, so the *Rechnungszins*
    and the interest surplus are credited on it, and ``account_move_pp(k, "av", "end")`` at
    ``"AFT_INT"``, after the interest.
    """
    if timing == "BEF_PREM":
        return av_pp(k)
    if timing == "AFT_PREM":
        left = av_pp(k) + prem_to_av_pp(k) - charge_from_av_pp(k)
        if account_move_columns():                                   # noqa: F821
            return left + account_move_pp(k, "av", "start")          # noqa: F821
        return left
    if timing == "AFT_INT":
        left = av_pp_at(k, "AFT_PREM") + int_credited_pp(k)
        if account_move_columns():                                   # noqa: F821
            return left + account_move_pp(k, "av", "end")            # noqa: F821
        return left
    raise ValueError("invalid timing")


def int_credited_pp(k):
    """The *Rechnungszins* credited per policy: ``int_rate("res") x av_pp_at(k, "AFT_PREM")``,
    the interest of the reserve, the contract's *Rechnungszins* where it has no rate of its own.

    The **guaranteed** part of the year's crediting.  The declared *laufende Verzinsung* is
    this plus :func:`bonus_credited_pp`'s interest-surplus component, never this plus the
    whole declared rate.
    """
    return int_rate("res") * av_pp_at(k, "AFT_PREM")


def int_credited(k):
    """The *Rechnungszins* for the model point as a whole, a **state movement** not a cash flow."""
    return int_credited_pp(k) * pols_if(12 * k)


def av(k):
    """The *Deckungskapital* for the model point as a whole at the start of policy year k.

    ``av_pp(k) x pols_if(12 k)``: the per-policy balance times the in-force at the year's own
    anniversary.  The account is an **annual** construction and the fund built on it is too;
    the months in between move the population, not the balance.
    """
    return av_pp(k) * pols_if(12 * k)


def av_at(k, timing):
    """The fund-level *Deckungskapital* inside year k: ``av_pp_at x pols_if(12 k)``."""
    return av_pp_at(k, timing) * pols_if(12 * k)


def av_release(k):
    """The *Deckungskapital* leaving the fund at the end of period k.

    The end-of-year balance carried out by the policies that leave — deaths and surrenders
    before the *Rentenbeginn*, and in the last accumulation row ``k = n - 1`` **the whole
    balance**, because the annuitants' account is converted into the annuity and the
    commuters' is paid out.  Zero in the payout phase, where there is no account left.  Read
    by :func:`check_av_roll_fwd` and by nothing else.

    The leavers are counted over the **whole policy year**, ``pols_if(12k) - pols_if(12(k+1))``,
    whatever months inside it they left in, and each carries the balance struck at the year's
    end.  That is § 169 Abs. 3 VVG read literally — the value is struck *zum Schluss der
    laufenden Versicherungsperiode* and not at the cancellation date — and it is consistent
    with a premium payable in advance for the whole period: the policy paid for the period and
    is credited with it.
    """
    n = aufschub_y()
    if k >= n:
        return 0.0
    if k == n - 1:
        return av_pp_at(k, "AFT_INT") * pols_if(12 * k)
    return av_pp_at(k, "AFT_INT") * (pols_if(12 * k) - pols_if(12 * (k + 1)))


# ----------------------------------------
# The Ansammlungsguthaben


def surplus_use():
    """The *Überschussverwendung* of the premium-paying phase: ``ansammlung``, the
    *verzinsliche Ansammlung* of :func:`av_sur_pp`, and ``erlebensbonus``, the same
    accumulation whose balance raises only the benefit at the *Rentenbeginn* and not the
    death benefit of the deferment (:func:`db_pp`). These are the two uses the product
    computes.

    :func:`bonus_credited_pp`, the cell of the use, reads it in every period, so a point that
    states another value of the list (``bonusrente``, ``beitragsverrechnung``, ``bar``,
    ``fonds``) raises ``ValueError`` with the value's name and is not computed as an
    *Ansammlung*.

    Override reason: the product computes two uses of the class's list and refuses the others,
    products/klassische_rentenversicherung/technical-notes.md:217
    """
    v = str(model_point()["surplus_use"])
    if v not in ("ansammlung", "erlebensbonus"):
        raise ValueError("surplus_use " + v + " is not computed by this product")
    return v


def av_sur_pp(k):
    """A(k): the *Ansammlungsguthaben* per policy at the **start** of period k.

    The *verzinsliche Ansammlung* side account: a **second, parallel** balance holding the
    declared surplus, with its own credited rate, settling at year end and on exit.  Zero
    from ``k = n``, the balance having gone into the conversion capital.  It is untouched
    by a *Beitragsfreistellung*.
    """
    mp = model_point()
    if k >= aufschub_y():
        return 0.0
    if k <= k_start():
        return float(mp["av_sur_pp_init"])
    return av_sur_pp_at(k - 1, "AFT_INT")


def av_sur_pp_at(k, timing):
    """The *Ansammlungsguthaben* per policy at a point inside period k.

    ``"BEF_PREM"`` and ``"AFT_PREM"`` are both the opening balance — no premium is credited
    to this account — and ``"AFT_INT"`` is the balance after the year's surplus credit, which
    is what a death claim including surplus, a surrender and the conversion all read.  Where
    ``account_move_columns()`` names a movement of the account ``av_sur``, the core's
    ``account_move_pp(k, "av_sur", "start")`` is added at ``"AFT_PREM"``, on which the
    declared rate is credited, and ``account_move_pp(k, "av_sur", "end")`` at ``"AFT_INT"``.
    """
    if timing == "BEF_PREM":
        return av_sur_pp(k)
    if timing == "AFT_PREM":
        if account_move_columns():                                   # noqa: F821
            return av_sur_pp(k) + account_move_pp(k, "av_sur", "start")  # noqa: F821
        return av_sur_pp(k)
    if timing == "AFT_INT":
        left = av_sur_pp_at(k, "AFT_PREM") + bonus_credited_pp(k)
        if account_move_columns():                                   # noqa: F821
            return left + account_move_pp(k, "av_sur", "end")        # noqa: F821
        return left
    raise ValueError("invalid timing")


def bonus_credited_pp(k):
    """The surplus credited per policy at the end of period k.

    ``bonus_rate(k) x av_pp_at(k, "AFT_PREM") + decl_rate(k) x av_sur_pp(k)``: the interest
    surplus on the *Deckungskapital*'s post-premium base, plus the **full declared rate** on
    the side account's own balance **[std]**.

    The first term is where the German arithmetic lives.  ``bonus_rate`` is
    ``max(0, decl_rate - rechnungszins)``, applied to the same base the guarantee is applied
    to, so the guarantee and the surplus together deliver the declared *laufende Verzinsung*
    and never more.  On a 2,75 % vintage against a 2,55 % declaration the term is zero at
    every k, and that is the correct answer rather than a missing credit.

    The first term is the core's :func:`surplus_total_pp`, the interest, the risk and the
    cost surplus of the year, the risk and the cost surplus 0; the second is the interest
    the side account earns, which the use pays on the balance after the movements of the
    year's start, ``av_sur_pp_at(k, "AFT_PREM")``, the opening balance where there are none.  It reads
    :func:`surplus_use` first, which refuses a use the product does not compute.
    """
    surplus_use()
    if k >= aufschub_y():
        return 0.0
    return surplus_total_pp(k) + decl_rate(k) * av_sur_pp_at(k, "AFT_PREM")


def surplus_int_rate(k):
    """The rate of the interest surplus of period k, :func:`bonus_rate`.

    Override reason: the interest surplus is the declared rate above the guarantee,
    products/klassische_rentenversicherung/technical-notes.md:469
    """
    return bonus_rate(k)


def surplus_int_base_pp(k):
    """The base of the interest surplus of period k, the *Deckungskapital* after the year's
    premium, ``av_pp_at(k, "AFT_PREM")``.

    Override reason: the interest surplus applies to the post-premium Deckungskapital,
    products/klassische_rentenversicherung/technical-notes.md:702
    """
    return av_pp_at(k, "AFT_PREM")


def bonus_credited(k):
    """The surplus credit for the model point as a whole, a **state movement** not a cash flow."""
    return bonus_credited_pp(k) * pols_if(12 * k)


def av_sur(k):
    """The *Ansammlungsguthaben* for the model point as a whole at the start of policy year k."""
    return av_sur_pp(k) * pols_if(12 * k)


def av_sur_at(k, timing):
    """The fund-level *Ansammlungsguthaben* inside year k: ``av_sur_pp_at x pols_if(12 k)``."""
    return av_sur_pp_at(k, timing) * pols_if(12 * k)


def av_sur_release(k):
    """The *Ansammlungsguthaben* leaving the fund at the end of period k.

    The same shape as :func:`av_release`: the balance carried out by the policies that leave,
    and the whole balance at ``k = n - 1``.  Read by :func:`check_av_sur_roll_fwd` alone.
    """
    n = aufschub_y()
    if k >= n:
        return 0.0
    if k == n - 1:
        return av_sur_pp_at(k, "AFT_INT") * pols_if(12 * k)
    return av_sur_pp_at(k, "AFT_INT") * (pols_if(12 * k) - pols_if(12 * (k + 1)))


def accounts():
    """The accounts the movements of the core's ``account_move_columns()`` move: ``av``, the
    *Deckungskapital* :func:`av_pp`, and ``av_sur``, the *Ansammlungsguthaben*
    :func:`av_sur_pp`.

    A movement of either is added inside the policy year by :func:`av_pp_at` or
    :func:`av_sur_pp_at`, at ``"AFT_PREM"`` for the timing ``start`` and at ``"AFT_INT"`` for
    ``end``; one that moves the guarantee raises the premiums paid back on death,
    :func:`prem_cum_pp`.

    Override reason: the contract keeps two accounts, the Deckungskapital and the
    Ansammlungsguthaben, products/klassische_rentenversicherung/technical-notes.md:737
    """
    return ("av", "av_sur")


def accounts_open(k):
    """Whether the accounts take movements in policy year k: before the *Rentenbeginn*,
    ``k < aufschub_y()``.

    From ``k = n`` both balances are zero, converted into the annuity or paid out, so no
    movement and no payment of one falls there.

    Override reason: the annual block of the accounts runs in the accumulation phase only,
    products/klassische_rentenversicherung/technical-notes.md:959
    """
    return k < aufschub_y()


def account_move_pols(k, timing):
    """The count the movements of policy year k are paid on: the in-force at the year's
    anniversary, ``pols_if(12 k)``, at either timing.

    The accounts are annual and weighted at the anniversary count (:func:`av`,
    :func:`av_release`): a policy leaving inside the year carries the balance struck at its
    end, the ``end`` movements included, so every movement of the year is paid on the count
    the year opened with, as :func:`check_av_roll_fwd` counts it.

    Override reason: the population of the annual block is pols_if(12k),
    products/klassische_rentenversicherung/technical-notes.md:968
    """
    return pols_if(12 * k)


def admin_av_sur_pp(k):
    """The administration charge taken from the *Ansammlungsguthaben* in policy year k, per
    policy, negative: ``- charge_admin_sur_av_ann x (A(k) + bonus_credited_pp(k))``, the balance
    before the charge, the opening balance of the year plus its surplus credit.

    Zero where the model point has no *Ansammlungsguthaben* at the valuation date
    (``av_sur_pp_init`` 0, the neutral value), and zero outside the *Aufschubzeit*, where
    :func:`accounts_open` closes. The charge is an entry of :func:`account_move_columns` at the
    timing ``end``, after the year's surplus credit: a booking inside the contract, column
    ``""``, no payment, and no movement of the guarantee. The *Deckungskapital* is not touched.

    Override reason: the *Ansammlungsguthaben* bears an administration charge of its own in the
    accumulation phase, products/klassische_rentenversicherung/technical-notes.md:810
    """
    if float(model_point()["av_sur_pp_init"]) <= 0.0 or not accounts_open(k):  # noqa: F821
        return 0.0
    balance = av_sur_pp(k) + bonus_credited_pp(k)                     # noqa: F821
    return -float(param("charge_admin_sur_av_ann")) * balance         # noqa: F821


def account_move_columns():
    """The entries of the core's account movements the product books, in order: the core's
    pot and subsidy entries (none on the neutral values), then the administration charge on the
    *Ansammlungsguthaben*, ``admin_av_sur``, of :func:`admin_av_sur_pp`, on the account
    ``av_sur`` at the timing ``end``, column ``""`` and no movement of the guarantee; then, where
    the agreed top-up is due (:func:`event_acts` of :func:`topup_m` and :func:`topup_amount`
    above 0), the top-up ``topup``, :func:`topup_pp`, into the *Deckungskapital* at the timing
    ``start``, column ``premiums`` and moving the guarantee, and its acquisition cost
    ``topup_cost``, :func:`topup_cost_pp`, out of the same account at ``start``, column ``""``;
    then, where the agreed withdrawal is due (:func:`event_acts` of :func:`wd_m` and
    :func:`wd_amount` above 0), the withdrawal ``withdrawal``, :func:`wd_pp`, out of the
    *Deckungskapital* at the timing ``end``, column ``claims_partial`` and moving the guarantee;
    then, where the agreed transfer in is due (:func:`event_acts` of :func:`transfer_in_m` and
    :func:`transfer_in_amount` above 0), the transfer in ``transfer_in``, :func:`transfer_in_pp`,
    into the *Deckungskapital* at the timing ``start``, column ``transfer_in`` and moving the
    guarantee.

    Override reason: the administration charge on the *Ansammlungsguthaben* is a movement of
    that account, products/klassische_rentenversicherung/technical-notes.md:810; the agreed
    top-up is a movement of the *Deckungskapital*, products/klassische_rentenversicherung/technical-notes.md, "The agreed top-up";
    the agreed withdrawal is a payment out of the *Deckungskapital*,
    products/klassische_rentenversicherung/technical-notes.md, "The agreed withdrawal"; the agreed
    transfer in is a payment into the *Deckungskapital*,
    products/klassische_rentenversicherung/technical-notes.md, "The agreed transfer in"
    """
    entries = pot_move_columns() + subsidy_move_columns() + (        # noqa: F821
        ("admin_av_sur", admin_av_sur_pp, "av_sur", "end", "", False),)  # noqa: F821
    if event_acts(topup_m()) and topup_amount() > 0.0:               # noqa: F821
        entries = entries + (                                        # noqa: F821
            ("topup", topup_pp, "av", "start", "premiums", True),    # noqa: F821
            ("topup_cost", topup_cost_pp, "av", "start", "", False))  # noqa: F821
    if event_acts(wd_m()) and wd_amount() > 0.0:                     # noqa: F821
        entries = entries + (                                        # noqa: F821
            ("withdrawal", wd_pp, "av", "end", "claims_partial", True),)  # noqa: F821
    if event_acts(transfer_in_m()) and transfer_in_amount() > 0.0:   # noqa: F821
        entries = entries + (                                        # noqa: F821
            ("transfer_in", transfer_in_pp, "av", "start", "transfer_in", True),)  # noqa: F821
    return entries


def wd_year():
    """The policy year of the agreed withdrawal's payment, -1 for none.

    The withdrawal ``wd_m()`` (a policy month counted from 1) is paid out of the account of the
    policy year that contains its month, ``(event_t(wd_m()) - account_move_origin_mth()) // 12``,
    so the year is closed at its end, after the year's interest. -1 where :func:`event_acts` of
    :func:`wd_m` is false, that is for 0 (never) and for a past event, which name no year of the
    frame. An event behind the frame names a year beyond it, and no movement falls in the frame.
    """
    if not event_acts(wd_m()):                                       # noqa: F821
        return -1
    return (event_t(wd_m()) - account_move_origin_mth()) // 12       # noqa: F821


def wd_pp(k):
    """The withdrawal paid per policy out of the *Deckungskapital* in policy year k, negative:
    minus the agreed amount :func:`wd_amount`, limited to the account after the year's interest and
    before the movements at the year's end, ``av_pp_at(k, "AFT_PREM") + int_credited_pp(k)``; 0.0 in
    every year but :func:`wd_year`.

    The account is not read at ``"AFT_INT"``, which contains the movement itself. No charge and no
    fee falls on the withdrawal, and the *Ansammlungsguthaben* is not drawn on. The payment is the
    column ``claims_partial`` at the year's last month, paid on ``pols_if(12 k)``, and it moves the
    guaranteed benefit, so the premiums paid back on death fall from the following year
    (:func:`prem_cum_pp`). Nothing is paid after the *Rentenbeginn*, the account being closed there.

    Override reason: the agreed withdrawal is a payment out of the *Deckungskapital*,
    products/klassische_rentenversicherung/technical-notes.md, "The agreed withdrawal"
    """
    if k != wd_year():                                               # noqa: F821
        return 0.0
    balance = av_pp_at(k, "AFT_PREM") + int_credited_pp(k)           # noqa: F821
    return -min(wd_amount(), max(0.0, balance))                      # noqa: F821


def topup_year():
    """The policy year of the agreed top-up's payment, -1 for none.

    The top-up ``topup_m()`` (a policy month counted from 1) pays into the account of the policy
    year that begins in its month, where the month is the first of a policy year, and otherwise
    into the year that begins after it: ``(event_t(topup_m()) - account_move_origin_mth() + 11) // 12``
    on the core's grid, where the origin is the start of policy year 0. -1 where
    :func:`event_acts` of :func:`topup_m` is false, that is for 0 (never) and for a past event,
    which name no year of the frame. An event behind the frame names a year beyond it, and no
    movement falls in the frame.
    """
    if not event_acts(topup_m()):                                    # noqa: F821
        return -1
    return (event_t(topup_m()) - account_move_origin_mth() + 11) // 12  # noqa: F821


def topup_pp(k):
    """The top-up paid per policy into the *Deckungskapital* in policy year k: :func:`topup_amount`
    in its year :func:`topup_year`, else 0.0.

    The amount is the agreed *Einmalbetrag* into the account; it is a payment across the contract's
    boundary in the column ``premiums`` at the first month of the year, paid on
    ``pols_if(12 k)``, and it moves the guaranteed benefit, so the premiums paid back on death rise
    from the following year (:func:`prem_cum_pp`). It is not part of :func:`prem_pp`, the premium of
    the schedule, and not of the *Beitragssumme*. No minimum or maximum is tested, and
    :func:`topup_effect` is not read.

    Override reason: the agreed top-up is a movement of the *Deckungskapital*, products/klassische_rentenversicherung/technical-notes.md, "The agreed top-up"
    """
    if k == topup_year():                                            # noqa: F821
        return topup_amount()                                        # noqa: F821
    return 0.0


def topup_cost_pp(k):
    """The acquisition cost of the top-up in policy year k, per policy, negative: the agreed
    top-up's share ``charge_acq_sp_once`` of :func:`topup_pp`, taken from the *Deckungskapital* at
    the start of the year. 0.0 on a net tariff (:func:`is_net_tariff`), which carries no
    acquisition charge, and in every year but the top-up's.

    It is a booking inside the contract, column ``""``: no payment, and no movement of the
    guarantee. The *Ansammlungsguthaben* is not touched.

    Override reason: the top-up bears its own acquisition charge, products/klassische_rentenversicherung/technical-notes.md, "The agreed top-up"
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    return -param("charge_acq_sp_once") * topup_pp(k)                # noqa: F821


def transfer_in_year():
    """The policy year of the agreed transfer in's payment, -1 for none.

    The transfer in ``transfer_in_m()`` (a policy month counted from 1) pays into the account of
    the policy year that begins in its month, where the month is the first of a policy year, and
    otherwise into the year that begins after it: ``(event_t(transfer_in_m()) - account_move_origin_mth() + 11) // 12``
    on the core's grid, where the origin is the start of policy year 0, as the top-up's year is.
    -1 where :func:`event_acts` of :func:`transfer_in_m` is false, that is for 0 (never) and for a
    past event, which name no year of the frame. An event behind the frame names a year beyond it,
    and no movement falls in the frame.

    Override reason: the agreed transfer in is a movement of the *Deckungskapital*,
    products/klassische_rentenversicherung/technical-notes.md, "The agreed transfer in"
    """
    if not event_acts(transfer_in_m()):                              # noqa: F821
        return -1
    return (event_t(transfer_in_m()) - account_move_origin_mth() + 11) // 12  # noqa: F821


def transfer_in_pp(k):
    """The capital transferred in per policy into the *Deckungskapital* in policy year k:
    :func:`transfer_in_amount` in its year :func:`transfer_in_year`, else 0.0.

    The amount is the capital that comes in from another contract as a single payment; it is a
    payment across the contract's boundary in the column ``transfer_in`` at the first month of the
    year, paid on ``pols_if(12 k)``, and it moves the guaranteed benefit, so the premiums paid back
    on death rise from the following year (:func:`prem_cum_pp`). It is not a premium, and no charge
    and no acquisition cost falls on it. Nothing is paid after the *Rentenbeginn*, the account being
    closed there.

    Override reason: the agreed transfer in is a movement of the *Deckungskapital*,
    products/klassische_rentenversicherung/technical-notes.md, "The agreed transfer in"
    """
    if k == transfer_in_year():                                      # noqa: F821
        return transfer_in_amount()                                  # noqa: F821
    return 0.0


def transfer_out_rate(t):
    """The monthly rate of the agreed transfer out: 1.0 in the month :func:`transfer_out_m` falls
    in, where :func:`transfer_allowed` is 1 and the month lies before the *Rentenbeginn*
    (``duration(t) < aufschub_y()``), else 0.0.

    Every contract of the model point leaves in that one month, the whole cohort beside its deaths
    and lapses (the core's :func:`pols_exit_other`), so the rate is 1.0 there and 0.0 in every
    other month, never for 0 (never) and never for a past event.

    Override reason: the agreed transfer out is a further exit of the whole contract to another
    provider, products/klassische_rentenversicherung/technical-notes.md, "The agreed transfer out"
    """
    if (transfer_allowed() == 1                                      # noqa: F821
            and event_falls(transfer_out_m(), t)                     # noqa: F821
            and duration(t) < aufschub_y()):                         # noqa: F821
        return 1.0
    return 0.0


def transfer_out_pp(t):
    """The payment per transferred contract in month t, outgo positive in the column
    ``transfer_out``: the *Deckungskapital* and the *Ansammlungsguthaben* of the policy year of
    t at their end, ``av_pp_at(k, "AFT_INT") + av_sur_pp_at(k, "AFT_INT")`` with ``k = duration(t)``,
    the balance the leavers carry out of the fund (:func:`av_release`, :func:`av_sur_release`).

    No *Stornoabzug* falls on it, and no expense per claim (``expenses_claim``) is taken on a
    transfer. 0.0 where :func:`transfer_out_rate` is 0.0.

    Override reason: the agreed transfer out is a further exit of the whole contract to another
    provider, products/klassische_rentenversicherung/technical-notes.md, "The agreed transfer out"
    """
    if transfer_out_rate(t) == 0.0:                                  # noqa: F821
        return 0.0
    k = duration(t)                                                  # noqa: F821
    return av_pp_at(k, "AFT_INT") + av_sur_pp_at(k, "AFT_INT")       # noqa: F821


def exit_other_columns():
    """The further exits of the contract: the agreed transfer out to another provider, where
    :func:`transfer_allowed` is 1 and ``event_acts(transfer_out_m())``, the entry
    ``("transfer_out", transfer_out_rate, transfer_out_pp, "transfer_out")``; ``()`` on every other
    point, the neutral values included.

    The survivors of the transfer's month leave at its end, after the deaths and the lapses of that
    month, and take the year-end balances of both accounts with them (:func:`av_release`,
    :func:`av_sur_release`); the payment stands in the result column ``transfer_out``.

    Override reason: a change of provider is a further exit that pays the balance of the contract
    into the result column ``transfer_out``, products/klassische_rentenversicherung/technical-notes.md,
    "The agreed transfer out"
    """
    if transfer_allowed() == 1 and event_acts(transfer_out_m()):     # noqa: F821
        return (("transfer_out", transfer_out_rate, transfer_out_pp, "transfer_out"),)
    return ()


def av_moved(k, account):
    """The movements of an account in policy year k for the model point as a whole, a **state
    movement** not a cash flow: the core's ``account_move_pp`` at ``start`` and at ``end``,
    times ``pols_if(12 k)``.

    Read by :func:`check_av_roll_fwd` and :func:`check_av_sur_roll_fwd`, and only where
    ``account_move_columns()`` names a movement; the payments of the movements stand in their
    result columns.
    """
    return ((account_move_pp(k, account, "start")                    # noqa: F821
             + account_move_pp(k, account, "end")) * pols_if(12 * k))  # noqa: F821


# ----------------------------------------
# The Sec. 169(3) parallel account, carried as a difference


def spread_diff_pp(k):
    """Delta(k): ``av_spread_pp(k) - av_pp(k)`` at the start of period k.

    The two accounts differ **only** in the acquisition charge, so the model carries the
    difference rather than a second full recursion — with ``gamma`` and ``rho`` taken at the
    same euro amount in both **[std]**, which is what makes the difference exact.

    Zero at the frame's start.  That is exact for new business and is a **simplification for
    an in-force point**, where the interest the spread account earned on the amounts not yet
    deducted is discarded; every in-force model point therefore opens at
    ``duration_init >= surr_spread_years``, once the charge is fully amortised under both
    treatments.  Zero again from the paid-up row ``k = pup_year - 1`` on a contract
    converting in the frame, :func:`pup_converts`, the two accounts having merged at the
    paid-up value.
    """
    if k <= k_start():
        return 0.0
    if k >= aufschub_y():
        return 0.0
    if k == pup_year() - 1 and pup_converts():
        return 0.0
    return spread_diff_pp_at(k - 1, "AFT_INT")


def spread_diff_pp_at(k, timing):
    """The difference recursion inside period k.

    ``"AFT_INT"`` is ``(Delta(k) + alpha(k) - alpha~(k)) x (1 + i)``: the year's excess of the
    zillmered charge over the evenly spread one, added to the running difference and rolled
    forward at the *Rechnungszins*.  ``"BEF_PREM"`` and ``"AFT_PREM"`` are the opening
    difference.

    The difference is large in the first five years — on the anchor cell the whole 25 ‰ is
    taken in the first year against one fifth of it — and it **never returns to zero**,
    because the spread account earns interest on what has not yet been deducted.
    """
    if timing in ("BEF_PREM", "AFT_PREM"):
        return spread_diff_pp(k)
    if timing == "AFT_INT":
        return ((spread_diff_pp(k) + charge_acq_pp(k) - charge_acq_spread_pp(k))
                * (1.0 + int_rate("surr")))
    raise ValueError("invalid timing")


def av_spread_pp(k):
    """Vtilde(k): the § 169 Abs. 3 *Deckungskapital* per policy at the start of year k."""
    return av_pp(k) + spread_diff_pp(k)


def av_spread_pp_at(k, timing):
    """The § 169 Abs. 3 *Deckungskapital* inside year k: ``av_pp_at + spread_diff_pp_at``."""
    return av_pp_at(k, timing) + spread_diff_pp_at(k, timing)


# ----------------------------------------
# Rates


def decl_rate(k):
    """d(k): the declared *laufende Verzinsung* for the model point's scenario in year k.

    Read from *decl_rate_table.csv* at ``(scenario_id, calendar_year_y(k))``, the rows of the
    point's generation (``table_generation``), clamped to the table's calendar range so a projection running past its last declared year holds that
    year flat.  2,55 % level on the ``base`` path, 1,50 % on ``low`` **[std]**.

    **The declared rate contains the guarantee.**  It is the *Garantieverzinsung* plus the
    *laufende Zinsüberschussbeteiligung*, never a surplus on top of the guarantee.
    """
    scen = scenario_id()
    lo, hi = data.decl_rate_years()[scen]                            # noqa: F821
    y = min(max(calendar_year_y(k), lo), hi)
    table = data.decl_rate_table_dict_of(                            # noqa: F821
        table_generation(data.decl_rate_table_generations()))        # noqa: F821
    return float(table["decl_rate"][(scen, y)])


def bonus_rate(k):
    """b(k): the interest-surplus rate, ``max(0, decl_rate(k) - int_rate("bonus"))``.

    1,55 % on the anchor cell's 1,00 % vintage against a 2,55 % declaration; **zero in every
    policy year** on point 6's 2,75 % vintage against the same declaration, because a contract already
    guaranteed more than the declared rate receives no interest surplus.  That is a real and
    important German result, not a modelling artefact, and it is what the ``max(0, .)``
    exists to produce.
    """
    return max(0.0, decl_rate(k) - int_rate("bonus"))


def lapse_rate(t):
    """w(t): the annual surrender rate in period t.

    From *lapse_table.csv*, holding the last row for durations beyond the table.  **Zero from
    the *Rentenbeginn***: there is no surrender in the payout phase.

    The table's ``duration`` column is the **contractual policy year**, 1-based, so the
    lookup goes through :func:`policy_year`: the frame's first month ``t = 0`` reads
    duration 1, and so do the eleven months after it.  Every level is **[std]**; the one
    shaped feature is the **duration-12 step**, at the twelve-year threshold § 20 Abs. 1
    Nr. 6 EStG puts on the halving of the taxable gain, so German Schicht-3 surrenders are
    suppressed approaching duration 12 and spike at it — which the model reads across months
    132 to 143.

    It also carries the § 165 cash-out branch: where a *Beitragsfreistellung* would leave a
    paid-up annuity below the *Mindestversicherungsleistung*, the rate is 1 in the policy year
    before the paid-up one and the whole surviving cohort leaves at the surrender value.

    This is the **annual** rate, flat across a policy year; :func:`lapse_rate_mth` is what the
    recursion applies.

    Override reason: below the *Mindestversicherungsleistung* § 165 cashes the contract out
    at the surrender value, a rate of 1 in that year, and there is no surrender from
    *Rentenbeginn*, products/klassische_rentenversicherung/technical-notes.md:442
    """
    if not in_deferment(t):
        return 0.0
    pup = pup_year()
    if pup > 0 and duration(t) == pup - 2 and pup_cashout():
        return 1.0
    return lapse_rate_base(t)


# ----------------------------------------
# Benefits, values and the Beitragsfreistellung election


def db_base_pp(k):
    """Dcheck(k): the death benefit measured on **start-of-year** balances.

    Used for one thing only — striking the *Risikobeitrag* through :func:`nar_pp`.  A risk
    charge computed on the post-premium, post-charge balance would make the recursion
    circular, since that balance depends on the charge.  Compare :func:`db_pp`, which is what
    a claim actually pays and reads end-of-year balances: the two are different quantities
    with deliberately similar names.
    """
    mp = model_point()
    form = mp["death_benefit_form"]
    paid = prem_cum_pp(k) + prem_pp(k)
    if form == "premium_refund":
        return paid
    if form == "reserve":
        return av_pp(k)
    if form == "max":
        return max(paid, av_pp(k))
    raise ValueError("invalid death_benefit_form")


def db_pp(k):
    """D(k): the death benefit per policy actually paid on a death in period k.

    Three documented designs, on **end-of-year** balances: *Beitragsrückgewähr* (the premiums
    paid, including the year's), the accumulated *Deckungskapital*, or the larger of the two;
    plus the *Ansammlungsguthaben* where ``db_incl_surplus`` is set. Under the use
    ``erlebensbonus`` the *Ansammlungsguthaben* is not added, whatever ``db_incl_surplus``
    says: the surplus of that use raises the benefit at the *Rentenbeginn* only.

    **Zero after the *Rentenbeginn*.**  *Beitragsrückgewähr in der Rentenbezugsphase* was not
    established by any source in this product's corpus, so it is not asserted; what the corpus
    does establish for post-*Rentenbeginn* death is the *Rentengarantiezeit*, which is
    modelled in :func:`pols_annuity`.
    """
    mp = model_point()
    if k >= aufschub_y():
        return 0.0
    form = mp["death_benefit_form"]
    paid = prem_cum_pp(k) + prem_pp(k)
    if form == "premium_refund":
        base = paid
    elif form == "reserve":
        base = av_pp_at(k, "AFT_INT")
    elif form == "max":
        base = max(paid, av_pp_at(k, "AFT_INT"))
    else:
        raise ValueError("invalid death_benefit_form")
    if int(mp["db_incl_surplus"]) and surplus_use() != "erlebensbonus":
        base = base + av_sur_pp_at(k, "AFT_INT")
    return base


def call_phase_year(k):
    """Whether policy year k opens in the *Abrufphase*: ``claim_status_mth(12 k)`` is ``call_phase``.

    The first month of the year is the one that counts, because the surrender value is one
    figure per policy year. A year that opens in the call phase is paid its value before the
    *Stornoabzug*; a year that opens outside it keeps the deduction of its cost group. On the
    neutral values (``claim_status`` ``none``, ``call_from_m`` 0) the phase is never
    ``call_phase``, so the question is False and nothing changes.
    """
    return claim_status_mth(12 * k) == "call_phase"                  # noqa: F821


def surr_charge_pp(k):
    """The *Stornoabzug*: ``stornoabzug_rate x (av_pp_at + av_sur_pp_at)`` at ``"AFT_INT"``.

    A **flat percentage of the pre-deduction value with no duration term**, which is the
    shape § 169 Abs. 5 VVG allows: a deduction is permitted only if agreed, quantified and
    appropriate, and an agreement of a deduction in respect of not-yet-amortised *Abschluss-
    und Vertriebskosten* is void.  A duration-graded deduction that unwound over the first
    years would be exactly the void kind.  2,0 % on ``zillmer_25`` and nil on ``zillmer_40``
    **[std]**; whatever it is set to, :func:`cv_pp` cannot fall below :func:`cv_floor_pp`.

    The one exception is a policy year that opens in the *Abrufphase* (:func:`call_phase_year`):
    there no *Stornoabzug* is taken, and the charge is 0.0.
    """
    if call_phase_year(k):
        return 0.0
    table = data.charge_table_dict_of(                               # noqa: F821
        table_generation(data.charge_table_generations()))           # noqa: F821
    return (float(table["stornoabzug_rate"][
        model_point()["cost_group"]])
        * (av_pp_at(k, "AFT_INT") + av_sur_pp_at(k, "AFT_INT")))


def cv_tariff_pp(k):
    """Rbar(k): the tariff surrender value, both accounts net of the *Stornoabzug*."""
    return (av_pp_at(k, "AFT_INT") + av_sur_pp_at(k, "AFT_INT")
            - surr_charge_pp(k))


def cv_floor_pp(k):
    """Runder(k): the § 169 Abs. 3 VVG floor — the five-year-spread *Deckungskapital*.

    ``av_spread_pp_at(k, "AFT_INT")``, and the *Deckungskapital* **alone**: § 169 Abs. 3
    speaks of the reserve, and profit shares sit on top of the statutory minimum rather than
    inside it, which is the reading § 165 Abs. 2's "surrender value ... including profit
    shares" supports.  The alternative reading, in which the floor also carries the
    *Ansammlungsguthaben*, is not implemented and would make the floor bind at every duration.
    """
    return av_spread_pp_at(k, "AFT_INT")


def cv_pp(k):
    """R(k): the surrender value per policy, ``max(cv_tariff_pp(k), cv_floor_pp(k))``.

    On the anchor cell the **floor binds through k = 3** — the zillmered account has not yet
    caught up with the evenly spread one — and stops binding once the *Ansammlungsguthaben*
    has outgrown the interest residual and the *Stornoabzug*.  Both branches are therefore
    exercised on the anchor cell alone, which is why the floor is not merely present but
    tested.
    """
    return max(cv_tariff_pp(k), cv_floor_pp(k))


def pup_year():
    """The contractual policy year of the *Beitragsfreistellung*, 1-based; 0 = never.

    The model point carries the election as its first paid-up policy month, the core's
    :func:`pup_m`, counted from 1 with 0 for never: the contract is premium-free from the
    start of policy year ``pup_year``, month ``12 (pup_year - 1) + 1``, so the year is
    ``(pup_m() - 1) // 12 + 1``.  A month inside a policy year is rounded down to the start
    of that year.
    """
    m = pup_m()
    return (m - 1) // 12 + 1 if m > 0 else 0


def pup_start_mth():
    """The first paid-up month of the agreed *Beitragsfreistellung*: ``12 x (pup_year() - 1)``.

    The contract is premium-free from the start of policy year ``pup_year``, the completed
    policy months ``12 x (pup_year() - 1)``; -1 where ``pup_year()`` is 0, no election.  The
    core's state of a month, ``prem_status_mth``, reads it, and :func:`paid_up` and
    :func:`prem_pp` ask it.

    Override reason: the contract is premium-free from the start of the policy year of the
    election, products/klassische_rentenversicherung/technical-notes.md:155
    """
    return 12 * (pup_year() - 1) if pup_year() > 0 else -1


def reinstate_start_mth():
    """The completed policy months from which a premium-free contract pays premium again:
    ``reinstate_m() - 1``, the month of the agreed reinstatement counted from 1, where
    :func:`event_acts` of :func:`reinstate_m` holds; -1, never.

    The core's :func:`prem_status_mth` turns a ``paid_up`` contract ``paying`` from this month
    on, where it lies after :func:`prem_free_start_mth` and not before the valuation month, so
    the premium of the schedule flows again from the first instalment due in that month. No
    amount is paid back for the premium-free time: the benefit follows the account, which lacks
    the premiums of that time. The conversion of the election and the cash-out at the minimum
    are unchanged, and the administration charge of a year returns to the rate of the paying
    contract with the year, as :func:`paid_up` asks the state.

    A reinstatement that does not fall on a policy anniversary pays in its own year only the
    share of the instalments due from its month on (:func:`prem_flow_share_y`). The cells that
    ask the state of the first month of a year (:func:`paid_up`, the premium-free rate of the
    charge) still count that year as premium-free: the year is a proportional one, as the owner
    decided on 2026-12-02.

    Override reason: the agreed reinstatement of the model point, column ``reinstate_m``,
    products/klassische_rentenversicherung/technical-notes.md, "The agreed reinstatement"
    """
    if event_acts(reinstate_m()):                                    # noqa: F821
        return reinstate_m() - 1                                     # noqa: F821
    return -1


def arrears_paid_up_m():
    """The months from the valuation date after which a contract in arrears turns paid-up,
    the item ``arrears_m_to_paid_up`` of *param_tariff_type.csv*, 2; -1 would hold the state.

    A contract in *Verzug* is, after the reminder and the termination by the insurer, converted
    into a premium-free one (sections 166 and 165 VVG), two months after the valuation date as
    in the *Kapitallebensversicherung*: the state ``prem_status_mth`` reads this hook, so the
    premium stays stopped and ``charge_admin_pp`` takes the premium-free rate from that policy
    year on. The rule applies to a point in ``arrears`` only; on every other state the cell
    is not read.

    Override reason: the arrears of the classic annuity turn premium-free after the two months
    of the item, products/klassische_rentenversicherung/technical-notes.md, "Premium arrears into the paid-up state"
    """
    return int(param("arrears_m_to_paid_up"))                        # noqa: F821


def paid_up(k):
    """True where the contract has been made premium-free by ``pup_year``.

    ``pup_year`` is the **contractual policy year** of the *Beitragsfreistellung*, 1-based,
    with 0 meaning "never", so the paid-up row is ``k = pup_year - 1`` and the contract is
    premium-free from there on: the core's question of the state, ``is_prem_paid_up(12 k)``,
    paid-up in the first month of policy year k, from :func:`pup_start_mth` on.  It asks the
    paid-up state, not whether the premium flows, and stays on the first month of the year:
    the agreed *Beitragsfreistellung* starts at a policy anniversary and a paid-up state of
    the valuation date holds over the frame, so the state of the first month is that of the
    year; a deferral or a pause is not paid-up and reaches the premium through
    :func:`prem_pp` alone.

    A **deterministic election** on the model point, not a decrement rate: a scalar
    per-policy account cannot carry two sub-populations with different *Deckungskapital*, and
    no source establishes a rate.  A portfolio model needs the sub-population split this one
    does not have.
    """
    return is_prem_paid_up(12 * k)                                   # noqa: F821


def pup_at_valuation():
    """Whether the contract is *beitragsfrei* at the valuation date: ``is_prem_paid_up(t_start())``.

    A *Beitragsfreistellung* before the valuation date, ``pup_m`` up to ``duration_m_init``,
    one whose paid-up year is the first projected year, and the state ``prem_status`` =
    ``paid_up`` of the model point: the contract is a paid-up contract from the first
    projected month, a state of the valuation date that reads no account before it.  Its
    *Deckungskapital* is the account the point opens with, :func:`av_open_pp`; no reset, no uplift
    and no cash-out of an election fall in the frame (:func:`pup_converts`), and its
    paid-up annuity is :func:`pup_annuity_mth_pp`.
    """
    return is_prem_paid_up(t_start())                                # noqa: F821


def pup_converts():
    """Whether an election converts the contract to a paid-up one inside the frame.

    An election, ``pup_year() > 0``, of a contract paying at the valuation date, not
    :func:`pup_at_valuation`, whose paid-up annuity reaches the *Mindestversicherungsleistung*,
    not :func:`pup_cashout`: the paid-up row ``k = pup_year - 1`` resets the *Deckungskapital*
    to :func:`pup_value_pp`, and :func:`pup_uplift` is booked in the year before it.  An
    election whose paid-up year does not begin before the *Rentenbeginn*,
    :func:`pup_before_payout`, converts nothing: there is no account left to reset.
    """
    return pup_before_payout() and not pup_at_valuation() and not pup_cashout()


def pup_before_payout():
    """Whether the paid-up year of the election begins before the *Rentenbeginn*.

    ``pup_year() > 0 and pup_year() - 1 < aufschub_y()``; False on a point without
    ``pup_m``.  An election whose paid-up year begins with the *Rentenbeginn* or after it acts
    in no month (decision of the owner, 2026-12-08): the premium ends at the *Rentenbeginn*
    anyway and the account is annuitised or commuted, so there is no account to reset, no
    uplift and no cash-out.  A call in the call phase or ``ret_shift_m`` that moves the
    *Rentenbeginn* to or before the month of the election leaves it without effect.
    """
    return pup_year() > 0 and pup_year() - 1 < aufschub_y()


def pup_value_pp():
    """The § 165 paid-up value: the § 169 Abs. 3–5 value at the end of row ``pup_year - 2``.

    ``max(av_pp_at, av_spread_pp_at)`` at ``"AFT_INT"`` of that year — the § 165 rule that the
    premium-free benefit is calculated on the calculation basis of the premium calculation,
    **on the basis of the surrender value under § 169 paragraphs 3 to 5**.  No *Stornoabzug*
    is taken on this route **[std]**: Abs. 5 is drafted for a payout on *Kündigung*, and here
    the contract continues.  On a contract paid-up at the valuation date,
    :func:`pup_at_valuation`, the value of the account of the valuation date,
    ``max(av_pp, av_spread_pp)`` at the opening of the first projected year: the account the
    point states, as for an election in the first projected month.
    """
    if pup_at_valuation():
        k = k_start()
        return max(av_pp(k), av_spread_pp(k))
    pup = pup_year()
    if pup <= 0:
        return 0.0
    return max(av_pp_at(pup - 2, "AFT_INT"), av_spread_pp_at(pup - 2, "AFT_INT"))


def pup_annuity_mth_pp():
    """The *beitragsfreie Rente*, monthly, per policy: the annuity of the paid-up contract.

    On a contract paid-up at the valuation date, :func:`pup_at_valuation`, the paid-up
    annuity the point states, the core's ``paid_up_annuity_pp_init()``, an annual amount,
    over 12, where it is above 0; else, and for an election in the frame, the paid-up value
    bought at the **guaranteed** factor, ``pup_value_pp() / rf_unit x rf_guar_pp()``.  0
    where the contract is neither paid-up nor elects.  :func:`pup_cashout` tests it against
    the *Mindestversicherungsleistung*.
    """
    if pup_at_valuation() and paid_up_annuity_pp_init() > 0.0:       # noqa: F821
        return paid_up_annuity_pp_init() / 12.0                      # noqa: F821
    if not pup_at_valuation() and pup_year() <= 0:
        return 0.0
    return pup_value_pp() / param("rf_unit") * rf_guar()             # noqa: F821


def pup_cashout():
    """True where the paid-up annuity would fall below the *Mindestversicherungsleistung*.

    § 165 VVG gives the conversion right only where the agreed minimum insurance benefit is
    reached; below it the insurer must pay the surrender value attributable to the insurance,
    **including profit shares**, under § 169.  The test here is
    ``pup_annuity_mth_pp() < min_annuity_mth``: the monthly annuity the paid-up value would
    buy at the **guaranteed** factor, against a 30,00 € threshold **[std]**.  True on model
    point 8, whose paid-up value at duration 2 buys 5,45 € a month.  False on a contract
    paid-up at the valuation date, :func:`pup_at_valuation`: the cash-out of an election
    falls at the end of the year before the paid-up one, before the frame, and the point
    states a contract in force.  False, too, where the paid-up year does not begin before the
    *Rentenbeginn*, :func:`pup_before_payout`: that election acts in no month, so nothing is
    cashed out.
    """
    pup = pup_year()
    if pup <= 0 or pup_at_valuation() or not pup_before_payout():
        return False
    threshold = param("min_annuity_mth")                             # noqa: F821
    return bool(pup_annuity_mth_pp() < threshold)


def pup_uplift(k):
    """The *Deckungskapital* credited by the paid-up reset, booked in the transition year.

    ``(pup_value_pp() - av_pp_at(k, "AFT_INT")) x pols_if(k + 1)`` in the transition row
    ``k = pup_year - 2``, and zero everywhere else and on every point that never converts.
    It is the step between the zillmered end-of-year balance and the § 169 Abs. 3–5 paid-up
    value the contract restarts from, and it is **real money** rather than a bookkeeping
    entry: without it the fund-level roll-forward of :func:`check_av_roll_fwd` would not
    close at that ``k``.

    Booked in the row **before** the paid-up row ``k = pup_year - 1`` because that is the row
    whose roll-forward needs it; the technical notes describe the same amount from the
    receiving row's point of view.  Zero where the election does not begin before the
    *Rentenbeginn* (:func:`pup_before_payout`): it does not convert, so no account is credited.
    """
    pup = pup_year()
    if pup <= 0 or k != pup - 2 or not pup_converts():
        return 0.0
    return (pup_value_pp() - av_pp_at(k, "AFT_INT")) * pols_if(12 * (k + 1))


# ----------------------------------------
# Decrements and the in-force recursion


def pols_if(t):
    """l(t): the number of policies in force at the **start** of period t.

    ``pols_if_init()`` at the frame's start — ``t = 0`` for new business and
    ``t = t_start()`` for an in-force point — then
    ``l(t+1) = l(t) - deaths - surrenders - commutations``, **month by month**.  This is the
    weight on every monthly cash flow of the same :func:`result_cf` row; the annuity is
    weighted by :func:`pols_annuity` instead, which differs inside the *Rentengarantiezeit*.

    ``pols_if(12k)`` — the count at an anniversary — is **bit-identical to the annual-step
    model's** ``pols_if(k)``, because both decrements compound geometrically and the order
    within a month is the annual model's order within a year: deaths first, surrenders on the
    survivors of them.  What the finer grid changes is the **split** between the two, not the
    total: competing monthly means a life that would have died in the annual model's year-end
    ordering may surrender first, so deaths fall and surrenders rise by the same count.

    ``pols_if(proj_len())`` — one past the frame's last row — is defined and is **zero**,
    because ``mort_rate`` is 1 in the policy year at attained age ``omega_age() - 1``.  It is
    read by :func:`check_decrement_closure` and by nothing else, and :func:`result_cf` stops
    at ``proj_len() - 1``.

    Override reason: the commutation at *Rentenbeginn* is an exit beside deaths and
    surrenders, products/klassische_rentenversicherung/technical-notes.md:787
    """
    if t < t_start() or t > proj_len():
        return 0.0
    if t == t_start():
        return pols_if_init()
    return pols_if_at(t - 1, "AFT_DECR")


def pols_if_at(t, timing):
    """The number of policies in force at a point inside period t.

    ``"BEF_DECR"``
        l(t), the start of the month, before any decrement; the same number as
        :func:`pols_if` and the weight on that month's cash flows.

    ``"AFT_DEATH"``
        after deaths, before surrenders — the processing order takes deaths at the end of the
        month and surrenders after them **[std order]**, so this is the population surrenders
        are taken from.  It is the annual-step model's order, one twelfth of the way along.

    ``"AFT_DECR"``
        l(t+1), the end-of-month state, after deaths, surrenders, the further exits of the
        core's ``pols_exit_other(t)`` where ``exit_other_columns()`` names one, and — at the
        last accumulation month ``t = 12n - 1`` — the commutation split.

    Override reason: ``"AFT_DEATH"`` subtracts the deaths,
    products/klassische_rentenversicherung/technical-notes.md:781, and ``"AFT_DECR"``
    subtracts the commutation at *Rentenbeginn* beside deaths and surrenders,
    products/klassische_rentenversicherung/technical-notes.md:787
    """
    if timing == "BEF_DECR":
        return pols_if(t)
    if timing == "AFT_DEATH":
        return pols_if(t) - pols_death(t)
    if timing == "AFT_DECR":
        left = pols_if(t) - pols_death(t) - pols_lapse(t)
        if exit_other_columns():                                     # noqa: F821
            left = left - pols_exit_other(t)                         # noqa: F821
        return left - pols_commutation(t)
    raise ValueError("invalid timing")


def pols_surv_rb():
    """The policies surviving to the *Rentenbeginn*: ``l - deaths - surrenders`` at ``n - 1``.

    The population the *Kapitalwahlrecht* splits.  Struck at the end of the last accumulation
    **month** ``t = 12n - 1``, after that month's decrements and before the commutation — the
    same instant as the annual-step model's end of row ``n - 1``, and the same number.  The
    further exits of that month, the core's ``pols_exit_other``, leave before it where
    ``exit_other_columns()`` names one.
    """
    t_rb = 12 * aufschub_y() - 1
    left = pols_if(t_rb) - pols_death(t_rb) - pols_lapse(t_rb)
    if exit_other_columns():                                         # noqa: F821
        return left - pols_exit_other(t_rb)                          # noqa: F821
    return left


def kapitalwahl_rate():
    """kappa: the share of the policies surviving to the *Rentenbeginn* that take the capital.

    From the model point's ``kapitalwahl_rate`` column, the column that leads the capital
    choice: the share annuitised is ``1 - kapitalwahl_rate()`` (:func:`annuitised_share`), and
    the common column ``annuitize_share`` is read by no formula.
    """
    return float(model_point()["kapitalwahl_rate"])


def pols_commutation(t):
    """The policies taking the *Kapitalabfindung* at the *Rentenbeginn*.

    ``kapitalwahl_rate x pols_surv_rb()`` in the last accumulation month ``t = 12n - 1`` and
    zero at every other t.  The rate is a **model-point attribute, not a behavioural
    formula**: the annuitise-or-commute decision is a tax comparison — the *Ertragsanteil* on
    each instalment against half the *Unterschiedsbetrag* taxed once — and this model computes
    no tax, so the rate stands in for a calculation it does not perform.
    """
    if t != 12 * aufschub_y() - 1:
        return 0.0
    return kapitalwahl_rate() * pols_surv_rb()


def pols_annuitization(t):
    """The policies converting to the annuity at the *Rentenbeginn*.

    ``(1 - kapitalwahl_rate) x pols_surv_rb()`` in the last accumulation month ``t = 12n - 1``
    and zero elsewhere.  It is ``pols_if(12n)`` by construction, and it is the count the
    *Rentengarantiezeit* instalments are paid on however many annuitants are still alive.
    """
    if t != 12 * aufschub_y() - 1:
        return 0.0
    return (1.0 - kapitalwahl_rate()) * pols_surv_rb()


def rgz_years():
    """m: the *Rentengarantiezeit* in whole years from the *Rentenbeginn*; 0 = none.

    ``guarantee_period_m() // 12``, the years of the core's :func:`guarantee_period_m`, the
    model point's period in months: the model pays ``12 x rgz_years()`` guaranteed
    instalments.  A period that is no whole number of years is rounded down.
    """
    return guarantee_period_m() // 12


def pols_annuity(t):
    """a(t): the count the annuity instalments of month t are **paid on**, the policies in
    payment, ``pols_payout(t) + pols_guar_runoff(t)``.

    The living annuitants, :func:`pols_payout`, and the policies whose annuitant has died in
    payment while the *Rentengarantiezeit* runs on, the core's run-off ``pols_guar_runoff``:
    inside the guarantee the instalment is due whether or not the annuitant is alive, after
    it the survivors alone.  Each policy in payment is paid the instalment of the share
    annuitised (:func:`annuitised_share`), so the count is that of the policies, not of the
    share.  Zero before the *Rentenbeginn*.
    """
    return pols_payout(t) + pols_guar_runoff(t)                      # noqa: F821


def pols_annuity_admin(t):
    """The count the administration of the payout phase is borne on in month t.

    Zero before the *Rentenbeginn*; the **annuitised** count inside the
    *Rentengarantiezeit*, ``12n <= t < 12n + 12m``, ``pols_annuitization(12n - 1)``, the
    contracts administered whether or not the annuitant is alive; the survivors in force,
    :func:`pols_if`, after it.  On a point in payment at the valuation date the count in
    payment, :func:`pols_annuity`.  :func:`expenses_maint` reads it.
    """
    if is_payout_init():                                             # noqa: F821
        return pols_annuity(t)
    n_mth = 12 * aufschub_y()
    if t < n_mth:
        return 0.0
    if t < n_mth + 12 * rgz_years():
        return pols_annuitization(n_mth - 1)
    return pols_if(t)


# ----------------------------------------
# The Rentenbeginn and the annuity in payment


def capital_gross_pp():
    """The accumulated value per policy at the *Rentenbeginn*, before the *Bewertungsreserven*.

    ``av_pp_at(n - 1, "AFT_INT") + av_sur_pp_at(n - 1, "AFT_INT")``: both accounts, at the
    end of the last accumulation **policy year** ``k = n - 1``, after that year's crediting.
    The contract value used for annuitisation includes the *Überschussbeteiligung*.  Unchanged
    by the conversion: the *Rentenbeginn* is an anniversary — month ``12n`` — and both accounts
    are annual constructions struck there.
    """
    k_rb = aufschub_y() - 1
    return av_pp_at(k_rb, "AFT_INT") + av_sur_pp_at(k_rb, "AFT_INT")


def val_reserve_pp():
    """The *Bewertungsreserven* crystallised at the *Rentenbeginn*, per policy.

    ``bwr_rate x capital_gross_pp()``, 1,5 % **[std]**, but not less than the stated Sockelbetrag
    ``sockel_pp_init`` of the model point where that column is above 0: the participation carries
    a stated minimum amount, paid whatever the level of the reserves, and the larger of the two is
    credited at the *Rentenbeginn*. The Sockelbetrag is not carried forward and not credited with
    interest. Where the column is 0 the rule does not act and the rate alone stands, so no error
    is raised on the neutral value. The mechanic is cited twice
    over — participation in the *Bewertungsreserven* is *hälftig* under § 153 Abs. 3 VVG and
    the transition to annuity payment is a key point for it — and **no amount, ratio or
    reserve level was established anywhere**, so the rate is a placeholder sized to be visible
    without dominating.  Policyholders also participate during the payout phase; that
    continuing participation is not modelled.
    """
    rate_part = param("bwr_rate") * capital_gross_pp()               # noqa: F821
    sockel = float(model_point()["sockel_pp_init"])                  # noqa: F821
    if sockel <= 0.0:
        return rate_part
    return max(rate_part, sockel)


def term_bonus_ret_pp():
    """The terminal bonus entitlement per policy at the *Rentenbeginn*, added to the conversion
    capital: 0.0 where the entitlement is not stated or the contract is already in payment.

    Terminal bonus, Schlussueberschuss: the entitlement is an expectancy that falls due at the
    *Rentenbeginn*, not a benefit on death or on surrender before it. Where the column
    ``term_bonus_pp_init`` is above 0 and the contract is not in payment at the valuation date,
    the stated amount is accumulated at the declared rate of each policy year from ``k_start()``
    up to the *Rentenbeginn*, ``value x (1 + decl_rate(k))`` for each ``k`` in
    ``k_start() .. aufschub_y() - 1``, and the result is the amount added to the conversion
    capital :func:`capital_conv_pp`. Death and surrender before the *Rentenbeginn* do not pay the
    full entitlement; they pay the pro rata share :func:`term_bonus_exit_pp` of it, in the
    death benefit and the surrender value. Zero on the neutral value of the column, so nothing
    changes there, and no error is raised.
    """
    stated = float(model_point()["term_bonus_pp_init"])              # noqa: F821
    if stated <= 0.0 or is_payout_init():                            # noqa: F821
        return 0.0
    value = stated
    for k in range(k_start(), aufschub_y()):                         # noqa: F821
        value = value * (1.0 + decl_rate(k))                         # noqa: F821
    return value


def term_bonus_exit_pp(k):
    """The pro rata terminal bonus entitlement per policy paid on an exit in policy year k before
    the *Rentenbeginn*: 0.0 where the entitlement is not stated, the contract is in payment at the
    valuation date, or the year k lies at or after the *Rentenbeginn*.

    Where the column ``term_bonus_pp_init`` is above 0 on a contract not yet in payment, the stated
    amount is accumulated at the declared rate up to the end of policy year k, ``value x (1 +
    decl_rate(j))`` for each ``j`` in ``k_start() .. k``, and weighted by ``min(1, (k + 1) /
    aufschub_y())``, the share of the deferment the policy has run through by the end of the year.
    :func:`benefit_death_pp` adds it to the death benefit and :func:`benefit_lapse_pp` to the
    surrender value, with no *Stornoabzug* taken on it. Zero on the neutral value of the column,
    so nothing changes there, and no error is raised.
    """
    stated = float(model_point()["term_bonus_pp_init"])              # noqa: F821
    if stated <= 0.0 or is_payout_init() or k >= aufschub_y():       # noqa: F821
        return 0.0
    value = stated
    for j in range(k_start(), k + 1):                                # noqa: F821
        value = value * (1.0 + decl_rate(j))                         # noqa: F821
    return value * min(1.0, (k + 1) / aufschub_y())                  # noqa: F821


def capital_conv_pp():
    """K: the conversion capital per policy, ``max(guar_capital_pp, capital_gross + val_reserve + term_bonus)``.

    The contract value used for annuitisation, including *Überschussbeteiligung* and
    *Bewertungsreserven*, **subject to a minimum guaranteed contract value** stated in the
    general contract data.  The floor is inoperative on the anchor cell, whose
    ``guar_capital_pp`` is nil, and binds on point 13. The terminal bonus entitlement
    :func:`term_bonus_ret_pp` is part of the capital where it is stated, and is zero otherwise,
    in which case the capital is the one without it.

    The commuting policyholders receive this same amount: the corpus gives no basis for paying
    them less than the annuitants convert, and inventing one would be a charge no source
    supports.
    """
    extra = term_bonus_ret_pp()                                      # noqa: F821
    if extra == 0.0:
        return max(guar_capital_pp(),                                # noqa: F821
                   capital_gross_pp() + val_reserve_pp())
    return max(guar_capital_pp(),                                    # noqa: F821
               capital_gross_pp() + val_reserve_pp() + extra)


def annuity_rate_curr():
    """f_c: the *aktueller Rentenfaktor* at the annuitant's attained age at *Rentenbeginn*.

    Read from *rentenfaktor_table.csv* at ``(rf_scenario_id, issue_age + aufschub_y)``.
    German insurers derive the current factor of a deferred contract from the tariff they are
    then writing for **immediately beginning annuities**, which is why the immediate-annuity
    document is the direct evidence for the deferred contract's conversion basis.  Every level
    here is **[std]**: no market factor was established for any carrier in any year.
    """
    mp = model_point()
    table = data.rentenfaktor_table_dict_of(                         # noqa: F821
        table_generation(data.rentenfaktor_table_generations()))     # noqa: F821
    return float(table["annuity_rate_curr"][
        (mp["rf_scenario_id"], issue_age() + aufschub_y())])


def rf_curr():
    """The current *Rentenfaktor* of the core: RV's own, :func:`annuity_rate_curr`.

    The factor of *rentenfaktor_table.csv* at the attained age at *Rentenbeginn*, which the
    core's applied factor ``rf_applied`` compares with the guaranteed one by ``rf_form``.

    Override reason: the current factor is the tariff's table for immediately beginning
    annuities, products/klassische_rentenversicherung/technical-notes.md:85
    """
    return annuity_rate_curr()


def annuity_rate_appl():
    """f: the applied *Rentenfaktor*, the core's ``rf_applied()``.

    By ``rf_form``: ``guar_max``, the form of every shipped point, the greater of the
    guaranteed ``rf_guar()`` (``rf_guar_pp``) and the current :func:`rf_curr`; ``guar_only``
    the guaranteed, ``current_only`` the current.  At the start of annuity payments a
    second *Rentenfaktor* is compared with the guaranteed one and **the higher of the two is
    guaranteed for the annuity payment period**.  That ``max`` is a written option on the
    insurer's own future annuity tariff, and the deterministic path does not price it.

    Both branches ship: 32,00 € on the anchor cell, where the current factor wins over a
    guaranteed 28,00 €, and the guarantee binding on point 13.  A model applying the
    guaranteed factor alone understates the anchor cell's annuity by 12,5 %.
    """
    return rf_applied()                                              # noqa: F821


def annuity_guar_mth_pp():
    """G: the *garantierte Rente*, monthly, per policy.

    ``capital_conv_pp() / rf_unit x annuity_rate_appl()`` — the conversion rule in one line,
    the *Rentenfaktor* quoted per ``rf_unit`` = 10 000 € of capital, a row of
    *param_tariff_type.csv*.
    Struck once, at the *Rentenbeginn*, and level for life thereafter; only this part is
    guaranteed, the *Überschussrente* beside it is not.  On a point in payment at the
    valuation date the annuity it states, ``annuity_pp_init() / 12``, the core's read cell of
    a year's amount.
    """
    if is_payout_init():                                             # noqa: F821
        return annuity_pp_init() / 12.0                              # noqa: F821
    return capital_conv_pp() / param("rf_unit") * annuity_rate_appl()       # noqa: F821


def annuity_sur_mth_pp(k):
    """U(k): the *Überschussrente*, monthly, per policy, by *Überschussverwendung*.

    The argument is the **policy year**, because all three escalations are annual: an
    *Überschussrente* is redeclared once a year and steps on the anniversary, so the twelve
    instalments of a payout year are equal and the monthly grid refines when they are *paid*
    rather than what they are.

    ``konstant``
        ``sur_ann_rate x G``, level.  Set from a whole-period projection at outset and
        falling if the insurer earns less.

    ``volldynamisch``
        ``G x ((1 + sur_ann_growth)^j - 1)`` with ``j = k - n`` the completed payout years:
        nil in the first payout year and rising with actual surplus development thereafter.

    ``teildynamisch``
        ``theta sur_ann_rate G + G ((1 + theta sur_ann_growth)^j - 1)``: a stated combination
        of the two, half of each at ``theta = 0.5``.

    ``fallend``
        Falling surplus annuity, a rule of the product: ``sur_ann_fall_rate x G x
        (1 - sur_ann_fall_decay)^j`` with ``j = k - n`` the completed payout years. The first
        payout year carries ``sur_ann_fall_rate`` of the guaranteed annuity and each later year
        lower by the factor ``1 - sur_ann_fall_decay``, so the surplus annuity starts highest
        and falls year by year while the guaranteed annuity stays level.

    ``zusatzdynamik``
        Additional dynamic annuity, a rule of the product: the whole annuity, guaranteed and
        surplus together, is ``(1 + sur_ann_zd_rate) x G x (1 + sur_ann_zd_growth)^j`` with
        ``j = k - n`` the completed payout years, so the surplus annuity is
        ``U = (1 + sur_ann_zd_rate) x G x (1 + sur_ann_zd_growth)^j - G``. From the start of
        payment it pays an immediately raised annuity, below the level of the ``konstant``
        form at the given rates, and the whole annuity rises by ``sur_ann_zd_growth`` each
        payout year. On the shipped values the start-of-payment rate of 8 % lies below the 12 %
        of the ``konstant`` form. The two parameters are read only on that branch.

    The three systems and their *directions* are established; **no level, rate or split was
    established for any of them**, so all three parameters are **[std]**. The fourth system,
    ``fallend``, is a rule of this product with its two parameters **[std]** as well, and the
    fifth, ``zusatzdynamik``, is a rule of this product with its two parameters **[std]** too.

    On a point in payment at the valuation date the *Überschussrente* it states,
    ``annuity_sur_pp_init() / 12``, is the starting level of every year, and the use
    ``surplus_use_payout()`` then sets how it moves from there. Rule, stated in English:
    for a contract in payment at the valuation date (``is_payout_init()``) let
    ``u0 = annuity_sur_pp_init() / 12`` and ``s = max(0, k - duration_m_init() // 12)``, the
    completed policy years since the valuation date. If ``s == 0`` the result is ``u0``, so
    the policy year of the valuation date pays exactly the stated surplus annuity. For
    ``volldynamisch`` the result is ``(g0 + u0) * (1 + sur_ann_growth) ** s - g0``; for
    ``teildynamisch`` it is ``u0 + g0 * ((1 + sur_ann_theta * sur_ann_growth) ** s - 1)``,
    where ``g0 = annuity_guar_mth_pp()`` is the guaranteed monthly annuity. For ``konstant``,
    ``fallend`` and ``zusatzdynamik`` the result is ``u0``, level, as before. Nothing changes
    for a contract before *Rentenbeginn*, and no error is raised for any use.
    """
    if is_payout_init():                                             # noqa: F821
        u0 = annuity_sur_pp_init() / 12.0                            # noqa: F821
        s = max(0, k - duration_m_init() // 12)                      # noqa: F821
        if s == 0:
            return u0
        use = surplus_use_payout()                                   # noqa: F821
        g0 = annuity_guar_mth_pp()                                   # noqa: F821
        if use == "volldynamisch":
            return (g0 + u0) * (1.0 + param("sur_ann_growth")) ** s - g0  # noqa: F821
        if use == "teildynamisch":
            return (u0 + g0 * ((1.0 + param("sur_ann_theta") * param("sur_ann_growth")) ** s
                               - 1.0))                               # noqa: F821
        return u0
    mp = model_point()
    n = aufschub_y()
    if k < n:
        return 0.0
    rate = param("sur_ann_rate")                                     # noqa: F821
    growth = param("sur_ann_growth")                                 # noqa: F821
    theta = param("sur_ann_theta")                                   # noqa: F821
    j = k - n
    system = mp["surplus_use_payout"]
    guar = annuity_guar_mth_pp()
    if system == "konstant":
        return rate * guar
    if system == "volldynamisch":
        return guar * ((1.0 + growth) ** j - 1.0)
    if system == "teildynamisch":
        return (theta * rate * guar
                + guar * ((1.0 + theta * growth) ** j - 1.0))
    if system == "fallend":
        fall_rate = param("sur_ann_fall_rate")                       # noqa: F821
        fall_decay = param("sur_ann_fall_decay")                     # noqa: F821
        return fall_rate * guar * (1.0 - fall_decay) ** j
    if system == "zusatzdynamik":
        zd_rate = param("sur_ann_zd_rate")                           # noqa: F821
        zd_growth = param("sur_ann_zd_growth")                       # noqa: F821
        return ((1.0 + zd_rate) * guar * (1.0 + zd_growth) ** j - guar)
    raise ValueError("invalid surplus_use_payout")


def annuitised_share():
    """The share of the capital converted into the annuity at the *Rentenbeginn*:
    ``1 - kapitalwahl_rate()``.

    The *Kapitalwahlrecht* leads: of the capital at the *Rentenbeginn* the share
    ``kapitalwahl_rate`` is paid out as the *Kapitalabfindung* and the rest annuitised, so
    each policy in payment is paid the annuity of ``1 - kapitalwahl_rate()`` of its capital
    (the core's instalments take the share).  1 on a point in payment at the valuation date,
    whose stated annuity is the annuity of the share it annuitised.

    Override reason: the capital choice of the class is ``kapitalwahl_rate``, the share
    annuitised its complement, products/klassische_rentenversicherung/technical-notes.md:818
    """
    if is_payout_init():                                             # noqa: F821
        return 1.0
    return 1.0 - kapitalwahl_rate()


def payout_guar_pp():
    """The guaranteed annuity per policy and month at the *Rentenbeginn*: G,
    :func:`annuity_guar_mth_pp`, before the share annuitised.

    Override reason: the guaranteed annuity is the conversion capital at the applied
    *Rentenfaktor*, products/klassische_rentenversicherung/technical-notes.md:85
    """
    return annuity_guar_mth_pp()


def payout_sur_pp():
    """The *Überschussrente* per policy and month at the *Rentenbeginn*: U of the first payout
    year, ``annuity_sur_mth_pp(aufschub_y())``, before the share annuitised, plus the bonus
    annuity :func:`bonus_annuity_mth_pp` where that is above 0.

    The bonus annuity is allotted from surplus before the *Rentenbeginn* and is paid beside the
    annuity from the *Rentenbeginn* on, in the same rhythm (see :func:`bonus_annuity_mth_pp`).
    Where it is 0 the result is the surplus annuity alone, as before.

    Override reason: the *Überschussrente* is struck by the *Überschussverwendung* of the
    payout, and an allotted *Bonusrente* is added to it, products/klassische_rentenversicherung/technical-notes.md:85
    """
    base = annuity_sur_mth_pp(aufschub_y())
    bonus = bonus_annuity_mth_pp()                                   # noqa: F821
    if bonus == 0.0:
        return base
    return base + bonus


def payout_sur_pp_mth(t):
    """The *Überschussrente* a month in month t before the share: U of the policy year,
    ``annuity_sur_mth_pp(duration(t))``, plus the bonus annuity :func:`bonus_annuity_mth_pp`
    in every month from the *Rentenbeginn* on.

    ``konstant`` level, ``volldynamisch`` and ``teildynamisch`` rising at each anniversary of
    the *Rentenbeginn* (:func:`annuity_sur_mth_pp`); the core's instalment
    ``payout_sur_inst_pp`` takes it times the share annuitised, the escalation and the months
    of the instalment. The allotted bonus annuity is level, and it is not escalated by the
    *Überschussverwendung*. Before the *Rentenbeginn*, and where the bonus annuity is 0, the
    result is the surplus annuity alone.

    Override reason: the *Überschussrente* is redeclared once a payout year by the
    *Überschussverwendung* of the payout, and an allotted *Bonusrente* is paid beside it,
    products/klassische_rentenversicherung/technical-notes.md:85
    """
    base = annuity_sur_mth_pp(duration(t))                           # noqa: F821
    bonus = bonus_annuity_mth_pp()                                   # noqa: F821
    if bonus == 0.0 or duration(t) < aufschub_y():                   # noqa: F821
        return base
    return base + bonus


def bonus_annuity_mth_pp():
    """The *Bonusrente* already allotted to a deferred annuity, monthly, per policy:
    ``bonus_annuity_pp_init / 12``, the annual amount of the model point in euros.

    A bonus annuity allotted from surplus is promised from the allotment on and stands on its own
    bonus reserve (:func:`bonus_capital_ret_pp`). It is paid from the *Rentenbeginn* beside the
    annuity, in the same pay months, to the policies that annuitise (:func:`payout_sur_pp_mth`),
    and the policies that take the *Kapitalabfindung* receive the bonus reserve instead.
    A policy that dies or surrenders before the *Rentenbeginn* receives the bonus reserve
    at its exit year (:func:`bonus_capital_exit_pp`), through the death benefit and the
    surrender value.
    On a point in payment at the valuation date the cell is 0: the annuity it states already
    contains any bonus annuity. Zero on the neutral value of the column, so nothing changes there.
    """
    if is_payout_init():                                             # noqa: F821
        return 0.0
    return float(model_point()["bonus_annuity_pp_init"]) / 12.0      # noqa: F821


def bonus_capital_ret_pp():
    """The bonus reserve per policy at the *Rentenbeginn*: the capital the *Kapitalabfindung*
    pays for the allotted *Bonusrente*, zero where there is none.

    Zero where :func:`bonus_annuity_mth_pp` is 0. Where the column ``bonus_res_pp_init`` is above
    0 the reserve at the valuation date is accumulated at the declared rate of each policy year
    up to the *Rentenbeginn*: ``bonus_res_pp_init`` times ``(1 + decl_rate(k))`` for each
    ``k`` in ``k_start() .. aufschub_y() - 1``. Otherwise the reserve is the value of the
    *Bonusrente* at the applied *Rentenfaktor*, the inverse of the conversion
    :func:`annuity_guar_mth_pp`: ``bonus x rf_unit / annuity_rate_appl()``, and zero where that
    factor is not above 0.

    Read by :func:`claims_other` alone for the commuters; it is not part of the capital
    :func:`capital_conv_pp` and not of the reserve.
    """
    bonus = bonus_annuity_mth_pp()                                   # noqa: F821
    if bonus <= 0.0:
        return 0.0
    res = float(model_point()["bonus_res_pp_init"])                  # noqa: F821
    if res > 0.0:
        value = res
        for k in range(k_start(), aufschub_y()):                     # noqa: F821
            value = value * (1.0 + decl_rate(k))                     # noqa: F821
        return value
    f = annuity_rate_appl()                                          # noqa: F821
    if f <= 0.0:
        return 0.0
    return bonus * param("rf_unit") / f                              # noqa: F821


def bonus_capital_exit_pp(k):
    """The bonus reserve per policy paid on a death or surrender in policy year k before the
    *Rentenbeginn*: the full capital of the allotted *Bonusrente* is paid, not a pro rata share.

    Zero where :func:`bonus_annuity_mth_pp` is 0 (the neutral value of ``bonus_annuity_pp_init``,
    and a contract in payment at the valuation date), and zero where ``k`` lies at or after the
    *Rentenbeginn*. Where the column ``bonus_res_pp_init`` is above 0 the reserve stated at the
    valuation date is carried at the declared rate of each policy year up to the end of policy
    year k, ``bonus_res_pp_init`` times ``(1 + decl_rate(j))`` for each ``j`` in
    ``k_start() .. k``. Otherwise the reserve is the value of the bonus annuity at the applied
    *Rentenfaktor*, :func:`bonus_capital_ret_pp`. No *Stornoabzug* is taken on it.

    Read by :func:`benefit_death_pp` and :func:`benefit_lapse_pp` alone. The conversion capital,
    the reserves and the surrender value checks do not carry it. Zero on the neutral value of the
    column, so nothing changes there, and no error is raised.
    """
    bonus = bonus_annuity_mth_pp()                                   # noqa: F821
    if bonus <= 0.0 or k >= aufschub_y():                            # noqa: F821
        return 0.0
    res = float(model_point()["bonus_res_pp_init"])                  # noqa: F821
    if res > 0.0:
        value = res
        for j in range(k_start(), k + 1):                            # noqa: F821
            value = value * (1.0 + decl_rate(j))                     # noqa: F821
        return value
    return bonus_capital_ret_pp()                                    # noqa: F821


def pols_payout(t):
    """The policies in payment in month t whose annuitant lives.

    In the months the core's phase is ``annuity`` and the annuity in payment
    (``is_in_payout``): the annuitants in force, :func:`pols_if`, over the share annuitised,
    since the in-force count after the *Kapitalabfindung* is the share of the policies that
    did not commute and each policy in payment is paid the annuity of the share; 0.0
    where nothing is annuitised and in every other month.

    Override reason: the annuitants are the policies converting at the *Rentenbeginn*, each
    paid the share annuitised, products/klassische_rentenversicherung/technical-notes.md:787
    """
    if claim_status_mth(t) != "annuity" or not is_in_payout(t):      # noqa: F821
        return 0.0
    share = annuitised_share()
    if share == 0.0:
        return 0.0
    return pols_if(t) / share


def annuity_pp(t):
    """The annuity instalment per policy in payment in month t: the guaranteed and the
    surplus instalment of the core, ``payout_guar_inst_pp(t) + payout_sur_inst_pp(t)``.

    **The *Rente* is monthly, and is paid in the rhythm of its frequency**: ``G + U(k)``, the
    amounts of the hooks :func:`payout_guar_pp` and :func:`payout_sur_pp`, ``U`` stepping
    once a year (:func:`payout_sur_pp_mth`), times the share annuitised, the escalation
    and the months of the instalment, in the pay months of ``annuity_freq`` and
    ``annuity_timing`` (monthly in advance on every shipped point).  Zero before the
    *Rentenbeginn* and outside a pay month.

    No administration charge is deducted, and the charge table holds none: the
    *Rentenfaktor* is exogenous here and already carries the
    tariff's payout loading, so deducting again would charge it twice.
    """
    return payout_guar_inst_pp(t) + payout_sur_inst_pp(t)            # noqa: F821


def annuity_guar(t):
    """The guaranteed annuity paid to the living annuitants in month t:
    ``payout_guar_inst_pp(t) x pols_payout(t)``.

    The guaranteed part of :func:`annuity_payments`; the part from surplus is the core's
    ``claims_annuity_bonus``, the guaranteed instalments paid on after the annuitant's death
    inside the *Rentengarantiezeit* the core's ``claims_guarantee``.  0.0 where the
    instalment is.
    """
    inst = payout_guar_inst_pp(t)                                    # noqa: F821
    if inst == 0.0:
        return 0.0
    return inst * pols_payout(t)


def annuity_payments(t):
    """The annuity outgo in month t: ``annuity_guar(t) + claims_annuity_bonus(t) +
    claims_guarantee(t) + claims_survivor(t)``.

    The guaranteed annuity of the living annuitants, their *Überschussrente*, inside the
    *Rentengarantiezeit* the guaranteed instalment paid on for the annuitants who have died
    in payment, the core's run-off ``pols_guar_runoff``, and the survivor's annuity
    (*Hinterbliebenenrente*) of the core, ``claims_survivor``: where the point states a
    ``survivor_share`` and a second life alive (the tariff ``rente_hinterbliebene``), the
    share of the annuity to the second life after the annuitant's death in payment, from the
    end of a guarantee still running.  0.0 in ``claims_survivor`` on every other point.
    """
    return (annuity_guar(t) + claims_annuity_bonus(t) + claims_guarantee(t)  # noqa: F821
            + claims_survivor(t))                                    # noqa: F821


def annuity_due_factor():
    """A **diagnostic**: the present value of the point's annuity of 1 euro a month at
    *Rentenbeginn*, ``12 x annuity_pv(annuity_start_mth(), "annuity")``.

    The core's present value on the bases of the purpose ``annuity`` (the contract's where
    the tariff gives the purpose no set of its own): the table of the annuity role, its
    interest, the frequency, the timing, the *Rentengarantiezeit*, a *Zeitrente* and the
    escalation of the point.  **No cash flow reads it.**  The implied *Rentenfaktor* is
    ``10 000 / annuity_due_factor()``.

    It exists because this model publishes a **[std]** *Rentenfaktor* and a **[std]** annuity
    table, and those two are **not calibrated to each other**.  The *Rentenfaktor* is
    authoritative: it fixes the benefit amount, while the mortality proxy fixes only how long
    that amount is paid.  Publishing the factor the proxy would imply makes the gap visible
    rather than hidden.
    """
    return 12.0 * annuity_pv(annuity_start_mth(), "annuity")         # noqa: F821


# ----------------------------------------
# Claims, expenses and the cash flow statement


def claim_kinds():
    """The benefit kinds of :func:`claims`: death, lapse and the *Kapitalabfindung*.

    The annuity itself is **not** a claim kind: it is a recurring benefit with its own
    weighting rule and is published as :func:`annuity_payments`.

    Override reason: the claims are death, lapse and commutation, and the annuity is a
    column of its own, products/klassische_rentenversicherung/technical-notes.md:876
    """
    return ("DEATH", "LAPSE", "COMMUTATION")


def benefit_death_pp(t):
    """D(k): what a death in **month** t pays, ``db_pp(duration(t))``, plus in the deferment
    the pro rata terminal bonus :func:`term_bonus_exit_pp` of the policy year and the allotted
    bonus reserve :func:`bonus_capital_exit_pp` of the policy year.

    The **counts are monthly and the amounts are annual**: a claim is recognised in the
    month it happens, and what it is paid is the value struck at the end of that
    *Versicherungsperiode* — § 169 Abs. 3 VVG's *zum Schluss der laufenden
    Versicherungsperiode*, the year for this tariff, and the year the *Beitrag* was paid in
    advance for.  In the deferment the stated terminal bonus entitlement is paid pro rata on
    top of ``db_pp``, with no *Stornoabzug*; where ``term_bonus_pp_init`` is 0 nothing is
    added. In the deferment an allotted bonus annuity (``bonus_annuity_pp_init`` above 0)
    brings its full bonus reserve on a death, with no *Stornoabzug* and no pro rata share;
    where that column is 0 nothing is added. ``db_pp(k)`` itself never carries either amount.
    **Zero after the *Rentenbeginn***, where ``db_pp`` is zero and the entitlement is
    paid at the *Rentenbeginn* through the conversion capital.

    **In payment** the refund on death of the forms ``premium_refund_less_annuity`` and
    ``capital_less_annuity`` (``annuity_death_form``): the core's :func:`annuity_refund_pp`
    divided by the share annuitised, because the count in force in payment is the share of
    the policies that did not choose the capital and the core pays the refund per policy in
    payment (``pols_payout(t)`` is ``pols_if(t)`` over the share), so ``claims(t, "DEATH")``
    is the core's ``payout_refund(t)``.  0.0 where nothing is annuitised, and 0.0 on every
    other form (the form is not read then), so the forms ``none`` and ``guarantee_period``
    pay nothing in payment as before.

    Override reason: the death benefit is the policy year's ``D(duration(t))`` in the
    deferment and the refund on death in payment, products/klassische_rentenversicherung/technical-notes.md:785
    """
    if in_deferment(t):                                              # noqa: F821
        extra = term_bonus_exit_pp(duration(t))                      # noqa: F821
        if extra == 0.0:
            benefit = db_pp(duration(t))
        else:
            benefit = db_pp(duration(t)) + extra
        cap = bonus_capital_exit_pp(duration(t))                     # noqa: F821
        if cap == 0.0:
            return benefit
        return benefit + cap
    if annuity_death_form() not in ("premium_refund_less_annuity",   # noqa: F821
                                    "capital_less_annuity"):
        return 0.0
    share = annuitised_share()
    if share <= 0.0:
        return 0.0
    return annuity_refund_pp(t) / share                              # noqa: F821


def payout_capital_pp():
    """The capital per policy at *Rentenbeginn* the refund ``capital_less_annuity`` starts from.

    On a point in payment at the valuation date its stated ``capital_conv_pp_init()``,
    otherwise the conversion capital times the share annuitised,
    ``capital_conv_pp() * annuitised_share()``: the refund of a partial capital choice
    refers to the annuitised share.

    Override reason: the capital annuitised at *Rentenbeginn* is the conversion capital of
    the share, products/klassische_rentenversicherung/technical-notes.md:1260
    """
    if is_payout_init():                                             # noqa: F821
        return capital_conv_pp_init()                                # noqa: F821
    return capital_conv_pp() * annuitised_share()


def payout_prem_cum_pp(t):
    """The premiums paid per policy up to and including month t that the refund
    ``premium_refund_less_annuity`` refers to: the annuitised share of them.

    ``annuitised_share() * prem_cum_pp_init()`` before ``t_start()``, then the share of each
    month's ``prem_inst_pp(t)`` added.

    Override reason: the refund of a partial capital choice refers to the annuitised share,
    products/klassische_rentenversicherung/technical-notes.md:1260
    """
    if t < t_start():                                                # noqa: F821
        return annuitised_share() * prem_cum_pp_init()               # noqa: F821
    return payout_prem_cum_pp(t - 1) + annuitised_share() * prem_inst_pp(t)   # noqa: F821


def payout_annuity_cum_pp(t):
    """The guaranteed annuities paid per policy up to and including month t, the amount the
    refund on death deducts.

    ``annuity_paid_cum_pp_init()`` before ``t_start()``, then the guaranteed instalment
    ``payout_guar_inst_pp(t)`` of each month added; the instalment from surplus does not
    reduce the refund.

    Override reason: the refund is reduced by the guaranteed annuities paid only,
    products/klassische_rentenversicherung/technical-notes.md:1260
    """
    if t < t_start():                                                # noqa: F821
        return annuity_paid_cum_pp_init()                            # noqa: F821
    return payout_annuity_cum_pp(t - 1) + payout_guar_inst_pp(t)     # noqa: F821


def benefit_lapse_pp(t):
    """R(k): what a surrender in **month** t pays, ``cv_pp(duration(t))``, plus in the deferment
    the pro rata terminal bonus :func:`term_bonus_exit_pp` of the policy year and the allotted
    bonus reserve :func:`bonus_capital_exit_pp` of the policy year.

    Paid on the survivors of the month's deaths; zero in the payout phase, where there is no
    surrender. The terminal bonus share and the bonus reserve are paid without a *Stornoabzug*;
    where ``term_bonus_pp_init`` and ``bonus_annuity_pp_init`` are 0 the result is ``cv_pp`` alone.
    ``cv_pp(k)`` itself never carries either amount.

    Override reason: the surrender value is the policy year's ``R(duration(t))``,
    products/klassische_rentenversicherung/technical-notes.md:786
    """
    extra = term_bonus_exit_pp(duration(t))                          # noqa: F821
    if extra == 0.0:
        benefit = cv_pp(duration(t))
    else:
        benefit = cv_pp(duration(t)) + extra
    cap = bonus_capital_exit_pp(duration(t))                         # noqa: F821
    if cap != 0.0:
        benefit = benefit + cap
    return benefit


def claims_other(t, kind):
    """The *Kapitalabfindung*, kind ``"COMMUTATION"``: ``capital_conv_pp() x pols_commutation(t)``,
    plus the bonus reserve :func:`bonus_capital_ret_pp` times ``pols_commutation(t)`` where an
    allotted *Bonusrente* is in force at the *Rentenbeginn*.

    Paid under the *Kapitalwahlrecht* in the last accumulation month ``12n - 1`` and in no
    other.  The commuters receive the same capital the annuitants convert,
    *Bewertungsreserven* included, and, on a deferred annuity with an allotted bonus annuity,
    the bonus reserve beside it. Where that reserve is 0 the result is the conversion capital
    alone, as before. Raises ``ValueError`` for any other kind.

    Override reason: the commuters receive the conversion capital ``K``,
    products/klassische_rentenversicherung/technical-notes.md:818
    """
    if kind == "COMMUTATION":
        extra = bonus_capital_ret_pp()                               # noqa: F821
        if extra == 0.0:
            return capital_conv_pp() * pols_commutation(t)
        return capital_conv_pp() * pols_commutation(t) + extra * pols_commutation(t)
    raise ValueError("invalid kind")


def stamm_factor():
    """The share of a rule that falls once per contract and not per slice: 1.0 on the
    *Stammscheibe* of the contract, 0.0 on every other slice.

    ``is_stamm_slice()`` read as a factor, so that a per-contract expense is multiplied by it
    and the slices that are not the *Stammscheibe* (a *Dynamik*, a *Zuzahlung*, a *Nachversicherung*
    or any other slice) carry none of it. A point of the slice ``stamm`` is 1.0, and no error is
    raised on any point.

    Read by :func:`expense_acq_pp_once`, :func:`expense_admin_pp_ann` and
    :func:`expense_annuity_pp_ann`, the per-policy expenses that the insurer incurs once per contract,
    docs/core.md, "The contract and its slices", rule 2.
    """
    return 1.0 if is_stamm_slice() else 0.0                          # noqa: F821


def expense_acq_pp_once():
    """The acquisition expense at issue, from *param_tariff_type.csv*: 400,00 € **[std]**, once
    per contract, on the *Stammscheibe* only (:func:`stamm_factor`)."""
    return param("expense_acq_pp_once") * stamm_factor()             # noqa: F821


def expense_admin_pp_ann():
    """The maintenance expense per contract per year in the accumulation phase: 45,00 € **[std]**,
    borne by the *Stammscheibe* only (:func:`stamm_factor`)."""
    return param("expense_admin_pp_ann") * stamm_factor()            # noqa: F821


def expense_annuity_pp_ann():
    """The administration expense per contract per year in the payout phase: 30,00 € **[std]**,
    borne by the *Stammscheibe* only (:func:`stamm_factor`)."""
    return param("expense_annuity_pp_ann") * stamm_factor()          # noqa: F821


def expense_claim_pp_once():
    """The settlement expense per death, surrender or commutation event: 120,00 € **[std]**."""
    return param("expense_claim_pp_once")                            # noqa: F821


def expenses_pp(t):
    """The per-policy administration expense in **month** t, inflated: a twelfth of the year's.

    ``expense_admin_pp_ann()`` in the accumulation phase and ``expense_annuity_pp_ann()`` in the
    payout phase, **divided by twelve** and times ``(1 + expense_infl())^duration(t)``.

    Two decisions are stated by that formula.  The level is a twelfth of the annual amount
    rather than a monthly amount of its own, so a year of it on a closed cohort is exactly the
    annual-step model's charge; and the **inflation factor steps on the anniversary**, not
    monthly, because it compounds from inception in policy years and a twelfth-rooted inflation
    would be a different assumption wearing the same number.  The expense of a policy that
    leaves mid-year is now borne only for the months it was there, which is the refinement the
    finer grid buys here.
    """
    level = (expense_admin_pp_ann() if in_deferment(t)
             else expense_annuity_pp_ann())
    return level / 12.0 * inflation_factor(t)


def expenses_acq(t):
    """The acquisition expense: once, in the frame's first **month**, new business only.

    An in-force model point's acquisition cost was incurred before the valuation date.
    **These are expenses, not charges.**  The *Kostenbeiträge* the tariff deducts —
    ``charge_acq_pp``, ``charge_prem_pp``, ``charge_admin_pp``, ``charge_risk_pp`` — move
    money inside the contract and are not in :func:`expenses`: it is invariant to
    ``charge_admin_prem_inst`` and ``charge_admin_av_ann`` while ``av_pp(t+1)`` is not.
    Booking the charges as expenses inflates outgo by the whole charge load and is the
    commonest way to make a German model look conservative.

    Override reason: the acquisition expense falls once at the frame's start, new business
    only, products/klassische_rentenversicherung/technical-notes.md:857
    """
    if t == t_start() and is_new_business():                         # noqa: F821
        return expense_acq_pp_once() * pols_if(t)
    return 0.0


def expenses_maint(t):
    """Administration per policy per month on the exposed count.

    ``expenses_pp(t)`` on ``pols_if(t)`` while premiums accumulate and on
    :func:`pols_annuity_admin` once the annuity is in payment.

    Override reason: the administration falls on the in-force before *Rentenbeginn* and on
    the annuitants after it, products/klassische_rentenversicherung/technical-notes.md:856
    """
    return expenses_pp(t) * (pols_if(t) if in_deferment(t) else pols_annuity_admin(t))


def expenses_claim(t):
    """Settlement expense on every death, surrender and commutation, in the month it happens.

    Override reason: settlement is an amount per death, surrender or commutation,
    products/klassische_rentenversicherung/technical-notes.md:579
    """
    return expense_claim_pp_once() * (pols_death(t) + pols_lapse(t)
                                 + pols_commutation(t))


def annuity_outgo(t):
    """The annuity instalments of month t, :func:`annuity_payments`, subtracted in ``net_cf``.

    The annuity is not a kind of :func:`claims`: it is a recurring benefit with its own
    weighting rule.  With it the six components of the net cash flow are exactly the six
    that cross the contract boundary; the account movements beside them in
    :func:`result_cf` — ``prem_to_av``, ``int_credited``, ``bonus_credited`` — are internal
    and are reported, not summed.

    Override reason: the net cash flow subtracts the annuity payments after the claims,
    products/klassische_rentenversicherung/technical-notes.md:907
    """
    return annuity_payments(t)


# ----------------------------------------
# The published identities


def net_cf_outgo_columns():
    """The outgo columns :func:`check_net_cf_resid` subtracts, the annuity payments among them.

    The residual is ``net_cf`` as published in :func:`result_cf`, less the same frame's own
    ``premiums - claims_death - claims_lapse - claims_commutation - annuity_payments -
    expenses``.  It is rebuilt **from the frame** rather than from the cells, so it fails if a
    published column and the headline number ever stop being the same arithmetic — which is
    the failure the identity exists to catch.  There is no commission column.

    Override reason: the annuity payments are outgo beside the claim kinds and the product
    pays no commission, products/klassische_rentenversicherung/technical-notes.md:907
    """
    return ("claims_death", "claims_lapse", "claims_commutation", "annuity_payments",
            "expenses")


# ----------------------------------------
# The reserve and the Zinszusatzreserve


def res_by_account(t):
    """Whether the reserve of month t is the account: the deferment, the core's
    ``in_deferment(t)``.

    Override reason: in the deferment the *Deckungskapital* of the klassische RV is its
    account :func:`av_pp` (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    return in_deferment(t)                                           # noqa: F821


def res_account_pp(t):
    """The account per policy at the start of month t: :func:`av_pp` of the policy year
    month t lies in, the balance at its start, before the year's premium.

    Override reason: the account of the klassische RV is an annual construction, struck at
    the anniversary (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    return av_pp(duration(t))                                        # noqa: F821


def res_prem_pp(t):
    """The *Sparbeitrag* credited to the account per policy in the first month of a policy
    year of the deferment, :func:`prem_to_av_pp` less the charge taken from the account
    :func:`charge_from_av_pp`; 0.0 in every other month and in payment.

    Override reason: the guaranteed flows the account finances start from the year's net
    inflow to the account (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    if not in_deferment(t) or duration_mth(t) % 12 != 0:             # noqa: F821
        return 0.0
    k = duration(t)                                                  # noqa: F821
    return prem_to_av_pp(k) - charge_from_av_pp(k)


def res_guar_pp_mth(t):
    """The guaranteed annuity the reserve stands on: the core's
    ``res_capital_annuity_pp_mth(t)``, the guaranteed capital at *Rentenbeginn* at the
    guaranteed *Rentenfaktor*, the stated annuity on a point in payment.

    Override reason: the reserve values the annuity the account guarantees, not the one
    struck on the capital with its surplus and the current factor (docs/core.md, "The
    reserve and the Zinszusatzreserve", rule 2)
    """
    return res_capital_annuity_pp_mth(t)                             # noqa: F821


def res_payment_pp(t):
    """The guaranteed instalment in advance, the core's ``res_payout_payment_pp(t)``.

    Override reason: in payment the reserve stands on the guaranteed annuity (docs/core.md,
    "The reserve and the Zinszusatzreserve", rule 1)
    """
    return res_payout_payment_pp(t)                                  # noqa: F821


def res_survival_pp(t):
    """The guaranteed instalment in arrears, the core's ``res_payout_survival_pp(t)``.

    Override reason: an instalment in arrears is paid at the end of its month to those alive
    (docs/core.md, "The reserve and the Zinszusatzreserve", rule 1)
    """
    return res_payout_survival_pp(t)                                 # noqa: F821


def db_guar_pp(k):
    """The guaranteed death benefit of policy year k: :func:`db_pp` without the
    *Ansammlungsguthaben* that ``db_incl_surplus`` adds, where :func:`db_pp` adds it (not under
    the use ``erlebensbonus``)."""
    base = db_pp(k)
    if int(model_point()["db_incl_surplus"]) and surplus_use() != "erlebensbonus":
        base = base - av_sur_pp_at(k, "AFT_INT")
    return base


def res_death_pp(t):
    """The value at the end of month t of a death in it: in the deferment the guaranteed
    death benefit of the year :func:`db_guar_pp`, in payment the core's
    ``res_payout_death_pp(t)``, the rest of the guarantee, the survivor's annuity and the
    refund.

    Override reason: the death benefit the account finances and the states after a death in
    payment (docs/core.md, "The reserve and the Zinszusatzreserve", rules 1 and 2)
    """
    if in_deferment(t):                                              # noqa: F821
        return db_guar_pp(duration(t))                               # noqa: F821
    return res_payout_death_pp(t)                                    # noqa: F821


def res_mort_mth(t):
    """The first-order death probability of the reserve: in the deferment the annual
    tariff's ``res_mort_tariff_mth(t)``, the year's deaths at its end, as the account's
    *Risikobeitrag* stands on the year; in payment the core's ``res_annuitant_mort_mth(t)``;
    0.0 in the run-off of the guarantee.

    Override reason: the deferment is an annual tariff, the payout a monthly annuity on the
    annuity role (docs/core.md, "The reserve and the Zinszusatzreserve", rule 1)
    """
    if in_deferment(t):                                              # noqa: F821
        return res_mort_tariff_mth(t)                                # noqa: F821
    if claim_status_mth(t) != "annuity":                             # noqa: F821
        return 0.0
    return res_annuitant_mort_mth(t)                                 # noqa: F821


def res_lapse_mth(t):
    """The probability of a lapse in month t, the core's ``lapse_rate_mth(t)``, 0 in
    payment.

    Override reason: the comparison of the Zinszusatzreserve takes the lapse of the deferment
    (docs/core.md, "The reserve and the Zinszusatzreserve", rule 3)
    """
    return lapse_rate_mth(t)                                         # noqa: F821


def stornoabzug_rate():
    """The *Stornoabzug* as a share of the account, the rate of *charge_table.csv* at the
    point's cost group that :func:`surr_charge_pp` applies."""
    table = data.charge_table_dict_of(                               # noqa: F821
        table_generation(data.charge_table_generations()))           # noqa: F821
    return float(table["stornoabzug_rate"][model_point()["cost_group"]])


def cv_guar_pp(k):
    """The guaranteed *Rückkaufswert* of policy year k: the account at the end of the year
    less its *Stornoabzug*, not below the floor :func:`cv_floor_pp`; no
    *Ansammlungsguthaben*.  A year that opens in the *Abrufphase* (:func:`call_phase_year`)
    takes no *Stornoabzug*, the same as :func:`surr_charge_pp`."""
    av = av_pp_at(k, "AFT_INT")
    rate = 0.0 if call_phase_year(k) else stornoabzug_rate()
    return max(av - rate * av, cv_floor_pp(k))


def res_surr_pp(t):
    """The guaranteed *Rückkaufswert* paid per lapse in month t, :func:`cv_guar_pp` of its
    policy year; 0.0 in payment.

    Override reason: the surrender value without the surplus is the guaranteed value of a
    lapse (docs/core.md, "The reserve and the Zinszusatzreserve", rule 3)
    """
    if not in_deferment(t):                                          # noqa: F821
        return 0.0
    return cv_guar_pp(duration(t))                                   # noqa: F821


def res_capital_mth(t):
    """The probability of the *Kapitalwahl*: :func:`kapitalwahl_rate` in the last month of
    the deferment, ``12 n - 1``, 0.0 in every other month and on a point in payment.

    Override reason: the capital election of the klassische RV falls at the end of its
    deferment (docs/core.md, "The reserve and the Zinszusatzreserve", rule 3)
    """
    if is_payout_init() or t != 12 * aufschub_y() - 1:               # noqa: F821
        return 0.0
    return kapitalwahl_rate()


def res_capital_pp(t):
    """The capital paid per election at the end of month t: the guaranteed capital at
    *Rentenbeginn*, the core's ``res_guar_capital_pp(t + 1)``, where the election falls.

    Override reason: the capital the account guarantees at *Rentenbeginn* (docs/core.md, "The
    reserve and the Zinszusatzreserve", rule 3)
    """
    if res_capital_mth(t) == 0.0:
        return 0.0
    return res_guar_capital_pp(t + 1)                                # noqa: F821


def check_net_cf():
    """True when the published cash flow statement reconciles in every projected year.

    delib's first ruling: every model in this library publishes the identity that
    reconstructs its headline number from the statement's own parts, so that ``net_cf`` is not
    the one quantity nothing checks.  It also asserts ``liability_cf(t) == -net_cf(t)``
    exactly, which is the library-wide sign convention.

    Override reason: the check asserts the statement's identity and also
    liability_cf(t) = -net_cf(t), products/klassische_rentenversicherung/technical-notes.md:907
    """
    for t in result_cf().index:
        scale = max(1.0, abs(premiums(t)) + abs(claims(t))
                    + abs(annuity_payments(t)) + abs(expenses(t)))
        if abs(check_net_cf_resid(t)) > roll_fwd_tol() * scale:
            return False
        if abs(liability_cf(t) + net_cf(t)) > roll_fwd_tol() * scale:
            return False
    return True


def check_pols_roll_fwd_resid(t):
    """The in-force roll-forward residual in month t; zero everywhere.

    ``pols_if(t) - pols_if(t+1) - pols_death(t) - pols_lapse(t) - pols_commutation(t)``.  The
    recursion and the three exits are formed separately, so they agree by algebra when — and
    only when — every one of them is read at the same ``t``.  What it catches is a misindexed
    recursion: rolling forward with ``w(t-1)``, or dropping the commutation from the recursion
    while still paying the *Kapitalabfindung*, both leave a residual here.  The further exits
    of the core's ``pols_exit_other(t)`` are subtracted where ``exit_other_columns()`` names
    one, so an exit a rule adds closes here without a change.
    """
    left = pols_if(t) - pols_if(t + 1) - pols_death(t) - pols_lapse(t)
    if exit_other_columns():                                         # noqa: F821
        left = left - pols_exit_other(t)                             # noqa: F821
    return left - pols_commutation(t)


def check_pols_roll_fwd():
    """True when the in-force roll-forward closes and ``pols_if`` stays non-negative."""
    tol = roll_fwd_tol() * max(pols_if_init(), 1.0)
    for t in result_cf().index:
        if abs(check_pols_roll_fwd_resid(t)) > tol:
            return False
        if pols_if(t) < -tol:
            return False
    return True


def pols_exits_cum(t):
    """The deaths, surrenders and commutations from ``t_start()`` through t; 0 before.

    A running total: each month adds ``pols_death(t) + pols_lapse(t) +
    pols_commutation(t)`` to the month before, so a month costs one step rather than
    re-summing the frame.  It equals the direct sum over the exit cells up to floating-point noise (Python's ``sum`` is
    compensated, this total is not), far inside the tolerance of
    :func:`check_decrement_closure`.  A recursion over the exit cells only, never over
    :func:`pols_if`; the further exits of the core's ``pols_exit_other(t)`` count among them
    where ``exit_other_columns()`` names one.
    """
    if t < t_start():
        return 0
    exits = pols_death(t) + pols_lapse(t)
    if exit_other_columns():                                         # noqa: F821
        exits = exits + pols_exit_other(t)                           # noqa: F821
    return pols_exits_cum(t - 1) + (exits + pols_commutation(t))


def check_decrement_closure_resid(t):
    """The cumulative decrement-closure residual at the end of period t; zero.

    The deaths, surrenders and commutations up to and including ``t``, plus ``pols_if(t+1)``,
    less the original cohort.  Built by **direct summation over the exit cells**, the running
    total :func:`pols_exits_cum`, with no reference to the recursion that produced
    ``pols_if``, which is what makes it more than the telescope of
    :func:`check_pols_roll_fwd`: it catches a wrong starting cohort, an exit counted in two
    places, and a policy that commutes at the *Rentenbeginn* and reappears in the annuity —
    the arithmetic form of paying the capital twice.

    At the last row ``t = proj_len() - 1`` it closes on ``pols_if_init()`` exactly with
    ``pols_if(proj_len()) = 0``, because ``mort_rate`` is 1 in the policy year at attained age
    ``omega_age() - 1``.  A projection truncated before then would fail here rather than
    silently drop the annuity tail.
    """
    return pols_exits_cum(t) + pols_if(t + 1) - pols_if_init()


def check_decrement_closure():
    """True when exits and survivors account for the whole cohort at every projected t."""
    tol = roll_fwd_tol() * max(pols_if_init(), 1.0)
    return all(abs(check_decrement_closure_resid(t)) <= tol
               for t in result_cf().index)


def check_av_roll_fwd_resid(k):
    """The *Deckungskapital* roll-forward residual in policy **year** k; zero everywhere.

    ``av(k) + prem_to_av(k) - charge_from_av(k) + int_credited(k) + pup_uplift(k) -
    av_release(k) - av(k+1)``, at fund level.

    It ties the account to the cash flow statement: the *Sparbeitrag* that left the premium
    must arrive here, the charge the premium could not meet must leave here, and the balance
    the leavers took with them must equal what the death and surrender claims paid out.  It
    closes across the *Beitragsfreistellung* reset only because :func:`pup_uplift` is
    published, and across the *Rentenbeginn* only because the whole balance is released there.

    **It is an annual identity and it is stated annually**, one residual per policy year rather
    than one per month.  The *Deckungskapital* of this tariff is defined at anniversaries; a
    monthly residual for it would first have had to invent a monthly reserve, which is the
    error the two-clock split exists to make impossible.  Every term is weighted at the
    anniversary counts ``pols_if(12k)`` and ``pols_if(12(k+1))``, so the identity closes on the
    same numbers the annual-step model closed on.  The movements of the year,
    :func:`av_moved`, are added where ``account_move_columns()`` names one, so a movement a
    rule adds closes here without a change.
    """
    left = (av(k) + prem_to_av(k) - charge_from_av_pp(k) * pols_if(12 * k)
            + int_credited(k))
    if account_move_columns():                                       # noqa: F821
        left = left + av_moved(k, "av")
    return left + pup_uplift(k) - av_release(k) - av(k + 1)


def check_av_roll_fwd():
    """True when the *Deckungskapital* rolls forward exactly in every projected policy year."""
    for k in range(k_start(), proj_len_y()):
        scale = max(1.0, abs(av(k)), abs(av(k + 1)), abs(prem_pp(k)))
        if abs(check_av_roll_fwd_resid(k)) > roll_fwd_tol() * scale:
            return False
    return True


def check_av_sur_roll_fwd_resid(k):
    """The *Ansammlungsguthaben* roll-forward residual in policy **year** k; zero everywhere.

    ``av_sur(k) + bonus_credited(k) - av_sur_release(k) - av_sur(k+1)``.  Nothing else touches
    the side account: no premium is credited to it, no charge is taken from it, and it is
    untouched by a *Beitragsfreistellung*.  A model that credited the declared rate to the
    *Deckungskapital* as well as here would leave a residual at every k.  The movements of
    the year, :func:`av_moved`, are added where ``account_move_columns()`` names one.
    """
    left = av_sur(k) + bonus_credited(k)
    if account_move_columns():                                       # noqa: F821
        left = left + av_moved(k, "av_sur")
    return left - av_sur_release(k) - av_sur(k + 1)


def check_av_sur_roll_fwd():
    """True when the *Ansammlungsguthaben* rolls forward exactly in every projected year."""
    for k in range(k_start(), proj_len_y()):
        scale = max(1.0, abs(av_sur(k)), abs(av_sur(k + 1)), abs(av(k)))
        if abs(check_av_sur_roll_fwd_resid(k)) > roll_fwd_tol() * scale:
            return False
    return True


def check_prem_split_resid(k):
    """The premium-decomposition residual in policy **year** k; zero everywhere.

    Two identities in one number, the larger in absolute value being returned:
    ``prem_pp = prem_to_av_pp + charge_from_prem_pp`` — every euro of premium is either saved
    or spent on a charge — and ``charge_due_pp = charge_from_prem_pp + charge_from_av_pp`` —
    every euro of charge is met either from the premium or from the account.  Together they
    are what stops a charge from being taken twice or from vanishing.
    """
    a = prem_pp(k) - prem_to_av_pp(k) - charge_from_prem_pp(k)
    b = charge_due_pp(k) - charge_from_prem_pp(k) - charge_from_av_pp(k)
    return a if abs(a) >= abs(b) else b


def check_prem_split():
    """True when the premium and the charge both decompose exactly in every projected year."""
    for k in range(k_start(), proj_len_y()):
        scale = max(1.0, abs(prem_pp(k)), abs(charge_due_pp(k)))
        if abs(check_prem_split_resid(k)) > roll_fwd_tol() * scale:
            return False
    return True


def check_cv_floor_resid(k):
    """The surrender-value residual in policy year k: ``cv_pp - max(cv_tariff_pp, cv_floor_pp)``.

    Zero everywhere by construction; what the companion :func:`check_cv_floor` adds is the
    one-sided assertion that the value never falls below the § 169 Abs. 3 floor however large
    the *Stornoabzug* is set — which is the statutory content, since a deduction in respect of
    unamortised acquisition costs is void.  Annual, like the value it checks.
    """
    return cv_pp(k) - max(cv_tariff_pp(k), cv_floor_pp(k))


def check_cv_floor():
    """True when the surrender value is the floored tariff value in every projected year."""
    for k in range(k_start(), proj_len_y()):
        scale = max(1.0, abs(cv_pp(k)))
        if abs(check_cv_floor_resid(k)) > roll_fwd_tol() * scale:
            return False
        if cv_pp(k) < cv_floor_pp(k) - roll_fwd_tol() * scale:
            return False
    return True


def check_annuity_conv_resid(t):
    """The conversion residual: ``annuity_guar_mth_pp x rf_unit - capital_conv_pp x f``.

    A scalar identity — the conversion is struck once, at the *Rentenbeginn* — evaluated at
    every ``t`` so that it has the same shape as the other checks.  ``f`` is rebuilt here
    from ``rf_form`` and the two factors, ``rf_guar()`` and :func:`annuity_rate_curr`,
    rather than read from :func:`annuity_rate_appl`, so the check is independent of the
    cells it is checking. ``rf_guar()`` is the point's stated factor where ``rf_guar_pp`` is
    above 0, else the factor the core rebuilds from the bases of the contract, so a point
    without a stated factor is checked against the same guaranteed factor the annuity reads.
    """
    guar, curr = rf_guar(), annuity_rate_curr()                     # noqa: F821
    form = rf_form()                                                 # noqa: F821
    f = guar if form == "guar_only" else curr if form == "current_only" else max(guar, curr)
    return (annuity_guar_mth_pp() * param("rf_unit")                  # noqa: F821
            - capital_conv_pp() * f)


def check_annuity_conv():
    """True when the *Rentenbeginn* conversion obeys all three of its rules.

    The conversion arithmetic itself; that the applied *Rentenfaktor* is never below the
    guaranteed one, which is the whole content of ``max(garantierter, aktueller)``, where
    ``rf_form`` is not ``current_only``; and that
    the conversion capital is never below the minimum guaranteed contract value stated in the
    general contract data.  True on a point in payment at the valuation date, whose
    conversion lies before the frame.
    """
    if is_payout_init():                                             # noqa: F821
        return True
    scale = max(1.0, abs(capital_conv_pp()))
    tol = roll_fwd_tol() * scale * param("rf_unit")                  # noqa: F821
    if abs(check_annuity_conv_resid(result_cf().index[0])) > tol:
        return False
    if rf_form() != "current_only" and annuity_rate_appl() < rf_guar() - roll_fwd_tol():  # noqa: F821
        return False
    if capital_conv_pp() < guar_capital_pp() - roll_fwd_tol() * scale:  # noqa: F821
        return False
    return True


def pols_annuity_start():
    """The policies in payment at the start of the payout in the frame, living or in the
    run-off: ``pols_if_init()`` on a point in payment at the valuation date, else the
    in-force at the *Rentenbeginn* over the share annuitised, ``pols_if(12n) /
    annuitised_share()``, the policies converting; 0.0 where nothing is annuitised.  Read by
    :func:`check_annuity_guarantee_resid` alone."""
    if is_payout_init():                                             # noqa: F821
        return pols_if_init()                                        # noqa: F821
    share = annuitised_share()
    if share == 0.0:
        return 0.0
    return pols_if(12 * aufschub_y()) / share


def check_annuity_guarantee_resid(t):
    """The *Rentengarantiezeit* weighting residual in period t; zero everywhere.

    ``pols_annuity(t)`` less the count it is to be: 0 outside the payout, the policies in
    payment at its start, :func:`pols_annuity_start`, in a month whose guarantee runs on
    after a death (the core's ``guarantee_runs_on``), since inside the window nobody leaves
    the count the instalment is paid on, and the living annuitants ``pols_payout(t)`` after
    it.  Stated on the count at the start, not on the run-off the count adds, so a model that
    weighted the guaranteed months by survivors would fail here at every ``t`` inside the
    window where a death has occurred.
    """
    if not is_in_payout(t):                                          # noqa: F821
        return pols_annuity(t)
    if guarantee_runs_on(t):                                         # noqa: F821
        return pols_annuity(t) - pols_annuity_start()
    return pols_annuity(t) - pols_payout(t)


def check_annuity_guarantee():
    """True when the annuity is weighted by the annuitised count inside the guarantee period."""
    tol = roll_fwd_tol() * max(pols_if_init(), 1.0)
    return all(abs(check_annuity_guarantee_resid(t)) <= tol
               for t in result_cf().index)


# ----------------------------------------
# Output


def result_cf_columns():
    """The columns of :func:`result_cf`, ``(label, cell)`` pairs in their order.

    The frame is the table of **monthly** cash flows, indexed by the 0-based policy month t.

    The frame runs from the model point's first projected month — ``t = 0`` for new business,
    ``t = t_start()`` for an in-force point — to ``proj_len() - 1``, contiguously;
    ``proj_len()`` is the exclusive end, as in lifelib's ``range(proj_len())``.  852 rows on
    the anchor cell.

    ``pols_if`` is the start-of-month count and the weight on every cash flow of the same row;
    ``pols_annuity`` is the count the annuity instalment is paid on, which differs inside the
    *Rentengarantiezeit*.  The six columns that cross the contract boundary are ``premiums``,
    the three ``claims_*``, ``annuity_payments`` and ``expenses``, and those six are exactly
    what :func:`check_net_cf` reconciles.  ``liability_cf`` is ``net_cf`` outgo-positive.

    **The account movements are not here.**  ``av``, ``av_sur``, ``prem_to_av``,
    ``int_credited`` and ``bonus_credited`` move once a policy year, so they live in
    :func:`result_pols` with the rest of the annual state: a state table that moves once a year
    should not be printed twelve times over, and a cash flow statement whose columns do not all
    sum to its bottom line is one a reader has to know which columns to skip.
    :func:`result_cf_annual` sums this frame into policy years.

    Behind the statement stand the result columns of the schema build, ``res_tariff``, ``zzr``,
    ``claims_partial``, ``claims_rider``, ``loan_cf``, ``claims_annuity_bonus``,
    ``claims_guarantee``, ``claims_survivor``, ``bwr_alloc`` and ``annuity_guar``.  Four of
    them split ``annuity_payments``: ``annuity_guar``, the guaranteed annuity of the living
    annuitants, ``claims_annuity_bonus``, their *Überschussrente*, ``claims_guarantee``, the
    guarantee paid on after a death in payment, and ``claims_survivor``, the survivor's
    annuity, the payout of the core; the others are
    zero in every month, and none enters ``net_cf`` or a check beside ``annuity_payments``.

    Behind them stand ``transfer_in`` and ``transfer_out``, the core's cells of a change of
    provider: each is 0.0 in every month but where an entry of ``account_move_columns()`` or
    ``exit_other_columns()`` pays into it, and then ``column_payment(t, column)``, which the
    core's ``net_cf`` and ``check_net_cf_resid`` count (``docs/core.md``, "The account
    movements and the further exits").

    Override reason: the statement carries the annuity count, the *Kapitalabfindung* and the
    annuity payments, no commission, and liability_cf before net_cf,
    products/klassische_rentenversicherung/technical-notes.md:876-877
    """
    return (
        ("pols_if", pols_if),                                        # noqa: F821
        ("pols_annuity", pols_annuity),                              # noqa: F821
        ("premiums", premiums),                                      # noqa: F821
        ("claims_death", lambda t: claims(t, "DEATH")),              # noqa: F821
        ("claims_lapse", lambda t: claims(t, "LAPSE")),              # noqa: F821
        ("claims_commutation", lambda t: claims(t, "COMMUTATION")),  # noqa: F821
        ("annuity_payments", annuity_payments),                      # noqa: F821
        ("expenses", expenses),                                      # noqa: F821
        ("liability_cf", liability_cf),                              # noqa: F821
        ("net_cf", net_cf),                                          # noqa: F821
        ("res_tariff", res_tariff),                                  # noqa: F821
        ("zzr", zzr),                                                # noqa: F821
        ("claims_partial", claims_partial),                          # noqa: F821
        ("claims_rider", claims_rider),                              # noqa: F821
        ("loan_cf", loan_cf),                                        # noqa: F821
        ("claims_annuity_bonus", claims_annuity_bonus),              # noqa: F821
        ("claims_guarantee", claims_guarantee),                      # noqa: F821
        ("claims_survivor", claims_survivor),                        # noqa: F821
        ("bwr_alloc", bwr_alloc),                                    # noqa: F821
        ("annuity_guar", annuity_guar),                              # noqa: F821
        ("transfer_in", transfer_in),                                # noqa: F821
        ("transfer_out", transfer_out),                              # noqa: F821
    )


def result_cf_counts():
    """``pols_if`` and ``pols_annuity``, the counts taken at each year's start.

    :func:`result_cf_annual` is :func:`result_cf` summed into policy years, indexed by the
    1-based ``policy_year``: a **regrouping of the monthly frame and never a second
    projection**.  Every cash flow column is the sum of that policy year's twelve months, while
    ``pols_if`` and ``pols_annuity`` are the counts at the year's **start**, which is the only
    reading under which a count and a flow can share a row.  This is the view the technical
    notes' worked example is stated on.

    Override reason: the frame carries a second count, ``pols_annuity``, the count the annuity
    instalment is paid on, products/klassische_rentenversicherung/technical-notes.md:876
    """
    return ("pols_if", "pols_annuity")


def result_pols():
    """The **annual** state behind the monthly cash flows, indexed by the 1-based policy year.

    Everything on this product that moves once a year and on the anniversary: the two mortality
    bases side by side, the surrender rate, the premium and its decomposition, the three
    account balances per policy and at fund level, the year's credits, the surrender value with
    its two branches, the death benefit and the annuity instalment.  Nothing here is a monthly
    quantity, and nothing here changed when the grid did — the account movements are weighted
    at the anniversary counts, so this table is row for row the one the annual-step model
    published.

    ``mort_rate`` and ``lapse_rate`` are the **annual** rates the notes tabulate; the rates the
    recursion applies are ``mort_rate_mth`` and ``lapse_rate_mth``, which belong to the monthly
    frame and are not printed here.

    Override reason: the frame is the annual state at each anniversary, indexed by the 1-based
    policy year, products/klassische_rentenversicherung/model.md:42
    """
    ks = list(range(k_start(), proj_len_y()))
    return pd.DataFrame(                                             # noqa: F821
        {
            "pols_if": [pols_if(12 * k) for k in ks],
            "mort_rate_guar": [mort_rate_tariff(12 * k, "prem") for k in ks],
            "mort_rate": [mort_rate(12 * k) for k in ks],
            "lapse_rate": [lapse_rate(12 * k) for k in ks],
            "prem_pp": [prem_pp(k) for k in ks],
            "charge_due_pp": [charge_due_pp(k) for k in ks],
            "prem_to_av_pp": [prem_to_av_pp(k) for k in ks],
            "av_pp": [av_pp(k) for k in ks],
            "av_sur_pp": [av_sur_pp(k) for k in ks],
            "av_spread_pp": [av_spread_pp(k) for k in ks],
            "av": [av(k) for k in ks],
            "av_sur": [av_sur(k) for k in ks],
            "prem_to_av": [prem_to_av(k) for k in ks],
            "int_credited": [int_credited(k) for k in ks],
            "bonus_credited": [bonus_credited(k) for k in ks],
            "cv_tariff_pp": [cv_tariff_pp(k) for k in ks],
            "cv_floor_pp": [cv_floor_pp(k) for k in ks],
            "cv_pp": [cv_pp(k) for k in ks],
            "db_pp": [db_pp(k) for k in ks],
            "annuity_pp": [annuity_pp(12 * k) for k in ks],
        },
        index=pd.Index([k + 1 for k in ks], name="policy_year"),     # noqa: F821
    )


# ---------------------------------------------------------------------------
# References

data = ("Interface", ("..", "Data"), "auto")

tables = ("Interface", ("..", "CoreTables"), "auto")

point_id = 1

pd = ("Module", "pandas")
