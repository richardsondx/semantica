"""The declared Bell ExpressVu data: statutory context and
precedent graph for Bell ExpressVu Limited Partnership v.
Rex, 2002 SCC 42.

This file is data, in the examples tree, on purpose: the
litmus test is that the case needs no code in the semantica
package beyond the registry entry
(rules/readings/bell-expressvu.json).

The primary section carries the disputed phrase from the
Radiocommunication Act, s. 9(1)(c). The two scheme siblings
are structured excerpts: they state the definitional and
scheme content the case turned on (the s. 2 definition of a
lawful distributor as holding the lawful right in Canada,
and the Broadcasting Act policy that the Canadian
broadcasting system is owned and controlled by Canadians);
they are not verbatim quotes of the sections, and the
example README says so. The precedent dates are the ones
the case materials declare: the Court of Appeal ruling in
2000 (carried from September 1, 2000) and the Supreme Court
judgment of April 26, 2002.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from semantica.authority import AuthorityGraph, PrecedentNode
from semantica.context import ContextSection, StatutoryContext
from semantica.readings import load_readings
from semantica.sir import Expr

PROVISION = "authorization from a lawful distributor"

READINGS = load_readings()[PROVISION]["readings"]
DOMAIN = load_readings()[PROVISION]["domain"]

# The world the two courts divided on: a US-licensed
# distributor's foreign DTH signal, decoded in Canada.
GREY_MARKET_WORLD = {
    "distributor_license": "foreign_us_licensed",
    "signal_origin": "foreign_dth_signal"}


def bell_context() -> StatutoryContext:
    return StatutoryContext(
        primary=ContextSection(
            id="radiocommunication-act-s9-1-c", text=PROVISION,
            uri="https://laws-lois.justice.gc.ca/eng/acts/R-2/",
            role="primary"),
        siblings=[
            ContextSection(
                id="radiocommunication-act-s2",
                text=("Under the Radiocommunication Act, a "
                      "lawful distributor is a person who has "
                      "the lawful right in Canada to "
                      "distribute an encoded signal."),
                uri="https://laws-lois.justice.gc.ca/eng/acts/R-2/",
                role="scheme"),
            ContextSection(
                id="broadcasting-act-scheme",
                text=("Under the Broadcasting Act, the "
                      "Canadian broadcasting system shall be "
                      "effectively owned and controlled by "
                      "Canadians, and is regulated and "
                      "supervised by the CRTC."),
                uri="https://laws-lois.justice.gc.ca/eng/acts/B-9.01/",
                role="scheme"),
        ],
        scheme_scope=Expr.compare(
            "distributor_license", "==", "canadian_crtc_licensed"))


def bell_graph() -> AuthorityGraph:
    return AuthorityGraph(nodes=[
        PrecedentNode(
            id="bcca-2000",
            citation="Bell ExpressVu Limited Partnership v. "
                     "Rex (2000), B.C.C.A.",
            tier="AppellateCourt", provision=PROVISION,
            reading="BCCA-broad-lawful",
            effective_from="2000-09-01"),
        PrecedentNode(
            id="scc-2002",
            citation="Bell ExpressVu Limited Partnership v. "
                     "Rex, 2002 SCC 42",
            tier="SupremeCourt", provision=PROVISION,
            reading="SCC-scheme-licensed",
            effective_from="2002-04-26",
            overrules=["bcca-2000"]),
    ])
