# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The by-policy projection of the :mod:`~.Pflege_DE_S` model.

The Space is parameterized by ``point_id``, so ``Projection[1]`` is an ItemSpace
projecting model point 1::

    >>> Projection[1].result_cf()          # the worked example's anchor cell
    >>> Projection.point_id = 5            # or switch the default

``t`` counts **policy months**, 0-based: ``t = 0`` is the month of issue and
``age(t) = issue_age + t // 12``, so the attained age steps at the policy anniversary.
The frame **starts** at ``t_start() = duration_m_init()`` — ``0`` for new business,
the elapsed duration for an in-force model point — and runs to ``proj_len() - 1``, where
``proj_len() = 12 * (omega_age() - issue_age())`` is the **number of projected months**,
the exclusive end of ``range(t_start(), proj_len())``, and depends on the entry
age and the terminal age alone. There is no maturity, no survival benefit and no tail state:
the contract runs for life, and the closure is carried by the decrements.

.. rubric:: Input data

Inputs are **external files**: plain CSVs living in the model folder's parent directory,
``products/pflegerentenversicherung/``, read at run time rather than stored inside the
model. The model folder therefore holds nothing but formulas — no ``_data/``, no IOSpec,
no embedded values — so a diff of the model shows logic changes only, and an input can be
edited or swapped without rewriting the model. This follows ``annuallife.TradLife_A``;
contrast ``basiclife.BasicTerm_S``, which keeps its inputs *inside* the model through
modelx's IOSpec machinery.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``Pflege_DE_S`` folder without its parent's CSVs produces a model that reads and then
fails on first evaluation.

Each table has a filename Reference and a reader Cells, both on
:mod:`~.Pflege_DE_S.Data`, reached here through the ``data`` Reference:

=========================  ===================================  =========================
Reference                  Cells                                File
=========================  ===================================  =========================
model_point_file           data.model_point_table()             model_point_table.csv
benefit_scale_file         data.benefit_scale_table()           benefit_scale_table.csv
incidence_file             data.incidence_table()               incidence_table.csv
care_file                  data.care_table()                    care_table.csv
lapse_file                 data.lapse_table()                   lapse_table.csv
surrender_file             data.surrender_table()               surrender_table.csv
prem_freq_file             data.prem_freq_table()               prem_freq_table.csv
param_file                 data.param()                         param_tariff_type.csv
=========================  ===================================  =========================

.. rubric:: Naming

Cells names follow lifelib's ``basiclife.BasicTerm_S`` wherever that model has an
analogue — ``pols_*`` for policy counts, plural nouns for cash flows, ``*_rate`` for
annual rates and ``*_rate_mth`` for monthly ones, ``*_pp`` for per-policy amounts,
``claims(t, kind)`` with an uppercase ``kind`` string, ``pols_if_at(t, timing)`` for the
end-of-period read. The technical notes use compact actuarial symbols instead. The
mapping is:

==========================  ==============================  ==========================
Notes symbol                Cells                           Meaning
==========================  ==============================  ==========================
(none)                      model_point()                   The selected model point row
n = 12(omega - entry)       proj_len()                      Number of projected months
d0                          t_start()                       Month the frame opens at
t                           duration_mth(t)                 Months since issue
y(t) = t // 12 + 1          policy_year(t)                  Versicherungsjahr
x(t)                        age(t)                          Attained age in month t
R                           rente_mth()                     Vereinbarte Pflegerente, PG5
pi_g                        benefit_pct(g)                  Leistungsstaffel percentage
(none)                      waiver_flag(g)                  Is the premium waived at g?
P                           premium_mth_pp()                Level monthly gross Beitrag
(none)                      prem_net_level_pp()             Net level premium, A / U
m                           prem_cycle()                    1, 3, 6, 12; prem_form single
omega                       omega_age()                     End age of the active table
(table)                     mort_table_grade(g)             Table of the state, 0 active
(table)                     mort_rate_at_age(x)             Active table rate at age x
(table)                     mort_rate_base(t)               Its value at age(t)
q_A(x)                      mort_rate(t)                    Active annual death rate
(none)                      mort_rate_mth(t)                The same rate, monthly
mu_A(t)                     mort_force(t)                   Active force of mortality
q_g(x)                      mort_rate_care(t, g)            Grade g's table rate at x
mu_g(t)                     mort_force_care(t, g)           -ln(1 - q_g), m_g x mu_A(t)
i(x)                        inc_rate(t)                     Annual incidence into care
iota(t)                     inc_force(t)                    Force of incidence, 0 in the
                                                            Wartezeit
s_g                         inc_share(g)                    Grade first entered, entry mix
(table)                     det_rate(g)                     Annual deterioration rate
delta_g(x)                  det_force(x, g)                 Force of deterioration
(table, damped)             rec_rate(x, g)                  Annual recovery rate
rho_g(x)                    rec_force(x, g)                 Force of recovery
(table)                     lapse_rate(t)                   Annual lapse, active state
(gate)                      lapse_factor(t)                 0 after the premium term
w(t)                        lapse_rate_mth(t)               Monthly lapse probability
(allocation)                p_act_age(x, waiting)           Active-state month transitions
                                                            (stay, death, care), keyed by
                                                            age and the Wartezeit gate
(allocation)                p_pg_age(x, g)                  Grade-g month transitions
                                                            (stay, death, worse, better),
                                                            keyed by age
l_A(t)                      pols_act(t)                     Active at the start of month t
W_{g,z}(t)                  pols_karenz(t, g, z)            In the Karenz ledger
l_g(t)                      pols_pg(t, g)                   In a paying Pflegegrad
E_g(t)                      esc_pg(t, g)                    Escalation-weighted l_g
(none)                      pols_ledger(t)                  The four ledgers as one
                                                            state, with the previous
                                                            month's entries and
                                                            graduations
(none)                      pols_care(t)                    Everyone in care
l(t)                        pols_if(t)                      In force at the start of t
l(t+1)                      pols_if_at(t, timing)           BEF_DECR / AFT_DECR
(none)                      pols_in_term(t)                 In force inside the term
(none)                      pols_waived(t)                  Beitragsbefreiung population
(none)                      pols_prem(t)                    Units actually paying
(none)                      pols_entry(t, g)                Entrants into grade g
(none)                      pols_grad(t, g)                 Karenz graduations into g
(none)                      pols_reactiv(t)                 Reaktivierung to the active
                                                            state
pols_death(t)               pols_death(t)                   Deaths from every state
pols_lapse(t)               pols_lapse(t)                   Surrenders, active state only
(none)                      pols_dead_cum(t)                Cumulative deaths
(none)                      pols_lapse_cum(t)               Cumulative surrenders
(none)                      prem_due(t)                     Is an instalment due?
(none)                      prem_charged_inst_pp(t)         The instalment charged
(none)                      prem_cum_max_pp(t)              Premium payable to date
(none)                      prem_units_at(t)                The same, in units of P
(none)                      prem_inst_pp(t)                 prem_charged_inst_pp(t), per unit
premiums(t)                 premiums(t)                     Beitrag income
(none)                      rkw_pp(t)                       Rueckkaufswert per policy
(none)                      brg_pp(t)                       Beitragsrueckgewaehr per policy
claims_annuity, _lapse,     claims(t, kind)                 Benefit outgo by kind
_death
alpha x Beitragssumme       zillmer_amount(purpose)         Acquisition charge at conclusion
(none)                      beitragssumme()                 The Zillmerung base
t / 12                      inflation_years(t)              Years of expense inflation
(1 + f)^(t/12)              inflation_factor(t)             Expense inflation factor
expenses(t)                 expenses(t)                     Acquisition + administration
c x annuity payments        claim_expenses(t)               Per-annuity-payment cost
net_cf(t)                   net_cf(t)                       Net cash flow, income positive
-net_cf(t)                  liability_cf(t)                 The same stream, outgo positive
i                           int_rate("prem")                Technical rate, pricing only
v**t                        disc_factor_mth(t, purpose)     (1 + i)^(-t/12)
(first order)               tar_mort_rate_blend(x, g)       Blended table q of a state
(first order)               mort_rate_tariff(t, purpose)    Blended, margined active q
(first order)               tar_mort_rate_care(x, g)        Blended, margined in-care q
(first order)               tar_inc_rate(x)                 Blended, margined incidence
(first order)               tar_det_rate(g)                 Margined deterioration
(first order)               tar_rec_rate(x, g)              Margined recovery
(first order)               tar_p_act(t), tar_p_pg(x, g)    Tariff month transitions
(first order)               tar_pols_act(t)                 Tariff active ledger
(first order)               tar_pols_karenz(t, g, z)        Tariff Karenz ledger
(first order)               tar_pols_grad(t, g)             Tariff Karenz graduations
(first order)               tar_pols_pg(t, g)               Tariff paying ledger
(first order)               tar_esc_pg(t, g)                Tariff escalation ledger
(first order)               tar_ledger(t)                   Tariff ledgers as one state
(first order)               tar_pols_if(t)                  Tariff in force
(first order)               tar_pols_prem(t)                Tariff premium-paying units
(first order)               tar_pols_death(t)               Tariff deaths
A                           tariff_benefit_pv(purpose)      EPV of the Pflegerente
U                           tariff_annuity(purpose)         EPV of premium, in units of P
G                           epv_admin()                     EPV of per-policy admin
C                           epv_claim_expense()             EPV of claims cost
==========================  ==============================  ==========================

Four names needed care.

``pols_if(t)`` is the count at the **start** of month ``t`` and is the weight on that same
``result_cf()`` row's cash flows, which is the library-wide convention; the end-of-period
count is :func:`pols_if_at` with ``"AFT_DECR"`` and never :func:`pols_if` at ``t + 1`` written
into a cash-flow row. Breaking that is silent: the exposure column becomes the correct
series shifted one period while every cash flow beside it stays right.

``pols_pg(t, g)`` and ``esc_pg(t, g)`` are the **same population** counted two ways. The
first is a head count; the second weights each life by its own escalation factor since its
annuity began. With ``annuity_esc_rate = 0`` they are identical at every ``t`` and ``g``,
which :func:`check_esc_ledger` asserts. The annuity is weighted on ``esc_pg`` and never on
``pols_pg``, because using the head count would silently drop the escalation on the model
points that carry one.

``pols_waived(t)`` is the *Beitragsbefreiung* population, and it is **not** everyone in
care. A life in the *Karenz* ledger pays, because no annuity is yet payable and the waiver
runs with the annuity; a life at *Pflegegrad* 1 pays on the ``delib_std`` grid, where
``benefit_pct(1) = 0``, and is waived on the ``bahr`` grid, where it is 10 %. That is why
the split is driven by :func:`waiver_flag` rather than by membership of the care ledger,
and why ``pols_prem(t)`` is **not monotone**: a *Herabstufung* out of the insured grades
revives the premium.

``mort_rate(t)`` is the **active-life** rate. In-care mortality has a table of its own
for each grade, all six in the model-wide table factory: :func:`mort_table_grade` maps the
state to its table, and :func:`mort_rate_care` is the grade's table rate
``1 - exp(-m_g b c^x)``, the active table's force ``b c^x`` times the grade's multiple
``m_g`` (1.5 at grade 1 to 9.0 at grade 5). The multiple is on the force and not on the
rate, which matters at the oldest ages where the rate saturates.

.. rubric:: The monthly step: constant forces, proportional allocation

Every shipped rate is **annual** and every transition inside a month is computed from
**forces held constant over the month**, the competing transitions sharing one survival
probability in proportion to their forces. Writing ``q`` for an annual rate, the force is
``mu = -ln(1 - q)``; with forces ``mu_1 ... mu_k`` out of a state,

    p_stay = exp(-(mu_1 + ... + mu_k) / 12)      p_j = (mu_j / sum mu) (1 - p_stay)

so ``p_stay + sum p_j = 1`` exactly, by construction, which is what the components of
:func:`p_act_age` and :func:`p_pg_age` hold and what makes :func:`check_states` an
identity rather than an approximation. Adding monthly rates instead, or applying ``q/12``,
gives different answers wherever the forces are large — which on this product is exactly
where the money is.

The limiting-age convention needs one number. Every table closes with a rate of 1.0 at
``omega_age() - 1``, age 109, whose force is infinite; it is capped at
``-ln(1e-12) = 27.63`` so the proportional allocation stays finite, and the incidence,
deterioration and recovery forces are set to zero there so that every exit at the limiting
age is death. What survives to ``omega_age`` is then ``1e-12`` of the age-109 cohort, which
on the anchor cell is of the order of ``1e-22`` of the original policy.

.. rubric:: The pricing engine, and why it is a separate ledger

The library publishes **undiscounted** cash flows. The *Beitrag*, however, is a *priced*
quantity, so the model carries a second, self-contained actuarial-value engine — the
``tar_*`` cells and :func:`mort_rate_tariff` — whose only output is
:func:`premium_mth_pp`. **That engine discounts; the projection does not.**

Where ``premium_mth`` is positive on the model point, that is the premium and the engine
is not consulted. Where it is ``0.0``, ``P`` is struck by equivalence on the
**first-order** (*erster Ordnung*) bases: every rate multiplied by its prudence margin,
the sexes blended at ``unisex_mix_male`` because sex may not enter a German premium, and
**no lapse at all**. The first-order basis carrying no lapse is both German practice and
what keeps the model acyclic — a pricing quantity must not depend on a behavioural
assumption that depends on the path that depends on the premium.

Everything on the benefit side that scales with ``P`` — the *Beitragsrückgewähr* and the
*Zillmerung* allowance — is linear in ``P``, so the equivalence

    P U = A + P D1 + P a1 + beta P U + G + C

solves in closed form, ``P = (A + G + C) / (U (1 - beta) - D1 - a1)``, and
:func:`premium_mth_pp` multiplies that by the *Risikozuschlag*, which loads the **gross**
premium and never the benefit. :func:`check_prem_equiv` then re-assembles both legs month
by month from the tariff ledgers rather than from the closed form, so substituting a
best-estimate rate into one leg, or dropping the *Zillmerung* term, makes it fail.

.. rubric:: Modules that are off in the base run

Five constructions are implemented and switched off through the model point, so the base
run reproduces the worked example while the machinery stays visible and testable:
the *Wartezeit* (``wartezeit_m = 0``), the *Karenzzeit* (``karenz_m = 0``, in
which case the ledger is empty and a life graduates in the month it enters), the
*Leistungsdynamik* (``annuity_esc_rate = 0``, in which case ``esc_pg == pols_pg``), the
*Beitragsrückgewähr* (``beitragsrueckgewaehr = False``, in which case ``claims_death`` is
structurally zero) and the *Stornoabzug* (``stornoabzug_rate = 0``). Model points 7, 8, 9 and
10 switch them on one at a time.

Three further constructions are described in the technical notes and **not** implemented,
each for a stated reason: no *Überschussbeteiligung* in any application form beyond the rebate
of :func:`prem_inst_pp` and the risk bonus of :func:`risk_bonus_factor`, the surplus
chassis belonging to ``products/kapitallebensversicherung/`` (phase B gives the core's three
streams bases on the *Deckungskapital*, :func:`surplus_int_base_pp`, at the rates 0); no *Beitragsdynamik*, whose
acceptance rate is a behavioural assumption with nothing behind it (phase B gives a change of
the *Pflegerente* and of the premium from an event month the form of :func:`rente_mth_changes`,
which the agreed *Nachversicherung* of :func:`nv_acts` uses, shipped on model point 21); and no § 163 VVG re-rating,
which is a management action conditional on emerging experience rather than a projected
assumption.  The *Beitragsfreistellung*, upstream not implemented, so that every voluntary exit
was a surrender, is computed in phase B: a contract ``paid_up`` or ``dormant``, or paid-up by the
agreed ``pup_m``, pays no premium, and its active lives carry the paid-up *Pflegerente* their
reserve buys (:func:`pup_rente_mth`) into the care they fall into; a lapse is still a surrender.
The *Stundung* of the premium is repaid from the core's deferral stock: the instalments a
deferral holds back are repaid in :func:`prem_deferred_cf`, as income of :func:`net_cf`, the
benefit, the reserve and the premium base unchanged (technical-notes.md, "The deferred premium").

.. rubric:: Sign convention

:func:`net_cf` is **income positive** — *Beitrag* in, annuity, surrender value, death
benefit and expenses out — which is the notes' own orientation and the library-wide sign.
:func:`liability_cf` publishes the same stream outgo-positive,
``liability_cf(t) = -net_cf(t)`` exactly, so a best-estimate liability is
``sum v(t) liability_cf(t)`` over whatever discount curve the valuation layer supplies.
Both are columns of :func:`result_cf`, so the identity is verifiable in the frame rather
than only in prose.

The shape to expect on the anchor cell is a large new-business strain at ``t = 0`` — the
25 ‰ *Zillmerung* allowance is charged in full there — then thirty-odd years of positive
monthly margins as the level *Beitrag* runs far above the risk premium, then a long
negative tail from the seventies onward as the incidence curve overtakes it. That crossing
is the *Deckungskapital*'s peak, and it is the whole economic content of an ageing reserve
carried on a life-assurance chassis.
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

def claim_status_origin():
    """The state at the projection start as the model point states it, before the reading.

    The model point's ``claim_status``, as text: ``none``, a *Pflegegrad* ``pg1`` up to the
    top grade, a *Pflegestufe* of a contract from before 2017, ``ps1`` to ``ps3``, or
    ``claim_pending``.  :func:`claim_status` maps a *Pflegestufe* to its grade; this cell
    keeps where the state came from, for a rule that treats the contracts of the old law
    otherwise (a *Besitzstand*, a re-assessment).  A rule reads it, never the column.
    """
    return str(model_point()["claim_status"])                        # noqa: F821


def claim_status():
    """The state at the projection start: ``none``, ``claim_pending``, or ``pg1`` up to the top
    grade of ``care_table.csv``, ``pg<n>`` with ``n = data.pflegegrad_count()``.

    A *Pflegestufe* of an old contract, :func:`claim_status_origin` ``ps1`` to ``ps3``, is
    read as the grade one step up, ``ps1`` as ``pg2``, ``ps2`` as ``pg3``, ``ps3`` as ``pg4``
    (the simple step of the transition of 2017).  A ``none`` point, an active life, seeds
    :func:`pols_act`, and so does a ``claim_pending`` point, a claim reported and not
    decided, which counts as active and pays its *Beitrag*; a point in claim seeds
    :func:`pols_pg` at its grade with the *Karenzzeit* already served, because a life in
    payment at the valuation date has served whatever deferral its contract carried; a
    claim whose *Karenzzeit* still runs, :func:`seed_karenz_m_left` above 0, seeds the
    *Karenz* ledger instead.  Model point 12 is the in-claim case.  Any other status, and a
    grade above the top grade of the table, raises ``ValueError``.

    Override reason: the product computes ``none``, ``claim_pending`` and the grades of its
    care table, the *Pflegestufen* mapped to them, and refuses every other state of its
    class, products/pflegerentenversicherung/technical-notes.md:102
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    v = claim_status_origin()
    if v.startswith("ps") and v[2:].isdigit():
        v = "pg%d" % (int(v[2:]) + 1)
    if v not in ("none", "claim_pending") + tuple("pg%d" % g for g in range(1, n + 1)):
        raise ValueError("invalid claim_status %r" % v)
    return v


def rente_mth():
    """R: the *vereinbarte Pflegerente* at *Pflegegrad* 5, in euro per month.

    The scaling constant of the whole benefit schedule: every grade pays
    ``benefit_pct(g) x rente_mth()``.  The market sells 1 000 € to 1 500 € a month, sized
    against the residual a *Pflegeheim* resident funds from savings after the statutory
    contribution and an average pension; the shipped 1 000 € is the round number at the
    lower end of that band and is a **[std]** choice, not an observation.
    """
    return float(model_point()["rente_mth"])


def nv_acts():
    """Whether a guaranteed insurability increase (*Nachversicherung*) is agreed on this point:
    ``nv_m()`` above 0, ``nv_sum()`` above 0.0, a regular premium, ``prem_form()`` not
    ``single``, and a *Pflegerente* above 0.0.

    The rule's trigger.  It does not test whether the event month lies before the valuation
    date: a past event is taken out of effect by the core's ``event_value``, which both
    changes read.  On the neutral values, ``nv_m`` 0 or ``nv_sum`` 0.0, and on an
    *Einmalbeitrag*, it is false and no change is returned.
    """
    return (nv_m() > 0 and nv_sum() > 0.0                            # noqa: F821
            and prem_form() != "single" and rente_mth() > 0.0)       # noqa: F821


def nv_eff_m():
    """The policy month from which an agreed *Nachversicherung* acts: :func:`nv_m`, or, where
    the event falls in a premium pause with a benefit effect and lies not after its end, the
    policy month whose frame month is :func:`pause_benefit_end_t` ``+ 1``, the first month
    after the end of the pause.

    The pause's cut of the *Pflegerente* at its end (:func:`pause_rente_factor`) then takes
    the value before the increase, and the increase of the *Pflegerente* and of the premium
    starts after it.  A past event stays where it is, and :func:`event_value` takes it out of
    effect.  Read only where :func:`nv_acts` holds.
    """
    m = nv_m()                                                       # noqa: F821
    end = pause_benefit_end_t()                                      # noqa: F821
    if end != -1 and event_acts(m) and event_t(m) <= end:            # noqa: F821
        # The policy month whose frame month is end + 1: event_t(m) = m - 1 - clock_offset_mth().
        return end + 2 + clock_offset_mth()                          # noqa: F821
    return m


def rente_mth_changes():
    """The agreed changes of the *Pflegerente* at *Pflegegrad* 5: pairs ``(m, value)`` of the
    core's form of the agreed events, the event month from which the agreed monthly
    *Pflegerente* of an active life is ``value``; ``()``, none, where no increase is agreed.

    The hook of :func:`rente_mth_at`.  A change acts on the lives that are active in its month
    alone (:func:`rente_ledger`): a life in care keeps the *Pflegerente* it entered care with,
    and a life that enters care later takes the *Pflegerente* of the active lives with it.  An
    agreed *Nachversicherung* (:func:`nv_acts`) returns ``((nv_eff_m(), rente_mth() +
    nv_sum() / 12),)``: the annual increase of :func:`nv_sum` in the *Pflegerente* of a month,
    from :func:`nv_eff_m`.  Other rules (a *Beitragsdynamik* at the anniversaries) return
    their pairs here too, beside the pairs of the premium in the core's hook
    ``prem_gross_level_pp_changes()``.
    """
    if nv_acts():                                                    # noqa: F821
        return ((nv_eff_m(), rente_mth() + nv_sum() / 12.0),)        # noqa: F821
    return ()


def rente_mth_at(t):
    """The agreed *Pflegerente* at *Pflegegrad* 5 of an active life in month t, in euro per
    month: :func:`rente_mth` changed by :func:`rente_mth_changes`, the core's ``event_value``;
    :func:`rente_mth` where no change is in effect."""
    return float(event_value(rente_mth(), rente_mth_changes(), t))  # noqa: F821


def prem_end_age():
    """The attained age at which the *Beitrag* ceases; ``110`` means lifelong.

    Three forms are sold: lifelong payment until death or claim, payment to a fixed age —
    typically 65 or 85 — and a single *Einmalbeitrag*.  A shortened
    *Beitragszahlungsdauer* raises the level premium and the reserve and best matches the
    buyer's earning life; model point 4 carries it.  Once the term has ended the contract
    is paid up: no premium, no lapse, and the cover runs on.
    """
    return int(model_point()["prem_end_age"])


def premium_mth():
    """The contractual monthly *Beitrag* from the model point; ``0.0`` is a sentinel.

    ``0.0`` does not mean a free contract.  It means **derive the premium by
    equivalence**, and :func:`premium_mth_pp` then runs the first-order pricing engine.
    A positive value is taken as the contractual premium and the engine is not consulted —
    which is how an in-force model point carries the premium it was actually sold at.
    """
    return float(model_point()["premium_mth"])


def wartezeit_m():
    """The *Wartezeit* from the conclusion of the contract, in months; ``0`` in the base run.

    Care beginning inside it is not covered, so :func:`inc_force` is zero while the months
    since the contract date, the core's ``contract_duration_mth(t)``, are below it; on the
    neutral contract date, the technical start, that is ``t < wartezeit_m()``.  The
    underwritten mainstream product usually has none — the *Gesundheitsprüfung* does the
    screening the *Wartezeit* does in the subsidised *Pflege-Bahr* product, where the
    statutory maximum is five years.  The pairing is near
    deterministic: no underwriting implies a long *Wartezeit*, underwriting implies none.
    Model point 7 carries 36 months.
    """
    return int(model_point()["wartezeit_m"])


def beitragsrueckgewaehr():
    """Whether the *Beitragsrückgewähr* death benefit is on; ``False`` in the base run.

    Switched on, the contract returns the premiums payable to date on death at any time,
    which converts a pure biometric risk cover into a savings-bearing one: the reserve
    needed to fund it is close to the accumulated premium itself, and the option roughly
    doubles the premium for the same annuity.  The base run leaves it off because the
    savings roll-forward is demonstrated far better by
    ``products/kapitallebensversicherung/``; model point 9 turns it on to show how large
    the effect is.

    The implemented form is the **gross** one — no offset for annuity already paid.  The
    market's more common form nets the annuity off, but that netting is floored at zero
    **per life**, and these ledgers are aggregates, so netting at the aggregate level would
    let a life that received a large annuity subsidise one that received none.  The
    consequence — the option overstates the death benefit relative to the market-standard
    form — is stated rather than hidden.
    """
    return bool(model_point()["beitragsrueckgewaehr"])


def stornoabzug_rate():
    """The deduction from the *Rückkaufswert*, as a fraction; ``0.0`` in the base run.

    Admissible only if agreed, appropriate and **quantified in the contract**, and a
    deduction for unamortised acquisition costs is expressly ineffective.  No
    *Stornoabzug* for any German *Pflegerenten* tariff was established, so the base run
    ships zero — a non-zero deduction requires a contractual quantification this corpus
    cannot supply — and model point 10 carries 5 % as a **[std]** illustration.

    **Named ``stornoabzug_rate`` and not ``stornoabzug``.**  It is a fraction, and the
    library gives every rate the ``*_rate`` suffix; ``RV_DE_S``, ``FRV_DE_S`` and
    ``Riester_DE_S`` all spell this rate the same way.  Bare ``stornoabzug`` is
    ``FRV_DE_S``'s *euro amount* retained from surrenders and one of its ``result_cf()``
    columns — a different quantity, which is why the two do not share a name.
    """
    return float(model_point()["stornoabzug_rate"])


def horizon_age():
    """The attained age at which the projection ends: ``omega_age()``.

    So ``proj_len() = 12 (omega_age - issue_age)``, the **exclusive end** of the frame
    counted from ``t = 0``.  On the anchor cell — entry age 45, ``omega_age`` 110 — it is
    780, so the frame runs ``t = 0 … 779``, attained ages 45 to 109.  It does **not**
    depend on :func:`duration_m_init`: a point opening partway through shortens the
    frame at the front (``t_start``), never at the back.

    Override reason: the horizon is fixed by the entry age and the terminal age in months, with no
    policy term, products/pflegerentenversicherung/technical-notes.md:54
    """
    return omega_age()


def horizon_rest_mth():
    """The months of a policy year begun at which the frame ends: 0.

    Override reason: the horizon is an age, reached on a policy anniversary, not the policy
    term, so no months of a year begun follow it, docs/core.md
    """
    return 0


def benefit_pct_stated(g):
    """The share of the annuity agreed in the contract for *Pflegegrad* ``g``, -1 for none.

    ``float(model_point()["benefit_pct_pg<g>"])`` for ``g`` 1 to 5.  A value from 0 to 1 is
    the *vereinbarte* percentage of this contract; the neutral value -1.0 leaves the grade
    to the *Leistungsstaffel* of the tariff.  A value above 1.0 is rejected with a
    ``ValueError`` that names the column.
    """
    column = "benefit_pct_pg%d" % g
    value = float(model_point()[column])                             # noqa: F821
    if value > 1.0:
        raise ValueError("%s is %s: a share of the annuity is at most 1.0" % (column, value))
    return value


def benefit_pct(g):
    """pi_g: the *Leistungsstaffel* percentage at *Pflegegrad* ``g``.

    Read from *benefit_scale_table.csv* on this policy's ``benefit_scale_id``, the core's
    read of the model point's column of that name.  ``delib_std`` is 0 / 30 / 50 / 75 /
    100 %; ``bahr`` is the statutory 10 / 20 / 30 / 40 / 100 % minimum grid of § 127 SGB XI.
    The difference is not only a level: on ``bahr`` *Pflegegrad* 1 is insured, so a grade-1
    life is **waived** there and **pays** on ``delib_std``.  The annuity paid
    at grade ``g`` is ``benefit_pct(g) x rente_mth()``, irrespective of the care setting on
    the neutral ``home_care_pct`` 1.0: the same amount is payable at home and in a
    *Pflegeheim*, which is what makes the product a *Summenversicherung* and removes any need
    to prove where care is given. Where ``home_care_pct`` is below 1.0 the percentage of the
    grade carries the home-care mix of :func:`care_place_factor`.

    The middle steps carry the cost.  Time spent at each grade is very unequal — a person
    entering at grade 2 and deteriorating spends most of the spell at grades 2 and 3 and
    only the final months at grade 5 — so the time-weighted average percentage over a spell
    is far below 100 %, and two tariffs with the same top step and different middle steps
    differ by more than the headline suggests.

    The generation of the point selects the rows: the generations 1994, 2004, 2007, 2009,
    2012, 2013 and 2015 read their own ``delib_std`` rows, 0 / 40 / 70 / 100 / 100 %, and
    every other generation the rows of every generation.  The read is
    ``table_generation(...)`` of the table, so no formula here branches on the generation.

    **The percentage agreed in the contract goes first.**  Where the column
    ``benefit_pct_pg<g>`` of the model point is 0 or more, :func:`benefit_pct_stated` is the
    percentage of the grade and the table is not read; the grades agreed with -1.0 read the
    table as before, grade by grade.
    """
    stated = benefit_pct_stated(g)
    if stated >= 0.0:
        pct = stated
    else:
        table = data.benefit_scale_table_dict_of(                    # noqa: F821
            table_generation(data.benefit_scale_table_generations())) # noqa: F821
        pct = float(table["benefit_pct"][
            (benefit_scale_id(), g)])
    factor = care_place_factor()                                     # noqa: F821
    if factor == 1.0:
        return pct
    return pct * factor


def home_care_pct():
    """The share of the annuity paid for care at home: ``float(model_point()["home_care_pct"])``.

    The neutral value 1.0 leaves every grade at its percentage, :func:`benefit_pct`; a value
    below 1.0 turns the annuity down to the home-care mix of :func:`care_place_factor`. A value
    below 0.0 or above 1.0 is rejected with a ``ValueError`` that names the column.
    """
    column = "home_care_pct"
    value = float(model_point()[column])                             # noqa: F821
    if value < 0.0 or value > 1.0:
        raise ValueError("%s is %s: a share of the annuity is 0.0 to 1.0" % (column, value))
    return value


def care_place_factor():
    """The factor on the percentage of every grade for the place of care: 1.0 where the whole
    annuity is paid for care wherever it is given, else the mix of the two settings.

    Where :func:`home_care_pct` is 1.0 the factor is 1.0 and the share of home care
    ``home_care_share`` of *param_tariff_type.csv* is not read. Otherwise, with
    ``s = home_care_share`` (0.70 **[Setzung]**: 70 % of the care cases are given at home),
    the factor is ``s x home_care_pct() + (1 - s)``: the home share pays ``home_care_pct()``, the
    rest of the cases pay in full. It is applied to every grade in the best estimate and in the
    first order alike, so the benefit, the premium, the equivalence and the reserve all read it
    through :func:`benefit_pct`.
    """
    if home_care_pct() == 1.0:
        return 1.0
    s = float(param("home_care_share"))                              # noqa: F821
    return s * home_care_pct() + (1.0 - s)


def waiver_from_grade():
    """The *Pflegegrad* from which the *Beitrag* is waived, from the model point: 0 to 5.

    ``int(model_point()["waiver_from_grade"])``.  The neutral value ``0`` leaves the waiver
    on the annuity: :func:`waiver_flag` then holds in every grade that pays.  A value above 0
    is an agreed grade of its own, separate from the *Leistungsstaffel*, so a contract may
    pay its annuity from grade 2 and waive the premium only from grade 3.  A value below 0
    or above 5 is rejected with a ``ValueError`` that names the column.
    """
    column = "waiver_from_grade"
    value = int(model_point()[column])                               # noqa: F821
    if value < 0 or value > 5:
        raise ValueError("%s is %s: the waiver grade is 0 to 5" % (column, value))
    return value


def waiver_flag(g):
    """True when the *Beitrag* is waived at *Pflegegrad* ``g``.

    On the neutral ``waiver_from_grade() == 0`` the waiver runs with the annuity: it holds
    where ``benefit_pct(g) > 0``, the premium waived from the first month in which any
    annuity is payable and revived on exit from the paying grades.  That is the
    market-standard design, and it is what lets :func:`check_waiver` reconcile the premium
    stream and the benefit stream against a single ledger.  Where ``waiver_from_grade()`` is
    above 0 the waiver holds from that grade up, ``g >= waiver_from_grade()``, whether or not
    the grade pays.

    The grade-1 case is the whole point of publishing this as its own cells.  On
    ``delib_std`` ``benefit_pct(1)`` is zero, so a grade-1 life is in care, is counted in
    :func:`pols_if`, generates no annuity and **keeps paying**; on ``bahr`` the same life
    is waived.  Wiring the waiver to membership of the care ledger instead gets both wrong.
    """
    start = waiver_from_grade()                                      # noqa: F821
    if start > 0:
        return g >= start
    return benefit_pct(g) > 0.0


def mort_table_grade(g):
    """The death table of a state, a table of the table factory: 0 active, 1 to 5 a grade.

    The care grade selects the table, it is no factor on one: the active state reads the
    table the row ``mort_table`` of *param_tariff_type.csv* names, ``pflege_aktive_proxy``,
    through the core's ``mort_table_name()``, and grade ``g`` the table of the row
    ``mort_pg<g>_table``, ``pflege_pg<g>_proxy``, whose force is a multiple of the active
    table's at every age; the generations 1994, 2004 and 2007 read ``pflege_pg<g>_1992_proxy``
    through the keyed access of :func:`mort_table_access_grade`, not this default.  Any other
    grade raises ``ValueError``.
    """
    if g == 0:
        return mort_table_name()
    if g == 1:
        return param("mort_pg1_table")                               # noqa: F821
    if g == 2:
        return param("mort_pg2_table")                               # noqa: F821
    if g == 3:
        return param("mort_pg3_table")                               # noqa: F821
    if g == 4:
        return param("mort_pg4_table")                               # noqa: F821
    if g == 5:
        return param("mort_pg5_table")                               # noqa: F821
    raise ValueError("grade %r is neither 0, the active state, nor a care grade 1 to 5" % (g,))


def mort_table_access_grade(g, sex_code):
    """The access of the death table of state ``g`` for the insured life of ``sex_code``:
    ``(table, age_shift, factor)``; 0 the active state, 1 to 5 a care grade.

    The active state reads the core's keyed access of the main role, ``mort_table_access``;
    grade ``g`` the keyed access of its role, ``table_access("mort_pg<g>_table", sex_code)``,
    the row of the product's ``param_table_keys.csv`` for the point's generation, the sex and
    the smoker status, and where no row holds the table :func:`mort_table_grade` names, at
    age shift 0 and factor 1, as on every shipped point (``docs/core.md``, "The keyed table
    access", rule 3).  Any other grade raises in :func:`mort_table_grade`.
    """
    if g == 0:
        return mort_table_access(sex_code)                           # noqa: F821
    access = ()
    if g == 1:
        access = table_access("mort_pg1_table", sex_code)            # noqa: F821
    if g == 2:
        access = table_access("mort_pg2_table", sex_code)            # noqa: F821
    if g == 3:
        access = table_access("mort_pg3_table", sex_code)            # noqa: F821
    if g == 4:
        access = table_access("mort_pg4_table", sex_code)            # noqa: F821
    if g == 5:
        access = table_access("mort_pg5_table", sex_code)            # noqa: F821
    if not access:
        return (mort_table_grade(g), 0, 1.0)
    return access


def mort_rate_grade(g, sex_code, x):
    """The table rate of state ``g`` for ``sex_code`` at attained age ``x``.

    The core's ``mort_rate_table_of`` at :func:`mort_table_access_grade`: the factory's rate
    of the state's table at ``x`` plus the access's age shift, times its factor, capped at 1,
    a rate of 1 passing through; at age shift 0 and factor 1, on every shipped point, the
    table's rate itself.
    """
    table, age_shift, factor = mort_table_access_grade(g, sex_code)
    return mort_rate_table_of(table, sex_code, x, age_shift, factor)  # noqa: F821


def mort_rate_mth(t):
    """The monthly active-life death rate, ``1 - (1 - mort_rate(t))**(1/12)``.

    Published because it is the quantity a reader checks the monthly step against, and
    because the error it guards is dividing an annual rate by twelve: ``mort_rate(t)/12``
    is strictly **below** this rate wherever the annual rate is positive, so dividing by
    twelve understates the monthly decrement.  Twelve of these rates *compounded* return
    the annual rate exactly, while twelve of them *added* overshoot it — the direction is
    the opposite of the intuition, which is why the pair is published.  The projection
    itself does not use it — it works in forces, through :func:`mort_force` — but the two
    agree by construction, ``1 - exp(-mort_force(t)/12)`` being this same number.

    Override reason: a published diagnostic of the force-based monthly step, the plain
    geometric twelfth at every age, the limiting one included, as the house convention asserts,
    products/pflegerentenversicherung/technical-notes.md:1001
    """
    return 1.0 - (1.0 - mort_rate(t)) ** (1.0 / 12.0)


def mort_force(t):
    """mu_A(t): the force of active-life mortality, ``-ln(1 - mort_rate(t))``.

    Held constant over the month.  At the limiting age the table's rate is 1.0 and the force
    is infinite; it is capped at ``-ln(1e-12) = 27.63`` so the proportional allocation of
    the month's exits stays finite.  What survives the year of age 109 is then ``1e-12`` of
    the cohort that entered it — of the order of ``1e-22`` of the original policy on the
    anchor cell — so the closure identity is exact to far beyond the tolerance.
    """
    return -math.log(1.0 - min(mort_rate(t), 1.0 - param("rate_cap_eps")))       # noqa: F821


def mort_rate_care(t, g):
    """q_g(x): the annual death rate of a life in *Pflegegrad* ``g``, its table's rate.

    :func:`mort_rate_grade`, the rate of the grade's table at its keyed access, on the model
    point's own sex at ``age(t)``: ``1 - exp(-m_g b c^x)`` on the table of the tariff type, the force of the active table times the grade's
    multiple ``m_g``, so it reaches 1 at the tables' closing age 109.  Published so the
    single most load-bearing biometric statement in this product is visible as a number:
    the mortality of a *Pflegebedürftiger* is a large multiple of an active life's at the
    same age, rising sharply with the grade.

    Two consequences.  **The annuity in payment is short** — three to five years, not the
    fifteen to twenty of a healthy-life pension at the same age — so pricing it on an
    annuity table built to be prudent about people living *longer* would be prudent in
    exactly the wrong direction and would materially overprice the benefit.  And **grade
    and mortality are correlated**, so the highest-paying state is the shortest-lived: a
    model applying an average benefit percentage to a survival curve computed at an average
    mortality gets the wrong answer in a way no total will reveal.
    """
    return mort_rate_grade(g, sex(), age(t))


def mort_force_care(t, g):
    """mu_g(t): the force of mortality in grade ``g``, ``-ln(1 - mort_rate_care(t, g))``.

    Capped as :func:`mort_force` is, at ``-ln(1e-12) = 27.63`` where the rate is 1.  Below
    the closing age it is ``m_g b c^x``, the grade's multiple times the **force** of active
    mortality at the same age: 1.5 at grade 1 rising to 9.0 at grade 5, carrying the
    research file's order of magnitude — two to three times an active life at grade 2, five
    to ten times at grade 5.  On *rates* the ratio compresses towards 1 as the rate
    saturates at the oldest ages, which is an artefact of the rate scale and not a change in
    the basis.
    """
    return -math.log(1.0 - min(mort_rate_care(t, g),                 # noqa: F821
                               1.0 - param("rate_cap_eps")))         # noqa: F821


def inc_rate(t):
    """i(x): the annual rate at which an active life enters **any** *Pflegegrad*.

    Read from *incidence_table.csv* by sex and attained age, a **[std]** exponential proxy
    capped at ``inc_cap``.  It is the rate of *leaving the active state for care*; the
    grade actually entered is drawn from :func:`inc_share`, because entry is not uniformly
    at the lowest grade — a stroke or a fracture enters directly at grade 3 or 4.

    The *Wartezeit* is **not** applied here.  It gates the force, in :func:`inc_force`, so
    that this cells stays the tariff-comparable table rate at every age.

    The table rate times :func:`inc_table_factor`, the generation's factor on the table:
    1 in every generation without a row of its own, 0.80 in 1994, 2004 and 2007 (the bases
    of 1992), 0.90 in 2009, 2012, 2013 and 2015 (DAV 2008 P by *Pflegestufe*).  The factor
    applies to the table rate of every age and sex, and it is the best estimate's own.
    """
    table = data.incidence_table_dict_of(                            # noqa: F821
        table_generation(data.incidence_table_generations()))        # noqa: F821
    return inc_table_factor() * float(table["inc_rate"][
        (sex(), age(t))])


def trigger_def():
    """The definition of the care case of the model point: ``str(model_point()["trigger_def"])``.

    The neutral value ``sgb_pg``, the care grades of the social code, leaves the incidence
    unchanged; :func:`inc_trigger_factor` reads it.
    """
    return str(model_point()["trigger_def"])                         # noqa: F821


def dementia_trigger():
    """Whether dementia triggers the benefit by itself: ``int(model_point()["dementia_trigger"])``.

    The neutral value 0 leaves the incidence unchanged; :func:`inc_trigger_factor` reads it.
    """
    return int(model_point()["dementia_trigger"])                    # noqa: F821


def inc_trigger_factor():
    """The factor on the incidence table rate for the care case of the model point.

    ``sgb_pg`` and ``sgb_ps`` (the care grades and the care levels of the social code) give
    1.0 and read no item.  ``adl`` (the activities of daily living alone) reads
    ``inc_factor_adl`` of *param_tariff_type.csv*, 0.90; ``adl_or_sgb`` (both, the higher
    grade counting) reads ``inc_factor_adl_or_sgb``, 1.10.  Any other value is rejected with
    a ``ValueError`` that names the column.

    Where :func:`dementia_trigger` is 1, the factor so found is multiplied by
    ``inc_factor_dementia`` of *param_tariff_type.csv*, 1.10; where it is 0 that item is not
    read and the factor stays as it was.
    """
    value = trigger_def()
    if value in ("sgb_pg", "sgb_ps"):
        factor = 1.0
    elif value == "adl":
        factor = float(param("inc_factor_adl"))                      # noqa: F821
    elif value == "adl_or_sgb":
        factor = float(param("inc_factor_adl_or_sgb"))               # noqa: F821
    else:
        raise ValueError("trigger_def is %r: the care case is sgb_pg, sgb_ps, adl or adl_or_sgb"
                         % (value,))
    if dementia_trigger() == 1:
        factor = factor * float(param("inc_factor_dementia"))        # noqa: F821
    return factor


def inc_table_factor():
    """The factor on the incidence table rate of the point's tariff and generation, from
    *param_tariff_type.csv*, keyed in *param_keyed.csv* by generation, times the trigger factor
    of the point's care case, :func:`inc_trigger_factor`.

    1.0 in the tariff type and in every generation without a row of its own; the trigger
    factor is 1.0 on the neutral ``sgb_pg``.  Read by :func:`inc_rate` for the best estimate
    and by :func:`tar_inc_rate` for the first order, before the margin and the cap.
    """
    return param("inc_table_factor") * inc_trigger_factor()          # noqa: F821


def inc_force(t):
    """iota(t): the force of incidence into care, **zero inside the *Wartezeit***.

    ``-ln(1 - inc_rate(t))`` once ``contract_duration_mth(t) >= wartezeit_m()``, the
    months since the contract date, and exactly zero before that: care beginning inside the *Wartezeit* is not covered at all.  It is also zero at
    the limiting age, so every exit there is death and the allocation stays well defined.
    """
    if contract_duration_mth(t) < wartezeit_m():                     # noqa: F821
        return 0.0
    return inc_force_age(age(t))


def inc_force_age(x):
    """The force of incidence at attained age ``x`` outside the *Wartezeit*.

    ``-ln(1 - inc_rate)`` at the age, zero at the limiting age.  Keyed by age: the
    incidence rate depends on the month only through ``age(t)``; it is read at
    :func:`age_month`.  :func:`inc_force` applies the *Wartezeit* gate on top.
    """
    if x >= omega_age() - 1:
        return 0.0
    return -math.log(1.0 - min(inc_rate(age_month(x)),               # noqa: F821
                               1.0 - param("rate_cap_eps")))         # noqa: F821


def inc_share(g):
    """s_g: the share of entrants into care whose first *Pflegegrad* is ``g``.

    Read from *care_table.csv*; sums to 1.00 over the five grades.  It is deliberately
    **not** the stock distribution of *Pflegebedürftige*, which runs about
    9 / 44 / 27 / 14 / 6 %: entrants skew lower than the stock, because deterioration moves
    people up the grades over a spell.  Using the stock as the entry mix is a listed
    pitfall, and the model's own stock share at grades 4 and 5 over a whole projection
    exceeds the entry share, which is the arithmetic statement of the same thing.
    """
    table = data.care_table_dict_of(                                 # noqa: F821
        table_generation(data.care_table_generations()))             # noqa: F821
    return float(table["entry_share"][g])


def det_rate(g):
    """The annual rate of deterioration from *Pflegegrad* ``g`` to ``g + 1``.

    Read from *care_table.csv*; zero at grade 5, which has nowhere to go.  Deterioration
    dominating recovery is one of the four properties a replacement table must preserve,
    and it is what makes the benefit grow over a spell.
    """
    table = data.care_table_dict_of(                                 # noqa: F821
        table_generation(data.care_table_generations()))             # noqa: F821
    return float(table["det_rate"][g])


def det_force(x, g):
    """delta_g(x): the force of deterioration out of grade ``g`` at attained age ``x``.

    Zero at grade 5, and zero also at the limiting age, so every exit there is death.
    Keyed by age, not by month: it depends on ``x`` and ``g`` alone, so it is evaluated
    once per age and grade; the monthly transitions read it at ``age(t)``.
    """
    if x >= omega_age() - 1:
        return 0.0
    q = det_rate(g)
    if q <= 0.0:
        return 0.0
    return -math.log(1.0 - min(q, 1.0 - param("rate_cap_eps")))       # noqa: F821


def recov_age_ref():
    """The attained age above which recovery is damped, from *param_tariff_type.csv*.

    A shape parameter of the recovery basis; :func:`rec_rate` reads it.
    """
    return float(param("recov_age_ref"))                             # noqa: F821


def recov_age_decay():
    """The recovery damping per year of age above ``recov_age_ref``, from *param_tariff_type.csv*.

    A shape parameter of the recovery basis; :func:`rec_rate` reads it.
    """
    return param("recov_age_decay")                                  # noqa: F821


def rec_rate(x, g):
    """The annual recovery rate from grade ``g`` at age ``x``, damped above ``recov_age_ref``.

    ``rec_rate(g) x exp(-recov_age_decay x max(0, x - recov_age_ref))`` with
    ``recov_age_ref = 75`` and ``recov_age_decay = 0.10`` **[std]**.  The damping is what makes
    deterioration dominate recovery above 75 — property (b) of a replacement table — and it
    encodes the one thing about *Reaktivierung* that is not in doubt: it is real after
    acute events at younger ages and small at the ages where most claims arise.

    Recovery from grade 1 leads to the **active** state, and a life that recovers starts
    paying its *Beitrag* again.

    Keyed by age, not by month: it depends on ``x`` and ``g`` alone, so it is evaluated
    once per age and grade; :func:`rec_force` and :func:`tar_rec_rate` read it at the
    attained age.
    """
    table = data.care_table_dict_of(                                 # noqa: F821
        table_generation(data.care_table_generations()))             # noqa: F821
    base = float(table["rec_rate"][g])
    return base * math.exp(-recov_age_decay() * max(0.0, x - recov_age_ref()))  # noqa: F821


def rec_force(x, g):
    """rho_g(x): the force of recovery out of grade ``g`` at attained age ``x``.

    Zero at the limiting age.  Keyed by age, like :func:`rec_rate`; the monthly
    transitions read it at ``age(t)``.
    """
    if x >= omega_age() - 1:
        return 0.0
    q = rec_rate(x, g)
    if q <= 0.0:
        return 0.0
    return -math.log(1.0 - min(q, 1.0 - param("rate_cap_eps")))       # noqa: F821


def lapse_factor(t):
    """The factor on the table lapse rate: 0 once the premium term has ended, else 1.

    Override reason: lapse is zero once the premium term has ended, a paid-up contract
    having no premium-driven exit, products/pflegerentenversicherung/technical-notes.md:587
    """
    if age(t) >= prem_end_age():
        return 0.0
    return 1.0


def p_act_age(x, waiting):
    """The active-state month transitions at attained age ``x``, as ``(stay, death, care)``.

    ``waiting`` is whether the month lies inside the *Wartezeit*, where the incidence force
    is zero.  The force of mortality :func:`mort_force` is read at :func:`age_month` and
    the incidence force is :func:`inc_force_age`; ``stay = exp(-(mu_A + iota)/12)`` and
    each exit its force's share of ``1 - stay``.  Allocating the one survival probability in
    proportion to the forces is what makes the three components sum to 1 exactly; adding
    monthly rates instead, or dividing an annual rate by twelve, does not.  ``care`` is zero
    inside the *Wartezeit*; the grade entered is then split by :func:`inc_share`.  Keyed by
    age and the gate, so it is evaluated about once per year of age; the ledger and the
    decrement counts read it at ``age(t)``.

    The key is the whole of what a rate here may depend on.  A rate that depends on a
    duration (the months in force, the months since a reactivation) does not belong in this
    cell: modelx keeps one value per ``(x, waiting)``, so the rate of whichever month first
    evaluated an age would stand silently for every month of that age.  Such a rate takes the
    duration into its key, or is applied in the recursion of :func:`pols_ledger` itself.
    """
    mu = mort_force(age_month(x))
    iota = 0.0 if waiting else inc_force_age(x)
    stay = math.exp(-(mu + iota) / 12.0)                             # noqa: F821
    total = mu + iota
    return (stay, mu / total * (1.0 - stay), iota / total * (1.0 - stay))


def age_month(x):
    """The first month ``t`` on the projection clock at which the attained age is ``x``.

    ``12 (x - issue_age()) - clock_offset_mth()``, so that ``age(age_month(x)) == x``
    exactly.  The month at which the age-keyed transitions read the month-keyed forces.
    """
    return 12 * (x - issue_age()) - clock_offset_mth()


def p_pg_age(x, g):
    """The grade-``g`` month transitions at attained age ``x``, ``(stay, death, worse, better)``.

    Keyed by age, not by month: the care-grade force of mortality :func:`mort_force_care`
    depends on the month only through ``age(t)`` (:func:`mort_rate_care` reads the grade's
    table at the attained age), and :func:`det_force` and :func:`rec_force` are keyed by
    age already, so the transitions are the same in every month of a year of age.  The
    force is read at :func:`age_month`, the first month of that age.  If
    :func:`mort_rate_care` ever depends on the month beyond the age, this keying is wrong and has to
    go back to ``t`` (Moritz, 2026-10-29, lifting story 2.7's choice to keep ``t``).

    The same holds for a duration: the transitions are one value per ``(x, g)`` for every
    life in the grade, whatever its months since onset or in the grade, the counters of
    :func:`pols_dur`.  A rate by duration (a recovery that falls with the months in care, a
    mortality selected by the months since onset) must not be put in here, where it would be
    cached at the duration of the month that first evaluated the age and be silently wrong
    in every other; it is a cell keyed by ``(x, g, d)`` applied per duration class, and the
    ledger of the grade then is the sum of its classes, :func:`pols_ledger` rolling the
    classes where it now rolls the aggregate.

    Three forces compete out of a paying state, not one — death, deterioration and
    recovery — which is the arithmetic form of the product's central structural fact: **the
    paying state has three exits and only death is absorbing**.  A model that lets it be
    exited only by death overstates the liability; one that treats every downgrade as a
    termination understates it.  ``death`` is grade-increasing because the mortality
    multiple is.  ``worse`` is the *Höherstufung* to ``g + 1``, zero at grade 5; the insured
    does not elect it: it is applied for and re-assessed by the *Medizinischer Dienst* or
    MEDICPROOF, so grade change is a biometric transition here rather than a
    claims-management outcome.  ``better`` is the *Herabstufung* to ``g - 1``: out of grade 1
    it leads to the **active** state — *Reaktivierung* — where the life starts paying its
    *Beitrag* again and becomes exposed to lapse once more; out of the higher grades it moves
    the life down one step of the *Leistungsstaffel*, which reduces the annuity without
    ending it, and out of the lowest **insured** grade it stops the annuity and revives the
    premium.  All three cases fall out of the same recursion; none of them is a claim
    decision.
    """
    mu = mort_force_care(age_month(x), g)
    delta = det_force(x, g)
    rho = rec_force(x, g)
    total = mu + delta + rho
    stay = math.exp(-total / 12.0)                                   # noqa: F821
    rest = 1.0 - stay
    return (stay, mu / total * rest, delta / total * rest, rho / total * rest)


def seed_karenz_m_left():
    """The months of the *Karenzzeit* the seeded claim still has to serve; 0 = served.

    On a point in claim, a grade of :func:`claim_status`, the core's
    ``karenz_m_left_init()``; 0 on every other point, where the column has no meaning.  Above
    0 the claim has occurred and its annuity starts after these months: :func:`pols_ledger`
    seeds the point into the *Karenz* ledger of its grade at the clock ``z = karenz_m() -
    seed_karenz_m_left() + 1``, from where it graduates after these months as every life of
    the ledger does, paying its *Beitrag* until then and not paid.  On 0, the neutral value,
    the point opens in the paying ledger with its *Karenzzeit* served, as before.  More
    months than ``karenz_m()`` raise ``ValueError``.
    """
    status = claim_status()
    if not status.startswith("pg"):
        return 0
    left = karenz_m_left_init()                                      # noqa: F821
    if left < 0 or left > karenz_m():
        raise ValueError("karenz_m_left_init %d outside 0 .. karenz_m %d"
                         % (left, karenz_m()))
    return left


def pols_ledger(t):
    """The second-order ledgers at the start of month ``t``, as one state.

    ``(act, pg, esc, karenz, entry, grad)``: :func:`pols_act`, :func:`pols_pg` and
    :func:`esc_pg` for ``g = 1 .. 5`` and :func:`pols_karenz` for ``g = 1 .. 5`` and
    ``z = 1 .. karenz_m()``, rolled forward from the state at ``t - 1`` by the
    recursions those cells state, with the same operations in the same order.  ``entry``
    and ``grad`` are month ``t - 1``'s entrants into *Pflegegrad* ``g`` and graduations out
    of the *Karenz* ledger into it, ``g = 1 .. 5``, which the roll forward forms from the
    previous state together with the month's reactivations (:func:`pols_reactiv`); zeros
    at ``t_start()``, where a point in claim stands in the paying ledger of its grade, or in
    its *Karenz* ledger at the clock :func:`seed_karenz_m_left` gives where that is above 0.
    One evaluation per month instead of one per month, grade and clock;
    the published cells, :func:`pols_entry` and :func:`pols_grad` among them, read their
    component.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    k = karenz_m()
    if t <= t_start():
        status = claim_status()
        left = seed_karenz_m_left()
        act = pols_if_init() if status in ("none", "claim_pending") else 0.0
        pg = tuple(pols_if_init() if status == "pg%d" % g and left == 0 else 0.0
                   for g in range(1, n + 1))
        kar = tuple(tuple(pols_if_init() if status == "pg%d" % g and z == k - left + 1
                          and left > 0 else 0.0
                          for z in range(1, k + 1))
                    for g in range(1, n + 1))
        none = (0.0,) * n
        return (act, pg, pg, kar, none, none)
    act0, pg0, esc0, kar0, _, _ = pols_ledger(t - 1)
    x = age(t - 1)
    p = tuple(p_pg_age(x, g) for g in range(1, n + 1))
    pa = p_act_age(age(t - 1), contract_duration_mth(t - 1) < wartezeit_m())  # noqa: F821
    care = act0 * pa[2]
    entry = tuple(care * inc_share(g) for g in range(1, n + 1))
    if k <= 0:
        grad = entry
        kar = kar0
    else:
        grad = []
        kar = []
        for g in range(1, n + 1):
            total = 0.0
            for h in range(max(1, g - 1), min(n, g + 1) + 1):
                w = kar0[h - 1][k - 1]
                if w == 0.0:
                    continue
                if h == g:
                    total += w * p[h - 1][0]
                elif g == h + 1:
                    total += w * p[h - 1][2]
                else:
                    total += w * p[h - 1][3]
            grad.append(total)
            row = [entry[g - 1]]
            for z in range(2, k + 1):
                total = 0.0
                for h in range(max(1, g - 1), min(n, g + 1) + 1):
                    w = kar0[h - 1][z - 2]
                    if w == 0.0:
                        continue
                    if h == g:
                        total += w * p[h - 1][0]
                    elif g == h + 1:
                        total += w * p[h - 1][2]
                    else:
                        total += w * p[h - 1][3]
                row.append(total)
            kar.append(tuple(row))
        kar = tuple(kar)
    reactiv = pg0[0]
    for z in range(1, k + 1):
        reactiv += kar0[0][z - 1]
    reactiv = reactiv * p[0][3]
    act = (act0 * pa[0] + reactiv) * (1.0 - lapse_rate_mth(t - 1))
    factor = (1.0 + annuity_esc_rate()) ** (1.0 / 12.0)
    pg = []
    esc = []
    for g in range(1, n + 1):
        total = pg0[g - 1] * p[g - 1][0] + grad[g - 1]
        carried = esc0[g - 1] * p[g - 1][0]
        if g > 1:
            total += pg0[g - 2] * p[g - 2][2]
            carried += esc0[g - 2] * p[g - 2][2]
        if g < n:
            total += pg0[g] * p[g][3]
            carried += esc0[g] * p[g][3]
        pg.append(total)
        esc.append(factor * carried + grad[g - 1])
    return (act, tuple(pg), tuple(esc), kar, entry, tuple(grad))


def pols_act(t):
    """l_A(t): lives in the **active** state at the start of month ``t``.

    Seeded at ``t_start()`` from :func:`claim_status` and rolled forward as

        l_A(t+1) = [ l_A(t) p_stay(t) + pols_reactiv(t) ] (1 - w(t))

    with ``p_stay(t)`` the ``stay`` component of :func:`p_act_age` at ``age(t)`` — survivors
    of both insured decrements, plus the month's *Reaktivierungen*, then exposed to lapse.
    **Lapse acts after the insured decrements and after the reactivation
    inflow**; the alternatives give different answers and this ordering is the one the
    notes' processing order states.
    """
    return pols_ledger(t)[0]


def pols_entry(t, g):
    """Lives entering *Pflegegrad* ``g`` from the active state during month ``t``.

    ``pols_act(t) x p_care(t) x inc_share(g)``, with ``p_care(t)`` the ``care`` component of
    :func:`p_act_age` at ``age(t)``.  Entry is split across the grades because it is not
    uniformly at the lowest one, and the split is one of the four properties a replacement
    basis must preserve.  The ledger forms it when it rolls month ``t`` forward, so this
    reads it from :func:`pols_ledger` at ``t + 1`` rather than computing it a second time.
    """
    return pols_ledger(t + 1)[4][g - 1]


def pols_karenz(t, g, z):
    """W_{g,z}(t): lives in *Pflegegrad* ``g`` whose *Karenzzeit* clock stands at ``z``.

    The ledger exists only when ``karenz_m() > 0``; otherwise it is empty and a life
    graduates in the month it enters.  Entrants join at ``z = 1`` and advance one month at
    a time, subject to the **same** transitions as a served life — they die, deteriorate
    and recover exactly as if the annuity were running, they simply are not paid.

    The clock is **discarded on reactivation**: the *Karenzzeit* runs from onset, so a
    recovered life who later relapses starts a new onset and a new clock.  That is why
    recovery out of ``g = 1`` leaves this ledger for the active state instead of moving to
    a lower ``g``, and why :func:`pols_reactiv` reads across both ledgers.

    A point in claim whose *Karenzzeit* still runs, :func:`seed_karenz_m_left` above 0,
    opens here at ``t_start()``, at the clock ``karenz_m() - seed_karenz_m_left() + 1``.

    A life in this ledger is in care, is counted in :func:`pols_if` and in
    :func:`pols_care`, receives no annuity, and **pays its Beitrag**, because the waiver
    runs with the annuity and not with the diagnosis.
    """
    k = karenz_m()
    if k <= 0 or z < 1 or z > k:
        return 0.0
    if t < t_start():
        return 0.0
    return pols_ledger(t)[3][g - 1][z - 1]


def pols_grad(t, g):
    """Lives graduating out of the *Karenz* ledger into *Pflegegrad* ``g`` in month ``t``.

    Where ``karenz_m() == 0`` this is exactly :func:`pols_entry` — the degenerate case
    the base run runs in — and where it is positive it is the ``z = K`` cohort carried one
    more month through the same transitions.

    The difference between the two is the whole cost of a *Karenzzeit*: summed over the
    projection, graduations fall strictly short of entries, and the shortfall is the deaths
    and recoveries recorded **inside** the deferral.  Because mortality is highest
    immediately after onset, that shortfall is larger than the length of the deferral
    suggests — a deferred period on a population with elevated mortality removes
    disproportionately more claims than the same period would on a healthy population.

    The ledger forms the graduations when it rolls month ``t`` forward, from the ``z = K``
    cohort of :func:`pols_karenz` and the grade transitions of :func:`p_pg_age` at
    ``age(t)``, so this reads them from :func:`pols_ledger` at ``t + 1``.
    """
    return pols_ledger(t + 1)[5][g - 1]


def pols_reactiv(t):
    """Lives recovering out of *Pflegegrad* 1 to the **active** state during month ``t``.

    Read across both care ledgers — the paying one and the *Karenz* one — because a life
    still inside its deferred period can recover just as a paid one can.  A reactivated
    life rejoins :func:`pols_act`, resumes paying its *Beitrag* and becomes exposed to lapse
    again in the same month, which is why the term appears inside :func:`pols_act`'s lapse
    bracket rather than beside it.
    """
    state = pols_ledger(t)
    total = state[1][0]
    for z in range(1, karenz_m() + 1):
        total += state[3][0][z - 1]
    return total * p_pg_age(age(t), 1)[3]


def pols_pg(t, g):
    """l_g(t): lives in *Pflegegrad* ``g`` at the start of month ``t``, *Karenz* served.

    The ledger the annuity is paid on.  Seeded at ``t_start()`` from
    :func:`claim_status` — an in-claim model point opens with its whole cohort here, at its
    grade, with the deferral already served, unless :func:`seed_karenz_m_left` says months of
    it are left — and rolled forward as

        l_g(t+1) = l_g(t) p_stay + l_{g-1}(t) p_worse + l_{g+1}(t) p_better + grad_g(t)

    with the ``g = 1`` recovery term flowing to the active state instead and the ``g = 5``
    deterioration term absent.  Every one of those moves is **internal** to the in-force
    population, which is why :func:`check_pols_roll_fwd` sees only deaths and lapses.
    """
    return pols_ledger(t)[1][g - 1]


def esc_pg(t, g):
    """E_g(t): the **escalation-weighted** counterpart of :func:`pols_pg`.

    The same population, weighted by each life's own escalation factor since its annuity
    began: the identical recursion with one extra factor of ``(1 + d)**(1/12)`` on the
    surviving weights, entrants joining at weight 1.

    Carrying the escalation as a **value ledger** rather than as a duration-since-onset
    cohort dimension is what keeps the model O(n) instead of O(n squared); the price is
    that it reports only the aggregate escalation, which is all the cash flow needs.  With
    ``annuity_esc_rate = 0`` the extra factor is 1 and this is the :func:`pols_pg`
    recursion exactly, so the two ledgers agree at every ``t`` and ``g`` —
    :func:`check_esc_ledger` asserts it.

    ``d`` is the core's ``annuity_esc_rate()``, the model point's column of that name: the
    annual escalation of the annuity **in payment**, ``0.0`` in the base run.  Not to be
    confused with a *Beitragsdynamik*, which raises premium and cover before claim and is
    not modelled at all.  The economic case for this one is that the *Eigenanteil* a
    resident pays rises continuously while the statutory benefit is uprated episodically,
    so a level annuity loses ground throughout a spell.  Its cost is much smaller than it
    looks — the annuity is paid to a population with heavily elevated mortality, so the
    escalation compounds over three to five years, not fifteen.  Model point 8 carries
    2 % a year.

    The annuity is weighted on **this** ledger and never on :func:`pols_pg`.  Using the
    head count would silently drop the escalation on every model point that carries one,
    and no total in the frame would look wrong.
    """
    return pols_ledger(t)[2][g - 1]


def rente_ledger_neutral():
    """Whether every life carries the agreed *Pflegerente* :func:`rente_mth` in every month:
    no change agreed in :func:`rente_mth_changes`, no *Beitragsfreistellung*, the core's
    ``prem_free_start_mth()`` -1, and no cut at the end of a premium pause,
    :func:`pause_benefit_end_t` -1.

    Then the value ledger :func:`rente_ledger` is the head count of :func:`pols_ledger` and its
    escalation ledger, state by state, and no cell rolls it forward a second time.
    """
    return (not rente_mth_changes() and prem_free_start_mth() < 0    # noqa: F821
            and pause_benefit_end_t() < 0)


def rente_act_factor(t):
    """The factor on the *Pflegerente* of the active lives at the start of month t: the agreed
    *Pflegerente* of the month over that of the month before, :func:`rente_mth_at`; 1.0 where
    the two are equal or the one before is 0.0, and in a month free of premium, the core's
    ``is_prem_free(t)``: the paid-up *Pflegerente* takes no change.  In the month of the end of
    a premium pause, :func:`pause_benefit_end_t`, the factor is multiplied by
    :func:`pause_rente_factor`, also where it is otherwise 1.0, except in a month free of premium.
    """
    if is_prem_free(t):                                              # noqa: F821
        return 1.0
    new = rente_mth_at(t)
    old = rente_mth_at(t - 1)
    if new == old or old == 0.0:
        factor = 1.0
    else:
        factor = new / old
    if t == pause_benefit_end_t():
        factor *= pause_rente_factor()
    return factor


def pause_effect():
    """What a premium pause reduces, from the model point's ``pause_effect`` column, as text.

    The read cell of the column.  :func:`pause_benefit_end_t` reads it: ``benefit``, the neutral
    value, and ``reserve`` act, in this product as one calculation; ``premium`` makes the pause
    a deferral, :func:`deferral_from_pause`, and the missed instalments are repaid after it.
    Every other value changes nothing here.
    """
    return str(model_point()["pause_effect"])                        # noqa: F821


def pause_benefit_end_t():
    """The month of the frame at the end of the premium pause, ``duration_m_init() +
    pause_m_left() - clock_offset_mth()``, where the contract is ``paused`` with
    ``pause_m_left()`` above 0 and :func:`pause_effect` is ``benefit`` or ``reserve``; -1
    otherwise.  The month from which the *Pflegerente* of the active lives is lower by the
    instalments the pause missed (:func:`pause_rente_factor`)."""
    if (prem_status() == "paused" and pause_m_left() > 0             # noqa: F821
            and pause_effect() in ("benefit", "reserve")):
        return duration_m_init() + pause_m_left() - clock_offset_mth()  # noqa: F821
    return -1


def pause_missed_pp():
    """The instalments the pause missed, in euro per policy, without interest: the premium
    paid per instalment, ``premium_mth_pp_mth(t) * prem_cycle()``, summed over the months from
    :func:`t_start` up to the one before :func:`pause_benefit_end_t` in which an instalment
    falls due on the schedule, :func:`prem_due_tariff`; 0.0 where :func:`pause_benefit_end_t` is -1."""
    end = pause_benefit_end_t()
    if end < 0:
        return 0.0
    total = 0.0
    for t in range(t_start(), end):                                  # noqa: F821
        if prem_due_tariff(t):
            total += premium_mth_pp_mth(t) * prem_cycle()            # noqa: F821
    return total


def pause_rente_factor():
    """The factor on the *Pflegerente* of the active lives at the end of the premium pause: 1.0
    minus the missed instalments, :func:`pause_missed_pp`, over the first-order value at that
    month of the *Pflegerente* of an active life at :func:`rente_mth`, no premium,
    ``res_rente_values(t, False)[0]``, floored at 0.0.  The benefit falls so that premium and
    benefit are equivalent again, the premium unchanged; the missed instalments over the value per
    1 EUR, taken on :func:`rente_mth`, are this fraction.  1.0 where :func:`pause_benefit_end_t`
    is -1, lies not before :func:`proj_len`, or that value is not above 0.0."""
    end = pause_benefit_end_t()
    if end < 0 or end >= proj_len():                                 # noqa: F821
        return 1.0
    value = res_rente_values(end, False)[0]
    if value <= 0.0:
        return 1.0
    return max(0.0, 1.0 - pause_missed_pp() / value)


def rente_roll(t):
    """The value ledger at the start of month t before the changes of the month: the ledger of
    month t - 1, :func:`rente_ledger`, rolled forward by the transitions of :func:`pols_ledger`.

    ``(act, pg, esc, karenz)`` as the first four elements of :func:`pols_ledger`, each life
    weighted by its insured *Pflegerente* in units of :func:`rente_mth`: the same recursion,
    the same operations in the same order, on the weights instead of the lives; an entrant
    into care carries the weight of the active lives, a graduate of the *Karenz* ledger its own
    into the paying ledger and into its escalation weight, a reactivated life its insured
    weight back to the active lives.  At :func:`t_start` the head count of the seed.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    k = karenz_m()
    if t <= t_start():
        act, pg, esc, kar, _entry, _grad = pols_ledger(t)
        return (act, pg, esc, kar)
    act0, pg0, esc0, kar0 = rente_ledger(t - 1)
    x = age(t - 1)
    p = tuple(p_pg_age(x, g) for g in range(1, n + 1))
    pa = p_act_age(age(t - 1), contract_duration_mth(t - 1) < wartezeit_m())  # noqa: F821
    care = act0 * pa[2]
    entry = tuple(care * inc_share(g) for g in range(1, n + 1))
    if k <= 0:
        grad = entry
        kar = kar0
    else:
        grad = []
        kar = []
        for g in range(1, n + 1):
            total = 0.0
            for h in range(max(1, g - 1), min(n, g + 1) + 1):
                w = kar0[h - 1][k - 1]
                if w == 0.0:
                    continue
                if h == g:
                    total += w * p[h - 1][0]
                elif g == h + 1:
                    total += w * p[h - 1][2]
                else:
                    total += w * p[h - 1][3]
            grad.append(total)
            row = [entry[g - 1]]
            for z in range(2, k + 1):
                total = 0.0
                for h in range(max(1, g - 1), min(n, g + 1) + 1):
                    w = kar0[h - 1][z - 2]
                    if w == 0.0:
                        continue
                    if h == g:
                        total += w * p[h - 1][0]
                    elif g == h + 1:
                        total += w * p[h - 1][2]
                    else:
                        total += w * p[h - 1][3]
                row.append(total)
            kar.append(tuple(row))
        kar = tuple(kar)
    reactiv = pg0[0]
    for z in range(1, k + 1):
        reactiv += kar0[0][z - 1]
    reactiv = reactiv * p[0][3]
    act = (act0 * pa[0] + reactiv) * (1.0 - lapse_rate_mth(t - 1))
    factor = (1.0 + annuity_esc_rate()) ** (1.0 / 12.0)
    pg = []
    esc = []
    for g in range(1, n + 1):
        total = pg0[g - 1] * p[g - 1][0] + grad[g - 1]
        carried = esc0[g - 1] * p[g - 1][0]
        if g > 1:
            total += pg0[g - 2] * p[g - 2][2]
            carried += esc0[g - 2] * p[g - 2][2]
        if g < n:
            total += pg0[g] * p[g][3]
            carried += esc0[g] * p[g][3]
        pg.append(total)
        esc.append(factor * carried + grad[g - 1])
    return (act, tuple(pg), tuple(esc), kar)


def rente_ledger(t):
    """The value ledger at the start of month t: each state's lives weighted by their insured
    *Pflegerente*, in units of :func:`rente_mth`.

    ``(act, pg, esc, karenz)``, the states of :func:`pols_ledger`: the active lives, the
    paying ledger of each grade at its insured *Pflegerente*, the same with the
    *Leistungsdynamik* in payment (the weight :func:`claims` pays on, as :func:`esc_pg`), and
    the *Karenz* ledger by grade and clock.  Like the escalation ledger it carries the amount
    with the lives, so that a change reaches only the lives it holds for: :func:`rente_roll`,
    and on the active lives alone the change of the agreed *Pflegerente* of the month,
    :func:`rente_act_factor`; a life in care keeps its own.  In the month of the
    *Beitragsfreistellung*, :func:`pup_start_t`, every active life carries the paid-up
    *Pflegerente* :func:`pup_rente_mth`, the lives in care keep theirs.  Where
    :func:`rente_ledger_neutral` holds, the head count of :func:`pols_ledger` itself, every
    life at :func:`rente_mth`.  The *Pflegerente* of a state in euro is :func:`rente_state`.
    """
    if rente_ledger_neutral():
        state = pols_ledger(t)
        return (state[0], state[1], state[2], state[3])
    act, pg, esc, kar = rente_roll(t)
    if t >= t_start():                                               # noqa: F821
        f = rente_act_factor(t)
        if f != 1.0:
            act = act * f
        if t == pup_start_t() and rente_mth() != 0.0:
            act = pols_ledger(t)[0] * (pup_rente_mth() / rente_mth())
    return (act, pg, esc, kar)


def rente_state(t):
    """The insured *Pflegerente* at *Pflegegrad* 5 of each state at the start of month t, in
    euro per month: :func:`rente_mth` times each weight of :func:`rente_ledger`, ``(act, pg,
    esc, karenz)``; on the neutral values :func:`rente_mth` times the head count.  A grade
    pays ``benefit_pct(g)`` of it.  The read a rule of the amounts per state takes."""
    r = rente_mth()
    act, pg, esc, kar = rente_ledger(t)
    return (r * act, tuple(r * x for x in pg), tuple(r * x for x in esc),
            tuple(tuple(r * x for x in row) for row in kar))


def grade_duration_m_init():
    """The months in the present *Pflegegrad* at the valuation date; 0 = none.

    From the model point's class column ``grade_duration_m_init``, completed months; of
    meaning on a point in claim alone, where :func:`pols_dur` seeds the counter of the months
    in the grade with it.  A rule reads the counters, never the column.
    """
    return int(model_point()["grade_duration_m_init"])               # noqa: F821


def dur_cap_m():
    """The top class of the duration counters of :func:`pols_dur`: 60 months.

    The counters run over the classes ``0 .. dur_cap_m()``, the completed months, and the
    top class collects every life of ``dur_cap_m()`` months and more (*Sammelklasse*).  A
    size of the counting grid, not a tariff's value: a rule that needs a duration beyond it
    widens the grid here.
    """
    return 60


def pols_dur(t):
    """The paying ledger of each *Pflegegrad* by duration at the start of month ``t``.

    ``(onset, in_grade)``: for ``g = 1 .. n`` a tuple of ``dur_cap_m() + 1`` counts each,
    the lives of :func:`pols_pg` by their completed months since the onset of the claim
    (*Eintritt des Pflegefalls*) and by their completed months in the grade, the class
    ``dur_cap_m()`` collecting the longer durations.  The counts of a grade sum to
    :func:`pols_pg` of the grade, up to the order of the additions.

    Seeded at ``t_start()`` from a point in claim at its grade whose *Karenzzeit* is served,
    :func:`seed_karenz_m_left` 0, in the class
    ``claim_duration_m_init()`` of the onset counter and ``grade_duration_m_init()`` of the
    grade counter, each capped at ``dur_cap_m()``; an active point opens empty.  Rolled
    forward by the transitions of :func:`p_pg_age` that roll :func:`pols_pg`: a life that
    stays moves up one class in both counters; a life that moves to the next grade up or
    down moves up one class since onset and opens the grade counter at 0; a life that
    recovers out of grade 1 leaves the ledger; a graduate of the month, :func:`pols_grad`,
    joins at ``karenz_m()`` months since onset and as many in the grade, the *Karenz* ledger
    keeping its clock from onset and no clock of the grade (on ``karenz_m() = 0`` both are
    0, the onset in the month before).

    The counters change no rate and no payment: nothing of the projection reads them, and
    the runner does not evaluate them.  They are the form on which a rule by duration
    acts (a *Dauerhaftigkeit* of the grade, a dynamic of the annuity in its first months, a
    rate by the months in care); such a rule reads :func:`pols_pg_onset` or
    :func:`pols_pg_ingrade`, never the columns, and a rate by duration does not go into
    :func:`p_pg_age` or :func:`p_act_age`, whose values are kept by age alone.

    One recursion beside :func:`pols_ledger`, of the same depth: the cell reads its own
    month before and the ledger of month ``t``, whose month before the counters of
    ``t - 1`` have read.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    c = dur_cap_m()
    if t <= t_start():
        status = claim_status()
        onset = []
        in_grade = []
        for g in range(1, n + 1):
            a = [0.0] * (c + 1)
            b = [0.0] * (c + 1)
            if status == "pg%d" % g and seed_karenz_m_left() == 0:
                a[min(claim_duration_m_init(), c)] = pols_if_init()  # noqa: F821
                b[min(grade_duration_m_init(), c)] = pols_if_init()  # noqa: F821
            onset.append(tuple(a))
            in_grade.append(tuple(b))
        return (tuple(onset), tuple(in_grade))
    on0, in0 = pols_dur(t - 1)
    grad = pols_ledger(t)[5]
    x = age(t - 1)
    p = tuple(p_pg_age(x, g) for g in range(1, n + 1))
    k = min(karenz_m(), c)
    onset = []
    in_grade = []
    for g in range(1, n + 1):
        a = [0.0] * (c + 1)
        b = [0.0] * (c + 1)
        stay = p[g - 1][0]
        for d in range(c + 1):
            w = on0[g - 1][d]
            if w != 0.0:
                a[min(d + 1, c)] += w * stay
            w = in0[g - 1][d]
            if w != 0.0:
                b[min(d + 1, c)] += w * stay
        moves = []
        if g > 1:
            moves.append((g - 1, p[g - 2][2]))
        if g < n:
            moves.append((g + 1, p[g][3]))
        for h, q in moves:
            for d in range(c + 1):
                w = on0[h - 1][d]
                if w != 0.0:
                    a[min(d + 1, c)] += w * q
                w = in0[h - 1][d]
                if w != 0.0:
                    b[0] += w * q
        a[k] += grad[g - 1]
        b[k] += grad[g - 1]
        onset.append(tuple(a))
        in_grade.append(tuple(b))
    return (tuple(onset), tuple(in_grade))


def pols_pg_onset(t, g, d):
    """Lives of :func:`pols_pg` in grade ``g`` at the start of month ``t`` whose claim began
    ``d`` completed months ago; ``d = dur_cap_m()`` counts ``d`` months and more.

    The onset counter of :func:`pols_dur`; 0 for ``d`` outside ``0 .. dur_cap_m()``.
    """
    if d < 0 or d > dur_cap_m():
        return 0.0
    return pols_dur(t)[0][g - 1][d]


def pols_pg_ingrade(t, g, d):
    """Lives of :func:`pols_pg` in grade ``g`` at the start of month ``t`` that have been
    ``d`` completed months in the grade; ``d = dur_cap_m()`` counts ``d`` months and more.

    The grade counter of :func:`pols_dur`; 0 for ``d`` outside ``0 .. dur_cap_m()``.
    """
    if d < 0 or d > dur_cap_m():
        return 0.0
    return pols_dur(t)[1][g - 1][d]


def pols_care(t):
    """Everyone in care at the start of month ``t``: the *Karenz* and paying ledgers.

    ``sum_g pols_pg(t, g) + sum_{g,z} pols_karenz(t, g, z)``.  It is **not** the population
    receiving an annuity and **not** the population whose premium is waived: a life inside
    its *Karenzzeit* is here and is paid nothing, and a life at *Pflegegrad* 1 on the
    ``delib_std`` grid is here, is paid nothing and keeps paying.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    state = pols_ledger(t)
    total = 0.0
    for g in range(1, n + 1):
        total += state[1][g - 1]
    for g in range(1, n + 1):
        for z in range(1, karenz_m() + 1):
            total += state[3][g - 1][z - 1]
    return total


def pols_if(t):
    """l(t): policies in force at the **start** of month ``t``, active or in care.

    The weight on that same ``result_cf()`` row's cash flows, which is the library-wide
    convention; end-of-period state goes through :func:`pols_if_at` and never through this
    cells read at ``t + 1``.  ``result_cf()``'s first value equals :func:`pols_if_init`
    exactly, because no decrement has been applied when a period opens.

    Every *Pflegegrad* transition is internal to this count.  Lives leave it only by death
    or by surrender, which is what :func:`check_pols_roll_fwd` asserts.

    Override reason: the count is the sum of the active and the care ledgers, every
    *Pflegegrad* transition internal to it,
    products/pflegerentenversicherung/technical-notes.md:427
    """
    return pols_ledger(t)[0] + pols_care(t)


def pols_in_term(t):
    """In-force units inside the premium-paying term: ``pols_if(t)`` while x(t) < prem_end_age.

    Zero once the term has ended, at which point the contract is paid up: no premium, no
    waiver population and no lapse, with the cover running on to the terminal age.
    """
    if age(t) >= prem_end_age():
        return 0.0
    return pols_if(t)


def pols_waived(t):
    """The *Beitragsbefreiung* population: in-term units in a **paying** *Pflegegrad*.

    ``sum_{g : waiver_flag(g)} pols_pg(t, g)``, restricted to the premium term.  Three
    consequences follow directly from the *Leistungsstaffel*, and each is a way to get the
    waiver wrong: a life in a *Karenz* ledger is **not** here, because no annuity is yet
    payable; a *Pflegegrad* 1 life is **not** here on ``delib_std`` and **is** here on
    ``bahr``; and a life downgraded out of the insured grades **leaves** here and starts
    paying again.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    if age(t) >= prem_end_age():
        return 0.0
    total = 0.0
    for g in range(1, n + 1):
        if waiver_flag(g):
            total += pols_ledger(t)[1][g - 1]
    return total


def pols_prem(t):
    """The units that actually pay a *Beitrag*: ``pols_in_term(t) - pols_waived(t)``.

    **Not monotone.** It falls as lives die, lapse and enter paying grades, and it *rises*
    again whenever a *Herabstufung* takes a life out of the insured grades and revives its
    premium obligation.  A model whose premium-paying count only ever falls has wired the
    waiver as an absorbing state, which is the single most common way to get this product's
    premium stream wrong.

    Override reason: the paying units are the lives inside the premium term less those whose
    *Beitrag* is waived in care, products/pflegerentenversicherung/technical-notes.md:764
    """
    return pols_in_term(t) - pols_waived(t)


def pols_death(t):
    """Deaths during month ``t``, from **every** state.

    The active state at the ``death`` component of :func:`p_act_age`, and each *Pflegegrad*
    — in the paying ledger and in the *Karenz* ledger alike — at that of :func:`p_pg_age`,
    which is grade-increasing because the mortality multiple is.  Aggregating the care
    ledgers into one average death rate is the arithmetic form of forgetting that the
    highest-paying state is also the shortest-lived.

    Override reason: the deaths come from every state, the active state and each *Pflegegrad*
    at its own rate, products/pflegerentenversicherung/technical-notes.md:431
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    state = pols_ledger(t)
    total = state[0] * p_act_age(age(t), contract_duration_mth(t) < wartezeit_m())[1]  # noqa: F821
    for g in range(1, n + 1):
        in_grade = state[1][g - 1]
        for z in range(1, karenz_m() + 1):
            in_grade += state[3][g - 1][z - 1]
        total += in_grade * p_pg_age(age(t), g)[1]
    return total


def pols_lapse(t):
    """Surrenders during month ``t``, from the **active state only**.

    ``[ pols_act(t) p_stay(t) + pols_reactiv(t) ] w(t)``, with ``p_stay(t)`` the ``stay``
    component of :func:`p_act_age` at ``age(t)`` — the survivors of the insured
    decrements together with the month's reactivations, exposed to lapse after both.
    Nothing in care lapses: a claimant with a waived premium has no premium to default on
    and a live annuity to forfeit.  A *Pflegegrad* 1 life on ``delib_std`` does still pay
    and could in principle surrender; the population is small and the model does not model
    it, which is a stated simplification rather than an oversight.

    Override reason: the lapses come from the active state only, its survivors of the
    insured decrements together with the month's reactivations,
    products/pflegerentenversicherung/technical-notes.md:715
    """
    waiting = contract_duration_mth(t) < wartezeit_m()               # noqa: F821
    survivors = (pols_ledger(t)[0] * p_act_age(age(t), waiting)[0]
                 + pols_reactiv(t))
    return survivors * lapse_rate_mth(t)


def pols_dead_cum(t):
    """Cumulative deaths before the start of month ``t``.

    One of the two absorbing counts that, with the three live ledgers, partition the
    initial cohort at every ``t``; see :func:`check_states`.
    """
    if t <= t_start():
        return 0.0
    return pols_dead_cum(t - 1) + pols_death(t - 1)


def pols_lapse_cum(t):
    """Cumulative surrenders before the start of month ``t``."""
    if t <= t_start():
        return 0.0
    return pols_lapse_cum(t - 1) + pols_lapse(t - 1)


def prem_due(t):
    """Whether an instalment falls due at the start of month ``t``.

    The core's ``is_instalment_due(t)``, every ``prem_cycle()`` months counted from the main
    due date (*Hauptfälligkeit*), inside the premium term, and for the *Einmalbeitrag* only
    at conclusion, the first policy month, ``duration_mth(t) == 0``: the contract's schedule
    :func:`prem_due_tariff`, which the tariff's equivalence reads from inception on, where
    the state lets the premium flow, :func:`prem_flows`; whether the *Einmalbeitrag*
    falls in the frame is :func:`prem_charged_inst_pp`'s.  The instalment months key off the
    main due date, the anniversary of **issue** where it is the month of issue, not off the
    frame's first row, so an in-force quarterly point opening at ``t = 240`` still pays in
    the months the contract always paid in.

    A waiver that begins between two due dates therefore takes effect **at the next due
    date**, which is the German convention for a *Beitragsbefreiung* on a fractionated
    contract; the alternative — refunding the unearned instalment — is a different and
    equally arguable rule the model does not implement.
    """
    return prem_due_tariff(t) and prem_flows(t)                      # noqa: F821


def prem_due_tariff(t):
    """Whether an instalment falls due at the start of month ``t`` on the contract's schedule,
    whatever the state of the contract.

    The schedule of :func:`prem_due` without the question of the state, :func:`prem_flows`:
    the core's ``is_instalment_due(t)`` up to the premium end age, and the *Einmalbeitrag*
    at conclusion, ``duration_mth(t) == 0``.  The tariff's equivalence reads it
    (:func:`tariff_annuity`, :func:`check_prem_equiv_resid`): the *Beitrag* is struck at
    conclusion on the premiums the contract agrees, from inception on, so a state of the
    valuation date that stops the premium (a waiver of the whole contract, a paid-up
    contract, arrears) stops what flows from the valuation month on and leaves the price
    as it was struck.
    """
    if age(t) >= prem_end_age():
        return False
    if prem_form() == "single":
        return duration_mth(t) == 0                                  # noqa: F821
    return is_instalment_due(t)                                      # noqa: F821


def prem_flows(t):
    """Whether the premium that falls due in month t flows: in the state ``paying``, and in
    the state ``waiver`` where the waiver stems from the claim.

    The *Beitragsbefreiung* acts on the units in a paying *Pflegegrad*, which
    :func:`pols_prem` takes out of the paying units, and ends with a *Herabstufung* out of
    the insured grades: a contract in the state ``waiver`` whose waiver stems from the
    claim, the core's :func:`waiver_from_claim`, a point in claim, lets the premium of its
    units that are active or revived flow.  A waiver with ``claim_status`` = ``none`` holds
    for the whole contract and stops the premium, as every other state does; those are the
    core's.

    Override reason: the waiver of premium acts on the units in a paying grade, in the count
    ``pols_prem``, and not on the contract,
    products/pflegerentenversicherung/technical-notes.md:764
    """
    return (prem_form() == "single"                                  # noqa: F821
            or is_prem_paying(t)                                     # noqa: F821
            or (is_prem_waived(t) and waiver_from_claim()))          # noqa: F821


def pup_start_mth():
    """The completed policy months from which the agreed *Beitragsfreistellung* holds; -1, none.

    The policy month of the model point's ``pup_m`` itself, ``pup_m() - 1``, the core's
    ``pup_m()`` counted from 1, on the scale of the core's ``duration_mth``: from that month on
    the contract is ``paid_up`` (the core's ``prem_status_mth``), pays no premium and its active
    lives carry the paid-up *Pflegerente* :func:`pup_rente_mth`.  -1 where the point agrees
    none, ``pup_m`` 0, as on every shipped point.

    Override reason: Pflege computes the agreed Beitragsfreistellung of the model point from the
    policy month it names on, docs/core.md
    """
    if event_is_set(pup_m()):                                        # noqa: F821
        return pup_m() - 1                                           # noqa: F821
    return -1


def arrears_paid_up_m():
    """The months from the valuation date after which a contract in arrears turns ``paid_up``:
    the item ``arrears_m_to_paid_up`` of the tariff type, 2; the core's neutral value is -1,
    never.

    The insurer terminates a contract in arrears after the reminder and the contract becomes
    free of premium (sections 166 and 165 VVG); :func:`prem_status_mth` and
    :func:`prem_free_start_mth` read it in the state ``arrears`` alone.

    Override reason: Pflege's contract in arrears is converted to paid-up after the period the
    tariff fixes, as life insurance does, products/pflegerentenversicherung/technical-notes.md:1557
    """
    return int(param("arrears_m_to_paid_up"))                        # noqa: F821


def arrears_stock_init_pp():
    """The premium arrears per policy at the valuation date, the instalments due and not paid,
    from the model point's ``arrears_pp_init`` column; 0.0 on the neutral value.

    Read by :func:`arrears_setoff_pp`: the arrears of the valuation date are set off at the
    conversion into the paid-up contract (§ 165 Abs. 3 VVG, as in life insurance).

    Override reason: Pflege carries the premium arrears of the contract in the column
    ``arrears_pp_init``, products/pflegerentenversicherung/technical-notes.md, "The paid-up contract"
    """
    return float(model_point()["arrears_pp_init"])                   # noqa: F821


def arrears_due_inst_pp(t):
    """The instalment per policy that falls due in month t and is not paid in the state
    ``arrears``; 0.0 elsewhere.

    The instalment of the contract's schedule, ``premium_mth_pp_mth(t) x prem_cycle()``, where
    :func:`prem_due_tariff` has an instalment due in month t and the state of the month is
    ``arrears``. Read by :func:`arrears_setoff_pp`, which sets the instalments of the months of
    arrears off at the conversion into the paid-up contract.

    Override reason: Pflege's instalments that fall due in arrears are not paid and reduce the
    paid-up Pflegerente at the conversion, products/pflegerentenversicherung/technical-notes.md,
    "The paid-up contract"
    """
    if prem_due_tariff(t) and is_prem_arrears(t):                    # noqa: F821
        return premium_mth_pp_mth(t) * prem_cycle()                  # noqa: F821
    return 0.0


def pup_start_t():
    """The month of the frame of the *Beitragsfreistellung*: the month t whose completed policy
    months are the core's ``prem_free_start_mth()``, not before :func:`t_start` (a contract
    paid-up before the valuation date by an agreed election is valued in the valuation month,
    its state having no past); -1 where the contract is never free of premium."""
    start = prem_free_start_mth()                                    # noqa: F821
    if start < 0:
        return -1
    return max(t_start(), start - clock_offset_mth())                # noqa: F821


def pup_unit_value():
    """The first-order value at the start of the month of the *Beitragsfreistellung*,
    :func:`pup_start_t`, before its payments, of the *Pflegerente* of an active life per 1 EUR
    of monthly *Pflegerente* at *Pflegegrad* 5, without premium: the first value of
    :func:`res_rente_values` there over :func:`rente_mth`; 0.0 where the month lies outside
    the frame or :func:`rente_mth` is 0.0."""
    t0 = pup_start_t()
    if t0 < t_start() or t0 >= proj_len() or rente_mth() == 0.0:     # noqa: F821
        return 0.0
    return res_rente_values(t0, False)[0] / rente_mth()


def pup_rente_mth():
    """The paid-up *Pflegerente* at *Pflegegrad* 5 (*beitragsfreie Pflegerente*) of an active
    life, in euro per month.

    The reserve of an active life of the paying contract at the start of the month of the
    *Beitragsfreistellung*, :func:`pup_start_t`, at the *Pflegerente* the active lives carry
    there (:func:`rente_roll`), divided by the first-order value there of the *Pflegerente*
    per 1 EUR, :func:`pup_unit_value`: the *Pflegerente* that reserve buys without further
    premium, so that the reserve of the active lives is continuous in that month.  The premium
    arrears set off at the conversion, :func:`arrears_setoff_pp` (§ 165 Abs. 3 VVG), come off the
    reserve first, so the paid-up Pflegerente is the one the reserve net of them buys.  0.0 where
    no benefit is left to buy or the reserve net of the arrears is not above 0; without arrears,
    as on every shipped point, the arrears set off are 0.0 and nothing changes.

    A contract that is already free of premium at the valuation date, ``is_prem_free(t_start())``
    (``paid_up`` or ``dormant``), and whose model point states a paid-up annuity,
    ``paid_up_annuity_pp_init()`` above 0.0, carries that stock value instead: the annual
    annuity of the Bestand, divided by 12, the monthly *Pflegerente* at *Pflegegrad* 5 as
    :func:`rente_mth` is. The benefit fixed in the contract is not derived again from the
    reserve of the active lives in that case. On every other point the reserve rule above
    holds, and the stock value is not read.
    """
    if is_prem_free(t_start()) and paid_up_annuity_pp_init() > 0.0:  # noqa: F821
        return paid_up_annuity_pp_init() / 12.0                      # noqa: F821
    t0 = pup_start_t()
    unit = pup_unit_value()
    if unit <= 0.0:
        return 0.0
    reserve = res_state_values(t0, False)[0]
    count = pols_ledger(t0)[0]
    if count != 0.0:
        weight = rente_roll(t0)[0] / count
        if weight != 1.0:
            reserve = reserve + (weight - 1.0) * res_rente_values(t0, False)[0]
    reserve = reserve - arrears_setoff_pp()                          # noqa: F821
    if reserve <= 0.0:
        return 0.0
    return reserve / unit


def res_is_paid_up(t):
    """Whether the reserve of month t is that of a contract free of premium: the core's
    ``is_prem_free(t)``, ``paid_up`` or ``dormant``, which Pflege computes as paid-up."""
    return is_prem_free(t)                                           # noqa: F821


def prem_charged_inst_pp(t):
    """The instalment charged per paying policy at the start of month ``t``.

    ``premium_mth_pp() x prem_cycle()`` on a due month and zero otherwise, so a
    quarterly contract pays three months' worth three times a year rather than a twelfth of
    the annual amount every month.  For the *Einmalbeitrag*, ``prem_form() == "single"``,
    it is the whole *Einmalbeitrag*, once, in the first projected month of new business,
    the core's ``is_new_business()``, and ``prem_freq`` is not read: the premium cells test
    the form before the frequency.  An in-force point paid it at conclusion, before the
    frame.

    The model charges **no separate** *Ratenzahlungszuschlag*: the instalment loading is
    folded into ``load_admin_prem_inst``, which is a percentage of the premium collected and so
    is invariant to the mode.  The consequence is worth stating because a user will read
    it the wrong way round — in this model annual mode prices very slightly *below*
    monthly, through the timing of the discounting alone, which is the opposite sign to a
    real German tariff.
    """
    if not prem_due(t):
        return 0.0
    if prem_form() == "single":
        if t != t_start() or not is_new_business():                  # noqa: F821
            return 0.0
        return premium_mth_pp_mth(t)
    return premium_mth_pp_mth(t) * prem_cycle()


def prem_gross_level_pp():
    """The level annual gross premium per policy: ``premium_mth_pp() x 12``, the
    *Einmalbeitrag* itself on the ``single`` form.

    The constant of the core's premium of a month, ``prem_gross_level_pp_mth(t)``, whose hook
    ``prem_gross_level_pp_changes()`` agrees a change of the premium of a year from an event
    month on; :func:`premium_mth_pp_mth` reads the changes.

    Override reason: Pflege's premium is the monthly *Beitrag* of the point or of its
    equivalence, :func:`premium_mth_pp`, not the column of the annual premium, docs/core.md
    """
    if prem_form() == "single":
        return premium_mth_pp()
    return premium_mth_pp() * 12.0


def prem_gross_level_pp_changes():
    """The agreed changes of the level annual gross premium: pairs ``(m, value)``, the
    event month from which the premium of a year per policy is ``value``; ``()``, none.

    The hook of :func:`prem_gross_level_pp_mth`, read by :func:`premium_mth_pp_mth`. An
    agreed premium adjustment, a new fixing of the *Beitrag* under § 163 VVG or a change
    agreed as an event, acts from the policy month :func:`prem_adj_m` on: the level annual
    premium of the conclusion, :func:`prem_gross_level_pp`, times
    :func:`prem_adj_factor_agreed`. The *Pflegerente* stays the agreed one. The premium of
    the equivalence, the reserve premium and the base of the *Rückkaufswert* and of the
    *Beitragsrückgewähr* (:func:`prem_cum_max_pp`) stay those of the conclusion. ``()`` on the
    neutral value of :func:`prem_adj_m`, 0, and on the *Einmalbeitrag*, which is not due after
    the conclusion. The cell does not test whether the month lies before the valuation date:
    :func:`event_value` takes a past event out of effect.

    An agreed *Nachversicherung* (:func:`nv_acts`) adds its pair behind the pair of the
    adjustment: the premium of the conclusion, :func:`prem_gross_level_pp`, times
    ``1 + nv_sum() / 12 / rente_mth()``, from :func:`nv_eff_m`, the month of the increase of the
    *Pflegerente*, so the premium rises in the ratio of the *Pflegerente*.

    Override reason: agreed premium adjustment from prem_adj_m, products/pflegerentenversicherung/technical-notes.md, "The premium adjustment"
    """
    if prem_form() == "single":                                      # noqa: F821
        return ()
    changes = ()
    if prem_adj_m() != 0:                                            # noqa: F821
        changes = ((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)  # noqa: F821
    if nv_acts():                                                    # noqa: F821
        ratio = 1.0 + nv_sum() / 12.0 / rente_mth()                  # noqa: F821
        changes = changes + ((nv_eff_m(), prem_gross_level_pp() * ratio),)  # noqa: F821
    return changes


def premium_mth_pp_mth(t):
    """The monthly *Beitrag* per paying unit in month t: :func:`premium_mth_pp` changed from
    an event month on by the core's hook ``prem_gross_level_pp_changes()``, each change's
    premium of a year over 12 (the *Einmalbeitrag* as it stands), through the core's
    ``event_value``; :func:`premium_mth_pp` itself where the hook agrees no change.

    A change of the premium acts on every unit that pays in its month, the lives in care that
    pay among them; the premium the tariff's equivalence strikes, the reserve premium and the
    base of the *Rückkaufswert* and of the *Beitragsrückgewähr* (:func:`prem_cum_max_pp`) stay
    those of the conclusion.
    """
    changes = prem_gross_level_pp_changes()                          # noqa: F821
    if not changes:
        return premium_mth_pp()
    single = prem_form() == "single"                                 # noqa: F821
    monthly = tuple((m, value if single else value / 12.0) for m, value in changes)
    return float(event_value(premium_mth_pp(), monthly, t))          # noqa: F821


def prem_cum_max_pp(t):
    """The *Beitrag* payable to date per policy on an **uninterrupted** path.

    A deterministic quantity, not a ledger: it is what a policy that never claimed, never
    lapsed and never died would have paid by the end of month ``t``, and it is the base of
    both the *Rückkaufswert* and the *Beitragsrückgewähr*.  It includes the instalment
    collected at the start of month ``t``, because both benefits fall at the **end** of the
    month.

    Computing it in closed form rather than by accumulating :func:`premiums` is what lets an
    in-force model point carry the right base at the frame's first row: the premiums paid
    before the valuation date were paid, whether or not the model projected them.
    """
    if prem_form() == "single":
        return premium_mth_pp() if t >= 0 else 0.0
    m = prem_cycle()
    last = min(t, 12 * (prem_end_age() - issue_age()) - 1)
    if last < 0:
        return 0.0
    return premium_mth_pp() * m * (last // m + 1)


def prem_inst_pp(t):
    """The *Zahlbeitrag* per paying unit in month ``t``: :func:`prem_charged_inst_pp`, the
    *Bruttobeitrag* instalment, less the surplus rebate where the use is ``beitragsverrechnung``.

    Collected **in advance**, at the start of the month; the core's :func:`premiums`
    weights it by :func:`pols_prem`, the lives then inside the term and not waived.
    Income-positive, like every other term of :func:`net_cf`.

    Under the use ``surplus_use()`` ``beitragsverrechnung`` the declared surplus is set
    against the premium at once, so the customer pays the *Zahlbeitrag*: the gross instalment
    times ``1 - surplus_rebate_rate``, the rate of ``param_tariff_type.csv`` (0.20 of the
    *Bruttobeitrag*), read on that branch only.  Every other use, and the neutral ``none``,
    returns the gross instalment unchanged.  The expense percentage of :func:`expenses` and
    :func:`premiums` read this cell and so bill the *Zahlbeitrag*; the tariff premium, the
    reserve and the bases of the surplus streams stay on :func:`prem_charged_inst_pp`.

    Override reason: the premium is ``prem_charged_inst_pp(t)``, the monthly *Beitrag* in a
    month it is due, less the rebate of the use ``beitragsverrechnung``,
    products/pflegerentenversicherung/technical-notes.md, "The surplus rebate"
    """
    if surplus_use() == "beitragsverrechnung":                       # noqa: F821
        return prem_charged_inst_pp(t) * (1.0 - param("surplus_rebate_rate"))  # noqa: F821
    return prem_charged_inst_pp(t)


def deferral_stock_init_pp():
    """The deferred premiums per policy still owed at the valuation date: the column
    ``deferred_prem_pp_init``, the opening stock of the deferral.

    Override reason: Pflege's deferred premiums are the instalments the contract still owes
    from a deferral begun before the valuation date, repaid from the repayment window of the
    core, products/pflegerentenversicherung/technical-notes.md, "The deferred premium"
    """
    return float(model_point()["deferred_prem_pp_init"])


def deferral_due_inst_pp(t):
    """The instalment per policy that falls due in month ``t`` and is held back by a deferral:
    ``premium_mth_pp_mth(t) x prem_cycle()`` where the schedule of the contract,
    :func:`prem_due_tariff`, has an instalment due and the state is ``deferred``, or ``paused``
    where :func:`deferral_from_pause` holds, else 0.0.

    The rate is the one without the state, so the stock takes the instalment the contract
    would have paid, and the state itself stops its flow in :func:`prem_flows`.

    Override reason: the instalments that a deferral holds back, and those a premium pause
    with ``pause_effect`` ``premium`` holds back, are added to the stock of the deferred
    premiums of Pflege, products/pflegerentenversicherung/technical-notes.md,
    "The deferred premium" and "The premium pause"
    """
    if prem_due_tariff(t) and (is_prem_deferred(t)                   # noqa: F821
                               or (is_prem_paused(t) and deferral_from_pause())):  # noqa: F821
        return premium_mth_pp_mth(t) * prem_cycle()                  # noqa: F821
    return 0.0


def deferral_from_pause():
    """Whether a premium pause (*Beitragspause*) is settled like an interest-free deferral:
    where :func:`pause_effect` is ``premium``, else ``False``.

    Override reason: the core's hook is ``False``; a pause whose ``pause_effect`` is ``premium``
    keeps the benefit whole and the premium payable after it, so the instalments the pause
    holds back are repaid after it, without interest, over :func:`deferral_pause_repay_months`.
    The state ``paused`` then feeds the deferral stock. Every other value of the column, and
    every point that is not ``paused``, changes nothing, and no error is raised.
    products/pflegerentenversicherung/technical-notes.md, "The premium pause"
    """
    return pause_effect() == "premium"                               # noqa: F821


def deferral_pause_repay_months():
    """The months over which a pause settled as a deferral is repaid: the months from the end of
    the pause to the age :func:`prem_end_age`, ``12 * (prem_end_age() - issue_age()) -
    duration_m_init() - pause_m_left()``, at least 1.

    Override reason: the core's hook is 1; the premium term of Pflege ends the repayment, so the
    stock is repaid in equal monthly amounts over the rest of the *Beitragszahlungsdauer*.
    Read only where :func:`deferral_from_pause` holds and the state is ``paused``.
    products/pflegerentenversicherung/technical-notes.md, "The premium pause"
    """
    return max(12 * (prem_end_age() - issue_age()) - duration_m_init() - pause_m_left(), 1)  # noqa: F821


def premiums(t):
    """Premium income at the **start** of month ``t``: the core's ``prem_inst_pp(t) x
    pols_prem(t)``, and the premiums of the riders, the core's ``rider_premiums(t)``, where
    they are not 0.

    A rider's premium is collected beside the *Beitrag* from the same paying units,
    :func:`pols_prem`, so a unit whose *Beitrag* is waived in a paying *Pflegegrad* pays none.
    A rider stands in the core's state ``paying`` alone: on a point in the state ``waiver``
    the waiver ends the riders, as it did before they had a premium.

    Override reason: a rider's premium is paid beside the contract's premium, docs/core.md
    ("The riders")
    """
    out = prem_inst_pp(t) * pols_prem(t)
    rider = rider_premiums(t)                                        # noqa: F821
    if rider != 0.0:
        out = out + rider
    return out


def rkw_pp(t):
    """The *Rückkaufswert* per surrendering policy at the end of month ``t``.

    ``rkw_prem_ratio(min(y(t), Y)) x prem_cum_max_pp(t) x (1 - stornoabzug_rate())``, with
    ``Y = data.surrender_table_last_year()`` the table's last policy year, 40 — the
    guaranteed surrender value as a fraction of premiums paid to date, which is the
    scale-free form a German contract states, less any contractual *Stornoabzug*.

    It is **near zero for the first several years** and stays well below premiums paid for
    a long time, because the *Zillmerung* allowance is large and the risk premium in the
    early years is small.  That is the honest thing to tell a buyer, and it is the strongest
    argument for the *Beitragsrückgewähr* option.  Whether a **pure-risk** *Pflegerente*
    falls inside § 169 VVG at all is an open question this library states rather than
    assumes away; the table encodes the answer for a contract that does.
    """
    table = data.surrender_table_dict_of(                            # noqa: F821
        table_generation(data.surrender_table_generations()))        # noqa: F821
    ratio = float(table["rkw_prem_ratio"][
        min(policy_year(t), data.surrender_table_last_year())])     # noqa: F821
    return ratio * prem_cum_max_pp(t) * (1.0 - stornoabzug_rate())


def brg_pp(t):
    """The *Beitragsrückgewähr* per dying policy at the end of month ``t``.

    ``prem_cum_max_pp(t)`` where the option is on and ``0.0`` where it is not, so
    ``claims(t, "DEATH")`` is structurally zero in the base run.  The **gross** form —
    no offset for annuity already paid — for the reason given at
    :func:`beitragsrueckgewaehr`.
    """
    if not beitragsrueckgewaehr():
        return 0.0
    return prem_cum_max_pp(t)


def risk_bonus_factor():
    """The factor on the *Pflegerente* of the risk bonus: ``1 + pct`` under the use
    ``risikobonus``, else ``1.0``.

    ``pct`` is the model point's ``risk_bonus_pct`` read as a share of the insured annuity,
    so 0.25 is 25 % (decision of the owner, 2026-12-08, although the column's catalogue says
    "in per cent"). Where the point gives 0.0, the tariff's rate ``risikobonus_pct`` of
    ``param_tariff_type.csv`` applies. The bonus is financed from the risk surplus, is not
    guaranteed before the onset of care and stands in no reserve. :func:`claims` reads this
    factor on the ``ANNUITY`` kind alone, so every *Pflegerente* of the contract carries it,
    one already in payment at the valuation date included; the reserve, the tariff premium,
    the surrender value and the *Beitragsrueckgewaehr* do not read it. On the neutral use
    the factor is 1.0, nothing else is read, and no error is raised.
    """
    if surplus_use() != "risikobonus":                               # noqa: F821
        return 1.0
    pct = float(model_point()["risk_bonus_pct"])                     # noqa: F821
    if pct <= 0.0:
        pct = param("risikobonus_pct")                               # noqa: F821
    return 1.0 + pct


def claims(t, kind=None):
    """Benefit outgo in month ``t`` by ``kind``; the total when ``kind`` is omitted.

    ``"ANNUITY"`` is the *Pflegerente*, ``R sum_g pi_g E_g(t)``, paid **in advance** on the
    escalation ledger, its weights those of the value ledger :func:`rente_ledger`, each life
    at the *Pflegerente* it carries (on the neutral values :func:`esc_pg` itself).  Two things
    about that weighting are load-bearing.  It is
    :func:`esc_pg` and not :func:`pols_pg`, so an escalation is never silently dropped.  And
    it is a **grade-by-grade** sum, never an average percentage on an average survival
    curve: grade and mortality are correlated, so the highest-paying state is the
    shortest-lived and the two are not interchangeable.  The *Karenz* ledger contributes
    nothing — a life inside its deferred period is in care, is counted in force, pays its
    premium and receives no annuity.  Under the use ``risikobonus`` the annuity is raised by
    :func:`risk_bonus_factor`; on every other use that factor is 1.0 and the annuity is unchanged.

    ``"LAPSE"`` is the *Rückkaufswert* and ``"DEATH"`` the *Beitragsrückgewähr*, both at the
    **end** of the month on the lives that left during it.  Neither carries the risk bonus.

    Override reason: the total adds the three kinds left to right, ``A + L + D``, where the
    core's ``sum`` over the kinds rounds otherwise (compensated summation),
    products/pflegerentenversicherung/technical-notes.md:794
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    if kind is None:
        return (claims(t, "ANNUITY") + claims(t, "LAPSE")
                + claims(t, "DEATH"))
    elif kind == "ANNUITY":
        total = 0.0
        for g in range(1, n + 1):
            pct = benefit_pct(g)
            if pct > 0.0:
                total += pct * rente_ledger(t)[2][g - 1]
        factor = risk_bonus_factor()
        if factor == 1.0:
            return rente_mth() * total
        return rente_mth() * total * factor
    elif kind == "LAPSE":
        return rkw_pp(t) * pols_lapse(t)
    elif kind == "DEATH":
        return brg_pp(t) * pols_death(t)
    else:
        raise ValueError("invalid kind")


def beitragssumme_prem():
    """The annual premium of the *Beitragssumme*: ``premium_mth_pp() x 12``.

    And, for the *Einmalbeitrag*, the *Einmalbeitrag* itself, counted once.  The
    *Beitragssumme* is the base the *Zillmerung* allowance is struck on.

    Override reason: the premium is monthly, ``premium_mth_pp()``, or a single premium,
    products/pflegerentenversicherung/technical-notes.md:627
    """
    if prem_form() == "single":
        return premium_mth_pp()
    return premium_mth_pp() * 12.0


def beitragssumme_years():
    """The premium years of the *Beitragssumme*, ``min(prem_end_age(), 85) - issue_age()``.

    A lifelong-premium contract has no finite *Beitragssumme* without a convention, and
    ``beitragssumme_cap_age = 85`` **[std]** is that convention.  It is a parameter, not a
    citation: what is cited is the 25 ‰ ceiling of DeckRV § 4 that the rate is set
    exactly at, cut from 40 ‰ by the LVRG from 1 January 2015.  1 for the *Einmalbeitrag*.

    Override reason: the premium runs to ``prem_end_age``, capped at
    ``beitragssumme_cap_age``, products/pflegerentenversicherung/technical-notes.md:627
    """
    if prem_form() == "single":
        return 1
    cap = param("beitragssumme_cap_age")                             # noqa: F821
    return max(0, min(prem_end_age(), cap) - issue_age())


def alpha_rate(purpose):
    """The acquisition rate on the *Beitragssumme*, ``load_acq_bsum_once`` of the costs of
    ``purpose``.

    :func:`zillmer_amount`, the acquisition and distribution charge per policy, incurred
    once at ``t = 0``, is ``load_acq_bsum_once x beitragssumme()``, with the rate set
    **exactly at** the § 4 DeckRV *Höchstzillmersatz* so the ceiling binds visibly.  The
    base is the *Beitragssumme*, **not** the annual premium — charging the rate on an
    annual premium understates it by a factor of the paying term and is a listed pitfall.

    Because it falls at ``t = 0`` only, an in-force model point never incurs it: its frame
    opens at ``duration_m_init() > 0`` and the cost was incurred before the valuation
    date.  That is correct, and it is worth knowing before comparing an in-force point's
    first row with a new-business point's.

    Where ``prem_form() == "single"``, the rate is ``acq_single_prem_rate`` of
    *param_tariff_type.csv*, 3,0 % of the *Einmalbeitrag* in every generation, and the base
    is the *Einmalbeitrag* itself (:func:`beitragssumme`, counted once).  Every other form and
    every other point reads ``load_acq_bsum_once`` as before.

    Override reason: the one-off *Abschlusskosten* of a single premium are 3 % of the premium,
    products/pflegerentenversicherung/technical-notes.md, "Expenses [std]"
    """
    if prem_form() == "single":                                      # noqa: F821
        return float(param("acq_single_prem_rate"))                  # noqa: F821
    return param_basis(purpose, "load_acq_bsum_once")                # noqa: F821


def inflation_years(t):
    """The years of expense inflation at month ``t``, ``t / 12``: continuous, not stepped.

    The core's :func:`inflation_factor` is then ``(1 + expense_infl)**(t/12)``, applied to the
    per-policy administration cost and to the per-annuity-payment claims cost, both of which
    are euro amounts quoted at ``t = 0`` prices.  Over the anchor cell's sixty-five years it
    is a factor of about 3.6 at the 2.0 % rate, which is enough for the per-policy line to decide the viability
    of a small contract on its own.

    Override reason: the expense inflation compounds continuously over ``t / 12`` years,
    products/pflegerentenversicherung/technical-notes.md:815
    """
    return t / 12.0


def stamm_factor():
    """The share of a rule that falls once per contract and not per slice: 1.0 on the
    *Stammscheibe* of the contract, 0.0 on every other slice.

    ``is_stamm_slice()`` read as a factor, so that a per-contract expense is multiplied by it
    and the slices that are not the *Stammscheibe* (a *Dynamik*, a *Zuzahlung*, a *Nachversicherung*
    or any other slice) carry none of it.  A point of the slice ``stamm`` is 1.0, and no error is
    raised on any point.

    Read by :func:`expenses`, the per-policy administration expense that the insurer incurs once
    per contract, docs/core.md, "The contract and its slices", rule 2.
    """
    return 1.0 if is_stamm_slice() else 0.0                          # noqa: F821


def expenses(t):
    """Acquisition and administration expense in month ``t``, at the start of the month.

    Three components: the acquisition charge in the first projected month of new business
    only, the core's ``is_new_business()``; a per-policy administration
    cost on every policy in force, inflated, borne once per contract on its *Stammscheibe*
    only (:func:`stamm_factor`, 1.0 where ``is_stamm_slice()`` holds and 0.0 on every other
    slice); and a percentage of the *Beitrag* just
    collected, which is where the instalment loading the model does not charge separately
    lives.  Claims-handling cost is **not** here — it is a per-event cost and is published
    as its own column, :func:`claim_expenses`.

    The loadings it pays out are the premium's, read on the costs of the premium,
    ``param_basis("prem", ...)``, and so is the zillmered amount.  The percentage is taken on
    the contract's *Beitrag*, ``prem_inst_pp(t) x pols_prem(t)``, not on a rider's premium,
    whose costs are the rider's.

    Override reason: the acquisition expense is the *Zillmerung* allowance at conclusion,
    products/pflegerentenversicherung/technical-notes.md:817, added after the two
    administration terms, an order the core's sum of its terms would reassociate
    """
    admin_pp = param_basis("prem", "load_admin_pp_mth")              # noqa: F821
    admin_pct = param_basis("prem", "load_admin_prem_inst")          # noqa: F821
    total = admin_pp * inflation_factor(t) * pols_if(t) * stamm_factor()
    total += admin_pct * (prem_inst_pp(t) * pols_prem(t))
    if t == t_start() and is_new_business():                         # noqa: F821
        total += zillmer_amount("prem")
    return total


def claim_expenses(t):
    """The claims-handling cost of month ``t``, per **annuity payment made**.

    ``load_claim_pp_inst x inflation_factor(t) x sum_{g : benefit_pct(g) > 0} pols_pg(t, g)``,
    so it is weighted on the grades that pay a *Pflegerente*, not on the grades that are
    waived: a *Pflegegrad* 1 life on ``delib_std`` generates none, and neither does a life
    inside its *Karenzzeit*.  The grades are those of the *Leistungsstaffel* whatever
    :func:`waiver_from_grade` says, because an annuity is paid where ``benefit_pct(g) > 0``.

    The level is set low, and that is a product fact rather than an optimistic assumption:
    the *Pflegegrad* is determined by the *Medizinischer Dienst* or by MEDICPROOF and not
    by the insurer, so the *Nachprüfung* is a documentation exercise rather than the
    adversarial re-assessment that drives a *Berufsunfähigkeitsrente*'s claims cost.

    The loading it pays out is the premium's, read on the costs of the premium,
    ``param_basis("prem", ...)``.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    per_payment = param_basis("prem", "load_claim_pp_inst")          # noqa: F821
    total = 0.0
    for g in range(1, n + 1):
        if benefit_pct(g) > 0.0:
            total += pols_ledger(t)[1][g - 1]
    return per_payment * inflation_factor(t) * total


def lump_sum_m():
    """The lump sum on the first care case as a number of monthly annuities:
    ``int(model_point()["lump_sum_m"])``.

    The neutral value 0 means no lump sum; :func:`claims_lump_sum` reads it.
    """
    return int(model_point()["lump_sum_m"])                          # noqa: F821


def lump_sum_paid_init():
    """Whether the lump sum was paid at the valuation date: ``int(model_point()["lump_sum_paid_init"])``.

    1 where it was, 0 otherwise; :func:`claims_lump_sum` reads it.
    """
    return int(model_point()["lump_sum_paid_init"])                  # noqa: F821


def claims_lump_sum(t):
    """The one-off benefit of month ``t`` on the first care case.

    ``lump_sum_m()`` monthly annuities, :func:`rente_mth`, for each life that enters a
    *Pflegegrad* from 2 up in the month, the sum of :func:`pols_entry` over the grades 2 to
    ``data.pflegegrad_count()``.  With ``lump_sum_m()`` at 0 or ``lump_sum_paid_init()`` at 1
    it is 0.0 and reads no ledger.

    The benefit is paid at every entry of an active life into a grade from 2 (the model does
    not track whether a reactivated life had it already); a step up from grade 1 does not
    trigger it.  Premium and reserve do not carry it.

    Override reason: the core publishes the column as 0.0, the first care case pays here,
    products/pflegerentenversicherung/technical-notes.md (the lump sum on the first care case)
    """
    if lump_sum_m() == 0 or lump_sum_paid_init() == 1:
        return 0.0
    n = data.pflegegrad_count()                                      # noqa: F821
    entries = sum(pols_entry(t, g) for g in range(2, n + 1))         # noqa: F821
    return lump_sum_m() * rente_mth() * entries                      # noqa: F821


def net_cf(t):
    """The net liability cash flow of month ``t``, **income positive**.

    *Beitrag* and the back payment of a deferral, :func:`prem_deferred_cf`, less the
    *Pflegerente*, the *Rückkaufswert*, any *Beitragsrückgewähr*, the acquisition and
    administration expense and the claims-handling cost.  The notes' own
    sign, and the library-wide one.

    The shape to expect on the anchor cell is a large strain at ``t = 0``, where the 25 ‰
    *Zillmerung* allowance is charged in full; then thirty-odd years of positive monthly
    margins, the level *Beitrag* running far above the risk premium; then a long negative
    tail from the seventies onward as the incidence curve overtakes it.  That crossing is
    where the *Deckungskapital* peaks, and it is the whole economic content of an ageing
    reserve carried on a life-assurance chassis.

    The riders' premiums are in ``premiums``; their benefits, the result column
    ``claims_rider(t)``, are subtracted last, where they are not 0, and so is the lump sum
    on the first care case, ``claims_lump_sum(t)``.

    Override reason: the claim total is subtracted at once and the claims-handling cost
    after the expenses, products/pflegerentenversicherung/technical-notes.md:821; a rider's
    benefit is an outgo beside them, docs/core.md ("The riders")
    """
    out = premiums(t) + prem_deferred_cf(t) - claims(t) - expenses(t) - claim_expenses(t)
    benefit = claims_rider(t)                                        # noqa: F821
    if benefit != 0.0:
        out = out - benefit
    lump = claims_lump_sum(t)                                        # noqa: F821
    if lump != 0.0:
        out = out - lump
    return out


def mort_actv_load_first():
    """The first-order prudence margin on active mortality, from *param_tariff_type.csv*.

    Read by :func:`mort_rate_tariff`.

    The load of the premium's set, ``param_basis("prem", ...)``: the tariff ledger it
    margins prices the premium alone.
    """
    return param_basis("prem", "mort_actv_load_first")               # noqa: F821


def mort_care_load_first():
    """The first-order prudence margin on in-care mortality, from *param_tariff_type.csv*.

    Read by :func:`tar_mort_rate_care`.

    The load of the premium's set, ``param_basis("prem", ...)``: the tariff ledger it
    margins prices the premium alone.
    """
    return param_basis("prem", "mort_care_load_first")               # noqa: F821


def inc_load_first():
    """The first-order prudence margin on incidence, from *param_tariff_type.csv*.

    Read by :func:`tar_inc_rate`.
    """
    return param("inc_load_first")                                   # noqa: F821


def inc_cap():
    """The cap on the first-order incidence rate, a shape parameter of *param_tariff_type.csv*.

    Read by :func:`tar_inc_rate`.
    """
    return param("inc_cap")                                          # noqa: F821


def det_load_first():
    """The first-order prudence margin on deterioration, from *param_tariff_type.csv*.

    Read by :func:`tar_det_rate`.
    """
    return param("det_load_first")                                   # noqa: F821


def recov_load_first():
    """The first-order prudence margin on recovery, from *param_tariff_type.csv*.

    Read by :func:`tar_rec_rate`.
    """
    return param("recov_load_first")                                 # noqa: F821


def mort_tariff_unisex():
    """Whether the first-order rates read the unisex blend of the two sexes (1) or the table
    of the insured's own sex (0).

    The item ``mort_tariff_unisex`` of the product's param_tariff_type.csv, 1, the neutral
    value; the generations 1994, 2004, 2007, 2009 and 2012 carry 0 in param_keyed.csv, so
    their first-order mortality and incidence read the sex of the life.

    Override reason: Pflege reads the tariff's choice of its first-order rates, an item of its
    param_tariff_type.csv and param_keyed.csv, docs/core.md ("The keyed table access", rule 4)
    """
    return int(param("mort_tariff_unisex"))                          # noqa: F821


def tar_mort_rate_blend(x, g):
    """The unisex blend of the table rates of state ``g`` at age ``x``; 0 the active state.

    ``unisex_blend(q_M, q_F)`` of :func:`mort_rate_grade`, the rates of the state's table at
    the keyed access of each sex, at ``unisex_mix_male``, where the tariff's
    ``mort_tariff_unisex()`` is 1, as in the generations from 2013 and the tariff type, and the
    rate of the insured's own sex, ``sex()``, where it is 0, as in the generations 1994, 2004,
    2007, 2009 and 2012; the base of the two first-order death rates, before the margin.
    Keyed by age and state, so it is evaluated once per age and state.
    """
    if not mort_tariff_unisex():                                     # noqa: F821
        return mort_rate_grade(g, sex(), x)                          # noqa: F821
    return unisex_blend(mort_rate_grade(g, "M", x), mort_rate_grade(g, "F", x))  # noqa: F821


def mort_rate_tariff(t, purpose):
    """The first-order active-life death rate: blended across the sexes, margined.

    The blend of the tables the tariff type chooses, for every purpose: the tables of a
    purpose's set (``param_basis``) do not reach :func:`mort_table_grade`, which the best
    estimate reads too (``docs/core.md``, "The calculation bases per purpose").

    ``mort_actv_load_first x [ mix q_M(x) + (1 - mix) q_F(x) ]`` on the active table of the
    life's access (``pflege_aktive_proxy``, or ``pflege_aktive_1992_proxy`` for the generations
    1994, 2004 and 2007), capped at 1, and 1 where the blend is 1, at the table's closing age 109: a certainty
    passes through the margin.  Two separate things are happening and both are deliberate.

    The **blend** is the unisex constraint: sex may not enter the premium of a contract
    concluded from 21 December 2012, so the price is struck on a mixed basis while the
    projection runs on the model point's own sex. The generations 1994, 2004, 2007, 2009 and
    2012, concluded before that date, price on their own sex instead (:func:`mort_tariff_unisex`).  ``unisex_mix_male = 0.50`` is a
    **[std]** assumption, and pricing a 50 / 50 mix while writing 60 / 40 is a named model
    risk — the mismatch is the whole cross-subsidy, and the mix is endogenous to the price.

    The **margin** is prudence, and its direction forks by risk.  For an active life,
    prudence means *lower* mortality — a life that survives is a life that can claim — so
    the margin is 0.90 and not 1.10.  Only the direction is cited; no German
    *Sicherheitszuschlag* level for a *Pflegetafel* was established, and the responsible
    actuary sets it in practice.

    Override reason: the first-order rate is the table rate times its prudence margin, the
    sexes blended, products/pflegerentenversicherung/model.md:204
    """
    q = tar_mort_rate_blend(age(t), 0)
    if q >= 1.0:
        return 1.0
    return min(1.0, mort_actv_load_first() * q)


def tar_mort_rate_care(x, g):
    """The first-order in-care death rate at *Pflegegrad* ``g`` and attained age ``x``.

    ``mort_care_load_first x [ mix q_{g,M}(x) + (1 - mix) q_{g,F}(x) ]``, the margin on the
    unisex blend of the grade's table rates, capped at 1, and 1 where the blend is 1, at the
    tables' closing age 109.  The margin stands on the grade's own table and not on the
    margined active rate, which is what keeps the two mortality margins from compounding:
    the active margin lengthens the pre-claim period and the in-care margin lengthens the
    annuity, and they are separate prudence statements about separate risks.
    ``mort_care_load_first = 0.85`` lowers in-care mortality, which lengthens the annuity —
    prudent in the direction that costs money here, and the opposite of what an annuity
    table would do.

    Keyed by age, not by month: every input depends on ``x`` and ``g`` alone, so it is
    evaluated once per age and grade; :func:`tar_p_pg` reads it at the attained age.
    """
    q = tar_mort_rate_blend(x, g)
    if q >= 1.0:
        return 1.0
    return min(1.0, mort_care_load_first() * q)


def tar_inc_rate(x):
    """The first-order incidence rate: blended across the sexes, margined, capped.

    ``min(inc_load_first x inc_table_factor x [ mix i_M(x) + (1 - mix) i_F(x) ], inc_cap)``,
    the generation's factor on the table before the margin and the cap, 1 in every generation
    without a row of its own. Where :func:`mort_tariff_unisex` is 0 the blend is replaced by
    the table rate of the insured's own sex, ``i_<sex>(x)``, and the margin, the factor and the
    cap stand as they are.
    ``inc_load_first = 1.25`` is prudence in the obvious direction — more claims — and it is the margin the whole
    product's basis risk sits behind: DAV 2008 P was built on the superseded *Pflegestufen*
    and the 2017 reform widened the insured population, and no margin is a substitute for
    that.  The cap binds only at the very oldest ages, where the exponential proxy would
    otherwise exceed the survival it is applied to.

    Keyed by attained age ``x``, not by month: the *Wartezeit* gate, which does depend on
    the month, is applied by :func:`tar_p_act`, which reads this at ``age(t)``.
    """
    margin = inc_load_first()
    cap = inc_cap()
    factor = inc_table_factor()
    table = data.incidence_table_dict_of(                            # noqa: F821
        table_generation(data.incidence_table_generations()))        # noqa: F821
    if not mort_tariff_unisex():                                     # noqa: F821
        i_own = float(table["inc_rate"][(sex(), x)])                 # noqa: F821
        return min(margin * factor * i_own, cap)
    i_m = float(table["inc_rate"][("M", x)])
    i_f = float(table["inc_rate"][("F", x)])
    return min(margin * factor * unisex_blend(i_m, i_f), cap)


def tar_det_rate(g):
    """The first-order deterioration rate: ``det_load_first x det_rate(g)``, capped below 1.

    ``det_load_first = 1.15`` moves lives faster into the higher-paying grades, which is
    prudence on a schedule whose top steps pay most.  Keyed by the grade alone, since
    neither factor depends on the age or the month.
    """
    return min(1.0 - param("rate_cap_eps"), det_load_first() * det_rate(g))       # noqa: F821


def tar_rec_rate(x, g):
    """The first-order recovery rate at attained age ``x``: ``recov_load_first x rec_rate(x, g)``.

    ``recov_load_first = 0.80`` produces **fewer** recoveries and so longer spells in payment,
    which is the prudent direction for a benefit that stops on recovery.  Keyed by age and
    grade, like :func:`rec_rate`.
    """
    return recov_load_first() * rec_rate(x, g)


def tar_p_act(t):
    """The first-order active-state month transitions, as ``(stay, death, care)``.

    The same constant-force, proportional-allocation step as :func:`p_act_age`, on the
    first-order rates and with the *Wartezeit* gate applied to the incidence force.
    Returned as one tuple rather than three cells because the tariff
    ledgers are an internal engine: they have no reader outside :func:`premium_mth_pp` and
    :func:`check_prem_equiv`, and splitting them would triple the pricing engine's surface
    for no gain.
    """
    mu_a = -math.log(1.0 - min(mort_rate_tariff(t, "prem"), 1.0 - param("rate_cap_eps")))       # noqa: F821
    if contract_duration_mth(t) < wartezeit_m() or age(t) >= omega_age() - 1:  # noqa: F821
        mu_i = 0.0
    else:
        mu_i = -math.log(1.0 - min(tar_inc_rate(age(t)),             # noqa: F821
                                   1.0 - param("rate_cap_eps")))       # noqa: F821
    total = mu_a + mu_i
    stay = math.exp(-total / 12.0)                                   # noqa: F821
    return (stay, mu_a / total * (1.0 - stay), mu_i / total * (1.0 - stay))


def tar_p_pg(x, g):
    """The first-order grade-``g`` month transitions, as ``(stay, death, worse, better)``.

    The same allocation as :func:`p_pg_age`, on the first-order rates.
    The four components sum to exactly 1 by construction, which is what makes the tariff
    ledgers a closed system and :func:`check_prem_equiv` a real identity.

    Keyed by age, not by month: every rate it reads depends on ``x`` and ``g`` alone, so
    the transitions are evaluated once per age and grade; the tariff ledgers, which run
    by month, read them at ``age(t)``.
    """
    mu_g = -math.log(1.0 - min(tar_mort_rate_care(x, g),             # noqa: F821
                               1.0 - param("rate_cap_eps")))         # noqa: F821
    if x >= omega_age() - 1:
        mu_d = 0.0
        mu_r = 0.0
    else:
        q_d = tar_det_rate(g)
        q_r = tar_rec_rate(x, g)
        mu_d = -math.log(1.0 - q_d) if q_d > 0.0 else 0.0            # noqa: F821
        mu_r = -math.log(1.0 - q_r) if q_r > 0.0 else 0.0            # noqa: F821
    total = mu_g + mu_d + mu_r
    stay = math.exp(-total / 12.0)                                   # noqa: F821
    rest = 1.0 - stay
    return (stay, mu_g / total * rest, mu_d / total * rest, mu_r / total * rest)


def tar_ledger(t):
    """The first-order ledgers at the start of month ``t``, as one state.

    ``(act, pg, esc, karenz)``: :func:`tar_pols_act`, :func:`tar_pols_pg` and
    :func:`tar_esc_pg` for ``g = 1 .. 5`` and :func:`tar_pols_karenz` for ``g = 1 .. 5``
    and ``z = 1 .. karenz_m()``, rolled forward from the state at ``t - 1`` by the
    recursions those cells state, with the same operations in the same order: the month's
    entrants and graduations (:func:`tar_pols_grad`) are formed inline from the previous
    state.  One evaluation per month instead of one per month, grade and clock; the
    published cells read their component.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    k = karenz_m()
    if t <= 0:
        zero = (0.0,) * n
        return (1.0, zero, zero, tuple((0.0,) * k for g in range(1, n + 1)))
    act0, pg0, esc0, kar0 = tar_ledger(t - 1)
    x = age(t - 1)
    p = tuple(tar_p_pg(x, g) for g in range(1, n + 1))
    pa = tar_p_act(t - 1)
    if k <= 0:
        grad = tuple(act0 * pa[2] * inc_share(g) for g in range(1, n + 1))
        kar = kar0
    else:
        grad = []
        kar = []
        for g in range(1, n + 1):
            total = 0.0
            for h in range(max(1, g - 1), min(n, g + 1) + 1):
                w = kar0[h - 1][k - 1]
                if w == 0.0:
                    continue
                if h == g:
                    total += w * p[h - 1][0]
                elif g == h + 1:
                    total += w * p[h - 1][2]
                else:
                    total += w * p[h - 1][3]
            grad.append(total)
            row = [act0 * pa[2] * inc_share(g)]
            for z in range(2, k + 1):
                total = 0.0
                for h in range(max(1, g - 1), min(n, g + 1) + 1):
                    w = kar0[h - 1][z - 2]
                    if w == 0.0:
                        continue
                    if h == g:
                        total += w * p[h - 1][0]
                    elif g == h + 1:
                        total += w * p[h - 1][2]
                    else:
                        total += w * p[h - 1][3]
                row.append(total)
            kar.append(tuple(row))
        kar = tuple(kar)
    reactiv = pg0[0]
    for z in range(1, k + 1):
        reactiv += kar0[0][z - 1]
    act = act0 * pa[0] + reactiv * p[0][3]
    factor = (1.0 + annuity_esc_rate()) ** (1.0 / 12.0)
    pg = []
    esc = []
    for g in range(1, n + 1):
        total = pg0[g - 1] * p[g - 1][0] + grad[g - 1]
        carried = esc0[g - 1] * p[g - 1][0]
        if g > 1:
            total += pg0[g - 2] * p[g - 2][2]
            carried += esc0[g - 2] * p[g - 2][2]
        if g < n:
            total += pg0[g] * p[g][3]
            carried += esc0[g] * p[g][3]
        pg.append(total)
        esc.append(factor * carried + grad[g - 1])
    return (act, tuple(pg), tuple(esc), kar)


def tar_pols_act(t):
    """The first-order active ledger, from one policy at issue.

    Seeded at ``t = 0`` with 1.0 whatever the model point's ``claim_status`` is, because the
    premium is struck **at issue on an active life** — an in-force point that supplies its
    own premium never reaches this engine at all — and rolled forward with **no lapse**.
    The absence of lapse is both German first-order practice and what keeps the model
    acyclic: a pricing quantity must not depend on a behavioural assumption that depends on
    the path that depends on the premium.
    """
    return tar_ledger(t)[0]


def tar_pols_karenz(t, g, z):
    """The first-order *Karenz* ledger, empty unless ``karenz_m() > 0``.

    Present so that the tariff basis prices the benefit the contract actually pays: a
    *Karenzzeit* removes a material share of claims, more than its length suggests, and
    omitting it from the pricing basis would load the premium with a benefit the contract
    does not provide.
    """
    k = karenz_m()
    if k <= 0 or z < 1 or z > k or t <= 0:
        return 0.0
    return tar_ledger(t)[3][g - 1][z - 1]


def tar_pols_grad(t, g):
    """First-order graduations into *Pflegegrad* ``g``; the entrants themselves when K = 0."""
    n = data.pflegegrad_count()                                      # noqa: F821
    state = tar_ledger(t)
    k = karenz_m()
    if k <= 0:
        return state[0] * tar_p_act(t)[2] * inc_share(g)
    total = 0.0
    for h in range(max(1, g - 1), min(n, g + 1) + 1):
        w = state[3][h - 1][k - 1]
        if w == 0.0:
            continue
        p = tar_p_pg(age(t), h)
        if h == g:
            total += w * p[0]
        elif g == h + 1:
            total += w * p[2]
        else:
            total += w * p[3]
    return total


def tar_pols_pg(t, g):
    """The first-order paying ledger at *Pflegegrad* ``g``."""
    return tar_ledger(t)[1][g - 1]


def tar_esc_pg(t, g):
    """The first-order **escalation** ledger, the one the tariff annuity is valued on.

    Identical in construction to :func:`esc_pg`, so a contract sold with a
    *Leistungsdynamik* is priced with one.  With the dynamic off it equals
    :func:`tar_pols_pg` at every ``t`` and ``g``.
    """
    return tar_ledger(t)[2][g - 1]


def tar_pols_if(t):
    """The first-order in-force count: active, deferred and paying together."""
    n = data.pflegegrad_count()                                      # noqa: F821
    state = tar_ledger(t)
    total = state[0]
    for g in range(1, n + 1):
        total += state[1][g - 1]
        for z in range(1, karenz_m() + 1):
            total += state[3][g - 1][z - 1]
    return total


def tar_pols_prem(t):
    """The first-order premium-paying units: in-term, less the waived paying grades.

    The waiver enters the **price**, not only the projection.  On a level-premium contract
    issued at 45 and claiming at 82 it removes the remaining premium stream for the whole
    of the paying period — of the order of four years of premium, the same order as one
    year of benefit — and that cost sits inside the level premium.  It is one of the
    reasons a *Pflegerente* is dearer than a *Pflegetagegeld* of nominally equal benefit.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    if age(t) >= prem_end_age():
        return 0.0
    total = tar_pols_if(t)
    for g in range(1, n + 1):
        if waiver_flag(g):
            total -= tar_ledger(t)[1][g - 1]
    return total


def tar_pols_death(t):
    """First-order deaths in month ``t``, from every state.

    Read only by the *Beitragsrückgewähr* leg of the equivalence: a death benefit written
    into a *Pflegerente* is a death cover and has to be priced as one.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    state = tar_ledger(t)
    total = state[0] * tar_p_act(t)[1]
    for g in range(1, n + 1):
        in_grade = state[1][g - 1]
        for z in range(1, karenz_m() + 1):
            in_grade += state[3][g - 1][z - 1]
        total += in_grade * tar_p_pg(age(t), g)[1]
    return total


def tariff_benefit_pv(purpose):
    """A: the expected present value of the *Pflegerente* on the first-order basis.

    ``sum_t v**t R sum_g pi_g tar_esc_pg(t, g)``, discounted at the interest of ``purpose``,
    the *Rechnungszins* where the purpose has no rate of its own.  On
    the anchor cell it is the whole of the benefit side: with no *Beitragsrückgewähr* and no
    survival benefit, this annuity is the only thing the contract ever pays.

    Override reason: the benefit is a *Pflegerente* by care grade on the multi-state tariff
    ledger, monthly, not a death or survival benefit,
    products/pflegerentenversicherung/technical-notes.md:841
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    total = 0.0
    for t in range(proj_len()):
        row = 0.0
        for g in range(1, n + 1):
            pct = benefit_pct(g)
            if pct > 0.0:
                row += pct * tar_ledger(t)[2][g - 1]
        if row:
            total += disc_factor_mth(t, purpose) * rente_mth() * row
    return total


def tariff_annuity(purpose):
    """U: the expected present value of the premium stream **in units of P**.

    ``sum_{t : prem_due_tariff(t)} v**t m tar_pols_prem(t)``, discounted at the interest of
    ``purpose``.  Dividing the benefit and expense
    values by this is what strikes the level premium, so it is the annuity factor of the
    equivalence and the quantity a reader recomputes to check the premium by hand.

    Override reason: the premium is monthly, so the annuity sums the premium months on the
    multi-state tariff ledger ``tar_pols_prem`` in units of the monthly premium, not an
    annual annuity-due, products/pflegerentenversicherung/technical-notes.md:842
    """
    mult = 1 if prem_form() == "single" else prem_cycle()
    total = 0.0
    for t in range(proj_len()):
        if prem_due_tariff(t):
            total += disc_factor_mth(t, purpose) * mult * tar_pols_prem(t)
    return total


def epv_admin():
    """G: the expected present value of the per-policy administration cost, first order."""
    admin_pp = param_basis("prem", "load_admin_pp_mth")              # noqa: F821
    total = 0.0
    for t in range(proj_len()):
        total += disc_factor_mth(t, "prem") * admin_pp * inflation_factor(t) * tar_pols_if(t)
    return total


def epv_claim_expense():
    """C: the expected present value of the per-annuity-payment claims cost, first order."""
    n = data.pflegegrad_count()                                      # noqa: F821
    per_payment = param_basis("prem", "load_claim_pp_inst")          # noqa: F821
    total = 0.0
    for t in range(proj_len()):
        row = 0.0
        for g in range(1, n + 1):
            if benefit_pct(g) > 0.0:
                row += tar_ledger(t)[1][g - 1]
        if row:
            total += disc_factor_mth(t, "prem") * per_payment * inflation_factor(t) * row
    return total


def premium_mth_pp():
    """P: the level monthly gross *Beitrag* per policy.

    Where ``premium_mth`` is positive on the model point, that is the premium and this
    cells returns it unchanged.  Where it is ``0.0``, the premium is struck by equivalence
    on the **first-order** bases at the *Rechnungszins*:

        P U = A + P D1 + P a1 + beta P U + G + C

    where ``A`` is :func:`tariff_benefit_pv`, ``U`` :func:`tariff_annuity`, ``G``
    :func:`epv_admin`, ``C`` :func:`epv_claim_expense`, ``beta`` the premium-related
    administration percentage, ``a1`` the *Zillmerung* allowance in units of ``P`` and
    ``D1`` the *Beitragsrückgewähr* value in units of ``P``.  Everything that scales with
    ``P`` is linear in it, so the equation solves in closed form,

        P = (A + G + C) / [ U (1 - beta) - D1 - a1 ]

    and for the *Einmalbeitrag* ``U = 1``, so the same expression gives the
    *Einmalbeitrag* directly.

    The *Risikozuschlag* multiplies the **gross** premium and never the benefit, so
    :func:`claims` is invariant to it.  It is applied here, after the equivalence, which
    means the *Beitragssumme* an extra-risk contract's *Zillmerung* is charged on is the
    rated premium's — the amount the policyholder actually contracts to pay.

    There is **no published German rate card for this product to reproduce**, so this is a
    computed quantity rather than a reproduced one, and the technical notes sanity-check its
    level against an argued band rather than against a citation.

    The equivalence reads the costs of the premium's set, ``param_basis("prem", ...)``,
    and discounts at its interest.

    Where the denominator is not above 0 no premium closes the equivalence and the cell raises
    a ``ValueError``.
    """
    if premium_mth() > 0.0:
        return premium_mth()
    acq_load = alpha_rate("prem")
    admin_pct = param_basis("prem", "load_admin_prem_inst")          # noqa: F821
    if prem_form() == "single":
        a1 = acq_load
    else:
        cap = param("beitragssumme_cap_age")                         # noqa: F821
        years = max(0, min(prem_end_age(), cap) - issue_age())
        a1 = acq_load * 12.0 * years
    d1 = 0.0
    if beitragsrueckgewaehr():
        for t in range(proj_len()):
            d1 += disc_factor_mth(t, "prem") * prem_units_at(t) * tar_pols_death(t)
    numerator = tariff_benefit_pv("prem") + epv_admin() + epv_claim_expense()
    denominator = tariff_annuity("prem") * (1.0 - admin_pct) - d1 - a1
    if denominator <= 0.0:
        raise ValueError(
            "no equivalence premium: the premium annuity net of the loadings and of the refund "
            "of premiums on death is %.6g units, not above 0" % denominator)
    return rating_factor() * numerator / denominator


def prem_units_at(t):
    """The number of premium **units of P** payable to date on an uninterrupted path.

    ``prem_cum_max_pp(t) / P`` written without ``P``, so the *Beitragsrückgewähr* leg of the
    equivalence can be assembled before the premium it would otherwise depend on is known.
    Breaking that circularity is the only reason this cells exists.
    """
    if prem_form() == "single":
        return 1.0 if t >= 0 else 0.0
    m = prem_cycle()
    last = min(t, 12 * (prem_end_age() - issue_age()) - 1)
    if last < 0:
        return 0.0
    return float(m * (last // m + 1))


def check_net_cf_resid(t):
    """The cash flow statement's residual in month ``t`` — the library's first ruling.

    ``net_cf(t)`` less its reconstruction from the statement's own **published parts**:
    ``premiums - claims_annuity - claims_lapse - claims_death - expenses - claim_expenses``,
    every one of them a column of :func:`result_cf`.  Zero everywhere.

    It is zero by construction while :func:`net_cf` subtracts ``claims(t)``, and that is the
    point: the residual re-derives the headline number from the three ``claims`` **kinds**
    separately rather than from their subtotal, so a benefit that stops being included in
    ``claims(t)``, or a column added to the frame without being subtracted, fails here
    instead of silently changing the answer.  Every model in this library publishes this
    cells and its no-argument companion, so that no model's headline number is the one
    quantity nothing checks.

    The riders' premiums are in ``premiums``, the back payment of a deferral, the column
    ``prem_deferred_cf``, is added beside them, and their benefits, the column ``claims_rider``,
    are subtracted where they are not 0, and so is the column ``claims_lump_sum``.

    Override reason: rebuilt from the cells of the three claim kinds and the claims-handling
    cost, products/pflegerentenversicherung/model.md:292
    """
    rebuilt = (premiums(t) + prem_deferred_cf(t)
               - claims(t, "ANNUITY")
               - claims(t, "LAPSE")
               - claims(t, "DEATH")
               - expenses(t)
               - claim_expenses(t))
    benefit = claims_rider(t)                                        # noqa: F821
    if benefit != 0.0:
        rebuilt = rebuilt - benefit
    lump = claims_lump_sum(t)                                        # noqa: F821
    if lump != 0.0:
        rebuilt = rebuilt - lump
    return net_cf(t) - rebuilt


def check_net_cf_scale(t):
    """The scale of :func:`check_net_cf`'s tolerance: the book's monthly annuity, at least 1.

    :func:`check_net_cf` is true when the cash flow statement reconciles in every projected
    month.

    No argument, one bool over all ``t``, the library-wide shape;
    :func:`check_net_cf_resid` gives the signed residual of the month that failed.

    Override reason: the statement is checked relative to the policy count times the monthly
    Pflegerente, products/pflegerentenversicherung/technical-notes.md:914
    """
    return max(pols_if_init() * max(rente_mth(), 1.0), 1.0)            # noqa: F821


def check_pols_roll_fwd_resid(t):
    """The in-force roll-forward residual in month ``t``; zero everywhere.

    ``pols_if(t+1) - [ pols_if(t) - pols_death(t) - pols_lapse(t) ]``.  It says that lives
    leave the in-force population **only** by death or surrender, and that every
    *Pflegegrad* transition — entry into care, deterioration, *Herabstufung*,
    *Reaktivierung*, graduation out of the *Karenz* ledger — is internal to it.

    That is a strong statement about a nine-state ledger and it is not trivially true: the
    three ledgers are rolled forward independently, and a life double-counted between them,
    or lost between the *Karenz* ledger and the paying one, or lapsed out of a paying grade,
    leaves a residual here.  What it does **not** catch is a life leaving the system
    altogether, which is why :func:`check_states` is published beside it.
    """
    return pols_if(t + 1) - (pols_if(t) - pols_death(t) - pols_lapse(t))


def check_pols_roll_fwd():
    """True when the in-force roll-forward closes in every projected month."""
    tol = roll_fwd_tol()
    scale = max(pols_if_init(), 1.0)
    return all(abs(check_pols_roll_fwd_resid(t)) <= tol * scale
               for t in range(t_start(), proj_len()))


def check_states_resid(t):
    """The state-partition residual at the start of month ``t``; zero everywhere.

    ``pols_act + sum_{g,z} pols_karenz + sum_g pols_pg + pols_dead_cum + pols_lapse_cum``
    less ``pols_if_init()``.  The three live ledgers and the two absorbing counts partition
    the initial cohort at **every** ``t``, and the identity is assembled by direct summation
    over the ledgers, with no reference to the recursion that produced any of them.

    That independence is what makes it more than the telescope of
    :func:`check_pols_roll_fwd`.  It catches a wrong seeding of an in-force model point, a
    life counted in two grades at once, an entrant into care who never leaves the active
    ledger, and a *Karenz* cohort that graduates twice.  Because every death table closes with
    a rate of 1 at the limiting age, it also closes at the far end: the decrements account for the
    whole policy rather than leaving a truncation residue.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    state = pols_ledger(t)
    total = state[0] + pols_dead_cum(t) + pols_lapse_cum(t)
    for g in range(1, n + 1):
        total += state[1][g - 1]
        for z in range(1, karenz_m() + 1):
            total += state[3][g - 1][z - 1]
    return total - pols_if_init()


def check_states():
    """True when the ledgers and the absorbed counts partition the cohort at every month."""
    tol = roll_fwd_tol()
    scale = max(pols_if_init(), 1.0)
    return all(abs(check_states_resid(t)) <= tol * scale
               for t in range(t_start(), proj_len()))


def check_waiver_resid(t):
    """The *Beitragsbefreiung* split residual in month ``t``; zero everywhere.

    ``pols_prem(t) + pols_waived(t) - pols_in_term(t)``.  The waiver **splits** the in-term
    population: it neither loses a policy nor creates one, and a life that stops paying is a
    life that started being paid.

    It is arithmetically trivial while :func:`pols_prem` is a difference, and it is
    published anyway because the failure it guards is not a slip in the subtraction but a
    disagreement about who belongs on each side — a *Karenz* life counted as waived, a
    grade-1 life waived on the ``delib_std`` grid, a waiver that never revives on a
    *Herabstufung*.  Each of those changes ``pols_waived`` and ``pols_prem`` in ways that
    still sum correctly, so the check is read together with the tests that assert the
    membership itself.
    """
    return pols_prem(t) + pols_waived(t) - pols_in_term(t)


def check_waiver():
    """True when the waiver splits the in-term population in every projected month."""
    tol = roll_fwd_tol()
    scale = max(pols_if_init(), 1.0)
    return all(abs(check_waiver_resid(t)) <= tol * scale
               for t in range(t_start(), proj_len()))


def check_esc_ledger_resid(t):
    """The escalation-ledger residual in month ``t``; zero everywhere.

    With ``annuity_esc_rate = 0`` it is ``sum_g [ esc_pg(t, g) - pols_pg(t, g) ]``, which
    must be **exactly** zero: the two recursions are then identical and any difference is a
    coding divergence between them.  With a positive dynamic it is the sum of the *negative*
    parts of the same differences, which must be zero because an escalated ledger can never
    fall below the head count it escalates.

    The invariant matters because the annuity is weighted on ``esc_pg``.  If the escalation
    ledger drifted below the population — an entrant added at the wrong weight, a survivor
    escalated before rather than after the transition — the benefit would be understated and
    no total in the frame would look wrong.

    The value ledger :func:`rente_ledger` is held to the same, state by state, where it is not
    the head count (:func:`rente_ledger_neutral` false): the escalated weight of each grade
    against its insured weight as above, and the balance of the insured weights over the
    states, :func:`rente_balance_resid`, both added to the residual of the head count.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    state = pols_ledger(t)
    if annuity_esc_rate() == 0.0:
        resid = sum(state[2][g - 1] - state[1][g - 1] for g in range(1, n + 1))
    else:
        resid = sum(min(0.0, state[2][g - 1] - state[1][g - 1]) for g in range(1, n + 1))
    if rente_ledger_neutral():
        return resid
    value = rente_ledger(t)
    if annuity_esc_rate() == 0.0:
        resid += sum(value[2][g - 1] - value[1][g - 1] for g in range(1, n + 1))
    else:
        resid += sum(min(0.0, value[2][g - 1] - value[1][g - 1]) for g in range(1, n + 1))
    return resid + rente_balance_resid(t)


def rente_balance_resid(t):
    """The balance of the value ledger over month t; zero everywhere.

    The insured weights of :func:`rente_ledger` summed over the states at the start of month
    ``t + 1`` less those at the start of t, less the weights of the month's deaths from every
    state, of its surrenders from the active state and of the changes of month ``t + 1``
    (:func:`rente_act_factor`): every move between the states, the entry into care, the
    *Karenz* clock, the graduation, the change of grade and the reactivation, carries its
    weight from one state into another, so only deaths, surrenders and changes move the sum.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    k = karenz_m()
    now = rente_ledger(t)
    nxt = rente_ledger(t + 1)
    sums = []
    for state in (now, nxt):
        out = state[0]
        for g in range(1, n + 1):
            out += state[1][g - 1]
            for z in range(1, k + 1):
                out += state[3][g - 1][z - 1]
        sums.append(out)
    pa = p_act_age(age(t), contract_duration_mth(t) < wartezeit_m())  # noqa: F821
    deaths = now[0] * pa[1]
    for g in range(1, n + 1):
        in_grade = now[1][g - 1]
        for z in range(1, k + 1):
            in_grade += now[3][g - 1][z - 1]
        deaths += in_grade * p_pg_age(age(t), g)[1]
    back = now[1][0]
    for z in range(1, k + 1):
        back += now[3][0][z - 1]
    lapses = (now[0] * pa[0] + back * p_pg_age(age(t), 1)[3]) * lapse_rate_mth(t)  # noqa: F821
    changed = nxt[0] - rente_roll(t + 1)[0]
    return sums[1] - (sums[0] - deaths - lapses + changed)


def check_esc_ledger():
    """True when the escalation ledger dominates the head count in every projected month."""
    tol = roll_fwd_tol()
    scale = max(pols_if_init(), 1.0)
    return all(abs(check_esc_ledger_resid(t)) <= tol * scale
               for t in range(t_start(), proj_len()))


def check_prem_equiv_resid(t):
    """The discounted first-order imbalance of month ``t``; its **sum** over ``t`` is zero.

    ``v**t [ premium - benefit - expense ]`` on the tariff ledgers: the premium leg is
    ``P m tar_pols_prem(t)`` on due months, the benefit leg the *Pflegerente* valued on
    ``tar_esc_pg`` plus the *Beitragsrückgewähr* where the option is on, and the expense leg
    the *Zillmerung* allowance at ``t = 0``, the per-policy administration, the
    premium-related administration and the claims cost.  The allowance reads
    :func:`alpha_rate`, the same rate the expenses read, so for an *Einmalbeitrag* it is
    the 3 % of the premium of ``acq_single_prem_rate``.

    It is **not** a tautology.  The premium level comes from the closed form in
    :func:`premium_mth_pp`, but both legs here are re-assembled month by month from the
    ledgers, so substituting a best-estimate rate into one leg, dropping the *Zillmerung*
    term, forgetting the waiver in ``tar_pols_prem`` or valuing the annuity on
    ``tar_pols_pg`` instead of ``tar_esc_pg`` all make the sum miss zero.

    Individual months are large and of both signs — the early ones strongly positive, the
    late ones strongly negative — so only the **sum** is an identity.  Where the model point
    supplies its own *Beitrag* no equivalence was struck, and the residual is zero by
    construction: an equivalence that was never struck cannot be checked.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    if premium_mth() > 0.0:
        return 0.0
    p0 = premium_mth_pp() / rating_factor()
    single = prem_form() == "single"
    mult = 1 if single else prem_cycle()
    admin_pct = param_basis("prem", "load_admin_prem_inst")          # noqa: F821
    admin_pp = param_basis("prem", "load_admin_pp_mth")              # noqa: F821
    per_payment = param_basis("prem", "load_claim_pp_inst")          # noqa: F821
    acq_load = alpha_rate("prem")

    prem_leg =p0 * mult * tar_pols_prem(t) if prem_due_tariff(t) else 0.0

    state = tar_ledger(t)
    ben_leg = 0.0
    paying = 0.0
    for g in range(1, n + 1):
        pct = benefit_pct(g)
        if pct > 0.0:
            ben_leg += pct * state[2][g - 1]
            paying += state[1][g - 1]
    ben_leg = rente_mth() * ben_leg
    if beitragsrueckgewaehr():
        ben_leg += p0 * prem_units_at(t) * tar_pols_death(t)

    exp_leg = (admin_pp * inflation_factor(t) * tar_pols_if(t)
               + per_payment * inflation_factor(t) * paying
               + admin_pct * prem_leg)
    if t == 0:
        if single:
            exp_leg += p0 * acq_load
        else:
            cap = param("beitragssumme_cap_age")                     # noqa: F821
            years = max(0, min(prem_end_age(), cap) - issue_age())
            exp_leg += p0 * acq_load * 12.0 * years

    return disc_factor_mth(t, "prem") * (prem_leg - ben_leg - exp_leg)


def check_prem_equiv():
    """True when the gross premium closes the first-order equivalence.

    The sum of :func:`check_prem_equiv_resid` over the whole tariff horizon, against a
    tolerance scaled by ``P U`` — the size of the premium leg — because the residual is a
    difference of two large discounted values and an absolute tolerance on it would be a
    statement about the contract's size rather than about the equivalence.
    """
    tol = roll_fwd_tol()
    if premium_mth() > 0.0:
        return True
    scale = max(premium_mth_pp() / rating_factor() * tariff_annuity("prem"), 1.0)
    total = sum(check_prem_equiv_resid(t) for t in range(proj_len()))
    return abs(total) <= tol * scale


def prem_waived(t):
    """The premiums waived in month t, a memo item; 0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.
    """
    return 0.0


# --- the reserve of the first order ---

def res_prem_net_pp():
    """The reserve premium (*Reserveprämie*) per instalment unit: the net premium of the
    tariff on the bases of the reserve, the core's ``prem_net_level_pp("res")``.

    :func:`tariff_benefit_pv` over :func:`tariff_annuity` at the interest of the purpose
    ``res``, on the first-order ledgers of the pricing run: the value of the *Pflegerente* of
    a life active at inception over the value of its premium in units of the monthly
    premium; no costs, no *Zillmerung*, no *Risikozuschlag* and no *Beitragsrückgewähr*
    enter it.  Each month the tariff's schedule lets a premium fall due,
    :func:`prem_due_tariff`, a life that pays is charged it times ``prem_cycle()`` (once for
    the *Einmalbeitrag*), as the equivalence takes the premium, so that the reserve of an
    active life at conclusion is 0.
    """
    return prem_net_level_pp("res")                                  # noqa: F821


def res_terms():
    """The terms of the months ``0 .. proj_len() - 1`` that the reserve's recursion reads,
    each an array indexed by the month (and by the grade, element ``g - 1``).

    ``(act_stay, act_care, stay, worse, better, prem, annuity)``: the first-order
    transitions of an active life over the month, :func:`tar_p_act` (it stays active or
    enters care, the *Wartezeit* gating the entry), and of a life in grade g, :func:`tar_p_pg`
    at ``age(t)`` (it stays, deteriorates to g + 1, or recovers to g - 1, out of grade 1 to the
    active lives), death the rest; the instalment units a paying life is charged at the start
    of the month, ``prem_cycle()`` (1 for the *Einmalbeitrag*) where :func:`prem_due_tariff`
    holds and 0.0 elsewhere; and the *Pflegerente* per 1 of the escalation weight paid at the
    start of the month in grade g, ``rente_mth() x benefit_pct(g)``.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    mult = 1 if prem_form() == "single" else prem_cycle()            # noqa: F821
    months = range(proj_len())                                       # noqa: F821
    act = [tar_p_act(t) for t in months]
    grade = [[tar_p_pg(age(t), g) for g in range(1, n + 1)] for t in months]  # noqa: F821
    rente = [rente_mth() * benefit_pct(g) for g in range(1, n + 1)]
    return (np.array([a[0] for a in act]), np.array([a[2] for a in act]),   # noqa: F821
            np.array([[p[0] for p in row] for row in grade]),        # noqa: F821
            np.array([[p[2] for p in row] for row in grade]),        # noqa: F821
            np.array([[p[3] for p in row] for row in grade]),        # noqa: F821
            np.array([float(mult) if prem_due_tariff(t) else 0.0 for t in months]),  # noqa: F821
            np.array([rente for t in months]))                       # noqa: F821


def res_sweep(rate, window):
    """The reserve per life of each state of the contract as it pays, the basis ``contract``
    of :func:`res_sweep_on`."""
    return res_sweep_on("contract", rate, window)


def res_sweep_on(basis, rate, window):
    """The reserve per life of each state on the first-order bases, by a coupled recursion
    over the states from the end of the frame back: ``(active, karenz, paying, weight)``.

    The states of the tariff's ledgers (:func:`tar_ledger`): an active life; a life in the
    *Karenz* ledger of grade g at its clock z, an array ``[g - 1, z - 1]``; and a life in the
    paying ledger of grade g, its value per life (its premium where the grade is not
    waived, :func:`waiver_flag`, and its return to the active lives) apart from its value per
    1 of the escalation weight of :func:`tar_esc_pg` (the *Pflegerente* with its
    *Leistungsdynamik*, ``(1 + annuity_esc_rate()) ** (1 / 12)`` a month), an array each
    ``[g - 1]``.  The value at the start of month t, before its payments, is the month's
    payments (the *Pflegerente*, less :func:`res_prem_net_pp` times the instalment units
    where a life pays, :func:`res_terms`) and the value of the states at the start of t + 1
    the month's transitions lead to, discounted at ``v = (1 + rate) ** (-1 / 12)``: the
    entry into care into the *Karenz* ledger at clock 1 split by :func:`inc_share` (with no
    *Karenzzeit* into the paying ledger at weight 1), each month of the *Karenz* clock to the
    next and the last into the paying ledger at weight 1, deterioration, recovery and, out
    of grade 1, the reactivation to the active lives; no lapse, no costs.

    ``window`` 0: the values at every month ``t_start() .. proj_len()``, each array indexed by
    ``t - t_start()`` first, 0.0 at ``proj_len()``; ``window`` above 0, the
    *Zinszusatzreserve*: for every month t of the frame the values at t of the flows of the
    ``window`` months from t on at ``rate`` and, at their end, the values there at the
    interest of the reserve, ``res_sweep(int_rate("res"), 0)``, each array indexed by
    ``t - t_start()``; a window that reaches past the frame ends there.  One loop over the
    months, every month of the frame at once where there is a window.

    ``basis`` ``contract``: the contract as it pays, the reserve premium :func:`res_prem_net_pp`;
    ``rente``: the *Pflegerente* alone, no premium, the values per life of a life insured at
    :func:`rente_mth`, which are linear in its insured *Pflegerente*: the values of the
    benefits per 1 of the weight of :func:`rente_ledger`, the part of the contract's values
    that moves with the *Pflegerente* a state carries, and the reserve of a contract free of
    premium.
    """
    terms = res_terms()
    n = data.pflegegrad_count()                                      # noqa: F821
    k = karenz_m()                                                   # noqa: F821
    share = np.array([inc_share(g) for g in range(1, n + 1)])        # noqa: F821
    paying = np.array([0.0 if waiver_flag(g) else 1.0 for g in range(1, n + 1)])  # noqa: F821
    factor = (1.0 + annuity_esc_rate()) ** (1.0 / 12.0)              # noqa: F821
    prem_net = res_prem_net_pp() if basis == "contract" else 0.0
    v = (1.0 + rate) ** (-1.0 / 12)
    first, last = t_start(), proj_len()                              # noqa: F821
    if window:
        rows, steps = last - first, window
        terms = tuple(np.concatenate([x, np.zeros((window,) + x.shape[1:])])  # noqa: F821
                      for x in terms)
        plain = res_sweep_on(basis, int_rate("res"), 0)              # noqa: F821
        at = np.minimum(np.arange(first, last) + window, last) - first  # noqa: F821
        state = [x[at] for x in plain]
        base = np.arange(first, last)                                # noqa: F821
    else:
        rows, steps = 1, last - first
        state = [np.zeros(1), np.zeros((1, n, k)), np.zeros((1, n)),  # noqa: F821
                 np.zeros((1, n))]                                   # noqa: F821
        kept = [[x[0]] for x in state]
        base = np.array([first])                                     # noqa: F821
    zero = np.zeros((rows, 1))                                       # noqa: F821
    for j in range(steps - 1, -1, -1):
        m = base + j
        act_stay, act_care, stay, worse, better, prem, rente = (x[m] for x in terms)
        act1, kar1, pay1, wgt1 = state
        due = prem_net * prem
        enter = pay1 + wgt1
        if k:
            nxt = np.concatenate([kar1[:, :, 1:], enter[:, :, None]], axis=2)  # noqa: F821
            up = np.concatenate([nxt[:, 1:, :], np.zeros((rows, 1, k))], axis=1)  # noqa: F821
            down = np.concatenate([np.repeat(act1[:, None, None], k, axis=2),  # noqa: F821
                                   nxt[:, :-1, :]], axis=1)
            kar = -due[:, None, None] + v * (stay[:, :, None] * nxt
                                             + worse[:, :, None] * up
                                             + better[:, :, None] * down)
            onset = kar1[:, :, 0]
        else:
            kar = kar1
            onset = enter
        up = np.concatenate([pay1[:, 1:], zero], axis=1)             # noqa: F821
        down = np.concatenate([act1[:, None], pay1[:, :-1]], axis=1)  # noqa: F821
        pay = -due[:, None] * paying + v * (stay * pay1 + worse * up + better * down)
        up = np.concatenate([wgt1[:, 1:], zero], axis=1)             # noqa: F821
        down = np.concatenate([zero, wgt1[:, :-1]], axis=1)          # noqa: F821
        wgt = rente + v * factor * (stay * wgt1 + worse * up + better * down)
        act = -due + v * (act_stay * act1 + act_care * (onset * share).sum(axis=1))
        state = [act, kar, pay, wgt]
        if not window:
            for values, x in zip(kept, state):
                values.append(x[0])
    if window:
        return tuple(state)
    return tuple(np.array(values[::-1]) for values in kept)          # noqa: F821


def res_state_values(t, window):
    """The reserve per life of each state at the start of month t, before its payments,
    ``(active, karenz, paying, weight)`` as :func:`res_sweep`: at the interest of the
    reserve, and with ``window`` the *Zinszusatzreserve*'s, at the core's ``zzr_int_rate()``
    for the ``zzr_window_mth()`` months from t on and the interest of the reserve after them;
    the same reserve premium :func:`res_prem_net_pp` on both."""
    if window:
        values = res_sweep(zzr_int_rate(), zzr_window_mth())         # noqa: F821
    else:
        values = res_sweep(int_rate("res"), 0)                       # noqa: F821
    i = t - t_start()                                                # noqa: F821
    return (float(values[0][i]), values[1][i], values[2][i], values[3][i])


def res_rente_values(t, window):
    """The values per life of each state at the start of month t of the *Pflegerente* alone,
    no premium, as :func:`res_state_values`, on the basis ``rente`` of :func:`res_sweep_on`: per
    1 of the insured weight of :func:`rente_ledger` (the active lives, the *Karenz* ledger and
    the paying ledger per life) and per 1 of the escalated weight (``weight``)."""
    if window:
        values = res_sweep_on("rente", zzr_int_rate(), zzr_window_mth())  # noqa: F821
    else:
        values = res_sweep_on("rente", int_rate("res"), 0)            # noqa: F821
    i = t - t_start()                                                # noqa: F821
    return (float(values[0][i]), values[1][i], values[2][i], values[3][i])


def res_active_value(t, window):
    """The reserve per active life at the start of month t as the value ledger stands, at the
    interest of the reserve and with ``window`` at that of the *Zinszusatzreserve*.

    The value of an active life insured at :func:`rente_mth`, :func:`res_state_values`, and
    where the active lives carry another *Pflegerente* on average, the weight ``w`` of
    :func:`rente_ledger` per life of :func:`pols_ledger`, ``w - 1`` times the value of the
    *Pflegerente* per 1 of the weight, :func:`res_rente_values`, added: the reserve is linear
    in the insured *Pflegerente*.  Where :func:`rente_ledger_neutral` holds, or the active
    lives carry :func:`rente_mth` on average, the first value itself.  In a month free of
    premium (:func:`res_is_paid_up`) ``w`` times the value of the *Pflegerente* alone, no
    premium, 0.0 where no life is active.
    """
    values = res_state_values(t, window)[0]
    if rente_ledger_neutral():
        return values
    count = pols_ledger(t)[0]
    if res_is_paid_up(t):
        if count == 0.0:
            return 0.0
        return rente_ledger(t)[0] / count * res_rente_values(t, window)[0]
    if count == 0.0:
        return values
    weight = rente_ledger(t)[0] / count
    if weight == 1.0:
        return values
    return values + (weight - 1.0) * res_rente_values(t, window)[0]


def res_tariff_pp(t):
    """The reserve of an active life at the start of month t, before its payments.

    :func:`res_active_value`: the prospective value on the first-order bases of the tariff's
    ledgers of the *Pflegerente* of the care that may come, with its *Karenzzeit*, its grades,
    deterioration, recovery and reactivation, less the reserve premium
    :func:`res_prem_net_pp`, at the *Pflegerente* the active lives carry in the value ledger;
    0.0 outside the frame and before :func:`res_from_mth`.  The core's ``res_tariff`` weights
    it by :func:`res_pols`.

    Override reason: the reserve of Pflege's active lives is the value of a recursion of the
    product over the active lives, the Karenz ledger and the grades, whose lives return to
    the active lives, which the core's chain of death and survival does not carry, docs/core.md
    """
    if t < res_from_mth() or t >= proj_len():                        # noqa: F821
        return 0.0
    return res_active_value(t, False)


def res_pols(t):
    """The count the reserve of an active life is weighted by in month t, :func:`pols_act`.

    Override reason: :func:`res_tariff_pp` is the reserve of an active life; the lives in
    care have the reserve of their states, :func:`res_claim`, docs/core.md
    """
    return pols_act(t)


def res_claim_value(t, window):
    """The reserve of the lives in care at the start of month t, before its payments: on the
    values of :func:`res_state_values`, with ``window`` on those of the *Zinszusatzreserve*.

    Grade by grade, each life of the paying ledger, :func:`pols_pg`, times the reserve per
    life of its grade and its escalation weight, :func:`esc_pg`, times the reserve per 1 of
    the weight, then each life of the *Karenz* ledger, :func:`pols_karenz`, times the reserve
    of its grade and clock.

    Where the value ledger is not the head count (:func:`rente_ledger_neutral` false), the
    weights of :func:`rente_ledger` stand for :func:`esc_pg`, and a state whose insured weight
    differs from its lives adds the difference times the value of the *Pflegerente* per 1 of
    the weight, :func:`res_rente_values`: the premium is the lives', the *Pflegerente* the
    weights'.  In a month free of premium (:func:`res_is_paid_up`) every state is valued on
    its weights alone, no premium.
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    _act, kar, pay, wgt = res_state_values(t, window)
    state = pols_ledger(t)
    total = 0.0
    if not rente_ledger_neutral() and res_is_paid_up(t):
        value = rente_ledger(t)
        _ract, rkar, rpay, rwgt = res_rente_values(t, window)
        for g in range(1, n + 1):
            total += value[1][g - 1] * float(rpay[g - 1]) + value[2][g - 1] * float(rwgt[g - 1])
            for z in range(1, karenz_m() + 1):                       # noqa: F821
                total += value[3][g - 1][z - 1] * float(rkar[g - 1][z - 1])
        return total
    if rente_ledger_neutral():
        for g in range(1, n + 1):
            total += state[1][g - 1] * float(pay[g - 1]) + state[2][g - 1] * float(wgt[g - 1])
            for z in range(1, karenz_m() + 1):                       # noqa: F821
                total += state[3][g - 1][z - 1] * float(kar[g - 1][z - 1])
        return total
    value = rente_ledger(t)
    _ract, rkar, rpay, _rwgt = res_rente_values(t, window)
    for g in range(1, n + 1):
        total += state[1][g - 1] * float(pay[g - 1]) + value[2][g - 1] * float(wgt[g - 1])
        d = value[1][g - 1] - state[1][g - 1]
        if d != 0.0:
            total += d * float(rpay[g - 1])
        for z in range(1, karenz_m() + 1):                           # noqa: F821
            total += state[3][g - 1][z - 1] * float(kar[g - 1][z - 1])
            d = value[3][g - 1][z - 1] - state[3][g - 1][z - 1]
            if d != 0.0:
                total += d * float(rkar[g - 1][z - 1])
    return total


def res_claim(t):
    """The *Deckungsrückstellung* of the lives in care at month t: the reserve of the paying
    ledger and of the *Karenz* ledger, :func:`res_claim_value`, on the first-order bases of
    the reserve; 0.0 outside the frame and before :func:`res_from_mth`.

    A result column of the schema of the result tables, part of the core's ``res_tariff``
    beside the reserve of the active lives, :func:`res_active`.

    Override reason: Pflege keeps its lives in care in a ledger per grade, its Karenz ledger
    by the clock of the Karenzzeit and its escalation weights apart, each valued by the
    product's recursion of its reserve, docs/core.md
    """
    if t < res_from_mth() or t >= proj_len():                        # noqa: F821
        return 0.0
    return res_claim_value(t, False)


def res_active(t):
    """The reserve of the active lives at month t, with ``res_claim`` the split of ``res_tariff``.

    :func:`res_tariff_pp` times :func:`res_pols`, the reserve per active life times the
    active lives, 0.0 without reading the count where the reserve per life is 0.0, as the
    core's ``res_tariff`` takes it; a result column of the schema of the result tables, of
    this product class alone.
    """
    pp = res_tariff_pp(t)
    return 0.0 if pp == 0.0 else pp * res_pols(t)


def zzr_pp(t):
    """The *Zinszusatzreserve* of an active life at the start of month t (§ 5 Abs. 4 DeckRV).

    Where the *Referenzzins* lies below the interest of the reserve, the reserve of an active
    life at the *Referenzzins* for the next fifteen years and the interest of the reserve
    after them, ``res_state_values(t, True)``, less the reserve :func:`res_tariff_pp`; both on
    the same transitions and the same reserve premium, no lapse.  0.0 outside the frame,
    before :func:`res_from_mth`, and where the *Referenzzins* is not below the interest of the
    reserve, without reading the window.  The core's ``zzr`` weights it by :func:`res_pols`.

    Override reason: the reserve of Pflege's active lives is the value of the product's own
    recursion over its states, which the window of the Referenzzins reaches into, the Karenz
    ledger and the grades included, docs/core.md
    """
    if t < res_from_mth() or t >= proj_len():                        # noqa: F821
        return 0.0
    if not zzr_int_rate() < int_rate("res"):                         # noqa: F821
        return 0.0
    return res_active_value(t, True) - res_active_value(t, False)


def zzr_claim(t):
    """The *Zinszusatzreserve* of the lives in care at month t (§ 5 Abs. 4 DeckRV).

    ``res_claim_value(t, True) - res_claim_value(t, False)``: the reserve of the paying and
    the *Karenz* ledgers at the *Referenzzins* in the window less their reserve, where the
    *Referenzzins* lies below the interest of the reserve; 0.0 where it does not, without
    reading the window, and outside the frame.

    Override reason: Pflege values its lives in care in its ledgers by grade and Karenz clock,
    docs/core.md
    """
    if t < res_from_mth() or t >= proj_len():                        # noqa: F821
        return 0.0
    if not zzr_int_rate() < int_rate("res"):                         # noqa: F821
        return 0.0
    return res_claim_value(t, True) - res_claim_value(t, False)


# --- the surplus on the reserve ---

def surplus_int_base_pp(t):
    """The base of the interest surplus of month t: the *Deckungskapital* ``res_tariff(t)`` per
    policy in force, :func:`pols_if`; 0.0 where no policy is in force.

    Pflege's period of the surplus is the projection month ``t``.  The rate is the core's, 0;
    a rule gives it the rate of the month, an annual declared rate ``i`` read as
    ``(1 + i) ** (1 / 12) - 1``.

    Override reason: Pflege's interest surplus arises on its Deckungskapital, the reserve of its
    active lives and of its lives in care, by month, docs/core.md
    """
    pols = pols_if(t)
    if pols == 0.0:
        return 0.0
    return res_tariff(t) / pols                                      # noqa: F821


def res_risk_prem_pp(t):
    """The first-order risk premium of an active life in month t (*Risikobeitrag*).

    The month's reserve premium less its savings part on the reserve of an active life as the
    value ledger stands (:func:`res_active_value`, at the weight of month t on both sides):
    ``pi(t) + V(t) - v V(t + 1)``, ``v = (1 + int_rate("res")) ** (-1 / 12)``, which is the
    discounted sum at risk of the entry into care, the value of the state entered less the
    reserve, times its probability, less the reserve times the probability of death.  In a
    month free of premium the premium is 0.0 and the values those of the *Pflegerente* alone.
    0.0 outside the frame.
    """
    if t < t_start() or t >= proj_len():                             # noqa: F821
        return 0.0
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    now = res_state_values(t, False)[0]
    nxt = res_state_values(t + 1, False)[0]
    prem = res_prem_net_pp() * float(res_terms()[5][t])
    if rente_ledger_neutral():
        return prem + now - v * nxt
    count = pols_ledger(t)[0]
    weight = rente_ledger(t)[0] / count if count != 0.0 else 1.0
    unit_now = res_rente_values(t, False)[0]
    unit_nxt = res_rente_values(t + 1, False)[0]
    if res_is_paid_up(t):
        return weight * (unit_now - v * unit_nxt)
    return (prem + now + (weight - 1.0) * unit_now
            - v * (nxt + (weight - 1.0) * unit_nxt))


def surplus_risk_base_pp(t):
    """The base of the risk surplus of month t: the first-order risk premium of the active
    lives, :func:`res_risk_prem_pp` times :func:`pols_act`, per policy in force; 0.0 where no
    policy is in force.  The lives in care give the stream nothing.

    Override reason: Pflege's risk surplus arises on the first-order risk premium of its
    reserve, by month, docs/core.md
    """
    pols = pols_if(t)
    if pols == 0.0:
        return 0.0
    return res_risk_prem_pp(t) * pols_act(t) / pols


def surplus_cost_base_pp(t):
    """The base of the cost surplus of month t: the *Beitrag* instalment
    :func:`prem_charged_inst_pp` of the units that pay, :func:`pols_prem`, per policy in force;
    0.0 where no policy is in force.

    Override reason: Pflege's cost surplus arises on the premium the lives that pay are charged,
    by month, docs/core.md
    """
    pols = pols_if(t)
    if pols == 0.0:
        return 0.0
    return prem_charged_inst_pp(t) * pols_prem(t) / pols


def surplus_credit_pp(t):
    """The surplus per policy the use of the contract receives in month t: the core's
    ``surplus_total_pp(t)``, the three streams together, where it is not 0.0, else 0.0.

    The one cell every use reads; what a use buys with it (a *Bonusrente*, a
    *Beitragsverrechnung*, an account) and whether ``surplus_use`` ``none`` receives it is the
    rule's.  No cash flow and no check reads it.
    """
    total = surplus_total_pp(t)                                      # noqa: F821
    if total == 0.0:
        return 0.0
    return total


def result_cf_columns():
    """The columns of :func:`result_cf`, ``(label, cell)`` pairs in their order.

    The frame is the table of cash flows, indexed by policy month ``t``.

    Contiguous from :func:`t_start` to ``proj_len() - 1``.  ``pols_if`` is the
    **start**-of-month count, which is the weight applied to every cash flow on the same
    row, and its first value equals ``pols_if_init()`` exactly.  ``pols_act``,
    ``pols_care`` and ``pols_prem`` split it three ways for a reader following the
    projection: active, in care — deferred and paying together — and actually paying a
    *Beitrag*.

    ``claims_death`` is structurally zero unless ``beitragsrueckgewaehr`` is on, and
    ``claims_lapse`` is zero once the premium term has ended, both published rather than
    dropped so the product facts are stated instead of inferred.  ``net_cf`` is
    ``premiums`` plus the back payment of a deferral, ``prem_deferred_cf``, less the three
    ``claims`` columns, ``expenses`` and ``claim_expenses``; ``liability_cf`` is its negative.
    ``prem_deferred_cf`` is the last column, zero wherever no deferral stands.

    Behind the statement stand the result columns of the schema build, ``res_tariff``, ``zzr``,
    ``claims_partial``, ``claims_rider``, ``claims_annuity_bonus``, ``claims_lump_sum``,
    ``res_claim``, ``pols_paid_up``, ``prem_waived`` and ``res_active``, none of which enters
    ``net_cf`` or a check, but ``claims_rider``, the riders' benefits, which ``net_cf`` and
    ``check_net_cf_resid`` subtract where it is not 0.  ``res_tariff``, the *Deckungskapital*
    on the first-order bases, is ``res_active``, the reserve of the active lives, plus
    ``res_claim``, that of the lives in care; the others are zero in every month, since no
    formula computes them yet.

    Override reason: the statement carries the state counts and the paying count, its three
    claim kinds and the claims-handling cost, and no commission,
    products/pflegerentenversicherung/technical-notes.md:873-884
    """
    return (
        ("pols_if", pols_if),                                        # noqa: F821
        ("pols_act", pols_act),                                      # noqa: F821
        ("pols_care", pols_care),                                    # noqa: F821
        ("pols_prem", pols_prem),                                    # noqa: F821
        ("premiums", premiums),                                      # noqa: F821
        ("claims_annuity", lambda t: claims(t, "ANNUITY")),          # noqa: F821
        ("claims_lapse", lambda t: claims(t, "LAPSE")),              # noqa: F821
        ("claims_death", lambda t: claims(t, "DEATH")),              # noqa: F821
        ("expenses", expenses),                                      # noqa: F821
        ("claim_expenses", claim_expenses),                          # noqa: F821
        ("net_cf", net_cf),                                          # noqa: F821
        ("liability_cf", liability_cf),                              # noqa: F821
        ("res_tariff", res_tariff),                                  # noqa: F821
        ("zzr", zzr),                                                # noqa: F821
        ("claims_partial", claims_partial),                          # noqa: F821
        ("claims_rider", claims_rider),                              # noqa: F821
        ("claims_annuity_bonus", claims_annuity_bonus),              # noqa: F821
        ("claims_lump_sum", claims_lump_sum),                        # noqa: F821
        ("res_claim", res_claim),                                    # noqa: F821
        ("pols_paid_up", pols_paid_up),                              # noqa: F821
        ("prem_waived", prem_waived),                                # noqa: F821
        ("res_active", res_active),                                  # noqa: F821
        ("prem_deferred_cf", prem_deferred_cf),                      # noqa: F821
    )


def result_states_columns():
    """The columns of :func:`result_states`, ``(label, cell)`` pairs in their order.

    The frame is the table of the state ledgers, flows and rates by policy month ``t``.

    The frame a reader needs to follow the multi-state machinery behind
    :func:`result_cf`: the five paying grades, the *Karenz* ledger and the three flows
    between them, the two decrements out of the system, and the four annual rates the whole
    projection is built from.  It is not part of the house contract and carries no
    ``check_*``; ``mort_rate_care_pg5`` is published in preference to all five grades'
    because the grade-5 rate is the one that carries the product's central biometric fact.

    Override reason: the frame publishes the Pflegegrad and Karenz ledgers, the flows
    between them, the two decrements and the four annual rates,
    products/pflegerentenversicherung/technical-notes.md:901
    """
    n = data.pflegegrad_count()                                      # noqa: F821
    return tuple(
        ("pols_pg%d" % g, lambda t, g=g: pols_pg(t, g))              # noqa: F821
        for g in range(1, n + 1)) + (
        ("pols_karenz",
         lambda t: sum(pols_karenz(t, g, z)                          # noqa: F821
                       for g in range(1, n + 1)
                       for z in range(1, karenz_m() + 1))),     # noqa: F821
        ("pols_entry",
         lambda t: sum(pols_entry(t, g) for g in range(1, n + 1))),  # noqa: F821
        ("pols_grad",
         lambda t: sum(pols_grad(t, g) for g in range(1, n + 1))),   # noqa: F821
        ("pols_reactiv", pols_reactiv),                              # noqa: F821
        ("pols_death", pols_death),                                  # noqa: F821
        ("pols_lapse", pols_lapse),                                  # noqa: F821
        ("mort_rate", mort_rate),                                    # noqa: F821
        ("mort_rate_care_pg%d" % n, lambda t: mort_rate_care(t, n)), # noqa: F821
        ("inc_rate", inc_rate),                                      # noqa: F821
        ("lapse_rate", lapse_rate),                                  # noqa: F821
        ("prem_charged_inst_pp", prem_charged_inst_pp),              # noqa: F821
    )


# ---------------------------------------------------------------------------
# References

data = ("Interface", ("..", "Data"), "auto")

tables = ("Interface", ("..", "CoreTables"), "auto")

point_id = 1

math = ("Module", "math")

pd = ("Module", "pandas")

np = ("Module", "numpy")
