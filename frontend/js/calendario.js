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
const hoy = new Date();
let mesMostrado = new Date(hoy.getFullYear(), hoy.getMonth(), 1);
let tareasDelMes = [];

function dosDigitos(numero) {
  return String(numero).padStart(2, "0");
}

function armarFecha(anio, mes, dia) {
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
      "/api/tareas?mes=" + anio + "-" + dosDigitos(mes + 1)
    );
    mensaje.textContent = "";
  } catch (error) {
    tareasDelMes = [];
    mensaje.textContent = error.message;
  }
  dibujarCalendario();
}

function crearEtiqueta(tarea) {
  // Crea la etiqueta de una tarea dentro del día (color según prioridad, tachada si está completada)
  const etiqueta = document.createElement("span");
  etiqueta.className =
    "etiqueta-tarea prioridad-" +
    tarea.prioridad +
    (tarea.completada ? " completada" : "");
  etiqueta.textContent = tarea.titulo;
  etiqueta.title = tarea.titulo + " (prioridad " + tarea.prioridad + ")";
  return etiqueta;
}

function dibujarCalendario() {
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
    tareasDelDia
      .slice(0, 3)
      .forEach((tarea) => celda.appendChild(crearEtiqueta(tarea)));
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
    await peticion("/api/logout", "POST");
  } finally {
    window.location.href = "/login.html";
  }
});

async function iniciar() {
  try {
    const sesion = await peticion("/api/sesion");
    tokenCsrf = sesion.csrf;
    document.getElementById("nombreUsuario").textContent = sesion.nombre;
    await cargarMaterias();
    await cargarMes();
    iniciarRecordatorios();
  } catch (error) {
    mensaje.textContent = error.message;
  }
}

iniciar();
