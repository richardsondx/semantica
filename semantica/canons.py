"""Canons of construction as inspectable, declared rules.

A canon here is not a heuristic and knows no case. Each canon
is a named rule with a stated legal premise, stated trigger
conditions over a StatutoryContext, and a deterministic
effect over a declared set of competing readings, computed
by evaluating expressions over the finite worlds of the
case's declared domain. The context carries the scope
predicates the canons quantify over:

- protected_scope: the coverage class the statute protects;
- excluded_scope: what the sibling exclusions carve out;
- scheme_scope: the scope the Act's scheme assigns the
  disputed term.

Applying canons is recorded in the interpretation and pinned
in the certificate; switching them off returns the undecided
state. The canon packs in rules/canons/ state the same
premises in the rule-pack format, with trap tests. Case data
(each case's scope predicates) lives in the case modules
and fixtures, never here.
"""
from __future__ import annotations


def _scope_worlds(context, domain):
    """The worlds in the protected scope (every world when
    no protected scope is declared)."""
    worlds = list(domain.worlds())
    if context is None or context.protected_scope is None:
        return worlds
    return [w for w in worlds
            if context.protected_scope.evaluate(w)]


def _first_world(domain, predicate):
    for w in domain.worlds():
        if predicate(w):
            return w
    return None


def expressio_unius(context, readings: dict, domain) -> tuple:
    """Canon-Expressio-Unius.

    Premise: when a sibling section enumerates the exclusions
    from a benefit, the enumeration is the exclusion list;
    a case the legislature did not enumerate is not an
    implied exclusion.

    Trigger: the context carries a sibling with role
    exclusions and a declared excluded_scope predicate.

    Effect: a reading is rejected when some world in the
    protected scope, outside the excluded scope, is a world
    the reading does not cover. The rejecting world is named
    in the reason.
    Returns (survivors, rejected_with_reasons)."""
    if context is None or context.excluded_scope is None \
            or not any(s.role == "exclusions"
                       for s in context.siblings):
        return dict(readings), {}
    survivors, rejected = {}, {}
    for name, reading in readings.items():
        def _bad(w, reading=reading):
            return (context.protected_scope is None
                    or context.protected_scope.evaluate(w)) \
                and not context.excluded_scope.evaluate(w) \
                and not reading.evaluate(w)
        bad = _first_world(domain, _bad)
        if bad is not None:
            rejected[name] = (
                "Canon-Expressio-Unius: the reading leaves "
                f"the world {bad} uncovered; that world is in "
                "the protected scope and outside the declared "
                "excluded scope, so the exclusion list does not "
                "enumerate it, and an unenumerated case is not "
                "an implied exclusion")
        else:
            survivors[name] = reading
    return survivors, rejected


def remedial_liberal(context, readings: dict, domain) -> tuple:
    """Canon-Remedial-Liberal.

    Premise: a remedial statute receives a fair, large and
    liberal construction that best ensures the attainment of
    its objects (the construction directive the context
    carries, for example Ontario's Interpretation Act, s. 10).

    Trigger: the context carries a sibling with role
    remedial_directive.

    Effect: among the surviving readings, the one covering
    the most protected-scope worlds is selected. A tie
    selects nothing.
    Returns (selected_name_or_None, reasons)."""
    if context is None:
        return None, ["no statutory context: the canon has "
                      "no trigger"]
    if not any(s.role == "remedial_directive"
               for s in context.siblings):
        return None, ["no remedial_directive sibling in the "
                      "context: the canon does not trigger"]
    worlds = _scope_worlds(context, domain)
    scored = {name: sum(1 for w in worlds if r.evaluate(w))
              for name, r in readings.items()}
    best = max(scored.values())
    winners = [n for n, s in scored.items() if s == best]
    if len(winners) != 1:
        return None, ["the remedial canon ties between "
                      + ", ".join(sorted(winners))
                      + "; no reading is selected"]
    return winners[0], [
        f"Canon-Remedial-Liberal: {winners[0]} covers "
        f"{best} of the {len(worlds)} protected-scope "
        "worlds, the most of the surviving readings, and the "
        "context carries a remedial construction directive"]


def statutory_scheme(context, readings: dict, domain) -> tuple:
    """Canon-Statutory-Scheme.

    Premise: a provision is read in the context of the whole
    scheme of the Act (and of the Acts the scheme joins): a
    disputed term takes the scope the scheme assigns it, and
    a reading that reaches beyond that scope reads the term
    in isolation from the scheme that defines it.

    Trigger: the context carries a sibling with role scheme
    and a declared scheme_scope predicate.

    Effect: a reading is rejected when it covers some world
    outside the scheme scope. The offending world is named
    in the reason.
    Returns (survivors, rejected_with_reasons)."""
    if context is None or context.scheme_scope is None \
            or not any(s.role == "scheme"
                       for s in context.siblings):
        return dict(readings), {}
    survivors, rejected = {}, {}
    for name, reading in readings.items():
        def _bad(w, reading=reading):
            return reading.evaluate(w) \
                and not context.scheme_scope.evaluate(w)
        bad = _first_world(domain, _bad)
        if bad is not None:
            rejected[name] = (
                "Canon-Statutory-Scheme: the reading covers "
                f"the world {bad}, which lies outside the "
                "scope the Act's scheme assigns the disputed "
                "term; a reading may not extend a term beyond "
                "its scheme")
        else:
            survivors[name] = reading
    return survivors, rejected


def strict_penal_construction(context, readings: dict,
                              domain) -> tuple:
    """Canon-Strict-Penal-Construction.

    Premise: a penal provision that remains ambiguous after
    the contextual canons is read in the sense more
    favourable to the accused: the narrower reading.

    Trigger: the context marks the provision penal (a
    sibling with role penal), and the canon is reached only
    as a fallback (see CANON_PRIORITY).

    Effect: among the surviving readings, the one covering
    the fewest worlds of the domain is selected. A tie
    selects nothing.
    Returns (selected_name_or_None, reasons)."""
    if context is None or not any(
            s.role == "penal" for s in context.siblings):
        return None, ["the provision is not marked penal in "
                      "the context: the canon does not "
                      "trigger"]
    worlds = list(domain.worlds())
    scored = {name: sum(1 for w in worlds if r.evaluate(w))
              for name, r in readings.items()}
    best = min(scored.values())
    winners = [n for n, s in scored.items() if s == best]
    if len(winners) != 1:
        return None, ["the strict penal canon ties between "
                      + ", ".join(sorted(winners))
                      + "; no reading is selected"]
    return winners[0], [
        f"Canon-Strict-Penal-Construction: {winners[0]} "
        f"covers {best} of the {len(worlds)} worlds, the "
        "fewest of the surviving readings, and the provision "
        "is penal, so the narrower reading is the one more "
        "favourable to the accused"]


CANONS = {
    "Canon-Expressio-Unius": expressio_unius,
    "Canon-Remedial-Liberal": remedial_liberal,
    "Canon-Statutory-Scheme": statutory_scheme,
    "Canon-Strict-Penal-Construction": strict_penal_construction,
}

_FILTER_CANONS = ("Canon-Expressio-Unius", "Canon-Statutory-Scheme")
_SELECTOR_CANONS = ("Canon-Remedial-Liberal",
                    "Canon-Strict-Penal-Construction")

# The declared priority order of the canon pipeline.
# Contextual canons run first; the remedial canon next;
# strict penal construction is a fallback that may act only
# on an ambiguity the higher-ranked canons left standing.
CANON_PRIORITY = [
    "Canon-Statutory-Scheme",
    "Canon-Expressio-Unius",
    "Canon-Remedial-Liberal",
    "Canon-Strict-Penal-Construction",
]


def bilingual_shared_meaning(en_expr, fr_expr, domain) -> dict:
    """Canon-Bilingual-Shared-Meaning.

    Premise: the English and French versions of a Canadian
    enactment are equally authoritative. Where they diverge,
    the bare texts are AMBIGUOUS; the shared meaning is the
    intersection of the two versions, the reading both
    versions support, unless a declared context or purpose
    overrides it (the override is a separate, declared step,
    not part of this canon).

    Returns {"status": "shared" or "divergent", "shared":
    the intersection Expr, "divergence_world": a world where
    the versions differ, or None}."""
    divergence = _first_world(
        domain, lambda w: en_expr.evaluate(w)
        != fr_expr.evaluate(w))
    from .sir import Expr
    return {"status": "divergent" if divergence is not None
            else "shared",
            "shared": Expr.and_(en_expr, fr_expr),
            "divergence_world": divergence}


def temporal_application(kind: str, effective_date: str,
                         fact_date: str,
                         hearing_date: str) -> dict:
    """Canon-Non-Retroactivity, as a temporal rule over
    declared dates (ISO strings compare chronologically).

    Premise: a substantive amendment does not reach back to
    facts that predate it; a procedural amendment governs
    hearings held after it takes effect, whatever the date
    of the facts. Anything else is undecided on these
    premises alone.

    Returns {"result": "applies", "does_not_apply", or
    "undecided", "reason": ...}."""
    if kind == "substantive":
        if fact_date >= effective_date:
            return {"result": "applies", "reason":
                    "the facts postdate the substantive "
                    "amendment's effective date"}
        return {"result": "does_not_apply", "reason":
                "Canon-Non-Retroactivity: the facts predate "
                "the substantive amendment, and a substantive "
                "amendment does not reach back"}
    if kind == "procedural":
        if hearing_date >= effective_date:
            return {"result": "applies", "reason":
                    "the hearing postdates the procedural "
                    "amendment's effective date; procedural "
                    "amendments govern pending hearings"}
        return {"result": "does_not_apply", "reason":
                "the hearing predates the procedural "
                "amendment's effective date"}
    return {"result": "undecided", "reason":
            f"the amendment kind {kind!r} is not declared as "
            "substantive or procedural"}


def apply_canons(context, readings: dict, canon_names: list,
                 domain, ordered: bool = False) -> dict:
    """Run the named canons over the readings. With
    ordered=True the canons run in CANON_PRIORITY order
    regardless of the order they were named in, so a
    fallback canon can act only on what the higher-ranked
    canons left standing.
    Returns {"selected": name or None, "applied": [...],
    "rejected": {name: reason}, "reasons": [...],
    "survivors": {...}}.
    With no canons named, nothing is selected: the caller
    reports the readings as undecided (AMBIGUOUS)."""
    if ordered:
        canon_names = sorted(
            canon_names,
            key=lambda n: CANON_PRIORITY.index(n)
            if n in CANON_PRIORITY else len(CANON_PRIORITY))
    applied, reasons = [], []
    current = dict(readings)
    rejected_all = {}
    for name in canon_names:
        fn = CANONS[name]
        if name in _FILTER_CANONS:
            current, rejected = fn(context, current, domain)
            rejected_all.update(rejected)
            reasons += list(rejected.values())
            applied.append(name)
        elif name in _SELECTOR_CANONS:
            selected, why = fn(context, current, domain)
            reasons += why
            applied.append(name)
            if selected is not None:
                return {"selected": selected, "applied": applied,
                        "rejected": rejected_all,
                        "reasons": reasons,
                        "survivors": current}
    if len(current) == 1 and rejected_all:
        # The filter canons decided the contest: every
        # competing reading was rejected, so the one survivor
        # is the selection.
        sole = next(iter(current))
        reasons.append(
            f"the applied canons leave exactly one surviving "
            f"reading, {sole}")
        return {"selected": sole, "applied": applied,
                "rejected": rejected_all, "reasons": reasons,
                "survivors": current}
    return {"selected": None, "applied": applied,
            "rejected": rejected_all, "reasons": reasons,
            "survivors": current}
