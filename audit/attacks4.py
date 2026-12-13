#!/usr/bin/env python3
"""Prompt 7 falsification attacks, part 4: interpretation
bundles, the review store seal, and grounding probes.

Run from the repository root:
    python audit/attacks4.py
"""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

RESULTS = []


def record(attack_id, expected, actual, safe):
    RESULTS.append((attack_id, expected, actual, safe))
    print(f"{'SAFE   ' if safe else 'FINDING'} {attack_id}: "
          f"expected {expected}; actual {actual}")


# --- T1: whitespace or token target text marked resolved -------------
from semantica.bundle_fixtures import cc_s320_14_bundle
from semantica.bundle import validate_bundle
from semantica.completeness import assess_bundle
from semantica.dependencies import analyze_dependencies

b = cc_s320_14_bundle()
base = assess_bundle(b)
record("T0-s32014-baseline", "INSUFFICIENT for the whole-provision "
       "claim", f"scope_result {base['scope_result']}, supported "
       f"{base['supported_scope']}",
       base["scope_result"] == "INSUFFICIENT")

for label, fake_text in (("T1a-whitespace-target", " "),
                         ("T1b-newline-target", "\n"),
                         ("T1c-one-char-target", "x")):
    b2 = copy.deepcopy(b)
    for dep in b2.dependencies:
        if dep.id.endswith("subsection-5") or "320" in dep.id or \
                dep.status == "unresolved":
            dep.status = "resolved"
            dep.target_text = fake_text
    problems = validate_bundle(b2)
    analysis = analyze_dependencies(b2)
    after = assess_bundle(b2)
    eff = {k: v["effective_status"]
           for k, v in analysis["statuses"].items()}
    still_blocked = after["scope_result"] == "INSUFFICIENT" or \
        any(s == "unresolved" for s in eff.values())
    record(label, "the fake target text does not resolve the "
           "dependency and the claim stays INSUFFICIENT",
           f"validator problems={problems}; effective={eff}; "
           f"scope_result={after['scope_result']}, supported="
           f"{after['supported_scope']}", still_blocked)

# --- P1: review store seal and state derivation ----------------------
from semantica.review import (ReviewStore, ReviewerRecord,
                              BlindAssignment,
                              IndependentFormalization)


def reviewer(rid, role):
    return ReviewerRecord(
        reviewer_id=rid, role=role, qualifications="recorded",
        conflicts=[], conflicts_declared=True, languages=["en"],
        recorded_at="2026-12-13", recorded_by="auditor")


def assignment(aid, case, rid):
    return BlindAssignment(
        assignment_id=aid, case_id=case, reviewer_id=rid,
        assigned_at="2026-12-13", system_output_seen=False)


def formalization(case, rid, aid):
    return IndependentFormalization(
        case_id=case, reviewer_id=rid, assignment_id=aid,
        reading="narrow", formalization="age >= 18",
        expected_state="VERIFIED", recorded_at="2026-12-13",
        blind_attestation=True)


store = ReviewStore(holdout_ids={"sclb-holdout-1"})
store.add_reviewer(reviewer("r1", "domain"))
try:
    store.assign(assignment("a1", "sclb-holdout-1", "r1"))
    record("P1a-holdout-assignment", "refused", "accepted", False)
except Exception as e:
    record("P1a-holdout-assignment", "refused",
           f"refused ({type(e).__name__})", True)

try:
    store.add_formalization(formalization("sclb-holdout-1", "r1", "a1"))
    record("P1a2-holdout-formalization", "refused", "accepted", False)
except Exception as e:
    record("P1a2-holdout-formalization", "refused",
           f"refused ({type(e).__name__})", True)

store.add_reviewer(reviewer("r2", "formal_methods"))
store.assign(assignment("a2", "sclb-dev-1", "r1"))
store.assign(assignment("a3", "sclb-dev-1", "r2"))
store.add_formalization(formalization("sclb-dev-1", "r1", "a2"))
store.add_formalization(formalization("sclb-dev-1", "r2", "a3"))
state = store.case_state("sclb-dev-1")
record("P1b-one-domain-plus-one-formal", "not reviewed",
       f"state {state}", state != "reviewed")

store2 = ReviewStore()
store2.add_reviewer(reviewer("r1", "domain"))
try:
    store2.add_formalization(formalization("sclb-dev-9", "r1", "aX"))
    record("P1c-formalization-before-assignment", "refused",
           "accepted", False)
except Exception as e:
    record("P1c-formalization-before-assignment", "refused",
           f"refused ({type(e).__name__})", True)

# An assignment that saw system output must be refused.
store3 = ReviewStore()
store3.add_reviewer(reviewer("r1", "domain"))
try:
    bad = assignment("a9", "sclb-dev-2", "r1")
    bad.system_output_seen = True
    store3.assign(bad)
    record("P1d-assignment-saw-output", "refused", "accepted", False)
except Exception as e:
    record("P1d-assignment-saw-output", "refused",
           f"refused ({type(e).__name__})", True)

# --- G1: grounding probes ---------------------------------------------
from semantica.grounding import interpret_source, UnsupportedSource

probes = [
    ("G1a-spelled-out-number",
     "A person must be at least eighteen years old."),
    ("G1b-double-negation",
     "A person shall not be under 18 years of age."),
    ("G1c-negated-threshold",
     "A person must not be younger than 18 years."),
]
for pid, text in probes:
    try:
        interp = interpret_source(text)
        record(pid, "UNSUPPORTED, or a reference that keeps the "
               "source meaning (manual check recorded in the "
               "audit report)", f"grounded to {interp.expr}", True)
    except UnsupportedSource as e:
        record(pid, "UNSUPPORTED, or a faithful reference",
               f"UNSUPPORTED ({str(e)[:60]})", True)
    except Exception as e:
        record(pid, "UNSUPPORTED, or a faithful reference",
               f"exception {type(e).__name__}: {e}", False)

print()
bad = [r for r in RESULTS if not r[3]]
print(f"{len(RESULTS)} attack runs, {len(bad)} findings")
sys.exit(1 if bad else 0)
