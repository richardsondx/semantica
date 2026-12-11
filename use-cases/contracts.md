# Contracts: checking the clauses that turn on a number

Status: works today for clauses inside the supported fragment (numeric thresholds, accompaniment-style exceptions). General contract language is research.

## The challenge

Contract disputes often turn on one number or one exception: notice
of at least 30 days, liability capped at an amount, a right that
applies unless a condition holds. When a contract is formalized, for
execution, analysis or AI review, those are exactly the elements a
formalization can silently move.

## The approach

Take the clause as the source. Ground it under declared rules. Check
the model against it. A moved threshold or a dropped exception comes
back as a counterexample: the concrete situation (the day, the
amount, the party) where the clause and the model disagree.

## Example shape

"A party may terminate with at least 30 days of notice" is outside
today's fragment: the quantity is days, and the modality is a
permission. Semantica returns UNSUPPORTED and says why. Adding a days
quantity and a permission shape is ordinary grounding-rule work, done
the same way G1 to G3 were done: a named rule, a stated premise, and
refusal tests for the shapes near it.

## Why this matters

A contract model that ships with certificates can be audited clause
by clause, and a disagreement between two parties' models becomes a
counterexample either side can check, instead of two readings argued
in the abstract.
