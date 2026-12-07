"""Configura Brevo por HTTPS en el .env local sin mostrar la API key.

Ejecuta este asistente en la carpeta del proyecto. La clave se solicita
oculta y nunca se imprime ni se envía al chat.
"""
from getpass import getpass
from pathlib import Path

from dotenv import set_key
from email_validator import validate_email


def main():
    target = Path(__file__).resolve().parent / '.env'
    if not target.is_file():
        raise SystemExit('Primero ejecuta setup.ps1 para generar .env.')

    sender = input('Remitente verificado [aroblesm@undac.edu.pe]: ').strip()
    sender = sender or 'aroblesm@undac.edu.pe'
    sender = validate_email(sender, check_deliverability=False).normalized
    if sender.rsplit('@', 1)[-1].lower() != 'undac.edu.pe':
        raise SystemExit('El remitente debe pertenecer a undac.edu.pe.')

    key = getpass('API key de Brevo (no se muestra): ').strip()
    if not key or any(char in key for char in '\r\n'):
        raise SystemExit('La API key es obligatoria y no puede contener saltos de línea.')
    if not key.startswith('xkeysib-') or len(key) < 40:
        raise SystemExit('La clave no parece una API key de Brevo completa. Pégala otra vez sin espacios.')

    values = {
        'MAIL_PROVIDER': 'brevo',
        'BREVO_API_KEY': key,
        'MAIL_DEFAULT_SENDER': sender,
        'REQUIRE_EMAIL_VERIFICATION': 'true',
    }
    for name, value in values.items():
        set_key(str(target), name, value, quote_mode='auto')

    print('Brevo quedó configurado en .env. La API se usará por HTTPS.')
    print('Reinicia la aplicación con: docker compose up -d --force-recreate flask node')
    print('No compartas .env ni la API key.')


if __name__ == '__main__':
    main()
