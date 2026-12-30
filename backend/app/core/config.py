from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5433

    redis_url: str = "redis://127.0.0.1:6379/0"

    jwt_secret_key: str
    token_expire_minutes: int = 60

    google_client_id: str
    google_client_secret: str = ""
    encryption_key: str = ""
    frontend_url: str = "http://localhost:5173"

    gemini_api_key: str = ""

    model_config = {"env_file": "../.env", "extra": "ignore"}


settings = Settings()