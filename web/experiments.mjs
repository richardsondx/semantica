// Closed finite models. Labels are display-only and appear solely in Lean comments.
export const paths = [
  "lab",
  "deadlines",
  "exceptions",
  "causal",
  "modal",
  "epistemic",
  "counterfactual",
  "spatial",
  "probabilistic",
];
export const titles = [
  "Must vs may",
  "Deadlines",
  "Exceptions",
  "Causation",
  "Possibility",
  "Knowledge",
  "What if?",
  "Boundaries",
  "Probability",
];
export const families = [
  "Deontic",
  "Temporal",
  "Defeasible",
  "Causal",
  "Modal",
  "Epistemic",
  "Counterfactual",
  "Spatial",
  "Probabilistic",
];
export const menu = (i) =>
  '<div class="families">' +
  titles
    .map(
      (name, j) =>
        `<button aria-label="${name}" data-do="lab-${j}" aria-pressed="${i === j}"><small>${families[j]}</small>${name}</button>`,
    )
    .join("") +
  "</div>";
const ids = [0, 1, 2],
  letters = ["A", "B", "C"];
const worlds = (labels, truth) =>
  Object.fromEntries(
    ids.flatMap((i) => [
      ["name" + i, labels[i]],
      ["yes" + i, truth.includes(i)],
    ]),
  );
const event = {
  ...worlds(["Online", "Backup", "Outage"], [0, 1]),
  claim: "Service is available",
  here: 0,
};
export const presets = {
  causal: [
    [
      "Backup power",
      {
        a: "Main power",
        b: "Generator",
        claim: "Lights on",
        x: true,
        y: true,
        cause: 0,
        t0: false,
        t1: true,
        t2: true,
        t3: true,
      },
    ],
    [
      "Two approvals",
      {
        a: "Manager signed",
        b: "Auditor signed",
        claim: "Request approved",
        x: true,
        y: true,
        cause: 1,
        t0: false,
        t1: false,
        t2: false,
        t3: true,
      },
    ],
  ],
  modal: [
    [
      "Service continuity",
      {
        ...event,
        system: 0,
        e00: true,
        e01: true,
        e02: false,
        e10: false,
        e11: true,
        e12: true,
        e20: false,
        e21: false,
        e22: true,
      },
    ],
    [
      "All routes",
      {
        ...worlds(["Ferry", "Train", "Road"], [0, 2]),
        claim: "Route open",
        here: 1,
        system: 3,
        e00: true,
        e01: true,
        e02: true,
        e10: true,
        e11: true,
        e12: true,
        e20: true,
        e21: true,
        e22: true,
      },
    ],
  ],
  epistemic: [
    [
      "Receipt pending",
      {
        ...worlds(["Received", "In transit", "Lost"], [0]),
        claim: "Report arrived",
        here: 0,
        mode: 0,
        g0: 0,
        g1: 0,
        g2: 1,
        p0: true,
        p1: false,
        p2: false,
      },
    ],
    [
      "Mistaken belief",
      {
        ...worlds(["Genuine", "Forged", "Expired"], [0]),
        claim: "Pass is valid",
        here: 1,
        mode: 1,
        g0: 0,
        g1: 0,
        g2: 1,
        p0: true,
        p1: false,
        p2: false,
      },
    ],
  ],
  counterfactual: [
    [
      "Earlier dispatch",
      {
        ...worlds(["Normal traffic", "Road closure", "Late start"], [0]),
        claim: "Delivery on time",
        condition: "Left earlier",
        c0: true,
        c1: true,
        c2: false,
        r0: 1,
        r1: 2,
        r2: 0,
      },
    ],
    [
      "Tied alternatives",
      {
        ...worlds(["Automatic review", "Manual review", "No filing"], [0]),
        claim: "Approved today",
        condition: "Filed online",
        c0: true,
        c1: true,
        c2: false,
        r0: 1,
        r1: 1,
        r2: 0,
      },
    ],
  ],
  spatial: [
    [
      "Building permit",
      {
        a: "Permitted lot",
        b: "Building",
        x: 2,
        y: 2,
        w: 10,
        h: 7,
        u: 7,
        v: 4,
        d: 5,
        f: 3,
      },
    ],
    [
      "Shared border",
      {
        a: "Park",
        b: "Work zone",
        x: 1,
        y: 1,
        w: 7,
        h: 8,
        u: 8,
        v: 3,
        d: 5,
        f: 5,
      },
    ],
  ],
  probabilistic: [
    [
      "On-time delivery",
      {
        ...worlds(["Early", "On time", "Late"], [0, 1]),
        claim: "Delivered by deadline",
        w0: 15,
        w1: 75,
        w2: 10,
        cut: 90,
      },
    ],
    [
      "Two out of three",
      {
        ...worlds(["Pass", "Retry", "Fail"], [0]),
        claim: "Passed first try",
        w0: 2,
        w1: 1,
        w2: 0,
        cut: 67,
      },
    ],
  ],
};
export function initial(id, index = 0) {
  return { ...presets[paths[id]][index][1] };
}
const systems = ["K", "T", "S4", "S5", "KD45"];
export function max(id, k) {
  if (id === 7) return ["w", "h", "d", "f"].includes(k) ? 16 : 20;
  if (k === "system") return 4;
  if (k === "mode" || k === "cause") return 1;
  if (k === "here" || k.startsWith("g")) return 2;
  if (k === "cut") return 100;
  return 9999;
}
export function validate(id, data) {
  const clean = initial(id);
  for (const [k, v] of Object.entries(clean)) {
    const x = data?.[k];
    if (
      typeof x !== typeof v ||
      (typeof x === "number" &&
        (!Number.isInteger(x) ||
          x < 0 ||
          x > max(id, k) ||
          (id === 7 && ["w", "h", "d", "f"].includes(k) && !x))) ||
      (typeof x === "string" &&
        (x.length > 48 || /[\p{C}\p{Zl}\p{Zp}]/u.test(x)))
    )
      throw Error("Invalid experiment");
    clean[k] = x;
  }
  return clean;
}
const list = (xs) => "[" + xs.join(", ") + "]";
const pred = (xs) =>
  xs.length
    ? "(fun i => " + xs.map((x) => "i == " + x).join(" || ") + ")"
    : "(fun _ => false)";
const edge = (rows) =>
  "(fun i j => " +
  rows.map((r, i) => "(i == " + i + " && " + pred(r) + " j)").join(" || ") +
  ")";
const html = (x) =>
  String(x)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const yn = (b) => (b ? "Yes" : "No");
function result(
  s,
  ns,
  defs,
  test,
  title,
  detail,
  visual = "",
  extra = "",
  valid = true,
) {
  const check =
    ns === "Counterfactual.Closest"
      ? test == null
        ? "none"
        : "some " + test
      : test;
  const description = Object.entries(s)
    .filter(([, v]) => typeof v === "string")
    .map(([k, v]) => "-- " + k + " = " + v)
    .join("\n");
  const code = `import LawLib.Reasoning
open LawLib LawLib.${ns}
${description}
${defs}

${extra}
${valid ? "theorem decision" : "-- Invalid input. The checker rejects the model.\nexample"} : check scenario = ${check} := by decide +kernel
${valid && test !== null ? (test ? "theorem conclusion : holds scenario := (correct scenario).mpr decision" : "theorem conclusion : ¬ holds scenario := by\n  intro h\n  have ok := (correct scenario).mp h\n  rw [decision] at ok\n  contradiction") : ""}`;
  return { title, detail, visual, code, test, valid };
}
export function evaluate(id, s) {
  const names = (xs) =>
    xs.map((i) => letters[i] + " · " + html(s["name" + i])).join(", ") ||
    "none";
  const yes = ids.filter((i) => s["yes" + i]),
    event = pred(yes);
  const claim = html(s.claim);
  const rows = (xs, flag) =>
    ids
      .map(
        (i) =>
          `<div class="world ${xs.includes(i) ? "chosen" : ""}"><b>${letters[i]} · ${html(s["name" + i])}</b><span>${flag(i)}</span><span>${yn(s["yes" + i])}</span></div>`,
      )
      .join("");
  if (id === 3) {
    const t = (i) => s["t" + i],
      before = 2 * Number(s.x) + Number(s.y),
      after = before ^ (s.cause ? 1 : 2),
      change = t(before) !== t(after);
    const line = (i, label) =>
      `<div class="world chosen"><b>${label}</b><span>A ${yn(i & 2)} · B ${yn(i & 1)}</span><strong>${yn(t(i))}</strong></div>`;
    return result(
      s,
      "Causal",
      `def rules : Equations
  | 0, _ => ${s.x}
  | 1, _ => ${s.y}
  | n+2, prev =>
    if prev ⟨0, by omega⟩ then
      (if prev ⟨1, by omega⟩ then ${s.t3} else ${s.t2})
    else (if prev ⟨1, by omega⟩ then ${s.t1} else ${s.t0})
def scenario : Query := ⟨3, rules, ${s.cause}, 2⟩`,
      change,
      change ? "The outcome changes" : "Same outcome",
      `Flip ${html(s.cause ? s.b : s.a)} and hold ${html(s.cause ? s.a : s.b)} fixed. “${claim}” ${change ? "switches from " + yn(t(before)) + " to " + yn(t(after)) : "stays " + yn(t(before))}.`,
      line(before, "Actual") + line(after, "Flipped"),
      `example : value rules 2 = ${t(before)} := by decide +kernel
example : value (alternative scenario) 2 = ${t(after)} := by decide +kernel`,
    );
  }
  if (id === 4 || id === 5) {
    const belief = id === 5 && !!s.mode;
    const links = ids.map((i) =>
      ids.filter((j) =>
        id === 4
          ? s["e" + i + j]
          : belief
            ? s["p" + j]
            : s["g" + i] === s["g" + j],
      ),
    );
    const reach = links[s.here],
      all = reach.every((i) => yes.includes(i)),
      some = reach.some((i) => yes.includes(i));
    const system = id === 4 ? systems[s.system] : belief ? "KD45" : "S5";
    const errors = [];
    if (
      ["T", "S4", "S5"].includes(system) &&
      links.some((r, i) => !r.includes(i))
    )
      errors.push("Every world must reach itself.");
    if (system === "KD45" && links.some((r) => !r.length))
      errors.push("Each world needs a possible destination.");
    if (
      ["S4", "S5", "KD45"].includes(system) &&
      links.some((r) => r.some((i) => links[i].some((j) => !r.includes(j))))
    )
      errors.push("Add direct links for every two-step path.");
    if (
      ["S5", "KD45"].includes(system) &&
      links.some((r) => r.some((i) => r.some((j) => !links[i].includes(j))))
    )
      errors.push(
        "Every pair of destinations from one world must reach each other.",
      );
    const valid = !errors.length;
    const defs =
      id === 4
        ? `def scenario : Query := ⟨⟨⟨[0,1,2], ${edge(links)}⟩, ${s.here}, ${event}⟩, .${system}⟩`
        : `def scenario : Query := ⟨⟨[0,1,2], [0], fun _ => ${edge(links)}⟩, 0, ${s.here}, ${event}, ${belief}⟩`;
    const title = !valid
      ? "Invalid " + system + " model"
      : id === 5
        ? belief
          ? all
            ? yes.includes(s.here)
              ? "True belief"
              : "Mistaken belief"
            : "Not believed"
          : all
            ? "Known"
            : "Not known"
        : !reach.length
          ? "No reachable worlds"
          : all
            ? "Necessary and possible"
            : some
              ? "Possible, not necessary"
              : "Impossible from here";
    const detail = !valid
      ? errors.join(" ")
      : !reach.length
        ? "K allows a dead end. Every reachable world satisfies the claim vacuously, but no world witnesses possibility."
        : `“${claim}” holds in ${reach.filter((i) => yes.includes(i)).length} of ${reach.length} ${id === 4 ? "reachable" : "considered"} worlds. ${id === 5 ? "In reality: " + yn(yes.includes(s.here)) + "." : all ? "All direct destinations agree." : "False in " + names(reach.filter((i) => !yes.includes(i))) + "."}`;
    return result(
      s,
      id === 4 ? "Modal" : "Epistemic",
      defs,
      valid && all,
      title,
      detail,
      rows(reach, (i) =>
        reach.includes(i)
          ? id === 4
            ? "Reachable"
            : "Considered"
          : "Excluded",
      ),
      `example : valid scenario = ${valid} := by decide +kernel` +
        (valid && id === 4
          ? `\nexample : scenario.frame.diamond scenario.here scenario.event = ${some} := by decide +kernel`
          : ""),
      valid,
    );
  }
  if (id === 6) {
    const eligible = ids.filter((i) => s["c" + i]),
      min = Math.min(...eligible.map((i) => s["r" + i])),
      best = eligible.filter((i) => s["r" + i] === min);
    const holds = best.length ? best.every((i) => yes.includes(i)) : null;
    return result(
      s,
      "Counterfactual.Closest",
      `def scenario : Query := ⟨[0,1,2], (fun i => if i == 0 then ${s.r0} else if i == 1 then ${s.r1} else ${s.r2}), ${pred(eligible)}, ${event}⟩`,
      holds,
      holds === null
        ? "No matching alternative"
        : holds
          ? "Yes in every closest case"
          : "Not guaranteed",
      !best.length
        ? "Select at least one case where the condition holds."
        : `If “${html(s.condition)}”, would “${claim}” follow? Lowest matching rank: ${min}. ${holds ? "All closest cases agree." : "Counterexample: " + names(best.filter((i) => !yes.includes(i))) + "."}`,
      rows(best, (i) =>
        !eligible.includes(i)
          ? "Excluded"
          : best.includes(i)
            ? "Closest"
            : "Further",
      ),
      `example : Ranked.best scenario = ${list(best)} := by decide +kernel`,
    );
  }
  if (id === 7) {
    const { x, y, w, h, u, v, d, f } = s;
    const inside = x <= u && y <= v && u + d <= x + w && v + f <= y + h;
    const dx = Math.min(x + w, u + d) - Math.max(x, u),
      dy = Math.min(y + h, v + f) - Math.max(y, v);
    const apart = dx < 0 || dy < 0,
      touch = !apart && (!dx || !dy);
    const extent = Math.max(16, x + w, u + d, y + h, v + f) + 2;
    const rect = (l, b, width, height, color, tag) =>
      `<rect x="${l + 1}" y="${extent - b - height - 1}" width="${width}" height="${height}" stroke="${color}" stroke-width=".12" fill="${color}" fill-opacity=".18"/><text x="${l + 1.1}" y="${extent - b - height - 0.3}" font-size=".7" fill="${color}">${tag}</text>`;
    const visual = `<svg viewBox="0 0 ${extent} ${extent}" class="plan" aria-label="Position of both rectangles" role="img"><defs><pattern id="cells" width="1" height="1" patternUnits="userSpaceOnUse"><path d="M0 1V0H1" stroke="#ccd7d3" stroke-width=".045" fill="none"/></pattern></defs><rect width="100%" height="100%" fill="url(#cells)"/>${rect(x, y, w, h, "#006751", "A")}${rect(u, v, d, f, "#a24114", "B")}</svg>`;
    return result(
      s,
      "Spatial",
      `def scenario : Query :=
  ⟨⟨0, 1, ⟨${x},${y}⟩, ⟨${x + w},${y + h}⟩⟩, ⟨0, 1, ⟨${u},${v}⟩, ⟨${u + d},${v + f}⟩⟩⟩`,
      inside,
      inside
        ? "Fully contained"
        : apart
          ? "Separate areas"
          : touch
            ? "Touching only"
            : "Overlap without containment",
      `${html(s.b)} ${inside ? "fits inside" : "extends outside"} ${html(s.a)}. Shared area: ${Math.max(0, dx) * Math.max(0, dy)} square units. Boundary points count.`,
      visual,
      `example : touching scenario.outer scenario.inner = ${touch} := by decide
example : disjoint scenario.outer scenario.inner = ${apart} := by decide`,
    );
  }
  const sum = (xs) => xs.reduce((n, i) => n + s["w" + i], 0);
  const total = sum(ids),
    mass = sum(yes),
    enough = total > 0 && mass * 100 >= total * s.cut;
  return result(
    s,
    "Probabilistic",
    `def scenario : Query := ⟨⟨${list(ids.map((i) => "(" + i + ", " + s["w" + i] + ")"))}, ${total}⟩, ${event}, ${s.cut}, 100⟩`,
    enough,
    !total
      ? "No weight assigned"
      : enough
        ? "Threshold met"
        : "Below threshold",
    total
      ? `“${claim}” has weight ${mass} of ${total} (≈ ${((100 * mass) / total).toFixed(2)}%). Exact test: ${mass * 100} ${enough ? "≥" : "<"} ${total * s.cut}.`
      : "Give at least one outcome positive weight.",
    total
      ? `<div class="meter"><div style="width:${(100 * mass) / total}%"></div><i style="left:${s.cut}%"></i></div>Target ≥ ${s.cut}%`
      : "",
    `example : probability scenario.space scenario.event = ${total ? "some (" + mass + ", " + total + ")" : "none"} := by decide +kernel`,
    total > 0,
  );
}
const prompts = {
  causal: [
    "Does flipping one input change the outcome?",
    "Define two independent switches and set the outcome for each combination. Only the switch you choose will flip.",
    "Change a checkbox in the outcome table to define your own rule. Try A alone, both inputs, or neither.",
  ],
  modal: [
    "Is the claim guaranteed or just possible?",
    "A checked box in the grid links one world to another. Only direct destinations from the starting world count.",
    "Try adding a link from A to C. Can the claim now fail?",
  ],
  epistemic: [
    "What can the observer conclude?",
    "Knowledge groups worlds that look alike. Belief considers only the selected worlds, even when reality is different.",
    "Try separating A and B into different groups. Or switch to belief and exclude the actual world.",
  ],
  counterfactual: [
    "Would the outcome still follow?",
    "Keep alternatives where the condition holds. Among those, the lowest rank wins. Every tied winner must satisfy the outcome.",
    "Give two matching alternatives the same lowest rank and opposite outcomes.",
  ],
  spatial: [
    "Does B fit entirely inside A?",
    "Set the lower-left corner and size of each rectangle. One grid cell is one square unit. Right and up are positive.",
    "Move B one unit across the edge. A shared border alone is not an overlap.",
  ],
  probabilistic: [
    "Does the event meet your target?",
    "Give each outcome a weight and tick the ones that count toward your event. Weights need not add to 100.",
    "Try a target just above the event share. The comparison uses exact integers.",
  ],
};
export function editor(id, s) {
  const path = paths[id],
    [question, guide, hint] = prompts[path];
  const box = (k, label) =>
    `<input type="checkbox" aria-label="${label}" data-key="${k}" ${s[k] ? "checked" : ""}>`;
  const field = (k, label) =>
    `<input type="text" maxlength="48" data-key="${k}" aria-label="${label}" value="${html(s[k])}">`;
  const number = (k, label) =>
    `<input type="number" required min="${id === 7 && ["w", "h", "d", "f"].includes(k) ? 1 : 0}" max="${max(id, k)}" data-key="${k}" aria-label="${label}" value="${s[k]}">`;
  const pick = (k, choices, label) =>
    `<select aria-label="${label}" data-key="${k}">${choices.map((item, i) => `<option value="${i}" ${i === s[k] ? "selected" : ""}>${item}</option>`).join("")}</select>`;
  const table = (cols, rs) =>
    "<table><thead><tr>" +
    cols.map((c) => "<th>" + c + "</th>").join("") +
    "</tr></thead><tbody>" +
    rs
      .map(
        (row) =>
          "<tr>" + row.map((v) => "<td>" + v + "</td>").join("") + "</tr>",
      )
      .join("") +
    "</tbody></table>";
  const worlds = (cols) =>
    table(
      ["", "Name", ...cols.map((c) => c[0]), id === 8 ? "Counts" : "True"],
      ids.map((i) => [
        letters[i],
        field("name" + i, "Name " + letters[i]),
        ...cols.map((c) => c[1](i)),
        box("yes" + i, "Claim true in " + letters[i]),
      ]),
    );
  let body =
    id === 7
      ? ""
      : `<label>${id === 3 || id === 6 ? "Outcome" : "Claim"}${field("claim", "Claim")}</label>`;
  if (id === 3) {
    body +=
      table(
        ["Input", "Name", "Actual"],
        [
          ["A", field("a", "Input A"), box("x", "A active")],
          ["B", field("b", "Input B"), box("y", "B active")],
        ],
      ) +
      "<label>Flip " +
      pick("cause", ["Input A", "Input B"], "Intervention") +
      "</label>" +
      table(
        ["A", "B", "Outcome true"],
        [0, 1, 2, 3].map((i) => [
          yn(i & 2),
          yn(i & 1),
          box("t" + i, "Outcome for A " + yn(i & 2) + " and B " + yn(i & 1)),
        ]),
      );
  } else if (id === 4) {
    body +=
      '<div class="actions"><label>Start ' +
      pick("here", letters, "Starting world") +
      "</label><label>System " +
      pick("system", systems, "Modal system") +
      "</label></div>" +
      worlds([]) +
      table(
        ["From → To", ...letters],
        ids.map((i) => [
          letters[i],
          ...ids.map((j) => box("e" + i + j, letters[i] + " to " + letters[j])),
        ]),
      ) +
      "<details><summary>Which system?</summary><p>K allows any links. T adds self-links. S4 also requires shortcuts for two-step paths. S5 also links every pair of destinations from a common source. KD45 requires shortcuts, linked destinations and an outgoing link from each world, but allows missing self-links.</p></details>";
  } else if (id === 5) {
    body +=
      '<div class="actions"><label>Reality ' +
      pick("here", letters, "Actual world") +
      "</label><label>Test " +
      pick("mode", ["Knowledge · S5", "Belief · KD45"], "Mode") +
      "</label></div>" +
      worlds([
        s.mode
          ? ["Consider", (i) => box("p" + i, "Consider " + letters[i])]
          : [
              "Group",
              (i) => pick("g" + i, ["1", "2", "3"], "Group " + letters[i]),
            ],
      ]);
  } else if (id === 6) {
    body +=
      "<label>Condition " +
      field("condition", "Condition") +
      "</label>" +
      worlds([
        ["If", (i) => box("c" + i, "Condition in " + letters[i])],
        ["Rank", (i) => number("r" + i, "Rank " + letters[i])],
      ]) +
      '<p class="sub">Tick “If” when the condition holds. Tick “True” when the outcome holds.</p>';
  } else if (id === 7) {
    body = ["A", "B"]
      .map(
        (l, i) =>
          `<label>${l} · ${i ? "Inner" : "Outer"}${field(i ? "b" : "a", l + " label")}</label><div class="coords">${[
            ...(i ? "uvdf" : "xywh"),
          ]
            .map((k, j) => {
              const title = ["Left", "Bottom", "Width", "Height"][j];
              return (
                "<label>" + title + number(k, l + " " + title) + "</label>"
              );
            })
            .join("")}</div>`,
      )
      .join("<hr>");
  } else
    body +=
      worlds([["Weight", (i) => number("w" + i, "Weight " + letters[i])]]) +
      "<label>Target (%) " +
      number("cut", "Threshold percent") +
      "</label>";
  return (
    menu(id) +
    `<section class="panel experiment"><div class="row"><h2>${question}</h2><div class="actions">${presets[path].map(([n], i) => `<button data-example="${i}">${n}</button>`).join("")}</div></div><p>${guide}</p><hr><div class="grid"><div class="inputs">${body}</div><div><div id="answer" aria-live="polite"></div><p class="sub">${hint}</p><div class="actions"><button data-do="leanfile" id="exportLab" class="primary">Download .lean</button><button data-do="replay">How to check</button></div></div></div></section><div id="labProof"></div>`
  );
}
export function answer(id, r) {
  return `<div class="banner"><div><div class="kicker">${families[id]} · Browser evaluation</div><h2>${r.title}</h2></div></div><div class="content"><p>${r.detail}</p>${r.visual ? "<hr>" + r.visual : ""}</div>`;
}
