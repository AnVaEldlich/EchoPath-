"""Builds small content/ trees on disk for loader and sync tests."""

from pathlib import Path
from typing import Any

import yaml

DOMAIN: dict[str, Any] = {
    "id": "it",
    "title": "Information Technology",
    "subdomains": ["backend", "frontend"],
}


def stage(order: int = 1, track: str = "c1", hours: int = 25, planned: int = 10) -> dict[str, Any]:
    return {
        "id": f"stage-{order}",
        "order": order,
        "track": track,
        "level": "B1",
        "title": f"Stage {order}",
        "target_hours": hours,
        "checkpoint_min_score": 2.0,
        "planned_lessons": planned,
    }


def lesson(lesson_id: str = "s1-hello", order: int = 1, **overrides: Any) -> dict[str, Any]:
    return {
        "id": lesson_id,
        "order": order,
        "title": "Hello",
        "estimated_minutes": 6,
        "xp_reward": 10,
        "exercises": [
            {
                "type": "listen_and_repeat",
                "payload": {"audio": {"text": "Hello team.", "voice": "en-US-AvaNeural"}},
            },
            {"type": "speak_prompt", "payload": {"prompt": "Introduce yourself."}},
        ],
        **overrides,
    }


def _choice(item_id: str, level: str, answer: int = 0) -> dict[str, Any]:
    return {
        "id": item_id,
        "level": level,
        "type": "listen_and_answer",
        "payload": {
            "audio": {"text": f"Item {item_id}.", "voice": "en-US-AvaNeural"},
            "question": "Which one?",
            "options": ["Right", "Wrong", "Also wrong"],
            "answer_index": answer,
        },
    }


def placement() -> dict[str, Any]:
    """Two choice items per band from B1 to B2+, one dictation at C1, one spoken task."""
    listening = [
        _choice(f"{band.lower().replace('+', 'p')}-{n}", band)
        for band in ("B1", "B1+", "B2", "B2+")
        for n in (1, 2)
    ]
    listening.append(
        {
            "id": "c1-dictation",
            "level": "C1",
            "type": "dictation",
            "payload": {
                "audio": {"text": "Ship it on Friday.", "voice": "en-US-AvaNeural"},
                "accept": ["Ship it on Friday."],
            },
        }
    )
    return {
        "domain": "it",
        "listening": listening,
        "speaking": [
            {"id": "speak-job", "type": "speak_prompt", "payload": {"prompt": "Your job?"}}
        ],
    }


def _dump(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def write_content(
    root: Path,
    *,
    stages: list[dict[str, Any]] | None = None,
    lessons: list[dict[str, Any]] | None = None,
    unit: dict[str, Any] | None = None,
    placement_test: dict[str, Any] | None = None,
) -> Path:
    """One domain, the given stages, and one unit with `lessons` inside the first stage."""
    _dump(root / "domains" / "it.yaml", DOMAIN)
    stages = stages if stages is not None else [stage()]
    for data in stages:
        _dump(root / "stages" / data["id"] / "stage.yaml", data)
    unit = unit or {"id": "s1-intro", "order": 1, "title": "Intro", "domain": "it"}
    unit_dir = root / "stages" / stages[0]["id"] / "units" / unit["id"]
    _dump(unit_dir / "unit.yaml", unit)
    for data in lessons if lessons is not None else [lesson()]:
        _dump(unit_dir / "lessons" / f"{data['id']}.yaml", data)
    if placement_test is not None:
        _dump(root / "placement" / f"{placement_test['domain']}.yaml", placement_test)
    return root


def add_unit(
    root: Path, stage_id: str, unit: dict[str, Any], lessons: list[dict[str, Any]]
) -> None:
    """Another unit, in any stage of a tree made by `write_content`."""
    unit_dir = root / "stages" / stage_id / "units" / unit["id"]
    _dump(unit_dir / "unit.yaml", unit)
    for data in lessons:
        _dump(unit_dir / "lessons" / f"{data['id']}.yaml", data)
