"""Workspace-aware Lean bridge (Gap 2, Phase 3).

Resolves a declaration inside the CONSUMER project's own Lake
workspace, using the existing exporter's ``--module`` mode against
the consumer's built environment. Unlike ``tools/lean_bridge.py``
(the Milestone 2 path), this module never copies the consumer's
declarations into a temporary standalone Subject-style project,
never writes a lakefile for the consumer, and never substitutes a
different Lean toolchain: the toolchain is read from the consumer's
own ``lean-toolchain`` file and checked against the published
compatibility matrix (``semantica/toolchains.json``).

Outcomes are kept separate from semantic verdicts:

- ``status == "ok"``: the declaration was exported; ``sir`` holds
  the SIR JSON and ``declaration_fingerprint`` its hash. Any
  semantic verdict is produced afterwards by the trusted kernel
  through the public SDK, never by this module.
- ``status == "unsupported"``: a named piece is outside the
  supported fragment or the toolchain has no tested matrix row.
- ``status == "operational_error"``: the request itself failed
  (no Lake project, build failure, declaration does not exist,
  exporter unavailable). An operational error is never a semantic
  verdict: a missing declaration is not REFUTED.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

WORKSPACE_PROTOCOL = "semantica-workspace/1"

_REPO_ROOT = Path(os.environ.get("SEMANTICA_CHECKOUT") or Path(__file__).resolve().parents[1]).resolve()
_EXPORT_DIR = _REPO_ROOT / "lean" / "export"
_EXPORT_BIN = _EXPORT_DIR / ".lake" / "build" / "bin" / "semantica_export"
_MATRIX_PATH = Path(__file__).resolve().parent / "toolchains.json"


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def load_toolchain_matrix() -> dict:
    return json.loads(_MATRIX_PATH.read_text(encoding="utf-8"))


def tested_consumer_toolchains() -> list:
    matrix = load_toolchain_matrix()
    return sorted({row["toolchain"] for row in matrix["toolchains"]
                   if row.get("role") == "consumer-project"
                   and row.get("status") == "tested"})


@dataclass
class WorkspaceResult:
    """The record of one workspace resolution. ``status`` is not a
    semantic verdict; see the module docstring."""
    status: str  # "ok" | "unsupported" | "operational_error"
    project_root: str
    module: str
    declaration: str
    toolchain: str | None = None
    lakefile: str | None = None  # "lakefile.lean" | "lakefile.toml"
    workspace_revision: str | None = None
    lockfile_hash: str | None = None
    dependency_fingerprints: dict = field(default_factory=dict)
    declaration_fingerprint: str | None = None
    sir: dict | None = None
    params: list = field(default_factory=list)
    lean_version: str | None = None
    reason: str = ""

    def to_json(self) -> dict:
        return {
            "protocol": WORKSPACE_PROTOCOL,
            "status": self.status,
            "project_root": self.project_root,
            "module": self.module,
            "declaration": self.declaration,
            "toolchain": self.toolchain,
            "lakefile": self.lakefile,
            "workspace_revision": self.workspace_revision,
            "lockfile_hash": self.lockfile_hash,
            "dependency_fingerprints": dict(self.dependency_fingerprints),
            "declaration_fingerprint": self.declaration_fingerprint,
            "sir": self.sir,
            "params": list(self.params),
            "lean_version": self.lean_version,
            "reason": self.reason,
        }


def _elan_bin(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    candidate = Path.home() / ".elan" / "bin" / name
    return str(candidate) if candidate.exists() else None


def _exporter_env(toolchain: str) -> dict:
    env = dict(os.environ)
    # The exporter binary is built against the consumer's toolchain
    # (see _ensure_exporter); its sysroot is that toolchain's.
    version = toolchain.split(":")[-1]
    sysroot = Path.home() / ".elan" / "toolchains" / \
        f"leanprover--lean4---{version}"
    if sysroot.exists():
        env["LEAN_SYSROOT"] = str(sysroot)
    env["PATH"] = str(Path.home() / ".elan" / "bin") + ":" + \
        env.get("PATH", "")
    return env


def exporter_location() -> dict:
    """Where the Lean exporter is expected. The exporter binary is
    checkout-declared: it is built from the Semantica checkout's
    lean/export package and is NOT bundled in the installed Python
    package. When it is absent, workspace resolution fails
    explicitly with this location named, never silently."""
    return {"export_dir": str(_EXPORT_DIR), "export_bin": str(_EXPORT_BIN),
            "available": _EXPORT_BIN.exists(),
            "checkout_present": (_EXPORT_DIR / "lakefile.lean").exists()}


def _exporter_pinned_toolchain() -> str | None:
    pin = _EXPORT_DIR / "lean-toolchain"
    return pin.read_text(encoding="utf-8").strip() if pin.exists() \
        else None


def _ensure_exporter(toolchain: str) -> str | None:
    """Return an exporter binary built with the CONSUMER's toolchain.

    Olean files are toolchain-specific: a v4.36.0 exporter cannot
    read a v4.23.0 consumer's modules. When the consumer toolchain
    matches the exporter's pinned toolchain, the in-tree build is
    used. Otherwise a per-toolchain variant is built from the same
    exporter source in ``.exporter-build/<version>/`` with its
    lean-toolchain set to the consumer's toolchain. The exporter
    source is toolchain-portable (it carries its own exact rational
    type, QRat, instead of Lean's core Rat, which v4.23.0 lacks).

    Installed package without a checkout: there is nothing to build
    the exporter from, so this returns None and the caller fails
    explicitly, naming the expected location; no substitute
    exporter is ever improvised.
    """
    if not (_EXPORT_DIR / "lakefile.lean").exists():
        return None
    lake = _elan_bin("lake")
    if lake is None:
        return None
    if toolchain == _exporter_pinned_toolchain():
        run = subprocess.run([lake, "build", "semantica_export"],
                             cwd=_EXPORT_DIR, capture_output=True,
                             text=True, timeout=900,
                             env=_exporter_env(toolchain))
        return str(_EXPORT_BIN) if run.returncode == 0 and \
            _EXPORT_BIN.exists() else None
    version = toolchain.split(":")[-1]
    variant = _REPO_ROOT / ".exporter-build" / version
    variant_bin = variant / ".lake" / "build" / "bin" / "semantica_export"
    import shutil as _shutil
    variant.mkdir(parents=True, exist_ok=True)
    for name in ("Main.lean", "lakefile.lean", "lake-manifest.json"):
        _shutil.copy2(_EXPORT_DIR / name, variant / name)
    (variant / "lean-toolchain").write_text(toolchain + "\n",
                                            encoding="utf-8")
    run = subprocess.run([lake, "build", "semantica_export"],
                         cwd=variant, capture_output=True, text=True,
                         timeout=900, env=_exporter_env(toolchain))
    return str(variant_bin) if run.returncode == 0 and \
        variant_bin.exists() else None


def _workspace_revision(root: Path) -> str | None:
    git = shutil.which("git")
    if git is None:
        return None
    run = subprocess.run([git, "-C", str(root), "rev-parse", "HEAD"],
                         capture_output=True, text=True, timeout=60)
    return run.stdout.strip() if run.returncode == 0 else None


def _dependency_fingerprints(root: Path) -> dict:
    """Hash source inputs, including local and Git packages from Lake's lockfile."""
    root = root.resolve()
    roots = {"": root}
    lock = root / "lake-manifest.json"
    if lock.is_file():
        manifest = json.loads(lock.read_text(encoding="utf-8"))
        packages = root / manifest.get("packagesDir", ".lake/packages")
        for package in manifest.get("packages", []):
            name = package["name"].strip("«»")
            roots[f"@{name}/"] = (root / package["dir"] if package["type"] == "path"
                                 else packages / name)
    fingerprints = {}
    for prefix, folder in roots.items():
        for directory, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d not in
                       (".git", ".lake", ".venv", "__pycache__", "node_modules")]
            for name in files:
                if name.startswith(".semantica-check-"):
                    continue
                path = Path(directory) / name
                relative = path.relative_to(folder).as_posix()
                if not (relative.startswith(("semantic/interpretations/", "semantic/bundles/")) or
                        name.endswith((".lean", ".py", ".toml")) or
                        name in ("lake-manifest.json", "lean-toolchain")):
                    continue
                fingerprints[prefix + relative] = _sha256_file(path)
    return fingerprints


def workspace_fingerprint(root: Path) -> str:
    inputs = _dependency_fingerprints(root)
    here = Path(__file__).parent
    for file in here.rglob("*"):
        if file.is_file() and file.name.endswith((".lean.in", ".py", ".json")):
            inputs["checker/" + file.relative_to(here).as_posix()] = _sha256_file(file)
    return _sha256_bytes(json.dumps(inputs, sort_keys=True).encode())


def _lean_path(root: Path, lake, env) -> str:
    run = subprocess.run([lake, "env", "printenv", "LEAN_PATH"], cwd=root,
                         capture_output=True, text=True, env=env, timeout=90)
    if run.returncode:
        return ""
    return os.pathsep.join(str((root / p).resolve()) for p in
                           run.stdout.strip().split(os.pathsep) if p)


def _checked_module_path(root: Path, lake: str, env: dict, module: str,
                         *, build: bool = True) -> str:
    """Build the named module and verify Lake's result against import order.

    Keep the default targets as an additional project health check. A bare
    build can succeed without touching the module that Lean will import.
    """
    if not isinstance(module, str) or not all(
            part.rstrip("'").isidentifier() for part in module.split(".")):
        raise OSError(f"unsupported Lean module name {module!r}")
    args = [lake]
    if not build:
        args.append("--no-build")
    args.extend(["query", f"+{module}:olean"])
    if build:
        args.append("@/")
    result = subprocess.run(args, cwd=root, capture_output=True, text=True,
                            timeout=900, env=env)
    # Lake query reports target results in order, progress on stderr.
    first = result.stdout.partition("\n")[0].strip()
    if result.returncode or not first:
        detail = (result.stderr or result.stdout).strip()[-600:]
        raise OSError(f"could not load Lean module {module}: {detail or 'no current artifact'}")
    artifact = (root / first).resolve()
    path = _lean_path(root, lake, env)
    relative = Path(*module.split(".")).with_suffix(".olean")
    candidates = (Path(folder) / relative for folder in path.split(os.pathsep) if folder)
    selected = next((p.resolve() for p in candidates if p.is_file()), None)
    if selected != artifact:
        raise OSError(f"could not load Lean module {module}: Lake selected "
                      f"{artifact}, import path resolved to {selected}")
    return path


def resolve_declaration(project_root, module: str, declaration: str,
                        *, build: bool = True) -> WorkspaceResult:
    """Export ``declaration`` from ``module`` inside the consumer
    Lake workspace at ``project_root``.

    Builds the consumer project with its own lakefile and toolchain
    including the named module, then runs the exporter in ``--module`` mode with ``LEAN_PATH`` set to
    the consumer's built libraries. With build=False the requested module
    must already be up to date according to Lake.
    """
    root = Path(project_root)
    result = WorkspaceResult(status="operational_error",
                             project_root=str(root), module=module,
                             declaration=declaration)
    if not root.exists():
        result.reason = f"project root does not exist: {root}"
        return result
    lakefile = None
    for name in ("lakefile.lean", "lakefile.toml"):
        if (root / name).exists():
            lakefile = name
            break
    if lakefile is None:
        result.reason = ("no Lake configuration found "
                         "(lakefile.lean or lakefile.toml)")
        return result
    result.lakefile = lakefile
    toolchain_file = root / "lean-toolchain"
    if not toolchain_file.exists():
        result.status = "unsupported"
        result.reason = "consumer project has no lean-toolchain file"
        return result
    toolchain = toolchain_file.read_text(encoding="utf-8").strip()
    result.toolchain = toolchain
    tested = tested_consumer_toolchains()
    if toolchain not in tested:
        result.status = "unsupported"
        result.reason = (
            f"toolchain {toolchain!r} has no tested row in the "
            f"compatibility matrix (semantica/toolchains.json); "
            f"tested consumer toolchains: {tested}. The bridge "
            "never substitutes a different toolchain.")
        return result
    result.workspace_revision = _workspace_revision(root)
    manifest = root / "lake-manifest.json"
    if manifest.exists():
        result.lockfile_hash = _sha256_file(manifest)
    lake = _elan_bin("lake")
    if lake is None:
        result.reason = "no lake binary found (elan not installed)"
        return result
    exporter = _ensure_exporter(toolchain)
    if exporter is None:
        loc = exporter_location()
        result.reason = (
            "the Lean exporter is unavailable: expected a built "
            f"semantica_export at {loc['export_bin']} (built from the "
            "Semantica checkout's lean/export package); the installed "
            "Python package does not bundle the exporter binary, so "
            "workspace resolution fails explicitly rather than "
            "silently substituting another exporter")
        return result
    env = _exporter_env(toolchain)
    try:
        env["LEAN_PATH"] = _checked_module_path(root, lake, env, module, build=build)
    except (OSError, subprocess.TimeoutExpired) as exc:
        result.reason = f"consumer project build failed: {exc}"
        return result
    if manifest.exists():
        result.lockfile_hash = _sha256_file(manifest)
    result.dependency_fingerprints = _dependency_fingerprints(root)
    run = subprocess.run([exporter, "--module", module, declaration],
                         capture_output=True, text=True, timeout=300,
                         env=env)
    if run.returncode != 0:
        # The exporter exits nonzero exactly when the name is not a
        # definition in the environment. That is an operational
        # error about the request, never a semantic REFUTED.
        result.reason = ("declaration not found in the consumer "
                         "workspace: " +
                         (run.stderr or "exporter failed").strip()[:400])
        return result
    try:
        payload = json.loads(run.stdout.strip().splitlines()[-1])
    except Exception:
        result.status = "unsupported"
        result.reason = "exporter output was not JSON"
        return result
    result.lean_version = payload.get("lean_version")
    if payload.get("status") != "ok":
        result.status = "unsupported"
        result.reason = payload.get(
            "reason", "declaration is outside the supported fragment")
        return result
    if set(payload.get("axioms", [])) - {"propext", "Classical.choice", "Quot.sound"}:
        result.status = "unsupported"
        result.reason = "declaration depends on an unauthorized axiom"
        return result
    result.sir = payload["sir"]
    result.params = payload.get("params", [])
    canonical = json.dumps(
        {"module": module, "declaration": declaration,
         "sir": result.sir, "params": result.params},
        sort_keys=True)
    result.declaration_fingerprint = _sha256_bytes(
        canonical.encode("utf-8"))
    result.status = "ok"
    return result


__all__ = [
    "WORKSPACE_PROTOCOL", "WorkspaceResult", "resolve_declaration",
    "load_toolchain_matrix", "tested_consumer_toolchains",
    "exporter_location",
]
