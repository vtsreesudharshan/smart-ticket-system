"""
Trains two text classifiers on data/tickets_dataset.csv:
  1) category model  (5 classes)
  2) priority model  (3 classes)

Each model is a scikit-learn Pipeline = TF-IDF vectoriser + classifier.
Logistic Regression and Multinomial Naive Bayes are compared with 5-fold cross-validation,
the best one is refit on the training split, evaluated on a held-out test split and saved
with joblib to models/ticket_model.joblib.

Run:  python ml/train_model.py
"""
from pathlib import Path
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "tickets_dataset.csv"
MODEL_PATH = ROOT / "models" / "ticket_model.joblib"


def build(clf):
    return Pipeline([
        ("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2),
                                  sublinear_tf=True, min_df=2)),
        ("clf", clf),
    ])


CANDIDATES = {
    "LogisticRegression": lambda: build(LogisticRegression(max_iter=1000, C=5.0)),
    "MultinomialNB": lambda: build(MultinomialNB(alpha=0.3)),
}


def train_target(df, target):
    X_train, X_test, y_train, y_test = train_test_split(
        df["text"], df[target], test_size=0.2, random_state=42, stratify=df[target])

    print(f"\n=== Target: {target} ===")
    scores = {}
    for name, make in CANDIDATES.items():
        cv = cross_val_score(make(), X_train, y_train, cv=5, scoring="f1_macro")
        scores[name] = cv.mean()
        print(f"{name:20s} 5-fold macro-F1 = {cv.mean():.3f} (+/- {cv.std():.3f})")

    best = max(scores, key=scores.get)
    model = CANDIDATES[best]()
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    print(f"Selected: {best}")
    print(f"Test accuracy = {accuracy_score(y_test, pred):.3f} | "
          f"macro-F1 = {f1_score(y_test, pred, average='macro'):.3f}")
    print(classification_report(y_test, pred, zero_division=0))
    return model, best


def main():
    df = pd.read_csv(DATA).dropna()
    df["text"] = df["text"].astype(str)
    cat_model, cat_name = train_target(df, "category")
    pri_model, pri_name = train_target(df, "priority")

    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump({"category": cat_model, "priority": pri_model,
                 "meta": {"category_algo": cat_name, "priority_algo": pri_name}}, MODEL_PATH)
    print(f"\nSaved model bundle -> {MODEL_PATH}")


if __name__ == "__main__":
    main()
