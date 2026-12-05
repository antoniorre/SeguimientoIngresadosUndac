# app/admin/ofertas.py
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.admin import admin
from app.admin.helpers import requiere_rol
from app.extensions import db
from app.models import Empresas, OfertasLaborales
from datetime import date


@admin.route('/admin/ofertas')
@login_required
@requiere_rol('administrador', 'coordinador', 'utsag')
def ofertas():
    buscar = request.args.get('buscar', '').strip()
    pagina = request.args.get('pagina', 1, type=int)
    estado = request.args.get('estado', 'activa')

    OfertasLaborales.query.filter(
        OfertasLaborales.fecha_vencimiento < date.today(),
        OfertasLaborales.activa == 1
    ).update({'activa': 0})
    db.session.commit()

    q = OfertasLaborales.query
    q = q.filter_by(activa=1) if estado == 'activa' else q.filter_by(activa=0)

    if buscar:
        like = f'%{buscar}%'
        q = q.filter(db.or_(
            OfertasLaborales.titulo.ilike(like),
            OfertasLaborales.empresa.ilike(like),
            OfertasLaborales.ubicacion.ilike(like),
        ))

    paginado = q.order_by(OfertasLaborales.fecha_publicacion.desc())\
                .paginate(page=pagina, per_page=15, error_out=False)

    return render_template('admin/ofertas.html',
        ofertas=paginado.items, paginacion=paginado,
        buscar=buscar, estado=estado, pagina=pagina)


@admin.route('/admin/ofertas/nueva', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador', 'coordinador', 'utsag')
def nueva_oferta():
    if request.method == 'POST':
        id_empresa = request.form.get('id_empresa', '').strip() or None
        empresa_texto = request.form.get('empresa', '').strip() or None

        ruta_imagen = None
        imagen = request.files.get('imagen')
        if imagen and imagen.filename:
            from app.helpers import guardar_archivo
            ruta_imagen = guardar_archivo(imagen, 'ofertas')

        oferta = OfertasLaborales(
            id_creado_por     = current_user.id_personal,
            id_empresa        = id_empresa,
            titulo            = request.form.get('titulo', '').strip(),
            empresa           = empresa_texto,
            telefono          = request.form.get('telefono', '').strip() or None,
            tipo_oferta       = request.form.get('tipo_oferta', '').strip() or 'Empleo',
            descripcion       = request.form.get('descripcion', '').strip() or None,
            requisitos        = request.form.get('requisitos', '').strip() or None,
            funciones         = request.form.get('funciones', '').strip() or None,
            modalidad         = request.form.get('modalidad', '').strip() or None,
            jornada           = request.form.get('jornada', '').strip() or None,
            remuneracion      = request.form.get('remuneracion', '').strip() or None,
            ubicacion         = request.form.get('ubicacion', '').strip() or None,
            ruta_imagen       = ruta_imagen,
            url_original      = request.form.get('url_original', '').strip() or None,
            fuente            = 'manual',
            fecha_publicacion = date.today(),
            fecha_vencimiento = request.form.get('fecha_vencimiento'),
            activa            = 1
        )
        db.session.add(oferta)
        db.session.commit()
        flash('Oferta publicada correctamente.', 'success')
        return redirect(url_for('admin.ofertas'))

    empresas = Empresas.query.filter_by(estado='activa').order_by(Empresas.razon_social).all()
    return render_template('admin/nueva_oferta.html', empresas=empresas)


@admin.route('/admin/ofertas/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@requiere_rol('administrador', 'coordinador', 'utsag')
def editar_oferta(id):
    oferta = OfertasLaborales.query.get_or_404(id)

    if request.method == 'POST':
        oferta.id_empresa        = request.form.get('id_empresa', '').strip() or None
        oferta.empresa           = request.form.get('empresa', '').strip() or None
        oferta.telefono          = request.form.get('telefono', '').strip() or None
        oferta.titulo            = request.form.get('titulo', '').strip()
        oferta.tipo_oferta       = request.form.get('tipo_oferta', '').strip() or 'Empleo'
        oferta.descripcion       = request.form.get('descripcion', '').strip() or None
        oferta.requisitos        = request.form.get('requisitos', '').strip() or None
        oferta.funciones         = request.form.get('funciones', '').strip() or None
        oferta.modalidad         = request.form.get('modalidad', '').strip() or None
        oferta.jornada           = request.form.get('jornada', '').strip() or None
        oferta.remuneracion      = request.form.get('remuneracion', '').strip() or None
        oferta.ubicacion         = request.form.get('ubicacion', '').strip() or None
        oferta.url_original      = request.form.get('url_original', '').strip() or None
        oferta.fecha_vencimiento = request.form.get('fecha_vencimiento')
        oferta.activa            = 1 if request.form.get('activa') else 0

        imagen = request.files.get('imagen')
        if imagen and imagen.filename:
            from app.helpers import guardar_archivo
            nueva_ruta = guardar_archivo(imagen, 'ofertas')
            if nueva_ruta:
                oferta.ruta_imagen = nueva_ruta

        db.session.commit()
        flash('Oferta actualizada.', 'success')
        return redirect(url_for('admin.ofertas'))

    empresas = Empresas.query.filter_by(estado='activa').order_by(Empresas.razon_social).all()
    return render_template('admin/editar_oferta.html', oferta=oferta, empresas=empresas)


@admin.route('/admin/ofertas/<int:id>/toggle', methods=['POST'])
@login_required
@requiere_rol('administrador', 'coordinador', 'utsag')
def toggle_oferta(id):
    oferta = OfertasLaborales.query.get_or_404(id)
    oferta.activa = 0 if oferta.activa else 1
    db.session.commit()
    estado = 'activada' if oferta.activa else 'desactivada'
    flash(f'Oferta {estado}.', 'info')
    return redirect(url_for('admin.ofertas',
        estado=request.form.get('estado', 'activa'),
        pagina=request.form.get('pagina', 1)))