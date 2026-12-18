// Dashboard charts. Data comes from #dashboard-data, amounts are in pence.

(function () {
  const dataTag = document.getElementById("dashboard-data");
  if (!dataTag) return;

  // CDN blocked or offline
  if (typeof Chart === "undefined") {
    document.querySelectorAll(".chart-box").forEach((box) => {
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

  const GREEN = "#16a34a";
  const RED = "#f87171";
  const GRID = "#eef0f3";

  Chart.defaults.font.family = "Inter, system-ui, sans-serif";
  Chart.defaults.color = "#64748b";

  const sharedOptions = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: "index", intersect: false },
    scales: {
      x: { grid: { display: false } },
      y: {
        beginAtZero: true,
        grid: { color: GRID },
        border: { display: false },
        ticks: { callback: (value) => gbpShort.format(value), maxTicksLimit: 5 },
      },
    },
    plugins: {
      tooltip: {
        callbacks: { label: (item) => ` ${item.dataset.label}: ${gbp.format(item.parsed.y)}` },
      },
    },
  };

  // income vs expenses, last 6 months
  new Chart(document.getElementById("income-expenses-chart"), {
    type: "bar",
    data: {
      labels: data.monthly.map((m) => m.label),
      datasets: [
        { label: "Income", data: data.monthly.map((m) => toPounds(m.income)), backgroundColor: GREEN, borderRadius: 6, maxBarThickness: 28 },
        { label: "Expenses", data: data.monthly.map((m) => toPounds(m.expenses)), backgroundColor: RED, borderRadius: 6, maxBarThickness: 28 },
      ],
    },
    options: {
      ...sharedOptions,
      plugins: {
        ...sharedOptions.plugins,
        legend: { position: "bottom", labels: { boxWidth: 10, boxHeight: 10, useBorderRadius: true, borderRadius: 3 } },
      },
    },
  });

  // cumulative spending this month, with the budget limit as a dashed line
  const spendingDatasets = [];

  if (data.limit !== null) {
    spendingDatasets.push({
      label: "Budget limit",
      data: data.daily.map(() => toPounds(data.limit)),
      borderColor: "#f87171",
      borderDash: [6, 5],
      borderWidth: 1.5,
      pointRadius: 0,
      pointHoverRadius: 0,
      fill: false,
    });
  }

  new Chart(document.getElementById("monthly-spending-chart"), {
    type: "line",
    data: {
      labels: data.daily.map((d) => d.day),
      datasets: [...spendingDatasets, {
        label: "Spent so far",
        data: data.daily.map((d) => toPounds(d.total)),
        borderColor: GREEN,
        backgroundColor: "rgba(22, 163, 74, 0.10)",
        fill: true,
        cubicInterpolationMode: "monotone", // avoids the curve dipping between points
        pointRadius: 0,
        pointHoverRadius: 4,
        borderWidth: 2,
      }],
    },
    options: {
      ...sharedOptions,
      plugins: {
        ...sharedOptions.plugins,
        legend: { display: false },
        tooltip: {
          callbacks: {
            title: (items) => `${items[0].label} ${data.monthName}`,
            label: (item) => ` ${item.dataset.label}: ${gbp.format(item.parsed.y)}`,
          },
        },
      },
    },
  });
})();
