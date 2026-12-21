import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session

from app.config import ensure_directories
from app.database import SessionLocal, engine
from app.migrations import database_exists
from app.models import User
from app.security import hash_password

logger = logging.getLogger(__name__)


# первичное наполнение пустой БД: 3 тестовых аккаунта
def seed_database(db: Session | None = None) -> bool:
    ensure_directories()
    if not database_exists() or not inspect(engine).has_table("users"):
        logger.warning("Таблица users не найдена. Примените миграции вручную: python -m app.migrations")
        return False

    owns_session = db is None
    if owns_session:
        db = SessionLocal()

    try:
        user_count = db.scalar(select(func.count(User.id))) or 0
        if user_count > 0:
            return False

        now = datetime.now(timezone.utc)

        admin = User(
            username="admin",
            display_name="Администратор",
            email="admin@kinopotok.local",
            password_hash=hash_password("admin123"),
            role="admin",
            created_at=now - timedelta(days=30),
        )
        alex = User(
            username="alex",
            display_name="Алексей Волков",
            email="alex@kinopotok.local",
            password_hash=hash_password("user123"),
            role="user",
            created_at=now - timedelta(days=18),
        )
        maria = User(
            username="maria",
            display_name="Мария Соколова",
            email="maria@kinopotok.local",
            password_hash=hash_password("user123"),
            role="user",
            created_at=now - timedelta(days=12),
        )
        db.add_all([admin, alex, maria])
        db.commit()
        return True
    finally:
        if owns_session:
            db.close()


if __name__ == "__main__":
    created = seed_database()
    print("Seed completed:" if created else "Database already populated (skipped seed).")
