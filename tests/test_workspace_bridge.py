"""Phase 3, Gap 2: the workspace-aware Lean bridge.

End-to-end on the fixture consumer project under
tests/fixtures/consumer_project: a small Lake project with two
modules (Consumer.Rules imports Consumer.Basic), a custom
namespace, and no Mathlib. The bridge must resolve the declaration
inside that project's own Lake environment (no temp Subject-style
copy), the SDK must verify it, a wrong interpretation must be
REFUTED with a counterexample, and a declaration that does not
exist must be an operational error, never REFUTED.

Skipped when the elan/Lake toolchain is unavailable.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from semantica.api import SemanticProject  # noqa: E402
from semantica.parser import parse_expression  # noqa: E402
from semantica.sir import Expr  # noqa: E402
from semantica.workspace import resolve_declaration  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "consumer_project"
SOURCE = "A person must be at least 18 years old."

pytestmark = pytest.mark.skipif(
    not (Path.home() / ".elan" / "bin" / "lake").exists(),
    reason="no elan/lake toolchain available")


@pytest.fixture(scope="module")
def resolved():
    return resolve_declaration(FIXTURE, "Consumer.Rules",
                               "Consumer.Rules.eligible")


def test_fixture_is_a_real_two_module_lake_project():
    assert (FIXTURE / "lakefile.lean").exists()
    assert (FIXTURE / "Consumer" / "Basic.lean").exists()
    assert (FIXTURE / "Consumer" / "Rules.lean").exists()
    assert "import Consumer.Basic" in \
        (FIXTURE / "Consumer" / "Rules.lean").read_text()


def test_declaration_resolved_inside_consumer_workspace(resolved):
    assert resolved.status == "ok", resolved.reason
    assert resolved.module == "Consumer.Rules"
    assert resolved.declaration == "Consumer.Rules.eligible"
    assert resolved.toolchain == "leanprover/lean4:v4.36.0"
    assert resolved.lakefile == "lakefile.lean"
    assert resolved.lean_version == "4.36.0"
    # The exporter followed the cross-module import and unfolded
    # Consumer.Basic.adult: the SIR is age >= 18.
    assert resolved.sir == {"kind": "compare", "var": "age",
                            "op": ">=", "value": 18}
    assert resolved.params == [{"name": "age", "kind": "nat"}]
    assert resolved.declaration_fingerprint
    assert len(resolved.declaration_fingerprint) == 64
    # Dependency fingerprints cover both consumer modules.
    assert "Consumer/Basic.lean" in resolved.dependency_fingerprints
    assert "Consumer/Rules.lean" in resolved.dependency_fingerprints


def test_supported_declaration_verifies_through_sdk(resolved):
    project = SemanticProject.open(FIXTURE)
    interpretation = project.interpret(SOURCE)
    candidate = Expr.from_json(resolved.sir)
    result = project.verify_expressions(
        interpretation.expr, candidate, interpretation.domain)
    assert result.state == "VERIFIED"


def test_wrong_interpretation_refuted_with_counterexample(resolved):
    project = SemanticProject.open(FIXTURE)
    interpretation = project.interpret(SOURCE)
    candidate = Expr.from_json(resolved.sir)
    wrong = parse_expression("age > 18")
    result = project.verify_expressions(
        wrong, candidate, interpretation.domain)
    assert result.state == "REFUTED"
    assert result.counterexample == {"age": 18}


def test_missing_declaration_is_operational_error_not_refuted():
    result = resolve_declaration(FIXTURE, "Consumer.Rules",
                                 "Consumer.Rules.doesNotExist")
    assert result.status == "operational_error"
    assert "not found" in result.reason
    assert result.sir is None


def test_missing_lakefile_is_operational_error(tmp_path):
    result = resolve_declaration(tmp_path, "Consumer.Rules",
                                 "Consumer.Rules.eligible")
    assert result.status == "operational_error"
    assert "no Lake configuration" in result.reason


def test_unverified_toolchain_fails_explicitly(tmp_path):
    # A v4.32.0 consumer has no tested matrix row: the bridge must
    # say unsupported, never guess or substitute. (v4.23.0 gained a
    # tested row with the QRat exporter port; see
    # tests/test_workspace_bridge_423.py.)
    (tmp_path / "lakefile.lean").write_text(
        "import Lake\nopen Lake DSL\npackage p where\n")
    (tmp_path / "lean-toolchain").write_text(
        "leanprover/lean4:v4.32.0\n")
    result = resolve_declaration(tmp_path, "P", "P.x")
    assert result.status == "unsupported"
    assert "v4.32.0" in result.reason
    assert "v4.36.0" in result.reason
