"""Imports every module's ORM models so Alembic and test setup see all tables."""

from echopath.core.db import Base
from echopath.modules.curriculum import models as curriculum_models
from echopath.modules.identity import models as identity_models
from echopath.modules.learning import models as learning_models
from echopath.modules.onboarding import models as onboarding_models

__all__ = ["Base", "curriculum_models", "identity_models", "learning_models", "onboarding_models"]
