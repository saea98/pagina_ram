from datetime import date
from typing import Literal
from uuid import UUID

from app.models.enums import AgendaPriority, AgendaStatus
from pydantic import BaseModel, ConfigDict, Field

AgendaStatusKey = Literal["pending", "in_progress", "waiting", "done", "cancelled"]
AgendaPriorityKey = Literal["high", "medium", "low"]
AgendaFilter = Literal[
    "open",
    "all",
    "overdue",
    "pending",
    "in_progress",
    "waiting",
    "done",
    "cancelled",
]


class AgendaIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    artist_name: str = Field(min_length=1, max_length=160)
    title: str = Field(min_length=1, max_length=180)
    notes: str | None = Field(default=None, max_length=2000)
    due_on: date | None = None
    priority: AgendaPriorityKey = "medium"
    status: AgendaStatusKey = "pending"


class AgendaPatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    artist_name: str | None = Field(default=None, min_length=1, max_length=160)
    title: str | None = Field(default=None, min_length=1, max_length=180)
    notes: str | None = Field(default=None, max_length=2000)
    due_on: date | None = None
    priority: AgendaPriorityKey | None = None
    status: AgendaStatusKey | None = None


class AgendaOut(BaseModel):
    id: UUID
    artist_name: str
    title: str
    notes: str | None
    due_on: date | None
    priority: AgendaPriorityKey
    status: AgendaStatusKey
    overdue: bool


class AgendaListOut(BaseModel):
    items: list[AgendaOut]
    artists: list[str]


class IdOut(BaseModel):
    id: UUID


def priority_of(value: AgendaPriorityKey) -> AgendaPriority:
    return AgendaPriority(value)


def status_of(value: AgendaStatusKey) -> AgendaStatus:
    return AgendaStatus(value)
