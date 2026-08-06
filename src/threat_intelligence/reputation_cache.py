import json
import os
from pathlib import Path

CACHE_PATH = "data/processed/reputation_cache.json"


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


def get_cached_or_fetch(domain: str, fetch_function) -> float:
    """
    Checks the cache for a domain's reputation score first.
    If not cached, calls fetch_function(domain) to get a fresh
    score from VirusTotal, then saves it to the cache.
    """
    cache = load_cache()

    if domain in cache:
        return cache[domain]

    score = fetch_function(domain)
    cache[domain] = score
    save_cache(cache)

    return score