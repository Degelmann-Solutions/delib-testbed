# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The by-policy projection of the :mod:`~.Index_DE_S` model.

The Space is parameterized by ``point_id``, so ``Projection[1]`` is an ItemSpace
projecting model point 1::

    >>> Projection[1].result_cf()          # the worked example's anchor cell
    >>> Projection.point_id = 8            # or switch the default

.. rubric:: Two clocks: a monthly frame over an annual *Indexjahr*

``t`` counts **policy months from issue**, 0-based. ``proj_len()`` is the **exclusive end**
of the frame, ``12 x (annuity_omega_age() - issue_age)``: the accumulation of
``acc_len_y() = ret_age - issue_age`` policy years up to *Rentenbeginn*, :func:`payout_t`,
and the payout behind it to the end of the table of the annuity role, so
``result_cf().index[-1] == proj_len() - 1``, and an in-force point at ``duration_init = 8``
opens at ``t = 96``.
A **new-business** point starts at ``t = 0``; an **in-force** point starts at
``t = t_start() = 12 x duration_init``, because ``t`` is counted from the policy's own inception
and not from the valuation date.

**Almost nothing on this product is monthly, and the argument of a cells says which clock
it is on.** Cells that state an **annual** construction take a 0-based policy year ``k``:
the premium and all three of its charges, the *Deckungskapital* and its § 169 Abs. 3
shadow, the whole *Indexjahr* — Cap, *Partizipationsquote*, the sum of the twelve capped
returns, the *Indexrendite* and the *Indexgutschrift* — the option budget and the safe-arm
credit, the *Höchststandsicherung* ledger, the guaranteed capital, the death benefit, the
surrender value and the maturity benefit. Cells that state a **month** take ``t``: the in
force, the two decrements, the claims, the expenses and every ``result_cf()`` column.
``duration(t) = t // 12`` is the bridge, ``policy_year(t) = duration(t) + 1`` is the
contractual 1-based label, ``age(t) = age_y(duration(t))`` steps on the **anniversary**, and
``is_anniv(t) = (t % 12 == 11)`` marks the month the annual machinery acts in.

**The one place the finer grid earns its keep is the *Indexjahr* itself.** Its twelve
monthly returns were already the mechanic and were already read month by month — but only
inside a single cells, invisible from the frame. ``index_year_month(t)``,
``index_return_mth(t)`` and ``index_return_capped_mth(t)`` now put them on the frame, one
row each, so the asymmetry the product turns on — capped above, **not** floored below — can
be read off month by month instead of inferred from a year's sum. What that cannot change
is the *settlement*: ``index_credit_pp(k)`` is struck at the year end and nowhere inside
it, because that is the contract.

The decrement rates keep the library's two speeds: ``mort_rate(t)`` and ``lapse_rate(t)``
return the **annual** rate of the policy year, and ``mort_rate_mth(t)`` and
``lapse_rate_mth(t)``, each ``1 - (1 - r)^(1/12)``, are what the recursion applies. Twelve
of each compound back to the year, which leaves the whole annual layer **bit-identical** to
the annual-step model this replaced, on all thirteen model points: the account, the ledger,
the guaranteed capital, every *Indexgutschrift*, the surrender value and premium income are
unchanged. What moved is the **split** of a year's exits between death and surrender, now
competing month by month rather than in one fixed annual order, and the expenses, which a
policy leaving mid-year now bears only for the months it was there.

At the end of month ``payout_t() - 1 = 12n - 1`` the accumulation ends at *Rentenbeginn*:
the share of the capital not annuitised (:func:`annuitised_share`, led by ``ann_option`` and
given by ``annuitize_share`` where it is a partial capital between 0 and 1) falls due as ``claims(12n - 1, "MATURITY")``, and the share annuitised buys the annuity of
the payout phase of the core, whose annuitants the frame carries from :func:`payout_t` on to
the end of the table of the annuity role (``docs/core.md``, "The Indexpolice on the payout
of the core").

.. rubric:: Two frames, and the third

:func:`result_cf` is the **monthly** cash flow statement and carries the five flows that
cross the contract boundary. :func:`result_cf_annual` sums it into policy years.
:func:`result_index` is the **annual state** behind both — the *Indexjahr*, the three
credits, the account, the ledger and the guaranteed capital — indexed by the 1-based
``policy_year``. The account movements live there and not in the cash flow statement:
they move once a year, and a statement whose columns do not all sum to its bottom line is
one a reader has to know which columns to skip.

.. rubric:: Input data

Inputs are **external files**: plain CSVs living in the model folder's parent directory,
``products/indexpolice/``, read at run time rather than stored inside the model. The
model folder therefore holds nothing but formulas — no ``_data/``, no IOSpec, no embedded
values — so a diff of the model shows logic changes only, and an input can be edited or
swapped without rewriting the model. This follows ``annuallife.TradLife_A``; contrast
``basiclife.BasicTerm_S``, which keeps its inputs *inside* the model.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``Index_DE_S`` folder without its parent's CSVs produces a model that reads and then
fails on first evaluation.

Each table has a filename Reference and a reader Cells, both on
:mod:`~.Index_DE_S.Data`, reached here through the ``data`` Reference:

=====================  =================================  ==========================
Reference              Cells                              File
=====================  =================================  ==========================
model_point_file       data.model_point_table()           model_point_table.csv
index_return_file      data.index_return_table()          index_return_table.csv
index_param_file       data.index_param_table()           index_param_table.csv
surplus_rate_file      data.surplus_rate_table()          surplus_rate_table.csv
election_file          data.election_table()              election_table.csv
lapse_file             data.lapse_table()                 lapse_table.csv
prem_freq_file         data.prem_freq_table()             prem_freq_table.csv
param_file             data.param()                       param_tariff_type.csv
=====================  =================================  ==========================

.. rubric:: Naming

Cells names follow lifelib's ``basiclife.BasicTerm_S`` and ``savings.CashValue_SE``
wherever those models have an analogue — ``pols_*`` for policy counts, ``av_pp`` and
``av_pp_at(t, timing)`` for the account value and its within-year reads, plural nouns for
cash flows, ``*_rate`` for rates, ``*_pp`` for per-policy amounts, ``claims(t, kind)``
with an uppercase ``kind`` string. The technical notes use compact actuarial symbols
instead. The mapping is:

=========================  ==============================  ===========================
Notes symbol               Cells                           Meaning
=========================  ==============================  ===========================
(none)                     model_point()                   The selected model point row
n = ann_start - entry      acc_len_y()                     Policy years of the
                                                           accumulation; last is n - 1
12 n                       payout_t()                      First month of the payout
(none)                     proj_len()                      Exclusive end, in months
t0 = 12 duration_init      t_start()                       First projected month
k0 = duration_init         k_start()                       First projected policy year
(none)                     duration_mth(t)                 Elapsed policy months, = t
k(t)                       duration(t)                     0-based policy year of month t
t + 1 (contractual)        policy_year(t)                  1-based policy year label
(none)                     is_anniv(t)                     Last month of a policy year
m(t)                       index_year_month(t)             Month of the Indexjahr, 1-12
x(k)                       age_y(k)                        Attained age in policy year k
x(t)                       age(t)                          The same, read at a month
l(t)                       pols_if(t)                      In force at the start of month t
l(t)(1-q), l(t+1)          pols_if_at(t, timing)           BEF_DECR / AFT_DEATH /
                                                           AFT_LAPSE
(year end)                 pols_surv_year_end(k)           Survivors the Indexjahr credit
                                                           is given to
(table)                    mort_rate_at_age(x)             Death rate of the tariff's
                                                           table at age x, tables.q
(table)                    mort_rate_base(t)               Its value at age(t)
f                          mort_be_factor()                0.75, table to best estimate
q_d(t)                     mort_rate(t)                    Annual death rate, f x table
q^m_d(t)                   mort_rate_mth(t)                The monthly rate applied
w_l(t)                     lapse_rate(t)                   Annual surrender rate applied
w^m_l(t)                   lapse_rate_mth(t)               The monthly rate applied
(table)                    lapse_rate_base(t)              The table rate before the
                                                           terminal-year override
(gate)                     lapse_factor(t)                 0 in the final policy year
phi                        prem_freq_load()                Ratenzahlungszuschlag
P_b(k)                     prem_gross_pp(k)                Annual-mode premium of year k
P(k)                       prem_pp(k)                      Premium actually paid,
                                                           P_b(k) x phi x s(k) + N(k)
s(k)                       prem_flow_share_y(k)            Share of the year's instalments
                                                           that flow (core)
N(k)                       prem_back_paid_pp(k)            Back payment of the year, 0.0
(none)                     prem_gross_paid_pp(k)           P_b(k) x s(k) + N(k), counted
                                                           by the guarantee
(none)                     prem_inst_pp(t)                 P(k) in a due month, else 0
(none)                     prem_due(t)                     Whether P falls due in month t
BS                         beitragssumme()                 Beitragssumme
alpha(k)                   prem_charge_acq_pp(k)           Acquisition charge, tariff
alpha_5(k)                 prem_charge_acq_min_pp(k)       The same on the 5-year spread
beta P(k)                  prem_charge_adm_pp(k)           Premium administration charge
P+(k)                      prem_to_av_pp(k)                Premium credited to the account
Pi(k)                      prem_gross_cum_pp(k)            Cumulative annual-mode premium
Pi_s(k)                    prem_sav_cum_pp(k)              Cumulative savings parts, the base
                                                           where guarantee_base is savings
A(k)                       av_pp(k)                        Deckungskapital at the start
(within year)              av_pp_at(k, timing)             BEF_PREM / AFT_PREM /
                                                           AFT_CHARGE / AFT_GUAR /
                                                           AFT_CREDIT
gamma, F(k)                charge_admin_av_ann, av_charge_pp(k)    Reserve charge rate; amount; charge_admin_pup_av_ann while premium-free
i_g, I(k)                  int_rate(p), guar_int_pp(k)     Rechnungszins; guaranteed
                                                           interest
(shadow)                   av_min_pp(k), av_min_pp_at(..)  The 169 Abs. 3 account
G(k)                       index_base_pp(k)                Participating capital of the
                                                           Indexjahr
b(k)                       surplus_rate(k)                 Declared Ueberschussanteilsatz
w(k)                       elect_index(k)                  Fraction elected to the index
B(k)                       opt_budget_pp(k)                Option budget, spent
U(k)                       surplus_credit_pp(k)            Safe-arm credit
r(k,m)                     index_return(k, m)              The month's index return
r(t)                       index_return_mth(t)             The same, read at a month
C(k), q(k)                 index_cap(k), index_quote(k)    Monthly Cap; Partizipationsquote
min(r, C)                  index_return_capped(k, m)       Capped above, not floored below
min(r, C)                  index_return_capped_mth(t)      The same, read at a month
S(k)                       index_sum(k)                    Sum of the twelve capped months
Y(k)                       index_return_year(k)            Compounded raw year return
rho(k)                     index_credit_rate(k)            The Indexrendite
X(k)                       index_credit_pp(k)              The Indexgutschrift
(diagnostic)               index_budget_ratio()            Credits over budget
K(k)                       credit_cum_pp(k)                Hoechststandsicherung ledger
guar_level Pi(k)           guar_floor_pp(k)                The Beitragsgarantie
Gamma(k)                   guar_cap_pp(k)                  Guaranteed capital
D(k)                       db_pp(k)                        Death benefit
V(k)                       cv_pp(k)                        Surrender value
(guarantee_scope)          guar_surr_floor_pp(k)           Floor of V(k): Gamma(k) on surrender,
                                                           or in the call phase; 0.0 on maturity
(169 Abs. 3)               min_surr_pp(k)                  Minimum surrender value
(Stornoabzug)              surr_charge_pp(k)               Surrender charge
M(n-1)                     mat_pp(k)                       Benefit at Rentenbeginn
D(k)                       benefit_death_pp(t)             db_pp(duration(t)) + term_bonus_exit_pp(duration(t)) + bonus_capital_exit_pp(duration(t))
V(k)                       benefit_lapse_pp(t)             cv_pp(duration(t)) + term_bonus_exit_pp(duration(t)) + bonus_capital_exit_pp(duration(t))
M(k)                       benefit_maturity_pp(t)          mat_pp(duration(t))
claims_death, ...          claims(t, kind)                 Benefit outgo by kind
(released)                 av_released(k)                  Account taken out by the exits
(none)                     expenses_maint(t)               (acquisition + maintenance) x l
E(t)                       expenses(t)                     Insurer expense outgo
net_cf(t)                  net_cf(t)                       Net cash flow, income positive
liability_cf(t)            liability_cf(t)                 The same stream, outgo positive
=========================  ==============================  ===========================

.. rubric:: Charges and expenses are two different things

A **charge** is a deduction from the policyholder's *Deckungskapital*
(``prem_charge_acq_pp``, ``prem_charge_adm_pp``, ``av_charge_pp``); an **expense** is the
insurer's own cash outgo and appears in ``net_cf`` (``exp_acq_pp``, ``exp_maint_pp``).
They are of the same order here by construction, so the *Kostenüberschuss* is small. The
model does **not** close the MindZV loop — it does not compute a cost result, return half
of it to the policyholder and raise the declared rate — so changing an expense assumption
changes ``net_cf`` without changing what the policyholder receives. That is a stated
limitation of the reference implementation, not an oversight.

.. rubric:: The two steps that define the product

**Step 2 of the annual processing order:** the participating base is struck on the
**opening** balance, ``index_base_pp(k) = av_pp(k)``, *before* the year's premium. That
is why a new-business point credits nothing in its first year ``k = 0`` however well the
index does, and it is a **[std]** reading — whether the base is the whole *Deckungskapital*, an
index-participating sub-account or the accumulated *Überschussguthaben* alone was not
established, and a different reading rescales every credit in the model.

**Step 12:** the credit lands at the **end of the *Indexjahr*** and goes to the
**survivors**, :func:`pols_surv_year_end` — the opening cohort of the year less every death
and every surrender in any of its twelve months — while the premium, the charges and the
guaranteed interest are struck on the year's opening in-force ``pols_if(12k)``. The
decrementing lives paid the premium and earned the guaranteed interest before they left;
they did not see the *Indexjahr* out. ``av_released(k)`` is the account those exits carry
out of the fund, and it exists as a cells precisely so that ``check_av_roll_fwd()`` is exact
rather than approximate.

The asymmetry that follows is the product's own rule, and a model that pays two exits at
the same instant the same amount has lost it: death and surrender are struck on
``av_pp_at(k, "AFT_GUAR")``, the account **before** the year's credits, because a
mid-year exit forfeits the running *Indexjahr* **[std]**; the maturity is struck on
``av_pp(n)``, **including** them, because that contract ran the *Indexjahr* to its
end, and it is then floored at the *Beitragsgarantie* plus the whole locked-in ledger.

**The monthly grid dates that forfeiture.** On the annual grid every exit fell at a year
end and the forfeiture was a statement about an amount; here a surrender in month 7 of an
*Indexjahr* is a row of the frame, and the incentive the product carries — to surrender
just **after** a year closes rather than just before — is visible in the projection rather
than only in prose. What the grid does **not** do is pro-rate the payoff: no carrier
convention for that was established, so the forfeiture stays a **[std]** all-or-nothing
rule and the monthly grid says exactly when it bites.

.. rubric:: What is deliberately not here

No unit account, unit price or fund value — the capital is in the *Sicherungsvermögen*
and the surrender value is a reserve. No *Beitragsfreistellung* sub-population: German
lapse is a three-way decrement and this model carries surrender only. No *Dynamik*, no
*Zuzahlungen* beyond the one agreed payment of ``topup_m`` (:func:`topup_year`, read as an
account movement, ``technical-notes.md``, "The agreed Zuzahlung"), no *Rentengarantiezeit*, no
*Schlussüberschussanteil* beyond the terminal bonus entitlement of ``term_bonus_pp_init`` (:func:`mat_pp`, and pro rata to the years elapsed on a death or a surrender before it, :func:`term_bonus_exit_pp`), and the *Bewertungsreserven* share is the one share ``bwr_rate`` of the account at *Rentenbeginn*, the larger of it and the base amount ``sockel_pp_init`` (:func:`bwr_ret_pp`), with no further accrual. No dynamic surrender: on this contract the account cannot
fall from the index, so the usual driver is absent, and the driver that *is* present — a
run of zero *Indexjahre* — has no published calibration, so inventing one would put a
large unevidenced number at the centre of the result. No discounting, no
*Deckungsrückstellung*, no *Zinszusatzreserve*, no technical provisions and no tax.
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

# --- the model point ---------------------------------------------------------

def guar_level():
    """*Garantieniveau*: the *Beitragsgarantie* as a fraction of the *Beitragssumme*.

    The wrapper sets the floor, not the index module: a *Schicht 3* contract may be sold
    at 60 %, 80 %, 90 % or 100 %, while a *Riester* contract must guarantee 100 % of
    contributions and allowances by statute.  Every euro of guarantee not promised is a
    euro that can back risk assets and therefore a larger option budget — a feedback this
    model does **not** carry, so the *Garantieniveau* sensitivity it reports is only the
    maturity-floor effect.
    """
    return float(model_point()["guar_level"])


def payoff_form():
    """``"cap"`` (the monthly Cap design), ``"quote"`` (the *Partizipationsquote*),
    ``"cap_quote"`` (a Cap and a *Partizipationsquote* together), ``"quote_mth_pos"`` (a
    *Partizipationsquote* on the positive monthly returns) or ``"quote_min_return"`` (a
    *Partizipationsquote* with a minimum return).

    The two designs are **not** interchangeable and fail differently: the Cap gives away
    the large monthly moves and is hurt by volatility even in a year that ends well, while
    the *Quote* gives away a constant fraction in every state.  Model points 1 and 2 run
    them on the identical index path so the difference is visible rather than argued.

    In ``cap_quote`` the monthly returns of the *Indexjahr* are capped above, as in the Cap
    design, and summed; the contract credits the *Partizipationsquote* of that sum alone,
    never below zero: ``max(q(k) S(k), 0)`` in :func:`index_credit_rate_of`, bounded by
    ``max(q(k) x 12 C(k), 0)`` in :func:`index_credit_upper_of`.  Cap and quote are the
    columns ``cap`` and ``quote`` of the index's row in *index_param_table.csv*; the form
    adds no parameter and no item.

    In ``quote_mth_pos`` every positive monthly return of the *Indexjahr* counts with the
    *Partizipationsquote* and every negative one in full; the sum of the twelve so weighted
    is the *Indexrendite*, never below zero: ``max(S+(k), 0)`` in
    :func:`index_credit_rate_of`, with ``S+(k)`` of :func:`index_sum_pos_of`, bounded by
    ``q(k) max(r, 0)`` summed over the months in :func:`index_credit_upper_of`.  The quote is
    the same column ``quote``; the form adds no parameter and no item.

    In ``quote_min_return`` every *Indexjahr* credits the larger of a fixed minimum return,
    ``quote_min_return_rate`` (0.5 %), and the *Partizipationsquote* of the year's compounded
    return at the factor ``quote_min_return_factor`` (one half) times the index's quote:
    ``max(f q Y(k), r_min)`` in :func:`index_credit_rate_of`, bounded by the same with
    ``max(Y(k), 0)`` in :func:`index_credit_upper_of`.  The two parameters are rows of
    *param_tariff_type.csv* and are read only in this form.
    """
    v = model_point()["payoff_form"]
    if v not in ("cap", "quote", "cap_quote", "quote_mth_pos", "quote_min_return"):
        raise ValueError("invalid payoff_form")
    return v


def index_id():
    """The key into *index_return_table.csv* and *index_param_table.csv*."""
    return model_point()["index_id"]


def elect_id():
    """The key into *election_table.csv*: this policy's *Wahlrecht* path."""
    return model_point()["elect_id"]


def elect_w_init():
    """The share of the account in the index arm in the running *Indexjahr* at the valuation
    date, from the class column ``elect_w_init``; 1.0, the whole account, the neutral value.

    The election of the year in force at the valuation date, which the path ``elect_id``
    declares for the years from conclusion: on a point in force it stands for the path's
    value of its first projected year (:func:`elect_index`).
    """
    return float(model_point()["elect_w_init"])


def elect_step():
    """The steps in which the share of the index arm is elected, from the class column
    ``elect_step``: 0.0 for any share, the neutral value, 0.25 for quarters, 1.0 for all or
    nothing.  Where it is above 0, an election that is no multiple of it raises
    ``ValueError`` (:func:`elect_index`)."""
    return float(model_point()["elect_step"])


def index_id2():
    """The key of a second index, from the class column ``index_id2``; ``"-"`` for none, the
    neutral value.  With :func:`index_share2` above 0 the account of an *Indexjahr* follows
    two indices (:func:`index_parts`)."""
    return str(model_point()["index_id2"])


def index_share2():
    """The share of the account that follows the second index :func:`index_id2`, from the
    class column ``index_share2``; 0.0, none, the neutral value."""
    return float(model_point()["index_share2"])


def index_id_next():
    """The key of the index from the switch month :func:`index_switch_m` on, from the class
    column ``index_id_next``; ``"-"`` for no switch, the neutral value."""
    return str(model_point()["index_id_next"])


def index_switch_m():
    """The policy month of the switch of the index, counted from 1, from the class column
    ``index_switch_m``; 0 for never, the neutral value.  An event month of the core's form
    (``event_acts``, ``event_t``): from it on the first index is :func:`index_id_next`."""
    return int(model_point()["index_switch_m"])


def fx_factor_on():
    """1 where a currency factor applies to the *Indexrendite* of the index, from the class
    column ``fx_factor_on``; 0 otherwise, the neutral value. Read by :func:`fx_adjusted` alone."""
    return int(model_point()["fx_factor_on"])


def death_min_rate():
    """The *Mindesttodesfallschutz* floor on the death benefit, as a fraction of ``BS``.

    0.50 on the shipped points that carry it: the standard formulation of the condition
    that a contract concluded from 1 April 2009 must satisfy for the favourable
    half-income treatment of a *Kapitalabfindung*.  It is a floor on the benefit and never
    a sum at risk added to it.
    """
    return float(model_point()["death_min_rate"])


def ann_option():
    """``"annuity"`` or ``"cash"``: what the capital at *Rentenbeginn* becomes.

    ``"annuity"`` converts the whole capital into the annuity of the payout, ``"cash"`` pays
    it as a *Kapitalabfindung*; :func:`annuitised_share` reads it.  The *Kapitalwahlrecht*
    is a configuration of the model point, not a take-up rate: modelling it as a rate would
    stand in for a tax comparison this model does not perform.
    """
    v = model_point()["ann_option"]
    if v not in ("annuity", "cash"):
        raise ValueError("invalid ann_option")
    return v


def annuitize_share():
    """The share of the capital at *Rentenbeginn* that the model point states to annuitise,
    from the column ``annuitize_share``: 0.0, not set, the neutral value.

    Read by :func:`annuitised_share` alone. A value above 0 and below 1 is a partial capital
    (*Teilkapital*) at *Rentenbeginn*, and it takes effect only where :func:`ann_option` is
    ``"annuity"``.
    """
    return float(model_point()["annuitize_share"])


def annuitised_share():
    """The share of the capital at *Rentenbeginn* converted into the annuity, 0 to 1.

    Where :func:`ann_option` is not ``"annuity"`` it is 0.0: the whole capital is paid. Where
    it is ``"annuity"``, the share is :func:`annuitize_share` if that lies strictly between 0
    and 1, a partial capital; in every other case, the neutral value 0.0 of the column (not
    set) and the value 1, it is 1.0: the whole capital is annuitised.

    The rest of the capital, ``1 -`` the share, is paid at *Rentenbeginn* as
    ``claims(t, "MATURITY")``; the share buys the annuity, and the core's instalments of the
    payout take it, so the one share acts on the maturity, the payout, the reserve and the
    refund alike.

    Override reason: the capital choice of the Indexpolice is its column ann_option, which
    leads, and its column annuitize_share, which gives the share of a partial capital
    (docs/core.md, "The Indexpolice on the payout of the core";
    products/indexpolice/technical-notes.md, "The partial capital at *Rentenbeginn*")
    """
    if ann_option() != "annuity":
        return 0.0
    share = annuitize_share()
    if 0.0 < share < 1.0:
        return share
    return 1.0


def surr_charge_on():
    """1 if the contractual *Stornoabzug* applies to this policy, 0 if not.

    A *Stornoabzug* is effective only if it is agreed, appropriate **and quantified in the
    contract**, so a tariff without the clause is a real configuration and not a special
    case.
    """
    return int(model_point()["surr_charge_on"])


# --- the frame ---------------------------------------------------------------

def horizon_age():
    """The attained age at which the projection ends: the core's ``annuity_omega_age()``, the
    end age of the table of the annuity role.

    So ``proj_len() = 12 x (annuity_omega_age() - issue_age())``: the frame runs over the
    accumulation up to *Rentenbeginn*, :func:`payout_t`, and over the payout behind it, up to
    the age nobody in payment reaches.  The accumulation has :func:`acc_len_y` policy years,
    n; policy year ``n - 1`` is its last and ends at *Rentenbeginn*, at time ``n``, when the
    capital falls due, ``av_pp(n)`` and ``guar_cap_pp(n)`` being the time-``n`` per-policy
    amounts the maturity benefit is struck on.

    Override reason: the frame runs over the accumulation and the payout of the annuity to
    the end age of the annuitants' table (docs/core.md, "The Indexpolice on the payout of the
    core")
    """
    return annuity_omega_age()                                       # noqa: F821


def payout_start_mth():
    """The completed policy months at *Rentenbeginn*, where the payout phase starts, lengthened
    by an agreed extension of the deferment; -1, none.

    ``12 x (ret_age() - issue_age())``, the months from issue to the attained age the model
    point states as *Rentenbeginn*, plus the core's :func:`deferment_extension_m` of it: the
    months of an extension agreed from ``extend_m`` by ``extend_term_m``, where the extension
    acts and lies before that start.  -1 where ``ret_age()`` is 0, as the core has it.  The
    account, the index years and the charges run to the extended start, and the annuity is
    struck at the *Rentenfaktor* of the later age through :func:`ret_start_mth`; the premium
    stops after ``prem_term_y()`` years, as agreed.

    Override reason: an agreed extension moves the start of the payout later by its months,
    products/indexpolice/technical-notes.md, "An agreed extension of the deferment"
    """
    if ret_age() <= 0:                                               # noqa: F821
        return -1
    months = 12 * (ret_age() - issue_age())                          # noqa: F821
    return months + deferment_extension_m(months)                    # noqa: F821


def payout_t():
    """The first month of the payout on the frame, whose start is *Rentenbeginn*.

    The core's ``ret_start_mth()``, the policy months at *Rentenbeginn* (``12 x (ret_age -
    issue_age)``, moved by ``ret_shift_m`` within ``ret_age_earliest`` and
    ``ret_age_latest``), on this frame's clock, which counts policy months from issue.  The
    accumulation is ``t = t_start() ... payout_t() - 1``: the end of its last month is
    *Rentenbeginn*, where the capital is converted, and the core's phase
    ``claim_status_mth`` turns ``annuity`` at ``payout_t()``; a point in the call phase
    (``claim_status`` ``call_phase`` or ``call_from_m``) defers up to it.

    The account of this tariff is annual, so *Rentenbeginn* falls on a policy anniversary: a
    start inside a policy year raises ``ValueError``, as do a point in payment at the
    valuation date (the core's ``is_payout_init()``) and a start at or before the valuation
    month.  This product opens no Rentner.
    """
    if is_payout_init():                                             # noqa: F821
        raise ValueError("the Indexpolice opens no point in payment at the valuation date: "
                         "claim_status " + claim_status())           # noqa: F821
    start = ret_start_mth()                                          # noqa: F821
    if start <= t_start():                                           # noqa: F821
        raise ValueError("Rentenbeginn at policy month " + str(start)
                         + " lies at or before the valuation month " + str(t_start()))  # noqa: F821
    if start % 12 != 0:
        raise ValueError("Rentenbeginn at policy month " + str(start)
                         + " lies inside a policy year: ret_shift_m " + str(ret_shift_m()))  # noqa: F821
    return start


def acc_len_y():
    """n: the policy years of the accumulation, ``payout_t() // 12``.

    The annual machinery runs over ``k = k_start() ... n - 1``: the premium, the charges,
    the account, the *Indexjahr*, the surrender and the death benefit of the accumulation;
    ``av_pp(n)`` and ``guar_cap_pp(n)`` are the time-``n`` amounts at *Rentenbeginn*.  No
    cell reads a table by policy year (surrender, surplus, election, index returns) at a
    year ``n`` or later.
    """
    return payout_t() // 12


def horizon_rest_mth():
    """The months of a policy year begun at which the frame ends: 0.

    Override reason: the horizon is an age, reached on a policy anniversary, not the policy
    term, so no months of a year begun follow it, docs/core.md
    """
    return 0


def index_month():
    """The calendar month, 1 to 12, in which the *Indexjahr* begins: the model point's column
    ``index_month``.

    1 on every shipped point, which is issued in January, so the *Indexjahr* runs with the
    policy year; :func:`index_year_offset_m` is the months from the anniversary to the
    index date.
    """
    return int(model_point()["index_month"])                         # noqa: F821


def index_year_offset_m():
    """The months from a policy anniversary to the index date after it, 0 to 11:
    ``(index_month() - issue_month()) % 12``, the core's calendar month of issue.

    0 where the *Indexjahr* runs with the policy year, as on every shipped point.  Where it
    is above 0 the account splits each policy year at its index date,
    :func:`index_date_mth` (``docs/core.md``, "The Indexjahr and the year begun of the
    Indexpolice"): the months before it and the months from it on share the year's charge
    and guaranteed interest pro rata, the base of the *Indexjahr* is struck on the balance
    at the index date, ``av_pp_at(k, "AT_INDEX")``, and the credit falls in the month the
    *Indexjahr* ends, :func:`index_credit_mth`.
    """
    return (index_month() - issue_month()) % 12                      # noqa: F821


def index_date_mth(k):
    """The month of the frame the *Indexjahr* k begins in, its index date: ``12 k +``
    :func:`index_year_offset_m`, inside policy year k; the anniversary ``12 k`` where the
    *Indexjahr* runs with the policy year.

    *Indexjahr* k is the one whose index date lies in policy year k: the cells of the
    *Indexjahr* (:func:`index_base_pp`, :func:`index_sum`, :func:`index_credit_pp`, ...)
    take its number, and they read the rows ``k`` of the tables by policy year.
    """
    return 12 * k + index_year_offset_m()


def index_year_first():
    """The first *Indexjahr* the projection credits: the one running at the valuation date,
    or where none runs yet, the first.

    ``k_start()`` where the *Indexjahr* runs with the policy year.  Off it, the *Indexjahr*
    whose index date is the last at or before the valuation month,
    ``(duration_mth(t_start()) - index_year_offset_m()) // 12``: ``k_start() - 1`` on a
    point valued before the index date of its policy year, whose running *Indexjahr* began
    in the year before; not below 0, since before the first index date of the contract no
    *Indexjahr* runs.
    """
    offset = index_year_offset_m()
    if offset == 0:
        return k_start()                                             # noqa: F821
    return max((duration_mth(t_start()) - offset) // 12, 0)          # noqa: F821


def index_years():
    """The *Indexjahre* the projection credits, ``index_year_first() .. acc_len_y() - 1``:
    the policy years ``k_start() .. n - 1`` where the *Indexjahr* runs with the policy year."""
    return tuple(range(index_year_first(), acc_len_y()))


def index_credit_mth(k):
    """The month whose end the credit of *Indexjahr* k falls at: the last month of the
    *Indexjahr*, ``index_date_mth(k) + 11``, the month before the next index date, and not
    after the last month of the accumulation, ``payout_t() - 1``: the *Indexjahr* that
    *Rentenbeginn* cuts short is credited at its end, on the months it ran
    (:func:`index_months_open`).  ``12 k + 11``, the end of policy year k, where the
    *Indexjahr* runs with the policy year."""
    return min(index_date_mth(k) + 11, payout_t() - 1)


def index_years_in(k):
    """The *Indexjahre* whose credit falls inside policy year k, in their order.

    ``(k,)`` where the *Indexjahr* runs with the policy year, its credit at the year's end.
    Off it, *Indexjahr* ``k - 1``, credited in the month before the index date of year k,
    where the projection credits it, and in the last year of the accumulation, ``n - 1``,
    also *Indexjahr* ``n - 1``, cut short at *Rentenbeginn*.
    """
    if index_year_offset_m() == 0:
        return (k,)
    out = ()
    if k - 1 >= index_year_first():
        out = out + (k - 1,)
    if k == acc_len_y() - 1:
        out = out + (k,)
    return out


def index_split_share(k):
    """The share of policy year k's reserve charge and guaranteed interest that falls in its
    months before the index date: ``index_year_offset_m() / 12``, the months from the
    anniversary to the index date, pro rata.

    0.0 where the *Indexjahr* runs with the policy year, and in the year ``k_start()`` of a
    point valued at or after the index date of its policy year, whose months before it lie
    before the frame: that year's charge and interest are struck whole from the index date
    on, as the year begun is struck whole on the balance at the valuation date.
    """
    offset = index_year_offset_m()
    if offset == 0:
        return 0.0
    if k == k_start() and duration_mth(t_start()) - 12 * k >= offset:  # noqa: F821
        return 0.0
    return offset / 12.0


def index_year_month(t):
    """``m(t)``: which month of its *Indexjahr* month t is, **1-based**:
    ``(duration_mth(t) - index_year_offset_m()) % 12 + 1``.

    Month 1 opens on the index date, the anniversary where the *Indexjahr* runs with the
    policy year, and month 12 closes on the next one.  This is the column of
    *index_return_table.csv* that month t reads — see :func:`index_return_mth` — and it is
    the one thing the annual grid could not name: the twelve capped returns were a sum
    computed inside a single row, and they are now twelve rows of the frame.
    """
    return (duration_mth(t) - index_year_offset_m()) % 12 + 1        # noqa: F821


def index_m_elapsed_init():
    """The months of the running *Indexjahr* elapsed at the valuation date, 0 to 11: the
    model point's column ``index_m_elapsed_init``.

    The state agrees with the clock: it is the month of the *Indexjahr* of the valuation
    month less one, ``index_year_month(t_start()) - 1``, the months of the policy year begun
    where the *Indexjahr* runs with it, and 0 before the first index date of the contract,
    where no *Indexjahr* runs; a point that states another number raises ``ValueError``.  0
    on every shipped point, each at an anniversary.
    """
    elapsed = int(model_point()["index_m_elapsed_init"])             # noqa: F821
    expected = 0
    if duration_mth(t_start()) - index_year_offset_m() >= 0:         # noqa: F821
        expected = index_year_month(t_start()) - 1                   # noqa: F821
    if elapsed != expected:
        raise ValueError("index_m_elapsed_init " + str(elapsed) + " is not the month "
                         + str(expected) + " of the Indexjahr at the valuation date")
    return elapsed


def index_ytd_return_init():
    """The index return of the running *Indexjahr* up to the valuation date: the model
    point's column ``index_ytd_return_init``, of meaning only where
    :func:`index_m_elapsed_init` is above 0.

    One return for the elapsed months, in the measure of the design: in the Cap design the
    sum of their capped monthly returns, which :func:`index_sum` adds to those of the months
    to come; in the *Partizipationsquote* design their compounded raw return, which
    :func:`index_return_year` compounds with those of the months to come.
    """
    return float(model_point()["index_ytd_return_init"])             # noqa: F821


def av_prem_ytd_pp_init():
    """The premiums and top-ups credited to the account since the last index date, per
    policy, at the valuation date: the model point's column ``av_prem_ytd_pp_init``, of
    meaning only where :func:`index_m_elapsed_init` is above 0.

    They stand in the account :func:`av_pp_init` states and do not take part in the
    running *Indexjahr*: :func:`index_base_pp` of the year begun leaves them out.
    """
    return float(model_point()["av_prem_ytd_pp_init"])               # noqa: F821


def index_year_begun(k):
    """Whether *Indexjahr* k is the one begun at the valuation date: the first,
    :func:`index_year_first` (``k_start()`` where the *Indexjahr* runs with the policy
    year), of a point whose :func:`index_m_elapsed_init` is above 0.

    That year's months before the valuation date stand outside the frame: their return is
    :func:`index_ytd_return_init`, the table is read for the months from the valuation
    month on, :func:`index_months_open`, and its base leaves out the premiums since the
    index date.  False on every shipped point.
    """
    return k == index_year_first() and index_m_elapsed_init() > 0    # noqa: F821


def index_months_open(k):
    """The months of *Indexjahr* k whose returns the table gives, 1-based: 1 to 12, and in
    the year begun at the valuation date the months after the elapsed ones,
    ``index_m_elapsed_init() + 1`` to 12.  Off the policy year the last *Indexjahr*,
    ``n - 1``, ends at *Rentenbeginn*, after ``12 - index_year_offset_m()`` months, and
    gives those."""
    offset = index_year_offset_m()
    if offset == 0:
        if index_year_begun(k):
            return tuple(range(index_m_elapsed_init() + 1, 13))
        return tuple(range(1, 13))
    last = 12
    if k == acc_len_y() - 1:
        last = 12 - offset
    first = 1
    if index_year_begun(k):
        first = index_m_elapsed_init() + 1
    return tuple(range(first, last + 1))


# --- the premium and its charges ---------------------------------------------
def beitragssumme_years():
    """The premium years of the *Beitragssumme*: ``prem_term_y()``, 1 for an *Einmalbeitrag*.

    Override reason: the premium term is the model point's ``prem_term_m`` in whole years,
    and a single premium is counted once, products/indexpolice/technical-notes.md:644
    """
    if prem_form() == "single":
        return 1
    return prem_term_y()


def prem_gross_level_pp_changes():
    """The agreed changes of the level annual gross premium: ``((prem_adj_m(), factor x premium),)``
    from the policy month :func:`prem_adj_m` on, ``()`` where no adjustment is agreed.

    The hook of the core's :func:`prem_gross_level_pp_mth`. An adjustment is agreed where
    ``prem_adj_m()`` is an event month, 0 for never; the factor is :func:`prem_adj_factor_agreed`,
    and the pair takes it on the premium of the contract, :func:`prem_gross_level_pp`. Whether
    the month lies before the valuation date is not tested here: the core's :func:`event_value`
    takes no effect from a past month. On a single premium the hook is empty, the premium being
    paid once. The *Beitragssumme* and the acquisition charges stay on :func:`prem_gross_level_pp`.

    Override reason: the annual premium changes by the agreed factor from the policy month
    prem_adj_m, the *Beitragsanpassung* the contract agrees (products/indexpolice/technical-notes.md, "The premium")
    """
    if prem_adj_m() == 0 or prem_form() == "single":                 # noqa: F821
        return ()
    return ((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)  # noqa: F821


def prem_gross_pp(k):
    """``P_b(k)``: the annual-mode premium of period k, per policy.

    :func:`prem_gross_level_pp_mth` at ``12 k``, the first month of the year: the cell of the
    month, which is :func:`prem_gross_level_pp` in every period unless an agreed premium
    adjustment (:func:`prem_gross_level_pp_changes`) holds from that month on. This tariff has
    no *Beitragsdynamik*.  It carries no end of the premium term; whether a premium falls due in
    period k is :func:`prem_due` alone, which the cells of the amounts paid and charged read.
    """
    return prem_gross_level_pp_mth(12 * k)                           # noqa: F821


def prem_freq_changes():
    """The agreed changes of the premium payment frequency: ``((change_m(), prem_freq_next()),)``
    from the policy month :func:`change_m` on, ``()`` where no change is agreed.

    The hook of the core's :func:`prem_freq_mth`. A change is agreed where ``prem_freq_next()``
    names a frequency of the table and ``change_m()`` is an event month, 0 for never; on
    ``-`` or on 0 the hook is empty. Whether the month lies before the valuation date is not
    tested here: the core's :func:`event_value` takes no effect from a past month, so the
    pair stands for the model point as it is.  The loading :func:`prem_freq_load_mth` reads
    the frequency of the month, and the Beitragssumme does not: it stays on the annual-mode
    premium whatever the frequency.

    Override reason: the payment frequency changes from the policy month change_m, the
    *Zahlweise* the contract agrees for the rest of its term (products/indexpolice/technical-notes.md, "The premium")
    """
    if prem_freq_next() == "-" or change_m() == 0:                   # noqa: F821
        return ()
    return ((change_m(), prem_freq_next()),)                         # noqa: F821


def prem_pp(k):
    """``P(k)``: the premium actually paid in period k, ``P_b(k) x phi x s(k) + N(k)``.

    The agreed premium of the year, ``P_b(k) x phi``, times the core's
    ``prem_flow_share_y(k)``, the share ``s(k)`` of the year's instalments, by the frequency,
    that fall due in a month in which the premium flows, plus the back payment of the year
    :func:`prem_back_paid_pp`, ``N(k)``.  The loading ``phi`` is the cell of the month
    :func:`prem_freq_load_mth` at ``12 k``, the first month of the year, the frequency in force
    when the year's premium is struck: from the policy year whose first month an agreed change
    of the frequency (:func:`prem_freq_changes`) lies in, the premium carries the loading of
    the new frequency.  On every point with no change agreed, and on a single premium, that is
    :func:`prem_freq_load`.  Annual in advance, at the start of the policy year,
    and the agreed part zero in a period in which :func:`prem_due` makes none payable, which
    is also a year whose share is 0.  The share is 1 where the premium flows all year and 0
    in a state that holds over the year (``paid_up``, ``arrears``, ``dormant``, the agreed
    *Beitragsfreistellung* from the start of the year); a deferral or a pause takes the
    instalments of its months out of the year's premium (nine twelfths of a monthly payer's
    year for three months, the whole year of an annual payer where it holds in the first
    month), and the premium is still paid whole at the start of the *Indexjahr*, its amount
    alone following the share.  The year begun at the valuation date is not projected: its
    premium stands in the opening account, which holds what was paid.

    This is the amount that reaches :func:`premiums` and out of which the contractual
    charges are taken: the account :func:`prem_to_av_pp`, the administration charge
    :func:`prem_charge_adm_pp`, the shadow account :func:`av_min_pp_at` and
    :func:`prem_inst_pp` read it, and the *Beitragsgarantie* counts the same paid premium on
    the annual-mode basis, :func:`prem_gross_paid_pp`.  The amount that drives the
    *Beitragssumme* is the core's :func:`beitragssumme`, struck on :func:`prem_gross_level_pp`,
    the premium at conclusion, not on :func:`prem_gross_pp`, which carries an agreed adjustment.
    """
    paid = 0.0
    if prem_due(12 * k):
        paid = prem_gross_pp(k) * prem_freq_load_mth(12 * k) * prem_flow_share_y(k)   # noqa: F821
    return paid + prem_back_paid_pp(k)


def prem_back_paid_pp(k):
    """``N(k)``: the amount per policy paid in period k as *Beitrag* beside the premium of the
    year, the deferred instalments paid back; 0.0.

    The place of a back payment of a *Stundung*: :func:`prem_pp` adds it to the paid premium
    of the year and :func:`prem_gross_paid_pp` to the premiums the *Beitragsgarantie* counts,
    so the account :func:`prem_to_av_pp`, the administration charge
    :func:`prem_charge_adm_pp`, the shadow account :func:`av_min_pp_at`, the guarantee
    :func:`prem_gross_cum_pp` and with it ``check_lock_in``, :func:`prem_inst_pp` and the
    result column ``premiums`` take it, at the first month of the policy year, also in a year
    without a premium of its own.  It carries no *Ratenzahlungszuschlag*: it is counted as it
    is paid.  The form pays nothing back; what is paid back in which year of the accumulation
    (one that starts at or after the valuation month ``t_start()``, the year begun standing
    in the opening account), with which interest (``deferred_prem_pp_init``, ``deferral_interest``,
    ``deferral_instalments_left``) is a rule's, which overrides this cell.
    """
    return 0.0


def prem_gross_paid_pp(k):
    """``P_b(k) x s(k) + N(k)``: the premium paid in period k on the annual-mode basis, the
    increment of the *Beitragsgarantie*'s premiums :func:`prem_gross_cum_pp`.

    The annual-mode premium :func:`prem_gross_pp` times the core's ``prem_flow_share_y(k)``
    where :func:`prem_due` makes the year's premium payable, else 0, plus the back payment of
    the year :func:`prem_back_paid_pp`: the guarantee counts the premium paid, not the one
    agreed, without the *Ratenzahlungszuschlag*, as before.
    """
    paid = 0.0
    if prem_due(12 * k):
        paid = prem_gross_pp(k) * prem_flow_share_y(k)                  # noqa: F821
    return paid + prem_back_paid_pp(k)


def acq_charge_cap_bsum():
    """The cap of the acquisition charge per unit of the *Beitragssumme*, per tariff and generation.

    The tariff's own *Höchstzillmersatz* ``charge_acq_cap_bsum_once`` where it is positive:
    40 per mille for the generations 2007, 2012 and 2013 (issue 2007 to 2014), through
    ``param_keyed.csv``.  Where it is zero, which is every other point, the cap is the core's
    ``zillmer_cap_bsum``, the DeckRV § 4 cap of 25 per mille, as before.  Both acquisition
    charge profiles, the account's and the five-year shadow account's, cap at this value.
    """
    cap = param("charge_acq_cap_bsum_once")                           # noqa: F821
    if cap > 0:
        return cap
    return param("zillmer_cap_bsum")                                  # noqa: F821


def charge_acq_makler_bsum():
    """The *Amortisationszuschlag* of the sales channel *Makler* per unit of the *Beitragssumme*.

    ``charge_acq_makler_bsum_once``, 15 per mille, where ``sales_channel()`` is ``makler`` and
    the point is not a *Nettotarif*; 0.0 on every other point, the neutral value. It is not
    limited by :func:`acq_charge_cap_bsum`, and it is taken in the rates and years of the
    acquisition charge of the tariff, so :func:`prem_charge_acq_pp` and
    :func:`prem_charge_acq_min_pp` add it outside their ``min`` and on the same spread.
    The cells are read, never the column ``model_point()``, and the net tariff goes first.
    """
    if is_net_tariff() or sales_channel() != "makler":                # noqa: F821
        return 0.0
    return param("charge_acq_makler_bsum_once")                       # noqa: F821


def expense_acq_makler_bsum():
    """The insurer's *Aufschlag* on its acquisition expense per unit of the *Beitragssumme*.

    ``expense_acq_makler_bsum_once``, 15 per mille, on the same condition as
    :func:`charge_acq_makler_bsum` (``sales_channel()`` ``makler``, not a *Nettotarif*); 0.0
    otherwise. It is incurred at inception together with :func:`exp_acq_pp`.
    """
    if is_net_tariff() or sales_channel() != "makler":                # noqa: F821
        return 0.0
    return param("expense_acq_makler_bsum_once")                      # noqa: F821


def is_direkt_point():
    """True on the sales channel *direkt* outside a *Nettotarif*, read through the cells only.

    The *Nettotarif* goes first: on ``net_tariff`` = 1 the direct-sales rule does not apply, and
    nothing in it changes. ``sales_channel()`` is ``standard`` on every shipped point, so the
    rule is off there and raises nothing.
    """
    return not is_net_tariff() and sales_channel() == "direkt"        # noqa: F821


def charge_acq_base_bsum():
    """The tariff's acquisition charge per unit of the *Beitragssumme*, before the *Makler* surcharge.

    ``min(charge_acq_bsum_once, acq_charge_cap_bsum())``, the cap holding as before. On the
    sales channel *direkt* (not a *Nettotarif*, :func:`is_direkt_point`) there is no
    acquisition charge at all: 0.0, in the account and in the shadow account alike. A
    *Nettotarif* (``is_net_tariff()``) takes none in any channel and in any generation, so
    it goes first and returns 0.0 before the cap is read.
    """
    if is_net_tariff() or is_direkt_point():                          # noqa: F821
        return 0.0
    return min(param("charge_acq_bsum_once"), acq_charge_cap_bsum())  # noqa: F821


def expense_acq_base_bsum():
    """The tariff's acquisition expense per unit of the *Beitragssumme*, before the *Makler* surcharge.

    ``expense_acq_bsum_once`` (2.5 %, the generations' keyed rows included). On the sales
    channel *direkt* (not a *Nettotarif*) the insurer's actual acquisition cost is 5 per mille
    in every generation: ``expense_acq_direkt_bsum_once``, which no keyed row reaches. On a
    *Nettotarif* (``is_net_tariff()``) it is the same 5 per mille in every generation and
    channel, ``expense_acq_net_bsum_once``, since the policing carries no sales commission.
    """
    if is_net_tariff():                                               # noqa: F821
        return param("expense_acq_net_bsum_once")                     # noqa: F821
    if is_direkt_point():
        return param("expense_acq_direkt_bsum_once")                  # noqa: F821
    return param("expense_acq_bsum_once")                             # noqa: F821


def charge_admin_prem_rate():
    """``beta``: the premium-based *Verwaltungskosten* rate per unit of the premium collected.

    ``charge_admin_prem_inst``, 3 %. On the sales channel *direkt* (not a *Nettotarif*) the
    rate rises by ``acq_run_prem_direkt`` (2.5 percentage points) over the whole premium-paying
    term, so 5.5 %; the same rate in the account and in the shadow account.
    """
    rate = param("charge_admin_prem_inst")                            # noqa: F821
    if is_direkt_point():
        rate = rate + param("acq_run_prem_direkt")                    # noqa: F821
    return rate


def prem_charge_acq_pp(k):
    """``alpha(k)``: the acquisition charge deducted from the premium in period k.

    ``min(charge_acq_bsum_once, acq_charge_cap_bsum()) x BS`` spread evenly over the first
    ``min(acq_spread_years, prem_term_y())`` premium-paying years, i.e. over ``k < spread`` —
    2.5 % of the *Beitragssumme* at the DeckRV *Höchstzillmersatz* of 25 per mille, over
    five years, so 324.00 EUR a year on the anchor's 64,800.00 EUR.  On a single premium
    it is taken in full in the one period :func:`prem_due` makes the premium payable,
    there being only one premium to take it from.  A generation of issue 2007 to 2014 pays
    40 per mille in its place (``charge_acq_bsum_once`` and the cap both keyed).

    On a *Makler* point that is not a *Nettotarif* the *Amortisationszuschlag*
    :func:`charge_acq_makler_bsum` (15 per mille of the *Beitragssumme*) is added to the
    charge outside the ``min``, so the cap does not bind it, and it is spread on the same
    years, or taken at once on a single premium.

    This is a **charge**, a deduction from the policyholder's account.  The insurer's own
    acquisition **expense** is :func:`exp_acq_pp`, falls in one lump at inception, and is
    the *Zillmer* strain the five-year recovery works off.

    The state of the months: the charge is struck on the *Beitragssumme* of the contract as
    written, not on the premium paid, so it reads :func:`prem_due` for the year alone, not
    the share of its instalments that flow: a year whose share is above 0 takes the year's
    instalment of the charge whole, a year whose share is 0 (a deferral or a pause over all
    its instalments, a paid-up year) none, as a year without a premium took none before.
    """
    if not prem_due(12 * k):
        return 0.0
    charge = (charge_acq_base_bsum()
              + charge_acq_makler_bsum()) * beitragssumme()           # noqa: F821
    if prem_form() == "single":
        return charge
    spread = min(param("acq_spread_years"), prem_term_y())           # noqa: F821
    return charge / spread if k < spread else 0.0


def prem_charge_acq_min_pp(k):
    """``alpha_5(k)``: the same charge on the **five-year** spread of § 169 Abs. 3 VVG.

    Acquisition and distribution costs must be spread over at least the first five years
    for the purpose of the *Mindestrückkaufswert*, whatever the tariff does — so this
    profile reads the core item ``surr_spread_years``, not ``acq_spread_years``, which is a tariff
    parameter and not a statutory one.  With ``acq_spread_years = 5`` the two coincide exactly
    and the floor is a no-op, which is the point: delib's charge profile is already at the
    statutory floor.  Set ``acq_spread_years = 1`` and the floor bites.

    A single premium is taken once, so there is no second premium over which to spread
    anything and the two profiles coincide there by construction rather than by parameter.

    The *Makler* *Amortisationszuschlag* :func:`charge_acq_makler_bsum` is in this shadow
    account too, so the account and its § 169 floor move by the same amount.

    Like :func:`prem_charge_acq_pp` it is struck on the *Beitragssumme* and reads
    :func:`prem_due` for the year alone, not the share of its instalments that flow.
    """
    if not prem_due(12 * k):
        return 0.0
    charge = (charge_acq_base_bsum()
              + charge_acq_makler_bsum()) * beitragssumme()           # noqa: F821
    if prem_form() == "single":
        return charge
    spread = min(param("surr_spread_years"), prem_term_y())          # noqa: F821
    return charge / spread if k < spread else 0.0


def prem_charge_adm_pp(k):
    """``beta P(k)``: the premium-based administration charge, 3 % of the premium collected.

    *Verwaltungskosten* taken as the premium is credited, on the paid premium :func:`prem_pp`,
    so it follows the share of the year's instalments that flow and the back payment.
    **[std]**: no German insurer publishes a charge level for this product.
    """
    return charge_admin_prem_rate() * prem_pp(k)


def prem_to_av_pp(k):
    """``P+(k)``: the part of the premium credited to the account.

    ``P(k) - alpha(k) - beta P(k)``.  On the anchor's first five years that is
    ``2,400.00 - 324.00 - 72.00 = 2,004.00 EUR``, and 2,328.00 EUR thereafter.  Negative
    values are possible in principle on a tariff whose charges exceed the premium; none of
    the shipped points is one.
    """
    return prem_pp(k) - prem_charge_acq_pp(k) - prem_charge_adm_pp(k)


def prem_to_av(k):
    """The premium credited to the account at fund level: ``P+(k) x l(k)``.

    Struck on the **opening** in-force of the policy year, :func:`pols_year_open`, because
    the lives that decrement during the year have already paid the year's premium in
    advance.
    """
    return prem_to_av_pp(k) * pols_year_open(k)


def prem_gross_cum_pp(k):
    """``Pi(k)``: cumulative annual-mode premiums paid to time k, the start of period k.

    Starts at the core's ``prem_cum_pp_init()``, the premiums already paid at
    ``t_start()``, here on the annual-mode basis, the base of the guarantee so far, and
    adds the premium paid in each year, :func:`prem_gross_paid_pp`: ``P_b(k)`` times the
    share of the year's instalments that flow where :func:`prem_due` makes it payable, plus
    the back payment of the year, so ``Pi(n)`` — the value at *Rentenbeginn* — is the
    whole *Beitragssumme* for a policy that pays throughout, and a deferral or a pause leaves
    the instalments it took out of the guarantee.  Non-decreasing by construction, the paid
    premium being non-negative, which is half of why :func:`guar_cap_pp` is monotone.
    """
    if k <= k_start():
        return prem_cum_pp_init()
    return prem_gross_cum_pp(k - 1) + prem_gross_paid_pp(k - 1)


def prem_sav_cum_pp(k):
    """``Pi_s(k)``: cumulative savings parts of the premiums to time k, the start of period k,
    per policy: the base of the *Beitragsgarantie* where the guarantee refers to the savings
    parts, ``guarantee_base()`` ``"savings"``, read by :func:`guar_floor_pp` alone.

    The savings part of a premium is the part credited to the account, after the
    acquisition and the administration charge: :func:`prem_to_av_pp`, ``P+(k)``. Before the
    valuation date there is no stock of such parts, so the premiums paid so far,
    :func:`prem_cum_pp_init`, stand for them; from ``k_start()`` on each year adds its
    ``prem_to_av_pp(k - 1)``. Non-decreasing where ``prem_to_av_pp`` is not negative, as on
    every shipped point.

    Override reason: the guarantee refers to the savings parts of the premiums, not the gross
    ones (products/indexpolice/technical-notes.md, "The Beitragsgarantie on the savings parts")
    """
    if k <= k_start():                                               # noqa: F821
        return prem_cum_pp_init()                                    # noqa: F821
    return prem_sav_cum_pp(k - 1) + prem_to_av_pp(k - 1)


def prem_due(t):
    """Whether the year's premium falls due at the **beginning** of month t.

    ``duration_mth(t) % 12 == 0`` — the first month of a policy year and no other — in a
    projected policy year of the premium term: ``duration(t) < prem_term_y()`` on the level
    form, which may be shorter than the projection (model point 13 stops paying after
    policy year 12, ``k = 11``, and runs to policy year 22), and the first projected
    period ``k_start()`` alone on the single form, which pays the whole premium there; and
    on the level form in a year in which some of the premium flows, the core's
    ``prem_flow_share_y(k)`` above 0: the state of the months of the year, not that of its
    first month alone, so a deferral or a pause that holds at the anniversary and ends inside
    the year leaves the year payable, at the share :func:`prem_pp` applies, and one that
    covers every instalment of the year, or a state that holds over it, makes none payable.
    This cell is the only source of a zero for the end of the premium term:
    the premium cells of the year grid read it at ``12 k``, the first month of their year,
    and none tests the term itself.  No month before ``t_start()`` makes one payable: on a
    point in a policy year begun the year's premium was paid at its anniversary, before the
    valuation date, and stands in the account and in ``prem_cum_pp_init()`` the point states.

    The *Beitrag* of this tariff is payable in advance for the *Versicherungsperiode*,
    which is the year (§ 12 Abs. 1 VVG), and the *Indexjahr* the whole product turns on is
    struck on the balance standing at the anniversary: splitting the premium without
    splitting the *Indexjahr* would credit a policy with a year it did not pay for.  The
    *Ratenzahlungszuschlag* :func:`prem_freq_load_mth` is what a sub-annual *Zahlweise* costs,
    read at the first month of the year, and it remains the whole of what the *Zahlweise*
    does here, a change of it included.
    """
    if duration_mth(t) % 12 != 0 or t < t_start():                   # noqa: F821
        return False
    k = duration(t)
    if k < k_start() or k >= acc_len_y():
        return False
    if prem_form() == "single":
        return k == k_start()
    return k < prem_term_y() and prem_flow_share_y(t // 12) > 0.0      # noqa: F821


def pup_start_mth():
    """The first paid-up month of the agreed *Beitragsfreistellung*, on the scale of
    ``duration_mth``: ``duration_mth(event_t(pup_m()))``, the policy months ``pup_m() - 1``.

    The model point carries the election as its first paid-up policy month, the core's
    ``pup_m()``, counted from 1 with 0 for never; the core's ``event_t`` translates it into
    the month of the frame, and the core's state of a month, ``prem_status_mth``, reads the
    hook, so that :func:`prem_due` and :func:`prem_pp` ask through the core's
    ``prem_flow_share_y`` which of the year's instalments flow: from the month of the
    election on none flows, so a year that starts at or after it pays no premium, and the
    year in which it falls pays the share of its instalments due before it (the whole year
    for an annual payer, whose one instalment falls in its first month), at the start of the
    year as before.  -1 where ``pup_m()`` is 0,
    never.  What the paid-up contract insures beside it (the *Beitragsgarantie* on the
    premiums paid, the charges that stop with the premium) follows from the premium cells.

    Override reason: the election takes effect in its policy month, the premium falling due
    at the start of a policy year where it flows, products/indexpolice/technical-notes.md:289
    """
    m = pup_m()                                                      # noqa: F821
    return duration_mth(event_t(m)) if event_is_set(m) else -1      # noqa: F821


def reinstate_start_mth():
    """The completed policy months from which a premium-free contract pays premium again
    (*Wiederinkraftsetzung*), on the scale of :func:`duration_mth`; -1, never.

    ``reinstate_m() - 1``, the policy month of the agreed reinstatement, counted from 1, as
    completed months, where :func:`event_acts` holds (the event lies after the valuation
    date); -1 otherwise, which covers 0 and every past month. The core's
    :func:`prem_status_mth` turns the state ``paid_up`` (and ``dormant``) back into ``paying``
    from this month on, where it lies after :func:`prem_free_start_mth` and not before the
    valuation month. The contract pays again the agreed premium of each policy year whose
    first month lies at or after ``reinstate_m``, for as long as the premium term runs, and
    the reserve charge is the rate of the paying contract from that year on, since the year
    reads its state at its first month. A year that begins before ``reinstate_m`` and
    contains it pays the share of its instalments from that month on (:func:`prem_flow_share_y`),
    while the state at its first month still reads paid-up, so its reserve charge stays at
    the paid-up rate: a part-year, as agreed. No payment of the premium-free period is made,
    no period of the arrears or the deferment is checked, and no count of earlier
    reinstatements is tested: the event is taken as agreed and admissible. The
    *Beitragsgarantie* and the account grow again only with the premiums paid. The
    reinstatement holds also after the arrears have turned the contract paid-up
    (:func:`arrears_paid_up_m`). On the neutral value 0 and on any point not premium-free
    before ``reinstate_m``, the value is -1 or the state does not change, and nothing is
    raised.

    Override reason: the agreed reinstatement of the Indexpolice after a Beitragsfreistellung,
    products/indexpolice/technical-notes.md, "The agreed Wiederinkraftsetzung (`reinstate_m`)"
    """
    if event_acts(reinstate_m()):                                    # noqa: F821
        return reinstate_m() - 1                                     # noqa: F821
    return -1


def arrears_paid_up_m():
    """The months from the valuation date after which a contract in arrears turns ``paid_up``:
    the item ``arrears_m_to_paid_up`` of *param_tariff_type.csv*, 2 months.

    After the reminder (*Mahnung*) and the termination by the insurer the contract is
    premium-free (*Beitragsfreistellung*, sections 166 and 165 VVG), with the same two-month
    period as the Kapitallebensversicherung. The hook is read by :func:`prem_status_mth` and
    :func:`prem_free_start_mth` in the state ``arrears`` alone; on every other state the value
    is not read and no error is raised.

    Override reason: the Indexpolice's contract in arrears turns paid-up two months after the
    valuation date, a decision of the owner (products/indexpolice/technical-notes.md, "The
    premium and the arrears")
    """
    return int(param("arrears_m_to_paid_up"))                        # noqa: F821


def prem_inst_pp(t):
    """P(k): the year's premium per policy in **month** t, or zero.

    ``prem_pp(duration(t))`` where :func:`prem_due` makes the year's premium payable, or in
    the first month of a policy year of the accumulation from ``t_start()`` on where a back
    payment :func:`prem_back_paid_pp` is paid in a year without a premium of its own; zero
    in the other eleven months.  The core's :func:`premiums` weights it by the
    in-force at the **start of the policy year**, so premium income is **bit-identical** to
    the annual-step model this replaced.  Not further multiplied by ``(1 - q_d)``: decrements
    fall at the **end** of a month, so a life that dies in the first month of a policy year
    has paid that year's premium.

    Override reason: the year's premium falls due whole in the month ``prem_due`` makes it
    payable, products/indexpolice/technical-notes.md:685
    """
    k = duration(t)
    if prem_due(t):
        return prem_pp(k)
    if (duration_mth(t) % 12 == 0 and t >= t_start() and k < acc_len_y()  # noqa: F821
            and prem_back_paid_pp(k) != 0.0):
        return prem_pp(k)
    return 0.0


# --- the surplus, the election and the option budget -------------------------

def surplus_rate(k):
    """``b(k)``: the declared *Überschussanteilsatz* for period k.

    2.50 % a year of ``G(k)``, level over the projection **[std]**.  **This rate is the
    option budget.**  The insurer earns a return on the *Sicherungsvermögen*, the MindZV
    forces at least 90 % of the excess over the guarantee into the policyholders' share,
    the insurer declares a rate out of that, and a contract in the index arm has the
    declared amount spent on options instead of credited as interest.  An Indexpolice
    therefore has **exactly the same risk budget** as a classic contract of the same
    vintage and spends it differently.

    Holding it level is the strongest single simplification in this model: in reality the
    rate moves with the investment result, and the feedback from the *Garantieniveau*
    through the asset mix to the declared rate is not modelled at all.
    """
    table = data.surplus_rate_table_dict_of(                        # noqa: F821
        table_generation(data.surplus_rate_table_generations()))    # noqa: F821
    return float(table["surplus_rate"][k])


def elect_index(k):
    """``w(k)``: the fraction of year k's declared surplus directed to the index arm.

    The *Wahlrecht*, read from this policy's election path.  A fraction in [0, 1] rather
    than a flag, because some tariffs permit a partial election and all-or-nothing is then
    the special case ``w in {0, 1}``.  It is a **behavioural** assumption and not a
    contractual one: whether real policyholders revisit the election at all is not
    established, and ``always_index`` is a modelling choice made so that the base run
    demonstrates the index mechanic rather than a claim about behaviour.

    The election starts from the state of the valuation date: on a point in force
    (``is_new_business()`` false) the share of its first *Indexjahr*
    :func:`index_year_first` (``k_start()`` on the policy year) is :func:`elect_w_init`, the
    election of the running *Indexjahr*, and the path gives the
    years after it; on new business the path gives every year.  Where :func:`elect_step` is
    above 0 the share is elected in its steps, and a share that is no multiple of the step
    raises ``ValueError`` naming ``elect_step``.  On the neutral values (1.0, 0.0) every
    shipped point in force follows a path of 1.0 and so the path of today.
    """
    if k == index_year_first() and not is_new_business():            # noqa: F821
        w = elect_w_init()
    else:
        table = data.election_table_dict_of(                        # noqa: F821
            table_generation(data.election_table_generations()))    # noqa: F821
        w = float(table["w"][(elect_id(), k)])
    step = elect_step()
    if step > 0.0 and (w / step) % 1.0 != 0.0:
        raise ValueError("the election " + repr(w) + " of policy year " + str(k)
                         + " is no multiple of elect_step " + repr(step))
    return w


def index_base_pp(k):
    """``G(k)``: the participating capital of *Indexjahr* k — the **opening** balance.

    ``av_pp(k)``, struck **before** the year's premium and before the year's charges.
    Two consequences, both intended: a new-business point credits nothing in its first
    period ``k = 0`` however well the index does, because the base is zero; and a premium
    paid during a year participates only from the following one.

    Whether the base is the whole *Deckungskapital*, a defined index-participating
    sub-account or the accumulated *Überschussguthaben* alone **was not established** for
    any carrier.  delib takes the whole capital **[std]**.  This is the largest
    unquantified uncertainty in the product file: a different reading rescales every credit
    in the model, and it is a documentary gap rather than a modelling choice.

    In the *Indexjahr* begun at the valuation date (:func:`index_year_begun`) the opening
    balance of the year lies before the frame: the base is the account the point states
    less the premiums credited since the index date, ``av_pp(k_start()) -
    av_prem_ytd_pp_init()``, which take part from the following year, as a premium paid
    during a year does.

    Off the policy year (:func:`index_year_offset_m` above 0) the base is the balance at the
    index date of policy year k, ``av_pp_at(k, "AT_INDEX")``: the premium paid at the
    anniversary before it is in it with the charge and the interest of the months between,
    and a premium paid after it takes part from the following index date.
    """
    if index_year_offset_m() == 0:
        if index_year_begun(k):
            return av_pp(k) - av_prem_ytd_pp_init()
        return av_pp(k)
    if index_year_begun(k):
        return av_pp(k_start()) - av_prem_ytd_pp_init()                 # noqa: F821
    return av_pp_at(k, "AT_INDEX")


def opt_budget_pp(k):
    """``B(k)``: the option budget of *Indexjahr* k, ``w(k) b(k) G(k)``.

    The money the insurer spends buying the option package that replicates the promised
    payoff.  It is **spent, not credited**: if the *Indexjahr* ends at or below zero it has
    bought options that expired worthless, and that — the opportunity cost of one year's
    surplus — is the whole of the policyholder's downside.
    """
    return elect_index(k) * surplus_rate(k) * index_base_pp(k)


def surplus_credit_pp(k):
    """``U(k)``: the safe-arm credit of year k, ``(1 - w(k)) b(k) G(k)``.

    The part of the declared surplus **not** elected to the index arm, credited to the
    account as interest and guaranteed from the moment it is credited.  Zero throughout on
    the anchor, which elects the index arm in every year; the whole of the surplus on model
    point 11, which reduces the contract to a *klassische Rentenversicherung*.
    """
    return (1.0 - elect_index(k)) * surplus_rate(k) * index_base_pp(k)


def pols_surv_year_end(k):
    """The policies surviving to the **end of policy year k**, before any maturity.

    ``pols_if_at(12k + 11, "AFT_LAPSE")``: the opening cohort of the year less every death
    and every surrender in any of its twelve months.  This is the population the
    *Indexgutschrift* and the safe-arm credit are given to, because both are struck at the
    end of the *Indexjahr* and a life that left during it was not there for the payoff.

    On the annual grid this was ``pols_if_at(k, "AFT_LAPSE")`` and it is the same number:
    the two decrements compound geometrically, so the count at an anniversary is unchanged.
    What the monthly grid adds is that the lives which forfeited the year's credit are now
    dated — and the forfeiture is a month's event rather than a year-end lump.

    Where the core's ``exit_other_columns()`` names an exit, the further exits of the last
    month, ``pols_exit_other(12k + 11)``, are subtracted too: those of the earlier months
    have left ``pols_if`` already, and a life that left by a further exit was not there for
    the payoff either.

    Off the policy year k is the *Indexjahr*, and the survivors are those of its last month,
    :func:`index_credit_mth`, the month its credit falls in.
    """
    if index_year_offset_m() != 0:
        t = index_credit_mth(k)
        if exit_other_columns():                                     # noqa: F821
            return pols_if_at(t, "AFT_LAPSE") - pols_exit_other(t)   # noqa: F821
        return pols_if_at(t, "AFT_LAPSE")
    if exit_other_columns():                                         # noqa: F821
        return (pols_if_at(12 * k + 11, "AFT_LAPSE")
                - pols_exit_other(12 * k + 11))                      # noqa: F821
    return pols_if_at(12 * k + 11, "AFT_LAPSE")


def pols_death_year(k):
    """The deaths of policy year k, summed over its twelve months."""
    return sum(pols_death(t) for t in range(12 * k, 12 * k + 12))


def pols_lapse_year(k):
    """The surrenders of policy year k, summed over its twelve months."""
    return sum(pols_lapse(t) for t in range(12 * k, 12 * k + 12))


def pols_exit_other_year(k):
    """The further exits of policy year k, the core's ``pols_exit_other(t)`` summed over its
    twelve months; read only where the core's ``exit_other_columns()`` names an exit."""
    return sum(pols_exit_other(t) for t in range(12 * k, 12 * k + 12))  # noqa: F821


def surplus_credit(k):
    """The safe-arm credit at fund level: ``U(k) x pols_surv_year_end(k)``.

    On the **survivors**, not on the opening in-force: like the index credit, it is struck
    at the end of the *Indexjahr*, and the lives that died or surrendered during the year
    were not there for it.
    """
    return surplus_credit_pp(k) * pols_surv_year_end(k)


# --- the Indexjahr -----------------------------------------------------------

def index_return(k, m):
    """``r(k, m)``: the index return of month m of *Indexjahr* k, as a decimal.

    Read from row ``(index_id(), k)`` of *index_return_table.csv*, column ``m01`` ...
    ``m12``.  The *Indexjahr* is aligned with the policy year **[std]** on every shipped
    point; a contractual *Indexstichtag* inside the policy year, ``index_month``, begins
    *Indexjahr* k at :func:`index_date_mth`, and month m counts from it.

    The first index of the year, :func:`index_id_year`: ``index_id()``, or
    :func:`index_id_next` from an agreed switch on.
    """
    return index_return_of(index_id_year(k), k, m)


def index_return_of(key, k, m):
    """``r(k, m)`` of the index ``key``: row ``(key, k)`` of *index_return_table.csv*, column
    ``m01`` ... ``m12``; the read of every index of the account (:func:`index_parts`)."""
    table = data.index_return_table_dict_of(                        # noqa: F821
        table_generation(data.index_return_table_generations()))    # noqa: F821
    return float(table["m%02d" % m][(key, k)])


def index_id_changes():
    """The agreed switch of the first index as pairs ``(m, key)`` of the core's
    ``event_value``: ``((index_switch_m(), index_id_next()),)`` where :func:`index_id_next`
    is not ``"-"`` and the switch acts (``event_acts``), else ``()``, the neutral values.

    The account is annual on the *Indexjahr*, which runs with the policy year, so a switch
    acts at an index date: a switch month whose month of the frame is no first month of an
    *Indexjahr* (:func:`index_year_month` 1) raises ``ValueError`` naming
    ``index_switch_m``.  A switch of a past month is without effect, the point stating the
    index it switched to in ``index_id``.
    """
    m = index_switch_m()
    if index_id_next() == "-" or not event_acts(m):                  # noqa: F821
        return ()
    if index_year_month(event_t(m)) != 1:                            # noqa: F821
        raise ValueError("index_switch_m " + str(m) + " falls inside an Indexjahr; the"
                         " switch of the index acts at an index date")
    return ((m, index_id_next()),)


def index_id_year(k):
    """The key of the first index in *Indexjahr* k: ``index_id()``, changed by the switch of
    :func:`index_id_changes` from its year on, read through the core's ``event_value`` at the
    first month of the *Indexjahr*, its index date ``index_date_mth(k) - clock_offset_mth()``,
    the first month of policy year k where the *Indexjahr* runs with it."""
    changes = index_id_changes()
    if not changes:
        return index_id()
    return event_value(index_id(), changes, index_date_mth(k) - clock_offset_mth())  # noqa: F821


def index_parts(k):
    """The indices the account of *Indexjahr* k follows, pairs ``(key, share)``.

    ``((index_id_year(k), 1.0),)``, one index, on the neutral values; where
    :func:`index_id2` is not ``"-"`` and :func:`index_share2` is above 0,
    ``((index_id_year(k), 1 - index_share2()), (index_id2(), index_share2()))``.  The shares
    split the account at every index date: each part is its share of the base
    (:func:`index_part_base_pp`) and is credited at the rate of its own index
    (:func:`index_credit_part_pp`).  The return so far of an *Indexjahr* begun is one return,
    so two indices in the year begun raise ``ValueError``.
    """
    share2 = index_share2()
    if index_id2() == "-" or share2 == 0.0:
        return ((index_id_year(k), 1.0),)
    if index_year_begun(k):
        raise ValueError("index_id2 in the Indexjahr begun: index_ytd_return_init is the"
                         " return so far of one index")
    return ((index_id_year(k), 1.0 - share2), (index_id2(), share2))


def index_return_mth(t):
    """``r(t)``: the index return of **month t**, read on the monthly frame.

    ``index_return(duration(t), index_year_month(t))`` — the same number the annual grid summed
    inside a single row, now addressable as a row of the frame.  It is what the monthly grid
    buys on this product: the *Indexjahr*'s twelve months **are** the mechanic, and until now
    they were invisible outside one cells.

    Off the policy year the month belongs to the *Indexjahr* whose index date is the last at
    or before it, ``(t - index_year_offset_m()) // 12``; a month before the first index date
    of the contract belongs to none and reads 0.0.
    """
    offset = index_year_offset_m()
    if offset == 0:
        return index_return(duration(t), index_year_month(t))
    k = (duration_mth(t) - offset) // 12                             # noqa: F821
    if k < 0:
        return 0.0
    return index_return(k, index_year_month(t))


def index_return_capped_mth(t):
    """``min(r(t), C(k))``: month t's return **capped above and not floored below**.

    The monthly view of :func:`index_return_capped`, so that the asymmetry the product turns
    on can be read off the frame month by month rather than inferred from a year's sum.
    Twelve of these sum to :func:`index_sum`, which is the contract's formula and is what
    the test module asserts.  Off the policy year it reads the *Indexjahr* of the month as
    :func:`index_return_mth` does, 0.0 before the first index date.
    """
    offset = index_year_offset_m()
    if offset == 0:
        return index_return_capped(duration(t), index_year_month(t))
    k = (duration_mth(t) - offset) // 12                             # noqa: F821
    if k < 0:
        return 0.0
    return index_return_capped(k, index_year_month(t))


def index_cap(k):
    """``C(k)``: the monthly Cap of *Indexjahr* k.

    3.00 % on the equity path **[std]**, the midpoint of an argued 1.5-5.0 % band that no
    carrier document could confirm; 6.00 % on the low-volatility house path, which is
    cheaper to buy options on.  The Cap is fixed before the *Indexjahr* begins and is then
    binding for its whole length.

    **It is not a marketing parameter but the solution of a pricing equation**: given the
    option budget, the index's implied volatility and dividend yield and the risk-free
    rate, there is exactly one Cap at which the twelve-month capped-sum payoff costs the
    budget.  That is why caps move from year to year with no change in the contract, and it
    is why the Cap and :func:`surplus_rate` may not be chosen independently — see
    :func:`index_budget_ratio`.
    """
    return index_cap_of(index_id_year(k), k)


def index_cap_of(key, k):
    """``C(k)`` of the index ``key``, row ``(key, k)`` of *index_param_table.csv*."""
    table = data.index_param_table_dict_of(                         # noqa: F821
        table_generation(data.index_param_table_generations()))     # noqa: F821
    return float(table["cap"][(key, k)])


def index_quote(k):
    """``q(k)``: the *Partizipationsquote* of *Indexjahr* k, used by the ``quote`` design.

    60 % on the equity path and 100 % on the house path **[std]**.  A participation rate
    near or above 100 % on a volatility-targeted index is not generosity: it is what the
    same budget buys when the underlying is engineered to be cheap, and it moves the
    give-up from somewhere the purchaser can see to somewhere they cannot.
    """
    return index_quote_of(index_id_year(k), k)


def index_quote_of(key, k):
    """``q(k)`` of the index ``key``, row ``(key, k)`` of *index_param_table.csv*."""
    table = data.index_param_table_dict_of(                         # noqa: F821
        table_generation(data.index_param_table_generations()))     # noqa: F821
    return float(table["quote"][(key, k)])


def index_return_capped(k, m):
    """``min(r(k, m), C(k))``: the month's return **capped above and not floored below**.

    The asymmetry is the product, and it must never be softened.  A month in which the
    index rises 8 % contributes ``C``; a month in which it falls 8 % contributes the whole
    -8 %.  An implementation that floors the month at zero credits something in every year
    with an up-month in it, and gets the research file's Example B — where the sum is
    -2.60 % and the correct credit is nothing — spectacularly wrong.
    """
    return index_return_capped_of(index_id_year(k), k, m)


def index_return_capped_of(key, k, m):
    """``min(r(k, m), C(k))`` of the index ``key``."""
    return min(index_return_of(key, k, m), index_cap_of(key, k))


def index_sum(k):
    """``S(k)``: the **sum** of the twelve capped monthly returns of *Indexjahr* k.

    Summed, not compounded.  Summation is close to compounding for small numbers and is
    not the same thing, and the contractual formula is a sum: on the research file's
    Example A the twelve capped returns sum to exactly **+8.90 %** while compounding the
    same twelve gives 8.9599 %, an error small enough to look like rounding and large
    enough to be wrong at every duration.

    In the *Indexjahr* begun at the valuation date the months before it are the point's
    :func:`index_ytd_return_init`, the sum of their capped returns, and the table gives the
    months from the valuation month on, :func:`index_months_open`.
    """
    return index_sum_of(index_id_year(k), k)


def index_sum_of(key, k):
    """``S(k)`` of the index ``key``: the sum of its capped monthly returns, in the
    *Indexjahr* begun the return so far and those of the open months; off the policy year
    those of :func:`index_months_open`, the last *Indexjahr* ending at *Rentenbeginn*."""
    if index_year_offset_m() != 0:
        out = sum(index_return_capped_of(key, k, m) for m in index_months_open(k))
        if index_year_begun(k):
            return index_ytd_return_init() + out
        return out
    if index_year_begun(k):
        return index_ytd_return_init() + sum(index_return_capped_of(key, k, m)
                                             for m in index_months_open(k))
    return sum(index_return_capped_of(key, k, m) for m in range(1, 13))


def index_sum_pos_of(key, k):
    """``S+(k)`` of the index ``key``, the sum that the *Partizipationsquote* on the positive
    monthly returns (``quote_mth_pos``) credits: each month m of :func:`index_months_open`
    contributes ``q(k) r`` where its return ``r`` is above 0.0, and ``r`` itself otherwise,
    so a negative month counts in full.

    In the *Indexjahr* begun at the valuation date :func:`index_ytd_return_init` is added;
    it is the return so far in the measure of this form and is taken as it stands.
    """
    quote = index_quote_of(key, k)
    total = 0.0
    if index_year_begun(k):
        total = index_ytd_return_init()
    for m in index_months_open(k):
        r = index_return_of(key, k, m)
        if r > 0.0:
            total = total + quote * r
        else:
            total = total + r
    return total


def index_return_year(k):
    """``Y(k)``: the compounded **raw** index return of the year, ``prod(1 + r) - 1``.

    The uncapped, unfloored movement of the index itself.  It drives the
    *Partizipationsquote* design and is otherwise a diagnostic — and the diagnostic that
    matters most, because on the research file's Example B ``Y(9) = +6.4402 %`` while the
    Cap design credits **zero**.  The index rose and the credit was nothing; that is the
    feature the product is most criticised for and the one most often misdescribed.

    In the *Indexjahr* begun at the valuation date the months before it are the point's
    :func:`index_ytd_return_init`, their compounded raw return, and the table gives the
    months from the valuation month on, :func:`index_months_open`.
    """
    return index_return_year_of(index_id_year(k), k)


def index_return_year_of(key, k):
    """``Y(k)`` of the index ``key``: its compounded raw return of the year, in the
    *Indexjahr* begun compounded onto the return so far; off the policy year over the months
    of :func:`index_months_open`."""
    if index_year_offset_m() != 0:
        out = 1.0
        if index_year_begun(k):
            out = 1.0 + index_ytd_return_init()
        for m in index_months_open(k):
            out = out * (1.0 + index_return_of(key, k, m))
        return out - 1.0
    if index_year_begun(k):
        out = 1.0 + index_ytd_return_init()
        for m in index_months_open(k):
            out = out * (1.0 + index_return_of(key, k, m))
        return out - 1.0
    out = 1.0
    for m in range(1, 13):
        out = out * (1.0 + index_return_of(key, k, m))
    return out - 1.0


def index_credit_rate(k):
    """``rho(k)``: the *Indexrendite* of *Indexjahr* k — the rate the credit is struck at.

    ``max(S(k), 0)`` in the Cap design, ``max(q(k) Y(k), 0)`` in the *Partizipationsquote*
    design.  **The floor is on the year, not on the month**, and in the Cap design it is on
    the *sum of capped returns* and not on the compounded raw return: applying it to ``Y``
    instead is a numbered pitfall that credits 6.44 % where the contract credits nothing.

    Never negative: the worst imaginable *Indexjahr* credits zero and leaves the capital
    untouched.  That floor is what makes this a life-insurance product rather than a bet,
    and it is the only reason the arm has a positive expectation at all — with a 3 % cap on
    a 17 %-volatility index the expected value of a *capped month* is negative.

    Where the account follows two indices (:func:`index_parts`) it is the rate of the
    parts weighted by their shares, ``sum(share x index_credit_rate_of(key, k))``.
    """
    parts = index_parts(k)
    if len(parts) == 1:
        return index_credit_rate_of(parts[0][0], k)
    return sum(share * index_credit_rate_of(key, k) for key, share in parts)


def fx_adjusted(rate):
    """The *Indexrendite* ``rate`` of a policy year, converted into euro where the index is
    quoted in a foreign currency: ``(1 + rate) x fx_factor_ann - 1``, floored at 0 as the
    credit is.

    ``fx_factor_ann`` is the ratio of the euro exchange rates at the end and at the start of
    the *Indexjahr*, a Setzung of 0.98 (the foreign currency loses 2 % a year against the
    euro), the same for every year and every index. Where :func:`fx_factor_on` is not 1 the
    rate is returned unchanged, and the parameter is not read; no error is raised there.
    """
    if fx_factor_on() != 1:
        return rate
    return max((1.0 + rate) * param("fx_factor_ann") - 1.0, 0.0)    # noqa: F821


def index_credit_rate_of(key, k):
    """``rho(k)`` of the index ``key``: ``max(S(k), 0)`` in the Cap design,
    ``max(q(k) Y(k), 0)`` in the *Partizipationsquote* design, ``max(q(k) S(k), 0)`` in
    the ``cap_quote`` design, ``max(S+(k), 0)`` in the ``quote_mth_pos`` design and
    ``max(f q(k) Y(k), r_min)`` in the ``quote_min_return`` design, each of that index; the
    floor is on the year of each index, and the currency factor :func:`fx_adjusted` is
    applied last."""
    if payoff_form() == "quote":
        return fx_adjusted(max(index_quote_of(key, k) * index_return_year_of(key, k), 0.0))
    if payoff_form() == "cap_quote":
        return fx_adjusted(max(index_quote_of(key, k) * index_sum_of(key, k), 0.0))
    if payoff_form() == "quote_mth_pos":
        return fx_adjusted(max(index_sum_pos_of(key, k), 0.0))
    if payoff_form() == "quote_min_return":
        return fx_adjusted(max(param("quote_min_return_factor") * index_quote_of(key, k)
                               * index_return_year_of(key, k),
                               param("quote_min_return_rate")))           # noqa: F821
    return fx_adjusted(max(index_sum_of(key, k), 0.0))


def index_part_base_pp(k, i):
    """The part i of the base of *Indexjahr* k that follows the index of the pair i of
    :func:`index_parts`: its share times :func:`index_base_pp`."""
    return index_parts(k)[i][1] * index_base_pp(k)


def index_credit_part_pp(k, i):
    """The *Indexgutschrift* per policy of the part i of *Indexjahr* k: the rate of its index
    times the election times its part of the base, ``index_credit_rate_of(key, k) x
    elect_index(k) x index_part_base_pp(k, i)``; 0.0 outside the years
    :func:`index_credit_pp` credits."""
    if k < index_year_first() or k >= acc_len_y():
        return 0.0
    return (index_credit_rate_of(index_parts(k)[i][0], k) * elect_index(k)
            * index_part_base_pp(k, i))


def index_credit_pp(k):
    """``X(k)``: the *Indexgutschrift* per policy, ``rho(k) w(k) G(k)``.

    Credited at the end of the *Indexjahr* and **locked in**: once made it is permanently
    part of the guaranteed capital, earns the guaranteed rate thereafter like any other
    part of the *Deckungskapital*, and enters the base of every later *Indexjahr*.  That is
    the *Höchststandsicherung*, and it is what makes a year-by-year floor add up to a
    path-independent guarantee.

    Zero in the first period of a new-business point even when ``index_credit_rate(0)`` is
    positive, because ``G(0) = 0``.

    k is the *Indexjahr*, the policy year its index date lies in; 0.0 outside
    :func:`index_years`.  Off the policy year it is credited in the month the *Indexjahr*
    ends, :func:`index_credit_mth`, inside the following policy year (:func:`index_years_in`).
    """
    if k < index_year_first() or k >= acc_len_y():
        return 0.0
    parts = index_parts(k)
    if len(parts) == 1:
        return index_credit_rate(k) * elect_index(k) * index_base_pp(k)
    return sum(index_credit_part_pp(k, i) for i in range(len(parts)))


def index_credit(k):
    """The *Indexgutschrift* at fund level: ``X(k) x pols_surv_year_end(k)``.

    On the **survivors** of both decrements.  A life that died or surrendered during the
    *Indexjahr* forfeits it **[std]**: the payoff exists only at the year end, and whether
    a carrier pro-rates it, refunds the unspent option budget or simply keeps it was not
    established.  Crediting the year to the lives that left is a numbered pitfall and is
    caught by :func:`check_av_roll_fwd`.
    """
    return index_credit_pp(k) * pols_surv_year_end(k)


def index_budget_ratio():
    """Total index credits over total option budget, per policy, over the projection.

    The diagnostic that answers the one question the shipped parameters cannot: **are the
    Cap and the declared surplus rate mutually consistent?**  They are not free parameters
    — the Cap is the level at which the option strip costs the budget — so on a long
    enough path the credits should average the budget and this ratio should sit near 1.

    A value far from 1 means the pair is off, and it says which way: **above 1** the model
    is handing the policyholder more than the budget could buy, **below 1** it is charging
    for options it does not deliver.  On a single deterministic path the ratio is also
    sampling noise, so read it as an order-of-magnitude check and not as a calibration.
    Returns 0.0 where nothing was elected to the index arm, there being no budget to
    compare against.
    """
    budget = sum(opt_budget_pp(t) for t in index_years())
    if budget <= 0.0:
        return 0.0
    credits = sum(index_credit_pp(t) for t in index_years())
    return credits / budget


# --- the account -------------------------------------------------------------

def accounts():
    """The account the movements of the core's ``account_move_columns()`` may move: ``av``,
    the *Deckungskapital* :func:`av_pp`, whose § 169 Abs. 3 shadow :func:`av_min_pp` takes
    the same movements.

    Override reason: the movements of a rule move the *Deckungskapital* and its shadow,
    docs/core.md ("The account movements and the further exits", "Who books the movements")
    """
    return ("av",)


def account_move_columns():
    """The movements of the contract's accounts: the core's pots and subsidies, behind them
    the agreed *Zuzahlung* where its event acts and its amount is above 0.0, and behind it the
    agreed partial withdrawal where its event acts and its amount is above 0.0; the core's list
    otherwise.

    The *Zuzahlung* is one Einmalbetrag into the *Deckungskapital*, booked at the start of the
    policy year its month falls in (:func:`topup_year`). It is split in two entries: the
    part that raises the guaranteed capital, :func:`topup_guar_pp`, which moves it by its
    whole amount, and the rest, :func:`topup_rest_pp`, which does not; both are paid into the
    column ``premiums``. The acquisition charge :func:`topup_cost_pp` is taken from the account
    as a booking inside the contract, column ``""``.

    The partial withdrawal is one entry, :func:`wd_pp`, a negative amount out of the
    *Deckungskapital* at the end of the policy year its month falls in (:func:`wd_year`), paid
    into the column ``claims_partial`` and moving the guaranteed capital by its whole amount. No
    charge is taken on it.

    The agreed transfer in from another provider is one Einmalbetrag into the *Deckungskapital*,
    booked at the start of the policy year its month falls in (:func:`transfer_in_year`). It is
    split in two entries: the part that raises the guaranteed capital, :func:`transfer_in_guar_pp`,
    which moves it by its whole amount, and the rest, :func:`transfer_in_rest_pp`, which does
    not; both are paid into the column ``transfer_in``. No charge is taken on it.

    Override reason: an agreed Zuzahlung is a movement of the Deckungskapital, booked at the
    start of its policy year and split against the guarantee, an agreed partial withdrawal
    is a movement of the Deckungskapital, booked at the end of its policy year, and an agreed
    transfer in is a movement of the Deckungskapital, booked at the start of its policy year and
    split against the guarantee (products/indexpolice/technical-notes.md, "The agreed Zuzahlung",
    "The agreed Teilentnahme" and "The agreed Übertragung")
    """
    out = pot_move_columns() + subsidy_move_columns()                # noqa: F821
    if event_acts(topup_m()) and topup_amount() > 0.0:               # noqa: F821
        out = out + (("topup_guar", topup_guar_pp, "av", "start", "premiums", True),  # noqa: F821
                     ("topup_rest", topup_rest_pp, "av", "start", "premiums", False),  # noqa: F821
                     ("topup_cost", topup_cost_pp, "av", "start", "", False))  # noqa: F821
    if event_acts(wd_m()) and wd_amount() > 0.0:                     # noqa: F821
        out = out + (("withdrawal", wd_pp, "av", "end", "claims_partial", True),)  # noqa: F821
    if event_acts(transfer_in_m()) and transfer_in_amount() > 0.0:   # noqa: F821
        out = out + (("transfer_in_guar", transfer_in_guar_pp, "av", "start", "transfer_in", True),  # noqa: F821
                     ("transfer_in_rest", transfer_in_rest_pp, "av", "start", "transfer_in", False))  # noqa: F821
    return out


def topup_year():
    """The policy year ``k`` whose account takes the agreed *Zuzahlung*; -1 for none.

    The event month :func:`topup_m` (counted from 1, 0 for never) is the month
    ``event_t(topup_m())`` of the frame. Its payment enters the account at the start of the
    account year that begins in that month, and otherwise at the start of the next one, so the
    year is ``(event_t(topup_m()) - account_move_origin_mth() + 11) // 12``. -1 where the event
    does not act (:func:`event_acts`): 0 for never, and an event that is past, which the point
    states already.
    """
    if not event_acts(topup_m()):                                    # noqa: F821
        return -1
    return (event_t(topup_m()) - account_move_origin_mth() + 11) // 12  # noqa: F821


def topup_pp(k):
    """The agreed *Zuzahlung* per policy in period k: :func:`topup_amount` in its year
    :func:`topup_year`, else 0.0.

    The amount is paid once, so no other year carries a part of it. A payment in or after
    *Rentenbeginn* (``k >= acc_len_y()``) has no effect: the accumulation has ended, so it is
    0.0 there too. No minimum or maximum amount is tested, and :func:`topup_effect` is not read.
    """
    if topup_year() < 0 or k != topup_year():                        # noqa: F821
        return 0.0
    if k >= acc_len_y():                                             # noqa: F821
        return 0.0
    return topup_amount()                                            # noqa: F821


def topup_guar_pp(k):
    """The part of the agreed *Zuzahlung* that raises the guaranteed capital, per policy in
    period k: ``guar_level()`` times :func:`topup_pp`.

    The entry ``topup_guar`` of :func:`account_move_columns` moves the guarantee by its whole
    amount, so the guaranteed part of the payment is split off into it.
    """
    return guar_level() * topup_pp(k)                                # noqa: F821


def topup_rest_pp(k):
    """The part of the agreed *Zuzahlung* that does not raise the guaranteed capital, per
    policy in period k: :func:`topup_pp` less :func:`topup_guar_pp`. It is the entry
    ``topup_rest`` of :func:`account_move_columns`, which moves the account only."""
    return topup_pp(k) - topup_guar_pp(k)                            # noqa: F821


def topup_cost_pp(k):
    """The acquisition charge on the agreed *Zuzahlung* in period k, per policy, negative: the
    tariff's ``charge_acq_sp_once`` (2.5 %) times :func:`topup_pp`, deducted from the account.

    A charge, not an expense: it is taken from the *Deckungskapital* and paid to no column.
    A *Nettotarif* (:func:`is_net_tariff`) takes none, so 0.0 there.
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    return 0.0 - param("charge_acq_sp_once") * topup_pp(k)           # noqa: F821


def wd_year():
    """The policy year ``k`` whose account gives up the agreed partial withdrawal; -1 for none.

    The event month :func:`wd_m` (counted from 1, 0 for never) is the month ``event_t(wd_m())``
    of the frame. Its payment leaves the account at the end of the account year that holds that
    month, after the interest of the year, so the year is
    ``(event_t(wd_m()) - account_move_origin_mth()) // 12``. -1 where the event does not act
    (:func:`event_acts`): 0 for never, and an event that is past, which the point states already.
    """
    if not event_acts(wd_m()):                                       # noqa: F821
        return -1
    return (event_t(wd_m()) - account_move_origin_mth()) // 12       # noqa: F821


def wd_pp(k):
    """The agreed partial withdrawal per policy in period k, negative: the amount
    :func:`wd_amount` in its year :func:`wd_year`, limited to the account, else 0.0.

    The amount is taken out of the *Deckungskapital* at the year's end, after the guaranteed
    interest and before the movements of the year's end, so it is limited to the balance the
    year holds there: ``av_pp_at(k, "AFT_CHARGE") + guar_int_pp(k)``, not to ``AFT_GUAR``,
    which contains the withdrawal itself; off the policy year ``av_pp_at(k, "AFT_CHARGE") +
    guar_int_part_pp(k, "from")``. Where that balance is below 0 nothing is taken. No
    acquisition charge, fee or other deduction falls on it. A withdrawal in or after
    *Rentenbeginn* (``k >= acc_len_y()``) has no effect: 0.0 there too.

    The entry ``withdrawal`` of :func:`account_move_columns` pays it into ``claims_partial`` and
    moves the guaranteed capital by its whole amount.
    """
    if wd_year() < 0 or k != wd_year():                              # noqa: F821
        return 0.0
    if k >= acc_len_y():                                             # noqa: F821
        return 0.0
    if index_year_offset_m() != 0:
        balance = av_pp_at(k, "AFT_CHARGE") + guar_int_part_pp(k, "from")
    else:
        balance = av_pp_at(k, "AFT_CHARGE") + guar_int_pp(k)         # noqa: F821
    return 0.0 - min(wd_amount(), max(0.0, balance))                 # noqa: F821


def transfer_in_year():
    """The policy year ``k`` whose account takes the agreed transfer in from another provider;
    -1 for none.

    The event month :func:`transfer_in_m` (counted from 1, 0 for never) is the month
    ``event_t(transfer_in_m())`` of the frame. Its amount enters the account at the start of the
    account year that begins in that month, and otherwise at the start of the next one, so the
    year is ``(event_t(transfer_in_m()) - account_move_origin_mth() + 11) // 12``. -1 where the
    event does not act (:func:`event_acts`): 0 for never, and an event that is past, which the
    point states already.
    """
    if not event_acts(transfer_in_m()):                              # noqa: F821
        return -1
    return (event_t(transfer_in_m()) - account_move_origin_mth() + 11) // 12  # noqa: F821


def transfer_in_pp(k):
    """The agreed transfer in per policy in period k: :func:`transfer_in_amount` in its year
    :func:`transfer_in_year`, else 0.0.

    The amount is paid once, so no other year carries a part of it. A transfer in or after
    *Rentenbeginn* (``k >= acc_len_y()``) has no effect: the accumulation has ended, so it is
    0.0 there too. No minimum or maximum amount is tested.
    """
    if transfer_in_year() < 0 or k != transfer_in_year():            # noqa: F821
        return 0.0
    if k >= acc_len_y():                                             # noqa: F821
        return 0.0
    return transfer_in_amount()                                      # noqa: F821


def transfer_in_guar_pp(k):
    """The part of the agreed transfer in that raises the guaranteed capital, per policy in
    period k: ``guar_level()`` times :func:`transfer_in_pp`.

    The entry ``transfer_in_guar`` of :func:`account_move_columns` moves the guarantee by its
    whole amount, so the guaranteed part of the transfer is split off into it.
    """
    return guar_level() * transfer_in_pp(k)                          # noqa: F821


def transfer_in_rest_pp(k):
    """The part of the agreed transfer in that does not raise the guaranteed capital, per policy
    in period k: :func:`transfer_in_pp` less :func:`transfer_in_guar_pp`. It is the entry
    ``transfer_in_rest`` of :func:`account_move_columns`, which moves the account only."""
    return transfer_in_pp(k) - transfer_in_guar_pp(k)                # noqa: F821


def transfer_out_rate(t):
    """The monthly rate of the agreed transfer out: 1.0 in the month :func:`transfer_out_m` falls
    in, where :func:`transfer_allowed` is 1 and the month lies before *Rentenbeginn*
    (``t < payout_t()``), else 0.0.

    Every contract of the model point leaves in that one month, the whole cohort beside its
    deaths and surrenders (the core's :func:`pols_exit_other`), so the rate is 1.0 there and 0.0
    in every other month, never for 0 (never) and never for a past event. From *Rentenbeginn* on
    no transfer is made.
    """
    if (transfer_allowed() == 1                                      # noqa: F821
            and event_falls(transfer_out_m(), t)                     # noqa: F821
            and t < payout_t()):                                     # noqa: F821
        return 1.0
    return 0.0


def transfer_out_pp(t):
    """The payment per transferred contract in month t, outgo positive in the column
    ``transfer_out``: the *Deckungskapital* of the policy year of t at ``AFT_GUAR``,
    ``av_pp_at(k, "AFT_GUAR")`` with ``k = duration(t)``, the balance before the year's
    *Indexjahr* credits, which the year's exits carry out of the fund as well
    (:func:`av_released`).

    No *Stornoabzug* falls on it and no expense per claim is taken on it; the guaranteed
    capital that is owed only at *Rentenbeginn* lapses with the contract. 0.0 where
    :func:`transfer_out_rate` is 0.0.
    """
    if transfer_out_rate(t) == 0.0:                                  # noqa: F821
        return 0.0
    return av_pp_at(duration(t), "AFT_GUAR")                         # noqa: F821


def exit_other_columns():
    """The further exits of the contract: the agreed transfer out to another provider, where
    :func:`transfer_allowed` is 1 and ``event_acts(transfer_out_m())``, the entry
    ``("transfer_out", transfer_out_rate, transfer_out_pp, "transfer_out")``; ``()`` on every
    other point, the neutral values included.

    The survivors of the transfer's month leave at its end, after its deaths and surrenders, and
    take the balance at ``AFT_GUAR`` of the year with them (:func:`av_released`,
    :func:`pols_exit_other_year`); the payment stands in the result column ``transfer_out``.

    Override reason: an agreed transfer out is a further exit of the whole contract to another
    provider, paid the balance of its year before the *Indexjahr* credits,
    products/indexpolice/technical-notes.md, "The agreed Übertragung out (`transfer_out_m`)"
    """
    if transfer_allowed() == 1 and event_acts(transfer_out_m()):    # noqa: F821
        return (("transfer_out", transfer_out_rate, transfer_out_pp, "transfer_out"),)  # noqa: F821
    return ()


def pols_year_open(k):
    """The opening in-force of policy year k, which the premium, the charges, the guaranteed
    interest and the account at fund level are struck on: ``pols_if`` at the core's
    ``period_open_mth(k)``, the year's first month ``12k``, and in the year begun at the
    valuation date, on a point in force inside a policy year, the valuation month, where the
    account opens with the balance the point states and the frame with its count."""
    return pols_if(period_open_mth(k))                               # noqa: F821


def account_move_pols(k, timing):
    """The count the movements of period k are paid on: :func:`pols_year_open`, at either
    timing.

    The opening in-force of the policy year, on which the premium, the charges, the
    guaranteed interest and the account at fund level are struck: a policy leaving inside
    the year carries the balance the movements are in.

    Override reason: the annual account is weighted at the count of the anniversary,
    ``pols_if(12k)``, that of the valuation month in a year begun,
    products/indexpolice/technical-notes.md:436
    """
    return pols_year_open(k)


def arrears_pp_init():
    """The premium arrears per policy at the valuation date, the model point's column
    ``arrears_pp_init``; 0.0 on every neutral point.

    Read by :func:`av_open_pp` alone: the arrears reduce the opening account once, at the
    valuation date, in any premium state (§ 165 Abs. 3 VVG and the conditions).
    """
    return float(model_point()["arrears_pp_init"])                   # noqa: F821


def av_open_pp():
    """The opening account per policy at the valuation date, ``A(k_start())``: the balance
    :func:`av_pp_init` states, less the premium arrears :func:`arrears_pp_init` and plus the
    manual correction :func:`manual_adj_pp_init` of the Bestandsführung, not below 0.

    The manual correction is a booked Berichtigung of the contract value (an old-stock
    correction of the Bestandsführung), positive or negative. It is credited to the account
    at the valuation date, per policy, as the Deckungskapital of the Kapitallebensversicherung
    is; on every point where it is 0.0 the account is unchanged, and no error is raised.

    The account every benefit is paid from takes the arrears and the correction once, here,
    and follows them: the reserve, the death benefit and the maturity benefit read
    :func:`av_pp`, which opens at this value. Where :func:`arrears_pp_init` and
    :func:`manual_adj_pp_init` are 0.0 it is :func:`av_pp_init` itself.
    The guaranteed capital (:func:`prem_cum_pp_init`, :func:`guar_floor_pp`,
    :func:`guar_cap_pp`) and the minimum death benefit of :func:`beitragssumme` are not
    reduced or raised by it.
    """
    return max(0.0, av_pp_init() - arrears_pp_init() + manual_adj_pp_init())  # noqa: F821


def av_pp(k):
    """``A(k)``: the *Deckungskapital* per policy at time k, the **start** of period k.

    ``av_open_pp()`` at ``k_start()``, then ``av_pp_at(k - 1, "AFT_CREDIT")``.  Defined at
    ``k = acc_len_y()``, *Rentenbeginn*, where it is the balance the maturity benefit is
    struck on.

    On a point in force inside a policy year the account opens in the valuation month, not
    at the anniversary before it: ``av_pp_init()`` is the balance at the valuation date, the
    year's premium paid at the anniversary in it (:func:`prem_due` makes none payable before
    ``t_start()``), and the year's charge, guaranteed interest and credits are struck on it
    at the year's end as on a balance after the premium, the account knowing no balance
    inside the year; its fund level is weighted at the count of the valuation month,
    :func:`pols_year_open`.

    **Not monotone, and it must not be asserted to be.**  What ratchets is the ledger of
    credits, not the balance: with the reserve charge at or above the guaranteed rate the
    account falls in a year that credits nothing, which is exactly model point 13's 0.25 %
    cohort once its premiums stop.  Testing the lock-in as "the account never falls" is a
    numbered pitfall.
    """
    if k < k_start() or k > acc_len_y():
        return 0.0
    if k == k_start():
        return av_open_pp()
    return av_pp_at(k - 1, "AFT_CREDIT")


def av_pp_at(k, timing):
    """The *Deckungskapital* per policy at a point inside period k.

    ``"BEF_PREM"``
        ``A(k)``, the opening balance — and the base ``G(k)`` the *Indexjahr*
        is struck on.

    ``"AFT_PREM"``
        after the premium net of its charges has been credited.

    ``"AFT_CHARGE"``
        after the reserve charge ``gamma`` on the post-premium balance.

    ``"AFT_GUAR"``
        after the guaranteed interest ``i_g``.  **This is the balance every
        exit is measured on**: a death or a surrender takes the account
        before the year's index and safe-arm credits, because a mid-year
        exit forfeits the running *Indexjahr* **[std]**.

    ``"AFT_CREDIT"``
        after the *Indexgutschrift* and the safe-arm credit, i.e. ``A(k + 1)``.
        The maturity benefit is struck here and the two other exits are not,
        which is the product's own asymmetry and not a rounding of it.

    Where the core's ``account_move_columns()`` names an entry, the movements of the
    account ``av`` in period k enter: those of ``start``, ``account_move_pp(k, "av",
    "start")``, at ``"AFT_PREM"``, so that the reserve charge is taken on them and the
    guaranteed interest credited; those of ``end``, ``account_move_pp(k, "av", "end")``, at
    ``"AFT_GUAR"``, after the interest, in the balance every exit and the maturity read.
    The base of the *Indexjahr*, the opening balance, takes them from the following year.
    With no entry no term is added.

    ``"AT_INDEX"``
        the balance at the index date of policy year k, :func:`index_date_mth`, on which
        the base of *Indexjahr* k is struck.  Where the *Indexjahr* runs with the policy
        year it is ``A(k)``, the premium of the index date taking part from the next one.

    Off the policy year (:func:`index_year_offset_m` above 0) the year splits at its index
    date: ``"AT_INDEX"`` is ``"AFT_PREM"`` less the charge and plus the guaranteed interest
    of the months before the index date (:func:`av_charge_part_pp`,
    :func:`guar_int_part_pp`, part ``"before"``) and plus the credits of the *Indexjahr*
    ending in the month before it, :func:`index_credit_before_pp`; ``"AFT_CHARGE"`` and
    ``"AFT_GUAR"`` take the charge and the interest of the months from the index date on
    (part ``"from"``), ``"AFT_GUAR"`` the movements of ``end`` after them; ``"AFT_CREDIT"``
    adds :func:`index_credit_end_pp`, the credit at the year's end, which is that of the
    last *Indexjahr* at *Rentenbeginn* alone.
    """
    if timing == "BEF_PREM":
        return av_pp(k)
    if index_year_offset_m() != 0:
        return av_pp_at_split(k, timing)
    if timing == "AT_INDEX":
        return av_pp(k)
    if timing == "AFT_PREM":
        if account_move_columns():                                   # noqa: F821
            return (av_pp(k) + prem_to_av_pp(k)
                    + account_move_pp(k, "av", "start"))             # noqa: F821
        return av_pp(k) + prem_to_av_pp(k)
    if timing == "AFT_CHARGE":
        return av_pp_at(k, "AFT_PREM") - av_charge_pp(k)
    if timing == "AFT_GUAR":
        if account_move_columns():                                   # noqa: F821
            return (av_pp_at(k, "AFT_CHARGE") + guar_int_pp(k)
                    + account_move_pp(k, "av", "end"))               # noqa: F821
        return av_pp_at(k, "AFT_CHARGE") + guar_int_pp(k)
    if timing == "AFT_CREDIT":
        return (av_pp_at(k, "AFT_GUAR")
                + index_credit_pp(k) + surplus_credit_pp(k))
    raise ValueError("invalid timing")


def av_pp_at_split(k, timing):
    """:func:`av_pp_at` of policy year k off the policy year, where the year splits at its
    index date; the timings ``"AFT_PREM"``, ``"AT_INDEX"``, ``"AFT_CHARGE"``,
    ``"AFT_GUAR"`` and ``"AFT_CREDIT"`` as there."""
    if timing == "AFT_PREM":
        if account_move_columns():                                   # noqa: F821
            return (av_pp(k) + prem_to_av_pp(k)
                    + account_move_pp(k, "av", "start"))             # noqa: F821
        return av_pp(k) + prem_to_av_pp(k)
    if timing == "AT_INDEX":
        return (av_pp_at(k, "AFT_PREM") - av_charge_part_pp(k, "before")
                + guar_int_part_pp(k, "before") + index_credit_before_pp(k))
    if timing == "AFT_CHARGE":
        return av_pp_at(k, "AT_INDEX") - av_charge_part_pp(k, "from")
    if timing == "AFT_GUAR":
        if account_move_columns():                                   # noqa: F821
            return (av_pp_at(k, "AFT_CHARGE") + guar_int_part_pp(k, "from")
                    + account_move_pp(k, "av", "end"))               # noqa: F821
        return av_pp_at(k, "AFT_CHARGE") + guar_int_part_pp(k, "from")
    if timing == "AFT_CREDIT":
        return av_pp_at(k, "AFT_GUAR") + index_credit_end_pp(k)
    raise ValueError("invalid timing")


def index_credit_before_pp(k):
    """The credits per policy that fall inside policy year k before its index date: the
    *Indexgutschrift* and the safe-arm credit of *Indexjahr* ``k - 1``, whose last month is
    the month before the index date, where the projection credits it (:func:`index_years_in`);
    0.0 where the *Indexjahr* runs with the policy year or no *Indexjahr* ends there.

    Read by ``av_pp_at(k, "AT_INDEX")``, the shadow account, the ledger
    :func:`credit_cum_pp` and :func:`av_released`.
    """
    if index_year_offset_m() == 0 or k - 1 < index_year_first():
        return 0.0
    return index_credit_pp(k - 1) + surplus_credit_pp(k - 1)


def index_credit_end_pp(k):
    """The credits per policy that fall at the end of policy year k: the *Indexgutschrift*
    and the safe-arm credit of *Indexjahr* k where the *Indexjahr* runs with the policy year,
    ``X(k) + U(k)``; off it those of the last *Indexjahr*, ``n - 1``, cut short at
    *Rentenbeginn*, in the last year of the accumulation, else 0.0."""
    if index_year_offset_m() == 0:
        return index_credit_pp(k) + surplus_credit_pp(k)
    if k != acc_len_y() - 1:
        return 0.0
    return index_credit_pp(k) + surplus_credit_pp(k)


def index_credit_year(k):
    """The credits that fall inside policy year k at fund level: the *Indexgutschrift* and
    the safe-arm credit of each *Indexjahr* of :func:`index_years_in`, each on the survivors
    of the month it falls in, :func:`pols_surv_year_end`."""
    return sum(surplus_credit(j) + index_credit(j) for j in index_years_in(k))


def av_charge_part_pp(k, part):
    """The reserve charge of policy year k in one of its two parts, off the policy year:
    ``"before"`` the index date, ``gamma`` times :func:`index_split_share` on
    ``av_pp_at(k, "AFT_PREM")``, and ``"from"`` it on, ``gamma`` times the rest of the year
    on ``av_pp_at(k, "AT_INDEX")``.  The year's charge pro rata on the balance each part
    opens with."""
    share = index_split_share(k)
    if part == "before":
        return charge_admin_av_rate(k) * share * av_pp_at(k, "AFT_PREM")
    if part == "from":
        return charge_admin_av_rate(k) * (1.0 - share) * av_pp_at(k, "AT_INDEX")
    raise ValueError("invalid part")


def guar_int_part_pp(k, part):
    """The guaranteed interest of policy year k in one of its two parts, off the policy
    year: ``"before"`` the index date, ``i_g`` times :func:`index_split_share` on the
    balance after the part's charge, and ``"from"`` it on, ``i_g`` times the rest of the
    year on ``av_pp_at(k, "AFT_CHARGE")``."""
    share = index_split_share(k)
    if part == "before":
        return (int_rate("res") * share                              # noqa: F821
                * (av_pp_at(k, "AFT_PREM") - av_charge_part_pp(k, "before")))
    if part == "from":
        return int_rate("res") * (1.0 - share) * av_pp_at(k, "AFT_CHARGE")  # noqa: F821
    raise ValueError("invalid part")


def charge_admin_av_rate(k):
    """``gamma(k)``: the reserve-charge rate of period k, per year, on the post-premium balance.

    ``charge_admin_av_ann``, 0.25 %, in a period in which the contract pays its premium; in a
    period in which it is premium-free (*beitragsfrei*, ``is_prem_paid_up(12 k)``, the state
    of the first month of the policy year, as the premium of the year is paid in advance)
    ``charge_admin_pup_av_ann``, 0.35 % **[std]**: a paid-up contract still bears
    *Verwaltungskosten* out of the account.  The same rate in the account
    :func:`av_charge_pp` and in the shadow account of the § 169 Abs. 3 floor
    :func:`av_min_pp_at`.  On the neutral state (``paying``, no election) it is the rate of
    the paying contract, as before.  It asks the paid-up state, not whether the premium of a
    month flows: a deferral or a pause is not premium-free and keeps the rate of the paying
    contract, its premium reaching the account through :func:`prem_pp` alone.
    """
    if is_prem_paid_up(12 * k):                                      # noqa: F821
        return param("charge_admin_pup_av_ann")                      # noqa: F821
    return param("charge_admin_av_ann")                              # noqa: F821


def av_charge_pp(k):
    """``F(k)``: the reserve charge of period k, ``gamma`` on the post-premium balance.

    0.25 % a year of ``av_pp_at(k, "AFT_PREM")`` **[std]**, 0.35 % a year in a period in which
    the contract is premium-free (:func:`charge_admin_av_rate`) — *Verwaltungskosten* taken
    from the account rather than from the premium.  A **charge**, not an expense: it
    reduces the policyholder's *Deckungskapital* and does not appear in ``net_cf``.

    Off the policy year the sum of its two parts, before and from the index date,
    :func:`av_charge_part_pp`.
    """
    if index_year_offset_m() != 0:
        return av_charge_part_pp(k, "before") + av_charge_part_pp(k, "from")
    return charge_admin_av_rate(k) * av_pp_at(k, "AFT_PREM")            # noqa: F821


def av_charge(k):
    """The reserve charge at fund level: ``F(k)`` times the year's opening in-force,
    :func:`pols_year_open`."""
    return av_charge_pp(k) * pols_year_open(k)


def guar_int_pp(k):
    """``I(k)``: the guaranteed interest of period k, ``i_g`` on the post-charge balance.

    The *Rechnungszins* of the policy's own cohort.  This is the **only** interest an
    Indexpolice credits in the index arm: the declared surplus is not added on top of it,
    it is spent.  A model that credits the guarantee *and* the declared rate *and* the
    index payoff has spent the same money three times.

    Off the policy year the sum of its two parts, before and from the index date,
    :func:`guar_int_part_pp`.
    """
    if index_year_offset_m() != 0:
        return guar_int_part_pp(k, "before") + guar_int_part_pp(k, "from")
    return int_rate("res") * av_pp_at(k, "AFT_CHARGE")


def guar_int(k):
    """The guaranteed interest at fund level: ``I(k) x l(k)``.

    On the **opening** in-force of the policy year, because the decrementing lives earned
    the year's guaranteed interest before they left — their benefit is struck on
    ``av_pp_at(k, "AFT_GUAR")``, which includes it.  That is the one thing the monthly grid
    deliberately does **not** refine: the *Rechnungszins* of this tariff is credited per
    *Versicherungsjahr*, and pro-rating it would be a crediting rule no wording states.
    """
    return guar_int_pp(k) * pols_year_open(k)


def av_at(k, timing):
    """The account at fund level at a within-year point: ``av_pp_at(k, timing)`` times the
    year's opening in-force, :func:`pols_year_open`.

    Struck on the year's opening in-force at every timing, so that the difference between
    two timings is a movement of the same population.  The count changes through the year,
    and that change is carried by :func:`av_released` rather than by re-weighting the
    balance.
    """
    return av_pp_at(k, timing) * pols_year_open(k)


def av_moved(k):
    """The movements of the account ``av`` in period k at fund level: the core's
    ``account_move_pp(k, "av", timing)`` at both timings times the opening in-force
    :func:`pols_year_open`, the population every annual quantity of the account is struck
    on.

    Read only where the core's ``account_move_columns()`` names an entry, by
    :func:`check_av_roll_fwd_resid`.
    """
    return ((account_move_pp(k, "av", "start")                       # noqa: F821
             + account_move_pp(k, "av", "end"))                      # noqa: F821
            * pols_year_open(k))


def av(k):
    """The *Deckungskapital* at fund level at time k: ``A(k)`` times the opening in-force
    of policy year k, :func:`pols_year_open`.

    Zero from ``k = acc_len_y()`` on, the whole surviving cohort having matured and the
    annuitants of the payout holding no account — which is why :func:`check_av_roll_fwd`
    closes in the final year only if the maturity is accounted for in :func:`av_released`.

    A **balance**, not a cash flow.  It is published in :func:`result_index` because a
    reader cannot follow this product without it, and it is **not** summed into ``net_cf``.
    """
    if k >= acc_len_y():
        return 0.0
    return av_pp(k) * pols_year_open(k)


def av_released(k):
    """The account the year's exits carry **out of the fund** in period k.

    ``av_pp_at(k, "AFT_GUAR") x (deaths + surrenders of policy year k) + av_pp(k + 1) x
    maturities``: deaths and surrenders take the balance before the year's credits,
    maturities take it after them.  The exits are counted over the **whole policy year**,
    whatever months inside it they fell in, because the balance they carry out is an annual
    construction — the account of this tariff is defined at anniversaries and nowhere
    between them.

    This is deliberately **not** what the exits are *paid*.  The death floor pays more
    than the account releases, the *Stornoabzug* pays less, and the *Beitragsgarantie* at
    *Rentenbeginn* pays more.  Those three differences are insurer money and they belong in
    ``net_cf``, not in the account roll-forward — which is exactly what makes
    :func:`check_av_roll_fwd` an exact identity rather than an approximate one.

    Where the core's ``exit_other_columns()`` names an exit, the further exits of the year,
    :func:`pols_exit_other_year`, take the same balance as a surrender, ``AFT_GUAR``: they
    leave inside the *Indexjahr* and forfeit it; what they are paid is the entry's payment.

    Off the policy year the exits up to the month the credit of *Indexjahr* ``k - 1`` falls
    in (:func:`index_credit_mth`) take the balance without it, ``"AFT_GUAR"`` less
    :func:`index_credit_before_pp`, having left before it; the later ones ``"AFT_GUAR"``.
    """
    if index_year_offset_m() != 0:
        return av_released_split(k)
    if exit_other_columns():                                         # noqa: F821
        return (av_pp_at(k, "AFT_GUAR")
                * (pols_death_year(k) + pols_lapse_year(k) + pols_exit_other_year(k))
                + av_pp(k + 1) * pols_maturity(12 * (k + 1) - 1))
    return (av_pp_at(k, "AFT_GUAR") * (pols_death_year(k) + pols_lapse_year(k))
            + av_pp(k + 1) * pols_maturity(12 * (k + 1) - 1))


def pols_exit_mth(t):
    """The exits of month t that take the account: the deaths, the surrenders and, where
    the core's ``exit_other_columns()`` names one, the further exits."""
    if exit_other_columns():                                         # noqa: F821
        return pols_death(t) + pols_lapse(t) + pols_exit_other(t)    # noqa: F821
    return pols_death(t) + pols_lapse(t)                             # noqa: F821


def av_released_split(k):
    """:func:`av_released` of policy year k off the policy year: the exits of the months up
    to the one the credit of *Indexjahr* ``k - 1`` falls in take ``"AFT_GUAR"`` less that
    credit, :func:`index_credit_before_pp`, the exits after it ``"AFT_GUAR"``, and the
    maturities ``av_pp(k + 1)``."""
    after = av_pp_at(k, "AFT_GUAR")
    first = 12 * k
    released = 0.0
    if k - 1 >= index_year_first():
        last = index_credit_mth(k - 1)
        before = after - index_credit_before_pp(k)
        released = before * sum(pols_exit_mth(t) for t in range(first, last + 1))
        first = last + 1
    released = released + after * sum(pols_exit_mth(t) for t in range(first, 12 * k + 12))
    return released + av_pp(k + 1) * pols_maturity(12 * (k + 1) - 1)


# --- the § 169 Abs. 3 shadow account -----------------------------------------

def av_min_pp(k):
    """The shadow *Deckungskapital* on the statutory five-year acquisition-cost spread.

    The same recursion as :func:`av_pp` with :func:`prem_charge_acq_min_pp` in place of the
    tariff charge — the credits are identical, so only the acquisition profile differs.  It
    exists to produce :func:`min_surr_pp`, the § 169 Abs. 3 VVG floor under the surrender
    value, and it is a *shadow*: it is not the reserve, it is not published in the cash
    flow statement, and it never touches a death or a maturity benefit.

    An in-force point starts it at :func:`av_min_pp_init`, the shadow account the point
    states, where it is above 0, else at ``av_open_pp()``, the shadow account derived as the
    account itself; on a point whose first five years are behind it the two coincide, and
    the derived opening understates the floor of a policy inside them.
    """
    if k < k_start() or k > acc_len_y():
        return 0.0
    if k == k_start():
        if av_min_pp_init() > 0.0:
            return av_min_pp_init()
        return av_open_pp()
    return av_min_pp_at(k - 1, "AFT_CREDIT")


def av_min_pp_init():
    """The shadow account of the § 169 Abs. 3 floor per policy at the valuation date: the
    model point's column ``av_min_pp_init``, 0.0 for the one derived from the account,
    :func:`av_min_pp` opening at ``av_open_pp()`` then."""
    return float(model_point()["av_min_pp_init"])                    # noqa: F821


def av_min_pp_at(k, timing):
    """The shadow account at a point inside period k; timings as :func:`av_pp_at`.

    Identical in structure, so that a reader comparing the two accounts is comparing one
    number — the acquisition charge — and not two recursions; so it takes the movements of
    the account ``av`` at the same timings, ``start`` at ``"AFT_PREM"`` and ``end`` at
    ``"AFT_GUAR"``, where the core's ``account_move_columns()`` names an entry: a movement
    of the *Deckungskapital* moves its shadow by the same amount.

    Off the policy year it splits at the index date as the account does: ``"AT_INDEX"``
    after the charge and the interest of the months before it (:func:`index_split_share`)
    and the credits of :func:`index_credit_before_pp`, ``"AFT_CHARGE"`` and ``"AFT_GUAR"``
    with those of the rest of the year, ``"AFT_CREDIT"`` with :func:`index_credit_end_pp`.
    """
    if timing == "BEF_PREM":
        return av_min_pp(k)
    if index_year_offset_m() != 0 and timing != "AFT_PREM":
        return av_min_pp_at_split(k, timing)
    if timing == "AFT_PREM":
        if account_move_columns():                                   # noqa: F821
            return (av_min_pp(k) + prem_pp(k) - prem_charge_acq_min_pp(k)
                    - prem_charge_adm_pp(k)
                    + account_move_pp(k, "av", "start"))             # noqa: F821
        return (av_min_pp(k) + prem_pp(k) - prem_charge_acq_min_pp(k)
                - prem_charge_adm_pp(k))
    if timing == "AFT_CHARGE":
        return (av_min_pp_at(k, "AFT_PREM")
                * (1.0 - charge_admin_av_rate(k)))                    # noqa: F821
    if timing == "AFT_GUAR":
        if account_move_columns():                                   # noqa: F821
            return (av_min_pp_at(k, "AFT_CHARGE") * (1.0 + int_rate("surr"))
                    + account_move_pp(k, "av", "end"))               # noqa: F821
        return av_min_pp_at(k, "AFT_CHARGE") * (1.0 + int_rate("surr"))
    if timing == "AFT_CREDIT":
        return (av_min_pp_at(k, "AFT_GUAR")
                + index_credit_pp(k) + surplus_credit_pp(k))
    raise ValueError("invalid timing")


def av_min_pp_at_split(k, timing):
    """:func:`av_min_pp_at` of policy year k off the policy year, after the premium: the
    timings ``"AT_INDEX"``, ``"AFT_CHARGE"``, ``"AFT_GUAR"`` and ``"AFT_CREDIT"``, the
    year's charge and interest split pro rata at :func:`index_split_share`."""
    share = index_split_share(k)
    if timing == "AT_INDEX":
        return (av_min_pp_at(k, "AFT_PREM")
                * (1.0 - charge_admin_av_rate(k) * share)
                * (1.0 + int_rate("surr") * share)                   # noqa: F821
                + index_credit_before_pp(k))
    if timing == "AFT_CHARGE":
        return (av_min_pp_at(k, "AT_INDEX")
                * (1.0 - charge_admin_av_rate(k) * (1.0 - share)))
    if timing == "AFT_GUAR":
        out = av_min_pp_at(k, "AFT_CHARGE") * (1.0 + int_rate("surr") * (1.0 - share))  # noqa: F821
        if account_move_columns():                                   # noqa: F821
            return out + account_move_pp(k, "av", "end")             # noqa: F821
        return out
    if timing == "AFT_CREDIT":
        return av_min_pp_at(k, "AFT_GUAR") + index_credit_end_pp(k)
    raise ValueError("invalid timing")


# --- the Höchststandsicherung ledger and the guarantee -----------------------

def credit_cum_pp(k):
    """``K(k)``: the *Höchststandsicherung* ledger — every credit ever made, cumulated.

    ``lockin_pp_init()`` at ``k_start()``, then ``K(k) = K(k - 1) + X(k - 1) +
    U(k - 1)``.  Both index and safe-arm credits enter it, because both are guaranteed
    from the moment they are credited.  Monotone non-decreasing by construction, credits
    being non-negative.

    The core's :func:`lockin_pp_init` is the ledger already accumulated at ``t_start()``:
    every credit — index or safe-arm — made before the valuation date, zero for new
    business.  It is carried separately from :func:`av_pp_init` because the two answer
    different questions: the account says what the policy is worth, the ledger says how
    much of it can never be lost.

    Off the policy year the step of policy year ``k - 1`` is the credits that fall inside
    it, :func:`index_credit_before_pp` and :func:`index_credit_end_pp`, each in the month its
    *Indexjahr* ends.

    This is the quantity that makes the annual floor add up to something: a plain maturity
    guarantee lets the insurer recover a bad year with a good one, while here every
    credited amount is permanent, so **the cost of the guarantee rises with every good
    year**.  It is also what the *Deckungsrückstellung* means by "profit shares already
    allocated".
    """
    if k <= k_start():
        return lockin_pp_init()
    if index_year_offset_m() != 0:
        return (credit_cum_pp(k - 1) + index_credit_before_pp(k - 1)
                + index_credit_end_pp(k - 1))
    return credit_cum_pp(k - 1) + index_credit_pp(k - 1) + surplus_credit_pp(k - 1)


def guar_floor_pp(k):
    """The *Beitragsgarantie* accrued to time k, the start of period k.

    ``guar_level() x prem_gross_cum_pp(k)`` — a fraction of the premiums **actually paid so
    far**, so it grows with the premium stream and is complete only once the last premium
    is in.  On the anchor it reaches ``0.90 x 64,800.00 = 58,320.00 EUR`` at
    ``k = acc_len_y()``.

    Where ``guarantee_base()`` is ``"savings"`` the guarantee refers to the savings parts of
    the premiums instead: ``guar_level() x prem_sav_cum_pp(k)``, the premiums after the
    acquisition and administration charges that the account is credited with, and before
    the valuation date the premiums paid so far (:func:`prem_sav_cum_pp`).  The neutral
    value ``"gross"`` keeps the form above, which reads no savings part.
    """
    if guarantee_base() == "savings":                                # noqa: F821
        return guar_level() * prem_sav_cum_pp(k)
    return guar_level() * prem_gross_cum_pp(k)


def guar_cap_pp(k):
    """``Gamma(k)``: the guaranteed capital, ``guar_floor_pp(k) + credit_cum_pp(k)``.

    The *Beitragsgarantie* plus every locked-in credit — the second term dominating after
    a few good years.

    **It is owed at *Rentenbeginn* and at no earlier date.**  That is what *Neue Klassik*
    means, and it is the reason the insurer can hold a materially riskier asset mix behind
    it and generate the surplus that becomes the option budget.  A model that reserves this
    product as though it guaranteed ``i_g`` on the reserve at every balance date overstates
    the guarantee; a model that lets ``guar_cap_pp`` into a death or surrender benefit has
    made the same mistake in the cash flows.  ``av_pp(k) < guar_cap_pp(k)`` at intermediate
    ``k`` is permitted and is ordinary.

    Where the core's ``account_move_columns()`` names an entry, the movements that move the
    guarantee, cumulated in :func:`guar_moved_pp`, are added: a withdrawal that moves it,
    a negative amount, lowers the guaranteed capital by its amount from the following year.

    Where the contract states the guaranteed capital as an amount at the valuation date, the
    core's ``guar_capital_pp()`` above 0, it is :func:`guar_cap_stated_pp` in place of the
    *Beitragsgarantie* and the ledger.
    """
    if guar_capital_pp() > 0.0:                                      # noqa: F821
        if account_move_columns():                                   # noqa: F821
            return guar_cap_stated_pp(k) + guar_moved_pp(k)
        return guar_cap_stated_pp(k)
    if account_move_columns():                                       # noqa: F821
        return guar_floor_pp(k) + credit_cum_pp(k) + guar_moved_pp(k)
    return guar_floor_pp(k) + credit_cum_pp(k)


def guar_cap_stated_pp(k):
    """The guaranteed capital per policy at time k on an amount the contract states: the
    core's ``guar_capital_pp()`` at ``k_start()``, the valuation date, and what the premiums
    and the credits add to the guarantee from then on, the *Beitragsgarantie*
    :func:`guar_floor_pp` and the ledger :func:`credit_cum_pp` beyond their values at
    ``k_start()``.

    The amount stands in place of the guarantee the premiums paid and the credits made
    before the valuation date give, not beside it; read only where it is above 0.
    """
    return (guar_capital_pp()                                        # noqa: F821
            + (guar_floor_pp(k) - guar_floor_pp(k_start()))          # noqa: F821
            + (credit_cum_pp(k) - credit_cum_pp(k_start())))         # noqa: F821


def guar_moved_pp(k):
    """The movements of the accounts that move the guarantee, cumulated to time k, the start
    of period k, per policy: 0.0 at ``k_start()``, then ``guar_moved_pp(k - 1)`` plus the
    core's ``account_move_guar_pp(k - 1)``.

    A movement whose entry of ``account_move_columns()`` sets ``moves_guarantee`` raises the
    guaranteed capital :func:`guar_cap_pp` by its amount from the following period on, as a
    year's credit does, and is owed with it at *Rentenbeginn*; read only where the list
    names an entry.
    """
    if k <= k_start():
        return 0.0
    return guar_moved_pp(k - 1) + account_move_guar_pp(k - 1)        # noqa: F821


# --- decrements --------------------------------------------------------------

def mort_be_factor():
    """The step from the first-order death table to the best estimate, 0.75.

    The death rates are those of the tariff's table, ``mort_table`` in
    *param_tariff_type.csv*, read through the core's ``mort_rate_at_age(x)`` from the table
    factory on the model point's sex, at the keyed access of the point's generation in
    *param_table_keys.csv* (the generation 2007 reads ``dav1994t_proxy``, the others the table
    of the tariff type); the factor stands on them in the core's ``mort_rate(t)``.

    Override reason: the best estimate is 0.75 of the first-order death table, a tariff
    parameter in *param_tariff_type.csv*, products/indexpolice/technical-notes.md, section
    "(c) Behavioural / experience assumptions"
    """
    return param("mort_be_factor")                                   # noqa: F821


def payout_mort_be_factor():
    """The step from the table of the annuity role to the best estimate of the annuitants in
    payment: the item ``annuity_mort_be_factor`` of *param_tariff_type.csv*, 1.0, the
    *Rententafel* itself.

    Override reason: the best estimate in payment is a tariff parameter of the Indexpolice
    (docs/core.md, "The Indexpolice on the payout of the core")
    """
    return param("annuity_mort_be_factor")                           # noqa: F821


def mort_tariff_unisex():
    """Whether the first-order rate reads the unisex blend of the two sexes (1) or the table
    of the insured's own sex (0): the item ``mort_tariff_unisex``, read for the point, 1 in
    the tariff type and 0 for the generations 2007 and 2012 in ``param_keyed.csv``.

    The blend is the male share ``unisex_mix_male``, 0.5, which the core's
    :func:`unisex_blend` applies. The first-order rates that read it are the reserve's
    tariff rate, ``mort_rate_tariff_at_age`` through ``res_mort_tariff_mth``, and the annuity
    role's rate in the current *Rentenfaktor* and in the reserve in payment, through
    ``annuity_mort_rate_of``; the best estimate :func:`mort_rate` stays on the own sex.

    Override reason: the generations 2007 and 2012, issued before the unisex date of
    21 December 2012, price the first order on the insured's own sex, the generations from
    2013 on the unisex blend, as the owner decided on 2026-11-30,
    products/indexpolice/technical-notes.md
    """
    return int(param("mort_tariff_unisex"))                          # noqa: F821


def mort_rate_mth(t):
    """The **monthly** death rate applied in month t.

    In the accumulation the core's geometric twelfth of ``mort_rate(t)``, the tariff's death
    table times :func:`mort_be_factor`, a rate of 1 placed in the anniversary month; in the
    payout, from :func:`payout_t` on, the core's ``payout_mort_rate_mth(t)``, the rate of the
    table of the annuity role on the own sex at ``age(t)``, its keyed access and its age shift
    by year of birth included, times :func:`payout_mort_be_factor`, split the same way.

    Override reason: the annuitants in payment die on the table of the annuity role, the
    insured in the accumulation on the tariff's death table (docs/core.md, "The Indexpolice
    on the payout of the core")
    """
    if t >= payout_t():
        return payout_mort_rate_mth(t)                               # noqa: F821
    q = mort_rate(t)                                                 # noqa: F821
    if q >= 1.0:
        return 1.0 if is_anniv(t) else 0.0                           # noqa: F821
    return 1.0 - (1.0 - q) ** (1.0 / 12.0)


def pols_if(t):
    """l(t): the policies in force at the **start** of month t, the weight on that month's row.

    In the accumulation the core's recursion: ``pols_if_init()`` at ``t_start()``, then the
    count of the month before less its deaths, its surrenders, its further exits where the
    core's ``exit_other_columns()`` names one, and its maturities; 0 outside ``t_start() ..
    proj_len()``.  In the payout, from :func:`payout_t` on, the annuitants:
    :func:`pols_payout_start`, the policies that convert at *Rentenbeginn*, times
    :func:`payout_survival`, a closed form and no recursion over the payout; 0.0 where nothing
    is annuitised.

    Override reason: the payout's count is the annuitants of the conversion, a closed form in
    place of a recursion over up to 1 100 months (docs/core.md, "The Indexpolice on the payout
    of the core")
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if t == t_start():                                               # noqa: F821
        return pols_if_init()                                        # noqa: F821
    if t >= payout_t():
        start = pols_payout_start()
        if start == 0.0:
            return 0.0
        return start * payout_survival()[t - payout_t()]
    left = pols_if(t - 1) - pols_death(t - 1) - pols_lapse(t - 1)   # noqa: F821
    if exit_other_columns():                                         # noqa: F821
        left = left - pols_exit_other(t - 1)                         # noqa: F821
    return left - pols_maturity(t - 1)


def pols_maturity(t):
    """The policies that reach *Rentenbeginn* at the end of month t: the survivors of both
    decrements in the last month of the accumulation, ``t = payout_t() - 1``, 0 in every
    other month.

    The core's count on the month before :func:`payout_t` in place of the frame's last month,
    the further exits taken first where the core's ``exit_other_columns()`` names one.  The
    share :func:`annuitised_share` of their capital buys the annuity, the rest is paid as
    capital.

    Override reason: the frame runs on over the payout, so the accumulation ends before the
    frame's last month (docs/core.md, "The Indexpolice on the payout of the core")
    """
    if t != payout_t() - 1:
        return 0.0
    left = (pols_if_at(t, "AFT_DEATH")
            * (1.0 - lapse_rate_mth(t)))                             # noqa: F821
    if exit_other_columns():                                         # noqa: F821
        return left - pols_exit_other(t)                             # noqa: F821
    return left


def pols_payout_start():
    """The policies in payment at *Rentenbeginn*: :func:`pols_maturity` of the last month of
    the accumulation where a share is annuitised (:func:`annuitised_share` above 0), else
    0.0, the whole capital taken as a *Kapitalabfindung*."""
    if annuitised_share() <= 0.0:
        return 0.0
    return pols_maturity(payout_t() - 1)


def payout_survival():
    """The probability that an annuitant alive at *Rentenbeginn* lives at the start of each
    month of the payout, one value per month ``payout_t() ... proj_len()``: 1.0 at
    :func:`payout_t`, then times ``1 -`` the month's :func:`mort_rate_mth`, the annuitant's
    rate on the table of the annuity role.

    A loop over the payout, not a recursion of a cell: the frame runs up to 1 100 months.
    """
    alive = 1.0
    values = [alive]
    for t in range(payout_t(), proj_len()):                          # noqa: F821
        alive = alive * (1.0 - mort_rate_mth(t))
        values.append(alive)
    return tuple(values)


def pols_next(t):
    """The policies in force at the start of month t + 1 that were in force in month t:
    :func:`pols_if` of month t + 1, but 0.0 in the last month of the accumulation, whose
    survivors leave it as :func:`pols_maturity` and open the payout's count."""
    if t == payout_t() - 1:
        return 0.0
    return pols_if(t + 1)


def lapse_rate_base(t):
    """The table surrender rate for period t, **before** the terminal-year override.

    5 % in policy years 1-2 (``k = 0, 1``), 3 % in policy years 3-11, **6 % in policy year
    12** (``k = 11``), 2 % from policy year 13 **[std]**; the table is keyed on the 0-based
    policy year, so the lookup goes through ``duration(t)`` and the twelve months of a year
    all read the same row.  The year-12 step is the § 20 Abs. 1 Nr. 6 EStG threshold, at which only half the
    *Unterschiedsbetrag* becomes taxable and at the personal rate rather than by final
    withholding — the strongest single driver of German surrender behaviour, and the reason
    a rate flat in duration is a numbered pitfall.  The mean over the anchor's 27 years is
    about 2.6 %, inside the market-wide GDV band; no index-specific rate exists at all.

    Override reason: the table is keyed on the 0-based policy year, read through
    ``duration(t)`` without a cap, products/indexpolice/technical-notes.md:570
    """
    table = data.lapse_table_dict_of(                               # noqa: F821
        table_generation(data.lapse_table_generations()))           # noqa: F821
    return float(table["lapse_rate"][duration(t)])


def lapse_factor(t):
    """The factor on the table surrender rate: 0 through the whole final policy year of the
    accumulation and in the payout, else 1.

    ``duration(t) >= acc_len_y() - 1`` closes the lapse: the last year of the accumulation
    ends at *Rentenbeginn*, and the whole surviving cohort is booked as a maturity; an
    annuitant does not surrender, so the surrender table is not read in the payout.

    Unlike a term product, where the two paid the same nothing, **here they pay different
    amounts** — a surrender carries the *Stornoabzug* and forfeits the running *Indexjahr*,
    a maturity carries neither and takes the *Beitragsgarantie* floor — so this convention
    moves real money and is a modelling decision rather than bookkeeping.  It is the
    library's convention, shared with ``KLV_DE_S`` and ``RLV_DE_S``, and the monthly grid
    does **not** change it: a within-final-year surrender is now expressible, but no source
    establishes one, and the zero keeps the final-year cohort a single population with a
    single benefit.

    Override reason: the surrender rate is zero through the whole final policy year, which
    ends at *Rentenbeginn*, products/indexpolice/technical-notes.md:789, and in the payout
    (docs/core.md, "The Indexpolice on the payout of the core")
    """
    if duration(t) >= acc_len_y() - 1:
        return 0.0
    return 1.0


def pols_if_at(t, timing):
    """The number of policies in force at a point inside period t.

    ``"BEF_DECR"``
        ``l(t)``, the start of the month, before any decrement — the same
        number as :func:`pols_if` and the weight on that month's cash flows.

    ``"AFT_DEATH"``
        after the month's deaths, before surrenders.  Death and surrender are
        **sequential and not competing** here: the surrender rate is applied
        to the survivors of death **[std]**, which is the annual model's own
        order taken a twelfth at a time.

    ``"AFT_LAPSE"``
        after both, so ``l(t + 1)`` before any maturity.  Read at the last
        month of a policy year it is :func:`pols_surv_year_end`, the
        population the *Indexjahr* credit is given to; in the final policy
        year the surrender rate is zero, so that is the maturing cohort.

    Override reason: ``"AFT_DEATH"`` subtracts the deaths, and ``"AFT_LAPSE"`` is the cohort
    before the maturity that :func:`pols_surv_year_end` reads,
    products/indexpolice/technical-notes.md:432
    """
    if timing == "BEF_DECR":
        return pols_if(t)
    if timing == "AFT_DEATH":
        return pols_if(t) - pols_death(t)
    if timing == "AFT_LAPSE":
        return pols_if_at(t, "AFT_DEATH") - pols_lapse(t)
    raise ValueError("invalid timing")


# --- benefits ----------------------------------------------------------------

def db_pp(k):
    """``D(k)``: the death benefit per policy in period k.

    ``max(av_pp_at(k, "AFT_GUAR"), death_min_rate() x BS)`` — the account **before** the
    year's index and safe-arm credits, floored at the *Mindesttodesfallschutz* fraction of
    the *Beitragssumme*.

    Two things this is not.  It is **not** a sum at risk: the standard *Todesfallleistung*
    in the *Aufschubphase* of a German deferred annuity is a return of the accumulated
    capital, which is why the *Risikoüberschuss* is small, underwriting is light and the
    three-year suicide exclusion is close to inoperative.  And it carries **no pro-rata
    index credit**: the payoff exists only at the *Indexjahr* end **[std]**, so a death in
    month 7 forfeits it.
    """
    return max(av_pp_at(k, "AFT_GUAR"), death_min_rate() * beitragssumme())


def min_surr_pp(k):
    """The § 169 Abs. 3 VVG *Mindestrückkaufswert* per policy in period k.

    ``av_min_pp_at(k, "AFT_GUAR")``: the account with acquisition costs spread evenly over
    the first five contract years, so that an early surrender value cannot be extinguished
    by front-loaded costs.  A floor under the tariff value, not a value in its own right.

    It is a different rule from the DeckRV *Höchstzillmersatz* with a different function —
    the DeckRV governs what may be **reserved**, § 169 VVG what must be **paid** — and
    conflating the two is a numbered pitfall.  With ``acq_spread_years = 5`` they coincide and
    this floor is a no-op.
    """
    return av_min_pp_at(k, "AFT_GUAR")


def surr_charge_pp(k):
    """The *Stornoabzug* deducted from the surrender value in period k.

    2 % of the floored base **[std]**, applied only where the model point carries
    ``surr_charge_on = 1``.  A *Stornoabzug* is effective only if it is agreed, appropriate
    and **quantified in the contract**; one carrier's retrieved structure in the sibling
    research was a 5 % base deduction plus a capital-market-dependent component, and the
    observed band runs from 0 % to 20 %, so 2 % is a deliberately mild **[std]**.
    """
    return (param("stornoabzug_rate") * surr_charge_on()             # noqa: F821
            * max(av_pp_at(k, "AFT_GUAR"), min_surr_pp(k)))


def guar_surr_floor_pp(k):
    """The floor of the surrender value per policy in period k: the guaranteed capital where
    the guarantee holds before maturity, else 0.0.

    ``guarantee_scope()`` ``"surrender"``: the guarantee holds on every surrender, so the
    floor is ``guar_cap_pp(k)``.  ``"call_phase"``: the floor is ``guar_cap_pp(k)`` where the
    period opens in the call phase, ``claim_status_mth(period_open_mth(k))`` being
    ``"call_phase"``, and 0.0 otherwise.  ``"maturity"``, the neutral value, gives 0.0 and does
    not read ``guar_cap_pp`` at all, so the surrender value is then unchanged and no error is
    raised.

    The *Stornoabzug* does not reduce the floor: :func:`cv_pp` takes the larger of the floor
    and the value after the charge, so the guarantee is paid in full.  The reserve
    :func:`res_surr_pp` does not read this floor (products/indexpolice/technical-notes.md,
    "The guarantee before maturity on a surrender").
    """
    scope = guarantee_scope()                                        # noqa: F821
    if scope == "surrender":
        return guar_cap_pp(k)
    if scope == "call_phase":
        if claim_status_mth(period_open_mth(k)) == "call_phase":    # noqa: F821
            return guar_cap_pp(k)
        return 0.0
    return 0.0


def cv_pp(k):
    """``V(k)``: the surrender value per policy in period k.

    ``out = max(av_pp_at(k, "AFT_GUAR"), min_surr_pp(k)) - surr_charge_pp(k)``, returned as
    it stands where :func:`guar_surr_floor_pp` is 0.0, and as ``max(out, guar_surr_floor_pp(k))``
    where that floor is above 0.0, the guarantee paid on a surrender before maturity.  On the
    neutral ``guarantee_scope`` ``"maturity"`` the floor is 0.0 and the value is ``out``.

    A **general-account reserve**, not a unit value: locked-in index credits are inside it,
    because by then they are guaranteed capital, while the running *Indexjahr* is not,
    because its payoff is determined only at the year end.

    A behavioural incentive the annual grid quietly assumes away: with no credit in the
    year of exit the product rewards surrendering just **after** an *Indexjahr* ends and
    penalises surrendering just before one, and an annual grid with exits at the year end
    silently gives every surrender the favourable date.
    """
    out = max(av_pp_at(k, "AFT_GUAR"), min_surr_pp(k)) - surr_charge_pp(k)
    floor = guar_surr_floor_pp(k)
    if floor > 0.0:
        return max(out, floor)
    return out


def bwr_ret_pp():
    """The participation in the valuation reserves at *Rentenbeginn* per policy: the larger of
    the share ``bwr_rate`` of the account at *Rentenbeginn* and the base amount ``sockel_pp_init``
    where that is above 0; the share alone where the base amount is 0.

    The share is ``bwr_rate x av_pp(n)``, with ``bwr_rate`` (1 %, a row of
    ``param_tariff_type.csv``) and the account of the time n, the end of the accumulation,
    including the final *Indexjahr*. The model point's column ``sockel_pp_init`` (per policy,
    at the valuation date) is the *Sockelbetrag*, a declared minimum of the participation in
    the valuation reserves; the contract receives the larger of the two amounts, and they are
    not added. The allotment is made at the end of the accumulation, raises the capital at
    *Rentenbeginn* and counts towards the *Beitragsgarantie* like the final surplus. The amount
    is not carried forward and not credited with interest. Read only by :func:`mat_pp`, which
    takes it only in the last policy year, so no cash flow moves before *Rentenbeginn*.

    Override reason: the Indexpolice's participation in the valuation reserves is due at
    Rentenbeginn as the statutory half share of the Versicherungsvertragsgesetz, compared with
    the base amount (products/indexpolice/technical-notes.md, "The participation in the
    valuation reserves at Rentenbeginn")
    """
    share = param("bwr_rate") * av_pp(acc_len_y())                   # noqa: F821
    sockel = float(model_point()["sockel_pp_init"])                  # noqa: F821
    if sockel <= 0.0:
        return share
    return max(share, sockel)


def mat_pp(k):
    """``M(n - 1)``: the benefit per policy at *Rentenbeginn*; zero in every other period.

    ``max(av_pp(n), guar_cap_pp(n))`` — the time-``n`` account **including** the final
    *Indexjahr*'s credits, floored at the *Beitragsgarantie* plus the whole locked-in
    ledger.  It is a flow of the last policy year ``k = n - 1``, whose end is time ``n``,
    paid in the frame's last **month**.  This is the one date at which the guarantee is
    owed, and the only benefit in the model that sees it.

    On the anchor the floor does not bind; on model point 9, whose 100 % guarantee is
    written against a flat index path, it does — and a model with no floor and a model with
    a floor that never binds look identical on every other point.

    Terminal bonus entitlement: where the column ``term_bonus_pp_init`` (per policy, at the
    valuation date) is above 0, the entitlement is due at *Rentenbeginn* and adds to the
    account before the floor: ``max(av_pp(n) + extra, guar_cap_pp(n))``, with ``extra`` the
    column. The entitlement is not accrued further and not credited with interest; the
    account and the reserve of the accumulation do not contain it; a death or a surrender
    before *Rentenbeginn* pays only its pro-rata share, :func:`term_bonus_exit_pp`, not this
    entitlement. The guarantee counts it, so the floor binds only
    where the account plus the entitlement lies below it. Where the column is 0, the value
    is the one above, as before, and no error is raised.

    Participation in the valuation reserves: where :func:`bwr_ret_pp` is above 0, it adds to
    the account before the floor in the same way, ``max(av_pp(n) + bwr, guar_cap_pp(n))``,
    and beside the terminal bonus entitlement where both are set. It is the larger of the
    share ``bwr_rate`` of the account and the base amount ``sockel_pp_init``, so on a contract
    with an account above 0 it is the share, 1 %, even where the base amount is 0. It is not
    accrued and not credited with interest. Where it is 0.0 the value is the one above, as
    before, and no error is raised.

    Override reason: the Indexpolice's terminal bonus entitlement is due at Rentenbeginn
    (products/indexpolice/technical-notes.md, "The terminal bonus entitlement"), and so is
    its base amount of the participation in the valuation reserves
    (products/indexpolice/technical-notes.md, "The base amount of the participation in the
    valuation reserves")
    """
    if k != acc_len_y() - 1:
        return 0.0
    bwr = bwr_ret_pp()
    extra = float(model_point()["term_bonus_pp_init"])               # noqa: F821
    if extra <= 0.0:
        if bwr == 0.0:
            return max(av_pp(acc_len_y()), guar_cap_pp(acc_len_y()))
        return max(av_pp(acc_len_y()) + bwr, guar_cap_pp(acc_len_y()))
    if bwr == 0.0:
        return max(av_pp(acc_len_y()) + extra, guar_cap_pp(acc_len_y()))
    return max(av_pp(acc_len_y()) + extra + bwr, guar_cap_pp(acc_len_y()))


def term_bonus_exit_pp(k):
    """The pro-rata terminal bonus entitlement per policy paid on an exit in policy year k
    before *Rentenbeginn*: ``term_bonus_pp_init`` x min(1, (k + 1) / n), where n is
    :func:`acc_len_y`; 0.0 otherwise.

    The entitlement :func:`mat_pp` pays at *Rentenbeginn* is earned over the accumulation, so
    a death or a surrender before it takes the share of the policy years elapsed: the year k
    counts as ``k + 1`` completed years of the n of the accumulation, and the share is capped
    at the whole entitlement. The trigger is the model point's column ``term_bonus_pp_init``
    (per policy, at the valuation date): where it is 0.0, or not above 0, the value is 0.0
    and no error is raised. From the policy year :func:`acc_len_y` on, the accumulation is
    over and the entitlement is paid whole by :func:`mat_pp`, so the value is 0.0 there.

    The share is not reduced by the *Stornoabzug* and is not credited with interest. It is
    read only by :func:`benefit_death_pp` and :func:`benefit_lapse_pp`, which add it to the
    death benefit and the surrender value of the year; the account, the reserve and the
    *Hoechststandsicherung* ledger do not contain it.

    Override reason: the terminal bonus entitlement of a policy that leaves before
    *Rentenbeginn* is paid pro rata to the years elapsed
    (products/indexpolice/technical-notes.md, "The terminal bonus entitlement")
    """
    stated = float(model_point()["term_bonus_pp_init"])              # noqa: F821
    if stated <= 0.0 or k >= acc_len_y():                            # noqa: F821
        return 0.0
    return stated * min(1.0, (k + 1) / acc_len_y())                  # noqa: F821


def benefit_death_pp(t):
    """D(k): what a death in **month** t pays, ``db_pp(duration(t))``, plus the pro-rata
    terminal bonus entitlement :func:`term_bonus_exit_pp` of the policy year where it is set,
    plus the bonus capital :func:`bonus_capital_exit_pp` where a bonus annuity is allotted.

    The **counts are monthly and the amounts are annual**, which is the shape of this
    conversion: a claim is recognised in the month it happens, and what it is paid is the
    policy year's own amount — because the account this product pays out of is defined at
    anniversaries and the *Indexjahr* is settled only at the year end.  The account before
    the year's credits with the *Mindesttodesfallschutz* floor.  All three exits fall at the
    **end** of the month; two exits at the same instant take different amounts — the
    maturity includes the year's *Indexjahr* and the other two do not — and that is the
    product's own rule.

    The terminal bonus entitlement, where ``term_bonus_pp_init`` is above 0, is paid on a
    death before *Rentenbeginn* pro rata to the policy years elapsed, without a *Stornoabzug*:
    the death benefit is ``db_pp(duration(t)) + term_bonus_exit_pp(duration(t))``. On the
    neutral value the death benefit is ``db_pp(duration(t))`` alone, as before, and no error
    is raised.

    The bonus capital of an allotted bonus annuity, where ``bonus_annuity_pp_init`` is above 0,
    is paid on a death before *Rentenbeginn* in full, unaccrued and without a *Stornoabzug*:
    the last term is ``bonus_capital_exit_pp(duration(t))``, added to the benefit as it stands
    after the terminal bonus share, and 0.0 on the neutral value, so the benefit is then
    unchanged and no error is raised.

    In the payout, from :func:`payout_t` on, the account is converted and nothing of it is
    read: the core's refund ``annuity_refund_pp(t)`` by ``annuity_death_form``, 0.0 for
    ``none`` and ``guarantee_period``, so that the deaths of the month, the deaths in
    payment, pay the core's ``payout_refund(t)``.

    Override reason: the death benefit is the policy year's account with the death floor,
    products/indexpolice/technical-notes.md:800, plus the pro-rata terminal bonus entitlement
    (products/indexpolice/technical-notes.md, "The terminal bonus entitlement"), and in payment
    the refund of the payout (docs/core.md, "The Indexpolice on the payout of the core"), and
    the Bonusdeckungskapital of an allotted bonus annuity before Rentenbeginn
    (products/indexpolice/technical-notes.md, "The bonus capital on an exit before Rentenbeginn")
    """
    if t >= payout_t():
        return annuity_refund_pp(t)                                  # noqa: F821
    extra = term_bonus_exit_pp(duration(t))
    if extra == 0.0:
        benefit = db_pp(duration(t))
    else:
        benefit = db_pp(duration(t)) + extra
    cap = bonus_capital_exit_pp(duration(t))
    if cap == 0.0:
        return benefit
    return benefit + cap


def benefit_lapse_pp(t):
    """V(k): what a surrender in **month** t pays, ``cv_pp(duration(t))``, plus the pro-rata
    terminal bonus entitlement :func:`term_bonus_exit_pp` of the policy year where it is set,
    plus the bonus capital :func:`bonus_capital_exit_pp` where a bonus annuity is allotted.

    The 169 VVG-floored reserve less the *Stornoabzug*, floored at the guaranteed capital where
    ``guarantee_scope()`` holds the guarantee on a surrender (:func:`cv_pp`); the lapses are
    zero through the final policy year by construction. The terminal bonus entitlement, where
    ``term_bonus_pp_init`` is above 0, is paid on a surrender before *Rentenbeginn* pro rata
    to the policy years elapsed, and no *Stornoabzug* is taken from it: the surrender benefit
    is ``cv_pp(duration(t)) + term_bonus_exit_pp(duration(t))``. On the neutral value it is
    ``cv_pp(duration(t))`` alone, as before, and no error is raised.

    The bonus capital of an allotted bonus annuity, where ``bonus_annuity_pp_init`` is above 0,
    is paid on a surrender before *Rentenbeginn* in full, and no *Stornoabzug* is taken from it
    either: the last term is ``bonus_capital_exit_pp(duration(t))``, added without a deduction.
    It is 0.0 on the neutral value, so the benefit is then unchanged.

    0.0 in the payout, from :func:`payout_t` on: an annuitant does not surrender, and no
    account of a year of the payout is read.

    Override reason: the surrender value is the policy year's floored reserve less the
    *Stornoabzug*, products/indexpolice/technical-notes.md:801, plus the pro-rata terminal
    bonus entitlement (products/indexpolice/technical-notes.md, "The terminal bonus entitlement")
    and the Bonusdeckungskapital of an allotted bonus annuity, without a *Stornoabzug*
    (products/indexpolice/technical-notes.md, "The bonus capital on an exit before Rentenbeginn")
    """
    if t >= payout_t():
        return 0.0
    extra = term_bonus_exit_pp(duration(t))
    if extra == 0.0:
        benefit = cv_pp(duration(t))
    else:
        benefit = cv_pp(duration(t)) + extra
    cap = bonus_capital_exit_pp(duration(t))
    if cap == 0.0:
        return benefit
    return benefit + cap


def benefit_maturity_pp(t):
    """M(n - 1): the capital paid at *Rentenbeginn*, the share of ``mat_pp(duration(t))``
    that is not annuitised, ``1 -`` :func:`annuitised_share`.

    Read in every month and weighted by ``pols_maturity(t)``, which is zero but at
    ``t = 12n - 1``; the share annuitised buys the annuity of the payout.  0.0 in the payout.

    The allotted bonus annuity adds its *Bonusdeckungskapital*, :func:`bonus_capital_ret_pp`,
    to the capital paid, on the share not annuitised, in the last policy year of the
    accumulation only, ``duration(t) == acc_len_y() - 1``. Where the bonus annuity is 0, or
    the whole capital is annuitised, the value is the capital alone, as before. The
    guarantee and :func:`mat_pp` do not carry it.

    Override reason: the maturity benefit is the capital at *Rentenbeginn*, the account or
    the guarantee, products/indexpolice/technical-notes.md:802, less the share annuitised,
    plus the capital of the allotted bonus annuity not annuitised
    (docs/core.md, "The Indexpolice on the payout of the core";
    products/indexpolice/technical-notes.md, "The allotted bonus annuity")
    """
    if t >= payout_t():
        return 0.0
    if annuitised_share() == 1.0:                                    # noqa: F821
        return mat_pp(duration(t)) * (1.0 - annuitised_share())
    if duration(t) != acc_len_y() - 1:                               # noqa: F821
        return mat_pp(duration(t)) * (1.0 - annuitised_share())
    extra = bonus_capital_ret_pp()                                   # noqa: F821
    if extra == 0.0:
        return mat_pp(duration(t)) * (1.0 - annuitised_share())
    return (mat_pp(duration(t)) * (1.0 - annuitised_share())
            + extra * (1.0 - annuitised_share()))


def rentenfaktor():
    """The *Rentenfaktor* applied at *Rentenbeginn*: the core's ``rf_applied()``.

    By ``rf_form``: ``guar_max`` the greater of the guaranteed factor :func:`rf_guar_pp`, the
    tariff item ``rentenfaktor_guar``, and the current factor, the core's ``rf_curr()`` on
    the present value of the annuity at the interest of the generation of *Rentenbeginn* and
    the table of the annuity role; ``guar_only`` and ``current_only`` the one factor.
    """
    return rf_applied()                                              # noqa: F821


def ann_monthly_pp():
    """The monthly annuity per policy at *Rentenbeginn* that the capital buys: the core's
    guaranteed annuity :func:`payout_guar_pp` times the share annuitised, the capital
    annuitised times the factor over 10 000; 0.00 where ``ann_option`` is ``cash``.

    The annuity the payout pays from :func:`payout_t` on, before the escalation and the
    rhythm of the instalments, ``payout_guar_inst_pp(t)``.
    """
    return payout_guar_pp() * annuitised_share()


# --- the payout --------------------------------------------------------------

def rf_guar_pp():
    """The guaranteed *Rentenfaktor*, euros of monthly annuity per 10 000 euros of capital,
    converted to the *Rentenbeginn* the core uses.

    The factor of the contract is the model point's column ``rf_guar_pp`` where that is above
    0: the factor the policy states, which may differ from the tariff's, for example where the
    contract was concluded at another time or its factor was reduced or raised against a
    premium. The column takes precedence over the tariff item. Where the column is 0, the
    stated factor is the tariff item ``rentenfaktor_guar`` of *param_tariff_type.csv*, as
    before, which is promised for the agreed *Rentenbeginn*, :func:`payout_start_mth`.  Where
    the core's :func:`ret_start_mth` differs from it (a shift ``ret_shift_m``, a call in the
    call phase) on a contract before *Rentenbeginn*, the factor is
    ``stated x annuity_pv(agreed) / annuity_pv(actual)`` with the *Rentenbarwert*
    ``annuity_pv(., "annuity")`` on the bases of the contract: an earlier start lowers it, a
    later one raises it; this applies to the contract's factor as to the tariff's.  Where the
    stated factor is 0 or less, the contract is in payment at the valuation date, has no
    *Rentenbeginn* or the start is the agreed one or lies before inception, it is the stated
    value.  The core's ``rf_guar()`` reads this cell.

    Override reason: the guaranteed factor of the Indexpolice is a tariff item, which a
    contract's own factor in the column ``rf_guar_pp`` takes precedence over, and is promised
    for the agreed *Rentenbeginn*, recomputed for another one on the contract's bases
    (docs/core.md, "The Indexpolice on the payout of the core";
    products/indexpolice/technical-notes.md, "The guaranteed factor at a moved *Rentenbeginn*"
    and "The contract's own guaranteed factor")
    """
    stated = float(model_point()["rf_guar_pp"])                      # noqa: F821
    if stated <= 0.0:
        stated = float(param("rentenfaktor_guar"))                   # noqa: F821
    if stated <= 0.0 or is_payout_init() or not has_ret_start():     # noqa: F821
        return stated
    agreed = payout_start_mth()                                      # noqa: F821
    actual = ret_start_mth()                                         # noqa: F821
    if actual == agreed or actual < 0:
        return stated
    return stated * annuity_pv(agreed, "annuity") / annuity_pv(actual, "annuity")  # noqa: F821


def capital_ret_pp():
    """``M(n - 1)``: the capital per policy at *Rentenbeginn*, ``mat_pp(acc_len_y() - 1)``,
    the account or the guaranteed capital, whichever is greater; the share
    :func:`annuitised_share` of it is converted, the rest paid."""
    return mat_pp(acc_len_y() - 1)


def payout_guar_pp():
    """The guaranteed annuity per policy and month at *Rentenbeginn* before the share, the
    hook of the core's payout: the capital at *Rentenbeginn* times the applied
    *Rentenfaktor* per ``rf_unit``, ``capital_ret_pp() x rf_applied() / rf_unit``; 0.0 where
    nothing is annuitised, without reading a factor.

    The core's ``rf_applied()`` follows ``rf_form``: the guaranteed factor :func:`rf_guar_pp`
    and the current factor ``rf_curr()``, the core's present value at the interest of the
    generation of *generation_table.csv* in the calendar year of *Rentenbeginn* on the table
    of the annuity role.  The core's instalments ``payout_guar_inst_pp(t)`` take the share,
    the rhythm ``annuity_freq`` and ``annuity_timing``, the *Zeitrente* and the escalation,
    so that the monthly annuity at *Rentenbeginn* is the capital annuitised times the factor
    over 10 000.  The annuity struck is guaranteed; the *Überschussrente* is the hook
    :func:`payout_sur_pp`, the allotted bonus annuity, and the rise of the volldynamisch form
    and the fixed extra annuity of the konstant form are :func:`payout_sur_pp_mth`.

    Override reason: the Indexpolice converts its capital at Rentenbeginn into a conventional
    annuity at the applied Rentenfaktor (docs/core.md, "The Indexpolice on the payout of the
    core")
    """
    if annuitised_share() == 0.0:
        return 0.0
    return capital_ret_pp() * rf_applied() / param("rf_unit")        # noqa: F821


def payout_sur_pp():
    """The annuity from surplus per policy and month at *Rentenbeginn*, in euros: the bonus
    annuity already allotted to the contract, ``bonus_annuity_pp_init`` divided by 12, where
    the capital is annuitised; 0.0 where nothing is annuitised (``ann_option`` ``cash``).

    The bonus annuity is allotted from surplus before *Rentenbeginn* and is promised. From
    *Rentenbeginn* on it is paid beside the annuity from the capital, in the same payment
    rhythm, through :func:`payout_sur_inst_pp`, which takes the share annuitised once. Its
    capital at *Rentenbeginn*, the *Bonusdeckungskapital* of :func:`bonus_capital_ret_pp`,
    is paid as ``claims(t, "MATURITY")`` where the share is not annuitised. The core's hook
    is 0.0; the rises and fixed extra annuities of :func:`payout_sur_pp_mth` stand on top of
    this amount, as before.

    Override reason: the allotted bonus annuity of the Indexpolice is a promised annuity beside
    the annuity from the capital (products/indexpolice/technical-notes.md, "The allotted bonus
    annuity")
    """
    if annuitised_share() == 0.0:                                    # noqa: F821
        return 0.0
    return max(0.0, float(model_point()["bonus_annuity_pp_init"])) / 12.0  # noqa: F821


def bonus_capital_ret_pp():
    """The *Bonusdeckungskapital* per policy at *Rentenbeginn*, in euros: the capital that
    stands for the allotted bonus annuity, on the bonus of :func:`payout_sur_pp`.

    The monthly bonus ``bonus_annuity_pp_init`` / 12 is the annuity of the bonus. Where it is
    0 the capital is 0.0. Otherwise the capital is the column ``bonus_res_pp_init`` where that
    is above 0, the reserve of the bonus at the valuation date, unaccrued. Where the column is
    0 the capital is the value of the bonus annuity at the applied *Rentenfaktor*,
    ``bonus x rf_unit / rentenfaktor()``, and 0.0 where that factor is not positive.

    The capital is paid at *Rentenbeginn* only for the share not annuitised; the share that
    buys the annuity takes the bonus annuity instead. It is not part of :func:`mat_pp`, the
    guarantee or the reserve.

    Override reason: the allotted bonus annuity carries its own reserve, the *Bonusdeckungskapital*,
    paid for the share taken as capital (products/indexpolice/technical-notes.md, "The allotted
    bonus annuity")
    """
    bonus = float(model_point()["bonus_annuity_pp_init"]) / 12.0    # noqa: F821
    if bonus <= 0.0:
        return 0.0
    res = float(model_point()["bonus_res_pp_init"])                 # noqa: F821
    if res > 0.0:
        return res
    f = rf_applied()                                                # noqa: F821
    if f <= 0.0:
        return 0.0
    return bonus * param("rf_unit") / f                             # noqa: F821


def bonus_capital_exit_pp(k):
    """The *Bonusdeckungskapital* per policy paid on an exit in policy year k before
    *Rentenbeginn*, by death or by surrender: :func:`bonus_capital_ret_pp` in full, and 0.0
    from the policy year :func:`acc_len_y` on.

    The bonus capital is the reserve of the allotted bonus annuity, and it belongs to the
    policyholder. An exit before *Rentenbeginn* therefore pays it whole: the balance
    ``bonus_res_pp_init`` where that is stated, otherwise the value of the bonus annuity at the
    applied *Rentenfaktor*, unaccrued, without interest and without a *Stornoabzug*. The
    trigger is the model point's column ``bonus_annuity_pp_init`` (per policy, at the valuation
    date): where it is 0.0, :func:`bonus_capital_ret_pp` is 0.0, so this cell is 0.0 too and
    no error is raised.

    The amount is read only by :func:`benefit_death_pp` and :func:`benefit_lapse_pp`, which add
    it to the death benefit and to the surrender benefit of the month. The death floor
    :func:`db_pp`, the surrender value :func:`cv_pp`, the account, the guarantee and the reserve
    do not contain it, and the maturity keeps reading :func:`bonus_capital_ret_pp` as before.

    Override reason: the allotted bonus annuity carries its own reserve, the Bonusdeckungskapital,
    which the policyholder receives on a death or a surrender before Rentenbeginn
    (products/indexpolice/technical-notes.md, "The bonus capital on an exit before Rentenbeginn")
    """
    if k >= acc_len_y():                                             # noqa: F821
        return 0.0
    return bonus_capital_ret_pp()                                    # noqa: F821


def payout_sur_pp_mth(t):
    """The annuity from surplus a month in month t before escalation: the core's amount
    (:func:`payout_sur_pp` changed by :func:`payout_sur_pp_changes`), and under
    ``surplus_use_payout`` ``volldynamisch`` the annual rise of the annuity.

    The surplus of the payout phase raises the annuity each year on the anniversary of
    *Rentenbeginn*: the guaranteed annuity :func:`payout_guar_pp` times
    ``(1 + sur_ann_growth) ** j - 1``, ``j`` the completed years of payment, so 0 in the first
    year of payment.  The rate ``sur_ann_growth`` (0.015) is a row of
    ``param_tariff_type.csv``.  The rise is not guaranteed and stands in the column
    ``claims_annuity_bonus``; the reserve rates the guaranteed annuity alone.

    Under ``konstant`` the annuity from surplus is a fixed extra annuity from *Rentenbeginn*
    on: the guaranteed annuity times ``sur_ann_rate`` (0.12, a row of ``param_tariff_type.csv``),
    paid in every month of payment at the same height beside the guaranteed annuity. The
    expected future surplus is converted into it in advance, so it is not guaranteed and
    stands in the column ``claims_annuity_bonus``, as the rise does.

    Under ``teildynamisch`` and ``bonusrente`` the surplus is a mixed form. From
    *Rentenbeginn* on, a share ``sur_ann_theta`` (0.5, a row of ``param_tariff_type.csv``)
    of the expected future surplus raises the annuity at once, by ``sur_ann_theta`` times
    ``sur_ann_rate`` of the guaranteed annuity, and the rest finances the annual rise, the
    guaranteed annuity times ``(1 + sur_ann_theta x sur_ann_growth) ** j - 1``. Both parts are
    not guaranteed and stand in the column ``claims_annuity_bonus``, as the forms above do.

    The core's amount stands on every other path: a month before *Rentenbeginn*, a contract
    without an annuity (the guaranteed annuity is 0.0, as on ``ann_option`` ``cash``) and
    ``bar``, which pays no surplus annuity here.

    Override reason: the core's hook pays no surplus annuity, and the annual rise of the
    volldynamisch form, the fixed extra annuity of the konstant form and the mixed form of
    teildynamisch and bonusrente are rules of the Indexpolice's surplus use in payment.
    """
    base = event_value(payout_sur_pp(), payout_sur_pp_changes(), t)  # noqa: F821
    months = annuity_months(t)                                       # noqa: F821
    if months < 0:
        return base
    guar = payout_guar_pp()
    if guar == 0.0:
        return base
    use = surplus_use_payout()                                       # noqa: F821
    j = months // 12
    if use == "volldynamisch":
        return base + guar * ((1.0 + param("sur_ann_growth")) ** j - 1.0)  # noqa: F821
    if use == "konstant":
        return base + param("sur_ann_rate") * guar                   # noqa: F821
    if use in ("teildynamisch", "bonusrente"):
        theta = param("sur_ann_theta")                               # noqa: F821
        return (base + theta * param("sur_ann_rate") * guar          # noqa: F821
                + guar * ((1.0 + theta * param("sur_ann_growth")) ** j - 1.0))  # noqa: F821
    return base


def payout_capital_pp():
    """The capital annuitised per policy at *Rentenbeginn*, ``capital_ret_pp() x
    annuitised_share()``, the base of the refund ``capital_less_annuity``.

    Override reason: the Indexpolice converts the share of its capital at Rentenbeginn
    (docs/core.md, "The Indexpolice on the payout of the core")
    """
    return capital_ret_pp() * annuitised_share()


def pols_payout_died(t):
    """The policies whose annuitant has died in payment before the start of month t: the
    policies converting, :func:`pols_payout_start`, less those alive, ``1 -``
    :func:`payout_survival` of them, a closed form; 0.0 before :func:`payout_t` and outside
    the frame.

    Override reason: in payment the annuitants only die, so the deaths before month t are
    the policies converting less those alive, a closed form in place of a recursion over up
    to 1 100 months (docs/core.md, "The Indexpolice on the payout of the core")
    """
    if t < payout_t() or t > proj_len():                             # noqa: F821
        return 0.0
    start = pols_payout_start()
    if start == 0.0:
        return 0.0
    return start * (1.0 - payout_survival()[t - payout_t()])


def payout_prem_paid_pp():
    """The premiums paid per policy up to *Rentenbeginn*: ``prem_cum_pp_init()`` and the
    premium of each month of the accumulation, :func:`prem_inst_pp`, added in a loop."""
    total = prem_cum_pp_init()                                       # noqa: F821
    for t in range(t_start(), payout_t()):                           # noqa: F821
        total = total + prem_inst_pp(t)
    return total


def payout_prem_cum_pp(t):
    """The premiums paid per policy up to and including month t: ``prem_cum_pp_init()``
    before ``t_start()``, then the premiums of the months added, and in the payout those of
    the accumulation, :func:`payout_prem_paid_pp`, no premium falling after it.

    Override reason: no premium falls in the payout, so the sum is held level there without a
    recursion over up to 1 100 months (docs/core.md, "The Indexpolice on the payout of the
    core")
    """
    if t < t_start():                                                # noqa: F821
        return prem_cum_pp_init()                                    # noqa: F821
    if t >= payout_t():
        return payout_prem_paid_pp()
    total = prem_cum_pp_init()                                       # noqa: F821
    for s in range(t_start(), t + 1):                                # noqa: F821
        total = total + prem_inst_pp(s)
    return total


def payout_annuity_cum_values():
    """The annuities paid per policy up to and including each month of the frame, one value
    per month ``t_start() ... proj_len() - 1``: the core's guaranteed and surplus instalments
    of each month added from 0.0, as the Indexpolice opens no point in payment, in a loop."""
    total = 0.0
    values = []
    for t in range(t_start(), proj_len()):                          # noqa: F821
        total = total + payout_guar_inst_pp(t) + payout_sur_inst_pp(t)  # noqa: F821
        values.append(total)
    return tuple(values)


def payout_annuity_cum_pp(t):
    """The annuities paid per policy up to and including month t, read off
    :func:`payout_annuity_cum_values`; 0.0 before ``t_start()``.

    Override reason: the Indexpolice opens no point in payment, and the sum runs in a loop in
    place of a recursion over up to 1 100 months (docs/core.md, "The Indexpolice on the payout
    of the core")
    """
    if t < t_start():                                                # noqa: F821
        return 0.0
    return payout_annuity_cum_values()[t - t_start()]                # noqa: F821


def survivor_be_factor():
    """The step from the table of the annuity role to the best estimate of the second life in
    the survivor's annuity: the item ``annuity_mort_be_factor`` of *param_tariff_type.csv*,
    1.0, the *Rententafel* itself, as :func:`payout_mort_be_factor` takes it for the annuitant
    in payment.

    Override reason: the second life of the survivor's annuity is an annuitant of the
    Indexpolice's Rententafel and steps on the same factor as the annuitant himself
    (docs/core.md, "The benefits after a death in payment", "The survivor's annuity")
    """
    return param("annuity_mort_be_factor")                           # noqa: F821


def survivor_alive_values():
    """The probability that the second life is alive at the start of each month ``t_start()
    ... proj_len()``: ``life2_alive_init()`` at ``t_start()``, then times ``1 -`` the second
    life's monthly rate ``survivor_mort_rate_mth2`` of the month before, a loop; no rate is
    read once it is 0. The rate stands on the Rententafel of the tariff's ``annuity_mort_table``
    at the second life's own sex, year of birth and age, times :func:`survivor_be_factor`."""
    alive = float(life2_alive_init())                                # noqa: F821
    values = [alive]
    for t in range(t_start(), proj_len()):                          # noqa: F821
        if alive != 0.0:
            alive = alive * (1.0 - survivor_mort_rate_mth2(t))       # noqa: F821
        values.append(alive)
    return tuple(values)


def prob_alive2_annuity(t):
    """The probability that the second life is alive at the start of month t, read off
    :func:`survivor_alive_values`; 0 outside ``t_start() .. proj_len()``.

    The second life stands on the annuitant role, the *Rentnerrolle* of the tariff's
    Rententafel, as the insured does in payment: the survivor's annuity is a *Leibrente* on
    the second life, on the same table and the same best-estimate step, not on the death
    table's second decrement order ``mort_rate_mth2``.

    Override reason: the survivor's annuity runs over up to 1 100 months, a loop in place of
    a recursion (docs/core.md, "The Indexpolice on the payout of the core")
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    return survivor_alive_values()[t - t_start()]                    # noqa: F821


def survivor_alive_basis_values(purpose):
    """The first-order probability that the second life is alive at the start of each month
    ``t_start() ... proj_len()`` on the annuity role's table of ``purpose``: as the core's
    ``prob_alive2_basis``, a loop; no rate is read once it is 0."""
    alive = float(life2_alive_init())                                # noqa: F821
    values = [alive]
    for t in range(t_start(), proj_len()):                          # noqa: F821
        if alive != 0.0:
            alive = alive * (1.0 - annuity_mort_rate_mth_of2(        # noqa: F821
                duration_mth(t), annuity_mort_access_basis2("M", purpose),  # noqa: F821
                annuity_mort_access_basis2("F", purpose)))           # noqa: F821
        values.append(alive)
    return tuple(values)


def prob_alive2_basis(t, purpose):
    """The first-order probability that the second life lives at the start of month t, read
    off :func:`survivor_alive_basis_values`; 0 outside ``t_start() .. proj_len()``.

    Override reason: the value of the survivor's annuity runs over up to 1 100 months, a loop
    in place of a recursion (docs/core.md, "The Indexpolice on the payout of the core")
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    return survivor_alive_basis_values(purpose)[t - t_start()]       # noqa: F821


def annuity_outgo(t):
    """The annuity paid in month t: the core's ``claims_annuity(t)``, the guaranteed
    instalment on the annuitants alive, its ``claims_annuity_bonus(t)``, the
    *Überschussrente* (0 on the neutral hook), its ``claims_guarantee(t)``, the instalment
    paid on after a death inside the *Rentengarantiezeit*, and its ``claims_survivor(t)``,
    the *Hinterbliebenenrente*; 0.0 in the accumulation.  The core's ``net_cf`` subtracts it.

    Override reason: the Indexpolice pays its annuity through the payout of the core
    (docs/core.md, "The Indexpolice on the payout of the core")
    """
    if t < payout_t():
        return 0.0
    return (claims_annuity(t) + claims_annuity_bonus(t)              # noqa: F821
            + claims_guarantee(t) + claims_survivor(t))              # noqa: F821


def res_by_account(t):
    """Whether the reserve of month t is the account: the accumulation, before
    :func:`payout_t`.

    Override reason: in the accumulation the *Deckungskapital* of the Indexpolice is its
    account :func:`av_pp` (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    return t < payout_t()


def res_account_pp(t):
    """The account per policy at the start of month t: :func:`av_pp` of the policy year
    month t lies in, the balance at its start, before the year's premium.

    Override reason: the account of the Indexpolice is an annual construction, struck at the
    anniversary (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    return av_pp(duration(t))                                        # noqa: F821


def res_prem_pp(t):
    """The premium credited to the account per policy in the first month of a policy year of
    the accumulation, :func:`prem_to_av_pp`, net of its charges; 0.0 in every other month
    and in the payout.

    Override reason: the guaranteed flows the account finances start from the year's net
    inflow to the account (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    if t >= payout_t() or duration_mth(t) % 12 != 0:                 # noqa: F821
        return 0.0
    return prem_to_av_pp(duration(t))                                # noqa: F821


def guar_maturity_pp():
    """The guarantee at maturity per policy known at the valuation date: the
    *Beitragsgarantie* :func:`guar_floor_pp` at *Rentenbeginn*, ``guar_level`` times the
    premiums paid to then, and the credits locked in before the valuation date,
    :func:`credit_cum_pp` at ``k_start()``; no credit of a year ahead, none being
    guaranteed before it is made.  Where the contract states the guaranteed capital as an
    amount, the core's ``guar_capital_pp()`` above 0: that amount and the
    *Beitragsgarantie* the premiums after the valuation date add."""
    if guar_capital_pp() > 0.0:                                      # noqa: F821
        return (guar_capital_pp()                                    # noqa: F821
                + (guar_floor_pp(acc_len_y()) - guar_floor_pp(k_start())))  # noqa: F821
    return guar_floor_pp(acc_len_y()) + credit_cum_pp(k_start())     # noqa: F821


def res_capital_conv_pp():
    """The guaranteed capital per policy at *Rentenbeginn*: the greater of the core's
    guaranteed capital ``res_guar_capital_pp`` at :func:`payout_t`, the account at the
    valuation date and the inflows rolled at the *Rechnungszins*, and the guarantee at
    maturity :func:`guar_maturity_pp`, as :func:`mat_pp` floors the account."""
    return max(res_guar_capital_pp(payout_t()), guar_maturity_pp())  # noqa: F821


def res_guar_pp_mth(t):
    """The guaranteed annuity a month the reserve stands on: the guaranteed capital
    :func:`res_capital_conv_pp` times the guaranteed *Rentenfaktor* ``rf_guar()`` per
    ``rf_unit``; 0.0 where nothing is annuitised, without reading a factor.

    Override reason: the reserve values the annuity the guaranteed capital buys at the
    guaranteed factor, not the one struck on the capital with its index credits
    (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    if annuitised_share() == 0.0:
        return 0.0
    return res_capital_conv_pp() * rf_guar() / param("rf_unit")           # noqa: F821


def res_payment_pp(t):
    """The guaranteed instalment in advance, the core's ``res_payout_payment_pp(t)``.

    Override reason: in payment the reserve stands on the guaranteed annuity (docs/core.md,
    "The reserve and the Zinszusatzreserve", rule 1)
    """
    return res_payout_payment_pp(t)                                  # noqa: F821


def res_survival_pp(t):
    """What is paid at the end of month t to those in force: the guaranteed instalment in
    arrears, the core's ``res_payout_survival_pp(t)``, and in the last month of the
    accumulation the share of the guaranteed capital not annuitised, ``1 -``
    :func:`annuitised_share`, the *Kapitalabfindung*.

    Override reason: the capital not annuitised is paid at Rentenbeginn to those alive
    (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    value = res_payout_survival_pp(t)                                # noqa: F821
    if t == payout_t() - 1 and annuitised_share() < 1.0:
        value = value + (1.0 - annuitised_share()) * res_capital_conv_pp()
    return value


def res_guar_year_end_pp(t):
    """The guaranteed account per policy at the end of the policy year of month t: the
    core's ``res_guar_capital_pp`` at the next anniversary."""
    return res_guar_capital_pp(12 * (duration(t) + 1))               # noqa: F821


def res_death_pp(t):
    """The value at the end of month t of a death in it: in the accumulation the guaranteed
    account at the end of the year, floored at the *Mindesttodesfallschutz*
    ``death_min_rate x BS``, as :func:`db_pp` floors the account; in payment the core's
    ``res_payout_death_pp(t)``, the rest of the guarantee, the survivor's annuity and the
    refund of the form ``annuity_death_form``.

    Override reason: the death benefit the account finances and the states after a death in
    payment (docs/core.md, "The reserve and the Zinszusatzreserve", rules 1 and 2)
    """
    if t < payout_t():
        return max(res_guar_year_end_pp(t), death_min_rate() * beitragssumme())  # noqa: F821
    return res_payout_death_pp(t)                                    # noqa: F821


def res_mort_mth(t):
    """The first-order death probability of the reserve: in the accumulation the annual
    tariff's ``res_mort_tariff_mth(t)``, the year's deaths at its end, as the account is
    struck per policy year; in payment the core's ``annuity_mort_rate_mth_of`` on the
    accesses of the annuity role in the set of the purpose ``res``, at the policy months of
    month t.

    Override reason: the accumulation is an annual account, the reserve in payment stands on
    the first-order table of the annuity role, split geometrically (docs/core.md, "The
    reserve and the Zinszusatzreserve", rule 1)
    """
    if t < payout_t():
        return res_mort_tariff_mth(t)                                # noqa: F821
    return annuity_mort_rate_mth_of(                                 # noqa: F821
        duration_mth(t), annuity_mort_access_basis("M", "res"),      # noqa: F821
        annuity_mort_access_basis("F", "res"))                       # noqa: F821


def res_lapse_mth(t):
    """The probability of a surrender in month t, the core's ``lapse_rate_mth(t)``: 0 in the
    last policy year of the accumulation and in the payout, where the factor is 0.

    Override reason: the comparison of the Zinszusatzreserve takes the surrender of the
    accumulation (docs/core.md, "The reserve and the Zinszusatzreserve", rule 3)
    """
    return lapse_rate_mth(t)                                         # noqa: F821


def res_surr_pp(t):
    """The guaranteed *Rückkaufswert* per surrender in month t: the guaranteed account at the
    end of the policy year less the *Stornoabzug* where the point carries it; 0.0 in the
    payout.

    Override reason: the surrender value without the index credits is the guaranteed value
    of a surrender (docs/core.md, "The reserve and the Zinszusatzreserve", rule 3)
    """
    if t >= payout_t():
        return 0.0
    base = res_guar_year_end_pp(t)
    return base - param("stornoabzug_rate") * surr_charge_on() * base    # noqa: F821


# --- expenses and the cash flow statement ------------------------------------

def exp_acq_pp(t):
    """The insurer's acquisition expense per policy: 2.5 % of ``BS`` at inception **[std]**.

    Incurred **in full at ``t_start()``** and only for a new-business point — an in-force
    point's acquisition expense was paid before the valuation date.  This is the *Zillmer*
    strain: the insurer pays it at once and recovers it through
    :func:`prem_charge_acq_pp` over five years, and setting the expense equal to the charge
    is what makes the strain visible in ``net_cf`` rather than assumed away.

    On a *Makler* point that is not a *Nettotarif* the expense rises by
    :func:`expense_acq_makler_bsum` (15 per mille of ``BS``), the same amount the charge
    adds, so the strain is still set equal to what the charges recover.

    On the sales channel *direkt* (not a *Nettotarif*) the base is
    :func:`expense_acq_base_bsum` (5 per mille) instead of 2.5 %, and the charge is 0: the
    insurer's expense then exceeds what the charges recover, which is the rule's intent.

    On a *Nettotarif* the base is :func:`expense_acq_base_bsum` too, 5 per mille in every
    generation, and the charge is 0 (:func:`charge_acq_base_bsum`), so the same holds there.
    """
    if t != t_start() or not is_new_business():
        return 0.0
    return (expense_acq_base_bsum()
            + expense_acq_makler_bsum()) * beitragssumme()            # noqa: F821


def stamm_factor():
    """The share of a rule that falls once per contract and not per slice: 1.0 on the
    *Stammscheibe* of the contract, 0.0 on every other slice.

    ``is_stamm_slice()`` read as a factor, so that a per-contract expense is multiplied by it
    and the slices that are not the *Stammscheibe* (a *Dynamik*, a *Zuzahlung*, a *Nachversicherung*
    or any other slice) carry none of it. A point of the slice ``stamm`` is 1.0, and no error is
    raised on any point.

    Read by :func:`exp_maint_pp`, the maintenance expense the insurer incurs once per contract,
    docs/core.md, "The contract and its slices", rule 2.
    """
    return 1.0 if is_stamm_slice() else 0.0                          # noqa: F821


def exp_maint_pp(k):
    """Maintenance expense per policy: 36.00 EUR a year inflating at 2.0 % (``expense_infl``).

    *Stückkosten*, ``expense_admin_pp_ann x (1 + expense_infl())^k``, inflated from **issue**
    and not from the valuation date — ``k`` is the elapsed policy years, so an in-force point
    carries the inflation its duration has already accumulated.  It is the **year's**
    amount; :func:`expenses` charges a twelfth of it each month, and the inflation factor
    steps on the anniversary because it compounds in policy years.

    A per-policy cost of the contract, so it falls once per contract: multiplied by
    :func:`stamm_factor`, it is borne by the *Stammscheibe* alone, and a slice that is not the
    *Stammscheibe* (a *Dynamik* increase, a *Zuzahlung*, a *Nachversicherung*) bears none of it.
    On the *Stammscheibe* and on every point of the slice ``stamm`` nothing changes.
    """
    return param("expense_admin_pp_ann") * inflation_factor(12 * k) * stamm_factor()  # noqa: F821


def expenses_maint(t):
    """The insurer's expense per in-force at the start of **month** t, acquisition included.

    ``(exp_acq_pp(t) + exp_maint_pp(duration(t)) / 12) x l(t)``: the core's acquisition term
    keeps its neutral 0, the acquisition expense of the opening month being inside this
    per-policy rate.  The maintenance level is a twelfth of the year's amount rather than a
    monthly amount of its own, so a year of it on a closed cohort is exactly the annual-step
    model's charge; what the finer grid buys is that a policy leaving mid-year bears
    administration only for the months it was there.  No claim expense is modelled: no
    source gives one and it would be immaterial beside a benefit that is the account value.

    An **expense**, not a charge: this is the insurer's own cash going out, and the
    expenses are the only expense line in ``net_cf``.  The deductions from the
    policyholder's account — ``prem_charge_acq_pp``, ``prem_charge_adm_pp``,
    ``av_charge_pp`` — are charges and appear nowhere here.

    Override reason: the acquisition expense and a twelfth of the year's maintenance are one
    per-policy rate on the in-force, products/indexpolice/technical-notes.md:831
    """
    return (exp_acq_pp(t) + exp_maint_pp(duration(t)) / 12.0) * pols_if(t)


# --- the published identities ------------------------------------------------

def check_net_cf_resid(t):
    """The cash flow statement's reconciliation residual in **month** t; zero everywhere.

    ``net_cf(t) - [ premiums(t) - claims(t) - expenses(t) ]``, with ``claims(t)`` the
    kind-less total.  :func:`net_cf` names the three kinds one by one while this identity
    takes the total, so the two agree only if the ``claims(t, kind)`` dispatch and the cash
    flow statement carry the **same** list of kinds.

    What it catches is therefore a benefit that exists in the model and not in the
    statement — a fourth kind added to :func:`claims` and forgotten in :func:`net_cf` — and,
    read against ``result_cf()``, the pitfall this product invites above all: adding
    ``guar_int``, ``surplus_credit`` or ``index_credit`` into ``net_cf``.  Those are
    movements of the policyholder's account, not the insurer's cash, and any of them
    entering here would leave a residual the size of the credit.

    delib requires this cells of every model in the library: no model's headline number may
    be reconciled only in prose.

    Beside them stand the payments of the core's account movements and further exits: the
    payment of each column of ``payment_columns()`` but ``premiums``, which
    :func:`premiums` carries, is added as ``payment_cf(t, column)``, income positive, as the
    core's ``net_cf`` adds it; with no entry, no term is added.

    In the payout the annuity paid, :func:`annuity_outgo`, is subtracted beside the claims.

    Override reason: the claims enter as the kind-less total of the cells, not kind by kind
    from the frame, products/indexpolice/model.md:405
    """
    rebuilt = premiums(t) - claims(t) - expenses(t)
    if t >= payout_t():
        rebuilt = rebuilt - annuity_outgo(t)
    for column in payment_columns():                                 # noqa: F821
        if column != "premiums":
            rebuilt = rebuilt + payment_cf(t, column)                # noqa: F821
    return net_cf(t) - rebuilt


def check_net_cf_scale(t):
    """The scale of :func:`check_net_cf`'s tolerance in month t: its largest flow, at least 1.

    :func:`check_net_cf` is true when the cash flow statement reconciles in every projected
    month.

    The library-wide form: no argument, one bool over all ``t``;
    :func:`check_net_cf_resid` gives the signed residual of the month that failed.

    Override reason: the statement is checked relative to the month's largest premium, claim
    or expense, products/indexpolice/technical-notes.md:888
    """
    return max(abs(premiums(t)), abs(claims(t)), abs(expenses(t)), 1.0)  # noqa: F821


def check_av_roll_fwd_resid(k):
    """The account roll-forward residual at fund level in policy **year** k; zero everywhere.

    ``av(k + 1) - [ av(k) + prem_to_av(k) - av_charge(k) + guar_int(k) + surplus_credit(k)
    + index_credit(k) - av_released(k) ]``.

    This is the identity the product is most easily got wrong on, because every term is
    struck on a **different population**.  The premium, the charge and the guaranteed
    interest are on the opening in-force, the two credits are on the survivors of both
    decrements, and ``av_released`` carries the balance the exits took with them — at
    ``AFT_GUAR`` for a death or a surrender and at ``AFT_CREDIT`` for a maturity.  Give the
    *Indexjahr* credit to ``pols_if(12k)`` instead of to :func:`pols_surv_year_end` and
    the residual is exactly the credit the leavers should not have had.

    **It is an annual identity and it is stated annually**, one residual per policy year
    rather than one per month: the account of this tariff is defined at anniversaries and
    the *Indexjahr* is settled only at the year end, so a monthly residual for it would
    first have had to invent a monthly account.  That is the error the two-clock split
    exists to make impossible.

    It closes in the final policy year too, where ``av(n)`` is zero and the whole
    balance leaves through the maturity term of :func:`av_released`.

    Where the core's ``account_move_columns()`` names an entry, the year's movements of the
    account, :func:`av_moved`, enter beside the premium; where ``exit_other_columns()``
    names an exit, :func:`av_released` carries the account the further exits take.

    Off the policy year the credits are those that fall inside policy year k,
    :func:`index_credit_year`, each in the month its *Indexjahr* ends and on its survivors.
    """
    if index_year_offset_m() != 0:
        moved = 0.0
        if account_move_columns():                                   # noqa: F821
            moved = av_moved(k)
        return av(k + 1) - (av(k) + prem_to_av(k) + moved - av_charge(k) + guar_int(k)
                            + index_credit_year(k) - av_released(k))
    if account_move_columns():                                       # noqa: F821
        return av(k + 1) - (av(k) + prem_to_av(k) + av_moved(k) - av_charge(k)
                            + guar_int(k) + surplus_credit(k) + index_credit(k)
                            - av_released(k))
    return av(k + 1) - (av(k) + prem_to_av(k) - av_charge(k) + guar_int(k)
                        + surplus_credit(k) + index_credit(k) - av_released(k))


def check_av_roll_fwd():
    """True when the account roll-forward closes in every projected policy year.

    Tolerance is relative to the balance, the account running to five figures while the
    residual should be zero to machine precision.
    """
    return bool(all(abs(check_av_roll_fwd_resid(k)) <= roll_fwd_tol()  # noqa: F821
                    * max(abs(av(k)), 1.0)
                    for k in range(k_start(), acc_len_y())))


def check_pols_roll_fwd_resid(t):
    """The in-force roll-forward residual in **month** t; zero everywhere.

    ``pols_if(t) - pols_next(t) - pols_death(t) - pols_lapse(t) - pols_maturity(t)``.
    The recursion applies the two rates in sequence while the three exits are formed
    separately, so the two agree by algebra when — and only when — every one of them is
    read at the same ``t``.  What it catches is a **misindexed recursion**: rolling forward
    with ``w^m_l(t - 1)`` or ``q^m_d(t + 1)``, or applying the surrender rate to the opening
    in-force instead of to the survivors of death.

    In the last month of the accumulation, ``t = payout_t() - 1``, :func:`pols_next` is zero,
    ``pols_lapse`` is zero and the survivors leave through ``pols_maturity``, so the
    identity closes there as well — and that is the month in which an implementation that
    lets the cohort simply vanish, or that double-counts it as both a lapse and a maturity,
    fails.  In the payout the annuitants die or live on.

    Where the core's ``exit_other_columns()`` names an exit, the further exits of the month,
    ``pols_exit_other(t)``, are a fourth exit.
    """
    if exit_other_columns():                                         # noqa: F821
        return (pols_if(t) - pols_next(t)
                - pols_death(t) - pols_lapse(t) - pols_exit_other(t)  # noqa: F821
                - pols_maturity(t))
    return (pols_if(t) - pols_next(t)
            - pols_death(t) - pols_lapse(t) - pols_maturity(t))


def check_pols_roll_fwd():
    """True when the decrements roll forward **and** close over the whole projection.

    Three conditions, not one: the per-month residual above is zero at every ``t``; the
    three exits summed over the accumulation account for the whole opening cohort,
    ``sum(deaths + surrenders + maturities) == pols_if_init()``; and the deaths summed over
    the payout account for the annuitants of the conversion, :func:`pols_payout_start`, of
    whom nobody lives at the end of the table.  The sums are built by direct summation over
    the exit cells, with no reference to the recursion that produced ``pols_if`` — and they
    are what catches a life that leaves twice or never leaves at all.  The further exits of
    the core's ``exit_other_columns()`` are counted beside the three where the list names
    one.
    """
    ts = range(t_start(), payout_t())
    if exit_other_columns():                                         # noqa: F821
        closure = sum(pols_death(t) + pols_lapse(t) + pols_exit_other(t)  # noqa: F821
                      + pols_maturity(t) for t in ts) - pols_if_init()
    else:
        closure = sum(pols_death(t) + pols_lapse(t) + pols_maturity(t)
                      for t in ts) - pols_if_init()
    payout = (sum(pols_death(t) for t in range(payout_t(), proj_len()))
              - pols_payout_start())
    tol = roll_fwd_tol() * max(pols_if_init(), 1.0)                  # noqa: F821
    return bool(abs(closure) <= tol and abs(payout) <= tol
                and all(abs(check_pols_roll_fwd_resid(t)) <= tol
                        for t in range(t_start(), proj_len())))


def check_surplus_alloc_resid(k):
    """The surplus-allocation residual in policy **year** k; zero everywhere.

    ``opt_budget_pp(k) + surplus_credit_pp(k) - surplus_rate(k) x index_base_pp(k)``.

    **This is the product's whole economics in one line.**  The year's declared surplus is
    either spent on the option package or credited as interest — never both, and never
    neither.  An implementation that credits the declared rate *and* runs the index
    participation has spent one budget twice, and the result looks entirely plausible until
    this residual is taken: it is exactly the surplus that was double-counted.
    """
    return (opt_budget_pp(k) + surplus_credit_pp(k)
            - surplus_rate(k) * index_base_pp(k))


def check_surplus_alloc():
    """True when the declared surplus is allocated exactly once in every *Indexjahr* the
    projection credits, :func:`index_years`."""
    return bool(all(abs(check_surplus_alloc_resid(k)) <= roll_fwd_tol()  # noqa: F821
                    * max(abs(index_base_pp(k)), 1.0)
                    for k in index_years()))


def check_lock_in_resid(k):
    """The *Höchststandsicherung* violation in policy **year** k; zero when the ratchet holds.

    The sum of three one-sided terms, each zero unless it is breached: the fall in
    ``guar_cap_pp`` from ``k`` to ``k + 1``, a negative *Indexgutschrift*, and a negative
    safe-arm credit.  Negative when the lock-in fails, and its size is the size of the
    breach.

    What it must **not** be is a statement about the account balance.  It is the *credits*
    that ratchet, not ``av_pp``: with the reserve charge at or above the guaranteed rate
    the balance falls in a year that credits nothing, which is ordinary and is model point
    13.  Writing this check on ``av_pp`` would make a correct implementation fail and a
    wrong one — one that let a bad *Indexjahr* claw back a credit — pass.

    Where the core's ``account_move_columns()`` names an entry, the year's movements that
    move the guarantee, ``account_move_guar_pp(k)``, are taken from the step of
    ``guar_cap_pp`` first: a rule may lower the guarantee (a withdrawal), and the ratchet
    holds of what the credits and the premiums do, also on a guaranteed capital the contract
    states as an amount.

    Off the policy year the credits are those of the *Indexjahre* whose credit falls inside
    policy year k, :func:`index_years_in`.
    """
    if index_year_offset_m() != 0:
        step = guar_cap_pp(k + 1) - guar_cap_pp(k)
        if account_move_columns():                                   # noqa: F821
            step = step - account_move_guar_pp(k)                    # noqa: F821
        return min(0.0, step) + sum(min(0.0, index_credit_pp(j)) + min(0.0, surplus_credit_pp(j))
                                    for j in index_years_in(k))
    if account_move_columns():                                       # noqa: F821
        return (min(0.0, guar_cap_pp(k + 1) - guar_cap_pp(k)
                    - account_move_guar_pp(k))                       # noqa: F821
                + min(0.0, index_credit_pp(k))
                + min(0.0, surplus_credit_pp(k)))
    return (min(0.0, guar_cap_pp(k + 1) - guar_cap_pp(k))
            + min(0.0, index_credit_pp(k))
            + min(0.0, surplus_credit_pp(k)))


def check_lock_in():
    """True when the guaranteed capital is monotone and no credit is negative."""
    return bool(all(abs(check_lock_in_resid(k)) <= roll_fwd_tol()    # noqa: F821
                    * max(abs(guar_cap_pp(k)), 1.0)
                    for k in range(k_start(), acc_len_y())))


def check_index_credit_resid(k):
    """The payoff-bound violation in policy **year** k; zero when the *Indexrendite* is in range.

    ``0 <= rho(k) <= 12 C(k)`` in the Cap design — the year cannot credit less than nothing
    and cannot credit more than twelve capped months — and ``0 <= rho(k) <= q(k) max(Y(k),
    0)`` in the *Partizipationsquote* design, and ``0 <= rho(k) <= q(k) S_cap(k)`` in the
    ``cap_quote`` design, where ``S_cap(k)`` is the Cap sum of :func:`index_credit_upper_of`,
    and ``0 <= rho(k) <= q(k) sum max(r, 0)`` in the ``quote_mth_pos`` design, the bound of
    :func:`index_credit_upper_of`, and ``0 <= rho(k) <= max(f q(k) max(Y(k), 0), r_min)`` in the
    ``quote_min_return`` design, the bound of :func:`index_credit_upper_of`. Returns the sum of the two one-sided breaches, so it is zero when both hold and negative
    otherwise.

    It is the arithmetic guard on the payoff formula itself.  An implementation that floors
    each month at zero stays inside the upper bound and is still wrong, which is why the
    Example B assertions in the product's own test module sit beside this check rather than
    being replaced by it; but one that compounds the capped returns, or that applies the
    Cap to the annual return instead of the monthly one, or that forgets the floor
    altogether, breaks a bound here.

    In the Cap design of the *Indexjahr* begun at the valuation date the bound is the
    elapsed months' :func:`index_ytd_return_init` and a Cap for each month to come, the
    months before the valuation date being given, not capped by the model.

    Where the account follows two indices (:func:`index_parts`) the bound is the bound of
    each index weighted by its share, as the rate is.
    """
    parts = index_parts(k)
    if len(parts) == 1:
        upper = index_credit_upper_of(parts[0][0], k)
    else:
        upper = sum(share * index_credit_upper_of(key, k) for key, share in parts)
    return (min(0.0, index_credit_rate(k))
            + min(0.0, upper - index_credit_rate(k)))


def index_credit_upper_of(key, k):
    """The upper bound of the *Indexrendite* of the index ``key`` in policy year k, which
    :func:`check_index_credit_resid` holds the rate to: ``q(k) max(Y(k), 0)`` in the
    *Partizipationsquote* design, twelve Caps in the Cap design, in the *Indexjahr* begun
    the return so far and a Cap for each open month; off the policy year a Cap for each
    month of :func:`index_months_open`. Every value is converted by the currency factor
    :func:`fx_adjusted`, so the bound is the converted one, the same as the rate's.

    In the ``cap_quote`` design it is ``max(q(k) x cap_sum, 0)``, the Cap sum of the Cap
    design: twelve Caps, ``12 C(k)``, on the policy year; in the *Indexjahr* begun at the
    valuation date the return so far plus a Cap for each open month; off the policy year a
    Cap for each month of :func:`index_months_open`, as in the Cap design.

    In the ``quote_min_return`` design it is ``max(f q(k) max(Y(k), 0), r_min)``, the rate's form
    of :func:`index_credit_rate_of` with the year's return floored at zero, so the minimum
    return is the bound where the year does not reach it.

    In the ``quote_mth_pos`` design it is ``q(k)`` times the sum of ``max(r, 0)`` over the
    months of :func:`index_months_open`, plus, in the *Indexjahr* begun at the valuation
    date, ``max(index_ytd_return_init(), 0)`` as it stands: :func:`index_sum_pos_of` takes
    that return unweighted, so the bound is the bound of the rate it holds to."""
    if payoff_form() == "quote":
        return fx_adjusted(index_quote_of(key, k) * max(index_return_year_of(key, k), 0.0))
    if payoff_form() == "quote_min_return":
        return fx_adjusted(max(param("quote_min_return_factor") * index_quote_of(key, k)
                               * max(index_return_year_of(key, k), 0.0),
                               param("quote_min_return_rate")))           # noqa: F821
    if payoff_form() == "cap_quote":
        caps = len(index_months_open(k)) * index_cap_of(key, k)
        if index_year_begun(k):
            caps = index_ytd_return_init() + caps
        return fx_adjusted(max(index_quote_of(key, k) * caps, 0.0))
    if payoff_form() == "quote_mth_pos":
        upper = index_quote_of(key, k) * sum(max(index_return_of(key, k, m), 0.0)
                                             for m in index_months_open(k))
        if index_year_begun(k):
            upper = upper + max(index_ytd_return_init(), 0.0)
        return fx_adjusted(upper)
    if index_year_offset_m() != 0:
        caps = len(index_months_open(k)) * index_cap_of(key, k)
        if index_year_begun(k):
            return fx_adjusted(index_ytd_return_init() + caps)
        return fx_adjusted(caps)
    if index_year_begun(k):
        return fx_adjusted(index_ytd_return_init()
                           + len(index_months_open(k)) * index_cap_of(key, k))
    return fx_adjusted(12.0 * index_cap_of(key, k))


def check_index_credit():
    """True when the *Indexrendite* is inside its contractual bounds in every *Indexjahr* the
    projection credits, :func:`index_years`."""
    return bool(all(abs(check_index_credit_resid(k)) <= roll_fwd_tol()  # noqa: F821
                    for k in index_years()))


# --- the result table --------------------------------------------------------

def res_guar_pp(t):
    """The prospective value per policy at the start of month t of the guarantee at
    maturity, :func:`guar_maturity_pp`, owed at *Rentenbeginn*: the core's
    ``res_endowment_values(payout_t())`` at month t, the reserve's bases, the *Rechnungszins*
    and the first-order death probability alone; 0.0 from *Rentenbeginn* on, outside the
    frame and where the guarantee is 0, without reading the interest."""
    if t < t_start() or t >= payout_t():                             # noqa: F821
        return 0.0
    guarantee = guar_maturity_pp()
    if guarantee == 0.0:
        return 0.0
    return guarantee * res_endowment_values(payout_t())[t - t_start()]   # noqa: F821


def res_guar(t):
    """The prospective value of the guarantee at maturity at month t, the reference of the
    *Zinszusatzreserve*: :func:`res_guar_pp` times the count of the reserve
    ``res_pols(t)``, 0.0 without reading the count where it is 0.0 per policy.

    A result column of the schema of the result tables, of this product class alone.
    """
    value = res_guar_pp(t)
    if value == 0.0:
        return 0.0
    return value * res_pols(t)                                       # noqa: F821


def result_cf_columns():
    """The columns of :func:`result_cf`, ``(label, cell)`` pairs in their order.

    The frame is the table of **monthly** cash flows, indexed by the 0-based policy month t.

    The frame runs ``t = t_start() ... proj_len() - 1``, contiguous, and stops: month
    ``proj_len() - 1`` is the last month of the last policy year and ends at
    *Rentenbeginn*, where the capital falls due as ``claims_maturity``.

    ``pols_if`` is the start-of-month count and the weight on every cash flow of the same
    row, so the first row's value is ``pols_if_init()`` exactly.  ``premiums``,
    ``claims_death``, ``claims_lapse``, ``claims_maturity`` and ``expenses`` are the cash
    flow statement and sum to ``net_cf``; ``liability_cf`` is ``net_cf`` outgo-positive,
    published so the sign convention is verifiable in the frame.

    **The account movements are not here.**  ``guar_int``, ``surplus_credit``,
    ``index_credit`` and ``av`` move once a policy year — the *Indexjahr* is settled at its
    end and nowhere inside it — so they live in :func:`result_index` with the rest of the
    annual state.  They are credits to the policyholder's account that reach the insurer's
    cash flow only later, through a benefit, and summing them into ``net_cf`` is a numbered
    pitfall that :func:`check_net_cf` catches.  :func:`result_cf_annual` sums this frame
    into policy years.

    Behind the statement stand the result columns of the schema build, the core's reserve
    ``res_tariff`` and *Zinszusatzreserve* ``zzr`` and the value of the guarantee ``res_guar``,
    on the hooks of the reserve; the core's streams of the payout, ``claims_annuity``, the
    guaranteed instalment on the annuitants alive, and ``claims_guarantee``, the instalment
    paid on after a death inside the *Rentengarantiezeit*, and behind them (phase B) the
    core's ``claims_annuity_bonus``, the *Überschussrente* ``payout_sur_inst_pp(t) *
    pols_payout(t)``, and ``claims_survivor``, the *Hinterbliebenenrente*, each 0.0 where
    its instalment is, the four together :func:`annuity_outgo`, which ``net_cf`` subtracts;
    and ``claims_partial``, ``claims_rider``, ``loan_cf`` and ``bwr_alloc``, each zero in
    every month, since no formula computes it yet, none entering ``net_cf`` or a check.

    Behind them stand ``transfer_in`` and ``transfer_out``, the core's cells of a change of
    provider: each is 0.0 in every month but where an entry of ``account_move_columns()`` or
    ``exit_other_columns()`` pays into it, and then ``column_payment(t, column)``, the payment
    :func:`net_cf` and :func:`check_net_cf_resid` take through ``payment_cf`` (``docs/core.md``,
    "The account movements and the further exits").

    Override reason: no commission column, and liability_cf before net_cf,
    products/indexpolice/technical-notes.md:845-846
    """
    return (
        ("pols_if", pols_if),                                        # noqa: F821
        ("premiums", premiums),                                      # noqa: F821
        ("claims_death", lambda t: claims(t, "DEATH")),              # noqa: F821
        ("claims_lapse", lambda t: claims(t, "LAPSE")),              # noqa: F821
        ("claims_maturity", lambda t: claims(t, "MATURITY")),        # noqa: F821
        ("expenses", expenses),                                      # noqa: F821
        ("liability_cf", liability_cf),                              # noqa: F821
        ("net_cf", net_cf),                                          # noqa: F821
        ("res_tariff", res_tariff),                                  # noqa: F821
        ("zzr", zzr),                                                # noqa: F821
        ("claims_partial", claims_partial),                          # noqa: F821
        ("claims_rider", claims_rider),                              # noqa: F821
        ("loan_cf", loan_cf),                                        # noqa: F821
        ("claims_annuity", claims_annuity),                          # noqa: F821
        ("claims_guarantee", claims_guarantee),                      # noqa: F821
        ("claims_annuity_bonus", claims_annuity_bonus),              # noqa: F821
        ("claims_survivor", claims_survivor),                        # noqa: F821
        ("bwr_alloc", bwr_alloc),                                    # noqa: F821
        ("res_guar", res_guar),                                      # noqa: F821
        ("transfer_in", transfer_in),                                # noqa: F821
        ("transfer_out", transfer_out),                              # noqa: F821
    )


def result_index():
    """The **annual** state behind the monthly cash flows, indexed by the 1-based policy year.

    Everything on this product that happens once a year, on the anniversary: the *Indexjahr*
    — its Cap, the sum of its twelve capped returns, its raw compounded return and the
    *Indexrendite* the credit is struck at — the option budget and the safe-arm credit
    beside it, the three credits at fund level, the account, the *Höchststandsicherung*
    ledger and the guaranteed capital, and the two per-policy amounts an exit is paid.

    Nothing here changed when the grid did: the account and the *Indexjahr* are annual
    constructions weighted at anniversary counts, so this table is row for row the one the
    annual-step model published.  The twelve monthly returns behind ``index_sum`` are now
    readable off the monthly frame through :func:`index_return_mth` and
    :func:`index_return_capped_mth`.
    """
    ks = list(range(k_start(), acc_len_y()))
    return pd.DataFrame(                                             # noqa: F821
        {
            "pols_if": [pols_year_open(k) for k in ks],
            "index_cap": [index_cap(k) for k in ks],
            "index_sum": [index_sum(k) for k in ks],
            "index_return_year": [index_return_year(k) for k in ks],
            "index_credit_rate": [index_credit_rate(k) for k in ks],
            "opt_budget_pp": [opt_budget_pp(k) for k in ks],
            "index_credit_pp": [index_credit_pp(k) for k in ks],
            "surplus_credit_pp": [surplus_credit_pp(k) for k in ks],
            "guar_int": [guar_int(k) for k in ks],
            "surplus_credit": [surplus_credit(k) for k in ks],
            "index_credit": [index_credit(k) for k in ks],
            "av_pp": [av_pp(k) for k in ks],
            "av": [av(k) for k in ks],
            "credit_cum_pp": [credit_cum_pp(k) for k in ks],
            "guar_cap_pp": [guar_cap_pp(k) for k in ks],
            "db_pp": [db_pp(k) for k in ks],
            "cv_pp": [cv_pp(k) for k in ks],
        },
        index=pd.Index([k + 1 for k in ks], name="policy_year"),     # noqa: F821
    )


# ---------------------------------------------------------------------------
# References

data = ("Interface", ("..", "Data"), "auto")

tables = ("Interface", ("..", "CoreTables"), "auto")

point_id = 1


pd = ("Module", "pandas")
