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
    # For a large-domain SMT VERIFIED: the pinned UNSAT proof
    # descriptor {solver, format, sha256} from semantica/proofcheck,
    # or None when no proof was produced.
    proof: dict | None = None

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
        if not (isinstance(start, int) and isinstance(end, int) and
                0 <= start <= end <= len(source_text)):
            problems.append(f"span {i}: offsets out of range")
        elif source_text[start:end] != claimed:
            problems.append(
                f"span {i}: claimed text does not match source at its offsets "
                f"(fabricated or stale citation)")
    return problems


def _split_modal(expr: Expr) -> tuple:
    """(mode, inner) for a modal expression, (None, expr) otherwise."""
    if expr.kind == "modal":
        return expr.value, expr.args[0]
    return None, expr


def _canon(expr: Expr):
    """Order-insensitive canonical form for and/or trees, used to
    compare deontic subterms structurally. Everything else keeps
    its order and shape."""
    if expr.kind in ("and", "or"):
        flat = []

        def collect(e):
            if e.kind == expr.kind:
                for a in e.args:
                    collect(a)
            else:
                flat.append(_canon(e))

        collect(expr)
        return (expr.kind, tuple(sorted(flat, key=repr)))
    if expr.kind == "modal":
        return ("modal", expr.value, _canon(expr.args[0]))
    if expr.kind == "decide":
        flat = expr.args
        pairs = tuple((_canon(flat[i]), _canon(flat[i + 1]))
                      for i in range(0, len(flat) - 1, 2))
        return ("decide", pairs, _canon(flat[-1]))
    if expr.kind in ("not", "unless"):
        return (expr.kind, tuple(_canon(a) for a in expr.args))
    if expr.kind == "compare":
        if expr.args:  # generalized term comparison
            return ("compare", expr.op, _canon(expr.args[0]),
                    _canon(expr.args[1]))
        return ("compare", expr.var, expr.op, str(expr.value),
                expr.unit)
    if expr.kind == "var":
        return ("var", expr.var)
    if expr.kind == "num":
        return ("num", str(expr.value))
    if expr.kind == "arith":
        return ("arith", expr.value,
                tuple(_canon(a) for a in expr.args))
    return (expr.kind, str(getattr(expr, "value", "")))


def _modal_subterms(expr: Expr):
    """Include the full canonical guarded expression when force occurs."""
    from collections import Counter
    # Preserve where each force applies. Canonicalize associative
    # conjunction/disjunction so harmless reordering still compares equal.
    if not any(n.kind == "modal" for n in expr.walk()):
        return Counter()
    return Counter([_canon(expr)])


def _term_unit(expr, domain):
    """Constants take their context's unit. None denotes a scalar literal."""
    if expr.kind == "var":
        return domain.variables.get(expr.var, {}).get("unit", "scalar")
    if expr.kind != "arith":
        return None
    units = [_term_unit(a, domain) for a in expr.args]
    if expr.value == "mul":
        dimensional = [u for u in units if u not in (None, "scalar")]
        if len(dimensional) > 1:
            raise ValueError("product of dimensional quantities")
        if len(expr.args) == 2:
            for term, factor in (expr.args, reversed(expr.args)):
                if term.kind == "var" and factor.kind == "num":
                    rates = domain.variables.get(term.var, {}).get("rates", {})
                    if str(factor.value) in rates:
                        return rates[str(factor.value)]
        return dimensional[0] if dimensional else ("scalar" if any(units) else None)
    distinct = set(units) - {None}
    if len(distinct) > 1:
        raise ValueError("incompatible arithmetic units")
    return next(iter(distinct), None)


def _shape(expr, domain, term=False):
    """Reject malformed data before evaluation, including unreachable arms."""
    from fractions import Fraction
    # Subclasses can change evaluation without changing serialized data.
    if type(expr) is not Expr or type(expr.args) not in (tuple, list):
        return "invalid expression or arguments"
    k, xs, v = expr.kind, expr.args, expr.value
    if not isinstance(k, str):
        return "invalid expression kind"
    if k == "compare" and not xs and (not isinstance(expr.var, str) or not expr.var):
        return "invalid comparison variable"
    if k == "var":
        if xs or not isinstance(expr.var, str) or not expr.var:
            return "invalid variable"
        spec = domain.variables.get(expr.var, {})
        if not term and spec and spec.get("type") != "bool":
            return "non-Boolean variable in predicate"
        return None
    if term and k not in ("num", "label", "arith"):
        return "expected a term"
    if not term and k in ("num", "label", "arith"):
        return "expected a predicate"
    if k == "num" and (xs or type(v) not in (int, Fraction)):
        return "invalid number"
    if k == "label" and (xs or not isinstance(v, str)):
        return "invalid label"
    if k == "const" and (xs or type(v) is not bool):
        return "invalid Boolean constant"
    if k == "arith" and (v not in ("min", "max", "add", "sub", "mul") or
                         len(xs) < 2 or (v == "sub" and len(xs) != 2)):
        return "invalid arithmetic operator or arity"
    if k == "modal" and v not in ("obligation", "permission", "prohibition",
                                  "immunity", "power", "exemption"):
        return "invalid modality"
    if ((k in ("modal", "not") and len(xs) != 1) or
            (k == "unless" and len(xs) != 2) or
            (k == "decide" and len(xs) % 2 != 1) or
            (k == "compare" and len(xs) not in (0, 2))):
        return "invalid operator arity"
    for child in xs:
        issue = _shape(child, domain, k in ("arith", "compare"))
        if issue:
            return issue
    if k == "compare" and xs:
        try:
            units = {_term_unit(arg, domain) for arg in xs} - {None}
        except ValueError as exc:
            return f"unit mismatch: {exc}"
        if len(units) > 1 or expr.unit is not None:
            return "unit mismatch: normalize operands before comparison"
    return None


def validate_operands(domain, expressions):
    """Shared preflight for all operands, including assumptions and rivals."""
    # Unit discipline: a comparison written in a unit that differs
    # from the variable's declared unit is a type error, reported
    # as UNSUPPORTED, never silently compared across units. A
    # comparison with no unit written is read in the declared unit.
    inferred = {}
    for label, expr in expressions:
        if not isinstance(expr, Expr):
            return KernelResult("UNSUPPORTED", [f"expected an expression for {label}"])
        issue = _shape(expr, domain)
        if issue:
            if issue.startswith("unit mismatch:"):
                issue = f"unit mismatch in the {label}" + issue[len("unit mismatch"):]
            return KernelResult("UNSUPPORTED", [f"{label}: {issue}"])
        for node in expr.walk():
            if node.kind not in {"const", "var", "compare", "num", "label", "arith",
                                 "and", "or", "not", "modal", "unless", "decide"}:
                return KernelResult("UNSUPPORTED", [f"unknown expression kind: {node.kind}"])
            if node.kind == "compare" and node.op not in (">", ">=", "<", "<=", "==", "!="):
                return KernelResult("UNSUPPORTED", [f"invalid comparison operator: {node.op}"])
            if node.kind != "compare" or node.args:
                continue
            declared_unit = domain.variables.get(node.var, {}).get("unit")
            if declared_unit is None:
                declared_unit = inferred.setdefault(node.var, node.unit)
                if node.unit == declared_unit:
                    continue
            elif node.unit is None:
                continue
            if node.unit != declared_unit:
                return KernelResult(
                    "UNSUPPORTED",
                    [f"unit mismatch in the {label}: variable "
                     f"{node.var} is declared in {declared_unit} but the "
                     f"comparison is written in {node.unit}; convert "
                     "explicitly or write the constant in the declared "
                     "unit"])

    return None


def check_equivalence(reference: Expr, candidate: Expr, domain: Domain,
                      assumptions: list | None = None,
                      source_text: str | None = None,
                      spans: list | None = None) -> KernelResult:
    """Core kernel check. Pure function of its inputs."""
    assumptions = assumptions or []
    reasons: list = []

    issue = validate_operands(domain, [("reference", reference), ("candidate", candidate)] +
                              [("assumption", a) for a in assumptions])
    if issue:
        return issue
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

    # Deontic force is structure, not content. A candidate whose
    # modality differs from the reference's (including stating no
    # modality against a modal reference) does not say the same
    # thing, however the propositional contents compare. Collapsing
    # may into shall is exactly the failure this guard exists for.
    ref_mode, ref_inner = _split_modal(reference)
    cand_mode, cand_inner = _split_modal(candidate)
    if ref_mode != cand_mode:
        checked = admissible = 0
        first = None
        for world in domain.worlds():
            checked += 1
            if not all(a.evaluate(world) for a in assumptions):
                continue
            admissible += 1
            if first is None:
                first = dict(world)
        if admissible == 0:
            return KernelResult(
                "INCONSISTENT",
                ["declared assumptions admit no world in the domain"],
                worlds_checked=checked, admissible_worlds=0)
        return KernelResult(
            "REFUTED",
            [f"deontic force differs: the reference is "
             f"{ref_mode or 'unmodalized (a bare condition)'} and the "
             f"candidate is {cand_mode or 'unmodalized (a bare condition)'}; "
             "an obligation, a permission and a prohibition are different "
             "claims even when their contents agree"],
            counterexample=first,
            worlds_checked=checked, admissible_worlds=admissible)
    reference, candidate = ref_inner, cand_inner

    # Nested deontic skeleton: modal subterms below the root must
    # match in force and canonical content. A mismatch is a
    # refutation, never a silent pass, because boolean evaluation
    # cannot see force inside a compound claim.
    if _modal_subterms(reference) != _modal_subterms(candidate):
        first = None
        admissible = 0
        checked = 0
        for world in domain.worlds():
            checked += 1
            if not all(a.evaluate(world) for a in assumptions):
                continue
            admissible += 1
            if first is None:
                first = dict(world)
        if admissible == 0:
            return KernelResult(
                "INCONSISTENT",
                ["declared assumptions admit no world in the domain"],
                worlds_checked=checked, admissible_worlds=0)
        return KernelResult(
            "REFUTED",
            ["deontic force differs inside the claim: the modal "
             "subterms of the reference and the candidate do not "
             "match in force and content"],
            counterexample=first,
            worlds_checked=checked, admissible_worlds=admissible)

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
            f"counterexample: world {json.dumps(first_diff, sort_keys=True, default=str)} "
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
    issue = validate_operands(domain, [("competing interpretation", i) for i in interpretations] +
                              [("assumption", a) for a in assumptions])
    if issue:
        return issue
    for premise in assumptions:
        if premise.variables() - declared:
            return KernelResult("UNSUPPORTED", ["undeclared assumption variable"])
    for interp in interpretations:
        extra = interp.variables() - declared
        if extra:
            return KernelResult(
                "UNSUPPORTED",
                [f"competing interpretation uses undeclared variable(s): "
                 f"{sorted(extra)}"])
    modes = {_split_modal(i)[0] for i in interpretations}
    # Force below the root is compared the way check_equivalence
    # compares it: strip each reading's root modal, then compare
    # the modal subterms of what remains. Two readings that differ
    # only in nested force are different readings. The root
    # modal's content is not part of this comparison: the
    # certificate path wraps every reading in the source's
    # modality, and equivalent rewrites of the content (age >= 18
    # against age > 17) are the same reading, decided by the
    # evaluation below. (Prompt 1 campaign: this function
    # previously looked at root modes only and stayed silent on a
    # nested force difference, where check_equivalence returns
    # REFUTED. A first fix compared canonical content at the root
    # too and falsely flagged equivalent rewrites as ambiguous;
    # the comparison now mirrors check_equivalence exactly.)
    subterm_sets = [_modal_subterms(_split_modal(i)[1])
                    for i in interpretations]
    subterms_differ = any(s != subterm_sets[0] for s in subterm_sets[1:])
    if len(modes) > 1 or subterms_differ:
        for world in domain.worlds():
            if all(a.evaluate(world) for a in assumptions):
                if len(modes) > 1:
                    reason = ("competing interpretations differ in "
                              "deontic force: "
                              f"{sorted(str(m) for m in modes)}; a reading that "
                              "obliges and a reading that permits are not the same "
                              "interpretation")
                else:
                    reason = ("competing interpretations differ in "
                              "deontic force inside the claim: their "
                              "modal subterms do not match in force "
                              "and content; a reading that obliges and "
                              "a reading that permits are not the same "
                              "interpretation")
                return KernelResult(
                    "AMBIGUOUS", [reason], counterexample=dict(world))
        return KernelResult("INCONSISTENT", ["no admissible world"])
    admissible = False
    for world in domain.worlds():
        if not all(a.evaluate(world) for a in assumptions):
            continue
        admissible = True
        outcomes = {i.evaluate(world) for i in interpretations}
        if len(outcomes) > 1:
            return KernelResult(
                "AMBIGUOUS",
                [f"admissible interpretations disagree at world "
                 f"{json.dumps(world, sort_keys=True, default=str)}; the ambiguity is "
                 "preserved, not resolved (invariant 12)"],
                counterexample=dict(world))
    return None if admissible else KernelResult("INCONSISTENT", ["no admissible world"])


def check_equivalence_at(reference: Expr, candidate: Expr, domain: Domain,
                         date_var: str, first: int, last: int,
                         assumptions: list | None = None) -> KernelResult:
    """Temporal validity: equivalence restricted to a validity window.

    Laws are enacted, amended and repealed. A formalization that is
    faithful inside a provision's validity window and wrong outside
    it is a common real pattern, and the honest check is scoped to
    the window: the date variable (a declared integer, in whatever
    day-offset units the caller declares) is pinned to [first, last]
    by assumptions, and the ordinary kernel decides. A claim about
    all dates is checked by calling this on each window, or by an
    unrestricted check_equivalence, never by quietly widening one
    window's verdict.
    """
    window = [Expr.compare(date_var, ">=", first),
              Expr.compare(date_var, "<=", last)]
    return check_equivalence(reference, candidate, domain,
                             window + list(assumptions or []))


def detect_conflicts(rules: list, domain: Domain,
                     assumptions: list | None = None) -> list:
    """Find genuine conflicts in a rule set with no declared
    priority.

    Each rule is (name, guard, outcome): when the guard holds, the
    rule requires its outcome. Two rules conflict at a world when
    both guards hold there and the outcomes differ. A conflict is
    the raw material of an AMBIGUOUS finding: the texts, read
    together, do not determine the answer at that world, and only
    a declared priority (a decision list, Expr.decide, where the
    earlier rule wins) resolves it. Returns a list of
    (name_a, name_b, witness) triples, one per conflicting pair,
    with the witness closest to a guard boundary.
    """
    assumptions = assumptions or []
    admissible = [w for w in domain.worlds()
                  if all(a.evaluate(w) for a in assumptions)]
    conflicts = []
    for i in range(len(rules)):
        for j in range(i + 1, len(rules)):
            name_a, guard_a, outcome_a = rules[i]
            name_b, guard_b, outcome_b = rules[j]
            for w in admissible:
                if guard_a.evaluate(w) and guard_b.evaluate(w) and \
                        outcome_a.evaluate(w) != outcome_b.evaluate(w):
                    conflicts.append((name_a, name_b, w))
                    break
    return conflicts
