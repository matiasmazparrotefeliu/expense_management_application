from datetime import datetime, timedelta
import os

import jwt
from pwdlib import PasswordHash

DEFAULT_SECRET_KEY = "dev-secret-key-change-me-in-production-0123456789abcdef"
MIN_SECRET_KEY_LENGTH = 32


def resolve_secret_key(app_env: str, configured_key: str | None) -> str:
    """Resolve the JWT secret key for the current environment.

    In production a missing, empty, default or too-short key is a hard error so the
    app never starts with an insecure secret that could be forged offline. In
    development the legacy default is kept so local/Docker dev runs unchanged.
    """
    if app_env == "prod":
        if not (configured_key or "").strip():
            raise RuntimeError(
                "APP_ENV=prod requires a SECRET_KEY defined via environment."
            )
        if configured_key == DEFAULT_SECRET_KEY:
            raise RuntimeError(
                "APP_ENV=prod cannot use the default SECRET_KEY: define a strong secret."
            )
        if len(configured_key) < MIN_SECRET_KEY_LENGTH:
            raise RuntimeError(
                f"APP_ENV=prod requires a SECRET_KEY of at least "
                f"{MIN_SECRET_KEY_LENGTH} characters."
            )
        return configured_key
    return configured_key or DEFAULT_SECRET_KEY


APP_ENV = os.getenv("APP_ENV", "dev").strip().lower()
SECRET_KEY = resolve_secret_key(
    APP_ENV, os.getenv("SECRET_KEY")
)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

password_hash = PasswordHash.recommended()


class Security:
    def __init__(self):
        self.SECRET_KEY = SECRET_KEY
        self.ALGORITHM = ALGORITHM
        self.ACCESS_TOKEN_EXPIRE_MINUTES = ACCESS_TOKEN_EXPIRE_MINUTES

    def verify_passwords(self, password, hashed_password):
        return password_hash.verify(password, hashed_password)

    def hash_password(self, password):
        return password_hash.hash(password)

    def create_access_token(self, data: dict, expires_delta: timedelta = None):
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode.update({"exp": expire, "iat": datetime.utcnow()})
        encoded_jwt = jwt.encode(to_encode, self.SECRET_KEY, algorithm=self.ALGORITHM)
        return encoded_jwt
