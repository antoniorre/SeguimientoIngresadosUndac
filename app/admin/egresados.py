# app/admin/egresados.py
from flask import render_template, request, redirect, url_for, flash, send_file, jsonify
from flask_login import login_required, current_user
from app.admin import admin
from app.admin.helpers import requiere_rol, _alcance_programas, _facultades_de_coordinador
from app.extensions import db
from app.models import Egresados, Curriculas, ProgramasEstudio, Facultades, Empleos, TrayectoriaAcademica, Certificados
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
import io


@admin.route('/admin/egresados')
@login_required
@requiere_rol('administrador', 'utsag', 'coordinador', 'docente_responsable', 'secretario')
def egresados():
    rol_activo = current_user.rol_activo_nombre()
    alcance    = _alcance_programas(rol_activo, current_user.id_personal)

    # Convertimos a diccionario mutable y removemos 'pagina' si viene en la URL
    filtros = request.args.to_dict()
    filtros.pop('pagina', None)

    q = Egresados.query.join(Curriculas, Egresados.id_curricula == Curriculas.id_curricula)

    if alcance is not None:
        q = q.filter(Curriculas.id_programa.in_(alcance)) if alcance else q.filter(db.literal(False))

    id_facultad = request.args.get('id_facultad', type=int)
    id_programa = request.args.get('id_programa', type=int)

    if id_programa:
        q = q.filter(Curriculas.id_programa == id_programa)
    elif id_facultad:
        q = q.join(ProgramasEstudio, Curriculas.id_programa == ProgramasEstudio.id_programa)\
             .filter(ProgramasEstudio.id_facultad == id_facultad)

    buscar        = filtros.get('buscar', '').strip()
    genero        = filtros.get('genero', '')
    curricula     = filtros.get('curricula', '')
    anio_ingreso  = filtros.get('anio_ingreso', '')
    anio_egreso   = filtros.get('anio_egreso', '')
    letra_periodo = filtros.get('letra_periodo', '')
    nivel         = filtros.get('nivel', '')

    if buscar:
        like = f'%{buscar}%'
        q = q.filter(db.or_(
            Egresados.nombres.ilike(like), Egresados.apellido_paterno.ilike(like),
            Egresados.apellido_materno.ilike(like), Egresados.codigo_universitario.ilike(like),
            Egresados.dni.ilike(like), Egresados.telefono.ilike(like),
            Egresados.correo_institucional.ilike(like), Egresados.correo_personal.ilike(like),
        ))
    if genero:        q = q.filter(Egresados.genero == genero)
    if curricula:      q = q.filter(Curriculas.nombre.ilike(f'%{curricula}%'))
    if anio_ingreso:   q = q.filter(Egresados.anio_ingreso == anio_ingreso)
    if anio_egreso:    q = q.filter(Egresados.anio_egreso == anio_egreso)
    if letra_periodo:  q = q.filter(Egresados.periodo.ilike(f'%{letra_periodo}'))
    if nivel:
        jerarquia = ['egresado', 'bachiller', 'titulado', 'maestria', 'doctorado', 'phd']
        if nivel.startswith('solo_'):
            q = q.filter(Egresados.nivel_maximo == nivel.replace('solo_', ''))
        elif nivel in jerarquia:
            q = q.filter(Egresados.nivel_maximo.in_(jerarquia[jerarquia.index(nivel):]))

    total    = q.count()
    pagina   = request.args.get('pagina', 1, type=int)
    paginado = q.order_by(Egresados.apellido_paterno).paginate(page=pagina, per_page=30, error_out=False)

    curriculas = [r[0] for r in db.session.query(Curriculas.nombre).distinct() if r[0]]
    anios_ing  = sorted([r[0] for r in db.session.query(Egresados.anio_ingreso).distinct() if r[0]])
    anios_eg   = sorted([r[0] for r in db.session.query(Egresados.anio_egreso).distinct()  if r[0]])

    if rol_activo in ('administrador', 'coordinador'):
        facultades = Facultades.query.order_by(Facultades.nombre).all()
    elif rol_activo == 'coordinador':
        ids_fac = _facultades_de_coordinador(current_user.id_personal)
        facultades = Facultades.query.filter(Facultades.id_facultad.in_(ids_fac)).order_by(Facultades.nombre).all() if ids_fac else []
    else:
        facultades = []

    programas = ProgramasEstudio.query.filter_by(id_facultad=id_facultad)\
                    .order_by(ProgramasEstudio.nombre).all() if id_facultad else []

    return render_template('admin/egresados.html',
        egresados=paginado.items, total=total, hay_filtro=True, paginacion=paginado,
        curriculas=curriculas, anios_ing=anios_ing, anios_eg=anios_eg,
        filtros=filtros, rol_activo=rol_activo,
        facultades=facultades, programas=programas,
        id_facultad=id_facultad, id_programa=id_programa)


@admin.route('/admin/egresados/<int:id>')
@login_required
@requiere_rol('administrador', 'utsag', 'coordinador', 'docente_responsable', 'secretario')
def ver_egresado(id):
    e = Egresados.query.get_or_404(id)
    rol_activo = current_user.rol_activo_nombre()
    alcance = _alcance_programas(rol_activo, current_user.id_personal)

    if alcance is not None:
        id_programa = e.curricula.id_programa if e.curricula else None
        if id_programa not in alcance:
            flash('No tienes permiso para ver este egresado.', 'danger')
            return redirect(url_for('admin.egresados'))

    return render_template('admin/ver_egresado.html', e=e)


@admin.route('/admin/egresados/exportar')
@login_required
@requiere_rol('administrador', 'utsag', 'coordinador', 'docente_responsable', 'secretario')
def exportar_egresados():
    rol_activo = current_user.rol_activo_nombre()
    alcance    = _alcance_programas(rol_activo, current_user.id_personal)

    q = Egresados.query.join(Curriculas, Egresados.id_curricula == Curriculas.id_curricula)

    if alcance is not None:
        q = q.filter(Curriculas.id_programa.in_(alcance)) if alcance else q.filter(db.literal(False))

    id_facultad = request.args.get('id_facultad', type=int)
    id_programa = request.args.get('id_programa', type=int)
    if id_programa:
        q = q.filter(Curriculas.id_programa == id_programa)
    elif id_facultad:
        q = q.join(ProgramasEstudio, Curriculas.id_programa == ProgramasEstudio.id_programa)\
             .filter(ProgramasEstudio.id_facultad == id_facultad)

    buscar        = request.args.get('buscar', '').strip()
    genero        = request.args.get('genero', '')
    curricula     = request.args.get('curricula', '')
    anio_ingreso  = request.args.get('anio_ingreso', '')
    anio_egreso   = request.args.get('anio_egreso', '')
    letra_periodo = request.args.get('letra_periodo', '')
    nivel         = request.args.get('nivel', '')

    if buscar:
        like = f'%{buscar}%'
        q = q.filter(db.or_(
            Egresados.nombres.ilike(like), Egresados.apellido_paterno.ilike(like),
            Egresados.apellido_materno.ilike(like), Egresados.codigo_universitario.ilike(like),
            Egresados.dni.ilike(like),
        ))
    if genero:        q = q.filter(Egresados.genero == genero)
    if curricula:      q = q.filter(Curriculas.nombre.ilike(f'%{curricula}%'))
    if anio_ingreso:   q = q.filter(Egresados.anio_ingreso == anio_ingreso)
    if anio_egreso:    q = q.filter(Egresados.anio_egreso == anio_egreso)
    if letra_periodo:  q = q.filter(Egresados.periodo.ilike(f'%{letra_periodo}'))
    if nivel:
        jerarquia = ['egresado', 'bachiller', 'titulado', 'maestria', 'doctorado', 'phd']
        if nivel.startswith('solo_'):
            q = q.filter(Egresados.nivel_maximo == nivel.replace('solo_', ''))
        elif nivel in jerarquia:
            q = q.filter(Egresados.nivel_maximo.in_(jerarquia[jerarquia.index(nivel):]))

    egresados = q.order_by(Egresados.apellido_paterno).all()

    columnas = [
        ('Código universitario', lambda e: e.codigo_universitario or ''),
        ('DNI',                  lambda e: e.dni),
        ('Apellido paterno',     lambda e: e.apellido_paterno),
        ('Apellido materno',     lambda e: e.apellido_materno or ''),
        ('Nombres',              lambda e: e.nombres),
        ('Correo institucional', lambda e: e.correo_institucional or ''),
        ('Teléfono',             lambda e: e.telefono or ''),
        ('Género',               lambda e: 'Masculino' if e.genero=='M' else 'Femenino' if e.genero=='F' else (e.genero or '')),
        ('Currícula',            lambda e: e.curricula.nombre if e.curricula else ''),
        ('Programa',             lambda e: e.curricula.programa.nombre if e.curricula else ''),
        ('Facultad',             lambda e: e.curricula.programa.facultad.nombre if e.curricula else ''),
        ('Año de ingreso',       lambda e: e.anio_ingreso or ''),
        ('Año de egreso',        lambda e: e.anio_egreso or ''),
        ('Período',              lambda e: e.periodo or ''),
        ('Provincia',            lambda e: e.provincia or ''),
        ('Región',               lambda e: e.region or ''),
        ('País',                 lambda e: e.pais),
        ('Nivel académico máximo', lambda e: e.nivel_maximo.capitalize()),
    ]

    def safe_export(value):
        if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
            return "'" + value
        return value
    if request.args.get('formato') == 'csv':
        import csv
        from flask import Response
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow([c[0] for c in columnas])
        for e in egresados:
            writer.writerow([safe_export(c[1](e)) for c in columnas])
        return Response('\ufeff' + buffer.getvalue(), content_type='text/csv; charset=utf-8', headers={'Content-Disposition':'attachment; filename=egresados.csv'})
    wb = Workbook()
    ws = wb.active
    ws.title = 'Egresados'
    ws.append([c[0] for c in columnas])
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill(start_color='003876', end_color='003876', fill_type='solid')
        cell.alignment = Alignment(horizontal='center')
    for e in egresados:
        ws.append([safe_export(c[1](e)) for c in columnas])
    for col in ws.columns:
        max_len = max((len(str(c.value)) for c in col if c.value), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 3, 35)

    mem = io.BytesIO()
    wb.save(mem)
    mem.seek(0)
    return send_file(mem, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', as_attachment=True, download_name='egresados.xlsx')


@admin.route('/admin/programas-por-facultad')
@login_required
@requiere_rol('administrador', 'utsag', 'coordinador', 'docente_responsable', 'secretario')
def programas_por_facultad():
    id_facultad = request.args.get('id_facultad', type=int)
    programas = ProgramasEstudio.query.filter_by(id_facultad=id_facultad)\
                                      .order_by(ProgramasEstudio.nombre).all()
    return jsonify([{'id': p.id_programa, 'nombre': p.nombre} for p in programas])


@admin.route('/admin/egresados/<int:id>/pdf')
@login_required
@requiere_rol('administrador', 'coordinador', 'utsag')
def exportar_egresado_pdf(id):
    from app.utils.cv_pdf import generar_cv
    from app.models import Habilidades
    e            = Egresados.query.get_or_404(id)
    empleos      = Empleos.query.filter_by(id_egresado=id)\
                                .order_by(Empleos.fecha_inicio.desc()).all()
    logros       = TrayectoriaAcademica.query.filter_by(id_egresado=id)\
                                .order_by(TrayectoriaAcademica.fecha_obtencion).all()
    todos_certificados = Certificados.query.filter_by(id_egresado=id).all()
    certificados = [c for c in todos_certificados if c.categoria != 'idioma']
    idiomas      = [c for c in todos_certificados if c.categoria == 'idioma']
    habilidades  = Habilidades.query.filter_by(id_egresado=id, tipo='habilidad').all()
    intereses    = Habilidades.query.filter_by(id_egresado=id, tipo='interes').all()

    pdf = generar_cv(e, empleos, logros, certificados, habilidades, intereses, idiomas)
    nombre = f"Perfil_{e.apellido_paterno}_{e.nombres.split()[0]}.pdf"
    return send_file(pdf, mimetype='application/pdf', as_attachment=True, download_name=nombre)
