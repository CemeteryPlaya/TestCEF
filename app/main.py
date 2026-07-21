from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.idempotency import IdempotencyConflict
from app.routers import transfers, wallets
from app.services.transfer import InsufficientFunds, SameWalletTransfer
from app.services.wallet import WalletNotFound

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Wallet Service")

app.include_router(wallets.router)
app.include_router(transfers.router)


@app.exception_handler(WalletNotFound)
async def wallet_not_found_handler(request: Request, exc: WalletNotFound):
    return JSONResponse(
        status_code=404, content={"detail": f"wallet {exc.wallet_id} not found"}
    )


@app.exception_handler(InsufficientFunds)
async def insufficient_funds_handler(request: Request, exc: InsufficientFunds):
    return JSONResponse(
        status_code=422,
        content={"detail": f"insufficient funds in wallet {exc.wallet_id}"},
    )


@app.exception_handler(SameWalletTransfer)
async def same_wallet_handler(request: Request, exc: SameWalletTransfer):
    return JSONResponse(
        status_code=422, content={"detail": "cannot transfer to the same wallet"}
    )


@app.exception_handler(IdempotencyConflict)
async def idempotency_conflict_handler(request: Request, exc: IdempotencyConflict):
    return JSONResponse(
        status_code=422,
        content={"detail": "idempotency key already used with a different request body"},
    )


@app.get("/health")
async def health():
    return {"status": "ok"}


# монтируем в конце: API-роуты уже зарегистрированы и имеют приоритет,
# статика с html=True отдаёт консоль на "/"
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="ui")
