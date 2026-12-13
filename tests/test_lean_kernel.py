"""The Lean 4 model of the kernel (lean/SemanticaKernel.lean).

Skipped when no Lean toolchain is present. The file formalizes the
kernel's decision procedure over the rational fragment and proves
soundness, counterexample validity, and non-vacuity inside Lean's
own kernel. It also defines the typed translation language and
proves that the typed evaluator agrees with the kernel model on
the shared fragment. A `sorry` anywhere in the file fails this
test even before compilation. Compilation uses the toolchain the
repository pins in lean/export/lean-toolchain.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LEAN_FILE = ROOT / "lean" / "SemanticaKernel.lean"
_TOOLCHAIN = (ROOT / "lean" / "export" / "lean-toolchain").read_text().strip()

THEOREMS = ("verified_sound", "refuted_valid", "inconsistent_iff",
            "verified_iff",
            "CmpOp.applyN_eq_apply", "CmpOp.applyZ_eq_apply",
            "TEval_ofTerm", "evalP_ofExpr")

BOUNDARY_THEOREMS = ("unbounded_iff", "checkAll_verified_iff",
                     "checkAll_refuted_valid")

ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def _lean():
    p = shutil.which("lean")
    if p:
        return p
    cand = Path.home() / ".elan" / "bin" / "lean"
    return str(cand) if cand.exists() else None


def _env(**extra):
    env = dict(os.environ, ELAN_TOOLCHAIN=_TOOLCHAIN)
    env.update(extra)
    return env


pytestmark = pytest.mark.skipif(_lean() is None,
                                reason="no Lean toolchain available")


def test_no_sorry_in_kernel_model():
    import re
    text = LEAN_FILE.read_text(encoding="utf-8")
    code = re.sub(r"/-.*?-/", "", text, flags=re.S)
    code = re.sub(r"--.*", "", code)
    assert not re.search(r"\bsorry\b", code)
    assert not re.search(r"\badmit\b", code)


def test_kernel_model_compiles_with_theorems():
    r = subprocess.run([_lean(), str(LEAN_FILE)], capture_output=True,
                       text=True, timeout=600, env=_env())
    assert r.returncode == 0, r.stdout + r.stderr
    text = LEAN_FILE.read_text(encoding="utf-8")
    assert "sorryAx" not in r.stdout + r.stderr
    for name in THEOREMS + BOUNDARY_THEOREMS:
        assert f"theorem {name}" in text


def test_kernel_theorems_use_only_approved_axioms(tmp_path):
    """The soundness theorems and the typed-language binding
    theorems depend on no axiom outside the approved set. A
    `sorry` would appear here as sorryAx and fail the test."""
    olean = tmp_path / "SemanticaKernel.olean"
    r = subprocess.run([_lean(), "-o", str(olean), str(LEAN_FILE)],
                       capture_output=True, text=True, timeout=600,
                       env=_env())
    assert r.returncode == 0, r.stdout + r.stderr
    probe = tmp_path / "Probe.lean"
    lines = ["import SemanticaKernel", ""]
    for name in THEOREMS:
        lines.append(f"#print axioms Semantica.{name}")
    for name in BOUNDARY_THEOREMS:
        lines.append(f"#print axioms Semantica.Boundary.{name}")
    probe.write_text("\n".join(lines) + "\n", encoding="utf-8")
    r = subprocess.run([_lean(), str(probe)], capture_output=True,
                       text=True, timeout=600,
                       env=_env(LEAN_PATH=str(tmp_path)))
    assert r.returncode == 0, r.stdout + r.stderr
    out = r.stdout + r.stderr
    assert "sorryAx" not in out
    for line in out.splitlines():
        if "depends on axioms" in line:
            named = line.split(":", 1)[1].strip().strip("[]")
            used = {a.strip() for a in named.split(",") if a.strip()}
            assert used <= ALLOWED_AXIOMS, line
