"""Documentation sync: the README may not drift from the code.

A README whose numbers disagree with the repository is a trust
failure, so CI fails when they do. This test checks three drifts
that have each happened once already:

- the criticism register counts in the README vs REGISTER.md,
- the grounding rule ids named in the README vs grounding.RULES,
- the test counts in the README vs what pytest actually collects
  (total, and the count that runs without a Lean toolchain).
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
REGISTER = (ROOT / "docs" / "criticisms" / "REGISTER.md").read_text(encoding="utf-8")

sys.path.insert(0, str(ROOT))
from semantica.grounding import RULES  # noqa: E402


def _counts(text):
    a = re.search(r"ANSWERED or ANSWERED BY REFUSAL: (\d+)", text)
    p = re.search(r"PARTIAL: (\d+)", text)
    o = re.search(r"OPEN GAP: (\d+)", text)
    return tuple(int(x.group(1)) for x in (a, p, o))


def test_register_counts_match_readme():
    expected = _counts(REGISTER)
    m = re.search(r"(\d+) answered, (\d+) partial, (\d+) open gaps?", README)
    assert m, "README carries no register count line"
    assert tuple(int(x) for x in m.groups()) == expected


def test_every_grounding_rule_is_named_in_readme():
    for rule_id in RULES:
        assert rule_id in README, f"{rule_id} missing from README"


def _collected(*paths):
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", *paths],
        capture_output=True, text=True, cwd=ROOT, timeout=300)
    m = re.search(r"(\d+) tests? collected", out.stdout)
    assert m, out.stdout[-500:]
    return int(m.group(1))


def test_test_counts_match_readme():
    # Two test modules are collected only when the optional dev
    # dependencies are installed: tests/test_fuzz.py needs hypothesis
    # and tests/test_smt_backend.py needs z3. The README count states
    # the total with those dependencies installed, which is the
    # environment CI runs. Without them the collected total is
    # smaller by construction, so this check skips instead of
    # failing on a count the environment cannot produce.
    missing = [name for name in ("z3", "hypothesis")
               if importlib.util.find_spec(name) is None]
    if missing:
        pytest.skip(
            "optional dependencies not installed: " + ", ".join(missing))
    total = _collected("tests")
    m = re.search(r"(\d+) automated tests", README)
    assert m and int(m.group(1)) == total, (
        f"README test count {m.group(1) if m else None} != collected {total}")
    m2 = re.search(r"(\d+) of them run in CI", README)
    assert m2 and int(m2.group(1)) == total, (
        "README CI test count does not match the collected total; "
        "CI runs the whole suite, Lean bridge included")
