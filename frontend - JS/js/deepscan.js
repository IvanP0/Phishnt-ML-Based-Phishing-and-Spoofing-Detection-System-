import { API_URL } from './config.js';
import { state } from './state.js';
import { formatScanTime, setButtonLoading, resetButton, showToast } from './utils.js';

export function renderDeepScanResult(result, resultDiv) {
    if (result.error) {
        resultDiv.innerHTML = `<p>Could not scan this URL: ${result.error}</p>`;
        return;
    }

    if (!result.suspicious_flags) {
        resultDiv.innerHTML = "<p>Deep scan failed or returned an unexpected result.</p>";
        return;
    }

    const flagsHtml = result.suspicious_flags.length
        ? result.suspicious_flags.map(f => `<p class="deep-scan-flag"> ${f}</p>`).join("")
        : "<p>No suspicious behavior detected.</p>";

    resultDiv.innerHTML = `
        <h3>Deep Scan Result</h3>
        ${flagsHtml}
        <p><strong>Requests made:</strong> ${result.requests ? result.requests.length : result.request.length}</p>
        <p><strong>Downloads:</strong> ${result.downloads.length ? result.downloads.join(", ") : "None"}</p>
        <img src="data:image/png;base64,${result.screenshot}" style="max-width: 100%; border-radius: 8px; margin-top: 10px;">
    `;
}

export async function runDeepScan(emailId) {
    const resultDiv = document.getElementById("deep-scan-result");
    resultDiv.innerHTML = "<p>Scanning... (this can take up to 30 seconds)</p>";
    const btn = document.getElementById("deep-scan-btn");
    setButtonLoading(btn, "Scanning...");

    const response = await fetch(`${API_URL}/deep-scan/${emailId}`, {
        method: "POST",
        headers: { "Authorization": `Bearer ${state.token}` }
    });

    resetButton(btn);

    if (!response.ok) {
        const error = await response.json();
        resultDiv.innerHTML = `<p>Error: ${error.detail}</p>`;
        return;
    }

    const result = await response.json();
    renderDeepScanResult(result, resultDiv);
}

export function initManualScanHandler() {
    document.getElementById("manual-scan-btn").addEventListener("click", async () => {
        const url = document.getElementById("manual-url-input").value;
        const resultDiv = document.getElementById("manual-scan-result");

        if (!url.trim()) {
            showToast("Please enter a URL", "warning");
            return;
        }

        resultDiv.innerHTML = "<p>Scanning... (this can take up to 30 seconds)</p>";
        const btn = document.getElementById("manual-scan-btn");
        setButtonLoading(btn, "Scanning...");

        const response = await fetch(`${API_URL}/manual-deep-scan`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${state.token}`
            },
            body: JSON.stringify({ url })
        });

        resetButton(btn);

        if (!response.ok) {
            resultDiv.innerHTML = "<p>Scan failed. Check the URL and try again.</p>";
            return;
        }

        const result = await response.json();
        renderDeepScanResult(result, resultDiv);
    });
}

export function renderLinkScannerHistory() {
    const container = document.getElementById("link-scanner-history");
    const scans = (window.allScans || []).filter(s => s.links && s.links.length > 0);

    if (scans.length === 0) {
        container.innerHTML = '<p class="empty-state">No scanned emails with links yet.</p>';
        return;
    }

    container.innerHTML = scans.map(scan => {
        const riskClass = "risk-" + scan.risk_tier.toLowerCase();
        const percentage = (scan.probability * 100).toFixed(0);
        const linksHtml = scan.links.map(link =>
            `<div style="font-size:0.8rem; color:var(--text-muted); word-break:break-all; margin-top:2px;">${link}</div>`
        ).join("");

        return `
            <div class="scan-item">
                <strong>Header:</strong> ${scan.subject}<br>
                <strong>Scanned:</strong> ${formatScanTime(scan.received_at)}<br>
                <strong>Score:</strong> <span class="risk-badge ${riskClass}">${scan.risk_tier}</span>
                <span class="risk-percent">${percentage}%</span>
                ${linksHtml}
            </div>
        `;
    }).join("");
}