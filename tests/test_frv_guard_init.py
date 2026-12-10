"""The holding in the *Wertsicherungsfonds* at the valuation date (FRV's ``technical-notes.md``,
"The pots, the Garantiestand and the Ablaufmanagement").

A contract in force may hold units of the *Wertsicherungsfonds* beside its fund units. The value
``units_guard_init`` x ``unit_price_guard_init`` opens the pot ``av_guard``, grows with
``guard_return_mth(t)`` and is released with the *Fondsguthaben* on a death, a surrender and at
*Rentenbeginn*. The oracle runs two working copies of the product on the point in force, with
the death benefit of the form ``account``, one with the holding and one without, run against run:

- the pot opens with the holding and grows by the return of the guard fund every month;
- the *Todesfallleistung*, the *Rückkaufswert* and the capital at *Rentenbeginn* lie above
  those of the point without the holding by the pot; the *Fondsguthaben* itself is the same;
- every check is true; on the neutral value nothing is read, and no error is raised.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

FRV = "fondsgebundene_rentenversicherung"
IN_FORCE = 6
UNITS, PRICE = 20, 100
CHECKS = ("check_net_cf", "check_prem_split", "check_units_roll_fwd", "check_av_roll_fwd",
          "check_benefit_funding", "check_pols_roll_fwd", "check_acq_charge")


def _space(tmp_path_factory, name, **changes):
    folder = product_copy(tmp_path_factory.mktemp(name), FRV)
    edit_point(folder, IN_FORCE, death_benefit_form="account", **changes)
    model = mx.read_model(folder / MODELS[FRV], name=name)
    return model, model.Projection[IN_FORCE]


@pytest.fixture(scope="module")
def pair(tmp_path_factory):
    plain_model, plain = _space(tmp_path_factory, "FrvGuardPlain")
    held_model, held = _space(tmp_path_factory, "FrvGuardHeld",
                              units_guard_init=str(UNITS), unit_price_guard_init=str(PRICE))
    yield plain, held
    held_model.close()
    plain_model.close()


def test_the_pot_opens_with_the_holding_and_grows_with_the_guard_fund(pair):
    plain, held = pair
    start, end = held.t_start(), held.payout_t()
    assert held.pot_open_pp("av_guard") == UNITS * PRICE
    assert held.pot_open_pp("av_conv") == 0.0
    assert held.pot_pp(start, "av_guard") == UNITS * PRICE
    assert held.av_guard(start) == pytest.approx(UNITS * PRICE * held.pols_if(start), rel=1e-12)
    pot = float(UNITS * PRICE)
    for t in range(start, end):
        assert held.pot_pp(t, "av_guard") == pytest.approx(pot, rel=1e-10), t
        assert held.av_guard(t) == pytest.approx(pot * held.pols_if(t), rel=1e-10), t
        pot *= 1.0 + held.guard_return_mth(t)
        assert held.pot_close_pp(t, "av_guard") == pytest.approx(pot, rel=1e-10), t
        assert plain.av_guard(t) == 0.0, t
    assert held.av_guard(end) == 0.0
    assert held.pot_accounts_used() and not plain.pot_accounts_used()


def test_the_exits_release_the_pot_with_the_fund(pair):
    plain, held = pair
    start, end = held.t_start(), held.payout_t()
    for t in range(start, end):
        pot = held.pot_close_pp(t, "av_guard")
        assert held.av_pp_at(t, "BEF_DECR") == plain.av_pp_at(t, "BEF_DECR"), t
        assert held.av_release_pp(t) == pytest.approx(plain.av_release_pp(t) + pot, rel=1e-10)
        assert held.db_pp(t) == pytest.approx(plain.db_pp(t) + pot, rel=1e-10), t
        assert held.av_release_pp(t) - held.stornoabzug_pp(t) == pytest.approx(
            plain.av_release_pp(t) - plain.stornoabzug_pp(t)
            + pot * (1.0 - held.stornoabzug_rate()), rel=1e-10), t
    last = held.pot_close_pp(end - 1, "av_guard")
    assert last > 0.0
    assert held.av_maturity_pp() == pytest.approx(plain.av_maturity_pp() + last, rel=1e-10)
    assert held.payout_capital_pp() == pytest.approx(
        plain.payout_capital_pp() + last * held.annuitised_share(), rel=1e-10)
    assert held.guar_value(start) == plain.guar_value(start) == 0.0


def test_every_check_holds_with_and_without_the_holding(pair):
    for item in pair:
        assert all(getattr(item, check)() for check in CHECKS)
        for t in range(item.t_start(), item.payout_t()):
            assert item.check_benefit_funding_resid(t) == pytest.approx(0.0, abs=1e-6), t


def test_the_neutral_value_reads_no_price_and_changes_nothing(pair):
    plain, _held = pair
    assert plain.units_guard_init() == 0.0
    assert plain.unit_price_guard_init() == 100.0
    assert plain.pot_open_pp("av_guard") == 0.0
    assert plain.pot_pp(plain.t_start(), "av_guard") == 0.0
