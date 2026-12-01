/* ============================================================
   Team Link Technology — modal.js
   Lógica del modal "+ Agregar Link".
   Soporta:
     1. Backend local FastAPI (modo desarrollo).
     2. API REST de GitHub (modo producción: commit directo a data/feed.json).
   ============================================================ */

const ABRIR_ID = "abrir-modal";
const CERRAR_ID = "cerrar-modal";
const MODAL_ID = "modal";
const OVERLAY_ID = "overlay";
const FORM_ID = "form-link";
const ALERTA_ID = "alerta";
const MODO_TEXTO_ID = "modo-texto";
const MODO_CONEXION_ID = "modo-conexion";
const CAMPO_GITHUB_ID = "campo-github-token";
const INPUT_URL_ID = "campo-url";
const INPUT_TITULO_ID = "campo-titulo";
const INPUT_RESUMEN_ID = "campo-resumen";
const INPUT_CATEGORIA_ID = "campo-categoria";
const INPUT_PASSWORD_ID = "campo-password";
const INPUT_GITHUB_ID = "campo-github-token-input";
const BTN_METADATOS_ID = "btn-metadatos";
const BTN_GUARDAR_ID = "btn-guardar";
const BTN_CANCELAR_ID = "btn-cancelar";

const TOKEN_STORAGE_KEY = "tlt_github_token";
const BACKEND_URL = "http://localhost:8000";

// URL del repo de GitHub (configurable). Se usa para abrir la plantilla de issues.
const REPO_URL = "https://github.com/usuario/team-link-technology";

// Si se requiere contraseña de administrador para guardar.
// En localhost o si ADMIN_PASSWORD está vacío, el backend no exige auth,
// por lo que el modal tampoco pide ni muestra el campo de contraseña.
let requireAuth = true;

// Referencias DOM
const btnAbrir = document.getElementById(ABRIR_ID);
const btnCerrar = document.getElementById(CERRAR_ID);
const modal = document.getElementById(MODAL_ID);
const overlay = document.getElementById(OVERLAY_ID);
const form = document.getElementById(FORM_ID);
const alertaEl = document.getElementById(ALERTA_ID);
const modoTexto = document.getElementById(MODO_TEXTO_ID);
const modoConexion = document.getElementById(MODO_CONEXION_ID);
const campoGithub = document.getElementById(CAMPO_GITHUB_ID);
const btnMetadatos = document.getElementById(BTN_METADATOS_ID);
const btnGuardar = document.getElementById(BTN_GUARDAR_ID);
const btnCancelar = document.getElementById(BTN_CANCELAR_ID);
const btnSugerirIssue = document.getElementById("btn-sugerir-issue");

const inputUrl = document.getElementById(INPUT_URL_ID);
const inputTitulo = document.getElementById(INPUT_TITULO_ID);
const inputResumen = document.getElementById(INPUT_RESUMEN_ID);
const inputCategoria = document.getElementById(INPUT_CATEGORIA_ID);
const inputPassword = document.getElementById(INPUT_PASSWORD_ID);
const inputGithub = document.getElementById(INPUT_GITHUB_ID);

const campoPasswordContenedor = document.getElementById("campo-password-contenedor");

// Estado del modo de conexión
let modoConectado = null; // "local" | "github" | null
let backendDisponible = false;

// ============================================================
// Apertura / cierre del modal
// ============================================================

function abrirModal() {
  modal.classList.add("visible");
  overlay.classList.add("visible");
  document.body.style.overflow = "hidden";
  inputUrl.focus();
  ocultarAlerta();
  chequearModoConexion();
  restaurarTokenGuardado();
  actualizarVisibilidadCampos();
  configurarEnlaceSugerirIssue();
}

function cerrarModal() {
  modal.classList.remove("visible");
  overlay.classList.remove("visible");
  document.body.style.overflow = "";
  ocultarAlerta();
  form.reset();
  modoConectado = null;
  backendDisponible = false;
  requireAuth = true;
  modoTexto.textContent = "Conectando a backend local&hellip;";
  modoConexion.classList.remove("conectado");
  campoGithub.classList.add("hidden");
  actualizarVisibilidadCampos();
}

btnAbrir.addEventListener("click", (e) => {
  e.preventDefault();
  abrirModal();
});

btnCerrar.addEventListener("click", cerrarModal);
overlay.addEventListener("click", cerrarModal);

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && modal.classList.contains("visible")) {
    cerrarModal();
  }
});

btnCancelar.addEventListener("click", (e) => {
  e.preventDefault();
  cerrarModal();
});

// ============================================================
// Detección del modo de conexión (backend local vs GitHub)
// ============================================================

async function chequearModoConexion() {
  try {
    const respuesta = await fetch(`${BACKEND_URL}/health`, {
      method: "GET",
      signal: AbortSignal.timeout(2500),
    });
    backendDisponible = respuesta.ok;
  } catch {
    backendDisponible = false;
  }

  if (backendDisponible) {
    modoConectado = "local";
    modoTexto.textContent = "Conectado a backend local (FastAPI)";
    modoConexion.classList.add("conectado");
    campoGithub.classList.add("hidden");
    // Backend local: auth requerida solo si ADMIN_PASSWORD está configurado en el backend.
    // El modal no puede saberlo de antemano, así que se asume requerido a menos que
    // el backend lo indique. Por defecto mantenemos requireAuth=true si backend está arriba.
    requireAuth = false;
  } else {
    modoConectado = "github";
    modoTexto.textContent =
      "Backend local no disponible &mdash; modo GitHub API (commit directo)";
    modoConexion.classList.remove("conectado");
    campoGithub.classList.remove("hidden");
    // Modo GitHub: la contraseña se valida solo si el usuario quiere usarla;
    // el campo se muestra pero no es obligatorio si no hay token de GitHub.
    requireAuth = false;
  }
}

function actualizarVisibilidadCampos() {
  if (!requireAuth) {
    // Ocultar campo de contraseña y hacerlo no requerido
    if (campoPasswordContenedor) campoPasswordContenedor.classList.add("hidden");
    if (inputPassword) inputPassword.required = false;
  } else {
    if (campoPasswordContenedor) campoPasswordContenedor.classList.remove("hidden");
    if (inputPassword) inputPassword.required = true;
  }
}

// Enlace para sugerir un link mediante GitHub Issues (visitantes)
function configurarEnlaceSugerirIssue() {
  if (!btnSugerirIssue) return;
  // Detectar si estamos en GitHub Pages para construir la URL del repo dinámicamente
  const esGitHubPages = location.hostname.includes("github.io");
  let urlIssue = REPO_URL + "/issues/new?template=sugerir-link.yml";
  if (esGitHubPages && location.pathname) {
    // Intento de auto-detección: usuario/repo desde el hostname o pathname
    urlIssue = REPO_URL + "/issues/new?template=sugerir-link.yml";
  }
  btnSugerirIssue.href = urlIssue;
}

function restaurarTokenGuardado() {
  const guardado = sessionStorage.getItem(TOKEN_STORAGE_KEY);
  if (guardado) inputGithub.value = guardado;
}

// ============================================================
// Extracción de metadatos OpenGraph
// ============================================================

btnMetadatos.addEventListener("click", async () => {
  const url = inputUrl.value.trim();
  if (!url) {
    mostrarAlerta("Ingresa una URL válida primero.", "error");
    inputUrl.focus();
    return;
  }

  const btnOriginal = btnMetadatos.textContent;
  btnMetadatos.textContent = "Obteniendo&hellip;";
  btnMetadatos.disabled = true;
  ocultarAlerta();

  try {
    let titulo, resumen;

    if (backendDisponible && modoConectado === "local") {
      // Endpoint del backend local para extraer metadatos de una URL
      const respuesta = await fetch(`${BACKEND_URL}/metadatos`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      if (!respuesta.ok) throw new Error("El backend no pudo extraer metadatos");
      const datos = await respuesta.json();
      titulo = datos.titulo || "";
      resumen = datos.resumen || datos.descripcion || "";
    } else {
      // Fallback frontend: intenta leer OpenGraph del HTML (CORS permitting)
      const datos = await extraerMetadatosFrontend(url);
      titulo = datos.titulo || "";
      resumen = datos.resumen || "";
    }

    if (titulo && !inputTitulo.value.trim()) inputTitulo.value = titulo;
    if (resumen && !inputResumen.value.trim()) inputResumen.value = resumen;

    if (!titulo && !resumen) {
      mostrarAlerta("No se pudieron extraer metadatos automáticamente. Completa los campos manualmente.", "error");
    }
  } catch (error) {
    console.error(error);
    mostrarAlerta("No se pudieron obtener los metadatos de la URL. Completa el formulario manualmente.", "error");
  } finally {
    btnMetadatos.textContent = btnOriginal;
    btnMetadatos.disabled = false;
  }
});

async function extraerMetadatosFrontend(url) {
  const resultado = { titulo: "", resumen: "" };

  try {
    // Nota: esto funciona solo si el servidor destino permite CORS o si el mismo origen lo sirve.
    const respuesta = await fetch(url, { redirect: "follow" });
    const html = await respuesta.text();

    const ogTitulo = extraerMeta(html, 'property="og:title"') || extraerMeta(html, 'name="og:title"');
    const ogDesc = extraerMeta(html, 'property="og:description"') || extraerMeta(html, 'name="og:description"');
    const tituloHtml = extraerMeta(html, '<title>', true);

    if (ogTitulo) resultado.titulo = ogTitulo;
    else if (tituloHtml) resultado.titulo = tituloHtml;

    if (ogDesc) resultado.resumen = ogDesc;
  } catch {
    // silencioso: el frontend no puede leer sitios externos sin CORS
  }

  return resultado;
}

function extraerMeta(html, patron, esTitulo = false) {
  const regex = esTitulo
    ? /<title[^>]*>([\s\S]*?)<\/title>/i
    : new RegExp(`<meta[^>]+${patron}[^>]+content=["']([^"']+)["']`, "i");
  const match = html.match(regex);
  return match ? match[1].trim() : "";
}

// ============================================================
// Contador de caracteres del resumen
// ============================================================

inputResumen.addEventListener("input", () => {
  const max = parseInt(inputResumen.maxLength, 10) || 200;
  const actual = inputResumen.value.length;
  const contador = document.getElementById("contador-resumen");
  if (contador) contador.textContent = `${actual} / ${max}`;
  if (actual > max * 0.9) {
    contador.style.color = "#ef4444";
  } else {
    contador.style.color = "";
  }
});

// ============================================================
// Envío del formulario
// ============================================================

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  ocultarAlerta();

  const url = inputUrl.value.trim();
  const titulo = inputTitulo.value.trim();
  const resumen = inputResumen.value.trim();
  const categoria = inputCategoria.value;
  const password = requireAuth ? inputPassword.value : "";
  const githubToken = inputGithub.value.trim();

  // Validaciones básicas
  if (!url) {
    mostrarAlerta("La URL es obligatoria.", "error");
    inputUrl.focus();
    return;
  }
  try {
    new URL(url);
  } catch {
    mostrarAlerta("La URL no es válida.", "error");
    inputUrl.focus();
    return;
  }
  if (!resumen) {
    mostrarAlerta("El resumen es obligatorio.", "error");
    inputResumen.focus();
    return;
  }
  if (resumen.length > 200) {
    mostrarAlerta("El resumen no debe superar los 200 caracteres.", "error");
    inputResumen.focus();
    return;
  }
  if (requireAuth && !password) {
    mostrarAlerta("La contraseña de administrador es obligatoria.", "error");
    inputPassword.focus();
    return;
  }

  const registro = {
    id: Date.now().toString(36) + Math.random().toString(36).slice(2, 9),
    titulo: titulo || await obtenerTituloPorDefecto(url),
    resumen,
    url,
    categoria,
    origen: "manual",
    fuente: extraerDominio(url),
    fecha: new Date().toISOString().split("T")[0],
  };

  btnGuardar.textContent = "Guardando&hellip;";
  btnGuardar.disabled = true;

  try {
    if (modoConectado === "local" && backendDisponible) {
      await guardarPorBackendLocal(registro, password);
    } else {
      await guardarPorGitHub(registro, password, githubToken);
    }

    mostrarAlerta("Enlace guardado correctamente. Se recargará la página para mostrarlo.", "exito");
    setTimeout(() => {
      window.location.reload();
    }, 1200);
  } catch (error) {
    console.error(error);
    mostrarAlerta(error.message || "No se pudo guardar el enlace.", "error");
  } finally {
    btnGuardar.textContent = "Guardar enlace";
    btnGuardar.disabled = false;
  }
});

async function obtenerTituloPorDefecto(url) {
  try {
    const dominio = extraerDominio(url);
    return `Nuevo recurso &middot; ${dominio}`;
  } catch {
    return "Nuevo recurso";
  }
}

function extraerDominio(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

/**
 * Guarda el registro mediante el backend local FastAPI (POST /enlaces).
 */
async function guardarPorBackendLocal(registro, password) {
  const respuesta = await fetch(`${BACKEND_URL}/enlaces`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${password}`,
    },
    body: JSON.stringify(registro),
  });

  if (!respuesta.ok) {
    const detalle = await respuesta
      .json()
      .catch(() => ({ detalle: "Error desconocido" }));
    throw new Error(detalle.detalle || `Error ${respuesta.status}`);
  }

  return await respuesta.json();
}

/**
 * Guarda el registro haciendo commit directo a data/feed.json mediante la API REST de GitHub.
 */
async function guardarPorGitHub(registro, password, githubToken) {
  const token = githubToken || sessionStorage.getItem(TOKEN_STORAGE_KEY);
  if (!token) {
    throw new Error(
      "Se requiere un Personal Access Token de GitHub con alcance repo para guardar en modo producción."
    );
  }

  // Guardar token solo para esta sesión
  sessionStorage.setItem(TOKEN_STORAGE_KEY, token);

  const repo = "usuario/team-link-technology"; // Reemplazar con el repo real
  const branch = "main";
  const ruta = "data/feed.json";
  const apiRuta = `https://api.github.com/repos/${repo}/contents/${ruta}`;

  // 1. Obtener el archivo actual y su SHA
  const respuestaGet = await fetch(`${apiRuta}?ref=${branch}`, {
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
    },
  });

  if (!respuestaGet.ok) {
    const errorTexto = await respuestaGet.text();
    throw new Error(
      `No se pudo leer data/feed.json en GitHub (${respuestaGet.status}): ${errorTexto}`
    );
  }

  const archivo = await respuestaGet.json();
  const sha = archivo.sha;

  // 2. Leer contenido actual, agregar registro y codificar en base64
  let contenidoActual = [];
  try {
    const decoded = atob(archivo.content.replace(/\n/g, ""));
    contenidoActual = JSON.parse(decoded);
    if (!Array.isArray(contenidoActual)) contenidoActual = [];
  } catch {
    contenidoActual = [];
  }

  // Evitar duplicados por URL
  const yaExiste = contenidoActual.some((item) => item.url === registro.url);
  if (yaExiste) {
    throw new Error("Este enlace ya existe en data/feed.json.");
  }

  contenidoActual.unshift(registro); // más reciente primero
  contenidoActual.sort(
    (a, b) => new Date(b.fecha) - new Date(a.fecha)
  );

  const nuevoContenido = JSON.stringify(contenidoActual, null, 2);
  const base64 = btoa(unescape(encodeURIComponent(nuevoContenido)));

  const mensajeCommit = `docs(feed): agregar enlace manual — ${registro.titulo}`;

  const respuestaPut = await fetch(apiRuta, {
    method: "PUT",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
    },
    body: JSON.stringify({
      message: mensajeCommit,
      content: base64,
      sha,
      branch,
      committer: {
        name: "Team Link Technology",
        email: "noreply@team-link.tech",
      },
    }),
  });

  if (!respuestaPut.ok) {
    const errorTexto = await respuestaPut.text();
    throw new Error(
      `No se pudo hacer commit en GitHub (${respuestaPut.status}): ${errorTexto}`
    );
  }

  return await respuestaPut.json();
}

function mostrarAlerta(mensaje, tipo) {
  alertaEl.textContent = mensaje;
  alertaEl.className = `alerta ${tipo}`;
  alertaEl.hidden = false;
}

function ocultarAlerta() {
  alertaEl.hidden = true;
  alertaEl.textContent = "";
}

// Exportar para uso externo si es necesario
window.TeamLinkModal = {
  abrirModal,
  cerrarModal,
  chequearModoConexion,
};
