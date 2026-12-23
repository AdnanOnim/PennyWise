
// Dashboard charts.
// Amounts are stored in the currency's minor units.

(function () {
  const dataTag = document.getElementById("dashboard-data");
  if (!dataTag) return;

  // Show a fallback message if Chart.js cannot load.
  if (typeof Chart === "undefined") {
    document.querySelectorAll(".chart-box").forEach((box) => {
      box.innerHTML =
        '<p class="muted chart-fallback">Charts couldn\'t load. Check your internet connection.</p>';
    });
    return;
  }

  const data = JSON.parse(dataTag.textContent);

  // Convert minor units into the actual currency amount.
  const toMajorUnits = (minorUnits) => minorUnits / data.scale;

  // Format amounts using the selected currency.
  const currencyFormatter = new Intl.NumberFormat("en-GB", {
    style: "currency",
    currency: data.currency,
  });

  // Shorter amounts for chart axis labels.
  const currencyShort = new Intl.NumberFormat("en-GB", {
    style: "currency",
    currency: data.currency,
    notation: "compact",
    maximumFractionDigits: 1,
  });

  const GREEN = "#16a34a";
  const RED = "#f87171";
  const GRID = "#eef0f3";

  Chart.defaults.font.family = "Inter, system-ui, sans-serif";
  Chart.defaults.color = "#64748b";

  const sharedOptions = {
    responsive: true,
    maintainAspectRatio: false,

    interaction: {
      mode: "index",
      intersect: false,
    },

    scales: {
      x: {
        grid: {
          display: false,
        },
      },

      y: {
        beginAtZero: true,

        grid: {
          color: GRID,
        },

        border: {
          display: false,
        },

        ticks: {
          callback: (value) => currencyShort.format(value),
          maxTicksLimit: 5,
        },
      },
    },

    plugins: {
      tooltip: {
        callbacks: {
          label: (item) =>
            ` ${item.dataset.label}: ${currencyFormatter.format(item.parsed.y)}`,
        },
      },
    },
  };

  // Income vs expenses over the last six months.
  new Chart(document.getElementById("income-expenses-chart"), {
    type: "bar",

    data: {
      labels: data.monthly.map((m) => m.label),

      datasets: [
        {
          label: "Income",
          data: data.monthly.map((m) => toMajorUnits(m.income)),
          backgroundColor: GREEN,
          borderRadius: 6,
          maxBarThickness: 28,
        },

        {
          label: "Expenses",
          data: data.monthly.map((m) => toMajorUnits(m.expenses)),
          backgroundColor: RED,
          borderRadius: 6,
          maxBarThickness: 28,
        },
      ],
    },

    options: {
      ...sharedOptions,

      plugins: {
        ...sharedOptions.plugins,

        legend: {
          position: "bottom",

          labels: {
            boxWidth: 10,
            boxHeight: 10,
            useBorderRadius: true,
            borderRadius: 3,
          },
        },
      },
    },
  });

  // Monthly spending and budget limit.
  const spendingDatasets = [];

  if (data.limit !== null) {
    spendingDatasets.push({
      label: "Budget limit",
      data: data.daily.map(() => toMajorUnits(data.limit)),
      borderColor: RED,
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

      datasets: [
        ...spendingDatasets,

        {
          label: "Spent so far",
          data: data.daily.map((d) => toMajorUnits(d.total)),
          borderColor: GREEN,
          backgroundColor: "rgba(22, 163, 74, 0.10)",
          fill: true,
          cubicInterpolationMode: "monotone",
          pointRadius: 0,
          pointHoverRadius: 4,
          borderWidth: 2,
        },
      ],
    },

    options: {
      ...sharedOptions,

      plugins: {
        ...sharedOptions.plugins,

        legend: {
          display: false,
        },

        tooltip: {
          callbacks: {
            title: (items) =>
              `${items[0].label} ${data.monthName}`,

            label: (item) =>
              ` ${item.dataset.label}: ${currencyFormatter.format(item.parsed.y)}`,
          },
        },
      },
    },
  });
})();
