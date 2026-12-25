"""Synthetic examples only. Merchant groups never cross the evaluation split."""
from functools import lru_cache

# Each merchant is made up. The text variants deliberately share generic category words.
GROUPS = {
    "food": (["Amber Spoon", "Cedar Plate", "Maple Kitchen", "Lotus Bowl", "Orchid Cafe"], ["lunch meal", "dinner restaurant", "coffee snack"]),
    "transport": (["Atlas Ride", "Pine Transit", "Silver Wheels", "Nova Cab", "Metro Finch"], ["taxi ride", "bus ticket", "train fare"]),
    "shopping": (["Coral Market", "Indigo Store", "Juniper Goods", "Lime Bazaar", "Velvet Shop"], ["clothes purchase", "retail shopping", "shoes order"]),
    "bills": (["Blue Utility", "Aster Energy", "Cloud Fiber", "River Power", "Quartz Connect"], ["electricity bill", "internet payment", "water utility"]),
    "entertainment": (["Moon Stage", "Pixel Hall", "Comet Screen", "Star Arcade", "Amber Cinema"], ["movie ticket", "concert event", "game subscription"]),
    "salary": (["Harbor Labs", "Orbit Works", "Acorn Systems", "Fable Tech", "Peak Studio"], ["monthly salary", "payroll credit", "wages deposit"]),
    "other": (["Meadow Desk", "Birch Service", "Dawn Office", "Fern House", "Moss Group"], ["miscellaneous fee", "general adjustment", "unknown transfer"]),
}
RULES = {
    "salary": ("salary", "payroll", "wages"),
    "food": ("lunch", "meal", "dinner", "restaurant", "coffee", "snack", "cafe"),
    "transport": ("taxi", "ride", "bus", "train", "fare", "transit"),
    "shopping": ("clothes", "retail", "shopping", "shoes", "order", "purchase"),
    "bills": ("electricity", "internet", "water", "utility", "bill"),
    "entertainment": ("movie", "concert", "game", "cinema", "arcade"),
}

def keyword(merchant, description):
    import re
    words = set(re.findall(r"\w+", f"{merchant} {description}".lower()))
    scores = {label: len(words.intersection(keys)) for label, keys in RULES.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else "other"

def dataset():
    train, test = [], []
    for label, (merchants, descriptions) in GROUPS.items():
        for idx, merchant in enumerate(merchants):
            target = train if idx < 3 else test
            target.extend((merchant, desc, label) for desc in descriptions)
    return train, test

@lru_cache(maxsize=1)
def trained_model():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    train, _ = dataset()
    model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)),
                          LogisticRegression(max_iter=1000, random_state=42))
    model.fit([f"{m} {d}" for m, d, _ in train], [label for _, _, label in train])
    return model

def predict(merchant, description):
    return str(trained_model().predict([f"{merchant} {description}"])[0])

@lru_cache(maxsize=1)
def evaluate():
    from sklearn.metrics import accuracy_score, f1_score
    train, test = dataset()
    assert not ({m for m, _, _ in train} & {m for m, _, _ in test})
    labels = [label for _, _, label in test]
    predictions = {
        "Keyword rules": [keyword(m, d) for m, d, _ in test],
        "TF-IDF + Logistic Regression": [predict(m, d) for m, d, _ in test],
    }
    return {
        "train_rows": len(train), "test_rows": len(test),
        "train_merchants": len({m for m, _, _ in train}),
        "test_merchants": len({m for m, _, _ in test}),
        "scores": [{"method": method,
                    "accuracy": accuracy_score(labels, values),
                    "macro_f1": f1_score(labels, values, average="macro", zero_division=0)}
                   for method, values in predictions.items()],
    }
