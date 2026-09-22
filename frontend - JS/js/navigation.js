import { renderAllScans } from './allScans.js';
import { renderAdminTimeChart } from './charts.js';
import { renderAuditLog } from './auditLog.js';
import { renderLinkScannerHistory } from './deepscan.js';


export function initNavigation() {
    document.querySelectorAll(".nav-item").forEach(btn => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".nav-item").forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".page").forEach(p => p.style.display = "none");

            btn.classList.add("active");
            document.getElementById(btn.dataset.page).style.display = "block";

            if (btn.dataset.page === "page-all-scans") {
                renderAllScans();
                renderAdminTimeChart(window.allScans);
            }
            if (btn.dataset.page === "page-audit-log") {
                renderAuditLog();
            }
            if (btn.dataset.page === "page-link-scanner") {
                renderLinkScannerHistory();
            }
        });
    });
}