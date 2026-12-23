"""Reads and validates content/ (ADR 0007). Pure: no database, no network."""

from collections.abc import Iterable
from pathlib import Path
from typing import Any, TypeVar

import yaml
from pydantic import BaseModel, ValidationError

from echopath.modules.curriculum.content_schema import (
    Curriculum,
    DomainPackFile,
    LessonFile,
    LoadedStage,
    LoadedUnit,
    PlacementFile,
    StageFile,
    UnitFile,
)
from echopath.modules.curriculum.exercise_types import EXERCISE_TYPES, is_spoken

ModelT = TypeVar("ModelT", bound=BaseModel)


class ContentError(Exception):
    """Every problem found in content/, so authors can fix them in one pass."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__(f"{len(problems)} problem(s) in content")
        self.problems = problems


class _Reader:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.problems: list[str] = []

    def _rel(self, path: Path) -> str:
        try:
            return path.relative_to(self.root).as_posix()
        except ValueError:
            return path.as_posix()

    def report(self, path: Path, message: str) -> None:
        self.problems.append(f"{self._rel(path)}: {message}")

    def read(self, path: Path, model: type[ModelT]) -> ModelT | None:
        try:
            raw: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            self.report(path, f"cannot read YAML ({exc})")
            return None
        if not isinstance(raw, dict):
            self.report(path, "expected a mapping at the top level")
            return None
        try:
            return model.model_validate(raw)
        except ValidationError as exc:
            for error in exc.errors():
                where = ".".join(str(part) for part in error["loc"]) or "(root)"
                self.report(path, f"{where}: {error['msg']}")
            return None


def _yaml_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*.yaml") if p.is_file()) if folder.is_dir() else []


def _subfolders(folder: Path) -> list[Path]:
    return sorted(p for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []


def _check_unique(reader: _Reader, path: Path, label: str, values: Iterable[object]) -> None:
    seen: set[object] = set()
    for value in values:
        if value in seen:
            reader.report(path, f"duplicate {label} {value!r}")
        seen.add(value)


def _check_exercises(reader: _Reader, path: Path, lesson: LessonFile) -> None:
    if not any(is_spoken(exercise.type, exercise.payload) for exercise in lesson.exercises):
        # Every lesson asks the learner to speak (ADR 0013).
        reader.report(path, "exercises: a lesson needs at least one spoken exercise")
    for index, exercise in enumerate(lesson.exercises):
        schema = EXERCISE_TYPES.get(exercise.type)
        if schema is None:
            known = ", ".join(sorted(EXERCISE_TYPES))
            reader.report(path, f"exercises.{index}.type: unknown type {exercise.type!r} ({known})")
            continue
        try:
            schema.model_validate(exercise.payload)
        except ValidationError as exc:
            for error in exc.errors():
                where = ".".join(str(part) for part in error["loc"])
                prefix = f"exercises.{index}.payload" + (f".{where}" if where else "")
                reader.report(path, f"{prefix}: {error['msg']}")


def _check_payload(
    reader: _Reader, path: Path, where: str, kind: str, payload: dict[str, Any]
) -> None:
    try:
        schema = EXERCISE_TYPES[kind].model_validate(payload)
    except ValidationError as exc:
        for error in exc.errors():
            inner = ".".join(str(part) for part in error["loc"])
            reader.report(
                path, f"{where}.payload" + (f".{inner}" if inner else "") + f": {error['msg']}"
            )
        return
    if kind == "listen_and_answer" and getattr(schema, "options", None) is None:
        reader.report(path, f"{where}.payload: placement questions need options")


def _load_placement(reader: _Reader, path: Path, domain_ids: set[str]) -> PlacementFile | None:
    placement = reader.read(path, PlacementFile)
    if placement is None:
        return None
    if placement.domain != path.stem:
        reader.report(path, f"domain {placement.domain!r} must match its file name")
    if placement.domain not in domain_ids:
        reader.report(path, f"domain {placement.domain!r} has no file in domains/")
    for index, item in enumerate(placement.listening):
        _check_payload(reader, path, f"listening.{index}", item.type, item.payload)
    for index, task in enumerate(placement.speaking):
        _check_payload(reader, path, f"speaking.{index}", task.type, task.payload)
    ids = [item.id for item in placement.listening] + [task.id for task in placement.speaking]
    _check_unique(reader, path, "item id", ids)
    if not any(item.level == "B1" for item in placement.listening):
        reader.report(path, "listening: needs at least one B1 item (it decides admission)")
    return placement


def _load_unit(reader: _Reader, folder: Path, domain_ids: set[str]) -> LoadedUnit | None:
    unit_path = folder / "unit.yaml"
    unit = reader.read(unit_path, UnitFile)
    if unit is None:
        return None
    if unit.id != folder.name:
        reader.report(unit_path, f"id {unit.id!r} must match its folder name {folder.name!r}")
    if unit.domain is not None and unit.domain not in domain_ids:
        reader.report(unit_path, f"domain {unit.domain!r} has no file in domains/")

    lessons: list[LessonFile] = []
    for lesson_path in _yaml_files(folder / "lessons"):
        lesson = reader.read(lesson_path, LessonFile)
        if lesson is None:
            continue
        if lesson.id != lesson_path.stem:
            reader.report(lesson_path, f"id {lesson.id!r} must match its file name")
        _check_exercises(reader, lesson_path, lesson)
        lessons.append(lesson)
    _check_unique(reader, folder / "lessons", "lesson order", (lesson.order for lesson in lessons))
    return LoadedUnit(unit=unit, lessons=sorted(lessons, key=lambda lesson: lesson.order))


def _load_stage(reader: _Reader, folder: Path, domain_ids: set[str]) -> LoadedStage | None:
    stage_path = folder / "stage.yaml"
    stage = reader.read(stage_path, StageFile)
    if stage is None:
        return None
    if stage.id != folder.name:
        reader.report(stage_path, f"id {stage.id!r} must match its folder name {folder.name!r}")
    units = [
        unit
        for unit_folder in _subfolders(folder / "units")
        if (unit := _load_unit(reader, unit_folder, domain_ids)) is not None
    ]
    _check_unique(reader, folder / "units", "unit order", (unit.unit.order for unit in units))
    return LoadedStage(stage=stage, units=sorted(units, key=lambda unit: unit.unit.order))


def load_curriculum(root: Path) -> Curriculum:
    """Load content/ or raise ContentError listing every problem."""
    reader = _Reader(root)
    if not root.is_dir():
        raise ContentError([f"{root}: content folder not found"])

    domains: list[DomainPackFile] = []
    for path in _yaml_files(root / "domains"):
        domain = reader.read(path, DomainPackFile)
        if domain is None:
            continue
        if domain.id != path.stem:
            reader.report(path, f"id {domain.id!r} must match its file name")
        domains.append(domain)
    domain_ids = {domain.id for domain in domains}

    stages = [
        stage
        for folder in _subfolders(root / "stages")
        if (stage := _load_stage(reader, folder, domain_ids)) is not None
    ]
    stages_dir = root / "stages"
    _check_unique(reader, stages_dir, "stage order", (s.stage.order for s in stages))
    _check_unique(reader, root / "domains", "domain id", (d.id for d in domains))
    _check_unique(reader, stages_dir, "unit id", (u.unit.id for s in stages for u in s.units))
    _check_unique(
        reader,
        stages_dir,
        "lesson id",
        (lesson.id for s in stages for u in s.units for lesson in u.lessons),
    )

    placements = [
        placement
        for path in _yaml_files(root / "placement")
        if (placement := _load_placement(reader, path, domain_ids)) is not None
    ]

    if reader.problems:
        raise ContentError(reader.problems)
    return Curriculum(
        domains=sorted(domains, key=lambda domain: domain.id),
        stages=sorted(stages, key=lambda loaded: loaded.stage.order),
        placements=placements,
    )
