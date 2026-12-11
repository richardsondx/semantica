# Scientific formalization: the prose claim and the encoded claim

Status: research direction. The certificate protocol applies unchanged; domain grounding rules for scientific prose do not exist yet.

## The challenge

Formalizing a scientific paper means turning prose claims into
formal statements. The prose says "for sufficiently large n", the
encoding picks a bound. The prose states a result under conditions,
the encoding drops one. The resulting theorem is proved, and it is a
theorem about a slightly different claim than the paper made.

## The approach

The paper's sentence is the source. The formal statement is the
candidate. Semantica's contribution is the certificate layer: which
grounding rules were used, which conditions were declared out of
scope, and a counterexample whenever the two representations part on
a checkable dimension such as a bound, a range, or an exception.

Where the claim turns on terms with no declared rule ("sufficiently
large"), the honest result is UNSUPPORTED or an explicitly declared
assumption, recorded in the certificate where a reader can see it,
not absorbed silently into the formalization.

## Why this matters

Reviewers of a formalization currently re-derive the correspondence
between prose and code by reading both. A certificate turns that
correspondence into an artifact: checkable by a kernel, challengeable
with a counterexample, and explicit about what it does not cover.
