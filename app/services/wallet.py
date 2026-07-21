import uuid
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Operation, OperationType, Wallet


class WalletNotFound(Exception):
    def __init__(self, wallet_id: uuid.UUID):
        self.wallet_id = wallet_id


async def create_wallet(session: AsyncSession, label: str | None) -> Wallet:
    wallet = Wallet(label=label)
    session.add(wallet)
    await session.commit()
    await session.refresh(wallet)
    return wallet


async def list_wallets(session: AsyncSession) -> list[Wallet]:
    result = await session.scalars(select(Wallet).order_by(Wallet.created_at.desc()))
    return list(result)


async def get_wallet(session: AsyncSession, wallet_id: uuid.UUID) -> Wallet:
    wallet = await session.get(Wallet, wallet_id)
    if wallet is None:
        raise WalletNotFound(wallet_id)
    return wallet


async def deposit(
    session: AsyncSession, wallet_id: uuid.UUID, amount: Decimal
) -> Wallet:
    # атомарный инкремент — параллельные пополнения не теряют друг друга,
    # блокировать строку заранее не нужно
    balance = await session.scalar(
        update(Wallet)
        .where(Wallet.id == wallet_id)
        .values(balance=Wallet.balance + amount)
        .returning(Wallet.balance)
    )
    if balance is None:
        raise WalletNotFound(wallet_id)

    session.add(
        Operation(wallet_id=wallet_id, type=OperationType.deposit, amount=amount)
    )
    return await get_wallet(session, wallet_id)


async def recent_operations(
    session: AsyncSession, wallet_id: uuid.UUID, limit: int
) -> list[Operation]:
    result = await session.scalars(
        select(Operation)
        .where(Operation.wallet_id == wallet_id)
        .order_by(Operation.created_at.desc(), Operation.id.desc())
        .limit(limit)
    )
    return list(result)
