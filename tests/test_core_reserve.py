"""The tariff's reserve (``docs/core.md``, "The reserve and the Zinszusatzreserve").

- The hooks are neutral in the core: on every shipped point of a product that gives its
  reserve no flow, every hook of the reserve is 0.0 in every month of the frame, the reserve
  has no flow, and the reserve per policy and the result column ``res_tariff`` are 0.0; on a
  model of each such product read for the test alone, none of them reads a probability, the
  interest or the count. BU's and Pflege's reserves are recursions of their own over their
  ledgers (``OWN_RECURSION``, ``tests/test_bu_reserve.py``, ``tests/test_pflege_reserve.py``).
- The core's death probability of an annual tariff, ``res_mort_tariff_mth``, is the
  tariff's annual rate on the bases of the reserve in the last month of the policy year and
  0.0 in the eleven before.
- The recursion is the prospective value of the flows: on a model of RLV read for the test
  alone, whose hooks give the reserve a premium, a payment at the start of the month, a
  death, a survival, a surrender and a capital benefit and a lapse and an election
  probability, the value per policy in every seventh month and the last of every shipped
  point, without and with the options and at two rates, is the sum over the months to the
  end of the frame of each
  month's payments, discounted by ``(1 + i) ** (-m / 12)`` and weighted by the probability
  of being in force then, both computed here from the hooks; the reserve per policy is the
  value at the interest of the purpose ``res`` without the options, and ``res_tariff`` that
  value times the policies in force on the first point.
- The *Zinszusatzreserve* (§ 5 DeckRV): on every product the *Referenzzins* is the core's
  item, 1.57 %, and its window fifteen years, 180 months; on every shipped point of a
  product whose reserve has no flow it is 0.0 and reads neither the rate nor the window. On
  the model of RLV above, with a *Referenzzins* below its interest, the *Zinszusatzreserve*
  per policy in every seventh month and the last of every shipped point is the sum of the
  flows with lapse and election, discounted at the *Referenzzins* for the 180 months from
  that month and at the interest of the reserve after them, less the same sum at the
  interest of the reserve, both computed here; with the *Referenzzins* of the run, not
  below the interest of RLV's points, it is 0.0 in every month without reading the window.
- The products whose hooks give the reserve its flows (``WIRED``): on every shipped point the
  reserve per policy at the start of each policy year is the product's own *Deckungskapital*
  (KLV ``res_pp(k, "res")``, RLV ``res_pp_at(k, "BEF_PREM")``, Sofort the guaranteed annuity,
  the refund and the survivor's annuity summed here from its own cells, ``annuity_reserve``, at
  the first month and every twentieth policy year; RV its account ``av_pp`` in the deferment
  and its guaranteed annuity in payment, Riester its guaranteed account ``dk_pp`` and its
  guaranteed annuity, Basis its whole account ``av`` per policy in force at the start of the
  year in the *Aufschubphase* and its guaranteed annuity without a refund, the guarantee
  continued to a permitted survivor alone, the Indexpolice its account ``av_pp`` in the
  accumulation and its guaranteed annuity on the guaranteed capital), but in the years before an agreed *Beitragsfreistellung* that
  succeeds, whose flows the core's reserve values as agreed; in every seventh month and the
  last it is the sum of the product's flows computed here, and ``res_tariff`` that value
  times the policies in force on the first point; the *Zinszusatzreserve* is that sum with
  the *Referenzzins* less the sum without it, with lapse, where the *Referenzzins* lies
  below the interest, and ``zzr`` it times the policies in force on the first such point,
  and 0.0 in every month where it does not (on every point of RLV). On a model read for the test alone with
  another *Referenzzins* and a generation that raises where it is read (in a product whose
  formulas read the generation, by its own cells or by its values and tables per generation,
  the generation as shipped and the core's cells of the ZZR, none of which reads it), every
  column but ``zzr`` of up to three shipped points, the reserve premium, the surrender value of the reserve
  and the product's surrender value stay as shipped, and ``zzr`` is not 0.0: the ZZR enters
  no other number and reads no generation, so that for the generations ``1942``, ``1967``
  and ``1987`` the surrender value and the reserve premium stay untouched.

- Oracle 3 on the shipped points of every product in ``WIRED``: the *Zinszusatzreserve* is
  above 0 in some month of a point exactly where its interest lies above the *Referenzzins*,
  and 0.0 in every month where it does not.

The tests read shipped points only; a hook is set on a model read for the test alone and
closed after it, and no file is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR

PRODUCTS = sorted(MODELS)
RLV = "risikolebensversicherung"
KLV = "kapitallebensversicherung"
SOFORT = "sofortrente"
RV = "klassische_rentenversicherung"
RIESTER = "riester_rente"
BASIS = "basisrente"
INDEX = "indexpolice"
# The products whose hooks give the reserve its flows (docs/core.md, "The reserve and the
# Zinszusatzreserve"); every other product keeps the core's neutral hooks.
WIRED = (KLV, RLV, SOFORT, RV, RIESTER, BASIS, INDEX)
# The products whose hooks give the reserve of the payout alone its flows, tested in their own
# files (FRV: tests/test_frv_payout.py).
PAYOUT_RESERVE = ("fondsgebundene_rentenversicherung",)
# The products whose reserve is a recursion of their own over their ledgers, beside the core's
# hooks, tested in their own files (BU: tests/test_bu_reserve.py, Pflege:
# tests/test_pflege_reserve.py).
OWN_RECURSION = ("berufsunfaehigkeit", "pflegerentenversicherung")
NEUTRAL = [product for product in PRODUCTS
           if product not in WIRED + PAYOUT_RESERVE + OWN_RECURSION]
AMOUNT_HOOKS = ("res_prem_pp", "res_payment_pp", "res_death_pp", "res_survival_pp",
                "res_surr_pp", "res_capital_pp", "res_mort_mth", "res_lapse_mth",
                "res_capital_mth")


def frame_of(item):
    """The months of a point's frame, ``t_start() .. proj_len() - 1``."""
    return range(item.t_start(), item.proj_len())


def points_of(model):
    return list(model.Data.model_point_table().index)


# The products whose tests of their own reserve and of their flows read some shipped points
# alone, each test within its time: the points of each kind of the product.
SOME_POINTS = {"klassische_rentenversicherung": (1, 2, 6, 9, 13, 14),
               "sofortrente": (1, 3, 4, 5, 6, 9, 10, 12),
               "riester_rente": (1, 2, 6, 10, 12, 13),
               "basisrente": (1, 3, 4, 6, 7, 8, 12),
               "indexpolice": (1, 7, 8, 9, 12, 13)}


def wired_points(product, model):
    """The shipped points the tests of a product in ``WIRED`` read."""
    return list(SOME_POINTS.get(product, points_of(model)))


@pytest.mark.parametrize("product", NEUTRAL)
def test_a_reserve_without_flows_is_zero(product, product_models):
    model = product_models(product)
    for point_id in points_of(model):
        item = model.Projection[point_id]
        for t in frame_of(item):
            for hook in AMOUNT_HOOKS:
                assert getattr(item, hook)(t) == 0.0, (point_id, hook, t)
        assert item.res_has_flows(False) is False
        assert item.res_has_flows(True) is False
        for t in frame_of(item):
            assert item.res_tariff_pp(t) == 0.0, (point_id, t)
            assert item.zzr_pp(t) == 0.0, (point_id, t)
            for value in (item.res_tariff(t), item.zzr(t)):
                assert value == 0.0 and type(value) is float, (point_id, t)


def _raise_t(t):
    raise AssertionError("read")


def _raise_purpose(purpose):
    raise AssertionError("read")


def _raise_values(rate, options):
    raise AssertionError("read")


def _raise_none():
    raise AssertionError("read")


# The cells a reserve without flows must not read, with a formula that raises.
UNREAD = {"res_mort_mth": _raise_t, "res_mort_tariff_mth": _raise_t, "res_lapse_mth": _raise_t, "res_capital_mth": _raise_t,
          "res_pols": _raise_t, "int_rate": _raise_purpose, "res_values": _raise_values,
          "zzr_ref_rate": _raise_none, "zzr_values": _raise_none}


@pytest.mark.parametrize("product", NEUTRAL)
def test_a_reserve_without_flows_reads_no_probability_interest_or_count(product):
    model = mx.read_model(PRODUCTS_DIR / product / MODELS[product], name="ReserveProbe")
    try:
        space = model.Projection
        for cell, formula in UNREAD.items():
            space.cells[cell].formula = formula
        for point_id in points_of(model):
            item = space[point_id]
            for t in frame_of(item):
                assert item.res_tariff(t) == 0.0, (point_id, t)
                assert item.zzr(t) == 0.0, (point_id, t)
    finally:
        model.close()


@pytest.mark.parametrize("product", [KLV, RLV])
def test_the_death_probability_is_the_annual_tariff_rate_at_the_end_of_the_year(
        product, product_models):
    model = product_models(product)
    for point_id in points_of(model):
        item = model.Projection[point_id]
        for t in frame_of(item):
            expected = item.mort_rate_tariff(t, "res") if item.is_anniv(t) else 0.0
            assert item.res_mort_tariff_mth(t) == expected, (point_id, t)


# A rule's hooks, set for the test alone on RLV: the annual tariff's death probability, a
# premium in each of the first five policy years, an annuity at the start of every month from policy year 9, a death benefit rising
# by the month, a benefit at the end of the frame, a surrender value, a lapse in every month
# and a capital election in the last month of policy year 7.

def _res_prem_pp(t):
    return 100.0 if duration_mth(t) % 12 == 0 and duration(t) < 5 else 0.0   # noqa: F821


def _res_mort_mth(t):
    return res_mort_tariff_mth(t)                                    # noqa: F821


def _res_payment_pp(t):
    return 7.0 if duration(t) >= 8 else 0.0                          # noqa: F821


def _res_death_pp(t):
    return 1000.0 + t


def _res_survival_pp(t):
    return 500.0 if t == proj_len() - 1 else 0.0                     # noqa: F821


def _res_lapse_mth(t):
    return 0.004


def _res_surr_pp(t):
    return 50.0 + 0.5 * t


def _res_capital_mth(t):
    return 0.25 if duration_mth(t) % 12 == 11 and duration(t) == 6 else 0.0   # noqa: F821


def _res_capital_pp(t):
    return 800.0


HOOKS = {"res_mort_mth": _res_mort_mth, "res_prem_pp": _res_prem_pp,
         "res_payment_pp": _res_payment_pp, "res_death_pp": _res_death_pp, "res_survival_pp": _res_survival_pp,
         "res_lapse_mth": _res_lapse_mth, "res_surr_pp": _res_surr_pp,
         "res_capital_mth": _res_capital_mth, "res_capital_pp": _res_capital_pp}


def flat(rate):
    """The discount of a payment ``m`` months ahead at one annual rate."""
    return lambda m: (1 + rate) ** (-m / 12)


def window(ref, rate, months):
    """The discount of a payment ``m`` months ahead at ``ref`` for the first ``months``
    months and at ``rate`` after them."""
    return lambda m: (1 + ref) ** (-min(m, months) / 12) * (1 + rate) ** (-max(0, m - months) / 12)


def direct_values(item, discount, options, months_read):
    """The values per policy of the reserve's flows in the months ``months_read`` of the
    frame, ``{t: value}``, summed month by month to its end: each month's payments discounted
    by ``discount(m)`` from the month they stand in, ``m`` months ahead, and weighted by the
    probability of being in force at its start."""
    months = list(frame_of(item))
    flows = []
    for t in months:
        q = item.res_mort_mth(t)
        w = item.res_lapse_mth(t) if options else 0.0
        c = item.res_capital_mth(t) if options else 0.0
        end = q * item.res_death_pp(t) + item.res_survival_pp(t) * (1 - q) * (1 - w) * (1 - c)
        if options:
            end += (1 - q) * w * item.res_surr_pp(t) + (1 - q) * (1 - w) * c * item.res_capital_pp(t)
        start = item.res_payment_pp(t) - item.res_prem_pp(t)
        flows.append((start, end, (1 - q) * (1 - w) * (1 - c)))
    values = {}
    for t in months_read:
        value, alive = 0.0, 1.0
        for m, (start, end, stay) in enumerate(flows[t - item.t_start():]):
            value += alive * (discount(m) * start + discount(m + 1) * end)
            alive *= stay
        values[t] = value
    return values


def months_read(item, stride=7):
    """The months a test sums the flows from: every ``stride``-th month of the frame, every
    seventh by default, and its last."""
    months = list(frame_of(item))
    return sorted(set(months[::stride]) | {months[-1]})


# The products whose frames are long enough that the test of their flows sums them from
# fewer months, and the months between two of them.
STRIDE = {RV: 61, SOFORT: 13, RIESTER: 61, BASIS: 61, INDEX: 61}


def test_the_reserve_is_the_prospective_value_of_its_flows():
    model = mx.read_model(PRODUCTS_DIR / RLV / MODELS[RLV], name="ReserveFlowsProbe")
    try:
        space = model.Projection
        for cell, formula in HOOKS.items():
            space.cells[cell].formula = formula
        elections = 0
        for point_id in points_of(model):
            item = space[point_id]
            rate = item.int_rate("res")
            for options in (False, True):
                for i in (rate, 0.03):
                    computed = item.res_values(i, options)
                    assert len(computed) == len(frame_of(item))
                    for t, b in direct_values(item, flat(i), options, months_read(item)).items():
                        a = computed[t - item.t_start()]
                        assert a == pytest.approx(b, rel=1e-10, abs=1e-8), (point_id, options, i, t)
            for t in frame_of(item):
                pp = item.res_values(rate, False)[t - item.t_start()]
                assert item.res_tariff_pp(t) == pp
                elections += item.res_capital_mth(t) > 0.0
            if point_id == points_of(model)[0]:
                for t in frame_of(item):
                    pp = item.res_tariff_pp(t)
                    assert item.res_tariff(t) == pp * item.pols_if(t), (point_id, t)
            assert item.res_tariff_pp(item.proj_len()) == 0.0
            assert item.res_tariff_pp(item.t_start() - 1) == 0.0
        assert elections > 0
    finally:
        model.close()


def _zzr_ref_rate_low():
    return 0.004


def test_the_zzr_reads_the_reference_rate_for_fifteen_years():
    model = mx.read_model(PRODUCTS_DIR / RLV / MODELS[RLV], name="ZzrWindowProbe")
    try:
        space = model.Projection
        for cell, formula in HOOKS.items():
            space.cells[cell].formula = formula
        space.zzr_ref_rate.formula = _zzr_ref_rate_low
        beyond = 0
        for point_id in points_of(model):
            item = space[point_id]
            rate = item.int_rate("res")
            assert item.zzr_int_rate() == 0.004 < rate
            assert item.zzr_window_mth() == 180
            months = months_read(item)
            with_window = direct_values(item, window(0.004, rate, 180), True, months)
            comparison = direct_values(item, flat(rate), True, months)
            for t in months:
                expected = with_window[t] - comparison[t]
                assert item.zzr_pp(t) == pytest.approx(expected, rel=1e-9, abs=1e-8), (point_id, t)
                assert item.zzr_values()[t - item.t_start()] == pytest.approx(
                    with_window[t], rel=1e-10, abs=1e-8), (point_id, t)
                beyond += item.proj_len() - t > 180
            assert item.zzr_pp(item.proj_len()) == 0.0
        assert beyond > 0
    finally:
        model.close()


def test_no_zzr_where_the_reference_rate_is_not_below_the_interest():
    model = mx.read_model(PRODUCTS_DIR / RLV / MODELS[RLV], name="ZzrAboveProbe")
    try:
        space = model.Projection
        for cell, formula in HOOKS.items():
            space.cells[cell].formula = formula
        space.zzr_values.formula = _raise_none
        for point_id in points_of(model):
            item = space[point_id]
            assert item.zzr_ref_rate() == 0.0157
            assert item.zzr_int_rate() == item.int_rate("res") <= 0.0157
            assert item.res_has_flows(True)
            for t in frame_of(item):
                assert item.zzr_pp(t) == 0.0 and item.zzr(t) == 0.0, (point_id, t)
    finally:
        model.close()


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_reference_rate_and_the_years_are_items_of_the_core(product, product_models):
    model = product_models(product)
    item = model.Projection[points_of(model)[0]]
    assert item.zzr_ref_rate() == 0.0157 and type(item.zzr_ref_rate()) is float
    assert item.zzr_years() == 15 and type(item.zzr_years()) is int
    assert item.zzr_window_mth() == 180


# The products whose hooks give the reserve its flows, the cell of their own reserve per
# policy at the start of policy year k, and whether an agreed Beitragsfreistellung that
# succeeds leaves the years before it out of the comparison.
def annuity_reserve(item, t, inst_of=None, survivor_of=None, refund_of=None,
                    guarantee_share=1.0):
    """The reserve per annuitant at the start of month t of a product whose reserve is the
    guaranteed annuity, summed here month by month from the product's own cells: each
    guaranteed instalment (``payout_guar_inst_pp``) certain inside the *Rentengarantiezeit*
    for the policies in payment and weighted by the first-order probability of living
    outside it, the refund (``refund_pp``) of each month's deaths at its end and the
    survivor's guaranteed instalments (``survivor_guar_inst_pp``) after a death in payment,
    each weighted by the second life's first-order probability of living from the
    valuation date (``prob_alive2_basis``), discounted at the interest of the purpose
    ``res`` on the month grid.  The death rate is the core's monthly rate of the annuity role
    on the accesses of the purpose ``res``.  ``inst_of`` and ``survivor_of`` give another
    guaranteed instalment of the annuity and of the survivor's annuity, by month,
    ``refund_of`` another refund, and ``guarantee_share`` the share of the deaths in payment
    whose guarantee runs on (Basis: to a permitted survivor alone)."""
    inst_of = item.payout_guar_inst_pp if inst_of is None else inst_of
    survivor_of = item.survivor_guar_inst_pp if survivor_of is None else survivor_of
    refund_of = item.refund_pp if refund_of is None else refund_of
    v = (1.0 + item.int_rate("res")) ** (-1.0 / 12)
    advance = item.annuity_timing() == "advance"
    access = (item.annuity_mort_access_basis("M", "res"), item.annuity_mort_access_basis("F", "res"))
    end, start = item.guarantee_end_mth(), item.annuity_start_mth()
    runs_on = item.guarantee_runs_on_death()
    value, alive, alive_start = 0.0, 1.0, None
    for m in range(t, item.proj_len()):
        d = item.duration_mth(m)
        in_payment = d >= start
        if in_payment and alive_start is None:
            alive_start = alive
        q = (1.0 if item.issue_age() + d // 12 >= item.annuity_omega_age()
             else item.annuity_mort_rate_mth_of(d, *access))
        certain = in_payment and runs_on and d < end
        inst = inst_of(m)
        living = alive if advance else alive * (1.0 - q)
        paid = living
        if certain:
            paid = (alive_start if guarantee_share == 1.0
                    else living + guarantee_share * (alive_start - living))
        value += v ** (m - t + (0 if advance else 1)) * inst * paid
        value += v ** (m - t + 1) * alive * q * refund_of(m)
        survivor = survivor_of(m)
        if survivor and in_payment and not certain:
            died = alive_start - alive
            alive2 = item.prob_alive2_basis(m if advance else m + 1, "res")
            value += v ** (m - t + (0 if advance else 1)) * survivor * died * alive2
        alive *= 1.0 - q
    return value


# The products whose hooks give the reserve its flows and their own reserve per policy at
# the start of the policy year that month t opens, computed from the product's own cells.
OWN_RESERVE = {KLV: lambda item, t: item.res_pp(item.duration(t), "res"),
               RLV: lambda item, t: item.res_pp_at(item.duration(t), "BEF_PREM"),
               SOFORT: annuity_reserve,
               RV: lambda item, t: (item.av_pp(item.duration(t)) if item.in_deferment(t)
                                    else annuity_reserve(item, t, item.res_guar_inst_pp,
                                                         item.res_survivor_inst_pp,
                                                         item.annuity_refund_pp)),
               RIESTER: lambda item, t: (item.dk_pp(item.proj_year(t)) if item.is_accum(t)
                                         else annuity_reserve(item, t, item.res_guar_inst_pp,
                                                              item.res_survivor_inst_pp,
                                                              item.annuity_refund_pp)),
               BASIS: lambda item, t: (
                   item.av(item.proj_year(t)) / item.pols_if(12 * item.proj_year(t))
                   if item.in_deferment(t)
                   else annuity_reserve(item, t, item.res_guar_inst_pp,
                                        item.res_survivor_inst_pp, lambda m: 0.0,
                                        item.param("elig_surv_prob"))),
               INDEX: lambda item, t: (item.av_pp(item.duration(t)) if t < item.payout_t()
                                       else annuity_reserve(item, t, item.res_guar_inst_pp,
                                                            item.res_survivor_inst_pp,
                                                            item.annuity_refund_pp))}
# The products whose own reserve the test sums month by month, and the months between two
# months it compares.
SUMMED = {SOFORT: 336, RV: 120, RIESTER: 120, BASIS: 120, INDEX: 120}
# Whether a shipped point of the product states a Rechnungszins above the Referenzzins.
SHIPS_A_ZZR = {KLV: True, RLV: False, SOFORT: True, RV: True, RIESTER: False, BASIS: True, INDEX: False}


def agreed_paid_up_from(item):
    """The first policy year in which the point is paid-up by its agreed election, or None;
    None in a product whose reserve of the paid-up years is its account."""
    if item.pup_start_mth() < 0 or "is_paid_up" not in item.cells:
        return None
    return next((k for k in range(item.k_start(), item.proj_len_y())
                 if item.is_prem_paid_up(12 * k) and item.is_paid_up(k)), None)


@pytest.mark.parametrize("product", WIRED)
def test_the_reserve_is_the_product_s_own_deckungskapital(product, product_models):
    model = product_models(product)
    compared = 0
    for point_id in wired_points(product, model):
        item = model.Projection[point_id]
        assert item.res_has_flows(False)
        paid_up = agreed_paid_up_from(item)
        for t in frame_of(item):
            if item.duration_mth(t) % 12 or (paid_up is not None and item.duration(t) < paid_up):
                continue
            if product in SUMMED and (t - item.t_start()) % SUMMED[product]:
                continue
            own = OWN_RESERVE[product](item, t)
            assert item.res_tariff_pp(t) == pytest.approx(own, rel=1e-9, abs=1e-6), (point_id, t)
            compared += 1
    assert compared > 0


@pytest.mark.parametrize("product", WIRED)
def test_the_reserve_and_the_zzr_are_the_values_of_the_product_s_flows(product, product_models):
    model = product_models(product)
    with_zzr = 0
    for point_id in wired_points(product, model):
        item = model.Projection[point_id]
        rate = item.int_rate("res")
        months = months_read(item, STRIDE.get(product, 7))
        values = item.res_values(rate, False)
        for t, expected in direct_values(item, flat(rate), False, months).items():
            assert values[t - item.t_start()] == pytest.approx(expected, rel=1e-9, abs=1e-6), (point_id, t)
            own = item.res_account_pp(t) if item.res_by_account(t) else values[t - item.t_start()]
            assert item.res_tariff_pp(t) == own, (point_id, t)
            if point_id == points_of(model)[0]:
                assert item.res_tariff(t) == item.res_tariff_pp(t) * item.res_pols(t), (point_id, t)
        if not item.zzr_ref_rate() < rate:
            assert all(item.zzr(t) == 0.0 for t in frame_of(item)), point_id
            continue
        ref = item.zzr_ref_rate()
        window_values = direct_values(item, window(ref, rate, 180), True, months)
        comparison = direct_values(item, flat(rate), True, months)
        for t in months:
            expected = window_values[t] - comparison[t]
            assert item.zzr_pp(t) == pytest.approx(expected, rel=1e-9, abs=1e-6), (point_id, t)
            if with_zzr == 0:
                assert item.zzr(t) == item.zzr_pp(t) * item.res_pols(t), (point_id, t)
        with_zzr += 1
    assert (with_zzr > 0) is SHIPS_A_ZZR[product]


def some_points(model):
    """The points a test runs a second time: the first, the first with a *Referenzzins*
    below its interest and the first with an agreed *Beitragsfreistellung*, where there is
    one."""
    items = [(point_id, model.Projection[point_id]) for point_id in points_of(model)]
    chosen = [items[0][0]]
    for test in (lambda item: item.zzr_ref_rate() < item.int_rate("res"),
                 lambda item: item.pup_start_mth() >= 0):
        chosen += [point_id for point_id, item in items if test(item)][:1]
    return sorted(set(chosen))


def _zzr_ref_rate_nil():
    return 0.0


def reads_the_generation(model, source):
    """Whether the product's formulas read the point's generation: its own ``Projection``
    names it, or reads a table by generation (``table_generation``), or a row of its
    ``param_keyed.csv`` or ``param_table_keys.csv`` names a generation, which the core's
    ``param`` and ``table_access_of`` then read (the rules of phase B with values per
    generation)."""
    if "tariff_generation()" in source or "table_generation(" in source:
        return True
    data = model.Data
    return (any(generation != "-" for rows in data.param_keyed().values()
                for _tariff, generation in rows)
            or any(generation != "-" for rows in data.param_table_keys().values()
                   for generation, _sex, _smoker in rows))


@pytest.mark.parametrize("product", WIRED)
def test_the_zzr_leaves_surrender_value_reserve_premium_and_generation_alone(
        product, product_models):
    """With another Referenzzins and a generation no cell may read, every column but ``zzr``,
    the surrender value and the reserve premium of three shipped points stay as shipped: what the ZZR computes
    enters none of them, for the generations 1942, 1967 and 1987 as for every other. A product
    whose formulas read the generation (``reads_the_generation``: KLV's and Basis' own rules of
    phase B, and the values and tables per generation of RLV, Sofort, RV, Riester and the
    Indexpolice) keeps it; there the cells of the ZZR are the core's, and none of them reads
    the generation."""
    shipped = product_models(product)
    model = mx.read_model(PRODUCTS_DIR / product / MODELS[product], name="ZzrAloneProbe")
    try:
        space = model.Projection
        space.zzr_ref_rate.formula = _zzr_ref_rate_nil
        source = (PRODUCTS_DIR / product / MODELS[product] / "Projection"
                  / "__init__.py").read_text(encoding="utf-8")
        if reads_the_generation(shipped, source):
            zzr_cells = [name for name in model.CoreProjection.cells if name.startswith("zzr")]
            assert zzr_cells
            for name in zzr_cells:
                assert shipped.Projection.cells[name]._is_derived(), name
                assert "tariff_generation" not in model.CoreProjection.cells[name].formula.source
        else:
            space.tariff_generation.formula = _raise_none
        for point_id in some_points(shipped):
            item, base = space[point_id], shipped.Projection[point_id]
            frame, base_frame = item.result_cf(), base.result_cf()
            assert list(frame.columns) == list(base_frame.columns)
            others = [c for c in frame.columns if c != "zzr"]
            assert frame[others].equals(base_frame[others]), point_id
            assert (frame["zzr"] != 0.0).any(), point_id
            for t in frame_of(item):
                assert item.res_prem_pp(t) == base.res_prem_pp(t), (point_id, t)
                assert item.res_surr_pp(t) == base.res_surr_pp(t), (point_id, t)
                assert item.benefit_lapse_pp(t) == base.benefit_lapse_pp(t), (point_id, t)
    finally:
        model.close()


@pytest.mark.parametrize("product", WIRED)
def test_the_zzr_is_above_zero_exactly_where_the_interest_lies_above_the_referenzzins(
        product, product_models):
    """Oracle 3 on the shipped points: a point's *Zinszusatzreserve* is above 0 in some month
    exactly where its interest of the reserve lies above the *Referenzzins*, and 0.0 in every
    month where it does not."""
    model = product_models(product)
    for point_id in wired_points(product, model):
        item = model.Projection[point_id]
        above = item.zzr_ref_rate() < item.int_rate("res")
        values = [item.zzr(t) for t in frame_of(item)]
        if above:
            assert any(value > 0.0 for value in values), point_id
        else:
            assert all(value == 0.0 for value in values), point_id
