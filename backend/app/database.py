from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# LLM ki banayi queries sirf is engine par chalti hain
readonly_engine = (
    create_engine(settings.READONLY_DATABASE_URL, pool_pre_ping=True)
    if settings.READONLY_DATABASE_URL
    else engine
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
