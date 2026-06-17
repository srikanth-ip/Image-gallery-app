# Personal Gallery

Personal image gallery — FastAPI backend + HTML/JS frontend.  
All images are stored in and served directly from **AWS S3**.

---

## Project Structure

```
lumina-gallery/
├── backend/
│   ├── main.py              ← FastAPI app entry point
│   ├── config.py            ← Settings loaded from .env
│   ├── s3_client.py         ← boto3 S3 client + key helpers
│   ├── schemas.py           ← Pydantic request/response models
│   ├── album_service.py     ← Album CRUD (metadata stored in S3)
│   ├── image_service.py     ← Image list / upload / delete / move
│   ├── routers/
│   │   ├── albums.py        ← /api/albums endpoints
│   │   └── images.py        ← /api/images endpoints
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    └── index.html           ← Single-file gallery UI
```

---

## Backend Setup

### 1. Install Python dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Create your `.env` file

```bash
cp .env.example .env
```

Edit `.env` and fill in your AWS credentials:


### 3. Configure your S3 bucket CORS policy

In the AWS S3 console → your bucket → Permissions → CORS, add:

```json
[
  {
    "AllowedHeaders": ["*"],
    "AllowedMethods": ["GET", "PUT", "POST", "DELETE", "HEAD"],
    "AllowedOrigins": ["http://localhost:5500", "http://127.0.0.1:5500"],
    "ExposeHeaders": ["ETag"]
  }
]
```

### 4. Required IAM permissions for your AWS user

```json
{
  "Effect": "Allow",
  "Action": [
    "s3:GetObject",
    "s3:PutObject",
    "s3:DeleteObject",
    "s3:ListBucket",
    "s3:HeadObject",
    "s3:CopyObject"
  ],
  "Resource": [
    "arn:aws:s3:::my-lumina-gallery-bucket",
    "arn:aws:s3:::my-lumina-gallery-bucket/*"
  ]
}
```

### 5. Start the backend

```bash
uvicorn main:app --reload --port 8000
```

The API is now running at `http://localhost:8000`

- **Swagger UI (interactive docs):** http://localhost:8000/docs  
- **ReDoc:**                         http://localhost:8000/redoc  
- **Health check:**                  http://localhost:8000/api/health  

---

## Frontend Setup

No build step required — it's a single HTML file.

Open `frontend/index.html` in a browser (use Live Server in VS Code, or any static file server):

```bash
# Python quick server
cd frontend
python -m http.server 5500
# then open http://localhost:5500
```

On first load, click **Settings** and set the backend URL to `http://localhost:8000`.

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Server + S3 connectivity check |
| GET | `/api/albums` | List all albums |
| POST | `/api/albums` | Create album |
| PUT | `/api/albums/{id}` | Update album |
| DELETE | `/api/albums/{id}` | Delete album |
| GET | `/api/images` | List images (optional `?album_id=`) |
| GET | `/api/images/sign` | Refresh a pre-signed URL |
| POST | `/api/images/upload` | Upload images (multipart/form-data) |
| POST | `/api/images/presign-upload` | Get pre-signed PUT URL |
| PUT | `/api/images/move` | Move image to another album |
| POST | `/api/images/bulk-delete` | Delete multiple images |
| DELETE | `/api/images/{key}` | Delete single image |

---

## How Images Are Stored in S3

```
gallery/
├── _meta/
│   └── albums.json          ← album metadata
├── albums/
│   └── <album-id>/
│       └── photo_1234.jpg
└── uncategorized/
    └── photo_5678.png
```

Pre-signed GET URLs (valid 1 hour) are returned for every image — works with both public and private buckets.
