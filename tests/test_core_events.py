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
  past, acting or never as the schema's convention says; FRV's *Beitragsfreistellung*,
  *Zuzahlung* and *Teilentnahme* act in the core's month of the frame where they are set,
  and Riester's *Beitragsfreistellung* starts in the projection year of the core's month of
  the frame, ``event_t(pup_m()) // 12``, -1 for never and 0 for a month before the frame.
- A value from an event month on: ``event_value(constant, changes, t)`` is the value of the
  change in effect in month t with the latest month, of the later pair at a tie, and the
  constant before the first change, for a month of 0 and for a past month.
- Without an event every quantity is the constant of today: on every shipped point of
  every product the hooks of the sum insured and the policy term are empty, and so are the
  hooks of the premium and the payment frequency where the point agrees no event of a
  product's rule; ``sum_assured_mth``, ``prem_gross_level_pp_mth``, ``prem_freq_mth`` (with
  ``instalments_mth`` and ``prem_cycle_mth``) and ``policy_term_m_mth`` then give
  ``sum_assured()``, ``prem_gross_level_pp()``, ``prem_freq()`` (``instalments()``,
  ``prem_cycle()``) and ``policy_term_m()`` in every month read. Where a shipped point agrees
  a change of the payment frequency (``change_m``, ``prem_freq_next``), a premium adjustment
  (``prem_adj_m``, ``prem_adj_factor``) or Pflege's *Nachversicherung* (``nv_m``, ``nv_sum``),
  the hook is the pair the product's rule takes from the columns, and the quantity of a month
  is the constant before the event's month and the agreed value from it on, the instalments
  and the months between them those of the frequency in *prem_freq_table.csv*.
- A hook that agrees a change: on the shipped points of RLV, read into a model of its own
  whose four hooks agree a change, each quantity is the constant before the event's month
  and the agreed value from it on; a frequency without a row in the table raises.

The tests read shipped points only.
"""
from __future__ import annotations

import csv

import modelx as mx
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
        pup, topup, wd = item.pup_m(), item.topup_m(), item.wd_m()
        assert item.pup_start_mth() == (item.duration_mth(item.event_t(pup)) if pup else -1)
        if pup:
            seen.add("pup_m")
        for m, cell, column in ((topup, item.topup_pp, "topup_m"),
                                (wd, item.withdrawals_pp, "wd_m")):
            if m:
                t = item.event_t(m)
                assert cell(t) > 0.0 and cell(t - 1) == 0.0 == cell(t + 1), (point_id, column)
                seen.add(column)
    assert seen == {"pup_m", "topup_m", "wd_m"}


def test_riester_counts_its_paid_up_year_from_the_month_of_the_frame(product_models):
    model = product_models("riester_rente")
    seen = False
    for point_id in read_points(PRODUCTS_DIR / "riester_rente")[1]:
        item = model.Projection[point_id]
        pup = item.pup_m()
        if pup:
            seen = True
            assert item.bfs_year() == max(0, item.event_t(pup) // 12), point_id
            assert item.pup_start_mth() == item.clock_offset_mth() + 12 * item.bfs_year()
        else:
            assert item.bfs_year() == -1 and item.pup_start_mth() == -1
    assert seen


# --------------------------------------------------------------------------- the quantities

# Every product with a table of premium frequencies; Sofort's points are single premiums, and
# it has none.
FREQUENCY_PRODUCTS = [p for p in PRODUCTS if (PRODUCTS_DIR / p / "prem_freq_table.csv").exists()]


def months_of(item):
    """The months a test reads a quantity at: the first two of the frame and its last."""
    start, end = item.t_start(), item.proj_len()
    return sorted({start, start + 1, max(start, end - 1)})


def test_every_product_but_sofort_has_premium_frequencies():
    assert [p for p in PRODUCTS if p not in FREQUENCY_PRODUCTS] == ["sofortrente"]


# The products whose rules agree a change of the payment frequency from the event columns
# ``change_m`` and ``prem_freq_next``; RLV's rule leaves a single premium out, KLV's takes the
# change from the first policy-year start at or after its month and leaves a past one out.
FREQUENCY_CHANGE_PRODUCTS = {"basisrente", "berufsunfaehigkeit", "indexpolice",
                             "kapitallebensversicherung", "klassische_rentenversicherung",
                             "riester_rente", "risikolebensversicherung"}
# The products whose rules adjust the premium by ``prem_adj_factor`` from ``prem_adj_m`` on,
# with the forms and states on which each rule agrees no adjustment.
PREMIUM_ADJUSTMENT_PRODUCTS = {
    "basisrente": {"single", "paid_up"},
    "berufsunfaehigkeit": set(),
    "fondsgebundene_rentenversicherung": {"single"},
    "indexpolice": {"single"},
    "klassische_rentenversicherung": {"single"},
    "pflegerentenversicherung": {"single"},
    "risikolebensversicherung": set(),
}


def agreed_frequency_changes(product, item):
    """The pairs of the payment frequency the product's rule agrees on the point's columns."""
    m, frequency = item.change_m(), item.prem_freq_next()
    if product not in FREQUENCY_CHANGE_PRODUCTS or m == 0 or frequency == "-":
        return ()
    if product in ("kapitallebensversicherung", "risikolebensversicherung") \
            and item.prem_form() == "single":
        return ()
    if product == "kapitallebensversicherung":
        return ((12 * ((m + 10) // 12) + 1, frequency),) if item.event_acts(m) else ()
    return ((m, frequency),)


def agreed_premium_changes(product, item):
    """The pairs of the premium the product's rules agree on the point's columns: the premium
    adjustment, Pflege's *Nachversicherung* behind it (the premium of the conclusion in the
    ratio of the raised *Pflegerente*) and RLV's reinstatement behind it."""
    pairs = ()
    if item.prem_adj_m() != 0 and product in PREMIUM_ADJUSTMENT_PRODUCTS \
            and not {item.prem_form(), item.prem_status()} & PREMIUM_ADJUSTMENT_PRODUCTS[product]:
        pairs = ((item.prem_adj_m(), item.prem_adj_factor_agreed() * item.prem_gross_level_pp()),)
    if product == "pflegerentenversicherung" and item.nv_m() > 0 and item.nv_sum() > 0.0 \
            and item.prem_form() != "single" and item.rente_mth() > 0.0:
        if item.pause_benefit_end_t() < 0:
            assert item.nv_eff_m() == item.nv_m()
        ratio = 1.0 + item.nv_sum() / 12.0 / item.rente_mth()
        pairs = pairs + ((item.nv_eff_m(), item.prem_gross_level_pp() * ratio),)
    if product == "risikolebensversicherung" and item.reinstate_start_mth() >= 0:
        pairs = pairs + ((item.reinstate_m(),
                          item.prem_gross_level_pp() + item.reinstate_prem_add_pp()),)
    return pairs


def in_effect(item, constant, changes, t):
    """The value of the change in effect in month t with the latest month, the later pair at a
    tie; ``constant`` where none is in effect."""
    value, month = constant, 0
    for m, new in changes:
        if item.event_in_effect(m, t) and m >= month:
            value, month = new, m
    return value


def instalments_of(product):
    """``{frequency: instalments a year}`` of the product's *prem_freq_table.csv*."""
    with (PRODUCTS_DIR / product / "prem_freq_table.csv").open(newline="",
                                                                 encoding="utf-8") as f:
        return {row["prem_freq"]: int(row["instalments"]) for row in csv.DictReader(f)}


@pytest.mark.parametrize("product", PRODUCTS)
def test_without_an_event_every_quantity_is_the_constant_of_today(product, product_models):
    model = product_models(product)
    instalments = instalments_of(product) if product in FREQUENCY_PRODUCTS else {}
    without = 0
    for point_id in read_points(PRODUCTS_DIR / product)[1]:
        item = model.Projection[point_id]
        premium = agreed_premium_changes(product, item)
        frequency = (agreed_frequency_changes(product, item)
                     if product in FREQUENCY_PRODUCTS else ())
        without += not premium and not frequency
        assert item.sum_assured_changes() == ()
        assert item.prem_gross_level_pp_changes() == premium, point_id
        assert item.prem_freq_changes() == frequency, point_id
        assert item.policy_term_m_changes() == ()
        for t in months_of(item):
            assert item.sum_assured_mth(t) == item.sum_assured()
            assert type(item.sum_assured_mth(t)) is float
            assert item.prem_gross_level_pp_mth(t) == in_effect(
                item, item.prem_gross_level_pp(), premium, t), (point_id, t)
            assert type(item.prem_gross_level_pp_mth(t)) is float
            assert item.policy_term_m_mth(t) == item.policy_term_m()
            assert type(item.policy_term_m_mth(t)) is int
            if product in FREQUENCY_PRODUCTS:
                expected = in_effect(item, item.prem_freq(), frequency, t)
                assert item.prem_freq_mth(t) == expected, (point_id, t)
                assert item.instalments_mth(t) == instalments[expected]
                assert item.prem_cycle_mth(t) == 12 // instalments[expected]
                if not frequency:
                    assert item.instalments_mth(t) == item.instalments()
                    assert item.prem_cycle_mth(t) == item.prem_cycle()
    assert without


@pytest.mark.parametrize("product", ["kapitallebensversicherung", "basisrente",
                                     "berufsunfaehigkeit"])
def test_a_value_holds_from_its_event_month_on(product, product_models):
    model = product_models(product)
    in_force = 0
    for point_id in read_points(PRODUCTS_DIR / product)[1]:
        item = model.Projection[point_id]
        done = item.duration_m_init()
        past = tuple((m, v) for m, v in ((1, 7.0), (done, 1.0)) if 1 <= m <= done)
        in_force += bool(past)
        t3, t4, t6 = (item.event_t(done + n) for n in (3, 4, 6))
        changes = past + ((done + 3, 2.0), (0, 3.0), (done + 6, 4.0), (done + 6, 5.0),
                          (done + 4, 6.0))
        assert [item.event_value(100.0, changes, t) for t in (t3 - 1, t3, t4, t6, t6 + 1)] == [
            100.0, 2.0, 6.0, 5.0, 5.0]
        assert {item.event_value(100.0, past + ((0, 3.0),), t)
                for t in (0, item.t_start(), item.proj_len() - 1)} == {100.0}
        assert item.event_value("annual", (), item.t_start()) == "annual"
    assert in_force


# The hooks of a rule that agrees one change, 13 policy months after the valuation date.

def _sum_assured_changes():
    return ((duration_m_init() + 13, 2.0 * sum_assured()),)                # noqa: F821


def _prem_gross_level_pp_changes():
    return ((duration_m_init() + 13, 1.5 * prem_gross_level_pp()),)        # noqa: F821


def _prem_freq_changes():
    other = "quarterly" if prem_freq() != "quarterly" else "monthly"     # noqa: F821
    return ((duration_m_init() + 13, other),)                            # noqa: F821


def _policy_term_m_changes():
    return ((duration_m_init() + 13, policy_term_m() + 24),)              # noqa: F821


def _prem_freq_changes_unknown():
    return ((duration_m_init() + 13, "weekly"),)                         # noqa: F821


def test_a_hook_that_agrees_a_change_acts_on_its_quantity_from_its_month():
    product = "risikolebensversicherung"
    model = mx.read_model(PRODUCTS_DIR / product / MODELS[product], name="EventsProbe")
    try:
        space = model.Projection
        space.sum_assured_changes.formula = _sum_assured_changes
        space.prem_gross_level_pp_changes.formula = _prem_gross_level_pp_changes
        space.prem_freq_changes.formula = _prem_freq_changes
        space.policy_term_m_changes.formula = _policy_term_m_changes
        for point_id in read_points(PRODUCTS_DIR / product)[1]:
            item = space[point_id]
            t = item.event_t(item.duration_m_init() + 13)
            assert t >= item.t_start()
            before = (item.sum_assured(), item.prem_gross_level_pp(), item.prem_freq(),
                      item.instalments(), item.prem_cycle(), item.policy_term_m())
            assert (item.sum_assured_mth(t - 1), item.prem_gross_level_pp_mth(t - 1),
                    item.prem_freq_mth(t - 1), item.instalments_mth(t - 1),
                    item.prem_cycle_mth(t - 1), item.policy_term_m_mth(t - 1)) == before
            frequency = "quarterly" if item.prem_freq() != "quarterly" else "monthly"
            for month in (t, t + 1):
                assert item.sum_assured_mth(month) == 2.0 * item.sum_assured()
                assert item.prem_gross_level_pp_mth(month) == 1.5 * item.prem_gross_level_pp()
                assert item.prem_freq_mth(month) == frequency
                assert item.instalments_mth(month) == {"quarterly": 4, "monthly": 12}[frequency]
                assert item.prem_cycle_mth(month) == {"quarterly": 3, "monthly": 1}[frequency]
                assert item.policy_term_m_mth(month) == item.policy_term_m() + 24
        space.prem_freq_changes.formula = _prem_freq_changes_unknown
        item = space[1]
        assert item.prem_freq_mth(item.t_start()) == item.prem_freq()
        with pytest.raises(Exception) as raised:
            item.prem_freq_mth(item.event_t(item.duration_m_init() + 13))
        assert raised_value_error(raised, "invalid prem_freq weekly")
    finally:
        model.close()
