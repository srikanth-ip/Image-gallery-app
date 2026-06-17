"""
image_service.py
All S3 image operations: list, upload, delete, move, presign.
"""

import os
import re
import time
from datetime import datetime, timezone

from s3_client import s3, BUCKET, PREFIX, image_key, presigned_get
from models.schemas import Image, PresignUploadRequest, PresignUploadResponse


# Image file extensions considered valid
IMAGE_EXTS = re.compile(r"\.(jpe?g|png|gif|webp|heic|avif|bmp|tiff?)$", re.IGNORECASE)


def _parse_image(obj: dict) -> Image:
    """
    Convert a raw S3 ListObjectsV2 item into an Image schema.
    Returns None if the object is not a recognised image file.
    """
    key: str = obj["Key"]

    # Skip non-image keys (e.g. folder markers, metadata JSON)
    filename = key.rsplit("/", 1)[-1]
    if not IMAGE_EXTS.search(filename):
        return None

    # Derive albumId from key structure:
    #   gallery/albums/<albumId>/<filename>  → album_id = <albumId>
    #   gallery/uncategorized/<filename>     → album_id = None
    rel = key[len(PREFIX):]          # strip leading prefix
    parts = rel.split("/")
    album_id = parts[1] if parts[0] == "albums" and len(parts) >= 3 else None

    url = presigned_get(key, expires=3600)

    return Image(
        id=key,
        key=key,
        name=filename,
        album_id=album_id,
        size=obj.get("Size", 0),
        last_modified=obj.get("LastModified", datetime.now(timezone.utc)),
        url=url,
    )


# ── List ─────────────────────────────────────────────────────────────────────

def list_images(
    album_id: str = None,
    limit: int = 500,
    continuation_token: str = None,
) -> dict:
    """
    List images from S3.
    If album_id is given, list only that album's folder.
    Otherwise list the entire PREFIX.
    """
    list_prefix = f"{PREFIX}albums/{album_id}/" if album_id else PREFIX

    kwargs: dict = dict(Bucket=BUCKET, Prefix=list_prefix, MaxKeys=limit)
    if continuation_token:
        kwargs["ContinuationToken"] = continuation_token

    response = s3.list_objects_v2(**kwargs)

    images: list[Image] = []
    for obj in response.get("Contents", []):
        img = _parse_image(obj)
        if img:
            images.append(img)

    return {
        "images": images,
        "next_continuation_token": response.get("NextContinuationToken"),
        "is_truncated": response.get("IsTruncated", False),
    }


# ── Upload ───────────────────────────────────────────────────────────────────

def _safe_filename(original: str) -> str:
    """Strip unsafe characters and append a timestamp to avoid collisions."""
    base, ext = os.path.splitext(original)
    safe_base = re.sub(r"[^\w\-. ]", "_", base)[:100]
    return f"{safe_base}_{int(time.time() * 1000)}{ext}"


def upload_file(
    file_data: bytes,
    original_filename: str,
    content_type: str,
    album_id: str = None,
) -> Image:
    """Upload a single image to S3 and return its Image schema."""
    filename = _safe_filename(original_filename)
    key      = image_key(album_id, filename)

    s3.put_object(
        Bucket=BUCKET,
        Key=key,
        Body=file_data,
        ContentType=content_type,
        Metadata={
            "original-name": original_filename,
            "album-id":      album_id or "",
            "uploaded-at":   datetime.now(timezone.utc).isoformat(),
        },
    )

    # Fetch object metadata to get accurate size / last_modified
    head = s3.head_object(Bucket=BUCKET, Key=key)

    return Image(
        id=key,
        key=key,
        name=original_filename,
        album_id=album_id,
        size=head["ContentLength"],
        last_modified=head["LastModified"],
        url=presigned_get(key, expires=3600),
    )


# ── Presigned PUT (direct browser → S3 upload) ───────────────────────────────

def presign_upload(req: PresignUploadRequest) -> PresignUploadResponse:
    filename = _safe_filename(req.filename)
    key      = image_key(req.album_id, filename)

    upload_url = s3.generate_presigned_url(
        "put_object",
        Params={
            "Bucket":      BUCKET,
            "Key":         key,
            "ContentType": req.content_type,
        },
        ExpiresIn=600,   # 10 minutes
    )
    return PresignUploadResponse(upload_url=upload_url, key=key)


# ── Refresh signed URL ───────────────────────────────────────────────────────

def refresh_signed_url(key: str) -> str:
    """Return a fresh pre-signed GET URL for an existing S3 key."""
    return presigned_get(key, expires=3600)


# ── Move (copy → delete) ─────────────────────────────────────────────────────

def move_image(key: str, target_album_id: str) -> dict:
    """
    Move an image to a different album by copying to new key then deleting old.
    Returns {"new_key": str, "url": str}.
    """
    filename = key.rsplit("/", 1)[-1]
    new_key  = image_key(target_album_id, filename)

    s3.copy_object(
        Bucket=BUCKET,
        CopySource={"Bucket": BUCKET, "Key": key},
        Key=new_key,
    )
    s3.delete_object(Bucket=BUCKET, Key=key)

    return {"new_key": new_key, "url": presigned_get(new_key, expires=3600)}


# ── Delete ───────────────────────────────────────────────────────────────────

def delete_image(key: str) -> None:
    """Delete a single image from S3."""
    s3.delete_object(Bucket=BUCKET, Key=key)


def bulk_delete_images(keys: list[str]) -> int:
    """
    Delete up to 1000 images per S3 request (AWS hard limit).
    Returns total number deleted.
    """
    deleted = 0
    # Chunk into 1000-item batches
    for i in range(0, len(keys), 1000):
        chunk = keys[i : i + 1000]
        s3.delete_objects(
            Bucket=BUCKET,
            Delete={"Objects": [{"Key": k} for k in chunk], "Quiet": True},
        )
        deleted += len(chunk)
    return deleted
