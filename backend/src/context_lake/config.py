from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    database_url: str = "postgresql+asyncpg://context_lake:dev_password@localhost:5432/context_lake"
    database_sync_url: str = (
        "postgresql://context_lake:dev_password@localhost:5432/context_lake"
    )
    app_env: str = "development"
    app_debug: bool = False
    pool_size: int = 20
    max_overflow: int = 10

    # JWT authentication settings
    jwt_secret_key: str = "CHANGE-ME-IN-PRODUCTION"
    jwt_algorithm: str = "HS256"
    jwt_expire_hours: int = 24

    # Redis / Celery
    redis_url: str = "redis://localhost:6379/0"

    # Credential encryption
    fernet_key: str = "CHANGE-ME-generate-with-Fernet.generate_key()"

    # Neo4j knowledge graph
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "dev_password"
    neo4j_enabled: bool = True

    # Embedding / semantic search
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dim: int = 384
    embedding_enabled: bool = True

    model_config = SettingsConfigDict(env_file="../.env", env_file_encoding="utf-8")


settings = Settings()
