import hmac
import os
from datetime import timedelta
from flask import Flask, jsonify, request, session
from config import SECRET_KEY
from routes.auth import auth
from routes.tareas import tareas
from routes.materias import materias
from routes.recordatorios import recordatorios
from routes.adjuntos import adjuntos

app = Flask(__name__, static_folder="../frontend", static_url_path="")
app.config.update(
    SECRET_KEY=SECRET_KEY,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("PRODUCCION") == "1",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    MAX_CONTENT_LENGTH=5 * 1024 * 1024,
)
app.register_blueprint(auth)
app.register_blueprint(tareas)
app.register_blueprint(materias)
app.register_blueprint(recordatorios)
app.register_blueprint(adjuntos)
RUTAS_SIN_CSRF = ("/api/login", "/api/registro")


@app.before_request
def verificar_csrf():
    # Toda petición que modifica datos debe traer el token CSRF de la sesión
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.path not in RUTAS_SIN_CSRF:
        esperado = session.get("csrf", "")
        recibido = request.headers.get("X-CSRF-Token", "")
        if not esperado or not hmac.compare_digest(esperado.encode(), recibido.encode()):
            return jsonify(error="Token de seguridad inválido"), 403


@app.after_request
def agregar_cabeceras(respuesta):
    # Cabeceras contra XSS, clickjacking y para que no se guarden datos privados en caché
    respuesta.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["X-Frame-Options"] = "DENY"
    respuesta.headers["Referrer-Policy"] = "no-referrer"
    if request.path.startswith("/api/"):
        respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


@app.errorhandler(413)
def archivo_grande(error):
    return jsonify(error="El archivo pesa más de 5 MB"), 413


@app.errorhandler(500)
def error_interno(error):
    # No se muestran detalles del error al usuario
    return jsonify(error="Error interno del servidor"), 500


@app.route("/")
def inicio():
    return app.send_static_file("login.html")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)