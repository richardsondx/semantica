# Rule pack schema

Every file in rules/ with a .yaml extension is a rule pack.
The test harness loads all of them. A pack that misses a
required field fails the harness before any example runs.

## Required fields

- `id`: the rule name. Lowercase, words joined by hyphens. The
  id is the name the rule carries in certificates, so it does
  not change once a pack has merged.
- `premise`: one or two plain sentences. The premise states the
  interpretive step the reader must accept for this rule to be
  sound. It names the words the rule reads and the reading it
  gives them.
- `grounds`: a list of positive examples. Each entry has:
  - `source`: the sentence, written as a real statute writes it.
  - `model`: the formal statement the sentence must ground to,
    in Semantica model syntax.
- `refuses`: a list of trap examples. Each entry has:
  - `source`: the sentence that must return UNSUPPORTED.
  - `why`: one sentence naming the trap: the vague word, the
    scope shift, the negation, the extra threshold.
- `mutations`: a list of faulty models. Each entry has:
  - `source`: a sentence from `grounds`.
  - `model`: a model of that sentence with one meaning changed.
  - `why`: one sentence naming the change: an off-by-one
    boundary, a dropped condition, a flipped force, a swapped
    priority.

## Harness rules

- Every pack must declare premise, positives, traps, and
  mutations. An empty list in any of the four fails the pack.
- Every pack must include at least one trap with an
  open-textured word (for example "reasonable", "adequate",
  "sufficient") and at least one trap that is not about vague
  words (a scope shift, a negation flip, an exception).
- Every positive example must have at least one mutation.
- CI runs the packs on every pull request. A pack is code for
  review purposes: it changes what the system accepts, so it
  gets the same scrutiny as a grounding change in Python.
- A pack never widens a rule to make a failing example pass.
  If a positive example stops grounding, the fix is in the
  rule or the example is wrong. The trap list only grows.
