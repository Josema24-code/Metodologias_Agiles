from datetime import date
from flask import Blueprint, jsonify, session
from db import ejecutar
from routes.auth import login_requerido
from utilidades import DIAS_AVISO, PATRON_HORA, debe_avisar, leer_json

recordatorios = Blueprint("recordatorios", __name__)


def tareas_pendientes(id_usuario, hoy):
    # Tareas sin completar que vencen dentro de la ventana de avisos o ya vencieron
    lista = ejecutar(
        "SELECT t.id, t.titulo, to_char(t.fecha_vencimiento, 'YYYY-MM-DD') AS fecha_vencimiento, "
        "t.prioridad, m.nombre AS materia, t.fecha_vencimiento - %s::date AS dias_restantes "
        "FROM tareas t LEFT JOIN materias m ON m.id = t.id_materia "
        "WHERE t.id_usuario = %s AND NOT t.completada AND t.fecha_vencimiento <= %s::date + %s "
        "ORDER BY t.fecha_vencimiento, t.id",
        (hoy, id_usuario, hoy, max(DIAS_AVISO.values())),
        "todos",
    )
    for tarea in lista:
        tarea["avisar_hoy"] = debe_avisar(tarea["prioridad"], tarea["dias_restantes"])
    return lista


@recordatorios.route("/api/recordatorios", methods=["GET"])
@login_requerido
def listar_recordatorios():
    # Lista para el diálogo; avisar_hoy indica cuáles generan notificación
    return jsonify(tareas_pendientes(session["id_usuario"], date.today()))


@recordatorios.route("/api/configuracion", methods=["GET"])
@login_requerido
def ver_configuracion():
    # Hora de aviso del usuario de la sesión
    usuario = ejecutar(
        "SELECT to_char(hora_recordatorio, 'HH24:MI') AS hora_recordatorio FROM usuarios WHERE id = %s",
        (session["id_usuario"],),
        "uno",
    )
    if usuario is None:
        return jsonify(error="Inicia sesión para continuar"), 401
    return jsonify(usuario)


@recordatorios.route("/api/configuracion", methods=["PUT"])
@login_requerido
def guardar_configuracion():
    # Cambia la hora de aviso; solo la del usuario de la sesión
    hora = leer_json().get("hora_recordatorio")
    if not isinstance(hora, str) or not PATRON_HORA.fullmatch(hora):
        return jsonify(error="La hora debe tener el formato HH:MM (00:00 a 23:59)"), 400
    usuario = ejecutar(
        "UPDATE usuarios SET hora_recordatorio = %s WHERE id = %s "
        "RETURNING to_char(hora_recordatorio, 'HH24:MI') AS hora_recordatorio",
        (hora, session["id_usuario"]),
        "uno",
    )
    if usuario is None:
        return jsonify(error="Inicia sesión para continuar"), 401
    return jsonify(usuario)
