from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./autopost.db"
    encryption_key: str = ""

    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 43200

    admin_username: str = "admin"
    admin_password: str = "changeme"

    fb_app_id: str = ""
    fb_app_secret: str = ""
    fb_redirect_base: str = "http://localhost:8001"

    cors_origins: str = "http://localhost:5201,http://localhost:5173"

    autopost_brand_id: str = "autopost-default"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
