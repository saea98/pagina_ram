import uuid
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal

from app.core.errors import AppError, NotFound
from app.models.enums import LedgerKind, StudioPartner
from app.models.finance import LedgerEntry, StudioProject
from app.schemas.finance import (
    EntryIn,
    EntryOut,
    FinanceMonthOut,
    Kind,
    PartnerOut,
    ProjectIn,
    ProjectOut,
    SettlementOut,
    SideOut,
    TransferOut,
)
from app.services.finance_math import (
    FULL_NAMES,
    NAMES,
    PARTNERS,
    BookSplit,
    Movement,
    PartnerKey,
    Settlement,
    included_iva,
    settle_books,
    split_book,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


def parse_month(value: str) -> str:
    parts = value.split("-")
    if len(parts) != 2 or len(parts[0]) != 4 or len(parts[1]) != 2:
        raise AppError("El mes debe ir como 2026-12.")
    year, month = parts
    if not year.isdigit() or not month.isdigit() or not 1 <= int(month) <= 12:
        raise AppError("El mes debe ir como 2026-12.")
    return value


def month_bounds(month: str) -> tuple[date, date]:
    year_text, month_text = parse_month(month).split("-")
    start = date(int(year_text), int(month_text), 1)
    if start.month == 12:
        return start, date(start.year + 1, 1, 1)
    return start, date(start.year, start.month + 1, 1)


async def month_view(session: AsyncSession, month: str) -> FinanceMonthOut:
    start, end = month_bounds(month)
    projects = list(
        await session.scalars(
            select(StudioProject)
            .where(StudioProject.deleted_at.is_(None))
            .order_by(StudioProject.name)
        )
    )
    entries = list(
        await session.scalars(
            select(LedgerEntry)
            .join(StudioProject, StudioProject.id == LedgerEntry.project_id)
            .where(
                LedgerEntry.deleted_at.is_(None),
                StudioProject.deleted_at.is_(None),
                LedgerEntry.occurred_on >= start,
                LedgerEntry.occurred_on < end,
            )
            .order_by(LedgerEntry.occurred_on, LedgerEntry.created_at)
        )
    )
    grouped: dict[uuid.UUID, list[LedgerEntry]] = {project.id: [] for project in projects}
    for entry in entries:
        grouped.setdefault(entry.project_id, []).append(entry)
    built: list[tuple[ProjectOut, BookSplit]] = []
    for project in projects:
        rows = grouped.get(project.id, [])
        book = split_book([_movement(row) for row in rows])
        built.append((_project_out(project, book, rows), book))
    built.sort(key=lambda item: (not item[0].entries, item[0].name.casefold()))
    settlement = settle_books([book for _, book in built])
    return FinanceMonthOut(
        month=month,
        partners=[
            PartnerOut(key=partner, name=NAMES[partner], full_name=FULL_NAMES[partner])
            for partner in PARTNERS
        ],
        projects=[project for project, _book in built],
        settlement=_settlement_out(settlement),
    )


async def create_project(session: AsyncSession, body: ProjectIn) -> uuid.UUID:
    row = StudioProject(name=body.name, client_name=_blank(body.client_name))
    session.add(row)
    await session.commit()
    return row.id


async def delete_project(session: AsyncSession, project_id: uuid.UUID) -> None:
    project = await _live_project(session, project_id)
    now = datetime.now(UTC)
    project.deleted_at = now
    rows = list(
        await session.scalars(
            select(LedgerEntry).where(
                LedgerEntry.project_id == project.id,
                LedgerEntry.deleted_at.is_(None),
            )
        )
    )
    for row in rows:
        row.deleted_at = now
    await session.commit()


async def add_entry(session: AsyncSession, project_id: uuid.UUID, body: EntryIn) -> uuid.UUID:
    project = await _live_project(session, project_id)
    row = LedgerEntry(
        project_id=project.id,
        kind=LedgerKind(body.kind),
        amount_cents=_cents(body.amount),
        occurred_on=body.occurred_on,
        partner=StudioPartner(body.partner),
        concept=body.concept,
    )
    session.add(row)
    await session.commit()
    return row.id


async def delete_entry(session: AsyncSession, entry_id: uuid.UUID) -> None:
    row = await session.get(LedgerEntry, entry_id)
    if row is None or row.deleted_at is not None:
        raise NotFound("No encontramos ese movimiento.")
    row.deleted_at = datetime.now(UTC)
    await session.commit()


async def _live_project(session: AsyncSession, project_id: uuid.UUID) -> StudioProject:
    row = await session.get(StudioProject, project_id)
    if row is None or row.deleted_at is not None:
        raise NotFound("No encontramos ese proyecto.")
    return row


def _blank(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    return value


def _cents(amount: Decimal) -> int:
    quantized = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    cents = int(quantized * 100)
    if cents <= 0:
        raise AppError("El monto tiene que ser mayor a cero.")
    return cents


def _movement(row: LedgerEntry) -> Movement:
    return Movement(
        kind=_kind(row.kind),
        amount_cents=row.amount_cents,
        partner=_partner(row.partner),
    )


def _kind(value: LedgerKind) -> Kind:
    if value is LedgerKind.INCOME:
        return "income"
    return "expense"


def _partner(value: StudioPartner) -> PartnerKey:
    if value is StudioPartner.CHEMITA:
        return "chemita"
    return "ramzy"


def _project_out(project: StudioProject, book: BookSplit, rows: list[LedgerEntry]) -> ProjectOut:
    return ProjectOut(
        id=project.id,
        name=project.name,
        client_name=project.client_name,
        income_cents=book.income_cents,
        iva_cents=book.iva_cents,
        after_iva_cents=book.after_iva_cents,
        expense_cents=book.expense_cents,
        profit_cents=book.profit_cents,
        savings_cents=book.savings_cents,
        share_cents={partner: book.share_cents[partner] for partner in PARTNERS},
        entries=[_entry_out(row) for row in rows],
    )


def _entry_out(row: LedgerEntry) -> EntryOut:
    iva_cents = None
    after_iva_cents = None
    if row.kind is LedgerKind.INCOME:
        iva_cents, after_iva_cents = included_iva(row.amount_cents)
    return EntryOut(
        id=row.id,
        kind=_kind(row.kind),
        amount_cents=row.amount_cents,
        iva_cents=iva_cents,
        after_iva_cents=after_iva_cents,
        occurred_on=row.occurred_on,
        partner=_partner(row.partner),
        concept=row.concept,
    )


def _settlement_out(settlement: Settlement) -> SettlementOut:
    transfer = settlement.transfer
    return SettlementOut(
        income_cents=settlement.income_cents,
        iva_cents=settlement.iva_cents,
        after_iva_cents=settlement.after_iva_cents,
        expense_cents=settlement.expense_cents,
        profit_cents=settlement.profit_cents,
        savings_cents=settlement.savings_cents,
        savings_held_by=settlement.savings_held_by,
        sides={
            partner: SideOut(
                collected_cents=settlement.sides[partner].collected_cents,
                expenses_cents=settlement.sides[partner].expenses_cents,
                after_iva_cents=settlement.sides[partner].after_iva_cents,
                rate_label=settlement.sides[partner].rate_label,
                isr_cents=settlement.sides[partner].isr_cents,
                share_cents=settlement.sides[partner].share_cents,
                net_cents=settlement.sides[partner].net_cents,
                above_cap=settlement.sides[partner].above_cap,
            )
            for partner in PARTNERS
        },
        transfer=None
        if transfer is None
        else TransferOut(
            from_partner=transfer.from_partner,
            to_partner=transfer.to_partner,
            amount_cents=transfer.amount_cents,
        ),
        summary=settlement.summary,
        warnings=list(settlement.warnings),
    )
