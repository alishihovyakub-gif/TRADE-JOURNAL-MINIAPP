import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from requests import RequestException

from backend.bybit_api import BybitClient
from backend.config import BYBIT_API_KEY, BYBIT_API_SECRET, BYBIT_TESTNET
from backend.database import init_db
from backend.journal import get_stats, get_trades, rebuild_journal, save_fills

app = FastAPI(title="Trade Journal Mini App")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class SyncRequest(BaseModel):
    days: int = 30


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/")
def root():
    return RedirectResponse(url="/app")


frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/app", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/sync/bybit")
def sync_bybit(payload: SyncRequest):
    if not BYBIT_API_KEY or not BYBIT_API_SECRET:
        raise HTTPException(status_code=400, detail="BYBIT_API_KEY/BYBIT_API_SECRET not set in .env")

    now_ms = int(time.time() * 1000)
    start_ms = now_ms - max(payload.days, 1) * 24 * 60 * 60 * 1000
    max_chunk_ms = 7 * 24 * 60 * 60 * 1000

    client = BybitClient(BYBIT_API_KEY, BYBIT_API_SECRET, BYBIT_TESTNET)
    try:
        fills = []
        chunk_start = start_ms
        while chunk_start < now_ms:
            chunk_end = min(chunk_start + max_chunk_ms, now_ms)
            chunk_items = client.fetch_spot_executions(start_ms=chunk_start, end_ms=chunk_end)
            fills.extend(chunk_items)
            chunk_start = chunk_end
    except RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Bybit network error: {exc}") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    inserted_fills = save_fills(fills)
    created_trades = rebuild_journal()

    return {
        "fetched_fills": len(fills),
        "inserted_fills": inserted_fills,
        "journal_trades": created_trades,
    }


@app.get("/api/trades")
def list_trades(limit: int = 200):
    return {"items": get_trades(limit=limit)}


@app.get("/api/stats")
def stats():
    return get_stats()
