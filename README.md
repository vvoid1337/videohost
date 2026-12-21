# КиноПоток

Учебный видеохостинг на FastAPI, SQLAlchemy 2.0 и SQLite. Фронтенд сделан как SPA на обычных HTML, CSS и JS без библиотек и CDN.

## Запуск

```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Swagger UI: `http://127.0.0.1:8001/docs`.

Если `data/videohost.db` ещё нет, таблицы и миграции применятся сами при старте. Для уже существующей базы можно запустить вручную:

```bash
python -m app.migrations
python -m app.migrations --status
```

Чтобы создавались превью и считалась длительность роликов, лучше чтобы в `PATH` были `ffmpeg` и `ffprobe` (если их нет, код использует OpenCV). `python-multipart` не нужен.

## Тестовые аккаунты

Создаются при первом запуске:

| Роль | Логин | Пароль |
| --- | --- | --- |
| `admin` | `admin` | `admin123` |
| `user` | `alex` | `user123` |
| `user` | `maria` | `user123` |

## Что есть

- Регистрация, вход, выход. Пароли через `hashlib.scrypt` с солью. Сессии в SQLite (таблица `sessions`, хранится SHA-256 хеш токена), передаются через HttpOnly-cookie или `Authorization: Bearer <token>`.
- Загрузка видео потоком (`POST /api/videos/upload`), метаданные идут в URL-кодированных заголовках `X-Filename`, `X-Title`, `X-Description`, `X-Category`. Форматы `.mp4`, `.webm`, `.mov`, лимит 150 МБ, сохраняются под UUID-именем.
- Просмотр с поддержкой HTTP Range (`206 Partial Content`, `Accept-Ranges: bytes`, `416`).
- Лайки и дизлайки (одна реакция на пару видео+пользователь), комментарии с удалением.
- Админка: статистика, все видео независимо от статуса, поиск и фильтры, список пользователей, статусы ограничений (`active`, `age_restricted`, `hidden`, `blocked`) с причиной и датой.

По правам:
- `guest` может смотреть и открывать `active` и `18+` видео.
- `user` дополнительно загружает видео, ставит реакции, пишет комментарии, видит свои `hidden` и может удалять свои ролики/комментарии.
- `admin` видит все видео (включая `blocked`), ставит ограничения и может удалять любой контент.

## Структура

- `app/config.py` — пути, лимиты, категории, поиск ffmpeg/ffprobe
- `app/database.py`, `app/models.py`, `app/migrations.py`, `app/schemas.py` — работа с SQLite, модели (`User`, `SessionToken`, `Video`, `Reaction`, `Comment`), миграции и Pydantic-схемы
- `app/security.py` — `scrypt`, сессии, проверка ролей
- `app/media.py`, `app/seed.py` — превью, длительность и демо-ролики
- `app/main.py` — API, Range-стриминг и раздача статики
- `static/` — `index.html`, `styles.css`, `app.js`
- `uploads/videos/`, `uploads/thumbnails/` — загруженные файлы и превью
- `data/` — `videohost.db`

## Эндпоинты

- `GET /api/meta`
- `POST /api/auth/register`, `/api/auth/login`, `/api/auth/logout`, `GET /api/auth/me`
- `GET /api/videos`, `GET /api/my/videos`, `POST /api/videos/upload`
- `GET / DELETE /api/videos/{id}`, `POST /api/videos/{id}/view`
- `GET /api/videos/{id}/stream`, `/api/videos/{id}/thumbnail`
- `POST /api/videos/{id}/reaction` (`1`, `-1`, `0`)
- `GET / POST /api/videos/{id}/comments`, `DELETE /api/comments/{id}`
- `GET /api/admin/stats`, `/api/admin/videos`, `/api/admin/users`, `PATCH /api/admin/videos/{id}/restriction`
