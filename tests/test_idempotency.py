import asyncio
from decimal import Decimal

from tests.conftest import make_wallet


async def test_repeated_deposit_applies_once(client):
    wallet = await make_wallet(client)
    headers = {"Idempotency-Key": "deposit-once"}

    first = await client.post(
        f"/wallets/{wallet}/deposit", json={"amount": "40"}, headers=headers
    )
    second = await client.post(
        f"/wallets/{wallet}/deposit", json={"amount": "40"}, headers=headers
    )

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()

    balance = Decimal((await client.get(f"/wallets/{wallet}")).json()["balance"])
    assert balance == Decimal("40.00")


async def test_concurrent_same_key_applies_once(client):
    wallet = await make_wallet(client)
    headers = {"Idempotency-Key": "race-key"}

    async def send():
        return await client.post(
            f"/wallets/{wallet}/deposit", json={"amount": "40"}, headers=headers
        )

    await asyncio.gather(*[send() for _ in range(5)])

    balance = Decimal((await client.get(f"/wallets/{wallet}")).json()["balance"])
    assert balance == Decimal("40.00")


async def test_same_key_different_body_rejected(client):
    wallet = await make_wallet(client)
    headers = {"Idempotency-Key": "strict"}

    await client.post(
        f"/wallets/{wallet}/deposit", json={"amount": "10"}, headers=headers
    )
    mismatch = await client.post(
        f"/wallets/{wallet}/deposit", json={"amount": "20"}, headers=headers
    )
    assert mismatch.status_code == 422


async def test_transfer_is_idempotent(client):
    source = await make_wallet(client, balance="100")
    dest = await make_wallet(client)
    headers = {"Idempotency-Key": "transfer-once"}
    body = {"from_wallet": source, "to_wallet": dest, "amount": "30"}

    first = await client.post("/transfers", json=body, headers=headers)
    second = await client.post("/transfers", json=body, headers=headers)

    assert first.json() == second.json()
    src_balance = Decimal((await client.get(f"/wallets/{source}")).json()["balance"])
    assert src_balance == Decimal("70.00")
