"""Score system output against independently reviewed cases.

The harness reads a semantica.review.ReviewStore and a mapping
of system states per case. A case enters scoring only when
the store derives the state reviewed or adjudicated for it.
The reference for a scored case is the recorded reviewers'
expected state, where they agree. A case whose reviewers
disagree is counted as reference-disputed and stays out of
every accuracy denominator.

Each metric reports its numerator, its denominator and
whether it is measurable. With no reviewed cases every
denominator is zero and every metric reports not measurable.
That is the true state of the corpus today, and the harness
says so instead of printing a rate over nothing.

Usage:
    python3 benchmark_sclb/scoring.py
    (scores the recorded review store; today it holds no
    reviews, so it reports zero reviewed cases)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from semantica.review import ReviewStore  # noqa: E402

ABSTENTIONS = ("UNSUPPORTED", "INSUFFICIENT")


def _metric(numerator: int, denominator: int) -> dict:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "value": (numerator / denominator) if denominator else None,
        "measurable": bool(denominator),
    }


def reference_for(store: ReviewStore, case_id: str):
    """The reference expected state for a reviewed case.

    Returns (state, disputed). Reviewers who agree supply the
    state. Reviewers who disagree supply none: the harness
    does not extract a verdict from adjudication prose, so a
    disputed case stays out of the accuracy denominators and
    is counted as reference-disputed.
    """
    forms = store.formalizations_for(case_id)
    states = {f.expected_state for f in forms}
    if len(states) == 1:
        return next(iter(states)), False
    return None, True


def score_reviewed_cases(store: ReviewStore, system_states: dict) -> dict:
    """Score system states against every reviewed case.

    `system_states` maps case id to the system's verdict
    string. A reviewed case with no recorded system state is
    counted as unrun and stays out of the denominators.
    """
    reviewed = store.reviewed_case_ids()
    scored = []
    disputed = []
    unrun = []
    for case_id in reviewed:
        reference, is_disputed = reference_for(store, case_id)
        if is_disputed:
            disputed.append(case_id)
            continue
        if case_id not in system_states:
            unrun.append(case_id)
            continue
        scored.append((case_id, system_states[case_id], reference))

    def count(pred):
        return sum(1 for _, sys_state, ref in scored if pred(sys_state, ref))

    total = len(scored)
    metrics = {
        "accuracy": _metric(
            count(lambda s, r: s == r), total),
        "false_verification_rate": _metric(
            count(lambda s, r: s == "VERIFIED" and r != "VERIFIED"),
            count(lambda s, r: r != "VERIFIED")),
        "false_refusal_rate": _metric(
            count(lambda s, r: s in ABSTENTIONS and r == "VERIFIED"),
            count(lambda s, r: r == "VERIFIED")),
        "ambiguity_detection": _metric(
            count(lambda s, r: s == "AMBIGUOUS" and r == "AMBIGUOUS"),
            count(lambda s, r: r == "AMBIGUOUS")),
        "unsupported_claim_rate": _metric(
            count(lambda s, r: s == "VERIFIED" and r in ABSTENTIONS),
            total),
    }
    return {
        "reviewed_cases": len(reviewed),
        "scored_cases": total,
        "reference_disputed_cases": len(disputed),
        "reviewed_but_unrun_cases": len(unrun),
        "metrics": metrics,
    }


def load_store() -> ReviewStore:
    manifest = json.loads((HERE / "manifest.json").read_text())
    holdout = {c["id"] for c in manifest["cases"] if c["split"] == "holdout"}
    data = json.loads((HERE / "review_records.json").read_text())
    return ReviewStore.from_json(data, holdout_ids=holdout)


def main() -> int:
    store = load_store()
    result = score_reviewed_cases(store, {})
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
