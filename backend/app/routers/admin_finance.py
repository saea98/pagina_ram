from datetime import datetime
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.deps import current_user, require_csrf
from app.schemas.finance import EntryIn, FinanceMonthOut, IdOut, ProjectIn
from app.services import finance as finance_service

router = APIRouter(
    prefix="/api/v1/admin/finance",
    tags=["admin-finance"],
    dependencies=[Depends(current_user), Depends(require_csrf)],
)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def _month(value: str | None) -> str:
    if value is None:
        now = datetime.now(ZoneInfo("America/Mexico_City"))
        return f"{now.year:04d}-{now.month:02d}"
    return finance_service.parse_month(value)


@router.get("", response_model=FinanceMonthOut)
async def finance_month(
    session: SessionDep,
    month: Annotated[str | None, Query()] = None,
) -> FinanceMonthOut:
    return await finance_service.month_view(session, _month(month))


@router.post("/projects", response_model=IdOut, status_code=201)
async def create_project(body: ProjectIn, session: SessionDep) -> IdOut:
    return IdOut(id=await finance_service.create_project(session, body))


@router.delete("/projects/{project_id}", status_code=204)
async def delete_project(project_id: UUID, session: SessionDep) -> None:
    await finance_service.delete_project(session, project_id)


@router.post("/projects/{project_id}/entries", response_model=IdOut, status_code=201)
async def add_entry(project_id: UUID, body: EntryIn, session: SessionDep) -> IdOut:
    return IdOut(id=await finance_service.add_entry(session, project_id, body))


@router.delete("/entries/{entry_id}", status_code=204)
async def delete_entry(entry_id: UUID, session: SessionDep) -> None:
    await finance_service.delete_entry(session, entry_id)
