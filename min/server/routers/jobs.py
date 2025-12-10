import os  # 标准库：文件路径拼接与存在性检查
from typing import List, Optional  # 类型注解：列表与可选类型
from fastapi import APIRouter, Depends, HTTPException, Query, Request  # FastAPI 路由器、依赖注入、异常、查询参数、请求对象
from fastapi.responses import FileResponse  # 文件响应（用于下载产物）
from sqlalchemy.orm import Session  # SQLAlchemy 会话类型
from uuid import uuid4  # 生成唯一任务 ID（UUID）

from ..db import get_db, engine  # 会话依赖与引擎（本文件主要使用会话）
from ..models import ScanJob, STATUS_PENDING, STATUS_SUCCEEDED  # ORM 模型与状态常量
from ..schemas import CreateScanJobRequest, CreateScanJobResponse, ScanJobDetail  # Pydantic 请求与响应模型
from ..settings import DEFAULT_SCANNER_HOST, DEFAULT_DPI, DEFAULT_MODE, DEFAULT_FMT, BASE_DIR  # 默认参数与项目根目录
from ..storage import compute_artifact_rel_path, save_upload_file  # 产物路径计算与保存工具
from fastapi import UploadFile, File, Form  # 上传文件与表单字段（multipart/form-data）
from ..models import STATUS_ASSIGNED, STATUS_RUNNING, STATUS_FAILED  # 其他状态常量
from ..schemas import AgentStartRequest, AgentFailRequest  # Agent 相关请求体


router = APIRouter(prefix="/api/scan-jobs", tags=["scan-jobs"])  # 创建路由器：统一接口前缀与文档标签


def job_to_detail(job: ScanJob) -> ScanJobDetail:
    """将 ORM 对象转换为响应模型。
    - 当任务成功且产物路径存在时，拼接下载链接；
    - 时间戳字段转为 ISO 字符串以便前端展示。
    """
    download_url: Optional[str] = None  # 初始化下载链接为空
    if job.status == STATUS_SUCCEEDED and job.output_path:  # 成功且有产物路径时提供下载链接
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
        created_at=job.created_at.isoformat() if job.created_at else None,  # None 安全处理
        updated_at=job.updated_at.isoformat() if job.updated_at else None,
    )


@router.post("", response_model=CreateScanJobResponse, status_code=201)  # 创建任务接口
def create_job(req: CreateScanJobRequest, request: Request, db: Session = Depends(get_db)):
    job_id = str(uuid4())  # 生成唯一任务 ID
    # 若请求未指定参数，则使用 settings 中的默认值
    scanner_host = req.scanner_host or DEFAULT_SCANNER_HOST
    dpi = req.dpi or DEFAULT_DPI
    mode = req.mode or DEFAULT_MODE
    fmt = (req.fmt or DEFAULT_FMT).lower()  # 格式统一为小写（便于匹配 Content-Type）
    filename = req.filename or f"scan.{fmt}"  # 默认文件名：scan.<fmt>

    # 构造任务对象：初始状态为 PENDING，记录请求来源 IP 与参数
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
    db.add(job)     # 将新任务加入会话
    db.commit()     # 提交事务，持久化到数据库
    return CreateScanJobResponse(id=job_id, status=job.status, message="任务已创建")


@router.get("/{job_id}", response_model=ScanJobDetail)  # 查询任务详情
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(ScanJob).filter(ScanJob.id == job_id).first()  # 按主键查找
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")  # 未找到返回 404
    return job_to_detail(job)  # 转换为响应模型后返回


@router.get("", response_model=List[ScanJobDetail])  # 最近任务列表
def list_jobs(limit: int = Query(default=20, ge=1, le=200), db: Session = Depends(get_db)):
    jobs = (
        db.query(ScanJob)
        .order_by(ScanJob.created_at.desc())  # 按创建时间倒序
        .limit(limit)                         # 限制返回条数
        .all()
    )
    return [job_to_detail(j) for j in jobs]  # 转换为响应模型列表


@router.get("/{job_id}/download")  # 下载产物接口
def download(job_id: str, db: Session = Depends(get_db)):
    job = db.query(ScanJob).filter(ScanJob.id == job_id).first()  # 查找任务
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    if not job.output_path:
        raise HTTPException(status_code=404, detail="尚无输出文件")

    abs_path = os.path.join(BASE_DIR, "data", job.output_path)  # 计算产物绝对路径
    if not os.path.exists(abs_path):
        raise HTTPException(status_code=404, detail="文件不存在")

    # 根据格式选择合适的 Content-Type（默认二进制流）
    content_type = {
        "pdf": "application/pdf",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
    }.get((job.fmt or "").lower(), "application/octet-stream")

    return FileResponse(
        abs_path,
        media_type=content_type,
        filename=job.filename or os.path.basename(abs_path),  # 下载文件名（优先使用任务中的 filename）
    )


@router.post("/{job_id}/start")  # Agent 标记任务启动（状态进入 RUNNING）
def start_job(job_id: str, req: AgentStartRequest, db: Session = Depends(get_db)):
    job = db.query(ScanJob).filter(ScanJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    if job.agent_id and job.agent_id != req.agent_id:
        raise HTTPException(status_code=409, detail="非本 Agent 任务")  # 冲突：该任务已绑定其他 Agent
    # 若启动前仍是 PENDING，先置为 ASSIGNED（领取），随后标记为 RUNNING（执行中）
    if job.status == STATUS_PENDING:
        job.status = STATUS_ASSIGNED
    job.agent_id = req.agent_id
    job.status = STATUS_RUNNING
    db.add(job)
    db.commit()
    return {"status": STATUS_RUNNING}


@router.put("/{job_id}/artifact")  # Agent 上传产物（multipart/form-data）
async def upload_artifact(
    job_id: str,
    file: UploadFile = File(...),  # 上传的文件
    agent_id: str = Form(...),     # Agent 标识（表单字段）
    fmt: Optional[str] = Form(None),  # 覆盖保存格式（可选）
    db: Session = Depends(get_db),
):
    job = db.query(ScanJob).filter(ScanJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    if job.agent_id and job.agent_id != agent_id:
        raise HTTPException(status_code=409, detail="非本 Agent 任务")

    use_fmt = (fmt or job.fmt or "pdf").lower()           # 最终保存格式（优先使用表单传入）
    rel_path, abs_path = compute_artifact_rel_path(job_id, use_fmt)  # 生成相对与绝对路径

    size = await save_upload_file(file, abs_path)  # 异步保存文件，返回写入大小
    if size <= 0:
        raise HTTPException(status_code=400, detail="空文件")

    job.output_path = rel_path  # 保存相对路径到任务记录
    job.status = STATUS_SUCCEEDED  # 标记任务成功
    db.add(job)
    db.commit()
    return {
        "status": STATUS_SUCCEEDED,
        "download_url": f"/api/scan-jobs/{job_id}/download",  # 返回下载链接
        "saved_as": rel_path,  # 返回保存的相对路径（便于定位）
    }


@router.post("/{job_id}/fail")  # Agent 上报失败
def fail_job(job_id: str, req: AgentFailRequest, db: Session = Depends(get_db)):
    job = db.query(ScanJob).filter(ScanJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    if job.agent_id and job.agent_id != req.agent_id:
        raise HTTPException(status_code=409, detail="非本 Agent 任务")
    job.status = STATUS_FAILED                 # 标记失败
    job.error_message = req.error_message      # 记录失败原因
    db.add(job)
    db.commit()
    return {"status": STATUS_FAILED}