// Interpret one condition as an explicit assumption. Never infer a converse.
export const ontario = "If you live in ontario you can eat chocolate.";
export const starters = [
  ["Permission", ontario],
  ["Duty", "When a report is late, the manager must notify the board."],
  ["Prohibition", "Visitors cannot enter the lab unless they have a pass."],
  ["Vague word", "This is rare."],
];
const forms = {
  can: "Permitted",
  may: "Permitted",
  "is allowed to": "Permitted",
  "are allowed to": "Permitted",
  must: "Required",
  "has to": "Required",
  "have to": "Required",
  "is required to": "Required",
  "are required to": "Required",
  cannot: "Forbidden",
  "can't": "Forbidden",
  "can not": "Forbidden",
  "must not": "Forbidden",
  "may not": "Forbidden",
  "is not allowed to": "Forbidden",
  "are not allowed to": "Forbidden",
  "need not": "Excused",
  "does not have to": "Excused",
  "do not have to": "Excused",
};
const marker = new RegExp(
  "\\b(" +
    Object.keys(forms)
      .sort((a, b) => b.length - a.length)
      .join("|") +
    ")\\b",
  "i",
);
const clean = (s) =>
  s.trim().replace(/\s+/g, " ").replace(/[’]/g, "'").replace(/[.]$/, "");
const safe = (s) =>
  !!s &&
  s.length <= 120 &&
  /^[\p{L}\p{N}][\p{L}\p{N} _'%-]*$/u.test(s) &&
  !marker.test(s) &&
  !/\b(and|or|unless|if|then|only|but|except|when|provided|otherwise|until|whenever)\b/i.test(
    s,
  );
function parts(raw) {
  const text = clean(raw);
  if (text.length > 400) return;
  const m = marker.exec(text);
  if (!m) return;
  const verb = m[0].toLowerCase(),
    modal = forms[verb];
  let subject = text.slice(0, m.index).trim(),
    action = text.slice(m.index + verb.length).trim(),
    condition,
    connector;
  const leading = subject.match(
    /^(if and only if|only if|if|when|unless|provided that) (.+)$/i,
  );
  if (leading) {
    connector = leading[1].toLowerCase();
    const split =
      leading[2].match(/^(.+?)(?:, *(?:then )?| then )(.+)$/i) ||
      leading[2].match(/^(.+) (you|they|we|i|he|she|it)$/i);
    if (!split) return;
    [, condition, subject] = split;
  } else {
    const trailing = action.match(
      /^(.+?),? (if and only if|only if|if|when|unless|provided that) (.+)$/i,
    );
    if (!trailing) return;
    [, action, connector, condition] = trailing;
    connector = connector.toLowerCase();
  }
  if (
    ![subject, condition, action].every(safe) ||
    /^(not|never|no)\b/i.test(action) ||
    /\b(no|not|never|nobody|neither)\b/i.test(subject)
  )
    return;
  if (
    ["only if", "if and only if"].includes(connector) &&
    modal !== "Permitted"
  )
    return;
  return { subject, action, condition, connector, modal, verb };
}
function single(raw) {
  if (typeof raw !== "string" || raw.length > 800) return;
  const vague = clean(raw).match(
    /^(.{1,72}) (?:is|are) (rare|uncommon|frequent|common|likely|unlikely)$/i,
  );
  if (vague && safe(vague[1]))
    return {
      kind: "threshold",
      subject: vague[1],
      word: vague[2].toLowerCase(),
      low: /^(rare|uncommon|unlikely)$/i.test(vague[2]),
      initial: { a: 1, b: 5, rate: 3 },
    };
  const p = parts(raw);
  if (!p) return;
  const { connector: c, modal: m } = p;
  const outcomes =
    c === "only if"
      ? ["Forbidden", "Unspecified"]
      : c === "if and only if"
        ? ["Forbidden", "Permitted"]
        : c === "unless"
          ? [m, "Unspecified"]
          : ["Unspecified", m];
  const extra =
    m === "Permitted"
      ? "Forbidden"
      : m === "Required"
        ? "Excused"
        : m === "Forbidden"
          ? "Permitted"
          : "Required";
  const alternative = outcomes.map((v) =>
    v === "Unspecified" ? (c === "only if" ? "Permitted" : extra) : v,
  );
  return {
    ...p,
    kind: "conditional",
    outcomes,
    alternative,
    initial: { holds: c !== "unless" },
  };
}
export function reviewedFacts(m, f) {
  if (!f) return { ...m.initial };
  return Object.fromEntries(
    Object.keys(m.initial).map((k) => {
      const x = f[k];
      if (
        typeof x !== typeof m.initial[k] ||
        (typeof x === "number" &&
          (!Number.isInteger(x) || x < 0 || x > (k === "age" ? 999 : 100)))
      )
        throw Error("Invalid fact");
      return [k, x];
    }),
  );
}
export function threshold(m, f, n) {
  return m.low ? f.rate < n : f.rate >= n;
}
const outcome = (v) => "." + v.toLowerCase();
export function englishProof(m, f) {
  if (m.kind === "ruleset") return ruleProof(m, f);
  const head =
    "import Std\n\n-- Check these assumptions against the original sentence.\n";
  if (m.kind === "threshold") {
    const op = m.low ? "<" : "≥";
    return (
      head +
      `-- Proposed definitions of ${m.word}, using whole percentages.
def readingA (rate : Nat) : Prop := rate ${op} ${f.a}
def readingB (rate : Nat) : Prop := rate ${op} ${f.b}
theorem selected : (${threshold(m, f, f.a) ? "" : "¬ "}readingA ${f.rate}) ∧ (${threshold(m, f, f.b) ? "" : "¬ "}readingB ${f.rate}) := by
  unfold readingA readingB
  decide
theorem difference (r : Nat) : (¬ (readingA r ↔ readingB r)) ↔
    (${Math.min(f.a, f.b)} ≤ r ∧ r < ${Math.max(f.a, f.b)}) := by
  unfold readingA readingB
  omega`
    );
  }
  const fn = (name, arr) =>
    "def " +
    name +
    " (condition : Bool) : Decision := if condition then " +
    outcome(arr[1]) +
    " else " +
    outcome(arr[0]);
  const diff = m.outcomes.findIndex((v, i) => v !== m.alternative[i]);
  return (
    head +
    `-- Actor: ${m.subject}
-- Action: ${m.action}
-- Condition: ${m.condition}
-- Unspecified means this rule gives no decision.
inductive Decision where
  | permitted | forbidden | required | excused | unspecified
  deriving DecidableEq

${fn("stated", m.outcomes)}
${fn("withAddedAssumption", m.alternative)}

theorem selected : stated ${f.holds} = ${outcome(m.outcomes[+f.holds])} := by decide
theorem comparison (c : Bool) :
    ${diff < 0 ? "stated c = withAddedAssumption c" : "(stated c ≠ withAddedAssumption c) ↔ c = " + Boolean(diff)} := by
  cases c <;> decide`
  );
}

export const conflictExample =
  "If you dance rap, you can enter.\nIf you are 18 you cannot.";
const same = (a, b) => a.toLowerCase() === b.toLowerCase();
export function inspectRules(raw) {
  const lines = raw
    .split(/(?:\.(?=\s|$)|[\n;])/)
    .map((x) => x.trim())
    .filter(Boolean);
  const rules = lines.map(single);
  const issue = (i, message, action) => ({ lines, rules, i, message, action });
  if (lines.length > 6) return issue(6, "Test up to six rules together.");
  for (const [i, r] of rules.entries()) {
    const first = rules[0];
    if (!r) {
      const line = clean(lines[i]);
      const modal = marker.exec(line);
      if (modal && modal.index + modal[0].length === line.length) {
        const candidate = first && single(line + " " + first.action);
        if (candidate && same(candidate.subject, first.subject))
          return issue(
            i,
            "The action after “" + modal[0] + "” is missing.",
            first.action,
          );
        return issue(i, "Add the action after “" + modal[0] + "”.");
      }
      if (line.endsWith("?"))
        return issue(
          i,
          "This looks like a question. Enter the rule you want to test, then change the facts to see whether it applies.",
        );
      if (/\bshall\b/i.test(line))
        return issue(
          i,
          "“Shall” needs interpretation. Use “must” only if you mean a duty. Keep any conditions or exceptions.",
        );
      if (/\b(and|or)\b/i.test(line))
        return issue(
          i,
          "The reader tests one condition at a time. For a compound condition, use one label for the whole requirement. Splitting “and” into separate rules changes its meaning.",
        );
      if (modal && !/\b(if|unless|when|provided)\b/i.test(line))
        return issue(
          i,
          "This looks like an unconditional rule. For a duty, use Test a claim and enter “Must [action].” Keep track of who owes the duty. Don’t invent a condition.",
        );
      return issue(i, "This line doesn’t match a rule template.");
    }
    if (r.kind !== "conditional")
      return issue(i, "Test a frequency word separately.");
    if (!same(r.subject, first.subject) || !same(r.action, first.action))
      return issue(
        i,
        "Use the same person and action in every rule to check for conflicts.",
      );
  }
  if (lines.length < 2) return issue(0, "Choose a template to start.");
  const initial = {},
    labels = {},
    keys = new Map();
  for (const r of rules) {
    const match =
      /^you are (exactly |at least |under |over |at most )?(\d{1,3})(?: years? old)?$/i.exec(
        r.condition,
      );
    if (match && same(r.subject, "you")) {
      r.key = "age";
      r.age = Number(match[2]);
      r.op =
        { "at least": "≥", under: "<", over: ">", "at most": "≤" }[
          match[1]?.trim().toLowerCase()
        ] || "=";
      initial.age ??= r.age;
      labels.age = "Age in years";
    } else {
      const key = r.condition.toLowerCase();
      // Independent switches cannot faithfully represent explicit opposites.
      const opposite = key.startsWith("not ") ? key.slice(4) : "not " + key;
      if (keys.has(opposite))
        return issue(
          rules.indexOf(r),
          "These conditions look like opposites. Independent switches could make both true. Use one condition and test its opposite with “unless” if that preserves the meaning.",
        );
      if (!keys.has(key)) keys.set(key, "fact" + keys.size);
      r.key = keys.get(key);
      initial[r.key] ??= r.initial.holds;
      labels[r.key] = r.condition;
    }
  }
  return { kind: "ruleset", rules, labels, initial, action: rules[0].action };
}
export function interpret(raw) {
  if (typeof raw !== "string" || raw.length > 800) return;
  const m = /[\n;]/.test(raw.trim()) ? undefined : single(raw);
  if (m) return m;
  const group = inspectRules(raw);
  if (group.kind) return group;
}
export function evaluateRules(m, f) {
  const decisions = m.rules.map((r) => {
    const x = f[r.key],
      n = r.age;
    const holds =
      r.key === "age"
        ? { "=": x === n, "≥": x >= n, "≤": x <= n, "<": x < n, ">": x > n }[
            r.op
          ]
        : x;
    return r.outcomes[+holds];
  });
  const has = (v) => decisions.includes(v);
  const conflict =
    (has("Forbidden") && (has("Permitted") || has("Required"))) ||
    (has("Required") && has("Excused"));
  return { decisions, conflict };
}
function ruleProof(m, f) {
  const keys = Object.keys(m.initial);
  const params = keys
    .map((k) => "(" + k + " : " + (k === "age" ? "Nat" : "Bool") + ")")
    .join(" ");
  const args = keys.map((k) => f[k]).join(" ");
  const list = (v) => (v === "Unspecified" ? "[]" : "[" + outcome(v) + "]");
  const body = m.rules
    .map(
      (r) =>
        "(if " +
        (r.key === "age" ? "age " + r.op + " " + r.age : r.key) +
        " then " +
        list(r.outcomes[1]) +
        " else " +
        list(r.outcomes[0]) +
        ")",
    )
    .join(" ++\n  ");
  const { decisions, conflict } = evaluateRules(m, f);
  return `import Std

-- ${m.rules[0].subject} · ${m.action}
${keys.map((k) => "-- " + k + " = " + m.labels[k]).join("\n")}
inductive Decision where
  | permitted | forbidden | required | excused
  deriving DecidableEq, BEq

def active ${params} : List Decision :=
  ${body}

def clashes (ds : List Decision) : Bool :=
  (ds.contains .forbidden && (ds.contains .permitted || ds.contains .required)) ||
  (ds.contains .required && ds.contains .excused)

theorem selected : active ${args} = [${decisions
    .filter((x) => x !== "Unspecified")
    .map(outcome)
    .join(", ")}] ∧
    clashes (active ${args}) = ${conflict} := by decide`;
}
