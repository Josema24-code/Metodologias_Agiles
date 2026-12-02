import re
from flask import request

# Hora en formato HH:MM de 24 horas, por ejemplo 08:00 o 23:59
PATRON_HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
# Días antes del vencimiento en que empiezan los avisos diarios
DIAS_AVISO = {"alta": 7, "media": 3}
# Pasados estos días de vencida, alta y media dejan de avisar
DIAS_MAXIMOS_VENCIDA = 30


def leer_json():
    # Devuelve el cuerpo JSON como diccionario; si no es un objeto JSON devuelve uno vacío
    datos = request.get_json(silent=True)
    return datos if isinstance(datos, dict) else {}


def debe_avisar(prioridad, dias_restantes):
    # Regla única de recordatorios para tareas NO completadas
    # dias_restantes = fecha_vencimiento - hoy (negativo si ya venció)
    if prioridad in DIAS_AVISO:
        return -DIAS_MAXIMOS_VENCIDA <= dias_restantes <= DIAS_AVISO[prioridad]
    if prioridad == "baja":
        # Un día antes, el día de vencimiento y un solo aviso de vencida
        return dias_restantes in (1, 0, -1)
    return False
