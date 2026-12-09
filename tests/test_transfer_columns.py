"""The result columns ``transfer_in`` and ``transfer_out`` in the frames of the products that
book the account movements and the further exits (``docs/core.md``, "The account movements
and the further exits", "The frames that publish the columns").

The core's cells ``transfer_in(t)`` and ``transfer_out(t)`` are 0.0 in every month and
``column_payment(t, column)`` where an entry of ``account_move_columns()`` or
``exit_other_columns()`` pays into the column; the frames ``result_cf()`` of the klassische
Rentenversicherung and the Indexpolice carry both behind their columns, the core's cells as
they are, and every case below runs in each of them; the frame of the Riester-Rente carries
``transfer_in`` since the schema build and ``transfer_out`` behind its columns, and the
further exit and the case without a fixture run in it. The
oracle runs scratch copies of the core and the product (the copy of the product folder
follows the core's symlinks), run against run, never against a stored number:

- *a further exit into* ``transfer_out``: the copy's ``Projection`` names an exit at the
  rate 1.0 in the second projected month, a month of the *Aufschubzeit* on every shipped
  point, with a fixed payment per exit; it runs under both engines, every check true, and
  its file is not the file of the run as shipped; read as a model, on every shipped point the
  column ``transfer_out`` of the frame is ``column_payment(t, "transfer_out")`` in every
  month, above 0 in the month of the exit, and ``check_net_cf`` is true;
- *a movement into* ``av`` *and* ``transfer_in``: the copy names a fixed amount booked into
  the *Deckungskapital* ``av`` at the start of the second projected policy year and paid into
  ``transfer_in``; it runs under both engines, every check true, another file; read as a
  model, the column ``transfer_in`` is ``column_payment(t, "transfer_in")`` in every month,
  above 0 in the month of the movement, and ``check_net_cf`` and ``check_av_roll_fwd`` are
  true;
- *without a fixture* both columns are 0.0 in every month of every shipped point that agrees
  no movement paying into them; a shipped point with an agreed transfer in (``transfer_in_m``
  and ``transfer_in_amount``) carries its payment ``column_payment(t, "transfer_in")`` in
  ``transfer_in``, above 0 in its month, and a point that agrees no movement at all pays into
  no column. A copy whose ``result_cf_columns()`` names neither pair, the frame before the
  columns, writes the file of the run as shipped without the two columns, every other column
  the same text (in the klassische RV, whose ``check_net_cf`` reads the agreed transfer in
  from the frame, and in the Riester-Rente a copy without the pair of ``transfer_out``, the
  file without it).

The amounts of the fixtures are settings of this test; the copies change no shipped point.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, load_tool, once_per_session, parse_output,
                     product_copy, read_points)
from test_event_form import add_cells, projection_file

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

RV = "klassische_rentenversicherung"
INDEX = "indexpolice"
RIESTER = "riester_rente"

COLUMNS = ("transfer_in", "transfer_out")

# The fixture amounts: the amount moved into the account per policy and the payment per exit.
MOVED, PAYMENT = 1500.0, 2500.0

AMOUNTS = f'''

def fixture_moved_pp(k):
    """The amount the fixture moves into the account, in the second projected policy year."""
    return {MOVED!r} if k == k_start() + 1 else 0.0


def fixture_exit_rate(t):
    """The monthly rate of the fixture exit: the whole cohort leaves in the second projected
    month, where it lies in the Aufschubzeit."""
    return 1.0 if t == t_start() + 1 and duration_mth(t) < payout_start_mth() else 0.0


def fixture_exit_payment(t):
    """The payment per exit of the fixture."""
    return {PAYMENT!r}
'''

MOVE_ENTRY = '("moved", fixture_moved_pp, "av", "start", "transfer_in", False)'
EXIT_ENTRY = '("exit", fixture_exit_rate, fixture_exit_payment, "transfer_out")'

# The agreed movements of an account a shipped point may state: the cells of the event's month
# and amount; the movement acts where the month acts and the amount is above 0.0 (the
# technical notes of the products, "The agreed Zuzahlung", "The agreed withdrawal", "The
# agreed transfer in" and Riester's "The agreed repayment of withdrawn capital").
AGREED = (("topup_m", "topup_amount"), ("wd_m", "wd_amount"),
          ("transfer_in_m", "transfer_in_amount"), ("wd_repay_m", "wd_repay_amount"))


def agreed_moves(item) -> tuple:
    """The month cells of the agreed movements the point states and that act."""
    return tuple(month for month, amount in AGREED
                 if month in item.cells and item.event_acts(item.cells[month]())
                 and item.cells[amount]() > 0.0)


# The entries a product names as shipped, kept in front of the fixture's: the core's pot and
# subsidy entries and RV's administration charge on the Ansammlungsguthaben.
SHIPPED_MOVES = {
    RV: 'pot_move_columns() + subsidy_move_columns() + (\n'
        '        ("admin_av_sur", admin_av_sur_pp, "av_sur", "end", "", False), ',
}


def moves(product):
    """The product's ``account_move_columns()`` with the fixture's movement behind its own."""
    return f'''

def account_move_columns():
    """The movements as shipped and the movement of the fixture.

    Override reason: the test sets a movement of an account, tests/test_transfer_columns.py
    """
    return {SHIPPED_MOVES.get(product, "(")}{MOVE_ENTRY},)
'''


EXITS = f'''

def exit_other_columns():
    """The further exit of the fixture.

    Override reason: the test sets a further exit, tests/test_transfer_columns.py
    """
    return ({EXIT_ENTRY},)
'''


def pair_line(column):
    """The line of a pair in the product's ``result_cf_columns()``."""
    pair = f'        ("{column}", {column}),'
    return pair + " " * (69 - len(pair)) + "# noqa: F821\n"


# case -> (the product, the cells put into its Projection or the columns its copy's frame
# drops, the runner's further arguments, what the run gives: "changed", every check true and
# another file; "without", every check true and the file of the run as shipped without the
# columns dropped).
RUN_CASES = {
    "rv-exit": (RV, AMOUNTS + EXITS, [], "changed"),
    "rv-exit-modelx": (RV, AMOUNTS + EXITS, ["--engine", "modelx"], "changed"),
    "rv-move": (RV, AMOUNTS + moves(RV), [], "changed"),
    "rv-move-modelx": (RV, AMOUNTS + moves(RV), ["--engine", "modelx"], "changed"),
    # RV's check_net_cf reads the agreed transfer in of a shipped point from the frame, so
    # its frame keeps transfer_in.
    "rv-without": (RV, ("transfer_out",), [], "without"),
    "index-exit": (INDEX, AMOUNTS + EXITS, [], "changed"),
    "index-exit-modelx": (INDEX, AMOUNTS + EXITS, ["--engine", "modelx"], "changed"),
    "index-move": (INDEX, AMOUNTS + moves(INDEX), [], "changed"),
    "index-move-modelx": (INDEX, AMOUNTS + moves(INDEX), ["--engine", "modelx"], "changed"),
    "index-without": (INDEX, COLUMNS, [], "without"),
    "riester-exit": (RIESTER, AMOUNTS + EXITS, [], "changed"),
    "riester-exit-modelx": (RIESTER, AMOUNTS + EXITS, ["--engine", "modelx"], "changed"),
    "riester-without": (RIESTER, ("transfer_out",), [], "without"),
}

# (product, case) -> (the cells, the column paid into, the checks that must be among the
# product's checks), read as a model.
MODEL_CASES = {
    (RV, "exit"): (AMOUNTS + EXITS, "transfer_out", ("check_net_cf",)),
    (RV, "move"): (AMOUNTS + moves(RV), "transfer_in", ("check_net_cf", "check_av_roll_fwd")),
    (INDEX, "exit"): (AMOUNTS + EXITS, "transfer_out", ("check_net_cf",)),
    (INDEX, "move"): (AMOUNTS + moves(INDEX), "transfer_in",
                      ("check_net_cf", "check_av_roll_fwd")),
    (RIESTER, "exit"): (AMOUNTS + EXITS, "transfer_out", ("check_net_cf",)),
}


def drop_pairs(path, columns) -> None:
    """Take the pairs of ``columns`` out of the product's ``result_cf_columns()``."""
    source = path.read_text()
    for column in columns:
        assert source.count(pair_line(column)) == 1, column
        source = source.replace(pair_line(column), "")
    path.write_text(source)


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: one scratch copy per case with
    its fixture, run in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=6) as pool:
            for case, (product, text, args, what) in RUN_CASES.items():
                folder = product_copy(base, product, case)
                if what == "without":
                    drop_pairs(projection_file(folder, product), text)
                else:
                    add_cells(projection_file(folder, product), text)
                out = base / f"{case}-out"
                started[case] = pool.submit(run_cache.run, ROOT, str(folder), out, args=args,
                                            timeout=1800), out / "result_cf.csv"
            results = {}
            for case, (future, path) in started.items():
                done = future.result()
                results[case] = (done.returncode, parse_output(done.stdout), done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "transfer-columns", run)


def without(data: bytes, columns) -> bytes:
    """A written ``result_cf.csv`` without the columns named."""
    lines = data.decode("ascii").split("\n")
    header = lines[0].split(",")
    keep = [i for i, column in enumerate(header) if column not in columns]
    assert len(keep) == len(header) - len(columns)
    return "\n".join(",".join(line.split(",")[i] for i in keep) if line else line
                     for line in lines).encode("ascii")


@pytest.mark.parametrize("case", sorted(RUN_CASES))
def test_a_copy_runs_as_its_case_says(runs, case_runs, product_models, case):
    product, text, _args, what = RUN_CASES[case]
    code, output, stderr, path = case_runs[case]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[product]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["model points"] == shipped_output["model points"]
    assert output["checks"] == "all true"
    if what == "changed":
        assert path.read_bytes() != shipped_path.read_bytes()
    else:
        shipped = shipped_path.read_bytes()
        assert path.read_bytes() == without(shipped, text)
        lines = shipped.decode("ascii").split("\n")
        header = lines[0].split(",")
        space = product_models(product).Projection
        for column in COLUMNS:
            paying = {str(point_id) for point_id in read_points(ROOT / "products" / product)[1]
                      if column in space[point_id].payment_columns()}
            seen = {}
            for line in lines[1:-1]:
                fields = line.split(",")
                seen.setdefault(fields[0], set()).add(fields[header.index(column)])
            assert paying <= set(seen), column
            for point_id, values in seen.items():
                if point_id in paying:
                    assert values != {"0.0"}, (point_id, column)
                else:
                    assert values == {"0.0"}, (point_id, column)


@pytest.mark.parametrize("product", sorted({product for product, _what in MODEL_CASES}))
def test_the_frame_carries_both_columns_at_zero_without_an_entry(product_models, product):
    space = product_models(product).Projection
    for point_id in read_points(ROOT / "products" / product)[1]:
        item = space[point_id]
        frame = item.result_cf_dict()
        paid = item.payment_columns()
        agreed = agreed_moves(item)
        if not agreed:
            assert paid == (), point_id
        assert ("transfer_in" in paid) == ("transfer_in_m" in agreed), point_id
        for column in COLUMNS:
            assert list(frame[column]) == list(range(item.t_start(), item.proj_len()))
            if column in paid:
                for t, value in frame[column].items():
                    assert value == item.column_payment(t, column), (point_id, column, t)
                assert any(value > 0.0 for value in frame[column].values()), (point_id, column)
            else:
                assert set(frame[column].values()) == {0.0}, (point_id, column)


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


def check_cells(item):
    return [name for name in item.cells
            if name.startswith("check_") and not item.cells[name].parameters]


@pytest.mark.parametrize("product, what", sorted(MODEL_CASES))
def test_the_column_of_the_frame_is_the_payment_of_the_entry(product_models, product, what):
    source, column, checks = MODEL_CASES[product, what]
    model = read_with(product, f"Transfer{what.title()}{len(product)}", source)
    try:
        space = model.Projection
        for point_id in read_points(ROOT / "products" / product)[1]:
            item = space[point_id]
            if what == "exit":
                # The fixture's exit pays behind the agreed movements of the point, which the
                # copy keeps; the fixture's movement replaces the product's list.
                shipped = product_models(product).Projection[point_id].payment_columns()
                assert item.payment_columns() == shipped + (column,), point_id
            else:
                assert item.payment_columns() == (column,)
            frame = item.result_cf_dict()
            for t, value in frame[column].items():
                assert value == item.column_payment(t, column), (point_id, t)
            if what == "exit":
                t = item.t_start() + 1
                assert item.pols_exit_other(t) > 0.0, point_id
                assert frame[column][t] > 0.0, point_id
                assert frame[column][t] == PAYMENT * item.pols_exit_other(t)
                # The exit takes the survivors of the month's deaths and lapses; Riester's
                # own transfers leave beside it (docs/core.md, "The account movements and the
                # further exits", "What stays open").
                own = item.pols_transfer(t) if product == RIESTER else 0.0
                assert abs(item.pols_if(t + 1) + own) <= 1e-12, point_id
            else:
                t = item.account_move_month(item.k_start() + 1, "start")
                assert frame[column][t] > 0.0, point_id
                count = item.account_move_pols(item.k_start() + 1, "start")
                assert frame[column][t] == pytest.approx(MOVED * count, rel=1e-12)
            other, = set(COLUMNS) - {column}
            if other in item.payment_columns():
                for t, value in frame[other].items():
                    assert value == item.column_payment(t, other), (point_id, t)
            else:
                assert set(frame[other].values()) == {0.0}, point_id
            names = check_cells(item)
            assert set(checks) <= set(names)
            for check in names:
                assert item.cells[check](), (point_id, check)
    finally:
        model.close()
