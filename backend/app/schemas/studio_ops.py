from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ServiceIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    category: str = Field(min_length=1, max_length=120)
    name: str = Field(min_length=1, max_length=200)
    duration: str | None = Field(default=None, max_length=120)
    notes: str | None = None
    price_n1_cents: int | None = Field(default=None, ge=0)
    price_n2_cents: int | None = Field(default=None, ge=0)
    price_n3_cents: int | None = Field(default=None, ge=0)


class ServicePatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    category: str | None = Field(default=None, min_length=1, max_length=120)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    duration: str | None = Field(default=None, max_length=120)
    notes: str | None = None
    price_n1_cents: int | None = Field(default=None, ge=0)
    price_n2_cents: int | None = Field(default=None, ge=0)
    price_n3_cents: int | None = Field(default=None, ge=0)


class ServiceOut(BaseModel):
    id: UUID
    category: str
    name: str
    duration: str | None
    notes: str | None
    price_n1_cents: int | None
    price_n2_cents: int | None
    price_n3_cents: int | None
    sort_order: int


class ServiceListOut(BaseModel):
    items: list[ServiceOut]
    adjustments: list["AdjustmentOut"]


class InflationIn(BaseModel):
    percent: Decimal = Field(gt=0, le=100)
    note: str | None = None
    service_ids: list[UUID] | None = None


class AdjustmentOut(BaseModel):
    id: UUID
    percent_hundredths: int
    note: str | None
    created_at: date


class ClientIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=160)
    level: int = Field(ge=1, le=3)


class ClientPatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=160)
    level: int | None = Field(default=None, ge=1, le=3)


class ClientOut(BaseModel):
    id: UUID
    name: str
    level: int


class LineIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    service_id: UUID | None = None
    name: str = Field(min_length=1, max_length=200)
    quantity: int = Field(ge=1, le=999)
    unit_cents: int = Field(ge=0)
    notes: str | None = None


class LineOut(BaseModel):
    id: UUID
    service_id: UUID | None
    name: str
    quantity: int
    unit_cents: int
    notes: str | None
    subtotal_cents: int


class QuoteIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    client_id: UUID | None = None
    client_name: str = Field(min_length=1, max_length=160)
    project_name: str = Field(min_length=1, max_length=160)
    level: int = Field(ge=1, le=3)
    discount_percent: Decimal = Field(default=Decimal(0), ge=0, le=100)
    issued_on: date
    valid_days: int = Field(default=15, ge=1, le=365)
    notes: str | None = None
    lines: list[LineIn] = Field(min_length=1)


class QuotePatch(QuoteIn):
    pass


class QuoteOut(BaseModel):
    id: UUID
    number: str
    client_id: UUID | None
    client_name: str
    project_name: str
    level: int
    discount_hundredths: int
    issued_on: date
    valid_days: int
    notes: str | None
    lines: list[LineOut]
    subtotal_cents: int
    discount_cents: int
    total_cents: int


class QuoteListOut(BaseModel):
    items: list[QuoteOut]
    clients: list[ClientOut]


class StockCategoryIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)


class StockCategoryOut(BaseModel):
    id: UUID
    name: str


class StockIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    category_id: UUID
    name: str = Field(min_length=1, max_length=160)
    quantity: int = Field(ge=0, le=100000)
    notes: str | None = None


class StockPatch(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    category_id: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=160)
    quantity: int | None = Field(default=None, ge=0, le=100000)
    notes: str | None = None


class StockOut(BaseModel):
    id: UUID
    category_id: UUID
    name: str
    quantity: int
    notes: str | None


class StockListOut(BaseModel):
    categories: list[StockCategoryOut]
    items: list[StockOut]


class IdOut(BaseModel):
    id: UUID
