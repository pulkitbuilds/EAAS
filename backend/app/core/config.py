from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "EvalForge EaaS"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "production"

    DATABASE_URL: str = "postgresql+asyncpg://eaas:eaas_secret@postgres:5432/eaas"
    SYNC_DATABASE_URL: str = "postgresql+psycopg2://eaas:eaas_secret@postgres:5432/eaas"
    REDIS_URL: str = "redis://redis:6379/0"

    SECRET_KEY: str = "change-me-in-production-32-byte-secret"
    ENCRYPTION_KEY: str = "ZmDfcTF7_60GrrY167zsiPd67pEvs0aGOv2oasOM1Pg="
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    S3_ENDPOINT_URL: str = "http://minio:9000"
    S3_ACCESS_KEY: str = "minioadmin"
    S3_SECRET_KEY: str = "minioadmin"
    S3_BUCKET_NAME: str = "eaas-artifacts"

    SANDBOX_TIMEOUT_SECONDS: int = 5
    SANDBOX_MAX_MEMORY_MB: int = 256
    DEFAULT_CONCURRENCY: int = 16


settings = Settings()
