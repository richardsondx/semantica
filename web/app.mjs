import { interpret, ontario } from "./english.mjs";
import { encode, decode, drafts, saveDraft, forget } from "./links.mjs";
import { disputeUI } from "./dispute.mjs";
import {
  initial,
  validate,
  evaluate,
  paths,
  editor,
  answer,
} from "./experiments.mjs";
let custom = {};
import {
  examples,
  labels,
  analyze,
  resolve,
  lean,
  property,
} from "./engine.mjs";
import { labHTML, labLean } from "./lab.mjs";
const $ = (id) => document.getElementById(id);
const esc = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const tools = {
  ambiguity: [
    "Check a rule",
    "What does your rule say?",
    "Test a clause under different facts. Semantica checks the logic of your wording, not its legal validity.",
  ],
  diff: [
    "Compare",
    "Compare policies",
    "Compare two sets of rules about the same duty.",
  ],
  debug: [
    "Debugger",
    "Rule Debugger",
    "Set the facts and follow each rule to the decision.",
  ],
  tests: [
    "Tests",
    "Policy Test Generator",
    "Turn the original policy into repeatable tests for the revision.",
  ],
  lab: [
    "Logic Lab",
    "Interactive Logic Lab",
    "Choose a question, edit the example, then share it or download a Lean proof.",
  ],
  lean: [
    "Test a claim",
    "Test a claim",
    "Write a policy in controlled English. Review the interpretation before exporting Lean.",
  ],
};
const button = (action, name, cls = "") =>
  `<button data-do="${action}" class="${cls}">${name}</button>`;
const link = (a, n) => button(a, n, "link");
const fresh = (i) => ({
  i,
  a: examples[i][1],
  b: examples[i][2],
  facts: null,
  lab: 0,
  claim: "exempt",
  expect: "opposed",
  positive: true,
  allow: true,
  skip: false,
  done: false,
  day: 31,
  filing: 0,
  cure: 0,
});
let state = fresh(0),
  tab = "diff",
  model,
  code,
  showOnly = false,
  page = 0,
  timeout;
function toast(s) {
  $("toast").textContent = s;
  clearTimeout(timeout);
  timeout = setTimeout(() => ($("toast").textContent = ""), 3000);
}
function dialog(html) {
  $("inside").onclick = null;
  $("inside").innerHTML = html;
  $("modal").showModal();
}
function download(file, body) {
  const a = document.createElement("a");
  a.download = file;
  a.href = URL.createObjectURL(
    new Blob([body], { type: "text/plain;charset=utf-8" }),
  );
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
async function copy(s) {
  try {
    await navigator.clipboard.writeText(s);
    toast("Copied to clipboard");
    return true;
  } catch {
    dialog(
      "<h2>Copy manually</h2><textarea readonly>" + esc(s) + "</textarea>",
    );
    $("inside").querySelector("textarea").select();
  }
}
const dispute = disputeUI(proof, toast);
function read(fragment = location.hash.slice(1)) {
  if (!fragment || fragment === "ambiguity") {
    tab = "ambiguity";
    render();
    return;
  }
  page = 0;
  showOnly = false;
  const token = fragment.match(/^([a-z]+)\/v2\/(.*)$/);

  let [path, payload] = fragment.split("?v1=");
  if (token) {
    try {
      path = token[1];
      let data = decode(token[2]);
      if (path !== "ambiguity" && paths.indexOf(path) < 3) {
        if (!Object.hasOwn(tools, path)) throw Error();
        page =
          Number.isInteger(data.page) && data.page >= 0 && data.page <= 204
            ? data.page
            : 0;
        showOnly = data.changes === true;
        data = { ...fresh(0), ...data };
      }
      payload = encodeURIComponent(JSON.stringify(data));
    } catch {
      toast("Invalid snapshot. Showing the default example.");
      path = "diff";
      payload = null;
      state = fresh(0);
    }
  }
  if (path === "ambiguity" || /^(oxford|rogers|case)(\/|$)/.test(path)) {
    tab = "ambiguity";
    dispute.restore(path, payload);
    render();
    return;
  }
  const family = paths.indexOf(path);
  if (family >= 3) {
    try {
      if (payload && payload.length > 12000) throw Error();
      custom[family] = payload
        ? validate(family, JSON.parse(decodeURIComponent(payload)))
        : initial(family);
    } catch {
      custom[family] = initial(family);
      toast("Invalid link. Showing the default model.");
    }
    state.lab = family;
    tab = "lab";
    render();
    return;
  }
  if (path === "lab") state.lab = 0;
  if (path === "exceptions") {
    state = fresh(0);
    state.lab = 2;
    path = "lab";
  }
  if (path === "deadlines") {
    state = fresh(0);
    state.lab = 1;
    path = "lab";
  }
  tab = Object.hasOwn(tools, path) ? path : "diff";
  if (payload) {
    try {
      if (payload.length > 24000) throw Error();
      const data = JSON.parse(decodeURIComponent(payload));
      const s = fresh(0);
      for (const k of Object.keys(s)) {
        if (k === "facts") continue;
        if (typeof data[k] !== typeof s[k]) throw Error();
        s[k] = data[k];
      }
      if (
        !Object.hasOwn(labels, s.expect) ||
        !Number.isInteger(s.i) ||
        !examples[s.i] ||
        !Number.isInteger(s.lab) ||
        s.lab < 0 ||
        s.lab > 2 ||
        s.a.length > 1800 ||
        s.b.length > 1800 ||
        ![s.day, s.filing, s.cure].every(
          (n) => Number.isInteger(n) && n >= 0 && n <= 40,
        )
      )
        throw Error();
      s.facts = data.facts;
      state = s;
    } catch {
      state = fresh(0);
      toast("Invalid share link. Loaded the default example.");
    }
  }
  render();
}
function openSentence(raw) {
  tab = "ambiguity";
  history.pushState(null, "", raw === ontario ? "#case/ontario" : "#ambiguity");
  dispute.openText(raw);
  render();
  window.scrollTo(0, 0);
}
function go(t) {
  history.pushState(null, "", "#" + (t === "lab" ? paths[state.lab] : t));
  tab = t;
  page = 0;
  showOnly = false;
  render();
  window.scrollTo(0, 0);
}
function render() {
  document.title = tools[tab][1] + " · Semantica";
  $("nav").innerHTML = Object.entries(tools)
    .map(
      ([k, v]) =>
        `<button data-do="go-${k}" ${k === tab ? 'aria-current="page" class="current"' : ""}>${v[0]}</button>`,
    )
    .join("");
  $("heading").textContent = tools[tab][1];
  $("subtitle").textContent = tools[tab][2];
  if (tab === "ambiguity") return dispute.render();
  $("preset").innerHTML =
    tab === "lab"
      ? ""
      : `<label for="example">Example</label><select id="example"><option disabled value="custom">Custom policy</option>${examples.map(([n], i) => `<option value="${i}" ${i === state.i ? "selected" : ""}>${n}</option>`).join("")}</select>${button("reset", "Reset")}`;
  if (
    $("example") &&
    (state.a !== examples[state.i][1] ||
      (tab !== "lean" && state.b !== examples[state.i][2]))
  )
    $("example").value = "custom";
  if (tab === "lab") {
    $("editor").innerHTML = "";
    results();
    return;
  }
  const edit = (k, title) =>
    `<div class="edit"><div class="row"><label for="${k}"><span class="tag ${k}">${k}</span>${title}</label>${k === "b" ? link("clone", "Copy A into B") : link("blank", "Start blank")}</div><textarea spellcheck="false" autocapitalize="off" maxlength="1800" id="${k}" placeholder="Must file a report.&#10;If exempt, need not file a report.">${esc(state[k])}</textarea></div>`;
  $("editor").innerHTML =
    `<div class="row readerEntry"><div><b>Checking a clause with a named person or a permission?</b><p class="sub">Use the rule checker for sentences with “may” or “cannot”.</p></div>${button("english", "Check a rule →")}</div>
    <div class="ruleHint">Use one rule per line, like <code>Must file a report.</code> or <code>If exempt, need not file a report.</code></div>
    <div class="${tab === "lean" ? "" : "grid"}">${edit("a", tab === "lean" ? "Policy in English" : "Original policy")}${tab === "lean" ? "" : edit("b", "Revised policy")}</div>
 <div class="row tools"><span class="sub">Later rules win unless you set priorities. ${link("help", "Writing guide")}</span>
 <div class="actions">${tab === "lean" ? button("compare", "Compare a revision") : button("swap", "Swap A ⇄ B")}${button("run", { diff: "Compare rules", lean: "Translate", debug: "Trace rules", tests: "Generate tests" }[tab], "primary")}</div></div>`;
  if (tab === "diff")
    $("editor").insertAdjacentHTML(
      "beforeend",
      '<div class="actions disputeLinks">Try a comma dispute <button data-dispute="oxford">Oxford comma</button><button data-dispute="rogers">Rogers v. Bell Aliant</button></div>',
    );
  results();
}
const factsHTML = (f) =>
  Object.entries(f)
    .map(
      ([k, v]) =>
        `<span class="chip">${k} = ${typeof v === "boolean" ? (v ? "yes" : "no") : v}</span>`,
    )
    .join("") || '<span class="chip">Always</span>';
const pill = (s) => `<span class="pill ${s}">${labels[s]}</span>`;
function trace(rs, f, detail) {
  const { active, winners, status } = resolve(rs, f);
  const reason =
    status === "unknown"
      ? "No condition matches."
      : status === "conflict"
        ? "Opposing rules tie at the highest active priority."
        : winners.map((r) => "R" + r.id + " · " + esc(r.line)).join("<br>");
  return `<strong>${labels[status]}</strong><p>${reason}</p>${detail ? rs.map((r) => `<div class="trace"><b>R${r.id} · Priority ${r.rank} · ${winners.includes(r) ? (status === "conflict" ? "Tied" : "Decisive") : active.includes(r) ? "Overridden" : "Not triggered"}</b>${esc(r.line)}</div>`).join("") : ""}`;
}
function decisions(f, detail = false) {
  return (
    '<div class="grid">' +
    ["a", "b"]
      .map(
        (k, i) =>
          `<div class="verdict"><span class="kicker">${i ? "B · Revised" : "A · Original"}</span>${trace(model[k], f, detail)}</div>`,
      )
      .join("") +
    "</div>"
  );
}
function controls() {
  return `<div class="facts">${[...model.fields].map(([k, g]) => `<label>${k} <input data-fact="${k}" ${g.type === "boolean" ? 'type="checkbox" ' + (state.facts[k] ? "checked" : "") : 'type="number" required min="0" max="999999999" value="' + state.facts[k] + '"'}></label>`).join("") || "Unconditional policy"}</div>`;
}
function cases(tests) {
  const rows = showOnly ? model.diff : model.rows;
  const start = page * 20;
  return `<section class="panel"><div class="row"><h2>${tests ? "Regression tests" : "All cases"} · ${rows.length}</h2><div class="actions">${button("filter", showOnly ? "Show all" : "Changes only")}${button("json", "JSON")}${button("csv", "CSV")}</div></div>
 <p class="sub">Each row uses one representative input per region. Numbers are nonnegative integers. All facts vary independently.</p>
 <div class="scroll"><table><thead><tr><th>Facts</th><th>${tests ? "Expected (A)" : "Original"}</th><th>${tests ? "Actual (B)" : "Revised"}</th><th>Result</th><th>Inspect</th></tr></thead><tbody>${rows
   .slice(start, start + 20)
   .map(
     (r, i) =>
       `<tr class="${r.changed ? "changed" : ""}"><td><div class="actions">${factsHTML(r.facts)}</div></td><td>${pill(r.original)}</td><td>${pill(r.revised)}</td><td>${tests ? (r.changed ? "Fail" : "Pass") : r.changed ? "Changed" : "Same"}</td><td>${link("case-" + (start + i), "Trace")}</td></tr>`,
   )
   .join("")}</tbody></table></div>
 ${!rows.length ? "<p>No changed cases.</p>" : ""}
 ${rows.length > 20 ? `<div class="row">${page ? button("prev", "Previous") : ""}<p>Page ${page + 1} of ${Math.ceil(rows.length / 20)}</p>${start + 20 < rows.length ? button("next", "Next") : ""}</div>` : ""}</section>`;
}
function proof(source, open = false) {
  code = source;
  return `<details class="panel" ${open ? "open" : ""}><summary>Lean source · Check locally</summary><p>This browser evaluates rules in JavaScript. Run the generated statement with Lean to check this model. Review the assumptions before relying on it.</p>
 <pre class="darkcode">${esc(source)}</pre><div class="actions">${button("leanfile", "Download .lean", "primary")}${button("copycode", "Copy code")}${link("replay", "How to check")}</div></details>`;
}
function claimHTML(m) {
  const keys = [
    "",
    ...[...m.fields].filter(([, g]) => g.type === "boolean").map(([k]) => k),
  ];
  const key = keys.includes(state.claim) ? state.claim : "";
  const choice = (id, opts, val) =>
    '<select aria-label="' +
    id +
    '" data-claim="' +
    id +
    '">' +
    opts
      .map(
        ([v, t]) =>
          '<option value="' +
          v +
          '" ' +
          (v === val ? "selected" : "") +
          ">" +
          t +
          "</option>",
      )
      .join("") +
    "</select>";
  const check = property(m, key, state.positive, state.expect);
  const verdict = check.witness
    ? '<h3>Counterexample found</h3><div class="facts">' +
      factsHTML(check.witness.facts) +
      pill(check.witness.original) +
      "</div>" +
      button("witness", "Inspect these facts")
    : "<h3>Holds across the modeled inputs</h3><p>" +
      (check.theorem
        ? "A theorem for this claim is included below."
        : "Automatic theorem export for general claims supports up to four Boolean facts. The file below checks the selected case.") +
      "</p>";
  return {
    check,
    html:
      '<section class="panel"><h2>Test a claim</h2><p>Choose the outcome you want to challenge. The initial selection is a hypothesis. A counterexample applies only to this claim and these rules.</p><div class="facts">' +
      choice(
        "claim",
        keys.map((k) => [k, k ? "If " + k : "Always"]),
        key,
      ) +
      (key
        ? choice(
            "positive",
            [
              ["true", "is true"],
              ["false", "is false"],
            ],
            String(state.positive),
          )
        : "") +
      " then the decision is " +
      choice("expect", Object.entries(labels), state.expect) +
      "</div>" +
      verdict +
      "</section>",
  };
}
function results() {
  const el = $("output");
  $("share").disabled = false;
  if (tab === "lab" && state.lab >= 3) {
    el.innerHTML = editor(
      state.lab,
      (custom[state.lab] ??= initial(state.lab)),
    );
    refreshExperiment();
    return;
  }
  if (tab === "lab" && state.lab !== 2) {
    el.innerHTML = labHTML(state) + proof(labLean(state));
    return;
  }
  try {
    model = analyze(state.a, tab === "lean" ? state.a : state.b);
  } catch (e) {
    model = null;
    $("share").disabled = true;
    const side = e.message.startsWith("Revision") ? "b" : "a";
    const index = Number(e.message.match(/line (\d+)/)?.[1] || 1);
    const current = state[side].split("\n")[index - 1] || "";
    const group = interpret(state[side]);
    const all = group?.kind === "ruleset";
    const proposed = all ? group : interpret(current);
    const target =
      tab === "lean" ? "Rule" : side === "a" ? "Original" : "Revision";
    const line = target + " · line " + index;
    const suggestion =
      proposed?.kind === "conditional"
        ? "This looks like a conditional rule. Open it to test both cases."
        : proposed?.kind === "ruleset"
          ? "Open the rules together to test for conflicts."
          : proposed
            ? "Try setting a cutoff in the rule templates."
            : "Use one action throughout both policies. You can also check a single line against the rule templates.";
    el.innerHTML =
      (tab === "lab" ? labHTML(state) : "") +
      `<section class="panel guidance" role="status"><h2>${esc(proposed ? line + " · " + (proposed.modal || (proposed.kind === "ruleset" ? "Multiple rules" : "Needs a definition")) : e.message)}</h2><p>${suggestion}</p><div class="actions">${button("inspect-line", all ? "Check all " + group.rules.length + " rules" : "Check line " + index + " alone", "primary")}${button("select-line", "Edit this line")}${link("help", "See examples")}</div></section>`;
    el.querySelector('[data-do="inspect-line"]').onclick = () =>
      openSentence(all ? state[side] : current);
    el.querySelector('[data-do="select-line"]').onclick = () => {
      const t = $(side);
      if (!t) return;
      const start = t.value
        .split("\n")
        .slice(0, index - 1)
        .reduce((n, x) => n + x.length + 1, 0);
      t.focus();
      t.setSelectionRange(start, start + current.length);
    };
    return;
  }
  if (page * 20 >= (showOnly ? model.diff : model.rows).length) page = 0;
  const m = model,
    d = m.diff.length,
    n = m.rows.length,
    first = (m.diff[0] || m.rows[0]).facts;
  const valid =
    state.facts &&
    Object.keys(state.facts).length === m.fields.size &&
    [...m.fields].every(
      ([k, g]) =>
        Object.hasOwn(state.facts, k) &&
        (g.type === "boolean"
          ? typeof state.facts[k] === "boolean"
          : Number.isSafeInteger(state.facts[k]) &&
            state.facts[k] >= 0 &&
            state.facts[k] <= 999999999),
    );
  if (!valid) state.facts = { ...first };
  const f = state.facts;
  const banner = (title, sub) =>
    `<div class="banner"><div><div class="kicker">Obligation · ${esc(m.action)}</div><h2>${title}</h2></div><small>${sub}</small></div>`;
  const count = d + " of " + n + " cases changed";
  if (tab === "diff") {
    el.innerHTML = `<section class="hero">${banner(d ? count : "Same decisions across all " + n + " cases", "Browser evaluation · " + (n - d) + " unchanged")}<div class="content">
  <div class="row"><h3>${d ? "First difference" : "Example case"}</h3>${button("first", "Explore in debugger →")}</div><div class="facts">${factsHTML(first)}</div>${decisions(first)}
  <hr><div class="row"><span class="sub">${d ? "Each version uses the same facts. Review the decisive rules above." : "No difference under these rules and independent inputs."}</span>${link("go-tests", "Generate regression tests →")}</div></div></section>${cases(false)}${proof(lean(m, first))}`;
  } else if (tab === "tests") {
    el.innerHTML = `<div class="hero">${banner(n - d + " passed · " + d + " failed", "Using A as the expected answer")}</div>${cases(true)}<p>These tests detect changes. An intentional revision can fail a test. Review the expected answers before adopting them.</p>`;
  } else if (tab === "lean") {
    const { check, html } = claimHTML(m);
    el.innerHTML = `<section class="panel"><h2>Interpretation · ${esc(m.action)}</h2><p>Higher priority wins. “Need not” cancels the duty. It does not forbid the action.</p>${controls()}${trace(m.a, f, true)}</section>${html}${proof(lean(m, f, true) + (check.theorem || ""), true)}`;
  } else {
    el.innerHTML =
      (tab === "lab" ? labHTML(state) : "") +
      `<section class="panel"><div class="row"><h2>Must we ${esc(m.action)}?</h2>${button("resetfacts", "Use first difference")}</div>${controls()}${decisions(f, true)}<hr><div class="actions">${link("go-diff", "Compare all cases")}${link("go-tests", "Generate tests")}</div></section>${proof(lean(m, f), tab === "lab")}`;
  }
}
function help() {
  dialog(`<h2>Write your own policy</h2><p>Ask one question, such as “Must we file a report?” Use the exact same action in each rule and version.</p>
 <pre>Must file a report.
If exempt, need not file a report.
If emergency, must file a report.</pre>
 <p>Later lines have higher priority by default. Prefix a line with [5] to set priority 5. Equal top priorities with opposing conclusions give a conflict.</p>
 <pre>[1] If age &gt;= 18 and not exempt, must vote.
[2] If abroad, need not vote.</pre>
 <p>Use a single word or underscores for a fact. Use &lt;, &lt;=, =, &gt;=, &gt; with a whole number from 0 to 99999999. Use separate rules for alternatives. Input is case insensitive.</p>
 <p>“Need not” excuses the duty. “No rule” means no condition matched. This grammar does not express prohibitions or translate unrestricted prose.</p>
 <p>Up to 8 rules per policy, 8 conditions per rule and 4,096 input regions. Numeric regions begin at zero, each threshold and the following integer.</p>`);
}
function reset(i) {
  if (
    (state.a !== examples[state.i][1] || state.b !== examples[state.i][2]) &&
    !confirm("Replace your edited policies?")
  ) {
    render();
    return;
  }
  state = { ...fresh(i), lab: state.lab };
  page = 0;
  showOnly = false;
  render();
}
function refreshExperiment() {
  const id = state.lab;
  const controls = [...document.querySelectorAll("[data-key]")];
  const data = Object.fromEntries(
    controls.map((t) => [
      t.dataset.key,
      t.type === "checkbox"
        ? t.checked
        : t.type === "text"
          ? t.value
          : Number(t.value),
    ]),
  );
  let result;
  try {
    if (controls.some((t) => !t.checkValidity())) throw Error();
    custom[id] = validate(id, { ...custom[id], ...data });
    result = evaluate(id, custom[id]);
  } catch {
    $("answer").textContent =
      "Check the highlighted values. Use whole numbers in range and plain text labels.";
    $("share").disabled = $("exportLab").disabled = true;
    $("labProof").innerHTML = "";
    return;
  }
  $("share").disabled = $("exportLab").disabled = false;
  $("answer").innerHTML = answer(id, result);
  $("labProof").innerHTML = proof(
    result.code,
    !!$("labProof").querySelector("details[open]"),
  );
}
document.addEventListener("input", (e) => {
  if (e.target.dataset.key) {
    if (e.target.dataset.key === "mode") {
      custom[state.lab].mode = +e.target.value;
      results();
    } else refreshExperiment();
    return;
  }
  const t = e.target;
  if (t.id === "a" || t.id === "b") {
    state[t.id] = t.value;
    if ($("example")) {
      const custom =
        state.a !== examples[state.i][1] ||
        (tab !== "lean" && state.b !== examples[state.i][2]);
      $("example").value = custom ? "custom" : String(state.i);
    }
    state.facts = null;
    page = 0;
    showOnly = false;
    results();
  }
});
document.addEventListener("change", (e) => {
  const t = e.target,
    k = t.dataset.fact,
    l = t.dataset.lab;
  if (t.dataset.claim) {
    state[t.dataset.claim] =
      t.dataset.claim === "positive" ? t.value === "true" : t.value;
    results();
    document
      .querySelector('[data-claim="' + t.dataset.claim + '"]')
      .focus({ preventScroll: true });
  }
  if (t.id === "example") reset(+t.value);
  if (k || l) {
    if (!t.checkValidity() || t.value === "") {
      t.reportValidity();
      return;
    }
    const v = t.type === "checkbox" ? t.checked : +t.value;
    if (k) state.facts[k] = v;
    else state[l] = v;
    results();
    document
      .querySelector(k ? '[data-fact="' + k + '"]' : '[data-lab="' + l + '"]')
      ?.focus({ preventScroll: true });
  }
});
document.addEventListener("click", async (e) => {
  if (e.target.dataset.dispute) {
    if (tab !== "ambiguity") {
      location.hash = e.target.dataset.dispute;
      return;
    }
    return dispute.act(e.target.dataset.dispute);
  }
  if (e.target.dataset.example !== undefined) {
    custom[state.lab] = initial(state.lab, +e.target.dataset.example);
    results();
    return;
  }
  const action = e.target.closest("[data-do]")?.dataset.do;
  if (!action) return;
  if (action.startsWith("go-")) return go(action.slice(3));
  if (action.startsWith("case-")) {
    state.facts = {
      ...(showOnly ? model.diff : model.rows)[+action.slice(5)].facts,
    };
    return go("debug");
  }
  if (action.startsWith("lab-")) {
    state.lab = +action.slice(4);
    history.replaceState(null, "", "#" + paths[state.lab]);
    render();
    return;
  }
  switch (action) {
    case "english":
      return go("ambiguity");
    case "witness":
      state.facts = { ...claimHTML(model).check.witness.facts };
      results();
      $("output").scrollIntoView();
      break;
    case "reset":
      reset(state.i);
      break;
    case "blank":
      reset(examples.length - 1);
      $("a").focus();
      break;
    case "help":
      help();
      break;
    case "clone":
    case "compare":
      if (
        state.b !== state.a &&
        state.b &&
        !confirm("Replace the revision with a copy of the original?")
      )
        return;
      state.b = state.a;
      state.facts = null;
      page = 0;
      showOnly = false;
      if (action === "compare") go("diff");
      else render();
      $("b").focus();
      break;
    case "swap":
      [state.a, state.b] = [state.b, state.a];
      render();
      break;
    case "run":
      results();
      $("output").scrollIntoView({ behavior: "smooth" });
      break;
    case "resetfacts":
    case "first":
      state.facts = { ...(model.diff[0] || model.rows[0]).facts };
      if (action === "first") go("debug");
      else results();
      break;
    case "filter":
      showOnly = !showOnly;
      page = 0;
      results();
      break;
    case "prev":
    case "next":
      page += action === "next" ? 1 : -1;
      results();
      break;
    case "json":
      download(
        "semantica-tests.json",
        JSON.stringify(
          {
            version: 1,
            baseline: state.a,
            revision: state.b,
            cases: model.rows,
          },
          null,
          2,
        ),
      );
      break;
    case "csv":
      download(
        "semantica-tests.csv",
        [
          [...model.fields.keys(), "original", "revised", "changed"],
          ...model.rows.map((r) => [
            ...Object.values(r.facts),
            r.original,
            r.revised,
            r.changed,
          ]),
        ]
          .map((row) => row.join(","))
          .join("\n"),
      );
      break;
    case "leanfile":
      download("Policy.lean", code);
      break;
    case "copycode":
      await copy(code);
      break;
    case "replay":
      if (tab === "ambiguity")
        return dialog(
          '<h2>Check the two readings</h2><p>This file uses the Lean standard library. With <a href="https://lean-lang.org/install/">elan installed</a>, run this in the download folder.</p><pre>lean +leanprover/lean4:v4.36.0 Policy.lean</pre><p>Check the definitions first. Lean proves the selected outputs and exactly when the readings differ, or that they always agree in this model.</p>',
        );

      dialog(`<h2>Check the proof in Lean</h2><p>Install <a href="https://lean-lang.org/install/">Lean via elan</a> and download Policy.lean next to the repository. Run these commands from the download folder.</p><pre>git clone https://github.com/richardsondx/semantica
cd semantica/lean/LawLib
git checkout d0cef3b5364d9939e5e47510924af58499b96d22
lake build LawLib.Reasoning
lake env lean ../../../Policy.lean</pre><p>Success means Lean accepted the specific statements in the file. A single example checks one case. Full comparison results in the browser are separate. Larger proofs may need more resources.</p>`);
      break;
    case "sharecopy": {
      const value = $("shareurl").value;
      $("modal").close();
      await copy(value);
      break;
    }
  }
});
function snapshot() {
  if (tab === "ambiguity") return dispute.url();
  if (tab === "lab" && state.lab >= 3) {
    const lab = state.lab;
    return (
      paths[lab] +
      (JSON.stringify(custom[lab]) === JSON.stringify(initial(lab))
        ? ""
        : "/v2/" + encode(custom[lab]))
    );
  }
  const data = {};
  const fields =
    tab === "lean"
      ? ["a", "facts", "claim", "positive", "expect"]
      : tab === "lab" && state.lab === 0
        ? ["allow", "skip", "done"]
        : tab === "lab" && state.lab === 1
          ? ["lab", "day", "filing", "cure"]
          : [
              "a",
              "b",
              ...(tab === "lab"
                ? ["lab", "facts"]
                : tab === "debug"
                  ? ["facts"]
                  : []),
            ];
  const def = fresh(0);
  for (const k of fields) if (state[k] !== def[k]) data[k] = state[k];
  if (fields.includes("a")) data.i = state.i;
  if (tab === "diff" || tab === "tests") {
    if (page) data.page = page;
    if (showOnly) data.changes = true;
  }
  // Keep both rule versions self-contained even if a future example changes.
  if (fields.includes("a")) {
    data.a = state.a;
    data.b = tab === "lean" ? state.a : state.b;
  }
  return tab + (Object.keys(data).length ? "/v2/" + encode(data) : "");
}
function caption() {
  if (tab === "ambiguity") return dispute.summary();
  if (tab === "lab") return tools.lab[1] + " · " + paths[state.lab];
  const name =
    state.a === examples[state.i][1] &&
    (tab === "lean" || state.b === examples[state.i][2])
      ? examples[state.i][0]
      : "Custom policy";
  return tools[tab][1] + " · " + name;
}
function showDrafts() {
  try {
    const list = drafts(localStorage);
    const title = caption().slice(0, 80);
    const invalid =
      (tab === "ambiguity" && $("clause").value.length > 800) ||
      document.querySelector("#scenario input:invalid,.inputs input:invalid");
    dialog(`<h2>My drafts</h2><p>Saved in this browser for 7 days. Clearing site data removes them. Shared links work independently.</p>
  <form id="saveDraft"><label for="draftName">Draft name</label><input id="draftName" maxlength="80" required value="${esc(title)}"><button class="primary" ${invalid ? "disabled" : ""}>Save draft</button></form>
  <p id="draftStatus" role="status">${invalid ? "Correct the invalid input before saving." : ""}</p>
  ${list.map((d, i) => `<div class="draftRow"><span><b>${esc(d.name)}</b><br><small>Until ${esc(new Date(d.expires).toLocaleString())}</small></span><button data-open="${i}">Open</button><button data-delete="${i}">Remove</button></div>`).join("")}`);
    $("saveDraft").onsubmit = (e) => {
      e.preventDefault();
      const name = $("draftName").value.trim();
      if (!name) return;
      try {
        if (
          drafts(localStorage).some((d) => d.name === name) &&
          !confirm("Replace the saved draft named " + name + "?")
        )
          return;
        saveDraft(localStorage, name, snapshot());
        $("modal").close();
        toast("Draft saved for 7 days");
      } catch {
        $("draftStatus").textContent =
          "Unable to save. Check available browser storage.";
      }
    };
    $("inside").onclick = (e) => {
      const { open, delete: del } = e.target.dataset;
      if (open !== undefined) {
        const d = list[+open];
        if (d.expires <= Date.now()) return showDrafts();
        $("modal").close();
        read(d.path);
        history.replaceState(null, "", "#" + tab);
        window.scrollTo(0, 0);
      }
      if (
        del !== undefined &&
        confirm("Remove this draft from this browser?")
      ) {
        forget(localStorage, list[+del].name);
        showDrafts();
      }
    };
  } catch {
    dialog(
      "<h2>Drafts unavailable</h2><p>Browser storage is unavailable. Use Share to copy a link instead.</p>",
    );
  }
}
$("drafts").onclick = showDrafts;
$("share").onclick = () => {
  const url = location.href.split("#")[0] + "#" + snapshot();
  dialog(`<h2>Share this example</h2><p class="shareSummary">${esc(caption())}</p>
 <p>Anyone with this link can open and edit a copy. Later changes stay separate. The inputs are in the link, so leave out confidential information.</p>
 <textarea id="shareurl" aria-label="Share link" readonly>${esc(url)}</textarea>
 ${url.length > 2000 ? "<p>This long link may be cut off by some apps. Test it after copying.</p>" : ""}
 <div class="actions">${button("sharecopy", "Copy link", "primary")}<a class="btn" target="_blank" rel="noopener noreferrer" href="${esc(url)}">Open preview ↗</a></div>`);
  $("shareurl").onclick = (e) => e.target.select();
};
try {
  drafts(localStorage);
} catch {}
window.addEventListener("hashchange", () => read());
read();
