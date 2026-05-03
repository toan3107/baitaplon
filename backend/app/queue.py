import json

import redis

from app.config import get_settings

QUEUE_NAME = "face_jobs"


def get_redis():
    return redis.Redis.from_url(get_settings().redis_url, decode_responses=True)


def enqueue_job(job_id: str) -> None:
    get_redis().rpush(QUEUE_NAME, json.dumps({"job_id": job_id}))

