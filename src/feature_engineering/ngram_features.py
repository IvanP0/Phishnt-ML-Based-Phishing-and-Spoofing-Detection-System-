from sklearn.feature_extraction.text import TfidfVectorizer as tf
import joblib
from src.feature_engineering.tokenizer_utils import identity_tokenizer


def build_ngram_features(token_lists: list[list[str]], n: int = 2):
    """
    Similar to TF-IDF, but configured for N-gram ranges (e.g. bigrams).
    """
    vectorizer = tf(
        tokenizer=identity_tokenizer,
        preprocessor=identity_tokenizer,
        lowercase=False,
        token_pattern=None,
        max_features=5000,
        ngram_range=(1,2)
    )
    matrix = vectorizer.fit_transform(token_lists)

    return vectorizer, matrix

def transform_with_ngram(vectorizer, token_lists: list[list[str]]):
    """
    PRODUCTION. Transforms new token lists using an already-fitted
    N-gram vectorizer. Never fits — only transforms.
    """
    return vectorizer.transform(token_lists)

if __name__ == "__main__":
    token_lists = joblib.load("data/processed/sample_500_token_lists.pkl")

    vectorizer, matrix = build_ngram_features(token_lists)
    print(f"Vocabulary size: {len(vectorizer.vocabulary_)}")
    print(f"Feature matrix shape: {matrix.shape}")

    joblib.dump(vectorizer, "data/models/ngram_vectorizer.pkl")
    joblib.dump(matrix, "data/processed/ngram_matrix.pkl")
    print("Saved N-gram vectorizer and matrix")