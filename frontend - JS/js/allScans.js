import { API_URL } from './config.js';
import { state } from './state.js';
import { renderUserScopedChart } from './charts.js';
import { setButtonLoading, resetButton, showToast, formatScanTime } from './utils.js';
import { runDeepScan, renderDeepScanResult } from './deepscan.js';

export function renderAllScans() {
    const list = document.getElementById("all-scans-list");
    list.innerHTML = "";

    const nameFilter = document.getElementById("user-id-filter").value.trim().toLowerCase();
    const dateFrom = document.getElementById("date-from").value;
    const dateTo = document.getElementById("date-to").value;

    let scans = window.allScans;

    if (dateFrom) {
        const fromDate = new Date(dateFrom);
        scans = scans.filter(s => s.received_at && new Date(s.received_at) >= fromDate);
    }
    if (dateTo) {
        const toDate = new Date(dateTo);
        toDate.setHours(23, 59, 59, 999);
        scans = scans.filter(s => s.received_at && new Date(s.received_at) <= toDate);
    }

    const sortValue = document.getElementById("all-scans-sort").value;
    scans = [...scans].sort((a, b) => {
        if (sortValue === "date-desc") return new Date(b.received_at) - new Date(a.received_at);
        if (sortValue === "date-asc") return new Date(a.received_at) - new Date(b.received_at);
        if (sortValue === "score-desc") return b.probability - a.probability;
        if (sortValue === "score-asc") return a.probability - b.probability;
        return 0;
    });

    if (state.currentUser.role !== "admin") {
        if (nameFilter) {
            scans = scans.filter(s => s.subject.toLowerCase().includes(nameFilter));
        }

        if (scans.length === 0) {
            list.innerHTML = '<p class="empty-state">No scans match your filters.</p>';
            return;
        }

        scans.forEach(scan => {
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
            item.addEventListener("click", () => showAllScansDetail(scan));
            list.appendChild(item);
        });
        return;
    }

    const groups = {};
    scans.forEach(scan => {
        const key = scan.username || "You";
        if (!groups[key]) groups[key] = [];
        groups[key].push(scan);
    });

    const matchingUsernames = Object.keys(groups).filter(name =>
        !nameFilter || name.toLowerCase().includes(nameFilter)
    );

    if (matchingUsernames.length === 0) {
        list.innerHTML = '<p class="empty-state">No scans match your filters.</p>';
        document.getElementById("user-scoped-chart-card").style.display = "none";
        return;
    }

    matchingUsernames.sort((a, b) => {
        const avgA = groups[a].reduce((sum, s) => sum + s.probability, 0) / groups[a].length;
        const avgB = groups[b].reduce((sum, s) => sum + s.probability, 0) / groups[b].length;
        return avgB - avgA;
    });

    matchingUsernames.forEach(username => {
        const userScans = groups[username];
        const avgProbability = userScans.reduce((sum, s) => sum + s.probability, 0) / userScans.length;
        const criticalCount = userScans.filter(s => s.risk_tier === "Critical").length;
        const highCount = userScans.filter(s => s.risk_tier === "High").length;

        const folder = document.createElement("div");
        folder.className = "user-folder";

        const header = document.createElement("div");
        header.className = "user-folder-header";
        header.innerHTML = `
            <div>
                <strong>${username}</strong>
                <span class="risk-percent">${userScans.length} scan(s)</span>
            </div>
            <div>
                <span class="risk-percent">Avg risk: ${(avgProbability * 100).toFixed(0)}%</span>
                ${criticalCount > 0 ? `<span class="risk-badge risk-critical" style="margin-left:6px;">${criticalCount} Critical</span>` : ""}
                ${highCount > 0 ? `<span class="risk-badge risk-high" style="margin-left:6px;">${highCount} High</span>` : ""}
            </div>
        `;

        const itemsContainer = document.createElement("div");
        itemsContainer.className = "user-folder-items";
        itemsContainer.style.display = "none";

        groups[username].forEach(scan => {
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
            item.addEventListener("click", () => showAllScansDetail(scan));
            itemsContainer.appendChild(item);
        });

        header.addEventListener("click", () => {
            itemsContainer.style.display = itemsContainer.style.display === "none" ? "block" : "none";
        });

        folder.appendChild(header);
        folder.appendChild(itemsContainer);
        list.appendChild(folder);
    });

    if (nameFilter && matchingUsernames.length === 1) {
        renderUserScopedChart(matchingUsernames[0], groups[matchingUsernames[0]]);
    } else {
        document.getElementById("user-scoped-chart-card").style.display = "none";
    }
}


export async function showAllScansDetail(scan) {
    const response = await fetch(`${API_URL}/explain/${scan.id}`, {
        headers: { "Authorization": `Bearer ${state.token}` }
    });
    const explanation = await response.json();

    const detail = document.getElementById("all-scans-detail");
    const keywordChips = explanation.matched_keywords.map(k => `<span class="keyword-chip">${k}</span>`).join("");
    const termChips = explanation.top_terms.map(t => `<span class="keyword-chip">${t}</span>`).join("");

    detail.innerHTML = `
        <h2>${scan.subject}</h2>
        <p><strong>From:</strong> ${scan.sender}</p>
        <p><strong>Risk:</strong> ${scan.risk_tier} (${(scan.probability * 100).toFixed(0)}%)</p>
        <h3>Flagged Keywords</h3>
        <p>${keywordChips || "None found"}</p>
        <h3>Top Contributing Terms</h3>
        <p>${termChips || "None found"}</p>
        <button id="all-scans-deep-scan-btn">Deep Scan Link</button>
        <div id="all-scans-deep-scan-result"></div>
    `;

    document.getElementById("all-scans-deep-scan-btn").addEventListener("click", async () => {
        const resultDiv = document.getElementById("all-scans-deep-scan-result");
        resultDiv.innerHTML = "<p>Scanning... (this can take up to 30 seconds)</p>";
        const btn = document.getElementById("all-scans-deep-scan-btn");
        setButtonLoading(btn, "Scanning...");

        const scanResponse = await fetch(`${API_URL}/deep-scan/${scan.id}`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${state.token}` }
        });

        resetButton(btn);

        if (!scanResponse.ok) {
            const error = await scanResponse.json();
            resultDiv.innerHTML = `<p>Error: ${error.detail}</p>`;
            return;
        }

        const result = await scanResponse.json();
        renderDeepScanResult(result, resultDiv);
    });
}

export function initAllScansFilters() {
    document.getElementById("user-id-filter").addEventListener("input", renderAllScans);
    document.getElementById("date-from").addEventListener("input", renderAllScans);
    document.getElementById("date-to").addEventListener("input", renderAllScans);
    document.getElementById("all-scans-sort").addEventListener("change", renderAllScans);
}

export function initExportHandler() {
    document.getElementById("export-csv-btn").addEventListener("click", async () => {
        const btn = document.getElementById("export-csv-btn");
        setButtonLoading(btn, "Exporting...");

        const response = await fetch(`${API_URL}/csv-fetch`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${state.token}` }
        });

        resetButton(btn);

        if (!response.ok) {
            showToast("Failed to export CSV.", "error");
            return;
        }

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "scan_export.csv";
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

        showToast("Export downloaded.", "success");
    });
}