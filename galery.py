from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.templating import Jinja2Templates


app = FastAPI()
templates = Jinja2Templates(
    directory=str(Path(__file__).resolve().parent / "templates")
)

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 5 * 1024 * 1024
ALLOWED_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
}

photos: dict[str, dict[str, object]] = {}


@app.get("/")
def gallery_page(request: Request):
    sorted_photos = sorted(
        photos.values(),
        key=lambda photo: photo["uploaded_at"],
        reverse=True,
    )
    return templates.TemplateResponse(
        request=request,
        name="galery.html",
        context={"photos": sorted_photos},
    )


@app.post("/photos/upload", status_code=status.HTTP_201_CREATED)
async def upload_photo(file: UploadFile):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPEG and PNG images are allowed",
        )

    content = await file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Photo must be no larger than 5MB",
        )

    is_jpeg = content.startswith(b"\xff\xd8\xff")
    is_png = content.startswith(b"\x89PNG\r\n\x1a\n")
    if (file.content_type == "image/jpeg" and not is_jpeg) or (
        file.content_type == "image/png" and not is_png
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match JPEG or PNG format",
        )

    filename = f"{uuid4().hex}{ALLOWED_TYPES[file.content_type]}"
    (UPLOAD_DIR / filename).write_bytes(content)
    photos[filename] = {
        "filename": filename,
        "uploaded_at": datetime.now(timezone.utc),
    }

    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/photos/list")
def list_photos():
    sorted_photos = sorted(
        photos.values(),
        key=lambda photo: photo["uploaded_at"],
        reverse=True,
    )
    return [f"/photos/{photo['filename']}" for photo in sorted_photos]


@app.get("/photos/{filename}")
def get_photo(filename: str):
    if filename not in photos:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found",
        )

    file_path = UPLOAD_DIR / filename
    if not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found",
        )

    media_type = "image/png" if file_path.suffix == ".png" else "image/jpeg"
    return FileResponse(path=file_path, media_type=media_type)

