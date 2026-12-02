// Adjuntos de la tarea del formulario: listar, subir, ver y borrar.
// Con una tarea nueva los archivos quedan pendientes y se suben al guardarla.
// Usa tokenCsrf y peticion() de api.js y mensajeDialogo de tareas.js.
const listaAdjuntos = document.getElementById("listaAdjuntos");
const avisoAdjuntos = document.getElementById("avisoAdjuntos");
const campoArchivo = document.getElementById("archivoAdjunto");
const botonSubirAdjunto = document.getElementById("botonSubirAdjunto");
const TAMANO_MAXIMO_ADJUNTO = 5 * 1024 * 1024;
let idTareaAdjuntos = null;
let adjuntosPendientes = [];

function mostrarAdjuntos(idTarea) {
  // Tarea ya guardada: los archivos se suben al momento
  idTareaAdjuntos = idTarea;
  adjuntosPendientes = [];
  campoArchivo.value = "";
  botonSubirAdjunto.textContent = "Subir";
  avisoAdjuntos.textContent = "Máximo 5 MB por archivo.";
  cargarAdjuntos();
}

function prepararAdjuntosNuevos() {
  // Tarea nueva: los archivos se guardan en espera hasta crear la tarea
  idTareaAdjuntos = null;
  adjuntosPendientes = [];
  campoArchivo.value = "";
  botonSubirAdjunto.textContent = "Agregar";
  avisoAdjuntos.textContent =
    "Los archivos se subirán al guardar la tarea. Máximo 5 MB por archivo.";
  dibujarPendientes();
}

function mostrarSinAdjuntos() {
  const vacio = document.createElement("li");
  vacio.className = "sin-tareas";
  vacio.textContent = "Sin adjuntos.";
  listaAdjuntos.replaceChildren(vacio);
}

function crearBotonQuitar(texto, alHacerClic) {
  const botones = document.createElement("div");
  botones.className = "botones-tarea";
  const boton = document.createElement("button");
  boton.type = "button";
  boton.className = "boton-peligro boton-chico";
  boton.textContent = texto;
  boton.addEventListener("click", alHacerClic);
  botones.appendChild(boton);
  return botones;
}

function dibujarPendientes() {
  if (adjuntosPendientes.length === 0) {
    mostrarSinAdjuntos();
    return;
  }
  listaAdjuntos.replaceChildren();
  adjuntosPendientes.forEach((archivo, indice) => {
    const item = document.createElement("li");
    const fila = document.createElement("div");
    fila.className = "tarea-lista";
    const contenido = document.createElement("div");
    contenido.className = "contenido-tarea";
    const nombre = document.createElement("span");
    nombre.textContent = archivo.name;
    const detalle = document.createElement("span");
    detalle.className = "detalle-tarea";
    detalle.textContent = "Pendiente · " + Math.ceil(archivo.size / 1024) + " KB";
    contenido.append(nombre, detalle);
    const botones = crearBotonQuitar("Quitar", () => {
      adjuntosPendientes.splice(indice, 1);
      dibujarPendientes();
    });
    fila.append(contenido, botones);
    item.appendChild(fila);
    listaAdjuntos.appendChild(item);
  });
}

async function cargarAdjuntos() {
  const idTarea = idTareaAdjuntos;
  try {
    const lista = await peticion("/api/tareas/" + idTarea + "/adjuntos");
    if (idTarea !== idTareaAdjuntos) return;
    if (lista.length === 0) {
      mostrarSinAdjuntos();
      return;
    }
    listaAdjuntos.replaceChildren();
    lista.forEach((adjunto) =>
      listaAdjuntos.appendChild(crearElementoAdjunto(adjunto))
    );
  } catch (error) {
    mensajeDialogo.textContent = error.message;
  }
}

function crearElementoAdjunto(adjunto) {
  const item = document.createElement("li");
  const fila = document.createElement("div");
  fila.className = "tarea-lista";
  const ruta = "/api/adjuntos/" + adjunto.id;

  if (adjunto.es_imagen) {
    // Miniatura que abre la imagen completa en otra pestaña
    const enlaceImagen = document.createElement("a");
    enlaceImagen.href = ruta;
    enlaceImagen.target = "_blank";
    enlaceImagen.rel = "noopener";
    const miniatura = document.createElement("img");
    miniatura.src = ruta;
    miniatura.alt = adjunto.nombre_archivo;
    miniatura.style.maxWidth = "64px";
    miniatura.style.maxHeight = "64px";
    enlaceImagen.appendChild(miniatura);
    fila.appendChild(enlaceImagen);
  }

  const contenido = document.createElement("div");
  contenido.className = "contenido-tarea";
  const enlace = document.createElement("a");
  enlace.href = ruta + "?descargar=1";
  enlace.textContent = adjunto.nombre_archivo;
  contenido.appendChild(enlace);

  const botones = crearBotonQuitar("Eliminar", async () => {
    if (!confirm('¿Eliminar el adjunto "' + adjunto.nombre_archivo + '"?'))
      return;
    try {
      await peticion(ruta, "DELETE");
      mensajeDialogo.textContent = "";
      cargarAdjuntos();
    } catch (error) {
      mensajeDialogo.textContent = error.message;
    }
  });

  fila.append(contenido, botones);
  item.appendChild(fila);
  return item;
}

function archivosValidos() {
  // Devuelve los archivos elegidos que no pasan de 5 MB y avisa de los demás
  const elegidos = Array.from(campoArchivo.files);
  if (elegidos.length === 0) {
    mensajeDialogo.textContent = "Selecciona un archivo";
    return [];
  }
  const grandes = elegidos.filter((a) => a.size > TAMANO_MAXIMO_ADJUNTO);
  mensajeDialogo.textContent = grandes.length
    ? "Pesan más de 5 MB: " + grandes.map((a) => a.name).join(", ")
    : "";
  return elegidos.filter((a) => a.size <= TAMANO_MAXIMO_ADJUNTO);
}

async function enviarArchivo(idTarea, archivo) {
  // Envía el archivo como formulario; peticion() solo manda JSON
  const formulario = new FormData();
  formulario.append("archivo", archivo);
  const respuesta = await fetch("/api/tareas/" + idTarea + "/adjuntos", {
    method: "POST",
    headers: { "X-CSRF-Token": tokenCsrf },
    body: formulario,
  });
  const datos = await respuesta.json().catch(() => ({}));
  if (respuesta.status === 401) {
    window.location.href = "login.html";
  }
  if (!respuesta.ok) {
    throw new Error(datos.error || "No se pudo subir el archivo");
  }
}

async function enviarVarios(idTarea, archivos) {
  // Sube los archivos uno por uno y devuelve los mensajes de los que fallaron
  const errores = [];
  for (const archivo of archivos) {
    try {
      await enviarArchivo(idTarea, archivo);
    } catch (error) {
      errores.push(archivo.name + ": " + error.message);
    }
  }
  return errores;
}

async function subirPendientes(idTarea) {
  // Se llama al guardar la tarea; incluye lo elegido aunque no se haya pulsado "Agregar"
  const archivos = adjuntosPendientes.concat(Array.from(campoArchivo.files));
  adjuntosPendientes = [];
  campoArchivo.value = "";
  const grandes = archivos.filter((a) => a.size > TAMANO_MAXIMO_ADJUNTO);
  const errores = await enviarVarios(
    idTarea,
    archivos.filter((a) => a.size <= TAMANO_MAXIMO_ADJUNTO)
  );
  return grandes.map((a) => a.name + ": pesa más de 5 MB").concat(errores);
}

async function subirAdjunto() {
  const archivos = archivosValidos();
  if (archivos.length === 0) return;
  campoArchivo.value = "";
  if (idTareaAdjuntos === null) {
    adjuntosPendientes.push(...archivos);
    dibujarPendientes();
    return;
  }
  const aviso = mensajeDialogo.textContent;
  botonSubirAdjunto.disabled = true;
  const errores = await enviarVarios(idTareaAdjuntos, archivos);
  botonSubirAdjunto.disabled = false;
  mensajeDialogo.textContent = [aviso, ...errores].filter(Boolean).join(" · ");
  cargarAdjuntos();
}

botonSubirAdjunto.addEventListener("click", subirAdjunto);
