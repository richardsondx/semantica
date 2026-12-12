# Scope: what Semantica certifies, and what it does not

## Certified, relative to declared premises

A VERIFIED certificate establishes exactly one claim:

> The candidate formalization and the reference interpretation agree on
> every world in the declared finite domain that satisfies the declared
> assumptions.

The certificate binds the source text by SHA-256 hash, the evidence spans
by exact offsets, the grounding rules by name, and the result by an
integrity hash over the certificate core. Verification re-runs the kernel
on those declared inputs. It does not consult the certificate's author,
an LLM, or a network.

## Not certified

- That the reference interpretation is the true meaning of the source.
  That claim rests on the grounding rules, which are named in the
  certificate as trusted premises, open to challenge.
- Legislative intent, in any absolute sense.
- How a court would decide an unsettled question.
- Anything outside the supported fragment. Out-of-fragment claims return
  UNSUPPORTED.

## Supported fragment (v0, 0.1.0)

Grounding rules:

- G1-at-least: "at least N" → ≥ N, for age (0–150) or hours (0–168).
- G1-more-than: "more than N", "over N", "beyond N" → > N.
- G1-at-most: "at most N" → ≤ N.
- G1-less-than: "less than N", "under N" → < N.
- G2-accompaniment: "under N shall not enter ... unless accompanied by
  a X or Y" → entry allowed when age ≥ N, or X, or Y.
- G3-age-or-older: "is N years of age or older" inside a real statutory
  sentence → age ≥ N, for the age condition only. Strict guards: the
  threshold must be the only number in the sentence, with no negation,
  no exception language and no second threshold. The certificate
  carries an interpretation note declaring the partial scope. This is
  the rule the Canadian law pilot exercises
  (use-cases/lean-canadian-law/pilot/).
- G4-attained-age: "has attained the age of N years" or "has attained
  age N" inside a sentence → age ≥ N, under the same strict guards as
  G3. This is the rule the benchmark corpus exercises on the Income
  Tax Act pension clause quoted in lean-canadian-law
  (benchmark/corpus.json).
- G3FR-ans-ou-plus: "a N ans ou plus" inside a French statutory
  sentence → age ≥ N, under the same guards, with French inert and
  opaque lists. One French shape today, present so the two official
  texts of a Canadian provision can be grounded independently and
  their references compared (the triangulation seed, exercised by the
  pilot's Elections Act pair).

Opaque conditions (G3, G4, G3FR): the partial-age rules do not drop
the rest of the sentence. Every remaining fragment must be inert
scaffolding (subject, copula, positive qualification outcome) or a
declared opaque condition from a small dictionary printed in
grounding.py (a Canadian citizen → citizen; on polling day /
le jour du scrutin → on_polling_day; before the end of the taxation
year → before_taxation_year_end; a resident of Canada →
resident_of_canada). An opaque condition enters the reference as an
uninterpreted boolean conjunct, named in the certificate's notes, so
a model that omits the condition is REFUTED. Any fragment that is
neither makes the sentence UNSUPPORTED. The partial-age rules also
refuse negative or disqualifying force (nobody, disqualified,
ineligible, prohibited), permission modality, conditional or
exception language, spelled-out numbers anywhere in the sentence,
and any second digit number.

G2 guards: the words between "enter" and "unless" must be an
allowlisted venue phrase (the premises, the building, and similar)
or nothing; a condition there ("without a ticket", "if intoxicated")
makes the sentence UNSUPPORTED. The accompanier list accepts plain
short noun phrases joined by "or" (an Oxford comma before "or" is
fine); a trailing clause after the list (", except on Tuesdays") or
a relative clause inside an item ("an adult who is not convicted")
is refused, never turned into an accompanier variable.

Candidate language: comparisons of one declared variable against an
integer constant, boolean variables, ∧ ∨ ¬, parentheses, in Lean-style
definitions, plain expressions, or SIR JSON. A comparison may be
written with the constant on the left (18 ≤ age), as real Lean code
often writes it; the parser normalizes it to the same expression.
Since the arithmetic extension, a comparison may also state a
formula: terms built from variables and exact rational constants
with +, -, * and division by a constant, plus min and max over two
terms, compared against another term (premium = earnings * rate,
penalty = min(1000 * days, 5000)). Term values are exact
rationals, never floats. Quantifiers and if/then/else in model
text remain outside the fragment: tools/lean_bridge.py
type-checks real .lean files with the real Lean kernel and
reports such bodies as outside the fragment rather than
approximating them. The Lean kernel model mirrors the integer
fragment of the term language; rational-valued terms have no
Lean counterpart, and that difference is stated in the Lean
file's header.

Modality: a model may carry deontic force with must(...), may(...)
or must_not(...). Grounding records the source's own modality (the
G1 shapes are obligations), certificates pin it, and the kernel
compares force as structure: a candidate whose force differs from
the reference's, including a bare condition against a modal source,
is REFUTED even when the contents agree.

Defeasibility: a model may write (R unless E): the rule imposes R
only where E does not hold. Nesting gives priority, the outer
exception being consulted first, which is how a specific provision
displaces a general one inside its scope. For rules whose
exception must invert an outcome rather than suspend one, SIR has
prioritized decision lists (Expr.decide): (guard, outcome) pairs
in priority order with a default; the first guard that holds
decides, and order is part of the meaning, so two lists that
differ only in order are different rule systems and the kernel
can refute one against the other.

Temporal validity: check_equivalence_at in semantica/kernel.py
restricts a check to a declared window over a declared date
variable. A verdict inside a window says nothing outside it.
Certificates may also carry an attested validity window and an
official source URI: both are covered by the certificate hash and
format-checked at verification, and both are labelled attested,
not derived, because the kernel cannot derive force dates from
text.

Backends: the exhaustive kernel is the authority and needs no
dependency. An optional SMT backend (semantica/smt.py, needs
z3-solver) decides the same question for domains too large to
enumerate; `semantica check --backend smt` cross-checks the two
backends on domains up to 10,000 worlds and records the method in
the certificate, and verification re-runs the exhaustive kernel
and requires the same state. Above 10,000 worlds the SMT backend
decides without enumerating first: REFUTED rests on a replayed
witness. VERIFIED there asks a second solver (cvc5, when
installed) to prove the difference query unsatisfiable with
proof production on; the certificate pins the proof's SHA-256
(semantica/proofcheck.py) and its reasons say when no proof could
be produced and the verdict rests on one solver. The pinned
artifact is a canonical serialization of the cvc5 proof tree;
checking it independently needs an external proof checker
(carcara), which is not vendored, and no stronger claim is made.

Equivalence method: exhaustive enumeration over the declared finite
domain. This is decidable and terminating by construction. Domains are
small by design; a domain whose enumeration is impractical is a scope
error, and future versions will add symbolic (SMT) checking behind the
same certificate protocol.

## Verification states and exit codes

- VERIFIED (0), REFUTED (1), UNSUPPORTED (2), INSUFFICIENT (2),
  AMBIGUOUS (3), INCONSISTENT (3). Usage errors also exit 2.

## The theoretical limit

If two worlds share identical text, precedent and evidence but differ in
how an authority would resolve an unsettled question, no verifier that
receives identical inputs can distinguish them. Semantica therefore
certifies fidelity to a declared interpretation under declared evidence,
and preserves unresolved ambiguity as AMBIGUOUS instead of resolving it
by fiat.
