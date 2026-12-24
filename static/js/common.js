// Helpers shared by the Expense, Income, Assets, Loans and Wealth Scores pages.
// Load this file BEFORE the page's own script.
const FX = (() => {
  // All colours and fonts come from style.css
  const css = getComputedStyle(document.body);
  const token = (name) => css.getPropertyValue(name).trim();
  const palette = [1, 2, 3, 4, 5, 6].map((n) => token(`--fx-chart-${n}`));

  const rupees = (v) => {
    const whole = Math.round(v);
    return (whole < 0 ? "\u2212\u2060" : "") + "₹" + Math.abs(whole).toLocaleString("en-IN");
  };
  const percent = (v) => v.toFixed(1) + "%";
  const formats = { money: rupees, percent, number: String, text: (v) => v };
  // A missing number (for example a ratio with no assets to divide by) shows as a dash
  const format = (card) => (card.value === null ? "-" : formats[card.kind](card.value));

  // Only these three colours exist in style.css
  const safeTone = (tone) => (["green", "yellow", "red"].includes(tone) ? tone : "yellow");

  // Coloured label, e.g. [High]. textContent keeps data from ever being read as HTML
  function pill(status) {
    const el = document.createElement("span");
    el.className = `fx-pill fx-tone-${safeTone(status.tone)}`;
    el.textContent = status.label;
    return el;
  }

  // Fetches /api/analysis/<kind>. Returns null (after showing a message) when there is nothing to draw
  async function load(kind, { needsChart = true } = {}) {
    const status = document.getElementById("status");
    try {
      const res = await fetch(`/api/analysis/${kind}`);
      if (res.redirected) { window.location.href = res.url; return null; } // session expired
      const data = await res.json();
      if (!res.ok) throw new Error(data.error);
      if (needsChart && !window.Chart) throw new Error("The chart library did not load. Check your internet connection.");
      if (data.empty) { status.textContent = document.body.dataset.empty; return null; }
      status.hidden = true;
      return data;
    } catch (error) {
      status.textContent = error.message || "We could not load your data. Please refresh.";
      return null;
    }
  }

  // ---- the small "i" pop-up on a card (formula + the user's own numbers) ----
  let openInfo = null;
  function closeInfo() {
    if (!openInfo) return;
    openInfo.pop.hidden = true;
    openInfo.dot.setAttribute("aria-expanded", "false");
    openInfo = null;
  }
  document.addEventListener("click", (e) => { if (openInfo && !openInfo.box.contains(e.target)) closeInfo(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeInfo(); });
  window.addEventListener("resize", closeInfo);

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function infoPop(card) {
    const pop = el("div", "fx-pop");
    pop.hidden = true;
    pop.setAttribute("role", "dialog");
    pop.setAttribute("aria-label", `How ${card.label} is calculated`);
    const close = el("button", "fx-pop-close", "\u2715");
    close.type = "button";
    close.setAttribute("aria-label", "Close");
    const result = el("div", "fx-pop-result");
    result.append(el("span", "", `= ${format(card)}`));
    if (card.status) result.append(pill(card.status));
    pop.append(
      close,
      el("h3", "fx-pop-title", card.label),
      el("p", "fx-pop-meaning", card.info.meaning),
      el("div", "fx-pop-cap", "Formula"),
      el("div", "fx-pop-formula", card.info.formula),
      el("div", "fx-pop-cap", "Your values"),
      el("div", "fx-pop-values", card.info.values),
      result,
    );
    return { pop, close };
  }

  // Keeps the pop-up inside the screen and points its arrow at the "i"
  function placePop(box, dot, pop) {
    const view = document.documentElement.clientWidth;
    const width = Math.min(430, view - 16);
    pop.style.width = `${width}px`;
    const b = box.getBoundingClientRect();
    const left = Math.max(8 - b.left, Math.min(0, view - 8 - width - b.left));
    pop.style.left = `${left}px`;
    const d = dot.getBoundingClientRect();
    pop.style.setProperty("--arrow-x", `${d.left + d.width / 2 - (b.left + left) - 7}px`);
  }

  function infoButton(box, card) {
    const dot = el("button", "fx-info-dot", "i");
    dot.type = "button";
    dot.setAttribute("aria-label", `How is ${card.label} calculated?`);
    dot.setAttribute("aria-expanded", "false");
    const { pop, close } = infoPop(card);
    box.append(pop);
    // Hover shows the pop-up for a moment; a click "pins" it until you close it
    let timer;
    const isOpen = () => openInfo && openInfo.pop === pop;
    const open = (pinned) => {
      if (!isOpen()) {
        closeInfo();
        pop.hidden = false;
        placePop(box, dot, pop);
        dot.setAttribute("aria-expanded", "true");
        openInfo = { box, dot, pop };
      }
      openInfo.pinned = pinned;
    };
    dot.addEventListener("pointerenter", (e) => {
      if (e.pointerType !== "mouse" || isOpen()) return;  // touch screens use tap
      if (openInfo && openInfo.pinned) return;
      timer = setTimeout(() => open(false), 120);
    });
    dot.addEventListener("pointerleave", () => { if (!isOpen()) clearTimeout(timer); });
    box.addEventListener("pointerenter", () => { if (isOpen()) clearTimeout(timer); });
    box.addEventListener("pointerleave", (e) => {
      if (e.pointerType !== "mouse") return;
      clearTimeout(timer);
      timer = setTimeout(() => { if (isOpen() && !openInfo.pinned) closeInfo(); }, 300);
    });
    dot.addEventListener("click", (e) => {
      e.stopPropagation();
      clearTimeout(timer);
      if (isOpen() && openInfo.pinned) closeInfo();
      else open(true);
    });
    close.addEventListener("click", () => { closeInfo(); dot.focus(); });
    return dot;
  }

  // The row of summary cards at the top of a page
  function renderCards(container, cards) {
    cards.forEach((card) => {
      const box = document.createElement("div");
      box.className = "fx-kpi";
      const head = document.createElement("div");
      head.className = "fx-kpi-head";
      const title = el("div", "fx-kpi-title");
      const label = document.createElement("div");
      label.className = "fx-kpi-label";
      label.textContent = card.label;
      title.append(label);
      if (card.info) title.append(infoButton(box, card));
      head.append(title);
      if (card.status) head.append(pill(card.status));
      const value = document.createElement("div");
      value.className = "fx-kpi-value";
      value.textContent = format(card);
      box.append(head, value);
      container.append(box);
    });
  }

  return { token, palette, rupees, percent, format, safeTone, pill, load, renderCards };
})();