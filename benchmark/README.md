# The advanced example corpus

A benchmark corpus for Semantica, built to test the system against
real legal text and against the failure modes named in the criticism
register (docs/criticisms/).

## How the corpus was built

- Expectations were written from the source texts first, and
  committed to git before the benchmark was run. The commit order is
  the evidence: corpus first, results after.
- Sources are labelled per entry. "statute" is verbatim official
  text. "project-corpus" is a clause as quoted inside
  lean-canadian-law, Richardson's own corpus, including the Income
  Tax Act pension clause whose age gate sits inside one sub-item
  only. "constructed" is a canonical sentence written for one shape.
- A grounded entry passes only when three things hold: the faithful
  model is VERIFIED, its certificate verifies offline, and every
  listed mutation is REFUTED.
- A refusal entry passes only when grounding returns UNSUPPORTED.
  Near misses are included on purpose: a decimal threshold, a
  spelled-out number, a negation, an exception in a second sentence,
  a second number beside a G3 phrase, an unless clause from the
  project's own corpus.

## Run it

```bash
python benchmark/run_benchmark.py
```

Results land in RESULTS.md, regenerated on every run, with every
mismatch printed.
