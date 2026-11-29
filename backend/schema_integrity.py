"""Serialize schema bootstrap and protect owner-scoped reading metadata."""
SCHEMA_LOCK = 628846304910137821
READING_TABLES = ("book_favorites", "reading_progress")


def begin_schema(c, sql, is_pg):
    if is_pg:
        sql(c, "SET LOCAL lock_timeout = '15s'")
        sql(c, "SELECT pg_advisory_xact_lock(?)", (SCHEMA_LOCK,))
    else:
        c.execute("BEGIN IMMEDIATE")


def ensure_reading_owner_integrity(c, sql, is_pg):
    # Never silently delete or reassign inconsistent historical data.
    for table in READING_TABLES:
        bad = sql(c, f"SELECT 1 FROM {table} r LEFT JOIN books b ON b.id=r.book_id AND b.owner_id=r.owner_id WHERE b.id IS NULL LIMIT 1").fetchone()
        if bad:
            raise RuntimeError("Reading metadata ownership mismatch; manual reconciliation required")
    sql(c, "CREATE UNIQUE INDEX IF NOT EXISTS books_owner_id_unique ON books(owner_id,id)")
    for table in READING_TABLES:
        name = table + "_owner_book_fk"
        if is_pg:
            exists = sql(c, "SELECT 1 FROM pg_constraint WHERE conrelid=to_regclass(?) AND conname=? AND contype='f' AND convalidated", (table,name)).fetchone()
            if not exists:
                sql(c, f"ALTER TABLE {table} ADD CONSTRAINT {name} FOREIGN KEY(owner_id,book_id) REFERENCES books(owner_id,id) ON DELETE CASCADE")
        else:
            for event in ("INSERT", "UPDATE OF owner_id,book_id"):
                suffix = "insert" if event == "INSERT" else "update"
                sql(c, f"""CREATE TRIGGER IF NOT EXISTS {table}_owner_{suffix}
                    BEFORE {event} ON {table} FOR EACH ROW
                    WHEN NOT EXISTS (SELECT 1 FROM books WHERE id=NEW.book_id AND owner_id=NEW.owner_id)
                    BEGIN SELECT RAISE(ABORT,'Reading metadata ownership mismatch'); END""")
    if not is_pg:
        sql(c, """CREATE TRIGGER IF NOT EXISTS books_reading_owner_update
            BEFORE UPDATE OF owner_id ON books FOR EACH ROW
            WHEN NEW.owner_id<>OLD.owner_id AND (
                EXISTS (SELECT 1 FROM book_favorites WHERE book_id=OLD.id)
                OR EXISTS (SELECT 1 FROM reading_progress WHERE book_id=OLD.id))
            BEGIN SELECT RAISE(ABORT,'Book has reading metadata'); END""")
