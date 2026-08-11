import joblib
from src.feature_engineering.LaterUse.data_prep import load_dataset, dataframe_to_email_list
from src.Preprocessing.pipeline import preprocessing
from src.feature_engineering.pipeline import extract_features
from src.feature_engineering.tokenizer_utils import extract_domain
from src.threat_intelligence.reputation_cache import get_reputation
from src.threat_intelligence.virustotal_client import check_domain_reputation
from sklearn.model_selection import train_test_split as tt
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, roc_auc_score


def prepare_training_data():
    """
    Loads sample_500.csv, runs every email through preprocessing +
    feature extraction, and returns (X, y) ready for model training.
    """
    df = load_dataset("data/raw/sample_500.csv")
    y = df["label"].values

    raw_emails = dataframe_to_email_list(df)
    preprocessed_emails = [preprocessing(email) for email in raw_emails]

    reputation_scores = []
    for email in preprocessed_emails:
        links = email["links"]
        score = 0.0
        if links:
            domain = extract_domain(links[0])
            if domain:
                score = get_reputation(domain, check_domain_reputation)
        reputation_scores.append(score)

    tfidf_vectorizer = joblib.load("data/models/tfidf_vectorizer.pkl")
    ngram_vectorizer = joblib.load("data/models/ngram_vectorizer.pkl")

    X = extract_features(preprocessed_emails, reputation_scores, tfidf_vectorizer, ngram_vectorizer)

    return X, y


def train_models(X, y):
    """
    Splits data into train/test sets, trains all three classifiers,
    and returns them along with the test set for evaluation.
    """
    X_train, X_test, y_train, y_test = tt(X, y, test_size=0.2, random_state=42, stratify=y)

#_____________________________

    #Logistic Regression Model

    lr_model = LogisticRegression(
        max_iter=1000, 
        )
    lr_model.fit(X_train, y_train) 

#____________________________

    #Naive-Bayers model

    mnb_model = MultinomialNB()
    mnb_model.fit(X_train, y_train)
#_____________________________

    #Random Forest model
    rf_model = RandomForestClassifier(
        n_estimators= 100,
        random_state= 42,
    )
    rf_model.fit(X_train, y_train)
#_____________________________

    return lr_model, mnb_model, rf_model, X_test, y_test

def save_models(lr_model, mnb_model, rf_model):
    joblib.dump(lr_model, "data/models/lr_model.pkl")
    joblib.dump(mnb_model, "data/models/mnb_model.pkl")
    joblib.dump(rf_model, "data/models/rf_model.pkl")


def evaluate_model(model, X_test, y_test, model_name: str):
    """
    Evaluates a trained model on the test set, printing classification
    metrics and ROC-AUC score.
    """
    #used modules: sklearn.metrics --> classification_report, roc_auc_score

    predict_model = model.predict(X_test)
    prob = model.predict_proba(X_test)[:, 1]

    print(f"\n=== {model_name} ===")
    print(classification_report(y_test, predict_model))
    print(f"ROC-AUC: {roc_auc_score(y_test, prob):.3f}")



if __name__ == "__main__":
    X, y = prepare_training_data()
    print(f"X shape: {X.shape}")
    print(f"y shape: {y.shape}")

    lr, mnb, rf, X_test, y_test = train_models(X, y)

    evaluate_model(lr, X_test, y_test, "Logistic Regression")
    evaluate_model(mnb, X_test, y_test, "Naive Bayes")
    evaluate_model(rf, X_test, y_test, "Random Forest")

    save_models(lr, mnb, rf)
    print("\nModels saved to data/models/")