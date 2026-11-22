const nombresMeses = [
  "Enero",
  "Febrero",
  "Marzo",
  "Abril",
  "Mayo",
  "Junio",
  "Julio",
  "Agosto",
  "Septiembre",
  "Octubre",
  "Noviembre",
  "Diciembre",
];
const cuadricula = document.getElementById("cuadricula");
const tituloMes = document.getElementById("tituloMes");
const mensaje = document.getElementById("mensaje");
const dialogo = document.getElementById("dialogoDia");
const tituloDia = document.getElementById("tituloDia");
const listaTareasDia = document.getElementById("listaTareasDia");
const formTarea = document.getElementById("formTarea");
const mensajeDialogo = document.getElementById("mensajeDialogo");
const hoy = new Date();
let mesMostrado = new Date(hoy.getFullYear(), hoy.getMonth(), 1);
let tareasDelMes = [];
let fechaSeleccionada = "";

function dosDigitos(numero) {
  // Convierte 5 en "05"
  return String(numero).padStart(2, "0");
}

function armarFecha(anio, mes, dia) {
  // Arma una fecha AAAA-MM-DD
  return anio + "-" + dosDigitos(mes + 1) + "-" + dosDigitos(dia);
}

function tareasDeLaFecha(fecha) {
  // Filtra las tareas que vencen en esa fecha
  return tareasDelMes.filter((tarea) => tarea.fecha_vencimiento === fecha);
}

async function cargarMes() {
  // Pide al servidor las tareas del mes mostrado y dibuja el calendario
  const anio = mesMostrado.getFullYear();
  const mes = mesMostrado.getMonth();
  try {
    tareasDelMes = await peticion(
      "api/tareas?mes=" + anio + "-" + dosDigitos(mes + 1)
    );
    mensaje.textContent = "";
  } catch (error) {
    tareasDelMes = [];
    mensaje.textContent = error.message;
  }
  dibujarCalendario();
}

function dibujarCalendario() {
  // Dibuja los días del mes con sus tareas
  const anio = mesMostrado.getFullYear();
  const mes = mesMostrado.getMonth();
  const diasDelMes = new Date(anio, mes + 1, 0).getDate();
  const diaInicio = new Date(anio, mes, 1).getDay();
  const fechaHoy = armarFecha(hoy.getFullYear(), hoy.getMonth(), hoy.getDate());
  tituloMes.textContent = nombresMeses[mes] + " " + anio;
  cuadricula.replaceChildren();
  for (let i = 0; i < diaInicio; i++) {
    const vacio = document.createElement("div");
    vacio.className = "dia-vacio";
    cuadricula.appendChild(vacio);
  }
  for (let dia = 1; dia <= diasDelMes; dia++) {
    const fecha = armarFecha(anio, mes, dia);
    const celda = document.createElement("button");
    celda.type = "button";
    celda.className = fecha === fechaHoy ? "dia hoy" : "dia";
    const numero = document.createElement("span");
    numero.className = "numero-dia";
    numero.textContent = dia;
    celda.appendChild(numero);
    const tareasDelDia = tareasDeLaFecha(fecha);
    tareasDelDia.slice(0, 3).forEach((tarea) => {
      const etiqueta = document.createElement("span");
      etiqueta.className = "etiqueta-tarea";
      etiqueta.textContent = tarea.titulo;
      celda.appendChild(etiqueta);
    });
    if (tareasDelDia.length > 3) {
      const mas = document.createElement("span");
      mas.className = "mas-tareas";
      mas.textContent = "+" + (tareasDelDia.length - 3) + " más";
      celda.appendChild(mas);
    }
    celda.addEventListener("click", () => abrirDia(fecha));
    cuadricula.appendChild(celda);
  }
}

function abrirDia(fecha) {
  // Abre la ventana del día con sus tareas y el formulario para agregar otra
  fechaSeleccionada = fecha;
  const partes = fecha.split("-");
  tituloDia.textContent =
    Number(partes[2]) +
    " de " +
    nombresMeses[Number(partes[1]) - 1].toLowerCase() +
    " de " +
    partes[0];
  listaTareasDia.replaceChildren();
  const tareasDelDia = tareasDeLaFecha(fecha);
  if (tareasDelDia.length === 0) {
    const vacio = document.createElement("li");
    vacio.className = "sin-tareas";
    vacio.textContent = "No hay tareas para este día.";
    listaTareasDia.appendChild(vacio);
  }
  tareasDelDia.forEach((tarea) => {
    const elemento = document.createElement("li");
    const titulo = document.createElement("strong");
    titulo.textContent = tarea.titulo;
    elemento.appendChild(titulo);
    if (tarea.descripcion) {
      const descripcion = document.createElement("p");
      descripcion.textContent = tarea.descripcion;
      elemento.appendChild(descripcion);
    }
    listaTareasDia.appendChild(elemento);
  });
  formTarea.reset();
  mensajeDialogo.textContent = "";
  dialogo.showModal();
}

formTarea.addEventListener("submit", async (evento) => {
  // Guarda la tarea nueva en el día seleccionado y recarga el calendario
  evento.preventDefault();
  try {
    await peticion("api/tareas", "POST", {
      titulo: document.getElementById("tareaTitulo").value,
      descripcion: document.getElementById("tareaDescripcion").value,
      fecha_vencimiento: fechaSeleccionada,
    });
    dialogo.close();
    await cargarMes();
  } catch (error) {
    mensajeDialogo.textContent = error.message;
  }
});

document
  .getElementById("cerrarDialogo")
  .addEventListener("click", () => dialogo.close());

document.getElementById("mesAnterior").addEventListener("click", () => {
  mesMostrado = new Date(
    mesMostrado.getFullYear(),
    mesMostrado.getMonth() - 1,
    1
  );
  cargarMes();
});

document.getElementById("mesSiguiente").addEventListener("click", () => {
  mesMostrado = new Date(
    mesMostrado.getFullYear(),
    mesMostrado.getMonth() + 1,
    1
  );
  cargarMes();
});

document.getElementById("botonSalir").addEventListener("click", async () => {
  try {
    await peticion("api/logout", "POST");
  } finally {
    window.location.href = "login.html";
  }
});

async function iniciar() {
  try {
    const sesion = await peticion("api/sesion");
    tokenCsrf = sesion.csrf;
    document.getElementById("nombreUsuario").textContent = sesion.nombre;
    await cargarMes();
  } catch (error) {
    mensaje.textContent = error.message;
  }
}

iniciar();
