from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.utils import hash_password
from app.database import get_db
from app.deps import require
from app.enums import UserRole
from app.models import Student, User
from app.schemas import UserCreate, UserOut

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
async def list_users(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require(UserRole.ADMIN)),
):
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return result.scalars().all()


@router.post("", response_model=UserOut, status_code=201)
async def create_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require(UserRole.ADMIN)),
):
    existing = await db.execute(select(User).where(User.email == payload.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="El correo ya está registrado")

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
    )
    db.add(user)
    await db.flush()

    if payload.role == UserRole.STUDENT:
        # Auto-crea el registro de estudiante asociado
        code = f"EST{user.id:05d}"
        db.add(Student(user_id=user.id, code=code, school_name="Por definir", admission_year=2026))

    await db.commit()
    await db.refresh(user)
    return user


@router.patch("/{user_id}/toggle", response_model=UserOut)
async def toggle_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require(UserRole.ADMIN)),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    user.is_active = not user.is_active
    await db.commit()
    await db.refresh(user)
    return user
