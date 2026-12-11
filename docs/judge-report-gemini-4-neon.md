VERDICT: FAIL

1. PASS — The README's opening tagline and `age > 18` vs `age ≥ 18` example communicate the purpose in under 30 seconds.
2. FAIL — The README omits how `certificate.json` is created by `check` (default file vs flag), the exact syntax for `--assume 'EXPR'`, and the output format of `interpret` and `--json`.
3. PASS — The README documents a single-command installation (`pip install .`), though `pyproject.toml` is not included in the audited code.
4. PASS — The README requires no API key for `demo`, and `kernel.py`, `certificate.py`, and `grounding.py` use only the Python standard library.
5. PASS — The README demonstrates `age > 18` for "at least 18", and `grounding.py` (`G1-at-least`) + `kernel.py` reproduce `REFUTED` with counterexample `{"age": 18}`.
6. PASS — `build_certificate` generates a self-contained JSON certificate with integrity hash for the corrected `age >= 18` formalization.
7. PASS — `verify_certificate` and `kernel.py` run deterministically using stdlib only with no network or LLM calls (though `AMBIGUOUS` certificate verification is broken; see Finding 2).
8. PASS — The README clearly separates scoped v0 guarantees from theoretical limits and long-term research objectives (specific overclaims within the guarantees are flagged below).
9. FAIL — `verify_certificate` breaks on `AMBIGUOUS` certificates and fails to re-verify grounding rules or `candidate_source`, `interpret_source` fails on leading whitespace and mangles G2 variable names, and `cli.py`/`sir.py` are absent from the audited code so the 7 CLI commands cannot be confirmed.
10. PASS — `check_equivalence` returns a boundary-adjacent counterexample via `_most_illustrative`, and `check_ambiguity` returns a disagreeing witness world.
11. PASS — The core `interpret` / `check` / `explain` / `verify` workflow uses plain text, model files, and certificates without requiring knowledge of internal architecture.
12. PASS — `README.md`, `docs/SCOPE.md`, and `docs/GUARANTEES.md` explicitly state the v0 fragment, trust model, theoretical limits, and unverified kernel status.

FINDINGS:

1. **Forged certificates bypass grounding rules and candidate parsing (Overclaiming: trust model, Theorem 1, Invariant 14, and "forged VERIFIED certificate" test claim).**
   - *What is wrong:* `verify_certificate` checks `certificate_id`, `source["sha256"]`, `evidence_spans`, and `check_equivalence(reference, candidate, ...)`, but never re-runs `interpret_source` / `grounding_rules` to verify that `cert["reference"]` and `cert["domain"]` follow from `source["text"]`, and never re-parses `cert["candidate_source"]` to confirm it matches `cert["candidate"]`. An untrusted model can pair `"A person must be at least 18 years old."` and `candidate_source: "age > 18"` with forged `reference: age > 18` and `candidate: age > 18`, keep a valid span `"at least 18"`, recompute `certificate_id`, and `verify_certificate` returns `(True, [])`. This directly violates the core guarantee that the kernel does not trust the certificate producer.
   - *Where:* `certificate.py` (`verify_certificate`); contradicted by `README.md` ("Trust model", "Guarantees"), `docs/GUARANTEES.md` (Theorem 1, Invariant 14), and `docs/SCOPE.md`.
   - *Smallest fix:* In `verify_certificate`, re-run `interpret_source(text)` and reject if its `expr`, `domain`, `rules_used`, or `spans` differ from the certificate, and re-parse `cert["candidate_source"]` to verify it produces `cert["candidate"]`.

2. **Offline verification rejects valid `AMBIGUOUS` certificates, and ambiguity is skipped when the candidate matches a competing interpretation (Overclaiming: Theorem 4, Invariant 12).**
   - *What is wrong:* `build_certificate` checks `check_ambiguity` only when `state == "VERIFIED" and extra_interpretations`, and never stores `extra_interpretations` in the certificate JSON. `verify_certificate` never calls `check_ambiguity`. Consequently: (a) every `AMBIGUOUS` certificate created by `build_certificate` fails `verify_certificate` with `stated result AMBIGUOUS does not follow: re-running the kernel gives VERIFIED`; (b) if `candidate` matches a competing admissible interpretation rather than `reference`, `check_equivalence` returns `REFUTED` and ambiguity is never detected; and (c) `check_ambiguity` does not check for undeclared variables in `extra_interpretations`.
   - *Where:* `certificate.py` (`build_certificate`, `verify_certificate`) and `kernel.py` (`check_ambiguity`); contradicted by `docs/GUARANTEES.md` (Theorem 4, Invariant 12) and `README.md` ("Uncertainty preservation").
   - *Smallest fix:* Store `extra_interpretations` in the certificate JSON, validate their variables against `domain`, and run `check_ambiguity` before settling on `VERIFIED` or `REFUTED` in both `build_certificate` and `verify_certificate`.

3. **Grounding rule G1 silently misinterprets negated, multi-clause, and exception-bearing sentences instead of returning `UNSUPPORTED` (Overclaiming: Invariants 2, 7, 8 and "unsupported-source honesty").**
   - *What is wrong:* `interpret_source` uses unanchored `re.search` to extract the first matching quantity (`hours` before `age`) and the first matching threshold phrase anywhere in the text. As a result, `"A person must not be at least 18 years old"` silently becomes `age >= 18`; `"at least 18 years old and at most 65 years old"` silently drops `at most 65`; `"at least 18 years old unless exempt"` silently drops the exception; `"Working hours: a person at least 18 years old"` binds `hours >= 18`; and modality (`may`, `must`, `must not`) is ignored rather than returning `UNSUPPORTED`. In addition, thresholds above hardcoded `AGE_MAX` (150) or `HOURS_MAX` (168) collapse to constant `False`/`True` on the domain, allowing distinct expressions (`hours >= 200` vs `hours > 200`) to certify as `VERIFIED`.
   - *Where:* `grounding.py` (`interpret_source`, `_QUANTITY_PATTERNS`, `_THRESHOLD_PATTERNS`); contradicted by `docs/GUARANTEES.md` (Invariants 2, 7, 8), `README.md` ("Guarantees", "Supported fragment"), and `grounding.py` docstring.
   - *Smallest fix:* Restrict G1 to match only affirmative single-clause patterns; raise `UnsupportedSource` if negation, modality outside the rule, conjunctions/exceptions (`and`, `or`, `unless`, `except`), multiple thresholds, multiple quantities, or thresholds outside `0..qmax` appear.

4. **`verify_certificate` fails to check counterexample admissibility/domain, `certification_level`, or malformed inputs (Overclaiming: Theorem 3 and Certification levels).**
   - *What is wrong:* (a) For `REFUTED` certificates, `verify_certificate` only checks `reference.evaluate(ce) != candidate.evaluate(ce)` and does not check that `ce` lies within `domain` or satisfies `assumptions`, allowing an out-of-domain or inadmissible counterexample to pass. (b) `verify_certificate` never verifies `certification_level`, `worlds_checked`, or `admissible_worlds`, so a forged re-hashed certificate can claim Level 5 arbitrarily. (c) `_level` assigns Level 1 ("Source grounded") to `INSUFFICIENT` (missing/fabricated spans) and `UNSUPPORTED` results, assigns Level 2 ("Structurally verified") to `REFUTED`, never assigns Level 3 ("Adversarially tested"), and awards Level 5 ("robust across admissible interpretations") for any non-empty `extra_interpretations` list. (d) Direct key indexing and `evaluate(ce)` raise unhandled exceptions on malformed certificates instead of returning `(False, problems)`.
   - *Where:* `certificate.py` (`verify_certificate`, `_level`); `docs/GUARANTEES.md` (Theorem 3); `README.md` ("Certification levels").
   - *Smallest fix:* Verify `ce` is in `domain` and satisfies all `assumptions`; recompute and compare `certification_level`, `worlds_checked`, and `admissible_worlds`; map `INSUFFICIENT`/`UNSUPPORTED`/`INCONSISTENT` to Level 0; and wrap certificate parsing/evaluation in `try/except` returning `(False, problems)`.

5. **Leading whitespace in source text causes valid groundings to be rejected as fabricated citations.**
   - *What is wrong:* `interpret_source` computes span offsets against `text = source_text.strip()`, whereas `build_certificate` validates those spans against the unstripped `source_text`. Any leading space or newline shifts offsets so `source_text[start:end] != claimed`, causing `check_equivalence` to return `INSUFFICIENT`.
   - *Where:* `grounding.py` (`interpret_source`) and `certificate.py` (`build_certificate`).
   - *Smallest fix:* Run regex matching directly on `source_text` without `.strip()` so recorded offsets match `source_text`.

6. **G2 accompaniment rule mangles multi-word accompanier names preceded by articles.**
   - *What is wrong:* In G2 parsing, `.replace(" ", "_")` runs before `re.sub(r"^(a|an|the)\s+", "", s)`. Because spaces have already become underscores, `\s+` never matches, so `"unless accompanied by a parent or a legal guardian"` produces variable `a_legal_guardian` instead of `legal_guardian`.
   - *Where:* `grounding.py` (`interpret_source`, G2 branch).
   - *Smallest fix:* Apply `re.sub(r"^(a|an|the)\s+", "", s)` before `.replace(" ", "_")`.

7. **Documentation overclaims quantifier checking and v0 invariant coverage.**
   - *What is wrong:* `README.md` ("Guarantees") claims "exceptions, thresholds and quantifiers are checked, and deleting one produces a counterexample", whereas G1/G2 have no quantifier parsing (`docs/GUARANTEES.md` Invariant 10 redefines quantifiers as the universal domain enumeration itself). `docs/GUARANTEES.md` claims all invariants except 11 and 13 are enforced in v0 with regression tests, which does not hold for Invariants 2, 7, 8, 10, 12, and 14 (see Findings 1–3). `README.md` also lists Level 3 ("Adversarially tested") and Level 5 ("all interpretations admitted by the declared evidence model") beyond what `_level` implements.
   - *Where:* `README.md` ("Guarantees", "Certification levels"); `docs/GUARANTEES.md` ("The 15 invariants").
   - *Smallest fix:* Remove the quantifier-deletion claim from `README.md`, align the certification-level definitions with `_level` (or mark unimplemented levels as roadmap), and accurately list open invariants in `docs/GUARANTEES.md`.

8. **README omits details required for one-shot AI agent usage.**
   - *What is wrong:* `README.md` runs `semantica check source.txt model.lean` followed by `semantica verify certificate.json` without stating whether `check` writes `certificate.json` by default or requires an output flag; gives `semantica check --assume 'EXPR'` in step 4 without positional arguments or expression syntax/operator rules; and omits the output format of `interpret` and `--json`.
   - *Where:* `README.md` ("Usage", "Instructions for AI agents").
   - *Smallest fix:* Document how `certificate.json` is written (default filename or flag), show one full `--assume` command with allowed operators, and briefly show the output shape of `interpret` and `--json`.

9. **CLI, SIR parser, packaging, and test suite are absent from the audit artifact.**
   - *What is wrong:* `cli.py`, `sir.py`, `pyproject.toml`, and `tests/` were not provided, so the 7 CLI commands, exit codes, Lean/SIR parsing, single-command installation, and the 21 reported tests cannot be independently verified beyond what is inspectable in `kernel.py`, `certificate.py`, and `grounding.py`.
   - *Where:* Audit package scope (`cli.py`, `sir.py`, `pyproject.toml`, `tests/`).
   - *Smallest fix:* Include those files in the next audit pass and add regression tests for Findings 1–6 (forged `reference`/`candidate_source`, `AMBIGUOUS` certificate round-trip verification, leading whitespace, negated/multi-clause G1 rejection, G2 article stripping, and inadmissible counterexample rejection).
