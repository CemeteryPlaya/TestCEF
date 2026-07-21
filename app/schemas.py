import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

# суммы валидируем здесь один раз: положительные, не более двух знаков после запятой.
# Decimal, а не float — pydantic парсит JSON-число в Decimal без промежуточного float.
Amount = Annotated[Decimal, Field(gt=0, max_digits=20, decimal_places=2)]


class WalletCreate(BaseModel):
    label: str | None = Field(default=None, max_length=255)


class DepositRequest(BaseModel):
    amount: Amount


class TransferRequest(BaseModel):
    from_wallet: uuid.UUID
    to_wallet: uuid.UUID
    amount: Amount


class OperationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: str
    amount: Decimal
    related_wallet_id: uuid.UUID | None
    created_at: datetime


class WalletOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    balance: Decimal
    label: str | None
    created_at: datetime


class WalletDetail(WalletOut):
    operations: list[OperationOut]


class TransferOut(BaseModel):
    from_wallet: uuid.UUID
    to_wallet: uuid.UUID
    amount: Decimal
