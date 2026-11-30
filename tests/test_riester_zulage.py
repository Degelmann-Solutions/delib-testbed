"""The Zulage of the Riester-Rente: its lag in months (``docs/core.md``, "The Zulage of the
Riester-Rente"; Riester's ``technical-notes.md``, "The Zulage on the month grid").

The Zulage of contribution year j reaches the contract ``zulage_lag_mth()`` months after the
start of that year, the core item ``zulage_lag_m``: the annual account credits it in the
projection year ``j + zulage_lag_y()`` its month falls in, and the cash column ``zulagen``
carries it in that month, ``12 j + zulage_lag_mth()``. The oracle runs a working copy of the
core and the product, run against run, never against a stored number:

- *A lag of 15 months*, the item of the copy's core file: the Zulage of every contribution
  year flows in the fourth month of the year after it, the Zulage still owed at the valuation
  date in the fourth month of the frame, and in no other month; the account credits the same
  Zulage in the same year as the product as shipped; every check is true.
- *Without a fixture nothing:* on the core item, 12 months, every shipped point takes the
  Zulage of a contribution year in the first month of the year after it.

The values of the fixtures are settings of this test; the tests read shipped points and
change a working copy only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import (MODELS, PRODUCTS_DIR, add_layer_rows, drop_layer_rows, product_copy,
                     read_points)

RIESTER = "riester_rente"
POINTS = sorted(read_points(PRODUCTS_DIR / RIESTER)[1])
CHECKS = ("check_net_cf", "check_av_roll_fwd", "check_guar_roll_fwd", "check_pols_roll_fwd",
          "check_conversion", "check_zulage_lag")
LAG = 15


def set_core_item(folder, item: str, value: str) -> None:
    """Give a core item another value in the core file of a working copy."""
    path = folder / MODELS[RIESTER] / "CoreData" / "param_core.csv"
    drop_layer_rows(path, item)
    add_layer_rows(path, {item: value}, basis="source")


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(RIESTER).Projection


@pytest.fixture(scope="module")
def lagged(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("riester-lag"), RIESTER)
    set_core_item(folder, "zulage_lag_m", str(LAG))
    model = mx.read_model(folder / MODELS[RIESTER], name="RiesterZulageLag")
    yield model.Projection
    model.close()


@pytest.mark.parametrize("point_id", POINTS)
def test_without_a_fixture_the_zulage_flows_in_the_first_month_of_the_next_year(
        shipped, point_id):
    item = shipped[point_id]
    assert item.zulage_lag_mth() == 12
    assert item.zulage_lag_y() == 1 and item.zulage_lag_mth_in_year() == 0
    n = item.k_conv()
    for k in range(item.proj_len_y()):
        if 0 <= k <= n:
            expected = item.zulage_init_pp() if k == 0 else item.zulage_granted_pp(k - 1)
        else:
            expected = 0.0
        assert item.zulage_pp(k) == expected, k
    for t in range(item.proj_len()):
        if t % 12:
            assert item.zulagen(t) == 0.0, t
    assert item.check_zulage_lag()


@pytest.mark.parametrize("point_id", POINTS)
def test_a_lag_of_fifteen_months_lets_the_zulage_flow_in_its_month(lagged, shipped, point_id):
    item, origin = lagged[point_id], shipped[point_id]
    assert item.zulage_lag_mth() == LAG
    assert item.zulage_lag_y() == 1 and item.zulage_lag_mth_in_year() == LAG - 12
    n = item.k_conv()
    expected = {}
    if n >= 0:
        expected[LAG - 12] = item.zulage_init_pp()
        for j in range(n):
            expected[12 * j + LAG] = origin.zulage_granted_pp(j)
    assert n < 0 or any(value != 0.0 for value in expected.values())
    for t in range(item.proj_len()):
        assert item.zulagen(t) == expected.get(t, 0.0) * origin.pols_if(t), t
    for k in range(item.proj_len_y()):
        assert item.zulage_pp(k) == origin.zulage_pp(k), k
        assert item.dk_pp(k) == origin.dk_pp(k), k
    assert all(getattr(item, check)() for check in CHECKS)
