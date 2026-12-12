"""Run from a Semantica checkout using python -m pytest -q -s /path/to/test_nat_subtraction.py.
Tested at 7f2e804 with elan on PATH and both bridge toolchains installed.
"""
from pathlib import Path

import pytest

from semantica.certificate import verify_certificate
from tools.lean_bridge import check_lean_model, check_lean_model_elaborated

SOURCE = ("Every person who is a Canadian citizen and who on polling day "
          "is 18 years of age or older is qualified as an elector.")
MODULE = """def elector (age : Nat) (citizen on_polling_day : Bool) : Prop :=
  age - 18 ≥ 0 ∧ citizen ∧ on_polling_day
theorem admitsMinor : elector 17 true true := by unfold elector; decide
"""


@pytest.mark.parametrize("bridge", [check_lean_model, check_lean_model_elaborated])
def test_nat_subtraction(bridge, tmp_path: Path):
    module = tmp_path / "Probe.lean"
    module.write_text(MODULE, encoding="utf-8")
    result = bridge(SOURCE, module, "elector")
    assert result["lean_compiles"] is True, result.get("reason")
    print(bridge.__name__, result["verdict"])
    if "certificate" in result:
        cert = result["certificate"]
        print("Recorded candidate", cert["candidate_source"])
        print("Offline replay", verify_certificate(cert, SOURCE))
    # A sound bridge must reject this model or decline to translate it.
    assert result["verdict"] == "REFUTED"
    assert result["counterexample"]["age"] < 18


@pytest.mark.parametrize("ty,body,state", [
    ("Nat", "age - 17 ≥ 1", "VERIFIED"),
    ("Int", "age - 18 ≥ 0", "VERIFIED"),
    ("Nat", "(age - 10) - 8 ≥ 0", "REFUTED"),
    ("Nat", "age / 2 ≥ 9", "UNSUPPORTED"),
    ("Nat", "age % 20 ≥ 18", "UNSUPPORTED"),
    ("Nat", "age ≥ 18 ∧ age ≤ 150", "UNSUPPORTED"),
    ("Nat", "age ≥ 18 ∧ age < 150", "REFUTED"),
    ("Nat", "age ≥ 18 ∧ age < 1000000", "UNSUPPORTED"),
    ("Nat", "by sorry", "UNSUPPORTED"),
])
def test_arithmetic_integrity(tmp_path, ty, body, state):
    path = tmp_path / "Rules.lean"
    path.write_text(f"def adult (age : {ty}) : Prop := {body}\n")
    r = check_lean_model("A person is 18 years of age or older.", path, "adult")
    assert r["lean_compiles"]
    assert r["verdict"] == state, r["reason"]


def test_replay_requires_original_module_and_independent_proof(tmp_path):
    import copy
    from tools.lean_bridge import verify_lean_result
    path = tmp_path / "Rules.lean"
    path.write_text(MODULE.split("theorem")[0].replace("age - 18 ≥ 0", "age ≥ 18"))
    r = check_lean_model(SOURCE, path, "elector")
    assert r["verdict"] == "VERIFIED", r["reason"]
    assert verify_lean_result(r, SOURCE, path, "elector")
    assert not verify_lean_result(r, SOURCE, path, "other")
    bad = copy.deepcopy(r)
    bad["lean_evidence"]["proof"] += "tampered"
    assert not verify_lean_result(bad, SOURCE, path, "elector")
    path.write_text(MODULE)
    assert not verify_lean_result(r, SOURCE, path, "elector")
    import hashlib
    r["lean_evidence"]["module_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    assert not verify_lean_result(r, SOURCE, path, "elector")
