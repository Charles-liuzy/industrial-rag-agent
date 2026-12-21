"""Industrial RAG Agent —— FastAPI 应用入口。"""
import logging
import os
import threading

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.api import agent, conversations, documents, knowledge_base, models, rag
from backend.core.config import PROJECT_ROOT, get_settings
from backend.database.db import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Industrial RAG Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173",
                   "http://localhost:8000", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(models.router)
app.include_router(knowledge_base.router)
app.include_router(documents.router)
app.include_router(rag.router)
app.include_router(agent.router)
app.include_router(conversations.router)


@app.on_event("startup")
def startup() -> None:
    init_db()
    settings = get_settings()
    logger.info("数据目录: %s", settings.data_dir)
    # 从 .env 导入预配置模型（LLM_API_KEY 等）
    try:
        from backend.services.bootstrap import seed_model_from_env

        seed_model_from_env()
    except Exception as exc:
        logger.warning("从 .env 导入模型配置失败: %s", exc)
    # Embedding 模型懒加载：首次检索/入库时自动加载，避免阻塞服务启动。
    # 如需启动即加载，设置 EAGER_LOAD_EMBEDDING=true。
    if os.environ.get("EAGER_LOAD_EMBEDDING", "").lower() in ("1", "true"):
        def _preload() -> None:
            try:
                from backend.services.embedding_service import get_embedding_service

                get_embedding_service().load()
            except Exception as exc:
                logger.warning("Embedding 模型预加载失败（将在首次使用时重试）: %s", exc)

        threading.Thread(target=_preload, daemon=True, name="embedding-preload").start()


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "industrial-rag-agent"}


# ---- 前端静态托管（生产模式：前后端同一端口，供 exe 启动器使用）----
_FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
if _FRONTEND_DIST.exists():
    from fastapi.responses import FileResponse

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        # API 路由优先（已注册在前）；其余路径回退到 SPA index.html
        if full_path.startswith("api/"):
            raise HTTPException(404)
        # index.html 禁缓存，保证前端更新后浏览器立即拿到新版；
        # 带内容哈希的 js/css 静态资源可长期缓存
        no_cache = {"Cache-Control": "no-cache"}
        file = _FRONTEND_DIST / full_path
        if full_path and file.is_file():
            if file.suffix == ".html":
                return FileResponse(str(file), headers=no_cache)
            return FileResponse(str(file))
        return FileResponse(str(_FRONTEND_DIST / "index.html"), headers=no_cache)


def main() -> None:
    import uvicorn

    settings = get_settings()
    uvicorn.run("backend.main:app", host=settings.host, port=settings.port, reload=False)


if __name__ == "__main__":
    main()
