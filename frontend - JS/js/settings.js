import { API_URL } from './config.js';
import { state } from './state.js';

export function initSettingsHandlers() {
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
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${state.token}`
            },
            body: JSON.stringify({ question, answer })
        });

        if (!response.ok) {
            status.innerText = "Failed to save security question.";
            return;
        }

        status.innerText = "Security question saved!";
    });
}

export function initDeleteAccountHandler() {
    document.getElementById("delete-account-btn").addEventListener("click", async () => {
        const statusCheck = await fetch(`${API_URL}/mfa-status/${state.currentUser.username}`);
        const statusData = await statusCheck.json();

        if (statusData.mfa_enabled) {
            const code = prompt("Enter your MFA code to confirm account deletion:");
            if (!code) return;

            const verifyResponse = await fetch(`${API_URL}/mfa/verify-code`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${state.token}`
                },
                body: JSON.stringify({ code })
            });

            if (!verifyResponse.ok) {
                alert("Invalid MFA code. Account not deleted.");
                return;
            }
        } else {
            if (!confirm("This will permanently delete your account. Are you sure?")) return;
        }

        await fetch(`${API_URL}/account`, {
            method: "DELETE",
            headers: { "Authorization": `Bearer ${state.token}` }
        });
        localStorage.removeItem("token");
        location.reload();
    });
}