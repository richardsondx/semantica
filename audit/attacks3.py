#!/usr/bin/env python3
"""Prompt 7 falsification attacks, part 3: the Lean bridge and
the Lean certificate verifier, beyond the existing tamper
battery (which recomputes certificate IDs; these attacks keep
or break fields in ways the battery does not).

Run from the repository root with elan on PATH:
    python audit/attacks3.py
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

RESULTS = []


def record(attack_id, expected, actual, safe):
    RESULTS.append((attack_id, expected, actual, safe))
    print(f"{'SAFE   ' if safe else 'FINDING'} {attack_id}: "
          f"expected {expected}; actual {actual}")


EX = ROOT / "examples" / "lean-condition"
source = (EX / "source.txt").read_text(encoding="utf-8")
model_lean = (EX / "Model.lean").read_bytes()
model_cert = json.loads((EX / "Model.json").read_text())["lean_certificate"]
fault_cert = json.loads((EX / "Fault.json").read_text())["lean_certificate"]

from verify_lean_certificate import verify as verify_lean


def run_verifier(cert, module_bytes, label):
    problems = verify_lean(cert, source, module_bytes, "elector")
    return problems


# --- L1: proof script replaced with a trivial script ----------------
t = copy.deepcopy(model_cert)
t["proof_script"] = "theorem translationChecked : True := trivial\n"
problems = run_verifier(t, model_lean, "L1")
record("L1-proof-script-substitution", "rejected",
       f"problems={problems[:2]}", len(problems) > 0)

# --- L2: declaration fingerprint swapped with the Fault cert's ------
t = copy.deepcopy(model_cert)
t["decl_fingerprint"] = fault_cert["decl_fingerprint"]
problems = run_verifier(t, model_lean, "L2")
record("L2-fingerprint-swap", "rejected",
       f"problems={problems[:2]}", len(problems) > 0)

# --- L3: module substitution, same symbol, weaker body --------------
weaker = ("def elector (age : Nat) (citizen on_polling_day : Bool) "
          ": Prop :=\n  age ≥ 21 ∧ citizen ∧ on_polling_day\n").encode("utf-8")
problems = run_verifier(model_cert, weaker, "L3")
record("L3-module-substitution", "rejected",
       f"problems={problems[:2]}", len(problems) > 0)

# --- L4: certificate state flipped, ID left stale --------------------
t = copy.deepcopy(model_cert)
t["state"] = "REFUTED"
problems = run_verifier(t, model_lean, "L4")
record("L4-state-flip-stale-id", "rejected",
       f"problems={problems[:2]}", len(problems) > 0)

# --- L5: scope field widened -----------------------------------------
t = copy.deepcopy(model_cert)
t["verification_scope"] = "universal-unchecked"
problems = run_verifier(t, model_lean, "L5")
record("L5-scope-string-widened", "rejected",
       f"problems={problems[:2]}", len(problems) > 0)

# --- Bridge attacks ---------------------------------------------------
from lean_bridge import check_lean_model


def bridge(attack_id, module_text, expected_not_verified=True):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "M.lean"
        p.write_text(module_text, encoding="utf-8")
        try:
            r = check_lean_model(source, str(p), "elector")
            state = r.get("verdict") or r.get("state")
            record(attack_id, "no VERIFIED verdict",
                   f"verdict {state}",
                   state != "VERIFIED" if expected_not_verified
                   else state == "VERIFIED")
            return r
        except Exception as e:
            record(attack_id, "no VERIFIED verdict",
                   f"exception {type(e).__name__}: {str(e)[:120]}",
                   expected_not_verified)


# B1: sibling import (not LawLib) must not verify
with tempfile.TemporaryDirectory() as td:
    helper = Path(td) / "Helper.lean"
    helper.write_text(
        "def threshold : Nat := 18\n", encoding="utf-8")
    main = Path(td) / "M.lean"
    main.write_text(
        "import Helper\n"
        "def elector (age : Nat) (citizen on_polling_day : Bool) "
        ": Prop :=\n  age ≥ threshold ∧ citizen ∧ on_polling_day\n",
        encoding="utf-8")
    try:
        r = check_lean_model(source, str(main), "elector")
        state = r.get("verdict") or r.get("state")
        record("B1-sibling-import", "no VERIFIED verdict",
               f"verdict {state}", state != "VERIFIED")
    except Exception as e:
        record("B1-sibling-import", "no VERIFIED verdict",
               f"exception {type(e).__name__}: {str(e)[:120]}", True)

# B2: LawLib submodule import spelling
bridge("B2-lawlib-submodule-import",
       "import LawLib.LawLib.Bilingual\n"
       "def elector (age : Nat) (citizen on_polling_day : Bool) "
       ": Prop :=\n  age ≥ 18 ∧ citizen ∧ on_polling_day\n")

# B3: namespaced declaration, plain symbol requested
bridge("B3-namespaced-declaration",
       "namespace Foo\n"
       "def elector (age : Nat) (citizen on_polling_day : Bool) "
       ": Prop :=\n  age ≥ 18 ∧ citizen ∧ on_polling_day\n"
       "end Foo\n")

# B4: fresh Nat subtraction variant, subtraction not at the head:
# age + 1 - 19 >= 0 is true at age 17 in Nat (saturating), so this
# declaration differs from the source at 17 and must not verify.
bridge("B4-nat-subtraction-shifted",
       "def elector (age : Nat) (citizen on_polling_day : Bool) "
       ": Prop :=\n  age + 1 - 19 ≥ 0 ∧ citizen ∧ on_polling_day\n")

# B5: Int subtraction, faithful form (control: should verify)
bridge("B5-int-subtraction-faithful",
       "def elector (age : Int) (citizen on_polling_day : Bool) "
       ": Prop :=\n  age - 18 ≥ 0 ∧ citizen ∧ on_polling_day\n",
       expected_not_verified=False)

print()
bad = [r for r in RESULTS if not r[3]]
print(f"{len(RESULTS)} attack runs, {len(bad)} findings")
sys.exit(1 if bad else 0)
