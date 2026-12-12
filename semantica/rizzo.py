"""The declared Rizzo data: statutory context and precedent
graph for Rizzo & Rizzo Shoes Ltd. (Re), [1998] 1 S.C.R. 27.

Everything here is a stated premise. The primary section
carries the disputed phrase exactly as the case reports it.
The Interpretation Act s. 10 section is the section's text.
The exclusions section is a structured excerpt: it names the
exclusion categories the Act and its regulations enumerate,
as described in the case; it is not a verbatim quote of one
subsection, and the demo README says so. The ONCA precedent
date is carried at year precision (1995); the SCC judgment
date, January 22, 1998, is the reported decision date.
"""
from __future__ import annotations

from .agency import FAULT_OR_QUIT, INVOLUNTARY_LOSSES
from .authority import AuthorityGraph, PrecedentNode
from .context import ContextSection, StatutoryContext
from .readings import load_readings
from .sir import Expr

PROVISION = "terminated by an employer"

# The competing readings, from the registry data file.
READINGS = load_readings()[PROVISION]["readings"]


def _cause_in(labels) -> Expr:
    return Expr.or_(*[Expr.compare("termination_cause", "==", c)
                      for c in labels])

INTERPRETATION_ACT_S10 = (
    "Every Act shall be deemed remedial, and shall receive "
    "such fair, large and liberal construction and "
    "interpretation as will best ensure the attainment of "
    "the object of the Act according to its true intent, "
    "meaning and spirit.")


def rizzo_context() -> StatutoryContext:
    return StatutoryContext(
        primary=ContextSection(
            id="esa-s40", text=PROVISION,
            uri="https://www.ontario.ca/laws/statute/90e14",
            role="primary"),
        siblings=[
            ContextSection(
                id="esa-exclusions",
                text=("The exclusion categories enumerated in "
                      "the Act and its regulations: an employee "
                      "who quits, an employee guilty of wilful "
                      "misconduct, and frustration of contract."),
                uri="https://www.ontario.ca/laws/statute/90e14",
                role="exclusions"),
            ContextSection(
                id="interpretation-act-s10",
                text=INTERPRETATION_ACT_S10,
                uri="https://www.ontario.ca/laws/statute/90i11",
                role="remedial_directive"),
        ],
        exclusions_declared=frozenset(
            {"employee_quit", "willful_misconduct",
             "frustration"}),
        protected_scope=_cause_in(INVOLUNTARY_LOSSES),
        excluded_scope=_cause_in(
            FAULT_OR_QUIT + ("frustration",)))


def rizzo_graph() -> AuthorityGraph:
    return AuthorityGraph(nodes=[
        PrecedentNode(
            id="onca-1995",
            citation="Rizzo & Rizzo Shoes Ltd. (Re) (1995), "
                     "Ont. C.A.",
            tier="AppellateCourt", provision=PROVISION,
            reading="ONCA-narrow", effective_from="1995-01-01"),
        PrecedentNode(
            id="rizzo-scc-1998", citation="[1998] 1 S.C.R. 27",
            tier="SupremeCourt", provision=PROVISION,
            reading="SCC-contextual",
            effective_from="1998-01-22",
            overrules=["onca-1995"]),
    ])
