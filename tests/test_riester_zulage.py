"""The Zulage of the Riester-Rente: its lag in months and the *Förderberechtigung* per year (``docs/core.md``, "The Zulage of the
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
- *A year without Förderberechtigung*, a row of the copy's *zulage_schedule.csv* stating
  ``none``: the points of that path draw no Zulage for the year, neither in the account nor
  in the cash of the year after it, and every other year's Zulage and the contribution stay
  as shipped; every check is true. A value outside the list raises naming it.
- *Without a fixture nothing:* on the core item, 12 months, every shipped point takes the
  Zulage of a contribution year in the first month of the year after it, and every year of
  every path is ``unmittelbar``.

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
# The year without Förderberechtigung on the path grund_only, a value off the list on k2_mixed.
NONE_ID, NONE_YEAR = "grund_only", 2
BAD_ID, BAD_YEAR = "k2_mixed", 3


def set_eligibility(folder, rows: dict) -> None:
    """State another eligibility in rows ``(zulage_id, t)`` of a working copy's schedule."""
    path = folder / "zulage_schedule.csv"
    lines = path.read_bytes().decode("utf-8").split("\n")
    columns = lines[0].split(",")
    at = columns.index("eligibility")
    done = []
    for number, line in enumerate(lines[1:-1], start=1):
        fields = line.split(",", len(columns) - 1)
        key = (fields[0], int(fields[1]))
        if key in rows:
            fields[at] = rows[key]
            lines[number] = ",".join(fields)
            done.append(key)
    assert sorted(done) == sorted(rows)
    path.write_bytes("\n".join(lines).encode("utf-8"))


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


@pytest.fixture(scope="module")
def eligible(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("riester-eligibility"), RIESTER)
    set_eligibility(folder, {(NONE_ID, NONE_YEAR): "none", (BAD_ID, BAD_YEAR): "partly"})
    model = mx.read_model(folder / MODELS[RIESTER], name="RiesterZulageEligibility")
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
    for k in range(max(n, 0)):
        if item.is_accum_y(k):
            assert item.zulage_eligibility(k) == "unmittelbar" and item.zulage_eligible(k)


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
    # the account is the shipped one; the checks of the cash and of the lag read the months
    # (every check of every point: tests/test_riester_zulage_runs.py)
    assert item.check_zulage_lag() and item.check_net_cf()


@pytest.mark.parametrize("point_id", POINTS)
def test_a_year_without_eligibility_draws_no_zulage(eligible, shipped, point_id):
    item, origin = eligible[point_id], shipped[point_id]
    if item.zulage_id() == BAD_ID:
        with pytest.raises(Exception) as raised:
            item.zulage_granted_pp(BAD_YEAR)
        assert "ValueError" in str(raised.value)
        assert "eligibility 'partly'" in str(raised.value)
        return
    n = item.k_conv()
    j = NONE_YEAR
    hit = item.zulage_id() == NONE_ID and j < n and item.is_accum_y(j)
    for k in range(item.proj_len_y()):
        assert item.eigenbeitrag_pp(k) == origin.eigenbeitrag_pp(k), k
        if hit and k == j:
            assert not item.zulage_eligible(k) and item.zulage_eligibility(k) == "none"
            assert origin.zulage_granted_pp(k) != 0.0
            assert item.zulage_granted_pp(k) == 0.0
        else:
            assert item.zulage_granted_pp(k) == origin.zulage_granted_pp(k), k
        if hit and k == j + 1:
            assert item.zulage_pp(k) == 0.0
            assert item.zulagen(12 * k) == 0.0 and origin.zulagen(12 * k) != 0.0
        else:
            assert item.zulage_pp(k) == origin.zulage_pp(k), k
            assert item.zulagen(12 * k) == origin.zulagen(12 * k), k
    if hit:
        assert item.dk_pp(j + 2) < origin.dk_pp(j + 2)
        assert item.guar_pp(j + 2) < origin.guar_pp(j + 2)
        assert all(getattr(item, check)() for check in CHECKS)
