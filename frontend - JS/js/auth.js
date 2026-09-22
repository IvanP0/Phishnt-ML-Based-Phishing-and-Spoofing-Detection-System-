import { API_URL } from './config.js';
import { state, decodeToken } from './state.js';
import { applyMfaStatusUI } from './mfa.js';
import { loadHistory } from './history.js';
import { formatScanTime, setButtonLoading, resetButton, showToast, calculatePasswordStrength } from './utils.js';
import { updateTopbarUsername } from './settings.js';

export function initLoginHandler() {
    document.getElementById("login-btn").addEventListener("click", async () => {
        document.getElementById("password-strength-bar").style.display = "none";
        document.getElementById("password-strength-label").style.display = "none";

        const username = document.getElementById("username").value;
        const password = document.getElementById("password").value;
        const mfaCode = document.getElementById("mfa-code-input").value;
        const mfaCodeField = document.getElementById("mfa-code-input");

        if (mfaCodeField.style.display === "none") {
            const statusCheck = await fetch(`${API_URL}/mfa-status/${username}`);
            const statusData = await statusCheck.json();

            if (statusData.mfa_enabled) {
                mfaCodeField.style.display = "block";
                showToast("Enter your MFA code to continue.", "info");
                return;
            }
        }

        if (mfaCodeField.style.display !== "none" && !mfaCode.trim()) {
            showToast("Please enter your MFA code.", "warning");
            return;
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
            showToast("Login failed. Check your credentials or code.", "error");
            return;
        }

        const result = await response.json();
        state.token = result.access_token;

        const decoded = decodeToken(state.token);
        state.currentUser = {
            id: decoded.user_id,
            role: decoded.role,
            username: decoded.username
        };
        updateTopbarUsername();

        localStorage.setItem("token", state.token);

        document.getElementById("auth-section").style.display = "none";
        document.getElementById("app-section").style.display = "block";

        await applyMfaStatusUI(username);

        const questionCheck = await fetch(`${API_URL}/security-question/${username}`);
        const settingsCard = document.getElementById("account-settings-card");
        settingsCard.style.display = questionCheck.ok ? "none" : "block";

        if (state.currentUser.role !== "admin") {
            document.getElementById("user-id-filter").style.display = "none";
            document.getElementById("admin-time-chart").closest(".card").style.display = "none";
            document.getElementById("user-scoped-chart-card").style.display = "none";
            document.getElementById("audit-log-nav").style.display = "none";
        }
        loadHistory();
    });
}

export function initEnterKeySubmit() {
    document.getElementById("password").addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
            document.getElementById("login-btn").click();
        }
    });

    document.getElementById("mfa-code-input").addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
            document.getElementById("login-btn").click();
        }
    });
}

export function initRegisterHandler() {
    document.getElementById("register-btn").addEventListener("click", async () => {
        const username = document.getElementById("username").value;
        const password = document.getElementById("password").value;
        const securitySelect = document.getElementById("security-question-select");
        const securityAnswerInput = document.getElementById("security-answer-input");
        const confirmWrapper = document.getElementById("confirm-password-wrapper");

        if (securitySelect.style.display === "none") {
            securitySelect.style.display = "block";
            securityAnswerInput.style.display = "block";
            document.getElementById("password-strength-bar").style.display = "block";
            document.getElementById("password-strength-label").style.display = "block";
            confirmWrapper.style.display = "block";
            showToast("Confirm your password, select a security question and answer, then click Register again.", "info");
            return;
        }

        const confirmPassword = document.getElementById("confirm-password").value;
        if (password !== confirmPassword) {
            showToast("Passwords do not match.", "error");
            return;
        }

        const security_question = securitySelect.value;
        const security_answer = securityAnswerInput.value;

        if (!security_question || !security_answer.trim()) {
            showToast("Please select a question and provide an answer.", "warning");
            return;
        }

        const response = await fetch(`${API_URL}/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, password, security_question, security_answer })
        });

        if (!response.ok) {
            showToast("Username already taken.", "error");
            return;
        }

        showToast("Registered! Now click Login.", "success");
    });
}
export function initForgotPasswordHandlers() {
    document.getElementById("forgot-password-link").addEventListener("click", () => {
        const form = document.getElementById("reset-form");
        form.style.display = form.style.display === "none" ? "block" : "none";
    });

    document.getElementById("get-question-btn").addEventListener("click", async () => {
        const username = document.getElementById("reset-username").value;

        const response = await fetch(`${API_URL}/security-question/${username}`);

        if (!response.ok) {
            showToast("No security question found for this username.", "error");
            return;
        }

        const data = await response.json();
        document.getElementById("reset-question-display").innerText = data.question;
        document.getElementById("reset-answer-input").style.display = "block";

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
                showToast("Incorrect answer.", "error");
                return;
            }

            const verifyData = await verifyResponse.json();
            state.resetUserId = verifyData.user_id;

            document.getElementById("reset-new-password").style.display = "block";
            document.getElementById("reset-submit-btn").style.display = "block";
        };
    });

    document.getElementById("reset-submit-btn").addEventListener("click", async () => {
        const newPassword = document.getElementById("reset-new-password").value;

        const response = await fetch(`${API_URL}/reset-password`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ user_id: state.resetUserId, new_password: newPassword })
        });

        if (!response.ok) {
            showToast("Failed to reset password.", "error");
            return;
        }

        showToast("Password reset! You can now log in.", "success");
    });
}


export function initSignoutHandler() {
    document.getElementById("signout-btn").addEventListener("click", () => {
        localStorage.removeItem("token");
        state.currentUser = null;
        state.token = null;
        document.getElementById("app-section").style.display = "none";
        document.getElementById("auth-section").style.display = "block";
        document.getElementById("username").value = "";
        document.getElementById("password").value = "";
        document.getElementById("mfa-code-input").value = "";
        document.getElementById("mfa-code-input").style.display = "none";
        document.getElementById("text-input").value = "";
        document.getElementById("file-input").value = "";
        document.getElementById("scan-list").innerHTML = "";
        document.getElementById("result").innerText = "";
    });
}

window.addEventListener("DOMContentLoaded", async () => {
    const savedToken = localStorage.getItem("token");
    if (savedToken) {
        state.token = savedToken;
        const decoded = decodeToken(savedToken);

        if (!decoded || (decoded.exp && decoded.exp * 1000 < Date.now())) {
            localStorage.removeItem("token");
            return;
        }

        state.currentUser = {
            id: decoded.user_id,
            role: decoded.role,
            username: decoded.username
        };
        updateTopbarUsername();

        document.getElementById("auth-section").style.display = "none";
        document.getElementById("app-section").style.display = "block";

        await applyMfaStatusUI(state.currentUser.username);

        const questionCheck = await fetch(`${API_URL}/security-question/${state.currentUser.username}`);
        const settingsCard = document.getElementById("account-settings-card");
        settingsCard.style.display = questionCheck.ok ? "none" : "block";

        if (state.currentUser.role !== "admin") {
            document.getElementById("user-id-filter").style.display = "none";
            document.getElementById("admin-time-chart").closest(".card").style.display = "none";
            document.getElementById("user-scoped-chart-card").style.display = "none";
            document.getElementById("audit-log-nav").style.display = "none";
        }

        loadHistory();
    }
});

export function initPasswordStrengthIndicator() {
    document.getElementById("password").addEventListener("input", (e) => {
        const password = e.target.value;
        const fill = document.getElementById("password-strength-fill");
        const label = document.getElementById("password-strength-label");

        if (!password) {
            fill.style.width = "0%";
            label.innerText = "";
            return;
        }

        const { label: strengthLabel, color, percent } = calculatePasswordStrength(password);
        fill.style.width = `${percent}%`;
        fill.style.backgroundColor = color;
        label.innerText = strengthLabel;
        label.style.color = color;
    });
}

export function initPasswordToggles() {
    document.getElementById("toggle-password").addEventListener("click", () => {
        const input = document.getElementById("password");
        input.type = input.type === "password" ? "text" : "password";
    });

    document.getElementById("toggle-confirm-password").addEventListener("click", () => {
        const input = document.getElementById("confirm-password");
        input.type = input.type === "password" ? "text" : "password";
    });
}