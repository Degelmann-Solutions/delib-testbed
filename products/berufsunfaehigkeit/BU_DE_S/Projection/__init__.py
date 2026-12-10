# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The by-policy projection of the :mod:`~.BU_DE_S` model.

The Space is parameterized by ``point_id``, so ``Projection[1]`` is an ItemSpace
projecting model point 1::

    >>> Projection[1].result_cf()          # the worked example's anchor cell
    >>> Projection.point_id = 5            # or switch the default

``t`` counts **policy months**, 0-based: ``t = 0`` is the first projected month — the
month of inception for a new-business point, the valuation month for an in-force one —
and ``proj_len()`` is the **number** of projected months, the exclusive end of the frame,
so :func:`result_cf` runs ``t = 0 ... proj_len() - 1`` and ends there. On the anchor cell
that is ``proj_len() == 444``, i.e. 444 monthly rows ending at ``t = 443``.
Nothing is payable at the end: cover ceases at attained age ``cover_end_age``, there is
no maturity value, no surrender value and no death benefit, and a claim still in payment
at the horizon simply stops.

.. rubric:: Input data

Inputs are **external files**: plain CSVs living in the model folder's parent directory,
``products/berufsunfaehigkeit/``, read at run time rather than stored inside the model.
The model folder therefore holds nothing but formulas — no ``_data/``, no IOSpec, no
embedded values — so a diff of the model shows logic changes only, and an input can be
edited or swapped without rewriting the model. This follows ``annuallife.TradLife_A``;
contrast ``basiclife.BasicTerm_S``, which keeps its inputs *inside* the model through
modelx's IOSpec machinery.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``BU_DE_S`` folder without its parent's CSVs produces a model that reads and then fails
on first evaluation.

Each table has a filename Reference and a reader Cells, both on :mod:`~.BU_DE_S.Data`,
reached here through the ``data`` Reference:

========================  =================================  ==========================
Reference                 Cells                              File
========================  =================================  ==========================
model_point_file          data.model_point_table()           model_point_table.csv
inception_file            data.inception_table()             inception_table.csv
claim_duration_file       data.claim_duration_table()        claim_duration_table.csv
occupation_file           data.occupation_table()            occupation_table.csv
lapse_file                data.lapse_table()                 lapse_table.csv
prem_freq_file            data.prem_freq_table()             prem_freq_table.csv
param_file                data.param()                       param_tariff_type.csv
========================  =================================  ==========================

No mortality file is among them: the death rates come from the core's table factory,
reached through the ``tables`` Reference.  The tariff chooses its two tables in
*param_tariff_type.csv*, ``mort_table`` for the active lives and the § 174 run-off and
``mort_dis_table`` for the lives in claim.

.. rubric:: Naming

Cells names follow lifelib's ``basiclife.BasicTerm_S`` and ``savings.CashValue_SE``
wherever those models have an analogue — ``pols_*`` for policy counts, plural nouns for
cash flows, ``*_rate`` for annual rates with ``*_rate_mth`` for their monthly
equivalents, ``*_pp`` for per-policy amounts, ``claims(t, kind)`` with an uppercase
``kind`` string, ``pols_if_at(t, timing)`` for the end-of-month read. The technical notes
use compact actuarial symbols instead. The mapping is:

=========================  ==============================  ===============================
Notes symbol               Cells                           Meaning
=========================  ==============================  ===============================
(none)                     model_point()                   The selected model point row
n                          proj_len()                      Number of projected months
(none)                     first_len()                     Months in the pricing run
u(t)                       duration_mth(t)                 Elapsed policy months at t
u(0)                       clock_offset_mth()              Elapsed policy months at t = 0
(none)                     duration(t)                     Elapsed policy years, floored at 0
y(t)                       policy_year(t)                  Policy year containing t
x(t)                       age(t)                          Attained age, ALB
(none)                     age_first(s)                    Attained age in the pricing run
z                          (the cohort index)              Months since onset of the BU
(none)                     claim_year(z)                   Claim year containing z
k                          (the run-off slot)              Months into the § 174 run-off
R                          bu_rente_mth()                  Agreed monthly BU-Rente
R(t)                       bu_rente_pp(t)                  Insured BU-Rente at t
R_p(t, z)                  rente_pay_pp(t, z)              BU-Rente in payment, cohort z
K                          karenz_m()                      Karenzzeit, months
g_L                        annuity_esc_rate()              Leistungsdynamik p.a.
g_B                        beitragsdyn_rate()              Beitragsdynamik p.a.
(1 + g_B)^dyn_steps(y-1)   dyn_factor(t)                   Beitragsdynamik factor at t, capped at dyn_end_m
(1 + g_L)^((z-1)//12)      leistungsdyn_factor(z)          Leistungsdynamik factor at z
theta                      beitragsverrechnung()           Zahlbeitrag / Bruttobeitrag
rho                        rating_factor()                 Risikozuschlag on the premium
phi                        prem_freq_load_mth(t)           Ratenzahlungszuschlag of month t
M                          prem_cycle()                    Months between instalments
kappa                      occ_factor()                    Occupational loading
alpha                      accept_factor                   Anerkennungsquote factor
upsilon                    au_uplift()                     AU-Klausel inception uplift
P                          prem_gross_level_pp()           Level annual Bruttobeitrag
(none)                     prem_gross_pp(t)                Annual Bruttobeitrag at t
(none)                     prem_due(t)                     Is an instalment due in month t
P_b(t)                     prem_charged_inst_pp(t)         Bruttobeitrag instalment at t
(1 - theta) P_b(t)         prem_rebate_inst_pp(t)          Beitragsverrechnung instalment
BS_unit                    beitragssumme_unit()            Beitragssumme per 1 EUR p.a.
i(x)                       inc_rate_base(t)                Table inception rate at x(t)
i(x) kappa alpha upsilon   inc_rate(t)                     Composed annual inception rate
i_m(t)                     inc_rate_mth(t)                 The same, monthly
(none)                     rating_add_rate()               Additive rise of the annual inception rate, per mille / 1000
(none)                     rating_acq_pp_once()            One-off risk-check cost per policy, 0 on rating_kind none
r(z)                       recov_rate(z)                   Annual reactivation rate
r_m(z)                     recov_rate_mth(z)               The same, monthly
q^a(x)                     mort_rate(t)                    Annual active-lives mortality
q^a_m(t)                   mort_rate_mth(t)                The same, monthly
q^i(x, z)                  mort_rate_dis(t, z)             Annual disabled-lives mortality
q^i_m(t, z)                mort_rate_dis_mth(t, z)         The same, monthly
w(y)                       lapse_rate(t)                   Annual Stornoquote
w_m(t)                     lapse_rate_mth(t)               The same, monthly
lambda_i .. lambda_a       inc_load_first ..               The four first-order loads
v^t                        disc_factor_mth(t, purpose)     Rechnungszins discount factor
l_a(t)                     pols_actv(t)                    Aktiv, start of month t
l_d(t, z)                  pols_dis_dur(t, z)              Leistungspflichtig at duration z
(sum over z)               pols_dis(t)                     The whole disabled ledger
l_r(t, k)                  pols_runoff_slot(t, k)          § 174 run-off slot k
V_r(t, k)                  runoff_val(t, k)                The same, times its BU-Rente
(sum over k)               pols_runoff(t)                  The whole run-off ledger
L(t)                       pols_if(t)                      In force at the start of t
(none)                     pols_if_at(t, timing)           BEF_DECR / AFT_DECR of month t
L_p(t)                     pols_prem(t)                    Premium-paying count
(none)                     pols_inception(t)               Aktiv -> leistungspflichtig
(none)                     pols_recovery(t)                Claim terminations into run-off
(none)                     pols_reactivation(t)            Run-off completions to aktiv
(none)                     pols_death(t)                   Deaths out of all three ledgers
(none)                     pols_lapse(t)                   Lapses, from pols_actv only
(the shadow ledgers)       ``*_first``                      The first-order pricing run
P_z(t)                     prem_inst_pp(t)                 Zahlbeitrag instalment at t
premiums(t)                premiums(t)                     Zahlbeitrag income
claims_bu_rente etc.       claims(t, kind)                 Benefit outgo by kind
(none)                     claim_kinds()                   BU_RENTE / REINTEGRATION / LAPSE
(none)                     claims_other(t, kind)           BU_RENTE and REINTEGRATION
expenses(t)                expenses(t)                     Acquisition and administration
claim_expenses(t)          claim_expenses(t)               Leistungsbearbeitungskosten
net_cf(t)                  net_cf(t)                       Net cash flow, income positive
liability_cf(t)            liability_cf(t)                 The same stream, outgo positive
=========================  ==============================  ===============================

Five names needed care.

``occ_factor`` and ``rating_factor`` are **not two spellings of the same thing**.
:func:`occ_factor` loads the *inception rate* and reaches the premium only through the
equivalence, so it moves every claim and every decrement;
:func:`rating_factor` loads the *Bruttobeitrag* alone and leaves the claims untouched. A
*Risikozuschlag* prices an individually assessed impairment that the base table does not
carry and this model does not carry either, so a loaded contract is priced above its own
modelled cost. The direction is stated rather than corrected.

``bu_rente_pp`` and ``rente_pay_pp`` run on **different clocks**. :func:`bu_rente_pp` is
the *insured* monthly *BU-Rente*, escalating at ``beitragsdyn_rate`` on each **policy**
anniversary before any claim, and no further once past ``dyn_end_m``; :func:`rente_pay_pp` is the amount **in payment**,
escalating at ``annuity_esc_rate`` on each anniversary of the **onset**. Escalating the
*BU-Rente* in payment on the policy anniversary is a numbered pitfall.

``pols_prem`` is not ``pols_if``. It is ``pols_actv(t)`` **plus** the disabled cohorts
still inside the *Karenzzeit*: the *Beitragsbefreiung* runs with the benefit, so a life
inside the *Karenzzeit* is *berufsunfaehig* and still pays. Weighting the premium by
``pols_if`` charges premium to lives in claim and silently deletes the
*Beitragsbefreiung*, which is core cover.

``pols_recovery`` feeds the **run-off**, not the active ledger. A life whose claim ends
in month ``t`` is still paid in ``t+1``, ``t+2`` and ``t+3`` and only then rejoins
``pols_actv``, because § 174 VVG leaves the insurer liable to the end of the third month
after the notice reaches the policyholder. :func:`pols_reactivation` is the return arc
and is three months behind :func:`pols_recovery`.

The ``*_first`` cells are a **second projection**, not a variant of the first. They run
the same four-ledger chain on *Rechnungsgrundlagen erster Ordnung* — inception x 1.30,
reactivation x 0.70, disabled-lives mortality x 0.70, active-lives mortality x 0.60 of
its first-order death table, which is 0.80 of the best estimate, each mortality on the
unisex blend of its table, **no lapse** — over the contract's **original** term from
``issue_age``, indexed by ``s`` rather than ``t``. They exist only to fix
:func:`prem_gross_level_pp` and never touch a published cash flow. Running them from
inception rather than from the valuation date is what gives an in-force model point the
*Bruttobeitrag* its contract was actually struck at: model point 6 is model point 1
fifteen years on, and the two must price the same.

.. rubric:: The premium is derived, not read

No German BU rate card exists in this library's source corpus, so the *Bruttobeitrag* is
an **output of a stated first-order basis**. With ``d(s) = disc_factor_mth(s, "prem")``, the
equivalence is

    P x PV_prem = PV_rente + PV_wgh + PV_cost + PV_admin
                + acq_bsum_rate() x P x BS_unit + load_admin_prem_eff x P x PV_prem

which is **linear in P**, because both the acquisition and the proportional
administration loadings are proportional to it, so

    P = (PV_rente + PV_wgh + PV_cost + PV_admin)
        / ( PV_prem x (1 - load_admin_prem_eff) - acq_bsum_rate() x BS_unit )

where ``load_admin_prem_eff`` is ``load_admin_prem_inst`` (9 %), plus 2,5 percentage
points on the direkt channel (``acq_run_prem_rate()``).

and :func:`prem_gross_level_pp` is ``rating_factor() x P``, or ``rating_factor() x
prem_current_pp`` where the model point states it. **The recursion is acyclic**: no
decrement in this model depends on the premium, so nothing in the ``pv_*`` cells depends
on ``P``. The equivalence is struck **before** the *Risikozuschlag* and **without lapse**,
which is deliberate on both counts — German pricing does not anticipate lapse, because a
lapse releases a liability and a prudent basis does not anticipate a favourable event.

``PV_prem`` is struck on ``P / 12`` in every month, so the *Ratenzahlungszuschlag*
``prem_freq_load`` is a genuine loading on top of the tariff premium rather than a
re-expression of it. That is the market's own construction and it is why an annual payer
and a monthly payer do not pay the same present value.

.. rubric:: The four-ledger chain, and the two things it must not do

At the **end** of month ``t``, in order: from the active ledger, deaths, then lapses on
the survivors, then inceptions on the survivors of both; from each disabled cohort,
deaths, then terminations on the survivors, the terminations entering run-off slot 1
carrying the *BU-Rente* they were on; from the run-off, deaths at **active-lives**
mortality — these lives have recovered — then slot 1 to 2, slot 2 to 3, and the slot-3
survivors back to ``pols_actv`` with the *Wiedereingliederungshilfe*.

Death and lapse are the **only** exits, so

    pols_if(t+1) = pols_if(t) - pols_death(t) - pols_lapse(t)

and inception, recovery and reactivation are internal transfers that must not appear in
it. Putting them there is how a multi-state model silently loses mass, and it is why
:func:`pols_if` is built by that roll-forward and :func:`check_states` then compares it
against the three ledgers rather than restating a sum of them.

At the *Leistungsendalter* the benefit stops but **the mass is held, not deleted**: once
``age(t) >= benefit_end_age()`` every payment and every claim-maintenance cost is zero
while the ledgers keep rolling, so both state identities still close. Those lives do not
resume paying premium — they are still *berufsunfaehig*, and the *Beitragsbefreiung* is
read here as keyed to the state rather than to the payment **[std]**. The alternative
reading is defensible and is named so that a user who takes it knows what to change.

.. rubric:: The run-off carries amounts as well as counts

:func:`runoff_val` is a **value** ledger: the run-off population times the monthly
*BU-Rente* it is being paid. A cohort entering the run-off keeps the *BU-Rente* it was on
at the *Nachpruefung* date and receives no further *Leistungsdynamik* **[std]** — three
months is inside one anniversary of onset in every realistic case, so the simplification
costs nothing and removes a second duration dimension from the run-off. The disabled
ledger carries a value vector for the same reason, so that the month's *BU-Rente* outgo
is one sum over an array rather than a lookup per cohort.

.. rubric:: Modules that are off in the base run

- **The *AU-Klausel***, ``au_klausel`` true on model point 10 with ``au_uplift`` 1.00.
  The machinery is present and demonstrably inert until a user supplies an uplift: no
  source quantifies what six months of certified *Arbeitsunfaehigkeit* adds to the
  incidence, so shipping a number would be an invention.
- **Lapse selection**, not implemented. BU lapse is strongly selective — the healthy
  leave, the impaired cannot — so a non-selective rate understates the average inception
  rate of the surviving book, increasingly with duration. The direction is known and
  one-sided; the size is not, and stacking a selection loading on an already-``[std]``
  inception proxy would compound two unsourced choices.
- **Premium-shock lapse**, not implemented. On the ``dynamik`` form the take-up of the
  increases is folded into the **effective** ``beitragsdyn_rate`` rather than modelled as
  a decision. That also keeps the equivalence acyclic: a shock-lapse module would make
  the lapse rate depend on the premium, which depends on the projection.
- **The *Zahlbeitrag* re-rating.** ``beitragsverrechnung`` is held constant for the whole
  projection. It is the model's single largest discretionary assumption and the one the
  product's own consumer literature warns about; a user modelling the risk lowers
  :func:`prem_rebate_inst_pp` toward zero over time, which raises collected premium
  toward the *Bruttobeitrag* and moves nothing else.
- **The *Nachversicherungsgarantie***, not modelled at all: it needs a take-up assumption
  *and* an anti-selection loading on the incremental cover, and neither is sourceable.

.. rubric:: Four absences are product facts

There is **no account value and no surrender value**, so no ``av_pp_at`` exists and
``claims(t, "LAPSE")`` is structurally zero at every ``t`` — a lapse removes the policy
and pays nothing. § 169 VVG through § 176 gives this contract a real *Rueckkaufswert* and
§ 165 a real *beitragsfreie BU-Rente*, but both are the release of a reserve this model
deliberately does not compute, and the zero column states the scope rather than hiding
it. There is **no death benefit**: an SBU pays nothing on death, before or during a
claim, so :func:`pols_death` is a decrement and never a cash flow and there is no
``claims_death`` column for a reader arriving from a term-life model to find. There is
**no maturity benefit**. And there is **no acknowledged state**: this model pays from
onset and does not model the *Leistungspruefung* delay, so the *Anerkenntnis* is a timing
event with no cash-flow consequence here — right in amount, early in timing.

.. rubric:: Unisex

``sex`` **must not** enter the premium: sex-differentiated pricing has been unlawful in
Germany for contracts written from 21 December 2012. The first-order pricing run
therefore reads both mortality tables as the unisex blend of their two sexes, with the
male share ``unisex_mix_male``, and the inception, reactivation and lapse tables are
unisex; the tariffs of the generations ``1994`` to ``2012`` read the insured's own sex
instead (``mort_tariff_unisex()`` 0, decision of the owner, 2026-11-30). The best estimate
reads the two mortality tables on the model point's own sex,
so ``sex`` moves the projected decrements and cash flows and not the *Bruttobeitrag* —
model points 1 and 2 differ in it and in nothing else, and they are struck at the same
premium while their frames differ.

.. rubric:: Sign convention

:func:`net_cf` is **income positive** — the *Bruttobeitrag* in, the
*Beitragsverrechnung*, claims and expenses out — which is the library-wide sign.
:func:`liability_cf` publishes the same stream outgo-positive, ``-net_cf(t)`` exactly, so
a best-estimate liability is ``sum v(t) liability_cf(t)`` over whatever discount curve the
valuation layer supplies. Both are columns of :func:`result_cf`, so the identity is
verifiable in the frame rather than only in prose. The shape to expect is a large
first-month strain — the whole acquisition charge falls in month 0, at 2.5 % of a
37-year *Beitragssumme* — then thin positive margins that thin further as the inception
rate accelerates from the mid-forties.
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

def claim_status():
    """The state at ``t = 0``: ``none`` (active), ``claim``, ``claim_limited`` or ``runoff``.

    ``none`` seeds the whole policy into :func:`pols_actv`; ``claim`` seeds it into
    the disabled ledger at duration :func:`seed_claim_dur` instead, which is how an
    in-force claim is valued; ``claim_limited``, a limited acknowledgement
    (*befristetes Anerkenntnis*), seeds it there too, its cohort running
    :func:`seed_ack_m_left` months without reactivation (:func:`dis_cohorts`,
    :func:`dis_exits`); ``runoff``, the payment after the end of a claim already paid, seeds
    it into the § 174 run-off at slot :func:`seed_runoff_slot` (:func:`runoff_cohorts`);
    ``claim_pending``, a claim reported and not yet decided, seeds it into the pending ledger
    at slot :func:`pending_seed_slot` (:func:`pending_cohorts`); ``au_claim``, an AU benefit
    in payment, seeds it into the AU ledger at slot :func:`au_seed_slot` (:func:`au_cohorts`).
    It does **not** affect the first-order
    shadow used to price the contract: that always runs from inception as an active life,
    because the *Bruttobeitrag* was struck there.

    Override reason: the product computes the states ``none``, ``claim``, ``claim_limited``,
    ``runoff``, ``claim_pending`` and ``au_claim`` alone and refuses every other state of its
    class,
    products/berufsunfaehigkeit/technical-notes.md:104
    """
    v = model_point()["claim_status"]
    if v not in ("none", "claim", "claim_limited", "runoff", "claim_pending", "au_claim"):
        raise ValueError("invalid claim_status")
    return v


def claim_ack_m_left():
    """The months a limited acknowledgement of the claim still runs at the valuation date;
    0 = none.

    From the model point's ``claim_ack_m_left`` column, a column of the class; of meaning
    only with ``claim_status`` = ``claim_limited``, where :func:`seed_ack_m_left` reads it.
    """
    return int(model_point()["claim_ack_m_left"])


def runoff_m_init():
    """The months of the § 174 run-off already paid at the valuation date; 0 = none.

    From the model point's ``runoff_m_init`` column, a column of the class, 0 to 3; of
    meaning only with ``claim_status`` = ``runoff``, where :func:`seed_runoff_slot` reads it.
    """
    return int(model_point()["runoff_m_init"])


def seed_ack_m_left():
    """The months from ``t = 0`` in which the seeded claim cohort does not reactivate.

    :func:`claim_ack_m_left` on a ``claim_limited`` point, 0 on every other: the limited
    acknowledgement runs these months without reactivation, the cohort's deaths taken as
    in every month, and from month ``seed_ack_m_left()`` on the claim is an unlimited one
    on the product's reactivation rates at its duration.
    """
    if claim_status() == "claim_limited":
        return claim_ack_m_left()
    return 0


def seed_runoff_slot():
    """The run-off slot the initial population occupies, or 0 if it is not seeded there.

    ``runoff_m_init() + 1`` on a ``runoff`` point, 0 on every other: a run-off of which
    ``runoff_m_init()`` monthly payments have been made stands in its next slot at the
    start of the valuation month, paid in it, and returns to the *aktiv* ledger after the
    last slot as every run-off does.  A run-off whose payments are all made has ended, so a
    ``runoff_m_init()`` of ``runoff_months`` or more raises ``ValueError``.
    """
    if claim_status() != "runoff":
        return 0
    k = runoff_m_init() + 1
    if k > param("runoff_months"):                                   # noqa: F821
        raise ValueError("invalid runoff_m_init")
    return k


def seed_karenz_m_left():
    """The months from ``t = 0`` before the seeded claim of a ``claim`` point is paid.

    The core's ``karenz_m_left_init()`` on a ``claim`` point, 0 on every other: a claim
    that has occurred whose *Karenzzeit* still runs these months at the valuation date.  In
    those months, ``t < seed_karenz_m_left()``, the seeded cohort is not paid and pays
    premium, as a cohort inside the *Karenzzeit* does; from month ``seed_karenz_m_left()`` on
    it is paid and waived, whatever its duration.  0, the neutral value, leaves the seeded
    cohort to the *Karenzzeit* by duration, ``karenz_m()``.
    """
    if claim_status() == "claim":
        return karenz_m_left_init()                                  # noqa: F821
    return 0


def dis_in_karenz(t):
    """Which cohorts of :func:`dis_cohorts` at month t are inside the *Karenzzeit*, a bool array.

    The cohorts of duration ``z <= karenz_m()``, but the seeded cohort of a point with
    :func:`seed_karenz_m_left` above 0, element ``seed_claim_dur() - 1 + t``, by that count:
    inside it while ``t < seed_karenz_m_left()``.  Read where :func:`seed_karenz_m_left` is
    above 0; elsewhere the cells slice the arrays at ``karenz_m()``.
    """
    n = cohort_len(t)
    mask = np.arange(n) < karenz_m()                                 # noqa: F821
    zs = seed_claim_dur() - 1 + t
    if 0 <= zs < n:
        mask[zs] = t < seed_karenz_m_left()
    return mask


def dis_in_payment(t):
    """Which cohorts of :func:`dis_cohorts` at month t are paid the *BU-Rente*, a bool array.

    Every cohort outside the *Karenzzeit* of :func:`dis_in_karenz` and not past its longest
    benefit term, :func:`dis_past_max`.  Read where :func:`seed_karenz_m_left` is above 0.
    """
    return ~dis_in_karenz(t) & ~dis_past_max(t)


def dis_past_max(t):
    """Which cohorts of :func:`dis_cohorts` at month t are past their longest benefit term.

    The cohorts of index ``paid_dur_end()`` and above, none where
    :func:`benefit_term_max_m` is 0; the seeded cohort of a point with
    :func:`seed_karenz_m_left` above 0 counts its term from the end of that *Karenzzeit*:
    past it from ``t >= seed_karenz_m_left() + benefit_term_max_m()``.
    """
    n = cohort_len(t)
    mask = np.arange(n) >= paid_dur_end()                            # noqa: F821
    zs = seed_claim_dur() - 1 + t
    if seed_karenz_m_left() and 0 <= zs < n:
        mask[zs] = (benefit_term_max_m() > 0
                    and t >= seed_karenz_m_left() + benefit_term_max_m())
    return mask


def runoff_seed_rente_pp():
    """The monthly *BU-Rente* the seeded run-off is paid, frozen as every run-off's.

    ``rente_pay_pp(0, claim_duration_m_init() + 1)``: the amount a point in claim with the
    point's ``claim_duration_m_init`` would be paid at ``t = 0``, the *BU-Rente* of the
    claim that ended, with no further *Leistungsdynamik*.
    """
    return rente_pay_pp(0, claim_duration_m_init() + 1)              # noqa: F821


# --- the pending claim ---

def claim_decision_m():
    """The *Prüfdauer*: the months a reported claim is assessed before it is decided.

    The item ``claim_decision_m`` of the product's ``param_tariff_type.csv``, 0, the neutral
    value: a claim is decided at its onset and goes into the disabled ledger as it begins.
    Above 0 a claim that begins at the end of month t stands in the pending ledger
    (:func:`pending_cohorts`) for these months and is decided at the end of the last of them.

    Override reason: BU reads the Prüfdauer of its tariff, an item of its
    param_tariff_type.csv, docs/core.md
    """
    return int(param("claim_decision_m"))                            # noqa: F821


def claim_accept_share():
    """The *Annahmequote*: the share of the pending claims accepted at the decision.

    The item ``claim_accept_share`` of the product's ``param_tariff_type.csv``, 1.0, the
    neutral value.

    Override reason: BU reads the Annahmequote of its tariff, an item of its
    param_tariff_type.csv, docs/core.md
    """
    return float(param("claim_accept_share"))                        # noqa: F821


def pending_seed_slot():
    """The slot of the pending ledger the initial population occupies, or 0 if it is not
    seeded there.

    ``claim_pending_m_init() + 1`` on a ``claim_pending`` point, the core's read of the months
    the reported claim has been pending at the valuation date, 0 on every other: a claim
    pending these months stands at the start of the valuation month at claim duration
    ``claim_pending_m_init() + 1``, its onset taken at its report.
    """
    if claim_status() == "claim_pending":
        return claim_pending_m_init() + 1                            # noqa: F821
    return 0


def pending_len():
    """The slots of the pending ledger, ``max(claim_decision_m(), pending_seed_slot())``.

    Slot k, element ``k - 1`` of the arrays of :func:`pending_cohorts`, holds the claims
    pending at claim duration k.  0 where no claim is pending at the valuation date and the
    *Prüfdauer* is 0, as on every shipped point: then no cell of the pending ledger is read
    and every other cell computes as without it.
    """
    return max(claim_decision_m(), pending_seed_slot())


def pending_q(t):
    """The monthly death rate of the pending claims in month t, per slot: the disabled lives'
    rate :func:`dis_q_year` of the claim year of each slot's duration."""
    return dis_q_year(age(t))[cohort_year_idx(pending_len())]        # noqa: F821


def pending_paid(t):
    """Which slots of the pending ledger in month t would be paid the *BU-Rente* if their claim
    were accepted, as 0.0 or 1.0: past the *Karenzzeit* (index from ``karenz_m()``), below
    :func:`paid_dur_end` and before the end of the benefit.  The months on which the payment
    from the onset and the refund of the premiums are counted."""
    n = pending_len()
    if benefit_ended(t):
        return np.zeros(n)
    idx = np.arange(n)
    return ((idx >= karenz_m()) & (idx < paid_dur_end())).astype(float)  # noqa: F821


def pending_cohorts(t):
    """The pending ledger at the start of month t: ``(populations, values, back pay, refund)``.

    Four arrays of length :func:`pending_len`, element ``k - 1`` the claims at claim duration
    k, reported and not yet decided: their lives, their lives times the monthly *BU-Rente* they
    would be paid (the amount at the onset, stepped at its anniversary as in the disabled
    ledger), the *BU-Renten* of the months of the assessment they would have been paid, and the
    premiums they paid in those months.  The pending lives pay premium, are paid nothing and
    die at the disabled lives' rate of their duration (:func:`pending_q`); they neither lapse
    nor reactivate.

    At ``t <= 0`` a ``claim_pending`` point seeds :func:`pols_if_init` at slot
    :func:`pending_seed_slot`, its *BU-Rente* ``rente_pay_pp(0, k0)``, the months before the
    valuation date in which it would have been paid counted in the back pay at their amounts;
    the premiums before the valuation date are not counted.  Thereafter slot 1 holds the
    inceptions of the previous month where the *Prüfdauer* :func:`claim_decision_m` is above
    0, and every slot below it the previous slot's survivors; a slot of the *Prüfdauer* or
    above is decided at the end of its month (:func:`pending_exits`).
    """
    n = pending_len()
    pols = np.zeros(n)
    val = np.zeros(n)
    back = np.zeros(n)
    refund = np.zeros(n)
    if t <= 0:
        k0 = pending_seed_slot()
        if k0:
            pols[k0 - 1] = pols_if_init()                            # noqa: F821
            val[k0 - 1] = pols_if_init() * rente_pay_pp(0, k0)       # noqa: F821
            before = 0.0
            for z in range(1, k0):
                if pending_paid(z - k0)[z - 1]:
                    before = before + rente_pay_pp(z - k0, z)
            back[k0 - 1] = pols_if_init() * before                   # noqa: F821
        return pols, val, back, refund
    ppols, pval, pback, prefund = pending_cohorts(t - 1)
    d = claim_decision_m()
    if d:
        surv = 1.0 - pending_q(t - 1)
        paid = pending_paid(t - 1)
        step = cohort_anniv_step(n)
        m = d - 1
        pols[1:d] = ppols[:m] * surv[:m]
        val[1:d] = pval[:m] * surv[:m] * step[:m]
        back[1:d] = (pback[:m] + pval[:m] * paid[:m]) * surv[:m]
        refund[1:d] = ((prefund[:m] + ppols[:m] * prem_inst_pp(t - 1) * paid[:m])
                       * surv[:m])
        inc = pols_inception(t - 1)
        pols[0] = inc
        val[0] = inc * rente_inception_pp(t - 1)
    return pols, val, back, refund


def pending_exits(t):
    """The pending ledger's month-end exits at t: ``(deaths, decided, decided values, back pay,
    refund)``.

    The deaths of every slot at :func:`pending_q`; the survivors of the slots decided at the
    end of the month, those of index ``claim_decision_m() - 1`` and above, per slot, with their
    values stepped as they move to the next duration; and over those slots the *BU-Renten* of
    the months of the assessment that would have been paid, the month itself among them, and
    the premiums paid in them, on the survivors.  The decision splits them at
    :func:`claim_accept_share` (:func:`pending_accepted`, :func:`pending_declined`).
    """
    pols, val, back, refund = pending_cohorts(t)
    n = len(pols)
    q = pending_q(t)
    surv = 1.0 - q
    paid = pending_paid(t)
    dec = np.arange(n) >= claim_decision_m() - 1
    dec_pols = np.where(dec, pols * surv, 0.0)
    dec_val = np.where(dec, val * surv * cohort_anniv_step(n), 0.0)
    dec_back = sum(np.where(dec, (back + val * paid) * surv, 0.0).tolist())
    dec_refund = sum(np.where(dec, (refund + pols * prem_inst_pp(t) * paid) * surv,
                              0.0).tolist())
    return (sum((pols * q).tolist()), dec_pols, dec_val, float(dec_back), float(dec_refund))


def pending_accepted(t):
    """The lives of the pending claims accepted at the end of month t, entering the disabled
    ledger: :func:`claim_accept_share` times the decided survivors of :func:`pending_exits`."""
    return claim_accept_share() * sum(pending_exits(t)[1].tolist())


def pending_declined(t):
    """The lives of the pending claims declined at the end of month t, returning to the active
    lives: the decided survivors of :func:`pending_exits` beside the accepted share."""
    return (1.0 - claim_accept_share()) * sum(pending_exits(t)[1].tolist())


def pending_back_pay(t):
    """The *BU-Renten* paid at the start of month t back to the onset on the claims accepted at
    the end of month t - 1: the share :func:`claim_accept_share` of the back pay of
    :func:`pending_exits`; 0.0 at ``t = 0``.  Booked with the *BU-Rente* in ``claims_bu_rente``."""
    if t <= 0:
        return 0.0
    return claim_accept_share() * pending_exits(t - 1)[3]


def pending_refund(t):
    """The premiums refunded at the start of month t on the claims accepted at the end of month
    t - 1: the share :func:`claim_accept_share` of the premiums of :func:`pending_exits` paid in
    the months of the assessment that the claim would have waived; 0.0 at ``t = 0``.  Booked in
    :func:`prem_refund`."""
    if t <= 0:
        return 0.0
    return claim_accept_share() * pending_exits(t - 1)[4]


def pols_dis_in(t):
    """The lives entering the disabled ledger at the end of month t.

    :func:`pols_inception` where no claim is pending (:func:`pending_len` 0); else the
    inceptions where the *Prüfdauer* is 0, none where it is above 0, since they enter the
    pending ledger, and the accepted claims :func:`pending_accepted`, and the lives of the AU
    state that become disabled, :func:`au_to_bu`.  Read by
    :func:`check_dis_roll_fwd_resid`.
    """
    if not pending_len() and not au_len():
        return pols_inception(t)
    inc = 0.0 if claim_decision_m() else pols_inception(t)
    if pending_len():
        inc = inc + pending_accepted(t)
    if au_len():
        inc = inc + au_to_bu(t)
    return inc


def seed_dur_reach():
    """The claim duration a life of the valuation date can reach in the disabled ledger at
    ``t = 0``: :func:`seed_claim_dur`, or the slots of the pending ledger where they reach
    further, since a decided slot enters the disabled ledger at its next duration, or the
    slots of the AU ledger, whose lives enter it at the duration of their months in the AU
    state."""
    return max(seed_claim_dur(), pending_len(), au_len())


# --- the benefit on an Arbeitsunfähigkeit ---

def au_m_max():
    """The longest payment on an *Arbeitsunfähigkeit* in months; 0, no AU benefit.

    From the model point's ``au_m_max`` column, a column of the class: an AU benefit runs at
    most these months of an *Arbeitsunfähigkeit*, the slots of the AU ledger
    (:func:`au_cohorts`).  0, the neutral value, has no AU state.
    """
    return int(model_point()["au_m_max"])


def au_m_used_init():
    """The months of the AU benefit used up to the valuation date.

    From the model point's ``au_m_used_init`` column, a column of the class; of meaning only
    with ``claim_status`` = ``au_claim``, where :func:`au_seed_slot` reads it.
    """
    return int(model_point()["au_m_used_init"])


def au_seed_slot():
    """The slot of the AU ledger the initial population occupies, or 0 if it is not seeded there.

    ``au_m_used_init() + 1`` on an ``au_claim`` point, 0 on every other: an *Arbeitsunfähigkeit*
    whose benefit has run ``au_m_used_init()`` months stands at the start of the valuation
    month in its next month of the benefit.  An ``au_claim`` point without an AU benefit,
    ``au_m_max()`` 0, or with every month of it used raises ``ValueError``.
    """
    if claim_status() != "au_claim":
        return 0
    if au_m_used_init() >= au_m_max():
        raise ValueError("invalid au_claim")
    return au_m_used_init() + 1


def au_inc_rate():
    """The annual rate at which an active life enters an *Arbeitsunfähigkeit* with AU benefit.

    The item ``au_inc_rate`` of the product's ``param_tariff_type.csv``, 0.0, the neutral
    value: no active life enters the AU state.
    """
    return float(param("au_inc_rate"))                               # noqa: F821


def au_bu_rate():
    """The annual rate at which a life in the AU state goes into the disabled ledger, its BU
    acknowledged; the item ``au_bu_rate`` of ``param_tariff_type.csv``, 0.0, the neutral value."""
    return float(param("au_bu_rate"))                                # noqa: F821


def au_recov_rate():
    """The annual rate at which a life in the AU state recovers and returns to the active
    lives; the item ``au_recov_rate`` of ``param_tariff_type.csv``, 0.0, the neutral value."""
    return float(param("au_recov_rate"))                             # noqa: F821


def au_len():
    """The slots of the AU ledger: :func:`au_m_max` where a life can be in the AU state, a
    point seeded in it or a rate :func:`au_inc_rate` above 0; else 0, as on every shipped
    point, and then no cell of the AU ledger is read and every other cell computes as
    without it."""
    if au_seed_slot() or (au_m_max() and au_inc_rate() > 0.0):
        return au_m_max()
    return 0


def au_inceptions(t):
    """The active lives that enter the AU state at the end of month t: the survivors of the
    month's deaths and lapses that do not become disabled, :func:`pols_inception`, times the
    monthly rate of :func:`au_inc_rate`."""
    base = pols_actv(t) - pols_death_actv(t) - pols_lapse(t) - pols_inception(t)
    return base * (1.0 - (1.0 - au_inc_rate()) ** (1.0 / 12.0))


def au_cohorts(t):
    """The AU ledger at the start of month t: ``(populations, values)``.

    Two arrays of length :func:`au_len`, element ``k - 1`` the lives in the k-th month of their
    AU benefit and the lives times the monthly AU benefit they are paid, the insured *BU-Rente*
    at the onset of the *Arbeitsunfähigkeit* (:func:`rente_inception_pp`), frozen.  The lives
    in the AU state are paid it in advance (:func:`claims_au`), pay no premium, die at the
    active lives' rate and neither lapse nor become disabled by the inception rate.

    At ``t <= 0`` an ``au_claim`` point seeds :func:`pols_if_init` at slot :func:`au_seed_slot`,
    its benefit the *BU-Rente* at the onset ``au_seed_slot()`` months before; thereafter slot 1
    holds the previous month's :func:`au_inceptions` and every other slot the previous slot's
    lives that stay (:func:`au_exits`).
    """
    n = au_len()
    pols = np.zeros(n)
    val = np.zeros(n)
    if t <= 0:
        k0 = au_seed_slot()
        if k0:
            pols[k0 - 1] = pols_if_init()                            # noqa: F821
            val[k0 - 1] = pols_if_init() * rente_inception_pp(-k0)
        return pols, val
    _deaths, _bu, _bu_val, _back, stay, stay_val = au_exits(t - 1)
    pols[1:] = stay[:-1]
    val[1:] = stay_val[:-1]
    inc = au_inceptions(t - 1)
    pols[0] = inc
    val[0] = inc * rente_inception_pp(t - 1)
    return pols, val


def au_exits(t):
    """The AU ledger's month-end exits at t: ``(deaths, to BU, their values, back to the active
    lives, staying, their values)``.

    In this order: deaths at the active lives' rate :func:`mort_rate_mth`, then the move into
    the disabled ledger at :func:`au_bu_rate` on the survivors, per slot, then the recoveries
    at :func:`au_recov_rate` on the rest; of the lives that stay, those of the last slot have
    used every month of :func:`au_m_max` and return to the active lives with the recovered.
    The values of the lives that become disabled are stepped as they move to the next
    duration.
    """
    pols, val = au_cohorts(t)
    n = len(pols)
    qa = mort_rate_mth(t)                                            # noqa: F821
    bu = 1.0 - (1.0 - au_bu_rate()) ** (1.0 / 12.0)
    rec = 1.0 - (1.0 - au_recov_rate()) ** (1.0 / 12.0)
    surv = pols * (1.0 - qa)
    surv_val = val * (1.0 - qa)
    rest = surv * (1.0 - bu)
    stay = rest * (1.0 - rec)
    stay_val = surv_val * (1.0 - bu) * (1.0 - rec)
    back = sum((rest * rec).tolist()) + float(stay[n - 1])
    stay[n - 1] = 0.0
    stay_val[n - 1] = 0.0
    return (sum((pols * qa).tolist()), surv * bu, surv_val * bu * cohort_anniv_step(n),
            back, stay, stay_val)


def au_to_bu(t):
    """The lives of the AU state that go into the disabled ledger at the end of month t."""
    return sum(au_exits(t)[1].tolist())


def au_returns(t):
    """The lives of the AU state that return to the active lives at the end of month t,
    recovered or with every month of the AU benefit used."""
    return au_exits(t)[3]


def pols_au(t):
    """The lives in the AU state at the start of month t; 0.0 where :func:`au_len` is 0."""
    if not au_len():
        return 0.0
    return sum(au_cohorts(t)[0].tolist())


def occ_factor():
    """kappa: the occupational loading on the **inception rate**, from the table.

    BG1 1.00 (the reference class) to BG5 4.50.  It multiplies :func:`inc_rate_base` and
    therefore reaches the premium only through the equivalence — it is **not** the
    *Risikozuschlag*, which loads the premium alone and leaves the claims untouched.
    Because the flat administration and assessment costs do not scale with the risk, a
    model point three times the anchor's inception rate carries a premium slightly
    **below** three times the anchor's.

    The class is the core's ``occupation_class()``, the model point's column of that name,
    BG1 - BG5, the key into *occupation_table.csv*.
    """
    table = data.occupation_table_dict_of(                           # noqa: F821
        table_generation(data.occupation_table_generations()))       # noqa: F821
    return float(table["occ_factor"][
        occupation_class()])


def bu_rente_mth():
    """R: the agreed monthly *BU-Rente* at inception, in euros.

    The product's only substantive benefit.  Subject in the market to an
    *Angemessenheitsgrenze* capping it at 60-70 % of gross income, which is a
    underwriting rule rather than a projection parameter and is not modelled.
    """
    return float(model_point()["bu_rente_mth"])


def cover_end_age():
    """The *Endalter*: the attained age at which the *Versicherungsdauer* ends.

    Cover ceases here, so the last projected month is the last month of attained age
    ``cover_end_age() - 1``.  It is the market's dominant premium lever, because the
    inception rate accelerates from the mid-forties and cutting the *Endalter* removes
    the most expensive years of cover.
    """
    return int(model_point()["cover_end_age"])


def benefit_end_age():
    """The *Leistungsendalter*: the attained age at which the *Leistungsdauer* ends.

    A **separate contractual term** from :func:`cover_end_age` and not a synonym: model
    point 9 carries cover to 67 and benefit to 63, so a claim incepting at 62 is paid for
    one year while the premium runs for five more.  From this age the *BU-Rente* and the
    claim-maintenance cost are zero and **the disabled mass is held rather than deleted**,
    so both state identities still close.
    """
    return int(model_point()["benefit_end_age"])


def benefit_term_max_m():
    """The longest time a cohort is paid the *BU-Rente*, in months; 0 = to the
    *Leistungsendalter*.

    From the model point's ``benefit_term_max_m`` column, a column of the class.  A cohort
    is paid from the end of its *Karenzzeit* for at most these months, ``karenz_m() < z <=
    karenz_m() + benefit_term_max_m()`` (:func:`paid_dur_end`), on both orders; past them it
    is held in the disabled ledger, unpaid, waived and carrying no value into the run-off.
    """
    return int(model_point()["benefit_term_max_m"])


def cover_end_month():
    """The calendar month in which the cover ends, 1 to 12; 0 = on the policy anniversary.

    From the model point's ``cover_end_month`` column, a column of the class: it refines
    :func:`cover_end_age`, read by :func:`horizon_rest_mth`.
    """
    return int(model_point()["cover_end_month"])


def benefit_end_month():
    """The calendar month in which the benefit ends, 1 to 12; 0 = on the policy anniversary.

    From the model point's ``benefit_end_month`` column, a column of the class: it refines
    :func:`benefit_end_age`, read by :func:`benefit_end_mth`.
    """
    return int(model_point()["benefit_end_month"])


def end_month_offset(month):
    """The months from a policy anniversary to the start of calendar month ``month``, 0 to 11.

    ``(month - issue_month()) % 12`` for a calendar month 1 to 12, 0 for ``month`` 0, the
    anniversary itself: an end in calendar month ``month`` falls at the start of the first
    such month on or after the anniversary of its age, so the month of issue is the
    anniversary, as 0.
    """
    if month == 0:
        return 0
    return (month - issue_month()) % 12                              # noqa: F821


def benefit_end_mth():
    """The completed policy months at which the benefit ends.

    ``12 x (benefit_end_age() - issue_age()) + end_month_offset(benefit_end_month())``:
    the anniversary of the *Leistungsendalter*, or the start of the calendar month
    :func:`benefit_end_month` on or after it.  From these months on no *BU-Rente* is paid
    and no claim-maintenance cost falls, on the clock of :func:`duration_mth` and in the
    first-order run from inception; the disabled mass is held.
    """
    return (12 * (benefit_end_age() - issue_age())                   # noqa: F821
            + end_month_offset(benefit_end_month()))


def benefit_ended(t):
    """Whether the benefit has ended in month t: ``duration_mth(t) >= benefit_end_mth()``.

    On the anniversary, ``benefit_end_month()`` 0, this is ``age(t) >= benefit_end_age()``.
    """
    return duration_mth(t) >= benefit_end_mth()                      # noqa: F821


def paid_dur_end():
    """The exclusive end of the claim durations in payment, as an index of the cohort arrays.

    ``karenz_m() + benefit_term_max_m()`` where :func:`benefit_term_max_m` is above 0: the
    cohorts ``z - 1`` from ``karenz_m()`` below it are paid.  Where it is 0 an index past
    every cohort array of both orders, ``max_claim_dur() + first_len() + 1``, so that a slice
    to it is the slice to the end.
    """
    if benefit_term_max_m():
        return karenz_m() + benefit_term_max_m()                     # noqa: F821
    return max_claim_dur() + first_len() + 1


def premium_form():
    """The premium form: ``level`` or ``dynamik``.

    ``level`` is a *Bruttobeitrag* guaranteed flat for the whole term.  ``dynamik`` is the
    *Beitragsdynamik*: premium and insured *BU-Rente* escalate together at
    :func:`beitragsdyn_rate` on each policy anniversary, and the whole escalating stream
    is priced by one equivalence at inception.  That is internally consistent but is
    **not** the German market's practice, which prices each increment at the attained age
    reached, so a given increase buys less than proportional cover; the direction is
    recorded rather than corrected.
    """
    v = model_point()["premium_form"]
    if v not in ("level", "dynamik"):
        raise ValueError("invalid premium_form")
    return v


def beitragsdyn_rate():
    """g_B: the **effective** *Beitragsdynamik* rate, net of declined increases.

    Zero on the ``level`` form.  Folding take-up into an effective rate — a policyholder
    accepting two increases in three is represented by a lower rate — is the honest
    treatment of an option whose decline behaviour no source quantifies, and it keeps the
    equivalence acyclic.

    The rate is the core's ``dyn_rate()``, the model point's column of that name.
    """
    if premium_form() == "level":
        return 0.0
    return dyn_rate()                                                # noqa: F821


def beitragsverrechnung():
    """theta: the *Zahlbeitrag* / *Bruttobeitrag* ratio, held constant **[std]**.

    0.70 on twelve of the thirteen model points, against a recalled market range of
    0.50 - 0.80.  This is the *Beitragsverrechnung*: the anticipated *Ueberschuss*
    credited against the premium in advance under § 153 VVG through § 176, with the MindZV
    risk-result minimum allocation behind it.  Holding it constant is the model's single
    largest discretionary assumption; the insurer may reduce the credit as far as the
    *Bruttobeitrag* and no further, and across the recalled range collected premium moves
    by more than 40 % either way.

    The *Beitragsverrechnung* is one of several uses of the same surplus share.  Where the use
    ``surplus_use()`` is one of ``("bar", "bonusrente")`` the cell returns 1.0: the customer
    pays the full *Bruttobeitrag*. Under ``bar`` the share the column states is paid out
    instead, as :func:`surplus_share_inst_pp` and :func:`surplus_payout` say; under
    ``bonusrente`` the same share raises the insured *BU-Rente* instead, as
    :func:`bonus_rente_share` and :func:`rente_inception_pp` say.  On every other use,
    ``beitragsverrechnung`` among them, the column is read unchanged.
    """
    if surplus_use() in ("bar", "bonusrente"):                       # noqa: F821
        return 1.0
    return float(model_point()["beitragsverrechnung"])


def au_klausel():
    """Whether the *AU-Klausel* is elected.

    The clause pays on a certificate of six months' *Arbeitsunfaehigkeit* without a BU
    determination.  Carried as machinery whose effect runs entirely through
    :func:`au_uplift`, which ships at 1.00 everywhere, so the switch is demonstrably inert
    until a user supplies a number.
    """
    return bool(model_point()["au_klausel"])


def au_uplift():
    """upsilon: the inception uplift when the *AU-Klausel* is on; 1.00 when it is off.

    **Shipped at 1.00 everywhere** — no source in this library's corpus quantifies what
    the clause adds to the incidence, and inventing a loading would be worse than leaving
    the machinery visibly inert.  It is one of the three multipliers composed into
    :func:`inc_rate` and the only one that can be switched off by a model point column.
    """
    if not au_klausel():
        return 1.0
    return float(model_point()["au_uplift"])


def wiedereingliederung_m():
    """The *Wiedereingliederungshilfe*, expressed in monthly *Renten*; 0 switches it off.

    Paid on the **completion** of the run-off, so a life that dies inside the run-off
    never returns to work and is paid nothing.  Paying it on every recovery instead
    overstates it, and the difference is exactly the run-off's own mortality.
    """
    return int(model_point()["wiedereingliederung_m"])


# --- the time frame ---

def horizon_age():
    """The attained age at which the projection ends: ``cover_end_age()``, the *Endalter*.

    So the core's ``proj_len() = 12 x (cover_end_age() - issue_age()) -
    duration_m_init()``: cover ceases at attained age ``cover_end_age()``, so the last
    projected month is the last month of attained age ``cover_end_age() - 1``, index
    ``proj_len() - 1``.  On the anchor cell that is ``12 x (67 - 30) = 444`` monthly rows,
    the last of them ``t = 443``.

    Override reason: cover ceases at ``cover_end_age()``, products/berufsunfaehigkeit/technical-notes.md:59
    """
    return cover_end_age()


def horizon_rest_mth():
    """The months past the anniversary of the *Endalter* at which the frame ends.

    ``end_month_offset(cover_end_month())``: 0 where the cover ends on the anniversary of
    :func:`cover_end_age`, the neutral value; else the months to the start of the calendar
    month :func:`cover_end_month` on or after it, where the cover ends.

    Override reason: the horizon is an age, reached on a policy anniversary, not the policy
    term, and the calendar month of the cover's end moves it, docs/core.md
    """
    return end_month_offset(cover_end_month())


def first_len():
    """The **number of months** in the **first-order pricing run**, from inception.

    ``12 x (cover_end_age() - issue_age())``, which is ``proj_len() +
    duration_m_init()``, so the run is ``s = 0 ... first_len() - 1``.
    :func:`pols_actv_first` admits ``s == first_len()`` as well, the month past the end,
    exactly as the roll-forward checks read ``t == proj_len()`` on the main frame.  The
    shadow ledgers run over the contract's original term whatever duration the model point
    has already run, because the *Bruttobeitrag* was struck at inception and does not
    change afterwards.  The months :func:`horizon_rest_mth` past the anniversary of the
    *Endalter* are added where the cover ends in a calendar month.
    """
    return 12 * (cover_end_age() - issue_age()) + horizon_rest_mth()


def clock_offset_mth():
    """The policy months completed at ``t = 0``, ``duration_m_init()``.

    So the core's ``duration_mth(t) = duration_m_init() + t``, u(t), the elapsed policy
    months at the start of month t.  Defined for negative ``t`` as well, because
    :func:`bu_rente_pp` reads it there to recover the insured *BU-Rente* at the onset of a
    claim that began before the valuation date.

    Override reason: ``t = 0`` is the valuation month for an in-force point, not the month
    of issue, so the completed months add ``duration_m_init()``,
    products/berufsunfaehigkeit/technical-notes.md:56
    """
    return duration_m_init()


def duration(t):
    """The completed policy years at the start of month t, ``max(0, duration_mth(t)) // 12``.

    Floored at zero elapsed months, so that a negative ``t`` reaching back before inception
    reads as policy year 1, ``policy_year(t) = duration(t) + 1``, rather than as a year 0
    the tariff never had, and as the issue age, ``age(t) = issue_age() + duration(t)``.
    Both step at the **policy anniversary** rather than at a birthday the model does not
    carry **[std]**; every rate lookup in the model is keyed by this age.

    Override reason: a disability cohort is paid the insured amount of its onset month
    ``t - z``, which can precede inception, so the elapsed months are floored at 0,
    products/berufsunfaehigkeit/technical-notes.md:58
    """
    return max(0, duration_mth(t)) // 12


def age_first(s):
    """The attained age at month s of the **first-order pricing run**.

    ``issue_age() + s // 12``: the shadow ledgers run from inception, so their age clock
    ignores ``duration_m_init()``.
    """
    return issue_age() + max(0, s) // 12


def policy_year_first(s):
    """The policy year containing month s of the **first-order pricing run**, 1-based."""
    return max(0, s) // 12 + 1


def claim_year(z):
    """The claim year containing claim duration z, 1-based and capped at the table's last row.

    ``(z - 1) // 12 + 1``, capped at the table's last claim year,
    ``data.claim_duration_last_year()``: rows 1-10 of *claim_duration_table.csv* are claim
    years 1-10 and row 11 is the ultimate.  Duration ``z = 1`` is the first month a claim
    can be paid, so ``z = 1 ... 12`` is claim year 1 and ``z = 13`` opens claim year 2.
    """
    return min(data.claim_duration_last_year(), max(1, (z - 1) // 12 + 1))  # noqa: F821


def seed_claim_dur():
    """The claim-duration cohort the initial population occupies, or 0 if it is not seeded.

    ``claim_duration_m_init() + 1`` on a ``claim`` model point, 0 on a ``none`` one: a
    claim whose onset was ``claim_duration_m_init()`` months before the valuation month is
    in its next month of duration at the start of it, exactly as a claim recognised at the
    end of month ``t`` sits at ``z = 1`` at the start of month ``t + 1``.

    ``claim_duration_m_init()`` is the core's read of the model point's column of that
    name, the months since the onset of the BU at ``t = 0``; the column is zero on every
    ``none`` point.  A ``claim_limited`` point is seeded as a ``claim`` one.
    """
    return (claim_duration_m_init() + 1
            if claim_status() in ("claim", "claim_limited") else 0)


def max_claim_dur():
    """The longest claim duration the cohort vectors have to carry.

    ``proj_len() + seed_dur_reach() + 1``.  A cohort seeded at ``seed_claim_dur()``
    reaches ``seed_claim_dur() + proj_len()`` at ``t = proj_len()``, the month past the
    end of the frame that the roll-forward checks read, and the extra element is what
    makes the duration shift lossless — the last slot is structurally zero, so nothing
    falls off the end.  :func:`seed_dur_reach` is :func:`seed_claim_dur` but where a claim
    of the pending ledger reaches further.
    """
    return proj_len() + seed_dur_reach() + 1


def cohort_len(t):
    """The number of claim-duration cohorts that can be non-zero at the start of month t.

    ``min(max_claim_dur(), t + seed_dur_reach() + 1)``.  The vectors are truncated to this
    length rather than carried at full :func:`max_claim_dur` from month zero, which is
    purely a cost decision: :func:`pols_dis_dur` returns zero past the end of the array, so
    nothing about the two-dimensional view changes.
    """
    return min(max_claim_dur(), t + seed_dur_reach() + 1)


def cohort_len_first(s):
    """The cohort-vector length in the first-order pricing run at month s.

    ``min(first_len() + 1, s + 1)``: the shadow chain always starts as a new-business
    active life, so it carries no seeded claim and its first cohort appears at ``s = 1``.
    """
    return min(first_len() + 1, s + 1)


def cohort_year_idx(n):
    """The claim-year index of the first ``n`` claim-duration cohorts, capped at the last row.

    ``np.minimum(np.arange(n) // 12, data.claim_duration_last_year() - 1)``, the cap 10 on
    the shipped table: cohort ``z = 1 .. n`` reads the rate of its claim year, the table's
    last (the eleventh) standing for every later one.  The disabled ledgers of both
    orders and their exits read it at their full length, :func:`max_claim_dur` and
    ``first_len() + 1``, and slice it to the month's vector, ``[:m]``, which is the same
    array at length ``m``; keyed by the full length rather than by ``m``,
    it is built once per contract and order rather than once per month.  Read-only: the
    array is shared by every reader, so it is returned with ``setflags(write=False)`` and a
    write into it or into a slice raises ``ValueError``.
    """
    idx = np.minimum(np.arange(n) // 12, data.claim_duration_last_year() - 1)  # noqa: F821
    idx.setflags(write=False)
    return idx


def cohort_anniv_step(n):
    """The *Leistungsdynamik* step of the first ``n`` cohorts as they age one month.

    ``np.where(np.arange(1, n + 1) % 12 == 0, 1.0 + annuity_esc_rate(), 1.0)``: the value
    of a cohort moving into slot ``z + 1`` steps up by ``1 + annuity_esc_rate()`` where
    ``z + 1`` is a claim anniversary.  Read at the full length and sliced like
    :func:`cohort_year_idx`, and read-only like it (``setflags(write=False)``).
    """
    step = np.where(np.arange(1, n + 1) % 12 == 0,
                    1.0 + annuity_esc_rate(), 1.0)
    step.setflags(write=False)
    return step


# --- the rate tables, keyed by age ---

def inc_rate_at_age(x):
    """i(x): the table *Invalidisierungswahrscheinlichkeit* at attained age x, per year.

    A lookup into *inception_table.csv*, clamped to the table's range 18-66, at the rows of
    the point's generation (``table_generation``): generation 1994 reads the Verbandstafel 1990
    rates, a multiple of the rows of every generation by age, and generations 2022 and 2025
    read the DAV 2021 I rates, the same kind of multiple (decision of the owner,
    2026-11-30).  **[std]**
    and **gross of declinature**: ``accept_factor`` sits on top of it, and a
    replacement table already net of declinature must be used with that factor at 1.00 or
    the *Anerkennungsquote* is counted twice.
    """
    lo, hi = data.inception_table_ages()                             # noqa: F821
    table = data.inception_table_dict_of(                            # noqa: F821
        table_generation(data.inception_table_generations()))        # noqa: F821
    return float(table["inc_rate"][min(max(x, lo), hi)])


def mort_be_factor():
    """The step from the first-order death table to the best estimate of active lives, 0.75.

    The active-lives death rates are those of the tariff's table, ``mort_table`` in
    *param_tariff_type.csv*, read through the core's ``mort_rate_at_age(x)`` from the table
    factory on the model point's sex; the factor stands on them in the core's
    ``mort_rate(t)``, which rolls the *aktiv* ledger **and the § 174 run-off**, whose lives
    have recovered and are no longer impaired lives.  It acts on that table only: the
    table of the lives in claim stands at the best-estimate level
    (:func:`mort_rate_dis_at_age`).

    Override reason: the best estimate of active lives is 0.75 of the first-order death
    table, a tariff parameter in *param_tariff_type.csv*,
    products/berufsunfaehigkeit/technical-notes.md:531
    """
    return param("mort_be_factor")                                   # noqa: F821


def mort_rate_dis_at_age(sex_code, x):
    """q^i(x, d): the table disabled-lives mortality rates of ``sex_code`` at attained age x,
    per year, by claim year, as a tuple.

    ``tables.q`` at the keyed access of the role of the lives in claim,
    ``table_access("mort_dis_table", sex_code)``, the row of the product's
    ``param_table_keys.csv`` for the point's generation, the sex and the smoker status, else
    the tariff's table, ``mort_dis_table`` in *param_tariff_type.csv*, at age shift 0 and
    factor 1 (``docs/core.md``, "The keyed table access", rule 3).  The table is read at the
    attained age plus the access's age shift and at each claim year 1 to
    ``data.claim_duration_last_year()`` as the table's ``duration``, the rate times the
    access's factor, capped at 1, a rate of 1 passing through, and indexed by
    ``claim_year(z) - 1``: the table is select on the claim year, 3.0 times its ultimate
    level in the first year of a claim falling to 1.2 times from the sixth, and it is
    distinct by sex. Generation ``1994`` reads ``vt1990ti_proxy``, the Verbandstafel 1990
    proxy built alike, through the keyed access (decision of the owner, 2026-11-30).  The product's one read of the table factory besides the core's
    hooks, which read the table of the active lives.  The age is not clamped: the table
    covers the ages 18 to 120.  **Using one rate for both states is a numbered pitfall**,
    which is why the two are two tables.  See :func:`recov_rates` for why it is a tuple.
    """
    access = table_access("mort_dis_table", sex_code)                # noqa: F821
    if not access:
        access = (param("mort_dis_table"), 0, 1.0)                   # noqa: F821
    table, age_shift, factor = access
    rates = [tables.q(table, sex_code, x + age_shift, duration=year)  # noqa: F821
             for year in range(1, data.claim_duration_last_year() + 1)]  # noqa: F821
    return tuple(1.0 if q >= 1.0 else min(1.0, factor * q) for q in rates)


def recov_rates():
    """The eleven annual reactivation rates by claim year, as a tuple.

    Read once from *claim_duration_table.csv*, claim years 1 to
    ``data.claim_duration_last_year()``, and indexed by ``claim_year(z) - 1``.  The
    table itself is the object the projection uses; this cells exists so that the file is
    turned into a tuple once rather than once per cohort, which on a 444-month projection
    with 445 cohorts is the difference between a lookup and a quarter of a million of
    them.
    """
    table = data.claim_duration_table_dict_of(                       # noqa: F821
        table_generation(data.claim_duration_table_generations()))   # noqa: F821
    rates = table["recov_rate"]
    return tuple(float(rates[y])
                 for y in range(1, data.claim_duration_last_year() + 1))  # noqa: F821


# --- the best-estimate rates as composed ---

def inc_rate_base(t):
    """i(x(t)): the **table** inception rate at month t, before every multiplier.

    Published separately from :func:`inc_rate` so that the composition
    ``inc_rate = inc_rate_base x occ_factor x accept_factor x au_uplift`` is visible and
    testable rather than buried in one formula.
    """
    return inc_rate_at_age(age(t))


def rating_add_rate():
    """The additive rise of the annual inception rate, ``rating_add_permille`` / 1000.

    A rate per year, read from the model point's per-mille column of the same name; 0.0 on
    the neutral point, where no rule applies and no error is raised.  A negative value is
    not a rating and raises ``ValueError``.
    """
    v = float(model_point()["rating_add_permille"])
    if v < 0.0:
        raise ValueError("invalid rating_add_permille")
    return v / 1000.0


def rating_inc_factor():
    """The medical factor on the onset of a claim, the model point's ``rating_inc_factor``.

    A float; 1.0 on the neutral point, where no rule applies and no error is raised.  A
    value below 1.0 is not a loading and raises ``ValueError`` naming the column.  It acts
    in the second order only (:func:`inc_contract_factor`); the premium carries
    ``rating_factor`` instead.
    """
    v = float(model_point()["rating_inc_factor"])                    # noqa: F821
    if v < 1.0:
        raise ValueError("invalid rating_inc_factor")
    return v


def abstract_referral():
    """Whether the insured may be referred to another occupation in the abstract, 1 or 0.

    From the model point's ``abstract_referral`` column, a column of the class; 0, the
    neutral value, leaves :func:`inc_terms_factor` and :func:`recov_terms_factor` unchanged.
    """
    return int(model_point()["abstract_referral"])


def prognosis_m():
    """The prognosis period of the *Berufsunfaehigkeit* in months, 0, 6 or 36; 6 the neutral value.

    From the model point's ``prognosis_m`` column, a column of the class: 36 is the three
    years of the older terms, 0 a lasting disability, 6 the six months of today's terms.  Any
    other value raises ``ValueError`` naming the column.  Read by :func:`inc_terms_factor`.
    """
    v = int(model_point()["prognosis_m"])
    if v not in (0, 6, 36):
        raise ValueError("invalid prognosis_m")
    return v


def claim_cause():
    """The cause of the claim of the contract, the model point's ``claim_cause``, a class column.

    ``unknown``, the neutral value, where the cause is not recorded; the six other values
    are the causes that carry a factor of their own on the reactivation in the best
    estimate, read by :func:`recov_terms_factor` and by that cell alone.
    """
    return str(model_point()["claim_cause"])


def inc_terms_factor():
    """The factor of the terms of the contract on the onset of a claim, in both orders.

    The place where a rule hangs in its factor from the terms of the contract: it multiplies
    its factor into this cell, which :func:`inc_contract_factor_first` returns and
    :func:`inc_contract_factor` takes after the medical factor.  Where :func:`abstract_referral`
    is 1 the factor is ``param("inc_factor_abstract_referral")``, 0.95; where
    :func:`prognosis_m` is 36 it is ``param("inc_factor_prognosis_36")``, 0.90, and where it is
    0 ``param("inc_factor_prognosis_lasting")``, 0.80; the factors multiply.  Elsewhere the
    factor is 1.0, the neutral value, and the item is not read.
    """
    factor = 1.0
    if abstract_referral() == 1:
        factor = factor * float(param("inc_factor_abstract_referral"))  # noqa: F821
    p = prognosis_m()
    if p == 36:
        factor = factor * float(param("inc_factor_prognosis_36"))  # noqa: F821
    elif p == 0:
        factor = factor * float(param("inc_factor_prognosis_lasting"))  # noqa: F821
    return factor


def recov_terms_factor():
    """The factor of the terms of the contract and of the claim on the reactivation in the
    best estimate.

    The place where a rule hangs in its factor on the end of a claim by recovery:
    :func:`recov_contract_factor` returns it.  Where :func:`abstract_referral` is 1 the factor
    is ``param("recov_factor_abstract_referral")``, 1.10.  Where :func:`claim_cause` is not
    ``unknown`` it multiplies in ``param("recov_factor_" + claim_cause())``, the item of the
    cause: 0.80 for psyche, 1.20 for bewegungsapparat, 0.60 for krebs, 0.90 for
    herz_kreislauf, 1.30 for unfall and 1.00 for sonstige.  Elsewhere the factor is 1.0, the
    neutral value, and no item is read; with ``claim_cause`` ``unknown`` the cell keeps its
    value from the abstract referral alone and reads no cause item.
    """
    factor = 1.0
    if abstract_referral() == 1:
        factor = factor * float(param("recov_factor_abstract_referral"))  # noqa: F821
    cause = claim_cause()
    if cause != "unknown":
        factor = factor * float(param("recov_factor_" + cause))          # noqa: F821
    return factor


def inc_contract_factor():
    """The factor of the contract on the best-estimate inception rate.

    ``rating_inc_factor() x inc_terms_factor()``.  Override reason: the core's hook is 1.0;
    the product loads the best-estimate onset of a claim with the medical factor and with the
    factor of the terms of the contract.
    """
    return rating_inc_factor() * inc_terms_factor()


def inc_contract_factor_first():
    """The factor of the contract on the first-order inception rate.

    ``inc_terms_factor()``.  Override reason: the first order carries the factor of the terms
    of the contract but not the medical factor, which the premium takes through
    ``rating_factor``.
    """
    return inc_terms_factor()


def recov_contract_factor():
    """The factor of the contract on the best-estimate reactivation rate.

    ``recov_terms_factor()``.  Override reason: the core's hook is 1.0; the product takes the
    factor of the terms and of the claim from the cell where a rule hangs it in.
    """
    return recov_terms_factor()


def inc_rate_rated(rate):
    """``rate`` with the additive rise of :func:`rating_add_rate` added, capped at 1.

    The rise comes after every factor the rate carries, in both orders:
    ``min(1, rate + rating_add_rate())``.  The rise is a rise in the **annual** probability
    of an active life becoming *berufsunfaehig*, so the monthly rate follows from it as
    before.  On the neutral point the rate passes through unchanged.  Tod, Reaktivierung and
    Leistungsbezug are not touched.
    """
    add = rating_add_rate()
    if add == 0.0:
        return rate
    return min(1.0, rate + add)


def inc_rate(t):
    """The **composed** annual inception rate at month t.

    ``inc_rate_base(t) x occ_factor() x accept_factor x au_uplift() x inc_contract_factor()``,
    then the additive rise of the rating, :func:`inc_rate_rated`, capped at 1.  The
    multiplicative factors of the tariff are the **three** named ones, the fourth the
    core's factor of the contract, 1.0, the neutral value.  ``rating_factor`` is deliberately
    not among them: it loads the *Bruttobeitrag* and leaves every claim untouched.  The
    additive rise (``rating_add_permille``, 0 on the neutral point) is the one rating that
    does reach the claims.  Publishing the composition explicitly is what makes a substituted
    table that is already net of declinature visible rather than silent.
    """
    return inc_rate_rated(
        inc_rate_base(t) * occ_factor() * param("accept_factor") * au_uplift()  # noqa: F821
        * inc_contract_factor())                                     # noqa: F821


def inc_rate_mth(t):
    """i_m(t): the monthly inception rate, ``1 - (1 - inc_rate(t))^(1/12)`` **[std]**."""
    return 1.0 - (1.0 - inc_rate(t)) ** (1.0 / 12.0)


def mort_rate_dis(t, z):
    """q^i(x(t), z): the **annual** disabled-lives mortality rate at month t, duration z.

    ``mort_rate_dis_at_age(sex(), age(t))[claim_year(z) - 1]``: the rate of the table of
    the lives in claim on the model point's own sex at the claim year, without a factor,
    since that table stands at the best-estimate level.  Disabled-lives mortality is
    select on **claim duration**, not on attained age alone, and a model that drops the
    duration dimension understates deaths in exactly the months where the claim reserve is
    largest.  It is another table than that of :func:`mort_rate` and is never read for an
    active life.
    """
    return mort_rate_dis_at_age(sex(), age(t))[claim_year(z) - 1]


def mort_rate_dis_mth(t, z):
    """q^i_m(t, z): the monthly disabled-lives mortality rate at month t, duration z.

    ``1 - (1 - mort_rate_dis(t, z))^(1/12)``.  This is the published two-dimensional
    view; the ledger recursions read :func:`mort_rate_dis_mth_year` at ``age(t)`` instead,
    which is the same eleven numbers held once per attained age rather than once per cohort.
    """
    return 1.0 - (1.0 - mort_rate_dis(t, z)) ** (1.0 / 12.0)


def mort_rate_dis_mth_year(x):
    """The eleven monthly disabled-lives mortality rates at attained age x, by claim year.

    ``mort_rate_dis_mth(t, z)`` depends on ``z`` only through ``claim_year(z)`` and on
    ``t`` only through ``age(t)``, so the whole cohort vector needs eleven numbers per
    year of age rather than one per cohort and month: the twelfth of the table's rate on
    the own sex at each claim year 1 to ``data.claim_duration_last_year()``.  This is what
    the disabled-ledger recursions read, at ``age(t)``; :func:`mort_rate_dis_mth` is the
    addressable view of the same numbers and the two agree by construction.
    """
    return tuple(1.0 - (1.0 - q) ** (1.0 / 12.0) for q in mort_rate_dis_at_age(sex(), x))


def recov_rate(z):
    """r(z): the **annual** *Reaktivierungswahrscheinlichkeit* at claim duration z.

    ``recov_rates()[claim_year(z) - 1] x recov_contract_factor()``, the core's factor of the
    contract 1.0: 0.250 in the first claim year, 0.130 in the
    second, and 0.006 from the eleventh.  **The front-loading is the point** — a claim
    that survives its first two years is very likely to run to the *Leistungsendalter* —
    and a flat rate is a modelling error rather than a simplification, worth roughly a
    factor of two on projected benefit in either direction.

    This one rate covers both recovery and *konkrete Verweisung*.  They end the benefit
    the same way, through the same *Nachpruefung*, with the same three-month run-off, and
    no public data separates them, so the model publishes exactly one
    claim-termination-other-than-death rate.
    """
    return recov_rates()[claim_year(z) - 1] * recov_contract_factor()  # noqa: F821


def recov_rate_mth(z):
    """r_m(z): the monthly reactivation rate, ``1 - (1 - recov_rate(z))^(1/12)`` **[std]**."""
    return 1.0 - (1.0 - recov_rate(z)) ** (1.0 / 12.0)


def recov_rate_mth_year():
    """The eleven monthly reactivation rates by claim year, as a tuple.

    Constant in ``t``, because the shipped reactivation basis carries no age-at-disablement
    dimension — DAV 1997 RI does, and that absence is named rather than hidden.  The
    disabled-ledger recursions read this; :func:`recov_rate_mth` is the addressable view.
    Each rate is times the core's factor of the contract, ``recov_contract_factor()``.
    """
    factor = recov_contract_factor()                                 # noqa: F821
    return tuple(1.0 - (1.0 - r * factor) ** (1.0 / 12.0) for r in recov_rates())


# --- the first-order (pricing) rates ---

def inc_rate_first(s):
    """The **annual** first-order inception rate at month s of the pricing run.

    ``inc_rate_at_age(age_first(s)) x occ_factor() x accept_factor x au_uplift() x
    inc_load_first x inc_contract_factor_first()``, the last the core's first-order factor of
    the contract, 1.0, and then the additive rise of the rating, :func:`inc_rate_rated`, capped
    at 1.  Prudence for a disability product means a **higher** incidence, so
    the load is above one: a claim that starts more often.  The load is the premium's,
    ``param_basis("prem", "inc_load_first")``: the set of the purpose ``prem`` in the
    product's ``param_basis.csv`` where it holds the item, else the tariff type's.  The
    additive rise is the same model point column as in :func:`inc_rate`, so the premium
    equivalence and the reserve carry it as the claims do.
    """
    return inc_rate_rated(
        inc_rate_at_age(age_first(s)) * occ_factor()
        * param("accept_factor") * au_uplift()                       # noqa: F821
        * param_basis("prem", "inc_load_first")                      # noqa: F821
        * inc_contract_factor_first())                               # noqa: F821


def inc_rate_first_mth(s):
    """The monthly first-order inception rate at month s of the pricing run."""
    return 1.0 - (1.0 - inc_rate_first(s)) ** (1.0 / 12.0)


def recov_rate_first(z):
    """The **annual** first-order reactivation rate at claim duration z.

    ``recov_rates()[claim_year(z) - 1] x recov_load_first x recov_contract_factor_first()``,
    and the load is **below** one: prudence means a claim that ends less often and therefore
    lasts longer.  The load is the premium's, ``param_basis("prem", "recov_load_first")``;
    the factor of the contract is the core's first-order one, 1.0, not the best estimate's.
    """
    return (recov_rates()[claim_year(z) - 1]
            * param_basis("prem", "recov_load_first")                # noqa: F821
            * recov_contract_factor_first())                         # noqa: F821


def recov_rate_first_mth(z):
    """The monthly first-order reactivation rate at claim duration z."""
    return 1.0 - (1.0 - recov_rate_first(z)) ** (1.0 / 12.0)


def recov_rate_first_mth_year():
    """The eleven monthly first-order reactivation rates by claim year, as a tuple, at the
    premium's load ``param_basis("prem", "recov_load_first")`` and the core's first-order
    factor of the contract ``recov_contract_factor_first()``."""
    load = param_basis("prem", "recov_load_first")                   # noqa: F821
    factor = recov_contract_factor_first()                           # noqa: F821
    return tuple(1.0 - (1.0 - r * load * factor) ** (1.0 / 12.0)
                 for r in recov_rates())


def mort_tariff_unisex():
    """Whether the first-order rate reads the unisex blend of the two sexes (1) or the table
    of the insured's own sex (0).

    The item ``mort_tariff_unisex`` of the product's param_tariff_type.csv, 1, the neutral
    value; the generations of the own sex carry 0 in param_keyed.csv, so the first-order
    rates of their points read the sex of the life, and the premium of those contracts
    moves with it.

    Override reason: BU reads the tariff's choice of its first-order rate, an item of its
    param_tariff_type.csv and param_keyed.csv, docs/core.md
    """
    return int(param("mort_tariff_unisex"))                          # noqa: F821


def mort_rate_first_at_age(x):
    """The **annual** first-order active-lives mortality rate at attained age x.

    ``mort_rate_tariff_at_age(x) x mort_actv_load_first``: the core's unisex blend of the
    table of the active lives, since sex must not enter the premium, times a load
    **below** one: on this contract an active death releases a liability, so it is
    favourable to the insurer and a prudent basis does not anticipate it.  The load stands
    on the first-order death table, not on the best estimate, and puts the rate 20 % below
    the best estimate of the blend.  The same reasoning is why the first-order basis
    carries **no lapse at all**.  A blend of 1, the table's closing age or its cap, is a
    certainty and passes through as 1, whatever the load.
    """
    q = mort_rate_tariff_at_age(x, "prem")
    if q >= 1.0:
        return 1.0
    return min(1.0, q * param_basis("prem", "mort_actv_load_first"))  # noqa: F821


def mort_rate_first_mth(s):
    """The monthly first-order active-lives mortality rate at month s of the pricing run.

    ``1 - (1 - mort_rate_first_at_age(age_first(s)))^(1/12)``.
    """
    return 1.0 - (1.0 - mort_rate_first_at_age(age_first(s))) ** (1.0 / 12.0)


def mort_rate_dis_first_at_age(x):
    """The **annual** first-order disabled-lives mortality rates at attained age x, by claim
    year, as a tuple.

    ``unisex_blend(q_M, q_F) x mort_dis_load_first`` at each claim year, the two rates
    those of :func:`mort_rate_dis_at_age` for the two sexes at the same age and claim
    year, each at its keyed access, where the tariff's ``mort_tariff_unisex()`` is 1: sex
    must not enter the premium; the rates of the insured's own sex, ``sex()``, where it is
    0.  The load is again **below** one so that claims run longer on the pricing basis than
    on the best-estimate one.  A blend of 1 passes through as 1, whatever the load.
    """
    load = param_basis("prem", "mort_dis_load_first")                # noqa: F821
    if not mort_tariff_unisex():                                     # noqa: F821
        blends = list(mort_rate_dis_at_age(sex(), x))                # noqa: F821
    else:
        blends = [unisex_blend(q_m, q_f) for q_m, q_f in zip(mort_rate_dis_at_age("M", x),
                                                            mort_rate_dis_at_age("F", x))]
    return tuple(1.0 if q >= 1.0 else min(1.0, q * load) for q in blends)


def mort_rate_dis_first_mth(s, z):
    """The monthly first-order disabled-lives mortality rate at month s, duration z.

    ``1 - (1 - mort_rate_dis_first_at_age(age_first(s))[claim_year(z) - 1])^(1/12)``, the
    addressable view of :func:`mort_rate_dis_first_mth_year`.
    """
    return 1.0 - (1.0 - mort_rate_dis_first_at_age(age_first(s))[claim_year(z) - 1]) ** (1.0 / 12.0)


def mort_rate_dis_first_mth_year(x):
    """The eleven monthly first-order disabled-mortality rates at attained age x, by claim year.

    Keyed by age rather than by month, as :func:`mort_rate_dis_mth_year`: the shadow
    ledgers read it at ``age_first(s)``, which changes once a year.
    """
    return tuple(1.0 - (1.0 - q) ** (1.0 / 12.0) for q in mort_rate_dis_first_at_age(x))


# --- benefit and premium amounts ---

def dyn_steps(y):
    """The number of *Beitragsdynamik* steps up to the policy year with the counter ``y``, 0 in the first.

    ``y`` on a point whose :func:`dyn_end_m` is 0, which never ends; else
    ``min(y, (dyn_end_m() - 1) // 12)``: the step at the start of policy year ``j`` (``j``
    from 1) falls in policy month ``12 j + 1``, and it is taken only if that month does not
    lie after :func:`dyn_end_m`. The premium and the insured *BU-Rente* keep the level of the
    last step after that month. :func:`dyn_end_m` is an end, not an event, so this cell does
    not read the event columns or the valuation date.
    """
    end = dyn_end_m()                                                # noqa: F821
    if end == 0:
        return y
    return min(y, (end - 1) // 12)


def dyn_factor(t):
    """(1 + g_B)^n(t): the *Beitragsdynamik* factor at t, with n the steps of :func:`dyn_steps`.

    ``n = dyn_steps(y(t) - 1)``, the policy year containing t less one, capped at the last
    step of :func:`dyn_end_m`. 1.0 throughout on the ``level`` form, and where
    ``dyn_end_m`` is 0 it is the uncapped ``(1 + g_B)^(y(t) - 1)``. It escalates the insured
    *BU-Rente* and the annual *Bruttobeitrag* **together**, on the **policy** anniversary — a
    different quantity and a different clock from :func:`leistungsdyn_factor`.
    """
    return (1.0 + beitragsdyn_rate()) ** dyn_steps(policy_year(t) - 1)


def dyn_factor_first(s):
    """The *Beitragsdynamik* factor at month s of the first-order pricing run, read through
    :func:`dyn_steps` as :func:`dyn_factor` is, so that the equivalence prices the same
    capped stream the projection pays."""
    return (1.0 + beitragsdyn_rate()) ** dyn_steps(policy_year_first(s) - 1)


def benefit_index_type():
    """Whether the *Leistungsdynamik* is a fixed rate or follows an index, ``fixed`` or ``index``.

    From the model point's ``benefit_index_type`` column, a column of the class; ``fixed``, the
    neutral value, leaves :func:`annuity_esc_rate` at the model point's own rate.  Any other
    value raises ``ValueError`` naming the column.  Read by :func:`annuity_esc_rate`.
    """
    v = str(model_point()["benefit_index_type"])
    if v not in ("fixed", "index"):
        raise ValueError("invalid benefit_index_type")
    return v


def annuity_esc_rate():
    """g_L: the annual escalation of the *BU-Rente* in payment; 0 = none.

    Where :func:`benefit_index_type` is ``index`` it is ``param("benefit_index_rate")``, 0.02:
    the *Leistungsdynamik* follows an index, the consumer price index or the adjustment of the
    statutory pensions, so the annuity in payment rises each year by the change of that index
    rather than by an agreed rate.  The rate is the same in the first order, as the tariff
    prices the escalation.  Elsewhere it is the core's read of the model point's
    ``annuity_esc_rate`` column, and no index item is read.

    Override reason: an index-linked *Leistungsdynamik* takes the index rate of the tariff, an
    item of its param_tariff_type.csv, products/berufsunfaehigkeit/technical-notes.md
    """
    if benefit_index_type() == "index":
        return float(param("benefit_index_rate"))                    # noqa: F821
    return float(model_point()["annuity_esc_rate"])                  # noqa: F821


def leistungsdyn_factor(z):
    """(1 + g_L)^((z - 1) // 12): the *Leistungsdynamik* factor at claim duration z.

    Steps on each anniversary of the **onset**: cohorts ``z = 1 ... 12`` are paid the
    amount they came in on, ``z = 13 ... 24`` are paid 1.02 times it, and so on.  A model
    that steps this on the policy anniversary has the wrong clock.

    ``g_L`` is the core's ``annuity_esc_rate()``, the model point's column of that name: the
    annual escalation of the *BU-Rente* **in payment**.  Compounding 2 % over a claim that
    can run thirty years raises the final payment to about 1.70x the first.
    """
    return (1.0 + annuity_esc_rate()) ** ((z - 1) // 12)


def bu_rente_pp(t):
    """R(t): the **insured** monthly *BU-Rente* at month t, in euros.

    ``bu_rente_mth_at(t) x dyn_factor(t)``, so it is constant on the ``level`` form and
    escalates on the policy anniversary on the ``dynamik`` one; :func:`bu_rente_mth_at` is
    the agreed amount of the month, :func:`bu_rente_mth` where no change is agreed.  It is the amount a claim
    incepting at ``t`` comes into payment on; once in payment the amount leaves this cells
    behind and moves at :func:`leistungsdyn_factor` instead.  Defined for negative ``t``,
    where it returns the policy-year-1 amount, so that a claim seeded at ``t = 0`` on an
    in-force point can recover the amount it came in on.

    In a month in which the contract is free of premium, the core's ``is_prem_free(t)``
    (``paid_up``, or ``dormant``, which BU computes as paid-up), it is the paid-up *BU-Rente*
    :func:`pup_rente_mth`, the amount the reserve of the month of the *Beitragsfreistellung*
    buys, without the *Beitragsdynamik* and the agreed changes after it.

    In the paying contract, from the end of a premium pause that lowers the benefit
    (:func:`pause_benefit_end_mth`, ``duration_mth(t) >= pause_benefit_end_mth()``) the amount
    is lower by the fixed euro amount :func:`pause_rente_cut_mth`, floored at 0.0; a claim in
    payment keeps its amount, a claim incepting from then on comes into payment on the lower
    one.
    """
    if is_prem_free(t):                                              # noqa: F821
        return pup_rente_mth()
    if pause_benefit_end_mth() >= 0 and duration_mth(t) >= pause_benefit_end_mth():  # noqa: F821
        return max(0.0, bu_rente_mth_at(t) * dyn_factor(t) - pause_rente_cut_mth())
    return bu_rente_mth_at(t) * dyn_factor(t)


def pause_effect():
    """What a premium pause reduces, from the model point's ``pause_effect`` column, as text;
    ``benefit``, the neutral value.

    The read cell of the column.  :func:`pause_benefit_end_mth` reads it: ``benefit`` and
    ``reserve`` lower the *BU-Rente* after the pause; :func:`deferral_from_pause` reads it:
    ``premium`` settles the pause as an interest-free deferral of the premium. Every other
    value changes nothing here.
    """
    return str(model_point()["pause_effect"])                        # noqa: F821


def pause_benefit_end_mth():
    """The completed policy months at the end of a premium pause that lowers the benefit,
    ``duration_m_init() + pause_m_left()``; -1, the neutral value, where there is none.

    There is one where the contract is ``paused`` at the valuation date (the core's
    ``is_prem_paused(t_start())``), the pause still runs (``pause_m_left() > 0``) and
    :func:`pause_effect` is ``benefit`` or ``reserve``; in this product the two are the same
    calculation: the missed instalments are missing in the reserve and the benefit follows it.
    """
    if (is_prem_paused(t_start())                                    # noqa: F821
            and pause_m_left() > 0                                   # noqa: F821
            and pause_effect() in ("benefit", "reserve")):
        return duration_m_init() + pause_m_left()                    # noqa: F821
    return -1


def pause_missed_pp():
    """The instalments missed in the pause months from the valuation date, without interest,
    per policy; 0.0 where :func:`pause_benefit_end_mth` is -1.

    The sum over the months ``0`` to ``pause_m_left() - 1`` in which :func:`in_prem_term` and
    :func:`is_instalment_due` hold of the instalment of the month, the *Zahlbeitrag*
    ``beitragsverrechnung() x prem_gross_pp(t) x prem_freq_load_mth(t) x prem_cycle_mth(t) / 12``,
    with the *Ratenzahlungszuschlag* and the months between instalments of the month t, the
    core's cells of the month.
    """
    if pause_benefit_end_mth() < 0:
        return 0.0
    total = 0.0
    for t in range(pause_m_left()):                                  # noqa: F821
        if in_prem_term(t) and is_instalment_due(t):                 # noqa: F821
            total += (beitragsverrechnung() * prem_gross_pp(t) * prem_freq_load_mth(t)  # noqa: F821
                      * prem_cycle_mth(t) / 12.0)                    # noqa: F821
    return total


def pause_rente_cut_mth():
    """The cut of the monthly *BU-Rente* after the pause, in euros: :func:`pause_missed_pp`
    over :func:`pup_unit_value` at :func:`pause_benefit_end_mth`, the first-order value of the
    benefits per 1 EUR of monthly *BU-Rente* at the end of the pause, without premium.

    Premium and benefit are equivalent again from the end of the pause: the missed instalments
    are not paid later, the premium stays, the *BU-Rente* falls by what they would have
    bought.  A fixed amount, it does not grow with the dynamics.  0.0 where
    :func:`pause_benefit_end_mth` is -1, where that month is not before :func:`first_len` and
    where the value is not above 0.
    """
    end = pause_benefit_end_mth()
    if end < 0 or end >= first_len():
        return 0.0
    unit = pup_unit_value(end)
    if not unit > 0.0:
        return 0.0
    return pause_missed_pp() / unit


def bu_rente_changes():
    """The agreed changes of the monthly *BU-Rente*: pairs ``(m, value)``, the event month
    from which the agreed monthly *BU-Rente* is ``value``; ``()``, none.

    The hook of :func:`bu_rente_mth_at`, as the core's ``sum_assured_changes()`` is the hook
    of the sum insured (``docs/core.md``, "The agreed events", rule 4).  Empty: the product
    agrees no change of its own; a rule that raises or lowers the insured *BU-Rente* from an
    event month on (a *Nachversicherung*, an increase by the *Beitragsdynamik* agreed as an
    event, a reduction) returns the pair from the columns of its event.
    """
    return ()


def bu_rente_mth_at(t):
    """The agreed monthly *BU-Rente* in month t: :func:`bu_rente_mth` changed by
    :func:`bu_rente_changes`, the core's ``event_value``; ``bu_rente_mth()`` in every month
    where no change is agreed, also before the valuation date, where a change is past.

    A claim that begins in a month comes into payment on the amount of that month
    (:func:`rente_inception_pp`); a claim already in payment keeps its amount.
    """
    return float(event_value(bu_rente_mth(), bu_rente_changes(), t))  # noqa: F821


def bu_rente_pp_first(s):
    """The insured monthly *BU-Rente* at month s of the first-order pricing run."""
    return bu_rente_mth() * dyn_factor_first(s)


def bonus_rente_share():
    """The share by which the surplus raises the *BU-Rente* under the use ``bonusrente``.

    Zero unless ``surplus_use()`` is ``bonusrente``. Under that use the customer pays the
    full *Bruttobeitrag*, and the surplus raises the insured annuity in the ratio 1 to
    theta, with theta the model point's ``beitragsverrechnung`` as stated: the bonus is
    (1 - theta) / theta of the insured *BU-Rente*. Zero where theta is not strictly between
    0 and 1. The bonus is not guaranteed before the onset of the claim and is not part of
    the reserve of the expectancy: the first-order cells :func:`rente_inception_pp_first`
    and the reserve never read it.
    """
    if surplus_use() != "bonusrente":                                # noqa: F821
        return 0.0
    theta = float(model_point()["beitragsverrechnung"])              # noqa: F821
    if theta <= 0.0 or theta >= 1.0:
        return 0.0
    return (1.0 - theta) / theta


def rente_inception_pp(t):
    """The monthly *BU-Rente* a claim that begins at the end of month t comes into payment on.

    The amount at the onset of a cohort, ``bu_rente_pp(t) x benefit_share()``: the insured
    *BU-Rente* of the month, from the event form (:func:`bu_rente_mth_at`), times the core's
    share of the benefit a claim is paid, 1.0, the neutral value.  :func:`dis_cohorts` puts
    the month's inceptions into cohort 1 at this amount, the seeded claim of the valuation
    date reads it at the month of its onset through :func:`rente_pay_pp`, and from the onset
    on the amount in payment moves at :func:`leistungsdyn_factor`.  A rule of the amount a
    claim is paid (a degree, a *Staffel*, a waiver alone) overrides the core's
    ``benefit_share()``; a rule of the agreed annuity writes :func:`bu_rente_changes`.

    Under the use ``bonusrente`` the amount is raised by the factor ``1 + bonus_rente_share()``,
    the surplus bonus on the insured annuity, funded by the surplus and not by a premium
    rebate, since the full *Bruttobeitrag* is billed. Under every other use the factor is
    not applied.
    """
    share = bonus_rente_share()
    if share == 0.0:
        return bu_rente_pp(t) * benefit_share()                      # noqa: F821
    return bu_rente_pp(t) * benefit_share() * (1.0 + share)          # noqa: F821


def rente_inception_pp_first(s):
    """The monthly *BU-Rente* a claim that begins at the end of month s of the first-order
    pricing run comes into payment on: ``bu_rente_pp_first(s) x benefit_share()``.

    The first-order counterpart of :func:`rente_inception_pp`, read by
    :func:`dis_cohorts_first`.  The pricing run reads the agreed annuity of the conclusion,
    without the changes of :func:`bu_rente_changes`: how a change is priced is the rule's.
    """
    return bu_rente_pp_first(s) * benefit_share()                    # noqa: F821


def rente_pay_pp(t, z):
    """R_p(t, z): the monthly *BU-Rente* **in payment** at month t for the cohort at duration z.

    ``rente_inception_pp(t - z) x leistungsdyn_factor(z)``: the amount at the moment of
    onset, which for a cohort at duration ``z`` in month ``t`` is month ``t - z``,
    escalated on each anniversary of that onset.

    The projection itself carries the product of this and the cohort population in the
    value vector of :func:`dis_cohorts`, so this cells is the addressable view rather than
    the hot path.  The two agree by construction, and the identity
    ``pols_dis_dur(t, z) x rente_pay_pp(t, z)`` against that vector is a test.
    """
    return rente_inception_pp(t - z) * leistungsdyn_factor(z)


def beitragssumme_unit():
    """BS_unit: the *Beitragssumme* per 1 EUR p.a. of *Bruttobeitrag*.

    ``sum over y = 1 .. (cover_end_age() - issue_age()) of (1 + g_B)^dyn_steps(y - 1)`` — 37 on the
    anchor cell, where the *Beitragsdynamik* is off.  It is the base of the acquisition
    charge, which § 4 DeckRV caps at 25 per mille (2.5 %) of it, and it is the whole
    original term rather than the remaining one: the charge was incurred at inception.  Each
    year's premium is times the core's premium pattern ``prem_pattern(y)``, 1.0.
    """
    g = 1.0 + beitragsdyn_rate()
    return sum(g ** (y - 1) * prem_pattern(y)                        # noqa: F821
               for y in range(1, cover_end_age() - issue_age() + 1))


def rating_kind():
    """The reason for the rating, the model point's ``rating_kind`` column, as text: one of
    ``none``, ``medical``, ``occupation``, ``both`` or ``unknown``; any other value raises.

    ``none`` is the neutral value: the contract was checked without a finding and no rule
    applies.  The question cell of the risk-check cost, :func:`rating_acq_pp_once`.
    """
    v = str(model_point()["rating_kind"])
    if v not in ("none", "medical", "occupation", "both", "unknown"):
        raise ValueError("invalid rating_kind")
    return v


def rating_acq_pp_once():
    """The one-off cost of the risk check, per policy in euro: ``load_acq_pp_once`` of the
    product's ``param_tariff_type.csv``, 150 EUR, where ``rating_kind`` is not ``none``.

    The contract was checked with a finding (*Befund*) and the check is paid once at
    conclusion, in every generation and on every sales channel.  It is an acquisition cost
    of the insurer, so it enters the first-order premium through the equivalence of
    :func:`prem_gross_level_pp` as a cost in the acquisition month, and the cash flow of
    :func:`expenses` as the insurer's acquisition expense in the first projected month of a
    new-business point.  On an in-force point it enters the premium only.  The reserve reads
    no cost and does not read this cell.  On the neutral value ``none`` it is 0.0 and no
    rule is applied.
    """
    if rating_kind() == "none":
        return 0.0
    return float(param("load_acq_pp_once"))                         # noqa: F821


def acq_bsum_rate():
    """The acquisition loading per 1 EUR of *Beitragssumme*, read by the equivalence of
    :func:`prem_gross_level_pp` and by the acquisition expense of :func:`expenses`.

    On the *Maklerweg*, ``sales_channel()`` ``makler``, the item ``load_acq_makler_bsum_once``
    of the product's ``param_tariff_type.csv``, 40 per mille in every generation, inclusive
    of the commission; on the *Vertriebsweg* direkt, ``sales_channel()`` ``direkt``, the item
    ``load_acq_direkt_bsum_once`` of the same file, 5 per mille in every generation, the
    policy issue and the risk check carrying no sales commission; elsewhere the standard item
    ``load_acq_bsum_once``, the rate of the point's generation. A *Nettotarif*,
    ``is_net_tariff()``, carries no commission and is read first: on every sales channel and
    in every generation it takes the item ``load_acq_net_bsum_once`` of the same file, 5 per
    mille. The channel items are read by ``param()``, the standard item is a value of the
    premium's set, ``param_basis("prem", ...)``. The reserve reads no cost and does not read
    this cell.
    """
    if is_net_tariff():                                              # noqa: F821
        return float(param("load_acq_net_bsum_once"))               # noqa: F821
    if sales_channel() == "makler":                                  # noqa: F821
        return param_basis("prem", "load_acq_makler_bsum_once")      # noqa: F821
    if sales_channel() == "direkt":                                  # noqa: F821
        return float(param("load_acq_direkt_bsum_once"))             # noqa: F821
    return param_basis("prem", "load_acq_bsum_once")                 # noqa: F821


def acq_run_prem_rate():
    """The running share of each premium a direkt contract adds to the proportional
    administration over the premium term: ``acq_run_prem_direkt`` of the product's
    ``param_tariff_type.csv``, 2,5 percentage points, so that the premium-related cost of
    the direkt channel rises from 9 % to 11,5 % of the *Bruttobeitrag* in every month a
    premium is due.

    It is 0 on every other sales channel, and 0 on a *Nettotarif*, which the net tariff
    goes before (``is_net_tariff()``). It loads the premium equivalence of
    :func:`prem_gross_level_pp` and the proportional administration cost of :func:`expenses`
    alike, so the premium carries exactly the cost the insurer pays. The reserve reads no cost.
    """
    if is_net_tariff() or sales_channel() != "direkt":               # noqa: F821
        return 0.0
    return float(param("acq_run_prem_direkt"))                       # noqa: F821


def load_admin_prem_eff(purpose):
    """The proportional loading of the premium-related costs of ``purpose``, a fraction of
    the *Bruttobeitrag*: the standard ``load_admin_prem_inst`` of the premium's set plus the
    direkt channel's :func:`acq_run_prem_rate`, which is 0 everywhere else.

    Read by the equivalence of :func:`prem_gross_level_pp` and by the proportional
    administration of :func:`expenses`, so that both carry the same loading.
    """
    return param_basis(purpose, "load_admin_prem_inst") + acq_run_prem_rate()  # noqa: F821


def prem_gross_level_pp():
    """P: the **level annual** *Bruttobeitrag* per policy, in euros.

    ``rating_factor()`` times either the model point's ``prem_current_pp``, the
    level annual premium before the *Risikozuschlag*, or, where that is zero (**0 means
    derive by equivalence**; only model point 13 supplies one, a real tariff would read it
    off a rate card, and no German BU rate card was obtained), the premium the equivalence
    produces::

        P = (pv_rente_first() + pv_wiedereingl_first() + pv_claim_cost_first()
             + pv_admin_first() + pv_rating_acq_first())
            / (pv_prem_unit_first() x (1 - load_admin_prem_inst)
               - acq_bsum_rate() x beitragssumme_unit())

    struck on the first-order shadow ledgers, **without lapse** and **before** the
    *Risikozuschlag*.  It is linear in P because both loadings are proportional to it, and
    it is acyclic because no decrement in this model depends on the premium.  The one-off
    risk-check cost of :func:`pv_rating_acq_first` is a cost of the numerator, 0 on the
    neutral ``rating_kind`` ``none``, and it is struck on an in-force point too, as the
    premium's cost of conclusion.

    This is the *Bruttobeitrag*: the contractually guaranteed **maximum**.  What is
    actually charged is :func:`prem_inst_pp`, ``beitragsverrechnung()`` times it.

    Every shipped point carries 0 in the column ``prem_gross_level_pp``.  A point that
    states a premium there is computed on it: the cell returns the stated premium as it
    stands, the *Risikozuschlag* in it, before ``prem_current_pp`` and the equivalence.

    The equivalence reads the costs and the first-order loads of the premium's set,
    ``param_basis("prem", ...)``, and discounts at its interest.

    Override reason: the premium follows from ``prem_current_pp`` or from the benefit by the
    equivalence where the model point states none in the column of the cell's name,
    products/berufsunfaehigkeit/technical-notes.md:164
    """
    stated = float(model_point()["prem_gross_level_pp"])
    if stated > 0.0:
        return stated
    prem_std = float(model_point()["prem_current_pp"])
    if prem_std > 0.0:
        return rating_factor() * prem_std
    numer = (pv_rente_first() + pv_wiedereingl_first()
             + pv_claim_cost_first() + pv_admin_first()
             + pv_rating_acq_first())
    denom = (pv_prem_unit_first()
             * (1.0 - load_admin_prem_eff("prem"))                      # noqa: F821
             - acq_bsum_rate() * beitragssumme_unit())                # noqa: F821
    return rating_factor() * numer / denom


def prem_freq_changes():
    """The agreed changes of the premium payment frequency: pairs ``(m, frequency)``, the
    event month from which the premium is paid at ``frequency``, a key of
    *prem_freq_table.csv*; ``()``, none.

    The hook of :func:`prem_freq_mth`, as the core's ``prem_freq_changes()`` is the hook of the
    frequency (``docs/core.md``, "The agreed events", rule 4).  The change is read from the
    columns of the event: ``((change_m(), prem_freq_next()),)`` where ``prem_freq_next()`` is
    not ``-`` and ``change_m()`` is not 0, else ``()``.  The hook does not test whether the
    month lies before the valuation date; a past event acts in no month
    (``event_value``).  The Ratenzahlungszuschlag of the new frequency is read by
    :func:`prem_freq_load_mth`.

    Override reason: BU's premium changes its payment frequency from the policy month
    ``change_m`` on, column ``prem_freq_next``, docs/core.md
    """
    if prem_freq_next() == "-" or change_m() == 0:                   # noqa: F821
        return ()
    return ((change_m(), prem_freq_next()),)                         # noqa: F821


def prem_gross_level_pp_changes():
    """The agreed changes of the level annual gross premium: pairs ``(m, value)``, the
    event month from which the premium of a year per policy is ``value``; ``()``, none.

    The hook of :func:`prem_gross_level_pp_mth`, as the core's ``prem_gross_level_pp_changes()``
    is the hook of the premium (``docs/core.md``, "The agreed events", rule 4).  The change is
    read from the columns of the event: ``()`` where ``prem_adj_m()`` is 0, else
    ``((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)``, the *Bruttobeitrag*
    times the agreed factor from the policy month on, a *Neufestsetzung* of the premium under
    § 163 VVG or an agreed change.  The hook does not test whether the month lies before the
    valuation date; a past event acts in no month (``event_value``).  The sum insured, the
    *BU-Rente*, the reserve, the net premium, the acquisition cost and the *Beitragssumme* read
    the premium of the conclusion, :func:`prem_gross_level_pp`, and stay.

    Override reason: BU's premium is adjusted by an agreed factor from the policy month
    ``prem_adj_m``, columns ``prem_adj_m`` and ``prem_adj_factor``, docs/core.md
    """
    if prem_adj_m() == 0:                                            # noqa: F821
        return ()
    return ((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)  # noqa: F821


def prem_gross_pp(t):
    """The annual *Bruttobeitrag* in force in the policy year containing month t.

    ``prem_gross_level_pp_mth(t) x dyn_factor(t)`` — level on the ``level`` form, growing by
    ``1 + beitragsdyn_rate()`` each policy year on the ``dynamik`` one.  It is an annual
    rate, not an instalment; :func:`prem_charged_inst_pp` turns it into what is billed.  The
    premium of the month is the core's ``prem_gross_level_pp_mth(t)``, the
    :func:`prem_gross_level_pp` of the equivalence changed by the core's hook
    ``prem_gross_level_pp_changes()`` (``docs/core.md``, "The agreed events"), the premium
    itself where no change is agreed, times the core's premium pattern of the policy year,
    ``prem_pattern(policy_year(t))``, 1.0, the neutral value.
    """
    return (prem_gross_level_pp_mth(t) * dyn_factor(t)               # noqa: F821
            * prem_pattern(policy_year(t)))                          # noqa: F821


def prem_due(t):
    """Whether a premium instalment falls due in month t.

    The core's ``is_instalment_due(t)``, every ``prem_cycle()`` months counted from the main
    due date (*Hauptfälligkeit*), inside the premium term on the month clock, the core's
    ``in_prem_term(t)``, which runs to the *Endalter*.  Where the main due date is the
    anniversary that is ``duration_mth(t) % prem_cycle() == 0``: on the anchor cell every
    month; on model point 4, months 0, 12, 24, ...; and on model point 6, whose valuation
    date is 180 policy months in and whose mode is half-yearly, months 0, 6, 12, ...

    The *Beitragsbefreiung* is not a term: it is the count :func:`pols_prem`, not the
    amount.  A state that stops the premium is the core's question :func:`prem_flows`,
    asked here.
    """
    return (in_prem_term(t) and is_instalment_due(t)                 # noqa: F821
            and prem_flows(t))                                       # noqa: F821


def in_prem_term(t):
    """Whether month t lies in the premium payment term: ``duration_mth(t) < first_len()``.

    The premium is payable to the *Endalter* ``cover_end_age()``, where cover ceases and
    the frame ends: the completed policy months at the start of month t below the
    ``12 x (cover_end_age() - issue_age())`` months from inception to it, so on the month
    clock the premium ends in the month the frame ends, also on a point in a policy year
    begun.

    Override reason: the premium runs to the Endalter, the end of the cover, not to a
    premium term of the point, whose column ``prem_term_m`` no formula of the product
    reads, products/berufsunfaehigkeit/technical-notes.md:59
    """
    return duration_mth(t) < first_len()                             # noqa: F821


def prem_flows(t):
    """Whether the premium that falls due in month t flows: in the state ``paying``, and in
    the state ``waiver`` where the waiver stems from the claim.

    The *Beitragsbefreiung* acts on the lives in claim past the *Karenzzeit*, which
    :func:`pols_prem` takes out of the premium-paying count, and ends with the claim: a
    contract in the state ``waiver`` whose waiver stems from the claim, the core's
    :func:`waiver_from_claim`, a point in claim, lets the premium of its lives that are
    active or reactivated flow.  A waiver with ``claim_status`` = ``none`` holds for the
    whole contract and stops the premium, as every other state does; those are the core's.

    Override reason: the waiver of premium acts on the lives in claim, in the count
    ``pols_prem``, and not on the contract, products/berufsunfaehigkeit/technical-notes.md:403
    """
    return (prem_form() == "single"                                  # noqa: F821
            or is_prem_paying(t)                                     # noqa: F821
            or (is_prem_waived(t) and waiver_from_claim()))          # noqa: F821


def pup_start_mth():
    """The completed policy months from which the agreed *Beitragsfreistellung* holds; -1, none.

    The policy month of the model point's ``pup_m`` itself, ``pup_m() - 1``, the core's
    ``pup_m()`` counted from 1, on the scale of the core's ``duration_mth``: from that month on
    the contract is ``paid_up`` (the core's ``prem_status_mth``), pays no premium and is paid,
    in a claim that begins from then on, the paid-up *BU-Rente* :func:`pup_rente_mth`.  -1
    where the point agrees none, ``pup_m`` 0, as on every shipped point.

    Override reason: BU computes the agreed Beitragsfreistellung of the model point from the
    policy month it names on, docs/core.md
    """
    if event_is_set(pup_m()):                                        # noqa: F821
        return pup_m() - 1                                           # noqa: F821
    return -1


def arrears_paid_up_m():
    """The months from the valuation date after which a contract in arrears turns ``paid_up``:
    the item ``arrears_m_to_paid_up`` of the tariff type, 2.

    Override reason: BU's insurer terminates a contract in arrears after the reminder and the
    contract becomes free of premium (sections 166 and 165 VVG), the period a Setzung of the
    tariff type, docs/core.md
    """
    return int(param("arrears_m_to_paid_up"))                        # noqa: F821


def arrears_stock_init_pp():
    """The premium arrears per policy at the valuation date, the instalments due and not paid,
    from the model point's ``arrears_pp_init`` column; 0.0 on the neutral value.

    Read by :func:`arrears_setoff_pp`: the arrears of the valuation date are set off at the
    conversion into the paid-up contract (§ 165 Abs. 3 VVG, as in the life-insurance products).

    Override reason: BU carries the premium arrears of the contract in the column
    ``arrears_pp_init``, docs/core.md
    """
    return float(model_point()["arrears_pp_init"])                   # noqa: F821


def arrears_due_inst_pp(t):
    """The instalment per policy that falls due in month t and is not paid in the state
    ``arrears``, before the *Beitragsverrechnung*; 0.0 elsewhere.

    The *Bruttobeitrag* instalment of the month, ``prem_gross_pp(t) x prem_freq_load_mth(t) x
    prem_cycle_mth(t) / 12``, the *Ratenzahlungszuschlag* and the months between instalments
    of the frequency in force in the month, where the month lies in the premium term, an
    instalment falls due in it and the state of the month is ``arrears``. Read by
    :func:`arrears_setoff_pp`, which sets the instalments of the months of arrears off at the
    conversion.

    Override reason: BU's instalments that fall due in arrears are not paid and reduce the
    paid-up BU-Rente at the conversion, docs/core.md
    """
    if in_prem_term(t) and is_instalment_due(t) and is_prem_arrears(t):  # noqa: F821
        return (prem_gross_pp(t) * prem_freq_load_mth(t)                 # noqa: F821
                * prem_cycle_mth(t) / 12.0)                              # noqa: F821
    return 0.0


def prem_charged_inst_pp(t):
    """P_b(t): the *Bruttobeitrag* **instalment** due at the start of month t, per policy.

    ``prem_gross_pp(t) x prem_freq_load_mth(t) x prem_cycle_mth(t) / 12`` where :func:`prem_due`
    makes an instalment payable, so it is zero in a month that is not a payment month and
    carries the whole period's premium in one that is.  The months between instalments are
    those of the frequency in force, the core's ``prem_cycle_mth(t)``, the rhythm
    :func:`prem_due` reads.  The *Ratenzahlungszuschlag* of the frequency in force, the core's
    ``prem_freq_load_mth(t)``, scales it, which is why the annual *Bruttobeitrag* of a monthly
    payer buys a 5 % larger bill than the tariff amount; after an agreed change of the
    frequency (:func:`prem_freq_changes`) the loading of the new frequency applies from its
    month on.
    """
    if not prem_due(t):
        return 0.0
    return prem_gross_pp(t) * prem_freq_load_mth(t) * prem_cycle_mth(t) / 12.0  # noqa: F821


def prem_rebate_inst_pp(t):
    """(1 - theta) P_b(t): the *Beitragsverrechnung* netted off the instalment at month t.

    The anticipated *Ueberschuss* of § 153 VVG through § 176, credited in advance against
    the *Bruttobeitrag* instalment, per policy.  It is a cell of its own and no column of
    the cash flow statement: the statement's premium is the *Zahlbeitrag*
    :func:`prem_inst_pp`, and :func:`check_prem_split` closes the two against the
    instalment due.  A model carrying only the *Zahlbeitrag* silently assumes this credit
    is permanent.
    """
    return (1.0 - beitragsverrechnung()) * prem_charged_inst_pp(t)


def surplus_share_inst_pp(t):
    """The surplus share of the instalment due at month t, per policy.

    0.0 where the use ``surplus_use()`` is ``beitragsverrechnung``, where the share is netted
    off the premium (:func:`prem_rebate_inst_pp`); else ``(1 - theta) x P_b(t)`` with theta the
    column ``beitragsverrechnung`` of the point as stated, :func:`prem_charged_inst_pp`
    the *Bruttobeitrag* instalment.  It is the share a use other than the premium offset
    receives; :func:`surplus_payout` pays it out under the use ``bar``; under ``bonusrente`` it is
    not paid out and not netted, and the bonus on the *BU-Rente* is :func:`bonus_rente_share`.  Zero in a month
    that is not a payment month, so no share arises in a premium-free month.
    """
    if surplus_use() == "beitragsverrechnung":                       # noqa: F821
        return 0.0
    return (1.0 - float(model_point()["beitragsverrechnung"])) * prem_charged_inst_pp(t)  # noqa: F821


# --- the deferral (Stundung) ---

def deferral_stock_init_pp():
    """The deferred premiums (*gestundete Beitraege*) per policy at the valuation date.

    From the model point's ``deferred_prem_pp_init`` column, 0.0 on the neutral value: the
    premiums a running deferral still owes, with which :func:`deferral_stock_pp` opens.

    Override reason: BU carries the deferred premiums of the contract in the column
    ``deferred_prem_pp_init``, docs/core.md
    """
    return float(model_point()["deferred_prem_pp_init"])             # noqa: F821


def deferral_due_inst_pp(t):
    """The instalment per policy that falls due in month t in the state ``deferred`` and does
    not flow; 0.0 elsewhere.

    The *Zahlbeitrag* instalment, ``beitragsverrechnung() x prem_gross_pp(t) x prem_freq_load_mth(t)
    x prem_cycle_mth(t) / 12``, the cells of the month, which :func:`prem_inst_pp` would collect in that month were the
    premium flowing: where the month lies in the premium term, an instalment falls due in it,
    and the state of the month is ``deferred``, or ``paused`` where :func:`deferral_from_pause`
    holds.  The instalment is added to the stock of the deferral and repaid later
    (:func:`prem_deferred_cf`).

    Override reason: BU's deferral stops the instalment that falls due in the state
    ``deferred`` and pays it back later, and the instalment that falls due in a premium pause
    with ``pause_effect`` ``premium`` likewise, docs/core.md
    """
    if in_prem_term(t) and is_instalment_due(t):                     # noqa: F821
        if not (is_prem_deferred(t) or (is_prem_paused(t) and deferral_from_pause())):  # noqa: F821
            return 0.0
        return (beitragsverrechnung() * prem_gross_pp(t)                 # noqa: F821
                * prem_freq_load_mth(t) * prem_cycle_mth(t) / 12.0)      # noqa: F821
    return 0.0


def deferral_from_pause():
    """Whether the premium pause is settled like an interest-free deferral: true where
    ``pause_effect`` is ``premium``, so the premium of the pause months is repaid after the
    pause and the *BU-Rente* stays whole; false on every other value.

    Override reason: BU settles a premium pause that raises the premium (``pause_effect``
    ``premium``) as a deferral without interest, decision of the owner of 2026-11-30,
    docs/core.md
    """
    return pause_effect() == "premium"                               # noqa: F821


def deferral_pause_repay_months():
    """The months over which a pause settled as a deferral is repaid: the months from the end
    of the pause to the end of the premium payment term, ``first_len() - duration_m_init() -
    pause_m_left()``, at least 1.

    Override reason: BU repays the premiums of a premium pause in equal monthly amounts over
    the rest of the premium term, docs/core.md
    """
    months = first_len() - duration_m_init() - pause_m_left()        # noqa: F821
    return max(int(months), 1)


# --- the first-order shadow ledgers ---

def pols_actv_first(s):
    """The *aktiv* population at the start of month s of the first-order pricing run.

    Unit size at ``s = 0`` whatever the model point's ``claim_status``, because the
    *Bruttobeitrag* was struck at inception on a new-business active life.  Thereafter
    ``- deaths - inceptions + reactivations``, with **no lapse**: a prudent German pricing
    basis does not anticipate a decrement that releases the liability.
    """
    if s < 0 or s > first_len():
        return 0.0
    if s == 0:
        return 1.0
    prev = pols_actv_first(s - 1)
    d = prev * mort_rate_first_mth(s - 1)
    return (prev - d - pols_inception_first(s - 1)
            + pols_reactivation_first(s - 1))


def pols_inception_first(s):
    """Transitions *aktiv* to *leistungspflichtig* at the end of month s, first-order basis.

    Taken from the survivors of the month's mortality; there is no lapse to survive.
    """
    surv = pols_actv_first(s) * (1.0 - mort_rate_first_mth(s))
    return surv * inc_rate_first_mth(s)


def dis_keep_year(x):
    """The eleven monthly stay-in-claim factors ``(1 - q)(1 - r)`` at age x, by claim year.

    :func:`mort_rate_dis_mth_year` and :func:`recov_rate_mth_year` paired by claim year,
    as an array that :func:`dis_cohorts` indexes by cohort.  Keyed by age like its inputs,
    so it is formed once per year of age rather than once per month.  Read-only.
    """
    return np.array([(1.0 - q) * (1.0 - r)
                     for q, r in zip(mort_rate_dis_mth_year(x), recov_rate_mth_year())])


def dis_q_year(x):
    """:func:`mort_rate_dis_mth_year` at age x as an array, read by :func:`dis_exits`."""
    return np.array(mort_rate_dis_mth_year(x))


def recov_year():
    """:func:`recov_rate_mth_year` as an array, read by :func:`dis_exits`."""
    return np.array(recov_rate_mth_year())


def dis_keep_year_first(x):
    """The first-order counterpart of :func:`dis_keep_year`, read by :func:`dis_cohorts_first`."""
    return np.array([(1.0 - q) * (1.0 - r)
                     for q, r in zip(mort_rate_dis_first_mth_year(x),
                                     recov_rate_first_mth_year())])


def dis_q_year_first(x):
    """:func:`mort_rate_dis_first_mth_year` at age x as an array.

    Read by :func:`dis_exits_first`.
    """
    return np.array(mort_rate_dis_first_mth_year(x))


def recov_year_first():
    """:func:`recov_rate_first_mth_year` as an array, read by :func:`dis_exits_first`."""
    return np.array(recov_rate_first_mth_year())


def dis_cohorts_first(s):
    """The first-order disabled ledger at the start of month s: ``(populations, values)``.

    Element ``z - 1`` of each numpy array is the state at claim duration ``z``.  The
    second array is a **population times the monthly *BU-Rente* it is paid**, rolled with
    the same survival factors and stepped by ``1 + annuity_esc_rate()`` at each
    anniversary of onset, so the month's benefit is one sum over an array.  The survival
    factor ``(1 - q) x (1 - r)`` is formed once per claim year and spread over the
    cohorts.  The shadow chain starts empty: at ``s <= 0`` both arrays are zeros, because
    the pricing run is always a new-business active life.  See :func:`dis_cohorts` for
    the same construction on the best-estimate basis, which this mirrors exactly but for
    the loaded rates and the absent lapse.
    """
    n = cohort_len_first(s)
    pols = np.zeros(n)
    val = np.zeros(n)
    if s <= 0:
        return pols, val
    ppols, pval = dis_cohorts_first(s - 1)
    m = min(len(ppols), n - 1)
    keep = dis_keep_year_first(age_first(s - 1))[cohort_year_idx(first_len() + 1)[:m]]
    step = cohort_anniv_step(first_len() + 1)[:m]
    pols[1:m + 1] = ppols[:m] * keep
    val[1:m + 1] = pval[:m] * keep * step
    inc = pols_inception_first(s - 1)
    pols[0] = inc
    val[0] = inc * rente_inception_pp_first(s - 1)
    if benefit_term_max_m():
        val[paid_dur_end():] = 0.0
    return pols, val


def dis_exits_first(s):
    """The first-order disabled ledger's month-end exits: ``(deaths, recoveries, value)``.

    One pass over the cohort arrays at month ``s``, taking deaths first and terminations
    on the survivors, each total added left to right (``np.add.accumulate`` along the
    cohorts, the three rows in one call).  The third element is the recoveries **times the
    *BU-Rente* they were on**, which is what enters run-off slot 1 as a value.
    """
    pols, val = dis_cohorts_first(s)
    idx = cohort_year_idx(first_len() + 1)[:len(pols)]
    q = dis_q_year_first(age_first(s))[idx]
    r = recov_year_first()[idx]
    surv = 1.0 - q
    totals = np.add.accumulate(np.array([pols * q, pols * surv * r, val * surv * r]), axis=1)
    return (float(totals[0, -1]), float(totals[1, -1]), float(totals[2, -1]))


def runoff_cohorts_first(s):
    """The first-order § 174 run-off at the start of month s: ``(populations, values)``.

    Three slots, both lists rolled at **active-lives** mortality because these lives have
    recovered.  Slot 1 is last month's claim terminations and the value they carried.
    """
    n = param("runoff_months")                                       # noqa: F821
    pols = [0.0] * n
    val = [0.0] * n
    if s <= 0:
        return pols, val
    ppols, pval = runoff_cohorts_first(s - 1)
    surv = 1.0 - mort_rate_first_mth(s - 1)
    exits = dis_exits_first(s - 1)
    pols[0] = exits[1]
    val[0] = exits[2]
    for k in range(1, n):
        pols[k] = ppols[k - 1] * surv
        val[k] = pval[k - 1] * surv
    return pols, val


def pols_dis_dur_first(s, z):
    """The first-order disabled population at claim duration z, start of month s."""
    v = dis_cohorts_first(s)[0]
    return float(v[z - 1]) if 1 <= z <= len(v) else 0.0


def pols_dis_first(s):
    """The whole first-order disabled ledger at the start of month s."""
    return sum(dis_cohorts_first(s)[0].tolist())


def pols_runoff_first(s):
    """The whole first-order § 174 run-off ledger at the start of month s."""
    return sum(runoff_cohorts_first(s)[0])


def runoff_val_first(s, k):
    """The first-order run-off slot k times the monthly *BU-Rente* it is being paid."""
    v = runoff_cohorts_first(s)[1]
    return v[k - 1] if 1 <= k <= len(v) else 0.0


def pols_reactivation_first(s):
    """First-order run-off completions returning to *aktiv* at the end of month s.

    The last run-off slot's survivors of the month's active-lives mortality.  Three months
    behind :func:`dis_exits_first`'s recoveries, which is § 174 in arithmetic.
    """
    slots = runoff_cohorts_first(s)[0]
    return slots[-1] * (1.0 - mort_rate_first_mth(s))


def pols_prem_first(s):
    """The first-order **premium-paying** count at the start of month s.

    ``pols_actv_first(s)`` plus the disabled cohorts still inside the *Karenzzeit*, on the
    same reading as :func:`pols_prem`: the *Beitragsbefreiung* runs with the benefit, so a
    life inside the *Karenzzeit* still pays.
    """
    dis = dis_cohorts_first(s)[0]
    return pols_actv_first(s) + sum(dis[:karenz_m()].tolist())


def pols_if_first(s):
    """The whole first-order in-force population at the start of month s.

    The three shadow ledgers summed.  It is the base of the flat administration charge in
    the equivalence and is read nowhere else.
    """
    return pols_actv_first(s) + pols_dis_first(s) + pols_runoff_first(s)


# --- the equivalence ---

def pv_prem_unit_first():
    """PV_prem: the present value of 1 EUR p.a. of *Bruttobeitrag*, first-order basis.

    ``sum over s of disc_factor_mth(s) x dyn_factor_first(s) x pols_prem_first(s) / 12``:
    a twelfth of the annual premium in **every** month of the pricing run, weighted by the
    premium-paying population.  The *Ratenzahlungszuschlag* is deliberately **not** in it,
    which is what makes ``prem_freq_load`` a genuine loading on the tariff premium rather than
    a re-expression of it.  Each month's premium is times the core's premium pattern of its
    policy year, ``prem_pattern(policy_year_first(s))``, 1.0, so that the level premium is
    struck on the pattern the contract charges.
    """
    return sum(disc_factor_mth(s, "prem") * dyn_factor_first(s)
               * prem_pattern(policy_year_first(s))                  # noqa: F821
               * pols_prem_first(s) / 12.0
               for s in range(0, first_len()))


def pv_rente_first():
    """PV_rente: the present value of the *BU-Rente*, first-order basis.

    The disabled cohorts past the *Karenzzeit* plus **all three run-off slots**, each
    already carried as a population times its own *BU-Rente*, discounted at
    :func:`disc_factor_mth` and zero from the *Leistungsendalter*.  Dropping the run-off from
    this sum understates the premium by the whole of the § 174 tail.
    """
    total = 0.0
    for s in range(0, first_len()):
        if s >= benefit_end_mth():
            continue
        val = dis_cohorts_first(s)[1]
        total += disc_factor_mth(s, "prem") * (sum(val[karenz_m():paid_dur_end()].tolist())
                                          + sum(runoff_cohorts_first(s)[1]))
    return total


def pv_wiedereingl_first():
    """PV_wgh: the present value of the *Wiedereingliederungshilfe*, first-order basis.

    ``wiedereingliederung_m()`` monthly *Renten* paid on each **completed** run-off,
    so a life that dies inside the run-off is paid nothing.  Zero on a model point with
    the benefit switched off.
    """
    if wiedereingliederung_m() == 0:
        return 0.0
    return sum(disc_factor_mth(s, "prem") * wiedereingliederung_m()
               * runoff_val_first(s, param("runoff_months"))         # noqa: F821
               * (1.0 - mort_rate_first_mth(s))
               for s in range(0, first_len()))


def pv_claim_cost_first():
    """PV_cost: the present value of the *Leistungsbearbeitungskosten*, first-order basis.

    ``load_claim_assess_pp_once`` on each inception plus ``load_claim_admin_pp_mth`` on each
    month a claim is in payment — the disabled cohorts past the *Karenzzeit* and all three
    run-off slots, and nothing at all from the *Leistungsendalter*.  These are flat euro amounts,
    which is why a heavier occupational class carries a premium slightly **below** the
    ratio of its inception rates.
    """
    total = 0.0
    for s in range(0, first_len()):
        total += (disc_factor_mth(s, "prem")
                  * param_basis("prem", "load_claim_assess_pp_once")     # noqa: F821
                  * pols_inception_first(s))
        if s < benefit_end_mth():
            if karenz_m() == 0 and not benefit_term_max_m():
                in_payment = pols_dis_first(s)
            else:
                in_payment = sum(
                    dis_cohorts_first(s)[0][karenz_m():paid_dur_end()].tolist())
            paying = in_payment + pols_runoff_first(s)
            total += (disc_factor_mth(s, "prem")
                      * param_basis("prem", "load_claim_admin_pp_mth")   # noqa: F821
                      * paying)
    return total


def pv_admin_first():
    """PV_admin: the present value of the flat *Verwaltungskosten*, first-order basis.

    ``load_admin_pp_ann / 12`` on every in-force life in every month, uninflated: a German
    *Verwaltungskostenzuschlag* is fixed in the tariff at conclusion.  The *proportional*
    administration loading is not here — it is proportional to the premium, so it stays on
    the left-hand side of the equivalence and reduces the denominator instead.
    """
    return sum(disc_factor_mth(s, "prem")
               * param_basis("prem", "load_admin_pp_ann") / 12.0       # noqa: F821
               * pols_if_first(s)
               for s in range(0, first_len()))


def pv_rating_acq_first():
    """PV_rating: the present value of the one-off risk-check cost, first-order basis.

    :func:`rating_acq_pp_once` at the acquisition month ``s = 0`` of the pricing run, 0.0 on
    the neutral ``rating_kind`` ``none``.  It is a cost of conclusion, not a premium
    weighted by a count, so it is not multiplied by the in-force population.
    """
    return disc_factor_mth(0, "prem") * rating_acq_pp_once()


# --- the best-estimate ledgers ---

def pols_actv(t):
    """l_a(t): the *aktiv* population at the **start** of month t.

    Premium-paying and exposed to inception, active-lives mortality and lapse.  Seeded
    with :func:`pols_if_init` on a ``none`` model point and with zero on a ``claim``
    one.  Thereafter ``- deaths - lapses - inceptions + reactivations``, the last of them
    being the § 174 return arc three months behind the recovery that produced it.
    """
    if t < 0 or t > proj_len():
        return 0.0
    if t == 0:
        return pols_if_init() if claim_status() == "none" else 0.0
    actv = (pols_actv(t - 1) - pols_death_actv(t - 1) - pols_lapse(t - 1)
            - pols_inception(t - 1) + pols_reactivation(t - 1))
    if pending_len():
        actv = actv + pending_declined(t - 1)
    if au_len():
        actv = actv - au_inceptions(t - 1) + au_returns(t - 1)
    return actv


def pols_death_actv(t):
    """Deaths out of the *aktiv* ledger at the end of month t.

    Taken **first**, before lapses and inceptions, which is the model's stated processing
    order **[std]**.  A decrement and never a cash flow: an SBU pays nothing on death.
    """
    return pols_actv(t) * mort_rate_mth(t)


def pols_lapse(t):
    """Lapses at the end of month t, from the *aktiv* ledger only.

    Taken from the survivors of the month's mortality.  A lapse **pays nothing** here:
    § 169 VVG through § 176 gives this contract a real *Rueckkaufswert* and § 165 a real
    *beitragsfreie BU-Rente*, but both are the release of a reserve this model does not
    compute, so a lapse is a pure decrement and ``claims(t, "LAPSE")`` is zero.

    Override reason: the lapses come from the *aktiv* ledger only, after its deaths; lives
    in claim or run-off do not lapse, products/berufsunfaehigkeit/technical-notes.md:411
    """
    return (pols_actv(t) - pols_death_actv(t)) * lapse_rate_mth(t)


def pols_inception(t):
    """Transitions *aktiv* to *leistungspflichtig* at the end of month t.

    Taken from the survivors of **both** the month's mortality and its lapses, and
    weighted by the composed :func:`inc_rate_mth`, which already carries the occupational
    factor, the *Anerkennungsquote* and the *AU-Klausel* uplift.  These lives enter claim
    duration ``z = 1`` at the start of month ``t + 1``, which is when their first
    *BU-Rente* falls due if there is no *Karenzzeit*.  Each one costs
    ``load_claim_assess_pp_once``.
    """
    base = pols_actv(t) - pols_death_actv(t) - pols_lapse(t)
    return base * inc_rate_mth(t)


def dis_cohorts(t):
    """The disabled ledger at the start of month t: ``(populations, values)``.

    Element ``z - 1`` of each numpy array is the state at claim duration ``z``, for
    ``z = 1 ... cohort_len(t)``.  The second array is a **population times the monthly
    *BU-Rente* it is being paid** rather than a population, so that the month's benefit is
    one sum over a slice rather than a lookup per cohort; it rolls with the same survival
    factors and is stepped by ``1 + annuity_esc_rate()`` exactly when a cohort crosses an
    anniversary of its own onset, which is when ``z`` is a multiple of 12.

    At ``t <= 0`` the vectors are the seeded state: all zeros on a ``none`` or ``runoff``
    model point, and :func:`pols_if_init` at cohort :func:`seed_claim_dur` on a ``claim`` or
    ``claim_limited`` one, whose value is the *BU-Rente* that claim came into payment on.
    On a ``claim_limited`` point the seeded cohort survives the months before
    :func:`seed_ack_m_left` at its mortality alone, ``1 - q``, the limited acknowledgement
    letting no reactivation end it.  Thereafter cohort 1 is the
    previous month's inceptions and every other cohort is the previous cohort survived one
    month of disabled-lives mortality and one month of reactivation; the survival factor
    ``(1 - q) x (1 - r)`` is formed once per claim year, eleven numbers a month, and
    spread over the cohorts.

    This is the model's array-valued cells and the reason is cost: a two-argument recursion
    would be ``proj_len() x max_claim_dur()`` separate cells — nearly two hundred
    thousand on the anchor cell — where this is ``proj_len()`` cells, each rolling its
    arrays with vector operations.  :func:`pols_dis_dur` reads elements out of it, so the
    notes' two-dimensional object is still addressable by name.  New arrays are built on
    each step rather than the previous ones mutated, so holding a returned array cannot
    corrupt the cache.
    """
    n = cohort_len(t)
    pols = np.zeros(n)
    val = np.zeros(n)
    if t <= 0:
        z0 = seed_claim_dur()
        if z0 and z0 <= n:
            pols[z0 - 1] = pols_if_init()
            val[z0 - 1] = pols_if_init() * rente_pay_pp(t, z0)
        if benefit_term_max_m():
            val[dis_past_max(t)] = 0.0
        return pols, val
    ppols, pval = dis_cohorts(t - 1)
    m = min(len(ppols), n - 1)
    keep = dis_keep_year(age(t - 1))[cohort_year_idx(max_claim_dur())[:m]]
    if t - 1 < seed_ack_m_left():
        zs = seed_claim_dur() - 1 + t - 1
        cy = cohort_year_idx(max_claim_dur())[zs]
        keep[zs] = 1.0 - dis_q_year(age(t - 1))[cy]
    step = cohort_anniv_step(max_claim_dur())[:m]
    pols[1:m + 1] = ppols[:m] * keep
    val[1:m + 1] = pval[:m] * keep * step
    inc = pols_inception(t - 1)
    if pending_len():
        if claim_decision_m():
            inc = 0.0
        _deaths, dec_pols, dec_val, _back, _refund = pending_exits(t - 1)
        share = claim_accept_share()
        k = len(dec_pols)
        pols[1:k + 1] = pols[1:k + 1] + share * dec_pols
        val[1:k + 1] = val[1:k + 1] + share * dec_val
    if au_len():
        _deaths, to_bu, to_bu_val, _back, _stay, _stay_val = au_exits(t - 1)
        k = len(to_bu)
        pols[1:k + 1] = pols[1:k + 1] + to_bu
        val[1:k + 1] = val[1:k + 1] + to_bu_val
    pols[0] = inc
    val[0] = inc * rente_inception_pp(t - 1)
    if benefit_term_max_m():
        val[dis_past_max(t)] = 0.0
    return pols, val


def dis_exits(t):
    """The disabled ledger's month-end exits at t: ``(deaths, recoveries, recovery value)``.

    One pass over the cohort arrays, taking deaths at :func:`mort_rate_dis_mth_year` first
    and terminations at :func:`recov_rate_mth_year` on the survivors, which is the model's
    stated processing order; each total is added left to right (``np.add.accumulate``
    along the cohorts, the three rows in one call).  The third element is the terminations
    **times the *BU-Rente* they were on**: that amount is frozen at the *Nachpruefung* date
    and is what the run-off goes on paying.

    Published as one cells because the three totals come from the same pass and because
    :func:`dis_cohorts` would otherwise have to be walked three times a month.  In a month
    before :func:`seed_ack_m_left` the seeded cohort of a ``claim_limited`` point does not
    reactivate: its rate is 0 there.
    """
    pols, val = dis_cohorts(t)
    idx = cohort_year_idx(max_claim_dur())[:len(pols)]
    q = dis_q_year(age(t))[idx]
    r = recov_year()[idx]
    if 0 <= t < seed_ack_m_left():
        r[seed_claim_dur() - 1 + t] = 0.0
    surv = 1.0 - q
    totals = np.add.accumulate(np.array([pols * q, pols * surv * r, val * surv * r]), axis=1)
    return (float(totals[0, -1]), float(totals[1, -1]), float(totals[2, -1]))


def runoff_cohorts(t):
    """The § 174 run-off at the start of month t: ``(populations, values)``.

    ``runoff_months`` slots — three, the statutory run-off being to the end of the third
    month after the *Einstellungsmitteilung* reaches the policyholder.  Slot 1 is last
    month's claim terminations; slots 2 and 3 are the previous slots survived one month of
    **active-lives** mortality, because these lives have recovered and are no longer
    impaired lives.  The value list is the same population times the *BU-Rente* it is
    still being paid, frozen at the *Nachpruefung* date and receiving no further
    *Leistungsdynamik* **[std]**.

    Empty at ``t <= 0`` on every model point but a ``runoff`` one, including the in-force
    claim: a claim in payment is *leistungspflichtig*, not in run-off.  A ``runoff`` point
    seeds :func:`pols_if_init` at slot :func:`seed_runoff_slot`, its value the frozen
    *BU-Rente* :func:`runoff_seed_rente_pp`.
    """
    n = param("runoff_months")                                       # noqa: F821
    pols = [0.0] * n
    val = [0.0] * n
    if t <= 0:
        k0 = seed_runoff_slot()
        if k0:
            pols[k0 - 1] = pols_if_init()
            val[k0 - 1] = pols_if_init() * runoff_seed_rente_pp()
        return pols, val
    ppols, pval = runoff_cohorts(t - 1)
    surv = 1.0 - mort_rate_mth(t - 1)
    exits = dis_exits(t - 1)
    pols[0] = exits[1]
    val[0] = exits[2]
    for k in range(1, n):
        pols[k] = ppols[k - 1] * surv
        val[k] = pval[k - 1] * surv
    return pols, val


def pols_dis_dur(t, z):
    """l_d(t, z): the *leistungspflichtig* population at claim duration z, start of month t.

    Zero outside ``1 <= z <= cohort_len(t)``, so the two-dimensional view is total.
    """
    v = dis_cohorts(t)[0]
    return float(v[z - 1]) if 1 <= z <= len(v) else 0.0


def pols_dis(t):
    """The whole *leistungspflichtig* ledger at the start of month t.

    ``sum over z of pols_dis_dur(t, z)``.  It includes cohorts still inside the
    *Karenzzeit*, which are *berufsunfaehig*, are not yet paid and are still paying
    premium.
    """
    return sum(dis_cohorts(t)[0].tolist())


def pols_death_dis(t):
    """Deaths out of the disabled ledger at the end of month t.

    At disabled-lives mortality, the table of the lives in claim, which is select on
    claim duration: 3.0 times its ultimate level in the first claim year, 1.2 times from
    the sixth.
    """
    return dis_exits(t)[0]


def pols_recovery(t):
    """Claim terminations other than death at the end of month t, entering the run-off.

    Recovery **and** *konkrete Verweisung* together — one rate, because they end the
    benefit the same way, through the same *Nachpruefung*, with the same run-off, and no
    public data separates them.  **These lives do not rejoin :func:`pols_actv` here**:
    they enter run-off slot 1 and return three months later as
    :func:`pols_reactivation`.
    """
    return dis_exits(t)[1]


def runoff_value_in(t):
    """The recoveries at the end of month t times the *BU-Rente* they were on.

    What enters run-off slot 1 as a value.  Carried as an amount rather than recomputed
    from a count because the cohorts terminating in one month are on different *BU-Renten*
    — they incepted in different months and have crossed different numbers of onset
    anniversaries.
    """
    return dis_exits(t)[2]


def pols_runoff_slot(t, k):
    """l_r(t, k): the § 174 run-off population k months into the run-off, start of month t."""
    v = runoff_cohorts(t)[0]
    return v[k - 1] if 1 <= k <= len(v) else 0.0


def runoff_val(t, k):
    """V_r(t, k): run-off slot k times the monthly *BU-Rente* it is being paid.

    A **value** ledger rather than a count, because a cohort entering the run-off keeps
    the *BU-Rente* it was on at the *Nachpruefung* date.  It is what makes the run-off's
    benefit and the *Wiedereingliederungshilfe* computable without a second duration
    dimension.
    """
    v = runoff_cohorts(t)[1]
    return v[k - 1] if 1 <= k <= len(v) else 0.0


def pols_runoff(t):
    """The whole § 174 run-off ledger at the start of month t.

    The ledger a naive model omits, and omitting it is a first-order error: a recovery
    does not release the liability in the month it happens, it releases it three months
    later, and every one of those months carries a full *BU-Rente*.
    """
    return sum(runoff_cohorts(t)[0])


def pols_death_runoff(t):
    """Deaths out of the § 174 run-off at the end of month t, at active-lives mortality.

    These lives have recovered, so they are no longer impaired lives.  A death here also
    extinguishes the *Wiedereingliederungshilfe* the life would have been paid on
    completing the run-off.
    """
    return pols_runoff(t) * mort_rate_mth(t)


def pols_reactivation(t):
    """Run-off completions returning to *aktiv* at the end of month t.

    The last run-off slot's survivors of the month's active-lives mortality.  The
    *Beitragsbefreiung* stops with them, the premium resumes at the same *Zahlbeitrag*,
    and a fresh BU may be claimed later — so these lives re-enter :func:`pols_actv` fully
    exposed to inception again.  They are also the population the
    *Wiedereingliederungshilfe* is paid on.
    """
    return pols_runoff_slot(t, param("runoff_months")) * (1.0 - mort_rate_mth(t))       # noqa: F821


def pols_death(t):
    """Deaths out of all three ledgers at the end of month t.

    **A decrement and never a cash flow.**  An SBU pays nothing on death, before or during
    a claim, so there is no ``claims_death`` column for a reader arriving from a term-life
    model to find.  With :func:`pols_lapse` it is one of the only two exits from the
    model.

    Override reason: the deaths are the sum of the three ledgers' deaths, active, disabled
    and run-off, each at its own rate, products/berufsunfaehigkeit/technical-notes.md:744
    """
    deaths = pols_death_actv(t) + pols_death_dis(t) + pols_death_runoff(t)
    if pending_len():
        deaths = deaths + pending_exits(t)[0]
    if au_len():
        deaths = deaths + au_exits(t)[0]
    return deaths


def pols_if(t):
    """L(t): the policy count at the **start** of month t, and the weight on that row.

    Built by its own roll-forward — ``pols_if(t-1) - pols_death(t-1) - pols_lapse(t-1)``,
    from :func:`pols_if_init` at ``t = 0`` — rather than as the sum of the three ledgers,
    and that is deliberate.  Death and lapse are the **only** exits from this model:
    inception, recovery and reactivation are internal transfers between the ledgers.
    Building ``pols_if`` from the exits and then comparing it against the ledgers in
    :func:`check_states` makes that structural claim a real test at every ``t``, where
    defining it as the sum would make the check a restatement of its own definition.

    It is the count at the **start** of the month, before any decrement, so it is the
    weight on that same :func:`result_cf` row's cash flows and ``result_cf()``'s first
    value is ``pols_if_init()`` exactly.  End-of-month state goes through
    :func:`pols_if_at`.

    Override reason: death and lapse are the only exits, with no maturity, and the count is
    rolled forward from them so that :func:`check_states` tests it against the three
    ledgers, products/berufsunfaehigkeit/model.md:83
    """
    if t < 0 or t > proj_len():
        return 0.0
    if t == 0:
        return pols_if_init()
    return pols_if(t - 1) - pols_death(t - 1) - pols_lapse(t - 1)


def pols_prem(t):
    """L_p(t): the **premium-paying** count at the start of month t.

    ``pols_actv(t)`` plus the disabled cohorts still inside the *Karenzzeit*,
    ``sum over z <= karenz_m() of pols_dis_dur(t, z)``.  A life inside the
    *Karenzzeit* is *berufsunfaehig* but is not yet being paid, so the
    *Beitragsbefreiung* has not started **[std]**.  On a ``claim`` point whose
    *Karenzzeit* still runs at the valuation date, :func:`seed_karenz_m_left` above 0, the
    cohorts inside it are those of :func:`dis_in_karenz`.

    **This, and not :func:`pols_if`, is the weight on the premium.**  Weighting the
    premium by the in-force count charges premium to lives in claim and so silently
    deletes the *Beitragsbefreiung*, which is core cover rather than an option — the
    classic German BU implementation error.  On the anchor cell, where the *Karenzzeit* is
    zero, this equals :func:`pols_actv` at every ``t``.

    Override reason: lives in claim past the *Karenzzeit* pay no premium (*Beitragsbefreiung*),
    so the premium-paying count is the *aktiv* ledger plus the disabled inside the
    *Karenzzeit*, products/berufsunfaehigkeit/technical-notes.md:403
    """
    dis = dis_cohorts(t)[0]
    if seed_karenz_m_left():
        paying = pols_actv(t) + sum(dis[dis_in_karenz(t)].tolist())
    else:
        paying = pols_actv(t) + sum(dis[:karenz_m()].tolist())
    if pending_len():
        paying = paying + pols_pending(t)
    return paying


# --- the cash flows ---

def prem_inst_pp(t):
    """P_z(t): the *Zahlbeitrag* instalment collected per policy at the start of month t.

    ``beitragsverrechnung() x prem_charged_inst_pp(t)`` — the *Bruttobeitrag* instalment
    less the *Beitragsverrechnung*, zero in a month that is not a payment month; the
    core's :func:`premiums` weights it by :func:`pols_prem`.  This is the number a
    *Produktinformationsblatt* prints beside the *Bruttobeitrag*, and the one the
    policyholder pays; the gap between them, :func:`prem_rebate_inst_pp`, is the
    anticipated *Ueberschuss* credited in advance — 30 % of every *Bruttobeitrag* at the
    shipped ratio, the *Ueberschussbeteiligung* of § 153 VVG through § 176 applied
    immediately as a reduction of the premium charged rather than accumulated, which is
    why this model carries no surplus account, no RfB and no declaration mechanic — and
    it can be withdrawn as far as the *Bruttobeitrag* and no further.

    The premium column of the statement is the money collected, as in every product
    (docs/core.md, "Contract data and charges").

    Override reason: the premium is the *Zahlbeitrag* instalment, the instalment due less
    the *Beitragsverrechnung*, products/berufsunfaehigkeit/technical-notes.md:415
    """
    return beitragsverrechnung() * prem_charged_inst_pp(t)


def claim_kinds():
    """The benefit kinds of :func:`claims`: ``BU_RENTE``, ``REINTEGRATION``, ``LAPSE``, and the
    one-off payments ``LUMP_SUM``, ``ASSIST`` and ``PREM_REFUND``; where a life can be in the
    AU state (:func:`au_len` above 0) the AU benefit ``AU``, the result column :func:`claims_au`.

    The last three are the result columns :func:`claims_lump_sum`, :func:`claims_assist` and
    :func:`prem_refund`, the payments of the core's hooks at the onset, the end of the
    benefit and the reactivation, each 0.0 where the hooks pay nothing, so that the total
    the net cash flow subtracts is the one of the three kinds before them.

    Override reason: the claims are the *BU-Rente*, the *Wiedereingliederungshilfe*, the
    zero lapse benefit and the one-off payments at the events of a claim,
    products/berufsunfaehigkeit/technical-notes.md:777
    """
    kinds = ("BU_RENTE", "REINTEGRATION", "LAPSE", "LUMP_SUM", "ASSIST", "PREM_REFUND")
    if au_len():
        return kinds + ("AU",)
    return kinds


def bu_rente_paid(t):
    """The *BU-Rente* of month t to the disabled cohorts in payment and to the § 174 run-off.

    The cohorts past the *Karenzzeit* and below :func:`paid_dur_end`, on a ``claim`` point
    with :func:`seed_karenz_m_left` above 0 those of :func:`dis_in_payment`, and all run-off
    slots, each carried as a population times its own *BU-Rente*; 0.0 from the end of the
    benefit.  :func:`claims_other` adds to it the back pay of the pending claims accepted,
    :func:`pending_back_pay`, where a claim is pending.
    """
    if benefit_ended(t):
        return 0.0
    val = dis_cohorts(t)[1]
    if seed_karenz_m_left():
        return sum(val[dis_in_payment(t)].tolist()) + sum(runoff_cohorts(t)[1])
    return (sum(val[karenz_m():paid_dur_end()].tolist())
            + sum(runoff_cohorts(t)[1]))


def claims_other(t, kind):
    """Benefit outgo at the start of month t of the kinds beside the core's lapse.

    ``"BU_RENTE"``
        the monthly annuity, paid in advance to the disabled cohorts past the
        *Karenzzeit* **and to all three § 174 run-off slots**, each already
        carried as a population times its own *BU-Rente*.  Zero from the
        *Leistungsendalter*, where the mass is held rather than deleted.  On a
        ``claim`` point with :func:`seed_karenz_m_left` above 0 the cohorts of
        :func:`dis_in_payment` are paid (:func:`bu_rente_paid`).  Where a claim is
        pending the back pay of the claims accepted, :func:`pending_back_pay`,
        is added, also after the end of the benefit.

    ``"REINTEGRATION"``
        the *Wiedereingliederungshilfe*, ``wiedereingliederung_m()``
        monthly *Renten* on each **completed** run-off, so a life that dies
        inside the run-off never returns to work and is paid nothing.  It is
        not gated at the *Leistungsendalter*: a life may return to work after
        it while the cover still runs.

    ``"LUMP_SUM"``, ``"ASSIST"``, ``"PREM_REFUND"``
        the one-off payments at the events of a claim, the result columns
        :func:`claims_lump_sum`, :func:`claims_assist` and :func:`prem_refund`.

    ``"LAPSE"`` is the core's, zero, always: :func:`benefit_lapse_pp` keeps its neutral 0.
    § 169 VVG through § 176 gives this contract a real *Rueckkaufswert* and § 165 a real
    *beitragsfreie BU-Rente*, and this model prices neither, because both are the release
    of a reserve it deliberately does not compute.  The kind exists so that the zero is a
    published scope statement rather than a missing column.

    Override reason: the *BU-Rente* is paid to the disabled cohorts past the *Karenzzeit*
    and the run-off slots, products/berufsunfaehigkeit/technical-notes.md:768, the
    *Wiedereingliederungshilfe* on completed run-offs,
    products/berufsunfaehigkeit/technical-notes.md:769, no per-policy amount times a
    decrement
    """
    if kind == "BU_RENTE":
        if pending_len():
            return bu_rente_paid(t) + pending_back_pay(t)
        return bu_rente_paid(t)
    if kind == "REINTEGRATION":
        if wiedereingliederung_m() == 0:
            return 0.0
        return (wiedereingliederung_m()
                * runoff_val(t, param("runoff_months"))              # noqa: F821
                * (1.0 - mort_rate_mth(t)))
    if kind == "LUMP_SUM":
        return claims_lump_sum(t)                                    # noqa: F821
    if kind == "ASSIST":
        return claims_assist(t)
    if kind == "PREM_REFUND":
        return prem_refund(t)
    if kind == "AU":
        return claims_au(t)
    raise ValueError("invalid kind")


def stamm_factor():
    """The share of a rule that falls once per contract and not per slice: 1.0 on the
    *Stammscheibe* of the contract, 0.0 on every other slice.

    ``is_stamm_slice()`` read as a factor, so that a per-contract expense is multiplied by it
    and the slices that are not the *Stammscheibe* (a *Dynamik*, a *Zuzahlung*, a *Nachversicherung*
    or any other slice) carry none of it. A point of the slice ``stamm`` is 1.0, and no error is
    raised on any point.

    Read by :func:`expenses` for the flat administration, the cost the insurer has per policy
    and not per euro of premium, docs/core.md, "The contract and its slices", rule 2.
    """
    return 1.0 if is_stamm_slice() else 0.0                          # noqa: F821


def expenses(t):
    """Total administration expense at the start of month t **[std]**.

    Three components, all shipped as standardizations because no German insurer publishes
    a BU charge structure and a pure risk contract carries no *Effektivkosten*
    disclosure:

    * **acquisition**, ``acq_bsum_rate() x prem_gross_level_pp() x beitragssumme_unit()``
      plus :func:`rating_acq_pp_once`, the one-off risk-check cost of a contract with a
      ``rating_kind`` other than ``none`` (150 EUR; 0 on the neutral value),
      the standard rate, 40 per mille on the *Maklerweg* or 5 per mille on the direkt
      channel (``sales_channel()``), and 5 per mille on a *Nettotarif* (``is_net_tariff()``)
      on every channel,
      levied **once, in the first projected month, and only on a new-business point**, the
      core's ``is_new_business()``, no policy month elapsed — an in-force point, also one a
      few months in force, has
      already incurred it, and charging it again at the valuation date is a numbered
      pitfall.  At 2.5 % of a 37-year *Beitragssumme* it is the largest single expense
      item in the model and it dominates the first month's :func:`net_cf`;
    * **proportional administration**, ``load_admin_prem_eff("prem") x prem_charged_inst_pp(t) x
      pols_prem(t)``, in every month a premium is due: a share of the *Bruttobeitrag*
      instalment, before the *Beitragsverrechnung*, not of :func:`premiums`; on the direkt
      channel the share is 11,5 % instead of 9 % (:func:`acq_run_prem_rate`);
    * **flat administration**, ``load_admin_pp_ann / 12`` per in-force policy per month,
      **uninflated**, because a German *Verwaltungskostenzuschlag* is fixed in the tariff
      at conclusion; a per-contract cost, borne by the *Stammscheibe* only
      (:func:`stamm_factor`), so a slice that is not the Stammscheibe of its contract
      carries none of it (docs/core.md, "The contract and its slices", rule 2).

    Commission is not a separate line: it sits inside ``acq_bsum_rate()``, the standard rate
    or the *Maklerweg*'s, which is the German
    taxonomy.  Claim handling is not here either — it is :func:`claim_expenses`, because
    it scales with claims rather than with policies.

    The loadings it pays out are the premium's, read on the costs of the premium,
    ``param_basis("prem", ...)``.

    Override reason: the acquisition charge is added to the proportional administration
    before the flat administration, ``(acq + prop) + flat``, an order the core's
    ``acq + maint + claim`` would reassociate, products/berufsunfaehigkeit/technical-notes.md:771
    """
    acq = 0.0
    if t == t_start() and is_new_business():                         # noqa: F821
        acq = (acq_bsum_rate()                                       # noqa: F821
               * prem_gross_level_pp() * beitragssumme_unit()
               + rating_acq_pp_once())                               # noqa: F821
    admin_prop = (load_admin_prem_eff("prem")                        # noqa: F821
                  * prem_charged_inst_pp(t) * pols_prem(t))
    admin_flat = param_basis("prem", "load_admin_pp_ann") / 12.0 * pols_if(t) * stamm_factor()  # noqa: F821
    return acq + admin_prop + admin_flat


def claim_expenses(t):
    """The *Leistungsbearbeitungskosten* at month t **[std]**.

    ``load_claim_assess_pp_once`` on each inception at the **end** of the month — the
    *Leistungspruefung* of a German BU claim is expensive and is incurred once, when the
    claim is decided — plus ``load_claim_admin_pp_mth`` on each month a claim is in payment,
    on the same population the *BU-Rente* is paid to: the disabled cohorts past the
    *Karenzzeit* and all three run-off slots, and nothing from the *Leistungsendalter*.

    Named separately from :func:`expenses` because it is the only expense line that scales
    with claims rather than with policies, and because both are flat euro amounts, which
    is what makes a heavier occupational class carry a premium slightly below the ratio of
    its inception rates.

    The loadings it pays out are the premium's, read on the costs of the premium,
    ``param_basis("prem", ...)``.
    """
    assess = param_basis("prem", "load_claim_assess_pp_once") * pols_inception(t)  # noqa: F821
    maint = 0.0
    if not benefit_ended(t):
        if seed_karenz_m_left():
            in_payment = sum(dis_cohorts(t)[0][dis_in_payment(t)].tolist())
        elif karenz_m() == 0 and not benefit_term_max_m():
            in_payment = pols_dis(t)
        else:
            in_payment = sum(dis_cohorts(t)[0][karenz_m():paid_dur_end()].tolist())
        paying = in_payment + pols_runoff(t)
        maint = param_basis("prem", "load_claim_admin_pp_mth") * paying  # noqa: F821
    return assess + maint


def net_cf(t):
    """The net liability cash flow of month t, **income positive**.

    The *Zahlbeitrag* collected, plus the back payment of the deferred premiums
    (:func:`prem_deferred_cf`), less the *BU-Rente*, the *Wiedereingliederungshilfe* and
    the (structurally zero) lapse benefit, less administration expense and
    *Leistungsbearbeitungskosten*.  The library-wide sign; :func:`liability_cf` publishes
    the same stream outgo-positive.

    The shape to expect is a large first-month strain — the whole acquisition charge falls
    in month 0 — then thin positive margins that thin further as the inception rate
    accelerates from the mid-forties, and turn negative in the last years before the
    *Endalter*, which is exactly the *Deckungsrueckstellung* this model does not compute
    being run down.

    Under the use ``bar`` the surplus paid out, :func:`surplus_payout`, is subtracted as well;
    where it is 0.0 the value is unchanged.

    Override reason: the claim total is subtracted at once and the
    *Leistungsbearbeitungskosten* after the expenses,
    products/berufsunfaehigkeit/technical-notes.md:823
    """
    base = (premiums(t) + prem_deferred_cf(t)                        # noqa: F821
            - claims(t) - expenses(t) - claim_expenses(t))
    payout = surplus_payout(t)
    if payout == 0.0:
        return base
    return base - payout


# --- the published identities ---

def check_net_cf_resid(t):
    """The cash-flow-statement residual in month t; zero everywhere.

    delib's first ruling: every model reconstructs :func:`net_cf` from its own published
    parts, so the headline number of a cash flow model is not the one quantity nothing
    checks.  The identity is

        net_cf(t) = prem_inst_pp(t) x pols_prem(t) + prem_deferred_cf(t)
                    - claims(t, "BU_RENTE") - claims(t, "REINTEGRATION")
                    - claims(t, "LAPSE") - claims(t, "LUMP_SUM")
                    - claims(t, "ASSIST") - claims(t, "PREM_REFUND")
                    - expenses(t) - claim_expenses(t) - surplus_payout(t)

    (the last term only where it is not 0.0, under the use ``bar``) and the premium leg is deliberately rebuilt from the *Zahlbeitrag* **actually billed**
    times the premium-paying count rather than read from the frame's ``premiums``.  It
    fails if a :func:`premiums` of this product's own came to weight the instalment by
    :func:`pols_if` instead of :func:`pols_prem` — this product's classic implementation
    error, and one that leaves every total in the frame looking plausible — and the
    claims are rebuilt kind by kind where :func:`net_cf` subtracts their total.

    Override reason: the premium leg is rebuilt from the *Zahlbeitrag* billed times the
    paying count, not from the frame, products/berufsunfaehigkeit/model.md:188
    """
    payout = surplus_payout(t)
    return net_cf(t) - (prem_inst_pp(t) * pols_prem(t) + prem_deferred_cf(t)  # noqa: F821
                        - (payout if payout != 0.0 else 0.0)
                        - claims(t, "BU_RENTE")
                        - claims(t, "REINTEGRATION")
                        - claims(t, "LAPSE")
                        - claims(t, "LUMP_SUM")
                        - claims(t, "ASSIST")
                        - claims(t, "PREM_REFUND")
                        - (claims(t, "AU") if au_len() else 0.0)
                        - expenses(t) - claim_expenses(t))


def check_net_cf_scale(t):
    """The scale of :func:`check_net_cf`'s tolerance in month t: the *BU-Rente*, at least 1.

    Override reason: the statement is checked relative to the month's BU-Rente per policy,
    products/berufsunfaehigkeit/technical-notes.md:823
    """
    return max(1.0, abs(bu_rente_pp(t)))                            # noqa: F821


def check_net_cf():
    """True when the cash flow statement reconciles in every projected month.

    No argument, one bool over all ``t``, the library-wide shape;
    :func:`check_net_cf_resid` gives the signed residual of the month that failed.

    The months are ``0 .. proj_len() - 1``, each within ``check_net_cf_tol(t)``.

    The months are counted from the valuation month, ``t = 0`` whatever the elapsed
    duration, so the frame opens at 0 and not at the core's ``t_start()``, the first
    projected month on the clock from issue.

    Override reason: the frame is indexed t = 0 ... proj_len() - 1,
    products/berufsunfaehigkeit/technical-notes.md:60
    """
    return all(abs(check_net_cf_resid(t)) <= check_net_cf_tol(t)     # noqa: F821
               for t in range(0, proj_len()))


def check_states_resid(t):
    """The state-decomposition residual at the start of month t; zero everywhere.

    ``pols_if(t) - pols_actv(t) - pols_dis(t) - pols_runoff(t)``.

    **This is the model's structural check, and it is not trivially zero**, because
    :func:`pols_if` is built by its own roll-forward off the two exits rather than as the
    sum of the three ledgers.  What it catches is a life that leaves one ledger without
    arriving in another, or arrives in two: a recovery that both rejoins ``pols_actv`` and
    stays in the run-off, an inception counted in the disabled ledger and left in the
    active one, a run-off slot that falls off the end of its list.  Every one of those is
    a first-order error in a multi-state model, and none of them shows in the cash flows
    as anything but a number that is slightly wrong.
    """
    resid = pols_if(t) - pols_actv(t) - pols_dis(t) - pols_runoff(t)
    if pending_len():
        resid = resid - pols_pending(t)
    if au_len():
        resid = resid - pols_au(t)
    return resid


def check_states():
    """True when the three ledgers account for the whole in-force population at every t."""
    return all(abs(check_states_resid(t))
               <= roll_fwd_tol() * max(pols_if_init(), 1.0)          # noqa: F821
               for t in range(0, proj_len() + 1))


def check_pols_roll_fwd_resid(t):
    """The in-force roll-forward residual in month t; zero everywhere.

    ``pols_if(t) - pols_if(t+1) - pols_death(t) - pols_lapse(t)``.  Death and lapse are the
    only exits, so inception, recovery and reactivation — which are internal transfers
    between the three ledgers — must **not** appear here.  Putting them in is how a
    multi-state model silently loses mass.

    **Trivially zero by construction** on this model, because :func:`pols_if` is defined
    by exactly this recursion.  It is published because it is the notes' own identity and
    because the substantive content of it — that the exits really are the only two — is
    asserted by :func:`check_states`, which compares that recursion against the ledgers.
    Read the two together: this one fixes the definition, that one tests it.
    """
    return pols_if(t) - pols_if(t + 1) - pols_death(t) - pols_lapse(t)


def check_pols_roll_fwd():
    """True when the in-force roll-forward closes in every projected month."""
    return all(abs(check_pols_roll_fwd_resid(t))
               <= roll_fwd_tol() * max(pols_if_init(), 1.0)          # noqa: F821
               for t in range(0, proj_len()))


def check_dis_roll_fwd_resid(t):
    """The disabled-ledger roll-forward residual in month t; zero everywhere.

    ``pols_dis(t+1) - pols_dis(t) + pols_death_dis(t) + pols_recovery(t)
    - pols_inception(t)``.  The disabled ledger gains the month's inceptions and loses its
    own deaths and its claim terminations, and nothing else — in particular it does **not**
    lose anything at the *Leistungsendalter*, where the benefit stops but the mass is
    held.  It is built by direct comparison of the ledger total against the flows, so a
    cohort dropping off the end of the vector, a duration shift that loses a slot, or a
    *Karenzzeit* mistakenly applied to the population rather than to the payment all fail
    here.
    """
    return (pols_dis(t + 1) - pols_dis(t) + pols_death_dis(t)
            + pols_recovery(t) - pols_dis_in(t))


def check_dis_roll_fwd():
    """True when the disabled ledger rolls forward exactly in every projected month."""
    return all(abs(check_dis_roll_fwd_resid(t))
               <= roll_fwd_tol() * max(pols_if_init(), 1.0)          # noqa: F821
               for t in range(0, proj_len()))


def check_runoff_roll_fwd_resid(t):
    """The § 174 run-off roll-forward residual in month t; zero everywhere.

    ``pols_runoff(t+1) - pols_runoff(t) + pols_death_runoff(t) + pols_reactivation(t)
    - pols_recovery(t)``.  The run-off gains the month's claim terminations and loses its
    own deaths and its completions, so a model that returns a recovery straight to
    ``pols_actv`` — the commonest way to forget § 174 — fails here immediately, and with
    it loses three monthly *BU-Renten* per recovery.
    """
    return (pols_runoff(t + 1) - pols_runoff(t) + pols_death_runoff(t)
            + pols_reactivation(t) - pols_recovery(t))


def check_runoff_roll_fwd():
    """True when the § 174 run-off ledger rolls forward exactly in every projected month."""
    return all(abs(check_runoff_roll_fwd_resid(t))
               <= roll_fwd_tol() * max(pols_if_init(), 1.0)          # noqa: F821
               for t in range(0, proj_len()))


def check_prem_split_resid(t):
    """The *Brutto* / *Zahl* split residual in month t; zero everywhere.

    ``prem_charged_inst_pp(t) - prem_inst_pp(t) - prem_rebate_inst_pp(t)``, per policy.
    The *Zahlbeitrag* instalment and the *Beitragsverrechnung* must add up to the
    *Bruttobeitrag* instalment due, so that the rebate no column publishes is recovered
    from the premium collected.  It also fixes the *Ratenzahlungszuschlag*'s place:
    ``prem_freq_load`` scales the *Bruttobeitrag* and the *Beitragsverrechnung* together,
    so it cancels out of this identity and ``beitragsverrechnung`` stays exactly the ratio
    the tariff quotes.
    """
    return prem_charged_inst_pp(t) - prem_inst_pp(t) - prem_rebate_inst_pp(t)


def check_prem_split():
    """True when *Zahlbeitrag* and *Beitragsverrechnung* add up to the instalment due."""
    return all(abs(check_prem_split_resid(t)) <= roll_fwd_tol()      # noqa: F821
               * max(1.0, abs(prem_gross_pp(t)))
               for t in range(0, proj_len()))


def check_cover_end_resid(t):
    """The cover-cessation residual in month t; zero everywhere.

    ``claims(t, "BU_RENTE")`` in every month whose attained age has reached
    ``benefit_end_age()``, plus ``premiums(t)`` in every month whose attained age has
    reached ``cover_end_age()``, and zero before both.

    The second term is vacuous by construction of :func:`proj_len`, which stops the frame
    in the last month of attained age ``cover_end_age() - 1``, and it is written anyway so
    that a change to the horizon cannot quietly extend the premium.  The first is the live
    one: on model point 9 the *Leistungsdauer* ends four years before the
    *Versicherungsdauer*, so from attained age 63 the *BU-Rente* is zero while the premium
    runs on to 67 — and the disabled mass is **held**, not deleted, so the state identities
    still close across the boundary.
    """
    resid = 0.0
    if benefit_ended(t):
        resid += claims(t, "BU_RENTE")
        if pending_len():
            resid -= pending_back_pay(t)
    if duration_mth(t) >= first_len():                               # noqa: F821
        resid += premiums(t)
    return resid


def check_cover_end():
    """True when benefit and premium both stop exactly at their own contractual ages."""
    return all(abs(check_cover_end_resid(t)) <= roll_fwd_tol()       # noqa: F821
               for t in range(0, proj_len()))


# --- the reserve of the first order ---

def res_len():
    """The length of the state vectors of the reserve's recursion, element ``z - 1`` the claim
    duration z: ``max(max_claim_dur(), first_len() + 1) + 1``.

    Long enough for every cohort of the best-estimate ledger (:func:`max_claim_dur`) and for
    every cohort a life active at inception reaches on the first-order clock, ``first_len() +
    1``, with one element behind them that no state reaches, so that a cohort moving to its
    next duration never falls off the vector.
    """
    return max(max_claim_dur(), first_len() + 1) + 1


def res_masks(s):
    """Which claim durations at month s of the first-order clock are inside the *Karenzzeit*
    and which are past their longest benefit term: ``(karenz, past_max)``, two bool arrays of
    length :func:`res_len`.

    The cohorts of index below ``karenz_m()`` and those of index :func:`paid_dur_end` and
    above, as in both ledgers; on a ``claim`` point with :func:`seed_karenz_m_left` above 0
    the element of the seeded cohort, ``seed_claim_dur() - 1 + t`` in the projection month
    ``t = s - duration_m_init()``, from ``t = 0`` on by that count, as :func:`dis_in_karenz`
    and :func:`dis_past_max` take it.
    """
    n = res_len()
    karenz = np.arange(n) < karenz_m()                               # noqa: F821
    past = np.arange(n) >= paid_dur_end()
    t = s - duration_m_init()                                        # noqa: F821
    zs = seed_claim_dur() - 1 + t
    if seed_karenz_m_left() and t >= 0 and zs < n:
        karenz[zs] = t < seed_karenz_m_left()
        past[zs] = (benefit_term_max_m() > 0
                    and t >= seed_karenz_m_left() + benefit_term_max_m())
    return karenz, past


def res_lump_pp(s, event):
    """The one-off payment per life at an event of a claim at the end of month s of the
    first-order clock, over the three columns the core's hooks book in.

    ``event`` ``inception``, ``benefit_end`` or ``reactivation``: the core's
    ``inception_lump_pp``, ``benefit_end_lump_pp`` or ``reactivation_lump_pp`` at the
    projection month ``t = s - duration_m_init()``, summed over ``claims_lump_sum``,
    ``claims_assist`` and ``prem_refund``; 0.0 where the hooks pay nothing.
    """
    t = s - duration_m_init()                                        # noqa: F821
    total = 0.0
    for column in ("claims_lump_sum", "claims_assist", "prem_refund"):
        if event == "inception":
            amount = inception_lump_pp(t, column)                    # noqa: F821
        elif event == "benefit_end":
            amount = benefit_end_lump_pp(t, column)                  # noqa: F821
        else:
            amount = reactivation_lump_pp(t, column)                 # noqa: F821
        total = total + amount
    return total


def res_month_terms(s):
    """The terms of month s of the first-order clock that the reserve's recursion reads.

    A tuple: the active lives' death rate :func:`mort_rate_first_mth` and inception rate
    :func:`inc_rate_first_mth`; the reserve premium of a paying life per 1 of the annual net
    premium, ``dyn_factor_first(s) x prem_pattern(policy_year_first(s)) / 12``, as the
    equivalence spreads the premium (:func:`pv_prem_unit_first`); the *BU-Rente* a claim
    that begins at the end of the month comes into payment on,
    :func:`rente_inception_pp_first`; 1.0 where the run-off is paid in the month, 0.0 from
    the end of the benefit; the one-off payments per life at the onset, at the end of the
    benefit and at the reactivation (:func:`res_lump_pp`); and, per claim duration, arrays of
    length :func:`res_len`: the disabled lives' death rate (:func:`dis_q_year_first`) and
    reactivation rate (:func:`recov_year_first`), the latter 0.0 for the seeded cohort of a
    ``claim_limited`` point in the months before :func:`seed_ack_m_left`, and as 0.0 or 1.0
    whether the cohort pays premium (inside the *Karenzzeit*), is paid the *BU-Rente* in the
    month, still carries its *BU-Rente* (not past its longest term) and ends its benefit at
    the end of the month (paid in it and not in the next, as :func:`pols_benefit_end`).
    """
    n = res_len()
    t = s - duration_m_init()                                        # noqa: F821
    karenz, past = res_masks(s)
    idx = cohort_year_idx(n)
    qd = dis_q_year_first(age_first(s))[idx]
    recov = recov_year_first()[idx]
    zs = seed_claim_dur() - 1 + t
    if 0 <= t < seed_ack_m_left():
        recov[zs] = 0.0
    ended = s >= benefit_end_mth()
    in_pay = ~karenz & ~past
    ends = np.zeros(n, dtype=bool)
    if not ended:
        if s + 1 >= benefit_end_mth():
            ends[:-1] = in_pay[:-1]
        else:
            ends[:-1] = in_pay[:-1] & res_masks(s + 1)[1][1:]
        paid = in_pay
    else:
        paid = np.zeros(n, dtype=bool)
    return (mort_rate_first_mth(s), inc_rate_first_mth(s),
            dyn_factor_first(s) * prem_pattern(policy_year_first(s)) / 12.0,  # noqa: F821
            rente_inception_pp_first(s), 0.0 if ended else 1.0,
            res_lump_pp(s, "inception"), res_lump_pp(s, "benefit_end"),
            res_lump_pp(s, "reactivation"), qd, recov, karenz.astype(float),
            paid.astype(float), (~past).astype(float), ends.astype(float))


def res_term_matrices():
    """The terms of :func:`res_month_terms` for the months ``0 .. first_len() - 1``, each
    stacked over the months: a scalar term an array indexed by s, a term per claim duration a
    matrix indexed by ``(s, z - 1)``."""
    months = [res_month_terms(s) for s in range(first_len())]
    return tuple(np.array([month[i] for month in months]) for i in range(len(months[0])))


def res_pup_term_matrices():
    """The terms of :func:`res_term_matrices` of a paid-up life per 1 EUR of insured monthly
    *BU-Rente*: no reserve premium, the *BU-Rente* a claim that begins comes into payment on
    the core's ``benefit_share()`` in every month, no *Beitragsdynamik*, and no one-off
    payments; every rate, mask and the *Wiedereingliederungshilfe*, which is counted in
    *Renten*, as the contract's.

    The terms :func:`res_sweep_on` reads on the basis ``paid_up``: its values are those of the
    benefits of the paid-up contract per 1 EUR of the paid-up *BU-Rente*.
    """
    terms = list(res_term_matrices())
    terms[2] = np.zeros(len(terms[2]))
    terms[3] = np.full(len(terms[3]), benefit_share())               # noqa: F821
    for i in (5, 6, 7):
        terms[i] = np.zeros(len(terms[i]))
    return tuple(terms)


def res_sweep(rate, window):
    """The values per life of the reserve's flows of the contract as it pays, the basis
    ``contract`` of :func:`res_sweep_on`."""
    return res_sweep_on("contract", rate, window)


def res_sweep_on(basis, rate, window):
    """The values per life of the reserve's flows on the first-order bases, by the product's
    recursion from the end of the cover back, the benefits and the reserve premium apart.

    A tuple of eight arrays, each per life at the start of a month, before its payments:
    the value of the benefits of an active life, of a life in claim per claim duration (its
    one-off payments, and its return to the active lives), of 1 of the *BU-Rente* a cohort
    carries per claim duration, of a life in each slot of the § 174 run-off and of 1 of the
    *BU-Rente* it is paid, and the value of 1 of the annual reserve premium for an active
    life, a life in claim per claim duration (inside the *Karenzzeit* it pays) and a life in
    the run-off (none, but after its return).  The month's flows: the *BU-Rente* to the
    cohorts in payment and to the run-off, the reserve premium of the active lives and of the
    cohorts in the *Karenzzeit* and the one-off payments of the month's events at its start,
    as the equivalence takes them; the *Wiedereingliederungshilfe* on each completed
    run-off; an active life dies, or becomes disabled at the end of the month into the first
    cohort at :func:`rente_inception_pp_first`, a life in claim dies, reactivates into the
    run-off with the *BU-Rente* it carries, or moves to its next duration, the *BU-Rente*
    stepped at the anniversary of the onset (:func:`cohort_anniv_step`), the run-off moves at
    the active lives' death rate and returns to the active lives after its last slot.  Each
    month is discounted at ``v = (1 + rate) ** (-1 / 12)``.

    ``window`` 0: the values at every month ``s = 0 .. first_len()``, the arrays indexed by
    s, 0.0 at ``first_len()``; ``window`` above 0, the *Zinszusatzreserve*: for every
    projection month t the values at ``s = duration_m_init() + t`` of the flows of the
    ``window`` months from s on at ``rate`` and, at their end, the values there at the
    interest of the reserve, ``res_sweep_on(basis, int_rate("res"), 0)``, the arrays indexed
    by t; a window that reaches past the end of the cover ends there, every value 0.0 from
    ``first_len()`` on.

    ``basis`` ``contract``: the terms of :func:`res_term_matrices`, the contract as it pays;
    ``paid_up``: those of :func:`res_pup_term_matrices`, the benefits of a paid-up life per
    1 EUR of insured monthly *BU-Rente*, whose values of the premium are 0.0.
    """
    if basis == "paid_up":
        terms = res_pup_term_matrices()
    else:
        terms = res_term_matrices()
    fl = first_len()
    n = res_len()
    slots = param("runoff_months")                                   # noqa: F821
    v = (1.0 + rate) ** (-1.0 / 12)
    step = cohort_anniv_step(n)
    reint = float(wiedereingliederung_m())
    if window:
        first, rows, steps = duration_m_init(), proj_len(), window   # noqa: F821
        terms = tuple(np.concatenate([x, np.zeros((window,) + x.shape[1:])]) for x in terms)
        plain = res_sweep_on(basis, int_rate("res"), 0)              # noqa: F821
        at = np.minimum(np.arange(first, first + rows) + window, fl)
        state = [x[at] for x in plain]
    else:
        first, rows, steps = 0, 1, fl
        state = [np.zeros(1), np.zeros((1, n)), np.zeros((1, n)), np.zeros((1, slots)),
                 np.zeros((1, slots)), np.zeros(1), np.zeros((1, n)), np.zeros((1, slots))]
        kept = [[x[0]] for x in state]
    zero = np.zeros((rows, 1))
    for k in range(steps - 1, -1, -1):
        rs = slice(first + k, first + k + rows)
        (qa, inc, prem, rinc, run_paid, lump_inc, lump_end, lump_reac,
         qd, recov, karenz, paid, carries, ends) = (x[rs] for x in terms)
        act_b, dis_b, val_b, run_b, runv_b, act_p, dis_p, run_p = state
        surv_d = 1.0 - qd
        stay_d = 1.0 - recov
        surv_a = 1.0 - qa
        val_new = (paid + v * surv_d * (stay_d * step * np.concatenate([val_b[:, 1:], zero], axis=1)
                                        + recov * runv_b[:, :1])) * carries
        dis_b_new = (lump_end[:, None] * surv_d * stay_d * ends
                     + v * surv_d * (stay_d * np.concatenate([dis_b[:, 1:], zero], axis=1)
                                     + recov * run_b[:, :1]))
        dis_p_new = (prem[:, None] * karenz
                     + v * surv_d * (stay_d * np.concatenate([dis_p[:, 1:], zero], axis=1)
                                     + recov * run_p[:, :1]))
        runv_new = np.empty((rows, slots))
        run_b_new = np.empty((rows, slots))
        run_p_new = np.empty((rows, slots))
        runv_new[:, :-1] = run_paid[:, None] + v * surv_a[:, None] * runv_b[:, 1:]
        runv_new[:, -1] = run_paid + reint * surv_a
        run_b_new[:, :-1] = v * surv_a[:, None] * run_b[:, 1:]
        run_b_new[:, -1] = lump_reac * surv_a + v * surv_a * act_b
        run_p_new[:, :-1] = v * surv_a[:, None] * run_p[:, 1:]
        run_p_new[:, -1] = v * surv_a * act_p
        onset = surv_a * inc
        stays = surv_a * (1.0 - inc)
        act_b_new = (lump_inc * onset
                     + v * (onset * (dis_b[:, 0] + rinc * val_b[:, 0]) + stays * act_b))
        act_p_new = prem + v * (onset * dis_p[:, 0] + stays * act_p)
        state = [act_b_new, dis_b_new, val_new, run_b_new, runv_new, act_p_new, dis_p_new,
                 run_p_new]
        beyond = np.arange(first + k, first + k + rows) >= fl
        if beyond.any():
            for x in state:
                x[beyond] = 0.0
        if not window:
            for values, x in zip(kept, state):
                values.append(x[0])
    if window:
        return tuple(state)
    return tuple(np.array(values[::-1]) for values in kept)


def res_prem_net_pp():
    """The reserve premium (*Reserveprämie*), a rate a year: the net premium of the
    first-order equivalence, without costs and unzillmered.

    The value of the benefits of an active life at inception over the value of 1 of the
    annual premium, both of :func:`res_sweep` at the interest of the reserve at ``s = 0``:
    struck at conclusion on a new-business active life, on the bases of the pricing run, so
    that the reserve of an active life at inception is 0.  Each month's premium is a twelfth
    of it times the *Beitragsdynamik* and the premium pattern of its policy year, as the
    *Bruttobeitrag* of the equivalence; no *Risikozuschlag*, no loading and no
    *Ratenzahlungszuschlag* enter it.
    """
    plain = res_sweep(int_rate("res"), 0)                            # noqa: F821
    return float(plain[0][0] / plain[5][0])


def res_state_values(s):
    """The reserve per life of the contract as it pays at the start of month s of the
    first-order clock, before its payments: ``(active, claim per life, claim per 1 of
    BU-Rente, run-off per life, run-off per 1 of BU-Rente)``.

    The value of the benefits less :func:`res_prem_net_pp` times the value of the premium,
    of :func:`res_sweep` at the interest of the reserve; the first a float, the others arrays
    per claim duration or run-off slot.  The reserve of the month as the contract stands,
    paying or free of premium, is :func:`res_life_values`.
    """
    plain = res_sweep(int_rate("res"), 0)                            # noqa: F821
    prem = res_prem_net_pp()
    return (float(plain[0][s] - prem * plain[5][s]), plain[1][s] - prem * plain[6][s],
            plain[2][s], plain[3][s] - prem * plain[7][s], plain[4][s])


def res_is_paid_up(s):
    """Whether the contract is free of premium in month s of the first-order clock: the core's
    ``is_prem_free`` at the projection month ``s - duration_m_init()``, ``paid_up`` or
    ``dormant``."""
    return is_prem_free(s - duration_m_init())                       # noqa: F821


def pup_unit_value(s):
    """The first-order value at the start of month s, before its payments, of the benefits of
    an active life per 1 EUR of insured monthly *BU-Rente* without premium: the *BU-Rente* in
    claim with its *Karenzzeit*, its longest term, the *Leistungsendalter*, the reactivation,
    the § 174 run-off and the *Wiedereingliederungshilfe*, at the interest of the reserve, the
    first value of :func:`res_sweep_on` on the basis ``paid_up``."""
    return float(res_sweep_on("paid_up", int_rate("res"), 0)[0][s])  # noqa: F821


def pup_rente_mth():
    """The paid-up monthly *BU-Rente* (*beitragsfreie BU-Rente*), in euros.

    The reserve of an active life of the paying contract at the start of the month of the
    *Beitragsfreistellung*, the core's ``prem_free_start_mth()``, divided by the first-order
    value of the benefits per 1 EUR of monthly *BU-Rente* there, :func:`pup_unit_value`: the
    *BU-Rente* that reserve buys without further premium, so that the reserve of the paid-up
    contract in that month is the reserve of the paying one, less the premium arrears set off
    at the conversion, :func:`arrears_setoff_pp` (§ 165 Abs. 3 VVG), which the reserve buys
    first; at 0.0 without arrears, so the reserve is that of the paying one as before.  0.0
    where it lies below the minimum of the tariff, the item ``pup_min_rente_mth`` of the
    product's ``param_tariff_type.csv``, 0.0, the neutral value, under which a reserve of 0 or
    more buys its *BU-Rente*, and where no benefit is left to buy.

    Where the contract is already free of premium at the valuation date
    (:func:`is_prem_free` of :func:`t_start`, ``paid_up`` or ``dormant``) and states a paid-up
    annuity, :func:`paid_up_annuity_pp_init` above 0, the stated benefit is the Bestandswert:
    the annuity of the Bestandsfuehrung, a year's amount per policy, divided by twelve, is the
    monthly *BU-Rente*, and the reserve is not derived from the paying contract's.  The
    minimum of the tariff applies to it as to the derived one.  On every other point the
    derivation below stands.

    Override reason: BU sets the arrears of a contract in arrears off at its conversion into
    the paid-up contract, docs/core.md; BU takes a paid-up annuity stated at the valuation
    date as the paid-up benefit, docs/core.md
    """
    if is_prem_free(t_start()) and paid_up_annuity_pp_init() > 0.0:  # noqa: F821
        rente = paid_up_annuity_pp_init() / 12.0                     # noqa: F821
        if rente < param("pup_min_rente_mth"):                       # noqa: F821
            return 0.0
        return rente
    s = prem_free_start_mth()                                        # noqa: F821
    unit = pup_unit_value(s)
    if unit <= 0.0:
        return 0.0
    rente = max(0.0, res_state_values(s)[0] - arrears_setoff_pp()) / unit  # noqa: F821
    if rente < param("pup_min_rente_mth"):                           # noqa: F821
        return 0.0
    return rente


def res_pup_state_values(s):
    """The reserve per life of the paid-up contract at the start of month s of the
    first-order clock, before its payments, as :func:`res_state_values`: the values of
    :func:`res_sweep_on` on the basis ``paid_up`` at the interest of the reserve, those per
    life times the paid-up *BU-Rente* :func:`pup_rente_mth`, those per 1 of the *BU-Rente* a
    cohort carries as they stand; no premium."""
    unit = res_sweep_on("paid_up", int_rate("res"), 0)               # noqa: F821
    rente = pup_rente_mth()
    return (rente * float(unit[0][s]), rente * unit[1][s], unit[2][s], rente * unit[3][s],
            unit[4][s])


def res_life_values(s):
    """The reserve per life at the start of month s of the first-order clock as the contract
    stands in it: :func:`res_pup_state_values` where it is free of premium
    (:func:`res_is_paid_up`), from the month of the *Beitragsfreistellung* on, else
    :func:`res_state_values`, the paying contract's, whose active lives are lowered from the end
    of a premium pause by ``pause_rente_cut_mth() x pup_unit_value(s)``."""
    if res_is_paid_up(s):
        return res_pup_state_values(s)
    values = res_state_values(s)
    if pause_benefit_end_mth() >= 0 and s >= pause_benefit_end_mth():
        # the reserve of the active lives rests on the BU-Rente before the cut of the pause
        values = (values[0] - pause_rente_cut_mth() * pup_unit_value(s),) + tuple(values[1:])
    return values


def res_tariff_pp(t):
    """The reserve of an active life at the start of month t, before its payments.

    The first element of :func:`res_life_values` at ``s = duration_m_init() + t``: the
    prospective value on the first-order bases of the *BU-Rente* in claim, with its
    *Karenzzeit*, its longest term, the *Leistungsendalter*, the reactivation and the § 174
    run-off, and of the one-off payments, the *Wiedereingliederungshilfe* among them, less
    the reserve premium :func:`res_prem_net_pp`; in a month free of premium the value of the
    paid-up *BU-Rente* :func:`pup_rente_mth` without premium.  0.0 outside the frame and
    before :func:`res_from_mth`.  The core's ``res_tariff`` weights it by :func:`res_pols`.

    Override reason: the reserve of BU's active lives is the value of a recursion of the
    product over the active lives, the claim cohorts and the run-off, whose lives return to
    the active lives, which the core's chain of death and survival does not carry, docs/core.md
    """
    if t < res_from_mth() or t >= proj_len():                        # noqa: F821
        return 0.0
    return res_life_values(duration_m_init() + t)[0]                 # noqa: F821


def res_pols(t):
    """The count the reserve of an active life is weighted by in month t, :func:`pols_actv`.

    Override reason: :func:`res_tariff_pp` is the reserve of an active life; the lives in
    claim and in the run-off have the reserve of their cohorts, docs/core.md
    """
    return pols_actv(t)


def res_claim_value(t, window):
    """The reserve of the lives in claim and in the run-off at the start of month t, before its
    payments: on the reserve's values of :func:`res_life_values` at ``s = duration_m_init() +
    t``, with ``window`` on those of the *Zinszusatzreserve*, :func:`zzr_state_values`.

    Each cohort of :func:`dis_cohorts` by its lives times the reserve per life of its claim
    duration and by the *BU-Rente* it carries times the reserve per 1 of *BU-Rente*, and each
    slot of :func:`runoff_cohorts` alike, added cohort by cohort from the first, the claim
    ledger before the run-off; the cohorts of the *Karenzzeit* among them.
    """
    if window:
        values = zzr_state_values(t)
    else:
        values = res_life_values(duration_m_init() + t)              # noqa: F821
    pols, val = dis_cohorts(t)
    n = len(pols)
    run_pols, run_val = runoff_cohorts(t)
    claim = (sum((pols * values[1][:n]).tolist())
             + sum((val * values[2][:n]).tolist()))
    run = (sum(p * x for p, x in zip(run_pols, values[3].tolist()))
           + sum(p * x for p, x in zip(run_val, values[4].tolist())))
    return claim + run


def res_claim(t):
    """The *Deckungsrückstellung* of the lives in claim at month t: the reserve of the claim
    cohorts and of the § 174 run-off, :func:`res_claim_value`, on the first-order bases of the
    reserve; 0.0 outside the frame and before :func:`res_from_mth`.

    A result column of the schema of the result tables, part of the core's ``res_tariff``
    beside the reserve of the active lives.  Per cohort the reserve per life (its one-off
    payments, its premium inside the *Karenzzeit* and its return to the active lives) and per
    1 of the *BU-Rente* it carries (the *BU-Rente* with its *Leistungsdynamik*, its longest
    term, the *Leistungsendalter*, the reactivation into the run-off and the
    *Wiedereingliederungshilfe*), the states of the product (a seeded *Karenzzeit*, a limited
    acknowledgement) in the masks of :func:`res_month_terms`.  Where a claim is pending or a
    life can be in the AU state, the reserve of the pending ledger, :func:`res_pending_value`,
    and of the AU state, :func:`res_au_value`, is added: the value of the state each goes
    into, in the month of the transition.

    Override reason: BU keeps its lives in claim in cohorts by the months since the onset and
    in the run-off, each valued by the product's recursion of its reserve, docs/core.md
    """
    if t < res_from_mth() or t >= proj_len():                        # noqa: F821
        return 0.0
    value = res_claim_value(t, False)
    if pending_len():
        value = value + res_pending_value(t)
    if au_len():
        value = value + res_au_value(t)
    return value


def res_transition_values(s):
    """The reserve per life at the start of month s of the first-order clock of the states a
    life of the pending ledger or of the AU state goes into: ``(active, claim per life, claim
    per 1 of BU-Rente)``, of :func:`res_life_values`; 0.0 and arrays of 0.0 from
    ``first_len()`` on, where the cover has ended."""
    if s >= first_len():
        n = res_len()
        return 0.0, np.zeros(n), np.zeros(n)
    act, claim, claim_val, _run, _run_val = res_life_values(s)
    return act, claim, claim_val


def res_pending_value(t):
    """The reserve of the pending ledger at the start of month t, before its payments.

    Per slot of :func:`pending_cohorts`, the value of the state its claims go into, taken in
    the month of the transition: rolled forward on the first-order disabled lives' death rate
    of their duration (:func:`res_term_matrices`) and discounted at the interest of the reserve
    to the end of the month of the decision, the accepted share :func:`claim_accept_share` at
    the reserve of a life in claim at its next duration per life and per 1 of its *BU-Rente*
    (:func:`res_transition_values`) with the back pay and the refund owed, the rest at the
    reserve of an active life; less the reserve premium :func:`res_prem_net_pp` the pending
    lives pay in the months of the assessment.  The back pay and the refund grow by the months
    still to run as in the ledger.  0.0 where no claim is pending.
    """
    pols, val, back, refund = pending_cohorts(t)
    (_qa, _inc, prem, _rinc, _run_paid, _lump_inc, _lump_end, _lump_reac, qd, _recov,
     _karenz, _paid, _carries, _ends) = res_term_matrices()
    s0 = duration_m_init() + t                                       # noqa: F821
    fl = first_len()
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    prem_net = res_prem_net_pp()
    step = cohort_anniv_step(len(pols))
    share = claim_accept_share()
    total = 0.0
    for i in range(len(pols)):
        if pols[i] == 0.0:
            continue
        lives, rente, owed = pols[i], val[i], back[i] + refund[i]
        value, disc = 0.0, 1.0
        months = max(claim_decision_m() - 1 - i, 0) + 1
        for j in range(months):
            s = s0 + j
            if s >= fl:
                break
            if not res_is_paid_up(s):
                value = value - disc * lives * prem_net * prem[s]
            paid = pending_paid(t + j)[i + j]
            owed = owed + paid * (rente + lives * prem_inst_pp(t + j))
            surv = 1.0 - qd[s, i + j]
            lives, rente, owed = lives * surv, rente * surv * step[i + j], owed * surv
            disc = disc * v
        act, claim, claim_val = res_transition_values(s0 + months)
        z = i + months
        value = value + disc * (share * (lives * claim[z] + rente * claim_val[z] + owed)
                                + (1.0 - share) * lives * act)
        total = total + value
    return total


def res_au_value(t):
    """The reserve of the AU state at the start of month t, before its payments.

    Per slot of :func:`au_cohorts`, the AU benefit of its months left at the start of each,
    and at the end of each month the value of the state its lives go into, taken in the month
    of the transition: the lives that become disabled at the reserve of a life in claim at
    their next duration per life and per 1 of their *BU-Rente*, those that recover and, at
    the end of the last month, those that stay at the reserve of an active life
    (:func:`res_transition_values`); on the first-order active lives' death rate and the
    rates of the AU state, discounted at the interest of the reserve.  No premium.  0.0 where
    no life can be in the AU state.
    """
    pols, val = au_cohorts(t)
    n = len(pols)
    (qa, _inc, _prem, _rinc, _run_paid, _lump_inc, _lump_end, _lump_reac, _qd, _recov,
     _karenz, _paid, _carries, _ends) = res_term_matrices()
    s0 = duration_m_init() + t                                       # noqa: F821
    fl = first_len()
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    bu = 1.0 - (1.0 - au_bu_rate()) ** (1.0 / 12.0)
    rec = 1.0 - (1.0 - au_recov_rate()) ** (1.0 / 12.0)
    step = cohort_anniv_step(n)
    total = 0.0
    for i in range(n):
        if pols[i] == 0.0:
            continue
        lives, rente = pols[i], val[i]
        value, disc = 0.0, 1.0
        for j in range(n - i):
            s = s0 + j
            if s >= fl:
                break
            if not benefit_ended(t + j):
                value = value + disc * rente
            surv = 1.0 - qa[s]
            act, claim, claim_val = res_transition_values(s + 1)
            z = i + j + 1
            stays = lives * surv * (1.0 - bu)
            back = stays if j == n - i - 1 else stays * rec
            value = value + disc * v * (lives * surv * bu * claim[z]
                                        + rente * surv * bu * step[i + j] * claim_val[z]
                                        + back * act)
            lives, rente = stays * (1.0 - rec), rente * surv * (1.0 - bu) * (1.0 - rec)
            disc = disc * v
        total = total + value
    return total


def zzr_state_values(t):
    """The values per life of the *Zinszusatzreserve* at the start of projection month t, as
    :func:`res_state_values`: on :func:`res_sweep` at the core's ``zzr_int_rate()`` for the
    ``zzr_window_mth()`` months from ``s = duration_m_init() + t`` on and the interest of the
    reserve after them, the same reserve premium :func:`res_prem_net_pp`; in a month free of
    premium (:func:`res_is_paid_up`) on :func:`res_sweep_on` on the basis ``paid_up``, those
    per life times the paid-up *BU-Rente* :func:`pup_rente_mth`, as :func:`res_life_values`."""
    if res_is_paid_up(duration_m_init() + t):                        # noqa: F821
        window = res_sweep_on("paid_up", zzr_int_rate(), zzr_window_mth())  # noqa: F821
        rente = pup_rente_mth()
        return (rente * float(window[0][t]), rente * window[1][t], window[2][t],
                rente * window[3][t], window[4][t])
    window = res_sweep(zzr_int_rate(), zzr_window_mth())             # noqa: F821
    prem = res_prem_net_pp()
    return (float(window[0][t] - prem * window[5][t]), window[1][t] - prem * window[6][t],
            window[2][t], window[3][t] - prem * window[7][t], window[4][t])


def zzr_pp(t):
    """The *Zinszusatzreserve* of an active life at the start of month t (§ 5 Abs. 4 DeckRV).

    Where the *Referenzzins* lies below the interest of the reserve, the reserve of an active
    life at the *Referenzzins* for the next fifteen years and the interest of the reserve
    after them, :func:`zzr_state_values`, less the reserve :func:`res_tariff_pp`; both on the
    same flows, rates and reserve premium, no lapse and no capital election.  0.0 outside the
    frame, before :func:`res_from_mth`, and where the *Referenzzins* is not below the interest
    of the reserve, without reading the window.  The core's ``zzr`` weights it by
    :func:`res_pols`.

    Override reason: the reserve of BU's active lives is the value of the product's own
    recursion over its ledgers, which the window of the Referenzzins reaches into, the
    claim cohorts and the run-off included, docs/core.md
    """
    if t < res_from_mth() or t >= proj_len():                        # noqa: F821
        return 0.0
    if not zzr_int_rate() < int_rate("res"):                         # noqa: F821
        return 0.0
    return zzr_state_values(t)[0] - res_life_values(duration_m_init() + t)[0]  # noqa: F821


def zzr_claim(t):
    """The *Zinszusatzreserve* of the lives in claim at month t (§ 5 Abs. 4 DeckRV).

    ``res_claim_value(t, True) - res_claim_value(t, False)``: the reserve of the claim
    cohorts and the run-off at the *Referenzzins* in the window less their reserve, where the
    *Referenzzins* lies below the interest of the reserve; 0.0 where it does not, without
    reading the window, and outside the frame.

    Override reason: BU values its lives in claim in cohorts and in the run-off, docs/core.md
    """
    if t < res_from_mth() or t >= proj_len():                        # noqa: F821
        return 0.0
    if not zzr_int_rate() < int_rate("res"):                         # noqa: F821
        return 0.0
    return res_claim_value(t, True) - res_claim_value(t, False)


# --- the surplus on the reserve ---

def res_risk_prem_pp(t):
    """The first-order risk premium (*Risikobeitrag*) of an active life in month t.

    The reserve premium of the month less its savings part, ``pi(s) + V(s) - v V(s + 1)`` at
    ``s = duration_m_init() + t``: ``V`` the reserve of an active life of
    :func:`res_life_values`, ``pi`` the month's reserve premium, :func:`res_prem_net_pp` times
    the month's premium unit of :func:`res_term_matrices`, 0.0 where the contract is free of
    premium, and ``v`` the month's discount at the interest of the reserve.  By the recursion
    of :func:`res_sweep_on` it is the one-off payment at the onset times its probability and
    the discounted sum at risk, the value of a claim that begins less the reserve, times the
    probability of the onset, less the reserve times the probability of death.
    """
    s = duration_m_init() + t                                        # noqa: F821
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    prem = 0.0
    if not res_is_paid_up(s):
        prem = res_prem_net_pp() * float(res_term_matrices()[2][s])
    return prem + res_life_values(s)[0] - v * res_life_values(s + 1)[0]


def surplus_int_base_pp(t):
    """The base of the interest surplus of month t per policy: the *Deckungskapital*
    ``res_tariff(t)`` per policy in force, :func:`pols_if`; 0.0 where none is in force.

    BU allocates by month, its projection month t; the core's rate ``surplus_int_rate(t)`` is
    0.0, and a rule's rate is the rate of the month.

    Override reason: BU's interest surplus is the interest on its Deckungskapital, the
    reserve of the active lives and of the lives in claim, docs/core.md
    """
    pols = pols_if(t)                                                # noqa: F821
    if pols == 0.0:
        return 0.0
    return float(res_tariff(t) / pols)                               # noqa: F821


def surplus_risk_base_pp(t):
    """The base of the risk surplus of month t per policy: the first-order risk premium of the
    active lives, :func:`res_risk_prem_pp` times :func:`pols_actv`, per policy in force; 0.0
    where none is in force.

    Override reason: BU's risk surplus is a share of the first-order risk premium of its active
    lives, docs/core.md
    """
    pols = pols_if(t)                                                # noqa: F821
    if pols == 0.0:
        return 0.0
    return float(res_risk_prem_pp(t) * pols_actv(t) / pols)


def surplus_cost_base_pp(t):
    """The base of the cost surplus of month t per policy: the *Bruttobeitrag* instalment
    :func:`prem_charged_inst_pp` of the lives that pay, :func:`pols_prem`, per policy in
    force; 0.0 where none is in force.

    Override reason: BU's cost surplus is a share of the premium the tariff charges, docs/core.md
    """
    pols = pols_if(t)                                                # noqa: F821
    if pols == 0.0:
        return 0.0
    return float(prem_charged_inst_pp(t) * pols_prem(t) / pols)


def surplus_credit_pp(t):
    """The surplus the use of the contract receives in month t, per policy.

    The core's ``surplus_total_pp(t)``, the interest, the risk and the cost surplus of the
    month, where it is not 0.0 and the use ``surplus_use()`` is not ``beitragsverrechnung``;
    0.0 else, the use read only where there is a surplus.  The *Beitragsverrechnung* stays
    the share of the premium the column ``beitragsverrechnung`` states
    (:func:`prem_rebate_inst_pp`) and receives no stream; every other use of the class's list
    (``bonusrente``, ``ansammlung``, ``fonds``, ``schlussueberschuss``, ``bar``) reads this
    cell, and what it buys is the rule's.  No cash flow and no check reads it.
    """
    total = surplus_total_pp(t)                                      # noqa: F821
    if total == 0.0 or surplus_use() == "beitragsverrechnung":       # noqa: F821
        return 0.0
    return total


# --- the result frames ---

def claims_au(t):
    """The benefits of month t on an *Arbeitsunfähigkeit*.

    The values of the AU ledger :func:`au_cohorts`, each life paid its AU benefit in advance
    in every month of it, at most :func:`au_m_max` months; 0.0 from the end of the benefit and
    where no life can be in the AU state (:func:`au_len` 0), as on every shipped point.  A
    claim kind of :func:`claims`, ``AU``, where it can be above 0.
    """
    if not au_len() or benefit_ended(t):
        return 0.0
    return sum(au_cohorts(t)[1].tolist())


def claims_ci(t):
    """The benefits of month t on a critical illness; 0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.
    """
    return 0.0


def claims_care(t):
    """The care benefits of month t; 0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.
    """
    return 0.0


def pols_benefit_end(t):
    """The lives whose *BU-Rente* ends at the end of month t for its term, at the start of
    month t + 1.

    The survivors in claim of the cohorts paid in month t (:func:`dis_in_payment`) that are
    not paid in month t + 1 because the benefit has ended there (:func:`benefit_ended`, the
    *Leistungsendalter* or the calendar month of its end) or the cohort is past its longest
    benefit term (:func:`dis_past_max`); a death or a reactivation ends no benefit here, and
    the run-off is not counted.  0.0 once the benefit has ended.  The count on which
    :func:`lump_payment` books the core's hook ``benefit_end_lump_pp``.
    """
    if benefit_ended(t):
        return 0.0
    pols = dis_cohorts(t + 1)[0]
    paid = dis_in_payment(t)
    m = min(len(paid), len(pols) - 1)
    ends = paid[:m].copy()
    if not benefit_ended(t + 1):
        ends &= dis_past_max(t + 1)[1:m + 1]
    return sum(pols[1:m + 1][ends].tolist())


def lump_payment(t, column):
    """The one-off payments of month t booked in the result column ``column``.

    The core's hooks per life times the count of their event in month t, added in this order:
    ``inception_lump_pp(t, column)`` on :func:`pols_inception`, ``benefit_end_lump_pp(t,
    column)`` on :func:`pols_benefit_end` and ``reactivation_lump_pp(t, column)`` on
    :func:`pols_reactivation`.  A hook of 0.0, the neutral value, adds nothing and reads no
    count, so the payment is 0.0 where every hook pays nothing.
    """
    total = 0.0
    amount = inception_lump_pp(t, column)                            # noqa: F821
    if amount:
        total = total + amount * pols_inception(t)
    amount = benefit_end_lump_pp(t, column)                          # noqa: F821
    if amount:
        total = total + amount * pols_benefit_end(t)
    amount = reactivation_lump_pp(t, column)                         # noqa: F821
    if amount:
        total = total + amount * pols_reactivation(t)
    return total


def claims_lump_sum(t):
    """The one-off benefits of month t, a capital benefit or an immediate aid.

    ``lump_payment(t, "claims_lump_sum")``: the core's hooks of the events of a claim booked
    in this column, 0.0 where they pay nothing; a claim kind of :func:`claims`, ``LUMP_SUM``.

    Override reason: BU books the one-off payments at the onset, the end of the benefit and
    the reactivation of a claim on the counts of its ledgers, docs/core.md
    """
    return lump_payment(t, "claims_lump_sum")


def claims_assist(t):
    """The one-off aids of month t for a reorganisation of the business and for rehabilitation,
    beside the reintegration aid of ``claims_reintegration``.

    ``lump_payment(t, "claims_assist")``, 0.0 where the core's hooks pay nothing; a claim kind
    of :func:`claims`, ``ASSIST``.
    """
    return lump_payment(t, "claims_assist")


def surplus_payout(t):
    """The surplus paid out in month t.

    A result column of the schema of the result tables, of this product class alone.  Where
    the use ``surplus_use()`` is not ``bar``, 0.0; under ``bar`` the surplus share of the
    instalment, :func:`surplus_share_inst_pp`, times the premium-paying count
    :func:`pols_prem`, paid out at every premium due date.  An outgo of the cash flow
    statement, read by :func:`net_cf` and :func:`check_net_cf_resid`.
    """
    if surplus_use() != "bar":                                       # noqa: F821
        return 0.0
    return surplus_share_inst_pp(t) * pols_prem(t)                   # noqa: F821


def prem_refund(t):
    """The premiums paid during the assessment of a claim and refunded in month t after its
    acknowledgement.

    ``lump_payment(t, "prem_refund")``, 0.0 where the core's hooks pay nothing; a claim kind
    of :func:`claims`, ``PREM_REFUND``, an outgo of the month.  Where a claim is pending,
    :func:`pending_len` above 0, the refund of the premiums paid in the months of the
    assessment on the claims accepted, :func:`pending_refund`, is added.
    """
    if pending_len():
        return lump_payment(t, "prem_refund") + pending_refund(t)
    return lump_payment(t, "prem_refund")


def pols_pending(t):
    """The count of lives at the start of month t whose claim is reported and not yet decided.

    The lives of the pending ledger :func:`pending_cohorts`; 0.0 where no claim is pending,
    :func:`pending_len` 0, as on every shipped point.  A count, not a flow: a life in it is
    in force (:func:`check_states`) and pays premium (:func:`pols_prem`).
    """
    if not pending_len():
        return 0.0
    return sum(pending_cohorts(t)[0].tolist())


def result_cf_columns():
    """The columns of :func:`result_cf`, ``(label, cell)`` pairs in their order.

    The frame is the table of cash flows, indexed by policy month t.

    ``pols_if`` is the start-of-month count, which is the weight applied to every cash
    flow on the same row, and its first value is ``pols_if_init()`` exactly.  The three
    state columns beside it decompose it — *aktiv*, *leistungspflichtig* and the § 174
    run-off — and ``pols_prem`` is the premium-paying count, which is **below**
    ``pols_if`` wherever anyone is in claim past the *Karenzzeit*.

    ``premiums`` is the *Zahlbeitrag*, the money collected: the *Bruttobeitrag* instalment
    less the *Beitragsverrechnung*, which is the cell :func:`prem_rebate_inst_pp` and no
    column.  ``claims_lapse`` is a column of zeros — there is no surrender
    or paid-up cash flow in this model — and is published rather than dropped so that the
    scope statement is made rather than inferred.  ``liability_cf`` is ``net_cf``
    outgo-positive.

    The frame runs ``t = 0 ... proj_len() - 1`` and stops: cover ceases at attained age
    ``cover_end_age()`` with nothing payable, and a claim still in payment at the horizon
    simply stops.

    Behind the statement stand the result columns of the schema build, ``res_tariff``, ``zzr``,
    ``claims_annuity_bonus``, ``prem_deferred_cf``, ``claims_lump_sum``, ``res_claim``,
    ``pols_paid_up``, ``claims_au``, ``claims_ci``, ``claims_care``, ``claims_assist``,
    ``surplus_payout``, ``prem_refund`` and ``pols_pending``: each but ``prem_deferred_cf`` is
    zero in every month, since no formula computes it yet, and none of them enters ``net_cf``
    or a check. ``prem_deferred_cf``, the back payment of the deferred premiums, is computed by
    the deferral and enters ``net_cf`` and ``check_net_cf_resid``. Of the others
    ``claims_lump_sum``, ``claims_assist`` and ``prem_refund``, the one-off payments of the
    core's hooks at the events of a claim, which are claim kinds of :func:`claims` and 0.0
    where the hooks pay nothing, and the reserve: ``res_tariff``, the *Deckungskapital* of the
    active lives (:func:`res_tariff_pp` times :func:`res_pols`) and of the lives in claim,
    ``res_claim`` (:func:`res_claim`), at the start of the month, and ``zzr``, the
    *Zinszusatzreserve* of both (:func:`zzr_pp`, :func:`zzr_claim`), enter no other cell.

    Override reason: the statement carries the three state counts, the paying count, the
    three claim kinds and the claims-handling cost,
    products/berufsunfaehigkeit/technical-notes.md:789-791
    """
    return (
        ("pols_if", pols_if),                                        # noqa: F821
        ("pols_actv", pols_actv),                                    # noqa: F821
        ("pols_dis", pols_dis),                                      # noqa: F821
        ("pols_runoff", pols_runoff),                                # noqa: F821
        ("pols_prem", pols_prem),                                    # noqa: F821
        ("premiums", premiums),                                      # noqa: F821
        ("claims_bu_rente", lambda t: claims(t, "BU_RENTE")),        # noqa: F821
        ("claims_reintegration",
         lambda t: claims(t, "REINTEGRATION")),                      # noqa: F821
        ("claims_lapse", lambda t: claims(t, "LAPSE")),              # noqa: F821
        ("expenses", expenses),                                      # noqa: F821
        ("claim_expenses", claim_expenses),                          # noqa: F821
        ("liability_cf", liability_cf),                              # noqa: F821
        ("net_cf", net_cf),                                          # noqa: F821
        ("res_tariff", res_tariff),                                  # noqa: F821
        ("zzr", zzr),                                                # noqa: F821
        ("claims_annuity_bonus", claims_annuity_bonus),              # noqa: F821
        ("prem_deferred_cf", prem_deferred_cf),                      # noqa: F821
        ("claims_lump_sum", claims_lump_sum),                        # noqa: F821
        ("res_claim", res_claim),                                    # noqa: F821
        ("pols_paid_up", pols_paid_up),                              # noqa: F821
        ("claims_au", claims_au),                                    # noqa: F821
        ("claims_ci", claims_ci),                                    # noqa: F821
        ("claims_care", claims_care),                                # noqa: F821
        ("claims_assist", claims_assist),                            # noqa: F821
        ("surplus_payout", surplus_payout),                          # noqa: F821
        ("prem_refund", prem_refund),                                # noqa: F821
        ("pols_pending", pols_pending),                              # noqa: F821
    )


def result_cf():
    """The frame of :func:`result_cf_columns` over ``range(0, proj_len())``.

    The months are counted from the valuation month, ``t = 0`` whatever the elapsed
    duration, so the frame opens at 0 and not at the core's ``t_start()``, the first
    projected month on the clock from issue.

    Override reason: the frame is indexed t = 0 ... proj_len() - 1,
    products/berufsunfaehigkeit/technical-notes.md:60
    """
    ts = list(range(0, proj_len()))
    return pd.DataFrame(                                             # noqa: F821
        {label: [cell(t) for t in ts] for label, cell in result_cf_columns()},
        index=pd.Index(ts, name="t"),                                # noqa: F821
    )


def result_states_columns():
    """The columns of :func:`result_states`, ``(label, cell)`` pairs in their order.

    The frame is the table of transitions, rates and per-policy amounts by policy month t.

    The transition columns are the flows at the **end** of month ``t``, so they are the
    difference between one :func:`result_cf` row's state columns and the next.

    ``recov_rate`` is the only column that is not a function of ``t`` alone: reactivation
    depends on claim duration, not on the projection month.  What is published here is
    ``recov_rate(t + 1)`` — the rate faced at month ``t`` by the cohort that entered claim
    duration 1 in month 0, which is exactly the duration profile laid out along ``t``.
    Read it as the shape of the assumption, not as the rate applied in that month; the
    rate applied to a cohort is ``recov_rate(z)`` and belongs to the cohort.

    Override reason: the frame publishes the transitions, the rates and the per-policy
    amounts of the three-state ledger, products/berufsunfaehigkeit/technical-notes.md:812
    """
    return (
        ("pols_inception", pols_inception),                          # noqa: F821
        ("pols_recovery", pols_recovery),                            # noqa: F821
        ("pols_reactivation", pols_reactivation),                    # noqa: F821
        ("pols_death", pols_death),                                  # noqa: F821
        ("pols_lapse", pols_lapse),                                  # noqa: F821
        ("inc_rate", inc_rate),                                      # noqa: F821
        ("recov_rate", lambda t: recov_rate(t + 1)),                 # noqa: F821
        ("mort_rate", mort_rate),                                    # noqa: F821
        ("lapse_rate", lapse_rate),                                  # noqa: F821
        ("bu_rente_pp", bu_rente_pp),                                # noqa: F821
        ("prem_charged_inst_pp", prem_charged_inst_pp),              # noqa: F821
        ("prem_inst_pp", prem_inst_pp),                              # noqa: F821
    )


def result_states():
    """The frame of :func:`result_states_columns` over ``range(0, proj_len())``.

    The months are counted from the valuation month, ``t = 0`` whatever the elapsed
    duration, so the frame opens at 0 and not at the core's ``t_start()``, the first
    projected month on the clock from issue.

    Override reason: the frame is indexed t = 0 ... proj_len() - 1,
    products/berufsunfaehigkeit/technical-notes.md:60
    """
    ts = list(range(0, proj_len()))
    return pd.DataFrame(                                             # noqa: F821
        {label: [cell(t) for t in ts] for label, cell in result_states_columns()},
        index=pd.Index(ts, name="t"),                                # noqa: F821
    )


# ---------------------------------------------------------------------------
# References

data = ("Interface", ("..", "Data"), "auto")

tables = ("Interface", ("..", "CoreTables"), "auto")

point_id = 1


pd = ("Module", "pandas")

np = ("Module", "numpy")
