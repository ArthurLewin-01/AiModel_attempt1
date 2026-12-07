from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app import matcher

STATIC = Path(__file__).resolve().parent.parent / "static"
app = FastAPI(title="Campus Lost & Found")


@app.get("/api/items")
def items():
    return matcher.ITEMS


@app.post("/api/search")
async def search(query: str = Form(""), photo: UploadFile | None = File(None)):
    data = await photo.read() if photo and photo.filename else None
    try:
        return matcher.search(query, data, photo.content_type if photo else "image/jpeg")
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"Gemini request failed: {e}")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
