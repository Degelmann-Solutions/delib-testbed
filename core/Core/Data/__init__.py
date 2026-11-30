# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The shared input cells; a product's ``Data`` inherits them as ``CoreData``.

Input files stay the product's own: the product's ``Data`` reads them relative to the
product's model folder.  Each reader has a dict cell ``<reader>_dict()`` beside it, the
same table as plain dicts built once per model, which the projection's lookups read.
"""

from modelx.serialize.jsonvalues import *

_formula = None

_bases = []

_allow_none = None

_spaces = []

# ---------------------------------------------------------------------------
# Cells

def input_dir():
    """The directory holding the product's input CSVs: its model folder's parent.

    Resolved at run time from where the product's model was read, so a core cell reads
    the product's own input files.
    """
    return _model.path.parent                                        # noqa: F821


def model_point_table():
    """The model point table, read from the product's ``model_point_file``, by ``point_id``."""
    return pd.read_csv(                                              # noqa: F821
        input_dir() / model_point_file, index_col="point_id")        # noqa: F821


def schema_paths():
    """The files of the schema of the model points: ``{role: path}``.

    ``"columns"`` is the description of the common columns, ``schema_columns.csv`` beside
    the core's loaders, and ``"values"`` the value lists every class shares,
    ``schema_values.csv`` there; both are found as the core parameter file is, through the
    product's ``CoreData`` space folder.  ``"class_columns"`` is the description of the
    columns of the product's own, ``schema_columns.csv`` in the product folder, in the
    columns of the core's file, and ``"class_values"`` the value lists of the product's
    class, ``schema_values.csv`` there: a list whose values the schema gives per class, or
    the list of a column of the product's own, lies with the product, the core naming no
    product.  The files are read by these fixed names, without a filename Reference.
    """
    return {"columns": _model.path / "CoreData" / "schema_columns.csv",   # noqa: F821
            "values": _model.path / "CoreData" / "schema_values.csv",     # noqa: F821
            "class_columns": input_dir() / "schema_columns.csv",
            "class_values": input_dir() / "schema_values.csv"}


def schema_rows():
    """The data rows of each schema file as text: ``{role: [{header: field}, ...]}``.

    Each file of ``schema_paths()`` read once per model as text (``dtype=str``,
    ``keep_default_na=False``) and without a header, as the parameter files are.  Raises
    ``ValueError`` naming the file for one that is missing or cannot be parsed, for a header
    other than the role's columns and for a row with fewer fields than the header.
    """
    headers = {
        "columns": ["column", "group", "kind", "type", "min", "above", "max", "values",
                    "empty", "neutral", "meaning", "provenance"],
        "values": ["list", "value", "provenance"],
        "class_values": ["list", "value", "provenance"]}
    headers["class_columns"] = headers["columns"]
    rows = {}
    for role, path in schema_paths().items():
        try:
            table = pd.read_csv(path, header=None, dtype=str,         # noqa: F821
                                keep_default_na=False).values.tolist()
        except (OSError, ValueError) as error:
            raise ValueError(f"schema file {path} cannot be read: {error}") from None
        if table[0] != headers[role]:
            raise ValueError(
                f"schema file {path} has the columns {table[0]}, not {headers[role]}")
        for fields in table[1:]:
            if not all(isinstance(field, str) for field in fields):
                raise ValueError(f"schema file {path} has a row with too few fields: {fields}")
        rows[role] = [dict(zip(table[0], fields)) for fields in table[1:]]
    return rows


def schema_values():
    """The value lists of the schema: ``{role: {list: (value, ...)}}``, in the files' order.

    One entry per value-list file of ``schema_rows()``; a list is the rows of one name, and
    a column of ``schema_columns()`` names the list it is checked against.  The keys of a
    key column are a list like any other.  Raises ``ValueError`` naming the file for a row
    without a list name or a value, for a value padded with whitespace and for a value
    standing twice in a list.
    """
    paths = schema_paths()
    lists = {}
    for role, rows in schema_rows().items():
        if role in ("columns", "class_columns"):
            continue
        found = {}
        for row in rows:
            name, value = row["list"], row["value"]
            if not name or not value or value != value.strip():
                raise ValueError(
                    f"value list {name!r} in {paths[role]} has the value {value!r}: a list"
                    f" name or a value is empty or padded with whitespace")
            if value in found.setdefault(name, []):
                raise ValueError(
                    f"value {value!r} stands twice in the list {name!r} in {paths[role]}")
            found[name].append(value)
        lists[role] = {name: tuple(values) for name, values in found.items()}
    return lists


def schema_columns():
    """The columns of the schema: ``{column: {...}}``, the common columns in the order of the
    core's file, then the columns of the product's own in the order of the product's file.

    A column's entry holds its ``"type"``, the bounds the file gives among ``"min"``
    (lowest value), ``"above"`` (a bound the value must exceed) and ``"max"`` (highest
    value), ``"allowed"``, the values of its list or ``None``, and ``"empty"``, whether the
    column may be empty (``schema_accepts``).  The types: ``int`` a whole number, ``number``
    a finite number, ``text`` any text, ``list`` a value of the list the file's column
    ``values`` names among the shared lists, ``class_list`` a value of the list of that
    name among the lists of the product's class.  The file's ``group``, ``kind``,
    ``neutral`` and ``meaning`` describe the column and are checked by nothing.

    Raises ``ValueError`` naming the file and the column for a column standing twice, in
    one file or in both, an unknown type, a bound that is no number of the column's type or stands on a column that
    is no number, a list that does not exist, a list named on a column that is no list and an
    ``empty`` other than 0 or 1.
    """
    lists = schema_values()
    columns = {}
    described = [(schema_paths()[role], row) for role in ("columns", "class_columns")
                 for row in schema_rows()[role]]
    for path, row in described:
        name, kind = row["column"], row["type"]
        if not name or name in columns:
            raise ValueError(f"column {name!r} is empty or stands twice in {path}")
        if kind not in ("int", "number", "text", "list", "class_list"):
            raise ValueError(f"column {name!r} in {path} has the unknown type {kind!r}")
        entry = {"type": kind, "allowed": None, "empty": row["empty"] == "1"}
        if row["empty"] not in ("0", "1"):
            raise ValueError(f"column {name!r} in {path} has empty = {row['empty']!r}, not 0 or 1")
        for bound in ("min", "above", "max"):
            if not row[bound]:
                continue
            try:
                if kind not in ("int", "number"):
                    raise ValueError(kind)
                entry[bound] = int(row[bound]) if kind == "int" else float(row[bound])
            except ValueError:
                raise ValueError(
                    f"column {name!r} in {path} has the bound {bound} = {row[bound]!r}, no"
                    f" number of the type {kind}") from None
        if kind in ("list", "class_list"):
            role = "values" if kind == "list" else "class_values"
            if row["values"] not in lists[role]:
                raise ValueError(
                    f"column {name!r} in {path} names the value list {row['values']!r},"
                    f" which {schema_paths()[role]} does not hold")
            entry["allowed"] = lists[role][row["values"]]
        elif row["values"]:
            raise ValueError(
                f"column {name!r} in {path} is no list and names the value list"
                f" {row['values']!r}")
        columns[name] = entry
    return columns


def schema_allowed(column):
    """The allowed range of a schema column in words, for the message of a refusal."""
    entry = schema_columns()[column]
    if entry["allowed"] is not None:
        words = "one of " + ", ".join(entry["allowed"])
    elif entry["type"] == "text":
        words = "a text"
    else:
        words = "a whole number" if entry["type"] == "int" else "a finite number"
        if "min" in entry:
            words += f" >= {entry['min']}"
        if "above" in entry:
            words += f" > {entry['above']}"
        if "max" in entry:
            words += f" <= {entry['max']}"
    if entry["empty"]:
        words += ", or - for empty"
    return words


def schema_accepts(column, text):
    """Whether the schema column ``column`` accepts ``text``, the text of a field.

    Each column is checked for itself, against its type, its bounds and its list; nothing
    is checked between columns.  ``-`` is the empty value of a column that may be empty and
    is accepted there before anything else.  A field without text or padded with whitespace
    is refused.  A whole number is ASCII digits after an optional sign; a number is what
    ``float`` reads from ASCII text without an underscore, and finite, so ``nan`` and
    ``inf`` are refused.
    """
    entry = schema_columns()[column]
    if entry["empty"] and text == "-":
        return True
    if not text or text != text.strip() or not text.isascii():
        return False
    if entry["type"] == "text":
        return True
    if entry["allowed"] is not None:
        return text in entry["allowed"]
    if entry["type"] == "int":
        if not (text[1:] if text[0] in "+-" else text).isdigit():
            return False
        number = int(text)
    else:
        try:
            number = float(text)
        except ValueError:
            return False
        if "_" in text or not abs(number) < float("inf"):
            return False
    if "min" in entry and number < entry["min"]:
        return False
    if "above" in entry and not number > entry["above"]:
        return False
    if "max" in entry and number > entry["max"]:
        return False
    return True


def model_point_refused():
    """The model points the schema refuses: ``{point_id: {"line": ..., "message": ...}}``.

    The model point table read once more, as text, and held against ``schema_columns()``
    field by field, so that a value is judged as it is written and not as the typed read
    of the whole column turned it.  ``"line"`` is the 0-based line of the point in the
    file, the header being line 0, and ``"message"`` names the point and, for every refused
    field, the column, the value and the allowed range.  A field pandas reads as missing,
    an empty one or one of its markers such as ``NA``, ``null`` and ``None``, has no value
    and is refused; the empty value of a column that may be empty is ``-``.
    ``Projection.model_point`` raises the message for a refused point, and the other points
    run on ``model_point_table_dict()``, which leaves the refused lines out.

    What concerns the table and no single point raises ``ValueError`` here, and so for every
    point: the table carries exactly the columns of the schema, so a column of the schema
    the table lacks, a column the schema does not describe and a column standing twice raise,
    and so do an empty line and a ``point_id`` that is no whole number or stands twice.
    """
    path = input_dir() / model_point_file                            # noqa: F821
    table = pd.read_csv(path, header=None, dtype=str,                # noqa: F821
                        skip_blank_lines=False).values.tolist()
    names = table[0]
    schema = schema_columns()
    twice = sorted({name for name in names if names.count(name) > 1})
    if twice:
        raise ValueError(f"model point table {path}: the columns {twice} stand twice")
    missing = [name for name in schema if name not in names]
    if missing:
        raise ValueError(f"model point table {path} lacks the columns {missing} of the schema")
    unknown = [name for name in names if name not in schema]
    if unknown:
        raise ValueError(
            f"model point table {path} carries the columns {unknown}, which the schema does"
            f" not describe")
    at = names.index("point_id")
    keys = [fields[at] for fields in table[1:]]
    refused = {}
    for line, fields in enumerate(table[1:], start=1):
        key = fields[at]
        if not isinstance(key, str) or not schema_accepts("point_id", key) \
                or keys.count(key) > 1:
            raise ValueError(
                f"model point table {path}: line {line + 1} is empty or has a point_id"
                f" that is no whole number or stands twice: {key!r}")
        faults = []
        for name, text in zip(names, fields):
            if not isinstance(text, str):
                faults.append(f"column {name!r} has no value, allowed is {schema_allowed(name)}")
            elif not schema_accepts(name, text):
                faults.append(
                    f"column {name!r} has the value {text!r}, allowed is {schema_allowed(name)}")
        if faults:
            refused[int(key)] = {"line": line,
                                 "message": f"model point {key} is refused: " + "; ".join(faults)}
    return refused


def param_core_path():
    """The core parameter file, ``param_core.csv`` beside the core's loaders.

    Found through the product's ``CoreData`` space folder, so a scratch copy of a product
    folder, which copies that folder with the file in it, reads its own copy.
    """
    return _model.path / "CoreData" / "param_core.csv"               # noqa: F821


def param_tables_path():
    """The table parameter file, ``param_tables.csv`` beside the core's loaders.

    Found as the core file is, through the product's ``CoreData`` space folder.
    """
    return _model.path / "CoreData" / "param_tables.csv"             # noqa: F821


def param_tariff_path():
    """The optional tariff parameter file, ``param_tariff.csv`` in the product folder."""
    return input_dir() / "param_tariff.csv"


def param_paths():
    """The file of each parameter layer: ``{layer: path}``, built once per model.

    The layers in turn, ``"core"`` the core file ``param_core_path()``, ``"tables"`` the table
    parameter file ``param_tables_path()``, ``"tariff_type"`` the tariff-type file
    ``input_dir() / param_file`` and, where it exists, ``"tariff"`` the tariff file
    ``param_tariff_path()``.  Read by ``param_rows()`` and ``param_layers()`` and by the usage
    scan ``core/param_usage.py`` (the files' names).
    """
    paths = {"core": param_core_path(),
             "tables": param_tables_path(),
             "tariff_type": input_dir() / param_file}                 # noqa: F821
    if param_tariff_path().is_file():
        paths["tariff"] = param_tariff_path()
    return paths


def param_rows():
    """The data rows of each layer file: ``{layer: [[item, value, basis, provenance], ...]}``.

    Each file of ``param_paths()`` read once per model as text (``dtype=str``,
    ``keep_default_na=False``), in the order of the file; a file holding the header alone is
    a layer without items.  The file is read without a header,
    so a row wider than the header is a parse error, never an index, and raises
    ``ValueError`` naming the file; so does a file that is missing or cannot be opened, and
    a header other than the columns ``item``, ``value``, ``basis`` and ``provenance``, in
    that order, naming the header found.  Read by
    ``param_layers()`` and by the parameter tool ``tools/params.py`` (basis and provenance).
    """
    columns = ["item", "value", "basis", "provenance"]
    rows = {}
    for layer, path in param_paths().items():
        try:
            table = pd.read_csv(path, header=None, dtype=str,         # noqa: F821
                                keep_default_na=False).values.tolist()
        except (OSError, ValueError) as error:
            raise ValueError(f"parameter file {path} cannot be read: {error}") from None
        if table[0] != columns:
            raise ValueError(
                f"parameter file {path} has the columns {table[0]}, not {columns}")
        rows[layer] = table[1:]
    return rows


def param_layers():
    """The parameter layers of the tariff: ``{layer: {item: value}}``, built once per model.

    The layers of ``param_rows()`` in turn, ``"core"``, ``"tables"``, ``"tariff_type"`` and,
    where its file exists, ``"tariff"`` (``param_paths()``).  A value's text, stripped, that
    is digits only after an optional sign is a Python ``int``, ``int(text)``; any other is a
    Python ``float``, ``float(text)``, so ``1_000`` and ``1e3`` are floats.  There is no type
    column: a value keeps the notation it is written in.

    An item whose name ends in ``_table`` is a table choice, ``<role>_table``, and holds a
    table name, a ``str``, where every other item holds a number.  The loader checks the
    name's form only, lower-case ASCII letters, digits and underscores after a first
    letter; whether a table of that name exists is not the loader's to know.

    The loader checks the files as it reads them and raises ``ValueError`` naming the file
    and, for a row, the item: a file it cannot parse (a row wider than the header) or a
    header other than the four columns (both in ``param_rows()``),
    an item that is empty or padded with whitespace, a value that is empty, no number or not
    finite (``nan``, ``inf``), a table choice whose value is no name, an item standing twice
    in one file, an item of the core file or the table parameter file in a later file (the
    core lock, naming both files), an item standing in both product files (uniqueness), an
    item of any layer that is also a column of the product's cost table,
    ``charge_table_items()`` (one level for each cost item, naming both files).
    """
    paths = param_paths()
    layers = {}
    seen = {}
    for layer, rows in param_rows().items():
        path = paths[layer]
        values = {}
        for item, text, *_ in rows:
            if not item or item != item.strip():
                raise ValueError(
                    f"parameter item {item!r} in {path} is empty or padded with whitespace")
            value = param_value(item, text, str(path))
            if item in values:
                raise ValueError(f"parameter {item!r} stands twice in {path}")
            if item in seen:
                first_layer, first_path = seen[item]
                if first_layer in ("core", "tables"):
                    raise ValueError(
                        f"parameter {item!r} is a {first_layer} item of {first_path}; the"
                        f" file {path} must not hold it")
                raise ValueError(
                    f"parameter {item!r} stands in two layers: {first_path} and {path}")
            values[item] = value
        for item in values:
            seen[item] = (layer, path)
        layers[layer] = values
    for item, file in charge_table_items().items():
        if item in seen:
            raise ValueError(
                f"parameter {item!r} stands in the cost table {file} and in {seen[item][1]};"
                f" a cost item stands on one level")
    return layers


def param_value(item, text, path):
    """The value of the parameter ``item`` from the ``text`` of its row in the file ``path``.

    The text stripped; digits only after an optional sign is a Python ``int``, any other a
    Python ``float``; an item named ``<role>_table`` holds a table name, a ``str`` of
    lower-case ASCII letters, digits and underscores after a first letter.  Raises
    ``ValueError`` naming the item and the file for a text that is empty, no number, not
    finite or, for a table choice, no name.  Called by ``param_layers()`` and
    ``param_keyed()`` for every row they read.
    """
    text = text.strip()
    if not text:
        raise ValueError(f"parameter {item!r} has no value in {path}")
    if item.endswith("_table"):
        if not (text.isascii() and text[0].isalpha() and text == text.lower()
                and text.replace("_", "a").isalnum()):
            raise ValueError(
                f"parameter {item!r} has the value {text!r} in {path}, no table name")
        return text
    try:
        value = int(text) if text.lstrip("+-").isdigit() else float(text)
    except ValueError:
        raise ValueError(
            f"parameter {item!r} has the value {text!r} in {path}, no number") from None
    if not abs(value) < float("inf"):
        raise ValueError(f"parameter {item!r} has the value {text!r} in {path}, not finite")
    return value


def param_dict():
    """Every parameter of the tariff by ``item``: ``{item: value}``, built once per model.

    The layers of ``param_layers()`` merged in their order; the loader has checked that they
    are disjoint.
    """
    values = {}
    for layer in param_layers().values():
        values.update(layer)
    return values


def param(item):
    """The parameter ``item`` from ``param_dict()``; an unknown item raises ``KeyError``."""
    return param_dict()[item]


def param_keyed_path():
    """The optional file of the values per tariff and generation, ``param_keyed.csv`` in the
    product folder."""
    return input_dir() / "param_keyed.csv"


def param_keyed_rows():
    """The data rows of ``param_keyed_path()``:
    ``[[tariff_id, tariff_generation, item, value, basis, provenance], ...]``.

    Read once per model as text (``dtype=str``, ``keep_default_na=False``) and without a
    header, as the layer files are, in the order of the file; ``[]`` where the file does not
    exist.  Raises ``ValueError`` naming the file for a file that cannot be parsed (a row
    wider than the header) and for a header other than the six columns ``tariff_id``,
    ``tariff_generation``, ``item``, ``value``, ``basis`` and ``provenance``, in that order.
    """
    path = param_keyed_path()
    if not path.is_file():
        return []
    columns = ["tariff_id", "tariff_generation", "item", "value", "basis", "provenance"]
    try:
        table = pd.read_csv(path, header=None, dtype=str,             # noqa: F821
                            keep_default_na=False).values.tolist()
    except (OSError, ValueError) as error:
        raise ValueError(f"parameter file {path} cannot be read: {error}") from None
    if table[0] != columns:
        raise ValueError(f"parameter file {path} has the columns {table[0]}, not {columns}")
    return table[1:]


def param_keyed():
    """The values per tariff and generation: ``{item: {(tariff_id, tariff_generation): value}}``.

    The rows of ``param_keyed_rows()``, each the value of an item for the tariff and the
    generation its two key columns name, ``-`` standing for every tariff or every
    generation; ``{}`` without the file.  ``Projection.param`` reads a point's value here
    and, where no row holds for the point, the value of ``param_dict()``.  A value is typed
    as in the layers (``param_value``).

    Raises ``ValueError`` naming the file and, for a row, the item: an item that is empty or
    padded with whitespace; a ``tariff_id`` that is neither ``-`` nor a value of the class's
    list ``tariff_id``, a ``tariff_generation`` that is neither ``-`` nor a value of the list
    ``tariff_generation`` (``schema_columns()``), and a row with ``-`` in both, which is the
    value of the tariff type and stands in its file; an item that stands in no layer of the
    tariff type or the tariff (``param_layers()``), naming the core file or the table
    parameter file where it stands there (the core lock); a value the layers would refuse;
    an item standing twice for one pair of keys; and an item with a row for a tariff
    (``tariff_id``, ``-``) and a row for a generation (``-``, ``tariff_generation``) but none
    for the pair, so that no point is left to an order between the two.
    """
    rows = param_keyed_rows()
    if not rows:
        return {}
    path = param_keyed_path()
    layers = param_layers()
    schema = schema_columns()
    keyed = {}
    for tariff, generation, item, text, *_ in rows:
        if not item or item != item.strip():
            raise ValueError(
                f"parameter item {item!r} in {path} is empty or padded with whitespace")
        if tariff != "-" and tariff not in schema["tariff_id"]["allowed"]:
            raise ValueError(
                f"parameter {item!r} in {path} has the tariff_id {tariff!r}, allowed is"
                f" {schema_allowed('tariff_id')} or - for every tariff")
        if generation != "-" and generation not in schema["tariff_generation"]["allowed"]:
            raise ValueError(
                f"parameter {item!r} in {path} has the tariff_generation {generation!r},"
                f" allowed is {schema_allowed('tariff_generation')} or - for every generation")
        if tariff == "-" and generation == "-":
            raise ValueError(
                f"parameter {item!r} in {path} has - for every tariff and every generation;"
                f" that value stands in the file of the tariff type")
        for layer in ("core", "tables"):
            if item in layers[layer]:
                raise ValueError(
                    f"parameter {item!r} is a {layer} item of {param_paths()[layer]}; the"
                    f" file {path} must not hold it")
        if not any(item in layers.get(layer, {}) for layer in ("tariff_type", "tariff")):
            raise ValueError(
                f"parameter {item!r} in {path} stands in no file of the tariff type or the"
                f" tariff; a value per tariff or generation replaces a value there")
        value = param_value(item, text, str(path))
        if (tariff, generation) in keyed.setdefault(item, {}):
            raise ValueError(
                f"parameter {item!r} stands twice for tariff_id {tariff!r} and"
                f" tariff_generation {generation!r} in {path}")
        keyed[item][(tariff, generation)] = value
    for item, values in keyed.items():
        for tariff, generation in values:
            if generation != "-":
                continue
            for other, year in values:
                if other == "-" and (tariff, year) not in values:
                    raise ValueError(
                        f"parameter {item!r} in {path} has a row for the tariff {tariff!r}"
                        f" and one for the generation {year!r} but none for the pair")
    return keyed


def basis_purposes():
    """The purposes a set of calculation bases (*Rechnungsgrundlagen*) serves, in their order.

    ``prem``, the premium (*Beitrag*) and every price the tariff strikes on its bases;
    ``res``, the reserve (*Deckungsrückstellung*, the *Deckungskapital* of an account);
    ``surr``, the surrender value (*Rückkaufswert*) and the values built on it; ``bonus``, the
    surplus (*Überschuss*) and what it buys; ``annuity``, the conversion of a capital into
    an annuity (*Verrentung*), its present value and its *Rentenfaktor*.  Each purpose
    carries one set of interest, mortality and costs, ``param_basis_sets()``; where the
    product's ``param_basis.csv`` gives a purpose no value of its own, the purpose reads the
    basis every purpose reads without the file, for ``annuity`` the contract's
    *Rechnungszins* and the table of the annuity role.
    """
    return ("prem", "res", "surr", "bonus", "annuity")


def param_basis_path():
    """The optional file of the sets of calculation bases per purpose, ``param_basis.csv`` in
    the product folder."""
    return input_dir() / "param_basis.csv"


def param_basis_rows():
    """The data rows of ``param_basis_path()``: ``[[purpose, item, value, basis, provenance], ...]``.

    Read once per model as text (``dtype=str``, ``keep_default_na=False``) and without a
    header, as the layer files are, in the order of the file; ``[]`` where the file does not
    exist.  Raises ``ValueError`` naming the file for a file that cannot be parsed (a row
    wider than the header) and for a header other than the five columns ``purpose``,
    ``item``, ``value``, ``basis`` and ``provenance``, in that order.
    """
    path = param_basis_path()
    if not path.is_file():
        return []
    columns = ["purpose", "item", "value", "basis", "provenance"]
    try:
        table = pd.read_csv(path, header=None, dtype=str,             # noqa: F821
                            keep_default_na=False).values.tolist()
    except (OSError, ValueError) as error:
        raise ValueError(f"parameter file {path} cannot be read: {error}") from None
    if table[0] != columns:
        raise ValueError(f"parameter file {path} has the columns {table[0]}, not {columns}")
    return table[1:]


def param_basis_sets():
    """The sets of calculation bases per purpose: ``{purpose: {item: value}}``.

    One entry for every purpose of ``basis_purposes()``, each the rows of
    ``param_basis_rows()`` that name it, ``{}`` for a purpose without rows and for every
    purpose without the file.  An item is either ``rechnungszins``, the interest of the set,
    which replaces for the purpose the model point's column of that name, or an item of the
    tariff-type or the tariff file (``param_layers()``): a table choice ``<role>_table`` of
    the mortality, a first-order load ``<decrement>_load_first``, a cost loading
    ``load_<kind>_<base>_<period>``, which replaces for the purpose the value of the tariff
    type.  ``Projection.param_basis`` and ``Projection.int_rate`` read a set here and,
    where it holds no value, the value every purpose reads.  A value is typed as in the
    layers (``param_value``).

    Raises ``ValueError`` naming the file and, for a row, the item: a purpose that is not
    one of ``basis_purposes()``; an item that is empty or padded with whitespace; an item
    of the core file or the table parameter file (the core lock), naming that file; an item
    that is neither ``rechnungszins`` nor an item of the tariff-type or the tariff file; an
    item with values per tariff or generation in ``param_keyed.csv`` (``param_keyed()``),
    so that no point is left to an order between a purpose and a tariff; a value the layers
    would refuse, and for ``rechnungszins`` a value below 0, the bound of the column; and
    an item standing twice for one purpose.
    """
    sets = {purpose: {} for purpose in basis_purposes()}
    rows = param_basis_rows()
    if not rows:
        return sets
    path = param_basis_path()
    layers = param_layers()
    keyed = param_keyed()
    for purpose, item, text, *_ in rows:
        if purpose not in sets:
            raise ValueError(
                f"parameter {item!r} in {path} has the purpose {purpose!r}, allowed is one"
                f" of {', '.join(basis_purposes())}")
        if not item or item != item.strip():
            raise ValueError(
                f"parameter item {item!r} in {path} is empty or padded with whitespace")
        for layer in ("core", "tables"):
            if item in layers[layer]:
                raise ValueError(
                    f"parameter {item!r} is a {layer} item of {param_paths()[layer]}; the"
                    f" file {path} must not hold it")
        if item != "rechnungszins" and not any(
                item in layers.get(layer, {}) for layer in ("tariff_type", "tariff")):
            raise ValueError(
                f"parameter {item!r} in {path} is neither rechnungszins nor an item of the"
                f" tariff type or the tariff; a value of a purpose replaces a value there")
        if item in keyed:
            raise ValueError(
                f"parameter {item!r} in {path} has values per tariff or generation in"
                f" {param_keyed_path()}; a value of a purpose replaces a value of the tariff"
                f" type")
        value = param_value(item, text, str(path))
        if item == "rechnungszins" and value < 0:
            raise ValueError(
                f"parameter {item!r} has the value {text!r} in {path}, allowed is a number"
                f" >= 0")
        if item in sets[purpose]:
            raise ValueError(f"parameter {item!r} stands twice for the purpose {purpose!r}"
                             f" in {path}")
        sets[purpose][item] = value
    return sets


def param_table_keys_path():
    """The optional file of the keyed table accesses, ``param_table_keys.csv`` in the product
    folder."""
    return input_dir() / "param_table_keys.csv"


def param_table_keys_rows():
    """The data rows of ``param_table_keys_path()``: ``[[item, tariff_generation, sex, smoker,
    value, age_shift, factor, basis, provenance], ...]``.

    Read once per model as text (``dtype=str``, ``keep_default_na=False``) and without a
    header, as the layer files are, in the order of the file; ``[]`` where the file does not
    exist.  Raises ``ValueError`` naming the file for a file that cannot be parsed (a row
    wider than the header) and for a header other than the nine columns ``item``,
    ``tariff_generation``, ``sex``, ``smoker``, ``value``, ``age_shift``, ``factor``,
    ``basis`` and ``provenance``, in that order.
    """
    path = param_table_keys_path()
    if not path.is_file():
        return []
    columns = ["item", "tariff_generation", "sex", "smoker", "value", "age_shift", "factor",
               "basis", "provenance"]
    try:
        table = pd.read_csv(path, header=None, dtype=str,             # noqa: F821
                            keep_default_na=False).values.tolist()
    except (OSError, ValueError) as error:
        raise ValueError(f"parameter file {path} cannot be read: {error}") from None
    if table[0] != columns:
        raise ValueError(f"parameter file {path} has the columns {table[0]}, not {columns}")
    return table[1:]


def param_table_keys():
    """The keyed table accesses: ``{item: {(tariff_generation, sex, smoker): (table,
    age_shift, factor)}}``.

    The rows of ``param_table_keys_rows()``, each the access of a table choice
    ``<role>_table`` for the lives its three key columns name, ``-`` standing for every
    generation, every sex or every smoker status: the table read, the years added to the
    attained age it is read at (an ``int``) and the factor on its rate (a ``float``);
    ``{}`` without the file.  ``Projection.table_access_of`` reads the access of a life here
    and, where no row holds for it, the life reads the role's item of the tariff type at
    age shift 0 and factor 1.  The table name is checked as in the layers (``param_value``).

    Raises ``ValueError`` naming the file and, for a row, the item: an item that is empty or
    padded with whitespace or is no table choice (a name ending in ``_table``); an item that
    stands in no file of the tariff type or the tariff (``param_layers()``), naming the core
    file or the table parameter file where it stands there (the core lock); an item with
    values per tariff or generation in ``param_keyed.csv`` (``param_keyed()``) or with a
    value of a purpose in ``param_basis.csv`` (``param_basis_sets()``), so that no life is
    left to an order between the files; a ``tariff_generation``, ``sex`` or ``smoker`` that
    is neither ``-`` nor a value of its list (``schema_columns()``), and a row with ``-`` in
    all three, which is the choice of the tariff type and stands in its file; a table name
    the layers would refuse, an age shift that is no whole number and a factor that is no
    finite number ``>= 0``; a key standing twice for one item; and two rows of an item that
    can both hold for one life, neither naming every key the other names, without the row
    that names the keys of both, so that no life is left to an order between the two.
    """
    rows = param_table_keys_rows()
    if not rows:
        return {}
    path = param_table_keys_path()
    layers = param_layers()
    keyed = param_keyed()
    sets = param_basis_sets()
    schema = schema_columns()
    accesses = {}
    for item, generation, sex, smoker, text, shift, factor, *_ in rows:
        if not item or item != item.strip() or not item.endswith("_table"):
            raise ValueError(
                f"parameter item {item!r} in {path} is empty, padded with whitespace or no"
                f" table choice <role>_table")
        for layer in ("core", "tables"):
            if item in layers[layer]:
                raise ValueError(
                    f"parameter {item!r} is a {layer} item of {param_paths()[layer]}; the"
                    f" file {path} must not hold it")
        if not any(item in layers.get(layer, {}) for layer in ("tariff_type", "tariff")):
            raise ValueError(
                f"parameter {item!r} in {path} stands in no file of the tariff type or the"
                f" tariff; a keyed access replaces the choice there")
        if item in keyed or any(item in values for values in sets.values()):
            raise ValueError(
                f"parameter {item!r} in {path} has values per tariff or generation in"
                f" {param_keyed_path()} or a value of a purpose in {param_basis_path()}; a"
                f" keyed access replaces the choice of the tariff type")
        key = (generation, sex, smoker)
        for column, value in zip(("tariff_generation", "sex", "smoker"), key):
            if value != "-" and value not in schema[column]["allowed"]:
                raise ValueError(
                    f"parameter {item!r} in {path} has the {column} {value!r}, allowed is"
                    f" {schema_allowed(column)} or - for every {column}")
        if key == ("-", "-", "-"):
            raise ValueError(
                f"parameter {item!r} in {path} has - for every generation, sex and smoker"
                f" status; that choice stands in the file of the tariff type")
        table = param_value(item, text, str(path))
        if not shift.strip().lstrip("+-").isdigit():
            raise ValueError(
                f"parameter {item!r} has the age_shift {shift!r} in {path}, allowed is a"
                f" whole number")
        try:
            scale = float(factor)
        except ValueError:
            scale = -1.0
        if not 0.0 <= scale < float("inf"):
            raise ValueError(
                f"parameter {item!r} has the factor {factor!r} in {path}, allowed is a finite"
                f" number >= 0")
        if key in accesses.setdefault(item, {}):
            raise ValueError(
                f"parameter {item!r} stands twice for tariff_generation {generation!r}, sex"
                f" {sex!r} and smoker {smoker!r} in {path}")
        accesses[item][key] = (table, int(shift), scale)
    for item, values in accesses.items():
        for first in values:
            for second in values:
                meet = all(a == "-" or b == "-" or a == b for a, b in zip(first, second))
                join = tuple(b if a == "-" else a for a, b in zip(first, second))
                if meet and join not in (first, second) and join not in values:
                    raise ValueError(
                        f"parameter {item!r} in {path} has a row for {first} and one for"
                        f" {second}, which can both hold for one life, but none for {join}")
    return accesses


def param_has(item):
    """Whether a layer of the parameters holds ``item``: the core file, the table parameter
    file, the tariff-type or the tariff file (``param_layers()``).

    The question of an optional item, a choice a product may lead or not: the core's
    ``Projection.annuity_role_led`` asks it for the role ``annuity_mort_table``, and
    reads the item through ``param`` only where it is held.  It reads no value.
    """
    return any(item in values for values in param_layers().values())


def param_age_shift_path():
    """The optional file of the age shifts by year of birth, ``param_age_shift.csv`` in the
    product folder."""
    return input_dir() / "param_age_shift.csv"


def param_age_shift_rows():
    """The data rows of ``param_age_shift_path()``: ``[[item, tariff_generation, sex,
    birth_year_from, birth_year_to, age_shift, basis, provenance], ...]``.

    Read once per model as text (``dtype=str``, ``keep_default_na=False``) and without a
    header, as the layer files are, in the order of the file; ``[]`` where the file does not
    exist.  Raises ``ValueError`` naming the file for a file that cannot be parsed and for a
    header other than the eight columns ``item``, ``tariff_generation``, ``sex``,
    ``birth_year_from``, ``birth_year_to``, ``age_shift``, ``basis`` and ``provenance``, in
    that order.
    """
    path = param_age_shift_path()
    if not path.is_file():
        return []
    columns = ["item", "tariff_generation", "sex", "birth_year_from", "birth_year_to",
               "age_shift", "basis", "provenance"]
    try:
        table = pd.read_csv(path, header=None, dtype=str,             # noqa: F821
                            keep_default_na=False).values.tolist()
    except (OSError, ValueError) as error:
        raise ValueError(f"parameter file {path} cannot be read: {error}") from None
    if table[0] != columns:
        raise ValueError(f"parameter file {path} has the columns {table[0]}, not {columns}")
    return table[1:]


def param_age_shift():
    """The age shifts by year of birth: ``{item: ((tariff_generation, sex, birth_year_from,
    birth_year_to, age_shift), ...)}``.

    The procedure of the DAV's annuitant tables: one base table, read at the attained age
    plus a shift that depends on the year of birth.  Each row of ``param_age_shift_rows()``
    gives the lives of a table choice ``<role>_table`` its shift in whole years: the lives
    of the generation and the sex it names, ``-`` for every generation or sex, born in the
    closed interval ``birth_year_from`` to ``birth_year_to``; the years and the shift are
    ``int``.  ``{}`` without the file.  ``Projection.age_shift_at`` reads the shift of a
    life here and adds it to the age shift of the role's keyed access; a life no row holds
    for has the shift 0.

    Raises ``ValueError`` naming the file and, for a row, the item: an item that is empty or
    padded with whitespace or is no table choice (a name ending in ``_table``); an item that
    stands in no file of the tariff type or the tariff (``param_layers()``), naming the core
    file or the table parameter file where it stands there (the core lock); a
    ``tariff_generation`` or a ``sex`` that is neither ``-`` nor a value of its list
    (``schema_columns()``); a year of birth or an age shift that is no whole number, and an
    interval whose first year lies after its last; and two rows of an item that can both
    hold for one life, their generations and sexes each ``-`` or equal and their intervals
    meeting, so that no life is left to an order between rows.
    """
    rows = param_age_shift_rows()
    if not rows:
        return {}
    path = param_age_shift_path()
    layers = param_layers()
    schema = schema_columns()
    shifts = {}
    for item, generation, sex, year_from, year_to, shift, *_ in rows:
        if not item or item != item.strip() or not item.endswith("_table"):
            raise ValueError(
                f"parameter item {item!r} in {path} is empty, padded with whitespace or no"
                f" table choice <role>_table")
        for layer in ("core", "tables"):
            if item in layers[layer]:
                raise ValueError(
                    f"parameter {item!r} is a {layer} item of {param_paths()[layer]}; the"
                    f" file {path} must not hold it")
        if not any(item in layers.get(layer, {}) for layer in ("tariff_type", "tariff")):
            raise ValueError(
                f"parameter {item!r} in {path} stands in no file of the tariff type or the"
                f" tariff; an age shift acts on a table choice there")
        for column, value in (("tariff_generation", generation), ("sex", sex)):
            if value != "-" and value not in schema[column]["allowed"]:
                raise ValueError(
                    f"parameter {item!r} in {path} has the {column} {value!r}, allowed is"
                    f" {schema_allowed(column)} or - for every {column}")
        for column, value in (("birth_year_from", year_from), ("birth_year_to", year_to),
                              ("age_shift", shift)):
            if not value.strip().lstrip("+-").isdigit():
                raise ValueError(
                    f"parameter {item!r} has the {column} {value!r} in {path}, allowed is a"
                    f" whole number")
        if int(year_from) > int(year_to):
            raise ValueError(
                f"parameter {item!r} in {path} has the birth years {year_from} to {year_to},"
                f" the first after the last")
        row = (generation, sex, int(year_from), int(year_to), int(shift))
        for other in shifts.get(item, ()):
            if (all(a == "-" or b == "-" or a == b for a, b in zip(row[:2], other[:2]))
                    and row[2] <= other[3] and other[2] <= row[3]):
                raise ValueError(
                    f"parameter {item!r} in {path} has a row for {row[:4]} and one for"
                    f" {other[:4]}, which can both hold for one life")
        shifts[item] = shifts.get(item, ()) + (row,)
    return shifts


def generation_windows():
    """The tariff generations of the class with their windows of issue years and their
    rates: ``((tariff_generation, first_issue_year, last_issue_year, rechnungszins), ...)``.

    The rows of the product's ``generation_table.csv``, in the order of the file, the
    generation as text, the years ``int`` and the rate ``float``; ``()`` where the product
    has no such file.  ``Projection.rf_generation`` reads the window that holds the calendar
    year of *Rentenbeginn* here, ``Projection.generation_rate`` the rate of a generation.
    """
    path = input_dir() / "generation_table.csv"
    if not path.is_file():
        return ()
    table = pd.read_csv(path, dtype={"tariff_generation": str})      # noqa: F821
    return tuple((str(row["tariff_generation"]), int(row["first_issue_year"]),
                  int(row["last_issue_year"]), float(row["rechnungszins"]))
                 for _index, row in table.iterrows())


def int_step_table():
    """The interest stairs of the tariff: ``{int_step_id: (step_m, step_rate)}``.

    The rows of the product's ``int_step_table.csv``, the columns ``int_step_id`` (a key of
    the list ``int_step_id`` but the neutral ``none``), ``step_m`` (the months of the first
    phase from *Rentenbeginn* on, above 0) and ``step_rate`` (the interest a year in that
    phase), and a final ``provenance``; ``{}`` where the product has no such file.  The
    neutral key ``none`` has no stair and no row: behind the first phase, and on ``none``
    throughout, the interest is the *Rechnungszins* of the purpose.  ``Projection.int_step``
    reads the point's row here.  Raises ``ValueError`` naming the file for a key off the list,
    for a row of ``none``, for a key twice and for a phase of no month.
    """
    path = input_dir() / "int_step_table.csv"
    if not path.is_file():
        return {}
    table = pd.read_csv(path, dtype={"int_step_id": str})            # noqa: F821
    allowed = schema_columns()["int_step_id"]["allowed"]
    steps = {}
    for _index, row in table.iterrows():
        key = str(row["int_step_id"])
        if key not in allowed or key == "none":
            raise ValueError(
                f"table {path} has the int_step_id {key!r}, allowed is"
                f" {schema_allowed('int_step_id')} but none")
        if key in steps:
            raise ValueError(f"table {path} has the int_step_id {key!r} twice")
        months = int(row["step_m"])
        if months <= 0:
            raise ValueError(f"table {path} has step_m {months} for {key!r}, allowed is above 0")
        steps[key] = (months, float(row["step_rate"]))
    return steps


def param_indirect():
    """The cells that read parameters other than by a literal ``param("<item>")``.

    ``{cell: (item, ...)}``, each such cell with the items it reads; empty in the core.  A
    product with such a cell overrides it.  The table factory does not declare its read by
    a computed name here: the scan reads the items of a chosen table off the factory's
    ``items()``.  Only the static usage scan ``core/param_usage.py`` reads it, never a run.
    """
    return {}


def table_rows(file, index, generation):
    """The rows of the table file ``file`` in the product folder that ``generation`` names,
    read by ``index`` (a column name, or a tuple of names), without the column
    ``tariff_generation``.

    A table keyed by the year of issue or the policy year may carry the column
    ``tariff_generation``: ``-`` on a row of every generation, a value of the list
    ``tariff_generation`` on a row of that generation's own.  ``generation`` ``-`` gives the
    rows of every generation, and every row of a file without the column; a generation gives
    its own rows.  The typed read is the loader's, ``pd.read_csv(..., index_col=index)``,
    with the column read as text.  A loader of such a table reads its rows here,
    ``table_rows(<file>, <index>, "-")``, and ``table_dict_of`` reads a generation's own.
    """
    table = pd.read_csv(input_dir() / file,                          # noqa: F821
                        index_col=list(index) if isinstance(index, tuple) else index,
                        dtype={"tariff_generation": str})
    if "tariff_generation" not in table.columns:
        return table
    rows = table[table["tariff_generation"] == generation]
    return rows.drop(columns="tariff_generation")


def table_generations(file, index):
    """The generations with rows of their own in the table file ``file``: a sorted tuple,
    ``()`` for a file without the column ``tariff_generation`` or without such rows.

    The file read once more as text, as the schema check reads the model points.  Raises
    ``ValueError`` naming the file for a ``tariff_generation`` that is neither ``-`` nor a
    value of the list ``tariff_generation``, for a file with the column but no row of every
    generation (``-``), and for a generation's row whose key (the columns of ``index``)
    stands twice among that generation's rows or is no key of the rows of every generation:
    a generation's row replaces the row of every generation with its key and adds no key, so
    that every cell built from the rows of every generation, a table's last key among them,
    holds for every generation.
    """
    path = input_dir() / file
    text = pd.read_csv(path, dtype=str, keep_default_na=False)       # noqa: F821
    if "tariff_generation" not in text.columns:
        return ()
    names = list(index) if isinstance(index, tuple) else [index]
    allowed = schema_columns()["tariff_generation"]["allowed"]
    keys = {}
    for row in text.to_dict("records"):
        generation = row["tariff_generation"]
        if generation != "-" and generation not in allowed:
            raise ValueError(
                f"table {path} has the tariff_generation {generation!r}, allowed is"
                f" {schema_allowed('tariff_generation')} or - for every generation")
        key = tuple(row[name] for name in names)
        if key in keys.setdefault(generation, set()):
            raise ValueError(
                f"table {path} has the key {key} twice for tariff_generation {generation!r}")
        keys[generation].add(key)
    if "-" not in keys:
        raise ValueError(f"table {path} has no rows of every generation, tariff_generation -")
    for generation, own in keys.items():
        if own - keys["-"]:
            raise ValueError(
                f"table {path} has rows of tariff_generation {generation!r} with the keys"
                f" {sorted(own - keys['-'])}, which no row of every generation has")
    return tuple(sorted(set(keys) - {"-"}))


def table_dict_of(file, index, generation):
    """The table file ``file`` of ``generation`` as a dict by column, ``{column: {key: value}}``:
    the rows of every generation, each replaced by the generation's own row of its key.

    ``generation`` ``-`` gives the rows of every generation, the dict the loader's dict cell
    builds.  Keyed as ``table_rows`` reads the file, by ``index``.  A table's dict cell
    ``<table>_dict_of(generation)`` reads it, and a lookup in ``Projection`` reads that at
    ``table_generation(data.<table>_generations())``.
    """
    rows = table_rows(file, index, "-").to_dict()
    if generation == "-":
        return rows
    own = table_rows(file, index, generation).to_dict()
    return {column: {**values, **own[column]} for column, values in rows.items()}


def lapse_table_index():
    """The index column of the lapse table: the **1-based** ``policy_year``."""
    return "policy_year"


def lapse_table():
    """The annual lapse rates, read from ``lapse_file`` by ``lapse_table_index()``: the rows
    of every generation (``table_rows``)."""
    return table_rows(lapse_file, lapse_table_index(), "-")         # noqa: F821


def lapse_table_generations():
    """The generations with rows of their own in ``lapse_file`` (``table_generations``)."""
    return table_generations(lapse_file, lapse_table_index())       # noqa: F821


def rentenfaktor_table_index():
    """The index columns of the *Rentenfaktor* table: ``rf_scenario_id`` and ``age``."""
    return ["rf_scenario_id", "age"]


def rentenfaktor_table():
    """The *Rentenfaktor*, from ``rentenfaktor_file`` by ``rentenfaktor_table_index()``: the
    rows of every generation (``table_rows``)."""
    return table_rows(rentenfaktor_file, tuple(rentenfaktor_table_index()), "-")   # noqa: F821


def rentenfaktor_table_generations():
    """The generations with rows of their own in ``rentenfaktor_file``
    (``table_generations``)."""
    return table_generations(rentenfaktor_file, tuple(rentenfaktor_table_index()))   # noqa: F821


def prem_freq_table():
    """The premium payment frequencies by ``prem_freq``, from ``prem_freq_file``.

    One row per frequency the product allows, with its ``instalments`` a year and, where the
    product charges one, its *Ratenzahlungszuschlag* ``prem_freq_load``.
    """
    return pd.read_csv(                                              # noqa: F821
        input_dir() / prem_freq_file, index_col="prem_freq")         # noqa: F821


def surplus_table_index():
    """The index columns of the surplus table: ``scenario_id`` and the 0-based ``t``."""
    return ["scenario_id", "t"]


def surplus_table():
    """The declared surplus path, read from ``surplus_file`` by ``surplus_table_index()``."""
    return pd.read_csv(                                              # noqa: F821
        input_dir() / surplus_file, index_col=surplus_table_index())  # noqa: F821


def charge_table_index():
    """The index column of the cost table: ``cost_group``."""
    return "cost_group"


def charge_table():
    """The cost table, read from ``charge_file`` by ``charge_table_index()``.

    One shape in every product that has one: one row per cost group, the key column
    ``cost_group`` first, one column per cost item and the row's ``provenance`` last.  An
    item equal in every group is no column of it but a row of the tariff-type file, read
    through ``param``; ``param_layers()`` refuses an item standing in both.

    The file may carry the column ``tariff_generation`` (docs/core.md, "Values per tariff
    and generation", "Rows of a table per generation"): the table is the rows of every
    generation (``table_rows``), and a generation's own rows are read by
    ``charge_table_dict_of`` and checked by ``charge_table_generations``.

    Read once per model and checked as the parameter layers are, raising ``ValueError``
    naming the file and, for a row, the cost group and the item: a file that is missing or
    cannot be read or parsed, an item named twice in the header (read as written, before
    pandas renames a second ``<item>`` to ``<item>.1``), a cost group standing twice among
    the rows of every generation and a cost value of any row, a generation's own among them,
    that is empty, no number or not finite (``nan``, ``inf``); a number is what pandas reads
    as one, so text such as ``1_000`` and a ``True`` are refused.
    """
    path = input_dir() / charge_file                                 # noqa: F821
    try:
        header = pd.read_csv(path, header=None, nrows=1, dtype=str,   # noqa: F821
                             keep_default_na=False).values.tolist()[0]
        every = pd.read_csv(path, index_col=charge_table_index(),     # noqa: F821
                            dtype={"tariff_generation": str})
        table = table_rows(charge_file, charge_table_index(), "-")   # noqa: F821
    except (OSError, ValueError) as error:
        raise ValueError(f"cost table {path} cannot be read: {error}") from None
    for item in header:
        if header.count(item) > 1:
            raise ValueError(f"cost item {item!r} stands twice in the header of {path}")
    for group in table.index[table.index.duplicated()]:
        raise ValueError(f"cost group {group!r} stands twice in {path}")
    for item in every.columns:
        if item in ("provenance", "tariff_generation"):
            continue
        for group, value in every[item].items():
            number = float("nan")
            if pd.api.types.is_number(value) and not pd.api.types.is_bool(value):  # noqa: F821
                number = float(value)
            if not abs(number) < float("inf"):
                raise ValueError(
                    f"cost item {item!r} of cost group {group!r} in {path} is no finite"
                    f" number: {value}")
    return table


def charge_table_generations():
    """The generations with rows of their own in ``charge_file`` (``table_generations``)."""
    return table_generations(charge_file, charge_table_index())     # noqa: F821


def charge_table_items():
    """The cost items of the product's cost table: ``{item: file}``, empty without one.

    Every column of ``charge_table()`` but ``provenance``, each with the table's file, which
    ``param_layers()`` checks against the parameter layers.  A product has a cost table where
    its ``Data`` defines the Reference ``charge_file``; the core's ``Data`` defines no
    References, so a product without one reaches the name unbound, a ``NameError`` under
    modelx and an ``AttributeError`` in the exported model, where a formula's global name is
    an attribute of its space, and the cell gives ``{}`` there without reading a file.
    """
    try:
        name = charge_file                                           # noqa: F821
    except (NameError, AttributeError):
        return {}
    file = input_dir() / name
    return {item: file for item in charge_table().columns if item != "provenance"}


def hoechstrechnungszins_table():
    """The statutory *Höchstrechnungszins* history by band, from ``hoechstrechnungszins_file``.

    Indexed by ``year_from``, with ``year_to`` closing each band and ``max_rate`` the cap
    in force: the rows of every generation (``table_rows``).
    """
    return table_rows(hoechstrechnungszins_file, "year_from", "-")  # noqa: F821


def hoechstrechnungszins_table_generations():
    """The generations with rows of their own in ``hoechstrechnungszins_file``."""
    return table_generations(hoechstrechnungszins_file, "year_from")   # noqa: F821


def model_point_table_dict():
    """The model point table as a dict by row: ``{point_id: {column: value}}``.

    Built once per model from ``model_point_table()``; ``Projection.model_point`` returns
    the selected point's row from it.  The values are the table's own, boxed as Python
    ``int``, ``float``, ``bool`` and ``str`` with the same bits.

    Where the schema refuses points (``model_point_refused()``), the table is read once more
    without their lines, the same typed read otherwise: a value that is no number in a
    refused line then does not turn its whole column into text for the points that run.
    """
    lines = [fault["line"] for fault in model_point_refused().values()]
    if not lines:
        return model_point_table().to_dict("index")
    return pd.read_csv(input_dir() / model_point_file,               # noqa: F821
                       index_col="point_id", skiprows=lines).to_dict("index")


def contract_points():
    """The lines of each contract: ``{point_id: (point_id, ...)}``.

    For every line of the model point table the ``point_id`` of every line that states its
    ``contract_id``, itself among them, in the file's order: the slices of one contract,
    and the books of a slice that is split into books.  The table is read once more as text,
    the two columns alone, so that a ``contract_id`` is grouped as it is written, and a
    line the schema refuses stands in its contract too, so that the cells of its contract
    do not compute without it (``Projection.contract_slices`` raises there).  What concerns
    the table and no single point raises here as in ``model_point_refused()``.  Built once
    per model and only where a cell of a contract asks for it; it reads the rows of the
    table, not what any point computes.
    """
    model_point_refused()
    table = pd.read_csv(input_dir() / model_point_file, dtype=str,  # noqa: F821
                        keep_default_na=False, usecols=["point_id", "contract_id"])
    lines = {}
    for key, contract in zip(table["point_id"], table["contract_id"]):
        lines.setdefault(contract, []).append(int(key))
    return {point: tuple(points) for points in lines.values() for point in points}


def lapse_table_dict():
    """The lapse table as a dict by column: ``{column: {policy_year: rate}}``.

    Keyed as ``lapse_table()`` is indexed by ``lapse_table_index()``, the policy year
    **1-based** by default; ``Projection.lapse_rate_base`` reads its ``lapse_rate`` column.
    """
    return lapse_table().to_dict()


def lapse_table_dict_of(generation):
    """The lapse table of ``generation`` as a dict by column (``table_dict_of``): the rows of
    every generation for ``-``, each replaced by the generation's own row of its key else;
    ``Projection.lapse_rate_base`` reads it at ``table_generation(lapse_table_generations())``.
    """
    return table_dict_of(lapse_file, lapse_table_index(), generation)   # noqa: F821


def rentenfaktor_table_dict():
    """The *Rentenfaktor* table as a dict by column: ``{column: {key: value}}``.

    Keyed as ``rentenfaktor_table()`` is indexed, by the tuple of
    ``rentenfaktor_table_index()``; the products' lookups read it.
    """
    return rentenfaktor_table().to_dict()


def rentenfaktor_table_dict_of(generation):
    """The *Rentenfaktor* table of ``generation`` as a dict by column (``table_dict_of``):
    the rows of every generation for ``-``, each replaced by the generation's own row of its
    key else; the products' lookups read it at
    ``table_generation(rentenfaktor_table_generations())``."""
    return table_dict_of(rentenfaktor_file, tuple(rentenfaktor_table_index()), generation)   # noqa: F821


def prem_freq_table_dict():
    """The premium frequency table as a dict by column: ``{column: {prem_freq: value}}``.

    ``Projection.prem_freq`` checks the frequency against its keys,
    ``prem_freq_load`` and ``instalments`` read the columns of their names.
    """
    return prem_freq_table().to_dict()


def surplus_table_dict():
    """The surplus table as a dict by column: ``{column: {key: value}}``.

    Keyed as ``surplus_table()`` is indexed, by the tuple of ``surplus_table_index()``;
    the products' lookups read it.
    """
    return surplus_table().to_dict()


def charge_table_dict():
    """The charge table as a dict by column: ``{column: {key: value}}``.

    Keyed as ``charge_table()`` is indexed by ``charge_table_index()``; the products'
    lookups read it.
    """
    return charge_table().to_dict()


def charge_table_dict_of(generation):
    """The cost table of ``generation`` as a dict by column (``table_dict_of``): the rows of
    every generation for ``-``, each replaced by the generation's own row of its cost group
    else; the products' lookups read it at ``table_generation(charge_table_generations())``.
    """
    return table_dict_of(charge_file, charge_table_index(), generation)   # noqa: F821


def hoechstrechnungszins_table_dict():
    """The *Höchstrechnungszins* bands as a dict by column: ``{column: {year_from: value}}``.

    The keys in the file's order; ``Projection.hoechstrechnungszins`` tries the bands in
    that order on the ``year_to`` and ``max_rate`` columns.
    """
    return hoechstrechnungszins_table().to_dict()


def hoechstrechnungszins_table_dict_of(generation):
    """The *Höchstrechnungszins* bands of ``generation`` as a dict by column
    (``table_dict_of``); ``Projection.hoechstrechnungszins`` reads it at
    ``table_generation(hoechstrechnungszins_table_generations())``."""
    return table_dict_of(hoechstrechnungszins_file, "year_from", generation)   # noqa: F821
