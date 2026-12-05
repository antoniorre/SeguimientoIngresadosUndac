import os, re, unittest
os.environ['SECRET_KEY'] = 'test-key-' * 8
os.environ['DATABASE_URL'] = 'sqlite://'
from app import create_app
from app.extensions import db
from app.models import Roles, Personal, Usuarios, UsuarioRoles
from app.extensions import bcrypt
class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.ctx = self.app.app_context(); self.ctx.push()
        db.create_all()
        self.client = self.app.test_client()
    def tearDown(self):
        db.session.remove(); db.drop_all(); self.ctx.pop()
    def test_csrf_and_logout(self):
        self.assertEqual(self.client.post('/recuperar-contrasena', data={'correo':'a@b.com'}).status_code,400)
        self.assertEqual(self.client.get('/logout').status_code,405)
        page=self.client.get('/recuperar-contrasena')
        token=re.search(r'name="csrf_token" value="([^"]+)"',page.text).group(1)
        self.assertEqual(self.client.post('/recuperar-contrasena',data={'correo':'a@b.com','csrf_token':token}).status_code,302)
    def test_pages_and_templates(self):
        for name in self.app.jinja_env.list_templates(): self.app.jinja_env.get_template(name)
        for path in ['/', '/login', '/crear-cuenta', '/politicas']:
            response=self.client.get(path)
            self.assertEqual(response.status_code,200,path)
            self.assertEqual(response.headers['X-Frame-Options'],'DENY')
    def test_admin_deny_unassigned_role(self):
        person=Personal(nombres='Test',apellido_paterno='Test',estado='activo')
        db.session.add(person);db.session.flush()
        user=Usuarios(correo='test@example.com',id_personal=person.id_personal,estado='activo',contrasena_hash=bcrypt.generate_password_hash('A-password-123').decode())
        db.session.add(user);db.session.commit()
        with self.client.session_transaction() as session: session['_user_id']=str(user.id_usuario);session['_fresh']=True
        response=self.client.get('/admin')
        self.assertIn(response.status_code,[302,403])
    def test_upload_rejects_disguised_file(self):
        from app.helpers import guardar_archivo
        from werkzeug.datastructures import FileStorage
        from io import BytesIO
        self.assertIsNone(guardar_archivo(FileStorage(stream=BytesIO(b'<script>alert(1)</script>'),filename='test.png'),'fotos'))
    def test_home_does_not_require_database_tables(self):
        db.session.remove()
        db.drop_all()
        self.assertEqual(self.client.get('/').status_code, 200)
if __name__ == '__main__': unittest.main()
