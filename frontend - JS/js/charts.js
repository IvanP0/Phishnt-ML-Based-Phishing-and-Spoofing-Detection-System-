export async function renderRiskChart() {
    const response = await fetch(`${API_URL}/scans`, {
        headers: { "Authorization": `Bearer ${state.token}` }
    });
    const scans = await response.json();

    window.currentScansForChart = scans;

    const counts = { Low: 0, Medium: 0, High: 0, Critical: 0 };
    scans.forEach(scan => { counts[scan.risk_tier]++; });
    const total = scans.length;

    if (getRiskChartInstance()) {
        getRiskChartInstance().destroy();
    }

    const instance = new Chart(document.getElementById("risk-chart"), {
        type: "doughnut",
        data: {
            labels: Object.keys(counts),
            datasets: [{
                data: Object.values(counts),
                backgroundColor: ["#3ddc84", "#ffb84d", "#ff8a4d", "#ff5c5c"]
            }]
        },
        options: {
            maintainAspectRatio: true,
            onClick: (event, elements) => {
                if (elements.length > 0) {
                    const index = elements[0].index;
                    const tier = getRiskChartInstance().data.labels[index];
                    filterScanListByTier(tier);
                }
            },
            plugins: {
                legend: {
                    labels: {
                        color: "#e6e8ee",
                        generateLabels: (chart) => {
                            const data = chart.data.datasets[0].data;
                            return chart.data.labels.map((label, i) => ({
                                text: `${label}: ${data[i]}/${total}`,
                                fillStyle: chart.data.datasets[0].backgroundColor[i],
                                fontColor: "#e6e8ee",
                                strokeStyle: chart.data.datasets[0].backgroundColor[i]
                            }));
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: (context) => {
                            const value = context.raw;
                            const percentage = total > 0 ? ((value / total) * 100).toFixed(0) : 0;
                            return `${context.label}: ${value}/${total} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
    setRiskChartInstance(instance);
}