import os
import uuid
from flask import Blueprint, jsonify, request, send_from_directory, session
from db import ejecutar
from routes.auth import login_requerido

adjuntos = Blueprint("adjuntos", __name__)
CARPETA_SUBIDAS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")
MAX_ADJUNTOS_POR_TAREA = 10
RUTA_TAREA = "/api/tareas/<int(min=1, max=2147483647):id_tarea>/adjuntos"
RUTA_ADJUNTO = "/api/adjuntos/<int(min=1, max=2147483647):id_adjunto>"
# Extensiones permitidas y los primeros bytes que debe tener cada imagen o PDF
FIRMAS = {
    "png": (b"\x89PNG\r\n\x1a\n",),
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
    "gif": (b"GIF87a", b"GIF89a"),
    "webp": (b"RIFF",),
    "pdf": (b"%PDF-",),
}
EXTENSIONES_SIN_FIRMA = ("txt", "doc", "docx", "xls", "xlsx", "ppt", "pptx")
IMAGENES = ("png", "jpg", "jpeg", "gif", "webp")


def extension_de(nombre):
    return nombre.rsplit(".", 1)[-1].lower() if "." in nombre else ""


def contenido_valido(extension, inicio):
    # Revisa que el archivo realmente sea del tipo que dice su extensión
    if extension in EXTENSIONES_SIN_FIRMA:
        return True
    if extension not in FIRMAS:
        return False
    if extension == "webp" and inicio[8:12] != b"WEBP":
        return False
    return inicio.startswith(FIRMAS[extension])


def tarea_del_usuario(id_tarea):
    return ejecutar(
        "SELECT id FROM tareas WHERE id = %s AND id_usuario = %s", (id_tarea, session["id_usuario"]), "uno"
    )


def adjunto_del_usuario(id_adjunto):
    # Solo encuentra el adjunto si su tarea es del usuario de la sesión
    return ejecutar(
        "SELECT a.id, a.nombre_archivo, a.ruta FROM adjuntos a JOIN tareas t ON t.id = a.id_tarea "
        "WHERE a.id = %s AND t.id_usuario = %s",
        (id_adjunto, session["id_usuario"]),
        "uno",
    )


def borrar_archivos(rutas):
    # Borra del disco los archivos guardados; ignora los que ya no existen
    for ruta in rutas:
        try:
            os.remove(os.path.join(CARPETA_SUBIDAS, os.path.basename(ruta)))
        except FileNotFoundError:
            pass


def describir(adjunto):
    return {
        "id": adjunto["id"],
        "nombre_archivo": adjunto["nombre_archivo"],
        "es_imagen": extension_de(adjunto["ruta"]) in IMAGENES,
    }


@adjuntos.route(RUTA_TAREA, methods=["GET"])
@login_requerido
def listar_adjuntos(id_tarea):
    if tarea_del_usuario(id_tarea) is None:
        return jsonify(error="La tarea no existe"), 404
    lista = ejecutar(
        "SELECT id, nombre_archivo, ruta FROM adjuntos WHERE id_tarea = %s ORDER BY id", (id_tarea,), "todos"
    )
    return jsonify([describir(adjunto) for adjunto in lista])


@adjuntos.route(RUTA_TAREA, methods=["POST"])
@login_requerido
def subir_adjunto(id_tarea):
    # Guarda el archivo con un nombre aleatorio; el nombre original solo se usa para mostrarlo
    if tarea_del_usuario(id_tarea) is None:
        return jsonify(error="La tarea no existe"), 404
    archivo = request.files.get("archivo")
    if archivo is None or not archivo.filename:
        return jsonify(error="Selecciona un archivo"), 400
    nombre = os.path.basename(archivo.filename.replace("\\", "/")).strip()[:255]
    extension = extension_de(nombre)
    if not contenido_valido(extension, archivo.stream.read(16)):
        return jsonify(error="Tipo de archivo no permitido. Usa imágenes, PDF, Word, Excel, PowerPoint o texto"), 400
    archivo.stream.seek(0)
    total = ejecutar("SELECT count(*) AS total FROM adjuntos WHERE id_tarea = %s", (id_tarea,), "uno")
    if total["total"] >= MAX_ADJUNTOS_POR_TAREA:
        return jsonify(error="Una tarea puede tener máximo " + str(MAX_ADJUNTOS_POR_TAREA) + " adjuntos"), 400
    ruta = uuid.uuid4().hex + "." + extension
    os.makedirs(CARPETA_SUBIDAS, exist_ok=True)
    archivo.save(os.path.join(CARPETA_SUBIDAS, ruta))
    try:
        nuevo = ejecutar(
            "INSERT INTO adjuntos (id_tarea, nombre_archivo, ruta) VALUES (%s, %s, %s) RETURNING id, nombre_archivo, ruta",
            (id_tarea, nombre, ruta),
            "uno",
        )
    except Exception:
        borrar_archivos([ruta])
        raise
    return jsonify(describir(nuevo)), 201


@adjuntos.route(RUTA_ADJUNTO, methods=["GET"])
@login_requerido
def ver_adjunto(id_adjunto):
    # Las imágenes se muestran en la página; lo demás siempre se descarga
    adjunto = adjunto_del_usuario(id_adjunto)
    if adjunto is None:
        return jsonify(error="El adjunto no existe"), 404
    es_imagen = extension_de(adjunto["ruta"]) in IMAGENES
    respuesta = send_from_directory(
        CARPETA_SUBIDAS,
        os.path.basename(adjunto["ruta"]),
        download_name=adjunto["nombre_archivo"],
        as_attachment=not es_imagen or request.args.get("descargar") == "1",
    )
    respuesta.headers["Cache-Control"] = "private, no-store"
    return respuesta


@adjuntos.route(RUTA_ADJUNTO, methods=["DELETE"])
@login_requerido
def eliminar_adjunto(id_adjunto):
    adjunto = adjunto_del_usuario(id_adjunto)
    if adjunto is None:
        return jsonify(error="El adjunto no existe"), 404
    ejecutar("DELETE FROM adjuntos WHERE id = %s", (id_adjunto,))
    borrar_archivos([adjunto["ruta"]])
    return jsonify(mensaje="Adjunto eliminado")
