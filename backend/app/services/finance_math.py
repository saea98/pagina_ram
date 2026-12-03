"""Ganancia por proyecto, 10 % de ahorro, mitades e ISR de RESICO."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

PartnerKey = Literal["chemita", "ramzy"]
Kind = Literal["income", "expense"]

PARTNERS: tuple[PartnerKey, ...] = ("chemita", "ramzy")
NAMES: dict[PartnerKey, str] = {"chemita": "Chemita", "ramzy": "Ramzy"}
FULL_NAMES: dict[PartnerKey, str] = {
    "chemita": "Alejandro Vega",
    "ramzy": "Ramsés Jiménez",
}

SAVINGS_RATE = Decimal("0.10")
# El precio cobrado ya incluye IVA del 16 %: el impuesto es 16/116 del precio.
_IVA_INCLUDED = Decimal(16)
_IVA_GROSS = Decimal(116)
# Tabla mensual del art. 113-E LISR. La tasa aplica a todo lo cobrado del mes.
_BRACKETS: tuple[tuple[int, Decimal], ...] = (
    (2_500_000, Decimal("0.01")),
    (5_000_000, Decimal("0.011")),
    (8_333_333, Decimal("0.015")),
    (20_833_333, Decimal("0.02")),
    (350_000_000, Decimal("0.025")),
)
_CAP_CENTS = _BRACKETS[-1][0]


@dataclass(frozen=True)
class Movement:
    kind: Kind
    amount_cents: int
    partner: PartnerKey


@dataclass(frozen=True)
class BookSplit:
    income_cents: int
    expense_cents: int
    profit_cents: int
    savings_cents: int
    share_cents: Mapping[PartnerKey, int]
    collected_cents: Mapping[PartnerKey, int]
    expenses_by_partner: Mapping[PartnerKey, int]
    iva_cents: int
    after_iva_cents: int
    after_iva_by_partner: Mapping[PartnerKey, int]


@dataclass(frozen=True)
class Side:
    collected_cents: int
    expenses_cents: int
    after_iva_cents: int
    rate: Decimal
    isr_cents: int
    share_cents: int
    net_cents: int
    above_cap: bool

    @property
    def rate_label(self) -> str:
        percent = (self.rate * Decimal(100)).quantize(Decimal("0.01"))
        return f"{percent}%"


@dataclass(frozen=True)
class Transfer:
    from_partner: PartnerKey
    to_partner: PartnerKey
    amount_cents: int


@dataclass(frozen=True)
class Settlement:
    income_cents: int
    iva_cents: int
    after_iva_cents: int
    expense_cents: int
    profit_cents: int
    savings_cents: int
    savings_held_by: PartnerKey | None
    sides: Mapping[PartnerKey, Side]
    transfer: Transfer | None
    summary: str
    warnings: tuple[str, ...]


def included_iva(amount_cents: int) -> tuple[int, int]:
    """Separa el IVA de un precio que ya lo incluye y devuelve (iva, lo que queda)."""
    if amount_cents <= 0:
        return 0, 0
    iva = int(
        (Decimal(amount_cents) * _IVA_INCLUDED / _IVA_GROSS).quantize(
            Decimal(1), rounding=ROUND_HALF_UP
        )
    )
    return iva, amount_cents - iva


def resico_rate(collected_cents: int) -> Decimal:
    if collected_cents <= 0:
        return Decimal(0)
    for limit, rate in _BRACKETS:
        if collected_cents <= limit:
            return rate
    return Decimal("0.025")


def mxn(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    pesos, centavos = divmod(abs(cents), 100)
    return f"{sign}${pesos:,}.{centavos:02d}"


def split_book(movements: Sequence[Movement]) -> BookSplit:
    collected = {partner: 0 for partner in PARTNERS}
    paid = {partner: 0 for partner in PARTNERS}
    after_iva = {partner: 0 for partner in PARTNERS}
    iva_cents = 0
    for movement in movements:
        if movement.kind == "income":
            collected[movement.partner] += movement.amount_cents
            tax, remains = included_iva(movement.amount_cents)
            iva_cents += tax
            after_iva[movement.partner] += remains
        else:
            paid[movement.partner] += movement.amount_cents
    income = sum(collected.values())
    expense = sum(paid.values())
    profit = income - expense
    savings = _savings(profit)
    shares = _halves(profit - savings)
    return BookSplit(
        income_cents=income,
        expense_cents=expense,
        profit_cents=profit,
        savings_cents=savings,
        share_cents=shares,
        collected_cents=collected,
        expenses_by_partner=paid,
        iva_cents=iva_cents,
        after_iva_cents=sum(after_iva.values()),
        after_iva_by_partner=after_iva,
    )


def settle_books(books: Sequence[BookSplit]) -> Settlement:
    collected = {
        partner: sum(book.collected_cents[partner] for book in books) for partner in PARTNERS
    }
    paid = {
        partner: sum(book.expenses_by_partner[partner] for book in books) for partner in PARTNERS
    }
    income = sum(book.income_cents for book in books)
    iva = sum(book.iva_cents for book in books)
    after_iva = {
        partner: sum(book.after_iva_by_partner[partner] for book in books) for partner in PARTNERS
    }
    expense = sum(book.expense_cents for book in books)
    profit = sum(book.profit_cents for book in books)
    savings = sum(book.savings_cents for book in books)
    shares = {partner: sum(book.share_cents[partner] for book in books) for partner in PARTNERS}
    isr, rates, invoicer = _isr_plan(collected)
    sides = {
        partner: Side(
            collected_cents=collected[partner],
            expenses_cents=paid[partner],
            after_iva_cents=after_iva[partner],
            rate=rates[partner],
            isr_cents=isr[partner],
            share_cents=shares[partner],
            net_cents=shares[partner] - isr[partner],
            above_cap=collected[partner] > _CAP_CENTS,
        )
        for partner in PARTNERS
    }
    holder: PartnerKey | None
    if savings <= 0:
        holder = None
    elif collected["ramzy"] > collected["chemita"]:
        holder = "ramzy"
    else:
        holder = "chemita"
    transfer = _transfer(collected, paid, shares, savings, holder, isr, invoicer)
    warnings = _warnings(sides)
    summary = _narrate(
        income_cents=income,
        expense_cents=expense,
        profit_cents=profit,
        savings_cents=savings,
        savings_held_by=holder,
        sides=sides,
        transfer=transfer,
        invoicer=invoicer,
    )
    return Settlement(
        income_cents=income,
        iva_cents=iva,
        after_iva_cents=sum(after_iva.values()),
        expense_cents=expense,
        profit_cents=profit,
        savings_cents=savings,
        savings_held_by=holder,
        sides=sides,
        transfer=transfer,
        summary=summary,
        warnings=warnings,
    )


def _savings(profit: int) -> int:
    if profit <= 0:
        return 0
    amount = (Decimal(profit) * SAVINGS_RATE).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return int(amount)


def _halves(total: int) -> dict[PartnerKey, int]:
    # El centavo que sobra se queda con Chemita.
    ramzy = total // 2 if total >= 0 else -((-total) // 2)
    return {"chemita": total - ramzy, "ramzy": ramzy}


def _apply_rate(cents: int, rate: Decimal) -> int:
    amount = (Decimal(cents) * rate).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return int(amount)


def _isr_plan(
    collected: Mapping[PartnerKey, int],
) -> tuple[dict[PartnerKey, int], dict[PartnerKey, Decimal], PartnerKey | None]:
    """ISR de los dos. Si solo uno cobró, el impuesto es uno y se parte."""
    payers = [partner for partner in PARTNERS if collected[partner] > 0]
    if len(payers) == 1:
        invoicer = payers[0]
        other: PartnerKey = "ramzy" if invoicer == "chemita" else "chemita"
        rate = resico_rate(collected[invoicer])
        total_isr = _apply_rate(collected[invoicer], rate)
        other_isr = total_isr // 2
        return (
            {invoicer: total_isr - other_isr, other: other_isr},
            {invoicer: rate, other: rate},
            invoicer,
        )
    isr: dict[PartnerKey, int] = {}
    rates: dict[PartnerKey, Decimal] = {}
    for partner in PARTNERS:
        rate = resico_rate(collected[partner])
        rates[partner] = rate
        isr[partner] = _apply_rate(collected[partner], rate)
    return isr, rates, None


def _transfer(
    collected: Mapping[PartnerKey, int],
    paid: Mapping[PartnerKey, int],
    shares: Mapping[PartnerKey, int],
    savings: int,
    holder: PartnerKey | None,
    isr: Mapping[PartnerKey, int],
    invoicer: PartnerKey | None,
) -> Transfer | None:
    target = {partner: shares[partner] for partner in PARTNERS}
    if holder is not None:
        target[holder] += savings
    if invoicer is not None:
        other: PartnerKey = "ramzy" if invoicer == "chemita" else "chemita"
        # Quien facturó paga el ISR completo al SAT, así que retiene la parte del otro.
        target[other] -= isr[other]
        target[invoicer] += isr[other]
    held = {partner: collected[partner] - paid[partner] for partner in PARTNERS}
    delta = held["chemita"] - target["chemita"]
    if delta > 0:
        return Transfer("chemita", "ramzy", delta)
    if delta < 0:
        return Transfer("ramzy", "chemita", -delta)
    return None


def _warnings(sides: Mapping[PartnerKey, Side]) -> tuple[str, ...]:
    found: list[str] = []
    for partner in PARTNERS:
        side = sides[partner]
        name = NAMES[partner]
        if side.above_cap:
            found.append(
                f"{name} cobró más de $3,500,000.00 en el mes. RESICO tiene un tope de "
                "$3,500,000.00 al año; confirma con su contador. Aquí se usó 2.50%."
            )
        if side.isr_cents > 0 and side.isr_cents > side.share_cents:
            found.append(
                f"El ISR de {name} ({mxn(side.isr_cents)}) es mayor que su mitad "
                f"({mxn(side.share_cents)}). El impuesto se calcula sobre lo cobrado, "
                "no sobre la ganancia."
            )
    return tuple(found)


def _narrate(
    *,
    income_cents: int,
    expense_cents: int,
    profit_cents: int,
    savings_cents: int,
    savings_held_by: PartnerKey | None,
    sides: Mapping[PartnerKey, Side],
    transfer: Transfer | None,
    invoicer: PartnerKey | None,
) -> str:
    if income_cents == 0 and expense_cents == 0:
        return "Este mes todavía no hay movimientos."
    sentences: list[str] = []
    if profit_cents < 0:
        sentences.append(f"Este mes hay una pérdida de {mxn(-profit_cents)}. No se aparta ahorro.")
    elif profit_cents == 0:
        sentences.append("Ingresos y gastos de este mes quedan iguales. No se aparta ahorro.")
    else:
        holder = NAMES[savings_held_by] if savings_held_by else "el estudio"
        sentences.append(
            f"La ganancia es {mxn(profit_cents)}. "
            f"Se aparta {mxn(savings_cents)} de ahorro y lo guarda {holder}."
        )
    if transfer is None:
        sentences.append("Nadie tiene que transferirle al otro.")
    else:
        sentences.append(
            f"{NAMES[transfer.from_partner]} le transfiere a "
            f"{NAMES[transfer.to_partner]} {mxn(transfer.amount_cents)}."
        )
    chemita = sides["chemita"]
    ramzy = sides["ramzy"]
    sentences.append(
        f"Después de ISR, a Chemita le quedan {mxn(chemita.net_cents)} "
        f"y a Ramzy {mxn(ramzy.net_cents)}."
    )
    sentences.append(_tax_sentence(sides, invoicer))
    return " ".join(sentences)


def _tax_sentence(sides: Mapping[PartnerKey, Side], invoicer: PartnerKey | None) -> str:
    if invoicer is not None:
        other: PartnerKey = "ramzy" if invoicer == "chemita" else "chemita"
        total = sides[invoicer].isr_cents + sides[other].isr_cents
        if total > 0:
            return (
                f"El ISR del mes es {mxn(total)} ({sides[invoicer].rate_label} de lo que se "
                f"cobró) y se parte en dos: {NAMES[invoicer]} {mxn(sides[invoicer].isr_cents)} "
                f"y {NAMES[other]} {mxn(sides[other].isr_cents)}. Lo paga {NAMES[invoicer]} "
                "al SAT; no se descuenta otra vez al depositar."
            )
    tax_bits = [_tax_bit(partner, sides[partner]) for partner in PARTNERS]
    return f"{tax_bits[0]}; {tax_bits[1]}."


def _tax_bit(partner: PartnerKey, side: Side) -> str:
    name = NAMES[partner]
    if side.collected_cents <= 0:
        return f"{name} no paga ISR porque este mes no cobró"
    return f"{name} paga {mxn(side.isr_cents)} de ISR ({side.rate_label} de lo que cobró)"
