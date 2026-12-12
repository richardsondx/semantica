"""Canons of construction as inspectable, declared rules.

A canon here is not a heuristic. Each canon is a named rule
with a stated legal premise, stated trigger conditions over a
StatutoryContext, and a deterministic effect over a declared
set of competing readings. Applying canons is recorded in the
interpretation and pinned in the certificate; switching them
off returns the undecided state. The canon packs in
rules/canons/ state the same premises in the rule-pack
format, with trap tests.

The agency vocabulary is the one declared for the Rizzo
demonstration (semantica/agency.py): causes of a job loss,
grouped into involuntary losses and fault-or-quit causes.
A reading is an Expr over the enum variables termination_cause
and direct_agent; what a reading covers is computed by
evaluating it over the finite cause/agent grid, never by
inspecting its shape.
"""
from __future__ import annotations

from .sir import Expr

# Declared groupings over the TerminationCause labels.
INVOLUNTARY_LOSSES = ("employer_voluntary", "bankruptcy_order",
                      "frustration")
FAULT_OR_QUIT = ("employee_quit", "willful_misconduct")
CAUSES = INVOLUNTARY_LOSSES + FAULT_OR_QUIT
AGENTS = ("employer", "trustee_or_court", "employee",
          "operation_of_law")


def covered_causes(reading: Expr) -> set:
    """The causes for which some agent assignment makes the
    reading true. Computed by evaluation over the grid."""
    out = set()
    for cause in CAUSES:
        for agent in AGENTS:
            if reading.evaluate({"termination_cause": cause,
                                 "direct_agent": agent}):
                out.add(cause)
                break
    return out


def uncovered_involuntary_events(reading: Expr) -> list:
    """The (cause, agent) events with an involuntary cause
    that the reading does not cover. A reading's treatment
    of a cause is its behaviour across the whole event: the
    narrow agency reading covers a bankruptcy only in the
    counterfactual event where the employer is somehow the
    direct agent of the bankruptcy, and leaves the actual
    bankruptcy events (trustee, operation of law) uncovered.
    Canon judgements are made over events, not causes."""
    out = []
    for cause in INVOLUNTARY_LOSSES:
        for agent in AGENTS:
            if not reading.evaluate({"termination_cause": cause,
                                     "direct_agent": agent}):
                out.append((cause, agent))
    return out


def expressio_unius(context, readings: dict) -> tuple:
    """Canon-Expressio-Unius.

    Premise: when a sibling section enumerates the exclusions
    from a benefit, the enumeration is the exclusion list;
    a cause the legislature did not enumerate is not an
    implied exclusion.

    Trigger: the context declares a non-empty exclusion set
    from a sibling section.

    Effect: a reading that fails to cover an involuntary loss
    outside the declared exclusion set is rejected, because
    it treats an unenumerated cause as excluded.
    Returns (survivors, rejected_with_reasons)."""
    if context is None or not context.exclusions_declared:
        return dict(readings), {}
    excluded = set(context.exclusions_declared)
    survivors, rejected = {}, {}
    for name, reading in readings.items():
        missing = sorted({c for c, _a in
                          uncovered_involuntary_events(reading)
                          if c not in excluded})
        if missing:
            rejected[name] = (
                "Canon-Expressio-Unius: the reading leaves "
                + ", ".join(missing)
                + " uncovered, but the declared exclusion list "
                + "does not enumerate "
                + ("it" if len(missing) == 1 else "them")
                + "; an unenumerated involuntary cause is not "
                "an implied exclusion")
        else:
            survivors[name] = reading
    return survivors, rejected


def remedial_liberal(context, readings: dict) -> tuple:
    """Canon-Remedial-Liberal.

    Premise: a remedial statute receives a fair, large and
    liberal construction that best ensures the attainment of
    its objects (Ontario Interpretation Act, s. 10, carried
    in the context as a remedial_directive sibling).

    Trigger: the context carries a sibling with role
    remedial_directive.

    Effect: among the surviving readings, the one covering
    the most involuntary losses is selected. A tie selects
    nothing.
    Returns (selected_name_or_None, reasons)."""
    if context is None:
        return None, ["no statutory context: the canon has "
                      "no trigger"]
    if not any(s.role == "remedial_directive"
               for s in context.siblings):
        return None, ["no remedial_directive sibling in the "
                      "context: the canon does not trigger"]
    total = len(INVOLUNTARY_LOSSES) * len(AGENTS)
    scored = {name: total - len(uncovered_involuntary_events(r))
              for name, r in readings.items()}
    best = max(scored.values())
    winners = [n for n, s in scored.items() if s == best]
    if len(winners) != 1:
        return None, ["the remedial canon ties between "
                      + ", ".join(sorted(winners))
                      + "; no reading is selected"]
    return winners[0], [
        f"Canon-Remedial-Liberal: {winners[0]} covers "
        f"{best} of the involuntary-loss events, the most of "
        "the surviving readings, and the context carries a "
        "remedial construction directive"]


CANONS = {
    "Canon-Expressio-Unius": expressio_unius,
    "Canon-Remedial-Liberal": remedial_liberal,
}


def apply_canons(context, readings: dict,
                 canon_names: list) -> dict:
    """Run the named canons in order over the readings.
    Returns {"selected": name or None, "applied": [...],
    "rejected": {name: reason}, "reasons": [...]}.
    With no canons named, nothing is selected: the caller
    reports the readings as undecided (AMBIGUOUS)."""
    applied, reasons = [], []
    current = dict(readings)
    rejected_all = {}
    for name in canon_names:
        fn = CANONS[name]
        if name == "Canon-Expressio-Unius":
            current, rejected = fn(context, current)
            rejected_all.update(rejected)
            reasons += list(rejected.values())
            applied.append(name)
        elif name == "Canon-Remedial-Liberal":
            selected, why = fn(context, current)
            reasons += why
            applied.append(name)
            if selected is not None:
                return {"selected": selected, "applied": applied,
                        "rejected": rejected_all,
                        "reasons": reasons,
                        "survivors": current}
    return {"selected": None, "applied": applied,
            "rejected": rejected_all, "reasons": reasons,
            "survivors": current}
