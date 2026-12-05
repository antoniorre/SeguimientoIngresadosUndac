import os
os.environ['SECRET_KEY'] = 'test-key-' * 8
os.environ['DATABASE_URL'] = 'sqlite://'
import unittest
from unittest.mock import patch, Mock
import requests
from app import create_app
from app.extensions import db, bcrypt
from app.models import Roles, Usuarios, Egresados, UsuarioRoles, Facultades, ProgramasEstudio, Curriculas
from app.utils import api_noticias

class AccessNewsTests(unittest.TestCase):
    def setUp(self):
        self.app=create_app();self.app.config.update(TESTING=True,WTF_CSRF_ENABLED=False)
        self.ctx=self.app.app_context();self.ctx.push();db.create_all()
        self.client=self.app.test_client();api_noticias._cache.clear()
    def tearDown(self):
        db.session.remove();db.drop_all();self.ctx.pop();api_noticias._cache.clear()
    def test_login_with_code_and_password(self):
        role=Roles(nombre='egresado');faculty=Facultades(nombre='Prueba')
        db.session.add_all([role,faculty]);db.session.flush()
        program=ProgramasEstudio(nombre='Programa',id_facultad=faculty.id_facultad)
        db.session.add(program);db.session.flush()
        curriculum=Curriculas(nombre='Plan',anio_inicio=2020,id_programa=program.id_programa)
        db.session.add(curriculum);db.session.flush()
        graduate=Egresados(codigo_universitario='0123456789',dni='00000000',nombres='Prueba',apellido_paterno='Prueba',id_curricula=curriculum.id_curricula)
        db.session.add(graduate);db.session.flush()
        user=Usuarios(correo='test@example.com',id_egresado=graduate.id_egresado,estado='activo',contrasena_hash=bcrypt.generate_password_hash('Password-test-12').decode())
        db.session.add(user);db.session.flush();db.session.add(UsuarioRoles(id_usuario=user.id_usuario,id_rol=role.id_rol));db.session.commit()
        bad=self.client.post('/login',data={'identificador':'test@example.com','contrasena':'Incorrect-password-12','rol':str(role.id_rol)})
        self.assertEqual(bad.status_code,200)
        response=self.client.post('/login',data={'identificador':'0123456789','contrasena':'Password-test-12','rol':str(role.id_rol)})
        self.assertEqual(response.status_code,302)
        with self.client.session_transaction() as session:self.assertEqual(session['_user_id'],str(user.id_usuario))
    def test_legacy_registration_cannot_bypass_new_verification(self):
        for path in ('/verificar','/registro'):
            result=self.client.post(path,data={'codigo_universitario':'0123456789','dni':'00000000','correo':'student@example.com','contrasena':'Password-test-12','confirmar':'Password-test-12'})
            self.assertEqual(result.status_code,302)
            self.assertTrue(result.location.endswith('/crear-cuenta'))
        self.assertEqual(Usuarios.query.count(),0)
    def test_news_pagination_and_failure(self):
        from datetime import datetime
        from app.accounts import AccountProfile
        user=Usuarios(correo='news@undac.edu.pe',contrasena_hash='unused',estado='activo')
        db.session.add(user);db.session.flush()
        db.session.add(AccountProfile(user_id=user.id_usuario,names='Test',surnames='News',verified_at=datetime.utcnow()));db.session.commit()
        with self.client.session_transaction() as session: session['_user_id']=str(user.id_usuario);session['_fresh']=True
        response=Mock();response.json.return_value={'data':[{'title':'Noticia de prueba','slug':'prueba'}],'last_page':14,'total':123}
        with patch('app.utils.api_noticias.requests.get',return_value=response):
            page=self.client.get('/noticias?page=2')
        self.assertEqual(page.status_code,200);self.assertIn('Noticia de prueba',page.text);self.assertIn('irPagina(14)',page.text)
        with patch('app.utils.api_noticias.requests.get',side_effect=requests.Timeout):
            page=self.client.get('/noticias?page=3')
        self.assertEqual(page.status_code,200);self.assertIn('No se pudo actualizar',page.text)
    def test_api_validates_code_and_error_payload(self):
        from app import helpers
        with patch.object(helpers,'API_BASE','https://api.example.test'),patch('app.helpers.requests.get') as get:
            self.assertIsNone(helpers.consultar_api('123456789'))
            self.assertIsNone(helpers.consultar_api('abcdefghij'));get.assert_not_called()
            get.return_value.status_code=200;get.return_value.json.return_value={'message':'No encontrado'}
            self.assertIsNone(helpers.consultar_api('0123456789'))
            self.assertTrue(get.call_args.args[0].endswith('/0123456789'))
