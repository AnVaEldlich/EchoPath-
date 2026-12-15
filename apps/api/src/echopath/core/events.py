"""In-process domain event bus.

Modules publish events (e.g. LessonCompleted) and other modules subscribe, so no module
has to import another module's internals.

Events are published after the publisher committed its own work. A failing subscriber is
logged and does not undo or fail the publisher's request.
"""

import logging
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any

Handler = Callable[[Any], Awaitable[None]]

logger = logging.getLogger("echopath.events")


class EventBus:
    def __init__(self) -> None:
        self._handlers: defaultdict[type, list[Handler]] = defaultdict(list)

    def subscribe(self, event_type: type, handler: Handler) -> None:
        if handler not in self._handlers[event_type]:
            self._handlers[event_type].append(handler)

    async def publish(self, event: object) -> None:
        for handler in self._handlers[type(event)]:
            try:
                await handler(event)
            except Exception:
                logger.exception(
                    "event handler failed",
                    extra={
                        "fields": {"event": type(event).__name__, "handler": handler.__qualname__}
                    },
                )


bus = EventBus()
