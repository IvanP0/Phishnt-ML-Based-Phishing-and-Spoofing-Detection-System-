import os
import requests
from dotenv import load_dotenv
from src.feature_engineering.tokenizer_utils import extract_domain


load_dotenv()

example_url = "https://youtu.be/Aq5WXmQQooo?si=WMHnHXIWhyzAtdyK"
API_KEY = os.getenv("API_KEY")
BASE_URL = "https://www.virustotal.com/api/v3/domains"


def check_domain_reputation(domain: str) -> float:
    """
    Queries the VirusTotal API for a domain's reputation.
    Returns a score from 0.0 (safe) to 1.0 (highly malicious).
    """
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

if __name__ == "__main__":
    print(check_domain_reputation(example_url))
