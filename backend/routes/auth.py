import re
import secrets
import time
from functools import wraps
from flask import Blueprint, jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash
from db import ejecutar
from utilidades import leer_json

auth = Blueprint("auth", __name__)
PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_INTENTOS = 5
BLOQUEO_SEGUNDOS = 300
intentos_fallidos = {}


def login_requerido(funcion):
    # Decorador: solo deja pasar a usuarios con sesión iniciada
    @wraps(funcion)
    def envoltura(*args, **kwargs):
        if "id_usuario" not in session:
            return jsonify(error="Inicia sesión para continuar"), 401
        return funcion(*args, **kwargs)
    return envoltura


def esta_bloqueado(correo):
    # Bloquea el correo unos minutos si falló la contraseña muchas veces
    fallos, ultima_hora = intentos_fallidos.get(correo, (0, 0))
    if fallos < MAX_INTENTOS:
        return False
    if time.time() - ultima_hora < BLOQUEO_SEGUNDOS:
        return True
    intentos_fallidos.pop(correo, None)
    return False


def registrar_fallo(correo):
    # Suma un intento fallido al correo
    fallos, _ = intentos_fallidos.get(correo, (0, 0))
    intentos_fallidos[correo] = (fallos + 1, time.time())


@auth.route("/api/registro", methods=["POST"])
def registro():
    # Crea un usuario nuevo; la contraseña se guarda con hash, nunca en texto plano
    datos = leer_json()
    nombre = str(datos.get("nombre", "")).strip()
    correo = str(datos.get("correo", "")).strip().lower()
    contrasena = str(datos.get("contrasena", ""))
    if not 2 <= len(nombre) <= 80:
        return jsonify(error="El nombre debe tener entre 2 y 80 caracteres"), 400
    if len(correo) > 120 or not PATRON_CORREO.match(correo):
        return jsonify(error="El correo no es válido"), 400
    if not 8 <= len(contrasena) <= 128:
        return jsonify(error="La contraseña debe tener entre 8 y 128 caracteres"), 400
    usuario = ejecutar(
        "INSERT INTO usuarios (nombre, correo, contrasena_hash) VALUES (%s, %s, %s) "
        "ON CONFLICT (correo) DO NOTHING RETURNING id",
        (nombre, correo, generate_password_hash(contrasena, method="pbkdf2:sha256")),
        "uno",
    )
    if usuario is None:
        return jsonify(error="Ese correo ya está registrado"), 409
    return jsonify(mensaje="Cuenta creada"), 201


@auth.route("/api/login", methods=["POST"])
def login():
    # Valida correo y contraseña; si son correctos abre la sesión
    datos = leer_json()
    correo = str(datos.get("correo", "")).strip().lower()
    contrasena = str(datos.get("contrasena", ""))
    if esta_bloqueado(correo):
        return jsonify(error="Demasiados intentos, espera unos minutos"), 429
    usuario = ejecutar(
        "SELECT id, nombre, contrasena_hash FROM usuarios WHERE correo = %s", (correo,), "uno"
    )
    if usuario is None or not check_password_hash(usuario["contrasena_hash"], contrasena):
        registrar_fallo(correo)
        return jsonify(error="Correo o contraseña incorrectos"), 401
    intentos_fallidos.pop(correo, None)
    session.clear()
    session.permanent = True
    session["id_usuario"] = usuario["id"]
    session["csrf"] = secrets.token_hex(32)
    return jsonify(nombre=usuario["nombre"])


@auth.route("/api/sesion", methods=["GET"])
@login_requerido
def sesion():
    # Devuelve el nombre y el token CSRF del usuario con sesión activa
    usuario = ejecutar("SELECT nombre FROM usuarios WHERE id = %s", (session["id_usuario"],), "uno")
    if usuario is None:
        session.clear()
        return jsonify(error="Inicia sesión para continuar"), 401
    return jsonify(nombre=usuario["nombre"], csrf=session["csrf"])


@auth.route("/api/logout", methods=["POST"])
@login_requerido
def logout():
    # Cierra la sesión
    session.clear()
    return jsonify(mensaje="Sesión cerrada")