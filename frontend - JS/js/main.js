import { initMfaHandlers } from './mfa.js';
import { initLoginHandler, initRegisterHandler, initForgotPasswordHandlers, initSignoutHandler, initEnterKeySubmit, initPasswordStrengthIndicator, initPasswordToggles } from './auth.js';
import { initAnalyzeHandler, initImapHandler } from './history.js';
import { initAllScansFilters, initExportHandler } from './allScans.js';
import { initAuditLogFilters } from './auditLog.js';
import { initSettingsHandlers, initDeleteAccountHandler, initSettingsDropdown, updateTopbarUsername } from './settings.js';
import { initManualScanHandler } from './deepscan.js';
import { initNavigation } from './navigation.js';


initLoginHandler();
initEnterKeySubmit();
initRegisterHandler();
initForgotPasswordHandlers();
initSignoutHandler();
initAnalyzeHandler();
initImapHandler();
initAllScansFilters();
initAuditLogFilters();
initSettingsHandlers();
initDeleteAccountHandler();
initSettingsDropdown();
initManualScanHandler();
initMfaHandlers();
initNavigation();
initPasswordStrengthIndicator();
initPasswordToggles();
updateTopbarUsername();
initExportHandler();