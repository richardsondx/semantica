// One obligation, ordered defaults, positive and negative Boolean guards,
// and comparisons of nonnegative integers with fixed constants.
export const examples = [
  [
    "Emergency reporting",
    "Must file a report.\nIf exempt, need not file a report.\nIf emergency, must file a report.",
    "Must file a report.\nIf emergency, must file a report.\nIf exempt, need not file a report.",
  ],
  [
    "Vacation threshold",
    "If months >= 60, must grant three weeks.",
    "If months >= 72, must grant three weeks.",
  ],
  [
    "Missing exception",
    "Must check ID.\nIf accompanied and age < 18, need not check ID.",
    "Must check ID.",
  ],
  [
    "Tied priorities",
    "If flagged, must request review.\nIf cleared, need not request review.",
    "[1] If flagged, must request review.\n[1] If cleared, need not request review.",
  ],
  [
    "Equivalent rewrite",
    "If age >= 18, must verify identity.",
    "If age > 17, must verify identity.",
  ],
  ["Blank policy", "", ""],
];
export const labels = {
  supported: "Required",
  opposed: "Excused",
  unknown: "No rule",
  conflict: "Conflict",
};
const ops = {
  ">": (x, y) => x > y,
  "<": (x, y) => x < y,
  ">=": (x, y) => x >= y,
  "<=": (x, y) => x <= y,
  "=": (x, y) => x === y,
};
function parse(text, side, model) {
  const rules = [];
  if (text.length > 1800) throw Error(side + " exceeds 1,800 characters.");
  for (const [i, line] of text.split("\n").entries()) {
    if (!line.trim()) continue;
    const fail = (reason) => {
      throw Error(side + " · line " + (i + 1) + " — " + reason);
    };
    const match = line
      .trim()
      .toLowerCase()
      .match(
        /^(?:\[(\d{1,2})\]\s*)?(?:if (.+?),\s*)?(must|need not) ([a-z][a-z0-9 -]{0,60})\.?$/,
      );
    if (!match) fail("Use “Must file.” or “If exempt, need not file.”");
    const [, rank, conditions, verb, raw] = match;
    const action = raw.trim().replace(/ +/g, " ");
    if (
      /\b(if|and|or|when|unless|except|must|not|may|never|provided|until|but|only|whenever|otherwise)\b/.test(
        action,
      )
    )
      fail(
        "Use one positive action. Put conditions first. “Need not” means excused, not prohibited.",
      );
    if (model.action && action !== model.action)
      fail("Use the same action everywhere (“" + model.action + "”).");
    model.action = action;
    const guards = (conditions ? conditions.split(/ +and +/) : []).map((s) => {
      const g = s
        .trim()
        .match(
          /^(not +)?([a-z][a-z0-9_]{0,29})(?: *(>=|<=|=|>|<) *(\d{1,8}))?$/,
        );
      if (!g || (g[1] && g[3]))
        fail(
          "Use facts like exempt, not exempt, or age >= 18. Join with “and”.",
        );
      const [, neg, key, op, n] = g;
      const type = op ? "number" : "boolean";
      if (model.fields.has(key) && model.fields.get(key).type !== type)
        fail(key + " cannot be both a number and a yes/no fact.");
      if (!model.fields.has(key))
        model.fields.set(key, { type, cuts: new Set([0]) });
      if (op) for (const v of [+n, +n + 1]) model.fields.get(key).cuts.add(v);
      return { key, op, n: +n, sign: !neg };
    });
    if (guards.length > 8) fail("Use at most eight conditions per rule.");
    rules.push({
      id: rules.length + 1,
      rank: rank === undefined ? rules.length + 1 : +rank,
      positive: verb === "must",
      guards,
      line: line.trim(),
    });
    if (rules.length > 8) fail("Use up to eight rules per policy.");
  }
  if (!rules.length) throw Error(side + " is empty. Add a rule to begin.");
  return rules;
}
export function resolve(rules, facts) {
  const active = rules.filter((r) =>
    r.guards.every((g) =>
      g.op ? ops[g.op](facts[g.key], g.n) : facts[g.key] === g.sign,
    ),
  );
  const top = Math.max(...active.map((r) => r.rank));
  const winners = active.filter((r) => r.rank === top);
  const status = !active.length
    ? "unknown"
    : winners.some((r) => r.positive !== winners[0].positive)
      ? "conflict"
      : winners[0].positive
        ? "supported"
        : "opposed";
  return { active, winners, status };
}
export function analyze(a, b = a) {
  const model = { fields: new Map() };
  model.a = parse(a, "Original", model);
  model.b = parse(b, "Revision", model);
  let rows = [{}];
  for (const [key, f] of model.fields) {
    const values =
      f.type === "boolean" ? [false, true] : [...f.cuts].sort((x, y) => x - y);
    if (rows.length * values.length > 4096)
      throw Error(
        "More than 4,096 combinations. Reduce the facts or thresholds.",
      );
    rows = rows.flatMap((row) => values.map((v) => ({ ...row, [key]: v })));
  }
  const weight = (x) => Object.values(x).filter(Boolean).length;
  model.rows = rows
    .sort((x, y) => weight(x) - weight(y))
    .map((facts) => {
      const original = resolve(model.a, facts).status,
        revised = resolve(model.b, facts).status;
      return { facts, original, revised, changed: original !== revised };
    });
  model.diff = model.rows.filter((r) => r.changed);
  return model;
}
const list = (xs) => "[" + xs.join(", ") + "]";
export function lean(model, facts, single = false) {
  const fields = [...model.fields];
  const variable = (k) => "x" + fields.findIndex(([key]) => key === k);
  const args = fields
    .map(
      ([k, f]) =>
        "(" +
        variable(k) +
        " : " +
        (f.type === "boolean" ? "Bool" : "Nat") +
        ")",
    )
    .join(" ");
  const names = fields.map(([k]) => variable(k)).join(" ");
  const values = fields.map(([k]) => facts[k]).join(" ");
  const guard = (g) =>
    g.op
      ? "decide (" + variable(g.key) + " " + g.op + " " + g.n + ")"
      : (g.sign ? "" : "!") + variable(g.key);
  function policy(rs, name) {
    const edges = rs.flatMap((r) =>
      rs
        .filter((s) => r.rank > s.rank)
        .map((s) => "(" + r.id + ", " + s.id + ")"),
    );
    const rules = rs.map(
      (r) =>
        "⟨" +
        r.id +
        ", .defaultRule, [⟨" +
        r.id +
        ", true⟩], ⟨" +
        (rs.length + 1) +
        ", " +
        r.positive +
        "⟩⟩",
    );
    const checks = rs.map(
      (r) =>
        "⟨" + r.id + ", " + (r.guards.map(guard).join(" && ") || "true") + "⟩",
    );
    return (
      rs.map((r) => "-- " + r.line).join("\n") +
      "\ndef " +
      name +
      " " +
      args +
      " : Status :=\n  resolve ⟨" +
      list(checks) +
      ",\n    " +
      list(rules) +
      ",\n    " +
      list(edges) +
      ", ⟨" +
      (rs.length + 1) +
      ", true⟩⟩\n\n" +
      "example : " +
      name +
      " " +
      values +
      " = ." +
      resolve(rs, facts).status +
      " := by decide\n\n"
    );
  }
  let out =
    "import LawLib.Reasoning\nopen LawLib.Defeasible\nset_option maxRecDepth 4096\nset_option maxHeartbeats 4000000\n\n-- Obligation to " +
    model.action +
    "\n" +
    fields.map(([k]) => "-- " + variable(k) + " = " + k + "\n").join("") +
    policy(model.a, "originalPolicy");
  if (single) return out;
  out += policy(model.b, "revisedPolicy");
  if (model.diff.length) {
    const witness = fields.map(([k]) => model.diff[0].facts[k]).join(" ");
    out +=
      "theorem changed : originalPolicy " +
      witness +
      " ≠ revisedPolicy " +
      witness +
      " := by decide\n";
  } else if (
    fields.length <= 4 &&
    fields.every(([, f]) => f.type === "boolean")
  ) {
    out +=
      "theorem same " +
      args +
      " : originalPolicy " +
      names +
      " = revisedPolicy " +
      names +
      " := by\n  " +
      fields.map(([k]) => "cases " + variable(k) + " <;> ").join("") +
      "decide\n";
  }
  return out;
}

// For a fixed Boolean antecedent the remaining facts are universally quantified.
export function property(m, key, value, expected) {
  const witness = m.rows.find(
    (r) => (!key || r.facts[key] === value) && r.original !== expected,
  );
  if (witness) return { witness };
  const fields = [...m.fields];
  if (fields.some(([, f]) => f.type !== "boolean") || fields.length > 4)
    return {};
  const xs = fields.map(([k], i) => (k === key ? String(value) : "x" + i));
  const vars = xs.filter((x) => x.startsWith("x"));
  const args = vars.map((x) => "(" + x + " : Bool)").join(" ");
  return {
    theorem:
      "theorem obligation_property " +
      args +
      " : originalPolicy " +
      xs.join(" ") +
      " = ." +
      expected +
      " := by\n  " +
      vars.map((x) => "cases " + x + " <;> ").join("") +
      "decide\n",
  };
}
