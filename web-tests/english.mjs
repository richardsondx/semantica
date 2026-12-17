import assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import {
  interpret,
  conflictExample,
  inspectRules,
  evaluateRules,
  starters,
  englishProof,
  reviewedFacts,
} from "../web/english.mjs";
import { server } from "../tools/local-english.mjs";
const examples = [
  ...starters.map(([, s]) => s),
  "If you live in Ontario, you can eat chocolate.",
  "You may eat chocolate if you live in Ontario.",
  "You can eat chocolate only if you live in Ontario.",
  "You can eat chocolate if and only if you live in Ontario.",
  "If you are 18 then you must register.",
  "Anyone may apply unless registration has closed.",
  "Employees need not pay if they have a pass.",
  "If approval is missing, you must not enter.",
  "You do not have to pay if authorized.",
  "This is likely.",
];
assert.equal(interpret(conflictExample), undefined);
assert.equal(inspectRules(conflictExample).action, "enter");
assert.equal(
  inspectRules("If you pay, you can leave. If late, they cannot.").action,
  undefined,
);
assert.equal(interpret(conflictExample + "\nUnrelated"), undefined);
const complete = conflictExample.replace("cannot.", "cannot enter.");
const group = interpret(complete);
assert.deepEqual(evaluateRules(group, group.initial), {
  decisions: ["Permitted", "Forbidden"],
  conflict: true,
});
for (const age of [18, 19])
  for (const fact0 of [true, false]) {
    const result = evaluateRules(group, { age, fact0 });
    assert.equal(result.conflict, age === 18 && fact0);
    assert.deepEqual(result.decisions, [
      fact0 ? "Permitted" : "Unspecified",
      age === 18 ? "Forbidden" : "Unspecified",
    ]);
  }
assert.throws(() => reviewedFacts(group, { age: -1, fact0: true }));
examples.push(
  complete,
  "If you are under 21, you cannot enter. If you are at least 18, you may enter.",
  "If late, you must pay. If late, you need not pay.",
);
const parsed = examples.map(interpret);
for (const [i, m] of parsed.entries()) {
  assert(m, examples[i]);
  assert.deepEqual(reviewedFacts(m, m.initial), m.initial);
}
assert.deepEqual(parsed[0].outcomes, ["Unspecified", "Permitted"]);
assert.deepEqual(parsed[0].alternative, ["Forbidden", "Permitted"]);
for (const i of [4, 5])
  assert.deepEqual(parsed[i].outcomes, parsed[0].outcomes);
assert.deepEqual(parsed[6].outcomes, ["Forbidden", "Unspecified"]);
assert.deepEqual(parsed[7].outcomes, ["Forbidden", "Permitted"]);
assert.deepEqual(parsed[2].outcomes, ["Forbidden", "Unspecified"]);
for (const text of [
  "Nobody can eat if hungry",
  "You can swim if registered and insured",
  "If exempt, you cannot file unless requested.",
  "If exempt, you must not never file.",
  "If paid, <script> can register.",
  "If you live in Ontario, you may eat. You may not swim.",
])
  assert(!interpret(text), text);
assert.throws(() => reviewedFacts(parsed[0], { holds: "false" }));
if (process.argv[2])
  writeFileSync(
    process.argv[2],
    "import Std\n" +
      [...parsed, { ...group, initial: { age: 19, fact0: true } }]
        .map(
          (m, i) =>
            "namespace English" +
            i +
            "\n" +
            englishProof(m, m.initial).slice(10) +
            "\nend English" +
            i +
            "\n",
        )
        .join(""),
  );
let calls = 0;
const key = "test-fixture-token";
const app = server(key, async (url, config) => {
  calls++;
  assert.equal(url, "https://api.openai.com/v1/responses");
  const body = JSON.parse(config.body);
  assert.equal(body.store, false);
  assert.equal(body.input, examples[0]);
  assert.equal(config.headers.Authorization, "Bearer " + key);
  if (calls === 2) return { ok: false, status: 401 };
  if (calls === 3)
    return { ok: true, json: async () => ({ status: "incomplete" }) };
  return {
    ok: true,
    json: async () => ({
      status: "completed",
      output: [
        {
          content: [
            {
              type: "output_text",
              text: JSON.stringify({
                note: "Check permission.",
                proposals: [examples[0], "<script>"],
              }),
            },
          ],
        },
      ],
    }),
  };
});
await new Promise((r) => app.listen(0, "127.0.0.1", r));
try {
  const base = "http://127.0.0.1:" + app.address().port;
  const call = (origin) =>
    fetch(base + "/api/interpret", {
      method: "POST",
      headers: {
        origin,
        "content-type": "application/json",
        "x-semantica": "interpret",
      },
      body: JSON.stringify({ raw: examples[0] }),
    });
  assert.equal((await call("https://example.org")).status, 403);
  assert.equal(calls, 0);
  const result = await (await call(base)).json();
  assert.deepEqual(result.proposals, [examples[0]]);
  assert(!JSON.stringify(result).includes(key));
  assert.equal((await call(base)).status, 502);
  assert.equal((await call(base)).status, 502);
  assert.equal(calls, 3);
  console.log("Passed " + parsed.length + " models and local API tests");
} finally {
  app.close();
}
