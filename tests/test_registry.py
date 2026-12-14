"""Phase 5, Gap 11: cross-project semantic dependencies.

URN-style semantic ids, a snapshot resolver with distinct
resolution levels, and the rule that retrieval alone never counts
as verified. A revision change in the snapshot makes a pinned
dependency stale; the newer revision is never substituted.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from semantica.api import SemanticProject  # noqa: E402
from semantica.registry import (  # noqa: E402
    RegistryError, SnapshotResolver, check_dependency_freshness,
    make_urn, parse_urn, resolve_dependency, write_snapshot)

PROJECT = SemanticProject.open(ROOT)
SOURCE = "A person must be at least 18 years old."


def _verified_artifact():
    """An artifact whose envelope replays: built through the
    public SDK from a real trusted-kernel verification."""
    project = PROJECT
    interpretation = project.interpret(SOURCE)
    from semantica.parser import parse_expression
    candidate = parse_expression("age >= 18")
    result = project.verify_expressions(
        interpretation.expr, candidate, interpretation.domain)
    assert result.state == "VERIFIED"
    envelope = project.export_envelope(
        result, binding_id="dose-limit", declaration="Spec.withinLimit",
        module="Spec.Limits", toolchain="leanprover/lean4:v4.36.0",
        scope="dose limit only", source_text=SOURCE,
        interpretation_repr="dose <= 500")
    return {"reference_representation": "dose <= 500 (milligrams)",
            "envelope": envelope, "certificate": result.certificate}


def _snapshot(tmp_path, artifacts, revision="r1"):
    return write_snapshot(tmp_path / "snapshot", project="science-spec",
                          revision=revision, artifacts=artifacts)


def test_urn_round_trip():
    urn = make_urn("science-spec", "dose-limit", "r1")
    assert urn == "urn:semantica:science-spec:dose-limit@r1"
    assert parse_urn(urn) == {"project": "science-spec",
                              "semantic_id": "dose-limit",
                              "revision": "r1"}


@pytest.mark.parametrize("bad", [
    "science-spec:dose-limit@r1", "urn:semantica:science-spec:dose-limit",
    "urn:semantica::dose-limit@r1", "urn:other:science-spec:dose-limit@r1",
    "", None])
def test_malformed_urn_rejected(bad):
    with pytest.raises(RegistryError):
        parse_urn(bad)


def test_unknown_id_is_unresolved(tmp_path):
    _snapshot(tmp_path, [{"semantic_id": "other", "artifact": {}}])
    result = resolve_dependency(
        "urn:semantica:science-spec:dose-limit@r1", tmp_path / "snapshot")
    assert result["level"] == "unresolved"
    assert result["verified"] is False


def test_retrieval_alone_is_not_verified(tmp_path):
    _snapshot(tmp_path, [{"semantic_id": "dose-limit",
                          "artifact": {"note": "text only"}}])
    result = resolve_dependency(
        "urn:semantica:science-spec:dose-limit@r1", tmp_path / "snapshot")
    assert result["level"] == "retrieved"
    assert result["verified"] is False
    assert any("not semantic resolution" in r for r in result["reasons"])


def test_meaning_declared_and_formally_linked_levels(tmp_path):
    _snapshot(tmp_path, [{
        "semantic_id": "dose-limit",
        "artifact": {"reference_representation": "dose <= 500"},
        "lean_module": "Spec.Limits", "declaration": "Spec.withinLimit"}])
    result = resolve_dependency(
        "urn:semantica:science-spec:dose-limit@r1", tmp_path / "snapshot")
    assert result["level"] == "formally_linked"
    assert result["verified"] is False


def test_independently_verified_requires_replaying_envelope(tmp_path):
    _snapshot(tmp_path, [{
        "semantic_id": "dose-limit", "artifact": _verified_artifact(),
        "lean_module": "Spec.Limits", "declaration": "Spec.withinLimit"}])
    result = resolve_dependency(
        "urn:semantica:science-spec:dose-limit@r1", tmp_path / "snapshot")
    assert result["level"] == "independently_verified"
    assert result["verified"] is True


def test_tampered_artifact_hash_is_unresolved(tmp_path):
    _snapshot(tmp_path, [{"semantic_id": "dose-limit",
                          "artifact": {"reference_representation": "x"}}])
    artifact = tmp_path / "snapshot" / "dose-limit.json"
    artifact.write_text(artifact.read_text() + " ")
    result = resolve_dependency(
        "urn:semantica:science-spec:dose-limit@r1", tmp_path / "snapshot")
    assert result["level"] == "unresolved"
    assert result["verified"] is False


def test_revision_change_makes_dependency_stale(tmp_path):
    _snapshot(tmp_path, [{"semantic_id": "dose-limit",
                          "artifact": {"reference_representation": "x"}}],
              revision="r2")
    urn = "urn:semantica:science-spec:dose-limit@r1"
    result = resolve_dependency(urn, tmp_path / "snapshot")
    assert result["stale"] is True
    assert result["level"] == "unresolved"
    assert result["verified"] is False
    freshness = check_dependency_freshness(urn, tmp_path / "snapshot")
    assert freshness["status"] == "stale"
    assert freshness["changed"] == ["snapshot_revision"]


def test_snapshot_resolver_matches_extensions_protocol(tmp_path):
    _snapshot(tmp_path, [{"semantic_id": "dose-limit",
                          "artifact": {"reference_representation": "x"}}])
    resolver = SnapshotResolver(tmp_path / "snapshot")
    result = resolver.resolve("urn:semantica:science-spec:dose-limit@r1")
    assert result["level"] == "meaning_declared"
