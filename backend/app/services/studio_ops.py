import re
import uuid
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from app.core.errors import AppError, NotFound
from app.models.studio_ops import (
    CatalogService,
    PriceAdjustment,
    Quote,
    QuoteClient,
    QuoteLine,
    StockCategory,
    StockItem,
)
from app.schemas.studio_ops import (
    AdjustmentOut,
    ClientIn,
    ClientOut,
    ClientPatch,
    InflationIn,
    LineOut,
    QuoteIn,
    QuoteListOut,
    QuoteOut,
    ServiceIn,
    ServiceListOut,
    ServiceOut,
    ServicePatch,
    StockCategoryIn,
    StockCategoryOut,
    StockIn,
    StockListOut,
    StockOut,
    StockPatch,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

_NUMBER = re.compile(r"^COT-(\d+)$")
QUOTE_TERMS = (
    "Cotización válida por el plazo indicado. El método de pago y los plazos "
    "se estipulan en el contrato de prestación de servicios, por acuerdo del "
    "estudio y el cliente."
)


def inflate_cents(cents: int, percent_hundredths: int) -> int:
    """Sube un precio y lo deja en el peso más cercano."""
    factor = Decimal(10_000 + percent_hundredths) / Decimal(10_000)
    grown = (Decimal(cents) * factor).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    pesos = (grown / Decimal(100)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return int(pesos) * 100


def discount_cents(subtotal: int, hundredths: int) -> int:
    amount = (Decimal(subtotal) * Decimal(hundredths) / Decimal(10_000)).quantize(
        Decimal(1),
        rounding=ROUND_HALF_UP,
    )
    return int(amount)


def _blank(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip()
    return text or None


def _hundredths(percent: Decimal) -> int:
    return int((percent * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _service_out(row: CatalogService) -> ServiceOut:
    return ServiceOut(
        id=row.id,
        category=row.category,
        name=row.name,
        duration=row.duration,
        notes=row.notes,
        price_n1_cents=row.price_n1_cents,
        price_n2_cents=row.price_n2_cents,
        price_n3_cents=row.price_n3_cents,
        sort_order=row.sort_order,
    )


def _client_out(row: QuoteClient) -> ClientOut:
    return ClientOut(id=row.id, name=row.name, level=row.level)


def _price_for(service: CatalogService, level: int) -> int | None:
    if level == 1:
        return service.price_n1_cents
    if level == 2:
        return service.price_n2_cents
    return service.price_n3_cents


async def list_services(session: AsyncSession) -> ServiceListOut:
    rows = list(
        await session.scalars(
            select(CatalogService)
            .where(CatalogService.deleted_at.is_(None))
            .order_by(CatalogService.sort_order, CatalogService.name)
        )
    )
    adjustments = list(
        await session.scalars(
            select(PriceAdjustment).order_by(PriceAdjustment.created_at.desc()).limit(8)
        )
    )
    return ServiceListOut(
        items=[_service_out(row) for row in rows],
        adjustments=[
            AdjustmentOut(
                id=row.id,
                percent_hundredths=row.percent_hundredths,
                note=row.note,
                created_at=row.created_at.date(),
            )
            for row in adjustments
        ],
    )


async def create_service(session: AsyncSession, body: ServiceIn) -> uuid.UUID:
    last = await session.scalar(
        select(CatalogService.sort_order).order_by(CatalogService.sort_order.desc())
    )
    row = CatalogService(
        category=body.category,
        name=body.name,
        duration=_blank(body.duration),
        notes=_blank(body.notes),
        price_n1_cents=body.price_n1_cents,
        price_n2_cents=body.price_n2_cents,
        price_n3_cents=body.price_n3_cents,
        sort_order=(last or 0) + 1,
    )
    session.add(row)
    await session.commit()
    return row.id


async def update_service(session: AsyncSession, item_id: uuid.UUID, body: ServicePatch) -> None:
    row = await _service(session, item_id)
    data = body.model_dump(exclude_unset=True)
    for key in ("category", "name"):
        if key in data and isinstance(data[key], str):
            setattr(row, key, data[key])
    for key in ("duration", "notes"):
        if key in data:
            value = data[key]
            setattr(row, key, _blank(value) if isinstance(value, str) or value is None else None)
    for key in ("price_n1_cents", "price_n2_cents", "price_n3_cents"):
        if key in data:
            setattr(row, key, data[key])
    await session.commit()


async def delete_service(session: AsyncSession, item_id: uuid.UUID) -> None:
    row = await _service(session, item_id)
    row.deleted_at = datetime.now(UTC)
    await session.commit()


async def apply_inflation(session: AsyncSession, body: InflationIn) -> int:
    hundredths = _hundredths(body.percent)
    if hundredths <= 0:
        raise AppError("Escribe un porcentaje mayor que cero.")
    query = select(CatalogService).where(CatalogService.deleted_at.is_(None))
    if body.service_ids is not None:
        if not body.service_ids:
            raise AppError("Elige al menos un servicio.")
        query = query.where(CatalogService.id.in_(body.service_ids))
    rows = list(await session.scalars(query))
    if not rows:
        raise AppError("No hay precios a los que aplicar la inflación.")
    changed = 0
    for row in rows:
        for key in ("price_n1_cents", "price_n2_cents", "price_n3_cents"):
            current = getattr(row, key)
            if current is None:
                continue
            updated = inflate_cents(int(current), hundredths)
            if updated == int(current):
                continue
            setattr(row, key, updated)
            changed += 1
    if changed == 0:
        raise AppError("Con ese porcentaje ningún precio cambia.")
    session.add(PriceAdjustment(percent_hundredths=hundredths, note=_blank(body.note)))
    await session.commit()
    return hundredths


async def list_clients(session: AsyncSession) -> list[ClientOut]:
    rows = list(
        await session.scalars(
            select(QuoteClient).where(QuoteClient.deleted_at.is_(None)).order_by(QuoteClient.name)
        )
    )
    return [_client_out(row) for row in rows]


async def create_client(session: AsyncSession, body: ClientIn) -> uuid.UUID:
    row = QuoteClient(name=body.name, level=body.level)
    session.add(row)
    await session.commit()
    return row.id


async def update_client(session: AsyncSession, item_id: uuid.UUID, body: ClientPatch) -> None:
    row = await _client(session, item_id)
    data = body.model_dump(exclude_unset=True)
    if "name" in data and isinstance(data["name"], str):
        row.name = data["name"]
    if "level" in data and isinstance(data["level"], int):
        row.level = data["level"]
    await session.commit()


async def list_quotes(session: AsyncSession) -> QuoteListOut:
    quotes = list(
        await session.scalars(
            select(Quote)
            .where(Quote.deleted_at.is_(None))
            .order_by(Quote.issued_on.desc(), Quote.number.desc())
        )
    )
    lines = await _lines_for(session, [row.id for row in quotes])
    clients = await list_clients(session)
    return QuoteListOut(
        items=[_quote_out(row, lines.get(row.id, [])) for row in quotes],
        clients=clients,
    )


async def get_quote(session: AsyncSession, quote_id: uuid.UUID) -> QuoteOut:
    row = await _quote(session, quote_id)
    lines = await _lines_for(session, [row.id])
    return _quote_out(row, lines.get(row.id, []))


async def create_quote(session: AsyncSession, body: QuoteIn) -> uuid.UUID:
    client_name, level, client_id = await _client_snapshot(session, body)
    row = Quote(
        number=await _next_number(session),
        client_id=client_id,
        client_name=client_name,
        project_name=body.project_name,
        level=level,
        discount_hundredths=_hundredths(body.discount_percent),
        issued_on=body.issued_on,
        valid_days=body.valid_days,
        notes=_blank(body.notes),
    )
    session.add(row)
    await session.flush()
    _replace_lines(session, row.id, body)
    await session.commit()
    return row.id


async def update_quote(session: AsyncSession, quote_id: uuid.UUID, body: QuoteIn) -> None:
    row = await _quote(session, quote_id)
    client_name, level, client_id = await _client_snapshot(session, body)
    row.client_id = client_id
    row.client_name = client_name
    row.project_name = body.project_name
    row.level = level
    row.discount_hundredths = _hundredths(body.discount_percent)
    row.issued_on = body.issued_on
    row.valid_days = body.valid_days
    row.notes = _blank(body.notes)
    existing = list(await session.scalars(select(QuoteLine).where(QuoteLine.quote_id == row.id)))
    for line in existing:
        await session.delete(line)
    _replace_lines(session, row.id, body)
    await session.commit()


async def delete_quote(session: AsyncSession, quote_id: uuid.UUID) -> None:
    row = await _quote(session, quote_id)
    row.deleted_at = datetime.now(UTC)
    await session.commit()


async def list_stock(session: AsyncSession) -> StockListOut:
    categories = list(
        await session.scalars(
            select(StockCategory)
            .where(StockCategory.deleted_at.is_(None))
            .order_by(StockCategory.name)
        )
    )
    rows = list(
        await session.scalars(
            select(StockItem).where(StockItem.deleted_at.is_(None)).order_by(StockItem.name)
        )
    )
    return StockListOut(
        categories=[StockCategoryOut(id=row.id, name=row.name) for row in categories],
        items=[_stock_out(row) for row in rows],
    )


async def create_category(session: AsyncSession, body: StockCategoryIn) -> uuid.UUID:
    if await _category_taken(session, body.name):
        raise AppError("Ya hay una categoría con ese nombre.")
    row = StockCategory(name=body.name)
    session.add(row)
    await session.commit()
    return row.id


async def update_category(
    session: AsyncSession, category_id: uuid.UUID, body: StockCategoryIn
) -> None:
    row = await _category(session, category_id)
    if await _category_taken(session, body.name, row.id):
        raise AppError("Ya hay una categoría con ese nombre.")
    row.name = body.name
    await session.commit()


async def delete_category(session: AsyncSession, category_id: uuid.UUID) -> None:
    row = await _category(session, category_id)
    used = await session.scalar(
        select(StockItem.id)
        .where(StockItem.category_id == row.id, StockItem.deleted_at.is_(None))
        .limit(1)
    )
    if used is not None:
        raise AppError("Pasa los artículos a otra categoría antes de quitarla.")
    row.deleted_at = datetime.now(UTC)
    await session.commit()


async def create_stock(session: AsyncSession, body: StockIn) -> uuid.UUID:
    await _category(session, body.category_id)
    row = StockItem(
        category_id=body.category_id,
        name=body.name,
        quantity=body.quantity,
        notes=_blank(body.notes),
    )
    session.add(row)
    await session.commit()
    return row.id


async def update_stock(session: AsyncSession, item_id: uuid.UUID, body: StockPatch) -> None:
    row = await _stock(session, item_id)
    data = body.model_dump(exclude_unset=True)
    if "category_id" in data and isinstance(data["category_id"], uuid.UUID):
        await _category(session, data["category_id"])
        row.category_id = data["category_id"]
    if "name" in data and isinstance(data["name"], str):
        row.name = data["name"]
    if "quantity" in data and isinstance(data["quantity"], int):
        row.quantity = data["quantity"]
    if "notes" in data:
        value = data["notes"]
        row.notes = _blank(value) if isinstance(value, str) or value is None else None
    await session.commit()


async def delete_stock(session: AsyncSession, item_id: uuid.UUID) -> None:
    row = await _stock(session, item_id)
    row.deleted_at = datetime.now(UTC)
    await session.commit()


def price_of_level(service: CatalogService, level: int) -> int | None:
    return _price_for(service, level)


async def _client_snapshot(
    session: AsyncSession, body: QuoteIn
) -> tuple[str, int, uuid.UUID | None]:
    if body.client_id is None:
        return body.client_name, body.level, None
    client = await _client(session, body.client_id)
    return client.name, body.level, client.id


def _replace_lines(session: AsyncSession, quote_id: uuid.UUID, body: QuoteIn) -> None:
    for index, line in enumerate(body.lines):
        session.add(
            QuoteLine(
                quote_id=quote_id,
                service_id=line.service_id,
                name=line.name,
                quantity=line.quantity,
                unit_cents=line.unit_cents,
                notes=_blank(line.notes),
                sort_order=index,
            )
        )


async def _next_number(session: AsyncSession) -> str:
    numbers = list(await session.scalars(select(Quote.number)))
    highest = 0
    for number in numbers:
        match = _NUMBER.match(number)
        if match:
            highest = max(highest, int(match.group(1)))
    return f"COT-{highest + 1:04d}"


def _quote_out(row: Quote, lines: list[QuoteLine]) -> QuoteOut:
    rendered = []
    subtotal = 0
    for line in sorted(lines, key=lambda item: item.sort_order):
        line_total = line.quantity * line.unit_cents
        subtotal += line_total
        rendered.append(
            LineOut(
                id=line.id,
                service_id=line.service_id,
                name=line.name,
                quantity=line.quantity,
                unit_cents=line.unit_cents,
                notes=line.notes,
                subtotal_cents=line_total,
            )
        )
    discount = discount_cents(subtotal, row.discount_hundredths)
    return QuoteOut(
        id=row.id,
        number=row.number,
        client_id=row.client_id,
        client_name=row.client_name,
        project_name=row.project_name,
        level=row.level,
        discount_hundredths=row.discount_hundredths,
        issued_on=row.issued_on,
        valid_days=row.valid_days,
        notes=row.notes,
        lines=rendered,
        subtotal_cents=subtotal,
        discount_cents=discount,
        total_cents=subtotal - discount,
    )


async def _lines_for(
    session: AsyncSession, quote_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[QuoteLine]]:
    if not quote_ids:
        return {}
    rows = list(await session.scalars(select(QuoteLine).where(QuoteLine.quote_id.in_(quote_ids))))
    grouped: dict[uuid.UUID, list[QuoteLine]] = {}
    for row in rows:
        grouped.setdefault(row.quote_id, []).append(row)
    return grouped


def _stock_out(row: StockItem) -> StockOut:
    return StockOut(
        id=row.id,
        category_id=row.category_id,
        name=row.name,
        quantity=row.quantity,
        notes=row.notes,
    )


async def _category(session: AsyncSession, category_id: uuid.UUID) -> StockCategory:
    row = await session.get(StockCategory, category_id)
    if row is None or row.deleted_at is not None:
        raise NotFound("No encontramos esa categoría.")
    return row


async def _category_taken(
    session: AsyncSession, name: str, current: uuid.UUID | None = None
) -> bool:
    rows = list(
        await session.scalars(select(StockCategory).where(StockCategory.deleted_at.is_(None)))
    )
    folded = name.casefold()
    return any(row.id != current and row.name.casefold() == folded for row in rows)


async def _service(session: AsyncSession, item_id: uuid.UUID) -> CatalogService:
    row = await session.get(CatalogService, item_id)
    if row is None or row.deleted_at is not None:
        raise NotFound("No encontramos ese servicio.")
    return row


async def _client(session: AsyncSession, item_id: uuid.UUID) -> QuoteClient:
    row = await session.get(QuoteClient, item_id)
    if row is None or row.deleted_at is not None:
        raise NotFound("No encontramos a ese cliente.")
    return row


async def _quote(session: AsyncSession, item_id: uuid.UUID) -> Quote:
    row = await session.get(Quote, item_id)
    if row is None or row.deleted_at is not None:
        raise NotFound("No encontramos esa cotización.")
    return row


async def _stock(session: AsyncSession, item_id: uuid.UUID) -> StockItem:
    row = await session.get(StockItem, item_id)
    if row is None or row.deleted_at is not None:
        raise NotFound("No encontramos ese artículo.")
    return row
