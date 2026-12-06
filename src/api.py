"""
api.py - Backend FastAPI pour Docteur Agricole
Expose le pipeline LangGraph via API REST
"""
import json
import asyncio
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query
from typing import List
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.rag_graph import run_consultation, sanitize_text, generate_pdf_from_consultation
from src.db import (
    login, register_user, get_user_by_email, list_consultations,
    list_consultations_by_user, get_consultation_by_id, save_consultation,
    list_users, delete_user, update_user_role, change_password,
    update_user_language
)
from src.config import GROQ_API_KEY
from src.config import DATA_DIR
import tempfile
import httpx
import asyncio

app = FastAPI(title="Docteur Agricole API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── MODELES ──

class LoginRequest(BaseModel):
    email: str
    password: str

class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str
    language: str = "fr"

class ConsultationRequest(BaseModel):
    crop: str
    environment: str
    user_notes: str
    location: str = None
    language: str = "fr"
    user_id: int = None
    latitude: float = None
    longitude: float = None

class PasswordRequest(BaseModel):
    old_password: str
    new_password: str


# ── AUTH ──

@app.post("/api/auth/login")
async def api_login(req: LoginRequest):
    user = login(req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Identifiants incorrects")
    return {
        "id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "avatar": user.get("avatar"),
        "language": user.get("language", "fr"),
    }

@app.post("/api/auth/register")
async def api_register(req: RegisterRequest):
    existing = get_user_by_email(req.email)
    if existing:
        raise HTTPException(status_code=400, detail="Cet email est deja utilise")
    user = register_user(req.email, req.password, req.name, language=req.language)
    if not user:
        raise HTTPException(status_code=500, detail="Erreur creation compte")
    user["avatar"] = None
    return user

class LanguageRequest(BaseModel):
    language: str

@app.put("/api/auth/language/{user_id}")
async def api_update_language(user_id: int, body: LanguageRequest):
    ok = update_user_language(user_id, body.language)
    if not ok:
        raise HTTPException(status_code=404, detail="Utilisateur non trouve")
    return {"message": "Langue mise a jour", "language": body.language}

@app.post("/api/auth/change-password/{user_id}")
async def api_change_password(user_id: int, body: PasswordRequest):
    ok = change_password(user_id, body.old_password, body.new_password)
    if not ok:
        raise HTTPException(status_code=400, detail="Ancien mot de passe incorrect")
    return {"message": "Mot de passe mis a jour"}


@app.post("/api/auth/avatar/{user_id}")
async def upload_avatar(user_id: int, avatar: UploadFile = File(...)):
    """Upload photo de profil."""
    from src.config import DATA_DIR
    avatars_dir = DATA_DIR / "avatars"
    avatars_dir.mkdir(parents=True, exist_ok=True)

    suffix = Path(avatar.filename).suffix if avatar.filename else ".jpg"
    filename = f"avatar_{user_id}{suffix}"
    dest = avatars_dir / filename
    content = await avatar.read()
    dest.write_bytes(content)

    import psycopg2
    from src.db import DATABASE_CONFIG
    conn = psycopg2.connect(**DATABASE_CONFIG)
    cur = conn.cursor()
    cur.execute("UPDATE users SET avatar = %s WHERE id = %s", (str(dest), user_id))
    conn.commit()
    cur.close(); conn.close()

    return {"avatar_path": str(dest)}


# ── CONSULTATION / DIAGNOSTIC ──

@app.post("/api/speech-to-text")
async def speech_to_text(
    audio: UploadFile = File(...),
    language: str = Form("fr"),
):
    """Transcrit un fichier audio en texte via Groq Whisper."""
    content = await audio.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(400, "Fichier audio trop volumineux (max 10 Mo)")

    suffix = Path(audio.filename).suffix if audio.filename else ".webm"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    def _call_whisper():
        with open(tmp_path, "rb") as f:
            resp = httpx.Client(timeout=30).post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                files={"file": (audio.filename, f, audio.content_type or "audio/webm")},
                data={"model": "whisper-large-v3", "language": language},
            )
        return resp

    try:
        resp = await asyncio.to_thread(_call_whisper)
        if resp.status_code != 200:
            raise HTTPException(502, f"Erreur Whisper: {resp.text}")
        return {"text": resp.json().get("text", "")}
    finally:
        Path(tmp_path).unlink(missing_ok=True)


@app.post("/api/diagnostic")
async def api_diagnostic(
    crop: str = Form(...),
    environment: str = Form(...),
    user_notes: str = Form(...),
    location: str = Form(None),
    language: str = Form("fr"),
    user_id: int = Form(None),
    latitude: float = Form(None),
    longitude: float = Form(None),
    image: UploadFile = File(None),
):
    image_path = None
    if image:
        img_dir = DATA_DIR / "uploads"
        img_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ext = image.filename.split(".")[-1] if "." in image.filename else "jpg"
        image_path = str(img_dir / f"upload_{timestamp}.{ext}")
        with open(image_path, "wb") as f:
            f.write(await image.read())

    thread_id = f"api_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    try:
        result = await run_consultation({
            "crop": crop,
            "environment": environment,
            "user_notes": user_notes,
            "location": location,
            "language": language,
            "image_path": image_path,
            "user_id": user_id,
            "latitude": latitude,
            "longitude": longitude,
        }, thread_id=thread_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "id": result.get("consultation_id"),
        "final_answer": result.get("final_answer", ""),
        "hypotheses": result.get("hypotheses", []),
        "confidence_score": result.get("confidence_score", 0),
        "quality_score": result.get("quality_score", 0),
        "iteration": result.get("iteration", 1),
        "total_chunks_found": result.get("total_chunks_found", 0),
        "pdf_filename": result.get("pdf_filename"),
        "pdf_path": result.get("pdf_path"),
        "consultation_id": result.get("consultation_id"),
        "vision_analysis": result.get("vision_analysis"),
        "has_image": result.get("has_image", False),
        "structured_question": result.get("structured_question", ""),
        "critique_report": result.get("critique_report", ""),
        "errors": result.get("errors", []),
    }

@app.post("/api/diagnostic/text")
async def api_diagnostic_text(req: ConsultationRequest):
    thread_id = f"api_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    try:
        result = await run_consultation({
            "crop": req.crop,
            "environment": req.environment,
            "user_notes": req.user_notes,
            "location": req.location,
            "language": req.language,
            "user_id": req.user_id,
            "latitude": req.latitude,
            "longitude": req.longitude,
        }, thread_id=thread_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "final_answer": result.get("final_answer", ""),
        "hypotheses": result.get("hypotheses", []),
        "confidence_score": result.get("confidence_score", 0),
        "quality_score": result.get("quality_score", 0),
        "iteration": result.get("iteration", 1),
        "total_chunks_found": result.get("total_chunks_found", 0),
        "pdf_filename": result.get("pdf_filename"),
        "pdf_path": result.get("pdf_path"),
        "consultation_id": result.get("consultation_id"),
        "has_image": False,
        "structured_question": result.get("structured_question", ""),
        "critique_report": result.get("critique_report", ""),
        "errors": result.get("errors", []),
    }


# ── HISTORIQUE ──

@app.get("/api/consultations")
async def api_consultations(user_id: int = None, limit: int = 20, role: str = "user"):
    if role in ("admin", "chef_d_antenne"):
        consultations = list_consultations(limit=limit)
    elif user_id:
        consultations = list_consultations_by_user(user_id, limit=limit)
    else:
        consultations = []

    result = []
    for c in consultations:
        created = c.get("created_at", "")
        if hasattr(created, "strftime"):
            date_str = created.strftime("%d/%m/%Y %H:%M")
        else:
            date_str = str(created)
        result.append({
            "id": c.get("id"),
            "crop": c.get("crop"),
            "environment": c.get("environment"),
            "location": c.get("location"),
            "user_notes": c.get("user_notes"),
            "answer": c.get("answer"),
            "model_name": c.get("model_name"),
            "pdf_path": c.get("pdf_path"),
            "image_path": c.get("image_path"),
            "created_at": date_str,
        })
    return result

@app.get("/api/consultations/{consultation_id}")
async def api_consultation_detail(consultation_id: int):
    c = get_consultation_by_id(consultation_id)
    if not c:
        raise HTTPException(status_code=404, detail="Consultation non trouvee")
    created = c.get("created_at", "")
    if hasattr(created, "strftime"):
        date_str = created.strftime("%d/%m/%Y %H:%M")
    else:
        date_str = str(created)
    return {
        "id": c.get("id"),
        "crop": c.get("crop"),
        "environment": c.get("environment"),
        "location": c.get("location"),
        "user_notes": c.get("user_notes"),
        "answer": c.get("answer"),
        "model_name": c.get("model_name"),
        "pdf_path": c.get("pdf_path"),
        "image_path": c.get("image_path"),
        "created_at": date_str,
    }

@app.get("/api/consultations/{consultation_id}/pdf")
async def api_consultation_pdf(consultation_id: int):
    c = get_consultation_by_id(consultation_id)
    if not c:
        raise HTTPException(status_code=404, detail="Consultation non trouvee")

    pdf_path = c.get("pdf_path")
    if not pdf_path or not Path(pdf_path).exists():
        pdf_path = generate_pdf_from_consultation(c)
        from src.db import get_connection
        conn = get_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE consultations SET pdf_path = %s WHERE id = %s;", (pdf_path, consultation_id))
        conn.close()

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=Path(pdf_path).name,
    )


# ── ADMIN ──

@app.get("/api/admin/users")
async def api_admin_users():
    return list_users()

@app.delete("/api/admin/users/{user_id}")
async def api_admin_delete_user(user_id: int):
    ok = delete_user(user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Utilisateur non trouve")
    return {"message": "Supprime"}

@app.put("/api/admin/users/{user_id}/role")
async def api_admin_update_role(user_id: int, role: str):
    ok = update_user_role(user_id, role)
    if not ok:
        raise HTTPException(status_code=404, detail="Utilisateur non trouve")
    return {"message": "Role mis a jour"}

@app.get("/api/admin/stats")
async def api_admin_stats():
    consultations = list_consultations(limit=10000)
    users = list_users()
    cultures = set(c["crop"] for c in consultations)
    confs = [c.get("confidence_score", 0) for c in consultations if c.get("confidence_score")]
    avg_conf = sum(confs) / max(len(confs), 1) if confs else 0
    return {
        "total_consultations": len(consultations),
        "total_users": len(users),
        "unique_cultures": len(cultures),
        "avg_confidence": round(avg_conf, 2),
    }

@app.post("/api/admin/upload-pdfs")
async def api_admin_upload_pdfs(files: List[UploadFile] = File(...)):
    """Upload de PDFs dans le dossier admin pour enrichir la base RAG."""
    from src.config import PDFS_ADMIN_DIR
    PDFS_ADMIN_DIR.mkdir(parents=True, exist_ok=True)
    saved = []
    for f in files:
        if not f.filename.lower().endswith(".pdf"):
            continue
        dest = PDFS_ADMIN_DIR / f.filename
        content = await f.read()
        dest.write_bytes(content)
        saved.append(f.filename)
    if not saved:
        raise HTTPException(400, "Aucun fichier PDF valide fourni")
    return {"message": f"{len(saved)} PDF(s) sauvegardee(s)", "files": saved}


@app.post("/api/admin/ingest")
async def api_admin_ingest():
    try:
        from src.ingestion_admin import main as ingest_main
        ingest_main()
        return {"message": "Ingestion terminee"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── METEO ──

@app.get("/api/weather/forecast")
async def api_weather_forecast(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    days: int = Query(7, description="Nombre de jours"),
):
    """Retourne les previsions meteo pour 7 jours."""
    from src.weather_service import get_forecast
    try:
        forecast = await get_forecast(lat, lon, days)
        return forecast
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/weather/alerts")
async def api_weather_alerts(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
):
    """Retourne les alertes meteo pour la zone."""
    from src.weather_service import get_weather_alerts
    try:
        alerts = await get_weather_alerts(lat, lon)
        return {"alerts": alerts}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/weather/agricultural")
async def api_weather_agricultural(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    crop: str = Query(..., description="Culture (tomate, mais, etc.)"),
    language: str = Query("fr", description="Langue (fr/en)"),
):
    """Retourne des conseils agricoles bases sur la meteo."""
    from src.weather_service import get_agricultural_weather
    try:
        advice = await get_agricultural_weather(lat, lon, crop, language)
        return advice
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/weather/geocode")
async def api_geocode(location: str = Query(..., description="Nom du lieu")):
    """Convertit un nom de lieu en coordonnees geographiques."""
    from src.weather_service import geocode_location
    try:
        results = await geocode_location(location)
        return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/weather/reverse-geocode")
async def api_reverse_geocode(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
):
    """Convertit des coordonnees en nom de lieu (reverse geocoding)."""
    from src.weather_service import reverse_geocode
    try:
        result = await reverse_geocode(lat, lon)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"

if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = FRONTEND_DIR / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
