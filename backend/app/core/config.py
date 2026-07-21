from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "question-bank-py"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8080

    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_database: str = "question_bank"

    jwt_secret: str = "question-bank-demo-secret-change-me-question-bank-demo-secret"
    jwt_expire_hours: int = 24
    token_encryption_key: str = "question-bank-token-encryption-key-change-me"

    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-v4-pro"

    upload_dir: str = "./uploads"
    cors_origins: str = "*"

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
            f"?charset=utf8mb4"
        )

    @property
    def cors_origin_list(self) -> List[str]:
        if not self.cors_origins or self.cors_origins.strip() == "*":
            return ["*"]
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    def validate_runtime_security(self) -> None:
        if self.app_env.lower() not in {"production", "prod"}:
            return
        insecure_values = {
            "JWT_SECRET": (self.jwt_secret, "question-bank-demo-secret-change-me"),
            "TOKEN_ENCRYPTION_KEY": (self.token_encryption_key, "question-bank-token-encryption-key-change-me"),
            "MYSQL_PASSWORD": (self.mysql_password, "questionbank123"),
        }
        placeholder_words = ("change-me", "change-this", "example", "default", "questionbank123")
        weak = [
            name
            for name, (value, marker) in insecure_values.items()
            if not value
            or marker in value
            or len(value) < 24
            or any(word in value.lower() for word in placeholder_words)
        ]
        if weak:
            raise RuntimeError("生产环境必须配置安全密钥: " + ", ".join(weak))
        if self.cors_origin_list == ["*"]:
            raise RuntimeError("生产环境禁止 CORS_ORIGINS=*")


@lru_cache
def get_settings() -> Settings:
    return Settings()
