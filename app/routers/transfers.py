from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app import idempotency
from app.db import get_session
from app.schemas import TransferOut, TransferRequest
from app.services import transfer as transfer_service

router = APIRouter(prefix="/transfers", tags=["transfers"])


@router.post("")
async def create_transfer(
    payload: TransferRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
    idempotency_key: str | None = Header(default=None),
):
    async def produce() -> TransferOut:
        await transfer_service.transfer(
            session, payload.from_wallet, payload.to_wallet, payload.amount
        )
        return TransferOut(
            from_wallet=payload.from_wallet,
            to_wallet=payload.to_wallet,
            amount=payload.amount,
        )

    return await idempotency.run(
        session, idempotency_key, await request.body(), 200, produce
    )
