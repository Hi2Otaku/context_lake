from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.auth.models import UserModel
from context_lake.auth.schemas import UserCreate
from context_lake.config import settings
from context_lake.database import get_session

from fastapi import Depends

password_hash = PasswordHash((BcryptHasher(),))


class AuthService:
    """Authentication service for user management and JWT token operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a plaintext password using bcrypt."""
        return password_hash.hash(password)

    @staticmethod
    def verify_password(plain: str, hashed: str) -> bool:
        """Verify a plaintext password against a bcrypt hash."""
        return password_hash.verify(plain, hashed)

    @staticmethod
    def create_access_token(data: dict) -> str:
        """Create a JWT access token with expiration."""
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expire_hours)
        to_encode.update({"exp": expire})
        return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

    async def get_user_by_email(self, email: str) -> UserModel | None:
        """Retrieve a user by email address."""
        result = await self.session.execute(
            select(UserModel).where(UserModel.email == email)
        )
        return result.scalar_one_or_none()

    async def create_user(self, data: UserCreate) -> UserModel:
        """Create a new user with hashed password."""
        user = UserModel(
            email=data.email,
            hashed_password=self.hash_password(data.password),
            full_name=data.full_name,
        )
        self.session.add(user)
        await self.session.flush()
        return user

    async def authenticate_user(self, email: str, password: str) -> UserModel | None:
        """Authenticate a user by email and password. Returns user or None."""
        user = await self.get_user_by_email(email)
        if user is None:
            return None
        if not self.verify_password(password, user.hashed_password):
            return None
        return user


async def get_auth_service(session=Depends(get_session)) -> AuthService:
    """FastAPI dependency that provides an AuthService instance."""
    return AuthService(session)
