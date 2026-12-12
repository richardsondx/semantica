"""Real Lean 4 integration tests (skipped when no lean binary).

Each case is a real .lean file, type-checked by the real Lean
kernel through tools/lean_bridge.py. The point is the split verdict:
Lean accepts every file below; Semantica's verdict on the meaning
differs per file.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import lean_bridge  # noqa: E402

pytestmark = pytest.mark.skipif(
    lean_bridge.lean_binary() is None, reason="no lean binary available")

SOURCE = "A person must be at least 18 years old."


def run(tmp_path, body, symbol="eligible"):
    f = tmp_path / "model.lean"
    f.write_text(f"def {symbol} (age : Nat) : Prop := {body}\n",
                 encoding="utf-8")
    return lean_bridge.check_lean_model(SOURCE, f, symbol)


def test_faithful_model_compiles_and_verifies(tmp_path):
    r = run(tmp_path, "age ≥ 18")
    assert r["lean_compiles"] is True
    assert r["verdict"] == "VERIFIED"
    assert "4." in r["lean_version"]


def test_mutated_model_compiles_but_is_refuted(tmp_path):
    # Lean's kernel has nothing to object to. The meaning is wrong,
    # and only the semantic layer says so.
    r = run(tmp_path, "age > 18")
    assert r["lean_compiles"] is True
    assert r["verdict"] == "REFUTED"
    assert r["counterexample"] == {"age": 18}


def test_flipped_comparator_compiles_and_verifies(tmp_path):
    r = run(tmp_path, "18 ≤ age")
    assert r["lean_compiles"] is True
    assert r["verdict"] == "VERIFIED"


def test_linear_offset_body_is_now_inside_the_fragment(tmp_path):
    # Stage 1: a linear offset on the variable (age + 1 ≥ 19) is
    # normalized to age ≥ 18 at parse time, so this body checks.
    r = run(tmp_path, "age + 1 ≥ 19")
    assert r["lean_compiles"] is True
    assert r["verdict"] == "VERIFIED"


def test_multiplication_body_is_inside_the_fragment_since_arith(tmp_path):
    # Since the SIR arithmetic extension (Commit 4 of the climb),
    # a product of a variable and a constant is inside the
    # fragment: age * 2 ≥ 36 is the same claim as age ≥ 18, and
    # the bridge verifies it instead of refusing.
    r = run(tmp_path, "age * 2 ≥ 36")
    assert r["lean_compiles"] is True
    assert r["verdict"] == "VERIFIED"


def test_comment_line_before_body_does_not_truncate(tmp_path):
    f = tmp_path / "commented.lean"
    f.write_text(
        "def eligible (age : Nat) : Prop :=\n"
        "  -- the voting age condition\n"
        "  age ≥ 18\n", encoding="utf-8")
    r = lean_bridge.check_lean_model(SOURCE, f, "eligible")
    assert r["lean_compiles"] is True
    assert r["verdict"] == "VERIFIED"


def test_multi_definition_file_targets_one_symbol(tmp_path):
    f = tmp_path / "multi.lean"
    f.write_text(
        "def other (age : Nat) : Prop := age > 65\n"
        "def eligible (age : Nat) : Prop := age ≥ 18\n", encoding="utf-8")
    r = lean_bridge.check_lean_model(SOURCE, f, "eligible")
    assert r["lean_compiles"] is True
    assert r["verdict"] == "VERIFIED"
