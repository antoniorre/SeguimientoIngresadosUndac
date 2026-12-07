# Correo de verificación local con Brevo

La aplicación puede enviar los códigos de registro, acceso del personal y recuperación de contraseña mediante la API HTTPS de Brevo. No usa los puertos SMTP bloqueados por algunos alojamientos y no guarda la API key en el código.

## Configuración única

1. En Brevo abre **Configuración → SMTP & API → API Keys**.
2. Crea una clave nueva con el nombre `seguimiento-undac-local` y cópiala una sola vez a un administrador de contraseñas. No la pegues en el chat ni en GitHub.
3. En PowerShell, dentro de la carpeta del proyecto, ejecuta:

   ```powershell
   python configurar_brevo.py
   ```

   El asistente solicita la clave de forma oculta y la guarda únicamente en `.env`.
   Si Windows no reconoce `python`, abre `.env` con el Bloc de notas y completa
   `BREVO_API_KEY` manualmente; conserva las otras tres variables exactamente como
   aparecen abajo.
4. Reinicia Flask y el proxy Node para que lean el nuevo entorno:

   ```powershell
   docker compose up -d --force-recreate flask node
   ```

5. Abre `http://localhost:3000/crear-cuenta` y solicita un código con un correo institucional real. El mensaje debe llegar desde `aroblesm@undac.edu.pe`.

## Variables que quedan en `.env`

```dotenv
MAIL_PROVIDER=brevo
BREVO_API_KEY=(secreto local)
MAIL_DEFAULT_SENDER=aroblesm@undac.edu.pe
REQUIRE_EMAIL_VERIFICATION=true
```

No subas `.env`, no lo incluyas en un ZIP de entrega y no imprimas su contenido en la terminal. Si una API key se expone, revócala en Brevo y crea otra.

## Si aparece “el envío de códigos aún no está configurado”

- Comprueba que ejecutaste el asistente desde la carpeta que contiene `compose.yaml`.
- Ejecuta `docker compose exec flask printenv MAIL_PROVIDER` y verifica que muestre `brevo`.
- No muestres la clave; comprueba solo que exista con `docker compose exec flask sh -c 'test -n "$BREVO_API_KEY"'`.
- Revisa `docker compose logs --tail 80 flask`. La aplicación no registra la clave ni el contenido de la respuesta remota.

La API usa `POST https://api.brevo.com/v3/smtp/email` con timeout y sin seguir redirecciones. Brevo debe tener el remitente verificado; no es necesario cambiar el DNS institucional para la prueba local, aunque DKIM/DMARC mejora la entregabilidad en producción.
