"""The medical factor on the onset of a claim of BU (``products/berufsunfaehigkeit/technical-notes.md``,
"The rate of the onset of a claim").

``rating_inc_factor`` above 1.0 multiplies the best-estimate inception rate, ``inc_rate(t)``,
through the hook ``inc_contract_factor()``; the first order and the premium are not touched,
the premium carries ``rating_factor``.  The oracle sets the column to 1.5 on a working copy
of an active point and compares run against run with the shipped point:

- ``inc_rate(t)`` is 1.5 times the rate of the shipped point in every month where it is not
  capped at 1;
- ``inc_rate_first(s)`` and the premium are equal;
- more lives become disabled;
- every check of the product is true;
- a value below 1.0 is refused with the column's name; the neutral value changes nothing.

No file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy, raised_value_error
from test_bu_pending import CHECKS

BU = "berufsunfaehigkeit"
POINT = 1
FACTOR = 1.5


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(BU).Projection


@pytest.fixture(scope="module")
def rated(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("bu-rating-inc"), BU)
    edit_point(folder, POINT, rating_inc_factor=str(FACTOR))
    model = mx.read_model(folder / MODELS[BU], name="BuRatingIncFixture")
    yield model.Projection
    model.close()


def test_the_inception_rate_is_the_factor_times_the_shipped_rate(shipped, rated):
    base, loaded = shipped[POINT], rated[POINT]
    assert loaded.rating_inc_factor() == FACTOR and base.rating_inc_factor() == 1.0
    assert base.rating_add_rate() == 0.0
    uncapped = 0
    for t in range(base.proj_len()):
        if FACTOR * base.inc_rate(t) < 1.0:
            uncapped += 1
            assert loaded.inc_rate(t) == pytest.approx(FACTOR * base.inc_rate(t), rel=1e-12), t
    assert uncapped > 0


def test_the_first_order_and_the_premium_are_equal(shipped, rated):
    base, loaded = shipped[POINT], rated[POINT]
    for s in range(0, base.proj_len(), 12):
        assert loaded.inc_rate_first(s) == base.inc_rate_first(s), s
    assert loaded.prem_gross_level_pp() == base.prem_gross_level_pp()


def test_more_claims_begin(shipped, rated):
    base, loaded = shipped[POINT], rated[POINT]
    n = base.proj_len()
    assert (sum(loaded.pols_inception(t) for t in range(n))
            > sum(base.pols_inception(t) for t in range(n)))


def test_every_check_is_true_with_the_factor(rated):
    for check in CHECKS:
        assert getattr(rated[POINT], check)(), check


def test_the_hooks_take_the_factor_and_the_neutral_value_changes_nothing(shipped, rated):
    loaded, base = rated[POINT], shipped[POINT]
    assert loaded.inc_contract_factor() == FACTOR
    assert loaded.inc_contract_factor_first() == 1.0
    assert loaded.recov_contract_factor() == 1.0
    assert loaded.recov_contract_factor_first() == 1.0
    assert base.inc_contract_factor() == base.inc_contract_factor_first() == 1.0
    assert base.recov_contract_factor() == 1.0


def test_a_factor_below_one_is_refused(tmp_path):
    folder = product_copy(tmp_path, BU)
    edit_point(folder, POINT, rating_inc_factor="0.9")
    model = mx.read_model(folder / MODELS[BU], name="BuRatingIncRefused")
    try:
        with pytest.raises(Exception) as raised:
            model.Projection[POINT].rating_inc_factor()
        assert raised_value_error(raised, "model point 1 is refused")
        assert "rating_inc_factor" in str(raised.value)
    finally:
        model.close()
