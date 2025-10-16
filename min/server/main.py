import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from .db import Base, engine
from .settings import BASE_DIR
from .routers import jobs as jobs_router
from .routers import agents as agents_router


def create_app() -> FastAPI:
    app = FastAPI(title="dl-scan-min", version="0.1.0")

    # CORS (open for MVP)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Create DB tables
    Base.metadata.create_all(bind=engine)

    # Routers
    app.include_router(jobs_router.router)
    app.include_router(agents_router.router)

    # Static web hosting
    web_dir = os.path.join(BASE_DIR, "web")
    if os.path.isdir(web_dir):
        app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")

        @app.get("/")
        def root():
            return RedirectResponse(url="/index.html")

    return app


app = create_app()