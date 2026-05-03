from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://face_access:face_access_password@postgres:5432/face_access"
    redis_url: str = "redis://redis:6379/0"
    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection: str = "face_embeddings"

    minio_endpoint: str = "http://minio:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_face_bucket: str = "faces"
    minio_snapshot_bucket: str = "snapshots"

    admin_email: str = "admin@example.com"
    admin_password: str = "admin123456"
    jwt_secret: str = "change-this-secret-before-production"
    face_match_threshold: float = 0.78

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()

