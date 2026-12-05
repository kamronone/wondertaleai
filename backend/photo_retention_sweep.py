"""Manual, bounded SQLite-only maintenance. Does not import the API or use env DB URLs."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import time

from photo_retention import expire_owner_photo_data


def sweep(path, *, apply=False, limit=50, after='', now=None):
    if not 1 <= limit <= 100:
        raise ValueError('Batch size must be between 1 and 100')
    if type(apply) is not bool:
        raise ValueError('Explicit apply boolean required')
    p = Path(path).resolve(strict=True)
    if not p.is_file():
        raise ValueError('Existing SQLite file required')
    mode = 'rw' if apply else 'ro'
    now = int(time.time()) if now is None else now
    with closing(sqlite3.connect(p.as_uri() + '?mode=' + mode, uri=True, timeout=5)) as c:
        c.execute('PRAGMA foreign_keys=ON')
        if c.execute('PRAGMA foreign_keys').fetchone() != (1,):
            raise RuntimeError('Foreign key enforcement required')
        # Scan by primary key, without exposing names, photos, or story text.
        rows = c.execute('SELECT id FROM parents WHERE id>? ORDER BY id LIMIT ?', (after, limit+1)).fetchall()
        owners = [row[0] for row in rows[:limit]]
        changed = 0
        if apply:
            for owner in owners:
                with c:
                    c.execute('BEGIN IMMEDIATE')
                    if c.execute('SELECT id FROM parents WHERE id=?', (owner,)).fetchone():
                        before = c.total_changes
                        expire_owner_photo_data(c, lambda db,q,args=(): db.execute(q,args), owner, now)
                        changed += c.total_changes - before
        return {'scanned_accounts': len(owners), 'applied': apply,
                'changed_rows': changed if apply else None,
                'next_after': owners[-1] if len(rows)>limit else None}


def main():
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', required=True, help='Explicit existing isolated SQLite file')
    parser.add_argument('--apply', action='store_true', help='Commit expired-data cleanup')
    parser.add_argument('--limit', type=int, default=50)
    parser.add_argument('--after', default='')
    args = parser.parse_args()
    print(json.dumps(sweep(args.database, apply=args.apply, limit=args.limit, after=args.after)))


if __name__ == '__main__':
    main()
