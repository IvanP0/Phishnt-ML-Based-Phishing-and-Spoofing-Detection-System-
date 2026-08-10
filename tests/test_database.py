"""
Tests for the Result Store database (Module 7).

HOW TO RUN THESE TESTS:
    python -m pytest tests/test_database.py -v

Each test builds a completely fresh, temporary database (not your real
phishing_platform.db), so running these tests never touches or deletes your
real data.
"""
import sqlite3
import os
import pytest

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "Database", "schema.sql")


@pytest.fixture
def db_connection():
    """
    Creates a fresh, empty, in-memory database for each test, built from the
    real schema.sql. Runs before every test function below, and is
    automatically thrown away after each one finishes.
    """
    conn = sqlite3.connect(":memory:")
    with open(SCHEMA_PATH, "r") as f:
        conn.executescript(f.read())
    yield conn
    conn.close()


# ---------------------------------------------------------------------------
# EXISTING TESTS
# ---------------------------------------------------------------------------

def test_all_tables_exist(db_connection):
    """Confirms the schema actually created all 5 expected tables."""
    cur = db_connection.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cur.fetchall()}
    expected = {"emails", "features", "results", "threat_intel_cache", "action_log"}
    assert expected.issubset(tables)


def test_insert_and_retrieve_email(db_connection):
    """Confirms a basic insert into emails works and comes back correctly."""
    cur = db_connection.cursor()
    cur.execute(
        "INSERT INTO emails (sender, subject, body, received_at) VALUES (?, ?, ?, ?)",
        ("test@example.com", "Test Subject", "Test body", "2026-08-10"),
    )
    db_connection.commit()

    cur.execute("SELECT sender, subject FROM emails WHERE sender = ?", ("test@example.com",))
    row = cur.fetchone()
    assert row is not None
    assert row[0] == "test@example.com"
    assert row[1] == "Test Subject"


def test_email_links_to_results(db_connection):
    """Confirms the email_id foreign key actually joins emails -> results."""
    cur = db_connection.cursor()
    cur.execute(
        "INSERT INTO emails (sender, subject, body, received_at) VALUES (?, ?, ?, ?)",
        ("phish@bad.com", "Urgent!", "Click here", "2026-08-10"),
    )
    email_id = cur.lastrowid

    cur.execute(
        "INSERT INTO results (email_id, probability, risk_tier) VALUES (?, ?, ?)",
        (email_id, 0.91, "Critical"),
    )
    db_connection.commit()

    cur.execute(
        """
        SELECT emails.subject, results.risk_tier
        FROM emails JOIN results ON emails.id = results.email_id
        WHERE emails.id = ?
        """,
        (email_id,),
    )
    row = cur.fetchone()
    assert row == ("Urgent!", "Critical")


def test_threat_intel_cache_upsert(db_connection):
    """Confirms INSERT OR REPLACE correctly updates an existing cached domain."""
    cur = db_connection.cursor()
    cur.execute(
        "INSERT INTO threat_intel_cache (domain, reputation_score, last_checked) VALUES (?, ?, ?)",
        ("bad-site.example", 0.5, "2026-08-01"),
    )
    cur.execute(
        "INSERT OR REPLACE INTO threat_intel_cache (domain, reputation_score, last_checked) VALUES (?, ?, ?)",
        ("bad-site.example", 0.95, "2026-08-10"),
    )
    db_connection.commit()

    cur.execute("SELECT reputation_score FROM threat_intel_cache WHERE domain = ?", ("bad-site.example",))
    rows = cur.fetchall()
    assert len(rows) == 1
    assert rows[0][0] == 0.95


def test_action_log_records_entry(db_connection):
    """Confirms an action can be logged and linked to an email."""
    cur = db_connection.cursor()
    cur.execute(
        "INSERT INTO emails (sender, subject, body, received_at) VALUES (?, ?, ?, ?)",
        ("someone@example.com", "Subject", "Body", "2026-08-10"),
    )
    email_id = cur.lastrowid

    cur.execute(
        "INSERT INTO action_log (email_id, action, timestamp) VALUES (?, ?, ?)",
        (email_id, "classified", "2026-08-10T10:00:00"),
    )
    db_connection.commit()

    cur.execute("SELECT action FROM action_log WHERE email_id = ?", (email_id,))
    row = cur.fetchone()
    assert row[0] == "classified"


# ---------------------------------------------------------------------------
# TEMPLATE FOR WRITING A NEW TEST
# Copy this pattern whenever you think of something new to check.
# ---------------------------------------------------------------------------

def test_your_new_test_name_here(db_connection):
    """
    1. Describe in one line what this test is checking.
    2. Use db_connection.cursor() to insert/query data, exactly like above.
    3. End with an `assert` statement that is True only if it's working correctly.
    """
    cur = db_connection.cursor()
    # --- your insert/query code goes here ---
    assert True  # replace this with a real assertion