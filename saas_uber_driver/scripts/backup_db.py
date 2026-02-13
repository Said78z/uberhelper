import sqlite3
import os
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent / 'backend'
DB_PATH = BASE_DIR / 'comptes.db'

def sauvegarder_bdd():
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    backup_dir = Path(__file__).resolve().parent / 'backups'
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / f"comptes_{timestamp}.db"

    conn = sqlite3.connect(str(DB_PATH))
    backup_conn = sqlite3.connect(str(backup_path))

    with backup_conn:
        conn.backup(backup_conn)

    print(f'Sauvegarde créée : {backup_path}')

if __name__ == '__main__':
    sauvegarder_bdd()
