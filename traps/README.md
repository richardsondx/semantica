# Traps

A trap is a sentence that looks formalizable and is not, or a
pair of sentences whose meanings differ in a way a careless
reader misses. Traps are the permanent regression suite for the
failure mode this project exists to prevent: a confident wrong
formalization.

## Who submits traps

Anyone. A trap submission needs no code. Lawyers, law students,
and readers of statutes are the best source: they know where
the text is doing something a quick reading flattens.

## How to submit

Open a pull request adding one small text file per trap to
this folder, named for the trap in lowercase with hyphens, for
example `reasonable-person-standard.txt`. The file states four
things, in this order:

```
Sentence: <the sentence, verbatim, with its source if it is real>
Expected: <UNSUPPORTED, or the pair verdict for a two-sentence trap>
Why: <one or two sentences naming the trap>
Source: <act, section, and URI, or "constructed" for an invented sentence>
```

For a pair trap (an English and French pair that diverge, or
two English sentences that differ by one word), include both
sentences, labelled A and B, and state what the difference does
to the meaning.

## What makes a good trap

- An open-textured word doing real work: "reasonable",
  "adequate", "sufficient", "undue hardship", "just cause".
- A scope shift: an exception, a "subject to", a "despite" that
  moves which cases the rule covers.
- A negation in a subordinate clause.
- A number that belongs to a different clause than it appears
  to: a window next to a count, a rate next to a cap.
- An English and French pair whose thresholds or forces differ.

## What happens to a trap

Every trap in this folder runs in CI. The expected verdict is
the contract: if a grounding change ever makes a trap ground,
the build fails and the change does not merge. A trap that
Semantica already handles correctly is still valuable: it
becomes a guard against the next change. Confirmed traps are
never deleted.
