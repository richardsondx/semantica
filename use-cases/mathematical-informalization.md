# Mathematical informalization: prose rendered from a proof

Status: research direction. The check is symmetric to formalization; the tooling for it is not built.

## The challenge

Formal results are increasingly rendered back into prose: textbook
explanations, AI-generated summaries of theorems, documentation for
proof libraries. The rendering drops conditions. "For all n greater
than 2" becomes "for all n". The prose is fluent, widely read, and
wrong at exactly the boundary the original statement was careful about.

## The approach

Run the verification in reverse. The formal statement is one
representation, the prose is the other. Ground the prose under
declared rules and check the pair for equivalence over the declared
domain. A dropped condition or a moved boundary produces the same
kind of counterexample as in the formalization direction: the value
where the prose and the statement disagree.

## Why this matters

Prose renderings are how most people meet a formal result. An error
in the rendering propagates further than an error in the proof,
because the rendering is what gets quoted. A checkable rendering,
with its scope stated, gives readers a way to know which sentences
were verified against the statement and which were not.
