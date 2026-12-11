# AI output evaluation: check the checkable part, record the rest

Status: works today for claims inside the supported fragment. The evaluation workflow around it is research.

## The challenge

AI systems make claims about source documents: summaries, extracted
rules, generated formalizations. Evaluation today is mostly another
model's judgement, expressed as a score. A score cannot be re-run by
a skeptic, and two evaluators' agreement is not evidence either one
is right.

## The approach

Split the claim. The part that falls inside a declared fragment (a
threshold stated in the source, an exception, a boundary) goes to the
kernel: VERIFIED, REFUTED with a counterexample, or AMBIGUOUS. The
rest is recorded as unverified, in those words. The evaluation
artifact is a certificate plus an explicit list of what was not
checked, instead of a single number that mixes the two.

The kernel does not trust the system that produced the claim, and it
does not trust the system that produced the certificate. Both are
inputs. Verification re-derives everything from the source.

## Why this matters

An evaluation a skeptic can re-run offline, on the original source,
with the counterexamples printed, is a different kind of object from
a leaderboard score. It can be attached to a model release, a
procurement decision, or a research claim, and it stays checkable
after every system involved has been replaced.
