# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The by-policy projection of the :mod:`~.Sofort_DE_S` model.

The Space is parameterized by ``point_id``, so ``Projection[1]`` is an ItemSpace
projecting model point 1::

    >>> Projection[1].result_cf()          # the worked example's anchor cell
    >>> Projection.point_id = 5            # or switch the default

``t`` counts **months from Vertragsbeginn**, 0-based: ``t = t_start()`` is the first
projected month — 0 for a new-business point, ``duration_m_init()`` for one already in
force — and ``t = proj_len() - 1`` the last. ``proj_len()`` is the **exclusive end** of
the frame, counted from inception, so ``result_cf()`` is indexed
``range(t_start(), proj_len())`` and carries ``proj_len() - t_start()`` rows.

.. rubric:: Input data

Inputs are **external files**: plain CSVs living in the model folder's parent directory,
``products/sofortrente/``, read at run time rather than stored inside the model. The
model folder therefore holds nothing but formulas — no ``_data/``, no IOSpec, no embedded
values — so a diff of the model shows logic changes only, and an input can be edited or
swapped without rewriting the model. This follows ``annuallife.TradLife_A``; contrast
``basiclife.BasicTerm_S``, which keeps its inputs *inside* the model.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``Sofort_DE_S`` folder without its parent's CSVs produces a model that reads and then
fails on first evaluation.

Each table has a filename Reference and a reader Cells, both on
:mod:`~.Sofort_DE_S.Data`, reached here through the ``data`` Reference:

============================  ===================================  ================================
Reference                     Cells                                File
============================  ===================================  ================================
model_point_file              data.model_point_table()             model_point_table.csv
surplus_scale_file            data.surplus_scale_table()           surplus_scale_table.csv
hoechstrechnungszins_file     data.hoechstrechnungszins_table()    hoechstrechnungszins_table.csv
ann_freq_file                 data.ann_freq_table()                ann_freq_table.csv
param_file                    data.param()                         param_tariff_type.csv
============================  ===================================  ================================

.. rubric:: Naming

Cells names follow lifelib's ``basiclife.BasicTerm_S`` and ``savings.CashValue_SE``
wherever those models have an analogue — ``pols_*`` for exposure, plural nouns for cash
flows, ``*_rate`` for rates, ``*_pp`` for per-policy amounts, ``claims(t, kind)`` with an
uppercase ``kind`` string, ``check_*()`` returning one bool over all ``t`` with the
per-period residual at ``check_*_resid(t)``. The technical notes use compact actuarial
symbols instead. The mapping is:

===============  ====================================  ========================================
Notes symbol     Cells                                 Meaning
===============  ====================================  ========================================
(none)           model_point()                         The selected model point row
t0               t_start()                             First projected month index
n                proj_len()                            Exclusive end of the frame, t < n
(none)           horizon_mths(life)                    12 (omega_age() - entry age)
(none)           duration_mth(t)                       Months elapsed since inception
(none)           duration(t)                           Completed policy years, t // 12
(none)           policy_year(t)                        Contractual policy year, t // 12 + 1
x_a(t), x_s(t)   age(t, life)                          Attained age of each life
(none)           calendar_year(t)                      Calendar year of month t
SP               prem_gross_level_pp()                 The Einmalbeitrag
(none)           prem_due(t)                           Is the premium due in month t
SP_net           net_single_prem()                     SP (1 - alpha)
alpha            load_acq_sp_once                    Acquisition loading in the tariff
beta             load_admin_annval_once                     Loading on the annuity value
i                int_rate(purpose)                     Tariff Rechnungszins
(cap)            hoechstrechnungszins()                Hoechstrechnungszins at issue_year, unread
m                ann_freq()                            Instalments per year
p = 12/m         pay_period_mths()                     Months between instalments
D                defer_mths()                          Aufschubzeit in months
(none)           annuity_start_mth()                   Rentenbeginn, the core's month
G                guarantee_period_m()                  Rentengarantiezeit in months
(none)           guarantee_end_mth()                   First month after the guarantee
gamma(t)         certain_floor(t)                      1 inside the guarantee, else 0
(none)           is_payment_mth(t)                     Whether an instalment falls at t
(none)           is_annuity_pay_month(t)               The core's pay month of the annuity
delta            survivor_share()                      Hinterbliebenenrente percentage
(none)           omega_age()                           End age of the table, 121
q(x, s, g)       mort_rate_gen(x, s, life)             Table rate; s = M, F or U
(none)           mort_be_factor()                      Best-estimate factor, 1.2
T(t)             mort_be_trend(t, life)                Best-estimate trend term
q2(t)            mort_rate(t, life)                    Annual second-order rate
(none)           mort_rate_mth(t, life)                Its monthly equivalent
q1(t)            mort_rate_tariff(t, purpose, life)    Annual first-order unisex rate
(none)           tariff_rate_mth(m, life)              Monthly first-order rate, the core's
l_a(t), l_s(t)   lives_if(t, life)                     Second-order survival to start of t
d_a(t), d_s(t)   lives_death(t, life)                  Deaths during month t
l~(k)            tariff_lives(k, life)                 First-order survival, pricing only
a-double-dot     annuity_factor()                      Value at t=0 of one unit of instalment
(refund leg)     refund_pv()                           PV of the Kapitalrueckgewaehr
R                annuity_pp_derived()                  Instalment struck by equivalence
R                annuity_guar_inst_pp(t)               The garantierte Rente in force
u0, psi          surplus_init_pct(), surplus_growth()  Opening surplus share, growth
U(t)             annuity_surp_pp(t)                    The Ueberschussrente instalment
A(t)             annuity_pp(t)                         Total instalment, (R + U(t)) escalated
(none)           payout_guar_inst_pp(t)                The core's guaranteed instalment paid
(none)           pols_payout(t)                        Living annuitants in payment
(none)           pols_guar_runoff(t)                   The core's run-off of the guarantee
(none)           pols_survivor(t)                      The core's survivors in payment
C(t)             cum_annuity_guar_pp(t)                Guaranteed instalments paid to t
K(t)             refund_pp(t)                          max(SP - C(t), 0)
F(t)             payment_factor(t)                     Expected instalments payable at t
(none)           pols_if(t)                            Probability an obligation remains
SP               prem_inst_pp(t)                       The Einmalbeitrag, at t = 0 only
(none)           pols_prem(t)                          pols_if_init(), its weight
(none)           premiums(t)                           The Einmalbeitrag, at t = 0 only
(none)           annuity_payments(t, kind)             ANNUITANT / SURVIVOR instalments
(none)           claims(t, kind)                       GUARANTEE / REFUND death outgo
(none)           claim_kinds()                         GUARANTEE / REFUND
(none)           claims_other(t, kind)                 Their outgo
(none)           inflation_factor(t)                   Expense inflation factor
pi               expenses_acq(t)                       Acquisition at t = 0
c_e              expenses_maint(t)                     Maintenance, a twelfth a month
c_p              expenses_claim(t)                     Per-instalment payment run
c_e, c_p, pi     expenses(t)                           Maintenance, per-instalment, acquisition
liability_cf(t)  liability_cf(t)                       The stream, outgo positive
net_cf(t)        net_cf(t)                             The same stream, income positive
===============  ====================================  ========================================

Five names needed care.

``pols_if(t)`` is **not a policy count** on this product. It is the probability that a
payment obligation of any kind still stands at the start of month ``t`` — the guarantee
period running, the annuitant alive, or the survivor's annuity in payment — and it is the
weight the maintenance expense is carried on. It keeps the library's name for that weight
because that is what the name means everywhere else, and its docstring says what it is so
that the shared conventions suite applies the payout-product exemption by reading the
docstring rather than by consulting a list.

``payment_factor(t)`` is the number of instalments expected to be payable at the payment
instant ``t``, per unit of ``pols_if_init()``, and the guarantee enters it as the deaths in
payment and not as a second stream: ``l_a(t) + gamma(t) D(t) + delta D(t) l_s(t) (1 -
gamma(t))``, ``D(t)`` the probability that the annuitant has died in payment. Inside the
*Rentengarantiezeit* the instalment goes out whether the annuitant is alive or not, so
``gamma + l_a`` would pay ``1 + l_a`` for the whole guarantee — nearly double the outgo
for ten years on the anchor cell. The survivor's leg is gated by ``(1 - gamma(t))`` for
the same reason: inside the guarantee the full instalment already goes out, and adding the
survivor's percentage on top would pay ``1 + delta``. The streams themselves are the core's
(``docs/core.md``, "The Sofortrente on the payout of the core"): the instalments
``payout_guar_inst_pp`` and ``payout_sur_inst_pp`` on the living annuitants ``pols_payout``,
the run-off of the guarantee ``pols_guar_runoff`` and the survivors ``pols_survivor``;
``payment_factor`` rebuilds them from the survival paths for the checks.

``annuity_guar_inst_pp(t)``, ``annuity_surp_pp(t)`` and ``annuity_pp(t)`` are the *garantierte
Rente*, the *Überschussrente* and their sum. Only the first is a promise. The second is
declared annually out of surplus actually earned, steps at the **anniversary of
Rentenbeginn** on the month clock and never monthly, and on the rising forms ratchets under the *Bonusrente* crediting mechanic — an increment,
once bought as paid-up annuity, does not come back off. On the falling form ``fallend`` it steps down instead. A projection of it is a central
estimate of a stream the insurer may reduce, never a guaranteed cash flow.

``mort_rate(t, life)`` and ``mort_rate_tariff(t, life)`` are **different objects, not two
readings of one table**, though both stand on the table factory's ``dav2004r_proxy`` (for the
generations 1987, 1994, 2000 and 2004 on their period base tables, read at the age shift by year of birth). The
first is second order and sex-specific and drives the projection: the own sex's table rate
times ``mort_be_factor`` 1.2 and the trend term ``mort_be_trend``, which lets it improve at
only 0.8 of the table's trend. The second is first order and unisex, the table rate itself
blended at ``unisex_mix_male``; the pricing sums read it through the core's first-order
rates of the annuity role (``tariff_rate_mth``, ``annuity_pv_of``), on the same access and
the same blend. So the
first-order margin reaches the improvement trend as well as the level. Because the tariff
blends the sexes, a man's best estimate lies 1.5 to 1.9 times above it below the cap, and a
woman's, whose table rate is 0.6 of a man's, close to it, 0.9 to 1.1 of it on the shipped
cohorts. Letting the model point's ``sex`` into the tariff of a generation from 2013 on would
reproduce a tariff unlawful in Germany since 21 December 2012; the generations 1987 to 2012
read their own sex by their choice of ``mort_tariff_unisex`` (``param_keyed.csv``).

``annuity_factor()`` is the notes' ``ä`` and is **not** the market's ``a12``:
``a12 = annuity_factor() / ann_freq()``, so a research figure of ``a12 = 20.426``
corresponds to ``annuity_factor() = 245.11``. It is a pricing quantity and stays acyclic:
it depends on the tariff basis, the elected options and the tariff interest rate, and on
nothing that depends on the projected path. In particular it does **not** depend on
``surplus_use_payout``, because the *Überschussrente* is financed out of surplus actually
earned rather than priced into the guarantee.

.. rubric:: The Kapitalrückgewähr is solved, not evaluated

Where ``annuity_death_form() == "premium_refund_less_annuity"`` the death benefit is the
*Einmalbeitrag* less the **guaranteed** instalments already paid, floored at zero. Because
a larger refund means a smaller annuity, and a smaller annuity means the refund runs off
more slowly, the pricing equation is **implicit in R**::

    g(R) = R x annuity_factor() x (1 + beta)
         + sum over t of v^(t/12) d~_a(t) max(SP - n(t) R, 0)   =   net_single_prem()

with ``n(t)`` the instalments paid by month ``t``. ``g`` is increasing in ``R`` on
``(0, R_max]``, where ``R_max`` is the no-refund annuity, and ``g(0) < net_single_prem()``
on any basis with a positive interest rate, so a root exists and bisection converges.
:func:`annuity_pp_derived` bisects to a bracket of ``1e-10`` in at most ``200`` steps,
evaluating the sum inline from the cached :func:`tariff_lives` path rather than through a
cells parameterized by the trial ``R``.

**Computing R_max and then subtracting a refund cost is a different — and wrong —
answer.** :func:`refund_pv` is published so the identity can be seen, and
:func:`check_equivalence` asserts it.

During an *Aufschubzeit* no instalment has been paid, so the refund is the whole
*Einmalbeitrag*: the same machinery gives the *Beitragsrückgewähr* on death before
*Rentenbeginn* without a second mechanic, and ``annuity_death_form() == "none"`` on a deferred
point gives the pure deferred annuity in which the fund of those who die is forfeited to
the survivors.

.. rubric:: There is no behaviour to model, and that is the product

Once the *Rentenbezug* has begun the policyholder has no right of termination, no
*Rückkaufswert*, no *Beitragsfreistellung*, no capital option and no transfer. So this
Space carries **no lapse rate, no surrender cells, no paid-up state, no account value and
no option take-up rate** — there is no ``lapse_rate``, ``lapse_rate_mth``, ``av_pp_at`` or
``cv_pp`` anywhere in it. The only decrement is death, and where a *Hinterbliebenenrente*
is in force there are two lives and the liability runs to the second death. That absence
is a statutory fact about the product, asserted by the model's own tests rather than left
to inspection, and it is the reason this model's result depends more purely on the
mortality basis and the surplus assumption than any other in the library.

.. rubric:: What is deliberately absent

The *Bewertungsreserven* share, which continues in the payout phase but is path- and
balance-sheet-dependent on the HGB accounts; a commuted settlement of the
*Restgarantiezeit*, whose basis was not established; a reduction of a declared
*Überschussrente*, which the sensitivity section of the notes prices instead of the base
run reserving for; taxation, which falls on the annuitant rather than on the insurer's
liability; and any management action on the declared surplus. Each is named so that the
projection's silence about it reads as a decision rather than an oversight.

.. rubric:: Sign convention

:func:`net_cf` is **income positive** — the *Einmalbeitrag* in, instalments, death
benefits and expenses out — which is the library-wide sign. :func:`liability_cf`
publishes the same stream outgo-positive, the notes' own orientation, with
``net_cf(t) = -liability_cf(t)`` exactly, so a Solvency II best estimate is
``sum v(t) liability_cf(t)`` over whatever discount curve the valuation layer supplies.
Both are columns of :func:`result_cf`, so the identity is verifiable in the frame rather
than only in prose.

The shape to expect is a large positive first month — the whole *Einmalbeitrag* arrives
against one instalment and the acquisition expense — and a long negative tail that decays
with survival. The tail is what a *Deckungsrückstellung* is held against, and this model
does not compute one.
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
def issue_age(life=1):
    """Age last birthday at *Vertragsbeginn*: the annuitant's, or the second life's.

    ``life = 1`` is the annuitant and ``life = 2`` the *mitversicherte Person* of a
    *Hinterbliebenenrente*.  Where ``survivor_share() == 0`` the second life's columns are
    carried as zeros and are never read, because every cells that would read them returns
    early.

    Override reason: a joint-life contract has two lives; ``life=2`` reads the survivor's
    ``issue_age2``, products/sofortrente/technical-notes.md:106
    """
    if life == 1:
        return int(model_point()["issue_age"])
    if life == 2:
        return int(model_point()["issue_age2"])
    raise ValueError("invalid life")


def birth_year(life=1):
    """The *Geburtsjahr* of each life — the key into the generational mortality surface.

    Carried as its own model point attribute and **never derived from the projection
    year**.  DAV 2004 R is a *Generationentafel*: mortality is given per birth cohort and
    the expected future improvement is inside the table rather than applied on top of it,
    so a 65-year-old born in 1960 and a 65-year-old born in 1970 are priced on different
    mortality.  Reading the surface by projection year instead walks diagonally across
    cohorts, which is this product's classic mortality error.

    Override reason: a joint-life contract has two lives, one birth year per life from the
    model point; ``life=2`` reads the survivor's ``birth_year2``,
    products/sofortrente/technical-notes.md:100
    """
    if life == 1:
        return int(model_point()["birth_year"])
    if life == 2:
        return int(model_point()["birth_year2"])
    raise ValueError("invalid life")


def sex(life=1):
    """The sex of each life, M or F.  **Decrement only — it enters the tariff only where
    ``mort_tariff_unisex()`` is 0, the generations 1987 to 2012.**

    German new business has had to be unisex since 21 December 2012, so the annuity factor
    of a generation from 2013 on is struck on a blend of the sex-distinct tables at
    ``unisex_mix_male`` and never on the model point's own sex; see :func:`mort_rate_tariff`.
    The generations 1987 to 2012 are the exception of :func:`mort_tariff_unisex`, which reads
    the own sex's table rate for them.  The tension worth knowing is that the
    underlying tables remain sex-distinct, so a realised portfolio mix away from the
    assumed one shows up as a *Risikoergebnis* — which is precisely why a unisex annuity is
    a better deal for women than for men and why the female share of a voluntary annuitant
    portfolio sits above the population share.

    Override reason: a joint-life contract has two lives; ``life=2`` reads the survivor's
    ``sex2``, products/sofortrente/technical-notes.md:108
    """
    if life == 1:
        v = str(model_point()["sex"])
    elif life == 2:
        v = str(model_point()["sex2"])
    else:
        raise ValueError("invalid life")
    if v not in ("M", "F"):
        raise ValueError("invalid sex")
    return v


def defer_mths():
    """D: the *Aufschubzeit* in months, 0 for a pure *Sofortrente*.

    The market sells a hybrid in which the *Einmalbeitrag* is paid now and the annuity
    begins after a short deferment.  Three things happen inside it and must not be
    conflated: interest accrues, mortality accrues so the survivors share the fund of those
    who died, and the annuity starts at an older age.  All three fall out of the pricing
    sum without a second mechanic.  No carrier's terms for the variant were established,
    so the base run leaves it off and model point 6 switches it on.

    The model point carries the period in months, the core's :func:`deferment_period_m`,
    and this is it, on the month clock: a period that is no whole number of years starts
    the annuity in the month it ends.  The core moves it by ``ret_shift_m`` into
    ``ret_start_mth()``; *Rentenbeginn* as the formulas count it is the core's
    ``annuity_start_mth()``.
    """
    return deferment_period_m()                                      # noqa: F821


def payout_start_mth():
    """The completed policy months at *Rentenbeginn*, ``defer_mths()``.

    The core's phase of a month, ``claim_status_mth``, turns ``annuity`` here on a point in
    its deferment period (``claim_status`` ``none``): the first month after the
    *Aufschubzeit*, 0 on a pure *Sofortrente*.  The core moves it by ``ret_shift_m`` and
    holds it to ``ret_age_earliest`` and ``ret_age_latest`` (``ret_start_mth``).

    Override reason: the *Rentenbeginn* is the end of the *Aufschubzeit* in months, not
    the age ``ret_age``, products/sofortrente/technical-notes.md:102
    """
    return defer_mths()


def annuity_duration_m_init():
    """The completed months since *Rentenbeginn* at the valuation date of a point in payment.

    The model point's ``annuity_duration_m_init`` where it is above 0; on its neutral value 0
    the months are derived from the duration, as the product counted them before it read
    the column: ``duration_m_init()`` less the *Rentenbeginn* the deferment gives,
    ``ret_start_mth()``, not below 0.  The core places the point's *Rentenbeginn*
    (``annuity_start_mth_init``) and derives the rest of the *Rentengarantiezeit*
    (``guarantee_m_left``, where ``guarantee_m_left_init`` is -1) from it.  A point that
    states ``annuity`` before the end of its deferment is in payment from its valuation date.

    Override reason: the shipped points in payment state their months in payment as 0, the
    product deriving them from the duration and the deferment,
    products/sofortrente/technical-notes.md:102
    """
    months = int(model_point()["annuity_duration_m_init"])           # noqa: F821
    if months > 0:
        return months
    return max(0, duration_m_init() - ret_start_mth())               # noqa: F821


def guarantee_period_m():
    """G: the *Rentengarantiezeit* in months; 0 = none.

    On the tariff ``zeitrente`` with a *Rentendauer* (``annuity_term_m()`` above 0) the
    guarantee is the whole term: the annuity is paid over it whether or not the annuitant
    lives, and where the annuitant dies within it the instalments run on to the beneficiaries
    up to its end. Every other point keeps the model point's ``guarantee_period_m`` column,
    so the abgekürzte Leibrente (``abgekuerzt`` and any other tariff with a term) is unchanged,
    and so is ``zeitrente`` without a term, on which the column is read as it stands.

    Override reason: the *Zeitrente* is a guarantee over its whole term, a rule of its tariff
    ``tariff_id`` (products/sofortrente/technical-notes.md, section "Payment months, the
    certain floor and the payment factors")
    """
    if tariff_id() == "zeitrente" and annuity_term_m() > 0:          # noqa: F821
        return annuity_term_m()                                      # noqa: F821
    return int(model_point()["guarantee_period_m"])                  # noqa: F821


def annuity_death_form():
    """The *Kapital-* / *Beitragsrückgewähr* election: ``none``, ``premium_refund_less_annuity`` or ``partial``.

    From the model point's ``annuity_death_form`` column, the form of the benefit on death
    in the annuity phase, in the common spelling of its values.
    ``premium_refund_less_annuity`` refunds the *Einmalbeitrag* less the **guaranteed**
    instalments already paid, floored at zero.  Measuring the refund against the guaranteed
    rather than the total annuity is a **[std]** reading, argued from the principle that a
    guaranteed benefit cannot be defined by reference to a discretionary quantity; which
    reading a German carrier uses was not established, and the two diverge materially over
    twenty years.

    Override reason: the product computes the two forms alone and refuses every other value,
    products/sofortrente/model.md:128
    """
    v = str(model_point()["annuity_death_form"])
    if v not in ("none", "premium_refund_less_annuity", "partial"):
        raise ValueError("invalid annuity_death_form")
    return v


def refund_pct():
    """The agreed share of the *Einmalbeitrag* refunded under ``partial``, from the model
    point's ``refund_pct`` column.  Read only where :func:`refund_base_pp` needs it."""
    return float(model_point()["refund_pct"])                        # noqa: F821


def refund_base_pp():
    """The base of the refund per contract: under ``annuity_death_form() == "partial"``
    ``refund_pct()`` times the *Einmalbeitrag*, ``refund_pct()`` having to lie above 0.0 and
    at most 1.0 (``ValueError`` naming ``refund_pct`` otherwise); under every other form the
    whole *Einmalbeitrag*, ``refund_pct()`` unread.  The premium and the net premium stay at
    the whole *Einmalbeitrag*; only the refund leg is measured against this base.
    """
    if annuity_death_form() == "partial":
        pct = refund_pct()
        if not (0.0 < pct <= 1.0):
            raise ValueError("refund_pct must be above 0 and at most 1 under partial")
        return pct * prem_gross_level_pp()                           # noqa: F821
    return prem_gross_level_pp()                                     # noqa: F821


def annuity_freq():
    """The annuity payment frequency, a key of *ann_freq_table.csv*.

    ``monthly``, ``quarterly``, ``half_yearly`` or ``annual``, from the model point's
    ``annuity_freq`` column.  Raises ``ValueError`` for a frequency the table has no row
    for.

    Override reason: the frequency is checked against the product's own
    *ann_freq_table.csv*, whose instalments its formulas read (``ann_freq``)
    """
    v = model_point()["annuity_freq"]
    if v not in data.ann_freq_table_dict()["instalments"]:           # noqa: F821
        raise ValueError("invalid annuity_freq")
    return v


def ann_freq():
    """m: instalments per year, 12, 4, 2 or 1, from *ann_freq_table.csv* at ``annuity_freq()``.

    Monthly is the market standard and the product's whole commercial proposition — an
    income replacing a salary.  The other frequencies exist as options; no carrier's menu,
    and no loading or discount for choosing one, was established, so this model prices
    them on the same basis and lets the timing of the instalments do the work.
    """
    return int(data.ann_freq_table_dict()["instalments"][annuity_freq()])   # noqa: F821


def annuity_timing():
    """*vorschüssig* (``advance``) or *nachschüssig* (``arrears``) — a **[std]** convention.

    Every arithmetic in the research file uses an annuity-due, and advance payment is the
    German market convention for annuities in payment, but **no source in the corpus states
    it in terms**.  It is worth about 5 % of the annuity, which is larger than most
    assumption changes anyone would argue about, so model point 9 is the anchor cell in
    arrears and exists to make the difference measurable rather than assumed.

    Override reason: the product's own check of the convention, with the reasoning of its
    research file above, products/sofortrente/technical-notes.md
    """
    v = str(model_point()["annuity_timing"])
    if v not in ("advance", "arrears"):
        raise ValueError("invalid annuity_timing")
    return v


def surplus_use_payout():
    """The *Überschussverwendung*: ``none``, ``konstant``, ``teildynamisch``, ``volldynamisch``,
    ``fallend``, ``gewinnrente_dynamik`` or ``rentenerhoehung``.

    Elected once, at inception.  The constant form fixes the total annuity from a
    projection of surplus over the whole remaining lifetime and holds it level **in
    intention only** — if the insurer earns less than projected the annuity is reduced,
    which is the single most important thing to understand about this product.  The
    volldynamic form starts lowest and rises with each declaration; the teildynamic form is
    intermediate on both axes.  All four distribute the same expected surplus and differ
    only in *when*.

    The pure annual increase (``rentenerhoehung``) has no additional annuity at
    *Rentenbeginn*: each declaration buys a further guaranteed annuity from then on, and
    the whole annuity rises at each anniversary of *Rentenbeginn*, with its own, more
    cautious growth rate.  In the cash flow it runs as the volldynamic form does
    (:func:`surplus_on_total`).

    The Gewinnrente with additional dynamics (``gewinnrente_dynamik``) pays a surplus annuity
    from *Rentenbeginn* at an opening share of 12 % of the guaranteed annuity, which is
    below the constant form's 20 %, and the whole annuity, guaranteed and surplus together,
    rises by 0.5 % at each anniversary of *Rentenbeginn*. It is a surplus-on-total form
    (:func:`surplus_on_total`), its growth is non-negative so the ratchet applies
    (:func:`check_annuity_roll_fwd`).

    The falling form (``fallend``) opens with an additional annuity above the constant
    form's share and a negative growth rate: the *Überschussrente* is the guaranteed annuity
    times the opening share, falling at each anniversary of *Rentenbeginn* while the
    guaranteed annuity stays level, so the total annuity falls too.  It is not a
    surplus-on-total form, so the negative growth acts on the additional annuity alone
    (:func:`annuity_surp_pp`), and the ratchet does not apply to it
    (:func:`check_annuity_roll_fwd`).

    Override reason: the read cell refuses a use outside the seven forms the product
    computes, products/sofortrente/technical-notes.md:112
    """
    v = str(model_point()["surplus_use_payout"])
    if v not in ("none", "konstant", "teildynamisch", "volldynamisch", "fallend",
                 "gewinnrente_dynamik", "rentenerhoehung"):
        raise ValueError("invalid surplus_use_payout")
    return v


def annuity_inst_pp_init():
    """The guaranteed instalment carried on an in-force point; 0 means derive it.

    This is the model's one structural fork, and it is **not** two premium forms — a
    *Sofortrente* has exactly one.  A new-business point carries 0 and the model strikes
    the *garantierte Rente* from :func:`prem_gross_level_pp` by equivalence on the tariff
    basis; an in-force point carries an annuity struck years ago on a basis this model does
    not reproduce, and the model uses it as given.  On the second kind
    :func:`check_equivalence` returns True without asserting anything, because there is no
    equivalence here to assert.

    The model point carries the guaranteed annuity of a year, the core's
    :func:`annuity_pp_init`; the instalment is that amount over the instalments a year,
    ``annuity_pp_init() / ann_freq()``.  Where that annuity is above 0.0, the manual
    correction :func:`manual_adj_pp_init` of the in-force book is added to it before the
    division, and where the corrected annuity is 0.0 or less the correction is ignored
    without an error.
    """
    annuity = annuity_pp_init()
    if annuity == 0.0:
        return 0.0
    adjusted = annuity + manual_adj_pp_init()                        # noqa: F821
    if adjusted > 0.0:
        return adjusted / ann_freq()
    return annuity / ann_freq()


def horizon_mths(life=1):
    """``12 (omega_age - issue_age(life))``: the month at which that life's survival ends.

    With ``q = 1`` at attained age 120 in the table and ``omega_age() = 121``, its end
    age, the survival path reaches zero inside this horizon and stays there, so the tail
    months carry no cash flow.
    """
    return 12 * (omega_age() - issue_age(life))


def proj_len():
    """n: the **exclusive end** of the frame, counted in months from *Vertragsbeginn*.

    The frame is ``range(t_start(), proj_len())``, so the last projected month index is
    ``proj_len() - 1`` and ``result_cf()`` carries ``proj_len() - t_start()`` rows — the
    library's ``range(proj_len())`` idiom, read from inception rather than from the
    frame's own start because an in-force point opens partway through.

    The maximum of three terms, and all three are needed::

        max( horizon_mths(1),                      the annuitant's survival horizon
             guarantee_end_mth(),                  the Rentengarantiezeit's own end
             horizon_mths(2)  if survivor_share() > 0 )  the second life's horizon

    Stopping on the annuitant's horizon alone truncates a younger survivor's tail — on
    model point 4 the second life is three years younger and outlives the frame by three
    years — and stopping on the guarantee alone truncates the life annuity.  On the anchor
    cell ``horizon_mths(1) = 12 x (121 - 65) = 672``, the guarantee ends at month 120, and
    ``proj_len() = 672``: 672 monthly rows, ``t = 0 ... 671``.  The end of the guarantee is
    the core's ``guarantee_end_mth()``.

    Override reason: the horizon is the longest of the annuitant's survival, the guarantee
    period and the second life's survival, products/sofortrente/technical-notes.md:648
    """
    n = max(horizon_mths(1), guarantee_end_mth())                    # noqa: F821
    if survivor_share() > 0.0:
        n = max(n, horizon_mths(2))
    return n


def age(t, life=1):
    """Attained age of a life at month ``t``: ``issue_age(life) + duration_mth(t) // 12``.

    Age last birthday at inception, incrementing at each 12-month multiple of it on the
    month clock.  A real implementation on dates carries a fractional offset of up to a
    year; the shipped model points satisfy ``issue_year == birth_year + issue_age``, which
    is a **[std]** internal-consistency convention rather than a contract fact.

    Override reason: a joint-life contract has two lives; ``life=2`` is the second life's
    attained age, products/sofortrente/technical-notes.md:617
    """
    return issue_age(life) + duration_mth(t) // 12                   # noqa: F821


def mort_be_factor():
    """The step from the first-order annuitant table to the best estimate, 1.2.

    Above 1, because a first-order annuity table assumes mortality *lower* than expected:
    the best estimate is the table rate on the life's own sex times this factor and the
    trend term :func:`mort_be_trend`.

    Override reason: the tariff's best-estimate factor, the item ``mort_be_factor`` of its
    param_tariff_type.csv, docs/core.md, section "The decrement rates"
    """
    return param("mort_be_factor")                                   # noqa: F821


def mort_be_trend(t, life=1):
    """T: the best-estimate trend term on the table rate of a life in month ``t``.

    ``((1 - k tr) / (1 - tr)) ** (g + x - base_year)``, with ``tr`` the trend of the table
    the life reads at its keyed access (:func:`mort_table_access_life`) at the life's sex and
    the age ``x`` that table is read at, its attained age plus the access's age shift, ``g``
    its birth year, ``base_year`` the table's 2005 and ``k = mort_be_trend_factor`` 0.8.  On
    the table rate ``q_base (1 - tr)^(g + x - base_year)`` it leaves ``q_base (1 - k tr)^(g +
    x - base_year)``: the best estimate improves at 0.8 of the table's trend, the margin of an
    annuity table reaching the trend as well as the level.  Above 1 wherever the calendar
    year ``g + x`` lies after the base year and the trend is positive, and exactly 1 from
    age 120, where the trend is 0.  1 where the access reads a period table, which has no
    trend.  Without a file of keys the table is that of ``mort_table`` at age shift 0.

    Override reason: the best estimate improves at 0.8 of its table's trend, read for each
    life, the argument ``life``, docs/core.md, section "The decrement rates"
    """
    table, age_shift, _factor = mort_table_access_life(sex(life), life)
    if tables.definition(table)[1] is None:                          # noqa: F821
        return 1.0
    x = age(t, life) + age_shift
    tr = tables.trend(table, sex(life), x)                           # noqa: F821
    k = param("mort_be_trend_factor")                                # noqa: F821
    return ((1.0 - k * tr) / (1.0 - tr)) ** (
        birth_year(life) + x - tables.base_year(table))              # noqa: F821


def mort_table_access_life(sex_code, life):
    """The access of the table of ``life`` for its sex ``sex_code``: ``(table, age_shift,
    factor)``.

    The core's keyed access of the role ``mort_table``: ``mort_table_access(sex_code)`` for
    the annuitant, ``table_access("mort_table", sex_code)``, and ``mort_table_access2(sex_code)``
    for the second life, ``table_access_of("mort_table", sex_code, smoker_key2())``, each the
    row of the product's ``param_table_keys.csv`` for the point's generation, the sex and the
    life's smoker status, else the table of the item at age shift 0 and factor 1, as on every
    shipped point.
    """
    if life == 1:
        return mort_table_access(sex_code)                           # noqa: F821
    if life == 2:
        return mort_table_access2(sex_code)                          # noqa: F821
    raise ValueError("invalid life")


def mort_table_access_basis(sex_code, life, purpose):
    """The access of the table of ``life`` for its sex ``sex_code`` in the set of calculation
    bases of ``purpose``: ``(table, age_shift, factor)``.

    The table the set of the purpose chooses (a row ``<purpose>,mort_table,<table>`` of the
    product's ``param_basis.csv``), the core's ``mort_table_basis(purpose)``, at age shift 0
    and factor 1, for both lives; else the life's keyed access,
    :func:`mort_table_access_life`.  The loader refuses keyed rows of a choice a set holds.
    """
    if "mort_table" in basis_set(purpose):                           # noqa: F821
        return (mort_table_basis(purpose), 0, 1.0)                   # noqa: F821
    return mort_table_access_life(sex_code, life)


def mort_rate_gen_at(x, sex_code, life, table, age_shift, factor):
    """The table cell of a life: the rate of the table ``table`` for ``sex_code`` at
    attained age ``x``, read at ``x + age_shift`` and times ``factor``.

    The core's ``mort_rate_table_of`` for the annuitant and ``mort_rate_table_of2`` for the
    second life: the factory's rate at the life's birth year where the table is
    generational, the calendar year ``cohort + x + age_shift``, times the factor, capped at
    1, a rate of 1 passing through.

    From the table's end age on the rate is 1 without reading the table: the life is dead,
    and on a joint-life point the frame runs to the younger life's horizon, so the older
    life's attained age passes 120 while its survival is already zero, where ``q`` would
    raise.  No age is clamped below; the table holds every age from 0.
    """
    if x + age_shift >= tables.end_age(table):                       # noqa: F821
        return 1.0
    if life == 2:
        return mort_rate_table_of2(table, sex_code, x, age_shift, factor)   # noqa: F821
    return mort_rate_table_of(table, sex_code, x, age_shift, factor)        # noqa: F821


def mort_rate_gen(x, table_sex, life):
    """The generational surface of a life: its table's rate at age ``x`` and its birth year.

    :func:`mort_rate_gen_at` at the life's keyed access for ``table_sex``,
    :func:`mort_table_access_life`, the factory's rate of the calendar year ``cohort + x``
    where the access is that of the tariff type.  ``table_sex`` is ``M``, ``F`` or ``U``;
    ``U`` is the core's :func:`unisex_blend` of the two sexes at ``unisex_mix_male``, each at
    its access, never a table of its own, because the unisex tariff is a blend an insurer
    strikes on an assumed portfolio mix, not a published table.  The best estimate reads it.
    """
    if table_sex == "U":
        return unisex_blend(mort_rate_gen(x, "M", life), mort_rate_gen(x, "F", life))
    table, age_shift, factor = mort_table_access_life(table_sex, life)
    return mort_rate_gen_at(x, table_sex, life, table, age_shift, factor)


def mort_rate_gen_basis(x, table_sex, life, purpose):
    """The first-order surface of a life for ``purpose``: :func:`mort_rate_gen` at the access
    of the purpose's set, :func:`mort_table_access_basis`.

    ``table_sex`` is ``M``, ``F`` or ``U``, the unisex blend of the two sexes; the table a
    set of the purpose chooses, at age shift 0 and factor 1, reaches the table cell of both
    lives, and where the set chooses none the life's keyed access holds.
    """
    if table_sex == "U":
        return unisex_blend(mort_rate_gen_basis(x, "M", life, purpose),
                            mort_rate_gen_basis(x, "F", life, purpose))
    table, age_shift, factor = mort_table_access_basis(table_sex, life, purpose)
    return mort_rate_gen_at(x, table_sex, life, table, age_shift, factor)


def mort_tariff_unisex():
    """Whether the first-order tariff rate reads the unisex blend of the two sexes (1) or the
    table of the insured's own sex (0), from *param_tariff_type.csv*, by generation from
    *param_keyed.csv*.

    1 for the generations from 2013 on: the blend at ``unisex_mix_male`` 0.45, 50 % men in the
    portfolio and five percentage points of safety margin in favour of women.  0 for the
    generations 1987, 1994, 2000, 2004, 2005, 2007 and 2012 (contracts concluded before the
    unisex switch), whose first-order rate is the table of the insured's own sex; the best
    estimate ``mort_be_factor`` times the table rate of the own sex, as before.

    Override reason: the tariff generations before the unisex switch read the rate of their
    own sex, a choice of the product per generation (docs/core.md, "The keyed table access",
    rule 4)
    """
    return int(param("mort_tariff_unisex"))                          # noqa: F821


def mort_tariff_sex(life):
    """The sex the tariff rate of ``life`` is read at: ``U``, the unisex blend, where the
    tariff's ``mort_tariff_unisex()`` is 1, as in every tariff from 2013 on, and the life's own
    sex where it is 0 (the generations 1987 to 2012 named in ``param_keyed.csv``;
    ``docs/core.md``, "The keyed table access", rule 4)."""
    if mort_tariff_unisex():                                         # noqa: F821
        return "U"
    return sex(life)


def mort_rate(t, life=1):
    """The **annual** best-estimate death rate for a life in month ``t``.

    The table rate at that life's own attained age, birth year and sex, times
    :func:`mort_be_factor` and the trend term :func:`mort_be_trend`, capped at 1; a table
    rate of 1 is a certainty and stays 1.  This drives the projected decrement.  It is not
    the tariff rate :func:`mort_rate_tariff`: the tariff blends the sexes, so a man's best
    estimate lies 1.5 to 1.9 times above it below the cap and a woman's, at 0.6 of a man's
    table rate, close to it, 0.9 to 1.1 of it on the shipped cohorts; the wedge is the
    *Risikoüberschuss* the *Überschussrente* is largely financed from.

    Returns 0 for the second life where no *Hinterbliebenenrente* is in force: the life
    does not exist, its model point columns are zeros, and nothing may read them.

    Override reason: the rate is read for each life, the argument ``life``, on the
    generational surface at its birth cohort, products/sofortrente/technical-notes.md:665
    """
    if life == 2 and survivor_share() == 0.0:
        return 0.0
    q = mort_rate_gen(age(t, life), sex(life), life)
    if q >= 1.0:
        return 1.0
    return min(1.0, mort_be_factor() * mort_be_trend(t, life) * q)


def mort_rate_mth(t, life=1):
    """The monthly equivalent of :func:`mort_rate`: ``1 - (1 - q)^(1/12)`` **[std]**.

    A uniform force of mortality across the policy year, which is the convention that makes
    twelve monthly survivals compound back to the annual one exactly.  At the closing age,
    where ``q = 1``, it is 1 and the survival path steps to zero in that month.

    Override reason: the rate is read for each life, the argument ``life``, and at the
    closing age the survival path steps to zero in that month,
    products/sofortrente/technical-notes.md:667
    """
    return 1.0 - (1.0 - mort_rate(t, life)) ** (1.0 / 12.0)


def mort_rate2(t):
    """The **annual** best-estimate death rate of the second life in month ``t``,
    ``mort_rate(t, 2)``.

    The core's rate of the second life, which its probabilities of the lives read
    (``prob_alive2``, ``prob_first_death``, ``prob_second_death``), is the rate this model
    projects the survivor's *Hinterbliebenenrente* on: the generational surface at the
    second life's birth cohort, the best-estimate factor and the trend term of that life,
    and 0 where no *Hinterbliebenenrente* is in force.

    Override reason: the rate is read for each life, the argument ``life``, on the
    generational surface at its birth cohort, products/sofortrente/technical-notes.md:665
    """
    return mort_rate(t, 2)


def mort_rate_mth2(t):
    """The monthly death rate of the second life in month ``t``, ``mort_rate_mth(t, 2)``.

    Override reason: the rate is read for each life, the argument ``life``, and at the
    closing age the survival path steps to zero in that month,
    products/sofortrente/technical-notes.md:667
    """
    return mort_rate_mth(t, 2)


def mort_rate_tariff(t, purpose, life=1):
    """The **annual** first-order rate on the **unisex** blend, the rate of the pricing; on the
    own sex's table where ``mort_tariff_unisex()`` is 0 (the generations 1987 to 2012).

    The pricing reads it through the core's cells of the annuity role on the same access and
    blend (:func:`tariff_rate_mth`, the core's ``annuity_pv_of``); this cell is the product's
    view of the rate by month of the frame.

    The generational surface of the life at the access of the purpose's set,
    :func:`mort_rate_gen_basis`: the table a set of the purpose chooses
    (``mort_table_basis``), else the life's keyed access (``docs/core.md``, "The calculation
    bases per purpose", "The keyed table access").

    Two things separate it from :func:`mort_rate` and both are deliberate.  It is
    **first order** — the table rate itself, with no best-estimate factor or trend term,
    because prudence for an annuity means assuming annuitants live longer, which raises the
    annuity value and lowers the annuity a given *Einmalbeitrag* buys.  And it is
    **unisex**, read at ``table_sex = "U"`` rather than at the model point's own sex,
    because a German tariff written since 21 December 2012 may not differentiate.  Letting
    ``sex()`` in here reproduces an unlawful tariff and is a listed pitfall; only a tariff
    whose ``mort_tariff_unisex()`` is 0 reads the own sex (:func:`mort_tariff_sex`).

    Override reason: the tariff rate is generational and unisex, read at each life's birth
    cohort with the argument ``life`` for the second life, products/sofortrente/model.md:213
    """
    if life == 2 and survivor_share() == 0.0:
        return 0.0
    return mort_rate_gen_basis(age(t, life), mort_tariff_sex(life), life, purpose)


def lives_if(t, life=1):
    """l(t): the second-order probability a life is alive at the **start** of month ``t``.

    At ``t_start()`` the life's state at the valuation date, the core's
    ``life1_alive_init()`` and ``life2_alive_init()``: 1 for a life alive, the projection of
    an in-force point being conditional on it, and 0 for the annuitant of a point whose
    *Hinterbliebenenrente* is in payment (``claim_status`` ``survivor_annuity``) and for a
    second life that has died (``life2_alive_init`` 0); then rolled forward monthly by
    ``l(t) = l(t - 1) (1 - mort_rate_mth(t - 1))``.  0 throughout for the second life where
    no *Hinterbliebenenrente* is in force, which is also what makes the *Anwartschaft*
    lapsing on the second life's prior death need no separate rule: ``l_s(t)`` is already
    zero then.
    """
    if life == 2 and survivor_share() == 0.0:
        return 0.0
    if t <= t_start():
        if life == 2:
            return float(life2_alive_init())                         # noqa: F821
        return float(life1_alive_init())                             # noqa: F821
    return lives_if(t - 1, life) * (1.0 - mort_rate_mth(t - 1, life))


def lives_death(t, life=1):
    """d(t): deaths **during** month ``t``, ``lives_if(t) - lives_if(t + 1)``.

    A life dying in month ``t`` has already received the instalment due at the start of
    that month, so the *Kapitalrückgewähr* settled against this decrement is net of it.
    """
    return lives_if(t, life) - lives_if(t + 1, life)


def tariff_rate_mth(m, life=1):
    """The first-order monthly death rate of ``life`` in the policy month after ``m``
    completed months, on the core's annuity role and the bases of the purpose ``prem``.

    The annuitant's is the core's ``annuity_mort_rate_mth_of(m, ...)`` on the accesses
    ``annuity_mort_access_basis(<sex>, "prem")``, the second life's
    ``annuity_mort_rate_mth_of2(m, ...)`` on ``annuity_mort_access_basis2(<sex>, "prem")``:
    the unisex blend of the two sexes where ``mort_tariff_unisex()`` is 1, the table read at
    each life's year of birth and its age shifts, the geometric twelfth of the annual rate,
    a rate of 1 placed in the last month of the policy year.  Sofort leads no table of its
    own for the annuity role, so the role reads the main role's ``mort_table``.
    """
    if life == 1:
        return annuity_mort_rate_mth_of(                             # noqa: F821
            m, annuity_mort_access_basis("M", "prem"),               # noqa: F821
            annuity_mort_access_basis("F", "prem"))                  # noqa: F821
    if life == 2:
        return annuity_mort_rate_mth_of2(                            # noqa: F821
            m, annuity_mort_access_basis2("M", "prem"),              # noqa: F821
            annuity_mort_access_basis2("F", "prem"))                 # noqa: F821
    raise ValueError("invalid life")


def tariff_lives(k, life=1):
    """l~(k): first-order survival to the start of month ``k``, used only in the pricing sums.

    Rolled forward from 1 at ``k = 0`` on :func:`tariff_rate_mth`, the core's first-order
    rates of the annuity role, and 0 without reading a rate once it is 0.  It runs from
    inception whatever ``t_start()`` is, because the annuity factor is a quantity struck at
    inception; an in-force point does not use it, its annuity having been struck on a basis
    this model does not reproduce.  0 throughout for the second life where no
    *Hinterbliebenenrente* is in force.
    """
    if life == 2 and survivor_share() == 0.0:
        return 0.0
    if k <= 0:
        return 1.0
    p = tariff_lives(k - 1, life)
    if p == 0.0:
        return 0.0
    return p * (1.0 - tariff_rate_mth(k - 1, life))


def is_makler():
    """Whether the point is a *Makler* contract that is not a *Nettotarif*.

    ``sales_channel()`` is ``makler`` and ``is_net_tariff()`` is False.  The *Nettotarif*
    goes first: on a net tariff the makler rates do not apply, whatever the channel.  On
    the neutral channel ``standard`` and on ``direkt`` the question is False and no rate
    changes.  Read by :func:`acq_loading_sp` and :func:`expense_acq_sp_rate`.
    """
    return sales_channel() == "makler" and not is_net_tariff()       # noqa: F821


def acq_loading_sp():
    """alpha: the acquisition loading of the *Einmalbeitrag* in the tariff.

    Zero on a *Nettotarif* (``is_net_tariff()``), whatever the sales channel: such a tariff
    levies no acquisition charge, and its acquisition cost is the fixed amount per contract
    alone (:func:`expenses_acq`).  Otherwise ``load_acq_makler_sp_once`` (4.0 %) on a makler
    contract (:func:`is_makler`), else the tariff's ``load_acq_sp_once`` (2.5 %) on the bases
    of the premium's set.  The rate sits in the *Nettoeinmalbeitrag*, in the annuity the
    equivalence gives and in the equivalence's check, all of which read it through
    :func:`net_single_prem`.
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if is_makler():
        return param("load_acq_makler_sp_once")                      # noqa: F821
    return param_basis("prem", "load_acq_sp_once")                   # noqa: F821


def net_single_prem():
    """SP_net: the *Nettoeinmalbeitrag*, ``prem_gross_level_pp() (1 - alpha)``.

    The insurer deducts the acquisition and distribution loading from the *Einmalbeitrag*
    and annuitises the remainder.  An accumulation product's *Deckungskapital* recursion
    degenerates, for a single premium, to exactly this one netting step.  ``alpha`` is
    :func:`acq_loading_sp`, the tariff's **[std]** 2.5 % or, on a makler contract that is
    not a *Nettotarif*, its 4.0 %, and 0 on a *Nettotarif*, where the net premium is the
    whole *Einmalbeitrag*: no charge parameter was established at any carrier.

    On the bases of the premium's set: its interest ``int_rate("prem")`` and its costs
    ``param_basis("prem", ...)``.
    """
    return prem_gross_level_pp() * (1.0 - acq_loading_sp())


def pay_period_mths():
    """p: months between instalments, ``12 // ann_freq()``."""
    return 12 // ann_freq()


def is_payment_mth(t):
    """Whether an instalment falls in month ``t``: a pay month of the core's annuity,
    ``is_annuity_pay_month(t)``, or of its survivor's annuity, ``is_survivor_pay_month(t)``.

    Every ``annuity_cycle()`` months from *Rentenbeginn*, in the first month of each cycle
    in advance and in its last in arrears.
    """
    return is_annuity_pay_month(t) or is_survivor_pay_month(t)       # noqa: F821


def certain_floor(t):
    """gamma(t): 1 while the *Rentengarantiezeit* runs on after a death, 0 otherwise.

    The core's ``guarantee_runs_on(t)``: the guarantee runs in month t (from *Rentenbeginn*
    to ``guarantee_end_mth()``) and the form of the benefit on death lets the annuity run
    on.  Inside it the instalment of every policy that entered payment is payable **whether
    the annuitant is alive or not**, which is why it enters :func:`payment_factor` as the
    deaths in payment and not as a second stream.
    """
    if guarantee_runs_on(t):                                         # noqa: F821
        return 1.0
    return 0.0


def annuity_factor():
    """ä: the value at inception of one unit of instalment, on the tariff basis.

    The annuitant's leg is the core's *Rentenbarwert* at *Rentenbeginn* D,
    ``annuity_pv_of(D, ...)`` at the point's rhythm (``annuity_cycle``, ``annuity_timing``),
    its *Rentengarantiezeit* ``guarantee_period_m``, its term ``annuity_term_m`` and its
    escalation ``annuity_esc_rate``, at ``int_rate("prem")`` on the accesses of the annuity
    role for the purpose ``prem``; it values an annuity of 1 a year, so ``ann_freq()``
    times it values 1 a instalment, and the deferment discounts it by the first-order
    survival to D and ``v^(D/12)``.  The survivor's leg is :func:`survivor_factor`.  On a
    point with an interest stair (the core's ``int_step_id``, a row of *int_step_table.csv*)
    the leg is the core's ``annuity_pv_step_of``: the stair's own interest for its first
    months from D, the *Rechnungszins* after them; the deferment stays at the
    *Rechnungszins*.

    It is dimensionless and it is **not** the market's ``a12``:
    ``a12 = annuity_factor() / ann_freq()``.  It is a pricing quantity and stays
    acyclic — it depends on the tariff basis, the elected options and the tariff interest
    rate, and on nothing that depends on the projected path.  In particular it does not
    depend on ``surplus_use_payout``, so :func:`annuity_pp_derived` is invariant to it.

    On the bases of the premium's set: its interest ``int_rate("prem")`` and its costs
    ``param_basis("prem", ...)``.
    """
    start = annuity_start_mth()                                      # noqa: F821
    rate = int_rate("prem")                                          # noqa: F821
    pv = annuity_pv_step_of(start, annuity_cycle(), annuity_timing(),  # noqa: F821
                            guarantee_period_m(), annuity_term_m(),  # noqa: F821
                            annuity_esc_rate(), rate,                # noqa: F821
                            annuity_mort_access_basis("M", "prem"),  # noqa: F821
                            annuity_mort_access_basis("F", "prem"))  # noqa: F821
    deferred = tariff_lives(start, 1) * (1.0 + rate) ** (-start / 12.0)
    return deferred * ann_freq() * pv + survivor_factor()


def survivor_factor():
    """The value at inception of the *Hinterbliebenenrente* per unit of instalment.

    Each instalment of the survivor's annuity, in the annuity's rhythm from *Rentenbeginn*
    D on and lifelong (the core's ``is_survivor_pay_month``), at the instant
    ``annuity_pv_of`` values the annuitant's (``k cycle`` months after D in advance,
    ``(k + 1) cycle`` in arrears): ``survivor_share()`` times the escalation, discounted at
    ``int_rate("prem")``, times the first-order probability that the annuitant has died in
    payment, the survival to D less the survival to the instant (to the end of a
    *Zeitrente*, after which no death is one in payment), and that the second life lives.
    An instalment whose pay month lies inside the *Rentengarantiezeit* falls out where the
    guarantee runs on after the death (``guarantee_runs_on_death``): the survivor's annuity
    starts at its end.  The lives die independently **[std]**.  0.0 where no
    *Hinterbliebenenrente* is in force (``has_survivor``).  On a point with an interest stair
    the discount is the core's ``int_step_disc_at``, the stair's interest in its first months
    from D.
    """
    if not has_survivor():                                           # noqa: F821
        return 0.0
    start = annuity_start_mth()                                      # noqa: F821
    cycle = annuity_cycle()                                          # noqa: F821
    arrears = annuity_timing() == "arrears"                          # noqa: F821
    guarantee = guarantee_period_m() if guarantee_runs_on_death() else 0  # noqa: F821
    term = annuity_term_m()                                          # noqa: F821
    esc = annuity_esc_rate()                                         # noqa: F821
    rate = int_rate("prem")                                          # noqa: F821
    v = 1.0 / (1.0 + rate)
    stair = int_step_m() > 0                                         # noqa: F821
    share = survivor_share()
    alive_start = tariff_lives(start, 1)
    total = 0.0
    k = 0
    while True:
        pay_m = k * cycle + (cycle - 1 if arrears else 0)
        at = (k + 1) * cycle if arrears else k * cycle
        n = start + at
        if n >= proj_len():
            break
        if pay_m >= guarantee:
            died_at = n if term <= 0 else min(n, start + term)
            dead = alive_start - tariff_lives(died_at, 1)
            disc = int_step_disc_at(n, start, rate) if stair else v ** (n / 12.0)  # noqa: F821
            total += (share * (1.0 + esc) ** (k * cycle // 12) * disc
                      * dead * tariff_lives(n, 2))
        k += 1
    return total


def refund_units(t):
    """The guaranteed instalments paid by and including month ``t``, per unit of R, on the
    tariff's schedule: the pricing count of the *Kapitalrückgewähr*.

    0 before *Rentenbeginn* D; from it each pay month of the annuity's rhythm (the month
    ``k cycle`` after D in advance, its last month ``k cycle + cycle - 1`` in arrears, the
    pay months of the core's ``is_annuity_pay_month``), before the end of a *Zeitrente*,
    adds the escalation of its instalment, ``(1 + annuity_esc_rate()) ** (k cycle // 12)``.
    The month's own instalment counts as paid, as the core's refund counts it.  It depends
    on the elected options alone, never on the projected path.
    """
    start = annuity_start_mth()                                      # noqa: F821
    if t < start:
        return 0.0
    prev = refund_units(t - 1) if t > start else 0.0
    rel = t - start
    term = annuity_term_m()                                          # noqa: F821
    if term > 0 and rel >= term:
        return prev
    cycle = annuity_cycle()                                          # noqa: F821
    lag = cycle - 1 if annuity_timing() == "arrears" else 0          # noqa: F821
    if rel < lag or (rel - lag) % cycle != 0:
        return prev
    return prev + (1.0 + annuity_esc_rate()) ** ((rel - lag) // 12)  # noqa: F821


def annuity_pp_derived():
    """R: the *garantierte Rente* per instalment, struck at inception by equivalence.

    Where no refund is elected the equivalence is explicit::

        R = net_single_prem() / ( annuity_factor() x (1 + load_admin_annval_once) )

    Where ``annuity_death_form() == "premium_refund_less_annuity"`` it is **implicit**,
    because the death benefit is the *Einmalbeitrag* less the instalments already paid and
    a smaller annuity runs that refund off more slowly.  The equation

        g(R) = R ä (1 + beta) + sum_t v^(t/12) d~_a(t) max(SP - n(t) R, 0) = SP_net

    with ``n(t)`` the guaranteed instalments paid by month ``t`` per unit of R,
    :func:`refund_units`, is increasing in ``R`` on ``(0, R_max]`` with ``g(0) < SP_net``,
    so bisection on that interval converges; the sum is evaluated inline from the cached
    :func:`tariff_lives` path rather than through a cells parameterized by the trial ``R``,
    which is what keeps the solve out of the dependency graph.  No refund falls after the
    end of a *Zeitrente*.  The bisection is the product's; ä stands on the core's
    *Rentenbarwert* (:func:`annuity_factor`).  On a point with an interest stair the refund
    of month t is discounted by the core's ``int_step_disc_at``.

    **Computing R_max and then subtracting a refund cost computed at that annuity is a
    different — and wrong — answer**, and the difference is not a rounding.
    """
    a = annuity_factor()
    load = 1.0 + param_basis("prem", "load_admin_annval_once")       # noqa: F821
    r_max = net_single_prem() / (a * load)
    if annuity_death_form() == "none":
        return r_max
    rate = int_rate("prem")                                          # noqa: F821
    v = 1.0 / (1.0 + rate)
    stair = int_step_m() > 0                                         # noqa: F821
    start = annuity_start_mth()                                      # noqa: F821
    end = annuity_end_mth()                                          # noqa: F821
    sp = refund_base_pp()
    target = net_single_prem()
    disc = []
    dens = []
    paid = []
    for t in range(0, proj_len()):
        if end >= 0 and t >= end:
            break
        d = tariff_lives(t, 1) - tariff_lives(t + 1, 1)
        if d <= 0.0:
            continue
        disc.append(int_step_disc_at(t, start, rate) if stair        # noqa: F821
                    else v ** (t / 12.0))
        dens.append(d)
        paid.append(refund_units(t))
    lo = 0.0
    hi = r_max
    for it in range(200):
        mid = 0.5 * (lo + hi)
        g = mid * a * load
        for j in range(len(dens)):
            g += disc[j] * dens[j] * max(sp - paid[j] * mid, 0.0)
        if g > target:
            hi = mid
        else:
            lo = mid
        if hi - lo <= 1e-10:
            break
    return 0.5 * (lo + hi)


def refund_pv():
    """The value at inception of the *Kapitalrückgewähr* leg, on the tariff basis.

    ``sum_t v^(t/12) d~_a(t) max(SP - n(t) R, 0)`` at the struck ``R``, ``n(t)`` the
    guaranteed instalments paid by month ``t`` per unit of R, :func:`refund_units`, up to
    the end of a *Zeitrente*.  Zero where no refund is elected.  Published so that the
    pricing identity can be *seen* rather than only asserted: :func:`check_equivalence`
    closes ``net_single_prem()`` against ``R ä (1 + beta) + refund_pv()``, and on model
    point 3 the refund leg is a fifth of the *Nettoeinmalbeitrag*.  On a point with an
    interest stair discounted as :func:`annuity_pp_derived` discounts it.
    """
    if annuity_death_form() == "none":
        return 0.0
    rate = int_rate("prem")                                          # noqa: F821
    v = 1.0 / (1.0 + rate)
    stair = int_step_m() > 0                                         # noqa: F821
    start = annuity_start_mth()                                      # noqa: F821
    end = annuity_end_mth()                                          # noqa: F821
    sp = refund_base_pp()
    r = annuity_pp_derived()
    total = 0.0
    for t in range(0, proj_len()):
        if end >= 0 and t >= end:
            break
        d = tariff_lives(t, 1) - tariff_lives(t + 1, 1)
        if d <= 0.0:
            continue
        disc = int_step_disc_at(t, start, rate) if stair else v ** (t / 12.0)  # noqa: F821
        total += disc * d * max(sp - refund_units(t) * r, 0.0)
    return total


def surplus_init_pct():
    """u0: the *Überschussrente* at outset, as a fraction of the *garantierte Rente*.

    Read from *surplus_scale_table.csv* at ``surplus_use_payout()``.  **[std]** — no
    *Überschussanteilsatz* was established at any carrier for any year.
    """
    return float(
        data.surplus_scale_table_dict()["surplus_init_pct"][surplus_use_payout()])   # noqa: F821


def surplus_growth():
    """psi: the annual increase in the *Überschussrente*, at the policy anniversary.

    Read from *surplus_scale_table.csv* at ``surplus_use_payout()``.  **[std]** — the shape is
    established and no level is.
    """
    return float(
        data.surplus_scale_table_dict()["surplus_growth"][surplus_use_payout()])   # noqa: F821


def annuity_guar_inst_pp(t):
    """R: the *garantierte Rente* per instalment, before the escalation — level for life.

    ``annuity_inst_pp_init()`` where the model point carries one, else
    :func:`annuity_pp_derived`.  It is immutable: § 163 VVG is the only channel by which a
    German insurer could change it after conclusion, it is narrow, and the courts have
    narrowed it further by holding a low-interest phase to be entrepreneurial risk that
    cannot be passed to policyholders.  It takes ``t`` because the notes' ``R`` does; an
    agreed escalation ``annuity_esc_rate`` acts on it in the core's instalment
    ``payout_guar_inst_pp(t)``.

    The cell is an instalment by month and has ``inst`` in its name; ``result_pols()``
    publishes it under the label ``annuity_guar_pp``, as before.  ``annuity_guar_pp`` without
    ``inst`` is the model point's column, a guaranteed annuity of a year a contract may
    state, which no formula reads.
    """
    r = annuity_inst_pp_init()
    if r > 0.0:
        return r
    return annuity_pp_derived()


def surplus_on_total():
    """True for the forms of the *Ueberschussverwendung* whose increase acts on the whole annuity.

    ``surplus_use_payout() in ("volldynamisch", "gewinnrente_dynamik", "rentenerhoehung",
    "teildynamisch")``: the rising (fully dynamic) form, the Gewinnrente with additional
    dynamics, the pure annual increase and the teildynamic mixed form rise the whole annuity,
    the guaranteed one included, by psi at each anniversary of *Rentenbeginn*.  The first and
    the last have no additional annuity at *Rentenbeginn*; the Gewinnrente opens with the
    share ``surplus_init_pct``, and the teildynamic form opens with the same share, its
    additional annuity paid at once.  False for ``none``, ``konstant`` and ``fallend``, whose
    increase acts on the additional annuity alone.
    """
    return surplus_use_payout() in ("volldynamisch", "gewinnrente_dynamik", "rentenerhoehung",
                                    "teildynamisch")


def annuity_surp_pp(t):
    """U(t): the *Überschussrente* instalment in month ``t``, before the escalation.

    From *Rentenbeginn* on (the core's ``annuity_months(t)`` 0 or more), 0 before it.  On a
    point in payment that states it (``annuity_sur_pp_init()`` above 0) the stated annual
    amount over the instalments a year, ``annuity_sur_pp_init() / ann_freq()``, at the
    valuation date, rising by psi at each anniversary of *Rentenbeginn* after it; else
    derived from inception, ``R u0 (1 + psi)^(annuity_months(t) // 12)``, rising at each
    anniversary of *Rentenbeginn* on the month clock.  Two properties, both asserted by
    :func:`check_annuity_roll_fwd`.  It steps at the anniversary, so it is constant across
    each block of twelve months and compounding it monthly is a listed pitfall.  And on a
    rising form (psi not negative) it **ratchets**: an increment bought as paid-up annuity
    under the *Bonusrente* mechanic does not come back off.  On the falling form
    (``fallend``, psi negative) it does not ratchet: the surplus annuity falls by the factor
    ``1 + psi`` at each anniversary, and the total annuity falls with it.

    It is an **insurer-discretionary current** quantity and never a guaranteed cash flow.
    A projection of it is a central estimate of a stream the insurer may reduce — the
    *konstante Überschussrente* included, which is exactly what the consumer literature
    warns about — and the notes' sensitivity section prices that downside rather than the
    base run reserving for it.

    Where :func:`surplus_on_total` is true (``volldynamisch``, ``gewinnrente_dynamik``,
    ``rentenerhoehung`` or ``teildynamisch``) the increase acts on the whole annuity, not on
    an additional annuity: with ``R = annuity_guar_inst_pp(t)`` the
    instalment is ``R ((1 + u0) (1 + psi)^(annuity_months(t) // 12) - 1)``, so ``u0`` of 0
    gives no additional annuity at *Rentenbeginn* and ``R + U(t)`` is ``R`` times
    ``(1 + psi)^k``.  On the teildynamic form ``u0`` is 0.10 and ``psi`` 1.0 %, so the
    additional annuity at *Rentenbeginn* is ``0.10 R`` and the whole annuity rises by 1.0 %
    at each anniversary.  On a point in payment that states ``annuity_sur_pp_init()`` the stated
    amount is added to ``R`` and the sum rises by psi at each anniversary after the valuation
    date.  The reserve still values the guaranteed annuity alone.
    """
    months = annuity_months(t)                                       # noqa: F821
    if months < 0:
        return 0.0
    if surplus_on_total():
        r = annuity_guar_inst_pp(t)
        if is_payout_init() and annuity_sur_pp_init() > 0.0:        # noqa: F821
            steps = max(0, months // 12 - annuity_duration_m_init() // 12)
            return ((r + annuity_sur_pp_init() / ann_freq())         # noqa: F821
                    * (1.0 + surplus_growth()) ** steps - r)
        return r * ((1.0 + surplus_init_pct())
                    * (1.0 + surplus_growth()) ** (months // 12) - 1.0)
    if is_payout_init() and annuity_sur_pp_init() > 0.0:            # noqa: F821
        steps = max(0, months // 12 - annuity_duration_m_init() // 12)
        return (annuity_sur_pp_init() / ann_freq()                   # noqa: F821
                * (1.0 + surplus_growth()) ** steps)
    return (annuity_guar_inst_pp(t) * surplus_init_pct()
            * (1.0 + surplus_growth()) ** (months // 12))


def annuity_pp(t):
    """A(t): the total instalment, ``(annuity_guar_inst_pp(t) + annuity_surp_pp(t))`` times
    the escalation ``annuity_esc_factor(t)`` of the core.

    Only the guaranteed term is a promise.  A model publishing the guaranteed annuity alone
    models less than the payment: on typical market designs the *Überschussrente* is 15 %
    to 25 % of it.  Defined in every month; the streams pay the core's instalments
    ``payout_guar_inst_pp(t)`` and ``payout_sur_inst_pp(t)`` in the pay months.
    """
    return ((annuity_guar_inst_pp(t) + annuity_surp_pp(t))
            * annuity_esc_factor(t))                                 # noqa: F821


def payout_guar_pp():
    """The guaranteed annuity per policy and month at *Rentenbeginn*: R over the months of
    an instalment, ``annuity_guar_inst_pp / annuity_cycle()``.

    On a point in payment the instalment of the valuation date, ``annuity_pp_init()`` over
    the instalments a year (:func:`annuity_inst_pp_init`), else the instalment the
    equivalence strikes.  The core's instalment ``payout_guar_inst_pp(t)`` takes it times
    the share annuitised (1), the escalation and the months of the instalment.

    Override reason: the guaranteed annuity is the instalment R struck by equivalence or
    stated in payment, products/sofortrente/technical-notes.md:85
    """
    return annuity_guar_inst_pp(t_start()) / annuity_cycle()         # noqa: F821


def payout_sur_pp():
    """The *Überschussrente* per policy and month at *Rentenbeginn*, or at the valuation date
    on a point in payment: U of that month over the months of an instalment.

    Override reason: the *Überschussrente* is struck by the *Überschussverwendung* of the
    payout, products/sofortrente/technical-notes.md:85
    """
    first = max(t_start(), annuity_start_mth())                      # noqa: F821
    return payout_sur_pp_mth(first)


def payout_sur_pp_mth(t):
    """The *Überschussrente* a month in month t before the escalation: U of the month,
    :func:`annuity_surp_pp`, over the months of an instalment.

    Override reason: the *Überschussrente* is redeclared once a payout year by the
    *Überschussverwendung* of the payout, products/sofortrente/technical-notes.md:85
    """
    return annuity_surp_pp(t) / annuity_cycle()                      # noqa: F821


def annuitant_alive(t):
    """l_a(t) of a payment: the probability that the annuitant lives at the start of month t.

    :func:`lives_if` of the annuitant; 0.0 on a point in the run-off of the guarantee at the
    valuation date (``claim_status`` ``guarantee_runoff``), whose annuitant has died.
    """
    if claim_status() == "guarantee_runoff":                         # noqa: F821
        return 0.0
    return lives_if(t, 1)


def payout_lives_start():
    """The probability that the annuitant lives at *Rentenbeginn*, or at the valuation date
    where that is later: the weight of the policies that enter payment.

    1.0 on a point in the run-off of the guarantee at the valuation date and on one whose
    *Hinterbliebenenrente* is in payment (``survivor_annuity``), every one of whose policies
    has been in payment and whose annuitant has died.  Every death in payment, the base of
    the guarantee paid on and of the survivor's annuity, is a part of it.
    """
    s = claim_status()                                               # noqa: F821
    if s == "guarantee_runoff" or s == "survivor_annuity":
        return 1.0
    return lives_if(max(t_start(), annuity_start_mth()), 1)          # noqa: F821


def payout_died_share(t):
    """The probability that the annuitant has died in payment before month t, per policy.

    :func:`payout_lives_start` less the survival to month t, or to the end of a *Zeitrente*
    where that lies before, since a death after it is none in payment; 0.0 before
    *Rentenbeginn* and while the payout is suspended (the core's ``is_payout_suspended``),
    a death in the suspension being none in payment.  The independent rebuild of the core's
    count ``pols_payout_died(t)`` over ``pols_if_init()``.
    """
    if annuity_months(t) < 0 or is_payout_suspended(t):              # noqa: F821
        return 0.0
    end = annuity_end_mth()                                          # noqa: F821
    u = t if end < 0 or t < end else end
    return payout_lives_start() - annuitant_alive(u)


def pols_payout(t):
    """The policies in payment in month t whose annuitant lives: ``pols_if_init() x
    l_a(t)``.

    In the months the core's phase is ``annuity`` and the annuity in payment
    (``is_in_payout``), 0.0 in every other month: the annuitant's survival
    :func:`lives_if` from the valuation date, the only decrement being death.

    Override reason: ``pols_if`` is the probability that a payment obligation remains, not
    the count of the living annuitants, products/sofortrente/technical-notes.md:394
    """
    if claim_status_mth(t) != "annuity" or not is_in_payout(t):      # noqa: F821
        return 0.0
    return pols_if_init() * lives_if(t, 1)                           # noqa: F821


def has_survivor():
    """Whether the contract pays a *Hinterbliebenenrente*: ``survivor_share()`` above 0 and
    the second life alive at the valuation date, the core's ``life2_alive_init()`` 1.

    Override reason: the survivor's annuity of the product hangs on its share and the second
    life's state, not on the column ``lives``, products/sofortrente/technical-notes.md:106
    """
    if survivor_share() <= 0.0:                                      # noqa: F821
        return False
    return life2_alive_init() == 1                                   # noqa: F821


def prob_alive2_annuity(t):
    """l_s(t): the probability that the second life lives at the start of month t,
    :func:`lives_if` of the second life.

    Override reason: the second life's survival is the product's best-estimate path on its
    generational surface, alive at the valuation date wherever a survivor's annuity is in
    force, products/sofortrente/technical-notes.md:665
    """
    return lives_if(t, 2)


def payout_prem_cum_pp(t):
    """The premiums paid per policy, the base of the *Kapitalrückgewähr*: the
    *Einmalbeitrag*, or under ``partial`` its share, ``refund_base_pp()``, in every month.

    Override reason: the single premium is the whole consideration, paid at conclusion, also
    on a point in force before the valuation date, products/sofortrente/technical-notes.md:834
    """
    return refund_base_pp()


def payout_annuity_paid_init():
    """The guaranteed instalments paid per policy before the valuation date, in euros.

    The model point's ``annuity_paid_cum_pp_init`` where it is above 0; on its neutral value
    0 derived, as the product counted them before it read the column: the core's guaranteed
    instalments ``payout_guar_inst_pp(m)`` of the months from *Rentenbeginn* to the month
    before the valuation date, at the stated amount.
    """
    paid = annuity_paid_cum_pp_init()                                # noqa: F821
    if paid > 0.0:
        return paid
    if not has_annuity_start():                                      # noqa: F821
        return 0.0
    return sum(payout_guar_inst_pp(m)                                # noqa: F821
               for m in range(annuity_start_mth(), t_start()))       # noqa: F821


def payout_annuity_cum_pp(t):
    """C(t): the **guaranteed** instalments paid per policy to and including month ``t``.

    :func:`payout_annuity_paid_init` before ``t_start()``, then the core's guaranteed
    instalment of each month, ``payout_guar_inst_pp(t)``, added.  It includes the instalment
    due at ``t`` itself, because that instalment was paid in the month in which the death
    occurs.  It accumulates the **guaranteed** annuity and not the total one **[std]**: a
    guaranteed benefit cannot be defined by reference to a discretionary quantity, so the
    refund is invariant to ``surplus_use_payout``.

    Override reason: the *Kapitalrückgewähr* deducts the guaranteed instalments alone,
    products/sofortrente/model.md:128
    """
    if t < t_start():                                                # noqa: F821
        return payout_annuity_paid_init()
    return payout_annuity_cum_pp(t - 1) + payout_guar_inst_pp(t)     # noqa: F821


def cum_annuity_guar_pp(t):
    """C(t): the **guaranteed** instalments paid to and including month ``t``, the core's
    ``payout_annuity_cum_pp(t)`` as this product overrides it; published in ``result_pols``.
    """
    return payout_annuity_cum_pp(t)


def refund_pp(t):
    """K(t): the *Kapitalrückgewähr* payable on a death during month ``t``.

    Identically zero where no refund is elected.  In payment the core's
    ``annuity_refund_pp(t)``, ``max(prem_gross_level_pp() - C(t), 0)`` on this product's
    premiums and guaranteed instalments paid (:func:`payout_prem_cum_pp`,
    :func:`payout_annuity_cum_pp`).  It starts at the whole *Einmalbeitrag* and runs to
    nothing over roughly the period in which the annuitant recovers the capital nominally.

    During an *Aufschubzeit* (the core's ``annuity_months(t)`` below 0) no instalment has
    been paid, and the refund is the whole *Einmalbeitrag*: the *Beitragsrückgewähr* on
    death before *Rentenbeginn* falls out of the same rule without a second mechanic.
    """
    if annuity_death_form() == "none":
        return 0.0
    if has_annuity_start() and annuity_months(t) < 0:                # noqa: F821
        return payout_prem_cum_pp(t)
    return annuity_refund_pp(t)                                      # noqa: F821


def payment_factor(t):
    """F(t): instalments expected to be payable at ``t``, per unit of ``pols_if_init()``.

    In a pay month of the annuity ``l_a(t) + gamma(t) D(t)``, with ``D(t)`` the deaths in
    payment :func:`payout_died_share`; in a pay month of the survivor's annuity, where one is
    in force, ``delta D(t) l_s(t) (1 - gamma(t))`` added.

    The deaths inside the guarantee are what makes the *Rentengarantiezeit* a certain floor
    rather than a second stream: inside it the full instalment goes out to those who entered
    payment whether the annuitant is alive or not.  The survivor's leg is gated by
    ``(1 - gamma(t))`` for the same reason, and its ``D(t) l_s(t)`` is the probability that
    the annuitant has died in payment and the second life is alive, **assuming
    independence [std]** — real joint lives are positively dependent, so this overstates
    the joint-life annuity value and understates the rider's cost.

    It is rebuilt from the survival paths, not from the core's counts, so
    :func:`check_payment_factor` holds the streams to it.  ``delta`` is the core's
    :func:`survivor_share`.  60 % and 100 % are the market's two standard levels; no
    carrier's menu was established.  The German market treats the survivor's annuity as a
    *Zusatzversicherung* — a rider with its own condition set — which is why it is a gated
    leg here rather than a term in the main annuity's benefit formula.
    """
    g = certain_floor(t)
    f = 0.0
    if is_annuity_pay_month(t):                                      # noqa: F821
        f = annuitant_alive(t) + g * payout_died_share(t)
    if has_survivor() and is_survivor_pay_month(t):                  # noqa: F821
        f = f + (survivor_share() * payout_died_share(t)
                 * prob_alive2_annuity(t) * (1.0 - g))               # noqa: F821
    return f


def annuitant_due(t):
    """Whether a living annuitant can still be paid in month t: no *Zeitrente* or month t
    before its end, the core's ``annuity_end_mth()``."""
    end = annuity_end_mth()                                          # noqa: F821
    return end < 0 or t < end


def pols_if(t):
    """The probability that a **payment obligation remains** at the start of month ``t``.

    Not a policy count.  It is 1 while the guarantee period runs or the annuitant is alive,
    and it stays positive after the annuitant's death for as long as a *Hinterbliebenenrente*
    can still come into payment::

        pols_if_init x min( 1, l_a(t) 1{due} + gamma(t) D(t) + 1{delta > 0} D(t) l_s(t) )

    with ``D(t)`` the deaths in payment (:func:`payout_died_share`) and ``1{due}`` the
    annuitant still to be paid (:func:`annuitant_due`).  That is the weight the per-policy
    maintenance expense is carried on, which is what the name means everywhere else in this
    library — the exposure at the **start** of period ``t``, and the weight on that same
    ``result_cf()`` row's cash flows.  At the frame's first row it is ``pols_if_init()``
    exactly on a point whose annuitant lives.  The ``min`` closes the one case where the
    terms would otherwise overlap: a joint-life contract inside its guarantee period,
    where the full instalment is already going out.

    There is no lapse, surrender or paid-up exit to net off it.  The only decrement is
    death.

    Override reason: the weight is the probability that any payment obligation remains over
    two lives and the guarantee period, not a policy count,
    products/sofortrente/technical-notes.md:394
    """
    x = annuitant_alive(t) if annuitant_due(t) else 0.0
    died = payout_died_share(t)
    x = x + certain_floor(t) * died
    if has_survivor():                                               # noqa: F821
        x = x + died * prob_alive2_annuity(t)                        # noqa: F821
    return pols_if_init() * min(1.0, x)


def prem_due(t):
    """Whether the premium falls due in month t: ``t == 0``, the *Einmalbeitrag*'s month.

    The single premium is paid once, at inception, where it flows, the core's
    ``prem_flows(t)``, which no state stops for a single premium.  This cell is the only
    source of a zero for the end of the premium term, here the one payment:
    :func:`prem_inst_pp` reads it and does not test the month itself.
    """
    return t == 0 and prem_flows(t)                                  # noqa: F821


def prem_inst_pp(t):
    """The *Einmalbeitrag* per policy, at the start of month 0 and nowhere else.

    ``prem_gross_level_pp()`` where :func:`prem_due` makes it payable, at ``t = 0``; the
    core's :func:`premiums` weights it by :func:`pols_prem`.  An in-force model point's
    frame does not contain ``t = 0``, so it collects nothing: the premium was paid before
    the valuation date and counting it again is a listed pitfall.

    There is no premium stream, no *Beitragsdynamik* and no *Ratenzahlungszuschlag* on this
    product — the whole consideration is paid once.

    Override reason: the *Einmalbeitrag* is paid once, at ``t = 0``,
    products/sofortrente/technical-notes.md:813
    """
    if not prem_due(t):
        return 0.0
    return prem_gross_level_pp()


def pols_prem(t):
    """The count the *Einmalbeitrag* is paid by, ``pols_if_init()``.

    Override reason: ``pols_if`` is the probability that a payment obligation remains, not
    a count, so the premium is weighted by the count the point stands for,
    products/sofortrente/technical-notes.md:401
    """
    return pols_if_init()


def annuity_payments(t, kind=None):
    """Instalments paid to a living payee in month ``t``, by kind; the total when omitted.

    ``"ANNUITANT"``
        the instalments paid to the living annuitants, the core's ``claims_annuity(t)`` and
        ``claims_annuity_bonus(t)``: the guaranteed and the surplus instalment of the pay
        month times ``pols_payout(t)``, ``pols_if_init x l_a(t)``.

    ``"SURVIVOR"``
        the *Hinterbliebenenrente*, the core's ``claims_survivor(t)``: the share
        ``survivor_share`` of the instalments times the policies whose annuitant has died in
        payment and whose second life lives, 0 while the guarantee runs on after the death.
        Zero throughout wherever ``survivor_share() == 0``.

    Payments to a *beneficiary* inside the guarantee period are not here: they are
    ``claims(t, "GUARANTEE")``, because they are paid on the strength of a death rather
    than of survival.  Splitting the stream that way separates annuity outgo from death
    outgo, which is the shape of the product, and it puts the two commonest errors — the
    additive certain floor and the survivor paid on top of the guarantee — in a column
    rather than in a total.
    """
    if kind is None:
        return sum(annuity_payments(t, k) for k in ("ANNUITANT", "SURVIVOR"))
    if kind == "ANNUITANT":
        return claims_annuity(t) + claims_annuity_bonus(t)           # noqa: F821
    if kind == "SURVIVOR":
        return claims_survivor(t)                                    # noqa: F821
    raise ValueError("invalid kind")


def claim_kinds():
    """The two death benefit kinds of :func:`claims`: ``GUARANTEE`` and ``REFUND``.

    There is no ``"LAPSE"`` or ``"SURRENDER"`` kind, at any duration, and no
    surrender-value cells anywhere in this model: once the *Rentenbezug* has begun the
    contract cannot be terminated, so § 169 VVG is displaced and there is nothing to pay.

    Override reason: the claim columns are the guarantee and the refund,
    products/sofortrente/technical-notes.md:857
    """
    return ("GUARANTEE", "REFUND")


def claims_other(t, kind):
    """Death outgo in month ``t`` of the kinds ``"GUARANTEE"`` and ``"REFUND"``.

    ``"GUARANTEE"``
        the instalment paid to the beneficiaries of an annuitant who has died inside the
        *Rentengarantiezeit*: the core's ``claims_guarantee(t)``, the guaranteed instalment
        times the run-off count ``pols_guar_runoff(t)``, and the instalment from surplus
        ``payout_sur_inst_pp(t)`` on the same count, the beneficiaries being paid the whole
        instalment.  The instalments continue as they fall due; a commuted settlement of the
        *Restgarantiezeit* exists in the market, its basis was not established at any
        carrier, and it is deliberately not implemented.

    ``"REFUND"``
        the *Kapital-* / *Beitragsrückgewähr*: in payment the core's ``payout_refund(t)``,
        the refund per death times the deaths in payment, during the *Aufschubzeit*
        ``pols_if_init x K(t) x d_a(t)``, each settled on deaths **during** month ``t``.

    Raises ``ValueError`` for any other kind.

    Override reason: the guarantee instalment, products/sofortrente/technical-notes.md:820,
    and the refund, products/sofortrente/technical-notes.md:834, are the core's streams of
    the payout, the beneficiaries paid the instalment from surplus too and the refund paid
    in the deferment
    """
    if kind == "GUARANTEE":
        paid = claims_guarantee(t)                                   # noqa: F821
        sur = payout_sur_inst_pp(t)                                  # noqa: F821
        if sur == 0.0:
            return paid
        return paid + sur * pols_guar_runoff(t)                      # noqa: F821
    if kind == "REFUND":
        if has_annuity_start() and annuity_months(t) < 0:            # noqa: F821
            return pols_if_init() * refund_pp(t) * lives_death(t, 1)  # noqa: F821
        return payout_refund(t)                                      # noqa: F821
    raise ValueError("invalid kind")


def expense_acq_sp_rate():
    """The acquisition expense incurred at ``t = 0`` as a rate of the single premium.

    Zero on a *Nettotarif* (``is_net_tariff()``): the acquisition expense is then the fixed
    amount ``expense_acq_pp_once`` per contract alone, no share of the *Einmalbeitrag*.
    Otherwise ``expense_acq_makler_sp_once`` (3.5 %) on a makler contract that is not a
    *Nettotarif* (:func:`is_makler`), else ``expense_acq_sp_once`` (2.0 %).  The fixed amount
    ``expense_acq_pp_once`` per contract is the same on every channel.
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if is_makler():
        return param("expense_acq_makler_sp_once")                   # noqa: F821
    return param("expense_acq_sp_once")                              # noqa: F821


def stamm_factor():
    """The share of a rule that falls once per contract and not per slice: 1.0 on the
    *Stammscheibe* of the contract, 0.0 on every other slice.

    ``is_stamm_slice()`` read as a factor, so that a per-contract expense is multiplied by it
    and the slices that are not the *Stammscheibe* (a *Dynamik*, a *Zuzahlung*, a
    *Nachversicherung* or any other slice) carry none of it. A point of the slice ``stamm``
    is 1.0, and no error is raised on any point.

    Read by :func:`expenses_acq` for the fixed acquisition expense per contract and by
    :func:`expenses_maint` for the maintenance expense, the costs the insurer incurs once per
    contract and not per euro of premium, docs/core.md, "The contract and its slices", rule 2.
    """
    return 1.0 if is_stamm_slice() else 0.0                          # noqa: F821


def expenses_acq(t):
    """The acquisition expense at ``t = 0`` only,
    ``pols_if_init (expense_acq_sp_rate SP + expense_acq_pp_once stamm_factor())``.

    The fixed amount ``expense_acq_pp_once`` falls once per contract, so it is carried by the
    *Stammscheibe* alone (:func:`stamm_factor`); the share of the *Einmalbeitrag* is a rate on
    the point's own premium and is not multiplied by it.

    The acquisition term appears at ``t = 0`` only, and therefore not at all on an in-force
    point.  All three expense terms are **[std]** — no expense parameter was established at
    any carrier.  These are the expenses *incurred*; on a makler contract that is not a
    *Nettotarif* there is no rate at all, the expense being the fixed amount alone; on a makler
    contract that is not a *Nettotarif* the rate is ``expense_acq_makler_sp_once``, 3.5 %
    (:func:`expense_acq_sp_rate`).  The two tariff *loadings*, ``load_acq_sp_once`` (or ``load_acq_makler_sp_once`` on a
    makler contract) and ``load_admin_annval_once``, are pricing parameters and appear
    only in the equivalence.  Keeping them apart is the point of the split: the gap between
    them is the modelled *Kostenüberschuss*, and a user replacing one set must replace the
    other with it or the modelled profit moves silently.

    Override reason: the acquisition expense is a rate on the single premium plus a fixed
    amount at ``t = 0``, products/sofortrente/technical-notes.md:838
    """
    if t == 0:
        return pols_if_init() * (expense_acq_sp_rate()                # noqa: F821
                                 * prem_gross_level_pp()
                                 + param("expense_acq_pp_once") * stamm_factor())  # noqa: F821
    return 0.0


def expenses_maint(t):
    """The maintenance expense, ``(expense_admin_pp_ann / 12) inflation_factor(t) pols_if(t)``,
    with ``expense_admin_defer_pp_ann`` in place of ``expense_admin_pp_ann`` in a month of the
    *Aufschubzeit*, the phase before *Rentenbeginn* that :func:`in_deferment` gives.

    The rule asks the question of the month and reads no ``claim_status`` of its own. On a
    point whose month is in payment, ``in_deferment`` is false and the maintenance is the one
    of the table; the tariff loadings are unchanged.

    The maintenance expense is a cost per contract, so it falls on the *Stammscheibe* alone and
    is multiplied by :func:`stamm_factor`; a slice that is not the *Stammscheibe* carries none
    of it.

    Override reason: maintenance is a twelfth of the annual amount, inflated, on the
    obligation weight, and in the *Aufschubzeit* the rate of its own,
    products/sofortrente/technical-notes.md:839
    """
    if in_deferment(t):                                              # noqa: F821
        annual = param("expense_admin_defer_pp_ann")                 # noqa: F821
    else:
        annual = param("expense_admin_pp_ann")                       # noqa: F821
    return (annual / 12.0) * inflation_factor(t) * pols_if(t) * stamm_factor()


def expenses_claim(t):
    """The payment run, ``expense_pay_pp_inst inflation_factor(t) pols_if_init payment_factor(t)``.

    In a pay month, zero in the others.  The per-instalment term is weighted by
    :func:`payment_factor` rather than by :func:`pols_if`, and that is not a slip: a
    survivor's annuity in payment is a **second** payment run, and inside the guarantee the
    beneficiary's instalment costs the same to pay as the annuitant's.

    Override reason: the payment expense falls per instalment paid, weighted by the
    payment factor, products/sofortrente/technical-notes.md:840
    """
    if is_payment_mth(t):
        return (param("expense_pay_pp_inst") * inflation_factor(t)       # noqa: F821
                * pols_if_init() * payment_factor(t))
    return 0.0


def instalments_expected(t):
    """The instalments expected to go out in month ``t``, rebuilt from the survival paths:
    ``pols_if_init`` times the annuity's instalment ``payout_guar_inst_pp(t) +
    payout_sur_inst_pp(t)`` times ``l_a(t) + gamma(t) D(t)``, and the survivor's
    instalment ``survivor_guar_inst_pp(t) + survivor_sur_inst_pp(t)`` times
    ``D(t) l_s(t) (1 - gamma(t))`` where a survivor's annuity is in force.

    The two checks of the split hold the published legs to it (:func:`check_payment_factor`,
    :func:`check_net_cf`).
    """
    g = certain_floor(t)
    died = payout_died_share(t)
    inst = payout_guar_inst_pp(t) + payout_sur_inst_pp(t)            # noqa: F821
    paid = inst * (annuitant_alive(t) + g * died)
    if has_survivor():                                               # noqa: F821
        surv = survivor_guar_inst_pp(t) + survivor_sur_inst_pp(t)    # noqa: F821
        paid = paid + surv * died * prob_alive2_annuity(t) * (1.0 - g)  # noqa: F821
    return pols_if_init() * paid


def liability_cf(t):
    """The liability cash flow of month ``t``, **outgo positive** — the notes' orientation.

    ``annuity_payments(t) + claims(t) + expenses(t) - premiums(t)``.  The orientation a
    valuation layer consumes: a Solvency II best estimate is ``sum v(t) liability_cf(t)``
    over the relevant risk-free term structure, plus a risk margin.  Published as a column
    beside :func:`net_cf` so the sign convention is verifiable in the frame rather than
    only in prose.

    Override reason: the liability cash flow is the notes' outgo-positive stream, annuity
    payments, claims and expenses less the premium, products/sofortrente/technical-notes.md:850
    """
    return annuity_payments(t) + claims(t) + expenses(t) - premiums(t)


def net_cf(t):
    """The same stream as :func:`liability_cf`, **income positive**: ``-liability_cf(t)``.

    The library-wide sign.  The *Einmalbeitrag* in; instalments, death benefits and
    expenses out.  The shape to expect on a new-business point is one large positive month
    at ``t = 0`` — the whole *Einmalbeitrag* against one instalment and the acquisition
    expense — and a long negative tail decaying with survival.  The tail is what a
    *Deckungsrückstellung* is held against; this model does not compute one.

    Override reason: the net cash flow is the negative of the outgo-positive liability cash
    flow, products/sofortrente/technical-notes.md:851
    """
    return -liability_cf(t)


def check_net_cf_resid(t):
    """The cash flow statement's reconciliation residual in month ``t``; zero everywhere.

    ``net_cf(t)`` less ``premiums(t) - instalments_expected(t) - claims(t, "REFUND") -
    expenses(t)``.

    **Not a restatement of the definition.**  :func:`net_cf` reaches the instalment outgo
    through the published legs — :func:`annuity_payments` on the core's counts and
    ``claims(t, "GUARANTEE")`` — while this rebuilds it from the survival paths
    (:func:`instalments_expected`).  So what the identity asserts is that the split into
    those legs is **exhaustive and non-overlapping**: a survivor's annuity paid on top of a
    guaranteed instalment, or a guarantee counted additively, leaves a residual here.

    Override reason: the instalment outgo is rebuilt through the survival paths, not
    through the published legs, products/sofortrente/model.md:328
    """
    return net_cf(t) - (premiums(t) - instalments_expected(t)        # noqa: F821
                        - claims(t, "REFUND") - expenses(t))         # noqa: F821


def check_net_cf_scale(t):
    """The scale of :func:`check_net_cf`'s tolerance: the book's single premium, at least 1.

    :func:`check_net_cf` is true when the cash flow statement reconciles in every projected
    month.

    The library's first ruling: every model reconciles its own headline number in code and
    not only in prose.  No argument, one bool over all ``t``;
    :func:`check_net_cf_resid` gives the signed residual of the month that failed.

    Override reason: the statement is checked relative to the single premium of the book,
    products/sofortrente/technical-notes.md:882
    """
    return max(prem_gross_level_pp() * pols_if_init(), 1.0)                  # noqa: F821


def check_lives_roll_fwd_resid(t):
    """The survival roll-forward residual at month ``t``; zero everywhere.

    ``lives_if(t + 1, life) - lives_if(t, life) (1 - mort_rate_mth(t, life))``, taken for
    whichever life gives the larger absolute value so that two lives cannot cancel.  What
    it catches is a **misindexed recursion** — rolling forward with ``q(t + 1)`` or reading
    the monthly rate at the wrong end of the month.
    """
    lives = [1]
    if survivor_share() > 0.0:
        lives.append(2)
    vals = [lives_if(t + 1, life)
            - lives_if(t, life) * (1.0 - mort_rate_mth(t, life))
            for life in lives]
    return max(vals, key=abs)


def check_lives_roll_fwd():
    """True when the survival path rolls forward and the decrements close, for every life.

    Two identities, and the second is the one that is more than a telescope of the first:
    ``sum_t lives_death(t, life) + lives_if(n, life) == lives_if(t_start(), life)``, the
    sum taken over ``t = t_start() ... n - 1`` and the tail read at the frame's exclusive
    end ``n = proj_len()``,
    built by direct summation over the death cells with no reference to the recursion that
    produced them.  Death is the only decrement in this product — there is no lapse, no
    paid-up conversion and no option exercise — so this is the whole closure identity, and
    a life that leaves and reappears fails here rather than in a cash flow.
    """
    tol = roll_fwd_tol() * max(pols_if_init(), 1.0)                  # noqa: F821
    if not all(abs(check_lives_roll_fwd_resid(t)) <= tol
               for t in range(t_start(), proj_len())):
        return False
    lives = [1]
    if survivor_share() > 0.0:
        lives.append(2)
    for life in lives:
        deaths = sum(lives_death(t, life)
                     for t in range(t_start(), proj_len()))
        closure = (deaths + lives_if(proj_len(), life)
                   - lives_if(t_start(), life))
        if abs(closure) > tol:
            return False
    return True


def check_annuity_roll_fwd_resid(t):
    """The *Überschussrente* step residual at month ``t``; zero everywhere.

    ``annuity_surp_pp(t) - annuity_surp_pp(t - 1) x (1 + psi)^{1 at an anniversary}``,
    inside the payment phase, the anniversary of *Rentenbeginn* on the month clock
    (``annuity_months(t) % 12 == 0``).  It asserts that the increase falls at the
    anniversary and nowhere else: compounding the surplus monthly, which is the obvious
    wrong reading of an annual rate on a monthly grid, leaves a residual at every month
    that is not one.  Where :func:`surplus_on_total` is true (``volldynamisch``,
    ``gewinnrente_dynamik``, ``rentenerhoehung`` or ``teildynamisch``) the step is
    checked on the whole annuity: with ``r = annuity_guar_inst_pp(t)`` the residual is
    ``(r + U(t)) - (r + U(t - 1)) x step``.
    """
    if t <= max(t_start(), annuity_start_mth()):                     # noqa: F821
        return 0.0
    step = (1.0 + surplus_growth()) if annuity_months(t) % 12 == 0 else 1.0  # noqa: F821
    if surplus_on_total():
        r = annuity_guar_inst_pp(t)
        return (r + annuity_surp_pp(t)) - (r + annuity_surp_pp(t - 1)) * step
    return annuity_surp_pp(t) - annuity_surp_pp(t - 1) * step


def check_annuity_roll_fwd():
    """True when the *Überschussrente* steps only at anniversaries and, on a rising form, the annuity ratchets.

    The second half is the *Bonusrente* mechanic stated arithmetically:
    ``annuity_pp(t) >= annuity_pp(t - 1)`` at every ``t``.  An increment, once bought as
    paid-up annuity, is not taken back off — which is what makes a rising
    *Überschussverwendung* ratchet rather than fluctuate.  The ratchet is evaluated only
    where ``surplus_growth() >= 0.0``; on the falling form (``fallend``, negative growth)
    the total annuity is meant to fall at each anniversary, so the ratchet holds trivially
    and the check rests on the step alone.
    """
    tol = roll_fwd_tol() * max(prem_gross_level_pp() * pols_if_init(), 1.0)  # noqa: F821
    stepped = all(abs(check_annuity_roll_fwd_resid(t)) <= tol
                  for t in range(t_start(), proj_len()))
    if surplus_growth() >= 0.0:
        ratchet = all(annuity_pp(t) >= annuity_pp(t - 1) - tol
                      for t in range(t_start() + 1, proj_len()))
    else:
        ratchet = True
    return bool(stepped and ratchet)


def check_refund_run_off_resid(t):
    """The *Kapitalrückgewähr* run-off residual at month ``t``; zero everywhere.

    ``refund_pp(t) - max(refund_pp(t - 1) - R_t, 0)``, ``R_t`` the core's guaranteed
    instalment of the month, ``payout_guar_inst_pp(t)``.  The refund declines by exactly one
    **guaranteed** instalment at each payment month and by nothing in between, and it is
    floored rather than allowed to go negative.  Zero after the end of a *Zeitrente*, where
    no refund is paid.
    """
    if t <= t_start():                                               # noqa: F821
        return 0.0
    if annuity_months(t) >= 0 and not is_in_payout(t):               # noqa: F821
        return 0.0
    step = payout_guar_inst_pp(t)                                    # noqa: F821
    return refund_pp(t) - max(refund_pp(t - 1) - step, 0.0)


def check_refund_run_off():
    """True when the refund runs off one instalment at a time and reaches zero on schedule.

    Where no refund is elected it asserts the stronger thing: ``refund_pp(t)`` is
    identically zero, so a refund cannot leak into a contract that did not buy one.

    Where one is elected it asserts the recursion, that the benefit is non-increasing, that
    it has reached zero by the end of the projection, and — independently of the recursion —
    that it reaches zero in the pay month in which the level instalment R times its
    escalation, counted directly from the instalments paid before the frame, first covers
    the *Einmalbeitrag*.  The last is what catches a refund measured against the *total*
    annuity: the *Überschussrente* would retire the capital sooner and the count would not
    match.
    """
    tol = roll_fwd_tol() * max(prem_gross_level_pp() * pols_if_init(), 1.0)  # noqa: F821
    if annuity_death_form() == "none":
        return bool(all(refund_pp(t) == 0.0
                        for t in range(t_start(), proj_len())))
    if not all(abs(check_refund_run_off_resid(t)) <= tol
               for t in range(t_start(), proj_len())):
        return False
    if not all(refund_pp(t) <= refund_pp(t - 1) + tol
               for t in range(t_start() + 1, proj_len())):
        return False
    if refund_pp(proj_len() - 1) > tol:
        return False
    r = annuity_guar_inst_pp(t_start())
    sp = refund_base_pp()
    paid = payout_annuity_paid_init()
    t_zero = -1
    last = -1
    for t in range(max(t_start(), annuity_start_mth()), proj_len()):  # noqa: F821
        if not is_annuity_pay_month(t):                              # noqa: F821
            continue
        paid = paid + r * annuity_esc_factor(t)                      # noqa: F821
        if paid >= sp - tol:
            t_zero = t
            break
        last = t
    if t_zero < 0:
        return True
    if refund_pp(t_zero) > tol:
        return False
    if last >= 0 and refund_pp(last) <= tol:
        return False
    return True


def check_payment_factor_resid(t):
    """The instalment-split residual at month ``t``; zero everywhere.

    ``annuity_payments(t) + claims(t, "GUARANTEE")`` less :func:`instalments_expected`.
    It is the arithmetic statement that the three legs — annuitant, survivor, guarantee
    beneficiary — paid on the core's counts partition the instalments expected on the
    survival paths exactly, with nothing double-counted and nothing dropped.
    """
    return (annuity_payments(t) + claims(t, "GUARANTEE")             # noqa: F821
            - instalments_expected(t))


def check_payment_factor():
    """True when the instalment splits exactly into its three legs at every month."""
    tol = roll_fwd_tol() * max(prem_gross_level_pp() * pols_if_init(), 1.0)  # noqa: F821
    return bool(all(abs(check_payment_factor_resid(t)) <= tol
                    for t in range(t_start(), proj_len())))


def check_guarantee_certain_resid(t):
    """``payment_factor(t) - payout_lives_start()`` at a pay month while the
    *Rentengarantiezeit* runs on; else 0.

    Inside the guarantee the instalment of every policy that entered payment is **certain**,
    whatever ``delta`` is: the full instalment goes out to the annuitant or to the
    beneficiaries, and the survivor's leg is gated off.  A factor above the weight of the
    policies in payment means the survivor is being paid on top; a factor below it means
    the guaranteed instalments are being decremented for survival, which is the single
    largest overstatement-of-margin error available on this product.
    """
    if is_annuity_pay_month(t) and certain_floor(t) == 1.0:          # noqa: F821
        return payment_factor(t) - payout_lives_start()
    return 0.0


def check_guarantee_certain():
    """True when every instalment inside the *Rentengarantiezeit* is certain.

    Vacuously true on a model point with no guarantee period, which is the honest reading:
    there is nothing to be certain about.
    """
    tol = roll_fwd_tol() * max(pols_if_init(), 1.0)                  # noqa: F821
    return bool(all(abs(check_guarantee_certain_resid(t)) <= tol
                    for t in range(t_start(), proj_len())))


def check_equivalence_resid():
    """The pricing residual: ``net_single_prem() - (R ä (1 + beta) + refund_pv())``.

    Takes **no argument**, unlike the other residuals in this Space, because the identity
    it belongs to is struck once at inception rather than holding period by period.  Zero
    by construction on an in-force point, where there is no equivalence to assert.
    """
    if annuity_inst_pp_init() > 0.0:
        return 0.0
    return net_single_prem() - (annuity_pp_derived() * annuity_factor()
                                * (1.0 + param_basis("prem", "load_admin_annval_once"))  # noqa: F821
                                + refund_pv())


def check_equivalence():
    """True when the *Nettoeinmalbeitrag* buys exactly the annuity and the refund leg.

    On a **derived** point this is the whole pricing identity, and on a point with a refund
    it is the only thing that distinguishes a solved annuity from an evaluated one: the
    naive answer — the no-refund annuity, less a refund cost computed at that annuity —
    fails here by a wide margin.

    On an **in-force** point it returns True without asserting anything, the annuity having
    been struck years ago on a basis this model does not reproduce.  That is stated here
    rather than left for a reader to discover from a check that passes vacuously.

    The tolerance is ``roll_fwd_tol`` scaled by the *Nettoeinmalbeitrag*, because the
    identity is an equality between euro amounts of that size and the refund solve
    converges on ``R`` rather than on the residual.
    """
    if annuity_inst_pp_init() > 0.0:
        return True
    tol = roll_fwd_tol() * max(net_single_prem(), 1.0)               # noqa: F821
    return bool(abs(check_equivalence_resid()) <= tol)


def check_death_option_xor():
    """True when at most one death-benefit family is in force on the model point.

    ``annuity_death_form() == "none"`` **or** (``guarantee_period_m() == 0`` and
    ``survivor_share() == 0``).

    The *Kapitalrückgewähr* and the *Rentengarantiezeit* both protect against early death —
    one with a declining lump sum, the other with a fixed number of payments — and a buyer
    who takes both pays for both.  Which German carriers permit the combination was not
    established, so this implementation makes them exclusive **[std]** and asserts the
    exclusivity rather than assuming it: the refund's implicit pricing equation is written
    against a plain annuity leg, and a model point combining the two would price a
    guarantee the solve does not see.
    """
    return bool(annuity_death_form() == "none"
                or (guarantee_period_m() == 0 and survivor_share() == 0.0))  # noqa: F821


# --- the reserve and the Zinszusatzreserve -----------------------------------

def res_payment_pp(t):
    """The guaranteed instalment paid at the start of month t per annuitant alive, the core's
    ``res_payout_payment_pp(t)``, where the annuity is paid in advance; 0.0 in arrears and in
    the *Aufschubzeit*.

    Override reason: the reserve of the Sofortrente stands on its guaranteed annuity, an
    instalment in advance at the start of its month (docs/core.md, "The reserve and the
    Zinszusatzreserve", rule 1)
    """
    return res_payout_payment_pp(t)                                  # noqa: F821


def res_survival_pp(t):
    """The guaranteed instalment paid at the end of month t per annuitant who lives over it,
    the core's ``res_payout_survival_pp(t)``, where the annuity is paid in arrears; 0.0 in
    advance and in the *Aufschubzeit*.

    Override reason: an instalment in arrears is paid at the end of its month to those alive
    (docs/core.md, "The reserve and the Zinszusatzreserve", rule 1)
    """
    return res_payout_survival_pp(t)                                 # noqa: F821


def res_death_pp(t):
    """The value at the end of month t of what a death of the annuitant in it leaves to pay.

    In payment the core's ``res_payout_death_pp(t)``: the rest of the *Rentengarantiezeit*,
    the *Hinterbliebenenrente* and the *Kapitalrückgewähr*; in the *Aufschubzeit* the refund
    :func:`refund_pp`, the whole *Einmalbeitrag* where a refund is elected.

    Override reason: the guarantee, the survivor's annuity and the refund are the values of
    the states after the death, paid at the end of the month of the event (docs/core.md,
    "The reserve and the Zinszusatzreserve", rule 1)
    """
    if in_deferment(t):                                              # noqa: F821
        return refund_pp(t)
    return res_payout_death_pp(t)                                    # noqa: F821


def res_mort_mth(t):
    """The first-order monthly death rate of the reserve: the core's
    ``res_annuitant_mort_mth(t)``, the annuitant's rate on the annuity role of the purpose
    ``res``; 0.0 in the run-off of the guarantee, whose annuitant has died.

    Override reason: the reserve of the Sofortrente stands on its monthly first-order rate of
    the annuitant (docs/core.md, "The reserve and the Zinszusatzreserve", rule 1)
    """
    if claim_status_mth(t) == "guarantee_runoff":                    # noqa: F821
        return 0.0
    return res_annuitant_mort_mth(t)                                 # noqa: F821


def res_pols(t):
    """The count the reserve per policy is weighted by in month t: the policies whose
    annuitant lives, ``pols_if_init() x lives_if(t, 1)``; ``pols_if_init()`` on a point in the
    run-off of the guarantee, whose instalments are certain.

    Override reason: ``pols_if`` of the Sofortrente is the probability that a payment
    obligation remains, not the count of the policies whose reserve the hooks value
    (docs/core.md, "The reserve and the Zinszusatzreserve", rule 1)
    """
    if claim_status() == "guarantee_runoff":                         # noqa: F821
        return pols_if_init()                                        # noqa: F821
    return pols_if_init() * lives_if(t, 1)                           # noqa: F821


def payments_suspended(t):
    """The annuity payments withheld in month t for want of a proof of life, paid when it arrives;
    0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.
    """
    return 0.0


def recoveries(t):
    """The overpaid annuities claimed back in month t after a late notice of death; 0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.
    """
    return 0.0


def result_cf_columns():
    """The columns of :func:`result_cf`, ``(label, cell)`` pairs in their order.

    The frame is the table of cash flows, indexed by month ``t``.

    ``pols_if`` is the start-of-month obligation weight, which is the weight applied to the
    maintenance expense on the same row.  ``annuity_payments`` is the total of the
    ANNUITANT and SURVIVOR legs; ``claims_guarantee`` is the instalment paid to the
    beneficiaries of an annuitant who died inside the *Rentengarantiezeit* and
    ``claims_refund`` the *Kapitalrückgewähr*.  ``liability_cf`` is the notes'
    outgo-positive orientation and ``net_cf`` its negative.

    The frame runs ``t_start() ... proj_len() - 1`` and stops.  There is no maturity payment
    and no tail state: the annuitant's survival has reached zero and the guarantee has
    expired, so nothing remains to be paid.

    ``res_tariff`` and ``zzr`` are the reserve and the *Zinszusatzreserve* of the guaranteed
    annuity on the core's hooks (docs/core.md, "The reserve and the Zinszusatzreserve").
    Behind the statement stand the result columns of the schema build,
    ``claims_partial``, ``claims_rider``, ``claims_commutation``, ``claims_survivor``,
    ``payments_suspended`` and ``recoveries``: each is zero in every month, since no formula
    computes it yet, and none enters ``net_cf`` or a check.

    Override reason: the statement carries the annuity payments and its two claim kinds, no
    commission, and liability_cf before net_cf, products/sofortrente/technical-notes.md:856-857
    """
    return (
        ("pols_if", pols_if),                                        # noqa: F821
        ("premiums", premiums),                                      # noqa: F821
        ("annuity_payments", annuity_payments),                      # noqa: F821
        ("claims_guarantee", lambda t: claims(t, "GUARANTEE")),      # noqa: F821
        ("claims_refund", lambda t: claims(t, "REFUND")),            # noqa: F821
        ("expenses", expenses),                                      # noqa: F821
        ("liability_cf", liability_cf),                              # noqa: F821
        ("net_cf", net_cf),                                          # noqa: F821
        ("res_tariff", res_tariff),                                  # noqa: F821
        ("zzr", zzr),                                                # noqa: F821
        ("claims_partial", claims_partial),                          # noqa: F821
        ("claims_rider", claims_rider),                              # noqa: F821
        ("claims_commutation", claims_commutation),                  # noqa: F821
        ("claims_survivor", claims_survivor),                        # noqa: F821
        ("payments_suspended", payments_suspended),                  # noqa: F821
        ("recoveries", recoveries),                                  # noqa: F821
    )


def result_pols_columns():
    """The columns of :func:`result_pols`, ``(label, cell)`` pairs in their order.

    The frame is the table of survival, instalments and per-policy amounts by month ``t``.

    The state behind :func:`result_cf`: the two survival paths, the certain floor and the
    payment factor built from them, the three-way split of the instalment into guaranteed
    and surplus parts, and the refund's run-off against the cumulative guaranteed
    instalments.

    Override reason: the frame publishes the two survival paths, the payment factor, the
    instalment split and the refund run-off, products/sofortrente/technical-notes.md:858
    """
    return (
        ("lives_if_1", lambda t: lives_if(t, 1)),                    # noqa: F821
        ("lives_if_2", lambda t: lives_if(t, 2)),                    # noqa: F821
        ("certain_floor", certain_floor),                            # noqa: F821
        ("payment_factor", payment_factor),                          # noqa: F821
        ("annuity_guar_pp", annuity_guar_inst_pp),                   # noqa: F821
        ("annuity_surp_pp", annuity_surp_pp),                        # noqa: F821
        ("annuity_pp", annuity_pp),                                  # noqa: F821
        ("refund_pp", refund_pp),                                    # noqa: F821
        ("cum_annuity_guar_pp", cum_annuity_guar_pp),                # noqa: F821
        ("pols_if", pols_if),                                        # noqa: F821
    )


# ---------------------------------------------------------------------------
# References

data = ("Interface", ("..", "Data"), "auto")

tables = ("Interface", ("..", "CoreTables"), "auto")

point_id = 1

pd = ("Module", "pandas")
