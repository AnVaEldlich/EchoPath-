from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Request, Response, status
from fastapi.responses import JSONResponse, RedirectResponse

from echopath.core.config import get_settings
from echopath.core.errors import AppError, error_response
from echopath.core.rate_limit import limit_per_ip, request_ip
from echopath.modules.identity.dependencies import (
    ACCESS_COOKIE,
    REFRESH_COOKIE,
    SESSION_MARKER_COOKIE,
    AccountServiceDep,
    AvatarServiceDep,
    CurrentUser,
    IdentityServiceDep,
    limit_per_user,
)
from echopath.modules.identity.schemas import (
    AvatarConfirmIn,
    AvatarUploadIn,
    AvatarUploadOut,
    ChangePasswordIn,
    DeleteAccountIn,
    LoginIn,
    RegisterIn,
    SessionOut,
    UserOut,
    UserUpdateIn,
)
from echopath.modules.identity.service import AuthResult

router = APIRouter(tags=["identity"])

REFRESH_COOKIE_PATH = "/api/v1/auth"
RefreshCookie = Annotated[str | None, Cookie(alias=REFRESH_COOKIE)]


def _start_session(response: Response, result: AuthResult) -> SessionOut:
    settings = get_settings()
    response.set_cookie(
        ACCESS_COOKIE,
        result.tokens.access,
        max_age=settings.access_token_minutes * 60,
        path="/",
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        result.tokens.refresh,
        max_age=settings.refresh_token_days * 24 * 3600,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
    )
    response.set_cookie(
        SESSION_MARKER_COOKIE,
        "1",
        max_age=settings.refresh_token_days * 24 * 3600,
        path="/",
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
    )
    return SessionOut(user=UserOut.model_validate(result.user))


def _end_session(response: Response) -> None:
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path=REFRESH_COOKIE_PATH)
    response.delete_cookie(SESSION_MARKER_COOKIE, path="/")


@router.post(
    "/auth/register",
    response_model=SessionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create an account and start a session",
    dependencies=[Depends(limit_per_ip("register"))],
)
async def register(body: RegisterIn, response: Response, service: IdentityServiceDep) -> SessionOut:
    return _start_session(response, await service.register(body))


@router.post("/auth/login", response_model=SessionOut, summary="Sign in")
async def login(
    body: LoginIn, request: Request, response: Response, service: IdentityServiceDep
) -> SessionOut:
    return _start_session(response, await service.login(body, request_ip(request)))


@router.post("/auth/refresh", response_model=SessionOut, summary="Rotate the session tokens")
async def refresh(
    response: Response, service: IdentityServiceDep, refresh_token: RefreshCookie = None
) -> SessionOut | JSONResponse:
    try:
        result = await service.refresh(refresh_token)
    except AppError as exc:
        # Clear the dead cookies so the browser stops presenting them.
        failed = error_response(exc.status_code, exc.code, exc.message, exc.details)
        _end_session(failed)
        return failed
    return _start_session(response, result)


@router.post(
    "/auth/logout", status_code=status.HTTP_204_NO_CONTENT, summary="End the current session"
)
async def logout(
    response: Response, service: IdentityServiceDep, refresh_token: RefreshCookie = None
) -> None:
    await service.logout(refresh_token)
    _end_session(response)


@router.post(
    "/auth/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Change the password and sign out other sessions",
)
async def change_password(
    body: ChangePasswordIn,
    user: CurrentUser,
    service: IdentityServiceDep,
    refresh_token: RefreshCookie = None,
) -> None:
    await service.change_password(user.id, body, refresh_token)


@router.get("/me", response_model=UserOut, summary="The signed-in user")
async def me(user: CurrentUser) -> UserOut:
    return user


@router.patch("/me", response_model=UserOut, summary="Update the signed-in user")
async def update_me(body: UserUpdateIn, user: CurrentUser, service: IdentityServiceDep) -> UserOut:
    return UserOut.model_validate(await service.update_user(user.id, body))


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete your account, progress and recordings for good",
)
async def delete_me(
    body: DeleteAccountIn, user: CurrentUser, response: Response, service: AccountServiceDep
) -> None:
    await service.delete(user.id, body.password)
    _end_session(response)


@router.post(
    "/me/avatar/uploads",
    response_model=AvatarUploadOut,
    summary="Get a short-lived URL to upload a new profile photo",
    dependencies=[Depends(limit_per_user("avatar-uploads"))],
)
async def start_avatar_upload(
    body: AvatarUploadIn, user: CurrentUser, service: AvatarServiceDep
) -> AvatarUploadOut:
    return await service.request_upload(user.id, body)


@router.put("/me/avatar", response_model=UserOut, summary="Use the uploaded photo as your avatar")
async def confirm_avatar(
    body: AvatarConfirmIn, user: CurrentUser, service: AvatarServiceDep
) -> UserOut:
    return UserOut.model_validate(await service.confirm(user.id, body.upload_id))


@router.delete("/me/avatar", response_model=UserOut, summary="Remove your profile photo")
async def remove_avatar(user: CurrentUser, service: AvatarServiceDep) -> UserOut:
    return UserOut.model_validate(await service.remove(user.id))


@router.get(
    "/me/avatar",
    status_code=status.HTTP_302_FOUND,
    response_class=RedirectResponse,
    responses={404: {"description": "No profile photo"}},
    summary="Redirect to your profile photo",
)
async def get_avatar(user: CurrentUser, service: AvatarServiceDep) -> RedirectResponse:
    url = await service.download_url(user.id)
    # The signed URL lives 15 minutes; the browser may reuse the redirect for a shorter time.
    return RedirectResponse(url, status_code=302, headers={"Cache-Control": "private, max-age=300"})
