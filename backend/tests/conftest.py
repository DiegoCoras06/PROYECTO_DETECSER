"""
Fixtures compartidas para todas las pruebas del backend.

Usa SQLite en memoria (aiosqlite) para que las pruebas sean
rápidas y no requieran PostgreSQL.
"""
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base, get_db
from app.main import app
from app.models import Student, User
from app.auth.utils import hash_password
from app.enums import UserRole

# ── Motor SQLite en memoria ──────────────────────────────────────────────────
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestSessionLocal = async_sessionmaker(test_engine, expire_on_commit=False)


# ── Crea y destruye las tablas antes/después de cada módulo de prueba ────────
@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


# ── Sobreescribe la dependencia de BD con la de pruebas ──────────────────────
@pytest_asyncio.fixture
async def db_session():
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture(autouse=True)
async def override_db(db_session: AsyncSession):
    async def _get_test_db():
        yield db_session

    app.dependency_overrides[get_db] = _get_test_db
    yield
    app.dependency_overrides.clear()


# ── Cliente HTTP de prueba ───────────────────────────────────────────────────
@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ── Usuarios base reutilizables ──────────────────────────────────────────────
@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession) -> User:
    user = User(
        email="admin@test.pe",
        hashed_password=hash_password("Admin123!"),
        full_name="Admin Test",
        role=UserRole.ADMIN,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def teacher_user(db_session: AsyncSession) -> User:
    user = User(
        email="docente@test.pe",
        hashed_password=hash_password("Docente123!"),
        full_name="Docente Test",
        role=UserRole.TEACHER,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def student_user(db_session: AsyncSession) -> tuple[User, Student]:
    user = User(
        email="estudiante@test.pe",
        hashed_password=hash_password("Est123!"),
        full_name="Estudiante Test",
        role=UserRole.STUDENT,
    )
    db_session.add(user)
    await db_session.flush()
    student = Student(
        user_id=user.id,
        code=f"EST{user.id:05d}",
        school_name="Ingeniería de Sistemas",
        admission_year=2023,
        current_cycle=3,
    )
    db_session.add(student)
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(student)
    return user, student


# ── Helpers de token ─────────────────────────────────────────────────────────
def auth_header(user: User) -> dict:
    from app.auth.utils import create_token
    token = create_token(subject=user.email, role=user.role)
    return {"Authorization": f"Bearer {token}"}
