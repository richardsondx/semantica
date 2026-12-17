import { checks } from "./labs.mjs";
import fs from "node:fs";
const { analyze, examples, property, lean } = await import(
  process.cwd() + "/web/engine.mjs"
);
const { labLean } = await import(process.cwd() + "/web/lab.mjs");
const files = [...checks];
for (const [, a, b] of examples.slice(0, -1)) {
  const m = analyze(a, b);
  for (const r of m.rows) files.push(lean(m, r.facts));
}
const m = analyze(examples[0][1]);
files.push(
  lean(m, m.rows[0].facts, true) +
    property(m, "emergency", true, "supported").theorem,
);
for (const allow of [true, false])
  for (const skip of [true, false])
    for (const done of [true, false])
      files.push(labLean({ lab: 0, allow, skip, done }));
for (const day of [29, 30, 31, 34, 36])
  for (const [filing, cure] of [
    [0, 0],
    [0, 34],
    [30, 0],
  ])
    files.push(labLean({ lab: 1, day, filing, cure }));
fs.writeFileSync(
  process.argv[2],
  "import LawLib.Reasoning\n" +
    files
      .map(
        (f, i) =>
          "namespace Check" +
          i +
          "\n" +
          f.split("\n").slice(1).join("\n") +
          "\nend Check" +
          i,
      )
      .join("\n"),
);
console.log(files.length);
