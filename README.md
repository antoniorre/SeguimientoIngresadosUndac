# Actualización de cuentas y Secretaría

Consulta [REGISTRO_Y_SECRETARIA.md](REGISTRO_Y_SECRETARIA.md): el registro exige correo institucional verificado y los módulos de egresados requieren aprobación manual. Estas reglas sustituyen el acceso académico y público descrito en las notas anteriores.

# Seguimiento de estudiantes y egresados — UNDAC

Documentación de la entrega actualizada el 16 de septiembre de 2026.

## Estado actual

La captura proporcionada por el usuario confirmó MySQL y Flask en estado Healthy, Node iniciado, administrador creado y tablas complementarias habilitadas. Esto confirma el arranque local, no una prueba completa de todos los flujos contra MySQL.

| Versión | Dirección | Base de datos |
|---|---|---|
| Docker | http://localhost:3000 | MySQL, en volumen persistente. |
| Vista previa anterior | http://127.0.0.1:5058 | Archivo SQLite independiente; requiere su propio proceso activo. |

No se trasladaron automáticamente datos ni contraseñas entre versiones. El sistema todavía no está publicado en Internet. Dominio, SMTP real, HTTPS público y respaldo/restauración MySQL siguen pendientes.

## Arquitectura

- Node.js 24 recibe las solicitudes del navegador, aplica controles y las pasa a Flask.
- Python 3.12, Flask y Gunicorn ejecutan la lógica, autenticación, permisos, importación e informes.
- MySQL 8.4 almacena los datos de la versión Docker.
- Docker Compose construye, conecta e inicia estos servicios.
- Caddy está incluido en una configuración opcional de producción para HTTPS.

Flask sigue siendo el backend principal. No se reescribió toda la aplicación en JavaScript. Docker empaqueta el código y las dependencias; los datos se conservan por separado en volúmenes.

## Funciones incluidas

### Acceso y administración

- Registro por código universitario de 10 dígitos y cotejo de DNI mediante API UNDAC.
- Distinción de estudiante AL y egresado EG al registrarse; el acceso académico no permite elegir esos roles arbitrariamente.
- Cada persona crea su contraseña: DNI y código no son contraseñas.
- Acceso separado del personal, cambio y recuperación de contraseña.
- Administrador inicial, gestión de personal y creación de otros administradores.
- Cerrar sesión visible en páginas públicas, cabecera del panel y pantalla de cambio de contraseña.

### Seguimiento

- Formación continua: diplomados, capacitaciones, cursos, certificaciones, especializaciones e idiomas; institución, fecha, horas y enlace de credencial.
- Confirmación de actualización del seguimiento y detección de perfiles sin confirmar en 180 días.
- Revisión administrativa: pendiente, verificado u observado. El autor no puede eliminar una formación verificada.
- Módulos existentes de perfil de egresado, empleos, sugerencia de empresa, títulos, certificados, CV PDF y encuestas conservados.
- Búsqueda, filtros y detalle de egresados; estadísticas, exportación Excel/CSV e informe institucional PDF.
- Corrección del informe PDF para admitir ausencia de datos.

### Comunicación e interfaz

- Avisos con audiencia, imagen opcional, vencimiento y enlace modificable; crear, editar y despublicar.
- Avisos generales públicos y específicos sujetos a sesión y audiencia.
- Noticias UNDAC con paginación y respuesta controlada si falla el servicio externo; bolsa laboral.
- Portada con fotografía del campus y estilos más simples y adaptables.
- Accesibilidad: contraste, texto grande, reducción de animaciones, fuente legible y lectura por voz cuando el navegador lo permite. No sustituye lectores de pantalla ni certifica conformidad WCAG.

## Roles

| Perfil | Alcance general |
|---|---|
| Visitante | Noticias, ofertas y avisos públicos. |
| Estudiante | Perfil, formación continua y actualización. |
| Egresado | Perfil académico/laboral, certificados, CV, encuestas y seguimiento. |
| Secretario | Consultas e informes/exportaciones; sin gestión de personal. |
| Coordinador | Panel, empresas, ofertas y encuestas según ámbito y permisos. |
| UTSAG / docente responsable | Permisos específicos existentes; no equivalen a administrador. |
| Administrador | Personal, otros administradores, padrón, seguimiento y avisos. |

Los permisos se comprueban en el servidor y pueden depender de asignaciones de programa/facultad.

## Instalar en Windows

Requisitos: Docker Desktop abierto con motor Linux disponible, Internet y espacio para imágenes y datos.

Desde PowerShell, en el equipo de esta entrega:

```powershell
cd "C:/Users/ANTONIO/Documents/Codex/2026-09-15/qu/outputs/seguimiento_egresados"
./setup.ps1
```

En otro equipo usa la ubicación donde extraigas el proyecto. Debe contener compose.yaml.

El instalador genera secretos aleatorios en .env si no existe, construye imágenes, inicia servicios, habilita tablas y crea el administrador si no existe. Conserva cuentas existentes. Registra la construcción en build-docker.log.

Acceso: http://localhost:3000/login-personal

Administrador inicial: admin@undac.edu.pe. Consulta ACCESO_ADMIN.md para las credenciales iniciales. La contraseña inicial debe cambiarse. Ese identificador no crea una cuenta en el portal oficial ni un buzón de UNDAC.

Para agregar administradores: Personal → Nueva cuenta → Administrador. Cada persona necesita credenciales propias y un correo real si se activan códigos por email.

## Actualizar sin perder datos

Desde la carpeta del proyecto:

```powershell
docker compose up -d --build
```

- compose administra los servicios de compose.yaml.
- up crea o actualiza los contenedores y los inicia.
- -d los deja funcionando en segundo plano.
- --build reconstruye las imágenes con el código actual, reutilizando capas cuando corresponde.

Editar archivos no actualiza automáticamente un contenedor. Reconstruir conserva los volúmenes existentes.

Para las tablas complementarias de esta entrega:

```powershell
docker compose exec -T flask flask --app run upgrade-students
docker compose exec -T flask flask --app run upgrade-tracking
docker compose exec -T flask flask --app run upgrade-security
```

setup.ps1 ya ejecuta estos pasos. No son migraciones universales: futuros cambios de columnas requieren su propia migración.

Otros comandos:

```powershell
docker compose ps
docker compose logs --tail 80
docker compose stop
docker compose start
```

**No uses docker compose down -v para actualizar: elimina los volúmenes y sus datos.**

## Almacenamiento y respaldos

| Información | Ubicación |
|---|---|
| MySQL Docker | Volumen seguimiento-egresados_mysql_data, montado en /var/lib/mysql. |
| Archivos subidos | Volumen seguimiento-egresados_uploads. |
| SQLite anterior | work/preview.sqlite en el espacio de trabajo de la sesión, fuera de esta carpeta del proyecto. |
| Secretos Docker | .env local; no compartir ni incluir en repositorios/ZIP. |

Un volumen no es un respaldo. Se creó una copia SQLite y se comprobó su integridad, pero no se probó restauración MySQL. backup_local.py solo respalda SQLite. Falta automatizar copias MySQL y archivos subidos fuera del servidor y comprobar recuperación.

## Importar Excel y CSV

Ruta: Administración → Importar Excel, o /admin/padron.

Formatos: .xlsx (recomendado), .xls y CSV UTF-8 separado por comas o punto y coma.

Primera fila y orden exacto:

```csv
codigo,dni,nombres,apellidos,correo,estado,programa
9090000001,90000001,Ana Prueba,Ejemplo Uno,prueba1@example.com,AL,Ingeniería de Sistemas y Computación
```

| Columna | Regla |
|---|---|
| codigo | Exactamente 10 dígitos; guardar como texto. |
| dni | Validador admite 8 a 15 dígitos; guardar como texto. |
| nombres | Obligatorio; máximo 100 caracteres. |
| apellidos | Obligatorio; máximo 180 caracteres. |
| correo | Formato válido; máximo 150 caracteres. |
| estado | AL = estudiante; EG = egresado. |
| programa | Obligatorio; máximo 255 caracteres. |

1. Usa una sola hoja Excel, encabezados en A1:G1 y datos desde la fila 2.
2. No agregues títulos encima, celdas combinadas, fórmulas ni columnas extra con datos. El importador actualizado tolera columnas finales vacías.
3. Conserva códigos y DNI como texto. No se recuperan ceros eliminados previamente por Excel.
4. Selecciona el archivo y pulsa Abrir y revisar archivo.
5. Corrige celdas, completa datos, agrega/elimina filas y pulsa Validar y guardar.

Límites: 2000 registros, 5 MB por archivo y 20 MB descomprimidos para XLSX. Código/DNI no deben repetirse dentro del archivo. La vista previa vence en 20 minutos y una confirmación repetida no reaplica la carga. Los registros existentes se actualizan por código; también hay alta manual y edición. En XLS se leen valores guardados, sin ejecutar fórmulas.

**El padrón no crea cuentas, contraseñas o permisos ni completa automáticamente perfiles del módulo Egresados.** Es administrativo, no prueba de identidad. La formación se registra en Mi seguimiento. Los ejemplos ficticios entregados no sirven para validarse ante UNDAC.

## Publicar avisos

En Gestionar avisos crea título, mensaje y destinatarios; añade imagen, enlace HTTPS y vencimiento si corresponde. Puedes cambiar el enlace o despublicar. Son avisos dentro del portal: no se envían automáticamente por correo o WhatsApp.

## Seguridad implementada y límites

- Contraseñas con hash bcrypt y validación de longitud; cambio de contraseña inicial.
- CSRF en formularios; logout por POST y limpieza de sesión.
- Comprobación de cuenta/personal activo y permisos administrativos.
- Encabezados de seguridad y respuestas autenticadas sin caché.
- Validación de imágenes, enlaces e importaciones; protección frente a expresiones de hoja de cálculo en exportaciones.
- Secretos generados por setup y clave aleatoria separada para la vista previa.
- MySQL y Flask sin puertos publicados al equipo; Node publica 3000 solo en localhost.
- Mínimos de Flask, Requests y python-dotenv actualizados tras consultar OSV. AUDITORIA_DEPENDENCIAS.json registra la consulta inicial de dependencias directas, no certifica la imagen final.
- pip actualizado con reanudación y reintentos para descargas incompletas; se mantiene la verificación de integridad.

Con REQUIRE_EMAIL_VERIFICATION=true se exige código por correo institucional en nuevos registros y un segundo paso por correo al personal. Códigos de un solo uso, 10 minutos de vigencia, cinco intentos y digest HMAC almacenado. Requiere SMTP operativo; no revalida cuentas académicas anteriores ni equivale a MFA resistente a phishing.

La opción está desactivada por defecto en local y activada en la configuración de producción. Código y DNI solos no acreditan identidad. El cambio AL → EG no se sincroniza automáticamente.

## Desplegar en otro servidor

Pendiente de completar:

1. Elegir servidor y dominio, respaldar y decidir si se migrarán registros SQLite.
2. Configurar .env: SITE_DOMAIN, MAIL_SERVER, MAIL_PORT, MAIL_USERNAME, MAIL_PASSWORD y MAIL_DEFAULT_SENDER; usar secretos únicos y correos reales.
3. Configurar DNS y conectividad 80/443.
4. Habilitar tablas complementarias y desplegar:

```powershell
docker compose -f compose.yaml -f compose.production.yaml up -d --build
```

5. Comprobar certificado HTTPS, correo real, recuperación de contraseña, permisos e importaciones.
6. Configurar respaldos, restauración y mantenimiento.

La configuración incluye Caddy, cookies Secure, HSTS y códigos por correo. Se comprobó su sintaxis; no se probaron certificados públicos ni SMTP real. El cifrado de disco y el cambio de permisos Windows no se completaron por acceso denegado. No se afirma que los archivos locales estén cifrados.

## Pruebas y evidencia

- Última suite completa registrada: 24 pruebas Python con SQLite y una prueba Node aprobadas.
- Cambio obligatorio de contraseña y logout con CSRF comprobados por HTTP local.
- PDF y exportaciones Excel/CSV comprobados por HTTP antes de la última ampliación de seguridad.
- Ejemplos XLSX/CSV validados con tres filas; comprobación local de columnas vacías y rechazo de datos adicionales.
- Arranque Docker confirmado por captura del usuario; no se ejecutó una suite completa contra MySQL ni se confirmó la importación final del usuario.
- Códigos de correo probados con envío simulado; no SMTP real.

En un entorno de desarrollo con Python y Node:

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests
node --test --test-isolation=none node/gateway.test.mjs
```

No es una auditoría integral de seguridad. Faltan análisis completo de dependencias transitivas e imágenes, pruebas MySQL de extremo a extremo y verificación de producción. Los paneles recientes muestran hasta 100 registros del padrón y 200 formaciones/avisos; grandes despliegues requieren ampliar filtros/paginación.

## Problemas frecuentes

| Situación | Acción |
|---|---|
| no configuration file provided | Entrar en la carpeta con compose.yaml. |
| Motor no disponible | Abrir Docker Desktop y comprobar docker info desde una terminal con acceso. |
| Error de construcción | Revisar build-docker.log. |
| Hash de descarga distinto | Conservar la validación y reconstruir con Dockerfile actualizado; si persiste, revisar red y origen. |
| Columnas adicionales | Usar siete columnas y actualizar el contenedor. |
| Código nuevo no aparece | Ejecutar docker compose up -d --build y recargar. |
| Credenciales fallan en undac.edu.pe | Es otro sistema; utilizar localhost:3000/login-personal. |
| Datos distintos entre 5058 y 3000 | Son bases separadas: SQLite y MySQL. |

## Archivos principales

- app/: rutas, modelos, plantillas y recursos.
- node/: proxy y prueba Node.
- docker/mysql/: esquema inicial y tablas adicionales.
- compose.yaml, Dockerfile, setup.ps1: instalación local.
- compose.production.yaml, Caddyfile: configuración de producción.
- requirements.txt, requirements-dev.txt: dependencias.
- ACCESO_ADMIN.md: primer acceso.
- DESPLIEGUE_SEGURO.md, REVISION.md, REQUISITOS.md: notas complementarias e historial. Este documento resume el estado posterior al arranque Docker confirmado por el usuario.

## Mejoras futuras, no implementadas

- Migración controlada SQLite → MySQL y actualización AL → EG.
- MFA con autenticador o passkeys.
- Recordatorios optativos, confirmación de lectura e inscripciones a actividades.
- Historial de contactos/tutoría e indicadores ampliados de empleabilidad.
- Respaldos MySQL automatizados con restauraciones verificadas.
# Publicación en GitHub y Render

La configuración de alojamiento está en [RENDER.md](RENDER.md) y `render.yaml`.
Requiere autorizar servicios de pago y configurar el correo institucional antes de abrir registros.
El repositorio no incluye usuarios reales, contraseñas privadas ni archivos adjuntos locales.

