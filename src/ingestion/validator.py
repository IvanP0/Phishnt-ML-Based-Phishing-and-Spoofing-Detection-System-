"""
Module 1 - Email Input Module
Validates parsed email dicts before they enter the pipeline.
"""

REQUIRED_FIELDS = ["sender", "recipient", "timestamp", "subject", "body"]


def is_valid_email(email_dict: dict) -> bool:
    """
    Checks that a parsed email dict has all required fields and
    that the body isn't empty (nothing meaningful to analyze otherwise).
    """
    for field in REQUIRED_FIELDS:
        if field not in email_dict:
            return False

    if not email_dict["body"].strip():
        return False

    return True


if __name__ == "__main__":
    from src.ingestion.email_parser import parse_eml_file

    sample_bytes = b"""From: test@example.com
To: victim@example.com
Subject: Test Email
Date: Mon, 1 Jan 2026 10:00:00 +0000

This is a test email body.
"""
    parsed = parse_eml_file(sample_bytes)
    print("Valid:", is_valid_email(parsed))