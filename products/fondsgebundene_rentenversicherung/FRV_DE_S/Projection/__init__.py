# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The by-policy projection of the :mod:`~.FRV_DE_S` model.

The Space is parameterized by ``point_id``, so ``Projection[1]`` is an ItemSpace
projecting model point 1::

    >>> Projection[1].result_cf()          # the worked example's anchor cell
    >>> Projection.point_id = 7            # or switch the default

``t`` counts **policy months from the contract's own inception** and is **0-based**:
``t = 0`` is the inception month, so ``t = 60`` means the same thing on every model point —
the first month after the acquisition-charge instalment ends. The frame runs
``t = t_start() ... proj_len() - 1`` with ``t_start() = duration_m_init`` — 0 for new
business, 96 for the in-force cell — and ``proj_len() = 12 x (annuity_omega_age() -
issue_age)``, the end age of the table of the annuity role, which is the **number** of
policy months from inception and so the frame's **exclusive end**. The *Aufschubzeit* is
``t = t_start() ... payout_t() - 1`` with ``payout_t() = 12 x (ret_age - issue_age)``, the
core's *Rentenbeginn*, lengthened by an agreed extension of the deferment
(``payout_start_mth()``, ``docs/core.md``, "The klassische RV on the payout of the core"): the
end of its last month is *Rentenbeginn*, the units are
cancelled, the share ``annuitize_share`` of the *Fondsguthaben* is converted at the
*Rentenfaktor* and the rest is paid as capital; from ``payout_t()`` on the annuitants are in
payment on the core's payout phase (``docs/core.md``, "The FRV on the payout of the core").
The contractual policy year is the 1-based label ``policy_year(t) = t // 12 + 1``, derived
and never indexed by.

.. rubric:: Input data

Inputs are **external files**: plain CSVs living in the model folder's parent directory,
``products/fondsgebundene_rentenversicherung/``, read at run time rather than stored
inside the model. The model folder therefore holds nothing but formulas — no ``_data/``,
no IOSpec, no embedded values — so a diff of the model shows logic changes only, and an
input can be edited or swapped without rewriting the model. This follows
``annuallife.TradLife_A``; contrast ``basiclife.BasicTerm_S``, which keeps its inputs
*inside* the model through modelx's IOSpec machinery.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``FRV_DE_S`` folder without its parent's CSVs produces a model that reads and then fails
on first evaluation.

Each table has a filename Reference and a reader Cells, both on
:mod:`~.FRV_DE_S.Data`, reached here through the ``data`` Reference:

========================  =================================  ==========================
Reference                 Cells                              File
========================  =================================  ==========================
model_point_file          data.model_point_table()           model_point_table.csv
lapse_file                data.lapse_table()                 lapse_table.csv
charge_file               data.charge_table()                charge_table.csv
fund_scenario_file        data.fund_scenario_table()         fund_scenario_table.csv
rentenfaktor_file         data.rentenfaktor_table()          rentenfaktor_table.csv
prem_freq_file            data.prem_freq_table()             prem_freq_table.csv
param_file                data.param()                       param_tariff_type.csv
(no file)                 tables.q(), through the core       mort_table in param_tariff_type.csv;
                                                             generation rows in param_table_keys.csv
========================  =================================  ==========================

.. rubric:: Naming

Cells names follow lifelib's ``basiclife.BasicTerm_S`` and ``savings.CashValue_SE``
wherever those models have an analogue — ``pols_*`` for policy counts, ``av_*`` for the
account value, ``*_pp`` for per-policy amounts, ``claims(t, kind)`` with an uppercase
``kind`` string, ``av_pp_at(t, timing)`` and ``pols_if_at(t, timing)`` for the
within-month reads. Three German terms of art keep their German form in the cells names
too — ``beitragssumme``, ``stornoabzug``, ``rentenfaktor`` — because each names a
quantity with a statutory or contractual definition and no English equivalent that would
not mislead. ``expenses`` is the insurer's own outgo **excluding commission** and
``commissions`` is its own cells and its own :func:`result_cf` column, which is what
``expenses`` means on every delib model that has a commission to publish. The technical
notes use compact actuarial symbols. The mapping is:

=========================  ===============================  =========================
Notes symbol               Cells                            Meaning
=========================  ===============================  =========================
(none)                     model_point()                    The selected model point row
t0                         t_start()                        duration_m_init (0-based)
n                          proj_len()                       Policy months from inception;
                                                            the frame's exclusive end
y(t)                       policy_year(t)                   t // 12 + 1 (1-based label)
x(t)                       age(t)                           Attained age in month t
S                          beitragssumme()                  Sum of premiums payable
(none)                     prem_due(t)                      Is an instalment due in month t
B(t)                       prem_charged_inst_pp(t)          Gross Beitrag due in month t
Z(t)                       topup_pp(t)                      Zuzahlung in month t
B(t) + Z(t)                prem_inst_pp(t)                  Premium per policy in month t
d(t)                       dynamik_factor(t)                Beitragsdynamik factor
alpha(t)                   charge_acq_pp(t)                 Acquisition instalment
(ledger)                   cum_charge_acq_pp(t)             Acquisition charge to date
beta B(t)                  charge_admin_prem_pp(t)          Premium-based admin charge
A(t)                       prem_to_av_pp(t)                 Anlagebeitrag - what buys units
C(t)                       prem_cum_end_pp(t)               Cumulative gross premiums paid
p(t)                       unit_price(t)                    Anteilspreis at the END of t
p_open(t)                  unit_price_open(t)               Anteilspreis at the START of t
i(t)                       fund_return_net_mth(t)           Monthly return net of the TER
(scenario)                 fund_return_gross_ann(t)         Gross annual return
(scenario)                 fund_ter_ann(t)                  Fund TER, netted off the return
u(t)                       units_pp(t)                      Units at the START of month t
du(t)                      units_bought_pp(t)               Units bought with A(t)
(cancellations)            units_cancelled_pp(t)            Units cancelled for charges
F(t)                       av_pp(t)                         Fondsguthaben, u(t) p_open(t)
F_tau(t)                   av_pp_at(t, timing)              BEF_CHARGE / AFT_CHARGE /
                                                            AFT_WD / BEF_DECR
(in force)                 av_at(t, timing)                 av_pp_at(t, timing) pols_if(t)
gamma_m                    gamma_rate_mth()                 charge_admin_av_ann() / 12
gamma_m F(t)               charge_admin_fund_pp(t)          Fund-based admin charge
SK                         charge_policy_fee_pp(t)          Stueckkosten
W(t)                       withdrawals_pp(t)                Teilentnahme
D(t)                       db_floor_pp(t)                   Guaranteed minimum death benefit
K(t)                       nar_pp(t)                        Riskiertes Kapital
(none)                     db_pp(t)                         What a death claim actually pays
q_I(t)                     mort_rate_tariff_mth(t)          First-order monthly death rate
q(t)                       mort_rate_mth(t)                 Second-order monthly death rate
(base)                     mort_rate_base(t)                Table rate on the own sex, base of q
f                          mort_be_factor                   0.75; q(t) = f x base / 12
(table)                    lapse_rate_base(t)               Table lapse rate
(tax)                      lapse_tax_step(t)                x 2.5 in the threshold year
w(t)                       lapse_rate_mth(t)                Monthly lapse rate; w(n-1) = 0
l(t)                       pols_if(t)                       In force at the START of month t
l(t)(1-q), l(t+1)          pols_if_at(t, timing)            BEF_DECR / AFT_DEATH / AFT_DECR
sigma                      stornoabzug_rate()               Stornoabzug rate
R_g, R_c, R                rentenfaktor_guar(),             Euro of monthly annuity per
                           rentenfaktor_curr(),             10 000 EUR of Fondsguthaben
                           rentenfaktor_applied()
(none)                     av_maturity_pp()                 Fondsguthaben at Rentenbeginn
(none)                     annuity_mth_pp()                 The monthly annuity it buys
net_cf(t)                  net_cf(t)                        Non-unit cash flow, income positive
liability_cf(t)            liability_cf(t)                  The same stream, outgo positive
=========================  ===============================  =========================

.. rubric:: net_cf is the non-unit stream

This is the convention everything else hangs on. Every benefit this contract pays before
*Rentenbeginn* is funded by cancelling the policyholder's **own** units, so a gross
presentation would count the same money twice::

    net_cf(t) = charge_acq(t) + charge_admin_prem(t) + charge_admin_fund(t)
                + charge_policy_fee(t) + charge_risk(t) + stornoabzug(t)
                - expenses(t) - commissions(t) - death_strain(t)

Charges in, expenses, commission and the death strain out. ``expenses`` **excludes**
commission, which is :func:`commissions` and its own :func:`result_cf` column: that is the
library-wide split, stated on ``KLV_DE_S``, ``Basis_DE_S``, ``Riester_DE_S`` and
``RLV_DE_S`` too, and the opposite of the frlib chassis, where commission sits inside the
expense total. Whichever convention a model takes, taking both at once double-counts the
commission.

The **death strain** is the whole of the insurer's cost per death: the death benefit is
observed *before* that month's *Risikobeitrag*, so what the insurer funds out of its own
pocket is exactly the *riskiertes Kapital* ``nar_pp(t)`` and nothing else. Everything that
moves through the unit fund — ``premiums``, ``prem_to_av``, ``claims_death``, ``claims_lapse``,
``claims_maturity``, ``withdrawals``, ``av_releases`` — is published as a
:func:`result_cf` column and is **excluded** from ``net_cf``, and
:func:`check_benefit_funding` asserts that those columns net exactly::

    claims_death + claims_lapse + claims_maturity + withdrawals + stornoabzug
        = av_releases + death_strain

Booking the whole *Fondsguthaben* as an insurer outgo is the first-order failure mode of
a unit-linked liability model, and it is the reason the gross columns are published
rather than dropped: a reader can see what was excluded.

The fund's **TER** is a third category again. It never leaves the *Anteilspreis*, so it
appears nowhere in the ledger and is netted off the assumed gross return instead.
Charging it explicitly double-counts; ignoring it overstates the policyholder's return.

.. rubric:: Withheld from the premium, or cancelled out of the fund

The *Beitragsverrechnung* withholds the acquisition instalment and the premium-based
administration charge **before** units are bought::

    A(t) = B(t) + Z(t) - alpha(t) - beta B(t)        then  du(t) = A(t) / p_open(t)

while the fund-based administration charge, the *Stückkosten* and the *Risikobeitrag* are
levied **after** the month's return, by cancelling units that already exist. The
distinction is not cosmetic and it is the model's most easily-hidden error: a model that
nets the fund-based charge out of the *Beitrag* gives the right answer while premiums are
paid and the wrong answer the moment they stop. Model point 7 goes *beitragsfrei* at
``t = 120`` on a zero-return fund; from there ``premiums(t)`` is zero while
``charge_admin_fund(t)`` and ``charge_policy_fee(t)`` continue, and the fund decays. That
decay is the product fact § 165 VVG makes possible, not a modelling artefact.

:func:`check_units_roll_fwd` and :func:`check_av_roll_fwd` look redundant and are not.
The unit identity has **no price term at all** — ``u(t+1) = u(t) + du(t) - cancelled(t)``
— so it fails if a charge is taken in euro without cancelling the matching units. The
account identity carries the return and fails if the price is applied at the wrong point
in the month. An implementation can pass either one alone.

.. rubric:: Two mortality bases, and the wedge between them

The *Risikobeitrag* is priced on a **death** table, the first-order DAV 2008 T proxy
``dav2008t_proxy`` of the core's table factory, which the tariff chooses in the row
``mort_table`` of ``param_tariff_type.csv``; for the generations 2000, 2005 and 2007 the
rows of ``param_table_keys.csv`` choose the DAV 1994 T proxy ``dav1994t_proxy`` instead,
in the first order and in the best estimate alike, through the core's ``mort_table_access``. The tariff rate is the core's
``mort_rate_tariff_at_age``, the unisex blend of the table's two sexes at
``unisex_mix_male = 0.5`` for the generations from 2013, and for the generations 2000, 2005,
2007, 2008 and 2012 the table of the policy's own sex (:func:`mort_tariff_unisex`, 0 there).
The projection decrements
on the **second-order** best estimate, ``mort_be_factor = 0.75`` times the table's rate on
the policy's **own sex**, the core's ``mort_rate_at_age``. The difference is the
*Risikoergebnis*. It is no fixed share of the *Risikobeitrag*: at 40 the best estimate is
0.858 of the tariff rate for a man and 0.642 for a woman, so a man's contract keeps about
14 % of its *Risikobeitrag* and a woman's about 36 %. (Until the switch to the table
factory both rates stood on one unisex file and the share was exactly 25 %.) A model that
uses one basis for both makes the risk result identically zero and deletes the mechanic.

The conversion guarantee rests on a **third** basis, an annuity table (DAV 2004 R),
reached through :func:`rentenfaktor_guar` and ``rentenfaktor_table.csv``. **No cells
reads both tables**, which is the arithmetic form of the statement that a German
fondsgebundene contract carries two mortality bases at once.

The two monthly conversions are deliberately different, and mixing them is a listed
pitfall. Mortality is split **linearly**, ``mort_rate_mth = mort_rate / 12``, because the
tariff's own *Risikobeitrag* is ``q(x)/12`` times the *riskiertes Kapital* and the charge
and the decrement must rest on the same split or the model manufactures a risk result out
of a rounding convention. Lapse is split **geometrically**, ``1 - (1 - lapse_rate)^(1/12)``,
because nothing is priced off it and the annual rate is the observable to reproduce. The
fund **return** is compounded geometrically for the same reason the lapse rate is: it is
an effective annual rate, while a German tariff's charge rates are nominal.

.. rubric:: The additive rating

A rated risk carries an additive extra mortality, ``rating_add_permille`` per mille of the
sum (:func:`rating_add_pp`, a yearly rate). It is added to the annual rate **after** every
other factor and capped at 1: to the first-order rate of :func:`mort_rate_tariff_mth`, so
the *Risikobeitrag* of the month rises with it, and to the second-order rate of
:func:`mort_rate_mth`, so the decrement of the projection rises with it. The *Risikoergebnis*
therefore stays the difference of the two, as before. The rating acts only in the
*Aufschubzeit*; the payout runs on the table of the annuity role as it does without it. The
*Risikobeitrag* stays limited to the *Fondsguthaben* (:func:`charge_risk_pp`). Zero on the
neutral value, where both rates are those of the tables, unchanged. The column's other
rating items, ``rating_factor``, ``rating_age_shift`` and ``rating_end_m``, are not read
here: the rule has no end month, so a point with ``rating_end_m`` above 0 is rated for the
whole *Aufschubzeit*.

.. rubric:: The acquisition charge, its window, and the in-force cell

``zillmer_amount("res") = charge_acq_bsum_once x beitragssumme()`` — 2.50 % of the sum of premiums
**payable**, which is the *Höchstzillmersatz* — spread in equal instalments over
``acq_window_months() = 12 x min(acq_spread_years, prem_term_y)`` months at the
policy's own premium frequency. On the anchor cell that is 1 800,00 € over 60 monthly
instalments of 30,00 €, which is **15 % of each of the first 60 premiums, ``t = 0 ... 59``,
and nothing from ``t = 60``**. On model point 12, whose premium term is two years, the
window is 24 months
and the instalment count is 24, not 60; on the quarterly, half-yearly and annual cells it
is 20, 10 and 5 instalments of the corresponding size.

``beitragssumme()`` is the sum of premiums **payable at the initial level**. It does not
shrink when a contract lapses or goes *beitragsfrei*, and it does not grow with a
*Beitragsdynamik* increment — a real tariff re-zillmers each accepted increment over its
own sixty months, and an increment cannot be assumed at inception. The bias that leaves,
an understated acquisition charge on a dynamic contract, is stated rather than hidden.

An **in-force** model point opens after the window has closed. Model point 6 starts at
``t = 96``, so ``charge_acq(t)`` is zero at every projected month **and**
``commissions(96)`` carries no *Abschlussprovision*: the acquisition commission and the
issue expense fall at ``t = 0`` and only there, and ``t = 0`` is not in that model point's
frame. That is the whole of the difference between an in-force cell and a new-business one
on this chassis.

.. rubric:: The Beitragsrückgewähr, and why prem_cum_end_pp is a state variable

On the composite death benefit the floor is the **premiums paid**, so the net amount at
risk is ``max(C(t) - F(t), 0)`` — positive early and after a market fall, vanishing once
the fund overtakes the premiums paid. That makes ``prem_cum_end_pp`` a genuine state variable
of this product rather than a reporting convenience, and it makes the risk charge a
quantity that has to be recomputed every month. ``C(t)`` is the premiums **paid**, gross:
on the anchor cell ``prem_cum_end_pp(59) = 12 000,00 €`` against ``sum of prem_to_av_pp`` over
the same months of 9 720,00 €, so reading the floor off the premiums *invested* would
understate the death benefit by 19 %.

The floor is chosen by ``death_benefit_form``: ``account`` gives no floor and therefore no
*Risikobeitrag* at all (model points 2 and 13); ``premium_refund`` is the composite;
``pct_account`` is a multiple of the fund, so the net amount at risk grows with it; and
``sum`` is a fixed *garantierte Mindesttodesfallleistung*, which on a decaying
paid-up fund makes the risk charge grow without limit — model point 7 exists to show
that. The floor at zero in :func:`nar_pp` is not decoration: without it the contract
would pay the insurer a negative charge in every month the fund is above the floor and
the death strain would turn negative, silently booking the fund's growth as insurance
profit.

.. rubric:: The Rückkaufswert is the Fondsguthaben

§ 169 VVG sends a fondsgebundene contract to the *Zeitwert*, and on a pure unit-linked
contract with no insurer-given guarantee the *Zeitwert* **is** the *Fondsguthaben*. There
is no discounting, no *Rechnungszins*, no mortality basis, no *Zillmerung* residue and no
second-basis *Mindestrückkaufswert* anywhere in this model — the protection for the
policyholder sits earlier, in the sixty-month spreading of the acquisition charge, which
is why the surrender value is positive from the first month. A *Stornoabzug* is
permissible only if agreed, quantified and appropriate, and **never for unamortised
acquisition costs**: ``stornoabzug_pp(t)`` is therefore a flat rate on the
*Fondsguthaben* and is deliberately **not** a function of
``zillmer_amount("res") - cum_charge_acq_pp(t)``. Only ``std_high`` carries a non-zero rate,
and only model point 5 uses it.

.. rubric:: The last month, and the age at Rentenbeginn

``lapse_rate_mth(proj_len() - 1) = 0``. The end of the last projected month is
*Rentenbeginn*, so a surrender and an annuitisation are the same event releasing the same
*Fondsguthaben*, and the whole surviving cohort is booked as ``pols_maturity``. No cash
flow moves either way; the convention only decides the split between the lapse total and
the maturity count, and it is what the closure identity reproduces. It is frlib's
convention on ``TD_FR_S`` and delib adopts it.

``age(proj_len() - 1) = ret_age - 1``, because the annuity begins at the **end** of
that month. The *Rentenfaktor* is read at ``ret_age`` and not at ``age(proj_len() -
1)``: on
the anchor cell 25.00 at 67, not the 24.45 an off-by-one would fetch at 66. The rule
applied is ``max(guaranteed, current)`` — a guarantee **with upside**, so a model that
applies only the guaranteed factor understates the benefit whenever the current tariff is
richer. On ``std_2026`` the two are equal, so the ``max()`` is exercised without injecting
an unsourced uplift; model point 13 carries ``rich_current``, where the current factor is
12 % higher and the ``max()`` visibly bites.

.. rubric:: The reduction in yield

:func:`reduction_in_yield` is the product's defining metric, because on a contract with
no *Rechnungszins* the charge stack **is** the economics. It is the reference gross return
less the internal rate of return the policyholder's own money actually earns, computed on
a **single persisting contract** — no survivorship, no lapse — because a reduction in
yield is a statement about one policy.

**It is a delib-defined measure and it is not the statutory *Effektivkostenquote***. The
German figure is aligned to the total-cost-indicator method of the PRIIPs RTS over a
specified recommended holding period, and this model implements neither. Any level it
produces is arithmetic on this library's own [std] charge stack and **must never be
quoted as a market figure**.

.. rubric:: Modules that are off in the base run

Three constructions are implemented and switched off, so the base run reproduces the
worked example while the machinery stays visible and testable:

- **Dynamic lapse**, ``lapse_dyn_beta = 0``, with 0.15 as the reference value.
  ``lapse_dyn_add(t) = beta x max(0, 1 - av_pp(t)/prem_cum_end_pp(t))`` raises the lapse rate
  while the contract is under water against the premiums paid. Unit-linked lapse is
  market-sensitive precisely because the exit is at fund value on short notice. Switched
  on it bites hardest on model point 12, whose stress path leaves the fund far below the
  premiums paid for years.
- **The *Ablaufmanagement* glide**, off unless ``ablauf_flag()``. A linear ramp of the
  **gross** return from the scenario's rate to ``mmkt_return_ann = 1.50 %`` over the last
  ``glide_months = 60`` months. With one fund and a deterministic return, a reallocation
  and a change of assumed return are the same thing, so this is the honest representation
  of what is known — and nothing about a real *Ablaufmanagement* was established, not
  whether it is opt-in, not the ramp length, not the destination.
- **The *Überschussbeteiligung*.** A unit-linked contract's surplus arises from the risk
  and cost results only, and the model computes the risk result but credits none of it
  back. The omission biases the projected *Fondsguthaben* **downward**, which is the
  honest direction for a charge demonstration.

*Beitragsfreistellung* is a fourth case and is different in kind: it is a **model point
election**, the core's ``pup_m`` read through ``event_t``, and not a cohort decrement. A paid-up policy's fund and its
*Beitragsrückgewähr* base both depend on the month it went paid-up, so a cohort-level
paid-up rate would need one sub-cohort per month — a two-dimensional recursion over 360
months for a second-order effect. The model reproduces the mechanic exactly on one cell
rather than approximately on all of them, and the [std] 1 % p.a. paid-up rate a cohort
implementation would use is recorded and not implemented. Omitting it biases the
projected charge income **upward**.

.. rubric:: Sign convention

:func:`net_cf` is **income positive**, which is the library-wide sign and the notes' own
orientation. :func:`liability_cf` publishes the same stream outgo-positive,
``liability_cf(t) = -net_cf(t)`` exactly, so a best-estimate non-unit liability is
``sum v(t) liability_cf(t)`` over whatever discount curve the valuation layer supplies,
with the unit liability added at market value. Both are columns of :func:`result_cf`, so
the identity is verifiable in the frame rather than only in prose.

The shape to expect is a large negative ``net_cf`` in the inception month ``t = 0`` — on
the anchor cell -1 966,23 €, because the 2.50 % acquisition commission and the issue
expense both fall
there while the acquisition charge that funds them arrives over sixty months — then a
thin positive margin that grows with the fund as the *kapitalbezogene* charge compounds
against it.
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

# ----------------------------------------  the model point

def prem_charged_inst_level_pp():
    """The *Beitrag* the policy states, per instalment, at the initial level.

    It **already contains** whatever *Ratenzahlungszuschlag* the tariff applied for paying
    more often than annually, so nothing in this model loads it again — re-applying the
    fractionation loading is a listed pitfall.  :func:`prem_charged_inst_pp` is what is
    actually due in a given month, after the frequency, the premium term, any
    *Beitragsfreistellung* and any *Beitragsdynamik*.
    """
    return float(model_point()["prem_charged_inst_level_pp"])


def prem_gross_level_pp():
    """The annual premium per policy the instalments state: ``prem_charged_inst_level_pp() x
    instalments()``, the *Einmalbeitrag* on the ``single`` form.

    The constant of the core's premium of the month ``prem_gross_level_pp_mth`` and of a
    change in its hook ``prem_gross_level_pp_changes``, whose values are premiums of a year:
    this product states its premium per instalment, the *Ratenzahlungszuschlag* inside, in
    the column ``prem_charged_inst_level_pp``, and :func:`prem_charged_inst_level_pp_mth`
    reads a change back as an instalment.

    Override reason: the premium is stated per instalment, the year's premium is it times the
    instalments, products/fondsgebundene_rentenversicherung/technical-notes.md:655
    """
    if prem_form() == "single":
        return prem_charged_inst_level_pp()
    return prem_charged_inst_level_pp() * instalments()


def prem_charged_inst_level_pp_mth(t):
    """The *Beitrag* per instalment at the level of month t, before the *Beitragsdynamik*.

    :func:`prem_charged_inst_level_pp` changed from an event month on by the core's hook
    ``prem_gross_level_pp_changes``, through ``event_value``: a change's premium of a year
    over the instalments of month t, ``instalments_mth(t)``.  The stated instalment, to the
    bit, where no change is agreed or in effect.
    """
    changes = tuple((m, value / instalments_mth(t))                  # noqa: F821
                    for m, value in prem_gross_level_pp_changes())   # noqa: F821
    return float(event_value(prem_charged_inst_level_pp(), changes, t))  # noqa: F821


def prem_gross_level_pp_changes():
    """The agreed premium adjustment of the year's premium: from the policy month
    ``prem_adj_m()`` on, ``prem_adj_factor_agreed()`` times ``prem_gross_level_pp()``, as one
    pair ``(m, value)``; ``()`` where ``prem_adj_m()`` is 0, never, and on the ``single`` form.

    The hook of :func:`prem_gross_level_pp_mth`, read by :func:`prem_charged_inst_level_pp_mth`:
    from the adjustment's month on the policyholder pays the premium times the agreed factor,
    and the units follow the premiums actually paid.  The *Beitragssumme* and the acquisition
    charges stay on the premium of the conclusion.  An adjustment of a month before the
    valuation date acts in no month of the frame, which ``event_value`` decides.

    Override reason: the agreed premium adjustment changes the product's premium from its own
    event month on, docs/core.md, "The agreed events", rule 4
    """
    if prem_adj_m() == 0 or prem_form() == "single":                 # noqa: F821
        return ()
    return ((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)  # noqa: F821


def pup_start_mth():
    """The first paid-up month of the agreed *Beitragsfreistellung*, on the scale of
    ``duration_mth``: ``duration_mth(event_t(pup_m()))``, the policy months ``pup_m() - 1``.

    The model point carries the election as its first paid-up policy month, the core's
    :func:`pup_m`, counted from 1 with 0 for never; the core's ``event_t`` translates it
    into the month of the frame, so model point 7, with policy month 121, goes paid-up at
    ``t = 120``, and policy month 1 is an event month like any other, paid-up from
    inception.  -1 where ``pup_m()`` is 0, never.  The core's state of a month,
    ``prem_status_mth``, reads it, also for an election before the valuation date, and
    :func:`prem_charged_inst_pp` asks it through ``prem_flows``.

    *Beitragsfreistellung* is a **model point election** on this chassis, not a cohort
    decrement, and the reason is in the Space docstring.  From its month the premium and
    the charges withheld from it stop, while the fund-based charges, the *Stückkosten* and
    the *Risikobeitrag* continue by unit cancellation — which is why a paid-up unit-linked
    contract decays.

    Override reason: the election takes effect in its policy month,
    products/fondsgebundene_rentenversicherung/technical-notes.md:127
    """
    m = pup_m()
    return duration_mth(event_t(m)) if event_is_set(m) else -1      # noqa: F821


def death_benefit_form():
    """The *Todesfallleistung* shape: ``account``, ``premium_refund``, ``pct_account`` or ``sum``.

    The four shapes German insurers use, in ascending order of the risk they impose:
    the fund itself (no net amount at risk, no *Risikobeitrag* at all), *Beitragsrückgewähr*
    (the composite, and the only shape with any corroboration in this library's corpus), a
    percentage of the fund, and a fixed *garantierte Mindesttodesfallleistung*.  From the
    model point's ``death_benefit_form`` column, in the common spelling of its values;
    raises ``ValueError`` for a form this product does not compute.
    """
    v = model_point()["death_benefit_form"]
    if v not in ("account", "premium_refund", "pct_account", "sum"):
        raise ValueError("invalid death_benefit_form")
    return v


def db_pct():
    """The multiple of the *Fondsguthaben* used by the ``pct_account`` death benefit.

    **[std]** at 1.10 on the two model points that carry it, chosen to give a positive net
    amount at risk that grows with the fund rather than vanishing as the
    *Beitragsrückgewähr* one does.  Commonly quoted market values are 100 %, 105 % and
    110 %; none was established.
    """
    return float(model_point()["db_pct"])


def cost_group():
    """The key into ``charge_table.csv`` naming this policy's cost group, its charge scale."""
    return model_point()["cost_group"]


def rentenfaktor_id():
    """The key into ``rentenfaktor_table.csv`` naming this policy's conversion factors."""
    return model_point()["rentenfaktor_id"]


def unit_price_init():
    """The *Anteilspreis* at the projection's opening, ``unit_price_open(t_start())``.

    100.00 EUR on every new-business cell, which makes the unit counts readable; 118.40 on
    the in-force cell, where it is the price a *Standmitteilung* would report.
    """
    return float(model_point()["unit_price_init"])


def topup_amount():
    """The *Zuzahlung* — an additional single premium into an existing contract.

    It buys units like a premium, pays its own *Zuzahlungskosten* and no
    *beitragsbezogene* charge, and raises the *Beitragsrückgewähr* base.  It does **not**
    raise :func:`beitragssumme`, for the same reason a *Beitragsdynamik* increment does
    not.

    Override reason: the product's read cell of the column gives the value the core's gives and stays as
    it was, docs/core.md, "The agreed events"
    """
    return float(model_point()["topup_amount"])


def wd_amount():
    """The *Teilentnahme* — a partial withdrawal during the *Aufschubzeit*.

    An owner election, not a claim, so it is published as :func:`withdrawals` and never as
    ``claims_wd``.  It is a partial surrender with a partial surrender's tax consequences,
    and it is settled by cancelling units at the closing *Anteilspreis*.

    Override reason: the product's read cell of the column gives the value the core's gives and stays as
    it was, docs/core.md, "The agreed events"
    """
    return float(model_point()["wd_amount"])


def guarantee_fee_ann():
    """The fee of the guarantee as a yearly rate of the account value, from the model point's
    ``guarantee_fee_ann`` column; 0.0, the neutral value of the class.

    Read by :func:`guarantee_fee_pp`, which takes a twelfth of it out of the *Fondsguthaben*
    in every month of the *Aufschubzeit* where it is above 0.
    """
    return float(model_point()["guarantee_fee_ann"])


def glide_rule_id():
    """The key of the policy's *Ablaufmanagement* rule, a row of *glide_rule_table.csv*.

    From the model point's ``glide_rule_id`` column: ``none`` for no *Ablaufmanagement*,
    ``standard`` for the glide this model computes.  Raises ``ValueError`` for a key the
    table has no row for.
    """
    v = model_point()["glide_rule_id"]
    if v not in data.glide_rule_table_dict()["glide"]:               # noqa: F821
        raise ValueError("invalid glide_rule_id " + str(v))
    return v


def ablauf_flag():
    """Whether *Ablaufmanagement* — the de-risking glide before *Rentenbeginn* — is on.

    The column ``glide`` of *glide_rule_table.csv* at the policy's :func:`glide_rule_id`.
    Represented as a linear ramp of the **gross** return down to ``mmkt_return_ann`` over
    the last ``glide_months`` months.  With one fund and a deterministic return that is
    arithmetically the same thing as a reallocation, and it is the honest representation
    of what is known: no ramp length, destination or opt-in rule was established.
    """
    return bool(data.glide_rule_table_dict()["glide"][glide_rule_id()])   # noqa: F821


def glide_start_mth():
    """The policy month from which the *Ablaufmanagement* runs, the core's phase ``glide``:
    ``payout_t() - glide_months``, not before 0, where :func:`ablauf_flag` is set; -1, none.

    The glide covers the last ``glide_months`` months of the *Aufschubzeit*, the months
    whose ``(payout_t() - 1) - t`` lies below ``glide_months``, and the core's
    ``claim_status_mth`` turns ``annuity`` at :func:`payout_t`; FRV's clock counts policy
    months from inception, so the month is on the scale of ``duration_mth``.

    Override reason: the Ablaufmanagement of the rule of glide_rule_table.csv runs over the
    last glide_months months before Rentenbeginn,
    products/fondsgebundene_rentenversicherung/model.md:379
    """
    if not ablauf_flag():
        return -1
    return max(0, payout_t() - param("glide_months"))                # noqa: F821


def kapitalwahl():
    """Whether the *Kapitalwahlrecht* is elected at *Rentenbeginn*.

    One fact in two columns: the share annuitised, :func:`annuitize_share`, leads, and an
    elected *Kapitalwahlrecht* asks for the share 0, the whole *Fondsguthaben* taken as
    capital; :func:`annuitised_share` refuses another share with the names of the two
    columns.  **No take-up rate was established**, so this is an election of the point
    rather than an assumption.
    """
    return bool(model_point()["kapitalwahl"])


def annuitize_share():
    """The share of the *Fondsguthaben* converted into the annuity at *Rentenbeginn*, 0 to 1,
    from the model point's ``annuitize_share`` column; 1.0, the neutral value of the class.
    """
    return float(model_point()["annuitize_share"])


def annuitised_share():
    """The share of the capital converted into the annuity at *Rentenbeginn*: the column
    :func:`annuitize_share`, which leads.

    Where the *Kapitalwahlrecht* is elected (:func:`kapitalwahl`) the share must be 0, the
    whole *Fondsguthaben* paid as capital; another share raises ``ValueError`` naming
    ``kapitalwahl`` and ``annuitize_share``.  The rest of the *Fondsguthaben*, ``1 -`` the
    share, is the capital paid at *Rentenbeginn*, :func:`claims` ``"MATURITY"``; the share
    buys the annuity, :func:`av_annuitised`, and the core's instalments of the payout take it.

    Override reason: the capital choice of FRV is its column annuitize_share, which leads, and
    kapitalwahl asks for the share 0 (docs/core.md, "The payout phase")
    """
    share = annuitize_share()
    if kapitalwahl() and share != 0.0:
        raise ValueError("kapitalwahl True needs annuitize_share 0, the point states "
                         + repr(share))
    return share


# ----------------------------------------  the frame

def horizon_age():
    """The attained age at which the projection ends: the core's ``annuity_omega_age()``, the
    end age of the table of the annuity role.

    So ``proj_len() = 12 x (annuity_omega_age() - issue_age())``, a period **count** and the
    frame's **exclusive** end: ``result_cf()`` covers ``t = t_start() ... proj_len() - 1``,
    the *Aufschubzeit* up to :func:`payout_t` and the payout behind it, up to the age nobody
    in payment reaches.

    Override reason: the frame runs over the *Aufschubzeit* and the payout of the annuity to
    the end age of the annuitants' table (docs/core.md, "The FRV on the payout of the core")
    """
    return annuity_omega_age()                                       # noqa: F821


def payout_start_mth():
    """The completed policy months at *Rentenbeginn*, where the payout phase starts, lengthened
    by an agreed extension of the deferment; -1, none.

    ``12 x (ret_age() - issue_age())``, the months from issue to the attained age the model
    point states as *Rentenbeginn*, plus the core's :func:`deferment_extension_m` of it: the
    months of an extension agreed from ``extend_m`` by ``extend_term_m``, where the extension
    acts and lies before that start.  -1 where ``ret_age()`` is 0, as the core has it.  The
    fund, its charges and the risk charge run to the extended start; the premium stops at the
    agreed premium term ``prem_term_m``, so the extension is premium-free; and the annuity is
    struck at the *Rentenfaktor* of the later age, :func:`rf_age`, behind the last age of the
    table, :func:`rf_table_age`.

    Override reason: an agreed extension moves the start of the payout later by its months,
    docs/core.md, "The klassische RV on the payout of the core"
    """
    if ret_age() <= 0:                                               # noqa: F821
        return -1
    months = 12 * (ret_age() - issue_age())                          # noqa: F821
    return months + deferment_extension_m(months)                    # noqa: F821


def payout_call_mth():
    """The completed policy months at which the annuity is called in the call phase; -1 = none.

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
    call, products/fondsgebundene_rentenversicherung/technical-notes.md, "The call of the annuity
    in the call phase"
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


def payout_t():
    """The first month of the payout on the frame, whose start is *Rentenbeginn*.

    The core's ``ret_start_mth()``, the policy months at *Rentenbeginn* (``12 x (ret_age -
    issue_age)``, lengthened by an agreed extension in :func:`payout_start_mth`, moved by
    ``ret_shift_m`` within ``ret_age_earliest`` and ``ret_age_latest``), on this frame's
    clock, which counts policy months from inception.
    The *Aufschubzeit* is ``t = t_start() ... payout_t() - 1``: the end of its last month is
    *Rentenbeginn*, where the *Fondsguthaben* is converted, and the core's phase
    ``claim_status_mth`` turns ``annuity`` at ``payout_t()``; a point in the call phase
    (``claim_status`` ``call_phase`` or ``call_from_m``) runs up to it, or up to an earlier
    call of :func:`payout_call_mth`, which the core's ``ret_start_mth`` takes.

    A point in payment at the valuation date (the core's ``is_payout_init()``) and a start
    at or before the valuation month raise ``ValueError``: this product opens no Rentner.
    """
    if is_payout_init():                                             # noqa: F821
        raise ValueError("FRV opens no point in payment at the valuation date: claim_status "
                         + claim_status())                           # noqa: F821
    start = ret_start_mth()                                          # noqa: F821
    if start <= t_start():                                           # noqa: F821
        raise ValueError("Rentenbeginn at policy month " + str(start)
                         + " lies at or before the valuation month " + str(t_start()))  # noqa: F821
    return start


def horizon_rest_mth():
    """The months of a policy year begun at which the frame ends: 0.

    Override reason: the horizon is an age, reached on a policy anniversary, not the policy
    term, so no months of a year begun follow it, docs/core.md
    """
    return 0


# ----------------------------------------  the charge scale

def charge_row():
    """The row of ``charge_table.csv`` for this policy's ``cost_group``, a dict by column.

    Read through ``data.charge_table_rows_of(generation)``, built once per model and
    generation, at the generation ``table_generation(data.charge_table_generations())``
    (``data.charge_table_rows()`` where the file has no rows of the point's generation);
    the row is shared, so it is returned read-only, as a ``types.MappingProxyType`` (the
    core's Module reference), and an assignment into it raises ``TypeError``.
    """
    rows = data.charge_table_rows_of(                                # noqa: F821
        table_generation(data.charge_table_generations()))           # noqa: F821
    return types.MappingProxyType(rows[cost_group()])                # noqa: F821


def alpha_rate(purpose):
    """*Abschluss- und Vertriebskosten* rate on the *Beitragssumme*.

    2.50 % on ``std_gross`` — **the *Höchstzillmersatz* itself**, and the only number in
    the whole charge stack with any corroboration.  The composite takes the cap rather
    than a guessed interior point, on the ground that a reference implementation should
    demonstrate the binding constraint.  Zero on the *Nettotarif*.

    On a single-premium contract it is :func:`charge_acq_sp_once`: there is no
    *Beitragssumme* to zillmer against and no five-year spread to obey, so the core's
    ``zillmer_amount("res") = alpha_rate() x beitragssumme()`` is ``charge_acq_sp_once() x
    prem_charged_inst_level_pp()`` there (``beitragssumme()`` is the *Einmalbeitrag* counted
    once), and ``alpha_rate() x beitragssumme()``, 2.50 % of 72 000,00 = **1 800,00 EUR** on
    the anchor cell, on a recurring-premium one.

    The charge is a term of the account, the same for every purpose: ``purpose`` names the
    set the core's :func:`zillmer_amount` reads, and no set of a purpose replaces a charge
    (``docs/core.md``, "The calculation bases per purpose").

    On the *Vertriebsweg* direkt (:func:`is_direkt_channel`) the rate is ``acq_bsum_direkt``,
    0 in every cost group and on a single premium too: no zillmered acquisition charge, so
    the instalments of :func:`charge_acq_pp` are 0 as well. The *Zuzahlungskosten* of
    :func:`charge_acq_sp_once` stay on a *Zuzahlung* (:func:`charge_acq_pp`).

    On a *Nettotarif* (:func:`is_net_tariff`) the rate is 0 whatever the channel and the
    cost group, a single premium included, so the zillmer amount and its instalments are 0
    there too. The *Nettotarif* takes precedence over the channel.
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if is_direkt_channel():                                          # noqa: F821
        return param("acq_bsum_direkt")                              # noqa: F821
    if prem_form() == "single":
        return charge_acq_sp_once()
    return float(charge_row()["charge_acq_bsum_once"])


def acq_spread_years():
    """The tariff's own years over which it collects the acquisition charge, 5.

    The tariff's window, as Index' ``acq_spread_years``, set equal to the § 169 Abs. 3 VVG
    floor ``surr_spread_years`` of five contract years but not that floor itself.  A
    unit-linked tariff collects inside the *Beitragsverrechnung*: one sixtieth a month, so
    units are bought from the start and the surrender value is positive from the first month.
    The same on every cost group, so a row of ``param_tariff_type.csv``.
    """
    return param("acq_spread_years")                                 # noqa: F821


def charge_admin_prem_inst():
    """*Beitragsbezogene Verwaltungskosten*: the rate on each gross *Beitrag*.

    Withheld from the premium before units are bought, for the whole premium-paying term,
    and it stops when premiums stop.  **[std]** at 4.00 % on the composite against an
    argued range of 2 % to 10 %; no carrier level was established.

    On the *Vertriebsweg* direkt (:func:`is_direkt_channel`) the rate of the cost group is
    raised by ``acq_run_prem_direkt``, 2.5 percentage points, while premiums flow, withheld
    in the same way (:func:`charge_admin_prem_pp`).
    """
    rate = float(charge_row()["charge_admin_prem_inst"])
    if is_direkt_channel():                                          # noqa: F821
        rate = rate + param("acq_run_prem_direkt")                   # noqa: F821
    return rate


def charge_admin_av_ann():
    """*Kapitalbezogene Verwaltungskosten* (*Gammakosten*): the annual rate on the fund.

    **[std]** at 0.30 % p.a. against an argued range of 0.10 % to 1.20 %.  This is the
    charge that continues after premiums stop, the one that makes a paid-up unit-linked
    policy decay, and — because it compounds against the whole accumulated fund — the
    dominant component of the reduction in yield on a long contract.
    """
    return float(charge_row()["charge_admin_av_ann"])


def gamma_rate_mth():
    """The monthly *Gammakosten* rate, ``charge_admin_av_ann() / 12``.

    Divided, not compounded, because a German tariff quotes a **nominal** monthly charge
    rate.  The fund *return* on the same contract is compounded geometrically because it
    is an effective annual rate.  That asymmetry is deliberate; collapsing it is a listed
    pitfall.  On the composite, ``0.0030 / 12 = 0.00025``.
    """
    return charge_admin_av_ann() / 12.0


def charge_admin_pp_mth():
    """*Stückkosten*: the fixed euro charge per policy per month.

    **[std]** at 3.00 EUR against an argued range of 0 to 5 EUR.  A euro amount rather
    than a rate, which is why it is the charge that can consume a small paid-up
    *Fondsguthaben* — the reason insurers set a minimum fund below which
    *Beitragsfreistellung* is refused.
    """
    return float(charge_row()["charge_admin_pp_mth"])


def charge_acq_sp_once():
    """*Zuzahlungskosten*: the acquisition charge on a *Zuzahlung* or a *Einmalbeitrag*.

    **[std]** at 2.50 % on the composite.  A *Zuzahlung* pays this and **no**
    *beitragsbezogene* charge — it is not a regular *Beitrag* — and on a single-premium
    contract this rate is the whole of the acquisition charge, levied once on receipt.

    On a *Nettotarif* (:func:`is_net_tariff`) it is 0 in every cost group, so a *Zuzahlung*
    pays no *Zuzahlungskosten* there. The other charges of the cost group stay.
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    return float(charge_row()["charge_acq_sp_once"])


def stornoabzug_rate():
    """*Stornoabzug*: the deduction from the *Rückkaufswert* on surrender.

    Permissible only if *vereinbart*, *beziffert* and *angemessen*, and **never for
    unamortised acquisition costs** — a deduction of that kind is ineffective under
    § 169 VVG, which is why :func:`stornoabzug_pp` is a flat rate on the *Fondsguthaben*
    and deliberately not a function of the unrecovered acquisition charge.  **[std]** at
    zero on the composite, because many unit-linked tariffs have none at all and a
    non-zero one would be an unsourced number attached to a contested clause; 2.00 % on
    ``std_high``, the only shipped tariff that carries one.
    """
    return float(charge_row()["stornoabzug_rate"])


# ----------------------------------------  premium and the Beitragsverrechnung

def dyn_steps(y):
    """The number of *Beitragsdynamik* increases taken up to the policy year with the counter
    ``y``, 0 in the first year: ``y`` where :func:`dyn_end_m` is 0, never ending, otherwise
    ``min(y, (dyn_end_m() - 1) // 12)``.

    The increase at the start of policy year ``j``, from 1 on, falls in the policy month
    ``12 j + 1``, and it is taken where that month does not lie after the agreed end
    :func:`dyn_end_m`; the last increase is therefore the year ``(dyn_end_m() - 1) // 12``.
    The premium then stays at the level of the last increase.  :func:`dyn_end_m` is an end
    and not an event month: this cell reads neither ``event_acts`` nor the valuation date,
    so an end before the valuation date gives the same count.  Off, ``y`` itself, on every
    model point whose ``dyn_end_m`` is 0.  The columns ``dyn_step_form`` and ``dyn_form``
    are not read: the product steps once a year.

    Override reason: the agreed end of the indexation stops the increases after the month
    ``dyn_end_m``, products/fondsgebundene_rentenversicherung/technical-notes.md, "The
    Beitragsverrechnung"
    """
    end = dyn_end_m()                                                # noqa: F821
    if end == 0:
        return y
    return min(y, (end - 1) // 12)


def dynamik_factor(t):
    """The *Beitragsdynamik* multiplier in month t, ``(1 + dyn_rate())^dyn_steps(y(t) - 1)``.

    Steps at each policy anniversary, so it is 1.0 for the whole of policy year 1,
    ``t = 0 ... 11``, and it stops stepping after the agreed end :func:`dyn_end_m`, see
    :func:`dyn_steps`.  Off
    (identically 1.0) on twelve of the thirteen model points.

    The core's :func:`dyn_rate` is the contractual annual premium increase, 0 when off:
    **[std]** at 3 % on the one model point that carries it — no carrier's dynamic step
    was established.  It raises the premium and therefore the *Anlagebeitrag*, but it does
    **not** raise :func:`beitragssumme`, because a real tariff re-zillmers each accepted
    increment over its own sixty months and an increment cannot be assumed at inception.
    """
    return (1.0 + dyn_rate()) ** dyn_steps(policy_year(t) - 1)


def prem_due(t):
    """Whether a premium instalment falls due in month t.

    On a recurring-premium contract ``duration_mth(t) % prem_cycle() == 0``, in the rhythm
    of the policy months from issue, inside the premium term, the core's
    ``in_prem_term(t)``; on a single-premium contract the frame's first month ``t_start()``
    of new business alone, the core's ``is_new_business()``, where the whole *Einmalbeitrag*
    falls: an in-force point paid it at conclusion, before the frame.  This cell is the
    only source of a zero for the end of the premium term: :func:`prem_charged_inst_pp`
    reads it and tests neither the term nor the single payment itself.  A
    *Beitragsfreistellung* is no end of the term and stays there.
    """
    if prem_form() == "single":
        return t == t_start() and is_new_business()                  # noqa: F821
    if not in_prem_term(t):                                          # noqa: F821
        return False
    return duration_mth(t) % prem_cycle() == 0                       # noqa: F821


def prem_flows(t):
    """Whether the premium that falls due in month t flows: in the state ``paying``, for a
    single premium, and in the state ``waiver``, where the disability rider pays it.

    The core's question, ``prem_form() == "single" or is_prem_paying(t)``, and beside it the
    *Beitragsbefreiung*: in a month the core's ``is_prem_waived(t)`` names, the premium keeps
    falling into the fund, bought into units and charged as a premium the policyholder pays,
    and the insurer pays it as the benefit of the rider ``di``, :func:`rider_benefit_pp`.  A
    waiver without that rider has nobody to pay the premium: ``ValueError``.  The rider's
    columns are read only in a waived month.

    Override reason: the waiver of premium is a benefit of the disability rider, which pays
    the premium into the fund while the waiver holds, docs/core.md ("The riders")
    """
    if prem_form() == "single" or is_prem_paying(t):                 # noqa: F821
        return True
    if not is_prem_waived(t):                                        # noqa: F821
        return False
    if not rider_agreed("di"):                                       # noqa: F821
        raise ValueError("prem_status waiver needs the disability rider di "
                         "(di_waiver 1 or di_rider_annuity above 0)")
    return True


def rider_prem_states(rider):
    """The premium states in which a rider stands: ``paying`` and, for the disability rider
    ``di``, ``waiver``, the state in which it pays the premium.

    Override reason: the disability rider stands in the waiver it pays, docs/core.md
    ("The riders")
    """
    if rider == "di":
        return ("paying", "waiver")
    return ("paying",)


def rider_benefit_pp(rider, t):
    """The expected benefit of a rider in month t per policy in force: for the disability
    rider ``di`` the premium it pays in a waived month, :func:`waiver_prem_pp`; 0 for every
    other rider and month.

    Override reason: the waiver of premium is a benefit of the disability rider, the premium
    it pays into the fund, docs/core.md ("The riders")
    """
    if rider != "di":
        return 0.0
    return waiver_prem_pp(t)


def waiver_prem_pp(t):
    """The premium the disability rider pays per policy in month t: the instalment of the
    month, :func:`prem_charged_inst_pp`, where the core's ``is_prem_waived(t)`` holds; 0 in
    every other month.

    The premium is read only in a waived month, so on a contract that pays its premium this
    cell reads the state of the month and nothing else.
    """
    if not is_prem_waived(t):                                        # noqa: F821
        return 0.0
    return prem_charged_inst_pp(t)


def prem_charged_inst_pp(t):
    """The gross *Beitrag* per policy due in month t; zero in a month with no instalment.

    A premium falls where :func:`prem_due` makes one payable — the frequency says so and
    the premium term has not expired — and where it flows, :func:`prem_flows`: the contract
    is not yet *beitragsfrei* nor in another state that stops the premium, and in a waiver the
    disability rider pays it.  On a
    single-premium contract the whole *Einmalbeitrag* falls at ``t_start()`` of new
    business and nothing after it.

    The amount is the instalment of the month, :func:`prem_charged_inst_level_pp_mth`, times
    the *Beitragsdynamik* factor and nothing else: the stated instalment already contains any *Ratenzahlungszuschlag*, so
    loading it again would charge the fractionation twice.
    """
    if not prem_due(t):
        return 0.0
    if prem_form() == "single":
        return prem_charged_inst_level_pp()
    if not prem_flows(t):                                            # noqa: F821
        return 0.0
    return prem_charged_inst_level_pp_mth(t) * dynamik_factor(t)


def topup_pp(t):
    """The *Zuzahlung* per policy in month t; zero in every other month.

    In the month the core's ``event_falls(topup_m(), t)`` names, ``event_t(topup_m())``:
    model point 9, with policy month 121, tops up at ``t = 120``; policy month 1 is the first
    month of new business, and a *Zuzahlung* of a month before the valuation date, paid
    before the frame, falls in none.
    """
    if event_falls(topup_m(), t):                                    # noqa: F821
        return topup_amount()
    return 0.0


def beitragssumme_prem():
    """The annual premium of the *Beitragssumme*, at the **initial** level.

    ``prem_charged_inst_level_pp() x instalments()`` on a recurring-premium contract, and
    the *Einmalbeitrag* itself on a single-premium one, counted once by
    :func:`beitragssumme_years`; so ``beitragssumme()`` is 200.00 x 12 x 30 = 72 000,00 EUR
    on the anchor cell.  It is the base of the acquisition charge and it is **invariant**:
    it does not shrink when the contract lapses or goes *beitragsfrei*, and it does not
    grow with a *Beitragsdynamik* increment or a *Zuzahlung*.  Letting it follow the
    premiums actually paid is a listed pitfall — it would make the acquisition charge a
    function of the lapse assumption, which is both wrong and circular.

    Override reason: the premium is paid in instalments of ``prem_charged_inst_level_pp()``
    every ``prem_cycle()`` months, or once as an *Einmalbeitrag*,
    products/fondsgebundene_rentenversicherung/technical-notes.md:655
    """
    if prem_form() == "single":
        return prem_charged_inst_level_pp()
    return prem_charged_inst_level_pp() * instalments()


def beitragssumme_years():
    """The premium years of the *Beitragssumme*: ``prem_term_y()``, 1 for an *Einmalbeitrag*.

    Override reason: the premium term is ``prem_term_y()`` years, and an *Einmalbeitrag* is
    counted once, products/fondsgebundene_rentenversicherung/technical-notes.md:655
    """
    if prem_form() == "single":
        return 1
    return prem_term_y()


def acq_window_months():
    """The months over which the acquisition charge is spread, ``12 x min(5, term)``.

    The tariff's five-year spread, equal to the § 169 floor, cut short where the term is
    shorter: model point 12 pays for two years, so its window is 24 months and not 60.  Zero
    on a single-premium contract, whose acquisition charge is a one-off.
    """
    if prem_form() == "single":
        return 0
    return 12 * min(acq_spread_years(), prem_term_y())


def acq_instalments():
    """The number of acquisition instalments: the window over the months between premiums.

    60 on the anchor cell, 20 quarterly, 10 half-yearly, 5 annual, 24 on the two-year
    premium term, and 1 on a single premium.  The count matters because the instalment is
    ``zillmer_amount("res") / acq_instalments()``, so spreading a shortened window over sixty
    months would understate every instalment and leave the ledger short at the end.
    """
    if prem_form() == "single":
        return 1
    return acq_window_months() // prem_cycle()


def charge_acq_pp(t):
    """The acquisition charge withheld from month t's premium, per policy.

    One instalment of ``zillmer_amount("res") / acq_instalments()`` on each premium date
    inside the window, nothing after it, plus the *Zuzahlungskosten* on any *Zuzahlung*
    falling in the month.  On the anchor cell that is **30,00 EUR for t = 0 ... 59 and
    0,00 from t = 60** — 15 % of each of the first sixty premiums, then a cliff.  That
    cliff is the characteristic shape of a German unit-linked contract's early values and
    it is the reason this model runs monthly.

    An in-force model point opening after the window sees zero at every projected month,
    which is correct: the charge and the commission it funded are both behind it.  On a
    single-premium contract the whole charge is withheld from the *Einmalbeitrag*, where it
    falls, in the first projected month of new business, the core's ``is_new_business()``.
    """
    reg = 0.0
    if prem_form() == "single":
        if t == t_start() and is_new_business():                     # noqa: F821
            reg = zillmer_amount("res")
    elif t < acq_window_months() and prem_charged_inst_pp(t) > 0.0:
        reg = zillmer_amount("res") / acq_instalments()
    return reg + charge_acq_sp_once() * topup_pp(t)


def cum_charge_acq_pp(t):
    """Cumulative acquisition charge withheld to and including month t, per policy.

    The ledger :func:`check_acq_charge` closes against an independently counted
    expectation.  It opens at ``charge_acq_pp(t_start())`` in the frame's first month,
    so on an in-force model point it measures the charge taken **inside the projection**
    and not the charge the contract has already paid.  The seed sits in the first month
    itself rather than at ``t_start() - 1``, which on a new-business cell would be
    ``t = -1``.
    """
    if t < t_start():
        return 0.0
    if t == t_start():
        return charge_acq_pp(t)
    return cum_charge_acq_pp(t - 1) + charge_acq_pp(t)


def charge_admin_prem_pp(t):
    """*Beitragsbezogene Verwaltungskosten* withheld from month t's premium, per policy.

    ``charge_admin_prem_inst() x prem_charged_inst_pp(t)`` — 4.00 % of 200.00 = **8,00 EUR**
    on the anchor cell, every month a premium falls and none in between.  Charged on the
    regular *Beitrag* only: a *Zuzahlung* pays its own charge and no second one.
    """
    return charge_admin_prem_inst() * prem_charged_inst_pp(t)


def prem_to_av_pp(t):
    """The *Anlagebeitrag*: what is left of the month's money to buy units, per policy.

    ``B(t) + Z(t) - alpha(t) - beta B(t)``.  On the anchor cell **162,00 EUR while the
    acquisition instalment runs (t < 60) and 192,00 EUR after it** — the step at ``t = 60``
    is the whole point of the sixty-month window.
    """
    return (prem_charged_inst_pp(t) + topup_pp(t)
            - charge_acq_pp(t) - charge_admin_prem_pp(t))


def prem_cum_end_pp(t):
    """Cumulative **gross** premiums paid to and including month t, per policy.

    The *Beitragsrückgewähr* base, seeded at the core's :func:`prem_cum_pp_init`, the gross
    premiums paid before the valuation date: nonzero only on the in-force cell, where
    getting it wrong would silently mis-state the death benefit for the whole remaining
    term.  It is the premiums
    **paid**, not the premiums invested: on the anchor cell ``prem_cum_end_pp(59) =
    12 000,00 EUR`` against 9 720,00 EUR actually put into units, so reading the death
    benefit off the invested amount would understate it by 19 %.  A *Zuzahlung* counts.

    The seed is added **inside** the frame's first month rather than read from
    ``prem_cum_end_pp(t_start() - 1)``, which on a new-business cell would be ``t = -1``.

    The *Garantiestand* of the product: where the core's ``account_move_columns()`` names an
    entry, the movements of month t that move the guarantee, ``account_move_guar_pp(t)``,
    are added in their month, as a *Zuzahlung* is.
    """
    if t < t_start():
        return prem_cum_pp_init()
    if account_move_columns():                                       # noqa: F821
        if t == t_start():
            return (prem_cum_pp_init() + prem_charged_inst_pp(t) + topup_pp(t)
                    + account_move_guar_pp(t))                       # noqa: F821
        return (prem_cum_end_pp(t - 1) + prem_charged_inst_pp(t) + topup_pp(t)
                + account_move_guar_pp(t))                           # noqa: F821
    if t == t_start():
        return prem_cum_pp_init() + prem_charged_inst_pp(t) + topup_pp(t)
    return prem_cum_end_pp(t - 1) + prem_charged_inst_pp(t) + topup_pp(t)


# ----------------------------------------  the fund

def fund_return_gross_ann(t):
    """The assumed **gross** annual fund return in month t, before the TER.

    Read from ``fund_scenario_table.csv`` by ``(scenario_id, policy_year)``.  **[std]**
    and a scenario rather than a forecast: nothing in this product's corpus supplies a
    return, and PRIIPs deliberately does not — its scenarios are derived from an
    underlying's own return history, so nothing here may be compared with one.

    In the phase ``glide`` of the month, the core's ``is_glide_mth(t)``, which
    :func:`glide_start_mth` opens where ``ablauf_flag()`` is set, the *Ablaufmanagement*
    glide overrides it in the last ``glide_months`` months with a linear ramp down to
    ``mmkt_return_ann``, reaching the money-market rate exactly in the final month.  The
    ramp is the neutral way of the phase; a movement into a target fund is a rule's.

    The return of the point's fund, the core's ``fund_id()``:
    :func:`fund_return_gross_ann_of`.
    """
    return fund_return_gross_ann_of(t, fund_id())                    # noqa: F821


def fund_has_table(fund):
    """Whether *fund_table.csv* has rows for ``fund``: then its return and its TER are read
    there, else from the scenario, the values of today (the neutral ``composite``)."""
    table = data.fund_table_dict_of(                                 # noqa: F821
        table_generation(data.fund_table_generations()))             # noqa: F821
    return any(key[0] == fund for key in table["ter_ann"])


def fund_table_value(t, fund, column):
    """The value of ``column``, ``gross_return_ann`` or ``ter_ann``, of ``fund`` in month t:
    row ``(fund, policy_year(t))`` of *fund_table.csv* where :func:`fund_has_table`, else
    row ``(scenario_id, policy_year(t))`` of *fund_scenario_table.csv*."""
    if fund_has_table(fund):
        table = data.fund_table_dict_of(                             # noqa: F821
            table_generation(data.fund_table_generations()))         # noqa: F821
        return float(table[column][(fund, policy_year(t))])
    table = data.fund_scenario_table_dict_of(                        # noqa: F821
        table_generation(data.fund_scenario_table_generations()))    # noqa: F821
    return float(table[column][(scenario_id(), policy_year(t))])


def fund_return_gross_ann_of(t, fund):
    """The gross annual return of ``fund`` in month t, :func:`fund_table_value`, ramped in
    the phase ``glide`` as :func:`fund_return_gross_ann` describes."""
    base = fund_table_value(t, fund, "gross_return_ann")
    if not is_glide_mth(t):                                          # noqa: F821
        return base
    remaining = (payout_t() - 1) - t
    if remaining >= param("glide_months"):                           # noqa: F821
        return base
    step = ((param("glide_months") - remaining)                      # noqa: F821
            / float(param("glide_months")))                          # noqa: F821
    return base + (param("mmkt_return_ann") - base) * step           # noqa: F821


def fund_ter_ann(t):
    """The fund's *TER* (*Gesamtkostenquote*) in month t, as an annual rate.

    **A return item, never a policy charge.**  It is borne inside the *Anteilspreis* and
    accrues to the fund manager, so it appears in no ``charge_*`` cells and in no
    :func:`result_cf` column: the model nets it off the gross return instead.  Charging it
    explicitly double-counts the fund's costs; ignoring it overstates the policyholder's
    return.  0.45 % p.a. on the active composite fund, 0.15 % on the ETF.  The TER of the
    point's fund, :func:`fund_ter_ann_of`.
    """
    return fund_ter_ann_of(t, fund_id())                             # noqa: F821


def fund_ter_ann_of(t, fund):
    """The TER of ``fund`` in month t, :func:`fund_table_value` of ``ter_ann``."""
    return fund_table_value(t, fund, "ter_ann")


def fund_return_net_ann(t):
    """The annual fund return net of the TER, ``gross - ter``.

    4.55 % p.a. on the base path — 5.00 % gross less a 0.45 % TER.  Netting rather than
    compounding the two is the [std] convention and is immaterial at these levels.
    """
    return fund_return_net_ann_of(t, fund_id())                      # noqa: F821


def fund_return_net_ann_of(t, fund):
    """The annual return of ``fund`` net of its TER in month t."""
    return fund_return_gross_ann_of(t, fund) - fund_ter_ann_of(t, fund)


def fund_return_net_mth(t):
    """The monthly fund return, ``(1 + fund_return_net_ann(t))^(1/12) - 1``.

    Compounded **geometrically**, because the annual rate is an effective rate and twelve
    monthly steps must reproduce it.  The charge rates on the same contract are divided by
    twelve instead, because a German tariff quotes them nominally.  On the base path
    ``(1.0455)^(1/12) - 1 = 0.00371482 per month``.
    """
    return fund_return_net_mth_of(t, fund_id())                      # noqa: F821


def fund_return_net_mth_of(t, fund):
    """The monthly return of ``fund`` net of its TER in month t."""
    return (1.0 + fund_return_net_ann_of(t, fund)) ** (1.0 / 12.0) - 1.0


def unit_price_open(t):
    """The *Anteilspreis* at the **start** of policy month t.

    ``unit_price_init()`` in the frame's first month and ``unit_price(t - 1)`` in every
    month after it.  It is a cells of its own rather than a ``unit_price(t - 1)`` written
    at every call site because on a new-business cell ``t_start()`` is 0, and nothing in
    a 0-based frame may be indexed at ``t = -1``.  Units bought out of month t's premium
    are bought at this price; everything cancelled during the month is cancelled at
    :func:`unit_price`.
    """
    if t <= t_start():
        return unit_price_init()
    return unit_price(t - 1)


def unit_price(t):
    """The *Anteilspreis* at the **end** of policy month t.

    ``unit_price_open(t) x (1 + fund_return_net_mth(t))``, seeded by
    ``unit_price_open(t_start()) = unit_price_init()``.  The whole of the fund's own
    cost lives in this recursion and nowhere else.
    """
    return unit_price_open(t) * (1.0 + fund_return_net_mth(t))


def units_pp(t):
    """*Anteileinheiten* held per policy at the **start** of month t.

    **The state variable of the product**: what the insurer guarantees is the number of
    units, not their value, so the recursion is carried in units and euro are derived.
    ``units_pp(t_start()) = fund_units_init()``, the core's read of the units held at the
    projection's opening; thereafter the closing fund of month ``t - 1`` divided by that
    month's closing price.  The opening units are zero on new business; on the in-force
    cell, 190.0 units at 118.40 EUR — a *Fondsguthaben* of 22 496,00 EUR against
    24 000,00 EUR of premiums paid, so the cell opens with a positive net amount at risk
    and a live *Risikobeitrag*.
    """
    if t <= t_start():
        return fund_units_init()
    if t > payout_t():
        return 0.0
    return av_pp_at(t - 1, "BEF_DECR") / unit_price(t - 1)


def units_bought_pp(t):
    """Units bought in month t with the *Anlagebeitrag*, at the **opening** price.

    ``prem_to_av_pp(t) / unit_price_open(t)``.  Premium is in advance, so the month's
    investment return accrues on the units it buys.
    """
    return prem_to_av_pp(t) / unit_price_open(t)


def units_moved_pp(t, timing):
    """The units the movements of the account ``av`` in month t buy, negative where they
    cancel: the core's ``account_move_pp(t, "av", timing)`` at the opening price
    :func:`unit_price_open` for ``start``, at the closing price :func:`unit_price` for
    ``end``.

    Read only where the core's ``account_move_columns()`` names an entry, by
    :func:`av_pp_at` and :func:`check_units_roll_fwd_resid`.
    """
    if timing == "start":
        return account_move_pp(t, "av", "start") / unit_price_open(t)  # noqa: F821
    return account_move_pp(t, "av", "end") / unit_price(t)            # noqa: F821


def units_cancelled_pp(t):
    """Units cancelled in month t for charges and any *Teilentnahme*, at the closing price.

    The fund-based administration charge, with the *Garantiegebühr* where one is charged, the
    *Stückkosten*, the *Teilentnahme* and the *Risikobeitrag*, all divided by ``unit_price(t)``.  Together with
    :func:`units_bought_pp` this closes :func:`check_units_roll_fwd`, an identity with
    **no price term in it at all** — which is exactly why it catches a charge taken in
    euro without the matching units being cancelled.
    """
    return (charge_admin_fund_pp(t) + charge_policy_fee_pp(t)
            + withdrawals_pp(t) + charge_risk_pp(t)) / unit_price(t)


# ----------------------------------------  the funds of the account

def fund_alloc_pairs(alloc):
    """The funds and their shares of the allocation ``alloc``: for ``"single"`` the point's
    one fund, :func:`fund_id`, with 1.0; for ``"mix_a"`` and ``"mix_b"`` the fund
    ``fonds_a`` with the share ``a`` of the tariff item ``fund_alloc_mix_a_share_a`` or
    ``fund_alloc_mix_b_share_a`` and ``fonds_b`` with ``1.0 - a``.  Another value raises
    ``ValueError`` with the text of the core's hook."""
    if alloc == "single":
        return ((fund_id(), 1.0),)                                   # noqa: F821
    if alloc == "mix_a":
        a = float(param("fund_alloc_mix_a_share_a"))                 # noqa: F821
        return (("fonds_a", a), ("fonds_b", 1.0 - a))
    if alloc == "mix_b":
        a = float(param("fund_alloc_mix_b_share_a"))                 # noqa: F821
        return (("fonds_a", a), ("fonds_b", 1.0 - a))
    raise ValueError("fund_alloc_id " + repr(alloc) + " names no funds")


def fund_alloc_next_id():
    """The allocation the agreed fund switch changes to, the model point's
    ``fund_alloc_next_id`` as text; ``"-"``, the neutral value, for none."""
    return str(model_point()["fund_alloc_next_id"])                  # noqa: F821


def fund_switch_m():
    """The policy month of the agreed fund switch, the model point's ``fund_switch_m``; 0,
    the neutral value, for never."""
    return int(model_point()["fund_switch_m"])                       # noqa: F821


def fund_switch_acts():
    """Whether a fund switch acts in the projection: ``fund_alloc_next_id()`` is not ``"-"``
    and the core's ``event_acts(fund_switch_m())`` holds, the month set and not past."""
    return fund_alloc_next_id() != "-" and event_acts(fund_switch_m())  # noqa: F821


def fund_alloc_shares():
    """The funds of the account with their shares of the new money, ``fund_alloc_pairs`` of
    the point's ``fund_alloc_id``; where :func:`fund_switch_acts`, whatever
    :func:`fund_switch_scope` says, those pairs in their order and behind them, for each
    fund of ``fund_alloc_pairs(fund_alloc_next_id())`` not yet among them, the pair
    ``(fund, 0.0)``: every fund the contract ever holds, with its share of the first
    allocation.

    Override reason: the core's hook names no funds for any allocation but ``single``; this
    product gives the two allocations ``mix_a`` and ``mix_b`` over ``fonds_a`` and
    ``fonds_b``, and the funds of an agreed switch, products/fondsgebundene_rentenversicherung/technical-notes.md
    """
    pairs = fund_alloc_pairs(fund_alloc_id())                        # noqa: F821
    if not fund_switch_acts():
        return pairs
    held = {name for name, _share in pairs}
    return pairs + tuple((name, 0.0) for name, _share in fund_alloc_pairs(fund_alloc_next_id())
                         if name not in held)


def fund_multi():
    """Whether the *Fondsguthaben* is held in more than one fund: more than one pair in the
    core's ``fund_alloc_shares()``.  False on the neutral values, where the account is the
    units of the one fund :func:`units_pp` at its price :func:`unit_price`."""
    return len(fund_alloc_shares()) > 1                               # noqa: F821


def fund_share(fund):
    """The share of ``fund`` in the new money, its pair in the core's
    ``fund_alloc_shares()``; a fund outside the allocation raises ``ValueError``."""
    for name, share in fund_alloc_shares():                          # noqa: F821
        if name == fund:
            return share
    raise ValueError("fund " + repr(fund) + " is not in fund_alloc_shares()")


def fund_next_share(fund):
    """The share of ``fund`` in ``fund_alloc_pairs(fund_alloc_next_id())``, 0.0 where the
    fund is not in it."""
    for name, share in fund_alloc_pairs(fund_alloc_next_id()):
        if name == fund:
            return share
    return 0.0


def fund_share_mth(t, fund):
    """The share of ``fund`` in the new money of month t: :func:`fund_next_share` where
    :func:`fund_switch_acts`, :func:`fund_switch_scope` is ``"premium"`` or ``"both"`` and
    the switch is in effect (the core's ``event_in_effect(fund_switch_m(), t)``), else
    :func:`fund_share`.  The units held stay in their funds: the reallocation of the
    existing *Fondsguthaben* (``"capital"``) is no part of it."""
    if (fund_switch_acts() and fund_switch_scope() in ("premium", "both")
            and event_in_effect(fund_switch_m(), t)):                # noqa: F821
        return fund_next_share(fund)
    return fund_share(fund)


def fund_switch_scope():
    """What the agreed fund switch at ``fund_switch_m`` acts on, from the model point's
    ``fund_switch_scope`` column, as text: ``"premium"``, the neutral value, the allocation
    of the future premiums changes to ``fund_alloc_next_id``; ``"capital"``, the existing
    *Fondsguthaben* is reallocated to it; ``"both"``, the two at the same date.  Of meaning
    only with ``fund_switch_m`` above 0 and ``fund_alloc_next_id`` not empty.  Another value
    raises ``ValueError`` naming the column.  :func:`fund_share_mth` reads it: ``"premium"`` and
    ``"both"`` change the allocation of the new money from the switch month on.
    """
    v = str(model_point()["fund_switch_scope"])                       # noqa: F821
    if v not in ("premium", "capital", "both"):
        raise ValueError("fund_switch_scope " + repr(v) + " is none of premium, capital, both")
    return v


def fund_shift_acts():
    """Whether the existing *Fondsguthaben* is reallocated at the agreed fund switch:
    :func:`fund_switch_acts` holds and :func:`fund_switch_scope` is ``"capital"`` or
    ``"both"``.  False on the neutral values, ``"premium"``, month 0 and ``"-"``."""
    return fund_switch_acts() and fund_switch_scope() in ("capital", "both")  # noqa: F821


def is_shift_mth(t):
    """Whether the whole *Fondsguthaben* is reallocated to the target allocation at the
    start of month t.

    True where :func:`fund_shift_acts` and :func:`fund_multi` hold, t is the month of the
    frame in which the switch takes effect, the core's ``event_t(fund_switch_m())``, and t
    lies before :func:`payout_t`.  False in every month otherwise, and nothing changes.  The
    shift moves no euro: it happens at the start of the month at the closing prices of the
    month before, before the month's premium and without a fee.
    """
    if not fund_shift_acts():                                        # noqa: F821
        return False
    if not fund_multi():                                             # noqa: F821
        return False
    return t == event_t(fund_switch_m()) and t < payout_t()          # noqa: F821


def fund_target_share_mth(t, fund):
    """The share of ``fund`` the *Fondsguthaben* of month t is held to: :func:`fund_next_share`
    where :func:`fund_shift_acts` and the switch is in effect (the core's
    ``event_in_effect(fund_switch_m(), t)``), else :func:`fund_share_mth`.  The annual
    rebalancing, :func:`is_rebalance_mth`, divides the account by it."""
    if fund_shift_acts() and event_in_effect(fund_switch_m(), t):    # noqa: F821
        return fund_next_share(fund)                                 # noqa: F821
    return fund_share_mth(t, fund)                                   # noqa: F821


def rebalancing():
    """The switch of the annual rebalancing: 1 where the funds are brought back to the
    allocation on every policy anniversary, 0 otherwise, from the model point's
    ``rebalancing`` column; 0, the neutral value, on every point.  Read only by
    :func:`is_rebalance_mth`, and there only with more than one fund."""
    return int(model_point()["rebalancing"])                         # noqa: F821


def is_rebalance_mth(t):
    """Whether the funds of the account are rebalanced to the allocation at the start of
    month t.

    True where :func:`rebalancing` is 1, the account is held in more than one fund
    (:func:`fund_multi`), t lies after the first projected month and before
    :func:`payout_t`, and t is the first month of a *Versicherungsjahr*:
    ``duration_mth(t) % 12 == 0``.  On a single fund, or with the switch at 0, it is False in
    every month and nothing changes.  The rebalancing moves no euro: the *Fondsguthaben* of
    the month before is divided again over the funds by :func:`fund_share_mth`, the total
    stays as it is and no charge is taken.
    """
    if rebalancing() != 1:                                           # noqa: F821
        return False
    if not fund_multi():                                             # noqa: F821
        return False
    return t_start() < t < payout_t() and duration_mth(t) % 12 == 0  # noqa: F821


def unit_price_open_of(t, fund):
    """The *Anteilspreis* of ``fund`` at the start of month t: ``unit_price_init()`` in the
    frame's first month, every fund opening at the price the point states, else
    :func:`unit_price_of` of the month before."""
    if t <= t_start():                                               # noqa: F821
        return unit_price_init()
    return unit_price_of(t - 1, fund)


def unit_price_of(t, fund):
    """The *Anteilspreis* of ``fund`` at the end of month t, grown by its own net return,
    :func:`fund_return_net_mth_of`."""
    return unit_price_open_of(t, fund) * (1.0 + fund_return_net_mth_of(t, fund))


def units_of_pp(t, fund):
    """The units of ``fund`` per policy at the start of month t, where :func:`fund_multi`.

    In the frame's first month the core's ``fund_units_init()`` times :func:`fund_share`,
    the units the point states split by the allocation; then the closing value of the fund
    in the month before over its closing price, 0.0 after :func:`payout_t`.

    In a rebalancing month, :func:`is_rebalance_mth`, the whole closing *Fondsguthaben* of the
    month before is divided over the funds by the share :func:`fund_share_mth` of the month,
    the allocation of the new money in force, and over the closing price of the fund.
    """
    if is_shift_mth(t):                                              # noqa: F821
        if t <= t_start():                                           # noqa: F821
            return fund_units_init() * fund_next_share(fund)         # noqa: F821
        return (av_pp_at(t - 1, "BEF_DECR") * fund_next_share(fund)  # noqa: F821
                / unit_price_of(t - 1, fund))                        # noqa: F821
    if t <= t_start():                                               # noqa: F821
        return fund_units_init() * fund_share(fund)                  # noqa: F821
    if t > payout_t():
        return 0.0
    if is_rebalance_mth(t):                                          # noqa: F821
        return (av_pp_at(t - 1, "BEF_DECR") * fund_target_share_mth(t, fund)  # noqa: F821
                / unit_price_of(t - 1, fund))                        # noqa: F821
    return fund_value_pp_at(t - 1, fund, "BEF_DECR") / unit_price_of(t - 1, fund)


def fund_value_pp(t, fund):
    """The value of ``fund`` per policy at the start of month t, its units at its opening
    price; 0.0 from :func:`payout_t` on."""
    if t >= payout_t():
        return 0.0
    return units_of_pp(t, fund) * unit_price_open_of(t, fund)


def fund_new_money_pp(t, fund):
    """The money of month t that buys units of ``fund`` at the opening price: its
    :func:`fund_share_mth` of the *Anlagebeitrag* and of the movements of ``av`` at
    ``start``."""
    money = prem_to_av_pp(t)
    if account_move_columns():                                       # noqa: F821
        money = money + account_move_pp(t, "av", "start")            # noqa: F821
    return fund_share_mth(t, fund) * money


def fund_weight(t, fund):
    """The share of ``fund`` in the *Fondsguthaben* of month t after the premium and the
    month's return, ``fund_value_pp_at(t, fund, "BEF_CHARGE") / av_pp_at(t, "BEF_CHARGE")``;
    :func:`fund_share_mth` where the account holds nothing.  The charges, the *Teilentnahme*,
    the movements at ``end``, the *Risikobeitrag* and the surplus credit fall on the funds
    by it."""
    total = av_pp_at(t, "BEF_CHARGE")
    if total == 0.0:
        return fund_share_mth(t, fund)
    return fund_value_pp_at(t, fund, "BEF_CHARGE") / total


def fund_value_pp_at(t, fund, timing):
    """The value of ``fund`` per policy at a named point inside month t, where
    :func:`fund_multi`.

    ``"BEF_CHARGE"``: its units and those its new money buys (:func:`fund_new_money_pp` at
    :func:`unit_price_open_of`), at its closing price :func:`unit_price_of`.  At every later
    point the *Fondsguthaben* ``av_pp_at(t, timing)`` times :func:`fund_weight`: what the
    month takes out after the return falls on the funds pro rata.  0.0 from
    :func:`payout_t` on.
    """
    if t >= payout_t():
        return 0.0
    if timing == "BEF_CHARGE":
        return ((units_of_pp(t, fund)
                 + fund_new_money_pp(t, fund) / unit_price_open_of(t, fund))
                * unit_price_of(t, fund))
    return av_pp_at(t, timing) * fund_weight(t, fund)


def fund_return_pp(t, fund):
    """The return credited to ``fund`` in month t per policy: its value at the start of the
    month and its new money, times its net return of the month."""
    return ((fund_value_pp(t, fund) + fund_new_money_pp(t, fund))
            * fund_return_net_mth_of(t, fund))


def accounts():
    """The accounts the movements of the core's ``account_move_columns()`` may move: ``av``,
    the *Fondsguthaben* :func:`av_pp`, held in units, and the two pots beside it,
    ``av_conv``, the conventional pot, and ``av_guard``, the pot in the
    *Wertsicherungsfonds* (:func:`pot_pp`).

    Override reason: the movements of a rule move the Fondsguthaben and the pots beside it,
    docs/core.md ("The account movements and the further exits", "Who books the movements";
    "The pots of an account, the Garantiestand and the Ablaufmanagement")
    """
    return ("av", "av_conv", "av_guard")


def conv_alloc_accounts():
    """The accounts of the core's static allocation: the new *Anlagebeitrag* buys into
    ``av``, the *Fondsguthaben*, and the core's ``conv_alloc_share()`` of it goes on into
    ``av_conv``, the conventional pot.

    Override reason: FRV's conventional pot stands beside its Fondsguthaben, docs/core.md
    ("The pots of an account, the Garantiestand and the Ablaufmanagement")
    """
    return ("av", "av_conv")


def pot_alloc_base_pp(t):
    """The new savings premium of month t the core's static allocation splits: the
    *Anlagebeitrag* :func:`prem_to_av_pp`.

    Override reason: the savings premium of a unit-linked contract is its Anlagebeitrag,
    docs/core.md ("The pots of an account, the Garantiestand and the Ablaufmanagement")
    """
    return prem_to_av_pp(t)


def pot_accounts_used():
    """Whether an entry of the core's ``account_move_columns()`` moves a pot, ``av_conv`` or
    ``av_guard``; only then do the pots enter what a death, a surrender and *Rentenbeginn*
    release (:func:`av_release_pp`) and the fund the net amount at risk is measured against
    (:func:`av_risk_pp`), or where the contract opens with a holding in the
    *Wertsicherungsfonds* (:func:`pot_open_pp`).  False on the neutral values, where no term
    is added."""
    if pot_open_pp("av_guard") > 0.0:
        return True
    for _name, _amount, account, _when, _column, _guar in account_move_columns():  # noqa: F821
        if account == "av_conv" or account == "av_guard":
            return True
    return False


def conv_growth_mth():
    """The monthly factor of the conventional pot, ``(1 + int_rate("res"))^(1/12)``: the
    pot is credited the interest of the reserve's bases, the contract's *Rechnungszins*
    where ``param_basis.csv`` gives the purpose ``res`` none."""
    return (1.0 + int_rate("res")) ** (1.0 / 12.0)                   # noqa: F821


def guard_return_mth(t):
    """The monthly return of the *Wertsicherungsfonds*, the fund of the pot ``av_guard``:
    the month's net return of the scenario, :func:`fund_return_net_mth`, the one fund the
    product carries; a rule of a guard fund of its own overrides it."""
    return fund_return_net_mth(t)


def pot_growth_mth(t, account):
    """The factor a pot grows by over month t: :func:`conv_growth_mth` for ``av_conv``,
    ``1 + guard_return_mth(t)`` for ``av_guard``; any other account raises ``ValueError``."""
    if account == "av_conv":
        return conv_growth_mth()
    if account == "av_guard":
        return 1.0 + guard_return_mth(t)
    raise ValueError("invalid pot " + str(account))


def units_guard_init():
    """The units of the *Wertsicherungsfonds* per policy at the valuation date, the model
    point's ``units_guard_init``; 0.0 on the neutral value."""
    return float(model_point()["units_guard_init"])                  # noqa: F821


def unit_price_guard_init():
    """The price of a unit of the *Wertsicherungsfonds* at the valuation date, the model
    point's ``unit_price_guard_init``; read only where :func:`units_guard_init` is above 0."""
    return float(model_point()["unit_price_guard_init"])             # noqa: F821


def pot_open_pp(account):
    """A pot per policy at the valuation date: for ``av_guard`` the holding in the
    *Wertsicherungsfonds*, ``units_guard_init() x unit_price_guard_init()``, where
    :func:`units_guard_init` is above 0.0 (the price is then not read when it is 0.0), else
    0.0; 0.0 for every other account.  The value stands beside the *Fondsguthaben* of
    ``fund_units_init`` and ``unit_price_init``."""
    if account == "av_guard" and units_guard_init() > 0.0:
        return units_guard_init() * unit_price_guard_init()
    return 0.0


def pot_pp(t, account):
    """A pot per policy at the **start** of month t, ``av_conv`` or ``av_guard``.

    0.0 from :func:`payout_t` on, the pots being released at *Rentenbeginn* with the
    *Fondsguthaben*; in the frame's first month the opening holding, :func:`pot_open_pp`
    (0.0 unless the point holds units of the *Wertsicherungsfonds*); else the closing pot of
    the month before, :func:`pot_close_pp`.  0.0 over the frame on the neutral values.
    """
    if t >= payout_t():                                              # noqa: F821
        return 0.0
    if t <= t_start():                                               # noqa: F821
        return pot_open_pp(account)
    return pot_close_pp(t - 1, account)


def pot_close_pp(t, account):
    """A pot per policy at the **end** of month t, before the month's decrements.

    ``(pot_pp(t) + account_move_pp(t, account, "start")) x pot_growth_mth(t, account) +
    account_move_pp(t, account, "end")``: the movements of ``start`` (the static allocation
    of the *Anlagebeitrag*) bear the month's growth, those of ``end`` (the reallocations)
    do not.  0.0 from :func:`payout_t` on.
    """
    if t >= payout_t():
        return 0.0
    return ((pot_pp(t, account) + account_move_pp(t, account, "start"))  # noqa: F821
            * pot_growth_mth(t, account)
            + account_move_pp(t, account, "end"))                    # noqa: F821


def pots_close_pp(t):
    """Both pots per policy at the end of month t, ``av_conv`` and ``av_guard``."""
    return pot_close_pp(t, "av_conv") + pot_close_pp(t, "av_guard")


def av_release_pp(t):
    """What an exit of month t releases per policy, the contract's closing balance: the
    closing *Fondsguthaben* ``av_pp_at(t, "BEF_DECR")``, plus both pots,
    :func:`pots_close_pp`, where :func:`pot_accounts_used`.

    A death, a surrender, a further exit and *Rentenbeginn* release it; the pots go with
    the units.
    """
    if pot_accounts_used():
        return av_pp_at(t, "BEF_DECR") + pots_close_pp(t)
    return av_pp_at(t, "BEF_DECR")


def av_risk_pp(t):
    """The balance of month t per policy the death benefit's floor is measured against: the
    *Fondsguthaben* ``av_pp_at(t, "AFT_WD")``, before the *Risikobeitrag*, plus both pots
    where :func:`pot_accounts_used`."""
    if pot_accounts_used():
        return av_pp_at(t, "AFT_WD") + pots_close_pp(t)
    return av_pp_at(t, "AFT_WD")


def guar_first_period():
    """The month the core's ledger of the *Garantiestand* opens in: the first projected
    month, :func:`t_start`.

    Override reason: FRV's accounts count in months, docs/core.md ("The pots of an account,
    the Garantiestand and the Ablaufmanagement")
    """
    return t_start()                                                 # noqa: F821


def guar_growth(t):
    """The factor the core's *Garantiestand* grows by over month t: the factor of the
    conventional pot, :func:`conv_growth_mth`.

    Override reason: FRV's guarantee follows its conventional pot, docs/core.md ("The pots
    of an account, the Garantiestand and the Ablaufmanagement")
    """
    return conv_growth_mth()


def guar_add_pp(t):
    """The guarantee booked in month t per policy: the movements of the conventional pot,
    those of ``start`` with the month's growth, ``account_move_pp(t, "av_conv", "start") x
    conv_growth_mth() + account_move_pp(t, "av_conv", "end")``, so that the *Garantiestand*
    follows the pot.

    Override reason: FRV's guarantee follows its conventional pot, docs/core.md ("The pots
    of an account, the Garantiestand and the Ablaufmanagement")
    """
    return (account_move_pp(t, "av_conv", "start") * conv_growth_mth()  # noqa: F821
            + account_move_pp(t, "av_conv", "end"))                  # noqa: F821


def account_move_month(k, timing):
    """The month of the frame in which the movements of period k fall: k itself, at either
    timing.

    The *Fondsguthaben* rolls forward month by month, so a period of its account is the
    policy month t of the frame: a ``start`` movement buys units with the premium at the
    month's opening price, an ``end`` movement is booked after the month's return and the
    fund-based charges, beside a *Teilentnahme*.  Any other timing raises ``ValueError``.

    Override reason: the account of a unit-linked contract is monthly,
    products/fondsgebundene_rentenversicherung/technical-notes.md:719
    """
    if timing not in ("start", "end"):
        raise ValueError("invalid timing")
    return k


def account_move_period(t, timing):
    """The period whose movements at a timing fall in month t: t itself where the core's
    ``accounts_open(t)`` holds, else -1; any other timing raises ``ValueError``.

    Override reason: the account of a unit-linked contract is monthly,
    products/fondsgebundene_rentenversicherung/technical-notes.md:719
    """
    if timing not in ("start", "end"):
        raise ValueError("invalid timing")
    if not accounts_open(t):                                         # noqa: F821
        return -1
    return t


def av_pp(t):
    """The *Fondsguthaben* per policy at the **start** of month t, before the premium.

    ``units_pp(t) x unit_price_open(t)``.  The within-month balances are
    :func:`av_pp_at`; the closing fund of the surviving cohort is ``av_pp(t + 1) x
    pols_if(t + 1)`` and not any of them.

    0.0 in the payout, from :func:`payout_t` on: the units are cancelled at *Rentenbeginn*.

    Where :func:`fund_multi`, the sum of the funds, :func:`fund_value_pp`.
    """
    if t >= payout_t():
        return 0.0
    if fund_multi():
        return sum(fund_value_pp(t, fund) for fund, _share in fund_alloc_shares())  # noqa: F821
    return units_pp(t) * unit_price_open(t)


def av_pp_at(t, timing):
    """The *Fondsguthaben* per policy at a named point inside month t.

    The four points of the monthly processing order, in order:

    ``"BEF_CHARGE"``
        after the premium has bought units and the month's return has accrued.
    ``"AFT_CHARGE"``
        less the fund-based administration charge and the *Stückkosten*.
    ``"AFT_WD"``
        less any *Teilentnahme*.  This is the balance the net amount at risk is measured
        against, so it is the fund the *Risikobeitrag* prices.
    ``"BEF_DECR"``
        less the *Risikobeitrag*, plus the surplus the use ``fonds`` credits in the month,
        :func:`surplus_credit_pp`, where it is not 0.  The closing balance: what a death, a
        surrender or an annuitisation releases, and what rolls into ``units_pp(t + 1)``.

    The ``min(.., remaining)`` floors inside the charges are **[std] safeguards**, not
    tariff terms; none of the thirteen shipped model points triggers one, and a contract
    that did would in practice have had its cover terminated.

    Where the core's ``account_move_columns()`` names an entry, the movements of the account
    ``av`` in month t enter: those of ``start`` buy units with the premium at the opening
    price, :func:`units_moved_pp`, and bear the month's return from ``"BEF_CHARGE"`` on;
    those of ``end``, ``account_move_pp(t, "av", "end")``, stand in ``"AFT_WD"`` beside a
    *Teilentnahme*, after the return and the fund-based charges and before the net amount at
    risk is measured.  With no entry no term is added.

    0.0 at every point of a month of the payout, from :func:`payout_t` on: the
    *Fondsguthaben* is converted at *Rentenbeginn* and the fund holds nothing after it.

    Where :func:`fund_multi`, ``"BEF_CHARGE"`` is the sum of the funds,
    :func:`fund_value_pp_at`, and the later points follow from it as on one fund.
    """
    if t >= payout_t():
        if timing not in ("BEF_CHARGE", "AFT_CHARGE", "AFT_WD", "BEF_DECR"):
            raise ValueError("invalid timing")
        return 0.0
    if timing == "BEF_CHARGE":
        if fund_multi():
            return sum(fund_value_pp_at(t, fund, "BEF_CHARGE")
                       for fund, _share in fund_alloc_shares())      # noqa: F821
        if account_move_columns():                                   # noqa: F821
            return ((units_pp(t) + units_bought_pp(t) + units_moved_pp(t, "start"))
                    * unit_price(t))
        return (units_pp(t) + units_bought_pp(t)) * unit_price(t)
    elif timing == "AFT_CHARGE":
        return (av_pp_at(t, "BEF_CHARGE") - charge_admin_fund_pp(t)
                - charge_policy_fee_pp(t))
    elif timing == "AFT_WD":
        if account_move_columns():                                   # noqa: F821
            return (av_pp_at(t, "AFT_CHARGE") - withdrawals_pp(t)
                    + account_move_pp(t, "av", "end"))               # noqa: F821
        return av_pp_at(t, "AFT_CHARGE") - withdrawals_pp(t)
    elif timing == "BEF_DECR":
        closing = av_pp_at(t, "AFT_WD") - charge_risk_pp(t)
        credit = surplus_credit_pp(t)
        if credit != 0.0:
            closing = closing + credit
        return closing
    else:
        raise ValueError("invalid timing")


def av_at(t, timing):
    """The in-force *Fondsguthaben* at a named point inside month t.

    ``av_pp_at(t, timing) x pols_if(t)`` — the per-policy balance weighted by the
    start-of-month exposure, which is the weight every cash flow on that
    :func:`result_cf` row carries.  For the fund the **survivors** carry into month
    ``t + 1``, read ``av_pp(t + 1) x pols_if(t + 1)`` instead: the decrements have acted
    by then and this cells has not applied them.
    """
    return av_pp_at(t, timing) * pols_if(t)


# ----------------------------------------  the charges taken out of the fund

def guarantee_fee_pp(t):
    """The *Garantiegebühr* in month t, per policy: a twelfth of :func:`guarantee_fee_ann` on the
    *Fondsguthaben*, floored at what remains of it after the *Gammakosten* of the month.

    ``guarantee_fee_ann() / 12 x av_pp_at(t, "BEF_CHARGE")``, taken by **cancelling units** at
    the same moment as :func:`gamma_rate_mth`'s charge, on the same base, and so a part of
    :func:`charge_admin_fund_pp` and of the units cancelled in :func:`units_cancelled_pp`.  The
    cap is the balance that remains after the *Gammakosten* of the month, so the two together
    never take more than the fund holds and :func:`charge_policy_fee_pp` keeps its floor.  0.0
    where :func:`guarantee_fee_ann` is 0, the neutral value, and from :func:`payout_t` on, where
    no fund is held.

    Override reason: the guarantee fee is a fund-based charge taken alongside the
    *Gammakosten*, products/fondsgebundene_rentenversicherung/technical-notes.md:720
    """
    if t >= payout_t():
        return 0.0
    rate = guarantee_fee_ann()
    if rate == 0.0:
        return 0.0
    total = av_pp_at(t, "BEF_CHARGE")
    remaining = total - gamma_rate_mth() * total
    return max(0.0, min(rate / 12.0 * total, remaining))


def charge_admin_fund_pp(t):
    """*Kapitalbezogene Verwaltungskosten* in month t, per policy.

    ``gamma_rate_mth() x av_pp_at(t, "BEF_CHARGE") + guarantee_fee_pp(t)`` — taken by
    **cancelling units**, on the fund as it stands after the premium and the month's return.
    The *Garantiegebühr* is a part of it where :func:`guarantee_fee_ann` is above 0, so the
    fund-based costs the roll-forward, the cash flow and the checks read take it in one
    place.  It continues when premiums stop, which is what makes a paid-up unit-linked contract
    decay; a model that netted it out of the *Beitrag* instead would be right until ``t = 120``
    on model point 7 and wrong from then on.
    """
    return (gamma_rate_mth() * av_pp_at(t, "BEF_CHARGE")
            + guarantee_fee_pp(t))


def charge_policy_fee_pp(t):
    """*Stückkosten* in month t, per policy, floored at the remaining balance.

    A flat euro amount taken by cancelling units, independent of the premium and of the
    fund, so on a small decayed *Fondsguthaben* it is the charge that bites hardest.  The
    floor at the remaining balance is a **[std]** safeguard against a negative fund and is
    triggered by no shipped model point.
    """
    return min(charge_admin_pp_mth(),
               av_pp_at(t, "BEF_CHARGE") - charge_admin_fund_pp(t))


def charge_risk_pp(t):
    """The *Risikobeitrag* in month t, per policy: the price of the death cover.

    ``mort_rate_tariff_mth(t) x nar_pp(t)``, floored at the remaining balance, taken by
    cancelling units.  Priced on the **first-order death table** — never on the annuity
    table behind the *Rentenfaktor*, and never on the projection's own best-estimate
    decrement, because the difference between the two is the *Risikoergebnis*.

    It is recomputed every month because both the death benefit and the *Fondsguthaben*
    move.  On the ``account`` death-benefit shape it is identically zero, there being no net
    amount at risk to price.  0.0 in the payout, from :func:`payout_t` on: no unit-linked
    death cover stands there.
    """
    if t >= payout_t():
        return 0.0
    return min(mort_rate_tariff_mth(t) * nar_pp(t), av_pp_at(t, "AFT_WD"))


# ----------------------------------------  the surplus of the month

def surplus_risk_base_pp(t):
    """The base of the risk surplus of month t, per policy: the month's *Risikobeitrag*,
    :func:`charge_risk_pp`.

    FRV allocates by month, so the core's period is the projection month t.

    Override reason: the risk result of a unit-linked contract arises on the Risikobeitrag of
    the month, products/fondsgebundene_rentenversicherung/technical-notes.md:439
    """
    return charge_risk_pp(t)


def surplus_cost_base_pp(t):
    """The base of the cost surplus of month t, per policy: the month's charges for costs,
    the acquisition charge, the premium-based and the fund-based administration charge and
    the *Stückkosten*.

    Override reason: the cost result of a unit-linked contract arises on the charges for costs
    of the month, products/fondsgebundene_rentenversicherung/technical-notes.md:439
    """
    return (charge_acq_pp(t) + charge_admin_prem_pp(t) + charge_admin_fund_pp(t)
            + charge_policy_fee_pp(t))


def surplus_credit_pp(t):
    """The surplus credited to the *Fondsguthaben* in month t, per policy.

    The core's :func:`surplus_total_pp` of the month where the use is ``fonds`` and the total
    is not 0, else 0: the use reads the total, never a stream, and :func:`surplus_use` is read
    only where there is a surplus to credit.  The credit raises the closing balance
    ``av_pp_at(t, "BEF_DECR")`` and so buys units at the month's closing price.
    """
    total = surplus_total_pp(t)                                      # noqa: F821
    if total != 0.0 and surplus_use() == "fonds":                    # noqa: F821
        return total
    return 0.0


def stornoabzug_pp(t):
    """The *Stornoabzug* per surrendering policy in month t.

    ``stornoabzug_rate() x av_pp_at(t, "BEF_DECR")`` — a flat rate on the *Fondsguthaben*,
    and deliberately **not** a function of the unrecovered acquisition charge: § 169 VVG
    makes a deduction for *noch nicht getilgte Abschluss- und Vertriebskosten* ineffective,
    which is precisely what stops an insurer recovering through the deduction what the
    five-year spreading denies it.  Zero on every shipped tariff but ``std_high``.
    """
    return stornoabzug_rate() * av_release_pp(t)


def withdrawals_pp(t):
    """The *Teilentnahme* per policy in month t, floored at the balance available.

    An **owner election**, not a claim, which is why it is published under this name and
    never as ``claims_wd``.  It is settled by cancelling units at the closing
    *Anteilspreis*, after the fund-based charges and before the net amount at risk is
    measured — so a withdrawal raises the net amount at risk on a *Beitragsrückgewähr*
    contract and therefore the following months' *Risikobeitrag*.  It falls in the month the
    core's ``event_falls(wd_m(), t)`` names: model point 9, with policy month 241, withdraws
    at ``t = 240``.
    """
    if event_falls(wd_m(), t):                                       # noqa: F821
        return min(wd_amount(), av_pp_at(t, "AFT_CHARGE"))
    return 0.0


# ----------------------------------------  the death benefit

def db_floor_pp(t):
    """The guaranteed minimum *Todesfallleistung* in month t, per policy.

    The floor the fund is compared against, by ``death_benefit_form``:

    ``account``
        0.00 — the benefit is the *Fondsguthaben* itself, so there is nothing to
        guarantee and no *Risikobeitrag*.
    ``premium_refund``
        the *Beitragsrückgewähr*: ``prem_cum_end_pp(t)``, the gross premiums paid.  The
        composite, and the only shape with corroboration anywhere in this corpus.
    ``pct_account``
        ``db_pct()`` times the *Fondsguthaben*, so the floor and the net amount at risk
        both grow with the fund.
    ``sum``
        a fixed *garantierte Mindesttodesfallleistung*, ``sum_assured()``, independent of
        the fund.
    """
    form = death_benefit_form()
    if form == "account":
        return 0.0
    elif form == "premium_refund":
        return prem_cum_end_pp(t)
    elif form == "pct_account":
        return db_pct() * av_risk_pp(t)
    return sum_assured()


def nar_pp(t):
    """The *riskiertes Kapital* in month t: ``max(db_floor_pp(t) - fund, 0)``.

    Measured against ``av_pp_at(t, "AFT_WD")`` — the fund **before** that month's
    *Risikobeitrag* — so the insurer's non-unit cost per death is exactly this amount and
    nothing else.

    **The floor at zero is load-bearing.**  Without it the contract would pay the insurer
    a negative charge in every month the fund is above the guarantee and
    :func:`death_strain` would turn negative, which books the fund's growth as insurance
    profit.  On the *Beitragsrückgewähr* shape this quantity is positive early, vanishes
    once the fund overtakes the premiums paid, and returns after a market fall.

    0.0 in the payout, from :func:`payout_t` on: the death benefit there is the payout's.
    """
    if t >= payout_t():
        return 0.0
    return max(db_floor_pp(t) - av_risk_pp(t), 0.0)


def db_pp(t):
    """The *Todesfallleistung* actually paid on a death in month t, per policy.

    ``av_pp_at(t, "BEF_DECR") + nar_pp(t)``: the closing *Fondsguthaben* the death
    releases, plus the net amount at risk the insurer funds.  Splitting it that way rather
    than writing ``max(floor, fund)`` is what keeps the unit and non-unit sides apart —
    the first term is the policyholder's own money and the second is the insurer's.
    """
    return av_release_pp(t) + nar_pp(t)


# ----------------------------------------  decrements

def mort_tariff_unisex():
    """Whether the first-order rate reads the unisex blend of the two sexes (1) or the table
    of the insured's own sex (0): the item ``mort_tariff_unisex``, read for the point, 1 in
    the tariff type and 0 for the generations 2000, 2005, 2007, 2008 and 2012 in
    ``param_keyed.csv``.

    The blend is the male share ``unisex_mix_male``, 0.5, which the core's
    :func:`unisex_blend` applies. The first-order rate that reads it is the tariff rate of
    the *Risikobeitrag*, :func:`mort_rate_tariff_mth`, through the core's
    ``mort_rate_tariff_at_age``, and the annuity role's rate of the *Rentenfaktor* and of the
    reserve, through ``annuity_mort_rate_of``; the best estimate :func:`mort_rate` stays on
    the own sex.

    Override reason: the generations 2000, 2005, 2007, 2008 and 2012 price the first order on
    the insured's own sex, the generations from 2013 on the unisex blend, as the owner decided
    on 2026-11-30, products/fondsgebundene_rentenversicherung/technical-notes.md
    """
    return int(param("mort_tariff_unisex"))                          # noqa: F821


def mort_be_factor():
    """The step from the first-order death table to the best estimate, 0.75.

    The core's :func:`mort_rate` applies it to ``mort_rate_base(t)``, the rate of the
    tariff's table on the policy's own sex, and passes a table rate of 1 through as 1.
    The tariff rate is the unisex blend of the same table from the generation 2013 on, and
    the table of the own sex for the generations 2000 to 2012, so the best estimate is no
    fixed share of it: 0.858 of the tariff rate for a man of 40, 0.642 for a woman, on the
    unisex blend.

    Override reason: the best estimate is a flat 0.75 of the first-order death table on
    the policy's own sex, a tariff parameter in *param_tariff_type.csv*,
    products/fondsgebundene_rentenversicherung/model.md:477
    """
    return param("mort_be_factor")                                   # noqa: F821


def rating_add_pp():
    """The additive extra mortality of the risk, a yearly rate: ``rating_add_permille`` per
    mille of the sum, divided by 1000; 0.0 on the neutral value of the class.

    From the model point's ``rating_add_permille`` column, read on the scale of the
    rate, so 2.5 per mille is 0.0025 a year.  It is added to the annual death rate of
    the first order (:func:`mort_rate_tariff_mth`) and of the second order
    (:func:`mort_rate_mth`) after every other factor, and only in the *Aufschubzeit*.
    """
    return float(model_point()["rating_add_permille"]) / 1000.0      # noqa: F821


def mort_rate_tariff_mth(t):
    """The first-order **monthly** death rate, ``mort_rate_tariff(t) / 12``.

    ``mort_rate_tariff(t)`` is the core's cell: the unisex blend of the tariff's death
    table at the attained age, ``0.5 q_M + 0.5 q_F`` of ``dav2008t_proxy``, at the neutral
    load, the same whatever the policy's sex, and 1 where the blend is 1 (from the
    generation 2013 on; for the generations 2000 to 2012 the rate of the policy's own sex,
    :func:`mort_tariff_unisex`).  For the generations 2000, 2005 and 2007 the table read is
    ``dav1994t_proxy``, the access of ``param_table_keys.csv`` (``mort_table_access``).  This cells and
    :func:`rentenfaktor_guar` stand on the model's two mortality bases, and **no cells
    reads both**: a German fondsgebundene contract prices its death charge on a death
    table and its conversion guarantee on an annuity table, and using one for both
    misprices one of them.

    The additive rating :func:`rating_add_pp` is added to the annual rate before the
    twelfth is taken, and the sum is capped at 1, so a rated risk is priced on the
    loaded rate in the *Risikobeitrag* as well as in the decrement.  Before
    :func:`payout_t` only: the rating does not act in the payout.  Zero on the neutral
    value, where the cell is the rate of the table, unchanged.

    Split **linearly**, not geometrically, because the tariff's *Risikobeitrag* is
    ``q(x)/12`` times the *riskiertes Kapital* and the charge and the decrement must rest
    on the same split.  At q = 0.001048 the two splits differ by 0.05 % — a difference that
    would land entirely in the risk result, which is exactly the quantity the model is
    trying to measure.
    """
    q = mort_rate_tariff(t, "prem")                                  # noqa: F821
    add = rating_add_pp()
    if add > 0.0 and t < payout_t():
        q = min(1.0, q + add)
    return q / 12.0


def mort_rate_mth(t):
    """The best-estimate **monthly** death rate, ``mort_rate(t) / 12``.

    The projection's decrement, and 0.000075 in policy year 1 of the anchor cell.  Split
    the same way as the tariff rate, for the reason given in
    :func:`mort_rate_tariff_mth`.  On a rated point the additive rating :func:`rating_add_pp`
    is added to the annual rate ``mort_rate(t)`` after the factor :func:`mort_be_factor`
    and the trend, capped at 1, before the twelfth is taken.

    In the payout, from :func:`payout_t` on, the annuitant's rate on the table of the
    annuity role, the core's ``payout_mort_rate_mth(t)``: the *Rententafel* times
    :func:`payout_mort_be_factor`, split geometrically; the rating does not act there.

    Override reason: the split is linear, as the tariff's *Risikobeitrag* is ``q/12`` times
    the *riskiertes Kapital* and charge and decrement rest on the same split,
    products/fondsgebundene_rentenversicherung/technical-notes.md:520; in payment the
    annuitants die on the table of the annuity role (docs/core.md, "The FRV on the payout of
    the core")
    """
    if t >= payout_t():
        return payout_mort_rate_mth(t)                               # noqa: F821
    q = mort_rate(t)                                                 # noqa: F821
    add = rating_add_pp()
    if add > 0.0:
        q = min(1.0, q + add)
    return q / 12.0


def payout_mort_be_factor():
    """The step from the table of the annuity role to the best estimate of the annuitants in
    payment, the item ``annuity_mort_be_factor`` of *param_tariff_type.csv*, 1.0.

    Override reason: the best estimate in payment is a tariff parameter of FRV,
    annuity_mort_be_factor (docs/core.md, "The FRV on the payout of the core")
    """
    return param("annuity_mort_be_factor")                           # noqa: F821


def lapse_tax_step(t):
    """The tax-threshold multiplier on the lapse rate in month t: 2.5, or 1.0.

    Under § 20 Abs. 1 Nr. 6 EStG only **half** the *Unterschiedsbetrag* is taxable where
    the contract has run at least **twelve years** and payment falls after completion of
    the **62nd year of life**.  Surrenders are suppressed as the threshold approaches and
    spike once both limbs are met, so the multiplier applies for the twelve months of the
    policy year ``max(13, 62 - issue_age() + 1)``.

    **Keying the spike on duration alone is wrong**, and is a listed pitfall: the anchor
    cell passes duration 12 at age 48, fourteen years before the tax benefit exists, so
    its step falls in policy year 26 — ``t = 300`` to ``311``, where the base 3.0 % becomes
    7.5 %.  On model point 12 the step never fires, because the projection ends at
    ``t = 143`` and the step year begins at ``t = 144``.
    """
    step_year = max(param("tax_step_min_year"),                      # noqa: F821
                    param("tax_step_age") - issue_age() + 1)         # noqa: F821
    return param("tax_step_factor") if policy_year(t) == step_year else 1.0       # noqa: F821


def lapse_dyn_add(t):
    """The dynamic-lapse addition in month t; **zero in the base run**.

    ``lapse_dyn_beta x max(0, 1 - av_pp(t) / prem_cum_end_pp(t))`` — the rate rises while the
    contract is under water against the premiums paid.  Unit-linked lapse is
    market-sensitive precisely because the exit is at fund value on short notice, and the
    feedback it introduces is real: a falling fund raises lapse, which removes the
    policies whose charges would have recovered the acquisition cost.

    ``lapse_dyn_beta = 0`` in the base run and 0.15 is the reference value.  No German
    calibration evidence for a coefficient of any size exists in this corpus.
    """
    if param("lapse_dyn_beta") == 0.0:                               # noqa: F821
        return 0.0
    if prem_cum_end_pp(t) <= 0.0:
        return 0.0
    return (param("lapse_dyn_beta")                                  # noqa: F821
            * max(0.0, 1.0 - av_pp(t) / prem_cum_end_pp(t)))


def lapse_rate(t):
    """The **annual** lapse rate applied in month t.

    ``min(lapse_cap, lapse_rate_base(t) x lapse_tax_step(t) + lapse_dyn_add(t))`` with a
    **[std]** cap of 40 %.  Annual by the library's convention; the monthly rate the
    projection actually uses is :func:`lapse_rate_mth`.

    Override reason: the table rate is stepped at the tax threshold, raised by the dynamic
    lapse and capped at 40 %, products/fondsgebundene_rentenversicherung/technical-notes.md:548
    """
    return min(param("lapse_cap"),                                   # noqa: F821
               lapse_rate_base(t) * lapse_tax_step(t) + lapse_dyn_add(t))


def lapse_rate_mth(t):
    """The **monthly** lapse rate, ``1 - (1 - lapse_rate(t))^(1/12)``; zero in the last month.

    Split **geometrically**, unlike the mortality rate, because nothing is priced off the
    lapse rate and the annual rate is the observable that twelve monthly steps must
    reproduce: 0.514301 % at 6 % p.a. and 0.253505 % at 3 %.

    ``lapse_rate_mth(proj_len() - 1) = 0`` **[std]**: the end of the last projected month
    is *Rentenbeginn*, so a surrender and an annuitisation are the same event releasing the
    same *Fondsguthaben*, and the whole surviving cohort is booked as
    :func:`pols_maturity`.  No cash flow moves either way; the convention decides the
    split between the lapse total and the maturity count.

    Zero in the payout too, from :func:`payout_t` on: an annuitant does not surrender.

    Override reason: the rate is zero in the last month of the *Aufschubzeit*, whose end is
    *Rentenbeginn*, so the surviving cohort is booked as a maturity, and in the payout,
    products/fondsgebundene_rentenversicherung/technical-notes.md:550
    """
    if t >= payout_t() - 1:
        return 0.0
    return 1.0 - (1.0 - lapse_rate(t)) ** (1.0 / 12.0)


def pols_if(t):
    """Policies in force at the **start** of month t.

    ``pols_if(t_start()) = pols_if_init()`` exactly, and the count on a
    :func:`result_cf` row is the weight applied to every cash flow on that same row, so
    dividing a flow by it recovers the per-policy amount.  End-of-month state is
    :func:`pols_if_at`.

    ``pols_if(proj_len()) = 0``, one past the frame's last index: the survivors of the last
    projected month leave as :func:`pols_maturity` and there is nothing after
    *Rentenbeginn* in this model.

    Where the core's ``exit_other_columns()`` names an exit, the further exits of the month
    before, the core's ``pols_exit_other(t - 1)``, taken from the survivors of the deaths and
    the lapses, are subtracted after the two factors.

    In the payout, from :func:`payout_t` on, the annuitants: :func:`pols_payout_start`, the
    policies that convert at *Rentenbeginn*, times :func:`payout_survival`, a closed form and
    no recursion over the payout; 0.0 where nothing is annuitised.

    Override reason: the recursion multiplies the survival factors, ``l(t) (1 - q^m(t)) (1 -
    w^m(t))``, another float order than the subtraction of the exits,
    products/fondsgebundene_rentenversicherung/technical-notes.md:719; the payout's count is
    the annuitants of the conversion (docs/core.md, "The FRV on the payout of the core")
    """
    if t <= t_start():
        return pols_if_init()
    if t >= proj_len():
        return 0.0
    if t >= payout_t():
        start = pols_payout_start()
        if start == 0.0:
            return 0.0
        return start * payout_survival()[t - payout_t()]
    if exit_other_columns():                                         # noqa: F821
        return (pols_if(t - 1) * (1.0 - mort_rate_mth(t - 1))
                * (1.0 - lapse_rate_mth(t - 1))
                - pols_exit_other(t - 1))                            # noqa: F821
    return (pols_if(t - 1) * (1.0 - mort_rate_mth(t - 1))
            * (1.0 - lapse_rate_mth(t - 1)))


def pols_if_at(t, timing):
    """The in-force count at a named point inside month t.

    ``"BEF_DECR"``
        the start-of-month count, ``pols_if(t)``.
    ``"AFT_DEATH"``
        after deaths and before lapses — the ordering, deaths first, is **[std]**.
    ``"AFT_DECR"``
        after both, which for ``t < proj_len() - 1`` is ``pols_if(t + 1)``.  At
        ``t = proj_len() - 1`` it is the surviving cohort **before** the maturity sweep,
        and so equals ``pols_maturity(proj_len() - 1)`` rather than ``pols_if(proj_len())``,
        which is zero.  Where the core's ``exit_other_columns()`` names an exit, the
        month's further exits are taken from it too.

    Override reason: ``"AFT_DECR"`` is the cohort after both decrements and before the
    maturity sweep, not ``pols_if(t + 1)``, which is zero after the last month,
    products/fondsgebundene_rentenversicherung/technical-notes.md:722
    """
    if timing == "BEF_DECR":
        return pols_if(t)
    elif timing == "AFT_DEATH":
        return pols_if(t) * (1.0 - mort_rate_mth(t))
    elif timing == "AFT_DECR":
        if exit_other_columns():                                     # noqa: F821
            return (pols_if_at(t, "AFT_DEATH") * (1.0 - lapse_rate_mth(t))
                    - pols_exit_other(t))                            # noqa: F821
        return pols_if_at(t, "AFT_DEATH") * (1.0 - lapse_rate_mth(t))
    else:
        raise ValueError("invalid timing")


def pols_maturity(t):
    """The policies that reach *Rentenbeginn* at the end of month t: the survivors of both
    decrements in the last month of the *Aufschubzeit*, ``t = payout_t() - 1``, 0 in every
    other month.

    The core's count on the month before :func:`payout_t` in place of the frame's last month,
    the further exits taken first where the core's ``exit_other_columns()`` names one.  They
    leave the fund: the share :func:`annuitised_share` of their *Fondsguthaben* buys the
    annuity, the rest is paid as capital.

    Override reason: the frame runs on over the payout, so the term of the deferment ends
    before the frame's last month (docs/core.md, "The FRV on the payout of the core")
    """
    if t != payout_t() - 1:
        return 0.0
    left = (pols_if_at(t, "AFT_DEATH")
            * (1.0 - lapse_rate_mth(t)))
    if exit_other_columns():                                         # noqa: F821
        return left - pols_exit_other(t)                             # noqa: F821
    return left


def pols_payout_start():
    """The policies in payment at *Rentenbeginn*: :func:`pols_maturity` of the last month of
    the *Aufschubzeit* where a share is annuitised (:func:`annuitised_share` above 0), else
    0.0, the whole *Fondsguthaben* taken as capital."""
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
    for t in range(payout_t(), proj_len()):
        alive = alive * (1.0 - mort_rate_mth(t))
        values.append(alive)
    return tuple(values)


def payout_guar_pp():
    """The guaranteed annuity per policy and month at *Rentenbeginn* before the share, the
    hook of the core's payout: the *Fondsguthaben* at *Rentenbeginn* times the applied
    *Rentenfaktor* per ``rf_unit``, ``av_maturity_pp() x rentenfaktor_applied() / rf_unit``;
    0.0 where nothing is annuitised, without reading a factor.

    The core's instalments ``payout_guar_inst_pp(t)`` take the share
    :func:`annuitised_share`, the rhythm ``annuity_freq`` and ``annuity_timing`` and the
    escalation, so that the instalment at *Rentenbeginn* is the capital annuitised times the
    factor over 10 000, :func:`annuity_mth_pp`.  The whole annuity struck at *Rentenbeginn*
    is guaranteed from then on: a conventional annuity, no *Überschussrente*.

    Where the point states a final surplus entitlement (``term_bonus_pp_init`` above 0) the
    capital converted is the *Fondsguthaben* plus the allotment of :func:`ret_alloc_pp`,
    ``(av_maturity_pp() + ret_alloc_pp())``; otherwise the *Fondsguthaben* alone.

    Override reason: FRV converts its Fondsguthaben at Rentenbeginn into a conventional
    annuity at the applied Rentenfaktor (docs/core.md, "The FRV on the payout of the core")
    """
    if annuitised_share() == 0.0:
        return 0.0
    alloc = ret_alloc_pp()
    if alloc != 0.0:
        return ((av_maturity_pp() + alloc) * rentenfaktor_applied()  # noqa: F821
                / param("rf_unit"))                                  # noqa: F821
    return av_maturity_pp() * rentenfaktor_applied() / param("rf_unit")  # noqa: F821


def payout_sur_pp():
    """The allotted bonus annuity per policy and month at *Rentenbeginn*, in euros: the stated
    ``bonus_annuity_pp_init`` a year over 12, where the share annuitised is not 0; 0.0 where
    nothing is annuitised, the bonus capital being paid instead, :func:`bonus_capital_ret_pp`.

    The bonus annuity already allotted from surplus is guaranteed and is paid from
    *Rentenbeginn* beside the annuity of the *Fondsguthaben*, in the same rhythm: the core's
    :func:`payout_sur_inst_pp` takes the share :func:`annuitised_share` and the escalation, so
    the part of the bonus annuity that is annuitised is paid, and the rest of it is paid as
    capital. The amount is the stated one, unchanged by any rule of the annuity in payment;
    the cell reads only the model point's ``bonus_annuity_pp_init``, which is 0.0 on every
    point but those that carry one, so the neutral value gives 0.0 and raises no error.

    Override reason: a bonus annuity allotted to a deferred contract is paid from Rentenbeginn
    beside the annuity, products/fondsgebundene_rentenversicherung/technical-notes.md, "The
    allotted bonus annuity at Rentenbeginn"
    """
    if annuitised_share() == 0.0:
        return 0.0
    return max(0.0, float(model_point()["bonus_annuity_pp_init"])) / 12.0  # noqa: F821


def payout_capital_pp():
    """The capital annuitised per policy at *Rentenbeginn*, ``av_maturity_pp() x
    annuitised_share()``, the base of the refund ``capital_less_annuity``.  With a final
    surplus allotment (:func:`ret_alloc_pp` not 0) the capital is ``(av_maturity_pp() +
    ret_alloc_pp())``.

    Override reason: FRV converts the share of its Fondsguthaben at Rentenbeginn
    (docs/core.md, "The FRV on the payout of the core")
    """
    alloc = ret_alloc_pp()
    if alloc != 0.0:
        return (av_maturity_pp() + alloc) * annuitised_share()
    return av_maturity_pp() * annuitised_share()


def pols_payout_died(t):
    """The policies whose annuitant has died in payment before the start of month t: the
    policies converting, :func:`pols_payout_start`, less those alive, ``1 -``
    :func:`payout_survival` of them, a closed form; 0.0 before :func:`payout_t` and outside
    the frame.

    Override reason: in payment FRV's annuitants only die, so the deaths before month t are
    the policies converting less those alive, a closed form in place of a recursion over up
    to 1 100 months (docs/core.md, "The FRV on the payout of the core")
    """
    if t < payout_t() or t > proj_len():                             # noqa: F821
        return 0.0
    start = pols_payout_start()
    if start == 0.0:
        return 0.0
    return start * (1.0 - payout_survival()[t - payout_t()])


def payout_prem_cum_pp(t):
    """The premiums paid per policy up to and including month t: ``prem_cum_pp_init()``
    before ``t_start()``, then :func:`prem_cum_end_pp` of month t, and in the payout that of
    the last month of the *Aufschubzeit*, no premium falling after it.

    Override reason: the premiums paid are FRV's own ledger of the Beitragsrückgewähr, held
    level in payment without a recursion over the payout (docs/core.md, "The FRV on the
    payout of the core")
    """
    if t < t_start():                                                # noqa: F821
        return prem_cum_pp_init()                                    # noqa: F821
    return prem_cum_end_pp(min(t, payout_t() - 1))


def payout_annuity_cum_values():
    """The annuities paid per policy up to and including each month of the frame, one value
    per month ``t_start() ... proj_len() - 1``: the core's guaranteed and surplus instalments
    of each month added from 0.0, as FRV opens no point in payment, in a loop."""
    total = 0.0
    values = []
    for t in range(t_start(), proj_len()):                          # noqa: F821
        total = total + payout_guar_inst_pp(t) + payout_sur_inst_pp(t)  # noqa: F821
        values.append(total)
    return tuple(values)


def payout_annuity_cum_pp(t):
    """The annuities paid per policy up to and including month t, read off
    :func:`payout_annuity_cum_values`; 0.0 before ``t_start()``.

    Override reason: FRV opens no point in payment, and the sum runs in a loop in place of a
    recursion over up to 1 100 months (docs/core.md, "The FRV on the payout of the core")
    """
    if t < t_start():                                                # noqa: F821
        return 0.0
    return payout_annuity_cum_values()[t - t_start()]                # noqa: F821


def payout_premium(t):
    """The *Fondsguthaben* annuitised that enters the payout in month t, in force: in the
    first month of the payout, :func:`payout_t`, what the last month of the *Aufschubzeit*
    annuitised at its end, :func:`av_annuitised`; 0.0 in every other month.

    The single premium of the conventional annuity, paid out of the unit fund at
    *Rentenbeginn* into the insurer's own funds: :func:`premiums` carries it and
    :func:`net_cf` takes it as income, against which the annuities are paid.
    """
    if t != payout_t():
        return 0.0
    return av_annuitised(t - 1)


def annuity_payments(t):
    """The annuity paid in month t, the result column ``claims_annuity``: the core's
    ``claims_annuity(t)``, the guaranteed instalment on the annuitants alive, plus its
    ``claims_guarantee(t)``, the instalment paid on after a death inside the
    *Rentengarantiezeit*, and the core's ``claims_annuity_bonus(t)``, the *Überschussrente* of
    the annual rise under ``surplus_use_payout`` ``rentenzuwachs``, which is 0.0 on every other
    use, so that the sum is then unchanged; 0.0 in the *Aufschubzeit*."""
    if t < payout_t():
        return 0.0
    bonus = claims_annuity_bonus(t)                                  # noqa: F821
    if bonus == 0.0:
        return claims_annuity(t) + claims_guarantee(t)               # noqa: F821
    return claims_annuity(t) + claims_guarantee(t) + bonus           # noqa: F821


def payout_sur_pp_mth(t):
    """The annuity from surplus a month in month t before escalation: the core's amount
    (:func:`payout_sur_pp` changed by :func:`payout_sur_pp_changes`), and under
    ``surplus_use_payout`` ``rentenzuwachs`` the annual rise of the annuity.

    The conventional annuity is entitled to surplus in payment. Under ``rentenzuwachs`` the
    surplus raises the annuity each year on the anniversary of *Rentenbeginn*: the guaranteed
    annuity :func:`payout_guar_pp` times ``(1 + sur_ann_growth) ** j - 1``, ``j`` the
    completed years of payment, so 0 in the first year of payment. The rate ``sur_ann_growth``
    (0.015) is a row of ``param_tariff_type.csv``. The rise is not guaranteed and stands in the
    column ``claims_annuity`` through :func:`annuity_payments`; the reserve rates the guaranteed
    annuity alone.

    Under ``surplus_use_payout`` ``bonusrente`` the surplus is the teildynamische form: with
    ``theta = sur_ann_theta`` (0.5) the annuity rises at once by the non-guaranteed bonus
    annuity ``theta x sur_ann_rate x payout_guar_pp()`` (``sur_ann_rate`` 0.12 of the guaranteed
    annuity), and each year by ``payout_guar_pp() x ((1 + theta x sur_ann_growth) ** j - 1)``,
    ``j`` the completed years of payment. The bonus annuity is not guaranteed and stands in the
    column ``claims_annuity`` like the rise above; the reserve rates the guaranteed annuity alone.

    Under ``surplus_use_payout`` ``bonusrente_steigend`` the surplus is a rising bonus annuity, not
    guaranteed, paid from *Rentenbeginn* at once: ``sur_ann_rate`` (0.12, a row of
    ``param_tariff_type.csv``) times the guaranteed annuity :func:`payout_guar_pp`, times
    ``(1 + sur_ann_growth) ** j`` with ``sur_ann_growth`` (0.015) and ``j`` the completed years of
    payment. So the bonus annuity is ``sur_ann_rate`` of the guaranteed annuity in the first year
    of payment and rises each year on the anniversary of *Rentenbeginn*. The guaranteed annuity
    stays the same. The bonus annuity stands in the column ``claims_annuity`` like the rises above;
    the reserve rates the guaranteed annuity alone.

    The core's amount stands on every other path: the use ``none`` (the neutral value), a month
    before *Rentenbeginn*, and a contract without an annuity (the guaranteed annuity is 0.0, as on a
    full capital choice).

    Override reason: the core's hook pays no surplus annuity, and the rentenzuwachs, the
    bonusrente and the bonusrente_steigend forms of the FRV's surplus use in payment are rules of
    the product.
    """
    base = event_value(payout_sur_pp(), payout_sur_pp_changes(), t)  # noqa: F821
    use = surplus_use_payout()                                       # noqa: F821
    if use == "none":
        return base
    months = annuity_months(t)                                       # noqa: F821
    if months < 0:
        return base
    guar = payout_guar_pp()
    if guar == 0.0:
        return base
    j = months // 12
    if use == "rentenzuwachs":
        return base + guar * ((1.0 + param("sur_ann_growth")) ** j - 1.0)  # noqa: F821
    if use == "bonusrente":
        theta = param("sur_ann_theta")                               # noqa: F821
        return base + theta * param("sur_ann_rate") * guar + guar * ((1.0 + theta * param("sur_ann_growth")) ** j - 1.0)  # noqa: F821
    if use == "bonusrente_steigend":
        return base + param("sur_ann_rate") * guar * (1.0 + param("sur_ann_growth")) ** j  # noqa: F821
    return base


def payout_outgo(t):
    """What the payout pays in month t out of the insurer's funds: :func:`annuity_payments`
    and the refund on death in payment, the core's ``payout_refund(t)``; 0.0 in the
    *Aufschubzeit*."""
    if t < payout_t():
        return 0.0
    return annuity_payments(t) + payout_refund(t)                    # noqa: F821


def res_from_mth():
    """The first month of the reserve on the core's hooks: :func:`payout_t`.

    The *Deckungskapital* of the *Aufschubzeit* is the *Fondsguthaben*, held in units; the
    conventional reserve stands in the payout alone, so ``res_tariff`` and ``zzr`` are 0.0
    before *Rentenbeginn*.

    Override reason: the reserve of FRV's hooks is the reserve of the conventional annuity in
    payment (docs/core.md, "The FRV on the payout of the core")
    """
    return payout_t()


def res_payment_pp(t):
    """The guaranteed instalment paid at the start of month t per annuitant, the core's
    ``payout_guar_inst_pp(t)``, where the annuity is paid in advance; 0.0 in arrears and in
    the *Aufschubzeit*.

    Override reason: the reserve in payment stands on the guaranteed annuity, an instalment
    in advance at the start of its month (docs/core.md, "The FRV on the payout of the core")
    """
    if t < payout_t() or annuity_timing() != "advance":              # noqa: F821
        return 0.0
    return payout_guar_inst_pp(t)                                    # noqa: F821


def res_survival_pp(t):
    """The guaranteed instalment paid at the end of month t per annuitant who lives over it,
    the core's ``payout_guar_inst_pp(t)``, where the annuity is paid in arrears; 0.0 in
    advance and in the *Aufschubzeit*.

    Override reason: an instalment in arrears is paid at the end of its month to those alive
    (docs/core.md, "The FRV on the payout of the core")
    """
    if t < payout_t() or annuity_timing() != "arrears":              # noqa: F821
        return 0.0
    return payout_guar_inst_pp(t)                                    # noqa: F821


def res_death_pp(t):
    """The value at the end of month t of what a death of the annuitant in it leaves to pay:
    the rest of the *Rentengarantiezeit*, the core's ``res_guarantee_rest_pp(t)``, and the
    refund of the form ``annuity_death_form``, ``annuity_refund_pp(t)``; 0.0 in the
    *Aufschubzeit*.

    Override reason: the guarantee and the refund on death in payment are the values of the
    states after the death, paid at the end of the month of the event (docs/core.md, "The
    reserve and the Zinszusatzreserve", rule 1)
    """
    if t < payout_t():
        return 0.0
    return res_guarantee_rest_pp(t) + annuity_refund_pp(t)           # noqa: F821


def res_mort_mth(t):
    """The first-order monthly death rate of the reserve in payment: the core's
    ``annuity_mort_rate_mth_of`` on the accesses of the annuity role in the set of the
    purpose ``res``, at the policy months of month t; 0.0 in the *Aufschubzeit*, whose
    reserve is the fund.

    Override reason: the reserve in payment stands on the first-order table of the annuity
    role, split geometrically (docs/core.md, "The FRV on the payout of the core")
    """
    if t < payout_t():
        return 0.0
    return annuity_mort_rate_mth_of(                                 # noqa: F821
        duration_mth(t), annuity_mort_access_basis("M", "res"),      # noqa: F821
        annuity_mort_access_basis("F", "res"))                       # noqa: F821


def pols_next(t):
    """The policies in force at the start of month t + 1 that were in force in month t:
    :func:`pols_if` of month t + 1, but 0.0 in the last month of the *Aufschubzeit*, whose
    survivors leave the fund as :func:`pols_maturity` and open the payout's count."""
    if t == payout_t() - 1:
        return 0.0
    return pols_if(t + 1)


# ----------------------------------------  cash flows

def prem_inst_pp(t):
    """The gross premium per policy in month t, including any *Zuzahlung*.

    ``prem_charged_inst_pp(t) + topup_pp(t)``; the core's :func:`premiums` weights it by
    ``pols_if(t)``.  The premium column is published because the reader needs it, and it is
    **excluded from** :func:`net_cf`: almost all of it is the *Anlagebeitrag*, which is the
    policyholder's money passing into the unit fund.  What the insurer keeps out of it is
    :func:`charge_acq` and :func:`charge_admin_prem`, and :func:`check_prem_split` asserts
    that the three account for the whole premium.

    Override reason: the premium is the regular *Beitrag* plus the *Zuzahlung*,
    products/fondsgebundene_rentenversicherung/technical-notes.md:744
    """
    return prem_charged_inst_pp(t) + topup_pp(t)


def premiums(t):
    """Premium income at the **start** of month t: the core's ``prem_inst_pp(t) x
    pols_prem(t)``, and the premiums of the riders, the core's ``rider_premiums(t)``, where
    they are not 0.

    A rider's premium is paid beside the contract's and is the insurer's, like a charge: it
    buys no units, so :func:`check_prem_split` counts it beside the *Anlagebeitrag* and the
    charges withheld, and :func:`net_cf` takes it as income.

    Where an entry of the core's lists pays into ``premiums`` (a *Zuzahlung* of a rule), its
    payment ``column_payment(t, "premiums")`` is added, as the core's ``premiums`` adds it;
    it buys units through the movement of the fund, outside the *Anlagebeitrag*.

    In the first month of the payout the *Fondsguthaben* annuitised, :func:`payout_premium`,
    is the single premium of the conventional annuity, the insurer's.

    Override reason: a rider's premium is paid beside the contract's premium and kept by the
    insurer outside the unit fund, docs/core.md ("The riders"); the capital annuitised is the
    premium of the payout (docs/core.md, "The FRV on the payout of the core")
    """
    out = prem_inst_pp(t) * pols_prem(t)                             # noqa: F821
    rider = rider_premiums(t)                                        # noqa: F821
    if rider != 0.0:
        out = out + rider
    if "premiums" in payment_columns():                              # noqa: F821
        out = out + column_payment(t, "premiums")                    # noqa: F821
    conv = payout_premium(t)
    if conv != 0.0:
        out = out + conv
    return out


def prem_to_av(t):
    """The *Anlagebeitrag* credited to the unit fund in month t, in force."""
    return prem_to_av_pp(t) * pols_if(t)


def charge_acq(t):
    """*Abschluss- und Vertriebskosten* collected in month t, in force.

    Zero for ``t >= 60`` on every model point but 9, where a *Zuzahlung* books its
    *Zuzahlungskosten* here — ``charge_acq(120) = 312.46``.  Zero at every projected month
    of an in-force cell that opens past the window.
    """
    return charge_acq_pp(t) * pols_if(t)


def charge_admin_prem(t):
    """*Beitragsbezogene Verwaltungskosten* collected in month t, in force."""
    return charge_admin_prem_pp(t) * pols_if(t)


def charge_admin_fund(t):
    """*Kapitalbezogene Verwaltungskosten* collected in month t, in force.

    The charge that survives *Beitragsfreistellung*, and the one that grows with the fund
    — on a thirty-year contract it is the dominant term in the reduction in yield.  Where
    :func:`guarantee_fee_ann` is above 0 it carries the *Garantiegebühr* of the month too,
    :func:`charge_admin_fund_pp`.
    """
    return charge_admin_fund_pp(t) * pols_if(t)


def charge_policy_fee(t):
    """*Stückkosten* collected in month t, in force."""
    return charge_policy_fee_pp(t) * pols_if(t)


def charge_risk(t):
    """*Risikobeitrag* collected in month t, in force.

    Priced on the first-order table, on its unisex blend from the generation 2013 on and on
    the own sex's rate for the generations 2000 to 2012 (:func:`mort_tariff_unisex`).  ``sum(charge_risk) -
    sum(death_strain)`` is the *Risikoergebnis*.  It is no fixed share of the charge, the
    deaths occurring at ``mort_be_factor`` times the rate of the policy's own sex: 14.19 %
    of it on the anchor, a man, and about 36 % on a woman.
    """
    return charge_risk_pp(t) * pols_if(t)


def stornoabzug(t):
    """*Stornoabzug* retained from surrenders in month t, in force.

    Income to the insurer, so it is a **plus** in :func:`net_cf`, and simultaneously part
    of the account value released — which is why it appears on both sides of
    :func:`check_benefit_funding`.  Zero on every model point but 5.
    """
    return stornoabzug_pp(t) * pols_lapse(t)


def withdrawals(t):
    """*Teilentnahmen* paid in month t, in force.

    An owner election funded entirely by cancelling the policyholder's own units, so it is
    outside :func:`net_cf` altogether.
    """
    return withdrawals_pp(t) * pols_if(t)


def claims(t, kind):
    """Benefit outgo in month t by kind: ``"DEATH"``, ``"LAPSE"`` or ``"MATURITY"``.

    ``"DEATH"``
        ``pols_death(t) x db_pp(t)`` — the closing *Fondsguthaben* plus the net amount at
        risk.
    ``"LAPSE"``
        the *Rückkaufswert*: the *Fondsguthaben*, less any *Stornoabzug*.  There is no
        formula behind it beyond that — § 169 VVG sends a fondsgebundene contract to the
        *Zeitwert*, and on a pure unit-linked contract the *Zeitwert* **is** the fund.
        A final surplus entitlement adds ``pols_lapse(t) x ret_alloc_exit_pp(t)`` where that is
        not 0 (no *Stornoabzug* on it), paid by the insurer.
        Before *Rentenbeginn*, a final surplus entitlement adds ``pols_death(t) x
        ret_alloc_exit_pp(t)`` where that is not 0, paid by the insurer.
        Before *Rentenbeginn*, an allotted bonus annuity adds ``pols_death(t) x
        bonus_capital_exit_pp(t)`` to ``"DEATH"`` and ``pols_lapse(t) x
        bonus_capital_exit_pp(t)`` to ``"LAPSE"`` (no *Stornoabzug*) where that is not 0, paid
        by the insurer.
    ``"MATURITY"``
        the capital paid at *Rentenbeginn*: the part of the *Fondsguthaben* released that is
        not annuitised, ``1 - annuitised_share()`` of it; the share annuitised is
        :func:`av_annuitised`, which buys the annuity.  A final surplus allotment adds
        :func:`ret_alloc_strain` where it is not 0, paid by the insurer.

    In the payout, from :func:`payout_t` on, ``"DEATH"`` is the refund on death in payment
    of the form ``annuity_death_form``, the core's ``payout_refund(t)``, which the insurer
    pays, inside :func:`net_cf` with the annuity, :func:`payout_outgo`.

    All three are funded from the unit fund and are therefore **outside** :func:`net_cf`;
    only the death benefit's net-amount-at-risk component, published separately as
    :func:`death_strain`, is an insurer cost.

    Override reason: the surrender value is the *Fondsguthaben* less the *Stornoabzug*,
    formed as count times fund times ``(1 - sigma)``, another float order than an amount
    times a count, and there is no total over the kinds,
    products/fondsgebundene_rentenversicherung/technical-notes.md:731
    """
    if kind == "DEATH":
        if t >= payout_t():
            return payout_refund(t)                                  # noqa: F821
        paid = pols_death(t) * db_pp(t)
        exit_pp = ret_alloc_exit_pp(t)
        if exit_pp != 0.0:
            paid = paid + pols_death(t) * exit_pp
        bonus_cap = bonus_capital_exit_pp(t)
        if bonus_cap != 0.0:
            paid = paid + pols_death(t) * bonus_cap
        return paid
    elif kind == "LAPSE":
        paid = pols_lapse(t) * av_release_pp(t) * (1.0 - stornoabzug_rate())
        exit_pp = ret_alloc_exit_pp(t)
        if exit_pp != 0.0:
            paid = paid + pols_lapse(t) * exit_pp
        bonus_cap = bonus_capital_exit_pp(t)
        if bonus_cap != 0.0:
            paid = paid + pols_lapse(t) * bonus_cap
        return paid
    elif kind == "MATURITY":
        paid = pols_maturity(t) * av_release_pp(t) * (1.0 - annuitised_share())
        strain = ret_alloc_strain(t)
        if strain != 0.0:
            paid = paid + strain
        return paid
    else:
        raise ValueError("invalid kind")


def av_releases(t):
    """The *Fondsguthaben* released from the unit fund in month t, in force.

    Every exit's closing balance plus any *Teilentnahme*.  It is the unit-side total that
    :func:`check_benefit_funding` reconciles against the benefits actually paid: the two
    differ by exactly the death strain, which the insurer funds, and by the *Stornoabzug*,
    which it retains.  Where the core's ``exit_other_columns()`` names an exit, the fund the
    further exits release, :func:`exit_other_released`, is added.
    """
    if exit_other_columns():                                         # noqa: F821
        return ((pols_death(t) + pols_lapse(t) + pols_maturity(t))
                * av_release_pp(t) + withdrawals(t) + exit_other_released(t))
    return ((pols_death(t) + pols_lapse(t) + pols_maturity(t))
            * av_release_pp(t) + withdrawals(t))


def av_annuitised(t):
    """The *Fondsguthaben* annuitised at *Rentenbeginn* in month t, in force: the policies
    that reach it, :func:`pols_maturity`, times the closing balance times the share
    :func:`annuitised_share`; 0.0 in every other month than the last of the *Aufschubzeit*.

    It leaves the unit fund inside :func:`av_releases` beside the capital paid,
    :func:`claims` ``"MATURITY"``, and :func:`check_benefit_funding` counts both.
    """
    n = pols_maturity(t)
    if n == 0.0:
        return 0.0
    return n * av_release_pp(t) * annuitised_share()


def exit_other_released(t):
    """The *Fondsguthaben* the further exits of month t take out of the unit fund: the
    core's ``pols_exit_other(t)`` times the closing balance ``av_pp_at(t, "BEF_DECR")``, as
    every exit of the month releases it.

    Read only where the core's ``exit_other_columns()`` names an exit.
    """
    return pols_exit_other(t) * av_release_pp(t)                     # noqa: F821


def exit_other_paid(t):
    """What the further exits of month t are paid, every exit's payment per exit times its
    count, the core's ``pols_exit_other(t, name)``, whatever its result column.

    Read only where the core's ``exit_other_columns()`` names an exit.
    """
    total = 0.0
    for name, _rate, payment, _column in exit_other_columns():       # noqa: F821
        total = total + payment(t) * pols_exit_other(t, name)        # noqa: F821
    return total


def exit_other_strain(t):
    """The insurer's own cost of the further exits of month t: what they are paid,
    :func:`exit_other_paid`, less the fund they release, :func:`exit_other_released`.

    As the death strain is the part of a death benefit beyond the fund, this is the part of
    an exit's payment the fund does not carry, negative where the payment is less (a
    deduction the insurer keeps).  :func:`net_cf` subtracts it where the core's
    ``exit_other_columns()`` names an exit.
    """
    return exit_other_paid(t) - exit_other_released(t)


def death_strain(t):
    """The insurer's own cost of the death benefit in month t: ``pols_death(t) x nar_pp(t)``.

    The **only** part of any benefit this contract pays that is not the policyholder's own
    money.  Because the death benefit is observed before the month's *Risikobeitrag*, it is
    exactly the *riskiertes Kapital* — no more and no less — which is the discretization
    that makes the risk result a clean number.
    """
    return pols_death(t) * nar_pp(t)


def stamm_factor():
    """The share of a rule that falls once per contract and not per slice: 1.0 on the
    *Stammscheibe* of the contract, 0.0 on every other slice.

    ``is_stamm_slice()`` read as a factor, so that a per-contract expense is multiplied by it
    and the slices that are not the *Stammscheibe* (a *Dynamik*, a *Zuzahlung*, a *Nachversicherung*
    or any other slice) carry none of it. A point of the slice ``stamm`` is 1.0, and no error is
    raised on any point.

    Read by :func:`expense_acq_pp` and :func:`expense_maint_pp`, the expenses the insurer incurs
    once per contract, docs/core.md, "The contract and its slices", rule 2.
    """
    return 1.0 if is_stamm_slice() else 0.0                          # noqa: F821


def expense_acq_pp(t):
    """The issue expense per policy issued, in the first projected month of new business:
    ``expense_acq_pp_once``, 200,00 EUR, on the *Stammscheibe* of the contract
    (:func:`stamm_factor`); the other slices carry none of it.

    The insurer's own acquisition cost **excluding the commission**, which is
    :func:`comm_acq_pp` — the split :func:`expenses` and :func:`commissions` publish
    separately, and which is why this cells is not the whole 2 000,00 EUR of acquisition
    cash that leaves at inception.

    It falls in the frame's first month ``t_start()`` on new business, the core's
    ``is_new_business()``, the inception month ``t = 0``, and only there, so an in-force
    model point, also one a few months in force, never incurs it.
    """
    if t != t_start() or not is_new_business():                      # noqa: F821
        return 0.0
    return param("expense_acq_pp_once") * stamm_factor()             # noqa: F821


def is_makler_commission():
    """Whether the Makler commission rules apply to the model point: ``sales_channel`` is
    ``makler`` and the point is not a *Nettotarif*.

    The question cell of the commission of the *Vertriebsweg* Makler (docs/core.md, "The
    tariff features"), read through :func:`sales_channel` and :func:`is_net_tariff`, never
    through ``model_point()``. A net tariff pays no commission at all, whatever its channel
    (:func:`comm_acq_pp`, :func:`comm_renew`), so the *Nettotarif* takes precedence over the
    channel. The standard channel keeps the tariff's own commission in every generation.
    """
    return sales_channel() == "makler" and not is_net_tariff()       # noqa: F821


def is_direkt_channel():
    """Whether the direct channel rules apply to the model point: ``sales_channel`` is
    ``direkt`` and the point is not a *Nettotarif*.

    The question cell of the *Vertriebsweg* direkt (docs/core.md, "The tariff features"),
    read through :func:`sales_channel` and :func:`is_net_tariff`, never through
    ``model_point()``. A net tariff pays no acquisition charge and no commission whatever its
    channel, so the *Nettotarif* takes precedence over the channel; the standard and the
    makler channel are not touched.
    """
    return sales_channel() == "direkt" and not is_net_tariff()       # noqa: F821


def is_netto_cost_group():
    """Whether the point is in the cost group ``std_netto``: the *Honorartarif* whose charge
    scale carries no acquisition load (:func:`cost_group`, a row of ``charge_table.csv``).

    The adviser of such a contract is paid by the client outside the contract, so neither
    the initial (*Abschlussprovision*) nor the renewal (*Folgeprovision*) commission is paid
    on it (:func:`comm_acq_pp`, :func:`comm_renew`). The charges and the expenses of the
    cost group are not touched. Read through the product's own cell :func:`cost_group`,
    never through ``model_point()``.
    """
    return cost_group() == "std_netto"                               # noqa: F821


def comm_acq_pp(t):
    """The *Abschlussprovision* per policy issued, in the first projected month of new
    business: ``comm_acq_bsum_once x S``, or ``comm_acq_bsum_makler x S`` on a makler
    contract (:func:`is_makler_commission`), in every generation; ``comm_acq_bsum_direkt x S``,
    0, on a direkt contract (:func:`is_direkt_channel`).

    On the anchor cell 2.50 % of a 72 000,00 EUR *Beitragssumme* = **1 800,00 EUR**, and
    zero at every other month.

    The commission is set **equal to the acquisition charge** deliberately, both at 2.50 %
    of the *Beitragssumme*: the insurer pays it at inception and recovers exactly that,
    undiscounted, over the following sixty months, so the model shows in one number the
    financing problem the *Höchstzillmersatz* and the five-year spread exist to regulate.
    No German commission scale was established, so any other level would be an unsourced
    number pretending to be an observation.

    ``comm_acq_bsum_once`` is a **flat scalar** per generation (``param_keyed.csv`` gives the
    generations 2000 to 2013 40 per mille, the tariff type 25), so that equality holds on
    ``std_gross`` and fails on the low-load tariff: on ``std_low`` the assumed
    commission exceeds the tariff's own acquisition charge and those cells carry a
    projected loss.  That is the flat assumption showing, not a product fact.

    A *Nettotarif* (:func:`is_net_tariff`) pays **no** acquisition commission at all, on every
    channel: the adviser is paid a fee by the client under a separate *Vergütungsvereinbarung*,
    so the rate is 0 there and the flat scale does not reach it.  The same holds for the cost
    group ``std_netto`` (:func:`is_netto_cost_group`), whatever its channel and whether or not
    it is flagged a *Nettotarif*.

    It falls in the frame's first month ``t_start()`` on new business, the core's
    ``is_new_business()``, the inception month ``t = 0``, and only there, so an in-force
    model point, also one a few months in force, never incurs it.
    """
    if t != t_start() or not is_new_business():                      # noqa: F821
        return 0.0
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if is_netto_cost_group():
        return 0.0
    if is_direkt_channel():                                          # noqa: F821
        rate = param("comm_acq_bsum_direkt")                         # noqa: F821
    elif is_makler_commission():                                     # noqa: F821
        rate = param("comm_acq_bsum_makler")                         # noqa: F821
    else:
        rate = param("comm_acq_bsum_once")                          # noqa: F821
    return rate * beitragssumme()                                    # noqa: F821


def inflation_years(t):
    """The years of expense inflation in month t, ``t / 12``: continuous, from inception.

    The core's :func:`inflation_factor` is then ``(1 + expense_infl)^(t/12)``, exactly 1.0
    in the inception month ``t = 0``, rather than a factor stepping on the anniversary.

    Override reason: the expense inflation is applied as ``1.02^(t/12)``,
    products/fondsgebundene_rentenversicherung/technical-notes.md:603
    """
    return t / 12.0


def expense_maint_pp(t):
    """Maintenance expense per policy in month t, inflating from inception.

    ``expense_admin_pp_mth x (1 + expense_infl)^(t/12) x stamm_factor()`` — 4,00 EUR a month at
    2 % p.a., and exactly 4,00 EUR in the inception month ``t = 0``, on the *Stammscheibe* of
    the contract; a slice that is not the *Stammscheibe* bears none of it (:func:`stamm_factor`).
    Inflated off the policy month rather than the projection's own start, so an in-force cell
    picks up the inflation its elapsed duration has already accrued.
    """
    return param("expense_admin_pp_mth") * inflation_factor(t) * stamm_factor()  # noqa: F821


def expenses(t):
    """Total insurer expense in month t, **excluding commission**.

    Five components: the issue expense at ``t = 0``; the inflating monthly maintenance
    expense; and the per-event expenses of a death, a surrender and an annuitisation.

    Commission is **not** in here.  It is :func:`commissions`, its own
    :func:`result_cf` column, and :func:`net_cf` subtracts the two separately — the delib
    convention, and the opposite of the frlib chassis, where commission sits inside the
    expense total.  Folding it back in while leaving the ``commissions`` column in the
    frame would charge it twice.

    Override reason: five expenses are added left to right, the issue and maintenance
    expense and the per-event expenses of a death, a surrender and an annuitisation,
    products/fondsgebundene_rentenversicherung/model.md:407, a sum the core's three terms
    would reassociate
    """
    return (expense_acq_pp(t) * pols_if(t)
            + expense_maint_pp(t) * pols_if(t)
            + param("expense_claim_pp_once") * pols_death(t)         # noqa: F821
            + param("expense_surr_pp_once") * pols_lapse(t)          # noqa: F821
            + param("expense_conv_pp_once") * pols_maturity(t))        # noqa: F821


def comm_init(t):
    """The *Abschlussprovision* at ``t = 0``, :func:`comm_acq_pp` on the count in force **[std]**.

    Nil on an in-force model point whose frame opens later, the commission being sunk.  No
    German unit-linked commission scale was established.  The commissions are published
    beside :func:`expenses`.

    Override reason: the initial commission is ``comm_acq_bsum_once`` of the *Beitragssumme* on
    the count in force at ``t = 0``,
    products/fondsgebundene_rentenversicherung/technical-notes.md:752
    """
    return comm_acq_pp(t) * pols_if(t)


def comm_renew(t):
    """The *Bestandsprovision* ``comm_renew_prem_inst x prem_charged_inst_pp(t)`` on every
    gross *Beitrag* **[std]**, or ``comm_renew_makler x prem_charged_inst_pp(t)`` on a makler
    contract (:func:`is_makler_commission`), 1,0 % instead of 1,5 %. Zero on a *Nettotarif*
    (:func:`is_net_tariff`) and in the cost group ``std_netto`` (:func:`is_netto_cost_group`),
    whatever its channel: no *Folgeprovision* is paid.

    Override reason: the renewal commission is a rate on each gross premium,
    products/fondsgebundene_rentenversicherung/technical-notes.md:753
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if is_netto_cost_group():
        return 0.0
    if is_direkt_channel():                                          # noqa: F821
        rate = param("comm_renew_direkt")                            # noqa: F821
    elif is_makler_commission():                                     # noqa: F821
        rate = param("comm_renew_makler")                            # noqa: F821
    else:
        rate = param("comm_renew_prem_inst")                         # noqa: F821
    return rate * prem_charged_inst_pp(t) * pols_if(t)


def net_cf(t):
    """The **non-unit** net cash flow in month t, income positive.

    ``charges collected + stornoabzug + kickback_cf - expenses - commissions - death_strain``.
    Every benefit paid before *Rentenbeginn* is funded by cancelling the policyholder's own
    units and is therefore absent from this line; what the insurer earns is the charge stack
    and the fund companies' refunds (:func:`kickback_cf`), and what it bears is its own
    expenses, its commission and the net amount at risk.

    On the anchor cell the inception month ``t = 0`` is **-1 966,23 EUR** — the acquisition
    commission and the issue expense both fall there while the acquisition charge that
    funds them arrives over sixty months — after which the margin turns positive and grows
    with the fund.

    The riders' premiums, the core's ``rider_premiums(t)``, are income beside the charges and
    their benefits, the result column ``claims_rider(t)``, outgo beside the death strain, each
    added only where it is not 0: both are the insurer's own, outside the unit fund.  The
    premium the disability rider pays in a waiver is such a benefit; the charges withheld from
    it stay income.

    Where the core's ``exit_other_columns()`` names an exit, its strain,
    :func:`exit_other_strain`, the payment beyond the fund released, is subtracted; the
    payments of the account movements pass through the fund and are no part of it.

    The capital paid from the final surplus allotment at *Rentenbeginn*,
    :func:`ret_alloc_strain`, is the insurer's cost like the death strain and is subtracted
    beside it where it is not 0; the pro rata entitlement paid on a death or a surrender,
    :func:`ret_alloc_exit_strain`, likewise, and the bonus reserve paid on a death or a
    surrender, :func:`bonus_capital_exit_strain`.

    In the payout, from :func:`payout_t` on, the conventional annuity is the insurer's: the
    *Fondsguthaben* annuitised comes in as :func:`payout_premium` and the annuity and the
    refund on death go out, :func:`payout_outgo`.

    Override reason: the non-unit cash flow is the charges and the *Stornoabzug* less
    expenses, commissions and the death strain; the premium and the benefits pass through the
    unit fund, products/fondsgebundene_rentenversicherung/technical-notes.md:755; a rider's
    premium and benefit are the insurer's, docs/core.md ("The riders")
    """
    out = (charge_acq(t) + charge_admin_prem(t) + charge_admin_fund(t)
           + charge_policy_fee(t) + charge_risk(t) + stornoabzug(t)
           - expenses(t) - commissions(t) - death_strain(t))
    refund = kickback_cf(t)
    if refund != 0.0:
        out = out + refund
    alloc = ret_alloc_strain(t)
    if alloc != 0.0:
        out = out - alloc
    exit_strain = ret_alloc_exit_strain(t)
    if exit_strain != 0.0:
        out = out - exit_strain
    bonus_exit = bonus_capital_exit_strain(t)
    if bonus_exit != 0.0:
        out = out - bonus_exit
    if t >= payout_t():
        out = out + payout_premium(t) - payout_outgo(t)
    rider = rider_premiums(t)                                        # noqa: F821
    if rider != 0.0:
        out = out + rider
    benefit = claims_rider(t)                                        # noqa: F821
    if benefit != 0.0:
        out = out - benefit
    if exit_other_columns():                                         # noqa: F821
        out = out - exit_other_strain(t)
    return out


# ----------------------------------------  Rentenbeginn and the reduction in yield

def rf_age():
    """The attained age at *Rentenbeginn*, ``issue_age() + rf_start_mth() // 12``: the age
    the factors of ``rentenfaktor_table.csv`` are read at, ``ret_age()`` on a start without a
    shift or an agreed extension, the later age of the extended start otherwise."""
    return issue_age() + rf_start_mth() // 12                       # noqa: F821


def rf_table_age():
    """The age of ``rentenfaktor_table.csv`` the factors are read at: :func:`rf_age`, but
    behind the last age the table holds for the point's ``rentenfaktor_id`` the factor of that
    age; -1 before its first age, where the table gives no factor."""
    table = data.rentenfaktor_table_dict_of(                         # noqa: F821
        table_generation(data.rentenfaktor_table_generations()))     # noqa: F821
    ages = [age for key, age in table["rentenfaktor_guar"] if key == rentenfaktor_id()]
    if rf_age() < min(ages):
        return -1
    return min(rf_age(), max(ages))


def rf_guar_pp():
    """The guaranteed *Rentenfaktor* the contract states: the column ``rf_guar_pp`` where it
    is above 0, else the factor of ``rentenfaktor_table.csv`` at the age at *Rentenbeginn*,
    :func:`rentenfaktor_guar`, else 0.0 before the table's first age.

    The core's ``rf_guar()`` takes it where it is above 0 and strikes the factor on the
    bases of the contract at ``rf_int`` on its 0.

    Override reason: the guaranteed factor of FRV is its table by the age at Rentenbeginn
    where the point states none (docs/core.md, "The FRV on the payout of the core")
    """
    stated = float(model_point()["rf_guar_pp"])                      # noqa: F821
    if stated > 0.0:
        return stated
    if rf_table_age() < 0:
        return 0.0
    return rentenfaktor_guar()


def rentenfaktor_guar():
    """The *garantierter Rentenfaktor* of the table: euro of monthly annuity per 10 000 EUR
    of fund.

    Read from ``rentenfaktor_table.csv`` at the age at *Rentenbeginn*, :func:`rf_table_age`
    (``ret_age()`` on a start without a shift or an extension, the last age of the table behind
    it), not at
    ``age(payout_t() - 1)``, which is one lower: the annuity begins at the *end* of the
    last month of the *Aufschubzeit*.  On the anchor cell 25.00 at age 67; the off-by-one
    would fetch 24.45.

    **[std]** and derived rather than observed — ``10 000 / (12 T_eff)`` at a 0 %
    *Rechnungszins* — and it is fixed for the life of the contract.  A reduction under
    § 163 VVG with an independent *Treuhänder*'s confirmation is recorded as a model risk
    and not implemented.
    """
    table = data.rentenfaktor_table_dict_of(                         # noqa: F821
        table_generation(data.rentenfaktor_table_generations()))     # noqa: F821
    return float(table["rentenfaktor_guar"][
        (rentenfaktor_id(), rf_table_age())])


def rentenfaktor_curr():
    """The *aktueller Rentenfaktor* of the table at *Rentenbeginn*, a diagnostic.

    Equal to the guaranteed factor on ``std_2026`` and 12 % higher on ``rich_current``.
    Both are **[std]**.  The factor applied reads the core's current factor, struck on the
    present value of the core (``rf_curr()``), not this column.
    """
    table = data.rentenfaktor_table_dict_of(                         # noqa: F821
        table_generation(data.rentenfaktor_table_generations()))     # noqa: F821
    return float(table["rentenfaktor_curr"][
        (rentenfaktor_id(), rf_table_age())])


def rentenfaktor_applied():
    """The factor actually applied, the core's ``rf_applied()`` by ``rf_form``.

    ``guar_max``, the neutral value, is the **guarantee with upside**: the guaranteed factor
    ``rf_guar()`` (:func:`rf_guar_pp`, the table) is a floor, and where the current factor
    ``rf_curr()``, struck on the core's present value at the generation's interest and the
    table of the annuity role, is richer it applies; ``guar_only`` and ``current_only`` take
    the one.

    Note what is and is not guaranteed here.  Only the **conversion terms** are; the
    capital they multiply is the market's.  A guaranteed *Rentenfaktor* is therefore not a
    guaranteed pension, and any document implying otherwise is wrong.
    """
    return rf_applied()                                              # noqa: F821


def av_maturity_pp():
    """The *Fondsguthaben* per policy at *Rentenbeginn*.

    ``av_release_pp(payout_t() - 1)``: the closing balance of the last month of the
    *Aufschubzeit*, after that month's charges, ``av_pp_at(payout_t() - 1, "BEF_DECR")`` with
    the pots beside the fund where a movement fills them.  It is what the surviving cohort releases;
    its share :func:`annuitised_share` is what the *Rentenfaktor* converts.
    """
    return av_release_pp(payout_t() - 1)


def ret_alloc_pp():
    """The final surplus allotted at *Rentenbeginn*, per policy: the entitlement the point
    states, ``term_bonus_pp_init``, when it is above 0, else 0.0.

    The entitlement to the revocable *Schlussueberschuss* (cost surplus, for example) is not
    in the *Fondsguthaben*; at *Rentenbeginn* the insurer pays it from its own means and it
    raises the capital annuitised or paid, :func:`payout_guar_pp`, :func:`payout_capital_pp`,
    :func:`annuity_mth_pp`, :func:`ret_alloc_strain`.  On a death or a surrender before
    *Rentenbeginn* it is paid pro rata, :func:`ret_alloc_exit_pp`.  It is not carried forward
    and earns no interest.
    """
    stated = float(model_point()["term_bonus_pp_init"])              # noqa: F821
    if stated <= 0.0:
        return 0.0
    return stated


def bonus_capital_ret_pp():
    """The bonus reserve per policy at *Rentenbeginn* of an allotted bonus annuity, the capital
    that stands for it where the annuity is not annuitised: the stated ``bonus_res_pp_init``
    where that is above 0, unaccumulated; else the value of the bonus annuity at the applied
    *Rentenfaktor*, ``bonus_annuity_pp_init / 12 x rf_unit / rentenfaktor_applied()``. 0.0
    where no bonus annuity is allotted, and 0.0 where the factor is not above 0.

    The bonus reserve is not annuitised with the *Fondsguthaben*: the bonus annuity is paid
    as it stands (:func:`payout_sur_pp`), and the capital here is paid to the part not
    annuitised by :func:`ret_alloc_strain`; :func:`ret_alloc_pp` is not changed by it.

    Override reason: the bonus reserve of an allotted bonus annuity is paid as capital at
    Rentenbeginn where the annuity is not annuitised, products/fondsgebundene_rentenversicherung/technical-notes.md, "The allotted bonus annuity at Rentenbeginn"
    """
    bonus = float(model_point()["bonus_annuity_pp_init"]) / 12.0    # noqa: F821
    if bonus <= 0.0:
        return 0.0
    res = float(model_point()["bonus_res_pp_init"])                 # noqa: F821
    if res > 0.0:
        return res
    f = rentenfaktor_applied()                                       # noqa: F821
    if f <= 0.0:
        return 0.0
    return bonus * param("rf_unit") / f                              # noqa: F821


def bonus_capital_exit_pp(t):
    """The bonus reserve per policy paid on a death or a surrender in month t, before
    *Rentenbeginn* of an allotted bonus annuity: :func:`bonus_capital_ret_pp`, the stated
    ``bonus_res_pp_init`` unaccumulated, or the value of the bonus annuity at the applied
    *Rentenfaktor* where that is 0.  0.0 from :func:`payout_t` on, and where no bonus annuity is
    allotted (``bonus_annuity_pp_init`` not above 0).  It is not paid from the fund.

    Override reason: the bonus reserve is the customer's cover outside the fund and falls due in
    full when the contract ends before Rentenbeginn, products/fondsgebundene_rentenversicherung/technical-notes.md, "The bonus reserve on death and surrender"
    """
    if t >= payout_t():
        return 0.0
    return bonus_capital_ret_pp()


def bonus_capital_exit_strain(t):
    """The insurer's cost of the bonus reserve paid on a death or a surrender in month t:
    ``(pols_death(t) + pols_lapse(t)) x bonus_capital_exit_pp(t)``; 0.0 where that amount is 0.0.
    It stands in ``claims(t, "DEATH")`` and ``claims(t, "LAPSE")`` and is carried in
    :func:`net_cf`, :func:`check_net_cf_resid` and :func:`check_benefit_funding_resid` beside
    :func:`ret_alloc_exit_strain`.
    """
    cap = bonus_capital_exit_pp(t)
    if cap == 0.0:
        return 0.0
    return (pols_death(t) + pols_lapse(t)) * cap


def ret_alloc_strain(t):
    """The part of the final surplus allotment and of the allotted bonus reserve paid as capital
    in month t, the insurer's cost: ``pols_maturity(t) x alloc x (1 - annuitised_share())`` with
    ``alloc`` the sum of :func:`ret_alloc_pp` and :func:`bonus_capital_ret_pp`, the latter read
    only where it is not 0.0; 0.0 where the sum is 0.0.  The annuitised part has no stream of its
    own: it raises the annuity the insurer pays, :func:`payout_outgo`, and the bonus annuity is
    paid by :func:`payout_sur_pp`, not by this cell.
    """
    alloc = ret_alloc_pp()
    bonus_cap = bonus_capital_ret_pp()                               # noqa: F821
    if bonus_cap != 0.0:
        alloc = alloc + bonus_cap
    if alloc == 0.0:
        return 0.0
    return pols_maturity(t) * alloc * (1.0 - annuitised_share())


def ret_alloc_exit_pp(t):
    """The final surplus entitlement paid pro rata on a death or a surrender in month t, per
    policy: ``stated x min(1, (duration_mth(t) + 1) / total)`` with ``stated`` =
    :func:`ret_alloc_pp` and ``total`` the core's ``ret_start_mth()``, the months to
    *Rentenbeginn*.  0.0 where ``stated`` is 0.0 (``term_bonus_pp_init`` not above 0), from
    :func:`payout_t` on, and where ``total`` is not above 0.  It is not paid from the fund.
    """
    stated = ret_alloc_pp()
    if stated == 0.0 or t >= payout_t():
        return 0.0
    total = ret_start_mth()                                          # noqa: F821
    if total <= 0:
        return 0.0
    return stated * min(1.0, (duration_mth(t) + 1) / total)          # noqa: F821


def ret_alloc_exit_strain(t):
    """The insurer's cost of the pro rata final surplus entitlement in month t:
    ``(pols_death(t) + pols_lapse(t)) x ret_alloc_exit_pp(t)``; 0.0 where that amount is 0.0.
    It stands in ``claims(t, "DEATH")`` and ``claims(t, "LAPSE")`` and is carried in
    :func:`net_cf`, :func:`check_net_cf_resid` and :func:`check_benefit_funding_resid`
    beside :func:`ret_alloc_strain`.
    """
    exit_pp = ret_alloc_exit_pp(t)
    if exit_pp == 0.0:
        return 0.0
    return (pols_death(t) + pols_lapse(t)) * exit_pp


def annuity_mth_pp():
    """The monthly annuity the *Fondsguthaben* buys at *Rentenbeginn*, per policy.

    The capital annuitised times the factor per ``rf_unit``: ``av_maturity_pp() x
    annuitised_share() x rentenfaktor_applied() / rf_unit``, the *Rentenfaktor* quoted per
    ``rf_unit`` = 10 000 € of fund, a row of *param_tariff_type.csv*; 0.0 where nothing is
    annuitised, without reading a factor.  With a final surplus allotment
    (:func:`ret_alloc_pp` not 0) the capital is ``(av_maturity_pp() + ret_alloc_pp())``.
    """
    share = annuitised_share()
    if share == 0.0:
        return 0.0
    alloc = ret_alloc_pp()
    if alloc != 0.0:
        return ((av_maturity_pp() + alloc) * share * rentenfaktor_applied()  # noqa: F821
                / param("rf_unit"))                                  # noqa: F821
    return (av_maturity_pp() * share * rentenfaktor_applied()        # noqa: F821
            / param("rf_unit"))                                      # noqa: F821


def gross_return_ref():
    """The reference gross fund return over the projection, annualised.

    The geometric mean of the scenario's **gross** returns over the projected months,
    before the TER and before every policy charge.  It is the yardstick the reduction in
    yield is measured against, and on a level path it is simply that path's rate — 5.00 %
    on the base scenario.
    """
    prod = 1.0
    for t in range(t_start(), payout_t()):
        prod *= (1.0 + fund_return_gross_ann(t)) ** (1.0 / 12.0)
    return prod ** (12.0 / (payout_t() - t_start())) - 1.0


def irr_ann():
    """The internal rate of return the policyholder's own money earns, annualised.

    Solved by bisection on a **single persisting contract** — no survivorship and no lapse
    — because a reduction in yield is a statement about one policy rather than about a
    cohort.  The premiums and any *Zuzahlung* are accumulated from the start of their month
    to *Rentenbeginn*, any *Teilentnahme* is accumulated from the end of its month and
    subtracted, and an in-force cell's opening *Fondsguthaben* enters as an inflow at the
    projection's start; the accumulated value is matched to :func:`av_maturity_pp`.

    The opening-fund term matters only on an in-force model point — it is zero on every
    new-business cell — but without it the measure would credit that cell's charges with
    growing money the projection never received.
    """
    n = payout_t()
    t0 = t_start()
    flows = [(prem_charged_inst_pp(t) + topup_pp(t), (n - t) / 12.0)
             for t in range(t0, n)]
    flows += [(-withdrawals_pp(t), (n - 1 - t) / 12.0) for t in range(t0, n)]
    flows += [(av_pp(t0), (n - t0) / 12.0)]
    target = av_maturity_pp()
    lo, hi = -0.99, 5.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if sum(a * (1.0 + mid) ** m for a, m in flows) - target > 0.0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def reduction_in_yield():
    """The charge stack expressed as an annual reduction of the contract's return.

    ``gross_return_ref() - irr_ann()``.  The product's defining metric, because on a
    contract with no *Rechnungszins* the charge stack **is** the economics: everything the
    policyholder does not get is either a charge or the fund's own TER, and this number is
    both of them together.

    **It is a delib-defined measure and it is not the statutory *Effektivkostenquote***.
    The German figure is aligned to the total-cost-indicator method of the PRIIPs RTS over
    a specified recommended holding period, and this model implements neither.  Any level
    it produces is arithmetic on this library's own **[std]** charge stack and **must never
    be quoted as a market figure**.
    """
    return gross_return_ref() - irr_ann()


# ----------------------------------------  the published identities

def check_net_cf_resid(t):
    """The residual of the cash flow statement's own reconciliation in month t; zero.

    **delib's first ruling.**  ``net_cf(t)`` must be reconstructible from the parts
    :func:`result_cf` publishes, so that the headline number of a cash flow model is not
    the one quantity nothing checks.  The identity is::

        net_cf = charge_acq + charge_admin_prem + charge_admin_fund
                 + charge_policy_fee + charge_risk + stornoabzug
                 - expenses - commissions - death_strain

    and this residual rebuilds the first two terms **by a different route** — as
    ``premiums - prem_to_av``, which is what the *Beitragsverrechnung* leaves behind —
    so the check crosses the unit / non-unit boundary rather than restating the formula.
    The fund companies' refunds, :func:`kickback_cf`, sit outside the unit fund and are
    added where they are not 0.
    A charge added to the ledger and not to ``net_cf``, or an account-value benefit
    wrongly booked as an insurer outgo, fails here.  The riders' premiums are in ``premiums``
    and so in ``premiums - prem_to_av``; the riders' benefits, the column ``claims_rider``,
    are subtracted where they are not 0.

    The payments of the core's account movements pass through the unit fund and are no part
    of the non-unit ``net_cf``: a payment into ``premiums`` (``column_payment(t,
    "premiums")``) buys units beside the *Anlagebeitrag*, so it is taken from ``premiums``
    here where ``payment_columns()`` names the column.  The strain of the further exits is
    rebuilt from their payment and the fund they release where ``exit_other_columns()``
    names one.

    In the payout the columns ``claims_annuity`` and ``claims_death``, the annuity and the
    refund, are subtracted; ``premiums`` carries the capital annuitised.  The capital paid
    from a final surplus allotment, :func:`ret_alloc_strain`, is subtracted beside the death
    strain where it is not 0, as are :func:`ret_alloc_exit_strain` and
    :func:`bonus_capital_exit_strain`.

    Override reason: the first two charges are rebuilt by another route, premiums less the
    premium to the unit fund, products/fondsgebundene_rentenversicherung/model.md:139
    """
    rebuilt = (premiums(t) - prem_to_av(t)
               + charge_admin_fund(t) + charge_policy_fee(t)
               + charge_risk(t) + stornoabzug(t)
               - expenses(t) - commissions(t) - death_strain(t))
    refund = kickback_cf(t)
    if refund != 0.0:
        rebuilt = rebuilt + refund
    alloc = ret_alloc_strain(t)
    if alloc != 0.0:
        rebuilt = rebuilt - alloc
    exit_strain = ret_alloc_exit_strain(t)
    if exit_strain != 0.0:
        rebuilt = rebuilt - exit_strain
    bonus_exit = bonus_capital_exit_strain(t)
    if bonus_exit != 0.0:
        rebuilt = rebuilt - bonus_exit
    benefit = claims_rider(t)                                        # noqa: F821
    if benefit != 0.0:
        rebuilt = rebuilt - benefit
    if "premiums" in payment_columns():                              # noqa: F821
        rebuilt = rebuilt - column_payment(t, "premiums")            # noqa: F821
    if exit_other_columns():                                         # noqa: F821
        rebuilt = rebuilt - (exit_other_paid(t) - exit_other_released(t))
    if t >= payout_t():
        rebuilt = rebuilt - (annuity_payments(t) + claims(t, "DEATH"))
    return net_cf(t) - rebuilt


def check_net_cf_tol(t):
    """The tolerance of :func:`check_net_cf` in month t, ``check_tol`` relative to ``net_cf(t)``.

    :func:`check_net_cf` is true when the cash flow statement reconciles in every projected
    month.

    No argument, one bool over all t, the library-wide shape;
    :func:`check_net_cf_resid` gives the signed residual of the month that failed.

    Override reason: the statement is checked to check_tol relative to the month's net cash
    flow, products/fondsgebundene_rentenversicherung/technical-notes.md:886
    """
    return param("check_tol") * max(1.0, abs(net_cf(t)))             # noqa: F821


def check_prem_split_resid(t):
    """The *Beitragsverrechnung* residual in month t; zero.

    ``premiums - (prem_to_av + charge_acq + charge_admin_prem)``.  What is withheld from a
    German unit-linked premium is the acquisition instalment and the premium-based
    administration charge, and what is left buys units: nothing else may come out of the
    premium.  A model that also netted the *Stückkosten* or the fund-based charge out of
    the *Beitrag* — the single most common way to get this product wrong — fails here.  The
    riders' premiums, paid beside the contract's in ``premiums``, are the fourth part, where
    they are not 0.  The payment of the core's lists into ``premiums``, which buys units
    through the movement of the fund, is a further part where ``payment_columns()`` names
    the column.
    """
    split = prem_to_av(t) + charge_acq(t) + charge_admin_prem(t)
    rider = rider_premiums(t)                                        # noqa: F821
    if rider != 0.0:
        split = split + rider
    if "premiums" in payment_columns():                              # noqa: F821
        split = split + column_payment(t, "premiums")                # noqa: F821
    conv = payout_premium(t)
    if conv != 0.0:
        split = split + conv
    return premiums(t) - split


def check_prem_split():
    """True when the premium splits exactly three ways in every projected month."""
    return all(abs(check_prem_split_resid(t))
               <= param("check_tol") * max(1.0, abs(premiums(t)))       # noqa: F821
               for t in range(t_start(), payout_t()))


def check_units_roll_fwd_resid(t):
    """The unit roll-forward residual at the end of month t; zero.

    ``units_pp(t+1) - (units_pp(t) + units_bought_pp(t) - units_cancelled_pp(t))``, plus the
    units the month's surplus credit buys at the closing price, ``surplus_credit_pp(t) /
    unit_price(t)``, where it is not 0.

    **This identity has no price term in it at all**, which is what makes it worth
    publishing beside :func:`check_av_roll_fwd_resid`.  Units move only when they are
    bought or cancelled, so a charge taken in euro without cancelling the matching units
    fails here while every euro total in the frame still looks plausible.

    Where the core's ``account_move_columns()`` names an entry, the units the month's
    movements buy or cancel, :func:`units_moved_pp` at both timings, are added.

    Where :func:`fund_multi`, the sum over the funds of the absolute residual of each,
    :func:`units_roll_fwd_resid_of`.
    """
    if fund_multi():
        return sum(abs(units_roll_fwd_resid_of(t, fund))
                   for fund, _share in fund_alloc_shares())          # noqa: F821
    rolled = units_pp(t) + units_bought_pp(t) - units_cancelled_pp(t)
    credit = surplus_credit_pp(t)
    if credit != 0.0:
        rolled = rolled + credit / unit_price(t)
    if account_move_columns():                                       # noqa: F821
        rolled = rolled + units_moved_pp(t, "start") + units_moved_pp(t, "end")
    return units_pp(t + 1) - rolled


def units_roll_fwd_resid_of(t, fund):
    """The unit roll-forward residual of ``fund`` at the end of month t, where
    :func:`fund_multi`: its units at the start of month t + 1 less its units, those its new
    money buys at the opening price and those cancelled at the closing price for its
    :func:`fund_weight` of what the month takes out of the account in euro (the charges,
    the *Teilentnahme* and the *Risikobeitrag*, less the movements at ``end`` and the surplus
    credit).

    Where :func:`is_rebalance_mth` holds at t + 1, the residual is measured against the units
    the rebalancing sets: the closing *Fondsguthaben* of month t over the share of month t + 1
    at the closing price of month t.  The check thereby holds the target share in the month of
    the rebalancing."""
    if is_shift_mth(t + 1):                                          # noqa: F821
        return (units_of_pp(t + 1, fund)                             # noqa: F821
                - av_pp_at(t, "BEF_DECR") * fund_next_share(fund)    # noqa: F821
                / unit_price_of(t, fund))                            # noqa: F821
    if is_rebalance_mth(t + 1):                                      # noqa: F821
        return (units_of_pp(t + 1, fund)                             # noqa: F821
                - av_pp_at(t, "BEF_DECR") * fund_target_share_mth(t + 1, fund)  # noqa: F821
                / unit_price_of(t, fund))                            # noqa: F821
    out = (charge_admin_fund_pp(t) + charge_policy_fee_pp(t) + withdrawals_pp(t)
           + charge_risk_pp(t) - surplus_credit_pp(t))
    if account_move_columns():                                       # noqa: F821
        out = out - account_move_pp(t, "av", "end")                  # noqa: F821
    rolled = (units_of_pp(t, fund)
              + fund_new_money_pp(t, fund) / unit_price_open_of(t, fund)
              - fund_weight(t, fund) * out / unit_price_of(t, fund))
    return units_of_pp(t + 1, fund) - rolled


def check_units_roll_fwd():
    """True when the unit count rolls forward exactly in every projected month."""
    return all(abs(check_units_roll_fwd_resid(t))
               <= param("check_tol") * max(1.0, abs(units_pp(t)))       # noqa: F821
               for t in range(t_start(), payout_t()))


def check_av_roll_fwd_resid(t):
    """The account-value roll-forward residual in month t; zero.

    ``av_pp_at(t, "BEF_DECR") - [ (av_pp(t) + prem_to_av_pp(t)) (1 + i(t))
    - charges - withdrawal + surplus credit ]``, the credit where it is not 0.

    The companion to :func:`check_units_roll_fwd_resid`, and not redundant with it: this
    one **carries the price**, so it fails if the month's return is applied at the wrong
    point in the order — to the fund before the premium is credited, or after the charges
    are taken instead of before.  An implementation can pass either identity alone.

    Where the core's ``account_move_columns()`` names an entry, the movements of the month
    enter: ``start`` beside the *Anlagebeitrag*, bearing the return, ``end`` beside the
    *Teilentnahme*.

    Where :func:`fund_multi`, the return is that of each fund on its value and its new
    money, :func:`fund_return_pp`, summed over the funds.
    """
    if fund_multi():
        rolled = (av_pp(t) + prem_to_av_pp(t)
                  + sum(fund_return_pp(t, fund)
                        for fund, _share in fund_alloc_shares())     # noqa: F821
                  - charge_admin_fund_pp(t) - charge_policy_fee_pp(t)
                  - withdrawals_pp(t) - charge_risk_pp(t))
        if account_move_columns():                                   # noqa: F821
            rolled = (rolled + account_move_pp(t, "av", "start")     # noqa: F821
                      + account_move_pp(t, "av", "end"))             # noqa: F821
    elif account_move_columns():                                     # noqa: F821
        rolled = ((av_pp(t) + prem_to_av_pp(t) + account_move_pp(t, "av", "start"))  # noqa: F821
                  * (1.0 + fund_return_net_mth(t))
                  - charge_admin_fund_pp(t) - charge_policy_fee_pp(t)
                  - withdrawals_pp(t) + account_move_pp(t, "av", "end")  # noqa: F821
                  - charge_risk_pp(t))
    else:
        rolled = ((av_pp(t) + prem_to_av_pp(t)) * (1.0 + fund_return_net_mth(t))
                  - charge_admin_fund_pp(t) - charge_policy_fee_pp(t)
                  - withdrawals_pp(t) - charge_risk_pp(t))
    credit = surplus_credit_pp(t)
    if credit != 0.0:
        rolled = rolled + credit
    return av_pp_at(t, "BEF_DECR") - rolled


def check_av_roll_fwd():
    """True when the *Fondsguthaben* rolls forward exactly in every projected month."""
    return all(abs(check_av_roll_fwd_resid(t))
               <= param("check_tol") * max(1.0, abs(av_pp_at(t, "BEF_DECR")))       # noqa: F821
               for t in range(t_start(), payout_t()))


def check_benefit_funding_resid(t):
    """The unit / non-unit funding residual in month t; zero.

    ``claims_death + claims_lapse + claims_maturity + withdrawals + stornoabzug
    - (av_releases + death_strain)``.

    Everything this contract pays before *Rentenbeginn* comes from one of exactly two
    places: the policyholder's own *Fondsguthaben*, or the insurer's pocket.  This
    identity says so arithmetically, and it is the check that catches the product's
    first-order failure mode — booking the whole account value as an insurer outgo, which
    would leave every column in the frame looking reasonable and the liability overstated
    by the entire fund.

    Where the core's ``exit_other_columns()`` names an exit, its payment stands beside the
    benefits, funded by the fund it releases, inside :func:`av_releases`, and by the
    insurer's :func:`exit_other_strain`.

    At *Rentenbeginn* the fund released pays the capital, :func:`claims` ``"MATURITY"``, and
    the *Fondsguthaben* annuitised, :func:`av_annuitised`, both counted here; the capital
    paid from a final surplus allotment, :func:`ret_alloc_strain`, stands in ``claims``
    ``"MATURITY"`` and is added to ``funded`` where it is not 0, as is the pro rata entitlement
    on a death or surrender, :func:`ret_alloc_exit_strain` (in ``claims`` ``"DEATH"`` and
    ``"LAPSE"``), and the bonus reserve paid on a death or surrender before *Rentenbeginn*,
    :func:`bonus_capital_exit_strain`; in the payout
    the annuity and the refund (``claims_annuity``, ``claims_death``) are funded by the
    insurer out of the capital annuitised, :func:`payout_outgo`.
    """
    if exit_other_columns():                                         # noqa: F821
        paid = (claims(t, "DEATH") + claims(t, "LAPSE") + claims(t, "MATURITY")
                + withdrawals(t) + stornoabzug(t) + exit_other_paid(t))
        funded = av_releases(t) + death_strain(t) + exit_other_strain(t)
    else:
        paid = (claims(t, "DEATH") + claims(t, "LAPSE") + claims(t, "MATURITY")
                + withdrawals(t) + stornoabzug(t))
        funded = av_releases(t) + death_strain(t)
    alloc = ret_alloc_strain(t)
    if alloc != 0.0:
        funded = funded + alloc
    exit_strain = ret_alloc_exit_strain(t)
    if exit_strain != 0.0:
        funded = funded + exit_strain
    bonus_exit = bonus_capital_exit_strain(t)
    if bonus_exit != 0.0:
        funded = funded + bonus_exit
    annuitised = av_annuitised(t)
    if annuitised != 0.0:
        paid = paid + annuitised
    if t >= payout_t():
        paid = paid + annuity_payments(t)
        funded = funded + payout_outgo(t)
    return paid - funded


def check_benefit_funding():
    """True when every benefit is funded from the fund or the insurer, in every month."""
    return all(abs(check_benefit_funding_resid(t))
               <= param("check_tol") * max(1.0, abs(av_releases(t)) + abs(payout_outgo(t)))  # noqa: F821
               for t in range(t_start(), proj_len()))


def check_pols_roll_fwd_resid(t):
    """The in-force roll-forward residual in month t; zero.

    ``pols_if(t) - (pols_death(t) + pols_lapse(t) + pols_maturity(t) + pols_if(t+1))``.
    Everyone who starts a month either dies, surrenders, reaches *Rentenbeginn* or is
    still there at the start of the next one, :func:`pols_next`.  Summed over the
    *Aufschubzeit* it is the closure identity — the three exits account for the whole
    opening cohort — and at ``t = payout_t() - 1`` it is what the ``lapse_rate_mth(payout_t()
    - 1) = 0`` convention closes; in the payout the annuitants die or live on.  Where the
    core's ``exit_other_columns()`` names an exit, the further exits of the month are a
    fourth exit.
    """
    if exit_other_columns():                                         # noqa: F821
        return pols_if(t) - (pols_death(t) + pols_lapse(t)
                             + pols_exit_other(t)                    # noqa: F821
                             + pols_maturity(t) + pols_next(t))
    return pols_if(t) - (pols_death(t) + pols_lapse(t) + pols_maturity(t)
                         + pols_next(t))


def check_pols_roll_fwd():
    """True when the in-force count rolls forward exactly in every projected month."""
    return all(abs(check_pols_roll_fwd_resid(t))
               <= roll_fwd_tol() * max(pols_if_init(), 1.0)          # noqa: F821
               for t in range(t_start(), proj_len()))


def check_acq_charge_resid(t):
    """The acquisition-charge ledger residual at the end of month t; zero.

    ``cum_charge_acq_pp(t)`` against an expectation **counted rather than accumulated**:
    the number of instalment dates elapsed, times the instalment, plus the
    *Zuzahlungskosten* on any *Zuzahlung* already received.  Because the count is closed
    form and the ledger is a recursion, the two disagree if the window runs one month too
    long, if a shortened premium term is still spread over sixty months, or if an
    instalment is charged in a month with no premium.

    At ``t = proj_len() - 1`` on a new-business cell it says that the whole acquisition
    charge has been collected and no more: ``charge_acq_bsum_once x beitragssumme()``
    exactly, which on the anchor is 1 800,00 EUR.

    The instalment dates are counted in the rhythm of :func:`prem_due`, from the first
    projected month whose policy months are a multiple of ``prem_cycle()``, ``first``, each
    where the premium flows, :func:`prem_flows`, the core's state of the month: an agreed
    *Beitragsfreistellung*, a pause, a deferral or arrears stop the count where they stop the
    premium, and the waiver, in which the rider pays it, does not; on a single-premium
    contract the one charge of the *Einmalbeitrag* on new business alone.
    """
    if prem_form() == "single":
        elapsed = 1 if t >= t_start() and is_new_business() else 0  # noqa: F821
    else:
        hi = min(t, acq_window_months() - 1)
        first = t_start() + (-duration_mth(t_start())) % prem_cycle()  # noqa: F821
        elapsed = sum(1 for m in range(first, hi + 1, prem_cycle())  # noqa: F821
                      if prem_flows(m))
    instalment = (zillmer_amount("res") / acq_instalments()
                  if acq_instalments() else 0.0)
    topups = topup_amount() if event_in_effect(topup_m(), t) else 0.0  # noqa: F821
    return cum_charge_acq_pp(t) - (elapsed * instalment
                                   + charge_acq_sp_once() * topups)


def check_acq_charge():
    """True when the acquisition-charge ledger matches its counted expectation everywhere."""
    return all(abs(check_acq_charge_resid(t))
               <= param("check_tol") * max(1.0, zillmer_amount("res"))       # noqa: F821
               for t in range(t_start(), payout_t()))


# ----------------------------------------  result tables

def av_conv(t):
    """The conventional pot of the account at the start of month t, in force:
    ``pot_pp(t, "av_conv") x pols_if(t)``; 0.0 from :func:`payout_t` on.

    A result column of the schema of the result tables, of this product class alone; zero
    in every month on the neutral values, where the core's ``conv_alloc_share()`` is 0 and
    no reallocation moves the pot.
    """
    if t >= payout_t():
        return 0.0
    return pot_pp(t, "av_conv") * pols_if(t)


def av_guard(t):
    """The pot of the account in the *Wertsicherungsfonds*, the protected fund of the dynamic
    hybrid, at the start of month t, in force: ``pot_pp(t, "av_guard") x pols_if(t)``; 0.0
    from :func:`payout_t` on.

    A result column of the schema of the result tables, of this product class alone; zero
    in every month on the neutral values, where the core's ``pot_shift_columns()`` and
    ``glide_shift_columns()`` name no reallocation.
    """
    if t >= payout_t():
        return 0.0
    return pot_pp(t, "av_guard") * pols_if(t)


def guar_value(t):
    """The level of the guarantee (*Garantiestand*) at the start of month t, in force: the
    core's ledger ``guar_value_pp(t) x pols_if(t)``; 0.0 from :func:`payout_t` on.

    A result column of the schema of the result tables, of this product class alone; zero
    in every month on the neutral values, where no guarantee is booked.
    """
    if t >= payout_t():
        return 0.0
    return guar_value_pp(t) * pols_if(t)                             # noqa: F821


def guar_shortfall(t):
    """The amount by which the account lies below the present value of the guarantee at month t; 0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.
    """
    return 0.0


def surplus_credit(t):
    """The surplus credited to the account in month t, :func:`surplus_credit_pp` times the
    in-force policies ``pols_if(t)``; 0 where no surplus is credited.

    A result column of the schema of the result tables, of this product class alone: zero
    in every month on the core's neutral rates of the risk and the cost surplus.
    """
    credit = surplus_credit_pp(t)
    if credit != 0.0:
        return credit * pols_if(t)
    return 0.0


def kickback_pp(t):
    """The refund of the fund companies (*Rückvergütung*) per policy in month t: the yearly
    rate ``kickback_ann`` of the *Fondsguthaben* at ``"BEF_CHARGE"`` over twelve months, 0.0
    from :func:`payout_t` on.

    The base is the balance of the funds that have rows in *fund_table.csv*, before the
    month's charges. With :func:`fund_multi` it is the sum of :func:`fund_value_pp_at` over the
    funds of :func:`fund_alloc_shares` where :func:`fund_has_table` holds; otherwise
    :func:`av_pp_at` at the same point where the point's fund has rows. The neutral
    ``composite`` has no rows, so its base is 0.0 and no refund is read there. The refund is
    the insurer's own income: no units are cancelled for it, and the insurer keeps it whole;
    passing it on to the policyholder would be a rule of the surplus participation, which
    this model does not have.

    Override reason: the fund companies refund part of the running costs of a fund to the
    insurer, products/fondsgebundene_rentenversicherung/technical-notes.md
    """
    if t >= payout_t():                                              # noqa: F821
        return 0.0
    if fund_multi():                                                 # noqa: F821
        base = 0.0
        for fund, _share in fund_alloc_shares():                     # noqa: F821
            if fund_has_table(fund):                                 # noqa: F821
                base = base + fund_value_pp_at(t, fund, "BEF_CHARGE")  # noqa: F821
    elif fund_has_table(fund_id()):                                  # noqa: F821
        base = av_pp_at(t, "BEF_CHARGE")                             # noqa: F821
    else:
        base = 0.0
    if base == 0.0:
        return 0.0
    return float(param("kickback_ann")) / 12.0 * base                # noqa: F821


def kickback_cf(t):
    """The refunds of the fund companies (*Rückvergütung*) of month t: :func:`kickback_pp`
    times the in-force policies ``pols_if(t)``; 0.0 where no refund is earned, the neutral
    ``composite`` among them.

    A result column of the schema of the result tables, of this product class alone. It is
    an income of the insurer outside the unit fund, so :func:`net_cf` adds it where it is not
    0.0, and :func:`check_net_cf_resid` rebuilds it in the same way.
    """
    rebate = kickback_pp(t)                                          # noqa: F821
    if rebate != 0.0:
        return rebate * pols_if(t)                                   # noqa: F821
    return 0.0


def guarantee_fee(t):
    """The guarantee fee charged in month t, :func:`guarantee_fee_pp` times the in-force
    policies ``pols_if(t)``; 0.0 where no fee is charged.

    A result column of the schema of the result tables, of this product class alone. It
    shows the fee of the month on the in-force book and is **not** a sum term: the fee is
    already part of :func:`charge_admin_fund`, the charge that enters :func:`net_cf`, so
    adding this column to a sum would count it twice.
    """
    fee = guarantee_fee_pp(t)
    if fee != 0.0:
        return fee * pols_if(t)
    return 0.0


def annuity_rf_guar_pp(t):
    """The annuity per policy by the guaranteed annuity factor at month t, a state of the
    conversion; 0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.  ``result_cf()`` publishes it under the
    schema's label ``annuity_guar_pp``; the cell has ``rf`` in its name, for the
    *Rentenfaktor*, because ``annuity_guar_pp`` is also the model point's column, a
    guaranteed annuity a contract may state, which no formula reads.
    """
    return 0.0


def annuity_curr_pp(t):
    """The annuity per policy by the current annuity factor at month t, a state of the conversion;
    0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.
    """
    return 0.0


def result_cf_columns():
    """The columns of :func:`result_cf`, ``(label, cell)`` pairs in their order.

    The frame is the table of cash flows, indexed by policy month t.

    ``pols_if`` is the start-of-month count and is the weight applied to every cash flow
    on the same row, so dividing a flow by it recovers the per-policy amount.  The frame
    is ``range(t_start(), proj_len())`` — ``t = t_start() ... proj_len() - 1`` — and
    stops there: the end of the last month is *Rentenbeginn*.

    The columns fall into three groups and the grouping is the point.  ``premiums`` and
    ``prem_to_av`` are the money coming in and the part of it that goes straight into the
    unit fund.  The six ``charge_*`` columns plus ``stornoabzug`` are what the insurer
    keeps.  ``claims_*``, ``withdrawals`` and ``av_releases`` are the unit fund paying
    itself out, and are **excluded from** ``net_cf`` — only ``death_strain``, the net
    amount at risk the insurer funds, crosses over.  ``expenses`` and ``commissions`` are
    two columns and not one: ``expenses`` excludes commission on every delib model that
    has a commission to publish.  ``liability_cf`` is ``net_cf`` outgo positive, published
    so the sign convention is verifiable in the frame.

    Behind the statement stand the result columns of the schema build, ``res_tariff``, ``zzr``,
    ``claims_rider``, ``claims_annuity``, ``fees_event``, ``av_conv``, ``av_guard``,
    ``guar_value``, ``guar_shortfall``, ``surplus_credit``, ``annuity_guar_pp`` and
    ``annuity_curr_pp``: each is zero in every month, since no formula computes it yet, and
    none enters ``net_cf`` or a check, but ``claims_rider``, the riders' benefits, which
    ``net_cf`` and ``check_net_cf_resid`` subtract where it is not 0, and ``surplus_credit``,
    which the use ``fonds`` computes. ``kickback_cf``, the fund companies' refunds, is computed
    by :func:`kickback_pp` where the fund has rows in *fund_table.csv*, and ``net_cf`` adds it.  ``guarantee_fee`` is the
    *Garantiegebühr* of the month on the in-force book where :func:`guarantee_fee_ann` is
    above 0; it is already taken inside ``charge_admin_fund``, which enters ``net_cf``, and
    it enters no sum of its own.

    Override reason: the statement carries the premium split into the unit fund, the
    charges, the *Stornoabzug*, the unit-fund outgo and the death strain,
    products/fondsgebundene_rentenversicherung/technical-notes.md:853-855
    """
    return (
        ("pols_if", pols_if),                                        # noqa: F821
        ("premiums", premiums),                                      # noqa: F821
        ("prem_to_av", prem_to_av),                                  # noqa: F821
        ("charge_acq", charge_acq),                                  # noqa: F821
        ("charge_admin_prem", charge_admin_prem),                    # noqa: F821
        ("charge_admin_fund", charge_admin_fund),                    # noqa: F821
        ("charge_policy_fee", charge_policy_fee),                    # noqa: F821
        ("charge_risk", charge_risk),                                # noqa: F821
        ("stornoabzug", stornoabzug),                                # noqa: F821
        ("withdrawals", withdrawals),                                # noqa: F821
        ("claims_death", lambda t: claims(t, "DEATH")),              # noqa: F821
        ("claims_lapse", lambda t: claims(t, "LAPSE")),              # noqa: F821
        ("claims_maturity", lambda t: claims(t, "MATURITY")),        # noqa: F821
        ("av_releases", av_releases),                                # noqa: F821
        ("death_strain", death_strain),                              # noqa: F821
        ("expenses", expenses),                                      # noqa: F821
        ("commissions", commissions),                                # noqa: F821
        ("net_cf", net_cf),                                          # noqa: F821
        ("liability_cf", liability_cf),                              # noqa: F821
        ("res_tariff", res_tariff),                                  # noqa: F821
        ("zzr", zzr),                                                # noqa: F821
        ("claims_rider", claims_rider),                              # noqa: F821
        ("claims_annuity", annuity_payments),                        # noqa: F821
        ("fees_event", fees_event),                                  # noqa: F821
        ("av_conv", av_conv),                                        # noqa: F821
        ("av_guard", av_guard),                                      # noqa: F821
        ("guar_value", guar_value),                                  # noqa: F821
        ("guar_shortfall", guar_shortfall),                          # noqa: F821
        ("surplus_credit", surplus_credit),                          # noqa: F821
        ("kickback_cf", kickback_cf),                                # noqa: F821
        ("guarantee_fee", guarantee_fee),                            # noqa: F821
        ("annuity_guar_pp", annuity_rf_guar_pp),                     # noqa: F821
        ("annuity_curr_pp", annuity_curr_pp),                        # noqa: F821
    )


def result_fund():
    """Result table of the unit fund and the decrements, indexed by policy month t.

    The per-policy view the cash flow table weights: the *Anteilspreis*, the unit count,
    the four within-month *Fondsguthaben* balances, the *Beitragsrückgewähr* base, the net
    amount at risk, and the three decrement rates.  This is roughly what a German
    *Standmitteilung* reports, which is not a coincidence — the statement's line items are
    this model's state vector.
    """
    ts = list(range(t_start(), payout_t()))
    return pd.DataFrame(                                             # noqa: F821
        {
            "unit_price": [unit_price(t) for t in ts],
            "units_pp": [units_pp(t) for t in ts],
            "av_pp": [av_pp(t) for t in ts],
            "av_pp_bef_charge": [av_pp_at(t, "BEF_CHARGE") for t in ts],
            "av_pp_aft_charge": [av_pp_at(t, "AFT_CHARGE") for t in ts],
            "av_pp_aft_wd": [av_pp_at(t, "AFT_WD") for t in ts],
            "av_pp_bef_decr": [av_pp_at(t, "BEF_DECR") for t in ts],
            "prem_cum_end_pp": [prem_cum_end_pp(t) for t in ts],
            "db_floor_pp": [db_floor_pp(t) for t in ts],
            "nar_pp": [nar_pp(t) for t in ts],
            "mort_rate_mth": [mort_rate_mth(t) for t in ts],
            "mort_rate_tariff_mth": [mort_rate_tariff_mth(t) for t in ts],
            "lapse_rate_mth": [lapse_rate_mth(t) for t in ts],
        },
        index=pd.Index(ts, name="t"),                                # noqa: F821
    )


# ---------------------------------------------------------------------------
# References

data = ("Interface", ("..", "Data"), "auto")

tables = ("Interface", ("..", "CoreTables"), "auto")

point_id = 1

pd = ("Module", "pandas")
