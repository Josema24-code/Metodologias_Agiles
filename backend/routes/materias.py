from flask import Blueprint, jsonify, session
from db import ejecutar
from routes.auth import login_requerido
from utilidades import leer_json

materias = Blueprint("materias", __name__)


@materias.route("/api/materias", methods=["GET"])
@login_requerido
def listar_materias():
    # Devuelve las materias del usuario ordenadas por nombre
    lista = ejecutar(
        "SELECT id, nombre FROM materias WHERE id_usuario = %s ORDER BY nombre",
        (session["id_usuario"],),
        "todos",
    )
    return jsonify(lista)


@materias.route("/api/materias", methods=["POST"])
@login_requerido
def crear_materia():
    # Crea una materia para el usuario; no permite nombres repetidos
    nombre = " ".join(str(leer_json().get("nombre", "")).split())
    if not 1 <= len(nombre) <= 80:
        return jsonify(error="El nombre de la materia debe tener entre 1 y 80 caracteres"), 400
    repetida = ejecutar(
        "SELECT id FROM materias WHERE id_usuario = %s AND lower(nombre) = lower(%s)",
        (session["id_usuario"], nombre),
        "uno",
    )
    if repetida is not None:
        return jsonify(error="Esa materia ya existe"), 409
    nueva = ejecutar(
        "INSERT INTO materias (nombre, id_usuario) VALUES (%s, %s) RETURNING id, nombre",
        (nombre, session["id_usuario"]),
        "uno",
    )
    return jsonify(nueva), 201