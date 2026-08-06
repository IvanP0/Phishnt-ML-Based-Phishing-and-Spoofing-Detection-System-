import joblib
from src.feature_engineering.pipeline import extract_features
from src.feature_engineering.LaterUse.data_prep import load_dataset, dataframe_to_email_list
from src.Preprocessing.pipeline import preprocessing

if __name__ == "__main__":
    df = load_dataset("data/raw/sample_500.csv")
    raw_emails = dataframe_to_email_list(df)
    preprocessed_emails = [preprocessing(email) for email in raw_emails]

    tfidf_vectorizer = joblib.load("data/models/tfidf_vectorizer.pkl")
    ngram_vectorizer = joblib.load("data/models/ngram_vectorizer.pkl")

    reputation_scores = [0.0] * len(preprocessed_emails)

    composite_matrix = extract_features(
        preprocessed_emails, reputation_scores, tfidf_vectorizer, ngram_vectorizer
    )

    print(f"Composite feature matrix shape: {composite_matrix.shape}")