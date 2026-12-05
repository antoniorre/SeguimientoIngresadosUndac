"""Crea un administrador en la base de la vista previa de esta sesión."""
import os
import secrets
from pathlib import Path
from flask.cli import FlaskGroup
base = Path(__file__).resolve().parents[2] / 'work' / 'preview.sqlite'
if not base.is_file():
    raise SystemExit('No se encontró la base de la vista previa. Para Docker usa: docker compose exec flask flask --app run create-admin')
os.environ['DATABASE_URL'] = 'sqlite:///' + base.as_posix()
os.environ['SECRET_KEY'] = secrets.token_hex(32)
from app import create_app
if __name__ == '__main__':
    FlaskGroup(create_app=create_app)(args=['create-admin'])
