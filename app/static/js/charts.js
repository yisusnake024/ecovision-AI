document.addEventListener("DOMContentLoaded", () => {
  const stats = window.ECOVISION_STATS;
  if (!stats || typeof Chart === "undefined") return;

  const labels = Object.keys(stats.by_category || {});
  const values = Object.values(stats.by_category || {});

  const categoryCtx = document.getElementById("categoryChart");
  if (categoryCtx) {
    new Chart(categoryCtx, {
      type: "doughnut",
      data: {
        labels: labels.length ? labels : ["Sin datos"],
        datasets: [
          {
            data: values.length ? values : [1],
            backgroundColor: ["#10b981", "#3b82f6", "#eab308", "#94a3b8", "#b45309", "#ef4444"],
          },
        ],
      },
      options: {
        plugins: { legend: { labels: { color: "#9ca3af" } } },
      },
    });
  }

  const trendCtx = document.getElementById("trendChart");
  if (trendCtx) {
    new Chart(trendCtx, {
      type: "bar",
      data: {
        labels: labels.length ? labels : ["—"],
        datasets: [
          {
            label: "Clasificaciones",
            data: values.length ? values : [0],
            backgroundColor: "#10b981",
          },
        ],
      },
      options: {
        scales: {
          x: { ticks: { color: "#9ca3af" }, grid: { color: "rgba(255,255,255,0.05)" } },
          y: { ticks: { color: "#9ca3af" }, grid: { color: "rgba(255,255,255,0.05)" } },
        },
        plugins: { legend: { labels: { color: "#9ca3af" } } },
      },
    });
  }
});
