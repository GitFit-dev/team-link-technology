"""Team Link Technology — Bot autónomo de recolección y clasificación.

Consulta fuentes RSS y APIs públicas gratuitas, clasifica cada ítem en una de
las 6 categorías, genera un resumen ejecutivo en español (máximo 2 líneas)
usando un LLM vía API (o reglas de fallback si no hay API key) y guarda los
nuevos registros en data/feed.json evitando duplicados por URL.

Fuentes por categoría (ejemplos, todas públicas y gratuitas):
  - Programación: dev.to, Hacker News
  - IA: Hugging Face Papers, dev.to (IA)
  - Ciberseguridad: The Hacker News (RSS)
  - Trabajo: Remotive (API)
  - Cursos nuevos: freeCodeCamp, dev.to
  - Tips: CSS Tricks, dev.to
"""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import feedparser
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------
load_dotenv()

LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
FEED_PATH = DATA_DIR / "feed.json"

CATEGORIAS = [
    "Programación",
    "IA",
    "Ciberseguridad",
    "Trabajo",
    "Cursos nuevos",
    "Tips",
]

ORIGEN = "autonomo"

# Cada fuente: (categoria, url, tipo) donde tipo ∈ {rss, api-json}
FUENTES = [
    # Programación
    ("Programación", "https://dev.to/feed/t/programming", "rss"),
    ("Programación", "https://news.ycombinator.com/rss", "rss"),
    # IA
    ("IA", "https://dev.to/feed/t/ai", "rss"),
    ("IA", "https://huggingface.co/api/papers?limit=10", "api-json"),
    # Ciberseguridad
    ("Ciberseguridad", "https://thehackernews.com/feeds/posts/default", "rss"),
    # Trabajo
    ("Trabajo", "https://remotive.com/api/remote-jobs?category=software-dev", "api-json"),
    # Cursos nuevos
    ("Cursos nuevos", "https://dev.to/feed/t/tutorial", "rss"),
    ("Cursos nuevos", "https://www.freecodecamp.org/spanish/news/feed/", "rss"),
    # Tips
    ("Tips", "https://dev.to/feed/t/css", "rss"),
    ("Tips", "https://css-tricks.com/feed/", "rss"),
]

# Palabras clave para clasificación por fallback (sin LLM)
PALABRAS_CLAVE = {
    "Programación": [
        "javascript", "typescript", "python", "react", "node", "html", "css",
        "programación", "programming", "código", "code", "desarrollo", "web",
        "frontend", "backend", "full-stack", "api", "framework", "librería",
    ],
    "IA": [
        "inteligencia artificial", "ia ", "ai ", "machine learning", "ml ",
        "llm", "modelo", "model", "hugging face", "openai", "gpt", "red neuronal",
        "deep learning", "difusión", "diffusion", "embedding",
    ],
    "Ciberseguridad": [
        "seguridad", "security", "ciberseguridad", "cyber", "phishing", "vulnerabilidad",
        "vulnerability", "exploit", "malware", "ransomware", "cve", "ataque", "brecha",
        "hack", "pentest", "cifrado", "encryption", "firewall",
    ],
    "Trabajo": [
        "trabajo", "empleo", "job", "vacante", "remoto", "remote", "contratación",
        "hiring", "carrera", "career", "currículum", "resume", "desarrollador",
    ],
    "Cursos nuevos": [
        "curso", "course", "tutorial", "certificación", "certification", "aprender",
        "learn", "bootcamp", "clase", "clases", "educación", "education",
        "escuela", "escuela", "academia",
    ],
    "Tips": [
        "tip", "truco", "trick", "consejo", "consejos", "guía", "guide",
        "mejora", "optimización", "productividad", "atajo", "shortcut",
    ],
}

# Encabezados para peticiones HTTP
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; TeamLinkTechnologyBot/1.0; +https://example.local)",
    "Accept": "application/rss+xml, application/json, text/xml, */*",
}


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
    items_ordenados = sorted(items, key=lambda x: x.get("fecha", ""), reverse=True)
    with open(FEED_PATH, "w", encoding="utf-8") as f:
        json.dump(items_ordenados, f, ensure_ascii=False, indent=2)
    print(f"[scraper] feed guardado con {len(items_ordenados)} registros en {FEED_PATH}")


def url_existe(items: list[dict], url: str) -> bool:
    return any((item.get("url") or "").strip() == url.strip() for item in items)


def extraer_dominio(url: str) -> str:
    try:
        host = urlparse(url).hostname or ""
        return host.replace("www.", "", 1) if host else url
    except Exception:
        return url


def limpiar_html(texto: str) -> str:
    if not texto:
        return ""
    texto = BeautifulSoup(texto, "html.parser").get_text(" ")
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def obtener_fecha_iso(parsed: dict | None) -> str:
    if not parsed:
        return datetime.now(timezone.utc).date().isoformat()
    for campo in ("published_parsed", "updated_parsed"):
        tupla = parsed.get(campo)
        if tupla:
            try:
                return datetime(*tupla[:6], tzinfo=timezone.utc).date().isoformat()
            except (TypeError, ValueError):
                continue
    return datetime.now(timezone.utc).date().isoformat()


# ---------------------------------------------------------------------------
# Clasificación y resumen
# ---------------------------------------------------------------------------
def clasificar_fallback(titulo: str, resumen: str, categoria_fuente: str) -> str:
    """Clasifica por palabras clave si no hay LLM disponible."""
    texto = f"{titulo} {resumen}".lower()
    mejor_categoria = categoria_fuente if categoria_fuente in CATEGORIAS else "Programación"
    mejor_puntaje = 0

    for categoria, palabras in PALABRAS_CLAVE.items():
        puntaje = sum(1 for p in palabras if p in texto)
        if puntaje > mejor_puntaje:
            mejor_puntaje = puntaje
            mejor_categoria = categoria

    return mejor_categoria


def resumir_con_llm(titulo: str, resumen: str) -> str | None:
    """Intenta resumir con LLM vía API de OpenAI (o compatible). Devuelve None si falla."""
    if not LLM_API_KEY:
        return None

    try:
        from openai import OpenAI

        client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)
        prompt = (
            "Eres un editor de curaduría tecnológica. Resume en español, máximo 2 líneas "
            "(máximo 200 caracteres), claro y directo, el siguiente artículo. "
            "No inventes datos. Devuelve solo el resumen, sin comillas ni prefijos.\n\n"
            f"TÍTULO: {titulo}\nRESUMEN ORIGINAL: {resumen}"
        )
        respuesta = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=120,
        )
        texto = respuesta.choices[0].message.content.strip()
        # Limitar a 2 líneas aprox (200 caracteres)
        if len(texto) > 200:
            texto = texto[:197].rstrip() + "..."
        return texto
    except Exception as exc:
        print(f"[scraper] LLM falló, usando fallback: {exc}")
        return None


def generar_resumen(titulo: str, resumen: str) -> str:
    """Genera resumen ejecutivo en español (máx. 2 líneas / 200 caracteres)."""
    resumen_llm = resumir_con_llm(titulo, resumen)
    if resumen_llm:
        return resumen_llm

    # Fallback sin IA: tomar las primeras frases del resumen original
    texto = (resumen or titulo).strip()
    texto = re.sub(r"\s+", " ", texto)
    if len(texto) > 200:
        texto = texto[:197].rstrip() + "..."
    return texto


# ---------------------------------------------------------------------------
# Recolección por fuente
# ---------------------------------------------------------------------------
def fetch_texto(url: str, timeout: int = 15) -> str | None:
    try:
        respuesta = requests.get(url, headers=HEADERS, timeout=timeout)
        respuesta.raise_for_status()
        return respuesta.text
    except Exception as exc:
        print(f"[scraper] error al obtener {url}: {exc}")
        return None


def procesar_rss(categoria_fuente: str, url: str, items_existentes: list[dict]) -> list[dict]:
    nuevos = []
    texto = fetch_texto(url)
    if not texto:
        return nuevos

    feed = feedparser.parse(texto)
    for entrada in feed.entries:
        titulo = limpiar_html(entrada.get("title", ""))
        enlace = entrada.get("link", "").strip()
        resumen = limpiar_html(
            entrada.get("summary", "")
            or entrada.get("description", "")
            or entrada.get("content", [{}])[0].get("value", "")
        )
        if not titulo or not enlace:
            continue
        if url_existe(items_existentes, enlace):
            continue

        categoria = clasificar_fallback(titulo, resumen, categoria_fuente)
        resumen_final = generar_resumen(titulo, resumen)
        fecha = obtener_fecha_iso(entrada)

        nuevos.append({
            "id": f"{abs(hash(enlace + fecha)) % 10**10}-{int(datetime.now(timezone.utc).timestamp())}",
            "titulo": titulo[:200],
            "resumen": resumen_final,
            "url": enlace,
            "categoria": categoria,
            "origen": ORIGEN,
            "fuente": extraer_dominio(enlace),
            "fecha": fecha,
        })
    return nuevos


def procesar_api_json(categoria_fuente: str, url: str, items_existentes: list[dict]) -> list[dict]:
    nuevos = []
    texto = fetch_texto(url)
    if not texto:
        return nuevos

    try:
        datos = json.loads(texto)
    except json.JSONDecodeError as exc:
        print(f"[scraper] error parseando JSON de {url}: {exc}")
        return nuevos

    # Hugging Face Papers: {"papers": [...]}
    if "papers" in datos and isinstance(datos["papers"], list):
        for papel in datos["papers"]:
            titulo = limpiar_html(str(papel.get("title", "")))
            enlace = str(papel.get("url", "")) or str(papel.get("pdf_url", ""))
            resumen = limpiar_html(str(papel.get("summary", "")))
            if not titulo or not enlace:
                continue
            if url_existe(items_existentes, enlace):
                continue
            categoria = clasificar_fallback(titulo, resumen, categoria_fuente)
            resumen_final = generar_resumen(titulo, resumen)
            fecha = papel.get("published_at", datetime.now(timezone.utc).date().isoformat())
            try:
                fecha = datetime.fromisoformat(fecha.replace("Z", "+00:00")).date().isoformat()
            except Exception:
                fecha = datetime.now(timezone.utc).date().isoformat()
            nuevos.append({
                "id": f"{abs(hash(enlace + fecha)) % 10**10}-{int(datetime.now(timezone.utc).timestamp())}",
                "titulo": titulo[:200],
                "resumen": resumen_final,
                "url": enlace,
                "categoria": categoria,
                "origen": ORIGEN,
                "fuente": extraer_dominio(enlace),
                "fecha": fecha,
            })
        return nuevos

    # Remotive jobs: {"jobs": [...]}
    if "jobs" in datos and isinstance(datos["jobs"], list):
        for trabajo in datos["jobs"]:
            titulo = limpiar_html(str(trabajo.get("title", "")))
            enlace = str(trabajo.get("url", ""))
            resumen = limpiar_html(str(trabajo.get("description", "")))
            if not titulo or not enlace:
                continue
            if url_existe(items_existentes, enlace):
                continue
            categoria = clasificar_fallback(titulo, resumen, categoria_fuente)
            resumen_final = generar_resumen(titulo, resumen)
            fecha = trabajo.get("publication_date", datetime.now(timezone.utc).date().isoformat())
            nuevos.append({
                "id": f"{abs(hash(enlace + fecha)) % 10**10}-{int(datetime.now(timezone.utc).timestamp())}",
                "titulo": titulo[:200],
                "resumen": resumen_final,
                "url": enlace,
                "categoria": categoria,
                "origen": ORIGEN,
                "fuente": extraer_dominio(enlace),
                "fecha": fecha,
            })
        return nuevos

    # Fallback genérico: intentar lista de ítems con título y url
    items_lista = datos if isinstance(datos, list) else []
    for it in items_lista:
        if not isinstance(it, dict):
            continue
        titulo = limpiar_html(str(it.get("title", "")))
        enlace = str(it.get("url", "") or it.get("link", ""))
        resumen = limpiar_html(str(it.get("summary", "") or it.get("description", "")))
        if not titulo or not enlace:
            continue
        if url_existe(items_existentes, enlace):
            continue
        categoria = clasificar_fallback(titulo, resumen, categoria_fuente)
        resumen_final = generar_resumen(titulo, resumen)
        fecha = str(it.get("fecha", datetime.now(timezone.utc).date().isoformat()))
        nuevos.append({
            "id": f"{abs(hash(enlace + fecha)) % 10**10}-{int(datetime.now(timezone.utc).timestamp())}",
            "titulo": titulo[:200],
            "resumen": resumen_final,
            "url": enlace,
            "categoria": categoria,
            "origen": ORIGEN,
            "fuente": extraer_dominio(enlace),
            "fecha": fecha,
        })
    return nuevos


# ---------------------------------------------------------------------------
# Flujo principal
# ---------------------------------------------------------------------------
def main() -> int:
    print(f"[scraper] Iniciando recolección autónoma (LLM_API_KEY={'sí' if LLM_API_KEY else 'no'})")
    items_existentes = leer_feed()
    urls_existentes = { (it.get("url") or "").strip() for it in items_existentes }
    todos_nuevos: list[dict] = []

    for categoria, url, tipo in FUENTES:
        print(f"[scraper] Consultando {categoria} <- {url} [{tipo}]")
        try:
            if tipo == "rss":
                nuevos = procesar_rss(categoria, url, items_existentes)
            else:
                nuevos = procesar_api_json(categoria, url, items_existentes)
        except Exception as exc:
            print(f"[scraper] error procesando {url}: {exc}")
            continue

        # Filtrar duplicados dentro del mismo lote y contra existentes
        for item in nuevos:
            u = item["url"]
            if u in urls_existentes:
                continue
            urls_existentes.add(u)
            todos_nuevos.append(item)

        print(f"[scraper] {len(nuevos)} candidatos de {url}")

    if todos_nuevos:
        items_existentes.extend(todos_nuevos)
        guardar_feed(items_existentes)
        print(f"[scraper] {len(todos_nuevos)} registros nuevos agregados.")
    else:
        print("[scraper] No se encontraron registros nuevos.")

    print("[scraper] Finalizado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
