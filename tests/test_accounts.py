import os
os.environ['SECRET_KEY']='test-key-'*8
os.environ['DATABASE_URL']='sqlite://'
import re
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from flask import g
from app import create_app
from app.extensions import db,bcrypt
from app.models import Usuarios,Roles,UsuarioRoles,Personal,Facultades,ProgramasEstudio,Curriculas,Egresados
from app.accounts import AccountProfile,RegistrationDraft,GraduateRequest,AccessDecision,MailThrottle

class AccountTests(unittest.TestCase):
    def setUp(self):
        self.app=create_app();self.app.config.update(TESTING=True,WTF_CSRF_ENABLED=False,MAIL_PROVIDER='smtp',BREVO_API_KEY='',MAIL_SERVER='smtp.test.invalid',MAIL_DEFAULT_SENDER='test@undac.edu.pe',REQUIRE_EMAIL_VERIFICATION=False)
        self.ctx=self.app.app_context();self.ctx.push();db.create_all()
        self.client=self.app.test_client()
        for r in ('miembro','egresado','secretario','administrador'): db.session.add(Roles(nombre=r))
        db.session.commit()
    def tearDown(self): db.session.remove();db.drop_all();self.ctx.pop()
    def user(self,name='basic',role='miembro',verified=True):
        person=None
        if role in ('secretario','administrador'):
            person=Personal(nombres='Test',apellido_paterno='Personal',estado='activo');db.session.add(person);db.session.flush()
        user=Usuarios(correo=name+'@undac.edu.pe',contrasena_hash=bcrypt.generate_password_hash('Test-password-123').decode(),estado='activo',id_personal=person.id_personal if person else None)
        db.session.add(user);db.session.flush()
        db.session.add(AccountProfile(user_id=user.id_usuario,username=name,names='Persona',surnames='Prueba',verified_at=datetime.utcnow() if verified else None))
        db.session.add(UsuarioRoles(id_usuario=user.id_usuario,id_rol=Roles.query.filter_by(nombre=role).one().id_rol));db.session.commit();return user
    def login(self,user,role='miembro'):
        g.pop('_login_user',None)
        with self.client.session_transaction() as s:
            s.clear();s['_user_id']=str(user.id_usuario);s['_fresh']=True;s['rol_activo']=Roles.query.filter_by(nombre=role).one().id_rol
    def start(self):
        with patch('app.auth.email_check.mail.send') as send:
            r=self.client.post('/crear-cuenta',data={'correo':'new@undac.edu.pe'})
            self.assertEqual(r.status_code,302)
            code=re.search(r'\b\d{6}\b',send.call_args.args[0].body).group()
        return code
    def finish(self):
        code=self.start();self.client.post('/confirmar-correo',data={'codigo':code})
        self.client.post('/crear-cuenta/paso/1',data={'nombres':'Nuevo','apellidos':'Usuario'})
        self.client.post('/crear-cuenta/paso/2',data={'usuario':'nuevo.usuario','contrasena':'Test-password-123','confirmar':'Test-password-123'})
        self.client.post('/crear-cuenta/paso/3',data={'acepto':'si'})
        return self.client.post('/crear-cuenta/paso/4',data={'confirmo':'si'})
    def application(self,user):
        self.login(user)
        r=self.client.post('/solicitar-acceso',data={'code':'0123456789','dni':'00123456','birth_year':'1998','entry_year':'2016','graduation_year':'2022','faculty':'Ingeniería','program':'Sistemas','declaracion':'si'})
        self.assertEqual(r.status_code,302)
        return GraduateRequest.query.filter_by(user_id=user.id_usuario).one()
    def curriculum(self):
        f=Facultades(nombre='Facultad');db.session.add(f);db.session.flush()
        p=ProgramasEstudio(nombre='Sistemas',id_facultad=f.id_facultad);db.session.add(p);db.session.flush()
        c=Curriculas(nombre='Plan',anio_inicio=2016,id_programa=p.id_programa);db.session.add(c);db.session.commit();return c
    def test_registration_requires_real_delivery_verification_steps_terms_and_confirmation(self):
        self.app.config['MAIL_SERVER']=''
        self.assertEqual(self.client.post('/crear-cuenta',data={'correo':'new@undac.edu.pe'}).status_code,200)
        self.assertEqual(Usuarios.query.count(),0)
        self.assertEqual(self.client.get('/crear-cuenta/paso/4').status_code,302)
        MailThrottle.query.delete();db.session.commit();self.app.config['MAIL_SERVER']='smtp.test.invalid'
        code=self.start()
        self.assertEqual(self.client.post('/crear-cuenta/paso/4',data={'confirmo':'si'}).status_code,302)
        self.assertEqual(Usuarios.query.count(),0)
        self.client.post('/confirmar-correo',data={'codigo':code})
        self.client.post('/crear-cuenta/paso/1',data={'nombres':'Nuevo','apellidos':'Usuario'})
        self.client.post('/crear-cuenta/paso/2',data={'usuario':'newuser','contrasena':'Test-password-123','confirmar':'Test-password-123'})
        self.client.post('/crear-cuenta/paso/3',data={})
        self.client.post('/crear-cuenta/paso/4',data={'confirmo':'si'})
        self.assertEqual(Usuarios.query.count(),0)
        self.client.post('/crear-cuenta/paso/3',data={'acepto':'si'})
        self.client.post('/crear-cuenta/paso/4',data={'confirmo':'si'})
        user=Usuarios.query.one();self.assertEqual([r.nombre for r in user.roles],['miembro'])
        self.assertIsNotNone(user.account_profile.verified_at);self.assertEqual(user.account_profile.terms_version,'2026-12-04')
        self.assertIsNone(RegistrationDraft.query.filter_by(consumed=True).one().password_hash)
        self.client.post('/crear-cuenta/paso/4',data={'confirmo':'si'});self.assertEqual(Usuarios.query.count(),1)
    def test_registration_rejects_noninstitutional_and_failed_mail(self):
        for email in ('a@gmail.com','a@undac.edu.pe.evil.org'):
            with patch('app.auth.email_check.mail.send') as send:
                self.client.post('/crear-cuenta',data={'correo':email});send.assert_not_called()
        with patch('app.auth.email_check.mail.send',side_effect=RuntimeError('mail failed')):
            r=self.client.post('/crear-cuenta',data={'correo':'a@undac.edu.pe'})
        self.assertIn('No se pudo enviar',r.text);self.assertEqual(Usuarios.query.count(),0)
    def test_code_attempt_limit_expiration_resend_and_binding(self):
        code=self.start();draft=RegistrationDraft.query.one()
        with self.client.session_transaction() as s: token=s['email_check']['token']
        self.client.post('/confirmar-correo',data={'codigo':'999999' if code!='999999' else '888888'})
        with patch('app.auth.email_check.mail.send') as send:
            self.client.post('/crear-cuenta/reenviar');send.assert_not_called()
        row=MailThrottle.query.one();row.last=datetime.utcnow()-timedelta(minutes=2);db.session.commit()
        with patch('app.auth.email_check.mail.send') as send:
            self.client.post('/crear-cuenta/reenviar');newcode=re.search(r'\b\d{6}\b',send.call_args.args[0].body).group()
        from app.models import EmailChallenge
        self.assertTrue(db.session.get(EmailChallenge,token).consumed)
        self.client.post('/confirmar-correo',data={'codigo':newcode})
        self.assertIsNotNone(db.session.get(RegistrationDraft,draft.id).verified_at)
        draft.expires_at=datetime.utcnow()-timedelta(seconds=1);db.session.commit()
        self.assertTrue(self.client.get('/crear-cuenta/paso/1').location.endswith('/crear-cuenta'))
    def test_basic_news_and_all_graduate_routes_are_separated(self):
        for path in ('/noticias','/avisos','/ofertas','/perfil','/mi-seguimiento'):
            self.assertEqual(self.client.get(path).status_code,302)
        user=self.user();self.login(user)
        self.assertEqual(self.client.get('/avisos').status_code,200)
        for path in ('/ofertas','/ofertas-laborales','/perfil','/empleos','/trayectoria','/certificados','/mi-cv','/encuestas','/mi-seguimiento'):
            r=self.client.get(path);self.assertEqual(r.status_code,302,path);self.assertTrue(r.location.endswith('/mi-cuenta'),path)
        self.assertEqual(self.client.get('/secretaria/solicitudes').status_code,403)
        self.assertEqual(self.client.get('/admin/cuentas').status_code,403)
    def test_approval_requires_reference_enables_modules_and_revocation_is_immediate(self):
        user=self.user();item=self.application(user);secretary=self.user('secretary','secretario');curriculum=self.curriculum();self.login(secretary,'secretario')
        self.assertEqual(self.client.get('/secretaria/solicitudes').status_code,200)
        url=f'/secretaria/solicitudes/{item.id}'
        self.assertEqual(self.client.get(url).status_code,200)
        data={'decision':'aprobar','motivo':'Verificado en acta','curricula':str(curriculum.id_curricula),'cotejado':'si'}
        self.client.post(url,data=data);db.session.expire_all();self.assertEqual(item.status,'pendiente')
        data['referencia']='ACTA-TEST-001';self.assertEqual(self.client.post(url,data=data).status_code,302)
        db.session.expire_all();self.assertEqual(item.status,'aprobada');self.assertIsNotNone(user.id_egresado)
        self.assertEqual(self.client.post(url,data=data).status_code,409)
        self.login(user);self.assertEqual(self.client.get('/mi-seguimiento').status_code,200);self.assertEqual(self.client.get('/ofertas-laborales').status_code,200)
        self.login(secretary,'secretario');self.client.post(url,data={'decision':'revocar','motivo':'Revisión requerida'})
        self.login(user);self.assertEqual(self.client.get('/mi-seguimiento').status_code,302);self.assertIsNotNone(user.id_egresado)
        self.assertEqual(AccessDecision.query.count(),3)
    def test_existing_egresado_is_not_automatically_approved(self):
        user=self.user();c=self.curriculum();e=Egresados(dni='00111111',nombres='Anterior',apellido_paterno='Prueba',id_curricula=c.id_curricula)
        db.session.add(e);db.session.flush();user.id_egresado=e.id_egresado;db.session.add(UsuarioRoles(id_usuario=user.id_usuario,id_rol=Roles.query.filter_by(nombre='egresado').one().id_rol));db.session.commit()
        self.login(user,'egresado');self.assertEqual(self.client.get('/perfil').status_code,302)
    def test_secretary_can_register_documented_plan_when_catalog_empty(self):
        user=self.user();item=self.application(user);secretary=self.user('secretary','secretario');self.login(secretary,'secretario')
        result=self.client.post(f'/secretaria/solicitudes/{item.id}',data={'decision':'aprobar','motivo':'Documento cotejado','referencia':'ACTA-TEST-002','cotejado':'si','plan_confirmado':'Plan documentado 2016'})
        self.assertEqual(result.status_code,302);db.session.expire_all()
        self.assertEqual(item.status,'aprobada');self.assertEqual(Curriculas.query.one().nombre,'Plan documentado 2016')
    def test_approval_cannot_take_another_accounts_identity(self):
        user=self.user();item=self.application(user);other=self.user('other');c=self.curriculum()
        e=Egresados(codigo_universitario=item.code,dni=item.dni,nombres='Otra persona',apellido_paterno='Prueba',id_curricula=c.id_curricula)
        db.session.add(e);db.session.flush();other.id_egresado=e.id_egresado;db.session.commit()
        secretary=self.user('secretary','secretario');self.login(secretary,'secretario')
        self.client.post(f'/secretaria/solicitudes/{item.id}',data={'decision':'aprobar','motivo':'Revisión','referencia':'ACTA-TEST','cotejado':'si','curricula':str(c.id_curricula)})
        db.session.expire_all();self.assertEqual(item.status,'pendiente');self.assertIsNone(user.id_egresado);self.assertEqual(other.id_egresado,e.id_egresado)
    def test_secretary_temporary_password_must_change_and_not_reset(self):
        runner=self.app.test_cli_runner();r=runner.invoke(args=['create-secretary'])
        self.assertEqual(r.exit_code,0);u=Usuarios.query.filter_by(correo='secretaria@undac.edu.pe').one();stored=u.contrasena_hash
        self.assertTrue(u.account_profile.must_change_password)
        self.login(u,'secretario');self.assertTrue(self.client.get('/secretaria/solicitudes').location.endswith('/cambiar-contrasena'))
        runner.invoke(args=['create-secretary']);db.session.expire_all();self.assertEqual(u.contrasena_hash,stored)
    def test_wrong_code_exhaustion_and_expiry_create_no_user(self):
        code=self.start()
        with self.client.session_transaction() as s: pending=dict(s['email_check'])
        wrong='111111' if code!='111111' else '222222'
        for _ in range(5): self.client.post('/confirmar-correo',data={'codigo':wrong})
        self.client.post('/confirmar-correo',data={'codigo':code})
        self.assertIsNone(RegistrationDraft.query.one().verified_at)
        from app.models import EmailChallenge
        record=db.session.get(EmailChallenge,pending['token']);self.assertEqual(record.attempts,5)
        record.attempts=0;record.expires=datetime.utcnow()-timedelta(seconds=1);db.session.commit()
        with self.client.session_transaction() as s:s['email_check']=pending
        self.client.post('/confirmar-correo',data={'codigo':code});self.assertIsNone(RegistrationDraft.query.one().verified_at);self.assertEqual(Usuarios.query.count(),0)
    def test_login_username_and_secretary_separation(self):
        user=self.user();r=self.client.post('/login',data={'identificador':'basic','contrasena':'Test-password-123','rol':'administrador'});self.assertEqual(r.status_code,302)
        self.assertEqual(self.client.get('/secretaria/solicitudes').status_code,403)
        self.client.post('/logout');g.pop('_login_user',None)
        secretary=self.user('secretary','secretario');r=self.client.post('/login',data={'identificador':secretary.correo,'contrasena':'Test-password-123'});self.assertEqual(r.status_code,200)
        r=self.client.post('/login-personal',data={'identificador':secretary.correo,'contrasena':'Test-password-123','rol':str(secretary.roles[0].id_rol)});self.assertTrue(r.location.endswith('/secretaria/solicitudes'))
    def test_idempotent_upgrade_preserves_accounts_and_no_automatic_approval(self):
        user=self.user();count=Usuarios.query.count();runner=self.app.test_cli_runner()
        for _ in range(2): self.assertEqual(runner.invoke(args=['upgrade-accounts']).exit_code,0)
        self.assertEqual(Usuarios.query.count(),count);self.assertEqual(GraduateRequest.query.count(),0)
    def test_csrf_is_required(self):
        self.app.config['WTF_CSRF_ENABLED']=True
        self.assertEqual(self.client.post('/crear-cuenta',data={'correo':'new@undac.edu.pe'}).status_code,400)
    def test_all_new_templates_render(self):
        self.assertEqual(self.client.get('/crear-cuenta').status_code,200);self.assertEqual(self.client.get('/politicas').status_code,200)
        code=self.start();self.assertEqual(self.client.get('/confirmar-correo').status_code,200);self.client.post('/confirmar-correo',data={'codigo':code})
        draft=RegistrationDraft.query.one();draft.step=4;draft.names='Test';draft.surnames='Test';db.session.commit()
        for step in range(1,5): self.assertEqual(self.client.get(f'/crear-cuenta/paso/{step}').status_code,200)
        user=self.user();self.login(user);self.assertEqual(self.client.get('/mi-cuenta').status_code,200);self.assertEqual(self.client.get('/solicitar-acceso').status_code,200)
        admin=self.user('admin','administrador');self.login(admin,'administrador');self.assertEqual(self.client.get('/admin/cuentas').status_code,200)
