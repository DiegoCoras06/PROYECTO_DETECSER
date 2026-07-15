"""Entrena un Random Forest sobre datos sintéticos representativos y guarda
model.pkl + scaler.pkl en ml/artifacts/.

Uso:
    python -m ml.train
"""
import os

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler

SEED = 42
N_SAMPLES = 2000
ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "artifacts")
FEATURE_NAMES = ["attendance_rate", "grade_average", "failed_courses", "absent_streak", "task_completion"]
MODEL_VERSION = "rf-v1.0.0"


def generate_synthetic_data(n: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    attendance_rate = np.clip(rng.beta(6, 2, n), 0, 1)
    grade_average = np.clip(rng.normal(13, 3.2, n), 0, 20)
    failed_courses = np.clip(rng.poisson(1.1, n), 0, 8)
    absent_streak = np.clip(rng.poisson(1.5, n), 0, 15)
    task_completion = np.clip(rng.beta(6, 2, n), 0, 1)

    # Riesgo latente: combinación lineal + ruido -> probabilidad de deserción
    risk_score = (
        (1 - attendance_rate) * 0.30
        + (1 - grade_average / 20) * 0.30
        + np.clip(failed_courses / 6, 0, 1) * 0.20
        + np.clip(absent_streak / 10, 0, 1) * 0.15
        + (1 - task_completion) * 0.05
    )
    noise = rng.normal(0, 0.05, n)
    probability = np.clip(risk_score + noise, 0, 1)
    label = (probability >= 0.5).astype(int)

    return pd.DataFrame({
        "attendance_rate": attendance_rate,
        "grade_average": grade_average,
        "failed_courses": failed_courses,
        "absent_streak": absent_streak,
        "task_completion": task_completion,
        "label": label,
    })


def main() -> None:
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    df = generate_synthetic_data(N_SAMPLES, SEED)

    X = df[FEATURE_NAMES].values
    y = df["label"].values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = RandomForestClassifier(
        n_estimators=200, max_depth=8, min_samples_leaf=5, random_state=SEED
    )
    model.fit(X_scaled, y)

    joblib.dump(model, os.path.join(ARTIFACTS_DIR, "model.pkl"))
    joblib.dump(scaler, os.path.join(ARTIFACTS_DIR, "scaler.pkl"))

    train_acc = model.score(X_scaled, y)
    print(f"Modelo entrenado ({MODEL_VERSION}). Accuracy en train: {train_acc:.3f}")
    print(f"Artefactos guardados en: {ARTIFACTS_DIR}")


if __name__ == "__main__":
    main()
