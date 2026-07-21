import uuid
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Operation, OperationType, Wallet
from app.services.wallet import WalletNotFound


class SameWalletTransfer(Exception):
    pass


class InsufficientFunds(Exception):
    def __init__(self, wallet_id: uuid.UUID):
        self.wallet_id = wallet_id


async def transfer(
    session: AsyncSession,
    from_id: uuid.UUID,
    to_id: uuid.UUID,
    amount: Decimal,
) -> None:
    if from_id == to_id:
        raise SameWalletTransfer()

    # Берём обе строки FOR UPDATE, но всегда в порядке возрастания id.
    # Без этого встречные переводы A->B и B->A блокируют друг друга и получают deadlock.
    locked = (
        await session.scalars(
            select(Wallet.id)
            .where(Wallet.id.in_([from_id, to_id]))
            .order_by(Wallet.id)
            .with_for_update()
        )
    ).all()

    present = set(locked)
    for wid in (from_id, to_id):
        if wid not in present:
            raise WalletNotFound(wid)

    # Списание с условием balance >= amount: если гонка всё же случилась,
    # нулевой rowcount означает нехватку средств, а не молчаливый уход в минус.
    debited = await session.scalar(
        update(Wallet)
        .where(Wallet.id == from_id, Wallet.balance >= amount)
        .values(balance=Wallet.balance - amount)
        .returning(Wallet.id)
    )
    if debited is None:
        raise InsufficientFunds(from_id)

    await session.execute(
        update(Wallet)
        .where(Wallet.id == to_id)
        .values(balance=Wallet.balance + amount)
    )

    session.add_all(
        [
            Operation(
                wallet_id=from_id,
                type=OperationType.transfer_out,
                amount=amount,
                related_wallet_id=to_id,
            ),
            Operation(
                wallet_id=to_id,
                type=OperationType.transfer_in,
                amount=amount,
                related_wallet_id=from_id,
            ),
        ]
    )
