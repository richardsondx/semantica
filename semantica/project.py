"""Local project verification. Stored envelopes are evidence, never authority.

Reconstruct a proof from the explicitly trusted workspace before returning
a live verdict. Reporting inspects records without running project code.
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
from pathlib import Path

from .api import DIMENSIONS, SDK_PROTOCOL_VERSION
from .binding import BINDING_PROTOCOL, BindingError, load_bindings
from .envelope import build_envelope, check_freshness, check_integrity
from .extensions import PROTOCOL_VERSION as EXTENSION_PROTOCOL
from .kernel import sha256_text
from .workspace import load_toolchain_matrix, tested_consumer_toolchains

PROJECT_CONFIG = "semantica.toml"


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


def _inside(root, name):
    root = Path(root).resolve()
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise BindingError(f"path outside project: {name}")
    return path


def _read_sources(root: Path, binding) -> list[str] | None:
    """Prefer revision/language snapshots. Legacy single-file IDs must be unique."""
    parts = []
    for source in binding.sources:
        sid = source["source_id"]
        directory = _inside(root, "semantic/sources")
        language = source.get("language") or "und"
        path = _inside(directory, Path(sid) / source["revision"] / (language + ".txt"))
        if not path.is_file():
            if sum(s["source_id"] == sid for s in binding.sources) != 1:
                return None
            path = _inside(directory, sid + ".txt")
        if not path.is_file():
            return None
        raw = path.read_bytes()
        if "sha256" in source and hashlib.sha256(raw).hexdigest() != source["sha256"]:
            return None
        parts.append(raw.decode("utf-8"))
    return parts


def source_text_for(root: Path, binding) -> str | None:
    parts = _read_sources(root, binding)
    return None if parts is None else "\n".join(parts)


def _source_record(root, binding):
    parts = _read_sources(root, binding)
    if not parts or not all(parts):
        return None
    if len(parts) == 1:
        return parts[0]
    return _canonical([[source, sha256_text(text)]
                       for source, text in zip(binding.sources, parts)])


def current_freshness_inputs(root: Path, binding) -> dict:
    """Conservative invalidation, not a substitute for rechecking Lean."""
    from .workspace import workspace_fingerprint
    root = Path(root)
    source = _source_record(root, binding)
    toolchain = root / "lean-toolchain"
    reference = binding.reference_representation
    return {
        "source_sha256": sha256_text(source) if source is not None else None,
        "interpretation_sha256": sha256_text(
            reference if isinstance(reference, str) else _canonical(reference))
            if reference is not None else None,
        "binding_sha256": sha256_text(_canonical(binding.to_json())),
        "declaration_fingerprint": workspace_fingerprint(root),
        "toolchain": toolchain.read_text(encoding="utf-8").strip()
            if toolchain.exists() else None,
    }


def _setting(root, key, default):
    config = read_project_config(root) or {}
    return _inside(root, config.get("bindings", {}).get(key, default))


def _record_path(root, binding):
    folder = _setting(root, "envelopes", "semantic/envelopes")
    return _inside(folder, binding.semantic_id + ".json")


def find_binding_files(root: Path) -> list:
    manifest = _setting(root, "manifest", "semantic/bindings.json")
    files = [manifest] if manifest.is_file() else []
    if manifest == _inside(root, "semantic/bindings.json"):
        files.extend(sorted((root / "semantic/bindings").glob("*.json")))
        if (root / "bindings.json").is_file():
            files.append(root / "bindings.json")
    elif not files:
        raise BindingError(f"configured manifest is missing: {manifest}")
    return files


def discover_bindings(root: Path) -> list:
    bindings = [b for path in find_binding_files(Path(root)) for b in load_bindings(path)]
    if len({b.semantic_id for b in bindings}) != len(bindings):
        raise BindingError("duplicate semantic_id across manifests")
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
    except ImportError:  # Python 3.10
        import tomli as tomllib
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


def _dependencies(binding, trusted):
    """Replay each independently pinned proof. Removing the active URN breaks cycles."""
    from .registry import resolve_dependency
    records = []
    for urn in binding.dependencies:
        pin = (trusted or {}).get(urn)
        if not pin:
            return None
        snapshot, project, expected_id = pin
        remaining = {k: v for k, v in trusted.items() if k != urn}
        result = resolve_dependency(urn, snapshot, trusted_project=project,
                                    trusted_dependencies=remaining)
        if not result["verified"] or result["envelope_id"] != expected_id:
            return None
        records.append(dict(urn=urn, envelope_id=expected_id,
                            statement=result["verified_statement"]))
    return records


def _evaluate(root, binding, trusted_dependencies=None):
    from .leanproof import LeanProofResult, verify_route_b, verify_route_c
    source = _source_record(root, binding)
    checked = LeanProofResult("INSUFFICIENT", binding.route, binding.semantic_id,
                              binding.declaration)
    protocols = (read_project_config(root) or {}).get("protocols", {})
    versions = {"sdk": SDK_PROTOCOL_VERSION, "binding": BINDING_PROTOCOL,
                "extension": EXTENSION_PROTOCOL}
    if any(protocols.get(key, value) != value for key, value in versions.items()):
        checked.state = "UNSUPPORTED"
        checked.reasons.append("incompatible project protocols")
    elif binding.route not in ("B", "C"):
        checked.state = "UNSUPPORTED"
        checked.reasons.append("use the SDK workspace bridge for route A")
    elif not source:
        checked.reasons.append("missing, ambiguous or hash-mismatched source snapshot")
    elif (dependencies := _dependencies(binding, trusted_dependencies)) is None:
        checked.reasons.append("unresolved dependencies: " + ", ".join(binding.dependencies))
    elif binding.assumptions or binding.domain:
        checked.state = "UNSUPPORTED"
        checked.reasons.append("encode restrictions in the Lean statement before verification")
    else:
        run = verify_route_b if binding.route == "B" else verify_route_c
        from dataclasses import replace
        # The theorem must stand on its own. Dependency records cannot
        # introduce Lean assumptions or relax the original proof obligation.
        checked = run(root, replace(binding, dependencies=[]))
        if dependencies:
            checked.reasons.append("Separately replayed supporting statements. "
                                   "Logical dependence is not inferred.")
    current = current_freshness_inputs(root, binding)
    proof = checked.to_json()
    if checked.state == "VERIFIED" and binding.dependencies:
        proof["supporting_proofs"] = dependencies
    return build_envelope(
        checked.to_verification_result(), binding_id=binding.semantic_id,
        declaration=binding.declaration, module=binding.lean_module,
        toolchain=current["toolchain"], scope=checked.expected_statement or "",
        assumptions=binding.assumptions, source_text=source,
        interpretation_repr=binding.reference_representation,
        declaration_fingerprint=current["declaration_fingerprint"],
        workspace_revision=binding.project_revision,
        proof=proof, binding=binding.to_json())


def replay_binding(root, envelope, *, trusted_dependencies=None):
    """Rebuild against local manifest and imports. Only use a trusted Lake root."""
    ok, issues = check_integrity(envelope)
    if not ok:
        return False, issues
    root = Path(root)
    for binding in discover_bindings(root):
        if binding.semantic_id == envelope.get("binding_id"):
            if envelope.get("state") != "VERIFIED":
                return False, ["no verified Lean proof"]
            fresh = _evaluate(root, binding, trusted_dependencies)
            if fresh["state"] != "VERIFIED" or fresh != envelope:
                return False, ["workspace proof or binding differs from envelope"]
            return True, []
    return False, ["binding absent from trusted workspace"]


def verify_binding(root: Path, binding) -> dict:
    root = Path(root)
    envelope = _evaluate(root, binding)
    out = _record_path(root, binding)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=out.parent, encoding="utf-8", delete=False) as tmp:
        json.dump(envelope, tmp, indent=2, ensure_ascii=False)
        tmp.write("\n")
    Path(tmp.name).replace(out)
    return {"semantic_id": binding.semantic_id, "state": envelope["state"],
            "action": "verified" if envelope["state"] == "VERIFIED" else "checked",
            "reasons": envelope["reasons"], "proof_identity": envelope["proof"]["proof_identity"],
            "envelope": str(out.relative_to(root.resolve()))}


def _read(root, binding):
    path = _record_path(root, binding)
    if not path.exists():
        return {}, ["no_stored_envelope"]
    try:
        envelope = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}, ["invalid_envelope"]
    if not check_integrity(envelope)[0] or not isinstance(envelope.get("freshness_inputs"), dict):
        return {}, ["invalid_envelope"]
    changes = check_freshness(envelope, current_freshness_inputs(root, binding))["changed"]
    if envelope.get("state") != "VERIFIED":
        changes.append("non_verified_envelope")
    return envelope, changes


def check_changed(root) -> dict:
    root = Path(root)
    outcomes = []
    for binding in discover_bindings(root):
        _, changes = _read(root, binding)
        outcome = verify_binding(root, binding)
        outcome["changed"] = changes
        outcomes.append(outcome)
    return {"project_root": str(root), "method": "hash comparison and mandatory proof recheck",
            "bindings": outcomes}


def report(root) -> dict:
    """Read historical evidence without executing a consumer's Lake project."""
    root = Path(root)
    entries = []
    for binding in discover_bindings(root):
        envelope, changes = _read(root, binding)
        entries.append({
            "semantic_id": binding.semantic_id, "declaration": binding.declaration,
            "route": binding.route, "state": "not_checked",
            "recorded_state": envelope.get("state"),
            "freshness": {"status": "stale" if changes else "fresh", "changed": changes},
            "dimensions": {name: {"name": name, "status": "not_checked", "detail": ""}
                           for name in DIMENSIONS},
            "recorded_dimensions": envelope.get("dimensions", {}),
            "envelope": str(_record_path(root, binding).relative_to(root.resolve()))
                        if envelope else None})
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
    "PROJECT_CONFIG", "replay_binding", "current_freshness_inputs",
    "discover",
    "discover_bindings", "discover_declarations", "doctor",
    "check_changed", "report", "init_project", "verify_binding",
    "source_text_for",
]
