# app/__init__.py
from flask import Flask, render_template
from config import Config
from app.extensions import db, login_manager, bcrypt, mail


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    if app.config['SESSION_COOKIE_SECURE']:
        from werkzeug.middleware.proxy_fix import ProxyFix
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=0, x_proto=1, x_host=0, x_port=0, x_prefix=0)

    if not app.config['SECRET_KEY'] or len(app.config['SECRET_KEY']) < 32:
        raise RuntimeError('Configura SECRET_KEY con al menos 32 caracteres.')
    from flask_wtf.csrf import CSRFProtect
    CSRFProtect(app)
    from app.security import install_security
    install_security(app)
    from app.commands import register_commands
    register_commands(app)
    # Inicializar extensiones
    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    mail.init_app(app)

    # Registrar blueprints
    from app.auth import auth
    from app.egresado import egresado
    from app.admin import admin
    from app.public import public

    app.register_blueprint(auth)
    app.register_blueprint(egresado)
    app.register_blueprint(admin)
    app.register_blueprint(public)
    from app.seguimiento import seguimiento
    app.register_blueprint(seguimiento)
    from app.accounts import install_accounts
    install_accounts(app)

    # Manejo de errores personalizados
    @app.errorhandler(404)
    def pagina_no_encontrada(e):
        return render_template('errores/404.html'), 404

    @app.errorhandler(500)
    def error_servidor(e):
        return render_template('errores/500.html'), 500

    # Filtro para formatear fechas
    @app.template_filter('format_date')
    def format_date(value):
        if not value:
            return 'Fecha no disponible'
        try:
            from datetime import datetime
            fecha = datetime.fromisoformat(value.replace('Z', '+00:00'))
            return fecha.strftime('%d/%m/%Y')
        except Exception:
            return value

    return app