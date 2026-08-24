import os
import requests
from dotenv import load_dotenv
from src.feature_engineering.tokenizer_utils import extract_domain


load_dotenv()

example_url = "https://youtu.be/Aq5WXmQQooo?si=WMHnHXIWhyzAtdyK"
API_KEY = os.getenv("API_KEY")
BASE_URL = "https://www.virustotal.com/api/v3/domains"


def check_domain_reputation(domain: str) -> float:

    header = {"x-apikey": API_KEY}
    report = requests.get(f"{BASE_URL}/{domain}", headers=header)
    if report.status_code != 200:
        return 0.0

    data = report.json()
    stats = data["data"]["attributes"]["last_analysis_stats"]
    total_vend = sum(stats.values())
    if total_vend == 0:
        return 0.0

    malicious_count = stats["malicious"] + stats["suspicious"]
    return malicious_count / total_vend



def has_suspicious_unicode(domain: str) -> bool:
    """
    Flags domains containing non-ASCII characters or Punycode encoding
    (xn--), a common indicator of homograph/IDN spoofing attacks used
    to visually impersonate legitimate brands.
    """
    if domain.startswith("xn--"):
        return True
    try:
        domain.encode("ascii")
        return False
    except UnicodeEncodeError:
        return True

