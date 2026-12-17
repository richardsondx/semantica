// The local companion alone has access to credentials. No automatic model calls.
export async function attachAssistant(source, apply) {
  const bar = document.getElementById("assistant");
  if (!["127.0.0.1", "localhost"].includes(location.hostname)) return;
  try {
    const r = await fetch("/api/status", { cache: "no-store" });
    if (!r.ok || !(await r.json()).enabled || !bar.isConnected) return;
  } catch {
    return;
  }
  bar.innerHTML =
    '<details><summary>OpenAI · Optional interpretation</summary><p>Send only the sentence above to OpenAI using the local server’s key. API charges may apply. Leave out confidential details.</p><button id="propose">Send sentence to OpenAI</button><div role="status" id="suggestion"></div></details>';
  const btn = bar.querySelector("button"),
    out = bar.querySelector("#suggestion");
  const clause = document.getElementById("clause");
  let version = 0;
  clause.addEventListener("input", () => {
    version++;
    out.replaceChildren();
  });
  btn.onclick = async () => {
    const raw = source(),
      n = version;
    if (!raw.trim()) {
      out.textContent = "Enter a sentence first.";
      return;
    }
    btn.disabled = true;
    out.textContent = "Reading your sentence…";
    try {
      const r = await fetch("/api/interpret", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Semantica": "interpret",
        },
        body: JSON.stringify({ raw }),
        signal: AbortSignal.timeout(35000),
      });
      if (n !== version || !bar.isConnected) return;
      const answer = await r.json();
      if (!r.ok) {
        out.textContent =
          answer.error || "Request failed. Try the local editor.";
        return;
      }
      out.replaceChildren();
      const note = document.createElement("p");
      note.textContent = answer.note;
      out.append(note);
      for (const proposal of answer.proposals) {
        const row = document.createElement("div"),
          line = document.createElement("p"),
          use = document.createElement("button");
        line.textContent = proposal;
        use.textContent = "Review in editor";
        use.onclick = () => {
          if (source() === raw && version === n) apply(proposal);
        };
        row.append(line, use);
        out.append(row);
      }
    } catch {
      if (n === version)
        out.textContent =
          "Could not get a suggestion. The local reader still works.";
    } finally {
      btn.disabled = false;
    }
  };
}
