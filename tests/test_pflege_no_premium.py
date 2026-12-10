"""A formula premium that no equivalence carries (``products/pflegerentenversicherung/
technical-notes.md``, "The pricing engine").

Where ``premium_mth`` is 0.0 and the denominator of the closed form,
``U (1 - beta) - D1 - a1``, is not above 0, no premium closes the equivalence and
``premium_mth_pp()`` raises a ``ValueError`` beginning ``no equivalence premium``. A named
premium never reaches the test, a point without a refund of premiums has a denominator far above
0, and a denominator just above 0 is priced as before. The tests read working copies.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy, raised_value_error

PFLEGE = "pflegerentenversicherung"
MESSAGE = "no equivalence premium"
CHECKS = ("check_esc_ledger", "check_net_cf", "check_pols_roll_fwd", "check_prem_equiv",
          "check_states", "check_waiver")


def opened(tmp_path_factory, name, point_id, **changes):
    folder = product_copy(tmp_path_factory.mktemp(name), PFLEGE)
    if changes:
        edit_point(folder, point_id, **changes)
    model = mx.read_model(folder / MODELS[PFLEGE], name="Pflege" + name.title().replace("-", ""))
    return model


@pytest.fixture(scope="module")
def shipped(tmp_path_factory):
    model = opened(tmp_path_factory, "np-shipped", 9)
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def trigger(tmp_path_factory):
    model = opened(tmp_path_factory, "np-trigger", 9, prem_end_age="110", rechnungszins="0.0050")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def named(tmp_path_factory):
    model = opened(tmp_path_factory, "np-named", 9, prem_end_age="110", rechnungszins="0.0050",
                   premium_mth="500.0")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def no_refund(tmp_path_factory):
    model = opened(tmp_path_factory, "np-norefund", 9, prem_end_age="110",
                   rechnungszins="0.0050", beitragsrueckgewaehr="False")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def edge(tmp_path_factory):
    model = opened(tmp_path_factory, "np-edge", 9, prem_end_age="110")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def single(tmp_path_factory):
    model = opened(tmp_path_factory, "np-single", 6, beitragsrueckgewaehr="True",
                   rechnungszins="0.0")
    yield model.Projection
    model.close()


def test_a_denominator_not_above_zero_raises(trigger, single):
    for projection, point_id in ((trigger, 9), (single, 6)):
        item = projection[point_id]
        with pytest.raises(Exception) as raised:
            item.premium_mth_pp()
        assert raised_value_error(raised, MESSAGE) and MESSAGE in str(raised.value)
        with pytest.raises(Exception) as raised:
            item.result_cf()
        assert raised_value_error(raised, MESSAGE)


def test_a_named_premium_does_not_reach_the_test(named):
    item = named[9]
    assert item.premium_mth_pp() == 500.0
    assert item.check_prem_equiv()


def test_without_a_refund_the_premium_is_positive(no_refund):
    assert no_refund[9].premium_mth_pp() > 0.0


def test_a_denominator_just_above_zero_is_priced(edge, shipped):
    item = edge[9]
    assert 0.0 < shipped[9].premium_mth_pp() < item.premium_mth_pp()
    assert item.check_prem_equiv()


def test_every_shipped_point_prices_and_the_checks_hold(shipped):
    for point_id in range(1, 25):
        assert shipped[point_id].premium_mth_pp() > 0.0, point_id
    for point_id in (1, 9):
        assert all(getattr(shipped[point_id], check)() for check in CHECKS), point_id
