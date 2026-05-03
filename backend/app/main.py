import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import router
from app.db import SessionLocal, init_db
from app.models import Setting
from app.security import seed_admin
from app.storage import ensure_buckets
from app.vector_store import ensure_collection


app = FastAPI(title="Face Access Control API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


def bootstrap() -> None:
    last_error: Exception | None = None
    for _ in range(30):
        try:
            init_db()
            with SessionLocal() as db:
                seed_admin(db)
                if not db.get(Setting, "face_match_threshold"):
                    db.add(Setting(key="face_match_threshold", value="0.78"))
                    db.commit()
            ensure_buckets()
            ensure_collection()
            return
        except Exception as exc:  # pragma: no cover - startup retry for containers
            last_error = exc
            time.sleep(2)
    raise RuntimeError(f"Failed to bootstrap services: {last_error}")


@app.on_event("startup")
def on_startup() -> None:
    bootstrap()

