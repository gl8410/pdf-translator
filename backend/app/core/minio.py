import io
from datetime import timedelta
from minio import Minio
from minio.error import S3Error
from app.core.config import settings

_client = None

def get_minio_client() -> Minio:
    global _client
    if _client is None:
        # Determine endpoint (e.g. localhost:9000 or minio:9000)
        endpoint = f"{settings.MINIO_ENDPOINT}:{settings.MINIO_PORT}"
        _client = Minio(
            endpoint,
            access_key=settings.MINIO_ROOT_USER,
            secret_key=settings.MINIO_ROOT_PASSWORD,
            secure=False,  # Set to False for local HTTP MinIO deployments
        )
        # Ensure our bucket exists
        if not _client.bucket_exists(settings.MINIO_BUCKET_NAME):
            _client.make_bucket(settings.MINIO_BUCKET_NAME)
    return _client

def upload_file_to_minio(object_key: str, data: bytes, content_type: str) -> str:
    """Uploads binary data to MinIO bucket and returns the object key."""
    client = get_minio_client()
    client.put_object(
        settings.MINIO_BUCKET_NAME,
        object_key,
        io.BytesIO(data),
        length=len(data),
        content_type=content_type,
    )
    return object_key

def get_object_content(object_key: str) -> bytes:
    """Retrieves binary data from MinIO bucket."""
    client = get_minio_client()
    response = None
    try:
        response = client.get_object(settings.MINIO_BUCKET_NAME, object_key)
        return response.read()
    finally:
        if response:
            response.close()
            response.release_conn()

def delete_file_from_minio(object_key: str) -> None:
    """Safely deletes an object from MinIO."""
    try:
        client = get_minio_client()
        client.remove_object(settings.MINIO_BUCKET_NAME, object_key)
    except S3Error:
        pass

def get_presigned_url(object_key: str, expires_seconds: int = 3600) -> str:
    """Generates a pre-signed URL to view or download a file directly from MinIO."""
    client = get_minio_client()
    return client.presigned_get_object(
        settings.MINIO_BUCKET_NAME,
        object_key,
        expires=timedelta(seconds=expires_seconds),
    )
