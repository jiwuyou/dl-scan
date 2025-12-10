# 逐行注释：`server/routers/agents.py`

文件职责：Agent 长轮询领取任务（将最早的 PENDING 分配给发起请求的 Agent）。

1. `import time`
   - 导入时间工具，用于长轮询与睡眠。
2. `from typing import Optional`
   - 导入可选类型注解。
3. `from fastapi import APIRouter, Depends, HTTPException`
   - 导入路由器、依赖注入与异常类型。
4. `from sqlalchemy.orm import Session`
   - 导入数据库会话类型。
5. `from ..db import get_db`
   - 导入 FastAPI 依赖函数，获取会话。
6. `from ..models import ScanJob, STATUS_PENDING, STATUS_ASSIGNED`
   - 导入模型与状态常量。
7. `from ..schemas import AgentsPullRequest, AgentsPullResponse`
   - 导入请求与响应模型。

8. `router = APIRouter(prefix="/api/agents", tags=["agents"])`
   - 创建路由器，统一前缀与标签（用于文档分组）。

9. `def find_and_assign_pending_job(db: Session, agent_id: str) -> Optional[ScanJob]:`
   - 工具函数：查找最早的 `PENDING` 任务并分配给指定 Agent。
10. `job = db.query(ScanJob).filter(ScanJob.status == STATUS_PENDING).order_by(ScanJob.created_at.asc()).first()`
    - 查询最早创建的 PENDING 任务。
11. `if job: job.status = STATUS_ASSIGNED; job.agent_id = agent_id; db.add(job); db.commit(); db.refresh(job); return job`
    - 若有任务：标记为 ASSIGNED，记录 `agent_id`，提交并返回最新对象。
12. `return None`
    - 无任务返回空。

13. `@router.post("/pull", response_model=AgentsPullResponse, status_code=200)`
    - 定义 Agent 长轮询接口，返回统一响应模型。
14. `def pull(req: AgentsPullRequest, db: Session = Depends(get_db)):`
    - 接收请求体并注入数据库会话。
15. `deadline = time.time() + max(0, req.wait_seconds)`
    - 计算轮询截止时间（最多等待若干秒）。
16. `while time.time() < deadline:`
    - 在窗口内循环尝试领取任务。
17. `job = find_and_assign_pending_job(db, req.agent_id)`
    - 查找并分配任务给当前 Agent。
18. `if job: return {"job": {...}}`
    - 若分配成功，返回任务的必要字段。
19. `time.sleep(1)`
    - 等待 1 秒后重试，避免高频查询压库。
20. `return {"job": None}`
    - 超时无任务，返回空。

常见使用：
- Agent 端调用：周期发起 `/api/agents/pull`，拿到任务后继续后续流程（`start`/`artifact`/`fail`）。
- 轮询策略：可调整 `wait_seconds` 与睡眠间隔以平衡响应与负载。