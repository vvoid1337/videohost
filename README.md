# КиноПоток (видеохостинг)

Веб-сервис видеохостинга на FastAPI, SQLAlchemy и SQLite. Фронтенд сделан как SPA на обычных HTML, CSS и JS без внешних библиотек и CDN.

## Функционал

- Регистрация, вход и выход. Пароли хешируются через `hashlib.scrypt` с солью. Сессии хранятся в SQLite (в таблице `sessions` лежит SHA-256 хеш токена) и работают через HttpOnly-cookie или `Authorization: Bearer <token>`.
- Роли: `guest`, `user`, `admin`.
- Загрузка видео потоком (без `python-multipart`). Метаданные передаются в URL-кодированных заголовках `X-Filename`, `X-Title`, `X-Description`, `X-Category`. Поддерживаются `.mp4`, `.webm`, `.mov` до 150 МБ, файлы сохраняются под UUID-именем. Длительность и JPEG-превью делаются через `ffmpeg`/`ffprobe`, при их отсутствии через OpenCV.
- Воспроизведение с поддержкой HTTP Range (`206 Partial Content`, `Accept-Ranges: bytes`, `416 Range Not Satisfiable`).
- Лайки и дизлайки с переключением и уникальным ограничением `(video_id, user_id)`.
- Комментарии (новые сверху), удаление своих; админ может удалять любые.
- Админ-панель: общая статистика, список всех видео вне зависимости от статуса, поиск/фильтры/сортировка, список пользователей, наложение и снятие ограничений (`active`, `age_restricted`, `hidden`, `blocked`) с обязательной причиной, датой и модератором.

## Права по ролям

| Действие | guest | user | admin |
|---|:---:|:---:|:---:|
| Просмотр каталога (`active`, `18+`) | да | да | да |
| Воспроизведение открытых и `18+` видео | да | да | да |
| Загрузка видео | нет | да | да |
| Лайки и дизлайки | нет | да | да |
| Комментарии | нет | да | да |
| Удаление своих видео и комментариев | нет | да | да |
| Раздел «Мои видео» и просмотр своих `hidden` | нет | да | да |
| Админ-панель (все видео и пользователи) | нет | нет | да |
| Ограничения на видео | нет | нет | да |
| Удаление любых видео и комментариев | нет | нет | да |
| Предпросмотр `blocked` видео | нет | нет | да |

## Тестовые аккаунты

Создаются автоматически при первом запуске:

| Роль | Логин | Пароль | Имя |
|---|---|---|---|
| `admin` | `admin` | `admin123` | Администратор |
| `user` | `alex` | `user123` | Алексей Волков |
| `user` | `maria` | `user123` | Мария Соколова |

## Структура

```text
videohost/
├── app/
│   ├── config.py        # Пути, лимиты, категории, поиск ffmpeg/ffprobe
│   ├── database.py      # SQLAlchemy 2.0 и SQLite (WAL, foreign keys)
│   ├── models.py        # User, SessionToken, Video, Reaction, Comment
│   ├── migrations.py    # Миграции схемы SQLite (schema_migrations)
│   ├── schemas.py       # Pydantic v2 схемы
│   ├── security.py      # scrypt, сессии, проверка ролей
│   ├── media.py         # Превью, длительность и демо-ролики
│   ├── seed.py          # Наполнение БД тестовыми данными
│   └── main.py          # REST API, Range-стриминг и раздача статики
├── static/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── uploads/
│   ├── videos/          # Загруженные файлы (UUID)
│   └── thumbnails/      # JPEG-превью
├── data/                # SQLite (videohost.db)
├── requirements.txt
└── README.md
```

## API

- `GET /api/meta` - категории, форматы, лимиты.
- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- `GET /api/videos`, `GET /api/my/videos`, `POST /api/videos/upload`
- `GET /api/videos/{id}`, `DELETE /api/videos/{id}`, `POST /api/videos/{id}/view`
- `GET /api/videos/{id}/stream`, `GET /api/videos/{id}/thumbnail`
- `POST /api/videos/{id}/reaction` (`1`, `-1`, `0`)
- `GET /api/videos/{id}/comments`, `POST /api/videos/{id}/comments`, `DELETE /api/comments/{id}`
- `GET /api/admin/stats`, `GET /api/admin/videos`, `PATCH /api/admin/videos/{id}/restriction`, `GET /api/admin/users`

## Установка и запуск

```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Если файла `data/videohost.db` ещё нет, миграции применятся автоматически при старте сервера. Для обновления уже существующей БД запускайте миграции вручную:

```bash
python -m app.migrations           # применить неприменённые миграции
python -m app.migrations --status  # посмотреть статус
```

Swagger UI доступен по адресу `http://127.0.0.1:8001/docs`.

Для работы с превью и длительностью загружаемых видео желательно, чтобы `ffmpeg` и `ffprobe` были в `PATH` (иначе используется OpenCV). Пакет `python-multipart` не нужен.
