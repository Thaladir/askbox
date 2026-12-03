"""Create a consistent daily snapshot, retaining the seven newest dates."""
import os
import sqlite3
import tempfile
from contextlib import closing
from datetime import date
from pathlib import Path


def backup():
    folder = Path(os.environ.get('BOX_DATA', Path(__file__).resolve().parent / 'instance'))
    source = folder / 'box.sqlite3'
    if not source.is_file():
        raise SystemExit('数据库尚未创建，请先启动应用。')
    dest = folder / 'backups'
    dest.mkdir(mode=0o700,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest) as tmp:
        with closing(sqlite3.connect(source)) as orig, closing(sqlite3.connect(tmp.name)) as copy:
            orig.backup(copy)
        target = dest / f'box-{date.today():%Y-%m-%d}.sqlite3'
        # Atomic replacement ensures readers never see a partial backup.
        staging = Path(tmp.name + '.ready')
        os.link(tmp.name, staging)
        os.replace(staging, target)
    for old in sorted(dest.glob('box-????-??-??.sqlite3'), reverse=True)[7:]:
        old.unlink()


if __name__ == '__main__':
    backup()
