"""Manual retention sweep for a disposable local PostgreSQL database only."""
import argparse
import json
import re
import time

from photo_retention import expire_owner_photo_data


def validate_database(database):
    if not isinstance(database, str) or not re.fullmatch(r'wondertale_retention_test_[a-z0-9_]{1,32}', database):
        raise ValueError('A disposable wondertale_retention_test_ database is required')


def sweep(c, database, *, apply=False, limit=50, after='', now=None):
    validate_database(database)
    if type(apply) is not bool or type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('Explicit apply boolean and batch size 1–100 required')
    if not isinstance(after, str) or len(after) > 128:
        raise ValueError('Invalid cursor')
    if not c.autocommit:
        raise ValueError('Autocommit connection required for independent transactions')
    now = int(time.time()) if now is None else now
    def sql(db, query, args=()):
        return db.execute(query.replace('?', '%s'), args)
    with c.transaction():
        c.execute('SET TRANSACTION READ ONLY')
        c.execute("SET LOCAL statement_timeout = '15s'")
        identity = c.execute('SELECT current_database(), inet_server_addr()::text').fetchone()
        if identity[0] != database or identity[1] != '127.0.0.1/32' and identity[1] != '127.0.0.1':
            raise ValueError('Unexpected database or non-loopback PostgreSQL server')
        rows = sql(c, 'SELECT id FROM parents WHERE id>? ORDER BY id LIMIT ?', (after, limit+1)).fetchall()
    owners = [row[0] for row in rows[:limit]]
    processed = 0
    if apply:
        for owner in owners:
            with c.transaction():
                c.execute("SET LOCAL lock_timeout = '3s'")
                c.execute("SET LOCAL statement_timeout = '15s'")
                if sql(c, 'SELECT id FROM parents WHERE id=? FOR UPDATE', (owner,)).fetchone():
                    expire_owner_photo_data(c, sql, owner, now)
                    processed += 1
    return {'scanned_accounts': len(owners), 'applied': apply,
            'processed_accounts': processed,
            'next_after': owners[-1] if len(rows)>limit else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', required=True)
    parser.add_argument('--user', required=True)
    parser.add_argument('--port', type=int, default=5432)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--limit', type=int, default=50)
    parser.add_argument('--after', default='')
    args = parser.parse_args()
    validate_database(args.database)
    if not 1 <= args.port <= 65535:
        parser.error('Invalid port')
    import psycopg
    with psycopg.connect(host='127.0.0.1', hostaddr='127.0.0.1', port=args.port,
                         dbname=args.database, user=args.user, connect_timeout=5,
                         options='-c search_path=public', autocommit=True) as c:
        print(json.dumps(sweep(c, args.database, apply=args.apply, limit=args.limit, after=args.after)))


if __name__ == '__main__':
    main()
