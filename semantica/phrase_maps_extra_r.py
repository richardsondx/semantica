"""Chunk R phrase maps: the Rizzo agency phrase.

One whole-claim pattern: the disputed phrase "terminated by
an employer" from Rizzo & Rizzo Shoes Ltd. (Re), [1998]
1 S.C.R. 27. The pattern returns the LITERAL agency reading
(direct_agent = employer), declared in semantica/agency.py.
The phrase is genuinely two-ways readable; the contextual
reading is not grounded from the phrase and enters only as
a declared competing interpretation, or through declared
statutory context, canons, or precedent. The premise of
this pattern is exactly that division, and it is printed
here rather than hidden in the builder.
"""
from __future__ import annotations

import re

from semantica.agency import (DIRECT_AGENTS, TERMINATION_CAUSES,
                              direct_employer_act)


def _c(pattern):
    return re.compile(pattern, re.IGNORECASE)


def _literal_reading(m):
    return direct_employer_act()


PREDICATES = []

SCAFFOLD = []

WITHIN_RENAMES = []

EXTRA_PATTERNS = [
    (_c(r"\bterminated by an employer\b"), _literal_reading),
]

EXTRA_DOMAINS = {
    "termination_cause": {"type": "enum",
                          "values": list(TERMINATION_CAUSES)},
    "direct_agent": {"type": "enum",
                     "values": list(DIRECT_AGENTS)},
}
