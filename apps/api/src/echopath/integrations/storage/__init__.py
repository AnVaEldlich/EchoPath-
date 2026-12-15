from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from echopath.core.config import get_settings
from echopath.core.errors import AppError
from echopath.integrations.storage.port import PresignedUpload, StoragePort, StoredObject
from echopath.integrations.storage.s3 import S3Storage

__all__ = ["PresignedUpload", "StorageDep", "StoragePort", "StoredObject", "get_storage"]


@lru_cache
def _s3_storage() -> StoragePort | None:
    settings = get_settings()
    if not settings.s3_access_key_id or not settings.s3_secret_access_key:
        return None
    return S3Storage(
        endpoint_url=settings.s3_endpoint_url,
        bucket=settings.s3_bucket,
        access_key_id=settings.s3_access_key_id,
        secret_access_key=settings.s3_secret_access_key,
        region=settings.s3_region,
    )


def get_storage() -> StoragePort:
    storage = _s3_storage()
    if storage is None:
        raise AppError("storage_unavailable", "File storage is not configured.", 503)
    return storage


StorageDep = Annotated[StoragePort, Depends(get_storage)]
