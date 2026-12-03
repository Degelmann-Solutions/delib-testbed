# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The shared by-policy cells; a product's ``Projection`` inherits them as ``CoreProjection``.

The space is parameterized by ``point_id``, like the product's ``Projection``. Its cells use
the names the product's ``Projection`` defines: ``data`` for the product's ``Data``,
``tables`` for the table factory and ``point_id`` for the selected model point. Its one
Reference, the Module ``types``, is inherited by every product's ``Projection``.
"""

from modelx.serialize.jsonvalues import *

_formula = lambda point_id: None

_bases = []

_allow_none = None

_spaces = []

# ---------------------------------------------------------------------------
# Cells

def model_point():
    """The selected model point as a dict by column.

    The row is shared with ``data.model_point_table_dict()``, so it is returned read-only, as
    a ``types.MappingProxyType``: a cell that assigned into it would change the point for
    every later read, and raises ``TypeError`` instead.

    A point the schema of the model points refuses (``data.model_point_refused()``) raises
    ``ValueError`` with the message of the refusal, which names the column, the value and
    the allowed range; every cell of the point reads its columns here, so the point ends
    there and the other points run.
    """
    refused = data.model_point_refused()                             # noqa: F821
    if point_id in refused:                                          # noqa: F821
        raise ValueError(refused[point_id]["message"])               # noqa: F821
    return types.MappingProxyType(                                   # noqa: F821
        data.model_point_table_dict()[point_id])                     # noqa: F821


def policy_id():
    """The policy identifier of the selected model point; reporting only."""
    return model_point()["policy_id"]                                # noqa: F821


def contract_id():
    """The contract the model point is a slice of, its ``contract_id`` column, as text.

    The model points that state one ``contract_id`` are one contract, each a slice of it
    (*Scheibe*): the contract as concluded, an increase by *Dynamik*, a *Zuzahlung* and the
    like, ``slice_kind()``; a contract of one slice states its ``policy_id``.  The read cell
    of the column: a rule reads the contract here, never ``model_point()["contract_id"]``.
    """
    return str(model_point()["contract_id"])                         # noqa: F821


def slice_no():
    """The number of the slice within its contract, its ``slice_no`` column, from 1.

    Rows of one contract that state the same number are the books of one slice, a policy
    split into cohorts (its paying and its premium-free cohort, for instance).
    """
    return int(model_point()["slice_no"])                            # noqa: F821


def slice_kind():
    """What gave rise to the slice, its ``slice_kind`` column, as text: a value of the
    shared list ``slice_kind``, ``stamm`` for the contract as concluded."""
    return str(model_point()["slice_kind"])                          # noqa: F821


def is_stamm_slice():
    """Whether the model point is a row of the *Stammscheibe* of its contract, the slice of
    the kind ``stamm``: ``slice_kind() == "stamm"``.  Reads the point alone, no other slice."""
    return slice_kind() == "stamm"                                   # noqa: F821


def contract_slices():
    """The slices of the model point's contract: ``{slice_no: (point_id, ...)}``.

    The rows of the model point table that state the point's ``contract_id``
    (``data.contract_points()``), the point itself among them, grouped by their
    ``slice_no`` in ascending order, the rows of a slice in the table's order: more than one
    where the slice is split into books.  ``{slice_no(): (point_id,)}`` on a contract of one
    slice in one row.  Read off the rows of the table, never off the ``Projection`` of
    another point: no slice knows the computation of another, and every slice of a contract
    reads the same slices.  Raises ``ValueError`` where the schema refuses a row of the
    contract, so that no slice computes its contract without it.
    """
    contract = contract_id()                                         # noqa: F821
    refused = data.model_point_refused()                             # noqa: F821
    table = data.model_point_table_dict()                            # noqa: F821
    slices = {}
    for point in data.contract_points()[point_id]:                   # noqa: F821
        if point in refused:
            raise ValueError(f"contract {contract}: the schema refuses its row, model point"
                             f" {point}")
        slices.setdefault(int(table[point]["slice_no"]), []).append(point)
    return {number: tuple(slices[number]) for number in sorted(slices)}


def contract_slice_value(number, column):
    """The value the slice ``number`` of the contract states in ``column``, a column of the
    model point table, as the typed read of the table gives it.

    The value of the rows of the slice in ``contract_slices()``; the books of a slice state
    one value in a column of the slice (its sum insured, its premium, its kind), and
    ``ValueError`` is raised where they differ, as in a column of the state of a book.  A
    ``number`` that is no slice of the contract raises ``KeyError``.  Called with the
    column's name as a string literal, ``contract_slice_value(n, "<column>")``.
    """
    table = data.model_point_table_dict()                            # noqa: F821
    values = [table[point][column] for point in contract_slices()[number]]   # noqa: F821
    if any(value != values[0] for value in values):
        raise ValueError(f"contract {contract_id()}: the rows of slice {number} state"   # noqa: F821
                         f" different values in {column}: {values}")
    return values[0]


def contract_slice_count():
    """The number of slices of the contract, the books of a slice counted once; 1 on a
    contract of one slice."""
    return len(contract_slices())                                    # noqa: F821


def contract_stamm_slice():
    """The ``slice_no`` of the *Stammscheibe* of the contract, its slice of the kind ``stamm``.

    Raises ``ValueError`` where the contract has no slice of that kind or more than one.  A
    rule reads a column of the *Stammscheibe* as
    ``contract_slice_value(contract_stamm_slice(), "<column>")``.
    """
    found = [number for number in contract_slices()                  # noqa: F821
             if contract_slice_value(number, "slice_kind") == "stamm"]   # noqa: F821
    if len(found) != 1:
        raise ValueError(f"contract {contract_id()} has {len(found)} slices of the kind"  # noqa: F821
                         f" stamm, not one")
    return found[0]


def contract_sum(column):
    """The sum over the slices of the contract of the value each states in ``column``, a
    number column of the model point table: a per-policy value of the contract.

    Each slice counts once, with the value of ``contract_slice_value``, so the books of a
    slice are not added; the slices are added in the order of ``slice_no``, so that every
    slice of a contract gives the same sum.  On a contract of one slice it is the slice's
    own value as a ``float``.  The value a slice states, not what a cell of the slice
    computes from it.  Called with the column's name as a string literal,
    ``contract_sum("<column>")``.
    """
    return sum(float(contract_slice_value(number, column))           # noqa: F821
               for number in contract_slices())                      # noqa: F821


def contract_sum_assured():
    """The sum insured of the contract, ``contract_sum("sum_assured")``: the sum over its
    slices of the sum insured each states; ``sum_assured()`` on a contract of one slice."""
    return contract_sum("sum_assured")                               # noqa: F821


def contract_prem_gross_level_pp():
    """The level annual gross premium of the contract per policy,
    ``contract_sum("prem_gross_level_pp")``: the sum over its slices of the premium each
    states, the column as written; on a contract of one slice the column of the slice."""
    return contract_sum("prem_gross_level_pp")                       # noqa: F821


def tariff_id():
    """The tariff of the model point within its class, its ``tariff_id`` column, as text.

    A key of the class's value list ``tariff_id`` (the product's ``schema_values.csv``), as
    a file keyed by the tariff names it.  The read cell of the column: a rule that gives a
    value per tariff reads the tariff here, never ``model_point()["tariff_id"]`` itself.
    """
    return str(model_point()["tariff_id"])                           # noqa: F821


def tariff_generation():
    """The tariff generation the model point is read on, as text.

    A value of the shared list ``tariff_generation`` (``1942``, ``1967``, ``1987`` …), as a
    file keyed by the generation names it; the typed read of the table gives the year as a
    number, which is turned into its text here.  The read cell of the column: a rule that
    gives a value per generation reads the generation here, never
    ``model_point()["tariff_generation"]`` itself.

    It is the point's own ``tariff_generation`` column, except for an increase agreed on the
    basis at inception: a point that is not the *Stammscheibe* of its contract
    (``is_stamm_slice()`` false) with ``increment_basis()`` = ``inception`` reads the generation
    the *Stammscheibe* states, ``contract_slice_value(contract_stamm_slice(), "tariff_generation")``
    (``docs/core.md``, "The contract and its slices", rule 4).  The *Stammscheibe* itself and an
    increase on ``current`` read their own row; ``contract_stamm_slice()`` raises ``ValueError``
    where the contract has no or more than one *Stammscheibe*.
    """
    if is_stamm_slice() or increment_basis() != "inception":         # noqa: F821
        return str(model_point()["tariff_generation"])               # noqa: F821
    return str(contract_slice_value(contract_stamm_slice(), "tariff_generation"))   # noqa: F821


def sales_channel():
    """The sales channel of the model point, its ``sales_channel`` column, as text: a value of
    the list ``sales_channel``, ``standard``, ``makler`` or ``direkt``; any other value raises.

    A read cell of a tariff feature (docs/core.md, "The tariff features"): what a channel
    changes, the acquisition cost, its split and the commission, is a rule of the product,
    which asks this cell, never ``model_point()["sales_channel"]``.
    """
    v = model_point()["sales_channel"]                               # noqa: F821
    if v not in ("standard", "makler", "direkt"):
        raise ValueError("invalid sales_channel")
    return v


def is_net_tariff():
    """Whether the model point is a *Nettotarif*, its ``net_tariff`` column 1: a tariff
    without acquisition commission. The column is 0 or 1; any other value raises.

    The question cell of a tariff feature (docs/core.md, "The tariff features"): which
    loadings, costs and commissions a net tariff drops is a rule of the product.
    """
    v = int(model_point()["net_tariff"])                             # noqa: F821
    if v not in (0, 1):
        raise ValueError("invalid net_tariff")
    return v == 1


def is_kollektiv():
    """Whether the model point is a group tariff, its ``tariff_tier`` column ``kollektiv``.

    The column is ``einzel`` or ``kollektiv``; any other value raises. The question cell of
    a tariff feature (docs/core.md, "The tariff features"): what a group tariff reduces is
    a rule of the product.
    """
    v = model_point()["tariff_tier"]                                 # noqa: F821
    if v not in ("einzel", "kollektiv"):
        raise ValueError("invalid tariff_tier")
    return v == "kollektiv"


def rating_age_shift():
    """The age shift of a substandard risk in whole years, the model point's
    ``rating_age_shift`` column; 0 on the neutral point.

    A read cell of a tariff feature (docs/core.md, "The tariff features"): which tables
    read the life at the shifted age, and for how long, is a rule of the product; the
    keyed table access of a tariff (``table_access``) is another thing, a shift of the
    tariff's table for every life of a key.
    """
    return int(model_point()["rating_age_shift"])                    # noqa: F821


def manual_adj_pp_init():
    """The manual correction of the opening value per policy, in euros, the model point's
    ``manual_adj_pp_init`` column; 0.0 on the neutral point, and it may be negative.

    A read cell of a tariff feature (docs/core.md, "The tariff features"): which value the
    correction is added to, and when it may stand, is a rule of the product.
    """
    return float(model_point()["manual_adj_pp_init"])                # noqa: F821


def special_terms_key():
    """The key of the individually agreed special terms of the model point, its
    ``special_terms_id`` column, as text: a value of the list ``special_terms_id``,
    ``none``, ``sonder_a`` or ``sonder_b``; any other value raises.

    A read cell of a tariff feature (docs/core.md, "The tariff features"): what a key
    agrees is a rule of the product, and ``none`` agrees nothing.
    """
    v = model_point()["special_terms_id"]                            # noqa: F821
    if v not in ("none", "sonder_a", "sonder_b"):
        raise ValueError("special_terms_id " + str(v) + " is not modelled in this product")
    return v


def coinsurance_share():
    """The share of the contract this carrier holds in a coinsurance, the model point's
    ``coinsurance_share`` column, above 0 to 1; any other value raises. 1.0 on the neutral
    point.

    A read cell of a tariff feature (docs/core.md, "The tariff features"): which counts,
    flows and balances take the share is a rule of the product.
    """
    v = float(model_point()["coinsurance_share"])                    # noqa: F821
    if not 0.0 < v <= 1.0:
        raise ValueError("invalid coinsurance_share")
    return v


def param(item):
    """The parameter ``item`` for the model point: its value for the point's tariff and
    generation where the product's ``param_keyed.csv`` gives one, else ``data.param(item)``.

    The one read of a parameter in a ``Projection``, always called with the item's name as a
    string literal, ``param("<item>")``, so that the usage scan finds every item read.  Of
    the rows ``data.param_keyed()`` holds for the item, the row of the pair
    (``tariff_id()``, ``tariff_generation()``) holds first, then the row of the tariff for
    every generation, then the row of the generation for every tariff; the loader refuses
    an item with a row of either of the last two kinds and none of the pair.  For an item
    without such rows, the keys of the point are not read, and the value is the one of
    ``data.param`` for every point.  An unknown item raises ``KeyError`` there.
    """
    keyed = data.param_keyed().get(item)                             # noqa: F821
    if keyed is None:
        return data.param(item)                                      # noqa: F821
    for key in ((tariff_id(), tariff_generation()), (tariff_id(), "-"),
                ("-", tariff_generation())):
        if key in keyed:
            return keyed[key]
    return data.param(item)                                          # noqa: F821


def basis_set(purpose):
    """The values the product gives the set of calculation bases of ``purpose``: ``{item: value}``.

    ``purpose`` is one of ``data.basis_purposes()``: ``prem`` (*Beitrag*), ``res``
    (*Reserve*), ``surr`` (*Rückkaufswert*), ``bonus`` (*Überschuss*) or ``annuity``
    (*Verrentung*).  The rows of the
    product's ``param_basis.csv`` for it, ``data.param_basis_sets()``, ``{}`` where the file
    gives the purpose none, as on every shipped product.  Raises ``ValueError`` for any
    other purpose.  Read by :func:`param_basis` and :func:`int_rate`, the reads of a basis
    for a purpose; a rule reads those, never this cell.
    """
    sets = data.param_basis_sets()                                   # noqa: F821
    if purpose not in sets:
        raise ValueError("invalid purpose " + str(purpose))
    return sets[purpose]


def param_basis(purpose, item):
    """The parameter ``item`` of the set of calculation bases of ``purpose``.

    The value the product's ``param_basis.csv`` gives the item for the purpose
    (:func:`basis_set`), else ``param(item)``, the value every purpose reads: the tariff
    type's, or a value per tariff or generation.  Called with the item's name as a string
    literal, ``param_basis("<purpose>", "<item>")``, as ``param`` is, so that the usage scan
    finds every item read.  The read of a mortality item (a table choice ``<role>_table``, a
    first-order load) and of a cost loading (``load_*``) by a formula of a purpose.
    """
    values = basis_set(purpose)                                      # noqa: F821
    if item in values:
        return values[item]
    return param(item)                                               # noqa: F821


def int_rate(purpose):
    """The interest of the set of calculation bases of ``purpose``, a rate a year.

    The value the product's ``param_basis.csv`` gives the item ``rechnungszins`` for the
    purpose, else, for the purpose ``annuity``, the tariff's interest of the conversion, the
    optional item ``annuity_rechnungszins`` (*Verrentungszins*), where a layer holds it
    (:func:`annuity_rate_led`), else the contract's :func:`rechnungszins`, the rate every
    purpose reads.  The read of the interest by a formula of a purpose, where it read
    ``rechnungszins()``.
    """
    values = basis_set(purpose)                                      # noqa: F821
    if "rechnungszins" in values:
        return float(values["rechnungszins"])
    if purpose == "annuity" and annuity_rate_led():                  # noqa: F821
        return param("annuity_rechnungszins")                        # noqa: F821
    return rechnungszins()                                           # noqa: F821


def annuity_rate_led():
    """Whether the tariff leads an interest of its own for the conversion of a capital into an
    annuity, the optional item ``annuity_rechnungszins`` of its tariff-type or tariff file
    (``data.param_has``); where it does not, the purpose ``annuity`` reads the contract's
    :func:`rechnungszins`, as the annuity role reads the main role's table where the tariff
    leads no ``annuity_mort_table`` (:func:`annuity_role_led`)."""
    return data.param_has("annuity_rechnungszins")                   # noqa: F821


def mort_table_basis(purpose):
    """The table of the main mortality role in the set of calculation bases of ``purpose``.

    ``param_basis(purpose, "mort_table")``: the table the product's ``param_basis.csv``
    chooses for the purpose, else :func:`mort_table_name`, the table of the item
    ``mort_table``.
    """
    return param_basis(purpose, "mort_table")                        # noqa: F821


def table_generation(generations):
    """The generation whose rows a lookup of a table reads for the model point.

    ``generations`` is the table's ``data.<table>_generations()``, the generations with rows
    of their own in its file.  The point's ``tariff_generation()`` where it is one of them,
    else ``-``, the rows of every generation; for a table without rows of a generation of
    their own the point's generation is not read.  A lookup reads
    ``data.<table>_dict_of(table_generation(data.<table>_generations()))`` where it read
    ``data.<table>_dict()``.
    """
    if not generations:
        return "-"
    if tariff_generation() in generations:
        return tariff_generation()
    return "-"


def table_access_of(item, sex_code, smoker_code):
    """The keyed access of the table choice ``item`` for a life of ``sex_code`` and
    ``smoker_code``: ``(table, age_shift, factor)``, or ``()``.

    Of the rows the product's ``param_table_keys.csv`` gives the item
    (``data.param_table_keys()``), the row whose keys hold for the point's
    ``tariff_generation()``, for ``sex_code`` and for ``smoker_code``, each key ``-`` or the
    life's value, and that names the most of them; the loader leaves one such row at most
    for every life.  ``()`` where the item has no row that holds for the life, also on
    every product without the file: the life then reads the table the item names, at age
    shift 0 and factor 1.  The point's generation is read only where a row of the item names
    a generation.  Called with the item's name as a string literal,
    ``table_access_of("<item>", ...)``, so that the usage scan finds it.
    """
    rows = data.param_table_keys().get(item)                         # noqa: F821
    if rows is None:
        return ()
    generation = "-"
    if any(year != "-" for year, _sex, _smoker in rows):
        generation = tariff_generation()                             # noqa: F821
    life = (generation, sex_code, smoker_code)
    found, named = (), -1
    for key, access in rows.items():
        if all(k in ("-", v) for k, v in zip(key, life)):
            count = sum(k != "-" for k in key)
            if count > named:
                found, named = access, count
    return found


def table_access(item, sex_code):
    """The keyed access of the table choice ``item`` for the insured life of ``sex_code``:
    ``table_access_of(item, sex_code, <smoker status>)``, ``(table, age_shift, factor)`` or
    ``()``.

    The smoker status is the insured life's, :func:`smoker_key`, read only where a row of
    the item names a smoker status; ``sex_code`` is an argument, since a unisex blend reads
    the table of both sexes for one life.  ``()`` without a row of the item, the model
    point unread.  Called with the item's name as a string literal,
    ``table_access("<item>", ...)``, so that the usage scan finds it.
    """
    rows = data.param_table_keys().get(item)                         # noqa: F821
    if rows is None:
        return ()
    smoker_code = "-"
    if any(status != "-" for _year, _sex, status in rows):
        smoker_code = smoker_key()                                   # noqa: F821
    return table_access_of(item, sex_code, smoker_code)              # noqa: F821


def age_shift_of(item, generation, sex_code, year):
    """The age shift by year of birth of the table choice ``item`` for a life of the
    generation ``generation``, of ``sex_code`` and born in ``year``: whole years, 0 where no
    row holds.

    Of the rows the product's ``param_age_shift.csv`` gives the item
    (``data.param_age_shift()``), the one whose generation and sex are ``-`` or the life's
    and whose interval of birth years holds ``year``; the loader leaves one at most.  0
    without a row of the item, also on every product without the file.  Called with the
    item's name as a string literal, ``age_shift_of("<item>", ...)``, so that the usage scan
    finds it.
    """
    rows = data.param_age_shift().get(item)                          # noqa: F821
    if rows is None:
        return 0
    for row_generation, row_sex, year_from, year_to, shift in rows:
        if (row_generation in ("-", generation) and row_sex in ("-", sex_code)
                and year_from <= year <= year_to):
            return shift
    return 0


def age_shift_at(item, sex_code, life):
    """The age shift by year of birth of the table choice ``item`` for the life ``life`` of
    the point, 1 the insured, 2 the second life, of ``sex_code``: whole years, 0 where no
    row holds.

    :func:`age_shift_of` at the point's ``tariff_generation()``, read only where a row of the
    item names a generation, and at the life's year of birth, :func:`birth_year` or
    :func:`birth_year2`, read only where the item has a row: without the file the point is
    not read.  A role's access adds it to the age shift of its keyed access, so that the
    base table is read at the attained age plus both shifts.  Called with the item's name as
    a string literal, ``age_shift_at("<item>", ...)``, so that the usage scan finds it.
    """
    rows = data.param_age_shift().get(item)                          # noqa: F821
    if rows is None:
        return 0
    generation = "-"
    if any(row[0] != "-" for row in rows):
        generation = tariff_generation()                             # noqa: F821
    year = birth_year() if life == 1 else birth_year2()              # noqa: F821
    return age_shift_of(item, generation, sex_code, year)            # noqa: F821


def sum_assured():
    """The sum insured at issue, from the model point's ``sum_assured`` column."""
    return float(model_point()["sum_assured"])                       # noqa: F821


def sum_assured_changes():
    """The agreed changes of the sum insured: pairs ``(m, value)``, the event month from
    which the sum insured is ``value``; ``()``, none.

    The hook of :func:`sum_assured_mth`.  Empty in the core, which agrees no change of its
    own; a rule that changes the sum from an event month on (an increase by
    *Nachversicherung*, a reduction) returns the pair from the columns of its event.
    """
    return ()


def sum_assured_mth(t):
    """The sum insured in month t: ``sum_assured()`` changed by ``sum_assured_changes()``,
    ``event_value``; ``sum_assured()`` in every month where no change is agreed."""
    return float(event_value(sum_assured(), sum_assured_changes(), t))   # noqa: F821


def rating_factor():
    """The *Risikozuschlag*, a multiplier from the model point; 1.00 at standard rates."""
    return float(model_point()["rating_factor"])                     # noqa: F821


def scenario_id():
    """The key of the model point's scenario path, from its ``scenario_id`` column."""
    return model_point()["scenario_id"]                              # noqa: F821


def karenz_m():
    """K: the *Karenzzeit*, the deferment of payment from the onset of a claim, in months."""
    return int(model_point()["karenz_m"])                            # noqa: F821


def pols_if_init():
    """The policy count the model point stands for, from its ``pols_if_init`` column.

    The opening value of ``pols_if`` at ``t_start()``: no decrement has been applied when the
    frame opens, so the first ``pols_if`` of the result equals it exactly.  A contract-book
    attribute and so data, not code; 1.0 where the projection is per policy.
    """
    return float(model_point()["pols_if_init"])                      # noqa: F821


def prem_freq():
    """The premium payment frequency, a key into the product's *prem_freq_table.csv*.

    ``annual``, ``half_yearly``, ``quarterly`` or ``monthly``, from the model point's
    ``prem_freq`` column.  Raises ``ValueError`` for a frequency the table has no row for.
    """
    v = model_point()["prem_freq"]                                   # noqa: F821
    if v not in data.prem_freq_table_dict()["instalments"]:          # noqa: F821
        raise ValueError("invalid prem_freq " + str(v))
    return v


def prem_freq_load():
    """phi: the *Ratenzahlungszuschlag* for ``prem_freq()``, from *prem_freq_table.csv*.

    1.0 for a single premium, ``prem_form() == "single"``: the loading prices the
    instalments of a *laufender Beitrag*, and an *Einmalbeitrag* has none, so the frequency
    is not read.
    """
    if prem_form() == "single":
        return 1.0
    return float(data.prem_freq_table_dict()[                        # noqa: F821
        "prem_freq_load"][prem_freq()])                              # noqa: F821


def instalments():
    """The number of premium instalments a year for ``prem_freq()``: 1, 2, 4 or 12."""
    return int(data.prem_freq_table_dict()[                          # noqa: F821
        "instalments"][prem_freq()])                                 # noqa: F821


def prem_cycle():
    """Months between premium instalments: 12 annual, 6 half-yearly, 3 quarterly, 1 monthly.

    ``12 // instalments()``, the months of a year over the instalments in it: arithmetic of
    the elected frequency rather than an assumption, so no table holds it.
    """
    return 12 // instalments()


def prem_freq_changes():
    """The agreed changes of the premium payment frequency: pairs ``(m, frequency)``, the
    event month from which the premium is paid at ``frequency``, a key of
    *prem_freq_table.csv*; ``()``, none.

    The hook of :func:`prem_freq_mth`.  Empty in the core, which agrees no change of its
    own; a rule that changes the frequency from an event month on returns the pair from
    the columns of its event.
    """
    return ()


def prem_freq_mth(t):
    """The premium payment frequency in month t: ``prem_freq()`` changed by
    ``prem_freq_changes()``, ``event_value``; ``prem_freq()`` in every month where no change
    is agreed.  Raises ``ValueError`` for a frequency the table has no row for."""
    v = event_value(prem_freq(), prem_freq_changes(), t)             # noqa: F821
    if v not in data.prem_freq_table_dict()["instalments"]:          # noqa: F821
        raise ValueError("invalid prem_freq " + str(v))
    return v


def instalments_mth(t):
    """The number of premium instalments a year in month t, for ``prem_freq_mth(t)``;
    ``instalments()`` where no change of the frequency is agreed."""
    return int(data.prem_freq_table_dict()[                          # noqa: F821
        "instalments"][prem_freq_mth(t)])                            # noqa: F821


def prem_cycle_mth(t):
    """Months between premium instalments in month t, ``12 // instalments_mth(t)``;
    ``prem_cycle()`` where no change of the frequency is agreed."""
    return 12 // instalments_mth(t)                                  # noqa: F821


def prem_freq_load_mth(t):
    """phi in month t: the *Ratenzahlungszuschlag* of ``prem_freq_mth(t)``, from
    *prem_freq_table.csv*; ``prem_freq_load()`` where no change of the frequency is agreed.

    1.0 for a single premium, ``prem_form() == "single"``, as :func:`prem_freq_load`.  The
    cell of the month a premium of a year reads at the month the year's premium is struck
    in, so that an agreed change of the frequency brings its own loading; a product that
    overrides :func:`prem_freq_load` overrides this cell alike.
    """
    if prem_form() == "single":                                      # noqa: F821
        return 1.0
    return float(data.prem_freq_table_dict()[                        # noqa: F821
        "prem_freq_load"][prem_freq_mth(t)])                         # noqa: F821


def prem_form():
    """The premium form: ``regular`` (*laufender Beitrag*) or ``single`` (*Einmalbeitrag*).

    From the model point's ``prem_form`` column; raises ``ValueError`` for another value,
    also for ``combined``, which the schema of the model points accepts and no formula
    computes yet.  Every model point table carries the column; a product that writes
    regular premiums only carries ``regular`` on every point.  A ``single`` premium carries
    no *Ratenzahlungszuschlag* (``prem_freq_load``), and its model point's ``prem_freq`` is
    ``annual``, the one payment of its year.
    """
    v = model_point()["prem_form"]                                   # noqa: F821
    if v not in ("regular", "single"):
        raise ValueError("invalid prem_form")
    return v


def issue_age():
    """The age at issue of the selected model point, from its ``issue_age`` column."""
    return int(model_point()["issue_age"])                           # noqa: F821


def sex():
    """The sex of the insured life, ``M`` or ``F``, from the model point."""
    v = model_point()["sex"]                                         # noqa: F821
    if v not in ("M", "F"):
        raise ValueError("invalid sex")
    return v


def smoker_codes():
    """The model point's codes for a non-smoker and a smoker: ``N`` and ``R`` (*Raucher*)."""
    return ("N", "R")


def smoker():
    """The smoker status of the insured life, one of ``smoker_codes()``, from the model point.

    Raises ``ValueError`` for a code outside them.
    """
    v = model_point()["smoker"]                                      # noqa: F821
    if v not in smoker_codes():                                      # noqa: F821
        raise ValueError("invalid smoker")
    return v


def smoker_key():
    """The smoker status of the insured life as a key of a table access, as text.

    The model point's ``smoker``, any value of the list ``smoker`` of the schema, ``-``
    where the tariff does not ask, which :func:`smoker` refuses.  Read by
    :func:`table_access` only where a row of ``param_table_keys.csv`` names a smoker
    status.
    """
    return str(model_point()["smoker"])                              # noqa: F821


def smoker_changes():
    """The agreed changes of the smoker status of the insured life: pairs ``(m, status)``, the
    event month from which the status is ``status``; ``()``, none.

    The hook of :func:`smoker_mth`.  Empty in the core; a product with a column of the change
    returns its pair, a status the column leaves empty left out.
    """
    return ()


def smoker_mth(t):
    """The smoker status of the insured life in month t: :func:`smoker` changed by
    :func:`smoker_changes`, ``event_value``; :func:`smoker` in every month where no change is
    agreed.  A status outside :func:`smoker_codes` raises ``ValueError``.

    The cell a table of the month reads its key at, the keyed access of the role of the
    status (``table_access_of``); what the change does to the premium is a rule's.
    """
    v = event_value(smoker(), smoker_changes(), t)                   # noqa: F821
    if v not in smoker_codes():                                      # noqa: F821
        raise ValueError(f"invalid smoker status {v!r} from an agreed change")
    return v


def policy_term_m():
    """The policy term in months, from the model point's ``policy_term_m`` column."""
    return int(model_point()["policy_term_m"])                       # noqa: F821


def policy_term():
    """The policy term in whole years, ``policy_term_m() // 12``.

    The formulas count the term in years; the months of a term that is no whole number of
    years are dropped by the integer division.
    """
    return policy_term_m() // 12                                     # noqa: F821


def policy_term_m_changes():
    """The agreed changes of the policy term: pairs ``(m, months)``, the event month from
    which the policy term is ``months``, counted from issue as ``policy_term_m()``; ``()``,
    none.

    The hook of :func:`policy_term_m_mth`.  Empty in the core, which agrees no change of its
    own; a rule that extends or shortens the term from an event month on returns the pair
    from the columns of its event.
    """
    return ()


def policy_term_m_mth(t):
    """The policy term in months as it stands in month t: ``policy_term_m()`` changed by
    ``policy_term_m_changes()``, ``event_value``; ``policy_term_m()`` in every month where
    no change is agreed.  The frame, :func:`proj_len`, ends with ``policy_term_m()``."""
    return int(event_value(policy_term_m(), policy_term_m_changes(), t))   # noqa: F821


def prem_term_m():
    """The premium payment term in months, from the model point's ``prem_term_m`` column."""
    return int(model_point()["prem_term_m"])                         # noqa: F821


def prem_term():
    """The premium payment term in whole years, ``prem_term_m() // 12``.

    The formulas count the term in years; the months of a term that is no whole number of
    years are dropped by the integer division.  Checked in months against
    ``12 <= prem_term_m() <= policy_term_m()``, at least one whole year, which the formulas
    count, and no longer than the policy term, the months of a year begun included; raises
    ``ValueError`` outside it.
    """
    k = prem_term_m() // 12                                          # noqa: F821
    if prem_term_m() < 12 or prem_term_m() > policy_term_m():        # noqa: F821
        raise ValueError("prem_term outside 1 .. policy_term")
    return k


def pup_m():
    """The first paid-up policy month, counted from 1; 0 = never.

    From the model point's ``pup_m`` column: the first policy month in which the contract
    is *beitragsfrei* by an agreed *Beitragsfreistellung*.  Policy month ``m`` is month
    ``t = m - 1`` on the inception clock.  A product maps it to the convention its own
    formulas count in.
    """
    return int(model_point()["pup_m"])                               # noqa: F821


def prem_status():
    """The premium side of the contract's state at the valuation date, as text.

    From the model point's ``prem_status`` column, a value of the class's list
    ``prem_status`` (the product's ``schema_values.csv``): ``paying``, ``complete``,
    ``paid_up``, ``deferred``, ``paused``, ``arrears``, ``waiver``, in some classes
    ``dormant``.  The read cell of the column, which :func:`prem_status_mth` carries over
    the month grid: a rule asks for the state of a month there and in its questions, never
    ``model_point()["prem_status"]`` itself.
    """
    return str(model_point()["prem_status"])                         # noqa: F821


def claim_status():
    """The benefit side of the contract's state at the valuation date, its phase, as text.

    From the model point's ``claim_status`` column, a value of the class's list
    ``claim_status``: ``none`` before any benefit, a phase of the deferment (``call_phase``,
    ``extension_phase``, ``glide``), a benefit in payment (``annuity``, ``guarantee_runoff``,
    ``survivor_annuity``, ``payout_suspended``) or a claim (``claim``, ``di_claim``, a
    *Pflegegrad* …).  The read cell of the column, which :func:`claim_status_mth` carries
    over the month grid: a rule asks for the phase of a month there, never
    ``model_point()["claim_status"]`` itself.  A product that computes some of the states
    alone overrides it with a check against them.
    """
    return str(model_point()["claim_status"])                        # noqa: F821


def deferral_m_left():
    """The months a running premium deferral (*Stundung*) still runs at the valuation date.

    From the model point's ``deferral_m_left`` column; of meaning with
    ``prem_status() == "deferred"`` alone, where :func:`prem_status_mth` reads it.
    """
    return int(model_point()["deferral_m_left"])                     # noqa: F821


def pause_m_left():
    """The months a running premium pause (*Beitragspause*) still runs at the valuation date.

    From the model point's ``pause_m_left`` column; of meaning with
    ``prem_status() == "paused"`` alone, where :func:`prem_status_mth` reads it.
    """
    return int(model_point()["pause_m_left"])                        # noqa: F821


def pup_start_mth():
    """The completed policy months from which an agreed *Beitragsfreistellung* holds; -1, none.

    The hook of the way into the paid-up state, on the scale of :func:`duration_mth`: a
    contract ``paying`` at the valuation date is ``paid_up`` in month t where
    ``0 <= pup_start_mth() <= duration_mth(t)``, also in a month before the valuation date
    where the election was made before it.  -1, the neutral value: the core computes no
    election of its own.  A product that computes the agreed election of the model point,
    the column :func:`pup_m`, overrides the hook with the month its own formulas count it
    from, the policy month ``pup_m() - 1`` itself or the start of the policy or projection
    year it falls in.
    """
    return -1


def arrears_paid_up_m():
    """The months from the valuation date after which a contract in arrears turns ``paid_up``
    (*Verzug*, then *Kuendigung* by the insurer and *Beitragsfreistellung*, sections 166 and
    165 VVG); -1, never.

    The hook of the way out of the state ``arrears``, read by :func:`prem_status_mth` and
    :func:`prem_free_start_mth`: a contract ``arrears`` at the valuation date is ``arrears``
    in the months ``duration_m_init()`` up to ``duration_m_init() + arrears_paid_up_m() - 1``
    and ``paid_up`` from ``duration_m_init() + arrears_paid_up_m()`` on, where the hook is 0 or
    more.  -1, the neutral value: the state holds over the frame.  A product that takes the
    period from a parameter overrides the hook.
    """
    return -1


def reinstate_start_mth():
    """The completed policy months from which a premium-free contract pays premium again
    (*Wiederinkraftsetzung*); -1, never.

    The hook of the way back from ``paid_up`` or ``dormant``, read by :func:`prem_status_mth`
    alone, on the scale of :func:`duration_mth`.  -1, the neutral value: the state holds over
    the frame and no product changes.  A product that computes the agreed reinstatement,
    the column :func:`reinstate_m`, overrides the hook; it is not the read cell
    :func:`reinstate_m`, which no formula of the core reads.
    """
    return -1


def arrears_stock_init_pp():
    """The arrears per contract at the valuation date, the instalments due and not paid; 0.0,
    the neutral value.

    A hook: a product that carries the column ``arrears_pp_init`` overrides it with that
    value.  Read by :func:`arrears_setoff_pp` alone.
    """
    return 0.0


def arrears_due_inst_pp(t):
    """The instalment per contract that falls due in month t and is not paid in the state
    ``arrears``; 0.0, the neutral value.

    A hook: a product overrides it with the instalment its premium has in the month.  Read by
    :func:`arrears_setoff_pp` alone.
    """
    return 0.0


def arrears_setoff_pp():
    """The arrears per contract that are set off at the conversion into the paid-up contract:
    :func:`arrears_stock_init_pp`, and where :func:`prem_status` is ``arrears`` and
    :func:`arrears_paid_up_m` is above 0 the sum of :func:`arrears_due_inst_pp` over the months
    ``t_start()`` to ``t_start() + arrears_paid_up_m() - 1``, the instalments that fall due
    before the contract is paid-up.
    """
    total = arrears_stock_init_pp()                                  # noqa: F821
    months = arrears_paid_up_m()                                     # noqa: F821
    if prem_status() == "arrears" and months > 0:                    # noqa: F821
        total += sum(arrears_due_inst_pp(t)                          # noqa: F821
                     for t in range(t_start(), t_start() + months))  # noqa: F821
    return total


def prem_status_mth(t):
    """The premium side of the contract's state in month t, one of the values of
    :func:`prem_status`.

    The state of the valuation date carried over the month grid: ``deferred`` and
    ``paused`` run out after :func:`deferral_m_left` and :func:`pause_m_left` months, so
    from the completed policy months ``duration_m_init()`` plus those months on the state
    is ``paying``; ``paying`` turns ``paid_up`` from :func:`pup_start_mth` on, where that is
    0 or more; ``arrears`` turns ``paid_up`` from ``duration_m_init()`` plus
    :func:`arrears_paid_up_m` on, where that is 0 or more, and holds over the frame where it
    is -1; every other state, ``complete``, ``paid_up``, ``waiver`` and ``dormant``, holds
    over the frame.  Before the valuation month, where the completed
    policy months are below ``duration_m_init()``, the contract is as concluded, ``paying``,
    and only the agreed election of :func:`pup_start_mth` turns it ``paid_up`` there: a
    formula that looks back to issue, a tariff struck at conclusion, sees the premiums it
    was struck on.  The end of the premium term is no state: it is :func:`in_prem_term`,
    and when an instalment falls due is the product's.  On the neutral values, ``paying``
    and no election, the state is ``paying`` in every month.  The way back: a ``paid_up`` or
    ``dormant`` contract is ``paying`` again from :func:`reinstate_start_mth` on, where that is
    0 or more, after :func:`prem_free_start_mth`, not before ``duration_m_init()``; on the
    core's -1 the state is as above.
    """
    s = prem_status()                                                # noqa: F821
    m = duration_mth(t)                                              # noqa: F821
    if m < duration_m_init():                                        # noqa: F821
        s = "paying"
    elif s == "deferred":
        if m >= duration_m_init() + deferral_m_left():               # noqa: F821
            s = "paying"
    elif s == "paused":
        if m >= duration_m_init() + pause_m_left():                  # noqa: F821
            s = "paying"
    elif s == "arrears":
        k = arrears_paid_up_m()                                      # noqa: F821
        if k >= 0 and m >= duration_m_init() + k:                    # noqa: F821
            s = "paid_up"
    if s == "paying":
        start = pup_start_mth()                                     # noqa: F821
        if start >= 0 and m >= start:
            s = "paid_up"
    if s in ("paid_up", "dormant"):
        back = reinstate_start_mth()                                 # noqa: F821
        if (back >= 0 and back > prem_free_start_mth()               # noqa: F821
                and back >= duration_m_init() and m >= back):        # noqa: F821
            return "paying"
    return s


def is_prem_paying(t):
    """Whether the contract is *beitragspflichtig* in month t, its state ``paying``."""
    return prem_status_mth(t) == "paying"                            # noqa: F821


def is_prem_paid_up(t):
    """Whether the contract is *beitragsfrei* in month t, its state ``paid_up``.

    Paid-up at the valuation date or by the agreed *Beitragsfreistellung* of
    :func:`pup_start_mth`.  Whether the election holds or fails a minimum benefit, and what
    the paid-up contract insures, is the product's.
    """
    return prem_status_mth(t) == "paid_up"                           # noqa: F821


def is_prem_deferred(t):
    """Whether the premium is deferred (*gestundet*) in month t, the state ``deferred``."""
    return prem_status_mth(t) == "deferred"                          # noqa: F821


def is_prem_paused(t):
    """Whether the premium is paused (*Beitragspause*) in month t, the state ``paused``."""
    return prem_status_mth(t) == "paused"                            # noqa: F821


def is_prem_arrears(t):
    """Whether the premium is in arrears (*Verzug*) in month t, the state ``arrears``."""
    return prem_status_mth(t) == "arrears"                           # noqa: F821


def is_prem_waived(t):
    """Whether the premium is waived (*Beitragsbefreiung*) in month t, the state ``waiver``."""
    return prem_status_mth(t) == "waiver"                            # noqa: F821


def is_prem_dormant(t):
    """Whether the contract rests (*ruhend*) in month t, the state ``dormant``.

    A contract that rests pays no premium, as every state but ``paying`` does
    (:func:`prem_flows`); what it insures meanwhile and how it returns to the premium is the
    product's.
    """
    return prem_status_mth(t) == "dormant"                           # noqa: F821


def is_prem_free(t):
    """Whether the contract is free of premium by its state in month t: ``paid_up`` or
    ``dormant`` (:func:`is_prem_paid_up`, :func:`is_prem_dormant`).

    The question a product asks where a contract that rests is computed as a paid-up one:
    the premium stops and the benefit is the one the reserve of the month the contract became
    free buys (:func:`prem_free_start_mth`).  The way back from ``dormant`` to the premium is a
    rule of :func:`prem_status_mth`.
    """
    return is_prem_paid_up(t) or is_prem_dormant(t)                  # noqa: F821


def prem_free_start_mth():
    """The completed policy months from which the contract is free of premium
    (:func:`is_prem_free`), the month of its *Beitragsfreistellung*; -1, never.

    On the scale of :func:`duration_mth`: for a contract ``paid_up`` or ``dormant`` at the
    valuation date the valuation month ``duration_m_init()``, or the month of the agreed
    election :func:`pup_start_mth` where that lies before it; for a contract ``paying`` at the
    valuation date the agreed election :func:`pup_start_mth`, -1 where none is agreed; for a
    contract ``deferred`` or ``paused`` the agreed election, but not before the deferral or
    the pause has run out; for a contract in ``arrears`` the valuation month plus
    :func:`arrears_paid_up_m`, where that is 0 or more; -1 in every other state.  The month a product values the paid-up
    benefit at: the reserve of the paying contract at its start, before its payments, buys
    the benefit of the paid-up one.
    """
    start = pup_start_mth()                                          # noqa: F821
    s = prem_status()                                                # noqa: F821
    if s in ("paid_up", "dormant"):
        if 0 <= start < duration_m_init():                           # noqa: F821
            return start
        return duration_m_init()                                     # noqa: F821
    if s == "arrears":
        k = arrears_paid_up_m()                                      # noqa: F821
        if k >= 0:
            return duration_m_init() + k                             # noqa: F821
    if start < 0:
        return -1
    if s == "paying":
        return start
    if s == "deferred":
        return max(start, duration_m_init() + deferral_m_left())     # noqa: F821
    if s == "paused":
        return max(start, duration_m_init() + pause_m_left())        # noqa: F821
    return -1


def prem_flows(t):
    """Whether the premium that falls due in month t flows: the state lets the policyholder pay.

    ``True`` where the contract is ``paying`` in month t (:func:`is_prem_paying`), ``False``
    in every other state; a single premium, ``prem_form() == "single"``, is no question of
    the state and flows where it falls due, also where the state after it is ``complete``.
    Whether and how much falls due in month t (the frequency, the premium term, the single
    premium at conclusion) is the product's ``prem_due`` and amount; the premium a product
    collects in month t is due and flows.
    """
    return prem_form() == "single" or is_prem_paying(t)              # noqa: F821


def prem_flow_share_y(k):
    """The share of the year's premium of year k that flows, for a product that charges the
    premium of a year at the start of it (the year grid): 0.0 to 1.0.

    Year k is the months ``12 k`` to ``12 k + 11`` of the frame, ``duration_y(k)`` its policy
    year.  For a year that starts at or after the valuation month :func:`t_start`, the share
    is the number of the year's instalments that fall due in a month in which the premium
    flows, :func:`is_instalment_due` and :func:`prem_flows` of the month, over the number of
    the year's instalments, the months of the year in which an instalment of the frequency in
    force falls due (:func:`prem_cycle_mth`).  So a deferral (``deferred``,
    :func:`deferral_m_left`) or a pause (``paused``, :func:`pause_m_left`) takes the
    instalments of its months out of the year's premium: three months of a monthly payer
    leave nine twelfths, an annual payer loses the year where the state holds in its due
    month and nothing where it does not.  A state that holds over the whole year
    (``paid_up``, ``arrears``, ``dormant``, ``waiver``, the agreed *Beitragsfreistellung* from
    the start of the year) gives 0.0, ``paying`` all year 1.0, a single premium 1.0.

    A year that starts before the valuation month, the year begun at the valuation date, is
    as it was: 1.0 where the premium flows in its first month, ``prem_flows(12 k)``, else 0.0;
    its premium stands in the opening state of the contract, which holds what was paid.

    The share reads the state, the due dates and the frequency of the month alone, no
    parameter; whether and how much a premium of the year falls due (the premium term, the
    *Rentenbeginn*, the amount) is the product's, which multiplies its premium of the year by
    the share.  On the neutral values, ``paying`` and no election, it is 1.0 in every year.
    """
    first = 12 * k
    if first < t_start():                                            # noqa: F821
        return 1.0 if prem_flows(first) else 0.0
    due = [t for t in range(first, first + 12) if is_instalment_due(t)]   # noqa: F821
    if not due:
        return 1.0 if prem_flows(first) else 0.0
    return sum(1 for t in due if prem_flows(t)) / len(due)


def payout_start_mth():
    """The completed policy months at *Rentenbeginn*, where the payout phase starts; -1, none.

    ``12 x (ret_age() - issue_age())``, the months from issue to the attained age the model
    point states as *Rentenbeginn*, on the scale of :func:`duration_mth`; -1 where
    ``ret_age()`` is 0, the value of a class without one.  The hook of the way into
    the payout phase that :func:`claim_status_mth` reads.  A product whose *Rentenbeginn*
    stands elsewhere overrides it.
    """
    if ret_age() <= 0:                                               # noqa: F821
        return -1
    return 12 * (ret_age() - issue_age())                            # noqa: F821


def claim_status_mth(t):
    """The benefit side of the contract's state in month t, its phase, one of the values of
    :func:`claim_status`.

    The state of the valuation date carried over the month grid: ``none`` turns
    ``call_phase`` where the agreed call phase of :func:`call_from_m` is in effect
    (:func:`event_in_effect`), and ``none`` and ``call_phase`` turn ``annuity`` from
    *Rentenbeginn* on, :func:`ret_start_mth`, the hook :func:`payout_start_mth` moved by
    :func:`ret_shift_m`, where the point has one (:func:`has_ret_start`): a call phase, stated
    at the valuation date or agreed, runs up to *Rentenbeginn*.  Every other state holds over
    the frame, a benefit in payment and a claim alike.  On the neutral values, ``none``,
    ``call_from_m`` 0 and ``ret_shift_m`` 0, the phase is ``none`` before *Rentenbeginn* and
    ``annuity`` from it, as the formulas of the deferred annuities count it.

    The *Ablaufmanagement* is a phase too: ``none`` and ``call_phase`` turn ``glide`` from
    the hook :func:`glide_start_mth` on, -1 in the core, and ``glide``, stated or reached,
    turns ``annuity`` at *Rentenbeginn*.
    """
    s = claim_status()                                               # noqa: F821
    if s == "none" and event_in_effect(call_from_m(), t):            # noqa: F821
        s = "call_phase"
    if s == "none" or s == "call_phase":
        glide = glide_start_mth()                                    # noqa: F821
        if glide >= 0 and duration_mth(t) >= glide:                  # noqa: F821
            s = "glide"
    if s == "none" or s == "call_phase" or s == "glide":
        if has_ret_start() and duration_mth(t) >= ret_start_mth():   # noqa: F821
            return "annuity"
    return s


def glide_start_mth():
    """The completed policy months from which the *Ablaufmanagement* runs, the phase
    ``glide``; -1, none.

    The hook of the way into the phase that :func:`claim_status_mth` reads: from this month
    on, on the scale of :func:`duration_mth`, the phases ``none`` and ``call_phase`` turn
    ``glide``, up to *Rentenbeginn*, where ``glide`` turns ``annuity``.  A point that states
    ``glide`` at the valuation date is in the phase from it on.  The core computes no rule of
    its own; a product with an *Ablaufmanagement* overrides the hook with the month its rule
    starts in.
    """
    return -1


def is_glide_mth(t):
    """Whether month t lies in the phase ``glide``, the *Ablaufmanagement* before
    *Rentenbeginn*: :func:`claim_status_mth` is ``glide``.

    The question a product's glide of the return and the movements of
    :func:`glide_shift_columns` ask, in place of an arithmetic of their own on the months
    before *Rentenbeginn*.
    """
    return claim_status_mth(t) == "glide"                            # noqa: F821


def call_from_m():
    """The policy month from which the *Abrufphase* runs, counted from 1; 0 = never.

    From the model point's ``call_from_m`` column, an agreed event (:func:`event_in_effect`):
    :func:`claim_status_mth` is ``call_phase`` from :func:`event_t` of it on, up to
    *Rentenbeginn*, on a point whose state is ``none``.  A past month is without effect, the
    point stating the phase it agreed.
    """
    return int(model_point()["call_from_m"])                         # noqa: F821


def ret_month():
    """The calendar month in which the annuity starts, 1 to 12, from the ``ret_month`` column.

    The read cell of the column, which no formula reads: *Rentenbeginn* on the month grid is
    :func:`ret_start_mth`, the policy months of the hook :func:`payout_start_mth`.  A rule
    that places the start in a calendar month reads this cell in the product's override of
    the hook.
    """
    return int(model_point()["ret_month"])                           # noqa: F821


def ret_shift_m():
    """The whole months by which *Rentenbeginn* is moved; negative for earlier, 0 = none.

    From the model point's ``ret_shift_m`` column, a number of months, not an event month:
    :func:`ret_start_mth` adds it to the hook :func:`payout_start_mth`.
    """
    return int(model_point()["ret_shift_m"])                         # noqa: F821


def ret_age_earliest():
    """The earliest age at which the annuity may start, in years; 0 = the agreed age.

    From the model point's ``ret_age_earliest`` column; :func:`ret_start_mth` refuses a start
    before it.
    """
    return int(model_point()["ret_age_earliest"])                    # noqa: F821


def ret_age_latest():
    """The latest age at which the annuity may start, in years; 0 = the agreed age.

    From the model point's ``ret_age_latest`` column; :func:`ret_start_mth` refuses a start
    after it.
    """
    return int(model_point()["ret_age_latest"])                      # noqa: F821


def extend_m():
    """The policy month from which an agreed extension holds, counted from 1; 0 = never.

    From the model point's ``extend_m`` column, an agreed event: :func:`deferment_extension_m`
    reads it where :func:`extend_term_m` is above 0.
    """
    return int(model_point()["extend_m"])                            # noqa: F821


def extend_term_m():
    """The months of an agreed extension of the term or the deferment; 0 = none.

    From the model point's ``extend_term_m`` column, a number of months, not an event month.
    """
    return int(model_point()["extend_term_m"])                       # noqa: F821


def deferment_extension_m(start_m):
    """The months by which an agreed extension lengthens a deferment that ends after
    ``start_m`` completed policy months: :func:`extend_term_m`, 0 = none.

    The extension of :func:`extend_m` acts (:func:`event_acts`, set and not past: a past
    extension is in the deferment the point states) and holds from a month before the end of
    the deferment, ``extend_m() - 1 < start_m``; 0 where :func:`extend_term_m` is 0, without
    reading the event.  A product whose *Rentenbeginn* is the end of a deferment period adds
    it in its :func:`payout_start_mth`.
    """
    months = extend_term_m()                                         # noqa: F821
    if months <= 0:
        return 0
    m = extend_m()                                                   # noqa: F821
    if not event_acts(m) or m - 1 >= start_m:                        # noqa: F821
        return 0
    return months


def payout_call_mth():
    """The completed policy months at which the annuity is called in the call phase; -1 = none.

    The hook of a call (*Abruf*) in the *Abrufphase*: the form assumes none, the annuity
    starting at the agreed *Rentenbeginn*.  Where a product or a rule gives a month of the
    call phase (``claim_status`` ``call_phase`` from the valuation date on, or the phase
    agreed from :func:`call_from_m`) before the agreed start, :func:`ret_start_mth` takes it.
    """
    return -1


def has_ret_start():
    """Whether the point has a *Rentenbeginn* on the month grid: ``payout_start_mth() >= 0``."""
    return payout_start_mth() >= 0                                   # noqa: F821


def ret_start_mth():
    """The completed policy months at *Rentenbeginn* as agreed and moved; -1, none.

    ``payout_start_mth() + ret_shift_m()``, on the scale of :func:`duration_mth`, where the
    point has a *Rentenbeginn* (:func:`has_ret_start`), -1 where it has none.  The start lies
    at the attained age of ``12 x issue_age()`` plus these months; where
    :func:`ret_age_earliest` is above 0 it may not lie before ``12 x`` that age, where
    :func:`ret_age_latest` is above 0 not after it: each raises ``ValueError`` with the name
    of the column.  A shift to before issue gives a start below 0, the annuity in payment
    from the first month; a formula asks :func:`has_ret_start`, not the sign.  A call in the
    call phase, the hook :func:`payout_call_mth` 0 or more, takes the place of the agreed
    and moved start where it lies in the phase (``claim_status`` ``call_phase`` and not
    before the valuation date, or from the month of :func:`call_from_m` on) and before that
    start.  On the neutral values, no shift, no bounds and no call, it is the hook.
    """
    if not has_ret_start():                                          # noqa: F821
        return -1
    start = payout_start_mth() + ret_shift_m()                       # noqa: F821
    call = payout_call_mth()                                         # noqa: F821
    if 0 <= call < start:
        if claim_status() == "call_phase":                           # noqa: F821
            in_phase = call >= duration_m_init()                     # noqa: F821
        else:
            m = call_from_m()                                        # noqa: F821
            in_phase = event_acts(m) and call >= m - 1               # noqa: F821
        if in_phase:
            start = call
    age_m = 12 * issue_age() + start                                 # noqa: F821
    earliest = ret_age_earliest()                                    # noqa: F821
    latest = ret_age_latest()                                        # noqa: F821
    if earliest > 0 and age_m < 12 * earliest:
        raise ValueError(f"Rentenbeginn at {age_m} months of age lies before "
                         f"ret_age_earliest {earliest}")
    if latest > 0 and age_m > 12 * latest:
        raise ValueError(f"Rentenbeginn at {age_m} months of age lies after "
                         f"ret_age_latest {latest}")
    return start


def guarantee_period_m():
    """The *Rentengarantiezeit* in months; 0 = none.

    From the model point's ``guarantee_period_m`` column: the agreed period from
    *Rentenbeginn* over which the annuity is paid whether or not the annuitant lives.  A
    product maps it to the unit its own formulas count in.
    """
    return int(model_point()["guarantee_period_m"])                  # noqa: F821


def av_pp_init():
    """The account value per policy at the valuation date, in euros; 0 for new business.

    From the model point's ``av_pp_init`` column: the *Deckungskapital* a point in force
    opens with.
    """
    return float(model_point()["av_pp_init"])                        # noqa: F821


def paid_up_annuity_pp_init():
    """The paid-up annual annuity per policy at the valuation date, in euros; 0 for none.

    From the model point's ``paid_up_annuity_pp_init`` column: the reduced annuity of a
    contract that is *beitragsfrei* at the valuation date, of meaning only there
    (``is_prem_paid_up(t_start())``); 0 where the point states none, and the product
    determines it from the account of the valuation date.
    """
    return float(model_point()["paid_up_annuity_pp_init"])           # noqa: F821


def av_sur_pp_init():
    """The *Überschussguthaben* per policy at the valuation date, in euros; 0 for new business.

    From the model point's ``av_sur_pp_init`` column: the surplus accumulated at interest
    beside the *Deckungskapital*, which a point in force opens with.
    """
    return float(model_point()["av_sur_pp_init"])                    # noqa: F821


def surplus_use():
    """The *Überschussverwendung* of the premium-paying phase, the ``surplus_use`` column,
    as text: a value of the class's list ``surplus_use``.

    The use receives the surplus of a year, :func:`surplus_total_pp`; how it applies it (an
    account at interest, a bonus sum, a premium offset, none) is the product's.  The read
    cell of the column: a rule reads the use here, never ``model_point()["surplus_use"]``.
    """
    return str(model_point()["surplus_use"])                         # noqa: F821


def surplus_use_payout():
    """The *Überschussverwendung* while a benefit is paid, the ``surplus_use_payout`` column,
    as text: a value of the class's list ``surplus_use_payout`` (``teildynamisch``,
    ``volldynamisch``, ``konstant``, ``fallend``).

    How the annuity from surplus follows from it is the product's, through the hooks of the
    payout, :func:`payout_sur_pp` and :func:`payout_sur_pp_mth`.  The read cell of the
    column: a rule reads the use here, never ``model_point()["surplus_use_payout"]``.
    """
    return str(model_point()["surplus_use_payout"])                  # noqa: F821


def surplus_group():
    """The surplus group (*Gewinnverband*) of the contract, the ``surplus_group`` column, as
    text: a value of the shared list ``surplus_group``.

    The key under which a declaration gives the rates of the surplus streams; no rate of
    the core reads it.
    """
    return str(model_point()["surplus_group"])                       # noqa: F821


def surplus_int_base_pp(k):
    """The base of the interest surplus (*Zinsüberschuss*) of period k, per policy; 0.

    Period k of the product's allocation grid: the period its own surplus cells count in
    (a policy year, a projection year).  The product that allocates an interest surplus
    overrides the base with the capital its rate applies to.
    """
    return 0.0


def surplus_int_rate(k):
    """The rate of the interest surplus of period k; 0.

    The product that allocates an interest surplus overrides the rate, the declared
    interest less the guarantee it applies to.
    """
    return 0.0


def surplus_int_pp(k):
    """The interest surplus of period k per policy: ``surplus_int_rate(k)`` times
    ``surplus_int_base_pp(k)``."""
    return surplus_int_rate(k) * surplus_int_base_pp(k)              # noqa: F821


def surplus_risk_base_pp(k):
    """The base of the risk surplus (*Risikoüberschuss*) of period k, per policy; 0.

    Neutral: no product allocates a risk surplus.  A rule overrides the base with the
    quantity its rate applies to, the risk premium of the period, say.
    """
    return 0.0


def surplus_risk_rate(k):
    """The rate of the risk surplus of period k; 0, the neutral rate."""
    return 0.0


def surplus_risk_pp(k):
    """The risk surplus of period k per policy: ``surplus_risk_rate(k)`` times
    ``surplus_risk_base_pp(k)``; 0 on the neutral rate and base."""
    return surplus_risk_rate(k) * surplus_risk_base_pp(k)            # noqa: F821


def surplus_cost_base_pp(k):
    """The base of the cost surplus (*Kostenüberschuss*) of period k, per policy; 0.

    Neutral: no product allocates a cost surplus.  A rule overrides the base with the
    quantity its rate applies to, the premium or the reserve of the period, say.
    """
    return 0.0


def surplus_cost_rate(k):
    """The rate of the cost surplus of period k; 0, the neutral rate."""
    return 0.0


def surplus_cost_pp(k):
    """The cost surplus of period k per policy: ``surplus_cost_rate(k)`` times
    ``surplus_cost_base_pp(k)``; 0 on the neutral rate and base."""
    return surplus_cost_rate(k) * surplus_cost_base_pp(k)            # noqa: F821


def surplus_total_pp(k):
    """The surplus of period k per policy, the three streams together: the interest, the
    risk and the cost surplus, in that order.

    The amount the use of :func:`surplus_use` receives; a product's use reads it, never a
    stream.  On the neutral risk and cost streams it is the interest surplus.
    """
    return surplus_int_pp(k) + surplus_risk_pp(k) + surplus_cost_pp(k)  # noqa: F821


def rf_guar_pp():
    """The guaranteed *Rentenfaktor*, euros of monthly annuity per 10 000 € of capital.

    From the model point's ``rf_guar_pp`` column: struck at inception and contractual
    thereafter, an independent contract term and no function of the model's annuity basis.
    """
    return float(model_point()["rf_guar_pp"])                        # noqa: F821


def dyn_rate():
    """The *Dynamik*: the contractual annual escalation of the premium; 0 = off.

    From the model point's ``dyn_rate`` column, a rate per year.  How the premium steps
    with it stays the product's.
    """
    return float(model_point()["dyn_rate"])                          # noqa: F821


def fund_units_init():
    """The fund units held per policy at the valuation date; 0 for new business.

    From the model point's ``fund_units_init`` column: the *Anteileinheiten* a point in
    force opens with.
    """
    return float(model_point()["fund_units_init"])                   # noqa: F821


def topup_m():
    """The policy month of a *Zuzahlung*, counted from 1; 0 = none.

    From the model point's ``topup_m`` column: the policy month in which the agreed
    additional payment falls.  Policy month ``m`` is month ``t = m - 1`` on the inception
    clock.  A product maps it to the convention its own formulas count in.
    """
    return int(model_point()["topup_m"])                             # noqa: F821


def wd_m():
    """The policy month of a partial withdrawal, counted from 1; 0 = none.

    From the model point's ``wd_m`` column: the policy month in which the agreed
    *Teilentnahme* falls.  Policy month ``m`` is month ``t = m - 1`` on the inception
    clock.  A product maps it to the convention its own formulas count in.
    """
    return int(model_point()["wd_m"])                                # noqa: F821


def topup_amount():
    """The amount of the agreed *Zuzahlung* per policy, in euros; 0.0 = none.

    From the model point's ``topup_amount`` column, the payment of the event
    :func:`topup_m`: a rule reads it only where :func:`event_acts` of :func:`topup_m` is
    true and books it in the month :func:`event_falls` names.  Neutral value 0.0.
    """
    return float(model_point()["topup_amount"])                      # noqa: F821


def wd_amount():
    """The amount of the agreed partial withdrawal per policy, in euros; 0.0 = none.

    From the model point's ``wd_amount`` column, the payment of the event :func:`wd_m`: a
    rule reads it only where :func:`event_acts` of :func:`wd_m` is true and books it in the
    month :func:`event_falls` names.  Neutral value 0.0.
    """
    return float(model_point()["wd_amount"])                         # noqa: F821


def change_m():
    """The policy month of an agreed change of the contract, counted from 1; 0 = never.

    From the model point's ``change_m`` column, an agreed event: the first policy month in
    which the payment frequency :func:`prem_freq_next` holds.  Neutral value 0.
    """
    return int(model_point()["change_m"])                            # noqa: F821


def prem_freq_next():
    """The premium payment frequency from the month of :func:`change_m` on, as text;
    ``-`` = no change.

    From the model point's ``prem_freq_next`` column, a value of the list ``frequency`` or
    ``-``.  Neutral value ``-``.
    """
    return str(model_point()["prem_freq_next"])                      # noqa: F821


def prem_adj_m():
    """The policy month of an agreed premium adjustment, counted from 1; 0 = never.

    From the model point's ``prem_adj_m`` column, an agreed event: the first policy month in
    which the premium is the one adjusted by :func:`prem_adj_factor_agreed`.  Neutral
    value 0.
    """
    return int(model_point()["prem_adj_m"])                          # noqa: F821


def prem_adj_factor_agreed():
    """The agreed factor of the premium adjustment of :func:`prem_adj_m`; 1.0 = none.

    From the model point's ``prem_adj_factor`` column, always its value.  The cell does not
    carry the column's name, because a product may define a cell ``prem_adj_factor`` that
    gives another factor in some state (after an exit from the collective, say); this cell
    gives the agreed factor of the column in every state.  Neutral value 1.0.
    """
    return float(model_point()["prem_adj_factor"])                   # noqa: F821


def nv_m():
    """The policy month of the guaranteed insurability increase (*Nachversicherung*),
    counted from 1; 0 = never.

    From the model point's ``nv_m`` column, an agreed event: the first policy month in which
    the increase by :func:`nv_sum` holds.  Neutral value 0.
    """
    return int(model_point()["nv_m"])                                # noqa: F821


def nv_sum():
    """The sum or annual annuity of the *Nachversicherung* of :func:`nv_m`; 0.0 = none.

    From the model point's ``nv_sum`` column, the value of the event :func:`nv_m`: a rule
    reads it only where :func:`event_acts` of :func:`nv_m` is true.  Neutral value 0.0.
    """
    return float(model_point()["nv_sum"])                            # noqa: F821


def reinstate_m():
    """The policy month of the reinstatement, counted from 1; 0 = never.

    From the model point's ``reinstate_m`` column, an agreed event: the first policy month
    in which the premium is paid again after a *Beitragsfreistellung*.  Neutral value 0.
    """
    return int(model_point()["reinstate_m"])                         # noqa: F821


def transfer_in_m():
    """The policy month of a transfer in from another provider, counted from 1; 0 = never.

    From the model point's ``transfer_in_m`` column, an agreed event: the policy month in
    which the amount :func:`transfer_in_amount` comes in.  Neutral value 0.
    """
    return int(model_point()["transfer_in_m"])                       # noqa: F821


def transfer_in_amount():
    """The amount transferred in per policy, in euros; 0.0 = none.

    From the model point's ``transfer_in_amount`` column, the payment of the event
    :func:`transfer_in_m`: a rule reads it only where :func:`event_acts` of
    :func:`transfer_in_m` is true and books it in the month :func:`event_falls` names.
    Neutral value 0.0.
    """
    return float(model_point()["transfer_in_amount"])                # noqa: F821


def transfer_out_m():
    """The policy month of a transfer out to another provider, counted from 1; 0 = never.

    From the model point's ``transfer_out_m`` column, an agreed event: the policy month in
    which the contract is transferred out, where :func:`transfer_allowed` allows it.
    Neutral value 0.
    """
    return int(model_point()["transfer_out_m"])                      # noqa: F821


def transfer_allowed():
    """1 where a transfer to another provider is allowed, 0 otherwise.

    From the model point's ``transfer_allowed`` column, a feature of the contract, not an
    event: a rule of a transfer out asks it before the event :func:`transfer_out_m`.
    Neutral value 1, allowed.
    """
    return int(model_point()["transfer_allowed"])                    # noqa: F821


def dyn_end_m():
    """The last policy month with the indexation (*Dynamik*), counted from 1; 0 = never
    ending.

    From the model point's ``dyn_end_m`` column, an end, not an event month: the last month
    in which the *Dynamik* holds, its 0 never ending.  Neutral value 0.
    """
    return int(model_point()["dyn_end_m"])                           # noqa: F821


def increment_basis():
    """The basis an increase of the contract is priced on, as text: ``inception``, the basis
    at inception, or ``current``, the basis of today.

    From the model point's ``increment_basis`` column, a value of the list
    ``increment_basis``.  Neutral value ``inception``.
    """
    return str(model_point()["increment_basis"])                     # noqa: F821


def lockin_pp_init():
    """The locked-in guarantee ledger per policy at the valuation date, in euros.

    From the model point's ``lockin_pp_init`` column: the credits already made and
    guaranteed for good before the valuation date; 0 for new business.
    """
    return float(model_point()["lockin_pp_init"])                    # noqa: F821


def guar_capital_pp():
    """The guaranteed capital per policy the contract states as an amount, in euros; 0.0 for
    the capital that follows from the guarantee level.

    From the model point's ``guar_capital_pp`` column.  A product whose guaranteed capital
    is a ledger reads it as the amount at the valuation date where it is above 0 and
    derives the opening of its ledger from the guarantee level and the credits locked in
    where it is 0, the neutral value; what the amount is owed at, and of what, are the read
    cells :func:`guarantee_scope` and :func:`guarantee_base`.
    """
    return float(model_point()["guar_capital_pp"])                   # noqa: F821


def guarantee_base():
    """What the guarantee refers to, from the model point's ``guarantee_base`` column:
    ``"gross"``, the gross premiums, the neutral value, or ``"savings"``, their savings
    parts.

    Read by no formula yet: a rule of a guarantee on the savings parts reads it where it
    strikes the guarantee on the premiums.
    """
    return str(model_point()["guarantee_base"])                      # noqa: F821


def guarantee_scope():
    """When the guarantee holds, from the model point's ``guarantee_scope`` column:
    ``"maturity"``, at maturity, the neutral value, ``"surrender"``, on surrender as well, or
    ``"call_phase"``, in the call phase as well.

    Read by no formula yet: a rule of a guarantee owed before maturity reads it where it
    floors a surrender value or a capital of the call phase at the guaranteed capital.
    """
    return str(model_point()["guarantee_scope"])                     # noqa: F821


def lockin_rule():
    """The rule by which gains are locked in, from the model point's ``lockin_rule``
    column: ``"none"``, the neutral value, ``"annual"``, ``"monthly"`` or ``"plan"``.

    Read by no formula yet: ``"none"`` adds no lock-in to the guarantee of the tariff, and a
    tariff whose credits are locked in by its own terms locks them in on ``"none"`` as well;
    a rule of a lock-in of the account's gains reads it where it books the gains into the
    guarantee.
    """
    return str(model_point()["lockin_rule"])                         # noqa: F821


def prem_cum_pp_init():
    """The premiums paid per policy before the valuation date, in euros; 0 for new business.

    From the model point's ``prem_cum_pp_init`` column.  Whether the amount stands before
    or after the *Ratenzahlungszuschlag*, and what it is the base of, is the product's.
    """
    return float(model_point()["prem_cum_pp_init"])                  # noqa: F821


def survivor_share():
    """The survivor's annuity as a share of the annuitant's, 0 to 1; 0 = no survivor's annuity.

    From the model point's ``survivor_share`` column.
    """
    return float(model_point()["survivor_share"])                    # noqa: F821


def annuity_pp_init():
    """The guaranteed annuity per policy at the valuation date, in euros a year; 0 = none.

    From the model point's ``annuity_pp_init`` column: the annual amount of an annuity in
    payment or already struck.  A product maps it to the instalment its formulas count in.
    """
    return float(model_point()["annuity_pp_init"])                   # noqa: F821


def annuity_esc_rate():
    """The contractual annual escalation of an annuity in payment; 0 = none.

    From the model point's ``annuity_esc_rate`` column, a rate per year.  When the annuity
    steps with it, and on which clock, stays the product's.
    """
    return float(model_point()["annuity_esc_rate"])                  # noqa: F821


# --- the payout phase: the annuity in payment -------------------------------------------

def annuity_sur_pp_init():
    """The annuity from surplus per policy in payment at the valuation date, in euros a year.

    From the model point's ``annuity_sur_pp_init`` column, beside the guaranteed
    :func:`annuity_pp_init`; of meaning on a point in payment (:func:`is_payout_init`).
    """
    return float(model_point()["annuity_sur_pp_init"])               # noqa: F821


def annuity_duration_m_init():
    """The completed months since *Rentenbeginn* at the valuation date; 0 = none.

    From the model point's ``annuity_duration_m_init`` column; on a point in payment
    (:func:`is_payout_init`) it places *Rentenbeginn*, :func:`annuity_start_mth_init`.
    """
    return int(model_point()["annuity_duration_m_init"])             # noqa: F821


def guarantee_m_left_init():
    """The months of the *Rentengarantiezeit* left at the valuation date; -1 = derived.

    From the model point's ``guarantee_m_left_init`` column: -1, the neutral value, for the
    months :func:`guarantee_m_left` derives from the period and the months in payment.
    """
    return int(model_point()["guarantee_m_left_init"])               # noqa: F821


def annuity_paid_cum_pp_init():
    """The annuities paid per policy up to the valuation date, in euros; 0 = none.

    From the model point's ``annuity_paid_cum_pp_init`` column.  What it is the base of (a
    refund on death, a guarantee of the capital) stays the product's.
    """
    return float(model_point()["annuity_paid_cum_pp_init"])          # noqa: F821


def capital_conv_pp_init():
    """The capital per policy converted at *Rentenbeginn*, in euros; 0 = none.

    From the model point's ``capital_conv_pp_init`` column, of a point in payment.  What it
    is the base of stays the product's.
    """
    return float(model_point()["capital_conv_pp_init"])              # noqa: F821


def annuity_term_m():
    """The term of a temporary annuity (*Zeitrente*) in months; 0 = lifelong.

    From the model point's ``annuity_term_m`` column: the payment ends after these months
    from *Rentenbeginn*, :func:`annuity_end_mth`.
    """
    return int(model_point()["annuity_term_m"])                      # noqa: F821


def annuity_freq():
    """The payment frequency of the annuity: ``annual``, ``half_yearly``, ``quarterly`` or
    ``monthly``, from the model point's ``annuity_freq`` column.

    :func:`annuity_cycle` gives its months; it raises ``ValueError`` for another value.
    """
    return str(model_point()["annuity_freq"])                        # noqa: F821


def annuity_timing():
    """``advance`` (*vorschüssig*) or ``arrears`` (*nachschüssig*), from the model point's
    ``annuity_timing`` column; raises ``ValueError`` for another value."""
    v = str(model_point()["annuity_timing"])                         # noqa: F821
    if v != "advance" and v != "arrears":
        raise ValueError("invalid annuity_timing " + v)
    return v


def annuity_cycle():
    """The months between the instalments of the annuity: 12, 6, 3 or 1.

    ``12 // n``, n the instalments a year of :func:`annuity_freq`, 1, 2, 4 or 12: arithmetic
    of the frequency, as :func:`prem_cycle`, read off no table, since the frequencies of an
    annuity are the four of the schema in every class.  Raises ``ValueError`` for another
    frequency.
    """
    n = {"annual": 1, "half_yearly": 2, "quarterly": 4, "monthly": 12}.get(
        annuity_freq(), 0)                                           # noqa: F821
    if n == 0:
        raise ValueError("invalid annuity_freq " + annuity_freq())   # noqa: F821
    return 12 // n


def is_payout_init():
    """Whether the point is in payment at the valuation date: :func:`claim_status` is
    ``annuity``, ``guarantee_runoff`` (the annuitant has died, the guarantee period runs),
    ``survivor_annuity`` (the annuitant has died, the survivor's annuity is paid) or
    ``payout_suspended`` (the annuitant lives, the payment is suspended).

    Such a point opens in payment from the columns of the state, :func:`annuity_pp_init`,
    :func:`annuity_sur_pp_init`, :func:`annuity_duration_m_init`,
    :func:`guarantee_m_left_init`, :func:`annuity_paid_cum_pp_init` and
    :func:`capital_conv_pp_init`; its *Rentenbeginn* is :func:`annuity_start_mth_init`.
    """
    s = claim_status()                                               # noqa: F821
    return (s == "annuity" or s == "guarantee_runoff" or s == "survivor_annuity"
            or s == "payout_suspended")


def annuity_start_mth_init():
    """The completed policy months at *Rentenbeginn* of a point in payment at the valuation
    date, ``duration_m_init() - annuity_duration_m_init()``; -1 on a point not in payment.

    Below 0 where the point states more months in payment than in force: the annuity began
    before the technical start, and the months count on.
    """
    if not is_payout_init():                                         # noqa: F821
        return -1
    return duration_m_init() - annuity_duration_m_init()            # noqa: F821


def guarantee_m_left():
    """The months of the *Rentengarantiezeit* left at the valuation date of a point in payment.

    :func:`guarantee_m_left_init` where it is 0 or more; on its neutral value -1 the period
    :func:`guarantee_period_m` less the months in payment :func:`annuity_duration_m_init`, not
    below 0.  0 on a point not in payment, whose guarantee period has not begun.
    """
    if not is_payout_init():                                         # noqa: F821
        return 0
    left = guarantee_m_left_init()                                   # noqa: F821
    if left >= 0:
        return left
    return max(0, guarantee_period_m() - annuity_duration_m_init())  # noqa: F821


def has_annuity_start():
    """Whether the point has a *Rentenbeginn*: it is in payment at the valuation date
    (:func:`is_payout_init`) or has one ahead (:func:`has_ret_start`)."""
    return is_payout_init() or has_ret_start()                       # noqa: F821


def annuity_start_mth():
    """The completed policy months at *Rentenbeginn*, on the scale of :func:`duration_mth`.

    :func:`annuity_start_mth_init` on a point in payment at the valuation date,
    :func:`ret_start_mth` elsewhere; -1 where the point has none
    (:func:`has_annuity_start`), which a formula asks first, since the start of a point in
    payment may lie below 0.
    """
    if is_payout_init():                                             # noqa: F821
        return annuity_start_mth_init()                              # noqa: F821
    return ret_start_mth()                                           # noqa: F821


def guarantee_end_mth():
    """The completed policy months at which the *Rentengarantiezeit* ends, the first month
    outside it; -1 where the point has no *Rentenbeginn*.

    ``duration_m_init() + guarantee_m_left()`` on a point in payment at the valuation date,
    ``annuity_start_mth() + guarantee_period_m()`` on one whose annuity lies ahead; the start
    itself where the period is 0.
    """
    if not has_annuity_start():                                      # noqa: F821
        return -1
    if is_payout_init():                                             # noqa: F821
        return duration_m_init() + guarantee_m_left()                # noqa: F821
    return annuity_start_mth() + guarantee_period_m()                # noqa: F821


def annuity_end_mth():
    """The completed policy months at which a *Zeitrente* ends, the first month without
    payment: ``annuity_start_mth() + annuity_term_m()``; -1 for a lifelong annuity or where
    the point has no *Rentenbeginn*."""
    if annuity_term_m() <= 0 or not has_annuity_start():             # noqa: F821
        return -1
    return annuity_start_mth() + annuity_term_m()                    # noqa: F821


def annuity_months(t):
    """The completed months since *Rentenbeginn* at the start of month t; -1 before it or
    where the point has none.  0 in the first month of the payment."""
    if not has_annuity_start():                                      # noqa: F821
        return -1
    d = duration_mth(t) - annuity_start_mth()                        # noqa: F821
    if d < 0:
        return -1
    return d


def is_guarantee_running(t):
    """Whether the *Rentengarantiezeit* runs in month t: from *Rentenbeginn* to
    :func:`guarantee_end_mth`, the end excluded."""
    if annuity_months(t) < 0:                                        # noqa: F821
        return False
    return duration_mth(t) < guarantee_end_mth()                     # noqa: F821


def is_in_payout(t):
    """Whether the annuity is in payment in month t.

    The phase :func:`claim_status_mth` is ``annuity`` or ``guarantee_runoff`` and *Rentenbeginn*
    has come (:func:`annuity_months` 0 or more); a *Zeitrente* ends at
    :func:`annuity_end_mth`, and the run-off of the guarantee after the annuitant's death at
    :func:`guarantee_end_mth`.  Whether the annuitant lives is the count's, not the phase's.
    """
    phase = claim_status_mth(t)                                      # noqa: F821
    if phase != "annuity" and phase != "guarantee_runoff":
        return False
    if annuity_months(t) < 0:                                        # noqa: F821
        return False
    end = annuity_end_mth()                                          # noqa: F821
    if end >= 0 and duration_mth(t) >= end:                          # noqa: F821
        return False
    if phase == "guarantee_runoff":
        return is_guarantee_running(t)                               # noqa: F821
    return True


def in_deferment(t):
    """Whether month t lies before *Rentenbeginn*: the phase of the month,
    :func:`claim_status_mth`, is no state of the payout.

    The deferment and the call phase (``none``, ``call_phase``), which turn ``annuity`` at
    *Rentenbeginn*, and every state of a claim; ``annuity``, ``guarantee_runoff``,
    ``survivor_annuity`` and ``payout_suspended`` are the payout.  The question a product's
    premium, *Zuzahlung*, surrender, expenses and benefits of the deferment ask, in place of
    an arithmetic of their own on the month of the start.
    """
    return claim_status_mth(t) not in ("annuity", "guarantee_runoff",   # noqa: F821
                                       "survivor_annuity", "payout_suspended")


def is_annuity_pay_month(t):
    """Whether an instalment of the annuity falls in month t (*Zahlmonat*).

    In payment (:func:`is_in_payout`), every :func:`annuity_cycle` months counted from
    *Rentenbeginn*: in its first month and every cycle after for ``advance``, in the last
    month of each cycle for ``arrears`` (:func:`annuity_timing`).  Every month for a monthly
    annuity in advance.
    """
    if not is_in_payout(t):                                          # noqa: F821
        return False
    c = annuity_cycle()                                              # noqa: F821
    d = annuity_months(t)                                            # noqa: F821
    if annuity_timing() == "advance":                                # noqa: F821
        return d % c == 0
    return d % c == c - 1


def is_payout_suspended(t):
    """Whether the payout is suspended in month t: the phase :func:`claim_status_mth` is
    ``payout_suspended``.

    The annuitant lives and nothing is paid: no instalment, no guarantee, no survivor's
    annuity and no refund, and what was withheld is not paid later.  The count and the
    reserve run on: the reserve values the instalments of the months the contract would pay,
    :func:`is_annuity_due_month`.  The state holds over the frame as stated.
    """
    return claim_status_mth(t) == "payout_suspended"                 # noqa: F821


def is_annuity_due_month(t):
    """Whether an instalment of the annuity falls due in month t by the contract, paid or
    not: :func:`is_annuity_pay_month`, and in a month of a suspended payout
    (:func:`is_payout_suspended`) the month in which the rhythm of the annuity would pay it,
    from *Rentenbeginn* on and before the end of a *Zeitrente*.

    The pay month of the reserve's instalment, :func:`res_guar_inst_pp`, so that the reserve
    of a suspended payout runs on while the streams pay nothing.
    """
    if not is_payout_suspended(t):
        return is_annuity_pay_month(t)
    d = annuity_months(t)                                            # noqa: F821
    if d < 0:
        return False
    end = annuity_end_mth()                                          # noqa: F821
    if end >= 0 and duration_mth(t) >= end:                          # noqa: F821
        return False
    c = annuity_cycle()                                              # noqa: F821
    if annuity_timing() == "advance":                                # noqa: F821
        return d % c == 0
    return d % c == c - 1


def annuitised_share():
    """The share of the capital converted into the annuity at *Rentenbeginn*, 0 to 1: 1.

    1 in the core, the whole capital annuitised.  A product with a *Kapitalwahl* overrides it
    with its own leading column of the capital choice (a share of a partial capital, an
    election of the capital); the instalments of the payout, :func:`payout_guar_inst_pp` and :func:`payout_sur_inst_pp`,
    take this share of the annuity.
    """
    return 1.0


def payout_guar_pp():
    """The guaranteed annuity per policy and month at *Rentenbeginn*, in euros; 0.0.

    The hook of the guaranteed annuity of the payout phase: on a point in payment at the
    valuation date the amount of the valuation month (a product maps
    :func:`annuity_pp_init`, a year's amount, to it), on one ahead the amount at
    *Rentenbeginn*, both before the escalation of :func:`annuity_esc_factor`.  0.0 in the
    core, which pays no annuity of its own; a product that pays its annuity through the form
    overrides it.
    """
    return 0.0


def payout_guar_pp_changes():
    """The agreed changes of :func:`payout_guar_pp`: pairs ``(m, amount)``, the event month
    from which the guaranteed annuity a month is ``amount``; ``()``, none.  The hook of
    :func:`payout_guar_pp_mth`, read through :func:`event_value`."""
    return ()


def payout_sur_pp():
    """The annuity from surplus per policy and month at *Rentenbeginn*, in euros; 0.0.

    The hook of the *Überschussrente*, as :func:`payout_guar_pp` for the guaranteed one (a
    product maps :func:`annuity_sur_pp_init` to it on a point in payment).  0.0 in the core.
    """
    return 0.0


def payout_sur_pp_changes():
    """The agreed changes of :func:`payout_sur_pp`, pairs ``(m, amount)``; ``()``, none."""
    return ()


def payout_guar_pp_mth(t):
    """The guaranteed annuity a month in month t before escalation: :func:`payout_guar_pp`
    changed from an event month on by :func:`payout_guar_pp_changes`, ``event_value``."""
    return event_value(payout_guar_pp(), payout_guar_pp_changes(), t)  # noqa: F821


def payout_sur_pp_mth(t):
    """The annuity from surplus a month in month t before escalation: :func:`payout_sur_pp`
    changed from an event month on by :func:`payout_sur_pp_changes`, ``event_value``."""
    return event_value(payout_sur_pp(), payout_sur_pp_changes(), t)    # noqa: F821


def annuity_esc_steps(t):
    """The anniversaries of *Rentenbeginn* passed from the reference month to month t.

    An anniversary falls where :func:`annuity_months` reaches a multiple of 12 above 0.  The
    reference is *Rentenbeginn* for a point whose annuity lies ahead, and the valuation date
    for a point in payment, whose stated amount holds the steps before it: the steps are
    ``annuity_months(t) // 12`` less ``annuity_duration_m_init() // 12`` there.  0 outside
    the payout.
    """
    d = annuity_months(t)                                            # noqa: F821
    if d < 0:
        return 0
    ref = annuity_duration_m_init() if is_payout_init() else 0       # noqa: F821
    return max(0, d // 12 - ref // 12)


def annuity_esc_factor(t):
    """The escalation of the annuity in month t, ``(1 + annuity_esc_rate()) ** steps``.

    The annuity rises by :func:`annuity_esc_rate` at each anniversary of *Rentenbeginn*,
    :func:`annuity_esc_steps`; 1.0 where the rate is 0 or no anniversary has passed.
    """
    return (1.0 + annuity_esc_rate()) ** annuity_esc_steps(t)       # noqa: F821


def payout_guar_inst_pp(t):
    """The guaranteed instalment of the annuity per policy paid in month t, in euros.

    In a pay month (:func:`is_annuity_pay_month`) the guaranteed annuity a month of the month,
    :func:`payout_guar_pp_mth`, times the share annuitised :func:`annuitised_share`, the
    escalation :func:`annuity_esc_factor` and the months of the instalment
    :func:`annuity_cycle`; 0.0 in every other month.  0.0 at once where the amount is 0.0, the
    neutral hook, so no question of the payout is asked.
    """
    base = payout_guar_pp_mth(t)                                     # noqa: F821
    if base == 0.0:
        return 0.0
    if not is_annuity_pay_month(t):                                  # noqa: F821
        return 0.0
    return (base * annuitised_share() * annuity_esc_factor(t)        # noqa: F821
            * annuity_cycle())                                       # noqa: F821


def payout_sur_inst_pp(t):
    """The instalment of the annuity from surplus per policy paid in month t, in euros:
    :func:`payout_guar_inst_pp` on the amount of :func:`payout_sur_pp_mth`."""
    base = payout_sur_pp_mth(t)                                      # noqa: F821
    if base == 0.0:
        return 0.0
    if not is_annuity_pay_month(t):                                  # noqa: F821
        return 0.0
    return (base * annuitised_share() * annuity_esc_factor(t)        # noqa: F821
            * annuity_cycle())                                       # noqa: F821


def pols_payout(t):
    """The policies in payment in month t whose annuitant lives.

    The hook of the count of the payout: :func:`pols_if` in the months the phase is
    ``annuity`` and the annuity in payment (:func:`is_in_payout`), 0.0 in every other month.
    A product whose count of the annuitants is its own (a ledger, an exit at *Rentenbeginn*)
    overrides it.
    """
    if claim_status_mth(t) == "annuity" and is_in_payout(t):        # noqa: F821
        return pols_if(t)                                            # noqa: F821
    return 0.0


def pols_guar_runoff(t):
    """The policies in the run-off of the guarantee in month t: annuitant dead, guarantee running.

    The hook of the count of the guarantee payments, the state *Rentner tot, Garantie
    läuft*: in a month in payment (:func:`is_in_payout`) whose guarantee runs on after a
    death (:func:`guarantee_runs_on`), the policies whose annuitant has died in payment,
    :func:`pols_payout_died`; 0.0 in every other month.  A point in the run-off at the
    valuation date (``guarantee_runoff``) starts in the state with all its policies, one
    whose annuitant lives enters it with the deaths in payment inside the guarantee, where
    the form of the benefit on death lets the annuity run on.  A product whose count of the
    run-off is its own overrides it.
    """
    if not is_in_payout(t) or not guarantee_runs_on(t):              # noqa: F821
        return 0.0
    return pols_payout_died(t)                                       # noqa: F821


# --- the payout phase: the benefits after the annuitant's death ---------------------------

def annuity_death_form():
    """The form of the benefit on the annuitant's death in payment, from the model point's
    ``annuity_death_form`` column, as text: a value of the list ``annuity_death_form``.

    :func:`annuity_death_form_built` takes the four forms the core builds and raises for
    every other value; the read cell itself refuses none.
    """
    return str(model_point()["annuity_death_form"])                  # noqa: F821


def annuity_death_form_built():
    """The form of the benefit on death in payment where the core builds it, else
    ``ValueError`` with its name.

    ``none`` and ``guarantee_period``, the annuity runs on to the end of the
    *Rentengarantiezeit* (:func:`guarantee_runs_on_death`), nothing without one;
    ``premium_refund_less_annuity``, ``partial`` and ``capital_less_annuity``, a refund at
    the end of the month of death (:func:`annuity_refund_pp`; ``partial`` on the base the
    product gives :func:`payout_prem_cum_pp`, no guarantee runs on).  Every other value of
    the list (``lump_sum``, ``multiple``, ``fund_linked_db``) raises where a formula reads
    the form.
    """
    v = annuity_death_form()                                         # noqa: F821
    if v not in ("none", "guarantee_period", "premium_refund_less_annuity",
                 "capital_less_annuity", "partial"):
        raise ValueError("annuity_death_form " + v + " is not built")
    return v


def guarantee_runs_on_death():
    """Whether the annuity runs on to the end of the *Rentengarantiezeit* after the
    annuitant's death in payment: the form :func:`annuity_death_form_built` is ``none`` or
    ``guarantee_period``.  A refund form pays its refund instead."""
    v = annuity_death_form_built()                                   # noqa: F821
    return v == "none" or v == "guarantee_period"


def guarantee_runs_on(t):
    """Whether a death in payment before month t leaves the guarantee running in month t.

    The guarantee runs in month t (:func:`is_guarantee_running`), and the point is in the
    run-off at the valuation date (``claim_status`` ``guarantee_runoff``) or its form lets
    the annuity run on after a death (:func:`guarantee_runs_on_death`).  The form is read
    only in a month of the guarantee.  False on a point whose survivor's annuity is in
    payment at the valuation date (``survivor_annuity``), the guarantee no longer running on,
    and on a point whose payout is suspended (``payout_suspended``), which pays nothing: the
    floor of the guarantee is open in neither state.
    """
    if not is_guarantee_running(t):                                  # noqa: F821
        return False
    s = claim_status()                                               # noqa: F821
    if s == "survivor_annuity" or s == "payout_suspended":
        return False
    return s == "guarantee_runoff" or guarantee_runs_on_death()      # noqa: F821


def pols_payout_death(t):
    """The deaths of annuitants in payment in month t, ``pols_payout(t) x mort_rate_mth(t)``.

    At the end of the month, on the projection's monthly rate of the insured, as
    :func:`pols_death` takes them of the count in force; 0.0 without reading the rate where
    nobody is in payment.  A product whose count in payment is its own overrides it with
    the deaths of that count.
    """
    n = pols_payout(t)                                               # noqa: F821
    if n == 0.0:
        return 0.0
    return n * mort_rate_mth(t)                                      # noqa: F821


def payout_mort_be_factor():
    """The step from the table of the annuity role to the best estimate of the annuitants in
    payment; 1, neutral.

    A product whose best estimate in payment is a multiple of the *Rententafel* overrides it
    with its own value, an item of its *param_tariff_type.csv*.
    """
    return 1.0


def payout_mort_rate_mth(t):
    """The best-estimate monthly death rate of an annuitant in payment in month t.

    The annual rate of the table of the annuity role on the insured's own sex at the attained
    age :func:`age`, ``annuity_mort_rate_table(sex(), age(t))`` (the role's keyed access, its
    age shift by year of birth and the year of birth of a generational table included),
    times :func:`payout_mort_be_factor`, at most 1; its geometric twelfth ``1 - (1 -
    q)^(1/12)``, as :func:`annuity_mort_rate_mth_of` takes it; a rate of 1 is placed in the
    last month of the policy year (:func:`is_anniv`) and is 0 in the eleven before, so that
    nobody lives at :func:`annuity_omega_age`.  A product that projects its annuitants in
    payment on the *Rententafel* reads it as its monthly rate there.
    """
    q = min(1.0, annuity_mort_rate_table(sex(), age(t))             # noqa: F821
            * payout_mort_be_factor())                               # noqa: F821
    if q >= 1.0:
        return 1.0 if is_anniv(t) else 0.0                           # noqa: F821
    return 1.0 - (1.0 - q) ** (1.0 / 12.0)


def pols_payout_died(t):
    """The policies whose annuitant has died in payment before the start of month t.

    On a point in the run-off at the valuation date (``claim_status`` ``guarantee_runoff``)
    every policy of the point, :func:`pols_if_init`, in every month: its payments are certain
    and no death reduces them; so on a point whose survivor's annuity is in payment at the
    valuation date (``survivor_annuity``), whose annuitant has died before it.  Else 0.0 at
    ``t_start()``, then the deaths in payment of each month before,
    :func:`pols_payout_death`, added.  0.0 outside ``t_start() .. proj_len()``.
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    s = claim_status()                                               # noqa: F821
    if s == "guarantee_runoff" or s == "survivor_annuity":
        return pols_if_init()                                        # noqa: F821
    if t == t_start():                                               # noqa: F821
        return 0.0
    return pols_payout_died(t - 1) + pols_payout_death(t - 1)        # noqa: F821


def payout_capital_pp():
    """The capital per policy at *Rentenbeginn*, the base of ``capital_less_annuity``.

    :func:`capital_conv_pp_init` on a point in payment at the valuation date, 0.0 on one
    whose annuity lies ahead: a hook, which a product that converts a capital at
    *Rentenbeginn* overrides with its capital there.
    """
    if is_payout_init():                                             # noqa: F821
        return capital_conv_pp_init()                                # noqa: F821
    return 0.0


def payout_prem_cum_pp(t):
    """The premiums paid per policy up to and including month t, in euros.

    :func:`prem_cum_pp_init` before ``t_start()``, then the premium of each month,
    :func:`prem_inst_pp`, added: the premiums paid before the valuation date and the
    projected ones, the base of ``premium_refund_less_annuity``.
    """
    if t < t_start():                                                # noqa: F821
        return prem_cum_pp_init()                                    # noqa: F821
    return payout_prem_cum_pp(t - 1) + prem_inst_pp(t)               # noqa: F821


def payout_annuity_cum_pp(t):
    """The annuities paid per policy up to and including month t, in euros.

    :func:`annuity_paid_cum_pp_init` before ``t_start()``, then the instalments of each
    month, the guaranteed :func:`payout_guar_inst_pp` and the one from surplus
    :func:`payout_sur_inst_pp`, added: the annuities a refund on death deducts.
    """
    if t < t_start():                                                # noqa: F821
        return annuity_paid_cum_pp_init()                            # noqa: F821
    return (payout_annuity_cum_pp(t - 1) + payout_guar_inst_pp(t)    # noqa: F821
            + payout_sur_inst_pp(t))                                 # noqa: F821


def annuity_refund_pp(t):
    """The refund per death of the annuitant in payment in month t, paid at the end of the
    month, in euros.

    In a month in payment whose annuitant lives at its start (the phase ``annuity`` and
    :func:`is_in_payout`), by :func:`annuity_death_form_built`:
    ``premium_refund_less_annuity`` and ``partial`` the premiums paid (for ``partial`` the
    base the product gives) :func:`payout_prem_cum_pp` less the
    annuities paid :func:`payout_annuity_cum_pp`, ``capital_less_annuity`` the capital at
    *Rentenbeginn* :func:`payout_capital_pp` less the annuities paid, each not below 0; 0.0
    for ``none`` and ``guarantee_period`` and in every other month.  The month's own
    instalment counts as paid, as the streams of the payout pay it on the count at the
    start of the month.
    """
    if claim_status_mth(t) != "annuity" or not is_in_payout(t):      # noqa: F821
        return 0.0
    v = annuity_death_form_built()                                   # noqa: F821
    if v == "premium_refund_less_annuity" or v == "partial":
        return max(0.0, payout_prem_cum_pp(t) - payout_annuity_cum_pp(t))   # noqa: F821
    if v == "capital_less_annuity":
        return max(0.0, payout_capital_pp() - payout_annuity_cum_pp(t))     # noqa: F821
    return 0.0


def payout_refund(t):
    """The refunds on death in payment of month t, ``annuity_refund_pp(t) x
    pols_payout_death(t)``; 0.0 without reading the deaths where the refund is 0.0."""
    refund = annuity_refund_pp(t)                                    # noqa: F821
    if refund == 0.0:
        return 0.0
    return refund * pols_payout_death(t)                             # noqa: F821


# --- the payout phase: the survivor's annuity (*Hinterbliebenenrente*) --------------------

def has_survivor():
    """Whether the contract pays a survivor's annuity: :func:`survivor_share` above 0, a
    second life (:func:`lives` 2) and that life alive at the valuation date
    (:func:`life2_alive_init` 1)."""
    if survivor_share() <= 0.0:                                      # noqa: F821
        return False
    return lives() == 2 and life2_alive_init() == 1                  # noqa: F821


def annuity_mort_access2(sex_code):
    """The access of the annuity role for the second life of ``sex_code``:
    ``(table, age_shift, factor)``.

    Where the tariff leads the item ``annuity_mort_table`` (:func:`annuity_role_led`), its
    keyed access at the second life's smoker status, ``table_access_of("annuity_mort_table",
    sex_code, smoker_key2())``, else the table of the item at age shift 0 and factor 1, the
    second life's age shift by year of birth ``age_shift_at("annuity_mort_table", sex_code,
    2)`` added to the shift, as :func:`annuity_mort_access` is the insured's.  Where it leads
    none, the main role's access of the second life, :func:`mort_table_access2`.
    """
    if not annuity_role_led():                                       # noqa: F821
        return mort_table_access2(sex_code)                          # noqa: F821
    access = table_access_of("annuity_mort_table", sex_code, smoker_key2())  # noqa: F821
    if not access:
        access = (param("annuity_mort_table"), 0, 1.0)               # noqa: F821
    table, age_shift, factor = access
    return (table, age_shift + age_shift_at("annuity_mort_table", sex_code, 2),  # noqa: F821
            factor)


def survivor_mort_rate_mth2(t):
    """The monthly best-estimate death rate of the second life in month t on the annuity role.

    Where the tariff leads no annuity role, the second decrement order's
    :func:`mort_rate_mth2`.  Else the geometric twelfth of ``min(1, q x survivor_be_factor() x
    mort_be_trend2(t))``, ``q`` the table rate :func:`mort_rate_table_of2` at
    :func:`annuity_mort_access2` on the second life's own sex :func:`sex2`, its year of
    birth and its attained age :func:`age2`, as :func:`mort_rate2` takes the main role's; a
    rate of 1 falls whole in the last month of the policy year.
    """
    if not annuity_role_led():                                       # noqa: F821
        return mort_rate_mth2(t)                                     # noqa: F821
    table, age_shift, factor = annuity_mort_access2(sex2())          # noqa: F821
    q = mort_rate_table_of2(table, sex2(), age2(t), age_shift, factor)  # noqa: F821
    if q < 1.0:
        q = min(1.0, q * survivor_be_factor() * mort_be_trend2(t))   # noqa: F821
    if q >= 1.0:
        return 1.0 if is_anniv(t) else 0.0                           # noqa: F821
    return 1.0 - (1.0 - q) ** (1.0 / 12.0)


def survivor_be_factor():
    """The step from the table of the annuity role to the best estimate of the second life in
    the survivor's annuity: :func:`mort_be_factor`, the product's factor of the main role.

    A product whose best estimate of the annuitants has a factor of its own (an annuitant
    table steps up where a death table steps down) overrides it with its item.
    """
    return mort_be_factor()                                          # noqa: F821


def prob_alive2_annuity(t):
    """The probability that the second life is alive at the start of month t, on the annuity
    role.

    Where the tariff leads no annuity role, the second decrement order's
    :func:`prob_alive2`; else the same recursion on :func:`survivor_mort_rate_mth2`:
    ``life2_alive_init()`` at ``t_start()``, then times ``1 - survivor_mort_rate_mth2(t -
    1)``, 0 outside ``t_start() .. proj_len()`` and without reading a rate once it is 0.
    """
    if not annuity_role_led():                                       # noqa: F821
        return prob_alive2(t)                                        # noqa: F821
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if t == t_start():                                               # noqa: F821
        return float(life2_alive_init())                             # noqa: F821
    p = prob_alive2_annuity(t - 1)
    if p == 0.0:
        return 0.0
    return p * (1.0 - survivor_mort_rate_mth2(t - 1))                # noqa: F821


def is_survivor_pay_month(t):
    """Whether an instalment of the survivor's annuity falls in month t.

    The pay months of the annuity's rhythm from *Rentenbeginn* on, :func:`annuity_cycle` and
    :func:`annuity_timing` as :func:`is_annuity_pay_month` counts them, without its end: the
    survivor's annuity is lifelong, beyond a *Zeitrente* and a guarantee.
    """
    d = annuity_months(t)                                            # noqa: F821
    if d < 0:
        return False
    c = annuity_cycle()                                              # noqa: F821
    if annuity_timing() == "advance":                                # noqa: F821
        return d % c == 0
    return d % c == c - 1


def survivor_guar_inst_pp(t):
    """The guaranteed instalment of the survivor's annuity per policy in month t, in euros.

    In a pay month of the survivor (:func:`is_survivor_pay_month`) :func:`survivor_share`
    times the guaranteed annuity a month :func:`payout_guar_pp_mth`, the share annuitised,
    the escalation and the months of the instalment, as :func:`payout_guar_inst_pp`; 0.0 at
    once where the amount is 0.0, the neutral hook, so no column is read.
    """
    base = payout_guar_pp_mth(t)                                     # noqa: F821
    if base == 0.0:
        return 0.0
    share = survivor_share()                                         # noqa: F821
    if share == 0.0 or not is_survivor_pay_month(t):                 # noqa: F821
        return 0.0
    return (share * base * annuitised_share() * annuity_esc_factor(t)  # noqa: F821
            * annuity_cycle())                                       # noqa: F821


def survivor_sur_inst_pp(t):
    """The instalment of the survivor's annuity from surplus per policy in month t:
    :func:`survivor_guar_inst_pp` on the amount :func:`payout_sur_pp_mth`."""
    base = payout_sur_pp_mth(t)                                      # noqa: F821
    if base == 0.0:
        return 0.0
    share = survivor_share()                                         # noqa: F821
    if share == 0.0 or not is_survivor_pay_month(t):                 # noqa: F821
        return 0.0
    return (share * base * annuitised_share() * annuity_esc_factor(t)  # noqa: F821
            * annuity_cycle())                                       # noqa: F821


def pols_survivor(t):
    """The policies in the survivor's annuity at the start of month t.

    Where the contract pays one (:func:`has_survivor`), from *Rentenbeginn* on: the policies
    whose annuitant has died in payment before month t, :func:`pols_payout_died`, times the
    probability that the second life is alive, :func:`prob_alive2_annuity`, the lives dying
    independently; on a point in payment from the valuation date with one count in force and
    no lapse that is ``pols_if_init() x prob_only2_alive(t)`` of the second decrement order.
    0.0 while the guarantee runs on after the death (:func:`guarantee_runs_on`): the
    survivor's annuity starts at its end.  A product whose survivors are counted otherwise
    overrides it.
    """
    if not has_survivor():                                           # noqa: F821
        return 0.0
    if annuity_months(t) < 0 or guarantee_runs_on(t):                # noqa: F821
        return 0.0
    died = pols_payout_died(t)                                       # noqa: F821
    if died == 0.0:
        return 0.0
    return died * prob_alive2_annuity(t)                             # noqa: F821


# --- the payout phase: the values of the benefits after a death for the reserve -----------

def annuity_mort_access_basis2(sex_code, purpose):
    """The access of the annuity role for the second life in the set of calculation bases of
    ``purpose``: ``(table, age_shift, factor)``.

    As :func:`annuity_mort_access_basis` is the insured's: the table the set of the purpose
    chooses for the role's item at age shift 0 and factor 1, else the second life's access
    :func:`annuity_mort_access2`, its age shifts included.
    """
    values = basis_set(purpose)                                      # noqa: F821
    if annuity_role_led():                                           # noqa: F821
        if "annuity_mort_table" in values:
            return (param_basis(purpose, "annuity_mort_table"), 0, 1.0)  # noqa: F821
    elif "mort_table" in values:
        return (param_basis(purpose, "mort_table"), 0, 1.0)          # noqa: F821
    return annuity_mort_access2(sex_code)                            # noqa: F821


def annuity_mort_rate_of2(x, access_m, access_f):
    """The annual first-order death rate of the second life at attained age x on the accesses
    of the two sexes: :func:`annuity_mort_rate_of` at the second life's year of birth
    (:func:`mort_rate_table_of2`) and, where :func:`mort_tariff_unisex` is 0, its own sex
    :func:`sex2`."""
    table, age_shift, factor = access_m
    q_m = mort_rate_table_of2(table, "M", x, age_shift, factor)      # noqa: F821
    table, age_shift, factor = access_f
    q_f = mort_rate_table_of2(table, "F", x, age_shift, factor)      # noqa: F821
    if not mort_tariff_unisex():                                     # noqa: F821
        return q_m if sex2() == "M" else q_f                         # noqa: F821
    if q_m >= 1.0 and q_f >= 1.0:
        return 1.0
    return unisex_blend(q_m, q_f)                                    # noqa: F821


def annuity_mort_rate_mth_of2(m, access_m, access_f):
    """The monthly first-order death rate of the second life in the policy month after ``m``
    completed policy months: the geometric twelfth of :func:`annuity_mort_rate_of2` at the
    age ``issue_age2() + m // 12``, a rate of 1 in the last month of the policy year."""
    q = annuity_mort_rate_of2(issue_age2() + m // 12, access_m, access_f)  # noqa: F821
    if q >= 1.0:
        return 1.0 if m % 12 == 11 else 0.0
    return 1.0 - (1.0 - q) ** (1.0 / 12.0)


def prob_alive2_basis(t, purpose):
    """The first-order probability that the second life lives at the start of month t, on the
    annuity role's table of ``purpose`` (:func:`annuity_mort_access_basis2`).

    ``life2_alive_init()`` at ``t_start()``, then times ``1 -`` the monthly rate
    :func:`annuity_mort_rate_mth_of2` of the month before; 0 outside ``t_start() ..
    proj_len()`` and without reading a rate once it is 0.
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if t == t_start():                                               # noqa: F821
        return float(life2_alive_init())                             # noqa: F821
    p = prob_alive2_basis(t - 1, purpose)
    if p == 0.0:
        return 0.0
    return p * (1.0 - annuity_mort_rate_mth_of2(                     # noqa: F821
        duration_mth(t - 1), annuity_mort_access_basis2("M", purpose),  # noqa: F821
        annuity_mort_access_basis2("F", purpose)))                   # noqa: F821


def res_guar_pp_mth(t):
    """The guaranteed annuity a month in month t, before the share annuitised and the
    escalation, on which the reserve in payment stands: :func:`payout_guar_pp_mth`.

    A hook of the reserve: a product whose reserve values another guaranteed annuity than the
    one it pays (the annuity the guaranteed capital buys at the guaranteed *Rentenfaktor*,
    :func:`res_capital_annuity_pp_mth`) overrides it.  :func:`res_guar_inst_pp` and
    :func:`res_survivor_inst_pp` read it.
    """
    return payout_guar_pp_mth(t)                                     # noqa: F821


def res_guar_inst_pp(t):
    """The guaranteed instalment of the reserve per policy in month t, in euros.

    :func:`payout_guar_inst_pp` on the amount :func:`res_guar_pp_mth`: in a month the
    instalment falls due (:func:`is_annuity_due_month`, the pay month, and in a suspended
    payout the month the rhythm would pay) the amount times the share annuitised, the
    escalation and the months of the instalment; 0.0 in every other month and at once where
    the amount is 0.0.
    """
    base = res_guar_pp_mth(t)
    if base == 0.0:
        return 0.0
    if not is_annuity_due_month(t):                                  # noqa: F821
        return 0.0
    return (base * annuitised_share() * annuity_esc_factor(t)        # noqa: F821
            * annuity_cycle())                                       # noqa: F821


def res_survivor_inst_pp(t):
    """The guaranteed instalment of the survivor's annuity of the reserve per policy in month
    t: :func:`survivor_guar_inst_pp` on the amount :func:`res_guar_pp_mth`."""
    base = res_guar_pp_mth(t)
    if base == 0.0:
        return 0.0
    share = survivor_share()                                         # noqa: F821
    if share == 0.0 or not is_survivor_pay_month(t):                 # noqa: F821
        return 0.0
    return (share * base * annuitised_share() * annuity_esc_factor(t)  # noqa: F821
            * annuity_cycle())                                       # noqa: F821


def res_payout_payment_pp(t):
    """The guaranteed instalment of month t paid at its start, :func:`res_guar_inst_pp`, where
    the annuity is paid in advance; 0.0 in arrears.  What a product's override of
    :func:`res_payment_pp` reads in payment."""
    if annuity_timing() != "advance":                                # noqa: F821
        return 0.0
    return res_guar_inst_pp(t)


def res_payout_survival_pp(t):
    """The guaranteed instalment of month t paid at its end to those alive,
    :func:`res_guar_inst_pp`, where the annuity is paid in arrears; 0.0 in advance.  What a
    product's override of :func:`res_survival_pp` reads in payment."""
    if annuity_timing() != "arrears":                                # noqa: F821
        return 0.0
    return res_guar_inst_pp(t)


def res_annuitant_mort_mth(t):
    """The first-order monthly death rate of the annuitant in month t on the bases of the
    purpose ``res``: :func:`annuity_mort_rate_mth_of` at the policy months of month t on the
    annuity role's accesses of the purpose, :func:`annuity_mort_access_basis`.  What a
    product's override of :func:`res_mort_mth` reads where its reserve stands on the
    annuity role.  1.0 from the limiting age of the annuitants on,
    :func:`annuity_omega_age`, which nobody reaches: a reserve whose flows run on beyond the
    annuitant's life (a survivor's annuity of a younger second life) reads no rate there."""
    if issue_age() + duration_mth(t) // 12 >= annuity_omega_age():  # noqa: F821
        return 1.0
    return annuity_mort_rate_mth_of(                                 # noqa: F821
        duration_mth(t), annuity_mort_access_basis("M", "res"),      # noqa: F821
        annuity_mort_access_basis("F", "res"))                       # noqa: F821


def res_guarantee_rest_values():
    """The values per policy of the guaranteed instalments left in the *Rentengarantiezeit*,
    one per month ``t_start() .. proj_len() - 1``, at the start of the month.

    The instalments :func:`res_guar_inst_pp` of the month and after up to
    :func:`guarantee_end_mth`, certain, discounted at the interest of the purpose ``res`` on
    the month grid, ``v = (1 + int_rate("res")) ** (-1 / 12)``: an instalment in advance at
    the start of its month, one in arrears at its end.
    """
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    advance = annuity_timing() == "advance"                          # noqa: F821
    end = guarantee_end_mth()                                        # noqa: F821
    values = []
    value = 0.0
    for t in range(proj_len() - 1, t_start() - 1, -1):               # noqa: F821
        inst = res_guar_inst_pp(t) if duration_mth(t) < end else 0.0     # noqa: F821
        value = inst + v * value if advance else v * (inst + value)
        values.append(value)
    values.reverse()
    return tuple(values)


def res_guarantee_rest_pp(t):
    """The value at the end of month t of the guarantee left after a death of the annuitant
    in it, per death, on the bases of the purpose ``res``.

    In a month in payment whose annuitant lives at its start (the phase ``annuity`` and
    :func:`is_in_payout`) and whose guarantee runs, where the form lets the annuity run on
    (:func:`guarantee_runs_on_death`): :func:`res_guarantee_rest_values` at month t + 1, 0.0
    behind the frame, and in arrears the instalment of month t itself,
    :func:`res_guar_inst_pp`, paid at its end whether the annuitant lives or not; 0.0 in
    every other month.
    """
    if claim_status_mth(t) != "annuity" or not is_in_payout(t):      # noqa: F821
        return 0.0
    if not is_guarantee_running(t) or not guarantee_runs_on_death():  # noqa: F821
        return 0.0
    rest = 0.0
    if t + 1 < proj_len():                                           # noqa: F821
        rest = res_guarantee_rest_values()[t + 1 - t_start()]        # noqa: F821
    if annuity_timing() == "arrears":                                # noqa: F821
        return res_guar_inst_pp(t) + rest
    return rest


def res_survivor_values():
    """The values per policy of the survivor's guaranteed annuity from each month on, one per
    month ``t_start() .. proj_len() - 1``, at the start of the month.

    The instalments :func:`res_survivor_inst_pp` of the month and after, each weighted by the
    first-order probability that the second life lives at its payment,
    :func:`prob_alive2_basis` at ``res``, at the start of its month in advance and at its end
    in arrears, discounted at ``int_rate("res")`` on the month grid.
    """
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    advance = annuity_timing() == "advance"                          # noqa: F821
    values = []
    value = 0.0
    for t in range(proj_len() - 1, t_start() - 1, -1):               # noqa: F821
        inst = res_survivor_inst_pp(t)
        if inst != 0.0:
            inst = inst * prob_alive2_basis(t if advance else t + 1, "res")  # noqa: F821
        value = inst + v * value if advance else v * (inst + value)
        values.append(value)
    values.reverse()
    return tuple(values)


def res_survivor_pp(t):
    """The value at the end of month t of the survivor's annuity after a death of the
    annuitant in it, per death, on the bases of the purpose ``res``.

    Where the contract pays one (:func:`has_survivor`), in a month in payment whose annuitant
    lives at its start: :func:`res_survivor_values` at the month the survivor's annuity
    starts, t + 1, or the end of the guarantee where it runs on after the death
    (:func:`guarantee_runs_on` at t + 1), discounted to the end of month t; the survivor's
    probability counts from the valuation date, the lives dying independently.  0.0 behind
    the frame and in every other month.
    """
    if not has_survivor():                                           # noqa: F821
        return 0.0
    if claim_status_mth(t) != "annuity" or not is_in_payout(t):      # noqa: F821
        return 0.0
    start = t + 1
    if guarantee_runs_on(start):                                     # noqa: F821
        start = guarantee_end_mth() - clock_offset_mth()             # noqa: F821
    if start >= proj_len():                                          # noqa: F821
        return 0.0
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    return v ** (start - t - 1) * res_survivor_values()[start - t_start()]  # noqa: F821


def res_payout_death_pp(t):
    """The value at the end of month t of what a death of the annuitant in payment in month t
    leaves to pay, per death, on the bases of the purpose ``res``.

    :func:`res_guarantee_rest_pp` plus :func:`res_survivor_pp` plus the refund
    :func:`annuity_refund_pp`, paid at the end of the month: the value of the states beside
    alive and dead that the reserve takes at the end of the month of the event, which a
    product's override of :func:`res_death_pp` reads.
    """
    return res_guarantee_rest_pp(t) + res_survivor_pp(t) + annuity_refund_pp(t)  # noqa: F821

def claim_duration_m_init():
    """The months since the onset of the claim at the valuation date; 0 = no claim runs.

    From the model point's ``claim_duration_m_init`` column, completed months.  Which state
    a product seeds with it stays the product's.
    """
    return int(model_point()["claim_duration_m_init"])               # noqa: F821


def karenz_m_left_init():
    """The months of the *Karenzzeit* still to run at the valuation date for a claim that has
    begun; 0 = none left.

    From the model point's ``karenz_m_left_init`` column, whole months, at most
    :func:`karenz_m`; of meaning only with a state of :func:`claim_status` in claim, whose
    claim has occurred and whose payment begins after these months.  Which state reads it
    stays the product's.
    """
    return int(model_point()["karenz_m_left_init"])                  # noqa: F821


def claim_pending_m_init():
    """The months a reported claim has been pending at the valuation date; 0 = none.

    From the model point's ``claim_pending_m_init`` column, whole months; of meaning only with
    ``claim_status`` = ``claim_pending``.  Which state reads it stays the product's.
    """
    return int(model_point()["claim_pending_m_init"])                # noqa: F821


def claim_decision_m():
    """The months a reported claim is assessed (*Leistungsprüfung*) before it is decided, a
    duration of the tariff; 0 in the core.

    A hook (``docs/core.md``, "The status and the phases", "The pending claim"): a product that
    keeps its claims in a ledger puts a claim that begins into a pending state for these
    months, its lives paying premium and paid nothing, and decides it at the end of the last
    of them at :func:`claim_accept_share`.  0, the neutral value, decides a claim at its onset:
    no claim that begins enters the pending state, and only a point seeded in it
    (``claim_status`` = ``claim_pending``) is decided, at the end of the valuation month.
    """
    return 0


def claim_accept_share():
    """The share of the pending claims that is accepted at the decision (*Annahmequote*); 1.0
    in the core.

    A hook beside :func:`claim_decision_m`: at the decision the share enters the claim with
    the payment of the months of the assessment and the refund of the premiums paid in them,
    the rest returns to the active lives.  1.0, the neutral value, accepts every claim.
    """
    return 1.0


def waiver_from_claim():
    """Whether the *Beitragsbefreiung* of the valuation date stems from the claim.

    ``True`` where :func:`prem_status` is ``waiver`` and :func:`claim_status` is a state other
    than ``none``: the waiver comes with the claim and holds for the lives in claim, so a
    product that keeps the lives in ledgers lets the premium of the lives not in claim flow
    and waives it on the others.  ``False`` where the state is ``waiver`` with
    ``claim_status`` = ``none``: the waiver has another reason, a rider (*Baustein*) that pays
    the premium among them, and holds for the whole contract; and ``False`` where the state is
    no waiver at all.  A question of the valuation date: in which months the waiver holds is
    :func:`is_prem_waived`.  On the neutral values, ``paying`` and ``none``, it is ``False``.
    """
    return (prem_status() == "waiver"                                # noqa: F821
            and claim_status() != "none")                            # noqa: F821


def benefit_share():
    """The share of the agreed benefit a claim is paid, a factor on the amount at its onset;
    1.0 in the core.

    A hook (``docs/core.md``, "The amounts, the rates and the premium of a claim"): the
    product that keeps its claims in cohorts multiplies the amount a claim comes into payment
    on by it, in the best estimate and in the first order alike.  A rule of a degree, a
    *Staffel* or a waiver alone overrides it from the columns of the contract; 1.0, the
    neutral value, pays the agreed benefit.
    """
    return 1.0


def inc_contract_factor():
    """The factor of the contract on the best-estimate rate of the onset of a claim
    (*Invalidisierung*, the inception of care); 1.0 in the core.

    A hook (``docs/core.md``, "The amounts, the rates and the premium of a claim"): the
    product multiplies its composed best-estimate inception rate by it, after the factors it
    carries already.  A rule of an individual loading or an exclusion of the contract
    overrides it; 1.0, the neutral value, leaves the rate as composed.  The first order has a
    factor of its own, :func:`inc_contract_factor_first`.
    """
    return 1.0


def inc_contract_factor_first():
    """The factor of the contract on the first-order rate of the onset of a claim; 1.0.

    The first-order counterpart of :func:`inc_contract_factor`, a hook of its own, so that a
    rule may load the pricing basis and the best estimate differently.
    """
    return 1.0


def recov_contract_factor():
    """The factor of the contract on the best-estimate rate of the end of a claim other than
    by death (*Reaktivierung*); 1.0 in the core.

    A hook, as :func:`inc_contract_factor`: the product multiplies its best-estimate
    reactivation rate by it; 1.0, the neutral value, leaves the rate of the table.
    """
    return 1.0


def inception_lump_pp(t, column):
    """The one-off payment per life whose claim begins at the end of month t, booked in the
    result column ``column`` (``claims_lump_sum``, ``claims_assist`` or ``prem_refund``); 0.0.

    A hook (``docs/core.md``, "The amounts, the rates and the premium of a claim"): the
    product that keeps its claims in ledgers books it on its count of the month's onsets in
    the column named, beside the payments it makes already.  A rule of an immediate aid, a
    capital benefit at the onset or a refund of the premiums paid during the assessment
    overrides it; 0.0, the neutral value, pays nothing and reads no count.
    """
    return 0.0


def benefit_end_lump_pp(t, column):
    """The one-off payment per life whose benefit ends at the end of month t, at the end of
    its benefit term or of the benefit's age, booked in the result column ``column``; 0.0.

    A hook, as :func:`inception_lump_pp`, on the product's count of the lives whose payment
    ends for the term, not by death or reactivation.
    """
    return 0.0


def reactivation_lump_pp(t, column):
    """The one-off payment per life that returns to the active lives at the end of month t,
    booked in the result column ``column``; 0.0.

    A hook, as :func:`inception_lump_pp`, on the product's count of the month's
    reactivations, beside a reintegration aid the product pays already.
    """
    return 0.0


def prem_pattern(y):
    """The premium pattern of policy year y, a factor on the level premium of that year;
    1.0 in the core.

    A hook (``docs/core.md``, "The amounts, the rates and the premium of a claim"): a product
    that strikes its premium by equivalence multiplies the premium of each policy year by it,
    in the premium it charges and in the present value of the premiums its equivalence
    divides by, so that the level premium is struck on the pattern.  A rule of a premium that
    steps by policy year (a *Staffelbeitrag*, a reduced premium of the first years) overrides
    it; 1.0, the neutral value, is the level premium.
    """
    return 1.0


def recov_contract_factor_first():
    """The factor of the contract on the first-order reactivation rate; 1.0.

    The first-order counterpart of :func:`recov_contract_factor`, after the first-order load.
    """
    return 1.0


def occupation_class():
    """The occupational rating class of the insured person, a key of the product's table.

    From the model point's ``occupation_class`` column.  The classes and what they load
    stay the product's.
    """
    return model_point()["occupation_class"]                         # noqa: F821


def occupation_class_changes():
    """The agreed changes of the occupational rating class: pairs ``(m, key)``, the event
    month from which the class is ``key``; ``()``, none.

    The hook of :func:`occupation_class_mth`.  Empty in the core; a product with a column of
    the change returns its pair, a key the column leaves empty left out.
    """
    return ()


def occupation_class_mth(t):
    """The occupational rating class in month t: :func:`occupation_class` changed by
    :func:`occupation_class_changes`, ``event_value``; :func:`occupation_class` in every month
    where no change is agreed.  What the class loads stays the product's."""
    return event_value(occupation_class(), occupation_class_changes(), t)   # noqa: F821


def benefit_scale_id():
    """The key of the benefit scale of the policy: the share of the benefit by degree.

    From the model point's ``benefit_scale_id`` column, a key of the product's table of
    scales.  The scales and what they pay stay the product's.
    """
    return str(model_point()["benefit_scale_id"])                    # noqa: F821


def deferment_period_m():
    """The agreed deferment period in months; 0 = no deferment or not used.

    From the model point's ``deferment_period_m`` column: the months from inception to the
    *Rentenbeginn*.  A product maps it to the unit its own formulas count in.
    """
    return int(model_point()["deferment_period_m"])                  # noqa: F821


def prem_term_y():
    """The premium payment term in whole years, ``prem_term_m() // 12``, without a check.

    The years of the model point's ``prem_term_m`` for the products that count the term in
    years and hold it against no policy term; 0 stays 0, the term of a single premium that
    carries none.  A term that is no whole number of years is accepted and its months are
    dropped.
    """
    return prem_term_m() // 12


def in_prem_term(t):
    """Whether month t lies in the premium payment term: ``duration_mth(t) < prem_term_m()``.

    The completed policy months at the start of month t below the term in months, so a
    term that is no whole number of years ends in its month, ``prem_term_m() % 12`` months
    after an anniversary; on a term of whole years it is ``duration(t) < prem_term_m() //
    12``.  A term of 0 holds no month.  The premium term on the month grid, which the
    ``prem_due`` of a product reads where its premium ends with the term.
    """
    return duration_mth(t) < prem_term_m()                           # noqa: F821


def issue_year():
    """The calendar year of issue, from the model point's ``issue_year`` column.

    A contract fact, kept as concluded.  A model point that opens at the valuation date
    **1 January 2027** (the core item ``valuation_year``), on its policy anniversary, has
    ``issue_year() + duration_init() == valuation_year``; on the valuation clock
    ``calendar_year_y(k) = issue_year() + duration_y(k)`` is then ``valuation_year + k``.
    """
    return int(model_point()["issue_year"])                          # noqa: F821


def issue_month():
    """The calendar month of issue, 1 to 12, from the model point's ``issue_month`` column.

    The month of the technical start, so the calendar month of every policy anniversary.
    """
    return int(model_point()["issue_month"])                         # noqa: F821


def calendar_month(t):
    """The calendar month, 1 to 12, of month t: ``(issue_month() - 1 + duration_mth(t)) % 12 + 1``.

    The month of issue moved on by the completed policy months, so month t of a policy
    year begun in ``issue_month()`` stands ``duration_mth(t) % 12`` calendar months after it.
    """
    return (issue_month() - 1 + duration_mth(t)) % 12 + 1            # noqa: F821


def main_due_month():
    """The calendar month of the main premium due date, 1 to 12, from the model point's
    ``main_due_month`` column.

    The *Hauptfälligkeit*: the month in which the year's premium falls due, the month of
    issue where it is the policy anniversary, as on the neutral value 1 with ``issue_month``
    1.
    """
    return int(model_point()["main_due_month"])                      # noqa: F821


def is_main_due(t):
    """Whether the main premium due date falls at the start of month t:
    ``calendar_month(t) == main_due_month()``.

    Once a year, in the calendar month the point states; on the policy anniversary,
    ``duration_mth(t) % 12 == 0``, where ``main_due_month()`` is ``issue_month()``.  The
    *Hauptfälligkeit* on the month grid, for a rule that places the year's premium or the
    year of a premium-related quantity on it.
    """
    return calendar_month(t) == main_due_month()                     # noqa: F821


def main_due_offset_m():
    """The months from a policy anniversary to the main due date that follows it, 0 to 11:
    ``(main_due_month() - issue_month()) % 12``.

    0 where the main due date is the anniversary, as on the neutral values; the main due
    date of policy year k falls at the start of the completed policy month ``12 k +
    main_due_offset_m()``, so a cell that reads the year's premium of policy year k reads
    it in that month.
    """
    return (main_due_month() - issue_month()) % 12                   # noqa: F821


def is_instalment_due(t):
    """Whether an instalment of the frequency in force falls due at the start of month t, in
    the rhythm of the main due date: ``(calendar_month(t) - main_due_month()) %
    prem_cycle_mth(t) == 0``.

    Every ``prem_cycle()`` months, counted from the main due date (*Hauptfälligkeit*):
    an annual payer is due where :func:`is_main_due` holds, a monthly payer every month.
    Where the main due date is the anniversary, as on the neutral values, it is
    ``duration_mth(t) % prem_cycle() == 0``, the rhythm of the policy months.  Whether a
    premium falls due at all (the premium term, the single premium, the state of the
    month) is the product's ``prem_due``, which reads this cell for the rhythm.  The cycle
    is :func:`prem_cycle_mth`, ``prem_cycle()`` where no change of the frequency is agreed.
    """
    return (calendar_month(t) - main_due_month()) % prem_cycle_mth(t) == 0   # noqa: F821


def duration_m_init():
    """The completed policy months at the valuation date; 0 = new business.

    From the model point's ``duration_m_init`` column.  The valuation date lies at the
    start of policy month ``duration_m_init() + 1``.
    """
    return int(model_point()["duration_m_init"])                     # noqa: F821


def duration_init():
    """The completed policy years at the valuation date, ``duration_m_init() // 12``.

    The formulas that count the elapsed duration in whole years read this cell; the months
    of a policy year begun at the valuation date are dropped by the integer division.  The
    frame itself opens in the month of the year begun (:func:`t_start`).
    """
    return duration_m_init() // 12                                   # noqa: F821


def is_new_business():
    """Whether the point is new business: ``duration_m_init() == 0``.

    No policy month has passed at the valuation date, so what falls due at conclusion, an
    acquisition expense, an initial commission, a single premium, falls in the frame; a
    point a few months in force, in its first policy year, is no new business.  The test a
    formula reads where it tested ``duration_init() == 0``.
    """
    return duration_m_init() == 0                                    # noqa: F821


def clock_offset_mth():
    """The months from issue to ``t = 0``: 0, ``t`` counts policy months from issue.

    The inception clock.  A product whose ``t`` counts months from the valuation date
    overrides it with the policy months completed there; every clock cell below reads it.
    """
    return 0


def k_start():
    """The first projected policy year, ``duration_init() - clock_offset_mth() // 12``.

    ``duration_init()`` on the inception clock, 0 where ``t = 0`` is the valuation date: the
    year the frame opens in, ``t_start() // 12``, also where the valuation date lies inside
    a policy year begun.
    """
    return duration_init() - clock_offset_mth() // 12                # noqa: F821


def t_start():
    """The first projected month, the valuation month, ``duration_m_init() - clock_offset_mth()``.

    The completed policy months at the valuation date less those completed at ``t = 0``:
    ``duration_m_init()`` on the inception clock, where ``t`` counts months from issue, and
    0 where ``t = 0`` is the valuation month.  A point whose ``duration_m_init`` is no
    multiple of 12 opens in the month of its policy year begun, ``duration_m_init() % 12``
    months after the anniversary; on a multiple of 12 the frame opens on the anniversary,
    ``12 x k_start()``.
    """
    return duration_m_init() - clock_offset_mth()                    # noqa: F821


def proj_year(t):
    """The 0-based projection year month t falls in, ``t // 12``."""
    return t // 12


def duration_mth(t):
    """The completed policy months at the start of month t, ``clock_offset_mth() + t``."""
    return clock_offset_mth() + t                                    # noqa: F821


def contract_date_offset_m():
    """The months from the technical start to the contract date, from the model point's
    ``contract_date_offset_m`` column; 0 = the two coincide.

    Above 0 the contract date lies after the technical start, which the policy months, the
    ages and the anniversaries count from (a technical start set back); below 0 before it.
    """
    return int(model_point()["contract_date_offset_m"])              # noqa: F821


def contract_duration_mth(t):
    """The months completed since the contract date at the start of month t,
    ``duration_mth(t) - contract_date_offset_m()``.

    The completed policy months less the months by which the contract date follows the
    technical start; negative in a month before the contract date.  The clock of a period
    that counts from the conclusion of the contract rather than from the technical start, a
    waiting period among them; on the neutral offset 0 it is ``duration_mth(t)``.
    """
    return duration_mth(t) - contract_date_offset_m()                # noqa: F821


def event_is_set(m):
    """Whether the event month ``m`` names an event: ``m >= 1``; 0 is *never*.

    ``m`` is the value of an event column of the group of the agreed future events
    (``pup_m``, ``topup_m``, ``change_m``, ...): the first policy month in which the new
    state holds, or the policy month in which the payment falls, counted from 1, 0 for no
    event.  Raises ``ValueError`` for a month below 0, which the schema refuses in every
    event column, so that a month a rule computes cannot pass as *never*.
    """
    if m < 0:
        raise ValueError(f"invalid event month {m}: counted from 1, 0 for never")
    return m > 0


def event_t(m):
    """The month of the frame of the event month ``m``: ``m - 1 - clock_offset_mth()``.

    The one place that translates an event month into the month ``t`` of the frame: policy
    month ``m`` starts when ``m - 1`` policy months are completed, so it is the month t
    with ``duration_mth(t) == m - 1``, on every clock (``t = m - 1`` on the inception
    clock, ``m - 1 - duration_m_init()`` where ``t = 0`` is the valuation month).  Below
    :func:`t_start` where the event lies in the past (:func:`event_is_past`), at or past
    :func:`proj_len` where it lies behind the frame.  Raises ``ValueError`` for 0, *never*,
    which has no month: a rule asks :func:`event_acts` first.
    """
    if not event_is_set(m):                                          # noqa: F821
        raise ValueError("event month 0 is never and has no month of the frame")
    return m - 1 - clock_offset_mth()                                # noqa: F821


def event_is_past(m):
    """Whether the event month ``m`` lies before the valuation date:
    ``1 <= m <= duration_m_init()``.

    The valuation date lies at the start of policy month ``duration_m_init() + 1``, so an
    event of a month up to ``duration_m_init()`` has taken place before it: it is past and
    without effect in the projection, the state it agreed being the state the model point
    states.  0, *never*, is not past.
    """
    return event_is_set(m) and m <= duration_m_init()                # noqa: F821


def event_acts(m):
    """Whether the event month ``m`` names an event that acts in the projection:
    ``m > duration_m_init()``, set and not past.

    Its month of the frame, :func:`event_t`, is then :func:`t_start` or later; it acts
    where it lies in the frame, before :func:`proj_len`.
    """
    return event_is_set(m) and not event_is_past(m)                  # noqa: F821


def event_in_effect(m, t):
    """Whether the state the event month ``m`` agrees holds in month t:
    ``event_acts(m)`` and ``t >= event_t(m)``.

    From the first month of the event on, to the end of the frame; never for 0 and never
    for a past event, whose state the model point states already.
    """
    return event_acts(m) and t >= event_t(m)                         # noqa: F821


def event_falls(m, t):
    """Whether the event month ``m`` falls in month t: ``event_acts(m)`` and
    ``t == event_t(m)``.

    The one month of a payment the event agrees (a *Zuzahlung*, a withdrawal, a transfer);
    never for 0 and never for a past event, which was paid before the valuation date.
    """
    return event_acts(m) and t == event_t(m)                         # noqa: F821


def event_value(constant, changes, t):
    """The value of a contract quantity in month t, ``constant`` changed by agreed events.

    ``changes`` is a tuple of pairs ``(m, value)``, an event month and the value the
    quantity has from that policy month on.  The value of the change in effect in month t
    (:func:`event_in_effect`) with the latest month, of the later pair where two name one
    month; ``constant``, the quantity of today, where none is in effect: before the first
    change, where ``changes`` is empty, for a month of 0 and for a past month, whose value
    the model point states already.  The one way a quantity of the contract changes from
    an event month on: ``sum_assured_mth``, ``prem_gross_level_pp_mth``, ``prem_freq_mth``
    and ``policy_term_m_mth`` read it with the changes of their hook.
    """
    value, month = constant, 0
    for m, new in changes:
        if event_in_effect(m, t) and m >= month:                     # noqa: F821
            value, month = new, m
    return value


def sum_increases():
    """The agreed increases of the sum insured, each a tranche of the cover of its own: pairs
    ``(m, share)``, the event month from which the increase is insured and its share of the
    sum of the base cover; ``()``, none.

    The hook of the increases.  Empty in the core; a product whose sum rises in tranches (a
    *Nachversicherung*, a guaranteed increase at an anniversary) returns its pairs in the
    order of their months, and a rule of an increase adds its pair from the columns of its
    event.  An increase is counted from conclusion: one of a month before the valuation date
    is insured as one in the frame (:func:`increase_held`), its waiting period running on
    its own clock (:func:`suicide_clock_mth`).
    """
    return ()


def increase_held(m, t):
    """Whether the increase of event month ``m`` is part of the cover in month t:
    ``event_is_set(m)`` and ``t >= event_t(m)``.

    From the first month of the increase on, an increase of a month before the valuation
    date included: unlike a change of :func:`event_value`, whose past value the model point
    states, an increase stays a tranche of its own, with its own waiting period.
    """
    return event_is_set(m) and t >= event_t(m)                       # noqa: F821


def sum_increase_factor(base, t):
    """The factor of the sum in month t: ``base``, the share of the base cover, plus the
    shares of the increases of :func:`sum_increases` held in month t (:func:`increase_held`),
    added in the order of the hook; ``base`` where none is held."""
    total = base
    for m, share in sum_increases():                                 # noqa: F821
        if increase_held(m, t):                                      # noqa: F821
            total = total + share
    return total


def increase_tranches(t):
    """The tranches of the increases held in month t, in the order of :func:`sum_increases`:
    pairs ``(clock, share)``, ``clock`` the completed policy months from which the waiting
    period of the tranche counts (:func:`suicide_clock_mth` of its month) and ``share`` its
    share of the sum of the base cover; ``()`` where none is held."""
    return tuple((suicide_clock_mth(m), share)                       # noqa: F821
                 for m, share in sum_increases()                     # noqa: F821
                 if increase_held(m, t))                             # noqa: F821


def suicide_clock_mth(m):
    """The completed policy months from which the waiting period of § 161 VVG of a cover
    counts, the cover insured from event month ``m``.

    The start of the month of the frame of ``m``, ``duration_mth(event_t(m))``, for an
    increase or a cover put in force again; for 0, the base cover, the contract date,
    ``contract_date_offset_m()`` months after the technical start, where
    :func:`contract_duration_mth` is 0.
    """
    if event_is_set(m):                                              # noqa: F821
        return duration_mth(event_t(m))                              # noqa: F821
    return contract_date_offset_m()                                  # noqa: F821


def suicide_window_m():
    """The waiting period of § 161 VVG in months, ``12 x param("suicide_years")``: the item of
    the core, which a tariff that agrees a longer period sets in its own file."""
    return 12 * param("suicide_years")                               # noqa: F821


def in_suicide_window(clock, t):
    """Whether month t lies in the waiting period of a cover whose clock starts at the
    completed policy months ``clock`` (:func:`suicide_clock_mth`):
    ``duration_mth(t) < clock + suicide_window_m()``, also in a month before the clock starts."""
    return duration_mth(t) < clock + suicide_window_m()              # noqa: F821


def duration(t):
    """The completed policy years at the start of month t, ``duration_mth(t) // 12``."""
    return duration_mth(t) // 12                                     # noqa: F821


def duration_y(k):
    """The completed policy years at the start of projection year k, ``duration(12 x k)``."""
    return duration(12 * k)                                          # noqa: F821


def policy_year(t):
    """The contractual 1-based policy year containing month t, ``duration(t) + 1``."""
    return duration(t) + 1                                           # noqa: F821


def policy_year_y(k):
    """The contractual 1-based policy year of projection year k, ``duration_y(k) + 1``."""
    return duration_y(k) + 1                                         # noqa: F821


def age_y(k):
    """The attained age at the start of projection year k, ``issue_age() + duration_y(k)``."""
    return issue_age() + duration_y(k)                               # noqa: F821


def age(t):
    """The attained age in month t, ``issue_age() + duration(t)``, stepping on the anniversary."""
    return issue_age() + duration(t)                                 # noqa: F821


def omega_age():
    """omega: the limiting age, the end age of the table of the main mortality role.

    The first age nobody reaches: the table's death rate is 1 at ``omega_age() - 1``, so a
    projection run to it ends with no survivors.  Read off the table factory,
    ``tables.end_age(mort_table_name())``; a product whose lifelong phase stands on the
    table of another role overrides it with that role's end age.
    """
    return tables.end_age(mort_table_name())                         # noqa: F821


def annuity_omega_age():
    """The limiting age of the annuitants, the end age of the table of the annuity role.

    ``tables.end_age(annuity_mort_table_name())``: the first age nobody in payment reaches,
    the *Rententafel*'s rate being 1 at ``annuity_omega_age() - 1``.  The table of the main
    role's end age, :func:`omega_age`, where the tariff leads no annuity role.  A product
    whose frame runs over the payout to the end of the annuitants' table reads it as its
    horizon.
    """
    return tables.end_age(annuity_mort_table_name())                 # noqa: F821


def birth_year():
    """The year of birth of the insured life, from the model point's ``birth_year`` column.

    The cohort a generational table is read at: ``mort_rate_table`` hands it to the table
    factory where the table of the main role is generational, and nothing reads it where
    that table is a period table.  A product with a second life overrides it.
    """
    return int(model_point()["birth_year"])                          # noqa: F821


def ret_age():
    """The attained age at *Rentenbeginn*, from the model point's ``ret_age`` column."""
    return int(model_point()["ret_age"])                             # noqa: F821


def k_conv():
    """T: the projection year in which *Rentenbeginn* falls, ``ret_age() - age(0)``.

    Negative for a model point that opens after *Rentenbeginn*, already in payment.
    """
    return ret_age() - age(0)                                        # noqa: F821


def t_conv():
    """The projection month of *Rentenbeginn*, ``12 x k_conv()``."""
    return 12 * k_conv()                                             # noqa: F821


def horizon_age():
    """The attained age at which the projection ends, ``issue_age() + policy_term()``."""
    return issue_age() + policy_term()                               # noqa: F821


def horizon_rest_mth():
    """The months of a policy year begun at which the frame ends: ``policy_term_m() % 12``.

    The policy term ends ``policy_term()`` whole years and these months after issue, so the
    frame runs that many months past the anniversary at ``horizon_age()``; 0 for a term of
    whole years.  A product whose horizon is an age, reached on a policy anniversary,
    overrides it with 0.
    """
    return policy_term_m() % 12                                      # noqa: F821


def proj_len():
    """The number of projected months, the frame's exclusive end.

    ``12 x (horizon_age() - issue_age()) + horizon_rest_mth() - clock_offset_mth()``: the
    months from issue to the horizon, the months of a policy year begun included, less
    those completed before ``t = 0``.
    """
    return (12 * (horizon_age() - issue_age()) + horizon_rest_mth()  # noqa: F821
            - clock_offset_mth())                                    # noqa: F821


def proj_len_y():
    """The number of projected years, ``proj_len() // 12``."""
    return proj_len() // 12                                          # noqa: F821


def calendar_year_y(k):
    """The calendar year of projection year k, ``issue_year() + duration_y(k)``."""
    return issue_year() + duration_y(k)                              # noqa: F821


def calendar_year(t):
    """The calendar year of month t, ``issue_year() + duration(t)``."""
    return issue_year() + duration(t)                                # noqa: F821


def is_anniv(t):
    """Whether month t is the **last** month of its policy year: ``duration_mth(t) % 12 == 11``.

    The month the annual machinery acts in, the month before the next anniversary.  A
    decrement that is a certainty rather than a rate (an annual rate of 1) cannot be spread
    geometrically over twelve months without emptying the cohort eleven months early, so the
    monthly rates place it here.  Read on the completed policy months, so it is the policy
    year's last month on every clock: ``t % 12 == 11`` where ``t = 0`` is an anniversary
    (the inception clock, a clock offset of whole years), and the month before the
    anniversary also where ``t = 0`` is a valuation month inside a policy year.
    """
    return duration_mth(t) % 12 == 11                                # noqa: F821


def mort_be_factor():
    """The step from the product's mortality table to the best estimate; 1, neutral.

    A product whose best estimate is a multiple of its table overrides it with its own
    value, a tariff parameter in its *param_tariff_type.csv*.
    """
    return 1.0


def mort_be_trend(t):
    """The best-estimate trend term on the table rate in month t; 1, neutral.

    A product whose best estimate improves otherwise than its table's own trend overrides it.
    """
    return 1.0


def mort_table_name():
    """The table of the main mortality role, the tariff's item ``mort_table``."""
    return param("mort_table")                                       # noqa: F821


def mort_table_access(sex_code):
    """The access of the main mortality role for the insured life of ``sex_code``:
    ``(table, age_shift, factor)``.

    The keyed access of the item ``mort_table``, ``table_access("mort_table", sex_code)``,
    the row of the product's ``param_table_keys.csv`` for the point's generation, the sex
    and the life's smoker status; where no row holds, the table of the item,
    :func:`mort_table_name`, at age shift 0 and factor 1, as on every shipped product.  The
    age shift by year of birth of the item, ``age_shift_at("mort_table", sex_code, 1)``, the
    row of the product's ``param_age_shift.csv`` for the insured's year of birth, is added
    to the access's shift; 0 without the file.
    """
    access = table_access("mort_table", sex_code)                    # noqa: F821
    if not access:
        access = (mort_table_name(), 0, 1.0)                         # noqa: F821
    table, age_shift, factor = access
    return (table, age_shift + age_shift_at("mort_table", sex_code, 1), factor)  # noqa: F821


def mort_rate_table_of(table, sex_code, x, age_shift, factor):
    """The rate of the factory's table ``table`` for ``sex_code`` at attained age x, read at
    the age ``x + age_shift`` and times ``factor``.

    ``tables.q`` at the table and the shifted age, with ``birth_year()`` where the table is
    generational and without a birth year where it is a period table, which refuses one:
    the one read of the table factory in the core.  The factor acts on a rate below 1 and
    the product is capped at 1; a table rate of 1 is a certainty and passes through as 1,
    whatever the factor.  At age shift 0 and factor 1 the rate is the table's.  A product
    with several roles or a select table reads ``tables.q`` in a cell of its own.

    Where the age shift is not 0 and the attained age or the shifted age reaches the last age
    of the table (``tables.end_age(table) - 1``), the rate is 1 without a read of the table,
    so that a shift never takes the age out of the table's ages and every cohort dies at the
    last age at the latest; at age shift 0 nothing changes.
    """
    if age_shift != 0:
        last_age = tables.end_age(table) - 1                         # noqa: F821
        if x >= last_age or x + age_shift >= last_age:
            return 1.0
    _law, trend_law, _names = tables.definition(table)               # noqa: F821
    q = tables.q(table, sex_code, x + age_shift,                     # noqa: F821
                 birth_year() if trend_law is not None else None)
    if q >= 1.0:
        return 1.0
    return min(1.0, factor * q)


def mort_rate_table(sex_code, x):
    """The rate of the main role's table for the insured life of ``sex_code`` at attained age x.

    ``mort_rate_table_of`` at the access :func:`mort_table_access` gives the life, the
    table of the item ``mort_table`` at age shift 0 and factor 1 where the product's
    ``param_table_keys.csv`` gives none: the base of the best estimate.
    """
    table, age_shift, factor = mort_table_access(sex_code)           # noqa: F821
    return mort_rate_table_of(table, sex_code, x, age_shift, factor)  # noqa: F821


def mort_rate_table_basis(sex_code, x, purpose):
    """The rate of the main role's table in the set of calculation bases of ``purpose``.

    Where the set of the purpose chooses a table (``param_basis.csv``), the rate of
    ``mort_table_basis(purpose)`` at age shift 0 and factor 1; else the rate of the access
    :func:`mort_table_access` gives the life, the table of the item ``mort_table`` where
    ``param_table_keys.csv`` gives none.  The loader refuses keyed rows of a choice a set
    holds.  The base of a first-order rate.
    """
    if "mort_table" in basis_set(purpose):                           # noqa: F821
        return mort_rate_table_of(mort_table_basis(purpose), sex_code, x,   # noqa: F821
                                  0, 1.0)
    table, age_shift, factor = mort_table_access(sex_code)           # noqa: F821
    return mort_rate_table_of(table, sex_code, x, age_shift, factor)  # noqa: F821


def mort_rate_at_age(x):
    """The table death rate at attained age x on the model point's own sex.

    The base of the best estimate, ``mort_rate_table(sex(), x)``.
    """
    return mort_rate_table(sex(), x)                                 # noqa: F821


def annuity_role_led():
    """Whether the tariff leads a table of its own for the annuitants, the optional choice
    item ``annuity_mort_table`` of its tariff-type or tariff file (``data.param_has``).

    Where it does not, the annuity role reads the table of the main role, ``mort_table``.
    """
    return data.param_has("annuity_mort_table")                      # noqa: F821


def annuity_mort_table_name():
    """The table of the annuity role (*Rententafel*): the tariff's item
    ``annuity_mort_table`` where it leads one (:func:`annuity_role_led`), else the
    table of the main role, :func:`mort_table_name`."""
    if annuity_role_led():                                     # noqa: F821
        return param("annuity_mort_table")                           # noqa: F821
    return mort_table_name()                                         # noqa: F821


def annuity_mort_access(sex_code):
    """The access of the annuity role for the insured life of ``sex_code``:
    ``(table, age_shift, factor)``.

    Where the tariff leads the item ``annuity_mort_table``, its keyed access,
    ``table_access("annuity_mort_table", sex_code)``, the row of the product's
    ``param_table_keys.csv`` for the point's generation, the sex and the smoker status,
    else the table of the item at age shift 0 and factor 1, the age shift by year of birth
    ``age_shift_at("annuity_mort_table", sex_code, 1)`` added to the shift, as the main
    role's :func:`mort_table_access` reads its own.  Where it leads none, the access of the
    main role, :func:`mort_table_access`, its shifts included.
    """
    if not annuity_role_led():                                 # noqa: F821
        return mort_table_access(sex_code)                           # noqa: F821
    access = table_access("annuity_mort_table", sex_code)            # noqa: F821
    if not access:
        access = (param("annuity_mort_table"), 0, 1.0)               # noqa: F821
    table, age_shift, factor = access
    return (table, age_shift + age_shift_at("annuity_mort_table", sex_code, 1),  # noqa: F821
            factor)


def annuity_mort_rate_table(sex_code, x):
    """The table rate of the annuity role for the insured life of ``sex_code`` at attained
    age x: ``mort_rate_table_of`` at :func:`annuity_mort_access`, the table read at the
    shifted age and the insured's year of birth where it is generational, times the
    access's factor, capped at 1."""
    table, age_shift, factor = annuity_mort_access(sex_code)         # noqa: F821
    return mort_rate_table_of(table, sex_code, x, age_shift, factor)  # noqa: F821


# --- the present value of an annuity on the bases of a purpose -------------------------

def annuity_mort_access_basis(sex_code, purpose):
    """The access of the annuity role in the set of calculation bases of ``purpose``:
    ``(table, age_shift, factor)``.

    Where the set of the purpose chooses a table of the role (``param_basis.csv``), that
    table at age shift 0 and factor 1: the item ``annuity_mort_table`` where the tariff leads
    it (:func:`annuity_role_led`), else ``mort_table``.  Else the role's keyed access,
    :func:`annuity_mort_access`, its age shifts included.  The table of the purpose
    ``annuity`` without a set of its own is the role's table.
    """
    values = basis_set(purpose)                                      # noqa: F821
    if annuity_role_led():                                           # noqa: F821
        if "annuity_mort_table" in values:
            return (param_basis(purpose, "annuity_mort_table"), 0, 1.0)  # noqa: F821
    elif "mort_table" in values:
        return (param_basis(purpose, "mort_table"), 0, 1.0)          # noqa: F821
    return annuity_mort_access(sex_code)                             # noqa: F821


def annuity_mort_rate_of(x, access_m, access_f):
    """The annual first-order death rate of the annuity at attained age x, on the accesses
    ``access_m`` and ``access_f``, each ``(table, age_shift, factor)``, of the two sexes.

    The unisex blend of the two rates, ``unisex_blend``, where :func:`mort_tariff_unisex` is
    1, and the rate of the insured's own sex, :func:`sex`, where it is 0; each rate is
    ``mort_rate_table_of`` at its access, at the insured's year of birth where the table is
    generational.  Where both rates are 1 the blend is 1, a certainty and no rate.
    """
    table, age_shift, factor = access_m
    q_m = mort_rate_table_of(table, "M", x, age_shift, factor)       # noqa: F821
    table, age_shift, factor = access_f
    q_f = mort_rate_table_of(table, "F", x, age_shift, factor)       # noqa: F821
    if not mort_tariff_unisex():                                     # noqa: F821
        return q_m if sex() == "M" else q_f                          # noqa: F821
    if q_m >= 1.0 and q_f >= 1.0:
        return 1.0
    return unisex_blend(q_m, q_f)                                    # noqa: F821


def annuity_mort_rate_mth_of(m, access_m, access_f):
    """The monthly death rate of the annuity in the policy month that starts after ``m``
    completed policy months, on the scale of :func:`duration_mth`.

    The geometric twelfth ``1 - (1 - q)^(1/12)`` of the annual rate
    :func:`annuity_mort_rate_of` at the attained age ``issue_age() + m // 12``, as
    :func:`mort_rate_mth` takes it of the projection's rate; a rate of 1 is placed in the
    last month of the policy year, ``m % 12 == 11``, and is 0 in the eleven before it.
    """
    q = annuity_mort_rate_of(issue_age() + m // 12, access_m, access_f)  # noqa: F821
    if q >= 1.0:
        return 1.0 if m % 12 == 11 else 0.0
    return 1.0 - (1.0 - q) ** (1.0 / 12.0)


def annuity_pv_of(start_m, cycle, timing, guarantee_m, term_m, esc_rate, rate, access_m,
                  access_f):
    """The present value at its start of an annuity of 1 euro a year (*Rentenbarwert*).

    The annuity starts after ``start_m`` completed policy months, on the scale of
    :func:`duration_mth`, and is paid in instalments of ``cycle / 12`` euros every ``cycle``
    months (12, 6, 3 or 1, a divisor of 12), ``timing`` ``advance`` at the start of each
    cycle or ``arrears`` at its end.  The instalment ``k`` falls in the month ``k cycle``
    from the start (``advance``) or ``k cycle + cycle - 1`` (``arrears``), the pay month of
    :func:`is_annuity_pay_month`; it is paid only before ``term_m`` months where
    ``term_m`` is above 0 (*Zeitrente*), and rises by ``esc_rate`` at each anniversary of the
    start, ``(1 + esc_rate) ** (k cycle // 12)``.  It is discounted at ``rate`` a year on the
    month grid, ``(1 + rate) ** (-n / 12)`` for the payment at ``n`` months, ``k cycle`` in
    advance and ``(k + 1) cycle`` in arrears, and weighted by the probability that the
    annuitant lives at ``n``: the product of ``1 - q`` over the months from the start, the
    monthly rates :func:`annuity_mort_rate_mth_of` on the accesses ``access_m`` and
    ``access_f``.  An instalment whose pay month lies inside the first ``guarantee_m``
    months (*Rentengarantiezeit*) is certain, weighted by 1.  The sum ends with the term,
    or where nobody lives any more outside the guarantee.  Raises ``ValueError`` for a
    cycle that does not divide 12 and for another timing.
    """
    if cycle < 1 or 12 % cycle != 0:
        raise ValueError("invalid annuity cycle " + str(cycle))
    if timing != "advance" and timing != "arrears":
        raise ValueError("invalid annuity_timing " + str(timing))
    total, alive, months, k = 0.0, 1.0, 0, 0
    while True:
        pay_m = k * cycle if timing == "advance" else k * cycle + cycle - 1
        if term_m > 0 and pay_m >= term_m:
            break
        at = k * cycle if timing == "advance" else (k + 1) * cycle
        while months < at and alive > 0.0:
            alive *= 1.0 - annuity_mort_rate_mth_of(                 # noqa: F821
                start_m + months, access_m, access_f)
            months += 1
        if pay_m < guarantee_m:
            weight = 1.0
        elif alive > 0.0:
            weight = alive
        else:
            break
        total += (cycle / 12.0 * (1.0 + esc_rate) ** (k * cycle // 12)
                  * (1.0 + rate) ** (-at / 12.0) * weight)
        k += 1
    return total


def annuity_pv(start_m, purpose):
    """The *Rentenbarwert* at ``start_m`` of the point's annuity of 1 euro a year on the
    interest and the table of ``purpose``.

    :func:`annuity_pv_of` at the point's rhythm (:func:`annuity_cycle`,
    :func:`annuity_timing`), its *Rentengarantiezeit* :func:`guarantee_period_m`, its term
    :func:`annuity_term_m` and its escalation :func:`annuity_esc_rate`, at the interest
    ``int_rate(purpose)`` and on the annuity role's accesses of the purpose,
    :func:`annuity_mort_access_basis`.  On the purpose ``annuity`` without a set of its own
    the bases of the contract: the point's *Rechnungszins* and the table of the annuity role.
    """
    return annuity_pv_of(start_m, annuity_cycle(), annuity_timing(),  # noqa: F821
                         guarantee_period_m(), annuity_term_m(),     # noqa: F821
                         annuity_esc_rate(), int_rate(purpose),      # noqa: F821
                         annuity_mort_access_basis("M", purpose),    # noqa: F821
                         annuity_mort_access_basis("F", purpose))    # noqa: F821


# --- the interest stair of the tariff -------------------------------------------------------

def int_step_id():
    """The key of the tariff's interest stair, from the model point's ``int_step_id`` column,
    as text: ``none``, the neutral key, for the *Rechnungszins* throughout, or a key of a row
    of the product's ``int_step_table.csv``.  The read cell of the column; a rule reads
    :func:`int_step`, never the column."""
    return str(model_point()["int_step_id"])                         # noqa: F821


def int_step():
    """The point's interest stair, ``(step_m, step_rate)``: an interest of its own,
    ``step_rate`` a year, for the first ``step_m`` months from *Rentenbeginn*, the
    *Rechnungszins* of the purpose after them.

    The row of :func:`int_step_id` in the product's ``int_step_table.csv``
    (``data.int_step_table()``); ``(0, 0.0)``, no stair, for the neutral key ``none``.
    Raises ``ValueError`` for another key the table has no row for.
    """
    key = int_step_id()
    if key == "none":
        return (0, 0.0)
    steps = data.int_step_table()                                    # noqa: F821
    if key not in steps:
        raise ValueError("int_step_table.csv has no row for the int_step_id " + key)
    return steps[key]


def int_step_m():
    """The months of the first phase of the interest stair from *Rentenbeginn*,
    :func:`int_step`; 0 without a stair."""
    return int_step()[0]


def int_step_rate():
    """The interest a year in the first phase of the interest stair, :func:`int_step`; 0.0
    without a stair, where no formula reads it."""
    return int_step()[1]


def int_step_disc(n, rate):
    """The discount of a payment ``n`` months after *Rentenbeginn* to *Rentenbeginn* on the
    interest stair: the first :func:`int_step_m` months at :func:`int_step_rate`, the months
    after them at ``rate``, the *Rechnungszins* of the purpose.

    ``(1 + int_step_rate()) ** (-m / 12) x (1 + rate) ** (-(n - m) / 12)``, ``m`` the months
    of ``n`` inside the first phase; without a stair ``(1 + rate) ** (-n / 12)``, the
    discount of :func:`annuity_pv_of`.
    """
    first = min(n, int_step_m())
    if first <= 0:
        return (1.0 + rate) ** (-n / 12.0)
    return ((1.0 + int_step_rate()) ** (-first / 12.0)
            * (1.0 + rate) ** (-(n - first) / 12.0))


def int_step_disc_at(n, start_m, rate):
    """The discount of a payment after ``n`` completed policy months to the conclusion, on
    the interest stair of an annuity that starts after ``start_m`` months: ``rate`` up to the
    start, :func:`int_step_disc` from it.  Read where a point has a stair; a formula without
    one keeps its own discount at ``rate``."""
    before = min(n, start_m)
    return (1.0 + rate) ** (-before / 12.0) * int_step_disc(n - before, rate)


def annuity_pv_step_of(start_m, cycle, timing, guarantee_m, term_m, esc_rate, rate, access_m,
                       access_f):
    """The *Rentenbarwert* of :func:`annuity_pv_of` on the point's interest stair.

    Without a stair (:func:`int_step_m` 0) :func:`annuity_pv_of` itself, the constant rate the
    neutral branch: a product of monthly factors is not the power bit for bit.  With one, the
    same sum, each instalment discounted to the start by :func:`int_step_disc` at its month,
    the first ``int_step_m()`` months at the stair's interest and the months after them at
    ``rate``.
    """
    if int_step_m() <= 0:
        return annuity_pv_of(start_m, cycle, timing, guarantee_m, term_m,  # noqa: F821
                             esc_rate, rate, access_m, access_f)
    if cycle < 1 or 12 % cycle != 0:
        raise ValueError("invalid annuity cycle " + str(cycle))
    if timing != "advance" and timing != "arrears":
        raise ValueError("invalid annuity_timing " + str(timing))
    total, alive, months, k = 0.0, 1.0, 0, 0
    while True:
        pay_m = k * cycle if timing == "advance" else k * cycle + cycle - 1
        if term_m > 0 and pay_m >= term_m:
            break
        at = k * cycle if timing == "advance" else (k + 1) * cycle
        while months < at and alive > 0.0:
            alive *= 1.0 - annuity_mort_rate_mth_of(                 # noqa: F821
                start_m + months, access_m, access_f)
            months += 1
        if pay_m < guarantee_m:
            weight = 1.0
        elif alive > 0.0:
            weight = alive
        else:
            break
        total += (cycle / 12.0 * (1.0 + esc_rate) ** (k * cycle // 12)
                  * int_step_disc(at, rate) * weight)
        k += 1
    return total


# --- the Rentenfaktor ---------------------------------------------------------------------

def rf_int():
    """The interest of the guaranteed *Rentenfaktor*, a rate a year; 0 = the interest of the
    purpose ``annuity``.

    From the model point's ``rf_int`` column; :func:`rf_guar` reads it where the point
    states no factor of its own.
    """
    return float(model_point()["rf_int"])                            # noqa: F821


def rf_form():
    """How the guaranteed and the current *Rentenfaktor* combine, from the model point's
    ``rf_form`` column, as text: a value of the list ``rf_form``.

    :func:`rf_applied` reads ``guar_max``, ``guar_only`` and ``current_only`` and raises for
    every other value; the read cell itself refuses none.
    """
    return str(model_point()["rf_form"])                             # noqa: F821


def param_at(item, generation):
    """The parameter ``item`` for the point's tariff and the generation ``generation``.

    :func:`param` at another generation than the point's: of the rows the product's
    ``param_keyed.csv`` holds for the item, the row of the pair (``tariff_id()``,
    ``generation``) first, then the row of the tariff for every generation, then the row of
    the generation for every tariff, else ``data.param(item)``.  The read of a value of the
    generation whose bases a formula takes, the current *Rentenfaktor*'s; called with the
    item's name as a string literal, ``param_at("<item>", ...)``, so that the usage scan
    finds it.
    """
    keyed = data.param_keyed().get(item)                             # noqa: F821
    if keyed is None:
        return data.param(item)                                      # noqa: F821
    for key in ((tariff_id(), generation), (tariff_id(), "-"), ("-", generation)):  # noqa: F821
        if key in keyed:
            return keyed[key]
    return data.param(item)                                          # noqa: F821


def table_access_at(item, generation, sex_code, smoker_code):
    """The keyed access of the table choice ``item`` for a life of the generation
    ``generation``, of ``sex_code`` and ``smoker_code``: ``(table, age_shift, factor)``, or
    ``()``.

    :func:`table_access_of` at another generation than the point's: the row of the
    product's ``param_table_keys.csv`` whose keys hold for the three and that names the most
    of them, ``()`` where none holds.  Called with the item's name as a string literal,
    ``table_access_at("<item>", ...)``, so that the usage scan finds it.
    """
    rows = data.param_table_keys().get(item)                         # noqa: F821
    if rows is None:
        return ()
    life = (generation, sex_code, smoker_code)
    found, named = (), -1
    for key, access in rows.items():
        if all(k in ("-", v) for k, v in zip(key, life)):
            count = sum(k != "-" for k in key)
            if count > named:
                found, named = access, count
    return found


def annuity_mort_access_gen(sex_code, generation):
    """The access of the annuity role for the insured life of ``sex_code`` on the bases of
    the generation ``generation``: ``(table, age_shift, factor)``.

    As :func:`annuity_mort_access` with the generation in place of the point's: the keyed
    access ``table_access_at`` of the role's item (``annuity_mort_table`` where the tariff
    leads it, else ``mort_table``) at the generation, the insured's sex and smoker status,
    else the item's table of the generation, ``param_at``, at age shift 0 and factor 1; the
    age shift by year of birth of the generation, ``age_shift_of`` at the insured's
    :func:`birth_year`, added to the shift.  At the point's own generation it is the role's
    access of the point but where a product reads the main role in an access of its own.
    """
    if annuity_role_led():                                           # noqa: F821
        access = table_access_at("annuity_mort_table", generation, sex_code,  # noqa: F821
                                 smoker_key())                       # noqa: F821
        if not access:
            access = (param_at("annuity_mort_table", generation), 0, 1.0)  # noqa: F821
        table, age_shift, factor = access
        return (table, age_shift + age_shift_of("annuity_mort_table", generation,  # noqa: F821
                                                sex_code, birth_year()), factor)  # noqa: F821
    access = table_access_at("mort_table", generation, sex_code, smoker_key())  # noqa: F821
    if not access:
        access = (param_at("mort_table", generation), 0, 1.0)        # noqa: F821
    table, age_shift, factor = access
    return (table, age_shift + age_shift_of("mort_table", generation, sex_code,  # noqa: F821
                                            birth_year()), factor)   # noqa: F821


def rf_start_mth():
    """The completed policy months at *Rentenbeginn*, the start the *Rentenfaktor* values the
    annuity at: :func:`annuity_start_mth`.  Raises ``ValueError`` where the point has none
    (:func:`has_annuity_start`)."""
    if not has_annuity_start():                                      # noqa: F821
        raise ValueError("the point has no Rentenbeginn for a Rentenfaktor")
    return annuity_start_mth()                                       # noqa: F821


def rf_calendar_year():
    """The calendar year of *Rentenbeginn*, ``issue_year() + rf_start_mth() // 12``, the year
    of the policy year it falls in, as :func:`calendar_year` counts a month."""
    return issue_year() + rf_start_mth() // 12                       # noqa: F821


def rf_generation():
    """The tariff generation whose bases the current *Rentenfaktor* takes.

    Of the windows of issue years of the product's ``generation_table.csv``
    (``data.generation_windows()``), the generation whose window holds the calendar year of
    *Rentenbeginn* (:func:`rf_calendar_year`): of the windows that open at or before the
    year, the one that opens last, so that behind the last window the last generation holds
    and in a gap between two windows the earlier one; before the first window the first
    generation.  The point's :func:`tariff_generation` where the product has no such table,
    the year unread.
    """
    windows = data.generation_windows()                              # noqa: F821
    if not windows:
        return tariff_generation()                                   # noqa: F821
    year = rf_calendar_year()                                        # noqa: F821
    found, first = None, None
    for window in windows:
        if first is None or window[1] < first[1]:
            first = window
        if window[1] <= year and (found is None or window[1] > found[1]):
            found = window
    if found is None:
        return first[0]
    return found[0]


def generation_rate(generation):
    """The *Rechnungszins* of the tariff generation ``generation``, the column
    ``rechnungszins`` of its row in the product's ``generation_table.csv``; ``ValueError``
    for a generation the table has no row for."""
    for name, _first, _last, rate in data.generation_windows():      # noqa: F821
        if name == generation:
            return rate
    raise ValueError("generation_table.csv has no row for the generation " + str(generation))


def rf_curr_rate():
    """The interest of the current *Rentenfaktor*: the *Rechnungszins* of the generation
    :func:`rf_generation`, :func:`generation_rate`, where the product has a
    ``generation_table.csv``, else ``int_rate("annuity")``."""
    if not data.generation_windows():                                # noqa: F821
        return int_rate("annuity")                                   # noqa: F821
    return generation_rate(rf_generation())                          # noqa: F821


def rf_guar():
    """The guaranteed *Rentenfaktor*, euros of monthly annuity per 10 000 euros of capital.

    The point's :func:`rf_guar_pp` where it is above 0; on its neutral value 0 the factor of
    the bases of the contract, ``10000 / (12 a)``, ``a`` the present value
    :func:`annuity_pv_of` of the point's annuity of 1 euro a year at *Rentenbeginn*,
    :func:`rf_start_mth`, at the interest :func:`rf_int` where it is above 0, else
    ``int_rate("annuity")``, and on the annuity role's accesses of the purpose ``annuity``,
    :func:`annuity_mort_access_basis`.
    """
    stated = rf_guar_pp()                                            # noqa: F821
    if stated > 0.0:
        return stated
    rate = rf_int()                                                  # noqa: F821
    if rate <= 0.0:
        rate = int_rate("annuity")                                   # noqa: F821
    value = annuity_pv_of(rf_start_mth(), annuity_cycle(), annuity_timing(),  # noqa: F821
                          guarantee_period_m(), annuity_term_m(),    # noqa: F821
                          annuity_esc_rate(), rate,                  # noqa: F821
                          annuity_mort_access_basis("M", "annuity"),  # noqa: F821
                          annuity_mort_access_basis("F", "annuity"))  # noqa: F821
    return 10000.0 / (12.0 * value)


def rf_curr():
    """The current *Rentenfaktor*, euros of monthly annuity per 10 000 euros of capital, on
    the bases of the generation :func:`rf_generation`.

    ``10000 / (12 a)``, ``a`` the present value :func:`annuity_pv_of` of the point's annuity
    of 1 euro a year at *Rentenbeginn*, :func:`rf_start_mth`, at the interest
    :func:`rf_curr_rate` and on the annuity role's accesses of the generation,
    :func:`annuity_mort_access_gen`.
    """
    generation = rf_generation()                                     # noqa: F821
    value = annuity_pv_of(rf_start_mth(), annuity_cycle(), annuity_timing(),  # noqa: F821
                          guarantee_period_m(), annuity_term_m(),    # noqa: F821
                          annuity_esc_rate(), rf_curr_rate(),        # noqa: F821
                          annuity_mort_access_gen("M", generation),  # noqa: F821
                          annuity_mort_access_gen("F", generation))  # noqa: F821
    return 10000.0 / (12.0 * value)


def rf_applied():
    """The *Rentenfaktor* applied, by :func:`rf_form`: ``guar_max`` the greater of the
    guaranteed :func:`rf_guar` and the current :func:`rf_curr`, ``guar_only`` the
    guaranteed, ``current_only`` the current.  Every other value of the list raises
    ``ValueError`` naming it: its rule is not built."""
    form = rf_form()                                                 # noqa: F821
    if form == "guar_only":
        return rf_guar()                                             # noqa: F821
    if form == "current_only":
        return rf_curr()                                             # noqa: F821
    if form == "guar_max":
        return max(rf_guar(), rf_curr())                             # noqa: F821
    raise ValueError("rf_form " + form + " is not modelled in the core's Rentenfaktor")


def rf_annuity_mth_pp(capital):
    """The monthly annuity per policy at *Rentenbeginn* that the capital ``capital`` buys, in
    euros: ``capital x annuitised_share() x rf_applied() / 10000``."""
    return capital * annuitised_share() * rf_applied() / 10000.0     # noqa: F821


def mort_rate_base(t):
    """The annual table death rate in month t before the best-estimate factor.

    ``mort_rate_at_age(age(t))``: the table rate at the attained age.  Flat across a policy
    year, the attained age stepping on the anniversary.
    """
    return mort_rate_at_age(age(t))                                  # noqa: F821


def mort_rate(t):
    """q(t): the best-estimate **annual** death rate of the policy year containing month t.

    ``min(1, mort_rate_base(t) x mort_be_factor() x mort_be_trend(t))``: the table rate
    stepped to the best estimate, capped at 1.  A table rate of 1 is a certainty and passes
    through as 1, whatever the factor and the trend term: nobody survives the table's
    closing age.  The annual rate, flat across a policy year; ``mort_rate_mth`` is the
    monthly rate the recursion applies.
    """
    q = mort_rate_base(t)                                            # noqa: F821
    if q >= 1.0:
        return 1.0
    return min(1.0, q * mort_be_factor() * mort_be_trend(t))         # noqa: F821


def mort_rate_mth(t):
    """The **monthly** death rate applied in month t, the geometric twelfth of ``mort_rate(t)``.

    ``1 - (1 - q)^(1/12)``, so the twelve months of a policy year compound back to the
    annual rate exactly.  A rate of 1 is a certainty, not a rate: it is not twelfth-rooted
    but placed in the anniversary month, 1 where ``is_anniv(t)`` and 0 in the eleven months
    before it.
    """
    q = mort_rate(t)                                                 # noqa: F821
    if q >= 1.0:
        return 1.0 if is_anniv(t) else 0.0                           # noqa: F821
    return 1.0 - (1.0 - q) ** (1.0 / 12.0)


def lives():
    """The number of insured lives, 1 or 2, from the model point's ``lives`` column.

    2 for a contract on two lives (*verbundene Leben*), whose second life the columns ending
    in 2 describe and ``joint_form()`` joins with the first.  Where it is 1 the cells of the
    two lives (``prob_both_alive`` and the others) give the first life's values and read no
    cell of the second life.
    """
    return int(model_point()["lives"])                               # noqa: F821


def joint_form():
    """How two lives are joined, from the model point's ``joint_form`` column, as text.

    ``first``, the benefit falls on the first death; ``last``, on the second death;
    ``survivor``, it passes to the survivor.  Of meaning only where ``lives()`` is 2; no
    cell of the core reads it.
    """
    return str(model_point()["joint_form"])                          # noqa: F821


def issue_age2():
    """The age of the second life at issue, from the model point's ``issue_age2`` column.

    Of meaning only where ``lives()`` is 2; read by the second life's cells alone.
    """
    return int(model_point()["issue_age2"])                          # noqa: F821


def birth_year2():
    """The year of birth of the second life, from the model point's ``birth_year2`` column.

    The cohort a generational table is read at for the second life, as ``birth_year()`` is
    for the first; not evaluated where the table is a period table.
    """
    return int(model_point()["birth_year2"])                         # noqa: F821


def sex2():
    """The sex of the second life, ``M`` or ``F``, from the model point's ``sex2`` column."""
    v = model_point()["sex2"]                                        # noqa: F821
    if v not in ("M", "F"):
        raise ValueError("invalid sex2")
    return v


def smoker_key2():
    """The smoker status of the second life as a key of a table access, as text.

    The model point's ``smoker2``, any value of the list ``smoker`` of the schema, ``-``
    where the tariff does not ask, as :func:`smoker_key` is the first life's.
    """
    return str(model_point()["smoker2"])                             # noqa: F821


def life2_alive_init():
    """1 where the second life is alive at the valuation date, 0 where it has died.

    From the model point's ``life2_alive_init`` column.  The first life's is
    :func:`life1_alive_init`.
    """
    return int(model_point()["life2_alive_init"])                    # noqa: F821


def life1_alive_init():
    """1 where the first life, the insured whose point it is, is alive at the valuation date,
    0 where it has died.

    0 on a point whose survivor's annuity is in payment at the valuation date
    (:func:`claim_status` ``survivor_annuity``), whose annuitant has died; 1 in every other
    state.  No column states it: the state of the payout does.  :func:`prob_alive1` opens
    at it.
    """
    if claim_status() == "survivor_annuity":                         # noqa: F821
        return 0
    return 1


def age2(t):
    """The attained age of the second life in month t, ``issue_age2() + duration(t)``.

    Steps on the policy anniversary, like :func:`age`.
    """
    return issue_age2() + duration(t)                                # noqa: F821


def mort_table_access2(sex_code):
    """The access of the main mortality role for the second life of ``sex_code``:
    ``(table, age_shift, factor)``.

    The keyed access of the item ``mort_table`` at the second life's smoker status,
    ``table_access_of("mort_table", sex_code, smoker_key2())``, the row of the product's
    ``param_table_keys.csv`` for the point's generation, the sex and that status; where no
    row holds, the table of the item, :func:`mort_table_name`, at age shift 0 and factor 1.
    The age shift by year of birth of the second life,
    ``age_shift_at("mort_table", sex_code, 2)``, is added to the access's shift.
    """
    access = table_access_of("mort_table", sex_code, smoker_key2())  # noqa: F821
    if not access:
        access = (mort_table_name(), 0, 1.0)                         # noqa: F821
    table, age_shift, factor = access
    return (table, age_shift + age_shift_at("mort_table", sex_code, 2), factor)  # noqa: F821


def mort_rate_table_of2(table, sex_code, x, age_shift, factor):
    """The rate of the factory's table ``table`` for the second life of ``sex_code`` at
    attained age x, read at the age ``x + age_shift`` and times ``factor``.

    :func:`mort_rate_table_of` on the second life's cohort: ``tables.q`` at the table and
    the shifted age, with ``birth_year2()`` where the table is generational and without a
    birth year where it is a period table; the factor acts on a rate below 1 and the
    product is capped at 1, a table rate of 1 passing through as 1.  The rate is 1 at a
    shift other than 0 from the table's last age on, as in :func:`mort_rate_table_of`.
    """
    if age_shift != 0:
        last_age = tables.end_age(table) - 1                         # noqa: F821
        if x >= last_age or x + age_shift >= last_age:
            return 1.0
    _law, trend_law, _names = tables.definition(table)               # noqa: F821
    q = tables.q(table, sex_code, x + age_shift,                     # noqa: F821
                 birth_year2() if trend_law is not None else None)
    if q >= 1.0:
        return 1.0
    return min(1.0, factor * q)


def mort_rate_table2(sex_code, x):
    """The rate of the main role's table for the second life of ``sex_code`` at attained age x.

    ``mort_rate_table_of2`` at the access :func:`mort_table_access2` gives the second life.
    """
    table, age_shift, factor = mort_table_access2(sex_code)          # noqa: F821
    return mort_rate_table_of2(table, sex_code, x, age_shift, factor)  # noqa: F821


def mort_rate_at_age2(x):
    """The table death rate of the second life at attained age x on its own sex,
    ``mort_rate_table2(sex2(), x)``."""
    return mort_rate_table2(sex2(), x)                               # noqa: F821


def mort_rate_base2(t):
    """The annual table death rate of the second life in month t before the best-estimate
    factor, ``mort_rate_at_age2(age2(t))``."""
    return mort_rate_at_age2(age2(t))                                # noqa: F821


def mort_be_trend2(t):
    """The best-estimate trend term on the second life's table rate in month t; 1, neutral.

    The second life's :func:`mort_be_trend`: a product whose best estimate improves
    otherwise than its table's own trend overrides it.
    """
    return 1.0


def mort_rate2(t):
    """The best-estimate **annual** death rate of the second life in month t.

    ``min(1, mort_rate_base2(t) x mort_be_factor() x mort_be_trend2(t))``, as
    :func:`mort_rate` is the first life's: the tariff's step to the best estimate on the
    second life's table rate, capped at 1, and 1 where the table rate is 1.
    """
    q = mort_rate_base2(t)                                           # noqa: F821
    if q >= 1.0:
        return 1.0
    return min(1.0, q * mort_be_factor() * mort_be_trend2(t))        # noqa: F821


def mort_rate_mth2(t):
    """The **monthly** death rate of the second life in month t, the geometric twelfth of
    ``mort_rate2(t)``.

    ``1 - (1 - q)^(1/12)``, as :func:`mort_rate_mth`; an annual rate of 1 falls whole in the
    last month of the policy year, 1 where ``is_anniv(t)`` and 0 before it.
    """
    q = mort_rate2(t)                                                # noqa: F821
    if q >= 1.0:
        return 1.0 if is_anniv(t) else 0.0                           # noqa: F821
    return 1.0 - (1.0 - q) ** (1.0 / 12.0)


def prob_alive1(t):
    """The probability that the first life is alive at the **start** of month t.

    :func:`life1_alive_init` at ``t_start()``, then ``prob_alive1(t - 1) x (1 -
    mort_rate_mth(t - 1))`` on the first life's monthly death rate; 0 outside ``t_start() ..
    proj_len()``, and 0 without reading the rate once it is 0.  Mortality alone: a lapse
    ends the contract, not the life.
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if t == t_start():                                               # noqa: F821
        return float(life1_alive_init())
    p = prob_alive1(t - 1)
    if p == 0.0:
        return 0.0
    return p * (1.0 - mort_rate_mth(t - 1))                          # noqa: F821


def prob_alive2(t):
    """The probability that the second life is alive at the **start** of month t.

    ``life2_alive_init()`` at ``t_start()``, then ``prob_alive2(t - 1) x (1 -
    mort_rate_mth2(t - 1))`` on the second life's monthly death rate; 0 outside ``t_start()
    .. proj_len()``, and 0 without reading the rate once it is 0, so that a second life
    dead at the valuation date reads no rate.  Read where ``lives()`` is 2 alone.
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if t == t_start():                                               # noqa: F821
        return float(life2_alive_init())                             # noqa: F821
    p = prob_alive2(t - 1)
    if p == 0.0:
        return 0.0
    return p * (1.0 - mort_rate_mth2(t - 1))                         # noqa: F821


def prob_both_alive(t):
    """The probability that every insured life is alive at the start of month t.

    For two lives the product of the two, ``prob_alive1(t) x prob_alive2(t)``, the lives
    dying independently of one another; for one life ``prob_alive1(t)``.  The state before
    the first death.
    """
    if lives() == 1:                                                 # noqa: F821
        return prob_alive1(t)                                        # noqa: F821
    return prob_alive1(t) * prob_alive2(t)                           # noqa: F821


def prob_only1_alive(t):
    """The probability that the first life is alive and the second has died, at the start
    of month t: ``prob_alive1(t) x (1 - prob_alive2(t))``; 0 for one life, which has no
    second life to survive."""
    if lives() == 1:                                                 # noqa: F821
        return 0.0
    return prob_alive1(t) * (1.0 - prob_alive2(t))                   # noqa: F821


def prob_only2_alive(t):
    """The probability that the second life is alive and the first has died, at the start
    of month t: ``prob_alive2(t) x (1 - prob_alive1(t))``; 0 for one life."""
    if lives() == 1:                                                 # noqa: F821
        return 0.0
    return prob_alive2(t) * (1.0 - prob_alive1(t))                   # noqa: F821


def prob_any_alive(t):
    """The probability that at least one insured life is alive at the start of month t.

    ``prob_both_alive(t) + prob_only1_alive(t) + prob_only2_alive(t)``, in that order: the
    state before the second death; ``prob_alive1(t)`` for one life, ``x + 0.0`` being exact.
    """
    return prob_both_alive(t) + prob_only1_alive(t) + prob_only2_alive(t)   # noqa: F821


def prob_first_death(t):
    """The probability that the first death of the insured lives falls in month t.

    The lives being both alive at the start of the month, one of them or both die in it:
    ``prob_both_alive(t) x (q1 + q2 - q1 q2)`` of the monthly rates ``q1 =
    mort_rate_mth(t)`` and ``q2 = mort_rate_mth2(t)``; for one life its death,
    ``prob_alive1(t) x mort_rate_mth(t)``.  0 without reading a rate where the state is 0:
    where the first death lies before the month, also for a second life dead at the
    valuation date, and outside the frame.
    """
    if lives() == 1:                                                 # noqa: F821
        return prob_second_death(t)                                  # noqa: F821
    p = prob_both_alive(t)                                           # noqa: F821
    if p == 0.0:
        return 0.0
    q1 = mort_rate_mth(t)                                            # noqa: F821
    q2 = mort_rate_mth2(t)                                           # noqa: F821
    return p * (q1 + q2 - q1 * q2)


def prob_second_death(t):
    """The probability that the second death of the insured lives falls in month t, the
    death after which no insured life is alive.

    Both alive at the start of the month and both dying in it, or one alive and that one
    dying: ``prob_both_alive(t) x q1 q2 + prob_only1_alive(t) x q1 + prob_only2_alive(t) x
    q2``, in that order, of the monthly rates ``q1 = mort_rate_mth(t)`` and ``q2 =
    mort_rate_mth2(t)``; a rate is read only where its state is above 0.  For one life the
    first death is the second, ``prob_alive1(t) x mort_rate_mth(t)``, and 0 without reading
    the rate where the life has died.
    """
    if lives() == 1:                                                 # noqa: F821
        p = prob_alive1(t)                                           # noqa: F821
        if p == 0.0:
            return 0.0
        return p * mort_rate_mth(t)                                  # noqa: F821
    both = prob_both_alive(t)                                        # noqa: F821
    only1 = prob_only1_alive(t)                                      # noqa: F821
    only2 = prob_only2_alive(t)                                      # noqa: F821
    q1 = mort_rate_mth(t) if both > 0.0 or only1 > 0.0 else 0.0      # noqa: F821
    q2 = mort_rate_mth2(t) if both > 0.0 or only2 > 0.0 else 0.0     # noqa: F821
    return both * q1 * q2 + only1 * q1 + only2 * q2


def risk_rider_sum():
    """The sum insured of a term rider (*Risikozusatzversicherung*) on the contract, in euros.

    From the model point's ``risk_rider_sum`` column, 0 for none; above 0 the contract
    insures the rider ``risk`` (:func:`rider_agreed`).
    """
    return float(model_point()["risk_rider_sum"])                    # noqa: F821


def accident_rider_sum():
    """The additional sum on accidental death (*Unfallzusatzversicherung*), in euros.

    From the model point's ``accident_rider_sum`` column, 0 for none; above 0 the contract
    insures the rider ``accident`` (:func:`rider_agreed`).
    """
    return float(model_point()["accident_rider_sum"])                # noqa: F821


def di_waiver():
    """1 where the contract insures the waiver of premium on disability, 0 where not.

    From the model point's ``di_waiver`` column; 1 is a part of the disability rider ``di``
    (*Berufsunfähigkeits-Zusatzversicherung*, :func:`rider_agreed`).
    """
    return int(model_point()["di_waiver"])                           # noqa: F821


def di_rider_annuity():
    """The annual annuity of a disability rider on the contract, in euros.

    From the model point's ``di_rider_annuity`` column, 0 for none; above 0 the contract
    insures the rider ``di`` (:func:`rider_agreed`).
    """
    return float(model_point()["di_rider_annuity"])                  # noqa: F821


def care_rider_annuity():
    """The annual annuity of a long-term care rider (*Pflegezusatzversicherung*), in euros.

    From the model point's ``care_rider_annuity`` column, 0 for none; above 0 the contract
    insures the rider ``care`` (:func:`rider_agreed`).
    """
    return float(model_point()["care_rider_annuity"])                # noqa: F821


def survivor_rider_annuity():
    """The annual annuity of a survivors' rider (*Hinterbliebenenzusatzversicherung*), in
    euros.

    From the model point's ``survivor_rider_annuity`` column, 0 for none; above 0 the
    contract insures the rider ``survivor`` (:func:`rider_agreed`).
    """
    return float(model_point()["survivor_rider_annuity"])            # noqa: F821


def riders():
    """The riders (*Zusatzbausteine*) a contract can carry, by name, in the order of their
    totals.

    ``risk``, a term rider; ``accident``, the accidental death rider; ``di``, the disability
    rider, its annuity and its waiver of premium; ``care``, the long-term care rider;
    ``survivor``, the survivors' rider.  Each is a premium and a benefit stream of its own on
    the contract, with a condition of when it stands (:func:`rider_in_force`).  A product
    whose class carries a rider of its own overrides the tuple, adds the name behind these
    and says in :func:`rider_agreed_other` where the contract insures it.
    """
    return ("risk", "accident", "di", "care", "survivor")


def rider_agreed(rider):
    """Whether the contract insures the rider, as its model point states it.

    ``risk`` where :func:`risk_rider_sum` is above 0, ``accident`` where
    :func:`accident_rider_sum` is, ``di`` where :func:`di_rider_annuity` is above 0 or
    :func:`di_waiver` is 1, ``care`` where :func:`care_rider_annuity` is above 0 and
    ``survivor`` where :func:`survivor_rider_annuity` is; every other name is
    :func:`rider_agreed_other`, which raises ``ValueError`` in the core.  Agreed is not yet
    in force: :func:`rider_in_force` says in which months the rider stands.
    """
    if rider == "risk":
        return risk_rider_sum() > 0.0                                # noqa: F821
    if rider == "accident":
        return accident_rider_sum() > 0.0                            # noqa: F821
    if rider == "di":
        return di_rider_annuity() > 0.0 or di_waiver() == 1          # noqa: F821
    if rider == "care":
        return care_rider_annuity() > 0.0                            # noqa: F821
    if rider == "survivor":
        return survivor_rider_annuity() > 0.0                        # noqa: F821
    return rider_agreed_other(rider)                                 # noqa: F821


def rider_agreed_other(rider):
    """Whether the contract insures a rider outside the core's :func:`riders`.

    None in the core: raises ``ValueError`` for any name.  A product whose class carries a
    rider of its own overrides it with the test of the column that states the rider and
    keeps the ``ValueError`` for an unknown name.
    """
    raise ValueError("invalid rider")


def rider_prem_states(rider):
    """The premium states of :func:`prem_status_mth` in which the rider stands; ``paying``.

    A rider stands only while the contract's premium runs: in the state ``paying`` and in
    no other, so it ends with the *Beitragsfreistellung* (``paid_up``, from the valuation
    date or from the agreed election of :func:`pup_start_mth`) and stands neither on a
    single premium (``complete``) nor in a deferral, a pause, arrears or a waiver.  The hook
    of the states, a tuple of values of the class's list ``prem_status``: a tariff whose
    rider stands in a further state (a waiver that keeps the rider, a deferral) overrides
    it with that state added.
    """
    return ("paying",)


def rider_end_mth(rider):
    """The completed policy months from which the rider has ended; -1, none.

    The hook of the rider's own end, on the scale of :func:`duration_mth`: the rider stands
    in month t only where ``duration_mth(t) < rider_end_mth(rider)``, where that is 0 or
    more.  -1, the neutral value: the rider ends with the contract or with the premium
    state (:func:`rider_prem_states`), not by a term of its own.  A tariff whose rider runs
    for a term or to an age of its own overrides the hook with the months at that end.
    """
    return -1


def rider_in_force(rider, t):
    """Whether the rider stands in month t: agreed, not ended and the premium running.

    :func:`rider_agreed`, then the rider's own end :func:`rider_end_mth`, then the state of
    the month, ``prem_status_mth(t)`` one of :func:`rider_prem_states`; each is read only
    where the one before holds.  On the neutral hooks the rider stands in the months the
    contract pays its premium, ``paying``, and no longer once it is paid-up.  The
    contract's own count (``pols_if``, ``pols_prem``) is not read: a stream of the rider
    weights its amount by it.
    """
    if not rider_agreed(rider):                                      # noqa: F821
        return False
    end = rider_end_mth(rider)                                       # noqa: F821
    if end >= 0 and duration_mth(t) >= end:                          # noqa: F821
        return False
    return prem_status_mth(t) in rider_prem_states(rider)            # noqa: F821


def rider_prem_inst_pp(rider, t):
    """The premium of the rider collected per paying policy at the start of month t; 0.

    The hook of the rider's premium: no rider has a premium in the core.  A tariff that
    prices a rider overrides it with its per-policy amount, zero in a month in which nothing
    falls due, as :func:`prem_inst_pp` is the contract's; whether the rider stands in the
    month is not the hook's, :func:`rider_premiums` asks :func:`rider_in_force`.
    """
    return 0.0


def rider_benefit_pp(rider, t):
    """The expected benefit of the rider in month t per policy in force at its start; 0.

    The hook of the rider's benefit: no rider pays in the core.  A tariff that gives a rider
    a benefit overrides it with the amount the month's event pays times the probability of
    the event in the month (a sum on death times the monthly death rate, an annuity's
    instalment times the share of the lives in claim); whether the rider stands in the
    month is not the hook's, :func:`rider_claims` asks :func:`rider_in_force`.
    """
    return 0.0


def rider_premiums(t, rider=None):
    """The premium income of a rider at the start of month t; the total over
    :func:`riders` when rider is omitted.

    ``rider_prem_inst_pp(rider, t) x pols_prem(t)`` where the rider stands in month t
    (:func:`rider_in_force`), the count the contract's premium is collected from, and 0
    otherwise; 0 without asking whether it stands where the premium is 0, so that a rider
    without a premium reads no column.  The total adds the riders in their order from 0.0.
    A name outside :func:`riders` raises ``ValueError``.  A stream of its own beside the
    contract's :func:`premiums`, which it does not enter.
    """
    if rider is None:
        return sum((rider_premiums(t, r) for r in riders()), 0.0)     # noqa: F821
    if rider not in riders():                                        # noqa: F821
        raise ValueError("invalid rider")
    p = rider_prem_inst_pp(rider, t)                                 # noqa: F821
    if p == 0.0 or not rider_in_force(rider, t):                     # noqa: F821
        return 0.0
    return p * pols_prem(t)                                          # noqa: F821


def rider_claims(t, rider=None):
    """The benefit outgo of a rider in month t; the total over :func:`riders` when rider is
    omitted.

    ``rider_benefit_pp(rider, t) x pols_if(t)`` where the rider stands in month t
    (:func:`rider_in_force`), the policies in force at the start of the month, and 0
    otherwise; 0 without asking whether it stands where the benefit is 0, so that a rider
    without a benefit reads no column.  The total adds the riders in their order from 0.0
    and is the result column :func:`claims_rider`.  A name outside :func:`riders` raises
    ``ValueError``.
    """
    if rider is None:
        return sum((rider_claims(t, r) for r in riders()), 0.0)       # noqa: F821
    if rider not in riders():                                        # noqa: F821
        raise ValueError("invalid rider")
    b = rider_benefit_pp(rider, t)                                   # noqa: F821
    if b == 0.0 or not rider_in_force(rider, t):                     # noqa: F821
        return 0.0
    return b * pols_if(t)                                            # noqa: F821


def lapse_rate_base(t):
    """The table **annual** lapse rate of the policy year containing month t.

    Read from the product's *lapse_table.csv* at ``policy_year(t)``, holding the table's
    last row for later policy years, so the twelve months of a year share one rate; the
    rows of the point's generation where the table has rows of its own for it
    (``table_generation``).
    """
    rates = data.lapse_table_dict_of(                                # noqa: F821
        table_generation(data.lapse_table_generations()))["lapse_rate"]   # noqa: F821
    return float(rates[min(policy_year(t), int(max(rates)))])        # noqa: F821


def lapse_factor(t):
    """The factor on the table lapse rate in month t; 1, neutral.

    A product that closes the lapse in part of the frame (0 there) or loads it overrides
    it; where it is 0 the table is not read.
    """
    return 1.0


def lapse_rate(t):
    """w(t): the **annual** lapse rate of the policy year containing month t.

    ``lapse_rate_base(t) x lapse_factor(t)``, and 0 without reading the table where the
    factor is 0.  The annual rate; ``lapse_rate_mth`` is the monthly rate the recursion
    applies.
    """
    f = lapse_factor(t)                                              # noqa: F821
    if f == 0.0:
        return 0.0
    return lapse_rate_base(t) * f                                    # noqa: F821


def lapse_rate_mth(t):
    """The **monthly** lapse rate applied in month t, the geometric twelfth of ``lapse_rate(t)``.

    ``1 - (1 - w)^(1/12)``, as :func:`mort_rate_mth`: twelve months compound back to the
    annual rate, and an annual rate of 1, a dated contractual act rather than a rate, falls
    whole in the anniversary month, 1 where ``is_anniv(t)`` and 0 before it.
    """
    w = lapse_rate(t)                                                # noqa: F821
    if w >= 1.0:
        return 1.0 if is_anniv(t) else 0.0                           # noqa: F821
    return 1.0 - (1.0 - w) ** (1.0 / 12.0)


def pols_if(t):
    """l(t): the policies in force at the **start** of month t, the weight on that month's row.

    ``pols_if_init()`` at ``t_start()``, then
    ``l(t) = l(t-1) - pols_death(t-1) - pols_lapse(t-1) - pols_maturity(t-1)``, the exits of
    the month before subtracted, and the further exits :func:`pols_exit_other` after the
    lapses where :func:`exit_other_columns` names one (with none, no term is added); 0
    outside ``t_start() .. proj_len()``.  ``pols_if(proj_len())``
    is the state one past the last month: every exit lands inside the frame, so it is 0
    exactly where the survivors leave as maturities.
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if t == t_start():                                               # noqa: F821
        return pols_if_init()
    left = pols_if(t - 1) - pols_death(t - 1) - pols_lapse(t - 1)   # noqa: F821
    if exit_other_columns():                                         # noqa: F821
        left = left - pols_exit_other(t - 1)                         # noqa: F821
    return left - pols_maturity(t - 1)                               # noqa: F821


def pols_if_at(t, timing):
    """The policy count at a point inside month t, in the order of the month's decrements.

    ``"BEF_DECR"``
        l(t), the start of the month before any decrement: :func:`pols_if`, the weight on
        that month's cash flows.

    ``"AFT_DEATH"``
        ``l(t) (1 - q^m(t))``, after the month's deaths: the population the later exits
        are taken from.

    ``"AFT_DECR"``
        l(t + 1), the end-of-month state after every exit, ``pols_if(t + 1)``.

    Raises ``ValueError`` for any other timing.
    """
    if timing == "BEF_DECR":
        return pols_if(t)                                            # noqa: F821
    if timing == "AFT_DEATH":
        return pols_if(t) * (1.0 - mort_rate_mth(t))                 # noqa: F821
    if timing == "AFT_DECR":
        return pols_if(t + 1)                                        # noqa: F821
    raise ValueError("invalid timing")


def pols_death(t):
    """l(t) q^m(t): the expected deaths in month t, ``pols_if(t) x mort_rate_mth(t)``.

    Taken first, at the end of the month, on the best-estimate monthly rate; the deceased
    have paid what fell due in advance at the start of the month.
    """
    return pols_if(t) * mort_rate_mth(t)                             # noqa: F821


def pols_lapse(t):
    """The expected lapses in month t, ``pols_if_at(t, "AFT_DEATH") x lapse_rate_mth(t)``.

    Taken from the survivors of the month's deaths, at the end of the month; zero where the
    lapse rate is zero.
    """
    return pols_if_at(t, "AFT_DEATH") * lapse_rate_mth(t)            # noqa: F821


def pols_maturity(t):
    """The policies whose term ends with the last projected month, ``t = proj_len() - 1``.

    There the survivors of both decrements, ``pols_if_at(t, "AFT_DEATH") x (1 -
    lapse_rate_mth(t))``, and 0 in every month before; where the lapse is closed in the
    final month, the factor is exactly 1.  The count whose cover ends at the scheduled end
    of the contract, whether or not anything is paid for it.  Where
    :func:`exit_other_columns` names an exit, the month's further exits
    :func:`pols_exit_other` are taken from them first.
    """
    if t != proj_len() - 1:                                          # noqa: F821
        return 0.0
    left = (pols_if_at(t, "AFT_DEATH")                               # noqa: F821
            * (1.0 - lapse_rate_mth(t)))                             # noqa: F821
    if exit_other_columns():                                         # noqa: F821
        return left - pols_exit_other(t)                             # noqa: F821
    return left


# ----------------------------------------
# The movements of the accounts and the further exits


def account_move_columns():
    """The movements of the contract's accounts, an open list of entries; none.

    Each entry is a tuple ``(name, amount, account, timing, column, moves_guarantee)``:

    ``name``
        the movement's name, text.
    ``amount``
        the cell of the amount per policy and period of the account, ``amount(k)``,
        positive into the account and negative out of it; ``k`` is the period the product's
        accounts count in (the policy year on the core's grid, :func:`account_move_month`).
    ``account``
        the account it moves, one of the product's :func:`accounts`.
    ``timing``
        ``"start"``, before the interest of the period and credited with it, or ``"end"``,
        after the interest of the period.
    ``column``
        the result column the amount goes to as a payment across the contract's boundary,
        ``""`` for none (a booking inside the contract: a fee kept from the account, a
        shift between two accounts); see :func:`account_move_cf`.
    ``moves_guarantee``
        ``True`` where the amount moves the guaranteed benefit too
        (:func:`account_move_guar_pp`), ``False``, neutral, where it does not.

    The core's tuple is the entries of the pots, :func:`pot_move_columns`: the static
    allocation of the new savings premium to the conventional pot and the reallocations
    between the pots, each a booking inside the contract, column ``""``; none on the neutral
    values; behind them the entries of a state subsidy, :func:`subsidy_move_columns` (a
    reclaim of the *Zulagen*), none in the core.  A rule overrides the tuple in the product's ``Projection`` with its entry added
    behind ``pot_move_columns()``; the product's accounts, counts and checks read the sums
    below, so a new entry closes every check without a change to a check.  With none, as on
    the neutral values, no cell adds a term.  The name ends in ``_columns`` as that of every
    tuple of cells: the runner releases a point's cached tuples by that ending, since their
    cells refer back to the point.
    """
    return pot_move_columns() + subsidy_move_columns()               # noqa: F821


def subsidy_move_columns():
    """The entries a state subsidy gives the movements of :func:`account_move_columns`, in
    order; none.

    A product whose contract draws a state subsidy into its account (the *Zulagen* of
    § 83 EStG) overrides it with the entries of the subsidy that are no contribution of the
    saver, a reclaim of the *Zulagen* by the allowance office among them, each in the form
    of :func:`account_move_columns`; with none no cell adds a term.
    """
    return ()


def accounts():
    """The names of the accounts the entries of :func:`account_move_columns` may move; none.

    A product with accounts that take the movements overrides it with their names; an
    entry naming another account raises ``ValueError`` where its sum is read.
    """
    return ()


def accounts_open(k):
    """Whether the accounts take movements in period k; True.

    A product whose accounts close (the accumulation ends at *Rentenbeginn*) overrides it:
    in a closed period no sum of a movement and no payment of one is read.
    """
    return True


def account_move_pp(k, account, timing):
    """The movements of an account in period k at a timing, per policy: the sum of the
    amounts of the entries of :func:`account_move_columns` for that account and timing,
    from 0.0, in their order.

    0.0 in a period :func:`accounts_open` closes.  An account outside :func:`accounts`, a
    timing other than ``"start"`` and ``"end"``, and an entry naming either raise
    ``ValueError``.  The product's account adds it where the list is not empty: a ``start``
    sum before the period's interest, which it bears, an ``end`` sum after it.
    """
    names = accounts()                                               # noqa: F821
    if account not in names:
        raise ValueError("invalid account")
    if timing not in ("start", "end"):
        raise ValueError("invalid timing")
    total = 0.0
    for _name, amount, acct, when, _column, _guar in account_move_columns():  # noqa: F821
        if acct not in names:
            raise ValueError("invalid account " + str(acct))
        if when not in ("start", "end"):
            raise ValueError("invalid timing " + str(when))
        if acct == account and when == timing and accounts_open(k):  # noqa: F821
            total = total + amount(k)
    return total


def account_move_guar_pp(k):
    """The movements of period k that move the guaranteed benefit, per policy: the sum of
    the amounts of the entries whose ``moves_guarantee`` is true, from 0.0, every account
    and timing; 0.0 in a period :func:`accounts_open` closes.

    The product's guarantee base adds it where the list is not empty.
    """
    total = 0.0
    for _name, amount, _acct, _when, _column, guar in account_move_columns():  # noqa: F821
        if guar and accounts_open(k):                                # noqa: F821
            total = total + amount(k)
    return total


def account_move_origin_mth():
    """The month of the frame in which period 0 of the accounts starts: ``-clock_offset_mth()``,
    the start of policy year 0, so that period k is the policy year ``duration(t) = k``.

    A product whose annual accounts count their periods from ``t = 0`` (projection years on
    a clock that starts at the valuation date or the anniversary before it) overrides it
    with 0; :func:`account_move_month` and :func:`account_move_period` read it.
    """
    return -clock_offset_mth()                                       # noqa: F821


def account_move_month(k, timing):
    """The month of the frame in which the movements of period k at a timing fall.

    On the core's grid the period is a year from :func:`account_move_origin_mth`, the
    policy year where the product does not move it: ``start`` its first month,
    ``account_move_origin_mth() + 12 k``, ``end`` its last, eleven months later.  A product
    whose accounts count in other periods (months) overrides it and
    :func:`account_move_period`.  Any other timing raises ``ValueError``.
    """
    first = account_move_origin_mth() + 12 * k                       # noqa: F821
    if timing == "start":
        return first
    if timing == "end":
        return first + 11
    raise ValueError("invalid timing")


def period_open_mth(k):
    """The first projected month of period k of the accounts: the later of its first month,
    ``account_move_month(k, "start")``, and the valuation month :func:`t_start`.

    The first month of the period, but in the period the valuation date lies in, where a
    point opens inside a policy year begun (``duration_m_init`` no multiple of 12), the
    valuation month: there the account opens with the balance the point states, and an
    annual account weights the quantities of that period at the count of this month,
    ``pols_if(period_open_mth(k))``, the opening in-force of the frame, since the policies
    of the months before the valuation date stand outside it.  On a point at the
    anniversary it is the period's first month for every projected period.
    """
    return max(account_move_month(k, "start"), t_start())            # noqa: F821


def account_move_period(t, timing):
    """The period whose movements at a timing fall in month t, -1 for none.

    The year from :func:`account_move_origin_mth` that month t lies in,
    ``(t - account_move_origin_mth()) // 12``, ``duration(t)`` on the core's origin, where
    :func:`account_move_month` of it at the timing is t and :func:`accounts_open` holds for
    it, else -1.
    """
    k = (t - account_move_origin_mth()) // 12                        # noqa: F821
    if account_move_month(k, timing) != t or not accounts_open(k):  # noqa: F821
        return -1
    return k


def account_move_pols(k, timing):
    """The count the movements of period k at a timing are paid on: the policies in force at
    the start of their month, ``pols_if(account_move_month(k, timing))``.

    A product whose accounts are weighted at another count (the count of the period's start
    for an annual account) overrides it.
    """
    return pols_if(account_move_month(k, timing))                    # noqa: F821


def account_move_cf(t, column):
    """The payments of month t of the movements whose result column is ``column``, the cash
    flow into the contract, income positive.

    For each entry of :func:`account_move_columns` with that column, at the period whose
    movements fall in month t at its timing (:func:`account_move_period`), its amount times
    :func:`account_move_pols`; summed from 0.0.  Money into an account came in from outside
    (a *Zuzahlung*, a *Zulage*, a transfer in), money out of it was paid out (a withdrawal,
    a transfer out).
    """
    total = 0.0
    for _name, amount, _acct, when, col, _guar in account_move_columns():  # noqa: F821
        if col == column:
            k = account_move_period(t, when)                         # noqa: F821
            if k >= 0:
                total = total + amount(k) * account_move_pols(k, when)  # noqa: F821
    return total


def exit_other_columns():
    """The exits of the contract beside death, lapse and maturity, an open list; none.

    Each entry is a tuple ``(name, rate, payment, column)``: the exit's name, text; the cell
    of its monthly rate, ``rate(t)``; the cell of the payment per exit, ``payment(t)``; and
    the result column the payment goes to, ``""`` for none.  The count recursion takes the
    exits after the deaths and the lapses (:func:`pols_exit_other`).  A rule overrides the
    tuple with its entry added (a change of provider, a whole *Versorgungsausgleich*, a
    *Kleinbetragsabfindung*); with none, as here, no cell adds a term.
    """
    return ()


def exit_other_rate_mth(t):
    """The sum of the monthly rates of the further exits in month t, from 0.0, in their order."""
    total = 0.0
    for _name, rate, _payment, _column in exit_other_columns():      # noqa: F821
        total = total + rate(t)
    return total


def pols_exit_other(t, name=None):
    """The further exits in month t, taken from the survivors of the deaths and the lapses.

    ``(pols_if_at(t, "AFT_DEATH") - pols_lapse(t))`` times the exit's rate; without a name
    the total, the survivors times :func:`exit_other_rate_mth`.  A name outside
    :func:`exit_other_columns` raises ``ValueError``.
    """
    left = pols_if_at(t, "AFT_DEATH") - pols_lapse(t)                # noqa: F821
    if name is None:
        return left * exit_other_rate_mth(t)                         # noqa: F821
    for exit_name, rate, _payment, _column in exit_other_columns():  # noqa: F821
        if exit_name == name:
            return left * rate(t)
    raise ValueError("invalid exit")


def exit_other_payment(t, column):
    """The payments of month t of the further exits whose result column is ``column``,
    outgo positive: each exit's payment per exit times its count, summed from 0.0."""
    total = 0.0
    for exit_name, _rate, payment, col in exit_other_columns():      # noqa: F821
        if col == column:
            total = total + payment(t) * pols_exit_other(t, exit_name)  # noqa: F821
    return total


def payment_columns():
    """The result columns the entries of both lists pay into, in the order they first
    appear, the account movements first; ``""`` left out.  ``()`` where both lists are
    empty."""
    out = ()
    for _name, _amount, _acct, _when, column, _guar in account_move_columns():  # noqa: F821
        if column != "" and column not in out:
            out = out + (column,)
    for _name, _rate, _payment, column in exit_other_columns():      # noqa: F821
        if column != "" and column not in out:
            out = out + (column,)
    return out


def payment_income_columns():
    """The result columns that publish a payment as income: ``premiums`` and
    ``transfer_in``.

    Every other column of :func:`payment_columns` publishes it as outgo, positive
    (``claims_partial``, ``transfer_out``, ``fees_event``).  A product with an income column
    of its own (a column of its subsidies) overrides the tuple with it added.
    """
    return ("premiums", "transfer_in")


def payment_cf(t, column):
    """The net cash flow of month t in a result column of the lists, income positive: the
    account movements' :func:`account_move_cf` less the exits' :func:`exit_other_payment`."""
    return account_move_cf(t, column) - exit_other_payment(t, column)  # noqa: F821


def column_payment(t, column):
    """The value a result column of the lists publishes in month t: :func:`payment_cf` in a
    column of :func:`payment_income_columns`, its negation in any other, an outgo positive."""
    flow = payment_cf(t, column)                                     # noqa: F821
    if column in payment_income_columns():                           # noqa: F821
        return flow
    return 0.0 - flow


# ----------------------------------------
# The pots of an account and the Garantiestand


def fund_id():
    """The key of the fund the account is held in, from the model point's ``fund_id``
    column: ``"composite"``, the neutral value, the fund of the product's scenario of today.

    A product with a table of its funds reads the fund's return and running costs there
    where the table has rows for the key, and the scenario's where it has none.
    """
    return str(model_point()["fund_id"])                             # noqa: F821


def fund_alloc_id():
    """The key of the split of the new money over several funds, from the model point's
    ``fund_alloc_id`` column: ``"single"``, the neutral value, the whole money in
    :func:`fund_id`."""
    return str(model_point()["fund_alloc_id"])                       # noqa: F821


def fund_alloc_shares():
    """The funds the account is held in and their shares of the new money, pairs
    ``(fund, share)``.

    The hook of the allocation: ``((fund_id(), 1.0),)``, one fund with the whole money, for
    :func:`fund_alloc_id` ``"single"``.  Another allocation raises ``ValueError`` naming
    ``fund_alloc_id``: a rule of the allocation overrides the hook with its funds and
    shares, which sum to 1, from a table keyed by ``fund_alloc_id``.  A product that holds
    its account in units per fund reads the pairs.
    """
    if fund_alloc_id() == "single":
        return ((fund_id(), 1.0),)
    raise ValueError("fund_alloc_id " + repr(fund_alloc_id()) + " names no funds: a rule"
                     " of the allocation gives its funds and shares in fund_alloc_shares()")


def conv_alloc_share():
    """The share of the new savings premium that the conventional pot takes, the static
    allocation of a hybrid contract; 0.0, none.

    The hook of the allocation: a product with a conventional pot beside its fund, or a rule
    of the allocation by ``fund_alloc_id``, overrides it.  Where it is not 0,
    :func:`pot_move_columns` moves :func:`conv_alloc_pp` from the first account of
    :func:`conv_alloc_accounts` into the second, at the timing ``start``.
    """
    return 0.0


def conv_alloc_accounts():
    """The two accounts of the static allocation, ``(the account the new savings premium
    buys into, the conventional pot)``; ``()``, none.

    A product with a conventional pot overrides it with the names of two of its
    :func:`accounts`; a share :func:`conv_alloc_share` other than 0 without them raises
    ``ValueError``.
    """
    return ()


def pot_alloc_base_pp(k):
    """The new savings premium of period k per policy that the static allocation splits;
    0.0, none.

    The hook of the base: a product with pots overrides it with the part of its premium
    that buys into its account in the period (a unit-linked contract's *Anlagebeitrag*).
    """
    return 0.0


def conv_alloc_pp(k):
    """The amount of period k the static allocation moves into the conventional pot, per
    policy: ``conv_alloc_share() x pot_alloc_base_pp(k)``."""
    return conv_alloc_share() * pot_alloc_base_pp(k)                 # noqa: F821


def conv_alloc_out_pp(k):
    """The amount of period k the static allocation takes out of the account the premium
    buys into, per policy, negative: ``0.0 - conv_alloc_pp(k)``."""
    return 0.0 - conv_alloc_pp(k)                                    # noqa: F821


def pot_shift_columns():
    """The dynamic reallocations between the pots of an account, an open list; none.

    Each entry is a tuple ``(name, amount, source, target)``: the reallocation's name, text;
    the cell of the amount per policy and period, ``amount(k)``, moved from the account
    ``source`` into the account ``target``, both of the product's :func:`accounts`, negative
    for the way back; the movement falls at the timing ``end``, after the period's return.
    The hook of the dynamic hybrid's reallocation into its *Wertsicherungsfonds* and out of
    it (the pot ``av_guard``): a rule overrides the tuple with its entry; with none, as here,
    nothing moves.
    """
    return ()


def glide_shift_columns():
    """The movements into a target fund in the phase ``glide``, an open list; none.

    Entries of the form of :func:`pot_shift_columns`; their amounts are moved only in a
    period whose ``end`` month lies in the phase ``glide`` (:func:`is_glide_mth`), and are
    0.0 in every other.  The hook of an *Ablaufmanagement* that reallocates: a rule
    overrides the tuple with its entry; with none, as here, the phase moves nothing and a
    product's glide of the return stays the neutral way.
    """
    return ()


def pot_move_columns():
    """The entries the pots give the movements of :func:`account_move_columns`, in order;
    ``()`` on the neutral values.

    - *The static allocation,* where :func:`conv_alloc_share` is not 0: two entries at the
      timing ``start``, :func:`conv_alloc_out_pp` out of the first account of
      :func:`conv_alloc_accounts` and :func:`conv_alloc_pp` into the second.
    - *The reallocations* of :func:`pot_shift_columns`: per entry two at the timing ``end``,
      the amount out of ``source`` (``<name>_out``) and into ``target`` (``<name>_in``).
    - *The movements of the glide* of :func:`glide_shift_columns`: the same, the amount
      gated by the phase of the period's ``end`` month.

    Every entry is a booking inside the contract: column ``""``, no payment, the guarantee
    unmoved; the checks of the accounts count them as every movement.
    """
    out = ()
    if conv_alloc_share() != 0.0:                                    # noqa: F821
        names = conv_alloc_accounts()                                # noqa: F821
        if names == ():
            raise ValueError("conv_alloc_share needs the accounts of conv_alloc_accounts")
        source, target = names
        out = out + (("conv_alloc_out", conv_alloc_out_pp, source, "start", "", False),  # noqa: F821
                     ("conv_alloc_in", conv_alloc_pp, target, "start", "", False))  # noqa: F821
    for name, amount, source, target in pot_shift_columns():         # noqa: F821
        out = out + ((name + "_out", lambda k, a=amount: 0.0 - a(k), source, "end", "",
                      False),
                     (name + "_in", amount, target, "end", "", False))
    for name, amount, source, target in glide_shift_columns():       # noqa: F821
        moved = (lambda k, a=amount:
                 a(k) if is_glide_mth(account_move_month(k, "end")) else 0.0)  # noqa: F821
        out = out + ((name + "_out", lambda k, a=moved: 0.0 - a(k), source, "end", "",
                      False),
                     (name + "_in", moved, target, "end", "", False))
    return out


def guar_value_init_pp():
    """The *Garantiestand* per policy at the opening of the ledger; 0.0.

    The hook of the opening: a rule of a contract in force overrides it (from the gains
    locked in, the guaranteed part of a capital transferred in).
    """
    return 0.0


def guar_add_pp(k):
    """The guarantee booked in period k per policy, at the period's end, its growth in the
    period included; 0.0, none.

    The hook of the guarantee's build-up: a product whose guarantee follows its
    conventional pot books the movements into the pot; a rule of a guaranteed share of the
    premiums books that share.
    """
    return 0.0


def guar_growth(k):
    """The factor the *Garantiestand* grows by over period k; 1.0.

    The hook of the guarantee's interest: a product whose guarantee is credited the
    interest of its conventional pot overrides it with that pot's factor.
    """
    return 1.0


def guar_first_period():
    """The period in which the ledger of the *Garantiestand* opens: :func:`k_start`, the
    policy year of the valuation date on the core's grid.

    A product whose accounts count in months overrides it with its first projected month.
    """
    return k_start()                                                 # noqa: F821


def guar_value_pp(k):
    """The *Garantiestand* per policy at the start of period k, a ledger.

    :func:`guar_value_init_pp` in the period :func:`guar_first_period` and before it;
    after it ``guar_value_pp(k - 1) x guar_growth(k - 1) + guar_add_pp(k - 1)``.  0.0 over
    the frame on the neutral values.  The level a guarantee of the account is measured
    against; a rule of a guarantee fee, a shortfall or a lock-in reads it.
    """
    if k <= guar_first_period():                                     # noqa: F821
        return guar_value_init_pp()                                  # noqa: F821
    return (guar_value_pp(k - 1) * guar_growth(k - 1)                # noqa: F821
            + guar_add_pp(k - 1))                                    # noqa: F821


def adv_benefit_rate_mth(t):
    """The monthly rate of an advance or partial benefit in month t, among the policies in
    force at its start; 0.0, none.

    The hook of the incidence (a terminal illness, a severe illness, an accident injury, long-term
    care).  A case does not end the contract: the policy stays in force and in the count.  A
    rule overrides the hook with its rate, an item of the product's parameter files.
    """
    return 0.0


def adv_benefit_pp(t):
    """The payment per case of an advance benefit in month t; 0.0.

    The hook of the amount; a product with an advance on its death benefit overrides it with
    the benefit still open, a rule of a partial benefit with its share of it.
    """
    return 0.0


def adv_benefit_effect():
    """How an advance benefit acts on the cover: ``reduce``, it lessens the sum insured, or
    ``credit``, the sum stays and the advance is set against the death benefit; ``reduce``,
    the neutral value.

    The feature of the tariff; a rule of a tariff that credits overrides the hook with the
    item it writes into the product's ``param_tariff_type.csv``.
    """
    return "reduce"


def adv_benefit_count_init():
    """The advance benefits drawn per policy up to the valuation date; 0.

    The hook of the counter's start; a product with the column of the count overrides it
    with the read of its column.
    """
    return 0


def adv_benefit_cases(t):
    """The cases of an advance benefit in month t: ``pols_if(t) x adv_benefit_rate_mth(t)``;
    0.0 without reading the count where the rate is 0."""
    rate = adv_benefit_rate_mth(t)                                   # noqa: F821
    if rate == 0.0:
        return 0.0
    return pols_if(t) * rate                                         # noqa: F821


def adv_benefit_paid(t):
    """The advance benefits paid in month t, outgo positive: ``adv_benefit_pp(t) x
    adv_benefit_cases(t)``; 0.0 where the rate is 0.

    :func:`net_cf` subtracts it where it is not 0; a product publishes it in a result column
    of its own and names that column in its ``net_cf_outgo_columns``.
    """
    if adv_benefit_rate_mth(t) == 0.0:                               # noqa: F821
        return 0.0
    return adv_benefit_pp(t) * adv_benefit_cases(t)                  # noqa: F821


def adv_benefit_count(t):
    """The advance benefits drawn per policy in force at the start of month t:
    :func:`adv_benefit_count_init` at :func:`t_start`, then the rate of each month before
    added; a case leaves no policy, so the count of a policy is that of the survivors."""
    if t <= t_start():                                               # noqa: F821
        return float(adv_benefit_count_init())                       # noqa: F821
    return adv_benefit_count(t - 1) + adv_benefit_rate_mth(t - 1)    # noqa: F821


def adv_benefit_cum_pp(t):
    """The advance benefits paid per policy in force at the start of month t since the
    valuation date: 0.0 at :func:`t_start`, then each month's rate times its payment per
    case added.  An advance before the valuation date is in the sum the point states."""
    if t <= t_start():                                               # noqa: F821
        return 0.0
    rate = adv_benefit_rate_mth(t - 1)                               # noqa: F821
    if rate == 0.0:
        return adv_benefit_cum_pp(t - 1)                             # noqa: F821
    return adv_benefit_cum_pp(t - 1) + rate * adv_benefit_pp(t - 1)  # noqa: F821


def adv_benefit_reduction_pp(t):
    """The reduction of the sum insured in month t by the advance benefits, per policy:
    :func:`adv_benefit_cum_pp` where :func:`adv_benefit_effect` is ``reduce``, 0.0 where it is
    ``credit``; another effect raises ``ValueError``."""
    effect = adv_benefit_effect()                                    # noqa: F821
    if effect == "reduce":
        return adv_benefit_cum_pp(t)                                 # noqa: F821
    if effect == "credit":
        return 0.0
    raise ValueError(f"invalid adv_benefit_effect {effect!r}: reduce or credit")


def rechnungszins():
    """i: the contract's *Rechnungszins*, fixed at conclusion, from the model point.

    The rate used at conclusion applies for the whole term (§ 2 Abs. 2 DeckRV), so a book
    carries a stack of guarantee vintages and the rate is a model-point attribute.
    """
    return float(model_point()["rechnungszins"])                     # noqa: F821


def hoechstrechnungszins():
    """The statutory *Höchstrechnungszins* in force at ``issue_year()``, the contract's cap.

    Read from ``data.hoechstrechnungszins_table_dict_of`` of the point's generation
    (``table_generation``) by the band that covers the year of issue: the cap in force at conclusion stays with the contract for its whole term
    (§ 2 Abs. 2 DeckRV).  Raises ``ValueError`` where no band covers it.
    """
    tab = data.hoechstrechnungszins_table_dict_of(                   # noqa: F821
        table_generation(data.hoechstrechnungszins_table_generations()))   # noqa: F821
    y = issue_year()                                                 # noqa: F821
    for year_from, year_to in tab["year_to"].items():
        if int(year_from) <= y <= int(year_to):
            return float(tab["max_rate"][year_from])
    raise ValueError("no Hoechstrechnungszins band covers issue_year")


def prem_gross_level_pp():
    """The level annual gross premium per policy, the model point's ``prem_gross_level_pp``.

    The agreed premium of a year before the *Ratenzahlungszuschlag*, the *Einmalbeitrag* on
    the ``single`` form, where the premium is an input and the benefit follows from it.  A
    product whose premium follows from the benefit carries 0 in the column and overrides the
    cell: with the premium of its equivalence where the column is 0, and with the premium
    the point states where it is not.
    """
    return float(model_point()["prem_gross_level_pp"])               # noqa: F821


def prem_gross_level_pp_changes():
    """The agreed changes of the level annual gross premium: pairs ``(m, value)``, the
    event month from which the premium of a year per policy is ``value``; ``()``, none.

    The hook of :func:`prem_gross_level_pp_mth`.  Empty in the core, which agrees no change
    of its own; a rule that changes the premium from an event month on (an adjustment by a
    factor, a premium of a changed contract) returns the pair from the columns of its
    event.
    """
    return ()


def prem_gross_level_pp_mth(t):
    """The level annual gross premium per policy in month t: ``prem_gross_level_pp()``
    changed by ``prem_gross_level_pp_changes()``, ``event_value``; ``prem_gross_level_pp()``,
    the read of the column or the product's premium, where no change is agreed."""
    return float(event_value(prem_gross_level_pp(),                  # noqa: F821
                             prem_gross_level_pp_changes(), t))      # noqa: F821


def beitragssumme_prem():
    """The annual premium the *Beitragssumme* is struck on, ``prem_gross_level_pp()``.

    Reads the level annual gross premium, the core's read of the column or the product's
    override of it; a product that reads no such premium inherits this cell unused.
    """
    return prem_gross_level_pp()                                     # noqa: F821


def beitragssumme_years():
    """The number of premium years the *Beitragssumme* counts, ``prem_term()``."""
    return prem_term()                                               # noqa: F821


def beitragssumme():
    """BS: the *Beitragssumme*, ``beitragssumme_prem() x beitragssumme_years()``.

    The total of the premiums payable over the agreed term, fixed at conclusion: the base
    of the § 4 DeckRV acquisition-cost cap and of the initial commission.
    """
    return beitragssumme_prem() * beitragssumme_years()              # noqa: F821


def zillmer_on():
    """1 where the acquisition cost is zillmered into the reserve; 1, the default."""
    return 1


def zillmer_amount(purpose):
    """The zillmered acquisition charge on the costs of ``purpose``,
    ``zillmer_on() x alpha_rate(purpose) x beitragssumme()``.

    Reads the product's ``alpha_rate(purpose)``, its *Zillmersatz* on the *Beitragssumme* in
    the set of the purpose; a product without one inherits this cell unused.
    """
    return zillmer_on() * alpha_rate(purpose) * beitragssumme()      # noqa: F821


def disc_factor_mth(t, purpose):
    """v^(t/12): the discount factor to month t on the interest of ``purpose``, ``(1 + i)^(-t/12)``.

    ``i = int_rate(purpose)``, the contract's *Rechnungszins* where the purpose has no rate
    of its own.  On a year start ``t = 12y`` the exponent is exactly ``-y``, so it equals
    ``disc_factor(y, purpose)`` there bit for bit.
    """
    return (1.0 + int_rate(purpose)) ** (-t / 12.0)                  # noqa: F821


def disc_factor(y, purpose):
    """v^y: the discount factor to the start of policy year y on the interest of ``purpose``,
    ``(1 + i)^(-y)``, ``i = int_rate(purpose)``."""
    return (1.0 + int_rate(purpose)) ** -y                           # noqa: F821


def unisex_mix_male():
    """The male share of the unisex tariff blend, from the product's *param_tariff_type.csv*."""
    return param("unisex_mix_male")                                  # noqa: F821


def unisex_blend(q_m, q_f):
    """The unisex blend of a male and a female rate, ``w q_m + (1 - w) q_f``.

    ``w = unisex_mix_male()``: sex may not enter the premium of a contract concluded from
    21 December 2012, so a tariff rate is struck on the mixed basis.
    """
    w = unisex_mix_male()                                            # noqa: F821
    return w * q_m + (1.0 - w) * q_f


def mort_load_tariff(t, purpose):
    """The loading on the first-order base rate of ``purpose`` in month t: 1, neutral."""
    return 1.0


def mort_tariff_unisex():
    """Whether the first-order rate reads the unisex blend of the two sexes (1) or the table
    of the insured's own sex (0); 1, the tariffs' choice.

    Sex may not enter the premium of a contract concluded from 21 December 2012, so a
    tariff of a generation before may read the rate of the own sex.  A product whose tariff
    or generation reads the own sex overrides it with its item, ``param("<item>")``.
    """
    return 1


def mort_rate_tariff_at_age(x, purpose):
    """The first-order base rate of ``purpose`` at attained age x: the unisex blend of the
    rates of the purpose's table, or the rate of the own sex.

    ``unisex_blend`` of ``mort_rate_table_basis("M", x, purpose)`` and
    ``mort_rate_table_basis("F", x, purpose)`` where :func:`mort_tariff_unisex` is 1, as in
    every tariff; ``mort_rate_table_basis(sex(), x, purpose)``, the rate of the insured's
    own sex, where it is 0.
    """
    if not mort_tariff_unisex():                                     # noqa: F821
        return mort_rate_table_basis(sex(), x, purpose)              # noqa: F821
    return unisex_blend(mort_rate_table_basis("M", x, purpose),      # noqa: F821
                        mort_rate_table_basis("F", x, purpose))      # noqa: F821


def mort_rate_tariff_base(t, purpose):
    """The first-order base rate of ``purpose`` in month t,
    ``mort_rate_tariff_at_age(age(t), purpose)``."""
    return mort_rate_tariff_at_age(age(t), purpose)                  # noqa: F821


def mort_rate_tariff(t, purpose):
    """The first-order (tariff) annual death rate of ``purpose`` in month t.

    ``mort_load_tariff(t, purpose) x mort_rate_tariff_base(t, purpose)``: the base rate at
    ``age(t)`` on the purpose's table times its loading, 1 unless the product loads it.  A
    base rate of 1 is a certainty and passes through as 1, whatever the loading.
    """
    q = mort_rate_tariff_base(t, purpose)                            # noqa: F821
    if q >= 1.0:
        return 1.0
    return mort_load_tariff(t, purpose) * q                          # noqa: F821


def pols_tariff(y, purpose):
    """p1(y): the tariff survivorship entering policy year y on the mortality of ``purpose``.

    ``p1(0) = 1`` and ``p1(y) = p1(y - 1) x (1 - q1(12 (y - 1)))`` on the first-order
    annual rate :func:`mort_rate_tariff` of the purpose, read at the opening month of each
    policy year.  It always starts at issue, also on an in-force point: the tariff was
    struck then.
    """
    if y <= 0:
        return 1.0
    return pols_tariff(y - 1, purpose) * (                           # noqa: F821
        1.0 - mort_rate_tariff(12 * (y - 1), purpose))               # noqa: F821


def tariff_annuity(purpose):
    """ae: the premium annuity-due over the paying term, ``sum v^y p1(y)``, ``y < prem_term()``.

    On the bases of ``purpose``: ``prem`` for the premium the tariff strikes, another
    purpose where a formula of that purpose values the premiums.  Equal to 1 where
    ``prem_term() = 1``, so a single premium falls out of the same equivalence.
    """
    return sum(disc_factor(y, purpose) * pols_tariff(y, purpose)     # noqa: F821
               for y in range(prem_term()))                          # noqa: F821


def tariff_death_sum():
    """The death sum the tariff's death benefit is struck on, outside the sum; 1, neutral."""
    return 1.0


def tariff_death_load(y):
    """The loading on the first-order death rate of policy year y in the death leg; 1."""
    return 1.0


def tariff_schedule(y):
    """The sum insured of policy year y relative to the death sum; 1, a level sum."""
    return 1.0


def tariff_maturity_sum():
    """The survival benefit at the end of the term; 0, a pure death cover."""
    return 0.0


def tariff_death_pv(purpose):
    """The first-order present value at issue of the death benefit, per policy, on the bases
    of ``purpose``.

    ``tariff_death_sum() x sum v^(y+1) p1(y) load(y) q1(12 y) schedule(y)`` over
    ``y < proj_len_y()``: claims fall at the end of the policy year of death, and the
    annual rate and sum are read at that year's opening month.
    """
    return tariff_death_sum() * sum(                                 # noqa: F821
        disc_factor(y + 1, purpose) * pols_tariff(y, purpose)        # noqa: F821
        * tariff_death_load(y)                                       # noqa: F821
        * mort_rate_tariff(12 * y, purpose) * tariff_schedule(y)     # noqa: F821
        for y in range(proj_len_y()))                                # noqa: F821


def tariff_maturity_pv(purpose):
    """The first-order present value at issue of the survival benefit, ``SE v^n p1(n)``, on
    the bases of ``purpose``."""
    return (tariff_maturity_sum() * disc_factor(policy_term(), purpose)   # noqa: F821
            * pols_tariff(policy_term(), purpose))                   # noqa: F821


def tariff_benefit_pv(purpose):
    """A: the first-order present value at issue of the benefits, death plus survival, on the
    bases of ``purpose``."""
    return tariff_death_pv(purpose) + tariff_maturity_pv(purpose)


def tariff_term_annuity(purpose):
    """The annuity-due over the cover term, ``sum v^y p1(y) schedule(y)``, ``y < proj_len_y()``,
    on the bases of ``purpose``.

    The base of a loading on the sum insured that runs for as long as there is a sum at
    risk, not only over the paying term.
    """
    return sum(disc_factor(y, purpose) * pols_tariff(y, purpose)     # noqa: F821
               * tariff_schedule(y)                                  # noqa: F821
               for y in range(proj_len_y()))                         # noqa: F821


def prem_net_level_pp(purpose):
    """The net level premium on the bases of ``purpose``, ``tariff_benefit_pv(purpose) /
    tariff_annuity(purpose)``, before loadings.

    ``prem`` for the net premium the tariff strikes; a formula of another purpose that
    values the premium on its own bases, a net premium of the reserve, reads it at its
    purpose.  A pricing quantity, never a cash flow.
    """
    return tariff_benefit_pv(purpose) / tariff_annuity(purpose)      # noqa: F821


def prem_inst_pp(t):
    """The premium collected per policy at the start of month t; 0, no premium.

    A product with a premium overrides it with its own per-policy amount, zero in a month
    in which nothing falls due.
    """
    return 0.0


def pols_prem(t):
    """The count the premium is collected from at the start of month t, ``pols_if(t)``.

    A product whose premium is paid by a part of the in-force only (a premium-paying ledger,
    a waiver of premium) overrides it.
    """
    return pols_if(t)                                                # noqa: F821


def premiums(t):
    """Premium income at the **start** of month t, an inflow: ``prem_inst_pp(t) x pols_prem(t)``.

    Not further multiplied by a survival factor: the decrements fall at the end of the
    month, so a policy that leaves in it has already paid what fell due at its start.  Where
    an entry of :func:`account_move_columns` pays into ``premiums`` (a *Zuzahlung*), its
    payment :func:`column_payment` is added; with none, no term is added.
    """
    paid = prem_inst_pp(t) * pols_prem(t)                            # noqa: F821
    if "premiums" in payment_columns():                              # noqa: F821
        return paid + column_payment(t, "premiums")                  # noqa: F821
    return paid


def claim_kinds():
    """The benefit kinds of :func:`claims`, in the order of its total: death, lapse, maturity.

    A product with other kinds overrides the tuple; a kind outside death, lapse and maturity
    is computed by :func:`claims_other`.
    """
    return ("DEATH", "LAPSE", "MATURITY")


def benefit_death_pp(t):
    """What a death in month t pays per claim; 0, no death benefit."""
    return 0.0


def benefit_lapse_pp(t):
    """What a surrender in month t pays per lapsing policy; 0, no surrender value."""
    return 0.0


def benefit_maturity_pp(t):
    """What the end of the term pays per maturing policy in month t; 0, no survival benefit."""
    return 0.0


def claims_other(t, kind):
    """The outgo of a benefit kind other than death, lapse and maturity in month t.

    None in the core: raises ``ValueError`` for any kind.  A product with further kinds
    overrides it with their outgo and keeps the ``ValueError`` for an unknown kind.
    """
    raise ValueError("invalid kind")


def claims(t, kind=None):
    """Benefit outgo in month t, by kind; the total over ``claim_kinds()`` when kind is omitted.

    ``"DEATH"``
        ``benefit_death_pp(t) x pols_death(t)``.

    ``"LAPSE"``
        ``benefit_lapse_pp(t) x pols_lapse(t)``.

    ``"MATURITY"``
        ``benefit_maturity_pp(t) x pols_maturity(t)``.

    Every other kind is :func:`claims_other`, which raises ``ValueError`` for an unknown
    one.  A kind whose per-policy amount is 0 is exactly 0, a published zero rather than a
    missing column.
    """
    if kind == "DEATH":
        return benefit_death_pp(t) * pols_death(t)                  # noqa: F821
    if kind == "LAPSE":
        return benefit_lapse_pp(t) * pols_lapse(t)                   # noqa: F821
    if kind == "MATURITY":
        return benefit_maturity_pp(t) * pols_maturity(t)             # noqa: F821
    if kind is None:
        return sum(claims(t, k) for k in claim_kinds())              # noqa: F821
    return claims_other(t, kind)                                     # noqa: F821


def expense_infl():
    """The annual expense inflation rate, the item ``expense_infl``.

    One house-wide rate for every tariff; without the item ``param`` raises ``KeyError``.  A
    product whose costs inflate otherwise, keying the rate by tariff or cost set, overrides the
    cell with its lookup.
    """
    return param("expense_infl")                                     # noqa: F821


def inflation_years(t):
    """The years the expense inflation has compounded over at month t; ``duration(t)``.

    The completed policy years: the factor counts from issue and steps on the policy
    anniversary, flat across a policy year's twelve months.  A product that inflates
    continuously or from the valuation date overrides this term.
    """
    return duration(t)                                               # noqa: F821


def inflation_factor(t):
    """The expense inflation factor in month t, ``(1 + expense_infl()) ** inflation_years(t)``.

    1.0 where no year has compounded.  It multiplies an expense level quoted at the prices of
    the start of the count.
    """
    return (1.0 + expense_infl()) ** inflation_years(t)              # noqa: F821


def expenses_acq(t):
    """The acquisition expense in month t; 0, none."""
    return 0.0


def expenses_maint(t):
    """The maintenance (administration) expense in month t; 0, none."""
    return 0.0


def expenses_claim(t):
    """The claim handling (per-event) expense in month t; 0, none."""
    return 0.0


def expenses(t):
    """The insurer's own expense outgo in month t, **excluding commission**.

    ``expenses_acq(t) + expenses_maint(t) + expenses_claim(t)``: the acquisition expense,
    the maintenance expense on the policies in force and the expense on the month's claims.
    :func:`commissions` is a line of its own, and :func:`net_cf` subtracts each once.
    """
    return expenses_acq(t) + expenses_maint(t) + expenses_claim(t)   # noqa: F821


def comm_init_rate():
    """The initial commission as a rate on the *Beitragssumme*; 0, no initial commission."""
    return 0.0


def comm_init(t):
    """The initial commission (*Abschlussprovision*) in month t.

    ``comm_init_rate() x beitragssumme() x pols_if(t)`` in the frame's first month on a
    new-business point (:func:`is_new_business`), and 0 otherwise: on an in-force point it
    was paid at conclusion, before the frame opens, also where less than a policy year has
    passed.  0 without reading the *Beitragssumme* where the rate is 0.
    """
    rate = comm_init_rate()                                          # noqa: F821
    if rate == 0.0 or t != t_start() or not is_new_business():       # noqa: F821
        return 0.0
    return rate * beitragssumme() * pols_if(t)                       # noqa: F821


def comm_renew(t):
    """The renewal commission (*Bestandsprovision*) in month t; 0, none."""
    return 0.0


def commissions(t):
    """Commission outgo in month t, ``comm_init(t) + comm_renew(t)``.

    A line of its own beside :func:`expenses`, which excludes it; :func:`net_cf` subtracts
    each once.
    """
    return comm_init(t) + comm_renew(t)                              # noqa: F821


def income_other(t):
    """Income in month t beside the premium (a top-up, a subsidy); 0, none."""
    return 0.0


def annuity_outgo(t):
    """Annuity outgo in month t that is not a kind of :func:`claims`; 0, none."""
    return 0.0


def net_cf(t):
    """The net liability cash flow of month t, **income positive**.

    ``premiums(t) + income_other(t)``, less ``claims(t, kind)`` for each kind of
    ``claim_kinds()`` in turn, less ``annuity_outgo(t)``, ``expenses(t)`` and
    ``commissions(t)``: each outgo subtracted exactly once, the commission apart from the
    expenses.  The library-wide sign; :func:`liability_cf` publishes the same stream
    outgo-positive.  Then the advance benefits :func:`adv_benefit_paid`, where they are not
    0.  Behind them, the payments of the account movements and the further
    exits, :func:`payment_cf` of each column of :func:`payment_columns` but ``premiums``,
    which :func:`premiums` carries; with no entry, no term is added.
    """
    out = premiums(t) + income_other(t)                              # noqa: F821
    for kind in claim_kinds():                                       # noqa: F821
        out = out - claims(t, kind)                                  # noqa: F821
    out = out - annuity_outgo(t) - expenses(t) - commissions(t)      # noqa: F821
    back = prem_deferred_cf(t)                                       # noqa: F821
    if back != 0.0:
        out = out + back
    advance = adv_benefit_paid(t)                                    # noqa: F821
    if advance != 0.0:
        out = out - advance
    for column in payment_columns():                                 # noqa: F821
        if column != "premiums":
            out = out + payment_cf(t, column)                        # noqa: F821
    return out


def liability_cf(t):
    """The same stream as :func:`net_cf`, outgo positive: ``-net_cf(t)`` exactly.

    The orientation a valuation layer consumes: a best-estimate liability is
    ``sum v(t) liability_cf(t)`` over whatever discount curve it supplies.  Published beside
    :func:`net_cf` so the sign convention is verifiable in the frame rather than only in
    prose.
    """
    return -net_cf(t)                                                # noqa: F821


def roll_fwd_tol():
    """The tolerance the ``check_*`` identities close to, the item ``check_tol``.

    A float comparison tolerance, not an actuarial assumption: each check scales it by the
    magnitude of what it compares.  A tariff without the item raises ``KeyError``.
    """
    return param("check_tol")                                        # noqa: F821


def res_prem_pp(t):
    """The reserve premium (*Reserveprämie*) received per policy in force at the start of
    month t; 0.0.

    The premium the tariff's reserve stands on, on the bases of the purpose ``res``: the net
    premium of the reserve or the *Zillmer* premium, never the *Zahlbeitrag*, 0.0 in a
    month in which none falls due.  A hook of the reserve's flows (:func:`res_flow_terms`).
    """
    return 0.0


def res_payment_pp(t):
    """The benefit the tariff pays per policy in force at the start of month t, at that
    start (an annuity instalment in advance); 0.0.

    A hook of the reserve's flows (:func:`res_flow_terms`).
    """
    return 0.0


def res_death_pp(t):
    """The benefit the tariff pays at the end of month t per death in month t; 0.0.

    The guaranteed death benefit of the reserve, which :func:`res_mort_mth` weights.  A hook
    of the reserve's flows (:func:`res_flow_terms`).
    """
    return 0.0


def res_survival_pp(t):
    """The benefit the tariff pays at the end of month t per policy that stays in force over
    month t (the maturity in the last month, an annuity in arrears); 0.0.

    A hook of the reserve's flows (:func:`res_flow_terms`).
    """
    return 0.0


def res_mort_mth(t):
    """The first-order probability of death in month t of the reserve, per policy in force
    at its start; 0.0.

    A hook of the reserve's flows (:func:`res_flow_terms`), read only where a flow of the
    reserve stands in month t or after it.  A product whose reserve has flows overrides it,
    with :func:`res_mort_tariff_mth` where its tariff is annual.
    """
    return 0.0


def res_mort_tariff_mth(t):
    """The annual tariff's probability of death in month t on the bases of the reserve.

    The tariff's annual rate on the bases of the purpose ``res``, ``mort_rate_tariff(t,
    "res")``, in the last month of the policy year (:func:`is_anniv`) and 0.0 in the eleven
    before: the annual tariff, whose death benefit falls at the end of the policy year.
    """
    if not is_anniv(t):                                              # noqa: F821
        return 0.0
    return mort_rate_tariff(t, "res")                                # noqa: F821


def res_lapse_mth(t):
    """The probability of a lapse in month t, of the policies that survive the month's
    deaths; 0.0.

    Read by the reserve's flows with ``options`` alone, the comparison of the
    *Zinszusatzreserve* (:func:`zzr_pp`); the tariff's reserve :func:`res_tariff_pp` reads
    none.  A product that carries a lapse rate overrides it.
    """
    return 0.0


def res_surr_pp(t):
    """The value the tariff pays at the end of month t per lapse in month t; 0.0.

    The guaranteed *Rückkaufswert* of the month, which :func:`res_lapse_mth` weights.  A
    hook of the reserve's flows with ``options`` (:func:`res_flow_terms`).
    """
    return 0.0


def res_capital_mth(t):
    """The probability of the capital election (*Kapitalwahl*) in month t, of the policies
    that survive the month's deaths and lapses; 0.0.

    Read by the reserve's flows with ``options`` alone, as :func:`res_lapse_mth`.  A product
    that carries a probability of the capital election overrides it.
    """
    return 0.0


def res_capital_pp(t):
    """The capital the tariff pays at the end of month t per capital election in month t;
    0.0.

    A hook of the reserve's flows with ``options`` (:func:`res_flow_terms`).
    """
    return 0.0


def res_flow_terms(options):
    """The flows of the tariff's reserve over the frame, one triple per month
    ``t_start() .. proj_len() - 1``: ``(start, end, stay)``.

    Per policy in force at the start of month t: ``start`` the payment at the start of the
    month, ``res_payment_pp(t) - res_prem_pp(t)``; ``end`` the expected payments at its end,
    the death benefit times :func:`res_mort_mth`, with ``options`` the surrender value times
    the lapse of the survivors (:func:`res_lapse_mth`) and the capital times the election of
    those who stay (:func:`res_capital_mth`), and the survival benefit times the
    probability of staying in force; ``stay`` that probability, ``(1 - q)``, with
    ``options`` ``(1 - q)(1 - w)(1 - c)``.  Without ``options`` the reserve's decrement is
    death alone.  Built from the last month back: a month whose end payments are 0.0 and
    after which no flow stands reads no probability, its ``end`` 0.0 and its ``stay`` 1.0.
    """
    terms = []
    later = False
    for t in range(proj_len() - 1, t_start() - 1, -1):               # noqa: F821
        start = res_payment_pp(t) - res_prem_pp(t)
        death = res_death_pp(t)
        survival = res_survival_pp(t)
        surr = res_surr_pp(t) if options else 0.0
        capital = res_capital_pp(t) if options else 0.0
        paid = death != 0.0 or survival != 0.0 or surr != 0.0 or capital != 0.0
        if not (later or paid):
            terms.append((start, 0.0, 1.0))
        else:
            q = res_mort_mth(t)
            end = q * death
            stay = 1.0 - q
            if options:
                w = res_lapse_mth(t)
                end = end + stay * w * surr
                stay = stay * (1.0 - w)
                c = res_capital_mth(t)
                end = end + stay * c * capital
                stay = stay * (1.0 - c)
            end = end + stay * survival
            terms.append((start, end, stay))
        later = later or paid or start != 0.0
    terms.reverse()
    return tuple(terms)


def res_has_flows(options):
    """Whether the tariff's reserve has a flow in some month of the frame: a ``start`` or an
    ``end`` of :func:`res_flow_terms` not 0.0."""
    return any(start != 0.0 or end != 0.0
               for start, end, _stay in res_flow_terms(options))


def res_values(rate, options):
    """The prospective values per policy of the reserve's flows over the frame, at the annual
    interest ``rate``: one value per month ``t_start() .. proj_len() - 1``.

    The value at the start of month t, before its payments, of the flows of month t and
    after, per policy in force then, by the recursion from the end of the frame back,
    ``V(t) = start + v (end + stay V(t + 1))`` with ``V(proj_len()) = 0`` and the monthly
    discount ``v = (1 + rate) ** (-1 / 12)`` (:func:`res_flow_terms`).
    """
    v = (1.0 + rate) ** (-1.0 / 12)
    values = []
    value = 0.0
    for start, end, stay in reversed(res_flow_terms(options)):
        value = start + v * (end + stay * value)
        values.append(value)
    values.reverse()
    return tuple(values)


def res_from_mth():
    """The first month of the frame in which the tariff's reserve and the
    *Zinszusatzreserve* stand: ``t_start()``.

    A product whose reserve on the core's hooks is the reserve of a phase alone (the
    payout of a deferred annuity whose deferment is an account) overrides it with the first
    month of that phase; :func:`res_tariff_pp` and :func:`zzr_pp` are 0.0 before it.
    """
    return t_start()                                                 # noqa: F821


def res_by_account(t):
    """Whether the tariff's reserve in month t is an account per policy,
    :func:`res_account_pp`, and not the prospective value of the hooks' flows: False.

    A hook: a product whose reserve in the deferment is its account (an account rolled
    forward retrospectively) overrides it with the months of that phase.
    """
    return False


def res_account_pp(t):
    """The account per policy that is the tariff's reserve at the start of month t; 0.0.

    A hook, read by :func:`res_tariff_pp` where :func:`res_by_account` is true and by
    :func:`res_guar_capital_pp` at ``t_start()``, the account at the valuation date.
    """
    return 0.0


def res_guar_capital_pp(t):
    """The guaranteed capital per policy at the start of month t, before its payments.

    The account at the valuation date, ``res_account_pp(t_start())``, and the reserve
    premiums :func:`res_prem_pp` of the months before t, each credited at the start of its
    month, rolled forward at the interest of the purpose ``res`` on the month grid,
    ``(1 + int_rate("res")) ** (1 / 12)`` a month; no death and no lapse are taken from it,
    and no surplus is credited.  The capital the account guarantees at *Rentenbeginn*,
    :func:`res_capital_annuity_pp_mth`.
    """
    if t <= t_start():                                               # noqa: F821
        return res_account_pp(t_start())                             # noqa: F821
    return ((res_guar_capital_pp(t - 1) + res_prem_pp(t - 1))
            * (1.0 + int_rate("res")) ** (1.0 / 12))                 # noqa: F821


def res_capital_annuity_pp_mth(t):
    """The guaranteed annuity a month that the guaranteed capital buys, before the share
    annuitised and the escalation.

    On a point whose annuity lies ahead the guaranteed capital at *Rentenbeginn*,
    :func:`res_guar_capital_pp` at the month of the start, times the guaranteed
    *Rentenfaktor* :func:`rf_guar` per 10 000 euros; on a point in payment at the valuation
    date its stated guaranteed annuity :func:`payout_guar_pp_mth`; 0.0 on a point without a
    *Rentenbeginn* and behind the frame.  What an account product's override of
    :func:`res_guar_pp_mth` reads.
    """
    if is_payout_init():                                             # noqa: F821
        return payout_guar_pp_mth(t)                                 # noqa: F821
    if not has_annuity_start():                                      # noqa: F821
        return 0.0
    start = annuity_start_mth() - clock_offset_mth()                 # noqa: F821
    if start > proj_len():                                           # noqa: F821
        return 0.0
    return res_guar_capital_pp(start) * rf_guar() / 10000.0          # noqa: F821


def res_endowment_values(end):
    """The value per policy in force at the start of each month ``t_start() .. end`` of 1
    paid at the start of month ``end`` to the policies then in force, on the reserve's
    bases: discounted at the interest of the purpose ``res`` on the month grid,
    ``v = (1 + int_rate("res")) ** (-1 / 12)`` a month, and weighted by the probability of
    staying in force on the reserve's death probability :func:`res_mort_mth` alone, no lapse
    and no election; a tuple indexed by ``t - t_start()``, 1.0 at ``end``.

    What a product reads where a guaranteed sum falls due at a fixed month, the value of a
    guarantee at maturity (the Indexpolice's ``res_guar``); an empty tuple where ``end`` lies
    before ``t_start()``.
    """
    if end < t_start():                                              # noqa: F821
        return ()
    v = (1.0 + int_rate("res")) ** (-1.0 / 12)                       # noqa: F821
    value = 1.0
    values = [value]
    for t in range(end - 1, t_start() - 1, -1):                      # noqa: F821
        value = v * (1.0 - res_mort_mth(t)) * value
        values.append(value)
    values.reverse()
    return tuple(values)


def res_tariff_pp(t):
    """The tariff's reserve per policy in force at the start of month t, before its payments.

    The prospective value of the reserve's flows (:func:`res_flow_terms`, decrement death
    alone) at the interest of the purpose ``res``, :func:`res_values`; the account
    :func:`res_account_pp` in a month where the reserve is an account (:func:`res_by_account`);
    0.0 outside the frame, before :func:`res_from_mth` and where the reserve has no flow,
    without reading the interest.
    """
    if t < res_from_mth() or t >= proj_len():                        # noqa: F821
        return 0.0
    if res_by_account(t):
        return res_account_pp(t)
    if not res_has_flows(False):
        return 0.0
    return res_values(int_rate("res"), False)[t - t_start()]         # noqa: F821


def res_pols(t):
    """The count the reserve per policy is weighted by in month t, :func:`pols_if`."""
    return pols_if(t)                                                # noqa: F821


def res_tariff(t):
    """The *Deckungskapital* on the tariff's own bases at month t.

    A result column of the schema of the result tables: ``res_tariff_pp(t) x res_pols(t)``,
    the reserve per policy at the start of the month times the policies in force then,
    0.0 without reading the count where the reserve per policy is 0.0, as on every point
    of a product whose hooks give the reserve no flow; and the reserve of the lives in claim,
    :func:`res_claim`, added where it is not 0.0.  It enters no other cell.
    """
    pp = res_tariff_pp(t)
    active = 0.0 if pp == 0.0 else pp * res_pols(t)
    claim = res_claim(t)
    if claim == 0.0:
        return active
    return active + claim


def zzr_ref_rate():
    """The *Referenzzins* of § 5 Abs. 3 DeckRV, a rate a year: the item ``zzr_ref_rate`` of
    the core file, a parameter of the run, the same for every tariff."""
    return param("zzr_ref_rate")                                     # noqa: F821


def zzr_years():
    """The years ahead in which the *Zinszusatzreserve* reads the *Referenzzins*, § 5 Abs. 4
    DeckRV: the item ``zzr_years`` of the core file."""
    return param("zzr_years")                                        # noqa: F821


def zzr_window_mth():
    """The months ahead in which the *Zinszusatzreserve* reads the *Referenzzins*,
    ``12 * zzr_years()``."""
    return 12 * zzr_years()


def zzr_int_rate():
    """The interest of the *Zinszusatzreserve* in the months of its window: the minimum of
    the interest of the reserve, ``int_rate("res")``, and the *Referenzzins*."""
    return min(int_rate("res"), zzr_ref_rate())                      # noqa: F821


def zzr_values():
    """The reserve of the *Zinszusatzreserve* per policy over the frame, one value per month
    ``t_start() .. proj_len() - 1``.

    The value at the start of month t, before its payments, of the reserve's flows with
    ``options`` (:func:`res_flow_terms`, lapse and capital election where the product
    carries them), discounted for the :func:`zzr_window_mth` months from month t on at
    :func:`zzr_int_rate` and after them at the interest of the reserve: the flows of the
    window month by month, and at its end, where the frame runs beyond it, the value there at
    the interest of the reserve, ``res_values(int_rate("res"), True)``.  Each month's window
    starts at that month, as the reserve of every valuation date reads the next fifteen
    years from that date.
    """
    v = (1.0 + zzr_int_rate()) ** (-1.0 / 12)
    terms = res_flow_terms(True)
    after = res_values(int_rate("res"), True)                        # noqa: F821
    window = zzr_window_mth()
    values = []
    for i in range(len(terms)):
        last = min(i + window, len(terms))
        value = 0.0
        disc = 1.0
        for start, end, stay in terms[i:last]:
            value = value + disc * (start + v * end)
            disc = disc * v * stay
        if last < len(terms):
            value = value + disc * after[last]
        values.append(value)
    return tuple(values)


def zzr_pp(t):
    """The *Zinszusatzreserve* per policy in force at the start of month t (§ 5 Abs. 4
    DeckRV).

    Where the *Referenzzins* lies below the interest of the reserve, the reserve with the
    *Referenzzins* in the next fifteen years and the interest of the reserve after them,
    :func:`zzr_values`, less the reserve at the interest of the reserve on the same flows and
    probabilities, ``res_values(int_rate("res"), True)``: both with lapse and capital
    election where the product carries them, the same reserve premium and the same
    surrender value.  0.0 outside the frame, before :func:`res_from_mth`, where the reserve
    has no flow, without reading the interest, and where the *Referenzzins* is not below the
    interest of the reserve, without reading the window.
    """
    if t < res_from_mth() or t >= proj_len():                        # noqa: F821
        return 0.0
    if not res_has_flows(True):
        return 0.0
    if not zzr_int_rate() < int_rate("res"):                         # noqa: F821
        return 0.0
    i = t - t_start()                                                # noqa: F821
    return zzr_values()[i] - res_values(int_rate("res"), True)[i]    # noqa: F821


def zzr(t):
    """The *Zinszusatzreserve* at month t.

    A result column of the schema of the result tables: ``zzr_pp(t) x res_pols(t)``, the
    *Zinszusatzreserve* per policy at the start of the month times the policies in force
    then, 0.0 without reading the count where it is 0.0 per policy; and the
    *Zinszusatzreserve* of the lives in claim, :func:`zzr_claim`, added where it is not 0.0.
    It enters no other cell: not the reserve, not the surrender value, not the reserve
    premium.
    """
    pp = zzr_pp(t)
    active = 0.0 if pp == 0.0 else pp * res_pols(t)
    claim = zzr_claim(t)
    if claim == 0.0:
        return active
    return active + claim


def zzr_claim(t):
    """The *Zinszusatzreserve* of the lives in claim at month t (§ 5 Abs. 4 DeckRV); 0.0.

    A hook beside :func:`res_claim`: a product that values its lives in claim in ledgers of
    their own overrides it with their reserve at the *Referenzzins* for the next fifteen
    years and the interest of the reserve after them, less their reserve at the interest of
    the reserve, where the *Referenzzins* lies below it; :func:`zzr` adds it.
    """
    return 0.0


def claims_partial(t):
    """The partial payouts of month t (*Teilauszahlung*, withdrawal, call of capital); 0.

    A result column of the schema of the result tables: a product that carries the column
    publishes this cell, zero in every month, but where an entry of the account movements or
    the further exits pays into it (:func:`payment_columns`), the payment
    :func:`column_payment`.
    """
    if "claims_partial" in payment_columns():                         # noqa: F821
        return column_payment(t, "claims_partial")                    # noqa: F821
    return 0.0


def claims_rider(t):
    """The benefits of the riders (*Zusatzbausteine*) in month t, ``rider_claims(t)``.

    A result column of the schema of the result tables: a product that carries the column
    publishes this cell, the total of the riders' benefit streams, zero in every month
    where no rider has a benefit, as in the core.  It enters no other cell: not
    :func:`claims`, not :func:`net_cf`, no check.
    """
    return rider_claims(t)                                           # noqa: F821


def loan_cf(t):
    """The cash flow of the policy loan (*Policendarlehen*) in month t; 0.

    A result column of the schema of the result tables, which no formula computes yet:
    a product that carries the column publishes this cell, zero in every month.
    """
    return 0.0


def claims_commutation(t):
    """The commutations (*Abfindung*) of month t, of a small annuity or after a death; 0.

    A result column of the schema of the result tables, which no formula computes yet:
    a product that carries the column publishes this cell, zero in every month.
    A product that pays the kind already publishes a column of this label from its own
    claim kind and does not read this cell.
    """
    return 0.0


def claims_annuity(t):
    """The guaranteed annuity payments of month t, ``payout_guar_inst_pp(t) * pols_payout(t)``.

    A result column of the schema of the result tables: a product that carries the column
    publishes this cell, the instalment of the payout phase times the count in payment, zero
    in every month on the neutral hook :func:`payout_guar_pp`, without a question asked.
    A product that pays the kind already publishes a column of this label from its own
    claim kind and does not read this cell.
    """
    inst = payout_guar_inst_pp(t)                                    # noqa: F821
    if inst == 0.0:
        return 0.0
    return inst * pols_payout(t)                                     # noqa: F821


def claims_annuity_bonus(t):
    """The annuity paid from surplus in month t, ``payout_sur_inst_pp(t) * pols_payout(t)``.

    A result column of the schema of the result tables: a product that carries the column
    publishes this cell, zero in every month on the neutral hook :func:`payout_sur_pp`,
    without a question asked.
    """
    inst = payout_sur_inst_pp(t)                                     # noqa: F821
    if inst == 0.0:
        return 0.0
    return inst * pols_payout(t)                                     # noqa: F821


def claims_guarantee(t):
    """The payments of the guarantee period after a death in month t,
    ``payout_guar_inst_pp(t) * pols_guar_runoff(t)``.

    A result column of the schema of the result tables: a product that carries the column
    publishes this cell, zero in every month on the neutral hook :func:`payout_guar_pp`,
    without a question asked.
    A product that pays the kind already publishes a column of this label from its own
    claim kind and does not read this cell.
    """
    inst = payout_guar_inst_pp(t)                                    # noqa: F821
    if inst == 0.0:
        return 0.0
    return inst * pols_guar_runoff(t)                                # noqa: F821


def claims_survivor(t):
    """The survivors' annuities of month t, ``(survivor_guar_inst_pp(t) +
    survivor_sur_inst_pp(t)) * pols_survivor(t)``.

    A result column of the schema of the result tables: a product that carries the column
    publishes this cell, zero in every month on the neutral hooks of the amounts, without a
    question asked.  A product that pays the kind already publishes a column of this label
    from its own claim kind and does not read this cell.
    """
    inst = survivor_guar_inst_pp(t) + survivor_sur_inst_pp(t)        # noqa: F821
    if inst == 0.0:
        return 0.0
    return inst * pols_survivor(t)                                   # noqa: F821


def transfer_in(t):
    """The capital received from another provider (*Anbieterwechsel*) in month t; 0.

    A result column of the schema of the result tables: a product that carries the column
    publishes this cell, zero in every month, but where an entry of the account movements or
    the further exits pays into it (:func:`payment_columns`), the payment
    :func:`column_payment`.
    """
    if "transfer_in" in payment_columns():                         # noqa: F821
        return column_payment(t, "transfer_in")                    # noqa: F821
    return 0.0


def transfer_out(t):
    """The capital paid out in month t by a transfer to another provider or by a
    *Versorgungsausgleich*; 0.

    A result column of the schema of the result tables: a product that carries the column
    publishes this cell, zero in every month, but where an entry of the account movements or
    the further exits pays into it (:func:`payment_columns`), the payment
    :func:`column_payment`.
    """
    if "transfer_out" in payment_columns():                         # noqa: F821
        return column_payment(t, "transfer_out")                    # noqa: F821
    return 0.0


def fees_event(t):
    """The fees charged per event in month t; 0.

    A result column of the schema of the result tables: a product that carries the column
    publishes this cell, zero in every month, but where an entry of the account movements or
    the further exits pays into it (:func:`payment_columns`), the payment
    :func:`column_payment`.
    """
    if "fees_event" in payment_columns():                         # noqa: F821
        return column_payment(t, "fees_event")                    # noqa: F821
    return 0.0


def bwr_alloc(t):
    """The *Bewertungsreserven* allocated in month t; 0.

    A result column of the schema of the result tables, which no formula computes yet:
    a product that carries the column publishes this cell, zero in every month.
    """
    return 0.0


def deferral_stock_init_pp():
    """The deferred premiums (*gestundete Beiträge*) per policy at the valuation date; 0.0.

    A hook of the deferral stock: a product that computes the deferral overrides it with the
    value of the column ``deferred_prem_pp_init``.
    """
    return 0.0


def deferral_due_inst_pp(t):
    """The instalment per policy that would fall due in month t and does not flow because of
    the deferral; 0.0.

    A hook of the deferral stock: a product that computes the deferral overrides it with the
    premium of the instalment, in a month in which one falls due in the state ``deferred``.
    """
    return 0.0


def deferral_from_pause():
    """Whether a premium pause (*Beitragspause*) is settled like an interest-free deferral;
    ``False``.

    A hook: where it holds, the state ``paused`` feeds the deferral stock and is repaid over
    :func:`deferral_pause_repay_months` months after the pause.
    """
    return False


def deferral_pause_repay_months():
    """The months over which a pause settled as a deferral is repaid; 1.

    A hook, read where :func:`deferral_from_pause` holds and the state is ``paused``.
    """
    return 1


def deferral_bears_interest():
    """Whether the deferral stock bears interest: the model point's ``deferral_interest``, 0 or 1.

    Any other value raises a ``ValueError``.
    """
    v = int(model_point()["deferral_interest"])                      # noqa: F821
    if v not in (0, 1):
        raise ValueError("invalid deferral_interest")
    return v


def deferral_repay_months():
    """The months in which the deferral stock is repaid: the model point's
    ``deferral_instalments_left``, not negative; 0 means one amount in the first month.

    A negative value raises a ``ValueError``.
    """
    v = int(model_point()["deferral_instalments_left"])              # noqa: F821
    if v < 0:
        raise ValueError("invalid deferral_instalments_left")
    return v


def deferral_growth_mth():
    """The monthly accrual factor of the deferral stock: ``(1 + int_rate("res")) ** (1 / 12)``
    where :func:`deferral_bears_interest` is 1, else 1.0; 1.0 for a pause settled as a deferral.
    """
    if deferral_from_pause() and prem_status() == "paused":         # noqa: F821
        return 1.0
    if deferral_bears_interest() == 1:                               # noqa: F821
        return (1.0 + int_rate("res")) ** (1.0 / 12.0)               # noqa: F821
    return 1.0


def deferral_repay_from_mth():
    """The first month of the repayment, on the scale of :func:`duration_mth`:
    ``duration_m_init()`` plus the months the deferral still runs where the state is
    ``deferred`` (the pause's months for a pause settled as a deferral), else plus 0.
    """
    if deferral_from_pause() and prem_status() == "paused":         # noqa: F821
        return duration_m_init() + pause_m_left()                    # noqa: F821
    left = deferral_m_left() if prem_status() == "deferred" else 0   # noqa: F821
    return duration_m_init() + left                                  # noqa: F821


def deferral_repay_to_mth():
    """The first month after the repayment: :func:`deferral_repay_from_mth` plus the months of
    repayment, at least one."""
    if deferral_from_pause() and prem_status() == "paused":         # noqa: F821
        months = deferral_pause_repay_months()                       # noqa: F821
    else:
        months = deferral_repay_months()                             # noqa: F821
    return deferral_repay_from_mth() + max(months, 1)                # noqa: F821


def deferral_stock_any():
    """Whether a deferral stock can stand in the frame: an opening stock, a running deferral,
    or a pause settled as a deferral that still runs."""
    if deferral_stock_init_pp() > 0.0:                               # noqa: F821
        return True
    if prem_status() == "deferred" and deferral_m_left() > 0:        # noqa: F821
        return True
    return (deferral_from_pause() and prem_status() == "paused"        # noqa: F821
            and pause_m_left() > 0)


def deferral_repaid_of_pp(t, pre):
    """The repayment of month t out of the stock ``pre`` before it, per policy.

    0.0 outside the months ``deferral_repay_from_mth() <= duration_mth(t) <
    deferral_repay_to_mth()``, else ``pre`` over the months left in the window, so that the
    last instalment clears the stock.  No look at another month.
    """
    m = duration_mth(t)                                              # noqa: F821
    if m < deferral_repay_from_mth() or m >= deferral_repay_to_mth():  # noqa: F821
        return 0.0
    return pre / (deferral_repay_to_mth() - m)                       # noqa: F821


def deferral_stock_pp(t):
    """The deferral stock per policy at the end of month t.

    Before :func:`t_start` the opening stock; 0.0 where no stock can stand, and from the end of
    the repayment on.  Else the stock of the month before accrued at :func:`deferral_growth_mth`
    plus :func:`deferral_due_inst_pp`, less the repayment of the month.
    """
    if t < t_start():                                                # noqa: F821
        return deferral_stock_init_pp()                              # noqa: F821
    if not deferral_stock_any():                                     # noqa: F821
        return 0.0
    if duration_mth(t) >= deferral_repay_to_mth():                   # noqa: F821
        return 0.0
    pre = deferral_stock_pp(t - 1) * deferral_growth_mth() + deferral_due_inst_pp(t)  # noqa: F821
    return pre - deferral_repaid_of_pp(t, pre)                       # noqa: F821


def deferral_repaid_pp(t):
    """The repayment of the deferral stock collected per policy in month t; 0.0 before
    :func:`t_start` and where no stock can stand."""
    if t < t_start() or not deferral_stock_any():                    # noqa: F821
        return 0.0
    pre = deferral_stock_pp(t - 1) * deferral_growth_mth() + deferral_due_inst_pp(t)  # noqa: F821
    return deferral_repaid_of_pp(t, pre)                             # noqa: F821


def prem_deferred_cf(t):
    """The back payment of the deferred premiums (*Stundung*) in month t:
    ``deferral_repaid_pp(t) * pols_prem(t)``; 0.0 while no product overrides the two hooks of
    the stock.

    A result column of the schema of the result tables; it enters :func:`net_cf` as income and
    :func:`check_net_cf_resid` on the rebuilt side.  Who is relieved of the premium
    (:func:`pols_prem`) does not repay either.
    """
    return deferral_repaid_pp(t) * pols_prem(t)                      # noqa: F821


def claims_lump_sum(t):
    """The one-off benefits of month t: a capital benefit, an immediate aid; 0.

    A result column of the schema of the result tables, which no formula computes yet:
    a product that carries the column publishes this cell, zero in every month.
    """
    return 0.0


def res_claim(t):
    """The *Deckungsrückstellung* of the lives in claim at month t, the benefits in payment;
    0.0.

    A result column of the schema of the result tables and a hook: a product that keeps its
    lives in claim in ledgers of their own (cohorts by the months since the onset, a run-off)
    overrides it with their reserve on the tariff's bases, which :func:`res_tariff` adds to
    the reserve of the lives :func:`res_pols` counts; a product that carries the column and
    computes no such reserve publishes this cell, zero in every month.
    """
    return 0.0


def pols_paid_up(t):
    """The count of paid-up contracts at month t; 0.

    A result column of the schema of the result tables, which no formula computes yet:
    a product that carries the column publishes this cell, zero in every month.
    """
    return 0.0


def result_cf_columns():
    """The columns of :func:`result_cf` in their order, as ``(label, cell)`` pairs.

    Each cell is a function of the month ``t``.  The default is the statement the core's own
    cells make: ``pols_if``, ``premiums``, one ``claims_<kind>`` column per kind of
    ``claim_kinds()`` in its order (the kind in lower case), ``expenses``, ``commissions``,
    ``net_cf`` and ``liability_cf``, and behind them the pairs of
    :func:`result_cf_added_columns`.  A product whose statement has other lines overrides the
    tuple; a column that is not a cell of ``t`` alone is a lambda of ``t``.
    """
    claim_columns = tuple(("claims_" + kind.lower(),
                           lambda t, kind=kind: claims(t, kind))     # noqa: F821
                          for kind in claim_kinds())                 # noqa: F821
    return (("pols_if", pols_if), ("premiums", premiums)            # noqa: F821
            ) + claim_columns + (
            ("expenses", expenses), ("commissions", commissions),    # noqa: F821
            ("net_cf", net_cf), ("liability_cf", liability_cf),      # noqa: F821
            *result_cf_added_columns())                              # noqa: F821


def result_cf_added_columns():
    """The columns appended behind the core's statement in :func:`result_cf_columns`; none.

    ``(label, cell)`` pairs as those of the statement, each cell a function of the month
    ``t``.  A product that takes the core's statement and publishes further columns behind
    it overrides this tuple and leaves the statement as it is; a product with a statement
    of its own names every column in its override of :func:`result_cf_columns`.  The name
    ends in ``_columns`` as that of every tuple of pairs: the runner releases a point's cached
    tuples by that ending, since their cells refer back to the point.
    """
    return ()


def result_cf():
    """The table of cash flows by policy month t, ``t_start() .. proj_len() - 1``.

    One column per pair of :func:`result_cf_columns`, in its order, each the cell evaluated
    at every month of the frame; ``pols_if`` is the start-of-month count, the weight on every
    cash flow of the same row.  The frame runs contiguously and stops: there is no
    ``t = proj_len()`` row.
    """
    ts = list(range(t_start(), proj_len()))                          # noqa: F821
    frame = pd.DataFrame(                                            # noqa: F821
        {label: [cell(t) for t in ts] for label, cell in result_cf_columns()},  # noqa: F821
        index=ts)
    frame.index.name = "t"
    return frame


def result_cf_dict():
    """:func:`result_cf` as plain dicts by column, ``{label: {t: value}}``.

    The frame's columns in its order, each keyed by the month ``t`` of the frame's index,
    the values the frame's own, as Python scalars from ``tolist()``.  Built once per point;
    :func:`check_net_cf_resid` reads it instead of a pandas row per month.  The frame stays
    the published output.
    """
    frame = result_cf()                                              # noqa: F821
    ts = frame.index.tolist()
    return {label: dict(zip(ts, frame[label].tolist())) for label in frame.columns}


def result_cf_counts():
    """The count columns of :func:`result_cf` taken at each year's start: ``pols_if``.

    :func:`result_cf_annual` takes them at the policy year's start rather than summing them.
    A product whose frame carries a further count overrides the tuple.
    """
    return ("pols_if",)


def result_cf_annual():
    """:func:`result_cf` summed into policy years, indexed by the 1-based ``policy_year``.

    A regrouping of the monthly frame and never a second projection: every cash flow column
    is the sum of its policy year's months, while each column of ``result_cf_counts()`` is
    the count at the year's **start** and stands first, in that order, which is the only
    reading under which a count and a flow can share a row.
    """
    df = result_cf()                                                 # noqa: F821
    years = pd.Series([duration(t) + 1 for t in df.index],           # noqa: F821
                      index=df.index, name="policy_year")
    counts = list(result_cf_counts())                                # noqa: F821
    out = df.drop(columns=counts).groupby(years).sum()
    for i, column in enumerate(counts):
        out.insert(i, column, df[column].groupby(years).first())
    return out


def result_pols_columns():
    """The columns of :func:`result_pols` in their order, as ``(label, cell)`` pairs; none.

    A product that publishes its policy counts, rates and per-policy amounts beside the cash
    flows overrides the tuple; each cell is a function of the month ``t``.
    """
    return ()


def result_pols():
    """The table of :func:`result_pols_columns` by policy month t from ``t_start()``.

    The same monthly frame as :func:`result_cf`, one column per pair, in its order.
    """
    ts = list(range(t_start(), proj_len()))                          # noqa: F821
    frame = pd.DataFrame(                                            # noqa: F821
        {label: [cell(t) for t in ts] for label, cell in result_pols_columns()},  # noqa: F821
        index=ts)
    frame.index.name = "t"
    return frame


def result_states_columns():
    """The columns of :func:`result_states` in their order, as ``(label, cell)`` pairs; none.

    A product with a multi-state ledger that publishes its states, transitions and rates
    beside the cash flows overrides the tuple; each cell is a function of the month ``t``.
    """
    return ()


def result_states():
    """The table of :func:`result_states_columns` by policy month t from ``t_start()``.

    The same monthly frame as :func:`result_cf`, one column per pair, in its order.
    """
    ts = list(range(t_start(), proj_len()))                          # noqa: F821
    frame = pd.DataFrame(                                            # noqa: F821
        {label: [cell(t) for t in ts] for label, cell in result_states_columns()},  # noqa: F821
        index=ts)
    frame.index.name = "t"
    return frame


def net_cf_income_columns():
    """The income columns :func:`check_net_cf_resid` adds from the frame: ``premiums``.

    The first is the start of the rebuilt cash flow and the rest are added to it in order.
    """
    return ("premiums",)


def net_cf_outgo_columns():
    """The outgo columns of :func:`result_cf` that :func:`check_net_cf_resid` subtracts.

    One ``claims_<kind>`` column per kind of ``claim_kinds()`` in its order, then
    ``expenses`` and ``commissions``, each subtracted once: :func:`expenses` excludes the
    commission.
    """
    return tuple("claims_" + kind.lower()                            # noqa: F821
                 for kind in claim_kinds()) + ("expenses", "commissions")  # noqa: F821


def check_net_cf_resid(t):
    """The cash flow statement's residual in month t; zero everywhere.

    ``net_cf`` less the cash flow rebuilt **from :func:`result_cf`'s own published columns**
    rather than from the cells behind them: the columns of ``net_cf_income_columns()``
    added left to right, less each column of ``net_cf_outgo_columns()`` in turn, then each
    column of :func:`payment_columns` that neither names, added where it is a column of
    :func:`payment_income_columns` and subtracted where it is not; so an entry of the account
    movements or the further exits closes the identity without a change here.  Reading the
    frame is the point: the identity then holds of what the model publishes, so a column
    dropped, renamed or mis-signed on the way into the frame, or a benefit kind missing from
    the statement, fails here.  The columns are read through :func:`result_cf_dict`, the
    frame's own values, at month t; a month outside the frame raises ``KeyError``.
    """
    columns = result_cf_dict()                                       # noqa: F821
    income = net_cf_income_columns()                                 # noqa: F821
    rebuilt = columns[income[0]][t]
    for label in income[1:]:
        rebuilt = rebuilt + columns[label][t]
    outgo = net_cf_outgo_columns()                                   # noqa: F821
    for label in outgo:
        rebuilt = rebuilt - columns[label][t]
    if ("prem_deferred_cf" in columns and "prem_deferred_cf" not in income
            and "prem_deferred_cf" not in payment_columns()):        # noqa: F821
        rebuilt = rebuilt + columns["prem_deferred_cf"][t]
    for label in payment_columns():                                  # noqa: F821
        if label in income or label in outgo:
            continue
        if label in payment_income_columns():                         # noqa: F821
            rebuilt = rebuilt + columns[label][t]
        else:
            rebuilt = rebuilt - columns[label][t]
    return float(columns["net_cf"][t] - rebuilt)


def check_net_cf_scale(t):
    """The magnitude :func:`check_net_cf` scales the tolerance by in month t; 1, absolute."""
    return 1.0


def check_net_cf_tol(t):
    """The tolerance of :func:`check_net_cf` in month t: ``roll_fwd_tol()`` times the scale."""
    return roll_fwd_tol() * check_net_cf_scale(t)                    # noqa: F821


def check_net_cf():
    """True when the cash flow statement reconciles in every projected month.

    **The library's first ruling**: every model publishes the identity that reconstructs
    ``net_cf(t)`` from its own statement's published parts, so that the headline number of a
    cash flow model is not the one quantity nothing checks.  No argument, one bool over
    ``t_start() .. proj_len() - 1``, each ``abs(check_net_cf_resid(t))`` within
    ``check_net_cf_tol(t)``; :func:`check_net_cf_resid` gives the signed residual of the
    month that failed.
    """
    return all(abs(check_net_cf_resid(t)) <= check_net_cf_tol(t)     # noqa: F821
               for t in range(t_start(), proj_len()))                # noqa: F821


# ---------------------------------------------------------------------------
# References

types = ("Module", "types")
