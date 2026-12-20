from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import THUMBNAILS_DIR, VIDEOS_DIR, ensure_directories
from app.database import Base, SessionLocal, engine
from app.media import generate_sample_video, generate_thumbnail, get_video_duration
from app.models import Comment, Reaction, User, Video
from app.security import hash_password


# первичное наполнение пустой БД: 3 аккаунта, 4 демо-ролика, реакции и комменты
def seed_database(db: Session | None = None) -> bool:
    ensure_directories()
    Base.metadata.create_all(bind=engine)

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
        db.flush()

        samples = [
            {
                "style": "neon_city",
                "filename": "demo_neon_city.mp4",
                "thumb": "demo_neon_city.jpg",
                "title": "Ночной мегаполис: Неоновые отражения",
                "description": (
                    "Визуальная зарисовка ночного города с плавными неоновыми переходами "
                    "и мягким эмбиент-звучанием. Подходит для проверки HD-потока и перемотки."
                ),
                "category": "Путешествия",
                "author": alex,
                "status": "active",
                "restriction_reason": None,
                "restricted_at": None,
                "restricted_by": None,
                "views": 1248,
                "created_at": now - timedelta(days=5, hours=3),
            },
            {
                "style": "sound_waves",
                "filename": "demo_sound_waves.mp4",
                "thumb": "demo_sound_waves.jpg",
                "title": "Основы синтеза звука за 60 секунд",
                "description": (
                    "Наглядная визуализация гармоник и частотной модуляции в реальном времени. "
                    "Разбираем, как простая синусоида превращается в объёмный тембр."
                ),
                "category": "Технологии",
                "author": maria,
                "status": "active",
                "restriction_reason": None,
                "restricted_at": None,
                "restricted_by": None,
                "views": 892,
                "created_at": now - timedelta(days=3, hours=7),
            },
            {
                "style": "shadow_thriller",
                "filename": "demo_shadow_thriller.mp4",
                "thumb": "demo_shadow_thriller.jpg",
                "title": "Триллер: Коридор теней (тизер 18+)",
                "description": (
                    "Атмосферный тизер короткометражного психологического триллера. "
                    "Присутствует возрастное ограничение 18+."
                ),
                "category": "Кино",
                "author": alex,
                "status": "age_restricted",
                "restriction_reason": (
                    "Напряжённые сцены и мрачная атмосфера триллера — просмотр рекомендован "
                    "только зрителям старше 18 лет."
                ),
                "restricted_at": now - timedelta(days=2, hours=4),
                "restricted_by": admin.id,
                "views": 635,
                "created_at": now - timedelta(days=2, hours=10),
            },
            {
                "style": "concert_archive",
                "filename": "demo_concert_archive.mp4",
                "thumb": "demo_concert_archive.jpg",
                "title": "Запись закрытого концерта (архив)",
                "description": (
                    "Любительская видеозапись выступления из клубного архива. "
                    "Ожидает урегулирования прав с правообладателем."
                ),
                "category": "Музыка",
                "author": maria,
                "status": "blocked",
                "restriction_reason": (
                    "Нарушение авторских прав: аудиодорожка содержит фрагмент защищённой фонограммы."
                ),
                "restricted_at": now - timedelta(days=1, hours=2),
                "restricted_by": admin.id,
                "views": 214,
                "created_at": now - timedelta(days=1, hours=12),
            },
        ]

        videos: list[Video] = []
        for item in samples:
            video_path = VIDEOS_DIR / item["filename"]
            thumb_path = THUMBNAILS_DIR / item["thumb"]
            if not video_path.exists() or video_path.stat().st_size == 0:
                generate_sample_video(video_path, item["style"], duration=6)
            if not thumb_path.exists() or thumb_path.stat().st_size == 0:
                generate_thumbnail(video_path, thumb_path, seek_seconds=1.5)

            duration = get_video_duration(video_path) or 6.0
            file_size = video_path.stat().st_size if video_path.exists() else 0

            video = Video(
                title=item["title"],
                description=item["description"],
                category=item["category"],
                filename=item["filename"],
                original_filename=item["filename"],
                thumbnail_filename=item["thumb"] if thumb_path.exists() else None,
                mime_type="video/mp4",
                file_size=file_size,
                duration=duration,
                views=item["views"],
                author_id=item["author"].id,
                status=item["status"],
                restriction_reason=item["restriction_reason"],
                restricted_at=item["restricted_at"],
                restricted_by=item["restricted_by"],
                created_at=item["created_at"],
            )
            db.add(video)
            videos.append(video)

        db.flush()

        # Реакции (уникальные пары video_id + user_id)
        reactions = [
            Reaction(video_id=videos[0].id, user_id=maria.id, value=1),
            Reaction(video_id=videos[0].id, user_id=admin.id, value=1),
            Reaction(video_id=videos[1].id, user_id=alex.id, value=1),
            Reaction(video_id=videos[1].id, user_id=admin.id, value=1),
            Reaction(video_id=videos[2].id, user_id=maria.id, value=-1),
            Reaction(video_id=videos[2].id, user_id=admin.id, value=1),
            Reaction(video_id=videos[3].id, user_id=alex.id, value=-1),
        ]
        db.add_all(reactions)

        comments = [
            Comment(
                video_id=videos[0].id,
                user_id=maria.id,
                text="Очень приятная цветовая палитра, напоминает вечерний Токио.",
                created_at=now - timedelta(days=4, hours=2),
            ),
            Comment(
                video_id=videos[0].id,
                user_id=admin.id,
                text="Видео прошло автоматическую проверку и отлично воспроизводится по Range-запросам.",
                created_at=now - timedelta(days=3, hours=11),
            ),
            Comment(
                video_id=videos[1].id,
                user_id=alex.id,
                text="Отличная визуализация! Ждём продолжение про фильтры и огибающие ADSR.",
                created_at=now - timedelta(days=2, hours=18),
            ),
            Comment(
                video_id=videos[1].id,
                user_id=maria.id,
                text="Спасибо за отзыв! Следующий выпуск уже монтируется.",
                created_at=now - timedelta(days=2, hours=15),
            ),
            Comment(
                video_id=videos[2].id,
                user_id=alex.id,
                text="Предупреждение 18+ добавлено корректно — для впечатлительных зрителей лучше знать заранее.",
                created_at=now - timedelta(days=1, hours=20),
            ),
            Comment(
                video_id=videos[3].id,
                user_id=admin.id,
                text="Воспроизведение ограничено до подтверждения лицензии на аудиодорожку.",
                created_at=now - timedelta(hours=22),
            ),
        ]
        db.add_all(comments)
        db.commit()
        return True
    finally:
        if owns_session:
            db.close()


if __name__ == "__main__":
    created = seed_database()
    print("Seed completed:" if created else "Database already populated (skipped seed).")
