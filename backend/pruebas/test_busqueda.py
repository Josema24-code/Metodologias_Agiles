import unittest
from urllib.parse import quote
from app import app
from pruebas.apoyo import Cliente, borrar_usuarios_de_prueba


class PruebaBusqueda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ana = Cliente()
        cls.beto = Cliente()
        materia = cls.ana.enviar("POST", "/api/materias", json={"nombre": "Química Orgánica"}).get_json()
        tareas = [
            {"titulo": "Ensayo de historia", "descripcion": "Revolución mexicana"},
            {"titulo": "Laboratorio", "descripcion": "Reporte de práctica", "id_materia": materia["id"]},
            {"titulo": "Descuento 100% real", "descripcion": ""},
            {"titulo": "Otra cosa", "descripcion": "nada que ver"},
        ]
        for tarea in tareas:
            tarea["fecha_vencimiento"] = "2026-12-15"
            assert cls.ana.enviar("POST", "/api/tareas", json=tarea).status_code == 201
        cls.beto.enviar("POST", "/api/tareas", json={"titulo": "Ensayo secreto de Beto", "fecha_vencimiento": "2026-12-15"})

    @classmethod
    def tearDownClass(cls):
        borrar_usuarios_de_prueba()

    def buscar(self, cliente, texto):
        return cliente.get("/api/tareas/buscar?q=" + quote(texto))

    def titulos(self, cliente, texto):
        respuesta = self.buscar(cliente, texto)
        self.assertEqual(respuesta.status_code, 200, respuesta.get_json())
        return sorted(tarea["titulo"] for tarea in respuesta.get_json())

    def test_por_titulo_sin_importar_mayusculas(self):
        self.assertEqual(self.titulos(self.ana, "ENSAYO"), ["Ensayo de historia"])

    def test_por_descripcion(self):
        self.assertEqual(self.titulos(self.ana, "revolución"), ["Ensayo de historia"])

    def test_por_materia(self):
        self.assertEqual(self.titulos(self.ana, "química"), ["Laboratorio"])

    def test_comodines_se_buscan_literal(self):
        self.assertEqual(self.titulos(self.ana, "100%"), ["Descuento 100% real"])
        self.assertEqual(self.titulos(self.ana, "%%"), [])
        self.assertEqual(self.titulos(self.ana, "__"), [])

    def test_no_ve_tareas_de_otro(self):
        self.assertEqual(self.titulos(self.beto, "ensayo"), ["Ensayo secreto de Beto"])
        self.assertEqual(self.titulos(self.ana, "secreto"), [])

    def test_texto_invalido(self):
        for texto in ("", "a", "   ", "x" * 101):
            with self.subTest(texto=texto):
                self.assertEqual(self.buscar(self.ana, texto).status_code, 400)

    def test_sin_sesion(self):
        self.assertEqual(app.test_client().get("/api/tareas/buscar?q=ensayo").status_code, 401)


if __name__ == "__main__":
    unittest.main()
