# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""Input data shared by every by-policy projection.

The seven input CSVs are read here, **once per model**, and referenced from
:mod:`~.RV_DE_S.Projection` as ``data``. The schema files of the model points beside
them, ``schema_columns.csv`` and ``schema_values.csv``, are read here as well, by cells
inherited from the core, by their fixed names and without a filename Reference;
``schema_neutral.csv`` is read by no cell. :mod:`~.RV_DE_S.Projection` is parameterized by
``point_id``, so each ``Projection[N]`` is a separate ItemSpace with its own cells cache;
if the readers lived there, every model point would re-read every file. Holding them in an
unparameterized Space reads each file once no matter how many policies are projected.

Inputs are **external files**: plain CSVs in the model folder's parent directory,
``products/klassische_rentenversicherung/``, rather than data stored inside the model. The
model folder therefore holds nothing but formulas — no ``_data/``, no IOSpec, no embedded
values — so a diff of the model shows logic changes only. This follows
``annuallife.TradLife_A``; contrast ``basiclife.BasicTerm_S``, which keeps its inputs
*inside* the model through modelx's IOSpec machinery.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``RV_DE_S`` folder without its parent's CSVs produces a model that reads and then fails on
first evaluation.

:func:`input_dir` resolves the directory from ``_model.path.parent`` at run time, so the
model works wherever the repository is checked out. Each table has a filename Reference
and a reader Cells:

========================  ============================  ==========================
Reference                 Cells                         File
========================  ============================  ==========================
model_point_file          model_point_table()           model_point_table.csv
decl_rate_file            decl_rate_table()             decl_rate_table.csv
rentenfaktor_file         rentenfaktor_table()          rentenfaktor_table.csv
charge_file               charge_table()                charge_table.csv
lapse_file                lapse_table()                 lapse_table.csv
prem_freq_file            prem_freq_table()             prem_freq_table.csv
param_file                param()                       param_tariff_type.csv
========================  ============================  ==========================

Beside each reader stands a dict cell ``<reader>_dict()``, the same table as plain Python
dicts by column, built once per model, which the projection's lookups read instead of
``DataFrame.at``: the core's for ``model_point_table``, ``rentenfaktor_table``,
``charge_table``, ``lapse_table`` and ``prem_freq_table``, this space's
``decl_rate_table_dict`` with ``decl_rate_years``, the calendar range of each scenario the
declared rate is clamped to.

Every file but ``model_point_table.csv`` carries a per-row ``provenance`` column, this
library's second ruling: an assumption says on its own row where it came from. The model
point table is exempt because a model point is a *configuration* — one policy's own terms
— rather than an assumption.

.. rubric:: What is a proxy here, what it is anchored on, and what a replacement must preserve

The mortality basis and one of the six assumption files are **[std] proxies for tables that
exist and are not redistributable**, and one file is a scenario path standing in for
declarations that were never established. Each file is anchored so that the technical
notes' worked example reproduces exactly, and the anchor is the thing a substitute must
preserve; of the mortality table a substitute must keep the generational form and the
closing ``q = 1``.

**No mortality table is read here.** The first-order basis of this product is **DAV 2004
R**, a *Generationentafel* which is the property of the Deutsche Aktuarvereinigung, is not
public and is **not shipped here**. The death rates come from the core's table factory: the
tariff chooses the table ``dav2004r_proxy`` in the row ``mort_table`` of
``param_tariff_type.csv``, a **[std]** proxy with the structure the real table has and none
of its values. Its base rate, for the base year **2005** — the year DAV 2004 R was intended
for new business — is Gompertz, ``0.008 x 1.11^(age - 65)`` for males and 0.6 of it for
females, over ages 0 to 120 and closed with ``q = 1`` at age 120 so the projection ends with
no survivors. Its annual improvement rate is 2,5 % up to age 75, grading linearly to 1,25 %
at age 90 and to zero at 120, the same for both sexes — a deliberate simplification of the
*Starttrend* / *Zieltrend* structure the German construction actually uses, documented as
one rather than presented as a replication. The two combine generationally: the rate at
attained age ``x`` of the birth year ``g``, issue year less issue age, is ``q_base x (1 -
improve)^(g + x - 2005)``, the rate of the calendar year ``g + x``. The table's parameters
are rows of ``core/Core/Data/param_tables.csv``, each with its provenance; the projection
takes 1.15 of the rate on the insured's own sex, the row ``mort_be_factor``, as the best
estimate, and the blend of 45 % men and 55 % women, the row ``unisex_mix_male``, as the
tariff rate of the generations from 2013 on; the generations 1987 to 2012 named in
``param_keyed.csv`` (``mort_tariff_unisex`` 0) take the rate of their own sex as the tariff
rate, decision of the owner, 2026-11-30. Dropping a licensed or company generational table in place of this one is a
change of the table's rows and changes the basis with no formula change — but note that the
table and the *Rentenfaktor* below are **not calibrated to each other**, and the
*Rentenfaktor* is authoritative, so a substitution must either re-strike the factors or
accept the inconsistency.

``rentenfaktor_table.csv`` — the *aktueller Rentenfaktor* is the carrier's then-current
immediate-annuity tariff, and **no German market level was established for any carrier in
any year**. Three scenario paths ship, rising 2,5 % per year of age at *Rentenbeginn*:
``base`` anchored at **32,00 € per month per 10 000 € at age 67**, ``low`` at 25,50 € and
``high`` at 35,00 €. The anchors are chosen so both branches of the ``max(garantierter,
aktueller)`` rule are exercised by the shipped model points — the current factor wins on
point 1, the guarantee binds on point 13 — because a rule with one branch never exercised
is a rule no test covers. A replacement must keep ``base`` at age 67 equal to 32,00 € for
the worked example to close.

``decl_rate_table.csv`` — the declared *laufende Verzinsung* by calendar year and
scenario. The declaration instrument exists and its 2026 vintage is evidenced; **nothing
inside it is**. The ``base`` path is level at **2,55 % p.a.**, which sits inside the only
public pair the library has (2,53 % Klassik / 2,58 % Neue Klassik for 2025) and is a
market average rather than a carrier's declaration; ``low`` is level at 1,50 %. The path
is a scenario, not a forecast. It covers calendar years 2005 to 2060 and the reader in
:mod:`~.RV_DE_S.Projection` clamps to that range, so a projection running past 2060 holds
the last declared year flat.

``charge_table.csv``, ``lapse_table.csv``, ``prem_freq_table.csv`` and ``param_tariff_type.csv``
carry levels that are **[std] throughout** with two exceptions that are cited rather than
chosen: the *Höchstzillmersatz* of 25 ‰ of the *Beitragssumme* (40 ‰ before 1 January
2015), and the five-year spread of acquisition costs that § 169 Abs. 3 VVG imposes on the
surrender floor. The lapse table's one shaped feature is the **duration-12 step**, at the
twelve-year threshold § 20 Abs. 1 Nr. 6 EStG puts on the halving of the taxable gain: the
shape is argued, every level is a placeholder.

``charge_table.csv`` holds one row per cost group, keyed by ``cost_group``: ``zillmer_25``
for contracts concluded from 1 January 2015 and ``zillmer_40`` for the earlier
*Höchstzillmersatz*, with the two items the groups differ in, ``charge_acq_bsum_once`` and
``stornoabzug_rate``; the row's provenance names each item's source.  The charges equal in
both groups, ``charge_admin_prem_inst``, ``charge_admin_av_ann``,
``charge_admin_pup_av_ann`` and ``min_annuity_mth``, are rows of ``param_tariff_type.csv``,
and the five-year spread is the core's ``surr_spread_years``.  A **charge** is a deduction
the tariff makes from the premium or the *Deckungskapital*: it moves money inside the
contract and produces no cash flow.  An **expense** is the insurer's own outgo and is a cash
flow.  The two are different things and confusing them is a listed pitfall; the expense
levels live in the parameter file ``param_file``, read through ``param``.
"""

from modelx.serialize.jsonvalues import *

_formula = None

_bases = [
    ".CoreData"
]

_allow_none = None

_spaces = []

# ---------------------------------------------------------------------------
# Cells

def decl_rate_table():
    """The declared *laufende Verzinsung* by ``(scenario_id, calendar_year)``.

    Read from *decl_rate_table.csv*.  The declared rate **contains** the guarantee: it is
    the *Garantieverzinsung* plus the *laufende Zinsüberschussbeteiligung*, never a surplus
    on top of the guarantee, which is what the ``max(0, .)`` in
    :func:`~.RV_DE_S.Projection.bonus_rate` implements.  Levels are **[std]**.

    The rows of every generation (``table_rows``; docs/core.md, "Values per tariff and
    generation").
    """
    return table_rows(decl_rate_file, ("scenario_id", "calendar_year"), "-")   # noqa: F821


def decl_rate_table_dict():
    """The declared rates as a dict by column: ``{column: {(scenario_id, calendar_year): rate}}``.

    Built once per model from ``decl_rate_table()``, keyed by the tuple of its two index
    columns; ``Projection.decl_rate`` reads its ``decl_rate`` column.
    """
    return decl_rate_table().to_dict()


def decl_rate_table_generations():
    """The generations with rows of their own in ``decl_rate_file``, ``table_generations``."""
    return table_generations(decl_rate_file, ("scenario_id", "calendar_year"))   # noqa: F821


def decl_rate_table_dict_of(generation):
    """``decl_rate_table_dict()`` of ``generation``, ``table_dict_of``: the rows of every
    generation for ``-``, each replaced by the generation's own row of its key else;
    ``Projection.decl_rate`` reads it at ``table_generation(decl_rate_table_generations())``.
    """
    return table_dict_of(decl_rate_file, ("scenario_id", "calendar_year"), generation)   # noqa: F821


def decl_rate_years():
    """The calendar range of each scenario: ``{scenario_id: (first_year, last_year)}``.

    Built once per model from the index of ``decl_rate_table()``, the bounds
    ``Projection.decl_rate`` clamps the calendar year to; the same for every generation, whose
    own rows add no key.
    """
    years = decl_rate_table().index.to_frame(index=False).groupby(
        "scenario_id")["calendar_year"]
    return {scen: (int(lo), int(hi))
            for scen, lo, hi in zip(years.min().index, years.min(), years.max())}


# ---------------------------------------------------------------------------
# References

model_point_file = "model_point_table.csv"

decl_rate_file = "decl_rate_table.csv"

rentenfaktor_file = "rentenfaktor_table.csv"

charge_file = "charge_table.csv"

lapse_file = "lapse_table.csv"

prem_freq_file = "prem_freq_table.csv"

param_file = "param_tariff_type.csv"

pd = ("Module", "pandas")
