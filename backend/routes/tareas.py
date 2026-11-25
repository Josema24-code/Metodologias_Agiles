import re
from datetime import date
from flask import Blueprint, jsonify, request, session
from db import ejecutar
from routes.auth import login_requerido

tareas = Blueprint("tareas", __name__)
PATRON_MES = re.compile(r"^20\d{2}-(0[1-9]|1[0-2])$")
PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CAMPOS = (
    "id, titulo, descripcion, to_char(fecha_vencimiento, 'YYYY-MM-DD') AS fecha_vencimiento, "
    "prioridad, completada"
)


@tareas.route("/api/tareas", methods=["GET"])
@login_requerido
def listar_tareas():
    # Devuelve las tareas del usuario en el mes pedido (formato AAAA-MM)
    mes = request.args.get("mes", "")
    if not PATRON_MES.match(mes):
        return jsonify(error="El mes debe tener el formato AAAA-MM"), 400
    inicio = date(int(mes[:4]), int(mes[5:7]), 1)
    lista = ejecutar(
        "SELECT " + CAMPOS + " FROM tareas WHERE id_usuario = %s "
        "AND fecha_vencimiento >= %s AND fecha_vencimiento < %s + INTERVAL '1 month' "
        "ORDER BY fecha_vencimiento, id",
        (session["id_usuario"], inicio, inicio),
        "todos",
    )
    return jsonify(lista)


@tareas.route("/api/tareas", methods=["POST"])
@login_requerido
def crear_tarea():
    # Crea una tarea para el usuario de la sesión, validando todos los datos
    datos = request.get_json(silent=True) or {}
    titulo = str(datos.get("titulo", "")).strip()
    descripcion = str(datos.get("descripcion", "")).strip()
    if not 1 <= len(titulo) <= 100:
        return jsonify(error="El título debe tener entre 1 y 100 caracteres"), 400
    if len(descripcion) > 500:
        return jsonify(error="La descripción no puede pasar de 500 caracteres"), 400
    texto_fecha = str(datos.get("fecha_vencimiento", ""))
    try:
        if not PATRON_FECHA.match(texto_fecha):
            raise ValueError
        fecha = date.fromisoformat(texto_fecha)
    except ValueError:
        return jsonify(error="La fecha debe tener el formato AAAA-MM-DD"), 400
    tarea = ejecutar(
        "INSERT INTO tareas (titulo, descripcion, fecha_vencimiento, id_usuario) "
        "VALUES (%s, %s, %s, %s) RETURNING " + CAMPOS,
        (titulo, descripcion, fecha, session["id_usuario"]),
        "uno",
    )
    return jsonify(tarea), 201