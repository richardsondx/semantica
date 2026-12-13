"""Project workflow for the CLI (Phase 4, Gap 12).

A Semantica project is a directory with:

- ``semantica.toml``: project configuration written by
  ``semantica init`` (project id, protocol versions, binding
  manifest location).
- ``semantic/bindings.json`` (or one JSON file per binding under
  ``semantic/bindings/``): the binding manifest.
- ``semantic/sources/<source_id>.txt``: the pinned source text for
  each binding source.
- ``semantic/envelopes/<semantic_id>.json``: the certificate
  envelope from the last verification of each binding, written by
  ``semantica check --changed``.

``check --changed`` uses HASH COMPARISON, not git diff: for each
binding it recomputes the Phase 3 freshness inputs (source text
hash, interpretation hash, declaration fingerprint, toolchain) and
compares them with the inputs pinned in the stored envelope through
``semantica.envelope.check_freshness``. A binding is re-verified
only when an input changed or no envelope exists yet; a fresh
binding is reported as skipped, never silently re-verified and
never silently trusted beyond the hash comparison.

One exception, learned from the Phase 5 conformance run on
Consumer B: an envelope whose state is not a terminal verdict
(``VERIFIED`` or ``REFUTED``) NEVER counts as fresh. A stored
``INSUFFICIENT``, ``UNSUPPORTED``, or operational-failure result
usually means the verification never really ran (for example the
consumer build failed); skipping it on the next run would freeze
that failure in place even after the cause is fixed. Such a
binding is always re-verified, with ``non_verified_envelope``
named among the changed inputs. Here the
declaration fingerprint is the SHA-256 of the Lean module file
that declares the binding's declaration: a conservative
project-level fingerprint (any edit to that module invalidates).

Verification itself goes through the trusted routes: route B and C
bindings are checked by :mod:`semantica.leanproof` in the consumer
workspace; route A bindings are reported UNSUPPORTED by this
workflow (the workspace bridge route stays available through the
SDK), never approximated.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .api import DIMENSIONS, SDK_PROTOCOL_VERSION
from .binding import BINDING_PROTOCOL, load_bindings
from .envelope import build_envelope, check_freshness
from .extensions import PROTOCOL_VERSION as EXTENSION_PROTOCOL
from .kernel import sha256_text
from .workspace import load_toolchain_matrix, tested_consumer_toolchains

PROJECT_CONFIG = "semantica.toml"


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


def module_file(root: Path, lean_module: str) -> Path:
    return root / (lean_module.replace(".", "/") + ".lean")


def source_text_for(root: Path, binding) -> str | None:
    """The pinned source text for a binding: the concatenation of
    semantic/sources/<source_id>.txt for its declared sources, in
    declared order. None when any source file is absent."""
    parts = []
    for source in binding.sources:
        path = root / "semantic" / "sources" / (source["source_id"] + ".txt")
        if not path.exists():
            return None
        parts.append(path.read_text(encoding="utf-8"))
    return "\n".join(parts)


def current_freshness_inputs(root: Path, binding) -> dict:
    """The Phase 3 freshness inputs for a binding, recomputed from
    the project as it stands now (hash comparison inputs)."""
    root = Path(root)
    source_text = source_text_for(root, binding)
    decl_file = module_file(root, binding.lean_module)
    toolchain_file = root / "lean-toolchain"
    return {
        "source_sha256": sha256_text(source_text)
        if source_text is not None else None,
        "interpretation_sha256": sha256_text(
            binding.reference_representation
            if isinstance(binding.reference_representation, str)
            else _canonical(binding.reference_representation))
        if binding.reference_representation is not None else None,
        "declaration_fingerprint": hashlib.sha256(
            decl_file.read_bytes()).hexdigest()
        if decl_file.exists() else None,
        "toolchain": toolchain_file.read_text(encoding="utf-8").strip()
        if toolchain_file.exists() else None,
    }


def find_binding_files(root: Path) -> list:
    """Binding manifest files, in deterministic order:
    semantic/bindings.json, then semantic/bindings/*.json, then a
    top-level bindings.json."""
    root = Path(root)
    files = []
    single = root / "semantic" / "bindings.json"
    if single.exists():
        files.append(single)
    folder = root / "semantic" / "bindings"
    if folder.is_dir():
        files.extend(sorted(folder.glob("*.json")))
    top = root / "bindings.json"
    if top.exists():
        files.append(top)
    return files


def discover_bindings(root: Path) -> list:
    bindings = []
    for path in find_binding_files(root):
        bindings.extend(load_bindings(path))
    return bindings


_DECL_RE = re.compile(
    r"^(?:def|theorem|inductive|structure|abbrev)\s+([A-Za-z_][\w.]*)")
_NS_RE = re.compile(r"^namespace\s+([A-Za-z_][\w.]*)")
_END_RE = re.compile(r"^end\s+([A-Za-z_][\w.]*)")


def discover_declarations(root: Path) -> list:
    """Declarations declared in the project's own Lean sources, by a
    plain scan of def/theorem/inductive/structure lines with
    namespace tracking. Discovery only: a name listed here is not
    evidence about its meaning."""
    root = Path(root)
    found = []
    for path in sorted(root.rglob("*.lean")):
        if ".lake" in path.parts:
            continue
        namespaces: list = []
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            m = _NS_RE.match(stripped)
            if m:
                namespaces.append(m.group(1))
                continue
            m = _END_RE.match(stripped)
            if m and namespaces and namespaces[-1] == m.group(1):
                namespaces.pop()
                continue
            m = _DECL_RE.match(stripped)
            if m:
                name = m.group(1)
                if namespaces and not name.startswith(
                        ".".join(namespaces) + "."):
                    name = ".".join(namespaces) + "." + name
                found.append({
                    "name": name,
                    "file": str(path.relative_to(root)),
                })
    return found


def discover(root) -> dict:
    root = Path(root)
    bindings = discover_bindings(root)
    return {
        "project_root": str(root),
        "bindings": [
            {"semantic_id": b.semantic_id, "declaration": b.declaration,
             "lean_module": b.lean_module, "route": b.route}
            for b in bindings],
        "declarations": discover_declarations(root),
    }


def read_project_config(root: Path) -> dict | None:
    path = Path(root) / PROJECT_CONFIG
    if not path.exists():
        return None
    try:
        import tomllib
    except ImportError:  # Python 3.10 fallback: no TOML parser
        return {"unparsed": path.read_text(encoding="utf-8")}
    with path.open("rb") as fh:
        return tomllib.load(fh)


def doctor(root) -> dict:
    """Health report for a project: toolchain, Lake configuration,
    SDK and protocol versions, and every mismatch named explicitly.
    ``healthy`` is True only when no mismatch was found."""
    root = Path(root)
    problems: list = []
    toolchain = None
    toolchain_file = root / "lean-toolchain"
    if toolchain_file.exists():
        toolchain = toolchain_file.read_text(encoding="utf-8").strip()
    else:
        problems.append("no lean-toolchain file in the project")
    lakefile = None
    for name in ("lakefile.lean", "lakefile.toml"):
        if (root / name).exists():
            lakefile = name
            break
    if lakefile is None:
        problems.append("no Lake configuration (lakefile.lean or "
                        "lakefile.toml) in the project")
    tested = tested_consumer_toolchains()
    toolchain_tested = toolchain in tested
    if toolchain is not None and not toolchain_tested:
        problems.append(
            f"toolchain mismatch: project pins {toolchain!r}, which "
            f"has no tested row in the compatibility matrix; tested "
            f"consumer toolchains: {tested}")
    config = read_project_config(root)
    config_protocols = {}
    if config is None:
        problems.append(f"no {PROJECT_CONFIG}: run `semantica init` "
                        "in the project first")
    else:
        declared = (config.get("protocols") or {})
        config_protocols = {
            "sdk": declared.get("sdk"),
            "extension": declared.get("extension"),
            "binding": declared.get("binding"),
        }
        expected = {"sdk": SDK_PROTOCOL_VERSION,
                    "extension": EXTENSION_PROTOCOL,
                    "binding": BINDING_PROTOCOL}
        for name, want in expected.items():
            got = config_protocols.get(name)
            if got is not None and got != want:
                problems.append(
                    f"protocol mismatch: semantica.toml declares "
                    f"{name} protocol {got!r}, this Semantica speaks "
                    f"{want!r}")
    return {
        "project_root": str(root),
        "healthy": not problems,
        "problems": problems,
        "toolchain": toolchain,
        "toolchain_tested": toolchain_tested,
        "tested_consumer_toolchains": tested,
        "lakefile": lakefile,
        "sdk_protocol_version": SDK_PROTOCOL_VERSION,
        "extension_protocol_version": EXTENSION_PROTOCOL,
        "binding_protocol_version": BINDING_PROTOCOL,
        "toolchain_matrix_schema": load_toolchain_matrix().get("schema"),
        "config_protocols": config_protocols,
        "bindings_found": len(discover_bindings(root)),
    }


def verify_binding(root: Path, binding) -> dict:
    """Run the trusted route for one binding and store its envelope.
    Returns a per-binding outcome dict."""
    root = Path(root)
    if binding.route == "B":
        from .leanproof import verify_route_b
        checked = verify_route_b(root, binding)
    elif binding.route == "C":
        from .leanproof import verify_route_c
        checked = verify_route_c(root, binding)
    else:
        return {"semantic_id": binding.semantic_id,
                "state": "UNSUPPORTED",
                "action": "verified",
                "reasons": ["route A is not run by the project "
                            "workflow; use the SDK workspace route"],
                "envelope": None}
    result = checked.to_verification_result()
    current = current_freshness_inputs(root, binding)
    envelope = build_envelope(
        result, binding_id=binding.semantic_id,
        declaration=binding.declaration, module=binding.lean_module,
        toolchain=current["toolchain"], scope=binding.expected_scope,
        assumptions=binding.assumptions,
        source_text=source_text_for(root, binding),
        interpretation_repr=binding.reference_representation,
        declaration_fingerprint=current["declaration_fingerprint"])
    out = root / "semantic" / "envelopes" / (binding.semantic_id + ".json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(envelope, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    return {"semantic_id": binding.semantic_id, "state": checked.state,
            "action": "verified", "reasons": list(checked.reasons),
            "proof_identity": checked.proof_identity,
            "envelope": str(out.relative_to(root))}


# States that settle a binding. Only an envelope in one of these
# states may be skipped as fresh; every other stored state
# (INSUFFICIENT, UNSUPPORTED, AMBIGUOUS, INCONSISTENT, an
# operational failure, a missing state) is re-verified.
TERMINAL_STATES = ("VERIFIED", "REFUTED")


def check_changed(root) -> dict:
    """Verify only bindings whose freshness inputs changed (hash
    comparison against the stored envelope; see module docstring).
    A stored envelope in a non-terminal state never counts as
    fresh, whatever its freshness inputs say."""
    root = Path(root)
    outcomes = []
    for binding in discover_bindings(root):
        env_path = root / "semantic" / "envelopes" / \
            (binding.semantic_id + ".json")
        if env_path.exists():
            envelope = json.loads(env_path.read_text(encoding="utf-8"))
            freshness = check_freshness(
                envelope, current_freshness_inputs(root, binding))
            if envelope.get("state") not in TERMINAL_STATES:
                changed = list(freshness["changed"]) + \
                    ["non_verified_envelope"]
                outcome = verify_binding(root, binding)
                outcome["changed"] = changed
                outcome["reasons"] = list(outcome.get("reasons") or []) + \
                    [f"stored envelope state "
                     f"{envelope.get('state')!r} is not a terminal "
                     f"verdict; non-verified envelopes never count "
                     f"as fresh, so the binding was re-verified"]
                outcomes.append(outcome)
                continue
            if freshness["status"] == "fresh":
                outcomes.append({
                    "semantic_id": binding.semantic_id,
                    "state": envelope.get("state"),
                    "action": "skipped_fresh",
                    "changed": [],
                    "reasons": ["freshness inputs unchanged since "
                                "the stored envelope was issued"]})
                continue
            changed = freshness["changed"]
        else:
            changed = ["no_stored_envelope"]
        outcome = verify_binding(root, binding)
        outcome["changed"] = changed
        outcomes.append(outcome)
    return {"project_root": str(root), "method": "hash comparison "
            "against stored envelope freshness inputs (not git diff)",
            "bindings": outcomes}


def report(root) -> dict:
    """Per-binding report: state plus all 13 dimensions, from the
    stored envelope when one exists, else every dimension
    not_checked with state not_checked."""
    root = Path(root)
    entries = []
    for binding in discover_bindings(root):
        env_path = root / "semantic" / "envelopes" / \
            (binding.semantic_id + ".json")
        if env_path.exists():
            envelope = json.loads(env_path.read_text(encoding="utf-8"))
            dims = envelope.get("dimensions") or {}
            freshness = check_freshness(
                envelope, current_freshness_inputs(root, binding))
            entries.append({
                "semantic_id": binding.semantic_id,
                "declaration": binding.declaration,
                "route": binding.route,
                "state": envelope.get("state"),
                "freshness": freshness,
                "dimensions": {
                    name: dims.get(name, {"name": name,
                                          "status": "not_checked",
                                          "detail": ""})
                    for name in DIMENSIONS},
                "envelope": str(env_path.relative_to(root))})
        else:
            entries.append({
                "semantic_id": binding.semantic_id,
                "declaration": binding.declaration,
                "route": binding.route,
                "state": "not_checked",
                "freshness": {"status": "stale",
                              "changed": ["no_stored_envelope"]},
                "dimensions": {
                    name: {"name": name, "status": "not_checked",
                           "detail": "no verification has been run"}
                    for name in DIMENSIONS},
                "envelope": None})
    return {"project_root": str(root), "bindings": entries}


def init_project(root, project_id: str = "my-project") -> dict:
    """Write semantica.toml and the semantic/ skeleton. Existing
    files are never overwritten; they are reported as skipped."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    created, skipped = [], []

    def write(rel: str, content: str):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            skipped.append(rel)
            return
        path.write_text(content, encoding="utf-8")
        created.append(rel)

    write(PROJECT_CONFIG,
          "# Semantica project configuration. Written by `semantica init`.\n"
          "[project]\n"
          f'id = "{project_id}"\n\n'
          "[protocols]\n"
          f'sdk = "{SDK_PROTOCOL_VERSION}"\n'
          f'extension = "{EXTENSION_PROTOCOL}"\n'
          f'binding = "{BINDING_PROTOCOL}"\n\n'
          "[bindings]\n"
          'manifest = "semantic/bindings.json"\n'
          'envelopes = "semantic/envelopes"\n')
    write("semantic/bindings.json", "[]\n")
    write("semantic/bindings/.gitkeep", "")
    write("semantic/sources/.gitkeep", "")
    write("semantic/envelopes/.gitkeep", "")
    write("semantic/README.md",
          "# Semantic verification\n\n"
          "- `bindings.json`: binding manifest (semantica-binding/1).\n"
          "- `bindings/`: optional one-file-per-binding manifests.\n"
          "- `sources/<source_id>.txt`: pinned source text per binding.\n"
          "- `envelopes/`: certificate envelopes written by "
          "`semantica check --changed`.\n\n"
          "Commands: `semantica doctor`, `semantica discover`,\n"
          "`semantica check --changed`, `semantica report`.\n")
    return {"project_root": str(root), "created": created,
            "skipped": skipped}


__all__ = [
    "PROJECT_CONFIG", "TERMINAL_STATES", "current_freshness_inputs",
    "discover",
    "discover_bindings", "discover_declarations", "doctor",
    "check_changed", "report", "init_project", "verify_binding",
    "source_text_for",
]
