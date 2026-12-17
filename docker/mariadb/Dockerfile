# Motor 3: MariaDB (credenciales solo para desarrollo en local)
FROM mariadb:11.4
ENV MARIADB_ROOT_PASSWORD=root_bc_2026 \
    MARIADB_DATABASE=barriocircular \
    MARIADB_USER=bc_user \
    MARIADB_PASSWORD=bc_pass_2026
# Persistencia: los datos sobreviven aunque se borre el contenedor
VOLUME ["/var/lib/mysql"]
EXPOSE 3306
