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
(none)           first_pay_mth()                       Month of the first instalment
G                guar_years()                          Rentengarantiezeit in years
(none)           guar_end_mth()                        First month after the guarantee
gamma(t)         certain_floor(t)                      1 inside the guarantee, else 0
(none)           is_payment_mth(t)                     Whether an instalment falls at t
delta            survivor_share()                      Hinterbliebenenrente percentage
(none)           omega_age()                           End age of the table, 121
q(x, s, g)       mort_rate_gen(x, s, life)             Table rate; s = M, F or U
(none)           mort_be_factor()                      Best-estimate factor, 1.2
T(t)             mort_be_trend(t, life)                Best-estimate trend term
q2(t)            mort_rate(t, life)                    Annual second-order rate
(none)           mort_rate_mth(t, life)                Its monthly equivalent
q1(t)            mort_rate_tariff(t, purpose, life)    Annual first-order unisex rate
(none)           mort_rate_tariff_mth(t, life)         Its monthly equivalent
l_a(t), l_s(t)   lives_if(t, life)                     Second-order survival to start of t
d_a(t), d_s(t)   lives_death(t, life)                  Deaths during month t
l~(k)            tariff_lives(k, life)                 First-order survival, pricing only
a-double-dot     annuity_factor()                      Value at t=0 of one unit of instalment
(refund leg)     refund_pv()                           PV of the Kapitalrueckgewaehr
R                annuity_pp_derived()                  Instalment struck by equivalence
R                annuity_guar_inst_pp(t)               The garantierte Rente in force
u0, psi          surplus_init_pct(), surplus_growth()  Opening surplus share, growth
U(t)             annuity_surp_pp(t)                    The Ueberschussrente instalment
A(t)             annuity_pp(t)                         Total instalment, R + U(t)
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
instant ``t``, per unit of ``pols_if_init()``, and it is a ``max`` and not a sum:
``max(gamma(t), l_a(t)) + delta (1 - l_a(t)) l_s(t) (1 - gamma(t))``. Inside the
*Rentengarantiezeit* the instalment goes out whether the annuitant is alive or not, so
``gamma + l_a`` would pay ``1 + l_a`` for the whole guarantee — nearly double the outgo
for ten years on the anchor cell. The survivor's leg is gated by ``(1 - gamma(t))`` for
the same reason: inside the guarantee the full instalment already goes out, and adding the
survivor's percentage on top would pay ``1 + delta``.

``annuity_guar_inst_pp(t)``, ``annuity_surp_pp(t)`` and ``annuity_pp(t)`` are the *garantierte
Rente*, the *Überschussrente* and their sum. Only the first is a promise. The second is
declared annually out of surplus actually earned, steps at the **policy anniversary** and
never monthly, and ratchets under the *Bonusrente* crediting mechanic — an increment,
once bought as paid-up annuity, does not come back off. A projection of it is a central
estimate of a stream the insurer may reduce, never a guaranteed cash flow.

``mort_rate(t, life)`` and ``mort_rate_tariff(t, life)`` are **different objects, not two
readings of one table**, though both stand on the table factory's ``dav2004r_proxy``. The
first is second order and sex-specific and drives the projection: the own sex's table rate
times ``mort_be_factor`` 1.2 and the trend term ``mort_be_trend``, which lets it improve at
only 0.8 of the table's trend. The second is first order and unisex, the table rate itself
blended at ``unisex_mix_male``, and is used only inside the pricing sums. So the
first-order margin reaches the improvement trend as well as the level. Because the tariff
blends the sexes, a man's best estimate lies 1.5 to 1.9 times above it below the cap, and a
woman's, whose table rate is 0.6 of a man's, close to it, 0.9 to 1.1 of it on the shipped
cohorts. Letting the model point's ``sex`` into the tariff would reproduce a tariff
unlawful in Germany since 21 December 2012.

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
    """The sex of each life, M or F.  **Decrement only — it must not enter the tariff.**

    German new business has had to be unisex since 21 December 2012, so the annuity factor
    is struck on a blend of the sex-distinct tables at ``unisex_mix_male`` and never on the
    model point's own sex; see :func:`mort_rate_tariff`.  The tension worth knowing is that the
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

    The model point carries the period in months, the core's :func:`deferment_period_m`.
    This model counts it in whole years, ``12 x (deferment_period_m() // 12)``: the months
    of a period that is no whole number of years are dropped.
    """
    return 12 * (deferment_period_m() // 12)


def payout_start_mth():
    """The completed policy months at *Rentenbeginn*, ``defer_mths()``.

    The core's phase of a month, ``claim_status_mth``, turns ``annuity`` here on a point in
    its deferment period: the first month after the *Aufschubzeit* of whole years, 0 on a
    pure *Sofortrente*.

    Override reason: the *Rentenbeginn* is the end of the *Aufschubzeit* in whole years, not
    the age ``ret_age``, products/sofortrente/technical-notes.md:102
    """
    return defer_mths()


def guar_years():
    """G: the *Rentengarantiezeit* in years, 0 for none.

    A guaranteed payment period running from *Rentenbeginn*: if the annuitant dies inside
    it, the instalments continue to the beneficiaries until it expires.  Durations of 5,
    10, 15, 20, 25 and 30+ years are offered, typically 15 years to retirement age 70 and
    10 years above it, and most policyholders choose 10 to 20.  It is carried in the tariff
    name at one carrier and has a settable contractual minimum at another, so a
    *Sofortrente* with **no** guarantee period is a configuration rather than the default.

    The model point carries the period in months, the core's :func:`guarantee_period_m`;
    this is its whole years, ``guarantee_period_m() // 12``: the months of a period that is
    no whole number of years are dropped.
    """
    return guarantee_period_m() // 12


def annuity_death_form():
    """The *Kapital-* / *Beitragsrückgewähr* election: ``none`` or ``premium_refund_less_annuity``.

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
    if v not in ("none", "premium_refund_less_annuity"):
        raise ValueError("invalid annuity_death_form")
    return v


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
    """The *Überschussverwendung*: ``none``, ``konstant``, ``teildynamisch`` or ``volldynamisch``.

    Elected once, at inception.  The constant form fixes the total annuity from a
    projection of surplus over the whole remaining lifetime and holds it level **in
    intention only** — if the insurer earns less than projected the annuity is reduced,
    which is the single most important thing to understand about this product.  The
    volldynamic form starts lowest and rises with each declaration; the teildynamic form is
    intermediate on both axes.  All four distribute the same expected surplus and differ
    only in *when*.
    """
    v = str(model_point()["surplus_use_payout"])
    if v not in ("none", "konstant", "teildynamisch", "volldynamisch"):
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
    ``annuity_pp_init() / ann_freq()``.
    """
    return annuity_pp_init() / ann_freq()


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
             guar_end_mth(),                       the Rentengarantiezeit's own end
             horizon_mths(2)  if survivor_share() > 0 )  the second life's horizon

    Stopping on the annuitant's horizon alone truncates a younger survivor's tail — on
    model point 4 the second life is three years younger and outlives the frame by three
    years — and stopping on the guarantee alone truncates the life annuity.  On the anchor
    cell ``horizon_mths(1) = 12 x (121 - 65) = 672``, the guarantee ends at month 120, and
    ``proj_len() = 672``: 672 monthly rows, ``t = 0 ... 671``.

    Override reason: the horizon is the longest of the annuitant's survival, the guarantee
    period and the second life's survival, products/sofortrente/technical-notes.md:648
    """
    n = max(horizon_mths(1), guar_end_mth())
    if survivor_share() > 0.0:
        n = max(n, horizon_mths(2))
    return n


def age(t, life=1):
    """Attained age of a life at month ``t``: ``issue_age(life) + t // 12``.

    Age last birthday at inception, incrementing at each 12-month multiple of it.  A real
    implementation on dates carries a fractional offset of up to a year; the shipped model
    points satisfy ``issue_year == birth_year + issue_age``, which is a **[std]**
    internal-consistency convention rather than a contract fact.

    Override reason: a joint-life contract has two lives; ``life=2`` is the second life's
    attained age, products/sofortrente/technical-notes.md:617
    """
    return issue_age(life) + t // 12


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


def mort_tariff_sex(life):
    """The sex the tariff rate of ``life`` is read at: ``U``, the unisex blend, where the
    tariff's ``mort_tariff_unisex()`` is 1, as in every shipped tariff, and the life's own
    sex where it is 0 (``docs/core.md``, "The keyed table access", rule 4)."""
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
    """The **annual** first-order rate on the **unisex** blend, used only for pricing.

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


def mort_rate_tariff_mth(t, life=1):
    """The monthly equivalent of :func:`mort_rate_tariff`: ``1 - (1 - q)^(1/12)`` **[std]**."""
    return 1.0 - (1.0 - mort_rate_tariff(t, "prem", life)) ** (1.0 / 12.0)


def lives_if(t, life=1):
    """l(t): the second-order probability a life is alive at the **start** of month ``t``.

    1 at ``t_start()`` — for an in-force point the projection is conditional on the
    annuitant being alive at the valuation date — and rolled forward monthly by
    ``l(t) = l(t - 1) (1 - mort_rate_mth(t - 1))``.  0 throughout for the second life where
    no *Hinterbliebenenrente* is in force, which is also what makes the *Anwartschaft*
    lapsing on the second life's prior death need no separate rule: ``l_s(t)`` is already
    zero then.
    """
    if life == 2 and survivor_share() == 0.0:
        return 0.0
    if t <= t_start():
        return 1.0
    return lives_if(t - 1, life) * (1.0 - mort_rate_mth(t - 1, life))


def lives_death(t, life=1):
    """d(t): deaths **during** month ``t``, ``lives_if(t) - lives_if(t + 1)``.

    A life dying in month ``t`` has already received the instalment due at the start of
    that month, so the *Kapitalrückgewähr* settled against this decrement is net of it.
    """
    return lives_if(t, life) - lives_if(t + 1, life)


def tariff_lives(k, life=1):
    """l~(k): first-order survival to the start of month ``k``, used only in the pricing sums.

    Rolled forward from 1 at ``k = 0`` on :func:`mort_rate_tariff_mth`.  It runs from
    inception whatever ``t_start()`` is, because the annuity factor is a quantity struck at
    inception; an in-force point does not use it, its annuity having been struck on a basis
    this model does not reproduce.
    """
    if life == 2 and survivor_share() == 0.0:
        return 0.0
    if k <= 0:
        return 1.0
    return tariff_lives(k - 1, life) * (1.0 - mort_rate_tariff_mth(k - 1, life))


def net_single_prem():
    """SP_net: the *Nettoeinmalbeitrag*, ``prem_gross_level_pp() (1 - load_acq_sp_once)``.

    The insurer deducts the acquisition and distribution loading from the *Einmalbeitrag*
    and annuitises the remainder.  An accumulation product's *Deckungskapital* recursion
    degenerates, for a single premium, to exactly this one netting step.  ``alpha`` is
    **[std]**: no charge parameter was established at any carrier.

    On the bases of the premium's set: its interest ``int_rate("prem")`` and its costs
    ``param_basis("prem", ...)``.
    """
    return prem_gross_level_pp() * (1.0 - param_basis("prem", "load_acq_sp_once"))  # noqa: F821


def pay_period_mths():
    """p: months between instalments, ``12 // ann_freq()``."""
    return 12 // ann_freq()


def first_pay_mth():
    """The month the first instalment falls due.

    ``defer_mths()`` under *vorschüssig*, ``defer_mths() + pay_period_mths()`` under
    *nachschüssig*.  The survival index of a payment is ``t`` under **both**: with month
    starts as the payment instants, an advance instalment for month ``t`` and an arrears
    instalment covering ``[t - p, t)`` are both paid at the start of month ``t`` and both
    require the payee to be alive then.  The two conventions therefore differ only in
    *which months carry an instalment*.
    """
    if annuity_timing() == "advance":
        return defer_mths()
    return defer_mths() + pay_period_mths()


def is_payment_mth(t):
    """Whether an instalment falls due at the start of month ``t``.

    ``t >= first_pay_mth()`` and ``(t - first_pay_mth()) % pay_period_mths() == 0``.
    """
    if t < first_pay_mth():
        return False
    return (t - first_pay_mth()) % pay_period_mths() == 0


def guar_end_mth():
    """The first month **after** the *Rentengarantiezeit*: ``first_pay_mth() + 12 G``.

    Note that it is 12 G and not ``G x ann_freq() x pay_period_mths()`` spelled out —
    they are the same number, which is the point: a G-year guarantee covers ``G x m``
    instalments at every frequency and under both timings.
    """
    return first_pay_mth() + 12 * guar_years()


def certain_floor(t):
    """gamma(t): 1 while the *Rentengarantiezeit* runs, 0 otherwise.

    Inside it the instalment is payable **whether the annuitant is alive or not**, which is
    why it enters :func:`payment_factor` through a ``max`` and not a sum.
    """
    if first_pay_mth() <= t < guar_end_mth():
        return 1.0
    return 0.0


def annuity_factor():
    """ä: the value at inception of one unit of instalment, on the tariff basis.

    ``sum over payment months k of v^(k/12) F~(k)``, where ``F~`` is
    :func:`payment_factor` computed on the **first-order** survival path
    :func:`tariff_lives` rather than on the projected one, and ``v = 1 / (1 + i)``.

    It is dimensionless and it is **not** the market's ``a12``:
    ``a12 = annuity_factor() / ann_freq()``.  It is a pricing quantity and stays
    acyclic — it depends on the tariff basis, the elected options and the tariff interest
    rate, and on nothing that depends on the projected path.  In particular it does not
    depend on ``surplus_use_payout``, so :func:`annuity_pp_derived` is invariant to it.

    On the bases of the premium's set: its interest ``int_rate("prem")`` and its costs
    ``param_basis("prem", ...)``.
    """
    v = 1.0 / (1.0 + int_rate("prem"))
    d = survivor_share()
    total = 0.0
    for k in range(0, proj_len()):
        if not is_payment_mth(k):
            continue
        g = certain_floor(k)
        la = tariff_lives(k, 1)
        f = max(g, la) + d * (1.0 - la) * tariff_lives(k, 2) * (1.0 - g)
        total += v ** (k / 12.0) * f
    return total


def annuity_pp_derived():
    """R: the *garantierte Rente* per instalment, struck at inception by equivalence.

    Where no refund is elected the equivalence is explicit::

        R = net_single_prem() / ( annuity_factor() x (1 + load_admin_annval_once) )

    Where ``annuity_death_form() == "premium_refund_less_annuity"`` it is **implicit**,
    because the death benefit is the *Einmalbeitrag* less the instalments already paid and
    a smaller annuity runs that refund off more slowly.  The equation

        g(R) = R ä (1 + beta) + sum_t v^(t/12) d~_a(t) max(SP - n(t) R, 0) = SP_net

    is increasing in ``R`` on ``(0, R_max]`` with ``g(0) < SP_net``, so bisection on that
    interval converges; the sum is evaluated inline from the cached
    :func:`tariff_lives` path rather than through a cells parameterized by the trial ``R``,
    which is what keeps the solve out of the dependency graph.

    **Computing R_max and then subtracting a refund cost computed at that annuity is a
    different — and wrong — answer**, and the difference is not a rounding.
    """
    a = annuity_factor()
    load = 1.0 + param_basis("prem", "load_admin_annval_once")       # noqa: F821
    r_max = net_single_prem() / (a * load)
    if annuity_death_form() == "none":
        return r_max
    v = 1.0 / (1.0 + int_rate("prem"))
    p = pay_period_mths()
    fp = first_pay_mth()
    sp = prem_gross_level_pp()
    target = net_single_prem()
    disc = []
    dens = []
    paid = []
    for t in range(0, proj_len()):
        d = tariff_lives(t, 1) - tariff_lives(t + 1, 1)
        if d <= 0.0:
            continue
        disc.append(v ** (t / 12.0))
        dens.append(d)
        paid.append(0 if t < fp else (t - fp) // p + 1)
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

    ``sum_t v^(t/12) d~_a(t) max(SP - n(t) R, 0)`` at the struck ``R``.  Zero where no
    refund is elected.  Published so that the pricing identity can be *seen* rather than
    only asserted: :func:`check_equivalence` closes ``net_single_prem()`` against
    ``R ä (1 + beta) + refund_pv()``, and on model point 3 the refund leg is a fifth of the
    *Nettoeinmalbeitrag*.
    """
    if annuity_death_form() == "none":
        return 0.0
    v = 1.0 / (1.0 + int_rate("prem"))
    p = pay_period_mths()
    fp = first_pay_mth()
    sp = prem_gross_level_pp()
    r = annuity_pp_derived()
    total = 0.0
    for t in range(0, proj_len()):
        d = tariff_lives(t, 1) - tariff_lives(t + 1, 1)
        if d <= 0.0:
            continue
        n = 0 if t < fp else (t - fp) // p + 1
        total += v ** (t / 12.0) * d * max(sp - n * r, 0.0)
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
    """R: the *garantierte Rente* in force in month ``t`` — level for life.

    ``annuity_inst_pp_init()`` where the model point carries one, else
    :func:`annuity_pp_derived`.  It is immutable: § 163 VVG is the only channel by which a
    German insurer could change it after conclusion, it is narrow, and the courts have
    narrowed it further by holding a low-interest phase to be entrepreneurial risk that
    cannot be passed to policyholders.  It takes ``t`` because the notes' ``R`` does and
    because a variant that steps would have somewhere to live; here it does not step.

    The cell is an instalment by month and has ``inst`` in its name; ``result_pols()``
    publishes it under the label ``annuity_guar_pp``, as before.  ``annuity_guar_pp`` without
    ``inst`` is the model point's column, a guaranteed annuity of a year a contract may
    state, which no formula reads.
    """
    r = annuity_inst_pp_init()
    if r > 0.0:
        return r
    return annuity_pp_derived()


def annuity_surp_pp(t):
    """U(t): the *Überschussrente* instalment in month ``t``.

    ``R u0 (1 + psi)^(duration(t) - defer_mths() // 12)`` from the first payment month,
    and zero before it.  Two properties, both asserted by
    :func:`check_annuity_roll_fwd`.  It steps at the **policy anniversary**, so it is
    constant across each block of twelve months and compounding it monthly is a listed
    pitfall.  And it **ratchets**: an increment bought as paid-up annuity under the
    *Bonusrente* mechanic does not come back off.

    It is an **insurer-discretionary current** quantity and never a guaranteed cash flow.
    A projection of it is a central estimate of a stream the insurer may reduce — the
    *konstante Überschussrente* included, which is exactly what the consumer literature
    warns about — and the notes' sensitivity section prices that downside rather than the
    base run reserving for it.
    """
    if t < first_pay_mth():
        return 0.0
    return (annuity_guar_inst_pp(t) * surplus_init_pct()
            * (1.0 + surplus_growth()) ** (duration(t) - defer_mths() // 12))


def annuity_pp(t):
    """A(t): the total instalment actually paid, ``annuity_guar_inst_pp(t) + annuity_surp_pp(t)``.

    Only the first term is a promise.  A model publishing the guaranteed annuity alone
    models less than the payment: on typical market designs the *Überschussrente* is 15 %
    to 25 % of it.
    """
    return annuity_guar_inst_pp(t) + annuity_surp_pp(t)


def cum_annuity_guar_pp(t):
    """C(t): the **guaranteed** instalments paid to and including month ``t``.

    ``C(t) = C(t - 1) + R`` at a payment month and ``C(t - 1)`` otherwise, opened at
    ``t_start()`` at the instalments an in-force point has already been paid.  It includes
    the instalment due at ``t`` itself, because that instalment was paid at the start of
    the month in which the death occurs.

    It accumulates the **guaranteed** annuity and not the total one **[std]**: a guaranteed
    benefit cannot be defined by reference to a discretionary quantity, so
    :func:`refund_pp` is invariant to ``surplus_use_payout``.
    """
    if t < t_start():
        return 0.0
    if t == t_start():
        if t < first_pay_mth():
            return 0.0
        n = (t - first_pay_mth()) // pay_period_mths() + 1
        return annuity_guar_inst_pp(t) * n
    prev = cum_annuity_guar_pp(t - 1)
    if is_payment_mth(t):
        return prev + annuity_guar_inst_pp(t)
    return prev


def refund_pp(t):
    """K(t): the *Kapitalrückgewähr* payable on a death during month ``t``.

    ``max(prem_gross_level_pp() - cum_annuity_guar_pp(t), 0)`` where the refund is elected, and
    identically zero where it is not.  It starts at the whole *Einmalbeitrag* and runs to
    nothing over roughly the period in which the annuitant recovers the capital nominally.

    During an *Aufschubzeit* no instalment has been paid, so ``C(t) = 0`` and this is the
    whole *Einmalbeitrag*: the *Beitragsrückgewähr* on death before *Rentenbeginn* falls
    out of the same machinery without a second mechanic.
    """
    if annuity_death_form() == "none":
        return 0.0
    return max(prem_gross_level_pp() - cum_annuity_guar_pp(t), 0.0)


def payment_factor(t):
    """F(t): instalments expected to be payable at ``t``, per unit of ``pols_if_init()``.

    ``max(gamma(t), l_a(t)) + delta (1 - l_a(t)) l_s(t) (1 - gamma(t))``.

    The ``max`` is what makes the *Rentengarantiezeit* a certain floor rather than a second
    stream: inside the guarantee the full instalment goes out whether the annuitant is
    alive or not, and ``gamma + l_a`` would pay ``1 + l_a`` for the whole guarantee.  The
    survivor's leg is gated by ``(1 - gamma(t))`` for the same reason, and its
    ``(1 - l_a(t)) l_s(t)`` is the probability that the annuitant is dead and the second
    life alive at the payment instant, **assuming independence [std]** — real joint lives
    are positively dependent, so this overstates the joint-life annuity value and
    understates the rider's cost.

    Defined at every ``t``, not only at payment months; the cash flows carry the
    payment-month indicator themselves.

    ``delta`` is the core's :func:`survivor_share`, the *Hinterbliebenenrente* as a fraction
    of the annuitant's instalment.  0 switches the rider off, and the second life's
    attributes are then never read.  60 % and 100 % are the market's two standard levels;
    no carrier's menu was established.  The German market treats the survivor's annuity as
    a *Zusatzversicherung* — a rider with its own condition set — which is why it is a
    gated leg here rather than a term in the main annuity's benefit formula.
    """
    g = certain_floor(t)
    la = lives_if(t, 1)
    return (max(g, la)
            + survivor_share() * (1.0 - la) * lives_if(t, 2) * (1.0 - g))


def pols_if(t):
    """The probability that a **payment obligation remains** at the start of month ``t``.

    Not a policy count.  It is 1 while the guarantee period runs or the annuitant is alive,
    and it stays positive after the annuitant's death for as long as a *Hinterbliebenenrente*
    can still come into payment::

        pols_if_init x min( 1, max(gamma(t), l_a(t)) + 1{delta > 0} (1 - l_a(t)) l_s(t) )

    That is the weight the per-policy maintenance expense is carried on, which is what the
    name means everywhere else in this library — the exposure at the **start** of period
    ``t``, and the weight on that same ``result_cf()`` row's cash flows.  At the frame's
    first row it is ``pols_if_init()`` exactly, on a new-business point and an in-force one
    alike.  The ``min`` closes the one case where the two terms would otherwise overlap: a
    joint-life contract inside its guarantee period, where the full instalment is already
    going out.

    There is no lapse, surrender or paid-up exit to net off it.  The only decrement is
    death.

    Override reason: the weight is the probability that any payment obligation remains over
    two lives and the guarantee period, not a policy count,
    products/sofortrente/technical-notes.md:394
    """
    g = certain_floor(t)
    la = lives_if(t, 1)
    x = max(g, la)
    if survivor_share() > 0.0:
        x = x + (1.0 - la) * lives_if(t, 2)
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
        the instalment paid to the annuitant, ``pols_if_init x A(t) x l_a(t)``, at a
        payment month.

    ``"SURVIVOR"``
        the *Hinterbliebenenrente*, ``pols_if_init x A(t) x delta (1 - l_a(t)) l_s(t)``,
        gated by ``(1 - gamma(t))`` so that it never runs on top of a guaranteed
        instalment.  Zero throughout wherever ``survivor_share() == 0``.

    Payments to a *beneficiary* inside the guarantee period are not here: they are
    ``claims(t, "GUARANTEE")``, because they are paid on the strength of a death rather
    than of survival.  Splitting the stream that way separates annuity outgo from death
    outgo, which is the shape of the product, and it puts the two commonest errors — the
    additive certain floor and the survivor paid on top of the guarantee — in a column
    rather than in a total.
    """
    if kind is None:
        return sum(annuity_payments(t, k) for k in ("ANNUITANT", "SURVIVOR"))
    if not is_payment_mth(t):
        return 0.0
    if kind == "ANNUITANT":
        return pols_if_init() * annuity_pp(t) * lives_if(t, 1)
    if kind == "SURVIVOR":
        return (pols_if_init() * annuity_pp(t) * survivor_share()
                * (1.0 - lives_if(t, 1)) * lives_if(t, 2)
                * (1.0 - certain_floor(t)))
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
        *Rentengarantiezeit*, ``pols_if_init x A(t) x gamma(t) (1 - l_a(t))`` at a payment
        month.  The instalments continue as they fall due; a commuted settlement of the
        *Restgarantiezeit* exists in the market, its basis was not established at any
        carrier, and it is deliberately not implemented.

    ``"REFUND"``
        the *Kapital-* / *Beitragsrückgewähr*, ``pols_if_init x K(t) x d_a(t)``, settled on
        deaths **during** month ``t`` and already net of the instalment paid at its start.

    Raises ``ValueError`` for any other kind.

    Override reason: the guarantee instalment, products/sofortrente/technical-notes.md:820,
    and the refund, products/sofortrente/technical-notes.md:834, are paid on the survival
    probabilities of the annuitant, not on a count of deaths
    """
    if kind == "GUARANTEE":
        if not is_payment_mth(t):
            return 0.0
        return (pols_if_init() * annuity_pp(t) * certain_floor(t)
                * (1.0 - lives_if(t, 1)))
    if kind == "REFUND":
        return pols_if_init() * refund_pp(t) * lives_death(t, 1)
    raise ValueError("invalid kind")


def expenses_acq(t):
    """The acquisition expense at ``t = 0`` only, ``pols_if_init (expense_acq_sp_once SP + c)``.

    The acquisition term appears at ``t = 0`` only, and therefore not at all on an in-force
    point.  All three expense terms are **[std]** — no expense parameter was established at
    any carrier.  These are the expenses *incurred*.  The two tariff *loadings* —
    ``load_acq_sp_once`` and ``load_admin_annval_once`` — are pricing parameters and appear
    only in the equivalence.  Keeping them apart is the point of the split: the gap between
    them is the modelled *Kostenüberschuss*, and a user replacing one set must replace the
    other with it or the modelled profit moves silently.

    Override reason: the acquisition expense is a rate on the single premium plus a fixed
    amount at ``t = 0``, products/sofortrente/technical-notes.md:838
    """
    if t == 0:
        return pols_if_init() * (param("expense_acq_sp_once")        # noqa: F821
                                 * prem_gross_level_pp()
                                 + param("expense_acq_pp_once"))       # noqa: F821
    return 0.0


def expenses_maint(t):
    """The maintenance expense, ``(expense_admin_pp_ann / 12) inflation_factor(t) pols_if(t)``.

    Override reason: maintenance is a twelfth of the annual amount, inflated, on the
    obligation weight, products/sofortrente/technical-notes.md:839
    """
    return ((param("expense_admin_pp_ann") / 12.0)                     # noqa: F821
            * inflation_factor(t) * pols_if(t))


def expenses_claim(t):
    """The payment run, ``expense_pay_pp_inst inflation_factor(t) pols_if_init payment_factor(t)``.

    In a payment month, zero in the others.  The per-instalment term is weighted by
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

    ``net_cf(t)`` less ``premiums(t) - pols_if_init x A(t) x payment_factor(t)
    - claims(t, "REFUND") - expenses(t)``, the annuity term taken at payment months and
    zero elsewhere.

    **Not a restatement of the definition.**  :func:`net_cf` reaches the instalment outgo
    through the two published legs — :func:`annuity_payments` and
    ``claims(t, "GUARANTEE")`` — while this rebuilds it through the single ``max()``
    payment factor.  So what the identity asserts is that the split into those legs is
    **exhaustive and non-overlapping**: a survivor's annuity paid on top of a guaranteed
    instalment, or a guarantee counted additively, leaves a residual here.

    Override reason: the instalment outgo is rebuilt through the single payment factor, not
    through the two published legs, products/sofortrente/model.md:328
    """
    if is_payment_mth(t):
        paid = pols_if_init() * annuity_pp(t) * payment_factor(t)
    else:
        paid = 0.0
    return net_cf(t) - (premiums(t) - paid - claims(t, "REFUND") - expenses(t))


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

    ``annuity_surp_pp(t) - annuity_surp_pp(t - 1) x (1 + psi)^{1 if t % 12 == 0 else 0}``,
    inside the payment phase.  It asserts that the increase falls at the **policy
    anniversary** and nowhere else: compounding the surplus monthly, which is the obvious
    wrong reading of an annual rate on a monthly grid, leaves a residual at every month
    that is not a multiple of twelve.
    """
    if t <= max(t_start(), first_pay_mth()):
        return 0.0
    step = (1.0 + surplus_growth()) if t % 12 == 0 else 1.0
    return annuity_surp_pp(t) - annuity_surp_pp(t - 1) * step


def check_annuity_roll_fwd():
    """True when the *Überschussrente* steps only at anniversaries and the annuity ratchets.

    The second half is the *Bonusrente* mechanic stated arithmetically:
    ``annuity_pp(t) >= annuity_pp(t - 1)`` at every ``t``.  An increment, once bought as
    paid-up annuity, is not taken back off — which is what makes a rising
    *Überschussverwendung* ratchet rather than fluctuate.
    """
    tol = roll_fwd_tol() * max(prem_gross_level_pp() * pols_if_init(), 1.0)  # noqa: F821
    stepped = all(abs(check_annuity_roll_fwd_resid(t)) <= tol
                  for t in range(t_start(), proj_len()))
    ratchet = all(annuity_pp(t) >= annuity_pp(t - 1) - tol
                  for t in range(t_start() + 1, proj_len()))
    return bool(stepped and ratchet)


def check_refund_run_off_resid(t):
    """The *Kapitalrückgewähr* run-off residual at month ``t``; zero everywhere.

    ``refund_pp(t) - max(refund_pp(t - 1) - R 1{payment month}, 0)``.  The refund declines
    by exactly one **guaranteed** instalment at each payment month and by nothing in
    between, and it is floored rather than allowed to go negative.
    """
    if t <= t_start():
        return 0.0
    step = annuity_guar_inst_pp(t) if is_payment_mth(t) else 0.0
    return refund_pp(t) - max(refund_pp(t - 1) - step, 0.0)


def check_refund_run_off():
    """True when the refund runs off one instalment at a time and reaches zero on schedule.

    Where no refund is elected it asserts the stronger thing: ``refund_pp(t)`` is
    identically zero, so a refund cannot leak into a contract that did not buy one.

    Where one is elected it asserts the recursion, that the benefit is non-increasing, that
    it has reached zero by the end of the projection, and — independently of the recursion —
    that the number of instalments needed to exhaust it is ``ceil(SP / R)`` counted
    directly.  The last is what catches a refund measured against the *total* annuity: the
    *Überschussrente* would retire the capital sooner and the count would not match.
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
    n_req = 0
    while n_req * r < prem_gross_level_pp() - tol:
        n_req = n_req + 1
    t_zero = first_pay_mth() + (n_req - 1) * pay_period_mths()
    if t_zero >= proj_len():
        return True
    if refund_pp(t_zero) > tol:
        return False
    if t_zero - pay_period_mths() >= max(t_start(), first_pay_mth()):
        if refund_pp(t_zero - pay_period_mths()) <= tol:
            return False
    return True


def check_payment_factor_resid(t):
    """The instalment-split residual at month ``t``; zero everywhere.

    ``annuity_payments(t) + claims(t, "GUARANTEE")`` less
    ``pols_if_init x A(t) x payment_factor(t)`` at a payment month, and less zero at every
    other month.  It is the arithmetic statement that the three legs — annuitant, survivor,
    guarantee beneficiary — partition the instalment exactly, with nothing double-counted
    and nothing dropped.
    """
    lhs = annuity_payments(t) + claims(t, "GUARANTEE")
    if is_payment_mth(t):
        rhs = pols_if_init() * annuity_pp(t) * payment_factor(t)
    else:
        rhs = 0.0
    return lhs - rhs


def check_payment_factor():
    """True when the instalment splits exactly into its three legs at every month."""
    tol = roll_fwd_tol() * max(prem_gross_level_pp() * pols_if_init(), 1.0)  # noqa: F821
    return bool(all(abs(check_payment_factor_resid(t)) <= tol
                    for t in range(t_start(), proj_len())))


def check_guarantee_certain_resid(t):
    """``payment_factor(t) - 1`` at a payment month inside the *Rentengarantiezeit*; else 0.

    Inside the guarantee the instalment is **certain**, whatever ``delta`` is: the full
    instalment goes out to the annuitant or to the beneficiaries, and the survivor's leg is
    gated off.  A factor above 1 means the survivor is being paid on top; a factor below 1
    means the guaranteed instalments are being decremented for survival, which is the
    single largest overstatement-of-margin error available on this product.
    """
    if is_payment_mth(t) and first_pay_mth() <= t < guar_end_mth():
        return payment_factor(t) - 1.0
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

    ``annuity_death_form() == "none"`` **or** (``guar_years() == 0`` and ``survivor_share() == 0``).

    The *Kapitalrückgewähr* and the *Rentengarantiezeit* both protect against early death —
    one with a declining lump sum, the other with a fixed number of payments — and a buyer
    who takes both pays for both.  Which German carriers permit the combination was not
    established, so this implementation makes them exclusive **[std]** and asserts the
    exclusivity rather than assuming it: the refund's implicit pricing equation is written
    against a plain annuity leg, and a model point combining the two would price a
    guarantee the solve does not see.
    """
    return bool(annuity_death_form() == "none"
                or (guar_years() == 0 and survivor_share() == 0.0))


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

    Behind the statement stand the result columns of the schema build, ``res_tariff``, ``zzr``,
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
