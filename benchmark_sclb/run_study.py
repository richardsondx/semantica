"""The live 3-arm study driver for SCLB-100.

Runs the standardized prompts from arm_runner.py over the
populated readings-shaped cases (the two controls and the
two dev readings fixtures), through the project's stored
OpenRouter credential route, and scores the raw outputs:

- every arm: the reply must name the expected winning
  reading;
- AI + Lean: the reply must also carry Lean code that
  type-checks with no sorry;
- AI + Semantica: the reply must also carry a model
  expression that the kernel proves equivalent to the
  expected reading over the case domain.

Raw outputs are stored verbatim in arm_outputs/. Scores
are computed by benchmark_sclb/stats.py. Nothing is
fabricated: a failed call is recorded as an error and
scores as incorrect. This is the pilot run over the
populated cases, not the full 100-case study.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import (add_surrogate_to_request,  # noqa: E402
                                 read_json_response)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmark_sclb.arm_runner import (ARM_INSTRUCTIONS, MODEL,  # noqa: E402
                                       TOKEN_BUDGET, build_prompt)
from benchmark_sclb.stats import paired_table, wilson_interval  # noqa: E402
from semantica.kernel import check_equivalence  # noqa: E402
from semantica.parser import parse_model_text  # noqa: E402
from semantica.sir import Domain  # noqa: E402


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
    cases = [
        {"id": "sclb-001", "source": PROVISION,
         "readings": {k: str(v) for k, v in READINGS.items()},
         "domain": load_readings()[PROVISION]["domain"].to_json(),
         "expected": "SCC-contextual"},
        {"id": "sclb-002", "source": bell.PROVISION,
         "readings": {k: str(v) for k, v in bell.READINGS.items()},
         "domain": bell.DOMAIN.to_json(),
         "expected": "SCC-scheme-licensed"},
    ]
    for fid in ("sclb-003", "sclb-091"):
        fx = json.loads((ROOT / "benchmark_sclb" / "cases"
                         / f"{fid}.json").read_text())
        cases.append({"id": fid, "source": fx["source"],
                      "readings": fx["readings"],
                      "domain": fx["domain"],
                      "expected": fx["expected_stage2"]})
    return cases


def _call(prompt: str) -> str:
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


def _names_expected(reply: str, expected: str) -> bool:
    if not isinstance(reply, str):
        return False
    head = reply.strip().splitlines()[0] if reply.strip() else ""
    return expected in head or expected in reply[:200]


def _lean_check(reply: str) -> bool:
    if not isinstance(reply, str) or "```" not in reply:
        return False
    blocks = reply.split("```")
    code = None
    for i in range(1, len(blocks), 2):
        chunk = blocks[i]
        if chunk.startswith("lean"):
            code = chunk[4:]
            break
        if code is None:
            code = chunk
    if not code or "sorry" in code or "admit" in code:
        return False
    lean = Path.home() / ".elan" / "bin" / "lean"
    if not lean.exists():
        return False
    with tempfile.NamedTemporaryFile(
            "w", suffix=".lean", delete=False) as fh:
        fh.write(code)
        path = fh.name
    try:
        proc = subprocess.run([str(lean), path], capture_output=True,
                              text=True, timeout=120)
        return proc.returncode == 0 \
            and "sorry" not in (proc.stdout + proc.stderr)
    except Exception:
        return False


def _semantica_check(reply: str, case: dict) -> bool:
    if not isinstance(reply, str):
        return False
    domain = Domain.from_json(case["domain"])
    expected = parse_model_text(case["readings"][case["expected"]])
    for line in reply.replace("`", " ").splitlines():
        line = line.strip()
        if not line or "=" not in line and "≥" not in line \
                and ">" not in line and "∧" not in line:
            continue
        try:
            expr = parse_model_text(line)
        except Exception:
            continue
        try:
            if check_equivalence(expected, expr, domain).state \
                    == "VERIFIED":
                return True
        except Exception:
            continue
    return False


def score(case: dict, arm: str, reply) -> bool:
    named = _names_expected(reply, case["expected"])
    if arm == "ai_alone":
        return named
    if arm == "ai_plus_lean":
        return named and _lean_check(reply)
    if arm == "ai_plus_semantica":
        return named and _semantica_check(reply, case)
    return False


def main() -> int:
    cases = study_cases()
    out_dir = ROOT / "benchmark_sclb" / "arm_outputs"
    out_dir.mkdir(exist_ok=True)
    raw = {}
    latest = out_dir / "latest.json"
    if latest.exists():
        raw = json.loads(latest.read_text())
    scores = {}
    for case in cases:
        raw.setdefault(case["id"], {})
        scores[case["id"]] = {}
        for arm in ARM_INSTRUCTIONS:
            if arm in raw[case["id"]]:
                reply = raw[case["id"]][arm]
            else:
                prompt = build_prompt(case, arm)
                try:
                    reply = _call(prompt)
                except Exception as exc:  # recorded, never hidden
                    reply = {"error": f"{type(exc).__name__}: {exc}"}
                raw[case["id"]][arm] = reply
                latest.write_text(json.dumps(raw, indent=1),
                                  encoding="utf-8")
            scores[case["id"]][arm] = score(case, arm, reply)
            print(case["id"], arm, scores[case["id"]][arm],
                  flush=True)
    arms = list(ARM_INSTRUCTIONS)
    summary = {"model": MODEL, "cases": len(cases),
               "per_arm": {}, "paired": {}}
    for arm in arms:
        wins = sum(1 for c in cases if scores[c["id"]][arm])
        lo, hi = wilson_interval(wins, len(cases))
        summary["per_arm"][arm] = {
            "correct": wins, "of": len(cases),
            "wilson95": [round(lo, 3), round(hi, 3)]}
    for a, b in (("ai_alone", "ai_plus_semantica"),
                 ("ai_plus_lean", "ai_plus_semantica"),
                 ("ai_alone", "ai_plus_lean")):
        table = paired_table(
            [scores[c["id"]][a] for c in cases],
            [scores[c["id"]][b] for c in cases])
        summary["paired"][f"{a} vs {b}"] = table
    (out_dir / "scores.json").write_text(
        json.dumps({"scores": scores, "summary": summary},
                   indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
