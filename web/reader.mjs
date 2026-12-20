import {
  inspectRules,
  evaluateRules,
  interpret,
  englishProof,
  threshold,
  starters,
} from "./english.mjs";
const esc = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const $ = (id) => document.getElementById(id);
const format = (x) => x.replace(/\bontario\b/gi, "Ontario");
const question = (x) => {
  x = format(x);
  if (/^you are /i.test(x)) return "Are you " + x.slice(8) + "?";
  if (
    /^you (live|work|have|hold|own|pay|need|receive|meet|qualify|belong) /i.test(
      x,
    )
  )
    return "Do you " + x.slice(4) + "?";
  return "Is this true? “" + x + "”";
};
const label = (v) => (v === "Unspecified" ? "Not specified" : v);
const examples = starters
  .map(([name], i) => `<button data-dispute="start${i}">${name}</button>`)
  .join("");
export const hint = `<b>If [condition], [person] may / must / cannot [action].</b> You choose which facts are true.`;
export const intro = `<div class="actions starter">Try an example ${examples}<button data-dispute="conflict">Conflicting rules</button><span id="moreExamples"></span></div>`;
export function reader(m, state, proof) {
  if (m.kind === "ruleset") return groupReader(m, state, proof);
  const f = state.facts,
    limit = m.kind === "threshold";
  const panel = $("output");
  const parts = limit
    ? []
    : [
        ["Who", m.subject],
        ["Condition", format(m.condition)],
        ["Action", m.action],
        [
          "Rule type",
          m.connector === "only if" ? "Necessary condition" : m.modal,
        ],
      ];
  const input = (k, name) =>
    `<label>${name} <input type="number" min="0" max="100" required value="${f[k]}" data-rate="${k}"> %</label>`;
  panel.innerHTML = `<section class="panel parsed"><div class="row"><h2>${limit ? "What does “" + esc(m.word) + "” mean here?" : "Matched fields"}</h2><span class="pill supported">${limit ? "Needs a definition" : "Conditional rule"}</span></div>
 ${
   limit
     ? `<p>Try a frequency interpretation for “${esc(m.subject)}”. The sentence supplies no cutoff. Edit these illustrative percentages before relying on the result.</p><div class="facts" id="percent">${input("a", "A · " + (m.low ? "Below" : "At least"))}${input("b", "B · " + (m.low ? "Below" : "At least"))}${input("rate", "Observed")}</div>`
     : `<div class="slots">${parts.map(([key, v]) => "<div><small>" + key + "</small><b>" + esc(v) + "</b></div>").join("")}</div><p class="sub">Check this interpretation. ${m.connector === "only if" ? "“Only if” requires this condition for permission. Meeting it alone does not grant permission." : "“" + esc(m.verb) + "” is treated as " + { Permitted: "permission", Forbidden: "a prohibition", Required: "a duty", Excused: "an exemption" }[m.modal] + ". The condition is one yes/no fact."}</p>`
 }</section>
 <section class="hero"><div class="banner"><div><div class="kicker">Hypothetical case · Choose yes or no</div><h2>${limit ? "Do both definitions agree?" : esc(question(m.condition))}</h2></div>${limit ? "" : '<div class="toggle"><button data-holds="1">Yes</button><button data-holds="0">No</button></div>'}</div>
 <div class="content" id="explanation" aria-live="polite"></div></section>
 <div id="exportActions" class="actions"><button data-do="leanfile" id="exportPair" class="primary">Download .lean</button><button data-dispute="share">Share case</button><span class="sub">Lean checks the model when you run the file.</span></div><div id="pairProof"></div>`;
  function update() {
    const out = $("explanation");
    const bad = panel.querySelector("input:invalid");
    $("share").disabled = $("exportPair").disabled = !!bad;
    if (bad) {
      out.textContent = "Enter whole percentages between 0 and 100.";
      $("pairProof").innerHTML = "";
      return;
    }
    if (limit) {
      panel
        .querySelectorAll("[data-rate]")
        .forEach((t) => (f[t.dataset.rate] = +t.value));
      const a = threshold(m, f, f.a),
        b = threshold(m, f, f.b);
      out.innerHTML = `<h2>At ${f.rate}%, the definitions ${a === b ? "agree" : "disagree"}.</h2><p>A · ${a ? "Yes" : "No"} &nbsp; B · ${b ? "Yes" : "No"}</p><p>${f.a === f.b ? "Both cutoffs are the same." : "Answers differ from " + Math.min(f.a, f.b) + "% up to, but excluding, " + Math.max(f.a, f.b) + "%."}</p>`;
    } else {
      panel
        .querySelectorAll("[data-holds]")
        .forEach((btn) =>
          btn.setAttribute(
            "aria-pressed",
            String(Boolean(+btn.dataset.holds) === f.holds),
          ),
        );
      const v = m.outcomes[+f.holds],
        idx = m.outcomes.indexOf("Unspecified");
      const word = idx < 0 ? "" : label(m.alternative[idx]).toLowerCase();
      const why =
        v === "Unspecified"
          ? "This rule gives no answer for this case. It establishes neither permission nor a ban."
          : v === "Permitted"
            ? "This rule allows the action."
            : v === "Forbidden"
              ? "This rule prohibits the action."
              : v === "Required"
                ? "This rule requires the action."
                : "This rule removes the duty. It does not prohibit the action.";
      out.innerHTML = `<div class="row"><h2>${label(v)} · ${esc(m.action)}</h2>${idx < 0 ? "" : '<button id="flip">Try the opposite case →</button>'}</div><p>${why} This assumes the condition is <b>${f.holds ? "true" : "false"}</b>. Semantica hasn’t verified the facts.</p>
    ${
      idx < 0
        ? "<p>“If and only if” makes the condition necessary and sufficient in this model.</p>"
        : `<details class="extra"><summary>What would change with an extra assumption?</summary><p>Suppose the action is <b>${word}</b> when the condition is ${idx ? "true" : "false"}. </p>
    <table><thead><tr><th>Condition</th><th>As written</th><th>With extra assumption</th></tr></thead><tbody>${[true, false].map((h) => `<tr class="${h === f.holds ? "selectedCase" : ""}"><td>${h ? "Yes" : "No"}</td><td>${label(m.outcomes[+h])}</td><td>${label(m.alternative[+h])}</td></tr>`).join("")}</tbody></table></details>`
    }`;
      if ($("flip"))
        $("flip").onclick = () => {
          f.holds = !f.holds;
          update();
        };
    }
    $("pairProof").innerHTML = proof(
      englishProof(m, f),
      !!$("pairProof").querySelector("[open]"),
    );
  }
  panel.querySelectorAll("[data-holds]").forEach(
    (t) =>
      (t.onclick = () => {
        f.holds = !!+t.dataset.holds;
        update();
      }),
  );
  if (limit) $("percent").oninput = update;
  update();
}
export function guide(raw, apply) {
  if (raw.length > 800) {
    $("output").innerHTML =
      '<section class="panel" role="status"><h2>No test ran</h2><p>This text exceeds 800 characters. Your full text is still above. Shorten it to one clause with its exceptions before testing or saving.</p></section>';
    return;
  }
  const { lines, rules, i, message, action } = inspectRules(raw);
  const title = action
    ? "Did you mean “" + esc(action) + "” in rule " + (i + 1) + "?"
    : raw.trim()
      ? "No test ran yet"
      : "Fill in the rule template";
  const fix = (value) =>
    lines
      .map((line, j) => line + (j === i ? " " + value : "") + ".")
      .join("\n");
  const context =
    lines.length > 1
      ? rules
          .slice(0, 6)
          .map(
            (r, j) =>
              `<div class="reviewLine"><b>Rule ${j + 1}</b><span>${esc(lines[j])}${j === i && action ? " <mark>" + esc(action) + "</mark>" : ""}</span><strong>${j === i ? "Needs review" : r?.kind === "conditional" ? "Template matched" : "Unmatched"}</strong></div>`,
          )
          .join("")
      : "";
  $("output").innerHTML =
    `<section class="panel parsed" id="guide" role="status"><h2>${title}</h2>
 ${raw.trim() ? `<p>${esc(message)} ${action ? "Rule 1 uses “" + esc(action) + "”. Confirm that action or edit the text above." : "Use “If [condition], [person] can [action].” Each condition counts as one yes/no fact."}</p>` : ""}
 ${context}
 ${action ? `<div class="row"><button class="primary" id="acceptAction">Yes, use “${esc(action)}”</button><button id="editAction">Edit rule ${i + 1}</button></div>` : ""}
 ${raw.trim() ? '<p class="sub">All rules must match before testing. No result or proof yet.</p>' : ""}
 </section>`;
  if (action) {
    $("acceptAction").onclick = () => {
      const revised = fix(action);
      if (revised.length <= 800) apply(revised);
      else
        $("guide").querySelector("p").textContent =
          "Shorten the rules to fit 800 characters.";
    };
    $("editAction").onclick = () => {
      const field = $("clause");
      let end = 0;
      for (const line of lines.slice(0, i + 1))
        end = raw.indexOf(line, end) + line.length;
      field.focus();
      field.setSelectionRange(end, end);
    };
    return;
  }
  if (lines.length > 6) return;
  if (!raw.trim()) {
    $("guide").outerHTML = `<div class="paths">
      <button data-do="go-lean"><strong>Test a claim →</strong><span>Look for a counterexample to a duty or exemption.</span></button>
      <button data-do="go-diff"><strong>Compare two versions →</strong><span>Find the cases where a revised duty changes the outcome.</span></button>
      <button data-do="go-lab"><strong>Explore Logic Lab →</strong><span>Model knowledge, probability, deadlines and more.</span></button>
    </div><section class="panel parsed" id="guide" hidden><h2>${title}</h2></section>`;
  }
  $("guide").insertAdjacentHTML(
    "beforeend",
    `<form id="builder"><h3>${lines.length ? "Replace rule " + (i + 1) : ""}</h3><div class="slots">
 <label>If…<input name="condition" maxlength="120" required></label>
 <label>Who?<input name="subject" value="${esc(rules[0]?.subject || "you")}" maxlength="120" required></label>
 <label>Rule<select name="verb"><option>can</option><option>must</option><option>cannot</option><option>need not</option></select></label>
 <label>Action<input name="action" value="${esc(rules[0]?.action || "")}" maxlength="120" required></label></div>
 <div class="row"><span id="formed" class="sub">Complete the fields to preview your rule.</span><button class="primary">Use this rule</button></div></form>`,
  );
  const form = $("builder");
  function make() {
    const d = new FormData(form);
    return (
      "If " +
      d.get("condition") +
      ", " +
      d.get("subject") +
      " " +
      d.get("verb") +
      " " +
      d.get("action") +
      "."
    );
  }
  form.oninput = () =>
    ($("formed").textContent = form.matches(":valid")
      ? make()
      : "Complete the fields to preview your rule.");
  form.onsubmit = (e) => {
    e.preventDefault();
    const s = make();
    if (!interpret(s)) {
      $("formed").textContent =
        "Use one short condition and one positive action.";
      return;
    }
    lines[i] = s.slice(0, -1);
    const revised = lines.join(".\n") + ".";
    if (revised.length > 800) {
      $("formed").textContent = "Shorten the rules to fit 800 characters.";
      return;
    }
    apply(revised);
  };
}
function groupReader(m, state, proof) {
  const f = state.facts;
  $("output").innerHTML =
    `<section class="hero"><div class="banner"><div><div class="kicker">${m.rules.length} rules matched · No priority assigned</div><h2>Do the rules conflict?</h2></div></div>
 <div class="content"><p>These are hypothetical facts. Each distinct label varies independently. Check that the combination is possible before relying on a conflict.</p><div class="facts" id="conditions">${Object.entries(
   m.labels,
 )
   .map(([k, v]) =>
     k === "age"
       ? `<label>Age in years <input type="number" min="0" max="999" required value="${f.age}" data-rulefact="age"></label>`
       : `<label><input type="checkbox" data-rulefact="${k}" ${f[k] ? "checked" : ""}>${esc(v)}</label>`,
   )
   .join("")}</div>
 <div id="decision" aria-live="polite"></div>
 <div class="actions"><button data-do="leanfile" id="exportPair" class="primary">Download .lean</button><button data-dispute="share" id="shareSet">Share case</button></div></div></section><div id="pairProof"></div>`;
  function update() {
    const bad = !!$("conditions").querySelector(":invalid");
    $("share").disabled =
      $("exportPair").disabled =
      $("shareSet").disabled =
        bad;
    if (bad) {
      $("decision").textContent = "Use a whole age from 0 to 999.";
      $("pairProof").innerHTML = "";
      return;
    }
    for (const t of $("conditions").querySelectorAll("input"))
      f[t.dataset.rulefact] = t.type === "checkbox" ? t.checked : +t.value;
    const { decisions, conflict } = evaluateRules(m, f);
    const active = [...new Set(decisions.filter((x) => x !== "Unspecified"))];
    $("decision").innerHTML =
      `<h2>${conflict ? "Conflict" : active.join(" + ") || "Not specified"} · ${esc(m.action)}</h2>
  ${m.rules.map((r, i) => `<div class="reviewLine"><b>Rule ${i + 1}</b><span>${esc(r.connector + " " + r.condition)}${r.key === "age" ? " (age " + esc(r.op) + " " + r.age + ")" : ""}, ${esc(r.subject + " " + r.verb + " " + r.action)}</span><strong>${decisions[i] === "Unspecified" ? "Doesn’t apply" : decisions[i]}</strong></div>`).join("")}
  <p>${conflict ? "Both outcomes apply. Neither rule overrides the other." : active.length ? "No conflicting rule applies." : "No rule gives an answer for these facts."} ${m.rules.some((r) => r.op === "=" && r.age === f.age) && f.age < 999 ? `<button id="nextAge">Try age ${f.age + 1}</button>` : ""}</p>`;
    if ($("nextAge"))
      $("nextAge").onclick = () => {
        $("conditions").querySelector("[data-rulefact=age]").value = f.age + 1;
        update();
      };
    $("pairProof").innerHTML = proof(
      englishProof(m, f),
      !!$("pairProof").querySelector("[open]"),
    );
  }
  $("conditions").oninput = update;
  update();
}
