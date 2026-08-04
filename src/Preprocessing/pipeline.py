
from src.Preprocessing.Extract_links import extract_links
from src.Preprocessing.text_cleaner import strip_html, tokenize, remove_stopwords
from src.Preprocessing.lemmatizer import lemmatize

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

def preprocessing(email: dict) -> dict:

    body_email = email["body"]

    links = extract_links(body_email)

    plain_mail = strip_html(body_email)
    token_init = tokenize(plain_mail)
    token_stop = remove_stopwords(token_init)
    token = lemmatize(token_stop)


    processed_email = {
        "tokens": token,
        "links": links,
        "metadata": {
            "sender": email["sender"],
            "subject": email["subject"]
        }
    }
    return processed_email

if __name__ == "__main__":
    print(preprocessing(sample_email))