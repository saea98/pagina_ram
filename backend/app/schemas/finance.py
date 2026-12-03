from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from app.services.finance_math import PartnerKey
from pydantic import BaseModel, ConfigDict, Field

Kind = Literal["income", "expense"]


class ProjectIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=160)
    client_name: str | None = Field(default=None, max_length=160)


class EntryIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    kind: Kind
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    occurred_on: date
    partner: PartnerKey
    concept: str = Field(min_length=1, max_length=180)


class IdOut(BaseModel):
    id: UUID


class EntryOut(BaseModel):
    id: UUID
    kind: Kind
    amount_cents: int
    iva_cents: int | None = None
    after_iva_cents: int | None = None
    occurred_on: date
    partner: PartnerKey
    concept: str


class ProjectOut(BaseModel):
    id: UUID
    name: str
    client_name: str | None
    income_cents: int
    iva_cents: int
    after_iva_cents: int
    expense_cents: int
    profit_cents: int
    savings_cents: int
    share_cents: dict[PartnerKey, int]
    entries: list[EntryOut]


class PartnerOut(BaseModel):
    key: PartnerKey
    name: str
    full_name: str


class SideOut(BaseModel):
    collected_cents: int
    expenses_cents: int
    after_iva_cents: int
    rate_label: str
    isr_cents: int
    share_cents: int
    net_cents: int
    above_cap: bool


class TransferOut(BaseModel):
    from_partner: PartnerKey
    to_partner: PartnerKey
    amount_cents: int


class SettlementOut(BaseModel):
    income_cents: int
    iva_cents: int
    after_iva_cents: int
    expense_cents: int
    profit_cents: int
    savings_cents: int
    savings_held_by: PartnerKey | None
    sides: dict[PartnerKey, SideOut]
    transfer: TransferOut | None
    summary: str
    warnings: list[str]


class FinanceMonthOut(BaseModel):
    month: str
    partners: list[PartnerOut]
    projects: list[ProjectOut]
    settlement: SettlementOut
