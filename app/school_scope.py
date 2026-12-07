"""Reglas de alcance para la instalación de la Escuela de Sistemas."""
from flask import current_app
from app.models import Facultades, ProgramasEstudio


def enabled():
    return bool(current_app.config.get('SCHOOL_ONLY', True))


def school_faculty():
    if not enabled():
        return None
    return Facultades.query.filter_by(nombre=current_app.config['SCHOOL_FACULTY_NAME']).first()


def school_program():
    if not enabled():
        return None
    return ProgramasEstudio.query.filter_by(nombre=current_app.config['SCHOOL_PROGRAM_NAME']).first()


def school_program_ids():
    program = school_program()
    return [program.id_programa] if program else []


def school_faculty_ids():
    faculty = school_faculty()
    return [faculty.id_facultad] if faculty else []
