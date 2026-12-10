"""The agreed *Leistungsstaffel* of a contract (``products/pflegerentenversicherung/technical-notes.md``,
"The Leistungsstaffel agreed in the contract").

The columns ``benefit_pct_pg1`` to ``benefit_pct_pg5`` with a value from 0 go before the
percentage of the tariff, grade by grade; -1.0 leaves the grade to ``benefit_scale_table.csv``.
Run against run on working copies of the product, never against a stored number:

- *An active point with a premium from the equivalence, the five columns at 0.1 / 0.3 / 0.5 /
  0.8 / 1.0:* ``benefit_pct(g)`` is the five values, the premium differs from the shipped one,
  ``check_prem_equiv()`` and every other check are true.
- *Five times -1.0:* the point computes as shipped, no error.
- *A value above 1.0:* a ``ValueError`` that names the column (the schema of the model
  points refuses the point first; the cell's own guard names the column too).

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

PFLEGE = "pflegerentenversicherung"
POINT = 1
STATED = (0.1, 0.3, 0.5, 0.8, 1.0)
CHECKS = ("check_esc_ledger", "check_net_cf", "check_pols_roll_fwd", "check_states",
          "check_waiver", "check_prem_equiv")


def fixture(tmp_path_factory, name: str, values):
    folder = product_copy(tmp_path_factory.mktemp(name), PFLEGE)
    changes = {"benefit_pct_pg%d" % g: str(v) for g, v in enumerate(values, 1) if v != -1.0}
    if changes:
        edit_point(folder, POINT, **changes)
    return mx.read_model(folder / MODELS[PFLEGE], name=name)


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(PFLEGE).Projection[POINT]


@pytest.fixture(scope="module")
def agreed(tmp_path_factory):
    model = fixture(tmp_path_factory, "PflegeStatedFixture", STATED)
    yield model.Projection[POINT]
    model.close()


@pytest.fixture(scope="module")
def neutral(tmp_path_factory):
    model = fixture(tmp_path_factory, "PflegeStatedNeutralFixture", (-1.0,) * 5)
    yield model.Projection[POINT]
    model.close()


def test_the_agreed_percentages_go_before_the_table_and_the_premium_follows(agreed, shipped):
    assert [agreed.benefit_pct(g) for g in range(1, 6)] == list(STATED)
    assert [shipped.benefit_pct(g) for g in range(1, 6)] != list(STATED)
    assert agreed.premium_mth() == 0.0
    assert agreed.premium_mth_pp() != pytest.approx(shipped.premium_mth_pp())
    assert agreed.waiver_flag(1) and not shipped.waiver_flag(1)
    assert agreed.check_prem_equiv()
    for check in CHECKS:
        assert getattr(agreed, check)() is True, check


def test_minus_one_in_every_column_computes_the_point_as_shipped(neutral, shipped):
    assert [neutral.benefit_pct(g) for g in range(1, 6)] == \
        [shipped.benefit_pct(g) for g in range(1, 6)]
    assert neutral.premium_mth_pp() == shipped.premium_mth_pp()
    for check in CHECKS:
        assert getattr(neutral, check)() is True, check


def test_a_value_above_one_is_rejected_naming_the_column(tmp_path_factory):
    model = fixture(tmp_path_factory, "PflegeStatedAboveFixture", (-1.0, -1.0, 1.5, -1.0, -1.0))
    try:
        with pytest.raises(Exception, match="benefit_pct_pg3") as raised:
            model.Projection[POINT].benefit_pct(3)
        assert "ValueError" in str(raised.value)
    finally:
        model.close()
