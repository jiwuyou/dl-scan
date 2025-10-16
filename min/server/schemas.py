from typing import Optional, List
from pydantic import BaseModel, Field


class CreateScanJobRequest(BaseModel):
    scanner_host: Optional[str] = None
    dpi: Optional[int] = None
    mode: Optional[str] = None
    fmt: Optional[str] = None
    filename: Optional[str] = None


class CreateScanJobResponse(BaseModel):
    id: str
    status: str
    message: str


class ScanJobDetail(BaseModel):
    id: str
    status: str
    scanner_host: Optional[str] = None
    dpi: Optional[int] = None
    mode: Optional[str] = None
    fmt: Optional[str] = None
    filename: Optional[str] = None
    download_url: Optional[str] = None
    error_message: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class AgentsPullRequest(BaseModel):
    agent_id: str
    wait_seconds: int = Field(default=20, ge=0, le=60)


class AgentsPullResponse(BaseModel):
    job: Optional[dict]


class AgentStartRequest(BaseModel):
    agent_id: str


class AgentFailRequest(BaseModel):
    agent_id: str
    error_message: str