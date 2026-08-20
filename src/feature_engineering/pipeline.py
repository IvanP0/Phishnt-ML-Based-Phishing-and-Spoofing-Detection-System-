import joblib
from scipy.sparse import hstack, csr_matrix
import numpy as np
from src.feature_engineering.tokenizer_utils import identity_tokenizer
from src.feature_engineering.tfidf_features import transform_with_tfidf
from src.feature_engineering.ngram_features import transform_with_ngram
from src.feature_engineering.lexicon_scoring import lexicon_score
from src.feature_engineering.scoring.link_entropy import calculate_link_entropy
from src.feature_engineering.LaterUse.data_prep import load_dataset, dataframe_to_email_list
from src.Preprocessing.pipeline import preprocessing
from src.feature_engineering.tokenizer_utils import extract_domain
from src.feature_engineering.lexicon_scoring import PHISHING_KEYWORDS
def extract_features(preprocessed_emails: list[dict], reputation_scores: list[float],
                      tfidf_vectorizer, ngram_vectorizer):
    """
    Combines TF-IDF, N-gram, lexicon score, link entropy, and reputation
    score into one composite feature matrix — one row per email.
    """
    token_lists = [email["tokens"] for email in preprocessed_emails]

    # TF-IDF and N-gram matrices (already fitted vectorizers, transform only)
    tfidf_matrix = transform_with_tfidf(tfidf_vectorizer, token_lists)
    ngram_matrix = transform_with_ngram(ngram_vectorizer, token_lists)

    # per-email scalar features
    lexicon_scores = [lexicon_score(email["tokens"]) for email in preprocessed_emails]
    entropy_scores = [calculate_link_entropy(email["links"]) for email in preprocessed_emails]

    # combine scalar features into a single column matrix
    scalar_features = np.array([
        lexicon_scores,
        entropy_scores,
        reputation_scores
    ]).T  # transpose so each row = one email, each column = one feature
    scalar_matrix = csr_matrix(scalar_features)

    # horizontally stack everything into one composite feature matrix
    composite_matrix = hstack([tfidf_matrix, ngram_matrix, scalar_matrix])

    return composite_matrix

def explain_email(processed_email: dict, tfidf_vectorizer) -> dict:
    """
    Returns human-readable signals behind this email's classification:
    - matched_keywords: phishing lexicon words found in this email
    - top_terms: highest TF-IDF scoring words present in this email
    """
    tokens = processed_email["tokens"]

    matched_keywords = list(set(tokens) & PHISHING_KEYWORDS)

    tfidf_vector = tfidf_vectorizer.transform([tokens])
    feature_names = tfidf_vectorizer.get_feature_names_out()

    row = tfidf_vector.toarray()[0]
    top_indices = row.argsort()[::-1][:8]
    top_terms = [feature_names[i] for i in top_indices if row[i] > 0]

    return {
        "matched_keywords": matched_keywords,
        "top_terms": top_terms
    }