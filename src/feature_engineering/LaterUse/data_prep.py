import pandas as pd


def load_dataset(path: str = "data/raw/CEAS_08.csv") -> pd.DataFrame:
    """
    Loads the raw phishing email dataset from CSV.
    """
    df = pd.read_csv(path)
    return df


def load_combined_fraud_legit_dataset(
    fraud_path: str = "data/raw/Nigerian_Fraud.csv",
    legit_path: str = "data/raw/Enron.csv"
) -> pd.DataFrame:
    """
    Combines a fraud-only dataset (Nigerian_Fraud) with a legitimate-only
    dataset (Enron) into one labeled dataframe, since Nigerian_Fraud has
    no legitimate counterpart on its own.
    """
    fraud_df = pd.read_csv(fraud_path)
    fraud_df["label"] = 1

    legit_df = pd.read_csv(legit_path)
    legit_df["label"] = 0

    combined_df = pd.concat([fraud_df, legit_df], ignore_index=True)
    return combined_df


def sample_balanced(df: pd.DataFrame, n_per_class: int = 250, seed: int = 42) -> pd.DataFrame:
    """
    Samples a balanced subset of the dataset (equal phishing/legitimate counts).
    """
    sample = df.groupby("label").sample(n=n_per_class, random_state=seed)
    return sample


def row_to_email_dict(row: pd.Series) -> dict:
    return {
        "sender": row.get("sender", "unknown@example.com"),
        "recipient": row.get("receiver", "unknown@example.com"),
        "timestamp": row.get("date", ""),
        "subject": row["subject"],
        "body": row["body"]
    }

def dataframe_to_email_list(df: pd.DataFrame) -> list[dict]:
    """
    Converts an entire dataframe into a list of email dicts,
    ready to be fed through preprocess_email() one at a time.
    """
    return [row_to_email_dict(row) for _, row in df.iterrows()]


if __name__ == "__main__":
    # --- Check Enron's column structure before combining ---
    enron_check = pd.read_csv("data/raw/Enron.csv")
    print("Enron columns:", enron_check.columns.tolist())
    print(enron_check.head(2))

    # --- Original CEAS-based workflow ---
    df = load_dataset()
    print(df.head())
    print(df["label"].value_counts())

    sample = sample_balanced(df)
    sample.to_csv("data/raw/sample_500.csv", index=False)
    print(f"Saved {len(sample)} sampled emails to data/raw/sample_500.csv")
    print(sample["label"].value_counts())

    # --- New combined Nigerian_Fraud + Enron workflow ---
    combined_df = load_combined_fraud_legit_dataset()
    print("Combined dataset label counts:")
    print(combined_df["label"].value_counts())

    combined_sample = sample_balanced(combined_df, n_per_class=250)
    combined_sample.to_csv("data/raw/sample_fraud_legit_500.csv", index=False)
    print(f"Saved {len(combined_sample)} combined sampled emails")