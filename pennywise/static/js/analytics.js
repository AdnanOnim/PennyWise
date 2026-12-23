
// Analytics charts.
// Amounts are stored in the currency's minor units.

(function () {
  const dataTag = document.getElementById("analytics-data");
  if (!dataTag) return;

  // Show a fallback message if Chart.js cannot load.
  if (typeof Chart === "undefined") {
    document
      .querySelectorAll(".chart-box, .doughnut-box")
      .forEach((box) => {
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

  const currencyShort = new Intl.NumberFormat("en-GB", {
    style: "currency",
    currency: data.currency,
    notation: "compact",
    maximumFractionDigits: 1,
  });

  // Keep these colours consistent with style.css.
  const CATEGORY_COLOURS = {
    Salary: "#22c55e",
    Food: "#fb923c",
    Transport: "#60a5fa",
    Shopping: "#f472b6",
    Bills: "#fbbf24",
    Entertainment: "#a78bfa",
    Other: "#94a3b8",
  };

  const colourFor = (category) =>
    CATEGORY_COLOURS[category] || "#94a3b8";

  Chart.defaults.font.family = "Inter, system-ui, sans-serif";
  Chart.defaults.color = "#64748b";

  // Shared currency axis settings.
  const moneyAxis = {
    grid: {
      color: "#eef0f3",
    },

    border: {
      display: false,
    },

    ticks: {
      callback: (value) => currencyShort.format(value),
      maxTicksLimit: 6,
    },
  };

  // Shared currency tooltip settings.
  const moneyTooltip = {
    callbacks: {
      label: (item) =>
        ` ${item.dataset.label}: ${currencyFormatter.format(item.parsed.y)}`,
    },
  };

  const bottomLegend = {
    position: "bottom",

    labels: {
      boxWidth: 10,
      boxHeight: 10,
      useBorderRadius: true,
      borderRadius: 3,
    },
  };

  // Income, expenses and savings chart.
  new Chart(document.getElementById("cashflow-chart"), {
    data: {
      labels: data.labels,

      datasets: [
        {
          type: "line",
          label: "Savings",
          data: data.savings.map(toMajorUnits),
          borderColor: "#0f766e",
          backgroundColor: "#0f766e",
          borderWidth: 2,
          pointRadius: 3,
          pointHoverRadius: 5,
          cubicInterpolationMode: "monotone",
          order: 0,
        },

        {
          type: "bar",
          label: "Income",
          data: data.income.map(toMajorUnits),
          backgroundColor: "#16a34a",
          borderRadius: 6,
          maxBarThickness: 32,
          order: 1,
        },

        {
          type: "bar",
          label: "Expenses",
          data: data.expenses.map(toMajorUnits),
          backgroundColor: "#f87171",
          borderRadius: 6,
          maxBarThickness: 32,
          order: 1,
        },
      ],
    },

    options: {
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

        y: moneyAxis,
      },

      plugins: {
        legend: bottomLegend,
        tooltip: moneyTooltip,
      },
    },
  });

  // Monthly spending trends by category.
  const trendDatasets = Object.entries(data.categoryTrends).map(
    ([category, values]) => ({
      label: category,
      data: values.map(toMajorUnits),
      backgroundColor: colourFor(category),
      stack: "spending",
      maxBarThickness: 32,
    })
  );

  new Chart(document.getElementById("trend-chart"), {
    type: "bar",

    data: {
      labels: data.labels,
      datasets: trendDatasets,
    },

    options: {
      responsive: true,
      maintainAspectRatio: false,

      interaction: {
        mode: "index",
        intersect: false,
      },

      scales: {
        x: {
          stacked: true,

          grid: {
            display: false,
          },
        },

        y: {
          ...moneyAxis,
          stacked: true,
          beginAtZero: true,
        },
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

  // Spending breakdown by category.
  const categoryCanvas = document.getElementById("category-chart");

  if (categoryCanvas) {
    new Chart(categoryCanvas, {
      type: "doughnut",

      data: {
        labels: data.categories.map((c) => c.category),

        datasets: [
          {
            data: data.categories.map((c) => toMajorUnits(c.total)),
            backgroundColor: data.categories.map((c) =>
              colourFor(c.category)
            ),
            borderColor: "#fff",
            borderWidth: 2,
          },
        ],
      },

      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "68%",

        plugins: {
          legend: {
            display: false,
          },

          tooltip: {
            callbacks: {
              label: (item) =>
                ` ${item.label}: ${currencyFormatter.format(item.parsed)}`,
            },
          },
        },
      },
    });
  }
})();
