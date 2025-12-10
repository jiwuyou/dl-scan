# 逐行注释：`server/models.py`

文件职责：使用 SQLAlchemy 定义数据模型（表结构与字段），以及任务状态常量。

1. `from sqlalchemy import Column, String, Integer, DateTime, Text, Index`
   - 导入 ORM 字段类型与索引定义。
2. `from .db import Base`
   - 导入声明式基类 `Base`，模型需继承它以注册到元数据。
3. `from .settings import now_ts`
   - 导入时间戳函数，用于字段默认值与更新值。
4. `STATUS_PENDING = "PENDING"` 等
   - 定义任务状态常量：待处理/已分配/运行中/成功/失败。
5. `class ScanJob(Base):`
   - 定义扫描任务模型，继承 `Base`，对应数据库中的 `scan_jobs` 表。
6. `__tablename__ = "scan_jobs"`
   - 指定表名。
7. `id = Column(String, primary_key=True, index=True)`
   - 主键（字符串 UUID），并创建索引以加速查询。
8. `created_at = Column(DateTime, default=now_ts)`
   - 创建时间，默认当前 UTC。
9. `updated_at = Column(DateTime, default=now_ts, onupdate=now_ts)`
   - 更新时间，默认当前 UTC，更新时自动改为当前时间。
10. `status = Column(String, index=True)`
    - 任务状态字段，并建索引（常用查询条件）。
11. `requested_by_ip = Column(String, nullable=True)`
    - 发起请求的客户端 IP（可选）。
12. `scanner_host = Column(String, nullable=True)`
    - 扫描设备主机名（可选）。
13. `dpi = Column(Integer, nullable=True)`
    - 分辨率（整数）。
14. `mode = Column(String, nullable=True)`
    - 颜色模式（字符串）。
15. `fmt = Column(String, nullable=True)`
    - 输出格式（pdf/jpg/png）。
16. `filename = Column(String, nullable=True)`
    - 期望文件名（不含路径）。
17. `output_path = Column(String, nullable=True)`
    - 实际保存的相对路径（例如 `artifacts/2025/10/scan-<id>.pdf`）。
18. `error_message = Column(Text, nullable=True)`
    - 错误信息（失败时填写）。
19. `agent_id = Column(String, nullable=True)`
    - 处理该任务的 Agent 标识。
20. `Index("ix_scan_jobs_created_at", ScanJob.created_at)`
    - 额外为 `created_at` 创建索引，便于按时间倒序查询列表。

常见使用：
- 在路由层查询：`db.query(ScanJob).filter(...).first()` 获取任务。
- 在业务层更新状态：设置 `job.status = STATUS_...` 然后 `db.add(job); db.commit()`。
- 新增字段需同时调整路由逻辑与响应模型（`schemas.py`）。