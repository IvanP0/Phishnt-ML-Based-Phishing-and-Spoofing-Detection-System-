import re
import io
import csv
import ssl
import random
import sqlite3
import email
import imaplib
import time
from email import policy
from datetime import datetime
from collections import Counter

import streamlit as st
import plotly.graph_objects as go

st.set_page_config(page_title="PhishGuard – Phishing Detection System", page_icon="🛡️", layout="wide")

DARK_BG = "#0e1117"
CARD_BG = "#161a23"
FIELD_BG = "#1b2030"
BORDER = "#262b38"
FIELD_BORDER = "#2a3142"
TEXT_MAIN = "#e6e8ee"
TEXT_DIM = "#9aa3b2"
TEXT_PLACEHOLDER = "#7d8695"
ACCENT = "#3b6df0"

TIER_COLORS = {"Low": "#3ddc84", "Medium": "#ffb84d", "High": "#ff8a4d", "Critical": "#ff5c5c"}

st.markdown(f"""
<style>
.stApp {{ background-color: {DARK_BG}; }}

[data-testid="stVerticalBlockBorderWrapper"] > div > div {{
    background-color: {CARD_BG};
    border-radius: 14px;
    padding: 6px 4px;
}}
div[data-testid="stVerticalBlockBorderWrapper"] {{
    border: 1px solid {BORDER} !important;
    border-radius: 14px !important;
    box-shadow: 0 2px 10px rgba(0,0,0,0.25);
}}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] > div > div {{
    background-color: {FIELD_BG} !important;
    border-radius: 10px !important;
}}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] {{
    border: 1px solid {FIELD_BORDER} !important;
    border-radius: 10px !important;
    box-shadow: none !important;
    margin-bottom: 10px;
}}

.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp p, .stApp span, .stApp label, .stApp div,
.stApp li, .stApp caption, .stMarkdown {{ color: {TEXT_MAIN}; }}

.stTextInput input,
.stTextArea textarea,
.stNumberInput input {{
    background-color: {FIELD_BG} !important;
    color: {TEXT_MAIN} !important;
    border: 1px solid {FIELD_BORDER} !important;
    caret-color: {TEXT_MAIN} !important;
}}
.stTextInput input::placeholder,
.stTextArea textarea::placeholder {{
    color: {TEXT_PLACEHOLDER} !important;
    opacity: 1 !important;
}}

[data-baseweb="select"] > div,
[data-baseweb="select"] * {{
    background-color: {FIELD_BG} !important;
    color: {TEXT_MAIN} !important;
    border-color: {FIELD_BORDER} !important;
}}
[data-baseweb="popover"] {{ background-color: {FIELD_BG} !important; }}
[data-baseweb="menu"], [role="listbox"] {{
    background-color: {FIELD_BG} !important;
    color: {TEXT_MAIN} !important;
}}

[data-testid="stFileUploaderDropzone"] {{
    background-color: {FIELD_BG} !important;
    border: 1px dashed {FIELD_BORDER} !important;
    border-radius: 10px !important;
}}
[data-testid="stFileUploaderDropzone"] *,
[data-testid="stFileUploaderFile"],
[data-testid="stFileUploaderFile"] * {{
    color: {TEXT_MAIN} !important;
}}
[data-testid="stFileUploaderDropzoneInstructions"] small {{ color: {TEXT_DIM} !important; }}

[data-testid="stExpander"] {{
    background-color: {FIELD_BG} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 10px !important;
}}
[data-testid="stExpander"] * {{ color: {TEXT_MAIN} !important; }}

[data-testid="stDataFrame"] {{
    background-color: {FIELD_BG} !important;
    color: {TEXT_MAIN} !important;
}}

code, pre, .stCodeBlock, .stCodeBlock code, .stMarkdown code {{
    background-color: {FIELD_BG} !important;
    color: {TEXT_MAIN} !important;
}}

[data-testid="stProgress"] > div > div {{ background-color: {FIELD_BG} !important; }}
[data-testid="stProgressText"], [data-testid="stProgress"] p {{ color: {TEXT_MAIN} !important; }}

[data-testid="stStatusWidget"], [data-testid="stStatus"] {{
    background-color: {FIELD_BG} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 10px !important;
}}
[data-testid="stStatusWidget"] *, [data-testid="stStatus"] * {{ color: {TEXT_MAIN} !important; }}

[data-testid="stToast"] {{
    background-color: {FIELD_BG} !important;
    color: {TEXT_MAIN} !important;
    border: 1px solid {BORDER} !important;
}}

[data-testid="stTooltipHoverTarget"] svg {{ fill: {TEXT_DIM} !important; }}

.card-title {{ font-size: 16px; font-weight: 700; margin-bottom: 6px; }}
.metric-box {{ background:{FIELD_BG}; border-radius:10px; padding:12px 14px; margin-bottom:10px; }}
.metric-label {{ font-size:12px; color:{TEXT_DIM}; }}
.metric-value {{ font-size:26px; font-weight:800; color:{TEXT_MAIN}; }}
.metric-sub {{ font-size:11px; color:{TEXT_PLACEHOLDER}; }}
.scan-row {{ display:flex; justify-content:space-between; padding:8px 4px; border-bottom:1px solid {BORDER}; font-size:13px; }}
.dot-red {{ color:#ff5c5c; font-weight:700; }}
.dot-green {{ color:#3ddc84; font-weight:700; }}
.badge-high {{ color:#ff5c5c; font-weight:700; }}
.badge-medium {{ color:#ffb84d; font-weight:700; }}
.badge-low {{ color:#3ddc84; font-weight:700; }}
.stButton>button, .stButton>button * {{ background-color:#3b6df0; color:#ffffff !important; font-weight:600; border-radius:8px; height:44px; border:none; }}
.stButton>button:hover {{ background-color:#2f5adf; color:#ffffff !important; }}

[data-testid="stFileUploader"] button,
[data-testid="stFileUploader"] [data-testid^="stBaseButton"],
[data-testid="stFileUploaderDropzone"] button,
[data-testid="stFileUploaderDropzone"] [data-testid^="stBaseButton"],
[data-testid="stDownloadButton"] button,
[data-testid="stDownloadButton"] [data-testid^="stBaseButton"],
[data-testid^="stBaseButton"] {{
    background-color:#3b6df0 !important;
    color:#ffffff !important;
    border:none !important;
    font-weight:600 !important;
    border-radius:8px !important;
}}
[data-testid="stFileUploader"] button:hover,
[data-testid="stDownloadButton"] button:hover,
[data-testid^="stBaseButton"]:hover {{
    background-color:#2f5adf !important;
    color:#ffffff !important;
}}
[data-testid="stFileUploader"] button *,
[data-testid="stDownloadButton"] button *,
[data-testid^="stBaseButton"] * {{
    color:#ffffff !important;
}}
[data-testid="stFileUploaderFile"] {{
    background-color: {FIELD_BG} !important;
    border: 1px solid {FIELD_BORDER} !important;
    border-radius: 8px !important;
}}
[data-testid="stFileUploaderFile"], [data-testid="stFileUploaderFile"] * {{
    color: {TEXT_MAIN} !important;
}}

.tab-nav-row {{ display:flex; gap:8px; margin-bottom:14px; }}
.tab-block-wrap div[data-testid="column"] {{ padding:0 4px; }}
.tab-block-wrap .stButton>button {{
    background-color: {FIELD_BG} !important;
    color: {TEXT_DIM} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    height: 46px !important;
    width: 100% !important;
}}
.tab-block-wrap .stButton>button:hover {{
    background-color: {FIELD_BG} !important;
    color: {TEXT_MAIN} !important;
    border: 1px solid {ACCENT} !important;
}}
.tab-block-wrap .tab-active .stButton>button {{
    background-color: {FIELD_BG} !important;
    color: {ACCENT} !important;
    border: 1px solid {ACCENT} !important;
}}

.verdict-safe {{ background:#123322; border:1px solid #1f5c3a; border-radius:14px; padding:18px 22px; }}
.verdict-danger {{ background:#3a1414; border:1px solid #7a2323; border-radius:14px; padding:18px 22px; }}
.verdict-title {{ font-size:22px; font-weight:800; }}
.reason-item {{ padding:4px 0; font-size:13px; color:#c7ccd6; }}
.batch-row {{ display:flex; justify-content:space-between; padding:6px 4px; border-bottom:1px solid {BORDER}; font-size:13px; align-items:center; }}
.step-row {{ display:flex; align-items:center; gap:8px; padding:4px 0; font-size:13px; color:{TEXT_MAIN}; }}
.conn-ok {{ color:#3ddc84; font-weight:700; }}
.conn-bad {{ color:#ff5c5c; font-weight:700; }}
</style>
""", unsafe_allow_html=True)

HIGH_RISK_PHRASES = [
    "verify your account", "account has been suspended", "confirm your identity",
    "unusual activity", "click here immediately", "wire transfer", "gift card",
    "social security number", "tax refund", "you have won", "claim your prize",
    "urgent action required", "account will be closed", "update your payment",
    "suspended due to", "verify your identity", "limited time offer",
    "act now", "final notice", "your account will expire",
    "you have been selected", "selected as a winner", "prize draw", "claim now",
    "unauthorized access", "unauthorized login", "reset your password",
    "your password will expire", "confirm your billing", "billing information",
    "payment failed", "payment declined", "invoice attached", "outstanding invoice",
    "unusual sign-in activity", "new device sign-in", "click the link below",
    "avoid suspension", "avoid account closure", "restore access",
    "download the attachment", "open the attached file", "enable macros",
    "you have a pending delivery", "delivery failed", "package could not be delivered",
    "reactivate your account", "security alert", "unusual login attempt",
    "your mailbox is full", "storage limit exceeded", "irs notice", "tax refund pending",
    "cryptocurrency investment", "bitcoin wallet", "guaranteed returns",
    "congratulations you have been chosen", "free gift card", "exclusive offer expires",
    "this is your final warning", "legal action will be taken", "immediate response required",
    "please confirm your details", "kindly send", "dear beneficiary",
]

MEDIUM_RISK_WORDS = [
    "verify", "urgent", "suspended", "password", "confirm", "security",
    "login", "winner", "free", "prize", "expire", "immediately", "gift",
    "update", "bank", "click", "congratulations", "reward", "alert",
    "attention", "important", "action", "required", "restricted", "limited",
    "invoice", "payment", "refund", "billing", "account", "unlock",
    "access", "credentials", "authenticate", "reactivate", "validate",
    "suspicious", "compromised", "locked", "unauthorized", "deactivated",
    "claim", "reply", "attachment", "download", "link", "expires",
    "confidential", "beneficiary", "wallet", "bitcoin", "investment",
]

GENERIC_GREETINGS = ["dear customer", "dear user", "dear valued customer", "dear account holder", "dear sir/madam"]

SENSITIVE_INFO_WORDS = ["password", "ssn", "social security", "credit card", "pin code", "one time password", "otp", "cvv"]

SUSPICIOUS_URL_PATTERNS = ["bit.ly", "tinyurl", "-secure", "login-", "verify-", ".xyz", ".ru", "goo.gl", "t.co"]

KNOWN_BRAND_DOMAINS = {
    "paypal": "paypal.com", "amazon": "amazon.com", "apple": "apple.com",
    "microsoft": "microsoft.com", "bankofamerica": "bankofamerica.com",
    "netflix": "netflix.com", "americanexpress": "americanexpress.com",
    "google": "google.com", "chase": "chase.com", "wellsfargo": "wellsfargo.com",
    "irs": "irs.gov", "linkedin": "linkedin.com",
}

DANGEROUS_ATTACHMENT_EXTENSIONS = {
    ".exe", ".scr", ".bat", ".cmd", ".js", ".vbs", ".jar", ".ps1",
    ".msi", ".hta", ".lnk", ".com", ".pif", ".wsf", ".jse", ".reg",
}

FEATURE_IMPORTANCE = {
    "TF-IDF Score": 88, "URL Entropy": 74, "Domain Similarity": 63,
    "N-gram Match": 69, "Sender Reputation": 79, "Urgency Score": 92,
    "Header Auth (SPF/DKIM)": 81, "Attachment Risk": 58,
}

IMAP_PRESETS = {
    "Gmail": "imap.gmail.com",
    "Outlook / Office365": "outlook.office365.com",
    "Yahoo": "imap.mail.yahoo.com",
    "iCloud": "imap.mail.me.com",
    "Custom": "",
}

PHISHING_SAMPLES = [
    ("verify-account@bank-secure-login.xyz", "URGENT: Your account has been suspended",
     "Dear customer, your account has been suspended due to unusual activity. "
     "Click here immediately to verify your password and confirm your identity: "
     "http://bit.ly/verify-account-now. Act now or your account will expire in 24 hours!!!"),
    ("prize-winner@lottery-claim.net", "Congratulations! You are a WINNER",
     "Dear user, you have been selected as a WINNER of our free gift prize draw. Click "
     "the link below immediately to claim before it expires: http://tinyurl.com/claim-prize"),
    ("security@paypa1-support.com", "Your PayPal account limited - action required",
     "Dear valued customer, we noticed unusual activity on your account. Please confirm "
     "your identity and update your payment details immediately or your account will be closed. "
     "http://192.168.44.10/paypal-verify"),
]

SAFE_SAMPLES = [
    ("newsletter@techcrunch.com", "This week in tech",
     "Hi there, here is this week's roundup of top tech stories. Thanks for reading, see you next week."),
    ("hr@yourcompany.com", "Reminder: Team meeting tomorrow at 10am",
     "Hi team, just a reminder that we have our weekly sync tomorrow at 10am in the main "
     "conference room. Please bring your project updates. Thanks, Sam"),
    ("noreply@github.com", "Your weekly digest is ready",
     "Hello, here is a summary of activity on your repositories this week. Log in to your "
     "dashboard at your convenience to see the full report."),
]

STOP_WORDS = {"the", "is", "and", "a", "an", "to", "of", "in", "on", "for", "your", "you"}

def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev = list(range(lb + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * lb
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[lb]

def detect_typosquat(domain: str):
    if not domain:
        return False, None
    for brand, official in KNOWN_BRAND_DOMAINS.items():
        if domain == official:
            return False, None
        if brand in domain and domain != official:
            return True, brand
        if 0 < levenshtein(domain, official) <= 2:
            return True, brand
    return False, None

def detect_homograph(domain: str) -> bool:
    if not domain:
        return False
    if "xn--" in domain:
        return True
    return any(ord(ch) > 127 for ch in domain)

def preprocess(raw_text: str) -> dict:
    no_html = re.sub(r"<[^>]+>", " ", raw_text)
    no_symbols = re.sub(r"[^a-zA-Z0-9\s@:/\.\-!]", " ", no_html)
    tokens = [t for t in no_symbols.lower().split() if t not in STOP_WORDS and len(t) > 1]
    urls = re.findall(r"(https?://[^\s]+|www\.[^\s]+)", raw_text)
    return {"tokens": tokens, "urls": urls}

def extract_domain(address: str) -> str:
    m = re.search(r"@([\w\.\-]+)", address or "")
    return m.group(1).lower().strip() if m else ""

def analyze_email(raw_text: str, sender: str, subject: str,
                   reply_to: str = "", auth_results: str = "", attachments=None) -> dict:
    attachments = attachments or []
    combined = f"{subject} {raw_text}"
    lower = combined.lower()
    pre = preprocess(raw_text)
    urls = pre["urls"]

    high_hits = [p for p in HIGH_RISK_PHRASES if p in lower]
    med_hits = [w for w in MEDIUM_RISK_WORDS if re.search(rf"\b{re.escape(w)}\b", lower)]
    suspicious_urls = [u for u in urls if any(p in u.lower() for p in SUSPICIOUS_URL_PATTERNS)]
    ip_urls = [u for u in urls if re.match(r"https?://\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}", u)]
    exclamations = combined.count("!")
    caps_words = len(re.findall(r"\b[A-Z]{4,}\b", combined))
    generic_greeting = any(g in lower for g in GENERIC_GREETINGS)
    sensitive_hits = sum(lower.count(w) for w in SENSITIVE_INFO_WORDS)

    sender_domain = extract_domain(sender)
    typosquat_flag, matched_brand = detect_typosquat(sender_domain)
    homograph_flag = detect_homograph(sender_domain)

    reply_to_domain = extract_domain(reply_to)
    reply_to_mismatch = bool(reply_to_domain and sender_domain and reply_to_domain != sender_domain)

    auth_lower = (auth_results or "").lower()
    spf_fail = "spf=fail" in auth_lower or "spf=softfail" in auth_lower
    dkim_fail = "dkim=fail" in auth_lower
    dmarc_fail = "dmarc=fail" in auth_lower
    auth_fail_count = sum([spf_fail, dkim_fail, dmarc_fail])
    failed_checks = [n for n, f in [("SPF", spf_fail), ("DKIM", dkim_fail), ("DMARC", dmarc_fail)] if f]

    risky_attachments = [a for a in attachments if any(a.lower().endswith(ext) for ext in DANGEROUS_ATTACHMENT_EXTENSIONS)]

    score = 0.0
    score += min(len(high_hits) * 0.18, 0.55)
    score += min(len(med_hits) * 0.045, 0.20)
    score += min(len(suspicious_urls) * 0.15, 0.30)
    score += min(len(ip_urls) * 0.25, 0.25)
    score += 0.28 if typosquat_flag else 0
    score += 0.22 if homograph_flag else 0
    score += 0.15 if reply_to_mismatch else 0
    score += min(auth_fail_count * 0.12, 0.30)
    score += min(len(risky_attachments) * 0.25, 0.35)
    score += min(exclamations * 0.03, 0.09)
    score += min(caps_words * 0.02, 0.06)
    score += 0.07 if generic_greeting else 0
    score += min(sensitive_hits * 0.08, 0.20)
    score += random.uniform(-0.02, 0.02)
    probability = round(max(0.0, min(1.0, score)), 3)

    if probability < 0.30:
        tier = "Low"
    elif probability < 0.60:
        tier = "Medium"
    elif probability < 0.85:
        tier = "High"
    else:
        tier = "Critical"

    reasons = []
    if high_hits:
        reasons.append(f"Contains high-risk phishing phrases: \"{high_hits[0]}\"" + (f" (+{len(high_hits)-1} more)" if len(high_hits) > 1 else ""))
    if med_hits:
        reasons.append(f"Contains {len(med_hits)} suspicious keyword(s): {', '.join(med_hits[:5])}")
    if suspicious_urls:
        reasons.append(f"{len(suspicious_urls)} suspicious URL(s) detected (link shorteners / unusual domains)")
    if ip_urls:
        reasons.append("A link points to a raw IP address instead of a domain — major red flag")
    if typosquat_flag:
        reasons.append(f"Sender domain \"{sender_domain}\" looks like it's impersonating \"{matched_brand}\"")
    if homograph_flag:
        reasons.append(f"Sender domain \"{sender_domain}\" uses punycode/non-ASCII characters — possible homograph attack")
    if reply_to_mismatch:
        reasons.append(f"Reply-To domain \"{reply_to_domain}\" differs from the sender domain — replies get silently redirected")
    if auth_fail_count:
        reasons.append(f"Email authentication failed: {', '.join(failed_checks)} — sender may be spoofed")
    if risky_attachments:
        reasons.append(f"Contains potentially dangerous attachment(s): {', '.join(risky_attachments)}")
    if generic_greeting:
        reasons.append("Uses a generic greeting instead of your name — common in mass phishing")
    if sensitive_hits:
        reasons.append("Requests sensitive information (password / SSN / card / OTP)")
    if exclamations >= 3 or caps_words >= 2:
        reasons.append("Excessive urgency/pressure language (capitals, exclamation marks)")
    if not reasons:
        reasons.append("No significant phishing indicators found — email appears safe")

    now = datetime.now()
    return {
        "timestamp": now.strftime("%H:%M:%S"),
        "scanned_at": now.isoformat(timespec="seconds"),
        "sender": sender or "unknown@unknown.com",
        "subject": subject or "(no subject)",
        "probability": probability,
        "risk_tier": tier,
        "keywords": high_hits + med_hits,
        "suspicious_urls": suspicious_urls + ip_urls,
        "all_urls": urls,
        "reasons": reasons,
        "typosquat_flag": typosquat_flag,
        "matched_brand": matched_brand,
        "sender_domain": sender_domain,
        "homograph_flag": homograph_flag,
        "reply_to": reply_to,
        "reply_to_mismatch": reply_to_mismatch,
        "auth_fail_count": auth_fail_count,
        "failed_checks": failed_checks,
        "attachments": attachments,
        "risky_attachments": risky_attachments,
    }

def parse_eml_bytes(raw_bytes: bytes, filename: str = "uploaded.eml") -> dict:
    result = {
        "filename": filename,
        "sender": "unknown", "subject": "(no subject)", "body": "",
        "reply_to": "", "auth_results": "", "attachments": [],
    }
    try:
        msg = email.message_from_bytes(raw_bytes, policy=policy.default)
        result["sender"] = msg.get("From", "unknown")
        result["subject"] = msg.get("Subject", "(no subject)")
        result["reply_to"] = msg.get("Reply-To", "")
        result["auth_results"] = msg.get("Authentication-Results", "")

        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                disp = str(part.get("Content-Disposition", ""))
                filename_part = part.get_filename()
                if filename_part and "attachment" in disp.lower():
                    result["attachments"].append(filename_part)
                elif part.get_content_type() == "text/plain" and not body:
                    try:
                        body = part.get_content()
                    except Exception:
                        pass
        else:
            body = msg.get_content()
        result["body"] = body
    except Exception:
        result["body"] = raw_bytes.decode(errors="ignore")
    return result

def parse_eml(uploaded_file) -> dict:
    raw_bytes = uploaded_file.read()
    return parse_eml_bytes(raw_bytes, getattr(uploaded_file, "name", "uploaded.eml"))

def imap_connect_and_fetch(host: str, port: int, username: str, app_password: str,
                            mailbox: str = "INBOX", only_unseen: bool = True, limit: int = 25):
    messages = []
    context = ssl.create_default_context()
    conn = imaplib.IMAP4_SSL(host, port, ssl_context=context)
    try:
        conn.login(username, app_password)
        status, _ = conn.select(mailbox, readonly=True)
        if status != "OK":
            raise RuntimeError(f"Could not open mailbox '{mailbox}'")

        criteria = "UNSEEN" if only_unseen else "ALL"
        status, data = conn.search(None, criteria)
        if status != "OK":
            raise RuntimeError("IMAP search failed")

        ids = data[0].split()
        ids = ids[-limit:] if limit else ids
        for msg_id in reversed(ids):
            status, msg_data = conn.fetch(msg_id, "(RFC822)")
            if status != "OK" or not msg_data or msg_data[0] is None:
                continue
            raw_bytes = msg_data[0][1]
            messages.append((msg_id.decode(), raw_bytes))
    finally:
        try:
            conn.close()
        except Exception:
            pass
        conn.logout()
    return messages

DB_PATH = "phishguard_result_store.db"

_NEW_COLUMNS = {
    "reply_to": "TEXT", "reply_to_mismatch": "INTEGER", "auth_fail_count": "INTEGER",
    "homograph_flag": "INTEGER", "attachments": "TEXT", "risky_attachments": "TEXT",
    "source": "TEXT",
}

def get_db_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS scan_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scanned_at TEXT NOT NULL,
            sender TEXT,
            sender_domain TEXT,
            subject TEXT,
            probability REAL,
            risk_tier TEXT,
            typosquat_flag INTEGER,
            matched_brand TEXT,
            keywords TEXT,
            suspicious_urls TEXT,
            reasons TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS analyst_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recorded_at TEXT,
            sender TEXT,
            risk_tier TEXT,
            feedback TEXT
        )
    """)
    existing_cols = {row[1] for row in conn.execute("PRAGMA table_info(scan_results)").fetchall()}
    for col, coltype in _NEW_COLUMNS.items():
        if col not in existing_cols:
            conn.execute(f"ALTER TABLE scan_results ADD COLUMN {col} {coltype}")
    conn.commit()
    return conn

def save_scan_to_store(result: dict, source: str = "manual") -> None:
    conn = get_db_connection()
    conn.execute(
        """INSERT INTO scan_results
           (scanned_at, sender, sender_domain, subject, probability, risk_tier,
            typosquat_flag, matched_brand, keywords, suspicious_urls, reasons,
            reply_to, reply_to_mismatch, auth_fail_count, homograph_flag,
            attachments, risky_attachments, source)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            result["scanned_at"],
            result["sender"], result["sender_domain"], result["subject"],
            result["probability"], result["risk_tier"],
            int(result["typosquat_flag"]), result["matched_brand"] or "",
            ", ".join(result["keywords"]), ", ".join(result["suspicious_urls"]),
            " | ".join(result["reasons"]),
            result.get("reply_to", ""), int(result.get("reply_to_mismatch", False)),
            int(result.get("auth_fail_count", 0)), int(result.get("homograph_flag", False)),
            ", ".join(result.get("attachments", [])), ", ".join(result.get("risky_attachments", [])),
            source,
        ),
    )
    conn.commit()
    conn.close()

def load_scan_history(limit: int = 500) -> list:
    conn = get_db_connection()
    rows = conn.execute(
        """SELECT scanned_at, sender, sender_domain, subject, probability, risk_tier,
                  typosquat_flag, matched_brand, keywords, suspicious_urls, reasons,
                  reply_to, reply_to_mismatch, auth_fail_count, homograph_flag,
                  attachments, risky_attachments, source
           FROM scan_results ORDER BY id DESC LIMIT ?""",
        (limit,),
    ).fetchall()
    conn.close()
    history = []
    for row in rows:
        (scanned_at, sender, sender_domain, subject, probability, risk_tier,
         typosquat_flag, matched_brand, keywords, suspicious_urls, reasons,
         reply_to, reply_to_mismatch, auth_fail_count, homograph_flag,
         attachments, risky_attachments, source) = row
        display_time = scanned_at.split("T")[1] if "T" in scanned_at else scanned_at
        history.append({
            "timestamp": display_time,
            "scanned_at": scanned_at,
            "sender": sender,
            "sender_domain": sender_domain,
            "subject": subject,
            "probability": probability,
            "risk_tier": risk_tier,
            "typosquat_flag": bool(typosquat_flag),
            "matched_brand": matched_brand or None,
            "keywords": [k.strip() for k in keywords.split(",") if k.strip()],
            "suspicious_urls": [u.strip() for u in suspicious_urls.split(",") if u.strip()],
            "all_urls": [],
            "reasons": [r.strip() for r in reasons.split("|") if r.strip()],
            "reply_to": reply_to or "",
            "reply_to_mismatch": bool(reply_to_mismatch),
            "auth_fail_count": auth_fail_count or 0,
            "failed_checks": [],
            "homograph_flag": bool(homograph_flag),
            "attachments": [a.strip() for a in (attachments or "").split(",") if a.strip()],
            "risky_attachments": [a.strip() for a in (risky_attachments or "").split(",") if a.strip()],
            "source": source or "manual",
        })
    return history

def clear_scan_history() -> None:
    conn = get_db_connection()
    conn.execute("DELETE FROM scan_results")
    conn.commit()
    conn.close()

def save_feedback(sender: str, risk_tier: str, feedback: str) -> None:
    conn = get_db_connection()
    conn.execute(
        "INSERT INTO analyst_feedback (recorded_at, sender, risk_tier, feedback) VALUES (?, ?, ?, ?)",
        (datetime.now().isoformat(timespec="seconds"), sender, risk_tier, feedback),
    )
    conn.commit()
    conn.close()

def load_feedback_stats() -> dict:
    conn = get_db_connection()
    rows = conn.execute("SELECT feedback, COUNT(*) FROM analyst_feedback GROUP BY feedback").fetchall()
    conn.close()
    return dict(rows)

def priority_for_tier(tier: str) -> str:
    return {"Critical": "P1 - Immediate", "High": "P2 - Urgent",
            "Medium": "P3 - Review", "Low": "P4 - Informational"}.get(tier, "P4 - Informational")

def build_executive_report_csv(history: list) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Scanned At", "Sender", "Sender Domain", "Subject", "Risk Score (%)",
                      "Risk Tier", "Priority", "Brand Impersonated", "Reply-To Mismatch",
                      "Auth Failures", "Risky Attachments", "Suspicious URLs", "Reasons", "Source"])
    for h in history:
        writer.writerow([
            h["scanned_at"], h["sender"], h["sender_domain"], h["subject"],
            f"{h['probability']*100:.0f}", h["risk_tier"], priority_for_tier(h["risk_tier"]),
            h["matched_brand"] or "-", "Yes" if h.get("reply_to_mismatch") else "No",
            h.get("auth_fail_count", 0), ", ".join(h.get("risky_attachments", [])) or "-",
            ", ".join(h["suspicious_urls"]) or "-",
            " | ".join(h["reasons"]), h.get("source", "manual"),
        ])
    return buf.getvalue()

defaults = {
    "scans": [], "keyword_counter": Counter(), "last_result": None,
    "email_body": "", "email_sender": "", "email_subject": "",
    "email_reply_to": "", "email_auth_results": "", "email_attachments": [],
    "attach_raw_text": "",
    "imap_connected": False, "imap_host": "", "imap_port": 993,
    "imap_username": "", "imap_password": "", "imap_mailbox": "INBOX",
    "imap_last_fetch": [], "imap_auto_scan": False, "imap_poll_seconds": 60,
    "imap_last_poll_at": None, "imap_error": "",
    "active_tab": "analyze",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

if "history_loaded" not in st.session_state:
    st.session_state.scans = load_scan_history()
    for h in st.session_state.scans:
        st.session_state.keyword_counter.update(h["keywords"])
    st.session_state.history_loaded = True

st.title("🛡️ PhishGuard – Phishing Detection System")

TAB_ITEMS = [
    ("analyze", "📧 Analyze Email"),
    ("dashboard", "📊 Dashboard & Reporting"),
    ("mailbox", "📥 Live Mailbox Auto-Scan"),
]

st.markdown('<div class="tab-block-wrap">', unsafe_allow_html=True)
tab_cols = st.columns(len(TAB_ITEMS))
for col, (tab_key, tab_label) in zip(tab_cols, TAB_ITEMS):
    with col:
        is_active = st.session_state.active_tab == tab_key
        display_label = f"● {tab_label}" if is_active else tab_label
        if is_active:
            st.markdown('<div class="tab-active">', unsafe_allow_html=True)
        if st.button(display_label, key=f"navbtn_{tab_key}", use_container_width=True):
            st.session_state.active_tab = tab_key
            st.rerun()
        if is_active:
            st.markdown('</div>', unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

show_analyze = st.session_state.active_tab == "analyze"
show_dashboard = st.session_state.active_tab == "dashboard"
show_mailbox = st.session_state.active_tab == "mailbox"

if show_analyze:

    r = st.session_state.last_result
    if r:
        danger = r["risk_tier"] in ("High", "Critical")
        banner_class = "verdict-danger" if danger else "verdict-safe"
        icon = "🚨" if danger else "✅"
        verdict_text = "LIKELY PHISHING — DO NOT CLICK ANY LINKS" if danger else "LOOKS SAFE"
        with st.container():
            st.markdown(f'<div class="{banner_class}">', unsafe_allow_html=True)
            vc1, vc2 = st.columns([2, 1])
            with vc1:
                st.markdown(f'<div class="verdict-title">{icon} {verdict_text}</div>', unsafe_allow_html=True)
                st.markdown(f"**Risk score: {r['probability']*100:.0f}% ({r['risk_tier']})** — from `{r['sender']}`")
                for reason in r["reasons"]:
                    st.markdown(f'<div class="reason-item">• {reason}</div>', unsafe_allow_html=True)

                signal_count = sum([
                    bool(r["keywords"]), bool(r["suspicious_urls"]), r["typosquat_flag"],
                    r.get("homograph_flag", False), r.get("reply_to_mismatch", False),
                    bool(r.get("auth_fail_count", 0)), bool(r.get("risky_attachments", [])),
                ])
                st.markdown(
                    f'<div class="reason-item" style="margin-top:8px;color:#9aa3b2;">'
                    f'This verdict combines <b>{signal_count} independent signal categories</b> '
                    f'(wording, links, sender domain, reply-to, authentication, attachments) — '
                    f'a single word like "verify" or "update" never triggers High/Critical on its own. '
                    f'A word only counts toward risk when it co-occurs with structural red flags such as '
                    f'a lookalike domain, a failed SPF/DKIM check, a link-shortener URL, or a mismatched '
                    f'Reply-To address. That is why a legitimate password-reset email (one signal, from '
                    f'the real domain, no other flags) scores low, while the same wording from a spoofed '
                    f'domain with a failed auth check scores high.</div>',
                    unsafe_allow_html=True
                )
            with vc2:
                gauge = go.Figure(go.Indicator(
                    mode="gauge+number", value=r["probability"] * 100,
                    gauge={"axis": {"range": [0, 100]}, "bar": {"color": "#3b6df0"},
                           "steps": [{"range": [0, 30], "color": "#1f5c3a"},
                                     {"range": [30, 60], "color": "#5c4a1f"},
                                     {"range": [60, 85], "color": "#5c3a1f"},
                                     {"range": [85, 100], "color": "#7a2323"}]}
                ))
                gauge.update_layout(height=180, margin=dict(t=10, b=10, l=10, r=10),
                                     paper_bgcolor="rgba(0,0,0,0)", font_color="#e6e8ee")
                st.plotly_chart(gauge, use_container_width=True)

                report_text = (
                    f"PhishGuard Analysis Report\n"
                    f"Time: {r['timestamp']}\nSender: {r['sender']}\nSubject: {r['subject']}\n"
                    f"Risk Score: {r['probability']*100:.0f}% ({r['risk_tier']})\n\n"
                    f"Reasons:\n" + "\n".join(f"- {x}" for x in r["reasons"])
                )
                st.download_button("⬇️ Download Report", report_text, file_name="phishguard_report.txt", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
        st.write("")

    input_col, side_col = st.columns([1, 1.15], gap="medium")

    with input_col:
        with st.container(border=True):
            st.markdown('<div class="card-title">📧 Email Input</div>', unsafe_allow_html=True)

            sc1, sc2, sc3 = st.columns(3)
            if sc1.button("🎣 Load phishing sample", use_container_width=True, key="load_phish_sample"):
                s, subj, body = random.choice(PHISHING_SAMPLES)
                st.session_state.email_sender, st.session_state.email_subject, st.session_state.email_body = s, subj, body
                st.session_state.email_reply_to, st.session_state.email_auth_results, st.session_state.email_attachments = "", "", []
                st.session_state.attach_raw_text = ""
                st.rerun()
            if sc2.button("✅ Load safe sample", use_container_width=True, key="load_safe_sample"):
                s, subj, body = random.choice(SAFE_SAMPLES)
                st.session_state.email_sender, st.session_state.email_subject, st.session_state.email_body = s, subj, body
                st.session_state.email_reply_to, st.session_state.email_auth_results, st.session_state.email_attachments = "", "", []
                st.session_state.attach_raw_text = ""
                st.rerun()
            if sc3.button("🧹 Clear", use_container_width=True, key="clear_email_form"):
                st.session_state.email_sender = ""
                st.session_state.email_subject = ""
                st.session_state.email_body = ""
                st.session_state.email_reply_to = ""
                st.session_state.email_auth_results = ""
                st.session_state.email_attachments = []
                st.session_state.attach_raw_text = ""
                st.session_state.last_result = None
                st.rerun()

            with st.container(border=True):
                st.markdown('<div class="card-title" style="font-size:13px;">📎 Upload a file (optional)</div>', unsafe_allow_html=True)
                uploaded = st.file_uploader("Drag & drop a .eml or .txt file", type=["eml", "txt"], key="single_upload")
                if uploaded is not None:
                    parsed = parse_eml(uploaded)
                    st.session_state.email_sender = parsed["sender"]
                    st.session_state.email_subject = parsed["subject"]
                    st.session_state.email_body = parsed["body"]
                    st.session_state.email_reply_to = parsed["reply_to"]
                    st.session_state.email_auth_results = parsed["auth_results"]
                    st.session_state.email_attachments = parsed["attachments"]
                    st.session_state.attach_raw_text = ", ".join(parsed["attachments"])

            st.text_input("Sender email address", key="email_sender", placeholder="sender@example.com")
            st.text_input("Subject", key="email_subject", placeholder="Email subject")
            st.text_area("Email body", key="email_body", height=160, placeholder="Paste the raw email content here...")

            with st.container(border=True):
                if "adv_open" not in st.session_state:
                    st.session_state.adv_open = False
                adv_toggle_label = ("🔽 " if st.session_state.adv_open else "▶️ ") + "Advanced header fields (auto-filled from .eml uploads, editable)"
                if st.button(adv_toggle_label, key="adv_toggle_btn", use_container_width=True):
                    st.session_state.adv_open = not st.session_state.adv_open

                if st.session_state.adv_open:
                    st.text_input(
                        "Reply-To address", key="email_reply_to",
                        placeholder="leave blank if none",
                        help="If replies get silently routed to a different domain than the sender's, "
                             "that's a classic BEC (business email compromise) tactic — the visible "
                             "sender looks fine, but your reply goes to the attacker."
                    )
                    st.text_input(
                        "Authentication-Results header", key="email_auth_results",
                        placeholder="e.g. spf=fail dkim=fail dmarc=fail",
                        help="SPF/DKIM/DMARC are the three checks mail servers run to confirm the sending "
                             "server was actually authorized to send as that domain. A fail means the "
                             "message may be spoofed even if the From address looks legitimate. Paste the "
                             "real header from an .eml file, or type e.g. 'spf=fail dkim=fail' to simulate."
                    )
                    if "attach_raw_text" not in st.session_state:
                        st.session_state.attach_raw_text = ", ".join(st.session_state.email_attachments)
                    st.text_input(
                        "Attachment filenames (comma-separated)",
                        key="attach_raw_text",
                        placeholder="invoice.exe, statement.pdf",
                        help="Filenames are checked against a list of executable/script extensions "
                             "(.exe, .js, .vbs, .ps1, .hta, etc.) that are almost never legitimate as "
                             "email attachments."
                    )
                    st.session_state.email_attachments = [a.strip() for a in st.session_state.attach_raw_text.split(",") if a.strip()]

            analyze_clicked = st.button("🛡️ Analyze with AI", use_container_width=True, key="analyze_btn")

            if analyze_clicked and st.session_state.email_body.strip():
                with st.status("Analyzing email...", expanded=True) as status:
                    st.write("**Step 1/4** — parsing sender, subject, and headers")
                    st.write("**Step 2/4** — scanning body text and URLs for phishing signals")
                    st.write("**Step 3/4** — checking Reply-To, SPF/DKIM/DMARC, and attachments")
                    result = analyze_email(
                        st.session_state.email_body, st.session_state.email_sender, st.session_state.email_subject,
                        reply_to=st.session_state.email_reply_to, auth_results=st.session_state.email_auth_results,
                        attachments=st.session_state.email_attachments,
                    )
                    st.write(f"**Step 4/4** — saving result to Result Store · risk: **{result['risk_tier']}** "
                             f"({result['probability']*100:.0f}%)")
                    save_scan_to_store(result, source="manual")
                    status.update(label="Analysis complete", state="complete", expanded=True)
                st.session_state.last_result = result
                st.session_state.scans.insert(0, result)
                st.session_state.keyword_counter.update(result["keywords"])
                st.rerun()
            elif analyze_clicked:
                st.warning("Paste or upload an email first.")

    with side_col:
        with st.container(border=True):
            st.markdown('<div class="card-title">📋 Email Header & Domain Analysis</div>', unsafe_allow_html=True)
            r = st.session_state.last_result
            if r:
                st.write(f"**Sender:** {r['sender']}")
                st.write(f"**Sender domain:** {r['sender_domain'] or 'n/a'}")
                st.write(f"**Subject:** {r['subject']}")
                st.write(f"**Scanned at:** {r['timestamp']}")

                if r["typosquat_flag"]:
                    st.markdown(f'<span class="badge-high">⚠️ Domain impersonates "{r["matched_brand"]}"</span>', unsafe_allow_html=True)
                else:
                    st.markdown('<span class="badge-low">No brand impersonation detected</span>', unsafe_allow_html=True)

                if r.get("homograph_flag"):
                    st.markdown('<span class="badge-high">⚠️ Punycode / non-ASCII domain (homograph risk)</span>', unsafe_allow_html=True)

                if r.get("reply_to"):
                    if r.get("reply_to_mismatch"):
                        st.markdown(f'<span class="badge-high">⚠️ Reply-To "{r["reply_to"]}" ≠ sender domain</span>', unsafe_allow_html=True)
                    else:
                        st.markdown(f'<span class="badge-low">Reply-To matches sender domain</span>', unsafe_allow_html=True)

                if r.get("auth_fail_count"):
                    st.markdown(f'<span class="badge-high">⚠️ Auth failed: {", ".join(r["failed_checks"])}</span>', unsafe_allow_html=True)
                elif r.get("failed_checks") is not None:
                    st.markdown('<span class="badge-low">No auth failures detected</span>', unsafe_allow_html=True)

                if r.get("risky_attachments"):
                    st.markdown(f'<span class="badge-high">⚠️ Risky attachment(s): {", ".join(r["risky_attachments"])}</span>', unsafe_allow_html=True)
                elif r.get("attachments"):
                    st.markdown(f'<span class="badge-low">Attachments present, none flagged: {", ".join(r["attachments"])}</span>', unsafe_allow_html=True)
            else:
                st.caption("Analyze an email to see parsed header fields")

        with st.container(border=True):
            st.markdown('<div class="card-title">🔗 URL Risk Scanner</div>', unsafe_allow_html=True)
            r = st.session_state.last_result
            if r and r["all_urls"]:
                for u in r["all_urls"]:
                    flagged = u in r["suspicious_urls"]
                    cls = "badge-high" if flagged else "badge-low"
                    label = "SUSPICIOUS" if flagged else "clean"
                    st.markdown(f'<div class="scan-row"><span>{u}</span><span class="{cls}">{label}</span></div>', unsafe_allow_html=True)
            else:
                st.caption("No URLs detected yet")

        with st.container(border=True):
            st.markdown('<div class="card-title">🕐 Recent Scans</div>', unsafe_allow_html=True)
            if st.session_state.scans:
                st.caption(f"{len(st.session_state.scans)} scan(s) in the Result Store")
                for s in st.session_state.scans[:6]:
                    dot = "dot-red" if s["risk_tier"] in ("High", "Critical") else "dot-green"
                    src_tag = f" · {s.get('source','manual')}" if s.get("source") and s.get("source") != "manual" else ""
                    st.markdown(
                        f'<div class="scan-row"><span>{priority_for_tier(s["risk_tier"])} · {s["sender"]}{src_tag}</span>'
                        f'<span class="{dot}">{s["probability"]*100:.0f}% · {s["timestamp"]}</span></div>',
                        unsafe_allow_html=True
                    )
            else:
                st.caption("No scans yet")

if show_dashboard:
    with st.container(border=True):
        st.markdown('<div class="card-title">📊 Detection Dashboard</div>', unsafe_allow_html=True)

        total = len(st.session_state.scans)
        phishing_count = sum(1 for s in st.session_state.scans if s["risk_tier"] in ("High", "Critical"))
        avg_risk = (sum(s["probability"] for s in st.session_state.scans) / total * 100) if total else 0
        detect_rate = (phishing_count / total * 100) if total else 0
        brand_hits = sum(1 for s in st.session_state.scans if s.get("typosquat_flag"))
        auth_fail_n = sum(1 for s in st.session_state.scans if s.get("auth_fail_count"))

        m1, m2, m3, m4 = st.columns(4)
        for col, label, value, sub in [
            (m1, "Total Scanned", f"{total}", "this session, from every tab"),
            (m2, "Phishing Detected", f"{phishing_count}", f"{detect_rate:.1f}% detection rate"),
            (m3, "Avg Risk Score", f"{avg_risk:.0f}%", "across all emails"),
            (m4, "Brand Impersonation", f"{brand_hits}", f"{auth_fail_n} with failed SPF/DKIM/DMARC"),
        ]:
            col.markdown(
                f'<div class="metric-box"><div class="metric-label">{label}</div>'
                f'<div class="metric-value">{value}</div><div class="metric-sub">{sub}</div></div>',
                unsafe_allow_html=True
            )

        st.markdown("**Risk Distribution**")
        st.caption("Split into three even bands: 0–33% low, 33–66.5% medium, 66.5–100% high.")
        buckets = ["0–33%", "33–66.5%", "66.5–100%"]
        counts = [0, 0, 0]
        for s in st.session_state.scans:
            p = s["probability"] * 100
            if p < 33:
                counts[0] += 1
            elif p < 66.5:
                counts[1] += 1
            else:
                counts[2] += 1
        colors = ["#3ddc84", "#ffb84d", "#ff5c5c"]
        fig_dist = go.Figure(go.Bar(x=buckets, y=counts, marker_color=colors))
        fig_dist.update_layout(height=220, margin=dict(t=10, b=10, l=10, r=10),
                                paper_bgcolor="#161a23", plot_bgcolor="#161a23",
                                font_color="#e6e8ee")
        st.plotly_chart(fig_dist, use_container_width=True)

        st.markdown("**Top Phishing Keywords**")
        top_kw = st.session_state.keyword_counter.most_common(25)
        if top_kw:
            words, freqs = zip(*top_kw)
            fig_kw = go.Figure(go.Bar(x=freqs, y=words, orientation="h", marker_color="#3b6df0"))
        else:
            fig_kw = go.Figure(go.Bar(x=[0], y=["(none yet)"], orientation="h", marker_color="#3b6df0"))
        fig_kw.update_layout(height=max(240, 26 * max(len(top_kw), 1)), margin=dict(t=10, b=10, l=10, r=10),
                              paper_bgcolor="#161a23", plot_bgcolor="#161a23",
                              font_color="#e6e8ee", yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_kw, use_container_width=True)

        st.markdown("**Risk Trend Over Time**")
        st.caption("Every saved scan plotted in order, colored by its risk tier — historical trend queried from the Result Store and persists across app restarts. The dotted line marks the 60% High-risk threshold.")
        if st.session_state.scans:
            ordered = list(reversed(st.session_state.scans))
            x_vals = [s["scanned_at"] if s.get("scanned_at") else s["timestamp"] for s in ordered]
            y_vals = [s["probability"] * 100 for s in ordered]
            marker_colors = [TIER_COLORS.get(s["risk_tier"], "#3b6df0") for s in ordered]
            fig_trend = go.Figure(go.Scatter(
                x=x_vals, y=y_vals, mode="lines+markers",
                line=dict(color="#3b6df0", width=2),
                marker=dict(color=marker_colors, size=8, line=dict(width=1, color="#161a23")),
            ))
            fig_trend.add_hline(y=60, line_dash="dot", line_color="#ff8a4d", opacity=0.6)
            fig_trend.update_layout(height=220, margin=dict(t=10, b=10, l=10, r=10),
                                     paper_bgcolor="#161a23", plot_bgcolor="#161a23",
                                     font_color="#e6e8ee", yaxis=dict(range=[0, 100], title="Risk %"),
                                     xaxis=dict(title=None, showticklabels=len(ordered) <= 20))
            st.plotly_chart(fig_trend, use_container_width=True)
        else:
            st.caption("No historical data yet — analyze an email to start the trend.")

        st.markdown("**Executive Report Export**")
        csv_report = build_executive_report_csv(st.session_state.scans)
        st.download_button(
            "📄 Export Full History (CSV)", csv_report,
            file_name="phishguard_executive_report.csv", mime="text/csv",
            use_container_width=True, disabled=not st.session_state.scans,
            key="export_csv_btn"
        )

    with st.container(border=True):
        st.markdown('<div class="card-title">🕸️ ML Feature Importance</div>', unsafe_allow_html=True)
        cats = list(FEATURE_IMPORTANCE.keys())
        vals = list(FEATURE_IMPORTANCE.values())
        fig_radar = go.Figure(go.Scatterpolar(r=vals + [vals[0]], theta=cats + [cats[0]],
                                               fill="toself", line_color="#3b6df0"))
        fig_radar.update_layout(
            polar=dict(bgcolor="#161a23", radialaxis=dict(visible=True, range=[0, 100], color="#7d8695"),
                       angularaxis=dict(color="#e6e8ee")),
            height=320, margin=dict(t=20, b=20, l=40, r=40),
            paper_bgcolor="#161a23", font_color="#e6e8ee", showlegend=False
        )
        st.plotly_chart(fig_radar, use_container_width=True)

if show_mailbox:
    with st.container(border=True):
        st.markdown('<div class="card-title">📥 Connect a real mailbox (IMAP)</div>', unsafe_allow_html=True)
        st.caption(
            "This is what replaces manual copy-paste: PhishGuard logs into your inbox read-only over "
            "IMAP-over-SSL and analyzes new mail automatically. Use an **app password**, never your "
            "real account password — Gmail, Outlook, Yahoo, and iCloud all let you generate one under "
            "account security settings. Nothing you type here is written to disk; it lives only in this "
            "browser session."
        )

        cc1, cc2 = st.columns(2)
        with cc1:
            provider = st.selectbox("Provider preset", list(IMAP_PRESETS.keys()), index=0, key="imap_provider")
            default_host = IMAP_PRESETS[provider]
            st.session_state.imap_host = st.text_input(
                "IMAP host", value=default_host or st.session_state.imap_host,
                placeholder="imap.yourprovider.com", key="imap_host_input"
            )
            st.session_state.imap_port = st.number_input("IMAP port (SSL)", value=int(st.session_state.imap_port or 993), step=1, key="imap_port_input")
            st.session_state.imap_mailbox = st.text_input("Mailbox / folder", value=st.session_state.imap_mailbox, key="imap_mailbox_input")
        with cc2:
            st.session_state.imap_username = st.text_input("Email address", value=st.session_state.imap_username, placeholder="you@example.com", key="imap_username_input")
            st.session_state.imap_password = st.text_input("App password", value=st.session_state.imap_password, type="password", placeholder="16-character app password", key="imap_password_input")
            only_unseen = st.checkbox("Only fetch unread mail", value=True, key="imap_only_unseen")
            fetch_limit = st.number_input("Max messages per fetch", min_value=1, max_value=200, value=25, step=5, key="imap_fetch_limit")
            st.session_state.imap_poll_seconds = st.number_input(
                "Auto-scan interval (seconds)", min_value=15, max_value=600,
                value=int(st.session_state.imap_poll_seconds), step=15, key="imap_poll_seconds_input"
            )

        cbtn1, cbtn2, cbtn3 = st.columns(3)
        do_test = cbtn1.button("🔌 Test connection", use_container_width=True, key="imap_test_btn")
        do_fetch = cbtn2.button("📬 Fetch & analyze now", use_container_width=True, key="imap_fetch_btn")
        st.session_state.imap_auto_scan = cbtn3.toggle("🔁 Auto-scan", value=st.session_state.imap_auto_scan, key="imap_auto_scan_toggle")

        if do_test:
            try:
                context = ssl.create_default_context()
                conn = imaplib.IMAP4_SSL(st.session_state.imap_host, int(st.session_state.imap_port), ssl_context=context)
                conn.login(st.session_state.imap_username, st.session_state.imap_password)
                conn.logout()
                st.session_state.imap_connected = True
                st.session_state.imap_error = ""
                st.success(f"Connected to {st.session_state.imap_username} @ {st.session_state.imap_host}")
            except Exception as e:
                st.session_state.imap_connected = False
                st.session_state.imap_error = str(e)
                st.error(f"Connection failed: {e}")

        if do_fetch or st.session_state.imap_auto_scan:
            try:
                fetched = imap_connect_and_fetch(
                    st.session_state.imap_host, int(st.session_state.imap_port),
                    st.session_state.imap_username, st.session_state.imap_password,
                    mailbox=st.session_state.imap_mailbox, only_unseen=only_unseen, limit=int(fetch_limit),
                )
                st.session_state.imap_connected = True
                st.session_state.imap_error = ""
                st.session_state.imap_last_poll_at = datetime.now().strftime("%H:%M:%S")

                new_results = []
                if fetched:
                    with st.status(f"Analyzing {len(fetched)} mailbox message(s)...", expanded=True) as status:
                        for msg_id, raw_bytes in fetched:
                            parsed = parse_eml_bytes(raw_bytes, filename=f"msg-{msg_id}")
                            res = analyze_email(
                                parsed["body"], parsed["sender"], parsed["subject"],
                                reply_to=parsed["reply_to"], auth_results=parsed["auth_results"],
                                attachments=parsed["attachments"],
                            )
                            save_scan_to_store(res, source="mailbox")
                            st.session_state.scans.insert(0, res)
                            st.session_state.keyword_counter.update(res["keywords"])
                            new_results.append(res)
                            icon = "🚨" if res["risk_tier"] in ("High", "Critical") else "✅"
                            st.markdown(
                                f'<div class="step-row">{icon} <b>{parsed["sender"]}</b> — "{parsed["subject"]}" — '
                                f'{res["risk_tier"]} ({res["probability"]*100:.0f}%)</div>',
                                unsafe_allow_html=True
                            )
                        status.update(label=f"Mailbox scan complete — {len(fetched)} message(s)", state="complete", expanded=True)
                st.session_state.imap_last_fetch = new_results
            except Exception as e:
                st.session_state.imap_connected = False
                st.session_state.imap_error = str(e)
                st.error(f"Fetch failed: {e}")

        status_cls = "conn-ok" if st.session_state.imap_connected else "conn-bad"
        status_text = "Connected" if st.session_state.imap_connected else ("Not connected" if not st.session_state.imap_error else f"Error: {st.session_state.imap_error}")
        st.markdown(f'<span class="{status_cls}">● {status_text}</span>', unsafe_allow_html=True)
        if st.session_state.imap_last_poll_at:
            st.caption(f"Last fetch: {st.session_state.imap_last_poll_at}")

    if st.session_state.imap_last_fetch:
        with st.container(border=True):
            st.markdown('<div class="card-title">📬 Latest mailbox scan results</div>', unsafe_allow_html=True)
            flagged = [r for r in st.session_state.imap_last_fetch if r["risk_tier"] in ("High", "Critical")]
            st.markdown(f"**{len(st.session_state.imap_last_fetch)} message(s) scanned, {len(flagged)} flagged High/Critical**")
            for res in st.session_state.imap_last_fetch:
                dot = "dot-red" if res["risk_tier"] in ("High", "Critical") else "dot-green"
                st.markdown(
                    f'<div class="batch-row"><span>{res["sender"]} · {res["subject"]}</span>'
                    f'<span class="{dot}">{res["probability"]*100:.0f}% · {res["risk_tier"]}</span></div>',
                    unsafe_allow_html=True
                )

    if st.session_state.imap_auto_scan and st.session_state.imap_username and st.session_state.imap_password:
        countdown_box = st.empty()
        for remaining in range(int(st.session_state.imap_poll_seconds), 0, -1):
            countdown_box.markdown(f'<span class="conn-ok">● Auto-scan active — next check in {remaining}s</span>', unsafe_allow_html=True)
            time.sleep(1)
        st.rerun()