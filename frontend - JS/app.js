const USE_LOCAL = true;  // flip to true when testing locally

const API_URL = USE_LOCAL
    ? "http://localhost:8000"
    : "http://54.253.159.106:8000";
let currentUser = null;
let riskChartInstance = null;

// --- PAGE NAVIGATION ---
document.querySelectorAll(".nav-item").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".nav-item").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".page").forEach(p => p.style.display = "none");

        btn.classList.add("active");
        document.getElementById(btn.dataset.page).style.display = "block";

        if (btn.dataset.page === "page-all-scans") {
            renderAllScans();
        }
    });
});

function renderAllScans() {
    const list = document.getElementById("all-scans-list");
    list.innerHTML = "";

    window.allScans.forEach(scan => {
        const riskClass = "risk-" + scan.risk_tier.toLowerCase();
        const percentage = (scan.probability * 100).toFixed(0);
        const item = document.createElement("div");
        item.className = "scan-item";
        item.innerHTML = `
        ${scan.subject}<br>
        <span class="risk-badge ${riskClass}">${scan.risk_tier}</span>
        <span class="risk-percent">${percentage}%</span>
    `;
        item.addEventListener("click", () => showAllScansDetail(scan));
        list.appendChild(item);
    });
}

async function showAllScansDetail(scan) {
    const response = await fetch(`${API_URL}/explain/${scan.id}`);
    const explanation = await response.json();

    const detailCard = document.getElementById("all-scans-detail-card");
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

    detailCard.style.display = "block";

    detailCard.scrollIntoView({ behavior: "smooth", block: "start" });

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

    const response = await fetch(`${API_URL}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: username, password: password })
    });

    if (!response.ok) {
        document.getElementById("auth-error").innerText = "Login failed. Check your credentials.";
        return;
    }

    currentUser = await response.json();
    currentUser.username = username;  // store username too, needed for the check below

    document.getElementById("auth-section").style.display = "none";
    document.getElementById("app-section").style.display = "block";

    // Check if this user already has a security question set
    const questionCheck = await fetch(`${API_URL}/security-question/${username}`);
    const settingsCard = document.getElementById("account-settings-card");
    settingsCard.style.display = questionCheck.ok ? "none" : "block";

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
        ${scan.subject}<br>
        <span class="risk-badge ${riskClass}">${scan.risk_tier}</span>
        <span class="risk-percent">${percentage}%</span>
    `;
        item.addEventListener("click", () => showDetail(scan));
        list.appendChild(item);
    });

    renderRiskChart();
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
        <div id="deep-scan-result"></div>
    `;
    document.getElementById("scan-detail").scrollIntoView({ behavior: "smooth", block: "start" });
    document.getElementById("deep-scan-btn").addEventListener("click", () => runDeepScan(scan.id));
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