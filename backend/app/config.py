from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "AVANO Control Plane API"
    environment: str = "development"
    database_url: str = "sqlite:///./avano-dev.db"
    jwt_secret: str = "CHANGE-ME-BEFORE-DEPLOYMENT-USE-A-LONG-RANDOM-SECRET"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    cors_origins: str = "http://localhost:5173"
    marznet_bot_token: str = ""
    netplus_bot_token: str = ""
    marznet_webhook_secret: str = ""
    netplus_webhook_secret: str = ""

    model_config = SettingsConfigDict(env_prefix="AVANO_", env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.environment.lower() == "production":
            if len(self.jwt_secret) < 48 or self.jwt_secret.startswith("CHANGE-ME"):
                raise ValueError("AVANO_JWT_SECRET must be a unique random secret of at least 48 characters in production")
            if self.database_url.startswith("sqlite"):
                raise ValueError("PostgreSQL is required when AVANO_ENV=production")
        return self

settings = Settings()
