// Token de seguridad que el servidor da al iniciar sesión (se envía en cada petición que modifica datos)
let tokenCsrf = "";

async function peticion(ruta, metodo = "GET", cuerpo = null) {
  const opciones = { method: metodo, headers: {} };
  if (cuerpo) {
    opciones.headers["Content-Type"] = "application/json";
    opciones.body = JSON.stringify(cuerpo);
  }
  if (metodo !== "GET") {
    opciones.headers["X-CSRF-Token"] = tokenCsrf;
  }
  const respuesta = await fetch(ruta, opciones);
  const datos = await respuesta.json().catch(() => ({}));
  if (respuesta.status === 401 && !window.location.pathname.includes("login")) {
    window.location.href = "login.html";
  }
  if (!respuesta.ok) {
    throw new Error(datos.error || "No se pudo completar la acción");
  }
  return datos;
}
