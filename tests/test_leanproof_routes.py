"""Phase 4, routes B and C: proof-carrying adapters and native
Lean semantic proofs, verified in the fixture consumer workspace.

Route B: the adapter declaration in the fixture binding manifest
names the adapter, what it preserves, what it omits, and its domain
restriction. A correct adapter verifies at its declared scope; an
adapter whose claimed preservation is false is REFUTED; an adapter
about an unrelated wrapper declaration is rejected.

Route C: the verifier constructs the expected theorem statement
from the binding's declared reference and requires the named
theorem to be assignable to it, with only permitted axioms. A real
theorem verifies; a theorem proving True or an unrelated
proposition is rejected; a sorry-based proof is rejected at the
axiom gate.

Skipped when the elan/Lake toolchain is unavailable.
"""
import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from semantica.binding import binding_from_json, load_bindings  # noqa: E402
from semantica.leanproof import (  # noqa: E402
    PERMITTED_AXIOMS, _operational_reason, verify_route_b,
    verify_route_c)

FIXTURE = ROOT / "tests" / "fixtures" / "consumer_project"

pytestmark = pytest.mark.skipif(
    not (Path.home() / ".elan" / "bin" / "lake").exists(),
    reason="no elan/lake toolchain available")


@pytest.fixture(scope="module")
def bindings():
    return load_bindings(FIXTURE / "semantic" / "bindings.json")


@pytest.fixture(scope="module")
def raw_bindings(bindings):
    return [b.to_json() for b in bindings]


def variant(raw, **changes):
    data = copy.deepcopy(raw)
    data.update(changes)
    return binding_from_json(data)


# ---------------------------------------------------------------- route B

@pytest.fixture(scope="module")
def route_b_ok(bindings):
    return verify_route_b(FIXTURE, bindings[0])


def test_fixture_has_custom_inductive_type():
    text = (FIXTURE / "Consumer" / "Residency.lean").read_text()
    assert "inductive ResidencyStatus" in text
    assert "| resident" in text and "| nonResident" in text
    assert "| deemedResident" in text


def test_route_b_adapter_declaration_is_complete(bindings):
    adapter = bindings[0].adapter
    assert adapter["adapter_id"] == "residency-nat-code"
    assert adapter["target_declaration"] == "Consumer.Residency.isResident"
    assert adapter["preserves"] and adapter["omits"]
    assert adapter["restriction"]
    assert adapter["proof_theorem"] == \
        "Consumer.Residency.encode_resident_iff"


def test_route_b_correct_adapter_verifies_at_declared_scope(route_b_ok):
    assert route_b_ok.state == "VERIFIED", route_b_ok.reasons
    assert route_b_ok.scope == \
        "residency classification only, through the Nat-code encoding"
    assert set(route_b_ok.axioms) <= set(PERMITTED_AXIOMS)
    assert route_b_ok.proof_identity and \
        len(route_b_ok.proof_identity) == 64
    # Only the preserved property is certified; omissions are named.
    joined = " ".join(route_b_ok.reasons)
    assert "only the preserved property" in joined
    assert "not certified" in joined


def test_route_b_result_dimensions(route_b_ok):
    result = route_b_ok.to_verification_result()
    dims = result.to_json()["dimensions"]
    assert dims["adapter_or_translation_correctness"]["status"] == "verified"
    assert dims["formal_correspondence"]["status"] == "verified"
    # Dimensions this route does not establish stay not_checked.
    assert dims["independent_review_status"]["status"] == "not_checked"


def test_route_b_false_preservation_is_refuted(raw_bindings):
    bad = copy.deepcopy(raw_bindings[0])
    bad["semantic_id"] = "residency.adapter-false"
    # Claims the code 1 alone marks residency; deemedResident (code 2)
    # is a counterexample to that claim.
    bad["adapter"]["preserved_proposition"] = (
        "(Consumer.Residency.encodeResidency s = 1) "
        "↔ Consumer.Residency.isResident s")
    result = verify_route_b(FIXTURE, binding_from_json(bad))
    assert result.state == "REFUTED", result.reasons
    assert "REFUTED" in result.reasons[0]
    assert "preserved property" in result.reasons[0]


def test_route_b_wrapper_adapter_is_rejected(raw_bindings):
    bad = copy.deepcopy(raw_bindings[0])
    bad["semantic_id"] = "residency.adapter-wrapper"
    bad["adapter"]["target_declaration"] = \
        "Consumer.Residency.wrapperIsResident"
    result = verify_route_b(FIXTURE, binding_from_json(bad))
    assert result.state != "VERIFIED"
    assert any("wrapperIsResident" in r and "rejected" in r
               for r in result.reasons), result.reasons


def test_route_b_missing_adapter_declaration_is_rejected(raw_bindings):
    bad = copy.deepcopy(raw_bindings[0])
    bad["semantic_id"] = "residency.adapter-missing"
    bad["adapter"] = None
    result = verify_route_b(FIXTURE, binding_from_json(bad))
    assert result.state != "VERIFIED"
    assert any("no adapter object" in r for r in result.reasons)


# ---------------------------------------------------------------- route C

@pytest.fixture(scope="module")
def route_c_ok(bindings):
    return verify_route_c(FIXTURE, bindings[1])


def test_route_c_real_theorem_verifies(route_c_ok):
    assert route_c_ok.state == "VERIFIED", route_c_ok.reasons
    assert route_c_ok.theorem == "Consumer.Residency.native_resident_iff"
    assert "isResident s" in route_c_ok.expected_statement
    assert set(route_c_ok.axioms) <= set(PERMITTED_AXIOMS)
    assert route_c_ok.proof_identity


def test_route_c_true_theorem_is_rejected(raw_bindings):
    bad = variant(raw_bindings[1], semantic_id="residency.native-true",
                  native_theorem="Consumer.Residency.proves_true")
    result = verify_route_c(FIXTURE, bad)
    assert result.state != "VERIFIED"
    assert any("does not prove the declared expected statement" in r
               for r in result.reasons), result.reasons


def test_route_c_unrelated_theorem_is_rejected(raw_bindings):
    bad = variant(raw_bindings[1], semantic_id="residency.native-unrel",
                  native_theorem="Consumer.Residency.unrelated_theorem")
    result = verify_route_c(FIXTURE, bad)
    assert result.state != "VERIFIED"
    assert any("does not prove the declared expected statement" in r
               for r in result.reasons), result.reasons


def test_route_c_sorry_proof_is_rejected_at_axiom_gate(raw_bindings):
    bad = variant(raw_bindings[1], semantic_id="residency.native-sorry",
                  native_theorem="Consumer.Residency.sorry_resident_iff")
    result = verify_route_c(FIXTURE, bad)
    assert result.state != "VERIFIED"
    assert "sorryAx" in result.axioms
    assert any("axiom gate" in r and "sorryAx" in r
               for r in result.reasons), result.reasons


# --------------------------------------- operational, never REFUTED
# Regression (Part II protocol gap 1): a binding whose Lean module
# does not exist at all made the checker module's import fail, and
# routes B and C reported REFUTED. A load, import, build, or
# not-found failure is operational, exactly as the workspace bridge
# classifies the identical input. Only a proof mismatch on a
# declaration that was found and elaborated is REFUTED (pinned by
# test_route_b_false_preservation_is_refuted above).

def test_operational_classifier_import_failure():
    out = (".semantica-check-x.lean:1:0: error: object file "
           "'Consumer/DoesNotExist.olean' not found")
    reason = _operational_reason(out, "Consumer.DoesNotExist", "T.thm")
    assert reason is not None and "could not load" in reason
    # The wording the current Lean actually emits for a missing
    # module: the object file "does not exist".
    out2 = ("error: object file '/x/.lake/build/lib/lean/Consumer/"
            "DoesNotExist.olean' of module Consumer.DoesNotExist "
            "does not exist")
    reason2 = _operational_reason(out2, "Consumer.DoesNotExist",
                                  "T.thm")
    assert reason2 is not None and "could not load" in reason2


def test_operational_classifier_genuine_mismatch_is_none():
    out = ("error: type mismatch\n  Consumer.Residency.proves_true "
           "has type True but is expected to have type "
           "∀ (s : Consumer.Residency.ResidencyStatus), True")
    assert _operational_reason(
        out, "Consumer.Residency",
        "Consumer.Residency.proves_true") is None


def test_route_b_missing_module_is_operational(raw_bindings):
    bad = copy.deepcopy(raw_bindings[0])
    bad["semantic_id"] = "residency.adapter-missing-module"
    bad["lean_module"] = "Consumer.DoesNotExist"
    result = verify_route_b(FIXTURE, binding_from_json(bad))
    assert result.state != "REFUTED", result.reasons
    assert result.operational_error, result.reasons
    assert "could not load" in result.operational_error
    assert any("operational error" in r for r in result.reasons)


def test_route_c_missing_module_is_operational(raw_bindings):
    bad = copy.deepcopy(raw_bindings[1])
    bad["semantic_id"] = "residency.native-missing-module"
    bad["lean_module"] = "Consumer.DoesNotExist"
    result = verify_route_c(FIXTURE, binding_from_json(bad))
    assert result.state != "REFUTED", result.reasons
    assert result.operational_error, result.reasons
    assert "could not load" in result.operational_error
    assert any("operational error" in r for r in result.reasons)


def test_route_c_missing_declaration_is_operational(raw_bindings):
    bad = variant(raw_bindings[1],
                  semantic_id="residency.native-missing-decl",
                  native_theorem="Consumer.Residency.noSuchTheorem")
    result = verify_route_c(FIXTURE, bad)
    assert result.state != "REFUTED", result.reasons
    assert result.operational_error, result.reasons
    assert "declaration not found" in result.operational_error
    assert "noSuchTheorem" in result.operational_error


def test_route_c_target_must_mention_actual_declaration(raw_bindings):
    bad = copy.deepcopy(raw_bindings[1])
    bad["semantic_id"] = "residency.native-wrong-target"
    bad["reference_representation"]["target"] = \
        "Consumer.Residency.wrapperIsResident s"
    result = verify_route_c(FIXTURE, binding_from_json(bad))
    assert result.state != "VERIFIED"
    assert any("does not mention" in r for r in result.reasons)
