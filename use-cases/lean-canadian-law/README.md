# Lean Canadian Law: semantic certificates beside Lean proofs

Lean Canadian Law ([law.nshipyard.com](https://law.nshipyard.com))
formalizes Canadian federal and provincial law in Lean 4. Steward, the
review agent, checks every contribution. This use case is Semantica's
first integration target, and it is being approached in the order the
evidence allows: prove it on real provisions first, integrate second.

## The challenge

A Lean proof establishes that a conclusion follows from an encoded
provision. It does not establish that the encoded provision matches
the statute. The failure modes are concrete:

- A threshold moves: "18 years of age or older" encoded as `age > 18`.
- An exception drops: "parent or guardian" encoded as `parent`.
- A boundary flips: "over 44 hours" encoded as `hours ≥ 44`.

Each wrong encoding can carry a perfectly valid Lean proof. The proof
is correct. The statement is wrong. Today, catching that is a human
reading the statute beside the code, on every contribution.

## The approach

For each encoded provision, the contributor also submits a semantic
certificate: the provision text, the reference interpretation under
declared grounding rules, the formalization, and the kernel result.
Steward runs `semantica verify` on the certificate. Verification needs
no model and no network, and it re-derives the reference from the
provision text itself, so a contributor cannot certify their own
reading by fiat.

A REFUTED certificate comes with a counterexample Steward can put in
the review: the exact situation where the statute and the encoding
disagree.

## Prove it before integrating it: the pilot

The pilot in [pilot/](pilot/) runs Semantica against five verbatim
provisions from Canadian law, with the expected verdict for each one
written before the run:

- Canada Elections Act, s. 3, English: grounded. The age condition is
  verified, a faulty `age > 18` encoding is refuted at age 18, and the
  citizenship and polling-day conditions are carried as declared
  opaque predicates, so an encoding that omits them is refuted too.
- Canada Elections Act, s. 3, French: grounded since the G3FR rule,
  under the same guards. Grounded independently, the French text
  produces the identical reference as the English text.
- Criminal Code, s. 320.14(1)(b): UNSUPPORTED. Two numbers, an
  undeclared quantity, and an exception structure.
- Ontario Employment Standards Act, s. 22(1): UNSUPPORTED. The
  44-hour phrase sits inside a compound obligation.
- Canada Labour Code, s. 171(1): UNSUPPORTED. Spelled-out numbers,
  qualifications, cross-references.

Results: [pilot/RESULTS.md](pilot/RESULTS.md). Run it yourself:

```bash
python use-cases/lean-canadian-law/pilot/run_pilot.py
```

What the pilot proves: the kernel and the certificate path work end
to end on real statutory text where the grounding rules honestly
apply, and everything else is refused rather than guessed. What it
does not prove: coverage. Two grounded provisions out of five (the
same provision in both official languages) is a starting measurement,
not a success rate.

## Integration gates

Steward integration proceeds only as these gates pass, in order:

1. Pilot in CI. Done: the pilot runs in the test suite on every commit.
2. Coverage measurement: 100 real provisions sampled from the Acts
   Lean Canadian Law covers, each with a verdict recorded (grounded,
   refused, or wrong). Published, whatever the numbers are. Done:
   benchmark100/ measured 139 real federal provisions with
   predictions committed before the run: 1 grounded, 138 refused,
   139 of 139 predictions correct, zero false accepts. The grounded
   share (under 1 percent) is the honest starting point gate 3
   works from.
3. Grounding rules for the measured shapes, each with refusal tests,
   until the grounded share is high enough to be useful and every
   refusal is understood.
4. Bilingual pairs: for the top shapes, an English rule and a French
   rule that must agree on one formalization (see
   [../bilingual-legislation.md](../bilingual-legislation.md)).
5. Steward trial: certificates as a non-blocking review artifact for
   one month of contributions, with false accepts and false refuses
   counted in public.
6. Blocking gate only after gate 5 shows zero false accepts.

## Why this matters

For Lean Canadian Law: the review bottleneck moves from "read every
provision beside its encoding" to "read the counterexamples". Encoding
errors get caught at the boundary where they are cheapest to fix.

For contributors: a REFUTED certificate is not a rejection of the
person. It is a concrete world where two texts disagree, which anyone
can check by hand in a minute.

For the law itself: a formalization project that can show, provision
by provision, what it has verified and what it has refused is more
trustworthy than one that only shows proof counts.

## Getting involved

Reproduce the pilot, then pick a provision the pilot refused and
write the grounding rule that covers its shape, with refusal tests
for the shapes near it. That is the work gate 3 is made of.
