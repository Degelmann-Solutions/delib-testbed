"""The second life (``docs/core.md``, "The second life").

- The read cells: on every shipped point of every product ``lives()``, ``joint_form()``,
  ``issue_age2()``, ``birth_year2()``, ``sex2()``, ``smoker_key2()`` and
  ``life2_alive_init()`` give the point's columns as the file writes them.
- The second life's decrement order reads the columns ending in 2: on every shipped point
  with two lives of every product whose main mortality role the core reads, its attained
  age is ``issue_age2`` plus the completed policy years, its table rate the rate of the
  main role's table at its sex, its age and, for a generational table, its birth year, its
  best estimate the tariff's step on that rate, and its monthly rate the geometric twelfth;
  the main role's table is the item's where the product takes the core's
  ``mort_table_access2``, and the table of the product's own access, at age shift 0 and
  factor 1, where it overrides it. A product whose formulas read the columns of the second
  life ships no point with one (its schema point takes them from its point of descent), and
  a scratch copy gives that schema point the second life it stated (``second_life``).
- The second life reads its own keyed access: in a scratch copy of the first product that
  takes the core's ``mort_table_access2`` and ships a point with a second life, a row for the
  sex and the smoker status of that second life gives it the row's table, age shift and
  factor, at its birth year, and leaves the first life as shipped.
- The probabilities of the lives: on every shipped point of every product with one life,
  both alive is the first life alive, the first and the second death are its death in the
  month, no life is alive alone, and, on a model read for the test alone, no cell of the
  second life is evaluated; with two lives, on every such point of every product whose
  main role the core reads, the states are the products of the two lives' probabilities,
  the first death takes both alive from one month to the next and the second death at
  least one alive, and a second life dead at the valuation date reads no rate.
- Sofort's two lives: its second life's best estimate and monthly rate are Sofort's own
  rates of the second life, ``mort_rate(t, 2)`` and ``mort_rate_mth(t, 2)``, and the first
  and the second life alive are Sofort's own ``lives_if(t, 1)`` and ``lives_if(t, 2)``, bit
  for bit.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import CARRIED_COLUMNS, MODELS, OLD_POINTS, PRODUCTS_DIR, edit_point, product_copy, read_points

PRODUCTS = sorted(MODELS)
KLV = "kapitallebensversicherung"
RLV = "risikolebensversicherung"
SOFORT = "sofortrente"
# RLV has no main mortality role ``mort_table``: its lives read the tables of their smoker
# status in cells of its own (docs/core.md, "The second life", "What stays open").
MAIN_ROLE = [p for p in PRODUCTS if p != RLV]
KEYS_HEADER = "item,tariff_generation,sex,smoker,value,age_shift,factor,basis,provenance\n"


def table_text(product, folder=None):
    """The shipped model point table of a product as text: ``{point_id: {column: field}}``;
    with ``folder`` the table of that scratch copy."""
    columns, rows = read_points(folder or PRODUCTS_DIR / product)
    return {point_id: dict(zip(columns, fields)) for point_id, fields in rows.items()}


def second_lives(product, folder=None):
    """The points of a product that state two lives and a second life of an age."""
    return [point_id for point_id, row in table_text(product, folder).items()
            if row["lives"] == "2" and int(row["issue_age2"]) > 0]


# The second life the schema point of the group persons, ages and dates states where no
# formula of the product reads its columns.
SECOND_LIFE = {"lives": "2", "issue_age2": "40", "sex2": "F", "smoker2": "N",
               "joint_form": "last", "life2_alive_init": "0"}


def second_life(tmp_path, product):
    """The folder of a product with a point of two lives: the product as shipped, or, where
    its formulas read the columns of the second life (``helpers.CARRIED_COLUMNS``) and its
    schema point of the group persons, ages and dates therefore takes them from its point of
    descent (docs/core.md, "The second life", rule 6), a scratch copy in which that schema
    point states ``SECOND_LIFE`` again."""
    if second_lives(product):
        return PRODUCTS_DIR / product
    assert set(SECOND_LIFE) <= set(CARRIED_COLUMNS[product])
    folder = product_copy(tmp_path, product)
    edit_point(folder, OLD_POINTS[product] + 3, **SECOND_LIFE)
    return folder


def read_lives(tmp_path, product, product_models):
    """``(model, folder)`` of :func:`second_life`; a scratch copy's model is read here and is
    closed by the caller (``close_lives``)."""
    folder = second_life(tmp_path, product)
    if folder == PRODUCTS_DIR / product:
        return product_models(product), folder
    return mx.read_model(folder / MODELS[product], name="SecondLifeProbe"), folder


def close_lives(model, product, folder):
    if folder != PRODUCTS_DIR / product:
        model.close()


def months_of(item):
    """The months a test reads on a point: the first two of its frame, the last month of
    its first policy year and the month after it."""
    t = item.t_start()
    return [t, t + 1, t + 11 - item.duration_mth(t) % 12, t + 12 - item.duration_mth(t) % 12]


def table_rate(item, table, sex, x):
    """The rate of the factory's table for the second life, at its birth year where the
    table is generational."""
    tables = item.tables
    cohort = (item.birth_year2(),) if tables.definition(table)[1] is not None else ()
    return tables.q(table, sex, x, *cohort)


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_read_cells_give_the_columns_of_the_point(product, product_models):
    model = product_models(product)
    for point_id, row in table_text(product).items():
        item = model.Projection[point_id]
        assert item.lives() == int(row["lives"]) and item.lives() in (1, 2)
        assert item.joint_form() == row["joint_form"]
        assert item.issue_age2() == int(row["issue_age2"])
        assert item.birth_year2() == int(row["birth_year2"])
        assert item.sex2() == row["sex2"]
        assert item.smoker_key2() == row["smoker2"]
        assert item.life2_alive_init() == int(row["life2_alive_init"])
        assert all(type(v) is str for v in (item.joint_form(), item.sex2(), item.smoker_key2()))


def test_every_product_ships_a_point_with_a_second_life():
    """Or reads the columns of the second life, and a scratch copy gives it one."""
    for product in MAIN_ROLE:
        assert second_lives(product) or set(SECOND_LIFE) <= set(CARRIED_COLUMNS[product])


@pytest.mark.parametrize("product", MAIN_ROLE)
def test_the_second_life_reads_the_main_role_at_its_columns(product, product_models,
                                                            tmp_path):
    model, folder = read_lives(tmp_path, product, product_models)
    try:
        check_main_role(model, product, folder)
    finally:
        close_lives(model, product, folder)


def check_main_role(model, product, folder):
    own_access = not model.Projection.mort_table_access2._is_derived()
    points = second_lives(product, folder)
    assert points
    for point_id in points:
        item = model.Projection[point_id]
        table = item.mort_table_access2(item.sex2())[0] if own_access else item.mort_table_name()
        assert item.mort_table_access2("M") == item.mort_table_access2("F") == (table, 0, 1.0)
        for t in months_of(item):
            x = item.age2(t)
            assert x == item.issue_age2() + item.duration(t)
            q = table_rate(item, table, item.sex2(), x)
            assert item.mort_rate_table2(item.sex2(), x) == q
            assert item.mort_rate_at_age2(x) == q
            assert item.mort_rate_base2(t) == q
            assert item.mort_be_trend2(t) == 1.0
            if product == SOFORT:
                continue
            annual = 1.0 if q >= 1.0 else min(1.0, q * item.mort_be_factor())
            assert item.mort_rate2(t) == annual
            assert item.mort_rate_mth2(t) == 1.0 - (1.0 - annual) ** (1.0 / 12.0)
            assert 0.0 < item.mort_rate_mth2(t) < item.mort_rate2(t) < 1.0


def test_the_second_life_reads_its_own_keyed_access(tmp_path, product_models):
    product = next(p for p in MAIN_ROLE
                   if product_models(p).Projection.mort_table_access2._is_derived()
                   and second_lives(p))
    point_id = second_lives(product)[0]
    shipped = product_models(product).Projection[point_id]
    assert (shipped.lives(), shipped.sex(), shipped.sex2(), shipped.smoker_key2()) == (
        2, "M", "F", "N")
    table = shipped.mort_table_name()
    folder = product_copy(tmp_path, product)
    (folder / "param_table_keys.csv").write_text(
        KEYS_HEADER + "mort_table,-,F,N,dav2004r_proxy,-2,1.1,Setzung,[std] test fixture\n",
        encoding="utf-8")
    copy = mx.read_model(folder / MODELS[product], name="LivesKeys")
    try:
        item = copy.Projection[point_id]
        assert item.mort_table_access2("F") == ("dav2004r_proxy", -2, 1.1)
        assert item.mort_table_access2("M") == (table, 0, 1.0)
        assert item.mort_table_access(item.sex()) == shipped.mort_table_access(item.sex())
        for t in months_of(item):
            x = item.age2(t)
            keyed = min(1.0, 1.1 * item.tables.q("dav2004r_proxy", "F", x - 2,
                                                 item.birth_year2()))
            assert item.mort_rate_base2(t) == keyed
            assert item.mort_rate_base(t) == shipped.mort_rate_base(t)
    finally:
        copy.close()


# The cells of the second life: none is evaluated where a point has one life.
SECOND_LIFE_CELLS = (
    "joint_form", "issue_age2", "birth_year2", "sex2", "smoker_key2", "life2_alive_init", "age2",
    "mort_table_access2", "mort_rate_table_of2", "mort_rate_table2", "mort_rate_at_age2",
    "mort_rate_base2", "mort_be_trend2", "mort_rate2", "mort_rate_mth2", "prob_alive2")
# The rates of the second life: none is evaluated where the second life has died.
SECOND_LIFE_RATES = SECOND_LIFE_CELLS[7:15]


def frame_of(item):
    """The months of a point's frame and the month one past its end, ``t_start() ..
    proj_len()``."""
    return range(item.t_start(), item.proj_len() + 1)


def states(item, t):
    """``(both alive, the first alive alone, the second alive alone, at least one alive)``
    at the start of month t."""
    return (item.prob_both_alive(t), item.prob_only1_alive(t), item.prob_only2_alive(t),
            item.prob_any_alive(t))


@pytest.mark.parametrize("product", PRODUCTS)
def test_one_life_reads_no_cell_of_the_second(product):
    """A model read for the test alone, so that no other test has evaluated a cell of the
    second life on its points."""
    rows = table_text(product)
    model = mx.read_model(PRODUCTS_DIR / product / MODELS[product], name="LivesProbe")
    try:
        one = [point_id for point_id, row in rows.items() if row["lives"] == "1"]
        dead = [point_id for point_id, row in rows.items()
                if row["lives"] == "2" and row["life2_alive_init"] == "0"]
        assert one
        for point_id in one:
            item = model.Projection[point_id]
            assert item.lives() == 1
            for t in frame_of(item):
                p = item.prob_alive1(t)
                assert states(item, t) == (p, 0.0, 0.0, p)
                death = 0.0 if p == 0.0 else p * item.mort_rate_mth(t)
                assert item.prob_first_death(t) == item.prob_second_death(t) == death
            for name in SECOND_LIFE_CELLS:
                assert len(getattr(item, name)) == 0, f"point {point_id}: {name}"
        for point_id in dead:
            item = model.Projection[point_id]
            for t in frame_of(item):
                p = item.prob_alive1(t)
                assert item.prob_alive2(t) == 0.0
                assert states(item, t) == (0.0, p, 0.0, p)
                assert item.prob_first_death(t) == 0.0
                assert item.prob_second_death(t) == (
                    0.0 if p == 0.0 else p * item.mort_rate_mth(t))
            for name in SECOND_LIFE_RATES:
                assert len(getattr(item, name)) == 0, f"point {point_id}: {name}"
    finally:
        model.close()


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_first_life_alive_runs_on_its_monthly_death_rate(product, product_models):
    model = product_models(product)
    for point_id in read_points(PRODUCTS_DIR / product)[1]:
        item = model.Projection[point_id]
        start, end = item.t_start(), item.proj_len()
        assert item.prob_alive1(start) == 1.0
        assert item.prob_alive1(start - 1) == item.prob_alive1(end + 1) == 0.0
        for t in (start + 1, start + 12, end):
            p = item.prob_alive1(t - 1)
            assert item.prob_alive1(t) == (0.0 if p == 0.0 else p * (1.0 - item.mort_rate_mth(t - 1)))
            assert 0.0 <= item.prob_alive1(t) <= p


@pytest.mark.parametrize("product", MAIN_ROLE)
def test_two_lives_join_their_probabilities(product, product_models, tmp_path):
    model, folder = read_lives(tmp_path, product, product_models)
    try:
        check_two_lives(model, product, folder)
    finally:
        close_lives(model, product, folder)


def check_two_lives(model, product, folder):
    points = [point_id for point_id, row in table_text(product, folder).items()
              if row["lives"] == "2"]
    assert points
    for point_id in points:
        item = model.Projection[point_id]
        start = item.t_start()
        alive2 = float(item.life2_alive_init())
        assert (item.prob_alive1(start), item.prob_alive2(start)) == (1.0, alive2)
        assert item.prob_any_alive(start) == 1.0
        for t in frame_of(item):
            p1, p2 = item.prob_alive1(t), item.prob_alive2(t)
            both, only1, only2, anyone = states(item, t)
            assert (both, only1, only2) == (p1 * p2, p1 * (1.0 - p2), p2 * (1.0 - p1))
            assert anyone == both + only1 + only2
            first, second = item.prob_first_death(t), item.prob_second_death(t)
            assert 0.0 <= first <= both and 0.0 <= second <= anyone
            if t < item.proj_len():
                assert item.prob_both_alive(t + 1) == pytest.approx(both - first, rel=1e-12,
                                                                    abs=1e-15)
                assert item.prob_any_alive(t + 1) == pytest.approx(anyone - second, rel=1e-12,
                                                                   abs=1e-15)


def test_soforts_lives_alive_are_its_own_survivals(product_models):
    model = product_models(SOFORT)
    rows = table_text(SOFORT)
    two = [point_id for point_id, row in rows.items()
           if row["lives"] == "2" and row["life2_alive_init"] == "1"
           and float(row["survivor_share"]) > 0.0]
    assert two
    for point_id in rows:
        item = model.Projection[point_id]
        for t in frame_of(item):
            assert item.prob_alive1(t) == item.lives_if(t, 1)
    for point_id in two:
        item = model.Projection[point_id]
        assert item.survivor_share() > 0.0
        for t in frame_of(item):
            assert item.prob_alive2(t) == item.lives_if(t, 2)
            if item.prob_alive2(t) > 0.0:
                assert item.mort_rate2(t) == item.mort_rate(t, 2)
                assert item.mort_rate_mth2(t) == item.mort_rate_mth(t, 2)
        assert item.prob_alive2(item.proj_len()) == 0.0
