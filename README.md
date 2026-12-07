# Seguimiento de Estudiantes y Egresados — Escuela de Sistemas UNDAC

Plataforma web para registrar estudiantes, validar solicitudes de egresados y dar seguimiento a su formación y trayectoria laboral. Esta instalación está limitada a la Escuela de Sistemas y Computación.

## 1. Arquitectura

```text
Navegador → Node.js (localhost:3000) → Flask/Gunicorn → MySQL
                                      ├→ API oficial UNDAC
                                      └→ Brevo HTTPS
```

| Componente | Función |
|---|---|
| Node.js | Proxy y entrada web del navegador. |
| Flask/Python | Backend, autenticación, permisos, padrón y reportes. |
| MySQL 8.4 | Base de datos persistente. |
| Docker Compose | Ejecuta todos los servicios con versiones controladas. |
| API UNDAC | Comprueba código universitario y DNI. |
| Brevo | Envía códigos de verificación por correo. |

Docker empaqueta el código y sus dependencias. MySQL corre en su propio contenedor y conserva los datos en el volumen `mysql_data`.

## 2. Encendido y apagado

Para iniciar con doble clic:

```text
INICIAR_SEGUIMIENTO.bat
```

Abre Docker Desktop si está cerrado, inicia MySQL, Flask y Node, y abre `http://localhost:3000`.

Para detener sin borrar datos:

```text
DETENER_SEGUIMIENTO.bat
```

También se puede usar PowerShell:

```powershell
cd "C:\Users\ANTONIO\Documents\Codex\2026-09-15\qu\outputs\seguimiento_egresados"
docker compose up -d
docker compose ps
```

No utilizar `docker compose down -v`, porque elimina los volúmenes y la base de datos.

## 3. Roles y permisos

| Perfil | Acceso |
|---|---|
| Visitante | Portada pública. |
| Estudiante | Mi cuenta, noticias, avisos y solicitud de revisión. |
| Egresado aprobado | Perfil, formación, empleos, certificados, CV, encuestas, bolsa laboral y seguimiento. |
| Secretaría | Revisar, aprobar, rechazar o revocar solicitudes de egresados. |
| Coordinador | Panel, egresados, encuestas, empresas, ofertas y seguimiento de Sistemas. Sustituye al docente responsable. |
| Administrador | Personal, permisos, padrón, avisos y configuración completa. |

UTSAG y el rol separado de docente responsable no se ofrecen en esta versión.

## 4. Registro de estudiante

1. La persona entra a `/crear-cuenta`.
2. Puede usar Gmail, correo institucional u otro correo válido.
3. Brevo envía un código de seis dígitos.
4. La persona confirma el código.
5. Completa nombres, apellidos, usuario, contraseña y condiciones de uso.
6. Se crea una cuenta con rol **Estudiante**.

El código es de un solo uso, vence en 10 minutos y admite cinco intentos. La contraseña de la plataforma no es la contraseña del correo.

## 5. Qué puede hacer un estudiante

Desde `/login` y **Mi cuenta** puede ver noticias recientes de la UNDAC, avisos generales, cambiar su contraseña, consultar privacidad y solicitar acceso de egresado. No puede usar bolsa laboral ni módulos de seguimiento de egresados hasta ser aprobado por Secretaría.

## 6. Solicitud de egresado

El formulario solicita código universitario o ID de 10 dígitos, DNI, número de constancia opcional, año de nacimiento, año de ingreso, año de egreso y una declaración de veracidad.

No se pide facultad ni programa al usuario. La instalación usa automáticamente:

```text
Facultad de Ingeniería de Sistemas
Ingeniería de Sistemas y Computación
```

Enviar la solicitud no concede acceso automáticamente: queda pendiente para Secretaría.

## 7. Validación con el API de la UNDAC

Cuando Secretaría pulsa **Aprobar**:

1. El servidor consulta el API con el código de 10 dígitos.
2. El API devuelve datos oficiales en JSON.
3. Se compara el DNI declarado con el DNI oficial.
4. Si coincide, se vincula la cuenta con el registro de egresado y se activa el rol Egresado.
5. Si no coincide, el API no responde o el código no existe, la aprobación se bloquea.

El API no se consulta en cada inicio de sesión. Solo se usa durante la aprobación; después la aplicación utiliza la información guardada en MySQL. El JSON completo no se muestra al navegador ni se guarda innecesariamente.

La URL se configura mediante `UNIVERSITY_API_URL` en `.env`. El código de prueba `2294403050` respondió HTTP 200 y JSON.

### Ventajas

- Reduce códigos y DNI falsos.
- Evita habilitar módulos a personas no verificadas.
- Mantiene la decisión final en Secretaría.
- No hace depender cada login del API externo.
- Deja un proceso auditable y trazable.

## 8. Verificación por correo con Brevo

Brevo se usa solo para correos transaccionales. La clave debe tener acceso restringido y únicamente:

```text
Emails transaccionales: Todos
Todos los demás permisos: Ninguno
```

El remitente `aroblesm@undac.edu.pe` debe estar verificado. Configuración local:

```powershell
& "C:\Users\ANTONIO\AppData\Local\Programs\Python\Python312\python.exe" configurar_brevo.py
docker compose up -d --force-recreate flask node
```

Nunca guardar la clave API en GitHub, capturas o este README. Si se expone, revocarla y generar otra. El plan gratuito de Brevo indica 300 envíos diarios; cada código consume un envío. La aplicación limita a cinco envíos por hora y un minuto entre reenvíos por dirección.

## 9. Seguridad

- Contraseñas con bcrypt.
- CSRF en formularios.
- Códigos de un solo uso, expiración y límite de intentos.
- Permisos comprobados en el servidor.
- Cuentas inactivas bloqueadas.
- MySQL sin puerto público en la configuración local.
- Validación de archivos, imágenes, enlaces, Excel y CSV.
- Registro de decisiones de Secretaría.
- Separación entre cuenta básica y acceso aprobado.

Para producción faltan HTTPS público, MFA para administradores, respaldos automáticos y pruebas de restauración.

## 10. Persistencia y actualización

| Datos | Ubicación |
|---|---|
| Base de datos | Volumen Docker `mysql_data`. |
| Imágenes y archivos | Volumen Docker `uploads`. |
| Secretos | `.env` local, nunca publicar. |

Actualizar sin borrar datos:

```powershell
docker compose up -d --build
```

`--build` reconstruye la imagen con el código actual; los volúmenes permanecen.

## 11. Importación del padrón

Ruta: **Administración → Padrón** (`/admin/padron`). Acepta `.xlsx`, `.xls` y `.csv`.

```csv
codigo,dni,nombres,apellidos,correo,estado,programa
9000000001,70000001,Ana,Prueba,ana@example.com,EG,Ingeniería de Sistemas y Computación
```

El administrador puede revisar, corregir y validar antes de guardar. La importación actualiza por código, pero no crea contraseñas ni permisos automáticamente.

## 12. Credenciales de demostración

Las cuentas ficticias están en [CREDENCIALES_PRUEBA_LOCAL.md](CREDENCIALES_PRUEBA_LOCAL.md).

- Personal: `http://localhost:3000/login-personal`.
- Estudiante y egresado: `http://localhost:3000/login`.

No usar estas credenciales con datos reales ni publicarlas.

### Cuentas ficticias disponibles

Personal autorizado (`/login-personal`):

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador | `admin.demo@undac.edu.pe` | `Demo-Admin-UNDAC-2026!` |
| Secretaría | `secretaria.demo@undac.edu.pe` | `Demo-Secretaria-UNDAC-2026!` |
| Coordinador | `docente.demo@undac.edu.pe` | `Demo-Docente-UNDAC-2026!` |

Comunidad (`/login`):

| Perfil | Código | Contraseña |
|---|---|---|
| Estudiante | `9000000011` | `Demo-Estudiante-UNDAC-2026!` |
| Egresado aprobado | `9000000012` | `Demo-Egresado-UNDAC-2026!` |

Estas cuentas son únicamente para demostración local. No representan personas reales y deben cambiarse o eliminarse antes de usar datos reales.

## 13. Diagramas para comprender el sistema

### Registro y acceso básico

```text
┌──────────────┐   correo y código   ┌──────────────┐
│   Visitante  │ ──────────────────▶ │   Brevo      │
└──────┬───────┘                    └──────┬───────┘
       │ confirma código                  │ entrega email
       ▼                                  ▼
┌──────────────────────────────────────────────────┐
│ Cuenta de Estudiante: usuario + contraseña       │
└──────────────────────────┬───────────────────────┘
                           ▼
                 Noticias y avisos en Mi cuenta
```

### Solicitud y aprobación de egresado

```text
Estudiante ──solicita──▶ Secretaría ──consulta──▶ API UNDAC
    ▲                         │                    │
    │                         │ compara DNI        │ JSON oficial
    │                         ▼                    ▼
    └──── acceso básico ◀─ Rechaza       Aprueba ──┘
                                             │
                                             ▼
                          Rol Egresado + bolsa laboral
                          + perfil + formación + CV
```

### Permisos por perfil

```text
Visitante
   └── solo portada pública

Estudiante (correo confirmado)
   ├── noticias y avisos
   └── solicitar revisión de egresado

Egresado aprobado por Secretaría
   ├── todo lo del estudiante
   ├── bolsa de trabajo
   ├── perfil, empleos y certificados
   └── seguimiento, encuestas y CV

Personal
   ├── Administrador: gestión completa
   ├── Secretaría: revisión de solicitudes
   └── Coordinador: seguimiento de Sistemas
```

### Servicios Docker

```text
┌─────────────┐       ┌──────────────┐       ┌─────────────┐
│ Node.js     │──────▶│ Flask        │──────▶│ MySQL       │
│ localhost   │       │ backend      │       │ volumen     │
│ :3000       │       │ interno      │       │ persistente │
└─────────────┘       └──────┬───────┘       └─────────────┘
                             ├── API UNDAC (validación)
                             └── Brevo (correo HTTPS)
```

## 14. Guion para la exposición

1. Mostrar Docker Desktop y explicar los tres servicios.
2. Crear una cuenta con un correo de prueba y confirmar el código.
3. Entrar como estudiante y mostrar noticias, avisos y solicitud de egresado.
4. Entrar como Secretaría y mostrar una solicitud pendiente.
5. Explicar que la aprobación consulta código y DNI en el API oficial.
6. Aprobar un registro ficticio y mostrar los módulos de egresado.
7. Entrar como Coordinador y mostrar panel, encuestas y seguimiento.
8. Entrar como Administrador y mostrar padrón, avisos y gestión de personal.
9. Explicar que reconstruir Docker no borra MySQL porque los datos están en volúmenes.

## 15. Mejoras futuras

- MFA para Administrador y Secretaría.
- HTTPS con dominio institucional.
- Backups MySQL automatizados y restauraciones verificadas.
- Auditoría ampliada de cambios.
- Notificaciones optativas de nuevas ofertas.
- Paginación para padrones grandes y migraciones formales de esquema.

