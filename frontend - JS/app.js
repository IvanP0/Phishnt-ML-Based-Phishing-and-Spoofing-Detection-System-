const USE_LOCAL = true;  // flip to true when testing locally

const API_URL = USE_LOCAL
    ? "http://localhost:8000"
    : "http://54.253.159.106:8000";
let currentUser = null;
let riskChartInstance = null;

window.addEventListener("DOMContentLoaded", async () => {
    const saved = localStorage.getItem("currentUser");
    if (saved) {
        currentUser = JSON.parse(saved);
        document.getElementById("auth-section").style.display = "none";
        document.getElementById("app-section").style.display = "block";

        await applyMfaStatusUI(currentUser.username);

        if (currentUser.role !== "admin") {
            document.getElementById("user-id-filter").style.display = "none";
            document.getElementById("admin-time-chart").closest(".card").style.display = "none";
            document.getElementById("user-scoped-chart-card").style.display = "none";
            document.getElementById("audit-log-nav").style.display = "none";
        }

        loadHistory();
    }
});

async function applyMfaStatusUI(username) {
    const statusCheck = await fetch(`${API_URL}/mfa-status/${username}`);
    const statusData = await statusCheck.json();

    if (statusData.mfa_enabled) {
        document.getElementById("mfa-card").style.display = "none";
    } else {
        document.getElementById("mfa-card").style.display = "block";
        document.getElementById("mfa-prompt-banner").style.display = "block";
    }
}

function renderAdminTimeChart(scans) {
    // same logic as renderTimeChart, just targeting "admin-time-chart"
    const countsByDate = {};
    scans.forEach(scan => {
        if (!scan.received_at) return;
        const date = new Date(scan.received_at);
        if (isNaN(date.getTime())) return;
        const dateStr = date.toISOString().split("T")[0];
        countsByDate[dateStr] = (countsByDate[dateStr] || 0) + 1;
    });

    const sortedDates = Object.keys(countsByDate).sort();

    if (window.adminTimeChartInstance) {
        window.adminTimeChartInstance.destroy();
    }

    window.adminTimeChartInstance = new Chart(document.getElementById("admin-time-chart"), {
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
}



// --- PAGE NAVIGATION ---
document.querySelectorAll(".nav-item").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".nav-item").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".page").forEach(p => p.style.display = "none");

        btn.classList.add("active");
        document.getElementById(btn.dataset.page).style.display = "block";

        if (btn.dataset.page === "page-all-scans") {
            renderAllScans();
            renderAdminTimeChart(window.allScans);
        }
        if (btn.dataset.page === "page-audit-log") {
            renderAuditLog();
        }
    });
});

let timeChartInstance = null;
let userScopedChartInstance = null;

function renderTimeChart(scans) {
    const countsByDate = {};
    scans.forEach(scan => {
        if (!scan.received_at) return; // skip scans with no timestamp
        const date = new Date(scan.received_at);
        if (isNaN(date.getTime())) return; // skip invalid dates
        const dateStr = date.toISOString().split("T")[0];
        countsByDate[dateStr] = (countsByDate[dateStr] || 0) + 1;
    });

    const sortedDates = Object.keys(countsByDate).sort();

    if (timeChartInstance) {
        timeChartInstance.destroy();
    }

    timeChartInstance = new Chart(document.getElementById("time-chart"), {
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
}

function renderAllScans() {
    const list = document.getElementById("all-scans-list");
    list.innerHTML = "";

    const nameFilter = document.getElementById("user-id-filter").value.trim().toLowerCase();
    const dateFrom = document.getElementById("date-from").value;
    const dateTo = document.getElementById("date-to").value;
    const filterValue = document.getElementById("user-id-filter").value.trim().toLowerCase();

    let scans = window.allScans;

    if (dateFrom) {
        const fromDate = new Date(dateFrom);
        scans = scans.filter(s => s.received_at && new Date(s.received_at) >= fromDate);
    }
    if (dateTo) {
        const toDate = new Date(dateTo);
        toDate.setHours(23, 59, 59, 999); // include the whole "to" day
        scans = scans.filter(s => s.received_at && new Date(s.received_at) <= toDate);
    }

    if (filterValue) {
        scans = scans.filter(s => s.subject.toLowerCase().includes(filterValue));
    }

    if (currentUser.role !== "admin") {
        // regular user: flat list, no grouping, no folders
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
    // group by username (falls back to "You" if no username field, i.e. non-admin)
    const groups = {};
    scans.forEach(scan => {
        const key = scan.username || "You";
        if (!groups[key]) groups[key] = [];
        groups[key].push(scan);
    });

    const matchingUsernames = Object.keys(groups).filter(name =>
        !nameFilter || name.toLowerCase().includes(nameFilter)
    );
    matchingUsernames.sort((a, b) => {
        const avgA = groups[a].reduce((sum, s) => sum + s.probability, 0) / groups[a].length;
        const avgB = groups[b].reduce((sum, s) => sum + s.probability, 0) / groups[b].length;
        return avgB - avgA; // highest risk first
    });

    matchingUsernames.forEach(username => {
        const userScans = groups[username];

        // calculate per-user aggregate stats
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

    // if the filter narrows to exactly one user, show a scoped chart for them
    if (nameFilter && matchingUsernames.length === 1) {
        renderUserScopedChart(matchingUsernames[0], groups[matchingUsernames[0]]);
    } else {
        document.getElementById("user-scoped-chart-card").style.display = "none";
    }
}

function renderUserScopedChart(username, scans) {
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

    if (userScopedChartInstance) {
        userScopedChartInstance.destroy();
    }

    userScopedChartInstance = new Chart(document.getElementById("user-scoped-chart"), {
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
}

document.getElementById("user-id-filter").addEventListener("input", renderAllScans);
document.getElementById("date-from").addEventListener("input", renderAllScans);
document.getElementById("date-to").addEventListener("input", renderAllScans);

document.getElementById("user-id-filter").addEventListener("input", renderAllScans);

async function showAllScansDetail(scan) {
    const response = await fetch(`${API_URL}/explain/${scan.id}`);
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

        const scanResponse = await fetch(`${API_URL}/deep-scan/${scan.id}`, { method: "POST" });

        if (!scanResponse.ok) {
            const error = await scanResponse.json();
            resultDiv.innerHTML = `<p>Error: ${error.detail}</p>`;
            return;
        }

        const result = await scanResponse.json();

        if (result.error) {
            resultDiv.innerHTML = `<p>Could not scan this URL: ${result.error}</p>`;
            return;
        }

        const flagsHtml = result.suspicious_flags.length
            ? result.suspicious_flags.map(f => `<p class="deep-scan-flag"> ${f}</p>`).join("")
            : "<p>No suspicious behavior detected.</p>";

        resultDiv.innerHTML = `
            ${flagsHtml}
            <p><strong>Requests made:</strong> ${result.requests ? result.requests.length : result.request.length}</p>
            <p><strong>Downloads:</strong> ${result.downloads.length ? result.downloads.join(", ") : "None"}</p>
            <img src="data:image/png;base64,${result.screenshot}" style="max-width: 100%; border-radius: 8px; margin-top: 10px;">
        `;
    });
}

function formatScanTime(receivedAt) {
    if (!receivedAt) return "Unknown time";
    const date = new Date(receivedAt);
    if (isNaN(date.getTime())) return "Unknown time";
    return date.toLocaleString(); // e.g. "9/7/2026, 5:56:10 PM"
}


// --Forget PW --
document.getElementById("forgot-password-link").addEventListener("click", () => {
    const form = document.getElementById("reset-form");
    form.style.display = form.style.display === "none" ? "block" : "none";
});

let resetUserId = null;

document.getElementById("get-question-btn").addEventListener("click", async () => {
    const username = document.getElementById("reset-username").value;
    const errorEl = document.getElementById("reset-error");

    const response = await fetch(`${API_URL}/security-question/${username}`);

    if (!response.ok) {
        errorEl.innerText = "No security question found for this username.";
        return;
    }

    const data = await response.json();
    document.getElementById("reset-question-display").innerText = data.question;
    document.getElementById("reset-answer-input").style.display = "block";

    // swap button behavior: now it verifies the answer instead of fetching the question
    const btn = document.getElementById("get-question-btn");
    btn.innerText = "Verify Answer";
    btn.onclick = async () => {
        const answer = document.getElementById("reset-answer-input").value;

        const verifyResponse = await fetch(`${API_URL}/verify-answer`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, answer })
        });

        if (!verifyResponse.ok) {
            errorEl.innerText = "Incorrect answer.";
            return;
        }

        const verifyData = await verifyResponse.json();
        resetUserId = verifyData.user_id;

        document.getElementById("reset-new-password").style.display = "block";
        document.getElementById("reset-submit-btn").style.display = "block";
        errorEl.innerText = "";
    };
});
document.getElementById("settings-save-btn").addEventListener("click", async () => {
    const question = document.getElementById("settings-question-select").value;
    const answer = document.getElementById("settings-answer-input").value;
    const status = document.getElementById("settings-status");

    if (!question || !answer.trim()) {
        status.innerText = "Please select a question and provide an answer.";
        return;
    }

    const response = await fetch(`${API_URL}/set-security-question`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: currentUser.id, question, answer })
    });

    if (!response.ok) {
        status.innerText = "Failed to save security question.";
        return;
    }

    status.innerText = "Security question saved!";
});

document.getElementById("reset-submit-btn").addEventListener("click", async () => {
    const newPassword = document.getElementById("reset-new-password").value;
    const errorEl = document.getElementById("reset-error");

    const response = await fetch(`${API_URL}/reset-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: resetUserId, new_password: newPassword })
    });

    if (!response.ok) {
        errorEl.innerText = "Failed to reset password.";
        return;
    }

    errorEl.innerText = "Password reset! You can now log in.";
});
// ---Manual Deep Scan for any link --
document.getElementById("manual-scan-btn").addEventListener("click", async () => {
    const url = document.getElementById("manual-url-input").value;
    const resultDiv = document.getElementById("manual-scan-result");

    if (!url.trim()) {
        alert("Please enter a URL");
        return;
    }

    resultDiv.innerHTML = "<p>Scanning... (this can take up to 30 seconds)</p>";

    const response = await fetch(`${API_URL}/manual-deep-scan?user_id=${currentUser.id}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url })
    });

    if (!response.ok) {
        resultDiv.innerHTML = "<p>Scan failed. Check the URL and try again.</p>";
        return;
    }

    const result = await response.json();

    const flagsHtml = result.suspicious_flags.length
        ? result.suspicious_flags.map(f => `<p class="deep-scan-flag"> ${f}</p>`).join("")
        : "<p>No suspicious behavior detected.</p>";

    resultDiv.innerHTML = `
        ${flagsHtml}
        <p><strong>Requests made:</strong> ${result.requests ? result.requests.length : result.request.length}</p>
        <p><strong>Downloads:</strong> ${result.downloads.length ? result.downloads.join(", ") : "None"}</p>
        <img src="data:image/png;base64,${result.screenshot}" style="max-width: 100%; border-radius: 8px; margin-top: 10px;">
    `;
});

// --- LOGIN ---
document.getElementById("login-btn").addEventListener("click", async () => {
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;
    const mfaCode = document.getElementById("mfa-code-input").value;
    const mfaCodeField = document.getElementById("mfa-code-input");

    // if MFA field isn't shown yet, check whether this user needs it first
    if (mfaCodeField.style.display === "none") {
        const statusCheck = await fetch(`${API_URL}/mfa-status/${username}`);
        const statusData = await statusCheck.json();

        if (statusData.mfa_enabled) {
            mfaCodeField.style.display = "block";
            document.getElementById("auth-error").innerText = "Enter your MFA code to continue.";
            return; // stop here, wait for them to type the code and click Login again
        }
    }

    const endpoint = mfaCode ? "/login-mfa" : "/login";
    const body = mfaCode
        ? { username, password, code: mfaCode }
        : { username, password };

    const response = await fetch(`${API_URL}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
    });

    if (!response.ok) {
        document.getElementById("auth-error").innerText = "Login failed. Check your credentials or code.";
        return;
    }

    currentUser = await response.json();
    currentUser.username = username;
    localStorage.setItem("currentUser", JSON.stringify(currentUser));

    document.getElementById("auth-section").style.display = "none";
    document.getElementById("app-section").style.display = "block";

    // if this user does NOT have MFA set up, prompt them to enable it

    await applyMfaStatusUI(username);

    const questionCheck = await fetch(`${API_URL}/security-question/${username}`);
    const settingsCard = document.getElementById("account-settings-card");
    settingsCard.style.display = questionCheck.ok ? "none" : "block";

    if (currentUser.role !== "admin") {
        document.getElementById("user-id-filter").style.display = "none";
        document.getElementById("admin-time-chart").closest(".card").style.display = "none";
        document.getElementById("user-scoped-chart-card").style.display = "none";
    }
    loadHistory();
});



// --- REGISTER ---
document.getElementById("register-btn").addEventListener("click", async () => {
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;
    const securitySelect = document.getElementById("security-question-select");
    const securityAnswerInput = document.getElementById("security-answer-input");

    // if fields aren't visible yet, show them and stop (first click = reveal form)
    if (securitySelect.style.display === "none") {
        securitySelect.style.display = "block";
        securityAnswerInput.style.display = "block";
        document.getElementById("auth-error").innerText = "Please select a security question and answer, then click Register again.";
        return;
    }

    const security_question = securitySelect.value;
    const security_answer = securityAnswerInput.value;

    if (!security_question || !security_answer.trim()) {
        document.getElementById("auth-error").innerText = "Please select a question and provide an answer.";
        return;
    }

    const response = await fetch(`${API_URL}/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password, security_question, security_answer })
    });

    if (!response.ok) {
        document.getElementById("auth-error").innerText = "Username already taken.";
        return;
    }

    document.getElementById("auth-error").innerText = "Registered! Now click Login.";
});



// --- ANALYZE EMAIL ---
document.getElementById("analyze-btn").addEventListener("click", async () => {
    const fileInput = document.getElementById("file-input");
    const textInput = document.getElementById("text-input").value;
    const file = fileInput.files[0];

    let formData = new FormData();

    if (textInput.trim() !== "") {
        // pasted text takes priority if present
        const textBlob = new Blob([textInput], { type: "text/plain" });
        formData.append("file", textBlob, "pasted_email.txt");
    } else if (file) {
        formData.append("file", file);
    } else {
        alert("Please upload a file or paste email text.");
        return;
    }

    const response = await fetch(`${API_URL}/analyze?user_id=${currentUser.id}`, {
        method: "POST",
        body: formData
    });

    const result = await response.json();
    document.getElementById("result").innerText = JSON.stringify(result, null, 2);
    loadHistory();
});



// --- LOAD SCAN HISTORY ---
async function loadHistory() {
    const response = await fetch(`${API_URL}/scans/${currentUser.id}?role=${currentUser.role}`);
    const scans = await response.json();

    window.allScans = scans; // store full list for the "All Scans" page to use

    document.getElementById("history-title").innerText =
        currentUser.role === "admin" ? "All Users' Scans" : "Your Scans";

    const list = document.getElementById("scan-list");
    list.innerHTML = "";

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



async function showDetail(scan) {
    const response = await fetch(`${API_URL}/explain/${scan.id}`);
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

        const response = await fetch(`${API_URL}/scans/${scan.id}?user_id=${currentUser.id}`, {
            method: "DELETE"
        });

        if (response.ok) {
            loadHistory();
            document.getElementById("scan-detail").innerHTML = '<p class="empty-state">Select a scan to see details</p>';
        }
    });
}



async function runDeepScan(emailId) {
    const resultDiv = document.getElementById("deep-scan-result");
    resultDiv.innerHTML = "<p>Scanning... (this can take up to 30 seconds)</p>";

    const response = await fetch(`${API_URL}/deep-scan/${emailId}`, { method: "POST" });

    if (!response.ok) {
        const error = await response.json();
        resultDiv.innerHTML = `<p>Error: ${error.detail}</p>`;
        return;
    }

    const result = await response.json();
    renderDeepScanResult(result);
}



function renderDeepScanResult(result) {
    const resultDiv = document.getElementById("deep-scan-result");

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



document.getElementById("signout-btn").addEventListener("click", () => {
    localStorage.removeItem("currentUser");
    currentUser = null;
    document.getElementById("app-section").style.display = "none";
    document.getElementById("auth-section").style.display = "block";
    document.getElementById("username").value = "";
    document.getElementById("password").value = "";
    document.getElementById("text-input").value = "";  // <- added
    document.getElementById("file-input").value = "";  // <- also clear the file selection
    document.getElementById("scan-list").innerHTML = "";
    document.getElementById("result").innerText = "";
});

document.getElementById("file-input").addEventListener("change", () => {
    document.getElementById("text-input").value = "";
});

document.getElementById("text-input").addEventListener("input", () => {
    document.getElementById("file-input").value = "";
});

// --- IMAP ---
document.getElementById("imap-btn").addEventListener("click", () => {
    const form = document.getElementById("imap-form");
    form.style.display = form.style.display === "none" ? "block" : "none";
});

document.getElementById("imap-fetch-btn").addEventListener("click", async () => {
    const host = document.getElementById("imap-host").value;
    const username = document.getElementById("imap-user").value;
    const password = document.getElementById("imap-pass").value;
    const status = document.getElementById("imap-status");

    status.innerText = "Connecting and fetching...";

    const response = await fetch(`${API_URL}/imap-fetch?user_id=${currentUser.id}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ host, username, password })
    });

    if (!response.ok) {
        const error = await response.json();
        status.innerText = `Error: ${error.detail}`;
        return;
    }

    const data = await response.json();
    status.innerText = `Fetched and analyzed ${data.fetched} email(s).`;
    loadHistory();
});



async function renderRiskChart() {
    const response = await fetch(`${API_URL}/scans/${currentUser.id}?role=${currentUser.role}`);
    const scans = await response.json();

    window.currentScansForChart = scans; // keep a reference for the click handler

    const counts = { Low: 0, Medium: 0, High: 0, Critical: 0 };

    scans.forEach(scan => {
        counts[scan.risk_tier]++;
    });

    const total = scans.length;

    if (riskChartInstance) {
        riskChartInstance.destroy();
    }

    riskChartInstance = new Chart(document.getElementById("risk-chart"), {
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
                    const tier = riskChartInstance.data.labels[index];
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
}

function filterScanListByTier(tier) {
    document.getElementById("clear-filter-btn").style.display = "inline-block";
    const list = document.getElementById("scan-list");
    list.innerHTML = "";

    const filtered = window.currentScansForChart.filter(scan => scan.risk_tier === tier);

    const historyTitle = document.getElementById("history-title");
    historyTitle.innerText = `${tier} Risk Scans (${filtered.length})`;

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
    document.getElementById("clear-filter-btn").addEventListener("click", () => {
        document.getElementById("clear-filter-btn").style.display = "none";
        loadHistory(); // resets back to normal 5-recent view + title
    });
}

document.getElementById("mfa-setup-btn").addEventListener("click", async () => {
    const response = await fetch(`${API_URL}/mfa/setup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: currentUser.id, username: currentUser.username })
    });

    const data = await response.json();
    document.getElementById("mfa-qr-img").src = `data:image/png;base64,${data.qr_code}`;
    document.getElementById("mfa-qr-display").style.display = "block";
});

document.getElementById("mfa-verify-btn").addEventListener("click", async () => {
    const code = document.getElementById("mfa-verify-code").value;

    const response = await fetch(`${API_URL}/mfa/verify-setup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: currentUser.id, code })
    });

    const status = document.getElementById("mfa-status");
    if (!response.ok) {
        status.innerText = "Invalid code, try again.";
        return;
    }
    status.innerText = "MFA enabled!";
    document.getElementById("mfa-qr-display").style.display = "none";
});


document.getElementById("delete-account-btn").addEventListener("click", async () => {
    const statusCheck = await fetch(`${API_URL}/mfa-status/${currentUser.username}`);
    const statusData = await statusCheck.json();

    if (statusData.mfa_enabled) {
        const code = prompt("Enter your MFA code to confirm account deletion:");
        if (!code) return;

        const verifyResponse = await fetch(`${API_URL}/mfa/verify-code`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ user_id: currentUser.id, code })
        });

        if (!verifyResponse.ok) {
            alert("Invalid MFA code. Account not deleted.");
            return;
        }
    } else {
        if (!confirm("This will permanently delete your account. Are you sure?")) return;
    }

    await fetch(`${API_URL}/account/${currentUser.id}`, { method: "DELETE" });
    localStorage.removeItem("currentUser");
    location.reload();
});

let allAuditLogs = [];

async function renderAuditLog() {
    const response = await fetch(`${API_URL}/audit-log`);
    allAuditLogs = await response.json();
    filterAuditLog();
}

function filterAuditLog() {
    const usernameFilter = document.getElementById("audit-username-filter").value.trim().toLowerCase();
    const actionFilter = document.getElementById("audit-action-filter").value;

    let logs = allAuditLogs;

    if (usernameFilter) {
        logs = logs.filter(l => l.username && l.username.toLowerCase().includes(usernameFilter));
    }
    if (actionFilter === "login") {
        logs = logs.filter(l => l.action.startsWith("login:"));
    } else if (actionFilter) {
        logs = logs.filter(l => l.action === actionFilter);
    }

    const list = document.getElementById("audit-log-list");
    list.innerHTML = "";

    logs.forEach(entry => {
        const item = document.createElement("div");
        item.className = "scan-item";
        item.innerHTML = `
            <strong>User:</strong> ${entry.username || "Unknown"}<br>
            <strong>Action:</strong> ${entry.action}<br>
            <strong>Timestamp:</strong> ${formatScanTime(entry.timestamp)}
        `;
        list.appendChild(item);
    });
}

document.getElementById("audit-username-filter").addEventListener("input", filterAuditLog);
document.getElementById("audit-action-filter").addEventListener("change", filterAuditLog);