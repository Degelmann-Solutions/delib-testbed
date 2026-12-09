"""The *Beitragsfreistellung* of Pflege on its *Deckungskapital* (``docs/core.md``, "The status
and the phases", "The reserve of a product with claim cohorts", "Pflege";
``products/pflegerentenversicherung/technical-notes.md``, "The paid-up contract").

A contract free of premium, ``paid_up`` or ``dormant`` (the core's ``is_prem_free``), pays no
premium, and from the month of the *Beitragsfreistellung* its active lives carry the paid-up
*Pflegerente*: the reserve of an active life of the paying contract in that month divided by the
first-order value there of the *Pflegerente* per 1 EUR; the lives in care keep theirs, and the
active lives fall into care on the reduced *Pflegerente*. The oracle reads a working copy of the
core and the product, run against run, never against a stored number:

- *A point paid-up at the valuation date* (the fixture ``paid_up`` on the active point in
  force): no premium in any month; the paid-up *Pflegerente* is the shipped reserve at the
  valuation date over the value per 1 EUR, which the test computes a second time from the
  first-order streams rolled forward month by month without premium; the reserve is continuous
  there, and later the paid-up weight times that direct value; the *Pflegerente* paid is the
  shipped one times the paid-up weight; every check is true.
- *An agreed Beitragsfreistellung* (``pup_m`` on a new-business point and on one with a
  *Karenzzeit* and a *Wartezeit*): before its month every row of the frame is the shipped one,
  from it no premium; in its month the reserve of the active lives is continuous, the lives in
  care keep their *Pflegerente* and the *Pflegerente* paid is the shipped one; the reserve of
  the lives in care later is the direct value of their weights without premium.
- *A dormant point* computes as the paid-up one: the same frame.
- *Without a fixture nothing:* no shipped point agrees a *Beitragsfreistellung* or is free of
  premium; its value ledger is the head count but where the point agrees a change of the
  *Pflegerente* (the *Nachversicherung*).

The tests read a working copy of the core and the product; no file of the repository is
written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points
from test_pflege_reserve import direct_value, unit_active
from test_pflege_values import WithoutPremium

PFLEGE = "pflegerentenversicherung"
# The active point in force the fixtures make paid-up or dormant at the valuation date.
IN_FORCE = 11
# The new-business points with an agreed Beitragsfreistellung, and its policy month: point 1,
# monthly and lifelong, and point 7 with a Karenzzeit and a Wartezeit.
AGREED = {1: 61, 7: 121}
CHECKS = ("check_esc_ledger", "check_net_cf", "check_pols_roll_fwd", "check_states",
          "check_waiver", "check_prem_equiv")


@pytest.fixture(scope="module")
def shipped(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("pflege-shipped"), PFLEGE)
    model = mx.read_model(folder / MODELS[PFLEGE], name="PflegePaidUpShipped")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def paid_up(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("pflege-paid-up"), PFLEGE)
    edit_point(folder, IN_FORCE, prem_status="paid_up")
    for point_id, month in AGREED.items():
        edit_point(folder, point_id, pup_m=str(month))
    model = mx.read_model(folder / MODELS[PFLEGE], name="PflegePaidUpFixture")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def dormant(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("pflege-dormant"), PFLEGE)
    edit_point(folder, IN_FORCE, prem_status="dormant")
    model = mx.read_model(folder / MODELS[PFLEGE], name="PflegeDormantFixture")
    yield model.Projection
    model.close()


def unit_value(item, t):
    """The direct value at the start of month t of the *Pflegerente* of a unit active life
    without premium, per 1 EUR of monthly *Pflegerente* at *Pflegegrad* 5."""
    return direct_value(WithoutPremium(item), t, *unit_active(item)) / item.rente_mth()


def test_a_point_paid_up_at_the_valuation_date_carries_the_rente_its_reserve_buys(
        paid_up, shipped):
    item, before = paid_up[IN_FORCE], shipped[IN_FORCE]
    t0 = item.t_start()
    assert before.premiums(t0) > 0.0
    assert item.prem_free_start_mth() == item.duration_m_init() > 0 and item.pup_start_t() == t0
    assert all(item.is_prem_free(t) and item.premiums(t) == 0.0
               for t in range(t0, item.proj_len()))
    rente = item.pup_rente_mth()
    assert 0.0 < rente < item.rente_mth()
    assert rente == pytest.approx(before.res_tariff_pp(t0) / unit_value(item, t0), rel=1e-9)
    assert item.res_tariff_pp(t0) == pytest.approx(before.res_tariff_pp(t0), rel=1e-12)
    weight = rente / item.rente_mth()
    for t in (t0 + 1, t0 + 97, t0 + 301):
        assert item.res_tariff_pp(t) == pytest.approx(
            weight * item.rente_mth() * unit_value(item, t), rel=1e-9, abs=1e-6), t
        assert item.claims(t, "ANNUITY") == pytest.approx(
            weight * before.claims(t, "ANNUITY"), rel=1e-9), t
        assert item.claims(t, "ANNUITY") > 0.0, t


def test_a_point_paid_up_at_the_valuation_date_keeps_every_check(paid_up):
    item = paid_up[IN_FORCE]
    assert all(getattr(item, check)() for check in CHECKS)


@pytest.mark.parametrize("point_id", sorted(AGREED))
def test_an_agreed_beitragsfreistellung_holds_from_its_month_on(paid_up, shipped, point_id):
    item, before = paid_up[point_id], shipped[point_id]
    assert item.pup_m() == AGREED[point_id] and before.pup_m() == 0
    start = item.pup_start_t()
    assert item.prem_free_start_mth() == item.pup_start_mth() == AGREED[point_id] - 1 == start
    shipped_cells = dict(before.result_cf_columns())
    for label, cell in item.result_cf_columns():
        assert all(cell(t) == shipped_cells[label](t) for t in range(start)), label
    assert any(before.premiums(t) > 0.0 for t in range(start, item.proj_len()))
    assert all(item.is_prem_free(t) and item.premiums(t) == 0.0
               for t in range(start, item.proj_len()))
    rente = item.pup_rente_mth()
    assert rente == pytest.approx(before.res_tariff_pp(start) / unit_value(item, start),
                                  rel=1e-9)
    assert item.res_tariff_pp(start) == pytest.approx(before.res_tariff_pp(start), rel=1e-12)
    value, state = item.rente_ledger(start), item.pols_ledger(start)
    assert value[0] == state[0] * (rente / item.rente_mth())
    assert value[1:] == state[1:4]
    assert item.claims(start, "ANNUITY") == before.claims(start, "ANNUITY")
    for t in (start + 120, start + 360):
        _act, _pg, _esc, kar, _entry, _grad = item.pols_ledger(t)
        _vact, vpg, vesc, vkar = item.rente_ledger(t)
        expected = direct_value(WithoutPremium(item), t, 0.0, vkar, vpg, vesc)
        assert item.res_claim(t) == pytest.approx(expected, rel=1e-9, abs=1e-6), t
        assert item.res_claim(t) > 0.0, t


@pytest.mark.parametrize("point_id", sorted(AGREED))
def test_an_agreed_beitragsfreistellung_keeps_every_check(paid_up, point_id):
    item = paid_up[point_id]
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_dormant_point_computes_as_the_paid_up_one(paid_up, dormant):
    assert dormant[IN_FORCE].is_prem_dormant(dormant[IN_FORCE].t_start())
    assert dormant[IN_FORCE].pup_rente_mth() == paid_up[IN_FORCE].pup_rente_mth()
    assert dormant[IN_FORCE].result_cf().equals(paid_up[IN_FORCE].result_cf())


@pytest.mark.parametrize("point_id", sorted(read_points(PRODUCTS_DIR / PFLEGE)[1]))
def test_no_shipped_point_is_free_of_premium(shipped, point_id):
    item = shipped[point_id]
    assert item.pup_m() == 0
    assert item.pup_start_mth() == -1 and item.prem_free_start_mth() == -1
    # the ledger is neutral but where a change of the Pflegerente is agreed, the
    # Nachversicherung of nv_m and nv_sum (tests/test_pflege_values.py)
    assert item.pup_start_t() == -1
    assert item.rente_ledger_neutral() is (item.rente_mth_changes() == ())
    assert not item.is_prem_free(item.t_start())
