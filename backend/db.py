import psycopg2
from psycopg2.extras import RealDictCursor
from config import CONFIG_BD


def ejecutar(sql, parametros=(), resultado=None):
    # Ejecuta una consulta con parámetros (evita inyección SQL) y cierra la conexión siempre
    # resultado: "uno" devuelve una fila, "todos" devuelve una lista, None no devuelve nada
    conexion = psycopg2.connect(**CONFIG_BD)
    try:
        with conexion:
            with conexion.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(sql, parametros)
                if resultado == "uno":
                    return cursor.fetchone()
                if resultado == "todos":
                    return cursor.fetchall()
    finally:
        conexion.close()