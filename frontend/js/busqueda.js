// Búsqueda de tareas por título, descripción o materia.
// Usa peticion() de api.js, irADia() de recordatorios.js y textoFecha() de tareas.js.
const buscador = document.getElementById("buscador");
const formBusqueda = document.getElementById("formBusqueda");
const campoBusqueda = document.getElementById("campoBusqueda");
const botonLimpiarBusqueda = document.getElementById("limpiarBusqueda");
const seccionResultados = document.getElementById("seccionResultados");
const resumenBusqueda = document.getElementById("resumenBusqueda");
const resultadosBusqueda = document.getElementById("resultadosBusqueda");
const ESPERA_BUSQUEDA = 300;
let textoBuscado = "";
let temporizadorBusqueda = null;

function crearResultado(tarea) {
  const item = document.createElement("li");
  const fila = document.createElement("div");
  fila.className = "tarea-lista" + (tarea.completada ? " completada" : "");

  const contenido = document.createElement("div");
  contenido.className = "contenido-tarea";
  const titulo = document.createElement("strong");
  titulo.textContent = tarea.titulo;
  const detalle = document.createElement("span");
  detalle.className = "detalle-tarea";
  detalle.textContent =
    textoFecha(tarea.fecha_vencimiento) +
    " · Prioridad " +
    tarea.prioridad +
    (tarea.materia ? " · " + tarea.materia : "") +
    (tarea.completada ? " · Completada" : "");
  contenido.append(titulo, detalle);
  if (tarea.descripcion) {
    const descripcion = document.createElement("p");
    descripcion.textContent = tarea.descripcion;
    contenido.appendChild(descripcion);
  }

  const botones = document.createElement("div");
  botones.className = "botones-tarea";
  const botonVer = document.createElement("button");
  botonVer.type = "button";
  botonVer.className = "boton-secundario boton-chico";
  botonVer.textContent = "Ver día";
  botonVer.addEventListener("click", () => {
    seccionResultados.hidden = true;
    irADia(tarea.fecha_vencimiento);
  });
  botones.appendChild(botonVer);

  fila.append(contenido, botones);
  item.appendChild(fila);
  return item;
}

async function buscarTareas(texto, mostrarPanel = true) {
  textoBuscado = texto;
  botonLimpiarBusqueda.hidden = false;
  if (mostrarPanel) seccionResultados.hidden = false;
  if (texto.length < 2) {
    resumenBusqueda.textContent = "Escribe al menos 2 caracteres.";
    resultadosBusqueda.replaceChildren();
    return;
  }
  try {
    const lista = await peticion(
      "/api/tareas/buscar?q=" + encodeURIComponent(texto)
    );
    // Si el usuario siguió escribiendo, se ignora esta respuesta vieja
    if (texto !== textoBuscado) return;
    resumenBusqueda.textContent =
      lista.length === 0
        ? 'No se encontraron tareas con "' + texto + '".'
        : lista.length +
          (lista.length === 1 ? " tarea encontrada" : " tareas encontradas");
    resultadosBusqueda.replaceChildren(...lista.map(crearResultado));
  } catch (error) {
    resumenBusqueda.textContent = error.message;
    resultadosBusqueda.replaceChildren();
  }
}

function limpiarBusqueda() {
  clearTimeout(temporizadorBusqueda);
  textoBuscado = "";
  campoBusqueda.value = "";
  botonLimpiarBusqueda.hidden = true;
  seccionResultados.hidden = true;
  resultadosBusqueda.replaceChildren();
}

function actualizarBusqueda() {
  // Se llama cuando cambian las tareas para que los resultados no queden viejos
  if (textoBuscado.length >= 2) buscarTareas(textoBuscado, false);
}

formBusqueda.addEventListener("submit", (evento) => {
  evento.preventDefault();
  clearTimeout(temporizadorBusqueda);
  buscarTareas(campoBusqueda.value.trim());
});

campoBusqueda.addEventListener("input", () => {
  // Busca mientras se escribe, esperando una pausa corta
  clearTimeout(temporizadorBusqueda);
  const texto = campoBusqueda.value.trim();
  if (texto === "") {
    limpiarBusqueda();
    return;
  }
  temporizadorBusqueda = setTimeout(() => buscarTareas(texto), ESPERA_BUSQUEDA);
});

botonLimpiarBusqueda.addEventListener("click", limpiarBusqueda);

// El panel flota sobre el calendario: se cierra al hacer clic fuera o con Escape
document.addEventListener("click", (evento) => {
  if (!buscador.contains(evento.target)) seccionResultados.hidden = true;
});

buscador.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape" && !seccionResultados.hidden) {
    evento.preventDefault();
    seccionResultados.hidden = true;
    campoBusqueda.focus();
  }
});

campoBusqueda.addEventListener("focus", () => {
  // Al volver al buscador se muestran de nuevo los últimos resultados
  if (textoBuscado !== "") seccionResultados.hidden = false;
});
