// NODE_PATH=<playwright node_modules> node web-tests/first-use.cjs http://127.0.0.1:8742/
const { chromium } = require("playwright");
const cases = {
  Student: [
    ["blank", "If the kiln cools, apprentices may unload ceramics."],
    ["yes", "If the bell rings, pupils must return goggles.", "Required"],
    [
      "no",
      "Trainees can borrow calipers if the tutor agrees.",
      "Not specified",
    ],
    ["no", "Candidates may resit only if fees clear.", "Forbidden"],
    [
      "yes",
      "If lab work is waived, students need not submit sketches.",
      "Excused",
    ],
    ["question", "Can I retake the optics quiz?"],
    ["compound", "If I pass algebra and physics, I may enroll."],
    ["assume", "When fog lifts, cadets can sail."],
    [
      "conflict",
      "If registered, pupils may use lockers.\nIf suspended, pupils cannot use lockers.",
    ],
    ["frequency", "Absence is uncommon."],
    ["invalid", "If certified, pilots can glide.\nGliding is fun."],
    [
      "both",
      "Scholars may appeal if and only if marks change.",
      "Permitted",
      "Forbidden",
    ],
  ],
  Lawyer: [
    ["blank", "If the bond lapses, trustees must notify creditors."],
    [
      "no",
      "A licensee may assign rights only if consent arrives.",
      "Forbidden",
    ],
    [
      "yes",
      "A licensee may waive notice only if counsel agrees.",
      "Not specified",
    ],
    [
      "conflict",
      "If subpoenaed, clerks must disclose notes.\nIf privileged, clerks cannot disclose notes.",
    ],
    [
      "conflict",
      "If audited, agents must retain logs.\nIf released, agents need not retain logs.",
    ],
    ["question", "Does a late objection defeat the lien?"],
    ["compound", "If fraud or duress occurs, sellers may rescind."],
    ["assume", "Unless the order expires, counsel must preserve exhibits."],
    [
      "negation",
      "If sealed, counsel may inspect records.\nIf not sealed, counsel cannot inspect records.",
    ],
    ["argument", "If served, must attend hearing."],
    ["invalidShare", "The grantor shall register title."],
    [
      "transfer",
      "If bonded, dealers may import ore.\nIf barred, dealers cannot import ore.",
    ],
  ],
  Expert: [
    [
      "diff",
      "If units >= 42, must inspect pumps.",
      "If units > 42, must inspect pumps.",
      "1 of 3",
    ],
    [
      "diff",
      "If days > 8, must purge logs.",
      "If days >= 9, must purge logs.",
      "Same decisions",
    ],
    [
      "diff",
      "[3] If wet, must seal crates.\n[3] If hot, need not seal crates.",
      "If wet, must seal crates.\nIf hot, need not seal crates.",
      "1 of 4",
    ],
    ["invalidShare", "If depth > 1.5, must log dive."],
    ["invalidShare", "If paid, must ship crate.\nIf paid, must send receipt."],
    ["invalidShare", "If miles, must rest.\nIf miles > 80, must rest."],
    ["argument", "If insured, must archive bills."],
    ["export", "If power drops, routers must restart."],
    ["restore", "If armed, sensors may transmit."],
    [
      "transfer",
      "If enabled, nodes may replicate.\nIf isolated, nodes cannot replicate.",
    ],
    [
      "scope",
      "If weight >= 24, must flag cargo.",
      "If weight >= 25, must flag cargo.",
    ],
    [
      "overflow",
      "If authorized, inspectors must inspect " + "a".repeat(90) + ".",
    ],
  ],
  Citizen: [
    ["blank", "If plumbing fails, owners must arrange repairs."],
    ["yes", "Renters cannot sublet unless owners agree.", "Not specified"],
    ["no", "Renters cannot repaint unless owners agree.", "Forbidden"],
    ["yes", "If the parcel arrives late, buyers may cancel.", "Permitted"],
    ["question", "Can my gym charge a cancellation fee?"],
    [
      "compound",
      "If rent is late and notice is sent, owners may charge interest.",
    ],
    ["unconditional", "The customer must return equipment."],
    ["shall", "If a leak occurs, the landlord shall repair pipes."],
    ["assume", "If a booking expires, guests must vacate."],
    [
      "long",
      "If approved, renters may renew.\n" +
        "Additional terms apply. ".repeat(36),
    ],
    ["builder", "A refundable security deposit."],
    [
      "invalid",
      "If stolen, renters must notify police.\nIf damaged, owners must replace locks.",
    ],
  ],
};
async function test(p, [type, input, b, c]) {
  const l = (s) => p.locator(s),
    click = (s) => l(s).first().click(),
    fill = (s, v) => l(s).fill(v),
    has = async (s) => !!(await l(s).count()),
    out = () => l("#output").innerText();
  if (
    ["diff", "scope", "invalidShare", "argument", "transfer"].includes(type)
  ) {
    await click(
      type === "argument" ? "[data-do=go-lean]" : "[data-do=go-diff]",
    );
    await fill("#a", input);
    if (type === "invalidShare")
      return (await l("#share").isDisabled()) && (await has(".guidance"));
    if (type === "transfer") {
      await click("[data-do=inspect-line]");
      return (
        (await l("#clause").inputValue()) === input && (await has("#decision"))
      );
    }
    if (type === "argument")
      return (await out()).includes("Counterexample found");
    await fill("#b", b);
    return type === "scope"
      ? /representative/i.test(await out())
      : (await out()).includes(c);
  }
  if (type === "blank")
    return (
      (await has("#clause")) &&
      !(await l("#clause").inputValue()) &&
      !(await has("#a"))
    );
  if (!(await has("#clause"))) await click("[data-do=english]");
  await fill("#clause", input);
  const t = await out();
  switch (type) {
    case "yes":
    case "no":
    case "both":
      for (const [i, expected] of [b, c].entries())
        if (expected) {
          await click('[data-holds="' + (type === "no" || i ? 0 : 1) + '"]');
          if (!(await l("#explanation h2").innerText()).startsWith(expected))
            return false;
        }
      return true;
    case "conflict":
      return (
        (await has("#decision")) &&
        (await l("#decision h2").innerText()).startsWith("Conflict")
      );
    case "negation":
      return (
        !(await has("#decision")) || /negation|opposite|contradict/i.test(t)
      );
    case "frequency":
      await fill("[data-rate=rate]", "8");
      return (await out()).includes("definitions agree");
    case "question":
      return /question/i.test(t) && (await has("#builder"));
    case "compound":
      return (
        /split|compound|one condition at a time/i.test(t) &&
        (await has("#builder"))
      );
    case "assume":
      return /assumed|hypothetical|assumption only|sample fact/i.test(
        t.split("What would change")[0],
      );
    case "invalid":
      return (
        (await has("#guide")) &&
        (await l("#share").isDisabled()) &&
        !(await has("#exportPair"))
      );
    case "unconditional":
      return /unconditional|missing a condition|no condition/i.test(t);
    case "shall":
      return /shall/i.test(t) && /must/i.test(t);
    case "long":
      return (
        (await l("#clause").inputValue()) === input &&
        /800/.test(t) &&
        (await l("#share").isDisabled())
      );
    case "builder":
      await fill("[name=condition]", "the unit is clean");
      await fill("[name=action]", "recover the deposit");
      await click("#builder button");
      return await has("#explanation");
    case "overflow":
      return p.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      );
    case "export": {
      const dl = p.waitForEvent("download");
      await click("#exportPair");
      return require("fs")
        .readFileSync(await (await dl).path(), "utf8")
        .includes("restart");
    }
    case "restore":
      await click('[data-holds="0"]');
      await click("#share");
      await p.goto(await l("#shareurl").inputValue());
      await p.reload();
      return (
        (await l("#clause").inputValue()) === input &&
        (await has('[data-holds="0"][aria-pressed=true]'))
      );
  }
}
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME });
  const rows = [];
  for (const [persona, list] of Object.entries(cases)) {
    for (let i = 0; i < list.length; i++) {
      const viewport =
        i % 2 || list[i][0] === "overflow"
          ? { width: 375, height: 812 }
          : { width: 1366, height: 900 };
      const p = await browser.newPage({ viewport });
      p.setDefaultTimeout(10000);
      const errors = [];
      p.on("pageerror", (e) => errors.push(e.message));
      p.on("response", (r) => {
        if (r.status() >= 400) errors.push(r.url());
      });
      let ok = false;
      try {
        await p.goto(process.argv[2]);
        ok = await test(p, list[i]);
      } catch (e) {
        errors.push(e.message.slice(0, 130));
      }
      rows.push({
        persona,
        n: i + 1,
        width: viewport.width,
        task: list[i],
        ok: !!ok && !errors.length,
        errors,
        evidence: (await p.locator("main").innerText()).slice(0, 1450),
      });
      await p.close();
    }
  }
  await browser.close();
  console.log(JSON.stringify(rows, null, 2));
  if (rows.some((r) => !r.ok)) process.exitCode = 1;
})();
