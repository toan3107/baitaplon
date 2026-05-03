import json
from datetime import datetime
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.db import get_db
from app.face_engine import embedding_from_bytes
from app.models import Admin, FaceImage, Job, Person, RecognitionLog, Setting
from app.queue import enqueue_job
from app.schemas import (
    JobOut,
    LoginRequest,
    LogOut,
    PersonCreate,
    PersonOut,
    PersonUpdate,
    ThresholdUpdate,
    TokenResponse,
)
from app.security import create_token, require_admin, verify_password
from app.storage import download_bytes, upload_bytes
from app.vector_store import delete_person_vectors, search_faces

router = APIRouter(prefix="/api")


def current_admin(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> Admin:
    return require_admin(authorization=authorization, db=db)


def threshold_from_db(db: Session) -> float:
    row = db.get(Setting, "face_match_threshold")
    if row:
        return float(row.value)
    return get_settings().face_match_threshold


@router.get("/health")
def health():
    return {"status": "ok", "service": "face-access-control"}


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    admin = db.query(Admin).filter(Admin.email == payload.email).first()
    if not admin or not verify_password(payload.password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return TokenResponse(access_token=create_token(admin.id))


@router.get("/admin/persons", response_model=list[PersonOut])
def list_persons(
    _: Admin = Depends(current_admin),
    db: Session = Depends(get_db),
):
    return (
        db.query(Person)
        .options(joinedload(Person.images))
        .order_by(Person.created_at.desc())
        .all()
    )


@router.post("/admin/persons", response_model=PersonOut, status_code=status.HTTP_201_CREATED)
def create_person(
    payload: PersonCreate,
    _: Admin = Depends(current_admin),
    db: Session = Depends(get_db),
):
    person = Person(**payload.model_dump())
    db.add(person)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Person code already exists") from exc
    db.refresh(person)
    return person


@router.put("/admin/persons/{person_id}", response_model=PersonOut)
def update_person(
    person_id: str,
    payload: PersonUpdate,
    _: Admin = Depends(current_admin),
    db: Session = Depends(get_db),
):
    person = db.get(Person, person_id)
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(person, field, value)
    person.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(person)
    return person


@router.delete("/admin/persons/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_person(
    person_id: str,
    _: Admin = Depends(current_admin),
    db: Session = Depends(get_db),
):
    person = db.get(Person, person_id)
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
    delete_person_vectors(person_id)
    db.delete(person)
    db.commit()
    return None


@router.post("/admin/persons/{person_id}/images", status_code=status.HTTP_201_CREATED)
async def upload_face_image(
    person_id: str,
    file: UploadFile = File(...),
    _: Admin = Depends(current_admin),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    person = db.get(Person, person_id)
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Empty file")

    suffix = Path(file.filename or "face.jpg").suffix or ".jpg"
    object_key = f"{person_id}/{uuid4()}{suffix.lower()}"
    upload_bytes(settings.minio_face_bucket, object_key, image_bytes, file.content_type or "image/jpeg")

    image = FaceImage(
        person_id=person.id,
        object_key=object_key,
        original_filename=file.filename or "face.jpg",
        status="pending",
    )
    db.add(image)
    db.flush()

    job = Job(
        type="EMBED_FACE_IMAGE",
        status="pending",
        payload_json=json.dumps({"face_image_id": image.id}, ensure_ascii=False),
    )
    db.add(job)
    db.commit()
    enqueue_job(job.id)
    return {"face_image_id": image.id, "job_id": job.id, "status": "pending"}


@router.get("/admin/jobs", response_model=list[JobOut])
def list_jobs(
    _: Admin = Depends(current_admin),
    db: Session = Depends(get_db),
):
    return db.query(Job).order_by(Job.created_at.desc()).limit(100).all()


@router.get("/admin/logs", response_model=list[LogOut])
def list_logs(
    _: Admin = Depends(current_admin),
    db: Session = Depends(get_db),
):
    return db.query(RecognitionLog).order_by(RecognitionLog.created_at.desc()).limit(100).all()


@router.get("/admin/settings")
def get_admin_settings(
    _: Admin = Depends(current_admin),
    db: Session = Depends(get_db),
):
    return {"face_match_threshold": threshold_from_db(db)}


@router.put("/admin/settings/threshold")
def update_threshold(
    payload: ThresholdUpdate,
    _: Admin = Depends(current_admin),
    db: Session = Depends(get_db),
):
    row = db.get(Setting, "face_match_threshold")
    if not row:
        row = Setting(key="face_match_threshold", value=str(payload.threshold))
        db.add(row)
    else:
        row.value = str(payload.threshold)
        row.updated_at = datetime.utcnow()
    db.commit()
    return {"face_match_threshold": payload.threshold}


@router.post("/recognition/frame")
async def recognize_frame(
    file: UploadFile = File(...),
    camera_id: str = Form(default="default-camera"),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Empty file")

    vector, bbox = embedding_from_bytes(image_bytes)
    candidates = search_faces(vector, limit=5)
    threshold = threshold_from_db(db)

    top = candidates[0] if candidates else None
    confidence = float(getattr(top, "score", 0.0) or 0.0) if top else 0.0
    payload = getattr(top, "payload", {}) if top else {}
    person = db.get(Person, payload.get("person_id")) if payload.get("person_id") else None

    if person and person.active and confidence >= threshold:
        result = "authorized"
        person_id = person.id
        person_name = person.full_name
    else:
        result = "unknown"
        person_id = None
        person_name = None

    snapshot_key = f"{datetime.utcnow().strftime('%Y/%m/%d')}/{uuid4()}.jpg"
    upload_bytes(settings.minio_snapshot_bucket, snapshot_key, image_bytes, file.content_type or "image/jpeg")

    log = RecognitionLog(
        person_id=person_id,
        person_name=person_name,
        result=result,
        confidence=confidence,
        camera_id=camera_id,
        snapshot_key=snapshot_key,
        bbox_json=json.dumps(bbox),
    )
    db.add(log)
    db.commit()

    return {
        "result": result,
        "person": {"id": person_id, "name": person_name} if person_id else None,
        "confidence": confidence,
        "threshold": threshold,
        "bbox": bbox,
        "snapshot_url": f"/api/files/{settings.minio_snapshot_bucket}/{snapshot_key}",
        "created_at": log.created_at.isoformat(),
    }


@router.get("/files/{bucket}/{object_key:path}")
def read_file(bucket: str, object_key: str):
    data = download_bytes(bucket, object_key)
    return StreamingResponse(BytesIO(data), media_type="image/jpeg")

