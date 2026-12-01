/* ============================================================
   Team Link Technology — app.js
   Renderizado dinámico, filtros, búsqueda y estado.
   ============================================================ */

const CATEGORIAS = [
  "Todos",
  "Programación",
  "IA",
  "Ciberseguridad",
  "Trabajo",
  "Cursos nuevos",
  "Tips"
];

const FEED_URL = "./data/feed.json";
const GRID_ID = "grid";
const VACIO_ID = "vacio";
const CONTADOR_ID = "resultados-contador";
const BUSC_ID = "buscador";

// Estado
let enlaces = [];
let categoriaActual = "Todos";
let textoBusqueda = "";

// Referencias DOM
const grid = document.getElementById(GRID_ID);
const vacio = document.getElementById(VACIO_ID);
const contadorEl = document.getElementById(CONTADOR_ID);
const buscador = document.getElementById(BUSC_ID);

// Inicialización
document.addEventListener("DOMContentLoaded", async () => {
  try {
    await cargarEnlaces();
    inicializarFiltros();
    inicializarBusqueda();
    render();
  } catch (error) {
    console.error("Error al inicializar la aplicación:", error);
    grid.innerHTML = `<p class="vacio" style="grid-column:1/-1; text-align:center; padding:40px;">No se pudo cargar la lista de enlaces.</p>`;
  }
});

/**
 * Carga los enlaces desde data/feed.json.
 * En entorno local (file://) puede fallar por CORS; se maneja con un aviso claro.
 */
async function cargarEnlaces() {
  const respuesta = await fetch(FEED_URL, { cache: "no-cache" });
  if (!respuesta.ok) {
    throw new Error(`No se pudo cargar ${FEED_URL} (${respuesta.status})`);
  }
  enlaces = await respuesta.json();
  // Asegurar orden descendente por fecha
  enlaces.sort((a, b) => new Date(b.fecha) - new Date(a.fecha));
  actualizarContadores();
}

/**
 * Inicializa los botones tipo pill de filtro por categoría.
 */
function inicializarFiltros() {
  document.querySelectorAll(".pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      const categoria = btn.dataset.categoria;
      if (categoria === categoriaActual) return;

      // Actualizar estado activo visual
      document.querySelectorAll(".pill").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      categoriaActual = categoria;

      // Animación de salida de tarjetas antes de re-renderizar
      const tarjetas = document.querySelectorAll(".card");
      tarjetas.forEach((t) => t.classList.add("salir"));

      setTimeout(() => {
        render();
      }, 200);
    });
  });
}

/**
 * Inicializa el buscador en tiempo real.
 */
function inicializarBusqueda() {
  let temporizador;
  buscador.addEventListener("input", (e) => {
    clearTimeout(temporizador);
    textoBusqueda = e.target.value.toLowerCase().trim();
    temporizador = setTimeout(render, 120);
  });
}

/**
 * Filtra los enlaces según categoría y búsqueda.
 */
function obtenerFiltrados() {
  return enlaces.filter((item) => {
    const coincideCategoria =
      categoriaActual === "Todos" || item.categoria === categoriaActual;

    const texto = `${item.titulo} ${item.resumen} ${item.fuente}`.toLowerCase();
    const coincideBusqueda =
      textoBusqueda === "" ||
      texto.includes(textoBusqueda) ||
      item.categoria.toLowerCase().includes(textoBusqueda);

    return coincideCategoria && coincideBusqueda;
  });
}

/**
 * Renderiza el grid de tarjetas aplicando filtros actuales.
 */
function render() {
  const filtrados = obtenerFiltrados();

  grid.innerHTML = "";
  vacio.hidden = filtrados.length > 0;

  if (filtrados.length === 0) {
    vacio.hidden = false;
    actualizarContadorTexto(filtrados.length);
    return;
  }

  for (const item of filtrados) {
    const card = crearCard(item);
    grid.appendChild(card);
  }

  actualizarContadorTexto(filtrados.length);
}

/**
 * Crea el elemento DOM de una tarjeta de enlace.
 */
function crearCard(item) {
  const article = document.createElement("article");
  article.className = "card";
  article.tabIndex = 0;

  const categoriaClase = `categoria--${item.categoria
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/\s+/g, "-")}`;
  const origenClase = `origen--${item.origen || "manual"}`;
  const origenTexto =
    item.origen === "autonomo" ? "Autónomo (Bot)" : "Curado (Manual)";
  const fecha = formatearFecha(item.fecha);
  const dominio = extraerDominio(item.url);

  article.innerHTML = `
    <div class="card-meta">
      <span class="chip-categoria ${categoriaClase}" aria-label="Categoría: ${item.categoria}">
        ${escapeHtml(item.categoria)}
      </span>
      <span class="badge-origen ${origenClase}" title="Origen: ${origenTexto}">
        ${origenTexto}
      </span>
    </div>
    <h3>
      <a href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">
        ${escapeHtml(item.titulo)}
      </a>
    </h3>
    <p>${escapeHtml(item.resumen)}</p>
    <div class="card-pie">
      <span class="dominio">${escapeHtml(dominio)}</span>
      <time datetime="${escapeHtml(item.fecha)}">${fecha}</time>
    </div>
  `;

  // Accesibilidad: Enter sobre la tarjeta abre el enlace
  article.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      const link = article.querySelector("a");
      if (link) link.click();
    }
  });

  return article;
}

/**
 * Cuenta los ítems por categoría y actualiza los contadores en las pills.
 */
function actualizarContadores() {
  const conteos = {};
  CATEGORIAS.forEach((c) => (conteos[c] = 0));
  enlaces.forEach((item) => {
    if (conteos[item.categoria] !== undefined) conteos[item.categoria]++;
  });

  document.querySelectorAll(".pill").forEach((btn) => {
    const cat = btn.dataset.categoria;
    const span = btn.querySelector(".contador");
    if (span) span.textContent = conteos[cat] ?? 0;
  });
}

function actualizarContadorTexto(total) {
  if (contadorEl) {
    contadorEl.textContent = `${total} resultado${
      total !== 1 ? "s" : ""
    } encontrado${total !== 1 ? "s" : ""}`;
  }
}

/**
 * Extrae el dominio de una URL completa.
 */
function extraerDominio(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

/**
 * Formatea una fecha ISO (YYYY-MM-DD) a formato legible en español.
 */
function formatearFecha(fechaISO) {
  try {
    const [año, mes, dia] = fechaISO.split("-").map(Number);
    const fecha = new Date(año, mes - 1, dia);
    return fecha.toLocaleDateString("es-ES", {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  } catch {
    return fechaISO;
  }
}

/**
 * Escapa HTML para evitar XSS al insertar contenido del feed.
 */
function escapeHtml(texto) {
  if (texto == null) return "";
  return String(texto)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}
