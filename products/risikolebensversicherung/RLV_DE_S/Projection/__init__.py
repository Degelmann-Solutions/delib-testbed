# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The by-policy projection of the :mod:`~.RLV_DE_S` model.

The Space is parameterized by ``point_id``, so ``Projection[1]`` is an ItemSpace
projecting model point 1::

    >>> Projection[1].result_cf()          # the worked example's anchor cell
    >>> Projection.point_id = 8            # or switch the default

``t`` counts **policy months from issue** and is **0-based**, the clock
``basiclife.BasicTerm_S`` and the other nine delib models run on: ``t = 0`` is the first
policy month, month ``t`` runs from time ``t`` to time ``t + 1``, ``pols_if(t)`` is the
count at time ``t``, and ``proj_len() = 12 x policy_term`` is the **number** of projected
months — 300 on the anchor cell — and so the frame's **exclusive end**, the loop being
lifelib's ``for t in range(proj_len())``. A new-business model point opens at ``t = 0``;
an **in-force** model point opens at ``t = t_start() = 12 x duration_init``, so that
everything keyed to duration reads off one clock and needs no second one. There is nothing
after ``proj_len() - 1``: the survivors' cover simply expires, nothing is payable, and
``pols_if(proj_len())`` is exactly zero.

Everything *contractual* about this product is nevertheless on an **annual** cycle — the
level *Bruttobeitrag* struck once by first-order equivalence, the annual
*Überschussdeklaration* behind the *Beitragsverrechnung*, the *Versicherungssumme*
schedule, the *Nachversicherungsgarantie* increments, the § 161 three-year window, the
*Beitragszahlungsdauer*, the lapse table and the first-order *Deckungskapital* — and the
model keeps all of them there. So the policy year is derived and used as a lookup key
throughout: ``duration_mth(t) = t`` is the completed policy months at the start of month
``t``, ``duration(t) = duration_mth(t) // 12`` the completed policy years,
``policy_year(t) = duration(t) + 1`` the contractual 1-based label the three schedule CSVs
are keyed on, and the attained age is ``age(t) = issue_age + duration(t)``, stepping on
the anniversary and not monthly. The frame is indexed by ``t``; the policy year is derived
and never indexed by. Cover ends at attained age ``issue_age + policy_term``;
``term_end_age()`` is derived from the term, so the two cannot disagree, and the model
point's ``cover_end_age``, the end age a point may state, is read by no formula.

The two-speed structure that follows is the library's convention: :func:`mort_rate` and
:func:`lapse_rate` are the **annual** rates of the policy year containing month ``t`` —
the vectors the technical notes tabulate — and :func:`mort_rate_mth` and
:func:`lapse_rate_mth` are the monthly rates actually applied, derived at
``1 - (1 - r)^(1/12)`` so that twelve of them compound back to exactly the year's rate.
:func:`result_cf_annual` sums the monthly frame into policy years, which is the view the
notes' worked example is stated on.

.. rubric:: Input data

Inputs are **external files**: plain CSVs living in the model folder's parent directory,
``products/risikolebensversicherung/``, read at run time rather than stored inside the
model. The model folder therefore holds nothing but formulas — no ``_data/``, no IOSpec,
no embedded values — so a diff of the model shows logic changes only, and an input can be
edited or swapped without rewriting the model. This follows ``annuallife.TradLife_A``;
contrast ``basiclife.BasicTerm_S``, which keeps its inputs *inside* the model through
modelx's IOSpec machinery.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``RLV_DE_S`` folder without its parent's CSVs produces a model that reads and then fails
on first evaluation.

Each table has a filename Reference and a reader Cells, both on
:mod:`~.RLV_DE_S.Data`, reached here through the ``data`` Reference:

========================  =================================  ==========================
Reference                 Cells                              File
========================  =================================  ==========================
model_point_file          data.model_point_table()           model_point_table.csv
benefit_schedule_file     data.benefit_schedule()            benefit_schedule.csv
nvg_schedule_file         data.nvg_schedule()                nvg_schedule.csv
lapse_file                data.lapse_table()                 lapse_table.csv
prem_freq_file            data.prem_freq_table()             prem_freq_table.csv
param_file                data.param()                       param_tariff_type.csv
========================  =================================  ==========================

The death rates are no file of the product: :func:`mort_rate_at_age` reads them from the
model-wide table factory through the core's ``mort_rate_table_of``, at the keyed access of
the table the smoker status of a life selects (:func:`mort_table_access_smoker`,
:func:`mort_table_smoker`).

.. rubric:: Naming

Cells names follow lifelib's ``basiclife.BasicTerm_S`` wherever that model has an
analogue — ``pols_*`` for policy counts, plural nouns for cash flows, ``*_rate`` for
rates, ``*_pp`` for per-policy amounts, ``claims(t, kind)`` with an uppercase ``kind``
string, ``*_at(t, timing)`` for within-year reads. The technical notes use compact
actuarial symbols instead. The mapping is:

=========================  ==============================  ==========================
Notes symbol               Cells                           Meaning
=========================  ==============================  ==========================
(none)                     model_point()                   The selected model point row
n = policy_term            proj_len_y()                    Number of policy years
12 n                       proj_len()                      Number of projected months
t0 = 12 duration_init      t_start()                       First projected month index
(none)                     duration_mth(t)                 Completed policy months, = t
(none)                     duration(t)                     Completed policy years, t // 12
y = duration(t) + 1        policy_year(t)                  Contractual 1-based policy year
x(t)                       age(t)                          Attained age, first life
x2(t)                      age2(t)                         Attained age, second life
S0                         sum_level_mth(t)                Level of the sum of month t
S0 f(t)                    plan_sum_pp(t)                  Sum of the plan of month t
k                          prem_term()                     Beitragszahlungsdauer
f(t)                       benefit_factor(t)               Versicherungssumme schedule
u(t)                       sum_uplift(t)                   Cumulative NVG multiplier
B(t)                       benefit_pp(t)                   Versicherungssumme in year t
(none)                     benefit_paid_pp(t)              What a death claim pays
sigma(t)                   suicide_factor(t)               Para 161 benefit switch
q(x) tilde                 mort_rate_at_age(s, r, x)       First-order table rate
Q(t) tilde                 mort_rate_base(t)               Own-sex rate, first death
(unisex blend)             mort_rate_blend(t, purpose)     65/35 blend, first death
q2(t)                      mort_rate(t)                    Second-order annual rate
q2m(t)                     mort_rate_mth(t)                The same, applied in month t
q1(t)                      mort_rate_tariff(t, purpose)    First-order tariff rate
rf                         mort_load_tariff(t, purpose)    Loading of the tariff rate
(unisex blend)             mort_rate_tariff_base(t, p)     Base of the tariff rate
rf                         rating_factor()                 Risikozuschlag multiplier
(none)                     rating_age_shift()              Risikozuschlag age shift, years
(none)                     rating_age_first(table, x)      Age the first life's table is read at
(none)                     mort_table_smoker(r)            Death table of a smoker status
(none)                     mort_table_access_smoker(s, r)  Keyed access of that table
kappa                      mort_be_factor()                Best estimate / first order
w(t)                       lapse_rate(t)                   Annual lapse rate of the year
wm(t)                      lapse_rate_mth(t)               The same, applied in month t
(table)                    lapse_rate_base(t)              Table lapse rate
w_cum(t)                   lapse_cum(t)                    Cumulative lapse proportion
M_shock(t)                 shock_lapse_factor(t)           Premium-shock multiplier
(gate)                     lapse_factor(t)                 0 in the final year, else M
(none)                     sel_lapse_factor(t)             Loading on persisters
v^y                        disc_factor(y, purpose)         Rechnungszins discount
p1(y)                      pols_tariff(y, purpose)         Tariff survivorship, no lapse
ae                         tariff_annuity(purpose)         Premium annuity-due
A                          tariff_benefit_pv(purpose)      APV of death benefits
Gamma                      tariff_term_annuity()           Sum-exposure annuity
B(y)                       tariff_schedule(y)              Sum insured of year y
G                          prem_gross_level_pp()           Bruttobeitrag, before phi
Gn                         prem_net_level_pp()             Actuarial Nettopraemie
v_d                        beitragsverrechnung_rate()      Beitragsverrechnungssatz
phi                        prem_freq_load_mth(t)           Ratenzahlungszuschlag, year's start
G phi                      prem_pp(t)                      Bruttobeitrag, annual
v_d G phi                  prem_rebate_pp(t)               Beitragsverrechnung, annual
P(t)                       prem_paid_pp(t)                 Zahlbeitrag, annual
(none)                     instalments_mth(t)              Instalments a year, 1/2/4/12
(none)                     prem_cycle_mth(t)               Months between instalments
(none)                     prem_due(t)                     Is an instalment due in month t
(none)                     prem_charged_inst_pp(t)         Gross instalment collected
(none)                     prem_rebate_inst_pp(t)          Rebate netted off it
P_inst(t)                  prem_inst_pp(t)                 Zahlbeitrag instalment
(reserve)                  res_pp_at(y, timing)            First-order Deckungskapital
(gezillmert)               res_zill_pp_at(y, timing)       The same, less the Zillmer
l(t)                       pols_if(t)                      In force, start of period t
l(t)(1-q2m), l(t+1)        pols_if_at(t, timing)           BEF_DECR / AFT_DEATH / AFT_DECR
pols_death(t)              pols_death(t)                   Expected deaths in month t
pols_lapse(t)              pols_lapse(t)                   Expected lapses in month t
pols_maturity(t)           pols_maturity(t)                Expiring survivors, last month
premiums(t)                premiums(t)                     Zahlbeitrag income, billed
(none)                     benefit_death_pp(t)             benefit_paid_pp(t)
claims_death               claims(t, kind)                 Benefit outgo by kind
z k G                      acq_cost_pp()                   Acquisition cost at issue
c0 k G                     comm_init_pp()                  Initial Abschlussprovision
(1 + pi)^duration(t)       inflation_factor(t)             Expense inflation factor
maint(t)                   maint_pp(t)                     Admin plus collection cost
(acq_pp - comm_pp)         expenses_acq(t)                 Acquisition net of commission
maint(t) l(t)              expenses_maint(t)               Maintenance on the in-force
ec pols_death(t)           expenses_claim(t)               Claim expense per death
expenses(t)                expenses(t)                     Total expense, ex commission
comm_pp                    comm_init(t)                    comm_init_pp() at issue
(none)                     comm_renew(t)                   Bestandspflegeprovision
commissions(t)             commissions(t)                  Commission outgo
net_cf(t)                  net_cf(t)                       Net cash flow, income positive
liability_cf(t)            liability_cf(t)                 The same stream, outgo positive
(the notes' table)         result_cf_annual()              result_cf() summed by policy year
=========================  ==============================  ==========================

Four names needed care.

**The three "netto"s.** Three unrelated things are called *netto* in this product and
confusing them is the classic implementation error. :func:`prem_net_level_pp` is the
**actuarial** *Nettoprämie* ``Gn = A / ae``: the risk premium on the first-order basis
before expense loadings, a pricing quantity that never becomes a cash flow and is used
only by the reserve. :func:`prem_paid_pp` is the **consumer** *Zahlbeitrag*, what is
actually billed. The *Nettotarif* — a commission-free tariff sold through fee-based
advice — is a third, unrelated sense, modelled only as the ``net_tariff`` flag, which drops
the acquisition loading, the *Zillmerung* and every commission (:func:`acq_load_rate`). The bare word *Nettobeitrag* is
never a name here, and ``prem_net_pp`` is on the library's retired-names register.

The order between the first two is not fixed, and a test must not assert one: on the
anchor cell ``prem_net_level_pp() = 671.89 < prem_paid_pp(0)/phi = 675.70 < prem_pp(0)/phi
= 826.88``, while on model points 3, 6, 7, 10, 11 and 13 the billed premium sits **below**
the actuarial net premium.  ``Gn`` is struck on the first-order rate, and 90 % of that
rate's margin over the best estimate is handed straight back as *Beitragsverrechnung*,
against which the billed premium carries the expense loadings ``Gn`` does not.

**``q1`` prices and ``q2`` projects.** :func:`mort_rate_tariff` is the first-order tariff
rate — the unisex 65/35 blend of the first-order table of the life's smoker status for the
generations from 2013 on, the table of the life's own sex for the generations 1987 to 2012
(``mort_tariff_unisex``), loaded by the *Risikozuschlag* and by nothing else — and it enters
the premium and the reserve and **nothing else**.
:func:`mort_rate` is the second-order rate, ``mort_be_factor`` = 0.75 of the table on the
policy's own sex, and it drives every decrement and every claim. The ratio between them is
*not* ``1 / 0.75``: it is ``(unisex blend / own-sex rate) / 0.75``, which on the anchor's
ages is **about 1.16 for a male and 1.56 for a female**. That asymmetry is the unisex
cross-subsidy and it is a product fact, not a modelling artefact. Projecting on the
first-order rate is the pitfall; ``prem_charged_inst_pp`` must be invariant to
``mort_be_factor`` while ``claims_death`` is not.

**``B(t)`` is the contractual sum; what a claim pays is not always ``B(t)``.**
:func:`benefit_pp` is ``S0 f(t) u(t)``, and :func:`benefit_paid_pp` applies the § 161
switch **tranche by tranche**: the base cover and each *Nachversicherungsgarantie*
increment carry their own three-year window, so in a year when one tranche is inside its
window and another is not, :func:`suicide_factor` — defined as the ratio of the two — is a
weighted average strictly between ``1 - suicide_share`` and ``1``. The switch touches
death claims and nothing else; it never reaches a lapse or an expiry, both of which pay
nothing in any event.

**``expenses`` here excludes ``commissions``.** The notes' identity is ``net_cf =
premiums - claims - expenses - commissions`` and :func:`result_cf` publishes the four
parts, so subtracting both is right rather than double-counting. That is the opposite
convention from ``frlib.TD_FR_S``, where the notes fold commission into the expense total,
and it is stated here because the two libraries' columns look alike and do not mean the
same thing. :func:`check_net_cf` is the identity in code.

.. rubric:: Two premium streams, and why one is not enough

This is the German delta, and both are cells of the model rather than one buried in a parameter.
The **Bruttobeitrag** ``G`` is struck once, at issue, by first-order equivalence on tariff
survivorship — mortality only, no lapse — so it is acyclic with respect to everything
behavioural::

    G = ( A + gamma Gamma ) / ( (1 - beta) ae - z k )

With ``prem_form = single`` the paying term ``k`` is 1 and ``ae`` is 1, so the same
expression returns the *Einmalbeitrag*: the second premium form is this engine at a
boundary, not a second engine.

The **Zahlbeitrag** follows from the surplus mechanic rather than from an assumption. The
tariff's own mortality margin has actuarial value ``(1 - kappa) A`` at issue, and the
declared *Beitragsverrechnungssatz* returns ``surplus_share`` of it over the paying term::

    v_d = min( v_max, decl_scale surplus_share (1 - kappa) A / (G ae) )
        = decl_scale surplus_share (1 - kappa) [ 1 - beta - (gamma Gamma + z k G)/(G ae) ]

— the surplus share, times the margin fraction of the risk element, times the risk share
of the gross premium, with ``kappa`` the row ``mort_be_factor`` = 0.75, so that the margin
fraction is 0.25. On the anchor cell the bracket is 0.8126, so ``v_d = 0.18282785`` and
``Zahlbeitrag / Bruttobeitrag = 0.817172``, a ratio that follows **from the mechanic
rather than by assumption**. ``mort_be_factor`` moves ``v_d`` and the claims and leaves
``G`` where it is: the *Bruttobeitrag* stands on the first-order tables alone — the reason
the billed premium is derived.

``surplus_use = none`` is the § 153-excluded non-participating tariff: ``v_d`` is zero
and the billed premium *is* the guaranteed one, which is model point 12.

.. rubric:: Modules that are off in the base run

Two behavioural constructions are implemented and switched off, so the base run reproduces
the worked example while the machinery stays visible and testable:

- **Premium-shock lapse**, ``shock_lapse_lambda = 0``.
  ``M_shock(t) = 1 + lambda_s max(0, prem_paid_pp(t)/prem_paid_pp(t-1) - 1)``. The
  product's distinctive behavioural risk is that the insurer can raise the bill without
  changing a guaranteed term, simply by cutting the declaration — no § 163 procedure, no
  *Treuhänder*, no policyholder remedy. The module is inert in the base run because the
  billed premium is level there; it bites exactly when ``decl_scale`` is stressed, which
  is when it should. A stress that raises the *Zahlbeitrag* toward the *Bruttobeitrag* and
  leaves lapse unchanged is understating itself.
- **Selective lapse**, ``sel_lapse_lambda = 0``, with ``sel_lapse_ref = 0.25``.
  ``q2_eff = q2 (1 + lambda max(0, w_cum - w_ref))``. Healthy lives can re-underwrite into
  a cheaper contract and impaired lives cannot, so persisters' mortality drifts up. delib
  does not model it in the base run — one basis for stayers and leavers — which is a
  stated simplification rather than an oversight.

Both are driven off the premium and the lapse table alone, never off ``pols_if``, so the
projection stays acyclic: a pricing quantity struck by equivalence cannot depend on a
behavioural assumption that depends on the path that depends on the premium.

.. rubric:: No cash value, anywhere — and yet a reserve

§ 169 Abs. 1 VVG confines the surrender-value duty to a life insurance whose insured event
is certain to occur; a term assurance's is not, so there is no *Rückkaufswert*. § 165's
*Beitragsfreistellung* right and § 166's paid-up conversion on non-payment both collapse
into the same nil through the minimum-benefit test, the paid-up sum a term contract's
reserve buys failing it in most durations. So a lapse is a pure decrement: it moves
``pols_if`` and pays nothing, ``claims(t, "LAPSE")`` and ``claims(t, "MATURITY")`` are
zero columns published rather than dropped, and :func:`check_no_cash_value` asserts it on
every model point. The 30-day § 152 *Widerrufsfrist* sits inside the year-one lapse rate
**[std]**.

What is **not** true is that nothing accumulates. A level premium charged against a rising
death rate necessarily overcharges early and undercharges late, and the difference is a
*Deckungskapital* that builds, peaks near the middle of the term and runs off to exactly
zero at expiry — on the anchor cell it peaks at 4 557,39 €, 1,5 % of the sum insured, at
``t = 15``. :func:`res_pp_at` publishes it and :func:`check_res_roll_fwd` asserts the
Thiele recursion, ``res_pp_at(0) = 0`` by the equivalence and ``res_pp_at(n) = 0`` by
exhaustion. **It is a pricing diagnostic and not a balance-sheet provision**: it is net,
it is not *gezillmert*, it is not floored, it enters no cash flow, and nothing in this
library discounts a published cash flow. :func:`res_zill_pp_at` subtracts the unamortised
Zillmer balance and is ``-z k G`` at ``t = 0`` — negative from the first day and back to
zero at expiry, which is what *Zillmerung* on a contract with almost no reserve looks like.

.. rubric:: The last policy year has no lapse, and why

Lapses fall at the **end** of the month, after the death decrement, and the end of the
last month ``t = proj_len() - 1`` is the moment cover expires. A lapse and an expiry are
then the same event paying the same nothing, so :func:`lapse_rate` returns 0 through the
**whole of the final policy year** — ``duration(t) >= proj_len_y() - 1``, months 288 to
299 on the anchor cell — and the surviving cohort leaves through :func:`pols_maturity`
instead. The zero covers the year rather than merely its last month because that is what
the annual-step model this replaced said of it, and it is what keeps the expiring cohort
at the figure the notes publish. The table's own row for policy year ``n`` still reads
3 %: the zero is a property of the last policy year, not of the assumption, and putting
it in the formula is what keeps the two readable apart.

No cash flow moves either way — the split only decides how the closure identity divides
between the three exits — but the identity itself is load-bearing, and
:func:`check_pols_roll_fwd` asserts that they account for the whole cohort:
``0.02919630`` deaths, ``0.53663698`` lapses and ``0.43416672`` expiries on the anchor
cell, summing to ``pols_if_init() = 1`` exactly. The expiring cohort is the annual-step
model's own figure to the last digit, because it is a survivorship the two grids share;
the **split between deaths and lapses** moved by 0.00039, which is the one thing
interleaving the two decrements monthly genuinely changes — on an annual grid a year's
lapses are taken from a block that has already borne the whole year's mortality, and on a
monthly one each decrement erodes the exposure the other works on.

.. rubric:: Sign convention

:func:`net_cf` is **income positive** — billed premiums in, claims, expenses and
commission out — which is the notes' own orientation and the library-wide sign.
:func:`liability_cf` publishes the same stream outgo-positive,
``liability_cf(t) = -net_cf(t)`` exactly, so a best-estimate liability is
``sum v(t) liability_cf(t)`` over whatever discount curve the valuation layer supplies.
Both are columns of :func:`result_cf`, so the identity is verifiable in the frame rather
than only in prose.

The shape to expect on the anchor, read on :func:`result_cf_annual`, is a year-one strain
of -123,82 €, the year's claims and maintenance taking more than the first year's billed
premium leaves after the acquisition cost and the initial commission; thin positive years while the level premium runs ahead of the
natural risk premium; and a crossover in **policy year 14** after which the rising death
rate takes the year negative. Within policy year 1 the monthly frame shows the shape the
annual grid could not: +675,70 € of premium against 544,58 € of acquisition cost and
commission in month 0, a net +116,13 €, then eleven months of about -22 € each as claims
and maintenance accrue against no further premium. The **total** is -245,72 € on model
point 1 and strongly positive on model point 2, and the difference is the unisex
cross-subsidy: the tariff prices a 65/35 blend, the declaration returns 90 % of the margin
measured against that blend, and a male life then claims about 14 % more than the tariff's
own best estimate while paying the same premium as a female one. That is the product
working as the law requires it to, not a defect.

.. rubric:: What the monthly grid changes, and what it does not

The grid is monthly; the **product is not**. Every contractual mechanic stays exactly
where the contract puts it, and each of the following is a decision taken deliberately
rather than inherited from the frame:

- the whole first-order equivalence — the *Bruttobeitrag* ``G``, the *Nettoprämie* ``Gn``,
  the *Beitragsverrechnungssatz* ``v_d`` and the *Deckungskapital* — stays an **annual**
  construction on policy-year arguments (:func:`disc_factor`, :func:`pols_tariff`,
  :func:`res_pp_at`), so every one of them is **bit-identical** to the annual-step model's;
- the *Versicherungssumme* schedule and the *Nachversicherungsgarantie* steps on the
  **anniversary** (:func:`benefit_factor`, :func:`sum_uplift`), so a declining sum insured
  does not decline monthly;
- the § 161 three-year window runs tranche by tranche, each on a clock of its own in
  months (:func:`benefit_paid_pp`), and on the shipped points every boundary it has falls
  on an anniversary;
- the *Beitragszahlungsdauer* ends on an anniversary (:func:`prem_pp`) and the
  *Bestandspflegeprovision* starts on one (:func:`commissions`);
- expenses inflate **by policy year**, stepping on the anniversary
  (:func:`inflation_factor`), which is ``Sofort_DE_S``'s form rather than ``FRV_DE_S``'s
  continuous one;
- the zero lapse rate of the final projected year covers that whole **year**
  (:func:`lapse_rate`), because the annual model stated it of a year;
- the premium-shock module compares **consecutive renewals** twelve months apart
  (:func:`shock_lapse_factor`) and the selective-lapse loading reads a cumulative lapse
  built from the monthly rates (:func:`lapse_cum`), so both stay experience statements
  about a year rather than about a month.

What the finer grid does resolve is everything that is **not** a contract term. The
*Zahlweise* is now real: a modal *Zahlbeitrag* is collected in instalments on its own
cycle (:func:`prem_inst_pp`) instead of whole at the anniversary, so the four
fractionated model points collect 0,94 %-1,65 % less over the run — model point 4's
`monthly` premium income falls from 4 103,62 € to 4 038,47 € — which is the
premium-cessation rule biting where an annual grid could not express it, and the
*Ratenzahlungszuschlag* at last charging for a service the model renders. Claims fall in
the month of claim rather than at the year end, so the anchor's death claims fall from
8 860,00 € to 8 742,22 €. Maintenance accrues a twelfth a month on the in-force of that
month rather than of the anniversary, so expense falls from 2 314,24 € to 2 285,57 €. And
§ 168 VVG's *Versicherungsperiode*, which follows the *Zahlweise* and which the annual
grid could only book at anniversaries and call an approximation, is simply expressed.

That is also what makes the two grids reconcile. Because the monthly death rate and the
monthly lapse rate each compound back to their policy year's annual rate, the recursion
collapses over any twelve months of one policy year to
``l(t+12) = l(t)(1 - q2(t))(1 - w(t))`` — the annual-step recursion, term for term — so
``pols_if(12k)`` here equals the annual model's ``pols_if(k)`` to 4e-15 across all
fourteen model points, and every annual contractual quantity is unmoved.
:func:`result_cf_annual` sums the frame into policy years so the two can be laid side by
side.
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

def prem_form():
    """The premium form: ``regular`` or ``single``.

    ``regular`` is a level *Bruttobeitrag* over ``prem_term`` years and is the German
    market form.  ``single`` is a **[std]** construction — no German standalone
    *Risikolebensversicherung* in the research corpus is written on a single premium — and
    is carried because it is the degenerate case ``k = 1`` of the same equivalence, so it
    exercises the premium engine at a boundary rather than adding a second engine.  The
    cells is a stated consistency gate: ``single`` requires ``prem_term = 1``.

    Override reason: a single premium is the paying term ``k = 1`` of the same equivalence,
    so it requires ``prem_term = 1``, products/risikolebensversicherung/technical-notes.md:166
    """
    v = model_point()["prem_form"]
    if v not in ("regular", "single"):
        raise ValueError("invalid prem_form")
    if v == "single" and prem_term() != 1:
        raise ValueError("single requires prem_term = 1")
    return v


def benefit_schedule_id():
    """The key into *benefit_schedule.csv* naming this policy's *Versicherungssumme* shape."""
    return model_point()["benefit_schedule_id"]


def nvg_schedule_id():
    """The key into *nvg_schedule.csv* naming this policy's *Nachversicherungsgarantie*."""
    return model_point()["nvg_schedule_id"]


def surplus_use():
    """``beitragsverrechnung``, ``none`` or ``todesfallbonus``.

    ``beitragsverrechnung`` is the market form and the base design: the declared surplus
    is netted against the *Bruttobeitrag* before billing.  ``none`` is the § 153-excluded
    non-participating tariff — lawful, since participation may be excluded by express
    agreement, and not the market form; none was located.  It sets
    :func:`beitragsverrechnung_rate` to zero, so the billed premium *is* the guaranteed
    one, which is model point 12 and the cleanest available control on the whole surplus
    mechanic.  ``todesfallbonus`` is the third use: the surplus is not netted against the
    premium, so the customer pays the full *Bruttobeitrag* (the rate is zero as for
    ``none``), and a death pays the sum insured raised by the declared share
    ``risk_bonus_pct`` (:func:`death_bonus_share`).  The bonus is not guaranteed and is in
    no reserve.

    Override reason: the product computes two uses of the class's list and refuses
    another, products/risikolebensversicherung/technical-notes.md:170
    """
    v = model_point()["surplus_use"]
    if v not in ("beitragsverrechnung", "none", "todesfallbonus"):
        raise ValueError("invalid surplus_use")
    return v


def lives():
    """1 for a single life, 2 for *verbundene Leben* paying on the **first** death.

    One chassis parameterised by the number of lives, not two products.  Both lives are
    underwritten and both give the § 150 VVG *schriftliche Einwilligung*; one payment is
    ever made and the contract then ends.

    Override reason: the product computes a single life or two lives on the first death and
    refuses another number, products/risikolebensversicherung/model.md:264
    """
    n = int(model_point()["lives"])
    if n not in (1, 2):
        raise ValueError("lives must be 1 or 2")
    return n


def smoker2():
    """The second life's smoker status, R or N; ``-`` where ``lives = 1``."""
    v = model_point()["smoker2"]
    if v not in smoker_codes() + ("-",):
        raise ValueError("invalid smoker2")
    if lives() == 2 and v == "-":
        raise ValueError("lives = 2 requires a smoker2 of N or R")
    return v


def mort_table_smoker(smoker_code):
    """The death table of a life by its smoker status, a table of the table factory.

    The smoker status of a life selects its table, it is no factor on one: ``N`` reads the
    table the row ``mort_nr_table`` of *param_tariff_type.csv* names, the proxy of
    DAV 2008 T NR, and ``R`` the table of ``mort_r_table``, the proxy of DAV 2008 T R, at
    2.2 times the non-smoker rate at every age below the cap.  The two lives of a
    *verbundene Leben* contract each read the table of their own status.  Where the keyed
    access of the point's generation gives a table (the generations ``1987`` to ``2007``,
    *param_table_keys.csv*), :func:`mort_table_access_smoker` reads that table for both
    statuses instead.  Any other code raises ``ValueError``; :func:`smoker` and
    :func:`smoker2` admit none.
    """
    if smoker_code == "N":
        return param("mort_nr_table")                                # noqa: F821
    if smoker_code == "R":
        return param("mort_r_table")                                 # noqa: F821
    raise ValueError(f"smoker status {smoker_code!r} is neither 'N' nor 'R'")


def issue_date():
    """The issue date, for reporting only; the model runs on integer durations."""
    return model_point()["issue_date"]


def term_end_age():
    """The attained age at which cover ends, ``issue_age + policy_term``.

    **Derived from the term**, so the term and the end age cannot disagree.  The last
    covered policy year is the one at attained age ``term_end_age() - 1``.  The cell does not
    carry the name of the model point's column ``cover_end_age``, which no formula reads:
    the frame, the premium and the benefits all run on the term.
    """
    return issue_age() + policy_term()


# ==========================================================================
# Mortality: the shipped table, and the two orders built from it


def mort_table_access_smoker(sex_code, smoker_code):
    """The access of the death table of a life of ``sex_code`` and ``smoker_code``:
    ``(table, age_shift, factor)``.

    The keyed access of the role of the smoker status, ``table_access_of("mort_nr_table",
    sex_code, smoker_code)`` for ``N`` and ``table_access_of("mort_r_table", sex_code,
    smoker_code)`` for ``R``, the row of the product's ``param_table_keys.csv`` for the
    point's generation, the sex and the status; where no row holds, the table of the role,
    :func:`mort_table_smoker`, at age shift 0 and factor 1, as on every shipped point
    (``docs/core.md``, "The keyed table access", rule 3).  Any other code raises in
    :func:`mort_table_smoker`.
    """
    access = ()
    if smoker_code == "N":
        access = table_access_of("mort_nr_table", sex_code, smoker_code)  # noqa: F821
    if smoker_code == "R":
        access = table_access_of("mort_r_table", sex_code, smoker_code)   # noqa: F821
    if not access:
        return (mort_table_smoker(smoker_code), 0, 1.0)
    return access


def rating_age_first(table, x, shifted=True):
    """The attained age at which the table of the first life is read: ``x`` plus the age
    shift of the substandard risk, :func:`rating_age_shift`, held within the ages of
    ``table``.

    The *Risikozuschlag* as an age shift (docs/core.md, "The tariff features", rule 1): a
    substandard first life reads her table at the older age ``x + rating_age_shift()``.
    Above the table's last age, ``tables.end_age(table) - 1``, the rate of that last age is
    read, which is 1; below its first age, ``tables.first_age(table)``, the rate of the first
    age.  The contract's own age, ``age(t)``, is not moved: entry, term and end age stay, and
    only the table is read at the shifted age.  On the neutral point (``rating_age_shift`` =
    0) the age is returned unchanged, so nothing is clamped and no error is raised.  The
    second life is not shifted.  The age shift of a keyed access, where a row of
    ``param_table_keys.csv`` gives one, is added after this by the core as before.

    ``shifted`` is False where the rating has ended for the month or the purpose at hand
    (:func:`rating_on`): the table is then read at ``x``, unshifted.
    """
    shift = rating_age_shift()                                       # noqa: F821
    if shift == 0 or not shifted:
        return x
    return min(max(x + shift, tables.first_age(table)),              # noqa: F821
               tables.end_age(table) - 1)                            # noqa: F821


def rating_end_m():
    """The last policy month of the first life's temporary *Risikozuschlag*, ``rating_end_m``;
    0 for a rating that never ends.

    The model point's ``rating_end_m`` column, an end and not an event: the rating holds up to
    and including that policy month and ends from the month after it, see
    :func:`rating_in_force`.  0 on the neutral point, where the rating is never ended and no
    rule applies.
    """
    return int(model_point()["rating_end_m"])                        # noqa: F821


def rating_in_force(t):
    """Whether the first life's *Risikozuschlag* holds in month ``t`` of the frame.

    Where ``rating_end_m`` is 0 it holds in every month.  Otherwise it holds up to the frame
    month of the end's last policy month, ``event_t(rating_end_m())``, and not after it:
    the ends are counted in policy months from 1, so the last rated month is the frame month
    ``rating_end_m() - 1``, and the months from the next one on are unrated.  An end at or
    before the valuation date, ``duration_m_init``, leaves every month from the valuation
    date on unrated.  The factor of the second life follows this function too, the additive
    term and the age shift are the first life's alone; see :func:`rating_on`.
    """
    end = rating_end_m()
    if end == 0:
        return True
    return t <= event_t(end)                                         # noqa: F821


def rating_on(t, purpose):
    """Whether the first life's *Risikozuschlag*, factor, additive extra mortality and age
    shift, enters the first-order mortality of ``purpose`` in month ``t``.

    The first-order reserve, ``res``, reads the rate without the rating from the month after
    ``rating_end_m``; the premium, ``prem``, and the declared-surplus basis, ``bonus``, keep
    the rating over the whole term, so the *Bruttobeitrag* and the declaration struck at issue
    stay as they are.  Any other purpose is rated throughout.  The second-order projection
    reads :func:`rating_in_force` directly, see :func:`mort_rate`.
    """
    if purpose == "res":
        return rating_in_force(t)
    return True


def mort_rate_at_age(sex_code, smoker_code, x, shifted=True):
    """q(x) tilde: the first-order table rate for one life at one attained age.

    The core's ``mort_rate_table_of`` at the access of the life's smoker status,
    :func:`mort_table_access_smoker`, for ``sex_code`` at the attained age ``x``: the
    factory's rate of the role's table at ``x`` plus the access's age shift, times its
    factor, capped at 1, a rate of 1 passing through; at age shift 0 and factor 1, on every
    shipped point, the table's rate itself.  No rating and no combination across lives.
    The age is first moved by the *Risikozuschlag*'s age shift, :func:`rating_age_first`
    (not where ``shifted`` is False); on the neutral point it is ``x`` itself.
    The best estimate of both lives is built from this one cell, and the first order from
    it where the set of the purpose chooses no table of the role
    (:func:`mort_rate_smoker_basis`).  The tables are **[std]** proxies of DAV 2008 T NR and
    DAV 2008 T R, period tables without selection over the ages 0 to 120; the age is not
    clamped by the factory, and an age outside them raises in the factory.

    Override reason: the table depends on the life, the smoker status of each of up to two
    lives selecting one of two tables, so the rate takes the sex and the status of a life
    where the core reads one table on the model point's sex, docs/core.md, section "The
    table factory"
    """
    table, age_shift, factor = mort_table_access_smoker(sex_code, smoker_code)
    return mort_rate_table_of(table, sex_code, rating_age_first(table, x, shifted),  # noqa: F821
                              age_shift, factor)                     # noqa: F821


def mort_table_access_smoker_basis(sex_code, smoker_code, purpose):
    """The access of the death table of a life of ``sex_code`` and ``smoker_code`` in the set
    of calculation bases of ``purpose``: ``(table, age_shift, factor)``.

    Where the set of the purpose chooses a table of the life's role (a row
    ``<purpose>,mort_nr_table,<table>`` or ``<purpose>,mort_r_table,<table>`` of the
    product's ``param_basis.csv``), that table, ``param_basis(purpose, "<item>")``, at age
    shift 0 and factor 1; else the life's keyed access, :func:`mort_table_access_smoker`.
    The loader refuses keyed rows of a choice a set holds.  No product ships a set, so it is
    the keyed access on every shipped point.
    """
    if smoker_code == "N" and "mort_nr_table" in basis_set(purpose):  # noqa: F821
        return (param_basis(purpose, "mort_nr_table"), 0, 1.0)       # noqa: F821
    if smoker_code == "R" and "mort_r_table" in basis_set(purpose):  # noqa: F821
        return (param_basis(purpose, "mort_r_table"), 0, 1.0)        # noqa: F821
    return mort_table_access_smoker(sex_code, smoker_code)


def mort_rate_smoker_basis(sex_code, smoker_code, x, purpose, shifted=True):
    """The first-order table rate of the first life, of ``sex_code`` and ``smoker_code``, at
    attained age ``x`` in the set of calculation bases of ``purpose``.

    The core's ``mort_rate_table_of`` at :func:`mort_table_access_smoker_basis`: the table
    the set of the purpose chooses for the life's role at age shift 0 and factor 1, else the
    rate of the life's keyed access, :func:`mort_rate_at_age` on every shipped point.  The
    age is first moved by the *Risikozuschlag*'s age shift, :func:`rating_age_first`, so the
    first-order tariff rate and the reserve read the shifted table as the projection does;
    ``shifted`` False reads it unshifted, see :func:`rating_on`.
    """
    table, age_shift, factor = mort_table_access_smoker_basis(sex_code, smoker_code, purpose)
    return mort_rate_table_of(table, sex_code, rating_age_first(table, x, shifted),  # noqa: F821
                              age_shift, factor)                     # noqa: F821


def mort_table_access2(sex_code):
    """The access of the death table of the second life of ``sex_code``:
    ``(table, age_shift, factor)``.

    :func:`mort_table_access_smoker` at the second life's smoker status, :func:`smoker2`:
    the keyed access of the role of that status, else the role's table at age shift 0 and
    factor 1.  The core's ``mort_rate_table2`` and ``mort_rate_at_age2`` read the second
    life's table rate there, on its own sex ``sex2()`` and at ``birth_year2()`` where the
    table is generational.

    Override reason: the product has no main mortality role ``mort_table``; the smoker
    status of the second life selects its table, docs/core.md, section "The second life"
    """
    return mort_table_access_smoker(sex_code, smoker2())


def mort_rate_smoker_basis2(sex_code, x, purpose):
    """The first-order table rate of the second life of ``sex_code`` at attained age ``x`` in
    the set of calculation bases of ``purpose``.

    The core's ``mort_rate_table_of2`` at :func:`mort_table_access_smoker_basis` of the
    second life's smoker status, :func:`smoker2`: the table the set of the purpose chooses
    for the role at age shift 0 and factor 1, else the life's keyed access.
    """
    table, age_shift, factor = mort_table_access_smoker_basis(sex_code, smoker2(), purpose)
    return mort_rate_table_of2(table, sex_code, x, age_shift, factor)  # noqa: F821


def mort_tariff_unisex():
    """Whether the first-order rate reads the unisex blend of the two sexes (1) or the table
    of the insured's own sex (0), from *param_tariff_type.csv*, by generation from
    *param_keyed.csv*.

    1 for the generations from 2013 on, ``2013``, ``2015``, ``2017``, ``2022`` and ``2025``:
    the blend at ``unisex_mix_male``, 65 % men and 35 % women (60 % men plus five points of
    safety margin).  0 for the
    generations 1987, 1994, 2000, 2004, 2007, 2009 and 2012, concluded before the unisex
    switch, whose first-order rate, the tariff rate of the premium, the reserve and the
    risk surplus, is the table of the life's own sex; for a second life its own sex
    ``sex2()``.  The best estimate reads the own sex in both cases.

    Override reason: the tariff generations 1987 to 2012 were concluded before the unisex
    switch and read the rate of their own sex, a choice of the product per generation,
    decision of the owner, 2026-11-30 (docs/core.md, "The keyed table access", rule 4)
    """
    return int(param("mort_tariff_unisex"))                          # noqa: F821


def mort_rate_tariff_smoker2(x, purpose):
    """The first-order rate of the second life at attained age ``x`` for ``purpose``: the
    unisex blend of :func:`mort_rate_smoker_basis2` for both sexes where the tariff's
    ``mort_tariff_unisex()`` is 1, and the rate of the second life's own sex, ``sex2()``,
    where it is 0."""
    if not mort_tariff_unisex():                                     # noqa: F821
        return mort_rate_smoker_basis2(sex2(), x, purpose)           # noqa: F821
    return unisex_blend(mort_rate_smoker_basis2("M", x, purpose),    # noqa: F821
                        mort_rate_smoker_basis2("F", x, purpose))


def mort_rate_tariff_smoker(smoker_code, x, purpose, shifted=True):
    """The first-order rate of the first life, of ``smoker_code``, at attained age ``x`` for
    ``purpose``: the unisex blend or the rate of the own sex.

    ``unisex_blend`` of :func:`mort_rate_smoker_basis` for both sexes where the tariff's
    ``mort_tariff_unisex()`` is 1, the generations from 2013 on, and the rate of the insured's
    own sex, ``sex()``, where it is 0, the generations 1987 to 2012 (``docs/core.md``, "The
    keyed table access", rule 4).
    """
    if not mort_tariff_unisex():                                     # noqa: F821
        return mort_rate_smoker_basis(sex(), smoker_code, x, purpose, shifted)  # noqa: F821
    return unisex_blend(mort_rate_smoker_basis("M", smoker_code, x, purpose, shifted),  # noqa: F821
                        mort_rate_smoker_basis("F", smoker_code, x, purpose, shifted))  # noqa: F821


def mort_be_factor():
    """The step from the first-order death tables to the best estimate, 0.75.

    The row ``mort_be_factor`` of *param_tariff_type.csv*.  It stands on the table rate of
    the own sex in :func:`mort_rate`, and its complement ``1 - mort_be_factor`` is the
    margin of the first-order tables over the best estimate, the share of the death
    benefits' tariff value :func:`beitragsverrechnung_rate` strikes the declaration on.

    Override reason: the best estimate is 0.75 of the first-order death tables, a tariff
    parameter in *param_tariff_type.csv*, products/risikolebensversicherung/model.md:481
    """
    return param("mort_be_factor")                                   # noqa: F821


def mort_rate_base(t):
    """Q(t) tilde: the table rate on the policy's **own** sex, before loading or rating.

    The first life reads :func:`mort_rate_at_age` on its sex and its smoker status of the
    month, the core's ``smoker_mth(t)`` (the status of an agreed change from its month on,
    :func:`smoker_changes`), the second
    the core's ``mort_rate_at_age2``, the table of its own smoker status ``smoker2()`` on its
    own sex ``sex2()`` at its keyed access (:func:`mort_table_access2`).  For ``lives = 2``
    the two lives are combined **at table level, before any loading**, on an independence
    assumption **[std]**::

        Q = q_A + q_B - q_A q_B

    which is the first-death rate of two independent lives.  Combining *after* loading
    inflates the cross term and is a listed pitfall.  The independence assumption
    understates the true first-death rate for a couple sharing a household, a vehicle and
    a lifestyle, and no German figure bounds the understatement.  Where the table rate of
    either life is 1 the combined rate is 1, set and not computed, so that the certainty
    reaches :func:`mort_rate` exactly.

    Override reason: the table rate is read on sex and smoker status, and for two lives
    combined to the first-death rate before loading,
    products/risikolebensversicherung/model.md:497
    """
    q_a = mort_rate_at_age(sex(), smoker_mth(t), age(t),             # noqa: F821
                           rating_in_force(t))
    if lives() == 1:
        return q_a
    q_b = mort_rate_at_age2(age2(t))                                 # noqa: F821
    if q_a >= 1.0 or q_b >= 1.0:
        return 1.0
    return q_a + q_b - q_a * q_b


def mort_rate_blend(t, purpose):
    """The first-order rate of the tariff's life for ``purpose``, first death.

    :func:`mort_rate_tariff_smoker` of the first life and :func:`mort_rate_tariff_smoker2`
    of the second, each at the table of its own smoker status: the
    core's ``unisex_blend``, which weights the male table by ``unisex_mix_male()`` and the
    female one by its complement, where the tariff's ``mort_tariff_unisex()`` is 1, each
    sex at the life's keyed access or the table the set of the purpose chooses for its
    role; and for ``lives = 2`` the two lives are combined by the same first-death rule as
    :func:`mort_rate_base`, again **before** any loading.  This is what a German tariff is
    priced on, because sex may not enter the premium while the underlying tables remain
    sex-distinct.  The mixing ratio is proprietary at every carrier and the 65/35 here, 60 % men
    plus five points of safety margin, is **[std]**.
    """
    q_a = mort_rate_tariff_smoker(smoker(), age(t), purpose,         # noqa: F821
                                  rating_on(t, purpose))
    if lives() == 1:
        return q_a
    q_b = mort_rate_tariff_smoker2(age2(t), purpose)
    if q_a >= 1.0 or q_b >= 1.0:
        return 1.0
    return q_a + q_b - q_a * q_b


def sel_lapse_factor(t):
    """The selective-lapse loading on persisters' mortality; 1.0 in the base run.

    ``1 + sel_lapse_lambda max(0, lapse_cum(t) - sel_lapse_ref)``.  Healthy lives can
    re-underwrite into a cheaper contract and impaired lives cannot, so the lapsing
    population is healthier than the remaining one and a term book's mortality drifts up
    relative to a table calibrated on the whole cohort.  **delib does not model selective
    lapse in the base run** — ``sel_lapse_lambda = 0``, one basis for stayers and leavers —
    which is a stated simplification rather than a pitfall.  It is driven off
    :func:`lapse_cum`, which is built from the lapse rates alone and never from
    :func:`pols_if`, so switching it on does not make the projection circular.
    """
    return 1.0 + param("sel_lapse_lambda") * max(                    # noqa: F821
        0.0, lapse_cum(t) - param("sel_lapse_ref"))                  # noqa: F821


def mort_rate(t):
    """q2(t): the **second-order** annual death rate actually projected.

    ``min(1, mort_be_factor x rating_factor x mort_rate_base(t) x sel_lapse_factor(t))`` —
    the policy's own sex and smoker status, stepped from the first-order table to the best
    estimate, rated, first-death where there are two lives, and loaded for selective lapse
    where that module is on.  This drives every decrement and every claim; the premium
    does not read it: ``prem_charged_inst_pp`` is invariant to ``mort_be_factor`` while
    ``claims_death`` is not, and an implementation that projects on ``q1`` overstates the
    anchor's claims by about a sixth.

    ``mort_be_factor`` is 0.75, the row of *param_tariff_type.csv*.  A table rate of 1 is a
    certainty, the closing age of a table or its cap, and passes through as 1 whatever the
    factors: nobody survives it.  A user with experience data should move the factor
    rather than a table, which every tariff that reads it shares.

    It is the **annual** rate of the policy year containing month ``t`` — the vector the
    technical notes tabulate — and is flat across that year's twelve months, the attained
    age stepping on the anniversary.  What the projection applies is
    :func:`mort_rate_mth`.

    The additive extra mortality of the first life, ``rating_add_permille`` / 1000, comes
    after the factor :func:`rating_factor` and is capped at 1 with the rest: see
    :func:`rating_add_first_inc`.  The age shift of the *Risikozuschlag*, ``rating_age_shift``,
    moves the age at which the first life's table is read, :func:`rating_age_first`, inside
    :func:`mort_rate_base`.  The second life's rate :func:`mort_rate2` is not touched.
    A temporary rating ends after the policy month ``rating_end_m``: from the next month the
    factor, the additive extra mortality and the age shift of the first life are gone and
    the second life's factor with them (:func:`rating_in_force`).  On the neutral point
    (``rating_end_m = 0``, ``rating_add_permille = 0``, ``rating_age_shift = 0``) the result
    is the rate it was before.

    Override reason: the second-order rate carries the *Risikozuschlag* and the
    selective-lapse loading beside the best-estimate factor, and the additive extra
    mortality of the first life, products/risikolebensversicherung/model.md:504
    """
    q = mort_rate_base(t)
    if q >= 1.0:
        return 1.0
    inforce = rating_in_force(t)
    factor = rating_factor() if inforce else 1.0
    rated = mort_be_factor() * factor * q * sel_lapse_factor(t)
    add = rating_add_rate() if inforce else 0.0
    if add == 0.0:
        return min(1.0, rated)
    q_second = mort_rate2(t) if lives() == 2 else 0.0
    return min(1.0, rated + rating_add_first_inc(q_second, add))


def rating_add_rate():
    """The additive extra mortality of the first life, ``rating_add_permille`` / 1000.

    A rate per year, in the model point's per-mille column of the same name; 0.0 on the
    neutral point, where no rule applies and no error is raised.
    """
    return float(model_point()["rating_add_permille"]) / 1000.0      # noqa: F821


def rating_add_first_inc(q_second, add=None):
    """The increase of the first-death rate from the additive loading of the first life.

    ``add``, by default :func:`rating_add_rate`, is added to the first life's own rate, after
    its factor; it is 0 once the rating has ended for the month or the purpose
    (:func:`rating_in_force`, :func:`rating_on`).  For a single life that is the whole
    increase.  For ``lives = 2`` the first-death rate of two independent lives is
    ``q_A + q_B - q_A q_B``, so raising ``q_A`` by ``a`` raises it by exactly ``a (1 - q_B)``.
    ``q_second`` is the second life's rate on the same basis: its second-order rate
    :func:`mort_rate2` in the projection, and its loaded first-order rate in the tariff.  The
    second life itself receives no additive loading.
    """
    if add is None:
        add = rating_add_rate()
    if lives() == 1:
        return add
    return add * (1.0 - q_second)


def mort_rate2(t):
    """The **second-order** annual death rate of the second life in month ``t``.

    ``min(1, mort_be_factor x rating_factor x mort_rate_base2(t) x sel_lapse_factor(t))``:
    the second life's own table rate, the core's ``mort_rate_base2``, with the
    *Risikozuschlag* and the selective-lapse loading of the first life's :func:`mort_rate`,
    and 1 where the table rate is 1.  It is the rate the core's probabilities of the lives
    read (``prob_alive2``); the contract's count runs on :func:`mort_rate`, the first-death
    rate of the two lives combined before loading.

    Override reason: the second-order rate of a life carries the *Risikozuschlag* and the
    selective-lapse loading beside the best-estimate factor,
    products/risikolebensversicherung/model.md:498
    """
    q = mort_rate_base2(t)                                           # noqa: F821
    if q >= 1.0:
        return 1.0
    factor = rating_factor() if rating_in_force(t) else 1.0
    return min(1.0, mort_be_factor() * factor * q * sel_lapse_factor(t))


def mort_load_tariff(t, purpose):
    """The loading of the first-order tariff rate: the *Risikozuschlag* ``rf`` alone.

    The same for every purpose: the *Risikozuschlag* is a term of the contract, not a basis
    of a purpose.

    q1(t), :func:`mort_rate_tariff`, is this times the tariff's base, the unisex blend or the
    own sex's rate (:func:`mort_rate_tariff_base`, :func:`mort_tariff_unisex`).  It prices
    the *Bruttobeitrag* and the first-order *Deckungskapital* and enters nothing else.  The
    tables are first order as they stand, so no *Sicherheitszuschlag* is put on them: the
    margin of the tariff is the step from the table to the best estimate,
    ``1 - mort_be_factor``, of which 90 % is returned as *Beitragsverrechnung*.

    ``mort_rate_tariff(t) / mort_rate(t)`` is **not** ``1 / mort_be_factor``.  It is
    ``(blend / own-sex rate) / mort_be_factor``, which on the anchor's ages is about 1.16
    for a male and 1.56 for a female.  That is the unisex cross-subsidy, and expecting
    1.33 for both is the pitfall.

    The factor is the contract's *Risikozuschlag* multiplier, the column ``rating_factor``, and
    it applies to the combined first-death rate of both lives; where the temporary rating has
    ended for the month and the purpose it is 1 (:func:`rating_on`), for the second life as
    for the first.  The additive extra mortality and the age shift are the first life's alone.

    Override reason: the tariff rate is the unisex blend loaded by the rating factor,
    products/risikolebensversicherung/technical-notes.md:445
    """
    return rating_factor() if rating_on(t, purpose) else 1.0


def mort_rate_tariff_base(t, purpose):
    """The base of the first-order tariff rate: the blend of ``purpose``,
    :func:`mort_rate_blend`.

    The blend of the smoker tables at the keyed access of each life, or of the table the set
    of the purpose chooses for a life's role (``param_basis``,
    :func:`mort_table_access_smoker_basis`;
    ``docs/core.md``, "The calculation bases per purpose").

    Override reason: the tariff rate is the unisex blend combined over two lives by the
    first-death rule, not one table read at the attained age,
    products/risikolebensversicherung/technical-notes.md:445
    """
    return mort_rate_blend(t, purpose)


def mort_rate_tariff(t, purpose):
    """The first-order (tariff) annual death rate of ``purpose`` in month ``t``.

    The core's product of the loading and the base, :func:`mort_load_tariff` times
    :func:`mort_rate_tariff_base`, and then the first life's additive extra mortality
    :func:`rating_add_rate` after that factor, capped at 1.  It is the rate the premium, the
    reserve and the tariff survivorship read, so the loading enters the equivalence and the
    first-order *Deckungskapital* alike.  The second life's first-order rate is not loaded
    additively; :func:`rating_add_first_inc` gives the first-death increase.  On the neutral
    point the result is the core's ``mort_load_tariff(t, purpose) x mort_rate_tariff_base``.

    Override reason: the first-order rate carries the additive extra mortality of the first
    life beside the *Risikozuschlag*, products/risikolebensversicherung/model.md:504
    """
    q = mort_rate_tariff_base(t, purpose)                            # noqa: F821
    if q >= 1.0:
        return 1.0
    loaded = mort_load_tariff(t, purpose) * q                        # noqa: F821
    add = rating_add_rate() if rating_on(t, purpose) else 0.0
    if add == 0.0:
        return loaded
    q_second = 0.0
    if lives() == 2:
        q_second = min(1.0, mort_load_tariff(t, purpose)              # noqa: F821
                       * mort_rate_tariff_smoker2(age2(t), purpose))  # noqa: F821
    return min(1.0, loaded + rating_add_first_inc(q_second, add))


# ==========================================================================
# The Versicherungssumme, and the para 161 benefit switch


def benefit_factor(t):
    """f(t): the *Versicherungssumme* schedule factor, from *benefit_schedule.csv*.

    1.0 at every year on ``konstant``; ``(n - y + 1)/n`` on ``linear_fallend``, with ``n``
    the agreed term in years, :func:`benefit_schedule_factor`; and the
    outstanding balance of a thirty-year annuity loan at 3 % on
    ``annuitaet_fallend_3pct``.  The file is keyed on the contractual **1-based**
    ``policy_year``, so the lookup maps through :func:`policy_year` and the factor is
    **flat across a policy year's twelve months**: the *Versicherungssumme* steps on the
    anniversary, which is where the contract steps it, and the monthly grid does not make
    a declining sum insured decline monthly.  The last shape is the *Darlehensabsicherung*
    one and it falls **slowly then fast** — the property a linear schedule gets backwards,
    and the reason a linear sum is a poor match to an annuity loan.  The rate is a
    contractual schedule parameter fixed at issue; it does not follow the borrower's loan
    if that is refinanced, repaid early or rolled onto a new fixed rate.

    The plan of the month, :func:`benefit_schedule_mth`, read at the policy year of the month
    by :func:`benefit_schedule_factor`: the plan of the point, ``benefit_schedule_id``, and
    from an agreed change of the plan, ``schedule_change_m``, the new plan.
    """
    return benefit_schedule_factor(benefit_schedule_mth(t), policy_year(t))   # noqa: F821


def benefit_schedule_factor(schedule, year):
    """The factor of the plan ``schedule`` in the 1-based policy year ``year``, the row of
    *benefit_schedule.csv* of the point's generation.

    The plan ``linear_fallend`` is not read from the table.  Its factor is computed from the
    agreed term ``n = policy_term()`` in whole years: ``(n - year + 1) / n``, so the sum falls
    by the same amount each year and runs out with the term, 1.0 in the first year and 1/n in
    the last.  For a term of twenty years this is the twenty rows the file holds for the plan
    (1.0, 0.95, ..., 0.05), which stay in *benefit_schedule.csv* as the record of that shape
    and are no longer read.  A year beyond ``n``, or a term below one year, refuses the point
    with the same ``ValueError`` as a missing row.  Every other plan is read from its rows.

    The rows of a plan are its policy years.  A policy year the plan has no row for refuses
    the point with a ``ValueError`` that names the column ``benefit_schedule_id``, the plan
    and the year, where the lookup would raise a bare ``KeyError``: a policy term, or the
    rest of a term after a change of plan, that runs beyond the rows of its plan.

    Where the model point's ``loan_repay_rate`` is above 0 the sum follows the repayment
    plan of the loan, :func:`loan_plan_factor`, and the table is not read, so no plan of
    ``benefit_schedule_id`` is looked up and no refusal is raised for it.  On the neutral
    ``loan_repay_rate`` of 0 nothing changes.
    """
    if loan_repay_rate() > 0.0:
        return loan_plan_factor(year)
    if schedule == "linear_fallend":
        n = policy_term()                                            # noqa: F821
        if year > n or n < 1:
            raise ValueError(
                f"benefit_schedule_id {schedule!r} has no row for policy year {year}: "
                "the policy term runs beyond the rows of its plan")
        return float(n - year + 1) / float(n)
    table = data.benefit_schedule_dict_of(                           # noqa: F821
        table_generation(data.benefit_schedule_generations()))       # noqa: F821
    factors = table["benefit_factor"]
    key = (schedule, year)
    if key not in factors:
        raise ValueError(
            f"benefit_schedule_id {schedule!r} has no row for policy year {year}: "
            "the policy term runs beyond the rows of its plan")
    return float(factors[key])


def benefit_schedule_next():
    """The plan the sum follows from the agreed change of the repayment plan on, a key of
    *benefit_schedule.csv*; the plan of the point, :func:`benefit_schedule_id`.

    The hook of a change of plan: from the month of the event column
    :func:`schedule_change_m` on, :func:`benefit_schedule_mth` reads this plan.  The plan of
    the point here, so that a change of plan agreed without a new plan leaves the sum as it
    is; a rule that builds the new plan (a changed interest, repayment rate or time without
    repayment, :func:`loan_rate_agreed`, :func:`loan_repay_rate`, :func:`repay_free_m`)
    writes its rows into *benefit_schedule.csv* under a key of its own and returns that key.
    """
    return benefit_schedule_id()


def benefit_schedule_mth(t):
    """The plan the sum follows in month t: :func:`benefit_schedule_id`, and the new plan
    :func:`benefit_schedule_next` from the month of the agreed change of plan on, the core's
    ``event_in_effect(schedule_change_m(), t)``.

    The plan ``benefit_schedule_id`` leads over ``tariff_id``: no formula derives a plan from
    the tariff.  On a point without a change, ``schedule_change_m`` 0 as on every shipped
    point, it is ``benefit_schedule_id`` in every month.
    """
    if event_in_effect(schedule_change_m(), t):                      # noqa: F821
        return benefit_schedule_next()
    return benefit_schedule_id()


def sum_current_init():
    """The sum insured at the valuation date, from the model point's ``sum_current_init``
    column; 0.0, the sum from ``sum_assured`` and the plan.

    The read cell of the column.  Above 0 it states the level of the sum at the valuation
    date, which :func:`sum_level_mth` carries along the plan.
    """
    return float(model_point()["sum_current_init"])                  # noqa: F821


def sum_current_factor():
    """The factor that leads from the level of the sum to the sum at the valuation date,
    ``f u`` of the plan of the point at the valuation month ``t_start()``.

    :func:`benefit_schedule_factor` of :func:`benefit_schedule_id` at the policy year of
    ``t_start()`` times :func:`sum_uplift` there.  Read only where :func:`sum_current_init` is
    above 0; a factor of 0 refuses the point with a ``ValueError`` naming
    ``sum_current_init``, since no level of the sum leads to a sum above 0 there.
    """
    factor = (benefit_schedule_factor(benefit_schedule_id(),         # noqa: F821
                                      policy_year(t_start()))        # noqa: F821
              * sum_uplift(t_start()))                               # noqa: F821
    if factor == 0.0:
        raise ValueError("sum_current_init above 0 on a plan whose sum is 0 at the "
                         "valuation date")
    return factor


def sum_level_mth(t):
    """S0 of month t: the level of the sum the plan's factors multiply.

    The core's ``sum_assured_mth(t)`` where :func:`sum_current_init` is 0.0, as on every
    shipped point; else the level that gives the sum ``sum_current_init`` at the valuation
    date, ``sum_current_init() / sum_current_factor()``, changed by the core's hook
    ``sum_assured_changes`` from its event months on (``event_value``).
    """
    current = sum_current_init()
    if current == 0.0:
        return sum_assured_mth(t)                                    # noqa: F821
    return float(event_value(current / sum_current_factor(),         # noqa: F821
                             sum_assured_changes(), t))              # noqa: F821


def plan_sum_pp(t):
    """The sum of the plan in month t, ``S0 f(t)``: :func:`sum_level_mth` times
    :func:`benefit_factor`.

    The one cell the sum of a policy year comes from: the plan of the month (the point's,
    the new one from an agreed change of plan), the level from the sum at issue or the sum
    at the valuation date, the agreed changes of the core's hook.  :func:`benefit_pp` adds
    the *Nachversicherungsgarantie*, :func:`benefit_paid_pp` the § 161 switch.
    """
    return sum_level_mth(t) * benefit_factor(t)


def loan_rate_agreed():
    """The agreed interest rate of the loan the sum follows, from the model point's
    ``loan_rate_agreed`` column; 0.0, none.

    The read cell of the column; :func:`loan_plan_factor` reads it where ``loan_repay_rate``
    is above 0, the sum then following the annuity loan's repayment plan.
    """
    return float(model_point()["loan_rate_agreed"])                  # noqa: F821


def loan_repay_rate():
    """The agreed rate of repayment of that loan, from the model point's ``loan_repay_rate``
    column; 0.0, none.  Above 0 it switches the sum to the repayment plan of the loan,
    :func:`benefit_schedule_factor`; read by :func:`loan_plan_factor`."""
    return float(model_point()["loan_repay_rate"])                   # noqa: F821


def repay_free_m():
    """The months without repayment at the start of the loan, from the model point's
    ``repay_free_m`` column; 0, none.  The read cell of the column, read by :func:`loan_plan_factor`
    through :func:`benefit_schedule_factor` where ``loan_repay_rate`` is above 0."""
    return int(model_point()["repay_free_m"])                        # noqa: F821


def loan_plan_factor(year):
    """The outstanding balance of an annuity loan at the start of the 1-based policy year
    ``year``, as a share of the loan sum: the factor of the sum where the loan is secured.

    With ``i = loan_rate_agreed()`` the agreed interest rate, ``tau = loan_repay_rate()`` the
    agreed initial rate of repayment and ``j = year - 1 - repay_free_m() // 12`` the number of
    years of repayment completed before ``year``, the annual instalment is ``(i + tau)`` times
    the loan sum and stays the same every year.  In the repayment-free years the balance
    stands, ``j <= 0`` gives 1.0.  Afterwards, with ``i`` above 0 and ``g = (1 + i)^j``, the
    balance is ``g - (i + tau) (g - 1) / i``; at ``i = 0.0`` it is ``1 - tau j``, the instalment
    being the repayment alone.  The result is floored at 0.0: once the loan is repaid the sum
    is 0, and the contract runs on to its end at that sum of 0.

    Read only by :func:`benefit_schedule_factor` where ``loan_repay_rate`` is above 0, so
    every product cell of the sum follows it there; on the neutral rate nothing reads it.
    """
    i = loan_rate_agreed()
    tau = loan_repay_rate()
    j = year - 1 - repay_free_m() // 12
    if j <= 0:
        return 1.0
    if i == 0.0:
        rest = 1.0 - tau * j
    else:
        g = (1.0 + i) ** j
        rest = g - (i + tau) * (g - 1.0) / i
    return max(rest, 0.0)


def sum_uplift_y(y):
    """u(y): the cumulative *Nachversicherungsgarantie* multiplier at **policy year** y.

    From *nvg_schedule.csv*, keyed on the contractual **1-based** ``policy_year``, so the
    lookup is at ``y + 1`` for the 0-based ``y``.  Defined for ``y >= 0`` only: the tranche
    decomposition in :func:`benefit_paid_pp` takes the base cover as its first tranche with
    ``delta u(0) = u(0)`` and never reaches below ``y = 0``.  1.0 throughout on ``keine``,
    the base run.

    The argument is a **policy year and not a month**.  A *Nachversicherungsgarantie*
    increment is granted at a policy anniversary, and its own § 161 window is a whole
    number of years from that anniversary, so the tranche decomposition is an annual
    construction on both counts and stays one on the monthly grid.

    Take-up is exogenous: no event list, cap, exercise window or age limit was established
    from any document, so an increase is supplied as a schedule rather than modelled as a
    decision.  What the model does *with* an increase is not exogenous — see
    :func:`benefit_paid_pp`.
    """
    table = data.nvg_schedule_dict_of(                               # noqa: F821
        table_generation(data.nvg_schedule_generations()))           # noqa: F821
    return float(table["sum_uplift"][(nvg_schedule_id(), int(y) + 1)])


def sum_uplift(t):
    """u(t): the cumulative *Nachversicherungsgarantie* multiplier in month t.

    The core's ``sum_increase_factor(sum_uplift_y(0), t)``: the share of the base cover,
    ``u(0)``, plus the shares of the increases of the hook :func:`sum_increases` held in
    month t, the steps of the schedule at their anniversaries; on the schedule alone the
    policy year's multiplier ``sum_uplift_y(duration(t))``, flat across its twelve months.
    The month-indexed face of :func:`sum_uplift_y`, so that :func:`benefit_pp` and
    :func:`result_pols` read one clock, and an increase agreed in another month of the year
    raises the sum from that month on.
    """
    return sum_increase_factor(sum_uplift_y(0), t)                   # noqa: F821


def sum_increases():
    """The tranches of the *Nachversicherungsgarantie* as increases of the core's form:
    pairs ``(m, share)``, the policy month ``12 s + 1`` of the anniversary that opens policy
    year ``s`` and the step ``u(s) - u(s - 1)`` of the schedule there, for ``s = 1 .. n - 1``
    where the step is not 0; ``()`` on ``keine``.

    The base cover is no increase: its share is ``u(0)`` and its waiting period counts on
    :func:`suicide_clock_base_mth`.

    The agreed *Nachversicherung* of the event columns is one further pair, behind the
    pairs of the plan: ``(nv_m(), nv_sum() / sum_assured())`` where :func:`nv_m` is above 0
    and :func:`nv_sum` is above 0.0 and :func:`sum_assured` is above 0.0. Its share is the
    increase as a share of the sum of the base cover at issue, without the risk loading;
    its own waiting period counts from its month on its own clock (:func:`increase_tranches`).
    It reads neither :func:`sum_level_mth` nor :func:`sum_uplift`, which read the increases.
    Where the event is not agreed, or the sum is 0.0, no pair is added and nothing is raised.

    Override reason: the guaranteed increases of the sum are the steps of the schedule
    *nvg_schedule.csv* at the anniversaries, products/risikolebensversicherung/technical-notes.md:442;
    the agreed *Nachversicherung* of ``nv_m`` and ``nv_sum`` is a further increase of the
    same form, products/risikolebensversicherung/technical-notes.md, "The guaranteed insurability increase"
    """
    out = ()
    for s in range(1, proj_len_y()):                                 # noqa: F821
        delta = sum_uplift_y(s) - sum_uplift_y(s - 1)
        if delta != 0.0:
            out = out + ((12 * s + 1, delta),)
    if nv_m() > 0 and nv_sum() > 0.0 and sum_assured() > 0.0:       # noqa: F821
        out = out + ((nv_m(), nv_sum() / sum_assured()),)           # noqa: F821
    return out


def suicide_clock_start_m():
    """The policy month from which the waiting period for suicide of the base cover counts,
    from the model point's ``suicide_clock_start_m`` column; 0, the start of the contract.

    The read cell of the column, a month counted from 1; :func:`suicide_clock_base_mth` reads
    it through the core's ``suicide_clock_mth``.
    """
    return int(model_point()["suicide_clock_start_m"])               # noqa: F821


def suicide_clock_base_mth():
    """The completed policy months from which the waiting period of § 161 VVG of the base
    cover counts: the core's ``suicide_clock_mth(suicide_clock_start_m())``, the start of the
    month the column names and, for 0, the contract date, ``contract_date_offset_m()``; 0 on
    every shipped point."""
    return suicide_clock_mth(suicide_clock_start_m())                # noqa: F821


def suicide_sigma(clock, t):
    """sigma of a tranche in month t: ``1 - suicide_share`` where month t lies in the waiting
    period of a cover whose clock starts at ``clock`` (the core's ``in_suicide_window``),
    else 1."""
    if in_suicide_window(clock, t):                                  # noqa: F821
        return 1.0 - param("suicide_share")                          # noqa: F821
    return 1.0


def schedule_change_m():
    """The policy month of an agreed change of the repayment plan the sum follows, counted
    from 1; 0 = never.

    From the model point's ``schedule_change_m`` column, an event column of the class: the
    first policy month in which a changed interest, repayment rate or time without
    repayment holds.  The read cell of the column; a rule asks the core's
    ``event_acts(schedule_change_m())`` and reads its month of the frame
    ``event_t(schedule_change_m())``.  From that month on the sum follows the new plan
    :func:`benefit_schedule_next` (:func:`benefit_schedule_mth`); a change of the level reads
    the core's hook ``sum_assured_changes``.
    """
    return int(model_point()["schedule_change_m"])                   # noqa: F821


def smoker_change_m():
    """The policy month of an agreed change of the smoker status, counted from 1; 0 = never.

    From the model point's ``smoker_change_m`` column, an event column of the class: the first
    policy month in which the status ``smoker_next`` and the class ``occupation_next`` hold.
    The read cell of the column, which :func:`smoker_changes` and
    :func:`occupation_class_changes` give the core's form.
    """
    return int(model_point()["smoker_change_m"])                     # noqa: F821


def smoker_next():
    """The smoker status from the agreed change on, from the model point's ``smoker_next``
    column; ``-``, no change."""
    return str(model_point()["smoker_next"])                         # noqa: F821


def occupation_next():
    """The occupational rating class from the agreed change on, from the model point's
    ``occupation_next`` column; ``-``, no change."""
    return str(model_point()["occupation_next"])                     # noqa: F821


def smoker_changes():
    """The change of the smoker status, ``((smoker_change_m(), smoker_next()),)`` where
    :func:`smoker_next` names a status, ``()`` where it is ``-``.

    The core's ``smoker_mth(t)`` reads it, and the second-order rate :func:`mort_rate_base`
    the table of the status of the month; the tariff and the reserve keep the status at
    conclusion.

    Override reason: the class states a change of the smoker status in the columns
    smoker_change_m and smoker_next, products/risikolebensversicherung/schema_columns.csv
    """
    if smoker_next() == "-":
        return ()
    return ((smoker_change_m(), smoker_next()),)


def occupation_class_changes():
    """The change of the occupational rating class, ``((smoker_change_m(),
    occupation_next()),)`` where :func:`occupation_next` names a class, ``()`` where it is
    ``-``; the core's ``occupation_class_mth(t)`` reads it, no formula of the result yet.

    Override reason: the class states a change of the occupation class from the month of the
    change in the column occupation_next, products/risikolebensversicherung/schema_columns.csv
    """
    if occupation_next() == "-":
        return ()
    return ((smoker_change_m(), occupation_next()),)


def convert_m():
    """The policy month of an agreed exchange into a capital-forming insurance, counted from
    1; 0 = never.

    From the model point's ``convert_m`` column, an event column of the class: the policy month
    in which the cover leaves by exchange, an exit that is no lapse.  The read cell of the
    column; a rule asks the core's ``event_falls(convert_m(), t)``.
    """
    return int(model_point()["convert_m"])                           # noqa: F821


def convert_rate(t):
    """The rate of the exchange in month t: 1.0 in the month the agreed exchange falls, where
    the whole cohort that is still in force leaves, else 0.0.

    The exchange is an exit that is no lapse and pays nothing: the contract leaves the
    Risikolebensversicherung and continues as a new contract of another product class. It
    is struck on the survivors of the month's deaths and lapses (:func:`pols_exit_other`).
    Neutral value: 0.0 wherever ``convert_m`` is 0 or the month lies before the valuation
    date, since :func:`event_falls` is then false.

    Override reason: an agreed exchange into a capital-forming insurance is an exit of the
    contract of the Risikolebensversicherung, docs/core.md, "The account movements and the
    further exits", rule 2
    """
    return 1.0 if event_falls(convert_m(), t) else 0.0               # noqa: F821


def convert_pp(t):
    """The payment per exchanged policy in month t: 0.0. The exchange pays nothing into a
    result column; the contract leaves with no surrender value, as every lapse does, and no
    value is transferred.

    Override reason: an exchange pays no benefit and no transfer, the Risikolebensversicherung
    having no *Rückkaufswert*, products/risikolebensversicherung/technical-notes.md, section
    "The exchange into a capital-forming insurance"
    """
    return 0.0


def temp_uplift_share():
    """The share of the temporary uplift of the sum insured, from the model point's column
    ``temp_uplift_share``; 0.0 on the neutral point.

    A temporary increase of the *Versicherungssumme* after an event (the birth of a child,
    the purchase of a property, a marriage), agreed without any increase of the premium: the
    sum insured is raised by this share for the months ``temp_uplift_m_left()``.  It enters
    the contractual sum :func:`benefit_sum_pp`, and so the death benefit
    :func:`benefit_paid_pp`, through :func:`temp_uplift_factor`; the tariff and the reserve
    read :func:`benefit_paying_pp`, which does not carry it.
    """
    return float(model_point()["temp_uplift_share"])


def temp_uplift_m_left():
    """The months the temporary uplift of the sum insured still runs at the valuation date,
    from the model point's column ``temp_uplift_m_left``; 0 for none, 0 on the neutral point.

    Counted from the first projected month :func:`t_start`: month ``t`` is uplifted while
    ``t - t_start() < temp_uplift_m_left()``.
    """
    return int(model_point()["temp_uplift_m_left"])


def temp_uplift_factor(t):
    """The factor the temporary uplift of the sum insured puts on month ``t``: ``1 + share``
    while the uplift runs, else 1.0.

    The uplift runs in month ``t`` where :func:`temp_uplift_share` is above 0 and
    ``t - t_start()`` is below :func:`temp_uplift_m_left`. Where either is 0, as on every
    shipped point, the factor is 1.0 in every month and no error is raised.
    """
    if temp_uplift_share() > 0.0 and t - t_start() < temp_uplift_m_left():
        return 1.0 + temp_uplift_share()
    return 1.0


def benefit_paying_pp(t):
    """The *Versicherungssumme* of the paying contract in period t, ``S0 f(t) u(t)``: the sum
    of the plan :func:`plan_sum_pp` times the *Nachversicherungsgarantie* :func:`sum_uplift`.

    The sum the tariff is struck on and the reserve of the paying contract values
    (:func:`tariff_schedule`, :func:`res_pp_at`, :func:`res_paying_values`), also in a month
    free of premium, where :func:`benefit_pp` is the paid-up sum.
    """
    return plan_sum_pp(t) * sum_uplift(t)


def benefit_pp(t):
    """B(t): the *Versicherungssumme* in force in period t, ``S0 f(t) u(t)``.

    The **contractual** sum.  What a death claim actually pays is
    :func:`benefit_paid_pp`, which is smaller inside a § 161 window.  Note what does *not*
    enter here: ``rating_factor`` is a mortality loading, not a benefit uplift, and a
    model that lets it scale the sum insured has confused a price with a promise.

    ``S0 f(t)`` is the sum of the plan, :func:`plan_sum_pp`: the level :func:`sum_level_mth`,
    the core's sum insured of the month ``sum_assured_mth(t)`` (the column ``sum_assured``
    where no change is agreed, the value of a change agreed in the core's hook
    ``sum_assured_changes`` from its event month on) or the level of ``sum_current_init``,
    times the factor of the plan of the month.  The annual tariff and the reserve
    read the sum of the paying contract at the first month of a policy year,
    ``benefit_paying_pp(12 y)``, so they take the sum of the start of the year.

    In a month free of premium, from the *Beitragsfreistellung* :func:`pup_start_t` on, the
    paid-up sum :func:`pup_sum_pp` on the course of the plan, ``pup_sum_pp() f(t)``: the
    paid-up contract takes no *Nachversicherungsgarantie*.  Else
    :func:`benefit_paying_pp`.

    The advance benefits paid lessen it where the tariff's effect is ``reduce``, the core's
    ``adv_benefit_reduction_pp(t)``, not below 0; :func:`benefit_sum_pp` is the sum before
    them.
    """
    total = benefit_sum_pp(t)
    reduction = adv_benefit_reduction_pp(t)                          # noqa: F821
    if reduction == 0.0:
        return total
    return max(0.0, total - reduction)


def benefit_sum_pp(t):
    """The *Versicherungssumme* of period t before the advance benefits: in a month free of
    premium the paid-up sum on the course of the plan, ``pup_sum_pp() f(t)``, else
    :func:`benefit_paying_pp`, times the temporary uplift :func:`temp_uplift_factor` of the
    month.  The paid-up sum takes no uplift; the uplift is the cover's, not the paid-up one's."""
    if is_pup_mth(t):
        return pup_sum_pp() * benefit_factor(t)
    end = pause_benefit_end_mth()
    if end >= 0 and duration_mth(t) >= end:                          # noqa: F821
        return (max(0.0, benefit_paying_pp(t) - pause_sum_cut_pp() * benefit_factor(t))
                * temp_uplift_factor(t))
    return benefit_paying_pp(t) * temp_uplift_factor(t)


def adv_benefit_count_init():
    """The advance benefits drawn per policy up to the valuation date, from the model point's
    ``adv_benefit_count_init`` column; 0.

    The read cell of the column, the start of the core's counter ``adv_benefit_count(t)``.

    Override reason: the class states the advance benefits drawn in a column of its own,
    products/risikolebensversicherung/schema_columns.csv
    """
    return int(model_point()["adv_benefit_count_init"])              # noqa: F821


def adv_benefit_pp(t):
    """The payment per case of an advance benefit in month t: the death benefit still open,
    the sum before the advances :func:`benefit_sum_pp` less those paid, the core's
    ``adv_benefit_cum_pp(t)``, not below 0.

    Override reason: the advance of a term assurance pays the death benefit still open,
    products/risikolebensversicherung/schema_columns.csv
    """
    return max(0.0, benefit_sum_pp(t) - adv_benefit_cum_pp(t))       # noqa: F821


def benefit_paid_pp(t):
    """What a death claim in period t actually pays, after the § 161 switch.

    § 161 VVG makes the insurer *leistungsfrei* where the *versicherte Person*
    intentionally takes her own life **within three years of conclusion**, unless the act
    was committed in a state excluding free determination of the will caused by a
    *krankhafte Störung der Geistestätigkeit*; the period may be extended by agreement;
    and where *leistungsfrei* the insurer must nevertheless pay the *Rückkaufswert* — which
    on this product is **nil**.  So on a term contract the rule is an exclusion in all but
    name, and the model carries it as a **benefit switch**, never as a decrement
    adjustment.

    The switch runs **tranche by tranche**, each tranche on a clock of its own in months
    (the core's ``suicide_clock_mth`` and ``in_suicide_window``).  The base cover's share is
    ``u(0)`` and its window runs from :func:`suicide_clock_base_mth`, the contract date or
    the month of ``suicide_clock_start_m``; each increase of the core's form,
    :func:`sum_increases` read through ``increase_tranches(t)`` (a
    *Nachversicherungsgarantie* increment granted at the anniversary opening policy year
    ``s``, its share ``delta u(s) = u(s) - u(s - 1)``), carries **its own** window from the
    month it is insured [unverified — German AVB practice is understood to restart the
    clock for the increment, and no statutory treatment was established]::

        benefit_paid_pp(t) = S0 f(t) sum_j share_j sigma_j(t)
        sigma_j(t) = 1 - suicide_share  if duration_mth(t) < clock_j + 12 suicide_years, else 1

    On the shipped points every clock starts on an anniversary, so § 161's three years
    from conclusion are months 0 to 35 and ``t < 36`` is the statement ``duration(t) < 3``
    the policy years made.

    On an in-force point with ``duration_init >= 3`` and no increments the switch is inert at
    every projected ``t``, which is model point 8.  ``suicide_share = 0.03`` is **[std]**
    with an argued range of 0.01 to 0.05: no German cause-of-death share was retrieved.
    It carries three times the weight of the French one-year factor simply because the
    German window is three times as long.

    In a month free of premium (:func:`is_pup_mth`) the paid-up sum :func:`benefit_sum_pp`,
    inside the window of the base cover switched as the base cover is.

    The advance benefits paid per policy, the core's ``adv_benefit_cum_pp(t)``, are set
    against what the death pays, not below 0, under either effect of the tariff: where it
    reduces the sum the sum is lessened by them, where it credits the death benefit is.

    In a month with premium the plan sum is multiplied by the temporary uplift of the sum
    insured, :func:`temp_uplift_factor`, which is 1.0 on the neutral point; a month free of
    premium takes no uplift, as the paid-up sum does not.
    """
    if is_pup_mth(t):
        paid = benefit_sum_pp(t) * suicide_sigma(suicide_clock_base_mth(), t)
    else:
        total = 0.0
        base = sum_uplift_y(0)
        if base != 0.0:
            total += base * suicide_sigma(suicide_clock_base_mth(), t)
        for clock, share in increase_tranches(t):                    # noqa: F821
            total += share * suicide_sigma(clock, t)
        paid = plan_sum_pp(t) * total * temp_uplift_factor(t)
    advanced = adv_benefit_cum_pp(t)                                 # noqa: F821
    if advanced == 0.0:
        return paid
    return max(0.0, paid - advanced)


def suicide_factor(t):
    """sigma(t): the § 161 switch as a ratio, ``benefit_paid_pp(t) / benefit_pp(t)``.

    Exactly ``1 - suicide_share`` while the only tranche in force is inside its window,
    exactly 1 once every tranche is out of one, and **strictly between the two** in a year
    when one tranche is inside its window and another is not — which is what the tranche
    decomposition buys and what a single policy-level flag would get wrong.  Defined as
    the ratio rather than the other way round, so the weighting across tranches is done
    once, in euros, where it belongs.
    """
    b = benefit_pp(t)
    if b == 0.0:
        return 1.0
    return benefit_paid_pp(t) / b


# ==========================================================================
# Lapse


def shock_lapse_factor(t):
    """M_shock(t): the premium-shock lapse multiplier; 1.0 in the base run.

    ``1 + shock_lapse_lambda max(0, prem_paid_pp(t)/prem_paid_pp(t-12) - 1)``, and 1.0
    through the whole of policy year 1, which has no preceding bill to compare with.  The
    product's distinctive behavioural risk is that the insurer can raise the customer's
    bill without changing a guaranteed term, simply by cutting the *Beitragsverrechnung*:
    no § 163 procedure, no *Treuhänder* and no policyholder remedy, because no guaranteed
    term has moved.  The module is inert in the base run because the billed premium is
    level there — it bites exactly when ``decl_scale`` is stressed, which is when it
    should.  Depends on the premium and never on ``pols_if``, so it does not make the
    projection circular.

    The ratio is between **consecutive renewals** and so reads the annual *Zahlbeitrag*
    twelve months back, not one.  :func:`prem_paid_pp` is the year's whole billed premium
    rather than the instalment, so the comparison is between two annual bills under every
    *Zahlweise*; comparing consecutive **instalments** would make the module fire on the
    *Zahlweise* rather than on the declaration, and on an annual payer it would divide by
    a zero bill in eleven months of twelve.
    """
    if param("shock_lapse_lambda") == 0.0 or duration(t) <= 0:       # noqa: F821
        return 1.0
    prev = prem_paid_pp(t - 12)
    if prev <= 0.0:
        return 1.0
    return 1.0 + param("shock_lapse_lambda") * max(                  # noqa: F821
        0.0, prem_paid_pp(t) / prev - 1.0)


def lapse_factor(t):
    """The factor on the table lapse rate: 0 through the final policy year, else the shock.

    ``duration(t) >= proj_len_y() - 1`` closes the lapse, where cover expires; elsewhere it
    is :func:`shock_lapse_factor`, 1.0 in the base run.

    The end of the final year is the moment cover expires, so a lapse and an expiry are then
    the same event paying the same nothing, and the whole surviving cohort is booked through
    :func:`pols_maturity` instead.  The zero covers the **year** and not merely its last
    month, because that is what the annual-step model this replaced said of it: zeroing only
    the last month would leave eleven months of 3 % lapse inside the final year and move the
    expiring cohort away from the notes' own figure.  No cash flow moves either way — the
    convention only decides how the closure identity divides between lapses and expiries —
    but it is load-bearing for that identity, and putting it here rather than in the table
    keeps the assumption and the convention readable apart.

    Override reason: the lapse is zero through the whole final policy year, where cover
    expires, and loaded by the premium-shock multiplier elsewhere,
    products/risikolebensversicherung/technical-notes.md:989
    """
    if duration(t) >= proj_len_y() - 1:
        return 0.0
    return shock_lapse_factor(t)


def lapse_cum(t):
    """w_cum(t): the cumulative lapse proportion entering period t.

    ``1 - prod (1 - wm(s))`` over the projected **months** before ``t``.  A proportion of
    the original cohort on a **lapse-only** basis, not a running total of
    :func:`pols_lapse` and not read off :func:`pols_if`: it feeds
    :func:`sel_lapse_factor`, which loads *mortality*, so building it from the in-force
    count would close a loop between the two decrements.  Zero at ``t = t_start()``.

    Built on the **monthly** rate, so that at every anniversary it equals the annual-step
    model's own figure exactly — twelve months of ``wm`` compounding back to the year's
    ``w`` — while inside a policy year it now advances month by month instead of jumping
    at the anniversary.
    """
    if t <= t_start():
        return 0.0
    surv = 1.0
    for s in range(t_start(), t):
        surv *= (1.0 - lapse_rate_mth(s))
    return 1.0 - surv


# ==========================================================================
# The direkt route: no Abschlusskostenzuschlag, no commission, a higher premium loading


def direkt_route():
    """Whether the direkt rule applies: ``sales_channel`` ``direkt`` outside a net tariff.

    The rule reads the channel through the core's ``sales_channel()`` and the net tariff
    through the core's ``is_net_tariff()``; a net tariff goes first, so on a net tariff with
    ``sales_channel`` ``direkt`` the rule does not apply and the net tariff's own treatment
    stands.  On ``standard`` and ``makler`` the rule is off, and every cell below returns
    what it returned before the rule.
    """
    return sales_channel() == "direkt" and not is_net_tariff()       # noqa: F821


def acq_run_prem_rate():
    """The running share the direkt route adds to the premium loading, 2,5 points.

    ``acq_run_prem_direkt`` of *param_tariff_type.csv* on the direkt route; 0 otherwise.  It is
    added to the tariff's ``load_admin_prem_inst`` in :func:`load_admin_prem_eff`, so the
    premium loading of a direkt contract goes from 5 % to 7,5 % of each *Bruttobeitrag* and the
    *Bruttobeitrag* follows through the equivalence.
    """
    if not direkt_route():                                           # noqa: F821
        return 0.0
    return param("acq_run_prem_direkt")                              # noqa: F821


def load_admin_prem_eff(purpose):
    """beta: the premium loading of the tariff of ``purpose``, ``load_admin_prem_inst`` plus
    :func:`acq_run_prem_rate`.

    Used by the equivalence of :func:`prem_gross_level_pp` and by the cost base of the
    surplus, :func:`surplus_cost_base_pp`, so that both read the one loading of the tariff.
    """
    return param_basis(purpose, "load_admin_prem_inst") + acq_run_prem_rate()   # noqa: F821


def acq_load_rate(purpose):
    """z: the *Abschlusskostenzuschlag* of ``purpose``, ``load_acq_bsum_once``; zero on the
    direkt route and on a net tariff.

    The direkt route carries no one-off acquisition loading, and neither does a *Nettotarif*
    (``is_net_tariff()``, whatever the sales channel), so the equivalence of
    :func:`prem_gross_level_pp` and the *Zillmerung* of :func:`res_zill_pp_at` both read zero
    there, and the reserve is not zillmered.  The actual one-off cost is
    :func:`acq_cost_pp`, which is not a loading.
    """
    if direkt_route() or is_net_tariff():                            # noqa: F821
        return 0.0
    return param_basis(purpose, "load_acq_bsum_once")                # noqa: F821


def expense_collect_prem_rate():
    """a: the collection cost per ``Zahlbeitrag`` instalment, a share of each instalment.

    ``expense_collect_prem_direkt`` of *param_tariff_type.csv* on the direkt route, the
    running cost of 2,5 % of each premium paid that the direkt route carries in place of the
    standard 3,0 % ``expense_collect_prem_inst``; the standard value otherwise.
    """
    if direkt_route():                                               # noqa: F821
        return param("expense_collect_prem_direkt")                  # noqa: F821
    return param("expense_collect_prem_inst")                        # noqa: F821


# ==========================================================================
# Pricing: the Bruttobeitrag by first-order equivalence, struck once at issue


def tariff_schedule(y):
    """B(y): the sum insured of policy year y, ``benefit_pp(12 y)``, read at its opening month.

    The death benefits' present value, :func:`tariff_benefit_pv`, is ``sum v^(y+1) p1(y)
    q1(y) B(y)`` over the whole cover period, ``y = 0 .. n - 1``, benefits paid at the end
    of the **policy year** of death.  It is the quantity the whole product turns on: the
    *Bruttobeitrag* is built from it and the *Beitragsverrechnungssatz* returns
    ``surplus_share`` of ``1 - mort_be_factor`` of it.  The end-of-year benefit timing is the
    **tariff's** convention and is not the projection's: the cash flow statement pays a
    death claim at the end of the month of death.  The same schedule weights the
    sum-exposure annuity :func:`tariff_term_annuity`, the base of the gamma loading.

    The sum of the paying contract, :func:`benefit_paying_pp`: the tariff was struck at
    conclusion, on a contract that pays.

    Override reason: the sum insured follows the benefit schedule and any
    *Nachversicherungsgarantie* uplift, products/risikolebensversicherung/technical-notes.md:441
    """
    return benefit_paying_pp(12 * y)


def prem_gross_level_pp():
    """G: the level *Bruttobeitrag* per policy, **before** the *Ratenzahlungszuschlag*.

    Struck once, at issue, by first-order equivalence with the alpha loading a per-mille
    of the *Beitragssumme* ``k G`` incurred at issue::

        G ae = A + z k G + beta G ae + gamma Gamma

    which is linear in ``G`` and solves in closed form::

        G = ( A + gamma Gamma ) / ( (1 - beta) ae - z k )

    ``z = 0.025`` is the *Höchstzillmersatz* — 25 permille of the *Beitragssumme*, cut
    from 40 permille by the LVRG with effect from 1 January 2015 — and the composite
    **assumes a term tariff runs at the cap**, which may well be wrong: a slim
    direct-channel acquisition cost would sit far below it.  That is the single **[std]**
    charge most likely to be overstated in this model.  ``beta = 0.05`` and
    ``gamma = 0.00030`` are **[std]** placeholders: German term-life charge levels are
    structurally undisclosed — no *Effektivkostenquote*, because a reduction in yield
    presupposes a yield; no *Basisinformationsblatt*, because the product is not a PRIIP;
    and the *Produktinformationsblatt* quotes premiums, not loadings.

    **This is the guaranteed premium** — the maximum the policyholder can ever be required
    to pay, unchanged for the term.  It is not what is billed.

    Every shipped point carries 0 in the column ``prem_gross_level_pp`` and has its premium
    struck by the equivalence.  A point that states a premium in the column is computed on
    it: the cell returns the stated premium.

    Override reason: the premium follows from the benefit by the equivalence where the model
    point states none, products/risikolebensversicherung/technical-notes.md:210
    """
    stated = float(model_point()["prem_gross_level_pp"])
    if stated > 0.0:
        return stated
    denom = ((1.0 - load_admin_prem_eff("prem"))                     # noqa: F821
             * tariff_annuity("prem")
             - acq_load_rate("prem") * prem_term())                  # noqa: F821
    if denom <= 0.0:
        raise ValueError("degenerate premium equivalence: loadings exceed the annuity")
    return (tariff_benefit_pv("prem")
            + param_basis("prem", "load_admin_sum_ann")              # noqa: F821
            * tariff_term_annuity("prem")) / denom


def beitragsverrechnung_rate():
    """v_d: the declared *Beitragsverrechnungssatz*, struck once at issue.

    **Derived from the surplus mechanic, not assumed.**  The tariff's own mortality margin
    in year ``t`` is ``(q1 - kappa q1) B = (1 - kappa) q1 B`` per in-force policy, so its
    actuarial value at issue is exactly ``(1 - kappa) A``, with ``kappa`` the best-estimate
    factor :func:`mort_be_factor`, 0.75, and so a margin share of 0.25.  The
    declaration returns ``surplus_share`` of it over the paying term::

        v_d = min( v_max, decl_scale surplus_share (1 - kappa) A / (G ae) )

    ``surplus_share = 0.90`` is the **MindZV minimum allocation from the
    *Risikoergebnis***, and modelling the statutory minimum is the conservative choice for
    the billed premium and the only level any instrument fixes — no German carrier
    publishes a declaration for this product.  ``decl_scale = 1.00`` is the stress lever:
    setting it to 0 raises the billed premium to the guaranteed one at every ``t``, with
    no change to any claim, no § 163 procedure, no *Treuhänder* and no policyholder
    remedy.  On the anchor that is a 22 % increase in the bill for no change in cover, and
    it is the product's largest policyholder risk.  ``v_max = 0.95`` binds nowhere in the
    shipped model points; it exists so that an extreme margin cannot drive the billed
    premium negative and so that :func:`check_prem_split` has a stated domain.

    Zero where ``surplus_use = none``, the § 153-excluded non-participating tariff, and
    where ``surplus_use = todesfallbonus``: the surplus is paid as a death bonus, so the
    billed premium is the gross premium.
    """
    if surplus_use() in ("none", "todesfallbonus"):
        return 0.0
    raw = (param("decl_scale") * param("surplus_share")              # noqa: F821
           * (1.0 - mort_be_factor())
           * tariff_benefit_pv("bonus")
           / (prem_gross_level_pp() * tariff_annuity("bonus")))
    return min(param("v_max"), raw)                                  # noqa: F821


# ==========================================================================
# What is billed


def prem_due(t):
    """Whether a premium instalment falls due at the **beginning** of month t.

    The core's ``is_instalment_due(t)``, every ``prem_cycle()`` months counted from the main
    due date, inside the *Beitragszahlungsdauer*, ``t >= 0`` and the core's
    ``in_prem_term(t)``, where the premium flows, the core's ``prem_flows(t)``, not in a
    state that stops it.  An annual payer is due on the main due date, the core's
    ``is_main_due(t)``, the first month of every paying policy year where it is the
    anniversary, and nowhere else; a monthly payer is due in every month of one.  § 168 VVG makes the *Versicherungsperiode* follow the *Zahlweise*, so this cycle
    is a contractual fact and not a modelling convenience — it is the period the contract
    is written in.

    This cell is the only source of a zero for the end of the premium term: the annual
    amounts :func:`prem_pp` and :func:`prem_rebate_pp` read it at the main due date of
    their policy year, :func:`prem_year_due_mth`, the instalments at their month, and none
    tests ``prem_term()`` itself.  The *abgekürzte Beitragszahlungsdauer* of model point 6 so pays its last
    premium in month 143 while cover and claims run on to month 239.
    """
    if t < 0 or not in_prem_term(t):                                 # noqa: F821
        return False
    return is_instalment_due(t) and prem_flows(t)                    # noqa: F821


def prem_year_start_mth(t):
    """The first month of month t's policy year, ``12 duration(t) - clock_offset_mth()``.

    The month at which the annual tariff reads the premium, the sum insured and the payment
    frequency of the year from the core's cells of the month (:func:`prem_pp`,
    :func:`prem_rebate_pp`, :func:`benefit_pp` at ``12 y``).
    """
    return 12 * duration(t) - clock_offset_mth()                     # noqa: F821


def prem_freq_changes():
    """The agreed change of the premium payment frequency: the pair ``(change_m(), prem_freq_next())``
    from the model point's ``change_m`` and ``prem_freq_next``; ``()`` where no change is agreed.

    The hook of :func:`prem_freq_mth` (``docs/core.md``, "The agreed events", rule 4).  It is
    empty where ``prem_freq_next`` is ``-`` or ``change_m`` is 0, and on a single premium,
    which has no frequency to change and no instalment after its conclusion.  Whether the
    month of the change lies before the valuation date is decided by the core's
    ``event_value``, not here.  The new frequency brings its loading, ``prem_freq_load_mth``,
    to the premium of the policy year whose first month the change is in effect
    (:func:`prem_year_start_mth`), its instalments, ``instalments_mth``, and its rhythm,
    ``is_instalment_due``, from the month of the change on.  The cells of the change are the
    core's read cells ``change_m()`` and ``prem_freq_next()``.

    Override reason: the contract agrees a change of its Zahlweise in its columns change_m and
    prem_freq_next, from that policy month on, docs/core.md, section "The agreed events", rule 4
    """
    if prem_freq_next() == "-" or change_m() == 0 or prem_form() == "single":  # noqa: F821
        return ()
    return ((change_m(), prem_freq_next()),)                         # noqa: F821


def prem_gross_level_pp_changes():
    """The agreed change of the level annual *Bruttobeitrag*: the pair
    ``(prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp())`` from the model point's
    ``prem_adj_m`` and ``prem_adj_factor``; ``()`` where no adjustment is agreed.

    The hook of :func:`prem_gross_level_pp_mth` (``docs/core.md``, "The agreed events", rule 4).
    From the policy month ``prem_adj_m`` on the *Bruttobeitrag* is the premium of the conclusion
    times the agreed factor, a *Neufestsetzung* under § 163 VVG or an agreed change; the
    *Versicherungssumme* stays. The premium of a policy year is the one in whose first month the
    adjustment is in effect (:func:`prem_year_start_mth`), so an adjustment inside a policy year
    takes effect with the next one. The cell does not test whether the month lies before the
    valuation date: the core's ``event_value`` leaves a past adjustment without effect. The
    constant :func:`prem_gross_level_pp` is read here and nowhere else, so the reserve, the net
    premium, the acquisition cost and the *Beitragssumme* keep the premium of the conclusion. On
    ``prem_adj_m`` 0 the hook is empty and no error is raised.

    Where a reinstatement acts (:func:`reinstate_t` 0 or more) the pair ``(reinstate_m(),
    prem_gross_level_pp() + reinstate_prem_add_pp())`` follows, behind the pair of the
    adjustment where there is one: from the reinstatement the *Bruttobeitrag* carries the extra
    premium, a net premium without a loading.

    Override reason: the contract agrees a premium adjustment in its columns prem_adj_m and
    prem_adj_factor, from that policy month on, docs/core.md, section "The agreed events", rule 4
    """
    out = ()
    if prem_adj_m() != 0:                                            # noqa: F821
        out = ((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)  # noqa: F821
    if reinstate_start_mth() >= 0:
        out = out + ((reinstate_m(), prem_gross_level_pp() + reinstate_prem_add_pp()),)  # noqa: F821
    return out


def prem_year_due_mth(t):
    """The month of the main due date in month t's policy year, ``12 duration(t) +
    main_due_offset_m()``.

    The core's months from the anniversary to the main due date, 0 where it is the
    anniversary, so the first month of the policy year on the neutral values: the month at
    which the annual amounts ask :func:`prem_due` whether the year pays a premium.
    """
    return 12 * duration(t) + main_due_offset_m()                    # noqa: F821


def prem_pp(t):
    """The **annual** *Bruttobeitrag* per in-force policy for month t's policy year, ``G phi``.

    **The guaranteed stream**: the maximum the policyholder can ever be required to pay in
    a policy year.  Zero in a policy year in whose main due month,
    :func:`prem_year_due_mth`, makes no premium payable, the years after the
    *Beitragszahlungsdauer*.  The test asks the state of that due month, not the amount
    of the year: a year whose due month falls in a deferral or a pause keeps its amount,
    because the instalments of the months that run on are paid in full.  It does **not** enter
    :func:`net_cf`; it is the amount the *Beitragsverrechnung* is netted against, because
    a model carrying one premium cannot represent this product.

    An **annual** amount, flat across the policy year: the *Bruttobeitrag* is struck once
    at issue and is level for the term.  The annual tariff reads it at the start of the
    policy year, :func:`prem_year_start_mth`: the core's premium of the month
    ``prem_gross_level_pp_mth`` and its *Ratenzahlungszuschlag* ``prem_freq_load_mth``, ``G``
    and ``phi`` where no change is agreed, the values of a change agreed in the core's hooks
    from the year in whose first month it is in effect.  What is collected in month ``t`` is
    :func:`prem_charged_inst_pp`, the instalment the elected *Zahlweise* makes due.

    **Exception, the stub year of a reinstatement**: where :func:`reinstate_stub_share` is above
    0.0 the amount from :func:`reinstate_t` to the end of that policy year is the premium and
    the loading of the month :func:`reinstate_t`, the new *Bruttobeitrag* with the extra premium,
    and is returned without asking the state of the main due date.  The annual premium is then
    not the same over that whole policy year.
    """
    if reinstate_stub_share() > 0.0 and reinstate_t() <= t < prem_year_start_mth(reinstate_t()) + 12:
        return prem_gross_level_pp_mth(reinstate_t()) * prem_freq_load_mth(reinstate_t())  # noqa: F821
    m = prem_year_due_mth(t)
    if m < 0 or not in_prem_term(m) or not is_instalment_due(m):    # noqa: F821
        return 0.0
    if not (prem_flows(m) or is_prem_deferred(m) or is_prem_paused(m)):  # noqa: F821
        return 0.0
    start = prem_year_start_mth(t)
    return prem_gross_level_pp_mth(start) * prem_freq_load_mth(start)  # noqa: F821


def prem_rebate_pp(t):
    """The **annual** *Beitragsverrechnung* per in-force policy, ``v_d G phi``.

    The declared surplus, netted against the *Bruttobeitrag* **before billing** rather
    than credited to an account — which is what § 153 VVG's *verursachungsorientiert*
    allocation looks like on a product with no account to credit.  Zero where
    ``surplus_use = none`` and zero once the paying term is over.  An annual amount,
    like :func:`prem_pp`; :func:`prem_rebate_inst_pp` is what is netted off each
    instalment.  The core's surplus of the policy year, :func:`surplus_total_pp` at
    ``duration(t)``, the risk and the cost surplus, is set against the premium beside the
    rate struck at issue, where it is not 0 and the use is ``beitragsverrechnung``.

    **Exception, the stub year of a reinstatement**: as :func:`prem_pp`, where
    :func:`reinstate_stub_share` is above 0.0 the amount from :func:`reinstate_t` to the end of
    that policy year reads the premium and the loading of the month :func:`reinstate_t`, and is
    returned without asking the state of the main due date.
    """
    m = prem_year_due_mth(t)
    stub = (reinstate_stub_share() > 0.0
            and reinstate_t() <= t < prem_year_start_mth(reinstate_t()) + 12)
    if not stub:
        if m < 0 or not in_prem_term(m) or not is_instalment_due(m):    # noqa: F821
            return 0.0
        if not (prem_flows(m) or is_prem_deferred(m) or is_prem_paused(m)):  # noqa: F821
            return 0.0
    start = reinstate_t() if stub else prem_year_start_mth(t)
    rebate = (beitragsverrechnung_rate() * prem_gross_level_pp_mth(start)  # noqa: F821
              * prem_freq_load_mth(start))                           # noqa: F821
    surplus = surplus_total_pp(duration(t))                          # noqa: F821
    if surplus != 0.0 and surplus_use() == "beitragsverrechnung":
        rebate = rebate + surplus
    return rebate


def surplus_risk_base_pp(y):
    """The base of the risk surplus of policy year y, per policy: the first-order risk
    premium, the sum at risk times the first-order death rate,
    ``(benefit_pp(12 y) - res_pp_at(y + 1, "BEF_PREM")) x mort_rate_tariff(12 y, "res")``.

    The sum at risk is the sum insured of the year less the first-order *Deckungskapital* at
    its end, on the bases of the reserve, whose death rate the rate is.  RLV allocates by
    policy year, the year of the annual tariff, so the core's period is y.

    Override reason: the risk result of a term assurance arises on the first-order risk
    premium, products/risikolebensversicherung/technical-notes.md:514
    """
    return ((benefit_pp(12 * y) - res_pp_at(y + 1, "BEF_PREM"))
            * mort_rate_tariff(12 * y, "res"))                       # noqa: F821


def surplus_cost_base_pp(y):
    """The base of the cost surplus of policy year y, per policy: the costs of the tariff in
    the year, the premium loading ``beta`` on the *Bruttobeitrag* of a premium-paying year
    and the loading ``gamma`` on the sum insured of every year,
    ``load_admin_prem_inst x prem_gross_level_pp_mth(12 y) + load_admin_sum_ann x
    benefit_pp(12 y)``, on the bases of the premium; the acquisition loading, struck once at
    issue, is no cost of a year.

    Override reason: the cost result of a term assurance arises on the costs the tariff
    loads, products/risikolebensversicherung/technical-notes.md:708
    """
    prem = prem_gross_level_pp_mth(12 * y) if y < prem_term() else 0.0   # noqa: F821
    return (load_admin_prem_eff("prem") * prem                       # noqa: F821
            + param_basis("prem", "load_admin_sum_ann") * benefit_pp(12 * y))   # noqa: F821


def prem_paid_pp(t):
    """P(t): the **annual** *Zahlbeitrag* per in-force policy — what the customer is billed.

    ``prem_pp(t) - prem_rebate_pp(t)``, formed as the difference so that the split
    identity is true by construction rather than by coincidence.  **Not guaranteed**:
    § 153 VVG confers an entitlement to participate in surplus, not to a level, and a
    reduction of the declaration raises this toward the *Bruttobeitrag* with no procedure
    and no remedy.

    The annual bill, and so the quantity :func:`shock_lapse_factor` compares between
    consecutive renewals.  The stream inside :func:`net_cf` is :func:`prem_inst_pp`,
    collected on the *Zahlweise*'s own cycle.
    """
    return prem_pp(t) - prem_rebate_pp(t)


def prem_charged_inst_pp(t):
    """The *Bruttobeitrag* instalment falling due in month t, or zero.

    ``prem_pp(t) / instalments_mth(t)``, the instalments of the frequency in force in month t, where :func:`prem_due` makes one due.  The
    instalments of a policy year therefore sum to exactly that year's annual
    *Bruttobeitrag*, the *Ratenzahlungszuschlag* included: ``phi`` is a multiplier on the
    annual amount and dividing the loaded amount into instalments is what the surcharge
    prices.  Loading each instalment again, or dividing and then loading, charges it
    twice.
    """
    return prem_pp(t) / instalments_mth(t) if prem_due(t) else 0.0   # noqa: F821


def prem_rebate_inst_pp(t):
    """The *Beitragsverrechnung* netted off the instalment falling due in month t, or zero.

    ``prem_rebate_pp(t) / instalments_mth(t)`` where one is due.  The declaration is an annual
    one and the rebate an annual amount; what reaches a bill is its share of that bill,
    which is why this divides by the same ``instalments_mth(t)`` as the gross.
    """
    return prem_rebate_pp(t) / instalments_mth(t) if prem_due(t) else 0.0  # noqa: F821


def deferral_stock_init_pp():
    """The deferred premiums per policy at the valuation date: the column ``deferred_prem_pp_init``.

    Override reason: the core's hook is 0.0, no stock; this product computes the *Stundung*, so
    the stock of the valuation date is the model point's own value.
    """
    return float(model_point()["deferred_prem_pp_init"])             # noqa: F821


def deferral_due_inst_pp(t):
    """The *Zahlbeitrag* instalment that falls due in month t and does not flow in the deferral
    or in a pause that is repaid (:func:`deferral_from_pause`).

    Override reason: the core's hook is 0.0; this product knows the premium of the instalment,
    ``(prem_pp(t) - prem_rebate_pp(t)) / instalments_mth(t)``, in a month of the premium term in
    which an instalment is due and the state is ``deferred``, or ``paused`` where the pause is
    settled as a deferral; 0.0 in every other month.
    """
    if not in_prem_term(t) or not is_instalment_due(t):              # noqa: F821
        return 0.0
    if is_prem_deferred(t) or (is_prem_paused(t) and deferral_from_pause()):  # noqa: F821
        return (prem_pp(t) - prem_rebate_pp(t)) / instalments_mth(t)  # noqa: F821
    return 0.0


def deferral_from_pause():
    """Whether a premium pause is settled like an interest-free deferral: where
    :func:`pause_effect` is ``premium``, else ``False``.

    Override reason: the core's hook is ``False``; a pause whose ``pause_effect`` is ``premium``
    leaves the sum in force and the premium payable after it, so the instalments of the pause
    are paid back after it, without interest, over :func:`deferral_pause_repay_months`. The
    state ``paused`` then feeds the deferral stock. Every other value of the column, and every
    point that is not ``paused``, changes nothing.
    """
    return pause_effect() == "premium"                               # noqa: F821


def deferral_pause_repay_months():
    """The months over which a pause settled as a deferral is repaid: the months from the end of
    the pause to the end of the premium term, ``prem_term_m() - duration_m_init() -
    pause_m_left()``, at least 1.

    Override reason: the core's hook is 1; the premium term of this product ends the repayment,
    so the stock is repaid in equal monthly amounts over the rest of the *Beitragszahlungsdauer*.
    Read only where :func:`deferral_from_pause` holds and the state is ``paused``.
    """
    return max(prem_term_m() - duration_m_init() - pause_m_left(), 1)  # noqa: F821


def prem_inst_pp(t):
    """P_inst(t): the *Zahlbeitrag* instalment actually collected per policy in month t.

    ``prem_charged_inst_pp(t) - prem_rebate_inst_pp(t)``, formed as the difference so that
    the split identity holds instalment by instalment as well as year by year.  An annual
    payer therefore collects the whole 675,70 € of the anchor cell in the first month of
    each policy year and nothing in the other eleven; model point 4 is the contrast,
    twelve instalments on a `monthly` *Zahlweise*.

    **This is the one place the finer grid changes an answer rather than its resolution.**
    On a fractionated point the instalments after the first are collected on a block that
    has already lost lives, so the premium-cessation rule finally bites where an annual
    grid could not express it — and the *Ratenzahlungszuschlag* is at last charging for
    something the model does.

    Override reason: the *Zahlbeitrag* instalment is the gross instalment less the rebate,
    products/risikolebensversicherung/technical-notes.md:828
    """
    return prem_charged_inst_pp(t) - prem_rebate_inst_pp(t)


# ==========================================================================
# The first-order Deckungskapital — a pricing diagnostic, not a provision


def res_pp_at(y, timing):
    """The first-order **net** *Deckungskapital* per policy at **policy year** y, prospectively.

    ``"BEF_PREM"``
        before the year's premium: ``sum_{u>=y} v^(u-y+1) (p1(u)/p1(y)) q1(u) B(u)``
        over ``u = y .. n - 1``, less ``Gn sum_{u=y..k-1} v^(u-y) (p1(u)/p1(y))``.

    ``"AFT_PREM"``
        the same plus ``Gn`` where a premium is due in policy year ``y``.

    The argument is a **policy year and not a month**, like the equivalence it belongs to:
    a first-order *Deckungskapital* is struck on the tariff's annual bases, and the annual
    Thiele recursion :func:`check_res_roll_fwd_resid` asserts is the statement the German
    literature makes of it.  A monthly reserve would be a different quantity built on a
    monthly *Rechnungszins* this contract does not have.  :func:`result_pols` publishes it
    against the policy year of each month, so it is flat across that year's twelve rows.

    Zero at ``y = 0`` by the equivalence, zero at ``y = n`` by exhaustion, and strictly
    positive in between — on the anchor cell it peaks at 4 557,39 €, 1,5 % of the sum
    insured, at ``y = 15``.  **That it exists at all is the point.**  An RLV has no
    *Sparanteil* in the endowment's sense, but a level premium charged against a rising
    death rate necessarily overcharges early and undercharges late, and the difference has
    to be held.  Concluding "no *Sparanteil*, therefore no reserve" is wrong, and a model
    built on it fails :func:`check_res_roll_fwd`.

    **It is a pricing diagnostic and not a balance-sheet provision.**  It is net, it is not
    *gezillmert*, it is not floored at zero, it enters no cash flow, and nothing in this
    library discounts a published cash flow.  The statutory *Deckungsrückstellung* of
    HGB § 341f, the *Zinszusatzreserve* and the Solvency II best estimate are cited in the
    technical notes and computed nowhere.
    """
    if timing == "AFT_PREM":
        return res_pp_at(y, "BEF_PREM") + (prem_net_level_pp("res") if y < prem_term()
                                           else 0.0)
    if timing != "BEF_PREM":
        raise ValueError("invalid timing")
    if y >= proj_len_y():
        return 0.0
    p_y = pols_tariff(y, "res")
    claims_pv = sum(
        disc_factor(u - y + 1, "res") * (pols_tariff(u, "res") / p_y)
        * mort_rate_tariff(12 * u, "res") * benefit_paying_pp(12 * u)
        for u in range(y, proj_len_y()))
    prem_pv = prem_net_level_pp("res") * sum(
        disc_factor(u - y, "res") * (pols_tariff(u, "res") / p_y)
        for u in range(y, prem_term()))
    return claims_pv - prem_pv


def res_zill_pp_at(y, timing):
    """The *gezillmerte* companion of :func:`res_pp_at`: less the unamortised Zillmer balance.

    ``res_pp_at(y, timing) - z k G x [ sum_{u=y..k-1} v^(u-y) (p1(u)/p1(y)) ] / ae``, so it
    is exactly ``-z k G`` at ``y = 0`` — **negative from the first day** — and back to zero
    at expiry.  That is what *Zillmerung* looks like on a contract with almost no reserve:
    the cap is 25 permille of the *Beitragssumme*, which for a twenty-five-year contract is
    twenty-five times the annual premium and therefore large relative to a reserve that
    peaks at a low single-digit percentage of the sum insured.  A **policy-year** quantity,
    like the reserve it adjusts.

    Whether a negative individual reserve must be floored at zero for balance-sheet
    purposes — the *Nullstellung* question — was **not established**, and because this
    model publishes no balance-sheet reserve the question does not reach its cash flows.
    """
    p_y = pols_tariff(y, "res") if y < proj_len_y() else 1.0
    remaining = sum(disc_factor(u - y, "res") * (pols_tariff(u, "res") / p_y)
                    for u in range(max(y, 0), prem_term()))
    zill = (acq_load_rate("res") * prem_term()                       # noqa: F821
            * prem_gross_level_pp()
            * remaining / tariff_annuity("res"))
    return res_pp_at(y, timing) - zill


def res_prem_paying_pp(t):
    """The reserve premium of the paying contract in month t: the net premium
    ``prem_net_level_pp("res")`` in the first month of each premium-paying policy year, 0.0
    in every other month.

    The premium :func:`res_pp_at` subtracts, once a year at its start.
    """
    if duration_mth(t) % 12 != 0 or duration(t) >= prem_term():
        return 0.0
    return prem_net_level_pp("res")


def res_prem_pp(t):
    """The reserve premium in month t: :func:`res_prem_paying_pp`, 0.0 in a month free of
    premium (:func:`is_pup_mth`), and from :func:`reinstate_t` on, in a month with a net
    premium, that premium plus the extra premium :func:`reinstate_prem_add_pp`.

    So the core's reserve on the month grid (:func:`res_tariff_pp`) is this
    *Deckungskapital*, and from the *Beitragsfreistellung* on that of the paid-up contract.

    Override reason: the net Deckungskapital stands on the net premium, due at the start of
    each premium-paying policy year, products/risikolebensversicherung/technical-notes.md:82
    """
    if is_pup_mth(t):
        return 0.0
    if t == reinstate_t() and reinstate_stub_share() > 0.0:
        return reinstate_stub_share() * (prem_net_level_pp("res") + reinstate_prem_add_pp())
    premium = res_prem_paying_pp(t)
    if reinstate_start_mth() >= 0 and t >= reinstate_t() and premium != 0.0:
        return premium + reinstate_prem_add_pp()
    return premium


def res_death_pp(t):
    """The death benefit of the reserve in month t, the scheduled sum of its policy year
    ``benefit_pp(12 duration(t))``, without the § 161 VVG substitution, as :func:`res_pp_at`
    pays it.

    The sum of the paying contract, :func:`benefit_paying_pp`; in a month free of premium
    (:func:`is_pup_mth`) the paid-up sum :func:`pup_sum_pp` times the factor of the plan of
    the policy year.

    Override reason: the reserve pays the scheduled sum insured of the policy year,
    products/risikolebensversicherung/technical-notes.md:82
    """
    if is_pup_mth(t):
        return pup_sum_pp() * benefit_factor(12 * duration(t))
    end = pause_benefit_end_mth()
    if end >= 0 and duration_mth(t) >= end:                          # noqa: F821
        return max(0.0, benefit_paying_pp(12 * duration(t))          # noqa: F821
                   - pause_sum_cut_pp() * benefit_factor(12 * duration(t)))  # noqa: F821
    return benefit_paying_pp(12 * duration(t))                       # noqa: F821


def res_survival_pp(t):
    """The amount the reserve carries at the end of the month before an agreed
    *Beitragsfreistellung*, per policy that stays in force: the deduction.

    In month ``pup_start_t() - 1``, :func:`pup_reserve_pp` less :func:`pup_sum_pp` times
    :func:`pup_unit_value`, the reserve the paid-up contract lacks against the paying one in
    its first month (the share ``charge_surr_av_once``, the amount and the arrears set off;
    where the sum is 0.0 the whole reserve of the paying contract); 0.0 in every other month,
    and wherever :func:`pup_start_t` is not after ``t_start()`` or not before ``proj_len()``:
    on a point without a *Beitragsfreistellung* and on one ``paid_up`` at the valuation date.
    It is no payment: it stands only in the flows of the reserve, so that the reserve before
    the month of the *Beitragsfreistellung* is that of the paying contract and the deduction
    acts from that month on.

    Override reason: the reserve of the paying contract runs up to the month of the
    *Beitragsfreistellung* and drops by the deduction there,
    products/risikolebensversicherung/technical-notes.md, section "The paid-up contract"
    """
    start = pup_start_t()
    if start <= t_start() or start >= proj_len() or t != start - 1:  # noqa: F821
        return 0.0
    return pup_reserve_pp() - pup_sum_pp() * pup_unit_value()


# ==========================================================================
# The paid-up contract


def pup_start_mth():
    """The completed policy months from which the agreed *Beitragsfreistellung* holds; -1, none.

    The policy month of the model point's ``pup_m`` itself, ``pup_m() - 1``, the core's
    ``pup_m()`` counted from 1, on the scale of the core's ``duration_mth``: from that month on
    the contract is ``paid_up`` (the core's ``prem_status_mth``), pays no premium and insures
    the paid-up sum :func:`pup_sum_pp`.  -1 where the point agrees none, ``pup_m`` 0, as on
    every shipped point.

    Override reason: RLV computes the agreed Beitragsfreistellung of the model point from the
    policy month it names on, docs/core.md
    """
    if event_is_set(pup_m()):                                        # noqa: F821
        return pup_m() - 1                                           # noqa: F821
    return -1


def arrears_paid_up_m():
    """The months from the valuation date after which a contract in arrears turns ``paid_up``:
    the item ``arrears_m_to_paid_up`` of the tariff type, 2.

    Override reason: the core's hook is -1, the state holds over the frame; RLV's insurer
    terminates after the *Mahnung* and the contract becomes free of premium
    (sections 166 and 165 VVG), the period a *Setzung* of the tariff type, docs/core.md
    """
    return int(param("arrears_m_to_paid_up"))                        # noqa: F821


def arrears_stock_init_pp():
    """The arrears per contract at the valuation date, the instalments due and not paid: the
    column ``arrears_pp_init``.

    Override reason: the core's hook is 0.0, no arrears; this product carries the column, and
    the arrears of the valuation date are set off at the *Beitragsfreistellung* in full, before
    the *Beitragsverrechnung*, products/risikolebensversicherung/technical-notes.md, section
    "The paid-up contract"
    """
    return float(model_point()["arrears_pp_init"])                   # noqa: F821


def arrears_due_inst_pp(t):
    """The instalment per contract that falls due in month t and is not paid in the state
    ``arrears``: the gross instalment ``prem_gross_level_pp_mth(start) prem_freq_load_mth(start)``
    of the policy year of month t, over ``instalments_mth(t)``, in a month of the premium term
    in which an instalment is due and the state is ``arrears``; 0.0 in every other month.

    The annual premium is read at the start of the policy year, not from :func:`prem_pp`, which
    is 0 in the arrears; the set-off is of the instalments as they are owed.

    Override reason: the core's hook is 0.0; this product knows the premium of the instalment
    the arrears would have paid, products/risikolebensversicherung/technical-notes.md, section
    "The paid-up contract"
    """
    if in_prem_term(t) and is_instalment_due(t) and is_prem_arrears(t):  # noqa: F821
        start = prem_year_start_mth(t)
        return (prem_gross_level_pp_mth(start) * prem_freq_load_mth(start)  # noqa: F821
                / instalments_mth(t))                                # noqa: F821
    return 0.0


def pup_start_t():
    """The month of the frame of the *Beitragsfreistellung*; -1, none.

    The core's ``prem_free_start_mth()``, the completed policy months from which the contract
    is free of premium, not before the valuation month (a state of the valuation date has no
    past), as a month of the frame; -1 where it is -1, on every shipped point.
    """
    start = prem_free_start_mth()                                    # noqa: F821
    if start < 0:
        return -1
    return max(start, duration_m_init()) - clock_offset_mth()        # noqa: F821


def is_pup_mth(t):
    """Whether month t is free of premium: at or after :func:`pup_start_t`, where that is 0
    or more, and before :func:`reinstate_t`, where there is one.  The reinstatement is asked
    through the hook :func:`reinstate_start_mth`, which the state of the month follows, so that
    the hook at -1 leaves the contract paid-up in every cell."""
    start = pup_start_t()
    return 0 <= start <= t and (reinstate_start_mth() < 0 or t < reinstate_t())


def res_paying_values():
    """The first-order reserve of the paying contract per policy, at the start of each month
    ``t_start() .. proj_len() - 1`` before its payments, a tuple indexed by ``t - t_start()``.

    The recursion of the core's reserve on the flows of the paying contract,
    ``V(t) = -P(t) + v (q(t) B(t) + (1 - q(t)) V(t + 1))``, ``V(proj_len()) = 0``: the reserve
    premium :func:`res_prem_paying_pp`, the sum of the paying contract of the policy year
    :func:`benefit_paying_pp`, the death probability of the reserve :func:`res_mort_mth` and
    the monthly discount at the interest of the purpose ``res``.  The reserve that buys the
    paid-up sum: it reads no cell of the paid-up contract.
    """
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    values = []
    value = 0.0
    for t in range(proj_len() - 1, t_start() - 1, -1):               # noqa: F821
        q = res_mort_mth(t)
        value = (v * (q * benefit_paying_pp(12 * duration(t)) + (1.0 - q) * value)  # noqa: F821
                 - res_prem_paying_pp(t))
        values.append(value)
    values.reverse()
    return tuple(values)


def pup_reserve_pp():
    """The reserve of the paying contract at the start of the month of the
    *Beitragsfreistellung*, :func:`res_paying_values` at :func:`pup_start_t`; 0.0 where there
    is none in the frame."""
    start = pup_start_t()
    if start < t_start() or start >= proj_len():                     # noqa: F821
        return 0.0
    return res_paying_values()[start - t_start()]                    # noqa: F821


def pup_unit_value():
    """The first-order value at the start of the month of the *Beitragsfreistellung* of the
    death benefit per 1 EUR of sum on the course of the plan.

    The death benefit of the policy year ``benefit_factor(12 duration(t))``, the factor of the
    plan of its first month, at the death probability of the reserve :func:`res_mort_mth`,
    discounted monthly at the interest of the purpose ``res``, without premium, to the end
    of the frame; 0.0 where there is no *Beitragsfreistellung* in the frame.
    """
    start = pup_start_t()
    if start < t_start() or start >= proj_len():                     # noqa: F821
        return 0.0
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    value = 0.0
    for t in range(proj_len() - 1, start - 1, -1):                   # noqa: F821
        q = res_mort_mth(t)
        value = v * (q * benefit_factor(12 * duration(t)) + (1.0 - q) * value)  # noqa: F821
    return value


def reinstate_t():
    """The month of the frame from which the contract pays premium again after its
    *Beitragsfreistellung*, the *Wiederinkraftsetzung*; -1, none.

    -1 where there is no *Beitragsfreistellung* in the frame (:func:`pup_start_t` below 0) or
    ``reinstate_m`` does not act (``event_acts(reinstate_m())`` false: 0, never, or a month
    before the valuation date); else ``event_t(reinstate_m())`` where that month is later than
    :func:`pup_start_t` and before ``proj_len()``, otherwise -1.  The conditions of the
    reinstatement (periods, health, the number of earlier ones) are not tested: the event of
    the model point is agreed and admissible.
    """
    if pup_start_t() < 0 or not event_acts(reinstate_m()):           # noqa: F821
        return -1
    month = event_t(reinstate_m())                                   # noqa: F821
    if pup_start_t() < month < proj_len():                           # noqa: F821
        return month
    return -1


def reinstate_start_mth():
    """The completed policy months from which a premium-free contract pays premium again:
    ``duration_mth(reinstate_t())`` where :func:`reinstate_t` is 0 or more; -1, never.

    Override reason: RLV computes the agreed reinstatement of the model point from the policy
    month it names on, docs/core.md, section "The status and the phases"
    """
    if reinstate_t() >= 0:
        return duration_mth(reinstate_t())                           # noqa: F821
    return -1


def reinstate_stub_share():
    """The share of an annual premium that falls due in the stub year of the reinstatement, the
    policy year of :func:`reinstate_t` from that month on: the months ``t`` from
    :func:`reinstate_t` to before ``min(prem_year_start_mth(reinstate_t()) + 12, proj_len())`` in
    which ``is_instalment_due(t)`` and ``in_prem_term(t)`` hold, over
    ``instalments_mth(reinstate_t())``.

    0.0 where :func:`reinstate_t` is below 0, is the first month of its policy year or lies
    outside the *Beitragszahlungsdauer*; so on a contract without reinstatement, with one on an
    anniversary and with an annual *Zahlweise* (no instalment is due in the stub year), where the
    premium flows again from the next main due date.
    """
    start = reinstate_t()
    if start < 0 or start == prem_year_start_mth(start) or not in_prem_term(start):  # noqa: F821
        return 0.0
    n = instalments_mth(start)                                       # noqa: F821
    if n <= 0:
        return 0.0
    end = min(prem_year_start_mth(start) + 12, proj_len())           # noqa: F821
    due = sum(1 for t in range(start, end) if is_instalment_due(t) and in_prem_term(t))  # noqa: F821
    return due / n


def reinstate_unit_value():
    """The first-order value at the start of month :func:`reinstate_t` of the death benefit per
    1 EUR of sum on the course of the plan, as :func:`pup_unit_value` but from that month: the
    factor ``benefit_factor(12 duration(t))``, the death probability of the reserve
    :func:`res_mort_mth`, discounted monthly at ``int_rate("res")``, without premium, to the end
    of the frame; 0.0 where :func:`reinstate_t` is below 0."""
    start = reinstate_t()
    if start < 0:
        return 0.0
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    value = 0.0
    for t in range(proj_len() - 1, start - 1, -1):                   # noqa: F821
        q = res_mort_mth(t)
        value = v * (q * benefit_factor(12 * duration(t)) + (1.0 - q) * value)  # noqa: F821
    return value


def reinstate_prem_annuity():
    """The first-order value at the start of month :func:`reinstate_t` of 1 EUR of net premium
    in each month from then on in which :func:`res_prem_paying_pp` is not 0.0, on the survival
    of the bases of the reserve and the discount of :func:`reinstate_unit_value`, taken
    backwards from the end of the frame, plus :func:`reinstate_stub_share`, the premium of the
    stub year, which counts as paid in month :func:`reinstate_t`; 0.0 where :func:`reinstate_t`
    is below 0."""
    start = reinstate_t()
    if start < 0:
        return 0.0
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    value = 0.0
    for t in range(proj_len() - 1, start - 1, -1):                   # noqa: F821
        value = ((1.0 if res_prem_paying_pp(t) != 0.0 else 0.0)
                 + v * (1.0 - res_mort_mth(t)) * value)
    return value + reinstate_stub_share()


def reinstate_prem_add_pp():
    """The extra premium per year and policy of the reinstated contract: the reserve the paid-up
    contract lacks against the paying one at :func:`reinstate_t`, :func:`res_paying_values` there
    less :func:`pup_sum_pp` times :func:`reinstate_unit_value`, not below 0.0, over
    :func:`reinstate_prem_annuity`; 0.0 where :func:`reinstate_t` is below 0 or the annuity is
    not above 0.0.

    The extra premium is a net premium and carries no loading.  The premium of the contract
    before it stays; the extra premium comes on top, so the reserve of the month of the
    reinstatement is the paid-up sum times the value per 1 EUR, the reserve of the paid-up
    contract.

    Where :func:`reinstate_stub_share` is above 0.0 the gap is also less that share of the net
    premium ``prem_net_level_pp("res")``, paid in the stub year, and the annuity contains the
    share.
    """
    start = reinstate_t()
    if start < 0 or not reinstate_prem_annuity() > 0.0:
        return 0.0
    gap = (res_paying_values()[start - t_start()] - pup_sum_pp() * reinstate_unit_value()  # noqa: F821
           - reinstate_stub_share() * prem_net_level_pp("res"))      # noqa: F821
    return max(0.0, gap) / reinstate_prem_annuity()


def pause_effect():
    """What a premium pause reduces, from the model point's ``pause_effect`` column, as text;
    ``benefit``, the neutral value.

    The read cell of the column.  :func:`pause_benefit_end_mth` reads it: ``benefit`` and
    ``reserve`` lower the sum after the pause, every other value changes nothing here.
    """
    return str(model_point()["pause_effect"])                        # noqa: F821


def pause_benefit_end_mth():
    """The completed policy months at the end of a premium pause that lowers the benefit,
    ``duration_m_init() + pause_m_left()``; -1, the neutral value, where there is none.

    There is one where the contract is ``paused`` at the valuation date, the pause still runs
    (``pause_m_left() > 0``) and :func:`pause_effect` is ``benefit`` or ``reserve``; in this
    product the two are the same calculation.  The state is read at the valuation date,
    :func:`prem_status`, because :func:`is_prem_paused` of the first month holds exactly then.
    """
    if (is_prem_paused(t_start())                                    # noqa: F821
            and pause_m_left() > 0                                   # noqa: F821
            and pause_effect() in ("benefit", "reserve")):
        return duration_m_init() + pause_m_left()                    # noqa: F821
    return -1


def pause_missed_pp():
    """The instalments of the pause months from the valuation date, without interest, per
    policy; 0.0 where :func:`pause_benefit_end_mth` is -1.

    The sum over the months ``t_start()`` to ``t_start() + pause_m_left() - 1``, in which
    :func:`in_prem_term` and :func:`is_instalment_due` hold, of the instalment of the month,
    ``(prem_pp(t) - prem_rebate_pp(t)) / instalments_mth(t)``.
    """
    if pause_benefit_end_mth() < 0:
        return 0.0
    total = 0.0
    for t in range(t_start(), t_start() + pause_m_left()):           # noqa: F821
        if in_prem_term(t) and is_instalment_due(t):                 # noqa: F821
            total += (prem_pp(t) - prem_rebate_pp(t)) / instalments_mth(t)  # noqa: F821
    return total


def pause_unit_value():
    """The first-order value of the death benefit per 1 EUR of sum on the course of the plan
    at the start of the month after the pause, ``t_start() + pause_m_left()``.

    Computed as :func:`pup_unit_value`, from that month instead of :func:`pup_start_t`;
    0.0 where :func:`pause_benefit_end_mth` is -1 or the month is not before ``proj_len()``.
    """
    if pause_benefit_end_mth() < 0:
        return 0.0
    start = t_start() + pause_m_left()                               # noqa: F821
    if start >= proj_len():                                          # noqa: F821
        return 0.0
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    value = 0.0
    for t in range(proj_len() - 1, start - 1, -1):                   # noqa: F821
        q = res_mort_mth(t)
        value = v * (q * benefit_factor(12 * duration(t)) + (1.0 - q) * value)  # noqa: F821
    return value


def pause_sum_cut_pp():
    """The cut of the sum after the pause, in euros of sum on the course of the plan:
    :func:`pause_missed_pp` over :func:`pause_unit_value`; 0.0 where the value is not above 0.

    Premium and benefit are equivalent again from the end of the pause: the missed instalments
    are not paid later, the premium stays, the sum falls by what they would have bought.
    """
    unit = pause_unit_value()
    if not unit > 0.0:
        return 0.0
    return pause_missed_pp() / unit


def pup_deduction_pp():
    """The deduction from the reserve at the *Beitragsfreistellung*, per policy: the euro
    amount ``pup_deduction_pp`` of the tariff type plus the share ``charge_surr_av_once`` of
    the tariff type times :func:`pup_reserve_pp`, the reserve at the start of the
    *Beitragsfreistellung*, plus :func:`arrears_setoff_pp`, the arrears set off at the
    conversion; 0.0, the neutral value, on a point without one, where the reserve is 0.0, the
    amount is 0.0 and no arrears are set off.

    The share is 40 % of the reserve; the paid-up sum buys the rest, see :func:`pup_sum_pp`.
    The deduction is no payment: it leaves the payment flows and lowers the reserve that a
    later surrender value reads.

    The arrears of a contract that becomes paid-up are set off against the sum the reserve
    buys, in full before the *Beitragsverrechnung*, as the Kapitallebensversicherung does
    (§ 165 Abs. 3 VVG), see products/risikolebensversicherung/technical-notes.md, section
    "The paid-up contract".
    """
    return (param("pup_deduction_pp")                                # noqa: F821
            + param("charge_surr_av_once") * pup_reserve_pp()        # noqa: F821
            + arrears_setoff_pp())                                   # noqa: F821


def pup_min_sum():
    """The minimum paid-up sum, the item ``pup_min_sum`` of the tariff type, compared with
    :func:`pup_sum_pp`; 0.0, the neutral value: no minimum."""
    return param("pup_min_sum")                                      # noqa: F821


def paid_up_si_init():
    """The paid-up sum insured per policy at the valuation date, in euros, from the column
    ``paid_up_si_init`` of the model point.

    Zero on every shipped point. Where the contract is ``paid_up`` at the valuation date and
    this sum is above zero, it is the paid-up sum the contract holds (:func:`pup_sum_pp`), a
    figure of the Bestandsführung that is not derivable from the conclusion data, so it is not
    re-derived from the reserve.
    """
    return float(model_point()["paid_up_si_init"])                   # noqa: F821


def pup_sum_pp():
    """The paid-up sum, the level of the sum of the paid-up contract on the course of the
    plan: the reserve less the deduction over the value per 1 EUR of sum,
    ``(pup_reserve_pp() - pup_deduction_pp()) / pup_unit_value()``.

    A contract that is ``paid_up`` at the valuation date, with a *Beitragsfreistellung* that
    starts at the valuation month, and with :func:`paid_up_si_init` above 0.0 carries that sum
    as its paid-up sum, the Bestandswert, which precedes the derivation from the reserve; the
    sum of its months is this times the factor of the plan as in the derived case.

    The sum of month t of the paid-up contract is this times the factor of the plan,
    ``benefit_factor(t)``.  0.0 where there is no *Beitragsfreistellung* in the frame, where
    the reserve less the deduction is not above 0 and where the value per 1 EUR is not above
    0.

    Override reason: the paid-up sum of a contract paid-up at the valuation date is the
    Bestandswert of the model point, not a figure derived from the reserve,
    products/risikolebensversicherung/technical-notes.md, section "The paid-up contract"
    """
    start = pup_start_t()
    if start < t_start() or start >= proj_len():                     # noqa: F821
        return 0.0
    if is_prem_paid_up(t_start()) and start == t_start() and paid_up_si_init() > 0.0:  # noqa: F821
        return paid_up_si_init()
    value = pup_reserve_pp() - pup_deduction_pp()
    unit = pup_unit_value()
    if value <= 0.0 or unit <= 0.0:
        return 0.0
    return value / unit


def pup_surrendered():
    """Whether the paid-up sum misses the minimum: a *Beitragsfreistellung* in the frame and
    ``pup_sum_pp() < pup_min_sum()``; never on the neutral minimum 0.0."""
    start = pup_start_t()
    if start < t_start() or start >= proj_len():                     # noqa: F821
        return False
    return pup_sum_pp() < pup_min_sum()


def pup_surrender_rate(t):
    """The rate of the surrender of a paid-up contract that misses the minimum in month t: 1.0
    in the month of the *Beitragsfreistellung*, 0.0 in every other."""
    return 1.0 if t == pup_start_t() else 0.0


def pup_surrender_pp(t):
    """The surrender value per policy of a paid-up contract that misses the minimum: the
    reserve less the deduction, not below 0.0."""
    return max(0.0, pup_reserve_pp() - pup_deduction_pp())


def exit_other_columns():
    """The further exits: the surrender of a paid-up contract that misses the minimum, where
    :func:`pup_surrendered`, ``("pup_surrender", pup_surrender_rate, pup_surrender_pp,
    "claims_surrender")``, and the agreed exchange into a capital-forming insurance, where
    ``event_acts(convert_m())``, ``("convert", convert_rate, convert_pp, "")``; ``()``, none,
    on every other point.

    The survivors of the month of the *Beitragsfreistellung* leave at its end with the
    surrender value, paid into the result column ``claims_surrender``. The survivors of the
    month of the exchange leave at its end without a payment, into no result column.

    Override reason: a paid-up term assurance below the minimum sum leaves with its reserve,
    and an agreed exchange is an exit that is no lapse, docs/core.md
    """
    out = ()
    if pup_surrendered():                                            # noqa: F821
        out = out + (("pup_surrender", pup_surrender_rate, pup_surrender_pp, "claims_surrender"),)
    if event_acts(convert_m()):                                      # noqa: F821
        out = out + (("convert", convert_rate, convert_pp, ""),)
    return out


def res_mort_mth(t):
    """The first-order death probability of the reserve, the core's annual tariff
    :func:`res_mort_tariff_mth`: the year's rate on the bases of ``res``, the *Risikozuschlag*
    and the two lives included, in its last month.

    Override reason: the reserve is struck on the tariff's annual first-order rate, the death
    benefit at the end of the policy year, products/risikolebensversicherung/technical-notes.md:82
    """
    return res_mort_tariff_mth(t)                                    # noqa: F821


def res_lapse_mth(t):
    """The lapse probability the *Zinszusatzreserve* reads, the product's monthly lapse rate
    :func:`lapse_rate_mth`; a lapse pays nothing, so the core's surrender value stays 0.0.

    Override reason: the term assurance carries a lapse rate, which § 5 DeckRV lets the
    Zinszusatzreserve read, products/risikolebensversicherung/technical-notes.md:77
    """
    return lapse_rate_mth(t)                                         # noqa: F821


# ==========================================================================
# Decrements


# ==========================================================================
# Cash flows


def benefit_death_pp(t):
    """The *Todesfallleistung* per death in period t, :func:`benefit_paid_pp`.

    Paid at the end of the period of death: the sum insured after the § 161 switch.  The
    only benefit that is ever non-zero.  The lapse and maturity benefits keep the core's
    neutral 0, so ``claims(t, "LAPSE")`` and ``claims(t, "MATURITY")`` are **zero, always**:
    § 169 Abs. 1 VVG confines the surrender-value duty to a life insurance whose insured
    event is certain to occur and a term assurance's is not, § 165's
    *Beitragsfreistellung* and § 166's paid-up conversion both collapse into the same nil
    through the minimum-benefit test, and a term contract pays nothing at expiry.  Both
    zeros are published as columns rather than dropped, and :func:`check_no_cash_value`
    asserts them on every model point.

    Where ``surplus_use = todesfallbonus`` the sum is raised by the share
    :func:`death_bonus_share`: ``benefit_paid_pp(t) (1 + share)``.  The bonus is not
    guaranteed; ``benefit_pp``, the premium, the reserve and the paid-up sum read the sum
    without it.  Everywhere else, and at a share of 0, it is ``benefit_paid_pp(t)``.

    Override reason: a death pays the sum insured after the § 161 switch,
    products/risikolebensversicherung/technical-notes.md:442
    """
    share = death_bonus_share()
    if share == 0.0:
        return benefit_paid_pp(t)
    return benefit_paid_pp(t) * (1.0 + share)


def death_bonus_share():
    """The declared *Todesfallbonus* as a share of the sum insured.

    ``0.0`` unless ``surplus_use = todesfallbonus``; then ``max(0, risk_bonus_pct)``,
    where the column holds the share and not a percentage: 0.5 is 50 %.  Simplest reading
    of the column, decision of the owner of 2026-12-08, although its documentation says
    "in per cent".
    """
    if surplus_use() != "todesfallbonus":
        return 0.0
    return max(0.0, float(model_point()["risk_bonus_pct"]))


def acq_cost_pp():
    """The total acquisition cost per policy, ``z k G`` — incurred **once, at issue**.

    25 permille of the *Beitragssumme*, the *Höchstzillmersatz* ceiling, of which
    ``comm_std_pp()`` is the standard initial *Abschlussprovision* and the remainder is other
    acquisition cost; a makler contract's commission (:func:`comm_init_pp`) is paid on top of
    it and does not change this total, which the premium equivalence still carries.  **A year-one outgo, not an annualised loading**: the tariff
    amortises it through the equivalence, the cash flow incurs it at issue, and that gap
    is the economic reason an early lapse hurts on a product with no surrender value to
    forfeit.  On an **in-force** model point it is sunk and is not incurred at all.  The
    loading of the premium paid out, so it reads the costs of the premium, ``prem``.

    On the direkt route and on a net tariff the one-off cost is ``acq_cost_bsum_direkt`` of
    the *Beitragssumme*, 5 per mille, without commission; it is an actual cost and not a
    loading, so the equivalence does not read it (:func:`acq_load_rate` is zero there). A net
    tariff keeps the 5 per mille of the non-commission part whatever its sales channel and
    generation, so the row serves both routes and no new row is added.
    """
    if direkt_route() or is_net_tariff():                            # noqa: F821
        return (param("acq_cost_bsum_direkt")                        # noqa: F821
                * prem_term() * prem_gross_level_pp())
    return (param_basis("prem", "load_acq_bsum_once")                # noqa: F821
            * prem_term() * prem_gross_level_pp())


def is_makler():
    """Whether the model point is sold through the *Vertriebsweg* Makler, ``sales_channel`` ``makler``.

    The switch of the initial commission of :func:`comm_init_pp`.  ``standard`` keeps the
    standard route; ``direkt`` pays no commission at all (:func:`comm_std_pp`).
    """
    return sales_channel() == "makler"                               # noqa: F821


def comm_std_pp():
    """The initial *Abschlussprovision* of the standard route, per policy: 20 permille of the *Beitragssumme*.

    ``comm_acq_bsum_once`` of the generation, ``c0 k G``.  The commission the *Abschlusskosten*
    without commission are struck with, :func:`expenses_acq`, whatever the sales channel: a
    makler contract's higher commission does not change the other acquisition cost.

    Zero on the direkt route, which pays no commission at all (:func:`direkt_route`), and on
    a net tariff, which pays no commission of either kind (``is_net_tariff()``).
    """
    if direkt_route() or is_net_tariff():                            # noqa: F821
        return 0.0
    return param("comm_acq_bsum_once") * prem_term() * prem_gross_level_pp()       # noqa: F821


def comm_init_pp():
    """The initial *Abschlussprovision* per policy, ``c0 k G``: 20 permille of the *Beitragssumme*.

    Published apart from the rest of the acquisition cost because :func:`result_cf` prints
    commission as its own column, and because the commission is the part that differs most
    between the German distribution channels — the direct writers' spread is wide precisely
    because no *Abschlussprovision* is paid to an intermediary, leaving more of the
    *Bruttobeitrag* available for *Beitragsverrechnung*.  **[std]**: no German scale is
    public.

    A makler contract (:func:`is_makler`) outside a net tariff pays 40 ‰ of the *Beitragssumme*
    in every generation, ``comm_acq_bsum_makler`` of *param_tariff_type.csv*, in place of the
    generation's ``comm_acq_bsum_once``.  A net tariff pays no commission at all
    (:func:`comm_std_pp` is zero there), and the makler rule does not apply to it.  Override reason: the makler's commission is its own rate,
    products/risikolebensversicherung/technical-notes.md, "Expenses and commission"
    """
    if is_makler() and not is_net_tariff():                          # noqa: F821
        return param("comm_acq_bsum_makler") * prem_term() * prem_gross_level_pp()   # noqa: F821
    return comm_std_pp()


def maint_pp(t):
    """Maintenance expense per in-force policy at the beginning of month t.

    ``gamma B(t) (1 + pi)^duration(t) / 12`` — sum-related administration, 0,30 permille
    of the sum insured a year and therefore **one twelfth of it a month**, expressed
    sum-related so it scales across the model point table — plus
    ``a x prem_inst_pp(t)``, collection cost at 3,0 % of the instalment **actually
    collected** in the month.  Both **[std]**; no German level is public.

    The two halves move differently on a monthly grid and both moves are the point.  The
    administration charge accrues a twelfth a month, so a policy that runs a full year
    carries the same annual charge as it did — but it is now borne by the in-force of
    **each month** rather than of the anniversary, which is what makes a decrementing
    block cost less.  The collection cost follows the *Zahlweise*: it is charged when a
    bill is collected, which on an annual payer is once a year and on a `monthly` one is
    twelve times, and that is what a collection cost is.

    The tariff loads 5,0 % of each *Bruttobeitrag* against a modelled collection cost of
    3,0 % of the *Zahlbeitrag*, and the gap is the ***Kostenüberschuss***.  On the direkt route
    the collection cost is ``expense_collect_prem_direkt``, 2,5 % of each premium paid, and the
    tariff loads 7,5 % (:func:`expense_collect_prem_rate`, :func:`load_admin_prem_eff`).
    The model does **not** return it: splitting the MindZV's *übriges Ergebnis* limb, whose minimum share
    is different, has no basis in the research corpus, so the cost result emerges in
    :func:`net_cf` and stays there.  That is a stated simplification —
    ``prem_rebate_inst_pp`` is invariant to ``expense_collect_prem_inst`` and
    ``comm_renew_prem_inst`` while ``net_cf`` is not — and not an oversight.  The gamma
    loading paid out is the premium's, so it reads the costs of the premium, ``prem``.
    """
    return (param_basis("prem", "load_admin_sum_ann")                # noqa: F821
            * benefit_pp(t) * inflation_factor(t) / 12.0
            + expense_collect_prem_rate() * prem_inst_pp(t))         # noqa: F821


def expenses_acq(t):
    """The acquisition cost net of the standard initial commission, at issue, or zero.

    The commission struck is :func:`comm_std_pp`, the standard route's, whatever the sales
    channel: the makler's higher commission is paid out in :func:`commissions` and does not
    lower the other acquisition cost, which stays at ``acq_cost_pp() − comm_std_pp()``.

    A single amount in month ``t = 0`` and only on new business — not an
    annualised loading and not a twelfth of one.  Commission is **not** in the expenses.  It
    is :func:`commissions`, its own column, and :func:`net_cf` subtracts the two separately
    — the opposite convention from ``frlib.TD_FR_S``, whose notes fold commission into the
    expense total.  The two libraries' columns look alike and do not mean the same thing,
    so the identity is written down in :func:`check_net_cf` rather than left to a reader's
    assumption.

    Override reason: the acquisition cost less the initial commission falls at issue on new
    business only, products/risikolebensversicherung/technical-notes.md:820
    """
    return (acq_cost_pp() - comm_std_pp()) if (t == 0 and is_new_business()) else 0.0


def expenses_maint(t):
    """Maintenance and collection on the opening in-force, ``maint_pp(t) x pols_if(t)``.

    Override reason: maintenance is a per-policy amount on the opening in-force,
    products/risikolebensversicherung/technical-notes.md:821
    """
    return maint_pp(t) * pols_if(t)


def expenses_claim(t):
    """The claim expense on the month's deaths, 250 € each **[std]**, ``expense_claim_pp_once`` of
    *param_tariff_type.csv*.

    Override reason: the claim expense is an amount per death claim,
    products/risikolebensversicherung/technical-notes.md:614
    """
    return param("expense_claim_pp_once") * pols_death(t)            # noqa: F821


def comm_init(t):
    """The initial *Abschlussprovision* at issue, :func:`comm_init_pp`, or zero **[std]**.

    In month ``t = 0`` and only on new business, ``is_new_business()``, because on an
    in-force point it is sunk.

    Override reason: the initial commission is the per-policy ``comm_pp`` at issue on new
    business, products/risikolebensversicherung/technical-notes.md:822
    """
    return comm_init_pp() if (t == 0 and is_new_business()) else 0.0


def comm_renew(t):
    """The *Bestandspflegeprovision*, 1,0 % of each *Zahlbeitrag* instalment **[std]**.

    From ``duration(t) >= 1``, which is policy year 2.  The **rate** is a policy-year rate
    and steps on the anniversary; the **base** is the instalment actually collected, so a
    fractionated payer earns the renewal commission in instalments too.  On an annual-mode
    point that reproduces the annual model's commission exactly, both the rate and the
    collection sitting on the anniversary.

    Zero on the direkt route, which pays no renewal commission either (:func:`direkt_route`),
    and on a net tariff, which pays no commission of either kind (``is_net_tariff()``).

    Override reason: the renewal commission is a rate on each *Zahlbeitrag* instalment from
    policy year 2, products/risikolebensversicherung/technical-notes.md:611
    """
    if direkt_route() or is_net_tariff():                            # noqa: F821
        return 0.0
    return (param("comm_renew_prem_inst") * prem_inst_pp(t) * pols_if(t)       # noqa: F821
            if duration(t) >= 1 else 0.0)


# ==========================================================================
# The published check_* identities


def check_net_cf_tol(t):
    """The tolerance of :func:`check_net_cf`: ``check_tol`` times the sum insured, at least 1.

    :func:`check_net_cf` is true when the cash flow statement reconciles in every projected
    period.

    No argument, one bool over all ``t``, the library-wide shape;
    :func:`check_net_cf_resid` gives the signed residual of the period that failed.  The
    tolerance scales with the sum insured, which is the largest number in the statement.

    Override reason: the statement is checked to check_tol relative to the sum insured,
    products/risikolebensversicherung/model.md:502
    """
    return param("check_tol") * max(sum_assured(), 1.0)                # noqa: F821


def check_pols_roll_fwd_resid(t):
    """The in-force roll-forward residual in month t; zero everywhere.

    ``pols_if(t) - pols_if(t+1) - pols_death(t) - pols_lapse(t) - pols_maturity(t)``.
    What it catches is a **misindexed recursion**: rolling forward with ``wm(t-1)`` or
    ``q2m(t+1)``, or leaving the expiry out of the roll-forward while still booking it as
    an exit.  In the last month ``pols_lapse`` is zero, ``pols_maturity`` carries the
    whole surviving cohort and ``pols_if(proj_len())`` is exactly zero, so the identity
    closes there too — and that it closes at ``proj_len() - 1`` with nothing left over is
    what lets :func:`result_cf` stop there.
    """
    resid = (pols_if(t) - pols_if(t + 1)
             - pols_death(t) - pols_lapse(t) - pols_maturity(t))
    if exit_other_columns():                                         # noqa: F821
        return resid - pols_exit_other(t)                            # noqa: F821
    return resid


def check_pols_roll_fwd():
    """True when the in-force roll-forward closes in every projected period.

    It also asserts the **closure identity** at the horizon: the three exits summed over
    the whole projection equal ``pols_if_init()``, so every policy the projection opens
    with leaves it through exactly one named door.  On the anchor cell that is
    0,03305608 deaths, 0,53554078 lapses and 0,43140314 expiries.
    """
    tol = roll_fwd_tol() * max(pols_if_init(), 1.0)                  # noqa: F821
    if not all(abs(check_pols_roll_fwd_resid(t)) <= tol
               for t in range(t_start(), proj_len())):
        return False
    exits = sum(pols_death(t) + pols_lapse(t) + pols_maturity(t)
                for t in range(t_start(), proj_len()))
    if exit_other_columns():                                         # noqa: F821
        exits = exits + sum(pols_exit_other(t)                       # noqa: F821
                            for t in range(t_start(), proj_len()))
    return abs(exits - pols_if_init()) <= tol


def check_prem_split_resid(t):
    """The premium-split residual in month t: ``Brutto - Zahl - Verrechnung``; zero.

    **The product's signature identity.**  The German term premium is two numbers and a
    difference — a guaranteed *Bruttobeitrag*, a billed *Zahlbeitrag* and the declared
    *Beitragsverrechnung* between them — and every consumer document, every comparison
    test and every rating criterion turns on the gap.  The residual is zero by
    construction, :func:`prem_inst_pp` being formed as the difference; what
    :func:`check_prem_split` adds on top is the **domain**, which is not.

    Struck on the **instalments**, which is what the cash flow statement publishes: an
    identity asserted on the annual amounts alone would not see a *Zahlweise* that
    fractionates the gross and the rebate on different cycles.
    """
    return (prem_charged_inst_pp(t) - prem_inst_pp(t)
            - prem_rebate_inst_pp(t))


def check_prem_split():
    """True when the premium splits, and stays inside its domain, at every ``t``.

    Beyond the residual: in a month where an instalment is due inside the paying term the
    rebate must be non-negative and strictly below the gross instalment — a
    *Beitragsverrechnung* that reached the whole premium would make the contract free,
    which ``v_max`` exists to prevent — and in every other month all three instalments
    must be exactly zero, which is what stops a model running the premium past the
    *Beitragszahlungsdauer* on model point 6 or collecting outside the *Zahlweise*'s own
    cycle.  The annual amounts must close the same way, so both are asserted.

    The identity holds at every *Zahlweise*, because the *Ratenzahlungszuschlag*
    multiplies the annual billed amount once and the division into instalments is applied
    to all three terms alike.
    """
    tol = param("check_tol") * max(sum_assured(), 1.0)                 # noqa: F821
    for t in range(t_start(), proj_len()):
        if abs(check_prem_split_resid(t)) > tol:
            return False
        if abs(prem_pp(t) - prem_paid_pp(t) - prem_rebate_pp(t)) > tol:
            return False
        if prem_due(t):
            if not (0.0 <= prem_rebate_inst_pp(t) < prem_charged_inst_pp(t)):
                return False
        elif not (prem_charged_inst_pp(t) == prem_rebate_inst_pp(t)
                  == prem_inst_pp(t) == 0.0):
            return False
    return True


def check_res_roll_fwd_resid(y):
    """The Thiele residual of the first-order *Deckungskapital* in **policy year** y; zero.

    ``( res_pp_at(y,"BEF_PREM") + Gn 1{y<k} ) (1 + i)
    - q1(y) B(y) - (1 - q1(y)) res_pp_at(y+1,"BEF_PREM")``, the annual rate and the sum
    insured read at that policy year's opening month ``12 y``.

    An **annual** recursion on an annual reserve, and it stays one on the monthly grid:
    the *Rechnungszins* is an annual rate and the reserve is struck against it.  The
    reserve is built **prospectively** and the recursion rolls it **forward**, so the two
    agree only if the survivorship, the discounting and the premium term are all indexed
    consistently.  It is checked from ``y = 0`` on every model point, including an
    in-force one whose cash flows start later: the reserve is a tariff quantity and the
    tariff was struck at issue.
    """
    lhs = (res_pp_at(y, "AFT_PREM")) * (1.0 + int_rate("res"))       # noqa: F821
    q1 = mort_rate_tariff(12 * y, "res")
    rhs = (q1 * benefit_paying_pp(12 * y)
           + (1.0 - q1) * res_pp_at(y + 1, "BEF_PREM"))
    return lhs - rhs


def check_res_roll_fwd():
    """True when the reserve rolls forward, opens at zero and closes at zero.

    ``res_pp_at(0, "BEF_PREM") = 0`` is the premium equivalence restated, and
    ``res_pp_at(n, "BEF_PREM") = 0`` is exhaustion: the *Deckungskapital* of a term
    contract is fully consumed by expiry.  Between them the Thiele recursion must hold in
    every policy year.  This is the check that catches the product's characteristic
    modelling error — concluding from the absence of a *Sparanteil* that there is no
    reserve, and building a projection that cannot close.
    """
    tol = param("check_tol") * max(sum_assured(), 1.0)                 # noqa: F821
    if abs(res_pp_at(0, "BEF_PREM")) > tol:
        return False
    if abs(res_pp_at(proj_len_y(), "BEF_PREM")) > tol:
        return False
    return all(abs(check_res_roll_fwd_resid(y)) <= tol
               for y in range(proj_len_y()))


def check_no_cash_value_resid(t):
    """The non-death benefit residual: ``claims(t,"LAPSE") + claims(t,"MATURITY")``; zero.

    **Trivially zero by construction**, because both kinds return a literal zero.  It is
    published because the zero is a statutory and contractual fact rather than a modelling
    choice — there is no *Rückkaufswert*, no *beitragsfreie Versicherungssumme* worth
    having and no *Erlebensfallleistung* — and because the failure it guards against is not
    an arithmetic slip but an import: a reader arriving from an endowment or a US model
    with cash surrender values wires a surrender scale into the lapse decrement, and every
    total in the frame still looks plausible.  A named check that must stay at zero makes
    that edit fail loudly.

    Beside them the surrender value of a paid-up contract that misses the minimum,
    :func:`claims_surrender`.
    """
    return claims(t, "LAPSE") + claims(t, "MATURITY") + claims_surrender(t)


def check_no_cash_value():
    """True when a lapse and an expiry both pay nothing in every projected month, and no
    surrender value is paid on a point without a *Beitragsfreistellung*.

    On a point with one, :func:`pup_start_t` 0 or more, the surrender value of a paid-up
    contract that misses the minimum may be paid; a lapse and an expiry pay nothing there
    too.
    """
    if pup_start_t() >= 0:
        return all(abs(claims(t, "LAPSE") + claims(t, "MATURITY"))  # noqa: F821
                   <= param("check_tol")                             # noqa: F821
                   for t in range(t_start(), proj_len()))
    return all(abs(check_no_cash_value_resid(t)) <= param("check_tol")       # noqa: F821
               for t in range(t_start(), proj_len()))


# ==========================================================================
# Result frames


def result_pols_columns():
    """The columns of :func:`result_pols`, ``(label, cell)`` pairs in their order.

    The frame is the table of policy counts, rates, per-policy amounts and the reserve by t.

    The same 0-based monthly frame as :func:`result_cf`:
    ``t = t_start() ... proj_len() - 1``.  Each **annual** rate is published beside the
    **monthly** rate derived from it, so the two speeds of the conversion can be read off
    one table: ``mort_rate`` and ``lapse_rate`` are the annual rates of the policy year
    containing the month — the vectors the technical notes tabulate — and
    ``mort_rate_mth`` and ``lapse_rate_mth`` the rates actually applied in it.
    ``prem_*_pp`` are likewise the year's annual amounts and ``prem_inst_pp`` the
    instalment collected in the month.  ``res_pp`` and ``res_zill_pp`` are the policy
    year's reserves, flat across its twelve rows, the first-order *Deckungskapital* being
    an annual construction.

    Override reason: the frame publishes the decrement, rate, benefit, premium and reserve
    side beside the cash flows, products/risikolebensversicherung/model.md:62
    """
    return (
        ("age", age),                                                # noqa: F821
        ("policy_year", policy_year),                                # noqa: F821
        ("pols_if", pols_if),                                        # noqa: F821
        ("pols_death", pols_death),                                  # noqa: F821
        ("pols_lapse", pols_lapse),                                  # noqa: F821
        ("pols_maturity", pols_maturity),                            # noqa: F821
        ("mort_rate", mort_rate),                                    # noqa: F821
        ("mort_rate_mth", mort_rate_mth),                            # noqa: F821
        ("mort_rate_tar", lambda t: mort_rate_tariff(t, "prem")),    # noqa: F821
        ("lapse_rate", lapse_rate),                                  # noqa: F821
        ("lapse_rate_mth", lapse_rate_mth),                          # noqa: F821
        ("benefit_pp", benefit_pp),                                  # noqa: F821
        ("benefit_paid_pp", benefit_paid_pp),                        # noqa: F821
        ("suicide_factor", suicide_factor),                          # noqa: F821
        ("prem_pp", prem_pp),                                        # noqa: F821
        ("prem_rebate_pp", prem_rebate_pp),                          # noqa: F821
        ("prem_paid_pp", prem_paid_pp),                              # noqa: F821
        ("prem_inst_pp", prem_inst_pp),                              # noqa: F821
        ("res_pp", lambda t: res_pp_at(duration(t), "BEF_PREM")),    # noqa: F821
        ("res_zill_pp",
         lambda t: res_zill_pp_at(duration(t), "BEF_PREM")),         # noqa: F821
    )


def claims_advance(t):
    """The death benefit paid in advance and the partial benefits of month t: on a terminal illness,
    a severe illness, a severe accident injury, long-term care; 0.

    A result column of the schema of the result tables, of this product class alone: the
    core's ``adv_benefit_paid(t)``, the cases of the hook ``adv_benefit_rate_mth`` times the
    death benefit still open, :func:`adv_benefit_pp`; 0.0 on the neutral rate 0, on every
    shipped point.  ``net_cf`` subtracts it and :func:`net_cf_outgo_columns` names it.
    """
    return adv_benefit_paid(t)                                       # noqa: F821


def net_cf_outgo_columns():
    """The outgo columns the core's ``check_net_cf_resid`` subtracts: the core's, and
    ``claims_advance``, the advance benefits the core's ``net_cf`` subtracts.

    Override reason: the term assurance pays its advance benefits in a result column of the
    class, products/risikolebensversicherung/technical-notes.md:927-938
    """
    return tuple("claims_" + kind.lower()                            # noqa: F821
                 for kind in claim_kinds()) + ("expenses", "commissions", "claims_advance")  # noqa: F821


def claims_surrender(t):
    """The small surrender value paid in month t where the paid-up minimum sum is missed; 0.

    A result column of the schema of the result tables, of this product class alone: the
    payment of the further exit ``pup_surrender`` (:func:`exit_other_columns`), the core's
    ``column_payment(t, "claims_surrender")``, where the column is one of the lists' columns;
    0.0 on every other point, every shipped one among them.
    """
    if "claims_surrender" in payment_columns():                      # noqa: F821
        return column_payment(t, "claims_surrender")                 # noqa: F821
    return 0.0


def prem_guaranteed(t):
    """The guaranteed gross premium (*Bruttobeitrag*) of month t, beside the billed one in
    ``premiums``; 0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.
    """
    return 0.0


def surplus_death_bonus(t):
    """The *Todesfallbonus* paid from surplus in month t.

    The bonus part of the death benefit of the month, ``benefit_paid_pp(t)
    death_bonus_share() pols_death(t)``; 0 where ``death_bonus_share() == 0``.  A
    result column of the schema of the result tables, of this product class alone, and an
    of-which figure: ``claims(t, "DEATH")`` already holds it, so ``net_cf`` does not take
    it again.
    """
    share = death_bonus_share()
    if share == 0.0:
        return 0.0
    return benefit_paid_pp(t) * share * pols_death(t)


def result_cf_added_columns():
    """The result columns of the schema build behind the core's statement, all zero.

    ``res_tariff``, ``zzr``, ``claims_rider`` and ``prem_deferred_cf``, each the core's cell of
    its name, and ``claims_advance``, ``claims_surrender``, ``prem_guaranteed`` and
    ``surplus_death_bonus``, cells of this tariff alone.  On the shipped points every column
    is zero in every month, ``surplus_death_bonus`` excepted where the use is
    ``todesfallbonus``; ``claims_surrender`` pays the further exit of a missed paid-up
    minimum and ``claims_advance`` the advance benefits, which ``net_cf`` and the check of
    the statement read.

    Override reason: the tariff publishes eight result columns of the schema behind the core's
    statement, products/risikolebensversicherung/technical-notes.md:927-938
    """
    return (
        ("res_tariff", res_tariff),                                  # noqa: F821
        ("zzr", zzr),                                                # noqa: F821
        ("claims_rider", claims_rider),                              # noqa: F821
        ("prem_deferred_cf", prem_deferred_cf),                      # noqa: F821
        ("claims_advance", claims_advance),                          # noqa: F821
        ("claims_surrender", claims_surrender),                      # noqa: F821
        ("prem_guaranteed", prem_guaranteed),                        # noqa: F821
        ("surplus_death_bonus", surplus_death_bonus),                # noqa: F821
    )


# ---------------------------------------------------------------------------
# References

data = ("Interface", ("..", "Data"), "auto")

tables = ("Interface", ("..", "CoreTables"), "auto")

point_id = 1

pd = ("Module", "pandas")
