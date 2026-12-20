import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import SESSION_COOKIE_NAME, SESSION_TTL_DAYS
from app.database import get_db
from app.models import SessionToken, User

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32


# scrypt со случайной солью; формат: scrypt$n$r$p$salt$hash
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${derived.hex()}"


# проверка пароля через compare_digest, чтобы не было timing-атак
def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, n_str, r_str, p_str, salt_hex, hash_hex = stored_hash.split("$")
        if scheme != "scrypt":
            return False
        derived = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n_str),
            r=int(r_str),
            p=int(p_str),
            dklen=len(bytes.fromhex(hash_hex)),
        )
        return hmac.compare_digest(derived.hex(), hash_hex)
    except Exception:
        return False


# в БД храним не сырой токен сессии, а его sha256
def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


# создаёт сессию в БД и возвращает сырой токен для cookie/Bearer
def create_session(db: Session, user_id: int) -> tuple[str, datetime]:
    raw_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(days=SESSION_TTL_DAYS)
    session_row = SessionToken(
        token_hash=hash_token(raw_token),
        user_id=user_id,
        expires_at=expires_at,
    )
    db.add(session_row)
    db.commit()
    return raw_token, expires_at


# токен берём сначала из Authorization: Bearer, иначе из HttpOnly cookie
def extract_raw_token(request: Request) -> str | None:
    auth_header = request.headers.get("Authorization", "").strip()
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_token:
        return cookie_token.strip()
    return None


def delete_session(db: Session, raw_token: str | None) -> None:
    if not raw_token:
        return
    token_hash = hash_token(raw_token)
    row = db.scalar(select(SessionToken).where(SessionToken.token_hash == token_hash))
    if row:
        db.delete(row)
        db.commit()


# sqlite иногда отдаёт наивный datetime без tzinfo
def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


# возвращает пользователя или None (для публичных эндпоинтов)
def get_current_user_optional(
    request: Request,
    db: Session = Depends(get_db),
) -> User | None:
    raw_token = extract_raw_token(request)
    if not raw_token:
        return None
    token_hash = hash_token(raw_token)
    session_row = db.scalar(select(SessionToken).where(SessionToken.token_hash == token_hash))
    if not session_row:
        return None
    if _as_utc(session_row.expires_at) <= datetime.now(timezone.utc):
        db.delete(session_row)
        db.commit()
        return None
    return db.get(User, session_row.user_id)


def get_current_user(user: User | None = Depends(get_current_user_optional)) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется авторизация для выполнения этого действия.",
        )
    return user


# пускает только admin, иначе 403
def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ разрешён только администратору.",
        )
    return user
