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

## 2. EDT y desarrollo por Sprints

La EDT (Estructura Desglosada de Trabajo) muestra todo el trabajo del proyecto de forma jerárquica. Los Sprints indican en qué iteración se desarrolló cada bloque. La numeración siguiente corresponde a la planificación presentada en el informe.

```text
1. Plataforma de Seguimiento de Estudiantes y Egresados
├── 1.1 Gestión de inicio
│   ├── 1.1.1 Acta de constitución
│   ├── 1.1.2 Documento de alcance
│   ├── 1.1.3 Interesados y comunicaciones
│   └── 1.1.4 Planificación inicial
├── 1.2 Análisis y diseño
│   ├── 1.2.1 Levantamiento de requisitos
│   ├── 1.2.2 Product Backlog priorizado
│   ├── 1.2.3 Modelo de datos
│   ├── 1.2.4 Prototipos de interfaz
│   ├── 1.2.5 Entorno de desarrollo
│   └── 1.2.6 Carga inicial del padrón
├── 1.3 Registro y acceso
│   ├── 1.3.1 Integración con la API institucional
│   ├── 1.3.2 Registro y verificación por correo
│   ├── 1.3.3 Autenticación y roles
│   └── 1.3.4 Recuperación y cambio de contraseña
├── 1.4 Perfil y seguimiento
│   ├── 1.4.1 Perfil del estudiante y egresado
│   ├── 1.4.2 Situación académica y laboral
│   ├── 1.4.3 Formación continua y certificados
│   ├── 1.4.4 Currículum y documentos
│   └── 1.4.5 Privacidad y consentimiento
├── 1.5 Ofertas y encuestas
│   ├── 1.5.1 Gestión de ofertas laborales
│   ├── 1.5.2 Consulta de ofertas
│   ├── 1.5.3 Encuestas de satisfacción
│   └── 1.5.4 Seguimiento de oportunidades
├── 1.6 Panel de la Escuela de Sistemas
│   ├── 1.6.1 Directorio de estudiantes y egresados
│   ├── 1.6.2 Indicadores y reportes
│   ├── 1.6.3 Solicitudes revisadas por Secretaría
│   └── 1.6.4 Avisos y notificaciones
├── 1.7 Pruebas y despliegue
│   ├── 1.7.1 Pruebas funcionales y de seguridad
│   ├── 1.7.2 Pruebas de aceptación
│   ├── 1.7.3 Despliegue con Docker y Render
│   └── 1.7.4 Manuales y documentación
└── 1.8 Cierre del proyecto
    ├── 1.8.1 Revisión final y aceptación
    ├── 1.8.2 Lecciones aprendidas
    └── 1.8.3 Cierre administrativo
```

### Cómo se siguieron los Sprints

| Sprint | EDT abordada | Trabajo realizado y evidencia |
|---|---|---|
| Sprint 1: Inicio | 1.1 | Se definió el problema, el objetivo, el alcance, los interesados y la planificación del proyecto. |
| Sprint 2: Análisis y diseño | 1.2 | Se levantaron requisitos, se priorizó el backlog, se diseñaron las tablas, las interfaces y el entorno Docker. |
| Sprint 3: Registro y acceso | 1.3 | Se implementaron registro por correo, códigos Brevo, autenticación, roles, contraseñas y conexión con la API institucional. |
| Sprint 4: Perfil y seguimiento | 1.4 | Se desarrollaron perfiles, formación continua, certificados, CV, situación laboral y consentimiento de datos. |
| Sprint 5: Ofertas y encuestas | 1.5 | Se incorporaron bolsa laboral, consulta de ofertas, encuestas y seguimiento de oportunidades. |
| Sprint 6: Panel de la Escuela | 1.6 | Se implementaron directorio, solicitudes para Secretaría, indicadores, reportes, noticias y avisos. |
| Sprint 7: Pruebas y despliegue | 1.7 | Se realizaron pruebas funcionales y de seguridad, se levantó Docker y se publicó la demostración en Render. |
| Sprint 8: Cierre | 1.8 | Se revisó la aceptación, se documentó el sistema, se registraron lecciones aprendidas y mejoras futuras. |

Cada Sprint entregó una parte funcional y verificable. La EDT describe **qué trabajo compone el proyecto**; la tabla de Sprints explica **cuándo y cómo se construyó**. El alcance se limita a la Escuela de Sistemas y Computación: el coordinador cumple el papel del docente responsable y no se incluyen facultades, programas o roles externos.

## 3. Encendido y apagado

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

## 4. Roles y permisos

| Perfil | Acceso |
|---|---|
| Visitante | Portada pública. |
| Estudiante | Mi cuenta, noticias, avisos y solicitud de revisión. |
| Egresado aprobado | Perfil, formación, empleos, certificados, CV, encuestas, bolsa laboral y seguimiento. |
| Secretaría | Revisar, aprobar, rechazar o revocar solicitudes de egresados. |
| Coordinador | Panel, egresados, encuestas, empresas, ofertas y seguimiento de Sistemas. Sustituye al docente responsable. |
| Administrador | Personal, permisos, padrón, avisos y configuración completa. |

UTSAG y el rol separado de docente responsable no se ofrecen en esta versión.

## 5. Registro de estudiante

1. La persona entra a `/crear-cuenta`.
2. Puede usar Gmail, correo institucional u otro correo válido.
3. Brevo envía un código de seis dígitos.
4. La persona confirma el código.
5. Completa nombres, apellidos, usuario, contraseña y condiciones de uso.
6. Se crea una cuenta con rol **Estudiante**.

El código es de un solo uso, vence en 10 minutos y admite cinco intentos. La contraseña de la plataforma no es la contraseña del correo.

## 6. Qué puede hacer un estudiante

Desde `/login` y **Mi cuenta** puede ver noticias recientes de la UNDAC, avisos generales, cambiar su contraseña, consultar privacidad y solicitar acceso de egresado. No puede usar bolsa laboral ni módulos de seguimiento de egresados hasta ser aprobado por Secretaría.

## 7. Solicitud de egresado

El formulario solicita código universitario o ID de 10 dígitos, DNI, número de constancia opcional, año de nacimiento, año de ingreso, año de egreso y una declaración de veracidad.

No se pide facultad ni programa al usuario. La instalación usa automáticamente:

```text
Facultad de Ingeniería de Sistemas
Ingeniería de Sistemas y Computación
```

Enviar la solicitud no concede acceso automáticamente: queda pendiente para Secretaría.

## 8. Validación con el API de la UNDAC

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

## 9. Verificación por correo con Brevo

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

## 10. Seguridad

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

## 11. Persistencia y actualización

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

## 12. Importación del padrón

Ruta: **Administración → Padrón** (`/admin/padron`). Acepta `.xlsx`, `.xls` y `.csv`.

```csv
codigo,dni,nombres,apellidos,correo,estado,programa
9000000001,70000001,Ana,Prueba,ana@example.com,EG,Ingeniería de Sistemas y Computación
```

El administrador puede revisar, corregir y validar antes de guardar. La importación actualiza por código, pero no crea contraseñas ni permisos automáticamente.

## 13. Credenciales de demostración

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

## 14. Diagramas para comprender el sistema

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

## 15. Guion para la exposición

1. Mostrar Docker Desktop y explicar los tres servicios.
2. Crear una cuenta con un correo de prueba y confirmar el código.
3. Entrar como estudiante y mostrar noticias, avisos y solicitud de egresado.
4. Entrar como Secretaría y mostrar una solicitud pendiente.
5. Explicar que la aprobación consulta código y DNI en el API oficial.
6. Aprobar un registro ficticio y mostrar los módulos de egresado.
7. Entrar como Coordinador y mostrar panel, encuestas y seguimiento.
8. Entrar como Administrador y mostrar padrón, avisos y gestión de personal.
9. Explicar que reconstruir Docker no borra MySQL porque los datos están en volúmenes.

## 16. Mejoras futuras

- MFA para Administrador y Secretaría.
- HTTPS con dominio institucional.
- Backups MySQL automatizados y restauraciones verificadas.
- Auditoría ampliada de cambios.
- Notificaciones optativas de nuevas ofertas.
- Paginación para padrones grandes y migraciones formales de esquema.

