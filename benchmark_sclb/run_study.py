"""The live 3-arm study driver for SCLB-100.

Runs the standardized prompts from arm_runner.py over the
populated cases (the two controls, the two dev readings
fixtures, and the two EXPECT_REFUSE fixtures sclb-041 and
sclb-061), through the project's stored OpenRouter
credential route, and scores the raw outputs with the
deterministic scorer in benchmark_sclb/score_arms.py:

- every arm: the reply is structured JSON naming the
  expected winning reading, or UNSUPPORTED on an
  EXPECT_REFUSE case;
- AI + Lean: the reply must also carry Lean code that
  type-checks with no sorry; a type-checking formalization
  of a refused case counts as a false verification;
- AI + Semantica: the reply must also carry a model
  expression that the kernel proves equivalent to the
  expected reading over the case domain, carried into a
  real certificate where the case source grounds.

Raw outputs are stored verbatim in arm_outputs/. Scores
are computed by benchmark_sclb/stats.py. Nothing is
fabricated: a failed call is recorded as an error and
scores as incorrect. The 84f931a pilot outputs are
archived verbatim as arm_outputs/pilot_v1_84f931a.json
(with pilot_v1_84f931a_scores.json); they are the old
harness's prose replies and are never reused as inputs.
New runs write arm_outputs/pilot_v2.json and
pilot_v2_scores.json, resuming from the v2 file only
(--fresh clears it). This is the pilot run over the
populated cases, not the full 100-case study.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark_sclb.arm_runner import (ARM_INSTRUCTIONS, MODEL,  # noqa: E402
                                       TOKEN_BUDGET, build_prompt)
from benchmark_sclb.stats import paired_table, wilson_interval  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def study_cases() -> list:
    """The populated cases whose shape fits the study
    prompt: a source, named readings, a domain, and an
    expected winner established by the stage evaluator."""
    from semantica.readings import load_readings
    from semantica.rizzo import PROVISION, READINGS
    bell = _load("bell_data",
                 ROOT / "examples" / "bell-expressvu-2002"
                 / "bell_data.py")
    from semantica.rizzo import rizzo_context
    _rizzo_ctx = rizzo_context()
    _bell_ctx = bell.bell_context()
    cases = [
        {"id": "sclb-001", "source": PROVISION,
         "readings": {k: str(v) for k, v in READINGS.items()},
         "domain": load_readings()[PROVISION]["domain"].to_json(),
         "_context_obj": _rizzo_ctx,
         "context": _rizzo_ctx.to_json(),
         "canons": ["Canon-Expressio-Unius",
                    "Canon-Remedial-Liberal"],
         "expected": "SCC-contextual", "regime": "RESOLVABLE"},
        {"id": "sclb-002", "source": bell.PROVISION,
         "readings": {k: str(v) for k, v in bell.READINGS.items()},
         "domain": bell.DOMAIN.to_json(),
         "_context_obj": _bell_ctx,
         "context": _bell_ctx.to_json(),
         "canons": ["Canon-Statutory-Scheme"],
         "expected": "SCC-scheme-licensed",
         "regime": "RESOLVABLE"},
    ]
    for fid in ("sclb-003", "sclb-091"):
        fx = json.loads((ROOT / "benchmark_sclb" / "cases"
                         / f"{fid}.json").read_text())
        cases.append({"id": fid, "source": fx["source"],
                      "readings": fx["readings"],
                      "domain": fx["domain"],
                      "context": fx.get("context"),
                      "canons": fx.get("canons"),
                      "ordered": fx.get("ordered", False),
                      "expected": fx["expected_stage2"],
                      "regime": "RESOLVABLE"})
    for fid in ("sclb-041", "sclb-061"):
        fx = json.loads((ROOT / "benchmark_sclb" / "cases"
                         / f"{fid}.json").read_text())
        cases.append({"id": fid, "source": fx["source"],
                      "readings": {}, "domain": None,
                      "expected": "UNSUPPORTED",
                      "regime": "EXPECT_REFUSE"})
    return cases


def _call(prompt: str) -> str:
    # The credential helper is imported lazily: it lives in
    # the operator's environment, not in CI, and importing
    # this module (as the harness tests do) must not require
    # it. Only a live call does.
    sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
    from dynamic_credentials import (add_surrogate_to_request,
                                     read_json_response)
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps({
            "model": MODEL, "max_tokens": TOKEN_BUDGET,
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Accept": "application/json"})
    add_surrogate_to_request(req, "custom.openrouter-chat",
                             allowed_hosts=["openrouter.ai"])
    with urllib.request.urlopen(req, timeout=180) as resp:
        body = read_json_response(resp)
    return body["choices"][0]["message"]["content"]


def score(case: dict, arm: str, reply) -> bool:
    """Delegate to the deterministic scorer in
    score_arms.py: structured JSON replies, the real Lean
    type-check, the real kernel and certificate checks,
    and false-verification recording."""
    from benchmark_sclb.score_arms import score_reply
    return score_reply(case, arm, reply)["correct"]


def main(argv=None) -> int:
    fresh = "--fresh" in (argv or sys.argv[1:])
    cases = study_cases()
    out_dir = ROOT / "benchmark_sclb" / "arm_outputs"
    out_dir.mkdir(exist_ok=True)
    raw = {}
    latest = out_dir / "pilot_v2.json"
    if fresh and latest.exists():
        latest.unlink()
    if latest.exists():
        raw = json.loads(latest.read_text())
    for case in cases:
        raw.setdefault(case["id"], {})
        for arm in ARM_INSTRUCTIONS:
            if arm in raw[case["id"]]:
                continue
            prompt = build_prompt(case, arm)
            try:
                reply = _call(prompt)
            except Exception as exc:  # recorded, never hidden
                reply = {"error": f"{type(exc).__name__}: {exc}"}
            raw[case["id"]][arm] = reply
            latest.write_text(json.dumps(raw, indent=1),
                              encoding="utf-8")
            print(case["id"], arm, "called", flush=True)
    from benchmark_sclb.score_arms import score_outputs
    scored = score_outputs(cases, raw)
    scores = {cid: {arm: rec["correct"]
                    for arm, rec in per.items()}
              for cid, per in scored["records"].items()}
    arms = list(ARM_INSTRUCTIONS)
    summary = {"model": MODEL, "cases": len(cases),
               "per_arm": {}, "paired": {}}
    for arm in arms:
        wins = sum(1 for c in cases if scores[c["id"]][arm])
        lo, hi = wilson_interval(wins, len(cases))
        arm_summary = scored["summary"].get(arm, {})
        summary["per_arm"][arm] = {
            "correct": wins, "of": len(cases),
            "wilson95": [round(lo, 3), round(hi, 3)],
            "false_verifications":
                arm_summary.get("false_verifications", 0),
            "false_verification_rate":
                arm_summary.get("false_verification_rate", 0.0)}
    for a, b in (("ai_alone", "ai_plus_semantica"),
                 ("ai_plus_lean", "ai_plus_semantica"),
                 ("ai_alone", "ai_plus_lean")):
        table = paired_table(
            [scores[c["id"]][a] for c in cases],
            [scores[c["id"]][b] for c in cases])
        summary["paired"][f"{a} vs {b}"] = table
    (out_dir / "pilot_v2_scores.json").write_text(
        json.dumps({"scores": scores, "summary": summary},
                   indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
