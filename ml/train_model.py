"""
train_model.py
---------------
Trains several classical ML models on TF-IDF features of the synthetic
transcript dataset, evaluates each on a held-out split, and persists the
best-performing model + vectorizer + metrics report for the Flask app
to load at request time.
"""

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

HERE = Path(__file__).parent
DATA_PATH = HERE / "dataset.csv"
MODEL_PATH = HERE / "best_model.pkl"
VECTORIZER_PATH = HERE / "vectorizer.pkl"
METRICS_PATH = HERE / "metrics.json"

CANDIDATES = {
    "logistic_regression": LogisticRegression(max_iter=1000, class_weight="balanced"),
    "linear_svm": LinearSVC(class_weight="balanced"),
    "multinomial_nb": MultinomialNB(),
    "random_forest": RandomForestClassifier(n_estimators=200, random_state=42),
}


def main():
    df = pd.read_csv(DATA_PATH)
    X_train, X_test, y_train, y_test = train_test_split(
        df["text"], df["label"], test_size=0.2, random_state=42, stratify=df["label"]
    )

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    results = {}
    fitted_models = {}

    for name, model in CANDIDATES.items():
        model.fit(X_train_vec, y_train)
        preds = model.predict(X_test_vec)
        acc = accuracy_score(y_test, preds)
        f1 = f1_score(y_test, preds, average="macro")
        report = classification_report(y_test, preds, output_dict=True)

        results[name] = {"accuracy": acc, "macro_f1": f1, "report": report}
        fitted_models[name] = model
        print(f"{name:22s} accuracy={acc:.4f}  macro_f1={f1:.4f}")

    best_name = max(results, key=lambda n: results[n]["macro_f1"])
    best_model = fitted_models[best_name]
    print(f"\nBest model: {best_name} (macro_f1={results[best_name]['macro_f1']:.4f})")

    joblib.dump(best_model, MODEL_PATH)
    joblib.dump(vectorizer, VECTORIZER_PATH)

    metrics_out = {
        "best_model": best_name,
        "all_results": {
            name: {"accuracy": r["accuracy"], "macro_f1": r["macro_f1"]}
            for name, r in results.items()
        },
        "best_model_report": results[best_name]["report"],
        "classes": sorted(df["label"].unique().tolist()),
        "n_train": len(X_train),
        "n_test": len(X_test),
    }
    METRICS_PATH.write_text(json.dumps(metrics_out, indent=2))
    print(f"\nSaved model -> {MODEL_PATH}")
    print(f"Saved vectorizer -> {VECTORIZER_PATH}")
    print(f"Saved metrics -> {METRICS_PATH}")


if __name__ == "__main__":
    main()
