"""Bell ExpressVu Limited Partnership v. Rex, 2002 SCC 42.

The generalization litmus test for the Rizzo machinery: a
second Supreme Court precedent case, in a different field,
run entirely on declared data. Nothing about this case
exists in the semantica package except its readings
registry entry; the context and graph are data in this
directory.

The disputed words are in the Radiocommunication Act,
s. 9(1)(c): decoding an encrypted subscription signal is an
offence unless the person has "authorization from a lawful
distributor". Grey-market dealers sold subscriptions to US
direct-to-home satellite services. The British Columbia
Court of Appeal read "lawful distributor" broadly: a
distributor lawfully licensed where it operates, including
in the United States. The Supreme Court read the phrase
inside the Canadian broadcasting scheme: a lawful
distributor is one authorized under that scheme.

1. Bare text alone: AMBIGUOUS; the readings divide exactly
   on the grey-market world (a foreign US-licensed
   distributor).
2. 2001: AMBIGUOUS; the Court of Appeal precedent is active
   but the graph's highest tier has not ruled.
3. Scheme context plus Canon-Statutory-Scheme: VERIFIED
   for the scheme reading; the broad reading covers worlds
   outside the scheme scope the context declares.
4. 2002 and after: VERIFIED for the Supreme Court reading,
   REFUTED for the broad reading at the grey-market world.

Run: python3 examples/bell-expressvu-2002/run_bell.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from bell_data import (DOMAIN, GREY_MARKET_WORLD, PROVISION,
                       READINGS, bell_context, bell_graph)

from semantica.authority import chain_for
from semantica.certificate import build_certificate, verify_certificate
from semantica.compositional import interpret_source_compositional
from semantica.kernel import check_equivalence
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


def main():
    text = PROVISION
    broad = READINGS["BCCA-broad-lawful"]
    scheme = READINGS["SCC-scheme-licensed"]
    scenario = [Expr.compare("distributor_license", "==",
                             "foreign_us_licensed"),
                Expr.compare("signal_origin", "==",
                             "foreign_dth_signal")]

    print("Stage 1: the bare phrase")
    base = interpret_source_compositional(text)
    cert = build_certificate(
        text, base, broad, str(broad),
        extra_interpretations=[scheme],
        extra_interpretation_sources=[str(scheme)])
    check("verdict is AMBIGUOUS",
          cert["result"]["state"] == "AMBIGUOUS")
    certify("stage 1", cert)
    check("the readings divide on the grey-market world",
          broad.evaluate(GREY_MARKET_WORLD) is True
          and scheme.evaluate(GREY_MARKET_WORLD) is False)
    r = check_equivalence(broad, scheme, DOMAIN, scenario)
    check("under the grey-market scenario the readings are "
          "REFUTED as equivalents, at that world",
          r.state == "REFUTED"
          and r.counterexample == GREY_MARKET_WORLD,
          f"{r.state} {r.counterexample}")

    print("Stage 2: 2001, the Court of Appeal ruling stands")
    graph = bell_graph()
    chain01 = chain_for(graph, text, "2001-06-01")
    check("precedent resolution selects nothing in 2001",
          chain01["selected"] is None)
    interp01 = interpret_source_compositional(
        text, authority_chain=chain01)
    cert = build_certificate(
        text, interp01, broad, str(broad),
        extra_interpretations=[scheme],
        extra_interpretation_sources=[str(scheme)],
        authority_chain=chain01)
    check("verdict is AMBIGUOUS",
          cert["result"]["state"] == "AMBIGUOUS")
    certify("stage 2", cert)

    print("Stage 3: the statutory scheme and its canon")
    ctx = bell_context()
    canons = ["Canon-Statutory-Scheme"]
    interp3 = interpret_source_compositional(
        text, context=ctx, canons=canons)
    check("the scheme canon selects the scheme reading",
          interp3.expr == scheme
          and interp3.canons_applied == canons)
    cert = build_certificate(text, interp3, scheme, str(scheme),
                             context=ctx)
    check("verdict is VERIFIED",
          cert["result"]["state"] == "VERIFIED")
    certify("stage 3", cert)

    print("Stage 4: 2002 and after, the Supreme Court "
          "precedent is active")
    chain02 = chain_for(graph, text, "2002-05-01")
    check("precedent resolution selects the scheme reading "
          "and overrules the 2000 ruling",
          chain02["selected"] == "SCC-scheme-licensed"
          and chain02["overruled"] == ["bcca-2000"])
    interp4 = interpret_source_compositional(
        text, authority_chain=chain02)
    cert = build_certificate(text, interp4, scheme, str(scheme),
                             authority_chain=chain02)
    check("the scheme reading is VERIFIED",
          cert["result"]["state"] == "VERIFIED")
    certify("stage 4 (SCC)", cert)
    cert = build_certificate(text, interp4, broad, str(broad),
                             assumptions=scenario,
                             authority_chain=chain02)
    check("the broad reading is REFUTED, at the grey-market "
          "world",
          cert["result"]["state"] == "REFUTED"
          and cert["result"]["counterexample"] == GREY_MARKET_WORLD,
          f"{cert['result']['state']} "
          f"{cert['result']['counterexample']}")
    certify("stage 4 (BCCA)", cert)

    if FAILURES:
        print(f"\n{len(FAILURES)} stage checks failed")
        return 1
    print("\nAll four stages produce the stated verdicts, "
          "and every certificate verifies offline.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
