"""Team Link Technology — Backend local (FastAPI).

Endpoints:
  GET  /health          -> estado del servicio
  POST /metadatos       -> extrae metadatos OpenGraph de una URL
  POST /enlaces         -> guarda un enlace curado en data/feed.json (auth Bearer)
"""

import json
import os
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Header, Request, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------
load_dotenv()

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FEED_PATH = DATA_DIR / "feed.json"

CATEGORIAS_VALIDAS = {
    "Programación", "IA", "Ciberseguridad", "Trabajo", "Cursos nuevos", "Tips",
}

app = FastAPI(title="Team Link Technology API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Modelos
# ---------------------------------------------------------------------------
class MetadatosRequest(BaseModel):
    url: str


class EnlaceRequest(BaseModel):
    id: str
    titulo: str
    resumen: str
    url: str
    categoria: str
    origen: str
    fuente: str
    fecha: str


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def leer_feed() -> list[dict]:
    if not FEED_PATH.exists():
        return []
    try:
        with open(FEED_PATH, "r", encoding="utf-8") as f:
            datos = json.load(f)
        return datos if isinstance(datos, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def guardar_feed(items: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # Ordenar del más reciente al más antiguo por fecha
    items_ordenados = sorted(items, key=lambda x: x.get("fecha", ""), reverse=True)
    with open(FEED_PATH, "w", encoding="utf-8") as f:
        json.dump(items_ordenados, f, ensure_ascii=False, indent=2)


def es_localhost(request: Request) -> bool:
    host = request.client.host if request.client else ""
    return host in ("127.0.0.1", "localhost", "::1")


def verificar_auth(request: Request, authorization: str | None) -> None:
    # Si no hay contraseña configurada, no se requiere auth
    if not ADMIN_PASSWORD:
        return
    # Si la petición viene de localhost, no se requiere auth
    if es_localhost(request):
        return
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Falta el encabezado Authorization: Bearer <contraseña>",
        )
    token = authorization.split(" ", 1)[1].strip()
    if token != ADMIN_PASSWORD:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Contraseña de administrador incorrecta",
        )


def extraer_dominio(url: str) -> str:
    try:
        from urllib.parse import urlparse

        return urlparse(url).hostname.replace("www.", "", 1) if urlparse(url).hostname else url
    except Exception:
        return url


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/health")
def health():
    return {"status": "ok", "servicio": "team-link-technology"}


@app.post("/metadatos")
def metadatos(payload: MetadatosRequest):
    """Extrae título y descripción/OpenGraph de una URL."""
    url = payload.url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="URL requerida")

    try:
        respuesta = requests.get(
            url,
            timeout=12,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; TeamLinkTechnology/1.0)"
            },
        )
        respuesta.raise_for_status()
        html = respuesta.text
    except Exception as exc:
        raise HTTPException(
            status_code=422, detail=f"No se pudo obtener la URL: {exc}"
        )

    soup = BeautifulSoup(html, "html.parser")

    def buscar_meta(nombre: str, atributo: str = "name") -> str | None:
        tag = soup.find("meta", attrs={atributo: nombre})
        if tag and tag.get("content"):
            return tag["content"].strip()
        return None

    # OpenGraph primero, luego fallback a <title> y meta description
    titulo = (
        buscar_meta("og:title", "property")
        or buscar_meta("twitter:title", "name")
        or (soup.title.string.strip() if soup.title else None)
    )
    descripcion = (
        buscar_meta("og:description", "property")
        or buscar_meta("twitter:description", "name")
        or buscar_meta("description", "name")
        or ""
    )

    return {
        "titulo": titulo or "",
        "resumen": descripcion or "",
        "descripcion": descripcion or "",
    }


@app.post("/enlaces")
def guardar_enlace(
    request: Request,
    payload: EnlaceRequest,
    authorization: str = Header(None, alias="Authorization"),
):
    """Guarda un enlace curado en data/feed.json. Requiere Bearer auth."""
    verificar_auth(request, authorization)

    if payload.origen not in ("autonomo", "manual"):
        raise HTTPException(status_code=400, detail="origen debe ser 'autonomo' o 'manual'")
    if payload.categoria not in CATEGORIAS_VALIDAS:
        raise HTTPException(status_code=400, detail="categoria no válida")

    items = leer_feed()

    # Evitar duplicados por URL
    if any(item.get("url") == payload.url for item in items):
        raise HTTPException(status_code=409, detail="El enlace ya existe en data/feed.json")

    registro = {
        "id": payload.id,
        "titulo": payload.titulo,
        "resumen": payload.resumen,
        "url": payload.url,
        "categoria": payload.categoria,
        "origen": payload.origen,
        "fuente": payload.fuente or extraer_dominio(payload.url),
        "fecha": payload.fecha or datetime.utcnow().date().isoformat(),
    }

    items.append(registro)
    guardar_feed(items)

    return {"ok": True, "enlace": registro}
