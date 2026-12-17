// Run after node build.mjs. No network or production key required.
import assert from "node:assert/strict";
import handler from "./dist/api/session.mjs";
import { randomBytes } from "node:crypto";
process.env.COOKIE_SECRET = randomBytes(32).toString("hex");
const host = "semantica.nshipyard.com";
const token = "sk-test-fixture-0123456789";
const headers = {
  host,
  origin: "https://" + host,
  "content-type": "application/json",
  "x-semantica": "1",
};
let cookie = "",
  calls = 0;
async function call(body, extra = {}) {
  const out = {};
  await handler(
    {
      headers: { ...headers, cookie, ...extra },
      body,
      method: body ? "POST" : "GET",
    },
    {
      setHeader(k, v) {
        out[k] = v;
      },
      end(data) {
        assert(!data.includes(token));
        out.data = JSON.parse(data);
        out.status = this.statusCode;
      },
    },
  );
  return out;
}
const raw = "If you dance rap, you can enter. If you are 18 you cannot.";
const proposal = raw.replace("cannot.", "cannot enter.");
const request = { action: "interpret", raw };
let reply = { note: "Assume entering.", proposals: [proposal] };
globalThis.fetch = async (url, options) => {
  calls++;
  assert.equal(url, "https://api.openai.com/v1/responses");
  assert.equal(options.headers.Authorization, "Bearer " + token);
  const body = JSON.parse(options.body);
  assert.equal(body.input, raw);
  assert.equal(body.store, false);
  assert.equal(body.text.format.strict, true);
  if (calls === 4) return { ok: false, status: 401 };
  return {
    ok: true,
    json: async () => ({
      status: "completed",
      output: [
        { content: [{ type: "output_text", text: JSON.stringify(reply) }] },
      ],
    }),
  };
};
assert.equal((await call(request)).status, 401);
assert.equal(
  (await call({ action: "save", token }, { origin: "https://example.org" }))
    .status,
  403,
);
assert(
  !(await call({ action: "save", token }))["Set-Cookie"].includes("Max-Age"),
);
const value = (await call({ action: "save", token, remember: true }))[
  "Set-Cookie"
];
assert.match(value, /Secure; HttpOnly; SameSite=Strict; Max-Age=604800/);
assert(!value.includes(token));
cookie = value.split(";")[0];
assert((await call()).data.saved);
assert(!(await call(null, { cookie: cookie + "xyz" })).data.saved);
assert(
  !(await call(null, { host: "semantica-interpreter.vercel.app" })).data.saved,
);
assert.equal(calls, 0);
assert.deepEqual((await call(request)).data, reply);
reply = { note: "Which action?", proposals: [] };
assert.deepEqual((await call(request)).data, reply);
reply = { note: "Bad model", proposals: [proposal, "<script>"] };
assert.equal((await call(request)).status, 422);
assert.equal((await call(request)).status, 502);
assert.match((await call({ action: "forget" }))["Set-Cookie"], /Max-Age=0/);
assert.equal(calls, 4);
console.log(
  "Cookie isolation, request guards, structured replies and rejection paths passed",
);
