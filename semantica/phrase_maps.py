"""Declared phrase maps for compositional grounding.

Three kinds of declared mappings, each one a premise a reader
can audit. Nothing here guesses a meaning:

  PREDICATES: a phrase in the text is carried under a canonical
  variable name (the predicate stays uninterpreted; only its
  name is standardized, so a pre-registered model can refer to
  it). Example: "born in Canada" -> born_in_canada.

  SCAFFOLD: a phrase that is the rule's head, subject, or case
  frame rather than a condition of the rule (the benefit being
  paid, the case being stated). It is blanked before matching,
  so it cannot become a spurious conjunct, and the blanking is
  recorded in the certificate notes by the caller.

  WITHIN_RENAMES: when a "within N <unit>" leaf sits in a clause
  naming what the interval is measured from, the leaf's variable
  takes that name (hours_after_ceasing, days_from_year_end),
  because the bare unit name would collide with other intervals.

Chunk files phrase_maps_extra_a/b/c.py, when present, extend
these lists for their benchmark chunks; each entry there carries
the same audit burden.
"""
from __future__ import annotations

import re


def _c(pattern):
    return re.compile(pattern, re.IGNORECASE)


PREDICATES = [
    (_c(r"\bborn in Canada\b"), "born_in_canada"),
    (_c(r"\bduring the five years immediately before the date of "
        r"his or her application\b"), "within_five_year_window"),
    (_c(r"\ba contributor\b"), "contributor"),
    (_c(r"\bremarries\b"), "remarried"),
    (_c(r"\beligibility for parole\b"), "parole_eligible"),
]

SCAFFOLD = [
    _c(r"\ba retirement pension shall be paid to\b"),
    _c(r"\bin the case of an estate or trust\b"),
    _c(r"\bphysically present in Canada\b"),
    _c(r"\ban election officer appointed under section \d+\b"),
    _c(r"\bthe standard hours of work of an employee\b"),
    _c(r"\ba person to whom a survivor'?s pension is being "
       r"paid\b"),
    # The object of the cit-s22 prohibition restates the head's
    # consequent; it is not an added condition.
    _c(r"\bfrom being granted citizenship or taking the oath "
       r"of citizenship under paragraph \(e\.1\)"),
    _c(r"\bunder (?:paragraph|subsection) \([\d.]+\)\([a-z]\)"),
]

# (context regex, variable, unit, domain max)
# Conditional heads: provisions whose norm is stated as a head
# plus a condition, where the faithful claim form is a
# disjunction or an unless, not a flat conjunction of the
# grounded pieces. Each entry declares: the head phrase, the
# consequent predicate it names, and the claim form.
# - "negated_disjunction": or(not(head), not(condition)): the
#   head is barred when the condition holds.
# - "unless_escape": unless_(must_not(head), condition): the
#   stated conditions are the exceptions to the prohibition.
CONDITIONAL_HEADS = [
    (_c(r"\bshall not be granted citizenship\b"),
     "citizenship_granted", "negated_disjunction"),
    (_c(r"\bsurvivor'?s pension shall be discontinued\b"),
     "survivor_pension_continues", "negated_disjunction"),
    (_c(r"\bpenalty shall not be imposed\b"),
     "penalty_imposed", "unless_escape"),
    # "unless_escape_negated": the prohibition applies unless
    # none of the stated conditions holds (clc-s242).
    (_c(r"\bno complaint shall be considered\b"),
     "complaint_considered", "unless_escape_negated"),
]

# Negated predicates: a phrase whose faithful reading is the
# negation of a named predicate ("a claim is not ineligible by
# reason of serious criminality" is not(claim_ineligible_by_
# serious_criminality)). The phrase states the negation; the
# map only names the positive predicate inside it.
NEGATED_PREDICATES = [
    (_c(r"\ba claim is not ineligible by reason of serious "
        r"criminality\b"), "claim_ineligible_by_serious_criminality"),
]

WITHIN_RENAMES = [
    (_c(r"\bafter ceasing to operate a conveyance\b"),
     "hours_after_ceasing", "hours", 168),
    (_c(r"\bfrom the end of the year\b"),
     "days_from_year_end", "days", 5000),
]

EXTRA_PATTERNS = []

# Integer domains for variables that extra patterns introduce:
# var -> (unit, max). Without a declaration here, a new numeric
# variable would fall back to a boolean domain and every
# comparison on it would be vacuous.
EXTRA_DOMAINS = {}

for _suffix in ("a", "b", "c", "d1", "d2", "d3", "r"):
    try:
        _mod = __import__(f"semantica.phrase_maps_extra_{_suffix}",
                          fromlist=["PREDICATES", "SCAFFOLD",
                                    "WITHIN_RENAMES",
                                    "EXTRA_PATTERNS",
                                    "EXTRA_DOMAINS"])
        PREDICATES += list(getattr(_mod, "PREDICATES", []))
        NEGATED_PREDICATES.extend(
            getattr(_mod, "NEGATED_PREDICATES", []))
        SCAFFOLD += list(getattr(_mod, "SCAFFOLD", []))
        WITHIN_RENAMES += list(getattr(_mod, "WITHIN_RENAMES", []))
        EXTRA_PATTERNS += list(getattr(_mod, "EXTRA_PATTERNS", []))
        EXTRA_DOMAINS.update(getattr(_mod, "EXTRA_DOMAINS", {}))
    except ImportError:
        pass
