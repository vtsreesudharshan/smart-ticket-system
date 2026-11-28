"""Loads the trained model once and exposes classify(title, description)."""
import re
from pathlib import Path
import joblib

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "ticket_model.joblib"
_bundle = None

# Safety net: phrases that signal a real emergency are always escalated to High, even if the
# statistical model is unsure (it only learns from the vocabulary in the training data).
CRITICAL_RE = re.compile(
    r"\b(outage|system is down|is down|are down|down for everyone|production|data loss|"
    r"lost data|losing data|hacked|breach|unauthori[sz]ed|fraud|urgent|asap|critical|"
    r"emergency|immediately)\b", re.I)


def _load():
    global _bundle
    if _bundle is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                "Model not found. Run `python ml/train_model.py` first.")
        _bundle = joblib.load(MODEL_PATH)
    return _bundle


def classify(title: str, description: str) -> dict:
    """Return predicted category/priority plus the model's confidence for each."""
    bundle = _load()
    text = f"{title}. {description}"
    result = {}
    for target in ("category", "priority"):
        model = bundle[target]
        proba = model.predict_proba([text])[0]
        idx = proba.argmax()
        result[target] = model.classes_[idx]
        result[f"{target}_conf"] = round(float(proba[idx]), 3)
    # Hybrid step: ML prediction + rule-based escalation
    if result["priority"] != "High" and CRITICAL_RE.search(text):
        result["priority"] = "High"
    return result
