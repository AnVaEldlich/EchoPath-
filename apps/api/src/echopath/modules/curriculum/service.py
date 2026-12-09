import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from echopath.modules.curriculum import repository
from echopath.modules.curriculum.content_schema import Curriculum, LessonFile, exercise_id
from echopath.modules.curriculum.models import DomainPack, Exercise, Lesson, Stage, Unit
from echopath.modules.curriculum.schemas import DomainOut, TargetLevel


@dataclass(slots=True)
class SyncReport:
    """Per table: (rows in content, rows that were new, rows archived)."""

    tables: dict[str, tuple[int, int, int]] = field(default_factory=dict)

    def render(self) -> str:
        return "\n".join(
            f"{name:<13} {total:>5} in content  {new:>4} new  {archived:>4} archived"
            for name, (total, new, archived) in self.tables.items()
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

        domains = [
            {
                "id": d.id,
                "title": d.title,
                "subdomains": list(d.subdomains),
                "scenarios": [s.model_dump() for s in d.scenarios],
                "vocabulary": [v.model_dump() for v in d.vocabulary],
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

    async def hours_to_target(self) -> dict[TargetLevel, int]:
        """Practice hours from Stage 1 to the end of each track."""
        stages = await repository.list_stages(self._session)
        c1 = sum(s.target_hours for s in stages if s.track == "c1")
        return {"C1": c1, "C2": c1 + sum(s.target_hours for s in stages if s.track == "c2")}
