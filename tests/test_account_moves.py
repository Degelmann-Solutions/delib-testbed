"""The account movements and the further exits in the klassische Rentenversicherung, the
Basisrente, the Riester-Rente, the Indexpolice and the fondsgebundene RV (``docs/core.md``, "The account movements and the further exits", "Who books
the movements").

The core holds both as open lists, empty on every shipped point
(``tests/test_core_account_moves.py``); RV's accounts, its count and every check that
balances an account, the count or the cash flow read the core's sums. The oracle runs a
scratch copy of the core and RV (the copy of the product folder follows the core's
symlinks), run against run, never against a stored number:

- *a fixture entry:* the copy's ``Projection`` names a *Zuzahlung* at the start of the first
  projected policy year paid into ``premiums`` and moving the guarantee, a fee at its end
  kept from the account without a payment, and a further exit in the first projected month
  at a rate with a payment into ``claims_partial``, each alone and all three together; each
  copy runs, every check true, and its file is not the file of the run as shipped, also
  under the runner's ``--engine modelx`` with all three;
- *the lists named as shipped:* a copy whose ``Projection`` overrides both lists with RV's
  own entry alone, the administration charge on the *Ansammlungsguthaben*
  (``tests/test_core_account_moves.py``, ``OWN_MOVES``), runs, every check true, and writes the
  file of the run as shipped but the frames of the shipped points whose agreed events RV books
  as entries of the lists (a top-up, a withdrawal, a transfer in or out; ``AGREED_MOVES``,
  ``AGREED_EXITS`` there), which the copy leaves out; a copy whose lists are named empty runs,
  every check true, and its file differs from the file of the run as shipped in the frames of
  those points and of the points whose ``av_sur_pp_init`` is above 0 alone, the points the
  charge falls on;
- *read as a model* with all three entries, on every shipped point: the *Deckungskapital*
  after the premium rises by the *Zuzahlung* and after the interest by it with the
  *Rechnungszins* of the year less the fee, the premiums paid back on death by the
  *Zuzahlung*, the premium of the first month by it times the count, the exits are the
  survivors of the deaths and the lapses times the rate, the count of the next month falls
  by them, their payment stands in ``claims_partial``, nothing moves in a year after the
  *Rentenbeginn*, and every check is true.

The Basisrente runs the same oracle with a *Zuzahlung* at the start of the first
projected year paid into ``premiums`` and flagged as moving the guarantee, a fee at its end,
and a further exit with a payment into ``transfer_out``, all three together, under both
engines, and a copy whose lists are named empty; read as a model with all three, on every
shipped point in the *Aufschubphase* the paying *Deckungskapital* per policy rises by the
*Zuzahlung* after the premium and by it with the year's credited rate less the fee after the
interest, the premium-free block by the same amounts times its count, the premium of the
first month by the *Zuzahlung* times the count, the exits of the two ledgers are the
survivors of the deaths times the rate and sum to the core's exits, the count of the next
month falls by them and ``transfer_out`` carries their payment; on a point in payment no
movement falls; and every check is true.

The Riester-Rente runs it with a *Zuzahlung* into the *Deckungskapital* at the start of the
first projected year paid into ``premiums`` and moving the *Beitragsgarantie*, booked beside
it in the unsubsidised pool, a fee at its end and a further exit paid into
``claims_partial``, under both engines, and a copy whose lists are named empty; read as a
model, on every shipped point in accumulation the *Deckungskapital* of the next year rises
by the *Zuzahlung* with the *Rechnungszins* less the fee, the whole account by it with the
declared rate less the fee, the guarantee and the unsubsidised pool by the *Zuzahlung*, the
premium of the first month by it times the count, the exits are the survivors of the deaths
and the lapses times the rate, the count of the next month falls by them and
``claims_partial`` carries their payment; and every check is true.

The Indexpolice runs it with a *Zuzahlung* into the *Deckungskapital* at the start of the
first projected policy year paid into ``premiums`` and moving the guaranteed capital, a fee at
its end and a further exit paid into ``claims_partial``, under both engines, and a copy whose
lists are named empty; read as a model, on every shipped point the account and its § 169
shadow rise by the *Zuzahlung* after the premium and by it, less the reserve charge, with the
year's interest, less the fee, after the interest, the guaranteed capital of the next year by
the *Zuzahlung*, the premium of the first month by it times the count, the exits are the
survivors of the deaths and the lapses times the rate, the count of the next month falls by
them and ``claims_partial`` carries their payment; and every check is true.

The fondsgebundene RV runs it on its monthly account, the period a month of the frame, with
a *Zuzahlung* into the *Fondsguthaben* in the first projected month paid into ``premiums``
and moving the *Beitragsrückgewähr*, a fee at its end and a further exit paid into
``transfer_out``, under both engines, and a copy whose lists are named empty; read as a
model, on every shipped point the fund after the premium rises by the *Zuzahlung* with the
month's return, after the *Teilentnahme* by it less the fund-based charge, the
*Garantiegebühr* where the point's ``guarantee_fee_ann`` is above 0, and the fee, the
premiums paid back on death and the premium of the month by the *Zuzahlung*, the latter
times the count, the exits are the survivors of the deaths and the lapses times the rate,
the count of the next month falls by them, they release the closing fund, ``transfer_out``
carries their payment and the insurer's strain is the payment less the fund; and every check
is true.

A copy of the Basisrente, the Riester-Rente, the Indexpolice or the fondsgebundene RV whose
lists are named empty writes the file of the run as shipped but the frames of the shipped
points whose agreed events the product books as entries of the lists, which the copy leaves
out.

The amounts of the fixtures are settings of this test; the copies change no shipped point.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, load_tool, once_per_session, parse_output,
                     product_copy, read_points)
from test_core_account_moves import OWN_MOVES, agreed_entries
from test_schema_second_run import differing, frames
from test_event_form import add_cells, projection_file

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

RV = "klassische_rentenversicherung"
BASIS = "basisrente"
RIESTER = "riester_rente"
INDEX = "indexpolice"
FRV = "fondsgebundene_rentenversicherung"

# The fixture amounts: the Zuzahlung and the fee per policy, the monthly rate of the exit and
# its payment per exit.
TOPUP, FEE, RATE, PAYMENT = 1500.0, 40.0, 0.002, 2500.0

AMOUNTS = f'''

def fixture_topup_pp(k):
    """The Zuzahlung of the fixture, in the first projected policy year."""
    return {TOPUP!r} if k == k_start() else 0.0


def fixture_fee_pp(k):
    """The fee of the fixture, kept from the account at the end of the first projected year."""
    return -{FEE!r} if k == k_start() else 0.0


def fixture_exit_rate(t):
    """The monthly rate of the fixture exit, in the first projected month."""
    return {RATE!r} if t == t_start() else 0.0


def fixture_exit_payment(t):
    """The payment per exit of the fixture."""
    return {PAYMENT!r}
'''

TOPUP_ENTRY = '("topup", fixture_topup_pp, "av", "start", "premiums", True)'
FEE_ENTRY = '("fee", fixture_fee_pp, "av", "end", "", False)'
EXIT_ENTRY = '("exit", fixture_exit_rate, fixture_exit_payment, "claims_partial")'

BASIS_TOPUP = '("topup", fixture_topup_pp, "av", "start", "premiums", True)'
BASIS_FEE = '("fee", fixture_fee_pp, "av", "end", "", False)'
BASIS_EXIT = '("exit", fixture_exit_rate, fixture_exit_payment, "transfer_out")'

RIESTER_TOPUP = '("topup", fixture_topup_pp, "dk", "start", "premiums", True)'
RIESTER_POOL = '("topup_pool", fixture_topup_pp, "pool_ungefoerdert", "start", "", False)'
RIESTER_FEE = '("fee", fixture_fee_pp, "dk", "end", "", False)'
# RV's own entry, the administration charge on the Ansammlungsguthaben, as the product books it
RV_OWN = tuple('("%s", %s, "%s", "%s", "%s", %s)' % (name, cell, account, timing, column, moves)
               for name, (cell, account, timing, column, moves)
               in OWN_MOVES[RV].items())


def lists(moves=(), exits=()):
    """The cells of the two lists with the entries named."""
    return f'''

def account_move_columns():
    """The movements of the fixture.

    Override reason: the test sets movements of the accounts, tests/test_account_moves.py
    """
    return ({"".join(entry + ", " for entry in moves)})


def exit_other_columns():
    """The further exits of the fixture.

    Override reason: the test sets a further exit, tests/test_account_moves.py
    """
    return ({"".join(entry + ", " for entry in exits)})
'''


INDEX_ALL = AMOUNTS + lists(moves=(TOPUP_ENTRY, FEE_ENTRY), exits=(EXIT_ENTRY,))
# FRV's account is monthly: the period of a movement is the month, so the fixture's movements
# fall in the first projected month.
FRV_AMOUNTS = AMOUNTS.replace("k == k_start()", "k == t_start()").replace(
    "first projected policy year", "first projected month").replace(
    "end of the first projected year", "end of the first projected month")
FRV_ALL = FRV_AMOUNTS + lists(moves=(TOPUP_ENTRY, FEE_ENTRY), exits=(BASIS_EXIT,))
BASIS_ALL = AMOUNTS + lists(moves=(BASIS_TOPUP, BASIS_FEE), exits=(BASIS_EXIT,))
RIESTER_ALL = AMOUNTS + lists(moves=(RIESTER_TOPUP, RIESTER_POOL, RIESTER_FEE),
                              exits=(EXIT_ENTRY,))


# case -> (the product, the cells put into its Projection, the runner's further arguments,
# what the run gives: "changed", every check true and another file; "same", every check
# true and the file of the run as shipped but the frames of the shipped points whose agreed
# events the product books as entries of the lists (``agreed_entries`` of
# tests/test_core_account_moves.py), which the copy's lists leave out; "charged", the same
# and another frame on the points RV's own charge falls on).
RUN_CASES = {
    "topup": (RV, AMOUNTS + lists(moves=(TOPUP_ENTRY,)), [], "changed"),
    "fee": (RV, AMOUNTS + lists(moves=(FEE_ENTRY,)), [], "changed"),
    "exit": (RV, AMOUNTS + lists(exits=(EXIT_ENTRY,)), [], "changed"),
    "all": (RV, AMOUNTS + lists(moves=(TOPUP_ENTRY, FEE_ENTRY), exits=(EXIT_ENTRY,)), [],
            "changed"),
    "all-modelx": (RV, AMOUNTS + lists(moves=(TOPUP_ENTRY, FEE_ENTRY), exits=(EXIT_ENTRY,)),
                   ["--engine", "modelx"], "changed"),
    "empty": (RV, lists(), [], "charged"),
    "own": (RV, lists(moves=RV_OWN), [], "same"),
    "basis-all": (BASIS, BASIS_ALL, [], "changed"),
    "basis-all-modelx": (BASIS, BASIS_ALL, ["--engine", "modelx"], "changed"),
    "basis-empty": (BASIS, lists(), [], "same"),
    "riester-all": (RIESTER, RIESTER_ALL, [], "changed"),
    "riester-all-modelx": (RIESTER, RIESTER_ALL, ["--engine", "modelx"], "changed"),
    "riester-empty": (RIESTER, lists(), [], "same"),
    "index-all": (INDEX, INDEX_ALL, [], "changed"),
    "index-all-modelx": (INDEX, INDEX_ALL, ["--engine", "modelx"], "changed"),
    "index-empty": (INDEX, lists(), [], "same"),
    "frv-all": (FRV, FRV_ALL, [], "changed"),
    "frv-all-modelx": (FRV, FRV_ALL, ["--engine", "modelx"], "changed"),
    "frv-empty": (FRV, lists(), [], "same"),
}


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: one scratch copy per case with
    its fixture, run in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=6) as pool:
            for case, (product, text, args, _what) in RUN_CASES.items():
                folder = product_copy(base, product, case)
                add_cells(projection_file(folder, product), text)
                out = base / f"{case}-out"
                started[case] = pool.submit(run_cache.run, ROOT, str(folder), out, args=args,
                                            timeout=1800), out / "result_cf.csv"
            results = {}
            for case, (future, path) in started.items():
                done = future.result()
                results[case] = (done.returncode, parse_output(done.stdout), done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "account-moves", run)


@pytest.mark.parametrize("case", sorted(RUN_CASES))
def test_a_copy_with_entries_runs_as_its_case_says(runs, case_runs, case, product_models):
    product, _text, _args, what = RUN_CASES[case]
    code, output, stderr, path = case_runs[case]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[product]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["model points"] == shipped_output["model points"]
    assert output["checks"] == "all true"
    if what == "changed":
        assert path.read_bytes() != shipped_path.read_bytes()
    else:
        # the entries the product books on the agreed events of its shipped points fall out
        space = product_models(product).Projection
        points = read_points(ROOT / "products" / product)[1]
        expected = {point_id for point_id in points if agreed_entries(product, space[point_id])}
        if what == "charged":
            columns, rows = read_points(ROOT / "products" / product)
            charged = {point_id for point_id, row in rows.items()
                       if float(row[columns.index("av_sur_pp_init")]) > 0.0}
            assert charged
            expected |= charged
        if expected:
            assert (differing(frames(shipped_path.read_bytes()), frames(path.read_bytes()))
                    == sorted(expected))
        else:
            assert path.read_bytes() == shipped_path.read_bytes()


# --------------------------------------------------------------------------- read as a model

def close(a, b, scale=1.0):
    return abs(a - b) <= 1e-9 * max(1.0, abs(scale))


def check_cells(item):
    return [name for name in item.cells
            if name.startswith("check_") and not item.cells[name].parameters]


def read_with(product, name, source):
    """The product read as a model of its own, with the cells of ``source`` put into its
    ``Projection``."""
    model = mx.read_model(ROOT / "products" / product / MODELS[product], name=name)
    space = model.Projection
    for block in source.strip().split("\n\n\n"):
        cell = block.split("(", 1)[0].removeprefix("def ").strip()
        if cell in space.cells:
            space.cells[cell].formula = block
        else:
            space.new_cells(name=cell, formula=block)
    return model


def test_the_accounts_the_count_and_the_statement_take_the_entries(product_models):
    shipped = product_models(RV).Projection
    model = mx.read_model(ROOT / "products" / RV / MODELS[RV], name="AccountMovesRv")
    try:
        space = model.Projection
        source = AMOUNTS + lists(moves=(TOPUP_ENTRY, FEE_ENTRY), exits=(EXIT_ENTRY,))
        for block in source.strip().split("\n\n\n"):
            name = block.split("(", 1)[0].removeprefix("def ").strip()
            if name in space.cells:
                space.cells[name].formula = block
            else:
                space.new_cells(name=name, formula=block)
        for point_id in read_points(ROOT / "products" / RV)[1]:
            item, as_shipped = space[point_id], shipped[point_id]
            k, t = item.k_start(), item.t_start()
            assert t == 12 * k and k < item.aufschub_y()
            assert item.payment_columns() == ("premiums", "claims_partial")
            before = as_shipped.av_pp_at(k, "AFT_PREM")
            assert close(item.av_pp_at(k, "AFT_PREM") - before, TOPUP, before)
            after = as_shipped.av_pp_at(k, "AFT_INT")
            moved = TOPUP * (1.0 + item.int_rate("res")) - FEE
            assert close(item.av_pp_at(k, "AFT_INT") - after, moved, after)
            assert item.av_sur_pp(k) == as_shipped.av_sur_pp(k)
            assert close(item.prem_cum_pp(k + 1) - as_shipped.prem_cum_pp(k + 1), TOPUP,
                         as_shipped.prem_cum_pp(k + 1))
            assert item.pols_if(t) == as_shipped.pols_if(t)
            assert close(item.premiums(t) - as_shipped.premiums(t), TOPUP * item.pols_if(t),
                         as_shipped.premiums(t))
            left = item.pols_if(t) - item.pols_death(t) - item.pols_lapse(t)
            exits = item.pols_exit_other(t)
            assert exits == left * RATE
            assert close(as_shipped.pols_if(t + 1) - item.pols_if(t + 1), exits)
            assert item.claims_partial(t) == PAYMENT * exits
            assert item.claims_partial(t + 1) == 0.0
            n = item.aufschub_y()
            assert not item.accounts_open(n)
            assert item.account_move_pp(n, "av", "start") == 0.0
            assert item.account_move_period(12 * n, "start") == -1
            assert "check_av_roll_fwd" in check_cells(item)
            for check in check_cells(item):
                assert item.cells[check](), (point_id, check)
    finally:
        model.close()


def test_basis_s_stocks_count_and_statement_take_the_entries(product_models):
    shipped = product_models(BASIS).Projection
    model = read_with(BASIS, "AccountMovesBasis", BASIS_ALL)
    try:
        space = model.Projection
        for point_id in read_points(ROOT / "products" / BASIS)[1]:
            item, as_shipped = space[point_id], shipped[point_id]
            assert item.t_start() == 0 and item.k_start() == 0
            assert item.payment_columns() == ("premiums", "transfer_out")
            t = 0
            if item.k_conv() > 0:
                before = as_shipped.av_pp_at(0, "AFT_PREM")
                assert close(item.av_pp_at(0, "AFT_PREM") - before, TOPUP, before)
                rate = item.cred_rate(0) - item.param("charge_admin_av_ann")
                moved = TOPUP * (1.0 + rate) - FEE
                after = as_shipped.av_pp_at(0, "AFT_INT")
                assert close(item.av_pp_at(0, "AFT_INT") - after, moved, after)
                paidup = item.pols_paidup(0)
                before = as_shipped.av_pu_at(0, "AFT_PREM")
                assert close(item.av_pu_at(0, "AFT_PREM") - before, TOPUP * paidup, before)
                after = as_shipped.av_pu_at(0, "AFT_INT")
                assert close(item.av_pu_at(0, "AFT_INT") - after, moved * paidup, after)
                assert close(item.premiums(t) - as_shipped.premiums(t),
                             TOPUP * item.pols_if(t), as_shipped.premiums(t))
            else:
                assert not item.accounts_open(0)
                assert item.account_move_pp(0, "av", "start") == 0.0
                assert item.premiums(t) == as_shipped.premiums(t)
            assert item.pols_if(t) == as_shipped.pols_if(t)
            surv = 1.0 - item.mort_rate_mth(t)
            assert item.pols_exit_paying(t) == item.pols_paying(t) * surv * RATE
            assert item.pols_exit_paidup(t) == item.pols_paidup(t) * surv * RATE
            exits = item.pols_exit_other(t)
            assert close(item.pols_exit_paying(t) + item.pols_exit_paidup(t), exits)
            assert close(as_shipped.pols_if(t + 1) - item.pols_if(t + 1), exits)
            assert item.transfer_out(t) == PAYMENT * exits
            assert item.transfer_out(t + 1) == 0.0
            n = max(item.k_conv(), 0)
            assert not item.accounts_open(n)
            assert item.account_move_period(12 * n, "start") == -1
            for check in check_cells(item):
                assert item.cells[check](), (point_id, check)
    finally:
        model.close()


def test_riester_s_accounts_guarantee_pools_count_and_statement_take_the_entries(
        product_models):
    shipped = product_models(RIESTER).Projection
    model = read_with(RIESTER, "AccountMovesRiester", RIESTER_ALL)
    try:
        space = model.Projection
        for point_id in read_points(ROOT / "products" / RIESTER)[1]:
            item, as_shipped = space[point_id], shipped[point_id]
            assert item.t_start() == 0 and item.k_start() == 0
            assert item.payment_columns() == ("premiums", "claims_partial")
            t = 0
            if item.k_conv() > 0:
                after = as_shipped.dk_pp(1)
                dk = TOPUP * (1.0 + item.int_rate("res")) - FEE
                assert close(item.dk_pp(1) - after, dk, after)
                after = as_shipped.av_total_pp(1)
                total = TOPUP * (1.0 + item.decl_rate(0)) - FEE
                assert close(item.av_total_pp(1) - after, total, after)
                assert close(item.guar_pp(1) - as_shipped.guar_pp(1), TOPUP,
                             as_shipped.guar_pp(1))
                assert close(item.pool_ungefoerdert_pp(0) - as_shipped.pool_ungefoerdert_pp(0),
                             TOPUP, as_shipped.pool_ungefoerdert_pp(0))
                assert item.pool_gefoerdert_pp(0) == as_shipped.pool_gefoerdert_pp(0)
                assert close(item.premiums(t) - as_shipped.premiums(t),
                             TOPUP * item.pols_if(t), as_shipped.premiums(t))
            else:
                assert not item.accounts_open(0)
                assert item.premiums(t) == as_shipped.premiums(t)
            assert item.pols_if(t) == as_shipped.pols_if(t)
            left = item.pols_if_at(t, "AFT_DEATH") - item.pols_lapse(t)
            exits = item.pols_exit_other(t)
            assert exits == left * RATE
            assert close(as_shipped.pols_if(t + 1) - item.pols_if(t + 1), exits)
            assert item.claims_partial(t) == PAYMENT * exits
            assert item.claims_partial(t + 1) == 0.0
            n = max(item.k_conv(), 0)
            assert not item.accounts_open(n)
            assert item.account_move_period(12 * n, "start") == -1
            for check in check_cells(item):
                assert item.cells[check](), (point_id, check)
    finally:
        model.close()


def test_the_indexpolice_s_account_shadow_guarantee_count_and_statement_take_the_entries(
        product_models):
    shipped = product_models(INDEX).Projection
    model = read_with(INDEX, "AccountMovesIndex", INDEX_ALL)
    try:
        space = model.Projection
        for point_id in read_points(ROOT / "products" / INDEX)[1]:
            item, as_shipped = space[point_id], shipped[point_id]
            k, t = item.k_start(), item.t_start()
            assert t == 12 * k
            assert item.payment_columns() == ("premiums", "claims_partial")
            charge = 1.0 - item.param("charge_admin_av_ann")
            for cell, rate in (("av_pp_at", item.int_rate("res")),
                               ("av_min_pp_at", item.int_rate("surr"))):
                before = getattr(as_shipped, cell)(k, "AFT_PREM")
                assert close(getattr(item, cell)(k, "AFT_PREM") - before, TOPUP, before)
                after = getattr(as_shipped, cell)(k, "AFT_GUAR")
                moved = TOPUP * charge * (1.0 + rate) - FEE
                assert close(getattr(item, cell)(k, "AFT_GUAR") - after, moved, after)
            assert item.guar_cap_pp(k) == as_shipped.guar_cap_pp(k)
            assert close(item.guar_cap_pp(k + 1) - as_shipped.guar_cap_pp(k + 1), TOPUP,
                         as_shipped.guar_cap_pp(k + 1))
            assert item.index_credit_rate(k) == as_shipped.index_credit_rate(k)
            assert item.pols_if(t) == as_shipped.pols_if(t)
            assert close(item.premiums(t) - as_shipped.premiums(t), TOPUP * item.pols_if(t),
                         as_shipped.premiums(t))
            assert item.premiums(t + 1) == as_shipped.premiums(t + 1)
            left = item.pols_if_at(t, "AFT_DEATH") - item.pols_lapse(t)
            exits = item.pols_exit_other(t)
            assert exits == left * RATE
            assert close(as_shipped.pols_if(t + 1) - item.pols_if(t + 1), exits)
            assert item.claims_partial(t) == PAYMENT * exits
            assert item.claims_partial(t + 1) == 0.0
            assert "check_lock_in" in check_cells(item)
            for check in check_cells(item):
                assert item.cells[check](), (point_id, check)
    finally:
        model.close()


def test_frv_s_fund_guarantee_and_statement_take_the_entries(product_models):
    shipped = product_models(FRV).Projection
    model = read_with(FRV, "AccountMovesFrv", FRV_ALL)
    try:
        space = model.Projection
        for point_id in read_points(ROOT / "products" / FRV)[1]:
            item, as_shipped = space[point_id], shipped[point_id]
            t = item.t_start()
            assert item.account_move_period(t, "start") == t == item.account_move_month(t, "end")
            assert item.payment_columns() == ("premiums", "transfer_out")
            grown = TOPUP * (1.0 + item.fund_return_net_mth(t))
            before = as_shipped.av_pp_at(t, "BEF_CHARGE")
            assert close(item.av_pp_at(t, "BEF_CHARGE") - before, grown, before)
            after = as_shipped.av_pp_at(t, "AFT_WD")
            # the Garantiegebuehr takes a twelfth of the point's yearly rate on the same base
            fee_rate = float(item.model_point()["guarantee_fee_ann"]) / 12.0
            assert item.guarantee_fee_pp(t) == pytest.approx(
                fee_rate * item.av_pp_at(t, "BEF_CHARGE"), rel=1e-12, abs=1e-12)
            moved = grown * (1.0 - item.gamma_rate_mth() - fee_rate) - FEE
            assert close(item.av_pp_at(t, "AFT_WD") - after, moved, after)
            assert close(item.prem_cum_end_pp(t) - as_shipped.prem_cum_end_pp(t), TOPUP,
                         as_shipped.prem_cum_end_pp(t))
            assert close(item.premiums(t) - as_shipped.premiums(t), TOPUP * item.pols_if(t),
                         as_shipped.premiums(t))
            assert item.prem_inst_pp(t + 1) == as_shipped.prem_inst_pp(t + 1)
            assert item.prem_to_av(t) == as_shipped.prem_to_av(t)
            assert item.pols_if(t) == as_shipped.pols_if(t)
            left = item.pols_if_at(t, "AFT_DEATH") - item.pols_lapse(t)
            exits = item.pols_exit_other(t)
            assert exits == left * RATE
            assert close(as_shipped.pols_if(t + 1) - item.pols_if(t + 1), exits)
            assert item.transfer_out(t) == PAYMENT * exits
            assert item.transfer_out(t + 1) == 0.0
            fund = item.av_pp_at(t, "BEF_DECR")
            assert item.exit_other_released(t) == exits * fund
            assert close(item.exit_other_strain(t), (PAYMENT - fund) * exits, PAYMENT * exits)
            assert "check_benefit_funding" in check_cells(item)
            for check in check_cells(item):
                assert item.cells[check](), (point_id, check)
    finally:
        model.close()
