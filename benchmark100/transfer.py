"""Compare a number-presence heuristic and strict certificates on paired edits."""
import json
import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from semantica.certificate import build_certificate, verify_certificate
from semantica.grounding import UnsupportedSource, interpret_source
from semantica.parser import parse_model_text


def synthetic():
    for role, low, high in [("member", 19, 41), ("worker", 21, 60),
                            ("individual", 16, 29), ("applicant", 23, 52)]:
        for left, op in [("at least", ">="), ("over", ">")]:
            for right, end in [("under", "<"), ("at most", "<=")]:
                text = f"The {role} is {left} {low} but {right} {high} years of age."
                good = f"age {op} {low} ∧ age {end} {high}"
                yield dict(text_en=text, faithful_model=good, mutations=[
                    good.replace(op, ">" if op == ">=" else ">="),
                    good.replace(end, "<" if end == "<=" else "<="),
                    good.split(" ∧")[0], good.replace("∧", "∨")])


def measure(rows):
    counts = {k: dict(accepted=0, refused=0, refuted=0)
              for k in ("good", "bad", "baseline_good", "baseline_bad")}
    for row in rows:
        text = row["text_en"]
        try:
            ref = interpret_source(text)
        except UnsupportedSource:
            ref = None
        for kind, model in [("good", row["faithful_model"])] + [
                ("bad", m) for m in row["mutations"]]:
            numbers = set(re.findall(r"\d+", text))
            matches = bool(numbers) and numbers == set(re.findall(r"\d+", model))
            counts["baseline_" + kind]["accepted" if matches else "refused"] += 1
            state = "UNSUPPORTED"
            if ref:
                cert = build_certificate(text, ref, parse_model_text(model), model)
                if not verify_certificate(cert, text)[0]:
                    raise ValueError("certificate replay failed")
                state = cert["result"]["state"]
            counts[kind][{"VERIFIED": "accepted", "REFUTED": "refuted"}.get(state, "refused")] += 1
    return counts


if __name__ == "__main__":
    corpus = json.loads(Path(__file__).with_name("provisions100.json").read_text())
    real = [r for r in corpus["provisions"] if r.get("faithful_model") and r.get("mutations")]
    report = dict(synthetic=measure(synthetic()), development=measure(real))
    print(json.dumps(report, indent=2))
    raise SystemExit(int(any(r["bad"]["accepted"] for r in report.values())))
