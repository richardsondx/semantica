const toggle = (s, k, name) =>
  `<label><input type="checkbox" data-lab="${k}" ${s[k] ? "checked" : ""}> ${name}</label>`;
const day = (s, k, name) =>
  `<label>${name} <input type="number" required min="0" max="40" data-lab="${k}" value="${s[k]}"></label>`;
const status = (s, second) => {
  const due = second ? 35 : 30,
    filed = second ? s.cure : s.filing;
  if (filed >= (second ? 31 : 1) && filed <= due && filed <= s.day)
    return "fulfilled";
  return s.day > due ? "breached" : "active";
};
export function labHTML(s) {
  const menu = ["Must vs may", "Deadlines", "Exceptions"]
    .map(
      (n, i) =>
        `<button data-do="lab-${i}" class="${i === s.lab ? "primary" : ""}">${n}</button>`,
    )
    .join("");
  let body;
  if (s.lab === 0) {
    const title =
      !s.allow && !s.skip
        ? "Invalid model"
        : !s.allow
          ? "Forbidden"
          : s.skip
            ? "Permitted, optional"
            : "Obligatory";
    const detail =
      !s.allow && !s.skip
        ? "KD needs at least one acceptable outcome."
        : !s.allow
          ? s.done
            ? "The action occurred despite the prohibition."
            : "The action is absent from every acceptable outcome."
          : s.skip
            ? "Filing is possible but not required."
            : s.done
              ? "The duty is fulfilled."
              : "The duty holds even though the report was not filed.";
    body = `<h2>Must the agent file a report?</h2><p>Choose which outcomes the policy considers acceptable. Then change what actually happened.</p><div class="facts">${toggle(s, "allow", "Filing is acceptable")}${toggle(s, "skip", "Skipping is acceptable")}${toggle(s, "done", "Actually filed")}</div><hr><h2>${title}</h2><p>${detail}</p><p class="sub">Deontic KD · An obligation holds in every accessible world. Permission needs at least one. The actual world can differ.</p>`;
  } else if (s.lab === 1) {
    const p = status(s, false);
    body = `<h2>Can a remedy erase a missed deadline?</h2><p>File by day 30. If missed, complete a separate remedy on days 31–35. Enter 0 for no event. Future events have no effect yet.</p><div class="facts">${day(s, "day", "Today")}${day(s, "filing", "Filed on")}${day(s, "cure", "Remedy on")}</div><hr><div class="grid"><h3>Original duty · ${p}</h3><h3>Remedy · ${p === "breached" ? status(s, true) : "not triggered"}</h3></div><p>Try day 34 with no filing and a remedy on day 34. The breach stays on record.</p>`;
  } else
    body =
      '<h2>Can an exemption always defeat a duty?</h2><p>Use the current policies from Diff. In the emergency example, switch both facts on and compare which rule takes priority. Download the Lean witness below.</p><p><a href="./#debug" target="_blank" rel="noopener">Open default reporting example in a new tab ↗</a></p>';
  return `<section class="panel"><div class="actions">${menu}</div><hr>${body}</section>`;
}
export function labLean(s) {
  const head = "import LawLib.Reasoning\n";
  if (s.lab === 0)
    return (
      head +
      `open LawLib.Deontic
-- World 0 skips filing. World 1 files.
def filing : KD.Query :=
  ⟨⟨[0,1], fun _ v => if v == 1 then ${s.allow} else ${s.skip}⟩,
    ${s.done ? 1 : 0}, (· == 1)⟩

example : KD.valid filing = ${s.allow || s.skip} := by decide
${
  s.allow || s.skip
    ? `example : KD.obligatory filing = ${s.allow && !s.skip} := by decide
example : KD.permitted filing = ${s.allow} := by decide
example : KD.violated filing = ${s.allow && !s.skip && !s.done} := by decide
example (h : KD.check filing = true) : KD.permitted filing = true :=
  KD.duty_permits filing h`
    : ""
}`
    );
  const opt = (n) => (n ? "some " + n : "none");
  const p = status(s, false);
  return (
    head +
    `open LawLib LawLib.Composition
example : observe ⟨report false false, ${s.day}, ${opt(s.filing)}, ${opt(s.cure)}⟩ =
  (.supported, some .${p}, ${p === "breached" ? "some ." + status(s, true) : "none"}) := by decide`
  );
}
