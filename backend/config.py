import os
from dotenv import load_dotenv

load_dotenv()
# Clave para firmar la sesión (se lee del archivo .env, nunca va en el código)
SECRET_KEY = os.environ["SECRET_KEY"]
# Datos de conexión a PostgreSQL
CONFIG_BD = {
    "host": os.environ.get("BD_HOST", "localhost"),
    "port": os.environ.get("BD_PUERTO", "5432"),
    "dbname": os.environ.get("BD_NOMBRE", "calendario"),
    "user": os.environ.get("BD_USUARIO", "usuario_app"),
    "password": os.environ["BD_CONTRASENA"],
    "connect_timeout": 5,
}