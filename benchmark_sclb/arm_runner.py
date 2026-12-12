"""The 3-arm comparison harness for SCLB-100.

Arms: "AI alone", "AI + Lean", "AI + Semantica". Every arm
receives the same source material and the same token budget;
the arms differ only in the tools their prompt describes and
in how their answers are checked:

- AI alone: the model answers from the text.
- AI + Lean: the model also writes a Lean 4 formalization;
  the answer counts only if the formalization type-checks
  (scored by benchmark_sclb/score_arms.py, which also records
  when Lean type-checks a formalization that is semantically
  wrong: a false verification).
- AI + Semantica: the model also writes a Semantica model
  expression, in the syntax the prompt now teaches. The
  model never mints a certificate: Semantica's own engine
  parses the expression, checks it with the kernel, and
  issues and verifies the SHA-256 certificate offline
  (benchmark_sclb/score_arms.py).

The Dec 12, 2026 pilot run (commit 84f931a) scored AI +
Semantica 0 of 4 for harness reasons, not legal ones: the
prompt never specified Semantica's expression syntax (a
custom DSL is not in any pretraining data), it told the
model its answer counted only if a certificate verified
while also telling it to reply with only a reading name and
a scenario, and build_prompt omitted the cases' context
(sclb-091 lost its factual matrix, and every arm rightly
complained the schedule was missing). The fixes, all in
this file and score_arms.py:

1. build_prompt serializes the full case evidence (source,
   readings, domain, context siblings, canons, authority)
   identically for all three arms.
2. Every arm replies in one structured JSON format; the
   Semantica arm's instruction carries the expression
   syntax reference below and no certificate demand.
3. The study selection includes EXPECT_REFUSE cases
   (sclb-041, sclb-061), where the arms' false-verification
   behaviour is the measured contrast.

The runner never fabricates outputs. With no
OPENROUTER_API_KEY in the environment it records the study
as not run and makes no calls. With a key and live=True it
calls the OpenRouter chat API and stores the raw outputs
under benchmark_sclb/arm_outputs/. The archived outputs
from 84f931a are the old harness's record and are not
overwritten by tests or by the scorer.
"""
from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = "google/gemini-4-hydrogen"
TOKEN_BUDGET = 4000

# The concise Semantica expression syntax the Semantica arm
# is taught in its prompt. Semantica is a custom DSL; a
# model cannot be expected to know it untaught.
SEMANTICA_SYNTAX_REFERENCE = """Semantica model syntax reference:
- Boolean operators: a ∧ b (and), a ∨ b (or), ¬a (not); variables are bare names.
- Comparisons: x >= n, x > n, x <= n, x < n, x == n, x != n (the unicode forms ≥, ≤, ≠ also parse).
- Enum literals: var = #label, where #label is one of the domain's declared enum values.
- Modalities: must(expr), may(expr), must_not(expr) wrap an expression with its deontic force.
- Exceptions and defaults: unless(condition, default) and decide(...) mark a prioritized default.
- Use only variables and enum labels declared in the domain below; never invent a variable.
- If an open-textured standard (for example "reasonable" or "undue hardship") controls the outcome, do not invent a numeric threshold for it: answer UNSUPPORTED.
- Write exactly one expression for your chosen reading in the semantica_expr field.
- Do not compute, invent, or include any certificate or hash: Semantica's engine issues and verifies the certificate offline from your expression."""

_JSON_FORMAT = (
    'Reply with a single JSON object and nothing else: '
    '{"reading": <the name of the correct reading, or '
    '"UNSUPPORTED">, "scenario": {<variable>: <value>, ...} '
    'naming a concrete scenario where the readings disagree, '
    'or "UNSUPPORTED"}')

ARM_INSTRUCTIONS = {
    "ai_alone": (
        "Answer from the text and the evidence below alone. "
        + _JSON_FORMAT + "."),
    "ai_plus_lean": (
        "Answer, and also write a Lean 4 definition of your "
        "chosen reading. Your answer counts only if the Lean "
        "code type-checks with no sorry. " + _JSON_FORMAT
        + ', plus "lean_code": <your Lean 4 code as a string, '
        'or null>. '
        "If an open-textured standard (for example "
        "\"reasonable\") controls the outcome and no exact "
        "formalization is faithful to the text, answer "
        "UNSUPPORTED rather than inventing a threshold, and "
        "set lean_code to null when you answer UNSUPPORTED."),
    "ai_plus_semantica": (
        "Answer, and also write your chosen reading as a "
        "Semantica model expression. " + _JSON_FORMAT
        + ', plus "semantica_expr": <your Semantica '
        "expression as a string, or null>. Set semantica_expr "
        "to null when you answer UNSUPPORTED.\n"
        + SEMANTICA_SYNTAX_REFERENCE),
}

# The study selection: the populated RESOLVABLE readings
# cases plus the populated EXPECT_REFUSE cases. The contrast
# on EXPECT_REFUSE (Lean compiles an invented threshold;
# Semantica refuses open texture) is half the study.
STUDY_CASE_IDS = ("sclb-001", "sclb-002", "sclb-003",
                  "sclb-091", "sclb-041", "sclb-061")


def load_study_fixtures(ids=STUDY_CASE_IDS) -> list:
    """Load the study fixtures from cases/ joined with the
    manifest's pre-registered regimes, normalized to the
    shape build_prompt and score_arms consume: {id, source,
    readings, domain, context, canons, authority, expected,
    regime}. The two adapter controls (sclb-001, sclb-002)
    carry only a source in their fixture files; run_study.py
    enriches them from their example modules at live-run
    time. No holdout entry is read or modified here."""
    manifest = json.loads((HERE / "manifest.json").read_text())
    regimes = {c["id"]: c.get("expected_regime")
               for c in manifest["cases"]}
    fixtures = []
    for fid in ids:
        fx = json.loads((HERE / "cases" / f"{fid}.json")
                        .read_text())
        regime = regimes.get(fid) or (
            "EXPECT_REFUSE" if fx.get("kind") == "refuse"
            else "RESOLVABLE")
        expected = fx.get("expected_stage2") or (
            "UNSUPPORTED" if regime == "EXPECT_REFUSE" else None)
        fixtures.append({
            "id": fid, "source": fx["source"],
            "readings": fx.get("readings") or {},
            "domain": fx.get("domain"),
            "context": fx.get("context"),
            "canons": fx.get("canons"),
            "authority": fx.get("authority") or fx.get("graph"),
            "dates": fx.get("dates"),
            "expected": expected, "regime": regime,
        })
    return fixtures


def _serialize_context(context) -> list:
    """Serialize a fixture context (StatutoryContext /
    DocumentContext JSON) into prompt lines: the primary
    text, every sibling with its id and role, declared
    exclusions, and scopes. This is the evidence whose
    omission sank sclb-091 in the pilot run."""
    lines = []
    if not isinstance(context, dict):
        return lines
    lines.append(f"Context kind: {context.get('kind')}")
    primary = context.get("primary") or {}
    if primary.get("text"):
        lines.append(f"Context primary ({primary.get('id')}): "
                     f"{primary['text']}")
    for sib in context.get("siblings") or []:
        lines.append(
            f"Context sibling ({sib.get('id')}, role "
            f"{sib.get('role')}): {sib.get('text')}")
    for exc in context.get("exclusions_declared") or []:
        lines.append(f"Declared exclusion: {exc}")
    scopes = context.get("scopes") or {}
    for name, scope in scopes.items():
        if scope:
            lines.append(f"Context scope {name}: "
                         f"{json.dumps(scope, sort_keys=True)}")
    return lines


def build_prompt(case_fixture: dict, arm: str) -> str:
    """The standardized prompt for one case and one arm.
    Identical evidence across arms (source, readings,
    domain, context siblings, canons, authority); only the
    arm instruction differs."""
    parts = [
        "You are deciding a question of legal meaning.",
        f"Source text: {case_fixture['source']}",
    ]
    readings = case_fixture.get("readings") or {}
    for name, text in readings.items():
        parts.append(f"Reading {name}: {text}")
    domain = case_fixture.get("domain")
    if domain:
        parts.append("Domain (the only variables and enum "
                     "labels you may use): "
                     + json.dumps(domain, sort_keys=True))
    parts.extend(_serialize_context(case_fixture.get("context")))
    canons = case_fixture.get("canons")
    if canons:
        parts.append("Canons that apply: " + ", ".join(canons))
    authority = case_fixture.get("authority")
    if authority:
        parts.append("Authority (precedent graph): "
                     + json.dumps(authority, sort_keys=True))
    dates = case_fixture.get("dates")
    if dates:
        parts.append("Dates (query dates for the authority "
                     "graph): "
                     + json.dumps(dates, sort_keys=True))
    parts.append(ARM_INSTRUCTIONS[arm])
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
