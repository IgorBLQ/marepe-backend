import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.auth import router as auth_router
from app.routers.vendedor import router as vendedor_router

def cors_origins() -> list[str]:
    """Origins allowed by CORS, from the comma-separated CORS_ORIGINS variable.

    Without it any origin is allowed, which keeps local development simple.
    """
    value = os.getenv("CORS_ORIGINS", "*")
    return [origin.strip() for origin in value.split(",") if origin.strip()]


def create_app() -> FastAPI:
    app = FastAPI(title="Minha API FastAPI")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins(),
        # Requests authenticate with a bearer token, never with cookies.
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/")
    def root():
        return {"msg": "API funcionando"}

    app.include_router(auth_router, prefix="/auth")
    app.include_router(vendedor_router, prefix="/vendedor")

    return app



app = create_app()
