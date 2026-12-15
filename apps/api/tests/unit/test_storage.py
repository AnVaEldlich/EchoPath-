from urllib.parse import parse_qs, urlparse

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
