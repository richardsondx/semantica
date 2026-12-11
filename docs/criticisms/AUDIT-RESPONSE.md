# Response to the December 2026 external audit

An external audit of this repository (cloned at 628fdfc) reproduced
live defects against the code and rated the project: certificate
engineering B, true semantic solution D+ / C-. The audit was right
on every reproduced point. This file records what reproduced, what
was fixed, and what remains open. Nothing here is asserted without
a test or a named gap behind it.

## What reproduced, and the fix

1. **G3 and G4 inverted polarity.** "Nobody who is 18 years of age
   or older may apply", "...is disqualified from voting", "...is
   ineligible" all grounded as affirmative age rules. Fixed: the
   partial-age rules now refuse negative and disqualifying force
   (nobody, no one, without, ineligible, disqualified, prohibited,
   barred, forbidden, excluded, denied, fails), permission modality,
   and conditional or exception language. Regression tests:
   tests/test_audit_fixes.py.
2. **Spelled-out numbers bypassed the single-number guard.**
   "...must also have twenty-one years of residency" grounded while
   dropping the residency quantity. Fixed: any spelled-out number
   word in the sentence blocks the partial-age rules.
3. **Partial extraction certified truncated models.** The Elections
   Act model `age ≥ 18`, which omits citizenship and polling day,
   verified with the omission carried in a prose note. Fixed by
   carrying conditions, not notes: every non-age fragment of a
   partial-age sentence must now be inert scaffolding or a declared
   opaque condition from a small printed dictionary. Opaque
   conditions enter the reference as uninterpreted conjuncts. The
   age-only model of Elections Act s. 3 is now REFUTED, with the
   counterexample being an 18-year-old non-citizen. The pilot and
   the benchmark corpus were corrected, with the correction recorded
   in both files.
4. **G2 dropped pre-exception conditions.** "enter without a
   ticket" and "enter if intoxicated" grounded as the plain entry
   rule. Fixed: only an allowlisted venue phrase, or nothing, may
   stand between "enter" and "unless".
5. **G2 turned trailing clauses into accompaniers.** ", except on
   Tuesdays" became a variable named except_on_tuesdays. Fixed:
   commas inside the list are refused (an Oxford comma before "or"
   excepted), items are capped at three words, and items carrying
   relative or negative words (who, not, without, convicted, and
   similar) are refused.
6. **Level 5 vacuity.** The competing expression ¬(age < 18), a
   pure rewrite of the reference, minted a Level 5 certificate.
   Fixed: competing interpretations are compared in a canonical
   normal form (negations pushed inward with comparator flips, De
   Morgan, flattening, sorting). A rewrite of the reference is the
   same reading and mints nothing. A genuinely different formula
   that agrees over the domain (age > 17) still counts.
7. **A test built a certificate that verify rejects.** The
   criticism battery passed an English sentence as a competing
   interpretation's source and never called verify_certificate.
   Fixed: the test passes the competing model text and asserts
   verify_certificate(cert) == (True, []).

## What the same round added

- **Real Lean 4 bridge** (tools/lean_bridge.py): type-checks a real
  .lean file with the real Lean kernel (toolchain version
  recorded), extracts one named definition, and checks its meaning.
  In tests, the mutated model `age > 18` compiles in Lean and is
  REFUTED by Semantica; `18 ≤ age` compiles and VERIFIES (the
  parser now accepts flipped comparators); an arithmetic body is
  reported as outside the fragment, not approximated.
- **French grounding seed** (rule G3FR): the Elections Act pair
  grounds independently in English and French and produces the
  identical reference. Register entry 29 moved from OPEN to
  PARTIAL.
- **SMT cross-check** (tools/smt_crosscheck.py): the exhaustive
  kernel's verdicts were compared against a Z3 encoding on 93
  pairs (benchmark models plus generated pairs), with every
  witness replayed through Expr.evaluate. Zero disagreements. The
  package itself stays dependency-free; Z3 is a check on the
  kernel, not a part of it.
- **Property fuzzing** (tests/test_fuzz.py, hypothesis): kernel
  witness soundness, grounding mutation safety (a mutated sentence
  grounds identically or refuses, never to a different meaning),
  and certificate tamper rejection.
- **Bommarito's traps as tests** (tests/test_bommarito_traps.py):
  the 18 U.S.C. 1030 comparator trio at exactly $5,000, the
  5 U.S.C. 8461 unit error refuted at $3,000, the impossible
  1982/1963 interval as INCONSISTENT, the satisfiable overlapping
  floors with a replayed witness.

## What remains open, honestly

- **No Lean elaboration.** The bridge extracts a definition body
  textually. It does not elaborate Lean terms, and bodies with
  arithmetic, quantifiers or if/then/else are outside the fragment.
  The audit's demand for a real elaborator bridge stands as future
  work.
- **No deontic or defeasible SIR.** Modality is still handled by
  refusal, exceptions by the G2 shape and by assumptions. Priority
  between provisions (canons, authority) is register entries 9 and
  31, still open.
- **No temporal validity.** Register entry 26, still open.
- **The hardest case still declares its reference.** The script now
  says so in its own output (check 0): the regulation's English
  text for that shape returns UNSUPPORTED today. Grounding the
  "not within N days / hours" shape from prose is open work.
- **The 100-provision benchmark has still not been run.** The
  corpus stands at 32 entries plus the 5-provision pilot. Coverage
  of real provisions is 2 of 5 in the pilot (the Elections Act in
  both languages), and no accuracy claim is made beyond measured
  samples.
- **The third Neon audit is still pending** an OpenRouter credit
  top-up, as the README states.

## On the rating

The audit's split rating is accepted as accurate for the code it
cloned. The fixes above raise the floor where the audit found the
holes: no known input in the supported fragment inverts a rule or
drops a condition silently, and every certificate the test suite
builds now passes offline verification. The headline claim of the
project is unchanged and narrower than "a semantic solution for
Lean": Semantica checks, for a small declared fragment, whether a
formal statement says what its source says, and refuses everything
else. The fragment grew by one French shape and one Lean bridge in
this round. It did not grow by adjectives.
