import { discover, exportProof, factsFor, samples } from "../web/ambiguity.mjs";
import assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
const tests = [];
function add(text, expected) {
  const m = discover(text);
  if (typeof expected === "number") assert.equal(m.diff.length, expected, text);
  tests.push(exportProof(m, factsFor(m)));
  return m;
}
for (const [, s] of Object.values(samples)) add(s);
const ox = discover(samples.oxford[1]);
assert.deepEqual(ox.evaluate(ox.initial), [false, true]);
assert.deepEqual(ox.evaluate({ ...ox.initial, "packing for shipment": true }), [
  true,
  true,
]);
assert.deepEqual(
  ox.evaluate({
    ...ox.initial,
    "packing for distribution": true,
    "distributing goods": false,
  }),
  [true, false],
);
assert.equal(
  discover("Packaging for storage, or delivery.").fields[2],
  "delivery as a separate activity",
);
add("Aged or trained and insured.", 2);
add("active and valid or active", 0);
add("not approved or urgent", 2);
add("authorized and screened unless blocked", 0);
add("authorized or screened unless blocked", 2);
add("certified installers and electricians", 2);
add("Every auditor reviewed an invoice.", 2);
add("Aged or aged and aged", 0);
for (const text of [
  "ordinary legal prose",
  "If A, then B",
  "x and y or z. Unless unsafe.",
  "A or B or C",
  "not active",
  "A and B or not",
  "<script>",
  "a".repeat(801),
  samples.rogers[1].replace("five", "five (4)"),
])
  assert.throws(() => discover(text), text);
const timing = discover(samples.rogers[1]);
assert.throws(() => factsFor(timing, { notice: 0, end: -1, written: true }));
for (const [notice, end, written, a, b] of [
  [0, 11, true, false, false],
  [0, 12, true, true, false],
  [47, 59, true, true, false],
  [48, 60, true, true, true],
  [49, 60, true, false, false],
  [49, 61, true, true, false],
  [108, 120, true, true, true],
  [48, 60, false, false, false],
  [61, 60, true, false, false],
]) {
  const f = { notice, end, written };
  assert.deepEqual(timing.evaluate(f), [a, b]);
  tests.push(exportProof(timing, f));
}
for (const [first, renew, lead] of [
  [1, 1, 1],
  [12, 1, 12],
  [3, 7, 12],
  [24, 12, 6],
  [60, 60, 12],
]) {
  const m = add(
    `This agreement continues for ${first} months, and thereafter for successive ${renew} month terms, unless terminated by ${lead} months prior written notice.`,
  );
  const boundaries = new Set();
  for (let t = first; t <= 180; t += renew) boundaries.add(t);
  for (let end = 0; end <= 180; end++)
    for (let notice = 0; notice <= end + 1; notice++) {
      const ok = end - notice >= lead;
      assert.deepEqual(m.evaluate({ end, notice, written: true }), [
        ok,
        ok && boundaries.has(end),
      ]);
    }
}
if (process.argv[2])
  writeFileSync(
    process.argv[2],
    "import Std\n" +
      tests
        .map(
          (s, i) =>
            "namespace Pair" +
            i +
            "\n" +
            s.slice("import Std".length) +
            "\nend Pair" +
            i +
            "\n",
        )
        .join(""),
  );
console.log(tests.length + " ambiguity exports");
