from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    app_name: str = "AVANO Control Plane API"
    environment: str = "development"
    database_url: str = "sqlite:///./avano-dev.db"
    jwt_secret: str = "CHANGE-ME-BEFORE-DEPLOYMENT-USE-A-LONG-RANDOM-SECRET"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    cors_origins: str = "http://localhost:5173"
    model_config = SettingsConfigDict(env_prefix="AVANO_", env_file=".env", extra="ignore")
settings = Settings()
