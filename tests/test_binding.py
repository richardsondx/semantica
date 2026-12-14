"""Binding protocol tests (Phase 2, Unit 3): one valid manifest,
two invalid manifests, schema/validator agreement, registry use."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.api import SemanticProject
from semantica.binding import (
    BINDING_PROTOCOL, REQUIRED_FIELDS, BindingError, binding_from_json,
    load_bindings, schema_path, validate_binding,
)

VALID = {
    "protocol": "semantica-binding/1",
    "semantic_id": "eligibility.minimum-age",
    "project_id": "example-project",
    "project_revision": "abc123",
    "lean_module": "Example.Rules",
    "declaration": "Example.Rules.eligible",
    "sources": [{"source_id": "eligibility-act:s18", "revision": "2024-01",
                 "sha256": "a" * 64, "language": "en"}],
    "interpretation_bundle_id": "bundle-eligibility-1",
    "reference_representation": "age ≥ 18",
    "variable_mapping": {"age in years": "age"},
    "domain": {"age": {"type": "int", "unit": "years"}},
    "assumptions": [],
    "adapter_id": None,
    "route": "A",
    "dependencies": [],
    "expected_scope": "minimum-age condition only",
}

INVALID_MISSING_AND_BAD_ROUTE = {
    # no semantic_id, no declaration; route is not A/B/C
    "project_id": "example-project",
    "project_revision": "abc123",
    "lean_module": "Example.Rules",
    "sources": [{"source_id": "s", "revision": "1"}],
    "interpretation_bundle_id": "b",
    "route": "Z",
    "expected_scope": "everything",
}

INVALID_ROUTE_B_WITHOUT_ADAPTER = dict(VALID, route="B", adapter_id=None)


def test_valid_manifest_loads():
    assert validate_binding(VALID) == []
    binding = binding_from_json(VALID)
    assert binding.semantic_id == "eligibility.minimum-age"
    assert binding.declaration == "Example.Rules.eligible"
    assert binding.route == "A"
    assert binding.to_json()["protocol"] == BINDING_PROTOCOL


def test_invalid_manifest_missing_fields_and_bad_route():
    problems = validate_binding(INVALID_MISSING_AND_BAD_ROUTE)
    assert any("semantic_id" in p for p in problems)
    assert any("declaration" in p for p in problems)
    assert any("route" in p for p in problems)
    with pytest.raises(BindingError):
        binding_from_json(INVALID_MISSING_AND_BAD_ROUTE)


def test_invalid_manifest_route_b_without_adapter():
    problems = validate_binding(INVALID_ROUTE_B_WITHOUT_ADAPTER)
    assert any("adapter_id" in p for p in problems)
    with pytest.raises(BindingError):
        binding_from_json(INVALID_ROUTE_B_WITHOUT_ADAPTER)


def test_route_c_requires_native_theorem():
    ok = dict(VALID, route="C", native_theorem="Example.Rules.eligible_iff")
    assert validate_binding(ok) == []
    problems = validate_binding(dict(VALID, route="C"))
    assert any("native_theorem" in p for p in problems)


def test_schema_file_agrees_with_validator():
    schema = json.loads(schema_path().read_text(encoding="utf-8"))
    assert set(schema["required"]) == set(REQUIRED_FIELDS)
    assert schema["properties"]["route"]["enum"] == ["A", "B", "C"]


def test_load_bindings_file_and_project_listing(tmp_path):
    manifest = tmp_path / "bindings.json"
    manifest.write_text(json.dumps([VALID]), encoding="utf-8")
    bindings = load_bindings(manifest)
    assert [b.semantic_id for b in bindings] == ["eligibility.minimum-age"]
    project_dir = tmp_path / "proj"
    (project_dir / "semantic").mkdir(parents=True)
    (project_dir / "semantic" / "bindings.json").write_text(
        json.dumps([VALID]), encoding="utf-8")
    project = SemanticProject.open(project_dir)
    listed = project.list_bindings()
    assert [b.declaration for b in listed] == ["Example.Rules.eligible"]


def test_duplicate_semantic_ids_rejected(tmp_path):
    manifest = tmp_path / "bindings.json"
    manifest.write_text(json.dumps([VALID, VALID]), encoding="utf-8")
    with pytest.raises(BindingError):
        load_bindings(manifest)


def test_binding_verify_names_declaration_dimension(tmp_path):
    project = SemanticProject.open(tmp_path)
    binding = binding_from_json(VALID)
    result = project.verify_binding(
        binding, "A person must be at least 18 years old.", "must(age ≥ 18)")
    assert result.state == "VERIFIED"
    assert result.binding_id == "eligibility.minimum-age"
    dim = result.dimension("formal_declaration_identity")
    assert dim.status == "not_checked"
    assert "Example.Rules.eligible" in dim.detail
