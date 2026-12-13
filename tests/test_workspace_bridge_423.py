"""Toolchain route v4.23.0: the workspace bridge on a consumer
project pinned to Lean v4.23.0 (Lean Canadian Law's toolchain).

The exporter source is toolchain-portable: it carries its own
exact rational type (QRat) instead of Lean's core Rat, which
v4.23.0 does not provide for this use. The bridge builds a
per-toolchain exporter variant, because olean files are
toolchain-specific and a v4.36.0 exporter cannot read v4.23.0
modules.

End-to-end expectations on the v4.23.0 fixture
(tests/fixtures/consumer_project_423, same two-module shape as
the v4.36.0 fixture):

- Consumer.Rules.eligible verifies VERIFIED through the SDK.
- The wrong interpretation age > 18 is REFUTED, counterexample
  age 18.
- Consumer.Rules.anyAge (unbounded quantifier) returns an
  explicit unsupported status, never a verdict.
- A missing declaration is an operational error, never REFUTED.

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

FIXTURE = ROOT / "tests" / "fixtures" / "consumer_project_423"
SOURCE = "A person must be at least 18 years old."

pytestmark = pytest.mark.skipif(
    not (Path.home() / ".elan" / "bin" / "lake").exists(),
    reason="no elan/lake toolchain available")


@pytest.fixture(scope="module")
def resolved():
    return resolve_declaration(FIXTURE, "Consumer.Rules",
                               "Consumer.Rules.eligible")


def test_fixture_pins_v423():
    assert (FIXTURE / "lean-toolchain").read_text().strip() == \
        "leanprover/lean4:v4.23.0"


def test_declaration_resolved_in_v423_workspace(resolved):
    assert resolved.status == "ok", resolved.reason
    assert resolved.toolchain == "leanprover/lean4:v4.23.0"
    assert resolved.lean_version == "4.23.0"
    assert resolved.sir == {"kind": "compare", "var": "age",
                            "op": ">=", "value": 18}
    assert resolved.params == [{"name": "age", "kind": "nat"}]
    assert resolved.declaration_fingerprint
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


def test_outside_fragment_is_explicit_unsupported():
    result = resolve_declaration(FIXTURE, "Consumer.Rules",
                                 "Consumer.Rules.anyAge")
    assert result.status == "unsupported"
    assert result.sir is None


def test_missing_declaration_is_operational_error_not_refuted():
    result = resolve_declaration(FIXTURE, "Consumer.Rules",
                                 "Consumer.Rules.doesNotExist")
    assert result.status == "operational_error"
    assert result.sir is None
