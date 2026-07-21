import uuid

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app import idempotency
from app.db import get_session
from app.schemas import DepositRequest, WalletCreate, WalletDetail, WalletOut
from app.services import wallet as wallet_service

router = APIRouter(prefix="/wallets", tags=["wallets"])


@router.post("", response_model=WalletOut, status_code=201)
async def create_wallet(
    payload: WalletCreate, session: AsyncSession = Depends(get_session)
):
    return await wallet_service.create_wallet(session, payload.label)


@router.get("", response_model=list[WalletOut])
async def list_wallets(session: AsyncSession = Depends(get_session)):
    return await wallet_service.list_wallets(session)


@router.post("/{wallet_id}/deposit")
async def deposit(
    wallet_id: uuid.UUID,
    payload: DepositRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
    idempotency_key: str | None = Header(default=None),
):
    async def produce() -> WalletOut:
        wallet = await wallet_service.deposit(session, wallet_id, payload.amount)
        return WalletOut.model_validate(wallet)

    return await idempotency.run(
        session, idempotency_key, await request.body(), 200, produce
    )


@router.get("/{wallet_id}", response_model=WalletDetail)
async def get_wallet(
    wallet_id: uuid.UUID,
    limit: int = Query(default=10, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
):
    wallet = await wallet_service.get_wallet(session, wallet_id)
    operations = await wallet_service.recent_operations(session, wallet_id, limit)
    return WalletDetail(
        id=wallet.id,
        balance=wallet.balance,
        label=wallet.label,
        created_at=wallet.created_at,
        operations=operations,
    )
