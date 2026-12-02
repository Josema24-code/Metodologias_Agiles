"""Envía (o simula) el correo diario de recordatorios.

Uso desde la carpeta backend:
  venv/bin/python enviar_recordatorios.py                  simula para todos los usuarios
  venv/bin/python enviar_recordatorios.py --solo a@b.com   solo ese usuario
  venv/bin/python enviar_recordatorios.py --hoy 2026-12-24 calcula como si hoy fuera esa fecha
  venv/bin/python enviar_recordatorios.py --respetar-hora  omite usuarios cuya hora de aviso no ha llegado
  venv/bin/python enviar_recordatorios.py --enviar         envía de verdad (requiere SMTP_* en .env)
"""
import argparse
import os
import smtplib
import sys
from datetime import date, datetime
from email.message import EmailMessage
from db import ejecutar
from routes.recordatorios import tareas_pendientes

VARIABLES_SMTP = ("SMTP_HOST", "SMTP_USUARIO", "SMTP_CONTRASENA", "SMTP_REMITENTE")


def leer_argumentos():
    analizador = argparse.ArgumentParser(description="Correo diario de recordatorios de tareas")
    analizador.add_argument("--enviar", action="store_true", help="envía los correos (por defecto solo simula)")
    analizador.add_argument("--solo", metavar="CORREO", help="procesa solo al usuario con ese correo")
    analizador.add_argument("--hoy", metavar="AAAA-MM-DD", type=date.fromisoformat,
                            help="fecha a usar como hoy (para pruebas)")
    analizador.add_argument("--respetar-hora", action="store_true",
                            help="omite usuarios cuya hora_recordatorio aún no llega")
    return analizador.parse_args()


def describir_dias(dias):
    # Texto corto según los días que faltan
    if dias == 0:
        return "vence hoy"
    if dias == 1:
        return "vence mañana"
    if dias > 1:
        return "vence en " + str(dias) + " días"
    if dias == -1:
        return "venció ayer"
    return "venció hace " + str(-dias) + " días"


def armar_correo(usuario, tareas):
    # Arma el mensaje con las tareas que deben avisarse hoy
    mensaje = EmailMessage()
    mensaje["Subject"] = "Recordatorios de tareas (" + str(len(tareas)) + ")"
    mensaje["To"] = usuario["correo"]
    mensaje["From"] = os.environ.get("SMTP_REMITENTE", "recordatorios@localhost")
    lineas = ["Hola " + usuario["nombre"] + ", estas tareas necesitan tu atención:", ""]
    for tarea in tareas:
        materia = " [" + tarea["materia"] + "]" if tarea["materia"] else ""
        lineas.append("- " + tarea["titulo"] + materia + " (prioridad " + tarea["prioridad"] + ", "
                      + describir_dias(tarea["dias_restantes"]) + ", " + tarea["fecha_vencimiento"] + ")")
    mensaje.set_content("\n".join(lineas) + "\n")
    return mensaje


def conectar_smtp():
    # Abre la conexión SMTP con los datos del .env
    faltan = [nombre for nombre in VARIABLES_SMTP if not os.environ.get(nombre)]
    if faltan:
        sys.exit("Para --enviar agrega al .env: " + ", ".join(faltan) + " (y opcional SMTP_PUERTO, 587 por defecto)")
    servidor = smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PUERTO", "587")), timeout=15)
    servidor.starttls()
    servidor.login(os.environ["SMTP_USUARIO"], os.environ["SMTP_CONTRASENA"])
    return servidor


def main():
    argumentos = leer_argumentos()
    hoy = argumentos.hoy or date.today()
    hora_actual = datetime.now().strftime("%H:%M")
    sql = "SELECT id, nombre, correo, to_char(hora_recordatorio, 'HH24:MI') AS hora FROM usuarios"
    parametros = ()
    if argumentos.solo:
        sql += " WHERE correo = %s"
        parametros = (argumentos.solo.strip().lower(),)
    usuarios = ejecutar(sql + " ORDER BY id", parametros, "todos")
    if argumentos.solo and not usuarios:
        sys.exit("No existe un usuario con el correo " + argumentos.solo)

    servidor = conectar_smtp() if argumentos.enviar else None
    enviados = 0
    try:
        for usuario in usuarios:
            if argumentos.respetar_hora and hora_actual < usuario["hora"]:
                print("Omitido " + usuario["correo"] + ": su hora de aviso es " + usuario["hora"])
                continue
            # avisar_hoy sale de debe_avisar, la misma regla que usa /api/recordatorios
            tareas = [t for t in tareas_pendientes(usuario["id"], hoy) if t["avisar_hoy"]]
            if not tareas:
                continue
            correo = armar_correo(usuario, tareas)
            if servidor:
                servidor.send_message(correo)
                print("Enviado a " + usuario["correo"] + " (" + str(len(tareas)) + " tareas)")
            else:
                print("[SIMULACIÓN] " + str(correo))
            enviados += 1
    finally:
        if servidor:
            servidor.quit()
    modo = "enviados" if servidor else "simulados"
    print(str(enviados) + " correos " + modo + " con fecha " + hoy.isoformat())


if __name__ == "__main__":
    main()
