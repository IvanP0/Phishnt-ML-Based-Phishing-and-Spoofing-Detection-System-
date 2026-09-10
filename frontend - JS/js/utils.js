export function formatScanTime(receivedAt) {
    if (!receivedAt) return "Unknown time";
    const date = new Date(receivedAt);
    if (isNaN(date.getTime())) return "Unknown time";
    return date.toLocaleString();
}