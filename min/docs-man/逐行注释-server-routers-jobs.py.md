# 逐行注释：`server/routers/jobs.py`

文件职责：扫描任务的 REST 接口，包括创建/查询/列表/下载；Agent 相关的启动、上传产物、失败上报。

1. `import os`
   - 标准库：文件路径与存在性检查。
2. `from typing import List, Optional`
   - 类型注解：列表与可选。
3. `from fastapi import APIRouter, Depends, HTTPException, Query, Request`
   - FastAPI：路由器、依赖注入、异常、查询参数、请求对象。
4. `from fastapi.responses import FileResponse`
   - 响应类型：用于下载文件。
5. `from sqlalchemy.orm import Session`
   - SQLAlchemy 会话类型。
6. `from uuid import uuid4`
   - 生成任务 ID（UUID）。
7. `from ..db import get_db, engine`
   - 导入会话依赖与引擎（本文件不直接用引擎）。
8. `from ..models import ScanJob, STATUS_PENDING, STATUS_SUCCEEDED`
   - 导入模型与状态常量（用于判断与赋值）。
9. `from ..schemas import CreateScanJobRequest, CreateScanJobResponse, ScanJobDetail`
   - 请求与响应模型。
10. `from ..settings import DEFAULT_SCANNER_HOST, DEFAULT_DPI, DEFAULT_MODE, DEFAULT_FMT, BASE_DIR`
    - 默认参数与项目根目录。
11. `from ..storage import compute_artifact_rel_path, save_upload_file`
    - 产物路径计算与文件保存工具。
12. `from fastapi import UploadFile, File, Form`
    - 上传文件与表单字段工具（multipart/form-data）。
13. `from ..models import STATUS_ASSIGNED, STATUS_RUNNING, STATUS_FAILED`
    - 其他状态常量。
14. `from ..schemas import AgentStartRequest, AgentFailRequest`
    - Agent 相关请求体模型。

15. `router = APIRouter(prefix="/api/scan-jobs", tags=["scan-jobs"])`
    - 创建路由器，设置统一接口前缀与标签。

16. `def job_to_detail(job: ScanJob) -> ScanJobDetail:`
    - 将 ORM 对象转换为响应模型（含下载链接）。
17. `download_url: Optional[str] = None`
    - 初始化下载链接为空。
18. `if job.status == STATUS_SUCCEEDED and job.output_path:`
    - 若任务成功且已有产物路径，则拼出下载 URL。
19. `return ScanJobDetail(...)`
    - 组装响应对象，时间戳转为 ISO 字符串。

20. `@router.post("", response_model=CreateScanJobResponse, status_code=201)`
    - 创建任务接口。
21. `def create_job(req: CreateScanJobRequest, request: Request, db: Session = Depends(get_db)):`
    - 接收请求体、请求对象（用于拿客户端 IP）、数据库会话。
22. `job_id = str(uuid4())`
    - 生成唯一任务 ID。
23. `scanner_host = req.scanner_host or DEFAULT_SCANNER_HOST`
    - 若请求未指定则用默认主机名。
24. `dpi = req.dpi or DEFAULT_DPI`
    - 默认分辨率。
25. `mode = req.mode or DEFAULT_MODE`
    - 默认颜色模式。
26. `fmt = (req.fmt or DEFAULT_FMT).lower()`
    - 默认输出格式并转小写。
27. `filename = req.filename or f"scan.{fmt}"`
    - 默认文件名（使用格式扩展名）。
28. `job = ScanJob(...)`
    - 构造任务对象：状态 `PENDING`、记录请求 IP 与参数。
29. `db.add(job); db.commit()`
    - 持久化到数据库。
30. `return CreateScanJobResponse(id=job_id, status=job.status, message="任务已创建")`
    - 返回创建成功响应。

31. `@router.get("/{job_id}", response_model=ScanJobDetail)`
    - 查询任务详情接口。
32. `def get_job(job_id: str, db: Session = Depends(get_db)):`
    - 路径参数 `job_id` 与会话注入。
33. `job = db.query(ScanJob).filter(ScanJob.id == job_id).first()`
    - 按主键查找任务。
34. `if not job: raise HTTPException(status_code=404, detail="任务不存在")`
    - 未找到则返回 404。
35. `return job_to_detail(job)`
    - 转换并返回详情。

36. `@router.get("", response_model=List[ScanJobDetail])`
    - 最近任务列表接口。
37. `def list_jobs(limit: int = Query(default=20, ge=1, le=200), db: Session = Depends(get_db)):`
    - 查询参数 `limit` 带范围校验（1~200）。
38. `jobs = db.query(ScanJob).order_by(ScanJob.created_at.desc()).limit(limit).all()`
    - 按创建时间倒序查询，限制条数。
39. `return [job_to_detail(j) for j in jobs]`
    - 转换为响应模型列表。

40. `@router.get("/{job_id}/download")`
    - 下载产物接口。
41. `def download(job_id: str, db: Session = Depends(get_db)):`
    - 路径参数与会话注入。
42. `job = db.query(ScanJob).filter(ScanJob.id == job_id).first()`
    - 查任务。
43. `if not job: ... 404`
    - 未找到。
44. `if not job.output_path: ... 404`
    - 尚无产物。
45. `abs_path = os.path.join(BASE_DIR, "data", job.output_path)`
    - 计算绝对路径。
46. `if not os.path.exists(abs_path): ... 404`
    - 文件缺失。
47. `content_type = {...}.get((job.fmt or "").lower(), "application/octet-stream")`
    - 根据格式选择合适的 `Content-Type`。
48. `return FileResponse(abs_path, media_type=content_type, filename=job.filename or os.path.basename(abs_path))`
    - 返回文件响应（带下载文件名）。

49. `@router.post("/{job_id}/start")`
    - Agent 标记启动接口。
50. `def start_job(job_id: str, req: AgentStartRequest, db: Session = Depends(get_db)):`
    - 接收 Agent 标识。
51. `job = db.query(ScanJob)...`
    - 查任务。
52. `if not job: 404`
    - 未找到。
53. `if job.agent_id and job.agent_id != req.agent_id: 409`
    - 已绑定到其他 Agent，冲突。
54. `if job.status == STATUS_PENDING: job.status = STATUS_ASSIGNED`
    - 领取时先将 `PENDING` 改为 `ASSIGNED`。
55. `job.agent_id = req.agent_id; job.status = STATUS_RUNNING`
    - 记录 Agent 并置为运行中。
56. `db.add(job); db.commit()`
    - 持久化更改。
57. `return {"status": STATUS_RUNNING}`
    - 返回当前状态。

58. `@router.put("/{job_id}/artifact")`
    - Agent 上传产物接口（multipart/form-data）。
59. `async def upload_artifact(job_id: str, file: UploadFile = File(...), agent_id: str = Form(...), fmt: Optional[str] = Form(None), db: Session = Depends(get_db)):`
    - 接收上传文件、Agent ID 与可选格式。
60. `job = db.query(ScanJob)...`
    - 查任务。
61. `if not job: 404`
    - 未找到。
62. `if job.agent_id and job.agent_id != agent_id: 409`
    - 非本 Agent 的任务，拒绝上传。
63. `use_fmt = (fmt or job.fmt or "pdf").lower()`
    - 确定最终保存格式。
64. `rel_path, abs_path = compute_artifact_rel_path(job_id, use_fmt)`
    - 计算相对与绝对路径。
65. `size = await save_upload_file(file, abs_path)`
    - 异步流式写入文件，返回大小。
66. `if size <= 0: raise HTTPException(status_code=400, detail="空文件")`
    - 为空文件则报错。
67. `job.output_path = rel_path; job.status = STATUS_SUCCEEDED`
    - 写入路径并标记为成功。
68. `db.add(job); db.commit()`
    - 持久化更改。
69. `return {"status": STATUS_SUCCEEDED, "download_url": f"/api/scan-jobs/{job_id}/download", "saved_as": rel_path}`
    - 返回成功状态与下载链接。

70. `@router.post("/{job_id}/fail")`
    - Agent 上报失败接口。
71. `def fail_job(job_id: str, req: AgentFailRequest, db: Session = Depends(get_db)):`
    - 接收 Agent ID 与错误信息。
72. `job = db.query(ScanJob)...`
    - 查任务。
73. `if not job: 404`
    - 未找到。
74. `if job.agent_id and job.agent_id != req.agent_id: 409`
    - 非本 Agent 的任务。
75. `job.status = STATUS_FAILED; job.error_message = req.error_message`
    - 写入失败状态与原因。
76. `db.add(job); db.commit()`
    - 持久化更改。
77. `return {"status": STATUS_FAILED}`
    - 返回失败状态。

常见使用：
- 前端：创建任务、查询详情与列表、下载产物。
- Agent：轮询领取、标记启动、上传产物、上报失败。
- 错误处理：统一用 `HTTPException` 返回合适的状态码与描述。