import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import Engine, text

from app.config import DB_PATH, THUMBNAILS_DIR, VIDEOS_DIR, ensure_directories
from app.database import engine
from app.security import hash_password

logger = logging.getLogger(__name__)

MigrationFn = Callable[[object], None]


def database_exists(db_path: Path = DB_PATH) -> bool:
    return db_path.exists() and db_path.stat().st_size > 0


def _m0001_initial_schema(conn) -> None:
    statements = [
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER NOT NULL,
            username VARCHAR(50) NOT NULL,
            display_name VARCHAR(80) NOT NULL,
            email VARCHAR(120) NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) NOT NULL,
            created_at DATETIME NOT NULL,
            PRIMARY KEY (id),
            CONSTRAINT ck_users_role CHECK (role IN ('user', 'admin'))
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_users_id ON users (id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_username ON users (username)",
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON users (email)",
        """
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER NOT NULL,
            token_hash VARCHAR(64) NOT NULL,
            user_id INTEGER NOT NULL,
            created_at DATETIME NOT NULL,
            expires_at DATETIME NOT NULL,
            PRIMARY KEY (id),
            FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
        )
        """,
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_sessions_token_hash ON sessions (token_hash)",
        "CREATE INDEX IF NOT EXISTS ix_sessions_user_id ON sessions (user_id)",
        """
        CREATE TABLE IF NOT EXISTS videos (
            id INTEGER NOT NULL,
            title VARCHAR(160) NOT NULL,
            description TEXT NOT NULL,
            category VARCHAR(60) NOT NULL,
            filename VARCHAR(120) NOT NULL,
            original_filename VARCHAR(255) NOT NULL,
            thumbnail_filename VARCHAR(120),
            mime_type VARCHAR(60) NOT NULL,
            file_size INTEGER NOT NULL,
            duration FLOAT NOT NULL,
            views INTEGER NOT NULL,
            author_id INTEGER NOT NULL,
            status VARCHAR(24) NOT NULL,
            restriction_reason TEXT,
            restricted_at DATETIME,
            restricted_by INTEGER,
            created_at DATETIME NOT NULL,
            PRIMARY KEY (id),
            CONSTRAINT ck_videos_status CHECK (status IN ('active', 'age_restricted', 'hidden', 'blocked')),
            UNIQUE (filename),
            FOREIGN KEY(author_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY(restricted_by) REFERENCES users (id) ON DELETE SET NULL
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_videos_id ON videos (id)",
        "CREATE INDEX IF NOT EXISTS ix_videos_title ON videos (title)",
        "CREATE INDEX IF NOT EXISTS ix_videos_category ON videos (category)",
        "CREATE INDEX IF NOT EXISTS ix_videos_author_id ON videos (author_id)",
        "CREATE INDEX IF NOT EXISTS ix_videos_status ON videos (status)",
        "CREATE INDEX IF NOT EXISTS ix_videos_created_at ON videos (created_at)",
        """
        CREATE TABLE IF NOT EXISTS reactions (
            id INTEGER NOT NULL,
            video_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            value INTEGER NOT NULL,
            created_at DATETIME NOT NULL,
            PRIMARY KEY (id),
            CONSTRAINT uq_reaction_video_user UNIQUE (video_id, user_id),
            CONSTRAINT ck_reaction_value CHECK (value IN (1, -1)),
            FOREIGN KEY(video_id) REFERENCES videos (id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_reactions_video_id ON reactions (video_id)",
        "CREATE INDEX IF NOT EXISTS ix_reactions_user_id ON reactions (user_id)",
        """
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER NOT NULL,
            video_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            created_at DATETIME NOT NULL,
            PRIMARY KEY (id),
            FOREIGN KEY(video_id) REFERENCES videos (id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_comments_video_id ON comments (video_id)",
        "CREATE INDEX IF NOT EXISTS ix_comments_user_id ON comments (user_id)",
        "CREATE INDEX IF NOT EXISTS ix_comments_created_at ON comments (created_at)",
    ]
    for stmt in statements:
        conn.execute(text(stmt))


def _m0002_seed_uploaded_videos(conn) -> None:
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    def _get_or_create_user(username: str, display_name: str, email: str, password: str, role: str) -> int:
        row = conn.execute(
            text("SELECT id FROM users WHERE username = :u"),
            {"u": username},
        ).fetchone()
        if row:
            return int(row[0])
        conn.execute(
            text(
                "INSERT INTO users (username, display_name, email, password_hash, role, created_at) "
                "VALUES (:username, :display_name, :email, :password_hash, :role, :created_at)"
            ),
            {
                "username": username,
                "display_name": display_name,
                "email": email,
                "password_hash": hash_password(password),
                "role": role,
                "created_at": now.isoformat(sep=" "),
            },
        )
        return int(conn.execute(text("SELECT id FROM users WHERE username = :u"), {"u": username}).fetchone()[0])

    items = [
        {
            "filename": "bulgaria_8k.mp4",
            "thumb": "bulgaria_8k.jpg",
            "title": "Болгария: архитектура, горы и пейзажи",
            "description": "Путешествие по Болгарии: старинная архитектура, горные панорамы и живописные пейзажи.",
            "category": "Путешествия",
            "author_username": "alex",
            "status": "active",
            "restriction_reason": None,
            "duration": 60.01,
            "views": 1421,
        },
        {
            "filename": "costa_rica_4k.mp4",
            "thumb": "costa_rica_4k.jpg",
            "title": "Коста-Рика: джунгли и дикая природа",
            "description": "Тропические леса, водопады и дикая природа Коста-Рики.",
            "category": "Путешествия",
            "author_username": "maria",
            "status": "age_restricted",
            "restriction_reason": "Контент 18+: напряжённые сцены, не предназначенные для несовершеннолетних.",
            "duration": 60.01,
            "views": 2181,
        },
        {
            "filename": "peru_8k.mp4",
            "thumb": "peru_8k.jpg",
            "title": "Перу: Анды, Титикака и древние города",
            "description": "Горные хребты Анд, озеро Титикака и древняя архитектура Перу.",
            "category": "Путешествия",
            "author_username": "alex",
            "status": "active",
            "restriction_reason": None,
            "duration": 60.01,
            "views": 1765,
        },
    ]

    existing_files = [item for item in items if (VIDEOS_DIR / item["filename"]).exists()]
    if not existing_files:
        return

    admin_id = _get_or_create_user("admin", "Администратор", "admin@kinopotok.local", "admin123", "admin")
    users_map = {
        "admin": admin_id,
        "alex": _get_or_create_user("alex", "Алексей Волков", "alex@kinopotok.local", "user123", "user"),
        "maria": _get_or_create_user("maria", "Мария Соколова", "maria@kinopotok.local", "user123", "user"),
    }

    for item in existing_files:
        already = conn.execute(
            text("SELECT id FROM videos WHERE filename = :f"),
            {"f": item["filename"]},
        ).fetchone()
        if already:
            continue

        video_path = VIDEOS_DIR / item["filename"]
        thumb_path = THUMBNAILS_DIR / item["thumb"]
        file_size = video_path.stat().st_size
        is_restricted = item["status"] != "active"
        now_str = now.isoformat(sep=" ")

        conn.execute(
            text(
                """
                INSERT INTO videos (
                    title, description, category, filename, original_filename,
                    thumbnail_filename, mime_type, file_size, duration, views,
                    author_id, status, restriction_reason, restricted_at, restricted_by, created_at
                ) VALUES (
                    :title, :description, :category, :filename, :original_filename,
                    :thumbnail_filename, :mime_type, :file_size, :duration, :views,
                    :author_id, :status, :restriction_reason, :restricted_at, :restricted_by, :created_at
                )
                """
            ),
            {
                "title": item["title"],
                "description": item["description"],
                "category": item["category"],
                "filename": item["filename"],
                "original_filename": item["filename"],
                "thumbnail_filename": item["thumb"] if thumb_path.exists() else None,
                "mime_type": "video/mp4",
                "file_size": file_size,
                "duration": item["duration"],
                "views": item["views"],
                "author_id": users_map[item["author_username"]],
                "status": item["status"],
                "restriction_reason": item["restriction_reason"],
                "restricted_at": now_str if is_restricted else None,
                "restricted_by": admin_id if is_restricted else None,
                "created_at": now_str,
            },
        )


# упорядоченный список миграций БД
MIGRATIONS: list[tuple[str, str, MigrationFn]] = [
    ("0001_initial_schema", "Начальная схема: users, sessions, videos, reactions, comments", _m0001_initial_schema),
    ("0002_seed_uploaded_videos", "Добавление 3 локальных видео (Болгария, Коста-Рика 18+, Перу) из uploads/", _m0002_seed_uploaded_videos),
]


# применяет все неприменённые миграции и записывает их в schema_migrations
def run_migrations(target_engine: Engine | None = None) -> list[str]:
    ensure_directories()
    eng = target_engine or engine
    applied_now: list[str] = []

    with eng.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version VARCHAR(64) PRIMARY KEY,
                    description TEXT NOT NULL,
                    applied_at DATETIME NOT NULL
                )
                """
            )
        )
        already_applied = {
            row[0]
            for row in conn.execute(text("SELECT version FROM schema_migrations")).fetchall()
        }

        for version, description, fn in MIGRATIONS:
            if version in already_applied:
                continue
            fn(conn)
            conn.execute(
                text(
                    "INSERT INTO schema_migrations (version, description, applied_at) "
                    "VALUES (:version, :description, :applied_at)"
                ),
                {
                    "version": version,
                    "description": description,
                    "applied_at": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(sep=" "),
                },
            )
            applied_now.append(version)
            logger.info("Applied migration: %s", version)

    return applied_now


def get_applied_migrations(target_engine: Engine | None = None) -> list[tuple[str, str, str]]:
    eng = target_engine or engine
    with eng.connect() as conn:
        has_table = conn.execute(
            text("SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_migrations'")
        ).fetchone()
        if not has_table:
            return []
        rows = conn.execute(
            text("SELECT version, description, applied_at FROM schema_migrations ORDER BY version")
        ).fetchall()
        return [(r[0], r[1], str(r[2])) for r in rows]


if __name__ == "__main__":
    if "--status" in sys.argv[1:]:
        if not database_exists():
            print(f"Database not found: {DB_PATH}")
            sys.exit(0)
        applied = get_applied_migrations()
        applied_versions = {r[0] for r in applied}
        pending = [v for v, _, _ in MIGRATIONS if v not in applied_versions]
        print(f"Applied ({len(applied)}): {', '.join(r[0] for r in applied) or '-'}")
        print(f"Pending ({len(pending)}): {', '.join(pending) or '-'}")
        sys.exit(0)

    applied = run_migrations()
    if applied:
        print(f"Applied migrations: {', '.join(applied)}")
    else:
        print("Database schema is already up to date.")
