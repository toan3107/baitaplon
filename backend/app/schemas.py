from datetime import datetime

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PersonCreate(BaseModel):
    code: str = Field(min_length=2, max_length=80)
    full_name: str = Field(min_length=2, max_length=255)
    role: str = "member"
    active: bool = True
    notes: str | None = None


class PersonUpdate(BaseModel):
    full_name: str | None = None
    role: str | None = None
    active: bool | None = None
    notes: str | None = None


class FaceImageOut(BaseModel):
    id: str
    object_key: str
    original_filename: str
    status: str
    message: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class PersonOut(BaseModel):
    id: str
    code: str
    full_name: str
    role: str
    active: bool
    notes: str | None
    created_at: datetime
    images: list[FaceImageOut] = []

    model_config = {"from_attributes": True}


class JobOut(BaseModel):
    id: str
    type: str
    status: str
    payload_json: str
    error: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LogOut(BaseModel):
    id: str
    person_id: str | None
    person_name: str | None
    result: str
    confidence: float
    camera_id: str
    snapshot_key: str | None
    bbox_json: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ThresholdUpdate(BaseModel):
    threshold: float = Field(ge=0.0, le=1.0)

