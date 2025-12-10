import os  # 标准库，用于路径判断与拼接
from fastapi import FastAPI  # FastAPI 应用对象
from fastapi.middleware.cors import CORSMiddleware  # CORS 中间件，控制跨域策略
from fastapi.responses import RedirectResponse  # 重定向响应，用于跳转到前端首页
from fastapi.staticfiles import StaticFiles  # 静态文件服务，将 web/ 目录挂载到根路径

from .db import Base, engine  # 导入声明式基类与数据库引擎
from .settings import BASE_DIR  # 项目根目录
from .routers import jobs as jobs_router  # 导入任务相关路由模块，起别名方便引用
from .routers import agents as agents_router  # 导入 Agent 相关路由模块，起别名方便引用


def create_app() -> FastAPI:
    """创建并配置 FastAPI 应用对象。"""
    app = FastAPI(title="dl-scan-min", version="0.1.0")  # 设置应用标题与版本

    # 配置 CORS（MVP 阶段开放全部来源和方法）
    app.add_middleware(
        CORSMiddleware,              # 添加 CORS 中间件
        allow_origins=["*"],        # 允许任意来源（开发阶段）
        allow_credentials=True,      # 允许携带凭据（Cookie、Authorization 等）
        allow_methods=["*"],        # 允许所有 HTTP 方法
        allow_headers=["*"],        # 允许所有请求头
    )

    # 初始化数据库表（根据 ORM 模型创建对应的表结构）
    Base.metadata.create_all(bind=engine)

    # 注册路由模块（REST API）
    app.include_router(jobs_router.router)    # 扫描任务相关接口
    app.include_router(agents_router.router)  # Agent 长轮询与状态上报接口

    # 挂载静态页面（前端资源），将 web/ 目录作为站点根路径
    web_dir = os.path.join(BASE_DIR, "web")  # 计算前端目录路径
    if os.path.isdir(web_dir):                 # 如果 web 目录存在
        app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")

        @app.get("/")  # 定义根路径路由
        def root():
            # 将根路径重定向到前端首页 index.html
            return RedirectResponse(url="/index.html")

    return app  # 返回已配置的应用对象


# ASGI 应用入口：供 uvicorn 启动，例如 `uvicorn server.main:app --reload`
app = create_app()