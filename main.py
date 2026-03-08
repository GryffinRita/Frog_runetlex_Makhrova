import asyncio
import csv
import io
import json
import os
import zipfile

import httpx
from docx import Document
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

load_dotenv()

GEMINI_API_KEY_ENV = os.getenv("GEMINI_API_KEY", "")
GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
MAX_FILES = 20

SUMMARIZE_PROMPT = (
    "Сделай суммаризацию документа на русском языке.\n"
    "Объём — от 500 до 1500 символов в зависимости от сложности документа.\n"
    "Структурируй по смысловым блокам с короткими подзаголовками (жирным).\n"
    "Всегда указывай: тип документа, стороны/участников, суть и ключевые данные (суммы, даты, адреса, номера), итог или требования.\n"
    "Если каких-то данных нет — пропускай этот блок.\n"
    "Отвечай только суммаризацией, без вводных и заключительных фраз.\n\n"
)

app = FastAPI(title="DOCX Summarizer")

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    return FileResponse("static/index.html")


def _resolve_api_key(from_request: str) -> str:
    """Return key from request if provided, otherwise fall back to .env."""
    key = from_request.strip() if from_request else ""
    return key if key else GEMINI_API_KEY_ENV


def _mask_api_key(key: str) -> str:
    """Mask API key: show first 4 chars, then asterisks."""
    if not key:
        return ""
    visible = min(4, len(key))
    return key[:visible] + "*" * (len(key) - visible)


def _docx_to_text(content: bytes) -> str:
    """Extract plain text from DOCX bytes."""
    doc = Document(io.BytesIO(content))
    paragraphs = [p.text for p in doc.paragraphs]
    return "\n".join(paragraphs)


@app.get("/api/key-status")
async def key_status():
    """Return masked API key from .env so the frontend can show its status."""
    if not GEMINI_API_KEY_ENV:
        return {"configured": False, "masked": ""}
    return {"configured": True, "masked": _mask_api_key(GEMINI_API_KEY_ENV)}


@app.post("/convert")
async def convert(
    files: list[UploadFile] = File(...),
    api_key: str = Form(default=""),
):
    """Convert up to 20 DOCX files to TXT and return as a ZIP archive."""
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"Максимум {MAX_FILES} файлов за один раз.")

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for upload in files:
            if not upload.filename.lower().endswith(".docx"):
                continue
            content = await upload.read()
            try:
                text = _docx_to_text(content)
                txt_name = os.path.splitext(upload.filename)[0] + ".txt"
                zf.writestr(txt_name, "\ufeff" + text)
            except Exception as e:
                err_name = os.path.splitext(upload.filename)[0] + "_ERROR.txt"
                zf.writestr(err_name, f"Ошибка обработки: {e}")

    zip_buffer.seek(0)
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=converted_txts.zip"},
    )


async def _summarize_one(filename: str, text: str, api_key: str) -> tuple[str, str]:
    """Send a single text to Google Gemini API and return the summary."""
    if not api_key:
        return filename, "⚠ GEMINI_API_KEY не задан — введите ключ в поле на странице или добавьте в .env."

    url = f"{GEMINI_ENDPOINT}?key={api_key}"

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": SUMMARIZE_PROMPT + text[:50000]}
                ]
            }
        ],
        "generationConfig": {
            "maxOutputTokens": 4096,
            "temperature": 0.3,
        },
    }
    headers = {"Content-Type": "application/json; charset=utf-8"}

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                url,
                content=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers=headers,
            )

            if response.status_code != 200:
                return filename, f"Ошибка API ({response.status_code}): {response.text}"

            data = response.json()
            try:
                summary = data["candidates"][0]["content"]["parts"][0]["text"]
                return filename, summary.strip()
            except (KeyError, IndexError) as e:
                return filename, f"Ошибка разбора ответа: {e}. Ответ: {json.dumps(data, ensure_ascii=False)[:500]}"

    except Exception as e:
        return filename, f"Ошибка соединения: {e}"


@app.post("/summarize")
async def summarize(
    files: list[UploadFile] = File(...),
    api_key: str = Form(default=""),
):
    """Summarize up to 20 DOCX files via Gemini API and return a CSV."""
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=400, detail=f"Максимум {MAX_FILES} файлов за один раз.")

    resolved_key = _resolve_api_key(api_key)

    tasks = []
    for upload in files:
        if not upload.filename.lower().endswith(".docx"):
            continue
        content = await upload.read()
        try:
            text = _docx_to_text(content)
        except Exception as e:
            text = f"[Ошибка чтения DOCX: {e}]"
        tasks.append(_summarize_one(upload.filename, text, resolved_key))

    if not tasks:
        raise HTTPException(status_code=400, detail="Нет корректных DOCX-файлов.")

    results: list[tuple[str, str]] = await asyncio.gather(*tasks)

    csv_buffer = io.StringIO()
    writer = csv.writer(csv_buffer, quoting=csv.QUOTE_ALL)
    writer.writerow(["Имя файла", "Суммаризация"])
    for filename, summary in results:
        writer.writerow([filename, summary])

    csv_bytes = ("\ufeff" + csv_buffer.getvalue()).encode("utf-8")
    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=summaries.csv"},
    )