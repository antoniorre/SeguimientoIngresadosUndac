"""Correo SMTP local o HTTPS para servicios que bloquean puertos SMTP."""
from flask import current_app
import requests


def configured():
    config = current_app.config
    if not config.get('MAIL_DEFAULT_SENDER'):
        return False
    return bool(config.get('BREVO_API_KEY')) if config['MAIL_PROVIDER'] == 'brevo' else bool(config.get('MAIL_SERVER'))


def send(message, smtp_mail):
    config = current_app.config
    if config['MAIL_PROVIDER'] == 'smtp':
        return smtp_mail.send(message)
    if config['MAIL_PROVIDER'] != 'brevo' or not configured():
        raise RuntimeError('Configura el proveedor de correo.')
    payload = {'sender': {'email': config['MAIL_DEFAULT_SENDER'], 'name': 'Seguimiento UNDAC'},
               'to': [{'email': recipient} for recipient in message.recipients], 'subject': message.subject}
    payload['htmlContent' if message.html else 'textContent'] = message.html or message.body
    response = requests.post('https://api.brevo.com/v3/smtp/email',
        headers={'api-key': config['BREVO_API_KEY'], 'accept': 'application/json'},
        json=payload, timeout=(5, 15), allow_redirects=False)
    if response.status_code != 201:
        # El cuerpo remoto puede contener destinatarios; no registrarlo.
        raise RuntimeError('El proveedor de correo no aceptó el envío.')
