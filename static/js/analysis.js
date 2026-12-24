// Income, Assets and Loans pages (templates/analysis.html). Needs common.js
(async () => {
  const { kind, horizontal, centre } = document.body.dataset;
  const sideways = horizontal === "true";
  const content = document.getElementById("content");
  const { token, palette, rupees } = FX;

  const data = await FX.load(kind);
  if (!data) return;
  content.hidden = false;
  FX.renderCards(document.getElementById("kpis"), data.cards);

  Chart.defaults.font.family = token("--fx-font");
  Chart.defaults.font.size = 14;
  Chart.defaults.color = token("--fx-text");
  Chart.defaults.maintainAspectRatio = false;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) Chart.defaults.animation = false;

  // Writes the rupee value at the end of every bar
  const barValues = {
    id: "barValues",
    afterDatasetsDraw(chart) {
      const { ctx } = chart;
      ctx.save();
      ctx.font = `600 14px ${token("--fx-font")}`;
      ctx.fillStyle = token("--fx-text");
      ctx.textAlign = sideways ? "left" : "center";
      ctx.textBaseline = sideways ? "middle" : "bottom";
      chart.getDatasetMeta(0).data.forEach((bar, i) => {
        const text = rupees(chart.data.datasets[0].data[i]);
        ctx.fillText(text, bar.x + (sideways ? 8 : 0), bar.y - (sideways ? 0 : 4));
      });
      ctx.restore();
    },
  };

  // Writes the total inside the doughnut
  const centreTotal = {
    id: "centreTotal",
    afterDatasetsDraw(chart) {
      const arc = chart.getDatasetMeta(0).data[0];
      if (!arc) return;
      const { ctx } = chart;
      ctx.save();
      ctx.textAlign = "center";
      ctx.fillStyle = token("--fx-primary-dark");
      const size = Math.min(22, arc.innerRadius * 0.26); // shrinks to fit small screens
      ctx.font = `700 ${size}px ${token("--fx-font")}`;
      ctx.fillText(rupees(data.total), arc.x, arc.y);
      ctx.font = `${Math.min(13, size * 0.6)}px ${token("--fx-font")}`;
      ctx.fillText(centre, arc.x, arc.y + size * 0.9);
      ctx.restore();
    },
  };

  // Long names wrap onto two lines on narrow charts
  function wrapLabel(value) {
    const label = this.getLabelForValue(value);
    return this.chart.width < 520 ? label.split(" ") : label;
  }

  const labelAxis = { grid: { display: false }, ticks: { autoSkip: false, callback: wrapLabel } };
  const valueAxis = { display: false, beginAtZero: true };

  new Chart(document.getElementById("bar-chart"), {
    type: "bar",
    data: {
      labels: data.bars.labels,
      datasets: [{
        data: data.bars.values,
        backgroundColor: token("--fx-primary"),
        borderRadius: 6,
        maxBarThickness: sideways ? 56 : 150,
      }],
    },
    options: {
      indexAxis: sideways ? "y" : "x",
      layout: { padding: sideways ? { right: 90 } : { top: 28 } },
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: (item) => " " + rupees(item.raw) } },
      },
      scales: sideways ? { x: valueAxis, y: labelAxis } : { x: labelAxis, y: valueAxis },
    },
    plugins: [barValues],
  });

  new Chart(document.getElementById("share-chart"), {
    type: "doughnut",
    data: {
      labels: data.distribution.labels.map((l, i) => `${l} · ${data.distribution.values[i].toFixed(1)}%`),
      datasets: [{ data: data.distribution.values, backgroundColor: palette, borderWidth: 2 }],
    },
    options: {
      cutout: "62%",
      layout: { padding: 8 },
      plugins: {
        legend: { position: "bottom", labels: { boxWidth: 14, font: { size: 15 }, padding: 14 } },
        tooltip: { callbacks: { label: (item) => " " + rupees((data.total * item.raw) / 100) } },
      },
    },
    plugins: [centreTotal],
  });
})();