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
    "G5-age-interval": GroundingRule(
        "G5-age-interval", "Two explicit bounds on one person's age.",
        "Both age limits apply to the same whole-year age. At least and "
        "at most include their endpoints. Over and under exclude them."),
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
    "C1-compositional": GroundingRule(
        "C1-compositional",
        "Compositional grounding: a provision is decomposed into "
        "clauses; each clause is grounded by a declared pattern with "
        "its exact span, or carried as a declared opaque predicate "
        "naming its exact words.",
        "No leaf of a compositional reference is invented: every "
        "condition traces to its span in the source, and every "
        "ungroundable clause is carried as an opaque predicate "
        "rather than dropped or approximated."),
    "G2-accompaniment": GroundingRule(
        "G2-accompaniment",
        "'shall not enter unless accompanied by a X or Y' means entry is allowed "
        "when the age condition does not apply, or any listed accompanier is present.",
        "The exception list after 'unless accompanied by' is read as a disjunction."),
    "G3-age-or-older": GroundingRule(
        "G3-age-or-older",
        "'is N years of age or older' means age >= N, inside a sentence "
        "whose other conditions are carried as declared opaque predicates.",
        "The phrase 'N years of age or older' includes N. Every other "
        "condition in the sentence is either carried as a declared opaque "
        "predicate in the reference or makes the sentence unsupported. "
        "No condition is dropped silently."),
    "G3FR-ans-ou-plus": GroundingRule(
        "G3FR-ans-ou-plus",
        "'a N ans ou plus' means age >= N, inside a French statutory "
        "sentence whose other conditions are carried as declared opaque "
        "predicates, under the same guards as G3.",
        "The phrase 'N ans ou plus' includes N. Every other condition "
        "in the sentence is either carried as a declared opaque "
        "predicate in the reference or makes the sentence unsupported. "
        "No condition is dropped silently."),
    "G4-attained-age": GroundingRule(
        "G4-attained-age",
        "'has attained the age of N years' / 'has attained age N' / "
        "'has reached N years of age' means "
        "age >= N, inside a sentence whose other conditions are carried "
        "as declared opaque predicates.",
        "To have attained the age of N years is to be at least N years "
        "old. Every other condition in the sentence is either carried as "
        "a declared opaque predicate in the reference or makes the "
        "sentence unsupported. No condition is dropped silently."),
}


@dataclass
class Interpretation:
    expr: Expr
    domain: Domain
    rules_used: list = field(default_factory=list)   # rule ids
    spans: list = field(default_factory=list)        # {start, end, text, rule}
    quantity: str = ""
    notes: list = field(default_factory=list)        # declared scope notes
    modality: str | None = None   # obligation | permission | prohibition | None (a bare condition)
    canons_applied: list = field(default_factory=list)  # canon ids applied to reach this reading (semantica/canons.py)


class UnsupportedSource(SIRerror):
    pass


# Spelled-out numbers (stage 1 coverage growth): statutes draft
# thresholds in words as often as in digits ("sixty years of age",
# "forty-eight hours"). The word forms are read exactly, zero to
# one hundred ninety-nine, and under the same guards as digits.
_ONES_W = ("zero|one|two|three|four|five|six|seven|eight|nine|ten|"
           "eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
           "seventeen|eighteen|nineteen")
_TENS_W = "twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety"
_UNDER100_W = (rf"(?:{_TENS_W})(?:[-\s](?:one|two|three|four|five|six|"
               rf"seven|eight|nine))?|(?:{_ONES_W})")
_WNUM = (rf"(?:\d+|one\s+hundred(?:\s+and\s+|\s+)?(?:{_UNDER100_W})?|"
         rf"{_UNDER100_W})")

_ONES_MAP = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven "
    "twelve thirteen fourteen fifteen sixteen seventeen eighteen "
    "nineteen".split())}
_TENS_MAP = {w: (i + 2) * 10 for i, w in enumerate(
    "twenty thirty forty fifty sixty seventy eighty ninety".split())}


def _parse_number(text: str) -> int:
    """Digits, or an English number phrase from zero to 199."""
    text = text.strip().lower()
    if text.isdigit():
        return int(text)
    total = 0
    rest = text
    if "hundred" in rest:
        total += 100
        rest = rest.split("hundred", 1)[1].strip()
        rest = re.sub(r"^and\s+", "", rest)
        if not rest:
            return total
    parts = re.split(r"[-\s]+", rest)
    for part in parts:
        if part in _TENS_MAP:
            total += _TENS_MAP[part]
        elif part in _ONES_MAP:
            total += _ONES_MAP[part]
        else:
            raise UnsupportedSource(f"unreadable number phrase: {text!r}")
    return total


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
                rf"(?P<phrase>{_THRESHOLD_ALT})\s+(?P<n>{_WNUM})\s+years?\s+old\s*\.?\s*$",
                re.IGNORECASE), "age", AGE_MAX),
    # G1b: subject must|shall work <threshold> N hours [per week]
    (re.compile(rf"^\s*{_SUBJECT}\s+(?:must|shall)\s+work\s+"
                rf"(?P<phrase>{_THRESHOLD_ALT})\s+(?P<n>{_WNUM})\s+hours?"
                rf"(?:\s+per\s+week)?\s*\.?\s*$", re.IGNORECASE), "hours", HOURS_MAX),
    # G1c: overtime applies to hours worked <threshold> N [hours] [per week]
    (re.compile(rf"^\s*overtime\s+applies\s+to\s+hours\s+worked\s+"
                rf"(?P<phrase>{_THRESHOLD_ALT})\s+(?P<n>{_WNUM})\s*(?:hours?)?"
                rf"(?:\s+per\s+week)?\s*\.?\s*$", re.IGNORECASE), "hours", HOURS_MAX),
]

_G2 = re.compile(
    (r"^\s*a person\s+under\s+(?P<n>{_WNUM})\s+shall\s+not\s+enter"
     r"(?:\s+(?:the|a|an)\s+(?:[a-z]+\s+){0,2}?(?:premises|building|area|venue|property|facility))?"
     r"\s+unless\s+accompanied\s+by\s+(?P<list>[^.]+?)\s*\.?\s*$"
     ).replace("{_WNUM}", _WNUM),
    re.IGNORECASE | re.DOTALL)


def _span(text: str, start: int, end: int, rule: str) -> dict:
    return {"start": start, "end": end, "text": text[start:end], "rule": rule}


def _ground_g2(text: str) -> Interpretation | None:
    m = _G2.match(text)
    if not m:
        return None
    n = _parse_number(m.group("n"))
    if n > AGE_MAX:
        raise UnsupportedSource(
            f"threshold {n} lies outside the declared age domain 0..{AGE_MAX}")
    raw_list = m.group("list")
    # An Oxford comma before "or" is punctuation, not a clause. Any
    # other comma means an extra clause rides on the list (", except
    # on Tuesdays"), and the item check below refuses it: a trailing
    # clause must never become an accompanier variable.
    raw_list = re.sub(r",\s*or\s+", " or ", raw_list)
    parts = re.split(r"\s+or\s+", raw_list)
    names = []
    for s in parts:
        s = s.strip().lower()
        s = re.sub(r"^(a|an|the)\s+", "", s)
        if not s or "," in s or not re.fullmatch(r"[a-z][a-z ]*", s) \
                or " and " in f" {s} " or len(s.split()) > 3 \
                or re.search(r"\b(who|not|no|without|wearing|holding|convicted)\b", s):
            raise UnsupportedSource(
                f"accompaniment list item {s!r} is outside the supported "
                "fragment: the exception list must be a plain disjunction "
                "of short noun phrases (no conjunctions, relative clauses "
                "or extra conditions)")
        names.append(s.replace(" ", "_"))
    if not names:
        raise UnsupportedSource("accompaniment exception names nobody")
    domain = merge_domains(
        int_domain("age", 0, AGE_MAX, unit="years"),
        Domain(variables={name: {"type": "bool", "values": [False, True]}
                          for name in names}))
    expr = Expr.or_(Expr.compare("age", ">=", n), *[Expr.var(nm) for nm in names])
    return Interpretation(
        expr=expr, domain=domain, rules_used=["G2-accompaniment"],
        spans=[_span(text, m.start(), m.end(), "G2-accompaniment")],
        quantity="age")


_G3_PATTERN = re.compile(rf"is ({_WNUM}) years of age or older", re.IGNORECASE)
_G4_PATTERN = re.compile(
    rf"has (?:attained|reached) (?:the age of ({_WNUM}) years|"
    rf"age ({_WNUM})|({_WNUM}) years of age)",
    re.IGNORECASE)

# Polarity and qualification guards for the partial-age rules (G3, G4).
# A sentence whose main force is negative, disqualifying, conditional
# or permissive must never ground as an affirmative age condition.
_PARTIAL_BLOCKERS = [
    (r"\bnot\b|\bnever\b|\bnobody\b|\bno one\b|\bnone\b|\bneither\b|"
     r"\bnor\b|\bwithout\b|\bno person\b|\bcannot\b|\bcan not\b",
     "negation"),
    (r"\bineligible\b|\bdisqualif\w*\b|\bprohibited\b|\bbarred\b|"
     r"\bforbidden\b|\bexcluded\b|\bdenied\b|\bfails\b|\bfailed\b",
     "a disqualifying or negative outcome"),
    (r"\bunless\b|\bexcept\b|\bsubject to\b|\bprovided that\b|"
     r"\bonly if\b|\bif\b", "an exception or qualification"),
    (r"\bmay\b", "permission modality"),
    (r"\bunder\b|\bless than\b|\bmore than\b|\bat least\b|\bat most\b|\bexceed",
     "a second threshold phrase"),
    (r";", "multiple clauses separated by a semicolon"),
]

_NUMBER_WORDS = (
    r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|"
    r"twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|"
    r"nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
    r"hundred|thousand|first|second|third|fourth|fifth|sixth|seventh|"
    r"eighth|ninth|tenth)\b")

# Declared opaque conditions. A fragment of a statutory sentence that
# states a real condition Semantica does not interpret is carried as
# an uninterpreted boolean predicate with a fixed name, so a model
# that omits the condition is REFUTED, not VERIFIED. The dictionary is
# a trusted premise, like every grounding rule: it is small, it is
# printed here, and any fragment it does not cover makes the whole
# sentence UNSUPPORTED.
_OPAQUE_PATTERNS = [
    ("citizen", r"a canadian citizen"),
    ("on_polling_day", r"on polling day"),
    ("before_taxation_year_end", r"before the end of the taxation year"),
    ("resident_of_canada", r"a resident of canada"),
]

# Sentence scaffolding that carries no condition: subjects, copulas,
# and positive qualification outcomes. Anything left over after these
# and the opaque patterns are removed blocks grounding.
_INERT_PATTERNS = [
    r"\bevery person\b", r"\ba person\b", r"\bthe person\b",
    r"\ban individual\b", r"\bthe individual\b", r"\bthe applicant\b",
    r"\bthe pension transferee\b", r"\ba member\b", r"\bthe member\b",
    r"\bwho\b", r"\bwhich\b", r"\band\b", r"\bis\b", r"\bhas\b", r"\bbe\b",
    r"\bqualified as an elector\b", r"\bqualified\b", r"\beligible\b",
    r"\bentitled\b", r"\bthe\b", r"\ba\b", r"\ban\b",
]

_PARTIAL_NOTE = (
    "Scope of rule {rule}: this certificate covers the conditions the "
    "rule grounds, listed in the reference expression. Conditions "
    "carried as opaque predicates are named in the notes; the "
    "certificate does not establish what makes an opaque predicate "
    "true.")


def _ground_partial_age(text, pattern, rule_id, get_n, blockers=None,
                        number_words=None, opaque_patterns=None,
                        inert_patterns=None):
    """Shared engine for G3, G4 and G3FR: one age condition inside a
    real statutory sentence.

    Guards: exactly one match, no other number in the sentence
    (digit or spelled) besides the threshold itself, which may be
    digits or spelled out, and no negative, disqualifying,
    conditional or permissive force. Every other fragment of the sentence must be inert
    scaffolding or a declared opaque condition; anything else makes
    the sentence UNSUPPORTED. Nothing is dropped silently: an opaque
    condition becomes a conjunct in the reference, so a model that
    omits it is REFUTED with a counterexample.
    """
    blockers = _PARTIAL_BLOCKERS if blockers is None else blockers
    number_words = _NUMBER_WORDS if number_words is None else number_words
    opaque_patterns = _OPAQUE_PATTERNS if opaque_patterns is None else opaque_patterns
    inert_patterns = _INERT_PATTERNS if inert_patterns is None else inert_patterns
    matches = list(pattern.finditer(text))
    if not matches:
        return None
    if len(matches) > 1:
        raise UnsupportedSource(
            f"outside the supported fragment: more than one age phrase; "
            f"{rule_id} grounds a single age condition")
    m0 = matches[0]
    rest = text[:m0.start()] + " " + text[m0.end():]
    if re.search(r"\d+", rest):
        raise UnsupportedSource(
            "outside the supported fragment: the sentence carries other "
            "numbers besides the age threshold; the partial-age rules "
            "ground a single age condition in a sentence whose only "
            "other quantity is none")
    if re.search(number_words, rest, flags=re.IGNORECASE):
        raise UnsupportedSource(
            "outside the supported fragment: the sentence contains a "
            "spelled-out number besides the age threshold; the "
            "partial-age rules ground a single age condition and read "
            "no other quantity, spelled or not")
    for pat, why in blockers:
        if re.search(pat, text, flags=re.IGNORECASE):
            raise UnsupportedSource(
                f"outside the supported fragment: the sentence contains "
                f"{why}; {rule_id} grounds an unqualified affirmative "
                "age condition only")
    m = matches[0]
    n = get_n(m)
    if n > AGE_MAX:
        raise UnsupportedSource(
            f"threshold {n} lies outside the declared age domain 0..{AGE_MAX}")

    # Remainder audit: remove the age phrase, then account for every
    # remaining fragment as opaque condition or inert scaffolding.
    remainder = (text[:m.start()] + " " + text[m.end():]).lower()
    opaque = []  # (var, span) in sentence order
    for var, pat in opaque_patterns:
        om = re.search(rf"\b{pat}\b", text, flags=re.IGNORECASE)
        if om:
            opaque.append((var, _span(text, om.start(), om.end(), rule_id)))
            remainder = re.sub(rf"\b{pat}\b", " ", remainder, flags=re.IGNORECASE)
    for pat in inert_patterns:
        remainder = re.sub(pat, " ", remainder, flags=re.IGNORECASE)
    leftover = re.sub(r"[^a-zàâäéèêëïîôöùûüÿçœæ]+", " ", remainder).strip()
    if leftover:
        raise UnsupportedSource(
            f"outside the supported fragment: the fragment {leftover!r} is "
            f"neither scaffolding nor a declared opaque condition; "
            f"{rule_id} will not drop it silently")

    expr = Expr.compare("age", ">=", n)
    domain = int_domain("age", 0, AGE_MAX, unit="years")
    notes = [_PARTIAL_NOTE.format(rule=rule_id)]
    spans = [_span(text, m.start(), m.end(), rule_id)]
    if opaque:
        bool_domain = Domain(variables={
            var: {"type": "bool", "values": [False, True]}
            for var, _ in opaque})
        domain = merge_domains(domain, bool_domain)
        expr = Expr.and_(expr, *[Expr.var(var) for var, _ in opaque])
        for var, span in opaque:
            spans.append(span)
            notes.append(
                f"Opaque condition: the words {span['text']!r} are carried "
                f"as the uninterpreted predicate {var}. The certificate "
                "does not establish what makes it true.")
    return Interpretation(
        expr=expr, domain=domain, rules_used=[rule_id], spans=spans,
        quantity="age", notes=notes)


def _ground_g3(text: str) -> Interpretation | None:
    return _ground_partial_age(text, _G3_PATTERN, "G3-age-or-older",
                               lambda m: _parse_number(m.group(1)))


def _ground_g4(text: str) -> Interpretation | None:
    return _ground_partial_age(
        text, _G4_PATTERN, "G4-attained-age",
        lambda m: _parse_number(m.group(1) or m.group(2) or m.group(3)))


# --- French counterpart (G3FR): the bilingual seed -------------------
# Canadian federal law is enacted in English and French, both
# authoritative. One French shape is grounded today, under the same
# guards, so the two official texts of the same provision can be
# grounded independently and their references compared. That
# comparison is the triangulation seed: if the two references ever
# disagree, the divergence is a finding, not a modelling choice.

_G3FR_PATTERN = re.compile(r"a (\d+) ans ou plus", re.IGNORECASE)

_FR_BLOCKERS = [
    (r"\bne\b|\bpas\b|\baucun\w*\b|\bnul\b|\bjamais\b", "negation"),
    (r"\bsauf\b|à moins|\bexcepté\b", "an exception or qualification"),
    (r"\bmai\b|\bpeut\b", "permission modality"),
    (r";", "multiple clauses separated by a semicolon"),
]

_FR_NUMBER_WORDS = (
    r"\b(?:deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|"
    r"treize|quatorze|quinze|seize|vingt|trente|quarante|cinquante|"
    r"soixante|cent)\b")

_FR_OPAQUE_PATTERNS = [
    ("citizen", r"citoyen canadien"),
    ("on_polling_day", r"le jour du scrutin"),
]

_FR_INERT_PATTERNS = [
    r"\btout\b", r"\btoute\b", r"\bqui\b", r"\ble\b", r"\bla\b",
    r"\bles\b", r"\bde\b", r"\bdu\b", r"\bdes\b", r"\bau\b", r"\baux\b",
    r"\ba\b", r"\best\b", r"\bqualité d['’]électeur\b",
]


def _ground_g3fr(text: str) -> Interpretation | None:
    return _ground_partial_age(
        text, _G3FR_PATTERN, "G3FR-ans-ou-plus",
        lambda m: _parse_number(m.group(1)),
        blockers=_FR_BLOCKERS, number_words=_FR_NUMBER_WORDS,
        opaque_patterns=_FR_OPAQUE_PATTERNS,
        inert_patterns=_FR_INERT_PATTERNS)


# Whole-clause interval grammar. The role is the single subject of
# the condition. No corpus identifiers, default outcome or implicit age.
_INTERVAL = re.compile(
    rf"\s*(?:an?|the|every|each) (?:applicant|employee|person|individual|worker|member) "
    rf"(?P<mode>must be|shall be|is) (?P<low>at least|over|more than) "
    rf"(?P<a>{_WNUM}),? (?:but|and) "
    rf"(?P<high>under|less than|at most|no more than) (?P<b>{_WNUM}) "
    rf"years (?:old|of age)\.?\s*", re.IGNORECASE)


def _ground_interval(text):
    m = _INTERVAL.fullmatch(text)
    if not m:
        return None
    lower = ">=" if m["low"].lower() == "at least" else ">"
    upper = "<" if m["high"].lower() in ("under", "less than") else "<="
    a, b = _parse_number(m["a"]), _parse_number(m["b"])
    if b > AGE_MAX or a + (lower == ">") > b - (upper == "<"):
        raise UnsupportedSource("empty or out-of-range whole-year interval")
    rid = "G5-age-interval"
    return Interpretation(
        Expr.and_(Expr.compare("age", lower, a), Expr.compare("age", upper, b)),
        int_domain("age", 0, AGE_MAX, unit="years"), rules_used=[rid],
        spans=[_span(text, m.start("low"), m.end("a"), rid),
               _span(text, m.start("high"), m.end("b"), rid)],
        quantity="age", modality=None if m["mode"].lower() == "is" else "obligation")


def interpret_source(source_text: str) -> Interpretation:
    """Build the reference interpretation for a source text.

    Raises UnsupportedSource when no declared grounding rule applies to
    the *whole* source. Spans are computed against the text exactly as
    given, so offsets in a certificate always index the certificate's
    own source text.
    """
    interval = _ground_interval(source_text)
    if interval is not None:
        return interval
    g2 = _ground_g2(source_text)
    if g2 is not None:
        return g2
    g3 = _ground_g3(source_text)
    if g3 is not None:
        return g3
    g4 = _ground_g4(source_text)
    if g4 is not None:
        return g4
    g3fr = _ground_g3fr(source_text)
    if g3fr is not None:
        return g3fr
    for pattern, quantity, qmax in _CLAUSES:
        m = pattern.match(source_text)
        if m:
            phrase = re.sub(r"\s+", " ", m.group("phrase").lower())
            rule_id, op = _THRESHOLD_MAP[phrase]
            n = _parse_number(m.group("n"))
            if n > qmax:
                raise UnsupportedSource(
                    f"threshold {n} lies outside the declared domain "
                    f"0..{qmax} for {quantity}; equivalence over a domain "
                    "that excludes the threshold would be vacuous")
            start, end = m.span("phrase")[0], m.span("n")[1]
            return Interpretation(
                expr=Expr.compare(quantity, op, n),
                domain=int_domain(quantity, 0, qmax, unit="years" if quantity == "age" else "hours"),
                rules_used=[rule_id],
                spans=[_span(source_text, start, end, rule_id)],
                quantity=quantity, modality="obligation",
                notes=["Modality: the source states an obligation "
                       "(must/shall). The certificate records the "
                       "deontic force of the source separately from "
                       "the propositional content; a candidate that "
                       "states a different force, or none, is a "
                       "different claim and is REFUTED."])
    raise UnsupportedSource(
        "no declared grounding rule applies to the whole source; the "
        "supported shapes are listed in semantica/grounding.py (G1a, G1b, "
        "G1c, G2, G3, G4). Nothing was read partially.")
