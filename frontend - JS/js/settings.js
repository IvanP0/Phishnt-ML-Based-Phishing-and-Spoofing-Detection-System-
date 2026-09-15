import { API_URL } from './config.js';
import { state } from './state.js';
import { formatScanTime, setButtonLoading, resetButton, showToast } from './utils.js';

export function initSettingsHandlers() {
    document.getElementById("settings-save-btn").addEventListener("click", async () => {
        const question = document.getElementById("settings-question-select").value;
        const answer = document.getElementById("settings-answer-input").value;

        if (!question || !answer.trim()) {
            showToast("Please select a question and provide an answer.", "warning");
            return;
        }

        const btn = document.getElementById("settings-save-btn");
        setButtonLoading(btn, "Updating...");

        const response = await fetch(`${API_URL}/set-security-question`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${state.token}`
            },
            body: JSON.stringify({ question, answer })
        });
        resetButton(btn);

        if (!response.ok) {
            showToast("Failed to save security question.", "error");
            return;
        }

        showToast("Security question saved!", "success");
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
                showToast("Invalid MFA code. Account not deleted.", "error");
                return;
            }
        } else {
            if (!confirm("This will permanently delete your account. Are you sure?")) return;
        }

        const btn = document.getElementById("delete-account-btn");
        setButtonLoading(btn, "Deleting...");

        await fetch(`${API_URL}/account`, {
            method: "DELETE",
            headers: { "Authorization": `Bearer ${state.token}` }
        });
        resetButton(btn);
        localStorage.removeItem("token");
        location.reload();
    });
}

export function initSettingsDropdown() {
    const settingsToggleBtn = document.getElementById("settings-toggle-btn");
    const settingsMenu = document.getElementById("settings-menu");

    settingsToggleBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        settingsMenu.style.display = settingsMenu.style.display === "none" ? "flex" : "none";
    });

    document.addEventListener("click", (e) => {
        if (!settingsMenu.contains(e.target) && e.target !== settingsToggleBtn) {
            settingsMenu.style.display = "none";
        }
    });

    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            settingsMenu.style.display = "none";
        }
    });

    settingsMenu.addEventListener("click", (e) => {
        if (e.target.tagName === "BUTTON") {
            settingsMenu.style.display = "none";
        }
    });
}

export function updateTopbarUsername() {
    const usernameEl = document.getElementById("topbar-username");
    if (usernameEl) {
        usernameEl.textContent = state.currentUser?.username || "";
    }
}