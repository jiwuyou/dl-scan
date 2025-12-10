# 逐行注释：`server/schemas.py`

文件职责：用 Pydantic 定义请求/响应数据模型，做输入校验与响应结构约束。

1. `from typing import Optional, List`
   - 导入类型注解：可选类型与列表类型。
2. `from pydantic import BaseModel, Field`
   - 导入 Pydantic 基类与字段配置工具。

3. `class CreateScanJobRequest(BaseModel):`
   - 定义创建任务的请求体模型（JSON 结构）。
4. `scanner_host: Optional[str] = None`
   - 扫描设备主机名，可选，默认空（后端会用默认值）。
5. `dpi: Optional[int] = None`
   - 分辨率，可选。
6. `mode: Optional[str] = None`
   - 颜色模式（Color/Grayscale/Binary），可选。
7. `fmt: Optional[str] = None`
   - 输出格式（pdf/jpg/png），可选。
8. `filename: Optional[str] = None`
   - 文件名（不含路径），可选。

9. `class CreateScanJobResponse(BaseModel):`
   - 创建任务的响应模型。
10. `id: str`
    - 任务 ID。
11. `status: str`
    - 当前状态（通常为 PENDING）。
12. `message: str`
    - 反馈信息，如“任务已创建”。

13. `class ScanJobDetail(BaseModel):`
    - 任务详情响应模型。
14. 字段：`id/status/scanner_host/dpi/mode/fmt/filename`
    - 基本信息与参数。
15. `download_url: Optional[str] = None`
    - 当任务成功且产物存在时返回下载链接，否则为空。
16. `error_message: Optional[str] = None`
    - 失败时的错误信息。
17. `created_at/updated_at: Optional[str] = None`
    - ISO 格式时间字符串（便于前端显示）。

18. `class AgentsPullRequest(BaseModel):`
    - Agent 长轮询请求体。
19. `agent_id: str`
    - Agent 唯一标识。
20. `wait_seconds: int = Field(default=20, ge=0, le=60)`
    - 等待秒数（区间校验），默认 20。

21. `class AgentsPullResponse(BaseModel):`
    - Agent 长轮询响应模型。
22. `job: Optional[dict]`
    - 返回领取到的任务（基本字段），或 `None` 表示无任务。

23. `class AgentStartRequest(BaseModel):`
    - Agent 启动任务的请求体。
24. `agent_id: str`
    - 该 Agent 标识（用作所有权判定）。

25. `class AgentFailRequest(BaseModel):`
    - Agent 上报失败的请求体。
26. `agent_id: str`
    - 该 Agent 标识（用作所有权判定）。
27. `error_message: str`
    - 失败原因。

常见使用：
- 在路由签名中直接使用：`def create_job(req: CreateScanJobRequest): ...`
- 在 `response_model` 中指定响应数据结构，FastAPI 会自动过滤/转换输出。
- 使用 `Field` 为字段添加默认、范围、描述等信息，以便自动文档与校验。