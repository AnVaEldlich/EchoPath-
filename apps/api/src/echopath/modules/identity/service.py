from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from redis.asyncio import Redis
from sqlalchemy.exc import IntegrityError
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
from echopath.modules.identity.models import RefreshToken, User, UserRole, UserStatus
from echopath.modules.identity.schemas import ChangePasswordIn, LoginIn, RegisterIn, UserUpdateIn


@dataclass(frozen=True, slots=True)
class Tokens:
    access: str
    refresh: str


@dataclass(frozen=True, slots=True)
class AuthResult:
    user: User
    tokens: Tokens


def next_local_midnight(timezone: str, now: datetime) -> datetime:
    """Start of the user's next local day, in UTC."""
    zone = ZoneInfo(timezone)
    tomorrow = (now.astimezone(zone) + timedelta(days=1)).date()
    return datetime.combine(tomorrow, time.min, tzinfo=zone).astimezone(UTC)


def _apply_due_timezone(user: User, now: datetime) -> bool:
    due = user.pending_timezone_from is not None and user.pending_timezone_from <= now
    if due and user.pending_timezone:
        user.timezone = user.pending_timezone
        user.pending_timezone = None
        user.pending_timezone_from = None
    return due


def _email_taken() -> AppError:
    return AppError("email_taken", "An account with this email already exists.", 409)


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
        self._login_ip_limiter = FailureLimiter(
            redis,
            namespace="login-ip",
            limit=settings.login_ip_max_attempts,
            window_seconds=settings.login_window_seconds,
        )
        self._password_limiter = FailureLimiter(
            redis,
            namespace="password",
            limit=settings.login_max_attempts,
            window_seconds=settings.login_window_seconds,
        )

    async def register(self, data: RegisterIn) -> AuthResult:
        if await repository.get_user_by_email(self._session, data.email):
            raise _email_taken()
        user = User(
            email=data.email,
            password_hash=await hash_password(data.password),
            display_name=data.display_name,
            timezone=data.timezone,
            status=UserStatus.PENDING_PLACEMENT,
        )
        self._session.add(user)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            # Another request registered the same email in the meantime.
            await self._session.rollback()
            raise _email_taken() from exc
        tokens = self._issue_tokens(user.id, family_id=uuid7())
        await self._session.commit()
        await bus.publish(UserRegistered(user_id=user.id, timezone=user.timezone))
        return AuthResult(user=user, tokens=tokens)

    async def login(self, data: LoginIn, client_ip: str) -> AuthResult:
        # Per email and IP, so failures from one place never lock the owner out elsewhere;
        # per IP too, so one address cannot try password after password across accounts.
        limiter_key = f"{data.email}:{client_ip}"
        await self._login_ip_limiter.ensure_allowed(client_ip)
        await self._login_limiter.ensure_allowed(limiter_key)

        user = await repository.get_user_by_email(self._session, data.email)
        valid = await verify_password(user.password_hash if user else None, data.password)
        if user is None or not valid or user.status == UserStatus.DELETED:
            await self._login_limiter.record_failure(limiter_key)
            await self._login_ip_limiter.record_failure(client_ip)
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

    async def get_active_user(self, user_id: UUID, now: datetime | None = None) -> User | None:
        user = await repository.get_user_by_id(self._session, user_id)
        if user is None or user.status == UserStatus.DELETED:
            return None
        if _apply_due_timezone(user, now or datetime.now(UTC)):
            await self._session.commit()
        return user

    async def update_user(
        self, user_id: UUID, data: UserUpdateIn, now: datetime | None = None
    ) -> User:
        user = await self._require_user(user_id)
        now = now or datetime.now(UTC)
        if data.display_name is not None:
            user.display_name = data.display_name
        if data.explanation_language is not None:
            user.explanation_language = data.explanation_language
        if data.timezone is not None:
            self._change_timezone(user, data.timezone, now)
        await self._session.commit()
        return user

    async def record_placement(self, user_id: UUID, *, admitted: bool) -> None:
        """Placement finished: the learner starts learning, or is not admitted (yet).

        Does not commit: the onboarding module commits it with the placement result.
        """
        user = await self._require_user(user_id)
        user.status = UserStatus.ACTIVE if admitted else UserStatus.NOT_ADMITTED

    def _change_timezone(self, user: User, timezone: str, now: datetime) -> None:
        if timezone == user.timezone:
            user.pending_timezone = None
            user.pending_timezone_from = None
        elif user.status == UserStatus.PENDING_PLACEMENT:
            # No streak can exist before placement, so the change applies right away.
            user.timezone = timezone
            user.pending_timezone = None
            user.pending_timezone_from = None
        else:
            user.pending_timezone = timezone
            user.pending_timezone_from = next_local_midnight(user.timezone, now)

    async def change_password(
        self, user_id: UUID, data: ChangePasswordIn, refresh_token: str | None
    ) -> None:
        """Set a new password and sign out every other session (this one stays)."""
        user = await self._require_user(user_id)
        limiter_key = str(user_id)
        await self._password_limiter.ensure_allowed(limiter_key)
        if not await verify_password(user.password_hash, data.current_password):
            await self._password_limiter.record_failure(limiter_key)
            raise AppError(
                "wrong_password",
                "Your current password is incorrect.",
                400,
                {"field": "current_password"},
            )
        await self._password_limiter.reset(limiter_key)
        user.password_hash = await hash_password(data.new_password)

        current = (
            await repository.get_refresh_token(self._session, hash_token(refresh_token))
            if refresh_token
            else None
        )
        keep_family = current.family_id if current and current.user_id == user.id else None
        await repository.revoke_other_families(
            self._session, user.id, keep_family, datetime.now(UTC)
        )
        await self._session.commit()

    async def purge_expired_tokens(self, now: datetime) -> int:
        """Worker job. Revoked tokens stay until they expire: reusing one still revokes its
        family (theft detection); once expired, a token is refused anyway."""
        removed = await repository.delete_expired_tokens(self._session, now)
        await self._session.commit()
        return removed

    async def _require_user(self, user_id: UUID) -> User:
        user = await self.get_active_user(user_id)
        if user is None:
            raise AppError("not_authenticated", "Sign in to continue.", 401)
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


async def set_user_role(session: AsyncSession, email: str, role: UserRole) -> bool:
    """Grants or removes the admin role (ADR 0015). Only the command line calls this.

    Returns False when no account uses that email.
    """
    user = await repository.get_user_by_email(session, email.strip().lower())
    if user is None:
        return False
    user.role = role
    await session.commit()
    return True
