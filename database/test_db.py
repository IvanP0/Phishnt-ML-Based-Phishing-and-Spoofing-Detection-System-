import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "phishing_platform.db")

def run_test():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO emails (sender, subject, body, received_at) VALUES (?, ?, ?, ?)",
        ("test@example.com", "Test Subject", "This is a test email body", "2026-08-09"),
    )
    email_id = cur.lastrowid

    cur.execute(
        "INSERT INTO results (email_id, probability, risk_tier) VALUES (?, ?, ?)",
        (email_id, 0.78, "High"),
    )

    conn.commit()

    cur.execute(
        """
        SELECT emails.subject, results.probability, results.risk_tier
        FROM emails
        JOIN results ON emails.id = results.email_id
        """
    )
    print(cur.fetchall())

    conn.close()

if __name__ == "__main__":
    run_test()
    