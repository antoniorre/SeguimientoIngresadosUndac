"""Crea el administrador inicial solicitado, sin restablecer cuentas existentes."""
import os
import secrets
import sys
from pathlib import Path
if '--local-preview' in sys.argv:
    database=Path(__file__).resolve().parents[2]/'work'/'preview.sqlite'
    if not database.is_file():raise SystemExit('No existe la base de la vista previa.')
    os.environ['DATABASE_URL']='sqlite:///'+database.as_posix()
    os.environ['SECRET_KEY']=secrets.token_hex(32)
from app import create_app
from app.extensions import db
from app.models import Roles,Usuarios,Personal,UsuarioRoles
INITIAL_HASH='$2b$12$O8GSHGBqul//NsWhW6MPZebaQcwJURen473Rkwtr5XEvrvENpIaP6'

def bootstrap():
    if os.getenv('RENDER') or os.getenv('PUBLIC_HTTPS') == 'true':
        raise RuntimeError('La cuenta de demostración no se permite en Internet. Usa flask --app run create-admin.')
    for nombre in ('administrador','utsag','coordinador','docente_responsable','secretario','egresado','estudiante'):
        if not Roles.query.filter_by(nombre=nombre).first():db.session.add(Roles(nombre=nombre))
    db.session.flush()
    user=Usuarios.query.filter_by(correo='admin@undac.edu.pe').first()
    if user:
        db.session.commit()
        print('La cuenta ya existe. Su contraseña y permisos se conservaron.')
        return
    person=Personal(nombres='Administrador',apellido_paterno='Sistemas',estado='activo')
    db.session.add(person);db.session.flush()
    user=Usuarios(correo='admin@undac.edu.pe',contrasena_hash=INITIAL_HASH,id_personal=person.id_personal,estado='activo')
    db.session.add(user);db.session.flush()
    role=Roles.query.filter_by(nombre='administrador').one()
    db.session.add(UsuarioRoles(id_usuario=user.id_usuario,id_rol=role.id_rol))
    db.session.commit()
    print('Administrador inicial creado.')

if __name__=='__main__':
    app=create_app()
    with app.app_context():bootstrap()
