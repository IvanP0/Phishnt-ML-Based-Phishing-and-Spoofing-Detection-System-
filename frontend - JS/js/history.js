import { API_URL } from './config.js';
import { state } from './state.js';
import { renderRiskChart, renderTimeChart } from './charts.js';
import { runDeepScan } from './deepscan.js';
import { formatScanTime, setButtonLoading, resetButton, showToast } from './utils.js';

export async function loadHistory() {
    const response = await fetch(`${API_URL}/scans`, {
        headers: { "Authorization": `Bearer ${state.token}` }
    });

    if (!response.ok) {
        if (response.status === 401) {
            localStorage.removeItem("token");
            location.reload();
        }
        return;
    }

    const scans = await response.json();
    window.allScans = scans;

    document.getElementById("history-title").innerText =
        state.currentUser.role === "admin" ? "All Users' Scans" : "Your Scans";

    const list = document.getElementById("scan-list");
    list.innerHTML = "";

    if (scans.length === 0) {
        list.innerHTML = '<p class="empty-state">No scans yet — upload your first email above to get started.</p>';
        renderRiskChart();
        renderTimeChart(scans);
        return;
    }

    const recentScans = scans.slice(0, 5);
    recentScans.forEach(scan => {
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

    renderRiskChart();
    renderTimeChart(scans);
}

export async function showDetail(scan) {
    const response = await fetch(`${API_URL}/explain/${scan.id}`, {
        headers: { "Authorization": `Bearer ${state.token}` }
    });
    const explanation = await response.json();

    const detail = document.getElementById("scan-detail");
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
        <button id="deep-scan-btn">Deep Scan Link</button>
        <button id="delete-scan-btn" style="background: var(--critical); margin-top:10px;">Delete Scan</button>
        <div id="deep-scan-result"></div>
    `;
    document.getElementById("scan-detail").scrollIntoView({ behavior: "smooth", block: "start" });
    document.getElementById("deep-scan-btn").addEventListener("click", () => runDeepScan(scan.id));
    document.getElementById("delete-scan-btn").addEventListener("click", async () => {
        if (!confirm("Delete this scan permanently?")) return;
        const btn = document.getElementById("delete-scan-btn");
        setButtonLoading(btn, "Deleting Scan...");
        const response = await fetch(`${API_URL}/scans/${scan.id}`, {
            method: "DELETE",
            headers: { "Authorization": `Bearer ${state.token}` }
        });
        resetButton(btn);
        if (response.ok) {
            loadHistory();
            document.getElementById("scan-detail").innerHTML = '<p class="empty-state">Select a scan to see details</p>';
        }
    });
}

export function initAnalyzeHandler() {
    document.getElementById("analyze-btn").addEventListener("click", async () => {
        const fileInput = document.getElementById("file-input");
        const textInput = document.getElementById("text-input").value;
        const file = fileInput.files[0];
        const btn = document.getElementById("analyze-btn");

        let formData = new FormData();

        if (textInput.trim() !== "") {
            const textBlob = new Blob([textInput], { type: "text/plain" });
            formData.append("file", textBlob, "pasted_email.txt");
        } else if (file) {
            formData.append("file", file);
        } else {
            alert("Please upload a file or paste email text.");
            return;
        }

        setButtonLoading(btn, "Analyzing...");

        const response = await fetch(`${API_URL}/analyze`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${state.token}` },
            body: formData
        });

        const result = await response.json();
        document.getElementById("result").innerText = JSON.stringify(result, null, 2);
        loadHistory();

        resetButton(btn);
    });


    document.getElementById("file-input").addEventListener("change", () => {
        document.getElementById("text-input").value = "";
    });

    document.getElementById("text-input").addEventListener("input", () => {
        document.getElementById("file-input").value = "";
    });
}

export function initImapHandler() {
    document.getElementById("imap-btn").addEventListener("click", async () => {
        const form = document.getElementById("imap-form");
        const isOpening = form.style.display === "none";
        form.style.display = isOpening ? "block" : "none";

        if (isOpening) {
            const statusCheck = await fetch(`${API_URL}/imap-status`, {
                headers: { "Authorization": `Bearer ${state.token}` }
            });
            const statusData = await statusCheck.json();

            const savedSection = document.getElementById("imap-saved-section");
            const freshSection = document.getElementById("imap-fresh-section");

            if (statusData.has_saved_credentials) {
                savedSection.style.display = "block";
                freshSection.style.display = "none";
            } else {
                savedSection.style.display = "none";
                freshSection.style.display = "block";
            }
        }
    });
    document.getElementById("imap-change-creds-link").addEventListener("click", () => {
        document.getElementById("imap-saved-section").style.display = "none";
        document.getElementById("imap-fresh-section").style.display = "block";
    });

    document.getElementById("imap-fetch-btn").addEventListener("click", async () => {
        const host = document.getElementById("imap-host").value;
        const username = document.getElementById("imap-user").value;
        const password = document.getElementById("imap-pass").value;
        const remember = document.getElementById("imap-remember").checked;

        const btn = document.getElementById("imap-fetch-btn");
        setButtonLoading(btn, "Fetching...");

        if (remember) {
            await fetch(`${API_URL}/imap-update`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${state.token}`
                },
                body: JSON.stringify({ host, username, password })
            });
        }

        const response = await fetch(`${API_URL}/imap-fetch`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${state.token}`
            },
            body: JSON.stringify({ host, username, password })
        });
        resetButton(btn);

        if (!response.ok) {
            const error = await response.json();
            showToast(`Error: ${error.detail}`, "error");
            return;
        }

        const data = await response.json();
        showToast(`Fetched and analyzed ${data.fetched} email(s).`, "success");
        loadHistory();
    });

    document.getElementById("imap-fetch-saved-btn").addEventListener("click", async () => {
        const btn = document.getElementById("imap-fetch-saved-btn");
        setButtonLoading(btn, "Fetching...");

        const response = await fetch(`${API_URL}/imap-fetch-saved`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${state.token}` }
        });
        resetButton(btn);

        if (!response.ok) {
            const error = await response.json();
            showToast(`Error: ${error.detail}`, "error");
            return;
        }

        const data = await response.json();
        showToast(`Fetched and analyzed ${data.fetched} email(s).`, "success");
        loadHistory();
    });
}