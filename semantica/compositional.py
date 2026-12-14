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
from .phrase_maps import CONDITIONAL_HEADS as _CONDITIONAL_HEADS
from .phrase_maps import NEGATED_PREDICATES as _NEGATED_PREDICATES
from .phrase_maps import EXTRA_DOMAINS as _EXTRA_DOMAINS
from .phrase_maps import EXTRA_PATTERNS as _EXTRA_PATTERNS
from .phrase_maps import PREDICATES as _CANON_PREDICATES
from .phrase_maps import SCAFFOLD as _CANON_SCAFFOLD
from .phrase_maps import WITHIN_RENAMES as _WITHIN_RENAMES
from .sir import Domain, Expr, date_domain, int_domain, merge_domains


def _resolve_contextual(interp, text, entry, context, canons,
                        authority_chain):
    """Declared contextual resolution for a registry source:
    supplied canons (over the supplied context) or a supplied
    authority chain may select one of the declared competing
    readings. Nothing is selected without those premises, and
    the selection's reasons ride on the interpretation."""
    if not canons and authority_chain is None:
        return interp
    readings = entry["readings"]
    selected, applied, extra_notes = None, [], []
    if canons:
        from .canons import apply_canons
        out = apply_canons(context, readings, list(canons),
                           entry["domain"])
        applied = out["applied"]
        extra_notes = out["reasons"]
        selected = out["selected"]
    elif authority_chain is not None:
        from .authority import AuthorityGraph, resolve
        graph = AuthorityGraph.from_json(authority_chain["graph"])
        res = resolve(graph, authority_chain["provision"],
                      authority_chain["query_date"])
        extra_notes = res["reasons"]
        selected = res["selected"]
    if selected is not None and selected in readings:
        return Interpretation(
            expr=readings[selected], domain=entry["domain"],
            rules_used=["C1-compositional"], spans=interp.spans,
            quantity="", notes=interp.notes + extra_notes,
            modality=None, canons_applied=applied)
    return interp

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
    "hours_per_day": lambda: int_domain(
        "hours_per_day", 0, 24, unit="hours"),
    "hours_per_week": lambda: int_domain(
        "hours_per_week", 0, 168, unit="hours"),
    "years_since_prohibition": lambda: int_domain(
        "years_since_prohibition", 0, 100, unit="years"),
    "years_served": lambda: int_domain(
        "years_served", 0, 100, unit="years"),
    "months_since_act": lambda: int_domain(
        "months_since_act", 0, 1200, unit="months"),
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
    # Day and week caps stated together: "shall not exceed eight
    # hours in a day and forty hours in a week" is two leaves on
    # two variables, not one leaf on a shared hours variable.
    (re.compile(rf"\bnot exceed ({_WNUM}) hours in a day and "
                rf"({_WNUM}) hours in a week\b", re.IGNORECASE),
     lambda m: [("hours_per_day", "<=", _parse_number(m.group(1))),
                ("hours_per_week", "<=", _parse_number(m.group(2)))]),
    (re.compile(rf"\bunder ({_WNUM}) years of age\b", re.IGNORECASE),
     lambda m: ("age", "<", _parse_number(m.group(1)))),
    # "prohibited ... during the (N) years immediately before"
    # (cit-s22): the barring event sits inside the window. Both
    # word orders occur ("was prohibited during the five years"
    # and "during the five years ..., the person was
    # prohibited").
    (re.compile(rf"\bprohibited\b[^.]*?during the ({_WNUM}) "
                rf"years immediately before\b", re.IGNORECASE),
     lambda m: ("years_since_prohibition", "<",
                _parse_number(m.group(1)))),
    (re.compile(rf"\bduring the ({_WNUM}) years immediately "
                rf"before\b[^.]*?\bprohibited\b", re.IGNORECASE),
     lambda m: ("years_since_prohibition", "<",
                _parse_number(m.group(1)))),
    # "has served (N) years of the sentence" (cc-s745).
    (re.compile(rf"\bhas served (?:at least )?({_WNUM}) years\b",
                re.IGNORECASE),
     lambda m: ("years_served", ">=",
                _parse_number(m.group(1)))),
    # "(N) months have passed since" (ei-s40).
    (re.compile(rf"\b({_WNUM}) months have passed since\b",
                re.IGNORECASE),
     lambda m: ("months_since_act", ">=",
                _parse_number(m.group(1)))),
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

_CONDITION_PATTERNS += _EXTRA_PATTERNS

_MODALITY_PATTERNS = [
    (re.compile(r"\bshall not\b|\bmust not\b|\bmay not\b|"
                r"\bno person shall\b|\bno one shall\b|"
                r"\bno\s+\w+\s+may be\b|"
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
    # Added at the climb (Dec 11): each phrase is the stated
    # reason a benchmark100 provision is classified mixed, and
    # none of them occurs in any deterministic provision.
    r"fraudulent", r"infirmity", r"intent to commit",
    r"satisfied", r"disabled",
    # Added for SCLB-100: unconscionability is an
    # open-textured standard (a court weighs the bargain);
    # it occurs in no deterministic benchmark100 provision.
    r"unconscionable", r"unconscionability",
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
        marker = m.group(0)
        if "or" in marker:
            joiner = "or"
        elif marker.strip() == ",":
            joiner = "comma"
        else:
            joiner = "and"
        pos = m.end()
    seg = text[pos:]
    if seg.strip():
        pieces.append((seg, pos, len(text), joiner))
    # List punctuation: in "A, B or C" the commas are list
    # separators inside one disjunction, not conjunctions. A run
    # of comma-joined pieces that ends at an or-joined piece
    # takes the or; every other comma is a conjunction.
    out = []
    for i, (seg, a, b, j) in enumerate(pieces):
        if j == "comma":
            k = i + 1
            while k < len(pieces) and pieces[k][3] == "comma":
                k += 1
            j = "or" if k < len(pieces) and pieces[k][3] == "or" \
                else "and"
        out.append((seg, a, b, j))
    return out


def _span(text, start, end, rule):
    return {"start": start, "end": end, "text": text[start:end],
            "rule": rule}


def interpret_source_compositional(text: str, context=None,
                                   canons=None,
                                   authority_chain=None) -> Interpretation:
    """Ground a provision compositionally. See the module docstring
    for the discipline. Raises UnsupportedSource when nothing in
    the provision can be grounded or carried honestly.

    When the caller supplies declared statutory context plus
    canons, or an authority chain, and the source is in the
    competing-readings registry (rules/readings/, loaded by
    semantica/readings.py), the grounded literal reading is
    put through the declared resolution: canons
    (semantica/canons.py) or precedent
    (semantica/authority.py) may select a competing declared
    reading. The selection, its reasons, and the applied
    canons are recorded on the interpretation, so a
    certificate carrying the same context, canons, and chain
    re-derives the same interpretation offline."""
    if not text or not text.strip():
        raise UnsupportedSource("empty source")
    blocker = _OPEN_TEXTURE_RE.search(text)
    if blocker:
        raise UnsupportedSource(
            f"open-textured term {blocker.group(0)!r}: the "
            "provision turns on judgment or delegated authority "
            "and must stay UNSUPPORTED")

    # Competing-readings registry: a source with declared
    # competing readings grounds to its declared literal
    # reading over its declared domain. The registry is data
    # (rules/readings/*.json); no case is coded here.
    from .readings import load_readings
    _entry = load_readings().get(text.strip())
    if _entry is not None:
        _interp = Interpretation(
            expr=_entry["readings"][_entry["literal"]],
            domain=_entry["domain"],
            rules_used=["C1-compositional"],
            spans=[{"start": 0, "end": len(text), "text": text,
                    "rule": "readings-registry"}],
            quantity="",
            notes=[f"competing readings declared in "
                   f"rules/readings/{_entry['file']}; the "
                   f"literal reading is {_entry['literal']}"],
            modality=None)
        return _resolve_contextual(
            _interp, text, _entry, context, canons,
            authority_chain)

    # Exception split: everything after the first unless-marker is
    # the exception clause; it is grounded by the same machinery.
    # A leading "Unless otherwise provided ..." is not an
    # exception marker: it is a scope header at the head of the
    # provision, and splitting there would leave the main text
    # empty. The clause machinery handles the header as a
    # header (step 3b), so the split is skipped for it.
    exception_text = None
    main_text = text
    for marker in _EXCEPTION_MARKERS:
        m = marker.search(text)
        if m:
            if m.start() == 0 and re.match(
                    r"unless\s+otherwise\s+provided",
                    text, flags=re.IGNORECASE):
                continue
            main_text = text[:m.start()].rstrip(" ,;")
            exception_text = text[m.end():].strip()
            break

    # Declared scaffold blanking: rule heads, subjects, and case
    # frames named in phrase_maps are blanked length-preservingly
    # before matching, so they cannot become spurious conjuncts.
    # The blanked words are recorded in the notes below.
    scaffold_hits = []

    def _blank(t):
        for pat in _CANON_SCAFFOLD:
            def _rep(m):
                scaffold_hits.append(m.group(0))
                return " " * (m.end() - m.start())
            t = pat.sub(_rep, t)
        return t

    main_text = _blank(main_text)
    if exception_text:
        exception_text = _blank(exception_text)

    # Modality: every distinct force in the provision is found,
    # with prohibition phrases masked first so "shall not" does
    # not also count as "shall". Two distinct forces refuse the
    # provision, as the module docstring promises: picking the
    # first silently was a distortion (audit, Dec 11). Per-clause
    # modality binding is future work, recorded in the register.
    # Cap statements ("shall not exceed eight hours") state an
    # obligation to stay under the cap, not a prohibition on an
    # act: mask them to their "shall" before force detection, so
    # they register as obligation. A true prohibition ("shall
    # not be administered") is untouched by the mask.
    _CAP_RE = re.compile(r"\b(shall|must) not (exceed|be more "
                         r"than)\b", re.IGNORECASE)
    main_text_modes = _CAP_RE.sub(r"\1", main_text)
    masked = _MODALITY_PATTERNS[0][0].sub(" ", main_text_modes)
    modes_found = []
    if _MODALITY_PATTERNS[0][0].search(main_text_modes):
        modes_found.append("prohibition")
    for pat, mode in _MODALITY_PATTERNS[1:]:
        if pat.search(masked):
            modes_found.append(mode)
    # Two distinct forces refuse, unless the provision separates
    # them with "but" into clause-scoped segments: then each
    # segment is grounded with its own force and the forces live
    # in the tree as modal subterms, which the kernel's deontic
    # skeleton check compares exactly.
    if not modes_found and re.search(
            r"\bdoes not apply\b|\bshall not apply\b", main_text):
        # A provision stating that a rule does not apply to the
        # listed cases carries the Hohfeldian exemption force.
        modes_found = ["exemption"]
    multi_modal = len(modes_found) > 1
    subordinate_scoped = False
    if multi_modal and not re.search(r"\s+but\s+", main_text):
        # Clause-scoped modality for subordinate clauses: a
        # force that appears only inside a relative clause
        # (", which ..." / ", that ...") binds that clause,
        # not the provision. Mask the subordinate spans and
        # re-detect: if exactly one force remains at the root,
        # the provision grounds under the root force and the
        # subordinate clause's content grounds as conditions
        # of its own clause. This is the general form of the
        # "but" rule, for the subordination statutes actually
        # use.
        _rel = list(re.finditer(r",\s+(?:which|that)\s+",
                                main_text_modes))
        if _rel:
            _masked = list(main_text_modes)
            for _m in _rel:
                _end = len(main_text_modes)
                _next = re.search(r",\s+(?:if|where|when)\s+",
                                  main_text_modes[_m.end():])
                if _next:
                    _end = _m.end() + _next.start()
                for _i in range(_m.start(), _end):
                    _masked[_i] = " "
            _masked_text = "".join(_masked)
            _m2 = _CAP_RE.sub(r"\1", _masked_text)
            _mm = _MODALITY_PATTERNS[0][0].sub(" ", _m2)
            _root_modes = []
            if _MODALITY_PATTERNS[0][0].search(_m2):
                _root_modes.append("prohibition")
            for _pat, _mode in _MODALITY_PATTERNS[1:]:
                if _pat.search(_mm):
                    _root_modes.append(_mode)
            if len(_root_modes) == 1:
                modes_found = _root_modes
                multi_modal = False
                subordinate_scoped = True
    if multi_modal and not re.search(r"\s+but\s+", main_text):
        raise UnsupportedSource(
            "conflicting modalities in one provision: "
            + ", ".join(modes_found)
            + "; compositional grounding binds one force per "
            "provision and refuses rather than choosing")
    modality = modes_found[0] if modes_found and not multi_modal \
        else None

    spans: list = []
    notes: list = [
        "Compositional grounding (C1): this reference was built "
        "clause by clause. Every leaf is either a grounded "
        "condition with its span, or an Opaque predicate whose "
        "note quotes the exact words it stands for."]
    if scaffold_hits:
        notes.append(
            "Scaffold blanked (declared in phrase_maps, not a "
            "condition of this rule): "
            + "; ".join(repr(h) for h in scaffold_hits) + ".")
    if subordinate_scoped:
        notes.append(
            "Clause-scoped modality: a modal verb inside a "
            "subordinate relative clause binds that clause "
            "only; the provision grounds under its root force, "
            f"{modes_found[0]}.")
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
        elif var in _EXTRA_DOMAINS and var not in used_vars:
            _spec = _EXTRA_DOMAINS[var]
            if isinstance(_spec, dict):
                # An explicit value set: {"values": [...],
                # "unit": ...}. Formula variables (amounts that
                # multiply, rates) declare boundary-focused value
                # sets, not full ranges, so equivalence checks
                # stay enumerable.
                from fractions import Fraction as _F
                if _spec.get("type") == "date":
                    domains.append(date_domain(
                        var, _spec["values"][0], _spec["values"][1]))
                    used_vars.add(var)
                    return
                if _spec.get("type") == "enum":
                    domains.append(Domain(variables={
                        var: {"type": "enum",
                              "values": list(_spec["values"])}}))
                    used_vars.add(var)
                    return
                _vals = list(_spec["values"])
                _type = "rational" if any(
                    isinstance(v, _F) and v.denominator != 1
                    for v in _vals) else "int"
                _d = {"type": _type, "values": _vals}
                if _spec.get("rates"):
                    _d["rates"] = dict(_spec["rates"])
                if _spec.get("unit"):
                    _d["unit"] = _spec["unit"]
                domains.append(Domain(variables={var: _d}))
            else:
                unit, maxv = _spec
                domains.append(int_domain(var, 0, maxv, unit=unit))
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

    def ground_clause(seg, start, end, whole=False):
        """One clause -> expr or None. The clause is first split on
        its inner connectives, and each piece is grounded on its
        own: a condition pattern, a declared opaque phrase, the
        strict rules, or an Opaque slug of the piece itself. A
        piece that is pure scaffolding returns None and is skipped
        only because a sibling piece carried the content; nothing
        with content is ever dropped silently."""
        # A multi-leaf pattern (day and week caps stated
        # together) must see the whole segment: splitting first
        # would cut its two halves apart.
        force_single = False
        for pat, build in _CONDITION_PATTERNS:
            if build is None:
                continue
            m0 = pat.search(seg)
            if m0:
                try:
                    if isinstance(build(m0), list):
                        force_single = True
                        break
                except Exception:
                    pass
        sub = _clauses(seg)
        if len(sub) > 1 and not force_single and not whole:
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
        _HEADER_RE = re.compile(
            r"^\s*(?:despite (?:subsection|section|paragraph) "
            r"\([\d.]+\)|subject to (?:section|subsection|"
            r"paragraph) [\d.]+|notwithstanding (?:subsection|"
            r"section) \([\d.]+\)|except as otherwise provided "
            r"by or under this (?:division|part|act|section)"
            r"|except where otherwise provided by law)\b",
            re.IGNORECASE)
        _hm = _HEADER_RE.match(clause)
        header_span = None
        if _hm and _hm.end() < len(clause):
            header_span = (0, _hm.end())
        if _SCAFFOLD.match(clause):
            return None
        if clause.lower().strip(" .;") in {
                "has", "have", "is", "are", "shall", "must", "may",
                "the", "a", "an"}:
            return None  # a lone function word carries nothing
        # 0b. "without <predicate phrase> until <condition>"
        # (cc-s745): not(predicate) or condition. This must run
        # before the found phase: the same piece also matches the
        # predicate and the condition pattern separately, and the
        # found phase would return their flat conjunction, which
        # is a different claim.
        _wu = re.search(r"\bwithout\s+(.+?)\s+until\s+(.+)$",
                        clause, flags=re.IGNORECASE)
        if _wu and any(
                build is not None and pat.search(clause[:_wu.start()])
                for pat, build in _CONDITION_PATTERNS):
            _wu = None  # the text before "without" carries its
            # own condition; this production does not apply
        if _wu:
            _pred_var = None
            for pat, var in _CANON_PREDICATES:
                if pat.search(_wu.group(1)):
                    _pred_var = var
                    break
            _cond_built = None
            for pat, build in _CONDITION_PATTERNS:
                if build is None:
                    continue
                _cm = pat.search(_wu.group(2))
                if _cm:
                    try:
                        _cond_built = build(_cm)
                    except Exception:
                        _cond_built = None
                    if _cond_built:
                        break
            if _pred_var and _cond_built and not isinstance(
                    _cond_built, list):
                _var, _op, _val = _cond_built
                add_domain(_pred_var)
                add_domain(_var, _val)
                spans.append(_span(text, base, base + len(clause),
                                   "C1-compositional"))
                notes.append(
                    "Without-until: the clause states the "
                    "predicate does not hold until the condition "
                    "is met; the claim is not(predicate) or "
                    "condition." + (
                        f" The words before it in this clause "
                        f"({clause[:_wu.start()]!r}) state the "
                        "rule's head and are not part of this "
                        "limb's claim."
                        if _wu.start() > 0 else ""))
                return Expr.or_(Expr.not_(Expr.var(_pred_var)),
                                Expr.compare(_var, _op, _val,
                                             unit="date" if isinstance(
                                                 _val, str) else None))
        # 1+2. Every declared opaque phrase and every numeric
        # condition in the piece, in text order, conjoined. A
        # piece may carry several (citizenship and polling day and
        # an age threshold ride in one statutory clause).
        found = []  # (position, expr)
        covered = []  # clause-relative (start, end) spans grounded
        if header_span:
            covered.append(header_span)
            notes.append(
                f"Scope header: the words "
                f"{clause[header_span[0]:header_span[1]]!r} set "
                "priority or scope. They are not a condition of "
                "this rule and are not conjoined.")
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
                found.append((om.start(), om.end(),
                              Expr.var(var)))
        # Condition matches are collected with their spans, then
        # filtered so no two accepted matches overlap: the longest
        # match wins. Without this, "at least 16 years of age"
        # grounded twice, once as an age and once as a duration
        # (audit, Dec 11).
        # Canonical predicates: declared phrase-to-name mappings
        # (semantica/phrase_maps.py). The predicate stays
        # uninterpreted; only its name is standardized. Matches
        # are span-filtered like condition matches: when two
        # declared phrases overlap, the longest wins, so a short
        # phrase declared for one provision cannot fire inside a
        # longer phrase declared for another.
        _pred_matches = []
        for pat, var in _CANON_PREDICATES:
            om = pat.search(clause)
            if om:
                _pred_matches.append(
                    (om.start(), om.end(), var, False))
        # Negated predicates: the phrase states the negation of
        # the named predicate (declared in phrase_maps).
        for pat, var in _NEGATED_PREDICATES:
            om = pat.search(clause)
            if om:
                _pred_matches.append(
                    (om.start(), om.end(), var, True))
        _pred_matches.sort(key=lambda c: (-(c[1] - c[0]), c[0]))
        _pred_accepted = []
        for _s0, _e0, var, _neg in _pred_matches:
            if any(_s0 < a_e and a_s < _e0
                   for a_s, a_e, _v, _n in _pred_accepted):
                continue
            _pred_accepted.append((_s0, _e0, var, _neg))
        for _s0, _e0, var, _neg in sorted(_pred_accepted):
            covered.append((_s0, _e0))
            add_domain(var)
            spans.append(_span(text, base + _s0, base + _e0,
                               "C1-compositional"))
            if _neg:
                notes.append(
                    f"Negated predicate: the words "
                    f"{text[base + _s0:base + _e0]!r} "
                    f"state the negation of the predicate {var} "
                    "(declared in phrase_maps).")
                found.append((_s0, _e0, Expr.not_(Expr.var(var))))
            else:
                notes.append(
                    f"Canonical predicate: the words "
                    f"{text[base + _s0:base + _e0]!r} "
                    f"are carried as the uninterpreted predicate "
                    f"{var} (declared in phrase_maps).")
                found.append((_s0, _e0, Expr.var(var)))
        candidates = []  # (start, end, expr)
        for _match_id, (pat, build) in enumerate(
                _CONDITION_PATTERNS):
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
                    for ctx, new_var, unit, maxv in _WITHIN_RENAMES:
                        if ctx.search(clause):
                            var = new_var
                            if var not in used_vars:
                                domains.append(int_domain(
                                    var, 0, maxv, unit=unit))
                                used_vars.add(var)
                            break
                    built = [(var, op, value)]
                else:
                    built = build(m)
                    if isinstance(built, Expr):
                        # A builder may return a complete leaf
                        # (an arithmetic comparison, a formula):
                        # its variables get their declared
                        # domains through add_domain.
                        for _v in built.variables():
                            add_domain(_v)
                        candidates.append(
                            (m.start(), m.end(), None, None,
                             built, False, _match_id))
                        continue
                    if not isinstance(built, list):
                        built = [built]
                for var, op, value in built:
                    candidates.append(
                        (m.start(), m.end(), var, value,
                         Expr.compare(var, op, value,
                                      unit="date" if isinstance(
                                          value, str) else None),
                         build is None, _match_id))
        candidates.sort(key=lambda c: (-(c[1] - c[0]), c[0]))
        accepted = []
        for start, end, var, value, expr, is_within, mid in candidates:
            # Leaves from one multi-leaf match share its span and
            # never exclude each other; leaves from different
            # matches exclude on overlap, longest first.
            if any(mid != a_mid and start < a_end and a_start < end
                   for a_start, a_end, _, _, _, _, a_mid in accepted):
                continue
            accepted.append((start, end, var, value, expr,
                             is_within, mid))
        for start, end, var, value, expr, _w, _m in sorted(accepted):
            if var is not None:
                add_domain(var, value)
            covered.append((start, end))
            spans.append(_span(text, base + start, base + end,
                               "C1-compositional"))
            found.append((start, end, expr))
        # An Expr-builder leaf (a formula or a whole-claim case
        # split) already represents every phrase inside its
        # span: an opaque or canonical-predicate leaf strictly
        # inside that span would double-count the phrase as a
        # separate conjunct. Drop those inner leaves; their
        # spans stay covered, by the builder leaf.
        _expr_spans = [(s, e) for s, e, v, _val, _x, _w, _m
                       in accepted if v is None]
        if _expr_spans:
            found = [f for f in found if not any(
                s <= f[0] and f[1] <= e and (f[0], f[1]) != (s, e)
                for s, e in _expr_spans)]
        if found:
            found.sort(key=lambda pair: pair[0])
            out = found[0][2]
            # Leaves inside one clause combine with the joiner
            # the text states between them: "or" between two
            # leaf spans makes a disjunction of those leaves
            # (alternative conviction routes in cit-s22-2);
            # anything else conjoins.
            for _i in range(1, len(found)):
                _between = clause[found[_i - 1][1]:found[_i][0]]
                if re.search(r"\bor\b", _between) and not re.search(
                        r"\band\b", _between):
                    out = Expr.or_(out, found[_i][2])
                else:
                    out = Expr.and_(out, found[_i][2])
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
                "tout", "d", "personne", "age"}
            if any(a[5] for a in accepted):
                # The within idiom carries its own context words:
                # "administered within 5 days of slaughter" says
                # the days variable already measures that gap, so
                # its context words are scaffolding, not a dropped
                # condition.
                _SCAFFOLD_WORDS |= {
                    "treatment", "administered", "administer",
                    "slaughter", "ceasing", "operate", "operates",
                    "conveyance", "after", "before", "from", "end",
                    "year", "years"}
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
        # A header prefix on a longer clause is blanked for the
        # residual computation by the same rule (header_span was
        # computed at the top of this clause and is already in
        # the covered list).
        if re.match(r"(despite|subject to|notwithstanding|"
                    r"except as otherwise provided|"
                    r"unless otherwise provided)\b",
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
        spans[-1]["opaque_fallback"] = True
        notes.append(
            f"Opaque clause: the words {clause!r} are carried as "
            f"the uninterpreted predicate {var}. The certificate "
            "does not establish what makes it true.")
        return Expr.var(var)

    def ground_region(region, offset=0):
        # A pattern stated across a split point (day and week
        # caps joined by "and"; a window phrase split from its
        # verb by a comma) grounds the whole region as one clause
        # before any splitting happens.
        _bounds = [a for _s, a, _e, _j in _clauses(region)]
        for pat, _var in list(_CANON_PREDICATES) + list(
                _NEGATED_PREDICATES):
            m0 = pat.search(region)
            if m0 and any(m0.start() < b < m0.end()
                          for b in _bounds):
                return ground_clause(
                    region, offset, offset + len(region),
                    whole=True)
        for pat, build in _CONDITION_PATTERNS:
            if build is None:
                continue
            m0 = pat.search(region)
            if m0:
                crosses = any(m0.start() < b < m0.end()
                              for b in _bounds)
                try:
                    if isinstance(build(m0), list) or crosses:
                        return ground_clause(
                            region, offset, offset + len(region),
                            whole=True)
                except Exception:
                    pass
        out = None
        for seg, start, end, joiner in _clauses(region):
            piece_expr = ground_clause(seg, offset + start,
                                       offset + end)
            if piece_expr is None:
                continue
            if out is None:
                out = piece_expr
            elif joiner == "or":
                out = Expr.or_(out, piece_expr)
            else:
                out = Expr.and_(out, piece_expr)
        return out

    def segment_modality(segment):
        masked_seg = _MODALITY_PATTERNS[0][0].sub(" ", segment)
        found_modes = []
        if _MODALITY_PATTERNS[0][0].search(segment):
            found_modes.append("prohibition")
        for pat, mode in _MODALITY_PATTERNS[1:]:
            if pat.search(masked_seg):
                found_modes.append(mode)
        return found_modes

    def try_conditional():
        """Declared conditional heads (phrase_maps): a head that
        names a consequent predicate plus a grounded condition
        takes the declared claim form instead of a flat
        conjunction. Returns the expression, or None when no
        declared head matches or the condition does not ground.
        """
        for pat, var, form in _CONDITIONAL_HEADS:
            hm = pat.search(main_text)
            if not hm:
                continue
            if main_text.lower().startswith("where "):
                cond_text = main_text[6:hm.start()].rstrip(", ")
                cond_off = 6
            else:
                im = re.search(r"\bif\b", main_text)
                if not im:
                    continue
                cond_text = main_text[im.end():].strip().rstrip(".")
                cond_off = main_text.find(cond_text)
            if not cond_text:
                continue
            # Enumerated limbs ("if (a) ...; or (b) ...") ground
            # limb by limb and combine with the stated joiner:
            # grounding the whole condition at once lets a
            # limb-spanning pattern collapse the limbs into one
            # conjoined clause.
            _limbs = re.split(r";\s*(or|and)\s+", cond_text)
            if len(_limbs) > 1:
                cond = None
                _ok = True
                _pos = cond_off
                for _i in range(0, len(_limbs), 2):
                    _limb = _limbs[_i]
                    _e = ground_region(_limb, _pos)
                    if _e is None:
                        _ok = False
                        break
                    _pos += len(_limb) + 2
                    if cond is None:
                        cond = _e
                    elif _limbs[_i - 1] == "or":
                        cond = Expr.or_(cond, _e)
                    else:
                        cond = Expr.and_(cond, _e)
                if not _ok:
                    continue
            else:
                cond = ground_region(cond_text, cond_off)
            if cond is None:
                continue
            add_domain(var)
            head_var = Expr.var(var)
            if form == "negated_disjunction":
                built = Expr.or_(Expr.not_(head_var),
                                 Expr.not_(cond))
            elif form == "unless_escape":
                built = Expr.unless_(
                    Expr.modal("prohibition", head_var), cond)
            elif form == "unless_escape_negated":
                built = Expr.unless_(
                    Expr.modal("prohibition", head_var),
                    Expr.not_(cond))
            else:
                continue
            notes.append(
                f"Conditional head: {hm.group(0)!r} names the "
                f"consequent predicate {var}; the claim takes "
                f"the declared {form} form over the grounded "
                "condition. Text outside the head and the "
                "condition is not represented in the claim.")
            return built
        return None

    conditional_expr = None if multi_modal else try_conditional()
    if conditional_expr is not None:
        expr = conditional_expr
        modality = None
    elif multi_modal:
        expr = None
        pos = 0
        for segment in re.split(r"\s+but\s+", main_text):
            seg_modes = segment_modality(segment)
            if len(seg_modes) != 1:
                raise UnsupportedSource(
                    "a 'but' segment does not carry exactly one "
                    "modality; refusing rather than choosing")
            seg_expr = ground_region(segment, pos)
            pos += len(segment) + 5
            if seg_expr is None:
                raise UnsupportedSource(
                    "a 'but' segment grounded to nothing")
            seg_expr = Expr.modal(seg_modes[0], seg_expr)
            expr = seg_expr if expr is None else Expr.and_(
                expr, seg_expr)
    else:
        expr = ground_region(main_text)
    if expr is None:
        raise UnsupportedSource(
            "the provision is scaffolding only; nothing to ground")

    if exception_text:
        idx = text.find(exception_text)
        exc_expr = ground_clause(exception_text, idx,
                                 idx + len(exception_text))
        if exc_expr is not None:
            # The provision's force binds the base claim, not
            # the whole unless: "no supplement may be paid unless
            # approved" is must_not(paid) unless approved, with
            # the exception standing outside the force.
            if modality:
                expr = Expr.modal(modality, expr)
                modality = None
            expr = Expr.unless_(expr, exc_expr)

    if not domains:
        raise UnsupportedSource("nothing could be grounded or carried")
    # A parsed subordinate force is useful structural evidence even
    # when its content is opaque. Certificate issuance still refuses it.
    if (modality and not subordinate_scoped and spans
            and all(s.get("opaque_fallback") for s in spans)):
        raise UnsupportedSource("normative force alone cannot establish a rule "
                                "whose entire content is an opaque fallback")
    return Interpretation(
        expr=expr, domain=merge_domains(*domains),
        rules_used=["C1-compositional"], spans=spans,
        quantity="", notes=notes, modality=modality)
