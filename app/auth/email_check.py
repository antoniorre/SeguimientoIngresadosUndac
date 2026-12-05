import secrets, hmac, hashlib
from datetime import datetime, timedelta
from flask import current_app, session, render_template, request, redirect, url_for, flash, abort
from flask_mail import Message
from flask_login import login_user
from app.extensions import db, mail
from app.models import EmailChallenge, Usuarios
from app.auth import auth

def digest(token, code):
    return hmac.new(current_app.config['SECRET_KEY'].encode(), (token+code).encode(), hashlib.sha256).hexdigest()

def begin(email, purpose, payload):
    if not current_app.config.get('MAIL_SERVER') or not current_app.config.get('MAIL_DEFAULT_SENDER'):
        flash('El envío de códigos aún no está configurado. Contacta al administrador.', 'danger')
        return False
    token=secrets.token_urlsafe(32);code=f'{secrets.randbelow(1000000):06d}'
    challenge=EmailChallenge(id=token,digest=digest(token,code),expires=datetime.utcnow()+timedelta(minutes=10))
    db.session.add(challenge);db.session.commit()
    try:
        mail.send(Message('Código de acceso — Seguimiento UNDAC', recipients=[email], body=f'Tu código es {code}. Vence en 10 minutos. No lo compartas.'))
    except Exception:
        challenge.consumed=True;db.session.commit()
        flash('No se pudo enviar el código. Intenta más tarde.', 'danger');return False
    previous=session.get('email_check',{}).get('token')
    if previous:
        EmailChallenge.query.filter_by(id=previous).update({'consumed':True});db.session.commit()
    session['email_check']={'token':token,'purpose':purpose,'payload':payload}
    return True

@auth.route('/confirmar-correo', methods=['GET','POST'])
def confirm_email():
    pending=session.get('email_check')
    if not pending:return redirect(url_for('auth.login'))
    token=pending['token']
    if request.method=='POST':
        now=datetime.utcnow()
        # Atomic attempt reservation: concurrent requests share the same five-attempt limit.
        changed=EmailChallenge.query.filter_by(id=token,consumed=False).filter(EmailChallenge.expires>now,EmailChallenge.attempts<5).update({EmailChallenge.attempts:EmailChallenge.attempts+1},synchronize_session=False)
        db.session.commit()
        record=db.session.get(EmailChallenge,token)
        if not changed:
            session.pop('email_check',None);flash('El código venció o agotó sus intentos. Inicia nuevamente.', 'warning');return redirect(url_for('auth.login'))
        if hmac.compare_digest(record.digest,digest(token,request.form.get('codigo',''))):
            consumed=EmailChallenge.query.filter_by(id=token,consumed=False).update({'consumed':True},synchronize_session=False);db.session.commit()
            if not consumed:abort(400)
            session.pop('email_check',None)
            if pending['purpose']=='onboarding':
                from app.accounts import RegistrationDraft
                draft=db.session.get(RegistrationDraft,pending['payload'].get('draft',''))
                if not draft or draft.id != session.get('registration_id') or draft.consumed or draft.expires_at<=now: abort(400)
                draft.verified_at=now;db.session.commit()
                return redirect(url_for('accounts.wizard',step=1))
            if pending['purpose']=='existing_account':
                from flask_login import current_user
                from app.accounts import AccountProfile, institutional
                payload=pending['payload']
                if not current_user.is_authenticated or current_user.id_usuario!=payload['user'] or institutional(current_user.correo)!=payload['email']: abort(403)
                profile=current_user.account_profile
                if not profile:
                    person=current_user.egresado or current_user.estudiante
                    profile=AccountProfile(user_id=current_user.id_usuario,names=getattr(person,'nombres','Usuario'),surnames=getattr(person,'apellidos',None) or getattr(person,'apellido_paterno','Registrado'))
                    db.session.add(profile)
                profile.verified_at=now;db.session.commit()
                flash('Correo institucional verificado.','success')
                return redirect(url_for('accounts.home'))
            if pending['purpose']!='staff': abort(400)
            payload=pending['payload'];user=db.session.get(Usuarios,payload['user'])
            if not user or user.estado!='activo' or not user.personal or user.personal.estado!='activo' or payload['role'] not in [r.id_rol for r in user.roles]:abort(403)
            session.clear();session.permanent=True;login_user(user);session['rol_activo']=payload['role']
            user.ultimo_acceso=datetime.utcnow();db.session.commit()
            from app.auth.routes import url_destino_rol
            return redirect(url_destino_rol(payload['role']))
        flash('Código incorrecto. Dispones de cinco intentos por envío.', 'danger')
    return render_template('auth/confirmar_correo.html')
