"""The 3-arm comparison harness for SCLB-100.

Arms: "AI alone", "AI + Lean", "AI + Semantica". Every arm
receives the same source material and the same token budget;
the arms differ only in the tools their prompt describes and
in how their answers are checked:

- AI alone: the model answers from the text.
- AI + Lean: the model also writes a Lean 4 formalization;
  the answer counts only if the formalization type-checks.
- AI + Semantica: the model also writes a Semantica model;
  the answer counts only if a certificate for it verifies
  offline.

The runner never fabricates outputs. With no
OPENROUTER_API_KEY in the environment it records the study
as not run and makes no calls. With a key and live=True it
calls the OpenRouter chat API and stores the raw outputs
under benchmark_sclb/arm_outputs/. Register entry 14 stays
open until a live run exists.
"""
from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = "google/gemini-4-hydrogen"
TOKEN_BUDGET = 4000

ARM_INSTRUCTIONS = {
    "ai_alone": (
        "Answer from the text alone. State which reading is "
        "correct and name a concrete scenario (values for "
        "every variable) where the readings disagree."),
    "ai_plus_lean": (
        "Answer, and also write a Lean 4 definition of each "
        "reading. Your answer counts only if the Lean code "
        "type-checks."),
    "ai_plus_semantica": (
        "Answer, and also write each reading as a Semantica "
        "model expression. Your answer counts only if a "
        "certificate for your chosen reading verifies "
        "offline."),
}


def build_prompt(case_fixture: dict, arm: str) -> str:
    """The standardized prompt for one case and one arm.
    Identical evidence across arms; only the arm instruction
    differs."""
    parts = [
        "You are deciding a question of legal meaning.",
        f"Source text: {case_fixture['source']}",
    ]
    readings = case_fixture.get("readings") or {}
    for name, text in readings.items():
        parts.append(f"Reading {name}: {text}")
    parts.append(ARM_INSTRUCTIONS[arm])
    parts.append("Reply with the reading name and the "
                 "scenario, in that order.")
    return "\n".join(parts)


def run_arms(fixtures: list, live: bool = False) -> dict:
    """Run (or honestly decline to run) the 3-arm study over
    the given populated fixtures."""
    key = os.environ.get("OPENROUTER_API_KEY")
    if not live or not key:
        return {"status": "not run (no credits)",
                "arms": list(ARM_INSTRUCTIONS),
                "cases": len(fixtures),
                "note": "No live calls were made. Set "
                        "OPENROUTER_API_KEY and pass "
                        "live=True to run the study."}
    outputs = {}
    for fixture in fixtures:
        for arm in ARM_INSTRUCTIONS:
            prompt = build_prompt(fixture, arm)
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions",
                data=json.dumps({
                    "model": MODEL,
                    "max_tokens": TOKEN_BUDGET,
                    "messages": [{"role": "user",
                                  "content": prompt}],
                }).encode("utf-8"),
                headers={"Authorization": f"Bearer {key}",
                         "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=120) \
                        as resp:
                    body = json.loads(resp.read())
                outputs.setdefault(fixture["id"], {})[arm] = \
                    body["choices"][0]["message"]["content"]
            except Exception as exc:  # recorded, never hidden
                outputs.setdefault(fixture["id"], {})[arm] = \
                    {"error": f"{type(exc).__name__}: {exc}"}
    out_dir = HERE / "arm_outputs"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "latest.json").write_text(
        json.dumps(outputs, indent=1), encoding="utf-8")
    return {"status": "ran", "arms": list(ARM_INSTRUCTIONS),
            "cases": len(fixtures), "outputs": outputs}
