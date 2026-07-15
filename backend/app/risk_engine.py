from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models import Alert, RiskPrediction
from ml.feature_engineering import build_features
from ml.predictor import classify_level, predict

ALERT_MESSAGES = {
    "medium": "Riesgo medio de deserción detectado. Se recomienda seguimiento cercano.",
    "high": "Riesgo alto de deserción detectado. Se recomienda intervención inmediata.",
}


async def calculate_risk(db: AsyncSession, student_id: int) -> RiskPrediction:
    features = await build_features(db, student_id)
    probability, importances, model_version = predict(features)
    risk_level = classify_level(probability)

    prediction = RiskPrediction(
        student_id=student_id,
        probability=round(probability, 4),
        risk_level=risk_level,
        attendance_rate=features["attendance_rate"],
        grade_average=features["grade_average"],
        failed_courses=features["failed_courses"],
        feature_importances=importances,
        model_version=model_version,
    )
    db.add(prediction)

    if risk_level in ("medium", "high"):
        db.add(Alert(
            student_id=student_id,
            risk_level=risk_level,
            message=ALERT_MESSAGES[risk_level],
        ))

    await db.commit()
    await db.refresh(prediction)
    return prediction


async def recalculate_risk_background(student_id: int) -> None:
    """Se ejecuta vía BackgroundTasks tras guardar asistencia o notas (RF-06)."""
    async with AsyncSessionLocal() as db:
        await calculate_risk(db, student_id)
