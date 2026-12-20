# Semantica browser QA

## Regression rule 1 · First use with unfamiliar text

A check should preserve the full input, explain any limits before giving an answer and distinguish a hypothetical choice from an established fact. A rejected comparison should not offer to share a result. Keep local drafts available for editable work within the size limit.

Executable protection lives in [first-use.cjs](../web-tests/first-use.cjs). Run the local companion without AI, then run the suite in another terminal with Playwright and Chromium available. CHROME optionally overrides the browser executable. Each row uses a fresh browser context. The process exits nonzero on a failed check.

```sh
node tools/local-english.mjs
# In another terminal
node web-tests/first-use.cjs http://127.0.0.1:8742/ > results.json
```

[December 18 report](first-use.md) · [UX observations](ux-preferences.md)
