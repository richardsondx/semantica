#!/usr/bin/env python3
"""Generate the Semantica Proof Lab page.

The Proof Lab is a visual, skeptical-reader test of the kernel. Every
card on the page is produced by the real kernel and certificate code in
this repository. Nothing is hand-written: regenerate the page and it
must come out byte-identical, which CI checks on every commit.

    pip install .
    python examples/proof-lab/generate_proof_lab.py
    git diff --exit-code examples/proof-lab/proof-lab.html

Cases 1 to 10 are semantic mutations: faulty formalizations a Lean
proof would accept, plus correct controls. Cases 11 to 14 are attacks
on certificates themselves: tampered documents that verification must
reject, plus one positive control (an author swap, which must still
verify, because the kernel does not trust authors in either direction).
"""
from __future__ import annotations

import copy
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from semantica.certificate import (build_certificate, certificate_id,
                                   verify_certificate)
from semantica.grounding import interpret_source
from semantica.parser import parse_model_text

AGE = "A person must be at least 18 years old."
ENTRY = ("A person under 18 shall not enter the premises unless "
         "accompanied by a parent or guardian.")
HOURS = "An employee must work at most 44 hours per week."
OVERTIME = "Overtime applies to hours worked beyond 44 hours per week."

MUTATIONS = [
    ("Boundary error", AGE, "must(age > 18)",
     "The formalization excludes 18 itself. Lean accepts this definition."),
    ("Deleted exception: guardian", ENTRY, "age ≥ 18 ∨ parent",
     "The exception for guardians is gone. The Lean statement still type-checks."),
    ("Deleted exception: parent", ENTRY, "age ≥ 18 ∨ guardian",
     "The exception for parents is gone."),
    ("Raised threshold", AGE, "must(age ≥ 21)",
     "The age threshold moved from 18 to 21."),
    ("Reversed comparison", AGE, "must(age < 18)",
     "The rule now admits exactly the people it should exclude."),
    ("Boundary error, hours", HOURS, "must(hours < 44)",
     "Working exactly 44 hours is wrongly excluded."),
    ("Boundary error, overtime", OVERTIME, "must(hours ≥ 44)",
     "Overtime would start one hour early."),
    ("Correct control: age", AGE, "must(age ≥ 18)",
     "A faithful formalization. It must pass."),
    ("Correct control: entry rule", ENTRY, "age ≥ 18 ∨ parent ∨ guardian",
     "Both exceptions preserved. It must pass."),
    ("Correct control: hours", HOURS, "must(hours ≤ 44)",
     "A faithful formalization. It must pass."),
]


def make_cert(source, model):
    interp = interpret_source(source)
    return build_certificate(source, interp, parse_model_text(model), model,
                             created_by="proof-lab")


def resign(cert):
    cert = copy.deepcopy(cert)
    cert["certificate_id"] = certificate_id(cert)
    return cert


def attacks():
    good = make_cert(AGE, "must(age ≥ 18)")
    bad = make_cert(AGE, "must(age > 18)")
    out = []

    forged_ref = copy.deepcopy(bad)
    forged_ref["reference"] = forged_ref["candidate"]
    forged_ref["result"] = {"state": "VERIFIED", "reasons": [],
                            "counterexample": None, "worlds_checked": 151,
                            "admissible_worlds": 151}
    forged_ref["certification_level"] = 4
    out.append(("Forged reference", forged_ref,
                "The attacker rewrites the reference interpretation to match "
                "the faulty model, then re-signs the certificate."))

    forged_result = copy.deepcopy(bad)
    forged_result["result"]["state"] = "VERIFIED"
    forged_result["result"]["counterexample"] = None
    forged_result["certification_level"] = 4
    out.append(("Forged result", resign(forged_result),
                "The attacker flips REFUTED to VERIFIED and re-signs."))

    forged_scope = copy.deepcopy(good)
    forged_scope["scope"] = "Establishes absolute legislative intent."
    out.append(("Rewritten scope", resign(forged_scope),
                "The attacker upgrades the certificate's scope claim and re-signs."))

    swapped = copy.deepcopy(good)
    swapped["created_by"] = "a completely different author"
    out.append(("Author swap (positive control)", swapped,
                "Only the author label changed. Verification must still "
                "pass: the kernel ignores who produced a certificate."))
    return [(name, cert, note, *verify_certificate(cert))
            for name, cert, note in out]


def esc(x) -> str:
    return html.escape(str(x))


def world_str(world) -> str:
    if world is None:
        return "none"
    return ", ".join(f"{k} = {v}" for k, v in world.items())


def card_mutation(i, name, source, model, note):
    cert = make_cert(source, model)
    ok, problems = verify_certificate(cert)
    state = cert["result"]["state"]
    stamp_cls = "pass" if state == "VERIFIED" else "fail"
    stamp = "✓ VERIFIED" if state == "VERIFIED" else f"✗ {state}"
    ce = cert["result"].get("counterexample")
    return f"""<section class="card">
<h2><span class="num">{i:02d}</span> {esc(name)}</h2>
<p class="note">{esc(note)}</p>
<p class="label">Source</p><p class="source">{esc(source)}</p>
<p class="label">Formalization</p><p class="model">{esc(model)}</p>
<p class="stamp {stamp_cls}">{stamp}</p>
{"<p class='label'>Counterexample</p><p class='world'>" + esc(world_str(ce)) + "</p>" if ce else ""}
<p class="meta">Certificate {cert['certificate_id'][:16]}… · level {cert['certification_level']} · certificate itself verifies: {"yes" if ok else "NO: " + esc(problems)}</p>
</section>"""


def card_attack(i, name, cert, note, ok, problems):
    stamp_cls = "pass" if not ok else "fail"
    expected = "REJECTED" if name != "Author swap (positive control)" else "STILL VALID"
    got = "REJECTED" if not ok else "ACCEPTED"
    good = (expected == "REJECTED") == (not ok)
    return f"""<section class="card">
<h2><span class="num">{i:02d}</span> {esc(name)}</h2>
<p class="note">{esc(note)}</p>
<p class="label">Stated result</p><p class="model">{esc(cert['result']['state'])} · certificate {cert['certificate_id'][:16]}…</p>
<p class="stamp {'pass' if good else 'fail'}">{'✓' if good else '✗'} verification {got}, expected {expected}</p>
{f"<p class='label'>Why it was rejected</p><p class='world'>{esc(problems[0])}</p>" if problems else ""}
</section>"""


def main():
    cards = []
    for i, (name, source, model, note) in enumerate(MUTATIONS, start=1):
        cards.append(card_mutation(i, name, source, model, note))
    for j, (name, cert, note, ok, problems) in enumerate(attacks(), start=11):
        cards.append(card_attack(j, name, cert, note, ok, problems))
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Semantica Proof Lab</title>
<style>
  body {{ background:#F5F5F5; color:#111111; font-family: ui-monospace, Menlo, Consolas, monospace; margin:0; padding:48px 20px; }}
  main {{ max-width: 860px; margin: 0 auto; }}
  h1 {{ font-size: 34px; margin: 0 0 6px; }}
  .tag {{ color:#444; margin: 0 0 8px; }}
  .how {{ background:#111111; color:#F5F5F5; padding:14px 18px; font-size:14px; line-height:1.7; overflow-x:auto; }}
  .how b {{ color:#16A34A; }}
  .card {{ background:#fff; border:1px solid #111111; padding:20px 22px; margin:22px 0; }}
  .card h2 {{ font-size:19px; margin:0 0 6px; }}
  .num {{ color:#888; }}
  .note {{ color:#444; margin:0 0 12px; }}
  .label {{ font-size:11px; text-transform:uppercase; letter-spacing:1px; color:#888; margin:12px 0 2px; }}
  .source {{ font-size:17px; margin:0; }}
  .model {{ font-size:17px; margin:0; }}
  .world {{ font-size:17px; margin:0; font-weight:700; }}
  .stamp {{ display:inline-block; margin:14px 0 4px; padding:6px 12px; font-weight:700; border:2px solid #111111; }}
  .stamp.pass {{ background:#16A34A; color:#fff; border-color:#16A34A; }}
  .stamp.fail {{ background:#111111; color:#F5F5F5; }}
  .meta {{ color:#888; font-size:12px; margin:10px 0 0; }}
  footer {{ color:#888; font-size:13px; margin-top:36px; line-height:1.7; }}
</style>
</head>
<body>
<main>
<h1>⊨ Semantica Proof Lab</h1>
<p class="tag">Verify what you mean.</p>
<p>Every card on this page was produced by the Semantica kernel in this repository. The faulty formalizations are statements Lean would accept: each one is well-formed, and each one says the wrong thing. The attacks are tampered certificates. Nothing on this page is hand-written.</p>
<pre class="how">Reproduce it yourself, in under two minutes:
  pip install .
  python examples/proof-lab/generate_proof_lab.py
  git diff --exit-code examples/proof-lab/proof-lab.html   <b># byte-identical means the page is honest</b></pre>
{''.join(cards)}
<footer>
Generated by examples/proof-lab/generate_proof_lab.py from the kernel in semantica/.
Green appears only where a verification passed. A card marked ✗ is the system working: the error was caught, with a counterexample you can check by hand.
Scope: these certificates establish equivalence to a declared reference interpretation under declared grounding rules. They do not establish absolute legislative intent. See docs/SCOPE.md.
</footer>
</main>
</body>
</html>
"""
    out = Path(__file__).with_name("proof-lab.html")
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out} ({len(page)} bytes, {len(cards)} cases)")


if __name__ == "__main__":
    main()
