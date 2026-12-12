"""The axiom gate and the LawLib import path.

A proof that rests on a `sorry` or a custom axiom is not a proof
this repository accepts. The exporter reports the axioms a
definition transitively uses (`Lean.collectAxioms` via
`#print axioms`); the bridge rejects `sorryAx` and anything
outside `propext`, `Classical.choice`, `Quot.sound`. The textual
path rejects a file that contains `sorry`, `admit`, or an `axiom`
declaration before it type-checks anything.

The LawLib case proves the contributor path: a file that imports
`LawLib.Time` and states its rule with the shared `AtLeastAge`
predicate builds in the bridge's throwaway project, lowers to
SIR, and verifies against the source text.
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


def test_textual_path_rejects_sorry(tmp_path):
    f = tmp_path / "model.lean"
    f.write_text("def eligible (age : Nat) : Prop := by sorry\n",
                 encoding="utf-8")
    r = lean_bridge.check_lean_model(SOURCE, f, "eligible")
    assert r["verdict"] == "UNSUPPORTED"
    assert "sorry" in r["reason"]


def test_textual_path_rejects_custom_axiom(tmp_path):
    f = tmp_path / "model.lean"
    f.write_text(
        "axiom my_assumption : ∀ age : Nat, age ≥ 18\n"
        "def eligible (age : Nat) : Prop := age ≥ 18\n",
        encoding="utf-8")
    r = lean_bridge.check_lean_model(SOURCE, f, "eligible")
    assert r["verdict"] == "UNSUPPORTED"
    assert "custom axiom" in r["reason"]


def test_elaborated_path_rejects_sorry_in_dependency_chain(tmp_path):
    f = tmp_path / "Sorryfile.lean"
    f.write_text(
        "def five : Nat := by sorry\n"
        "def eligible (age : Nat) : Prop := age ≥ five\n",
        encoding="utf-8")
    r = lean_bridge.check_lean_model_elaborated(SOURCE, f, "eligible")
    assert r["verdict"] == "UNSUPPORTED"
    assert "sorryAx" in r["reason"]
    assert r["axioms"] == ["sorryAx"]


def test_elaborated_path_reports_axioms_for_clean_file(tmp_path):
    f = tmp_path / "Clean.lean"
    f.write_text("def eligible (age : Nat) : Prop := age ≥ 18\n",
                 encoding="utf-8")
    r = lean_bridge.check_lean_model_elaborated(SOURCE, f, "eligible")
    assert r["axioms"] == []


def test_lawlib_import_lowers_and_verifies(tmp_path):
    f = tmp_path / "Lawlibage.lean"
    f.write_text(
        "import LawLib.Time\n\n"
        "def eligible (age : Nat) : Prop := AtLeastAge age 18\n",
        encoding="utf-8")
    r = lean_bridge.check_lean_model_elaborated(
        "Every person who is 18 years of age or older is qualified.",
        f, "eligible")
    assert r["lean_compiles"] is True
    assert r["verdict"] == "VERIFIED"
    assert r["axioms"] == []
