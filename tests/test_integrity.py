import json
from pathlib import Path

import pytest

from benchmark_sclb import run_sclb
from semantica.certificate import build_certificate, verify_certificate
from semantica.compositional import interpret_source_compositional
from semantica.parser import parse_model_text
from semantica.priority import check_linked_exception
from semantica.sir import SIRerror


def test_uncompiled_arithmetic_refused():
    with pytest.raises(SIRerror):
        parse_model_text("def test (age : Nat) : Prop := age - 18 ≥ 0")


def test_attack_metrics_and_exit_code(monkeypatch, tmp_path):
    import shutil
    shutil.copytree(run_sclb.HERE / "cases", tmp_path / "cases")
    shutil.copy(run_sclb.HERE / "manifest.json", tmp_path)
    monkeypatch.setattr(run_sclb, "HERE", tmp_path)
    monkeypatch.setattr(run_sclb, "verify_certificate", lambda cert: (True, []))
    assert run_sclb.main() != 0
    assert "Invalid certificate acceptance: 15 of 15" in (tmp_path / "RESULTS.md").read_text()


def test_unresolved_exception_cannot_certify_local_rule():
    data = Path(__file__).parents[1] / "benchmark100/provisions100.json"
    case = next(p for p in json.loads(data.read_text())["provisions"]
                if p["id"] == "cc-s320.14")
    source = case["text_en"]
    local = case["faithful_model"]
    cert = build_certificate(source, interpret_source_compositional(source),
                             parse_model_text(local), local)
    assert cert["result"]["state"] == "INSUFFICIENT"
    assert verify_certificate(cert)[0]
    # Declared paraphrase for this test, not a historical audit.
    target = "Post-operation consumption, no reasonable expectation of sampling, and consistent concentration evidence."
    guard = "post_consumption ∧ unexpected_sampling ∧ consistent_evidence"
    args = source, "subsection (5)", target, guard
    assert check_linked_exception(*args, local).state == "REFUTED"
    assert check_linked_exception(*args, f"({local}) ∧ ¬({guard})").state == "VERIFIED"
    assert check_linked_exception(source, "section 9", target, guard, local).state == "INSUFFICIENT"


def test_partial_or_unpinned_blind_split_rejected():
    import hashlib
    from benchmark_sclb.blind import evaluate
    manifest = (run_sclb.HERE / "manifest.json").read_bytes()
    pack = json.dumps({"manifest_sha256": hashlib.sha256(manifest).hexdigest(),
                       "cases": []}).encode()
    with pytest.raises(ValueError, match="digest"):
        evaluate(pack, "untrusted", "val")
    with pytest.raises(ValueError, match="missing"):
        evaluate(pack, hashlib.sha256(pack).hexdigest(), "holdout")


def test_g5_preserves_every_boundary_and_refuses_residuals():
    from semantica.grounding import interpret_source, UnsupportedSource
    text = "The applicant must be at least eighteen but under sixty-five years of age."
    i = interpret_source(text)
    assert i.modality == "obligation"
    assert [i.expr.evaluate({"age": a}) for a in (17, 18, 64, 65)] == [False, True, True, False]
    for extra in (" unless exempt.", " and a citizen.", " as of next January."):
        with pytest.raises(UnsupportedSource):
            interpret_source(text[:-1] + extra)


def test_pilot_distinguishes_certificates_and_kernel_verdicts():
    from benchmark_sclb.pilot_metrics import metrics
    report = metrics()
    assert report["formal_checks"]["issued_verified_certificates"] == 2
    assert report["ai_plus_semantica"]["abstentions"] == 2


def test_opaque_fallback_is_not_semantic_evidence():
    from semantica.sir import Expr
    from semantica.grounding import UnsupportedSource
    with pytest.raises(UnsupportedSource):
        interpret_source_compositional("The governing principle must be fairness in all dealings.")
    source = "The governing principle is fairness in all dealings."
    i = interpret_source_compositional(source)
    candidate = Expr.modal(i.modality, i.expr) if i.modality else i.expr
    cert = build_certificate(source, i, candidate, str(candidate))
    assert cert["result"]["state"] == "INSUFFICIENT"
    assert verify_certificate(cert)[0]
