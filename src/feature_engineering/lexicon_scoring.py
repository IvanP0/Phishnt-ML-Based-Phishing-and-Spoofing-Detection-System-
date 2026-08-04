PHISHING_KEYWORDS = {
    "urgent",
    "verify",
    "confirm",
    "suspend",
    "suspended",
    "immediately",
    "click",
    "expire",
    "expires",
    "password",
    "account",
    "security",
    "unauthorized",
    "login",
    "update",
}
example_token = [
    "dear",
    "user",
    ",",
    "detected",
    "unusual",
    "activity",
    "account",
    ".",
    "click",
    "verify",
    "identity",
    "immediately",
    "account",
    "suspended",
    ".",
]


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


print(lexicon_score(example_token))
