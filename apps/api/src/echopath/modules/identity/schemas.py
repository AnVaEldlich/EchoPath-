from datetime import datetime
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, EmailStr, Field, computed_field, field_validator

UserStatusValue = Literal["pending_placement", "active", "not_admitted", "deleted"]
LanguageCode = Literal["en", "es"]
UserRoleValue = Literal["learner", "admin"]


def _check_timezone(value: str) -> str:
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("Unknown time zone") from exc
    return value


def _check_display_name(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Display name cannot be blank")
    return value


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)
    timezone: str = Field(default="UTC", examples=["America/Bogota"])

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("display_name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        return _check_display_name(value)

    @field_validator("timezone")
    @classmethod
    def _valid_timezone(cls, value: str) -> str:
        return _check_timezone(value)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    display_name: str
    timezone: str
    pending_timezone: str | None = None
    pending_timezone_from: datetime | None = None
    explanation_language: LanguageCode
    status: UserStatusValue
    role: UserRoleValue = "learner"
    created_at: datetime
    avatar_updated_at: datetime | None = Field(default=None, exclude=True)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def avatar_url(self) -> str | None:
        """Stable path that redirects to the photo; the version busts the browser cache."""
        if self.avatar_updated_at is None:
            return None
        return f"/api/v1/me/avatar?v={int(self.avatar_updated_at.timestamp())}"


class UserUpdateIn(BaseModel):
    """Only the fields sent are changed."""

    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    timezone: str | None = Field(default=None, examples=["America/Bogota"])
    explanation_language: LanguageCode | None = None

    @field_validator("display_name")
    @classmethod
    def _strip_name(cls, value: str | None) -> str | None:
        return None if value is None else _check_display_name(value)

    @field_validator("timezone")
    @classmethod
    def _valid_timezone(cls, value: str | None) -> str | None:
        return None if value is None else _check_timezone(value)


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class DeleteAccountIn(BaseModel):
    password: str = Field(min_length=1, max_length=128)


class SessionOut(BaseModel):
    user: UserOut


AvatarContentType = Literal["image/webp", "image/jpeg", "image/png"]


class AvatarUploadIn(BaseModel):
    content_type: AvatarContentType
    size_bytes: int = Field(gt=0)


class AvatarUploadOut(BaseModel):
    """Send `file` to `upload_url` with a PUT and these headers, then confirm with `upload_id`."""

    upload_id: UUID
    upload_url: str
    headers: dict[str, str]


class AvatarConfirmIn(BaseModel):
    upload_id: UUID
