# app/auth/routes.py
from flask import current_app, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from app.auth import auth
from app.auth.forms import LoginForm, PersonalLoginForm, VerificarForm, CompletarRegistroForm, CambiarContrasenaForm
from app.extensions import db, bcrypt, mail
from app.models import Usuarios, Egresados, Roles, UsuarioRoles, Personal, Estudiantes
from app.helpers import consultar_api, datos_api_a_egresado, resolver_curricula
from datetime import datetime, timedelta, date
from flask_mail import Message
import secrets
import hashlib


def url_destino_rol(id_rol):
    """Decide a dónde redirigir según el rol con el que se inició sesión."""
    from app.accounts import approved
    rol = db.session.get(Roles, id_rol) if id_rol else None
    if rol and rol.nombre == 'secretario':
        return url_for('accounts.requests_list')
    if rol and rol.nombre not in ('miembro', 'estudiante', 'egresado'):
        return url_for('admin.dashboard')
    return url_for('accounts.home')


@auth.route('/login-personal', methods=['GET', 'POST'], endpoint='login_personal')
@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_destino_rol(session.get('rol_activo')))

    personal_login = request.endpoint == 'auth.login_personal'
    form = PersonalLoginForm() if personal_login else LoginForm()
    # Cargar todos los roles existentes como opciones (egresado primero, por defecto)
    if personal_login:
        todos_roles = Roles.query.filter(Roles.nombre.in_(['administrador', 'secretario', 'coordinador'])).order_by(Roles.nombre).all()
        form.rol.choices = [(str(r.id_rol), r.nombre.replace('_', ' ').title()) for r in todos_roles]

    if form.validate_on_submit():
        if personal_login:
            usuario = Usuarios.query.filter(Usuarios.correo == form.identificador.data.strip(), Usuarios.id_personal.isnot(None)).first()
        else:
            from app.accounts import AccountProfile
            identifier = form.identificador.data.strip().lower()
            usuario = Usuarios.query.outerjoin(Egresados, Usuarios.id_egresado == Egresados.id_egresado).outerjoin(Estudiantes, Estudiantes.id_usuario == Usuarios.id_usuario).outerjoin(AccountProfile, AccountProfile.user_id == Usuarios.id_usuario).filter(Usuarios.id_personal.is_(None), db.or_(db.func.lower(Usuarios.correo) == identifier, AccountProfile.username == identifier, Egresados.codigo_universitario == identifier, Estudiantes.codigo_universitario == identifier)).first()

        if usuario and usuario.estado == 'activo' and bcrypt.check_password_hash(usuario.contrasena_hash, form.contrasena.data):

            if usuario.id_personal:
                persona = Personal.query.get(usuario.id_personal)
                if persona and persona.estado != 'activo':
                    flash('Tu cuenta ha sido desactivada. Contacta al administrador.', 'danger')
                    return render_template('auth/login.html', form=form, personal_login=personal_login)

            if personal_login:
                id_rol_elegido = int(form.rol.data)
            else:
                from app.accounts import approved
                # Las cuentas nuevas usan el rol estudiante. Conservamos
                # compatibilidad con cuentas antiguas que tenían miembro o
                # un registro académico en la tabla estudiantes.
                nombre_rol = 'egresado' if approved(usuario) else ('estudiante' if (usuario.tiene_rol('estudiante') or usuario.tiene_rol('miembro') or usuario.es_estudiante()) else 'egresado')
                rol_academico = next((r for r in usuario.roles if r.nombre == nombre_rol), None)
                if not rol_academico and nombre_rol == 'estudiante':
                    rol_academico = next((r for r in usuario.roles if r.nombre == 'miembro'), None)
                id_rol_elegido = rol_academico.id_rol if rol_academico else None
            ids_del_usuario = [r.id_rol for r in usuario.roles]

            if id_rol_elegido not in ids_del_usuario:
                flash('Tu cuenta no tiene ese rol asignado.', 'warning')
                return render_template('auth/login.html', form=form, personal_login=personal_login)

            # El código se solicita únicamente en el primer acceso de una
            # cuenta de personal. Después de confirmar, ultimo_acceso queda
            # registrado y los siguientes ingresos usan solo la contraseña.
            if personal_login and current_app.config.get('REQUIRE_EMAIL_VERIFICATION') and not usuario.ultimo_acceso:
                from app.auth.email_check import begin
                if begin(usuario.correo, 'staff', {'user':usuario.id_usuario,'role':id_rol_elegido}):
                    return redirect(url_for('auth.confirm_email'))
                return render_template('auth/login.html', form=form, personal_login=personal_login)
            session.clear()
            session.permanent = True
            login_user(usuario)
            session['rol_activo'] = id_rol_elegido
            usuario.ultimo_acceso = datetime.utcnow()
            db.session.commit()

            return redirect(url_destino_rol(id_rol_elegido))

        flash('Código/correo o contraseña incorrectos. Si aún no tienes cuenta, regístrate primero.', 'danger')

    return render_template('auth/login.html', form=form, personal_login=personal_login)


@auth.route('/verificar', methods=['GET', 'POST'])
def verificar():
    return redirect(url_for('accounts.start'))

@auth.route('/registro', methods=['GET', 'POST'])
def registro():
    return redirect(url_for('accounts.start'))


@auth.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    session.clear()
    flash('Sesión cerrada correctamente.', 'info')
    return redirect(url_for('auth.login'))


@auth.route('/cambiar-contrasena', methods=['GET', 'POST'])
@login_required
def cambiar_contrasena():
    form = CambiarContrasenaForm()
    if form.validate_on_submit():

        if not bcrypt.check_password_hash(current_user.contrasena_hash, form.contrasena_actual.data):
            flash('La contraseña actual es incorrecta.', 'danger')
            return render_template('auth/cambiar_contrasena.html', form=form)

        if bcrypt.check_password_hash(current_user.contrasena_hash, form.nueva.data):
            flash('La nueva contraseña debe ser distinta de la actual.', 'warning')
            return render_template('auth/cambiar_contrasena.html', form=form)
        current_user.contrasena_hash = bcrypt.generate_password_hash(form.nueva.data).decode('utf-8')
        usuario_profile = current_user.account_profile
        if usuario_profile: usuario_profile.must_change_password = False
        current_user.ultimo_cambio_password = datetime.utcnow()
        db.session.commit()
        flash('Contraseña actualizada correctamente.', 'success')
        return redirect(url_destino_rol(session.get('rol_activo')))

    return render_template('auth/cambiar_contrasena.html', form=form)


# ==============================================
# RECUPERACIÓN DE CONTRASEÑA
# ==============================================
@auth.route('/recuperar-contrasena', methods=['GET', 'POST'])
def recuperar_contrasena():
    if current_user.is_authenticated:
        return redirect(url_for('public.index'))

    if request.method == 'POST':
        correo  = request.form.get('correo', '').strip()
        usuario = Usuarios.query.filter_by(correo=correo).first()

        flash('Si ese correo está registrado, recibirás un enlace en breve.', 'info')

        if usuario:
            token     = secrets.token_urlsafe(32)
            expira_en = datetime.utcnow() + timedelta(minutes=30)

            usuario.token_recuperacion = hashlib.sha256(token.encode()).hexdigest()
            usuario.token_expiracion   = expira_en
            db.session.commit()

            enlace = url_for('auth.restablecer_contrasena', token=token, _external=True)
            msg = Message(
                subject='Recuperación de contraseña — Egresados UNDAC',
                recipients=[correo]
            )
            msg.html = f'''
            <div style="font-family:Segoe UI,sans-serif;max-width:480px;margin:0 auto;">
                <div style="background:#003876;padding:24px;text-align:center;border-radius:12px 12px 0 0;">
                    <h2 style="color:#fff;margin:0;font-size:1.2rem;">Sistema de Egresados UNDAC</h2>
                    <p style="color:rgba(255,255,255,.75);margin:6px 0 0;font-size:.85rem;">
                        Escuela de Sistemas y Computación
                    </p>
                </div>
                <div style="background:#fff;padding:28px;border:1px solid #e5e7eb;border-radius:0 0 12px 12px;">
                    <p style="color:#374151;">Recibimos una solicitud para restablecer tu contraseña.</p>
                    <p style="color:#374151;">Haz clic en el botón para crear una nueva:</p>
                    <div style="text-align:center;margin:24px 0;">
                        <a href="{enlace}" style="background:#003876;color:#fff;padding:12px 28px;
                           border-radius:8px;text-decoration:none;font-weight:700;">
                            Restablecer contraseña
                        </a>
                    </div>
                    <p style="color:#6b7280;font-size:.82rem;">
                        Este enlace expira en <strong>30 minutos</strong>.<br>
                        Si no solicitaste esto, ignora este correo.
                    </p>
                </div>
            </div>
            '''
            try:
                from app.mail_delivery import send
                send(msg, mail)
            except Exception:
                pass

        return redirect(url_for('auth.login'))

    return render_template('auth/recuperar_contrasena.html')


@auth.route('/restablecer-contrasena/<token>', methods=['GET', 'POST'])
def restablecer_contrasena(token):
    if current_user.is_authenticated:
        return redirect(url_for('public.index'))

    usuario = Usuarios.query.filter_by(token_recuperacion=hashlib.sha256(token.encode()).hexdigest()).first()

    if not usuario or not usuario.token_expiracion or usuario.token_expiracion < datetime.utcnow():
        flash('El enlace no es válido o ya expiró. Solicita uno nuevo.', 'danger')
        return redirect(url_for('auth.recuperar_contrasena'))

    if request.method == 'POST':
        nueva     = request.form.get('contrasena', '').strip()
        confirmar = request.form.get('confirmar', '').strip()

        if len(nueva) < 12 or len(nueva.encode()) > 72:
            flash('La contraseña debe tener al menos 12 caracteres y como máximo 72 bytes.', 'warning')
            return render_template('auth/restablecer_contrasena.html', token=token)

        if nueva != confirmar:
            flash('Las contraseñas no coinciden.', 'warning')
            return render_template('auth/restablecer_contrasena.html', token=token)

        usuario.contrasena_hash    = bcrypt.generate_password_hash(nueva).decode('utf-8')
        usuario.token_recuperacion = None
        usuario.token_expiracion   = None
        db.session.commit()

        flash('Contraseña actualizada correctamente. Ya puedes iniciar sesión.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/restablecer_contrasena.html', token=token)

@auth.route('/estudiante/perfil')
@login_required
def perfil_estudiante():
    if not current_user.es_estudiante() or current_user.rol_activo_nombre() != 'estudiante':
        from flask import abort
        abort(403)
    return render_template('auth/perfil_estudiante.html', estudiante=current_user.estudiante)

from app.auth import email_check
