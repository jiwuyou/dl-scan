# 逐行注释：`server/routers/__init__.py`

文件职责：标记 `routers` 为 Python 包，便于 `server.main` 等模块通过相对导入引用。

1. `# Router package marker`
   - 纯注释行：说明该目录是路由集合包。
   - 在 Python 中，目录若包含 `__init__.py` 文件即被视为“包（package）”，可以被导入。
   - 即使文件为空，也满足包的标识功能；此处放置注释以提升可读性。

包与相对导入说明：
- 当目录是包后，可在同级模块中使用相对导入：`from .agents import router as agents_router`。
- 在上级目录可使用：`from .routers import agents, jobs`，或直接 `from server.routers import agents`（绝对导入）。
- 包的 `__init__.py` 也可以导出公共符号（例如汇总多个路由器），当前文件仅作为包标记，并未做符号导出以保持简单。

常见用法：
- 路由注册时：在 `server/main.py` 中 `app.include_router(routers.jobs.router)` 等依赖于该包存在。
- 如果需要在包级做统一前缀或汇总，可以在此文件中导入并暴露：`from .jobs import router as jobs_router`（当前项目未使用）。