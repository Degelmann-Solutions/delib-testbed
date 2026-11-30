# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""Input data shared by every by-policy projection.

The eight input CSVs are read here, **once per model**, and referenced from
:mod:`~.Pflege_DE_S.Projection` as ``data``. The schema files of the model points beside
them, ``schema_columns.csv`` and ``schema_values.csv``, are read here as well, by cells
inherited from the core, by their fixed names and without a filename Reference;
``schema_neutral.csv`` is read by no cell. :mod:`~.Pflege_DE_S.Projection` is
parameterized by ``point_id``, so each ``Projection[N]`` is a separate ItemSpace with its
own cells cache; if the readers lived there, every model point would re-read every file.
Holding them in an unparameterized Space reads each file once no matter how many policies
are projected.

Inputs are **external files**: plain CSVs in the model folder's parent directory,
``products/pflegerentenversicherung/``, rather than data stored inside the model. The
model folder therefore holds nothing but formulas — no ``_data/``, no IOSpec, no embedded
values — so a diff of the model shows logic changes only. This follows
``annuallife.TradLife_A``; contrast ``basiclife.BasicTerm_S``, which keeps its inputs
*inside* the model through modelx's IOSpec machinery.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``Pflege_DE_S`` folder without its parent's CSVs produces a model that reads and then
fails on first evaluation.

:func:`input_dir` resolves the directory from ``_model.path.parent`` at run time, so the
model works wherever the repository is checked out. Each table has a filename Reference
and a reader Cells:

=========================  ==============================  =========================
Reference                  Cells                           File
=========================  ==============================  =========================
model_point_file           model_point_table()             model_point_table.csv
benefit_scale_file         benefit_scale_table()           benefit_scale_table.csv
incidence_file             incidence_table()               incidence_table.csv
care_file                  care_table()                    care_table.csv
lapse_file                 lapse_table()                   lapse_table.csv
surrender_file             surrender_table()               surrender_table.csv
prem_freq_file             prem_freq_table()               prem_freq_table.csv
param_file                 param()                         param_tariff_type.csv
=========================  ==============================  =========================

Beside each reader stands a dict cell ``<reader>_dict()``, the same table as plain Python
dicts by column, built once per model, which the projection's lookups read instead of
``DataFrame.at``: the core's for ``model_point_table``, ``lapse_table`` and
``prem_freq_table``, this space's for ``benefit_scale_table``, ``incidence_table``,
``care_table`` and ``surrender_table``, with ``surrender_table_last_year``, the policy
year the surrender lookup caps at, and ``pflegegrad_count``, the number of grades of
``care_table``.

Every file but ``model_point_table.csv`` carries a final ``provenance`` column, one tag
per row — the library's second ruling, asserted by
``tests/test_model_conventions_de.py``. A model point is a *configuration* rather than an
assumption, which is why it is the single exemption.

.. rubric:: The tables are ``[std]`` proxies, and what a replacement must preserve

**DAV 2008 P, the German market's standard multi-state *Pflegetafel*, is the property of
the Deutsche Aktuarvereinigung, is not public, and is not redistributed by this library.**
Neither is DAV 2008 T, DAV 2004 R or any other DAV table. They are cited by name in
``sources.md`` and nothing here is derived from them. What ships instead is a set of
shaped proxies, and the anchors below are what a substitute must reproduce for the
technical notes' worked example to close to the cent:

* Mortality is no file of this product: it comes from the model-wide table factory,
  ``CoreTables``, whose six Pflege tables the rows ``mort_table`` and ``mort_pg1_table`` to
  ``mort_pg5_table`` of ``param_tariff_type.csv`` choose. ``pflege_aktive_proxy`` is the
  active-life **Gompertz proxy** ``1 - exp(-b c**age)`` by sex over ages 18 to 108, with
  ``q = 1`` at age 109, anchored at ``q(65) = 1.35 %`` and ``q(85) = 10.5 %`` male,
  ``q(65) = 0.75 %`` and ``q(85) = 7.0 %`` female (``b_M = 1.47884e-05``,
  ``c_M = 1.11068``, ``b_F = 4.7629e-06``, ``c_F = 1.119962``). The generations 1994, 2004
  and 2007 read ``pflege_aktive_1992_proxy`` instead, the same law with ``b`` at 1.32 times
  (men) and 1.13 times (women), through ``param_table_keys.csv``; ``pflege_pg<g>_proxy`` is
  the same law with ``b`` times the multiple of the grade on the force, 1.5, 2.5, 3.5, 6.0
  and 9.0. For the generations 1994, 2004 and 2007 the grade tables are
  ``pflege_pg<g>_1992_proxy`` instead, the same law and slopes with ``b`` at 1.20 times that
  of ``pflege_pg<g>_proxy`` for both sexes, the older basis of 1992 with its shorter duration
  in care, chosen through ``param_table_keys.csv``; they carry no anchor of their own.
  **A replacement must preserve those four anchor rates.**
* ``incidence_table.csv`` — the rate at which an active life enters *any* *Pflegegrad*,
  ``min(I0 exp(g (age - 65)), 0.50)`` with ``I0_F = 0.0110``, ``g_F = 0.1400``,
  ``I0_M = 0.0085``, ``g_M = 0.1380``. The slope is anchored on the one shape the research
  file states with confidence — prevalence roughly doubling every five years of age above
  75, a growth rate of ``ln 2 / 5 = 0.1386``.
* ``care_table.csv`` — the in-care transitions in five rows: the entry mix, deterioration
  and recovery. The mortality of a grade is the grade's table, a multiple of the active
  **force** at the same age, not of the rate.

A replacement table must preserve four properties: **(a)** incidence by attained age, sex
and *grade of entry*, because a stroke or a fracture enters directly at grade 3 or 4;
**(b)** deterioration dominating recovery above age 75; **(c)** mortality in care as a
grade-increasing multiple of active mortality; and **(d)** transition probabilities out of
each state summing, with the stay probability, to one. Dropping a licensed or company
table in place of these changes the basis with no formula change.

The remaining tables are standardizations of a different kind: ``lapse_table.csv`` and
``surrender_table.csv`` encode a shape argued from the *Zillmerung* and the § 169 VVG
five-year spread rather than from data — no lapse rate and no *Rückkaufswert* for a German
*Pflegerente* at any duration was established — and ``param_tariff_type.csv`` holds the scalar
parameters by ``item``; ``uv run python tools/params.py pflegerentenversicherung`` lists them.
The bases and conventions: the six table choices, the unisex mix ``unisex_mix_male``, the
recovery-damping shape ``recov_age_ref`` / ``recov_age_decay``, the ``inc_cap`` shape device,
the *Beitragssumme* convention ``beitragssumme_cap_age`` and the five first-order prudence margins ``inc_load_first``,
``det_load_first``, ``recov_load_first``, ``mort_care_load_first`` and
``mort_actv_load_first``, none of them cited; the *Rechnungszins* is a model-point column. The expense assumptions are rows too, each unit at the end of its provenance:
``load_acq_bsum_once`` (fraction of *Beitragssumme*, charged once at ``t = 0``), ``load_admin_prem_inst``
(fraction of each *Beitrag* collected), ``load_admin_pp_mth`` (EUR per policy in force per month
at ``t = 0`` prices) and ``load_claim_pp_inst`` (EUR per annuity payment made), and
``acq_single_prem_rate`` (fraction of the *Einmalbeitrag*, the acquisition rate of the single
premium form in place of ``load_acq_bsum_once``), with the
house-wide ``expense_infl`` (annual) beside them in the core file; they are placeholder
levels whose only cited element is the
25 ‰ ceiling the acquisition charge is set exactly at. The two groups were the files
``basis_table.csv`` and ``expense_table.csv`` upstream; phase 3 merged them so that the
loader ``param()`` is the common core's.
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

def benefit_scale_table():
    """The *Leistungsstaffel* by schedule and *Pflegegrad*, from *benefit_scale_table.csv*.

    Two schedules ship.  ``delib_std`` is 0 / 30 / 50 / 75 / 100 % — the flatter, higher
    shape a *Pflegerente* aimed at the residential funding gap tends to use, and a
    **[std]** choice within an observed range.  ``bahr`` is the statutory
    10 / 20 / 30 / 40 / 100 % minimum grid of § 127 SGB XI, the only *Leistungsstaffel*
    fixed by German statute; it is carried for comparison, since a *Pflegerente* written
    by a *Lebensversicherer* cannot be a *geförderter Tarif*.

    The generations 1994, 2004, 2007, 2009, 2012, 2013 and 2015 have rows of their own for
    ``delib_std``: 0 / 40 / 70 / 100 / 100 %, the *Leistungsspektrum* of the *Pflegestufen* of
    1992 carried over to the grades (decision of the owner, 2026-11-30).  ``bahr`` and the
    other generations read the rows of every generation.

    The rows of every generation (``table_rows``; docs/core.md, "Values per
    tariff and generation").
    """
    return table_rows(benefit_scale_file, ("benefit_scale_id", "pflegegrad"), "-")   # noqa: F821


def incidence_table():
    """Annual incidence into **any** *Pflegegrad* by sex and age, from *incidence_table.csv*.

    A **[std]** exponential proxy capped at ``inc_cap``.  It is the rate of leaving the
    active state for care; the grade actually entered is drawn from ``entry_share`` in
    *care_table.csv*, because entry is not uniformly at the lowest grade.

    The rows of every generation (``table_rows``; docs/core.md, "Values per
    tariff and generation").
    """
    return table_rows(incidence_file, ("sex", "age"), "-")           # noqa: F821


def care_table():
    """The in-care transitions in five rows, from *care_table.csv*.

    ``entry_share`` is the distribution of the grade first entered and sums to 1.00;
    ``det_rate`` the annual deterioration rate to the next grade up, zero at grade 5; and
    ``rec_rate`` the annual recovery rate to the grade below — to the active state from
    grade 1 — before the age damping.  The mortality of a grade is no column here: it is
    the grade's table of the table factory.

    ``entry_share`` is deliberately **not** the stock distribution of about
    9 / 44 / 27 / 14 / 6 %: entrants skew lower than the stock because deterioration moves
    people up over a spell, and using the stock as the entry mix is a listed pitfall.

    The rows of every generation (``table_rows``; docs/core.md, "Values per
    tariff and generation").
    """
    return table_rows(care_file, "pflegegrad", "-")                  # noqa: F821


def surrender_table():
    """The guaranteed *Rückkaufswert* as a fraction of premiums paid to date.

    Read from *surrender_table.csv*, by *Versicherungsjahr* ``y(t) = t // 12 + 1``, 1 to 40:
    year ``k``'s ratio applies throughout policy year ``k``, ``t = 12(k - 1) … 12k - 1``,
    and year 40's applies thereafter, intermediate years interpolated in the shipped file.
    It is the **current** policy year, not the completed one — a surrender at ``t = 24``,
    two completed years, already takes year 3's ratio.  The
    scale-free form, which is the form a German contract states.  The shape encodes two
    cited facts — the 25 ‰ *Zillmerung* allowance, which is why the first two years are
    zero, and the § 169 Abs. 3 VVG five-year spread floor, which is why it turns positive
    in year three — and no cited level, because none was established.

    The rows of every generation (``table_rows``; docs/core.md, "Values per
    tariff and generation").
    """
    return table_rows(surrender_file, "policy_year", "-")           # noqa: F821


def benefit_scale_table_dict():
    """The *Leistungsstaffel* as a dict by column: ``{column: {(benefit_scale_id, grade): pct}}``.

    Built once per model from ``benefit_scale_table()``, keyed by the tuple of its two index
    columns; ``Projection.benefit_pct`` reads its ``benefit_pct`` column.
    """
    return benefit_scale_table().to_dict()


def benefit_scale_table_generations():
    """The generations with rows of their own in ``benefit_scale_file``, ``table_generations``."""
    return table_generations(benefit_scale_file, ("benefit_scale_id", "pflegegrad"))   # noqa: F821


def benefit_scale_table_dict_of(generation):
    """``benefit_scale_table_dict()`` of ``generation``, ``table_dict_of``: the rows of every
    generation for ``-``, each replaced by the generation's own row of its key else."""
    return table_dict_of(benefit_scale_file, ("benefit_scale_id", "pflegegrad"), generation)   # noqa: F821


def incidence_table_dict():
    """The incidence table as a dict by column: ``{column: {(sex, age): rate}}``.

    Built once per model from ``incidence_table()``, keyed by the tuple of its two index
    columns; ``Projection.inc_rate`` and ``tar_inc_rate`` read its ``inc_rate`` column.
    """
    return incidence_table().to_dict()


def incidence_table_generations():
    """The generations with rows of their own in ``incidence_file``, ``table_generations``."""
    return table_generations(incidence_file, ("sex", "age"))         # noqa: F821


def incidence_table_dict_of(generation):
    """``incidence_table_dict()`` of ``generation``, ``table_dict_of``: the rows of every
    generation for ``-``, each replaced by the generation's own row of its key else."""
    return table_dict_of(incidence_file, ("sex", "age"), generation)   # noqa: F821


def care_table_dict():
    """The in-care basis as a dict by column: ``{column: {pflegegrad: value}}``.

    Built once per model from ``care_table()``; ``Projection.inc_share``, ``det_rate`` and
    ``rec_rate`` read its columns.
    """
    return care_table().to_dict()


def care_table_generations():
    """The generations with rows of their own in ``care_file``, ``table_generations``."""
    return table_generations(care_file, "pflegegrad")                # noqa: F821


def care_table_dict_of(generation):
    """``care_table_dict()`` of ``generation``, ``table_dict_of``: the rows of every
    generation for ``-``, each replaced by the generation's own row of its key else."""
    return table_dict_of(care_file, "pflegegrad", generation)        # noqa: F821


def surrender_table_dict():
    """The *Rückkaufswert* ratios as a dict by column: ``{column: {policy_year: ratio}}``.

    Built once per model from ``surrender_table()``, the policy year **1-based**;
    ``Projection.rkw_pp`` reads its ``rkw_prem_ratio`` column.
    """
    return surrender_table().to_dict()


def surrender_table_generations():
    """The generations with rows of their own in ``surrender_file``, ``table_generations``."""
    return table_generations(surrender_file, "policy_year")         # noqa: F821


def surrender_table_dict_of(generation):
    """``surrender_table_dict()`` of ``generation``, ``table_dict_of``: the rows of
    every generation for ``-``, each replaced by the generation's own row of its key else."""
    return table_dict_of(surrender_file, "policy_year", generation)   # noqa: F821


def surrender_table_last_year():
    """The last policy year of ``surrender_table()``, its largest ``policy_year``: 40.

    Built once per model from its index, which runs from 1 without a gap;
    ``Projection.rkw_pp`` caps the policy year at it, so that the last row's ratio applies
    to every later year.
    """
    return int(surrender_table().index.max())


def pflegegrad_count():
    """The number of *Pflegegrade*, the rows of ``care_table()``: 5.

    Built once per model; the grades run from 1 without a gap, as the table's index
    ``pflegegrad`` does.  The projection's state ledgers, their checks and the frame of
    ``result_states`` loop over ``1 .. pflegegrad_count()`` and read the top grade as it,
    and ``claim_status`` accepts the states ``none`` and ``pg1`` to ``pg<n>`` from it.
    """
    return len(care_table())


# ---------------------------------------------------------------------------
# References

model_point_file = "model_point_table.csv"

benefit_scale_file = "benefit_scale_table.csv"

incidence_file = "incidence_table.csv"

care_file = "care_table.csv"

lapse_file = "lapse_table.csv"

surrender_file = "surrender_table.csv"

prem_freq_file = "prem_freq_table.csv"

param_file = "param_tariff_type.csv"

pd = ("Module", "pandas")
