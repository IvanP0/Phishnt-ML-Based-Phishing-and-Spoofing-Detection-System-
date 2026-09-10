export const state = {
    currentUser: null,
    resetUserId: null,
    allAuditLogs: [],
};

export let riskChartInstance = null;
export let timeChartInstance = null;
export let userScopedChartInstance = null;
export let adminTimeChartInstance = null;

export function setRiskChartInstance(instance) { riskChartInstance = instance; }
export function setTimeChartInstance(instance) { timeChartInstance = instance; }
export function setUserScopedChartInstance(instance) { userScopedChartInstance = instance; }
export function setAdminTimeChartInstance(instance) { adminTimeChartInstance = instance; }

export function getRiskChartInstance() { return riskChartInstance; }
export function getTimeChartInstance() { return timeChartInstance; }
export function getUserScopedChartInstance() { return userScopedChartInstance; }
export function getAdminTimeChartInstance() { return adminTimeChartInstance; }