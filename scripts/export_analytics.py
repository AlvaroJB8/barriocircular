"""Genera tres JSON distintos, cada uno consultando un motor diferente.

  json/impacto_por_barrio.json    <- MySQL       (analítica descriptiva)
  json/diagnostico_reservas.json  <- PostgreSQL  (analítica diagnóstica)
  json/movilidad_sostenible.json  <- MariaDB     (movilidad)

Uso:
    python scripts/export_analytics.py
    python scripts/export_analytics.py --motor postgres   # los tres desde un solo motor
"""
import json
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import create_engine, text

from config import URLS, argumentos

SALIDA = Path(__file__).resolve().parent.parent / "json"


def consulta(motor, sql):
    with create_engine(URLS[motor]).connect() as con:
        return [{k: float(v) if isinstance(v, Decimal) else v for k, v in f.items()}
                for f in con.execute(text(sql)).mappings()]


def impacto(motor):
    filas = consulta(motor, """
        SELECT b.nombre AS barrio, c.nombre_categoria AS categoria,
               SUM(m.total_intercambios) AS intercambios,
               SUM(m.kg_reutilizados) AS kg, SUM(m.co2_total_evitado_kg) AS co2_kg,
               SUM(m.ahorro_total_eur) AS ahorro_eur
        FROM metricas_impacto m
        JOIN barrios b ON b.id_barrio = m.id_barrio
        JOIN categorias c ON c.id_categoria = m.id_categoria
        GROUP BY b.nombre, c.nombre_categoria
        ORDER BY b.nombre, c.nombre_categoria""")
    barrios = {}
    for f in filas:
        b = barrios.setdefault(f.pop("barrio"), {"intercambios": 0, "kg": 0, "co2_kg": 0,
                                                 "ahorro_eur": 0, "categorias": []})
        f["intercambios"] = int(f["intercambios"])
        for k in ("intercambios", "kg", "co2_kg", "ahorro_eur"):
            b[k] = round(b[k] + f[k], 2)
        b["categorias"].append(f)
    return {"barrios": barrios}


def diagnostico(motor):
    filas = consulta(motor, "SELECT fecha_reserva, estado_reserva FROM reservas")
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    total, fallidas = Counter(), Counter()
    for f in filas:
        momento = f["fecha_reserva"]
        clave = (momento.weekday(), "tarde" if momento.hour >= 15 else "mañana")
        total[clave] += 1
        fallidas[clave] += f["estado_reserva"] != "Completada"
    return {"total_reservas": len(filas),
            "tasa_fallo_global_pct": round(100 * sum(fallidas.values()) / max(len(filas), 1), 1),
            "por_franja": [{"dia": dias[d], "franja": fr, "reservas": total[(d, fr)],
                            "tasa_fallo_pct": round(100 * fallidas[(d, fr)] / total[(d, fr)], 1)}
                           for d, fr in sorted(total)]}


def movilidad(motor):
    filas = consulta(motor, """
        SELECT modo_transporte AS modo, COUNT(*) AS trayectos,
               SUM(distancia_km) AS km, AVG(duracion_min) AS duracion_media_min,
               SUM(co2_ahorrado_transporte_kg) AS co2_ahorrado_kg
        FROM desplazamientos_sostenibles
        GROUP BY modo_transporte ORDER BY trayectos DESC""")
    for f in filas:
        f["duracion_media_min"] = round(f["duracion_media_min"], 1)
        f["km"] = round(f["km"], 2)
        f["co2_ahorrado_kg"] = round(f["co2_ahorrado_kg"], 2)
    return {"modos": filas}


def main():
    p = argumentos("Exportar analítica a JSON")
    p.set_defaults(motor=None)
    args = p.parse_args()
    SALIDA.mkdir(exist_ok=True)
    informes = [("impacto_por_barrio", "mysql", impacto),
                ("diagnostico_reservas", "postgres", diagnostico),
                ("movilidad_sostenible", "mariadb", movilidad)]
    for nombre, motor, funcion in informes:
        motor = args.motor[0] if args.motor else motor
        datos = {"informe": nombre, "motor_origen": motor, "generado": date.today().isoformat(),
                 "datos_sinteticos": True, **funcion(motor)}
        ruta = SALIDA / f"{nombre}.json"
        ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{ruta.name} generado desde {motor}")


if __name__ == "__main__":
    main()
