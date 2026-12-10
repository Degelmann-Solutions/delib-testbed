"""The lump sum on the first care case (``products/pflegerentenversicherung/technical-notes.md``,
"The lump sum on the first care case").

Run against run on working copies of the product, never against a stored number:

- *An active point with ``lump_sum_m`` 6:* the column ``claims_lump_sum`` is six monthly
  annuities times the entries into the grades 2 to 5 in every month, ``net_cf(t)`` lies below
  the shipped point's by exactly that amount, every check is true.
- *The same with ``lump_sum_paid_init`` 1:* the point computes as shipped.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

PFLEGE = "pflegerentenversicherung"
POINT = 1
CHECKS = ("check_esc_ledger", "check_net_cf", "check_pols_roll_fwd", "check_states",
          "check_waiver", "check_prem_equiv")


def fixture(tmp_path_factory, name: str, **changes):
    folder = product_copy(tmp_path_factory.mktemp(name), PFLEGE)
    edit_point(folder, POINT, **changes)
    return mx.read_model(folder / MODELS[PFLEGE], name=name)


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(PFLEGE).Projection[POINT]


@pytest.fixture(scope="module")
def paying(tmp_path_factory):
    model = fixture(tmp_path_factory, "PflegeLumpFixture", lump_sum_m="6")
    yield model.Projection[POINT]
    model.close()


@pytest.fixture(scope="module")
def paid(tmp_path_factory):
    model = fixture(tmp_path_factory, "PflegeLumpPaidFixture", lump_sum_m="6",
                    lump_sum_paid_init="1")
    yield model.Projection[POINT]
    model.close()


def test_the_column_is_six_annuities_times_the_entries_into_the_grades_2_to_5(paying, shipped):
    frame = paying.result_cf()
    assert paying.lump_sum_m() == 6 and paying.lump_sum_paid_init() == 0
    total = 0.0
    for t in range(len(frame)):
        entries = sum(paying.pols_entry(t, g) for g in range(2, 6))
        expected = 6 * paying.rente_mth() * entries
        assert frame["claims_lump_sum"].iloc[t] == pytest.approx(expected, abs=1e-9)
        assert paying.claims_lump_sum(t) == pytest.approx(expected, abs=1e-9)
        assert paying.net_cf(t) == pytest.approx(shipped.net_cf(t) - expected, abs=1e-9)
        total += expected
    assert total > 0.0
    assert shipped.claims_lump_sum(0) == 0.0
    for check in CHECKS:
        assert getattr(paying, check)() is True, check
    for t in range(len(frame)):
        assert abs(paying.check_net_cf_resid(t)) < 1e-6


def test_a_lump_sum_already_paid_leaves_the_point_as_shipped(paid, shipped):
    assert paid.lump_sum_paid_init() == 1
    for t in range(len(shipped.result_cf())):
        assert paid.claims_lump_sum(t) == 0.0
        assert paid.net_cf(t) == shipped.net_cf(t)
    for check in CHECKS:
        assert getattr(paid, check)() is True, check
