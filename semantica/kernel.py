"""The Semantica verification kernel.

The kernel is deterministic and trusts nothing about who produced a
certificate. Given a reference interpretation, a candidate formalization,
a declared finite domain and declared assumptions, it decides one of:

  VERIFIED      candidate == reference on every admissible world
  REFUTED       a concrete counterexample world exists (and is returned)
  AMBIGUOUS     two declared admissible interpretations disagree
  INCONSISTENT  the declared assumptions admit no world (non-vacuity guard)
  INSUFFICIENT  a required input (evidence span) is missing or invalid
  UNSUPPORTED   the claim uses variables or forms outside the declared domain

Soundness claim (scoped): if the kernel returns VERIFIED, the candidate and
the reference agree on every world in the declared domain that satisfies
the declared assumptions. Nothing more is claimed. In particular the kernel
does not claim the reference interpretation is the true legal meaning; that
claim rests on the declared grounding rules listed in the certificate.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

from .grounding import Interpretation
from .sir import Domain, Expr

STATES = ("VERIFIED", "REFUTED", "AMBIGUOUS", "INCONSISTENT",
          "INSUFFICIENT", "UNSUPPORTED")


@dataclass
class KernelResult:
    state: str
    reasons: list = field(default_factory=list)
    counterexample: dict | None = None
    worlds_checked: int = 0
    admissible_worlds: int = 0

    def to_json(self) -> dict:
        return {"state": self.state, "reasons": self.reasons,
                "counterexample": self.counterexample,
                "worlds_checked": self.worlds_checked,
                "admissible_worlds": self.admissible_worlds}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def validate_spans(source_text: str, spans: list) -> list:
    """Every evidence span must point at the exact source text it claims.

    This is the fabricated-citation guard: a span whose offsets do not
    reproduce its claimed text is rejected.
    """
    problems = []
    for i, s in enumerate(spans):
        try:
            start, end, claimed = s["start"], s["end"], s["text"]
        except (KeyError, TypeError):
            problems.append(f"span {i}: malformed evidence span")
            continue
        if not (0 <= start <= end <= len(source_text)):
            problems.append(f"span {i}: offsets out of range")
        elif source_text[start:end] != claimed:
            problems.append(
                f"span {i}: claimed text does not match source at its offsets "
                f"(fabricated or stale citation)")
    return problems


def check_equivalence(reference: Expr, candidate: Expr, domain: Domain,
                      assumptions: list | None = None,
                      source_text: str | None = None,
                      spans: list | None = None) -> KernelResult:
    """Core kernel check. Pure function of its inputs."""
    assumptions = assumptions or []
    reasons: list = []

    # No silent additions: candidate may only use declared variables.
    declared = set(domain.variables.keys())
    extra = candidate.variables() - declared
    if extra:
        return KernelResult(
            "UNSUPPORTED",
            [f"candidate uses undeclared variable(s): {sorted(extra)}. "
             "Silent additions are not permitted; declare the variable and "
             "its domain, or remove it."])
    missing = reference.variables() - declared
    if missing:
        return KernelResult(
            "UNSUPPORTED",
            [f"reference uses undeclared variable(s): {sorted(missing)}"])

    # Evidence audit: spans, when a source is supplied, must validate.
    if source_text is not None:
        if not spans:
            return KernelResult(
                "INSUFFICIENT",
                ["no source evidence spans declared; every interpretation "
                 "requires identified evidence (invariant 3)"])
        problems = validate_spans(source_text, spans)
        if problems:
            return KernelResult("INSUFFICIENT", problems)

    # Assumption variables must also be declared (no hidden assumptions).
    for a in assumptions:
        extra_a = a.variables() - declared
        if extra_a:
            return KernelResult(
                "UNSUPPORTED",
                [f"assumption uses undeclared variable(s): {sorted(extra_a)}"])

    checked = 0
    admissible = 0
    diffs: list = []
    for world in domain.worlds():
        checked += 1
        if not all(a.evaluate(world) for a in assumptions):
            continue
        admissible += 1
        if reference.evaluate(world) != candidate.evaluate(world):
            diffs.append(dict(world))
    first_diff = _most_illustrative(diffs, reference, candidate) if diffs else None

    # Non-vacuity: contradictory assumptions admit no world, so nothing can
    # be certified from them.
    if admissible == 0:
        return KernelResult(
            "INCONSISTENT",
            ["declared assumptions admit no world in the domain; "
             "certifying from contradictory premises would be vacuous"],
            worlds_checked=checked, admissible_worlds=0)

    if first_diff is not None:
        r = reference.evaluate(first_diff)
        c = candidate.evaluate(first_diff)
        reasons.append(
            f"counterexample: world {json.dumps(first_diff, sort_keys=True)} "
            f"gives reference={r} but candidate={c}")
        return KernelResult("REFUTED", reasons, counterexample=first_diff,
                            worlds_checked=checked, admissible_worlds=admissible)

    reasons.append(
        f"candidate and reference agree on all {admissible} admissible "
        f"world(s) in the declared domain ({checked} world(s) enumerated)")
    return KernelResult("VERIFIED", reasons,
                        worlds_checked=checked, admissible_worlds=admissible)


def _thresholds(expr: Expr) -> list:
    out = []
    if expr.kind == "compare" and isinstance(expr.value, int):
        out.append((expr.var, expr.value))
    for a in expr.args:
        out.extend(_thresholds(a))
    return out


def _most_illustrative(diffs: list, reference: Expr, candidate: Expr) -> dict:
    """Pick the counterexample closest to a decision boundary.

    A boundary-adjacent world (age 17 with a guardian, not age 0) shows
    *why* the representations differ. Ties keep enumeration order, so the
    choice stays deterministic.
    """
    thresholds = _thresholds(reference) + _thresholds(candidate)
    if not thresholds:
        return diffs[0]

    def score(world: dict) -> int:
        return min(abs(world[var] - n) for var, n in thresholds if var in world)

    best = diffs[0]
    for w in diffs[1:]:
        if score(w) < score(best):
            best = w
    return best


def check_ambiguity(interpretations: list, domain: Domain,
                    assumptions: list | None = None) -> KernelResult | None:
    """Ambiguity soundness: if two declared admissible interpretations
    disagree anywhere admissible, the honest state is AMBIGUOUS, with the
    disagreeing world as witness. Returns None when they all agree."""
    assumptions = assumptions or []
    if len(interpretations) < 2:
        return None
    declared = set(domain.variables.keys())
    for interp in interpretations:
        extra = interp.variables() - declared
        if extra:
            return KernelResult(
                "UNSUPPORTED",
                [f"competing interpretation uses undeclared variable(s): "
                 f"{sorted(extra)}"])
    for world in domain.worlds():
        if not all(a.evaluate(world) for a in assumptions):
            continue
        outcomes = {i.evaluate(world) for i in interpretations}
        if len(outcomes) > 1:
            return KernelResult(
                "AMBIGUOUS",
                [f"admissible interpretations disagree at world "
                 f"{json.dumps(world, sort_keys=True)}; the ambiguity is "
                 "preserved, not resolved (invariant 12)"],
                counterexample=dict(world))
    return None
