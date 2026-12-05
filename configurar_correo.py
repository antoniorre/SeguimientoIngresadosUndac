"""Configuración interactiva local. No enviar contraseñas por chat."""
from pathlib import Path
from getpass import getpass
from dotenv import set_key
from email_validator import validate_email

def main():
    target=Path(__file__).resolve().parent/'.env'
    if not target.is_file(): raise SystemExit('Primero ejecuta setup.ps1 para generar .env.')
    print('Introduce los datos SMTP autorizados por quien administra el buzón UNDAC.')
    print('Este asistente usa STARTTLS. No prueba ni envía correos automáticamente.')
    host=input('Servidor SMTP: ').strip()
    port=input('Puerto STARTTLS [587]: ').strip() or '587'
    sender=input('Remitente [aroblesm@undac.edu.pe]: ').strip() or 'aroblesm@undac.edu.pe'
    sender=validate_email(sender,check_deliverability=False).normalized
    if sender.rsplit('@',1)[-1].lower()!='undac.edu.pe': raise SystemExit('Usa un remitente institucional autorizado.')
    username=input('Usuario SMTP ['+sender+']: ').strip() or sender
    password=getpass('Credencial SMTP autorizada (no se muestra): ')
    if not host or not port.isdigit() or not 1<=int(port)<=65535 or not password: raise SystemExit('Datos incompletos.')
    values={'MAIL_SERVER':host,'MAIL_PORT':port,'MAIL_DEFAULT_SENDER':sender,'MAIL_USERNAME':username,'MAIL_PASSWORD':password}
    if any('\n' in v or '\r' in v for v in values.values()): raise SystemExit('No se admiten saltos de línea.')
    for key,val in values.items(): set_key(str(target),key,val,quote_mode='always')
    print('Configuración guardada en .env. No compartas este archivo.')
    print('Aplica el cambio con: docker compose up -d --force-recreate flask node')
    print('Después solicita un código con tu correo real y comprueba su recepción.')
if __name__=='__main__': main()
