from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "TalentMatch"
    secret_key: str = "change-me-in-production"
    database_url: str = "sqlite:///./data/talentmatch.db"
    access_token_minutes: int = 60 * 24 * 7
    cors_origins: str = "*"
    seed_demo_jobs: bool = True
    max_upload_mb: int = 5
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-5-5"

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+psycopg://", 1)
        elif url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url


settings = Settings()
