# Generalization protocol

This document states the rules a generalization claim must
satisfy, and the current standing of each claim. It reflects
commit f5065ddb8199f2e3713e6c7d0bbec742d58ad72e. Register
guarantee G5 tracks this protocol.

## Rules

1. A claim about unseen material needs an evaluation on
   material the developers never tuned against.
2. Splits separate whole statutes, whole drafting templates
   and whole jurisdictions where the corpus allows it. Near
   duplicates stay in one split.
3. The implementation, rule files, scoring and candidate
   generators freeze before a blind split opens.
4. A split that informs development becomes development
   material from that moment on, permanently.
5. Results are published with and without corpus-specific
   phrase maps, so the cost of corpus knowledge is visible.
6. Every comparative claim names its baseline, its
   denominator, its uncertainty and its resource budget.
7. Refusing more inputs never counts as improvement on its
   own. Coverage travels with accuracy in every report.

## Current standing

- benchmark100 is development material. Its climb result,
  53 of 80 with 0 false accepts at f5065dd, is a development
  corpus achievement. The README says so, and the reproduction
  in docs/RESEARCH_REGISTER.md entry 1 confirms the number.
- The phrase maps were developed on this corpus. That fact is
  printed in the README beside the numbers it affects.
- The transfer evaluation in benchmark100/transfer.py is a
  controlled synthetic check of the age-interval grammar. It
  shows a threshold-checking advantage over a number-matching
  baseline on generated variants. It estimates nothing about
  unseen legislation.
- The SCLB validation and holdout splits are frozen and
  unevaluated: 0 of 20 and 0 of 60. The blind runner exists.
  The bundles do not. Measured accuracy on unseen legislation
  is UNESTABLISHED, register entry G5.3.
- The two public probes in benchmark_sclb/probes/ informed
  development. They are disclosed as regression material in
  the repository. They count as development evidence only.
- The six-case LLM pilot is too small to support a superiority
  claim for any arm. benchmark_sclb/pilot_metrics.py reports
  the corrected abstention treatment and the missing effort
  measurements. A paired study with a prospective power
  analysis is the next step, and docs/VERIFICATION.md
  specifies its design.

## What a valid future claim looks like

A valid claim names the frozen implementation commit, the
split, the custodian, the bundle hash, the denominators for
every rate, and the results with corpus-specific rules both
enabled and disabled. Anything shorter is a development
report and must be labelled as one.
