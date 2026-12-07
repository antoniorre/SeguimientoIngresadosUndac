import os
os.environ['SECRET_KEY']='test-key-'*8
os.environ['DATABASE_URL']='sqlite://'
import io
import unittest
from datetime import date,timedelta
from openpyxl import Workbook
from app import create_app
from app.extensions import db
from app.models import (Usuarios,Roles,UsuarioRoles,Estudiantes,PadronSeguimiento,ImportacionSeguimiento,FormacionSeguimiento,AvisoComunidad,AuditoriaSeguimiento)

class TrackingTests(unittest.TestCase):
    def setUp(self):
        self.app=create_app();self.app.config.update(TESTING=True,WTF_CSRF_ENABLED=False,MAIL_PROVIDER='smtp',BREVO_API_KEY='',MAIL_SERVER='smtp.test.invalid',MAIL_DEFAULT_SENDER='test@undac.edu.pe')
        self.ctx=self.app.app_context();self.ctx.push();db.create_all()
        self.client=self.app.test_client()
        self.admin_role=Roles(nombre='administrador');self.student_role=Roles(nombre='estudiante')
        db.session.add_all([self.admin_role,self.student_role]);db.session.flush()
        self.admin=Usuarios(correo='admin@example.com',contrasena_hash='unused',estado='activo')
        self.student=Usuarios(correo='student@example.com',contrasena_hash='unused',estado='activo')
        self.other=Usuarios(correo='other@example.com',contrasena_hash='unused',estado='activo')
        db.session.add_all([self.admin,self.student,self.other]);db.session.flush()
        db.session.add_all([UsuarioRoles(id_usuario=self.admin.id_usuario,id_rol=self.admin_role.id_rol),UsuarioRoles(id_usuario=self.student.id_usuario,id_rol=self.student_role.id_rol),UsuarioRoles(id_usuario=self.other.id_usuario,id_rol=self.student_role.id_rol)])
        db.session.add(Estudiantes(id_usuario=self.student.id_usuario,codigo_universitario='0123456789',nombres='Test',apellidos='Student'))
        from app.accounts import AccountProfile
        from datetime import datetime
        for user in (self.admin,self.student,self.other):
            db.session.add(AccountProfile(user_id=user.id_usuario,names='Test',surnames='User',verified_at=datetime.utcnow()))
        db.session.commit()
    def approve_for_tracking(self,user):
        from app.models import Facultades,ProgramasEstudio,Curriculas,Egresados
        from app.accounts import GraduateRequest
        role=Roles.query.filter_by(nombre='egresado').first()
        if not role: role=Roles(nombre='egresado');db.session.add(role)
        f=Facultades(nombre='Faculty '+str(user.id_usuario));db.session.add(f);db.session.flush()
        p=ProgramasEstudio(nombre='Program '+str(user.id_usuario),id_facultad=f.id_facultad);db.session.add(p);db.session.flush()
        c=Curriculas(nombre='Plan',anio_inicio=2016,id_programa=p.id_programa);db.session.add(c);db.session.flush()
        e=Egresados(dni=str(user.id_usuario).zfill(8),nombres='Test',apellido_paterno='User',id_curricula=c.id_curricula);db.session.add(e);db.session.flush()
        user.id_egresado=e.id_egresado
        db.session.add(UsuarioRoles(id_usuario=user.id_usuario,id_rol=role.id_rol))
        db.session.add(GraduateRequest(user_id=user.id_usuario,code=str(user.id_usuario).zfill(10),dni=e.dni,birth_year=1998,entry_year=2016,graduation_year=2022,faculty=f.nombre,program=p.nombre,status='aprobada'))
        db.session.commit()
    def tearDown(self):
        db.session.remove();db.drop_all();self.ctx.pop()
    def login(self,user,role):
        from flask import g
        g.pop("_login_user",None)
        with self.client.session_transaction() as session:
            session.clear();session['_user_id']=str(user.id_usuario);session['_fresh']=True;session['rol_activo']=role.id_rol
    def excel(self,rows):
        book=Workbook();sheet=book.active;sheet.append(['codigo','dni','nombres','apellidos','correo','estado','programa'])
        for row in rows:sheet.append(row)
        data=io.BytesIO();book.save(data);data.seek(0);return data
    def test_excel_preview_confirm_and_replay(self):
        self.login(self.admin,self.admin_role)
        row=['0123456789','00000000','Test','Person','test@example.com','AL','Sistemas']
        response=self.client.post('/admin/padron',data={'archivo':(self.excel([row]),'padron.xlsx')})
        self.assertEqual(response.status_code,200);self.assertIn('Validar y guardar',response.text)
        self.assertEqual(PadronSeguimiento.query.count(),0)
        token=ImportacionSeguimiento.query.one().id
        self.assertEqual(self.client.post('/admin/padron/'+token+'/confirmar').status_code,302)
        self.assertEqual(PadronSeguimiento.query.one().codigo,'0123456789')
        self.assertEqual(self.client.post('/admin/padron/'+token+'/confirmar').status_code,409)
        self.assertEqual(Usuarios.query.count(),3)
    def test_excel_invalid_rows_do_not_change_database(self):
        self.login(self.admin,self.admin_role)
        row=['0123456789','00000000','=1+2','Person','test@example.com','AL','Sistemas']
        response=self.client.post('/admin/padron',data={'archivo':(self.excel([row]),'padron.xlsx')})
        self.assertIn('no se permiten fórmulas',response.text)
        self.assertEqual(PadronSeguimiento.query.count(),0)
        draft=ImportacionSeguimiento.query.one()
        self.assertEqual(self.client.post('/admin/padron/'+draft.id+'/confirmar').status_code,400)
    def test_admin_routes_deny_students(self):
        self.login(self.student,self.student_role)
        for path in ['/admin/padron','/admin/seguimiento','/admin/avisos','/admin/avisos/nuevo']:
            self.assertEqual(self.client.get(path).status_code,403,path)
    def test_formation_owner_review_and_confirm(self):
        self.approve_for_tracking(self.student);self.approve_for_tracking(self.other)
        self.login(self.student,self.student_role)
        response=self.client.post('/mi-seguimiento',data={'tipo':'diplomado','nombre':'Sistemas','institucion':'Universidad','fecha':'2025-01-01','horas':'120','enlace':'https://example.com/credential'})
        self.assertEqual(response.status_code,302)
        record=FormacionSeguimiento.query.one();record_id=record.id
        self.login(self.other,self.student_role)
        self.assertEqual(self.client.post(f'/mi-seguimiento/{record_id}/eliminar').status_code,404)
        self.login(self.admin,self.admin_role)
        self.assertEqual(self.client.post(f'/admin/seguimiento/{record_id}/revisar',data={'revision':'verificado'}).status_code,302)
        self.login(self.student,self.student_role)
        self.assertEqual(self.client.post(f'/mi-seguimiento/{record_id}/eliminar').status_code,409)
        self.assertEqual(self.client.post('/mi-seguimiento',data={'accion':'confirmar'}).status_code,302)
        self.assertIn('Sistemas',self.client.get('/mi-seguimiento').text)
    def test_notice_audience_expiry_and_link(self):
        self.login(self.admin,self.admin_role)
        response=self.client.post('/admin/avisos/nuevo',data={'titulo':'Beca estudiantes','contenido':'Mensaje','destinatario':'estudiante','enlace':'javascript:alert(1)','activo':'on'})
        self.assertEqual(AvisoComunidad.query.count(),0)
        response=self.client.post('/admin/avisos/nuevo',data={'titulo':'Beca estudiantes','contenido':'Mensaje','destinatario':'estudiante','enlace':'https://example.com/contacto','activo':'on'})
        self.assertEqual(response.status_code,302)
        with self.client.session_transaction() as session:session.clear()
        from flask import g
        g.pop('_login_user',None)
        self.assertNotIn('Beca estudiantes',self.client.get('/avisos').text)
        self.login(self.student,self.student_role)
        self.assertIn('Beca estudiantes',self.client.get('/avisos').text)
        notice=AvisoComunidad.query.one();notice.vence=date.today()-timedelta(days=1);db.session.commit()
        self.assertNotIn('Beca estudiantes',self.client.get('/avisos').text)
    def test_templates_and_new_admin_views(self):
        self.approve_for_tracking(self.student)
        self.login(self.admin,self.admin_role)
        for path in ['/admin/padron','/admin/seguimiento','/admin/avisos','/admin/avisos/nuevo',f'/admin/seguimiento/{self.student.id_usuario}']:
            self.assertEqual(self.client.get(path).status_code,200,path)
        self.login(self.student,self.student_role)
        self.assertEqual(self.client.get('/mi-seguimiento').status_code,200)

    def test_existing_admin_pages_still_render(self):
        self.login(self.admin,self.admin_role)
        for path in ['/admin','/admin/egresados','/admin/empresas','/admin/ofertas','/admin/personal','/admin/encuestas']:
            response=self.client.get(path)
            self.assertEqual(response.status_code,200,path)

    def test_correct_csv_and_add_rows_before_confirmation(self):
        import json
        self.login(self.admin,self.admin_role)
        csv_data=b'codigo,dni,nombres,apellidos,correo,estado,programa\n0123456789,00000000,,Test,bad,AL,Sistemas\n'
        result=self.client.post('/admin/padron',data={'archivo':(io.BytesIO(csv_data),'registro.csv')})
        self.assertEqual(result.status_code,200)
        draft=ImportacionSeguimiento.query.one()
        rows=json.loads(draft.filas)
        rows[0]['nombres']='Nombre corregido';rows[0]['correo']='valid@example.com'
        result=self.client.post('/admin/padron/'+draft.id+'/confirmar',data={'filas':json.dumps(rows)})
        self.assertEqual(result.status_code,302)
        self.assertEqual(PadronSeguimiento.query.one().nombres,'Nombre corregido')
    def test_administrator_can_create_admin_but_utsag_cannot(self):
        self.login(self.admin,self.admin_role)
        payload={'nombres':'Nuevo','apellido_paterno':'Administrador','correo':'new-admin@example.com','contrasena':'Another-password-12','roles':str(self.admin_role.id_rol)}
        result=self.client.post('/admin/personal/nuevo',data=payload)
        self.assertEqual(result.status_code,302)
        new=Usuarios.query.filter_by(correo='new-admin@example.com').one()
        self.assertTrue(new.es_admin())
        role=Roles(nombre='utsag');db.session.add(role);db.session.flush()
        db.session.add(UsuarioRoles(id_usuario=self.other.id_usuario,id_rol=role.id_rol));db.session.commit()
        self.login(self.other,role)
        self.assertEqual(self.client.get(f'/admin/personal/{new.id_personal}/editar').status_code,302)
        payload['correo']='forbidden@example.com'
        self.client.post('/admin/personal/nuevo',data=payload)
        self.assertIsNone(Usuarios.query.filter_by(correo='forbidden@example.com').first())
    def test_xls_import(self):
        import xlwt
        self.login(self.admin,self.admin_role)
        workbook=xlwt.Workbook();sheet=workbook.add_sheet('Datos')
        rows=[['codigo','dni','nombres','apellidos','correo','estado','programa'],['0123456789','00000000','Nombre','Apellido','mail@example.com','EG','Sistemas']]
        for i,row in enumerate(rows):
            for j,value in enumerate(row):sheet.write(i,j,value)
        data=io.BytesIO();workbook.save(data);data.seek(0)
        response=self.client.post('/admin/padron',data={'archivo':(data,'datos.xls')})
        self.assertEqual(response.status_code,200)
        self.assertEqual(ImportacionSeguimiento.query.count(),1)
    def test_secretary_can_export_but_not_manage_people(self):
        role=Roles(nombre='secretario');db.session.add(role);db.session.flush()
        db.session.add(UsuarioRoles(id_usuario=self.other.id_usuario,id_rol=role.id_rol));db.session.commit()
        self.login(self.other,role)
        response=self.client.get('/admin/egresados/exportar?formato=csv')
        self.assertEqual(response.status_code,200)
        self.assertIn('text/csv',response.content_type)
        self.assertEqual(self.client.get('/admin/personal').status_code,302)

    def test_empty_pdf_report_and_exports(self):
        self.login(self.admin,self.admin_role)
        response=self.client.get('/admin/informes/pdf')
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.data.startswith(b'%PDF'))
        for kind,content in [('excel','spreadsheetml'),('csv','text/csv')]:
            response=self.client.get('/admin/egresados/exportar?formato='+kind)
            self.assertEqual(response.status_code,200)
            self.assertIn(content,response.content_type)
    def test_initial_admin_seed_preserves_changed_password(self):
        from bootstrap_admin import bootstrap
        from app.extensions import bcrypt
        bootstrap()
        user=Usuarios.query.filter_by(correo='admin@undac.edu.pe').one()
        self.assertTrue(bcrypt.check_password_hash(user.contrasena_hash,'sistemacomputacion'))
        user.contrasena_hash=bcrypt.generate_password_hash('New-password-1234').decode()
        db.session.commit()
        bootstrap()
        self.assertTrue(bcrypt.check_password_hash(user.contrasena_hash,'New-password-1234'))

    def test_email_code_one_use_and_attempt_limit(self):
        from unittest.mock import patch
        from app.auth.email_check import begin, digest
        from app.models import EmailChallenge
        from flask import session
        self.app.config.update(MAIL_SERVER='smtp.example.com',MAIL_DEFAULT_SENDER='sender@example.com')
        from app.accounts import RegistrationDraft
        from datetime import datetime
        draft=RegistrationDraft(id='test-draft',email='new@undac.edu.pe',expires_at=datetime.utcnow()+timedelta(minutes=30));db.session.add(draft);db.session.commit()
        with self.app.test_request_context():
            with patch('app.auth.email_check.mail.send'), patch('app.auth.email_check.secrets.randbelow',return_value=123456):
                self.assertTrue(begin('new@undac.edu.pe','onboarding',{'draft':'test-draft'}))
                pending=dict(session['email_check'])
        with self.client.session_transaction() as sess:
            sess['email_check']=pending;sess['registration_id']='test-draft'
        response=self.client.post('/confirmar-correo',data={'codigo':'123456'})
        self.assertEqual(response.status_code,302)
        self.assertTrue(db.session.get(EmailChallenge,pending['token']).consumed)
        with self.client.session_transaction() as sess:
            self.assertIsNotNone(db.session.get(RegistrationDraft,'test-draft').verified_at)
            sess['email_check']=pending
        self.client.post('/confirmar-correo',data={'codigo':'123456'})
        with self.client.session_transaction() as sess:self.assertNotIn('verified_registration',sess)

    def test_logout_visible_on_public_page_and_clears_session(self):
        self.login(self.admin,self.admin_role)
        self.assertIn('Cerrar sesión',self.client.get('/avisos').text)
        self.assertEqual(self.client.post('/logout').status_code,302)
        with self.client.session_transaction() as sess:self.assertNotIn('_user_id',sess)
        self.assertEqual(self.client.get('/admin').status_code,302)
