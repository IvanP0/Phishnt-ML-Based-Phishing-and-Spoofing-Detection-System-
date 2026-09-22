import sqlite3
import json
from datetime import datetime
from src.dashboard.auth import hash_password, verify_password

DB_PATH = "data/processed/phishing_platform.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            sender TEXT, subject TEXT, body TEXT, received_at TEXT,
            links TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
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
            email_id INTEGER, user_id INTEGER, action TEXT, timestamp TEXT
        );
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            created_at TEXT,
            security_question TEXT,
            security_answer_hash TEXT,
            totp_secret TEXT,
            mfa_enabled INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS explanations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_id INTEGER,
            matched_keywords TEXT,
            top_terms TEXT,
            FOREIGN KEY(email_id) REFERENCES emails(id)
        );
        CREATE TABLE IF NOT EXISTS deep_scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email_id INTEGER,
            result_json TEXT,
            created_at TEXT,
            FOREIGN KEY(email_id) REFERENCES emails(id)
        );
        CREATE TABLE IF NOT EXISTS imap_cred (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        host TEXT,
        email TEXT,
        encrypted_password TEXT,
        user_id INTEGER UNIQUE,
        FOREIGN KEY(user_id) REFERENCES users(id)
        );
    """)
    conn.commit()
    conn.close()


def save_imap_creds(user_id, host, email, encrypted_password):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO imap_cred (user_id, host, email, encrypted_password) 
           VALUES (?, ?, ?, ?)
           ON CONFLICT(user_id) DO UPDATE SET host=excluded.host, email=excluded.email, encrypted_password=excluded.encrypted_password""",
        (user_id, host, email, encrypted_password),
    )
    conn.commit()
    conn.close()


def fetch_imap_creds(user_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT user_id, host, email, encrypted_password FROM imap_cred WHERE user_id = ?",
        (user_id,),
    )
    row = cur.fetchone()
    conn.close()
    return (
        {
            "user_id": row[0],
            "host": row[1],
            "email": row[2],
            "encrypted_password": row[3],
        }
        if row
        else None
    )


def save_email(user_id, sender, subject, body, received_at, links) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO emails (user_id, sender, subject, body, received_at, links) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, sender, subject, body, received_at, json.dumps(links)),
    )
    email_id = cur.lastrowid
    conn.commit()
    conn.close()
    return email_id


def save_features(email_id, composite_vector, reputation_score) -> None:
    feature_json = json.dumps(
        {
            "vector": composite_vector.toarray().tolist(),
            "shape": list(composite_vector.shape),
            "reputation_score": reputation_score,
        }
    )
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO features (email_id, feature_json) VALUES (?, ?)",
        (email_id, feature_json),
    )
    conn.commit()
    conn.close()


def save_result(email_id, probability, risk_tier) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO results (email_id, probability, risk_tier) VALUES (?, ?, ?)",
        (email_id, probability, risk_tier),
    )
    conn.commit()
    conn.close()


def log_action(
    action: str, timestamp: str, email_id: int = None, user_id: int = None
) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO action_log (email_id, user_id, action, timestamp) VALUES (?, ?, ?, ?)",
        (email_id, user_id, action, timestamp),
    )
    conn.commit()
    conn.close()


def clear_scan_history() -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.executescript("DELETE FROM results; DELETE FROM features; DELETE FROM emails;")
    conn.commit()
    conn.close()


def email_exists(user_id: int, sender: str, subject: str, body: str) -> int | None:
    """
    Checks if THIS USER has already analyzed an identical email
    (same sender/subject/body). Returns its email_id if found, None otherwise.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM emails WHERE user_id = ? AND sender = ? AND subject = ? AND body = ?",
        (user_id, sender, subject, body),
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
    cur.execute(
        """
        SELECT emails.sender, emails.subject, results.probability, results.risk_tier
        FROM emails
        JOIN results ON emails.id = results.email_id
        WHERE emails.id = ?
    """,
        (email_id,),
    )
    row = cur.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "sender": row[0],
        "subject": row[1],
        "probability": row[2],
        "risk_tier": row[3],
    }


def create_user(username: str, password: str) -> int:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT users.username
            FROM users 
            WHERE users.username = ?
        """,
            (username,),
        )

        row = cur.fetchone()

        if row is not None:
            return None

        hashed = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, hashed),
        )

        user_id = cur.lastrowid

    conn.close()
    return user_id


def authenticate_user(username: str, password: str) -> dict | None:

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT users.id, users.password_hash, users.role
        FROM users
        WHERE users.username = ?
    """,
        (username,),
    )

    row = cur.fetchone()
    conn.close()

    if row is None:
        return None

    user_id, stored_hash, role = row

    if verify_password(password, stored_hash):
        return {"id": user_id, "role": role}
    else:
        return None


def save_explanation(email_id: int, matched_keywords: list, top_terms: list) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO explanations (email_id, matched_keywords, top_terms) VALUES (?, ?, ?)",
        (email_id, json.dumps(matched_keywords), json.dumps(top_terms)),
    )
    conn.commit()
    conn.close()


def get_explanation(email_id: int) -> dict | None:

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT matched_keywords, top_terms FROM explanations WHERE email_id = ?",
        (email_id,),
    )
    row = cur.fetchone()
    conn.close()

    if not row:
        return None

    return {"matched_keywords": json.loads(row[0]), "top_terms": json.loads(row[1])}


def save_deep_scan(email_id: int, result: dict) -> None:

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO deep_scans (email_id, result_json, created_at) VALUES (?, ?, ?)",
        (email_id, json.dumps(result), datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def get_deep_scan(email_id: int, user_id: int) -> dict | None:

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT result_json FROM deep_scans WHERE email_id = ? and user_id = ?",
        (email_id, user_id),
    )
    row = cur.fetchone()
    conn.close()

    if not row:
        return None

    return json.loads(row[0])


def get_email_links(email_id: int, user_id: int) -> list[str]:

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT links FROM emails WHERE id = ? AND user_id = ?", (email_id, user_id)
    )
    row = cur.fetchone()
    conn.close()

    if not row:
        return []

    return json.loads(row[0])


def set_security_question(user_id: int, question: str, answer: str) -> None:

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE users SET security_question = ?, security_answer_hash = ? WHERE id = ?",
        (question, hash_password(answer), user_id),
    )
    conn.commit()
    conn.close()


def verify_security_answer(username: str, answer: str) -> int | None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT security_answer_hash, id FROM users WHERE username = ?", (username,)
    )
    row = cur.fetchone()
    conn.close()

    if not row:
        return None

    hashed, user_id = row
    if verify_password(answer, hashed):
        return user_id

    else:
        return None


def update_password(user_id: int, new_password: str) -> None:

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (hash_password(new_password), user_id),
    )
    conn.commit()
    conn.close()


def get_security_question(username: str) -> str | None:
    """
    Fetches the stored security question for a username, so the
    frontend can display it during a reset attempt.
    """

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT security_question FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    if not row or row[0] is None:
        return None

    return row[0]


def get_all_scans(user_id: int, role: str = "user") -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()

    if role == "admin":
        cur.execute("""
            SELECT emails.id, emails.user_id, users.username, emails.sender, emails.subject,
                   emails.received_at, results.probability, results.risk_tier, emails.links
            FROM emails
            JOIN results ON emails.id = results.email_id
            JOIN users ON emails.user_id = users.id
            ORDER BY emails.id DESC
        """)
        rows = cur.fetchall()
        conn.close()
        return [
            {
                "id": r[0],
                "user_id": r[1],
                "username": r[2],
                "sender": r[3],
                "subject": r[4],
                "received_at": r[5],
                "probability": r[6],
                "risk_tier": r[7],
                "links": json.loads(r[8]) if r[8] else [],
            }
            for r in rows
        ]
    else:
        cur.execute(
            """
            SELECT emails.id, emails.sender, emails.subject, emails.received_at,
                   results.probability, results.risk_tier, emails.links
            FROM emails JOIN results ON emails.id = results.email_id
            WHERE emails.user_id = ?
            ORDER BY emails.id DESC
        """,
            (user_id,),
        )
        rows = cur.fetchall()
        conn.close()
        return [
            {
                "id": r[0],
                "sender": r[1],
                "subject": r[2],
                "received_at": r[3],
                "probability": r[4],
                "risk_tier": r[5],
                "links": json.loads(r[6]) if r[6] else [],
            }
            for r in rows
        ]


def get_scans_for_export(user_id: int) -> dict:

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT user_id, sender, subject, received_at, probability, risk_tier FROM emails INNER JOIN results ON emails.id = results.id WHERE user_id = ?",
        (user_id,),
    )

    rows = cur.fetchall()
    conn.close()

    if not rows:
        return None

    return rows


def set_totp_secret(user_id: int, secret: str) -> None:
    """
    Stores a user's TOTP secret. Called during MFA setup, before
    it's confirmed/enabled.
    """
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("UPDATE users SET totp_secret = ? WHERE id = ?", (secret, user_id))
    conn.commit()
    conn.close()


def enable_mfa(user_id: int) -> None:
    """
    Marks MFA as enabled for a user, after they've successfully
    verified their first code during setup.
    """
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("UPDATE users SET mfa_enabled = ? WHERE id = ?", (1, user_id))

    conn.commit()
    conn.close()


def get_totp_secret(user_id: int) -> str | None:
    """
    Fetches a user's stored TOTP secret, needed to verify codes
    during login.
    """
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT totp_secret FROM users WHERE id = ?", (user_id,))

    rows = cur.fetchone()
    conn.close()

    if not rows:
        return None

    return rows[0]


def is_mfa_enabled(user_id: int) -> bool:
    """
    Checks whether a user has MFA turned on.
    """
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT mfa_enabled FROM users WHERE id = ?", (user_id,))

    row = cur.fetchone()
    conn.close()

    if not row:
        return False
    return bool(row[0])


def check_mfa(username: str) -> dict:
    """
    Checks whether a user has MFA enabled, looked up by username.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()

    if not row:
        return {"mfa_enabled": False}

    return {"mfa_enabled": is_mfa_enabled(row[0])}


def delete_scan(email_id: int, user_id: int) -> bool:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM results WHERE email_id = ?", (email_id,))
    cur.execute("DELETE FROM features WHERE email_id = ?", (email_id,))
    cur.execute("DELETE FROM explanations WHERE email_id = ?", (email_id,))
    cur.execute("DELETE FROM deep_scans WHERE email_id = ?", (email_id,))
    cur.execute("DELETE FROM emails WHERE id = ? AND user_id = ?", (email_id, user_id))
    deleted = cur.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def delete_account(user_id: int) -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT id FROM emails WHERE user_id = ?", (user_id,))
    email_ids = [row[0] for row in cur.fetchall()]

    for email_id in email_ids:
        cur.execute("DELETE FROM results WHERE email_id = ?", (email_id,))
        cur.execute("DELETE FROM features WHERE email_id = ?", (email_id,))
        cur.execute("DELETE FROM explanations WHERE email_id = ?", (email_id,))
        cur.execute("DELETE FROM deep_scans WHERE email_id = ?", (email_id,))

    cur.execute("DELETE FROM emails WHERE user_id = ?", (user_id,))
    cur.execute("DELETE FROM users WHERE id = ?", (user_id,))

    conn.commit()
    conn.close()


def get_audit_log(
    limit: int = 100,
    user_id: int = None,
    action: str = None,
    date_from: str = None,
    date_to: str = None,
    min_score: float = None,
) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()

    query = """
        SELECT action_log.email_id, action_log.action, action_log.timestamp,
               action_log.user_id, users.username,
               results.probability, results.risk_tier
        FROM action_log
        LEFT JOIN users ON action_log.user_id = users.id
        LEFT JOIN results ON action_log.email_id = results.email_id
        WHERE 1=1
    """
    params = []

    if user_id is not None:
        query += " AND action_log.user_id = ?"
        params.append(user_id)
    if action is not None:
        query += " AND action_log.action = ?"
        params.append(action)
    if date_from is not None:
        query += " AND action_log.timestamp >= ?"
        params.append(date_from)
    if date_to is not None:
        query += " AND action_log.timestamp <= ?"
        params.append(date_to)
    if min_score is not None:
        query += " AND results.probability >= ?"
        params.append(min_score)

    query += " ORDER BY action_log.id DESC LIMIT ?"
    params.append(limit)

    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()

    return [
        {
            "email_id": r[0],
            "action": r[1],
            "timestamp": r[2],
            "user_id": r[3],
            "username": r[4],
            "probability": r[5],
            "risk_tier": r[6],
        }
        for r in rows
    ]


def health_check():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT count(*) FROM users")
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    else:
        return {"status": "ok"}


def check_user(user_id: int) -> bool:

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT username FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()

    if not row:
        return False

    else:
        return True
