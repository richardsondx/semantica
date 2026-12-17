import {
  interpret,
  reviewedFacts,
  conflictExample,
  ontario,
} from "./english.mjs";
import { reader } from "./reader.mjs";
import { encode, decode } from "./links.mjs";
const $ = (id) => document.getElementById(id);
const examples = {
  ontario: [
    ontario,
    "If you live in Ontario, you can eat chocolate.",
    "The rule says nothing about people outside Ontario.",
  ],
  entry: [
    conflictExample,
    "If you dance rap, you can enter.\nIf you are 18, you cannot enter.",
    "Assume “cannot” refers to entering and 18 means exactly 18. No priority is assigned.",
  ],
  pass: [
    "Only members with a valid pass may enter.",
    "Members can enter only if they have a valid pass.",
    "A valid pass is necessary. The rule leaves open whether it is sufficient.",
  ],
};
let saved = false,
  revision = 0,
  state,
  code;
async function api(data) {
  const r = await fetch(
    "/api/session",
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Semantica": "1" },
          body: JSON.stringify(data),
        }
      : { cache: "no-store" },
  );
  const result = await r.json();
  if (!r.ok) throw Error(result.error || "Request failed.");
  return result;
}
function status(value) {
  saved = value;
  $("settings").textContent = saved ? "Manage key" : "Add OpenAI key";
  $("forget").hidden = !saved;
  $("save").textContent = saved ? "Replace key" : "Save key";
}
function keys() {
  $("keymsg").textContent = "";
  $("keys").showModal();
}
$("settings").onclick = keys;
$("close").onclick = () => $("keys").close();
$("keys").onclose = () => {
  $("token").value = "";
  $("remember").checked = false;
};
for (const action of ["save", "forget"])
  $(action).onclick = async () => {
    $("save").disabled = $("forget").disabled = true;
    try {
      await api({
        action,
        ...(action === "save"
          ? { token: $("token").value.trim(), remember: $("remember").checked }
          : {}),
      });
      const result = await api();
      status(result.saved);
      if (saved !== (action === "save"))
        throw Error("Check whether your browser allows cookies.");
      $("keys").close();
      $("status").textContent = saved
        ? "Key saved. Select Interpret to send the text."
        : "Key removed from this browser.";
    } catch (e) {
      $("keymsg").textContent = e.message;
    } finally {
      $("save").disabled = $("forget").disabled = false;
    }
  };
function reset() {
  state = null;
  code = "";
  $("share").textContent = "Copy experiment link";
  $("output").replaceChildren();
  $("sharing").hidden = $("url").hidden = true;
  $("problem").textContent = "";
  history.replaceState(null, "", location.pathname);
}
function edit() {
  revision++;
  reset();
  $("review").hidden = true;
  $("status").textContent = "";
  $("demo").hidden = !sample();
}
const sample = () =>
  Object.values(examples).find((x) => x[0] === $("source").value);
$("source").oninput = edit;
$("rules").oninput = reset;
for (const [id, [raw]] of Object.entries(examples))
  $(id).onclick = () => {
    $("source").value = raw;
    edit();
  };
function review(title, note, proposals) {
  reset();
  $("review").hidden = false;
  $("note").textContent = note;
  $("origin").textContent = title;
  $("choices").replaceChildren();
  function select(i) {
    reset();
    $("rules").value = proposals[i];
    Array.from($("choices").children).forEach((b, j) =>
      b.setAttribute("aria-pressed", String(i === j)),
    );
  }
  if (proposals.length > 1)
    proposals.forEach((_, i) => {
      const b = document.createElement("button");
      b.textContent = "Reading " + (i + 1);
      b.onclick = () => select(i);
      $("choices").append(b);
    });
  select(0);
  $("review").scrollIntoView({ block: "nearest" });
}
$("demo").onclick = () => {
  const [, rule, note] = sample();
  edit();
  review("Worked example · No API call", note, [rule]);
};
$("run").onclick = async () => {
  if (!saved) return keys();
  const raw = $("source").value.trim();
  if (!raw) {
    $("status").textContent = "Enter your wording first.";
    return;
  }
  edit();
  const version = revision;
  $("run").disabled = true;
  $("status").textContent = "Waiting for OpenAI…";
  try {
    const result = await api({ action: "interpret", raw });
    if (revision !== version) return;
    $("status").textContent = "";
    if (!result.proposals.length) {
      $("status").textContent =
        result.note || "Clarify the condition and action.";
      return;
    }
    review(
      "OpenAI proposal · Check against your original",
      result.note,
      result.proposals,
    );
  } catch (e) {
    if (revision === version) $("status").textContent = e.message;
  } finally {
    $("run").disabled = false;
  }
};
function proof(source, open) {
  code = source;
  const details = document.createElement("details");
  details.open = open;
  const title = document.createElement("summary");
  title.textContent = "View Lean source";
  const p = document.createElement("pre");
  p.textContent = source;
  details.append(title, p);
  return details.outerHTML;
}
function test(facts) {
  reset();
  const raw = $("rules").value;
  const model = interpret(raw);
  if (!model || model.kind === "threshold" || /sk-[\w-]{16,}/.test(raw)) {
    $("problem").textContent =
      "Use up to six rules with the same actor and action. Try “If registered, you can enter.” Keep credentials out of rules.";
    return;
  }
  state = { raw, facts: reviewedFacts(model, facts) };
  reader(model, state, proof);
  $("sharing").hidden = false;
  $("output").scrollIntoView({ block: "nearest" });
}
$("test").onclick = () => test();
$("output").onclick = (e) => {
  if (
    e.target.dataset.holds ||
    e.target.id === "flip" ||
    e.target.id === "nextAge"
  ) {
    $("url").hidden = true;
    $("share").textContent = "Copy experiment link";
  }
  if (e.target.dataset.dispute === "share") $("share").click();
  if (e.target.dataset.do === "leanfile") {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([code], { type: "text/plain" }));
    a.download = "Semantica.lean";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 3000);
  }
};
$("share").onclick = async () => {
  const url = location.origin + "/#experiment/" + encode(state);
  $("url").value = url;
  $("url").hidden = false;
  try {
    await navigator.clipboard.writeText(url);
    $("share").textContent = "Link copied";
  } catch {
    $("url").select();
  }
};
$("output").oninput = () => {
  $("url").hidden = true;
  $("share").textContent = "Copy experiment link";
};
function restore() {
  const hash = location.hash;
  if (!hash.startsWith("#experiment/")) {
    $("ontario").click();
    return;
  }
  try {
    const { raw, facts } = decode(hash.slice(12));
    if (typeof raw !== "string" || raw.length > 800 || !interpret(raw))
      throw Error();
    $("source").value = "";
    edit();
    review(
      "Shared experiment",
      "Only the reviewed rules and facts were shared. No AI request was made.",
      [raw],
    );
    test(facts);
    history.replaceState(null, "", hash);
  } catch {
    $("ontario").click();
    $("status").textContent = "Invalid experiment link.";
  }
}
window.onhashchange = restore;
restore();
status(false);
api()
  .then((x) => status(x.saved))
  .catch(() => {
    $("status").textContent = "Key service unavailable. Try a free example.";
  });
