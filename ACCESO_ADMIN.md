> Actualización de seguridad: consulta DESPLIEGUE_SEGURO.md. El flujo de códigos por correo ya está incluido, pero su envío real y Docker siguen pendientes de configuración/verificación. La contraseña inicial requiere cambio.

# Acceso del administrador

Cuenta inicial solicitada:

- Correo: **admin@undac.edu.pe**
- Contraseña inicial: **sistemacomputacion**
- Rol: **Administrador**

Vista previa de esta sesión: http://127.0.0.1:5058/login-personal

Docker: http://localhost:3000/login-personal después de ejecutar `./setup.ps1`.

La contraseña puede cambiarse en **Cambiar contraseña**. Crear nuevos administradores: **Personal → Nueva cuenta → Administrador**. Cada cuenta tendrá su propio correo y contraseña. Solo un administrador puede crear o editar otros administradores.

El instalador inicial no restablece la contraseña si la cuenta ya existe: conserva los cambios que hayas realizado. Las credenciales iniciales están documentadas por solicitud del propietario; cámbialas antes de publicar el sistema fuera del equipo.

## Carga y corrección de datos

En **Importar Excel** puedes abrir .xlsx, .xls o .csv. La tabla permite corregir celdas, completar vacíos, agregar y quitar filas antes de guardar. Los errores se muestran en pantalla y bloquean la confirmación hasta corregirse. También se pueden introducir registros manualmente y editar registros existentes.

Las columnas son: `codigo,dni,nombres,apellidos,correo,estado,programa`. AL corresponde a estudiante y EG a egresado. Conserva códigos y DNI como texto; un cero perdido en Excel no se reconstruye automáticamente. Los valores .xls son los valores guardados en el archivo, incluso si procedían de fórmulas; el sistema no ejecuta fórmulas.

El padrón es administrativo: no crea cuentas con contraseñas compartidas ni sustituye la verificación UNDAC. Los perfiles y permisos de una cuenta se crean por el flujo de registro. Importar no envía correos.
