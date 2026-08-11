
from src.feature_engineering.LaterUse.data_prep import load_dataset, dataframe_to_email_list
from src.Preprocessing.pipeline import preprocessing
from src.feature_engineering.tokenizer_utils import extract_domain
from src.threat_intelligence.reputation_cache import get_reputation
from src.threat_intelligence.virustotal_client import check_domain_reputation

# Step 1: load and preprocess
df = load_dataset("data/raw/sample_500.csv")
raw_emails = dataframe_to_email_list(df)
preprocessed = [preprocessing(e) for e in raw_emails]

with_links = sum(1 for e in preprocessed if e["links"])
print(f"Emails with at least one link: {with_links} / {len(preprocessed)}")

# Step 2: get reputation scores, gracefully handling bad URLs
reputation_scores = []
for email in preprocessed:
    links = email["links"]
    score = 0.0
    if links:
        domain = extract_domain(links[0])
        if domain:
            score = get_reputation(domain, check_domain_reputation)
    reputation_scores.append(score)

print("Unique reputation values:", set(reputation_scores))
print(f"Non-zero count: {sum(1 for s in reputation_scores if s != 0.0)} / {len(reputation_scores)}")