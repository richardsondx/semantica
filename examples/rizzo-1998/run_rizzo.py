"""Rizzo & Rizzo Shoes Ltd. (Re), [1998] 1 S.C.R. 27, end to end.

The disputed words are three: "terminated by an employer"
(Ontario Employment Standards Act). Two courts read them two
ways. This script shows what Semantica says at four stages,
and every stage's claim is carried by a certificate that
verifies offline:

1. Bare text alone: AMBIGUOUS. The two declared readings
   disagree, and under the Rizzo scenario assumptions the
   kernel's counterexample is the exact world the courts
   divided on: a bankruptcy order, a trustee as direct agent.
2. 1996, before the Supreme Court ruled: AMBIGUOUS. The
   graph's highest tier is not yet active, so precedent
   resolution selects nothing.
3. Statutory context plus canons: the exclusion list in the
   Act and Ontario's remedial construction directive
   (Interpretation Act, s. 10) select the contextual reading:
   VERIFIED, with every sibling section hash and both canon
   premises pinned in the certificate.
4. 1998 and after: the Supreme Court precedent is active and
   outranks the Court of Appeal ruling. The contextual
   reading is VERIFIED; the narrow reading is REFUTED, and
   under the Rizzo scenario its counterexample is the
   bankruptcy world again.

Run: python3 examples/rizzo-1998/run_rizzo.py
Exits non-zero if any stage's verdict differs from the above.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from semantica.agency import READINGS, RIZZO_WORLD
from semantica.authority import chain_for, decide_lowering
from semantica.certificate import build_certificate, verify_certificate
from semantica.compositional import interpret_source_compositional
from semantica.kernel import check_equivalence
from semantica.agency import agency_domain
from semantica.rizzo import PROVISION, rizzo_context, rizzo_graph
from semantica.sir import Expr

FAILURES = []


def check(label, condition, detail=""):
    print(f"  {'ok' if condition else 'FAIL'}  {label}"
          + (f"  {detail}" if detail else ""))
    if not condition:
        FAILURES.append(label)


def certify(label, cert):
    ok, problems = verify_certificate(cert)
    check(f"{label}: certificate verifies offline", ok,
          "; ".join(problems[:2]))
    return cert


def main():
    text = PROVISION
    onca = READINGS["ONCA-narrow"]
    scc = READINGS["SCC-contextual"]
    scenario = [Expr.compare("termination_cause", "==",
                             "bankruptcy_order"),
                Expr.compare("direct_agent", "==",
                             "trustee_or_court")]

    print("Stage 1: the bare phrase")
    base = interpret_source_compositional(text)
    cert = build_certificate(
        text, base, onca, str(onca),
        extra_interpretations=[scc],
        extra_interpretation_sources=[str(scc)])
    check("verdict is AMBIGUOUS",
          cert["result"]["state"] == "AMBIGUOUS",
          f"witness {cert['result']['counterexample']}")
    certify("stage 1", cert)
    r = check_equivalence(onca, scc, agency_domain(), scenario)
    check("under the Rizzo scenario the readings are REFUTED "
          "as equivalents, at the Rizzo world",
          r.state == "REFUTED" and r.counterexample == RIZZO_WORLD,
          f"{r.state} {r.counterexample}")

    print("Stage 2: 1996, the Court of Appeal ruling stands, "
          "the Supreme Court has not ruled")
    graph = rizzo_graph()
    chain96 = chain_for(graph, text, "1996-06-01")
    check("precedent resolution selects nothing in 1996",
          chain96["selected"] is None,
          "; ".join(chain96["reasons"]))
    interp96 = interpret_source_compositional(
        text, authority_chain=chain96)
    cert = build_certificate(
        text, interp96, onca, str(onca),
        extra_interpretations=[scc],
        extra_interpretation_sources=[str(scc)],
        authority_chain=chain96)
    check("verdict is AMBIGUOUS",
          cert["result"]["state"] == "AMBIGUOUS")
    certify("stage 2", cert)

    print("Stage 3: statutory context and canons")
    ctx = rizzo_context()
    canons = ["Canon-Expressio-Unius", "Canon-Remedial-Liberal"]
    interp3 = interpret_source_compositional(
        text, context=ctx, canons=canons)
    check("the canons select the contextual reading",
          interp3.expr == scc and interp3.canons_applied == canons)
    cert = build_certificate(text, interp3, scc, str(scc),
                             context=ctx)
    check("verdict is VERIFIED",
          cert["result"]["state"] == "VERIFIED")
    certify("stage 3", cert)

    print("Stage 4: 1998 and after, the Supreme Court "
          "precedent is active")
    chain98 = chain_for(graph, text, "1998-02-01")
    check("precedent resolution selects the contextual "
          "reading and overrules the 1995 ruling",
          chain98["selected"] == "SCC-contextual"
          and chain98["overruled"] == ["onca-1995"],
          "; ".join(chain98["reasons"]))
    print("  decide lowering:",
          decide_lowering(graph, text, READINGS))
    interp4 = interpret_source_compositional(
        text, authority_chain=chain98)
    cert = build_certificate(text, interp4, scc, str(scc),
                             authority_chain=chain98)
    check("the contextual reading is VERIFIED",
          cert["result"]["state"] == "VERIFIED")
    certify("stage 4 (SCC)", cert)
    cert = build_certificate(text, interp4, onca, str(onca),
                             assumptions=scenario,
                             authority_chain=chain98)
    check("the narrow reading is REFUTED, at the Rizzo world",
          cert["result"]["state"] == "REFUTED"
          and cert["result"]["counterexample"] == RIZZO_WORLD,
          f"{cert['result']['state']} "
          f"{cert['result']['counterexample']}")
    certify("stage 4 (ONCA)", cert)

    if FAILURES:
        print(f"\n{len(FAILURES)} stage checks failed")
        return 1
    print("\nAll four stages produce the stated verdicts, "
          "and every certificate verifies offline.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
