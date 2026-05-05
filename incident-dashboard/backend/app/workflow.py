from datetime import datetime
from app.dynamo import get_work_item, update_work_item_status, save_rca

# What transitions are allowed from each state
TRANSITIONS = {
    "OPEN":          ["INVESTIGATING"],
    "INVESTIGATING": ["RESOLVED"],
    "RESOLVED":      ["CLOSED"],
    "CLOSED":        [],
}

async def transition_state(work_item_id: str, to_status: str) -> dict:
    """Move Work Item to next state — validates transition is allowed."""
    item = await get_work_item(work_item_id)
    if not item:
        return {"error": f"Work Item {work_item_id} not found"}

    current = item.get("status", "OPEN")
    allowed = TRANSITIONS.get(current, [])

    if to_status not in allowed:
        return {"error": f"Cannot move from {current} to {to_status}. Allowed next: {allowed}"}

    await update_work_item_status(work_item_id, to_status)
    return {"work_item_id": work_item_id, "status": to_status}

async def close_with_rca(work_item_id: str, rca: dict) -> dict:
    """
    Close a Work Item — ONLY if RCA is complete.
    Also auto-calculates MTTR from start_time to end_time.
    """
    # Check all required fields are present and not empty
    required = ["root_cause_category", "fix_applied", "prevention_steps", "start_time", "end_time"]
    missing = [f for f in required if not rca.get(f, "").strip()]
    if missing:
        return {"error": f"RCA incomplete. Missing: {missing}"}

    # Calculate MTTR
    try:
        start        = datetime.fromisoformat(rca["start_time"])
        end          = datetime.fromisoformat(rca["end_time"])
        mttr_minutes = (end - start).total_seconds() / 60
    except Exception:
        return {"error": "Invalid date format. Use: 2026-05-04T10:00:00"}

    if mttr_minutes < 0:
        return {"error": "end_time cannot be before start_time"}

    # Check Work Item exists and is in RESOLVED state
    item = await get_work_item(work_item_id)
    if not item:
        return {"error": f"Work Item {work_item_id} not found"}

    if item.get("status") != "RESOLVED":
        return {"error": f"Work Item must be RESOLVED before closing. Current: {item.get('status')}"}

    await save_rca(
        work_item_id=work_item_id,
        rca=rca,
        mttr_minutes=mttr_minutes,
    )

    return {
        "work_item_id": work_item_id,
        "status":       "CLOSED",
        "mttr_minutes": round(mttr_minutes, 2),
        "message":      f"Incident closed. MTTR: {round(mttr_minutes, 2)} minutes",
    }