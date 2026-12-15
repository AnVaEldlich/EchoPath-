from typing import Annotated

from fastapi import Depends, Request

from echopath.core.clock import ClockDep
from echopath.core.db import SessionDep
from echopath.core.errors import AppError
from echopath.core.redis import RedisDep
from echopath.core.security import decode_access_token
from echopath.integrations.storage import StorageDep
from echopath.modules.identity.avatar import AvatarService
from echopath.modules.identity.schemas import UserOut
from echopath.modules.identity.service import IdentityService

ACCESS_COOKIE = "ep_access"
REFRESH_COOKIE = "ep_refresh"
# Non-secret marker readable by the web proxy to know a session may exist.
SESSION_MARKER_COOKIE = "ep_session"


def get_identity_service(session: SessionDep, redis: RedisDep) -> IdentityService:
    return IdentityService(session, redis)


IdentityServiceDep = Annotated[IdentityService, Depends(get_identity_service)]


def get_avatar_service(session: SessionDep, storage: StorageDep, clock: ClockDep) -> AvatarService:
    return AvatarService(session, storage, clock)


AvatarServiceDep = Annotated[AvatarService, Depends(get_avatar_service)]


def _token_from(request: Request) -> str | None:
    cookie = request.cookies.get(ACCESS_COOKIE)
    if cookie:
        return cookie
    scheme, _, credentials = request.headers.get("authorization", "").partition(" ")
    return credentials if scheme.lower() == "bearer" and credentials else None


async def get_current_user(request: Request, service: IdentityServiceDep) -> UserOut:
    token = _token_from(request)
    user_id = decode_access_token(token) if token else None
    user = await service.get_active_user(user_id) if user_id else None
    if user is None:
        raise AppError("not_authenticated", "Sign in to continue.", 401)
    return UserOut.model_validate(user)


CurrentUser = Annotated[UserOut, Depends(get_current_user)]
