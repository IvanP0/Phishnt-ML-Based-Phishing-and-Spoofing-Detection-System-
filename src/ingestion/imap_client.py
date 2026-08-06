import imaplib
import os
from dotenv import load_dotenv
from src.ingestion.email_parser import parse_eml_file

load_dotenv()


def connect_to_mailbox(host: str, username: str, password: str, folder: str = "INBOX"):
    """
    Connects to an IMAP mailbox over SSL and selects the given folder.
    """
    mail = imaplib.IMAP4_SSL(host)
    mail.login(username, password)
    mail.select(folder)
    return mail


def fetch_unread_emails(mail) -> list[dict]:
    """
    Fetches all unread emails from the connected mailbox,
    parsing each into the standard email dict contract via
    Module 1's own parse_eml_file().
    """
    status, data = mail.search(None, "UNSEEN")
    email_ids = data[0].split()

    emails = []
    for eid in email_ids:
        status, msg_data = mail.fetch(eid, "(RFC822)")
        raw_bytes = msg_data[0][1]
        parsed = parse_eml_file(raw_bytes)
        emails.append(parsed)

    return emails


if __name__ == "__main__":
    host = os.getenv("TEST_EMAIL_HOST")
    username = os.getenv("TEST_EMAIL_USER")
    password = os.getenv("TEST_EMAIL_APP_PASSWORD")

    mail = connect_to_mailbox(host, username, password)
    emails = fetch_unread_emails(mail)
    mail.logout()

    print(f"Fetched {len(emails)} unread emails")
    for e in emails[:3]:
        print(e)