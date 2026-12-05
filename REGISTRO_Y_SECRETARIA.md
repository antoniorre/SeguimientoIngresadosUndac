# Registro y aprobación de egresados

Actualización del 4 de diciembre de 2026. Estas reglas sustituyen el registro antiguo por código y DNI y la bolsa laboral pública descritos en la documentación anterior.

## Acceso

| Persona | Puede acceder |
|---|---|
| Visitante | Inicio, información institucional, acceso, registro y condiciones. |
| Cuenta básica con correo institucional verificado | Mi cuenta, noticias y avisos generales. |
| Egresado aprobado por Secretaría | Bolsa laboral, perfil de egresado, empleos, formación, certificados, CV, encuestas y seguimiento. |
| Secretaría | Solicitudes, cotejo documental, aprobación, rechazo y revocación; conserva sus permisos anteriores de consulta. |
| Administrador | Cuentas registradas, personal y solicitudes, además de sus funciones anteriores. |

## Crear una cuenta

1. Abrir `/crear-cuenta` e indicar un correo `@undac.edu.pe`.
2. Recibir y confirmar el código: seis dígitos, diez minutos, máximo cinco intentos. Un reenvío invalida el anterior; un minuto entre envíos, máximo cinco por hora y dirección.
3. Completar cuatro pasos: nombre; usuario y contraseña; condiciones; confirmación final.
4. La cuenta se guarda con rol básico. La contraseña se guarda como hash, el borrador se mantiene en el servidor y la cookie no contiene la contraseña ni su hash. La aceptación registra versión y fecha.
5. Ingresar por correo o usuario. El código académico anterior sigue admitido para cuentas existentes.

Nunca se concede acceso de egresado por conocer código/DNI, por un resultado de la API ni por importar Excel. El sistema comprueba los permisos al abrir las rutas, incluso por enlace directo.

## Solicitar más acceso

Desde `/mi-cuenta`, solicitar acceso con código universitario, documento, año de nacimiento, ingreso y egreso, facultad, programa y número de constancia opcional. Secretaría recibe la solicitud en `/secretaria/solicitudes`. Debe cotejar el documento oficial, anotar referencia y motivo, y seleccionar el plan correcto o registrar el plan que consta en el documento cuando el catálogo aún esté vacío.

La aprobación vincula el perfil de egresado sin apropiarse de registros de otras cuentas. El rechazo permite corregir y reenviar; la revocación bloquea inmediatamente los módulos sin borrar el historial. La decisión y su motivo se ven en Mi cuenta. No se envían automáticamente datos de los solicitantes al correo de un administrador.

Administración puede consultar todas las cuentas paginadas y buscar por correo en `/admin/cuentas`. El padrón, las cuentas y las solicitudes son registros diferentes.

## Secretaría

Crear una cuenta independiente mediante Personal o:

```powershell
docker compose exec flask flask --app run create-secretary
```

El comando genera una clave temporal aleatoria y exige cambiarla al entrar. No reinicia claves de cuentas existentes. El identificador local predeterminado `secretaria@undac.edu.pe` no crea un buzón institucional. Para que el personal reciba códigos también, debe usar un buzón real y activar `REQUIRE_EMAIL_VERIFICATION=true` después de configurar SMTP.

## Correo real pendiente de credencial

Remitente solicitado: `aroblesm@undac.edu.pe`. El dominio no basta para autenticar el envío. Es necesario que el administrador del buzón proporcione servidor SMTP, puerto STARTTLS y una credencial autorizada. No usar contraseñas de otra web ni las mostradas en capturas.

Ejecutar `./configurar_correo.ps1` desde PowerShell en la carpeta del proyecto. La credencial se ingresa de forma oculta y se guarda únicamente en `.env`, excluido del ZIP. Después ejecutar:

```powershell
docker compose up -d --force-recreate flask node
```

Si el proveedor solo permite OAuth o un relay institucional, se necesita integrar ese mecanismo o configurar el relay con TI; este asistente usa SMTP autenticado con STARTTLS. Hasta conectar el buzón, el registro informa que no puede enviar códigos y NO crea cuentas sin verificar. Las pruebas automáticas simulan envíos; no acreditan entrega real.

## Actualizar sin perder registros

```powershell
docker compose up -d --build
```

El arranque ejecuta `upgrade-accounts`: crea tablas nuevas de forma aditiva y roles faltantes; no borra ni aprueba cuentas existentes. MySQL permanece en `seguimiento-egresados_mysql_data` y los archivos en `seguimiento-egresados_uploads`. Conservar `.env` y el nombre del proyecto. No ejecutar `docker compose down -v`. Cambiar a otra computadora requiere trasladar respaldos, no basta copiar el código.

Las cuentas anteriores conservan sus claves y registros, pero deben verificar su correo institucional y solicitar aprobación para módulos exclusivos. Una cuenta anterior con correo personal necesita que administración corrija el correo mediante un procedimiento autorizado antes de verificarlo.

## Validación

Las pruebas cubren las etapas, correo obligatorio, dominio, expiración, reenvío, permisos, decisiones, revocación, rutas directas y repetición de la migración. El correo real, la política institucional definitiva y la revisión administrativa de personas reales requieren participación de los responsables de la UNDAC.
