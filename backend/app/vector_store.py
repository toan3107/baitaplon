from uuid import uuid4

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    PointStruct,
    VectorParams,
)

from app.config import get_settings
from app.face_engine import VECTOR_SIZE


def get_client() -> QdrantClient:
    return QdrantClient(url=get_settings().qdrant_url)


def ensure_collection() -> None:
    settings = get_settings()
    client = get_client()
    collections = client.get_collections().collections
    if any(item.name == settings.qdrant_collection for item in collections):
        return
    client.create_collection(
        collection_name=settings.qdrant_collection,
        vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
    )


def upsert_face_vector(vector: list[float], payload: dict) -> str:
    settings = get_settings()
    point_id = str(uuid4())
    get_client().upsert(
        collection_name=settings.qdrant_collection,
        points=[PointStruct(id=point_id, vector=vector, payload=payload)],
    )
    return point_id


def delete_person_vectors(person_id: str) -> None:
    settings = get_settings()
    get_client().delete(
        collection_name=settings.qdrant_collection,
        points_selector=FilterSelector(
            filter=Filter(
                must=[FieldCondition(key="person_id", match=MatchValue(value=person_id))]
            )
        ),
    )


def search_faces(vector: list[float], limit: int = 5):
    settings = get_settings()
    client = get_client()
    try:
        return client.search(
            collection_name=settings.qdrant_collection,
            query_vector=vector,
            limit=limit,
            with_payload=True,
        )
    except AttributeError:
        result = client.query_points(
            collection_name=settings.qdrant_collection,
            query=vector,
            limit=limit,
            with_payload=True,
        )
        return result.points
