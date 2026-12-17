# Motor 1: MySQL (credenciales solo para desarrollo en local)
FROM mysql:8.4
ENV MYSQL_ROOT_PASSWORD=root_bc_2026 \
    MYSQL_DATABASE=barriocircular \
    MYSQL_USER=bc_user \
    MYSQL_PASSWORD=bc_pass_2026
# Persistencia: los datos sobreviven aunque se borre el contenedor
VOLUME ["/var/lib/mysql"]
EXPOSE 3306
