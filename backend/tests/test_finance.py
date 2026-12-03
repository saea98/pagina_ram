from decimal import Decimal

from app.services.finance_math import (
    Movement,
    Transfer,
    included_iva,
    resico_rate,
    settle_books,
    split_book,
)

ONE_JOB = (
    "La ganancia es $30,000.00. Se aparta $3,000.00 de ahorro y lo guarda Chemita. "
    "Chemita le transfiere a Ramzy $13,280.00. "
    "Después de ISR, a Chemita le quedan $13,280.00 y a Ramzy $13,280.00. "
    "El ISR del mes es $440.00 (1.10% de lo que se cobró) y se parte en dos: "
    "Chemita $220.00 y Ramzy $220.00. Lo paga Chemita al SAT; no se descuenta otra vez "
    "al depositar."
)


def test_price_already_includes_iva() -> None:
    assert included_iva(0) == (0, 0)
    assert included_iva(1_160_000) == (160_000, 1_000_000)
    assert included_iva(4_000_000) == (551_724, 3_448_276)
    book = split_book([Movement("income", 1_160_000, "chemita")])
    assert book.iva_cents == 160_000
    assert book.after_iva_cents == 1_000_000
    assert book.profit_cents == 1_160_000


def test_resico_brackets() -> None:
    assert resico_rate(0) == Decimal(0)
    assert resico_rate(2_500_000) == Decimal("0.01")
    assert resico_rate(2_500_001) == Decimal("0.011")
    assert resico_rate(5_000_000) == Decimal("0.011")
    assert resico_rate(5_000_001) == Decimal("0.015")
    assert resico_rate(8_333_333) == Decimal("0.015")
    assert resico_rate(8_333_334) == Decimal("0.02")
    assert resico_rate(20_833_333) == Decimal("0.02")
    assert resico_rate(20_833_334) == Decimal("0.025")
    assert resico_rate(350_000_000) == Decimal("0.025")
    assert resico_rate(350_000_001) == Decimal("0.025")


def test_one_partner_collected_the_job() -> None:
    book = split_book(
        [
            Movement("income", 4_000_000, "chemita"),
            Movement("expense", 1_000_000, "chemita"),
        ]
    )
    month = settle_books([book])
    assert book.profit_cents == 3_000_000
    assert book.savings_cents == 300_000
    assert book.share_cents["chemita"] == 1_350_000
    assert book.share_cents["ramzy"] == 1_350_000
    assert month.sides["chemita"].rate_label == "1.10%"
    assert month.sides["ramzy"].rate_label == "1.10%"
    assert month.sides["chemita"].isr_cents == 22_000
    assert month.sides["ramzy"].isr_cents == 22_000
    assert month.sides["chemita"].isr_cents + month.sides["ramzy"].isr_cents == 44_000
    assert month.sides["chemita"].net_cents == 1_328_000
    assert month.sides["ramzy"].net_cents == 1_328_000
    assert month.savings_held_by == "chemita"
    assert month.transfer == Transfer("chemita", "ramzy", 1_328_000)
    assert month.summary == ONE_JOB
    assert month.warnings == ()


def test_isr_uses_the_whole_month() -> None:
    first = split_book([Movement("income", 2_000_000, "chemita")])
    second = split_book([Movement("income", 2_000_000, "chemita")])
    month = settle_books([first, second])
    assert month.sides["chemita"].rate_label == "1.10%"
    assert month.sides["chemita"].isr_cents == 22_000
    assert month.sides["ramzy"].isr_cents == 22_000
    assert month.savings_cents == 400_000
    assert month.transfer == Transfer("chemita", "ramzy", 1_778_000)


def test_both_partners_collected() -> None:
    book = split_book(
        [
            Movement("income", 2_000_000, "chemita"),
            Movement("income", 2_000_000, "ramzy"),
            Movement("expense", 400_000, "chemita"),
        ]
    )
    month = settle_books([book])
    assert month.savings_cents == 360_000
    assert month.sides["chemita"].isr_cents == 20_000
    assert month.sides["ramzy"].isr_cents == 20_000
    assert month.sides["chemita"].rate_label == "1.00%"
    assert month.transfer == Transfer("ramzy", "chemita", 380_000)
    assert month.savings_held_by == "chemita"


def test_expenses_do_not_reduce_the_isr_base() -> None:
    book = split_book(
        [
            Movement("income", 4_000_000, "chemita"),
            Movement("expense", 3_960_000, "chemita"),
        ]
    )
    month = settle_books([book])
    assert month.sides["chemita"].isr_cents + month.sides["ramzy"].isr_cents == 44_000
    assert any(item.startswith("El ISR de Chemita") for item in month.warnings)


def test_month_savings_follow_each_project() -> None:
    first = split_book([Movement("income", 333, "chemita")])
    second = split_book([Movement("income", 333, "ramzy")])
    month = settle_books([first, second])
    assert first.savings_cents == 33
    assert second.savings_cents == 33
    assert month.savings_cents == 66


def test_loss_is_split_without_savings() -> None:
    book = split_book(
        [
            Movement("income", 100_000, "chemita"),
            Movement("expense", 200_000, "chemita"),
        ]
    )
    month = settle_books([book])
    assert book.savings_cents == 0
    assert book.share_cents["chemita"] == -50_000
    assert book.share_cents["ramzy"] == -50_000
    assert month.savings_held_by is None
    assert month.transfer == Transfer("ramzy", "chemita", 50_500)
    assert month.summary.startswith("Este mes hay una pérdida de $1,000.00.")


def test_empty_month() -> None:
    month = settle_books([split_book([])])
    assert month.profit_cents == 0
    assert month.transfer is None
    assert month.summary == "Este mes todavía no hay movimientos."


def test_leftover_centavo_goes_to_chemita() -> None:
    book = split_book([Movement("income", 101, "chemita")])
    assert book.savings_cents == 10
    assert book.share_cents == {"chemita": 46, "ramzy": 45}


def test_above_the_resico_cap_keeps_the_top_rate() -> None:
    book = split_book([Movement("income", 350_000_001, "ramzy")])
    month = settle_books([book])
    assert month.sides["ramzy"].above_cap is True
    assert month.sides["ramzy"].rate_label == "2.50%"
    assert month.savings_held_by == "ramzy"
    assert any("confirma con su contador" in item for item in month.warnings)
