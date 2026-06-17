"""
routers/albums.py
CRUD endpoints for albums stored as JSON metadata in S3.
"""

from fastapi import APIRouter, HTTPException, status

from services import album_service
from models.schemas import (
    AlbumCreate,
    AlbumListResponse,
    AlbumResponse,
    AlbumUpdate,
    DeleteResponse,
)

router = APIRouter(prefix="/api/albums", tags=["Albums"])


@router.get("", response_model=AlbumListResponse, summary="List all albums")
def list_albums():
    albums = album_service.list_albums()
    return AlbumListResponse(albums=albums)


@router.post("", response_model=AlbumResponse, status_code=status.HTTP_201_CREATED, summary="Create album")
def create_album(data: AlbumCreate):
    album = album_service.create_album(data)
    return AlbumResponse(album=album)


@router.put("/{album_id}", response_model=AlbumResponse, summary="Update album")
def update_album(album_id: str, data: AlbumUpdate):
    album = album_service.update_album(album_id, data)
    if not album:
        raise HTTPException(status_code=404, detail="Album not found")
    return AlbumResponse(album=album)


@router.delete("/{album_id}", response_model=DeleteResponse, summary="Delete album")
def delete_album(album_id: str):
    """
    Deletes the album record.
    Images already stored in S3 are NOT deleted — they remain
    under the albums/<id>/ prefix and appear as uncategorized in the UI.
    """
    deleted = album_service.delete_album(album_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Album not found")
    return DeleteResponse(success=True, deleted_key=album_id)
