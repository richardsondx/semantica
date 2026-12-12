# Grounding rule packs

A grounding rule is a trusted premise: it says how one shape of
statutory sentence is read as a formal statement. Rules used to
live inside one large Python file. A rule pack moves one rule
into its own small file, written in a declarative format that a
lawyer can review without reading code.

## What a pack is

One YAML file per rule, in this folder. The file declares four
things, and all four are required:

- The premise: the interpretive step the rule asks a reader to
  accept, in plain English.
- Positive examples: real-style sentences the rule must ground,
  each with the model it must ground to.
- Trap examples: sentences the rule must refuse with
  UNSUPPORTED. Traps carry the failure modes: open-textured
  words, scope shifts, negation flips, numbers that belong to a
  different clause.
- Mutations: faulty models of the positive examples that the
  kernel must refute, each with the counterexample that refutes
  it where one is known.

## How a pack is checked

The test harness reads every pack in this folder. It grounds
each positive example and compares the result with the declared
model. It checks that each trap returns UNSUPPORTED. It checks
each mutation against its source and requires REFUTED. A pack
that fails any of these does not merge, and a change to the
kernel or the grounding code that breaks an existing pack does
not merge either.

The format and the field rules are in SCHEMA.md. A complete
worked example is in example-age-threshold.yaml.

## Writing a pack

Start from the example file and copy its shape. Keep the premise
to the one interpretive step the rule takes. If a sentence needs
two steps, it needs two packs, or it stays unsupported. A rule
that grounds a sentence by guessing at a vague word is worse
than no rule: when in doubt, put the sentence in the traps.
