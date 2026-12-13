"""Paired descriptive metrics on archived replies. No external services."""
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).parent / "arm_outputs"


def metrics():
    raw = json.loads((ROOT / "pilot_v2.json").read_text())
    scores = json.loads((ROOT / "pilot_v2_rescore.json").read_text())["records"]
    assert set(raw) == set(scores)
    report = {}
    for arm in ("ai_alone", "ai_plus_lean", "ai_plus_semantica"):
        rows = [group[arm] for group in scores.values()]
        report[arm] = dict(n=len(rows), correct=sum(r["correct"] for r in rows),
                           abstentions=sum(r["abstained"] for r in rows),
                           false_verifications=sum(r["false_verification"] for r in rows),
                           median_response_chars=median(len(group[arm]) for group in raw.values()))
    attempted = [r["ai_plus_semantica"] for r in scores.values()
                 if not r["ai_plus_semantica"]["abstained"]]
    wrong = [r for r in attempted if not r["reading_correct"]]
    right = [r for r in attempted if r["reading_correct"]]
    report["formal_checks"] = dict(
        wrong_readings=len(wrong), wrong_refuted=sum(r.get("kernel_state") == "REFUTED" for r in wrong),
        right_readings=len(right), right_refuted=sum(r.get("kernel_state") == "REFUTED" for r in right),
        issued_verified_certificates=sum(r.get("certificate") is True for r in attempted),
        attempted=len(attempted))
    return report


if __name__ == "__main__":
    print(json.dumps(metrics(), indent=2))
