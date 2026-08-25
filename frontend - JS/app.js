const USE_LOCAL = true;  // flip to true when testing locally

const API_URL = USE_LOCAL
    ? "http://localhost:8000"
    : "http://54.253.159.106:8000";
let currentUser = null;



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
    document.getElementById("auth-section").style.display = "none";
    document.getElementById("app-section").style.display = "block";
    loadHistory();
});



// --- REGISTER ---
document.getElementById("register-btn").addEventListener("click", async () => {
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;

    const response = await fetch(`${API_URL}/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: username, password: password })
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

    document.getElementById("history-title").innerText =
        currentUser.role === "admin" ? "All Users' Scans" : "Your Scans";

    const list = document.getElementById("scan-list");
    list.innerHTML = "";

    scans.forEach(scan => {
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

    const flagsHtml = result.suspicious_flags.length
        ? result.suspicious_flags.map(f => `<p class="deep-scan-flag"> ${f}</p>`).join("")
        : "<p>No suspicious behavior detected.</p>";

    resultDiv.innerHTML = `
        <h3>Deep Scan Result</h3>
        ${flagsHtml}
        <p><strong>Requests made:</strong> ${result.request.length}</p>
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
