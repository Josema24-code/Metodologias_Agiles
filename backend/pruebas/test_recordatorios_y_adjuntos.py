import io
import os
import unittest
from datetime import date, timedelta
from pruebas.apoyo import Cliente, borrar_usuarios_de_prueba
from routes.adjuntos import CARPETA_SUBIDAS
from db import ejecutar

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def fecha(dias):
    return (date.today() + timedelta(days=dias)).isoformat()


class PruebaRecordatorios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ana = Cliente()
        cls.beto = Cliente()

    @classmethod
    def tearDownClass(cls):
        borrar_usuarios_de_prueba()

    def crear_tarea(self, cliente, titulo, prioridad, dias):
        respuesta = cliente.enviar("POST", "/api/tareas", json={
            "titulo": titulo, "prioridad": prioridad, "fecha_vencimiento": fecha(dias),
        })
        self.assertEqual(respuesta.status_code, 201, respuesta.get_json())
        return respuesta.get_json()

    def test_lista_y_avisar_hoy(self):
        self.crear_tarea(self.ana, "alta en 5", "alta", 5)
        self.crear_tarea(self.ana, "baja en 5", "baja", 5)
        self.crear_tarea(self.ana, "baja mañana", "baja", 1)
        self.crear_tarea(self.ana, "media vencida 31", "media", -31)
        self.crear_tarea(self.ana, "alta en 20", "alta", 20)
        hecha = self.crear_tarea(self.ana, "alta hecha", "alta", 0)
        self.ana.enviar("PATCH", "/api/tareas/" + str(hecha["id"]) + "/completar", json={"completada": True})
        self.crear_tarea(self.beto, "de beto", "alta", 0)

        lista = self.ana.get("/api/recordatorios").get_json()
        avisos = {tarea["titulo"]: tarea["avisar_hoy"] for tarea in lista}
        self.assertEqual(avisos, {
            "alta en 5": True,
            "baja en 5": False,
            "baja mañana": True,
            "media vencida 31": False,
        })

    def test_sin_sesion(self):
        from app import app
        self.assertEqual(app.test_client().get("/api/recordatorios").status_code, 401)


class PruebaAdjuntos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ana = Cliente()
        cls.beto = Cliente()

    @classmethod
    def tearDownClass(cls):
        borrar_usuarios_de_prueba()

    def setUp(self):
        respuesta = self.ana.enviar("POST", "/api/tareas", json={"titulo": "con adjuntos", "fecha_vencimiento": fecha(2)})
        self.tarea = respuesta.get_json()["id"]

    def subir(self, cliente, id_tarea, contenido, nombre):
        return cliente.enviar(
            "POST", "/api/tareas/" + str(id_tarea) + "/adjuntos",
            data={"archivo": (io.BytesIO(contenido), nombre)}, content_type="multipart/form-data",
        )

    def ruta_en_disco(self, id_adjunto):
        fila = ejecutar("SELECT ruta FROM adjuntos WHERE id = %s", (id_adjunto,), "uno")
        return os.path.join(CARPETA_SUBIDAS, fila["ruta"])

    def test_subir_ver_y_borrar_imagen(self):
        respuesta = self.subir(self.ana, self.tarea, PNG, "foto.png")
        self.assertEqual(respuesta.status_code, 201, respuesta.get_json())
        adjunto = respuesta.get_json()
        self.assertTrue(adjunto["es_imagen"])
        archivo = self.ruta_en_disco(adjunto["id"])
        self.assertTrue(os.path.exists(archivo))

        vista = self.ana.get("/api/adjuntos/" + str(adjunto["id"]))
        self.assertEqual(vista.status_code, 200)
        self.assertEqual(vista.mimetype, "image/png")
        self.assertEqual(vista.data, PNG)
        vista.close()

        lista = self.ana.get("/api/tareas/" + str(self.tarea) + "/adjuntos").get_json()
        self.assertEqual([a["nombre_archivo"] for a in lista], ["foto.png"])

        self.assertEqual(self.ana.enviar("DELETE", "/api/adjuntos/" + str(adjunto["id"])).status_code, 200)
        self.assertFalse(os.path.exists(archivo))

    def test_rechaza_archivos_no_permitidos(self):
        casos = [(b"no soy imagen", "falsa.png"), (b"MZ\x90\x00", "programa.exe"), (b"<svg/>", "dibujo.svg"),
                 (b"sin extension", "archivo")]
        for contenido, nombre in casos:
            with self.subTest(nombre=nombre):
                self.assertEqual(self.subir(self.ana, self.tarea, contenido, nombre).status_code, 400)

    def test_otro_usuario_no_ve_ni_borra(self):
        adjunto = self.subir(self.ana, self.tarea, b"%PDF-1.4 hola", "tarea.pdf").get_json()
        ruta = "/api/adjuntos/" + str(adjunto["id"])
        self.assertEqual(self.beto.get(ruta).status_code, 404)
        self.assertEqual(self.beto.enviar("DELETE", ruta).status_code, 404)
        self.assertEqual(self.beto.get("/api/tareas/" + str(self.tarea) + "/adjuntos").status_code, 404)
        self.assertEqual(self.subir(self.beto, self.tarea, PNG, "intruso.png").status_code, 404)
        descarga = self.ana.get(ruta)
        self.assertIn("attachment", descarga.headers["Content-Disposition"])
        descarga.close()

    def test_borrar_tarea_borra_sus_archivos(self):
        adjunto = self.subir(self.ana, self.tarea, PNG, "foto.png").get_json()
        archivo = self.ruta_en_disco(adjunto["id"])
        self.assertEqual(self.ana.enviar("DELETE", "/api/tareas/" + str(self.tarea)).status_code, 200)
        self.assertFalse(os.path.exists(archivo))


if __name__ == "__main__":
    unittest.main()
