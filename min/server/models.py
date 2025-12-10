from sqlalchemy import Column, String, Integer, DateTime, Text, Index  # 导入列类型与索引工具
from .db import Base  # 声明式基类（所有模型需继承）
from .settings import now_ts  # 时间戳函数（用于 default/onupdate）


# 任务状态常量（枚举字符串）
STATUS_PENDING = "PENDING"    # 待分配（前端创建后初始状态）
STATUS_ASSIGNED = "ASSIGNED"  # 已分配给某个 Agent（但未启动）
STATUS_RUNNING = "RUNNING"    # Agent 已开始执行扫描
STATUS_SUCCEEDED = "SUCCEEDED"  # 扫描完成并保存产物
STATUS_FAILED = "FAILED"        # 扫描失败或被中断


class ScanJob(Base):  # 继承 Base，声明 ORM 模型
    __tablename__ = "scan_jobs"  # 表名（SQLite 中对应表）

    id = Column(String, primary_key=True, index=True)  # 任务主键（UUID 字符串），加索引便于查询
    created_at = Column(DateTime, default=now_ts)      # 创建时间（默认当前 UTC）
    updated_at = Column(DateTime, default=now_ts, onupdate=now_ts)  # 更新时间（每次更新自动刷新）

    status = Column(String, index=True)  # 任务状态：PENDING/ASSIGNED/RUNNING/SUCCEEDED/FAILED
    requested_by_ip = Column(String, nullable=True)    # 创建该任务的客户端 IP（可空）
    scanner_host = Column(String, nullable=True)       # 扫描设备主机名（可空）
    dpi = Column(Integer, nullable=True)               # 分辨率（DPI，整数，可空）
    mode = Column(String, nullable=True)               # 颜色模式（Color/Grayscale/Binary，可空）
    fmt = Column(String, nullable=True)                # 输出格式（pdf/jpg/png，可空）
    filename = Column(String, nullable=True)           # 建议文件名（可空）
    output_path = Column(String, nullable=True)        # 产物相对路径（如 artifacts/2025/10/scan-<id>.pdf）
    error_message = Column(Text, nullable=True)        # 失败原因（文本，可空）
    agent_id = Column(String, nullable=True)           # 执行该任务的 Agent 标识（可空）


# 额外索引：按创建时间排序查询最近任务
Index("ix_scan_jobs_created_at", ScanJob.created_at)