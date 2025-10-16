import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import ScanJob, STATUS_PENDING, STATUS_ASSIGNED
from ..schemas import AgentsPullRequest, AgentsPullResponse


router = APIRouter(prefix="/api/agents", tags=["agents"])


def find_and_assign_pending_job(db: Session, agent_id: str) -> Optional[ScanJob]:
    job = (
        db.query(ScanJob)
        .filter(ScanJob.status == STATUS_PENDING)
        .order_by(ScanJob.created_at.asc())
        .first()
    )
    if job:
        job.status = STATUS_ASSIGNED
        job.agent_id = agent_id
        db.add(job)
        db.commit()
        db.refresh(job)
        return job
    return None


@router.post("/pull", response_model=AgentsPullResponse, status_code=200)
def pull(req: AgentsPullRequest, db: Session = Depends(get_db)):
    deadline = time.time() + max(0, req.wait_seconds)
    while time.time() < deadline:
        job = find_and_assign_pending_job(db, req.agent_id)
        if job:
            return {"job": {
                "id": job.id,
                "scanner_host": job.scanner_host,
                "dpi": job.dpi,
                "mode": job.mode,
                "fmt": job.fmt,
                "filename": job.filename,
            }}
        time.sleep(1)
    # No job available within wait period
    # FastAPI does not support 204 with a response model; return explicit empty
    return {"job": None}