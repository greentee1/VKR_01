# Программа для ВКР — автоматизированная система для комплексной защиты информации

Версия: **1.0.0** .

## Состав

- Клиент PySide6: авторизация, главное окно, управление пользователями, аудит, резервное копирование, файловое хранилище, настройки и справка.
- Сервер FastAPI, PostgreSQL и SQLAlchemy.
- JWT-аутентификация, Argon2id, ролевая модель `admin`, `security_specialist`, `employee`.
- Журнал аудита.
- Логическое резервное копирование PostgreSQL через `pg_dump`.
- Шифрование загружаемых файлов AES-256-GCM и проверка SHA-256.


## Требования

- Windows 10/11;
- Python 3.12;
- PostgreSQL и PostgreSQL Client Tools (`pg_dump`);
- база данных.

## Установка

Из корневой папки проекта:

```powershell
py -3.12 -m venv .venv
.venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Настройка `.env`

Скопируйте `.env.example` в `.env` и задайте собственные значения:

- `DATABASE_URL`;
- `JWT_SECRET` — случайная строка не короче 32 символов;
- `ADMIN_USERNAME`;
- `ADMIN_PASSWORD` — уникальный пароль не короче 12 символов;
- `ADMIN_FULL_NAME`;
- `BACKUP_DIR` и при необходимости `PG_DUMP_PATH`;
- `FILE_ENCRYPTION_KEY` — Base64 от 32 случайных байт.

Сгенерировать ключ шифрования командой:

```powershell
python -c "import secrets,base64; print(base64.b64encode(secrets.token_bytes(32)).decode())"
```

Пример `DATABASE_URL`:

```text
postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/kszi_university
```

## Инициализация базы

Создайте базу, затем выполните:

```powershell
python -m server.init_db
```

Инициализатор создаёт отсутствующие таблицы и роли, а также администратора, если его ещё нет. `create_all()` не изменяет структуру уже существующих таблиц. При обновлении существующей БД проверьте наличие таблицы `stored_files`; для изменения схемы применяйте миграции Alembic. Не удаляйте существующую базу ради обновления проекта.

## Запуск

Первый терминал:

```powershell
uvicorn server.main:app --reload
```

Swagger: http://127.0.0.1:8000/docs

Второй терминал:

```powershell
python -m client.main
```


## Роли и доступ

- `admin`: управление пользователями, просмотр аудита, создание резервных копий; доступ к файлам.
- `security_specialist`: просмотр пользователей и аудита; в текущей реализации файлового API имеет расширенный доступ к файлам.
- `employee`: доступ к собственным файлам.

## Что еще будет
- Добавление .exe
- Мониторинг
- Реализация отчетов
- Управление ролями
- Проверка целостности