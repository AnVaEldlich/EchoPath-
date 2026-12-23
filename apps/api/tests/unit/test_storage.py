from urllib.parse import parse_qs, urlparse

import pytest
from botocore.stub import Stubber

from echopath.integrations.storage.s3 import S3Storage


def _storage() -> S3Storage:
    return S3Storage(
        endpoint_url="http://localhost:9000",
        bucket="echopath-audio",
        access_key_id="test-key",
        secret_access_key="test-secret",
        region="auto",
    )


def test_upload_url_signs_the_type_and_the_size() -> None:
    presigned = _storage().presign_upload(
        "users/u1/recordings/r1", content_type="audio/webm", size=1234, expires_in=600
    )

    url = urlparse(presigned.url)
    query = parse_qs(url.query)
    assert url.path == "/echopath-audio/users/u1/recordings/r1"
    assert query["X-Amz-Expires"] == ["600"]
    signed = query["X-Amz-SignedHeaders"][0].split(";")
    assert "content-type" in signed
    assert "content-length" in signed
    assert presigned.headers == {"Content-Type": "audio/webm"}


def test_download_url_can_force_a_download_with_a_safe_filename() -> None:
    url = _storage().presign_download(
        "users/u1/recordings/r1",
        expires_in=300,
        content_type="audio/webm",
        filename="echopath-2026-12-14-ñandú.webm",
    )

    query = parse_qs(urlparse(url).query)
    assert query["response-content-type"] == ["audio/webm"]
    assert query["response-content-disposition"] == [
        "attachment; filename*=UTF-8''echopath-2026-12-14-%C3%B1and%C3%BA.webm"
    ]


async def test_deleting_a_folder_lists_every_page_then_deletes() -> None:
    storage = _storage()
    client = storage._client
    bucket = "echopath-audio"
    with Stubber(client) as stub:
        stub.add_response(
            "list_objects_v2",
            {
                "Contents": [{"Key": "users/u1/a"}],
                "IsTruncated": True,
                "NextContinuationToken": "t",
            },
            {"Bucket": bucket, "Prefix": "users/u1/"},
        )
        stub.add_response(
            "list_objects_v2",
            {"Contents": [{"Key": "users/u1/b"}], "IsTruncated": False},
            {"Bucket": bucket, "Prefix": "users/u1/", "ContinuationToken": "t"},
        )
        stub.add_response(
            "delete_objects",
            {},
            {
                "Bucket": bucket,
                "Delete": {
                    "Objects": [{"Key": "users/u1/a"}, {"Key": "users/u1/b"}],
                    "Quiet": True,
                },
            },
        )

        assert await storage.delete_prefix("users/u1/") == 2
        stub.assert_no_pending_responses()


async def test_a_folder_prefix_must_end_with_a_slash() -> None:
    with pytest.raises(ValueError):
        await _storage().delete_prefix("users/u1")


async def test_folders_are_the_names_under_the_prefix() -> None:
    storage = _storage()
    with Stubber(storage._client) as stub:
        stub.add_response(
            "list_objects_v2",
            {"CommonPrefixes": [{"Prefix": "users/u1/"}, {"Prefix": "users/u2/"}]},
            {"Bucket": "echopath-audio", "Prefix": "users/", "Delimiter": "/"},
        )

        assert await storage.list_folders("users/") == ["u1", "u2"]
