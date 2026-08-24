import json
import os
from src.threat_intelligence.virustotal_client import has_suspicious_unicode
CACHE_PATH = "data/processed/reputation_cache.json"
BLACKLIST_THRESHOLD = 0.85  

def load_cache() -> dict:
    """
    Loads the cached domain reputation scores from disk.
    Returns an empty dict if no cache file exists yet.
    """
    if not os.path.exists(CACHE_PATH):
        return {}
    with open(CACHE_PATH, "r") as f:
        return json.load(f)


def save_cache(cache: dict) -> None:
    """
    Saves the current cache dict back to disk.
    """
    with open(CACHE_PATH, "w") as f:
        json.dump(cache, f, indent=2)


def get_reputation(domain: str, fetch_function) -> float:
    """
    Checks the cache first. If not cached, fetches from VirusTotal
    and caches the result. Domains scoring above BLACKLIST_THRESHOLD
    are effectively treated as blacklisted on all future lookups,
    since they're served instantly from cache without re-querying.
    """
    if has_suspicious_unicode(domain):
        return 1.0
    
    cache = load_cache()

    if domain in cache:
        return cache[domain]

    
    score = fetch_function(domain)
    cache[domain] = score
    save_cache(cache)

    return score


def is_blacklisted(domain: str) -> bool:
    """
    Checks if a domain's cached score exceeds the blacklist threshold.
    Returns False if the domain hasn't been looked up yet.
    """
    cache = load_cache()
    return cache.get(domain, 0.0) >= BLACKLIST_THRESHOLD


