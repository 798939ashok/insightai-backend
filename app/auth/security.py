from datetime import datetime, timedelta
import bcrypt
from jose import jwt, JWTError

from app.utils.config import settings


def hash_password(password: str) -> str:
    # bcrypt only uses the first 72 bytes of the password; encode explicitly
    # so this is deterministic across platforms.
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_password_reset_token(user_id: int) -> str:
    """Short-lived (30 min) token, distinct purpose from login tokens so it
    can't be reused as a session token."""
    expire = datetime.utcnow() + timedelta(minutes=30)
    payload = {"sub": str(user_id), "purpose": "password_reset", "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None