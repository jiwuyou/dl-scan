import time  # 标准库：用于计算截止时间与 sleep
from typing import Optional  # 类型注解：可选返回类型
from fastapi import APIRouter, Depends, HTTPException  # 路由器、依赖注入与异常类型
from sqlalchemy.orm import Session  # SQLAlchemy 会话类型

from ..db import get_db  # FastAPI 依赖：提供数据库会话
from ..models import ScanJob, STATUS_PENDING, STATUS_ASSIGNED  # ORM 模型与状态常量
from ..schemas import AgentsPullRequest, AgentsPullResponse  # Pydantic 请求与响应模型


router = APIRouter(prefix="/api/agents", tags=["agents"])  # 创建路由器，统一前缀与文档标签


def find_and_assign_pending_job(db: Session, agent_id: str) -> Optional[ScanJob]:
    """查找最早创建的 PENDING 任务，并分配给指定的 Agent。
    成功时更新状态为 ASSIGNED，写入 agent_id，并返回任务；否则返回 None。
    """
    job = (  # 组合查询语句（链式调用）：查找最早的 PENDING 任务
        db.query(ScanJob)
        .filter(ScanJob.status == STATUS_PENDING)
        .order_by(ScanJob.created_at.asc())
        .first()
    )
    if job:  # 若存在待分配任务
        job.status = STATUS_ASSIGNED         # 将状态置为已分配
        job.agent_id = agent_id              # 绑定发起请求的 Agent
        db.add(job)                          # 标记对象变更（可选）
        db.commit()                          # 提交事务，持久化更改
        db.refresh(job)                      # 刷新对象，获取数据库中的最新值
        return job                           # 返回分配后的任务
    return None                              # 无任务时返回空


@router.post("/pull", response_model=AgentsPullResponse, status_code=200)  # 长轮询领取任务接口
def pull(req: AgentsPullRequest, db: Session = Depends(get_db)):
    deadline = time.time() + max(0, req.wait_seconds)  # 计算轮询截止时间（当前时间 + 等待秒数）
    while time.time() < deadline:                      # 在时间窗口内循环尝试领取
        job = find_and_assign_pending_job(db, req.agent_id)  # 查找并分配任务
        if job:  # 分配成功则返回简要任务信息（供 Agent 执行）
            return {"job": {
                "id": job.id,
                "scanner_host": job.scanner_host,
                "dpi": job.dpi,
                "mode": job.mode,
                "fmt": job.fmt,
                "filename": job.filename,
            }}
        time.sleep(1)  # 每次尝试失败后等待 1 秒再试，避免高频压库
    # 在等待窗口内没有可分配的任务：返回显式空（FastAPI 不支持带模型的 204）
    return {"job": None}