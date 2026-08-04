


def train_tfidf_vectorizer(token_lists: list[list[str]]) -> tuple:
    """
    TRAINING ONLY. Fits a new TfidfVectorizer on the full dataset.
    Returns (fitted_vectorizer, feature_matrix).
    """

def transform_with_tfidf(vectorizer, token_lists: list[list[str]]):
    """
    PRODUCTION. Transforms new token lists using an already-fitted vectorizer.
    Never fits — only transforms.
    """