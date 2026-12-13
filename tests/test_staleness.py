"""Phase 3: incremental staleness.

check_freshness is a pure function over an envelope and the current
input hashes. It reports fresh or stale and names each changed
input. Changing the source hash, the declaration fingerprint, or
the toolchain makes the envelope stale; inputs that did not change
(including unrelated inputs) leave it fresh.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from semantica.api import SemanticProject  # noqa: E402
from semantica.envelope import check_freshness  # noqa: E402
from semantica.kernel import sha256_text  # noqa: E402

SOURCE = "A person must be at least 18 years old."
TOOLCHAIN = "leanprover/lean4:v4.36.0"


def make_envelope(tmp_path):
    project = SemanticProject.open(tmp_path)
    result = project.verify(SOURCE, "must(age ≥ 18)")
    envelope = project.export_envelope(
        result, toolchain=TOOLCHAIN, source_text=SOURCE,
        interpretation_repr="age >= 18",
        declaration_fingerprint="a" * 64)
    return project, envelope


def test_change_source_hash_is_stale_and_named(tmp_path):
    _, envelope = make_envelope(tmp_path)
    out = check_freshness(envelope, {
        "source_sha256": sha256_text("changed source")})
    assert out == {"status": "stale", "changed": ["source_sha256"]}


def test_change_declaration_hash_is_stale_and_named(tmp_path):
    _, envelope = make_envelope(tmp_path)
    out = check_freshness(envelope, {
        "declaration_fingerprint": "b" * 64})
    assert out == {"status": "stale",
                   "changed": ["declaration_fingerprint"]}


def test_change_toolchain_is_stale_and_named(tmp_path):
    _, envelope = make_envelope(tmp_path)
    out = check_freshness(envelope, {
        "toolchain": "leanprover/lean4:v4.23.0"})
    assert out == {"status": "stale", "changed": ["toolchain"]}


def test_change_interpretation_hash_is_stale_and_named(tmp_path):
    _, envelope = make_envelope(tmp_path)
    out = check_freshness(envelope, {
        "interpretation_sha256": sha256_text("age >= 21")})
    assert out == {"status": "stale",
                   "changed": ["interpretation_sha256"]}


def test_unchanged_inputs_stay_fresh(tmp_path):
    project, envelope = make_envelope(tmp_path)
    current = {
        "source_sha256": sha256_text(SOURCE),
        "interpretation_sha256": sha256_text("age >= 18"),
        "declaration_fingerprint": "a" * 64,
        "toolchain": TOOLCHAIN,
        "unrelated_input": "something else entirely",
    }
    out = project.check_envelope_freshness(envelope, current)
    assert out == {"status": "fresh", "changed": []}


def test_multiple_changes_all_named(tmp_path):
    _, envelope = make_envelope(tmp_path)
    out = check_freshness(envelope, {
        "source_sha256": "0" * 64, "toolchain": "leanprover/lean4:v9"})
    assert out["status"] == "stale"
    assert out["changed"] == ["source_sha256", "toolchain"]


def test_no_current_inputs_is_fresh(tmp_path):
    _, envelope = make_envelope(tmp_path)
    assert check_freshness(envelope, {}) == \
        {"status": "fresh", "changed": []}
