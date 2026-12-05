> Actualización de seguridad: consulta DESPLIEGUE_SEGURO.md. El flujo de códigos por correo ya está incluido, pero su envío real y Docker siguen pendientes de configuración/verificación. La contraseña inicial requiere cambio.

# Revisión de la versión — 15/09/2026

## Resultado verificado

22 pruebas Python aprobadas, más una prueba integrada Node.js. Se compilaron todas las plantillas. Se comprobó la carga de los paneles existentes de administración, egresados, empresas, ofertas, personal y encuestas. Las pruebas usan SQLite y datos ficticios.

Cobertura funcional y de seguridad:

- Registro AL, creación de contraseña, acceso con código y permisos asignados automáticamente.
- Acceso de egresado y rechazo de identificadores inválidos.
- Protección CSRF, logout mediante POST, rechazo de archivos disfrazados como imágenes.
- Paginación de noticias y respuesta controlada a un fallo del servicio.
- Importación XLSX: vista previa sin escritura, confirmación, conservación de ceros iniciales, rechazo de fórmulas y protección contra confirmación duplicada.
- Restricción de administración a administradores; formación vinculada a su propietario.
- Revisión de formación y protección contra eliminación de registros verificados.
- Avisos limitados por audiencia y fecha; rechazo de enlaces javascript.
- Proxy Node: cookies y POST, limpieza de cabeceras reenviadas, métodos permitidos y límite de intentos.

Revisión visual: portada con imagen y adaptación al panel del navegador; botón de accesibilidad visible. La interacción de cada ajuste de accesibilidad no pudo terminarse mientras el usuario operaba esa ventana. No se certifica conformidad WCAG.

## Administración e importación verificadas

- Acceso local con el administrador solicitado y conservación de una contraseña cambiada al volver a ejecutar el instalador.
- Creación de otros administradores y rechazo de esa operación para UTSAG.
- Importación XLSX/XLS/CSV con corrección editable antes de guardar.
- Secretario con acceso a consulta/exportación y sin gestión de personal.
- Informe PDF incluso sin datos; exportaciones Excel y CSV con protección frente a fórmulas en texto.
- Comprobación HTTP del administrador real: panel, creación de personal, padrón, cambio de contraseña, PDF y ambas exportaciones respondieron correctamente.

## Correcciones adicionales de integridad

Los títulos añadidos por un usuario se identifican como DECLARADO_POR_USUARIO, no como comprobaciones de SUNEDU. Los certificados añadidos por el usuario son externos. En las encuestas se valida que cada opción pertenezca a su pregunta y se rechazan números no finitos. Esas correcciones se revisaron en código; no se cubrieron todos sus casos mediante pruebas específicas.

## Pendientes antes de producción

1. Verificación por código al correo institucional y configuración del envío de correo. Código/DNI no es autenticación suficiente para acreditar identidad.
2. Construcción y prueba completa en Docker/MySQL. Esta sesión obtuvo denegación al conectar con el motor Docker; no se comprobó el SQL ejecutándose en MySQL.
3. Respaldo e importación supervisada de la base real. El SQL original incluía DROP DATABASE; no se ejecutó contra datos existentes.
4. HTTPS y cookies Secure para exposición externa, control de retención de datos/importaciones y respaldo periódico.
5. Fijar las versiones de dependencias después de validar la imagen y revisar sus vulnerabilidades. La revisión actual no es una auditoría exhaustiva.
6. Sincronización controlada de cambios AL→EG y verificación oficial de títulos/credenciales. La marca administrativa “verificado” depende de una revisión humana.
7. Los paneles de esta entrega muestran hasta 200 formaciones/avisos recientes y 100 registros del padrón. Para un despliegue grande deben añadirse paginación y filtros completos.

## Funciones siguientes recomendadas

- Recordatorios optativos por correo para actualizar información cada semestre, una vez configurado SMTP y el consentimiento.
- Seguimiento de empleabilidad: tiempo hasta el primer empleo, relación con la carrera y continuidad laboral, con métricas agregadas.
- Historial de contacto y tutoría, consentimiento y preferencias de comunicación.
- Exportación de reportes filtrados por promoción y programa; indicadores de formación verificada y perfiles incompletos.
- Registro de inscripciones a actividades y confirmación de lectura de avisos.

Estas recomendaciones no se presentan como funciones ya implementadas.
