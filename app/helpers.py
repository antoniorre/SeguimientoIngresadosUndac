# app/helpers.py
import os
import re
import requests
from werkzeug.utils import secure_filename

# ------------------------------------------------------------
# API UNIVERSITARIA
# ------------------------------------------------------------
API_BASE = os.getenv("UNIVERSITY_API_URL", "")

def consultar_api(codigo_universitario):
    """Consulta el API de la UNDAC con el cÃ³digo universitario.
    Retorna el dict con los datos si existen, o None si no existe
    o hay un error de red. Ya no restringe por escuela: cualquier
    egresado de la UNDAC puede pasar esta validaciÃ³n."""
    if not API_BASE or not re.fullmatch(r'[0-9]{10}', codigo_universitario or ''):
        return None
    try:
        url      = f"{API_BASE}/{codigo_universitario}"
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            return None
        data = response.json()
        if not isinstance(data, dict) or not data.get('Nombres') or not data.get('Dni'):
            return None
        return data
    except (requests.exceptions.RequestException, ValueError):
        return None


def datos_api_a_egresado(datos):
    return {
        'apellido_paterno':     datos.get('Apellido paterno', ''),
        'apellido_materno':     datos.get('Apellido materno', ''),
        'nombres':              datos.get('Nombres', ''),
        'correo_institucional': datos.get('Correo Institucional', ''),
        'dni':                  datos.get('Dni', ''),
        'fecha_nacimiento':     datos.get('Fecha de nacimiento'),
        'anio_ingreso':         datos.get('Fecha de Ingreso'),
        'domicilio':            datos.get('Domicilio', ''),
        'genero':               datos.get('Genero', ''),
    }

def resolver_curricula(codigo_curricula, anio_ingreso, nombre_programa=None, id_escuela=None):
    """Resuelve la currÃ­cula (y por tanto programa/facultad) del egresado
    usando, en orden de confiabilidad:
      1. ID_ESCUELA del API â€” coincide exacto con programas_estudio.codigo
      2. El cÃ³digo del programa suele venir como sufijo de la currÃ­cula
         (ej. '17A4SI' termina en '4SI', '17A7DE' termina en '7DE')
      3. El nombre de programa/facultad reportado por el API (texto libre)
    Si ninguna estrategia encuentra el programa, retorna None."""
    from app.extensions import db
    from app.models import Curriculas, ProgramasEstudio

    if not codigo_curricula:
        return None
    codigo_curricula = codigo_curricula.strip()

    programa = None

    # 1) Coincidencia exacta por cÃ³digo de escuela, si el API lo trae
    if id_escuela:
        programa = ProgramasEstudio.query.filter_by(codigo=id_escuela.strip()).first()

    # 2) La currÃ­cula suele traer el cÃ³digo del programa como sufijo.
    #    Se ordenan los cÃ³digos de mayor a menor longitud para evitar que
    #    un cÃ³digo corto (ej. '1CO') haga match parcial de uno mÃ¡s largo
    #    que tambiÃ©n termina igual (ej. '10CC').
    if not programa:
        candidatos = ProgramasEstudio.query.order_by(
            db.func.length(ProgramasEstudio.codigo).desc()
        ).all()
        for c in candidatos:
            if c.codigo and codigo_curricula.upper().endswith(c.codigo.upper()):
                programa = c
                break

    # 3) Ãšltimo recurso: nombre de programa/facultad tal como lo reporta el API
    if not programa and nombre_programa:
        programa = ProgramasEstudio.query.filter(
            ProgramasEstudio.nombre.ilike(nombre_programa.strip())
        ).first()

    if not programa:
        return None

    curricula = Curriculas.query.filter_by(
        nombre=codigo_curricula, id_programa=programa.id_programa
    ).first()

    if not curricula:
        try:
            anio = int(anio_ingreso)
            if anio < 1990 or anio > 2100:
                raise ValueError
        except (TypeError, ValueError):
            from datetime import date
            anio = date.today().year

        curricula = Curriculas(
            id_programa=programa.id_programa,
            nombre=codigo_curricula,
            anio_inicio=anio
        )
        db.session.add(curricula)
        db.session.flush()

    return curricula

# ------------------------------------------------------------
# MANEJO DE ARCHIVOS
# ------------------------------------------------------------
EXTENSIONES_IMAGEN    = {'png', 'jpg', 'jpeg', 'webp'}
EXTENSIONES_DOCUMENTO = {'pdf', 'jpg', 'jpeg', 'png'}

def extension_permitida(nombre_archivo, extensiones):
    return '.' in nombre_archivo and \
           nombre_archivo.rsplit('.', 1)[1].lower() in extensiones


def guardar_archivo(archivo, subcarpeta):
    from flask import current_app
    from PIL import Image, UnidentifiedImageError
    from uuid import uuid4
    if subcarpeta not in ('fotos', 'ofertas') or not archivo or not archivo.filename:
        return None
    if not extension_permitida(archivo.filename, EXTENSIONES_IMAGEN):
        return None
    try:
        with Image.open(archivo.stream) as picture:
            if picture.width * picture.height > 20_000_000:
                return None
            picture.load()
            picture.thumbnail((2000, 2000))
            folder = os.path.join(current_app.config['UPLOAD_FOLDER'], subcarpeta)
            os.makedirs(folder, exist_ok=True)
            name = uuid4().hex + '.png'
            picture.convert('RGB').save(os.path.join(folder, name), 'PNG')
            return f'uploads/{subcarpeta}/{name}'
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        return None
