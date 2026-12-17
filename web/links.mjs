import { samples, discover, factsFor } from "./ambiguity.mjs";

// Base64url keeps links copyable across chat clients. It is not encryption.
export function encode(data) {
  const bytes = new TextEncoder().encode(JSON.stringify(data));
  return btoa(String.fromCharCode(...bytes))
    .replaceAll("+", "-")
    .replaceAll("/", "_")
    .replace(/=+$/, "");
}
export function decode(token) {
  if (!/^[\w-]{1,32000}$/.test(token)) throw Error("Invalid snapshot");
  const bytes = Uint8Array.from(
    atob(token.replaceAll("-", "+").replaceAll("_", "/")),
    (c) => c.charCodeAt(0),
  );
  return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
}
export function clausePath(state) {
  const key = Object.keys(samples).find((k) => samples[k][1] === state.raw);
  if (!key || !state.facts) return "ambiguity/v2/" + encode(state);
  const defaults = factsFor(discover(state.raw));
  const route = ["rogers", "oxford"].includes(key) ? key : "case/" + key;
  const keys = Object.keys(defaults);
  if (keys.every((k) => defaults[k] === state.facts[k])) return route;
  const f = state.facts;
  return (
    route +
    "/" +
    (key === "rogers"
      ? [f.notice, f.end, Number(f.written)].join("/")
      : keys.map((k) => Number(f[k])).join(""))
  );
}
export function presetState(path) {
  const [id, ...args] = path.replace(/^case\//, "").split("/");
  if (!Object.hasOwn(samples, id)) throw Error("Unknown example");
  const raw = samples[id][1],
    model = discover(raw);
  const facts = factsFor(model);
  if (args.length) {
    if (id === "rogers") {
      if (!/^\d{1,4}\/\d{1,4}\/[01]$/.test(args.join("/")))
        throw Error("Invalid dates");
      Object.assign(facts, {
        notice: +args[0],
        end: +args[1],
        written: args[2] === "1",
      });
    } else {
      const keys = Object.keys(facts);
      if (
        args.length !== 1 ||
        !/^[01]+$/.test(args[0]) ||
        args[0].length !== keys.length
      )
        throw Error("Invalid facts");
      keys.forEach((k, i) => (facts[k] = args[0][i] === "1"));
    }
  }
  return { raw, facts };
}
const key = "semantica.drafts.v1";
export function drafts(store, now = Date.now()) {
  const records = JSON.parse(store.getItem(key) || "[]");
  const active = records.filter(
    (r) =>
      r.expires > now &&
      typeof r.name === "string" &&
      typeof r.path === "string" &&
      /^[a-z0-9_-]+(?:\/[\w-]+)*$/i.test(r.path),
  );
  if (active.length !== records.length)
    store.setItem(key, JSON.stringify(active));
  return active;
}
export function saveDraft(store, name, path, now = Date.now()) {
  const items = drafts(store, now);
  const entry = { name, path, expires: now + 7 * 86400000 };
  store.setItem(
    key,
    JSON.stringify([entry, ...items.filter((x) => x.name !== name)]),
  );
}
export function forget(store, name) {
  store.setItem(
    key,
    JSON.stringify(drafts(store).filter((r) => r.name !== name)),
  );
}
