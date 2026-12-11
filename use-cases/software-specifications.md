# Software specifications: the sentence and the system

Status: works today for specification sentences inside the supported fragment.

## The challenge

A specification says "the session expires after at most 30 minutes"
and the system implements 30 minutes or more of grace, or the check
is written as a strict inequality. The code compiles, the tests pass,
and the system does something adjacent to what was specified. This is
the same failure as a statute formalized with a moved boundary, one
level down.

## The approach

Treat the specification sentence as the source and the implemented
rule as the formalization. Where a grounding rule covers the
sentence's shape, the kernel checks the pair and returns either a
certificate or the exact input where they disagree: the minute, the
count, the flag.

Sentences outside the fragment return UNSUPPORTED, which is itself
useful information for a specification review: it marks the sentences
whose fidelity currently rests on human reading alone.

## Why this matters

Most specification drift is found late, in production behaviour. A
certificate moves the check to the moment the rule is written, and a
counterexample gives the engineer the failing case directly, in the
form a test can be written from.
