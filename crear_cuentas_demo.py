"""Crea cuentas ficticias locales para probar los permisos por rol.

No usar este script en producción ni con datos reales. Las cuentas usan
correos @undac.edu.pe ficticios y contraseñas de demostración.
"""
from datetime import datetime

from app import create_app
from app.accounts import AccountProfile, GraduateRequest, TERMS_VERSION
from app.extensions import bcrypt, db
from app.models import (
    Curriculas, Egresados, Estudiantes, Facultades, Personal, ProgramasEstudio,
    Roles, UsuarioRoles, Usuarios,
)


DEMO = {
    'administrador': ('admin.demo@undac.edu.pe', 'Demo-Admin-UNDAC-2026!'),
    'secretario': ('secretaria.demo@undac.edu.pe', 'Demo-Secretaria-UNDAC-2026!'),
    'coordinador': ('coordinador.demo@undac.edu.pe', 'Demo-Coordinador-UNDAC-2026!'),
    'utsag': ('utsag.demo@undac.edu.pe', 'Demo-UTSAG-UNDAC-2026!'),
    'docente_responsable': ('docente.demo@undac.edu.pe', 'Demo-Docente-UNDAC-2026!'),
    'estudiante': ('estudiante.demo@undac.edu.pe', 'Demo-Estudiante-UNDAC-2026!'),
    'egresado': ('egresado.demo@undac.edu.pe', 'Demo-Egresado-UNDAC-2026!'),
}


def role(name):
    return Roles.query.filter_by(nombre=name).one()


def account(email, password, names, surnames, role_name, staff=False):
    user = Usuarios.query.filter_by(correo=email).first()
    if user:
        return user, False
    person = None
    if staff:
        person = Personal(nombres=names, apellido_paterno=surnames, estado='activo', correo=email)
        db.session.add(person)
        db.session.flush()
    user = Usuarios(
        correo=email,
        id_personal=person.id_personal if person else None,
        estado='activo',
        contrasena_hash=bcrypt.generate_password_hash(password).decode(),
    )
    db.session.add(user)
    db.session.flush()
    db.session.add(UsuarioRoles(id_usuario=user.id_usuario, id_rol=role(role_name).id_rol))
    if role_name in ('estudiante', 'egresado'):
        db.session.add(UsuarioRoles(id_usuario=user.id_usuario, id_rol=role('miembro').id_rol))
    now = datetime.utcnow()
    db.session.add(AccountProfile(
        user_id=user.id_usuario,
        username=email.split('@')[0],
        names=names,
        surnames=surnames,
        verified_at=now,
        terms_version=TERMS_VERSION,
        terms_at=now,
        must_change_password=False,
    ))
    return user, True


def main():
    app = create_app()
    with app.app_context():
        # El arranque local ya crea las tablas; esto hace el script reutilizable.
        db.create_all()
        for name in ('administrador', 'utsag', 'coordinador', 'docente_responsable',
                     'secretario', 'egresado', 'estudiante', 'miembro'):
            if not Roles.query.filter_by(nombre=name).first():
                db.session.add(Roles(nombre=name))
        db.session.commit()

        created = []
        staff_roles = ('administrador', 'secretario', 'coordinador', 'utsag', 'docente_responsable')
        labels = {
            'administrador': ('Administrador', 'Demo'),
            'secretario': ('Secretaría', 'Demo'),
            'coordinador': ('Coordinador', 'Demo'),
            'utsag': ('UTSAG', 'Demo'),
            'docente_responsable': ('Docente', 'Demo'),
            'estudiante': ('Estudiante', 'Demo'),
            'egresado': ('Egresado', 'Demo'),
        }
        users = {}
        for role_name, (email, password) in DEMO.items():
            user, made = account(email, password, *labels[role_name], role_name,
                                 staff=role_name in staff_roles)
            users[role_name] = user
            if made:
                created.append(role_name)

        faculty = Facultades.query.filter_by(nombre='Facultad Demo de Ingeniería').first()
        if not faculty:
            faculty = Facultades(nombre='Facultad Demo de Ingeniería', codigo='FDI')
            db.session.add(faculty)
            db.session.flush()
        program = ProgramasEstudio.query.filter_by(nombre='Ingeniería de Sistemas Demo').first()
        if not program:
            program = ProgramasEstudio(nombre='Ingeniería de Sistemas Demo', codigo='ISD', id_facultad=faculty.id_facultad)
            db.session.add(program)
            db.session.flush()
        curriculum = Curriculas.query.filter_by(nombre='PLAN-DEMO', id_programa=program.id_programa).first()
        if not curriculum:
            curriculum = Curriculas(nombre='PLAN-DEMO', anio_inicio=2020, id_programa=program.id_programa)
            db.session.add(curriculum)
            db.session.flush()

        student = users['estudiante']
        if not student.estudiante:
            db.session.add(Estudiantes(
                id_usuario=student.id_usuario,
                codigo_universitario='9000000011',
                nombres='Estudiante',
                apellidos='Demo',
                programa='Ingeniería de Sistemas Demo',
                curricula='PLAN-DEMO',
            ))

        graduate = users['egresado']
        if not graduate.egresado:
            record = Egresados(
                codigo_universitario='9000000012',
                dni='90000012',
                apellido_paterno='Demo',
                apellido_materno='UNDAC',
                nombres='Egresado',
                correo_institucional=graduate.correo,
                id_curricula=curriculum.id_curricula,
                anio_ingreso=2020,
                anio_egreso=2024,
            )
            db.session.add(record)
            db.session.flush()
            graduate.id_egresado = record.id_egresado
        if not graduate.graduate_request:
            db.session.add(GraduateRequest(
                user_id=graduate.id_usuario,
                code='9000000012',
                dni='90000012',
                birth_year=2000,
                entry_year=2020,
                graduation_year=2024,
                faculty=faculty.nombre,
                program=program.nombre,
                status='aprobada',
                reviewed_at=datetime.utcnow(),
                reason='Cuenta ficticia de demostración local',
                reference='DEMO-LOCAL',
            ))
        db.session.commit()

        print('Cuentas demo creadas o ya existentes: ' + ', '.join(created or ['ninguna nueva']))
        for role_name, (email, password) in DEMO.items():
            print(f'{role_name}|{email}|{password}')


if __name__ == '__main__':
    main()
