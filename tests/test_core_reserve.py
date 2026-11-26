"""The tariff's reserve (``docs/core.md``, "The reserve and the Zinszusatzreserve").

- The hooks are neutral in the core: on every shipped point of a product that gives its
  reserve no flow, every hook of the reserve is 0.0 in every month of the frame, the reserve
  has no flow, and the reserve per policy and the result column ``res_tariff`` are 0.0; on a
  model of each such product read for the test alone, none of them reads a probability, the
  interest or the count.
- The core's death probability of an annual tariff, ``res_mort_tariff_mth``, is the
  tariff's annual rate on the bases of the reserve in the last month of the policy year and
  0.0 in the eleven before.
- The recursion is the prospective value of the flows: on a model of RLV read for the test
  alone, whose hooks give the reserve a premium, a payment at the start of the month, a
  death, a survival, a surrender and a capital benefit and a lapse and an election
  probability, the value per policy in every fifth month and the last of every shipped
  point, without and with the options and at two rates, is the sum over the months to the
  end of the frame of each
  month's payments, discounted by ``(1 + i) ** (-m / 12)`` and weighted by the probability
  of being in force then, both computed here from the hooks; the reserve per policy is the
  value at the interest of the purpose ``res`` without the options, and ``res_tariff`` that
  value times the policies in force.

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
# The products whose hooks give the reserve its flows (docs/core.md, "The reserve and the
# Zinszusatzreserve"); every other product keeps the core's neutral hooks.
WIRED = ()
NEUTRAL = [product for product in PRODUCTS if product not in WIRED]
AMOUNT_HOOKS = ("res_prem_pp", "res_payment_pp", "res_death_pp", "res_survival_pp",
                "res_surr_pp", "res_capital_pp", "res_mort_mth", "res_lapse_mth",
                "res_capital_mth")


def frame_of(item):
    """The months of a point's frame, ``t_start() .. proj_len() - 1``."""
    return range(item.t_start(), item.proj_len())


def points_of(model):
    return list(model.Data.model_point_table().index)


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
            value = item.res_tariff(t)
            assert value == 0.0 and type(value) is float, (point_id, t)


def _raise_t(t):
    raise AssertionError("read")


def _raise_purpose(purpose):
    raise AssertionError("read")


def _raise_values(rate, options):
    raise AssertionError("read")


# The cells a reserve without flows must not read, with a formula that raises.
UNREAD = {"res_mort_mth": _raise_t, "res_mort_tariff_mth": _raise_t, "res_lapse_mth": _raise_t, "res_capital_mth": _raise_t,
          "res_pols": _raise_t, "int_rate": _raise_purpose, "res_values": _raise_values}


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


HOOKS = {"res_mort_mth": _res_mort_mth, "res_prem_pp": _res_prem_pp, "res_payment_pp": _res_payment_pp,
         "res_death_pp": _res_death_pp, "res_survival_pp": _res_survival_pp,
         "res_lapse_mth": _res_lapse_mth, "res_surr_pp": _res_surr_pp,
         "res_capital_mth": _res_capital_mth, "res_capital_pp": _res_capital_pp}


def direct_values(item, rate, options, months_read):
    """The values per policy of the reserve's flows in the months ``months_read`` of the
    frame, ``{t: value}``, summed month by month to its end: each month's payments discounted
    by ``(1 + rate) ** (-m / 12)`` and weighted by the probability of being in force at its
    start."""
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
            value += alive * ((1 + rate) ** (-m / 12) * start + (1 + rate) ** (-(m + 1) / 12) * end)
            alive *= stay
        values[t] = value
    return values


def months_read(item):
    """The months a test sums the flows from: every fifth month of the frame and its last."""
    months = list(frame_of(item))
    return sorted(set(months[::5]) | {months[-1]})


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
                    for t, b in direct_values(item, i, options, months_read(item)).items():
                        a = computed[t - item.t_start()]
                        assert a == pytest.approx(b, rel=1e-10, abs=1e-8), (point_id, options, i, t)
            for t in frame_of(item):
                pp = item.res_values(rate, False)[t - item.t_start()]
                assert item.res_tariff_pp(t) == pp
                assert item.res_tariff(t) == pp * item.pols_if(t)
                elections += item.res_capital_mth(t) > 0.0
            assert item.res_tariff_pp(item.proj_len()) == 0.0
            assert item.res_tariff_pp(item.t_start() - 1) == 0.0
        assert elections > 0
    finally:
        model.close()
