// Recordatorios: lista de pendientes, hora de aviso del usuario y notificaciones del navegador.
// Usa peticion() de api.js, abrirDia() de tareas.js y cargarMes()/mesMostrado/armarFecha()/dosDigitos() de calendario.js.
const dialogoRecordatorios = document.getElementById("dialogoRecordatorios");
const listaRecordatorios = document.getElementById("listaRecordatorios");
const botonRecordatorios = document.getElementById("botonRecordatorios");
const formHora = document.getElementById("formHora");
const campoHora = document.getElementById("horaRecordatorio");
const estadoNotificaciones = document.getElementById("estadoNotificaciones");
const mensajeRecordatorios = document.getElementById("mensajeRecordatorios");
const botonActivarNotificaciones = document.getElementById(
  "activarNotificaciones"
);
const CLAVE_AVISOS = "avisosTareas";
const INTERVALO_REVISION = 60 * 1000;
let horaAviso = "08:00";
let listaPendientes = [];
let revisionActiva = null;

function fechaLocalHoy() {
  const ahora = new Date();
  return armarFecha(ahora.getFullYear(), ahora.getMonth(), ahora.getDate());
}

function horaLocalActual() {
  const ahora = new Date();
  return dosDigitos(ahora.getHours()) + ":" + dosDigitos(ahora.getMinutes());
}

function leerAvisos() {
  // { idTarea: "AAAA-MM-DD" } con el último día en que se avisó cada tarea
  try {
    const avisos = JSON.parse(localStorage.getItem(CLAVE_AVISOS));
    return avisos && typeof avisos === "object" && !Array.isArray(avisos)
      ? avisos
      : {};
  } catch (error) {
    return {};
  }
}

function guardarAvisos(avisos) {
  // Solo se conservan los avisos de hoy para que no crezca sin límite
  const hoy = fechaLocalHoy();
  const deHoy = {};
  Object.keys(avisos).forEach((id) => {
    if (avisos[id] === hoy) deHoy[id] = hoy;
  });
  localStorage.setItem(CLAVE_AVISOS, JSON.stringify(deHoy));
}

function describirDias(dias) {
  if (dias === 0) return "vence hoy";
  if (dias === 1) return "vence mañana";
  if (dias > 1) return "vence en " + dias + " días";
  if (dias === -1) return "venció ayer";
  return "venció hace " + -dias + " días";
}

function detalleRecordatorio(tarea) {
  return (
    "Prioridad " +
    tarea.prioridad +
    " · " +
    describirDias(tarea.dias_restantes) +
    (tarea.materia ? " · " + tarea.materia : "")
  );
}

function actualizarEstadoNotificaciones() {
  botonActivarNotificaciones.hidden = true;
  if (!("Notification" in window)) {
    estadoNotificaciones.textContent =
      "Este navegador no permite notificaciones.";
  } else if (Notification.permission === "granted") {
    estadoNotificaciones.textContent =
      "Notificaciones activadas. Se avisa a partir de las " + horaAviso + ".";
  } else if (Notification.permission === "denied") {
    estadoNotificaciones.textContent =
      "Las notificaciones están bloqueadas. Permítelas en la configuración del sitio del navegador.";
  } else {
    estadoNotificaciones.textContent = "Las notificaciones están desactivadas.";
    botonActivarNotificaciones.hidden = false;
  }
}

async function irADia(fecha) {
  // Cambia el calendario al mes de la tarea y abre ese día
  const [anio, mes] = fecha.split("-").map(Number);
  mesMostrado = new Date(anio, mes - 1, 1);
  await cargarMes();
  abrirDia(fecha);
}

function crearElementoRecordatorio(tarea) {
  const item = document.createElement("li");
  const fila = document.createElement("div");
  fila.className = "tarea-lista";

  const contenido = document.createElement("div");
  contenido.className = "contenido-tarea";
  const titulo = document.createElement("strong");
  titulo.textContent = tarea.titulo;
  const detalle = document.createElement("span");
  detalle.className = "detalle-tarea";
  detalle.textContent = detalleRecordatorio(tarea);
  const aviso = document.createElement("span");
  aviso.className = "detalle-tarea";
  aviso.textContent = tarea.avisar_hoy ? "Se avisa hoy" : "Sin aviso hoy";
  contenido.append(titulo, detalle, aviso);

  const botones = document.createElement("div");
  botones.className = "botones-tarea";
  const botonVer = document.createElement("button");
  botonVer.type = "button";
  botonVer.className = "boton-secundario boton-chico";
  botonVer.textContent = "Ver día";
  botonVer.addEventListener("click", () => {
    dialogoRecordatorios.close();
    irADia(tarea.fecha_vencimiento);
  });
  botones.appendChild(botonVer);

  fila.append(contenido, botones);
  item.appendChild(fila);
  return item;
}

function dibujarRecordatorios() {
  listaRecordatorios.replaceChildren();
  if (listaPendientes.length === 0) {
    const vacio = document.createElement("li");
    vacio.className = "sin-tareas";
    vacio.textContent = "No tienes tareas pendientes próximas.";
    listaRecordatorios.appendChild(vacio);
    return;
  }
  listaPendientes.forEach((tarea) =>
    listaRecordatorios.appendChild(crearElementoRecordatorio(tarea))
  );
}

function notificar(porAvisar) {
  // Una notificación por tarea y por día, solo después de la hora de aviso
  if (!("Notification" in window) || Notification.permission !== "granted")
    return;
  if (horaLocalActual() < horaAviso) return;
  const hoy = fechaLocalHoy();
  const avisos = leerAvisos();
  porAvisar.forEach((tarea) => {
    if (avisos[tarea.id] === hoy) return;
    const notificacion = new Notification("Recordatorio: " + tarea.titulo, {
      body: detalleRecordatorio(tarea),
      tag: "tarea-" + tarea.id,
    });
    notificacion.addEventListener("click", () => {
      window.focus();
      irADia(tarea.fecha_vencimiento);
    });
    avisos[tarea.id] = hoy;
  });
  guardarAvisos(avisos);
}

async function revisarRecordatorios() {
  try {
    listaPendientes = await peticion("/api/recordatorios");
  } catch (error) {
    mensajeRecordatorios.textContent = error.message;
    return;
  }
  const porAvisar = listaPendientes.filter((tarea) => tarea.avisar_hoy);
  botonRecordatorios.textContent =
    porAvisar.length > 0
      ? "Recordatorios (" + porAvisar.length + ")"
      : "Recordatorios";
  if (dialogoRecordatorios.open) dibujarRecordatorios();
  notificar(porAvisar);
}

async function cargarConfiguracion() {
  try {
    const configuracion = await peticion("/api/configuracion");
    horaAviso = configuracion.hora_recordatorio;
  } catch (error) {
    mensajeRecordatorios.textContent = error.message;
  }
}

async function iniciarRecordatorios() {
  // Se llama desde calendario.js cuando ya hay sesión y token CSRF
  await cargarConfiguracion();
  await revisarRecordatorios();
  if (revisionActiva === null) {
    revisionActiva = setInterval(revisarRecordatorios, INTERVALO_REVISION);
  }
}

botonRecordatorios.addEventListener("click", () => {
  campoHora.value = horaAviso;
  mensajeRecordatorios.textContent = "";
  actualizarEstadoNotificaciones();
  dibujarRecordatorios();
  dialogoRecordatorios.showModal();
  revisarRecordatorios();
});

formHora.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    const configuracion = await peticion("/api/configuracion", "PUT", {
      hora_recordatorio: campoHora.value,
    });
    horaAviso = configuracion.hora_recordatorio;
    mensajeRecordatorios.textContent = "Hora guardada: " + horaAviso;
    actualizarEstadoNotificaciones();
    revisarRecordatorios();
  } catch (error) {
    mensajeRecordatorios.textContent = error.message;
  }
});

botonActivarNotificaciones.addEventListener("click", async () => {
  await Notification.requestPermission();
  actualizarEstadoNotificaciones();
  revisarRecordatorios();
});

document
  .getElementById("cerrarRecordatorios")
  .addEventListener("click", () => dialogoRecordatorios.close());
