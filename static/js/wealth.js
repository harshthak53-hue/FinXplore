// Wealth Scores page (templates/wealth.html). Needs common.js
(async () => {
  const { rupees, percent, format, pill, safeTone } = FX;

  // The "See how it is calculated" panel works even if the numbers fail to load
  const dialog = document.getElementById("info-dialog");
  document.getElementById("info-open").addEventListener("click", () => dialog.showModal());
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (event) => { if (event.target === dialog) dialog.close(); }); // click outside

  const data = await FX.load("wealth", { needsChart: false });
  if (!data) return;
  document.getElementById("content").hidden = false;

  // A small helper: <tag class="...">text</tag>
  const make = (tag, className, text) => {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  };

  // 1. Key numbers
  const numbers = document.getElementById("numbers");
  data.numbers.forEach((item) => {
    const box = make("div", "fx-number");
    box.append(make("div", "fx-number-label", item.label), make("div", "fx-number-value", format(item)));
    numbers.append(box);
  });

  // 2. Financial status
  const titles = { savings: "Savings health", emi: "EMI burden", debt: "Debt position", net_worth: "Net worth" };
  const details = {
    savings: (v) => `${percent(v)} of income is saved`,
    emi: (v) => `${percent(v)} of income goes to EMIs`,
    debt: (v) => (v === null ? "You have debt but no assets" : `Debt is ${percent(v)} of assets`),
    net_worth: (v) => `Assets minus debt: ${rupees(v)}`,
  };
  const rows = document.getElementById("status-rows");
  data.status.forEach((item) => {
    const row = make("div", "fx-status-row");
    const text = make("div", "fx-status-text");
    text.append(make("div", "fx-status-title", titles[item.key]), make("div", "fx-status-sub", details[item.key](item.value)));
    row.append(make("span", `fx-dot fx-dot-lg fx-tone-${safeTone(item.tone)}`), text, pill(item));
    rows.append(row);
  });

  // 3. Overall score: dial, number, label, then the three parts
  const score = Math.max(0, Math.min(100, data.score.value));
  document.getElementById("gauge").setAttribute(
    "aria-label", `Wealth score ${Math.round(score)} out of 100, ${data.score.label}`);
  document.getElementById("score").textContent = Math.round(score);
  const overall = pill(data.score);
  overall.classList.add("fx-pill-lg");
  document.getElementById("score-pill").append(overall);

  const needle = document.getElementById("needle");
  // The needle points left at 0 and turns 1.8 degrees for every point
  requestAnimationFrame(() => requestAnimationFrame(() => {
    needle.style.transform = `rotate(${score * 1.8}deg)`;
  }));

  const parts = document.getElementById("parts");
  data.parts.forEach((part) => {
    const row = make("div", "fx-part");
    const fill = make("div", `fx-bar-fill fx-tone-${safeTone(part.tone)}`);
    fill.style.width = `${(part.points / part.max) * 100}%`;
    const track = make("div", "fx-bar");
    track.append(fill);
    row.append(make("div", "fx-part-name", part.name), track, make("div", "fx-part-points", `${part.points} / ${part.max}`));
    parts.append(row);
  });

  // 4. "Example with your numbers" inside the info panel
  const example = document.getElementById("example-text");
  data.parts.forEach((part, i) => {
    if (i > 0) example.append(" + ");
    example.append(`${part.name} `, make("strong", "", part.label), ` = ${part.points}`);
  });
  example.append(" → ", make("strong", "", `${Math.round(score)} / 100`), ", which is ", make("strong", "", data.score.label), ".");
  document.getElementById("example").hidden = false;
})();