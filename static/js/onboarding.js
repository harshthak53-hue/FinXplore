(() => {
  const root = document.getElementById("onboarding");
  const panels = [...root.querySelectorAll(".fx-step")];
  const total = panels.length;
  const progress = document.getElementById("progress");
  const bar = document.getElementById("progress-bar");
  const label = document.getElementById("progress-label");
  const log = document.getElementById("log");
  const nextBtn = document.getElementById("next-btn");
  const skipBtn = document.getElementById("skip-btn");
  const nameInput = document.getElementById("name-input");

  let done = Math.min(Number(root.dataset.start) || 0, total); // steps saved on the server
  let current = Math.min(done, total - 1);                      // panel on screen
  let busy = false;

  const panel = () => panels[current];
  const kind = () => panel().dataset.kind;
  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  function addLine(text, type = "") {
    const li = document.createElement("li");
    li.textContent = text;
    if (type) li.className = type;
    log.appendChild(li);
  }

  // Show the server's messages one after another so the user can follow along.
  async function play(messages) {
    for (const text of messages) {
      addLine(text, text.includes("✓") ? "ok" : "");
      await wait(350);
    }
  }

  function render() {
    panels.forEach((p, i) => p.classList.toggle("is-active", i === current));
    const pct = Math.round((done / total) * 100);
    bar.style.width = pct + "%";
    progress.setAttribute("aria-valuenow", done);
    label.textContent = `Step ${current + 1} of ${total} · ${panel().dataset.title}`;

    const isName = kind() === "name";
    const stepDone = done > current;
    nextBtn.textContent = current === total - 1 ? "Finish" : "Next";
    nextBtn.disabled = busy || (isName ? !nameInput.value.trim() && !stepDone : !stepDone);
    skipBtn.hidden = !(panel().dataset.skippable === "true" && !stepDone);
    skipBtn.disabled = busy;
  }

  function setBusy(value) { busy = value; render(); }

  async function post(url, options) {
    try {
      const res = await fetch(url, { method: "POST", ...options });
      const body = await res.json().catch(() => ({ error: "Unexpected response from the server." }));
      return { ok: res.ok, body };
    } catch {
      return { ok: false, body: { error: "Could not reach the server. Check your connection." } };
    }
  }

  async function handleResult({ ok, body }) {
    await play(body.messages || []);
    if (!ok) { addLine(body.error || "Something went wrong.", "error"); return false; }
    done = Math.max(done, current + 1);
    if (body.done) { await wait(900); window.location.href = "/homepage"; }
    return true;
  }

  // ---- name step: Next saves the name, then moves on
  async function saveName() {
    log.innerHTML = "";
    setBusy(true);
    const result = await post("/onboarding/name", {
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: nameInput.value }),
    });
    if (await handleResult(result)) current += 1;
    setBusy(false);
  }

  // ---- file steps: choosing a file uploads it straight away
  async function upload(file) {
    log.innerHTML = "";
    setBusy(true);
    addLine(`Uploading ${file.name}...`);
    const form = new FormData();
    form.append("file", file);
    await handleResult(await post(`/onboarding/upload/${kind()}`, { body: form }));
    setBusy(false);
  }

  async function skip() {
    log.innerHTML = "";
    setBusy(true);
    const ok = await handleResult(await post(`/onboarding/skip/${kind()}`));
    if (ok && current < total - 1) { await wait(600); current += 1; log.innerHTML = ""; }
    setBusy(false);
  }

  panels.forEach((p) => {
    const input = p.querySelector('input[type="file"]');
    if (!input) return;
    input.addEventListener("change", () => {
      const file = input.files[0];
      p.querySelector(".fx-file-name").textContent = file ? file.name : "No file chosen";
      if (file && !busy) upload(file);
      input.value = ""; // lets the user pick the same file again after fixing it
    });
  });

  nextBtn.addEventListener("click", () => {
    if (busy) return;
    if (kind() === "name" && done <= current) return saveName();
    if (current === total - 1) { window.location.href = "/homepage"; return; }
    current += 1;
    log.innerHTML = "";
    render();
  });

  skipBtn.addEventListener("click", skip);
  nameInput.addEventListener("input", render);
  nameInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !nextBtn.disabled) nextBtn.click();
  });

  render();
})();