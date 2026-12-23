"""Helpers for the personal data export: each module turns its own rows into plain dicts."""

from collections.abc import Collection, Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import inspect, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

# The owner is implied by the export itself.
_ALWAYS_HIDDEN = frozenset({"user_id"})


def columns(row: object, *, hide: Collection[str] = ()) -> dict[str, Any]:
    """The row's mapped columns, without `user_id` and the names in `hide`."""
    return {
        attr.key: getattr(row, attr.key)
        for attr in inspect(row).mapper.column_attrs
        if attr.key not in _ALWAYS_HIDDEN and attr.key not in hide
    }


async def rows_for_user[Row](
    session: AsyncSession,
    model: type[Row],
    user_id: UUID,
    *,
    order_by: InstrumentedAttribute[Any] | None = None,
) -> Sequence[Row]:
    owner: InstrumentedAttribute[UUID] = getattr(model, "user_id")  # noqa: B009
    query = select(model).where(owner == user_id)
    if order_by is not None:
        query = query.order_by(order_by)
    return (await session.execute(query)).scalars().all()
