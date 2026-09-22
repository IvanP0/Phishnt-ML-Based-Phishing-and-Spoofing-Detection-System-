const API_URL = "https://phishnt.site/api";

function decodeToken(token) {
    try {
        const payload = token.split('.')[1];
        return JSON.parse(atob(payload));
    } catch {
        return null;
    }
}

chrome.storage.local.get(["token"], (data) => {
    if (data.token) {
        document.getElementById("login-view").style.display = "none";
        document.getElementById("scan-view").style.display = "block";
    }
});

document.getElementById("login-btn").addEventListener("click", async () => {
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;

    const response = await fetch(`${API_URL}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
    });

    if (!response.ok) {
        alert("Login failed");
        return;
    }

    const result = await response.json();
    chrome.storage.local.set({ token: result.access_token });

    document.getElementById("login-view").style.display = "none";
    document.getElementById("scan-view").style.display = "block";
});

document.getElementById("logout-btn").addEventListener("click", () => {
    chrome.storage.local.remove(["token"], () => {
        document.getElementById("scan-view").style.display = "none";
        document.getElementById("login-view").style.display = "block";
        document.getElementById("result").style.display = "none";
    });
});

document.getElementById("scan-btn").addEventListener("click", async () => {
    const status = document.getElementById("status");
    const resultDiv = document.getElementById("result");
    resultDiv.style.display = "none";
    status.innerText = "Extracting email...";

    const { token } = await chrome.storage.local.get(["token"]);

    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

    chrome.tabs.sendMessage(tab.id, { action: "extractEmail" }, async (email) => {
        if (!email || !email.body) {
            status.innerText = "Could not find an open email.";
            return;
        }

        status.innerText = "Analyzing...";

        const textBlob = new Blob(
            [`From: ${email.sender}\nSubject: ${email.subject}\n\n${email.body}`],
            { type: "text/plain" }
        );
        const formData = new FormData();
        formData.append("file", textBlob, "gmail_email.txt");

        const response = await fetch(`${API_URL}/analyze`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${token}` },
            body: formData
        });

        if (!response.ok) {
            status.innerText = "Scan failed. Try logging in again.";
            return;
        }

        const result = await response.json();
        status.innerText = "";
        renderResult(result, token);
    });
});

async function renderResult(result, token) {
    const resultDiv = document.getElementById("result");

    if (result.error) {
        resultDiv.innerHTML = `<p>${result.error}</p>`;
        resultDiv.style.display = "block";
        return;
    }

    const riskClass = "risk-" + result.risk_tier.toLowerCase();
    const percentage = (result.probability * 100).toFixed(0);

    let explanationHtml = "";
    if (result.email_id) {
        const explainResponse = await fetch(`${API_URL}/explain/${result.email_id}`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        if (explainResponse.ok) {
            const explanation = await explainResponse.json();
            const keywords = explanation.matched_keywords.map(k => `<span class="chip">${k}</span>`).join("");
            explanationHtml = `
                <p style="margin-top:8px; margin-bottom:4px;"><strong>Flagged:</strong></p>
                ${keywords || "<span style='color:#565d75; font-size:12px;'>None found</span>"}
            `;
        }
    }

    resultDiv.innerHTML = `
        <p><strong>Sender:</strong> ${result.sender}</p>
        <p><strong>Risk:</strong> <span class="risk-badge ${riskClass}">${result.risk_tier}</span> ${percentage}%</p>
        ${explanationHtml}
        <a class="view-link" href="https://phishnt.site" target="_blank">View full report on dashboard →</a>
    `;
    resultDiv.style.display = "block";
}