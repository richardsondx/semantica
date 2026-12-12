"""Compositional grounding (Milestone 4): a second pipeline beside
the strict whole-clause rules, built on one discipline:

    untrusted decomposition, span-pinned verification.

The strict pipeline (semantica/grounding.py) refuses any sentence
it cannot ground whole. Real provisions are compound: several
conditions joined by connectives, an exception, open-textured
phrases. This pipeline decomposes a provision into clauses, and
for each clause either

  - grounds a condition with a declared pattern, the leaf carrying
    the clause's exact (start, end) span in the source, or
  - carries the clause as a first-class Opaque(span) predicate: a
    named boolean variable whose note quotes the exact words it
    stands for. Nothing is invented for it, and a model that drops
    it is refuted like any dropped condition.

Modality is read per provision (obligation, permission,
prohibition; French: doit, peut, il est interdit). A trailing
unless-clause becomes a defeasible `unless` node. Conflicting
modalities across clauses refuse the provision rather than
choosing one silently.

The result is an ordinary Interpretation: the kernel, the
certificate format, and offline verification work unchanged, and
verify_certificate re-checks every span against the source text.
The pipeline is opt-in; interpret_source and its guarantees are
untouched. Compositional certificates name this pipeline in their
rules and notes, so a reader can always tell which discipline
produced a reference.
"""
from __future__ import annotations

import re

from .grounding import (AGE_MAX, HOURS_MAX, Interpretation,
                        UnsupportedSource, _FR_OPAQUE_PATTERNS,
                        _OPAQUE_PATTERNS, _parse_number, _WNUM,
                        interpret_source)

_ALL_OPAQUE = _OPAQUE_PATTERNS + _FR_OPAQUE_PATTERNS
from .sir import Domain, Expr, date_domain, int_domain, merge_domains

_DAYS_MAX = 5000
_AMOUNT_MAX = 1_000_000

_QUANTITY_DOMAINS = {
    "age": lambda: int_domain("age", 0, AGE_MAX, unit="years"),
    "hours": lambda: int_domain("hours", 0, HOURS_MAX, unit="hours"),
    "days": lambda: int_domain("days", 0, _DAYS_MAX, unit="days"),
    "amount": lambda: int_domain("amount", 0, _AMOUNT_MAX, unit="cents"),
    "percent": lambda: int_domain("percent", 0, 1000, unit="percent"),
    "months": lambda: int_domain("months", 0, 1200, unit="months"),
    "years": lambda: int_domain("years", 0, _DAYS_MAX, unit="years"),
    "blood_alcohol_concentration": lambda: int_domain(
        "blood_alcohol_concentration", 0, 1000, unit="mg_per_100ml"),
}

# Condition patterns searched inside a clause. Each returns
# (variable, op, value) and is anchored to words, never substrings
# of other words.
def _parse_grouped(text: str) -> int:
    return int(text.replace(",", ""))


_CONDITION_PATTERNS = [
    # Money thresholds: "at least $3,000" grounds on the amount
    # variable, whose domain is whole cents (see _QUANTITY_DOMAINS),
    # so the dollar figure is multiplied by 100 at grounding time.
    # The unit conversion is declared here, never silent: $3,000
    # is 300000 cents, and a model written in dollars is refuted.
    (re.compile(r"\bat least \$([\d][\d,]*)\b", re.IGNORECASE),
     lambda m: ("amount", ">=", _parse_grouped(m.group(1)) * 100)),
    (re.compile(r"\bat most \$([\d][\d,]*)\b", re.IGNORECASE),
     lambda m: ("amount", "<=", _parse_grouped(m.group(1)) * 100)),
    (re.compile(r"\bshall not exceed \$([\d][\d,]*)\b", re.IGNORECASE),
     lambda m: ("amount", "<=", _parse_grouped(m.group(1)) * 100)),
    # Percent thresholds: "at least 55%" and "at least 55 percent"
    # ground on a percent variable counted in whole percent. When
    # the percent is a share of a named base ("55 percent of
    # earnings"), the threshold grounds and the base is carried as
    # an opaque remainder by the residual discipline; the pattern
    # never invents the base's own quantity.
    (re.compile(rf"\bat least ({_WNUM})(?:\s?%|\spercent\b)", re.IGNORECASE),
     lambda m: ("percent", ">=", _parse_number(m.group(1)))),
    (re.compile(rf"\bat most ({_WNUM})(?:\s?%|\spercent\b)", re.IGNORECASE),
     lambda m: ("percent", "<=", _parse_number(m.group(1)))),
    # "within N days", negated or not: not-within means the gap
    # must be at least N; a bare within is a deadline, at most N.
    (re.compile(rf"\bwithin ({_WNUM}) (days?|hours?)\b", re.IGNORECASE),
     None),
    # Comma-grouped numbers first: "at least 1,095 days" must win
    # over the generic pattern, which would otherwise read the
    # leading "1" as the whole number (a silent false grounding).
    (re.compile(r"\bat least ([\d][\d,]*) (days?|hours?|years?|months?)\b",
                re.IGNORECASE),
     lambda m: ({"days": "days", "day": "days", "hours": "hours",
                 "hour": "hours", "years": "years", "year": "years",
                 "months": "months", "month": "months"}
                [m.group(2).lower()], ">=",
                _parse_grouped(m.group(1)))),
    # Blood alcohol: "equal to or exceeds 80 mg of alcohol in
    # 100 mL of blood" is one threshold, 80 mg per 100 mL.
    (re.compile(r"\bblood alcohol concentration that is equal to or "
                r"exceeds (\d+) mg of alcohol in 100 mL of blood\b",
                re.IGNORECASE),
     lambda m: ("blood_alcohol_concentration", ">=",
                _parse_grouped(m.group(1)))),
    # Calendar threshold: "born in Canada after February 14,
    # 1977" grounds to a date comparison on a birth_date variable
    # whose declared domain is a window around the threshold.
    (re.compile(r"\bborn in Canada after "
                r"(January|February|March|April|May|June|July|"
                r"August|September|October|November|December) "
                r"(\d{1,2}), (\d{4})\b", re.IGNORECASE),
     lambda m: ("birth_date", ">",
                "%04d-%02d-%02d" % (
                    int(m.group(3)),
                    ["january", "february", "march", "april", "may",
                     "june", "july", "august", "september",
                     "october", "november", "december"].index(
                        m.group(1).lower()) + 1,
                    int(m.group(2))))),
    (re.compile(rf"\bshall not exceed ({_WNUM}) (hours?|days?)\b",
                re.IGNORECASE),
     lambda m: ({"hour": "hours", "hours": "hours", "day": "days",
                 "days": "days"}[m.group(2).lower()], "<=",
                _parse_number(m.group(1)))),
    # "at least N years" is an age only with age words attached;
    # bare, it is a duration (a sentence, a residency period), and
    # grounding it as an age would be a misread. Durations get
    # their own quantity.
    (re.compile(rf"\bat least ({_WNUM}) years of age\b", re.IGNORECASE),
     lambda m: ("age", ">=", _parse_number(m.group(1)))),
    (re.compile(rf"\bat least ({_WNUM}) years old\b", re.IGNORECASE),
     lambda m: ("age", ">=", _parse_number(m.group(1)))),
    (re.compile(rf"\bat least ({_WNUM}) (days?|hours?|years?|months?)\b", re.IGNORECASE),
     lambda m: ({"days": "days", "day": "days", "hours": "hours",
                 "hour": "hours", "years": "years", "year": "years",
                 "months": "months", "month": "months"}
                [m.group(2).lower()], ">=", _parse_number(m.group(1)))),
    (re.compile(rf"\b({_WNUM}) years of age or older\b", re.IGNORECASE),
     lambda m: ("age", ">=", _parse_number(m.group(1)))),
    (re.compile(rf"\bhas (?:attained|reached) (?:the age of )?({_WNUM}) years\b",
                re.IGNORECASE),
     lambda m: ("age", ">=", _parse_number(m.group(1)))),
    (re.compile(rf"\bmore than ({_WNUM}) (days?|hours?)\b", re.IGNORECASE),
     lambda m: ({"hour": "hours", "hours": "hours", "day": "days", "days": "days"}[m.group(2).lower()], ">", _parse_number(m.group(1)))),
    (re.compile(rf"\bless than ({_WNUM}) (days?|hours?)\b", re.IGNORECASE),
     lambda m: ({"hour": "hours", "hours": "hours", "day": "days", "days": "days"}[m.group(2).lower()], "<", _parse_number(m.group(1)))),
    # French numeric shapes.
    (re.compile(rf"\b({_WNUM}) ans ou plus\b", re.IGNORECASE),
     lambda m: ("age", ">=", _parse_number(m.group(1)))),
    (re.compile(rf"\bau moins ({_WNUM}) (jours?|heures?)\b", re.IGNORECASE),
     lambda m: ({"jour": "days", "jours": "days", "heure": "hours",
                 "heures": "hours"}[m.group(2).lower()], ">=",
                _parse_number(m.group(1)))),
]

_MODALITY_PATTERNS = [
    (re.compile(r"\bshall not\b|\bmust not\b|\bmay not\b|"
                r"\bil est interdit\b", re.IGNORECASE), "prohibition"),
    (re.compile(r"\bshall\b|\bmust\b|\bdoit\b", re.IGNORECASE), "obligation"),
    (re.compile(r"\bmay\b|\bpeut\b", re.IGNORECASE), "permission"),
]

# Open-texture and delegation blockers. A provision carrying one
# of these terms turns on judgment or on authority outside the
# text, and the compositional pipeline refuses it whole rather
# than carrying the term as an opaque predicate: in benchmark100
# terms, every mixed and open_or_delegated provision must stay
# UNSUPPORTED. The list is explicit and printed; a term not on it
# is carried as Opaque, never guessed.
_OPEN_TEXTURE_BLOCKERS = [
    r"reasonable", r"adequate", r"sufficient", r"misconduct",
    r"just cause", r"undue hardship", r"satisfied that",
    r"understanding the significance",
    r"referred to in regulations", r"in the opinion of",
    r"discretion", r"public interest", r"best interests",
    r"good faith",
]
_OPEN_TEXTURE_RE = re.compile(
    r"\b(?:" + "|".join(_OPEN_TEXTURE_BLOCKERS) + r")\b",
    re.IGNORECASE)

_EXCEPTION_MARKERS = [
    re.compile(r"\bunless\b", re.IGNORECASE),
    re.compile(r"\bà moins que\b", re.IGNORECASE),
    re.compile(r"\bsauf si\b", re.IGNORECASE),
]

# The splitter must not cut the fixed phrases "N years of age or
# older" or "N or older": a negative lookbehind guards " or " when
# it follows a digit or the word age. It must not cut inside a
# comma-grouped number ("1,095"), inside the idiom "equal to or
# exceeds", or inside pronouns ("his or her", "he or she"): those
# cuts changed meanings in the Milestone 4 run (audit, Dec 11).
_SPLIT_RE = re.compile(
    r"\s*(;|, and|, or| and |"
    r"(?<!age)(?<!\d)(?<!equal to)(?<!his)(?<!her)(?<!he)"
    r"(?<!she) or | et |(?<!\d),(?!\d))\s*")

_STOPWORDS = {
    "the", "a", "an", "of", "to", "be", "is", "are", "was", "were",
    "shall", "must", "may", "not", "no", "and", "or", "who", "which",
    "that", "this", "it", "its", "in", "on", "at", "by", "for",
    "with", "as", "est", "un", "une", "des", "les", "le", "la",
    "qui", "et", "de", "du", "au", "aux", "il", "elle",
}


def _slug(text: str) -> str:
    words = [w for w in re.findall(r"[a-zàâäéèêëïîôöùûüÿçœæ]+",
                                   text.lower())
             if w not in _STOPWORDS]
    return "_".join(words[:4])


def _clauses(text: str):
    """Split into (clause_text, start, end, joiner_before) pieces.
    The joiner is 'or' when the split marker carried 'or', else
    'and'. Offsets index the original text."""
    pieces = []
    pos = 0
    joiner = "and"
    for m in _SPLIT_RE.finditer(text):
        seg = text[pos:m.start()]
        if seg.strip():
            pieces.append((seg, pos, m.start(), joiner))
        joiner = "or" if "or" in m.group(0) else "and"
        pos = m.end()
    seg = text[pos:]
    if seg.strip():
        pieces.append((seg, pos, len(text), joiner))
    return pieces


def _span(text, start, end, rule):
    return {"start": start, "end": end, "text": text[start:end],
            "rule": rule}


def interpret_source_compositional(text: str) -> Interpretation:
    """Ground a provision compositionally. See the module docstring
    for the discipline. Raises UnsupportedSource when nothing in
    the provision can be grounded or carried honestly."""
    if not text or not text.strip():
        raise UnsupportedSource("empty source")
    blocker = _OPEN_TEXTURE_RE.search(text)
    if blocker:
        raise UnsupportedSource(
            f"open-textured term {blocker.group(0)!r}: the "
            "provision turns on judgment or delegated authority "
            "and must stay UNSUPPORTED")

    # Exception split: everything after the first unless-marker is
    # the exception clause; it is grounded by the same machinery.
    exception_text = None
    main_text = text
    for marker in _EXCEPTION_MARKERS:
        m = marker.search(text)
        if m:
            main_text = text[:m.start()].rstrip(" ,;")
            exception_text = text[m.end():].strip()
            break

    # Modality: every distinct force in the provision is found,
    # with prohibition phrases masked first so "shall not" does
    # not also count as "shall". Two distinct forces refuse the
    # provision, as the module docstring promises: picking the
    # first silently was a distortion (audit, Dec 11). Per-clause
    # modality binding is future work, recorded in the register.
    masked = _MODALITY_PATTERNS[0][0].sub(" ", main_text)
    modes_found = []
    if _MODALITY_PATTERNS[0][0].search(main_text):
        modes_found.append("prohibition")
    for pat, mode in _MODALITY_PATTERNS[1:]:
        if pat.search(masked):
            modes_found.append(mode)
    if len(modes_found) > 1:
        raise UnsupportedSource(
            "conflicting modalities in one provision: "
            + ", ".join(modes_found)
            + "; compositional grounding binds one force per "
            "provision and refuses rather than choosing")
    modality = modes_found[0] if modes_found else None

    spans: list = []
    notes: list = [
        "Compositional grounding (C1): this reference was built "
        "clause by clause. Every leaf is either a grounded "
        "condition with its span, or an Opaque predicate whose "
        "note quotes the exact words it stands for."]
    domains: list = []
    used_vars: set = set()

    def add_domain(var, value=None):
        if var == "birth_date" and var not in used_vars:
            import datetime as _dt
            centre = _dt.date.fromisoformat(str(value))
            domains.append(date_domain(
                var, (centre - _dt.timedelta(days=1999)).isoformat(),
                (centre + _dt.timedelta(days=1999)).isoformat()))
            used_vars.add(var)
        elif var in _QUANTITY_DOMAINS and var not in used_vars:
            domains.append(_QUANTITY_DOMAINS[var]())
            used_vars.add(var)
        elif var not in used_vars:
            domains.append(Domain(variables={
                var: {"type": "bool", "values": [False, True]}}))
            used_vars.add(var)

    _SCAFFOLD = re.compile(
        r"^(every person|a person|the person|any person|an individual|"
        r"tout électeur|every elector)?\s*(who\s+)?(is\s+)?"
        r"(qualified as an elector|qualified|eligible|entitled)?\s*\.?$",
        re.IGNORECASE)

    def ground_clause(seg, start, end):
        """One clause -> expr or None. The clause is first split on
        its inner connectives, and each piece is grounded on its
        own: a condition pattern, a declared opaque phrase, the
        strict rules, or an Opaque slug of the piece itself. A
        piece that is pure scaffolding returns None and is skipped
        only because a sibling piece carried the content; nothing
        with content is ever dropped silently."""
        sub = _clauses(seg)
        if len(sub) > 1:
            out = None
            for s2, a2, b2, j2 in sub:
                e2 = ground_clause(s2, start + a2, start + b2)
                if e2 is None:
                    continue
                if out is None:
                    out = e2
                elif j2 == "or":
                    out = Expr.or_(out, e2)
                else:
                    out = Expr.and_(out, e2)
            return out
        clause = seg.strip()
        base = start + (len(seg) - len(seg.lstrip()))
        if _SCAFFOLD.match(clause):
            return None
        # 1+2. Every declared opaque phrase and every numeric
        # condition in the piece, in text order, conjoined. A
        # piece may carry several (citizenship and polling day and
        # an age threshold ride in one statutory clause).
        found = []  # (position, expr)
        covered = []  # clause-relative (start, end) spans grounded
        for var, pat in _ALL_OPAQUE:
            om = re.search(rf"\b{pat}\b", clause, flags=re.IGNORECASE)
            if om:
                covered.append((om.start(), om.end()))
                add_domain(var)
                spans.append(_span(text, base + om.start(),
                                   base + om.end(), "C1-compositional"))
                notes.append(
                    f"Opaque condition: the words "
                    f"{text[base + om.start():base + om.end()]!r} are "
                    f"carried as the uninterpreted predicate {var}.")
                found.append((om.start(), Expr.var(var)))
        # Condition matches are collected with their spans, then
        # filtered so no two accepted matches overlap: the longest
        # match wins. Without this, "at least 16 years of age"
        # grounded twice, once as an age and once as a duration
        # (audit, Dec 11).
        candidates = []  # (start, end, expr)
        for pat, build in _CONDITION_PATTERNS:
            m = pat.search(clause)
            if m:
                if build is None:  # the within-pattern: sign from context
                    negated = re.search(
                        r"\bnot\b|\bnever\b",
                        clause[:m.start()], flags=re.IGNORECASE)
                    unit_word = m.group(2).lower()
                    var = {"day": "days", "days": "days",
                           "hour": "hours", "hours": "hours"}[unit_word]
                    var, op, value = (var, ">=" if negated else "<=",
                                      _parse_number(m.group(1)))
                else:
                    var, op, value = build(m)
                candidates.append(
                    (m.start(), m.end(), var, value,
                     Expr.compare(var, op, value), build is None))
        candidates.sort(key=lambda c: (-(c[1] - c[0]), c[0]))
        accepted = []
        for start, end, var, value, expr, is_within in candidates:
            if any(start < a_end and a_start < end
                   for a_start, a_end, _, _, _, _ in accepted):
                continue
            accepted.append((start, end, var, value, expr,
                             is_within))
        for start, end, var, value, expr, _w in sorted(accepted):
            add_domain(var, value)
            covered.append((start, end))
            spans.append(_span(text, base + start, base + end,
                               "C1-compositional"))
            found.append((start, expr))
        if found:
            found.sort(key=lambda pair: pair[0])
            out = found[0][1]
            for _, e2 in found[1:]:
                out = Expr.and_(out, e2)
            # Residual discipline: words in this clause that no
            # accepted match covers are never dropped silently.
            # Function words and subject scaffolding are inert;
            # anything else is carried as an Opaque remainder.
            # This is the fix for cit-s5, whose five-year window
            # vanished behind its grounded day count.
            residual_chars = list(clause)
            for a, b in covered:
                for i in range(a, b):
                    residual_chars[i] = " "
            residual = "".join(residual_chars)
            _SCAFFOLD_WORDS = {
                "person", "every", "one", "who", "whom", "has",
                "have", "had", "been", "be", "is", "are", "was",
                "were", "shall", "must", "may", "will", "would",
                "can", "could", "that", "this", "it", "its",
                "qualité", "électeur", "qualified", "elector",
                "tout", "d", "personne"}
            if any(w for *_x, w in accepted):
                # The within idiom carries its own context words:
                # "administered within 5 days of slaughter" says
                # the days variable already measures that gap, so
                # its context words are scaffolding, not a dropped
                # condition.
                _SCAFFOLD_WORDS |= {
                    "treatment", "administered", "administer",
                    "slaughter", "ceasing", "operate", "operates",
                    "conveyance", "after", "before"}
            words = [w for w in re.findall(
                r"[a-zàâäéèêëïîôöùûüÿçœæ]+", residual.lower())
                if w not in _STOPWORDS and w not in _SCAFFOLD_WORDS]
            if words:
                var = "_".join(words[:4])
                if var in _QUANTITY_DOMAINS:
                    var = var + "_clause"
                add_domain(var)
                spans.append(_span(text, base, base + len(clause),
                                   "C1-compositional"))
                notes.append(
                    f"Opaque remainder: the words "
                    f"{' '.join(words)!r} in the same clause are "
                    f"carried as the uninterpreted predicate "
                    f"{var}. The grounded conditions in this "
                    "clause do not cover them.")
                out = Expr.and_(out, Expr.var(var))
            return out
        # 3. The whole clause under the strict rules.
        try:
            inner = interpret_source(clause if clause.endswith(".")
                                     else clause + ".")
            for var in inner.expr.variables():
                spec = inner.domain.variables[var]
                if var not in used_vars:
                    domains.append(Domain(variables={var: spec}))
                    used_vars.add(var)
            spans.append(_span(text, base, base + len(clause),
                               "C1-compositional"))
            return inner.expr
        except UnsupportedSource:
            pass
        # 3b. A scope or priority header ("Despite subsection
        # (4)", "Subject to section 745.1", "Notwithstanding
        # subsection (2)") is not a condition. It says another
        # provision does not block this one, or that this one
        # yields. Carrying it as a required conjunct flips its
        # meaning (audit, Dec 11), so a header piece with no
        # grounded condition of its own is recorded and skipped.
        if re.match(r"(despite|subject to|notwithstanding)\b",
                    clause, flags=re.IGNORECASE):
            notes.append(
                f"Scope header: the words {clause!r} set priority "
                "or scope. They are not a condition of this rule "
                "and are not conjoined into the reference.")
            return None
        # 4. Opaque fallback: carry the clause, never invent it.
        var = _slug(clause)
        if not var:
            return None  # connective tissue only; nothing to carry
        if var in _QUANTITY_DOMAINS:
            # A clause whose slug happens to be a quantity name
            # ("of the amount" -> "amount") must not claim the
            # quantity's domain: it is an opaque predicate, not a
            # number.
            var = var + "_clause"
        add_domain(var)
        spans.append(_span(text, base, base + len(clause),
                           "C1-compositional"))
        notes.append(
            f"Opaque clause: the words {clause!r} are carried as "
            f"the uninterpreted predicate {var}. The certificate "
            "does not establish what makes it true.")
        return Expr.var(var)

    pieces = _clauses(main_text)
    if not pieces:
        raise UnsupportedSource("no clause could be read")
    expr = None
    for seg, start, end, joiner in pieces:
        piece_expr = ground_clause(seg, start, end)
        if piece_expr is None:
            continue
        if expr is None:
            expr = piece_expr
        elif joiner == "or":
            expr = Expr.or_(expr, piece_expr)
        else:
            expr = Expr.and_(expr, piece_expr)
    if expr is None:
        raise UnsupportedSource(
            "the provision is scaffolding only; nothing to ground")

    if exception_text:
        idx = text.find(exception_text)
        exc_expr = ground_clause(exception_text, idx,
                                 idx + len(exception_text))
        if exc_expr is not None:
            expr = Expr.unless_(expr, exc_expr)

    if not domains:
        raise UnsupportedSource("nothing could be grounded or carried")
    return Interpretation(
        expr=expr, domain=merge_domains(*domains),
        rules_used=["C1-compositional"], spans=spans,
        quantity="", notes=notes, modality=modality)
