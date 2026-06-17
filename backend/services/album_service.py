"""
album_service.py
Stores album metadata as a single JSON file inside S3.
Key: gallery/_meta/albums.json
"""

import json
import time
import uuid
from botocore.exceptions import ClientError

from s3_client import s3, BUCKET, albums_meta_key
from models.schemas import Album, AlbumCreate, AlbumUpdate


def _read_albums() -> list[dict]:
    """Fetch albums.json from S3. Returns empty list if not found."""
    try:
        response = s3.get_object(Bucket=BUCKET, Key=albums_meta_key())
        return json.loads(response["Body"].read())
    except ClientError as e:
        if e.response["Error"]["Code"] in ("NoSuchKey", "404"):
            return []
        raise


def _write_albums(albums: list[dict]) -> None:
    """Persist albums list back to S3 as JSON."""
    s3.put_object(
        Bucket=BUCKET,
        Key=albums_meta_key(),
        Body=json.dumps(albums, indent=2).encode(),
        ContentType="application/json",
    )


# ── Public API ───────────────────────────────────────────────────────────────

def list_albums() -> list[Album]:
    raw = _read_albums()
    return [Album(**a) for a in raw]


def create_album(data: AlbumCreate) -> Album:
    albums = _read_albums()
    album = Album(
        id=str(uuid.uuid4()),
        name=data.name,
        description=data.description or "",
        color=data.color or "#c9a96e",
        created=int(time.time() * 1000),
    )
    albums.append(album.model_dump())
    _write_albums(albums)
    return album


def update_album(album_id: str, data: AlbumUpdate) -> Album:
    albums = _read_albums()
    for alb in albums:
        if alb["id"] == album_id:
            if data.name is not None: alb["name"] = data.name
            if data.description is not None: alb["description"] = data.description
            if data.color is not None: alb["color"] = data.color
            _write_albums(albums)
            return Album(**alb)
    return None


def delete_album(album_id: str) -> bool:
    albums = _read_albums()
    filtered = [a for a in albums if a["id"] != album_id]
    if len(filtered) == len(albums):
        return False
    _write_albums(filtered)
    return True
