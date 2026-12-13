"""Adversarial corpus: the Lean bridge.

The historical false verification lived here: a Lean model
using Nat subtraction was once certified against a source that
means signed comparison, because Nat subtraction truncates at
zero. The bridge now reads the elaborated definition, so typed
arithmetic keeps its Lean meaning. Expected outcomes below come
from Lean semantics worked out by hand: Nat subtraction
truncates, Int subtraction does not, division and modulo on Nat
are outside the bridge's fragment, and a definition the bridge
cannot translate must draw UNSUPPORTED, never a guess.

These tests need the Lean toolchain and the repository
exporter; they skip with a stated reason when either is absent.
The CI lean_bridge job builds the toolchain and runs them.
"""
import copy
import shutil
import subprocess
from pathlib import Path

import pytest

import tools.lean_bridge as bridge
from tools.lean_bridge import (check_lean_model,
                               check_lean_model_elaborated,
                               verify_lean_result)

pytestmark = pytest.mark.skipif(
    shutil.which("lean") is None or shutil.which("lake") is None,
    reason="needs the Lean toolchain")

ELECTOR_SOURCE = ("Every person who is a Canadian citizen and who on "
                  "polling day is 18 years of age or older is qualified "
                  "as an elector.")
AGE_SOURCE = "A person is 18 years of age or older."

NAT_ELECTOR = """def elector (age : Nat) (citizen on_polling_day : Bool) : Prop :=
  age - 18 ≥ 0 ∧ citizen ∧ on_polling_day
"""


def _write(tmp_path, text, name="Subject.lean"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize("entry", [check_lean_model,
                                   check_lean_model_elaborated])
def test_historical_nat_subtraction_refuted_on_both_paths(entry, tmp_path):
    # Register entry FV-01. Lean's own evaluation agrees: the
    # file admits a 17-year-old (the suite's locked case adds
    # the admitsMinor theorem). Both bridge entry points must
    # refute, with a counterexample under 18.
    path = _write(tmp_path, NAT_ELECTOR)
    r = entry(ELECTOR_SOURCE, path, "elector")
    assert r["lean_compiles"] is True, r.get("reason")
    assert r["verdict"] == "REFUTED"
    assert r["counterexample"]["age"] < 18


def test_int_subtraction_verifies(tmp_path):
    # Oracle: on Int, age - 18 >= 0 is age >= 18 exactly.
    path = _write(tmp_path, "def adult (age : Int) : Prop := age - 18 ≥ 0\n")
    r = check_lean_model(AGE_SOURCE, path, "adult")
    assert r["verdict"] == "VERIFIED", r.get("reason")


def test_nested_nat_subtraction_refuted(tmp_path):
    # Oracle: (age - 10) - 8 truncates twice; at age 15 the
    # value is 0, so the model admits a 15-year-old.
    path = _write(tmp_path,
                  "def adult (age : Nat) : Prop := (age - 10) - 8 ≥ 0\n")
    r = check_lean_model(AGE_SOURCE, path, "adult")
    assert r["verdict"] == "REFUTED", r.get("reason")


@pytest.mark.parametrize("body", [
    "age / 2 ≥ 9",       # Nat division: outside the fragment
    "age % 20 ≥ 18",     # Nat modulo: outside the fragment
    "age ≥ 18 ∧ age ≤ 150",  # bounded above: the finite-domain trap
    "if age ≥ 18 then True else False",  # conditional branch
    "(Int.ofNat age) - 18 ≥ 0",  # coercion the bridge declines
])
def test_untranslatable_definitions_are_unsupported(tmp_path, body):
    path = _write(tmp_path, f"def adult (age : Nat) : Prop := {body}\n")
    r = check_lean_model(AGE_SOURCE, path, "adult")
    assert r["verdict"] == "UNSUPPORTED", r.get("reason")


def test_helper_definitions_carry_their_own_meaning(tmp_path):
    good = _write(tmp_path,
                  "def adultAge (age : Nat) : Prop := age ≥ 18\n"
                  "def adult (age : Nat) : Prop := adultAge age\n",
                  "Good.lean")
    r = check_lean_model(AGE_SOURCE, good, "adult")
    assert r["verdict"] == "VERIFIED", r.get("reason")
    bad = _write(tmp_path,
                 "def adultAge (age : Nat) : Prop := age ≥ 21\n"
                 "def adult (age : Nat) : Prop := adultAge age\n",
                 "Bad.lean")
    r = check_lean_model(AGE_SOURCE, bad, "adult")
    assert r["verdict"] == "REFUTED", r.get("reason")


def test_let_binding_unfolds_to_its_value(tmp_path):
    # Oracle: let t := 18; age >= t is age >= 18. An earlier
    # probe against a pre-merge tree reported REFUTED with no
    # counterexample for this shape. That result does not
    # reproduce on this tree: the bridge unfolds the binding
    # and verifies. The case stays in the corpus so the shape
    # is watched.
    path = _write(tmp_path,
                  "def voter (age : Nat) : Prop := let t := 18; age ≥ t\n")
    r = check_lean_model("A person must be at least 18 years old.",
                         path, "voter")
    assert r["verdict"] == "VERIFIED", r.get("reason")


def test_custom_axiom_rejected_on_both_paths(tmp_path):
    # The axiom is a Prop-valued function so the definition
    # typechecks and genuinely depends on it: the textual gate
    # rejects the declared axiom, and the elaboration path's
    # transitive axiom gate rejects the dependency.
    path = _write(tmp_path,
                  "axiom trustMe : Nat → Prop\n"
                  "def adult (age : Nat) : Prop := trustMe age\n")
    for entry in (check_lean_model, check_lean_model_elaborated):
        r = entry(AGE_SOURCE, path, "adult")
        assert r["verdict"] == "UNSUPPORTED", r.get("reason")


def test_sorry_is_unsupported(tmp_path):
    path = _write(tmp_path, "def adult (age : Nat) : Prop := by sorry\n")
    r = check_lean_model(AGE_SOURCE, path, "adult")
    assert r["verdict"] == "UNSUPPORTED", r.get("reason")


def _verified_result(tmp_path):
    path = _write(tmp_path,
                  NAT_ELECTOR.replace("age - 18 ≥ 0", "age ≥ 18"))
    r = check_lean_model(ELECTOR_SOURCE, path, "elector")
    assert r["verdict"] == "VERIFIED", r.get("reason")
    return r, path


def test_replay_accepts_untampered_result(tmp_path):
    r, path = _verified_result(tmp_path)
    assert verify_lean_result(r, ELECTOR_SOURCE, path, "elector")


@pytest.mark.parametrize("tamper", ["verdict", "counterexample",
                                    "lean_version", "module_hash",
                                    "proof"])
def test_replay_rejects_tampered_results(tmp_path, tamper):
    r, path = _verified_result(tmp_path)
    bad = copy.deepcopy(r)
    if tamper == "verdict":
        bad["verdict"] = "REFUTED"
        bad["certificate"]["result"]["state"] = "REFUTED"
    elif tamper == "counterexample":
        bad["counterexample"] = {"age": 3}
        bad["certificate"]["result"]["counterexample"] = {"age": 3}
    elif tamper == "lean_version":
        bad["lean_version"] = "0.0.0"
    elif tamper == "module_hash":
        bad["lean_evidence"]["module_sha256"] = "0" * 64
    elif tamper == "proof":
        bad["lean_evidence"]["proof"] += "tampered"
    assert not verify_lean_result(bad, ELECTOR_SOURCE, path, "elector")


def test_timeout_is_never_a_success(tmp_path, monkeypatch):
    # The bridge runs Lean with a subprocess timeout. A timeout
    # raises inside the run helper and the entry point converts
    # it to UNSUPPORTED. It must never surface as a verdict.
    def boom(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="lean", timeout=300)
    monkeypatch.setattr(bridge.subprocess, "run", boom)
    path = _write(tmp_path, "def adult (age : Nat) : Prop := age ≥ 18\n")
    r = check_lean_model(AGE_SOURCE, path, "adult")
    assert r["verdict"] == "UNSUPPORTED"
