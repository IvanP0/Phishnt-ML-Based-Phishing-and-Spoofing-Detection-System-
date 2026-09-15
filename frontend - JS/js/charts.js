import { API_URL } from './config.js';
import {
    state, setRiskChartInstance, setTimeChartInstance, setUserScopedChartInstance,
    setAdminTimeChartInstance, getRiskChartInstance, getTimeChartInstance,
    getUserScopedChartInstance, getAdminTimeChartInstance
} from './state.js';
import { showDetail } from './history.js';
import { formatScanTime } from './utils.js';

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

export function renderTimeChart(scans) {
    const countsByDate = {};
    scans.forEach(scan => {
        if (!scan.received_at) return;
        const date = new Date(scan.received_at);
        if (isNaN(date.getTime())) return;
        const dateStr = date.toISOString().split("T")[0];
        countsByDate[dateStr] = (countsByDate[dateStr] || 0) + 1;
    });

    const sortedDates = Object.keys(countsByDate).sort();

    if (getTimeChartInstance()) {
        getTimeChartInstance().destroy();
    }

    const instance = new Chart(document.getElementById("time-chart"), {
        type: "line",
        data: {
            labels: sortedDates,
            datasets: [{
                label: "Scans",
                data: sortedDates.map(d => countsByDate[d]),
                borderColor: "#5b7cfa",
                backgroundColor: "rgba(91,124,250,0.15)",
                tension: 0.3,
                fill: true
            }]
        },
        options: {
            plugins: { legend: { labels: { color: "#e6e8ee" } } },
            scales: {
                x: { ticks: { color: "#8b93ab" }, grid: { color: "#232838" } },
                y: { ticks: { color: "#8b93ab" }, grid: { color: "#232838" }, beginAtZero: true }
            }
        }
    });
    setTimeChartInstance(instance);
}

export function renderAdminTimeChart(scans) {
    const countsByDate = {};
    scans.forEach(scan => {
        if (!scan.received_at) return;
        const date = new Date(scan.received_at);
        if (isNaN(date.getTime())) return;
        const dateStr = date.toISOString().split("T")[0];
        countsByDate[dateStr] = (countsByDate[dateStr] || 0) + 1;
    });

    const sortedDates = Object.keys(countsByDate).sort();

    if (getAdminTimeChartInstance()) {
        getAdminTimeChartInstance().destroy();
    }

    const instance = new Chart(document.getElementById("admin-time-chart"), {
        type: "line",
        data: {
            labels: sortedDates,
            datasets: [{
                label: "All Scans",
                data: sortedDates.map(d => countsByDate[d]),
                borderColor: "#5b7cfa",
                backgroundColor: "rgba(91,124,250,0.15)",
                tension: 0.3,
                fill: true
            }]
        },
        options: {
            plugins: { legend: { labels: { color: "#e6e8ee" } } },
            scales: {
                x: { ticks: { color: "#8b93ab" } },
                y: { ticks: { color: "#8b93ab" }, beginAtZero: true }
            }
        }
    });
    setAdminTimeChartInstance(instance);
}

export function renderUserScopedChart(username, scans) {
    const card = document.getElementById("user-scoped-chart-card");
    document.getElementById("user-scoped-chart-title").innerText = `${username}'s Scan Trend`;
    card.style.display = "block";

    const countsByDate = {};
    scans.forEach(scan => {
        if (!scan.received_at) return;
        const date = new Date(scan.received_at);
        if (isNaN(date.getTime())) return;
        const dateStr = date.toISOString().split("T")[0];
        countsByDate[dateStr] = (countsByDate[dateStr] || 0) + 1;
    });
    const sortedDates = Object.keys(countsByDate).sort();

    if (getUserScopedChartInstance()) {
        getUserScopedChartInstance().destroy();
    }

    const instance = new Chart(document.getElementById("user-scoped-chart"), {
        type: "line",
        data: {
            labels: sortedDates,
            datasets: [{
                label: username,
                data: sortedDates.map(d => countsByDate[d]),
                borderColor: "#5b7cfa",
                backgroundColor: "rgba(91,124,250,0.15)",
                tension: 0.3,
                fill: true
            }]
        },
        options: {
            plugins: { legend: { labels: { color: "#e6e8ee" } } },
            scales: {
                x: { ticks: { color: "#8b93ab" } },
                y: { ticks: { color: "#8b93ab" }, beginAtZero: true }
            }
        }
    });
    setUserScopedChartInstance(instance);
}

export function filterScanListByTier(tier) {
    document.getElementById("clear-filter-btn").style.display = "inline-block";
    const list = document.getElementById("scan-list");
    list.innerHTML = "";

    const filtered = window.currentScansForChart.filter(scan => scan.risk_tier === tier);
    document.getElementById("history-title").innerText = `${tier} Risk Scans (${filtered.length})`;

    filtered.forEach(scan => {
        const riskClass = "risk-" + scan.risk_tier.toLowerCase();
        const percentage = (scan.probability * 100).toFixed(0);
        const item = document.createElement("div");
        item.className = "scan-item";
        item.innerHTML = `
            <strong>Header:</strong> ${scan.subject}<br>
            <strong>Scanned:</strong> ${formatScanTime(scan.received_at)}<br>
            <strong>Score:</strong> <span class="risk-badge ${riskClass}">${scan.risk_tier}</span>
            <span class="risk-percent">${percentage}%</span>
        `;
        item.addEventListener("click", () => showDetail(scan));
        list.appendChild(item);
    });

    list.scrollIntoView({ behavior: "smooth", block: "start" });
    document.getElementById("clear-filter-btn").addEventListener("click", async () => {
        document.getElementById("clear-filter-btn").style.display = "none";
        const { loadHistory } = await import('./history.js');
        loadHistory();
    });
}