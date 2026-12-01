# Team Link Technology

Portal web moderno de curaduría tecnológica con actualización autónoma periódica y gestión manual de enlaces.

## Estructura

```
team-link-technology/
├── .github/workflows/actualizar_feed.yml   # Cron cada 12h en GitHub Actions
├── backend/
│   ├── main.py                             # API FastAPI (gestión manual de links + metadatos)
│   └── requirements.txt                    # Dependencias del backend
├── scripts/
│   ├── scraper.py                          # Bot autónomo de recolección y clasificación
│   └── requirements.txt                    # Dependencias del bot
├── data/
│   └── feed.json                           # Base de datos JSON unificada
├── src/
│   ├── css/styles.css                      # Estilos modernos (dark mode, CSS variables)
│   └── js/
│       ├── app.js                          # Renderizado, filtros y búsqueda
│       └── modal.js                        # Modal "+ Agregar Link" (FastAPI + GitHub API)
├── .env.example                            # Plantilla de variables de entorno
├── .gitignore
├── index.html                              # Punto de entrada del frontend
└── README.md
```

## Esquema de datos (`data/feed.json`)

Todos los registros siguen este esquema estricto, ordenados del más reciente al más antiguo:

```json
{
  "id": "uuid-o-timestamp",
  "titulo": "Título claro y directo del recurso",
  "resumen": "Descripción concisa de máximo 200 caracteres.",
  "url": "https://dominio.com/recurso",
  "categoria": "Programación | IA | Ciberseguridad | Trabajo | Cursos nuevos | Tips",
  "origen": "autonomo | manual",
  "fuente": "dominio.com",
  "fecha": "2026-12-01"
}
```

## 1. Levantar todo en entorno local (Windows / PowerShell)

### Requisitos previos
- Python 3.11 o superior instalado.
- Git instalado.
- Navegador web.

### Paso A — Clonar / crear el proyecto

```powershell
# Si aún no clonaste el repo:
git clone https://github.com/usuario/team-link-technology.git
cd team-link-technology
```

### Paso B — Variables de entorno

```powershell
Copy-Item .env.example .env
# Edita .env y rellena ADMIN_PASSWORD y, si quieres, LLM_API_KEY
notepad .env
```

### Paso C — Levantar el backend FastAPI (local)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:ADMIN_PASSWORD="admin123"
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

El backend queda en `http://localhost:8000`. Endpoints disponibles:
- `GET /health` — estado del servicio
- `POST /metadatos` — extrae metadatos OpenGraph de una URL
- `POST /enlaces` — guarda un enlace (requiere `Authorization: Bearer <ADMIN_PASSWORD>`)

### Paso D — Abrir el frontend

Desde otra terminal de PowerShell, en la raíz del proyecto:

```powershell
# Opción 1: abrir directamente el archivo (funciona en la mayoría de navegadores)
Start-Process index.html

# Opción 2: servir con Python para evitar CORS al leer data/feed.json
python -m http.server 5500
# Luego abre http://localhost:5500 en el navegador
```

### Paso E — Probar el bot scraper localmente

```powershell
cd scripts
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Si tienes clave de LLM, agrégala a .env en la raíz
$env:LLM_API_KEY="tu-clave"
python scraper.py
# Revisa data/feed.json para ver los registros nuevos agregados
```

## 2. Despliegue en GitHub + Vercel

### Paso A — Subir el repositorio a GitHub

```powershell
git init
git add .
git commit -m "chore: versión inicial de Team Link Technology"

git remote add origin https://github.com/usuario/team-link-technology.git
git branch -M main
git push -u origin main
```

### Paso B — Configurar Secrets en GitHub

En GitHub, ve a **Settings → Secrets and variables → Actions → New repository secret** y añade:

| Secreto | Valor |
|---------|-------|
| `LLM_API_KEY` | Tu clave de API de OpenAI (o compatible) para resúmenes del bot. Opcional: si no se pone, el bot usa fallback por palabras clave. |
| `GITHUB_TOKEN` | Se genera automáticamente (`${{ secrets.GITHUB_TOKEN }}`), no hace falta añadirlo manualmente. |

### Paso C — CI/CD automático

El workflow `.github/workflows/actualizar_feed.yml` se ejecuta:
- Cada 12 horas (`cron: 0 */12 * * *`).
- Manualmente desde la pestaña **Actions** del repo (`workflow_dispatch`).

El job hace checkout, instala `scripts/requirements.txt`, ejecuta `python scripts/scraper.py` y, si `data/feed.json` cambió, hace commit y push automático a `main`.

### Paso D — Desplegar el frontend en Vercel

1. Entra en [vercel.com](https://vercel.com) e importa el repositorio `usuario/team-link-technology`.
2. Vercel detecta que es un sitio estático (HTML/CSS/JS). No hay build step necesario.
3. Configura las **Environment Variables** en el dashboard de Vercel si necesitas exponer alguna al frontend (por defecto el frontend es estático y lee `./data/feed.json`).
4. Haz push a `main`: Vercel redespliega automáticamente en segundos.

El sitio usa rutas 100% relativas (`./src/...`, `./data/feed.json`), por lo que es compatible al 100 % con Vercel.

## Comandos rápidos (PowerShell)

```powershell
# Levantar backend
cd backend; .\.venv\Scripts\Activate.ps1; uvicorn main:app --reload --port 8000

# Ejecutar scraper local
cd scripts; .\.venv\Scripts\Activate.ps1; python scraper.py

# Servir frontend estático
python -m http.server 5500
```

## Licencia

Código abierto — Team Link Technology.
