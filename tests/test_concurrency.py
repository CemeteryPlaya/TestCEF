import asyncio
from decimal import Decimal

from tests.conftest import make_wallet


async def test_concurrent_transfers_never_overdraw(client):
    # на счёте ровно на один перевод, а запускаем десять одновременно
    source = await make_wallet(client, balance="100")
    dest = await make_wallet(client)

    async def send():
        return await client.post(
            "/transfers",
            json={"from_wallet": source, "to_wallet": dest, "amount": "100"},
        )

    responses = await asyncio.gather(*[send() for _ in range(10)])
    codes = [r.status_code for r in responses]

    assert codes.count(200) == 1
    assert codes.count(422) == 9

    src_balance = Decimal((await client.get(f"/wallets/{source}")).json()["balance"])
    dst_balance = Decimal((await client.get(f"/wallets/{dest}")).json()["balance"])
    assert src_balance == Decimal("0.00")
    assert dst_balance == Decimal("100.00")


async def test_concurrent_deposits_all_apply(client):
    # пополнения не конфликтуют между собой — все двадцать должны сложиться
    wallet = await make_wallet(client)

    async def deposit():
        return await client.post(f"/wallets/{wallet}/deposit", json={"amount": "1.5"})

    await asyncio.gather(*[deposit() for _ in range(20)])

    balance = Decimal((await client.get(f"/wallets/{wallet}")).json()["balance"])
    assert balance == Decimal("30.00")
