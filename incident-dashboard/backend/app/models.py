from pydantic import BaseModel

class Signal(BaseModel):
    component_id: str
    signal_type:  str
    value:        float

class RCARequest(BaseModel):
    root_cause_category: str
    fix_applied:         str
    prevention_steps:    str
    start_time:          str  # ISO format: 2026-05-04T10:00:00
    end_time:            str  # ISO format: 2026-05-04T11:30:00