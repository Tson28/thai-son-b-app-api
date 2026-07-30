from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, user_id: int) -> Optional[User]:
        result = await self.session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def create(self, *, email: str, hashed_password: str) -> User:
        user = User(email=email, hashed_password=hashed_password)
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def update(self, *, user_id: int, email: str | None = None, hashed_password: str | None = None) -> Optional[User]:
        user = await self.get_by_id(user_id)
        if not user:
            return None

        if email is not None:
            user.email = email
        if hashed_password is not None:
            user.hashed_password = hashed_password

        await self.session.commit()
        await self.session.refresh(user)
        return user
