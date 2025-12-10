from typing import Optional, List  # 类型注解：可选与列表
from pydantic import BaseModel, Field  # Pydantic 基类与字段约束工具


class CreateScanJobRequest(BaseModel):  # 创建任务的请求体
    scanner_host: Optional[str] = None  # 扫描设备主机名（可选）
    dpi: Optional[int] = None           # 分辨率（DPI，可选）
    mode: Optional[str] = None          # 颜色模式（Color/Grayscale/Binary，可选）
    fmt: Optional[str] = None           # 输出格式（pdf/jpg/png，可选）
    filename: Optional[str] = None      # 建议文件名（可选）


class CreateScanJobResponse(BaseModel):  # 创建任务的响应体
    id: str                               # 任务 ID（UUID 字符串）
    status: str                           # 初始状态（PENDING）
    message: str                          # 提示信息（如“任务已创建”）


class ScanJobDetail(BaseModel):  # 任务详情响应体（用于前端列表与详情显示）
    id: str
    status: str
    scanner_host: Optional[str] = None
    dpi: Optional[int] = None
    mode: Optional[str] = None
    fmt: Optional[str] = None
    filename: Optional[str] = None
    download_url: Optional[str] = None   # 产物下载链接（成功后提供）
    error_message: Optional[str] = None  # 失败原因（失败时提供）
    created_at: Optional[str] = None     # 创建时间（ISO 字符串）
    updated_at: Optional[str] = None     # 更新时间（ISO 字符串）


class AgentsPullRequest(BaseModel):  # Agent 长轮询领取任务的请求体
    agent_id: str                                 # 发起轮询的 Agent 标识
    wait_seconds: int = Field(default=20, ge=0, le=60)  # 等待时长（秒），范围限制 0~60


class AgentsPullResponse(BaseModel):  # 轮询响应体（返回一个任务或空）
    job: Optional[dict]  # 简要任务信息（供 Agent 执行），或 None 表示暂时无任务


class AgentStartRequest(BaseModel):  # Agent 标记任务启动的请求体
    agent_id: str  # Agent 标识，需与任务绑定的 agent_id 一致或为空（首次启动）


class AgentFailRequest(BaseModel):  # Agent 上报任务失败的请求体
    agent_id: str       # Agent 标识（需匹配任务）
    error_message: str  # 失败原因描述