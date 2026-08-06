from src.feature_engineering.tokenizer_utils import extract_domain
from src.threat_intelligence.reputation_cache import get_cached_or_fetch
from src.threat_intelligence.virustotal_client import check_domain_reputation

if __name__ == "__main__":
    example_url = "https://youtu.be/Aq5WXmQQooo?si=WMHnHXIWhyzAtdyK"
    domain = extract_domain(example_url)

    score = get_cached_or_fetch(domain, check_domain_reputation)
    print(f"First call (should hit API): {score}")

    score_again = get_cached_or_fetch(domain, check_domain_reputation)
    print(f"Second call (should hit cache): {score_again}")