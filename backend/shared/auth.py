import jwt
import hashlib
from datetime import datetime, timedelta
from typing import Any
from shared.context import db_path_var
import aiosqlite
import secrets
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# JWT Configuration
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", secrets.token_hex(32))
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
JWT_REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7"))

async def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None):
    """Create a new access token with expiration."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt


async def create_refresh_token(data: dict[str, Any], expires_delta: timedelta | None = None):
    """Create a new refresh token with expiration."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt


async def verify_token(token: str) -> dict[str, Any] | None:
    """Verify and decode a JWT token."""
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.JWTError:
        return None


async def get_password_hash(password: str) -> str:
    """Hash a password using SHA256."""
    return hashlib.sha256(password.encode()).hexdigest()


async def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against its hash."""
    return await get_password_hash(plain_password) == hashed_password


async def authenticate_user(username: str, password: str) -> dict[str, Any] | None:
    """Authenticate a user by username and password."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(
            "SELECT id, username, email, password_hash FROM users WHERE username = ?",
            (username,)
        ) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None

        user_id, username, email, stored_password_hash = row

        if await verify_password(password, stored_password_hash):
            return {
                "id": user_id,
                "username": username,
                "email": email
            }

        return None


async def get_user_by_username(username: str) -> dict[str, Any] | None:
    """Get a user by username without password."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(
            "SELECT id, username, email FROM users WHERE username = ?",
            (username,)
        ) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None

        return {
            "id": row[0],
            "username": row[1],
            "email": row[2]
        }


async def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    """Get a user by ID without password."""
    db_path = db_path_var.get()
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(
            "SELECT id, username, email FROM users WHERE id = ?",
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return None

        return {
            "id": row[0],
            "username": row[1],
            "email": row[2]
        }