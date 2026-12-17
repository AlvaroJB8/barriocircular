"""Conexiones a los tres motores. Se pueden cambiar con variables de entorno."""
import argparse
import os

URLS = {
    "mysql": os.getenv("BC_MYSQL_URL",
        "mysql+pymysql://bc_user:bc_pass_2026@127.0.0.1:3307/barriocircular?charset=utf8mb4"),
    "postgres": os.getenv("BC_POSTGRES_URL",
        "postgresql+psycopg2://bc_user:bc_pass_2026@127.0.0.1:5433/barriocircular"),
    "mariadb": os.getenv("BC_MARIADB_URL",
        "mysql+pymysql://bc_user:bc_pass_2026@127.0.0.1:3308/barriocircular?charset=utf8mb4"),
}


def argumentos(descripcion):
    p = argparse.ArgumentParser(description=descripcion)
    p.add_argument("--motor", nargs="+", choices=list(URLS), default=list(URLS),
                   help="Motores sobre los que actuar (por defecto, los tres)")
    return p
