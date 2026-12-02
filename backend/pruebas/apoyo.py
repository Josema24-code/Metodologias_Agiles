import uuid
from app import app
from db import ejecutar
from routes.adjuntos import borrar_archivos

DOMINIO_PRUEBAS = "@pruebas.local"


class Cliente:
    # Cliente de pruebas de Flask con un usuario temporal y su token CSRF
    def __init__(self):
        self.http = app.test_client()
        self.correo = "prueba_" + uuid.uuid4().hex[:12] + DOMINIO_PRUEBAS
        contrasena = "clave-de-prueba-123"
        respuesta = self.http.post(
            "/api/registro", json={"nombre": "Usuario prueba", "correo": self.correo, "contrasena": contrasena}
        )
        assert respuesta.status_code == 201, respuesta.get_json()
        respuesta = self.http.post("/api/login", json={"correo": self.correo, "contrasena": contrasena})
        assert respuesta.status_code == 200, respuesta.get_json()
        self.csrf = self.http.get("/api/sesion").get_json()["csrf"]

    def get(self, ruta):
        return self.http.get(ruta)

    def enviar(self, metodo, ruta, **opciones):
        cabeceras = {"X-CSRF-Token": self.csrf}
        return self.http.open(ruta, method=metodo, headers=cabeceras, **opciones)


def borrar_usuarios_de_prueba():
    # Borra archivos y usuarios temporales; tareas y adjuntos caen en cascada
    rutas = ejecutar(
        "SELECT a.ruta FROM adjuntos a JOIN tareas t ON t.id = a.id_tarea JOIN usuarios u ON u.id = t.id_usuario "
        "WHERE u.correo LIKE %s",
        ("%" + DOMINIO_PRUEBAS,),
        "todos",
    )
    borrar_archivos([fila["ruta"] for fila in rutas])
    ejecutar("DELETE FROM usuarios WHERE correo LIKE %s", ("%" + DOMINIO_PRUEBAS,))


def existe_columna_hora():
    fila = ejecutar(
        "SELECT 1 AS existe FROM information_schema.columns "
        "WHERE table_name = 'usuarios' AND column_name = 'hora_recordatorio'",
        (),
        "uno",
    )
    return fila is not None
