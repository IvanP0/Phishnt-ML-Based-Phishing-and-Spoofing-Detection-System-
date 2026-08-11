
import joblib

def load_models():
    lr = joblib.load("data/models/lr_model.pkl")
    mnb = joblib.load("data/models/mnb_model.pkl")
    rf = joblib.load("data/models/rf_model.pkl")
    return lr, mnb, rf

def classify(composite_vector) -> float:
    """
    Runs the composite feature vector through all three models and
    returns an ensemble-averaged probability (P ∈ [0.0, 1.0]).
    """
    lr, mnb, rf = load_models()

    lr_prob = lr.predict_proba(composite_vector)[:, 1][0]
    mnb_prob = mnb.predict_proba(composite_vector)[:, 1][0]
    rf_prob = rf.predict_proba(composite_vector)[:, 1][0]

    ensemble_prob = (lr_prob + mnb_prob + rf_prob) / 3
    return ensemble_prob

def classify_with_confidence(composite_vector) -> dict:
    probability = classify(composite_vector)
    is_low_confidence = 0.4 <= probability <= 0.6

    return {
        "probability": probability,
        "low_confidence": is_low_confidence
    }