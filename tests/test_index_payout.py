"""The Indexpolice on the payout of the core (``docs/core.md``, "The Indexpolice on the payout
of the core").

- *The frame and the phase:* on every shipped point the frame runs to the end age of the
  table of the annuity role, ``proj_len() = 12 (annuity_omega_age() - issue_age)``;
  *Rentenbeginn* is the core's ``ret_start_mth``, the policy months ``12 (ret_age -
  issue_age)``, the first month of the payout ``payout_t()``, and the accumulation has
  ``acc_len_y() = payout_t() // 12`` policy years; the core's phase ``claim_status_mth``
  turns ``annuity`` there, and the accumulation ends in the month before.  Schema point 19,
  in the call phase at the valuation date, defers up to *Rentenbeginn* as point 6 does.  In
  the payout no premium falls due, nobody surrenders, and the account and the *Indexjahr*
  stand no more.
- *The conversion:* at the end of the last month of the accumulation the share
  ``annuitised_share()`` of the capital ``mat_pp`` buys the annuity and the rest is paid as
  capital (``claims_maturity``); the share follows ``ann_option``, 1 for ``annuity`` and 0
  for ``cash``, whatever the column ``annuitize_share`` states.
- *The annuitants:* in the payout the count in force is the policies converting times the
  probability of living, computed a second time from the rates of the table of the annuity
  role read straight off the table factory, times ``annuity_mort_be_factor`` of
  ``param_tariff_type.csv``, split geometrically; at the end of the frame nobody lives.
- *The shift:* a scratch copy gives point 21 the values of ``helpers.INDEX_PAYOUT_POINTS``, a
  start twelve months early inside its window: the payout starts a year earlier; a start
  outside the window and a start inside a policy year raise.

The values of the fixtures are settings of this test; the tests read shipped points and
change a scratch copy only.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import (INDEX_PAYOUT_POINTS, MODELS, PRODUCTS_DIR, edit_point, product_copy,
                     read_points, set_points)

INDEX = "indexpolice"
POINTS = sorted(read_points(PRODUCTS_DIR / INDEX)[1])


def tariff_items() -> dict[str, str]:
    with open(PRODUCTS_DIR / INDEX / "param_tariff_type.csv", newline="",
              encoding="utf-8") as f:
        return {row["item"]: row["value"] for row in csv.DictReader(f)}


@pytest.mark.parametrize("point_id", POINTS)
def test_the_frame_runs_to_the_annuity_table_s_end_and_the_phase_turns_at_rentenbeginn(
        point_id, product_models):
    model = product_models(INDEX)
    item = model.Projection[point_id]
    table = tariff_items().get("annuity_mort_table", tariff_items()["mort_table"])
    assert item.proj_len() == 12 * (model.CoreTables.end_age(table) - item.issue_age())
    start = 12 * (item.ret_age() - item.issue_age())
    assert item.payout_t() == item.ret_start_mth() == start and item.t_start() < start
    assert item.acc_len_y() == start // 12
    for t in (item.t_start(), start - 1):
        assert item.in_deferment(t) and item.claim_status_mth(t) in ("none", "call_phase"), t
    for t in (start, start + 1, start + 12, item.proj_len() - 1):
        assert not item.in_deferment(t) and item.claim_status_mth(t) == "annuity", t
        assert item.prem_inst_pp(t) == 0.0 and item.premiums(t) == 0.0, t
        assert item.lapse_rate_mth(t) == 0.0 and item.pols_lapse(t) == 0.0, t
        assert item.claims(t, "MATURITY") == 0.0 and item.claims(t, "LAPSE") == 0.0, t
    assert item.lapse_rate_mth(start - 1) == 0.0
    n = item.acc_len_y()
    assert item.av(n) == 0.0 and item.index_credit_pp(n) == 0.0
    assert item.result_index().index[-1] == n


@pytest.mark.parametrize("point_id", POINTS)
def test_the_share_annuitised_follows_ann_option_and_the_rest_is_paid_as_capital(
        point_id, product_models):
    item = product_models(INDEX).Projection[point_id]
    share = {"annuity": 1.0, "cash": 0.0}[item.ann_option()]
    assert item.annuitised_share() == share
    last = item.payout_t() - 1
    n = item.acc_len_y()
    capital = item.mat_pp(n - 1)
    assert capital == max(item.av_pp(n), item.guar_cap_pp(n)) > 0.0
    assert item.pols_maturity(last) > 0.0
    assert item.claims(last, "MATURITY") == pytest.approx(
        capital * (1.0 - share) * item.pols_maturity(last), rel=1e-12)
    expected = item.pols_maturity(last) if share > 0.0 else 0.0
    assert item.pols_if(item.payout_t()) == expected
    assert item.pols_next(last) == 0.0


@pytest.mark.parametrize("point_id", POINTS)
def test_the_annuitants_die_on_the_table_of_the_annuity_role(point_id, product_models):
    model = product_models(INDEX)
    item = model.Projection[point_id]
    if item.annuitised_share() == 0.0:
        assert all(item.pols_if(t) == 0.0 for t in range(item.payout_t(), item.proj_len()))
        return
    items = tariff_items()
    table = items.get("annuity_mort_table", items["mort_table"])
    factor = float(items["annuity_mort_be_factor"])
    assert factor == 1.0
    alive = item.pols_maturity(item.payout_t() - 1)
    for t in range(item.payout_t(), item.proj_len()):
        assert item.pols_if(t) == pytest.approx(alive, rel=1e-9, abs=1e-15), t
        age = item.issue_age() + t // 12
        q = min(1.0, model.CoreTables.q(table, item.sex(), age) * factor)
        rate = (1.0 if t % 12 == 11 else 0.0) if q >= 1.0 else 1.0 - (1.0 - q) ** (1.0 / 12)
        assert item.mort_rate_mth(t) == pytest.approx(rate, rel=1e-12), t
        alive = alive * (1.0 - rate)
    assert alive == 0.0


def test_the_call_phase_defers_up_to_rentenbeginn(product_models):
    """Schema point 19 states ``call_phase`` at the valuation date; it descends from point 6."""
    projection = product_models(INDEX).Projection
    item, origin = projection[19], projection[6]
    assert item.claim_status() == "call_phase" and origin.claim_status() == "none"
    assert item.payout_t() == origin.payout_t()
    assert item.claim_status_mth(item.payout_t() - 1) == "call_phase"
    assert item.claim_status_mth(item.payout_t()) == "annuity"
    assert item.mat_pp(item.acc_len_y() - 1) == origin.mat_pp(origin.acc_len_y() - 1)


@pytest.fixture(scope="module")
def payout_copy(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("index-payout"), INDEX)
    set_points(folder, {21: INDEX_PAYOUT_POINTS[21]})
    edit_point(folder, 14, ret_shift_m="-60", ret_age_earliest="65")
    edit_point(folder, 15, ret_shift_m="6")
    edit_point(folder, 16, ann_option="cash")
    model = mx.read_model(folder / MODELS[INDEX], name="IndexPayoutProbe")
    yield model
    model.close()


def test_a_shift_inside_the_window_moves_the_payout_and_outside_it_raises(payout_copy,
                                                                          product_models):
    item = payout_copy.Projection[21]
    origin = product_models(INDEX).Projection[21]
    assert item.payout_t() == origin.payout_t() - 12
    assert item.acc_len_y() == origin.acc_len_y() - 1
    assert item.claim_status_mth(item.payout_t()) == "annuity"
    assert item.claim_status_mth(item.payout_t() - 1) == "none"
    assert item.lapse_rate_mth(item.payout_t() - 1) == 0.0
    assert item.pols_if(item.payout_t()) == item.pols_maturity(item.payout_t() - 1)
    for point_id, word in ((14, "ret_age_earliest"), (15, "inside a policy year")):
        with pytest.raises(Exception) as raised:
            payout_copy.Projection[point_id].payout_t()
        assert "ValueError" in str(raised.value) and word in str(raised.value), point_id


def test_ann_option_leads_and_annuitize_share_is_read_by_no_formula(payout_copy,
                                                                    product_models):
    """Point 16 of the copy states ``cash`` beside the share 1.0 it states as shipped: the
    share is 0."""
    item = payout_copy.Projection[16]
    origin = product_models(INDEX).Projection[16]
    assert item.annuitised_share() == 0.0 and origin.annuitised_share() == 1.0
    last = item.payout_t() - 1
    assert item.claims(last, "MATURITY") == pytest.approx(
        origin.mat_pp(origin.acc_len_y() - 1) * origin.pols_maturity(last), rel=1e-12)
    assert all(item.pols_if(t) == 0.0 for t in range(item.payout_t(), item.proj_len()))
