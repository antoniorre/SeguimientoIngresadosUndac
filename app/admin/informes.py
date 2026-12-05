# app/admin/informes.py
import io
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, HRFlowable)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER

AZUL  = '#003876'
ROJO  = '#C8102E'
GRIS  = '#64748b'


def _grafico_dona(labels, data, titulo):
    fig, ax = plt.subplots(figsize=(4, 3.2))
    colores = ['#003876','#1e4fa0','#2563eb','#7dd3fc','#94a3b8','#c8102e']
    if not data or sum(data) == 0:
        ax.text(0.5, 0.5, 'Sin datos', ha='center', va='center', transform=ax.transAxes)
        ax.axis('off')
    else:
        ax.pie(data, labels=labels, autopct='%1.0f%%', startangle=90,
               colors=colores[:len(data)], wedgeprops={'width': 0.4})
    ax.set_title(titulo, fontsize=10, fontweight='bold', color='#1e293b')
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return buf


def _grafico_barras(labels, data, titulo, horizontal=False):
    fig, ax = plt.subplots(figsize=(4, 3.2))
    if horizontal:
        ax.barh(labels, data, color='#003876')
    else:
        ax.bar(labels, data, color='#003876')
        plt.xticks(rotation=30, ha='right', fontsize=8)
    ax.set_title(titulo, fontsize=10, fontweight='bold', color='#1e293b')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return buf


def _grafico_linea(anios, datos_anio, titulo):
    fig, ax = plt.subplots(figsize=(12, 3.5))
    colores_linea = {
        'egresados': '#003876',
        'bachiller': '#0ea5e9',
        'titulado':  '#16a34a',
        'maestria':  '#f59e0b',
        'doctorado': '#c8102e',
        'phd':       '#7e22ce',
    }
    etiquetas = {
        'egresados': 'Total egresados',
        'bachiller': 'Bachilleres',
        'titulado':  'Titulados',
        'maestria':  'Maestría',
        'doctorado': 'Doctorado',
        'phd':       'PhD',
    }
    for key, color in colores_linea.items():
        data = datos_anio.get(key, [])
        if any(v > 0 for v in data):
            ax.plot(anios, data, marker='o', label=etiquetas[key],
                    color=color, linewidth=2, markersize=4)

    ax.set_title(titulo, fontsize=10, fontweight='bold', color='#1e293b')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.legend(fontsize=7, loc='upper left')
    ax.yaxis.get_major_locator().set_params(integer=True)
    plt.xticks(rotation=30, ha='right', fontsize=8)
    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    plt.close(fig)
    buf.seek(0)
    return buf


def _tabla_style():
    return TableStyle([
        ('BACKGROUND',    (0,0), (-1,0), colors.HexColor(AZUL)),
        ('TEXTCOLOR',     (0,0), (-1,0), colors.white),
        ('FONTNAME',      (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',      (0,0), (-1,-1), 8),
        ('LEADING',       (0,0), (-1,-1), 11),
        ('GRID',          (0,0), (-1,-1), 0.3, colors.lightgrey),
        ('ROWBACKGROUNDS',(0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
        ('TOPPADDING',    (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING',   (0,0), (-1,-1), 6),
        ('RIGHTPADDING',  (0,0), (-1,-1), 6),
    ])


def generar_informe_pdf(datos, generado_por, ambito=None):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm, leftMargin=2*cm, rightMargin=2*cm)
    W   = A4[0] - 4*cm
    styles = getSampleStyleSheet()

    s_titulo   = ParagraphStyle('T', parent=styles['Title'], fontSize=18, textColor=colors.HexColor(AZUL), alignment=TA_CENTER, spaceAfter=4)
    s_sub      = ParagraphStyle('S', parent=styles['Normal'], fontSize=10, textColor=colors.grey, alignment=TA_CENTER, spaceAfter=16)
    s_ambito   = ParagraphStyle('A', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor(AZUL), alignment=TA_CENTER, spaceAfter=16, fontName='Helvetica-Bold')
    s_seccion  = ParagraphStyle('H', parent=styles['Heading2'], fontSize=12, textColor=colors.HexColor(AZUL), spaceBefore=16, spaceAfter=6)
    s_normal   = ParagraphStyle('N', parent=styles['Normal'], fontSize=9, leading=14)
    s_pie      = ParagraphStyle('P', parent=styles['Normal'], fontSize=7, textColor=colors.grey, alignment=TA_CENTER)

    story = []
    from datetime import datetime
    fecha = datetime.now().strftime('%d/%m/%Y %H:%M')

    # Portada
    story.append(Paragraph('Informe de Seguimiento de Egresados', s_titulo))
    story.append(Paragraph('Escuela de Ingeniería de Sistemas y Computación — UNDAC', s_sub))
    if ambito:
        story.append(Paragraph(f'Ámbito: {ambito}', s_ambito))
    else:
        story.append(Spacer(1, 0.16*cm))
    story.append(Paragraph(f'<b>Fecha:</b> {fecha} &nbsp;&nbsp; <b>Generado por:</b> {generado_por}', s_normal))

    story.append(Spacer(1, 0.4*cm))

    # 1. Resumen general
    story.append(Paragraph('1. Resumen general', s_seccion))
    story.append(Paragraph(
        f'El sistema registra <b>{datos["total"]}</b> egresados, de los cuales '
        f'<b>{datos["registrados"]}</b> tienen cuenta activa. '
        f'<b>{datos["con_empleo_actual"]}</b> cuentan con empleo actual, '
        f'representando una tasa de empleabilidad del <b>{datos["tasa_empleabilidad"]}%</b>. '
        f'<b>{datos["bachilleres"]}</b> son bachilleres y <b>{datos["titulados"]}</b> '
        f'tienen título profesional registrado.', s_normal))
    story.append(Spacer(1, 0.3*cm))

    tabla_res = Table([
        ['Indicador', 'Cantidad'],
        ['Total de egresados',       str(datos['total'])],
        ['Con cuenta activa',        str(datos['registrados'])],
        ['Con empleo actual',        str(datos['con_empleo_actual'])],
        ['Tasa de empleabilidad',    f"{datos['tasa_empleabilidad']}%"],
        ['Bachilleres',              str(datos['bachilleres'])],
        ['Titulados',                str(datos['titulados'])],
    ], colWidths=[10*cm, 5*cm])
    tabla_res.setStyle(_tabla_style())
    story.append(tabla_res)

    # 2. Distribución académica y género
    story.append(Paragraph('2. Distribución académica y de género', s_seccion))
    story.append(Paragraph(
        'Distribución de egresados según nivel académico máximo y género.', s_normal))
    story.append(Spacer(1, 0.2*cm))

    img_niv = _grafico_dona(datos['niveles_labels'], datos['niveles_data'], 'Nivel académico')
    img_gen = _grafico_dona(datos['genero_labels'],  datos['genero_data'],  'Género')
    t = Table([[Image(img_niv, width=8*cm, height=6*cm),
                Image(img_gen, width=8*cm, height=6*cm)]])
    story.append(t)

    # 3. Empleabilidad
    story.append(Paragraph('3. Empleabilidad', s_seccion))
    story.append(Paragraph(
        f'Del total de egresados con cuenta activa ({datos["total_con_cuenta"]}), '
        f'{datos["con_empleo_actual"]} tienen registrado un empleo actual en el sistema, '
        f'lo que representa una tasa de empleabilidad del {datos["tasa_empleabilidad"]}%.', s_normal))
    story.append(Spacer(1, 0.2*cm))

    img_emp = _grafico_dona(
        ['Con empleo actual', 'Sin empleo registrado'],
        [datos['con_empleo_actual'],
         max(datos['total_con_cuenta'] - datos['con_empleo_actual'], 0)],
        'Empleabilidad'
    )
    img_top = _grafico_barras(datos['top_emp_labels'], datos['top_emp_data'],
                               'Top 5 empresas', horizontal=True)
    t2 = Table([[Image(img_emp, width=8*cm, height=6*cm),
                 Image(img_top, width=8*cm, height=6*cm)]])
    story.append(t2)

    # 4. Evolución por año
    if datos.get('anios'):
        story.append(Paragraph('4. Evolución por año de egreso', s_seccion))
        story.append(Paragraph(
            'Distribución de egresados y sus niveles académicos según año de egreso.',
            s_normal))
        story.append(Spacer(1, 0.2*cm))
        img_linea = _grafico_linea(datos['anios'], datos['datos_anio'],
                                    'Evolución por año de egreso')
        story.append(Image(img_linea, width=W, height=6*cm))

    # Pie
    story.append(Spacer(1, 0.8*cm))
    story.append(HRFlowable(width=W, thickness=0.5, color=colors.grey))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph(
        f'Generado automáticamente por el Sistema de Seguimiento de Egresados — '
        f'Escuela de Ingeniería de Sistemas y Computación, UNDAC. {fecha}', s_pie))

    doc.build(story)
    buf.seek(0)
    return buf