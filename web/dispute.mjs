import {
  conflictExample,
  interpret,
  reviewedFacts,
  starters,
  ontario,
} from "./english.mjs";
import { reader, guide, intro, hint } from "./reader.mjs";
import { attachAssistant } from "./suggest.mjs";
import { clausePath, presetState } from "./links.mjs";
import { samples, discover, factsFor, exportProof } from "./ambiguity.mjs";
const esc = (x) =>
  String(x)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const btn = (key, title) => `<button data-dispute="${key}">${title}</button>`;
const oxford =
  '<a href="https://media.ca1.uscourts.gov/pdf.opinions/16-1901P-01A.pdf">O’Connor v. Oakhurst Dairy ↗</a>';
const rogers =
  '<a href="https://www.slaw.ca/2007/08/22/rogers-wins-comma-contract-dispute-with-bell-aliant/">Slaw ↗</a> · <a href="https://crtc.gc.ca/eng/archive/2006/dt2006-45.htm">CRTC 2006-45 ↗</a> · <a href="https://crtc.gc.ca/eng/archive/2007/dt2007-75.htm">CRTC 2007-75, ¶61–70 ↗</a>';
const blank = (k) => ({ raw: samples[k][1], facts: null });
export function disputeUI(proof, toast) {
  let state = { raw: "", facts: null },
    model;
  const $ = (id) => document.getElementById(id);
  function openText(raw) {
    state = { raw, facts: null };
    render();
  }
  function restore(path, payload) {
    if (path === "case/conflict" && !payload) {
      state = { raw: conflictExample, facts: null };
      return;
    }
    if (path === "case/ontario" && !payload) {
      state = { raw: ontario, facts: null };
      return;
    }
    const key = path === "rogers" ? "rogers" : "oxford";
    state = blank(key);
    try {
      if (!payload) {
        if (path !== "ambiguity") state = presetState(path);
        return;
      }

      if (payload.length > 12000) throw Error();
      const { raw, facts } = JSON.parse(decodeURIComponent(payload));
      if (typeof raw !== "string" || raw.length > 800) throw Error();
      state = {
        raw,
        facts:
          facts === null
            ? null
            : interpret(raw)
              ? reviewedFacts(interpret(raw), facts)
              : factsFor(discover(raw), facts),
      };
    } catch {
      toast("Invalid experiment link. Showing the default example.");
    }
  }
  function url() {
    if (state.raw === ontario && state.facts?.holds === true)
      return "case/ontario";
    return clausePath(state);
  }
  function summary() {
    const key = Object.keys(samples).find((k) => samples[k][1] === state.raw);
    const title = key ? samples[key][0] : "Custom clause";
    if (!model) return title;
    if (model.kind === "ruleset")
      return model.rules.length + " rules · " + model.action;
    if (model.kind === "conditional") return model.modal + " · " + model.action;
    if (model.kind === "threshold") return "Frequency comparison";
    const f = state.facts;
    const description =
      model.kind === "timing"
        ? "Notice month " +
          f.notice +
          " · Exit month " +
          f.end +
          " · " +
          (f.written ? "Written notice" : "No written notice")
        : model.fields.filter((k) => f[k]).join(" + ") || "All facts off";
    return title + " · " + description;
  }
  function render() {
    $("preset").innerHTML = "";
    const menu =
      '<select aria-label="More clause examples" id="construction">' +
      Object.entries(samples)
        .map(
          ([k, [name, raw]]) =>
            `<option value="${k}" ${raw === state.raw ? "selected" : ""}>${name}</option>`,
        )
        .join("") +
      '<option value="" disabled>More examples</option></select>';
    $("editor").innerHTML =
      `<div class="ruleBox"><div class="row"><label for="clause">Your rule or contract clause</label><span class="sub" id="length"></span></div>
  <p class="templateHint" id="format">${hint}</p>
  <textarea id="clause" aria-describedby="format length" spellcheck="false">${esc(state.raw)}</textarea>
  <div class="row tools"><span class="sub"></span><div class="actions"><button id="resetFacts" data-dispute="reset">Reset facts</button>${btn("build", "Build a rule")}<button data-dispute="see" class="primary">Review result ↓</button></div></div></div>
  ${intro}
  <div id="assistant"></div><details class="syntax"><summary>What can I type?</summary><p>Try one condition before or after can, may, must, cannot or need not. Use a comma when the subject changes. The reader treats “can” as permission. For two possible groupings, try these patterns.</p><p>Replace the words or durations in these patterns. Use one word per Boolean fact, with underscores for spaces. Inputs outside the grammar are declined.</p><ul>${Object.values(
    samples,
  )
    .map(([n, raw]) => "<li><b>" + n + "</b> · " + esc(raw) + "</li>")
    .join(
      "",
    )}</ul><p>The timing pattern accepts positive month or year counts up to 120 units. A comma can suggest a grouping but does not settle the intended reading. The two candidate interpretations are hypotheses. Check the bracketed readings and facts before using them.</p></details>`;
    $("moreExamples").innerHTML = menu;
    attachAssistant(
      () => state.raw,
      (proposal) => {
        const source = state.raw;
        openText(proposal);
        const note = document.createElement("div");
        note.className = "panel";
        note.textContent =
          "AI proposal · Check against your original — " + source + " ";
        const undo = document.createElement("button");
        undo.textContent = "Restore original";
        undo.onclick = () => openText(source);
        note.append(undo);
        $("editor").append(note);
      },
    );
    $("clause").oninput = (e) => {
      state = { raw: e.target.value, facts: null };
      analyze();
    };
    $("construction").onchange = (e) => {
      if (replaceInput()) load(e.target.value);
      else e.target.value = "";
    };
    analyze();
  }
  function load(k) {
    state = blank(k);
    history.replaceState(
      null,
      "",
      "#" + (k === "rogers" ? "rogers" : "ambiguity"),
    );
    render();
  }
  function analyze() {
    $("construction").value =
      Object.keys(samples).find((k) => samples[k][1] === state.raw) || "";
    const english = interpret(state.raw);
    $("clause").classList.toggle("shortSentence", state.raw.length < 75);
    $("clause").setAttribute(
      "placeholder",
      "If a shipment is late, the buyer may cancel.",
    );
    const input = $("clause");
    const sample = $("construction").value;
    $("length").textContent = state.raw.length + " / 800";
    $("resetFacts").hidden = !english && !sample;
    const empty = !state.raw.trim();
    const review = document.querySelector('[data-dispute="see"]');
    review.disabled = empty;
    review.textContent = "Review result ↓";
    document.querySelector(".templateHint").innerHTML = sample
      ? "<b>Compare two possible readings of this clause.</b>Keep the sentence structure when editing. Each example uses a specific pattern."
      : hint;
    document.querySelector("#editor .tools .sub").textContent = sample
      ? "Edit one clause, then review the two proposed readings."
      : "Use the same person and action on each line. Up to six rules.";

    input.style.height = "auto";
    input.style.height = input.scrollHeight + 2 + "px";
    if (english) {
      model = english;
      state.facts = reviewedFacts(model, state.facts);
      reader(model, state, proof);
      return;
    }
    try {
      if (state.raw.length > 800) throw Error();
      model = discover(state.raw);
      state.facts = factsFor(model, state.facts);
    } catch (e) {
      model = null;
      $("share").disabled = true;
      review.textContent = empty ? "Review result ↓" : "Review issue ↓";
      guide(state.raw, openText);
      return;
    }
    $("resetFacts").hidden = false;
    const m = model,
      f = state.facts,
      t = m.kind === "timing";
    const note =
      t && m.first === 60 && m.renew === 60 && m.lead === 12
        ? `<p><b>Case background</b> · The preset paraphrases §8.1. This simplified timing model compares the anytime reading from 2006 with the term-end reading supported by the French version in 2007. The CRTC separately found it lacked jurisdiction over the NB Power pole obligations. These are hypothetical months, not the historical dates. ${rogers}</p>`
        : m.oxford
          ? `<p><b>Case background</b> · This fragment isolates the disputed list ending in ${oxford}. Assume covered goods and no other exemptions. Test a driver who distributes goods without packing them.</p>`
          : "";
    const controls = t
      ? ["notice", "end"]
          .map(
            (k, i) =>
              `<label>${i ? "Termination month" : "Notice month"} <input type="number" min="0" max="9999" data-input="${k}" required value="${f[k]}"></label>`,
          )
          .join("")
      : "";
    const toggles = Object.keys(f)
      .filter((k) => typeof f[k] === "boolean")
      .map(
        (k) =>
          `<label><input type="checkbox" data-input="${esc(k)}" ${f[k] ? "checked" : ""}> ${t ? "Written notice" : esc(k)}</label>`,
      )
      .join("");
    $("output").innerHTML =
      `<div class="hero"><div class="banner"><div><div class="kicker">Two proposed readings · ${m.kind}</div><h2>${m.question}</h2></div></div>
  <div class="content"><p>${esc(m.explain)}</p><div class="grid alternatives">${m.readings.map((reading, i) => `<div class="verdict"><span class="kicker">${i ? "B" : "A"} · ${t ? (i ? "Term end" : "Any time") : "Reading " + (i + 1)}</span><h3>${esc(m.brackets?.[i] || reading)}</h3>${m.brackets ? '<p class="sub">' + esc(reading) + "</p>" : ""}<div id="out${i}"></div></div>`).join("")}</div>
  <div class="facts" id="scenario">${controls + toggles}</div>
  <div id="outcome" aria-live="polite"></div><div class="actions">${t ? (m.equivalent ? "" : btn("witness", "Off boundary")) + btn("control", "Term end") + btn("short", "Insufficient notice") : m.diff.length ? btn("witness", "Show a disagreement") + (m.rows.some((r) => r.left === r.right) ? btn("control", "Show agreement") : "") : ""}
  <button data-do="leanfile" class="primary" id="exportPair">Download .lean</button>${btn("share", "Share case")}</div></div></div>
  <section class="panel"><h2>When does the answer change?</h2><p>${t ? (m.equivalent ? "Both readings agree for all months. Every month after sufficient notice is a term boundary." : `Exactly when written notice is at least ${m.lead} months ahead and the proposed exit is outside a term boundary. The theorem covers all nonnegative whole months.`) : `${m.diff.length} of ${m.rows.length} independent Boolean combinations differ. ${m.diff.length ? "The theorem characterizes the full set below." : "The two groupings are equivalent in this model."}`}</p>
  ${t ? "" : table(m)}${note}
  <p class="sub">Browser results compare the declared models. Lean can check the mathematical result. Neither determines the intended legal meaning.</p></section><div id="pairProof"></div>`;
    $("scenario").oninput = update;
    update();
  }
  function table(m) {
    return (
      '<div class="scroll"><table><thead><tr>' +
      m.fields.map((k) => "<th>" + esc(k) + "</th>").join("") +
      "<th>A</th><th>B</th><th>Try</th></tr></thead><tbody>" +
      m.rows
        .map(
          (r, i) =>
            '<tr class="' +
            (r.left !== r.right ? "changed" : "") +
            '">' +
            [...Object.values(r.facts), r.left, r.right]
              .map((v) => "<td>" + (v ? "Yes" : "No") + "</td>")
              .join("") +
            "<td>" +
            btn("row" + i, "Load") +
            "</td></tr>",
        )
        .join("") +
      "</tbody></table></div>"
    );
  }
  function update() {
    const inputs = [...$("scenario").querySelectorAll("input")];
    const bad = inputs.some((t) => !t.checkValidity());
    $("share").disabled = $("exportPair").disabled = bad;
    if (bad) {
      $("outcome").textContent = "Use whole months from 0 to 9999.";
      $("pairProof").innerHTML = $("out0").innerHTML = $("out1").innerHTML = "";
      return;
    }
    const f = (state.facts = Object.fromEntries(
      inputs.map((t) => [
        t.dataset.input,
        t.type === "checkbox" ? t.checked : +t.value,
      ]),
    ));
    const [a, b] = model.evaluate(f),
      t = model.kind === "timing";
    [a, b].forEach(
      (v, i) =>
        ($("out" + i).innerHTML =
          `<span class="pill ${v ? "supported" : "opposed"}">${v ? "Yes" : "No"}</span>`),
    );
    let why = "";
    if (t) {
      const { notice, end, written } = f;
      why = !written
        ? "Written notice is missing."
        : end < notice
          ? "The proposed exit precedes the notice."
          : end - notice < model.lead
            ? "The notice period is too short."
            : `Month ${end} ${model.boundary(end) ? "is" : "is not"} a term end.`;
    }
    $("outcome").innerHTML =
      "<b>" +
      (a === b
        ? "Same answer for this case."
        : "Different answers for this case.") +
      "</b> " +
      why;
    $("pairProof").innerHTML = proof(
      exportProof(model, f),
      !!$("pairProof").querySelector("details[open]"),
    );
  }
  function replaceInput() {
    return (
      !state.raw.trim() ||
      state.raw === conflictExample ||
      [...starters, ...Object.values(samples)].some(
        ([, text]) => text === state.raw,
      ) ||
      confirm("Replace your text with an example?")
    );
  }
  function act(k) {
    if ((k === "conflict" || k.startsWith("start")) && !replaceInput()) return;
    if (k === "build") {
      if (!$("builder")) {
        if (state.raw && !confirm("Start a new rule and replace this text?"))
          return;
        openText("");
      }
      $("guide").hidden = false;
      $("builder").elements.condition.focus();
      return;
    }
    if (k === "conflict") return openText(conflictExample);
    if (k.startsWith("start")) return openText(starters[+k.slice(5)][1]);
    if (k === "see") {
      $("output").tabIndex = -1;
      $("output").focus({ preventScroll: true });
      return $("output").scrollIntoView();
    }
    if (k === "share") {
      if (!$("share").disabled) $("share").click();
      return;
    }
    if (k === "reset") {
      if (!model) return;
      state.facts = null;
      analyze();
      return;
    }
    if (k === "rogers" || k === "oxford") return load(k);
    if (k.startsWith("row")) state.facts = model.rows[+k.slice(3)].facts;
    else if (k === "witness")
      state.facts = model.initial || model.diff[0].facts;
    else if (k === "control")
      state.facts =
        model.control || model.rows.find((r) => r.left === r.right).facts;
    else if (k === "short")
      state.facts = {
        ...model.control,
        notice: model.control.end - model.lead + 1,
      };
    analyze();
    if (k.startsWith("row")) $("output").scrollIntoView();
  }
  return { render, restore, url, act, summary, openText };
}
