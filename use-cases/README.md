# Use cases

Each case states the problem, what Semantica checks today, and what is
still research. A case marked "Works today" is covered by the supported
fragment in [docs/SCOPE.md](../docs/SCOPE.md) and by tests in this
repository. Anything else is labelled with its real status.

## [Lean Canadian Law](lean-canadian-law/README.md)

Lean Canadian Law formalizes Canadian statutes in Lean, and Steward
reviews the contributions. A Lean proof can be correct while the
encoded provision says the wrong thing: a threshold moved, an
exception dropped. This case adds a semantic check beside the Lean
check, and it starts with a pre-integration pilot on verbatim
provisions, so the claim "it works with Canadian law" is measured
before it is believed.

## [Bilingual legislation](bilingual-legislation.md)

Canadian federal law exists in two equally authoritative versions,
English and French. Two independent texts of one law are two
constraints on one formalization. A formalization that matches the
English and contradicts the French has a semantic error at least one
reader can point to.

## [Contracts](contracts.md)

Contracts turn on thresholds, dates, exceptions and defined terms. A
formalization of a payment term or a termination clause can be checked
the same way as a statute: source on one side, model on the other, a
counterexample when they part.

## [Software specifications](software-specifications.md)

A specification sentence and its implementation model drift apart in
the same ways a statute and its formalization do. Semantica checks the
sentence-level claims that have a declared grounding rule, and refuses
the rest instead of guessing.

## [Scientific formalization](scientific-formalization.md)

A paper states a result in prose, and a formalization encodes it. The
gap between the prose claim and the encoded claim is where wrong
theorems are born. Certificates make that gap an object that can be
checked and challenged.

## [Mathematical informalization](mathematical-informalization.md)

The reverse direction: a formal statement is rendered back into prose
for humans. The prose is a second representation, and it can be
checked against the formal one for dropped conditions and moved
boundaries.

## [AI output evaluation](ai-output-evaluation.md)

An AI system produces a claim about a source document. Semantica
gives evaluators a way to check the checkable part of that claim with
a deterministic kernel, and to record the rest as unverified instead
of scored.
