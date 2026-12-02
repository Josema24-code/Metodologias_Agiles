import unittest
from app import app
from pruebas.apoyo import Cliente, borrar_usuarios_de_prueba, existe_columna_hora


class PruebaConfiguracion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not existe_columna_hora():
            raise unittest.SkipTest("Falta la columna hora_recordatorio: corre database/migracion_recordatorios.sql")
        cls.ana = Cliente()
        cls.beto = Cliente()

    @classmethod
    def tearDownClass(cls):
        borrar_usuarios_de_prueba()

    def guardar(self, cliente, cuerpo):
        return cliente.enviar("PUT", "/api/configuracion", json=cuerpo)

    def test_hora_por_defecto(self):
        nuevo = Cliente()
        self.assertEqual(nuevo.get("/api/configuracion").get_json(), {"hora_recordatorio": "08:00"})

    def test_hora_valida(self):
        respuesta = self.guardar(self.ana, {"hora_recordatorio": "07:30"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.ana.get("/api/configuracion").get_json()["hora_recordatorio"], "07:30")

    def test_horas_invalidas(self):
        for hora in ("25:00", "8:0", "texto", "08:00\n", "24:00", "", 800, None):
            with self.subTest(hora=hora):
                respuesta = self.guardar(self.ana, {"hora_recordatorio": hora})
                self.assertEqual(respuesta.status_code, 400)

    def test_json_que_no_es_objeto(self):
        for cuerpo in (["08:00"], "08:00", 8):
            with self.subTest(cuerpo=cuerpo):
                self.assertEqual(self.guardar(self.ana, cuerpo).status_code, 400)

    def test_sin_sesion(self):
        anonimo = app.test_client()
        self.assertEqual(anonimo.get("/api/configuracion").status_code, 401)
        respuesta = anonimo.put("/api/configuracion", json={"hora_recordatorio": "09:00"})
        self.assertIn(respuesta.status_code, (401, 403))

    def test_sin_token_csrf(self):
        respuesta = self.ana.http.put("/api/configuracion", json={"hora_recordatorio": "09:00"})
        self.assertEqual(respuesta.status_code, 403)

    def test_un_usuario_no_toca_la_hora_de_otro(self):
        self.assertEqual(self.guardar(self.ana, {"hora_recordatorio": "06:15"}).status_code, 200)
        self.assertEqual(self.guardar(self.beto, {"hora_recordatorio": "21:45"}).status_code, 200)
        # Aunque Beto mande un id ajeno, solo cambia su propia hora
        self.guardar(self.beto, {"hora_recordatorio": "05:00", "id_usuario": 1, "id": 1})
        self.assertEqual(self.ana.get("/api/configuracion").get_json()["hora_recordatorio"], "06:15")
        self.assertEqual(self.beto.get("/api/configuracion").get_json()["hora_recordatorio"], "05:00")


if __name__ == "__main__":
    unittest.main()
