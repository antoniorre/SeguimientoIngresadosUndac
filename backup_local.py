"""Respaldo consistente SQLite; comprueba integridad sin modificar la base original."""
import sqlite3, argparse
from pathlib import Path
parser=argparse.ArgumentParser();parser.add_argument('source');parser.add_argument('destination');args=parser.parse_args()
source=Path(args.source).resolve();target=Path(args.destination).resolve()
if not source.is_file() or target.exists():raise SystemExit('Origen inexistente o destino ya ocupado.')
with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as original, sqlite3.connect(target) as backup:
    original.backup(backup)
    if backup.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise SystemExit('Falló la integridad.')
print('Respaldo creado e integridad comprobada.')
