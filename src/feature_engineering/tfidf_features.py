from sklearn.feature_extraction.text import TfidfVectorizer as tf
import joblib
from src.feature_engineering.tokenizer_utils import identity_tokenizer

def train_tfidf_vectorizer(token_lists: list[list[str]]):
    """
    TRAINING ONLY. Fits a new TfidfVectorizer on the full dataset
    of pre-tokenized emails. Returns (fitted_vectorizer, feature_matrix).
    """
    vectorizer = tf(
        tokenizer=identity_tokenizer,
        preprocessor=identity_tokenizer,
        lowercase=False,
        token_pattern=None,
        max_features=5000
    )
    matrix = vectorizer.fit_transform(token_lists)

    return vectorizer, matrix 


def transform_with_tfidf(vectorizer, token_lists: list[list[str]]):
    """
    PRODUCTION. Transforms new token lists using an already-fitted vectorizer.
    Never fits — only transforms.
    """
    return vectorizer.transform(token_lists)


if __name__ == "__main__":
    token_lists = joblib.load("data/processed/sample_500_token_lists.pkl")

    vectorizer, matrix = train_tfidf_vectorizer(token_lists)
    print(f"Vocabulary size: {len(vectorizer.vocabulary_)}")
    print(f"Feature matrix shape: {matrix.shape}")

    joblib.dump(vectorizer, "data/models/tfidf_vectorizer.pkl")
    joblib.dump(matrix, "data/processed/tfidf_matrix.pkl")
    print("Saved TF-IDF vectorizer and matrix")
