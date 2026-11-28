"""The static usage scan of the parameter reads (``docs/core.md``, "The parameter files").

A plain module beside the core model, not a model space: ``mx.read_model`` of ``core/Core``
does not see it.  ``scan(model)`` reads a product's modelx model, the formula sources of its
``Projection`` and ``Data`` cells only, and evaluates no ``Projection`` cell; of the loader it
evaluates ``param_layers()``, ``param_paths()`` (for the files' names) and the term
``param_indirect()``, and of the table factory ``CoreTables`` the cell ``items()`` only,
``{table: (item, ...)}``, no rate.

A read counts for a product only where its cell is reachable:

- the roots are the product's own cells (``_is_defined()``) in ``Projection`` and ``Data`` and
  every cell named ``result_*`` or ``check_*``;
- the edges are every ``ast.Name`` id and ``ast.Attribute`` attr in a cell's
  ``formula.source`` that names a cell of either space.

This is meant to over-approximate what a run evaluates: ``tests/test_core_quota.py`` checks
that every ``Projection`` cell the core quota records as executed is reachable (``Data``
cells are not compared).  Where that holds, an item reported unused is read by no executed
``Projection`` cell, and a call to a missing item is reported for every such call a run makes.  Counting every inherited core cell instead would flag core items in products
that never evaluate the core cell reading them.

In a reachable cell a call ``param("<item>")`` (or ``data.param("<item>")``) with one string
literal reads that item, and so does a call ``param_basis(<purpose>, "<item>")``, the read of an
item for a purpose, whose second argument is a string literal, and a call
``param_at("<item>", <generation>)``, the read of an item at another generation than the point's.  Any other reference to
``param`` or ``param_basis`` is an indirect read, which the cell has to declare in
``param_indirect()``, ``{cell: (item, ...)}``; the declared items count as read by the cell.
A cell other than the loader cells (``param``, ``param_basis``, ``basis_set`` and the
readers) must not reference the readers behind ``param`` (``param_dict``, ``param_layers``,
``param_rows``, ``param_paths``, ``param_keyed``, ``param_keyed_rows``, ``param_basis_rows``,
``param_basis_sets``) or the files they read (``param_core_path``, ``param_tables_path``,
``param_tariff_path``, ``param_keyed_path``, ``param_basis_path``, ``param_file``), and a
product must not define ``param_core_path`` or ``param_tables_path``: the core file and the
table parameter file are the ones beside the core's loaders.

A tariff chooses its tables by the items named ``<role>_table`` of its tariff-type and tariff
layers, each holding a table name.  The product reads the items of exactly the tables these
items name: every item ``items()`` lists for a chosen table counts as read by the cells that
read the choice item.  The factory's own read by a computed name is therefore not declared
in ``param_indirect()``, and an item of a table no choice names is not read.  A cell of
``Projection`` or ``Data`` does not read an item of the tables layer itself, by a literal
call or a declaration: a table's items are read through the factory.

The problems of one product: a call or declared item naming an item no layer holds, an item
of the tariff-type or the tariff layer that no reachable cell reads, an undeclared indirect
read, a declared cell that does not exist, a bypass of ``param`` through a reader or a file
path, a product-defined ``param_core_path`` or ``param_tables_path``, a choice item naming a
table the factory does not hold, a reachable cell reading an item of the tables layer
directly, an item named ``<role>_table`` in the core or the tables
layer (a table choice outside the tariff-type and tariff files), an item of the tables layer
that ``items()`` lists for no table, and an item ``items()`` lists for a table that stands
in another layer than the tables layer.  An item of the core file is checked across all
products together, ``unused_core_items(usages)``: it is used if any product reads it; so is
a table, ``unchosen_tables(usages)``: it is chosen if any product has a choice item that
names it and that a reachable cell reads.
An item of ``param_keyed.csv``, the values per tariff and generation (``param_keyed()``), is
read for a point only through the bare ``param("<item>")`` of a ``Projection`` cell: the
problems of the file are an item no reachable cell reads, an item that a reachable cell reads
through ``data.param`` or in ``Data``, which take no point, and a table choice naming a table
the factory does not hold. The items of every table its values name count as read, and
such a table as chosen.
An item of ``param_basis.csv``, the sets of calculation bases per purpose
(``param_basis_sets()``), is a problem where no reachable cell reads it (its interest
``rechnungszins`` where the core's ``int_rate`` is not reachable) and where a table choice
names a table the factory does not hold; the items of every table a choice of a set names
count as read, and such a table as chosen.
An item of ``param_table_keys.csv``, the keyed table accesses (``param_table_keys()``), is
read for a life through a literal ``table_access("<item>", ...)``,
``table_access_of("<item>", ...)`` or ``table_access_at("<item>", ...)`` of a reachable cell; any other reference to the two is a
read by a computed name, a problem.  The problems of the file are an item no reachable cell
reads so and a table naming a table the factory does not hold; the items of every table its
rows name count as read by the cells that read the item so, and such a table as chosen.
The keyed reads are kept apart from the reads of the layers (``key_reads``): a cell that
reads the keyed access of a choice does not read the choice item of the tariff type.
An item of ``param_age_shift.csv``, the age shifts by year of birth (``param_age_shift()``),
is read for a life through a literal ``age_shift_at("<item>", ...)`` or
``age_shift_of("<item>", ...)`` of a reachable cell, kept apart as ``shift_reads``; any other
reference to the two is a read by a computed name, a problem, and so is an item of the file
no reachable cell reads so.  ``param_has``, the question whether a layer holds an optional
item, is a loader cell: it reads the layers and no value; an item a reachable cell asks for
with a literal ``param_has("<item>")`` is optional: where no layer holds it, its literal
reads, of the layers, of a keyed access and of an age shift, are no reads of the product and
no problem.
``tools/params.py``, the view of a tariff's parameters, builds on this scan.
"""
import ast
import textwrap
from dataclasses import dataclass

SPACES = ("Projection", "Data")
ROOT_PREFIXES = ("result_", "check_")
LOADER = "param"
# the read of a parameter at another generation than the point's, its item the first argument
GEN_LOADER = "param_at"
BASIS_LOADER = "param_basis"
BASIS_ITEM = "rechnungszins"
BASIS_INTEREST = "int_rate"
READERS = frozenset({"param_dict", "param_layers", "param_rows", "param_paths", "param_keyed",
                     "param_keyed_rows", "param_basis_rows", "param_basis_sets",
                     "param_table_keys_rows", "param_table_keys", "param_age_shift_rows",
                     "param_age_shift"})
# the files beside the core's loaders, each with what the problem line calls it
CORE_PATHS = {"param_core_path": "the core file is the core's param_core.csv",
              "param_tables_path": "the table parameter file is the core's param_tables.csv"}
PATHS = frozenset({*CORE_PATHS, "param_tariff_path", "param_keyed_path", "param_basis_path",
                   "param_table_keys_path", "param_age_shift_path", "param_file"})
# the reads of a keyed table access, each with the item's name as its first argument
KEY_LOADERS = frozenset({"table_access", "table_access_of", "table_access_at"})
# the reads of an age shift by year of birth, each with the item's name as its first argument
SHIFT_LOADERS = frozenset({"age_shift_at", "age_shift_of"})
LOADER_CELLS = READERS | KEY_LOADERS | SHIFT_LOADERS | {LOADER, BASIS_LOADER, GEN_LOADER,
                                                        "basis_set", "param_has"}
PRODUCT_LAYERS = ("tariff_type", "tariff")
TABLES_LAYER = "tables"
CHOICE_SUFFIX = "_table"


@dataclass(frozen=True)
class Usage:
    """What ``scan`` found for one model.

    ``layers`` is ``param_layers()``, ``reads`` maps each item read to the reachable cells
    reading it, ``reachable`` the names of the reachable cells, ``indirect`` the declared
    ``param_indirect()`` and ``problems`` one line per problem, empty for a clean model.
    ``tables`` is the factory's ``items()``, ``{table: (item, ...)}``, and ``choices`` the
    table choices of the product layers, ``{choice item: table name}``.  ``keyed`` is
    ``param_keyed()``, ``{item: {(tariff_id, tariff_generation): value}}``, the values per
    tariff and generation of ``param_keyed.csv``.  ``basis`` is ``param_basis_sets()``,
    ``{purpose: {item: value}}``, the sets of calculation bases per purpose of
    ``param_basis.csv``.  ``table_keys`` is ``param_table_keys()``, ``{item: {(generation,
    sex, smoker): (table, age_shift, factor)}}``, the keyed table accesses of
    ``param_table_keys.csv``, and ``key_reads`` maps each item read through a literal
    ``table_access`` or ``table_access_of`` to the reachable cells reading it so.
    ``age_shifts`` is ``param_age_shift()``, ``{item: ((generation, sex, birth_year_from,
    birth_year_to, age_shift), ...)}``, the age shifts by year of birth of
    ``param_age_shift.csv``, and ``shift_reads`` maps each item read through a literal
    ``age_shift_at`` or ``age_shift_of`` to the reachable cells reading it so.
    """

    layers: dict
    reads: dict
    reachable: frozenset
    indirect: dict
    problems: list
    tables: dict
    choices: dict
    keyed: dict = None
    basis: dict = None
    table_keys: dict = None
    key_reads: dict = None
    age_shifts: dict = None
    shift_reads: dict = None


def _references(tree: ast.AST) -> set[str]:
    """Every ``ast.Name`` id and ``ast.Attribute`` attr in ``tree``."""
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
    return names


def _is_loader(node: ast.AST) -> bool:
    return ((isinstance(node, ast.Name) and node.id == LOADER)
            or (isinstance(node, ast.Attribute) and node.attr == LOADER))


def _is_basis_loader(node: ast.AST) -> bool:
    return isinstance(node, ast.Name) and node.id == BASIS_LOADER


def _is_gen_loader(node: ast.AST) -> bool:
    return isinstance(node, ast.Name) and node.id == GEN_LOADER


def _param_reads(tree: ast.AST) -> tuple[list[tuple[str, bool]], bool]:
    """The items of the literal ``param("<item>")`` calls in ``tree``, each with whether the
    call is the bare name ``param`` (the ``Projection``'s read for the point) rather than
    ``data.param``, and whether ``tree`` references ``param`` in any other way.  A call
    ``param_basis(<purpose>, "<item>")``, the read of an item for a purpose, whose second
    argument is a string literal, reads that item as the bare ``param`` does, and so does a
    call ``param_at("<item>", <generation>)``, the read at another generation; any other
    reference to ``param_basis`` or ``param_at`` is an indirect read too."""
    items = []
    literal = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and _is_loader(node.func) and len(node.args) == 1
                and not node.keywords and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)):
            items.append((node.args[0].value, isinstance(node.func, ast.Name)))
            literal.add(id(node.func))
        elif (isinstance(node, ast.Call) and _is_basis_loader(node.func)
              and len(node.args) == 2 and not node.keywords
              and isinstance(node.args[1], ast.Constant)
              and isinstance(node.args[1].value, str)):
            items.append((node.args[1].value, True))
            literal.add(id(node.func))
        elif (isinstance(node, ast.Call) and _is_gen_loader(node.func) and node.args
              and not node.keywords and isinstance(node.args[0], ast.Constant)
              and isinstance(node.args[0].value, str)):
            items.append((node.args[0].value, True))
            literal.add(id(node.func))
    indirect = any((_is_loader(node) or _is_basis_loader(node) or _is_gen_loader(node))
                   and id(node) not in literal
                   for node in ast.walk(tree))
    return items, indirect


def _key_reads(tree: ast.AST, loaders=KEY_LOADERS) -> tuple[list[str], bool]:
    """The items of the literal ``table_access("<item>", ...)`` and
    ``table_access_of("<item>", ...)`` calls in ``tree``, and whether ``tree`` references the
    two in any other way, a read of a keyed access by a computed name; with ``loaders``
    ``SHIFT_LOADERS`` the same for ``age_shift_at`` and ``age_shift_of``."""
    items = []
    literal = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in loaders and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)):
            items.append(node.args[0].value)
            literal.add(id(node.func))
    computed = any(isinstance(node, ast.Name) and node.id in loaders
                   and id(node) not in literal for node in ast.walk(tree))
    return items, computed


def _asked(tree: ast.AST) -> list[str]:
    """The items of the literal ``param_has("<item>")`` calls in ``tree``, bare or as
    ``data.param_has``: the optional items a cell asks for before it reads them."""
    return [node.args[0].value for node in ast.walk(tree)
            if isinstance(node, ast.Call) and node.args
            and ((isinstance(node.func, ast.Name) and node.func.id == "param_has")
                 or (isinstance(node.func, ast.Attribute) and node.func.attr == "param_has"))
            and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)]


def _cells(model) -> dict[str, list]:
    """Every cell of the model's ``Projection`` and ``Data`` by name."""
    cells = {}
    for space in SPACES:
        for name, cell in model.spaces[space].cells.items():
            cells.setdefault(name, []).append(cell)
    return cells


def _in_projection(model, name: str) -> list[bool]:
    """For each cell of ``_cells(model)[name]``, in its order, whether it is a cell of
    ``Projection``."""
    return [space == "Projection" for space in SPACES if name in model.spaces[space].cells]


def scan(model) -> Usage:
    """Scan one model's parameter reads statically (module docstring)."""
    cells = _cells(model)
    trees = {name: [ast.parse(textwrap.dedent(cell.formula.source)) for cell in group]
             for name, group in cells.items()}
    references = {name: set().union(*map(_references, group)) & set(cells)
                  for name, group in trees.items()}

    roots = {name for name, group in cells.items()
             if name.startswith(ROOT_PREFIXES) or any(cell._is_defined() for cell in group)}
    reachable = set()
    stack = sorted(roots)
    while stack:
        name = stack.pop()
        if name not in reachable:
            reachable.add(name)
            stack.extend(references[name] - reachable)

    data = model.Data
    layers = data.param_layers()
    indirect = dict(data.param_indirect())
    files = {layer: path.name for layer, path in data.param_paths().items()}
    keyed_file = data.param_keyed_path().name
    tables = dict(model.CoreTables.items())
    choices = {item: value for layer in PRODUCT_LAYERS
               for item, value in layers.get(layer, {}).items()
               if item.endswith(CHOICE_SUFFIX)}
    problems = []

    keyed = dict(data.param_keyed())
    basis = {purpose: dict(values) for purpose, values in data.param_basis_sets().items()}
    basis_file = data.param_basis_path().name
    table_keys = dict(data.param_table_keys())
    keys_file = data.param_table_keys_path().name
    age_shifts = dict(data.param_age_shift())
    shifts_file = data.param_age_shift_path().name
    reads = {}
    key_reads = {}
    shift_reads = {}
    pointless = {}
    asked = set()
    for name in sorted(reachable):
        if name in LOADER_CELLS:
            continue
        indirect_ref = False
        for tree, projection in zip(trees[name], _in_projection(model, name)):
            asked.update(_asked(tree))
            items, other = _param_reads(tree)
            indirect_ref = indirect_ref or other
            for item, bare in items:
                reads.setdefault(item, set()).add(name)
                if not (projection and bare):
                    pointless.setdefault(item, set()).add(name)
            keys, computed = _key_reads(tree)
            for item in keys:
                key_reads.setdefault(item, set()).add(name)
            if computed:
                problems.append(f"cell {name} reads a keyed table access by a computed name, "
                                f"not by a literal table_access(\"<item>\", ...)")
            shifts, computed = _key_reads(tree, SHIFT_LOADERS)
            for item in shifts:
                shift_reads.setdefault(item, set()).add(name)
            if computed:
                problems.append(f"cell {name} reads an age shift by a computed name, "
                                f"not by a literal age_shift_at(\"<item>\", ...)")
        if indirect_ref and name not in indirect:
            problems.append(f"cell {name} reads a parameter by a computed name and is not "
                            f"declared in param_indirect()")

    for item in sorted(asked):
        if not any(item in layer for layer in layers.values()):
            for found in (reads, pointless, key_reads, shift_reads):
                found.pop(item, None)

    for name, items in sorted(indirect.items()):
        if name not in cells:
            problems.append(f"param_indirect() declares {name}, which is no cell")
            continue
        for item in items:
            if name in reachable:
                reads.setdefault(item, set()).add(name)
            elif not any(item in layer for layer in layers.values()):
                problems.append(f"param_indirect() declares item {item!r} for cell {name}, "
                                f"which no layer holds")

    for item in sorted(reads):
        if item in layers[TABLES_LAYER]:
            for name in sorted(reads[item]):
                problems.append(f"cell {name} reads the item {item!r} of the tables layer "
                                f"directly, not through the table factory")

    for choice, table in choices.items():
        for item in tables.get(table, ()) if choice in reads else ():
            reads.setdefault(item, set()).update(reads[choice])
    for choice, values in keyed.items():
        for table in values.values() if choice.endswith(CHOICE_SUFFIX) else ():
            for item in tables.get(table, ()) if choice in reads else ():
                reads.setdefault(item, set()).update(reads[choice])
            if table not in tables:
                problems.append(f"item {choice!r} of {keyed_file} names the table {table!r}, "
                                f"which the factory does not hold")
    for purpose, values in basis.items():
        for choice, table in values.items():
            if not choice.endswith(CHOICE_SUFFIX):
                continue
            for item in tables.get(table, ()) if choice in reads else ():
                reads.setdefault(item, set()).update(reads[choice])
            if table not in tables:
                problems.append(f"item {choice!r} of the purpose {purpose!r} in {basis_file} "
                                f"names the table {table!r}, which the factory does not hold")
    for choice, values in table_keys.items():
        for key, (table, _shift, _factor) in values.items():
            for item in tables.get(table, ()) if choice in key_reads else ():
                reads.setdefault(item, set()).update(key_reads[choice])
            if table not in tables:
                problems.append(f"item {choice!r} of {keys_file} names the table {table!r} "
                                f"for {key}, which the factory does not hold")

    for name in sorted(cells):
        if name in LOADER_CELLS:
            continue
        bypass = sorted(set().union(*map(_references, trees[name])) & (READERS | PATHS))
        if bypass:
            problems.append(f"cell {name} reads the parameters around param(): "
                            f"{', '.join(bypass)}")
    for path, file in CORE_PATHS.items():
        if data.cells[path]._is_defined():
            problems.append(f"Data defines {path}; {file} beside its loaders")

    for item in sorted(reads):
        if not any(item in layer for layer in layers.values()):
            problems.append(f"item {item!r} read by {', '.join(sorted(reads[item]))} "
                            f"stands in no layer")
    for layer in PRODUCT_LAYERS:
        for item in layers.get(layer, {}):
            if item not in reads:
                problems.append(f"item {item!r} of the {layer} layer ({files[layer]}) "
                                f"is read by no reachable cell")
    for item in sorted(keyed):
        if item not in reads:
            problems.append(f"item {item!r} of {keyed_file} is read by no reachable cell")
        for name in sorted(pointless.get(item, ())):
            problems.append(f"cell {name} reads the item {item!r}, which has values per tariff "
                            f"or generation in {keyed_file}, without the point: through "
                            f"data.param or in Data, not through the Projection's param")
    for item in sorted(table_keys):
        if item not in key_reads:
            problems.append(f"item {item!r} of {keys_file} is read by no reachable cell "
                            f"through table_access or table_access_of")
    for item in sorted(age_shifts):
        if item not in shift_reads:
            problems.append(f"item {item!r} of {shifts_file} is read by no reachable cell "
                            f"through age_shift_at or age_shift_of")
    for purpose, values in basis.items():
        for item in values:
            used = BASIS_INTEREST in reachable if item == BASIS_ITEM else item in reads
            if not used:
                problems.append(f"item {item!r} of the purpose {purpose!r} in {basis_file} "
                                f"is read by no reachable cell")
    for layer in PRODUCT_LAYERS:
        for item in layers.get(layer, {}):
            if item in choices and choices[item] not in tables:
                problems.append(f"item {item!r} of the {layer} layer ({files[layer]}) names "
                                f"the table {choices[item]!r}, which the factory does not hold")
    for layer in ("core", TABLES_LAYER):
        for item in layers[layer]:
            if item.endswith(CHOICE_SUFFIX):
                problems.append(f"item {item!r} of the {layer} layer ({files[layer]}) is a "
                                f"table choice outside the tariff-type and tariff files")
    for table, items in tables.items():
        for item in items:
            for layer, values in layers.items():
                if layer != TABLES_LAYER and item in values:
                    problems.append(f"item {item!r} of the table {table!r} stands in the "
                                    f"{layer} layer ({files[layer]}), not in the tables layer")
    listed = set().union(*tables.values())
    for item in layers[TABLES_LAYER]:
        if item not in listed:
            problems.append(f"item {item!r} of the {TABLES_LAYER} layer "
                            f"({files[TABLES_LAYER]}) belongs to no table")

    return Usage(layers=layers,
                 reads={item: frozenset(names) for item, names in reads.items()},
                 reachable=frozenset(reachable), indirect=indirect, problems=problems,
                 tables=tables, choices=choices, keyed=keyed, basis=basis,
                 table_keys=table_keys,
                 key_reads={item: frozenset(names) for item, names in key_reads.items()},
                 age_shifts=age_shifts,
                 shift_reads={item: frozenset(names) for item, names in shift_reads.items()})


def unused_core_items(usages) -> list[str]:
    """The items of the core file that none of the scanned models reads, sorted."""
    usages = list(usages)
    core = set().union(*(usage.layers["core"] for usage in usages))
    read = set().union(*(usage.reads for usage in usages))
    return sorted(core - read)


def unchosen_tables(usages) -> list[str]:
    """The tables of the factory that none of the scanned models chooses, sorted: a table is
    chosen where a choice item names it that a reachable cell reads."""
    usages = list(usages)
    held = set().union(*(usage.tables for usage in usages))
    chosen = {table for usage in usages for choice, table in usage.choices.items()
              if choice in usage.reads}
    chosen |= {table for usage in usages for choice, values in (usage.keyed or {}).items()
               if choice.endswith(CHOICE_SUFFIX) and choice in usage.reads
               for table in values.values()}
    chosen |= {table for usage in usages for values in (usage.basis or {}).values()
               for choice, table in values.items()
               if choice.endswith(CHOICE_SUFFIX) and choice in usage.reads}
    chosen |= {table for usage in usages for choice, values in (usage.table_keys or {}).items()
               if choice in (usage.key_reads or {})
               for table, _shift, _factor in values.values()}
    return sorted(held - chosen)
