from flask import request


def leer_json():
    # Devuelve el cuerpo JSON como diccionario; si no es un objeto JSON devuelve uno vacío
    datos = request.get_json(silent=True)
    return datos if isinstance(datos, dict) else {}
