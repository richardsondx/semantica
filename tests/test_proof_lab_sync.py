"""The committed Proof Lab page must be byte-identical to what the
generator produces from the current code. The certificates
workflow checks this in CI; this test catches the drift locally,
in the suite, before a push (it failed once in CI when new
certificate fields changed every certificate ID).
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "examples" / "proof-lab"


def test_proof_lab_is_byte_identical(tmp_path):
    work = tmp_path / "proof-lab"
    shutil.copytree(LAB, work)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    r = subprocess.run([sys.executable, str(work / "generate_proof_lab.py")],
                       capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert (work / "proof-lab.html").read_bytes() == \
        (LAB / "proof-lab.html").read_bytes(), (
            "proof-lab.html is stale; regenerate it with "
            "examples/proof-lab/generate_proof_lab.py")
