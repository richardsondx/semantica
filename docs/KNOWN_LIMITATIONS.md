# Known limitations

This document lists the limits that are established by
evidence at commit f5065ddb8199f2e3713e6c7d0bbec742d58ad72e.
Each item names the evidence. docs/RESEARCH_REGISTER.md
entry 1 holds the reproduction runs behind several items.

## Verification core

- A Lean model of the kernel decision procedure carries
  proved soundness theorems for its integer fragment
  (lean/SemanticaKernel.lean, register entry G2.4a). The
  Python kernel's fidelity to that model has no
  machine-checked proof. Testing carries it. Register
  entry G2.4b. Exact rational terms sit outside the model.
- The bridge proof statement generator is trusted. Lean
  proves the statement it receives. A weaker generated
  statement would yield a valid proof of a weaker claim.
- The SIR to Lean value mapping is trusted and tested. A
  proved correspondence inside Lean is future work.
- The strengthened bridge accepts standalone Lean modules
  only. Sibling project imports receive a conservative
  refusal. Register entry G2.2.
- Division and modulo on the bridge path are unsupported.
  They return UNSUPPORTED.
- The fragment has no quantifier syntax. The universal claim
  in a certificate is the check over the declared domain on
  the kernel path, and the Lean proof on the bridge path.
  docs/GUARANTEES.md invariant 10 records the gap.

## Interpretations and dependencies

- The scope guard in semantica/priority.py flags a
  conservative marker list. It cannot detect every
  cross-reference. Twenty of the 53 passing climb models
  trigger it, and the true count of dependency-carrying
  models can be higher.
- Interpretation bundles carry a versioned dependency
  graph with cycle detection and a per-target status
  (semantica/dependencies.py). The graph runs over the
  dependencies a bundle declares. A dependency whose
  target text the bundle lacks stays unresolved, and an
  unresolved material dependency caps the bundle at the
  local-condition scope. The certificate path has no such
  graph; the scope guard above is still its only
  dependency discipline.
- Certificates carry no validity window. Amendment
  versioning is unmodelled. A bundle carries its own
  effective date and authority window; certificates gain
  neither from it.
- Authority is modelled only inside declared bundles and
  graphs. Outside them, a certificate says nothing about
  precedent.
- Sensitivity analysis (semantica/sensitivity.py) runs
  over declared material only: a bundle's declared
  readings, premises, canons, authority graph, domain
  and dates. The canon sweep needs a declared statutory
  context, which the repository carries for the Rizzo
  and Bell ExpressVu bundles only. Temporal sensitivity
  needs declared dates; three of the five worked bundles
  declare none and report not applicable. Premise
  operations test one premise at a time; joint necessity
  and minimal sufficient premise sets are unbuilt. No
  worked bundle declares an alternative definition,
  modality reading or scope reading, so those variant
  dimensions produce no variants on current material.

## Benchmarks and evaluation

- Validation and holdout evaluation stand at 0 of 20 and
  0 of 60. No blind result exists. Register entry G5.3.
  Prompt 4 built the review machinery, the completion
  queue, the freeze record and the scoring harness
  (semantica/review.py, benchmark_sclb/completion_queue.py,
  benchmark_sclb/corpus.py, benchmark_sclb/scoring.py). The
  blocker is now only the panel: no reviewer has been
  recruited, and the machinery holds empty slots. The
  status report is benchmark_sclb/GROUND_TRUTH.md.
- The completion queue derives each topic state from
  repository facts. A topic whose source material sits
  outside the repository stays unpopulated in the queue
  until the material is recorded here with its citation
  and hash.
- benchmark100 is a development corpus, and the phrase maps
  were developed on it. Its numbers carry no estimate for
  unseen legislation.
- The LLM pilot covers six cases. It cannot support a
  superiority claim for any arm. Effort, cost and human
  review time went unmeasured in it.
- Prompt 5 froze a split of the benchmark100 corpus
  (generalization/splits_manifest.json) and ran the dev
  partition only. The pipeline was developed against the
  whole corpus before the partition existed, so the dev
  numbers are development numbers. They estimate nothing
  about unseen legislation. docs/GENERALIZATION.md.
- A per-case verdict carries no scope limit. On a
  provision the climb record flags with an unresolved
  dependency, the full pipeline issues a verified claim
  for the local model, and the verdict itself does not
  say the claim is local. The corpus-level climb report
  names the flagged ids. Prompt 5 recorded each dev case
  as a dependency gap in generalization/
  error_analysis.json. Closed on 2026-12-13: the climb
  record now states its scope and names the unresolved
  dependency, and the rerun dependency honesty measure
  for the full pipeline reads 8 of 8. The addendum in
  docs/GENERALIZATION.md records the fix. The Prompt 5
  record above stands as the state before the fix.
- The kernel-only arm of the Prompt 5 study
  (semantica_alone) builds its finite domains from stated
  probe values for variables inside arithmetic
  expressions. Its discrimination numbers hold under
  that convention, which its code states.
- The climb report generator prints counterexample
  dictionaries in varying key order. Regenerating
  benchmark100/CLIMB.md can change bytes while results stay
  identical.

## Environment and tooling

- Test collection depends on optional dependencies. The
  README count of 335 matches collection with z3-solver and
  Hypothesis installed. A default environment collects
  fewer and the readme sync test fails there.
- One suite test needs cvc5. It skipped on the assessing
  machine, so the suite result there is 334 passed and 1
  skipped of 335 collected.
- The climb runner needs z3-solver. It stops with an
  SMTUnavailable error in a default environment.
- Lean bridge tests need elan on PATH. Without it they fail
  with a missing lake executable.

## Repository state

- The LawLib package layout at lean/LawLib/LawLib/ lives on
  the parallel PR #1 branch, steward/lawlib-contributor-
  architecture at 242ee38. This tree keeps the LawLib
  modules at the top level of lean/LawLib/. Work that needs
  the package layout waits on that branch merging.
