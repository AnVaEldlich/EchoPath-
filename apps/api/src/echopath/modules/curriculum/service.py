import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from echopath.modules.curriculum import repository
from echopath.modules.curriculum.content_schema import Curriculum, LessonFile, exercise_id
from echopath.modules.curriculum.models import DomainPack, Exercise, Lesson, Stage, Unit
from echopath.modules.curriculum.schemas import (
    DomainOut,
    ExerciseData,
    LessonDetail,
    LessonSummary,
    PlacementBank,
    PlacementItem,
    StageRef,
    StageSummary,
    TargetLevel,
    UnitSummary,
)


@dataclass(slots=True)
class SyncReport:
    """Per table: (rows in content, rows that were new, rows archived)."""

    tables: dict[str, tuple[int, int, int]] = field(default_factory=dict)

    def render(self) -> str:
        return "\n".join(
            f"{name:<13} {total:>5} in content  {new:>4} new  {archived:>4} archived"
            for name, (total, new, archived) in self.tables.items()
        )


def _exercise_data(exercise: Exercise) -> ExerciseData:
    return ExerciseData(
        id=exercise.id,
        lesson_id=exercise.lesson_id,
        position=exercise.position,
        type=exercise.type,
        payload=exercise.payload,
        media=exercise.media or {},
    )


def content_version(lesson: LessonFile) -> str:
    canonical = json.dumps(lesson.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


class CurriculumService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def sync(self, curriculum: Curriculum) -> SyncReport:
        """Make the database match content/: upsert by id, archive what disappeared."""
        now = datetime.now(UTC)
        report = SyncReport()

        placements = {p.domain: p.model_dump(mode="json") for p in curriculum.placements}
        domains = [
            {
                "id": d.id,
                "title": d.title,
                "subdomains": list(d.subdomains),
                "scenarios": [s.model_dump() for s in d.scenarios],
                "vocabulary": [v.model_dump() for v in d.vocabulary],
                "placement": placements.get(d.id),
            }
            for d in curriculum.domains
        ]
        stages = [
            {
                "id": s.id,
                "position": s.order,
                "track": s.track,
                "level": s.level,
                "title": s.title,
                "target_hours": s.target_hours,
                "checkpoint_min_score": s.checkpoint_min_score,
                "planned_lessons": s.planned_lessons,
            }
            for s in (loaded.stage for loaded in curriculum.stages)
        ]
        units = [
            {
                "id": u.unit.id,
                "stage_id": loaded.stage.id,
                "position": u.unit.order,
                "title": u.unit.title,
                "domain_id": u.unit.domain,
            }
            for loaded in curriculum.stages
            for u in loaded.units
        ]
        lessons = [
            {
                "id": lesson.id,
                "unit_id": unit.id,
                "position": lesson.order,
                "title": lesson.title,
                "kind": lesson.kind,
                "estimated_minutes": lesson.estimated_minutes,
                "xp_reward": lesson.xp_reward,
                "content_version": content_version(lesson),
            }
            for _, unit, lesson in curriculum.lessons()
        ]
        exercises = [
            {
                "id": exercise_id(lesson.id, position),
                "lesson_id": lesson.id,
                "position": position,
                "type": exercise.type,
                "payload": exercise.payload,
            }
            for _, _, lesson in curriculum.lessons()
            for position, exercise in enumerate(lesson.exercises, start=1)
        ]

        tables: list[tuple[str, repository.ContentTable, list[dict[str, Any]]]] = [
            ("domain_packs", DomainPack, domains),
            ("stages", Stage, stages),
            ("units", Unit, units),
            ("lessons", Lesson, lessons),
            ("exercises", Exercise, exercises),
        ]
        for name, model, rows in tables:
            keep = ("media",) if model is Exercise else ()
            new = await repository.upsert(self._session, model, rows, keep=keep)
            archived = await repository.archive_missing(
                self._session, model, {row["id"] for row in rows}, now
            )
            report.tables[name] = (len(rows), new, archived)
        await self._session.commit()
        return report

    async def list_domains(self) -> list[DomainOut]:
        return [DomainOut.model_validate(d) for d in await repository.list_domains(self._session)]

    async def get_domain(self, domain_id: str) -> DomainOut | None:
        domain = await repository.get_domain(self._session, domain_id)
        return DomainOut.model_validate(domain) if domain else None

    async def path(self, domain_id: str) -> list[StageSummary]:
        """Every stage in order, with the units of `domain_id` (or of every domain)."""
        lessons_by_unit: dict[str, list[LessonSummary]] = {}
        for lesson in await repository.list_lessons(self._session):
            lessons_by_unit.setdefault(lesson.unit_id, []).append(
                LessonSummary.model_validate(lesson)
            )
        units_by_stage: dict[str, list[UnitSummary]] = {}
        for unit in await repository.list_units(self._session):
            if unit.domain_id not in (None, domain_id):
                continue
            units_by_stage.setdefault(unit.stage_id, []).append(
                UnitSummary(
                    id=unit.id,
                    stage_id=unit.stage_id,
                    position=unit.position,
                    title=unit.title,
                    lessons=lessons_by_unit.get(unit.id, []),
                )
            )
        return [
            StageSummary(
                id=stage.id,
                position=stage.position,
                track=stage.track,
                level=stage.level,
                title=stage.title,
                target_hours=stage.target_hours,
                planned_lessons=stage.planned_lessons,
                units=units_by_stage.get(stage.id, []),
            )
            for stage in await repository.list_stages(self._session)
        ]

    async def get_lesson(self, lesson_id: str) -> LessonDetail | None:
        lesson = await repository.get_lesson(self._session, lesson_id)
        if lesson is None:
            return None
        unit = await repository.get_unit(self._session, lesson.unit_id)
        stage = await repository.get_stage(self._session, unit.stage_id) if unit else None
        if unit is None or stage is None:
            return None
        exercises = await repository.list_exercises(self._session, lesson.id)
        return LessonDetail(
            **LessonSummary.model_validate(lesson).model_dump(),
            unit_title=unit.title,
            stage_id=stage.id,
            stage_title=stage.title,
            exercises=[_exercise_data(exercise) for exercise in exercises],
        )

    async def get_exercise(self, exercise_id: str) -> ExerciseData | None:
        exercise = await repository.get_exercise(self._session, exercise_id)
        return _exercise_data(exercise) if exercise else None

    async def hours_to_target(self, from_stage: int = 1) -> dict[TargetLevel, int]:
        """Practice hours from the stage at position `from_stage` to the end of each track."""
        stages = [
            s for s in await repository.list_stages(self._session) if s.position >= from_stage
        ]
        c1 = sum(s.target_hours for s in stages if s.track == "c1")
        return {"C1": c1, "C2": c1 + sum(s.target_hours for s in stages if s.track == "c2")}

    async def placement_bank(self, domain_id: str) -> PlacementBank | None:
        domain = await repository.get_domain(self._session, domain_id)
        if domain is None or domain.placement is None:
            return None
        canonical = json.dumps(domain.placement, sort_keys=True, ensure_ascii=False)
        return PlacementBank(
            version=hashlib.sha256(canonical.encode()).hexdigest()[:16],
            listening=[PlacementItem(**item) for item in domain.placement["listening"]],
            speaking=[PlacementItem(level=None, **task) for task in domain.placement["speaking"]],
        )

    async def stage_at(self, position: int) -> StageRef | None:
        for stage in await repository.list_stages(self._session):
            if stage.position == position:
                return StageRef(
                    id=stage.id, position=stage.position, level=stage.level, title=stage.title
                )
        return None
