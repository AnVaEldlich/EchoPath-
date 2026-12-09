from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, func, literal_column, select, true, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from echopath.modules.curriculum.models import DomainPack, Exercise, Lesson, Stage, Unit

ContentTable = type[DomainPack] | type[Stage] | type[Unit] | type[Lesson] | type[Exercise]


async def upsert(
    session: AsyncSession,
    model: ContentTable,
    rows: Sequence[dict[str, Any]],
    *,
    keep: Sequence[str] = (),
) -> int:
    """Insert or update by id and un-archive. Columns in `keep` are not overwritten.

    Returns how many rows were new.
    """
    if not rows:
        return 0
    statement = insert(model).values([{**row, "archived_at": None} for row in rows])
    skip = {"id", "created_at", *keep}
    changes = {
        column.name: statement.excluded[column.name]
        for column in model.__table__.columns
        if column.name not in skip and column.name in statement.excluded
    }
    changes["updated_at"] = func.now()
    # xmax = 0 only for rows this statement inserted (PostgreSQL detail).
    inserted = literal_column("(xmax = 0)", Boolean).label("inserted")
    result = await session.execute(
        statement.on_conflict_do_update(index_elements=["id"], set_=changes).returning(inserted)
    )
    return sum(1 for (was_inserted,) in result.all() if was_inserted)


async def archive_missing(
    session: AsyncSession, model: ContentTable, keep_ids: set[str], at: datetime
) -> int:
    statement = (
        update(model)
        .where(model.archived_at.is_(None), model.id.not_in(keep_ids) if keep_ids else true())
        .values(archived_at=at)
    )
    result = await session.execute(statement)
    return int(result.rowcount or 0)  # type: ignore[attr-defined]


async def list_domains(session: AsyncSession) -> Sequence[DomainPack]:
    statement = select(DomainPack).where(DomainPack.archived_at.is_(None)).order_by(DomainPack.id)
    return (await session.scalars(statement)).all()


async def get_domain(session: AsyncSession, domain_id: str) -> DomainPack | None:
    domain = await session.get(DomainPack, domain_id)
    return domain if domain is not None and domain.archived_at is None else None


async def list_stages(session: AsyncSession) -> Sequence[Stage]:
    statement = select(Stage).where(Stage.archived_at.is_(None)).order_by(Stage.position)
    return (await session.scalars(statement)).all()
