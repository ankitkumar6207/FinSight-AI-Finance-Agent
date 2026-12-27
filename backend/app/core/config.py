from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5433
    jwt_secret_key: str
    token_expire_minutes: int = 60
    google_client_id: str
    gemini_api_key: str = ""
    model_config = {"env_file": "../.env", "extra": "ignore"}


settings = Settings()