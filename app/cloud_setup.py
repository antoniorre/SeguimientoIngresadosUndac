"""Inicialización aditiva para una base nueva de demostración."""
import os
from app.extensions import db, bcrypt
from app.models import Roles, Usuarios, Personal, UsuarioRoles
from app.accounts import AccountProfile, institutional


def initialize_cloud():
    db.create_all()
    for name in ('administrador','utsag','coordinador','docente_responsable','secretario','egresado','estudiante','miembro'):
        if not Roles.query.filter_by(nombre=name).first():
            db.session.add(Roles(nombre=name))
    db.session.commit()
    email = os.getenv('INITIAL_ADMIN_EMAIL', '').strip()
    password = os.getenv('INITIAL_ADMIN_PASSWORD', '')
    if not email:
        return
    email = institutional(email)
    # No restablecer contraseñas ni ampliar permisos de cuentas existentes.
    if Usuarios.query.filter_by(correo=email).first():
        return
    if len(password) < 20 or len(password.encode()) > 72:
        raise RuntimeError('INITIAL_ADMIN_PASSWORD requiere entre 20 caracteres y 72 bytes.')
    person = Personal(nombres='Administrador', apellido_paterno='Sistema', estado='activo')
    db.session.add(person); db.session.flush()
    user = Usuarios(correo=email, id_personal=person.id_personal, estado='activo',
        contrasena_hash=bcrypt.generate_password_hash(password).decode())
    db.session.add(user); db.session.flush()
    role = Roles.query.filter_by(nombre='administrador').one()
    db.session.add(UsuarioRoles(id_usuario=user.id_usuario, id_rol=role.id_rol))
    db.session.add(AccountProfile(user_id=user.id_usuario, names='Administrador', surnames='Sistema', must_change_password=True))
    db.session.commit()
