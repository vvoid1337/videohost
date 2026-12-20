from pathlib import Path
import shutil

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = BASE_DIR / "uploads"
VIDEOS_DIR = UPLOADS_DIR / "videos"
THUMBNAILS_DIR = UPLOADS_DIR / "thumbnails"
STATIC_DIR = BASE_DIR / "static"

DB_PATH = DATA_DIR / "videohost.db"
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

# Загрузка видео
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov"}
MAX_UPLOAD_BYTES = 150 * 1024 * 1024  # 150 МБ
UPLOAD_CHUNK_SIZE = 1024 * 1024       # 1 МБ

# Сессии
SESSION_COOKIE_NAME = "kinopotok_session"
SESSION_TTL_DAYS = 14

# Категории
VIDEO_CATEGORIES = [
    "Технологии",
    "Путешествия",
    "Кино",
    "Музыка",
    "Игры",
    "Образование",
    "Развлечения",
    "Спорт",
]

# Статусы ограничений
VIDEO_STATUS_ACTIVE = "active"
VIDEO_STATUS_AGE_RESTRICTED = "age_restricted"
VIDEO_STATUS_HIDDEN = "hidden"
VIDEO_STATUS_BLOCKED = "blocked"
VALID_VIDEO_STATUSES = {
    VIDEO_STATUS_ACTIVE,
    VIDEO_STATUS_AGE_RESTRICTED,
    VIDEO_STATUS_HIDDEN,
    VIDEO_STATUS_BLOCKED,
}

# Поиск ffmpeg / ffprobe
FALLBACK_FFMPEG = Path(r"C:\PortableApps\ffmpeg-8.1-full_build\bin\ffmpeg.exe")
FALLBACK_FFPROBE = Path(r"C:\PortableApps\ffmpeg-8.1-full_build\bin\ffprobe.exe")


def get_ffmpeg_path() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    if FALLBACK_FFMPEG.exists():
        return str(FALLBACK_FFMPEG)
    return None


def get_ffprobe_path() -> str | None:
    found = shutil.which("ffprobe")
    if found:
        return found
    if FALLBACK_FFPROBE.exists():
        return str(FALLBACK_FFPROBE)
    return None


def ensure_directories() -> None:
    for directory in (DATA_DIR, UPLOADS_DIR, VIDEOS_DIR, THUMBNAILS_DIR, STATIC_DIR):
        directory.mkdir(parents=True, exist_ok=True)
