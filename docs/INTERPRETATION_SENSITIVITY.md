# Interpretation sensitivity analysis

This document describes the planned capability and its
current status. It reflects commit
f5065ddb8199f2e3713e6c7d0bbec742d58ad72e.

## Current status

The sensitivity engine does not exist. No module in
semantica/ computes premise influence, canon sensitivity or
precedent removal across interpretations. Prompt 6 of the
programme builds it. This document records the design and
the pieces that already exist, so a reader can tell the two
apart.

## The question

Ordinary verification asks whether two interpretations agree.
Sensitivity analysis asks where they disagree, which premises
carry the disagreement, and which change would make them
agree. An interpretation is a bundle: source material, facts,
premises, interpretive canons, authorities, temporal context
and a declared domain. Evaluation maps a bundle to a result.
Removing one premise and evaluating again gives a second
result. A difference between the two results marks the
premise as influential under the declared framework. The
same construction applies to canons, authorities, dates and
factual assignments.

Influence is conditional. It holds inside the declared
framework and its permitted changes. A report must state the
perturbation space it searched and whether the search was
exhaustive, symbolic or sampled.

## Pieces that already exist

- Distinguishing witnesses. REFUTED verdicts carry a concrete
  world where two readings disagree. The kernel produces
  these today.
- Preserved alternatives. Competing interpretations that
  disagree produce AMBIGUOUS with the disagreeing world as
  witness. The kernel never picks a silent winner.
- Authority replay. Declared authority chains can be
  re-resolved at verification time, with pinned hashes and a
  query date. The Rizzo and Bell ExpressVu extensions carry
  this machinery.
- Declared canon and priority data. Canons and priority links
  are explicit records with declared effects, in
  semantica/canons.py and semantica/priority.py.
- Conditional results for declared exceptions.
  check_linked_exception evaluates one declared exception
  against a local rule and returns a conditional kernel
  result.

## Pieces that do not exist

- A general premise dependency analysis: minimal sufficient
  premise sets, redundant premises, joint necessity.
- Counterfactual evaluation across the authority graph:
  removing a precedent and recomputing every dependent
  conclusion.
- Canon sensitivity sweeps: each canon alone, each canon
  removed, alternative priority orders.
- Robustness classification of conclusions, such as fact
  sensitive, canon sensitive, precedent sensitive or
  invariant within scope.
- Sensitivity certificates that a third party can replay.

## Acceptance shape for the future work

A finished sensitivity result names the baseline bundle, the
exact change, the preserved premises, the recomputed result,
the distinguishing witness where one exists, and the
completeness of the search. A dispute with surviving
defensible readings returns AMBIGUOUS. A dispute that lacks
the evidence for any reading returns INSUFFICIENT. The
engine reports these states. It never resolves a dispute by
preference.
