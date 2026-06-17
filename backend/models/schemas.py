"""
schemas.py
All Pydantic models used for request bodies and API responses.
"""

from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ── Albums ───────────────────────────────────────────────────────────────────

class AlbumCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = ""
    color: Optional[str] = "#c9a96e"


class AlbumUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=120)
    description: Optional[str] = None
    color: Optional[str] = None


class Album(BaseModel):
    id: str
    name: str
    description: str = ""
    color: str = "#c9a96e"
    created: int                # Unix ms timestamp


class AlbumListResponse(BaseModel):
    albums: list[Album]


class AlbumResponse(BaseModel):
    album: Album


# ── Images ───────────────────────────────────────────────────────────────────

class Image(BaseModel):
    id: str                     # same as S3 key (stable identifier)
    key: str                    # full S3 object key
    name: str                   # filename
    album_id: Optional[str]     # album UUID or None
    size: int                   # bytes
    last_modified: datetime
    url: str                    # pre-signed GET URL


class ImageListResponse(BaseModel):
    images: list[Image]
    next_continuation_token: Optional[str] = None
    is_truncated: bool = False


class UploadResponse(BaseModel):
    uploaded: list[Image]


class PresignUploadRequest(BaseModel):
    filename: str
    content_type: str
    album_id: Optional[str] = None


class PresignUploadResponse(BaseModel):
    upload_url: str
    key: str


class MoveRequest(BaseModel):
    key: str
    target_album_id: Optional[str] = None


class MoveResponse(BaseModel):
    new_key: str
    url: str


class BulkDeleteRequest(BaseModel):
    keys: list[str] = Field(..., min_length=1)


class BulkDeleteResponse(BaseModel):
    success: bool
    deleted: int


class DeleteResponse(BaseModel):
    success: bool
    deleted_key: str


# ── Health ───────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    bucket: str
    region: str
    prefix: str
    timestamp: datetime
