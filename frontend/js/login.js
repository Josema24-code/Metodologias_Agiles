const formLogin = document.getElementById("formLogin");
const formRegistro = document.getElementById("formRegistro");
const mensaje = document.getElementById("mensaje");

document.getElementById("verRegistro").addEventListener("click", () => {
  formLogin.hidden = true;
  formRegistro.hidden = false;
  mensaje.textContent = "";
});

document.getElementById("verLogin").addEventListener("click", () => {
  // Regresa a la pantalla de iniciar sesión
  formRegistro.hidden = true;
  formLogin.hidden = false;
  mensaje.textContent = "";
});

formLogin.addEventListener("submit", async (evento) => {
  // Inicia sesión y manda al calendario
  evento.preventDefault();
  try {
    await peticion("/api/login", "POST", {
      correo: document.getElementById("loginCorreo").value,
      contrasena: document.getElementById("loginContrasena").value,
    });
    window.location.href = "calendario.html";
  } catch (error) {
    mensaje.textContent = error.message;
  }
});

formRegistro.addEventListener("submit", async (evento) => {
  // Crea la cuenta, inicia sesión y manda al calendario
  evento.preventDefault();
  const correo = document.getElementById("registroCorreo").value;
  const contrasena = document.getElementById("registroContrasena").value;
  try {
    await peticion("/api/registro", "POST", {
      nombre: document.getElementById("registroNombre").value,
      correo: correo,
      contrasena: contrasena,
    });
    await peticion("/api/login", "POST", {
      correo: correo,
      contrasena: contrasena,
    });
    window.location.href = "calendario.html";
  } catch (error) {
    mensaje.textContent = error.message;
  }
});
