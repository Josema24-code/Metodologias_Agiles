// Lógica del diálogo de un día: materias y alta, edición, completado y borrado de tareas.
// Usa peticion() de api.js y cargarMes()/tareasDeLaFecha() de calendario.js.
const dialogoDia = document.getElementById("dialogoDia");
const tituloDia = document.getElementById("tituloDia");
const listaTareasDia = document.getElementById("listaTareasDia");
const formTarea = document.getElementById("formTarea");
const tituloFormulario = document.getElementById("tituloFormulario");
const campoTitulo = document.getElementById("tareaTitulo");
const campoDescripcion = document.getElementById("tareaDescripcion");
const campoFecha = document.getElementById("tareaFecha");
const campoPrioridad = document.getElementById("tareaPrioridad");
const campoMateria = document.getElementById("tareaMateria");
const campoNuevaMateria = document.getElementById("nuevaMateria");
const mensajeDialogo = document.getElementById("mensajeDialogo");
const botonCancelarEdicion = document.getElementById("cancelarEdicion");
const botonGuardar = document.getElementById("botonGuardar");
let fechaAbierta = "";
let idTareaEditando = null;

async function cargarMaterias(idSeleccionada = campoMateria.value) {
  // Llena el selector de materias con las del usuario
  const lista = await peticion("/api/materias");
  campoMateria.replaceChildren(new Option("Sin materia", ""));
  lista.forEach((materia) =>
    campoMateria.appendChild(new Option(materia.nombre, materia.id))
  );
  campoMateria.value = idSeleccionada == null ? "" : String(idSeleccionada);
  if (campoMateria.selectedIndex === -1) {
    campoMateria.value = "";
  }
}

function textoFecha(fecha) {
  // "2026-12-01" -> "martes, 1 de diciembre de 2026"
  const [anio, mes, dia] = fecha.split("-").map(Number);
  return new Date(anio, mes - 1, dia).toLocaleDateString("es", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

function limpiarFormulario() {
  // Deja el formulario listo para una tarea nueva en el día abierto
  idTareaEditando = null;
  formTarea.reset();
  campoFecha.value = fechaAbierta;
  campoPrioridad.value = "media";
  campoMateria.value = "";
  tituloFormulario.textContent = "Nueva tarea";
  botonGuardar.textContent = "Guardar tarea";
  botonCancelarEdicion.hidden = true;
  ocultarAdjuntos();
}

function editarTarea(tarea) {
  // Carga la tarea en el formulario para modificarla
  idTareaEditando = tarea.id;
  campoTitulo.value = tarea.titulo;
  campoDescripcion.value = tarea.descripcion || "";
  campoFecha.value = tarea.fecha_vencimiento;
  campoPrioridad.value = tarea.prioridad;
  campoMateria.value = tarea.id_materia == null ? "" : String(tarea.id_materia);
  tituloFormulario.textContent = "Editar tarea";
  botonGuardar.textContent = "Guardar cambios";
  botonCancelarEdicion.hidden = false;
  mensajeDialogo.textContent = "";
  mostrarAdjuntos(tarea.id);
  campoTitulo.focus();
}

async function ejecutarYRecargar(accion) {
  // Ejecuta una petición, muestra el error si lo hay y refresca calendario y lista
  try {
    await accion();
    mensajeDialogo.textContent = "";
  } catch (error) {
    mensajeDialogo.textContent = error.message;
    return false;
  }
  await cargarMes();
  dibujarListaDia();
  revisarRecordatorios();
  actualizarBusqueda();
  return true;
}

function crearElementoTarea(tarea) {
  const item = document.createElement("li");
  const fila = document.createElement("div");
  fila.className = "tarea-lista" + (tarea.completada ? " completada" : "");

  const casilla = document.createElement("input");
  casilla.type = "checkbox";
  casilla.checked = tarea.completada;
  casilla.setAttribute("aria-label", "Marcar como completada: " + tarea.titulo);
  casilla.addEventListener("change", () =>
    ejecutarYRecargar(() =>
      peticion("/api/tareas/" + tarea.id + "/completar", "PATCH", {
        completada: casilla.checked,
      })
    )
  );

  const contenido = document.createElement("div");
  contenido.className = "contenido-tarea";
  const titulo = document.createElement("strong");
  titulo.textContent = tarea.titulo;
  const detalle = document.createElement("span");
  detalle.className = "detalle-tarea";
  detalle.textContent =
    "Prioridad " +
    tarea.prioridad +
    (tarea.materia ? " · " + tarea.materia : "");
  contenido.append(titulo, detalle);
  if (tarea.descripcion) {
    const descripcion = document.createElement("p");
    descripcion.textContent = tarea.descripcion;
    contenido.appendChild(descripcion);
  }

  const botones = document.createElement("div");
  botones.className = "botones-tarea";
  const botonEditar = document.createElement("button");
  botonEditar.type = "button";
  botonEditar.className = "boton-secundario boton-chico";
  botonEditar.textContent = "Editar";
  botonEditar.addEventListener("click", () => editarTarea(tarea));
  const botonEliminar = document.createElement("button");
  botonEliminar.type = "button";
  botonEliminar.className = "boton-peligro boton-chico";
  botonEliminar.textContent = "Eliminar";
  botonEliminar.addEventListener("click", async () => {
    if (!confirm('¿Eliminar la tarea "' + tarea.titulo + '"?')) return;
    await ejecutarYRecargar(() =>
      peticion("/api/tareas/" + tarea.id, "DELETE")
    );
    if (idTareaEditando === tarea.id) limpiarFormulario();
  });
  botones.append(botonEditar, botonEliminar);

  fila.append(casilla, contenido, botones);
  item.appendChild(fila);
  return item;
}

function dibujarListaDia() {
  // Muestra las tareas del día abierto
  const lista = tareasDeLaFecha(fechaAbierta);
  listaTareasDia.replaceChildren();
  if (lista.length === 0) {
    const vacio = document.createElement("li");
    vacio.className = "sin-tareas";
    vacio.textContent = "No hay tareas para este día.";
    listaTareasDia.appendChild(vacio);
    return;
  }
  lista.forEach((tarea) =>
    listaTareasDia.appendChild(crearElementoTarea(tarea))
  );
}

function abrirDia(fecha) {
  // Abre el diálogo del día con sus tareas y el formulario para agregar una
  fechaAbierta = fecha;
  tituloDia.textContent = textoFecha(fecha);
  mensajeDialogo.textContent = "";
  limpiarFormulario();
  dibujarListaDia();
  dialogoDia.showModal();
}

formTarea.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const datos = {
    titulo: campoTitulo.value.trim(),
    descripcion: campoDescripcion.value.trim(),
    fecha_vencimiento: campoFecha.value,
    prioridad: campoPrioridad.value,
    id_materia: campoMateria.value ? Number(campoMateria.value) : null,
  };
  botonGuardar.disabled = true;
  const esNueva = idTareaEditando === null;
  let guardada = null;
  const ok = await ejecutarYRecargar(async () => {
    guardada = esNueva
      ? await peticion("/api/tareas", "POST", datos)
      : await peticion("/api/tareas/" + idTareaEditando, "PUT", datos);
  });
  botonGuardar.disabled = false;
  if (!ok) return;
  if (esNueva) {
    // La tarea nueva queda abierta para poder adjuntarle archivos
    editarTarea(guardada);
    mensajeDialogo.textContent = "Tarea guardada. Ya puedes adjuntar archivos.";
  } else {
    limpiarFormulario();
  }
});

document
  .getElementById("botonNuevaMateria")
  .addEventListener("click", async () => {
    // Crea la materia y la deja seleccionada en el formulario
    const nombre = campoNuevaMateria.value.trim();
    if (!nombre) {
      mensajeDialogo.textContent = "Escribe el nombre de la materia";
      campoNuevaMateria.focus();
      return;
    }
    try {
      const nueva = await peticion("/api/materias", "POST", { nombre });
      await cargarMaterias(nueva.id);
      campoNuevaMateria.value = "";
      mensajeDialogo.textContent = "";
    } catch (error) {
      mensajeDialogo.textContent = error.message;
    }
  });

campoNuevaMateria.addEventListener("keydown", (evento) => {
  // Enter en este campo agrega la materia en vez de enviar el formulario de la tarea
  if (evento.key === "Enter") {
    evento.preventDefault();
    document.getElementById("botonNuevaMateria").click();
  }
});

botonCancelarEdicion.addEventListener("click", () => {
  limpiarFormulario();
  mensajeDialogo.textContent = "";
});

document
  .getElementById("cerrarDialogo")
  .addEventListener("click", () => dialogoDia.close());
