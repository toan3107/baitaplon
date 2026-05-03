from io import BytesIO

import boto3
from botocore.client import Config

from app.config import get_settings


def get_s3_client():
    settings = get_settings()
    return boto3.client(
        "s3",
        endpoint_url=settings.minio_endpoint,
        aws_access_key_id=settings.minio_access_key,
        aws_secret_access_key=settings.minio_secret_key,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1",
    )


def ensure_buckets() -> None:
    settings = get_settings()
    client = get_s3_client()
    existing = {bucket["Name"] for bucket in client.list_buckets().get("Buckets", [])}
    for bucket in [settings.minio_face_bucket, settings.minio_snapshot_bucket]:
        if bucket not in existing:
            client.create_bucket(Bucket=bucket)


def upload_bytes(bucket: str, key: str, data: bytes, content_type: str = "image/jpeg") -> None:
    get_s3_client().upload_fileobj(
        BytesIO(data),
        bucket,
        key,
        ExtraArgs={"ContentType": content_type},
    )


def download_bytes(bucket: str, key: str) -> bytes:
    response = get_s3_client().get_object(Bucket=bucket, Key=key)
    return response["Body"].read()

