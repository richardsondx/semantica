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


CANONS = {
    "Canon-Expressio-Unius": expressio_unius,
    "Canon-Remedial-Liberal": remedial_liberal,
    "Canon-Statutory-Scheme": statutory_scheme,
}

_FILTER_CANONS = ("Canon-Expressio-Unius", "Canon-Statutory-Scheme")


def apply_canons(context, readings: dict, canon_names: list,
                 domain) -> dict:
    """Run the named canons in order over the readings.
    Returns {"selected": name or None, "applied": [...],
    "rejected": {name: reason}, "reasons": [...],
    "survivors": {...}}.
    With no canons named, nothing is selected: the caller
    reports the readings as undecided (AMBIGUOUS)."""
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
        elif name == "Canon-Remedial-Liberal":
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
