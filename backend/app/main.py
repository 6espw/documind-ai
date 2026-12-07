from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .config import FRONTEND_DIST, Settings
from .database import Database
from .embeddings import create_embedder
from .llm import create_llm
from .routes import conversations, documents
from .vector_store import VectorStore

LOCAL_HOSTS = ["localhost", "127.0.0.1"]
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
    "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    upload_dir = settings.data_dir / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    app = FastAPI(title="DocuMind AI", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = settings
    app.state.upload_dir = upload_dir
    app.state.db = Database(settings.data_dir / "documind.db")
    app.state.embedder = create_embedder(settings)
    app.state.store = VectorStore(settings.data_dir / "chroma", app.state.embedder)
    app.state.llm = create_llm(settings)

    @app.middleware("http")
    async def protect_local_app(request: Request, call_next):
        # Other websites must not be able to send requests to this local app.
        origin = request.headers.get("origin")
        if origin and urlparse(origin).netloc != request.headers.get("host"):
            return JSONResponse({"detail": "Request origin is not allowed."}, 403)

        # Reject large uploads early. The extra 1 MB allows for form data.
        max_bytes = (settings.max_upload_mb + 1) * 1024 * 1024
        content_length = request.headers.get("content-length", "0")
        if not content_length.isdigit() or int(content_length) > max_bytes:
            return JSONResponse({"detail": "The file is too large."}, 413)

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if response.headers.get("content-type") != "application/pdf":
            # This policy can prevent the browser's PDF viewer from working.
            response.headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
        return response

    # Checking the host also protects against DNS rebinding.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)

    @app.get("/api/status")
    def get_status():
        return {
            "mode": settings.mode,
            "llm_provider": settings.llm_provider,
            "llm_model": settings.llm_model,
            "embedding_provider": settings.embedding_provider,
            "embedding_model": settings.embedding_model,
            "uses_external_ai": settings.uses_external_ai,
        }

    app.include_router(documents.router)
    app.include_router(conversations.router)
    if FRONTEND_DIST.exists():
        app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
    return app
