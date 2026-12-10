import os
from datetime import date

import pytest
from app.core.config import get_settings
from app.seed.run import run_seed
from app.services.studio_ops import discount_cents, inflate_cents
from httpx import AsyncClient


def test_inflation_rounds_to_the_nearest_peso() -> None:
    assert inflate_cents(49_000, 500) == 51_500
    assert inflate_cents(49_000, 0) == 49_000
    assert inflate_cents(170_000, 1_000) == 187_000


def test_discount_is_half_up() -> None:
    assert discount_cents(1_236_500, 0) == 0
    assert discount_cents(10_000, 1_000) == 1_000
    assert discount_cents(1, 5_000) == 1


def _ensure_seed_env() -> None:
    os.environ["SEED_ADMIN_EMAIL"] = os.environ.get("SEED_ADMIN_EMAIL") or "seed@cherrystudios.test"
    os.environ["SEED_ADMIN_PASSWORD"] = (
        os.environ.get("SEED_ADMIN_PASSWORD") or "seed-local-password"
    )
    os.environ["TEMPLATE_ROOT"] = os.environ.get("TEMPLATE_ROOT") or "/seed-source"


@pytest.fixture(scope="module", autouse=True)
async def _seeded() -> None:
    _ensure_seed_env()
    get_settings.cache_clear()
    await run_seed()


def _csrf(client: AsyncClient) -> dict[str, str]:
    token = client.cookies.get("csrf_token")
    assert token
    return {"X-CSRF-Token": token}


async def test_prices_inflation_quotes_and_stock(client: AsyncClient) -> None:
    settings = get_settings()
    logged = await client.post(
        "/api/v1/auth/login",
        json={"email": settings.seed_admin_email, "password": settings.seed_admin_password},
    )
    assert logged.status_code == 200
    headers = _csrf(client)

    catalog = await client.get("/api/v1/admin/catalog", headers=headers)
    assert catalog.status_code == 200
    items = catalog.json()["items"]
    assert len(items) == 55
    recording = next(item for item in items if item["name"] == "Grabación")
    assert recording["price_n1_cents"] == 49_000
    assert recording["price_n2_cents"] == 47_000
    assert recording["price_n3_cents"] == 42_000
    arrangement = next(item for item in items if item["name"] == "Arreglo — sencillo")
    assert arrangement["price_n3_cents"] == 170_000

    quotes = await client.get("/api/v1/admin/quotes", headers=headers)
    assert quotes.status_code == 200
    body = quotes.json()
    numbers = {item["number"] for item in body["items"]}
    assert numbers == {"COT-0001", "COT-0002", "COT-0003"}
    client_row = next(item for item in body["clients"] if item["name"] == "Zorte")
    assert client_row["level"] == 3

    created = await client.post(
        "/api/v1/admin/quotes",
        headers=headers,
        json={
            "client_id": client_row["id"],
            "client_name": "Zorte",
            "project_name": "Prueba",
            "level": 3,
            "discount_percent": "0",
            "issued_on": date(2026, 12, 8).isoformat(),
            "valid_days": 15,
            "lines": [
                {
                    "service_id": arrangement["id"],
                    "name": arrangement["name"],
                    "quantity": 1,
                    "unit_cents": arrangement["price_n3_cents"],
                }
            ],
        },
    )
    assert created.status_code == 201, created.text
    saved = await client.get(f"/api/v1/admin/quotes/{created.json()['id']}", headers=headers)
    assert saved.status_code == 200
    quote = saved.json()
    assert quote["number"] == "COT-0004"
    assert quote["total_cents"] == 170_000
    assert quote["lines"][0]["service_id"] == arrangement["id"]

    inflated = await client.post(
        "/api/v1/admin/catalog/inflation",
        headers=headers,
        json={"percent": "5", "note": "Prueba", "service_ids": [recording["id"]]},
    )
    assert inflated.status_code == 204, inflated.text
    again = await client.get("/api/v1/admin/catalog", headers=headers)
    updated = next(item for item in again.json()["items"] if item["name"] == "Grabación")
    assert updated["price_n1_cents"] == 51_500
    left = next(item for item in again.json()["items"] if item["name"] == "Arreglo — sencillo")
    assert left["price_n3_cents"] == 170_000
    unchanged = await client.get(f"/api/v1/admin/quotes/{quote['id']}", headers=headers)
    assert unchanged.json()["total_cents"] == 170_000

    category = await client.post(
        "/api/v1/admin/stock/categories",
        headers=headers,
        json={"name": "Microfonía"},
    )
    assert category.status_code == 201, category.text
    stock = await client.post(
        "/api/v1/admin/stock",
        headers=headers,
        json={
            "category_id": category.json()["id"],
            "name": "Micrófono de prueba",
            "quantity": 2,
            "notes": "Estante A",
        },
    )
    assert stock.status_code == 201, stock.text
    listed = await client.get("/api/v1/admin/stock", headers=headers)
    body = listed.json()
    assert any(item["name"] == "Microfonía" for item in body["categories"])
    assert any(item["name"] == "Micrófono de prueba" for item in body["items"])
    removed = await client.delete(f"/api/v1/admin/stock/{stock.json()['id']}", headers=headers)
    assert removed.status_code == 204
