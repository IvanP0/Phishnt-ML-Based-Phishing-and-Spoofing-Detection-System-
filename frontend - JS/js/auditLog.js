import { API_URL } from './config.js';
import { state } from './state.js';
import { formatScanTime } from './utils.js';

export async function renderAuditLog() {
    const response = await fetch(`${API_URL}/audit-log`, {
        headers: { "Authorization": `Bearer ${state.token}` }
    });

    if (!response.ok) {
        return;
    }

    state.allAuditLogs = await response.json();
    filterAuditLog();
}

export function filterAuditLog() {
    const usernameFilter = document.getElementById("audit-username-filter").value.trim().toLowerCase();
    const actionFilter = document.getElementById("audit-action-filter").value;
    const dateFrom = document.getElementById("audit-date-from").value;
    const dateTo = document.getElementById("audit-date-to").value;
    const tierSelect = document.getElementById("audit-tier-filter");
    const list = document.getElementById("audit-log-list");

    if (actionFilter === "login") {
        tierSelect.style.display = "none";
        tierSelect.value = "";
    } else {
        tierSelect.style.display = "inline-block";
    }

    const tierFilter = tierSelect.value;

    let logs = state.allAuditLogs;

    if (usernameFilter) {
        logs = logs.filter(l => l.username && l.username.toLowerCase().includes(usernameFilter));
    }
    if (actionFilter === "login") {
        logs = logs.filter(l => l.action.startsWith("login:"));
    } else if (actionFilter) {
        logs = logs.filter(l => l.action === actionFilter);
    }
    if (dateFrom) {
        const fromDate = new Date(dateFrom);
        logs = logs.filter(l => new Date(l.timestamp) >= fromDate);
    }
    if (dateTo) {
        const toDate = new Date(dateTo);
        toDate.setHours(23, 59, 59, 999);
        logs = logs.filter(l => new Date(l.timestamp) <= toDate);
    }
    if (tierFilter) {
        logs = logs.filter(l => l.risk_tier === tierFilter);
    }

    list.innerHTML = "";

    if (logs.length === 0) {
        list.innerHTML = '<p class="empty-state">No audit log entries match your filters.</p>';
        return;
    }

    logs.forEach(entry => {
        const item = document.createElement("div");
        item.className = "scan-item";
        item.innerHTML = `
        <strong>User:</strong> ${entry.username || "Unknown"}<br>
        <strong>Action:</strong> ${entry.action}<br>
        ${entry.action.includes("manual_time") ? '<span style="color: var(--medium);">⚠ System time used (no Date header)</span><br>' : ""}
        ${entry.risk_tier ? `<strong>Score:</strong> ${entry.risk_tier} (${(entry.probability * 100).toFixed(0)}%)<br>` : ""}
        <strong>Timestamp:</strong> ${formatScanTime(entry.timestamp)}
    `;
        list.appendChild(item);
    });
}

export function initAuditLogFilters() {
    document.getElementById("audit-username-filter").addEventListener("input", filterAuditLog);
    document.getElementById("audit-action-filter").addEventListener("change", filterAuditLog);
    document.getElementById("audit-date-from").addEventListener("input", filterAuditLog);
    document.getElementById("audit-date-to").addEventListener("input", filterAuditLog);
    document.getElementById("audit-tier-filter").addEventListener("change", filterAuditLog);
}