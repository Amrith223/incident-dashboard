import asyncio
import uuid
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from collections import deque
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.models import Signal, RCARequest
from app.dynamo import (
    create_work_item, store_signal,
    get_work_item, get_all_work_items,
    get_signals_for_work_item,
)
from app.workflow import transition_state, close_with_rca

# ── In-memory queue (burst protection) ──────────────────────────────
signal_queue = deque(maxlen=100_000)

# ── Debounce tracker ─────────────────────────────────────────────────
active_windows: dict = {}
DEBOUNCE_SECONDS = 10

async def get_or_create_work_item(component_id: str) -> str:
    now = time.time()
    entry = active_windows.get(component_id)
    if entry and entry["expires_at"] > now:
        return entry["work_item_id"]
    new_id     = str(uuid.uuid4())
    start_time = datetime.now(timezone.utc).isoformat()
    active_windows[component_id] = {
        "work_item_id": new_id,
        "expires_at":   now + DEBOUNCE_SECONDS,
    }
    await create_work_item(new_id, component_id, start_time)
    return new_id

async def worker_loop():
    """Async background worker — drains queue and writes to DynamoDB."""
    print("Async worker started")
    while True:
        if signal_queue:
            signal      = signal_queue.popleft()
            component_id = signal.get("component_id")
            work_item_id = await get_or_create_work_item(component_id)
            await store_signal(
                signal_id=str(uuid.uuid4()),
                component_id=component_id,
                work_item_id=work_item_id,
                payload=signal,
            )
        else:
            await asyncio.sleep(0.01)

# ── App startup ───────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    asyncio.create_task(worker_loop())
    yield

app = FastAPI(lifespan=lifespan)

# Allow React (port 3000) to call this backend (port 8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Endpoints ─────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "queue_size": len(signal_queue)}

@app.post("/api/signals", status_code=202)
async def ingest_signal(signal: Signal):
    signal_queue.append(signal.model_dump())
    return {"status": "accepted", "queue_size": len(signal_queue)}

@app.get("/work-items")
async def list_work_items():
    items    = await get_all_work_items()
    priority = {"OPEN": 0, "INVESTIGATING": 1, "RESOLVED": 2, "CLOSED": 3}
    items.sort(key=lambda x: priority.get(x.get("status", "OPEN"), 99))
    return items

@app.get("/work-items/{work_item_id}")
async def get_work_item_detail(work_item_id: str):
    item    = await get_work_item(work_item_id)
    signals = await get_signals_for_work_item(work_item_id)
    return {"work_item": item, "signals": signals}

@app.post("/work-items/{work_item_id}/investigate")
async def investigate(work_item_id: str):
    return await transition_state(work_item_id, "INVESTIGATING")

@app.post("/work-items/{work_item_id}/resolve")
async def resolve(work_item_id: str):
    return await transition_state(work_item_id, "RESOLVED")

@app.post("/work-items/{work_item_id}/rca")
async def submit_rca(work_item_id: str, rca: RCARequest):
    return await close_with_rca(work_item_id, rca.model_dump())