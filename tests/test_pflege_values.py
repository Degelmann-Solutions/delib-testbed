"""The value ledger of Pflege (``docs/core.md``, "The reserve of a product with claim cohorts",
"Pflege"; ``products/pflegerentenversicherung/technical-notes.md``, "The value ledger").

Like the escalation ledger, Pflege's value ledger ``rente_ledger`` weights the lives of each
state by the *Pflegerente* they carry, so that a change of the agreed *Pflegerente* from an
event month on (the hook ``rente_mth_changes``, the core's ``event_value``) reaches the active
lives alone: a life in care keeps its own, a life that enters care later takes the active
lives' with it. The premium changes from an event month on by the core's hook
``prem_gross_level_pp_changes``. The payments and the reserve read the *Pflegerente* per state
from the ledger. The oracle reads a working copy of the core and the product, run against run,
never against a stored number:

- *Without a fixture nothing:* on every shipped point the ledger is the head count of
  ``pols_ledger``, state by state, and the *Pflegerente* of a state is ``rente_mth`` times it,
  where the point agrees no change of the *Pflegerente*, and before the month of the agreed
  *Nachversicherung* (``nv_m``, ``nv_sum``) where it agrees one; in that month the
  *Pflegerente* is raised by ``nv_sum / 12`` and the active lives alone carry the factor.
- *A fixture dynamic* of 3 % at every anniversary after the valuation date, of the
  *Pflegerente* and of the premium, on an active point in force, the point in grade 3 and a
  point with a *Leistungsdynamik*: before the first anniversary every row of the frame is the
  shipped one; in its month the active lives carry the factor and every state in care its
  shipped head count, the *Pflegerente* paid is the shipped one and the premium is raised;
  later the *Pflegerente* paid is above the shipped one; every check is true, and the balance
  of the ledger closes in every month.
- *The reserve reads the ledger:* the reserve per active life in the month of the first change
  is the shipped one plus the factor less 1 times the direct value of the *Pflegerente* of a
  unit active life without premium; the reserve of the lives in care in later months is the
  direct value of their lives at their escalated weights plus the direct value without premium
  of the insured weights above their lives.

The tests read a working copy of the core and the product; no file of the repository is
written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, product_copy, read_points
from test_pflege_reserve import direct_value, unit_active

PFLEGE = "pflegerentenversicherung"
# The points the fixture dynamic is read on: an active point in force, the point in grade 3 at
# the valuation date, a new-business point with a Leistungsdynamik.
DYN_POINTS = (11, 12, 8)
STEP = 1.03
CHECKS = ("check_esc_ledger", "check_net_cf", "check_pols_roll_fwd", "check_states",
          "check_waiver", "check_prem_equiv")


@pytest.fixture(scope="module")
def shipped(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("pflege-values"), PFLEGE)
    model = mx.read_model(folder / MODELS[PFLEGE], name="PflegeValuesShipped")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def dynamic(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("pflege-dynamic"), PFLEGE)
    model = mx.read_model(folder / MODELS[PFLEGE], name="PflegeValuesDynamic")
    space = model.Projection
    space.cells["rente_mth_changes"].formula = (
        f"lambda: tuple((duration_m_init() + 12 * j + 1, rente_mth() * {STEP!r} ** j)"
        " for j in range(1, 80))")
    space.cells["prem_gross_level_pp_changes"].formula = (
        f"lambda: tuple((duration_m_init() + 12 * j + 1, prem_gross_level_pp() * {STEP!r} ** j)"
        " for j in range(1, 80))")
    yield space
    model.close()


class WithoutPremium:
    """A point read with the reserve premium 0.0: the direct value of the *Pflegerente* alone."""

    def __init__(self, item):
        self._item = item

    def __getattr__(self, name):
        return getattr(self._item, name)

    def res_prem_net_pp(self):
        return 0.0


@pytest.mark.parametrize("point_id", sorted(read_points(PRODUCTS_DIR / PFLEGE)[1]))
def test_without_a_change_the_value_ledger_is_the_head_count(shipped, point_id):
    item = shipped[point_id]
    r = item.rente_mth()
    # the agreed Nachversicherung of nv_m and nv_sum: from its month the Pflegerente of the
    # active lives rises by nv_sum / 12, on a regular premium with a Pflegerente above 0.0
    agreed = (item.nv_m() > 0 and item.nv_sum() > 0.0 and item.prem_form() != "single"
              and r > 0.0)
    changes = ((item.nv_m(), r + item.nv_sum() / 12.0),) if agreed else ()
    if agreed:
        assert item.pause_benefit_end_t() == -1
    assert item.rente_mth_changes() == changes
    assert item.rente_ledger_neutral() is (changes == ())
    events = [item.event_t(m) for m in (item.nv_m(), item.prem_adj_m()) if item.event_acts(m)]
    for t in (item.t_start(), item.t_start() + 1, item.t_start() + 12):
        assert all(t < first for first in events), t
        state = item.pols_ledger(t)
        assert item.rente_ledger(t) == state[:4], t
        act, pg, esc, _kar = item.rente_state(t)
        assert act == r * state[0] and pg == tuple(r * x for x in state[1]), t
        assert esc == tuple(r * x for x in state[2]), t
        assert item.premium_mth_pp_mth(t) == item.premium_mth_pp(), t
    if agreed and item.event_acts(item.nv_m()):
        # in the month of the increase the active lives carry its factor, every state in care
        # its head count
        tm = item.event_t(item.nv_m())
        assert item.rente_mth_at(tm - 1) == r and item.rente_mth_at(tm) == changes[0][1]
        assert not item.is_prem_free(tm)
        f = item.rente_act_factor(tm)
        assert f == changes[0][1] / r
        value, state = item.rente_ledger(tm), item.pols_ledger(tm)
        assert value[0] == state[0] * f
        assert value[1:] == state[1:4]


@pytest.mark.parametrize("point_id", DYN_POINTS)
def test_a_dynamic_reaches_the_active_lives_alone(dynamic, shipped, point_id):
    item, before = dynamic[point_id], shipped[point_id]
    tm = item.t_start() + 12
    assert not item.rente_ledger_neutral()
    for label, cell in item.result_cf_columns():
        shipped_cell = dict(before.result_cf_columns())[label]
        assert all(cell(t) == shipped_cell(t) for t in range(item.t_start(), tm)), label
    f = item.rente_act_factor(tm)
    assert f == pytest.approx(STEP, rel=1e-12)
    value, state = item.rente_ledger(tm), item.pols_ledger(tm)
    assert value[0] == state[0] * f
    assert value[1:] == state[1:4]
    assert item.claims(tm, "ANNUITY") == before.claims(tm, "ANNUITY")
    assert item.premium_mth_pp_mth(tm) == pytest.approx(item.premium_mth_pp() * STEP, rel=1e-12)
    assert item.premium_mth_pp_mth(tm - 1) == item.premium_mth_pp()
    if before.premiums(tm) > 0.0:
        assert item.premiums(tm) == pytest.approx(before.premiums(tm) * STEP, rel=1e-12)


@pytest.mark.parametrize("point_id", DYN_POINTS)
def test_under_a_dynamic_the_ledger_balances_and_every_check_holds(dynamic, shipped, point_id):
    item, before = dynamic[point_id], shipped[point_id]
    tm = item.t_start() + 12
    later = [t for t in range(tm + 1, item.proj_len()) if before.claims(t, "ANNUITY") > 0.0]
    assert later and all(item.claims(t, "ANNUITY") > before.claims(t, "ANNUITY")
                         for t in later[24::97])
    assert all(getattr(item, check)() for check in CHECKS)
    scale = max(item.pols_if_init(), 1.0)
    assert all(abs(item.rente_balance_resid(t)) <= 1e-12 * scale
               for t in range(item.t_start(), item.proj_len()))


@pytest.mark.parametrize("point_id", DYN_POINTS)
def test_the_reserve_reads_the_value_ledger(dynamic, shipped, point_id):
    item, before = dynamic[point_id], shipped[point_id]
    tm = item.t_start() + 12
    if item.pols_act(tm) > 0.0:
        unit = direct_value(WithoutPremium(item), tm, *unit_active(item))
        expected = before.res_tariff_pp(tm) + (item.rente_act_factor(tm) - 1.0) * unit
        assert item.res_tariff_pp(tm) == pytest.approx(expected, rel=1e-9, abs=1e-6)
    for t in (tm + 61, tm + 157):
        act, pg, esc, kar, _entry, _grad = item.pols_ledger(t)
        _vact, vpg, vesc, vkar = item.rente_ledger(t)
        lives = direct_value(item, t, 0.0, kar, pg, vesc)
        extra = direct_value(WithoutPremium(item), t, 0.0,
                             [[v - n for v, n in zip(*rows)] for rows in zip(vkar, kar)],
                             [v - n for v, n in zip(vpg, pg)], [0.0] * len(pg))
        assert item.res_claim(t) == pytest.approx(lives + extra, rel=1e-9, abs=1e-6), t
        assert item.res_claim(t) != before.res_claim(t), t
