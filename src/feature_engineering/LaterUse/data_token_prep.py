# could live in data_prep.py, or a new small script
from src.Preprocessing.pipeline import preprocessing
from src.feature_engineering.LaterUse.data_prep import load_dataset, dataframe_to_email_list
import joblib

def build_token_lists(df) -> list[list[str]]:
    """
    Runs every email in the dataframe through Module 2's preprocessing
    pipeline, returning just the token lists (needed for TF-IDF training).
    """
    emails = dataframe_to_email_list(df)
    token_lists = [preprocessing(email)["tokens"] for email in emails]
    return token_lists


if __name__ == "__main__":
    df = load_dataset("data/raw/sample_500.csv")
    token_lists = build_token_lists(df)

    print(f"Processed {len(token_lists)} emails")
    print(f"Example token list: {token_lists[0]}")

    joblib.dump(token_lists, "data/processed/sample_500_token_lists.pkl")
    print("Saved token lists to data/processed/sample_500_token_lists.pkl")