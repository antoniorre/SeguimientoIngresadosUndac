from flask import request, abort, session, redirect, url_for
from flask_login import current_user, logout_user
from urllib.parse import urlsplit

def install_security(app):
    @app.before_request
    def validate_session():
        if current_user.is_authenticated:
            if current_user.correo == 'admin@undac.edu.pe' and current_user.contrasena_hash == '$2b$12$O8GSHGBqul//NsWhW6MPZebaQcwJURen473Rkwtr5XEvrvENpIaP6' and request.endpoint not in ('auth.cambiar_contrasena','auth.logout','static'):
                return redirect(url_for('auth.cambiar_contrasena'))
            if current_user.estado != 'activo' or (current_user.personal and current_user.personal.estado != 'activo'):
                logout_user()
                session.clear()
                abort(403)
        if request.method in ('POST', 'PUT', 'PATCH'):
            for key, value in request.form.items():
                if key in ('linkedin', 'facebook', 'tiktok', 'sitio_web', 'url_credencial', 'url_original') and value.strip():
                    url = urlsplit(value.strip())
                    if url.scheme not in ('http', 'https') or not url.netloc:
                        abort(400, description='El enlace debe comenzar con https:// o http://.')

    @app.after_request
    def headers(response):
        if app.config['SESSION_COOKIE_SECURE']:
            response.headers['Strict-Transport-Security'] = 'max-age=31536000'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        response.headers['Content-Security-Policy'] = "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        if current_user.is_authenticated or request.path.startswith(('/login', '/restablecer', '/crear-cuenta', '/confirmar-correo')):
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.get('/healthz')
    def health():
        from app.extensions import db
        from sqlalchemy import text
        try:
            db.session.execute(text('SELECT 1'))
            return {'status': 'ok'}
        except Exception:
            db.session.rollback()
            return {'status': 'unavailable'}, 503
