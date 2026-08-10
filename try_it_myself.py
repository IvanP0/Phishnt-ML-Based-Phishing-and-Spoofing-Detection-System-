import sqlite3

conn = sqlite3.connect("Database/phishing_platform.db")
cur = conn.cursor()

cur.execute(
    "INSERT INTO emails (sender, subject, body, received_at) VALUES (?, ?, ?, ?)",
    ("boss@company.com", "Urgent: verify your account", "Click this link now...", "2026-08-10"),
)
email_id = cur.lastrowid

cur.execute(
    "INSERT INTO results (email_id, probability, risk_tier) VALUES (?, ?, ?)",
    (email_id, 0.91, "Critical"),
)

conn.commit()
print(f"Added email #{email_id} with a Critical risk score.")

conn.close()