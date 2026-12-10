# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The by-policy projection of the :mod:`~.Riester_DE_S` model.

The Space is parameterized by ``point_id``, so ``Projection[1]`` is an ItemSpace
projecting model point 1::

    >>> Projection[1].result_cf()          # the worked example's anchor cell
    >>> Projection.point_id = 11           # or switch the default

.. rubric:: Two clocks, and the argument of a cells says which

The grid is **monthly** and almost everything the contract and the AltZertG state is
annual, so the model runs on two clocks and a cells' argument names the one it is on.

``t`` counts **projection months** from the 1 January 2027 valuation date, 0-based:
``t = 0`` is the first projected month and ``t = proj_len() - 1`` the last, with
``proj_len() = 12 x proj_len_y()``.  It is the argument of the in force, the three
decrements, the claims, the expenses, the commission and the *Rente* instalments —
everything that happens **on a date**.

``k = proj_year(t) = t // 12`` counts **projection years** and is the argument of the
*Eigenbeitrag*, the Zulage and its ZfA lag, the two charges, the declared rate, both
account balances, the *Beitragsgarantie* accumulator and the conversion.  ``k`` is the
annual-step model's own ``t``, so ``result_cf_annual().loc[k]`` is that model's row ``k``.
The contractual contract year is ``duration_y(k) + 1 = duration_init() + k + 1``, which is
``k + 1`` only on a point projected from its own inception (``duration_init() == 0``);
on the anchor, whose contract has run three years, ``k = 0`` is contract year 4.  The
frame is contiguous and uniform on every
model point, including a point that commutes at *Rentenbeginn* and therefore carries zeros
to the end — a uniform frame is what lets two model points be read side by side, and
truncating a commuted point is a listed pitfall.

The decrements carry the library's two speeds: ``mort_rate(t)``, ``lapse_rate(t)`` and
``transfer_rate(t)`` are the **annual** rates of the year the month falls in, and
``mort_rate_mth``, ``lapse_rate_mth`` and ``transfer_rate_mth`` are the geometric twelfths
the recursion applies, so twelve months compound back to each annual rate exactly and
``pols_if(12k)`` is the annual-step model's ``pols_if(k)`` to the last bit.  Everything the
account does is therefore unchanged: the contribution, the Zulage, the two charges, both
balances, the guarantee accumulator, the capital at *Rentenbeginn*, the *Garantielücke* and
the commutation test are **bit-identical** on all thirteen model points.

**What the finer grid buys is the *Rente* and the split of the exits.**  The
*Rentenfaktor* is quoted in euro a **month** and the AltZertG requires a lifelong monthly
benefit; the annual-step model booked twelve instalments together at the start of each
payout year on that year's opening count, which paid a life that died in the first month of
a year for the whole of it.  ``annuity_month_pp()`` is now paid to whoever
:func:`pols_annuity_pay` says is alive that month, which takes 375,82 € off the anchor's
annuity outgo and 556,84 € off model point 12's, whose *Rentengarantiezeit* is zero.  The
*Rentengarantiezeit* itself becomes ``12m`` guaranteed **instalments**.  And the three
accumulation decrements now **compete month by month** where the annual grid ran them in
sequence at one year end — mortality first on the whole cohort, then surrender, then
transfer on what two decrements had already thinned — which moves 5,62 € off the anchor's
death outgo and 2,64 € off its surrender outgo and puts 8,30 € onto its transfers (at the
former ``mort_be_factor`` 0.80, on the mortality files the model read before its switch to
the table factory), with the survivorship at every anniversary unchanged.

**Two phases in one projection.** ``k_conv() = ret_age - age(0)`` is the
conversion year and ``t_conv() = 12 x k_conv()`` the conversion month. ``is_accum(t)``
holds for ``t < t_conv()`` and ``is_payout(t)`` for
``t >= t_conv()``, with ``is_accum_y(k)`` and ``is_payout_y(k)`` the annual readings. The
accumulation recursions stop at ``k_conv()``; the lifelong annuity
runs from ``t_conv()`` to ``proj_len() - 1``. A model that stops at *Rentenbeginn* has not
modelled the benefit the AltZertG requires.

.. rubric:: Input data

Inputs are **external files**: plain CSVs living in the model folder's parent directory,
``products/riester_rente/``, read at run time rather than stored inside the model. The
model folder therefore holds nothing but formulas — no ``_data/``, no IOSpec, no embedded
values — so a diff of the model shows logic changes only, and an input can be edited or
swapped without rewriting the model. This follows ``annuallife.TradLife_A``; contrast
``basiclife.BasicTerm_S``, which keeps its inputs *inside* the model.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``Riester_DE_S`` folder without its parent's CSVs produces a model that reads and then
fails on first evaluation.

Each table has a filename Reference and a reader Cells, both on
:mod:`~.Riester_DE_S.Data`, reached here through the ``data`` Reference:

=========================  =====================================  ==========================
Reference                  Cells                                  File
=========================  =====================================  ==========================
model_point_file           data.model_point_table()               model_point_table.csv
lapse_file                 data.lapse_table()                     lapse_table.csv
zulage_file                data.zulage_schedule()                 zulage_schedule.csv
income_file                data.income_schedule()                 income_schedule.csv
surplus_file               data.surplus_table()                   surplus_scenario.csv
prem_freq_file             data.prem_freq_table()                 prem_freq_table.csv
param_file                 data.param()                           param_tariff_type.csv
=========================  =====================================  ==========================

No mortality file is read: the death rates come from the core's table factory through the
``tables`` Reference, ``tables.q`` of the two tables the tariff chooses in
*param_tariff_type.csv*, ``mort_table`` = ``dav2008t_proxy`` in the accumulation and
``annuity_mort_table`` = ``dav2004r_proxy`` in the payout, on the insured's own sex; for the
generations 2002 and 2004 the keyed access of *param_table_keys.csv* reads the base table
``dav1994r_proxy`` instead, at the attained age plus the age shift by year of birth of
*param_age_shift.csv*. For the generations 2002, 2004, 2005, 2006 and 2007 the same file
gives the accumulation a keyed access to ``dav1994t_proxy`` (DAV 1994 T) in place of
``dav2008t_proxy``, at age shift 0 and factor 1, so the first-order and the best-estimate
death rates of those generations read the table in force at their conclusion
(decision of the owner, 2026-12-01).

.. rubric:: Naming

Cells names follow lifelib's ``basiclife.BasicTerm_S`` and ``savings.CashValue_SE``
wherever those models have an analogue — ``pols_*`` for policy counts, plural nouns for
cash flows, ``*_rate`` for rates, ``*_pp`` for per-policy amounts, ``claims(t, kind)``
with an uppercase ``kind`` string, ``pols_if_at(t, timing)`` and
``av_total_pp_at(t, timing)`` for the within-year reads, ``prem_to_av_pp`` for the part of
the contribution credited to the account. This model publishes **no** ``av_pp``: delib
spells the *principal* account balance ``av_pp`` and the *verzinsliche Ansammlung* beside
it ``av_sur_pp`` (``RV_DE_S``, the chassis this model inherits the two-balance recursion
from), and the quantity this product's benefits are struck on is neither of them but their
**sum**, so it is named apart as ``av_total_pp``. The technical notes use compact actuarial
symbols instead. The mapping is:

=========================  ==============================  ==========================
Notes symbol               Cells                           Meaning
=========================  ==============================  ==========================
(none)                     model_point()                   The selected model point row
n = omega - x(0)           proj_len_y()                    Number of projected years
12 n                       proj_len()                      Number of projected months
k = t // 12                proj_year(t)                    Projection year of month t
(none)                     is_anniv(t)                     Last month of a projection year
omega                      omega_age()                     Limiting age, table end age
(none)                     prem_due(t)                     Is the contribution due in month t
T                          k_conv()                        The conversion year
12 T                       t_conv()                        The conversion month
x(k)                       age_y(k)                        Attained age in year k
x(t)                       age(t)                          The same, read from a month
d(k)                       duration_y(k)                   Contract years done at start k
d(t)                       duration(t)                     The same, read from a month
(none)                     duration_mth(t)                 Contract months done
12 d(0)                    clock_offset_mth()              Contract months done at t = 0
(none)                     issue_year()                    Year of issue, model point
(none)                     policy_year(t)                  Contractual 1-based label
d(k) + 1                   policy_year_y(k)                The same, in projection year k
tau(k)                     calendar_year_y(k)              Calendar year of year k
tau(t)                     calendar_year(t)                The same, read from a month
(phase)                    is_accum(t), is_payout(t)       Accumulation / payout flag
(phase)                    is_accum_y(k), is_payout_y(k)   The same, on the annual clock
l(t)                       pols_if(t)                      In force at the START of month t
l(0)                       pols_if_init()                  Opening policy count
l(t)(1-q), l(t+1)          pols_if_at(t, timing)           BEF_DECR / AFT_DEATH / AFT_DECR
q(t)                       mort_rate(t)                    ANNUAL death rate of the year
q_mth(t)                   mort_rate_mth(t)                Its geometric twelfth
(table)                    mort_rate_at_age(x)             Accumulation table rate at x
g                          birth_year()                    Year of birth, model point
q(s, x)                    annuity_mort_rate(s, x)         Generational annuitant rate
w(t)                       lapse_rate(t)                   ANNUAL surrender rate
(gate)                     lapse_factor(t)                 0 from t_conv()
w_mth(t)                   lapse_rate_mth(t)               Its geometric twelfth
theta(t)                   transfer_rate(t)                ANNUAL Anbieterwechsel rate
theta_mth(t)               transfer_rate_mth(t)            Its geometric twelfth
(none)                     pols_death(t)                   Expected deaths in month t
(none)                     pols_lapse(t)                   Expected surrenders in month t
(none)                     pols_transfer(t)                Expected transfers out in month t
l(T)                       pols_conv()                     Policies reaching Rentenbeginn
(none)                     pols_annuity_pay(t)             Paid: alive plus guarantee
Y(k)                       income_ref(k)                   Previous year's earnings
Z*(k)                      zulage_entitlement_pp(k)        Full Sec. 84/85 entitlement
Zhat(k)                    zulage_granted_pp(k)            After the Sec. 86 Kuerzung
Z(k)                       zulage_pp(k)                    Zulage CREDITED in year k
(none)                     zulage_cum_pp(k)                Cumulative Zulagen credited
M(k)                       mindesteigenbeitrag_pp(k)       The Sec. 86 minimum
(none)                     eigenbeitrag_sched_pp(k)        Agreed, without the state
(none)                     prem_back_paid_pp(k)            Back payment of year k, 0.0
E(k)                       eigenbeitrag_pp(k)              Own contribution, before phi
(none)                     contrib_extra_paid_pp(k)        Unsubsidised contribution paid
E(k) phi                   eigenbeitrag_paid_pp(k)         Own contribution, as paid
phi                        prem_freq_load_mth(12 k)        Ratenzuschlag multiplier
C(k)                       contrib_total_pp(k)             Total contribution received
K_a(k)                     acq_charge_pp(k)                Acquisition charge
K_v(k)                     admin_charge_pp(k)              Administration charge
S(k)                       prem_to_av_pp(k)                Sparbeitrag; MAY BE NEGATIVE
D(k)                       dk_pp(k)                        Deckungskapital
U(k)                       surplus_acct_pp(k)              Ueberschussguthaben
A(k) = D(k) + U(k)         av_total_pp(k)                  Account value per policy; D + U
A(k), A(k)+S(k), A(k+1)    av_total_pp_at(k, timing)       BEF_PREM / AFT_PREM / AFT_INT
A(k) l(12k)                av_total_at(k, timing)          The same, aggregated
i                          int_rate(purpose)               Guaranteed rate
j(k)                       decl_rate(k)                    Declared rate; INCLUDES i
i (D+S)                    int_guar_pp(k)                  Guaranteed interest
(j-i)(D+S) + j U           int_surplus_pp(k)               Declared surplus above it
(none)                     int_credited_pp(k)              Their sum
G(k)                       guar_pp(k)                      Beitragsgarantie accumulator
kappa(k)                   guar_carve_out_pp(k)            Biometric carve-out, 20 % cap
(none)                     garantieluecke_pp(k)            Running shortfall; DIAGNOSTIC
(none)                     pool_gefoerdert_pp(k)           Cumulative subsidised contribs
(none)                     pool_ungefoerdert_pp(k)         Cumulative unsubsidised ones
(none)                     slueb_pp()                      Schlussueberschussanteil
(none)                     bewres_pp()                     Bewertungsreserven share
(none)                     account_conv_pp()               Account at Rentenbeginn
V                          capital_conv_pp()               Conversion capital
Lambda                     garantieluecke_conv_pp()        Garantieluecke the insurer funds
a-double-dot               ann_factor()                    First-order annuity value
R_c                        rentenfaktor_curr()             Current Rentenfaktor, rf_curr()
R_g                        rf_guar()                       Guaranteed Rentenfaktor
R                          rentenfaktor_applied()          rf_applied() by rf_form
(none)                     annuity_month_pp()              Monthly instalment per policy
(none)                     is_kleinbetrag()                The commutation test
(none)                     bonus_capital_ret_pp()          Bonus reserve at Rentenbeginn
(none)                     teilkapital_pp()                Teilkapitalauszahlung
(none)                     annuity_capital_pp()            Capital left to annuitise
(none)                     commutation_pp()                Kleinbetragsrenten-Abfindung
a(k)                       annuity_pp(k)                   Annual annuity, 12 instalments
(none)                     db_pp(k)                        Death benefit, gross
(none)                     cv_pp(k)                        Rueckkaufswert, gross
(none)                     transfer_value_pp(k)            Anbieterwechsel transfer value
(none)                     exit_charge_pp(t)               Stornoabzug + transfer charge
(none)                     prem_inst_pp(t)                 Contribution due per policy
(none)                     premiums(t)                     Eigenbeitrag income
(none)                     zulagen(t)                      Zulage income, SEPARATE column
(none)                     int_credited(k)                 Interest credited, REPORTED
(none)                     claim_kinds()                   The six kinds of claims
(none)                     benefit_death_pp(t)             db_pp(proj_year(t))
(none)                     benefit_lapse_pp(t)             cv_pp(proj_year(t))
(none)                     claims_other(t, kind)           TRANSFER, LUMPSUM, ...
(none)                     claims(t, kind)                 Benefit outgo by kind
(none)                     expenses_acq(t)                 Acquisition at issue
(none)                     expenses_maint(t)               Maintenance + annuity expense
(gate)                     stamm_factor()                  1 on the Stammscheibe, else 0
(none)                     expenses_claim(t)               Per death, surrender, transfer
(none)                     expenses(t)                     Expense outgo
(none)                     comm_init_rate()                comm_acq_bsum_once
(none)                     comm_renew(t)                   Renewal on the contributions
(none)                     commissions(t)                  Commission outgo
(none)                     income_other(t)                 zulagen(t), in net_cf
net_cf(t)                  net_cf(t)                       Net cash flow, income positive
liability_cf(t)            liability_cf(t)                 The same stream, outgo positive
=========================  ==============================  ==========================

Six names needed care.

``Z*(t)``, ``Zhat(t)`` and ``Z(t)`` are three different quantities and the product turns
on the difference. :func:`zulage_entitlement_pp` is the full § 84/85 entitlement of
contribution year ``k``; :func:`zulage_granted_pp` is that entitlement after the § 86
**proportional** Kürzung, which reduces the subsidy in the ratio of the contribution paid
to the *Mindesteigenbeitrag* rather than withdrawing it; and :func:`zulage_pp` is the cash
**credited** in year ``k``, which the ZfA pays one year in arrear, so it is
``zulage_granted_pp(k - 1)``. Those are **two different lags** — the entitlement looks
back one *calendar* year for income, the cash one *projection* year — and collapsing them
into one is the first listed pitfall. Both are **annual** lags and the monthly grid does not
touch them: the ZfA determines an entitlement per contribution year and pays the provider
once in the following one, which is why :func:`zulagen` is non-zero in one month of twelve.
Note also that ``zulage_pp(k_conv())`` is **not**
zero: the final contribution year's Zulage lands in the conversion year and must be
credited, guaranteed and converted before the guarantee is tested.

``C(k)`` in the notes is the contribution *credited*; :func:`contrib_total_pp` here is the
cash actually **received**, ``eigenbeitrag_paid_pp(k) + zulage_pp(k) + contrib_extra_pp``,
and the *Ratenzuschlag* it carries is deducted back out inside :func:`admin_charge_pp`,
whose percentage base is the **unloaded** ``E + Z + extra``. The notes write ``S = C - K_a
- K_v`` with an unloaded ``C`` and a ``K_v`` that already carries ``E(phi - 1)``, which
deducts the loading twice. The arrangement here deducts it exactly once, which is what
makes :func:`prem_to_av_pp`, :func:`guar_pp` and every benefit **invariant to the payment
frequency** while :func:`premiums` rises by ``E(k)(phi - 1)`` — the property the notes'
pitfall 11 asserts.  It is also why the contribution keeps the **annual** grid on a monthly
frame: φ prices a fractionated mode by loading the amount rather than by moving the
contribution year, so :func:`prem_due` puts the whole year's contribution in the first month
of a projection year whatever ``prem_freq`` says, and a model that both split the cash into
instalments *and* kept φ would charge for the deferral twice.

``S(k)`` **may be negative**, and that is the point of model point 10. The acquisition
charge runs for its five contract years whether or not contributions are paid, so on a
*beitragsfrei* contract the *Sparbeitrag* is negative and the *Deckungskapital* falls.

``D`` and ``U`` are **guarantee accounting, not two investment strategies.** The whole
account grows at the declared ``j(t)``; ``D`` is carved out of it as the part the
*Rechnungszins* guarantees, and ``U`` is the *verzinsliche Ansammlung* of the excess. The
German arithmetic error this prevents is adding the declared *laufende Verzinsung* **to**
the *Rechnungszins*: ``j`` already includes ``i``.

``G(k)`` is an accumulator of **contributions**, never of interest, and it is compared
with the account **exactly once**, at ``k_conv()``. :func:`garantieluecke_pp` is published
at every ``k`` because it is positive in the early durations of any charged contract and a
reader should see that, but it is a **diagnostic**: :func:`db_pp`, :func:`cv_pp` and
:func:`transfer_value_pp` are *not* floored at it, and flooring them is a listed pitfall.

``pols_annuity_pay(t)`` is the whole of the *Rentengarantiezeit*: the core's count in payment
plus its run-off of the guarantee, the policies whose annuitant has died inside the
``guarantee_period_m`` months, because payments continue to beneficiaries; afterwards it is
paid on the survivors. The guarantee period changes **who is paid**, never **how much**, so
:func:`annuity_pp` does not read it — and what is paid is the core's instalment of the
payout, :func:`annuity_month_pp` a month on the neutral rhythm, :func:`annuity_pp` being the
annual reporting figure it sums to.

.. rubric:: The Zulage is a contribution, not a benefit

It is paid by the *Zentrale Zulagenstelle für Altersvermögen* to the **provider**, credited
to the contract, counted in the *Beitragsgarantie*, invested, and taxed at the end like
any other contribution. It never reaches the saver's bank account. So :func:`zulagen` is a
positive income column of :func:`result_cf`, published **beside** :func:`premiums` and
never folded into it: the separation is the single most important reporting decision in
this model, because a statement that folds the two cannot answer the one question the
product is about. The § 10a *Sonderausgabenabzug* and the *Günstigerprüfung* top-up are
**not** modelled and have no cells, because they are a personal tax matter between the
saver and the tax office and never touch the contract.

.. rubric:: Benefits are gross of the Rückzahlungsbetrag

On a *Kündigung* the provider withholds every Zulage credited and every § 10a relief
granted and remits them to the ZfA. That is a **tax collection, not a reduction in the
insurer's obligation**, so :func:`cv_pp` and :func:`db_pp` are published gross and netting
the *Rückzahlungsbetrag* out of them would understate the outgo. :func:`zulage_cum_pp`
publishes the reclaimable Zulage limb as a diagnostic; the § 10a limb depends on the
saver's marginal rate and cannot be computed from contract data at all, so no cells
attempts it.

.. rubric:: Sign convention

:func:`net_cf` is **income positive** — contributions and Zulagen in, benefits, expenses
and commission out — which is the notes' own orientation and the library-wide sign.
:func:`liability_cf` publishes the same stream outgo-positive, ``liability_cf(t) =
-net_cf(t)`` exactly, so a Solvency II best estimate is ``sum v(t) liability_cf(t)`` over
whatever discount curve the valuation layer supplies. Both are columns of
:func:`result_cf`, so the identity is verifiable in the frame rather than only in prose.

``int_credited`` is **reported, not summed into** ``net_cf``: it is money moving inside the
account, not across the insurer's boundary. On the monthly grid it is not a column of
:func:`result_cf` at all — it moves once a *Versicherungsjahr*, like the two balances it
moves between, so it lives in :func:`result_acct` with them.

.. rubric:: What is deliberately not here

No unit-linked fund and no rebalancing algorithm — that chassis is
``products/fondsgebundene_rentenversicherung/``. No *Auszahlungsplan mit Restverrentung*.
No Wohn-Riester in either limb: no *Eigenheimbetrag* withdrawal decrement, no certified
*Darlehen*, no *Wohnförderkonto*, the last because it is a notional tax-bookkeeping account
carrying no cash flow at all. No *Berufsunfähigkeits-Zusatzversicherung* liability — only
the guarantee carve-out its premium creates. No division of the account in a
*Versorgungsausgleich*, which is an agreed withdrawal of kind ``versorgungsausgleich`` booked
out of the account, not a split into the other spouse's contract; no surplus in payment,
no policyholder tax of any kind, and no apportionment of investment return between
the subsidised and unsubsidised contribution pools, which a real *Leistungsmitteilung*
must perform. And no *Beitragsfreistellung* **decrement**: it is the dominant exit in the
real German book and it is represented here as a per-model-point switch (``bfs_year``),
because a paid-up policy and a premium-paying one have different account values and
different guarantee accumulators from the moment they diverge, and a scalar
single-model-point projection cannot carry two of each without doubling every recursion.
Model point 10 shows the mechanic on one policy; a book projection needs the cohort split.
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
# === the model point


def beitragssumme():
    """The *Beitragssumme* fixed at conclusion, in euros.

    The base of the acquisition charge and of the initial commission, and nothing else.
    On the ``mindest`` contribution form it is a contractual figure rather than the sum
    the projection actually collects, because the § 86 minimum moves with income.

    Override reason: the *Beitragssumme* is a contractual figure of the model point, not a
    premium times the years, products/riester_rente/technical-notes.md:188
    """
    return float(model_point()["beitragssumme"])


def contrib_form():
    """The contribution form: ``mindest`` or ``fixed``.

    ``mindest`` recomputes the § 86 *Mindesteigenbeitrag* every year from the previous
    calendar year's earnings, so the contribution rises with income and steps down when a
    *Kinderzulage* stops.  ``fixed`` is a level contractual contribution, which is what a
    *mittelbar* eligible spouse paying the 60 € *Sockelbeitrag* has, and what a saver
    contributing at the § 10a ceiling has.
    """
    v = model_point()["contrib_form"]
    if v not in ("mindest", "fixed"):
        raise ValueError("invalid contrib_form")
    return v


def contrib_fixed_pp():
    """The level own contribution under the ``fixed`` form, per policy per year; 0 otherwise."""
    return float(model_point()["contrib_fixed_pp"])


def contrib_ratio():
    """The fraction of the *Mindesteigenbeitrag* actually paid, on the ``mindest`` form.

    1.00 pays the minimum in full and draws the full Zulagen.  Below 1.00 the § 86 Kürzung
    reduces the **subsidy** in the same proportion — it is not a lapse, not a premium
    holiday and not a cliff edge.  Model point 7 sits at 0.50 and draws exactly half.
    """
    return float(model_point()["contrib_ratio"])


def contrib_extra_pp():
    """Unsubsidised contribution above the § 10a ceiling, per policy per year.

    It enters the account **and** the *Beitragsgarantie*, because the guarantee is on the
    *Altersvorsorgebeiträge* paid in and does not distinguish the pools, but it draws no
    Zulage and it does not enlarge the entitlement.  A single Riester contract can
    therefore carry two tax regimes at once, which is why
    :func:`pool_gefoerdert_pp` and :func:`pool_ungefoerdert_pp` are tracked separately.
    """
    return float(model_point()["contrib_extra_pp"])


def rider_prem_pp():
    """Contribution applied to a biometric rider, per policy per year.

    **Not a cash flow of this model.**  The rider's own liability lives in
    ``products/berufsunfaehigkeit/``; what it does here is create the guarantee carve-out
    of :func:`guar_carve_out_pp`, capped at 20 % of total contributions, which is the
    reason a Riester contract can carry a *Berufsunfähigkeits-Zusatzversicherung* without
    the *Beitragsgarantie* having to reproduce its premiums.
    """
    return float(model_point()["rider_prem_pp"])


def income_id():
    """The key into *income_schedule.csv* naming this policy's earnings path."""
    return model_point()["income_id"]


def income_init():
    """Contribution-liable earnings in the calendar year **before** the projection starts.

    The reference income for ``t = 0``, because the § 86 base is the *previous* year's
    earnings.  Zero for a *mittelbar zulageberechtigt* spouse, whose *Mindesteigenbeitrag*
    is then the 60 € *Sockelbeitrag* floor.
    """
    return float(model_point()["income_init"])


def zulage_id():
    """The key into *zulage_schedule.csv* naming this policy's entitlement drivers."""
    return model_point()["zulage_id"]


def zulage_init_pp():
    """The Zulage credited in period ``t = 0``, earned in the contribution year before it.

    This column exists **only** because the ZfA pays in arrear, so an in-force point opens
    owing one Zulage.  On model point 6 it carries the once-in-a-lifetime 200 €
    *Berufseinsteiger-Bonus* alongside the *Grundzulage*; on a point projected from its own
    inception it is zero, because there is no earlier contribution year.
    """
    return float(model_point()["zulage_init_pp"])


def bfs_year():
    """The period index ``t`` from which contributions stop (*Beitragsfreistellung*).

    A **0-based point on the projection's own time axis**, so it is compared directly with
    ``t``; the sentinel for a contract that never goes paid-up is ``-1``, because ``0`` is
    now the first projected period and would mean "paid-up from the outset".

    A **state change, not a termination**: ``pols_if`` is continuous across it, the account
    keeps rolling, the guarantee accumulator freezes once the last Zulage has landed, and
    the acquisition charge keeps biting for its five contract years — which is what drives
    :func:`prem_to_av_pp` negative on model point 10.

    The model point carries the *Beitragsfreistellung* as its first paid-up contract month,
    the core's :func:`pup_m`, counted from 1 from inception with 0 for never.  Its month of
    the frame is the core's ``event_t(pup_m())``, on this clock ``pup_m() - 1 -
    clock_offset_mth()``, and the index is the projection year it lies in,
    ``event_t(pup_m()) // 12``, and ``-1`` for 0 (``event_is_set``): a month inside a
    projection year is rounded down to the start of that year, and a month before the start
    of the frame, which this axis cannot hold, gives 0, paid-up from the outset.
    """
    m = pup_m()
    if not event_is_set(m):                                          # noqa: F821
        return -1
    return max(0, event_t(m) // 12)                                  # noqa: F821


def pup_start_mth():
    """The first paid-up month of the *Beitragsfreistellung*, at ``t = 12 x bfs_year()``.

    The contributions stop from the start of projection year ``bfs_year()``, the completed
    contract months ``clock_offset_mth() + 12 x bfs_year()``; -1 where ``bfs_year()`` is -1,
    never.  The core's state of a month, ``prem_status_mth``, reads it, and the
    contribution cells ask it through the core's ``prem_flow_share_y(k)``, which reads
    ``prem_flows`` of the months of the year.

    Override reason: the contributions stop from the start of the projection year of the
    election, products/riester_rente/technical-notes.md:199
    """
    return clock_offset_mth() + 12 * bfs_year() if bfs_year() >= 0 else -1


def reinstate_start_mth():
    """The completed policy months from which a premium-free contract pays premium again
    (*Wiederinkraftsetzung*): ``reinstate_m() - 1``, the month of the agreed reinstatement
    counted from 1, where :func:`event_acts` of :func:`reinstate_m` holds; -1, never.

    The core's :func:`prem_status_mth` turns a ``paid_up`` contract ``paying`` from this month
    on, where it lies after :func:`prem_free_start_mth` and not before the valuation month.
    Nothing is paid back for the premium-free time: the account and the *Beitragsgarantie*
    lack the contributions of those years and the benefit follows them. From the first
    projection year whose first month lies in or after the reinstatement month the
    *Eigenbeitrag* and the unsubsidised contribution flow again, the Zulage follows the
    *Eigenbeitrag* with its lag, and the guarantee grows again with the contributions.

    A reinstatement that does not fall on a policy anniversary lets the share of the year's
    instalments due from its month on flow in its own year (:func:`prem_flow_share_y`), as the
    owner decided on 2026-12-02; the share is the core's, which takes the instalments due in
    the months of the year, so an annual payer's year follows its due month.

    Override reason: the agreed reinstatement of the model point, column ``reinstate_m``,
    products/riester_rente/technical-notes.md, "The agreed reinstatement"
    """
    if event_acts(reinstate_m()):                                    # noqa: F821
        return reinstate_m() - 1                                     # noqa: F821
    return -1


def prem_flows(t):
    """Whether the contribution that falls due in month t flows: in the state ``paying``, for a
    single premium, and in the state ``waiver``.

    The *Beitragsbefreiung* of a Riester contract is paid by the biometric rider: the
    contribution keeps falling due and is credited as an *Eigenbeitrag* paid, so the
    *Mindesteigenbeitrag* is met and the *Zulage* runs on; the rider's own liability lies
    outside this model, as :func:`rider_prem_pp` says.  Every other state is the core's.

    Override reason: in the waiver the insurer pays the contribution, so it flows and the
    Zulage runs on, as the waiver of BU and Pflege lets the premium flow, docs/core.md ("The
    riders", "Who books the riders")
    """
    return (prem_form() == "single"                                  # noqa: F821
            or prem_status_mth(t) in ("paying", "waiver"))           # noqa: F821


def guar_pp_init():
    """G(0): the *Beitragsgarantie* accumulator per policy at the valuation date.

    The *Altersvorsorgebeiträge* credited before the projection opens — the saver's own
    contributions and the Zulagen actually credited, not the entitlements earned.  On the
    anchor it is **above** the account, so the cell opens with a positive
    :func:`garantieluecke_pp`, which is the normal state of a charged contract in its early
    durations and affects no benefit.
    """
    return float(model_point()["guar_pp_init"])


def teilkapital_share():
    """The elected *Teilkapitalauszahlung*, as a share of the conversion capital.

    Zero to the statutory 0.30.  A lump sum above the cap would be *schädliche Verwendung*
    of the excess; the model does not police the cap, it takes the elected share as a
    contract term and the model point table stays inside it.  There is **no** lump sum on a
    commuted contract: a *Kleinbetragsrenten-Abfindung* is the whole capital in one payment.
    """
    return float(model_point()["teilkapital_share"])


def annuitised_share():
    """The share of the conversion capital converted into the annuity at *Rentenbeginn*,
    ``1 - teilkapital_share()``, the capital less the elected *Teilkapitalauszahlung*; 1 on a
    point in payment at the valuation date, whose stated annuity is the one paid.

    One fact in two columns: ``teilkapital_share`` leads, and ``annuitize_share`` is read by
    no formula.  The core's instalments :func:`payout_guar_inst_pp` and
    :func:`payout_sur_inst_pp` take this share of the annuity a month the whole capital buys.

    Override reason: the capital choice of Riester is its class column teilkapital_share,
    which leads (docs/core.md, "The payout phase")
    """
    if is_payout_init():                                             # noqa: F821
        return 1.0
    return 1.0 - teilkapital_share()


# === the time axis and the two phases


def horizon_age():
    """The attained age at which the projection ends: ``omega_age()``.

    The lifelong annuity runs to the limiting age, so ``proj_len_y() = omega_age() -
    age(0)``; ``k = 0 ... proj_len_y() - 1`` indexes exactly the rows the annual-step model
    this replaced projected, which is what makes the two comparable row by row.

    Override reason: the annuity is lifelong, so the projection runs from the valuation date to
    ``omega_age()``, products/riester_rente/technical-notes.md:69
    """
    return omega_age()


def horizon_rest_mth():
    """The months of a policy year begun at which the frame ends: 0.

    Override reason: the horizon is an age, reached on a policy anniversary, not the policy
    term, so no months of a year begun follow it, docs/core.md
    """
    return 0


def prem_due(t):
    """True in the month the year's contribution falls due.

    ``t % 12 == 0``, the first month of a projection year, while the contract accumulates,
    ``t < t_conv()``: the last contribution year is ``k_conv() - 1``.  This cell is the only
    source of a zero for the end of the contribution term: :func:`eigenbeitrag_sched_pp`,
    :func:`eigenbeitrag_pp`, :func:`mindesteigenbeitrag_pp` and the unsubsidised contribution
    :func:`contrib_extra_paid_pp` read it at ``12 k``, the first month of their year, and
    none tests *Rentenbeginn* itself.  It asks no state of the contribution: the state of
    the months of a year reaches the contribution through the core's
    ``prem_flow_share_y(k)``, which those cells multiply in.  A
    *Beitragsfreistellung* (``bfs_year``) is no end of the term and stays in those cells.

    The *Eigenbeitrag*, the unsubsidised contribution and the ZfA's Zulage payment are all
    **annual** events and all fall in the first month of a projection year.  The
    *Ratenzuschlag* is why a fractionated payment mode needs no finer grid than this: a
    German tariff prices monthly or quarterly payment by **loading the amount** through
    :func:`prem_freq_load`, not by moving the contribution year, and the account the
    contribution is credited to is struck per year.  The Zulage is not fractionated at all —
    the ZfA pays the provider once a year — and is no premium: :func:`zulagen` falls in the
    first month of a year also at ``t_conv()``, where no contribution is due any more.
    """
    if t % 12 != 0:
        return False
    return is_accum(t)


def clock_offset_mth():
    """The contract months completed at ``t = 0``, ``12 x duration_init()``.

    ``t`` counts months from the valuation date, so every clock cell of the core adds the
    elapsed contract months: ``duration_mth(t) = 12 x duration_init() + t``, ``k_start() =
    0``, ``duration_y(k) = duration_init() + k`` and ``age_y(k) = issue_age() +
    duration_init() + k``.  The age **steps on the anniversary**, so the twelve months of a
    projection year share one annual death rate and one generational annuity rate.

    Override reason: ``t`` counts months from the valuation date, not from issue, so the
    completed contract months add ``duration_init()`` years,
    products/riester_rente/technical-notes.md:35
    """
    return 12 * duration_init()


def payout_start_mth():
    """The completed policy months at *Rentenbeginn*, where the payout phase starts, lengthened
    by an agreed extension of the deferment; -1, none.

    ``12 x (ret_age() - issue_age())``, the months from issue to the attained age the model
    point states as *Rentenbeginn*, plus the core's :func:`deferment_extension_m` of it: the
    months of an extension agreed from ``extend_m`` by ``extend_term_m``, where the extension
    acts and lies before that start.  -1 where ``ret_age()`` is 0, as the core has it.  The
    savings account, the contributions, the Beitragsgarantie and the Rentenfaktor all run to
    the extended start, because :func:`k_conv` reads it.

    Override reason: an agreed extension moves the start of the annuity later by its months,
    products/riester_rente/technical-notes.md:1003
    """
    if ret_age() <= 0:                                               # noqa: F821
        return -1
    months = 12 * (ret_age() - issue_age())                          # noqa: F821
    return months + deferment_extension_m(months)                    # noqa: F821


def k_conv():
    """T: the projection year in which *Rentenbeginn* falls, on the valuation clock.

    The core's *Rentenbeginn* :func:`annuity_start_mth`, in completed policy months, less
    the months completed at ``t = 0``, in years: ``(annuity_start_mth() -
    clock_offset_mth()) // 12``.  Ahead of the annuity that is the core's
    :func:`ret_start_mth`, the policy months ``12 x (ret_age - issue_age)`` of the hook
    :func:`payout_start_mth` moved by ``ret_shift_m`` within ``ret_age_earliest`` and
    ``ret_age_latest``, so ``t_conv() = 12 x k_conv()`` is the month in which the phase
    :func:`claim_status_mth` turns ``annuity``; on the neutral values it is ``ret_age -
    age(0)``.  Negative where the start lies before the valuation date, and at most -1 on a
    point in payment at the valuation date (:func:`is_payout_init`, the core's
    ``claim_status`` ``annuity`` or ``guarantee_runoff``), whose conversion lies before the
    frame also where the annuity starts in its first month: such a point has no account and
    no Zulage in the frame.  A start ahead that falls on no policy anniversary raises
    ``ValueError`` with its month: the account converts at the start of a
    *Versicherungsjahr*.

    Override reason: the annual account converts at the core's Rentenbeginn, counted on
    the valuation clock in projection years, products/riester_rente/technical-notes.md:64
    """
    m = annuity_start_mth() - clock_offset_mth()                     # noqa: F821
    if is_payout_init():                                             # noqa: F821
        return min(-1, m // 12)
    if m >= 0 and m % 12 != 0:
        raise ValueError("Rentenbeginn in month " + str(m)
                         + " of the frame falls on no policy anniversary")
    return m // 12


def is_accum_y(k):
    """True while the contract is accumulating in projection year k: the first month of the
    year, ``12 k``, is a month of the accumulation, :func:`is_accum`; ``k < k_conv()`` where
    the phase turns at *Rentenbeginn*.

    Contributions, the Zulage credit, the charges, the interest credit and the surrender
    and transfer decrements all live here.  The Zulage credit is the one item that also
    runs **at** ``k_conv()``: the final contribution year's subsidy lands in the conversion
    year, and dropping it silently removes a full year's subsidy from both the account and
    the guarantee.
    """
    return is_accum(12 * k)


def is_accum(t):
    """True while the contract is accumulating in month t: the core's phase of the month is
    no state of the payout, :func:`in_deferment`.

    The deferment and the call phase (``none``, ``call_phase``) up to *Rentenbeginn*, where
    the core's :func:`claim_status_mth` turns ``annuity``, so ``t < t_conv()`` on a point
    whose start lies ahead; a point in the call phase accumulates up to *Rentenbeginn* like
    one in the deferment.  The monthly reading of :func:`is_accum_y`, and the one the
    decrements and the claims use.  The last accumulation month is ``t_conv() - 1``.
    """
    return in_deferment(t)                                           # noqa: F821


def is_payout_y(k):
    """True from *Rentenbeginn* onward in projection years: not :func:`is_accum_y`."""
    return not is_accum_y(k)


def is_payout(t):
    """True from *Rentenbeginn* onward: not :func:`is_accum`, the core's phase of the month a
    state of the payout.

    The conversion month is the first payout month: the lump sum, the commutation and the
    first monthly annuity instalment are all paid at ``t = t_conv()``.
    """
    return not is_accum(t)


def omega_age():
    """omega: the limiting age, the end age of the payout phase's annuitant table.

    The first age nobody reaches, **121** on ``dav2004r_proxy``, the table of the role
    ``annuity_mort_table``: its rate is 1 at 120, so the lifelong *Leibrente* is projected to
    exhaustion and the decrement closure is exact.  The accumulation table ``dav2008t_proxy``
    ends at 121 too, but the horizon is the lifelong phase's.

    Override reason: reads the end age off the table of the role it names,
    ``annuity_mort_table``, the table factory's, products/riester_rente/technical-notes.md:60
    """
    return tables.end_age(param("annuity_mort_table"))              # noqa: F821
def annuity_mort_rate(sex_code, x):
    """q(x): the annuitant death rate of ``sex_code`` at attained age x, the rate of the role
    ``annuity_mort_table``.

    The access of the role, ``table_access("annuity_mort_table", sex_code)``: the row of
    *param_table_keys.csv* for the point's generation, where one holds, which reads the
    **DAV 1994 R** base proxy ``dav1994r_proxy`` for the generations 2002 and 2004, else the
    table of the item, ``dav2004r_proxy``, at age shift 0 and factor 1.  The age shift by
    year of birth, ``age_shift_at("annuity_mort_table", sex_code, 1)``, the row of
    *param_age_shift.csv* for the insured's year of birth, is added to the access's shift.
    The rate is ``mort_rate_table_of`` there: the table read at the attained age plus the
    shift, at the insured's birth year where the table is generational, the factor on it,
    capped at 1.  On the generational table the cohort is the property a replacement may not
    drop: a twenty-year-deferred annuitisation happens on the mortality of its own conversion
    year, and a period-table proxy understates it by a margin that dwarfs every other
    assumption here.  For the generations 2002 and 2004 the period base table is read with the
    age shift by year of birth, which carries the cohort in place of the generational table
    (decision of the owner, 2026-11-30).  The table is 1 at its closing age 120, and a shifted
    age at or beyond its last age gives the rate 1.

    A hook of the product for its second role, beside the core's hooks of the main role;
    it names its choice item by a literal so that the usage scan sees the read.
    """
    access = table_access("annuity_mort_table", sex_code)            # noqa: F821
    if not access:
        access = (param("annuity_mort_table"), 0, 1.0)               # noqa: F821
    table, age_shift, factor = access
    age_shift += age_shift_at("annuity_mort_table", sex_code, 1)     # noqa: F821
    return mort_rate_table_of(table, sex_code, x, age_shift, factor)  # noqa: F821


def mort_tariff_unisex():
    """Whether the first-order rate reads the unisex blend of the two sexes (1) or the table
    of the insured's own sex (0), from *param_tariff_type.csv*, by generation from
    *param_keyed.csv*.

    1 for the generations from 2006 on: the blend of 45 % men and 55 % women,
    ``unisex_mix_male``, as before.  0 for the generations 2002, 2004 and 2005, concluded
    before the unisex switch, whose first-order rate, the tariff rate of the annuity factor,
    the current *Rentenfaktor* and the reserve, is the table of the insured's own sex.  The
    best estimate reads the own sex in both cases.

    Override reason: the tariff generations 2002, 2004 and 2005 were concluded before the
    unisex switch and read the rate of their own sex, a choice of the product per generation,
    decision of the owner, 2026-11-30 (docs/core.md, "The keyed table access", rule 4)
    """
    return int(param("mort_tariff_unisex"))                          # noqa: F821


def mort_be_factor():
    """The step from the accumulation death table to the best estimate, 0.75.

    Read from *param_tariff_type.csv*; it acts on the role ``mort_table``.  The payout
    phase's ``annuity_mort_be_factor`` runs the other way, acts on the role
    ``annuity_mort_table`` and is a row of *param_tariff_type.csv* too.

    Override reason: the best estimate sits at 0.75 of the first-order death table, below
    it because the direction of prudence forks by product, a tariff parameter in
    *param_tariff_type.csv*, products/riester_rente/technical-notes.md:633
    """
    return param("mort_be_factor")                                   # noqa: F821


def mort_rate(t):
    """q(t): the **annual** death rate of the year month t falls in, best-estimate basis.

    The basis **switches at ``t_conv()``**, and the two adjustments run in opposite
    directions because the direction of prudence forks by product.  In accumulation the
    rate is ``mort_rate_base(t) x mort_be_factor``, the core's ``mort_rate_at_age(x(t))`` on
    the table of the life's keyed access and the own sex, which is ``dav2008t_proxy`` and for
    the generations 2002, 2004, 2005, 2006 and 2007 ``dav1994t_proxy`` (decision of the owner,
    2026-12-01), with the factor at 0.75: a first-order *death* table
    assumes mortality higher than expected, so the best estimate sits below it.  In payout
    it is ``annuity_mort_rate(sex, x(t)) x annuity_mort_be_factor`` on the annuitant table of
    the life's access (``dav2004r_proxy``, or ``dav1994r_proxy`` with an age shift by year of
    birth for the generations 2002 and 2004), with the factor at 1.15: a first-order *annuity* table assumes mortality
    lower than expected, so the best estimate sits above it.  Using one table for both
    phases, or one factor in both directions, is a listed pitfall.  Either rate is capped at
    1, and a table rate of 1 passes through as 1 whatever the factor: nobody survives the
    table's closing age 120.

    This is the library's two-speed convention: ``mort_rate`` is the **annual** rate and
    :func:`mort_rate_mth` is what the recursion applies.  The age and the calendar year step
    on the anniversary, so the twelve months of a projection year share one annual rate.

    Override reason: the basis switches at ``t_conv()``, from the accumulation death table
    to the generational annuitant table with its own factor,
    products/riester_rente/technical-notes.md:845
    """
    if is_accum(t):
        q, factor = mort_rate_base(t), mort_be_factor()
    else:
        q = annuity_mort_rate(sex(), age(t))
        factor = param("annuity_mort_be_factor")                     # noqa: F821
    if q >= 1.0:
        return 1.0
    return min(1.0, q * factor)


def lapse_factor(t):
    """The factor on the table surrender rate: 0 from ``t_conv()``, else 1.

    Override reason: a contract in payment cannot be surrendered, so the rate is zero from
    ``t_conv()``, products/riester_rente/technical-notes.md:1002
    """
    if not is_accum(t):
        return 0.0
    return 1.0


def transfer_rate(t):
    """theta(t): the **annual** *Anbieterwechsel* rate of the year, from *lapse_table.csv*.

    Set **above** :func:`lapse_rate` at every duration.  The statutory *Wechselrecht* moves
    the capital to another certified contract with no subsidy consequence at all, so it
    dominates surrender for any saver who wants out of the provider but not out of the
    system.  Zero from ``t_conv()``.
    """
    if not is_accum(t):
        return 0.0
    table = data.lapse_table_dict_of(                                # noqa: F821
        table_generation(data.lapse_table_generations()))            # noqa: F821
    return float(table["transfer_rate"][policy_year(t)])


def transfer_rate_mth(t):
    """The **monthly** *Anbieterwechsel* rate applied in month t, the geometric twelfth."""
    th = transfer_rate(t)
    if th <= 0.0:
        return 0.0
    if th >= 1.0:
        return 1.0 if is_anniv(t) else 0.0
    return 1.0 - (1.0 - th) ** (1.0 / 12.0)


def pols_if(t):
    """l(t): policies in force at the **START** of month t.

    ``pols_if_init()`` at ``t = 0``, then the decrements of the previous month.  This is the
    weight on every cash flow of the same :func:`result_cf` row; end-of-month state is
    reached through :func:`pols_if_at`.  ``pols_if(proj_len())`` — one index beyond the
    frame — is defined and is zero, because ``mort_rate`` is 1 in the terminal year and
    :func:`mort_rate_mth` puts that certainty in its last month; it is read by
    :func:`check_pols_roll_fwd` and by nothing else.

    Because the three monthly rates are geometric twelfths, ``pols_if(12k)`` is the
    annual-step model's ``pols_if(k)`` to the last bit.  What the finer grid changes is not
    the survivorship but the **split** of a year's exits between the three decrements, which
    now compete month by month instead of running in sequence inside one year end.  The
    further exits of the core, ``pols_exit_other(t - 1)``, the survivors of the deaths and
    the lapses times their rate, beside the transfers, are subtracted where
    ``exit_other_columns()`` names one.

    Override reason: the *Anbieterwechsel* is a third exit beside deaths and lapses,
    products/riester_rente/technical-notes.md:835, and a commuted contract leaves whole in
    its conversion month, products/riester_rente/technical-notes.md:839
    """
    if t < 0 or t > proj_len():
        return 0.0
    if t == 0:
        return pols_if_init()
    if t - 1 == t_conv() and is_kleinbetrag():
        return 0.0
    left = (pols_if(t - 1) - pols_death(t - 1) - pols_lapse(t - 1)
            - pols_transfer(t - 1))
    if exit_other_columns():                                         # noqa: F821
        return left - pols_exit_other(t - 1)                         # noqa: F821
    return left


def pols_death(t):
    """l(t) q_mth(t): expected deaths in month t, at the end of the month.

    In accumulation the claim is the account value — the **annual** one, struck at the end
    of the contract year, so the month decides when the account is released and not how
    much.  In payout the account is already extinguished, so a death moves :func:`pols_if`
    and pays nothing except through the *Rentengarantiezeit*, which pays the **survivors'
    beneficiaries** rather than the estate.  Zero in the conversion month of a commuted
    contract, where the whole population leaves through the *Abfindung* instead.

    Override reason: zero outside the frame and in the conversion month of a commuted
    contract, where the *Kleinbetragsrenten-Abfindung* takes the whole cohort,
    products/riester_rente/technical-notes.md:839
    """
    if t < 0 or t >= proj_len():
        return 0.0
    if t == t_conv() and is_kleinbetrag():
        return 0.0
    return pols_if(t) * mort_rate_mth(t)


def pols_transfer(t):
    """Expected *Anbieterwechsel* exits in month t, on the survivors of both prior decrements.

    A **separate decrement from surrender**, not a variant of it: the transfer moves the
    capital to another certified contract at full value less a flat charge, with no
    *Stornoabzug* and no subsidy consequence.  Collapsing the two is a listed pitfall.

    On the monthly grid the three decrements **compete**: in the annual model they ran in
    sequence inside one year end, so mortality took the whole cohort as its base and the
    transfer took what two decrements had already thinned.  Month by month each takes only
    the month's share, which moves exits from the first decrement toward the last while the
    survivorship at every anniversary is unchanged.
    """
    if not is_accum(t) or t < 0:
        return 0.0
    return (pols_if(t) * (1.0 - mort_rate_mth(t)) * (1.0 - lapse_rate_mth(t))
            * transfer_rate_mth(t))


def pols_conv():
    """l(T): the policies that reach *Rentenbeginn* and convert, ``pols_if(t_conv())``.

    Struck once.  It is the count the lump sum and the commutation are paid on.
    """
    return pols_if(t_conv())


def pols_annuity_pay(t):
    """The policies an annuity instalment is paid on in month t: the core's count in payment
    :func:`pols_payout`, the annuitants alive, plus its run-off of the guarantee
    :func:`pols_guar_runoff`, the policies whose annuitant has died in payment inside the
    *Rentengarantiezeit*, where the form ``annuity_death_form`` lets the annuity run on.

    The guarantee window is the core's (:func:`is_guarantee_running`, up to
    :func:`guarantee_end_mth`), ``guarantee_period_m`` months from *Rentenbeginn*, or on a
    point in payment at the valuation date the rest ``guarantee_m_left_init``.  Zero before
    *Rentenbeginn*, outside the frame and where the contract pays no annuity: a commuted
    contract, or a point whose start lies before the valuation date without a state in
    payment.
    """
    if t < 0 or t >= proj_len():
        return 0.0
    if payout_guar_pp() == 0.0 and payout_sur_pp() == 0.0:          # noqa: F821
        return 0.0
    return pols_payout(t) + pols_guar_runoff(t)                      # noqa: F821


def payout_sur_pp_mth(t):
    """The annuity from surplus a month in month t before escalation: the core's amount
    (:func:`payout_sur_pp` changed by :func:`payout_sur_pp_changes`), and on a contract
    before *Rentenbeginn* with ``surplus_use_payout`` ``rentenzuwachs`` the *Rentenzuwachs*,
    with ``konstant`` the constant surplus annuity, or with ``bonusrente`` the mixed form.

    The interest and risk surplus of the payout phase raises the annuity each year on the
    anniversary of *Rentenbeginn*: the guaranteed annuity :func:`payout_guar_pp` times
    ``(1 + sur_ann_growth) ** j - 1``, ``j`` the completed years of payment, so 0 in the first
    year and a level or rising benefit after it.  The rate ``sur_ann_growth`` is a row of
    ``param_tariff_type.csv``.

    Under ``konstant`` the expected future surplus is converted in advance into a raised
    annuity that is not guaranteed and is paid from *Rentenbeginn* in the same amount every
    month, beside the guaranteed annuity: the guaranteed annuity times the rate
    ``sur_ann_rate``, a row of ``param_tariff_type.csv``, added to the core's amount with no
    escalation.

    Under ``bonusrente`` the expected future surplus is split: the share ``sur_ann_theta``
    of it raises the annuity at once, in every month from *Rentenbeginn* on, by the
    guaranteed annuity times ``theta * sur_ann_rate``; the rest finances the annual rise,
    the guaranteed annuity times ``(1 + theta * sur_ann_growth) ** j - 1``.  The benefit
    therefore starts lower than under ``konstant`` and rises more slowly than under
    ``rentenzuwachs``.  ``sur_ann_theta`` is 0.5, a row of ``param_tariff_type.csv``.

    The core's amount stands on every other path: a point in payment at the valuation date,
    any other use (``none`` and ``bar`` act on nothing here), a month before
    *Rentenbeginn*, and a contract without an annuity (the guaranteed annuity is 0.0).  The
    reserve rates the guaranteed annuity alone.

    Override reason: the core's hook pays no surplus annuity, and the Rentenzuwachs and the
    constant surplus annuity are rules of the Riester-Rente's surplus use in payment.
    """
    base = event_value(payout_sur_pp(), payout_sur_pp_changes(), t)  # noqa: F821
    if is_payout_init():                                             # noqa: F821
        return base
    use = surplus_use_payout()                                       # noqa: F821
    if use == "none":
        return base
    months = annuity_months(t)                                       # noqa: F821
    if months < 0:
        return base
    guar = payout_guar_pp()                                          # noqa: F821
    if guar == 0.0:
        return base
    j = months // 12
    if use == "rentenzuwachs":
        return base + guar * ((1.0 + param("sur_ann_growth")) ** j - 1.0)  # noqa: F821
    if use == "konstant":
        return base + param("sur_ann_rate") * guar                   # noqa: F821
    if use == "bonusrente":
        theta = param("sur_ann_theta")                               # noqa: F821
        return (base + theta * param("sur_ann_rate") * guar          # noqa: F821
                + guar * ((1.0 + theta * param("sur_ann_growth")) ** j - 1.0))  # noqa: F821
    return base


def income_ref(k):
    """Y(k): the contribution-liable earnings the § 86 minimum of period k is struck on.

    The **previous calendar year's** earnings — ``income_init()`` at ``k = 0``, otherwise
    ``income(k - 1)`` from *income_schedule.csv*.  This is the first of the model's two
    lags and it is a **calendar** lag; the second, the ZfA payment lag in
    :func:`zulage_pp`, is a **projection** lag.  They are different lags and collapsing
    them into one is the first listed pitfall.  Zero once contributions have ceased.
    """
    if not is_accum_y(k):
        return 0.0
    if k == 0:
        return income_init()
    return float(data.income_schedule_dict()["income"][              # noqa: F821
        (income_id(), k - 1)])


def zulage_entitlement_pp(k):
    """Z*(k): the full § 84/85 *Altersvorsorgezulage* entitlement of contribution year k.

    ``grundzulage x unmittelbar + kinderzulage_pre2008 x n_pre + kinderzulage_post2008 x
    n_post + bonus x berufseinsteiger_bonus``, with the drivers read from
    *zulage_schedule.csv*.  The two *Kinderzulage* rates are a permanent **birth-cohort**
    split rather than a transitional rule, so a contract can draw both at once — model
    point 3 draws 175 + 185 + 300 = 660,00 € — and using a single rate is a listed pitfall.
    Zero once contributions have ceased.
    """
    if not is_accum_y(k):
        return 0.0
    tab = data.zulage_schedule_dict()                                # noqa: F821
    key = (zulage_id(), k)
    return (param("grundzulage") * float(tab["unmittelbar"][key])       # noqa: F821
            + param("kinderzulage_pre2008") * float(tab["n_kinder_pre2008"][key])       # noqa: F821
            + param("kinderzulage_post2008")                         # noqa: F821
            * float(tab["n_kinder_post2008"][key])
            + param("berufseinsteiger_bonus") * float(tab["bonus"][key]))       # noqa: F821


def mindesteigenbeitrag_pp(k):
    """M(k): the § 86 *Mindesteigenbeitrag* of contribution year k.

    ``max(sockelbeitrag, min(mindesteigenbeitrag_rate x Y(k), foerder_ceiling) - Z*(k))``:
    4 % of the previous calendar year's contribution-liable earnings, capped at the 2 100 €
    *Sonderausgaben* ceiling, **less** the full entitlement, and floored at the 60 €
    *Sockelbeitrag*.  The floor is what makes the product's economics extraordinary at low
    incomes: on model point 4, 60,00 € of own money draws 775,00 € of Zulagen.  Zero once
    contributions have ceased, which is also the guard that keeps
    :func:`zulage_granted_pp` from dividing by zero.

    A year of ``mittelbar`` eligibility (§ 79 Satz 2 EStG) has no income-dependent minimum:
    the cell gives the 60 € *Sockelbeitrag* alone, not struck on the earnings and not less the
    entitlement, because the indirectly eligible spouse pays the flat minimum on the contract.
    Every other year, ``unmittelbar`` or ``none``, is struck as above.
    """
    if not prem_due(12 * k):
        return 0.0
    if is_accum_y(k) and zulage_eligibility(k) == "mittelbar":
        return param("sockelbeitrag")                                # noqa: F821
    return max(param("sockelbeitrag"),                               # noqa: F821
               min(param("mindesteigenbeitrag_rate") * income_ref(k),       # noqa: F821
                   param("foerder_ceiling"))                         # noqa: F821
               - zulage_entitlement_pp(k))


def prem_adj_factor_k(k):
    """The factor on the agreed own contribution of contribution year k from an agreed premium
    adjustment: ``prem_adj_factor_agreed()`` where :func:`event_in_effect` holds for
    ``prem_adj_m()`` at the first month of the year, ``12 k``, else 1.0.

    The adjustment is an event of the model point: ``prem_adj_m``, the policy month from which
    the Eigenbeitrag is the agreed one times the factor, counted from 1 (0 for never), and
    ``prem_adj_factor``, the factor (1.0 for none).  The test is made on the first month of the
    contribution year, so a year that begins before ``prem_adj_m`` is not adjusted, and an
    event month inside a year takes effect from the next year's contribution.  On
    ``prem_adj_m`` 0, or an event month up to the valuation date, the factor is 1.0 and no
    error is raised.  The minimum :func:`mindesteigenbeitrag_pp` and the unsubsidised
    contribution are not adjusted; the Zulage and the account follow through
    :func:`eigenbeitrag_pp`.
    """
    if event_in_effect(prem_adj_m(), 12 * k):                        # noqa: F821
        return prem_adj_factor_agreed()                              # noqa: F821
    return 1.0


def eigenbeitrag_sched_pp(k):
    """The own contribution agreed for contribution year k, **before** the *Ratenzuschlag* and
    without the state of its months.

    ``contrib_ratio() x M(k)`` on the ``mindest`` form and ``contrib_fixed_pp()`` on the
    ``fixed`` one, each times :func:`prem_adj_factor_k` of the year, which is 1.0 unless an
    agreed premium adjustment has taken effect; zero from ``k_conv()``, where :func:`prem_due`
    ends the contribution term: the last contribution year is ``k_conv() - 1``.  The paid
    contribution :func:`eigenbeitrag_pp` is this amount times the share of the year's
    instalments that flow; no other cell reads it.  The minimum :func:`mindesteigenbeitrag_pp`
    itself is not adjusted.
    """
    if not prem_due(12 * k):
        return 0.0
    if contrib_form() == "fixed":
        return contrib_fixed_pp() * prem_adj_factor_k(k)
    return contrib_ratio() * mindesteigenbeitrag_pp(k) * prem_adj_factor_k(k)


def prem_back_paid_pp(k):
    """The own contribution per policy paid in year k beside the contribution of the year,
    **before** the *Ratenzuschlag*: the deferred instalments paid back; 0.0.

    The place of a back payment of a *Stundung*: :func:`eigenbeitrag_pp` adds it to the paid
    own contribution of the year, so the *Sparbeitrag*, the charges on the contribution, the
    *Beitragsgarantie*, the § 86 Kürzung of the Zulage, the subsidised pool and ``premiums``
    take it, at the first month of the year, :func:`prem_due`.  It is an amount of the
    *Eigenbeitrag* as :func:`eigenbeitrag_pp` is, so :func:`eigenbeitrag_paid_pp` loads it
    with the *Ratenzuschlag* and :func:`admin_charge_pp` deducts the loading.  The form pays
    nothing back; what is paid back in which year, with which interest
    (``deferred_prem_pp_init``, ``deferral_interest``, ``deferral_instalments_left``), is a
    rule's, which overrides this cell.  Paid only while the contract accumulates.
    """
    return 0.0


def eigenbeitrag_pp(k):
    """E(k): the saver's own contribution paid in period k, **before** the *Ratenzuschlag*.

    The agreed contribution :func:`eigenbeitrag_sched_pp` times the core's
    ``prem_flow_share_y(k)``, the share of the year's instalments, by the frequency, that fall
    due in a month in which the contribution flows, plus the back payment of the year,
    :func:`prem_back_paid_pp`.  The share is 0 from ``bfs_year()`` where that is set and in
    another state that holds over the year, 1 where the contribution flows all year; a
    *Stundung* or a *Beitragspause* takes the instalments of its months out of the year's
    contribution (nine twelfths of a monthly payer's year for three months, the whole year of
    an annual payer where it holds in the first month).  Zero from ``k_conv()``: the last
    contribution year is ``k_conv() - 1``.  This is the amount that reaches the
    *Sparbeitrag* base, the charges on the contribution and the *Beitragsgarantie*, and that
    :func:`zulage_granted_pp` sets against the *Mindesteigenbeitrag*;
    :func:`eigenbeitrag_paid_pp` is what the saver actually hands over.
    """
    if not prem_due(12 * k):
        return 0.0
    sched = eigenbeitrag_sched_pp(k)
    paid = sched * prem_flow_share_y(k) if sched != 0.0 else 0.0     # noqa: F821
    return paid + prem_back_paid_pp(k)


def contrib_extra_paid_pp(k):
    """The unsubsidised contribution paid in period k, per policy.

    :func:`contrib_extra_pp` times the core's ``prem_flow_share_y(k)``, the share of the
    year's instalments that flow, as :func:`eigenbeitrag_pp`; zero where :func:`prem_due`
    makes no contribution of year k payable.  Every cell that adds the unsubsidised
    contribution of a year (the contribution received, the charge base, the carve-out, the
    *Beitragsgarantie*, the unsubsidised pool, ``premiums``) reads this cell.
    """
    if not prem_due(12 * k):
        return 0.0
    extra = contrib_extra_pp()
    return extra * prem_flow_share_y(k) if extra != 0.0 else 0.0     # noqa: F821


def prem_freq_changes():
    """The agreed changes of the payment frequency, pairs ``(m, frequency)``: the one change
    of the model point, from its ``change_m`` policy month on, to ``prem_freq_next``; ``()``
    where no change is agreed (``change_m`` 0, or ``prem_freq_next`` ``-``).

    A past change (``change_m`` up to ``duration_m_init()``) acts in no month: :func:`event_value`
    of the core ignores it, so this cell does not test the valuation date itself.

    Override reason: the agreed change of the Zahlweise of the Riester-Rente is a rule of the
    product, the core's hook being empty; products/riester_rente/technical-notes.md, "The agreed
    change of the payment frequency", docs/core.md ("The agreed events", rule 4)
    """
    if prem_freq_next() == "-" or change_m() == 0:                   # noqa: F821
        return ()
    return ((change_m(), prem_freq_next()),)                         # noqa: F821


def eigenbeitrag_paid_pp(k):
    """E(k) phi: the own contribution the saver actually pays, after the *Ratenzuschlag*.

    The loading is that of the payment frequency of the month 12 k, :func:`prem_freq_load_mth`,
    the first month of the year, so an agreed change of the frequency from a year's first month
    on loads the contribution of that year. The loading is a charge, so this is larger than
    :func:`eigenbeitrag_pp` on any non-annual frequency while nothing that touches the account
    or the guarantee changes.
    """
    return eigenbeitrag_pp(k) * prem_freq_load_mth(12 * k)           # noqa: F821


def zulage_eligibility(k):
    """The *Förderberechtigung* of the saver in contribution year k: the column
    ``eligibility`` of *zulage_schedule.csv* at ``(zulage_id(), k)``.

    ``unmittelbar`` (directly eligible, § 10a Abs. 1 EStG), ``mittelbar`` (indirectly
    eligible through the spouse, § 79 Satz 2 EStG) or ``none`` (no Zulage for the year);
    the paths of the shipped schedule are ``unmittelbar``, except the path ``mittelbar``, which
    is ``mittelbar`` in every year.  Another value raises ``ValueError`` naming it.
    """
    value = data.zulage_schedule_dict()["eligibility"][(zulage_id(), k)]  # noqa: F821
    if value not in ("none", "unmittelbar", "mittelbar"):
        raise ValueError("eligibility " + repr(value) + " of zulage_id "
                         + repr(zulage_id()) + " in year " + str(k))
    return value


def zulage_eligible(k):
    """Whether contribution year k draws a Zulage at all: its :func:`zulage_eligibility` is
    not ``none``.  ``mittelbar`` draws it as ``unmittelbar`` does; what differs between them
    is a rule's."""
    return zulage_eligibility(k) != "none"


def zulage_granted_pp(k):
    """Zhat(k): the entitlement of contribution year k after the § 86 Kürzung.

    ``Z*(k) x min(1, E(k) / M(k))``.  The sanction for underpaying is **proportional, not a
    cliff edge**: a saver paying half the *Mindesteigenbeitrag* draws half the Zulagen
    rather than none.  Model point 7 sits at exactly that.  ``E(k)`` is the contribution
    paid, so a *Stundung* or a *Beitragspause* that takes instalments out of the year cuts
    the Zulage in the same proportion where the paid contribution falls below the minimum.
    Zero where the minimum is zero, which is the case once contributions have ceased, and zero in a year without
    *Förderberechtigung*, :func:`zulage_eligible` false; the *Mindesteigenbeitrag* of such a
    year is struck as for an eligible one.
    """
    m = mindesteigenbeitrag_pp(k)
    if m <= 0.0:
        return 0.0
    if not zulage_eligible(k):
        return 0.0
    return zulage_entitlement_pp(k) * min(1.0, eigenbeitrag_pp(k) / m)


def zulage_delay_extra_m():
    """The further months by which this point's Zulage arrives after the ZfA lag: the model
    point's column ``zulage_delay_extra_m``, a contract datum, whole months 0 to 24.

    The neutral value is 0, which changes nothing; schema point 23 states 12. Only
    :func:`zulage_lag_mth` reads it, and it adds the value to the core item ``zulage_lag_m``.
    A negative value is refused there with ``ValueError`` naming the column.
    """
    return int(model_point()["zulage_delay_extra_m"])


def zulage_lag_mth():
    """The months from the start of a contribution year to the month its Zulage reaches the
    contract: the core item ``zulage_lag_m``, 12, the ZfA paying the provider in the following
    year, plus the point's further delay :func:`zulage_delay_extra_m`, 0 on the neutral value.

    The Zulage of contribution year j falls in month ``12 j + zulage_lag_mth()`` of the frame,
    so in projection year ``j + zulage_lag_y()`` and in its month ``zulage_lag_mth_in_year()``.
    A negative lag raises ``ValueError``: the ZfA pays after the year it subsidises. A negative
    column ``zulage_delay_extra_m`` raises it too, naming the column.
    """
    m = param("zulage_lag_m")                                        # noqa: F821
    if m < 0:
        raise ValueError("zulage_lag_m " + str(m) + " is negative")
    d = zulage_delay_extra_m()
    if d < 0:
        raise ValueError("zulage_delay_extra_m " + str(d) + " is negative")
    return m + d


def zulage_lag_y():
    """The projection years by which the Zulage of a contribution year is credited later:
    ``zulage_lag_mth() // 12``, 1 on the core item."""
    return zulage_lag_mth() // 12


def zulage_lag_mth_in_year():
    """The month of a projection year in which its Zulage flows, ``zulage_lag_mth() % 12``: 0,
    the first month, on the core item."""
    return zulage_lag_mth() % 12


def zulage_earned_pp(j):
    """The Zulage earned in contribution year j, per policy, whenever it is credited.

    :func:`zulage_granted_pp` for ``j >= 0``; for ``j = -1``, the contribution year before
    the frame, the Zulage the point states as still owed, :func:`zulage_init_pp`; 0.0 for an
    earlier year, which the point does not state.
    """
    if j >= 0:
        return zulage_granted_pp(j)
    if j == -1:
        return zulage_init_pp()
    return 0.0


def zulage_pp(k):
    """Z(k): the Zulage actually **credited** to the contract in period k.

    The Zulage earned in the contribution year ``k - zulage_lag_y()``,
    :func:`zulage_earned_pp`: on the core item ``zulage_init_pp()`` at ``k = 0`` and
    ``zulage_granted_pp(k - 1)`` thereafter, because the ZfA determines the entitlement of a
    contribution year and pays the provider in the following one.  This is the **second** of
    the model's two lags and it is a *projection* lag, not the calendar lag of
    :func:`income_ref`.  The lag is :func:`zulage_lag_mth` months; the annual account takes
    the Zulage in the projection year its month falls in, at the year's start.

    ``zulage_pp(k_conv())`` is **non-zero**: contributions stop at ``k_conv() - 1`` and the
    Zulage they earned lands in the conversion year, where it must be credited, guaranteed
    and converted before the *Beitragsgarantie* is tested.  It is zero only after that, also
    where a lag of two years or more would let it land later.
    """
    if k < 0 or k > k_conv():
        return 0.0
    return zulage_earned_pp(k - zulage_lag_y())


def zulage_cum_pp(k):
    """Cumulative Zulagen credited up to and including period k.

    The ZfA-reclaimable limb of the *Rückzahlungsbetrag* that a *Kündigung* triggers, and a
    **diagnostic only**: it is never netted from a benefit, because the withholding is a
    tax collection the provider performs on the state's behalf and not a reduction in the
    insurer's obligation.  The § 10a limb of the same *Rückzahlungsbetrag* depends on the
    saver's marginal rate and cannot be computed from contract data at all, so no cells
    attempts it.
    """
    if k < 0:
        return 0.0
    if k == 0:
        return zulage_pp(0)
    return zulage_cum_pp(k - 1) + zulage_pp(k)


# === contributions, charges and the Sparbeitrag


def contrib_total_pp(k):
    """C(k): the total contribution **received** in period k, per policy.

    ``eigenbeitrag_paid_pp(k) + zulage_pp(k) + contrib_extra_paid_pp(k)`` while contributions
    run, the paid contributions of the year.  It carries the *Ratenzuschlag*, which
    :func:`admin_charge_pp` deducts straight back out, so the loading is taken exactly once and :func:`prem_to_av_pp` is invariant
    to the payment frequency.  The unsubsidised limb stops with the subsidised one, at
    ``bfs_year()`` or at ``k_conv()``.
    """
    return eigenbeitrag_paid_pp(k) + zulage_pp(k) + contrib_extra_paid_pp(k)


def alpha_rate(purpose):
    """The acquisition charge rate on the *Beitragssumme*, ``charge_acq_bsum_once``.

    So the core's :func:`zillmer_amount` is the whole acquisition charge,
    ``charge_acq_bsum_once x beitragssumme()``, which :func:`acq_charge_pp` spreads.

    Tariff feature (``docs/core.md``, "The tariff features"): on a *Nettotarif* the rate is
    0 on every sales channel and in every generation: no one-off acquisition charge on the
    *Beitragssumme*, no *Zillmerung* and no instalment. On a ``makler`` point that is not a
    *Nettotarif* the rate is the tariff's own ``charge_acq_makler_bsum_once``, 40 ‰ of
    the *Beitragssumme* in every generation, read through ``param``, in place of the
    generation's ``charge_acq_bsum_once`` (25 ‰ or 40 ‰). On a ``direkt`` point that is not a
    *Nettotarif* there is no acquisition charge: the rate is 0, and the administration charge
    carries the addition instead (:func:`admin_charge_pp`). A ``standard`` point keeps the
    generation's rate.

    The charge is a term of the account, the same for every purpose: ``purpose`` names the
    set the core's :func:`zillmer_amount` reads, and no set of a purpose replaces a charge
    (``docs/core.md``, "The calculation bases per purpose").
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if sales_channel() == "makler":                                  # noqa: F821
        return param("charge_acq_makler_bsum_once")                  # noqa: F821
    if sales_channel() == "direkt":                                  # noqa: F821
        return 0.0
    return param("charge_acq_bsum_once")                             # noqa: F821


def acq_open_pp_init():
    """The open acquisition cost per policy at the valuation date, ``acq_open_pp_init``.

    0 for the amount derived from the duration, which :func:`acq_charge_pp` spreads over
    the contract years.  Above 0 the amount replaces the duration-derived instalments still
    to come: it is amortised from the valuation date in equal monthly parts over
    :func:`acq_m_left_init` months, see :func:`acq_open_charge_pp`.
    """
    return float(model_point()["acq_open_pp_init"])


def acq_m_left_init():
    """The months over which the open acquisition cost is still amortised, ``acq_m_left_init``.

    Read only where :func:`acq_open_pp_init` is above 0; there it must be at least 1.
    """
    return int(model_point()["acq_m_left_init"])


def acq_open_charge_pp(k):
    """The instalment of the open acquisition cost in projection year k, per policy.

    The open amount ``acq_open_pp_init`` is amortised in equal monthly parts over
    ``acq_m_left_init`` months from the valuation date, ``t = 0``, so each month carries
    ``acq_open_pp_init / acq_m_left_init``.  The account reads years, so the rate of year k is
    the sum of the monthly parts that fall in it: the months ``12 k`` to ``12 k + 11`` that lie
    before the end of the amortisation and before *Rentenbeginn*, ``t_conv()``.  Whatever is
    still open at *Rentenbeginn* lapses.  The instalment is taken from the account as the
    duration-derived ones are, in every year, the years without a contribution included.

    A positive amount with ``acq_m_left_init`` of 0 is refused with an error naming both
    columns; the neutral value 0 of ``acq_open_pp_init`` never reaches this cell.
    """
    open_pp = acq_open_pp_init()
    m = acq_m_left_init()
    if m < 1:
        raise ValueError("acq_open_pp_init " + repr(open_pp) + " is positive but acq_m_left_init"
                         " is " + str(m) + ": the open acquisition cost needs at least one month"
                         " to amortise over")
    months_in_year = min(12 * k + 12, m, t_conv()) - 12 * k
    return open_pp * max(0, months_in_year) / m


def acq_charge_pp(k):
    """K_a(k): the acquisition charge deducted in period k, per policy.

    ``zillmer_amount() / acq_spread_years``, ``charge_acq_bsum_once x beitragssumme()`` spread
    over its years, in contract years 1 to 5 and
    zero afterwards.  The AltZertG requires acquisition and distribution costs to be spread
    over **at least five years**, which is a materially tighter constraint on *Zillmerung*
    than anything the VVG imposes on a Schicht-3 contract.  The charge runs for its five
    contract years **whether or not contributions are paid**, so on a *beitragsfrei*
    contract it drives :func:`prem_to_av_pp` negative; stopping it at *Beitragsfreistellung*
    is a listed pitfall.

    On an in-force point with an open acquisition cost, ``acq_open_pp_init`` above 0, the
    open amount replaces the duration-derived instalments: this cell then returns
    :func:`acq_open_charge_pp` for the year, and the duration-derived charge is not taken.
    """
    if acq_open_pp_init() > 0:
        return acq_open_charge_pp(k)
    if k > k_conv() or duration_y(k) >= param("acq_spread_years"):       # noqa: F821
        return 0.0
    return zillmer_amount("res") / param("acq_spread_years")              # noqa: F821


def admin_charge_pp(k):
    """K_v(k): the administration charge deducted in period k, per policy.

    ``charge_admin_prem_inst`` of the contribution credited — **Zulagen included**, which
    is a standardization the German corpus does not settle and which matters most on
    exactly the low-income cells the product was designed for — plus a fixed
    ``charge_admin_pp_ann`` a year, plus the *Ratenzuschlag* ``E(k)(phi - 1)`` that
    :func:`contrib_total_pp` collected, where ``phi`` is the loading of the month ``12 k``,
    :func:`prem_freq_load_mth`, the one the contribution of the year is loaded with.  The
    percentage base is the **unloaded** contribution, so the loading is neither charged twice
    nor credited.

    Tariff feature (``docs/core.md``, "The tariff features"): on a ``direkt`` point that is not
    a *Nettotarif* the percentage rate is raised by ``acq_run_prem_direkt`` (2.5 percentage
    points, 4.0 % to 6.5 %) on the same base, read through ``param``; the fixed charge and the
    *Ratenzuschlag* are unchanged. On a *Nettotarif* the rule does not apply.
    """
    if k > k_conv():
        return 0.0
    base = eigenbeitrag_pp(k) + zulage_pp(k) + contrib_extra_paid_pp(k)
    rate = param("charge_admin_prem_inst")                           # noqa: F821
    if not is_net_tariff() and sales_channel() == "direkt":          # noqa: F821
        rate = rate + param("acq_run_prem_direkt")                   # noqa: F821
    return (rate * base
            + param("charge_admin_pp_ann")                           # noqa: F821
            + eigenbeitrag_pp(k) * (prem_freq_load_mth(12 * k) - 1.0))  # noqa: F821


def prem_to_av_pp(k):
    """S(k): the *Sparbeitrag* — the part of the contribution credited to the account.

    ``contrib_total_pp(k) - acq_charge_pp(k) - admin_charge_pp(k)``.  **It may be
    negative**: the fixed administration charge and the five-year acquisition charge
    continue on a *beitragsfrei* contract with no contribution to meet them, so the
    *Deckungskapital* falls.  That is the mechanic model point 10 exists to show, and it is
    a property of the German cost-spreading rule rather than a modelling artefact.
    """
    if k > k_conv():
        return 0.0
    return contrib_total_pp(k) - acq_charge_pp(k) - admin_charge_pp(k)


# === the account: two balances, one credited rate


def decl_rate(k):
    """j(k): the declared *laufende Verzinsung* of period k, from *surplus_scenario.csv*.

    It **includes** the *Rechnungszins*: ``j - i`` is the *laufende
    Zinsüberschussbeteiligung* and adding the two together is the German arithmetic error
    this model is built to make visible.  Zero from ``k_conv()``, where the account is
    extinguished.  The largest single lever in the model and the least supported — no
    declared rate at any carrier was established, so ``base`` is a round number and ``low``
    is a stress rather than a forecast.
    """
    if not is_accum_y(k):
        return 0.0
    return float(data.surplus_table_dict()["decl_rate"][             # noqa: F821
        (scenario_id(), k)])


def int_guar_pp(k):
    """The guaranteed interest credited at the end of period k, ``i x (D(k) + S(k))``.

    Credited on the *Deckungskapital* **plus the year's Sparbeitrag**, so a contribution
    earns a full year's interest in the year it is paid: contributions fall at the start of
    the year and interest at the end of it.  The movements of the *Deckungskapital* at the
    year's start, the core's ``account_move_pp(k, "dk", "start")``, bear it too where
    ``account_move_columns()`` names one.
    """
    if not is_accum_y(k):
        return 0.0
    base = dk_pp(k) + prem_to_av_pp(k)
    if account_move_columns():                                       # noqa: F821
        base = base + account_move_pp(k, "dk", "start")              # noqa: F821
    return int_rate("res") * base


def int_surplus_pp(k):
    """The declared surplus above the guaranteed rate, credited at the end of period k.

    ``(j(k) - i) x (D(k) + S(k)) + j(k) x U(k)``.  The *Überschussguthaben* bears the
    **whole** declared rate, because it carries no guarantee to carve out of it; the
    *Deckungskapital* bears only the excess here, having already been credited ``i`` in
    :func:`int_guar_pp`.  Setting ``j = i`` makes the first term vanish, which is the
    check that the two rates are not being added.

    The first term is the core's :func:`surplus_total_pp`, the interest, the risk and the
    cost surplus of the period, the risk and the cost surplus 0; the second is the interest
    the *Überschussguthaben* earns, which the use pays on the balance, with the movements of
    that account at the year's start, ``account_move_pp(k, "surplus_acct", "start")``, where
    ``account_move_columns()`` names one.
    """
    if not is_accum_y(k):
        return 0.0
    balance = surplus_acct_pp(k)
    if account_move_columns():                                       # noqa: F821
        balance = balance + account_move_pp(k, "surplus_acct", "start")  # noqa: F821
    return surplus_total_pp(k) + decl_rate(k) * balance


def surplus_int_rate(k):
    """The rate of the interest surplus of period k, the declared rate above the
    guarantee, ``decl_rate(k) - int_rate("bonus")``.

    Override reason: the Deckungskapital bears the declared rate above the Rechnungszins,
    products/riester_rente/technical-notes.md:751
    """
    return decl_rate(k) - int_rate("bonus")


def surplus_int_base_pp(k):
    """The base of the interest surplus of period k, ``dk_pp(k) + prem_to_av_pp(k)``, the
    *Deckungskapital* and the period's savings premium.

    The movements of the *Deckungskapital* at the period's start,
    ``account_move_pp(k, "dk", "start")``, are added where ``account_move_columns()`` names
    one, so the declared rate is credited on them.

    Override reason: the interest surplus applies to the Deckungskapital and the savings
    premium, products/riester_rente/technical-notes.md:751
    """
    base = dk_pp(k) + prem_to_av_pp(k)
    if account_move_columns():                                       # noqa: F821
        return base + account_move_pp(k, "dk", "start")              # noqa: F821
    return base


def int_credited_pp(k):
    """The total interest credited to the account in period k, per policy.

    ``int_guar_pp(k) + int_surplus_pp(k)``, which equals ``j(k) x (D(k) + S(k) + U(k))``
    exactly — the whole account grows at the declared rate and the split between the two
    legs is guarantee accounting rather than two investment strategies.
    """
    return int_guar_pp(k) + int_surplus_pp(k)


def arrears_pp_init():
    """The premium arrears per policy at the valuation date, in euros: the column
    ``arrears_pp_init`` of the model point.

    The instalments due and not paid (*Beitragsrückstand*). Zero on every shipped point but
    point 19, which carries 100 EUR. Above 0 it is set off against the opening account once,
    see :func:`av_open_pp`, in whatever premium state the contract is.
    """
    return float(model_point()["arrears_pp_init"])                   # noqa: F821


def av_open_pp():
    """The *Deckungskapital* per policy the account opens with at the valuation date:
    ``max(0.0, av_pp_init - arrears_pp_init() + manual_adj_pp_init())``, the column
    ``av_pp_init`` less the premium arrears plus the manual correction of the Bestandsführung.

    The arrears reduce the amount from which the paid-up benefit is formed, and they are
    settled against due benefits (§ 165 Abs. 3 VVG and the policy terms). The manual
    correction is a hand-booked Berichtigung of the contract value (Altlast der
    Bestandsführung), positive or negative, credited to the account per contract at the
    valuation date, as the Deckungskapital is in the Kapitallebensversicherung. The model
    carries one account per contract from which every benefit is formed, so both are taken
    into its opening balance once, at ``t_start()``, and the balance is not taken below 0.
    The guarantee accumulator (``guar_pp_init``), the *Überschussguthaben*
    (``av_sur_pp_init``) and the Zulagen are not changed.

    On a point with ``arrears_pp_init`` = 0.0 and ``manual_adj_pp_init`` = 0.0 this is the
    column ``av_pp_init`` itself.
    """
    return max(0.0, av_pp_init() - arrears_pp_init()                 # noqa: F821
               + manual_adj_pp_init())                               # noqa: F821


def dk_pp(k):
    """D(k): the *Deckungskapital* per policy at the **start** of period k.

    ``(D(k-1) + S(k-1)) x (1 + i)``: the part of the account the *Rechnungszins*
    guarantees.  Extinguished from ``k_conv() + 1``, where the capital has become an
    annuity.  Where the core's ``account_move_columns()`` names a movement of the account
    ``dk``, ``account_move_pp(k - 1, "dk", "start")`` is added to the base the *Rechnungszins*
    is credited on and ``account_move_pp(k - 1, "dk", "end")`` after it.
    """
    if k < 0 or k > k_conv():
        return 0.0
    if k == 0:
        return av_open_pp()
    if account_move_columns():                                       # noqa: F821
        base = (dk_pp(k - 1) + prem_to_av_pp(k - 1)
                + account_move_pp(k - 1, "dk", "start"))             # noqa: F821
        return (base * (1.0 + int_rate("res"))
                + account_move_pp(k - 1, "dk", "end"))               # noqa: F821
    return (dk_pp(k - 1) + prem_to_av_pp(k - 1)) * (1.0 + int_rate("res"))


def surplus_acct_pp(k):
    """U(k): the *Überschussguthaben* per policy at the start of period k.

    *Verzinsliche Ansammlung*: the declared surplus accrues in a second account beside the
    *Deckungskapital* and bears the declared rate.  Extinguished from ``k_conv() + 1``.
    Where the core's ``account_move_columns()`` names a movement of the account
    ``surplus_acct``, the year's ``start`` movements, which bear the declared rate in
    :func:`int_surplus_pp`, and its ``end`` movements are added.
    """
    if k < 0 or k > k_conv():
        return 0.0
    if k == 0:
        return av_sur_pp_init()
    if account_move_columns():                                       # noqa: F821
        return (surplus_acct_pp(k - 1) + account_move_pp(k - 1, "surplus_acct", "start")  # noqa: F821
                + int_surplus_pp(k - 1)
                + account_move_pp(k - 1, "surplus_acct", "end"))     # noqa: F821
    return surplus_acct_pp(k - 1) + int_surplus_pp(k - 1)


def av_total_pp(k):
    """A(k) = D(k) + U(k): the total account value per policy at the start of period k.

    The death benefit, the base of the *Rückkaufswert* and of the transfer value, and the
    quantity the *Beitragsgarantie* is compared with at *Rentenbeginn*.  **Zero for
    ``k > k_conv()``**: the account is extinguished at conversion, which is why a death in
    the payout phase pays nothing outside the *Rentengarantiezeit*.

    **Named ``av_total_pp`` and not ``av_pp``.**  Across delib ``av_pp`` is the *principal*
    balance alone — the *Deckungskapital* on ``RV_DE_S``, ``Index_DE_S`` and ``Basis_DE_S``,
    the *Fondsguthaben* on ``FRV_DE_S`` — with the *verzinsliche Ansammlung* beside it as
    ``av_sur_pp``.  This model's two balances are :func:`dk_pp` and :func:`surplus_acct_pp`,
    and what the benefits are struck on is their **sum**, which is a third quantity: giving
    it the name ``av_pp`` would make ``result_cf()``'s account column mean one thing here
    and another on the model this one inherits the recursion from.
    """
    return dk_pp(k) + surplus_acct_pp(k)


def av_total_pp_at(k, timing):
    """The account value per policy at a point inside period k.

    ``"BEF_PREM"``
        A(k), before the year's contribution is credited.

    ``"AFT_PREM"``
        A(k) + S(k), after the *Sparbeitrag* and before interest — the base the year's
        interest is credited on — and the movements of both accounts at the year's start
        where the core's ``account_move_columns()`` names one.

    ``"AFT_INT"``
        A(k+1), after interest and before the decrements act.  This is what a death,
        surrender or transfer benefit of period k is struck on, because the decrements act
        at the end of the year after crediting and an exiting policy takes the full year's
        interest.
    """
    if timing == "BEF_PREM":
        return av_total_pp(k)
    if timing == "AFT_PREM":
        if account_move_columns():                                   # noqa: F821
            return (av_total_pp(k) + prem_to_av_pp(k)
                    + account_move_pp(k, "dk", "start")              # noqa: F821
                    + account_move_pp(k, "surplus_acct", "start"))   # noqa: F821
        return av_total_pp(k) + prem_to_av_pp(k)
    if timing == "AFT_INT":
        return av_total_pp(k + 1)
    raise ValueError("invalid timing")


def av_total_at(k, timing):
    """The aggregate account value inside projection year k.

    ``av_total_pp_at(k, timing) x pols_if(12k)``, weighted on the count at the **start of
    the year**, which is where the contribution is credited and what the account's own
    roll-forward is stated on.  The per-policy balances are annual — one contribution, two
    charges and one interest credit a year — so this is too.
    """
    return av_total_pp_at(k, timing) * pols_if(12 * k)


def guar_carve_out_pp(k):
    """kappa(k): the biometric-rider carve-out from the guarantee in period k.

    ``min(rider_prem_pp(), 0.20 x (E + Z + extra + rider))``.  Contributions used to insure
    reduced earning capacity or a survivor's benefit are excluded from the
    *Beitragserhaltungszusage*, but only up to a share of total contributions, so raising
    ``rider_prem_pp`` past the cap does **not** shrink the guarantee any further.  Model
    point 9 sits exactly at the cap: 400,00 € of rider premium on a 1 200,00 € contribution
    carves out 240,00 € and no more.
    """
    if not is_accum_y(k):
        return 0.0
    total = (eigenbeitrag_pp(k) + zulage_pp(k) + contrib_extra_paid_pp(k)
             + rider_prem_pp())
    return min(rider_prem_pp(), param("guar_carve_out_cap") * total)       # noqa: F821


def guar_pp(k):
    """G(k): the *Beitragsgarantie* accumulator per policy at the start of period k.

    ``G(k+1) = G(k) + E(k) + Z(k) + contrib_extra_paid_pp(k) - kappa(k)`` while ``k <=
    k_conv()``, frozen thereafter, the contributions paid in the year.  Three things this
    encodes.  It counts **Zulagen credited**, in the year they are credited, not entitlements in the year they are earned.  It counts
    **unsubsidised** contributions too, because the undertaking is on the
    *Altersvorsorgebeiträge* paid in and does not distinguish the pools.  And it never
    counts interest: the guarantee is nominal.  The movements of period ``k - 1`` that move
    the guarantee, the core's ``account_move_guar_pp(k - 1)``, are added where
    ``account_move_columns()`` names one.
    """
    if k < 0:
        return 0.0
    if k == 0:
        return guar_pp_init()
    if k - 1 > k_conv():
        return guar_pp(k - 1)
    out = (guar_pp(k - 1) + eigenbeitrag_pp(k - 1) + zulage_pp(k - 1)
           + contrib_extra_paid_pp(k - 1) - guar_carve_out_pp(k - 1))
    if account_move_columns():                                       # noqa: F821
        return out + account_move_guar_pp(k - 1)                     # noqa: F821
    return out


def garantieluecke_pp(k):
    """The running *Garantielücke*, ``max(0, G(k) - A(k))``.  **A diagnostic.**

    Positive in the early durations of any charged contract — the anchor opens at
    358,94 € — and normally closing later as interest accrues.  The *Beitragsgarantie* is
    tested **once**, at *Rentenbeginn*, so this number affects **no** benefit: flooring
    :func:`db_pp`, :func:`cv_pp` or :func:`transfer_value_pp` at the guarantee is a listed
    pitfall and would misstate every early-duration exit.  It is published so that a reader
    sees the fact rather than infers it.
    """
    return max(0.0, guar_pp(k) - av_total_pp(k))


def pool_gefoerdert_pp(k):
    """Cumulative **subsidised** contributions credited up to period k, per policy.

    The saver's own contribution plus the Zulagen — the money whose benefit is taxed in
    full under § 22 Nr. 5 with no *Ertragsanteil*.  **Contributions only**: the model does
    not apportion investment return between the two pools, which a real
    *Leistungsmitteilung* must do, and says so rather than pretending otherwise.  The
    movements of the core's account ``pool_gefoerdert`` in period k,
    :func:`account_moved_pp`, are added where ``account_move_columns()`` names one.
    """
    if k < 0:
        return 0.0
    add = eigenbeitrag_pp(k) + zulage_pp(k)
    if account_move_columns():                                       # noqa: F821
        add = add + account_moved_pp(k, "pool_gefoerdert")
    return add if k == 0 else pool_gefoerdert_pp(k - 1) + add


def pool_ungefoerdert_pp(k):
    """Cumulative **unsubsidised** contributions credited up to period k, per policy.

    Money paid into the same contract above the § 10a ceiling.  It enters the account and
    the *Beitragsgarantie* but draws no Zulage, and its benefit falls under the ordinary
    private-annuity rules rather than § 22 Nr. 5 — so a single Riester contract can carry
    two tax regimes at once and the provider must track the pools for the life of the
    contract.  Model point 8 is the cell that exercises it.  The movements of the core's
    account ``pool_ungefoerdert`` in period k, :func:`account_moved_pp`, are added where
    ``account_move_columns()`` names one.
    """
    if k < 0:
        return 0.0
    add = contrib_extra_paid_pp(k)
    if account_move_columns():                                       # noqa: F821
        add = add + account_moved_pp(k, "pool_ungefoerdert")
    return add if k == 0 else pool_ungefoerdert_pp(k - 1) + add


# === conversion at Rentenbeginn


def slueb_pp():
    """The *Schlussüberschussanteil* declared at *Rentenbeginn*, per policy.

    ``slueb_rate`` of the contributions credited over the life of the contract, which is
    ``guar_pp(k_conv() + 1)`` where no rider carve-out ran before the valuation date — the
    guarantee accumulator is exactly that sum, opening balance included.  It is **counted
    toward the guarantee**, which is the provider-favourable reading of a question the
    German corpus does not settle; excluding it, and the *Bewertungsreserven* share with
    it, raises the projected guarantee cost by their whole amount.

    Stated entitlement: where ``term_bonus_pp_init`` is above 0 on a contract before
    *Rentenbeginn* (``k_conv() >= 0``), the entitlement already reached at the valuation
    date is a stock of the contract. It replaces the part the rate derives from the
    contributions credited before the valuation date, ``guar_pp_init()``, and only the
    contributions credited after it, ``guar_pp(k_conv() + 1) - guar_pp_init()``, earn further
    entitlement at ``slueb_rate``. The result is ``term_bonus_pp_init + slueb_rate x
    (guar_pp(k_conv() + 1) - guar_pp_init())``. On the neutral value 0, on a point in payment
    at the valuation date and on a point whose start lies before it, the result is the rate
    on the whole guarantee accumulator as before, and no error is raised.
    """
    base = param("slueb_rate") * guar_pp(k_conv() + 1)               # noqa: F821
    stated = float(model_point()["term_bonus_pp_init"])
    if stated <= 0.0 or k_conv() < 0:
        return base
    return stated + param("slueb_rate") * (guar_pp(k_conv() + 1)    # noqa: F821
                                           - guar_pp_init())


def bewres_pp():
    """The *Bewertungsreserven* share allocated at *Rentenbeginn*, per policy.

    ``bwr_rate`` of the account at conversion, the individual entitlement to the
    half participation in unrealised gains that section 153 (3) VVG gives on
    termination. Like the Schlussueberschussanteil it is counted toward the guarantee
    here, and the level is a standardization.

    Sockel (base amount): where ``sockel_pp_init`` is above 0 on a contract before
    *Rentenbeginn* (``k_conv() >= 0``), the share is not less than that base amount,
    ``max(bwr_rate x (D(T) + S(T) + U(T)), sockel_pp_init)``, with T = k_conv(). The base
    amount is owed whatever the level of the reserves and is credited against the
    participation. On the neutral value 0, on a point in payment at the valuation date
    and on a point whose start lies before it, the share is the rate alone, as before,
    and no error is raised. No other cell changes: account_conv_pp() reads this cell
    as before, and the amount counts toward the guarantee as before.
    """
    T = k_conv()
    share = param("bwr_rate") * (dk_pp(T) + prem_to_av_pp(T)         # noqa: F821
                                 + surplus_acct_pp(T))               # noqa: F821
    sockel = float(model_point()["sockel_pp_init"])
    if sockel <= 0.0 or T < 0:
        return share
    return max(share, sockel)


def account_conv_pp():
    """The account available at *Rentenbeginn* before the guarantee is applied, per policy.

    ``D(T) + S(T) + U(T) + slueb_pp() + bewres_pp()``.  ``S(T)`` is there because the final
    contribution year's Zulage is credited **in** the conversion year; no interest is
    credited in the conversion year, because the account is converted at the start of it.
    """
    T = k_conv()
    return (dk_pp(T) + prem_to_av_pp(T) + surplus_acct_pp(T)
            + slueb_pp() + bewres_pp())


def capital_conv_pp():
    """V: the capital actually converted at *Rentenbeginn*, per policy.

    ``max(account_conv_pp(), guar_pp(k_conv() + 1))`` — the *Beitragserhaltungszusage*
    applied, once, at the only moment the AltZertG requires it.  Where the account falls
    short the insurer makes up the difference out of its own funds; that difference is
    :func:`garantieluecke_conv_pp`.
    """
    return max(account_conv_pp(), guar_pp(k_conv() + 1))


def garantieluecke_conv_pp():
    """Lambda: the *Garantielücke* the insurer funds at *Rentenbeginn*, per policy.

    ``max(0, guar_pp(k_conv() + 1) - account_conv_pp())``.  **The product's signature
    output**: it is the realised cost of the 100 % *Beitragsgarantie* on this path, and it
    is a *declared-rate* question rather than a *Rechnungszins* question — model point 11
    is the anchor on a 0,50 % declared rate and exists to make that visible.  The
    deterministic path reports it on one scenario; a time-value-of-options-and-guarantees
    calculation would re-evaluate the crediting rule per stochastic scenario, and the two
    scenarios shipped are a sensitivity rather than a distribution.
    """
    return max(0.0, guar_pp(k_conv() + 1) - account_conv_pp())


def ann_factor():
    """a-double-dot: the present value at *Rentenbeginn* of the annuity of 1 euro a year on the
    **first-order** basis of the conversion, the core's ``annuity_pv(rf_start_mth(),
    "annuity")``.

    The bases of the purpose ``annuity``: the interest ``int_rate("annuity")``, the tariff's
    *Verrentungszins* ``annuity_rechnungszins``, and the table of the role
    ``annuity_mort_table`` through the core's access :func:`annuity_mort_access_basis`, its
    keyed access and its age shift by year of birth included, at the point's birth year,
    blended by :func:`mort_tariff_unisex` (``unisex_blend`` at ``unisex_mix_male`` 0.45, the
    same for a man and a woman of equal age and birth year) and at factor 1.00 — the basis the
    market's *Rentenfaktor* is struck on.  The core values the point's annuity on the month
    grid, its rhythm (``annuity_freq``, ``annuity_timing``), its *Rentengarantiezeit*
    ``guarantee_period_m`` certain, its term and its escalation, the monthly rates the
    geometric twelfths of the annual ones, so no Woolhouse correction is taken.  The
    projection's own survivorship, by contrast, runs on the **second-order** basis of the own
    sex at ``annuity_mort_be_factor``; the wedge between the two is the *Risikoüberschuss* in
    payment, which this model does not distribute.
    """
    return annuity_pv(rf_start_mth(), "annuity")                     # noqa: F821


def rf_curr():
    """R_c: the current *Rentenfaktor* on the bases of the purpose ``annuity``.

    ``(1 - rentenfaktor_margin) x rf_unit / (12 x ann_factor())``: the core's factor, euros
    of monthly annuity per ``rf_unit`` = 10 000 € of capital on the present value
    :func:`ann_factor` of 1 euro a year, times the margin as a factor.  The whole
    payout-phase loading — the *Sicherheitsabschlag* and the administration margin — sits in
    this one deduction rather than being taken partly here and partly out of each
    instalment, which would double-count; the insurer's real payout administration is
    instead an explicit expense cash flow.  On the shipped points it lies **below** the
    guaranteed 29,00, so the guarantee binds.

    Override reason: the current factor is struck on the bases of the conversion of the
    tariff, not of a generation, with the margin rentenfaktor_margin as a factor, docs/core.md
    ("The Riester-Rente on the payout of the core")
    """
    return ((1.0 - param("rentenfaktor_margin")) * param("rf_unit")   # noqa: F821
            / (12.0 * ann_factor()))


def rentenfaktor_curr():
    """R_c: the current *Rentenfaktor*, the core's :func:`rf_curr`, which this product
    overrides with its own bases and margin."""
    return rf_curr()                                                 # noqa: F821


def rentenfaktor_applied():
    """R: the *Rentenfaktor* actually applied, the core's :func:`rf_applied` by ``rf_form``.

    ``guar_max``, on every shipped point, the greater of the guaranteed factor
    :func:`rf_guar`, the column ``rf_guar_pp`` (on its neutral 0 the core strikes it at
    ``rf_int``, and on ``rf_int`` 0 at the *Verrentungszins* ``annuity_rechnungszins``), and
    the current :func:`rf_curr`; ``guar_only`` the guaranteed, ``current_only`` the current.
    The German market's own construction: the guaranteed factor is a floor struck at
    inception, and a provider whose current basis has become more generous applies the
    better one.
    """
    return rf_applied()                                              # noqa: F821


def rf_guar_pp():
    """The guaranteed *Rentenfaktor*, euros of monthly annuity per 10 000 € of capital,
    converted to the *Rentenbeginn* the core uses.

    The column ``rf_guar_pp`` is promised for the agreed *Rentenbeginn*,
    :func:`payout_start_mth`. Where the core's :func:`ret_start_mth` differs from it, by a
    shift ``ret_shift_m`` or by a call in the *Abrufphase*, on a contract before its
    *Rentenbeginn*, the factor is ``rf_guar_pp x annuity_pv(agreed) / annuity_pv(actual)``
    with the *Rentenbarwert* ``annuity_pv(., "annuity")`` on the bases of the contract: an
    earlier start lowers it, a later one raises it. Where the column is 0 or less, the
    contract is in payment at the valuation date, has no *Rentenbeginn* on the grid, or the
    start is the agreed one or lies before the frame, it is the column's value.

    Override reason: the guaranteed factor is promised for the agreed *Rentenbeginn* and is
    converted to a shifted one on the contract's annuity bases,
    products/riester_rente/technical-notes.md, "The guaranteed factor at a shifted Rentenbeginn"
    """
    stated = float(model_point()["rf_guar_pp"])                      # noqa: F821
    if stated <= 0.0 or is_payout_init() or not has_ret_start():     # noqa: F821
        return stated
    agreed = payout_start_mth()                                      # noqa: F821
    actual = ret_start_mth()                                         # noqa: F821
    if actual == agreed or actual < 0:
        return stated
    return stated * annuity_pv(agreed, "annuity") / annuity_pv(actual, "annuity")  # noqa: F821


def annuity_month_pp():
    """The monthly annuity instalment per policy at *Rentenbeginn*, in euros: the core's hook
    :func:`payout_guar_pp` times the share annuitised.

    ``capital_conv_pp() x (1 - teilkapital_share) x rentenfaktor_applied() / rf_unit`` — the
    *Rentenfaktor* is quoted per ``rf_unit`` = 10 000 € of capital (a row of
    *param_tariff_type.csv*), which is the German market's convention and the reason a
    factor of 29,00 is a monthly and not an annual amount.  Zero on a commuted contract.
    """
    return payout_guar_pp() * annuitised_share()                     # noqa: F821


def payout_guar_pp():
    """The guaranteed annuity per policy and month the payout of the core pays, before the
    share annuitised: on a point in payment at the valuation date (:func:`is_payout_init`)
    the stated annuity ``annuity_pp_init() / 12``; on a point that converts in the frame,
    ``k_conv() >= 0``, the whole conversion capital times the applied factor,
    ``capital_conv_pp() x rentenfaktor_applied() / rf_unit``; 0.0 on a commuted contract and
    on a point whose start lies before the valuation date without a state in payment, which
    pays no annuity.

    The core's instalments :func:`payout_guar_inst_pp` take :func:`annuitised_share` of it,
    the escalation ``annuity_esc_rate`` and the months of the rhythm ``annuity_freq``.

    Override reason: Riester pays the annuity its conversion strikes, or a Rentner's stated
    annuity, through the payout of the core, docs/core.md ("The Riester-Rente on the payout
    of the core")
    """
    if is_payout_init():                                             # noqa: F821
        return annuity_pp_init() / 12.0                              # noqa: F821
    if k_conv() < 0 or is_kleinbetrag():
        return 0.0
    return capital_conv_pp() * rentenfaktor_applied() / param("rf_unit")  # noqa: F821


def payout_sur_pp():
    """The annuity from surplus per policy and month: ``annuity_sur_pp_init() / 12`` on a point
    in payment at the valuation date.

    On a contract before *Rentenbeginn* it is the allotted bonus annuity,
    ``bonus_annuity_pp_init / 12``, paid from *Rentenbeginn* beside the guaranteed annuity in
    every month, to the annuitised share only. Zero where the contract has no annuity to
    stand beside: where ``k_conv() < 0`` and where the contract is commuted as a
    *Kleinbetragsrente* (:func:`is_kleinbetrag`), whose bonus is paid as its reserve
    (:func:`bonus_capital_ret_pp`) instead. On the neutral value 0.0 of the column it is 0.0.

    Override reason: a Rentner opens with its stated Ueberschussrente, and a contract before
    its Rentenbeginn carries the allotted bonus annuity, docs/core.md ("The Riester-Rente on
    the payout of the core"), products/riester_rente/technical-notes.md, "The allotted bonus
    annuity"
    """
    if is_payout_init():                                             # noqa: F821
        return annuity_sur_pp_init() / 12.0                          # noqa: F821
    if k_conv() < 0 or is_kleinbetrag():                             # noqa: F821
        return 0.0
    return float(model_point()["bonus_annuity_pp_init"]) / 12.0      # noqa: F821


def bonus_capital_ret_pp():
    """The bonus reserve per policy at *Rentenbeginn*: the capital that stands for the allotted
    bonus annuity where it is not paid as an annuity, zero where there is none.

    Zero on a point in payment at the valuation date, on a contract whose start lies before
    the valuation date (``k_conv() < 0``) and where ``bonus_annuity_pp_init`` is 0. Where the
    column ``bonus_res_pp_init`` is above 0 the reserve at the valuation date is accumulated at
    the declared rate ``decl_rate(k)`` of each projection year up to *Rentenbeginn*, that is
    ``bonus_res_pp_init`` times ``(1 + decl_rate(k))`` for each ``k`` in ``range(0, k_conv())``.
    Otherwise the reserve is the value of the bonus annuity at the applied *Rentenfaktor*,
    ``bonus x rf_unit / rentenfaktor_applied()`` with ``bonus = bonus_annuity_pp_init / 12``,
    and zero where that factor is not above 0.

    The reserve is paid at *Rentenbeginn* through :func:`claims_other` in place of the
    annuity share: the share ``1 - annuitised_share()`` beside the *Teilkapitalauszahlung*,
    and the whole reserve beside the *Kleinbetragsrenten-Abfindung*. It is not part of
    :func:`capital_conv_pp`, not of :func:`check_conversion_resid` and not of the reserve.

    Override reason: an allotted bonus annuity stands on its own bonus reserve, which the
    lump sum and the commutation pay out, docs/core.md ("The Riester-Rente on the payout of
    the core"), products/riester_rente/technical-notes.md, "The allotted bonus annuity"
    """
    if is_payout_init() or k_conv() < 0:                             # noqa: F821
        return 0.0
    bonus = float(model_point()["bonus_annuity_pp_init"]) / 12.0     # noqa: F821
    if bonus <= 0.0:
        return 0.0
    res = float(model_point()["bonus_res_pp_init"])                  # noqa: F821
    if res > 0.0:
        value = res
        for k in range(0, k_conv()):                                 # noqa: F821
            value = value * (1.0 + decl_rate(k))                     # noqa: F821
        return value
    f = rentenfaktor_applied()                                       # noqa: F821
    if f <= 0.0:
        return 0.0
    return bonus * param("rf_unit") / f                              # noqa: F821


def payout_capital_pp():
    """The capital at *Rentenbeginn*, the base of the refund ``capital_less_annuity``: the
    stated ``capital_conv_pp_init()`` on a point in payment at the valuation date, the capital
    annuitised :func:`annuity_capital_pp` on a point that converts in the frame, else 0.0.

    Override reason: Riester converts its capital at Rentenbeginn, docs/core.md ("The
    benefits after a death in payment", rule 1)
    """
    if is_payout_init():                                             # noqa: F821
        return capital_conv_pp_init()                                # noqa: F821
    if k_conv() < 0:
        return 0.0
    return annuity_capital_pp()


def survivor_be_factor():
    """The step from the annuitant table to the best estimate of the second life,
    ``annuity_mort_be_factor``, as the annuitant's own in payment (:func:`mort_rate`).

    Override reason: the annuitant table steps up to the best estimate, the item
    annuity_mort_be_factor, products/riester_rente/technical-notes.md:845
    """
    return param("annuity_mort_be_factor")                           # noqa: F821


def is_kleinbetrag():
    """True where the annuity is small enough to be commuted as a *Kleinbetragsrente*.

    The provider may pay the whole capital as an *Abfindung*, without *schädliche
    Verwendung*, where the monthly annuity would not exceed 1.5 % of the monthly
    *Bezugsgröße* of § 18 SGB IV, ``kleinbetrag_threshold_mth`` 59.33 on the 2026 figure.
    Two standardizations sit here and both are stated rather than buried.  The test is
    applied to the annuity **actually payable after the elected lump sum**, which is the
    reading that trips *more* often than the GDV model wording allows; and the threshold is held
    **flat in nominal terms**, while the *Bezugsgröße* is reset annually — on a
    seventeen-year deferral that **understates** the commutation rate, and the direction of
    the error is said out loud.

    The commutation is **computed, not assumed**: the model tests the annuity it has
    actually produced, so the commutation rate on a book is an output rather than an input.
    Given how much of the German Riester book runs at the *Sockelbeitrag*, that is the right
    way round.  A point in payment at the valuation date converted before the frame and is
    never commuted here.
    """
    if is_payout_init():                                             # noqa: F821
        return False
    test = ((1.0 - min(teilkapital_share(), param("teilkapital_cap")))       # noqa: F821
            * capital_conv_pp() / param("rf_unit")                   # noqa: F821
            * rentenfaktor_applied())
    return bool(test <= param("kleinbetrag_threshold_mth"))          # noqa: F821


def teilkapital_pp():
    """The *Teilkapitalauszahlung* paid at *Rentenbeginn*, per policy.

    ``min(teilkapital_share(), teilkapital_cap) x capital_conv_pp()``: the elected share,
    clamped at the statutory 30 %, taken as a lump sum without losing the subsidy.  A larger
    election would be *schädliche Verwendung* of the excess rather than a bigger lump sum,
    so the model caps it rather than modelling the sanction.  **Zero on a commuted
    contract**: an *Abfindung* is the whole capital in one payment, so there is no lump sum
    beside it.
    """
    if is_kleinbetrag():
        return 0.0
    return min(teilkapital_share(), param("teilkapital_cap")) * capital_conv_pp()       # noqa: F821


def annuity_capital_pp():
    """The capital left to annuitise after the elected lump sum, per policy.

    ``capital_conv_pp() - teilkapital_pp()``, and zero on a commuted contract.  The AltZertG
    requires the remainder after the lump sum to buy a **lifelong** benefit with constant or
    rising payments; a falling annuity is not certifiable and a pure drawdown with no
    lifelong element is not either.
    """
    if is_kleinbetrag():
        return 0.0
    return capital_conv_pp() - teilkapital_pp()


def commutation_pp():
    """The *Kleinbetragsrenten-Abfindung* paid at *Rentenbeginn*, per policy.

    The **whole** conversion capital where :func:`is_kleinbetrag` holds, and zero
    otherwise.  It is *förderunschädlich* — no Zulage is repaid — and since 2018 it is taxed
    under the *Fünftelregelung* of § 34 EStG, which is context rather than a cash flow here
    because this model publishes gross liability flows.
    """
    return capital_conv_pp() if is_kleinbetrag() else 0.0


def annuity_pp(k):
    """a(k): the **annual** annuity per policy in payout year k — twelve monthly instalments.

    ``ann_freq x annuity_month_pp()``, ``ann_freq = 12``, level for life.  It does **not** read
    the *Rentengarantiezeit*: the guarantee period changes who is paid and never how
    much, and a model point with no guarantee period pays the *same* annuity to a smaller
    count.  Zero before *Rentenbeginn* and zero on a commuted contract.

    This is a reporting figure and is nobody's payment: the *Rentenfaktor* is quoted in euro
    a **month**, and :func:`annuity_month_pp` is the instalment that is actually paid.
    """
    if not is_payout_y(k) or k >= proj_len_y() or is_kleinbetrag():
        return 0.0
    return param("ann_freq") * annuity_month_pp()                    # noqa: F821


def db_pp(k):
    """The death benefit per policy in period k, **gross** of the *Rückzahlungsbetrag*.

    The account value after the year's interest, ``av_total_pp_at(k, "AFT_INT")``, so there
    is no sum at risk and no *Risikobeitrag* anywhere in the accumulation.  Zero in payout, the
    account having become an annuity.  It is **not** floored at :func:`guar_pp`: the
    *Beitragsgarantie* is tested at *Rentenbeginn* and nowhere else.  On death without a
    transfer to a surviving spouse's own certified contract the provider withholds the
    Zulagen and the § 10a relief and remits them, but that is a tax collection and netting
    it here would understate the insurer's outgo.
    """
    if not is_accum_y(k):
        return 0.0
    return av_total_pp_at(k, "AFT_INT")


def cv_pp(k):
    """The *Rückkaufswert* per policy in period k, gross of the *Rückzahlungsbetrag*.

    ``av_total_pp_at(k, "AFT_INT") x (1 - stornoabzug_rate)``.  The statutory floor is the
    *Deckungskapital* computed on at least five-year cost spreading, which is satisfied by
    construction here because the acquisition charge is spread over exactly five years.
    Not floored at the guarantee.
    """
    if not is_accum_y(k):
        return 0.0
    return av_total_pp_at(k, "AFT_INT") * (1.0 - param("stornoabzug_rate"))       # noqa: F821


def transfer_value_pp(k):
    """The *Anbieterwechsel* transfer value per policy in period k.

    ``max(0, av_total_pp_at(k, "AFT_INT") - charge_transfer_pp_once)``: the full account less
    a flat charge, with **no** *Stornoabzug*.  That is the whole economic difference between a
    transfer and a surrender, and collapsing the two into one decrement is a listed
    pitfall — it would apply a percentage charge where a flat one belongs and, far worse,
    would attribute the *schädliche Verwendung* consequences of a *Kündigung* to an exit
    that has none.
    """
    if not is_accum_y(k):
        return 0.0
    return max(0.0, av_total_pp_at(k, "AFT_INT")
               - param("charge_transfer_pp_once"))                   # noqa: F821


def transfer_out_rate(t):
    """The monthly rate of the agreed transfer out: 1.0 in the month :func:`transfer_out_m`
    falls in, where :func:`transfer_allowed` is 1 and the month is an accumulation month
    (:func:`is_accum`), else 0.0.

    The whole in-force cohort of the model point leaves in that one month, beside its deaths
    and lapses (the core's :func:`pols_exit_other`), so the rate is 1.0 there and 0.0 in every
    other month, never for 0 (never), for a past event, or where the transfer is not allowed.

    Override reason: an agreed transfer out is a further exit of the whole contract to another
    provider, products/riester_rente/technical-notes.md, "The agreed transfer out"
    """
    if (transfer_allowed() == 1                                      # noqa: F821
            and event_falls(transfer_out_m(), t)                     # noqa: F821
            and is_accum(t)):
        return 1.0
    return 0.0


def transfer_out_pp(t):
    """The payment per transferred contract in month t, outgo positive in the column
    ``transfer_out``: the *Anbieterwechsel* transfer value :func:`transfer_value_pp` of the
    projection year of t, the whole account of the year less the flat charge of the tariff
    (``charge_transfer_pp_once``), with no *Stornoabzug* and no subsidy consequence.

    0.0 where :func:`transfer_out_rate` is 0.0, so no payment falls on any other month.
    Zulagen are not reclaimed on it.

    Override reason: an agreed transfer out pays the transfer value of the contract into the
    result column ``transfer_out``, products/riester_rente/technical-notes.md, "The agreed
    transfer out"
    """
    if transfer_out_rate(t) == 0.0:                                  # noqa: F821
        return 0.0
    return transfer_value_pp(proj_year(t))                           # noqa: F821


def exit_other_columns():
    """The further exits of the contract: the agreed transfer out to another provider, where
    :func:`transfer_allowed` is 1 and ``event_acts(transfer_out_m())``, the entry
    ``("transfer_out", transfer_out_rate, transfer_out_pp, "transfer_out")``; ``()`` on every
    other point, the neutral values included.

    The survivors of the transfer's month leave at its end, after the deaths and the lapses
    of that month, and the payment stands in the result column ``transfer_out``, not in
    ``claims_transfer``, which stays the product's own *Anbieterwechsel* decrement.

    Override reason: a change of provider is a further exit of the whole contract that pays
    its transfer value into the result column ``transfer_out``, products/riester_rente/technical-notes.md, "The agreed transfer out"
    """
    if transfer_allowed() == 1 and event_acts(transfer_out_m()):    # noqa: F821
        return (("transfer_out", transfer_out_rate, transfer_out_pp, "transfer_out"),)  # noqa: F821
    return ()


def exit_charge_pp(t):
    """The charge the insurer retains on the month's exits — an **aggregate**, not per policy.

    ``stornoabzug_rate x A(k+1) x pols_lapse(t) + min(charge_transfer_pp_once, A(k+1)) x
    pols_transfer(t)``, with ``A(k+1)`` the **annual** end-of-year account value every exit
    of that contract year is struck on.  It is the residue that keeps the account
    roll-forward exact: the account released by an exiting policy either leaves as a benefit
    or stays with the insurer as this charge, and :func:`check_av_roll_fwd` closes only when
    both are counted.  The name keeps the ``_pp`` suffix of the notes' own symbol table.
    """
    if not is_accum(t):
        return 0.0
    a = av_total_pp_at(proj_year(t), "AFT_INT")
    return (param("stornoabzug_rate") * a * pols_lapse(t)            # noqa: F821
            + min(param("charge_transfer_pp_once"), a) * pols_transfer(t))       # noqa: F821


def claim_kinds():
    """The six benefit kinds of :func:`claims`, in the order of its total.

    Every kind is paid in the **month** it falls; the per-policy amounts behind three of
    them are **annual**, struck at the end of the contract year, because that is where the
    account is struck.  So the month decides when a benefit is paid and not how much, and a
    contract year's exits release exactly what the annual-step model released.

    Override reason: the claims are death, lapse, transfer, lump sum, commutation and
    annuity, products/riester_rente/technical-notes.md:165
    """
    return ("DEATH", "LAPSE", "TRANSFER", "LUMPSUM", "COMMUTATION", "ANNUITY")


def term_bonus_exit_pp(k):
    """The pro-rata *Schlussueberschuss* entitlement paid on an exit before *Rentenbeginn*,
    per policy, in projection year k.

    The stated terminal bonus ``term_bonus_pp_init`` times the share of the contract
    months from issue to *Rentenbeginn*, ``ret_start_mth()``, that are completed at the end
    of year k, ``12 x (duration_m_init() // 12 + k + 1)``, capped at 1. A death or a
    surrender in the year therefore releases the entitlement reached at that date. No
    *Stornoabzug* is taken on it. It is zero where the stated bonus is 0, where the year is
    not an accumulation year (:func:`is_accum_y`), and where ``ret_start_mth()`` is not
    positive; on the neutral value no cell is read beyond the model point and no error is
    raised. :func:`db_pp`, :func:`cv_pp`, the transfer value and the account do not carry
    it: it is paid on top of them through :func:`benefit_death_pp` and
    :func:`benefit_lapse_pp`.

    Override reason: an exit before Rentenbeginn pays the pro-rata share of the stated
    terminal bonus, products/riester_rente/technical-notes.md, "The pro-rata terminal bonus
    on an exit"
    """
    stated = float(model_point()["term_bonus_pp_init"])
    if stated <= 0.0 or not is_accum_y(k):
        return 0.0
    total = ret_start_mth()                                          # noqa: F821
    if total <= 0:
        return 0.0
    elapsed = 12 * (duration_m_init() // 12 + k + 1)                 # noqa: F821
    return stated * min(1.0, elapsed / total)


def bonus_capital_exit_pp(k):
    """The bonus reserve per policy paid on an exit before *Rentenbeginn* in projection year k,
    the *Bonusdeckungskapital* of an allotted bonus annuity, which is the client's own cover.

    Zero where ``is_accum_y(k)`` is false and where ``bonus_annuity_pp_init`` is 0, so the
    neutral value raises no error. Where the column ``bonus_res_pp_init`` is above 0 the
    reserve is carried from the valuation date at the declared rate of each year up to the
    end of the exit year: ``bonus_res_pp_init`` times ``(1 + decl_rate(j))`` for each ``j`` in
    ``range(0, k + 1)``. Otherwise it is the value of the bonus annuity at the applied
    *Rentenfaktor*, :func:`bonus_capital_ret_pp`. It is paid in full on a death or a
    surrender, through :func:`benefit_death_pp` and :func:`benefit_lapse_pp`, and is not part
    of :func:`db_pp`, :func:`cv_pp`, :func:`transfer_value_pp` or the account. Nothing of it
    takes the *Stornoabzug*, and :func:`check_av_roll_fwd_resid` deducts it from the releases.

    Override reason: an allotted bonus annuity is the client's own cover, so a death or a
    surrender before *Rentenbeginn* pays its full bonus reserve,
    products/riester_rente/technical-notes.md, "The bonus reserve on an exit"
    """
    if not is_accum_y(k):                                            # noqa: F821
        return 0.0
    bonus = float(model_point()["bonus_annuity_pp_init"])            # noqa: F821
    if bonus <= 0.0:
        return 0.0
    res = float(model_point()["bonus_res_pp_init"])                  # noqa: F821
    if res > 0.0:
        value = res
        for j in range(0, k + 1):
            value = value * (1.0 + decl_rate(j))                     # noqa: F821
        return value
    return bonus_capital_ret_pp()                                    # noqa: F821


def benefit_death_pp(t):
    """The benefit paid at the end of the month of death: in accumulation the account value
    ``db_pp(proj_year(t))``, plus the pro-rata terminal bonus :func:`term_bonus_exit_pp` of
    the year where that is above 0, plus the bonus reserve :func:`bonus_capital_exit_pp` of
    the year where that is above 0; gross of the Rueckzahlungsbetrag. In payout the core's
    refund :func:`annuity_refund_pp` by ``annuity_death_form``, 0 for ``guarantee_period``
    and ``none``, whose guarantee runs on in :func:`pols_annuity_pay` instead.

    Override reason: a death pays the contract year's ``db_pp(k)``,
    products/riester_rente/technical-notes.md:877, plus the pro-rata terminal bonus of the
    exit, products/riester_rente/technical-notes.md, "The pro-rata terminal bonus on an exit",
    plus the bonus reserve of the exit, products/riester_rente/technical-notes.md, "The bonus
    reserve on an exit", and in payment the refund of the core's form, docs/core.md ("The
    benefits after a death in payment")
    """
    if is_accum(t):
        value = db_pp(proj_year(t))
        extra = term_bonus_exit_pp(proj_year(t))                     # noqa: F821
        if extra != 0.0:
            value = value + extra
        cap = bonus_capital_exit_pp(proj_year(t))                    # noqa: F821
        if cap != 0.0:
            value = value + cap
        return value
    return annuity_refund_pp(t)                                      # noqa: F821


def benefit_lapse_pp(t):
    """The surrender value on a cancellation, ``cv_pp(proj_year(t))``, plus the pro-rata
    terminal bonus :func:`term_bonus_exit_pp` of the year where that is above 0, plus the
    bonus reserve :func:`bonus_capital_exit_pp` of the year where that is above 0.

    Net of the *Stornoabzug* and gross of the Rueckzahlungsbetrag. The pro-rata terminal
    bonus and the bonus reserve take no *Stornoabzug*.

    Override reason: a surrender pays the contract year's ``cv_pp(k)``,
    products/riester_rente/technical-notes.md:878, plus the pro-rata terminal bonus of the
    exit, products/riester_rente/technical-notes.md, "The pro-rata terminal bonus on an exit",
    plus the bonus reserve of the exit, products/riester_rente/technical-notes.md, "The bonus
    reserve on an exit"
    """
    value = cv_pp(proj_year(t))
    extra = term_bonus_exit_pp(proj_year(t))                         # noqa: F821
    if extra != 0.0:
        value = value + extra
    cap = bonus_capital_exit_pp(proj_year(t))                        # noqa: F821
    if cap != 0.0:
        value = value + cap
    return value


def claims_other(t, kind):
    """Benefit outgo in month t of the kinds beside death and lapse.

    ``"TRANSFER"``
        the *Anbieterwechsel* transfer value, a **separate** decrement from surrender with
        no *Stornoabzug* and no subsidy consequence.

    ``"LUMPSUM"``
        the *Teilkapitalauszahlung* at *Rentenbeginn*, on ``pols_conv()``, in the
        conversion **month** only. Where the contract allots a bonus annuity
        (:func:`bonus_capital_ret_pp` above 0) and is not commuted, the share of its bonus
        reserve that is not annuitised, ``1 - annuitised_share()``, is paid beside it, on the
        same count and in the same month.

    ``"COMMUTATION"``
        the *Kleinbetragsrenten-Abfindung* at *Rentenbeginn*, on ``pols_conv()``, in the
        conversion month only. Where the contract allots a bonus annuity and is commuted, the
        whole bonus reserve is paid beside it, on the same count. A contract pays this **or**
        a lump sum and an annuity, never both.

    ``"ANNUITY"``
        the guaranteed instalment of the core's payout, ``claims_annuity(t) +
        claims_guarantee(t)``: the instalment :func:`payout_guar_inst_pp` on the annuitants
        alive, :func:`pols_payout`, and on the run-off of the *Rentengarantiezeit*,
        :func:`pols_guar_runoff`, together :func:`pols_annuity_pay`.  The instalment from
        surplus and the survivor's annuity are the columns ``claims_annuity_bonus`` and
        ``claims_survivor``, which :func:`annuity_outgo` pays.

    Raises ``ValueError`` for any other kind.

    Override reason: the transfer, the lump sum, the commutation and the annuity are paid on
    their own counts, ``pols_transfer``, ``pols_conv`` and the core's count in payment,
    products/riester_rente/technical-notes.md:879, :668, :669 and :670
    """
    if kind == "TRANSFER":
        return transfer_value_pp(proj_year(t)) * pols_transfer(t)
    if kind == "LUMPSUM":
        if t != t_conv():
            return 0.0
        extra = bonus_capital_ret_pp()                               # noqa: F821
        if extra == 0.0 or is_kleinbetrag():                         # noqa: F821
            return teilkapital_pp() * pols_conv()
        return (teilkapital_pp() * pols_conv()
                + extra * (1.0 - annuitised_share()) * pols_conv())  # noqa: F821
    if kind == "COMMUTATION":
        if t != t_conv():
            return 0.0
        extra = bonus_capital_ret_pp()                               # noqa: F821
        if extra == 0.0 or not is_kleinbetrag():                     # noqa: F821
            return commutation_pp() * pols_conv()
        return commutation_pp() * pols_conv() + extra * pols_conv()
    if kind == "ANNUITY":
        return claims_annuity(t) + claims_guarantee(t)               # noqa: F821
    raise ValueError("invalid kind")


def prem_inst_pp(t):
    """The saver's own contribution per policy in month t, or zero.

    ``eigenbeitrag_paid_pp(k) + contrib_extra_paid_pp(k)`` in the month the year's
    contribution falls due and zero in the other eleven, the contributions paid in the
    year: the *Eigenbeitrag* **after** the *Ratenzuschlag*, plus any unsubsidised contribution.  It excludes the Zulagen, which
    are :func:`zulagen`, and it excludes ``rider_prem_pp``, which is the biometric rider's
    premium and belongs to the rider's own liability rather than to this one.

    **The contribution keeps the annual grid, and the *Ratenzuschlag* is the reason.** A
    fractionated payment mode is priced by loading the amount — that is what
    :func:`prem_freq_load` is — rather than by moving the contribution year, and the account
    the contribution is credited to is struck per year.  The core's :func:`premiums` weights
    it by the count at the start of the projection year, which is the annual-step model's
    own ``l(k)``, and that column sums over a year to that model's premium income exactly.

    Override reason: the contribution is the *Eigenbeitrag* after the *Ratenzuschlag* plus
    the unsubsidised extra, due once a year, products/riester_rente/technical-notes.md:884
    """
    if not prem_due(t):
        return 0.0
    k = proj_year(t)
    return eigenbeitrag_paid_pp(k) + contrib_extra_paid_pp(k)


def premiums(t):
    """Premium income at the **start** of month t: the core's ``prem_inst_pp(t) x
    pols_prem(t)``, and the premiums of the riders, the core's ``rider_premiums(t)``, where
    they are not 0.

    The class's own column :func:`rider_prem_pp` stays what it is, the part of the
    contribution applied to a biometric rider, which the *Beitragsgarantie* carves out
    (:func:`guar_carve_out_pp`); it is inside the contribution and no premium beside it.  The
    core's rider premium is a premium paid beside the contribution, 0 on the core's hook: it
    enters no account and no guarantee, and ``net_cf`` takes it as income through this column.
    Where an entry of the core's account movements or further exits pays into ``premiums``
    (a *Zuzahlung*), its payment ``column_payment(t, "premiums")`` is added, as in the core.

    Override reason: a rider's premium of the core is paid beside the contribution,
    docs/core.md ("The riders")
    """
    out = prem_inst_pp(t) * pols_prem(t)                             # noqa: F821
    rider = rider_premiums(t)                                        # noqa: F821
    if rider != 0.0:
        out = out + rider
    if "premiums" in payment_columns():                              # noqa: F821
        return out + column_payment(t, "premiums")                   # noqa: F821
    return out


def net_cf(t):
    """The net liability cash flow of month t, **income positive**: the core's statement,
    less the riders' benefits ``claims_rider(t)`` where they are not 0.

    ``premiums(t) + income_other(t)``, the riders' premiums inside ``premiums``, less each of
    ``claims(t, kind)``, ``annuity_outgo(t)``, ``expenses(t)`` and ``commissions(t)`` in the
    core's order, then less ``claims_rider(t)``, which :func:`net_cf_outgo_columns` names last;
    behind it, as in the core, the payments of the account movements and the further exits,
    ``payment_cf`` of each column of ``payment_columns()`` but ``premiums``, which
    :func:`premiums` carries, and with no entry no term.

    Override reason: a rider's benefit is an outgo of the statement beside the claims,
    docs/core.md ("The riders")
    """
    out = premiums(t) + income_other(t)                              # noqa: F821
    for kind in claim_kinds():                                       # noqa: F821
        out = out - claims(t, kind)                                  # noqa: F821
    out = out - annuity_outgo(t) - expenses(t) - commissions(t)      # noqa: F821
    benefit = claims_rider(t)                                        # noqa: F821
    if benefit != 0.0:
        out = out - benefit
    for column in payment_columns():                                 # noqa: F821
        if column != "premiums":
            out = out + payment_cf(t, column)                        # noqa: F821
    return out


def annuity_outgo(t):
    """The annuity outgo beside the claim kinds: the core's instalment from surplus
    ``claims_annuity_bonus(t)`` and its survivor's annuity ``claims_survivor(t)``.

    Both are 0 in every month on a point ahead of its annuity, which converts no surplus in
    payment and states no second life; a Rentner's *Überschussrente* and a survivor's annuity
    enter :func:`net_cf` here.

    Override reason: the Ueberschussrente and the survivor's annuity of the core's payout are
    outgo beside the six claim kinds, docs/core.md ("The Riester-Rente on the payout of the
    core")
    """
    return claims_annuity_bonus(t) + claims_survivor(t)              # noqa: F821


def zulagen(t):
    """The state *Zulage* income in month t, an inflow: ``zulage_pp(k) x l(t)``, once a year.

    **A contribution with a different payer**, published in its own column and never folded
    into :func:`premiums`.  It is paid by the ZfA to the provider, credited to the
    contract, counted in the *Beitragsgarantie* and invested; it never reaches the saver's
    bank account and it never appears with a negative sign.  On the low-income model points
    it is the **majority** of the contribution, which is the whole economics of the product
    and is invisible in a statement that nets it against the premium.

    The ZfA pays the provider **once a year**, so this is not fractionated on any payment
    mode and falls in the month :func:`zulage_lag_mth_in_year` of a projection year, the
    first on the core item, the month of the *Eigenbeitrag*.  ``zulage_pp(k_conv())`` is
    non-zero, so the conversion year carries the last contribution year's subsidy: the
    Zulage's month is not :func:`prem_due`, which ends with the contributions.
    """
    if t % 12 != zulage_lag_mth_in_year():
        return 0.0
    return zulage_pp(proj_year(t)) * pols_if(t)


def int_credited(k):
    """Interest credited to the account in projection year k: ``int_credited_pp(k) x l(12k)``.

    **Reported, not summed into** :func:`net_cf`: it is money moving inside the account,
    not across the insurer's boundary — and on the monthly grid it is not a column of
    :func:`result_cf` at all, because it moves once a *Versicherungsjahr* and belongs with
    the two balances in :func:`result_acct`.  It is published because the account
    roll-forward is unreadable without it and because the guarantee's cost is entirely a
    question of how it compares with the contributions the guarantee accumulates.
    """
    return int_credited_pp(k) * pols_if(12 * k)


def expenses_acq(t):
    """The acquisition expense ``expense_acq_pp_once + expense_acq_bsum_once x beitragssumme()``
    at issue.

    Only on new business, ``is_new_business()``.  All expense components are **[std]**
    because no German insurer publishes a unit cost; the commission is excluded.

    Override reason: the acquisition expense is a fixed amount plus a rate on the
    *Beitragssumme* at issue, products/riester_rente/technical-notes.md:640
    """
    if t == 0 and is_new_business():
        return (param("expense_acq_pp_once") * stamm_factor()        # noqa: F821
                + param("expense_acq_bsum_once")                     # noqa: F821
                * beitragssumme()) * pols_if(0)
    return 0.0


def stamm_factor():
    """The share of a rule that falls once per contract and not per slice: 1.0 on the
    *Stammscheibe* of the contract, 0.0 on every other slice.

    ``is_stamm_slice()`` read as a factor, so that a per-contract expense is multiplied by it
    and the slices that are not the *Stammscheibe* (a *Dynamik*, a *Zuzahlung*, a *Nachversicherung*
    or any other slice) carry none of it. A point of the slice ``stamm`` is 1.0, and no error is
    raised on any point.

    Read by :func:`expenses_acq` and :func:`expenses_maint`, the per-policy expenses that the
    insurer incurs once per contract, docs/core.md, "The contract and its slices", rule 2.
    """
    return 1.0 if is_stamm_slice() else 0.0                          # noqa: F821


def expenses_maint(t):
    """Maintenance in accumulation plus the annuity expense in payout, in month t.

    A **twelfth** of the annual per-policy maintenance ``expense_admin_pp_ann``, inflating at
    ``expense_infl`` on **contract** duration and stepping on the anniversary, on the
    in-force, in accumulation only; and a twelfth of ``expense_annuity_pp_ann`` per annuitant
    actually paid, in payout.  The maintenance figure carries the Zulage administration —
    the *Dauerzulageantrag*, the annual data exchange with the ZfA and the
    *Leistungsmitteilung* — which is a real and product-specific cost.  A policy that exits
    in the fourth month of a contract year now bears four twelfths of that year's
    maintenance rather than the whole of it.  Both per-policy figures are once per contract,
    so each is multiplied by :func:`stamm_factor` and the slices that are not the
    *Stammscheibe* bear none of them; the settlement expense of :func:`expenses_claim` stays
    on every slice.

    Override reason: maintenance falls on the in-force in accumulation,
    products/riester_rente/technical-notes.md:887, and the annuity expense on the
    annuitants paid, products/riester_rente/technical-notes.md:888
    """
    maint = (param("expense_admin_pp_ann") * stamm_factor() / 12.0  # noqa: F821
             * inflation_factor(t)
             * pols_if(t)) if is_accum(t) else 0.0
    return (maint + param("expense_annuity_pp_ann")                  # noqa: F821
            * stamm_factor() / 12.0 * pols_annuity_pay(t))


def expenses_claim(t):
    """``expense_claim_pp_once`` per death, surrender or transfer, whole in the month of the event.

    Override reason: the claim expense is an amount per death, surrender or transfer,
    products/riester_rente/technical-notes.md:889
    """
    return param("expense_claim_pp_once") * (pols_death(t) + pols_lapse(t)       # noqa: F821
                                          + pols_transfer(t))


def comm_init_rate():
    """``comm_acq_bsum_once``, the initial commission rate on the *Beitragssumme* **[std]**.

    Paid at issue on a point written at the valuation date.  The initial rate of the generations
    2015 to 2022 sits at the *Höchstzillmersatz*; the generations 2002 to 2012 carry 40 per mille,
    a row of ``param_keyed.csv`` read by :func:`param`.  **The cash leaves at issue while the
    charge is recovered over five years**, and that gap is the new-business strain the insurer
    carries.  The commission
    is a **separate** column from :func:`expenses` and :func:`net_cf` subtracts each exactly
    once.

    Tariff feature (``docs/core.md``, "The tariff features"): on a ``makler`` point that is not
    a *Nettotarif* the rate is the tariff's own ``comm_acq_bsum_makler``, 40 per mille of the
    *Beitragssumme* in every generation, in place of the generation's ``comm_acq_bsum_once``.
    On a ``direkt`` point that is not a *Nettotarif* no initial commission is paid: the rate is 0.
    On a *Nettotarif* no initial commission is paid on any sales channel or in any generation:
    the rate is 0. A ``standard`` point keeps the generation's rate.

    Override reason: the initial commission is ``comm_acq_bsum_once`` of the *Beitragssumme* at
    issue, products/riester_rente/technical-notes.md:533, and on a makler point that is not a
    Nettotarif its own ``comm_acq_bsum_makler``, and on a direkt point, and on a Nettotarif,
    none
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if sales_channel() == "makler":                                  # noqa: F821
        return param("comm_acq_bsum_makler")                         # noqa: F821
    if sales_channel() == "direkt":                                  # noqa: F821
        return 0.0
    return param("comm_acq_bsum_once")                               # noqa: F821


def comm_renew(t):
    """``comm_renew_prem_inst`` of the contributions credited in month t **[std]**.

    The *Eigenbeitrag* and the Zulagen alike, because the provider is remunerated on what it
    administers.  The renewal commission is a percentage of a contribution, so it falls in
    the month the contribution does and in no other; zero from *Rentenbeginn*, and zero in
    the month of the initial commission, which is paid instead of it.

    Tariff feature (``docs/core.md``, "The tariff features"): on a ``makler`` point that is not
    a *Nettotarif* the rate is the tariff's own ``comm_renew_makler``, 1.0 % instead of 1.5 %,
    on the same contributions and Zulagen. On a *Nettotarif* no renewal commission is paid on
    any sales channel: the rate is 0. A ``standard`` point keeps the generation's rate. On a
    ``direkt`` point that is not a *Nettotarif* the renewal commission is 0.

    Override reason: the renewal commission is a rate on the *Eigenbeitrag* and the Zulagen
    in the month they fall, products/riester_rente/technical-notes.md:533
    """
    if t == 0 and is_new_business():
        return 0.0
    if not prem_due(t):
        return 0.0
    k = proj_year(t)
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if sales_channel() == "direkt":                                  # noqa: F821
        return 0.0
    if sales_channel() == "makler":                                  # noqa: F821
        rate = param("comm_renew_makler")                            # noqa: F821
    else:
        rate = param("comm_renew_prem_inst")                         # noqa: F821
    return rate * (eigenbeitrag_pp(k) + zulage_pp(k)) * pols_if(t)


def income_other(t):
    """The Zulagen of month t, :func:`zulagen`, income beside the saver's own contribution.

    With it the net cash flow is the contributions and Zulagen in, the six kinds of benefit
    out, expenses and commission out.  ``int_credited`` is **not** in it: interest moves
    money inside the account rather than across the insurer's boundary.  The shape to expect
    on the monthly frame is a saw-tooth: the whole year's contribution and Zulage land in
    the first month of a projection year.

    Override reason: the Zulagen are income beside the contributions,
    products/riester_rente/technical-notes.md:893
    """
    return zulagen(t)


def accounts():
    """The accounts the movements of the core's ``account_move_columns()`` move: ``dk``, the
    *Deckungskapital* :func:`dk_pp`, ``surplus_acct``, the *Überschussguthaben*
    :func:`surplus_acct_pp`, and the two pools of the contributions, ``pool_gefoerdert`` and
    ``pool_ungefoerdert`` (:func:`pool_gefoerdert_pp`, :func:`pool_ungefoerdert_pp`).

    A movement of ``dk`` or ``surplus_acct`` moves money: the timing ``start`` bears the
    year's interest, ``end`` falls after it.  A pool records which tax regime a contribution
    falls under and holds no money: a movement that is a contribution (a *Zuzahlung*, a
    *Zulage* booked by a rule) adds a second entry of the same amount into its pool, with no
    column and without moving the guarantee, at either timing.

    Override reason: the contract keeps the Deckungskapital and the Überschussguthaben and
    tracks the subsidised and the unsubsidised pool, products/riester_rente/technical-notes.md:751
    """
    return ("dk", "surplus_acct", "pool_gefoerdert", "pool_ungefoerdert")


def accounts_open(k):
    """Whether the accounts take movements in projection year k: in accumulation,
    ``0 <= k < k_conv()``.

    The conversion year credits no interest and converts the account at its start, so no
    movement and no payment of one falls from ``k_conv()`` on.

    Override reason: the account runs in the accumulation phase only,
    products/riester_rente/technical-notes.md:751
    """
    return 0 <= k and is_accum_y(k)


def account_move_origin_mth():
    """The month of the frame in which period 0 of the accounts starts: 0.

    The accounts count projection years ``k = t // 12`` from ``t = 0``, the anniversary on
    this clock, so a movement of year k falls in month ``12 k`` (``start``) or ``12 k + 11``
    (``end``).

    Override reason: ``t`` counts months from the valuation date and the accounts' years
    from ``t = 0``, products/riester_rente/technical-notes.md:35
    """
    return 0


def account_move_pols(k, timing):
    """The count the movements of projection year k are paid on: the in-force at the year's
    start, ``pols_if(12 k)``, at either timing.

    The accounts are annual and weighted at the count of the year's start
    (:func:`av_total_at`), a policy leaving inside the year taking the account struck at its
    end, the ``end`` movements included.

    Override reason: the population of the annual account is pols_if(12k),
    products/riester_rente/technical-notes.md:751
    """
    return pols_if(12 * k)


def account_moved_pp(k, account):
    """The movements of an account in projection year k, per policy: the core's
    ``account_move_pp`` at ``start`` and at ``end``.

    Read by the pools and by :func:`check_av_roll_fwd`, and only where
    ``account_move_columns()`` names a movement.
    """
    return (account_move_pp(k, account, "start")                     # noqa: F821
            + account_move_pp(k, account, "end"))                    # noqa: F821


# === the check identities


def net_cf_income_columns():
    """The income columns :func:`check_net_cf_resid` adds: ``premiums`` and ``zulagen``.

    The residual is the cash flow statement's own reconciliation in month t, zero everywhere:

    ``net_cf`` **as published in** :func:`result_cf`, less that same frame's own
    ``premiums + zulagen`` less its six ``claims_*`` columns less ``expenses`` less
    ``commissions`` — every term read **from the frame** rather than from the cells behind
    it, which is what makes this a reconciliation of what the model publishes rather than a
    restatement of :func:`net_cf`'s own expression.

    What it catches is a column that is in the frame but not in the total, or in the total
    twice: dropping ``zulagen`` from the sum, folding ``commissions`` into ``expenses`` and
    subtracting both, or a ``claims_*`` column that has drifted from the kind behind it.
    ``pols_if`` and ``pols_annuity_pay`` are counts and are excluded by construction; the
    interest credit is on the annual clock and is not a column of this frame at all, which
    removes the most tempting way to break the identity.

    Override reason: the *Zulagen* are income beside the contribution,
    products/riester_rente/technical-notes.md:950
    """
    return ("premiums", "zulagen")


def net_cf_outgo_columns():
    """The outgo columns :func:`check_net_cf_resid` subtracts: the core's, one ``claims_<kind>``
    column per kind of ``claim_kinds()``, the two columns of :func:`annuity_outgo`,
    ``claims_annuity_bonus`` and ``claims_survivor``, ``expenses`` and ``commissions``, then
    ``claims_rider``, the riders' benefits, which :func:`net_cf` subtracts last.

    Override reason: a rider's benefit is an outgo of the statement beside the claims,
    docs/core.md ("The riders")
    """
    return tuple("claims_" + kind.lower()                            # noqa: F821
                 for kind in claim_kinds()) + ("claims_annuity_bonus", "claims_survivor",
                                               "expenses", "commissions", "claims_rider")  # noqa: F821


def check_net_cf_scale(t):
    """The scale of :func:`check_net_cf`'s tolerance: the guaranteed annuity, at least 1.

    :func:`check_net_cf` is true when the cash flow statement reconciles in every projected
    **month**.

    **delib's first ruling**: every model in this library publishes the identity that
    reconstructs ``net_cf(t)`` from its statement's own published parts, so that the
    headline number of a cash flow model is not the one quantity nothing checks.  No
    argument, one bool over all ``t``; :func:`check_net_cf_resid` gives the signed residual
    of the month that failed.

    Override reason: the statement is checked relative to the guaranteed annuity at
    Rentenbeginn, products/riester_rente/technical-notes.md:950
    """
    return max(1.0, guar_pp(k_conv() + 1))                           # noqa: F821


def check_av_roll_fwd_resid(k):
    """The aggregate account roll-forward residual in projection **year** k; zero everywhere.

    The account is an annual construction — one contribution, two charges and one interest
    credit a *Versicherungsjahr* — so its roll-forward is stated per year and this residual
    takes ``k``, not ``t``.  While ``k < k_conv()``: the account at the start of ``k + 1``
    less the account at the start of ``k``, the year's *Sparbeitrag* and the year's credited
    interest, plus the year's three exit benefits and the charge the insurer retained on
    them — each summed over the year's twelve months, because that is where the exits now
    fall.  Every euro that
    leaves the account either becomes a benefit or stays with the insurer as
    :func:`exit_charge_pp`, and omitting the second is the way this identity usually fails
    — the *Stornoabzug* and the transfer charge look like income rather than like account
    released.

    It closes **whatever the split** of the year's exits between death, surrender and
    transfer, because all three release the same annual end-of-year account value; that is
    what lets the monthly grid move the split without touching the account. The pro-rata
    terminal bonus that :func:`term_bonus_exit_pp` adds to a death or a surrender, and the
    bonus reserve that :func:`bonus_capital_exit_pp` adds, are paid from outside the account,
    so both are deducted from the releases before the identity is formed.

    From ``k_conv()`` the identity becomes the assertion that the account is **gone**: the
    residual is ``av_total_pp(k + 1)``, which is zero because conversion extinguishes it.

    The movements of the core's ``account_move_columns()`` in both accounts,
    :func:`account_moved_pp` of ``dk`` and ``surplus_acct`` times ``pols_if(12 k)``, come in
    beside the *Sparbeitrag*, and the further exits of ``exit_other_columns()`` release the
    year's end-of-year account ``av_total_pp_at(k, "AFT_INT")`` each, beside the three exit
    benefits, so that an entry closes the identity without a change here; with none, no term.
    """
    if k >= k_conv():
        return av_total_pp(k + 1)
    months = range(12 * k, 12 * k + 12)
    out = sum(claims(t, "DEATH") + claims(t, "LAPSE") + claims(t, "TRANSFER")
              + exit_charge_pp(t) for t in months)
    # the pro-rata terminal bonus of an exit and the bonus reserve of an allotted bonus annuity
    # are paid on top of the account, not out of it, so both are taken out of the account's
    # releases here
    out = out - (term_bonus_exit_pp(k) + bonus_capital_exit_pp(k)) * sum(
        pols_death(t) + pols_lapse(t) for t in months)
    inflow = prem_to_av_pp(k) * pols_if(12 * k)
    if account_move_columns():                                       # noqa: F821
        inflow = inflow + (account_moved_pp(k, "dk")
                           + account_moved_pp(k, "surplus_acct")) * pols_if(12 * k)
    if exit_other_columns():                                         # noqa: F821
        out = out + av_total_pp_at(k, "AFT_INT") * sum(pols_exit_other(t)  # noqa: F821
                                                        for t in months)
    return (av_total_at(k + 1, "BEF_PREM")
            - (av_total_at(k, "BEF_PREM") + inflow + int_credited(k) - out))


def check_av_roll_fwd():
    """True when the account rolls forward exactly in every projected year."""
    return all(abs(check_av_roll_fwd_resid(k)) <= roll_fwd_tol()     # noqa: F821
               * max(1.0, guar_pp(k_conv() + 1))
               for k in range(proj_len_y()))


def check_guar_roll_fwd_resid(k):
    """The *Beitragsgarantie* accumulator's roll-forward residual in year k; zero everywhere.

    ``G(k+1) - G(k) - E(k) - Z(k) - contrib_extra + kappa(k)`` while ``k <= k_conv()``, and
    ``G(k+1) - G(k)`` afterwards, where the accumulator is frozen.  It catches the three
    ways this accumulator is usually built wrong: adding the entitlement of year ``k``
    rather than the Zulage **credited** in it, adding interest to a guarantee that is
    nominal, and dropping the unsubsidised contribution, which the undertaking covers
    because it is on the *Altersvorsorgebeiträge* paid in and does not distinguish the
    pools.

    Stated per projection **year**, because the accumulator counts contributions and a
    contribution is an annual event; the guarantee is nominal and never accrues, so there is
    nothing for a month to do here.  The movements that move the guarantee, the core's
    ``account_move_guar_pp(k)``, are subtracted where ``account_move_columns()`` names one.
    """
    if k > k_conv():
        return guar_pp(k + 1) - guar_pp(k)
    resid = (guar_pp(k + 1) - guar_pp(k) - eigenbeitrag_pp(k)
             - zulage_pp(k) - contrib_extra_paid_pp(k) + guar_carve_out_pp(k))
    if account_move_columns():                                       # noqa: F821
        return resid - account_move_guar_pp(k)                       # noqa: F821
    return resid


def check_guar_roll_fwd():
    """True when the guarantee accumulator rolls forward and the 20 % carve-out cap holds.

    Two conditions, because the second is the one a rider premium breaks silently:
    ``guar_carve_out_pp(k)`` must never exceed ``guar_carve_out_cap`` times the total
    contribution including the rider premium, so raising ``rider_prem_pp`` past the cap
    cannot shrink the guarantee further.  Both are stated per projection **year**: the
    accumulator counts contributions, and a contribution is an annual event.
    """
    ok = all(abs(check_guar_roll_fwd_resid(k)) <= roll_fwd_tol()     # noqa: F821
             * max(1.0, guar_pp(k_conv() + 1))
             for k in range(proj_len_y()))
    cap = all(guar_carve_out_pp(k) <= param("guar_carve_out_cap")       # noqa: F821
              * (eigenbeitrag_pp(k) + zulage_pp(k) + contrib_extra_paid_pp(k)
                 + rider_prem_pp()) + roll_fwd_tol()                 # noqa: F821
              for k in range(k_conv()))
    return bool(ok and cap)


def check_pols_roll_fwd_resid(t):
    """The in-force roll-forward residual in month t; zero everywhere.

    ``l(t) - l(t+1) - pols_death(t) - pols_lapse(t) - pols_transfer(t)``, less the whole
    converting cohort in the conversion month of a **commuted** contract, where the
    *Kleinbetragsrenten-Abfindung* discharges the contract outright and the population
    leaves through an exit that is not a decrement.  What it catches is a misindexed
    recursion — rolling forward with ``w(t-1)`` or ``q(t+1)`` — a transfer decrement
    that moves ``pols_if`` without being counted, which is how collapsing transfer into
    surrender usually shows up, and a recursion that applied the **annual** rate where the
    monthly one belongs, which would project twelve years of decrement in one.  The further
    exits of the core, ``pols_exit_other(t)``, are subtracted where ``exit_other_columns()``
    names one.
    """
    commuted = (pols_conv() if (t == t_conv() and is_kleinbetrag()) else 0.0)
    resid = (pols_if(t) - pols_if(t + 1) - pols_death(t) - pols_lapse(t)
             - pols_transfer(t) - commuted)
    if exit_other_columns():                                         # noqa: F821
        return resid - pols_exit_other(t)                            # noqa: F821
    return resid


def check_pols_roll_fwd():
    """True when the in-force roll-forward closes and the whole cohort is accounted for.

    Two conditions.  The per-period recursion above, and the **closure identity**: the
    deaths, surrenders, transfers and any commuted cohort summed over the whole projection,
    plus ``pols_if(proj_len())`` — the one index beyond the frame — equal ``pols_if_init()``.
    The second is built by
    direct summation over the exit cells with no reference to the recursion that produced
    ``pols_if``, so it catches a wrong starting cohort and an exit counted in two places,
    which the telescoping first condition cannot.  The further exits of the core count among
    the exits where ``exit_other_columns()`` names one.  ``mort_rate`` is 1 at ``omega_age() - 1``, so
    the survivor term is exactly zero and the identity is exact rather than approximate.
    """
    n = proj_len()
    step = all(abs(check_pols_roll_fwd_resid(t)) <= roll_fwd_tol()   # noqa: F821
               * max(pols_if_init(), 1.0)
               for t in range(n))
    exits = sum(pols_death(s) + pols_lapse(s) + pols_transfer(s)
                for s in range(n))
    if exit_other_columns():                                         # noqa: F821
        exits += sum(pols_exit_other(s) for s in range(n))           # noqa: F821
    if is_kleinbetrag():
        exits += pols_conv()
    closure = abs(exits + pols_if(n) - pols_if_init()) <= (
        roll_fwd_tol() * max(pols_if_init(), 1.0))                   # noqa: F821
    return bool(step and closure)


def check_conversion_resid(k):
    """The total absolute conversion residual, reported at ``k = k_conv()`` and zero elsewhere.

    Four identities are summed, all of them at the conversion year, because conversion is
    a single event rather than a recursion.  First, the guarantee is applied:
    ``capital_conv_pp() = max(account_conv_pp(), guar_pp(k_conv() + 1))``.  Second, the
    capital is fully disposed of: ``capital_conv_pp() = teilkapital_pp() +
    annuity_capital_pp() + commutation_pp()``, so a commuted contract pays no lump sum
    beside the *Abfindung* and an annuitised one pays no *Abfindung* beside the annuity.
    Third, the current *Rentenfaktor* and the annuity factor are consistent by
    construction: ``rentenfaktor_curr() x 12 x ann_factor() = (1 - rentenfaktor_margin)
    x 10 000``, which is the identity that catches a factor struck on another present value
    than the conversion's, or a margin taken both in the factor and in the instalment.  Fourth, the instalment is the **monthly** one the factor quotes:
    ``ann_freq x annuity_month_pp() = annuity_pp(k)``, so an annual amount cannot reach a monthly
    frame by accident.

    Unlike the other residuals this one is an absolute total rather than a signed
    difference, because the components have different units and there is nothing a
    signed sum of them would mean.  It is annual because the conversion is struck on a
    balance the contract defines per year; the instalments it buys are monthly.
    """
    if k != k_conv():
        return 0.0
    r1 = capital_conv_pp() - max(account_conv_pp(), guar_pp(k_conv() + 1))
    r2 = capital_conv_pp() - (teilkapital_pp() + annuity_capital_pp()
                              + commutation_pp())
    r3 = (rentenfaktor_curr() * 12.0 * ann_factor()                   # noqa: F821
          - (1.0 - param("rentenfaktor_margin")) * param("rf_unit"))            # noqa: F821
    r4 = param("ann_freq") * annuity_month_pp() - annuity_pp(k)       # noqa: F821
    return abs(r1) + abs(r2) + abs(r3) + abs(r4)


def check_conversion():
    """True when the conversion at *Rentenbeginn* closes on all four identities."""
    return all(check_conversion_resid(k) <= roll_fwd_tol()           # noqa: F821
               * max(1.0, guar_pp(k_conv() + 1))
               for k in range(proj_len_y()))


def check_zulage_lag_resid(k):
    """The Zulage-lag residual in projection year k; zero everywhere.

    ``zulage_pp(k)`` less what the ZfA lag of :func:`zulage_lag_mth` months says it must be:
    the Zulage earned in the contribution year j whose month ``12 j + zulage_lag_mth()``
    lies in year k, ``j = (12 k + 11 - zulage_lag_mth()) // 12`` (:func:`zulage_earned_pp`:
    ``zulage_init_pp()`` at ``k = 0`` and ``zulage_granted_pp(k - 1)`` for ``1 <= k <=
    k_conv()`` on the core item), and zero after the conversion year; beside it, the cash
    of that Zulage, :func:`zulagen` in the month ``12 j + zulage_lag_mth()``, less the
    Zulage earned times the count there, none where that month lies before the frame.  It is
    the mechanical form of the first listed pitfall — collapsing the calendar lag on income
    and the payment lag on cash into one offset — and of the second, dropping the final
    contribution year's Zulage, which the ``k = k_conv()`` case pins down.

    Annual, because the ZfA determines an entitlement per contribution **year** and pays the
    provider once; the lag in months gives the payment its month.
    """
    if k > k_conv():
        return zulage_pp(k)
    lag = zulage_lag_mth()
    j = (12 * k + 12 - 1 - lag) // 12
    earned = zulage_earned_pp(j)
    t = 12 * j + lag
    resid = abs(zulage_pp(k) - earned)
    if t < 0:
        return resid
    return resid + abs(zulagen(t) - earned * pols_if(t))


def check_zulage_lag():
    """True when the Zulage is credited and paid :func:`zulage_lag_mth` months after the start
    of the year it is earned in, everywhere."""
    return all(abs(check_zulage_lag_resid(k)) <= roll_fwd_tol()      # noqa: F821
               * max(1.0, guar_pp(k_conv() + 1))
               for k in range(proj_len_y()))


def claims_va(t):
    """The capital that leaves the contract in month t by a *Versorgungsausgleich*, a part exit by
    internal or external division.

    A result column of the schema of the result tables, of this product class alone: zero in
    every month, but where an entry of the account movements pays into it (the agreed
    withdrawal of kind ``versorgungsausgleich``, :func:`wd_column`), the payment
    :func:`column_payment`.
    """
    if "claims_va" in payment_columns():                             # noqa: F821
        return column_payment(t, "claims_va")                        # noqa: F821
    return 0.0


def zulage_reclaim_on():
    """Whether the allowance office reclaims *Zulagen* from the contract: False, the hook a
    rule of the reclaim overrides with True beside :func:`zulage_reclaim_pp`.

    Only where it is True does :func:`subsidy_move_columns` give the reclaim its entries, so
    that on the neutral values the lists of the movements stay empty and no cell adds a term.
    """
    return False


def zulage_reclaim_pp(k):
    """R(k): the *Zulagen* the allowance office reclaims from the account in projection year
    k, per policy, positive for an amount reclaimed; 0.0, the hook of a rule of the reclaim
    (§ 90 Abs. 3 EStG, a Zulage granted without the right to it)."""
    return 0.0


def zulage_reclaim_move_pp(k):
    """The reclaim as a movement of the account in projection year k: ``-zulage_reclaim_pp(k)``,
    a negative inflow."""
    return 0.0 - zulage_reclaim_pp(k)


def subsidy_move_columns():
    """The entries of the Zulagen in the core's ``account_move_columns()``: the reclaim, where
    :func:`zulage_reclaim_on` is True; none otherwise.

    Two entries of the amount :func:`zulage_reclaim_move_pp` at the timing ``end`` of the
    year: ``zulage_reclaim`` out of the *Deckungskapital* ``dk``, paid into the column
    ``zulagen_reclaimed`` and moving the *Beitragsgarantie*, so that the account, the
    guarantee and the checks count it as every movement; and ``zulage_reclaim_pool`` out of
    the subsidised pool ``pool_gefoerdert``, with no column and without moving the guarantee,
    the pool recording the Zulagen it holds.

    Override reason: the Zulagen are a state subsidy of the account, which the allowance
    office reclaims as a movement out of it, docs/core.md ("The Zulage of the Riester-Rente")
    """
    if not zulage_reclaim_on():
        return ()
    return (("zulage_reclaim", zulage_reclaim_move_pp, "dk", "end", "zulagen_reclaimed",
             True),
            ("zulage_reclaim_pool", zulage_reclaim_move_pp, "pool_gefoerdert", "end", "",
             False))


# === the agreed transfer in (Anbieterwechsel herein)


def transfer_in_year():
    """The projection year the agreed transfer in is booked in, the year whose first month it
    falls in or, where the event lies inside a year, the year after it; -1 for none.

    The event month :func:`transfer_in_m` acts where :func:`event_acts` holds; the movement
    of the annual account is struck at the start of its year, ``12 k``, so the year is
    ``(event_t(m) - account_move_origin_mth() + 11) // 12``.  On the neutral value 0 it is -1.
    """
    m = transfer_in_m()                                              # noqa: F821
    if not event_acts(m):                                            # noqa: F821
        return -1
    return (event_t(m) - account_move_origin_mth() + 11) // 12      # noqa: F821


def transfer_in_pp(k):
    """The capital transferred in per policy, as the movement of projection year k:
    :func:`transfer_in_amount` in the year :func:`transfer_in_year`, 0.0 in every other."""
    if k == transfer_in_year():                                      # noqa: F821
        return transfer_in_amount()                                  # noqa: F821
    return 0.0


def wd_kind():
    """The kind of the agreed withdrawal of capital: ``none``, ``eigenheim`` or
    ``versorgungsausgleich``, from the model point's ``wd_kind`` column.

    The column is read here and by :func:`wd_column` only; the amount and the month are the
    core's :func:`wd_amount` and :func:`wd_m`.
    """
    return str(model_point()["wd_kind"])


def wd_year():
    """The projection year of the agreed withdrawal's movement, -1 for none.

    The withdrawal ``wd_m()`` (a policy month counted from 1) leaves the account of the projection
    year that contains its month, ``(event_t(wd_m()) - account_move_origin_mth()) // 12``, so
    the year is closed at its end, after the year's interest. -1 where :func:`event_acts` of
    :func:`wd_m` is false, that is for 0 (never) and for a past event, which name no year of the
    frame.
    """
    if not event_acts(wd_m()):                                       # noqa: F821
        return -1
    return (event_t(wd_m()) - account_move_origin_mth()) // 12       # noqa: F821


def wd_pp(k):
    """The withdrawal paid per policy out of the *Deckungskapital* in projection year k, negative:
    minus the agreed amount :func:`wd_amount`, limited to the account at the year's end after its
    interest, ``(dk_pp(k) + prem_to_av_pp(k)) x (1 + int_rate("res"))``, and never raised above
    0; 0.0 in every year but :func:`wd_year`.

    The entry of :func:`account_move_columns` at the timing ``end`` of the year, so a rule of the
    account reads the amount and the guarantee moves by it from the following year.
    """
    if k != wd_year():
        return 0.0
    return -min(wd_amount(), max(0.0, (dk_pp(k) + prem_to_av_pp(k))  # noqa: F821
                                 * (1.0 + int_rate("res"))))         # noqa: F821


def wd_column():
    """The result column the agreed withdrawal pays into: ``claims_va`` for the kind
    ``versorgungsausgleich``, else ``claims_partial`` (the withdrawal for the home and a
    withdrawal without a named kind)."""
    if wd_kind() == "versorgungsausgleich":
        return "claims_va"
    return "claims_partial"


# === the agreed repayment of a withdrawal (Rückzahlung in den Vertrag)


def wd_repay_m():
    """The policy month of the agreed repayment of a withdrawn capital, counted from 1; 0 for never.

    From the model point's ``wd_repay_m`` column. The repayment acts only where :func:`event_acts`
    holds and :func:`wd_repay_amount` is above 0.0, read by :func:`wd_repay_year` and
    :func:`account_move_columns`.
    """
    return int(model_point()["wd_repay_m"])                          # noqa: F821


def wd_repay_amount():
    """The amount repaid per policy in the month :func:`wd_repay_m`, from the model point's
    ``wd_repay_amount`` column; 0.0 for none."""
    return float(model_point()["wd_repay_amount"])                   # noqa: F821


def wd_repay_year():
    """The projection year the repayment is booked in, the year whose first month the event
    falls in or, where the event lies inside a year, the year after it; -1 for none.

    The movement of the annual account is struck at the start of its year, ``12 k``, so the
    year is ``(event_t(m) - account_move_origin_mth() + 11) // 12`` with ``m`` = :func:`wd_repay_m`.
    On the neutral value 0 it is -1.
    """
    m = wd_repay_m()                                                 # noqa: F821
    if not event_acts(m):                                            # noqa: F821
        return -1
    return (event_t(m) - account_move_origin_mth() + 11) // 12      # noqa: F821


def wd_repay_pp(k):
    """The repaid capital per policy as the movement of projection year k:
    :func:`wd_repay_amount` in the year :func:`wd_repay_year`, 0.0 in every other."""
    if k == wd_repay_year():                                         # noqa: F821
        return wd_repay_amount()                                     # noqa: F821
    return 0.0


# === the agreed Zuzahlung (a payment in beyond the contribution)


def topup_year():
    """The projection year the agreed *Zuzahlung* is booked in, the year whose first month the
    event falls in or, where the event lies inside a year, the year after it; -1 for none.

    The event month :func:`topup_m` acts where :func:`event_acts` holds; the movement of the
    annual account is struck at the start of its year, ``12 k``, so the year is
    ``(event_t(m) - account_move_origin_mth() + 11) // 12``.  On the neutral value 0 it is -1.
    """
    m = topup_m()                                                    # noqa: F821
    if not event_acts(m):                                            # noqa: F821
        return -1
    return (event_t(m) - account_move_origin_mth() + 11) // 12      # noqa: F821


def topup_pp(k):
    """The *Zuzahlung* per policy as the movement of projection year k: :func:`topup_amount` in
    the year :func:`topup_year`, 0.0 in every other."""
    if k == topup_year():                                            # noqa: F821
        return topup_amount()                                        # noqa: F821
    return 0.0


def topup_cost_pp(k):
    """The administration charge on the *Zuzahlung* per policy as the movement of projection
    year k, negative: ``-charge_admin_prem_inst`` times :func:`topup_pp`.

    The *Zuzahlung* carries the administration charge of the tariff on the contributions and no
    acquisition charge, so it is the one percentage charge of the product that falls on a
    payment outside the contribution.
    """
    return -param("charge_admin_prem_inst") * topup_pp(k)            # noqa: F821


def account_move_columns():
    """The movements of the contract's accounts: the core's entries of the pots and of the
    state subsidy, then the agreed transfer in, then the agreed withdrawal, then the agreed
    repayment of a withdrawal.

    The entries ``pot_move_columns()`` and ``subsidy_move_columns()`` come first, in the
    order the core gives them.  Where :func:`event_acts` of :func:`transfer_in_m` holds and
    :func:`transfer_in_amount` is above 0.0, two entries follow: the transfer in into the
    *Deckungskapital* ``dk`` at the timing ``start``, paid into the column ``transfer_in`` and
    moving the *Beitragsgarantie*, and its record in the subsidised pool ``pool_gefoerdert``,
    with no column and without moving the guarantee.  Where :func:`event_acts` of
    :func:`wd_m` holds and :func:`wd_amount` is above 0.0, two entries follow again: the
    withdrawal into the *Deckungskapital* ``dk`` at the timing ``end``, paid into the column
    :func:`wd_column` and moving the *Beitragsgarantie*, and its record out of the subsidised
    pool ``pool_gefoerdert``, with no column and without moving the guarantee.  Where
    :func:`event_acts` of :func:`wd_repay_m` holds and :func:`wd_repay_amount` is above 0.0, two
    entries follow last: the repayment into the *Deckungskapital* ``dk`` at the timing ``start``,
    paid into the column ``premiums`` as a payment in, not a contribution, and moving the
    *Beitragsgarantie*, and its record in the subsidised pool ``pool_gefoerdert``, with no column
    and without moving the guarantee.  Where :func:`event_acts` of :func:`topup_m` holds and
    :func:`topup_amount` is above 0.0, three entries follow behind them: the *Zuzahlung* into the
    *Deckungskapital* ``dk`` at the timing ``start``, paid into the column ``premiums`` as a
    payment in and moving the *Beitragsgarantie*; its record in the unsubsidised pool
    ``pool_ungefoerdert``, with no column and without moving the guarantee; and the
    administration charge on it, :func:`topup_cost_pp`, out of ``dk`` at ``start``, with no
    column and without moving the guarantee.  On the neutral values the list is the core's,
    unchanged.

    Override reason: an agreed transfer in from another provider is a movement of the annual
    account, products/riester_rente/technical-notes.md:943; an agreed withdrawal of capital for
    the home or a pension split is a payment out of it, products/riester_rente/technical-notes.md
    "The agreed withdrawal of capital"; the agreed repayment of a withdrawal for the home is a
    payment into it, products/riester_rente/technical-notes.md "The agreed repayment of withdrawn
    capital"; an agreed Zuzahlung is a payment in beyond the contribution, products/riester_rente/
    technical-notes.md "The agreed Zuzahlung"
    """
    entries = pot_move_columns() + subsidy_move_columns()            # noqa: F821
    if event_acts(transfer_in_m()) and transfer_in_amount() > 0.0:  # noqa: F821
        entries = entries + (
            ("transfer_in", transfer_in_pp, "dk", "start", "transfer_in", True),          # noqa: F821
            ("transfer_in_pool", transfer_in_pp, "pool_gefoerdert", "start", "", False),  # noqa: F821
        )
    if event_acts(wd_m()) and wd_amount() > 0.0:                     # noqa: F821
        entries = entries + (
            ("withdrawal", wd_pp, "dk", "end", wd_column(), True),   # noqa: F821
            ("withdrawal_pool", wd_pp, "pool_gefoerdert", "end", "", False),  # noqa: F821
        )
    if event_acts(wd_repay_m()) and wd_repay_amount() > 0.0:         # noqa: F821
        entries = entries + (
            ("wd_repay", wd_repay_pp, "dk", "start", "premiums", True),                    # noqa: F821
            ("wd_repay_pool", wd_repay_pp, "pool_gefoerdert", "start", "", False),        # noqa: F821
        )
    if event_acts(topup_m()) and topup_amount() > 0.0:              # noqa: F821
        entries = entries + (
            ("topup", topup_pp, "dk", "start", "premiums", True),                # noqa: F821
            ("topup_pool", topup_pp, "pool_ungefoerdert", "start", "", False),   # noqa: F821
            ("topup_cost", topup_cost_pp, "dk", "start", "", False),             # noqa: F821
        )
    return entries


def zulagen_reclaimed(t):
    """The *Zulagen* the allowance office reclaims in month t, charged to the contract, an
    outgo positive: the core's ``column_payment(t, "zulagen_reclaimed")`` where an entry of
    the movements pays into the column (:func:`subsidy_move_columns`), 0.0 otherwise.

    The reclaim of projection year k falls in its last month, ``12 k + 11``, on the count of
    the year's start, ``pols_if(12 k)``.
    """
    if "zulagen_reclaimed" in payment_columns():                     # noqa: F821
        return column_payment(t, "zulagen_reclaimed")                # noqa: F821
    return 0.0


def subsidy_withheld(t):
    """The *Zulagen* withheld from a payout of month t on a *schädliche Verwendung* and passed on to
    the allowance office, an item in transit; 0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.
    """
    return 0.0


def garantieluecke_cf(t):
    """The filling-up the provider pays in month t, at the start of the annuity, where the capital
    lies below the *Beitragsgarantie*; 0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.
    """
    return 0.0


# === the reserve and the Zinszusatzreserve

def res_by_account(t):
    """Whether the reserve of month t is the account: the accumulation, :func:`is_accum`.

    Override reason: in the accumulation the *Deckungskapital* of the Riester-Rente is its
    guaranteed account :func:`dk_pp` (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    return is_accum(t)


def res_account_pp(t):
    """The account per policy at the start of month t: :func:`dk_pp` of the projection year
    month t lies in, the balance at its start, before the year's *Sparbeitrag*.

    Override reason: the account of the Riester-Rente is an annual construction, struck at
    the anniversary (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    return dk_pp(proj_year(t))                                       # noqa: F821


def res_prem_pp(t):
    """The *Sparbeitrag* :func:`prem_to_av_pp` credited to the account in the first month of
    a policy year of the accumulation; 0.0 in every other month and in payment.

    Override reason: the guaranteed flows the account finances start from the year's
    *Sparbeitrag* (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    if not is_accum(t) or duration_mth(t) % 12 != 0:                 # noqa: F821
        return 0.0
    return prem_to_av_pp(proj_year(t))                               # noqa: F821


def res_guar_pp_mth(t):
    """The guaranteed annuity the reserve stands on: the core's
    ``res_capital_annuity_pp_mth(t)``, the guaranteed capital at *Rentenbeginn* at the
    guaranteed *Rentenfaktor*, the stated annuity on a point in payment.

    Override reason: the reserve values the annuity the account guarantees, not the one
    struck on the capital with its surplus (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    return res_capital_annuity_pp_mth(t)                             # noqa: F821


def res_payment_pp(t):
    """The guaranteed instalment in advance, the core's ``res_payout_payment_pp(t)``.

    Override reason: in payment the reserve stands on the guaranteed annuity (docs/core.md, "The reserve and the Zinszusatzreserve", rule 1)
    """
    return res_payout_payment_pp(t)                                  # noqa: F821


def res_survival_pp(t):
    """What is paid at the end of month t to those alive: the guaranteed instalment in
    arrears, the core's ``res_payout_survival_pp(t)``, and in the last month of the
    accumulation the *Teilkapitalauszahlung* of the guaranteed capital,
    :func:`teilkapital_share` times the core's ``res_guar_capital_pp`` at *Rentenbeginn*.

    Override reason: the share of the capital not annuitised is paid at *Rentenbeginn* to the
    living (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    value = res_payout_survival_pp(t)                                # noqa: F821
    if not is_payout_init() and t == 12 * k_conv() - 1:              # noqa: F821
        value = value + teilkapital_share() * res_guar_capital_pp(t + 1)  # noqa: F821
    return value


def res_death_pp(t):
    """The value at the end of month t of a death in it: in the accumulation the guaranteed
    account at the end of the year, :func:`dk_pp` of the next year, in payment the core's
    ``res_payout_death_pp(t)``.

    Override reason: the death benefit the account finances and the states after a death in
    payment (docs/core.md, "The reserve and the Zinszusatzreserve", rule 1)
    """
    if is_accum(t):
        return dk_pp(proj_year(t) + 1)                               # noqa: F821
    return res_payout_death_pp(t)                                    # noqa: F821


def res_mort_mth(t):
    """The first-order death probability of the reserve: in the accumulation the annual
    tariff's ``res_mort_tariff_mth(t)``, in payment the core's ``res_annuitant_mort_mth(t)``;
    0.0 in the run-off of the guarantee.

    Override reason: the accumulation is an annual account, the payout a monthly annuity on
    the annuity role (docs/core.md, "The reserve and the Zinszusatzreserve", rule 1)
    """
    if is_accum(t):
        return res_mort_tariff_mth(t)                                # noqa: F821
    if claim_status_mth(t) != "annuity":                             # noqa: F821
        return 0.0
    return res_annuitant_mort_mth(t)                                 # noqa: F821


def res_lapse_mth(t):
    """The probability of a lapse (*Kündigung*) in month t, the core's ``lapse_rate_mth(t)``.

    Override reason: the comparison of the Zinszusatzreserve takes the surrender of the
    accumulation (docs/core.md, "The reserve and the Zinszusatzreserve", rule 3)
    """
    return lapse_rate_mth(t)                                         # noqa: F821


def res_surr_pp(t):
    """The guaranteed *Rückkaufswert* per lapse in month t: the guaranteed account at the end
    of the year less the *Stornoabzug*; 0.0 in payment.

    Override reason: the surrender value without the surplus is the guaranteed value of a
    lapse (docs/core.md, "The reserve and the Zinszusatzreserve", rule 3)
    """
    if not is_accum(t):
        return 0.0
    return dk_pp(proj_year(t) + 1) * (1.0 - param("stornoabzug_rate"))       # noqa: F821


def result_cf_columns():
    """The columns of :func:`result_cf`, ``(label, cell)`` pairs in their order.

    The frame is the table of cash flows by projection **month** t, ``0 ... proj_len() - 1``.

    ``pols_if`` is the **start**-of-month count, which is the weight applied to every cash
    flow on the same row, and its first value is ``pols_if_init()`` exactly.
    ``pols_annuity_pay`` is beside it because during the *Rentengarantiezeit* the two
    differ and the annuity is paid on the second.  ``premiums`` and ``zulagen`` are
    **separate** income columns — the Zulage is a contribution with a different payer, and
    folding it into the premium destroys the one number this product is about — and both are
    non-zero in the first month of a projection year and in no other.  The
    six ``claims_*`` columns are the split of ``claims(t, kind)``; there is no bare
    ``claims`` subtotal column, because a statement must not publish a subtotal beside its
    own parts.  ``liability_cf`` is ``net_cf`` outgo-positive.

    **The interest credit is not a column here.**  It moves once a *Versicherungsjahr*, like
    the two balances it moves between, so it lives in :func:`result_acct` with them; a state
    movement in a monthly cash flow statement invites exactly the summation that is a
    category error.  :func:`result_cf_annual` is this frame summed into projection years,
    which is the view the technical notes print.

    The frame is uniform across model points and carries ``proj_len()`` rows on every one
    of them, including a contract commuted at *Rentenbeginn*, which then carries zeros to
    the end rather than being truncated.

    Behind the statement stand the result columns of the schema build, ``res_tariff``, ``zzr``,
    ``claims_partial``, ``claims_rider``, ``claims_annuity_bonus``, ``claims_survivor``,
    ``transfer_in``, ``claims_va``, ``zulagen_reclaimed``, ``subsidy_withheld`` and
    ``garantieluecke_cf``: each is zero in every month, since no formula computes it yet, and
    none enters ``net_cf`` or a check, but ``claims_rider``, the riders' benefits, which
    ``net_cf`` subtracts where it is not 0 and :func:`net_cf_outgo_columns` names.

    Behind them stands ``transfer_out``, the core's cell of the capital paid out to another
    provider, beside ``transfer_in``: each is 0.0 in every month but where an entry of
    ``account_move_columns()`` or ``exit_other_columns()`` pays into it, and then
    ``column_payment(t, column)``, the payment :func:`net_cf` takes through ``payment_cf`` and
    the core's ``check_net_cf_resid`` rebuilds from the frame (``docs/core.md``, "The account
    movements and the further exits"). ``claims_transfer`` stays the product's own
    *Anbieterwechsel*, the decrement :func:`pols_transfer` at :func:`transfer_value_pp`.

    Override reason: the statement carries the annuity-paying count, the *Zulagen* and the
    six claim kinds, products/riester_rente/technical-notes.md:913-915
    """
    return (
        ("pols_if", pols_if),                                        # noqa: F821
        ("pols_annuity_pay", pols_annuity_pay),                      # noqa: F821
        ("premiums", premiums),                                      # noqa: F821
        ("zulagen", zulagen),                                        # noqa: F821
        ("claims_death", lambda t: claims(t, "DEATH")),              # noqa: F821
        ("claims_lapse", lambda t: claims(t, "LAPSE")),              # noqa: F821
        ("claims_transfer", lambda t: claims(t, "TRANSFER")),        # noqa: F821
        ("claims_lumpsum", lambda t: claims(t, "LUMPSUM")),          # noqa: F821
        ("claims_commutation", lambda t: claims(t, "COMMUTATION")),  # noqa: F821
        ("claims_annuity", lambda t: claims(t, "ANNUITY")),          # noqa: F821
        ("expenses", expenses),                                      # noqa: F821
        ("commissions", commissions),                                # noqa: F821
        ("net_cf", net_cf),                                          # noqa: F821
        ("liability_cf", liability_cf),                              # noqa: F821
        ("res_tariff", res_tariff),                                  # noqa: F821
        ("zzr", zzr),                                                # noqa: F821
        ("claims_partial", claims_partial),                          # noqa: F821
        ("claims_rider", claims_rider),                              # noqa: F821
        ("claims_annuity_bonus", claims_annuity_bonus),              # noqa: F821
        ("claims_survivor", claims_survivor),                        # noqa: F821
        ("transfer_in", transfer_in),                                # noqa: F821
        ("claims_va", claims_va),                                    # noqa: F821
        ("zulagen_reclaimed", zulagen_reclaimed),                    # noqa: F821
        ("subsidy_withheld", subsidy_withheld),                      # noqa: F821
        ("garantieluecke_cf", garantieluecke_cf),                    # noqa: F821
        ("transfer_out", transfer_out),                              # noqa: F821
    )


def result_cf_annual():
    """:func:`result_cf` summed into projection years, indexed by k.

    The twelve cash flow columns are **summed** over each projection year's months and the
    two counts are taken at the year's **start**, which is what they are everywhere else in
    the model.  It is a regrouping of the monthly frame and not a second projection: no
    cells is evaluated on a different basis to produce it.

    Indexed by the projection year ``k``, which is the annual-step model's own ``t``, so
    ``result_cf_annual().loc[k]`` is that model's row ``k`` and the two can be read side by
    side.  The contribution, the Zulage and the commission reproduce it exactly; the split
    of a year's exits between death, surrender and transfer does not, because the three now
    compete month by month, and the annuity and the expenses do not, because both are now
    paid as the months pass.

    Override reason: indexed by the projection year k of the valuation clock, the
    annual-step model's own t, and summed over each year's twelve-month slice,
    products/riester_rente/technical-notes.md:920
    """
    ks = list(range(proj_len_y()))
    flows = ["premiums", "zulagen", "claims_death", "claims_lapse", "claims_transfer",
             "claims_lumpsum", "claims_commutation", "claims_annuity", "expenses",
             "commissions", "net_cf", "liability_cf"]
    df = result_cf()
    out = {"pols_if": [pols_if(12 * k) for k in ks],
           "pols_annuity_pay": [pols_annuity_pay(12 * k) for k in ks]}
    for col in flows:
        out[col] = [float(df[col].iloc[12 * k:12 * k + 12].sum()) for k in ks]
    return pd.DataFrame(out, index=pd.Index(ks, name="k"))           # noqa: F821


def result_acct():
    """Result table of the two state variables and the subsidy chain, indexed by year k.

    The model's **annual** view: the account and the guarantee side by side with the
    contribution that drives both, so a reader can follow the *Garantielücke* opening and
    closing.  Every quantity here moves once a *Versicherungsjahr* — one contribution, one
    Zulage, two charges, one interest credit — which is why it is indexed by ``k`` and why
    the interest credit lives here rather than in the monthly cash flow statement.

    ``age`` and ``contract_year`` are published beside them so the annual frame can be read
    without converting; ``mort_rate`` is the year's annual rate and ``mort_rate_mth`` the
    twelfth the recursion applies, printed together because confusing the two is the easiest
    way to break a monthly model of an annual product.  Not part of the cash flow statement
    and not asserted by the conventions suite; it is the frame the technical notes' worked
    example reads its per-policy columns from.
    """
    ks = list(range(proj_len_y()))
    return pd.DataFrame(                                             # noqa: F821
        {
            "age": [age_y(k) for k in ks],
            "contract_year": [policy_year_y(k) for k in ks],
            "pols_if": [pols_if(12 * k) for k in ks],
            "mort_rate": [mort_rate(12 * k) for k in ks],
            "mort_rate_mth": [mort_rate_mth(12 * k) for k in ks],
            "income_ref": [income_ref(k) for k in ks],
            "zulage_entitlement_pp": [zulage_entitlement_pp(k) for k in ks],
            "zulage_pp": [zulage_pp(k) for k in ks],
            "mindesteigenbeitrag_pp": [mindesteigenbeitrag_pp(k) for k in ks],
            "eigenbeitrag_pp": [eigenbeitrag_pp(k) for k in ks],
            "acq_charge_pp": [acq_charge_pp(k) for k in ks],
            "admin_charge_pp": [admin_charge_pp(k) for k in ks],
            "prem_to_av_pp": [prem_to_av_pp(k) for k in ks],
            "int_credited_pp": [int_credited_pp(k) for k in ks],
            "int_credited": [int_credited(k) for k in ks],
            "dk_pp": [dk_pp(k) for k in ks],
            "surplus_acct_pp": [surplus_acct_pp(k) for k in ks],
            "av_total_pp": [av_total_pp(k) for k in ks],
            "guar_pp": [guar_pp(k) for k in ks],
            "garantieluecke_pp": [garantieluecke_pp(k) for k in ks],
        },
        index=pd.Index(ks, name="k"),                                # noqa: F821
    )


# ---------------------------------------------------------------------------
# References

data = ("Interface", ("..", "Data"), "auto")

tables = ("Interface", ("..", "CoreTables"), "auto")

point_id = 1

pd = ("Module", "pandas")
