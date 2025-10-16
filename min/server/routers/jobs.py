import os
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from uuid import uuid4

from ..db import get_db, engine
from ..models import ScanJob, STATUS_PENDING, STATUS_SUCCEEDED
from ..schemas import CreateScanJobRequest, CreateScanJobResponse, ScanJobDetail
from ..settings import DEFAULT_SCANNER_HOST, DEFAULT_DPI, DEFAULT_MODE, DEFAULT_FMT, BASE_DIR
from ..storage import compute_artifact_rel_path, save_upload_file
from fastapi import UploadFile, File, Form
from ..models import STATUS_ASSIGNED, STATUS_RUNNING, STATUS_FAILED
from ..schemas import AgentStartRequest, AgentFailRequest


router = APIRouter(prefix="/api/scan-jobs", tags=["scan-jobs"])


def job_to_detail(job: ScanJob) -> ScanJobDetail:
    download_url: Optional[str] = None
    if job.status == STATUS_SUCCEEDED and job.output_path:
        download_url = f"/api/scan-jobs/{job.id}/download"
    return ScanJobDetail(
        id=job.id,
        status=job.status,
        scanner_host=job.scanner_host,
        dpi=job.dpi,
        mode=job.mode,
        fmt=job.fmt,
        filename=job.filename,
        download_url=download_url,
        error_message=job.error_message,
        created_at=job.created_at.isoformat() if job.created_at else None,
        updated_at=job.updated_at.isoformat() if job.updated_at else None,
    )


@router.post("", response_model=CreateScanJobResponse, status_code=201)
def create_job(req: CreateScanJobRequest, request: Request, db: Session = Depends(get_db)):
    job_id = str(uuid4())
    scanner_host = req.scanner_host or DEFAULT_SCANNER_HOST
    dpi = req.dpi or DEFAULT_DPI
    mode = req.mode or DEFAULT_MODE
    fmt = (req.fmt or DEFAULT_FMT).lower()
    filename = req.filename or f"scan.{fmt}"

    job = ScanJob(
        id=job_id,
        status=STATUS_PENDING,
        requested_by_ip=request.client.host if request.client else None,
        scanner_host=scanner_host,
        dpi=dpi,
        mode=mode,
        fmt=fmt,
        filename=filename,
    )
    db.add(job)
    db.commit()
    return CreateScanJobResponse(id=job_id, status=job.status, message="任务已创建")


@router.get("/{job_id}", response_model=ScanJobDetail)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(ScanJob).filter(ScanJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    return job_to_detail(job)


@router.get("", response_model=List[ScanJobDetail])
def list_jobs(limit: int = Query(default=20, ge=1, le=200), db: Session = Depends(get_db)):
    jobs = (
        db.query(ScanJob)
        .order_by(ScanJob.created_at.desc())
        .limit(limit)
        .all()
    )
    return [job_to_detail(j) for j in jobs]


@router.get("/{job_id}/download")
def download(job_id: str, db: Session = Depends(get_db)):
    job = db.query(ScanJob).filter(ScanJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    if not job.output_path:
        raise HTTPException(status_code=404, detail="尚无输出文件")

    abs_path = os.path.join(BASE_DIR, "data", job.output_path)
    if not os.path.exists(abs_path):
        raise HTTPException(status_code=404, detail="文件不存在")

    # Determine content type by fmt
    content_type = {
        "pdf": "application/pdf",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
    }.get((job.fmt or "").lower(), "application/octet-stream")

    return FileResponse(
        abs_path,
        media_type=content_type,
        filename=job.filename or os.path.basename(abs_path),
    )


@router.post("/{job_id}/start")
def start_job(job_id: str, req: AgentStartRequest, db: Session = Depends(get_db)):
    job = db.query(ScanJob).filter(ScanJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    if job.agent_id and job.agent_id != req.agent_id:
        raise HTTPException(status_code=409, detail="非本 Agent 任务")
    # If job was PENDING and agent chooses to start, mark as ASSIGNED then RUNNING
    if job.status == STATUS_PENDING:
        job.status = STATUS_ASSIGNED
    job.agent_id = req.agent_id
    job.status = STATUS_RUNNING
    db.add(job)
    db.commit()
    return {"status": STATUS_RUNNING}


@router.put("/{job_id}/artifact")
async def upload_artifact(
    job_id: str,
    file: UploadFile = File(...),
    agent_id: str = Form(...),
    fmt: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    job = db.query(ScanJob).filter(ScanJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    if job.agent_id and job.agent_id != agent_id:
        raise HTTPException(status_code=409, detail="非本 Agent 任务")

    use_fmt = (fmt or job.fmt or "pdf").lower()
    rel_path, abs_path = compute_artifact_rel_path(job_id, use_fmt)

    size = await save_upload_file(file, abs_path)
    if size <= 0:
        raise HTTPException(status_code=400, detail="空文件")

    job.output_path = rel_path
    job.status = STATUS_SUCCEEDED
    db.add(job)
    db.commit()
    return {
        "status": STATUS_SUCCEEDED,
        "download_url": f"/api/scan-jobs/{job_id}/download",
        "saved_as": rel_path,
    }


@router.post("/{job_id}/fail")
def fail_job(job_id: str, req: AgentFailRequest, db: Session = Depends(get_db)):
    job = db.query(ScanJob).filter(ScanJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    if job.agent_id and job.agent_id != req.agent_id:
        raise HTTPException(status_code=409, detail="非本 Agent 任务")
    job.status = STATUS_FAILED
    job.error_message = req.error_message
    db.add(job)
    db.commit()
    return {"status": STATUS_FAILED}