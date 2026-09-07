chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.action === "extractEmail") {
        const subject = document.querySelector('h2[data-thread-perm-id]')?.innerText || "";
        const body = document.querySelector('.a3s')?.innerText || "";
        const senderEl = document.querySelector('.gD');
        const sender = senderEl ? senderEl.getAttribute('email') || senderEl.innerText : "";

        sendResponse({ subject, body, sender });
    }
    return true; // keep the message channel open for async response
});