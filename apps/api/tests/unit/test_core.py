import time

from echopath.core.events import EventBus
from echopath.core.ids import uuid7
from echopath.core.security import create_access_token, decode_access_token


def test_uuid7_has_version_7_and_sorts_by_time() -> None:
    first = uuid7()
    time.sleep(0.002)
    second = uuid7()

    assert first.version == 7
    assert first < second


def test_access_token_round_trip() -> None:
    user_id = uuid7()

    assert decode_access_token(create_access_token(user_id)) == user_id


def test_tampered_access_token_is_rejected() -> None:
    token = create_access_token(uuid7())

    assert decode_access_token(token[:-2] + "xx") is None


async def test_event_bus_delivers_to_subscribers() -> None:
    bus = EventBus()
    received: list[str] = []

    async def handler(event: str) -> None:
        received.append(event)

    bus.subscribe(str, handler)
    await bus.publish("lesson-completed")

    assert received == ["lesson-completed"]
