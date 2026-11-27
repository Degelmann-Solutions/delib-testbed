"""A cache of the runs of ``tools/run_baseline.py``, outside the repository.

    from run_cache import cache_dir, run
    done = run(tree, "basisrente", out=folder)          # the runner of tree, via the cache
    done = run(tree, "basisrente", out=folder, cache=None)  # the same run, never cached

The tests' fixtures that run whole products (``runs`` in ``tests/conftest.py``,
``second_runs`` in ``tests/test_schema_second_run.py``) and both sides of
``tools/compare_parent.py`` start the runner through ``run``. A run whose inputs are the same
bytes as those of an earlier run is not run again: its exit status, its output and the files
it wrote are taken from the cache.

The key
-------
One SHA-256 over everything that decides a run, each part entered with its name:

- the format of the cache (``FORMAT``);
- how the product was named: a bare name (``name:<name>``) or a path (``path:<folder name>``);
- every file of the product folder, a copy's or the tree's ``products/<name>``, without
  ``__pycache__``, by its path in the folder and its bytes; the core symlinks are followed, so
  the core the folder reads enters with it, and each symlink's target enters as text;
- every file of the tree's ``core/`` and ``tools/`` (the runner and every file beside it),
  without ``__pycache__``, and the tree's ``uv.lock``, ``pyproject.toml`` and
  ``.python-version`` (a missing file enters as missing);
- the command that starts the runner, and the Python version (``sys.version``), the
  interpreter and the modelx version it runs with: those of this process for the default
  command, this interpreter, else those the command reports, asked once per command and tree;
- the runner's arguments (the engine, the cleanup, the workers, ``--write``), the folder of
  ``--out`` replaced by a placeholder;
- the environment variables ``ENV_KEYS`` (the BLAS/OpenMP thread counts, ``PYTHONHASHSEED``).

The paths of the tree, of the product folder and of ``--out`` enter as placeholders only, so
a copy run from another temporary folder with the same bytes hits; in the stored output and
the stored stderr they stand as placeholders too and are put back on a hit.

The entry
---------
One file per key, ``<cache>/<key[:2]>/<key>``: a header line, the SHA-256 of the body and the
body, the zlib-compressed JSON of the exit status, the output, the stderr and every file the
run left in ``--out`` (base64), and whether ``--out`` existed after the run. Only a run that
ended is stored, with any exit status, also one whose check is false or whose point raised; a
process ended by a signal or by the time-out (``subprocess.TimeoutExpired``) is not. An entry
is written to a temporary file in its folder and moved into place with ``os.replace``, so a
reader sees a whole entry or none, and several processes (``pytest-xdist``, the two sides of
the comparison) may read and write at the same time; two that miss on one key both run and
the second write replaces the first with the same content. An entry that cannot be read, is
cut short or whose body does not match its SHA-256 is a miss: the run runs and its entry
replaces the broken one. A failed write is ignored. The cache is never cleaned.

The place
---------
``$DELIB_RUN_CACHE`` if set; ``DELIB_RUN_CACHE=off`` switches the cache off. Else
``$XDG_CACHE_HOME/delib-testbed/runs``, else ``$HOME/.cache/delib-testbed/runs``. A place inside
the repository is refused (``CacheLocationError``): the repository holds no results
(``docs/vorbau.md``).
"""
from __future__ import annotations

import base64
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import uuid
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNNER = Path("tools") / "run_baseline.py"
FORMAT = "delib-run-cache 1"
HEADER = FORMAT.encode("ascii") + b"\n"
ENV_VAR = "DELIB_RUN_CACHE"
OFF = "off"
ENV_KEYS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "PYTHONHASHSEED")
TREE_FILES = ("uv.lock", "pyproject.toml", ".python-version")
TREE_FOLDERS = ("core", "tools")
PLACEHOLDERS = {"out": "<delib-run-cache:out>", "folder": "<delib-run-cache:folder>",
                "tree": "<delib-run-cache:tree>"}

# The default for ``run(cache=...)``: the place ``cache_dir`` names.
DEFAULT = object()


class CacheLocationError(ValueError):
    """The place of the cache lies inside the repository."""


class Done:
    """A run of the runner: its exit status, output and stderr, and whether it came from the
    cache."""

    def __init__(self, returncode: int, stdout: str, stderr: str, cached: bool):
        self.returncode, self.stdout, self.stderr, self.cached = returncode, stdout, stderr, cached


# --------------------------------------------------------------------------- the place

def cache_dir(environ=None, root: Path = ROOT) -> Path | None:
    """The folder of the cache, or ``None`` when ``DELIB_RUN_CACHE=off`` (see module
    docstring, "The place"); a folder inside ``root`` raises ``CacheLocationError``."""
    environ = os.environ if environ is None else environ
    chosen = environ.get(ENV_VAR, "")
    if chosen == OFF:
        return None
    if chosen:
        folder = Path(chosen).expanduser()
    elif environ.get("XDG_CACHE_HOME"):
        folder = Path(environ["XDG_CACHE_HOME"]) / "delib-testbed" / "runs"
    else:
        folder = Path(environ.get("HOME") or Path.home()) / ".cache" / "delib-testbed" / "runs"
    folder = folder.resolve()
    if folder.is_relative_to(Path(root).resolve()):
        raise CacheLocationError(
            f"the run cache {folder} lies inside the repository; set {ENV_VAR} to a folder "
            f"outside it or to {OFF}")
    return folder


# --------------------------------------------------------------------------- the key

def is_path(arg: str) -> bool:
    """Whether the runner reads ``arg`` as a path (as ``run_baseline.is_path``)."""
    return "/" in arg or "\\" in arg or arg in (".", "..")


def product_folder(tree: Path, product: str) -> Path:
    """The folder the runner of ``tree``, started in ``tree``, runs for ``product``."""
    return (tree / product).resolve() if is_path(product) else tree / "products" / product


def _walk(folder: Path, digest, label: str) -> None:
    """Enter every file under ``folder`` (symlinks followed, ``__pycache__`` left out) into
    ``digest``, by its path below ``folder`` and its bytes; a symlink's target as text."""
    if not folder.is_dir():
        _part(digest, label, b"missing")
        return
    for top, dirs, files in os.walk(folder, followlinks=True):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        here = Path(top)
        for name in sorted(dirs):
            if (here / name).is_symlink():
                _part(digest, f"{label}/link/{(here / name).relative_to(folder).as_posix()}",
                      os.readlink(here / name).encode("utf-8"))
        for name in sorted(files):
            path = here / name
            relative = path.relative_to(folder).as_posix()
            if path.is_symlink():
                _part(digest, f"{label}/link/{relative}", os.readlink(path).encode("utf-8"))
            _part(digest, f"{label}/file/{relative}", hashlib.sha256(path.read_bytes()).digest())


def _part(digest, name: str, value: bytes) -> None:
    for piece in (name.encode("utf-8"), value):
        digest.update(len(piece).to_bytes(8, "little"))
        digest.update(piece)


_VERSIONS: dict[tuple, str] = {}
_PROBE = ("import sys, importlib.metadata as m; "
          "print(repr((sys.version, sys.executable, m.version('modelx'))))")


def interpreter(command: list[str] | None, tree: Path) -> str:
    """The Python version, the interpreter and the modelx version the command runs with."""
    if command is None:
        return repr((sys.version, sys.executable, importlib.metadata.version("modelx")))
    key = (tuple(command), str(tree))
    if key not in _VERSIONS:
        done = subprocess.run([*command, "-c", _PROBE], cwd=tree, capture_output=True,
                              text=True, env=_child_env(command))
        if done.returncode != 0:
            raise RuntimeError(f"{' '.join(command)} cannot report its versions: "
                               f"{done.stderr.strip()[-500:]}")
        _VERSIONS[key] = done.stdout.strip()
    return _VERSIONS[key]


def run_key(tree: Path, product: str, args: list[str], out: Path | None = None,
            command: list[str] | None = None, env=None) -> str:
    """The key of a run (see module docstring, "The key")."""
    tree = Path(tree).resolve()
    env = os.environ if env is None else env
    digest = hashlib.sha256()
    _part(digest, "format", FORMAT.encode("ascii"))
    folder = product_folder(tree, product)
    _part(digest, "product", (f"path:{folder.name}" if is_path(product)
                              else f"name:{product}").encode("utf-8"))
    _walk(folder, digest, "folder")
    for name in TREE_FOLDERS:
        _walk(tree / name, digest, f"tree/{name}")
    for name in TREE_FILES:
        path = tree / name
        _part(digest, f"tree/{name}", path.read_bytes() if path.is_file() else b"\0missing")
    _part(digest, "command", repr(command).encode("utf-8"))
    _part(digest, "interpreter", interpreter(command, tree).encode("utf-8"))
    shown = [PLACEHOLDERS["out"] if out is not None and arg == str(out) else arg for arg in args]
    _part(digest, "args", "\0".join(shown).encode("utf-8"))
    for name in ENV_KEYS:
        _part(digest, f"env/{name}", repr(env.get(name)).encode("utf-8"))
    return digest.hexdigest()


# --------------------------------------------------------------------------- the entries

def entry_path(cache: Path, key: str) -> Path:
    return cache / key[:2] / key


def read_entry(cache: Path, key: str) -> dict | None:
    """The stored run of ``key``, or ``None`` (missing, cut short, damaged or of another
    shape)."""
    try:
        data = entry_path(cache, key).read_bytes()
        if not data.startswith(HEADER):
            return None
        digest, body = data[len(HEADER):len(HEADER) + 65], data[len(HEADER) + 65:]
        if digest != hashlib.sha256(body).hexdigest().encode("ascii") + b"\n":
            return None
        entry = json.loads(zlib.decompress(body))
        if not (isinstance(entry, dict) and entry.get("key") == key
                and isinstance(entry.get("returncode"), int)
                and isinstance(entry.get("stdout"), str) and isinstance(entry.get("stderr"), str)
                and isinstance(entry.get("files"), dict)
                and isinstance(entry.get("out_exists"), bool)):
            return None
        entry["files"] = {name: base64.b64decode(value, validate=True)
                          for name, value in entry["files"].items()}
        return entry
    except Exception:
        return None


def write_entry(cache: Path, key: str, entry: dict) -> None:
    """Store ``entry`` under ``key`` atomically; a failed write is ignored and leaves no
    temporary file behind."""
    stored = dict(entry, key=key,
                  files={name: base64.b64encode(value).decode("ascii")
                         for name, value in entry["files"].items()})
    body = zlib.compress(json.dumps(stored, sort_keys=True).encode("utf-8"))
    data = HEADER + hashlib.sha256(body).hexdigest().encode("ascii") + b"\n" + body
    target = entry_path(cache, key)
    tmp = target.parent / f".{key}.{os.getpid()}.{uuid.uuid4().hex}.tmp"
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(data)
        os.replace(tmp, target)
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


def _hide(text: str, paths: dict[str, str]) -> str:
    for name, path in sorted(paths.items(), key=lambda item: -len(item[1])):
        text = text.replace(path, PLACEHOLDERS[name])
    return text


def _show(text: str, paths: dict[str, str]) -> str:
    for name, path in paths.items():
        text = text.replace(PLACEHOLDERS[name], path)
    return text


# --------------------------------------------------------------------------- the run

def _child_env(command: list[str] | None, env=None) -> dict:
    child = dict(os.environ if env is None else env)
    if command is not None and command[0] == "uv":
        child.pop("VIRTUAL_ENV", None)  # uv takes the environment of the tree it runs in
    return child


def _execute(argv: list[str], cwd: Path, env: dict, timeout: float | None):
    """Start the runner; the one place a run happens (the tests count its calls)."""
    return subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True,
                          timeout=timeout)


def run(tree: Path, product: str, out: Path | None = None, *, args: list[str] = (),
        command: list[str] | None = None, cache=DEFAULT, timeout: float | None = None,
        env=None) -> Done:
    """Run the runner of ``tree`` on ``product`` in ``tree``, through the cache.

    ``out`` adds ``--write --out <out>``; ``args`` are further arguments of the runner;
    ``command`` starts it (default: this interpreter); ``env`` is its environment (default:
    this process's). ``cache`` is the cache's folder, ``None`` for no cache, and by default
    the place ``cache_dir`` names. A ``subprocess.TimeoutExpired`` passes through, nothing
    stored.
    """
    tree = Path(tree).resolve()
    if cache is DEFAULT:
        cache = cache_dir()
    argv_args = [product, *args] + (["--write", "--out", str(out)] if out is not None else [])
    child_env = _child_env(command, env)
    argv = [*(command or [sys.executable]), str(RUNNER), *argv_args]
    paths = {"tree": str(tree), "folder": str(product_folder(tree, product))}
    if out is not None:
        paths["out"] = str(out)
    key = None
    if cache is not None:
        key = run_key(tree, product, argv_args[1:], out, command, child_env)
        entry = read_entry(cache, key)
        if entry is not None:
            if out is not None and (entry["out_exists"] or entry["files"]):
                Path(out).mkdir(parents=True, exist_ok=True)
                for name, data in entry["files"].items():
                    (Path(out) / name).parent.mkdir(parents=True, exist_ok=True)
                    (Path(out) / name).write_bytes(data)
            return Done(entry["returncode"], _show(entry["stdout"], paths),
                        _show(entry["stderr"], paths), True)
    done = _execute(argv, tree, child_env, timeout)
    if key is not None and done.returncode >= 0:
        files = {}
        out_exists = out is not None and Path(out).is_dir()
        if out_exists:
            files = {path.relative_to(out).as_posix(): path.read_bytes()
                     for path in sorted(Path(out).rglob("*")) if path.is_file()}
        write_entry(cache, key, {"returncode": done.returncode,
                                 "stdout": _hide(done.stdout, paths),
                                 "stderr": _hide(done.stderr, paths),
                                 "files": files, "out_exists": out_exists})
    return Done(done.returncode, done.stdout, done.stderr, False)
