from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RefreshTokenRequest, RegisterRequest

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    revoked_refresh_tokens: set[str] = set()

    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        return pwd_context.hash(password)

    def create_access_token(self, user_id: int) -> str:
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
        payload = {"sub": str(user_id), "type": "access", "exp": expires_at}
        return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

    def create_refresh_token(self, user_id: int) -> str:
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
        payload = {"sub": str(user_id), "type": "refresh", "exp": expires_at}
        return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

    def decode_token(self, token: str) -> dict:
        try:
            return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        except JWTError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc

    async def register(self, payload: RegisterRequest) -> tuple[User, str, str]:
        existing_user = await self.user_repository.get_by_email(payload.email)
        if existing_user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

        user = await self.user_repository.create(
            email=str(payload.email),
            hashed_password=self.get_password_hash(payload.password),
        )
        access_token = self.create_access_token(user.id)
        refresh_token = self.create_refresh_token(user.id)
        return user, access_token, refresh_token

    async def login(self, payload: LoginRequest) -> tuple[User, str, str]:
        user = await self.user_repository.get_by_email(str(payload.email))
        if not user or not self.verify_password(payload.password, user.hashed_password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        access_token = self.create_access_token(user.id)
        refresh_token = self.create_refresh_token(user.id)
        return user, access_token, refresh_token

    async def refresh(self, payload: RefreshTokenRequest) -> tuple[str, str]:
        if payload.refresh_token in self.revoked_refresh_tokens:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked")

        token_data = self.decode_token(payload.refresh_token)
        if token_data.get("type") != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
        user_id = int(token_data.get("sub"))
        access_token = self.create_access_token(user_id)
        refresh_token = self.create_refresh_token(user_id)
        return access_token, refresh_token

    async def logout(self, payload: RefreshTokenRequest) -> None:
        self.decode_token(payload.refresh_token)
        self.revoked_refresh_tokens.add(payload.refresh_token)
