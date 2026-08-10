import json
import sqlite3
import joblib
from src.ingestion.email_parser import parse_eml_file
from src.ingestion.validator import is_valid_email
from src.Preprocessing.pipeline import preprocessing
from src.feature_engineering.tokenizer_utils import extract_domain
from src.feature_engineering.pipeline import extract_features
from src.threat_intelligence.reputation_cache import get_reputation
from src.threat_intelligence.virustotal_client import check_domain_reputation

# load fitted vectorizers once, at startup (not per-email)
tfidf_vectorizer = joblib.load("data/models/tfidf_vectorizer.pkl")
ngram_vectorizer = joblib.load("data/models/ngram_vectorizer.pkl")

DB_PATH = "Database/phishing_platform.db"


def run_pipeline(raw_bytes: bytes):
    """
    Runs a single raw email through the full detection pipeline:
    Module 1 (Ingestion) -> Module 2 (Preprocessing) ->
    Module 4 (Threat Intelligence) -> Module 3 (Feature Engineering) ->
    Module 5 (Classification) -> Module 6 (Risk Scoring)

    Every finished module's output is saved to the shared database as it runs,
    linked together by email_id.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Module 1 - Ingestion
    email = parse_eml_file(raw_bytes)
    if not is_valid_email(email):
        conn.close()
        return {"error": "Invalid or empty email"}

    cur.execute(
        "INSERT INTO emails (sender, subject, body, received_at) VALUES (?, ?, ?, ?)",
        (
            email.get("sender"),
            email.get("subject"),
            email.get("body", ""),
            email.get("date", ""),
        ),
    )
    email_id = cur.lastrowid
    conn.commit()

    # Module 2 - Preprocessing
    processed = preprocessing(email)

    # Module 4 - Threat Intelligence
    links = processed["links"]
    if links:
        domain = extract_domain(links[0])
        reputation_score = get_reputation(domain, check_domain_reputation)
    else:
        domain = None
        reputation_score = 0.0

    if domain:
        cur.execute(
            "INSERT OR REPLACE INTO threat_intel_cache (domain, reputation_score, last_checked) VALUES (?, ?, ?)",
            (domain, reputation_score, email.get("date", "")),
        )
        conn.commit()

    # Module 3 - Feature Engineering (extract_features expects lists, wrap single email)
    composite_vector = extract_features(
        [processed], [reputation_score], tfidf_vectorizer, ngram_vectorizer
    )

    # composite_vector is a numpy array - convert to a plain list so it's
    # JSON-serializable before saving it into the features table
    feature_json = json.dumps({
        "vector": composite_vector.tolist(),
        "shape": list(composite_vector.shape),
        "reputation_score": reputation_score,
    })
    cur.execute(
        "INSERT INTO features (email_id, feature_json) VALUES (?, ?)",
        (email_id, feature_json),
    )
    conn.commit()

    # Module 5 - ML Classification (not built yet)
    # probability = classify(composite_vector)

    # Module 6 - Risk Scoring (not built yet)
    # tier = risk_tier(probability)

    # Once Modules 5 & 6 exist, uncomment this to save the final result:
    # cur.execute(
    #     "INSERT INTO results (email_id, probability, risk_tier) VALUES (?, ?, ?)",
    #     (email_id, probability, tier),
    # )
    # conn.commit()

    cur.execute(
        "INSERT INTO action_log (email_id, action, timestamp) VALUES (?, ?, ?)",
        (email_id, "pipeline_run", email.get("date", "")),
    )
    conn.commit()
    conn.close()

    return {
        "email_id": email_id,
        "sender": email["sender"],
        "subject": email["subject"],
        "reputation_score": reputation_score,
        "composite_vector_shape": composite_vector.shape,
        # "probability": probability,
        # "risk_tier": tier,
    }


if __name__ == "__main__":
    sample_bytes = b"""From: security@paypa1-verify.com
To: victim@example.com
Subject: Urgent: Verify your account now
Date: Mon, 1 Jan 2026 10:00:00 +0000

Dear user, we detected unusual activity on your account.
Click http://paypa1-verify-secure.com/login to verify your identity
immediately or your account will be suspended.
"""
    result = run_pipeline(sample_bytes)
    print(result)
