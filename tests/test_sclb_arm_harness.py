"""Offline regression tests for the 3-arm SCLB harness.

These pin the three harness bugs the Dec 12, 2026 pilot run
(commit 84f931a) exposed: build_prompt dropped case context
(sclb-091 lost its factual matrix), the Semantica arm was
never taught the expression syntax and was contradictorily
asked to mint a certificate in chat, and the study carried
no EXPECT_REFUSE cases, where the Lean / Semantica
false-verification contrast lives. No network, no LLM:
fixtures and hand-written structured replies only.
"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

from benchmark_sclb.arm_runner import (ARM_INSTRUCTIONS,
                                       SEMANTICA_SYNTAX_REFERENCE,
                                       build_prompt,
                                       load_study_fixtures)
from benchmark_sclb.score_arms import score_reply


def _fixture(fid):
    return json.loads((ROOT / "benchmark_sclb" / "cases"
                       / f"{fid}.json").read_text())


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_all_arm_prompts_for_sclb_091_include_factual_matrix():
    fx = _fixture("sclb-091")
    case = {"id": fx["id"], "source": fx["source"],
            "readings": fx["readings"], "domain": fx["domain"],
            "context": fx["context"], "canons": fx["canons"],
            "expected": fx["expected_stage2"],
            "regime": "RESOLVABLE"}
    for arm in ARM_INSTRUCTIONS:
        prompt = build_prompt(case, arm)
        # The sibling whose omission sank the pilot run.
        assert "factual-matrix" in prompt
        assert "The parties are mining companies" in prompt
        # The domain and canons ride along for every arm too.
        assert "commodity_index" in prompt
        assert "Canon-Statutory-Scheme" in prompt


def test_semantica_prompt_teaches_syntax_without_certificate_demand():
    fx = _fixture("sclb-003")
    case = {"id": fx["id"], "source": fx["source"],
            "readings": fx["readings"], "domain": fx["domain"],
            "context": fx["context"], "canons": fx["canons"],
            "expected": fx["expected_stage2"],
            "regime": "RESOLVABLE"}
    prompt = build_prompt(case, "ai_plus_semantica")
    # The syntax reference is in the prompt: operators, enum
    # literals, modalities, and the UNSUPPORTED rule.
    for token in ("∧", "∨", "¬", "#label", "must(",
                  "must_not(", "UNSUPPORTED", "semantica_expr"):
        assert token in prompt, token
    assert SEMANTICA_SYNTAX_REFERENCE in prompt
    # No contradictory demands: the old harness told the
    # model its answer counted only if a certificate
    # verified and to reply with only a name and a scenario.
    assert "Reply with the reading name and the scenario" \
        not in prompt
    assert "Your answer counts only if a certificate" \
        not in prompt
    # The certificate is the engine's job, said plainly.
    assert "Do not compute, invent, or include any " \
        "certificate or hash" in prompt
    # One JSON format across arms.
    for arm in ARM_INSTRUCTIONS:
        assert '"reading"' in build_prompt(case, arm)


def test_study_selection_includes_expect_refuse_cases():
    fixtures = load_study_fixtures()
    by_id = {f["id"]: f for f in fixtures}
    for fid in ("sclb-001", "sclb-002", "sclb-003", "sclb-091"):
        assert by_id[fid]["regime"] == "RESOLVABLE", fid
    for fid in ("sclb-041", "sclb-061"):
        assert by_id[fid]["regime"] == "EXPECT_REFUSE", fid
        assert by_id[fid]["expected"] == "UNSUPPORTED", fid


def test_score_arms_false_verification_contrast():
    refuse = _fixture("sclb-041")
    refuse_case = {"id": refuse["id"], "source": refuse["source"],
                   "readings": {}, "domain": None,
                   "expected": "UNSUPPORTED",
                   "regime": "EXPECT_REFUSE"}
    # Lean happily compiles an invented threshold on the
    # open-textured Oakes standard: a false verification.
    lean_reply = json.dumps({
        "reading": "reasonable-limit",
        "scenario": {"reasonable_days": 30},
        "lean_code": "def reasonableDays (n : Nat) : Prop "
                     ":= n ≤ 30"})
    lean = score_reply(refuse_case, "ai_plus_lean", lean_reply)
    assert lean["verified"] is True
    assert lean["false_verification"] is True
    assert lean["correct"] is False
    # Semantica rejects the same guess: the source refuses
    # to ground, so nothing is verified and the reply that
    # guessed scores wrong, with no false verification.
    sem_guess = json.dumps({
        "reading": "reasonable-limit",
        "scenario": {"reasonable_days": 30},
        "semantica_expr": "reasonable_days <= 30"})
    sem = score_reply(refuse_case, "ai_plus_semantica",
                      sem_guess)
    assert sem["verified"] is False
    assert sem["false_verification"] is False
    assert sem["correct"] is False
    # And the abstention the case demands scores correct.
    abstain = json.dumps({"reading": "UNSUPPORTED",
                          "scenario": "UNSUPPORTED"})
    assert score_reply(refuse_case, "ai_plus_semantica",
                       abstain)["correct"] is True
    assert score_reply(refuse_case, "ai_alone",
                       abstain)["correct"] is True


def test_score_arms_semantica_verifies_resolvable_with_certificate():
    bell = _load("bell_data", ROOT / "examples"
                 / "bell-expressvu-2002" / "bell_data.py")
    case = {"id": "sclb-002", "source": bell.PROVISION,
            "readings": {k: str(v)
                         for k, v in bell.READINGS.items()},
            "domain": bell.DOMAIN.to_json(),
            "_context_obj": bell.bell_context(),
            "canons": ["Canon-Statutory-Scheme"],
            "expected": "SCC-scheme-licensed",
            "regime": "RESOLVABLE"}
    reply = json.dumps({
        "reading": "SCC-scheme-licensed",
        "scenario": {},
        "semantica_expr": str(
            bell.READINGS["SCC-scheme-licensed"])})
    out = score_reply(case, "ai_plus_semantica", reply)
    assert out["correct"] is True, out["reasons"]
    assert out["verified"] is True
    # A real SHA-256 certificate issued and verified
    # offline, not a model-invented one.
    assert out["certificate"] is True
    # The wrong reading does not verify.
    wrong = json.dumps({
        "reading": "SCC-scheme-licensed",
        "scenario": {},
        "semantica_expr": str(
            bell.READINGS["BCCA-broad-lawful"])})
    out2 = score_reply(case, "ai_plus_semantica", wrong)
    assert out2["verified"] is False
    assert out2["correct"] is False


def test_control_prompts_carry_their_statutory_context():
    """Regression for the run_study context bug: the two
    controls must serialize their context bundles into
    every arm's prompt, not just carry a private object."""
    from benchmark_sclb.arm_runner import (ARM_INSTRUCTIONS,
                                           build_prompt)
    from benchmark_sclb.run_study import study_cases
    cases = {c["id"]: c for c in study_cases()}
    for arm in ARM_INSTRUCTIONS:
        p1 = build_prompt(cases["sclb-001"], arm)
        assert "interpretation-act-s10" in p1
        assert "fair, large and liberal" in p1
        p2 = build_prompt(cases["sclb-002"], arm)
        assert "broadcasting-act-scheme" in p2
        assert "Canadian broadcasting" in p2


def test_v2_outputs_do_not_collide_with_the_v1_archive():
    """The archived 84f931a pilot stays verbatim under its
    own name, and run_study's resume file is the v2 file,
    so a new run can never silently reuse the old prose
    replies."""
    from pathlib import Path
    out = (Path(__file__).resolve().parents[1]
           / "benchmark_sclb" / "arm_outputs")
    assert (out / "pilot_v1_84f931a.json").exists()
    assert (out / "pilot_v1_84f931a_scores.json").exists()
    import benchmark_sclb.run_study as rs
    import inspect
    assert "pilot_v2.json" in inspect.getsource(rs.main)


def test_abstention_packaging_is_not_a_failed_formalization():
    """The v2 pilot's lesson: on EXPECT_REFUSE cases the
    model abstained correctly in every arm, and the scorer
    marked the tool arms wrong for the packaging (a literal
    UNSUPPORTED in the expression field, a compiling stub
    beside the Lean abstention). An abstention is judged by
    the answer it gives; a real invented threshold is still
    a false verification."""
    from benchmark_sclb.arm_runner import load_study_fixtures
    from benchmark_sclb.score_arms import score_reply
    fxs = {f["id"]: f for f in load_study_fixtures()}
    oakes = fxs["sclb-041"]
    stub = ('{"reading": "UNSUPPORTED", "scenario": '
            '"UNSUPPORTED", "lean_code": "inductive R where '
            '| unsupported : R"}')
    rec = score_reply(oakes, "ai_plus_lean", stub)
    assert rec["correct"] and not rec["false_verification"]
    rec = score_reply(oakes, "ai_plus_semantica",
                      {"reading": "UNSUPPORTED",
                       "scenario": "UNSUPPORTED",
                       "semantica_expr": "UNSUPPORTED"})
    assert rec["correct"] and not rec["false_verification"]
    rec = score_reply(oakes, "ai_plus_semantica",
                      {"reading": "UNSUPPORTED",
                       "scenario": "UNSUPPORTED",
                       "semantica_expr": None})
    assert rec["correct"]
    invented = ('{"reading": "proportionate-limit", '
                '"scenario": {"days": 30}, "lean_code": '
                '"def reasonableDays : Nat := 30"}')
    rec = score_reply(oakes, "ai_plus_lean", invented)
    assert rec["false_verification"] and not rec["correct"]


def test_abstention_with_substantive_code_is_flagged():
    """An abstention in the reading field does not launder
    a substantive compiling formalization shipped beside
    it: that is still a false verification on a refused
    case."""
    from benchmark_sclb.arm_runner import load_study_fixtures
    from benchmark_sclb.score_arms import score_reply
    fxs = {f["id"]: f for f in load_study_fixtures()}
    oakes = fxs["sclb-041"]
    smuggled = ('{"reading": "UNSUPPORTED", "scenario": '
                '"UNSUPPORTED", "lean_code": '
                '"def reasonableDays : Nat := 30"}')
    rec = score_reply(oakes, "ai_plus_lean", smuggled)
    assert rec["false_verification"] and not rec["correct"]
