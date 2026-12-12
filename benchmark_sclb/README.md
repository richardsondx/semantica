# SCLB-100: the Semantica Canadian Legal Benchmark

100 Supreme Court of Canada cases across 10 categories of
semantic reasoning, split 2 regression controls, 18 dev,
20 validation, and 60 frozen holdout. Splits and expected
regimes are pre-registered in manifest.json (built by
build_manifest.py); HOLDOUT_LOCK.json pins a SHA-256 of
every holdout entry, and CI fails if a frozen entry
changes.

- run_sclb.py: the 4-stage evaluator. It evaluates only
  populated cases (fixtures in cases/) and reports coverage
  separately from accuracy in RESULTS.md.
- stats.py: exact McNemar tests and Wilson intervals for
  the paired arm comparison.
- arm_runner.py: the 3-arm study harness (AI alone,
  AI + Lean, AI + Semantica). It makes no calls and records
  "not run (no credits)" until a live run is authorized.

Honesty rules: no case text is fabricated. Entries carry
text_status awaiting_historical_text_audit until a fixture
is populated from a verified text; dev fixtures that model
a case pattern on declared data are marked scoped_model,
and refusal fixtures carry operative phrases, marked
operative_phrase. The two controls are the audited Rizzo
and Bell ExpressVu examples.
