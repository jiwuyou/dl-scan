# 后端入门：如何阅读 `server/` 目录

这是一份面向初学者的阅读与实践指南，帮助你快速理解本项目后端的结构、关键文件职责、推荐阅读顺序、运行与调试方法，以及常见改动套路。以 FastAPI + SQLAlchemy 为核心，围绕“网页发起扫描 → Agent 执行 → 结果下载”的最小闭环展开。

---

## 1. 推荐阅读顺序（由外到内、从装配到业务）

1) `server/settings.py`
- 作用：集中管理后端配置与路径（`BASE_DIR`、`DATA_DIR`、`ARTIFACTS_DIR`、`DB_PATH`、默认扫描参数、Agent 轮询时间）。
- 进入点：模块导入即保证数据目录存在（`os.makedirs(...)`）。
- 关注点：端口 `SERVER_PORT=5100`、默认格式/分辨率、`now_ts()` 用于 ORM 的时间戳。

2) `server/main.py`
- 作用：应用入口与装配。`create_app()` 完成 CORS、数据库建表、路由挂载、静态站点托管；最后 `app = create_app()` 供 `uvicorn` 引用。
- 进入点：`create_app()` 内部依次装配中间件、DB 表与路由，并以 `StaticFiles` 挂载 `web/` 目录；根路由重定向到 `/index.html`。
- 关注点：路由是通过 `app.include_router(...)` 挂载的，静态文件以站点根 `"/"` 提供（同源前端）。

3) `server/schemas.py`
- 作用：Pydantic 数据模型（请求/响应），约束接口输入输出结构与校验。
- 进入点：路由函数签名（形参类型）与 `response_model` 使用这些类。
- 关注点：如 `CreateScanJobRequest/Response`、`ScanJobDetail`、`AgentsPullRequest/Response`、`AgentStartRequest`、`AgentFailRequest`。

4) `server/models.py`
- 作用：SQLAlchemy ORM 数据模型。`ScanJob` 表示扫描任务的完整生命周期与字段。
- 进入点：路由层读取/写入 `ScanJob`；`Base.metadata.create_all(...)` 在应用启动时建表。
- 关注点：状态常量（`PENDING/ASSIGNED/RUNNING/SUCCEEDED/FAILED`）、时间戳默认值、字段含义（`scanner_host/dpi/mode/fmt/filename/output_path/error_message/agent_id`）。

5) `server/db.py`
- 作用：数据库引擎与会话工厂、FastAPI 依赖 `get_db()`。
- 进入点：路由函数 `Depends(get_db)` 获取会话，完成查询与持久化。
- 关注点：SQLite 线程参数 `check_same_thread=False`（配合默认多线程服务），`SessionLocal` 生命周期由 `get_db()` 管理。

6) 业务路由 `server/routers/`
- `jobs.py`：创建任务、查询任务、列表、下载、Agent 启动任务标记、产物上传、失败上报。
- `agents.py`：Agent 长轮询领取任务（将 `PENDING` → `ASSIGNED`）。
- 进入点：前端调用 `jobs` 路由，Agent 调用 `agents` 与 `jobs` 路由。
- 关注点：前后端与 Agent 的契约都在这里，读路由就能串起整个数据流。

7) `server/storage.py`
- 作用：与文件系统交互（产物目录、路径计算、保存上传文件）。
- 进入点：`PUT /api/scan-jobs/{id}/artifact` 路由在保存 Agent 上传的文件时调用。
- 关注点：路径按年月分桶（如 `artifacts/2025/10/scan-<id>.pdf`）；返回相对/绝对路径。

---

## 2. 关键文件职责速览（带你看重点）

- `server/main.py`
  - `create_app()`：
    - 加载 CORS（MVP 下允许所有源/方法/头）；
    - `Base.metadata.create_all(bind=engine)` 建表（与 `models.py` 配合）；
    - `include_router` 挂载 `jobs` 与 `agents`；
    - `StaticFiles` 托管 `web/`，`/` 重定向到 `/index.html`；
  - `app = create_app()`：给 `uvicorn server.main:app --reload` 作为入口对象。

- `server/settings.py`
  - 路径常量与确保目录存在；
  - 运行参数（Host/Port）；
  - 扫描默认值（`DEFAULT_SCANNER_HOST/DEFAULT_DPI/DEFAULT_MODE/DEFAULT_FMT`）；
  - `now_ts()` 用于 ORM 的时间戳默认/更新。

- `server/db.py`
  - `engine` 与 `SessionLocal`；
  - `get_db()` 作为依赖注入（`yield` 语义，函数退出时关闭连接）。

- `server/models.py`
  - 状态枚举常量；
  - `ScanJob` 表结构与索引；
  - `created_at/updated_at` 默认与自动更新。

- `server/schemas.py`
  - 请求/响应数据契约（Pydantic）；
  - 在路由层用作形参与 `response_model`。

- `server/routers/jobs.py`
  - `POST /api/scan-jobs` 创建任务：写入 `ScanJob(PENDING)`；
  - `GET /api/scan-jobs/{id}` 查询任务详情；
  - `GET /api/scan-jobs?limit=20` 列表；
  - `GET /api/scan-jobs/{id}/download` 下载生成的文件（检查 `output_path` 与存在性，按 `fmt` 设置 `Content-Type`）；
  - `POST /api/scan-jobs/{id}/start` Agent 标记启动（`PENDING→ASSIGNED→RUNNING`）；
  - `PUT /api/scan-jobs/{id}/artifact` Agent 上传产物（保存文件、置 `SUCCEEDED`、返回下载链接）；
  - `POST /api/scan-jobs/{id}/fail` Agent 上报失败（置 `FAILED` 与 `error_message`）。

- `server/routers/agents.py`
  - `POST /api/agents/pull` 长轮询：在 `wait_seconds` 时间窗口内尝试领取最早的 `PENDING`，并将其标记为 `ASSIGNED` 返回。

- `server/storage.py`
  - `ensure_artifact_dir_for_now()`：按当前年月创建产物目录；
  - `compute_artifact_rel_path(job_id, fmt)`：产物相对/绝对路径；
  - `save_upload_file(upload_file, destination_abs)`：流式写入文件、返回大小。

---

## 3. 从“点击扫描”到“结果下载”的端到端路径

- 前端 `web/index.html` 引入 `web/app.js`：点击“开始扫描” → 发送 `POST /api/scan-jobs`。
- 后端 `jobs.py`：保存 `ScanJob(PENDING)` 并返回 `id`。
- Agent（独立进程，见 `agent/agent.py`）：周期调用 `POST /api/agents/pull` → 领取并将任务 `ASSIGNED`。
- Agent 调用 `POST /api/scan-jobs/{id}/start` → 标记 `RUNNING`。
- Agent 执行真实或假扫描（`escl_client.py`），生成临时文件；随后 `PUT /api/scan-jobs/{id}/artifact` 上传产物。
- 后端保存文件、标记 `SUCCEEDED`，返回下载链接。
- 前端轮询 `GET /api/scan-jobs/{id}` 或列表 `GET /api/scan-jobs`，一旦状态为 `SUCCEEDED`，用户点击下载（`GET /api/scan-jobs/{id}/download`）。

---

## 4. 本地运行与调试（一步一步来）

- 安装依赖（已在 `requirements.txt`）：
  - `fastapi`、`uvicorn`、`sqlalchemy`、`pydantic`、`requests`、`python-multipart`（文件上传）、`Pillow`（假扫描生成）。
- 启动后端：
  - 命令：`uvicorn server.main:app --reload --host 127.0.0.1 --port 5100`
  - 访问：`http://127.0.0.1:5100/index.html`（静态托管的前端）
- 启动 Agent（本地调试可用假扫描）：
  - 命令：`python -m agent.agent --agent-id dev-1 --base-url http://127.0.0.1:5100 --fake`
  - 说明：`--fake` 使用 Pillow 生成测试文档；去掉即可调用真机（确保同网段、`DEFAULT_SCANNER_HOST` 可达）。
- 用 `curl` 快速验路由（示例）：
  - 创建任务：
    - `curl -X POST http://127.0.0.1:5100/api/scan-jobs -H 'Content-Type: application/json' -d '{"dpi":300,"mode":"Color","fmt":"pdf","filename":"scan.pdf"}'`
  - 查状态：
    - `curl http://127.0.0.1:5100/api/scan-jobs/<job_id>`
  - 下列表：
    - `curl 'http://127.0.0.1:5100/api/scan-jobs?limit=10'`
  - 下载：
    - `curl -O http://127.0.0.1:5100/api/scan-jobs/<job_id>/download`

---

## 5. 阅读与改动的常见套路（你会经常用到）

- 新增/修改接口：
  - 在 `routers/` 中添加/改动路由函数 → 使用 `schemas.py` 定义/更新数据模型 → 在 `main.py` 中 `include_router`（新模块时）。
- 修改默认值或路径：
  - 在 `settings.py` 调整常量（例如默认 DPI/格式、`SERVER_PORT`），确保前后端/Agent配置一致。
- 读写数据库：
  - 在路由函数中通过 `db: Session = Depends(get_db)` 获取会话，使用 ORM 进行查询/更新，`db.add()/db.commit()` 持久化。
- 处理文件上传/下载：
  - 上传用 `UploadFile`（`python-multipart`）；保存与路径计算在 `storage.py`；下载用 `FileResponse` 并设置合适 `Content-Type`。
- 错误处理与状态机：
  - 使用 `HTTPException(status_code=..., detail=...)`；严格维护 `ScanJob.status`（避免跳过状态）。

---

## 6. 常见问题与排查

- CORS 被拦：MVP 下已全放开（`allow_origins=["*"]`）。如需收紧，修改 `main.py`。
- 下载 404：确认 `output_path` 已写入且文件存在于 `data/` 下的产物目录。
- SQLite 锁或并发：默认线程配置已处理；若迁移到生产数据库，需重新配置引擎与连接池。
- 表结构改动：`create_all` 不做迁移；变更字段需要手动迁移或重建（开发阶段建议先清库再建）。

---

## 7. 下一步建议（从入门到进阶）

- 为关键路由添加简单的单元测试（如 `create_job`、`upload_artifact`、`download`）。
- 将状态机/错误处理抽象为统一的服务层，路由仅做输入输出与调用。
- 给 `settings.py` 加载环境变量（支持 `.env`），便于多环境配置。
- 将静态资源托管改为独立前端（生产架构）时，收紧 CORS。

---

有了以上阅读路径与实践步骤，你可以从 `settings.py → main.py → routers → schemas → models → storage` 一路看下来，并在本地跑通端到端流程。遇到具体问题或希望我带你动手实现某个改动（比如新增任务类型或改状态机），直接告诉我你要做的目标。