# Установка и запуск КСЗИ «Университет» на Linux

Инструкция для Linux **без прав sudo**. PostgreSQL ставится в домашний каталог через `micromamba`, проект — в `venv`.

Проверено на сценарии: системный пользователь `user`, роль PostgreSQL `user` (не `postgres`), запуск сервера и клиента, вход администратора.

---

## 1. Что понадобится

- Linux (Debian/Ubuntu/Fedora/Arch — не важно, главное есть `python3`, `tar`).
- Права на домашний каталог (`~`).
- `wget` или `python3` для скачивания (если нет `curl` — не проблема).
- **Не нужны**: `sudo`, системный PostgreSQL, `curl`.

---

## 2. Установить micromamba (без sudo)

Если `conda`/`micromamba` уже есть — пропустить.

### Вариант с wget
```bash
wget https://micro.mamba.pm/api/micromamba/linux-64/latest -O micromamba.tar.bz2
tar -xvjf micromamba.tar.bz2 bin/micromamba
./bin/micromamba shell init -s bash ~/micromamba
source ~/.bashrc
```

### Если wget нет — через Python
```bash
python3 - <<'EOF'
import urllib.request
urllib.request.urlretrieve(
    "https://micro.mamba.pm/api/micromamba/linux-64/latest",
    "micromamba.tar.bz2"
)
print("ok")
EOF
tar -xvjf micromamba.tar.bz2 bin/micromamba
./bin/micromamba shell init -s bash ~/micromamba
source ~/.bashrc
```

Проверка:
```bash
micromamba --version
```

---

## 3. Поставить PostgreSQL через micromamba

```bash
micromamba create -n pg -c conda-forge postgresql
micromamba activate pg
```

Проверка:
```bash
postgres --version
initdb --version
pg_ctl --version
pg_dump --version
```

---

## 4. Инициализировать кластер PostgreSQL

```bash
mkdir -p ~/pgdata
initdb -D ~/pgdata -U user --auth=scram-sha-256 --pwprompt
```

> **Важно:** `initdb -U user` создаёт суперпользователя `user`. Если `-U` не указывать — роль получит имя вашего системного пользователя. В этой инструкции используется роль `user`, **не `postgres`**. Если вы указали `-U postgres`, используйте `postgres` в `DATABASE_URL`.

`initdb` спросит пароль — придумайте отдельный (не свой личный) и запишите.

---

## 5. Запустить PostgreSQL

```bash
pg_ctl -D ~/pgdata -l ~/pgdata/logfile start
pg_ctl -D ~/pgdata status
```

### Если `pg_ctl start` ругается

**`another server might be running` / `could not start server`:**

1. Проверьте статус:
   ```bash
   pg_ctl -D ~/pgdata status
   ```
   Если `server is running` — он уже работает, ничего не делайте.
2. Посмотрите лог:
   ```bash
   tail -n 50 ~/pgdata/logfile
   ```
3. Если в логе `lock file "postmaster.pid" already exists`, а процесса `postgres` нет:
   ```bash
   ps aux | grep postgres
   rm ~/pgdata/postmaster.pid
   pg_ctl -D ~/pgdata -l ~/pgdata/logfile start
   ```
4. Если порт 5432 занят — запустите на другом:
   ```bash
   pg_ctl -D ~/pgdata -l ~/pgdata/logfile -o "-p 5433" start
   ```
   и поменяйте порт в `DATABASE_URL`.

**`directory "~/pgdata" exists but is not empty`:**

- Если в `~/pgdata` уже есть `PG_VERSION` — кластер инициализирован, `initdb` повторять **не нужно**, просто `pg_ctl start`.
- Если там мусор/старый лог — удалите и инициализируйте заново:
  ```bash
  rm -rf ~/pgdata && mkdir -p ~/pgdata
  initdb -D ~/pgdata -U user --auth=scram-sha-256 --pwprompt
  pg_ctl -D ~/pgdata -l ~/pgdata/logfile start
  ```

---

## 6. Создать базу данных

```bash
createdb -h 127.0.0.1 -U user db_01
```

Проверка:
```bash
psql -h 127.0.0.1 -U user -d db_01 -c "SELECT 1;"
```

### Если `role "postgres" does not exist`

Значит, роль называется иначе. Посмотрите список ролей:
```bash
psql -h 127.0.0.1 -d postgres -c "\du"
```
и используйте существующую роль (в нашем случае `user`) в `-U` и в `DATABASE_URL`.

---

## 7. Настроить `.env`

```bash
cd ~/kszi
cp .env.example .env
nano .env
```

Заполнить:
```env
DATABASE_URL=postgresql+psycopg://user@127.0.0.1:5432/db_01
JWT_SECRET=<случайная строка ≥32 символов>
ADMIN_USERNAME=admin
ADMIN_PASSWORD=<пароль ≥12 символов>
ADMIN_FULL_NAME=Администратор системы
FILE_ENCRYPTION_KEY=<Base64 от 32 случайных байт>
BACKUP_DIR=backups
STORAGE_BACKUP_DIR=backups/storage
BACKUP_INTERVAL_HOURS=24
PG_DUMP_PATH=/home/user/micromamba/envs/pg/bin/pg_dump
PG_RESTORE_PATH=/home/user/micromamba/envs/pg/bin/pg_restore
```

Сгенерировать секреты:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
python3 -c "import secrets,base64; print(base64.b64encode(secrets.token_bytes(32)).decode())"
```

Узнать пути к `pg_dump`/`pg_restore`:
```bash
micromamba activate pg
which pg_dump pg_restore
```

> Если `user` не имеет пароля (локальный `trust`), строка `postgresql+psycopg://user@...` без пароля сработает. Если `psycopg` просит пароль — задайте его:
> ```bash
> psql -h 127.0.0.1 -U user -d postgres
> ```
> ```sql
> ALTER USER "user" WITH PASSWORD 'ТВОЙ_ПАРОЛЬ';
> \q
> ```
> и добавьте пароль в `DATABASE_URL`.

---

## 8. Создать venv и установить зависимости

```bash
cd ~/kszi
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Проверка, что `pip` из venv:
```bash
which python pip
# должно быть .../.venv/bin/...
```

---

## 9. Инициализировать БД

```bash
source .venv/bin/activate
python -m server.init_db
```

Должно создать таблицы, роли и администратора (`ADMIN_USERNAME`/`ADMIN_PASSWORD` из `.env`). Если админ уже есть — запись не меняется.

Проверка:
```bash
psql -h 127.0.0.1 -U user -d db_01 -c "SELECT id, username, is_active FROM users;"
```

---

## 10. Запустить сервер

В первом терминале:
```bash
micromamba activate pg
cd ~/kszi
source .venv/bin/activate
uvicorn server.main:app --host 127.0.0.1 --port 8000
```

Проверка:
```bash
python3 -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health').read())"
```
Ожидается `{"status":"ok"}`.

Swagger: `http://127.0.0.1:8000/docs`.

---

## 11. Запустить клиент

Во втором терминале:
```bash
cd ~/kszi
source .venv/bin/activate
python -m client.main
```

Войти под `ADMIN_USERNAME` / `ADMIN_PASSWORD` из `.env`.

Если PySide6 ругается на `xcb`/дисплей:
```bash
xvfb-run -a python -m client.main
```
(или доустановить `libxcb-*`, `libegl1`, `libgl1`, если есть sudo).

---

## 12. Проверить бэкап (опционально)

```bash
micromamba activate pg
source ~/kszi/.venv/bin/activate
cd ~/kszi
python -c "from server.backup import create_database_backup; print(create_database_backup())"
```

Если `pg_dump` не найден — проверьте `PG_DUMP_PATH` в `.env` или активируйте окружение `pg`.

---

## 13. Остановка и повторный запуск

Остановить PostgreSQL:
```bash
pg_ctl -D ~/pgdata stop
```

При следующем запуске:
```bash
micromamba activate pg
pg_ctl -D ~/pgdata -l ~/pgdata/logfile start
cd ~/kszi && source .venv/bin/activate
uvicorn server.main:app --host 127.0.0.1 --port 8000
```

---

## Частые проблемы

| Симптом | Причина | Решение |
|---|---|---|
| `role "postgres" does not exist` | роль называется иначе | `psql -h 127.0.0.1 -d postgres -c "\du"`, использовать существующую роль |
| `directory "~/pgdata" exists but is not empty` | кластер уже инициализирован | `pg_ctl -D ~/pgdata start` (не `initdb`); или удалить `~/pgdata` и `initdb` заново |
| `another server might be running` / `could not start server` | остался `postmaster.pid` или порт занят | `pg_ctl status`, `tail ~/pgdata/logfile`, `rm ~/pgdata/postmaster.pid`, сменить порт |
| `connection refused` | PostgreSQL не запущен | `pg_ctl -D ~/pgdata -l ~/pgdata/logfile start` |
| `password authentication failed` | пароль в `.env` не совпадает | сверить с `ALTER USER ... WITH PASSWORD`; при `trust` — пароль не нужен |
| `Не найден pg_dump` | не задан путь | `micromamba activate pg`, `which pg_dump`, прописать `PG_DUMP_PATH` в `.env` |
| `No module named server` | запуск не из корня проекта | `cd ~/kszi` перед `python -m ...` |
| `externally-managed-environment` | `pip` вне venv | активировать `.venv` или `.venv/bin/python -m pip` |
| клиент: «Не удалось подключиться» | сервер не запущен/другой адрес | проверить `/health`, `base_url` в `client/api_client.py` |
| клиент: «Неверный логин или пароль» | логин/пароль/`is_active` | сверить `.env`, `SELECT username, is_active FROM users;` |
| PySide6: `xcb`/`display` | нет X11/Wayland | `xvfb-run -a python -m client.main` или доустановить `libxcb-*` |
| `Failed to save '.env': The content of the file is newer` | конфликт редактора с файлом на диске | закрыть без сохранения / Overwrite; проверить `cat .env` |

---

## Что важно помнить

- **Пароль `user`** (роль PostgreSQL) и **пароль `ADMIN_PASSWORD`** (админ КСЗИ) — разные вещи. Не путать.
- **`init_db` не обновляет существующего админа.** Если поменяли `ADMIN_PASSWORD` в `.env` после `init_db` — в БД остался старый хеш. Либо удалить и пересоздать:
  ```bash
  psql -h 127.0.0.1 -U user -d db_01 -c "DELETE FROM users WHERE username='admin';"
  python -m server.init_db
  ```
- **PostgreSQL нужно запускать при каждом старте** (`pg_ctl start`), если не настроен автозапуск.
- **`.env` с секретами не коммитить в Git** и не оставлять на чужой машине.
- **Windows-EXE на Linux не собрать** — PyInstaller даст ELF; для диплома клиент запускается через `python -m client.main`.
- **BAT-файлы** (`start_server.bat`, `start_client.bat`, `build_client_exe.bat`) на Linux не запускаются — используйте команды из этой инструкции.
