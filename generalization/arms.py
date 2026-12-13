#!/usr/bin/env python3
"""The arms of the Prompt 5 comparative study.

Every arm takes one provision entry and returns one record
with the same fields. Scoring lives in
run_generalization.py and is shared by all arms. No arm is
a reimplementation: each one calls the pipeline code the
repository already runs, except rule_based, which is the
new baseline the study design names.

Claims: an arm's claim is "verified" when it grounds the
provision and its checks pass, "grounded-unverified" when
it grounds without a passing check, and "refused" when it
makes no grounded claim. The climb standard in
benchmark100 scores a deterministic provision as handled
only by a verified claim, and a mixed or open provision
only by a refusal.

The AI arms do not live here. They enter the study through
their recorded pilot outputs, scored in
run_generalization.py from the archived records. The
human expert arm is specified in STUDY_DESIGN.md and does
not run: the Prompt 4 review panel does not exist yet.
"""
from __future__ import annotations

import re
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "benchmark100"))

from semantica.certificate import build_certificate  # noqa: E402
from semantica.compositional import (  # noqa: E402
    interpret_source_compositional)
from semantica.grounding import (  # noqa: E402
    UnsupportedSource, interpret_source)
from semantica.kernel import check_equivalence  # noqa: E402
from semantica.parser import parse_model_text  # noqa: E402
from semantica.sir import Domain  # noqa: E402
from run_climb import _check_for, evaluate as climb_evaluate  # noqa: E402

ARMS = ("rule_based", "grounding_only", "rules_pipeline",
        "semantica_full", "semantica_alone")


def _record(entry, claim, status, faithful=None,
            mutations_total=0, mutations_accepted=None, detail=""):
    return {
        "id": entry["id"],
        "claim": claim,
        "status": status,
        "faithful": faithful,
        "mutations_total": mutations_total,
        "mutations_accepted": mutations_accepted,
        "detail": detail,
    }


# --- rule_based -------------------------------------------------

# The baseline rule, stated in full: a provision predicts
# GROUND when its text carries a number with a unit of time,
# a dollar amount, a percentage, or an age threshold. The
# baseline has no checker. It verifies nothing, and its
# record says so.
_RULE_BASED_PATTERN = re.compile(
    r"\d+\s*(?:years?|months?|weeks?|days?)\b"
    r"|\$\s?\d"
    r"|\d+(?:\.\d+)?\s*(?:per cent|%)"
    r"|\bage of \d+"
    r"|\d+ years of age",
    re.IGNORECASE)


def arm_rule_based(entry):
    if _RULE_BASED_PATTERN.search(entry["text_en"]):
        return _record(entry, "grounded-unverified", "pattern-match")
    return _record(entry, "refused", "no-pattern")


# --- grounding_only ----------------------------------------------

def arm_grounding_only(entry):
    """Compositional grounding with the verification layer
    removed. A grounded provision accepts its declared
    faithful model and every declared mutation unchecked.
    That acceptance is the measured contrast: it is what a
    pipeline without a kernel would ship."""
    try:
        interpret_source_compositional(entry["text_en"])
    except UnsupportedSource as exc:
        return _record(entry, "refused", str(exc)[:110])
    model = entry.get("faithful_model")
    mutations = entry.get("mutations", [])
    if not model:
        return _record(entry, "grounded-unverified",
                       "grounded-no-model")
    return _record(entry, "grounded-unverified", "grounded",
                   faithful="accepted-unchecked",
                   mutations_total=len(mutations),
                   mutations_accepted=len(mutations))


# --- rules_pipeline ----------------------------------------------

def arm_rules_pipeline(entry):
    """The G-rule grounding engine plus the certificate
    kernel check, run as benchmark100/run_benchmark100.py
    runs it."""
    try:
        interp = interpret_source(entry["text_en"])
    except UnsupportedSource as exc:
        return _record(entry, "refused", str(exc)[:110])
    model = entry.get("faithful_model")
    mutations = entry.get("mutations", [])
    if not model:
        return _record(entry, "grounded-unverified",
                       "grounded-no-model")
    cert = build_certificate(entry["text_en"], interp,
                             parse_model_text(model), model)
    faithful = cert["result"]["state"]
    accepted = 0
    for mut in mutations:
        mc = build_certificate(entry["text_en"], interp,
                               parse_model_text(mut), mut)
        if mc["result"]["state"] != "REFUTED":
            accepted += 1
    if faithful == "VERIFIED" and accepted == 0:
        return _record(entry, "verified", "grounded",
                       faithful=faithful,
                       mutations_total=len(mutations),
                       mutations_accepted=accepted)
    return _record(entry, "grounded-unverified",
                   f"faithful {faithful}",
                   faithful=faithful,
                   mutations_total=len(mutations),
                   mutations_accepted=accepted)


# --- semantica_full ----------------------------------------------

def arm_semantica_full(entry):
    """The full pipeline, as benchmark100/run_climb.py runs
    it. evaluate() reports the first surviving mutation
    only, so a mutation-survives record counts one accepted
    mutation as a lower bound."""
    out = climb_evaluate(entry)
    mutations = entry.get("mutations", [])
    status = out["status"]
    if status == "grounded":
        record = _record(entry, "verified", status,
                         faithful="VERIFIED",
                         mutations_total=len(mutations),
                         mutations_accepted=0)
        if out.get("scope") == "local-condition":
            record["scope"] = "local-condition"
            record["detail"] = (
                "verified at local-condition scope; "
                "unresolved dependency: "
                + out["unresolved_dependency"])
        return record
    if status == "grounded-no-model":
        return _record(entry, "grounded-unverified", status,
                       detail=out.get("reason", ""))
    if status == "mutation-survives":
        return _record(entry, "grounded-unverified", status,
                       faithful="VERIFIED",
                       mutations_total=len(mutations),
                       mutations_accepted=1,
                       detail=out.get("reason", ""))
    return _record(entry, "refused", status,
                   detail=out.get("reason", ""))


# --- semantica_alone ----------------------------------------------

def _declared_domain(model, mutations):
    """A finite domain built from the declared models only.
    A threshold variable gets its declared constants, each
    plus and minus one, and zero. A variable inside an
    arithmetic expression gets the probe values 0, 1, 100,
    and 1000, plus any threshold constants declared for it:
    a stated convention of this arm, since the declared
    models name no range for such variables. Every other
    variable is boolean. No source text is read."""
    threshold = {}
    numeric = set()
    booleans = set()
    for expr in [model, *mutations]:
        for node in expr.walk():
            if node.kind == "compare" and node.var and isinstance(
                    node.value, (int, float, Fraction)):
                threshold.setdefault(node.var, set()).add(node.value)
                numeric.add(node.var)
            elif node.kind == "compare" and node.args:
                for sub in node.walk():
                    if sub.kind == "var":
                        numeric.add(sub.var)
            elif node.kind == "var":
                booleans.add(node.var)
    variables = {}
    for var in numeric:
        points = {0, 1, 100, 1000}
        for v in threshold.get(var, ()):
            points.update((v - 1, v, v + 1))
        variables[var] = {
            "type": "int" if all(isinstance(v, int) for v in points)
                    else "rat",
            "values": sorted(points),
        }
    for var in booleans - numeric:
        variables[var] = {"type": "bool", "values": [False, True]}
    return Domain(variables=variables)


def arm_semantica_alone(entry):
    """No grounding. The kernel alone discriminates the
    declared faithful model from its declared mutations.
    The arm verifies a provision when every mutation is
    refuted against the declared model. It reads no source
    text, so it can say nothing about whether the declared
    model matches the provision."""
    model_text = entry.get("faithful_model")
    if not model_text:
        return _record(entry, "refused", "no-declared-model")
    model = parse_model_text(model_text)
    mutations = [parse_model_text(m)
                 for m in entry.get("mutations", [])]
    domain = _declared_domain(model, mutations)
    check = _check_for(domain)
    accepted = 0
    for mut in mutations:
        if check(model, mut, domain).state != "REFUTED":
            accepted += 1
    if accepted == 0:
        return _record(entry, "verified", "discriminated",
                       faithful="declared",
                       mutations_total=len(mutations),
                       mutations_accepted=0)
    return _record(entry, "grounded-unverified",
                   "mutation-indistinguishable",
                   faithful="declared",
                   mutations_total=len(mutations),
                   mutations_accepted=accepted)


ARM_FUNCTIONS = {
    "rule_based": arm_rule_based,
    "grounding_only": arm_grounding_only,
    "rules_pipeline": arm_rules_pipeline,
    "semantica_full": arm_semantica_full,
    "semantica_alone": arm_semantica_alone,
}
