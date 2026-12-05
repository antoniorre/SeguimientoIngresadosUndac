FROM mysql:8.4
COPY docker/mysql/ /docker-entrypoint-initdb.d/
