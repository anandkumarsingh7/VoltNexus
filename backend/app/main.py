from fastapi import FastAPI

from app.config import get_settings

app = FastAPI(title="VoltNexus API", version="0.1.0")


@app.get("/health")
def health():
    settings = get_settings()
    return {
        "status": "ok",
        "service": "voltnexus-api",
        "phase": 0,
        "database": {
            "name": settings.db_name,
            "host": settings.db_host,
            "port": settings.db_port,
            "credentials_configured": settings.credentials_configured,
        },
    }
