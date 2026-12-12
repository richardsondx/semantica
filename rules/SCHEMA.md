# Rule pack schema

Two pack formats live in this folder. The JSON packs under
`en/` and `fr/` are the running format: `semantica/rulepacks.py`
loads, validates, and runs them, and `tests/test_rule_packs.py`
runs them in CI. The YAML format below is the original example
format (`example-age-threshold.yaml`); a YAML pack states the
same four parts in the same spirit.

## JSON packs (the running format)

Every file in `rules/en/` or `rules/fr/` with a .json extension
is a rule pack. Each pack declares:

- `rule_id`: the pack's name. It does not change once merged.
- `premise`: one or two plain sentences stating the interpretive
  step a reader must accept for the pack to be sound.
- `positive`: entries of {source, model, via}. The named
  pipeline (`strict` or `compositional`) must ground the source
  to a reference equivalent to `model`.
- `negative_traps`: entries of {source, why, via}. The named
  pipeline must return UNSUPPORTED on the source.
- `mutations`: entries of {source, model, why, via}, where
  `source` is one of the pack's positive sources. The kernel
  must REFUTE `model` against the grounded reference.

A pack with an empty list in any part fails validation. A pack
never widens a rule to make a failing example pass.

## YAML packs (the example format)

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
