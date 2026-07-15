"""Carga los artefactos entrenados y expone predict(features) -> (probability, importances)."""
import os

import joblib
import numpy as np

from ml.feature_engineering import DEFAULT_MEDIANS  # noqa: F401 (referencia de imputación)
from ml.train import FEATURE_NAMES, MODEL_VERSION

ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "artifacts")

_model = None
_scaler = None


def _load_artifacts():
    global _model, _scaler
    if _model is None or _scaler is None:
        model_path = os.path.join(ARTIFACTS_DIR, "model.pkl")
        scaler_path = os.path.join(ARTIFACTS_DIR, "scaler.pkl")
        if not (os.path.exists(model_path) and os.path.exists(scaler_path)):
            raise FileNotFoundError(
                "Artefactos de ML no encontrados. Ejecuta primero: python -m ml.train"
            )
        _model = joblib.load(model_path)
        _scaler = joblib.load(scaler_path)
    return _model, _scaler


def classify_level(probability: float) -> str:
    if probability >= 0.70:
        return "high"
    if probability >= 0.40:
        return "medium"
    return "low"


def predict(features: dict) -> tuple[float, dict, str]:
    """features: dict con las 5 keys de FEATURE_NAMES."""
    model, scaler = _load_artifacts()

    vector = np.array([[features[name] for name in FEATURE_NAMES]])
    vector_scaled = scaler.transform(vector)

    probability = float(model.predict_proba(vector_scaled)[0][1])
    importances = dict(zip(FEATURE_NAMES, [round(float(v), 4) for v in model.feature_importances_]))

    return probability, importances, MODEL_VERSION
