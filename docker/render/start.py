"""Render: migra de forma aditiva y supervisa Flask privado + Node público."""
import os
import signal
import subprocess
import sys
import time
from pathlib import Path


def prepare_database():
    from app import create_app
    from app.extensions import db
    from sqlalchemy import text
    app = create_app()
    cloud = os.getenv('DATABASE_BOOTSTRAP') == 'orm'
    # Espera también la inicialización del esquema, no solo el puerto MySQL.
    for attempt in range(60):
        try:
            with app.app_context():
                db.session.execute(text('SELECT 1' if cloud else 'SELECT id_rol FROM roles LIMIT 1'))
            break
        except Exception:
            if attempt == 59:
                raise RuntimeError('MySQL o su esquema no están disponibles. Revisa el servicio privado.') from None
            print('Esperando la inicialización de MySQL...', flush=True)
            time.sleep(3)
    if cloud:
        from app.cloud_setup import initialize_cloud
        with app.app_context():
            initialize_cloud()
    for command in ('upgrade-students', 'upgrade-tracking', 'upgrade-security', 'upgrade-accounts'):
        subprocess.run([sys.executable, '-m', 'flask', '--app', 'run', command], check=True)
    uploads = Path(app.config['UPLOAD_FOLDER'])
    uploads.mkdir(parents=True, exist_ok=True)
    probe = uploads / '.write-check'
    probe.write_text('ok', encoding='ascii')
    probe.unlink()


def main():
    # El dominio lo suministra Render; no se aceptan hosts arbitrarios.
    hostname = os.getenv('RENDER_EXTERNAL_HOSTNAME')
    if hostname:
        os.environ['TRUSTED_HOSTS'] = hostname + ',localhost,127.0.0.1'
    os.environ['FLASK_URL'] = 'http://127.0.0.1:5000'
    prepare_database()
    children = []

    def stop(signum=None, frame=None):
        for child in children:
            if child.poll() is None:
                child.terminate()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        children.append(subprocess.Popen([sys.executable, '-m', 'gunicorn', '--bind', '127.0.0.1:5000', '--workers', '2', '--timeout', '60', 'run:app']))
        children.append(subprocess.Popen(['node', 'node/server.mjs']))
        while all(child.poll() is None for child in children):
            time.sleep(0.5)
        return next((child.returncode for child in children if child.returncode is not None), 1)
    finally:
        stop()
        for child in children:
            try:
                child.wait(timeout=15)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == '__main__':
    sys.exit(main())
