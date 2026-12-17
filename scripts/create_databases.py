"""Crea las 11 tablas de BarrioCircular en MySQL, PostgreSQL y MariaDB.

Uso:
    python scripts/create_databases.py            # crea lo que falte
    python scripts/create_databases.py --reset    # BORRA las tablas y las recrea
"""
from sqlalchemy import (Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey,
                        Integer, MetaData, Numeric, String, Table, Text, create_engine,
                        false, inspect, text, true)

from config import URLS, argumentos

metadata = MetaData()


def pk(nombre):
    return Column(nombre, Integer, primary_key=True, autoincrement=True)


def fk(nombre, destino, **kw):
    return Column(nombre, Integer, ForeignKey(destino), nullable=False, **kw)


def col(nombre, tipo, nulo=False, **kw):
    return Column(nombre, tipo, nullable=nulo, **kw)


def tabla(nombre, *columnas):
    return Table(nombre, metadata, *columnas, mysql_engine="InnoDB", mariadb_engine="InnoDB")


tabla("barrios", pk("id_barrio"),
      col("nombre", String(100), unique=True), col("codigo_postal", String(10)),
      col("poblacion_estimada", Integer), col("superficie_km2", Numeric(6, 2), True),
      col("indice_vulnerabilidad", Numeric(4, 2), True))

tabla("puntos_recogida", pk("id_punto"), fk("id_barrio", "barrios.id_barrio"),
      col("nombre_punto", String(120)), col("tipo_punto", String(40)),
      col("direccion", String(200)), col("latitud", Numeric(9, 6), True),
      col("longitud", Numeric(9, 6), True), col("capacidad_maxima", Integer),
      col("activo", Boolean, True, server_default=true()))

tabla("usuarios", pk("id_usuario"), fk("id_barrio", "barrios.id_barrio"),
      col("nombre_completo", String(120)), col("email", String(150), unique=True),
      col("telefono", String(25), True), col("rol", String(30)), col("fecha_registro", Date),
      col("puntos_verdes", Integer, True, server_default=text("0")),
      col("verificado", Boolean, True, server_default=false()))

tabla("categorias", pk("id_categoria"),
      col("nombre_categoria", String(80), unique=True), col("descripcion", String(255), True),
      col("factor_co2_kg", Numeric(6, 2)),
      col("es_perecedero", Boolean, True, server_default=false()))

tabla("articulos", pk("id_articulo"), fk("id_donante", "usuarios.id_usuario"),
      fk("id_categoria", "categorias.id_categoria"), fk("id_punto", "puntos_recogida.id_punto"),
      col("codigo_lote", String(40), unique=True), col("titulo", String(150)),
      col("descripcion", Text, True), col("peso_kg", Numeric(6, 2)),
      col("valor_estimado_eur", Numeric(8, 2)), col("estado_conservacion", String(30)),
      col("estado_publicacion", String(30)), col("fecha_publicacion", DateTime),
      col("fecha_limite", DateTime))

tabla("reservas", pk("id_reserva"), fk("id_articulo", "articulos.id_articulo"),
      fk("id_receptor", "usuarios.id_usuario"), col("fecha_reserva", DateTime),
      col("estado_reserva", String(30)), col("tiempo_respuesta_min", Integer, True))

tabla("transacciones_intercambio", pk("id_transaccion"),
      fk("id_reserva", "reservas.id_reserva", unique=True), col("fecha_entrega", DateTime),
      col("codigo_verificacion", String(20)), col("ahorro_economico_eur", Numeric(8, 2)),
      col("co2_evitado_kg", Numeric(8, 2)),
      col("incidencia_reportada", Boolean, True, server_default=false()))

tabla("desplazamientos_sostenibles", pk("id_desplazamiento"),
      fk("id_transaccion", "transacciones_intercambio.id_transaccion"),
      fk("id_usuario", "usuarios.id_usuario"), col("modo_transporte", String(40)),
      col("distancia_km", Numeric(6, 2)), col("duracion_min", Integer),
      col("co2_ahorrado_transporte_kg", Numeric(6, 2)))

tabla("valoraciones", pk("id_valoracion"),
      fk("id_transaccion", "transacciones_intercambio.id_transaccion"),
      fk("id_evaluador", "usuarios.id_usuario"), col("puntuacion", Integer),
      col("comentario", Text, True), col("fecha_valoracion", DateTime),
      CheckConstraint("puntuacion BETWEEN 1 AND 5", name="ck_puntuacion"))

tabla("metricas_impacto", pk("id_metrica"), fk("id_barrio", "barrios.id_barrio"),
      fk("id_categoria", "categorias.id_categoria"), col("fecha_registro", Date),
      col("total_intercambios", Integer), col("kg_reutilizados", Numeric(8, 2)),
      col("co2_total_evitado_kg", Numeric(8, 2)), col("ahorro_total_eur", Numeric(10, 2)))

tabla("eventos_sensores_app", pk("id_evento"), fk("id_usuario", "usuarios.id_usuario"),
      fk("id_punto", "puntos_recogida.id_punto"), col("tipo_evento", String(50)),
      col("dispositivo", String(40)), col("latencia_ms", Integer), col("fecha_evento", DateTime))


def main():
    p = argumentos("Crear tablas")
    p.add_argument("--reset", action="store_true", help="Borra las tablas antes de crearlas")
    args = p.parse_args()
    for motor in args.motor:
        engine = create_engine(URLS[motor])
        if args.reset:
            metadata.drop_all(engine)
        metadata.create_all(engine)
        print(f"[{motor}] tablas disponibles: {len(inspect(engine).get_table_names())}")


if __name__ == "__main__":
    main()
