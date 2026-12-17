import {
  clausePath,
  presetState,
  encode,
  decode,
  drafts,
  saveDraft,
} from "../web/links.mjs";
import { samples } from "../web/ambiguity.mjs";
import assert from "node:assert/strict";
for (const k of Object.keys(samples)) {
  const s = presetState("case/" + k);
  assert.deepEqual(presetState(clausePath(s)), s);
  for (const name of Object.keys(s.facts)) {
    s.facts[name] = typeof s.facts[name] === "boolean" ? !s.facts[name] : 36;
    assert.deepEqual(presetState(clausePath(s)), s);
  }
}
assert.equal(clausePath(presetState("rogers/0/36/1")), "rogers/0/36/1");
for (const bad of [
  "rogers/0/1/2",
  "oxford/11",
  "case/constructor",
  "rogers/0/-1/0",
])
  assert.throws(() => presetState(bad));
const test = { raw: "Æ 😀", facts: { x: "a" } };
assert.deepEqual(decode(encode(test)), test);
const store = new Map();
store.getItem = store.get;
store.setItem = store.set;
saveDraft(store, "Trial", "rogers", 0);
assert.equal(drafts(store, 1000).length, 1);
assert.equal(drafts(store, 7 * 86400000).length, 0);
console.log("Links and expiry passed");
