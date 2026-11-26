from flask import request


def leer_json():
    datos = request.get_json(silent=True)
    return datos if isinstance(datos, dict) else {}