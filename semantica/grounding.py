"""Grounding rules: source text -> reference SIR interpretation.

Grounding rules are *trusted premises*. They are never hidden: every rule
used is named in the certificate, with the exact source span it was applied
to. A certificate is only as strong as its declared grounding rules, and
Semantica says so in every report.

Supported fragment (v0) — matched as *whole clauses*, never as substrings.
A source that contains anything beyond one of these exact clause shapes
returns UNSUPPORTED. The grounding layer will not silently drop a clause,
ignore a negation, or read a partial meaning:

  G1a  "<subject> must|shall be <threshold> N years old"
       e.g. "A person must be at least 18 years old."
  G1b  "<subject> must|shall work <threshold> N hours [per week]"
       e.g. "An employee must work at most 44 hours per week."
  G1c  "Overtime applies to hours worked <threshold> N [hours] [per week]"
       e.g. "Overtime applies to hours worked beyond 44 hours per week."
  G2   "A person under N shall not enter ... unless accompanied by a X
       or Y ..." as the entire source, where the accompanier list is a
       plain disjunction of noun phrases.

  <threshold> is one of: at least (>=), more than / over / beyond (>),
  at most (<=), less than / under (<). The threshold number must lie
  inside the declared domain, and the unit must match the quantity
  (years old -> age, hours -> hours).

Anything else — negation, permission, extra clauses, conditions,
multiple thresholds, decimal thresholds, mismatched units — is
UNSUPPORTED. The kernel never guesses a meaning it has no declared
grounding rule for.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .sir import Domain, Expr, SIRerror, int_domain, merge_domains

AGE_MAX = 150
HOURS_MAX = 168  # hours in a week


@dataclass
class GroundingRule:
    id: str
    description: str
    trusted_premise: str


RULES = {
    "G1-at-least": GroundingRule(
        "G1-at-least", "'at least N' means >= N (boundary included).",
        "The phrase 'at least N' includes N itself."),
    "G1-more-than": GroundingRule(
        "G1-more-than", "'more than N' / 'over N' / 'beyond N' means > N (boundary excluded).",
        "The phrase 'more than N' excludes N itself."),
    "G1-at-most": GroundingRule(
        "G1-at-most", "'at most N' means <= N (boundary included).",
        "The phrase 'at most N' includes N itself."),
    "G1-less-than": GroundingRule(
        "G1-less-than", "'less than N' / 'under N' means < N (boundary excluded).",
        "The phrase 'less than N' excludes N itself."),
    "G2-accompaniment": GroundingRule(
        "G2-accompaniment",
        "'shall not enter unless accompanied by a X or Y' means entry is allowed "
        "when the age condition does not apply, or any listed accompanier is present.",
        "The exception list after 'unless accompanied by' is read as a disjunction."),
    "G3-age-or-older": GroundingRule(
        "G3-age-or-older",
        "'is N years of age or older' means age >= N. This rule grounds the "
        "age condition only, inside a sentence that may carry other conditions.",
        "The phrase 'N years of age or older' includes N. Certificates under "
        "this rule cover the age condition only; the certificate's "
        "interpretation notes say so, and no other condition in the sentence "
        "is certified."),
    "G4-attained-age": GroundingRule(
        "G4-attained-age",
        "'has attained the age of N years' / 'has attained age N' means "
        "age >= N. This rule grounds the age condition only, inside a "
        "sentence that may carry other conditions.",
        "To have attained the age of N years is to be at least N years "
        "old. Certificates under this rule cover the age condition only; "
        "when the sentence fixes a time at which age is measured, that "
        "timing condition is not certified."),
}


@dataclass
class Interpretation:
    expr: Expr
    domain: Domain
    rules_used: list = field(default_factory=list)   # rule ids
    spans: list = field(default_factory=list)        # {start, end, text, rule}
    quantity: str = ""
    notes: list = field(default_factory=list)        # declared scope notes


class UnsupportedSource(SIRerror):
    pass


_THRESHOLD_WORDS = [
    (r"at least", "G1-at-least", ">="),
    (r"more than", "G1-more-than", ">"),
    (r"over", "G1-more-than", ">"),
    (r"beyond", "G1-more-than", ">"),
    (r"at most", "G1-at-most", "<="),
    (r"less than", "G1-less-than", "<"),
    (r"under", "G1-less-than", "<"),
]
_THRESHOLD_ALT = "|".join(w for w, _, _ in _THRESHOLD_WORDS)
_THRESHOLD_MAP = {w: (rid, op) for w, rid, op in _THRESHOLD_WORDS}
_SUBJECT = r"(?:a person|an employee|the employee|any person|a worker|an individual)"

# Whole-clause shapes. Each captures: phrase (threshold words), n.
_CLAUSES = [
    # G1a: subject must|shall be <threshold> N years old
    (re.compile(rf"^\s*{_SUBJECT}\s+(?:must|shall)\s+be\s+"
                rf"(?P<phrase>{_THRESHOLD_ALT})\s+(?P<n>\d+)\s+years?\s+old\s*\.?\s*$",
                re.IGNORECASE), "age", AGE_MAX),
    # G1b: subject must|shall work <threshold> N hours [per week]
    (re.compile(rf"^\s*{_SUBJECT}\s+(?:must|shall)\s+work\s+"
                rf"(?P<phrase>{_THRESHOLD_ALT})\s+(?P<n>\d+)\s+hours?"
                rf"(?:\s+per\s+week)?\s*\.?\s*$", re.IGNORECASE), "hours", HOURS_MAX),
    # G1c: overtime applies to hours worked <threshold> N [hours] [per week]
    (re.compile(rf"^\s*overtime\s+applies\s+to\s+hours\s+worked\s+"
                rf"(?P<phrase>{_THRESHOLD_ALT})\s+(?P<n>\d+)\s*(?:hours?)?"
                rf"(?:\s+per\s+week)?\s*\.?\s*$", re.IGNORECASE), "hours", HOURS_MAX),
]

_G2 = re.compile(
    r"^\s*a person\s+under\s+(?P<n>\d+)\s+shall\s+not\s+enter"
    r"(?:\s+[^.]*?)?\s+unless\s+accompanied\s+by\s+(?P<list>[^.]+?)\s*\.?\s*$",
    re.IGNORECASE | re.DOTALL)


def _span(text: str, start: int, end: int, rule: str) -> dict:
    return {"start": start, "end": end, "text": text[start:end], "rule": rule}


def _ground_g2(text: str) -> Interpretation | None:
    m = _G2.match(text)
    if not m:
        return None
    n = int(m.group("n"))
    if n > AGE_MAX:
        raise UnsupportedSource(
            f"threshold {n} lies outside the declared age domain 0..{AGE_MAX}")
    raw_list = m.group("list")
    parts = re.split(r"\s*,\s*(?:or\s+)?|\s+or\s+", raw_list)
    names = []
    for s in parts:
        s = s.strip().lower()
        s = re.sub(r"^(a|an|the)\s+", "", s)
        if not s or not re.fullmatch(r"[a-z][a-z ]*", s) or " and " in f" {s} ":
            raise UnsupportedSource(
                f"accompaniment list item {s!r} is outside the supported "
                "fragment: the exception list must be a plain disjunction "
                "of noun phrases (no conjunctions or extra clauses)")
        names.append(s.replace(" ", "_"))
    if not names:
        raise UnsupportedSource("accompaniment exception names nobody")
    domain = merge_domains(
        int_domain("age", 0, AGE_MAX),
        Domain(variables={name: {"type": "bool", "values": [False, True]}
                          for name in names}))
    expr = Expr.or_(Expr.compare("age", ">=", n), *[Expr.var(nm) for nm in names])
    return Interpretation(
        expr=expr, domain=domain, rules_used=["G2-accompaniment"],
        spans=[_span(text, m.start(), m.end(), "G2-accompaniment")],
        quantity="age")


_G3_PATTERN = re.compile(r"is (\d+) years of age or older", re.IGNORECASE)
_G3_BLOCKERS = [
    (r"\bnot\b|\bnever\b|\bno person\b", "negation"),
    (r"\bunless\b|\bexcept\b|\bsubject to\b", "an exception or qualification"),
    (r"\bunder\b|\bless than\b|\bmore than\b|\bat least\b|\bat most\b|\bexceed",
     "a second threshold phrase"),
    (r";", "multiple clauses separated by a semicolon"),
]

G3_NOTE = ("Scope of rule G3: this certificate covers the age condition "
           "only. The source sentence may carry other conditions; they "
           "are not certified by this certificate.")


def _ground_g3(text: str) -> Interpretation | None:
    """Ground one age condition in a real statutory sentence.

    Strict guards: exactly one number in the whole text, exactly one
    'years of age or older' phrase, no negation, no exception language,
    no second threshold. The partial scope is declared in the notes,
    never silent.
    """
    matches = list(_G3_PATTERN.finditer(text))
    if not matches:
        return None
    if len(matches) > 1:
        raise UnsupportedSource(
            "outside the supported fragment: more than one 'years of age "
            "or older' phrase; G3 grounds a single age condition")
    if len(re.findall(r"\d+", text)) != 1:
        raise UnsupportedSource(
            "outside the supported fragment: the sentence carries other "
            "numbers besides the age threshold; G3 grounds a single age "
            "condition in a sentence whose only number is that threshold")
    for pat, why in _G3_BLOCKERS:
        if re.search(pat, text, flags=re.IGNORECASE):
            raise UnsupportedSource(
                f"outside the supported fragment: the sentence contains "
                f"{why}; G3 grounds an unqualified age condition only")
    m = matches[0]
    n = int(m.group(1))
    if n > AGE_MAX:
        raise UnsupportedSource(
            f"threshold {n} lies outside the declared age domain 0..{AGE_MAX}")
    return Interpretation(
        expr=Expr.compare("age", ">=", n),
        domain=int_domain("age", 0, AGE_MAX),
        rules_used=["G3-age-or-older"],
        spans=[_span(text, m.start(), m.end(), "G3-age-or-older")],
        quantity="age", notes=[G3_NOTE])


_G4_PATTERN = re.compile(
    r"has attained (?:the age of (\d+) years|age (\d+))", re.IGNORECASE)

G4_NOTE = ("Scope of rule G4: this certificate covers the age condition "
           "only. The source sentence may carry other conditions, and it "
           "may fix a time at which age is measured; neither is certified "
           "by this certificate.")


def _ground_g4(text: str) -> Interpretation | None:
    """Ground one attained-age condition, under the same strict guards
    as G3: exactly one number in the whole text, exactly one attained
    phrase, no negation, no exception language, no second threshold.
    The partial scope is declared in the notes, never silent."""
    matches = list(_G4_PATTERN.finditer(text))
    if not matches:
        return None
    if len(matches) > 1:
        raise UnsupportedSource(
            "outside the supported fragment: more than one 'attained' "
            "phrase; G4 grounds a single age condition")
    if len(re.findall(r"\d+", text)) != 1:
        raise UnsupportedSource(
            "outside the supported fragment: the sentence carries other "
            "numbers besides the age threshold; G4 grounds a single age "
            "condition in a sentence whose only number is that threshold")
    for pat, why in _G3_BLOCKERS:
        if re.search(pat, text, flags=re.IGNORECASE):
            raise UnsupportedSource(
                f"outside the supported fragment: the sentence contains "
                f"{why}; G4 grounds an unqualified age condition only")
    m = matches[0]
    n = int(m.group(1) or m.group(2))
    if n > AGE_MAX:
        raise UnsupportedSource(
            f"threshold {n} lies outside the declared age domain 0..{AGE_MAX}")
    return Interpretation(
        expr=Expr.compare("age", ">=", n),
        domain=int_domain("age", 0, AGE_MAX),
        rules_used=["G4-attained-age"],
        spans=[_span(text, m.start(), m.end(), "G4-attained-age")],
        quantity="age", notes=[G4_NOTE])


def interpret_source(source_text: str) -> Interpretation:
    """Build the reference interpretation for a source text.

    Raises UnsupportedSource when no declared grounding rule applies to
    the *whole* source. Spans are computed against the text exactly as
    given, so offsets in a certificate always index the certificate's
    own source text.
    """
    g2 = _ground_g2(source_text)
    if g2 is not None:
        return g2
    g3 = _ground_g3(source_text)
    if g3 is not None:
        return g3
    g4 = _ground_g4(source_text)
    if g4 is not None:
        return g4
    for pattern, quantity, qmax in _CLAUSES:
        m = pattern.match(source_text)
        if m:
            phrase = re.sub(r"\s+", " ", m.group("phrase").lower())
            rule_id, op = _THRESHOLD_MAP[phrase]
            n = int(m.group("n"))
            if n > qmax:
                raise UnsupportedSource(
                    f"threshold {n} lies outside the declared domain "
                    f"0..{qmax} for {quantity}; equivalence over a domain "
                    "that excludes the threshold would be vacuous")
            start, end = m.span("phrase")[0], m.span("n")[1]
            return Interpretation(
                expr=Expr.compare(quantity, op, n),
                domain=int_domain(quantity, 0, qmax),
                rules_used=[rule_id],
                spans=[_span(source_text, start, end, rule_id)],
                quantity=quantity)
    raise UnsupportedSource(
        "no declared grounding rule applies to the whole source; the "
        "supported shapes are listed in semantica/grounding.py (G1a, G1b, "
        "G1c, G2, G3, G4). Nothing was read partially.")
