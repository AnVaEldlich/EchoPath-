from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from echopath.core.config import get_settings
from echopath.core.errors import AppError
from echopath.core.events import bus
from echopath.core.ids import uuid7
from echopath.core.rate_limit import FailureLimiter
from echopath.core.security import (
    create_access_token,
    hash_password,
    hash_token,
    new_refresh_token,
    verify_password,
)
from echopath.modules.identity import repository
from echopath.modules.identity.events import UserRegistered
from echopath.modules.identity.models import RefreshToken, User, UserStatus
from echopath.modules.identity.schemas import LoginIn, RegisterIn


@dataclass(frozen=True, slots=True)
class Tokens:
    access: str
    refresh: str


@dataclass(frozen=True, slots=True)
class AuthResult:
    user: User
    tokens: Tokens


def _invalid_session() -> AppError:
    return AppError("invalid_session", "Your session has expired. Sign in again.", 401)


class IdentityService:
    def __init__(self, session: AsyncSession, redis: "Redis") -> None:
        self._session = session
        settings = get_settings()
        self._login_limiter = FailureLimiter(
            redis,
            namespace="login",
            limit=settings.login_max_attempts,
            window_seconds=settings.login_window_seconds,
        )

    async def register(self, data: RegisterIn) -> AuthResult:
        if await repository.get_user_by_email(self._session, data.email):
            raise AppError("email_taken", "An account with this email already exists.", 409)
        user = User(
            email=data.email,
            password_hash=await hash_password(data.password),
            display_name=data.display_name,
            timezone=data.timezone,
            status=UserStatus.PENDING_PLACEMENT,
        )
        self._session.add(user)
        await self._session.flush()
        tokens = self._issue_tokens(user.id, family_id=uuid7())
        await self._session.commit()
        await bus.publish(UserRegistered(user_id=user.id, timezone=user.timezone))
        return AuthResult(user=user, tokens=tokens)

    async def login(self, data: LoginIn, client_ip: str) -> AuthResult:
        limiter_key = f"{data.email}:{client_ip}"
        await self._login_limiter.ensure_allowed(limiter_key)

        user = await repository.get_user_by_email(self._session, data.email)
        valid = await verify_password(user.password_hash if user else None, data.password)
        if user is None or not valid or user.status == UserStatus.DELETED:
            await self._login_limiter.record_failure(limiter_key)
            raise AppError("invalid_credentials", "Email or password is incorrect.", 401)

        await self._login_limiter.reset(limiter_key)
        user.last_seen_at = datetime.now(UTC)
        tokens = self._issue_tokens(user.id, family_id=uuid7())
        await self._session.commit()
        return AuthResult(user=user, tokens=tokens)

    async def refresh(self, refresh_token: str | None) -> AuthResult:
        if not refresh_token:
            raise _invalid_session()
        now = datetime.now(UTC)
        stored = await repository.get_refresh_token(self._session, hash_token(refresh_token))
        if stored is None:
            raise _invalid_session()
        if stored.revoked_at is not None:
            # A rotated token was used again: someone may have stolen it. End the whole family.
            await repository.revoke_family(self._session, stored.family_id, now)
            await self._session.commit()
            raise _invalid_session()
        user = await repository.get_user_by_id(self._session, stored.user_id)
        if stored.expires_at <= now or user is None or user.status == UserStatus.DELETED:
            raise _invalid_session()

        stored.revoked_at = now
        user.last_seen_at = now
        tokens = self._issue_tokens(user.id, family_id=stored.family_id)
        await self._session.commit()
        return AuthResult(user=user, tokens=tokens)

    async def logout(self, refresh_token: str | None) -> None:
        if not refresh_token:
            return
        stored = await repository.get_refresh_token(self._session, hash_token(refresh_token))
        if stored is not None:
            await repository.revoke_family(self._session, stored.family_id, datetime.now(UTC))
            await self._session.commit()

    async def get_active_user(self, user_id: UUID) -> User | None:
        user = await repository.get_user_by_id(self._session, user_id)
        if user is None or user.status == UserStatus.DELETED:
            return None
        return user

    def _issue_tokens(self, user_id: UUID, *, family_id: UUID) -> Tokens:
        refresh = new_refresh_token()
        self._session.add(
            RefreshToken(
                user_id=user_id,
                token_hash=hash_token(refresh),
                family_id=family_id,
                expires_at=datetime.now(UTC) + timedelta(days=get_settings().refresh_token_days),
            )
        )
        return Tokens(access=create_access_token(user_id), refresh=refresh)
