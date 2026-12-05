> Actualización de seguridad: consulta DESPLIEGUE_SEGURO.md. El flujo de códigos por correo ya está incluido, pero su envío real y Docker siguen pendientes de configuración/verificación. La contraseña inicial requiere cambio.

# Funciones del diagrama

| Perfil | Funciones disponibles |
|---|---|
| Visitante | Noticias, bolsa laboral y avisos públicos. |
| Estudiante | Registro por código, perfil, formación continua y confirmación de actualización. |
| Egresado | Perfil, empleos, sugerir empresa, formación, certificados, CV PDF y encuestas. |
| Secretario | Buscar y consultar egresados, exportar Excel/CSV e informe institucional PDF. |
| Coordinador | Panel e informes según ámbito, empresas, ofertas y encuestas según permisos existentes. |
| Administrador | Gestión de personal y otros administradores, padrón editable, revisión del seguimiento y avisos con enlace modificable. |

## Alcance

El padrón importado es un registro administrativo separado: no genera cuentas ni completa automáticamente los perfiles de Egresados. El registro de una persona continúa por la consulta UNDAC. AL/EG no constituye prueba de control de identidad; falta incorporar verificación por correo institucional. La recuperación de contraseña requiere configurar SMTP.

Consulta ACCESO_ADMIN.md para entrar y cargar datos, y REVISION.md para las pruebas y pendientes. La configuración Docker está incluida, pero no se pudo validar el motor Docker en este equipo.
