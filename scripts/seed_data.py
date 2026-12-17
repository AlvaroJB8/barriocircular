"""Rellena las tres bases de datos con los mismos datos sintéticos (Faker, es_ES).

Providers de Faker utilizados (13):
  1. person       -> name()                      nombres de usuarios
  2. address      -> street_address(), postcode() direcciones y códigos postales
  3. internet     -> safe_email()                correos ficticios
  4. phone_number -> phone_number()              teléfonos
  5. date_time    -> date_time_between()         fechas de la actividad
  6. geo          -> coordinate()                latitud y longitud
  7. company      -> company()                   nombres de comercios colaboradores
  8. python       -> pyint(), pyfloat()          cantidades numéricas
  9. misc         -> boolean()                   indicadores sí/no
 10. barcode      -> ean8()                      código de lote
 11. color        -> color_name()                detalle del título del artículo
 12. lorem        -> sentence(ext_word_list=...) descripciones con vocabulario propio
 13. user_agent   -> random_element + ios/android_platform_token()  trazas de la app

Uso:
    python scripts/seed_data.py      # requiere tablas creadas y vacías
"""
from collections import defaultdict
from datetime import datetime, timedelta

from faker import Faker
from sqlalchemy import create_engine, func, select

from config import URLS, argumentos
from create_databases import metadata

SEMILLA = 2026
INICIO, FIN = datetime(2025, 9, 1), datetime(2026, 11, 30)


def generar():
    """Genera todas las filas en memoria, respetando las claves foráneas."""
    fake = Faker("es_ES")
    Faker.seed(SEMILLA)
    rnd = fake.random
    d = defaultdict(list)

    def add(tabla, clave, **fila):
        fila = {clave: len(d[tabla]) + 1, **fila}
        d[tabla].append(fila)
        return fila

    def num(a, b):
        return round(fake.pyfloat(min_value=a, max_value=b), 2)

    for nombre in ["Centro", "La Estación", "El Parque", "San José", "Las Flores", "Norte"]:
        add("barrios", "id_barrio", nombre=nombre, codigo_postal=fake.postcode(),
            poblacion_estimada=fake.pyint(3000, 20000), superficie_km2=num(0.5, 4),
            indice_vulnerabilidad=num(0.1, 0.9))

    for i in range(18):
        tipo = ["Instituto", "Comercio Local", "Taquilla Smart", "Centro Cívico"][0 if i == 0 else 1 + i % 3]
        nombre = fake.company() if tipo == "Comercio Local" else f"{tipo} {i + 1}"
        add("puntos_recogida", "id_punto", id_barrio=i % 6 + 1, nombre_punto=nombre[:120],
            tipo_punto=tipo, direccion=fake.street_address()[:200],
            latitud=round(float(fake.coordinate(center=40.4168, radius=0.03)), 6),
            longitud=round(float(fake.coordinate(center=-3.7038, radius=0.03)), 6),
            capacidad_maxima=fake.pyint(10, 60), activo=fake.boolean(92))

    emails = set()
    for i in range(300):
        email = fake.safe_email()
        while email in emails:
            email = f"{i}.{fake.safe_email()}"
        emails.add(email)
        add("usuarios", "id_usuario", id_barrio=rnd.randint(1, 6), nombre_completo=fake.name(),
            email=email, telefono=fake.phone_number(),
            rol=rnd.choices(["Vecino", "Estudiante", "Docente", "Comercio"], [50, 30, 10, 10])[0],
            fecha_registro=fake.date_time_between(datetime(2025, 1, 1), INICIO).date(),
            puntos_verdes=fake.pyint(0, 500), verificado=fake.boolean(80))

    # nombre, CO2 por kg (valor ilustrativo), perecedero, objetos
    categorias = [
        ("Alimentos", 2.50, True, ["Lote de pan", "Caja de fruta", "Raciones de comedor"]),
        ("Libros de texto", 1.20, False, ["Libro de Matemáticas", "Libro de Lengua"]),
        ("Informática", 8.00, False, ["Teclado", "Monitor", "Portátil"]),
        ("Herramientas", 3.00, False, ["Taladro", "Caja de herramientas"]),
        ("Mobiliario", 1.80, False, ["Silla", "Estantería", "Mesa de estudio"]),
        ("Ropa", 6.00, False, ["Abrigo", "Uniforme deportivo"]),
    ]
    for nombre, factor, perecedero, _ in categorias:
        add("categorias", "id_categoria", nombre_categoria=nombre,
            descripcion=f"Bienes de la categoría {nombre.lower()}",
            factor_co2_kg=factor, es_perecedero=perecedero)

    palabras = ["revisado", "limpio", "completo", "funciona", "entrega", "tarde", "usado",
                "cuidado", "disponible", "recogida", "barrio", "familia"]
    metricas = defaultdict(lambda: [0, 0.0, 0.0, 0.0])

    for _ in range(1200):
        cat = rnd.choices(range(6), [35, 20, 10, 10, 10, 15])[0]
        nombre_cat, factor, perecedero, objetos = categorias[cat]
        donante = rnd.choice(d["usuarios"])
        punto = rnd.choice(d["puntos_recogida"])
        publicado = fake.date_time_between(INICIO, FIN)
        limite = publicado + (timedelta(hours=rnd.randint(6, 48)) if perecedero
                              else timedelta(days=rnd.randint(7, 30)))
        peso = num(0.3, 12)
        titulo = rnd.choice(objetos)
        if not perecedero:
            titulo += f" ({fake.color_name().lower()})"
        art = add("articulos", "id_articulo", id_donante=donante["id_usuario"],
                  id_categoria=cat + 1, id_punto=punto["id_punto"],
                  codigo_lote=f"BC-{len(d['articulos']) + 1:05d}-{fake.ean8()}", titulo=titulo,
                  descripcion=fake.sentence(nb_words=8, ext_word_list=palabras),
                  peso_kg=peso, valor_estimado_eur=num(2, 90),
                  estado_conservacion="Excedente fresco" if perecedero
                  else rnd.choice(["Nuevo", "Como nuevo", "Buen estado"]),
                  estado_publicacion="Caducado", fecha_publicacion=publicado, fecha_limite=limite)

        if not fake.boolean(80):  # nadie lo reservó: queda caducado
            continue

        receptor = rnd.choice([u for u in d["usuarios"] if u["id_usuario"] != donante["id_usuario"]])
        espera = rnd.randint(5, 300)
        reservado = publicado + timedelta(minutes=espera)
        # Patrón simulado a propósito: más abandonos los viernes por la tarde
        viernes_tarde = reservado.weekday() == 4 and reservado.hour >= 15
        estado = rnd.choices(["Completada", "Cancelada", "Expirada"],
                             [45, 20, 35] if viernes_tarde else [80, 10, 10])[0]
        res = add("reservas", "id_reserva", id_articulo=art["id_articulo"],
                  id_receptor=receptor["id_usuario"], fecha_reserva=reservado,
                  estado_reserva=estado, tiempo_respuesta_min=espera)
        if estado != "Completada":
            continue

        art["estado_publicacion"] = "Entregado"
        entrega = reservado + (limite - reservado) * rnd.uniform(0.1, 0.9)
        co2 = round(peso * factor, 2)
        tra = add("transacciones_intercambio", "id_transaccion", id_reserva=res["id_reserva"],
                  fecha_entrega=entrega, codigo_verificacion=f"QR-{fake.pyint(100000, 999999)}",
                  ahorro_economico_eur=art["valor_estimado_eur"], co2_evitado_kg=co2,
                  incidencia_reportada=fake.boolean(5))

        modo = rnd.choices(["A pie", "Bicicleta", "Transporte Público", "Coche Compartido"],
                           [45, 25, 20, 10])[0]
        km = num(0.2, 5)
        velocidad = {"A pie": 4.5, "Bicicleta": 14, "Transporte Público": 16, "Coche Compartido": 22}[modo]
        ahorro_km = {"A pie": 0.17, "Bicicleta": 0.17, "Transporte Público": 0.10, "Coche Compartido": 0.08}[modo]
        add("desplazamientos_sostenibles", "id_desplazamiento", id_transaccion=tra["id_transaccion"],
            id_usuario=receptor["id_usuario"], modo_transporte=modo, distancia_km=km,
            duracion_min=max(1, round(km / velocidad * 60)),
            co2_ahorrado_transporte_kg=round(km * ahorro_km, 2))

        if fake.boolean(65):
            nota = rnd.choices([1, 2, 3, 4, 5], [3, 5, 12, 35, 45])[0]
            texto = {1: "Mala experiencia", 2: "Podría mejorar", 3: "Correcto",
                     4: "Buen intercambio", 5: "Todo perfecto"}[nota]
            add("valoraciones", "id_valoracion", id_transaccion=tra["id_transaccion"],
                id_evaluador=receptor["id_usuario"], puntuacion=nota, comentario=texto,
                fecha_valoracion=entrega + timedelta(hours=rnd.randint(1, 48)))

        m = metricas[(punto["id_barrio"], cat + 1, entrega.date())]
        m[0] += 1
        m[1] += peso
        m[2] += co2
        m[3] += art["valor_estimado_eur"]

    # Las métricas se calculan a partir de las transacciones (no son aleatorias)
    for (barrio, cat, dia), (n, kg, co2, eur) in sorted(metricas.items()):
        add("metricas_impacto", "id_metrica", id_barrio=barrio, id_categoria=cat,
            fecha_registro=dia, total_intercambios=n, kg_reutilizados=round(kg, 2),
            co2_total_evitado_kg=round(co2, 2), ahorro_total_eur=round(eur, 2))

    for _ in range(2000):
        disp = fake.random_element(["Android", "iOS", "Web", "Terminal_Punto"])
        if disp == "Android":
            disp = fake.android_platform_token()[:40]
        elif disp == "iOS":
            disp = fake.ios_platform_token()[:40]
        add("eventos_sensores_app", "id_evento", id_usuario=rnd.randint(1, 300),
            id_punto=rnd.randint(1, 18),
            tipo_evento=rnd.choice(["Busqueda", "Escaneo_QR", "Apertura_Taquilla", "Alerta_Caducidad"]),
            dispositivo=disp, latencia_ms=fake.pyint(20, 900),
            fecha_evento=fake.date_time_between(INICIO, FIN))
    return d


def main():
    args = argumentos("Poblar las bases de datos").parse_args()
    datos = generar()
    for motor in args.motor:
        engine = create_engine(URLS[motor])
        with engine.begin() as con:  # todo o nada por motor
            if con.scalar(select(func.count()).select_from(metadata.tables["barrios"])):
                print(f"[{motor}] ya tiene datos. Usa create_databases.py --reset")
                continue
            for tabla in metadata.sorted_tables:  # orden seguro para las FK
                filas = datos[tabla.name]
                # No se envían los ID: así cada motor avanza su autoincremento/secuencia
                clave = list(tabla.primary_key)[0].name
                con.execute(tabla.insert(), [{k: v for k, v in f.items() if k != clave} for f in filas])
                print(f"[{motor}] {tabla.name}: {len(filas)} filas")


if __name__ == "__main__":
    main()
