"""Declaration binding protocol (Phase 2, Unit 3).

A binding links an existing Lean declaration to an intended semantic
interpretation: stable semantic id, project and revision, Lean module
and fully qualified declaration, source ids and revisions,
interpretation bundle id, variable mapping, domain and assumptions,
adapter id (route B) or native theorem (route C), verification route
(A/B/C), dependencies, and expected scope.

The canonical schema is ``schemas/binding.schema.json`` at the
repository root. This module validates manifests against the same
rules in pure Python (the package has no runtime dependencies, so no
jsonschema import). Registration is metadata, never evidence: a
valid binding certifies nothing about the declaration's meaning.

External manifests are the default registration route, and the only
route for generated projects, which must not need edits to register.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

BINDING_PROTOCOL = "semantica-binding/1"
ROUTES = ("A", "B", "C")

REQUIRED_FIELDS = (
    "protocol",
    "semantic_id", "project_id", "project_revision", "lean_module",
    "declaration", "sources", "interpretation_bundle_id", "route",
    "expected_scope",
)

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class BindingError(ValueError):
    """A binding manifest is invalid. The message names the field."""


@dataclass
class Binding:
    semantic_id: str
    project_id: str
    project_revision: str
    lean_module: str
    declaration: str
    sources: list = field(default_factory=list)  # [{source_id, revision, sha256?, language?}]
    interpretation_bundle_id: str = ""
    reference_representation: object = None
    variable_mapping: dict = field(default_factory=dict)
    domain: dict = field(default_factory=dict)
    assumptions: list = field(default_factory=list)
    adapter_id: str | None = None
    adapter: dict | None = None  # route B adapter declaration (Phase 4)
    native_theorem: str | None = None
    route: str = "A"
    dependencies: list = field(default_factory=list)
    expected_scope: str = ""
    protocol: str = BINDING_PROTOCOL

    def to_json(self) -> dict:
        return {
            "protocol": self.protocol,
            "semantic_id": self.semantic_id,
            "project_id": self.project_id,
            "project_revision": self.project_revision,
            "lean_module": self.lean_module,
            "declaration": self.declaration,
            "sources": self.sources,
            "interpretation_bundle_id": self.interpretation_bundle_id,
            "reference_representation": self.reference_representation,
            "variable_mapping": self.variable_mapping,
            "domain": self.domain,
            "assumptions": self.assumptions,
            "adapter_id": self.adapter_id,
            "adapter": self.adapter,
            "native_theorem": self.native_theorem,
            "route": self.route,
            "dependencies": self.dependencies,
            "expected_scope": self.expected_scope,
        }


_KNOWN_FIELDS = set(REQUIRED_FIELDS) | {
    "protocol", "reference_representation", "variable_mapping",
    "domain", "assumptions", "adapter_id", "adapter", "native_theorem",
    "dependencies",
}

# Route B adapter declaration (Phase 4): what the adapter is, which
# actual declaration it adapts, what it preserves and omits, its
# domain restriction, and the proof theorem the trusted path checks.
ADAPTER_REQUIRED = ("adapter_id", "target_declaration",
                    "preserved_proposition", "proof_theorem", "binder")
ADAPTER_KNOWN = set(ADAPTER_REQUIRED) | {
    "encode_declaration", "preserves", "omits", "restriction"}


def _nonempty_str(data: dict, name: str, problems: list) -> None:
    value = data.get(name)
    if not isinstance(value, str) or not value.strip():
        problems.append(f"{name}: required non-empty string")


def validate_binding(data) -> list:
    """Validate one binding manifest (a dict). Returns a list of
    problems; empty means valid. Mirrors schemas/binding.schema.json."""
    problems: list = []
    if not isinstance(data, dict):
        return ["binding: must be a JSON object"]
    unknown = set(data) - _KNOWN_FIELDS
    if unknown:
        problems.append(f"unknown field(s): {sorted(unknown)}")
    protocol = data.get("protocol", BINDING_PROTOCOL)
    if protocol != BINDING_PROTOCOL:
        problems.append(
            f"protocol: expected {BINDING_PROTOCOL!r}, got {protocol!r}")
    for name in REQUIRED_FIELDS:
        if name not in data:
            problems.append(f"{name}: missing required field")
    for name in ("semantic_id", "project_id", "project_revision",
                 "lean_module", "declaration",
                 "interpretation_bundle_id", "expected_scope"):
        if name in data:
            _nonempty_str(data, name, problems)
    if not isinstance(data.get("domain", {}), dict):
        problems.append("domain: expected an object")
    assumptions = data.get("assumptions", [])
    if not isinstance(assumptions, list) or not all(isinstance(a, str) for a in assumptions):
        problems.append("assumptions: expected an array of strings")
    for key in ("adapter_id", "native_theorem"):
        if data.get(key) is not None and not isinstance(data[key], str):
            problems.append(f"{key}: expected a string")
    reference = data.get("reference_representation")
    if reference is not None and not isinstance(reference, (str, dict)):
        problems.append("reference_representation: expected a string or object")
    sources = data.get("sources")
    if "sources" in data:
        if not isinstance(sources, list) or not sources:
            problems.append("sources: must be a non-empty array")
        else:
            for i, s in enumerate(sources):
                if not isinstance(s, dict):
                    problems.append(f"sources[{i}]: must be an object")
                    continue
                extra = set(s) - {"source_id", "revision", "sha256", "language"}
                if extra:
                    problems.append(f"sources[{i}]: unknown field(s): {sorted(extra)}")
                for name in ("source_id", "revision"):
                    value = s.get(name)
                    if not isinstance(value, str) or not value.strip():
                        problems.append(f"sources[{i}].{name}: required non-empty string")
                if "language" in s and not isinstance(s["language"], str):
                    problems.append(f"sources[{i}].language: expected a string")
                sha = s.get("sha256")
                if sha is not None and not (isinstance(sha, str) and _SHA256.match(sha)):
                    problems.append(f"sources[{i}].sha256: must be 64 lowercase hex chars")
    route = data.get("route")
    if "route" in data and route not in ROUTES:
        problems.append(f"route: must be one of {list(ROUTES)}, got {route!r}")
    if route == "B" and not data.get("adapter_id"):
        problems.append("adapter_id: required for route B (proof-carrying adapter)")
    adapter = data.get("adapter")
    if route == "B" and not adapter:
        problems.append("adapter: required for route B")
    if adapter is not None:
        if not isinstance(adapter, dict):
            problems.append("adapter: must be an object (adapter declaration)")
        else:
            extra = set(adapter) - ADAPTER_KNOWN
            if extra:
                problems.append(f"adapter: unknown field(s): {sorted(extra)}")
            for name in ADAPTER_REQUIRED:
                value = adapter.get(name)
                if not isinstance(value, str) or not value.strip():
                    problems.append(
                        f"adapter.{name}: required non-empty string in "
                        "the adapter declaration")
            for key in ("restriction", "encode_declaration"):
                if adapter.get(key) is not None and not isinstance(adapter[key], str):
                    problems.append(f"adapter.{key}: expected a string")
            for name in ("preserves", "omits"):
                value = adapter.get(name)
                if value is not None and not (
                        isinstance(value, list) and
                        all(isinstance(v, str) for v in value)):
                    problems.append(f"adapter.{name}: must be an array of strings")
            if data.get("adapter_id") and adapter.get("adapter_id") and \
                    adapter["adapter_id"] != data["adapter_id"]:
                problems.append(
                    "adapter.adapter_id: must match the binding's adapter_id")
    if route == "C" and not data.get("native_theorem"):
        problems.append("native_theorem: required for route C (native Lean proof)")
    vm = data.get("variable_mapping")
    if vm is not None and not (
            isinstance(vm, dict) and all(isinstance(v, str) for v in vm.values())):
        problems.append("variable_mapping: must map source concepts to variable name strings")
    deps = data.get("dependencies")
    if deps is not None and not (
            isinstance(deps, list) and all(isinstance(d, str) for d in deps)):
        problems.append("dependencies: must be an array of semantic identifier strings")
    return problems


def binding_from_json(data: dict) -> Binding:
    problems = validate_binding(data)
    if problems:
        raise BindingError("invalid binding: " + "; ".join(problems))
    return Binding(
        semantic_id=data["semantic_id"],
        project_id=data["project_id"],
        project_revision=data["project_revision"],
        lean_module=data["lean_module"],
        declaration=data["declaration"],
        sources=data["sources"],
        interpretation_bundle_id=data["interpretation_bundle_id"],
        reference_representation=data.get("reference_representation"),
        variable_mapping=data.get("variable_mapping") or {},
        domain=data.get("domain") or {},
        assumptions=data.get("assumptions") or [],
        adapter_id=data.get("adapter_id"),
        adapter=data.get("adapter"),
        native_theorem=data.get("native_theorem"),
        route=data["route"],
        dependencies=data.get("dependencies") or [],
        expected_scope=data["expected_scope"],
        protocol=data.get("protocol", BINDING_PROTOCOL),
    )


def load_bindings(path) -> list:
    """Load a binding manifest file: a JSON array of bindings, or a
    single binding object. Duplicate semantic ids are rejected."""
    text = Path(path).read_text(encoding="utf-8")
    data = json.loads(text)
    items = data if isinstance(data, list) else [data]
    bindings = [binding_from_json(item) for item in items]
    seen = set()
    for b in bindings:
        if b.semantic_id in seen:
            raise BindingError(f"duplicate semantic_id in manifest: {b.semantic_id!r}")
        seen.add(b.semantic_id)
    return bindings


def schema_path() -> Path:
    """Location of the canonical JSON Schema in a source checkout."""
    return Path(__file__).with_name("binding.schema.json")


__all__ = [
    "BINDING_PROTOCOL", "ROUTES", "REQUIRED_FIELDS", "ADAPTER_REQUIRED",
    "BindingError",
    "Binding", "validate_binding", "binding_from_json", "load_bindings",
    "schema_path",
]
