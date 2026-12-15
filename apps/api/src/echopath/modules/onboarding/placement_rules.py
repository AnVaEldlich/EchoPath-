"""How placement answers become a level and a starting stage (ADR 0009). Pure functions."""

from collections.abc import Iterable
from datetime import timedelta

BANDS = ("B1", "B1+", "B2", "B2+", "C1")
PASS_MARK = 0.5
NOT_ADMITTED = "A2"
RETAKE_AFTER = timedelta(days=30)

# Starting stage per result. C1 starts in Stage 5 until the C2 track opens (phase 8).
START_STAGE = {"B1": 1, "B1+": 2, "B2": 3, "B2+": 4, "C1": 5}


def placement_level(scores: Iterable[tuple[str, float]]) -> str:
    """Last band passed before the first failed one. Failing B1 means A2 (not admitted).

    `scores` are (level, score 0-1) per listening item. Bands without items are skipped.
    """
    by_band: dict[str, list[float]] = {band: [] for band in BANDS}
    for level, score in scores:
        by_band[level].append(score)
    result = NOT_ADMITTED
    for band in BANDS:
        values = by_band[band]
        if not values:
            continue
        if sum(values) / len(values) < PASS_MARK:
            break
        result = band
    return result


def is_admitted(level: str | None) -> bool:
    return level != NOT_ADMITTED


def start_stage(level: str | None) -> int:
    """Skipping the test (no level) starts at Stage 1."""
    return START_STAGE.get(level or "B1", 1)
