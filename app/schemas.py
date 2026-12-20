from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    display_name: str = Field(min_length=2, max_length=60)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=6, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        clean = v.strip().lower()
        if not clean.replace("_", "").replace("-", "").isalnum():
            raise ValueError("Логин может содержать только буквы, цифры, '_' и '-'.")
        return clean

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, v: str) -> str:
        clean = v.strip()
        if len(clean) < 2:
            raise ValueError("Отображаемое имя слишком короткое.")
        return clean

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        clean = v.strip().lower()
        if "@" not in clean or "." not in clean.split("@")[-1]:
            raise ValueError("Укажите корректный email.")
        return clean


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=128)


class UserPublic(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserPublic
    token: str


class ReactionRequest(BaseModel):
    value: Literal[-1, 0, 1]


class ReactionResponse(BaseModel):
    video_id: int
    likes: int
    dislikes: int
    user_reaction: int  # -1, 0, 1


class CommentCreateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1500)

    @field_validator("text")
    @classmethod
    def strip_text(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("Комментарий не может быть пустым.")
        return clean


class CommentOut(BaseModel):
    id: int
    video_id: int
    text: str
    created_at: datetime
    author_id: int
    author_username: str
    author_display_name: str
    author_role: str
    can_delete: bool = False


class RestrictionRequest(BaseModel):
    status: Literal["active", "age_restricted", "hidden", "blocked"]
    restriction_reason: str | None = Field(default=None, max_length=500)

    @field_validator("restriction_reason")
    @classmethod
    def normalize_reason(cls, v: str | None) -> str | None:
        if v is None:
            return None
        clean = v.strip()
        return clean or None


class VideoOut(BaseModel):
    id: int
    title: str
    description: str
    category: str
    thumbnail_url: str | None
    stream_url: str | None
    file_size: int
    duration: float
    views: int
    likes: int
    dislikes: int
    comments_count: int
    user_reaction: int = 0
    author_id: int
    author_username: str
    author_display_name: str
    author_role: str
    status: str
    restriction_reason: str | None = None
    restricted_at: datetime | None = None
    restricted_by_name: str | None = None
    created_at: datetime
    can_play: bool = True
    can_delete: bool = False


class AdminUserOut(BaseModel):
    id: int
    username: str
    display_name: str
    email: str
    role: str
    created_at: datetime
    videos_count: int
    comments_count: int


class AdminStatsOut(BaseModel):
    total_videos: int
    active_videos: int
    age_restricted_videos: int
    hidden_videos: int
    blocked_videos: int
    total_users: int
    total_comments: int
    total_views: int
    total_likes: int
    total_dislikes: int
