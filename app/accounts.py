"""Registro básico con correo verificado y habilitación manual de egresados."""
import re
import secrets
import hashlib
from datetime import datetime, timedelta, date
from functools import wraps
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for, current_app
from flask_login import current_user, login_required
from email_validator import validate_email, EmailNotValidError
from sqlalchemy.exc import IntegrityError
from app.extensions import db, bcrypt
from app.models import Usuarios, Roles, UsuarioRoles, Egresados, Estudiantes, Curriculas, AuditoriaSeguimiento

accounts = Blueprint('accounts', __name__)
TERMS_VERSION = '2026-12-04'

class AccountProfile(db.Model):
    __tablename__ = 'account_profiles'
    user_id = db.Column(db.Integer, db.ForeignKey('usuarios.id_usuario'), primary_key=True)
    username = db.Column(db.String(40), unique=True)
    names = db.Column(db.String(100), nullable=False)
    surnames = db.Column(db.String(160), nullable=False)
    verified_at = db.Column(db.DateTime)
    terms_version = db.Column(db.String(20))
    terms_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    must_change_password = db.Column(db.Boolean, default=False, nullable=False)
    user = db.relationship(Usuarios, backref=db.backref('account_profile', uselist=False))

class RegistrationDraft(db.Model):
    __tablename__ = 'registration_drafts'
    id = db.Column(db.String(64), primary_key=True)
    email = db.Column(db.String(150), nullable=False)
    verified_at = db.Column(db.DateTime)
    expires_at = db.Column(db.DateTime, nullable=False)
    step = db.Column(db.Integer, nullable=False, default=1)
    names = db.Column(db.String(100))
    surnames = db.Column(db.String(160))
    username = db.Column(db.String(40))
    password_hash = db.Column(db.String(255))
    terms_version = db.Column(db.String(20))
    terms_at = db.Column(db.DateTime)
    consumed = db.Column(db.Boolean, nullable=False, default=False)

class MailThrottle(db.Model):
    __tablename__ = 'mail_throttle'
    key = db.Column(db.String(64), primary_key=True)
    until = db.Column(db.DateTime, nullable=False)
    count = db.Column(db.Integer, nullable=False, default=0)
    last = db.Column(db.DateTime, nullable=False)

class GraduateRequest(db.Model):
    __tablename__ = 'graduate_access_requests'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('usuarios.id_usuario'), nullable=False, unique=True)
    code = db.Column(db.String(10), nullable=False)
    dni = db.Column(db.String(15), nullable=False)
    birth_year = db.Column(db.Integer, nullable=False)
    entry_year = db.Column(db.Integer, nullable=False)
    graduation_year = db.Column(db.Integer, nullable=False)
    faculty = db.Column(db.String(200), nullable=False)
    program = db.Column(db.String(200), nullable=False)
    graduate_id = db.Column(db.String(100))
    status = db.Column(db.String(20), nullable=False, default='pendiente')
    requested_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    reviewed_at = db.Column(db.DateTime)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('usuarios.id_usuario'))
    reason = db.Column(db.String(1000))
    reference = db.Column(db.String(300))
    user = db.relationship(Usuarios, foreign_keys=[user_id], backref=db.backref('graduate_request', uselist=False))
    reviewer = db.relationship(Usuarios, foreign_keys=[reviewer_id])

class AccessDecision(db.Model):
    __tablename__ = 'graduate_access_decisions'
    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey('graduate_access_requests.id'), nullable=False)
    actor_id = db.Column(db.Integer, db.ForeignKey('usuarios.id_usuario'), nullable=False)
    action = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.String(1000), nullable=False)
    reference = db.Column(db.String(300))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

def staff(user=None):
    user = user or current_user
    return user.is_authenticated and user.estado == 'activo' and bool(user.personal) and user.personal.estado == 'activo' and user.rol_activo_nombre() in ('administrador','secretario','coordinador')

def verified(user=None):
    user = user or current_user
    return user.is_authenticated and user.estado == 'activo' and bool(user.account_profile and user.account_profile.verified_at)

def approved(user=None):
    user = user or current_user
    return verified(user) and bool(user.graduate_request and user.graduate_request.status == 'aprobada' and user.id_egresado and user.tiene_rol('egresado'))

def institutional(value):
    try:
        email = validate_email(value.strip(), check_deliverability=False).normalized.lower()
    except (EmailNotValidError, AttributeError):
        raise ValueError('Escribe un correo electrónico válido.')
    if len(email)>150:
        raise ValueError('El correo no puede superar 150 caracteres.')
    return email

def value(name, maximum):
    v=request.form.get(name,'').strip()
    if not v or len(v)>maximum: raise ValueError(f'Completa {name.replace("_"," ")} (máximo {maximum} caracteres).')
    return v

def reserve_mail(email):
    """Límite persistente por dirección; reserva atómica incluso con varios workers."""
    now=datetime.utcnow();key=hashlib.sha256(email.lower().encode()).hexdigest()
    row=db.session.get(MailThrottle,key)
    if row is None:
        try:
            db.session.add(MailThrottle(key=key,until=now+timedelta(hours=1),count=1,last=now));db.session.commit();return True
        except IntegrityError: db.session.rollback()
    changed=MailThrottle.query.filter_by(key=key).filter(MailThrottle.until<=now).update({'until':now+timedelta(hours=1),'count':0},synchronize_session=False)
    changed=MailThrottle.query.filter_by(key=key).filter(MailThrottle.count<5,MailThrottle.last<=now-timedelta(seconds=60)).update({'count':MailThrottle.count+1,'last':now},synchronize_session=False)
    db.session.commit()
    if not changed: flash('Espera un minuto antes de reenviar. Máximo cinco envíos por hora.','warning')
    return bool(changed)

def send_draft(draft):
    from app.auth.email_check import begin
    if not reserve_mail(draft.email): return False
    return begin(draft.email,'onboarding',{'draft':draft.id})

@accounts.route('/crear-cuenta',methods=['GET','POST'])
def start():
    if current_user.is_authenticated: return redirect(url_for('accounts.home'))
    if request.method=='POST':
        try:
            email=institutional(value('correo',150))
            if Usuarios.query.filter(db.func.lower(Usuarios.correo)==email).first():
                flash('Si ya tienes una cuenta, inicia sesión o recupera tu contraseña.','info')
                return redirect(url_for('auth.login'))
            draft=RegistrationDraft(id=secrets.token_urlsafe(32),email=email,expires_at=datetime.utcnow()+timedelta(minutes=40))
            db.session.add(draft);db.session.commit()
            session.pop('registration_id',None)
            if send_draft(draft):
                session['registration_id']=draft.id
                return redirect(url_for('auth.confirm_email'))
        except ValueError as e: flash(str(e),'danger')
    return render_template('accounts/start.html')

def draft_for_session(verified_required=True):
    draft=db.session.get(RegistrationDraft,session.get('registration_id',''))
    if not draft or draft.consumed or draft.expires_at<=datetime.utcnow(): return None
    if verified_required and not draft.verified_at: return None
    return draft

@accounts.post('/crear-cuenta/reenviar')
def resend():
    if current_user.is_authenticated: return redirect(url_for('accounts.home'))
    draft=draft_for_session(False)
    if not draft: return redirect(url_for('accounts.start'))
    if draft.verified_at: return redirect(url_for('accounts.wizard',step=draft.step))
    send_draft(draft)
    return redirect(url_for('auth.confirm_email'))

@accounts.route('/crear-cuenta/paso/<int:step>',methods=['GET','POST'])
def wizard(step):
    if current_user.is_authenticated: return redirect(url_for('accounts.home'))
    draft=draft_for_session()
    if not draft: return redirect(url_for('accounts.start'))
    if step not in range(1,5) or step>draft.step: return redirect(url_for('accounts.wizard',step=draft.step))
    if request.method=='POST':
        try:
            if step==1:
                draft.names=value('nombres',100);draft.surnames=value('apellidos',160);draft.step=2
            elif step==2:
                username=value('usuario',40).lower()
                if not re.fullmatch(r'[a-z][a-z0-9_.]{3,39}',username): raise ValueError('Usuario: de 4 a 40 letras, números, punto o guion bajo; empieza con una letra.')
                if AccountProfile.query.filter_by(username=username).first(): raise ValueError('El nombre de usuario ya está en uso.')
                password=request.form.get('contrasena','')
                if len(password)<12 or len(password.encode())>72: raise ValueError('La contraseña debe tener al menos 12 caracteres y un máximo de 72 bytes.')
                if password!=request.form.get('confirmar'): raise ValueError('Las contraseñas no coinciden.')
                draft.username=username;draft.password_hash=bcrypt.generate_password_hash(password).decode();draft.terms_version=None;draft.terms_at=None;draft.step=3
            elif step==3:
                if request.form.get('acepto')!='si': raise ValueError('Debes aceptar las condiciones de uso y privacidad para continuar.')
                draft.terms_version=TERMS_VERSION;draft.terms_at=datetime.utcnow();draft.step=4
            else:
                if request.form.get('confirmo')!='si' or not draft.password_hash or draft.terms_version!=TERMS_VERSION or not draft.terms_at: raise ValueError('Revisa y confirma los datos y las condiciones.')
                locked=RegistrationDraft.query.filter_by(id=draft.id,consumed=False,step=4).update({'consumed':True},synchronize_session=False)
                if not locked: db.session.rollback();abort(409)
                role=Roles.query.filter_by(nombre='estudiante').first()
                if not role:
                    role=Roles(nombre='estudiante',descripcion='Estudiante de la comunidad universitaria')
                    db.session.add(role);db.session.flush()
                user=Usuarios(correo=draft.email,contrasena_hash=draft.password_hash,estado='activo')
                db.session.add(user);db.session.flush()
                db.session.add(AccountProfile(user_id=user.id_usuario,username=draft.username,names=draft.names,surnames=draft.surnames,verified_at=draft.verified_at,terms_version=draft.terms_version,terms_at=draft.terms_at))
                db.session.add(UsuarioRoles(id_usuario=user.id_usuario,id_rol=role.id_rol))
                draft.password_hash=None
                db.session.commit();session.pop('registration_id',None)
                flash('Cuenta de estudiante creada. Inicia sesión con tu correo o usuario. El acceso de egresado requiere aprobación de Secretaría.','success')
                return redirect(url_for('auth.login'))
            db.session.commit();return redirect(url_for('accounts.wizard',step=draft.step))
        except IntegrityError:
            db.session.rollback();flash('Ese correo o usuario ya está registrado. Inicia sesión o elige otro usuario.','danger')
        except ValueError as e: db.session.rollback();flash(str(e),'danger')
    return render_template('accounts/wizard.html',draft=draft,step=step,version=TERMS_VERSION)

@accounts.get('/politicas')
def policies(): return render_template('accounts/policies.html',version=TERMS_VERSION)

@accounts.get('/mi-cuenta')
@login_required
def home():
    noticias=[]
    try:
        from app.utils.api_noticias import obtener_noticias_undac, formatear_fecha
        resultado=obtener_noticias_undac(1, per_page=3)
        for item in resultado.get('data',[])[:3]:
            noticias.append({'titulo': item.get('title','Sin título'), 'fecha': formatear_fecha(item.get('created_at')), 'enlace': f"https://undac.edu.pe/noticias/{item.get('slug',item.get('id',''))}"})
    except Exception:
        noticias=[]
    from app.models import AvisoComunidad
    avisos=AvisoComunidad.query.filter(AvisoComunidad.activo.is_(True),db.or_(AvisoComunidad.vence.is_(None),AvisoComunidad.vence>=date.today()),AvisoComunidad.destinatario.in_(['todos','estudiante','egresado'])).order_by(AvisoComunidad.creado.desc()).limit(5).all()
    return render_template('accounts/home.html',profile=current_user.account_profile,application=current_user.graduate_request,approved=approved(),is_staff=staff(),verified=verified(),noticias=noticias,avisos=avisos)

@accounts.post('/mi-cuenta/verificar-correo')
@login_required
def verify_existing():
    from app.auth.email_check import begin
    if verified(): return redirect(url_for('accounts.home'))
    try:
        email=institutional(current_user.correo)
        if reserve_mail(email) and begin(email,'existing_account',{'user':current_user.id_usuario,'email':email}): return redirect(url_for('auth.confirm_email'))
    except ValueError as e: flash(str(e)+' Solicita al administrador la corrección de tu correo registrado.','danger')
    return redirect(url_for('accounts.home'))

@accounts.route('/solicitar-acceso',methods=['GET','POST'])
@login_required
def request_access():
    if not verified(): flash('Confirma primero tu correo institucional.','warning');return redirect(url_for('accounts.home'))
    if staff(): abort(403)
    item=current_user.graduate_request
    if item and item.status in ('pendiente','aprobada'): return redirect(url_for('accounts.home'))
    if request.method=='POST':
        try:
            vals={key:value(key,lim) for key,lim in [('code',10),('dni',15)]}
            if not re.fullmatch(r'\d{10}',vals['code']) or not re.fullmatch(r'\d{8,15}',vals['dni']): raise ValueError('El código debe tener 10 dígitos y el documento de 8 a 15 dígitos.')
            year=date.today().year
            vals.update({key:int(request.form.get(key,'')) for key in ('birth_year','entry_year','graduation_year')})
            if not 1900<=vals['birth_year']<=year-14 or not vals['birth_year']+14<=vals['entry_year']<=vals['graduation_year']<=year: raise ValueError('Revisa los años de nacimiento, ingreso y egreso.')
            if request.form.get('declaracion')!='si': raise ValueError('Debes confirmar la exactitud de tus datos.')
            vals['faculty']=current_app.config.get('SCHOOL_FACULTY_NAME','Facultad de Ingeniería de Sistemas')
            vals['program']=current_app.config.get('SCHOOL_PROGRAM_NAME','Ingeniería de Sistemas y Computación')
            if not item: item=GraduateRequest(user_id=current_user.id_usuario);db.session.add(item)
            else:
                changed=GraduateRequest.query.filter_by(id=item.id,status=item.status).filter(GraduateRequest.status.in_(['rechazada','revocada'])).update({'status':'pendiente'},synchronize_session=False)
                if not changed: db.session.rollback();abort(409)
            for key,val in vals.items(): setattr(item,key,val)
            item.graduate_id=request.form.get('graduate_id','').strip()[:100]
            item.status='pendiente';item.requested_at=datetime.utcnow();item.reviewed_at=None;item.reviewer_id=None;item.reason=None;item.reference=None
            db.session.flush();db.session.add(AccessDecision(request_id=item.id,actor_id=current_user.id_usuario,action='solicitada',reason='El titular solicita revisión documental.'))
            db.session.commit();flash('Solicitud enviada a Secretaría. Puedes consultar aquí su estado y la decisión.','success')
            return redirect(url_for('accounts.home'))
        except IntegrityError: db.session.rollback();flash('Ya existe una solicitud. Revisa el estado en Mi cuenta.','warning')
        except (ValueError,TypeError) as e: db.session.rollback();flash(str(e) if isinstance(e,ValueError) and not str(e).startswith('invalid literal') else 'Completa correctamente los años.','danger')
    return render_template('accounts/request.html',item=item)

def reviewer_only(f):
    @wraps(f)
    @login_required
    def wrapped(*a,**kw):
        if not staff() or current_user.rol_activo_nombre() not in ('secretario','administrador'): abort(403)
        return f(*a,**kw)
    return wrapped

@accounts.get('/secretaria/solicitudes')
@reviewer_only
def requests_list():
    state=request.args.get('estado','pendiente')
    if state not in ('pendiente','aprobada','rechazada','revocada','todas'): state='pendiente'
    query=GraduateRequest.query
    if state!='todas': query=query.filter_by(status=state)
    pages=query.order_by(GraduateRequest.requested_at.desc()).paginate(page=max(1,request.args.get('page',1,type=int)),per_page=25,error_out=False)
    return render_template('accounts/requests.html',pages=pages,state=state)

@accounts.route('/secretaria/solicitudes/<int:rid>',methods=['GET','POST'])
@reviewer_only
def review(rid):
    item=db.session.get(GraduateRequest,rid)
    if not item: abort(404)
    if request.method=='POST':
        try:
            if item.user_id==current_user.id_usuario: abort(403)
            action=request.form.get('decision')
            allowed={'aprobar':'aprobada','rechazar':'rechazada','revocar':'revocada'}
            if action not in allowed: abort(400)
            expected='aprobada' if action=='revocar' else 'pendiente'
            reason=value('motivo',1000)
            reference=value('referencia',300) if action=='aprobar' else request.form.get('referencia','').strip()[:300]
            changed=GraduateRequest.query.filter_by(id=rid,status=expected).update({'status':allowed[action],'reason':reason,'reference':reference,'reviewer_id':current_user.id_usuario,'reviewed_at':datetime.utcnow()},synchronize_session=False)
            if not changed: db.session.rollback();abort(409,description='La solicitud ya fue resuelta. Actualiza la página.')
            if action=='aprobar':
                if not verified(item.user): raise ValueError('El correo de esta cuenta no está verificado o la cuenta está inactiva.')
                if request.form.get('cotejado')!='si': raise ValueError('Confirma el cotejo con un documento o padrón oficial.')
                # Validación adicional contra el padrón/API de la UNDAC. El
                # código se consulta en el servidor; nunca se expone la URL
                # ni la respuesta completa al navegador.
                from app.helpers import API_BASE, consultar_api
                if API_BASE:
                    datos_api = consultar_api(item.code)
                    if not datos_api:
                        raise ValueError('No se pudo validar el código en el API de la UNDAC. Verifica el código e inténtalo nuevamente.')
                    dni_api = str(datos_api.get('Dni', '')).strip()
                    if dni_api and dni_api != item.dni:
                        raise ValueError('El DNI no coincide con el registro oficial de la UNDAC.')
                curriculum_id=request.form.get('curricula','').strip()
                curriculum=db.session.get(Curriculas,int(curriculum_id)) if curriculum_id else None
                if not curriculum:
                    from app.models import Facultades, ProgramasEstudio
                    plan=value('plan_confirmado',50)
                    faculty=Facultades.query.filter_by(nombre=item.faculty).first()
                    if not faculty:
                        faculty=Facultades(nombre=item.faculty);db.session.add(faculty);db.session.flush()
                    program=ProgramasEstudio.query.filter_by(nombre=item.program).first()
                    if program and program.id_facultad!=faculty.id_facultad: raise ValueError('El programa pertenece a otra facultad. Corrige la solicitud antes de aprobar.')
                    if not program:
                        program=ProgramasEstudio(nombre=item.program,id_facultad=faculty.id_facultad);db.session.add(program);db.session.flush()
                    curriculum=Curriculas.query.filter_by(nombre=plan,id_programa=program.id_programa).first()
                    if not curriculum:
                        curriculum=Curriculas(nombre=plan,id_programa=program.id_programa,anio_inicio=item.entry_year);db.session.add(curriculum);db.session.flush()
                profile=item.user.account_profile
                other=Estudiantes.query.filter_by(codigo_universitario=item.code).filter(Estudiantes.id_usuario!=item.user_id).first()
                if other: raise ValueError('Ese código pertenece a otra cuenta de estudiante; resuelve el conflicto antes de aprobar.')
                matches=Egresados.query.filter(db.or_(Egresados.codigo_universitario==item.code,Egresados.dni==item.dni)).all()
                if len(matches)>1: raise ValueError('El código y el documento coinciden con registros diferentes.')
                graduate=matches[0] if matches else None
                if graduate and ((graduate.usuario and graduate.usuario.id_usuario!=item.user_id) or graduate.dni!=item.dni or graduate.codigo_universitario not in (None,'',item.code)): raise ValueError('Hay un registro incompatible o vinculado a otra cuenta; no se modificó.')
                if item.user.id_egresado and (not graduate or item.user.id_egresado!=graduate.id_egresado): raise ValueError('La cuenta ya está vinculada a otro registro de egresado.')
                if not graduate:
                    graduate=Egresados(codigo_universitario=item.code,dni=item.dni,nombres=profile.names,apellido_paterno=profile.surnames,id_curricula=curriculum.id_curricula)
                    db.session.add(graduate);db.session.flush()
                graduate.codigo_universitario=item.code;graduate.id_curricula=curriculum.id_curricula;graduate.anio_ingreso=item.entry_year;graduate.anio_egreso=item.graduation_year;graduate.correo_institucional=item.user.correo
                item.user.id_egresado=graduate.id_egresado
                role=Roles.query.filter_by(nombre='egresado').one()
                if not item.user.tiene_rol('egresado'): db.session.add(UsuarioRoles(id_usuario=item.user_id,id_rol=role.id_rol))
            db.session.add(AccessDecision(request_id=rid,actor_id=current_user.id_usuario,action=allowed[action],reason=reason,reference=reference))
            db.session.commit();flash('Decisión registrada. El estado de acceso del usuario se actualizó.','success')
            return redirect(url_for('accounts.requests_list'))
        except (ValueError,IntegrityError) as e:
            db.session.rollback();flash(str(e) if isinstance(e,ValueError) else 'El código o documento ya está en uso. No se aplicó la decisión.','danger')
    history=AccessDecision.query.filter_by(request_id=rid).order_by(AccessDecision.id.desc()).all()
    return render_template('accounts/review.html',item=item,history=history,curricula=Curriculas.query.order_by(Curriculas.nombre).all())

@accounts.get('/admin/cuentas')
@reviewer_only
def users():
    if current_user.rol_activo_nombre()!='administrador': abort(403)
    query=Usuarios.query
    search=request.args.get('q','').strip()[:100]
    if search: query=query.filter(Usuarios.correo.contains(search,autoescape=True))
    pages=query.order_by(Usuarios.id_usuario.desc()).paginate(page=max(1,request.args.get('page',1,type=int)),per_page=25,error_out=False)
    return render_template('accounts/users.html',pages=pages,search=search)

def install_accounts(app):
    app.register_blueprint(accounts)
    @app.context_processor
    def account_context(): return {'account_approved':approved,'account_verified':verified,'account_staff':staff}
    @app.before_request
    def gate():
        endpoint=request.endpoint or ''
        # La aprobación vive en MySQL: revocaciones afectan incluso sesiones ya abiertas.
        exclusive=request.blueprint=='egresado' or endpoint in ('public.ofertas','public.ofertas_redirect') or request.path.startswith('/mi-seguimiento')
        basic=endpoint in ('public.noticias','seguimiento.avisos','auth.perfil_estudiante')
        if current_user.is_authenticated:
            profile=current_user.account_profile
            if profile and profile.must_change_password and endpoint not in ('auth.cambiar_contrasena','auth.logout','static'): return redirect(url_for('auth.cambiar_contrasena'))
        if exclusive or basic:
            if not current_user.is_authenticated: return redirect(url_for('auth.login'))
            if not staff() and not verified():
                flash('Verifica tu correo institucional para acceder.','warning');return redirect(url_for('accounts.home'))
            if exclusive and not staff() and not approved():
                flash('Esta sección requiere aprobación de Secretaría como egresado.','warning');return redirect(url_for('accounts.home'))
            if approved() and not staff():
                session['rol_activo']=next(r.id_rol for r in current_user.roles if r.nombre=='egresado')
        if endpoint=='static' and (request.view_args or {}).get('filename','').startswith('uploads/'):
            filename=request.view_args['filename']
            # Las imágenes publicables de avisos/ofertas se permiten solo a su audiencia autenticada.
            from app.models import AvisoComunidad, OfertasLaborales
            notice=AvisoComunidad.query.filter_by(imagen=filename,activo=True).first()
            if notice and (not notice.vence or notice.vence>=date.today()) and (verified() or staff()) and (notice.destinatario=='todos' or staff() or (notice.destinatario=='egresado' and approved()) or (notice.destinatario=='estudiante' and not approved())): return None
            offer=OfertasLaborales.query.filter_by(ruta_imagen=filename).first()
            if offer and (approved() or staff()): return None
            from app.models import Certificados
            certificate=Certificados.query.filter_by(ruta_archivo=filename).first()
            photo=Egresados.query.filter_by(foto=filename).first()
            owner_id=certificate.id_egresado if certificate else (photo.id_egresado if photo else None)
            if owner_id and ((approved() and current_user.id_egresado==owner_id) or (staff() and current_user.rol_activo_nombre()=='administrador')): return None
            # Certificados y documentos personales no se sirven por la ruta pública de archivos.
            abort(403)
