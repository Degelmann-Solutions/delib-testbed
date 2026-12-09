"""The movements of the accounts and the further exits (``docs/core.md``, "The account
movements and the further exits").

- Empty lists: on every shipped point that states no agreed event a product books
  ``account_move_columns()`` and ``exit_other_columns()`` are ``()``, no column is paid into
  (``payment_columns()`` is ``()``), and the result columns of the schema the lists may pay
  into give 0.0 in every month where the product derives the core's cell. The klassische RV
  books one entry of its own (``OWN_MOVES``), the administration charge on the
  *Ansammlungsguthaben* at the end of the policy year, a booking inside the contract without
  a payment and without a movement of the guarantee: on a point whose ``av_sur_pp_init`` is 0
  it is 0 in every year, on any other it is ``charge_admin_sur_av_ann`` of
  ``param_tariff_type.csv`` times the balance before it, the opening balance of the year and
  its surplus credit, negative, while the accounts are open, and 0 after.
- The entries of the agreed events: on a shipped point whose agreed event acts, the rules of
  the klassische RV, the Indexpolice and the Riester-Rente (a top-up or *Zuzahlung*, a
  withdrawal, its repayment, a transfer in, a transfer out) and of RLV (the surrender of a
  paid-up contract below its minimum, the exchange into a capital-forming insurance) add
  their entries behind those above (``AGREED_MOVES``, ``AGREED_EXITS``), each with its
  cell, account, timing, column and movement of the guarantee, and on no other point;
  ``payment_columns()`` names the columns of the entries in their order, and a result column
  of the schema the lists may pay into publishes ``column_payment`` where it is among them
  and 0.0 in every month where not.
- The sums: on a model of RLV read for the test alone, which derives the core's count
  recursion, premium and statement, on a new-business point and one in force, and whose
  fixture gives it an account, a movement at the
  start of the policy year paid into ``premiums``, one at its end without a payment, both in
  every period, and a further exit at a monthly rate with a payment in ``premiums``: the sums
  per account and timing are the amounts, the guarantee sum the amount that moves it, the
  movements fall in the first and the last month of the policy year, the payments are the
  amount times the count of their month, the further exits are the survivors of the deaths
  and the lapses times the rate, the count recursion subtracts them, ``premiums`` and
  ``net_cf`` carry the payments and ``check_net_cf`` holds.
- The origin of the periods: on every product as shipped period 0 of the accounts starts
  at the start of policy year 0, ``account_move_origin_mth()`` is ``-clock_offset_mth()``
  where the product derives it, so the movements of period k fall in the first and the last
  month of policy year k, where the product keeps the core's grid; FRV, whose account is
  monthly, overrides the grid, and its periods and months name each other; on the model of RLV with the origin moved to a month inside the
  policy year, the movements of period k fall twelve months apart from that month on and
  the period of a month is the year from the origin it lies in.
- Refusals: an account the product does not name, a timing other than ``start`` and ``end``
  and an exit outside the list raise ``ValueError``.

The fixture amounts are settings of this test; the model is read for the test alone and
closed after it.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, raised_value_error, read_layer, read_points

PRODUCTS = sorted(MODELS)
RLV = "risikolebensversicherung"
# The result columns of the schema the lists may pay into, whose core cells read them.
PAID_COLUMNS = ("claims_partial", "transfer_in", "transfer_out", "fees_event")
# The entries of the account movements a product books by a rule of its own, by name: the
# account, the timing, the column paid into and whether it moves the guarantee, and its cell.
# RV takes its administration charge on the Ansammlungsguthaben
# (products/klassische_rentenversicherung/technical-notes.md).
OWN_MOVES = {"klassische_rentenversicherung": {
    "admin_av_sur": ("admin_av_sur_pp", "av_sur", "end", "", False)}}


def agreed(month, amount=None, allowed=False):
    """Whether the agreed event of the read cell ``month`` acts on a point (``event_acts``,
    ``docs/core.md``, "The agreed events"), its amount, where it has one, above 0.0, and, for
    a transfer out, ``transfer_allowed()`` 1."""
    def acts(item):
        return (item.event_acts(getattr(item, month)())
                and (amount is None or getattr(item, amount)() > 0.0)
                and (not allowed or item.transfer_allowed() == 1))
    return acts


def wd_column(item):
    """The column of Riester's agreed withdrawal: ``claims_va`` for a Versorgungsausgleich,
    else ``claims_partial``."""
    return "claims_va" if item.wd_kind() == "versorgungsausgleich" else "claims_partial"


TOPUP = agreed("topup_m", "topup_amount")
WD = agreed("wd_m", "wd_amount")
TRANSFER_IN = agreed("transfer_in_m", "transfer_in_amount")
TRANSFER_OUT = agreed("transfer_out_m", allowed=True)
# The entries the products book behind the core's and their own where an agreed event of the
# point acts, in the order of the list, by name: the cell of the amount, the account, the
# timing, the column paid into (a function of the point where the point chooses it), whether
# it moves the guarantee, and when the entry is named. Each is the rule of the product's
# technical notes: RV's top-up, withdrawal and transfer in, the Indexpolice's Zuzahlung,
# Teilentnahme and Übertragung, Riester's transfer in, withdrawal of capital, its repayment
# and Zuzahlung.
AGREED_MOVES = {
    "klassische_rentenversicherung": (
        ("topup", "topup_pp", "av", "start", "premiums", True, TOPUP),
        ("topup_cost", "topup_cost_pp", "av", "start", "", False, TOPUP),
        ("withdrawal", "wd_pp", "av", "end", "claims_partial", True, WD),
        ("transfer_in", "transfer_in_pp", "av", "start", "transfer_in", True, TRANSFER_IN)),
    "indexpolice": (
        ("topup_guar", "topup_guar_pp", "av", "start", "premiums", True, TOPUP),
        ("topup_rest", "topup_rest_pp", "av", "start", "premiums", False, TOPUP),
        ("topup_cost", "topup_cost_pp", "av", "start", "", False, TOPUP),
        ("withdrawal", "wd_pp", "av", "end", "claims_partial", True, WD),
        ("transfer_in_guar", "transfer_in_guar_pp", "av", "start", "transfer_in", True,
         TRANSFER_IN),
        ("transfer_in_rest", "transfer_in_rest_pp", "av", "start", "transfer_in", False,
         TRANSFER_IN)),
    "riester_rente": (
        ("transfer_in", "transfer_in_pp", "dk", "start", "transfer_in", True, TRANSFER_IN),
        ("transfer_in_pool", "transfer_in_pp", "pool_gefoerdert", "start", "", False,
         TRANSFER_IN),
        ("withdrawal", "wd_pp", "dk", "end", wd_column, True, WD),
        ("withdrawal_pool", "wd_pp", "pool_gefoerdert", "end", "", False, WD),
        ("wd_repay", "wd_repay_pp", "dk", "start", "premiums", True,
         agreed("wd_repay_m", "wd_repay_amount")),
        ("wd_repay_pool", "wd_repay_pp", "pool_gefoerdert", "start", "", False,
         agreed("wd_repay_m", "wd_repay_amount")),
        ("topup", "topup_pp", "dk", "start", "premiums", True, TOPUP),
        ("topup_pool", "topup_pp", "pool_ungefoerdert", "start", "", False, TOPUP),
        ("topup_cost", "topup_cost_pp", "dk", "start", "", False, TOPUP)),
}
# The further exits the products name where an agreed event of the point acts or a rule's
# state holds, in the order of the list, by name: the cell of the rate, the cell of the
# payment, the column paid into and when the exit is named. The transfer out of RV, the
# Indexpolice and the Riester-Rente; RLV's surrender of a paid-up contract below its minimum
# sum and its agreed exchange into a capital-forming insurance, which pays nothing.
AGREED_EXITS = {
    "klassische_rentenversicherung": (
        ("transfer_out", "transfer_out_rate", "transfer_out_pp", "transfer_out", TRANSFER_OUT),),
    "indexpolice": (
        ("transfer_out", "transfer_out_rate", "transfer_out_pp", "transfer_out", TRANSFER_OUT),),
    "riester_rente": (
        ("transfer_out", "transfer_out_rate", "transfer_out_pp", "transfer_out", TRANSFER_OUT),),
    "risikolebensversicherung": (
        ("pup_surrender", "pup_surrender_rate", "pup_surrender_pp", "claims_surrender",
         lambda item: item.pup_surrendered()),
        ("convert", "convert_rate", "convert_pp", "", agreed("convert_m"))),
}


def agreed_entries(product, item):
    """The names of the entries of both lists that an agreed event of ``item`` adds, the
    account movements first."""
    return ([entry[0] for entry in AGREED_MOVES.get(product, ()) if entry[-1](item)]
            + [entry[0] for entry in AGREED_EXITS.get(product, ()) if entry[-1](item)])

START, END, RATE, PAYMENT = 2.5, -0.75, 0.001, 3.0
# The shipped points of RLV the sums are read on: a new-business point and one in force.
POINTS = (7, 8)

FIXTURE = {
    "accounts": 'def accounts():\n    return ("acct",)\n',
    "fixture_start_pp": "def fixture_start_pp(k):\n    return %r\n" % START,
    "fixture_end_pp": "def fixture_end_pp(k):\n    return %r\n" % END,
    "fixture_rate": "def fixture_rate(t):\n    return %r\n" % RATE,
    "fixture_payment": "def fixture_payment(t):\n    return %r\n" % PAYMENT,
    "account_move_columns": (
        "def account_move_columns():\n"
        '    return (("start", fixture_start_pp, "acct", "start", "premiums", True),\n'
        '            ("end", fixture_end_pp, "acct", "end", "", False))\n'),
    "exit_other_columns": (
        "def exit_other_columns():\n"
        '    return (("exit", fixture_rate, fixture_payment, "premiums"),)\n'),
}


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_lists_are_empty_and_pay_nothing(product, product_models):
    space = product_models(product).Projection
    for point_id in read_points(PRODUCTS_DIR / product)[1]:
        item = space[point_id]
        own = OWN_MOVES.get(product, {})
        moves = [entry for entry in AGREED_MOVES.get(product, ()) if entry[-1](item)]
        exits = [entry for entry in AGREED_EXITS.get(product, ()) if entry[-1](item)]
        entries = item.account_move_columns()
        assert ([entry[0] for entry in entries]
                == list(own) + [entry[0] for entry in moves]), (product, point_id)
        expected = dict(own)
        for name, cell, account, timing, column, guarantee, _acts in moves:
            column = column if isinstance(column, str) else column(item)
            expected[name] = (cell, account, timing, column, guarantee)
        for name, cell, account, timing, column, guarantee in entries:
            assert (cell.__self__.name, account, timing, column, guarantee) == expected[name]
        if own:
            own_charge_of_rv(item)
        named = item.exit_other_columns()
        assert [entry[0] for entry in named] == [entry[0] for entry in exits], (product,
                                                                                point_id)
        for (name, rate, payment, column), entry in zip(named, exits):
            assert (rate.__self__.name, payment.__self__.name, column) == entry[1:4]
        paid = []
        for column in [e[4] for e in entries] + [e[3] for e in named]:
            if column and column not in paid:
                paid.append(column)
        assert item.payment_columns() == tuple(paid), (product, point_id)
        for column in (c for c in PAID_COLUMNS if space.cells[c]._is_derived()):
            for t in range(item.t_start(), item.proj_len()):
                value = item.column_payment(t, column) if column in paid else 0.0
                assert item.cells[column](t) == value, (product, point_id, column, t)


def own_charge_of_rv(item):
    """RV's administration charge on the *Ansammlungsguthaben* in every year of the point."""
    rows = read_layer(PRODUCTS_DIR / "klassische_rentenversicherung" / "param_tariff_type.csv")
    rate = float(rows.loc[rows["item"] == "charge_admin_sur_av_ann", "value"].item())
    opening = float(item.model_point()["av_sur_pp_init"])
    for k in range(item.k_start(), item.proj_len_y()):
        charge = item.admin_av_sur_pp(k)
        if opening <= 0.0 or not item.accounts_open(k):
            assert charge == 0.0, k
        else:
            assert charge == -rate * (item.av_sur_pp(k) + item.bonus_credited_pp(k)), k
        if not any(entry[5] for entry in item.account_move_columns()):
            assert item.account_move_guar_pp(k) == 0.0, k


@pytest.fixture(scope="module")
def moved():
    model = mx.read_model(PRODUCTS_DIR / RLV / MODELS[RLV], name="AccountMovesRlv")
    space = model.Projection
    for name, formula in FIXTURE.items():
        if name in space.cells:
            space.cells[name].formula = formula
        else:
            space.new_cells(name=name, formula=formula)
    yield model
    model.close()


def test_the_sums_follow_the_entries(moved, product_models):
    shipped = product_models(RLV).Projection
    for point_id in POINTS:
        item, as_shipped = moved.Projection[point_id], shipped[point_id]
        assert item.payment_columns() == ("premiums",)
        for k in range(item.k_start(), item.proj_len_y()):
            assert item.account_move_pp(k, "acct", "start") == START
            assert item.account_move_pp(k, "acct", "end") == END
            assert item.account_move_guar_pp(k) == START
        assert item.pols_if(item.t_start()) == as_shipped.pols_if(item.t_start())
        for t in range(item.t_start(), item.proj_len()):
            left = item.pols_if_at(t, "AFT_DEATH") - item.pols_lapse(t)
            assert item.pols_exit_other(t) == left * RATE
            assert item.pols_exit_other(t, "exit") == left * RATE
            assert item.pols_if(t + 1) == (item.pols_if(t) - item.pols_death(t)
                                           - item.pols_lapse(t) - item.pols_exit_other(t)
                                           - item.pols_maturity(t))
            start = item.account_move_period(t, "start")
            moves = START * item.pols_if(t) if start >= 0 else 0.0
            assert (start >= 0) == (item.duration_mth(t) % 12 == 0)
            assert (item.account_move_period(t, "end") >= 0) == item.is_anniv(t)
            assert item.account_move_cf(t, "premiums") == moves
            exits = PAYMENT * item.pols_exit_other(t, "exit")
            assert item.exit_other_payment(t, "premiums") == exits
            assert item.premiums(t) == (item.prem_inst_pp(t) * item.pols_prem(t)
                                        + (moves - exits))
            out = item.premiums(t) + item.income_other(t)
            for kind in item.claim_kinds():
                out = out - item.claims(t, kind)
            out = out - item.annuity_outgo(t) - item.expenses(t) - item.commissions(t)
            assert item.net_cf(t) == out
        assert item.check_net_cf()


@pytest.mark.parametrize("product", PRODUCTS)
def test_period_0_starts_at_the_origin(product, product_models):
    space = product_models(product).Projection
    for point_id in read_points(PRODUCTS_DIR / product)[1]:
        item = space[point_id]
        origin = item.account_move_origin_mth()
        if space.cells["account_move_origin_mth"]._is_derived():
            assert origin == -item.clock_offset_mth()
        if not space.cells["account_move_month"]._is_derived():
            # a product whose accounts count in other periods (FRV's months) overrides the
            # grid; its periods and months still name each other.
            for k in range(item.t_start(), item.t_start() + 3):
                for timing in ("start", "end"):
                    month = item.account_move_month(k, timing)
                    assert item.account_move_period(month, timing) == k
            continue
        for k in range(item.k_start(), item.k_start() + 3):
            assert item.account_move_month(k, "start") == origin + 12 * k
            assert item.account_move_month(k, "end") == origin + 12 * k + 11


def test_a_moved_origin_moves_the_periods(moved):
    space = moved.Projection
    formula = space.cells["account_move_origin_mth"].formula
    space.cells["account_move_origin_mth"].formula = (
        "def account_move_origin_mth():\n    return 5\n")
    try:
        item = space[POINTS[0]]
        for t in range(max(item.t_start(), 5), item.t_start() + 40):
            start, end = item.account_move_period(t, "start"), item.account_move_period(t, "end")
            assert (start >= 0) == ((t - 5) % 12 == 0)
            assert (end >= 0) == ((t - 5) % 12 == 11)
            if start >= 0:
                assert start == (t - 5) // 12
                assert item.account_move_month(start, "start") == t
    finally:
        space.cells["account_move_origin_mth"].formula = formula


def test_an_unknown_account_timing_or_exit_is_refused(moved):
    item = moved.Projection[1]
    k, t = item.k_start(), item.t_start()
    for call, message in ((lambda: item.account_move_pp(k, "other", "start"), "invalid account"),
                          (lambda: item.account_move_pp(k, "acct", "middle"), "invalid timing"),
                          (lambda: item.account_move_month(k, "middle"), "invalid timing"),
                          (lambda: item.pols_exit_other(t, "other"), "invalid exit")):
        with pytest.raises(Exception) as raised:
            call()
        assert raised_value_error(raised, message)
