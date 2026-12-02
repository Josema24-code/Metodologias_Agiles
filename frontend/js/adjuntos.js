// Adjuntos de la tarea que se está editando: listar, subir, ver y borrar.
// Usa tokenCsrf y peticion() de api.js y mensajeDialogo de tareas.js.
const seccionAdjuntos = document.getElementById("seccionAdjuntos");
const avisoAdjuntos = document.getElementById("avisoAdjuntos");
const listaAdjuntos = document.getElementById("listaAdjuntos");
const campoArchivo = document.getElementById("archivoAdjunto");
const botonSubirAdjunto = document.getElementById("botonSubirAdjunto");
const TAMANO_MAXIMO_ADJUNTO = 5 * 1024 * 1024;
let idTareaAdjuntos = null;

function mostrarAdjuntos(idTarea) {
  idTareaAdjuntos = idTarea;
  seccionAdjuntos.hidden = false;
  avisoAdjuntos.hidden = true;
  cargarAdjuntos();
}

function ocultarAdjuntos() {
  idTareaAdjuntos = null;
  seccionAdjuntos.hidden = true;
  avisoAdjuntos.hidden = false;
  listaAdjuntos.replaceChildren();
  campoArchivo.value = "";
}

async function cargarAdjuntos() {
  const idTarea = idTareaAdjuntos;
  try {
    const lista = await peticion("/api/tareas/" + idTarea + "/adjuntos");
    if (idTarea !== idTareaAdjuntos) return;
    listaAdjuntos.replaceChildren();
    if (lista.length === 0) {
      const vacio = document.createElement("li");
      vacio.className = "sin-tareas";
      vacio.textContent = "Sin adjuntos.";
      listaAdjuntos.appendChild(vacio);
      return;
    }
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

  const botones = document.createElement("div");
  botones.className = "botones-tarea";
  const botonEliminar = document.createElement("button");
  botonEliminar.type = "button";
  botonEliminar.className = "boton-peligro boton-chico";
  botonEliminar.textContent = "Eliminar";
  botonEliminar.addEventListener("click", async () => {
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
  botones.appendChild(botonEliminar);

  fila.append(contenido, botones);
  item.appendChild(fila);
  return item;
}

async function subirAdjunto() {
  // Envía el archivo como formulario; peticion() solo manda JSON
  const archivo = campoArchivo.files[0];
  if (!archivo) {
    mensajeDialogo.textContent = "Selecciona un archivo";
    return;
  }
  if (archivo.size > TAMANO_MAXIMO_ADJUNTO) {
    mensajeDialogo.textContent = "El archivo pesa más de 5 MB";
    return;
  }
  const formulario = new FormData();
  formulario.append("archivo", archivo);
  botonSubirAdjunto.disabled = true;
  try {
    const respuesta = await fetch(
      "/api/tareas/" + idTareaAdjuntos + "/adjuntos",
      {
        method: "POST",
        headers: { "X-CSRF-Token": tokenCsrf },
        body: formulario,
      }
    );
    const datos = await respuesta.json().catch(() => ({}));
    if (respuesta.status === 401) {
      window.location.href = "login.html";
      return;
    }
    if (!respuesta.ok) {
      throw new Error(datos.error || "No se pudo subir el archivo");
    }
    campoArchivo.value = "";
    mensajeDialogo.textContent = "";
    cargarAdjuntos();
  } catch (error) {
    mensajeDialogo.textContent = error.message;
  } finally {
    botonSubirAdjunto.disabled = false;
  }
}

botonSubirAdjunto.addEventListener("click", subirAdjunto);
