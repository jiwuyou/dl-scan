# 逐行注释：`server/main.py`

文件职责：应用入口与装配。创建 FastAPI 应用、开启 CORS、初始化数据库表、挂载路由、托管前端静态资源。

1. `import os`
   - 导入标准库 `os`，用于路径拼接与目录检测。
2. `from fastapi import FastAPI`
   - 从 FastAPI 导入应用类 `FastAPI`，用于创建 Web 应用对象。
3. `from fastapi.middleware.cors import CORSMiddleware`
   - 导入 CORS 中间件，允许浏览器跨域访问（开发/MVP 常用）。
4. `from fastapi.responses import RedirectResponse`
   - 导入重定向响应类型，用于将 `/` 重定向到 `/index.html`。
5. `from fastapi.staticfiles import StaticFiles`
   - 导入静态文件服务，用来托管 `web/` 目录（前端页面与脚本）。
6. `from .db import Base, engine`
   - 从本项目数据库模块导入 SQLAlchemy `Base` 与 `engine`，用于建表。
7. `from .settings import BASE_DIR`
   - 导入项目根目录常量，用于定位 `web/` 静态资源。
8. `from .routers import jobs as jobs_router`
   - 导入“任务”路由模块并重命名为 `jobs_router`，便于 `include_router`。
9. `from .routers import agents as agents_router`
   - 导入“Agent”路由模块，处理 Agent 轮询领取任务。

10. `def create_app() -> FastAPI:`
    - 定义工厂函数，返回一个已装配好的 `FastAPI` 应用。
11. `app = FastAPI(title="dl-scan-min", version="0.1.0")`
    - 创建应用实例，并设置标题与版本（用于文档与标识）。
12. `app.add_middleware(CORSMiddleware, ...)`
    - 装配 CORS 中间件：允许任意源、方法、头（MVP 全放开，方便前端同源/跨源访问）。
13. `Base.metadata.create_all(bind=engine)`
    - 用 SQLAlchemy 根据 ORM 模型自动建表（只在不存在时创建）。
14. `app.include_router(jobs_router.router)`
    - 将“扫描任务”路由注册到应用（暴露 REST API）。
15. `app.include_router(agents_router.router)`
    - 将“Agent 轮询”路由注册到应用。
16. `web_dir = os.path.join(BASE_DIR, "web")`
    - 拼接静态资源目录（`BASE_DIR/web`）。
17. `if os.path.isdir(web_dir):`
    - 若目录存在则托管静态资源；便于前端与后端同一进程提供服务。
18. `app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")`
    - 挂载静态站点到根路径 `/`，并启用 `html=True` 以便直接返回页面。
19. `@app.get("/")\n   def root(): return RedirectResponse(url="/index.html")`
    - 定义根路由，将 `/` 重定向到 `/index.html`（前端主页）。
20. `return app`
    - 返回装配完成的应用。
21. `app = create_app()`
    - 在模块级创建应用实例，供 `uvicorn server.main:app` 引用（ASGI 入口）。

常见使用：
- 启动开发服务器：`uvicorn server.main:app --reload --host 127.0.0.1 --port 5100`
- 调整跨域策略：修改 `CORSMiddleware` 参数以限制来源或方法。
- 增加路由：在 `server/routers/` 下新增模块并 `include_router`。
- 托管前端：将构建产物或静态页面放在 `web/` 目录。