import click
from app.extensions import db, bcrypt
from app.models import Usuarios, Personal, Roles, UsuarioRoles

def register_commands(app):
    @app.cli.command('upgrade-accounts')
    def upgrade_accounts():
        from app.accounts import AccountProfile, RegistrationDraft, MailThrottle, GraduateRequest, AccessDecision
        for model in (AccountProfile, RegistrationDraft, MailThrottle, GraduateRequest, AccessDecision):
            model.__table__.create(db.engine, checkfirst=True)
        for name in ('miembro','egresado','secretario'):
            if not Roles.query.filter_by(nombre=name).first(): db.session.add(Roles(nombre=name))
        db.session.commit()
        click.echo('Tablas de cuentas y solicitudes listas. Registros anteriores conservados; sin aprobaciones automáticas.')

    @app.cli.command('create-secretary')
    @click.option('--email', default='secretaria@undac.edu.pe')
    def create_secretary(email):
        import secrets
        from app.accounts import institutional, AccountProfile
        try: email=institutional(email)
        except ValueError as e: raise click.ClickException(str(e))
        if Usuarios.query.filter_by(correo=email).first():
            click.echo('La cuenta ya existe. No se cambió su contraseña ni sus permisos.');return
        role=Roles.query.filter_by(nombre='secretario').one()
        person=Personal(nombres='Secretaría',apellido_paterno='Sistemas',estado='activo')
        db.session.add(person);db.session.flush()
        password=secrets.token_urlsafe(18)
        user=Usuarios(correo=email,id_personal=person.id_personal,estado='activo',contrasena_hash=bcrypt.generate_password_hash(password).decode())
        db.session.add(user);db.session.flush()
        db.session.add(UsuarioRoles(id_usuario=user.id_usuario,id_rol=role.id_rol))
        db.session.add(AccountProfile(user_id=user.id_usuario,names='Secretaría',surnames='Sistemas',must_change_password=True))
        db.session.commit()
        click.echo('Cuenta local de Secretaría: '+email+'\nContraseña temporal: '+password+'\nCámbiala al iniciar sesión. Esta cuenta no crea un buzón institucional.')

    @app.cli.command('upgrade-security')
    def upgrade_security():
        from app.models import EmailChallenge
        EmailChallenge.__table__.create(db.engine, checkfirst=True)
        click.echo('Tabla de verificación creada.')

    @app.cli.command('upgrade-tracking')
    def upgrade_tracking():
        from app.models import (PadronSeguimiento, ImportacionSeguimiento, FormacionSeguimiento, ControlSeguimiento, AvisoComunidad, AuditoriaSeguimiento)
        for model in (PadronSeguimiento, ImportacionSeguimiento, FormacionSeguimiento, ControlSeguimiento, AvisoComunidad, AuditoriaSeguimiento):
            model.__table__.create(db.engine, checkfirst=True)
        click.echo('Módulos de seguimiento habilitados. Datos conservados.')

    @app.cli.command('upgrade-students')
    def upgrade_students():
        from app.models import Estudiantes
        Estudiantes.__table__.create(db.engine, checkfirst=True)
        if not Roles.query.filter_by(nombre='estudiante').first():
            db.session.add(Roles(nombre='estudiante', descripcion='Estudiante AL validado con UNDAC'))
            db.session.commit()
        click.echo('Soporte de estudiantes habilitado; datos existentes conservados.')

    @app.cli.command('upgrade-school')
    def upgrade_school():
        """Alinea la instalación al ámbito único de la Escuela de Sistemas.

        Es idempotente: conserva personas, egresados y asignaciones históricas.
        Solo normaliza los nombres académicos y convierte el antiguo rol de
        docente responsable en coordinador, que es el rol vigente en esta
        instalación.
        """
        from datetime import date
        from app.models import (Facultades, ProgramasEstudio, Roles,
                                UsuarioRoles, AsignacionesPersonal)

        facultad = Facultades.query.filter(
            Facultades.nombre.in_((
                'Facultad de Ingeniería de Sistemas',
                'Facultad Demo de Ingeniería',
            ))
        ).first()
        if not facultad:
            facultad = Facultades(
                nombre='Facultad de Ingeniería de Sistemas',
                codigo='FIS', estado='activo'
            )
            db.session.add(facultad)
            db.session.flush()
        else:
            facultad.nombre = 'Facultad de Ingeniería de Sistemas'
            facultad.estado = 'activo'

        programas = ProgramasEstudio.query.filter_by(id_facultad=facultad.id_facultad).all()
        programa = next((p for p in programas if p.nombre == 'Ingeniería de Sistemas y Computación'), None)
        if not programa:
            programa = next((p for p in programas if 'sistemas' in (p.nombre or '').lower()), None)
        if not programa:
            programa = ProgramasEstudio(
                id_facultad=facultad.id_facultad,
                nombre='Ingeniería de Sistemas y Computación',
                codigo='ISC', estado='activo'
            )
            db.session.add(programa)
        else:
            programa.nombre = 'Ingeniería de Sistemas y Computación'
            programa.estado = 'activo'
        db.session.flush()

        coordinador = Roles.query.filter_by(nombre='coordinador').first()
        docente = Roles.query.filter_by(nombre='docente_responsable').first()
        if coordinador and docente:
            for assignment in AsignacionesPersonal.query.filter_by(id_rol=docente.id_rol).all():
                exists = AsignacionesPersonal.query.filter_by(
                    id_personal=assignment.id_personal, id_rol=coordinador.id_rol,
                    id_programa=assignment.id_programa, id_facultad=assignment.id_facultad,
                    estado=assignment.estado
                ).first()
                if exists:
                    db.session.delete(assignment)
                else:
                    assignment.id_rol = coordinador.id_rol
            for link in UsuarioRoles.query.filter_by(id_rol=docente.id_rol).all():
                if not UsuarioRoles.query.filter_by(id_usuario=link.id_usuario, id_rol=coordinador.id_rol).first():
                    db.session.add(UsuarioRoles(id_usuario=link.id_usuario, id_rol=coordinador.id_rol))
                db.session.delete(link)

        db.session.commit()
        click.echo('Ámbito actualizado: Escuela de Sistemas y Computación. Datos conservados.')

    @app.cli.command('create-admin')
    @click.option('--email', prompt='Correo del administrador')
    @click.option('--password', prompt='Contraseña', hide_input=True, confirmation_prompt=True)
    def create_admin(email, password):
        if not 12 <= len(password) or len(password.encode()) > 72:
            raise click.ClickException('Usa al menos 12 caracteres y como máximo 72 bytes.')
        if Usuarios.query.filter_by(correo=email).first():
            raise click.ClickException('El correo ya existe.')
        from email_validator import validate_email, EmailNotValidError
        try:
            email = validate_email(email, check_deliverability=False).normalized
        except EmailNotValidError as error:
            raise click.ClickException(str(error))
        role = Roles.query.filter_by(nombre='administrador').first()
        if not role:
            role = Roles(nombre='administrador', descripcion='Administra el sistema')
            db.session.add(role)
            db.session.flush()
        person = Personal(nombres='Administrador', apellido_paterno='Sistema', estado='activo')
        db.session.add(person)
        db.session.flush()
        user = Usuarios(correo=email, id_personal=person.id_personal, estado='activo', contrasena_hash=bcrypt.generate_password_hash(password).decode())
        db.session.add(user)
        db.session.flush()
        db.session.add(UsuarioRoles(id_usuario=user.id_usuario, id_rol=role.id_rol))
        db.session.commit()
        click.echo('Administrador creado.')
