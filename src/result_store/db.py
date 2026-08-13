
import sqlite3
import json
import os

DB_PATH = "data/processed/phishing_platform.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT, subject TEXT, body TEXT, received_at TEXT
        );
        CREATE TABLE IF NOT EXISTS features (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_id INTEGER, feature_json TEXT,
            FOREIGN KEY(email_id) REFERENCES emails(id)
        );
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_id INTEGER, probability REAL, risk_tier TEXT,
            FOREIGN KEY(email_id) REFERENCES emails(id)
        );
        CREATE TABLE IF NOT EXISTS threat_intel_cache (
            domain TEXT PRIMARY KEY, reputation_score REAL, last_checked TEXT
        );
        CREATE TABLE IF NOT EXISTS action_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_id INTEGER, action TEXT, timestamp TEXT
        );
    """)
    conn.commit()
    conn.close()


def save_email(sender, subject, body, received_at) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO emails (sender, subject, body, received_at) VALUES (?, ?, ?, ?)",
        (sender, subject, body, received_at)
    )
    email_id = cur.lastrowid
    conn.commit()
    conn.close()
    return email_id


def save_features(email_id, composite_vector, reputation_score) -> None:
    feature_json = json.dumps({
        "vector": composite_vector.toarray().tolist(),
        "shape": list(composite_vector.shape),
        "reputation_score": reputation_score
    })
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO features (email_id, feature_json) VALUES (?, ?)", (email_id, feature_json))
    conn.commit()
    conn.close()


def save_result(email_id, probability, risk_tier) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO results (email_id, probability, risk_tier) VALUES (?, ?, ?)",
                (email_id, probability, risk_tier))
    conn.commit()
    conn.close()


def log_action(email_id, action, timestamp) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO action_log (email_id, action, timestamp) VALUES (?, ?, ?)",
                (email_id, action, timestamp))
    conn.commit()
    conn.close()


def get_all_scans() -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT emails.id, emails.sender, emails.subject, emails.received_at,
               results.probability, results.risk_tier
        FROM emails JOIN results ON emails.id = results.email_id
        ORDER BY emails.id DESC
    """)
    rows = cur.fetchall()
    conn.close()
    return [{"id": r[0], "sender": r[1], "subject": r[2], "received_at": r[3],
              "probability": r[4], "risk_tier": r[5]} for r in rows]


def clear_scan_history() -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.executescript("DELETE FROM results; DELETE FROM features; DELETE FROM emails;")
    conn.commit()
    conn.close()


def email_exists(sender: str, subject: str, body: str) -> int | None:
    """
    Checks if an email with identical sender/subject/body already
    exists. Returns its email_id if found, None otherwise.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM emails WHERE sender = ? AND subject = ? AND body = ?",
        (sender, subject, body)
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

def get_result_by_email_id(email_id: int) -> dict | None:
    """
    Fetches the sender, subject, probability, and risk tier for
    a previously analyzed email.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT emails.sender, emails.subject, results.probability, results.risk_tier
        FROM emails
        JOIN results ON emails.id = results.email_id
        WHERE emails.id = ?
    """, (email_id,))
    row = cur.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "sender": row[0],
        "subject": row[1],
        "probability": row[2],
        "risk_tier": row[3]
    }