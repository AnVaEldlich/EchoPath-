from pathlib import Path

from sqlalchemy import select, update

from echopath.core.db import SessionFactory
from echopath.modules.curriculum.loader import load_curriculum
from echopath.modules.curriculum.models import Exercise, Lesson
from echopath.modules.curriculum.service import CurriculumService, SyncReport
from tests.content_factory import lesson, write_content


async def _sync(root: Path) -> SyncReport:
    async with SessionFactory() as session:
        return await CurriculumService(session).sync(load_curriculum(root))


async def test_sync_loads_content(tmp_path: Path) -> None:
    report = await _sync(write_content(tmp_path))

    assert report.tables["lessons"] == (1, 1, 0)
    assert report.tables["exercises"] == (2, 2, 0)
    async with SessionFactory() as session:
        ids = (await session.scalars(select(Exercise.id).order_by(Exercise.position))).all()
    assert ids == ["s1-hello--1", "s1-hello--2"]


async def test_sync_twice_changes_nothing(tmp_path: Path) -> None:
    root = write_content(tmp_path)
    await _sync(root)

    report = await _sync(root)

    assert all(new == 0 and archived == 0 for _, new, archived in report.tables.values())


async def test_removed_lesson_is_archived_not_deleted(tmp_path: Path) -> None:
    await _sync(write_content(tmp_path, lessons=[lesson("s1-a"), lesson("s1-b", order=2)]))
    (tmp_path / "stages/stage-1/units/s1-intro/lessons/s1-b.yaml").unlink()

    report = await _sync(tmp_path)

    assert report.tables["lessons"] == (1, 0, 1)
    async with SessionFactory() as session:
        archived = await session.get(Lesson, "s1-b")
    assert archived is not None
    assert archived.archived_at is not None


async def test_edited_lesson_gets_a_new_version_and_keeps_media(tmp_path: Path) -> None:
    root = write_content(tmp_path)
    await _sync(root)
    async with SessionFactory() as session:
        before = (await session.get(Lesson, "s1-hello")).content_version  # type: ignore[union-attr]
        await session.execute(
            update(Exercise).where(Exercise.id == "s1-hello--1").values(media={"key": "a.ogg"})
        )
        await session.commit()

    write_content(tmp_path, lessons=[lesson(title="Hello again")])
    await _sync(root)

    async with SessionFactory() as session:
        edited = await session.get(Lesson, "s1-hello")
        exercise = await session.get(Exercise, "s1-hello--1")
    assert edited is not None and edited.content_version != before
    assert exercise is not None and exercise.media == {"key": "a.ogg"}
