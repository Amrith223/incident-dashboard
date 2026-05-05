# Incident Dashboard

A full-stack incident management system built with FastAPI (Python) and React.

## What it does
- Receives real-time signals from monitored components
- Groups signals into Work Items using debounce logic
- Manages incident lifecycle: OPEN → INVESTIGATING → RESOLVED → CLOSED
- Enforces mandatory RCA before closing an incident
- Auto-calculates MTTR (Mean Time To Repair)
- Displays a live dashboard that auto-refreshes every 10 seconds

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI (async) |
| Database | AWS DynamoDB |
| Frontend | React |
| Cloud | AWS (eu-north-1) |

## Architecture

## Incident Lifecycle
OPEN → INVESTIGATING → RESOLVED → CLOSED (requires RCA)

- Cannot skip states
- Cannot close without a complete RCA
- MTTR is auto-calculated from start_time to end_time

## RCA Fields (all mandatory to close)
- Root Cause Category (dropdown)
- Fix Applied (text)
- Prevention Steps (text)
- Incident Start Time
- Incident End Time

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Server health check |
| POST | /api/signals | Ingest a new signal |
| GET | /work-items | List all incidents |
| GET | /work-items/{id} | Get incident detail + signals |
| POST | /work-items/{id}/investigate | Move to INVESTIGATING |
| POST | /work-items/{id}/resolve | Move to RESOLVED |
| POST | /work-items/{id}/rca | Submit RCA and close |

## How to Run Locally

### Backend
```bash
cd backend
python -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm start
```

Open http://localhost:3000

## Project Structure
incident-dashboard/
├── backend/
│   └── app/
│       ├── main.py       # FastAPI app + all endpoints
│       ├── dynamo.py     # DynamoDB async read/write
│       ├── workflow.py   # State transitions + RCA + MTTR
│       └── models.py     # Pydantic data models
└── frontend/
└── src/
└── App.js        # React dashboard UI
