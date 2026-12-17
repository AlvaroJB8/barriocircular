# Motor 2: PostgreSQL (credenciales solo para desarrollo en local)
FROM postgres:16
ENV POSTGRES_DB=barriocircular \
    POSTGRES_USER=bc_user \
    POSTGRES_PASSWORD=bc_pass_2026
# Persistencia: los datos sobreviven aunque se borre el contenedor
VOLUME ["/var/lib/postgresql/data"]
EXPOSE 5432
