

def risk_tier(score: float) -> str:
    """
    Maps a classification probability (P ∈ [0.0, 1.0]) to an
    operational risk tier.
    """
    if score < 0.30:
        return "Low"
    elif score < 0.60:
        return "Medium"
    elif score < 0.85:
        return "High"
    else:
        return "Critical"


if __name__ == "__main__":
    test_scores = [0.05, 0.45, 0.70, 0.95]
    for s in test_scores:
        print(f"{s} -> {risk_tier(s)}")