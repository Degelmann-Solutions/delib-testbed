"""The way from arrears into the *Beitragsfreistellung* in RLV (``docs/core.md``, "The status and
the phases"; ``products/risikolebensversicherung/technical-notes.md``, "The paid-up contract").

A contract in ``arrears`` at the valuation date pays no premium, stays ``arrears`` for the months
``arrears_m_to_paid_up`` of the tariff type (2) and is ``paid_up`` from the month
``duration_m_init() + 2`` on, through the core's hook ``arrears_paid_up_m()``; the paid-up sum is
that of the reserve of the paying contract in that month. The oracle runs working copies of the
core and the product, run against run, never against a stored number:

- *A point in force set to arrears:* no premium from the valuation date, the state ``arrears`` in
  the first and the second month and ``paid_up`` from the third, ``prem_free_start_mth()`` the
  valuation month plus 2, the death benefit from there the paid-up sum times the factor of the
  plan; ``arrears_setoff_pp()`` is the opening arrears, the column ``arrears_pp_init``, plus
  the gross instalments that fall due in the two months of the arrears, the product's hooks.
- *The hooks of the arrears* (overridden in a copy): ``arrears_setoff_pp()`` is the opening
  arrears plus the two instalments of the first two months.
- *The core's value* (the item set to -1): the state holds over the frame, ``prem_free_start_mth()``
  is -1 and the run is that of the contract in arrears as before.
- *The neutral value of the column:* on the point as shipped, ``paying``, nothing changes.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

RLV = "risikolebensversicherung"
IN_FORCE = 8
MONTHS = 2
STOCK, INSTALMENT = 37.5, 11.25


def set_months(folder, months: int) -> None:
    path = folder / "param_tariff_type.csv"
    lines = path.read_bytes().decode("utf-8").split("\n")
    rows = [n for n, line in enumerate(lines) if line.startswith("arrears_m_to_paid_up,")]
    assert len(rows) == 1
    lines[rows[0]] = lines[rows[0]].replace("arrears_m_to_paid_up,2,",
                                            f"arrears_m_to_paid_up,{months},", 1)
    path.write_bytes("\n".join(lines).encode("utf-8"))


def fixture(tmp_path_factory, name: str, months: int = MONTHS):
    folder = product_copy(tmp_path_factory.mktemp(name), RLV)
    edit_point(folder, IN_FORCE, prem_status="arrears")
    if months != MONTHS:
        set_months(folder, months)
    return mx.read_model(folder / MODELS[RLV], name=name)


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(RLV).Projection


@pytest.fixture(scope="module")
def arrears(tmp_path_factory):
    model = fixture(tmp_path_factory, "RlvArrearsFixture")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def hooked(tmp_path_factory):
    model = fixture(tmp_path_factory, "RlvArrearsHooksFixture")
    model.Projection.arrears_stock_init_pp.formula = f"lambda: {STOCK!r}"
    model.Projection.arrears_due_inst_pp.formula = f"lambda t: {INSTALMENT!r}"
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def never(tmp_path_factory):
    model = fixture(tmp_path_factory, "RlvArrearsNeverFixture", months=-1)
    yield model.Projection
    model.close()


def test_arrears_runs_two_months_and_then_the_contract_is_paid_up(arrears, shipped):
    item, before = arrears[IN_FORCE], shipped[IN_FORCE]
    s = item.t_start()
    assert before.is_prem_paying(s) and before.premiums(s) > 0.0
    assert item.arrears_paid_up_m() == MONTHS
    assert all(item.premiums(t) == 0.0 for t in range(s, item.proj_len()))
    assert item.prem_status_mth(s) == item.prem_status_mth(s + 1) == "arrears"
    assert all(item.prem_status_mth(t) == "paid_up" for t in range(s + 2, item.proj_len()))
    assert item.prem_free_start_mth() == item.duration_m_init() + MONTHS
    pup = item.pup_sum_pp()
    assert 0.0 < pup < before.sum_assured()
    for t in range(s + 2, item.proj_len()):
        assert item.benefit_pp(t) == pup * item.benefit_factor(t), t
    # The product overrides the hooks of the arrears: the set-off is the column arrears_pp_init
    # plus the gross instalment of the policy year in each month of the arrears in which one
    # falls due, before the conversion.
    stock = item.arrears_stock_init_pp()
    assert stock == float(item.model_point()["arrears_pp_init"])
    owed = []
    for t in range(s, s + MONTHS):
        start = item.prem_year_start_mth(t)
        due = item.in_prem_term(t) and item.is_instalment_due(t) and item.is_prem_arrears(t)
        assert item.arrears_due_inst_pp(t) == (
            item.prem_gross_level_pp_mth(start) * item.prem_freq_load_mth(start)
            / item.instalments_mth(t) if due else 0.0), t
        owed.append(item.arrears_due_inst_pp(t))
    assert any(owed)
    assert item.arrears_setoff_pp() == stock + sum(owed)
    assert item.arrears_due_inst_pp(s + MONTHS) == 0.0


def test_the_setoff_is_the_opening_arrears_plus_the_instalments_of_the_two_months(hooked):
    item = hooked[IN_FORCE]
    assert item.arrears_setoff_pp() == pytest.approx(STOCK + MONTHS * INSTALMENT)


def test_with_the_core_value_the_state_holds_over_the_frame(never, shipped):
    item = never[IN_FORCE]
    assert item.arrears_paid_up_m() == -1
    assert item.prem_free_start_mth() == -1 and item.pup_start_t() == -1
    assert all(item.prem_status_mth(t) == "arrears" for t in range(item.t_start(), item.proj_len()))
    assert all(item.premiums(t) == 0.0 for t in range(item.t_start(), item.proj_len()))
    assert item.pup_sum_pp() == 0.0 and item.arrears_setoff_pp() == 0.0


def test_a_point_that_is_not_in_arrears_is_untouched(shipped):
    item = shipped[IN_FORCE]
    assert item.prem_status() == "paying"
    assert item.prem_free_start_mth() == -1
    assert item.arrears_setoff_pp() == 0.0
    assert all(item.prem_status_mth(t) == "paying" for t in range(item.t_start(), item.proj_len()))
