import { API_URL } from './config.js';
import { state } from './state.js';
import { formatScanTime, setButtonLoading, resetButton, showToast } from './utils.js';

export async function applyMfaStatusUI(username) {
    const statusCheck = await fetch(`${API_URL}/mfa-status/${username}`);
    const statusData = await statusCheck.json();

    if (statusData.mfa_enabled) {
        document.getElementById("mfa-card").style.display = "none";
    } else {
        document.getElementById("mfa-card").style.display = "block";
        document.getElementById("mfa-prompt-banner").style.display = "block";
    }
}

export function initMfaHandlers() {
    document.getElementById("mfa-setup-btn").addEventListener("click", async () => {
        const btn = document.getElementById("mfa-setup-btn");
        setButtonLoading(btn, "Updating...");
        const response = await fetch(`${API_URL}/mfa/setup`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${state.token}`
            },
            body: JSON.stringify({ user_id: state.currentUser.id, username: state.currentUser.username })
        });
        resetButton(btn);
        const data = await response.json();
        document.getElementById("mfa-qr-img").src = `data:image/png;base64,${data.qr_code}`;
        document.getElementById("mfa-qr-display").style.display = "block";
    });

    document.getElementById("mfa-verify-btn").addEventListener("click", async () => {
        const code = document.getElementById("mfa-verify-code").value;

        const btn = document.getElementById("mfa-verify-btn");
        setButtonLoading(btn, "Verifying...");

        const response = await fetch(`${API_URL}/mfa/verify-setup`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${state.token}`
            },
            body: JSON.stringify({ code })
        });
        resetButton(btn);

        if (!response.ok) {
            showToast("Invalid code, try again.", "error");
            return;
        }
        showToast("MFA enabled!", "success");
        document.getElementById("mfa-qr-display").style.display = "none";
    });
}