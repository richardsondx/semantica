import { analyze, examples, property, resolve, lean } from "../web/engine.mjs";
import assert from "node:assert/strict";
for (const [i, [name, a, b]] of examples.slice(0, -1).entries()) {
  const m = analyze(a, b);
  assert.equal(m.diff.length, [1, 2, 1, 1, 0][i], name);
  assert.equal(analyze(b, a).diff.length, m.diff.length);
  assert.equal(analyze(a, a).diff.length, 0);
}
const reporting = analyze(examples[0][1], examples[0][2]);
assert.deepEqual(reporting.diff[0], {
  facts: { exempt: true, emergency: true },
  original: "supported",
  revised: "opposed",
  changed: true,
});
assert(property(reporting, "exempt", true, "opposed").witness);
assert(property(reporting, "emergency", true, "supported").theorem);
assert.equal(analyze(examples[3][2]).rows.at(-1).original, "conflict");
assert.equal(
  analyze("If not adult, must apply.").rows.at(-1).original,
  "unknown",
);
for (const bad of [
  "Must not pay.",
  "Pay if registered.",
  "If age >= -1, must pay.",
  "Must pay.\nMust register.",
  "If a or b, must pay.",
  "If a and a > 2, must pay.",
  "If a, must pay.\n<script>",
  "Must go unless excused.",
]) {
  assert.throws(() => analyze(bad));
}
for (const op of ["=", ">=", "<=", ">", "<"]) {
  const a = "If age " + op + " 18, must register.";
  const m = analyze(a, "If age >= 18, must register.");
  assert.equal(
    m.diff.length > 0,
    [...Array(32).keys()].some(
      (age) => resolve(m.a, { age }).status !== resolve(m.b, { age }).status,
    ),
  );
  assert(lean(m, { age: 18 }).includes("decide"));
}
console.log("Policy checks passed");
