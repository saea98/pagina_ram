from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.deps import current_user, require_csrf
from app.schemas.studio_ops import (
    ClientIn,
    ClientOut,
    ClientPatch,
    IdOut,
    InflationIn,
    QuoteIn,
    QuoteListOut,
    QuoteOut,
    ServiceIn,
    ServiceListOut,
    ServicePatch,
    StockCategoryIn,
    StockIn,
    StockListOut,
    StockPatch,
)
from app.services import studio_ops

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["admin-studio"],
    dependencies=[Depends(current_user), Depends(require_csrf)],
)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("/catalog", response_model=ServiceListOut)
async def list_catalog(session: SessionDep) -> ServiceListOut:
    return await studio_ops.list_services(session)


@router.post("/catalog", response_model=IdOut, status_code=201)
async def create_catalog_item(body: ServiceIn, session: SessionDep) -> IdOut:
    return IdOut(id=await studio_ops.create_service(session, body))


@router.post("/catalog/inflation", status_code=204)
async def apply_inflation(body: InflationIn, session: SessionDep) -> None:
    await studio_ops.apply_inflation(session, body)


@router.patch("/catalog/{item_id}", status_code=204)
async def update_catalog_item(item_id: UUID, body: ServicePatch, session: SessionDep) -> None:
    await studio_ops.update_service(session, item_id, body)


@router.delete("/catalog/{item_id}", status_code=204)
async def delete_catalog_item(item_id: UUID, session: SessionDep) -> None:
    await studio_ops.delete_service(session, item_id)


@router.get("/clients", response_model=list[ClientOut])
async def list_clients(session: SessionDep) -> list[ClientOut]:
    return await studio_ops.list_clients(session)


@router.post("/clients", response_model=IdOut, status_code=201)
async def create_client(body: ClientIn, session: SessionDep) -> IdOut:
    return IdOut(id=await studio_ops.create_client(session, body))


@router.patch("/clients/{item_id}", status_code=204)
async def update_client(item_id: UUID, body: ClientPatch, session: SessionDep) -> None:
    await studio_ops.update_client(session, item_id, body)


@router.get("/quotes", response_model=QuoteListOut)
async def list_quotes(session: SessionDep) -> QuoteListOut:
    return await studio_ops.list_quotes(session)


@router.post("/quotes", response_model=IdOut, status_code=201)
async def create_quote(body: QuoteIn, session: SessionDep) -> IdOut:
    return IdOut(id=await studio_ops.create_quote(session, body))


@router.get("/quotes/{quote_id}", response_model=QuoteOut)
async def get_quote(quote_id: UUID, session: SessionDep) -> QuoteOut:
    return await studio_ops.get_quote(session, quote_id)


@router.put("/quotes/{quote_id}", status_code=204)
async def update_quote(quote_id: UUID, body: QuoteIn, session: SessionDep) -> None:
    await studio_ops.update_quote(session, quote_id, body)


@router.delete("/quotes/{quote_id}", status_code=204)
async def delete_quote(quote_id: UUID, session: SessionDep) -> None:
    await studio_ops.delete_quote(session, quote_id)


@router.get("/stock", response_model=StockListOut)
async def list_stock(session: SessionDep) -> StockListOut:
    return await studio_ops.list_stock(session)


@router.post("/stock/categories", response_model=IdOut, status_code=201)
async def create_category(body: StockCategoryIn, session: SessionDep) -> IdOut:
    return IdOut(id=await studio_ops.create_category(session, body))


@router.patch("/stock/categories/{category_id}", status_code=204)
async def update_category(category_id: UUID, body: StockCategoryIn, session: SessionDep) -> None:
    await studio_ops.update_category(session, category_id, body)


@router.delete("/stock/categories/{category_id}", status_code=204)
async def delete_category(category_id: UUID, session: SessionDep) -> None:
    await studio_ops.delete_category(session, category_id)


@router.post("/stock", response_model=IdOut, status_code=201)
async def create_stock(body: StockIn, session: SessionDep) -> IdOut:
    return IdOut(id=await studio_ops.create_stock(session, body))


@router.patch("/stock/{item_id}", status_code=204)
async def update_stock(item_id: UUID, body: StockPatch, session: SessionDep) -> None:
    await studio_ops.update_stock(session, item_id, body)


@router.delete("/stock/{item_id}", status_code=204)
async def delete_stock(item_id: UUID, session: SessionDep) -> None:
    await studio_ops.delete_stock(session, item_id)
