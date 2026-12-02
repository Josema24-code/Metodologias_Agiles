import re
from datetime import date
from flask import Blueprint, jsonify, request, session
from db import ejecutar
from routes.adjuntos import borrar_archivos
from routes.auth import login_requerido
from utilidades import leer_json

tareas = Blueprint("tareas", __name__)
PATRON_MES = re.compile(r"^20\d{2}-(0[1-9]|1[0-2])$")
PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PRIORIDADES = ("alta", "media", "baja")
ID_MAXIMO = 2147483647
MAX_RESULTADOS = 50
RUTA_TAREA = "/api/tareas/<int(min=1, max=2147483647):id_tarea>"
SELECCION = (
    "SELECT t.id, t.titulo, t.descripcion, to_char(t.fecha_vencimiento, 'YYYY-MM-DD') AS fecha_vencimiento, "
    "t.prioridad, t.completada, t.id_materia, m.nombre AS materia "
    "FROM tareas t LEFT JOIN materias m ON m.id = t.id_materia "
)


def obtener_tarea(id_tarea):
    # Busca una tarea por id, solo si es del usuario de la sesión
    return ejecutar(
        SELECCION + "WHERE t.id = %s AND t.id_usuario = %s",
        (id_tarea, session["id_usuario"]),
        "uno",
    )


def validar_tarea(datos):
    titulo = str(datos.get("titulo", "")).strip()
    descripcion = str(datos.get("descripcion", "")).strip()
    prioridad = str(datos.get("prioridad", "media"))
    texto_fecha = str(datos.get("fecha_vencimiento", ""))
    id_materia = datos.get("id_materia")
    if not 1 <= len(titulo) <= 100:
        return None, "El título debe tener entre 1 y 100 caracteres"
    if len(descripcion) > 500:
        return None, "La descripción no puede pasar de 500 caracteres"
    if prioridad not in PRIORIDADES:
        return None, "La prioridad debe ser alta, media o baja"
    try:
        if not PATRON_FECHA.match(texto_fecha):
            raise ValueError
        fecha = date.fromisoformat(texto_fecha)
    except ValueError:
        return None, "La fecha debe tener el formato AAAA-MM-DD"
    if id_materia is not None:
        if isinstance(id_materia, bool) or not isinstance(id_materia, int) or not 0 < id_materia <= ID_MAXIMO:
            return None, "La materia no es válida"
        materia = ejecutar(
            "SELECT id FROM materias WHERE id = %s AND id_usuario = %s",
            (id_materia, session["id_usuario"]),
            "uno",
        )
        if materia is None:
            return None, "La materia no existe"
    limpios = {
        "titulo": titulo,
        "descripcion": descripcion,
        "fecha": fecha,
        "prioridad": prioridad,
        "id_materia": id_materia,
    }
    return limpios, None


@tareas.route("/api/tareas", methods=["GET"])
@login_requerido
def listar_tareas():
    mes = request.args.get("mes", "")
    if not PATRON_MES.match(mes):
        return jsonify(error="El mes debe tener el formato AAAA-MM"), 400
    inicio = date(int(mes[:4]), int(mes[5:7]), 1)
    lista = ejecutar(
        SELECCION + "WHERE t.id_usuario = %s "
        "AND t.fecha_vencimiento >= %s AND t.fecha_vencimiento < %s + INTERVAL '1 month' "
        "ORDER BY t.fecha_vencimiento, t.completada, t.id",
        (session["id_usuario"], inicio, inicio),
        "todos",
    )
    return jsonify(lista)


@tareas.route("/api/tareas/buscar", methods=["GET"])
@login_requerido
def buscar_tareas():
    # Busca en título, descripción y materia de las tareas del usuario, sin importar mayúsculas
    texto = " ".join(request.args.get("q", "").split())
    if not 2 <= len(texto) <= 100:
        return jsonify(error="Escribe entre 2 y 100 caracteres para buscar"), 400
    # Los comodines % y _ se buscan como texto normal
    patron = "%" + texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    lista = ejecutar(
        SELECCION + "WHERE t.id_usuario = %s "
        "AND (t.titulo ILIKE %s OR t.descripcion ILIKE %s OR m.nombre ILIKE %s) "
        "ORDER BY t.completada, t.fecha_vencimiento, t.id LIMIT %s",
        (session["id_usuario"], patron, patron, patron, MAX_RESULTADOS),
        "todos",
    )
    return jsonify(lista)


@tareas.route("/api/tareas", methods=["POST"])
@login_requerido
def crear_tarea():
    limpios, error = validar_tarea(leer_json())
    if error:
        return jsonify(error=error), 400
    nueva = ejecutar(
        "INSERT INTO tareas (titulo, descripcion, fecha_vencimiento, prioridad, id_materia, id_usuario) "
        "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
        (limpios["titulo"], limpios["descripcion"], limpios["fecha"], limpios["prioridad"],
         limpios["id_materia"], session["id_usuario"]),
        "uno",
    )
    return jsonify(obtener_tarea(nueva["id"])), 201


@tareas.route(RUTA_TAREA, methods=["PUT"])
@login_requerido
def editar_tarea(id_tarea):
    limpios, error = validar_tarea(leer_json())
    if error:
        return jsonify(error=error), 400
    editada = ejecutar(
        "UPDATE tareas SET titulo = %s, descripcion = %s, fecha_vencimiento = %s, prioridad = %s, "
        "id_materia = %s WHERE id = %s AND id_usuario = %s RETURNING id",
        (limpios["titulo"], limpios["descripcion"], limpios["fecha"], limpios["prioridad"],
         limpios["id_materia"], id_tarea, session["id_usuario"]),
        "uno",
    )
    if editada is None:
        return jsonify(error="La tarea no existe"), 404
    return jsonify(obtener_tarea(id_tarea))


@tareas.route(RUTA_TAREA + "/completar", methods=["PATCH"])
@login_requerido
def completar_tarea(id_tarea):
    completada = leer_json().get("completada")
    if not isinstance(completada, bool):
        return jsonify(error="El campo completada debe ser true o false"), 400
    editada = ejecutar(
        "UPDATE tareas SET completada = %s WHERE id = %s AND id_usuario = %s RETURNING id",
        (completada, id_tarea, session["id_usuario"]),
        "uno",
    )
    if editada is None:
        return jsonify(error="La tarea no existe"), 404
    return jsonify(obtener_tarea(id_tarea))


@tareas.route(RUTA_TAREA, methods=["DELETE"])
@login_requerido
def eliminar_tarea(id_tarea):
    # Los adjuntos se borran en cascada en la BD; aquí se borran también sus archivos
    archivos = ejecutar(
        "SELECT a.ruta FROM adjuntos a JOIN tareas t ON t.id = a.id_tarea WHERE t.id = %s AND t.id_usuario = %s",
        (id_tarea, session["id_usuario"]),
        "todos",
    )
    eliminada = ejecutar(
        "DELETE FROM tareas WHERE id = %s AND id_usuario = %s RETURNING id",
        (id_tarea, session["id_usuario"]),
        "uno",
    )
    if eliminada is None:
        return jsonify(error="La tarea no existe"), 404
    borrar_archivos([archivo["ruta"] for archivo in archivos])
    return jsonify(mensaje="Tarea eliminada")