import pandas as pd

def load_phishing_keywords(path: str = "data/processed/phishing_keywords.csv") -> set[str]:
    """
    Loads the phishing/urgency keyword list from CSV.
    """
    df = pd.read_csv(path)
    return set(df["keyword"])

PHISHING_KEYWORDS = load_phishing_keywords()

def lexicon_score(tokens: list[str]) -> float:
    """
    Scores a single email's tokens against a predefined set of
    phishing/urgency keywords. Returns a score representing how
    many suspicious keywords appear.
    """
    if not tokens:
        return 0.0
    
    matches = len(list(count for count in tokens if count in PHISHING_KEYWORDS)) 

    score = matches / (len(tokens))

    return score

if __name__ == "__main__":
    example_token = [
        "dear", "user", ",", "detected", "unusual", "activity", "account",
        ".", "click", "verify", "identity", "immediately", "account",
        "suspended", ".",
    ]
    print(lexicon_score(example_token))
