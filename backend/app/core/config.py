from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str
    # Analytics queries is read-only user se chalti hain. Khaali ho toh DATABASE_URL use hota hai.
    READONLY_DATABASE_URL: str = ""
    # Khaali ho ya Redis band ho toh rate limit memory mein chalta hai.
    REDIS_URL: str = ""
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    OPENAI_API_KEY: str = ""
    APP_ENV: str = "development"

    MAX_ROWS: int = 500
    MAX_SQL_ATTEMPTS: int = 3
    SCHEMA_RETRIEVAL: bool = True

    QUERY_LIMIT_PER_MINUTE: int = 10
    QUERY_LIMIT_PER_DAY_GLOBAL: int = 500
    AUTH_LIMIT_PER_MINUTE: int = 10

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
