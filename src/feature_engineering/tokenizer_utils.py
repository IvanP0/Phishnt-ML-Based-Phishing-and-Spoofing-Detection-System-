
from urllib.parse import urlparse

def identity_tokenizer(tokens):
    """
    Pass-through function used as both tokenizer and preprocessor,
    since Module 2 has already tokenized/cleaned the text.
    """
    return tokens

def extract_domain(url: str) -> str:

    parsed = urlparse(url)
    domain = parsed.netloc

    return domain