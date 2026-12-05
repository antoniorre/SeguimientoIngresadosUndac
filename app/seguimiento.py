import csv
import io
import json
import re
import secrets
from zipfile import ZipFile, BadZipFile
from datetime import date, datetime, timedelta
from urllib.parse import urlsplit
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, Response
from flask_login import login_required, current_user
from email_validator import validate_email, EmailNotValidError
from openpyxl import load_workbook
from app.extensions import db
from app.models import (PadronSeguimiento, ImportacionSeguimiento, FormacionSeguimiento,
    ControlSeguimiento, AvisoComunidad, AuditoriaSeguimiento, Usuarios, Estudiantes,
    Egresados, Certificados, TrayectoriaAcademica, Empleos)

seguimiento = Blueprint('seguimiento', __name__)
COLUMNS = ['codigo', 'dni', 'nombres', 'apellidos', 'correo', 'estado', 'programa']
TIPOS = ('diplomado', 'capacitacion', 'curso', 'certificacion', 'especializacion', 'idioma')

def administrador(f):
    @wraps(f)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.rol_activo_nombre() != 'administrador': abort(403)
        return f(*args, **kwargs)
    return wrapper

def academico(f):
    @wraps(f)
    @login_required
    def wrapper(*args, **kwargs):
        from app.accounts import approved
        if not approved(): abort(403)
        return f(*args, **kwargs)
    return wrapper

def clean_link(value):
    value = (value or '').strip()
    if value and (len(value) > 500 or urlsplit(value).scheme not in ('https', 'http') or not urlsplit(value).hostname):
        raise ValueError('El enlace debe ser una dirección HTTP o HTTPS válida.')
    return value

def required(name, limit):
    value = request.form.get(name, '').strip()
    if not value or len(value) > limit: raise ValueError(f'Revisa {name}: es obligatorio y admite hasta {limit} caracteres.')
    return value

def audit(action):
    db.session.add(AuditoriaSeguimiento(autor=current_user.id_usuario, accion=action))

from app.roster_import import read_rows, validate_rows

def parse_roster(file):
    rows=read_rows(file)
    errors=validate_rows(rows)
    if errors: raise ValueError(' '.join(errors))
    return rows

@seguimiento.route('/admin/padron', methods=['GET','POST'])
@administrador
def padron():
    preview = None
    if request.method == 'POST':
        try:
            rows = [{key:'' for key in COLUMNS}] if request.form.get('accion') == 'manual' else read_rows(request.files.get('archivo'))
            preview = ImportacionSeguimiento(id=secrets.token_hex(24),autor=current_user.id_usuario,filas=json.dumps(rows,ensure_ascii=False))
            db.session.add(preview);db.session.commit()
            return render_template('seguimiento/importar.html', preview=preview, rows=rows, errores=validate_rows(rows), registros=[])
        except (ValueError, OSError) as error: flash(str(error),'danger')
    records=PadronSeguimiento.query.order_by(PadronSeguimiento.actualizado.desc()).limit(100).all()
    return render_template('seguimiento/importar.html', preview=None, rows=[],registros=records)

@seguimiento.post('/admin/padron/<string:token>/confirmar')
@administrador
def confirmar_importacion(token):
    item=ImportacionSeguimiento.query.filter_by(id=token,autor=current_user.id_usuario).first_or_404()
    if item.aplicado or item.creado < datetime.utcnow()-timedelta(minutes=20): abort(409)
    try:
        rows=json.loads(request.form['filas']) if 'filas' in request.form else json.loads(item.filas)
        if not isinstance(rows,list): raise ValueError
    except (ValueError,TypeError): abort(400)
    errors=validate_rows(rows)
    if errors:
        return render_template('seguimiento/importar.html',preview=item,rows=rows,errores=errors,registros=[]), 400
    changed=ImportacionSeguimiento.query.filter_by(id=token,aplicado=False).update({'aplicado':True})
    if not changed: db.session.rollback();abort(409)
    for values in rows:
        record=PadronSeguimiento.query.filter_by(codigo=values['codigo']).first()
        if not record: record=PadronSeguimiento();db.session.add(record)
        for key,value in values.items(): setattr(record,key,value)
        record.actualizado=datetime.utcnow()
    item.filas='[]'
    audit(f'Importación de padrón: {len(rows)} registros')
    db.session.commit();flash(f'{len(rows)} registros guardados. No se crearon contraseñas ni se cambiaron permisos.','success')
    return redirect(url_for('seguimiento.padron'))

@seguimiento.get('/admin/padron/plantilla.csv')
@administrador
def plantilla():
    return Response(','.join(COLUMNS)+'\r\n',mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=plantilla_padron.csv'})

@seguimiento.route('/mi-seguimiento',methods=['GET','POST'])
@academico
def mi_seguimiento():
    if request.method == 'POST':
        try:
            if request.form.get('accion') == 'confirmar':
                control=db.session.get(ControlSeguimiento,current_user.id_usuario)
                if not control: control=ControlSeguimiento(id_usuario=current_user.id_usuario);db.session.add(control)
                control.confirmado=datetime.utcnow()
                audit('Confirmación de actualización de seguimiento')
            else:
                tipo=required('tipo',30)
                if tipo not in TIPOS: raise ValueError('Tipo de formación inválido.')
                fecha=date.fromisoformat(required('fecha',10))
                if fecha > date.today(): raise ValueError('La fecha de finalización no puede ser futura.')
                horas=int(request.form.get('horas','0'))
                if not 0 <= horas <= 10000: raise ValueError('Las horas deben estar entre 0 y 10000.')
                record=FormacionSeguimiento(id_usuario=current_user.id_usuario,tipo=tipo,nombre=required('nombre',255),institucion=required('institucion',200),horas=horas,fecha=fecha,enlace=clean_link(request.form.get('enlace')))
                db.session.add(record);audit('Registro de formación')
            db.session.commit();flash('Seguimiento actualizado.','success')
            return redirect(url_for('seguimiento.mi_seguimiento'))
        except (ValueError,TypeError) as error: db.session.rollback();flash(str(error),'danger')
    rows=FormacionSeguimiento.query.filter_by(id_usuario=current_user.id_usuario).order_by(FormacionSeguimiento.fecha.desc()).all()
    certificados=Certificados.query.filter_by(id_egresado=current_user.id_egresado).all() if current_user.id_egresado else []
    return render_template('seguimiento/formacion.html',rows=rows,tipos=TIPOS,control=db.session.get(ControlSeguimiento,current_user.id_usuario),certificados=certificados)

@seguimiento.post('/mi-seguimiento/<int:id>/eliminar')
@academico
def eliminar_formacion(id):
    record=FormacionSeguimiento.query.filter_by(id=id,id_usuario=current_user.id_usuario).first_or_404()
    if record.revision == 'verificado': abort(409)
    db.session.delete(record);audit('Eliminación de formación pendiente');db.session.commit()
    return redirect(url_for('seguimiento.mi_seguimiento'))

@seguimiento.get('/admin/seguimiento')
@administrador
def panel():
    cutoff=datetime.utcnow()-timedelta(days=180)
    rows=FormacionSeguimiento.query.order_by(FormacionSeguimiento.actualizado.desc()).limit(200).all()
    usuarios=Usuarios.query.outerjoin(Estudiantes,Estudiantes.id_usuario==Usuarios.id_usuario).filter(db.or_(Usuarios.id_egresado.isnot(None),Estudiantes.id_usuario.isnot(None))).all()
    controls={c.id_usuario:c.confirmado for c in ControlSeguimiento.query.all()}
    pending=sum(1 for u in usuarios if not controls.get(u.id_usuario) or controls[u.id_usuario]<cutoff)
    return render_template('seguimiento/panel.html',rows=rows,usuarios=usuarios,controls=controls,pendientes=pending,padron=PadronSeguimiento.query.count(),auditoria=AuditoriaSeguimiento.query.order_by(AuditoriaSeguimiento.fecha.desc()).limit(30).all())

@seguimiento.get('/admin/seguimiento/<int:id>')
@administrador
def ficha(id):
    usuario=db.get_or_404(Usuarios,id)
    formaciones=FormacionSeguimiento.query.filter_by(id_usuario=id).all()
    egresado=db.session.get(Egresados,usuario.id_egresado) if usuario.id_egresado else None
    return render_template('seguimiento/ficha.html',usuario=usuario,formaciones=formaciones,egresado=egresado,certificados=egresado.certificados if egresado else [],empleos=egresado.empleos if egresado else [],trayectoria=egresado.trayectoria if egresado else [])

@seguimiento.post('/admin/seguimiento/<int:id>/revisar')
@administrador
def revisar(id):
    record=db.get_or_404(FormacionSeguimiento,id)
    state=request.form.get('revision')
    if state not in ('pendiente','verificado','observado'): abort(400)
    record.revision=state;record.actualizado=datetime.utcnow();audit(f'Revisión de formación {id}: {state}');db.session.commit()
    return redirect(url_for('seguimiento.panel'))

@seguimiento.get('/avisos')
def avisos():
    from app.accounts import approved, staff
    target=current_user.rol_activo_nombre() if staff() else ('egresado' if approved() else 'estudiante')
    query=AvisoComunidad.query.filter(AvisoComunidad.activo.is_(True),db.or_(AvisoComunidad.vence.is_(None),AvisoComunidad.vence>=date.today()))
    if target != 'administrador':query=query.filter(AvisoComunidad.destinatario.in_(['todos',target]))
    return render_template('seguimiento/avisos.html',avisos=query.order_by(AvisoComunidad.creado.desc()).limit(100).all())

@seguimiento.get('/admin/avisos')
@administrador
def administrar_avisos():
    return render_template('seguimiento/avisos_admin.html',avisos=AvisoComunidad.query.order_by(AvisoComunidad.creado.desc()).limit(200).all())

@seguimiento.route('/admin/avisos/nuevo',methods=['GET','POST'])
@seguimiento.route('/admin/avisos/<int:id>/editar',methods=['GET','POST'])
@administrador
def editar_aviso(id=None):
    record=db.get_or_404(AvisoComunidad,id) if id else None
    if request.method == 'POST':
        try:
            titulo=required('titulo',180);contenido=required('contenido',5000)
            target=request.form.get('destinatario')
            if target not in ('todos','estudiante','egresado'):raise ValueError('Destinatario inválido.')
            enlace=clean_link(request.form.get('enlace'))
            vence=date.fromisoformat(request.form['vence']) if request.form.get('vence') else None
            image=record.imagen if record else None
            upload=request.files.get('imagen')
            if upload and upload.filename:
                from app.helpers import guardar_archivo
                image=guardar_archivo(upload,'ofertas')
                if not image:raise ValueError('Selecciona una imagen JPG, PNG o WebP válida.')
            if not record:record=AvisoComunidad(autor=current_user.id_usuario);db.session.add(record)
            record.titulo=titulo;record.contenido=contenido;record.destinatario=target;record.enlace=enlace;record.vence=vence;record.imagen=image;record.activo=request.form.get('activo')=='on'
            audit('Edición/publicación de aviso');db.session.commit()
            return redirect(url_for('seguimiento.administrar_avisos'))
        except (ValueError,TypeError) as error:db.session.rollback();flash(str(error),'danger')
    return render_template('seguimiento/aviso_form.html',aviso=record)


@seguimiento.get('/admin/padron/<int:id>/editar')
@administrador
def editar_padron(id):
    record=db.get_or_404(PadronSeguimiento,id)
    rows=[{key:getattr(record,key) for key in COLUMNS}]
    draft=ImportacionSeguimiento(id=secrets.token_hex(24),autor=current_user.id_usuario,filas=json.dumps(rows,ensure_ascii=False))
    db.session.add(draft);db.session.commit()
    return render_template('seguimiento/importar.html',preview=draft,rows=rows,errores=[],registros=[])
