import os

from dotenv import load_dotenv
from sqlalchemy.exc import IntegrityError

from server.database import Base, engine, SessionLocal
from server.models import User, Role, AuditLog, StoredFile
from security.password import hash_password

load_dotenv()

ROLES = [
    ("admin", "Администратор системы"),
    ("security_specialist", "Специалист по информационной безопасности"),
    ("employee", "Сотрудник университета"),
]


def initialize_database():
    # Создаёт отсутствующие таблицы. Для изменения существующей схемы
    # в дальнейшем следует применять миграции Alembic.
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        for name, description in ROLES:
            role = db.query(Role).filter(Role.name == name).first()
            if role is None:
                db.add(Role(name=name, description=description))
        db.commit()

        username = os.getenv("ADMIN_USERNAME")
        password = os.getenv("ADMIN_PASSWORD")
        full_name = os.getenv("ADMIN_FULL_NAME", "Администратор системы")

        if not username or not password:
            raise RuntimeError(
                "В .env необходимо задать ADMIN_USERNAME и ADMIN_PASSWORD."
            )
        if len(password) < 12:
            raise RuntimeError(
                "ADMIN_PASSWORD должен содержать не менее 12 символов."
            )

        admin = db.query(User).filter(User.username == username).first()
        if admin is None:
            admin_role = db.query(Role).filter(Role.name == "admin").first()
            admin = User(
                username=username,
                password_hash=hash_password(password),
                full_name=full_name,
                is_active=True,
                roles=[admin_role],
            )
            db.add(admin)
            db.commit()
            print(f"Администратор '{username}' успешно создан.")
        else:
            print(f"Пользователь '{username}' уже существует; запись не изменена.")

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    initialize_database()
