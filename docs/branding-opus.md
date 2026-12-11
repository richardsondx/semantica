# Semantica: GitHub Branding Spec

## 1. THE MARK

**Primary: the double turnstile ⊨**

The symbol is a vertical bar with two horizontal bars extending right from its middle. In logic, ⊢ means "provable" (syntax). ⊨ means "is a model of" or "is true under interpretation" (semantics). Lean checks ⊢. Semantica checks that a formal statement holds the meaning of its source, which is the ⊨ side. Anyone with a logic background will read it correctly. Nobody else needs to.

**Large version (64 grid, used at 32px and up):**

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <path d="M18 12V52M18 26H46M18 38H46"
        stroke="#111111" stroke-width="6"
        stroke-linecap="square" fill="none"/>
</svg>
```

- With square caps, the ink spans x 15 to 49 and y 9 to 55. It is optically centered on 32,32.
- The bar length (28) is less than the stem height (40). This keeps it reading as ⊨ and not as "F" or "E".

**16px version (pixel-snapped, separate file for favicon and small avatar):**

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">
  <path fill="#111111" d="M4 2h2v12H4zM6 5h6v2H6zM6 9h6v2H6z"/>
</svg>
```

- 2px strokes on whole pixels, with a 2px gap between the bars.
- There are no anti-aliased edges at 16px.

**Rules:**
- Carbon on Paper, or Paper on Carbon. Nothing else.
- Verified green is never used in the mark. Green appears only in CLI output and certificate reports when a verification passes.
- No container shape, no circle, no rounded square. The GitHub avatar is the 64 version on a Paper square with 25% padding.

**Fallback: semantic brackets ⟦ ⟧**

In denotational semantics, ⟦s⟧ is "the meaning of s". The fallback is two square brackets facing each other. Each bracket has a doubled vertical stroke and an empty center.

- 64 grid: left bracket outer stem at x 14, inner stem at x 22, height y 12 to 52, serifs 10 wide. The right bracket mirrors it.
- Use it if ⊨ tests poorly with non-logicians or collides with an existing mark.
- It is weaker at 16px because there are four verticals in 16 pixels, so ⊨ is preferred.

## 2. WORDMARK AND HEADER

**Wordmark:**
- Text: `semantica`, all lowercase.
- Typeface: IBM Plex Mono Medium (500). It is OFL licensed and reads as technical, not startup. Inter is everywhere in AI branding, so avoid it.
- Tracking: 0. Monospace already sets the rhythm.
- **Lockup:** the mark sits to the left of the wordmark.
  - The mark's bottom edge sits on the text baseline.
  - The mark's height is 1.4x the x-height.
  - The gap between mark and wordmark is one character width (0.6em).
- Alignment: left. A left-aligned header reads like a paper or a manual. Centered headers read like landing pages.

**Delivery:** GitHub cannot load web fonts, so the lockup must be an SVG with text converted to outlines.
- Ship two files with transparent backgrounds:
  - `docs/brand/lockup-light.svg`: Carbon ink.
  - `docs/brand/lockup-dark.svg`: Paper ink.
- Do not hardcode a #111111 background. GitHub dark mode is #0d1117 and the mismatch will show.

**Header block, in this order:**
1. Lockup.
2. Tagline, as plain text.
3. Badge row.
4. One plain description sentence.

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lockup-dark.svg">
  <img alt="semantica" src="docs/brand/lockup-light.svg" height="44">
</picture>

**Verify what you mean.**

[![ci](https://github.com/richardsondx/semantica/actions/workflows/ci.yml/badge.svg)](https://github.com/richardsondx/semantica/actions/workflows/ci.yml)
[![certificates](https://github.com/richardsondx/semantica/actions/workflows/verify-certificates.yml/badge.svg)](https://github.com/richardsondx/semantica/actions/workflows/verify-certificates.yml)
[![license](https://img.shields.io/github/license/richardsondx/semantica?color=111111&labelColor=111111)](LICENSE)
[![release](https://img.shields.io/github/v/release/richardsondx/semantica?color=111111&labelColor=111111)](https://github.com/richardsondx/semantica/releases)
[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/richardsondx/semantica/badge)](https://securityscorecards.dev/viewer/?uri=github.com/richardsondx/semantica)

Semantica checks whether a formal statement faithfully represents its source text.
Lean verifies reasoning. Semantica verifies the translation into it.
```

## 3. BADGES

The order matters: the strongest evidence comes first.

| # | Label | What it proves | Type |
|---|---|---|---|
| 1 | ci | Lint, type check, all tests, and the falsification suite pass on the default branch. | Dynamic. Native GitHub workflow badge. |
| 2 | certificates | Demo certificates were generated and then verified with no network and no model. | Dynamic. Native GitHub workflow badge. |
| 3 | license | The actual license in LICENSE, read by shields from the GitHub API. | Static fact, via shields.io. |
| 4 | release | The latest tagged release. Add this only after the first tag exists. | Dynamic, from the GitHub API, via shields.io. |
| 5 | OpenSSF Scorecard | A third party score of supply chain hygiene. Add this only after the score is respectable (aim for 7 or higher). | Dynamic, from the scorecard workflow. |

**Badges to leave out:**
- **A static "tests: 59" badge.** It goes stale on the next commit, and a stale number is worse than none. The count belongs in the README section, tied to a commit.
- **"audited", "verified", or "passing" static badges.** These look earned but prove nothing.
- **Coverage.** Add it only if you wire up a real coverage upload and the number is good.
- **Stars, downloads, Discord, Twitter.**

Use native GitHub badges for workflows. Reviewers trust them more than shields wrappers, and their pass color is the only green in the header. That fits the rule: green means something passed.

## 4. GITHUB ACTIONS

**Global rules for every workflow:**
- Pin actions by commit SHA, not tag.
- Set top level `permissions: contents: read`.
- Grant more permissions per job only when needed.
- Use no secrets in any workflow that runs on p
## 4. GITHUB ACTIONS (continued)

All workflows: actions pinned by full commit SHA with a version comment.
Top-level `permissions: contents: read`. Jobs raise permissions only where needed.
No secrets on any workflow triggered by `pull_request`.

| File | Trigger | Runs |
|---|---|---|
| `ci.yml` | push to main, pull_request | Install from lockfile, run all tests, fail on any skip that is not marked expected |
| `certificates.yml` | push to main, pull_request, weekly schedule | Run the demo, write certificates, then verify every certificate with network disabled |
| `lint.yml` | pull_request | Formatter check, linter, type check |
| `codeql.yml` | push to main, pull_request, weekly schedule | CodeQL static analysis. Job sets `security-events: write` |
| `dependency-review.yml` | pull_request | Blocks new dependencies with known vulnerabilities or incompatible licenses |
| `scorecard.yml` | push to main, weekly schedule | OpenSSF Scorecard, results published to the Security tab |
| `release.yml` | tag `v*` only | Build, generate checksums and provenance, attach to the GitHub release. Only workflow with write access |

`certificates.yml` detail:
- Step 1: run the demo end to end.
- Step 2: run the verifier in a step with no network access.
- Step 3: upload certificates as an artifact.
- Step 4: fail if any certificate fails or is missing.

Why it earns trust: anyone can download the artifact and rerun the verifier on their own machine without trusting us.

## 5. SOCIAL PREVIEW (1280x640)

Canvas
- Background: Carbon #111111, full bleed.
- Safe margin: 80px on all sides. Keep all text inside it.

Left block (vertically centered, x = 80)
- Double turnstile mark ⊨ in Paper #F5F5F5, 200px tall.

Right block (x = 360, vertically centered, left aligned)
- Line 1: `Semantica`, Paper #F5F5F5, 96px, bold.
- Line 2: `Semantic verification with checkable certificates`, Paper #F5F5F5 at 70% opacity, 36px.
- 48px gap.
- Line 3: `✓ certificate verified offline`, 32px, monospace. The ✓ is green #16A34A. The text is Paper #F5F5F5.

Bottom left (y = 560)
- `github.com/<org>/semantica`, Paper #F5F5F5 at 50% opacity, 24px, monospace.

Rules
- Green appears only on the ✓.
- No test counts or version numbers. They go stale.
- Same typeface as the README wordmark.
- Export PNG, under 1 MB.

## 6. REPO SURFACE

About description:

> Checks whether text follows from its sources and emits certificates you can verify offline. Built for legal provisions and AI output evaluation. Lean verification of the kernel is in progress.

Topics (15):
```
semantic-verification
formal-verification
formal-methods
lean4
theorem-proving
proof-certificates
legal-nlp
legal-reasoning
computational-law
ai-evaluation
llm-evaluation
hallucination-detection
ai-safety
logic
nlp
```

Trust files, ranked by impact on a reviewer:
1. `LICENSE`: missing license means many labs cannot use the code at all.
2. `README.md` Verification status section: the first thing a reviewer reads.
3. `docs/audits/`: both audit reports, unedited.
4. `SECURITY.md`: how to report a vulnerability, response time, supported versions.
5. `CITATION.cff`: lets researchers cite the repo correctly.
6. `CHANGELOG.md`: shows what changed and when.
7. `CONTRIBUTING.md`: how to run tests, how to propose changes.
8. `CODE_OF_CONDUCT.md`: expected for outside contributors.

## 7. WHAT TO AVOID

1. Badges that claim more than CI checks. No "verified" or "proven" badge while the kernel is not verified in Lean.
2. Benchmark numbers without the script, data, and commit that produced them.
3. Publishing only the passing audit. Hiding the FAIL report looks worse than the FAIL itself.
4. Unpinned dependencies or install steps like `curl | bash`.
5. Marketing words in technical places: "guarantees truth", "eliminates hallucinations", "state of the art".

## 8. VERIFICATION STATUS README SECTION

```markdown
## Verification status

- 59 automated tests pass on every commit to main.
- The tests include a falsification campaign: deleted exceptions, forged certificates, fabricated citations, and contradictory premises.
- Two independent audits by Gemini 4 Neon. The first result was FAIL. The second was PASS WITH FINDINGS. Both reports are in docs/.
- Every code finding from the audits was fixed and has a regression test.
- Certificates from the demo are verified offline in CI on every commit.
- Not yet done: the kernel is not verified in Lean, and the 100-provision benchmark has not been run.
```
