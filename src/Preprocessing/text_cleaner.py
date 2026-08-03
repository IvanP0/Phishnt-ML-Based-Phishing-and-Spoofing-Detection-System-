
from bs4 import BeautifulSoup
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize

sample_email = {
    "sender": "security@paypa1-verify.com",
    "recipient": "victim@example.com",
    "timestamp": "2026-07-31T10:00:00",
    "subject": "Urgent: Verify your account now",
    "body": """
        <html>
            <body>
                <p>Dear user,</p>
                <p>We detected <b>unusual activity</b> on your account.
                Click <a href="http://paypa1-verify-secure.com/login">here</a>
                to verify your identity immediately or your account will be suspended.</p>
            </body>
        </html>
    """
}

def strip_html(raw_body: str) -> str:
    """
    Removes all HTML tags, returning plain visible text only.
    """
    soup = BeautifulSoup(raw_body, "html.parser")
    clean_text = soup.get_text()
    return clean_text


def tokenize(text: str) -> list[str]:
    """
    Splits plain text into individual lowercase word tokens.
    """
    lower_text = text.lower()
    token_list = nltk.word_tokenize(lower_text)
    return token_list



def remove_stopwords(tokens: list[str]) -> list[str]:
    """
    Filters out common English stopwords (the, is, and, etc.)
    """

    stopword_set = set(stopwords.words('english'))

    final_list = [word for word in tokens if word not in stopword_set]
 
    return final_list


plain_text = strip_html(sample_email["body"])
tokens = tokenize(plain_text)
clean_tokens = remove_stopwords(tokens)
print(clean_tokens)