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

## Public validation diagnostics

Run `python -m benchmark_sclb.probes` from the checkout. This deliberately reports failure if either of the two preregistered validation refusal cases fails a phrase test. The [Big M headnote](https://decisions.scc-csc.ca/scc-csc/scc-csc/en/43/1/document.do#page=2) produced an opaque label instead of the expected explicit refusal. The [Charter section 11(b) phrase](https://laws-lois.justice.gc.ca/eng/Const/FullText.html) for Cody was refused. Both tampered certificates were rejected. A separate guard now prevents a collection of opaque fallback spans from certifying itself. The first run missed one of two explicit refusals. After a general change refusing obligations whose entire content is opaque, both excerpts now trigger explicit refusals. Both are now regression tests. No case-specific blocker was added.

These two exposed excerpts test routing only. They are not independently reviewed judgments. Report them separately from unseen material and disclose this exposure in any future validation analysis. No holdout case text was used. See [the external split protocol](../docs/VERIFICATION.md#blind-evaluation) for independently reviewed bundles.
