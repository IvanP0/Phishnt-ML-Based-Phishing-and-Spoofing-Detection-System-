
'''BLACKLIST_PATH = (constant, path to a JSON file storing known malicious domains)

def load_blacklist() -> set[str]
    """Loads domains from disk into a set. Returns empty set if file doesn't exist yet."""

def is_blacklisted(domain: str) -> bool
    """Checks if a domain is in the blacklist."""

def add_to_blacklist(domain: str) -> None
    """Adds a new domain to the blacklist and saves it back to disk."""'''