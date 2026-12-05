# Preparación de despliegue

## Hecho en esta revisión

- Cerrar sesión visible en páginas públicas y cabecera del panel; POST con CSRF y limpieza de sesión.
- Clave local aleatoria persistida fuera del paquete en work/.preview-secret. Se invalidan sesiones antiguas al reiniciar.
- La contraseña inicial obliga a pasar por Cambiar contraseña. El propietario debe elegir la nueva en ese formulario.
- Verificación del correo institucional en nuevos registros y segundo paso por correo para personal, con REQUIRE_EMAIL_VERIFICATION=true. Código de 6 dígitos, 10 minutos, máximo 5 intentos y un solo uso; digest HMAC en base de datos. No equivale a MFA resistente a phishing. No revalida automáticamente cuentas académicas anteriores.
- Respaldo SQLite comprobado mediante PRAGMA integrity_check. No se hizo restauración en MySQL.
- compose.production.yaml y Caddyfile para HTTPS automático, cookies Secure y HSTS. Requieren dominio real y servidor accesible; aún no activados.

## Activación pendiente

1. Iniciar Docker Desktop con motor Linux: docker info debe funcionar. En esta sesión no estuvo disponible el pipe del motor.
2. Ejecutar setup.ps1 y comprobar servicios y migraciones, incluida upgrade-security.
3. Cambiar la contraseña inicial en la vista local y también en Docker: son bases separadas.
4. Configurar en .env SITE_DOMAIN, MAIL_SERVER, MAIL_PORT, MAIL_USERNAME, MAIL_PASSWORD y MAIL_DEFAULT_SENDER. No publicar .env ni incluirlo en ZIP. Usar un correo real controlado por el administrador para recibir sus códigos.
5. Apuntar DNS al servidor y permitir 80/443. Ejecutar docker compose -f compose.yaml -f compose.production.yaml up -d --build. No exponer 3306 ni 5000. El puerto 3000 sigue limitado a localhost.
6. Comprobar HTTPS, envío/recepción real de códigos, recuperación, subida/importación y permisos con cuentas de cada rol.
7. Configurar respaldos MySQL cifrados fuera del servidor y probar una restauración en una base aislada. No eliminar volúmenes para actualizar.
8. BitLocker requiere configuración del propietario con clave de recuperación guardada fuera del equipo. No fue activado: la consulta de Windows fue denegada. No se puede afirmar que el disco esté cifrado.

La base local y su respaldo no están cifrados por la aplicación. No publicar ni compartir esos archivos. El intento de restringir permisos Windows también devolvió Acceso denegado; debe realizarlo el propietario antes de usar datos reales.

## Pruebas

Instalar requirements-dev.txt y ejecutar python -m unittest discover -s tests. La consulta OSV documentada en AUDITORIA_DEPENDENCIAS.json corresponde a dependencias directas inicialmente instaladas; detectó Flask, Requests y python-dotenv, cuyos mínimos se actualizaron. No sustituye el análisis de dependencias transitivas ni de imágenes Docker.

Referencias: https://caddyserver.com/docs/automatic-https y https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html
