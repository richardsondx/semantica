### Pass-2 Findings Disposition (Findings 1–9)

1. **Finding 1 (forged reference / unparsed `candidate_source`) — FIXED.** `verify_certificate` (`semantica/certificate.py`) now re-runs `interpret_source(text)` and compares `reference`, `domain`, `grounding_rules` IDs, and `evidence_spans`, and re-parses `candidate_source` via `_parse_candidate_source` to verify `candidate`. *(A residual metadata-pinning gap is flagged below under new findings.)*
2. **Finding 2 (`AMBIGUOUS` round-trip, ambiguity precedence, undeclared vars in competing interpretations) — FIXED.** `build_certificate` and `verify_certificate` now share `_decide`, which runs `check_ambiguity([reference, *extras], domain, assumptions)` whenever `extras` is non-empty and `check_equivalence` returns `VERIFIED` or `REFUTED`; `check_ambiguity` (`semantica/kernel.py`) now rejects undeclared variables in competing interpretations as `UNSUPPORTED`.
3. **Finding 3 (G1 silent misreadings of negated, multi-clause, exception-bearing, multi-quantity, and out-of-range sources) — PARTIALLY FIXED.** `semantica/grounding.py` now rejects multiple quantities, multiple threshold phrases, thresholds above `AGE_MAX`/`HOURS_MAX`, and a keyword list (`_G1_BLOCKERS`). However, because G1 still relies on substring `re.search` + a small blocklist rather than full-clause grounding, it still silently misreads unblocked negations and extra non-threshold clauses (detailed below).
4. **Finding 4 (counterexample domain/admissibility, `certification_level`, world counts, malformed-cert crash, `_level` over-assignment) — FIXED.** `verify_certificate` now validates `_in_domain(ce, domain)`, assumption admissibility, exact match with `_decide`'s counterexample, `worlds_checked`/`admissible_worlds`, and `certification_level`, and catches malformed-certificate exceptions; `_level` now returns `0` for `UNSUPPORTED`/`INSUFFICIENT`/`INCONSISTENT`, `2` for `REFUTED`/`AMBIGUOUS`, and `4`/`5` for `VERIFIED`. *(A separate CLI-layer crash in `cmd_verify --json` is flagged below.)*
5. **Finding 5 (leading whitespace broke evidence spans) — FIXED.** `interpret_source` (`semantica/grounding.py`) no longer strips `source_text`, so span offsets index the exact certificate text (`test_leading_whitespace_source`).
6. **Finding 6 (G2 mangled multi-word accompaniers with articles) — FIXED.** `interpret_source` now strips leading `^(a|an|the)\s+` from each split accompanier before replacing spaces with `_` (`test_g2_article_and_multiword_names`).
7. **Finding 7 (docs overclaimed quantifiers, invariant coverage, and levels 3 and 5) — PARTIALLY FIXED.** `README.md` and `docs/GUARANTEES.md` now accurately mark quantifiers (invariant 10) as an open gap, explicitly scope levels 0–5 (including noting the kernel never asserts levels 1 or 3), and partition the 15 invariants into enforced / partially enforced / open gaps. However, the new invariant-coverage claim in `docs/GUARANTEES.md` for invariants 2 & 7 introduces a new overclaim (see below).
8. **Finding 8 (README omissions on `certificate.json`, `--assume` syntax, `interpret`/`--json`) — FIXED.** `README.md` now documents that `check` writes `certificate.json` by default (`--output PATH`, `--json`), documents the `--assume` expression syntax, and describes `interpret`'s `.sir.json` payload and `--json` behavior. *(Minor nit: `README.md` says `interpret` prints "a one-line summary", whereas `cmd_interpret` prints three lines.)*
9. **Finding 9 (missing `cli.py`, `sir.py`, `pyproject.toml`, and tests) — FIXED.** All four are present in the audit packet. Test count verified directly from the files: `tests/test_kernel.py` (17) + `tests/test_cli.py` (4) + `tests/test_judge_findings.py` (9 single tests + 1 test parametrized over 6 inputs = 15) = **36 tests**, matching the build claim.

---

### Re-Score of Pass-1 Failing Criteria (Criteria 2 and 9)

* **Criterion 2 (Soundness of Verification & Grounding):** Upgraded from **FAIL → PASS WITH FINDINGS**. The pass-1 certificate forgery bypass, `AMBIGUOUS` round-trip failure, counterexample validation gaps, and malformed-certificate crash in `verify_certificate` are closed; the finite-domain kernel (`kernel.py`, `sir.py`, `_decide`) is sound over its declared inputs. It cannot receive an unconditional PASS because G1's blocklist still permits silent negation/multi-clause misreadings, `verify_certificate` does not pin `scope`/`method`/`grounding_rules.*.trusted_premise`, Level 5 is trivially gameable, and `cli.py:cmd_challenge` ignores domain and assumptions.
* **Criterion 9 (Audit Completeness, Packaging, & Test Suite):** Upgraded from **FAIL → PASS**. The full codebase (`cli.py`, `sir.py`, `pyproject.toml`) and all 36 tests are included, internally consistent, and cleanly structured; no test asserts behavior absent from the implementation.

---

### New Overclaims, Soundness Holes, and Code Defects

1. **G1 blocker bypasses & G2 partial reads (`semantica/grounding.py`) — and new overclaim in `docs/GUARANTEES.md`:**
   * `_G1_BLOCKERS` only catches a small fixed list of negation/exception words. G1 still **inverts or truncates** ordinary rules into `VERIFIED` certificates:
     * Unblocked negations: `"No employee shall work more than 44 hours."` → grounded as `hours > 44`; `"A person does not have to work at least 40 hours."` → `hours >= 40`; `"Nobody under 18 years old shall enter."` → `age < 18`; `"A person cannot be under 18 years old."` → `age < 18`.
     * Extra non-threshold clauses / conditions: `"A person must be at least 18 years old and a citizen."` → `age >= 18` (silently drops `and a citizen`); `"If a resident, a person must be at least 18 years old."` → `age >= 18`; `"A person must be at least 18 years old, provided that they hold a license."` → `age >= 18`; `"A person must be at least 18 years old or married."` → `age >= 18`.
     * Missing word boundaries and decimal truncation in `_THRESHOLD_PATTERNS`: `r"over (\d+)"` matches inside `"cover 18"`; `r"at least (\d+)"` reads `"at least 18.5 years old"` as `age >= 18`; no binding check ties the threshold to the quantity (`"An employee of age must earn at least 18 dollars."` → `age >= 18`).
     * G2 (`re.search`) silently ignores additional sentences outside the match, turns comma-separated conjuncts (e.g. `", and wearing shoes"`) into disjunctive exceptions (`and_wearing_shoes`), and mishandles Oxford commas (`"a parent, or a guardian"` → `or_a_guardian`).
   * **New overclaim:** `docs/GUARANTEES.md` claims for invariants 2 and 7 that *"a source whose clauses fall outside the fragment is refused, so an omission inside the fragment is always caught and an omission outside it is never silently read as a partial meaning."* That is false for the cases above.

2. **Re-grounding comparison in `verify_certificate` leaves descriptive trust claims unpinned (`semantica/certificate.py`):**
   * Line 158 checks only `[g["id"] for g in cert["grounding_rules"]] != grounded.rules_used`. It does **not** check `g["description"]` or `g["trusted_premise"]` against `RULES[id]`, nor does it check `cert["scope"] == SCOPE`, `cert["method"]`, or that `counterexample is None` when `state not in ("REFUTED", "AMBIGUOUS")`.
   * An attacker can rewrite `scope` to `"Establishes absolute legislative intent"` and blank out `trusted_premise`, recompute `certificate_id`, and `verify_certificate` will return `(True, [])`.

3. **Level 5 is logically vacuous / trivially mintable (`_decide` + `_level` in `semantica/certificate.py`):**
   * Because `_decide` converts any disagreement between `reference` and any `e ∈ extras` into `AMBIGUOUS` (level 2), `VERIFIED` with non-empty `extras` (level 5) is **only** reachable when every supplied competing interpretation is extensionally identical to `reference` over all admissible worlds.
   * Passing `--competing model.lean` (literally duplicating `reference`/`candidate` in `extra_interpretations`) upgrades any Level 4 certificate to Level 5 ("Robust interpretation") and passes `verify_certificate`. (Also, unlike `candidate_source`, `extra_interpretations` carry no source text to re-parse.)

4. **Shared `_decide` procedure (`semantica/certificate.py`) — minor inconsistency:**
   * `_decide` itself is sound and consistent across issuance and verification. One minor quirk: if `candidate` is valid (`VERIFIED`/`REFUTED`) while an `extra_interpretation` uses an undeclared variable, `_decide` returns `UNSUPPORTED` with non-zero `worlds_checked`/`admissible_worlds` copied from `check_equivalence`, whereas an undeclared variable in `candidate` returns `UNSUPPORTED` with `0/0`.

5. **CLI soundness & crash defects newly visible in `semantica/cli.py`:**
   * `cmd_challenge --counterexample` evaluates `reference` and `candidate` directly without checking `_in_domain(world, domain)` or `cert["assumptions"]`. Against a certificate `VERIFIED` under `--assume 'age ≥ 20'` (e.g. `age ≥ 18` vs `age > 18`), `semantica challenge cert.json --counterexample '{"age": 18}'` falsely reports `CHALLENGE VALID` (exit 0), as does an out-of-domain world like `{"age": 999}`.
   * `cmd_challenge --model` invokes `check_equivalence` without passing `cert["assumptions"]`.
   * `cmd_verify --json` accesses `cert["result"]["state"]` unconditionally after `verify_certificate` returns `(False, problems)`, crashing with `KeyError` on malformed certificates (re-introducing Finding 4c at the CLI layer).
   * `cmd_check` parses `--assume` and `--competing` outside `try/except`, crashing with a traceback on syntax errors instead of exiting 2.
   * `cmd_check` and `cmd_verify` both `.strip()` source files on read; a certificate produced via Python API on raw text with leading/trailing whitespace will fail `semantica verify --source`.

6. **Test audit & minor hygiene:**
   * **No test asserts something the code does not do**—all 36 tests match the implementation.
   * **Coverage gaps in the regression suite:** no test covers undeclared variables in `extra_interpretations`, inadmissible (in-domain, assumption-violating) counterexamples, forged `worlds_checked`/`admissible_worlds`, `_level` returning `0` on `INCONSISTENT`/`UNSUPPORTED`, or `cmd_verify --json` on a malformed certificate.
   * `semantica/parser.py` docstring still references nonexistent `kernel.load_candidate`.

---

### VERDICT

**PASS WITH FINDINGS**

The critical pass-1 kernel and certificate verification holes (forged references/candidates, broken `AMBIGUOUS` verification, unvalidated counterexamples/levels, missing audit files) are genuinely fixed and backed by 36 accurate tests. Before claiming an unconditional PASS, close the remaining findings: tighten G1/G2 grounding (or retract the overclaim on invariants 2 & 7 in `docs/GUARANTEES.md`), pin `scope`/`method`/`grounding_rules` metadata in `verify_certificate`, reconsider Level 5's duplicate-reference vacuity, and fix `cmd_challenge` (domain/assumptions) and `cmd_verify --json` (malformed cert crash) in `cli.py`.
