"""The *Beitragsfreistellung* election of the klassische RV whose paid-up year does not begin before the
*Rentenbeginn* (``technical-notes.md``, "Surrender, and the *Beitragsfreistellung* election").

Such an election acts in no month: ``pup_before_payout()`` is false, so ``pup_converts()`` and ``pup_cashout()``
are false, nothing is reset or credited, and no cohort leaves in the cash-out. Each scratch copy is compared with the
same copy without ``pup_m``; on an election before the *Rentenbeginn* nothing changes.
"""
from __future__ import annotations

import modelx as mx
import pandas as pd
import pytest

from helpers import MODELS, edit_point, product_copy

RV = "klassische_rentenversicherung"
CHECKS = ("check_net_cf", "check_pols_roll_fwd", "check_decrement_closure", "check_av_roll_fwd",
          "check_av_sur_roll_fwd", "check_prem_split", "check_cv_floor", "check_annuity_conv",
          "check_annuity_guarantee")


def calc(tmp_path, name, point_id, **changes):
    folder = product_copy(tmp_path, RV, name)
    if changes:
        edit_point(folder, point_id, **changes)
    return mx.read_model(folder / MODELS[RV], name=name)


def assert_checks(item):
    for check in CHECKS:
        assert getattr(item, check)() is True, check


def assert_no_effect(item, base):
    assert not item.pup_before_payout() and not item.pup_converts() and not item.pup_cashout()
    assert all(item.pup_uplift(k) == 0.0 for k in range(item.proj_len() // 12 + 1))
    pd.testing.assert_frame_equal(item.result_cf(), base.result_cf(), check_exact=True)
    assert_checks(item)


def test_an_election_in_the_first_month_after_the_deferment_acts_in_no_month(tmp_path):
    model = calc(tmp_path, "PupA", 7, pup_m="265")
    plain = calc(tmp_path, "PupANone", 7, pup_m="0")
    try:
        item = model.Projection[7]
        assert item.aufschub_y() == 22 and item.pup_year() == 23
        assert_no_effect(item, plain.Projection[7])
    finally:
        model.close()
        plain.close()


def test_a_call_that_overtakes_the_election_leaves_it_without_effect(tmp_path):
    model = calc(tmp_path, "PupB", 7, call_from_m="205", pup_m="205")
    plain = calc(tmp_path, "PupBNone", 7, call_from_m="205", pup_m="0")
    try:
        item = model.Projection[7]
        assert item.aufschub_y() == 17 and item.pup_year() == 18
        assert_no_effect(item, plain.Projection[7])
    finally:
        model.close()
        plain.close()


def test_the_last_year_of_the_deferment_still_converts(tmp_path):
    model = calc(tmp_path, "PupC", 7, pup_m="253")
    try:
        item = model.Projection[7]
        assert item.pup_before_payout() and item.pup_converts()
        assert item.pup_uplift(20) > 0.0
        assert item.av_pp(21) == item.pup_value_pp()
    finally:
        model.close()


def test_a_cash_out_behind_the_rentenbeginn_does_not_take_the_cohort(tmp_path):
    model = calc(tmp_path, "PupD", 9, prem_gross_level_pp="300.00", pup_m="85")
    plain = calc(tmp_path, "PupDNone", 9, prem_gross_level_pp="300.00")
    early = calc(tmp_path, "PupDEarly", 9, prem_gross_level_pp="300.00", pup_m="73")
    try:
        item = model.Projection[9]
        assert not item.pup_cashout()
        assert all(item.lapse_rate(t) != 1.0 for t in range(60, 72))
        pd.testing.assert_frame_equal(item.result_cf(), plain.Projection[9].result_cf(), check_exact=True)
        assert_checks(item)
        assert early.Projection[9].pup_cashout()
    finally:
        for m in (model, plain, early):
            m.close()


def test_the_shipped_points_before_the_rentenbeginn_keep_their_election(product_models):
    models = product_models(RV)
    assert models.Projection[7].pup_before_payout() and models.Projection[7].pup_converts()
    assert models.Projection[8].pup_before_payout() and models.Projection[8].pup_cashout()
    assert not models.Projection[1].pup_before_payout()
