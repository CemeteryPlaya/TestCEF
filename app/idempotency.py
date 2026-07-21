import hashlib
from typing import Awaitable, Callable

from fastapi import Response
from pydantic import BaseModel
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import IdempotencyKey


class IdempotencyConflict(Exception):
    """тот же ключ пришёл с другим телом запроса"""


def _fingerprint(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


async def run(
    session: AsyncSession,
    key: str | None,
    body: bytes,
    status_code: int,
    produce: Callable[[], Awaitable[BaseModel]],
) -> Response | BaseModel:
    """Выполняет операцию и, если задан ключ, делает её идемпотентной.

    Операция и запись в idempotency_keys коммитятся одной транзакцией. Повтор с тем
    же ключом упирается в уникальный индекс: работа откатывается, отдаётся сохранённый
    ответ. Конкурентный дубль блокируется на вставке ключа до коммита первого запроса —
    двойного эффекта не будет.
    """
    if key is None:
        result = await produce()
        await session.commit()
        return result

    fingerprint = _fingerprint(body)
    result = await produce()
    payload = result.model_dump_json()

    inserted = await session.scalar(
        pg_insert(IdempotencyKey)
        .values(
            key=key,
            request_fingerprint=fingerprint,
            status_code=status_code,
            response_body=payload,
        )
        .on_conflict_do_nothing(index_elements=["key"])
        .returning(IdempotencyKey.key)
    )

    if inserted is not None:
        await session.commit()
        return result

    await session.rollback()
    stored = await session.get(IdempotencyKey, key)
    if stored.request_fingerprint != fingerprint:
        raise IdempotencyConflict()
    return Response(
        content=stored.response_body,
        media_type="application/json",
        status_code=stored.status_code,
    )
