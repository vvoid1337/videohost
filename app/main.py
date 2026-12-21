import mimetypes
import re
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import asc, case, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.config import (
    ALLOWED_VIDEO_EXTENSIONS,
    MAX_UPLOAD_BYTES,
    SESSION_COOKIE_NAME,
    SESSION_TTL_DAYS,
    STATIC_DIR,
    THUMBNAILS_DIR,
    VIDEO_CATEGORIES,
    VIDEO_STATUS_ACTIVE,
    VIDEO_STATUS_AGE_RESTRICTED,
    VIDEO_STATUS_BLOCKED,
    VIDEO_STATUS_HIDDEN,
    VIDEOS_DIR,
    ensure_directories,
)
from app.database import get_db
from app.migrations import database_exists, run_migrations
from app.media import generate_thumbnail, get_video_duration
from app.models import Comment, Reaction, User, Video
from app.schemas import (
    AdminStatsOut,
    AdminUserOut,
    AuthResponse,
    CommentCreateRequest,
    CommentOut,
    LoginRequest,
    ReactionRequest,
    ReactionResponse,
    RegisterRequest,
    RestrictionRequest,
    UserPublic,
    VideoOut,
)
from app.security import (
    create_session,
    delete_session,
    extract_raw_token,
    get_current_user,
    get_current_user_optional,
    hash_password,
    require_admin,
    verify_password,
)
from app.seed import seed_database

ensure_directories()

MIME_BY_EXT = {
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
}
RANGE_HEADER_RE = re.compile(r"^bytes=(\d*)-(\d*)$")


# если БД ещё нет — применяем миграции автоматически; для существующей БД запускаются вручную: python -m app.migrations
@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_directories()
    if not database_exists():
        await run_in_threadpool(run_migrations)
    await run_in_threadpool(seed_database)
    yield


app = FastAPI(
    title="КиноПоток API",
    description="Полнофункциональный видеохостинг с авторизацией, ролями, реакциями, комментариями и модерацией.",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=SESSION_TTL_DAYS * 24 * 60 * 60,
        path="/",
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")


def _user_to_public(user: User) -> UserPublic:
    return UserPublic(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
        created_at=user.created_at,
    )


# метаданные видят все, кроме hidden (их видит только автор и admin)
def _can_view_video_metadata(video: Video, user: User | None) -> bool:
    if video.status in (VIDEO_STATUS_ACTIVE, VIDEO_STATUS_AGE_RESTRICTED):
        return True
    if video.status == VIDEO_STATUS_BLOCKED:
        # Гости и пользователи видят причину блокировки (но не могут воспроизводить)
        return True
    if video.status == VIDEO_STATUS_HIDDEN:
        if user is None:
            return False
        return user.role == "admin" or user.id == video.author_id
    return False


# заблокированное видео может проигрывать только admin
def _can_play_video(video: Video, user: User | None) -> bool:
    if video.status in (VIDEO_STATUS_ACTIVE, VIDEO_STATUS_AGE_RESTRICTED):
        return True
    if video.status == VIDEO_STATUS_HIDDEN:
        return user is not None and (user.role == "admin" or user.id == video.author_id)
    if video.status == VIDEO_STATUS_BLOCKED:
        return user is not None and user.role == "admin"
    return False


# считаем лайки, дизлайки и комменты пачкой, чтобы не делать N+1 запросов
def _build_video_stats_maps(
    db: Session, video_ids: list[int], current_user: User | None
) -> tuple[dict[int, tuple[int, int]], dict[int, int], dict[int, int]]:
    if not video_ids:
        return {}, {}, {}

    reaction_rows = db.execute(
        select(
            Reaction.video_id,
            func.coalesce(func.sum(case((Reaction.value == 1, 1), else_=0)), 0),
            func.coalesce(func.sum(case((Reaction.value == -1, 1), else_=0)), 0),
        )
        .where(Reaction.video_id.in_(video_ids))
        .group_by(Reaction.video_id)
    ).all()
    likes_map: dict[int, tuple[int, int]] = {
        vid: (int(likes), int(dislikes)) for vid, likes, dislikes in reaction_rows
    }

    comment_rows = db.execute(
        select(Comment.video_id, func.count(Comment.id))
        .where(Comment.video_id.in_(video_ids))
        .group_by(Comment.video_id)
    ).all()
    comments_map: dict[int, int] = {vid: int(cnt) for vid, cnt in comment_rows}

    user_reactions_map: dict[int, int] = {}
    if current_user is not None:
        my_rows = db.execute(
            select(Reaction.video_id, Reaction.value).where(
                Reaction.video_id.in_(video_ids),
                Reaction.user_id == current_user.id,
            )
        ).all()
        user_reactions_map = {vid: int(val) for vid, val in my_rows}

    return likes_map, comments_map, user_reactions_map


def _serialize_videos(
    db: Session, videos: list[Video], current_user: User | None
) -> list[VideoOut]:
    video_ids = [v.id for v in videos]
    likes_map, comments_map, user_reactions_map = _build_video_stats_maps(
        db, video_ids, current_user
    )
    result: list[VideoOut] = []
    for v in videos:
        likes, dislikes = likes_map.get(v.id, (0, 0))
        comments_count = comments_map.get(v.id, 0)
        user_reaction = user_reactions_map.get(v.id, 0)
        can_play = _can_play_video(v, current_user)
        can_delete = current_user is not None and (
            current_user.role == "admin" or current_user.id == v.author_id
        )
        result.append(
            VideoOut(
                id=v.id,
                title=v.title,
                description=v.description,
                category=v.category,
                thumbnail_url=f"/api/videos/{v.id}/thumbnail" if v.thumbnail_filename else None,
                stream_url=f"/api/videos/{v.id}/stream" if can_play else None,
                file_size=v.file_size,
                duration=v.duration,
                views=v.views,
                likes=likes,
                dislikes=dislikes,
                comments_count=comments_count,
                user_reaction=user_reaction,
                author_id=v.author.id,
                author_username=v.author.username,
                author_display_name=v.author.display_name,
                author_role=v.author.role,
                status=v.status,
                restriction_reason=v.restriction_reason,
                restricted_at=v.restricted_at,
                restricted_by_name=v.moderator.display_name if v.moderator else None,
                created_at=v.created_at,
                can_play=can_play,
                can_delete=can_delete,
            )
        )
    return result


def _serialize_single_video(db: Session, video: Video, current_user: User | None) -> VideoOut:
    return _serialize_videos(db, [video], current_user)[0]


def _get_video_or_404(db: Session, video_id: int) -> Video:
    video = db.scalar(
        select(Video)
        .options(joinedload(Video.author), joinedload(Video.moderator))
        .where(Video.id == video_id)
    )
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Видеоролик не найден.")
    return video


# заголовки с кириллицей приходят URL-кодированными
def _safe_decode_header(value: str | None) -> str:
    if not value:
        return ""
    return unquote(value).strip()


# отдаёт кусок файла чанками для HTTP 206
def _iter_file_range(path: Path, start: int, end: int, chunk_size: int = 256 * 1024):
    remaining = end - start + 1
    with path.open("rb") as f:
        f.seek(start)
        while remaining > 0:
            read_size = min(chunk_size, remaining)
            data = f.read(read_size)
            if not data:
                break
            remaining -= len(data)
            yield data


# метаданные


@app.get("/api/meta")
def get_meta():
    return {
        "name": "КиноПоток",
        "categories": VIDEO_CATEGORIES,
        "allowed_extensions": sorted(ALLOWED_VIDEO_EXTENSIONS),
        "max_upload_bytes": MAX_UPLOAD_BYTES,
        "max_upload_mb": MAX_UPLOAD_BYTES // (1024 * 1024),
    }


# авторизация и профиль


@app.post("/api/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    existing_username = db.scalar(select(User).where(User.username == payload.username))
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким логином уже существует.",
        )
    existing_email = db.scalar(select(User).where(User.email == payload.email))
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким email уже зарегистрирован.",
        )

    user = User(
        username=payload.username,
        display_name=payload.display_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    raw_token, _ = create_session(db, user.id)
    _set_session_cookie(response, raw_token)
    return AuthResponse(user=_user_to_public(user), token=raw_token)


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    login_value = payload.username.strip().lower()
    user = db.scalar(
        select(User).where(or_(User.username == login_value, User.email == login_value))
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль.",
        )

    raw_token, _ = create_session(db, user.id)
    _set_session_cookie(response, raw_token)
    return AuthResponse(user=_user_to_public(user), token=raw_token)


@app.post("/api/auth/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    raw_token = extract_raw_token(request)
    delete_session(db, raw_token)
    _clear_session_cookie(response)
    return {"ok": True, "message": "Вы успешно вышли из аккаунта."}


@app.get("/api/auth/me", response_model=UserPublic | None)
def get_me(user: User | None = Depends(get_current_user_optional)):
    if user is None:
        return None
    return _user_to_public(user)


# каталог, загрузка и стриминг


@app.get("/api/videos", response_model=list[VideoOut])
def list_public_videos(
    search: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=60),
    sort: str = Query(default="newest"),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    stmt = (
        select(Video)
        .options(joinedload(Video.author), joinedload(Video.moderator))
        .where(Video.status.in_([VIDEO_STATUS_ACTIVE, VIDEO_STATUS_AGE_RESTRICTED]))
    )

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Video.title.ilike(pattern),
                Video.description.ilike(pattern),
                Video.category.ilike(pattern),
            )
        )
    if category and category.strip() and category.strip() != "Все":
        stmt = stmt.where(Video.category == category.strip())

    if sort == "views":
        stmt = stmt.order_by(desc(Video.views), desc(Video.created_at))
    elif sort == "title":
        stmt = stmt.order_by(asc(Video.title))
    else:
        stmt = stmt.order_by(desc(Video.created_at))

    videos = list(db.scalars(stmt).all())
    serialized = _serialize_videos(db, videos, current_user)
    if sort == "likes":
        serialized.sort(key=lambda item: (item.likes, item.views), reverse=True)
    return serialized


@app.get("/api/my/videos", response_model=list[VideoOut])
def list_my_videos(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        select(Video)
        .options(joinedload(Video.author), joinedload(Video.moderator))
        .where(Video.author_id == current_user.id)
        .order_by(desc(Video.created_at))
    )
    videos = list(db.scalars(stmt).all())
    return _serialize_videos(db, videos, current_user)


# потоковая загрузка сырых байтов (без python-multipart)
@app.post("/api/videos/upload", response_model=VideoOut, status_code=status.HTTP_201_CREATED)
async def upload_video(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    content_length_hdr = request.headers.get("Content-Length")
    if content_length_hdr:
        try:
            if int(content_length_hdr) > MAX_UPLOAD_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"Размер файла превышает лимит ({MAX_UPLOAD_BYTES // (1024 * 1024)} МБ).",
                )
        except ValueError:
            pass

    original_filename = _safe_decode_header(request.headers.get("X-Filename"))
    title = _safe_decode_header(request.headers.get("X-Title"))
    description = _safe_decode_header(request.headers.get("X-Description"))
    category = _safe_decode_header(request.headers.get("X-Category")) or "Технологии"

    if not original_filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не передано имя файла (заголовок X-Filename).",
        )

    ext = Path(original_filename).suffix.lower()
    if ext not in ALLOWED_VIDEO_EXTENSIONS:
        allowed_str = ", ".join(sorted(ALLOWED_VIDEO_EXTENSIONS))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Неподдерживаемый формат файла. Разрешены: {allowed_str}.",
        )

    if not title:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Укажите название видеоролика.",
        )
    if len(title) > 160:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Название видеоролика не должно превышать 160 символов.",
        )
    if len(description) > 4000:
        description = description[:4000]
    if category not in VIDEO_CATEGORIES:
        category = "Развлечения"

    file_id = uuid.uuid4().hex
    stored_filename = f"{file_id}{ext}"
    video_path = VIDEOS_DIR / stored_filename
    thumb_filename = f"{file_id}.jpg"
    thumb_path = THUMBNAILS_DIR / thumb_filename

    total_written = 0
    try:
        with video_path.open("wb") as out_file:
            async for chunk in request.stream():
                if not chunk:
                    continue
                total_written += len(chunk)
                if total_written > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"Размер файла превышает лимит ({MAX_UPLOAD_BYTES // (1024 * 1024)} МБ).",
                    )
                out_file.write(chunk)
    except HTTPException:
        if video_path.exists():
            video_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        if video_path.exists():
            video_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка сохранения файла: {exc}",
        ) from exc

    if total_written == 0:
        video_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Загружен пустой файл.",
        )

    duration = await run_in_threadpool(get_video_duration, video_path)
    thumb_ok = await run_in_threadpool(generate_thumbnail, video_path, thumb_path, 1.0)
    mime_type = MIME_BY_EXT.get(ext) or mimetypes.guess_type(stored_filename)[0] or "video/mp4"

    video = Video(
        title=title,
        description=description,
        category=category,
        filename=stored_filename,
        original_filename=Path(original_filename).name[:255],
        thumbnail_filename=thumb_filename if thumb_ok else None,
        mime_type=mime_type,
        file_size=total_written,
        duration=duration,
        views=0,
        author_id=current_user.id,
        status=VIDEO_STATUS_ACTIVE,
    )
    db.add(video)
    db.commit()
    loaded = _get_video_or_404(db, video.id)
    return _serialize_single_video(db, loaded, current_user)


@app.get("/api/videos/{video_id}", response_model=VideoOut)
def get_video(
    video_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    video = _get_video_or_404(db, video_id)
    if not _can_view_video_metadata(video, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Этот видеоролик скрыт автором или администратором.",
        )
    return _serialize_single_video(db, video, current_user)


@app.post("/api/videos/{video_id}/view")
def register_video_view(
    video_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    video = _get_video_or_404(db, video_id)
    if not _can_play_video(video, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Видеоролик недоступен для воспроизведения.",
        )
    video.views += 1
    db.commit()
    return {"video_id": video.id, "views": video.views}


@app.get("/api/videos/{video_id}/thumbnail")
def get_video_thumbnail(
    video_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    video = _get_video_or_404(db, video_id)
    if not _can_view_video_metadata(video, current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Доступ запрещён.")
    if not video.thumbnail_filename:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Превью отсутствует.")
    thumb_path = THUMBNAILS_DIR / Path(video.thumbnail_filename).name
    if not thumb_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Файл превью не найден.")
    return FileResponse(path=str(thumb_path), media_type="image/jpeg")


# отдаём видео с поддержкой Range-запросов для перемотки
@app.get("/api/videos/{video_id}/stream")
def stream_video(
    video_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    video = _get_video_or_404(db, video_id)
    if video.status == VIDEO_STATUS_BLOCKED and (current_user is None or current_user.role != "admin"):
        reason = video.restriction_reason or "Видеоролик заблокирован администратором."
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Воспроизведение заблокировано: {reason}",
        )
    if not _can_play_video(video, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Этот видеоролик недоступен для просмотра.",
        )

    video_path = VIDEOS_DIR / Path(video.filename).name
    if not video_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Видеофайл не найден на сервере.")

    file_size = video_path.stat().st_size
    if file_size == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Видеофайл пуст.")

    range_header = request.headers.get("Range")
    base_headers = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "no-cache" if video.status != VIDEO_STATUS_ACTIVE else "public, max-age=3600",
    }

    if not range_header:
        return StreamingResponse(
            _iter_file_range(video_path, 0, file_size - 1),
            status_code=status.HTTP_200_OK,
            media_type=video.mime_type or "video/mp4",
            headers={**base_headers, "Content-Length": str(file_size)},
        )

    match = RANGE_HEADER_RE.match(range_header.strip())
    if not match:
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            detail="Некорректный заголовок Range.",
            headers={"Content-Range": f"bytes */{file_size}"},
        )

    start_str, end_str = match.groups()
    if start_str == "" and end_str == "":
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            detail="Пустой диапазон Range.",
            headers={"Content-Range": f"bytes */{file_size}"},
        )

    if start_str == "":
        # последние N байт (bytes=-N)
        suffix_len = int(end_str)
        if suffix_len <= 0:
            raise HTTPException(
                status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
                headers={"Content-Range": f"bytes */{file_size}"},
            )
        start = max(0, file_size - suffix_len)
        end = file_size - 1
    else:
        start = int(start_str)
        end = int(end_str) if end_str != "" else file_size - 1
        end = min(end, file_size - 1)

    if start >= file_size or start > end:
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            detail="Диапазон выходит за пределы файла.",
            headers={"Content-Range": f"bytes */{file_size}"},
        )

    content_length = end - start + 1
    headers = {
        **base_headers,
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Content-Length": str(content_length),
    }
    return StreamingResponse(
        _iter_file_range(video_path, start, end),
        status_code=status.HTTP_206_PARTIAL_CONTENT,
        media_type=video.mime_type or "video/mp4",
        headers=headers,
    )


@app.delete("/api/videos/{video_id}")
def delete_video(
    video_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    video = _get_video_or_404(db, video_id)
    if current_user.role != "admin" and current_user.id != video.author_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Удалять видео может только автор или администратор.",
        )

    video_path = VIDEOS_DIR / Path(video.filename).name
    thumb_path = (
        THUMBNAILS_DIR / Path(video.thumbnail_filename).name
        if video.thumbnail_filename
        else None
    )

    db.delete(video)
    db.commit()

    if video_path.exists():
        video_path.unlink(missing_ok=True)
    if thumb_path and thumb_path.exists():
        thumb_path.unlink(missing_ok=True)

    return {"ok": True, "deleted_id": video_id}


# реакции


@app.post("/api/videos/{video_id}/reaction", response_model=ReactionResponse)
def set_reaction(
    video_id: int,
    payload: ReactionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    video = _get_video_or_404(db, video_id)
    if not _can_view_video_metadata(video, current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Видео недоступно.")

    existing = db.scalar(
        select(Reaction).where(
            Reaction.video_id == video.id,
            Reaction.user_id == current_user.id,
        )
    )

    final_reaction = 0
    if payload.value == 0:
        if existing:
            db.delete(existing)
        final_reaction = 0
    elif existing and existing.value == payload.value:
        # повторный клик снимает реакцию
        db.delete(existing)
        final_reaction = 0
    elif existing:
        # переключение лайк / дизлайк
        existing.value = payload.value
        final_reaction = payload.value
    else:
        db.add(Reaction(video_id=video.id, user_id=current_user.id, value=payload.value))
        final_reaction = payload.value

    db.commit()

    counts = db.execute(
        select(
            func.coalesce(func.sum(case((Reaction.value == 1, 1), else_=0)), 0),
            func.coalesce(func.sum(case((Reaction.value == -1, 1), else_=0)), 0),
        ).where(Reaction.video_id == video.id)
    ).one()

    return ReactionResponse(
        video_id=video.id,
        likes=int(counts[0]),
        dislikes=int(counts[1]),
        user_reaction=final_reaction,
    )


# комментарии


@app.get("/api/videos/{video_id}/comments", response_model=list[CommentOut])
def list_comments(
    video_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    video = _get_video_or_404(db, video_id)
    if not _can_view_video_metadata(video, current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Доступ запрещён.")

    rows = db.scalars(
        select(Comment)
        .options(joinedload(Comment.author))
        .where(Comment.video_id == video.id)
        .order_by(desc(Comment.created_at), desc(Comment.id))
    ).all()

    return [
        CommentOut(
            id=c.id,
            video_id=c.video_id,
            text=c.text,
            created_at=c.created_at,
            author_id=c.author.id,
            author_username=c.author.username,
            author_display_name=c.author.display_name,
            author_role=c.author.role,
            can_delete=current_user is not None
            and (current_user.role == "admin" or current_user.id == c.user_id),
        )
        for c in rows
    ]


@app.post(
    "/api/videos/{video_id}/comments",
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    video_id: int,
    payload: CommentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    video = _get_video_or_404(db, video_id)
    if not _can_view_video_metadata(video, current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Видео недоступно.")
    if video.status == VIDEO_STATUS_BLOCKED and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Комментирование заблокированного видеоролика отключено.",
        )

    comment = Comment(video_id=video.id, user_id=current_user.id, text=payload.text)
    db.add(comment)
    db.commit()
    db.refresh(comment)

    return CommentOut(
        id=comment.id,
        video_id=comment.video_id,
        text=comment.text,
        created_at=comment.created_at,
        author_id=current_user.id,
        author_username=current_user.username,
        author_display_name=current_user.display_name,
        author_role=current_user.role,
        can_delete=True,
    )


@app.delete("/api/comments/{comment_id}")
def delete_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comment = db.get(Comment, comment_id)
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Комментарий не найден.")
    if current_user.role != "admin" and comment.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Удалять можно только собственные комментарии.",
        )
    db.delete(comment)
    db.commit()
    return {"ok": True, "deleted_id": comment_id}


# админка


@app.get("/api/admin/stats", response_model=AdminStatsOut)
def admin_stats(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    status_rows = db.execute(
        select(Video.status, func.count(Video.id)).group_by(Video.status)
    ).all()
    by_status = {st: int(cnt) for st, cnt in status_rows}

    total_views = int(db.scalar(select(func.coalesce(func.sum(Video.views), 0))) or 0)
    total_users = int(db.scalar(select(func.count(User.id))) or 0)
    total_comments = int(db.scalar(select(func.count(Comment.id))) or 0)

    reaction_totals = db.execute(
        select(
            func.coalesce(func.sum(case((Reaction.value == 1, 1), else_=0)), 0),
            func.coalesce(func.sum(case((Reaction.value == -1, 1), else_=0)), 0),
        )
    ).one()

    total_videos = sum(by_status.values())
    return AdminStatsOut(
        total_videos=total_videos,
        active_videos=by_status.get(VIDEO_STATUS_ACTIVE, 0),
        age_restricted_videos=by_status.get(VIDEO_STATUS_AGE_RESTRICTED, 0),
        hidden_videos=by_status.get(VIDEO_STATUS_HIDDEN, 0),
        blocked_videos=by_status.get(VIDEO_STATUS_BLOCKED, 0),
        total_users=total_users,
        total_comments=total_comments,
        total_views=total_views,
        total_likes=int(reaction_totals[0]),
        total_dislikes=int(reaction_totals[1]),
    )


@app.get("/api/admin/videos", response_model=list[VideoOut])
def admin_list_videos(
    search: str | None = Query(default=None, max_length=120),
    status_filter: str | None = Query(default=None, alias="status", max_length=32),
    category: str | None = Query(default=None, max_length=60),
    sort: str = Query(default="newest"),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    stmt = (
        select(Video)
        .join(User, Video.author_id == User.id)
        .options(joinedload(Video.author), joinedload(Video.moderator))
    )

    if status_filter and status_filter != "all":
        stmt = stmt.where(Video.status == status_filter)
    if category and category != "Все":
        stmt = stmt.where(Video.category == category)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Video.title.ilike(pattern),
                Video.description.ilike(pattern),
                Video.restriction_reason.ilike(pattern),
                User.username.ilike(pattern),
                User.display_name.ilike(pattern),
            )
        )

    if sort == "views":
        stmt = stmt.order_by(desc(Video.views), desc(Video.created_at))
    elif sort == "title":
        stmt = stmt.order_by(asc(Video.title))
    else:
        stmt = stmt.order_by(desc(Video.created_at))

    videos = list(db.scalars(stmt).all())
    serialized = _serialize_videos(db, videos, admin)
    if sort == "likes":
        serialized.sort(key=lambda item: (item.likes, item.views), reverse=True)
    return serialized


# смена статуса ролика (active / age_restricted / hidden / blocked) с причиной
@app.patch("/api/admin/videos/{video_id}/restriction", response_model=VideoOut)
@app.post("/api/admin/videos/{video_id}/restriction", response_model=VideoOut)
def admin_set_restriction(
    video_id: int,
    payload: RestrictionRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    video = _get_video_or_404(db, video_id)
    if payload.status != VIDEO_STATUS_ACTIVE and not payload.restriction_reason:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Укажите причину ограничения для выбранного статуса.",
        )

    video.status = payload.status
    if payload.status == VIDEO_STATUS_ACTIVE:
        video.restriction_reason = None
        video.restricted_at = None
        video.restricted_by = None
    else:
        video.restriction_reason = payload.restriction_reason
        video.restricted_at = datetime.now(timezone.utc)
        video.restricted_by = admin.id

    db.commit()
    db.expire(video, ["moderator"])
    reloaded = _get_video_or_404(db, video_id)
    return _serialize_single_video(db, reloaded, admin)


@app.get("/api/admin/users", response_model=list[AdminUserOut])
def admin_list_users(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    users = db.scalars(select(User).order_by(desc(User.created_at))).all()

    video_counts = dict(
        db.execute(select(Video.author_id, func.count(Video.id)).group_by(Video.author_id)).all()
    )
    comment_counts = dict(
        db.execute(select(Comment.user_id, func.count(Comment.id)).group_by(Comment.user_id)).all()
    )

    return [
        AdminUserOut(
            id=u.id,
            username=u.username,
            display_name=u.display_name,
            email=u.email,
            role=u.role,
            created_at=u.created_at,
            videos_count=int(video_counts.get(u.id, 0)),
            comments_count=int(comment_counts.get(u.id, 0)),
        )
        for u in users
    ]


# статика и SPA


@app.get("/", include_in_schema=False)
def serve_index():
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Фронтенд не найден.")
    return FileResponse(str(index_path))


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa_fallback(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API-маршрут не найден.")
    candidate = STATIC_DIR / full_path
    if candidate.is_file() and candidate.resolve().is_relative_to(STATIC_DIR.resolve()):
        return FileResponse(str(candidate))
    return FileResponse(str(STATIC_DIR / "index.html"))
