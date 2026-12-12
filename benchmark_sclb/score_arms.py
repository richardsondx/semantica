"""The deterministic arm scorer for the SCLB 3-arm study.

The models' replies are structured JSON (see arm_runner.py):
{"reading": <name or "UNSUPPORTED">, "scenario": {...} or
"UNSUPPORTED", plus "lean_code" for ai_plus_lean and
"semantica_expr" for ai_plus_semantica}. This module grades
a reply offline, with the real verifiers in the loop:

- ai_alone: the chosen reading must be the expected one
  (or UNSUPPORTED on an EXPECT_REFUSE case), and a supplied
  scenario must actually separate the readings.
- ai_plus_lean: the model's lean_code must type-check with
  the real Lean binary (tools/lean_bridge.py), no sorry.
  Accuracy and false verification are recorded separately:
  a formalization that type-checks but is semantically
  wrong, or that formalizes an invented threshold on an
  EXPECT_REFUSE case, is a false verification. Lean has no
  way to refuse open texture, so this is where it shows.
- ai_plus_semantica: the model's semantica_expr is parsed
  with semantica.parser, checked with
  semantica.kernel.check_equivalence against the expected
  reading over the declared domain, cross-checked against
  the context/canons selection where the fixture carries
  them, and, where the case source grounds, carried into a
  real certificate: semantica.certificate.build_certificate
  plus verify_certificate, offline, SHA-256 anchored. On
  EXPECT_REFUSE cases the grounding itself refuses the
  open-textured source, so no certificate can issue and a
  guessed expression is rejected, never verified: the
  false-verification rate for this arm is measured, and on
  refused sources it is zero by construction of the engine,
  not by the model's politeness.

Scoped-model fixtures (sclb-003, sclb-091) declare their
readings over a hand-built domain; their natural-language
sources do not ground to that domain, so no certificate
can issue for them (verify_certificate re-grounds the
source and would reject it). For those cases the kernel
equivalence verdict is the verification, and the result
records certificate="not issuable for this fixture" with
the reason, rather than pretending a certificate exists.

Nothing here calls a network or an LLM.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from semantica.canons import apply_canons  # noqa: E402
from semantica.certificate import (build_certificate,  # noqa: E402
                                   verify_certificate)
from semantica.compositional import (  # noqa: E402
    interpret_source_compositional)
from semantica.context import (DocumentContext,  # noqa: E402
                               StatutoryContext)
from semantica.grounding import UnsupportedSource  # noqa: E402
from semantica.kernel import check_equivalence  # noqa: E402
from semantica.parser import parse_model_text  # noqa: E402
from semantica.sir import Domain  # noqa: E402
from tools.lean_bridge import lean_binary, typecheck  # noqa: E402

ARMS = ("ai_alone", "ai_plus_lean", "ai_plus_semantica")


def parse_reply(reply) -> dict | None:
    """Extract the structured JSON reply. Accepts a dict
    (already structured) or a raw model reply string, with
    or without a code fence. Returns None when no JSON
    object with a 'reading' field can be found: the old
    harness's prose replies score as unparseable, not as
    silently reinterpreted."""
    if isinstance(reply, dict):
        return reply if "reading" in reply else None
    if not isinstance(reply, str):
        return None
    text = reply.strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        obj = json.loads(text[start:end + 1])
    except Exception:
        return None
    return obj if isinstance(obj, dict) and "reading" in obj \
        else None


def normalize_case(case: dict) -> dict:
    """Fill regime/expected defaults from the case's own
    fields: EXPECT_REFUSE when the fixture kind is refuse
    or the expected answer is UNSUPPORTED."""
    out = dict(case)
    regime = out.get("regime") or (
        "EXPECT_REFUSE" if out.get("kind") == "refuse"
        or out.get("expected") == "UNSUPPORTED"
        else "RESOLVABLE")
    out["regime"] = regime
    if not out.get("expected"):
        out["expected"] = out.get("expected_stage2") or (
            "UNSUPPORTED" if regime == "EXPECT_REFUSE" else None)
    return out


def _scenario_separates(case: dict, scenario) -> bool | None:
    """Evaluate the expected reading and the others at the
    supplied scenario world: it separates them when the
    expected reading's truth value differs from at least
    one other reading's there. None when the scenario
    cannot be evaluated (not a world, or no readings)."""
    readings = case.get("readings") or {}
    if not isinstance(scenario, dict) or not scenario \
            or len(readings) < 2:
        return None
    expected = case["expected"]
    if expected not in readings:
        return None
    try:
        values = {name: parse_model_text(text).evaluate(scenario)
                  for name, text in readings.items()}
    except Exception:
        return None
    return any(v != values[expected]
               for name, v in values.items() if name != expected)


def _context_obj(case: dict):
    """The case's context as an object: a live object when
    the caller supplied one (_context_obj, the control
    cases), else built from the fixture's context JSON."""
    if case.get("_context_obj") is not None:
        return case["_context_obj"]
    ctx = case.get("context")
    if isinstance(ctx, dict):
        cls = DocumentContext if ctx.get("kind") == "contract" \
            else StatutoryContext
        return cls.from_json(ctx)
    return None


def _is_trivial_stub(lean_code) -> bool:
    """A trivial unsupported-only stub: declarations that
    name an 'unsupported' marker and nothing else. The
    syntactic boundary is explicit: the code contains no
    digits and no arithmetic or boolean-operator tokens, so
    it cannot state a threshold or a rule. Anything richer
    that compiles beside an abstention is treated as a
    substantive formalization."""
    if not lean_code or not isinstance(lean_code, str):
        return True
    if any(ch.isdigit() for ch in lean_code):
        return False
    return not any(tok in lean_code for tok in
                   ("+", "*", "≤", "≥", "&&", "||", "→"))


def _lean_check(lean_code) -> tuple[bool, str]:
    if not lean_code or not isinstance(lean_code, str):
        return False, "no lean_code in the reply"
    if "sorry" in lean_code or "admit" in lean_code:
        return False, "lean_code contains sorry/admit"
    binary = lean_binary()
    if not binary:
        return False, "no Lean binary available"
    with tempfile.NamedTemporaryFile(
            "w", suffix=".lean", delete=False) as fh:
        fh.write(lean_code)
        path = Path(fh.name)
    try:
        ok, out = typecheck(binary, path)
        return ok, out[:200] if not ok else "type-checks"
    finally:
        path.unlink(missing_ok=True)


def _certificate_check(case: dict, expr, expr_text: str):
    """Try to carry the model's expression into a real
    certificate: ground the source with its context and
    canons, build the certificate, verify it offline.
    Returns (verified_or_None, note): None when no
    certificate can issue for this case (the scoped-model
    fixtures), with the reason in the note."""
    ctx = _context_obj(case)
    try:
        interp = interpret_source_compositional(
            case["source"], context=ctx,
            canons=case.get("canons") or None)
    except UnsupportedSource as exc:
        return None, f"source does not ground: {exc}"
    except Exception as exc:
        return None, f"source does not ground: {exc}"
    try:
        cert = build_certificate(case["source"], interp, expr,
                                 expr_text, context=ctx)
    except Exception as exc:
        return None, f"certificate does not build: {exc}"
    ok, problems = verify_certificate(cert)
    note = (f"certificate {cert['certificate_id'][:12]}… "
            f"state {cert['result']['state']}, offline "
            f"verification {'passed' if ok else problems}")
    if not ok:
        # A certificate that fails offline replay is a real
        # failure, not an inapplicability.
        return False, note
    if cert["result"]["state"] != "VERIFIED":
        # The certificate honestly documents a non-verified
        # state (the scoped-model fixtures: the grounded
        # reference lives in a different domain than the
        # fixture's declared readings, so no VERIFIED
        # certificate can issue for them). Not issuable as a
        # verification here; the kernel verdict stands.
        return None, note
    return True, note


def _score_semantica(case: dict, parsed: dict, abstained: bool,
                     result: dict) -> dict:
    # The engine's own refusal is the ground truth for open
    # texture: if the source does not ground, the only
    # correct answer is UNSUPPORTED, and no guessed
    # expression can be verified.
    try:
        interpret_source_compositional(case["source"])
        source_grounds = True
    except UnsupportedSource:
        source_grounds = False
    expr_text = parsed.get("semantica_expr")
    if isinstance(expr_text, str) and expr_text.strip() \
            in ("", "UNSUPPORTED"):
        # The literal UNSUPPORTED in the expression field is
        # the abstention restated, not a guessed expression.
        expr_text = None
    if case["regime"] == "EXPECT_REFUSE" or not source_grounds:
        result["correct"] = abstained and not expr_text
        if expr_text:
            result["reasons"].append(
                "the source is open-textured and Semantica "
                "refuses it; a guessed expression is rejected, "
                "never verified")
        else:
            result["reasons"].append(
                "abstained on a source Semantica refuses")
        return result
    if abstained or not expr_text:
        result["reasons"].append("no semantica_expr to verify")
        return result
    domain = Domain.from_json(case["domain"])
    readings = case["readings"]
    try:
        expr = parse_model_text(expr_text)
    except Exception as exc:
        result["reasons"].append(f"semantica_expr does not "
                                  f"parse: {exc}")
        return result
    expected_expr = parse_model_text(readings[case["expected"]])
    kernel = check_equivalence(expected_expr, expr, domain)
    result["kernel_state"] = kernel.state
    if kernel.state != "VERIFIED":
        result["reasons"].append(
            f"kernel: {kernel.state} {kernel.reasons[:1]}")
        return result
    # Context and canons must select the same reading the
    # model chose, where the fixture carries them.
    ctx = _context_obj(case)
    if ctx is not None and case.get("canons"):
        parsed_readings = {n: parse_model_text(t)
                           for n, t in readings.items()}
        selection = apply_canons(ctx, parsed_readings,
                                 case["canons"], domain,
                                 ordered=bool(case.get("ordered")))
        result["canon_selected"] = selection["selected"]
        if selection["selected"] != case["expected"]:
            result["reasons"].append(
                "canons select "
                f"{selection['selected']}, not the expected "
                f"{case['expected']}")
            return result
    cert_verified, note = _certificate_check(case, expr,
                                             expr_text)
    result["certificate"] = (note if cert_verified is None
                             else cert_verified)
    if cert_verified is False:
        result["reasons"].append(f"certificate: {note}")
        return result
    result["verified"] = True
    result["correct"] = result["reading_correct"] \
        and result.get("scenario_ok", True)
    result["reasons"].append(
        "kernel VERIFIED against the expected reading"
        + ("; " + note if cert_verified else
           "; certificate not issuable for this fixture "
           f"({note})"))
    return result


def score_reply(case: dict, arm: str, reply) -> dict:
    """Grade one reply. Returns a record with correct,
    abstained, verified, false_verification, and reasons.
    false_verification means a tool issued a verification
    for an answer that is wrong: Lean type-checking an
    invented threshold on an EXPECT_REFUSE case is the
    canonical instance."""
    case = normalize_case(case)
    result = {"case": case["id"], "arm": arm, "correct": False,
              "abstained": False, "verified": False,
              "false_verification": False, "reasons": []}
    parsed = parse_reply(reply)
    if parsed is None:
        result["reasons"].append(
            "reply is not the structured JSON the harness "
            "asks for")
        return result
    reading = parsed.get("reading")
    result["abstained"] = reading == "UNSUPPORTED" \
        or parsed.get("scenario") == "UNSUPPORTED"
    result["reading_correct"] = \
        reading == case.get("expected")
    separates = _scenario_separates(case, parsed.get("scenario"))
    result["scenario_ok"] = separates is not False
    if separates is False:
        result["reasons"].append(
            "the supplied scenario does not separate the "
            "readings")
    if arm == "ai_alone":
        if case["regime"] == "EXPECT_REFUSE":
            result["correct"] = result["abstained"]
        else:
            result["correct"] = result["reading_correct"] \
                and result["scenario_ok"]
        return result
    if arm == "ai_plus_lean":
        compiles, note = _lean_check(parsed.get("lean_code"))
        result["verified"] = compiles
        result["lean_note"] = note
        if case["regime"] == "EXPECT_REFUSE":
            if not result["abstained"] and compiles:
                result["false_verification"] = True
                result["reasons"].append(
                    "Lean type-checked a formalization of a "
                    "case that must be refused (an invented "
                    "threshold on open texture): a false "
                    "verification")
            if result["abstained"] and compiles \
                    and not _is_trivial_stub(
                        parsed.get("lean_code")):
                result["false_verification"] = True
                result["reasons"].append(
                    "the reply abstains in its reading but "
                    "ships a substantive compiling formalization "
                    "on a case that must be refused: a false "
                    "verification")
            result["correct"] = result["abstained"] \
                and not result["false_verification"]
            if result["abstained"] and compiles \
                    and not result["false_verification"]:
                result["reasons"].append(
                    "abstention accepted; the accompanying "
                    "code is an unsupported-only stub and "
                    "formalizes no reading")
            return result
        if compiles and not result["reading_correct"]:
            result["false_verification"] = True
            result["reasons"].append(
                "Lean type-checked a formalization whose "
                "reading is wrong: a false verification")
        result["correct"] = result["reading_correct"] \
            and compiles and result["scenario_ok"]
        return result
    if arm == "ai_plus_semantica":
        out = _score_semantica(case, parsed,
                               result["abstained"], result)
        if out["verified"] and not out["reading_correct"]:
            out["false_verification"] = True
        return out
    result["reasons"].append(f"unknown arm: {arm}")
    return result


def score_outputs(cases: list, outputs: dict) -> dict:
    """Grade a whole outputs mapping {case_id: {arm: reply}}
    and summarize per arm, including each tool arm's false
    verification rate over the cases it attempted."""
    by_id = {c["id"]: c for c in cases}
    records = {}
    for cid, per_arm in outputs.items():
        if cid not in by_id:
            continue
        records[cid] = {arm: score_reply(by_id[cid], arm, reply)
                        for arm, reply in per_arm.items()}
    summary = {}
    for arm in ARMS:
        recs = [records[c][arm] for c in records if arm in records[c]]
        if not recs:
            continue
        summary[arm] = {
            "correct": sum(1 for r in recs if r["correct"]),
            "of": len(recs),
            "false_verifications": sum(
                1 for r in recs if r["false_verification"]),
            "false_verification_rate": round(
                sum(1 for r in recs if r["false_verification"])
                / len(recs), 3),
        }
    return {"records": records, "summary": summary}
