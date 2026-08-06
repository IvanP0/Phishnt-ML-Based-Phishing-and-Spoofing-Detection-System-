"""
Module 1 - Email Input Module

Parses raw email files (.eml, plain text, HTML) into the standard
email dict contract expected by Module 2 (Preprocessing).
"""

import email
from email import policy


def parse_eml_file(raw_bytes: bytes) -> dict:
    """
    Parses a .eml file's raw bytes into the standard email dict.
    Falls back to treating the content as plain text if parsing fails.
    """
    try:
        msg = email.message_from_bytes(raw_bytes, policy=policy.default)

        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain" and not body:
                    try:
                        body = part.get_content()
                    except Exception:
                        pass
                elif part.get_content_type() == "text/html" and not body:
                    try:
                        body = part.get_content()
                    except Exception:
                        pass
        else:
            body = msg.get_content()

        return {
            "sender": msg.get("From", "unknown"),
            "recipient": msg.get("To", "unknown"),
            "timestamp": msg.get("Date", ""),
            "subject": msg.get("Subject", "(no subject)"),
            "body": body
        }
    except Exception:
        return parse_plain_text(raw_bytes.decode(errors="ignore"))


def parse_plain_text(text: str) -> dict:
    """
    Fallback for plain text / non-.eml input where no structured
    headers are available.
    """
    return {
        "sender": "unknown",
        "recipient": "unknown",
        "timestamp": "",
        "subject": "(no subject)",
        "body": text
    }


if __name__ == "__main__":
    sample_bytes = b"""From: test@example.com
To: victim@example.com
Subject: Test Email
Date: Mon, 1 Jan 2026 10:00:00 +0000

This is a test email body.
"""
    parsed = parse_eml_file(sample_bytes)
    print(parsed)