import joblib
from src.ingestion.email_parser import parse_eml_file
from src.ingestion.validator import is_valid_email
from src.Preprocessing.pipeline import preprocessing
from src.feature_engineering.tokenizer_utils import extract_domain
from src.feature_engineering.pipeline import extract_features
from src.threat_intelligence.reputation_cache import get_reputation
from src.threat_intelligence.virustotal_client import check_domain_reputation
from src.classification.predict import classify_with_confidence
from src.risk_scoring.tier_mapper import risk_tier

# load fitted vectorizers once, at startup (not per-email)
tfidf_vectorizer = joblib.load("data/models/tfidf_vectorizer.pkl")
ngram_vectorizer = joblib.load("data/models/ngram_vectorizer.pkl")


def run_pipeline(raw_bytes: bytes):
    """
    Runs a single raw email through the full detection pipeline:
    Module 1 (Ingestion) -> Module 2 (Preprocessing) ->
    Module 4 (Threat Intelligence) -> Module 3 (Feature Engineering) ->
    Module 5 (Classification) -> Module 6 (Risk Scoring)
    """
    # Module 1 - Ingestion
    email = parse_eml_file(raw_bytes)
    if not is_valid_email(email):
        return {"error": "Invalid or empty email"}

    # Module 2 - Preprocessing
    processed = preprocessing(email)

    # Module 4 - Threat Intelligence
    links = processed["links"]
    if links:
        domain = extract_domain(links[0])
        reputation_score = get_reputation(domain, check_domain_reputation)
    else:
        reputation_score = 0.0

    # Module 3 - Feature Engineering (extract_features expects lists, wrap single email)
    composite_vector = extract_features(
        [processed], [reputation_score], tfidf_vectorizer, ngram_vectorizer
    )


    # Module 5 - ML Classification
    result = classify_with_confidence(composite_vector)
    probability = float(result["probability"])

    # Module 6 - Risk Scoring (not built yet)
    tier = risk_tier(probability)

    return {
        "sender": email["sender"],
        "subject": email["subject"],
        "reputation_score": reputation_score,
        "composite_vector_shape": composite_vector.shape,
        "probability": probability,
        "risk_tier": tier,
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