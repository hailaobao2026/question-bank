import base64
import hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os

from app.core.config import get_settings


def _key_bytes() -> bytes:
    settings = get_settings()
    raw = (settings.token_encryption_key or "question-bank-token-encryption-key-change-me").encode("utf-8")
    return hashlib.sha256(raw).digest()


def encrypt_token(plain: str) -> str:
    if not plain:
        return ""
    aes = AESGCM(_key_bytes())
    nonce = os.urandom(12)
    data = aes.encrypt(nonce, plain.encode("utf-8"), None)
    return base64.urlsafe_b64encode(nonce + data).decode("ascii")


def decrypt_token(cipher_text: str) -> str:
    if not cipher_text:
        return ""
    raw = base64.urlsafe_b64decode(cipher_text.encode("ascii"))
    nonce, data = raw[:12], raw[12:]
    aes = AESGCM(_key_bytes())
    return aes.decrypt(nonce, data, None).decode("utf-8")
