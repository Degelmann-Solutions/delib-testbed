"""Fixtures the test files share."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

pytest.register_assert_rewrite("helpers")

from helpers import (MODELS, PRODUCTS_DIR, ROOT, TOOLS_DIR, load_tool,  # noqa: E402
                     once_per_session, parse_output)

# The run cache of the runner (``tools/run_cache.py``), through which ``runs`` and
# ``second_runs`` (``tests/test_schema_second_run.py``) start it.
run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

FIXTURE = "product_models"
_models = {}


def _close_models() -> None:
    for model in _models.values():
        model.close()
    _models.clear()


@pytest.fixture(scope="session")
def product_models():
    """Every product's modelx model, read once for the files that share it.

    Shared by ``tests/test_core.py`` and the files ``tests/test_core_*.py`` split from it, so
    the ten models are read once, not once per file. A test that changes a model works on a
    scratch copy (``helpers.product_copy``), never on these. The models are closed when the
    next test's file does not use the fixture (``pytest_runtest_teardown``), so no other test
    file runs beside ten open models, as none did when one module held them.
    """
    def read(product):
        if product not in _models:
            _models[product] = mx.read_model(PRODUCTS_DIR / product / MODELS[product])
        return _models[product]

    yield read
    _close_models()


@pytest.fixture(scope="session")
def runs(tmp_path_factory):
    """Run every product as shipped with ``--write`` to a temporary folder, all in parallel
    processes: ``{product: (exit status, output, stderr, written file)}``.

    The runner is started through the run cache (``tools/run_cache.py``, at the place it
    names; ``DELIB_RUN_CACHE=off`` switches it off): a product whose folder, core, runner and
    the rest of the cache's key are the bytes of an earlier run is not run again, and its exit
    status, output and file come from the cache's entry outside the repository.

    Shared by ``tests/test_baseline.py`` and the tests of the schema points
    (``tests/test_schema_points.py``, ``tests/test_schema_second_run.py``), so the ten
    products are run once for them. Under ``pytest-xdist`` they are run once per session,
    not once per worker: one worker runs them, the others read its results
    (``helpers.once_per_session``).
    """
    def run(out):
        with ThreadPoolExecutor(max_workers=len(MODELS)) as pool:
            started = {product: pool.submit(run_cache.run, ROOT, product, out / product,
                                            timeout=900)
                       for product in sorted(MODELS)}
            results = {}
            for product, future in started.items():
                done = future.result()
                results[product] = (done.returncode, parse_output(done.stdout), done.stderr,
                                    out / product / "result_cf.csv")
        return results

    return once_per_session(tmp_path_factory, "written", run)


def pytest_collection_modifyitems(session, config, items):
    """Note the test files that use this file's ``product_models``, not a fixture of that
    name of their own (``tests/test_tables.py``)."""
    config.stash[_USERS] = {
        item.path for item in items
        if (defs := item._fixtureinfo.name2fixturedefs.get(FIXTURE))
        and defs[-1].func.__module__ == __name__}


def pytest_runtest_teardown(item, nextitem):
    """Close the shared models before a test file that does not use them."""
    if _models and (nextitem is None or nextitem.path not in item.config.stash[_USERS]):
        _close_models()


_USERS = pytest.StashKey[set]()
