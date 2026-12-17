import { cpSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
process.chdir(fileURLToPath(new URL(".", import.meta.url)));
mkdirSync("dist/public", { recursive: true });
for (const name of ["api", "public", "vercel.json"])
  cpSync(name, "dist/" + name, { recursive: true });
for (const file of [
  "english.mjs",
  "reader.mjs",
  "style.css",
  "mark.svg",
  "links.mjs",
  "ambiguity.mjs",
])
  cpSync("../web/" + file, "dist/public/" + file);
