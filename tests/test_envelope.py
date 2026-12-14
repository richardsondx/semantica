"""Phase 3: unified certificate envelope, replay, and staleness.

The envelope (semantica-certificate-envelope/2) references the
existing certificate by hash and adds binding id, declaration
identity, toolchain, assumptions, scope, the 13 dimensions, and
freshness inputs. Replay must fail on a tampered hash and report
stale on a changed source. The freshness function is pure: it
names the changed input, and an unchanged input stays fresh.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.api import DIMENSIONS, SemanticProject  # noqa: E402
from semantica.envelope import (  # noqa: E402
    ENVELOPE_SCHEMA, build_envelope, replay_envelope)
from semantica.kernel import sha256_text  # noqa: E402

SOURCE = "A person must be at least 18 years old."
TOOLCHAIN = "leanprover/lean4:v4.36.0"


def make_envelope(tmp_path):
    project = SemanticProject.open(tmp_path)
    result = project.verify(SOURCE, "must(age ≥ 18)")
    assert result.state == "VERIFIED"
    assert result.certificate is not None
    envelope = project.export_envelope(
        result, binding_id="eligibility.minimum-age",
        declaration="Consumer.Rules.eligible", module="Consumer.Rules",
        toolchain=TOOLCHAIN, scope="age threshold only",
        assumptions=["age is whole years"],
        source_text=SOURCE, interpretation_repr="age >= 18",
        declaration_fingerprint="a" * 64,
        workspace_revision="deadbeef")
    return project, result, envelope


def test_envelope_shape(tmp_path):
    _, _, envelope = make_envelope(tmp_path)
    assert envelope["schema"] == ENVELOPE_SCHEMA
    assert envelope["state"] == "VERIFIED"
    assert envelope["binding_id"] == "eligibility.minimum-age"
    assert envelope["declaration"] == "Consumer.Rules.eligible"
    assert envelope["toolchain"] == TOOLCHAIN
    assert envelope["scope"] == "age threshold only"
    assert envelope["assumptions"] == ["age is whole years"]
    assert envelope["certificate_hash"]
    assert len(envelope["certificate_hash"]) == 64
    assert envelope["certificate_id"]
    # All 13 dimensions ride in the envelope, separately.
    assert set(envelope["dimensions"]) == set(DIMENSIONS)
    fresh = envelope["freshness_inputs"]
    assert fresh["source_sha256"] == sha256_text(SOURCE)
    assert fresh["interpretation_sha256"] == sha256_text("age >= 18")
    assert fresh["declaration_fingerprint"] == "a" * 64
    assert fresh["toolchain"] == TOOLCHAIN
    assert len(envelope["envelope_id"]) == 64


def test_replay_ok_with_real_certificate(tmp_path):
    project, result, envelope = make_envelope(tmp_path)
    ok, problems = project.replay_envelope(
        envelope, certificate=result.certificate, source_text=SOURCE)
    assert not ok  # text evidence cannot certify the extra Lean scope
    plain = project.export_envelope(result, source_text=SOURCE)
    assert project.replay_envelope(plain, certificate=result.certificate,
                                   source_text=SOURCE) == (True, [])


def test_replay_fails_on_tampered_envelope_hash(tmp_path):
    _, _, envelope = make_envelope(tmp_path)
    envelope["scope"] = "the whole statute, trust me"
    ok, problems = replay_envelope(envelope)
    assert not ok
    assert any("tampered" in p for p in problems)


def test_replay_fails_on_tampered_certificate(tmp_path):
    _, result, envelope = make_envelope(tmp_path)
    cert = dict(result.certificate)
    cert["candidate_source"] = "age >= 21"
    ok, problems = replay_envelope(envelope, certificate=cert)
    assert not ok
    assert any("certificate hash" in p for p in problems)


def test_replay_reports_stale_on_changed_source(tmp_path):
    _, _, envelope = make_envelope(tmp_path)
    ok, problems = replay_envelope(
        envelope, source_text="A person must be at least 21 years old.")
    assert not ok
    assert any("source" in p and "stale" in p for p in problems)


def test_build_envelope_without_certificate(tmp_path):
    project = SemanticProject.open(tmp_path)
    from semantica.sir import int_domain, Expr
    result = project.verify_expressions(
        Expr.compare("age", ">=", 18), Expr.compare("age", ">=", 18),
        int_domain("age", 0, 130))
    envelope = build_envelope(result, toolchain=TOOLCHAIN)
    assert envelope["certificate_hash"] is None
    ok, problems = replay_envelope(envelope)
    assert not ok
    assert "missing certificate" in problems[0]
    from semantica.envelope import check_integrity
    assert check_integrity(envelope) == (True, [])
