import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://wallet:wallet@localhost:5432/wallet"
)

import httpx
import pytest_asyncio
from sqlalchemy import text

from app import models  # noqa: F401
from app.db import Base, engine
from app.main import app


@pytest_asyncio.fixture(autouse=True)
async def clean_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(
            text("TRUNCATE wallets, operations, idempotency_keys CASCADE")
        )
    yield
    # каждый тест pytest-asyncio получает свой event loop; сбрасываем пул,
    # чтобы соединения не пережили закрытый loop предыдущего теста
    await engine.dispose()


@pytest_asyncio.fixture
async def client():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def make_wallet(client: httpx.AsyncClient, balance: str = "0") -> str:
    wallet_id = (await client.post("/wallets", json={})).json()["id"]
    if balance != "0":
        await client.post(f"/wallets/{wallet_id}/deposit", json={"amount": balance})
    return wallet_id
