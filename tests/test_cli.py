import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*argv, cwd):
    return subprocess.run([sys.executable, "-m", "semantica", *argv],
                          capture_output=True, text=True, cwd=cwd,
                          env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(ROOT)})


def test_demo_exit_zero_and_certificates_verify(tmp_path):
    r = run("demo", "--output-dir", "demo-out", cwd=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "SEMANTIC VERIFICATION FAILED" in r.stdout or "REFUTED" in r.stdout
    cert = tmp_path / "demo-out" / "certificate-model.lean.json"
    assert cert.exists()
    r2 = run("verify", str(cert), cwd=tmp_path)
    assert r2.returncode == 0


def test_check_json_and_exit_codes(tmp_path):
    (tmp_path / "source.txt").write_text("A person must be at least 18 years old.\n")
    (tmp_path / "bad.lean").write_text("def eligible (age : Nat) : Prop :=\n  must(age > 18)\n")
    r = run("check", "source.txt", "bad.lean", "--json", cwd=tmp_path)
    assert r.returncode == 1
    cert = json.loads(r.stdout)
    assert cert["result"]["state"] == "REFUTED"
    assert cert["result"]["counterexample"] == {"age": 18}
    r2 = run("challenge", "certificate.json", "--counterexample", '{"age": 18}',
             cwd=tmp_path)
    assert r2.returncode == 0 and "CHALLENGE VALID" in r2.stdout
    r3 = run("challenge", "certificate.json", "--counterexample", '{"age": 30}',
             cwd=tmp_path)
    assert r3.returncode == 1


def test_init_then_check_then_explain(tmp_path):
    r = run("init", "proj", cwd=tmp_path)
    assert r.returncode == 0
    proj = tmp_path / "proj"
    r = run("check", "source.txt", "model.lean", cwd=proj)
    assert r.returncode == 0, r.stdout + r.stderr
    r = run("explain", "certificate.json", cwd=proj)
    assert r.returncode == 0 and "G1-at-least" in r.stdout


def test_help_lists_commands():
    r = run("--help", cwd=ROOT)
    assert r.returncode == 0
    for cmd in ("demo", "init", "interpret", "check", "explain", "verify", "challenge"):
        assert cmd in r.stdout
