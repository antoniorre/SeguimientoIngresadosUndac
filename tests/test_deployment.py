import os
import unittest
from unittest.mock import patch, Mock
import test_accounts as fixtures
from app.extensions import db, bcrypt, mail
from app.models import Usuarios, Egresados


class DeploymentTests(unittest.TestCase):
    setUp = fixtures.AccountTests.setUp
    tearDown = fixtures.AccountTests.tearDown
    user = fixtures.AccountTests.user

    def test_initial_admin_never_resets_or_elevates_existing_account(self):
        from app.cloud_setup import initialize_cloud
        env={'INITIAL_ADMIN_EMAIL':'initial@undac.edu.pe','INITIAL_ADMIN_PASSWORD':'Initial-test-password-12345'}
        with patch.dict(os.environ,env): initialize_cloud()
        user=Usuarios.query.filter_by(correo=env['INITIAL_ADMIN_EMAIL']).one()
        self.assertTrue(user.es_admin());self.assertTrue(user.account_profile.must_change_password)
        user.contrasena_hash=bcrypt.generate_password_hash('Changed-password-12345').decode();db.session.commit();saved=user.contrasena_hash
        with patch.dict(os.environ,env): initialize_cloud()
        self.assertEqual(user.contrasena_hash,saved)
        basic=self.user('basic')
        with patch.dict(os.environ,{**env,'INITIAL_ADMIN_EMAIL':basic.correo}): initialize_cloud()
        self.assertFalse(basic.es_admin())

    def test_https_mail_failures_never_report_success_or_fallback(self):
        from flask_mail import Message
        from app.mail_delivery import send, configured
        self.app.config.update(MAIL_PROVIDER='brevo',BREVO_API_KEY='unit-test-key',MAIL_DEFAULT_SENDER='sender@undac.edu.pe')
        self.assertTrue(configured())
        msg=Message('Test',recipients=['recipient@undac.edu.pe'],body='Ficticio')
        with patch('app.mail_delivery.requests.post',return_value=Mock(status_code=201)) as post, patch.object(mail,'send') as smtp:
            send(msg,mail)
            self.assertEqual(post.call_args.args[0],'https://api.brevo.com/v3/smtp/email')
            self.assertFalse(post.call_args.kwargs['allow_redirects']);smtp.assert_not_called()
        with patch('app.mail_delivery.requests.post',return_value=Mock(status_code=429)):
            with self.assertRaises(RuntimeError):send(msg,mail)
        self.app.config['BREVO_API_KEY']='';self.assertFalse(configured())

    def test_academic_level_without_mysql_trigger(self):
        student=Egresados(nivel_maximo='egresado')
        student.incorporar_grado('maestria');self.assertEqual(student.nivel_maximo,'maestria')
        self.assertEqual(student.es_titulado,1)
        student.incorporar_grado('bachiller');self.assertEqual(student.nivel_maximo,'maestria')
        with self.assertRaises(ValueError):student.incorporar_grado('administrador')

    def test_demo_warns_about_temporary_data(self):
        self.app.config['DEMO_EPHEMERAL']=True
        for path in ('/','/crear-cuenta','/login'):
            self.assertIn('datos ficticios',self.client.get(path).get_data(as_text=True))
