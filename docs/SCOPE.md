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
  age N" inside a sentence → age ≥ N, for the age condition only, under
  the same strict guards as G3. When the sentence fixes a time at which
  age is measured, that timing condition is not certified, and the
  certificate note says so. This is the rule the benchmark corpus
  exercises on the Income Tax Act pension clause quoted in
  lean-canadian-law (benchmark/corpus.json).

Candidate language: comparisons of one declared variable against an
integer constant, boolean variables, ∧ ∨ ¬, parentheses, in Lean-style
definitions, plain expressions, or SIR JSON.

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
