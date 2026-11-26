"""The agreed events on the month grid (``docs/core.md``, "The agreed events").

- An event month names a policy month counted from 1, 0 for never: ``event_is_set(m)`` is
  ``m >= 1``, and a month below 0 raises.
- The one place that translates an event month into the month of the frame: on every
  shipped point of every product ``event_t(m)`` is the month t whose completed policy
  months are ``m - 1``, on the product's own clock; 0 has no month and raises.
- Past and acting: an event of a month up to ``duration_m_init`` lies before the valuation
  date, past and without effect (``event_is_past``); a later one acts (``event_acts``),
  its month of the frame at or after ``t_start()``; ``event_in_effect(m, t)`` holds from
  that month on and ``event_falls(m, t)`` in it alone, neither for 0 nor for a past event.
- The event columns of every shipped point, the columns of the kind ``event`` of the
  schema and of the class that count a policy month from 1 with 0 for never (the group of
  the agreed future events and ``surplus_switch_m`` and ``fund_switch_m`` beside it), are
  past, acting or never as the schema's convention says; FRV's own months of its *Beitragsfreistellung*,
  *Zuzahlung* and *Teilentnahme* are the core's month of the frame where they are set.

The tests read shipped points only.
"""
from __future__ import annotations

import csv

import pytest

from helpers import CORE_MODEL, MODELS, PRODUCTS_DIR, raised_value_error, read_points

PRODUCTS = sorted(MODELS)


def event_columns(product):
    """The columns of a product's model point table that name an event month: the columns
    of the kind ``event``, whole numbers whose meaning ends in "0 for never", in the core's
    description and the product's."""
    columns = []
    for path in (CORE_MODEL / "Data" / "schema_columns.csv",
                 PRODUCTS_DIR / product / "schema_columns.csv"):
        with path.open(newline="", encoding="utf-8") as f:
            columns += [row["column"] for row in csv.DictReader(f)
                        if row["kind"] == "event" and row["type"] == "int"
                        and row["meaning"].endswith("0 for never")]
    return columns


CORE_EVENT_COLUMNS = [
    "surplus_switch_m", "pup_m", "reinstate_m", "topup_m", "nv_m", "wd_m", "call_from_m",
    "extend_m", "change_m", "prem_adj_m", "transfer_in_m", "transfer_out_m", "va_m",
    "collective_exit_m", "fund_switch_m"]
CLASS_EVENT_COLUMNS = {
    "berufsunfaehigkeit": ["occ_recheck_m"],
    "indexpolice": ["index_switch_m"],
    "riester_rente": ["wd_repay_m", "successor_switch_m"],
    "risikolebensversicherung": ["schedule_change_m", "smoker_change_m", "convert_m"],
}


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_event_columns_are_the_months_of_the_schema(product):
    assert event_columns(product) == CORE_EVENT_COLUMNS + CLASS_EVENT_COLUMNS.get(product, [])


@pytest.mark.parametrize("product", PRODUCTS)
def test_an_event_month_is_translated_into_the_month_of_the_frame(product, product_models):
    model = product_models(product)
    for point_id in read_points(PRODUCTS_DIR / product)[1]:
        item = model.Projection[point_id]
        done, start, end = item.duration_m_init(), item.t_start(), item.proj_len()
        assert item.event_is_set(0) is False
        assert item.event_is_past(0) is False and item.event_acts(0) is False
        assert item.event_in_effect(0, start) is False and item.event_falls(0, start) is False
        months = sorted({1, 2, 12, 13, done, done + 1, done + 2, done + 12,
                         done + 1 + end - start, done + end - start} - {0})
        for m in months:
            t = item.event_t(m)
            assert item.event_is_set(m) is True
            assert item.duration_mth(t) == m - 1
            assert t == m - 1 - item.clock_offset_mth()
            assert item.event_is_past(m) is (m <= done)
            assert item.event_acts(m) is (m > done)
            assert item.event_acts(m) is (t >= start)
            assert item.event_in_effect(m, t - 1) is False
            assert item.event_in_effect(m, t) is item.event_acts(m)
            assert item.event_in_effect(m, t + 1) is item.event_acts(m)
            assert item.event_falls(m, t) is item.event_acts(m)
            assert item.event_falls(m, t + 1) is False
        assert item.event_t(done + 1) == start
        assert item.event_t(done + end - start) == end - 1


@pytest.mark.parametrize("product", ["kapitallebensversicherung", "berufsunfaehigkeit"])
def test_an_event_month_below_0_and_the_month_of_never_raise(product, product_models):
    item = product_models(product).Projection[1]
    with pytest.raises(Exception) as raised:
        item.event_is_set(-1)
    assert raised_value_error(raised, "invalid event month -1: counted from 1, 0 for never")
    with pytest.raises(Exception) as raised:
        item.event_acts(-1)
    assert raised_value_error(raised, "invalid event month -1: counted from 1, 0 for never")
    with pytest.raises(Exception) as raised:
        item.event_t(0)
    assert raised_value_error(raised, "event month 0 is never and has no month of the frame")


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_event_columns_of_every_shipped_point_are_past_acting_or_never(
        product, product_models):
    model = product_models(product)
    columns, rows = read_points(PRODUCTS_DIR / product)
    events = [column for column in event_columns(product) if column in columns]
    assert events
    for point_id, fields in rows.items():
        row = dict(zip(columns, fields))
        item = model.Projection[point_id]
        done = int(row["duration_m_init"])
        for column in events:
            m = int(row[column])
            assert item.event_is_set(m) is (m >= 1)
            assert item.event_is_past(m) is (1 <= m <= done)
            assert item.event_acts(m) is (m > done)
            if m >= 1:
                assert item.duration_mth(item.event_t(m)) == m - 1


def test_frv_counts_its_events_in_the_month_of_the_frame(product_models):
    model = product_models("fondsgebundene_rentenversicherung")
    seen = set()
    for point_id in read_points(PRODUCTS_DIR / "fondsgebundene_rentenversicherung")[1]:
        item = model.Projection[point_id]
        for column, month in (("pup_m", item.pup_month), ("topup_m", item.topup_month),
                              ("wd_m", item.wd_month)):
            m = item.model_point()[column]
            if m > 1:
                assert item.event_t(m) == month()
                seen.add(column)
    assert seen == {"pup_m", "topup_m", "wd_m"}
