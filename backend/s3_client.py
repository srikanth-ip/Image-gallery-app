"""
s3_client.py
Creates and exports a single boto3 S3 client shared across the app.
"""

import boto3
from config import get_settings

_settings = get_settings()

s3 = boto3.client(
    "s3",
    region_name=_settings.aws_region,
    aws_access_key_id=_settings.aws_access_key_id,
    aws_secret_access_key=_settings.aws_secret_access_key,
)

BUCKET = _settings.aws_bucket_name
PREFIX = _settings.aws_folder_prefix   # e.g. "gallery/"


# ── Key helpers ──────────────────────────────────────────────────────────────

def image_key(album_id: str, filename: str) -> str:
    """
    Build the full S3 key for an image.
    With album  → gallery/albums/<album_id>/<filename>
    Without     → gallery/uncategorized/<filename>
    """
    if album_id:
        return f"{PREFIX}albums/{album_id}/{filename}"
    return f"{PREFIX}uncategorized/{filename}"


def albums_meta_key() -> str:
    """S3 key where album metadata JSON is stored."""
    return f"{PREFIX}_meta/albums.json"


def public_url(key: str) -> str:
    return f"https://{BUCKET}.s3.{_settings.aws_region}.amazonaws.com/{key}"


def presigned_get(key: str, expires: int = 3600) -> str:
    """Return a pre-signed GET URL valid for `expires` seconds."""
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": BUCKET, "Key": key},
        ExpiresIn=expires,
    )
