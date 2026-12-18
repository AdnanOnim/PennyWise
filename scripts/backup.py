"""Create a consistent SQLite backup. Store it securely outside the web root."""
import argparse
import os
import sqlite3
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('source', type=Path)
parser.add_argument('destination', type=Path)
args = parser.parse_args()
if not args.source.is_file() or args.destination.exists():
    parser.error('Source must exist and destination must be a new file.')
os.close(os.open(args.destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
try:
    with sqlite3.connect(args.source.resolve().as_uri() + '?mode=ro', uri=True) as source, sqlite3.connect(args.destination) as dest:
        source.backup(dest)
        if dest.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise RuntimeError('Backup integrity check failed')
except Exception:
    args.destination.unlink(missing_ok=True)
    raise
print('Backup created. Encrypt and transfer to protected offsite storage.')
