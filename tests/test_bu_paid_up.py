"""The *Beitragsfreistellung* of BU on its *Deckungskapital* (``docs/core.md``, "The status and
the phases", "The reserve of a product with claim cohorts"; ``products/berufsunfaehigkeit/
technical-notes.md``, "The paid-up contract").

A contract free of premium, ``paid_up`` or ``dormant`` (the core's ``is_prem_free``), pays no
premium and is paid, in a claim that begins from the month of the *Beitragsfreistellung* on, the
paid-up *BU-Rente*: the reserve of an active life of the paying contract in that month divided
by the first-order value there of the benefits per 1 EUR of monthly *BU-Rente*. The oracle runs
a working copy of the core and the product, run against run, never against a stored number:

- *A point paid-up at the valuation date* (the fixture ``paid_up`` on the active point in
  force): no premium in any month; the paid-up *BU-Rente* is the reserve of the point as shipped
  at the valuation date divided by the value per 1 EUR of *BU-Rente*, which the test computes a
  second time, directly from the first-order streams rolled forward month by month; the reserve
  is continuous in that month, the reserve of the point as shipped, and later the paid-up
  *BU-Rente* times the direct value of the month; a claim that begins comes into payment on it;
  every check of the product is true.
- *An agreed Beitragsfreistellung* (``pup_m`` on a new-business point with the
  *Beitragsdynamik* and on one with a *Karenzzeit*): before its month the point is the point as
  shipped, from it no premium; the reserve is continuous in its month, and the paid-up
  *BU-Rente* is the shipped reserve of that month over the direct value per 1 EUR there.
- *A dormant point* computes as the paid-up one: the same frame.
- *Without a fixture nothing:* on every shipped point no month is free of premium and the hook
  of the agreed election holds none.

The tests read a working copy of the core and the product; no file of the repository is
written.
"""
from __future__ import annotations

import modelx as mx
import numpy as np
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

BU = "berufsunfaehigkeit"
# The active point in force the fixtures make paid-up or dormant at the valuation date.
IN_FORCE = 6
# The new-business points with an agreed Beitragsfreistellung, and its policy month: point 4
# with the Beitragsdynamik and an annual premium, point 5 with a Karenzzeit and a quarterly one.
AGREED = {4: 25, 5: 38}
CHECKS = ("check_net_cf", "check_states", "check_pols_roll_fwd", "check_dis_roll_fwd",
          "check_runoff_roll_fwd", "check_prem_split", "check_cover_end")


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(BU).Projection


@pytest.fixture(scope="module")
def paid_up(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("bu-paid-up"), BU)
    edit_point(folder, IN_FORCE, prem_status="paid_up")
    for point_id, month in AGREED.items():
        edit_point(folder, point_id, pup_m=str(month))
    model = mx.read_model(folder / MODELS[BU], name="BuPaidUpFixture")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def dormant(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("bu-dormant"), BU)
    edit_point(folder, IN_FORCE, prem_status="dormant")
    model = mx.read_model(folder / MODELS[BU], name="BuDormantFixture")
    yield model.Projection
    model.close()


def unit_value(item, s0):
    """The value at the start of month ``s0`` of the first-order clock of the benefits of one
    active life per 1 EUR of insured monthly *BU-Rente*, without premium, rolled forward month
    by month to the end of the cover: the *BU-Rente* to the cohorts past the *Karenzzeit* and to
    the run-off, the *Wiedereingliederungshilfe* on the completed run-off; then the deaths, the
    inceptions at the share of the benefit, the reactivations into the run-off and the returns
    to the active lives, as the shadow ledgers of the pricing run take them."""
    v = (1.0 + item.int_rate("res")) ** (-1.0 / 12)
    karenz, paid_end = item.karenz_m(), item.paid_dur_end()
    benefit_end, reint = item.benefit_end_mth(), item.wiedereingliederung_m()
    g = 1.0 + item.annuity_esc_rate()
    slots = item.param("runoff_months")
    active, pols, val = 1.0, np.zeros(0), np.zeros(0)
    run_pols, run_val = [0.0] * slots, [0.0] * slots
    total, disc = 0.0, 1.0
    for s in range(s0, item.first_len()):
        n = len(pols)
        year = np.minimum(np.arange(n) // 12, len(item.recov_rates()) - 1)
        qd = np.array(item.mort_rate_dis_first_mth_year(item.age_first(s)))[year]
        r = np.array(item.recov_rate_first_mth_year())[year]
        qa, inc = item.mort_rate_first_mth(s), item.inc_rate_first_mth(s)
        flows = 0.0
        if s < benefit_end:
            flows += val[karenz:paid_end].sum() + sum(run_val)
        flows += reint * run_val[-1] * (1.0 - qa)
        total += disc * flows
        disc *= v
        keep = (1.0 - qd) * (1.0 - r)
        step = np.where(np.arange(1, n + 1) % 12 == 0, g, 1.0)
        onset = active * (1.0 - qa) * inc
        new_pols, new_val = np.zeros(n + 1), np.zeros(n + 1)
        new_pols[1:], new_val[1:] = pols * keep, val * keep * step
        new_pols[0], new_val[0] = onset, onset * item.benefit_share()
        if item.benefit_term_max_m():
            new_val[paid_end:] = 0.0
        back = run_pols[-1] * (1.0 - qa)
        run_pols = [(pols * (1.0 - qd) * r).sum()] + [x * (1.0 - qa) for x in run_pols[:-1]]
        run_val = [(val * (1.0 - qd) * r).sum()] + [x * (1.0 - qa) for x in run_val[:-1]]
        active = active * (1.0 - qa) * (1.0 - inc) + back
        pols, val = new_pols, new_val
    return total


def months_read(item, start=0, stride=53):
    months = list(range(start, item.proj_len()))
    return sorted(set(months[::stride]) | {months[-1]})


def test_a_point_paid_up_at_the_valuation_date_is_paid_the_rente_its_reserve_buys(
        paid_up, shipped):
    item, before = paid_up[IN_FORCE], shipped[IN_FORCE]
    assert before.is_prem_paying(0) and before.premiums(0) > 0.0
    assert item.prem_free_start_mth() == item.duration_m_init() > 0
    assert all(item.is_prem_free(t) and item.premiums(t) == 0.0
               and item.prem_charged_inst_pp(t) == 0.0 for t in range(item.proj_len()))
    unit = unit_value(item, item.duration_m_init())
    rente = item.pup_rente_mth()
    assert 0.0 < rente < item.bu_rente_mth()
    assert rente == pytest.approx(before.res_tariff_pp(0) / unit, rel=1e-9)
    assert item.res_tariff_pp(0) == pytest.approx(before.res_tariff_pp(0), rel=1e-12)
    for t in months_read(item):
        s = item.duration_m_init() + t
        assert item.rente_inception_pp(t) == rente * item.benefit_share(), t
        assert item.res_tariff_pp(t) == pytest.approx(rente * unit_value(item, s),
                                                      rel=1e-9, abs=1e-6), t
    assert all(getattr(item, check)() for check in CHECKS)


@pytest.mark.parametrize("point_id", sorted(AGREED))
def test_an_agreed_beitragsfreistellung_holds_from_its_month_on(paid_up, shipped, point_id):
    item, before = paid_up[point_id], shipped[point_id]
    assert item.pup_m() == AGREED[point_id] and before.pup_m() == 0
    start = item.pup_start_mth() - item.duration_m_init()
    assert item.prem_free_start_mth() == item.pup_start_mth() == AGREED[point_id] - 1
    assert 0 < start < item.proj_len()
    for t in range(start):
        assert not item.is_prem_free(t), t
        assert item.premiums(t) == before.premiums(t), t
        assert item.res_tariff_pp(t) == before.res_tariff_pp(t), t
        assert item.rente_inception_pp(t) == before.rente_inception_pp(t), t
    assert any(before.premiums(t) > 0.0 for t in range(start, item.proj_len()))
    assert all(item.is_prem_free(t) and item.premiums(t) == 0.0
               for t in range(start, item.proj_len()))
    rente = item.pup_rente_mth()
    s = item.duration_m_init() + start
    assert rente == pytest.approx(before.res_tariff_pp(start) / unit_value(item, s), rel=1e-9)
    assert item.res_tariff_pp(start) == pytest.approx(before.res_tariff_pp(start), rel=1e-12)
    assert item.rente_inception_pp(start) == rente * item.benefit_share()
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_dormant_point_computes_as_the_paid_up_one(paid_up, dormant):
    assert dormant[IN_FORCE].is_prem_dormant(0) and dormant[IN_FORCE].is_prem_free(0)
    assert dormant[IN_FORCE].pup_rente_mth() == paid_up[IN_FORCE].pup_rente_mth()
    assert dormant[IN_FORCE].result_cf().equals(paid_up[IN_FORCE].result_cf())


def test_no_shipped_point_is_free_of_premium(shipped):
    for point_id in read_points(PRODUCTS_DIR / BU)[1]:
        item = shipped[point_id]
        assert item.pup_m() == 0, point_id
        assert item.pup_start_mth() == -1 and item.prem_free_start_mth() == -1, point_id
        assert not any(item.is_prem_free(t) for t in range(item.proj_len())), point_id
