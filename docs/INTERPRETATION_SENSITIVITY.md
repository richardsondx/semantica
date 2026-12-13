# Interpretation sensitivity analysis

This document describes the capability and its current
status. The design text below predates the engine; the
status section records what Prompt 6 of the programme
built on top of it.

## Current status

The sensitivity engine exists. semantica/sensitivity.py
computes premise influence, canon sweeps, precedent
removal and replacement, temporal reassessment at
declared dates, disagreement witnesses and stability
classifications over interpretation bundles, and issues a
reproducible sensitivity certificate per bundle. The
worked results stand in sensitivity/RESULTS.md, with one
certificate per worked bundle in
sensitivity/certificates/. docs/SENSITIVITY_CERTIFICATES.md
is the guide to reading a certificate.

The engine runs over declared material only: a bundle's
declared readings, premises, canons, authority graph,
domain and dates, plus the variant declarations in
sensitivity/declared_variants.json. Dimensions with no
declared alternative on the worked material (definition,
modality and quantifier scope readings) produce no
variants, and the report says so. Temporal sensitivity
covers the dates a bundle declares; amendment versioning
on dependencies is declared in no worked bundle, so that
part of the design below stays unbuilt.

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

## Pieces that did not exist at the design date

Prompt 6 built most of this list. The status of each
piece:

- A general premise dependency analysis: built as
  single-premise operations (remove, weaken, strengthen,
  replace) with a criticality ranking. Minimal sufficient
  premise sets, redundant premises and joint necessity
  stay unbuilt; the engine tests one premise at a time.
- Counterfactual evaluation across the authority graph:
  built for the bundle's own conclusion. Removing or
  replacing a precedent recomputes the bundle's
  assessment. Recomputing every dependent conclusion
  across bundles stays unbuilt.
- Canon sensitivity sweeps: built. Each canon alone and
  each canon removed run through semantica/canons.py.
  Alternative priority orders stay unbuilt; the sweep
  uses the declared priority order.
- Robustness classification of conclusions: built, as
  the four labels robust, premise-sensitive,
  contradicted and underdetermined.
- Sensitivity certificates that a third party can
  replay: built. A certificate is deterministic data;
  the test suite regenerates each recorded certificate
  and the report byte for byte.

## Acceptance shape for the future work

A finished sensitivity result names the baseline bundle, the
exact change, the preserved premises, the recomputed result,
the distinguishing witness where one exists, and the
completeness of the search. A dispute with surviving
defensible readings returns AMBIGUOUS. A dispute that lacks
the evidence for any reading returns INSUFFICIENT. The
engine reports these states. It never resolves a dispute by
preference.
