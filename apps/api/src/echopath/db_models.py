"""Imports every module's ORM models so Alembic and test setup see all tables."""

from echopath.core.db import Base
from echopath.modules.identity import models as identity_models

__all__ = ["Base", "identity_models"]
