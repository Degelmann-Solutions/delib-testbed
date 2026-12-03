"""The *Wiederinkraftsetzung* after a *Beitragsfreistellung* in RLV (``docs/core.md``, "The status
and the phases", hook ``reinstate_start_mth()``;
``products/risikolebensversicherung/technical-notes.md``, "The reinstatement").

A point in force with a running premium is made paid-up 12 months after the valuation date
(``pup_m``) and reinstated 36 months after it (``reinstate_m``), both on an anniversary. The
oracle runs working copies of the product, run against run, never against a stored number:

- *With the event:* ``prem_status_mth`` is ``paying`` up to the election, ``paid_up`` from it and
  ``paying`` again from ``reinstate_m``; the death benefit in between is the paid-up sum times the
  factor of the plan and afterwards that of the paying contract; the extra premium
  ``reinstate_prem_add_pp()`` is above 0 and the annual premium after the reinstatement is higher
  by it times the instalment loading; the reserve of the month of the reinstatement is the paid-up
  sum times ``reinstate_unit_value()``.
- *Without it:* with ``reinstate_m`` 0 the run is that of the election alone, and so is a run with
  the hook ``reinstate_start_mth()`` overridden by -1, the value of the core.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy
from test_rlv_paid_up import set_item

RLV = "risikolebensversicherung"
IN_FORCE = 8
PUP_AT, BACK_AT = 12, 36           # months after the valuation date, on anniversaries
CELLS = ("premiums", "benefit_pp", "res_tariff_pp", "pols_if")


def build(tmp_path_factory, name, reinstate: bool, minimum: bool, hook: bool = False):
    folder = product_copy(tmp_path_factory.mktemp(name), RLV)
    point = {"pup_m": "157"}                                     # duration_m_init 144 + 13
    if reinstate:
        point["reinstate_m"] = "181"                             # duration_m_init 144 + 37
    edit_point(folder, IN_FORCE, **point)
    if minimum:
        set_item(folder, "pup_min_sum", "0.0")
    model = mx.read_model(folder / MODELS[RLV], name=name)
    if hook:
        model.Projection.cells["reinstate_start_mth"].formula = "lambda: -1"
    return model


@pytest.fixture(scope="module")
def minimum(tmp_path_factory):
    """Whether the paid-up sum of the point reaches ``pup_min_sum``; where it does not, the
    working copies set the item to 0.0."""
    model = build(tmp_path_factory, "RlvReinstateProbe", True, False)
    missed = model.Projection[IN_FORCE].pup_surrendered()
    model.close()
    return missed


@pytest.fixture(scope="module")
def runs(tmp_path_factory, minimum):
    models = {
        "with": build(tmp_path_factory, "RlvReinstateWith", True, minimum),
        "alone": build(tmp_path_factory, "RlvReinstateAlone", False, minimum),
        "hook": build(tmp_path_factory, "RlvReinstateHook", True, minimum, hook=True),
    }
    yield {key: model.Projection[IN_FORCE] for key, model in models.items()}
    for model in models.values():
        model.close()


def test_the_state_follows_the_election_and_the_reinstatement(runs):
    item = runs["with"]
    s = item.t_start()
    assert item.reinstate_t() == s + BACK_AT and item.pup_start_t() == s + PUP_AT
    assert item.reinstate_start_mth() == item.duration_mth(s + BACK_AT)
    assert not item.pup_surrendered()
    for t in range(s, item.proj_len()):
        expected = ("paying" if t < s + PUP_AT else "paid_up" if t < s + BACK_AT else "paying")
        assert item.prem_status_mth(t) == expected, t
        assert item.is_pup_mth(t) == (expected == "paid_up"), t


def test_the_benefit_is_the_paid_up_sum_in_between_and_the_paying_sum_after(runs):
    item, alone = runs["with"], runs["alone"]
    s = item.t_start()
    pup = item.pup_sum_pp()
    assert 0.0 < pup < item.sum_assured()
    for t in range(s + PUP_AT, s + BACK_AT):
        assert item.benefit_pp(t) == pytest.approx(pup * item.benefit_factor(t), rel=1e-12), t
    for t in range(s + BACK_AT, item.proj_len()):
        assert item.benefit_pp(t) == pytest.approx(item.benefit_paying_pp(t), rel=1e-12), t
        assert item.benefit_pp(t) > alone.benefit_pp(t), t
    assert item.benefit_pp(s + BACK_AT) == pytest.approx(
        item.sum_assured() * item.benefit_factor(s + BACK_AT), rel=1e-12)


def test_the_extra_premium_raises_the_premium_and_makes_the_reserve_continuous(runs):
    item = runs["with"]
    s = item.t_start()
    back = s + BACK_AT
    add = item.reinstate_prem_add_pp()
    assert add > 0.0
    assert item.prem_pp(s) > 0.0 and item.prem_pp(s + PUP_AT) == 0.0
    load = item.prem_freq_load_mth(back)
    assert item.prem_pp(back) == pytest.approx(item.prem_pp(s) + add * load, rel=1e-12)
    assert item.res_tariff_pp(back) == pytest.approx(
        item.pup_sum_pp() * item.reinstate_unit_value(), rel=1e-9)


def test_without_the_event_the_run_is_the_election_alone(runs):
    alone = runs["alone"]
    assert alone.reinstate_t() == -1 and alone.reinstate_start_mth() == -1
    assert alone.reinstate_prem_add_pp() == 0.0 and alone.prem_gross_level_pp_changes() == ()
    for t in range(alone.t_start(), alone.proj_len()):
        assert alone.prem_status_mth(t) == ("paying" if t < alone.t_start() + PUP_AT
                                            else "paid_up"), t


def test_the_core_hook_at_minus_one_gives_the_same_run(runs):
    alone, hook = runs["alone"], runs["hook"]
    assert hook.reinstate_start_mth() == -1 and hook.prem_gross_level_pp_changes() == ()
    for t in range(alone.t_start(), alone.proj_len()):
        assert hook.prem_status_mth(t) == alone.prem_status_mth(t), t
        for cell in CELLS:
            assert getattr(hook, cell)(t) == pytest.approx(getattr(alone, cell)(t),
                                                           rel=1e-12, abs=1e-12), (cell, t)


def test_before_the_reinstatement_the_run_is_the_election_alone(runs):
    item, alone = runs["with"], runs["alone"]
    for t in range(item.t_start(), item.reinstate_t()):
        for cell in CELLS:
            assert getattr(item, cell)(t) == pytest.approx(getattr(alone, cell)(t),
                                                           rel=1e-12, abs=1e-12), (cell, t)
