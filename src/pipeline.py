
from src.ingestion.email_parser import parse_email
from src.Preprocessing.pipeline import preprocessing
from src.feature_engineering.tokenizer_utils import extract_domain
from src.threat_intelligence.reputation_cache import get_reputation
from src.threat_intelligence.virustotal_client import check_domain_reputation
from src.feature_engineering.pipeline import extract_features
import joblib

# load fitted vectorizers once, at startup
tfidf_vectorizer = joblib.load("data/models/tfidf_vectorizer.pkl")
ngram_vectorizer = joblib.load("data/models/ngram_vectorizer.pkl")


def run_pipeline(raw_email_input: dict):
    # Module 1 - Ingestion (not built yet)
    email = parse_email(raw_email_input)

    # Module 2 - Preprocessing
    processed = preprocessing(email)

    # Module 4 - Threat Intelligence
    links = processed["links"]
    if links:
        domain = extract_domain(links[0])
        reputation_score = get_reputation(domain, check_domain_reputation)
    else:
        reputation_score = 0.0

    # Module 3 - Feature Engineering (needs a LIST, so wrap single email)
    composite_vector = extract_features(
        [processed], [reputation_score], tfidf_vectorizer, ngram_vectorizer
    )

    # Module 5 - ML Classification (not built yet)
    # probability = classify(composite_vector)

    # Module 6 - Risk Scoring (not built yet)
    # tier = risk_tier(probability)

    return composite_vector  # eventually: return {"probability": ..., "tier": ...}