from collections import Counter
from src.Preprocessing.pipeline import preprocessing
from feature_engineering.LaterUse.data_prep import load_dataset, dataframe_to_email_list, row_to_email_dict

def is_valid_word(token: str) -> bool:
    """
    Filters out URLs, numbers, timestamps, and punctuation-heavy junk,
    keeping only genuine alphabetic words of reasonable length.
    """
    return token.isalpha() and len(token) > 2

def find_distinctive_keywords(df, top_n: int = 30, min_count: int = 5):
    """
    Finds words that appear disproportionately more often in phishing
    emails than legitimate ones, using the sample_500 dataset.
    """
    phishing_emails = df[df["label"] == 1]
    legit_emails = df[df["label"] == 0]

    phishing_word_counts = Counter()
    legit_word_counts = Counter()



    # process phishing emails
    for _, row in phishing_emails.iterrows():
        email = row_to_email_dict(row)
        tokens = preprocessing(email)["tokens"]
        clean_tokens = [t for t in tokens if is_valid_word(t)]
        phishing_word_counts.update(clean_tokens)

    for _, row in legit_emails.iterrows():
        email = row_to_email_dict(row)
        tokens = preprocessing(email)["tokens"]
        clean_tokens = [t for t in tokens if is_valid_word(t)]
        legit_word_counts.update(clean_tokens)

    # calculate the ratio of phishing frequency to legit frequency
    distinctive_words = {}

    for word, phish_count in phishing_word_counts.items():
        if phish_count < min_count:
            continue  # skip words that barely appear at all
        legit_count = legit_word_counts.get(word, 0) + 1
        ratio = phish_count / legit_count
        distinctive_words[word] = ratio

    # sort by ratio, descending
    sorted_words = sorted(distinctive_words.items(), key=lambda x: x[1], reverse=True)
    return sorted_words[:top_n]

if __name__ == "__main__":
    df = load_dataset("data/raw/sample_fraud_legit_500.csv")
    top_words = find_distinctive_keywords(df)
    for word, ratio in top_words:
        print(f"{word}: {ratio:.2f}")