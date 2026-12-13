#!/usr/bin/env python3
"""Adversarial benchmark runner for the Semantica Prompt 1 campaign.

Runs the corpus under tests/adversarial/ through pytest, groups
the results by failure class, and writes them as JSON to
benchmark_adversarial/results.json.

Usage:
    python benchmark_adversarial/run.py            # run and record
    python benchmark_adversarial/run.py --gate     # also fail the
        # process when any corpus case fails, or when a corpus
        # case is skipped for a reason other than a missing
        # optional dependency (z3, hypothesis, Lean toolchain).
        # A skip with any other reason is a gate failure: the
        # corpus must run, not quietly thin out.

The gate is the release check wired into CI. A failure here
means a known false verification reproduces, a backend
disagreement stands unresolved, or the corpus did not run in
full. Timeouts surface as pytest errors and fail the gate the
same way; nothing in this runner converts a timeout into a pass.
"""
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from importlib.util import find_spec
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = Path(__file__).resolve().parent / "results.json"
XML = Path(__file__).resolve().parent / ".last_run.xml"

CLASSES = {
    "test_arithmetic": "arithmetic",
    "test_logic": "logical structure",
    "test_semantic_structure": "semantic structure",
    "test_scope": "verification scope",
    "test_certificate_integrity": "certificate integrity",
    "test_backend_agreement": "backend agreement",
    "test_grounding_regressions": "grounding regressions",
    "test_differential": "differential and metamorphic",
    "test_lean_bridge": "lean bridge",
}

ALLOWED_SKIP_MARKERS = ("needs z3", "needs hypothesis",
                        "needs the Lean toolchain",
                        "needs the Lean exporter")


def _commit():
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT,
            capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:
        return None


def main():
    gate = "--gate" in sys.argv
    cmd = [sys.executable, "-m", "pytest", "-q",
           "tests/adversarial/", "-p", "no:cacheprovider",
           f"--junitxml={XML}"]
    proc = subprocess.run(cmd, cwd=ROOT)
    tree = ET.parse(XML)
    classes = {}
    failures = []
    unexpected_skips = []
    totals = {"cases": 0, "passed": 0, "failed": 0, "skipped": 0}
    for case in tree.iter("testcase"):
        module = case.get("classname", "").rsplit(".", 1)[-1]
        label = CLASSES.get(module, module)
        bucket = classes.setdefault(
            label, {"cases": 0, "passed": 0, "failed": 0, "skipped": 0})
        bucket["cases"] += 1
        totals["cases"] += 1
        failure = case.find("failure")
        error = case.find("error")
        skipped = case.find("skipped")
        if failure is not None or error is not None:
            node = failure if failure is not None else error
            bucket["failed"] += 1
            totals["failed"] += 1
            failures.append({
                "test": f"{case.get('classname')}::{case.get('name')}",
                "message": (node.get("message") or "")[:500]})
        elif skipped is not None:
            bucket["skipped"] += 1
            totals["skipped"] += 1
            reason = skipped.get("message") or ""
            if not any(m in reason for m in ALLOWED_SKIP_MARKERS):
                unexpected_skips.append({
                    "test": f"{case.get('classname')}::{case.get('name')}",
                    "reason": reason})
        else:
            bucket["passed"] += 1
            totals["passed"] += 1
    report = {
        "campaign": "prompt1-adversarial",
        "commit": _commit(),
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "python": sys.version.split()[0],
            "z3": find_spec("z3") is not None,
            "hypothesis": find_spec("hypothesis") is not None,
            "cvc5": find_spec("cvc5") is not None,
        },
        "seeds": {"pairs": 20261212, "metamorphic": 20261213},
        "totals": totals,
        "classes": classes,
        "failures": failures,
        "unexpected_skips": unexpected_skips,
        "pytest_exit_code": proc.returncode,
    }
    RESULTS.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("totals", "classes")},
                     indent=2))
    if failures:
        print(f"{len(failures)} failing case(s); see results.json")
    if unexpected_skips:
        print(f"{len(unexpected_skips)} unexpected skip(s); "
              "see results.json")
    if gate and (failures or unexpected_skips or proc.returncode != 0):
        print("GATE: FAIL")
        return 1
    if gate:
        print("GATE: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
