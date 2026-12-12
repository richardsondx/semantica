"""The Lean 4 model of the kernel (lean/SemanticaKernel.lean).

Skipped when no Lean toolchain is present. The file formalizes the
kernel's decision procedure for the propositional core and proves
soundness, counterexample validity, and non-vacuity inside Lean's
own kernel. A `sorry` anywhere in the file fails this test even
before compilation.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LEAN_FILE = ROOT / "lean" / "SemanticaKernel.lean"


def _lean():
    p = shutil.which("lean")
    if p:
        return p
    cand = Path.home() / ".elan" / "bin" / "lean"
    return str(cand) if cand.exists() else None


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
                       text=True, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr
    text = LEAN_FILE.read_text(encoding="utf-8")
    assert "sorryAx" not in r.stdout + r.stderr
    for name in ("verified_sound", "refuted_valid", "inconsistent_iff",
                 "verified_iff", "unbounded_iff", "checkAll_verified_iff",
                 "checkAll_refuted_valid"):
        assert f"theorem {name}" in text
