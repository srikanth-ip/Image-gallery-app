"""
routers/images.py
All image endpoints: list, upload (multipart), presign, move, delete, bulk-delete.
"""

from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status

from services import image_service
from models.schemas import (
    BulkDeleteRequest,
    BulkDeleteResponse,
    DeleteResponse,
    ImageListResponse,
    MoveRequest,
    MoveResponse,
    PresignUploadRequest,
    PresignUploadResponse,
    UploadResponse,
)

router = APIRouter(prefix="/api/images", tags=["Images"])


# ── List ─────────────────────────────────────────────────────────────────────

@router.get("", response_model=ImageListResponse, summary="List images from S3")
def list_images(
    album_id:            Optional[str] = Query(None,  description="Filter by album ID"),
    limit:               int           = Query(500,   description="Max results per page"),
    continuation_token:  Optional[str] = Query(None,  description="S3 pagination token"),
):
    result = image_service.list_images(
        album_id=album_id,
        limit=limit,
        continuation_token=continuation_token,
    )
    return ImageListResponse(**result)


# ── Refresh signed URL ───────────────────────────────────────────────────────

@router.get("/sign", summary="Get a fresh pre-signed GET URL")
def sign_url(key: str = Query(..., description="S3 object key")):
    """
    Use this when a previously returned pre-signed URL has expired (after 1 h).
    Pass the image's `key` field to get a new URL.
    """
    url = image_service.refresh_signed_url(key)
    return {"url": url}


# ── Upload (multipart) ───────────────────────────────────────────────────────

@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload one or more images (multipart/form-data)",
)
async def upload_images(
    files:    list[UploadFile] = File(...,  description="One or more image files"),
    album_id: Optional[str]   = Form(None, description="Target album ID (optional)"),
):
    """
    Accepts multipart/form-data.
    Field name: `files` (repeat for multiple files).
    Optional field: `album_id`.
    Files are streamed directly to S3.
    """
    ALLOWED_TYPES = {
        "image/jpeg", "image/png", "image/gif",
        "image/webp", "image/heic", "image/avif", "image/bmp", "image/tiff",
    }

    uploaded = []
    for file in files:
        if file.content_type not in ALLOWED_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file.content_type}. "
                       f"Allowed: {', '.join(ALLOWED_TYPES)}",
            )

        data = await file.read()

        if len(data) > 50 * 1024 * 1024:   # 50 MB limit
            raise HTTPException(
                status_code=413,
                detail=f"{file.filename} exceeds the 50 MB size limit.",
            )

        img = image_service.upload_file(
            file_data=data,
            original_filename=file.filename or "image.jpg",
            content_type=file.content_type or "image/jpeg",
            album_id=album_id or None,
        )
        uploaded.append(img)

    return UploadResponse(uploaded=uploaded)


# ── Presigned PUT (direct browser → S3) ─────────────────────────────────────

@router.post(
    "/presign-upload",
    response_model=PresignUploadResponse,
    summary="Get a pre-signed PUT URL for direct browser → S3 upload",
)
def presign_upload(req: PresignUploadRequest):
    """
    Use when you want to upload large files directly from the browser to S3
    without routing through this server.
    Returns a PUT URL valid for 10 minutes.
    """
    return image_service.presign_upload(req)


# ── Move ─────────────────────────────────────────────────────────────────────

@router.put("/move", response_model=MoveResponse, summary="Move image to a different album")
def move_image(req: MoveRequest):
    """
    Copies the object to the new album prefix then deletes the original.
    Pass `target_album_id=null` to move to Uncategorized.
    """
    try:
        result = image_service.move_image(req.key, req.target_album_id)
        return MoveResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Bulk delete ──────────────────────────────────────────────────────────────

@router.post(
    "/bulk-delete",
    response_model=BulkDeleteResponse,
    summary="Delete multiple images from S3",
)
def bulk_delete(req: BulkDeleteRequest):
    deleted = image_service.bulk_delete_images(req.keys)
    return BulkDeleteResponse(success=True, deleted=deleted)


# ── Single delete ─────────────────────────────────────────────────────────────

@router.delete(
    "/{key:path}",
    response_model=DeleteResponse,
    summary="Delete a single image from S3",
)
def delete_image(key: str):
    """
    `key` is the full S3 object key, URL-encoded if it contains slashes.
    Example: DELETE /api/images/gallery%2Falbums%2Fabc%2Fphoto.jpg
    """
    image_service.delete_image(key)
    return DeleteResponse(success=True, deleted_key=key)
