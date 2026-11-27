import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# No Render, DATABASE_URL aponta para o PostgreSQL. Localmente cai no SQLite.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./organizai.db")

# O Render entrega "postgres://" ou "postgresql://", e o SQLAlchemy 2.1 usaria
# o driver psycopg (v3). Forçamos o psycopg2, que está no requirements.txt.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()