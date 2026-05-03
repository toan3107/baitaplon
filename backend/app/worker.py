import json
import time
from datetime import datetime

from app.config import get_settings
from app.db import SessionLocal, init_db
from app.face_engine import embedding_from_bytes
from app.models import FaceImage, Job
from app.queue import QUEUE_NAME, get_redis
from app.storage import download_bytes, ensure_buckets
from app.vector_store import ensure_collection, upsert_face_vector


def bootstrap_worker() -> None:
    last_error: Exception | None = None
    for _ in range(30):
        try:
            init_db()
            ensure_buckets()
            ensure_collection()
            return
        except Exception as exc:
            last_error = exc
            time.sleep(2)
    raise RuntimeError(f"Worker bootstrap failed: {last_error}")


def set_job_status(db, job: Job, status: str, error: str | None = None) -> None:
    job.status = status
    job.error = error
    job.updated_at = datetime.utcnow()
    db.commit()


def process_embed_face_image(db, job: Job) -> None:
    settings = get_settings()
    payload = json.loads(job.payload_json)
    image = db.get(FaceImage, payload["face_image_id"])
    if not image:
        raise RuntimeError("Face image not found")

    image.status = "processing"
    db.commit()

    image_bytes = download_bytes(settings.minio_face_bucket, image.object_key)
    vector, bbox = embedding_from_bytes(image_bytes)
    person = image.person
    upsert_face_vector(
        vector,
        {
            "person_id": person.id,
            "person_name": person.full_name,
            "face_image_id": image.id,
            "bbox": bbox,
        },
    )
    image.status = "indexed"
    image.message = "Embedding indexed in Qdrant"
    set_job_status(db, job, "done")


def process_job(job_id: str) -> None:
    with SessionLocal() as db:
        job = db.get(Job, job_id)
        if not job:
            return
        set_job_status(db, job, "processing")
        try:
            if job.type == "EMBED_FACE_IMAGE":
                process_embed_face_image(db, job)
            else:
                raise RuntimeError(f"Unknown job type: {job.type}")
        except Exception as exc:
            db.rollback()
            job = db.get(Job, job_id)
            if job:
                payload = json.loads(job.payload_json)
                image = db.get(FaceImage, payload.get("face_image_id")) if payload else None
                if image:
                    image.status = "failed"
                    image.message = str(exc)
                set_job_status(db, job, "failed", str(exc))


def main() -> None:
    bootstrap_worker()
    redis_client = get_redis()
    print("Worker ready; waiting for face jobs", flush=True)
    while True:
        _, raw = redis_client.blpop(QUEUE_NAME)
        payload = json.loads(raw)
        process_job(payload["job_id"])


if __name__ == "__main__":
    main()

