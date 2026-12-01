"""Team Link Technology — Procesar issue sugerido.

Lee ISSUE_BODY e ISSUE_NUMBER desde variables de entorno, extrae los 4 campos
del formulario de GitHub Issues, valida URL y categoría, evita duplicados por URL
en data/feed.json y agrega el nuevo objeto al inicio con origen "manual".
"""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
FEED_PATH = DATA_DIR / "feed.json"

CATEGORIAS_VALIDAS = {
    "Programación",
    "IA",
    "Ciberseguridad",
    "Trabajo",
    "Cursos nuevos",
    "Tips",
}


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
    items_ordenados = sorted(items, key=lambda x: x.get("fecha", ""), reverse=True)
    with open(FEED_PATH, "w", encoding="utf-8") as f:
        json.dump(items_ordenados, f, ensure_ascii=False, indent=2)


def extraer_campo(texto: str, nombre: str) -> str:
    """Extrae un campo del body de un GitHub Issue Form.

    Busca encabezados Markdown ### Nombre del campo (formato que genera
    GitHub Issue Forms al enviar), luego **Nombre del campo**, y finalmente
    Nombre del campo: seguido del valor.
    """
    patrones = [
        rf"###\s+{re.escape(nombre)}\s*\n+\s*(.+?)(?=\n+###\s|\Z)",
        rf"\*\*{re.escape(nombre)}\*\*\s*\n\s*(.+)",
        rf"{re.escape(nombre)}:\s*(.+)",
    ]
    for patron in patrones:
        m = re.search(patron, texto, re.IGNORECASE | re.MULTILINE | re.DOTALL)
        if m:
            return m.group(1).strip()
    return ""


def extraer_dominio(url: str) -> str:
    try:
        host = urlparse(url).hostname or ""
        return host.replace("www.", "", 1) if host else url
    except Exception:
        return url


def main() -> int:
    issue_body = os.getenv("ISSUE_BODY", "")
    issue_number = os.getenv("ISSUE_NUMBER", "")

    if not issue_body:
        print("[procesar_issue] No se recibió ISSUE_BODY")
        return 1

    url = extraer_campo(issue_body, "URL del recurso")
    titulo = extraer_campo(issue_body, "Título del enlace")
    categoria = extraer_campo(issue_body, "Categoría")
    resumen = extraer_campo(issue_body, "Resumen breve (máximo 200 caracteres)")

    # Validar URL
    if not url:
        print("[procesar_issue] Falta URL del recurso")
        return 1
    try:
        urlparse(url)
    except Exception:
        print(f"[procesar_issue] URL inválida: {url}")
        return 1

    # Validar categoría
    if categoria not in CATEGORIAS_VALIDAS:
        print(f"[procesar_issue] Categoría inválida: {categoria}")
        return 1

    # Validar resumen
    if not resumen:
        print("[procesar_issue] Falta resumen breve")
        return 1
    if len(resumen) > 200:
        print(f"[procesar_issue] Resumen excede 200 caracteres ({len(resumen)})")
        return 1

    items = leer_feed()

    # Evitar duplicados por URL
    if any((it.get("url") or "").strip() == url.strip() for it in items):
        print(f"[procesar_issue] URL ya existe: {url}")
        return 0

    registro = {
        "id": f"issue-{issue_number or int(datetime.now(timezone.utc).timestamp())}",
        "titulo": titulo,
        "resumen": resumen,
        "url": url,
        "categoria": categoria,
        "origen": "manual",
        "fuente": extraer_dominio(url),
        "fecha": datetime.now(timezone.utc).date().isoformat(),
    }

    items.insert(0, registro)
    guardar_feed(items)
    print(f"[procesar_issue] Enlace agregado desde issue #{issue_number}: {titulo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
