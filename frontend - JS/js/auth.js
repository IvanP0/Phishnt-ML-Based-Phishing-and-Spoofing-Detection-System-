import { API_URL } from './config.js';
import { state, decodeToken } from './state.js';
import { applyMfaStatusUI } from './mfa.js';
import { loadHistory } from './history.js';

export function initLoginHandler() {
    document.getElementById("login-btn").addEventListener("click", async () => {
        const username = document.getElementById("username").value;
        const password = document.getElementById("password").value;
        const mfaCode = document.getElementById("mfa-code-input").value;
        const mfaCodeField = document.getElementById("mfa-code-input");

        if (mfaCodeField.style.display === "none") {
            const statusCheck = await fetch(`${API_URL}/mfa-status/${username}`);
            const statusData = await statusCheck.json();

            if (statusData.mfa_enabled) {
                mfaCodeField.style.display = "block";
                document.getElementById("auth-error").innerText = "Enter your MFA code to continue.";
                return;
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

        const result = await response.json();
        state.token = result.access_token;

        const decoded = decodeToken(state.token);
        state.currentUser = {
            id: decoded.user_id,
            role: decoded.role,
            username: decoded.username
        };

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

export function initRegisterHandler() {
    document.getElementById("register-btn").addEventListener("click", async () => {
        const username = document.getElementById("username").value;
        const password = document.getElementById("password").value;
        const securitySelect = document.getElementById("security-question-select");
        const securityAnswerInput = document.getElementById("security-answer-input");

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
}

export function initForgotPasswordHandlers() {
    document.getElementById("forgot-password-link").addEventListener("click", () => {
        const form = document.getElementById("reset-form");
        form.style.display = form.style.display === "none" ? "block" : "none";
    });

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
            state.resetUserId = verifyData.user_id;

            document.getElementById("reset-new-password").style.display = "block";
            document.getElementById("reset-submit-btn").style.display = "block";
            errorEl.innerText = "";
        };
    });

    document.getElementById("reset-submit-btn").addEventListener("click", async () => {
        const newPassword = document.getElementById("reset-new-password").value;
        const errorEl = document.getElementById("reset-error");

        const response = await fetch(`${API_URL}/reset-password`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ user_id: state.resetUserId, new_password: newPassword })
        });

        if (!response.ok) {
            errorEl.innerText = "Failed to reset password.";
            return;
        }

        errorEl.innerText = "Password reset! You can now log in.";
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