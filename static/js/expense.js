// Expense Analysis page (templates/expense.html). Needs common.js
(async () => {
  const charts = document.getElementById("charts");
  const { token, palette, rupees } = FX;

  const data = await FX.load("expense");
  if (!data) return;
  charts.hidden = false;
  FX.renderCards(document.getElementById("kpis"), data.cards);
  document.getElementById("total").textContent = rupees(data.total);
  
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
      const sideways = chart.options.indexAxis === "y";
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

  // Writes the monthly total inside the doughnut
  const centreTotal = {
    id: "centreTotal",
    afterDatasetsDraw(chart) {
      const arc = chart.getDatasetMeta(0).data[0];
      if (!arc) return;
      const { ctx } = chart;
      ctx.save();
      ctx.textAlign = "center";
      ctx.fillStyle = token("--fx-primary-dark");
      ctx.font = `700 20px ${token("--fx-font")}`;
      ctx.fillText(rupees(data.total), arc.x, arc.y);
      ctx.font = `13px ${token("--fx-font")}`;
      ctx.fillText("per month", arc.x, arc.y + 18);
      ctx.restore();
    },
  };

  const money = { callbacks: { label: (item) => " " + rupees(item.raw) } };

  new Chart(document.getElementById("category-chart"), {
    type: "bar",
    data: {
      labels: data.by_category.labels,
      datasets: [{ data: data.by_category.values, backgroundColor: token("--fx-primary"), borderRadius: 6 }],
    },
    options: {
      indexAxis: "y",
      layout: { padding: { right: 70 } },
      plugins: { legend: { display: false }, tooltip: money },
      scales: {
        x: { display: false, beginAtZero: true },
        y: {
          grid: { display: false },
          ticks: {
            autoSkip: false,
            // on phones, long names wrap onto two lines
            callback(value) {
              const label = this.getLabelForValue(value);
              return this.chart.width < 420 ? label.split(" ") : label;
            },
          },
        },
      },
    },
    plugins: [barValues],
  });

  new Chart(document.getElementById("type-chart"), {
    type: "bar",
    data: {
      labels: data.by_type.labels,
      datasets: [{
        data: data.by_type.values,
        // colour follows the name, so Fixed and Variable never swap colours
        backgroundColor: data.by_type.labels.map((l) => (l === "Fixed" ? palette[4] : palette[0])),
        borderRadius: 6,
        maxBarThickness: 120,
      }],
    },
    options: {
      layout: { padding: { top: 24 } },
      plugins: { legend: { display: false }, tooltip: money },
      scales: { y: { display: false, beginAtZero: true }, x: { grid: { display: false } } },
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
      cutout: "65%",
      plugins: {
        legend: { position: window.innerWidth > 600 ? "right" : "bottom", labels: { boxWidth: 14 } },
        tooltip: { callbacks: { label: (item) => " " + rupees((data.total * item.raw) / 100) } },
      },
    },
    plugins: [centreTotal],
  });
})();