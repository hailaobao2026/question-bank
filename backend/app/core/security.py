import hashlib
import hmac
import os
import secrets
import string
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt

from app.core.config import get_settings


PASSWORD_MIN_LENGTH = 12
PASSWORD_MAX_LENGTH = 128
LOCKED_PASSWORD_HASH = "!PASSWORD_NOT_INITIALIZED!"
COMMON_WEAK_PASSWORDS = {
    "123456",
    "12345678",
    "admin123",
    "password",
    "password123",
    "qwerty123",
    "questionbank123",
}


def validate_password_strength(password: str, username: Optional[str] = None) -> None:
    value = password or ""
    if not (PASSWORD_MIN_LENGTH <= len(value) <= PASSWORD_MAX_LENGTH):
        raise ValueError(f"密码长度必须为 {PASSWORD_MIN_LENGTH}-{PASSWORD_MAX_LENGTH} 位")
    if value.lower() in COMMON_WEAK_PASSWORDS:
        raise ValueError("密码过于常见，请使用随机强密码")
    if username and username.lower() in value.lower():
        raise ValueError("密码不能包含用户名")
    checks = [
        any(char.islower() for char in value),
        any(char.isupper() for char in value),
        any(char.isdigit() for char in value),
        any(not char.isalnum() for char in value),
    ]
    if not all(checks):
        raise ValueError("密码必须同时包含大写字母、小写字母、数字和特殊字符")


def generate_strong_password(length: int = 20) -> str:
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*_-+="
    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(max(length, PASSWORD_MIN_LENGTH)))
        try:
            validate_password_strength(password)
            return password
        except ValueError:
            continue


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    iterations = 310000
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    if not password_hash or password_hash == LOCKED_PASSWORD_HASH:
        return False
    if password_hash.startswith("pbkdf2_sha256$"):
        try:
            _, iteration_text, salt_hex, digest_hex = password_hash.split("$", 3)
            actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iteration_text))
            return hmac.compare_digest(actual.hex(), digest_hex)
        except (TypeError, ValueError):
            return False
    legacy = hashlib.md5(f"question-bank:{password}".encode("utf-8")).hexdigest()
    return hmac.compare_digest(legacy, password_hash or "")


def needs_password_upgrade(password_hash: str) -> bool:
    return not (password_hash or "").startswith("pbkdf2_sha256$")


def create_access_token(payload: Dict[str, Any]) -> str:
    settings = get_settings()
    data = dict(payload)
    expire = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expire_hours)
    data["exp"] = expire
    return jwt.encode(data, settings.jwt_secret, algorithm="HS256")


def decode_access_token(token: str) -> Dict[str, Any]:
    settings = get_settings()
    return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
