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
from datetime import datetime
from src.result_store.db import (
    init_db,
    save_email,
    save_features,
    save_result,
    log_action,
    email_exists,
    get_result_by_email_id,
    save_explanation,
)
from src.feature_engineering.pipeline import explain_email

init_db()
# load fitted vectorizers once, at startup (not per-email)
tfidf_vectorizer = joblib.load("data/models/tfidf_vectorizer.pkl")
ngram_vectorizer = joblib.load("data/models/ngram_vectorizer.pkl")


def run_pipeline(user_id: int, raw_bytes: bytes):
    
    email = parse_eml_file(raw_bytes)
    return run_pipeline_on_email(user_id, email, source="upload")


def run_pipeline_on_email(user_id: int, email: dict, source: str = "upload"):
    if not is_valid_email(email):
        return {"error": "Invalid or empty email"}

    used_fallback_time = False
    if not email.get("timestamp"):
        email["timestamp"] = datetime.now().isoformat()
        used_fallback_time = True

    existing_id = email_exists(
        user_id, email["sender"], email["subject"], email["body"]
    )
    if existing_id:
        previous_result = get_result_by_email_id(existing_id)
        previous_result["email_id"] = existing_id
        previous_result["duplicate"] = True
        return previous_result

    # Module 2 - Preprocessing
    processed = preprocessing(email)

    # Save the email now that we have its extracted links

    email_id = save_email(
        user_id,
        email["sender"],
        email["subject"],
        email["body"],
        email["timestamp"],
        processed["links"],
    )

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
    explanation = explain_email(processed, tfidf_vectorizer)
    save_features(email_id, composite_vector, reputation_score)

    # Module 5 - ML Classification
    result = classify_with_confidence(composite_vector)
    probability = float(result["probability"])

    # Module 6 - Risk Scoring (not built yet)
    tier = risk_tier(probability)

    save_result(email_id, probability, tier)
    save_explanation(
        email_id, explanation["matched_keywords"], explanation["top_terms"]
    )

    action_label = f"pipeline_run:{source}"
    if used_fallback_time:
        action_label += ":manual_time"

    log_action(action_label, email["timestamp"], email_id, user_id)

    return {
        "email_id": email_id,
        "sender": email["sender"],
        "subject": email["subject"],
        "reputation_score": reputation_score,
        "composite_vector_shape": composite_vector.shape,
        "probability": probability,
        "risk_tier": tier,
    }


if __name__ == "__main__":
    sample_bytes = b"""..."""
    result = run_pipeline(user_id=1, raw_bytes=sample_bytes)
    print(result)
