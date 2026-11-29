"""The change of the smoker status and of the occupation class of RLV on the core's form
(``docs/core.md``, "The change of the smoker status and the occupation class";
``products/risikolebensversicherung/technical-notes.md``, "The change of the smoker status").

From ``smoker_change_m`` on, ``smoker_next`` and ``occupation_next`` hold: RLV's hooks
``smoker_changes()`` and ``occupation_class_changes()`` give the pairs, the core's cells of the
month ``smoker_mth(t)`` and ``occupation_class_mth(t)`` read them through ``event_value``, and the
second-order rate reads the table of the status of the month through the keyed access. How the
premium changes is a later rule's: the tariff keeps the status at conclusion. The oracle runs a
working copy of the core and the product, run against run, never against a stored number:

- *A fixture change of the smoker status* (a non-smoker on new business becoming a smoker in
  policy month 61, with another occupation class): the rates before month 60 are the shipped
  ones, from it on the rates of the smoker table at the same age; the premium stays; every
  check is true.
- *Without a fixture nothing:* on every shipped point the status and the class of every month
  are the point's.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

RLV = "risikolebensversicherung"
POINT, MONTH = 1, 61
CHECKS = ("check_net_cf", "check_pols_roll_fwd", "check_prem_split", "check_res_roll_fwd",
          "check_no_cash_value")


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(RLV).Projection


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("rlv-smoker"), RLV)
    edit_point(folder, POINT, smoker_next="R", occupation_next="BG2",
               smoker_change_m=str(MONTH))
    model = mx.read_model(folder / MODELS[RLV], name="RlvSmokerFixture")
    yield model.Projection
    model.close()


def test_a_change_of_the_smoker_status_reads_the_other_table_from_its_month(changed, shipped):
    item, before = changed[POINT], shipped[POINT]
    change = item.event_t(MONTH)
    assert before.smoker() == item.smoker() == "N"
    assert item.smoker_changes() == ((MONTH, "R"),)
    assert item.prem_gross_level_pp() == before.prem_gross_level_pp()
    for t in range(item.t_start(), change):
        assert item.smoker_mth(t) == "N" and item.occupation_class_mth(t) == "standard", t
        assert item.mort_rate(t) == before.mort_rate(t), t
        assert item.pols_if(t + 1) == before.pols_if(t + 1), t
    for t in range(change, item.proj_len()):
        assert item.smoker_mth(t) == "R" and item.occupation_class_mth(t) == "BG2", t
        assert item.mort_table_access_smoker(item.sex(), item.smoker_mth(t))[0] == item.param(
            "mort_r_table")
        assert item.mort_rate_base(t) == item.mort_rate_at_age(item.sex(), "R", item.age(t)), t
        assert item.mort_rate_base(t) > before.mort_rate_base(t), t
        assert item.mort_rate_tariff(t, "prem") == before.mort_rate_tariff(t, "prem"), t
    assert all(getattr(item, check)() for check in CHECKS)


def test_without_a_fixture_the_status_and_the_class_are_the_point_s(shipped):
    _columns, rows = read_points(PRODUCTS_DIR / RLV)
    for point_id in rows:
        item = shipped[point_id]
        assert item.smoker_changes() == (), point_id
        for t in (item.t_start(), item.proj_len() - 1):
            assert item.smoker_mth(t) == item.smoker(), (point_id, t)
            assert item.occupation_class_mth(t) == item.occupation_class(), (point_id, t)
