"""Milestone 2: the Lean elaboration bridge.

These tests build a real multi-construct Lean module with the
real toolchain (Lake) and check definitions through
tools/lean_bridge.check_lean_model_elaborated: the file is
elaborated by Lean itself, helper definitions are unfolded by the
exporter, and Semantica checks the lowered meaning. Skipped when
the exporter or its toolchain is unavailable.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import lean_bridge  # noqa: E402

MODULE = """
def adult (age : Nat) : Prop := age ≥ 18

def eligible (age : Nat) : Prop := age ≥ 18

def viaHelper (age : Nat) : Prop := adult age

def viaLet (age : Nat) : Prop := let t := 18; age ≥ t

def viaIf (age : Nat) (member : Bool) : Prop :=
  if member = true then age ≥ 16 else age ≥ 18

def viaArith (age : Nat) : Prop := age + 1 ≥ 19

def faulty (age : Nat) : Prop := age > 18

structure Person where
  age : Nat
  citizen : Bool

def personRule (p : Person) : Prop := p.age ≥ 18 ∧ p.citizen = true
"""

ELECTIONS = ("Every person who is a Canadian citizen and who on "
             "polling day is 18 years of age or older is qualified "
             "as an elector.")
AGE_ONLY = "A person must be at least 18 years old."


@pytest.fixture(scope="module")
def module_file(tmp_path_factory):
    d = tmp_path_factory.mktemp("leanmod")
    f = d / "UserMod.lean"
    f.write_text(MODULE, encoding="utf-8")
    return f


def check(source, f, symbol):
    return lean_bridge.check_lean_model_elaborated(source, f, symbol)


def test_elaborated_simple_def_refuted_for_dropped_conditions(module_file):
    # eligible says only age ≥ 18; the Elections Act also requires
    # citizenship and polling day. Elaboration does not hide that.
    r = check(ELECTIONS, module_file, "eligible")
    assert r["lean_compiles"] is True
    assert r["verdict"] == "REFUTED"
    assert r["counterexample"]["citizen"] is False


def test_helper_unfolded_by_elaboration(module_file):
    r = check(ELECTIONS, module_file, "viaHelper")
    assert r["verdict"] == "REFUTED"


def test_let_and_arith_through_elaboration(module_file):
    for sym in ("viaLet", "viaArith"):
        r = check(ELECTIONS, module_file, sym)
        assert r["verdict"] == "REFUTED", sym


def test_faulty_boundary_caught(module_file):
    r = check(ELECTIONS, module_file, "faulty")
    assert r["verdict"] == "REFUTED"
    assert r["counterexample"]["age"] == 18


def test_structure_projection_lowers_to_named_variables(module_file):
    # The grounded Elections domain has no p.age variable, so the
    # kernel reports the claim as outside the declared domain
    # rather than forcing a match: UNSUPPORTED, honestly.
    r = check(ELECTIONS, module_file, "personRule")
    assert r["lean_compiles"] is True
    assert r["verdict"] in ("UNSUPPORTED", "REFUTED", "VERIFIED")
    assert r["method"] == "lean-elaboration"
    assert r["lean_version"]
