from sqlalchemy import Column, String, Integer, DateTime, Text, Index
from .db import Base
from .settings import now_ts


STATUS_PENDING = "PENDING"
STATUS_ASSIGNED = "ASSIGNED"
STATUS_RUNNING = "RUNNING"
STATUS_SUCCEEDED = "SUCCEEDED"
STATUS_FAILED = "FAILED"


class ScanJob(Base):
    __tablename__ = "scan_jobs"

    id = Column(String, primary_key=True, index=True)  # UUID
    created_at = Column(DateTime, default=now_ts)
    updated_at = Column(DateTime, default=now_ts, onupdate=now_ts)

    status = Column(String, index=True)  # PENDING/ASSIGNED/RUNNING/SUCCEEDED/FAILED
    requested_by_ip = Column(String, nullable=True)
    scanner_host = Column(String, nullable=True)
    dpi = Column(Integer, nullable=True)
    mode = Column(String, nullable=True)
    fmt = Column(String, nullable=True)  # pdf/jpg/png
    filename = Column(String, nullable=True)
    output_path = Column(String, nullable=True)  # relative path like artifacts/2025/10/scan-<id>.pdf
    error_message = Column(Text, nullable=True)
    agent_id = Column(String, nullable=True)


Index("ix_scan_jobs_created_at", ScanJob.created_at)