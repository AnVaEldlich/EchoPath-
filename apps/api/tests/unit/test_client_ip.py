import pytest

from echopath.core.rate_limit import client_ip


@pytest.mark.parametrize(
    ("hops", "forwarded", "peer", "expected"),
    [
        (0, "9.9.9.9", "10.0.0.1", "10.0.0.1"),  # no trusted proxy: the header is ignored
        (1, None, "10.0.0.1", "10.0.0.1"),
        (1, "1.1.1.1", "10.0.0.1", "1.1.1.1"),
        (1, "6.6.6.6, 1.1.1.1", "10.0.0.1", "1.1.1.1"),  # a spoofed left value is skipped
        (2, "6.6.6.6, 1.1.1.1, 76.76.21.21", "10.0.0.1", "1.1.1.1"),
        (2, "76.76.21.21", "10.0.0.1", "76.76.21.21"),  # fewer hops than expected
        (1, " , ", "10.0.0.1", "10.0.0.1"),
    ],
)
def test_client_ip_trusts_only_the_configured_proxies(
    hops: int, forwarded: str | None, peer: str, expected: str
) -> None:
    assert client_ip(forwarded, peer, trusted_hops=hops) == expected
