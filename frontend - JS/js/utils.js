export function formatScanTime(receivedAt) {
    if (!receivedAt) return "Unknown time";
    const date = new Date(receivedAt);
    if (isNaN(date.getTime())) return "Unknown time";
    return date.toLocaleString();
}

export function setButtonLoading(button, loadingText = "Loading...") {
    button.dataset.originalText = button.innerText;
    button.innerText = loadingText;
    button.disabled = true;
}

export function resetButton(button) {
    button.innerText = button.dataset.originalText || button.innerText;
    button.disabled = false;
}

export function calculatePasswordStrength(password) {
    let score = 0;

    if (password.length >= 8) score++;
    if (password.length >= 12) score++;
    if (/[a-z]/.test(password) && /[A-Z]/.test(password)) score++;
    if (/[0-9]/.test(password)) score++;
    if (/[^a-zA-Z0-9]/.test(password)) score++;

    if (score <= 1) return { label: "Weak", color: "#ff5c5c", percent: 25 };
    if (score <= 2) return { label: "Fair", color: "#ffb84d", percent: 50 };
    if (score <= 3) return { label: "Good", color: "#5b7cfa", percent: 75 };
    return { label: "Strong", color: "#3ddc84", percent: 100 };
}

export function showToast(message, type = "info") {
    const colors = {
        info: "#5b7cfa",
        success: "#3ddc84",
        error: "#ff5c5c",
        warning: "#ffb84d"
    };

    const toast = document.createElement("div");
    toast.style.cssText = `
        background: #12151f;
        border-left: 4px solid ${colors[type] || colors.info};
        color: #e6e8ee;
        padding: 12px 16px;
        border-radius: 6px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        font-size: 0.9rem;
        min-width: 240px;
        max-width: 360px;
        opacity: 0;
        transform: translateX(20px);
        transition: opacity 0.2s, transform 0.2s;
    `;
    toast.innerText = message;

    document.getElementById("toast-container").appendChild(toast);

    requestAnimationFrame(() => {
        toast.style.opacity = "1";
        toast.style.transform = "translateX(0)";
    });

    setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transform = "translateX(20px)";
        setTimeout(() => toast.remove(), 200);
    }, 3500);
}