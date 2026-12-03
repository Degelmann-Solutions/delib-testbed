# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""Input data shared by every by-policy projection.

The eight input CSVs are read here, **once per model**, and referenced from
:mod:`~.Index_DE_S.Projection` as ``data``. The schema files of the model points beside
them, ``schema_columns.csv`` and ``schema_values.csv``, are read here as well, by cells
inherited from the core, by their fixed names and without a filename Reference;
``schema_neutral.csv`` is read by no cell. :mod:`~.Index_DE_S.Projection` is
parameterized by ``point_id``, so each ``Projection[N]`` is a separate ItemSpace with
its own cells cache; if the readers lived there, every model point would re-read every
file. Holding them in an unparameterized Space reads each file once no matter how many
policies are projected.

Inputs are **external files**: plain CSVs in the model folder's parent directory,
``products/indexpolice/``, rather than data stored inside the model. The model folder
therefore holds nothing but formulas — no ``_data/``, no IOSpec, no embedded values — so
a diff of the model shows logic changes only. This follows ``annuallife.TradLife_A``;
contrast ``basiclife.BasicTerm_S``, which keeps its inputs *inside* the model through
modelx's IOSpec machinery.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``Index_DE_S`` folder without its parent's CSVs produces a model that reads and then
fails on first evaluation.

:func:`input_dir` resolves the directory from ``_model.path.parent`` at run time, so the
model works wherever the repository is checked out. Each table has a filename Reference
and a reader Cells:

=====================  ==========================  ==========================
Reference              Cells                       File
=====================  ==========================  ==========================
model_point_file       model_point_table()         model_point_table.csv
index_return_file      index_return_table()        index_return_table.csv
index_param_file       index_param_table()         index_param_table.csv
surplus_rate_file      surplus_rate_table()        surplus_rate_table.csv
election_file          election_table()            election_table.csv
lapse_file             lapse_table()               lapse_table.csv
prem_freq_file         prem_freq_table()           prem_freq_table.csv
param_file             param()                     param_tariff_type.csv
=====================  ==========================  ==========================

Beside each reader stands a dict cell ``<reader>_dict()``, the same table as plain Python
dicts by column, built once per model, which the projection's lookups read instead of
``DataFrame.loc``: the core's for ``model_point_table``, ``lapse_table`` and
``prem_freq_table``, this space's ``index_return_table_dict``,
``index_param_table_dict``, ``surplus_rate_table_dict`` and ``election_table_dict``.

.. rubric:: Every table but the model point table is a [std] construction

Nothing about an *Indexpolice* — no Cap level, no *Partizipationsquote*, no declared
surplus rate, no charge, no lapse rate — was established for any German carrier: direct
HTTP egress was blocked in the build environment and the session's search budget was
exhausted before this product was researched. Every assumption file therefore carries a
per-row ``provenance`` tag that says so in the library's own vocabulary, and the tags are
overwhelmingly ``[std]``. That is the honest form of the evidence, not a placeholder for
better data that was withheld.

**No mortality table is read here.** The death rates come from the core's table factory:
the tariff chooses the table ``dav2008t_proxy`` in the row ``mort_table`` of
``param_tariff_type.csv``, a **[std]** first-order proxy of **DAV 2008 T** on the law of
Makeham, distinct by sex over ages 0-120, and the projection takes 0.75 of its rate, the
row ``mort_be_factor``, as the best estimate. The generation 2007 (issue 2007 to 2011) reads
instead the table ``dav1994t_proxy``, a **[std]** proxy of **DAV 1994 T** in force when its
contracts were concluded, through the row ``mort_table,2007,-,-,dav1994t_proxy,0,1.0`` of
``param_table_keys.csv``; the annuitants are not affected. The first-order rate of the reserve reads the
unisex blend of both sexes, or the insured's own sex for the generations 2007 and 2012, through
the item ``mort_tariff_unisex`` of ``param_tariff_type.csv`` and ``param_keyed.csv``. The market bases are **DAV 2008 T** for death
cover and **DAV 2004 R**, a *Generationentafel* in attained age *and* calendar year, for
every annuity promise: they are the property of the Deutsche Aktuarvereinigung, are not
public, and are cited by name in this library rather than redistributed. The annuitants in
payment die on the Rententafel ``dav2004r_proxy`` of the item ``annuity_mort_table``, a
generational proxy of DAV 2004 R read at the year of birth. The death table is a **period**
table with no selection effect, and it governs the deaths before *Rentenbeginn* only. Neither
property matters much *here*, because mortality in this model is a
**timing** assumption and not an amount assumption — the death benefit is the account
value with a floor, not a sum at risk — but both matter greatly to the *Rentenfaktor*
that the terminal capital buys, which is why the *Rentenfaktor* is a **[std]** input
rather than a computed one.

``index_return_table.csv`` is the file the whole product turns on: one row per
``(index_id, t)`` and twelve monthly returns ``m01 ... m12``, as decimals. Three paths
ship, and each is reproducible from its own provenance tag rather than taken on trust:

* ``eqidx_vol17`` — a broad equity **price index**, from
  ``numpy.random.default_rng(20260829).normal(0.0060, 0.0500, size=(40, 12))`` rounded to
  four decimal places (0.60 % a month at an annualised 17.3 %). **Rows ``t = 8`` and
  ``t = 9`` — policy years 9 and 10 on the 0-based index — are overwritten** with the
  research file's constructed Example A and Example B, so that the two *Indexjahre* the
  mechanic turns on are *reproduced by the model* rather than restated in prose. The
  anchors a substitute path must preserve are those two rows: ``t = 8`` must sum, capped
  at 3 %, to **+8.90 %**, and ``t = 9`` must sum to **-2.60 %** while its compounded raw
  return is **+6.4402 %**.
* ``houseidx_vol5`` — the volatility-targeted house multi-asset index, from
  ``numpy.random.default_rng(20260830).normal(0.0025, 0.0144, size=(40, 12))`` rounded to
  four decimal places, carrying a 6 % Cap and a 100 % *Partizipationsquote* in
  ``index_param_table.csv`` because a low-volatility underlying is cheap to buy options on.
* ``zero_path`` — every monthly return exactly zero. Not a scenario but an **instrument**:
  it isolates the guaranteed accumulation, makes every *Indexjahr* credit exactly 0.00 EUR,
  and lets the *Beitragsgarantie* floor be tested where it actually binds.

``index_param_table.csv`` carries the monthly Cap and the *Partizipationsquote* per
``(index_id, t)``, so that a path can be repriced year by year without a formula change.
**The Cap and the declared surplus rate in ``surplus_rate_table.csv`` are not independent
parameters** — the Cap is the level at which the option strip costs the budget — and the
shipped pair (3.00 %, 2.50 %) is not mutually consistent at this volatility. The
projection reports the diagnostic ``index_budget_ratio()`` for exactly that reason.

``election_table.csv`` carries the *Wahlrecht* path ``w(t)``, the fraction of the year's
declared surplus directed to the index arm: ``always_index``, ``always_safe``,
``half_half`` and ``switch_at_15``. It is a **behavioural** assumption and not a
contractual one, and no election distribution for this product family is established.

``model_point_table.csv`` is the one file with no ``provenance`` column, and that
exemption is the library's only one: a model point is a *configuration* — one policy's
own terms — rather than an assumption, and tagging it row by row would repeat the same
provenance once per policy. Thirteen points ship; point 1 is the anchor cell of the
technical notes' worked example, and point 8 is an in-force cell whose first projected
*Indexjahr* is ``t = 8``, so it reproduces the research file's Examples A and B on a
50,000.00 EUR base to the euro.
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

def index_return_table():
    """The twelve monthly index returns of each *Indexjahr*, from *index_return_table.csv*.

    Indexed by ``(index_id, t)``, with value columns ``m01`` ... ``m12`` as decimal
    returns.  Wide rather than long because the twelve observations of an *Indexjahr*
    live **inside** one annual step: the contract's clock is annual, and this is what
    keeps ``Index_DE_S`` an ``_A`` model while the genuinely unit-linked ``FRV_DE_S`` is
    ``_S``.  All three shipped paths are **[std]**; see the Space docstring for how each
    was constructed and which rows a replacement must preserve.

    The rows of every generation (``table_rows``; docs/core.md, "Values per
    tariff and generation").
    """
    return table_rows(index_return_file, ("index_id", "t"), "-")    # noqa: F821


def index_param_table():
    """The monthly Cap and the *Partizipationsquote* by index and year.

    Read from *index_param_table.csv*, indexed by ``(index_id, t)``: ``cap`` is the
    ceiling ``C`` applied to each month's return before the twelve are summed, ``quote``
    the fraction ``q`` of the year's compounded movement in the alternative payoff design.
    Both are per year, because the insurer redetermines them for each *Indexjahr*; the
    shipped paths hold them level only because no level for any carrier and any year was
    established.

    The rows of every generation (``table_rows``; docs/core.md, "Values per
    tariff and generation").
    """
    return table_rows(index_param_file, ("index_id", "t"), "-")     # noqa: F821


def surplus_rate_table():
    """The declared *Überschussanteilsatz* by year, from *surplus_rate_table.csv*.

    Indexed by the model's 0-based ``t``, so its first row is ``t = 0``, the first policy
    year.  This rate **is** the option budget: for a contract in the index arm
    the same declared amount that a classic contract would receive as interest is spent on
    the option package instead.  It is exogenous here — the model consumes a declared rate
    and does not derive one from an investment result under the MindZV minimum.

    The rows of every generation (``table_rows``; docs/core.md, "Values per
    tariff and generation").
    """
    return table_rows(surplus_rate_file, "t", "-")                  # noqa: F821


def election_table():
    """The *Wahlrecht* election paths, from *election_table.csv*.

    Indexed by ``(elect_id, t)``; ``w`` is the fraction of that year's declared surplus
    directed to the *Indexbeteiligung*, the remainder being credited as *sichere
    Verzinsung*.  ``w`` in [0, 1] rather than a binary flag, because some tariffs permit a
    partial election and all-or-nothing is then the special case.

    The rows of every generation (``table_rows``; docs/core.md, "Values per
    tariff and generation").
    """
    return table_rows(election_file, ("elect_id", "t"), "-")        # noqa: F821


def index_return_table_dict():
    """The monthly index returns as a dict by column: ``{"m01" ... "m12": {(index_id, t): r}}``.

    Built once per model from ``index_return_table()``, keyed by the tuple of its two index
    columns; ``Projection.index_return`` reads the column of the month.
    """
    return index_return_table().to_dict()


def index_return_table_generations():
    """The generations with rows of their own in ``index_return_file``, ``table_generations``."""
    return table_generations(index_return_file, ("index_id", "t"))  # noqa: F821


def index_return_table_dict_of(generation):
    """``index_return_table_dict()`` of ``generation``, ``table_dict_of``: the rows of
    every generation for ``-``, each replaced by the generation's own row of its key else."""
    return table_dict_of(index_return_file, ("index_id", "t"), generation)   # noqa: F821


def index_param_table_dict():
    """The Cap and the *Partizipationsquote* as a dict by column: ``{column: {(index_id, t): v}}``.

    Built once per model from ``index_param_table()``; ``Projection.index_cap`` and
    ``index_quote`` read its ``cap`` and ``quote`` columns.
    """
    return index_param_table().to_dict()


def index_param_table_generations():
    """The generations with rows of their own in ``index_param_file``, ``table_generations``."""
    return table_generations(index_param_file, ("index_id", "t"))   # noqa: F821


def index_param_table_dict_of(generation):
    """``index_param_table_dict()`` of ``generation``, ``table_dict_of``: the rows of
    every generation for ``-``, each replaced by the generation's own row of its key else."""
    return table_dict_of(index_param_file, ("index_id", "t"), generation)   # noqa: F821


def surplus_rate_table_dict():
    """The declared rates as a dict by column: ``{column: {t: rate}}``.

    Built once per model from ``surplus_rate_table()``; ``Projection.surplus_rate`` reads
    its ``surplus_rate`` column.
    """
    return surplus_rate_table().to_dict()


def surplus_rate_table_generations():
    """The generations with rows of their own in ``surplus_rate_file``, ``table_generations``."""
    return table_generations(surplus_rate_file, "t")                # noqa: F821


def surplus_rate_table_dict_of(generation):
    """``surplus_rate_table_dict()`` of ``generation``, ``table_dict_of``: the rows of
    every generation for ``-``, each replaced by the generation's own row of its key else."""
    return table_dict_of(surplus_rate_file, "t", generation)        # noqa: F821


def election_table_dict():
    """The election paths as a dict by column: ``{column: {(elect_id, t): w}}``.

    Built once per model from ``election_table()``; ``Projection.elect_index`` reads its
    ``w`` column.
    """
    return election_table().to_dict()


def election_table_generations():
    """The generations with rows of their own in ``election_file``, ``table_generations``."""
    return table_generations(election_file, ("elect_id", "t"))      # noqa: F821


def election_table_dict_of(generation):
    """``election_table_dict()`` of ``generation``, ``table_dict_of``: the rows of
    every generation for ``-``, each replaced by the generation's own row of its key else."""
    return table_dict_of(election_file, ("elect_id", "t"), generation)   # noqa: F821


def lapse_table_index():
    """The index column of *lapse_table.csv*: the model's 0-based ``t``.

    So the table's first row is ``t = 0``, the first policy year.  The rates are the base
    surrender rates **before** the terminal-year override: in the final period the
    projection applies zero, because the end of that period is *Rentenbeginn* and the
    survivors leave as maturities rather than as surrenders.  The step at ``t = 11``
    (policy year 12) is the § 20 Abs. 1 Nr. 6 EStG tax threshold and is the shape's whole
    point; the levels are **[std]**.

    Override reason: the table is keyed by the model's 0-based ``t``, not by the 1-based
    policy year, products/indexpolice/technical-notes.md:561
    """
    return "t"


# ---------------------------------------------------------------------------
# References

model_point_file = "model_point_table.csv"

index_return_file = "index_return_table.csv"

index_param_file = "index_param_table.csv"

surplus_rate_file = "surplus_rate_table.csv"

election_file = "election_table.csv"

lapse_file = "lapse_table.csv"

prem_freq_file = "prem_freq_table.csv"

param_file = "param_tariff_type.csv"

pd = ("Module", "pandas")
