# app/admin/personal.py
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.admin import admin
from app.admin.helpers import (requiere_rol, _facultades_de_coordinador,
                                _ids_personal_gestionado_por_coordinador,
                                _coordinador_gestiona_a)
from app.extensions import db, bcrypt
from app.models import Personal, Usuarios, Roles, UsuarioRoles, AsignacionesPersonal, Facultades, ProgramasEstudio
from app.school_scope import enabled as school_only, school_faculty_ids, school_program_ids
from datetime import date


@admin.route('/admin/personal')
@login_required
@requiere_rol('administrador')
def personal():
    rol_activo = current_user.rol_activo_nombre()

    if rol_activo == 'administrador':
        q = db.session.query(Personal, Usuarios).join(Usuarios, Usuarios.id_personal == Personal.id_personal)
        if rol_activo == 'utsag':
            q = q.filter(Personal.id_personal != 1)
        lista = q.order_by(Personal.apellido_paterno).all()

    return render_template('admin/personal.html', lista=lista, rol_activo=rol_activo)


@admin.route('/admin/personal/nuevo', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador')
def nuevo_personal():
    rol_activo = current_user.rol_activo_nombre()

    if rol_activo == 'administrador':
        roles_disponibles = Roles.query.filter(Roles.nombre.in_(['administrador', 'coordinador', 'secretario'])).all()
        facultades_disponibles = Facultades.query.filter(Facultades.id_facultad.in_(school_faculty_ids())).order_by(Facultades.nombre).all() if school_only() else Facultades.query.order_by(Facultades.nombre).all()
        programas_disponibles = []

    if request.method == 'POST':
        correo     = request.form.get('correo', '').strip()
        contrasena = request.form.get('contrasena', '').strip()
        ids_roles  = request.form.getlist('roles')
        ids_permitidos = {str(r.id_rol) for r in roles_disponibles}

        from email_validator import validate_email, EmailNotValidError
        try:
            correo = validate_email(correo, check_deliverability=False).normalized
        except EmailNotValidError:
            flash('Correo inválido.', 'danger')
            return redirect(url_for('admin.nuevo_personal'))
        if not request.form.get('nombres', '').strip() or not request.form.get('apellido_paterno', '').strip():
            flash('Completa nombres y apellido paterno.', 'danger')
            return redirect(url_for('admin.nuevo_personal'))
        if Usuarios.query.filter_by(correo=correo).first():
            flash('Ese correo ya está registrado.', 'warning')
            return redirect(url_for('admin.nuevo_personal'))

        if len(contrasena) < 12 or len(contrasena.encode('utf-8')) > 72:
            flash('La contraseña debe tener al menos 12 caracteres y como máximo 72 bytes.', 'warning')
            return redirect(url_for('admin.nuevo_personal'))

        if not ids_roles or not set(ids_roles).issubset(ids_permitidos):
            flash('Selección de roles inválida.', 'danger')
            return redirect(url_for('admin.nuevo_personal'))

        rol_coord   = Roles.query.filter_by(nombre='coordinador').first()
        rol_docente = None
        ids_facultades = request.form.getlist('facultades')
        ids_programas  = request.form.getlist('programas')

        if rol_coord and str(rol_coord.id_rol) in ids_roles and not ids_facultades:
            flash('Selecciona al menos una facultad para el coordinador.', 'warning')
            return redirect(url_for('admin.nuevo_personal'))

        nuevo = Personal(
            nombres          = request.form.get('nombres', '').strip(),
            apellido_paterno = request.form.get('apellido_paterno', '').strip(),
            apellido_materno = request.form.get('apellido_materno', '').strip() or None,
            telefono         = request.form.get('telefono', '').strip() or None,
            estado           = 'activo'
        )
        db.session.add(nuevo)
        db.session.flush()

        hash_clave = bcrypt.generate_password_hash(contrasena).decode('utf-8')
        usuario = Usuarios(correo=correo, contrasena_hash=hash_clave, id_personal=nuevo.id_personal)
        db.session.add(usuario)
        db.session.flush()

        for rid in ids_roles:
            db.session.add(UsuarioRoles(id_usuario=usuario.id_usuario, id_rol=int(rid)))

        if rol_coord and str(rol_coord.id_rol) in ids_roles:
            for idf in ids_facultades:
                db.session.add(AsignacionesPersonal(
                    id_personal=nuevo.id_personal, id_rol=rol_coord.id_rol,
                    id_facultad=int(idf), fecha_inicio=date.today()))

        db.session.commit()
        flash('Cuenta de personal creada correctamente.', 'success')
        return redirect(url_for('admin.personal'))

    return render_template('admin/nuevo_personal.html',
        roles=roles_disponibles, facultades=facultades_disponibles,
        programas=programas_disponibles, rol_activo=rol_activo)


@admin.route('/admin/personal/<int:id>/toggle', methods=['POST'])
@login_required
@requiere_rol('administrador')
def toggle_personal(id):
    persona = Personal.query.get_or_404(id)
    rol_activo = current_user.rol_activo_nombre()

    if persona.id_personal == current_user.id_personal:
        flash('No puedes desactivar tu propia cuenta.', 'danger')
        return redirect(url_for('admin.personal'))

    target_user = Usuarios.query.filter_by(id_personal=id).first()
    if target_user and target_user.es_admin() and rol_activo != 'administrador':
        from flask import abort
        abort(403)

    if persona.id_personal == 1:
        flash('Esta cuenta es la administradora nativa del sistema y no puede desactivarse.', 'danger')
        return redirect(url_for('admin.personal'))

    if rol_activo == 'coordinador' and not _coordinador_gestiona_a(current_user.id_personal, persona.id_personal):
        flash('No tienes permiso sobre esa cuenta.', 'danger')
        return redirect(url_for('admin.personal'))

    persona.estado = 'inactivo' if persona.estado == 'activo' else 'activo'
    db.session.commit()
    flash(f'Cuenta {"activada" if persona.estado == "activo" else "desactivada"}.', 'info')
    return redirect(url_for('admin.personal'))


@admin.route('/admin/personal/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador')
def editar_personal(id):
    persona = Personal.query.get_or_404(id)
    usuario = Usuarios.query.filter_by(id_personal=id).first()
    rol_activo = current_user.rol_activo_nombre()

    if usuario and usuario.es_admin() and rol_activo != 'administrador':
        flash('Esta cuenta es la administradora nativa del sistema y no puede editarse.', 'danger')
        return redirect(url_for('admin.personal'))

    roles_disponibles = Roles.query.filter(Roles.nombre.in_(['administrador', 'coordinador', 'secretario'])).all()
    facultades_disponibles = Facultades.query.filter(Facultades.id_facultad.in_(school_faculty_ids())).order_by(Facultades.nombre).all() if school_only() else Facultades.query.order_by(Facultades.nombre).all()
    programas_disponibles = []

    rol_coord   = Roles.query.filter_by(nombre='coordinador').first()
    rol_docente = None

    ids_roles_actuales = {r.id_rol for r in usuario.roles}
    ids_facultades_actuales = {a.id_facultad for a in persona.asignaciones
        if rol_coord and a.id_rol == rol_coord.id_rol and a.id_facultad and a.estado == 'activo'}
    ids_programas_actuales = {a.id_programa for a in persona.asignaciones
        if rol_docente and a.id_rol == rol_docente.id_rol and a.id_programa and a.estado == 'activo'}

    if request.method == 'POST':
        persona.nombres          = request.form.get('nombres', '').strip()
        persona.apellido_paterno = request.form.get('apellido_paterno', '').strip()
        persona.apellido_materno = request.form.get('apellido_materno', '').strip() or None
        persona.telefono         = request.form.get('telefono', '').strip() or None

        ids_roles = request.form.getlist('roles')
        ids_permitidos = {str(r.id_rol) for r in roles_disponibles}
        if not ids_roles or not set(ids_roles).issubset(ids_permitidos):
            from flask import abort
            abort(400)
        admin_role = Roles.query.filter_by(nombre='administrador').first()
        if usuario.id_usuario == current_user.id_usuario and usuario.es_admin() and str(admin_role.id_rol) not in ids_roles:
            from flask import abort
            abort(400, description='No puedes quitarte tu propio rol de administrador.')
        UsuarioRoles.query.filter_by(id_usuario=usuario.id_usuario).delete()
        for rid in ids_roles:
            db.session.add(UsuarioRoles(id_usuario=usuario.id_usuario, id_rol=int(rid)))

        if rol_coord:
            AsignacionesPersonal.query.filter_by(id_personal=id, id_rol=rol_coord.id_rol).delete()
            if str(rol_coord.id_rol) in ids_roles:
                for idf in request.form.getlist('facultades'):
                    db.session.add(AsignacionesPersonal(
                        id_personal=id, id_rol=rol_coord.id_rol,
                        id_facultad=int(idf), fecha_inicio=date.today()))
        nueva_clave = request.form.get('nueva_contrasena', '').strip()
        if nueva_clave:
            if len(nueva_clave) < 12 or len(nueva_clave.encode('utf-8')) > 72:
                flash('La nueva contraseña debe tener al menos 12 caracteres y como máximo 72 bytes.', 'warning')
                return redirect(url_for('admin.editar_personal', id=id))
            usuario.contrasena_hash = bcrypt.generate_password_hash(nueva_clave).decode('utf-8')

        db.session.commit()
        flash('Datos actualizados correctamente.', 'success')
        return redirect(url_for('admin.personal'))

    return render_template('admin/editar_personal.html',
        persona=persona, usuario=usuario, roles=roles_disponibles, rol_activo=rol_activo,
        facultades=facultades_disponibles, programas=programas_disponibles,
        ids_roles_actuales=ids_roles_actuales,
        ids_facultades_actuales=ids_facultades_actuales,
        ids_programas_actuales=ids_programas_actuales)
