// Analytics charts. Data comes from #analytics-data, amounts are in pence.

(function () {
  const dataTag = document.getElementById("analytics-data");
  if (!dataTag) return;

  if (typeof Chart === "undefined") {
    document.querySelectorAll(".chart-box, .doughnut-box").forEach((box) => {
      box.innerHTML = '<p class="muted chart-fallback">Charts couldn\'t load. Check your internet connection.</p>';
    });
    return;
  }

  const data = JSON.parse(dataTag.textContent);
  const toPounds = (pence) => pence / data.scale;
  const gbp = new Intl.NumberFormat("en-GB", { style: "currency", currency: data.currency });
  const gbpShort = new Intl.NumberFormat("en-GB", {
    style: "currency", currency: data.currency, notation: "compact", maximumFractionDigits: 1,
  });

  // keep in sync with .cat-fill-* in style.css
  const CATEGORY_COLOURS = {
    Salary: "#22c55e", Food: "#fb923c", Transport: "#60a5fa", Shopping: "#f472b6",
    Bills: "#fbbf24", Entertainment: "#a78bfa", Other: "#94a3b8",
  };
  const colourFor = (category) => CATEGORY_COLOURS[category] || "#94a3b8";

  Chart.defaults.font.family = "Inter, system-ui, sans-serif";
  Chart.defaults.color = "#64748b";

  const moneyAxis = {
    grid: { color: "#eef0f3" },
    border: { display: false },
    ticks: { callback: (value) => gbpShort.format(value), maxTicksLimit: 6 },
  };
  const moneyTooltip = {
    callbacks: { label: (item) => ` ${item.dataset.label}: ${gbp.format(item.parsed.y)}` },
  };
  const bottomLegend = {
    position: "bottom",
    labels: { boxWidth: 10, boxHeight: 10, useBorderRadius: true, borderRadius: 3 },
  };

  // income/expenses bars with a savings line
  new Chart(document.getElementById("cashflow-chart"), {
    data: {
      labels: data.labels,
      datasets: [
        {
          type: "line", label: "Savings", data: data.savings.map(toPounds),
          borderColor: "#0f766e", backgroundColor: "#0f766e", borderWidth: 2,
          pointRadius: 3, pointHoverRadius: 5,
          cubicInterpolationMode: "monotone",
          order: 0, // draw on top of the bars
        },
        { type: "bar", label: "Income", data: data.income.map(toPounds), backgroundColor: "#16a34a", borderRadius: 6, maxBarThickness: 32, order: 1 },
        { type: "bar", label: "Expenses", data: data.expenses.map(toPounds), backgroundColor: "#f87171", borderRadius: 6, maxBarThickness: 32, order: 1 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      scales: { x: { grid: { display: false } }, y: moneyAxis },
      plugins: { legend: bottomLegend, tooltip: moneyTooltip },
    },
  });

  // monthly spending stacked by category
  const trendDatasets = Object.entries(data.categoryTrends).map(([category, values]) => ({
    label: category,
    data: values.map(toPounds),
    backgroundColor: colourFor(category),
    stack: "spending",
    maxBarThickness: 32,
  }));

  new Chart(document.getElementById("trend-chart"), {
    type: "bar",
    data: { labels: data.labels, datasets: trendDatasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      scales: {
        x: { stacked: true, grid: { display: false } },
        y: { ...moneyAxis, stacked: true, beginAtZero: true },
      },
      plugins: {
        legend: bottomLegend,
        tooltip: {
          ...moneyTooltip,
          filter: (item) => item.parsed.y > 0,
        },
      },
    },
  });

  // share of spending by category
  const categoryCanvas = document.getElementById("category-chart");
  if (categoryCanvas) {
    new Chart(categoryCanvas, {
      type: "doughnut",
      data: {
        labels: data.categories.map((c) => c.category),
        datasets: [{
          data: data.categories.map((c) => toPounds(c.total)),
          backgroundColor: data.categories.map((c) => colourFor(c.category)),
          borderColor: "#fff",
          borderWidth: 2,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "68%",
        plugins: {
          legend: { display: false }, // custom legend in the template
          tooltip: { callbacks: { label: (item) => ` ${item.label}: ${gbp.format(item.parsed)}` } },
        },
      },
    });
  }
})();
