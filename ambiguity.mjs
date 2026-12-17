// A bounded candidate generator, independent of the certificate pipeline.
// Only whole inputs matching a supported construction are interpreted.
export const samples = {
  oxford: ["Oxford comma", "Packing for shipment or distribution."],
  rogers: [
    "Rogers v. Bell Aliant",
    "This agreement continues for five years, and thereafter for successive five year terms, unless terminated by one year prior notice in writing.",
  ],
  grouping: ["AND / OR", "Registered and insured or exempt."],
  modifier: ["Modifier", "Licensed drivers and mechanics."],
  negation: ["Negation", "Not signed and witnessed."],
  exception: ["Exception", "Approved or urgent unless suspended."],
  quantifier: ["Quantifiers", "Every reviewer verified a document."],
  equivalent: ["Same outcome", "Registered and verified or registered."],
};
const operators = { and: "&&", or: "||", not: "!" };
const op = (left, operator, right) => [operator, left, right];
const both = (a, b) => op(a, "and", b),
  either = (a, b) => op(a, "or", b),
  no = (a) => ["not", a];
function expression(tree, atom, ops) {
  if (typeof tree === "string") return atom(tree);
  const [name, a, b] = tree;
  const left = expression(a, atom, ops);
  return name === "not"
    ? "(" + ops.not + left + ")"
    : "(" + left + " " + ops[name] + " " + expression(b, atom, ops) + ")";
}
const run = (t, f) =>
  typeof t === "string"
    ? f[t]
    : t[0] === "not"
      ? !run(t[1], f)
      : t[0] === "and"
        ? run(t[1], f) && run(t[2], f)
        : run(t[1], f) || run(t[2], f);
function pair(kind, question, a, b, explain, options = {}) {
  const fields = [];
  for (const t of [a, b])
    expression(
      t,
      (k) => {
        if (!fields.includes(k)) fields.push(k);
        return k;
      },
      operators,
    );
  const evaluate = (f) => [run(a, f), run(b, f)];
  const rows = Array.from({ length: 2 ** fields.length }, (_, bits) => {
    const facts = Object.fromEntries(
      fields.map((k, i) => [k, !!(bits & (1 << i))]),
    );
    const [left, right] = evaluate(facts);
    return {
      facts,
      left,
      right,
      weight: Object.values(facts).filter(Boolean).length,
    };
  }).sort((a, b) => a.weight - b.weight);
  const diff = rows.filter((r) => r.left !== r.right);
  const render = (t) =>
    expression(t, (k) => k, { and: "AND", or: "OR", not: "NOT " });
  return {
    kind,
    question,
    a,
    b,
    fields,
    rows,
    diff,
    evaluate,
    explain,
    readings: [render(a), render(b)],
    ...options,
  };
}
const numbers =
  "zero one two three four five six seven eight nine ten eleven twelve".split(
    " ",
  );
function quantity(raw, units) {
  const [word, figure] = raw.replaceAll(/[()]/g, "").split(" ");
  const n = Number(word) || numbers.indexOf(word);
  if (!(n >= 1 && n <= 120) || (figure && Number(figure) !== n))
    throw Error("Use matching positive durations, up to 120 units.");
  return n * (units.startsWith("year") ? 12 : 1);
}
const duration = String.raw`([a-z]+(?: \(\d+\))?|\d{1,3})[ -](years?|months?)`;
const term = new RegExp(
  String.raw`^(?:subject to the termination provisions of this agreement, )?(?:this agreement (?:shall be effective from the date it is made and )?(?:shall continue in force|continues) for (?:a period of )?)?${duration}(?: from the date it is made)?,? and thereafter for successive ${duration} terms,? unless (?:and until )?terminated by ${duration}(?:'s|s')? prior (?:notice in writing|written notice)(?: by either party)?$`,
);
function schedule(m) {
  const first = quantity(m[1], m[2]),
    renew = quantity(m[3], m[4]),
    lead = quantity(m[5], m[6]);
  const boundary = (end) => end >= first && (end - first) % renew === 0;
  const evaluate = ({ notice, end, written }) => {
    const enough = written && end >= notice + lead;
    return [enough, enough && boundary(end)];
  };
  const equivalent = renew === 1 && lead >= first;
  const witness = boundary(lead) && !equivalent ? lead + 1 : lead;
  const same =
    lead <= first ? first : first + Math.ceil((lead - first) / renew) * renew;
  return {
    kind: "timing",
    equivalent,
    first,
    renew,
    lead,
    evaluate,
    boundary,
    question: "Can termination take effect in the selected month?",
    readings: [
      `Any month with at least ${lead} months of prior written notice.`,
      `Only at a term end (month ${first}, ${first + renew}, …) with the same notice.`,
    ],
    explain:
      "Does the notice clause allow an early exit or only prevent renewal? Month 0 is the start. Other grounds for termination are excluded. Both models treat the notice period as a minimum.",
    initial: { notice: 0, end: witness, written: true },
    control: { notice: 0, end: same, written: true },
  };
}
const atom = "([a-z][a-z0-9_]{0,29})";
const grammar = (s) => new RegExp("^" + s + "$");
const forbidden = new Set(
  "and or unless not every an the if except only for".split(" "),
);
export function discover(raw) {
  if (typeof raw !== "string" || raw.length > 800)
    throw Error("Enter one clause of up to 800 characters.");
  const s = raw
    .trim()
    .replace(/^[“"](.+)[”"]$/s, "$1")
    .toLowerCase()
    .replace(/[’‘]/g, "'")
    .replace(/\s+/g, " ")
    .replace(/[.;]$/, "");
  let m = s.match(term);
  if (m) return schedule(m);
  // In a shared prepositional phrase, the second noun may also stand alone.
  m = s.match(/^([a-z]+ing) for ([a-z]+)(,?) or ([a-z]+)$/);
  if (m && ![m[1], m[2], m[4]].some((k) => forbidden.has(k))) {
    const [, act, x, comma, y] = m,
      p = act + " for " + x,
      q = act + " for " + y;
    const standalone =
      y === "distribution"
        ? "distributing goods"
        : y + " as a separate activity";
    const oxford =
      act === "packing" && x === "shipment" && y === "distribution";
    return pair(
      "coordination",
      oxford
        ? "Does the modeled exemption cover this work?"
        : "Does the activity match the phrase?",
      either(p, q),
      either(p, standalone),
      (comma
        ? "The comma suggests a separate activity. Compare that reading against the shared phrase. "
        : "") +
        "Does “for” govern both alternatives, or does the final activity stand on its own? Other list items are held false.",
      {
        oxford,
        initial: { [p]: false, [q]: false, [standalone]: true },
        brackets: [
          act + " for (" + x + " or " + y + ")",
          "(" + p + ") or " + y,
        ],
      },
    );
  }

  const accept = (...words) => words.every((w) => !forbidden.has(w));
  const question = "Is the condition satisfied?";
  m = s.match(grammar(atom + " (and|or) " + atom + " (and|or) " + atom));
  if (m && m[2] !== m[4] && accept(m[1], m[3], m[5])) {
    const [, x, l, y, r, z] = m;
    return pair(
      "grouping",
      question,
      op(op(x, l, y), r, z),
      op(x, l, op(y, r, z)),
      "Group the first two facts or the last two. Repeated names refer to the same fact.",
    );
  }
  m = s.match(grammar("not " + atom + " (and|or) " + atom));
  if (m && accept(m[1], m[3]))
    return pair(
      "negation",
      question,
      op(no(m[1]), m[2], m[3]),
      no(op(m[1], m[2], m[3])),
      "Does “not” apply to just the first fact or to the whole condition?",
    );
  m = s.match(grammar(atom + " (and|or) " + atom + ",? unless " + atom));
  if (m && accept(m[1], m[3], m[4])) {
    const [, x, j, y, z] = m;
    return pair(
      "exception",
      question,
      both(op(x, j, y), no(z)),
      op(x, j, both(y, no(z))),
      "Apply the exception to the whole condition or only to the second fact. Here “unless” means “and not”.",
    );
  }
  m = s.match(grammar(atom + " " + atom + " and " + atom));
  if (m && accept(...m.slice(1))) {
    const [, adj, x, y] = m;
    return pair(
      "modifier",
      "Is this person in a listed group?",
      both(adj, either(x, y)),
      either(both(adj, x), y),
      "Treat the first word as a modifier of both groups or only the first. Membership in either listed group qualifies.",
    );
  }
  m = s.match(grammar("every " + atom + " " + atom + " (?:a|an) " + atom));
  if (m && accept(...m.slice(1))) {
    const [, subject, verb, obj] = m;
    const fact = (i, j) => subject + " " + i + " " + verb + " " + obj + " " + j;
    const [a, b, c, d] = [fact(1, 1), fact(1, 2), fact(2, 1), fact(2, 2)];
    return pair(
      "quantifier",
      question,
      both(either(a, b), either(c, d)),
      either(both(a, c), both(b, d)),
      "Finite model with exactly two subjects and two objects. Each subject may use a different object, or both must use the same one.",
      {
        brackets: [
          "For every " + subject + ", some " + obj,
          "One " + obj + " for every " + subject,
        ],
      },
    );
  }
  throw Error(
    "No supported reading pair. Try one pattern below. This does not establish that the text is unambiguous.",
  );
}
export function factsFor(m, provided) {
  const fallback = m.initial || m.diff[0]?.facts || m.rows[0].facts;
  if (provided == null) return { ...fallback };
  if (Object.keys(provided).length !== Object.keys(fallback).length)
    throw Error("Unexpected facts.");
  return Object.fromEntries(
    Object.keys(fallback).map((k) => {
      const v = provided[k];
      if (
        typeof v !== typeof fallback[k] ||
        (typeof v === "number" && (!Number.isInteger(v) || v < 0 || v > 9999))
      )
        throw Error("Use whole months from 0 to 9999.");
      return [k, v];
    }),
  );
}
export function exportProof(m, f) {
  const head =
    "import Std\n\n-- Two proposed formal readings. The source interpretation is an assumption.\n";
  if (m.kind === "timing") {
    const { first, renew, lead } = m;
    return (
      head +
      `-- Months since the effective date. Notice is modeled as a minimum.
def sufficient (notice finish : Nat) (written : Bool) : Prop :=
  written = true ∧ notice + ${lead} ≤ finish
def termEnd (finish : Nat) : Prop :=
  ${first} ≤ finish ∧ (finish - ${first}) % ${renew} = 0
def anytime (n t : Nat) (w : Bool) := sufficient n t w
def atExpiry (n t : Nat) (w : Bool) := sufficient n t w ∧ termEnd t

theorem exact_difference (n t : Nat) (w : Bool) :
    (¬ (anytime n t w ↔ atExpiry n t w)) ↔
      (w = true ∧ n + ${lead} ≤ t ∧ (t < ${first} ∨ (t - ${first}) % ${renew} ≠ 0)) := by
  unfold anytime atExpiry sufficient termEnd
  by_cases h : w = true <;> simp [h] <;> omega

${m.equivalent ? "theorem equivalent (n t : Nat) (w : Bool) : anytime n t w ↔ atExpiry n t w := by\n  unfold anytime atExpiry sufficient termEnd\n  by_cases h : w = true <;> simp [h] <;> omega" : ""}
${[f, m.initial, m.control]
  .map((row, i) => {
    const [a, b] = m.evaluate(row),
      args = row.notice + " " + row.end + " " + row.written;
    return (
      "theorem " +
      ["selected", m.equivalent ? "firstAllowed" : "witness", "agreementCase"][
        i
      ] +
      " : (" +
      (a ? "" : "¬ ") +
      "anytime " +
      args +
      ") ∧ (" +
      (b ? "" : "¬ ") +
      "atExpiry " +
      args +
      ") := by\n  unfold anytime atExpiry sufficient termEnd\n  decide"
    );
  })
  .join("\n")}
`
    );
  }
  const vars = m.fields.map((_, i) => "x" + i);
  const args = vars.join(" "),
    values = (row) => m.fields.map((k) => row[k]).join(" ");
  const formula = (t) =>
    expression(t, (k) => vars[m.fields.indexOf(k)], operators);
  const table =
    m.diff
      .map(
        ({ facts }) =>
          "(" +
          m.fields.map((k, i) => (facts[k] ? "" : "!") + vars[i]).join(" && ") +
          ")",
      )
      .join(" || ") || "false";
  const [a, b] = m.evaluate(f);
  return (
    head +
    m.fields.map((k, i) => "-- x" + i + " = " + k).join("\n") +
    `
-- An argument unused on one side records a fact outside its scope.
set_option linter.unusedVariables false
def readingA (${args} : Bool) := ${formula(m.a)}
def readingB (${args} : Bool) := ${formula(m.b)}

theorem selected : readingA ${values(f)} = ${a} ∧ readingB ${values(f)} = ${b} := by decide
${m.diff.length ? "theorem witness : readingA " + values(m.diff[0].facts) + " ≠ readingB " + values(m.diff[0].facts) + " := by decide" : ""}
theorem ${m.diff.length ? "exact_difference" : "equivalent"} (${args} : Bool) :
    ${m.diff.length ? "(readingA " + args + " ≠ readingB " + args + ") ↔\n    (" + table + ") = true" : "readingA " + args + " = readingB " + args} := by
  ${vars.map((x) => "cases " + x + " <;> ").join("")}decide
`
  );
}
