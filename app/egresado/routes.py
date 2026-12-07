# app/egresado/routes.py
from functools import wraps
from flask import render_template, redirect, url_for, flash, request, send_file
from flask_login import login_required, current_user
from app.egresado import egresado
from app.extensions import db
from app.models import (
    Egresados, Empleos, Empresas, Usuarios, TrayectoriaAcademica,
    Certificados, Habilidades, Sectores
)
from app.helpers import guardar_archivo


# ============================================
# UTILIDADES Y DECORADORES
# ============================================

def solo_egresado(f):
    @wraps(f)
    def decorado(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.es_egresado():
            flash('Acceso no permitido.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorado


# ============================================
# PERFIL
# ============================================

@egresado.route('/perfil')
@login_required
@solo_egresado
def perfil():
    e = Egresados.query.get(current_user.id_egresado)
    return render_template('egresado/perfil.html', e=e)


@egresado.route('/perfil/editar', methods=['GET', 'POST'])
@login_required
@solo_egresado
def editar_perfil():
    e = Egresados.query.get(current_user.id_egresado)

    if request.method == 'POST':
        correo_inst = request.form.get('correo_institucional', '').strip()
        if correo_inst and correo_inst != e.correo_institucional:
            existe = Usuarios.query.filter(
                Usuarios.correo == correo_inst,
                Usuarios.id_usuario != current_user.id_usuario
            ).first()
            if existe:
                flash('Ese correo ya está en uso por otra cuenta.', 'danger')
                return render_template('egresado/editar_perfil.html', e=e)
            e.correo_institucional = correo_inst
            current_user.correo    = correo_inst

        e.correo_personal = request.form.get('correo_personal', '').strip()
        e.telefono        = request.form.get('telefono', '').strip()
        e.distrito        = request.form.get('distrito', '').strip()
        e.provincia       = request.form.get('provincia', '').strip()
        e.region          = request.form.get('region', '').strip()
        e.pais            = request.form.get('pais', '').strip() or 'Perú'
        e.linkedin        = request.form.get('linkedin', '').strip()
        e.facebook        = request.form.get('facebook', '').strip()
        e.tiktok          = request.form.get('tiktok', '').strip()

        anio_egreso = request.form.get('anio_egreso', '').strip()
        if anio_egreso:
            try:
                anio_egreso_int = int(anio_egreso)
                if 1990 <= anio_egreso_int <= 2100:
                    e.anio_egreso = anio_egreso_int
            except ValueError:
                pass  # si escriben algo no numérico, se ignora silenciosamente

        e.periodo = request.form.get('periodo', '').strip() or None

        foto = request.files.get('foto')
        if foto and foto.filename:
            ruta = guardar_archivo(foto, 'fotos')
            if ruta:
                e.foto = ruta
            else:
                flash('Formato de foto no permitido. Usa PNG, JPG o WEBP.', 'warning')

        db.session.commit()
        flash('Perfil actualizado correctamente.', 'success')
        return redirect(url_for('egresado.perfil'))

    habilidades_l = Habilidades.query.filter_by(id_egresado=e.id_egresado, tipo='habilidad').all()
    intereses_l   = Habilidades.query.filter_by(id_egresado=e.id_egresado, tipo='interes').all()
    return render_template('egresado/editar_perfil.html', e=e, habilidades=habilidades_l, intereses=intereses_l)


# ============================================
# EMPLEOS
# ============================================

@egresado.route('/empleos')
@login_required
@solo_egresado
def empleos():
    lista = Empleos.query.filter_by(id_egresado=current_user.id_egresado)\
                         .order_by(Empleos.es_actual.desc(), Empleos.fecha_inicio.desc()).all()
    return render_template('egresado/empleos.html', empleos=lista)


@egresado.route('/empleos/nuevo', methods=['GET', 'POST'])
@login_required
@solo_egresado
def nuevo_empleo():
    sectores = Sectores.query.order_by(Sectores.nombre).all()
    empresas = Empresas.query.filter_by(estado='activa').order_by(Empresas.razon_social).all()

    if request.method == 'POST':
        id_empresa = request.form.get('id_empresa', type=int)

        # Si no seleccionó una empresa existente, creamos/sugerimos una nueva
        if not id_empresa:
            ruc = request.form.get('ruc', '').strip() or None
            razon_social = request.form.get('razon_social', '').strip()

            if not razon_social:
                flash('La razón social de la empresa es obligatoria.', 'danger')
                return render_template('egresado/nuevo_empleo.html', empresas=empresas, sectores=sectores, form_data=request.form)

            if ruc:
                emp_existente = Empresas.query.filter_by(ruc=ruc).first()
                if emp_existente:
                    flash(f'El RUC ingresado ya pertenece a la empresa: {emp_existente.nombre_display()}', 'warning')
                    return render_template('egresado/nuevo_empleo.html', empresas=empresas, sectores=sectores, form_data=request.form)

            # Crear la empresa en estado pendiente
            nueva_emp = Empresas(
                ruc=ruc,
                razon_social=razon_social,
                nombre_comercial=request.form.get('nombre_comercial', '').strip() or None,
                id_sector=request.form.get('id_sector', type=int),
                tipo_empresa=request.form.get('tipo_empresa', '').strip() or None,
                direccion=request.form.get('direccion', '').strip() or None,
                distrito=request.form.get('distrito', '').strip() or None,
                provincia=request.form.get('provincia', '').strip() or None,
                region=request.form.get('region', '').strip() or None,
                pais=request.form.get('pais', '').strip() or 'Perú',
                telefono=request.form.get('telefono_empresa', '').strip() or None,
                sitio_web=request.form.get('sitio_web', '').strip() or None,
                estado='pendiente',
                sugerido_por=current_user.id_egresado
            )
            db.session.add(nueva_emp)
            db.session.flush()  # Para obtener el id_empresa generado
            id_empresa = nueva_emp.id_empresa

        # Crear el empleo
        es_actual = 1 if request.form.get('es_actual') else 0
        fecha_fin = None if es_actual else (request.form.get('fecha_fin') or None)

        empleo = Empleos(
            id_egresado=current_user.id_egresado,
            id_empresa=id_empresa,
            cargo=request.form.get('cargo', '').strip(),
            tipo_contrato=request.form.get('tipo_contrato', '').strip() or None,
            fecha_inicio=request.form.get('fecha_inicio'),
            fecha_fin=fecha_fin,
            es_actual=es_actual,
            funciones=request.form.get('funciones', '').strip() or None,
        )
        db.session.add(empleo)
        db.session.commit()

        flash('Empleo registrado correctamente.', 'success')
        return redirect(url_for('egresado.empleos'))

    return render_template('egresado/nuevo_empleo.html', empresas=empresas, sectores=sectores, form_data=None)


@egresado.route('/empleos/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@solo_egresado
def editar_empleo(id):
    empleo = Empleos.query.get_or_404(id)
    if empleo.id_egresado != current_user.id_egresado:
        flash('No tienes permiso para editar este empleo.', 'danger')
        return redirect(url_for('egresado.empleos'))

    empresas = Empresas.query.filter_by(estado='activa').order_by(Empresas.razon_social).all()

    if request.method == 'POST':
        es_actual = 1 if request.form.get('es_actual') else 0
        fecha_fin = None if es_actual else (request.form.get('fecha_fin') or None)

        empleo.id_empresa = request.form.get('id_empresa', type=int)
        empleo.cargo = request.form.get('cargo', '').strip()
        empleo.tipo_contrato = request.form.get('tipo_contrato', '').strip() or None
        empleo.fecha_inicio = request.form.get('fecha_inicio')
        empleo.fecha_fin = fecha_fin
        empleo.es_actual = es_actual
        empleo.funciones = request.form.get('funciones', '').strip() or None

        db.session.commit()
        flash('Empleo actualizado correctamente.', 'success')
        return redirect(url_for('egresado.empleos'))

    return render_template('egresado/editar_empleo.html', empleo=empleo, empresas=empresas)


@egresado.route('/empleos/<int:id>/eliminar', methods=['POST'])
@login_required
@solo_egresado
def eliminar_empleo(id):
    empleo = Empleos.query.get_or_404(id)
    if empleo.id_egresado != current_user.id_egresado:
        flash('No tienes permiso para eliminar este empleo.', 'danger')
        return redirect(url_for('egresado.empleos'))

    db.session.delete(empleo)
    db.session.commit()
    flash('Empleo eliminado.', 'info')
    return redirect(url_for('egresado.empleos'))

# ============================================
# TRAYECTORIA ACADEMICA (TITULOS Y GRADOS)
# ============================================

@egresado.route('/trayectoria')
@login_required
@solo_egresado
def trayectoria():
    e = Egresados.query.get(current_user.id_egresado)
    logros = TrayectoriaAcademica.query.filter_by(id_egresado=e.id_egresado)\
                                       .order_by(TrayectoriaAcademica.fecha_obtencion).all()
    return render_template('egresado/trayectoria.html', e=e, logros=logros)


@egresado.route('/trayectoria/<int:id>/eliminar', methods=['POST'])
@login_required
@solo_egresado
def eliminar_logro(id):
    logro = TrayectoriaAcademica.query.get_or_404(id)
    if logro.id_egresado != current_user.id_egresado:
        flash('No tienes permiso.', 'danger')
        return redirect(url_for('egresado.trayectoria'))
    db.session.delete(logro)
    db.session.commit()
    flash('Registro eliminado.', 'info')
    return redirect(url_for('egresado.trayectoria'))


@egresado.route('/trayectoria/nuevo', methods=['GET', 'POST'])
@login_required
@solo_egresado
def nuevo_grado_titulo():
    e = Egresados.query.get(current_user.id_egresado)

    if request.method == 'POST':
        tipo = request.form.get('tipo', '').strip()
        from datetime import date
        try:
            fecha = date.fromisoformat(request.form.get('fecha_obtencion', ''))
            if tipo not in ('bachiller', 'titulado', 'maestria', 'doctorado', 'phd'):
                raise ValueError()
        except ValueError:
            flash('Selecciona un grado y una fecha válidos.', 'warning')
            return redirect(url_for('egresado.nuevo_grado_titulo'))
        logro = TrayectoriaAcademica(
            id_egresado     = e.id_egresado,
            tipo            = tipo,  # 'bachiller' | 'titulado' | 'maestria' | 'doctorado' | 'phd'
            grado_titulo    = request.form.get('grado_titulo', '').strip(),
            institucion     = request.form.get('institucion', '').strip() or 'Universidad Nacional Daniel Alcides Carrión',
            fecha_obtencion = fecha,
            fuente          = 'DECLARADO_POR_USUARIO',
        )
        db.session.add(logro)
        db.session.flush()
        db.session.refresh(e)
        # TiDB no ejecuta triggers MySQL: mantener el nivel también desde la app.
        e.incorporar_grado(tipo)
        db.session.commit()

        flash('Grado o título registrado correctamente.', 'success')
        return redirect(url_for('egresado.trayectoria'))

    nombre_programa = e.curricula.programa.nombre if e.curricula else ''
    return render_template('egresado/nuevo_grado_titulo.html', e=e, nombre_programa=nombre_programa)


# ============================================
# Certificados y especializaciones
# ============================================

@egresado.route('/certificados')
@login_required
@solo_egresado
def certificados():
    e = Egresados.query.get(current_user.id_egresado)
    lista = Certificados.query.filter_by(id_egresado=e.id_egresado)\
                              .order_by(Certificados.fecha_emision.desc()).all()
    externos = [c for c in lista if c.tipo == 'externo']
    internos = [c for c in lista if c.tipo == 'interno']
    return render_template('egresado/certificados.html', externos=externos, internos=internos)


@egresado.route('/certificados/nuevo', methods=['GET', 'POST'])
@login_required
@solo_egresado
def nuevo_certificado():
    if request.method == 'POST':
        cert = Certificados(
            id_egresado         = current_user.id_egresado,
            nombre              = request.form.get('nombre', '').strip(),
            institucion_emisora = request.form.get('institucion_emisora', '').strip(),
            tipo                = 'externo',
            categoria           = request.form.get('categoria', 'curso'),
            nivel_idioma        = request.form.get('nivel_idioma') or None,
            fecha_emision       = request.form.get('fecha_emision') or None,
            url_credencial      = request.form.get('url_credencial', '').strip() or None,
        )
        db.session.add(cert)
        db.session.commit()
        flash('Certificado registrado correctamente.', 'success')
        return redirect(url_for('egresado.certificados'))

    return render_template('egresado/nuevo_certificado.html')


@egresado.route('/certificados/<int:id>/eliminar', methods=['POST'])
@login_required
@solo_egresado
def eliminar_certificado(id):
    cert = Certificados.query.get_or_404(id)
    if cert.id_egresado != current_user.id_egresado:
        flash('No tienes permiso.', 'danger')
        return redirect(url_for('egresado.certificados'))
    db.session.delete(cert)
    db.session.commit()
    flash('Certificado eliminado.', 'info')
    return redirect(url_for('egresado.certificados'))


# ============================================
# HABILIDADES E INTERESES (parte del perfil)
# ============================================
from flask import jsonify
@egresado.route('/habilidades/nueva', methods=['POST'])
@login_required
@solo_egresado
def nueva_habilidad():
    nombre = request.form.get('nombre', '').strip()
    tipo   = request.form.get('tipo', 'habilidad')

    es_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if not nombre:
        if es_ajax:
            return jsonify({'ok': False, 'error': 'El nombre no puede estar vacío.'}), 400
        flash('El nombre no puede estar vacío.', 'warning')
        return redirect(url_for('egresado.editar_perfil'))

    h = Habilidades(id_egresado=current_user.id_egresado, nombre=nombre, tipo=tipo)
    db.session.add(h)
    db.session.commit()

    if es_ajax:
        return jsonify({'ok': True, 'id_habilidad': h.id_habilidad, 'nombre': h.nombre, 'tipo': h.tipo})

    flash('Agregado correctamente.', 'success')
    return redirect(url_for('egresado.editar_perfil'))


@egresado.route('/habilidades/<int:id>/eliminar', methods=['POST'])
@login_required
@solo_egresado
def eliminar_habilidad(id):
    h = Habilidades.query.get_or_404(id)
    es_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if h.id_egresado != current_user.id_egresado:
        if es_ajax:
            return jsonify({'ok': False, 'error': 'No tienes permiso.'}), 403
        flash('No tienes permiso.', 'danger')
        return redirect(url_for('egresado.editar_perfil'))

    db.session.delete(h)
    db.session.commit()

    if es_ajax:
        return jsonify({'ok': True})

    flash('Eliminado.', 'info')
    return redirect(url_for('egresado.editar_perfil'))


# ============================================
# Ofertas Laborales
# ============================================

@egresado.route('/ofertas')
@login_required
@solo_egresado
def ofertas():
    return redirect(url_for('public.ofertas'))


# ==========================================
# GENERAR CV
# ==========================================

@egresado.route('/mi-cv')
@login_required
@solo_egresado
def seleccionar_cv():
    e              = Egresados.query.get(current_user.id_egresado)
    empleos_l      = Empleos.query.filter_by(id_egresado=e.id_egresado)\
                            .order_by(Empleos.fecha_inicio.desc()).all()
    logros_l       = TrayectoriaAcademica.query.filter_by(id_egresado=e.id_egresado)\
                                            .order_by(TrayectoriaAcademica.fecha_obtencion.desc()).all()
    certificados_l = Certificados.query.filter_by(id_egresado=e.id_egresado)\
                                     .order_by(Certificados.fecha_emision.desc()).all()
    return render_template('egresado/seleccionar_cv.html',
        e=e, empleos=empleos_l, logros=logros_l, certificados=certificados_l)


@egresado.route('/mi-cv/generar', methods=['POST'])
@login_required
@solo_egresado
def generar_cv_final():
    from app.utils.cv_pdf import generar_cv
    e = Egresados.query.get(current_user.id_egresado)

    e.titulo_cv          = request.form.get('titulo_cv', '').strip() or None
    e.perfil_profesional = request.form.get('perfil_profesional', '').strip() or None
    db.session.commit()

    ids_empleos      = request.form.getlist('empleos')
    ids_logros       = request.form.getlist('logros')
    ids_certificados = request.form.getlist('certificados')

    empleos_sel      = Empleos.query.filter(Empleos.id_empleo.in_(ids_empleos)).all() if ids_empleos else []
    logros_sel       = TrayectoriaAcademica.query.filter(TrayectoriaAcademica.id_trayectoria.in_(ids_logros)).all() if ids_logros else []
    certificados_sel = Certificados.query.filter(Certificados.id_certificado.in_(ids_certificados)).all() if ids_certificados else []

    habilidades_l = Habilidades.query.filter_by(id_egresado=e.id_egresado, tipo='habilidad').all()
    intereses_l   = Habilidades.query.filter_by(id_egresado=e.id_egresado, tipo='interes').all()
    idiomas_l     = Certificados.query.filter_by(id_egresado=e.id_egresado, categoria='idioma').all()

    pdf = generar_cv(e, empleos_sel, logros_sel, certificados_sel, habilidades_l, intereses_l, idiomas_l)
    nombre_archivo = f"CV_{e.apellido_paterno}_{e.nombres.split()[0]}.pdf"
    return send_file(pdf, mimetype='application/pdf', as_attachment=True, download_name=nombre_archivo)


# =====================================
# ENCUESTAS
# =====================================
from app.models import Encuesta, Preguntas, Opciones, Respuestas

@egresado.route('/encuestas')
@login_required
@solo_egresado
def encuesta():
    e = Egresados.query.get(current_user.id_egresado)

    respondidas_ids = {r[0] for r in db.session.query(Respuestas.id_encuesta)
                        .filter_by(id_egresado=e.id_egresado).distinct().all()}

    q = Encuesta.query.filter_by(estado='publicada')
    if respondidas_ids:
        q = q.filter(~Encuesta.id_encuesta.in_(respondidas_ids))

    pendientes = q.order_by(Encuesta.anio.desc()).all()
    return render_template('egresado/encuesta.html', encuestas=pendientes)


@egresado.route('/encuestas/<int:id>', methods=['GET', 'POST'])
@login_required
@solo_egresado
def responder_encuesta(id):
    enc = Encuesta.query.get_or_404(id)
    e   = Egresados.query.get(current_user.id_egresado)

    if enc.estado != 'publicada':
        flash('Esta encuesta no está disponible.', 'warning')
        return redirect(url_for('egresado.encuesta'))

    ya_respondida = Respuestas.query.filter_by(id_encuesta=id, id_egresado=e.id_egresado).first()
    if ya_respondida:
        flash('Ya respondiste esta encuesta. ¡Gracias!', 'info')
        return redirect(url_for('egresado.encuesta'))

    preguntas = Preguntas.query.filter_by(id_encuesta=id).order_by(Preguntas.orden).all()

    if request.method == 'POST':
        respuestas_a_guardar = []

        for p in preguntas:
            opciones_validas = {str(o.id_opcion) for o in Opciones.query.filter_by(id_pregunta=p.id_pregunta).all()}
            campo = f'pregunta_{p.id_pregunta}'

            if p.tipo == 'opcion_multiple':
                valores = request.form.getlist(campo)
                if p.obligatoria and not valores:
                    flash(f'La pregunta "{p.texto}" es obligatoria.', 'danger')
                    return render_template('egresado/responder_encuesta.html', encuesta=enc, preguntas=preguntas)
                if any(v not in opciones_validas for v in valores):
                    from flask import abort
                    abort(400, description='Opción de encuesta inválida.')
                for v in set(valores):
                    respuestas_a_guardar.append(Respuestas(
                        id_encuesta=id, id_egresado=e.id_egresado,
                        id_pregunta=p.id_pregunta, id_opcion=int(v)
                    ))
                continue

            valor = request.form.get(campo, '').strip() if p.tipo in ('texto', 'numero') else request.form.get(campo)

            if p.obligatoria and not valor:
                flash(f'La pregunta "{p.texto}" es obligatoria.', 'danger')
                return render_template('egresado/responder_encuesta.html', encuesta=enc, preguntas=preguntas)

            if not valor:
                continue  # pregunta opcional sin responder

            resp = Respuestas(id_encuesta=id, id_egresado=e.id_egresado, id_pregunta=p.id_pregunta)

            if p.tipo == 'texto':
                resp.respuesta_texto = valor
            elif p.tipo == 'numero':
                try:
                    import math
                    numero = float(valor)
                    if not math.isfinite(numero): raise ValueError
                    resp.respuesta_numero = numero
                except ValueError:
                    from flask import abort
                    abort(400, description='Respuesta numérica inválida.')
            elif p.tipo == 'si_no':
                resp.respuesta_booleana = 1 if valor == 'si' else 0
            elif p.tipo == 'opcion_unica':
                if valor not in opciones_validas:
                    from flask import abort
                    abort(400, description='Opción de encuesta inválida.')
                resp.id_opcion = int(valor)

            respuestas_a_guardar.append(resp)

        db.session.add_all(respuestas_a_guardar)
        db.session.commit()
        flash('¡Gracias por responder la encuesta! Tu opinión es muy importante.', 'success')
        return redirect(url_for('egresado.encuesta'))

    return render_template('egresado/responder_encuesta.html', encuesta=enc, preguntas=preguntas)
