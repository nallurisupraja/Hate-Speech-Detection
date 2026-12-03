"""
classifier.py
-------------
Loads the persisted best model + TF-IDF vectorizer once at app startup
and exposes prediction helpers used by the screening route:

- predict(text)             -> (label, confidence_pct)
- predict_distribution(text)-> (label, confidence_pct, {label: pct, ...})

The distribution is what powers the charts on the case detail page.
"""

import json
import os

import joblib
import numpy as np


class Classifier:
    def __init__(self, ml_dir: str):
        self.model = joblib.load(os.path.join(ml_dir, "best_model.pkl"))
        self.vectorizer = joblib.load(os.path.join(ml_dir, "vectorizer.pkl"))
        with open(os.path.join(ml_dir, "metrics.json")) as f:
            self.metrics = json.load(f)
        self.model_name = self.metrics.get("best_model", "unknown_model")
        self.classes = list(self.metrics.get("classes", []))

    def _class_scores(self, text: str):
        """Return (classes_array, probability_array) for every class."""
        vec = self.vectorizer.transform([text])

        if hasattr(self.model, "predict_proba"):
            proba = self.model.predict_proba(vec)[0]
            classes = self.model.classes_
        else:
            # LinearSVC has no predict_proba; approximate a confidence
            # distribution via softmax over the decision-function margins.
            scores = np.atleast_1d(self.model.decision_function(vec)[0])
            classes = self.model.classes_
            if scores.ndim == 0 or len(classes) == 2:
                # binary case: decision_function returns a single margin
                scores = np.array([-scores[0], scores[0]]) if scores.size == 1 else scores
            exp = np.exp(scores - np.max(scores))
            proba = exp / exp.sum()

        return classes, proba

    def predict(self, text: str):
        classes, proba = self._class_scores(text)
        best_idx = int(np.argmax(proba))
        label = classes[best_idx]
        confidence = round(float(proba[best_idx]) * 100, 1)
        return label, confidence

    def predict_distribution(self, text: str):
        classes, proba = self._class_scores(text)
        best_idx = int(np.argmax(proba))
        label = classes[best_idx]
        confidence = round(float(proba[best_idx]) * 100, 1)
        distribution = {cls: round(float(p) * 100, 1) for cls, p in zip(classes, proba)}
        return label, confidence, distribution
