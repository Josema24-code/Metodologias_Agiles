import unittest
from utilidades import debe_avisar

# (prioridad, dias_restantes, se_espera_aviso)
CASOS = [
    ("alta", 10, False),
    ("alta", 7, True),
    ("alta", 0, True),
    ("alta", -3, True),
    ("alta", -30, True),
    ("alta", -31, False),
    ("media", 4, False),
    ("media", 3, True),
    ("media", 0, True),
    ("media", -5, True),
    ("media", -31, False),
    ("baja", 2, False),
    ("baja", 1, True),
    ("baja", 0, True),
    ("baja", -1, True),
    ("baja", -2, False),
    ("otra", 0, False),
]


class PruebaDebeAvisar(unittest.TestCase):
    def test_tabla_de_casos(self):
        for prioridad, dias, esperado in CASOS:
            with self.subTest(prioridad=prioridad, dias=dias):
                self.assertEqual(debe_avisar(prioridad, dias), esperado)


if __name__ == "__main__":
    unittest.main()
