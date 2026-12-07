# Publicación en Render (no usada en la ejecución local)

> Esta guía se conserva como referencia histórica. Por decisión actual, el proyecto **no se publicará en Render** ni se crearán servicios de pago. La ejecución activa es Docker local y el correo se conecta a Brevo por HTTPS; consulta [CORREO_BREVO_LOCAL.md](CORREO_BREVO_LOCAL.md).

El archivo `render.yaml` prepara dos servicios Docker en Oregon:

- `seguimientoingresadosundac`: Node.js público y Flask/Gunicorn interno. Plan Starter, disco persistente de 1 GB para adjuntos.
- `seguimiento-undac-mysql`: MySQL 8.4 privado, plan Standard, disco persistente de 10 GB en `/var/lib/mysql`.

Estos recursos son **de pago**. Revisar y aceptar el total en Render antes de desplegar. El repositorio por sí solo no crea servicios ni cobra. No usar un disco efímero para MySQL ni para adjuntos.

Estimación consultada el 4 de diciembre de 2026: web USD 7/mes, MySQL USD 25/mes y 11 GB de discos a USD 0.25/GB/mes: **USD 34.75/mes de base**, sin impuestos ni excedentes. La cuenta de Render solicitó registrar una tarjeta; no se activaron servicios de pago.

## Instalación nueva

1. Conectar este repositorio privado en Render → New → Blueprint, rama `main` y archivo `render.yaml`.
2. Revisar los dos servicios, sus discos y el importe. Desplegar únicamente después de autorizar el costo.
3. Render genera claves nuevas para las sesiones y MySQL. Las credenciales locales no se copian. El esquema se inicializa una sola vez cuando el disco de MySQL está vacío.
4. En Environment del servicio web configurar `MAIL_SERVER`, `MAIL_USERNAME`, `MAIL_PASSWORD` y `MAIL_DEFAULT_SENDER` con el buzón institucional autorizado. El envío usa STARTTLS en el puerto 587. Confirmar con la universidad si admite contraseña de aplicación/SMTP; un dominio por sí solo no permite enviar correos. No subir estos secretos a GitHub.
5. En Shell del servicio web ejecutar `flask --app run create-admin` e introducir un correo real y contraseña nueva. No usar `bootstrap_admin.py` en Internet. El administrador se verificará por correo al entrar, por lo que SMTP debe funcionar primero.
6. Crear Secretaría desde Personal con su correo institucional real. La cuenta local de Secretaría no se traslada automáticamente.
7. Comprobar registro con código recibido, aprobación y rechazo de solicitudes, permisos por URL, cierre de sesión y subida/descarga de adjuntos.

El nombre solicitado se convierte normalmente en `https://seguimientoingresadosundac.onrender.com`, sujeto a disponibilidad. La URL definitiva se comprueba en Render; el dominio `render.com` pertenece al proveedor.

## Actualizaciones y conservación de datos

Los despliegues automáticos quedan desactivados. Después de probar una modificación, subirla a `main` y usar Manual Deploy. No borrar los servicios ni discos. El arranque ejecuta las migraciones aditivas existentes; no borra ni recrea tablas y no restablece contraseñas. Cambios futuros de columnas requieren una migración específica antes de publicar.

La instalación en Render comienza con una base nueva. Publicar el código no importa los usuarios ni archivos locales. Una transferencia de datos debe planificarse con respaldo, control de acceso y prueba de restauración.

## Operación pendiente de validar en el servidor

- Entrega real de correos institucionales y recuperación de contraseñas.
- Copia periódica de MySQL con `mysqldump` y de adjuntos fuera de los discos del servicio; probar restauración. Las instantáneas de disco no reemplazan una copia consistente de MySQL.
- Capacidad, límites de intentos detrás del proxy, política institucional y revisión de seguridad antes de cargar datos reales.
- Acceso del administrador inicial, Secretaría y prueba de persistencia tras un nuevo despliegue.

La publicación no equivale a una auditoría de seguridad. Los logs nunca deben contener contraseñas ni códigos de verificación.

## Verificación local del 4 de diciembre de 2026

- Construcción correcta de las imágenes de web y MySQL para Render.
- 38 pruebas Python aprobadas en la nueva imagen y una prueba del proxy Node aprobada. Los correos de las pruebas son simulados.
- Instalación desde una base MySQL vacía y respuesta correcta de `/healthz` y `/crear-cuenta`.
- Un registro y un adjunto ficticios sobrevivieron a recrear ambos contenedores usando volúmenes persistentes; la prueba se realizó en un entorno separado de la aplicación local.
- Revisión de los archivos versionados: excluidos `.env`, datos locales, adjuntos, registros de ejecución y credenciales privadas. No se importaron cuentas locales a Render.

Estado: código subido a GitHub; despliegue público pendiente de autorizar costos y registrar el medio de pago. El correo institucional todavía necesita configuración y prueba real. La dirección pública solicitada aún no ha sido asignada.

Documentación: https://render.com/docs/deploy-mysql y https://render.com/docs/disks
